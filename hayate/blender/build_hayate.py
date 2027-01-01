"""HAYATE の形を作り、動きをつけて Hayate.glb に書き出す。

骨組みと動きは gravis/Gravis.glb から、板や布の道具は gravis/blender・kagero/blender から受けつぐ。リポジトリの一番上で実行する。
  blender -b --factory-startup --python hayate/blender/build_hayate.py
座標: Yが上、+Zが前。骨の名前の R は +X 側（本人の左手）で、弓を持つ。
うしろに「-- 出力先 fast」を付けると、影の計算とほかの動きを省いて早く作る（見た目の確認用）。
"""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / 'kagero' / 'blender'), str(ROOT / 'gravis' / 'blender')]
from armor_kit import *  # noqa
import hayate_rig as rig

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = Path(ARGS[0]) if ARGS else HERE.parent / 'Hayate.glb'
V = lambda *a: np.array(a, float)


# ---------- 体格 ----------
BULK = {'PadR': (rig.ARM_X, 1.16, 1.16), 'ArmR': (rig.ARM_X, 1.16, 1.16), 'ElbowR': (rig.ARM_X, 1.14, 1.14), 'ThighR': (.109, 1.13, 1.10), 'ShinR': (.109, 1.08, 1.08), 'BootR': (.109, 1.12, 1.08)}
TRUNK = np.array([(.86, 1.05, 1.02), (1.00, 1.06, 1.03), (1.10, 1.05, 1.02), (1.20, 1.06, 1.03), (1.30, 1.09, 1.06), (1.42, 1.12, 1.09), (1.50, 1.13, 1.08), (1.58, 1.08, 1.05), (1.68, 1.03, 1.03)])


class Body(Mesh):
    raw = False  # True の間は、書いたとおりの場所に置く
    only = None  # 'L' の間は、-X 側（本人の右）だけに置く

    def add(self, mat, bone, P, N, UV, F, mirror=True):
        P, N = np.array(P, float), np.array(N, float)
        if not self.raw:
            if bone in BULK: c, sx, sz = BULK[bone]; k = np.array([sx, 1, sz]); P = (P - [c, 0, 0]) * k + [c, 0, 0]; N = N / k
            elif bone in ('Torso', 'Chest', 'Hips'): k = np.stack([np.interp(P[:, 1], TRUNK[:, 0], TRUNK[:, 1]), np.ones(len(P)), np.interp(P[:, 1], TRUNK[:, 0], TRUNK[:, 2])], 1); P = P * k; N = N / k
            elif bone == 'Helmet': P = (P - [0, 1.64, 0]) * .95 + [0, 1.64, 0]
        if self.only == 'L' and mirror: s = V(-1, 1, 1); bone = bone[:-1] + 'L' if bone.endswith('R') else bone; P, N, UV, F, mirror = P * s, N * s, np.asarray(UV, float) * [-1, 1], np.asarray(F)[:, ::-1], False
        super().add(mat, bone, P, N, UV, F, mirror)


m = Body()


def sweep(mat, bone, pts, wide, w, t, sharp=4., n=24, mirror=True, rings=20):
    """通り道にそった、角の丸い棒。wide: 幅の向き、w・t: 幅と厚みの半分（通り道の各点）"""
    k = np.linspace(0, 1, len(pts)); f = spline(k, np.array(pts, float)); s = np.linspace(0, 1, n); c = f(s); d = unit(np.gradient(c, axis=0)); o = np.broadcast_to(np.array(wide, float), c.shape); a = unit(o - d * (o * d).sum(1, keepdims=True)); b = np.cross(d, a)
    W, T = (np.interp(s, k, np.broadcast_to(q, len(pts))) for q in (w, t)); th = np.linspace(0, 2 * np.pi, rings + 1); C, S = np.cos(th), np.sin(th); r = (np.abs(C) ** sharp + np.abs(S) ** sharp) ** (-1 / sharp); cx, sy = C * r, S * r
    nx, ny = np.sign(C) * np.abs(cx) ** (sharp - 1), np.sign(S) * np.abs(sy) ** (sharp - 1); was = m.raw; m.raw = True
    P = c[:, None] + (W[:, None] * cx)[..., None] * a[:, None] + (T[:, None] * sy)[..., None] * b[:, None]; N = unit((nx / W[:, None])[..., None] * a[:, None] + (ny / T[:, None])[..., None] * b[:, None]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    m.grid(mat, bone, P, N, np.dstack([np.broadcast_to(th * (W.max() + T.max()) * .6, P.shape[:2]), np.repeat(L[:, None], rings + 1, 1)]), mirror=mirror)
    for i, g in ((0, -1), (-1, 1)):  # ふた
        Q = np.stack([P[i], np.broadcast_to(c[i], P[i].shape)]); m.grid(mat, bone, Q, np.broadcast_to(d[i] * g, Q.shape), np.stack([np.c_[W[i] * cx, T[i] * sy], np.zeros((rings + 1, 2))]), mirror=mirror)
    m.raw = was


def spike(mat, bone, pts, width, thick, out, mirror=True, n=14, edge=None):
    """ひし形の断面をもつ、とがった刃。pts: 通り道、width・thick: 各点の幅と厚みの半分、out: 幅の向き。edge: 刃先の材質"""
    k = np.linspace(0, 1, len(pts)); f = spline(k, np.array(pts, float)); t = np.linspace(0, 1, n); c = f(t); d = unit(np.gradient(c, axis=0)); o = np.broadcast_to(np.array(out, float), c.shape); w = unit(o - d * (o * d).sum(1, keepdims=True)); h = np.cross(d, w)
    W, T = (np.interp(t, k, q)[:, None] for q in (width, thick)); ring = [c + w * W, c + h * T, c - w * W, c - h * T]; was = m.raw; m.raw = True
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]; parts = [(mat, a, b)]
        if edge: e = a + (b - a) * .34 if i in (0, 2) else b + (a - b) * .34; parts = [(edge, a, e), (mat, e, b)] if i in (0, 2) else [(mat, a, e), (edge, e, b)]
        for q, x, y in parts:
            G = np.stack([x, y], 1); nn = unit(np.cross(np.gradient(x + y, axis=0), y - x + 1e-9)); nn[-1] = nn[-2]; mid = (x + y) / 2 - c; nn *= np.where((nn * mid).sum(1, keepdims=True) < 0, -1, 1); nn[-1] = nn[-2]
            m.grid(q, bone, G, np.repeat(nn[:, None], 2, 1), np.dstack([np.repeat(t[:, None] * .2, 2, 1), np.tile([[0, .03]], (n, 1))]), mirror=mirror)
    m.raw = was


# ---------- 板の道具 ----------
def grow(s, outline, d):
    """輪郭を d メートル外へ広げる"""
    o = np.array(outline, float); S = np.array(s.scale(*o.mean(0))); q = o * S
    if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - q[:, 1] * np.roll(q[:, 0], -1)) < 0: q = q[::-1]
    a, b = unit(q - np.roll(q, 1, 0)), unit(np.roll(q, -1, 0) - q); n = np.c_[a[:, 1], -a[:, 0]] + np.c_[b[:, 1], -b[:, 0]]
    k = np.maximum((unit(n) * np.c_[a[:, 1], -a[:, 0]]).sum(1), .5)
    return (q + unit(n) * (d / k)[:, None]) / S


def panel(mat, bone, s, outline, thick=.012, lift=.002, lines=(), lw=.0030, trim=None, tw=.0035, ridge=None, sym=False, seam=(), **k):
    """板。lines: 継ぎ目の線、trim: 縁どりの材質（少し大きい板を下に敷く）"""
    o = [tuple(p) for p in outline]
    if sym: o += [(-u, v) for u, v in o[::-1] if abs(u) > 1e-6]
    if sym: lines = list(lines) + [[(-u, v) for u, v in L] for L in lines if any(abs(u) > 1e-6 for u, _ in L)]
    m.plate(mat, bone, s, o, thick, lift, ridge=ridge, seam=[*seam, *lines], **k)
    if trim: m.plate(trim, bone, s, grow(s, o, tw), thick * .72, lift, ridge=ridge, **{**k, 'crown': 0, 'bevel': min(.0025, thick * .3)})
    S = np.array(s.scale(*np.mean(o, 0))); a = np.array(o) * S; e = np.roll(a, -1, 0) - a; crown, soft = k.get('crown', 0), k.get('soft', .02)

    def height(u, v):  # 板のふくらみに合わせた、線の高さ
        p = np.stack([u * S[0], v * S[1]], -1)[..., None, :]; t = np.clip(((p - a) * e).sum(-1) / (e * e).sum(-1), 0, 1); d = np.linalg.norm(p - a - e * t[..., None], axis=-1).min(-1)
        return crown * (1 - np.exp(-(d / soft) ** 1.5)) + (ridge(u, v) if ridge else 0)
    for x in lines:  # 継ぎ目の線
        q = np.array(x, float); fine = np.concatenate([q[i] + (q[i + 1] - q[i]) * np.linspace(0, 1, max(2, int(np.linalg.norm((q[i + 1] - q[i]) * S) / .008)), endpoint=False)[:, None] for i in range(len(q) - 1)] + [q[-1:]])
        q = fine * S; d = np.gradient(q, axis=0); n = unit(np.c_[-d[:, 1], d[:, 0]]) * lw / 2; uv = np.stack([q + n, q, q - n], 1) / S
        P, N = s.frame(uv[..., 0], uv[..., 1], lambda u, v: height(u, v) + lift + thick + .0007)
        m.grid('Rubber', bone, P, N, uv * S, mirror=k.get('mirror', True))


def strip(mat, bone, s, line, w=.005, thick=.002, lift=.001, **k):
    """線に沿った細い帯"""
    p = np.array(line, float); S = np.array(s.scale(*p.mean(0))); q = p * S; d = np.gradient(q, axis=0); n = unit(np.c_[-d[:, 1], d[:, 0]]) * w / 2
    m.plate(mat, bone, s, np.r_[q + n, (q - n)[::-1]] / S, thick, lift, min(thick, w) * .35, corner=.001, step=.012, **k)


back = lambda L: [(180 - a, b) for a, b in L] + [(180 + a, b) for a, b in L[::-1] if a]
crease = lambda c, w, h: lambda u, v: h * (1 - np.sqrt(((u - c) / w) ** 2 + .0012))
bump = lambda u0, v0, su, sv, h: lambda u, v: h * np.exp(-((u - u0) / su) ** 2 - ((v - v0) / sv) ** 2)
half = lambda L: [((x * k, y, z), d) for (x, y, z), d in L for k in ((1, -1) if x else (1,))]
A = 'Armor'

# ---------- 胴 ----------
torso = loft([(.862, 0, .002, .070, .062, .070, 2), (.90, 0, 0, .118, .092, .104, 2.2), (.97, 0, 0, .160, .108, .126, 2.3), (1.04, 0, 0, .156, .104, .114, 2.4), (1.10, 0, 0, .143, .099, .100, 2.4),
              (1.18, 0, 0, .144, .106, .102, 2.4), (1.28, 0, 0, .166, .122, .120, 2.4), (1.37, 0, 0, .184, .134, .136, 2.45), (1.45, 0, 0, .183, .130, .138, 2.45),
              (1.51, 0, 0, .166, .106, .120, 2.3), (1.56, 0, 0, .118, .084, .096, 2.1), (1.60, 0, 0, .078, .070, .078, 2)])
m.tube('Suit', 'Torso', torso, .862, 1.60, 30, 48, cap=.03, mirror=False)
neck = loft([(1.52, 0, 0, .078, .074, .080, 2), (1.60, 0, .002, .062, .060, .064, 2), (1.72, 0, .004, .058, .056, .060, 2)])
m.tube('Rubber', 'Chest', neck, 1.53, 1.71, 20, 24, h=lambda u, v: .0014 * np.cos((v - 1.53) * 2 * np.pi / .020), mirror=False)
# 胸: 白い大きな板。まん中で左右に分かれ、外側の下に青緑の窓がある
pec = bump(30, 1.455, 36, .050, .006)
panel(A, 'Chest', torso, [(2.0, 1.392), (2.0, 1.478), (12, 1.494), (17, 1.532), (34, 1.534), (52, 1.500), (66, 1.452), (70, 1.412), (58, 1.382), (36, 1.366), (18, 1.386)], .015, bevel=.0045, crown=.005, soft=.018, ridge=pec, trim='Frame', tw=.005,
      lines=[[(63, 1.462), (46, 1.452), (30, 1.424)], [(20, 1.520), (24, 1.492), (40, 1.486)]], lw=.0022)
panel('Frame', 'Chest', torso, [(37, 1.384), (54, 1.397), (66, 1.420), (63, 1.446), (50, 1.436), (37, 1.414)], .004, .0215, bevel=.002, corner=.003, step=.01)
panel('Teal', 'Chest', torso, [(40, 1.391), (53, 1.402), (62.5, 1.421), (60.5, 1.439), (51, 1.430), (40, 1.409)], .003, .0250, bevel=.0015, corner=.003, step=.01)
panel('Frame', 'Chest', torso, [(0, 1.386), (4.5, 1.390), (4.5, 1.470), (0, 1.474)], .013, .002, bevel=.003, sym=True, mirror=False, corner=.003, step=.01, lines=[[(0, 1.390), (0, 1.470)]])
panel('Teal', 'Chest', torso, [(0, 1.476), (6, 1.480), (13, 1.506), (17, 1.545), (0, 1.545)], .017, .002, bevel=.004, sym=True, mirror=False, corner=.005, lines=[[(0, 1.492), (7, 1.496), (11, 1.520)]])
# 胸の下: まん中の金具と、わきへ回りこむ白い小板。下のふちは青緑の帯
panel('Teal', 'Chest', torso, [(0, 1.341), (12, 1.339), (24, 1.322), (40, 1.290), (56, 1.258), (74, 1.262), (76, 1.300), (76, 1.392), (60, 1.380), (36, 1.366), (18, 1.386), (0, 1.392)], .008, .001, bevel=.003, sym=True, mirror=False)
panel('Frame', 'Chest', torso, [(0, 1.346), (12, 1.346), (17, 1.358), (17, 1.378), (11, 1.402), (0, 1.404)], .018, .002, bevel=.005, sym=True, mirror=False, corner=.005, step=.011)
panel(A, 'Chest', torso, [(0, 1.351), (11, 1.351), (14.5, 1.361), (14.5, 1.376), (10, 1.396), (0, 1.398)], .005, .019, bevel=.003, sym=True, mirror=False, corner=.004, step=.01)
panel('Rubber', 'Chest', torso, [(0, 1.362), (6, 1.362), (7, 1.368), (7, 1.384), (5, 1.389), (0, 1.389)], .002, .0235, bevel=.001, sym=True, mirror=False, corner=.003, step=.01)
panel('Frame', 'Chest', torso, [(0, 1.364), (3.4, 1.364), (3.4, 1.378), (0, 1.378)], .002, .0250, bevel=.0008, sym=True, mirror=False, corner=.001, step=.01)
panel(A, 'Chest', torso, [(18.5, 1.352), (19, 1.376), (34, 1.358), (39, 1.354), (33, 1.318), (26, 1.328)], .013, .002, bevel=.004, crown=.002, corner=.004)
panel(A, 'Chest', torso, [(36, 1.315), (42, 1.356), (58, 1.373), (71, 1.384), (72, 1.330), (69, 1.290), (56, 1.271), (46, 1.290)], .014, .002, bevel=.004, crown=.003, corner=.005, lines=[[(50, 1.361), (55, 1.333), (71, 1.337)]], lw=.0022)
panel('Frame', 'Chest', torso, [(58, 1.347), (67, 1.353), (67, 1.362), (58, 1.357)], .003, .0165, bevel=.001, corner=.002, step=.01)
# わきと背中をつなぐ帯
for y in (1.300, 1.350): panel('Strap', 'Chest', torso, [(70, y - .014), (70, y + .014), (122, y + .020), (122, y - .008)], .007, .001, bevel=.002, corner=.002)
# 腹: 区切り線と青緑の光る線
panel('Suit', 'Torso', torso, [(0, 1.286), (13, 1.286), (20, 1.306), (22, 1.333), (0, 1.338)], .007, .001, bevel=.003, crown=.004, soft=.016, sym=True, mirror=False, trim='Rubber', tw=.002)
for s_ in (1, -1):
    for L in ([(1, 1.212), (1, 1.281), (14, 1.281), (22, 1.303), (30, 1.300), (29, 1.236), (23, 1.240), (14, 1.212)], [(1, 1.120), (1, 1.206), (15, 1.206), (24, 1.234), (29, 1.230), (28, 1.120)]): panel('Suit', 'Torso', torso, [(a * s_, b) for a, b in L], .006, .001, bevel=.003, crown=.005, soft=.018, mirror=False, trim='Rubber', tw=.002)
strip('Light', 'Torso', torso, [(4, 1.2085), (14.5, 1.2085), (23.5, 1.2365), (29.5, 1.2325)], .0032, .0055, .0025)
strip('Light', 'Torso', torso, [(40, 1.288), (36.5, 1.250), (33, 1.190), (31.5, 1.122)], .0040, .003)
for L in ([(44, 1.276), (50, 1.226), (66, 1.196), (90, 1.190)], [(42, 1.140), (56, 1.172), (74, 1.168), (88, 1.130)], [(90, 1.262), (100, 1.200), (98, 1.130)]): strip('Rubber', 'Torso', torso, L, .003, .0012)
# 背中: 白い板と、青緑・暗い色の背骨
panel(A, 'Chest', torso, [(108, 1.420), (112, 1.480), (132, 1.526), (158, 1.536), (176, 1.530), (176, 1.400), (168, 1.372), (150, 1.372), (132, 1.338), (114, 1.352)], .014, bevel=.0045, crown=.007, soft=.022, trim='Frame', tw=.004, lines=[[(112, 1.452), (134, 1.440), (150, 1.404), (150, 1.375)], [(134, 1.522), (146, 1.478), (175, 1.470)]], lw=.0022)
panel('Teal', 'Chest', torso, [(112, 1.345), (132, 1.332), (150, 1.366), (158, 1.366), (140, 1.286), (122, 1.268), (108, 1.292)], .008, bevel=.003, crown=.002)
panel(A, 'Chest', torso, [(118, 1.310), (126, 1.336), (138, 1.330), (132, 1.296)], .006, .008, bevel=.002, corner=.003, step=.01)
panel('Teal', 'Chest', torso, back([(0, 1.322), (12, 1.322), (19, 1.350), (17, 1.368), (0, 1.368)]), .011, bevel=.003, mirror=False, lines=[[(170, 1.354), (190, 1.354)]])
for i, y in enumerate((1.286, 1.244, 1.202, 1.160)): panel('Boot', 'Torso', torso, back([(0, y - .016), (10, y - .010), (17 - i, y + .010), (14 - i, y + .026), (0, y + .020)]), .009, bevel=.003, crown=.003, mirror=False, corner=.004)
for L in ([(158, 1.300), (150, 1.220), (153, 1.130)], [(128, 1.258), (132, 1.190), (126, 1.125)]): strip('Rubber', 'Torso', torso, L, .003, .0012)
# 右肩（-X 側）のベルトと留め具
m.only = 'L'
strap = Surface(lambda u, v: np.stack([.118 + u + 0 * v, 1.424 + .134 * np.cos(np.radians(v)) - .50 * u, .118 * np.sin(np.radians(v)) - .002], -1), lambda u, v: np.stack([.10 + 0 * u, 1.40 + 0 * u, 0 * u], -1), eps=(.0005, .05))
m.plate('Strap', 'Chest', strap, [(-.022, -68), (.022, -68), (.022, 72), (-.022, 72)], .008, 0, .003, step=.012)
for a in (1, -1):
    m.plate('Frame', 'Chest', strap, [(-.027, a * 42), (.027, a * 42), (.027, a * 58), (-.027, a * 58)], .015, 0, .003, corner=.004, step=.01)
    m.plate('Strap', 'Chest', strap, [(-.019, a * 45), (.019, a * 45), (.019, a * 55), (-.019, a * 55)], .003, .0135, .001, corner=.002, step=.01)
m.plate('Frame', 'Chest', strap, [(-.021, 62), (.021, 62), (.018, 82), (-.018, 82)], .012, 0, .003, corner=.004, step=.01)
m.only = None

# ---------- 腰 ----------
m.plate('Strap', 'Hips', torso, [(8, 1.058), (8, 1.106), (90, 1.108), (178.6, 1.106), (178.6, 1.058), (90, 1.060)], .013, .001, .0035, crown=.001)
panel('Frame', 'Hips', torso, [(0, 1.050), (13, 1.050), (15, 1.056), (15, 1.108), (13, 1.114), (0, 1.114)], .019, .001, bevel=.004, corner=.003, sym=True, mirror=False, lines=[[(8.5, 1.051), (8.5, 1.113)]])
panel('Frame', 'Hips', torso, [(0, 1.058), (2.5, 1.058), (4.5, 1.070), (4.5, 1.094), (2.5, 1.106), (0, 1.106)], .004, .019, bevel=.0015, corner=.002, sym=True, mirror=False, step=.008)
for a in (24, 158): panel('Frame', 'Hips', torso, [(a, 1.053), (a, 1.111), (a + 6, 1.111), (a + 6, 1.053)], .017, .001, bevel=.003, corner=.003)
# 左右のポーチ。ふたと留め具つき
m.raw = True
for z0, yaw_, wd in ((.066, 44, .076), (-.050, 112, .070)):
    a = np.radians(yaw_); out_ = V(np.sin(a), 0, np.cos(a)); sd = V(np.cos(a), 0, -np.sin(a)); c = V(.122 if yaw_ < 90 else .146, 1.085, 0) + V(0, 0, z0); H = wd / 2
    box = Surface(lambda u, v, c=c, sd=sd, o=out_: c + u[..., None] * sd + v[..., None] * Y + 0 * o, lambda u, v, c=c, sd=sd, o=out_: c + u[..., None] * sd + v[..., None] * Y - o, eps=(.0005, .0005))
    m.plate('Pouch', 'Hips', box, [(-H, -.056), (H, -.056), (H, .060), (-H, .060)], .044, 0, .008, corner=.012, step=.014)
    m.plate('Pouch', 'Hips', box, [(-H - .003, .010), (-H * .5, -.006), (H * .5, -.006), (H + .003, .010), (H + .003, .064), (-H - .003, .064)], .052, 0, .006, corner=.008, step=.014)
    m.plate('Frame', 'Hips', box, [(-.010, -.016), (.010, -.016), (.010, .012), (-.010, .012)], .056, 0, .002, corner=.003, step=.01)
m.raw = False
for L in ([(20, 1.040), (30, .985), (28, .930)], [(150, 1.030), (128, .985), (112, .950)]): strip('Rubber', 'Hips', torso, L, .003, .0012)
strip('Rubber', 'Hips', torso, [(7, 1.045), (7, .985), (5, .955), (0, .950)], .003, .0012); strip('Rubber', 'Hips', torso, [(180, 1.045), (180, .960), (180, .900)], .003, .0012, mirror=False)
strip('Strap', 'Hips', torso, [(30, 1.052), (44, 1.012), (64, .970)], .026, .006, .001)
panel('Frame', 'Hips', torso, [(29, 1.030), (36, 1.046), (42, 1.034), (35, 1.018)], .010, .001, bevel=.002, corner=.002, step=.01)

# ---------- 頭 ----------
HC = V(0, 1.772, -.002)


def head(d):
    x, y, z = d[..., 0], d[..., 1], d[..., 2]; low = np.clip(-y, 0, 1); fr = .5 + .5 * np.tanh(3 * z); bk = 1 - fr
    hy = np.clip(y, 0, 1); X_ = x * .101 * (1 + .30 * hy * (1 - hy)) * (1 - .34 * low ** 1.6 * fr - .14 * low ** 2 * bk)
    Z_ = z * (.121 * fr + .127 * bk) * (1 - .36 * low ** 1.6 * bk) + .026 * low ** 1.5 * fr - .010 * np.clip(y, 0, 1) ** 2
    return HC + 1.03 * np.stack([X_, y * np.where(y > 0, .148, .152), Z_], -1)


face, ear, crown, rear = dome(head, HC, Z, Y), dome(head, HC, X, Y), dome(head, HC, Y, -Z), dome(head, HC, -Z, Y)
t, l = np.meshgrid(np.linspace(0, 2 * np.pi, 57), np.linspace(-1.5605, 1.5605, 33)); e = 1e-3
dirs = lambda t, l: np.stack([np.sin(l), np.cos(l) * np.sin(t), np.cos(l) * np.cos(t)], -1)
P = head(dirs(t, l)); N = unit(np.cross(head(dirs(t + e, l)) - P, head(dirs(t, l + e)) - P)); N *= np.sign((N * (P - HC)).sum(-1, keepdims=True))
m.grid('Steel', 'Helmet', P, N, np.dstack([t * .12, l * .10]), mirror=False)
# ひたいの白い板（まん中が切りこみ）と、頭の上へのびる白い帯
brow = crease(0, 60, .010)
panel(A, 'Helmet', face, [(0, -4), (15, 2.5), (38, 11), (58, 18), (70, 26), (72, 38), (56, 42), (40, 50), (29, 50), (17, 32), (0, 31)], .010, .001, bevel=.0035, crown=.002, soft=.014, sym=True, mirror=False, step=.0115, ridge=brow, seam=[[(0, -3), (0, 30)]], trim='Rubber', tw=.001,
      lines=[[(40, 49), (40, 36), (70, 30)]], lw=.002)
panel('Steel', 'Helmet', crown, [(0, -57), (14, -55), (23, -36), (22, 10), (18, 62), (0, 66)], .010, .001, bevel=.0035, crown=.002, soft=.014, sym=True, mirror=False, step=.0125, trim='Rubber', tw=.002, lines=[[(0, 22), (21, 22)]], lw=.002)
panel(A, 'Helmet', crown, [(28, -30), (42, -24), (43, 14), (36, 50), (23, 56), (27, 10)], .007, .001, bevel=.003, crown=.002, soft=.012, step=.012, trim='Rubber', tw=.002)
panel('Steel', 'Helmet', crown, [(47, -22), (60, -28), (68, -12), (64, 16), (50, 46), (40, 51), (47, 14)], .006, .001, bevel=.003, crown=.002, soft=.012, step=.012)
# V字に光る目
panel('Rubber', 'Helmet', face, [(0, -24), (20, -15), (44, -2), (62, 6), (62, 17), (38, 10), (15, 2), (0, -5)], .003, .001, bevel=.001, sym=True, mirror=False, step=.01, corner=.002)
panel('Glow', 'Helmet', face, [(0, -18), (18, -9.5), (40, 1.5), (56, 9), (55, 13.5), (36, 7.5), (15, -1), (0, -8)], .0035, .0038, bevel=.0014, sym=True, mirror=False, corner=.002, step=.008, crown=.001, soft=.004)
# 口もとの暗い面と、ほおの白い板
panel('Steel', 'Helmet', face, [(0, -23), (19, -14), (45, -1), (54, -2), (48, -20), (36, -40), (20, -58), (13, -66), (0, -67)], .009, .001, bevel=.003, crown=.003, soft=.014, sym=True, mirror=False, ridge=crease(0, 34, .008), seam=[[(0, -66), (0, -24)]], step=.011, trim='Rubber', tw=.002, lines=[[(19, -15), (17, -40), (11, -58), (0, -58)], [(44, -4), (34, -24), (20, -44)]], lw=.002)
panel('Frame', 'Helmet', face, [(0, -59), (7, -59), (9, -65), (6, -71), (0, -72)], .008, .008, bevel=.002, sym=True, mirror=False, corner=.003, step=.009)
panel(A, 'Helmet', face, [(58, -1), (74, -4), (74, -22), (62, -40), (44, -57), (25, -68), (22, -62), (37, -45), (50, -24)], .009, .001, bevel=.003, crown=.002, step=.011, trim='Rubber', tw=.002, lines=[[(51, -28), (64, -30)]], lw=.002)
panel('Steel', 'Helmet', ear, [(-36, 22), (-14, 34), (20, 36), (36, 20), (40, -20), (20, -42), (-12, -44), (-20, -26), (-30, -6)], .006, .001, bevel=.003, crown=.001, soft=.012)
# 後頭部: 横に分かれた暗い装甲と小さな金具
panel('Steel', 'Helmet', rear, [(0, 9), (40, 10), (62, 12), (58, 34), (36, 46), (0, 49)], .009, .001, bevel=.0035, crown=.003, soft=.016, sym=True, mirror=False, trim='Rubber', tw=.002)
panel('Steel', 'Helmet', rear, [(0, -18), (34, -16), (62, -12), (62, 7), (40, 5), (22, 4), (16, -2), (0, -2)], .010, .001, bevel=.0035, crown=.003, soft=.014, sym=True, mirror=False, trim='Rubber', tw=.002)
panel('Steel', 'Helmet', rear, [(0, -46), (30, -44), (54, -34), (60, -16), (34, -21), (0, -23)], .007, .001, bevel=.003, crown=.003, soft=.014, sym=True, mirror=False, trim='Rubber', tw=.002)
panel('Frame', 'Helmet', rear, [(0, 0), (13, 0), (16, 4), (13, 9), (0, 9)], .012, .001, bevel=.003, sym=True, mirror=False, corner=.003, step=.01)
eo, ea = V(.0935, 1.768, -.022), unit(V(1, .02, -.10))
m.lathe('Steel', 'Helmet', eo, ea, [(.040, -.02), (.040, .012), (.036, .017), (.030, .017), (.028, .012), (.028, .004)], 44)
m.lathe('Frame', 'Helmet', eo, ea, [(.0285, .006), (.0262, .013), (.0240, .008)], 44)
m.lathe('Steel', 'Helmet', eo, ea, [(.0245, .004), (.0235, .015), (.018, .019), (.0004, .020)], 40)
m.raw = True
# 耳から後ろ上へのびる羽根
spike('Fin', 'Helmet', [(.1030, 1.752, .006), (.1085, 1.812, -.030), (.1120, 1.870, -.078), (.1100, 1.935, -.140)], (.018, .022, .017, 0), (.0060, .0070, .0055, 0), (0, .62, .78), n=18)
m.raw = False

# ---------- 脚 ----------
hx = .109
thigh = loft([(.49, hx, 0, .050, .052, .052, 2.1), (.56, hx, .002, .058, .062, .060, 2.2), (.66, hx, .003, .068, .076, .072, 2.2), (.78, hx, .002, .080, .088, .086, 2.2),
              (.88, hx, 0, .087, .092, .097, 2.2), (.96, hx - .002, 0, .084, .086, .098, 2.2), (1.03, hx - .006, 0, .066, .066, .080, 2.1)])
m.tube('Suit', 'ThighR', thigh, .50, 1.02, 18, 32, cap=.03)
panel('Teal', 'ThighR', thigh, [(56, .930), (74, .962), (110, .962), (128, .920), (128, .730), (112, .684), (72, .684), (56, .740)], .008, .001, bevel=.003)
panel(A, 'ThighR', thigh, [(50, .920), (68, .968), (104, .968), (122, .915), (122, .740), (106, .692), (74, .688), (52, .742)], .014, .006, bevel=.0045, crown=.006, soft=.022, trim='Frame', tw=.003, lines=[[(51, .890), (66, .872), (66, .772), (53, .752)], [(70, .966), (80, .930), (104, .930), (120, .905)]], lw=.0022)
# 太ももの小箱
panel('Teal', 'ThighR', thigh, [(76, .800), (76, .922), (110, .922), (110, .800)], .008, .023, bevel=.003, corner=.005)
panel('Pouch', 'ThighR', thigh, [(79, .786), (79, .908), (107, .908), (107, .786)], .024, .026, bevel=.005, corner=.006, lines=[[(80, .872), (106, .872)], [(80, .826), (106, .826)]])
panel('Frame', 'ThighR', thigh, [(88, .880), (88, .914), (98, .914), (98, .880)], .004, .049, bevel=.0015, corner=.002, step=.01)
# ももを巻くベルト
ring_ = np.linspace(-177, 177, 13); tilt = lambda u: .008 * np.sin(np.radians(u)); panel('Strap', 'ThighR', thigh, [(u, .832 + tilt(u)) for u in ring_] + [(u, .864 + tilt(u)) for u in ring_[::-1]], .007, .001, bevel=.002, corner=.001)
panel('Frame', 'ThighR', thigh, [(14, .828), (14, .874), (26, .876), (26, .830)], .010, .001, bevel=.002, corner=.003, step=.01)
for L in ([(10, .960), (18, .880)], [(16, .820), (12, .760), (-8, .708), (-46, .690)], [(36, .740), (30, .700), (10, .664)], [(150, .940), (160, .800), (150, .700), (128, .664)], [(-50, .930), (-44, .870)], [(200, .905), (212, .800), (204, .690)]): strip('Rubber', 'ThighR', thigh, L, .003, .0012)
panel('Light', 'ThighR', thigh, [(-4, .690), (-1, .680), (13, .680), (17, .690), (11, .687), (1, .687)], .002, .001, bevel=.0008, corner=.0008, step=.006)
panel('Rubber', 'ThighR', thigh, [(-50, .590), (-46, .612), (-20, .632), (22, .632), (48, .614), (52, .590), (20, .606), (-18, .606)], .008, bevel=.0035)
knee = V(hx, .54, 0)
m.sphere('Suit', 'ShinR', knee, .0600, ribs=13, depth=.030)
shin = loft([(.07, hx, 0, .040, .044, .044, 2.1), (.14, hx, 0, .042, .046, .046, 2.1), (.22, hx, -.002, .047, .050, .056, 2.2), (.32, hx, -.006, .056, .055, .078, 2.2),
             (.42, hx, -.004, .060, .058, .080, 2.2), (.49, hx, 0, .056, .057, .062, 2.1), (.54, hx, 0, .046, .048, .046, 2)])
m.tube('Boot', 'ShinR', shin, .07, .535, 16, 28, cap=.02)
panel(A, 'ShinR', shin, [(0, .440), (22, .442), (40, .482), (62, .506), (82, .492), (88, .440), (82, .372), (68, .318), (60, .230), (66, .176), (62, .150), (34, .140), (0, .146)], .013, bevel=.0045, crown=.003, soft=.014, sym=True, trim='Frame', tw=.0025,
      ridge=lambda u, v: .012 * (1 - np.sqrt((np.maximum(np.abs(u) - 17, 0) / 45) ** 2 + .001)), lines=[[(18, .440), (16, .260), (17, .146)], [(20, .400), (52, .352), (66, .320)]], lw=.0022)
panel('Teal', 'ShinR', shin, [(0, .396), (15, .396), (17, .432), (0, .432)], .004, .0300, bevel=.0015, corner=.003, sym=True, step=.01)
for u in (64, -64): panel('Frame', 'ShinR', shin, [(u - 6, .404), (u - 6, .428), (u + 6, .432), (u + 6, .408)], .003, .019, bevel=.001, corner=.003, step=.01)
panel('Teal', 'ShinR', shin, back([(0, .352), (14, .352), (24, .318), (50, .320), (80, .384), (92, .440), (90, .494), (62, .506), (34, .488), (22, .470), (0, .470)]), .012, bevel=.004, crown=.007, soft=.022, trim='Rubber', tw=.002)
panel('Frame', 'ShinR', shin, back([(0, .336), (12, .336), (10, .347), (0, .347)]), .008, bevel=.002, corner=.002, step=.01)
panel('Teal', 'ShinR', shin, back([(0, .140), (80, .140), (84, .186), (40, .190), (0, .186)]), .009, bevel=.003, trim='Rubber', tw=.002)
kshape = lambda g: facets(knee, half([((.40, .34, 1), .079 + g), ((.40, -.42, 1), .078 + g), ((0, 0, 1), .078 + g), ((1, .0, .42), .064 + g), ((.3, 1, .3), .092 + g), ((.3, -1, .3), .086 + g)]), 22)
kd = lambda g: dome(kshape(g), knee, V(0, .06, 1), Y)
panel('Rubber', 'ShinR', kd(-.010), [(0, 72), (30, 66), (62, 24), (60, -20), (32, -66), (0, -72)], .007, 0, bevel=.003, sym=True, step=.012)
panel(A, 'ShinR', kd(-.004), [(0, 59), (21, 57), (46, 20), (46, -12), (25, -54), (0, -57)], .012, 0, bevel=.004, sym=True, corner=.004, step=.009, trim='Frame', tw=.0025, lines=[[(18, 56), (23, 12), (17, -54)], [(-23, 4), (23, 4)]], lw=.002)
panel('Teal', 'ShinR', kd(-.004), [(0, 30), (13, 30), (15, 47), (0, 48)], .003, .0115, bevel=.001, sym=True, corner=.002, step=.008)
panel('Frame', 'ShinR', kd(-.004), [(0, -50), (9, -50), (9, -34), (0, -32)], .003, .0125, bevel=.001, sym=True, corner=.003, step=.008)

# ---------- 足 ----------
m.sphere('Rubber', 'BootR', V(hx, .10, 0), .049)
boot = loft([(-.083, 0, .052, .028, .034, .034, 2.3), (-.070, 0, .052, .040, .052, .038, 2.4), (-.035, 0, .054, .046, .066, .040, 2.4), (.005, 0, .054, .048, .066, .040, 2.4), (.045, 0, .050, .049, .054, .036, 2.4),
             (.090, 0, .044, .052, .042, .030, 2.4), (.135, 0, .040, .053, .036, .026, 2.4), (.175, 0, .037, .046, .031, .023, 2.3), (.203, 0, .034, .030, .020, .019, 2.2)], axis=Z, front=Y, side=X, origin=(hx, 0, 0))
m.tube('Boot', 'BootR', boot, -.083, .205, 22, 34, cap=.016)
cuff = loft([(.085, hx, -.004, .049, .056, .054, 2.2), (.125, hx, -.004, .049, .053, .054, 2.2), (.168, hx, -.004, .050, .052, .056, 2.2)])
m.tube('Boot', 'BootR', cuff, .088, .150, 6, 28, cap=.008)
panel(A, 'BootR', boot, [(-74, .004), (-40, .010), (0, .014), (40, .010), (74, .004), (78, .046), (48, .070), (22, .080), (-22, .080), (-48, .070), (-78, .046)], .012, bevel=.004, crown=.003, trim='Frame', tw=.0025, lines=[[(-24, .014), (-20, .079)], [(24, .014), (20, .079)]], lw=.002, ridge=crease(0, 70, .006))
panel('Boot', 'BootR', boot, [(-60, .104), (0, .110), (60, .104), (66, .150), (46, .186), (0, .196), (-46, .186), (-66, .150)], .004, .001, bevel=.002, crown=.003, soft=.014)
for L in ([(-84, .096), (-40, .100), (0, .102), (40, .100), (84, .096)], [(70, -.004), (78, -.060)], [(-70, -.004), (-78, -.060)]): strip('Rubber', 'BootR', boot, L, .003, .0014)
heel = dome(ball((hx, .058, -.030), (.0455, .056, .0545)), (hx, .058, -.030), -Z, Y)
panel('Boot', 'BootR', heel, [(0, 46), (26, 44), (52, 22), (64, -8), (60, -34), (0, -38)], .005, .001, bevel=.002, sym=True, crown=0, trim='Rubber', tw=.002)
sole = [(-.024, -.084), (.024, -.084), (.043, -.062), (.047, -.010), (.048, .045), (.056, .100), (.057, .145), (.045, .190), (.018, .2115), (-.018, .2115), (-.043, .190), (-.054, .145), (-.053, .100), (-.046, .045), (-.046, -.010), (-.043, -.062)]
for y, th, g in ((.0025, .012, .93), (.0145, .011, .91)): m.plate('Rubber', 'BootR', plane((hx, y, 0), X, Z, Y), [(a * g, b * .98) for a, b in sole], th, 0, .003, corner=.014)
m.plate('Rubber', 'BootR', plane((hx, .0030, 0), X, Z, -Y), sole, .0030, 0, .001, corner=.014, step=.05)
for z in np.arange(-.065, .19, .030):  # 靴底のみぞ
    for sx in (-1, 1): m.plate('Rubber', 'BootR', plane((hx + sx * np.interp(z, [-.08, .05, .12, .2], [.0385, .0425, .0500, .0340]), .008, z), Z, Y, V(sx, 0, 0)), [(-.010, -.007), (.010, -.007), (.008, .007), (-.008, .007)], .004, 0, .001, corner=.002, step=.02)

# ---------- 腕 ----------
ax = rig.ARM_X; sh = V(ax, 1.477, 0)
upper = loft([(1.16, ax, 0, .041, .043, .043, 2.1), (1.22, ax, 0, .047, .050, .050, 2.1), (1.30, ax, 0, .054, .060, .058, 2.1), (1.39, ax, 0, .059, .065, .064, 2.1), (1.47, ax, 0, .057, .062, .062, 2.1), (1.535, ax, 0, .040, .044, .044, 2)])
m.tube('Suit', 'ArmR', upper, 1.165, 1.535, 20, 28, cap=.022, h=lambda u, v: .0022 * np.sin(v * 190 + np.sin(np.radians(u)) * 2.4) * np.exp(-((v - 1.215) / .040) ** 2))
m.sphere('Suit', 'ArmR', sh, .063)
for L in ([(20, 1.44), (34, 1.38), (18, 1.24)], [(160, 1.44), (146, 1.38), (165, 1.24)]): strip('Rubber', 'ArmR', upper, L, .003, .0012)
# 二の腕: 青緑の板と、巻いた帯
panel('Teal', 'ArmR', upper, [(34, 1.316), (34, 1.404), (146, 1.404), (146, 1.316), (118, 1.300), (62, 1.300)], .009, .001, bevel=.0035, crown=.005, soft=.02, trim='Rubber', tw=.002, lines=[[(36, 1.336), (90, 1.326), (144, 1.336)]], lw=.002)
panel('Strap', 'ArmR', upper, [(u, 1.318) for u in np.linspace(-205, 30, 9)] + [(u, 1.344) for u in np.linspace(30, -205, 9)], .006, .001, bevel=.002, corner=.001)
both = lambda L: [((x, y, z * k), d) for (x, y, z), d in L for k in ((1, -1) if z else (1,))]
pad = lambda g: dome(facets(sh, both([((1, .30, 0), .080 + g), ((1, -.45, .30), .084 + g), ((.55, 1, 0), .080 + g), ((.55, .15, 1), .086 + g), ((.7, .8, .6), .084 + g)]), 13), sh, V(1, .30, 0), Y)
m.only = 'L'  # 大きな肩当ては、マントのない右肩だけ
po = [(0, -58), (22, -56), (38, -44), (58, -26), (66, 2), (58, 34), (40, 60), (20, 72), (0, 74)]
panel('Rubber', 'PadR', pad(-.006), [(a * 1.08, b * 1.05) for a, b in po], .007, 0, bevel=.003, sym=True, step=.014)
panel(A, 'PadR', pad(.000), po, .015, 0, bevel=.005, crown=.005, soft=.020, sym=True, step=.012, trim='Frame', tw=.003, lines=[[(18, -56), (20, -20), (44, 8), (62, 12)], [(20, 70), (26, 40), (56, 32)], [(-26, 40), (26, 40)]], lw=.0022)
panel('Teal', 'PadR', pad(.000), [(-15, -55), (15, -55), (16, -28), (-16, -28)], .004, .0185, bevel=.002, corner=.004, step=.01)
for s_ in (1, -1): panel('Frame', 'PadR', pad(.000), [(s_ * 42, -14), (s_ * 50, -12), (s_ * 51, 0), (s_ * 43, 0)], .003, .0185, bevel=.001, corner=.004, step=.008)
m.only = None
el = V(ax, 1.182, 0)
m.sphere('Suit', 'ElbowR', el, .0480, ribs=11, depth=.030, nu=32, nv=12)
fore = loft([(.925, ax, 0, .030, .033, .033, 2.2), (.97, ax, 0, .034, .038, .037, 2.2), (1.05, ax, 0, .044, .048, .047, 2.2), (1.12, ax, 0, .049, .053, .052, 2.2), (1.18, ax, 0, .043, .045, .045, 2.1), (1.23, ax, 0, .045, .047, .047, 2.1)])
m.tube('Suit', 'ElbowR', fore, .93, 1.175, 10, 26, cap=.015)
panel('Teal', 'ElbowR', fore, [(20, 1.110), (28, 1.140), (156, 1.140), (166, 1.100), (158, .972), (26, .972)], .006, .001, bevel=.003)
panel(A, 'ElbowR', fore, [(28, 1.060), (30, 1.118), (54, 1.150), (70, 1.200), (108, 1.204), (126, 1.160), (150, 1.116), (152, 1.050), (138, .996), (140, .968), (44, .968), (46, 1.000)], .014, .004, bevel=.0045, crown=.003, soft=.014, trim='Frame', tw=.0025, ridge=crease(90, 80, .007), lines=[[(32, 1.100), (58, 1.090), (62, 1.000), (60, .970)], [(148, 1.100), (124, 1.090), (120, 1.000), (122, .970)]], lw=.0022)
panel('Rubber', 'ElbowR', fore, [(78, 1.012), (78, 1.098), (104, 1.098), (104, 1.012)], .003, .0205, bevel=.001, corner=.003, step=.008, ridge=crease(90, 80, .007))
panel('Teal', 'ElbowR', fore, [(81, 1.017), (81, 1.093), (101, 1.093), (101, 1.017)], .004, .0215, bevel=.0015, corner=.003, step=.008, ridge=crease(90, 80, .007))
panel('Teal', 'ElbowR', fore, [(76, 1.158), (78, 1.194), (102, 1.190), (106, 1.150)], .003, .0205, bevel=.001, corner=.003, step=.008, ridge=crease(90, 80, .007))
panel('Strap', 'ElbowR', fore, [(-172, 1.084), (-172, 1.108), (-90, 1.112), (22, 1.108), (22, 1.084), (-90, 1.088)], .006, .001, bevel=.002, corner=.001)
panel('Frame', 'ElbowR', fore, [(-176, .944), (-176, .970), (-90, .972), (0, .972), (90, .972), (176, .970), (176, .944), (90, .942), (0, .942), (-90, .942)], .011, .001, bevel=.0035, crown=.001, lines=[[(-175, .957), (175, .957)]])
ed = dome(ball(el, (.050, .056, .052)), el, V(.10, 0, -1), Y)
panel('Teal', 'ElbowR', ed, [(0, 62), (24, 56), (42, 20), (42, -20), (26, -52), (0, -56)], .010, 0, bevel=.0035, crown=.003, sym=True, step=.012, trim='Frame', tw=.0025, lines=[[(-20, 54), (-22, -50)], [(20, 54), (22, -50)]], lw=.002)

# ---------- 手 ----------
hand = loft([(.836, ax, .008, .013, .038, .042, 2.7), (.862, ax, .008, .0180, .043, .045, 2.7), (.895, ax, .004, .0200, .040, .041, 2.6), (.925, ax, 0, .022, .031, .031, 2.4), (.948, ax, 0, .024, .027, .027, 2.2)])
m.tube('Boot', 'HandR', hand, .838, .950, 8, 26, cap=.009)
panel(A, 'HandR', hand, [(48, .872), (90, .864), (132, .872), (128, .914), (114, .930), (66, .930), (52, .914)], .008, bevel=.003, crown=.003, soft=.01, trim='Frame', tw=.002, lines=[[(50, .898), (130, .898)]], lw=.002)


def bone_tube(mat, bone, p, q, r, side):
    """2点をむすぶ指の節"""
    p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); a = (q - p) / L; f = unit(np.cross(a, side)); s = np.cross(f, a)
    seg = loft([(-r * .55, 0, 0, r * .80, r * .82, r * .82, 2.1), (L * .25, 0, 0, r, r, r, 2.2), (L * .75, 0, 0, r * .95, r * .96, r * .96, 2.2), (L + r * .5, 0, 0, r * .74, r * .76, r * .76, 2.1)], axis=a, front=f, side=s, origin=p)
    m.tube(mat, bone, seg, -r * .55, L + r * .5, 5, 14, cap=r * .6, mirror=False)


# 弦を引く右手（-X）: 節ごとに骨がある
for name, (p, pts, r) in rig.FREE_FINGERS.items():
    if name[0] == 'F': m.sphere('Frame', 'HandL', p + V(-.012, .005, 0), .0066, nu=14, nv=7, mirror=False)
    for k, q in enumerate(pts): bone_tube('Boot', name + ('', 'b', 'c')[k], p, q, r * (1 - .08 * k), X); p = q
# 弓をにぎる左手（+X）。にぎりの軸のまわりに指を巻く
D, GC = rig.BOW_A, rig.GRIP
for j, z in enumerate((.054, .024, -.006, -.034)):
    r = (.0128, .0132, .0128, .0116)[j]; c = V(GC[0], GC[1], z); R = .0170 + r; pts = [c + R * V(np.cos(np.radians(k)), -np.sin(np.radians(k)), 0) for k in (-22, 50, 122, 190)]
    bone_tube('Boot', 'HandR', V(ax, .872, z * .9 + .003), pts[0], r, X)
    for k in range(3): bone_tube('Boot', 'HandR', pts[k], pts[k + 1], r * (1 - .06 * k), D)
    m.sphere('Frame', 'HandR', pts[0] + V(.0095, .001, 0), .0068, nu=14, nv=7, mirror=False)
c = V(GC[0], GC[1], .070); pts = [V(ax - .008, .905, .034), V(ax - .028, .880, .052), c + .029 * unit(V(-.55, .80, .1)), c + .029 * unit(V(-.98, -.1, .15))]
for k in range(3): bone_tube('Boot', 'HandR', pts[k], pts[k + 1], .0132 * (1 - .06 * k), D if k else X)

# ---------- 弓 ----------
W_ = rig.BOW_W; bow = rig.bow
for g, limb_ in ((1, 'BowU'), (-1, 'BowD')):
    at = lambda L: [bow(g * a, s) for a, s in L]; k = dict(mirror=False)
    # にぎりから先へ二またに分かれ、また合わさる枠
    sweep('Riser', 'HandR', at([(.050, .000), (.085, .016), (.120, .046), (.160, .062), (.215, .066)]), W_, (.0150, .0140, .0125, .0130, .0150), (.0125, .0085, .0075, .0080, .0110), n=26, **k)
    sweep('Riser', 'HandR', at([(.066, -.004), (.100, -.004), (.135, .010), (.165, .034), (.195, .046)]), W_, (.0130, .0115, .0105, .0115, .0130), (.0090, .0065, .0060, .0070, .0110), n=26, **k)
    sweep('Riser', 'HandR', at([(.104, .030), (.122, .004)]), W_, .0085, .0055, n=4, **k)
    for q in ((.082, .006), (.150, .050), (.196, .056)): m.raw = True; m.lathe('Frame', 'HandR', bow(g * q[0], q[1]) - W_ * .019, W_, [(.0004, 0), (.0062, 0), (.0072, .002), (.0072, .036), (.0062, .038), (.0004, .038)], 18, **k); m.raw = False
    # 外がわの明るい板
    sweep('Armor', 'HandR', at([(.140, .084), (.190, .088), (.240, .086), (.290, .074)]), W_, (.012, .019, .020, .012), (.0045, .0065, .0060, .0035), n=18, **k)
    sweep('Light', 'HandR', at([(.180, .0935), (.215, .0935), (.245, .0915)]), W_, .006, .0022, n=8, **k)
    # しなる腕。先が外へ反りかえる
    LP = [(.170, .056), (.230, .061), (.300, .044), (.365, .006), (.420, -.044), (.470, -.100), (.508, -.136), (.545, -.150), (.572, -.146)]
    sweep('Limb', limb_, at(LP), W_, (.0160, .0175, .0180, .0170, .0155, .0135, .0115, .0100, .0060), (.0090, .0085, .0072, .0064, .0058, .0054, .0052, .0050, .0030), n=52, **k)
    sweep('Teal', limb_, at([(a, s + .0052) for a, s in LP[2:6]]), W_, (.0095, .0105, .0095, .0070), .0036, n=24, **k)
    sweep('Light', limb_, at([(.335, .0345), (.372, .0105), (.405, -.0195)]), W_, (.0012, .0028, .0012), .0036, n=10, **k)
    sweep('Riser', limb_, at([(.478, -.108), (.508, -.136), (.545, -.150), (.574, -.146)]), W_, (.0150, .0135, .0115, .0070), (.0075, .0072, .0062, .0040), n=18, **k)
    # 光る弦（先は腕に、まん中は弦の骨につく）
    sweep('Glow', 'String', [bow(rig.NOCK, rig.STRING), bow(g * rig.TIP[0], rig.TIP[1])], W_, .0021, .0021, sharp=2, n=2, rings=8, **k)
m.raw = True
grip = loft([(-.066, 0, 0, .0150, .0165, .0165, 2.6), (-.030, 0, 0, .0145, .0160, .0160, 2.4), (.010, 0, 0, .0150, .0170, .0170, 2.4), (.066, 0, 0, .0155, .0170, .0170, 2.6)], axis=D, front=rig.BOW_S, side=W_, origin=GC)
m.tube('Strap', 'HandR', grip, -.064, .064, 40, 26, cap=.004, h=lambda u, v: .0009 * np.cos(v * 2 * np.pi / .011), mirror=False)
m.raw = False
# 光の矢。弦にかかる所を先頭に、飛ぶ向きへのびる（ふだんは骨の大きさが 0 に近く、見えない）
n0 = bow(rig.NOCK, rig.STRING); S_ = rig.BOW_S; pt = lambda d, a=0., w=0.: n0 + S_ * d + D * a + W_ * w
sweep('Glow', 'Arrow', [pt(.0), pt(.74)], W_, .0030, .0030, sharp=2, n=3, rings=10, mirror=False)
for o_ in (D, W_): spike('Glow', 'Arrow', [pt(.70), pt(.735), pt(.83)], (.004, .015, 0), (.003, .004, 0), o_, mirror=False, n=10)
for a in (90, 210, 330):
    o_ = np.cos(np.radians(a)) * D + np.sin(np.radians(a)) * W_; spike('Light', 'Arrow', [pt(.03) + o_ * .012, pt(.08) + o_ * .012, pt(.17) + o_ * .004], (.011, .012, 0), (.0012, .0012, 0), o_, mirror=False, n=8)

# ---------- えりと、フードのふくらみ ----------
u = np.linspace(0, 360, 97); c_ = np.cos(np.radians(u)); s_ = np.sin(np.radians(u)); fr, bk = np.clip(c_, 0, 1) ** 1.4, np.clip(-c_, 0, 1) ** 1.2; sd = 1 - np.clip(c_, 0, 1) ** 1.4 - np.clip(-c_, 0, 1) ** 1.2
#        横     前     後ろ   | 高さ: 横     前     後ろ
COWL = [(.082, .084, .086, 1.580, 1.560, 1.580), (.095, .104, .108, 1.640, 1.600, 1.660), (.104, .118, .124, 1.678, 1.628, 1.690), (.118, .136, .146, 1.680, 1.630, 1.694), (.138, .153, .184, 1.655, 1.608, 1.664), (.156, .164, .214, 1.618, 1.578, 1.612), (.166, .166, .216, 1.584, 1.548, 1.556), (.160, .158, .196, 1.560, 1.528, 1.514), (.138, .140, .160, 1.545, 1.522, 1.500)]
K = np.array([np.stack([x * s_, sd * hs + fr * hf + bk * hb, np.where(c_ > 0, zf, zb) * c_], 1) for x, zf, zb, hs, hf, hb in COWL]); w = np.linspace(0, 1, 61); P = np.stack([spline(np.linspace(0, 1, len(K)), K[:, i])(w) for i in range(len(u))], 1)
out_ = np.stack([s_, 0 * s_, c_], 1)[None]; W2 = w[:, None]; env = np.exp(-((W2 - .64) / .24) ** 4)
fold = .0125 * env * (np.sin(W2 * 27 + 1.1 * np.sin(np.radians(u)) + .9 * np.cos(2 * np.radians(u)))) * (.30 + .9 * fr + .25 * sd) + .006 * env * np.sin(np.radians(u) * 5 + W2 * 7) * (.3 + bk)
P = P + fold[..., None] * out_; N = np.cross(np.gradient(np.concatenate([P[:, -2:-1], P, P[:, 1:2]], 1), axis=1)[:, 1:-1], np.gradient(P, axis=0)); ref = P - np.stack([.105 * s_, 0 * s_ + 1.60, .125 * c_], 1)[None]; N = unit(N); N *= np.sign((N * ref).sum(-1))[..., None] if False else np.sign((N[30] * out_[0]).sum(-1).mean())
m.raw = True
m.grid('Cape', 'Chest', P, N, np.dstack([np.broadcast_to(np.radians(u) * .16, P.shape[:2]), np.broadcast_to(W2 * .34, P.shape[:2])]), mirror=False)


def on_cowl(pts, width, mat):
    """えりの上の細い線。pts: (まわりの角度, 断面の位置)"""
    q = np.array(pts, float); k = np.linspace(0, 1, len(q)); tt = np.linspace(0, 1, 40); a, b = np.interp(tt, k, q[:, 0]), np.interp(tt, k, q[:, 1]); i, j = a / 360 * 96, b * 60; i0, j0 = np.floor(i).astype(int) % 96, np.minimum(np.floor(j).astype(int), 59); fi, fj = (i - np.floor(i))[:, None], (j - np.floor(j))[:, None]
    lerp = lambda Q: (Q[j0, i0] * (1 - fi) + Q[j0, i0 + 1] * fi) * (1 - fj) + (Q[j0 + 1, i0] * (1 - fi) + Q[j0 + 1, i0 + 1] * fi) * fj
    c, nn = lerp(P), unit(lerp(N)); d = unit(np.gradient(c, axis=0)); x = np.cross(nn, d) * width / 2; G = np.stack([c - x, c + x], 1) + nn[:, None] * .0016; m.grid(mat, 'Chest', G, np.repeat(nn[:, None], 2, 1), np.dstack([np.tile([[0, width]], (40, 1)), np.repeat(tt[:, None] * .15, 2, 1)]), mirror=False)


on_cowl([(22, .36), (26, .60), (32, .86)], .0045, 'Light'); on_cowl([(332, .36), (326, .62), (322, .86)], .0045, 'CapeLine')
on_cowl([(180, .33), (180, .98)], .003, 'CapeLine')

# ---------- 片マント（左肩） ----------
wave = lambda u, v: np.clip((1.50 - v) / .22, 0, 1) * (.0075 * np.sin(np.radians(u) * 11 + .8) * np.clip((u - 60) / 50, .15, 1) + .006 * np.sin(np.radians(u) * 5 + v * 9))
cape = Surface(lambda u, v: rig.CAPE.f(u, v) + np.stack([np.sin(np.radians(u)), 0 * u, np.cos(np.radians(u))], -1) * wave(u, v)[..., None], rig.CAPE.inside)
hemline = [(u, rig.hem(u)) for u in (-34, -24, -12, 0, 14, 28, 42, 56, 70, 84, 98, 112, 126, 140, 152, 163, 172, 181)]; top = [(u, 1.592) for u in range(176, -40, -12)]
lines = dict(mirror=False)
m.plate('Cape', 'Cape', cape, hemline + [(181, 1.30), (181, 1.50)] + top, .0035, .0, .0015, corner=.006, step=.0135, back=True, mirror=False)
inner = lambda d: [(u, h + d) for u, h in hemline[1:-1]]
strip('CapeLine', 'Cape', cape, inner(.009), .0042, .0016, .0036, **lines)
strip('CapeLine', 'Cape', cape, [(178.6, 1.092), (178.6, 1.30), (178.6, 1.52)], .0050, .0016, .0036, **lines)
for L in ([(122, 1.560), (136, 1.512), (150, 1.520), (156, 1.556)], [(136, 1.512), (129, 1.466), (110, 1.436), (97, 1.392)], [(129, 1.466), (148, 1.384), (162, 1.300), (163, 1.162)]): strip('CapeLine', 'Cape', cape, L, .0055, .0016, .0036, **lines)
for L in ([(66, 1.556), (52, 1.520), (50, 1.468), (43, 1.412)], [(50, 1.468), (66, 1.440), (80, 1.420)], [(30, 1.545), (52, 1.520)]): strip('CapeLine', 'Cape', cape, L, .0055, .0016, .0036, **lines)
strip('Light', 'Cape', cape, [(50.5, 1.480), (49, 1.462), (46, 1.436)], .0035, .0016, .0050, **lines)
strip('Strap', 'Cape', cape, [(62, 1.566), (44, 1.540), (26, 1.506), (16, 1.484)], .030, .0045, .0030, **lines)
panel('Frame', 'Cape', cape, [(13, 1.474), (12, 1.506), (28, 1.522), (30, 1.490)], .013, .002, bevel=.003, corner=.004, step=.01, mirror=False, lines=[[(17, 1.480), (17, 1.508)], [(25, 1.490), (24, 1.516)]])
m.raw = False

rig.export(m, OUT, 'fast' in ARGS)
