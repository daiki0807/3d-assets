"""KESTREL の形を作り、動きをつけて Kestrel.glb に書き出す。

骨組みは gravis/Gravis.glb から、板の道具は gravis/blender・kagero/blender から受けつぐ。リポジトリの一番上で実行する。
  blender -b --factory-startup --python kestrel/blender/build_kestrel.py
座標: Yが上、+Zが前。骨の名前の R は +X 側（本人の左手）。銃は -X 側（本人の右手）の HandL が持つ。
うしろに「-- 出力先 fast」を付けると、影の計算と動きを省いて早く作る（見た目の確認用）。plain は影の計算だけを省く（動きの確認用）。
"""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / 'kagero' / 'blender'), str(ROOT / 'gravis' / 'blender'), str(ROOT / 'aether' / 'blender')]
from armor_kit import *  # noqa
import kestrel_rig as rig

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = Path(ARGS[0]) if ARGS else HERE.parent / 'Kestrel.glb'
V = lambda *a: np.array(a, float)

# ---------- 体格 ----------
BULK = {'PadR': (rig.ARM_X, 1.20, 1.20), 'ArmR': (rig.ARM_X, 1.20, 1.20), 'ElbowR': (rig.ARM_X, 1.18, 1.18), 'ThighR': (.109, 1.15, 1.13), 'ShinR': (.109, 1.11, 1.10), 'BootR': (.109, 1.14, 1.10)}
TRUNK = np.array([(.86, 1.04, 1.02), (1.00, 1.05, 1.03), (1.10, 1.04, 1.02), (1.20, 1.07, 1.04), (1.30, 1.13, 1.09), (1.42, 1.17, 1.13), (1.50, 1.17, 1.10), (1.58, 1.09, 1.05), (1.68, 1.03, 1.03)])


class Body(Mesh):
    raw = False  # True の間は、書いたとおりの場所に置く

    def add(self, mat, bone, P, N, UV, F, mirror=True):
        P, N = np.array(P, float), np.array(N, float)
        if not self.raw:
            if bone in BULK: c, sx, sz = BULK[bone]; k = np.array([sx, 1, sz]); P = (P - [c, 0, 0]) * k + [c, 0, 0]; N = N / k
            elif bone in ('Torso', 'Chest', 'Hips'): k = np.stack([np.interp(P[:, 1], TRUNK[:, 0], TRUNK[:, 1]), np.ones(len(P)), np.interp(P[:, 1], TRUNK[:, 0], TRUNK[:, 2])], 1); P = P * k; N = N / k
            elif bone == 'Helmet': P = (P - [0, 1.64, 0]) * .95 + [0, 1.64, 0]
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
A, B_, M_ = 'Plate', 'Dark', 'Bronze'


def right_only(f):
    """左右対称に作ってから、本人の右側（-X）だけを残す"""
    n = len(m.parts); f(); m.parts[n:] = [p for p in m.parts[n:] if p[2][:, 0].mean() < 0]

# ---------- 胴 ----------
torso = loft([(.862, 0, .002, .070, .062, .070, 2), (.90, 0, 0, .118, .092, .104, 2.2), (.97, 0, 0, .160, .108, .126, 2.3), (1.04, 0, 0, .156, .104, .114, 2.4), (1.10, 0, 0, .143, .099, .100, 2.4),
              (1.18, 0, 0, .144, .106, .102, 2.4), (1.28, 0, 0, .166, .122, .120, 2.4), (1.37, 0, 0, .184, .134, .136, 2.45), (1.45, 0, 0, .183, .130, .138, 2.45),
              (1.51, 0, 0, .166, .106, .120, 2.3), (1.56, 0, 0, .118, .084, .096, 2.1), (1.60, 0, 0, .078, .070, .078, 2)])
m.tube('Suit', 'Torso', torso, .862, 1.60, 30, 48, cap=.03, mirror=False)
neck = loft([(1.52, 0, 0, .078, .074, .080, 2), (1.60, 0, .002, .062, .060, .064, 2), (1.72, 0, .004, .058, .056, .060, 2)])
m.tube('Rubber', 'Chest', neck, 1.53, 1.71, 20, 24, h=lambda u, v: .0014 * np.cos((v - 1.53) * 2 * np.pi / .020), mirror=False)
# 胸: 左右の大きな板。下のふちに銅色の板
pec = bump(32, 1.440, 36, .055, .009)
panel(A, 'Chest', torso, [(1.6, 1.398), (1.6, 1.486), (11, 1.500), (18, 1.534), (36, 1.534), (54, 1.500), (68, 1.450), (74, 1.404), (64, 1.374), (40, 1.350), (20, 1.362)], .018, bevel=.0055, crown=.006, soft=.020, ridge=pec, trim='Steel', tw=.004,
      lines=[[(72, 1.424), (52, 1.424), (34, 1.398), (2, 1.424)], [(18, 1.530), (22, 1.504), (52, 1.497)]], lw=.0024)
panel(M_, 'Chest', torso, [(9, 1.404), (22, 1.398), (44, 1.408), (68, 1.440), (74, 1.410), (62, 1.378), (40, 1.354), (20, 1.366)], .007, .019, bevel=.003, crown=.003, soft=.012, ridge=pec, corner=.005, trim='Steel', tw=.002)
panel(M_, 'Chest', torso, [(0, 1.486), (8, 1.506), (14, 1.540), (0, 1.552)], .014, .002, bevel=.004, sym=True, mirror=False, corner=.004)
# 胸の下: 帯と、わきの板
panel(B_, 'Chest', torso, [(0, 1.300), (14, 1.306), (30, 1.276), (46, 1.240), (62, 1.226), (78, 1.240), (80, 1.370), (66, 1.366), (40, 1.342), (18, 1.354), (0, 1.386)], .010, .001, bevel=.004, crown=.004, soft=.016, sym=True, mirror=False, trim='Rubber', tw=.002, lines=[[(0, 1.342), (18, 1.332), (44, 1.300), (78, 1.300)]], lw=.0026)
panel(A, 'Chest', torso, [(50, 1.300), (54, 1.338), (72, 1.352), (92, 1.346), (92, 1.262), (76, 1.240), (60, 1.250)], .015, .003, bevel=.0045, crown=.004, corner=.006, trim='Steel', tw=.003, lines=[[(54, 1.300), (90, 1.308)]], lw=.0022)
panel(A, 'Chest', torso, [(19, 1.322), (24, 1.344), (38, 1.330), (46, 1.306), (36, 1.286), (26, 1.298)], .010, .008, bevel=.003, crown=.002, corner=.004, trim='Steel', tw=.002)
# 腹: かみ合う板と、両わきの青い線
prev = 1.300
for i, b in enumerate((1.256, 1.208, 1.160, 1.112)):
    w, tp = (21, 24, 25, 24)[i], prev - .004
    panel(B_, 'Torso', torso, [(0, b - .006), (10, b - .002), (w, b + .016), (w - (2 if i else 5), tp + .010), (10, tp - .002), (0, tp - .006)], .011, bevel=.004, crown=.006, soft=.014, sym=True, mirror=False, trim='Rubber', tw=.002, lines=[[(0, (b + tp) / 2 - .008), (7, (b + tp) / 2 - .004)]], lw=.002); prev = b
strip('Light', 'Torso', torso, [(33, 1.268), (30, 1.220), (29.5, 1.165), (28.5, 1.114)], .0050, .007)
panel(B_, 'Torso', torso, [(37, 1.114), (38, 1.180), (42, 1.226), (56, 1.212), (72, 1.216), (88, 1.196), (88, 1.114)], .008, bevel=.0035, crown=.005, soft=.02, trim='Rubber', tw=.002, lines=[[(39, 1.172), (62, 1.158), (88, 1.166)]])
for L in ([(94, 1.240), (104, 1.190), (100, 1.120)],): strip('Rubber', 'Torso', torso, L, .003, .0012)
# 背中: 大きな板と背負った装置、青い窓の光る背骨
panel(A, 'Chest', torso, [(106, 1.400), (110, 1.478), (130, 1.528), (156, 1.540), (170, 1.534), (168, 1.470), (164, 1.420), (168, 1.370), (152, 1.338), (130, 1.322), (112, 1.346)], .018, bevel=.0055, crown=.010, soft=.026, trim='Steel', tw=.004, lines=[[(110, 1.440), (134, 1.446), (150, 1.420), (152, 1.345)], [(132, 1.524), (144, 1.486), (168, 1.480)]], lw=.0024)
panel(B_, 'Chest', torso, back([(0, 1.290), (8, 1.300), (13, 1.370), (17, 1.420), (12, 1.470), (11, 1.546), (0, 1.552)]), .012, bevel=.004, mirror=False, lines=[[(174, 1.50), (186, 1.50)]])
panel(B_, 'Chest', torso, back([(0, 1.352), (20, 1.366), (33, 1.420), (30, 1.492), (20, 1.536), (0, 1.540)]), .046, .002, bevel=.010, crown=.004, mirror=False, trim='Steel', tw=.003, lines=[[(158, 1.450), (172, 1.436), (188, 1.436), (202, 1.450)], [(166, 1.530), (170, 1.470), (190, 1.470), (194, 1.530)]], lw=.0026)
panel(M_, 'Chest', torso, [(139, 1.498), (148, 1.520), (158, 1.526), (153, 1.494), (146, 1.450)], .006, .030, bevel=.002, corner=.004)
for y, w in ((1.392, 9), (1.318, 7)): panel('Glow', 'Chest', torso, back([(0, y - .007), (w, y - .007), (w, y + .007), (0, y + .007)]), .003, .0495 if y > 1.35 else .024, bevel=.001, mirror=False, corner=.002, step=.008)
for y in (1.344, 1.396, 1.448, 1.500): panel('Steel', 'Chest', torso, back([(0, y - .020), (5, y - .012), (6.5, y + .010), (0, y + .018)]), .010, .012, bevel=.003, mirror=False, corner=.003, step=.01)
panel(A, 'Torso', torso, [(116, 1.322), (134, 1.306), (154, 1.322), (168, 1.346), (171, 1.282), (160, 1.238), (142, 1.256), (124, 1.262)], .013, bevel=.0045, crown=.005, soft=.016, trim='Steel', tw=.003, lines=[[(122, 1.292), (146, 1.284), (168, 1.306)]])
for y in (1.240, 1.196, 1.152, 1.118): panel('Steel', 'Torso', torso, back([(0, y - .020), (9, y - .010), (12, y + .012), (0, y + .020)]), .010, bevel=.003, crown=.003, mirror=False, corner=.004)
panel(B_, 'Torso', torso, [(96, 1.114), (98, 1.220), (118, 1.236), (142, 1.226), (158, 1.206), (164, 1.160), (162, 1.114)], .007, bevel=.003, crown=.005, soft=.02, trim='Rubber', tw=.002, lines=[[(97, 1.172), (128, 1.166), (163, 1.160)]])
# えり
collar = loft([(1.490, 0, 0, .142, .104, .122, 2.1), (1.525, 0, 0, .134, .108, .122, 2.1), (1.560, 0, -.002, .110, .096, .108, 2.1), (1.610, 0, -.006, .092, .086, .096, 2.1), (1.680, 0, -.012, .098, .094, .106, 2.1)])
panel(A, 'Chest', collar, [(26, 1.528), (30, 1.590), (52, 1.624), (92, 1.640), (128, 1.660), (150, 1.664), (154, 1.540), (120, 1.526), (66, 1.520)], .010, .001, bevel=.004, crown=.002, back=True, lines=[[(32, 1.580), (84, 1.592), (150, 1.606)], [(104, 1.645), (108, 1.530)]], trim='Steel', tw=.003)
panel(B_, 'Chest', collar, back([(0, 1.540), (22, 1.540), (23, 1.650), (0, 1.656)]), .012, .001, bevel=.004, back=True, mirror=False, lines=[[(160, 1.60), (200, 1.60)]])
# 左肩の後ろに立つブレード（左だけ）
m.raw = True
sweep('Steel', 'ClavicleR', [(.150, 1.480, -.092), (.196, 1.545, -.104), (.212, 1.590, -.108)], (.5, 0, .86), (.030, .034, .030), (.016, .018, .013), n=10, mirror=False)
sweep(A, 'ClavicleR', [(.204, 1.560, -.106), (.222, 1.640, -.118), (.240, 1.720, -.136), (.254, 1.790, -.158), (.258, 1.812, -.166)], (.35, .1, .93), (.030, .032, .025, .015, .009), (.011, .011, .009, .007, .005), sharp=2.6, n=22, mirror=False)
sweep(M_, 'ClavicleR', [(.212, 1.598, -.110), (.220, 1.630, -.116)], (.35, .1, .93), (.0335, .0335), (.0135, .0130), sharp=2.6, n=6, mirror=False)
m.raw = False

# ---------- 腰 ----------
m.plate('Steel', 'Hips', torso, [(8, 1.056), (8, 1.108), (90, 1.110), (178.6, 1.108), (178.6, 1.056), (90, 1.058)], .016, .001, .0035, crown=.001)
panel(M_, 'Hips', torso, [(0, 1.046), (9, 1.050), (15, 1.064), (15, 1.100), (10, 1.116), (0, 1.116)], .025, .001, bevel=.005, corner=.004, sym=True, mirror=False, trim='Steel', tw=.003, lines=[[(9, 1.046), (8, 1.114)]])
for a, b in ((18, 42), (46, 74), (106, 132), (136, 158)): panel(A, 'Hips', torso, [(a, 1.052), (a + 1, 1.112), (b - 1, 1.114), (b, 1.054)], .023, .001, bevel=.0045, crown=.002, corner=.005, trim='Steel', tw=.002)
panel(A, 'Hips', torso, back([(0, 1.040), (14, 1.046), (19, 1.060), (19, 1.104), (14, 1.116), (0, 1.116)]), .026, .001, bevel=.005, corner=.004, mirror=False, trim='Steel', tw=.003, lines=[[(170, 1.044), (171, 1.114)], [(190, 1.044), (189, 1.114)]])
for L in ([(20, 1.036), (30, .985), (28, .930)], [(7, 1.030), (7, .985), (5, .955), (0, .950)]): strip('Rubber', 'Hips', torso, L, .003, .0012)
strip('Rubber', 'Hips', torso, [(180, 1.040), (180, .960), (180, .900)], .003, .0012, mirror=False)
# ベルトのポーチ。ふたと留め具つき
for a, b, lo in ((32, 52, 1.000), (57, 78, 1.004), (122, 142, .996), (147, 167, .996)):
    panel('Pouch', 'Hips', torso, [(a, lo), (a, 1.098), (b, 1.098), (b, lo)], .050, .006, bevel=.010, crown=.003, corner=.010, step=.013)
    panel('Pouch', 'Hips', torso, [(a - 1.0, 1.056), (a - 1.0, 1.103), (b + 1.0, 1.103), (b + 1.0, 1.056)], .058, .006, bevel=.006, corner=.008, step=.013)
    panel('Steel', 'Hips', torso, [((a + b) / 2 - 2.6, 1.046), ((a + b) / 2 - 2.6, 1.066), ((a + b) / 2 + 2.6, 1.066), ((a + b) / 2 + 2.6, 1.046)], .004, .0635, bevel=.0015, corner=.002, step=.008)

# ---------- 頭 ----------
HC = V(0, 1.772, -.002)


def head(d):
    x, y, z = d[..., 0], d[..., 1], d[..., 2]; low = np.clip(-y, 0, 1); fr = .5 + .5 * np.tanh(3 * z); bk = 1 - fr
    hy = np.clip(y, 0, 1); X_ = x * .100 * (1 + .28 * hy * (1 - hy)) * (1 - .38 * low ** 1.5 * fr - .16 * low ** 2 * bk)
    Z_ = z * (.121 * fr + .127 * bk) * (1 - .36 * low ** 1.6 * bk) + .026 * low ** 1.5 * fr - .012 * np.clip(y, 0, 1) ** 2
    return HC + 1.03 * np.stack([X_, y * np.where(y > 0, .148, .155), Z_], -1)


face, ear, crown, rear = dome(head, HC, Z, Y), dome(head, HC, X, Y), dome(head, HC, Y, -Z), dome(head, HC, -Z, Y)
t, l = np.meshgrid(np.linspace(0, 2 * np.pi, 57), np.linspace(-1.5605, 1.5605, 33)); e = 1e-3
dirs = lambda t, l: np.stack([np.sin(l), np.cos(l) * np.sin(t), np.cos(l) * np.cos(t)], -1)
P = head(dirs(t, l)); N = unit(np.cross(head(dirs(t + e, l)) - P, head(dirs(t, l + e)) - P)); N *= np.sign((N * (P - HC)).sum(-1, keepdims=True))
m.grid('Rubber', 'Helmet', P, N, np.dstack([t * .12, l * .10]), mirror=False)
# ひたいから頭の上へ続く兜。まん中にみぞ
brow = crease(0, 60, .012)
panel(A, 'Helmet', face, [(0, -7), (14, 1), (36, 11), (58, 20), (70, 28), (70, 42), (52, 50), (34, 54), (17, 46), (0, 44)], .012, .001, bevel=.004, crown=.003, soft=.014, sym=True, mirror=False, step=.0115, ridge=brow, seam=[[(0, -6), (0, 43)]], trim='Steel', tw=.0015, lines=[[(17, 45), (13, 20), (0, 12)], [(40, 50), (42, 28), (68, 34)]], lw=.0022)
panel(A, 'Helmet', crown, [(0, -44), (15, -42), (25, -34), (27, 8), (22, 56), (0, 62)], .011, .001, bevel=.0035, crown=.004, soft=.016, sym=True, mirror=False, step=.0125, trim='Steel', tw=.002, lines=[[(8, -42), (9, 58)], [(0, 24), (26, 24)]], lw=.0022)
panel(B_, 'Helmet', crown, [(31, -32), (46, -26), (50, 12), (42, 46), (27, 56), (31, 10)], .007, .001, bevel=.003, crown=.002, soft=.012, step=.012, trim='Rubber', tw=.002)
panel(A, 'Helmet', crown, [(52, -26), (64, -30), (74, -12), (72, 18), (56, 46), (47, 48), (55, 14)], .008, .001, bevel=.003, crown=.002, soft=.012, step=.012, trim='Steel', tw=.001)
# V字に光る青い目
panel('Rubber', 'Helmet', face, [(0, -27), (20, -17), (44, -3), (64, 7), (64, 18), (38, 10), (15, 0), (0, -8)], .003, .001, bevel=.001, sym=True, mirror=False, step=.01, corner=.002)
panel('Glow', 'Helmet', face, [(5, -18), (18, -11), (40, 1), (58, 10), (57, 15), (36, 7.5), (16, -2), (4, -9)], .0040, .0038, bevel=.0014, mirror=True, corner=.002, step=.008, crown=.001, soft=.004)
# 口当てと、ほおの板
panel(B_, 'Helmet', face, [(0, -26), (17, -17), (30, -10), (34, -24), (28, -42), (16, -60), (10, -67), (0, -68)], .012, .001, bevel=.0035, crown=.004, soft=.014, sym=True, mirror=False, ridge=crease(0, 30, .012), seam=[[(0, -67), (0, -27)]], step=.011, trim='Rubber', tw=.002, lines=[[(14, -19), (12, -42), (0, -50)], [(32, -20), (22, -46), (10, -64)]], lw=.0022)
for v_ in (-38, -45, -52): strip('Rubber', 'Helmet', face, [(13.5, v_ + 6), (22 - (v_ + 38) * -.35, v_ + 10)], .0030, .0015, .0125)
panel(A, 'Helmet', face, [(38, -6), (58, 3), (76, 2), (78, -18), (64, -38), (46, -56), (26, -69), (18, -70), (22, -60), (35, -42), (41, -24)], .012, .001, bevel=.0035, crown=.003, step=.011, trim='Steel', tw=.002, lines=[[(41, -12), (62, -14), (64, -34)]], lw=.0022)
panel(B_, 'Helmet', ear, [(-36, 20), (-14, 34), (20, 36), (36, 20), (40, -20), (20, -42), (-12, -46), (-22, -28), (-30, -6)], .006, .001, bevel=.003, crown=.001, soft=.012)
# 後頭部: 横に分かれた装甲
panel(B_, 'Helmet', rear, [(0, 24), (36, 24), (60, 22), (56, 38), (34, 50), (0, 53)], .009, .001, bevel=.0035, crown=.003, soft=.016, sym=True, mirror=False, trim='Rubber', tw=.002)
panel(A, 'Helmet', rear, [(0, -2), (24, 0), (62, 2), (62, 18), (36, 20), (0, 20)], .012, .001, bevel=.0035, crown=.003, soft=.014, sym=True, mirror=False, trim='Steel', tw=.002, lines=[[(20, 0), (18, 19)]], lw=.0022)
panel(B_, 'Helmet', rear, [(0, -24), (34, -21), (62, -16), (62, -3), (24, -5), (0, -7)], .010, .001, bevel=.0035, crown=.003, soft=.014, sym=True, mirror=False, trim='Rubber', tw=.002)
panel(A, 'Helmet', rear, [(0, -50), (28, -48), (54, -37), (60, -20), (34, -26), (0, -29)], .009, .001, bevel=.003, crown=.003, soft=.014, sym=True, mirror=False, trim='Steel', tw=.002)
eo, ea = V(.0950, 1.768, -.018), unit(V(1, .02, -.10))
m.lathe(A, 'Helmet', eo, ea, [(.039, -.02), (.039, .012), (.035, .018), (.029, .018), (.027, .012), (.027, .004)], 44)
m.lathe('Steel', 'Helmet', eo, ea, [(.0245, .004), (.0235, .015), (.018, .019), (.0004, .020)], 40)
# 右耳のアンテナ（右だけ）
m.raw = True
right_only(lambda: (sweep('Steel', 'Helmet', [(.112, 1.755, -.030), (.117, 1.800, -.036), (.119, 1.840, -.042)], (0, .1, 1), (.014, .012, .008), (.007, .007, .005), n=10), sweep('Rubber', 'Helmet', [(.118, 1.835, -.041), (.121, 1.905, -.052), (.123, 1.965, -.062)], (0, .1, 1), (.0042, .0034, .0026), (.0042, .0034, .0026), sharp=2, n=10, rings=10)))
m.raw = False
m.lathe('Light', 'Helmet', eo, ea, [(.0330, .0172), (.0330, .0195), (.0305, .0195), (.0305, .0172)], 40)

# ---------- 脚 ----------
hx = .109
thigh = loft([(.49, hx, 0, .050, .052, .052, 2.1), (.56, hx, .002, .058, .062, .060, 2.2), (.66, hx, .003, .068, .076, .072, 2.2), (.78, hx, .002, .080, .088, .086, 2.2),
              (.88, hx, 0, .087, .092, .097, 2.2), (.96, hx - .002, 0, .084, .086, .098, 2.2), (1.03, hx - .006, 0, .066, .066, .080, 2.1)])
m.tube('Suit', 'ThighR', thigh, .50, 1.02, 18, 32, cap=.03)
panel(B_, 'ThighR', thigh, [(38, .900), (58, .950), (112, .950), (132, .900), (132, .720), (112, .664), (68, .664), (42, .720)], .010, .001, bevel=.004, crown=.006, soft=.022, trim='Rubber', tw=.002, lines=[[(42, .860), (74, .836), (80, .670)], [(74, .836), (130, .850)]], lw=.0024)
panel(B_, 'ThighR', thigh, [(-34, .640), (-30, .720), (0, .752), (30, .720), (34, .640), (14, .622), (-14, .622)], .010, .001, bevel=.004, crown=.005, soft=.018, trim='Rubber', tw=.002, lines=[[(-30, .700), (0, .716), (30, .700)]])
panel(M_, 'ThighR', thigh, [(66, .938), (84, .956), (112, .944), (120, .880), (112, .780), (96, .716), (82, .740), (74, .820)], .010, .013, bevel=.004, crown=.005, soft=.018, trim='Steel', tw=.003, lines=[[(72, .850), (94, .836), (117, .856)]], lw=.0024)
# 右ももの、ホルスターと拳銃
def holster():
    for v_ in (.842, .742): panel('Rubber', 'ThighR', thigh, [(-178, v_), (-178, v_ + .020), (-90, v_ + .022), (0, v_ + .022), (90, v_ + .022), (178, v_ + .020), (178, v_), (90, v_), (0, v_), (-90, v_)], .006, .012, bevel=.002)
    panel('Pouch', 'ThighR', thigh, [(66, .880), (70, .900), (112, .900), (116, .870), (108, .700), (98, .684), (80, .684), (72, .700)], .044, .020, bevel=.009, crown=.003, corner=.010, step=.013)
    panel('Gun', 'ThighR', thigh, [(74, .885), (74, .925), (92, .935), (98, .975), (114, .968), (110, .885)], .026, .030, bevel=.005, corner=.006, step=.012)
    panel('Light', 'ThighR', thigh, [(84, .760), (84, .840), (88, .840), (88, .760)], .003, .0635, bevel=.001, corner=.002, step=.008)
right_only(holster)
for L in ([(10, .960), (18, .880), (12, .790), (-8, .760), (-46, .720)], [(150, .940), (160, .800), (150, .700), (128, .640)], [(-50, .930), (-44, .820), (-56, .700)], [(200, .905), (212, .800), (204, .690)]): strip('Rubber', 'ThighR', thigh, L, .003, .0012)
knee = V(hx, .54, 0)
m.sphere('Suit', 'ShinR', knee, .0600, ribs=13, depth=.030)
shin = loft([(.07, hx, 0, .040, .044, .044, 2.1), (.14, hx, 0, .042, .046, .046, 2.1), (.22, hx, -.002, .047, .050, .056, 2.2), (.32, hx, -.006, .056, .055, .078, 2.2),
             (.42, hx, -.004, .060, .058, .080, 2.2), (.49, hx, 0, .056, .057, .062, 2.1), (.54, hx, 0, .046, .048, .046, 2)])
m.tube('Boot', 'ShinR', shin, .07, .535, 16, 28, cap=.02)
panel(A, 'ShinR', shin, [(0, .462), (22, .466), (44, .482), (58, .450), (56, .380), (46, .300), (44, .200), (40, .140), (20, .126), (0, .122)], .017, bevel=.005, crown=.003, soft=.014, sym=True, trim='Steel', tw=.003,
      ridge=lambda u, v: .012 * (1 - np.sqrt((np.maximum(np.abs(u) - 12, 0) / 45) ** 2 + .001)), lines=[[(13, .462), (13, .124)], [(14, .360), (46, .330)], [(14, .220), (44, .206)]], lw=.0024)
panel(B_, 'ShinR', shin, [(64, .470), (62, .380), (52, .290), (50, .150), (86, .140), (112, .200), (122, .320), (122, .430), (100, .496), (76, .498)], .011, bevel=.004, crown=.005, soft=.018, trim='Rubber', tw=.002, lines=[[(66, .400), (94, .380), (120, .400)], [(94, .380), (88, .145)]])
panel(B_, 'ShinR', shin, back([(0, .250), (20, .256), (44, .300), (50, .400), (46, .486), (0, .470)]), .011, bevel=.004, crown=.007, soft=.022, trim='Rubber', tw=.002, lines=[[(140, .360), (180, .340), (220, .360)]])
panel(M_, 'ShinR', shin, [(0, .440), (20, .444), (40, .468), (54, .446), (52, .416), (30, .392), (0, .380)], .006, .0190, bevel=.0025, crown=.001, sym=True, corner=.004, trim='Steel', tw=.002,
      ridge=lambda u, v: .012 * (1 - np.sqrt((np.maximum(np.abs(u) - 12, 0) / 45) ** 2 + .001)))
panel(M_, 'ShinR', shin, [(46, .118), (48, .150), (90, .156), (132, .150), (134, .118), (90, .112)], .009, .010, bevel=.003, corner=.004, trim='Steel', tw=.002)
panel('Glow', 'ShinR', shin, back([(0, .300), (15, .304), (15, .316), (0, .312)]), .003, .0185, bevel=.001, corner=.002, step=.008)
kshape = lambda g: facets(knee, half([((.40, .34, 1), .079 + g), ((.40, -.42, 1), .078 + g), ((0, 0, 1), .078 + g), ((1, .0, .42), .064 + g), ((.3, 1, .3), .092 + g), ((.3, -1, .3), .086 + g)]), 22)
kd = lambda g: dome(kshape(g), knee, V(0, .06, 1), Y)
panel('Rubber', 'ShinR', kd(-.010), [(0, 72), (30, 66), (62, 24), (60, -20), (32, -66), (0, -72)], .007, 0, bevel=.003, sym=True, step=.012)
panel(A, 'ShinR', kd(-.003), [(0, 66), (24, 62), (48, 24), (46, -14), (26, -58), (0, -62)], .014, 0, bevel=.0045, sym=True, corner=.004, step=.009, trim='Steel', tw=.003, lines=[[(-22, 20), (0, 8), (22, 20)], [(14, 63), (16, 16)]], lw=.0022)

# ---------- 足 ----------
m.sphere('Rubber', 'BootR', V(hx, .10, 0), .049)
boot = loft([(-.083, 0, .052, .028, .034, .034, 2.3), (-.070, 0, .052, .040, .052, .038, 2.4), (-.035, 0, .054, .046, .066, .040, 2.4), (.005, 0, .054, .048, .066, .040, 2.4), (.045, 0, .050, .049, .054, .036, 2.4),
             (.090, 0, .044, .052, .042, .030, 2.4), (.135, 0, .040, .053, .036, .026, 2.4), (.175, 0, .037, .046, .031, .023, 2.3), (.203, 0, .034, .030, .020, .019, 2.2)], axis=Z, front=Y, side=X, origin=(hx, 0, 0))
m.tube('Boot', 'BootR', boot, -.083, .205, 22, 34, cap=.016)
cuff = loft([(.085, hx, -.004, .049, .056, .054, 2.2), (.125, hx, -.004, .049, .053, .054, 2.2), (.168, hx, -.004, .050, .052, .056, 2.2)])
m.tube('Boot', 'BootR', cuff, .088, .150, 6, 28, cap=.008)
panel(A, 'BootR', boot, [(-74, .006), (-40, .014), (0, .020), (40, .014), (74, .006), (76, .044), (48, .064), (0, .074), (-48, .064), (-76, .044)], .013, bevel=.004, crown=.003, trim='Steel', tw=.0025, ridge=crease(0, 70, .006), lines=[[(-76, .026), (0, .044), (76, .026)]], lw=.0022)
panel(B_, 'BootR', boot, [(-60, .098), (0, .104), (60, .098), (66, .150), (46, .186), (0, .196), (-46, .186), (-66, .150)], .005, .001, bevel=.002, crown=.003, soft=.014, lines=[[(-62, .130), (0, .138), (62, .130)]])
for L in ([(-84, .088), (-40, .090), (0, .092), (40, .090), (84, .088)], [(70, -.004), (78, -.060)], [(-70, -.004), (-78, -.060)]): strip('Rubber', 'BootR', boot, L, .003, .0014)
heel = dome(ball((hx, .058, -.030), (.0455, .056, .0545)), (hx, .058, -.030), -Z, Y)
panel(B_, 'BootR', heel, [(0, 46), (26, 44), (52, 22), (64, -8), (60, -34), (0, -38)], .006, .001, bevel=.002, sym=True, crown=0, trim='Rubber', tw=.002)
sole = [(-.024, -.084), (.024, -.084), (.043, -.062), (.047, -.010), (.048, .045), (.056, .100), (.057, .145), (.045, .190), (.018, .2115), (-.018, .2115), (-.043, .190), (-.054, .145), (-.053, .100), (-.046, .045), (-.046, -.010), (-.043, -.062)]
for y, th, g in ((.0025, .012, .95), (.0145, .011, .92)): m.plate('Rubber', 'BootR', plane((hx, y, 0), X, Z, Y), [(a * g, b * .98) for a, b in sole], th, 0, .003, corner=.014)
m.plate('Rubber', 'BootR', plane((hx, .0030, 0), X, Z, -Y), sole, .0030, 0, .001, corner=.014, step=.05)

# ---------- 腕 ----------
ax = rig.ARM_X; sh = V(ax, 1.477, 0)
upper = loft([(1.16, ax, 0, .041, .043, .043, 2.1), (1.22, ax, 0, .047, .050, .050, 2.1), (1.30, ax, 0, .054, .060, .058, 2.1), (1.39, ax, 0, .059, .065, .064, 2.1), (1.47, ax, 0, .057, .062, .062, 2.1), (1.535, ax, 0, .040, .044, .044, 2)])
m.tube('Suit', 'ArmR', upper, 1.165, 1.535, 20, 28, cap=.022, h=lambda u, v: .0018 * np.sin(v * 190 + np.sin(np.radians(u)) * 2.4) * np.exp(-((v - 1.215) / .040) ** 2))
m.sphere('Suit', 'ArmR', sh, .063)
panel(B_, 'ArmR', upper, [(-46, 1.256), (-50, 1.350), (-20, 1.392), (60, 1.404), (128, 1.396), (164, 1.350), (160, 1.262), (100, 1.232), (20, 1.228)], .009, .001, bevel=.004, crown=.007, soft=.022, trim='Rubber', tw=.002, lines=[[(-32, 1.302), (30, 1.290), (58, 1.240)], [(30, 1.290), (148, 1.306)]], lw=.0024)
for L in ([(168, 1.40), (176, 1.32), (170, 1.24)], [(214, 1.40), (206, 1.30), (214, 1.24)]): strip('Rubber', 'ArmR', upper, L, .003, .0012)
# 二重の肩当て。上の大きな板の下から、銅色の板がのぞく
both = lambda L: [((x, y, z * k), d) for (x, y, z), d in L for k in ((1, -1) if z else (1,))]
sp = sh + V(-.022, -.006, 0); pad = lambda g: dome(facets(sp, both([((1, .20, 0), .088 + g), ((1, -.55, .30), .094 + g), ((.55, 1, 0), .086 + g), ((.55, .15, 1), .090 + g), ((.7, .8, .6), .089 + g)]), 13), sp, V(1, .30, 0), Y)
low_ = [(0, -76), (26, -74), (48, -60), (60, -40), (62, -14), (0, -10)]
panel(M_, 'PadR', pad(-.004), low_, .012, 0, bevel=.004, crown=.003, sym=True, step=.013, trim='Steel', tw=.004, back=True)
po = [(0, -40), (26, -40), (48, -30), (66, -6), (68, 30), (52, 66), (26, 86), (0, 90)]
panel('Rubber', 'PadR', pad(-.001), [(a * 1.06, b * 1.04) for a, b in po], .009, 0, bevel=.003, sym=True, step=.014)
panel(A, 'PadR', pad(.006), po, .017, 0, bevel=.006, crown=.006, soft=.020, sym=True, step=.012, trim='Steel', tw=.004, lines=[[(-60, 14), (-26, -4), (26, -4), (60, 14)], [(25, 84), (26, -4)]], lw=.0026, back=True)
# 首と肩当ての間をうめる板
tc = V(ax - .072, 1.474, -.004); trap = dome(ball(tc, (.110, .082, .098)), tc, V(-.10, 1, 0), X)
panel(A, 'ClavicleR', trap, [(0, -62), (30, -56), (54, -34), (62, 0), (56, 34), (30, 50), (0, 54)], .012, .002, bevel=.0045, crown=.004, soft=.018, sym=True, step=.013, trim='Steel', tw=.003, lines=[[(-58, 12), (-20, 4), (20, 4), (58, 12)]], lw=.0024, back=True)
el = V(ax, 1.182, 0)
m.sphere('Suit', 'ElbowR', el, .0480, ribs=11, depth=.030, nu=32, nv=12)
fore = loft([(.925, ax, 0, .030, .033, .033, 2.2), (.97, ax, 0, .034, .038, .037, 2.2), (1.05, ax, 0, .044, .048, .047, 2.2), (1.12, ax, 0, .049, .053, .052, 2.2), (1.18, ax, 0, .043, .045, .045, 2.1), (1.23, ax, 0, .045, .047, .047, 2.1)])
m.tube('Suit', 'ElbowR', fore, .93, 1.175, 10, 26, cap=.015)
fr_ = crease(90, 80, .008)
panel(A, 'ElbowR', fore, [(20, 1.040), (22, 1.120), (50, 1.156), (68, 1.210), (110, 1.214), (130, 1.160), (158, 1.120), (160, 1.040), (148, .962), (90, .950), (32, .962)], .017, .002, bevel=.005, crown=.004, soft=.014, trim='Steel', tw=.003, ridge=fr_, lines=[[(24, 1.096), (60, 1.084), (66, .958)], [(156, 1.096), (120, 1.084), (114, .958)], [(60, 1.084), (74, 1.130), (106, 1.130), (120, 1.084)]], lw=.0024)
panel(M_, 'ElbowR', fore, [(48, .990), (44, 1.060), (62, 1.130), (76, 1.190), (104, 1.192), (118, 1.130), (136, 1.060), (132, .990), (110, .972), (70, .972)], .007, .0205, bevel=.003, crown=.002, corner=.005, step=.011, ridge=fr_, trim='Steel', tw=.002, lines=[[(46, 1.050), (90, 1.036), (134, 1.050)]], lw=.0024)
panel(B_, 'ElbowR', fore, [(-172, 1.000), (-172, 1.106), (-120, 1.126), (-40, 1.126), (8, 1.110), (8, 1.000), (-60, .984), (-120, .984)], .010, .001, bevel=.0035, crown=.004, soft=.016, trim='Rubber', tw=.002, lines=[[(-170, 1.058), (6, 1.058)]])
panel('Steel', 'ElbowR', fore, [(-176, .942), (-176, .970), (-90, .972), (0, .972), (90, .972), (176, .970), (176, .942), (90, .940), (0, .940), (-90, .940)], .012, .001, bevel=.0035, crown=.001)
ed = dome(ball(el, (.050, .056, .052)), el, V(.10, 0, -1), Y)
panel(A, 'ElbowR', ed, [(0, 62), (24, 56), (42, 20), (42, -20), (26, -52), (0, -56)], .011, 0, bevel=.0035, crown=.003, sym=True, step=.012, trim='Steel', tw=.0025)

# ---------- 手 ----------
hand = loft([(.836, ax, .008, .013, .038, .042, 2.7), (.862, ax, .008, .0180, .043, .045, 2.7), (.895, ax, .004, .0200, .040, .041, 2.6), (.925, ax, 0, .022, .031, .031, 2.4), (.948, ax, 0, .024, .027, .027, 2.2)])
m.tube('Rubber', 'HandR', hand, .838, .950, 8, 26, cap=.009)
panel('Steel', 'HandR', hand, [(48, .872), (90, .864), (132, .872), (128, .914), (114, .930), (66, .930), (52, .914)], .008, bevel=.003, crown=.003, soft=.01, trim='Rubber', tw=.002, lines=[[(50, .898), (130, .898)]], lw=.002)


def bone_tube(mat, bone, p, q, r, side):
    """2点をむすぶ指の節"""
    p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); a = (q - p) / L; f = unit(np.cross(a, side)); s = np.cross(f, a)
    seg = loft([(-r * .55, 0, 0, r * .80, r * .82, r * .82, 2.1), (L * .25, 0, 0, r, r, r, 2.2), (L * .75, 0, 0, r * .95, r * .96, r * .96, 2.2), (L + r * .5, 0, 0, r * .74, r * .76, r * .76, 2.1)], axis=a, front=f, side=s, origin=p)
    m.tube(mat, bone, seg, -r * .55, L + r * .5, 5, 14, cap=r * .6, mirror=False)


# 左手（+X）: 節ごとに骨がある。銃身の下をにぎる・はなす
for name, (p, pts, r) in rig.LEFT_FINGERS.items():
    if name[0] == 'F': m.sphere('Steel', 'HandR', p + V(.012, .005, 0), .0072, nu=14, nv=7, mirror=False)
    for k, q in enumerate(pts): bone_tube('Rubber', name + ('', 'b', 'c')[k], p, q, r * (1 - .08 * k), X); p = q
# 銃をにぎる右手（-X）。にぎりの軸 D のまわりに指を巻く。人さし指は引き金へのばす
D, GC = rig.BLADE, rig.GRIP; EDGE = unit(-Y - D * (-Y @ D)); FLAT = np.cross(D, EDGE)
at = lambda z: GC + D * ((z - GC[2]) / D[2])
a0 = unit(-X - D * (-X @ D)); a1 = np.cross(D, a0); a1 = a1 if a1[1] < 0 else -a1
for j, z in enumerate((.054, .024, -.006, -.034)):
    r = (.0128, .0132, .0128, .0116)[j]; c = at(z); R = .0165 + r; pts = [c + R * (np.cos(np.radians(k)) * a0 + np.sin(np.radians(k)) * a1) for k in (-22, 50, 122, 190)]
    if j == 0: pts = [pts[0], pts[0] + V(.010, -.032, .004), pts[0] + V(.022, -.054, .003), pts[0] + V(.034, -.066, .001)]
    bone_tube('Rubber', 'HandL', V(-ax, .872, z * .9 + .003), pts[0], r, X)
    for k in range(3): bone_tube('Rubber', 'HandL', pts[k], pts[k + 1], r * (1 - .06 * k), D)
    m.sphere('Steel', 'HandL', pts[0] + V(-.0095, .001, 0), .0074, nu=14, nv=7, mirror=False)
c = at(.074); pts = [V(-ax + .008, .905, .034), V(-ax + .030, .876, .056), c + .029 * unit(V(.55, .80, .1)), c + .029 * unit(V(.98, -.1, -.1)) + D * .004]
for k in range(3): bone_tube('Rubber', 'HandL', pts[k], pts[k + 1], .0132 * (1 - .06 * k), D if k else X)

# ---------- 銃 ----------
m.raw = True; gk = dict(mirror=False); G_ = 'Gun'; B, U, S_ = rig.BORE, rig.TOP, np.cross(rig.TOP, rig.BORE); H = rig.BARREL
on_ = lambda b, u=0., s=0.: GC + B * b + U * u + S_ * s  # 銃の中の位置: 前、上、横


def bar(mat, pts, h, w, sharp=7., n=14, rings=28):
    """前後にのびる角ばった棒。pts: (前, 上[, 横])、h・w: 高さと幅の半分"""
    sweep(mat, G_, [on_(*p) for p in pts], U, h, w, sharp=sharp, n=n, mirror=False, rings=rings)


def side(mat, outline, off, thick, bevel=.003, lift=0., **k):
    """左右の側面に張る板。outline: (前, 上)"""
    for g in (1, -1): m.plate(mat, G_, plane(on_(0, 0, g * off), B, U, S_ * g), outline, thick, lift, bevel, **{'corner': .004, 'step': .012, 'mirror': False, **k})


# にぎり・引き金
sweep('Rubber', G_, [on_(.016, .058), on_(0, .010), on_(-.018, -.046), on_(-.022, -.066)], B, (.021, .019, .020, .022), (.0125, .0135, .0135, .0140), sharp=3.2, n=14, mirror=False)
for p in ([(.036, .058), (.044, .030), (.066, .022), (.088, .030), (.094, .058)],): sweep('Steel', G_, [on_(*q) for q in p], S_, .006, .0026, n=22, mirror=False, rings=12)
sweep('Steel', G_, [on_(.058, .060), on_(.060, .046), on_(.066, .034)], S_, .004, .0032, n=8, mirror=False, rings=12)
# 機関部と、肩に当てる部分
bar('Gun', [(-.110, H), (.000, H), (.110, H), (.215, H)], (.030, .034, .035, .033), (.021, .024, .024, .023))
side(M_, [(-.060, .070), (-.050, .104), (.010, .112), (.086, .112), (.120, .100), (.112, .072), (.030, .066)], .0235, .004)
side('Steel', [(.012, .080), (.012, .102), (.074, .102), (.074, .080)], .0270, .003, .001)
side('Mode', [(.126, .078), (.136, .106), (.196, .106), (.190, .100), (.143, .100), (.134, .078)], .0235, .0030, .001, corner=.001, step=.006)
bar('Gun', [(-.290, .070), (-.240, .077), (-.170, .086), (-.090, .090)], (.052, .044, .030, .027), (.016, .017, .017, .018)); bar(B_, [(-.250, .121), (-.190, .123), (-.130, .119)], (.011, .013, .008), (.015, .016, .012))
bar('Rubber', [(-.306, .068), (-.285, .069)], (.056, .054), (.0175, .0175), n=4)
side(M_, [(-.268, .050), (-.270, .097), (-.200, .105), (-.136, .102), (-.160, .080), (-.210, .066)], .0165, .003)
# 弾倉
sweep('Gun', G_, [on_(.128, .070), on_(.134, .010), on_(.148, -.048), on_(.160, -.082)], B, (.026, .025, .025, .026), .0125, sharp=6, n=14, mirror=False); sweep('Steel', G_, [on_(.158, -.078), on_(.163, -.092)], B, .029, .0155, sharp=6, n=4, mirror=False)
side('Mode', [(.136, .030), (.150, -.040), (.157, -.041), (.143, .030)], .0122, .0022, .0008, corner=.001, step=.006)
# 銃身をつつむ部分。わきのすき間から光が見える
bar('Gun', [(.205, H), (.330, H), (.455, H), (.475, H)], (.030, .028, .025, .020), (.022, .021, .019, .016))
side('Steel', [(.222, .072), (.222, .114), (.300, .114), (.452, .108), (.462, .092), (.440, .074)], .0190, .0045)
for b0 in (.236, .310, .384): side('Mode', [(b0, .084), (b0 + .008, .102), (b0 + .058, .102), (b0 + .050, .084)], .0232, .0016, .0006, corner=.002, step=.008)
side(M_, [(.218, .062), (.218, .078), (.330, .078), (.352, .070), (.420, .068), (.420, .060)], .0232, .0030, .001)
m.lathe('Mode', G_, on_(.47, H), B, [(.0085, 0), (.0085, .185)], 20, **gk)
for g in (1, -1): bar('Gun', [(.465, H + g * .0125), (.560, H + g * .0120), (.665, H + g * .0110)], (.0055, .0050, .0045), (.0120, .0110, .0100), n=10, rings=20)
for b in (.505, .550, .595, .640): m.lathe('Steel', G_, on_(b, H), B, [(.0100, 0), (.0170, .002), (.0170, .008), (.0100, .010)], 22, **gk)
m.lathe('Gun', G_, on_(.655, H), B, [(.0100, 0), (.0205, .004), (.0215, .020), (.0215, .058), (.0190, .064), (.0115, .064), (.0100, .050)], 26, **gk); m.lathe('Mode', G_, on_(.664, H), B, [(.0222, .012), (.0222, .020)], 26, **gk)
# 銃身の下の、てき弾の筒（左手でにぎる）
m.lathe('Gun', G_, on_(.222, .048), B, [(.0100, 0), (.0190, .002), (.0195, .190), (.0215, .194), (.0215, .214), (.0160, .216), (.0150, .190)], 24, **gk)
for b in np.arange(.246, .395, .0140): m.lathe('Rubber', G_, on_(b, .048), B, [(.0188, 0), (.0206, .002), (.0206, .008), (.0188, .010)], 20, **gk)
# 上のレールと照準器
bar('Steel', [(-.085, H + .037), (.120, H + .038), (.450, H + .032)], .0050, .0105, n=16, rings=16)
for b in np.arange(-.075, .440, .0185): bar('Gun', [(b, H + .0425 - max(b - .12, 0) * .018), (b + .0095, H + .0425 - max(b + .0095 - .12, 0) * .018)], .0034, .0118, n=2, rings=12)
SC = H + .083
for b in (.005, .098): bar('Steel', [(b, H + .056), (b + .020, H + .056)], .016, .0125, n=3, rings=16); m.lathe('Steel', G_, on_(b, SC), B, [(.0170, 0), (.0225, .002), (.0225, .018), (.0170, .020)], 26, **gk)
m.lathe('Gun', G_, on_(-.072, SC), B, [(.0150, .004), (.0205, 0), (.0220, .006), (.0220, .040), (.0170, .054), (.0170, .190), (.0250, .212), (.0262, .250), (.0240, .254), (.0215, .246)], 30, **gk)
m.lathe('Glow', G_, on_(.170, SC), B, [(.0215, 0), (.0120, .004), (.0004, .005)], 26, **gk); m.lathe('Light', G_, on_(-.069, SC), -B, [(.0155, 0), (.0004, .001)], 22, **gk)
for d in (U, S_): m.lathe('Steel', G_, on_(.050, SC) + d * .014, d, [(.0095, 0), (.0095, .012), (.0075, .015), (.0004, .015)], 20, **gk)
m.raw = False

rig.export(m, OUT, 'fast' in ARGS, 'plain' in ARGS)
