"""AXION の形を作り、動きをつけて Axion.glb に書き出す。

骨組みは gravis/Gravis.glb から、板の道具は gravis/blender・kagero/blender から受けつぐ。リポジトリの一番上で実行する。
  blender -b --factory-startup --python axion/blender/build_axion.py
座標: Yが上、+Zが前。骨の名前の R は +X 側（本人の左手）。+X 側を作り、左右を返して -X 側にする。右だけの物は right_only。
うしろに「-- 出力先 fast」を付けると、影の計算と動きを省いて早く作る（見た目の確認用）。plain は影の計算だけを省く（動きの確認用）。
"""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / 'kestrel' / 'blender'), str(ROOT / 'kagero' / 'blender'), str(ROOT / 'gravis' / 'blender'), str(ROOT / 'aether' / 'blender')]
from armor_kit import *  # noqa
import axion_rig as rig

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = Path(ARGS[0]) if ARGS else HERE.parent / 'Axion.glb'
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
A, B_, M_ = 'Blue', 'Dark', 'White'


def right_only(f):
    """左右対称に作ってから、本人の右側（-X）だけを残す"""
    n = len(m.parts); f(); m.parts[n:] = [p for p in m.parts[n:] if p[2][:, 0].mean() < 0]

# ---------- 胴 ----------
torso = loft([(.862, 0, .002, .070, .062, .070, 2), (.90, 0, 0, .118, .092, .104, 2.2), (.97, 0, 0, .156, .106, .124, 2.3), (1.04, 0, 0, .150, .101, .112, 2.4), (1.10, 0, 0, .137, .096, .098, 2.4),
              (1.18, 0, 0, .139, .102, .099, 2.4), (1.28, 0, 0, .162, .119, .117, 2.4), (1.37, 0, 0, .184, .134, .134, 2.45), (1.45, 0, 0, .184, .130, .136, 2.45),
              (1.51, 0, 0, .166, .106, .118, 2.3), (1.56, 0, 0, .118, .084, .096, 2.1), (1.60, 0, 0, .078, .070, .078, 2)])
m.tube('Suit', 'Torso', torso, .862, 1.60, 30, 48, cap=.03, mirror=False)
neck = loft([(1.52, 0, 0, .078, .074, .080, 2), (1.60, 0, .002, .062, .060, .064, 2), (1.72, 0, .004, .058, .056, .060, 2)])
m.tube('Rubber', 'Chest', neck, 1.53, 1.71, 20, 24, h=lambda u, v: .0014 * np.cos((v - 1.53) * 2 * np.pi / .020), mirror=False)
# 胸: 青い大きな板と、わきから内へ切れこむ白い板
pec = bump(30, 1.445, 36, .055, .010)
panel(A, 'Chest', torso, [(1.4, 1.392), (1.4, 1.508), (10, 1.528), (22, 1.540), (40, 1.532), (56, 1.504), (64, 1.480), (46, 1.462), (30, 1.424), (21, 1.384)], .020, bevel=.0055, crown=.007, soft=.022, ridge=pec, trim='Steel', tw=.003,
      lines=[[(16, 1.534), (20, 1.506), (52, 1.494)]], lw=.0024)
panel(M_, 'Chest', torso, [(70, 1.478), (48, 1.456), (32, 1.418), (23, 1.376), (30, 1.348), (52, 1.348), (72, 1.374), (80, 1.420)], .019, .001, bevel=.005, crown=.006, soft=.018, ridge=pec, trim='Steel', tw=.003, lines=[[(33, 1.372), (52, 1.396), (78, 1.420)]], lw=.0022)
panel(M_, 'Chest', torso, [(0, 1.486), (6, 1.494), (11, 1.524), (19, 1.546), (12, 1.556), (0, 1.540)], .014, .016, bevel=.004, sym=True, mirror=False, corner=.004, trim='Steel', tw=.002)
# 胸の下: 青い胸当て。まん中が下へとがる
panel(A, 'Chest', torso, [(0, 1.262), (12, 1.276), (24, 1.298), (44, 1.300), (50, 1.326), (30, 1.338), (18, 1.358), (0, 1.378)], .017, .001, bevel=.005, crown=.005, soft=.016, sym=True, mirror=False, trim='Steel', tw=.003, lines=[[(0, 1.330), (16, 1.320), (46, 1.314)]], lw=.0024)
panel(A, 'Chest', torso, [(54, 1.300), (56, 1.334), (74, 1.350), (94, 1.342), (94, 1.250), (78, 1.226), (62, 1.246)], .014, .002, bevel=.0045, crown=.004, corner=.006, trim='Steel', tw=.003, lines=[[(58, 1.292), (92, 1.300)]], lw=.0022)
# 腹: かみ合う黒い板と、両わきを走る橙の光
prev = 1.284
for i, b in enumerate((1.226, 1.170, 1.114)):
    w, tp = (20, 23, 22)[i], prev - .004
    panel(B_, 'Torso', torso, [(0, b - .006), (10, b - .002), (w, b + .016), (w - (2 if i else 5), tp + .010), (10, tp - .002), (0, tp - .006)], .012, bevel=.004, crown=.006, soft=.014, sym=True, mirror=False, trim='Rubber', tw=.002, lines=[[(0, (b + tp) / 2 - .008), (w - 4, (b + tp) / 2 + .004)]], lw=.002); prev = b
strip('Glow', 'Torso', torso, [(40, 1.286), (33, 1.246), (31, 1.190), (36, 1.140), (38, 1.112)], .0046, .010)
panel(B_, 'Torso', torso, [(44, 1.114), (41, 1.160), (38, 1.196), (42, 1.240), (58, 1.222), (74, 1.212), (88, 1.196), (88, 1.114)], .009, bevel=.0035, crown=.005, soft=.02, trim='Rubber', tw=.002, lines=[[(44, 1.176), (62, 1.162), (88, 1.166)]])
# 背中: 青い背負い装置。左右に丸い噴射口、まん中に白い背骨
panel(A, 'Chest', torso, [(104, 1.390), (108, 1.478), (128, 1.528), (154, 1.540), (172, 1.534), (172, 1.340), (150, 1.318), (128, 1.310), (110, 1.336)], .016, bevel=.0055, crown=.008, soft=.026, trim='Steel', tw=.003, lines=[[(108, 1.440), (130, 1.450), (136, 1.530)]], lw=.0024)
panel(A, 'Chest', torso, back([(0, 1.344), (10, 1.352), (17, 1.404), (19, 1.480), (14, 1.548), (0, 1.556)]), .050, .002, bevel=.010, crown=.006, mirror=False, trim='Steel', tw=.003, lines=[[(163, 1.486), (172, 1.470), (188, 1.470), (197, 1.486)], [(171, 1.470), (173, 1.350)], [(189, 1.470), (187, 1.350)]], lw=.0026)
panel('Glow', 'Chest', torso, back([(0, 1.360), (4, 1.360), (4, 1.382), (0, 1.382)]), .003, .0575, bevel=.001, mirror=False, corner=.002, step=.008)
panel(M_, 'Chest', torso, back([(0, 1.452), (5, 1.460), (8, 1.486), (6, 1.520), (0, 1.522)]), .006, .0585, bevel=.003, corner=.004, mirror=False, trim='Steel', tw=.002)
panel(M_, 'Chest', torso, [(128, 1.300), (118, 1.330), (134, 1.352), (150, 1.322), (166, 1.300), (164, 1.272), (146, 1.284)], .022, .004, bevel=.005, crown=.002, corner=.005, trim='Steel', tw=.003)
m.raw = True; JET = V(.100, 1.424, -.166); jd = unit(V(.16, -.10, -1)); jl = lambda mat, prof, nu=40: m.lathe(mat, 'Chest', JET, jd, prof, nu)
sweep(A, 'Chest', [(.120, 1.520, -.118), (.112, 1.478, -.162), (.098, 1.418, -.180), (.078, 1.352, -.168), (.066, 1.306, -.136)], (1, 0, 0), (.034, .054, .063, .050, .026), (.020, .032, .034, .028, .016), sharp=3.2, n=26, rings=32)
sweep(M_, 'Chest', [(.146, 1.392, -.172), (.126, 1.346, -.176), (.098, 1.312, -.160)], (.6, -.8, 0), (.010, .013, .009), (.016, .018, .014), sharp=3, n=14)
jl('Steel', [(.030, .040), (.047, .046), (.047, .064), (.041, .069), (.034, .062), (.030, .052)]); jl('Glow', [(.0335, .054), (.0335, .0635), (.0255, .0635), (.0255, .054)]); jl('Gun', [(.0255, .050), (.0235, .060), (.016, .060), (.014, .052)]); jl('Light', [(.014, .0555), (.0004, .0565)], 24)
m.raw = False
for i, y in enumerate((1.300, 1.262, 1.224, 1.186, 1.148)): panel(M_, 'Torso', torso, back([(0, y - .021), (10 - i * .2, y - .010), (18 - i * .7, y + .013), (8, y + .015), (0, y + .011)]), .019, .001, bevel=.004, crown=.003, mirror=False, corner=.004, step=.010, trim='Steel', tw=.002)
panel(B_, 'Torso', torso, [(96, 1.114), (98, 1.220), (118, 1.290), (142, 1.300), (160, 1.290), (164, 1.200), (164, 1.114)], .008, bevel=.003, crown=.006, soft=.02, trim='Rubber', tw=.002, lines=[[(97, 1.172), (128, 1.180), (163, 1.160)], [(120, 1.288), (128, 1.180)]])
# えり。高く立ち、前が開く
collar = loft([(1.490, 0, 0, .142, .104, .122, 2.1), (1.525, 0, 0, .134, .108, .122, 2.1), (1.560, 0, -.002, .112, .098, .110, 2.1), (1.610, 0, -.006, .098, .092, .102, 2.1), (1.680, 0, -.012, .108, .104, .116, 2.1)])
panel(A, 'Chest', collar, [(24, 1.530), (30, 1.588), (50, 1.622), (88, 1.648), (128, 1.668), (152, 1.672), (154, 1.540), (120, 1.526), (66, 1.520)], .011, .001, bevel=.004, crown=.002, back=True, lines=[[(32, 1.576), (84, 1.592), (152, 1.604)], [(104, 1.652), (108, 1.530)]], trim='Steel', tw=.003)
panel(A, 'Chest', collar, back([(0, 1.540), (23, 1.540), (25, 1.664), (10, 1.672), (0, 1.660)]), .013, .001, bevel=.004, back=True, mirror=False, trim='Steel', tw=.002)
panel(M_, 'Chest', collar, back([(0, 1.570), (9, 1.576), (12, 1.602), (8, 1.618), (0, 1.618)]), .006, .0135, bevel=.003, mirror=False, corner=.004, trim='Steel', tw=.002)
panel(M_, 'Chest', torso, [(22, 1.520), (26, 1.552), (44, 1.548), (50, 1.522), (38, 1.512)], .010, .020, bevel=.003, corner=.004, trim='Steel', tw=.002)

# ---------- 腰 ----------
m.plate('Steel', 'Hips', torso, [(8, 1.056), (8, 1.108), (90, 1.110), (178.6, 1.108), (178.6, 1.056), (90, 1.058)], .015, .001, .0035, crown=.001)
panel(M_, 'Hips', torso, [(0, 1.030), (9, 1.044), (22, 1.062), (24, 1.092), (14, 1.114), (0, 1.110)], .025, .001, bevel=.005, corner=.004, sym=True, mirror=False, trim='Steel', tw=.003, lines=[[(0, 1.080), (10, 1.086), (22, 1.076)]])
for a, b in ((27, 50), (106, 134)): panel(A, 'Hips', torso, [(a, 1.050), (a + 1, 1.108), (b - 1, 1.114), (b, 1.048)], .023, .001, bevel=.0045, crown=.002, corner=.005, trim='Steel', tw=.002)
panel(A, 'Hips', torso, [(54, 1.030), (54, 1.112), (80, 1.118), (102, 1.112), (102, 1.030), (78, 1.022)], .034, .002, bevel=.008, crown=.003, corner=.008, trim='Steel', tw=.003, lines=[[(56, 1.070), (100, 1.070)]], lw=.0024)
panel(M_, 'Hips', torso, back([(0, 1.030), (16, 1.048), (30, 1.082), (40, 1.120), (18, 1.116), (0, 1.108)]), .026, .001, bevel=.005, corner=.004, mirror=False, trim='Steel', tw=.003, lines=[[(164, 1.050), (168, 1.112)], [(196, 1.050), (192, 1.112)]])
strip('Glow', 'Hips', torso, [(38, 1.036), (30, 1.000), (24, .962)], .0046, .003)
for L in ([(46, 1.030), (40, .985), (30, .930)], [(7, 1.022), (7, .985), (5, .955), (0, .950)]): strip('Rubber', 'Hips', torso, L, .003, .0012)
strip('Rubber', 'Hips', torso, [(180, 1.040), (180, .960), (180, .900)], .003, .0012, mirror=False)
panel('Suit', 'Hips', torso, [(0, .906), (9, .930), (13, .985), (8, 1.020), (0, 1.026)], .008, .001, bevel=.003, crown=.006, soft=.02, sym=True, mirror=False)

# ---------- 頭 ----------
HC = V(0, 1.772, -.002)


def head(d):
    x, y, z = d[..., 0], d[..., 1], d[..., 2]; low = np.clip(-y, 0, 1); fr = .5 + .5 * np.tanh(3 * z); bk = 1 - fr
    hy = np.clip(y, 0, 1); X_ = x * .098 * (1 + .24 * hy * (1 - hy)) * (1 - .36 * low ** 1.5 * fr - .16 * low ** 2 * bk)
    Z_ = z * (.122 * fr + .124 * bk) * (1 - .36 * low ** 1.6 * bk) + .030 * low ** 1.5 * fr - .012 * np.clip(y, 0, 1) ** 2
    return HC + 1.03 * np.stack([X_, y * np.where(y > 0, .140, .155), Z_], -1)


face, ear, crown, rear = dome(head, HC, Z, Y), dome(head, HC, X, Y), dome(head, HC, Y, -Z), dome(head, HC, -Z, Y)
t, l = np.meshgrid(np.linspace(0, 2 * np.pi, 57), np.linspace(-1.5605, 1.5605, 33)); e = 1e-3
dirs = lambda t, l: np.stack([np.sin(l), np.cos(l) * np.sin(t), np.cos(l) * np.cos(t)], -1)
P = head(dirs(t, l)); N = unit(np.cross(head(dirs(t + e, l)) - P, head(dirs(t, l + e)) - P)); N *= np.sign((N * (P - HC)).sum(-1, keepdims=True))
m.grid('Rubber', 'Helmet', P, N, np.dstack([t * .12, l * .10]), mirror=False)
# ひたい。まん中が目の間へとがり、上に細い板が走る
brow = crease(0, 60, .010)
panel(A, 'Helmet', face, [(0, -12), (10, -3), (30, 9), (54, 19), (72, 25), (72, 42), (52, 50), (34, 54), (17, 46), (0, 44)], .014, .001, bevel=.0045, crown=.003, soft=.014, sym=True, mirror=False, step=.0115, ridge=brow, seam=[[(0, -11), (0, 43)]], trim='Steel', tw=.0015, lines=[[(15, 46), (10, 16), (0, 4)], [(36, 52), (40, 28), (70, 34)]], lw=.0022)
panel(A, 'Helmet', crown, [(0, -44), (15, -42), (25, -34), (27, 8), (22, 50), (0, 54)], .012, .001, bevel=.0035, crown=.004, soft=.016, sym=True, mirror=False, step=.0125, trim='Steel', tw=.002, lines=[[(8, -42), (9, 50)], [(0, 24), (26, 24)]], lw=.0022)
panel(A, 'Helmet', crown, [(30, -34), (48, -30), (66, -26), (74, -8), (72, 18), (54, 42), (27, 50), (31, 10)], .010, .001, bevel=.0035, crown=.003, soft=.012, step=.012, trim='Steel', tw=.002, lines=[[(32, 6), (72, 6)]], lw=.0022)
# V字に光る橙の目
panel('Rubber', 'Helmet', face, [(0, -31), (20, -21), (44, -7), (66, 3), (66, 17), (38, 9), (15, -1), (0, -10)], .003, .001, bevel=.001, sym=True, mirror=False, step=.01, corner=.002)
panel('Glow', 'Helmet', face, [(0, -23.5), (18, -14.5), (40, -3), (59, 6), (57, 10), (38, 2.8), (17, -8.5), (0, -17)], .0046, .0034, bevel=.0014, sym=True, mirror=False, corner=.002, step=.008, crown=.001, soft=.004)
# 口当ては黒く、ほおに白、あごは青
panel(B_, 'Helmet', face, [(0, -28), (17, -19), (36, -9), (38, -26), (28, -42), (14, -51), (0, -51)], .012, .001, bevel=.0035, crown=.004, soft=.014, sym=True, mirror=False, ridge=crease(0, 30, .012), seam=[[(0, -50), (0, -29)]], step=.011, trim='Rubber', tw=.002, lines=[[(12, -22), (10, -38), (0, -44)], [(34, -14), (20, -40), (12, -50)]], lw=.0022)
for v_ in (-36, -43): strip('Rubber', 'Helmet', face, [(15, v_ + 6), (25 - (v_ + 38) * -.35, v_ + 11)], .0030, .0015, .0125)
panel(M_, 'Helmet', face, [(41, -7), (54, -1), (56, -22), (44, -42), (28, -58), (20, -62), (31, -44), (41, -26)], .013, .001, bevel=.0035, crown=.002, step=.010, corner=.004, trim='Steel', tw=.0015)
panel(A, 'Helmet', face, [(58, 2), (78, 2), (80, -18), (66, -40), (48, -56), (30, -62), (46, -44), (59, -23)], .013, .001, bevel=.0035, crown=.003, step=.011, trim='Steel', tw=.002, lines=[[(60, -16), (80, -12)]], lw=.0022)
panel(A, 'Helmet', face, [(0, -72), (18, -70), (27, -61), (21, -50), (12, -46), (9, -52), (0, -52)], .018, .001, bevel=.004, sym=True, mirror=False, step=.009, corner=.004, trim='Steel', tw=.002)
panel(B_, 'Helmet', ear, [(-36, 20), (-14, 34), (20, 36), (36, 20), (40, -20), (20, -42), (-12, -46), (-22, -28), (-30, -6)], .006, .001, bevel=.003, crown=.001, soft=.012)
# 後頭部: 青い板が横に重なる
panel(B_, 'Helmet', rear, [(0, 24), (36, 24), (60, 22), (56, 34), (34, 44), (0, 46)], .009, .001, bevel=.0035, crown=.003, soft=.016, sym=True, mirror=False, trim='Rubber', tw=.002)
panel(A, 'Helmet', rear, [(0, -4), (24, -2), (62, 2), (62, 18), (36, 20), (0, 20)], .013, .001, bevel=.0035, crown=.003, soft=.014, sym=True, mirror=False, trim='Steel', tw=.002, lines=[[(20, 0), (18, 19)]], lw=.0022)
panel(B_, 'Helmet', rear, [(0, -25), (34, -22), (62, -16), (62, -3), (24, -7), (0, -9)], .010, .001, bevel=.0035, crown=.003, soft=.014, sym=True, mirror=False, trim='Rubber', tw=.002)
panel(A, 'Helmet', rear, [(0, -50), (28, -48), (54, -37), (60, -20), (34, -26), (0, -29)], .010, .001, bevel=.003, crown=.003, soft=.014, sym=True, mirror=False, trim='Steel', tw=.002)
# 耳の白い円ばんと、うしろへ流れる角
eo, ea = V(.0930, 1.766, -.014), unit(V(1, .02, -.10))
m.lathe(M_, 'Helmet', eo, ea, [(.037, -.02), (.037, .012), (.033, .017), (.026, .017), (.024, .012), (.024, .004)], 44)
m.lathe('Steel', 'Helmet', eo, ea, [(.0240, .004), (.0230, .010), (.0215, .012)], 40); m.lathe(M_, 'Helmet', eo, ea, [(.0215, .004), (.0205, .018), (.016, .021), (.0004, .022)], 40)
spike('Fin', 'Helmet', [(.0925, 1.800, .052), (.1020, 1.834, .000), (.1060, 1.874, -.062), (.1040, 1.914, -.118), (.0985, 1.950, -.164)], (.012, .031, .032, .020, .0012), (.007, .014, .013, .008, .001), (0, 1, .55), n=24)

# ---------- 脚 ----------
hx = .109
thigh = loft([(.49, hx, 0, .050, .052, .052, 2.1), (.56, hx, .002, .057, .061, .060, 2.2), (.66, hx, .003, .066, .074, .071, 2.2), (.78, hx, .002, .078, .086, .084, 2.2),
              (.88, hx, 0, .085, .090, .095, 2.2), (.96, hx - .002, 0, .083, .084, .097, 2.2), (1.03, hx - .006, 0, .066, .066, .080, 2.1)])
m.tube('Suit', 'ThighR', thigh, .50, 1.02, 18, 32, cap=.03)
panel(A, 'ThighR', thigh, [(8, .930), (30, .968), (58, .984), (70, .900), (66, .780), (58, .690), (40, .650), (4, .642), (-26, .664), (-22, .760), (-6, .850)], .014, .002, bevel=.005, crown=.007, soft=.024, trim='Steel', tw=.003, lines=[[(4, .880), (30, .842), (66, .836)], [(30, .842), (24, .720), (-24, .712)]], lw=.0026)
panel(A, 'ThighR', thigh, [(74, .950), (92, .962), (122, .944), (134, .880), (126, .760), (108, .690), (82, .690), (72, .760)], .016, .003, bevel=.005, crown=.006, soft=.020, trim='Steel', tw=.003, lines=[[(74, .850), (104, .836), (132, .850)], [(104, .836), (98, .692)]], lw=.0026)
panel('Glow', 'ThighR', thigh, [(10, .690), (11, .700), (40, .708), (39, .698)], .003, .0225, bevel=.001, corner=.002, step=.008)
panel(B_, 'ThighR', thigh, [(-36, .628), (-32, .652), (0, .630), (34, .640), (62, .672), (66, .640), (34, .612), (0, .604)], .009, .001, bevel=.0035, crown=.003, trim='Rubber', tw=.002)
for v_ in (.628, .602, .576): panel('Rubber', 'ThighR', thigh, [(118, v_), (120, v_ + .018), (180, v_ + .020), (240, v_ + .018), (242, v_), (180, v_ - .002)], .006, .001, bevel=.003, step=.014)


def holster():
    for v_ in (.842, .742): panel('Rubber', 'ThighR', thigh, [(-178, v_), (-178, v_ + .020), (-90, v_ + .022), (0, v_ + .022), (90, v_ + .022), (178, v_ + .020), (178, v_), (90, v_), (0, v_), (-90, v_)], .006, .017, bevel=.002)
    panel('Gun', 'ThighR', thigh, [(66, .890), (68, .935), (112, .935), (116, .880), (108, .690), (98, .672), (80, .672), (72, .690)], .038, .024, bevel=.008, crown=.003, corner=.010, step=.013, trim='Rubber', tw=.002, lines=[[(70, .860), (112, .860)], [(76, .860), (80, .690)]], lw=.0026)
    panel('Glow', 'ThighR', thigh, [(92, .740), (92, .830), (95, .830), (95, .740)], .003, .0640, bevel=.001, corner=.002, step=.008)


right_only(holster)
for L in ([(-50, .930), (-44, .820), (-56, .700)], [(200, .905), (212, .800), (204, .690)], [(150, .940), (160, .800), (150, .700)]): strip('Rubber', 'ThighR', thigh, L, .003, .0012)
knee = V(hx, .54, 0)
m.sphere('Suit', 'ShinR', knee, .0590, ribs=13, depth=.030)
shin = loft([(.07, hx, 0, .039, .043, .043, 2.1), (.14, hx, 0, .041, .045, .045, 2.1), (.22, hx, -.002, .046, .049, .055, 2.2), (.32, hx, -.006, .055, .054, .076, 2.2),
             (.42, hx, -.004, .059, .057, .078, 2.2), (.49, hx, 0, .055, .056, .061, 2.1), (.54, hx, 0, .046, .048, .046, 2)])
m.tube('Boot', 'ShinR', shin, .07, .535, 16, 28, cap=.02)
shank = lambda u, v: .013 * (1 - np.sqrt((np.maximum(np.abs(u) - 12, 0) / 45) ** 2 + .001))
panel(A, 'ShinR', shin, [(0, .428), (22, .440), (46, .476), (66, .460), (66, .360), (54, .260), (48, .170), (42, .138), (20, .126), (0, .122)], .018, bevel=.0055, crown=.003, soft=.014, sym=True, trim='Steel', tw=.003, ridge=shank, lines=[[(13, .430), (16, .300), (12, .124)], [(16, .300), (60, .310)]], lw=.0026)
panel('Glow', 'ShinR', shin, [(30, .268), (31, .280), (50, .302), (49, .290)], .003, .0235, bevel=.001, corner=.002, step=.008, ridge=shank)
panel(A, 'ShinR', shin, [(72, .466), (72, .370), (60, .262), (54, .160), (86, .146), (112, .200), (126, .320), (126, .430), (104, .492), (82, .494)], .013, bevel=.004, crown=.005, soft=.018, trim='Steel', tw=.002, lines=[[(74, .400), (98, .380), (124, .400)], [(98, .380), (88, .150)]])
panel(A, 'ShinR', shin, back([(0, .300), (22, .306), (46, .350), (50, .420), (44, .486), (0, .474)]), .013, bevel=.004, crown=.007, soft=.022, trim='Steel', tw=.002, lines=[[(140, .410), (180, .392), (220, .410)]])
panel('Glow', 'ShinR', shin, back([(0, .318), (17, .324), (17, .334), (0, .328)]), .003, .0225, bevel=.001, corner=.002, step=.008)
panel(B_, 'ShinR', shin, back([(0, .140), (24, .144), (40, .200), (42, .290), (20, .288), (0, .282)]), .009, bevel=.0035, crown=.004, trim='Rubber', tw=.002)
# ひざ: 青い板と、下の白いくさび形
kshape = lambda g: facets(knee, half([((.40, .34, 1), .078 + g), ((.40, -.42, 1), .077 + g), ((0, 0, 1), .078 + g), ((1, .0, .42), .063 + g), ((.3, 1, .3), .092 + g), ((.3, -1, .3), .086 + g)]), 22)
kd = lambda g: dome(kshape(g), knee, V(0, .06, 1), Y)
panel('Rubber', 'ShinR', kd(-.010), [(0, 72), (30, 66), (62, 24), (60, -20), (32, -66), (0, -72)], .007, 0, bevel=.003, sym=True, step=.012)
panel(A, 'ShinR', kd(-.003), [(0, 66), (24, 62), (48, 24), (46, -10), (22, -34), (0, -40)], .015, 0, bevel=.0045, sym=True, corner=.004, step=.009, trim='Steel', tw=.003, lines=[[(-22, 20), (0, 8), (22, 20)]], lw=.0022)
panel(M_, 'ShinR', shin, [(0, .446), (20, .460), (44, .496), (58, .482), (44, .452), (24, .420), (0, .398)], .010, .0195, bevel=.0035, crown=.001, sym=True, corner=.004, trim='Steel', tw=.002, ridge=shank)

# ---------- 足 ----------
m.sphere('Rubber', 'BootR', V(hx, .10, 0), .049)
boot = loft([(-.083, 0, .052, .028, .034, .034, 2.3), (-.070, 0, .052, .040, .052, .038, 2.4), (-.035, 0, .054, .046, .066, .040, 2.4), (.005, 0, .054, .048, .066, .040, 2.4), (.045, 0, .050, .049, .054, .036, 2.4),
             (.090, 0, .044, .052, .042, .030, 2.4), (.135, 0, .040, .053, .036, .026, 2.4), (.175, 0, .037, .046, .031, .023, 2.3), (.203, 0, .034, .030, .020, .019, 2.2)], axis=Z, front=Y, side=X, origin=(hx, 0, 0))
m.tube('Boot', 'BootR', boot, -.083, .205, 22, 34, cap=.016)
cuff = loft([(.085, hx, -.004, .049, .056, .054, 2.2), (.125, hx, -.004, .049, .053, .054, 2.2), (.168, hx, -.004, .050, .052, .056, 2.2)])
m.tube('Boot', 'BootR', cuff, .088, .150, 6, 28, cap=.008)
panel(A, 'BootR', boot, [(-80, -.030), (-44, .004), (0, .022), (44, .004), (80, -.030), (82, .040), (52, .076), (0, .094), (-52, .076), (-82, .040)], .014, bevel=.004, crown=.003, trim='Steel', tw=.0025, ridge=crease(0, 70, .006), lines=[[(-80, .010), (0, .050), (80, .010)]], lw=.0024)
panel(B_, 'BootR', boot, [(-60, .106), (0, .116), (60, .106), (66, .150), (46, .186), (0, .196), (-46, .186), (-66, .150)], .005, .001, bevel=.002, crown=.003, soft=.014, lines=[[(-62, .134), (0, .142), (62, .134)]])
heel = dome(ball((hx, .058, -.030), (.0455, .056, .0545)), (hx, .058, -.030), -Z, Y)
panel(A, 'BootR', heel, [(0, 46), (26, 44), (52, 22), (64, -8), (60, -30), (0, -34)], .007, .001, bevel=.0025, sym=True, crown=0, trim='Steel', tw=.002)
sole = [(-.024, -.084), (.024, -.084), (.043, -.062), (.047, -.010), (.048, .045), (.056, .100), (.057, .145), (.045, .190), (.018, .2115), (-.018, .2115), (-.043, .190), (-.054, .145), (-.053, .100), (-.046, .045), (-.046, -.010), (-.043, -.062)]
for y, th, g in ((.0025, .012, .95), (.0145, .011, .92)): m.plate('Rubber', 'BootR', plane((hx, y, 0), X, Z, Y), [(a * g, b * .98) for a, b in sole], th, 0, .003, corner=.014)
m.plate('Rubber', 'BootR', plane((hx, .0030, 0), X, Z, -Y), sole, .0030, 0, .001, corner=.014, step=.05)

# ---------- 腕 ----------
ax = rig.ARM_X; sh = V(ax, 1.477, 0)
upper = loft([(1.16, ax, 0, .041, .043, .043, 2.1), (1.22, ax, 0, .046, .049, .049, 2.1), (1.30, ax, 0, .053, .058, .057, 2.1), (1.39, ax, 0, .058, .063, .062, 2.1), (1.47, ax, 0, .057, .062, .062, 2.1), (1.535, ax, 0, .040, .044, .044, 2)])
m.tube('Suit', 'ArmR', upper, 1.165, 1.535, 20, 28, cap=.022, h=lambda u, v: .0018 * np.sin(v * 190 + np.sin(np.radians(u)) * 2.4) * np.exp(-((v - 1.215) / .040) ** 2))
m.sphere('Suit', 'ArmR', sh, .063)
panel(A, 'ArmR', upper, [(46, 1.264), (40, 1.340), (54, 1.396), (90, 1.406), (128, 1.398), (148, 1.346), (140, 1.262), (116, 1.226), (70, 1.226)], .015, .002, bevel=.005, crown=.006, soft=.020, trim='Steel', tw=.003, lines=[[(44, 1.316), (78, 1.296), (90, 1.230)], [(78, 1.296), (146, 1.310)]], lw=.0026)
panel(M_, 'ArmR', upper, [(62, 1.244), (66, 1.276), (88, 1.282), (88, 1.250), (78, 1.238)], .004, .0205, bevel=.002, corner=.003, step=.010)
for L in ([(-10, 1.40), (-18, 1.32), (-10, 1.24)], [(168, 1.40), (176, 1.32), (170, 1.24)], [(214, 1.40), (206, 1.30), (214, 1.24)]): strip('Rubber', 'ArmR', upper, L, .003, .0012)
# 肩当て: 角ばった青い板。ふちの下に白い板がのぞき、橙の線が1本光る
both = lambda L: [((x, y, z * k), d) for (x, y, z), d in L for k in ((1, -1) if z else (1,))]
sp = sh + V(-.018, -.006, 0); pad = lambda g: dome(facets(sp, both([((1, .10, 0), .086 + g), ((1, -.55, .30), .092 + g), ((.50, 1, 0), .088 + g), ((.35, .10, 1), .086 + g), ((.75, .75, .55), .097 + g), ((.75, -.25, .75), .098 + g)]), 34), sp, V(1, .30, 0), Y)
panel(M_, 'PadR', pad(-.002), [(0, -72), (28, -70), (52, -56), (74, -30), (86, 6), (80, 36), (64, 34), (60, 0), (40, -28), (0, -36)], .020, 0, bevel=.005, crown=.001, sym=True, step=.010, trim='Steel', tw=.003, back=True, lines=[[(44, -60), (52, -26)]], lw=.0022)
po = [(0, -46), (30, -44), (48, -30), (60, -4), (62, 34), (50, 66), (26, 82), (0, 84)]
panel('Rubber', 'PadR', pad(-.001), [(a * 1.05, b * 1.03) for a, b in po], .010, 0, bevel=.003, sym=True, step=.014)
panel(A, 'PadR', pad(.009), po, .020, 0, bevel=.006, crown=.001, soft=.018, sym=True, step=.0095, trim='Steel', tw=.003, lines=[[(-62, 16), (-26, 2), (26, 2), (62, 16)], [(-26, 2), (-28, 82)], [(26, 2), (28, 82)]], lw=.0028, back=True)
panel('Glow', 'PadR', pad(.009), [(-22, -38), (-22, -33), (22, -33), (22, -38)], .003, .0205, bevel=.001, corner=.002, step=.008)
# 首と肩当ての間をうめる板
tc = V(ax - .072, 1.474, -.004); trap = dome(ball(tc, (.110, .078, .096)), tc, V(-.10, 1, 0), X)
panel(B_, 'ClavicleR', trap, [(0, -62), (30, -56), (54, -34), (62, 0), (56, 34), (30, 50), (0, 54)], .010, .002, bevel=.0045, crown=.004, soft=.018, sym=True, step=.013, trim='Rubber', tw=.003, lines=[[(-58, 12), (-20, 4), (20, 4), (58, 12)]], lw=.0024, back=True)
panel(M_, 'ClavicleR', trap, [(-36, -46), (-40, -6), (-32, 30), (32, 30), (40, -6), (36, -46)], .012, .0125, bevel=.005, crown=.004, corner=.008, step=.012, trim='Steel', tw=.003, lines=[[(-38, 0), (38, 0)]], lw=.0024, back=True)
el = V(ax, 1.182, 0)
m.sphere('Suit', 'ElbowR', el, .0470, ribs=11, depth=.030, nu=32, nv=12)
fore = loft([(.925, ax, 0, .030, .033, .033, 2.2), (.97, ax, 0, .034, .038, .037, 2.2), (1.05, ax, 0, .043, .047, .046, 2.2), (1.12, ax, 0, .048, .052, .051, 2.2), (1.18, ax, 0, .043, .045, .045, 2.1), (1.23, ax, 0, .045, .047, .047, 2.1)])
m.tube('Suit', 'ElbowR', fore, .93, 1.175, 10, 26, cap=.015)
fr_ = crease(98, 70, .009)
panel(A, 'ElbowR', fore, [(56, 1.020), (52, 1.110), (62, 1.160), (78, 1.216), (112, 1.220), (136, 1.166), (164, 1.120), (166, 1.040), (150, .962), (96, .950), (64, .962)], .019, .002, bevel=.005, crown=.004, soft=.014, trim='Steel', tw=.003, ridge=fr_, lines=[[(56, 1.090), (98, 1.072), (162, 1.090)], [(98, 1.072), (98, .954)]], lw=.0026)
panel(M_, 'ElbowR', fore, [(18, 1.000), (14, 1.090), (30, 1.140), (46, 1.150), (47, 1.090), (50, 1.010), (56, .962), (32, .962)], .015, .002, bevel=.0045, crown=.003, corner=.005, step=.011, trim='Steel', tw=.002, lines=[[(18, 1.060), (48, 1.050)]], lw=.0024)
panel('Glow', 'ElbowR', fore, [(84, 1.128), (86, 1.136), (112, 1.136), (114, 1.128)], .003, .0240, bevel=.001, corner=.002, step=.008, ridge=fr_)
panel(B_, 'ElbowR', fore, [(-172, 1.000), (-172, 1.106), (-120, 1.126), (-40, 1.126), (6, 1.110), (8, 1.000), (-60, .984), (-120, .984)], .010, .001, bevel=.0035, crown=.004, soft=.016, trim='Rubber', tw=.002, lines=[[(-170, 1.058), (6, 1.058)]])
panel(M_, 'ElbowR', fore, [(-176, .936), (-176, .972), (-90, .974), (0, .974), (90, .976), (176, .972), (176, .936), (90, .932), (0, .934), (-90, .934)], .014, .001, bevel=.0035, crown=.001)
ed = dome(ball(el, (.050, .056, .052)), el, V(.10, 0, -1), Y)
panel(A, 'ElbowR', ed, [(0, 62), (24, 56), (42, 20), (42, -20), (26, -52), (0, -56)], .011, 0, bevel=.0035, crown=.003, sym=True, step=.012, trim='Steel', tw=.0025)

# ---------- 手 ----------
hand = loft([(.836, ax, .008, .013, .038, .042, 2.7), (.862, ax, .008, .0180, .043, .045, 2.7), (.895, ax, .004, .0200, .040, .041, 2.6), (.925, ax, 0, .022, .031, .031, 2.4), (.948, ax, 0, .024, .027, .027, 2.2)])
m.tube('Rubber', 'HandR', hand, .838, .950, 8, 26, cap=.009)
panel(M_, 'HandR', hand, [(36, .868), (90, .856), (144, .868), (140, .914), (122, .932), (58, .932), (42, .914)], .010, bevel=.003, crown=.003, soft=.01, trim='Steel', tw=.002, lines=[[(50, .898), (130, .898)]], lw=.002)


def bone_tube(mat, bone, p, q, r, side):
    """2点をむすぶ指の節"""
    p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); a = (q - p) / L; f = unit(np.cross(a, side)); s = np.cross(f, a)
    seg = loft([(-r * .55, 0, 0, r * .80, r * .82, r * .82, 2.1), (L * .25, 0, 0, r, r, r, 2.2), (L * .75, 0, 0, r * .95, r * .96, r * .96, 2.2), (L + r * .5, 0, 0, r * .74, r * .76, r * .76, 2.1)], axis=a, front=f, side=s, origin=p)
    m.tube(mat, bone, seg, -r * .55, L + r * .5, 5, 14, cap=r * .6)


# 銃をにぎる手。にぎりの軸 D のまわりに指を巻く。人さし指は引き金へのばす
D, GC = rig.BLADE, rig.GRIP * rig.FLIP
at = lambda z: GC + D * ((z - GC[2]) / D[2])
a0 = unit(X - D * (X @ D)); a1 = np.cross(D, a0); a1 = a1 if a1[1] < 0 else -a1
for j, z in enumerate((.050, .022, -.006, -.032)):
    r = (.0128, .0132, .0128, .0116)[j]; c = at(z); R = .0165 + r; pts = [c + R * (np.cos(np.radians(k)) * a0 + np.sin(np.radians(k)) * a1) for k in (-22, 50, 122, 190)]
    if j == 0: pts = [pts[0], pts[0] + V(-.008, -.032, .002), pts[0] + V(-.018, -.054, .000), pts[0] + V(-.030, -.064, -.002)]
    bone_tube('Rubber', 'HandR', V(ax, .872, z * .9 + .003), pts[0], r, X)
    for k in range(3): bone_tube('Rubber', 'HandR', pts[k], pts[k + 1], r * (1 - .06 * k), D)
    m.sphere('Steel', 'HandR', pts[0] + V(.0095, .001, 0), .0074, nu=14, nv=7)
c = at(.060); pts = [V(ax - .008, .905, .034), V(ax - .030, .880, .050), c + .029 * unit(V(-.60, .70, .1)), c + .029 * unit(V(-.98, -.25, -.1)) + D * .002]
for k in range(3): bone_tube('Rubber', 'HandR', pts[k], pts[k + 1], .0132 * (1 - .06 * k), D if k else X)

# ---------- 拳銃 ----------
m.raw = True; G_ = 'GunR'; B, U, S_ = rig.BORE, rig.TOP, np.cross(rig.TOP, rig.BORE); H = rig.BARREL
on_ = lambda b, u=0., s=0.: GC + B * b + U * u + S_ * s  # 銃の中の位置: 前、上、横


def bar(mat, pts, h, w, sharp=7., n=14, rings=28):
    """前後にのびる角ばった棒。pts: (前, 上[, 横])、h・w: 高さと幅の半分"""
    sweep(mat, G_, [on_(*p) for p in pts], U, h, w, sharp=sharp, n=n, rings=rings)


def side(mat, outline, off, thick, bevel=.003, lift=0., **k):
    """左右の側面に張る板。outline: (前, 上)"""
    for g in (1, -1): m.plate(mat, G_, plane(on_(0, 0, g * off), B, U, S_ * g), outline, thick, lift, bevel, **{'corner': .003, 'step': .012, **k})


# にぎり・弾倉の底・引き金
sweep('Rubber', G_, [on_(.016, .046), on_(.002, .010), on_(-.016, -.040), on_(-.022, -.060)], B, (.023, .021, .022, .024), (.0125, .0135, .0135, .0140), sharp=3.2, n=14)
sweep('Gun', G_, [on_(-.020, -.056), on_(-.025, -.074)], B, (.027, .027), .0155, sharp=6, n=4)
sweep('Steel', G_, [on_(.032, .040), on_(.042, .010), on_(.064, .004), (on_(.086, .012)), on_(.092, .038)], S_, .006, .0028, n=22, rings=12)
sweep('Steel', G_, [on_(.052, .040), on_(.055, .026), on_(.062, .014)], S_, .004, .0032, n=8, rings=12)
# 下の枠と、上の四角い遊底
bar('Gun', [(-.034, .044), (.060, .044), (.180, .042), (.262, .044)], (.013, .014, .015, .013), (.0155, .0165, .0165, .0155))
bar('Gun', [(-.060, H + .006), (-.040, H + .008), (.120, H + .008), (.292, H + .008), (.306, H + .008)], (.019, .0265, .0275, .0265, .021), (.0175, .0220, .0225, .0220, .0175), n=20)
side('Dark', [(.096, .052), (.112, .092), (.284, .092), (.284, .056), (.270, .050)], .0212, .0035)
side('White', [(-.030, .060), (-.034, .090), (.060, .096), (.104, .088), (.090, .056), (.040, .052)], .0212, .0036); side('Blue', [(.030, .062), (.036, .080), (.070, .080), (.064, .062)], .0246, .0016, .0008, corner=.002)
side('Glow', [(.120, .067), (.126, .075), (.270, .075), (.270, .067)], .0245, .0016, .0006, corner=.001, step=.008)
for b in np.arange(-.050, -.026, .0075): bar('Steel', [(b, H + .008), (b + .0035, H + .008)], .0250, .0236, n=2, rings=16)
side('Steel', [(.110, .034), (.110, .048), (.250, .050), (.250, .034)], .0160, .003)
bar('Steel', [(-.040, H + .038), (-.026, H + .039)], .0055, .010, n=4, rings=12); bar('Steel', [(.272, H + .037), (.286, H + .037)], .0055, .0035, n=4, rings=12)
bar('Rubber', [(.060, H + .0360), (.250, H + .0360)], .0025, .0110, n=8, rings=12)
# 銃口
m.lathe('Steel', G_, on_(.300, H), B, [(.0155, 0), (.0155, .012), (.0125, .015), (.0085, .015), (.0075, .004)], 28); m.lathe('Glow', G_, on_(.304, H), B, [(.0076, .002), (.0004, .0022)], 20)
m.lathe('Gun', G_, on_(.258, .042), B, [(.0100, 0), (.0100, .024), (.0080, .026), (.0004, .026)], 20)
m.raw = False

rig.export(m, OUT, 'fast' in ARGS, 'plain' in ARGS)
