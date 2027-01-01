"""KAGERO の形を作り、動きをつけて Kagero.glb に書き出す。

骨組みと動きは gravis/Gravis.glb から受けつぐ（肩の位置だけ変える）。リポジトリの一番上で実行する。
  blender -b --factory-startup --python kagero/blender/build_kagero.py
座標: Yが上、+Zが前。骨の名前の R は +X 側（本人から見ると左手）。刀は -X 側の HandL が持つ。
"""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / 'gravis' / 'blender')]
from armor_kit import *  # noqa
import rig

OUT = Path(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv else HERE.parent / 'Kagero.glb'
V = lambda *a: np.array(a, float)


# ---------- 体格 ----------
# 下の形は細身の体で決めてあり、ここで骨ごとに太らせる。胴は高さで変え、腰を細いまま残して逆三角形にする
BULK = {'ArmR': (rig.ARM_X, 1.24, 1.24), 'ElbowR': (rig.ARM_X, 1.22, 1.22), 'ThighR': (.109, 1.18, 1.18), 'ShinR': (.109, 1.15, 1.15), 'BootR': (.109, 1.20, 1.13)}
TRUNK = np.array([(.86, 1.04, 1.02), (1.00, 1.05, 1.03), (1.10, 1.03, 1.02), (1.20, 1.08, 1.05), (1.30, 1.17, 1.12), (1.42, 1.22, 1.16), (1.50, 1.20, 1.13), (1.58, 1.10, 1.06), (1.68, 1.04, 1.03)])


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
C = 'Crimson'

# ---------- 胴 ----------
torso = loft([(.862, 0, .002, .070, .062, .070, 2), (.90, 0, 0, .118, .092, .104, 2.2), (.97, 0, 0, .160, .108, .126, 2.3), (1.04, 0, 0, .156, .104, .114, 2.4), (1.10, 0, 0, .143, .099, .100, 2.4),
              (1.18, 0, 0, .144, .106, .102, 2.4), (1.28, 0, 0, .166, .122, .120, 2.4), (1.37, 0, 0, .184, .134, .136, 2.45), (1.45, 0, 0, .183, .130, .138, 2.45),
              (1.51, 0, 0, .166, .106, .120, 2.3), (1.56, 0, 0, .118, .084, .096, 2.1), (1.60, 0, 0, .078, .070, .078, 2)])
m.tube('Suit', 'Torso', torso, .862, 1.60, 30, 48, cap=.03, mirror=False)
neck = loft([(1.52, 0, 0, .078, .074, .080, 2), (1.60, 0, .002, .062, .060, .064, 2), (1.72, 0, .004, .058, .056, .060, 2)])
m.tube('Rubber', 'Chest', neck, 1.53, 1.71, 20, 24, h=lambda u, v: .0014 * np.cos((v - 1.53) * 2 * np.pi / .020), mirror=False)
# 胸
panel(C, 'Chest', torso, [(1.3, 1.380), (1.3, 1.472), (10, 1.488), (22, 1.508), (38, 1.508), (54, 1.476), (67, 1.424), (70, 1.392), (56, 1.366), (36, 1.354), (13, 1.350)], .015, bevel=.005, crown=.004, soft=.016,
      ridge=bump(34, 1.440, 40, .060, .004), lines=[[(64, 1.440), (50, 1.426), (40, 1.374)]])
strip('Bronze', 'Chest', torso, [(0, 1.481), (6, 1.486), (12, 1.503), (22, 1.519), (37, 1.519)], .010, .014)
panel('Bronze', 'Chest', torso, [(0, 1.458), (4, 1.474), (4.5, 1.497), (0, 1.497)], .020, .002, sym=True, corner=.003, bevel=.003, step=.01, mirror=False)
panel(C, 'Chest', torso, [(0, 1.371), (13, 1.341), (36, 1.345), (56, 1.357), (71, 1.381), (80, 1.366), (82, 1.290), (70, 1.232), (57, 1.250), (40, 1.290), (21, 1.314), (0, 1.322)], .012, bevel=.004, crown=.004, soft=.015, sym=True, mirror=False,
      lines=[[(38, 1.345), (48, 1.312), (58, 1.250)]], trim='Rubber')
panel(C, 'Chest', torso, [(9, 1.440), (12, 1.486), (26, 1.505), (46, 1.494), (63, 1.446), (50, 1.436), (38, 1.418), (22, 1.418)], .009, .016, bevel=.0035, crown=.002, soft=.01, ridge=bump(34, 1.450, 34, .040, .006), trim='Bronze', tw=.0035, corner=.003)
panel('Gunmetal', 'Chest', torso, [(0, 1.330), (7, 1.372), (11.5, 1.425), (7, 1.470), (0, 1.490)], .030, .001, bevel=.006, sym=True, corner=.003, mirror=False, step=.01)
panel('Bronze', 'Chest', torso, [(0, 1.346), (5, 1.378), (8.8, 1.425), (5, 1.460), (0, 1.476)], .004, .030, bevel=.002, sym=True, corner=.002, mirror=False, step=.01)
panel('Glow', 'Chest', torso, [(0, 1.366), (3.4, 1.388), (6, 1.424), (3.4, 1.448), (0, 1.460)], .005, .033, bevel=.0025, crown=.003, soft=.008, sym=True, corner=.002, mirror=False, step=.008)
# わき: 黒い窓と、真ちゅうの細い棒
panel('Shell', 'Chest', torso, [(86, 1.268), (86, 1.366), (100, 1.378), (116, 1.356), (116, 1.268), (101, 1.244)], .009, crown=.003, soft=.012)
for u in (93, 102): panel('Bronze', 'Chest', torso, [(u - 2.2, 1.292), (u - 1, 1.340), (u + 2.2, 1.343), (u + 1, 1.295)], .005, .0125, corner=.0015, bevel=.0015, step=.01)
# 腹。かみ合う4段
prev = 1.320
for i, b in enumerate((1.282, 1.230, 1.178, 1.112)):
    w, t = (20, 24, 26, 26)[i], prev - .005; w0 = w - 4 if i == 0 else w
    panel('Shell', 'Torso', torso, [(0, b), (9, b), (14, b + .014), (w, b + .018), (w0, t + .014 - (.010 if i == 0 else 0)), (14, t + (.004 if i == 0 else .013)), (9, t), (0, t)], .010, bevel=.0035, crown=.005, soft=.014, sym=True, mirror=False); prev = b
strip('Glow', 'Torso', torso, [(43, 1.262), (39, 1.235), (35.5, 1.180), (34, 1.112)], .0050, .008)
panel('Bronze', 'Torso', torso, [(38, 1.262), (43, 1.284), (51, 1.262), (43, 1.242)], .008, corner=.002, bevel=.002, step=.01)
panel('Leather', 'Torso', torso, [(39, 1.112), (41, 1.180), (45, 1.232), (56, 1.238), (69, 1.218), (86, 1.236), (92, 1.180), (90, 1.112)], .007, bevel=.003, crown=.005, soft=.02, lines=[[(42, 1.195), (60, 1.178), (90, 1.196)], [(40, 1.146), (62, 1.136), (91, 1.150)]])
# 背中
panel(C, 'Chest', torso, back([(0, 1.284), (6, 1.287), (14, 1.342), (9, 1.374), (8.5, 1.470), (15, 1.500), (12, 1.528), (0, 1.532)]), .021, bevel=.005, crown=.005, soft=.014, mirror=False, lines=[[(173, 1.40), (175, 1.372), (185, 1.372), (187, 1.40)], [(168, 1.502), (192, 1.502)]])
panel(C, 'Chest', torso, [(159, 1.514), (140, 1.524), (119, 1.488), (106, 1.440), (104, 1.392), (118, 1.356), (134, 1.366), (146, 1.402), (151, 1.452)], .016, bevel=.0045, crown=.012, soft=.028, lines=[[(107, 1.418), (124, 1.424), (143, 1.468), (150, 1.500)]])
panel(C, 'Chest', torso, [(162, 1.500), (168.5, 1.470), (168, 1.380), (163, 1.342), (150, 1.326), (124, 1.338), (138, 1.358), (150, 1.396), (155, 1.450), (158, 1.492)], .013, bevel=.004, crown=.006, soft=.016)
panel(C, 'Torso', torso, [(120, 1.334), (150, 1.316), (163, 1.330), (160, 1.292), (142, 1.262), (120, 1.236)], .010, bevel=.004, crown=.004, soft=.014, trim='Rubber')
strip('Bronze', 'Torso', torso, [(149, 1.314), (140, 1.268)], .006, .004, .0125)
for y in (1.252, 1.210, 1.168): panel('Shell', 'Torso', torso, back([(0, y - .020), (15, y + .012), (15, y + .028), (0, y - .002)]), .008, bevel=.003, crown=.002, mirror=False, corner=.003)
panel('Leather', 'Torso', torso, [(96, 1.112), (96, 1.225), (118, 1.222), (142, 1.246), (158, 1.262), (156, 1.180), (158, 1.112)], .006, bevel=.003, crown=.005, soft=.02, lines=[[(97, 1.190), (128, 1.166), (157, 1.178)]])
# えり: 前が開いた立ちえり
collar = loft([(1.490, 0, 0, .142, .100, .118, 2.1), (1.525, 0, 0, .134, .104, .118, 2.1), (1.560, 0, -.002, .106, .090, .102, 2.1), (1.610, 0, -.004, .080, .076, .084, 2.1), (1.680, 0, -.006, .078, .078, .086, 2.1)])
panel(C, 'Chest', collar, [(32, 1.542), (35, 1.592), (48, 1.622), (85, 1.632), (130, 1.654), (161, 1.660), (163, 1.540), (140, 1.532), (100, 1.526), (60, 1.526)], .009, .001, bevel=.0035, crown=.002, back=True, lines=[[(35, 1.584), (84, 1.584), (128, 1.606), (162, 1.606)], [(128, 1.606), (134, 1.533)]], trim='Rubber', tw=.002)
panel(C, 'Chest', collar, back([(0, 1.538), (14, 1.542), (15.5, 1.662), (0, 1.664)]), .012, .001, bevel=.0035, back=True, mirror=False, lines=[[(167, 1.582), (173, 1.596), (187, 1.596), (193, 1.582)], [(165, 1.632), (195, 1.632)]])
# のどを守る二段の当て
m.raw = True
for i, (y0, y1, R) in enumerate(((1.500, 1.556, .126), (1.546, 1.606, .104))):
    tier = loft([(y0, 0, .006, R * 1.12, R * 1.10, R, 2.2), (y1, 0, .006, R * .92, R * .90, R * .9, 2.2)])
    panel(C if i else 'Shell', 'Chest', tier, [(0, y0 - .012), (24, y0), (50, y0 + .008), (54, y1), (28, y1), (0, y1 - .010)], .009, 0, bevel=.003, back=True, sym=True, mirror=False, corner=.004, trim='Bronze', tw=.003, ridge=crease(0, 40, .006), seam=[[(0, y0 - .01), (0, y1)]])
m.raw = False
# 肩ごしのベルトと留め具
strap = Surface(lambda u, v: np.stack([.122 + u + 0 * v, 1.418 + .137 * np.cos(np.radians(v)) - .55 * u, .114 * np.sin(np.radians(v)) - .002], -1), lambda u, v: np.stack([.10 + 0 * u, 1.40 + 0 * u, 0 * u], -1), eps=(.0005, .05))
m.plate('Leather', 'Chest', strap, [(-.024, -66), (.024, -66), (.024, 70), (-.024, 70)], .008, 0, .003, step=.012)
panel(C, 'Chest', strap, [(-.028, -40), (.028, -40), (.031, 0), (.028, 40), (-.028, 40), (-.031, 0)], .017, 0, bevel=.0045, crown=.003, soft=.01, corner=.005, lines=[[(-.030, 22), (.030, 22)], [(-.030, -22), (.030, -22)]])
for a in (1, -1):
    m.plate('Gunmetal', 'Chest', strap, [(-.025, a * 43), (.025, a * 43), (.025, a * 63), (-.025, a * 63)], .014, 0, .003, corner=.004, step=.01)
    m.plate('Rubber', 'Chest', strap, [(-.016, a * 47), (.016, a * 47), (.016, a * 59), (-.016, a * 59)], .003, .0125, .001, corner=.002, step=.01)

# ---------- 腰 ----------
m.plate('Leather', 'Hips', torso, [(8, 1.050), (8, 1.095), (90, 1.098), (178.6, 1.095), (178.6, 1.050), (90, 1.052)], .013, .001, .0035, crown=.001)
for a, b in ((25, 66), (116, 153)):
    panel(C, 'Hips', torso, [(a, 1.043), (a, 1.102), (b, 1.104), (b, 1.045)], .017, .001, bevel=.004, corner=.006)
    panel('Leather', 'Hips', torso, [(a + 5, 1.053), (a + 5, 1.092), (b - 5, 1.094), (b - 5, 1.055)], .002, .0165, bevel=.001, corner=.003)
panel('Gunmetal', 'Hips', torso, [(0, 1.040), (10, 1.040), (12.5, 1.048), (12.5, 1.097), (10, 1.105), (0, 1.105)], .021, .001, bevel=.004, corner=.003, sym=True, mirror=False, lines=[[(8, 1.041), (8, 1.104)]])
panel('Gunmetal', 'Hips', torso, [(0, 1.052), (5.5, 1.052), (5.5, 1.093), (0, 1.093)], .004, .021, bevel=.0015, corner=.002, sym=True, mirror=False, lines=[[(0, 1.0725), (5, 1.0725)]], step=.008)
panel('Gunmetal', 'Hips', torso, back([(0, 1.044), (21, 1.044), (23, 1.052), (23, 1.094), (21, 1.101), (0, 1.101)]), .018, .001, bevel=.004, corner=.003, mirror=False, lines=[[(166, 1.045), (166, 1.100)], [(194, 1.045), (194, 1.100)]])
panel('Shell', 'Hips', torso, back([(0, 1.006), (13, 1.006), (24, 1.036), (24, 1.041), (0, 1.041)]), .010, .001, bevel=.0035, crown=.003, mirror=False)
panel(C, 'Hips', torso, [(76, 1.030), (74, 1.105), (80, 1.116), (106, 1.116), (111, 1.105), (109, 1.030), (92, 1.022)], .030, .001, bevel=.006, corner=.008, lines=[[(76, 1.046), (109, 1.046)]])
for L in ([(20, 1.036), (30, .985), (28, .930)], [(48, 1.036), (56, .990), (52, .950)], [(150, 1.000), (128, .985), (112, .950)]): strip('Rubber', 'Hips', torso, L, .003, .0012)
strip('Rubber', 'Hips', torso, [(0, 1.030), (0, .960), (0, .900)], .003, .0012, mirror=False); strip('Rubber', 'Hips', torso, [(180, 1.000), (180, .960), (180, .900)], .003, .0012, mirror=False)

# 草ずり: 帯の下に重なる板。中央は腰に、左右は太ももについて動く
flare = loft([(.80, 0, .004, .150, .150, .160, 2.3), (.90, 0, .002, .160, .138, .150, 2.3), (1.05, 0, 0, .160, .112, .126, 2.3)]); m.raw = True
for y0, y1, w0, w1, up in ((.835, .925, 7, 17, 0), (.905, .985, 16, 20, .006), (.965, 1.050, 19, 21, .012)):
    panel(C, 'Hips', flare, [(0, y0 - .016), (w0, y0), (w1, y1 - .010), (w1, y1), (0, y1)], .010, up, bevel=.0035, back=True, sym=True, mirror=False, corner=.004, trim='Bronze', tw=.003, ridge=crease(0, 26, .008), seam=[[(0, y0), (0, y1)]])
m.raw = False

# ---------- 頭 ----------
HC = V(0, 1.772, -.002)


def head(d):
    x, y, z = d[..., 0], d[..., 1], d[..., 2]; low = np.clip(-y, 0, 1); fr = .5 + .5 * np.tanh(3 * z); bk = 1 - fr
    hy = np.clip(y, 0, 1); X_ = x * .101 * (1 + .30 * hy * (1 - hy)) * (1 - .36 * low ** 1.6 * fr - .14 * low ** 2 * bk)
    Z_ = z * (.119 * fr + .127 * bk) * (1 - .36 * low ** 1.6 * bk) + .030 * low ** 1.5 * fr - .012 * np.clip(y, 0, 1) ** 2
    return HC + 1.03 * np.stack([X_, y * np.where(y > 0, .148, .152), Z_], -1)


face, ear, crown, rear = dome(head, HC, Z, Y), dome(head, HC, X, Y), dome(head, HC, Y, -Z), dome(head, HC, -Z, Y)
t, l = np.meshgrid(np.linspace(0, 2 * np.pi, 57), np.linspace(-1.5605, 1.5605, 33)); e = 1e-3
dirs = lambda t, l: np.stack([np.sin(l), np.cos(l) * np.sin(t), np.cos(l) * np.cos(t)], -1)
P = head(dirs(t, l)); N = unit(np.cross(head(dirs(t + e, l)) - P, head(dirs(t, l + e)) - P)); N *= np.sign((N * (P - HC)).sum(-1, keepdims=True))
m.grid('Shell', 'Helmet', P, N, np.dstack([t * .12, l * .10]), mirror=False)
# ひたいから鼻すじへ下りる黒い兜
panel('Shell', 'Helmet', crown, [(0, -105), (7, -98), (20, -80), (31, -60), (35, -40), (31, -10), (27, 22), (24, 60), (0, 64)], .006, .001, bevel=.0035, crown=.004, soft=.016, sym=True, mirror=False, step=.012,
      lines=[[(0, -62), (8, -58), (15, -44), (15, -20), (8, -4), (0, 0)], [(0, 18), (26, 18)]])
# 目の上から後ろへ抜ける赤い帯
panel(C, 'Helmet', crown, [(24, -80), (35, -61), (39, -40), (35, -10), (30.5, 22), (27.5, 60), (42, 54), (46, 22), (51, -10), (59, -32), (70, -50), (60, -64), (42, -76)], .006, .001, bevel=.003, crown=.003, soft=.012, step=.012, lines=[[(37, -24), (55, -18)]])
# 目
panel('Rubber', 'Helmet', face, [(4, -15), (10, -5), (30, 6), (57, 20), (64, 16), (54, -2), (34, -14), (16, -19)], .0035, .001, bevel=.001, step=.01, corner=.003)
panel('Glow', 'Helmet', face, [(9, -12), (15, -6), (32, 2), (57, 15), (57, 11), (48, -1), (34, -9.5), (19, -14.5)], .003, .0040, bevel=.0012, corner=.002, step=.008, crown=.001, soft=.004)
# 口もと
panel('Shell', 'Helmet', face, [(0, -19), (9, -20), (22, -20), (28, -29), (26, -46), (16, -61), (9, -65), (0, -61)], .007, .001, bevel=.003, crown=.003, soft=.014, sym=True, mirror=False, ridge=crease(0, 30, .006), seam=[[(0, -60), (0, -20)]], step=.011,
      lines=[[(20, -22), (15, -42), (8, -52), (0, -52)]])
panel(C, 'Helmet', face, [(28, -15), (46, -7), (60, 5), (73, 4), (65, -11), (52, -25), (44, -46), (31, -64), (18, -72), (17, -65), (29, -48), (32, -30)], .006, .001, bevel=.0025, crown=.001, step=.011)
panel('Shell', 'Helmet', ear, [(-38, -26), (-14, -24), (26, -34), (40, -52), (10, -62), (-20, -60), (-36, -46)], .007, .001, bevel=.003, crown=.003, soft=.012, lines=[[(-36, -40), (0, -42), (32, -44)]])
# 後頭部
panel(C, 'Helmet', rear, [(0, 1), (36, 1), (66, -1), (80, 3), (78, 22), (50, 20), (23, 20), (16, 12), (0, 12)], .009, .001, bevel=.003, crown=.002, sym=True, mirror=False, trim='Rubber', tw=.0025)
panel('Shell', 'Helmet', rear, [(0, 16), (13, 16), (20, 24), (58, 25), (50, 46), (22, 55), (0, 57)], .011, .001, bevel=.0035, crown=.004, soft=.016, sym=True, mirror=False)
panel('Shell', 'Helmet', rear, [(0, -14), (26, -10), (62, -9), (60, -32), (36, -48), (0, -52)], .008, .001, bevel=.003, crown=.004, soft=.014, sym=True, mirror=False, lines=[[(0, -30), (30, -27), (60, -20)]])
eo, ea = V(.0930, 1.773, -.029), unit(V(1, .02, -.12))
m.lathe('Shell', 'Helmet', eo, ea, [(.040, -.02), (.040, .009), (.036, .014), (.030, .014), (.028, .010), (.028, .004)], 44)
m.lathe('Gunmetal', 'Helmet', eo, ea, [(.0285, .006), (.0265, .010), (.0245, .006)], 44)
m.lathe('Shell', 'Helmet', eo, ea, [(.0250, .004), (.0240, .013), (.019, .016), (.0004, .017)], 40)

m.raw = True
# とさか、金の前立て、ひたいの石
spike(C, 'Helmet', [(0, 1.838, .118), (0, 1.905, .098), (0, 1.940, .020), (0, 1.922, -.080), (0, 1.880, -.180)], (.010, .026, .034, .030, 0), (.006, .011, .012, .010, 0), Y + .3 * Z, mirror=False, n=22, edge='Bronze')
spike('Bronze', 'Helmet', [(.004, 1.822, .124), (.046, 1.862, .134), (.098, 1.922, .116), (.128, 2.010, .070), (.128, 2.085, .030)], (.012, .019, .021, .014, 0), (.007, .008, .007, .005, 0), (.75, -.65, 0), n=20)
gem = plane((0, 1.834, .127), X, unit(V(0, 1, -.28)), unit(V(0, .28, 1)))
for mat_, k, th, up in (('Bronze', 1, .010, 0), ('Glow', .58, .005, .009)): m.plate(mat_, 'Helmet', gem, [(a * k, b * k) for a, b in ((0, -.034), (.019, -.004), (.012, .022), (0, .032), (-.012, .022), (-.019, -.004))], th, up, .002, corner=.001, step=.01, mirror=False)
# 横へ開いた吹き返しと、首を守る三段のしころ
spike(C, 'Helmet', [(.090, 1.772, .052), (.132, 1.798, .034), (.186, 1.848, -.012)], (.030, .034, 0), (.007, .008, 0), (.25, .75, .6), edge='Bronze', n=10)
for y0, y1, a in ((1.700, 1.752, 58), (1.650, 1.712, 66), (1.596, 1.664, 76)):
    g = (1.752 - y1) * .22; tier = loft([(y0, 0, -.004, .136 + g, .124 + g, .152 + g, 2.2), (y1, 0, -.004, .104 + g, .104 + g, .122 + g, 2.2)])
    rim_ = [(a, y1), (a - 5, (y0 + y1) / 2), (a + 6, y0 + .004), (120, y0), (180, y0 - .006), (240, y0), (354 - a, y0 + .004), (365 - a, (y0 + y1) / 2), (360 - a, y1), (180, y1)]
    panel(C, 'Helmet', tier, rim_, .007, 0, bevel=.0025, back=True, mirror=False, corner=.004)
    panel('Bronze', 'Helmet', tier, [(a - 3, y0 + .012), (a + 5, y0 + .001), (120, y0 - .003), (180, y0 - .009), (240, y0 - .003), (355 - a, y0 + .001), (363 - a, y0 + .012), (240, y0 + .008), (180, y0 + .002), (120, y0 + .008)], .010, 0, bevel=.002, back=True, mirror=False, corner=.002)
# あごの刃
spike('Shell', 'Helmet', [(0, 1.692, .108), (0, 1.660, .118), (0, 1.622, .112)], (.018, .020, 0), (.012, .014, 0), X, mirror=False, n=8)
m.raw = False

# ---------- 脚 ----------
hx = .109
thigh = loft([(.49, hx, 0, .050, .052, .052, 2.1), (.56, hx, .002, .058, .062, .060, 2.2), (.66, hx, .003, .068, .076, .072, 2.2), (.78, hx, .002, .080, .088, .086, 2.2),
              (.88, hx, 0, .087, .092, .097, 2.2), (.96, hx - .002, 0, .084, .086, .098, 2.2), (1.03, hx - .006, 0, .066, .066, .080, 2.1)])
m.tube('Suit', 'ThighR', thigh, .50, 1.02, 18, 32, cap=.03)
panel(C, 'ThighR', thigh, [(64, .934), (100, .940), (124, .902), (131, .800), (117, .694), (88, .674), (60, .716), (47, .790), (46, .892)], .012, bevel=.004, crown=.007, soft=.022, trim='Bronze', tw=.003, lines=[[(48, .880), (84, .862), (98, .800), (129, .782)], [(98, .800), (92, .690)]])
for L in ([(22, .950), (30, .860), (26, .770), (10, .690), (-20, .660)], [(150, .900), (160, .800), (150, .700), (128, .664)], [(-50, .930), (-44, .820), (-56, .700)], [(200, .905), (212, .800), (204, .690)]): strip('Rubber', 'ThighR', thigh, L, .003, .0012)
panel('Shell', 'ThighR', thigh, [(-26, .612), (-20, .640), (22, .640), (28, .612), (18, .604), (-16, .604)], .008, bevel=.003)
# 前もも: 二段の佩楯
panel(C, 'ThighR', thigh, [(-34, .722), (-36, .800), (0, .806), (36, .800), (34, .716), (18, .680), (0, .664), (-18, .684)], .010, .001, bevel=.004, crown=.007, soft=.02, trim='Bronze', tw=.003, ridge=crease(0, 40, .008), seam=[[(0, .67), (0, .80)]])
panel(C, 'ThighR', thigh, [(-32, .800), (-36, .880), (-14, .902), (14, .912), (38, .896), (37, .796), (18, .770), (0, .756), (-18, .772)], .017, .002, bevel=.005, crown=.007, soft=.02, trim='Bronze', tw=.003, ridge=crease(0, 40, .008), seam=[[(0, .76), (0, .90)]])
panel(C, 'ThighR', thigh, [(-22, .905), (-26, .975), (-18, 1.002), (34, 1.006), (72, 1.004), (76, .930), (52, .892), (16, .876)], .012, .012, bevel=.004, crown=.004, soft=.02, trim='Bronze', tw=.003, lines=[[(-22, .944), (74, .952)]])
for i, (y0, y1, up) in enumerate(((.800, .880, .003), (.862, .950, .009))): panel(C, 'ThighR', thigh, [(134, y0 + .010), (170, y0 - .006), (206, y0 + .006), (212, y1 - .010), (204, y1), (136, y1)], .010, up, bevel=.0035, crown=.005, soft=.02, trim='Bronze', tw=.003)
knee = V(hx, .54, 0)
m.sphere('Suit', 'ShinR', knee, .0600, ribs=13, depth=.030)
shin = loft([(.07, hx, 0, .040, .044, .044, 2.1), (.14, hx, 0, .042, .046, .046, 2.1), (.22, hx, -.002, .047, .050, .056, 2.2), (.32, hx, -.006, .056, .055, .078, 2.2),
             (.42, hx, -.004, .060, .058, .080, 2.2), (.49, hx, 0, .056, .057, .062, 2.1), (.54, hx, 0, .046, .048, .046, 2)])
m.tube('Leather', 'ShinR', shin, .07, .535, 16, 28, cap=.02)
panel(C, 'ShinR', shin, [(0, .450), (15, .454), (32, .496), (66, .506), (82, .484), (85, .405), (77, .350), (64, .312), (58, .210), (68, .178), (62, .140), (34, .130), (0, .136)], .013, bevel=.004, crown=.003, soft=.012, sym=True, trim='Bronze', tw=.0025,
      ridge=lambda u, v: .010 * (1 - np.sqrt((np.maximum(np.abs(u) - 15, 0) / 45) ** 2 + .001)), lines=[[(15, .452), (15, .134)], [(38, .455), (60, .425), (52, .400)], [(16, .190), (58, .200)]])
panel('Bronze', 'ShinR', shin, [(0, .428), (9, .428), (12, .443), (0, .443)], .004, .024, bevel=.0015, corner=.002, sym=True, step=.01)
panel(C, 'ShinR', shin, back([(0, .372), (13, .372), (21, .346), (48, .326), (78, .368), (86, .420), (86, .486), (60, .508), (28, .494), (20, .474), (0, .474)]), .012, bevel=.004, crown=.007, soft=.022, trim='Bronze', tw=.0025)
panel('Bronze', 'ShinR', shin, back([(0, .352), (12, .352), (10, .366), (0, .366)]), .010, bevel=.002, corner=.002, step=.01)
panel('Shell', 'ShinR', shin, back([(0, .150), (52, .150), (60, .200), (62, .300), (44, .314), (18, .334), (0, .334)]), .005, bevel=.0025, crown=.003, soft=.015)
panel('Leather', 'ShinR', shin, back([(0, .104), (90, .104), (92, .132), (0, .136)]), .010, bevel=.003)
kshape = lambda g: facets(knee, half([((.40, .34, 1), .079 + g), ((.40, -.42, 1), .078 + g), ((0, 0, 1), .078 + g), ((1, .0, .42), .064 + g), ((.3, 1, .3), .092 + g), ((.3, -1, .3), .086 + g)]), 22)
kd = lambda g: dome(kshape(g), knee, V(0, .06, 1), Y)
panel(C, 'ShinR', kd(-.004), [(0, 58), (24, 55), (46, 22), (45, -14), (24, -52), (0, -56)], .010, 0, bevel=.0035, sym=True, corner=.004, step=.009, trim='Bronze', tw=.0025, lines=[[(18, 55), (22, 16), (15, -53)], [(-22, 16), (22, 16)]])
panel('Rubber', 'ShinR', kd(-.010), [(0, 72), (30, 66), (62, 24), (60, -20), (32, -66), (0, -72)], .007, 0, bevel=.003, sym=True, step=.012)

spike(C, 'ShinR', [(hx, .520, .088), (hx, .580, .112), (hx, .650, .118)], (.034, .030, 0), (.014, .016, 0), X, edge='Bronze', n=10)
for y in (.330, .400): spike('Bronze', 'ShinR', [(hx + .060, y, -.020), (hx + .092, y + .048, -.040), (hx + .112, y + .108, -.066)], (.018, .014, 0), (.005, .005, 0), (0, .4, 1), n=9)

# ---------- 足 ----------
m.sphere('Rubber', 'BootR', V(hx, .10, 0), .049)
boot = loft([(-.083, 0, .052, .028, .034, .034, 2.3), (-.070, 0, .052, .040, .052, .038, 2.4), (-.035, 0, .054, .046, .066, .040, 2.4), (.005, 0, .054, .048, .066, .040, 2.4), (.045, 0, .050, .049, .054, .036, 2.4),
             (.090, 0, .044, .052, .042, .030, 2.4), (.135, 0, .040, .053, .034, .026, 2.4), (.175, 0, .037, .046, .028, .023, 2.3), (.203, 0, .034, .030, .018, .019, 2.2)], axis=Z, front=Y, side=X, origin=(hx, 0, 0))
m.tube('Leather', 'BootR', boot, -.083, .205, 22, 34, cap=.016)
cuff = loft([(.085, hx, -.004, .049, .056, .054, 2.2), (.125, hx, -.004, .049, .053, .054, 2.2), (.168, hx, -.004, .050, .052, .056, 2.2)])
m.tube('Leather', 'BootR', cuff, .088, .134, 6, 28, cap=.008)
panel(C, 'BootR', boot, [(-66, .020), (-40, .008), (0, .014), (40, .008), (66, .020), (70, .058), (48, .076), (20, .084), (-20, .084), (-48, .076), (-70, .058)], .011, bevel=.004, crown=.002, trim='Rubber', tw=.002, lines=[[(-22, .013), (-19, .083)], [(22, .013), (19, .083)]])
# つま先: 三段の鉄ぐつ
for i, (a, b) in enumerate(((.078, .122), (.112, .160), (.150, .196))): panel(C, 'BootR', boot, [(-64, a + .002), (-30, a - .008), (0, a - .014), (30, a - .008), (64, a + .002), (62, b - .006), (0, b), (-62, b - .006)], .013 - .003 * i, .001, bevel=.004, crown=.003, soft=.012, trim='Bronze', tw=.0025, ridge=crease(0, 60, .005), seam=[[(0, a), (0, b)]])
strip('Rubber', 'BootR', boot, [(-84, .110), (-40, .122), (0, .126), (40, .122), (84, .110)], .003, .0014)
heel = dome(ball((hx, .058, -.030), (.0455, .056, .0545)), (hx, .058, -.030), -Z, Y)
panel(C, 'BootR', heel, [(0, 40), (26, 38), (52, 20), (64, -8), (60, -34), (0, -38)], .005, .001, bevel=.002, sym=True, crown=0, trim='Rubber', tw=.002)
sole = [(-.024, -.084), (.024, -.084), (.043, -.062), (.047, -.010), (.048, .045), (.056, .100), (.057, .145), (.045, .190), (.018, .2115), (-.018, .2115), (-.043, .190), (-.054, .145), (-.053, .100), (-.046, .045), (-.046, -.010), (-.043, -.062)]
for y, th, g in ((.0025, .011, 1.04), (.0135, .010, 1.0)): m.plate('Rubber', 'BootR', plane((hx, y, 0), X, Z, Y), [(a * g, b * (1.01 if g > 1 else 1)) for a, b in sole], th, 0, .003, corner=.014)
m.plate('Rubber', 'BootR', plane((hx, .0030, 0), X, Z, -Y), sole, .0030, 0, .001, corner=.014, step=.05)

# ---------- 腕 ----------
ax = rig.ARM_X; sh = V(ax, 1.477, 0)
upper = loft([(1.16, ax, 0, .041, .043, .043, 2.1), (1.22, ax, 0, .047, .050, .050, 2.1), (1.30, ax, 0, .054, .060, .058, 2.1), (1.39, ax, 0, .059, .065, .064, 2.1), (1.47, ax, 0, .057, .062, .062, 2.1), (1.535, ax, 0, .040, .044, .044, 2)])
m.tube('Suit', 'ArmR', upper, 1.165, 1.535, 14, 28, cap=.022, h=lambda u, v: .0016 * np.sin(v * 170 + np.sin(np.radians(u)) * 2) * np.exp(-((v - 1.20) / .035) ** 2))
m.sphere('Suit', 'ArmR', sh, .063)
for L in ([(20, 1.40), (30, 1.32), (18, 1.24)], [(160, 1.40), (150, 1.32), (165, 1.24)]): strip('Rubber', 'ArmR', upper, L, .003, .0012)
panel('Shell', 'ArmR', upper, [(-46, 1.250), (-50, 1.330), (-30, 1.372), (28, 1.372), (48, 1.330), (44, 1.250), (18, 1.224), (-20, 1.224)], .007, bevel=.003, crown=.010, soft=.024, lines=[[(-44, 1.300), (0, 1.282), (44, 1.300)]])
panel('Shell', 'ArmR', upper, [(140, 1.240), (136, 1.340), (180, 1.366), (224, 1.340), (220, 1.240), (180, 1.222)], .007, bevel=.003, crown=.009, soft=.024)
both = lambda L: [((x, y, z * k), d) for (x, y, z), d in L for k in ((1, -1) if z else (1,))]
pad = lambda g: dome(facets(sh, both([((1, .30, 0), .076 + g), ((1, -.45, .30), .078 + g), ((.55, 1, 0), .077 + g), ((.55, .15, 1), .083 + g), ((.7, .8, .6), .082 + g)]), 11), sh, V(1, .46, 0), Y)
po = [(0, -70), (32, -68), (44, -53), (60, -39), (69, -8), (64, 26), (52, 54), (30, 72), (0, 76)]
panel('Rubber', 'ArmR', pad(-.006), [(a * 1.10, b * 1.07) for a, b in po], .007, 0, bevel=.003, sym=True, step=.014)
panel('Bronze', 'ArmR', pad(-.003), [(a * 1.05, b * 1.035) for a, b in po], .010, 0, bevel=.003, sym=True, step=.013)
panel(C, 'ArmR', pad(.002), [(0, -61), (28, -59), (38, -45), (53, -32), (62, -6), (59, 25), (49, 53), (29, 71), (0, 75)], .012, 0, bevel=.0045, crown=.005, soft=.020, sym=True, step=.012, lines=[[(24, -58), (33, -20), (30, 30), (20, 72)]])

m.raw = True  # 三段の大きな肩当てと、外へ張り出した刃
for i, (y0, y1, R, a) in enumerate(((1.262, 1.342, .094, 50), (1.318, 1.404, .106, 57), (1.380, 1.470, .118, 63))):
    tier = loft([(y0, ax, 0, R + .022, R + .012, R + .012, 2.5), (y1, ax, 0, R, R, R, 2.5)]); mid = (y0 + y1) / 2
    panel(C, 'ArmR', tier, [(90 - a, y1), (90 - a - 3, mid), (90 - a + 8, y0 + .012), (90, y0 - .010), (90 + a - 8, y0 + .012), (90 + a + 3, mid), (90 + a, y1), (90, y1)], .010, 0, bevel=.0035, back=True, corner=.005, trim='Bronze', tw=.0035, ridge=crease(90, 60, .007), seam=[[(90, y0), (90, y1)]])
spike(C, 'ArmR', [(ax + .030, 1.545, .004), (ax + .110, 1.580, 0), (ax + .205, 1.655, -.020)], (.062, .050, 0), (.014, .013, 0), Z, edge='Bronze', n=12)
m.raw = False

el = V(ax, 1.182, 0)
m.sphere('Suit', 'ElbowR', el, .0480, ribs=11, depth=.030, nu=32, nv=12)
fore = loft([(.925, ax, 0, .030, .033, .033, 2.2), (.97, ax, 0, .034, .038, .037, 2.2), (1.05, ax, 0, .044, .048, .047, 2.2), (1.12, ax, 0, .049, .053, .052, 2.2), (1.18, ax, 0, .043, .045, .045, 2.1), (1.23, ax, 0, .045, .047, .047, 2.1)])
m.tube('Suit', 'ElbowR', fore, .93, 1.175, 10, 26, cap=.015)
panel(C, 'ElbowR', fore, [(26, 1.076), (30, 1.128), (52, 1.150), (74, 1.196), (100, 1.206), (122, 1.168), (150, 1.128), (164, 1.080), (152, 1.000), (156, .950), (90, .944), (26, .950), (30, 1.000), (38, 1.040)], .013, bevel=.004, crown=.003, soft=.014, trim='Bronze', tw=.0025, ridge=crease(92, 80, .008), lines=[[(40, 1.120), (62, 1.092), (62, .950)], [(62, 1.092), (74, 1.110), (74, 1.190)], [(128, 1.150), (128, .950)]])
panel(C, 'ElbowR', fore, [(-64, 1.066), (-68, 1.112), (-20, 1.128), (22, 1.124), (18, 1.074), (-20, 1.064)], .010, bevel=.0035, crown=.003, trim='Rubber', tw=.002)
panel('Shell', 'ElbowR', fore, [(-70, 1.000), (-70, 1.056), (-20, 1.054), (20, 1.060), (30, 1.036), (22, 1.000)], .006, bevel=.003, crown=.003)
panel(C, 'ElbowR', fore, [(-172, .950), (-172, .986), (-90, .990), (20, .990), (20, .950), (-90, .946)], .011, bevel=.0035, crown=.002, trim='Rubber', tw=.002)
panel('Shell', 'ElbowR', fore, [(-172, 1.002), (-172, 1.100), (-120, 1.116), (-80, 1.110), (-80, 1.002)], .006, bevel=.003, crown=.003)
for y in (.985, 1.045, 1.105): spike('Bronze', 'ElbowR', [(ax + .056, y, -.012), (ax + .092, y + .040, -.030), (ax + .118, y + .096, -.056)], (.020, .015, 0), (.005, .005, 0), (0, .5, 1), n=9)
ed = dome(ball(el, (.050, .056, .052)), el, V(.10, 0, -1), Y)
panel('Shell', 'ElbowR', ed, [(0, 58), (30, 48), (44, 8), (34, -38), (0, -50)], .008, 0, bevel=.003, crown=.003, sym=True, step=.012, lines=[[(-28, 40), (0, 28), (28, 40)]])

# ---------- 手 ----------
hand = loft([(.836, ax, .008, .013, .038, .042, 2.7), (.862, ax, .008, .0180, .043, .045, 2.7), (.895, ax, .004, .0200, .040, .041, 2.6), (.925, ax, 0, .022, .031, .031, 2.4), (.948, ax, 0, .024, .027, .027, 2.2)])
m.tube('Leather', 'HandR', hand, .838, .950, 8, 26, cap=.009)
panel(C, 'HandR', hand, [(46, .872), (90, .864), (134, .872), (130, .912), (114, .932), (66, .932), (50, .912)], .008, bevel=.003, crown=.003, soft=.01, trim='Rubber', tw=.002)


def bone_tube(mat, bone, p, q, r, side):
    """2点をむすぶ指の節"""
    p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); a = (q - p) / L; f = unit(np.cross(a, side)); s = np.cross(f, a)
    seg = loft([(-r * .55, 0, 0, r * .80, r * .82, r * .82, 2.1), (L * .25, 0, 0, r, r, r, 2.2), (L * .75, 0, 0, r * .95, r * .96, r * .96, 2.2), (L + r * .5, 0, 0, r * .74, r * .76, r * .76, 2.1)], axis=a, front=f, side=s, origin=p)
    m.tube(mat, bone, seg, -r * .55, L + r * .5, 5, 14, cap=r * .6, mirror=False)


# 空いている手（+X）: 軽く曲げた指
for j, z in enumerate((.054, .023, -.008, -.038)):
    p, r = V(ax, .842, z), (.0128, .0134, .0128, .0114)[j]
    m.sphere('Bronze', 'HandR', V(ax + .012, .847, z), .0066, nu=14, nv=7, mirror=False)
    for k, L in enumerate((.038, .029, .021)):
        a = np.radians((10, 30, 50)[k]); q = p + L * V(-np.sin(a), -np.cos(a), 0); bone_tube('Leather', f'FingerR{j}' + ('', 'b', 'c')[k], p, q, r * (1 - .09 * k), X); p = q
p = V(ax - .006, .902, .036)
for k, d in enumerate((V(-.18, -.62, .76), V(-.26, -.82, .50), V(-.30, -.93, .20))): q = p + unit(d) * (.036, .030, .022)[k]; bone_tube('Leather', 'ThumbR' + ('', 'b', 'c')[k], p, q, .0130 * (1 - .07 * k), X); p = q

# 刀をにぎる手（-X）。柄の軸 D のまわりに指を巻く
D, GC = rig.BLADE, rig.GRIP; EDGE = unit(-Y - D * (-Y @ D)); FLAT = np.cross(D, EDGE)
at = lambda z: GC + D * ((z - GC[2]) / D[2])
a0 = unit(-X - D * (-X @ D)); a1 = np.cross(D, a0); a1 = a1 if a1[1] < 0 else -a1
for j, z in enumerate((.054, .024, -.006, -.034)):
    r = (.0128, .0132, .0128, .0116)[j]; c = at(z); R = .0165 + r; pts = [c + R * (np.cos(np.radians(k)) * a0 + np.sin(np.radians(k)) * a1) for k in (-22, 50, 122, 190)]
    bone_tube('Leather', 'HandL', V(-ax, .872, z * .9 + .003), pts[0], r, X)
    for k in range(3): bone_tube('Leather', 'HandL', pts[k], pts[k + 1], r * (1 - .06 * k), D)
    m.sphere('Bronze', 'HandL', pts[0] + V(-.0095, .001, 0), .0068, nu=14, nv=7, mirror=False)
c = at(.074); pts = [V(-ax + .008, .905, .034), V(-ax + .030, .876, .056), c + .029 * unit(V(.55, .80, .1)), c + .029 * unit(V(.98, -.1, -.1)) + D * .004]
for k in range(3): bone_tube('Leather', 'HandL', pts[k], pts[k + 1], .0132 * (1 - .06 * k), D if k else X)

# ---------- 刀 ----------
H0 = GC - D * .175; HL = .285  # 柄頭の位置と柄の長さ
grip = loft([(0, 0, 0, .0120, .0155, .0155, 2.2), (.05, 0, 0, .0115, .0150, .0150, 2.2), (.14, 0, 0, .0110, .0145, .0145, 2.2), (HL, 0, 0, .0120, .0155, .0155, 2.2)], axis=D, front=EDGE, side=FLAT, origin=H0)
wrap = lambda u, v: .0016 * np.maximum(np.cos(np.radians(u) * 2 + v * 2 * np.pi / .034), np.cos(np.radians(u) * 2 - v * 2 * np.pi / .034))
m.tube('Wrap', 'HandL', grip, .012, HL - .006, 64, 30, cap=.003, h=wrap, mirror=False)
m.tube('Gunmetal', 'HandL', loft([(-.012, 0, 0, .0125, .0160, .0160, 2.3), (.024, 0, 0, .0140, .0180, .0180, 2.3)], axis=D, front=EDGE, side=FLAT, origin=H0), -.012, .024, 6, 28, cap=.005, mirror=False)
G0 = H0 + D * HL
m.tube('Bronze', 'HandL', loft([(-.012, 0, 0, .0140, .0180, .0180, 2.3), (.004, 0, 0, .0145, .0185, .0185, 2.3)], axis=D, front=EDGE, side=FLAT, origin=G0), -.012, .002, 4, 28, cap=.002, mirror=False)
guard = [(.040 * (1 - .10 * np.cos(4 * a) ** 2) * np.cos(a), .036 * (1 - .10 * np.cos(4 * a) ** 2) * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 32, endpoint=False)]
for sgn, off in ((1, .0032), (-1, .0032)): m.plate('Gunmetal', 'HandL', plane(G0 + D * .003, EDGE, FLAT, D * sgn), guard, .0040, 0, .002, corner=.003, step=.012, mirror=False)
m.tube('Gunmetal', 'HandL', loft([(.006, 0, 0, .0085, .0275, .0235, 3), (.050, 0, 0, .0074, .0268, .0228, 3), (.078, 0, 0, .0066, .0262, .0222, 3)], axis=D, front=EDGE, side=FLAT, origin=G0), .006, .078, 8, 24, cap=.003, mirror=False)
BL = .86; s = np.r_[np.linspace(.05, BL - .060, 44), np.linspace(BL - .056, BL, 14)]
cen = lambda s: G0 + s[:, None] * D + (.013 * (1 - (2 * s / BL - 1) ** 2) - .013 * (1 - (2 * .05 / BL - 1) ** 2))[:, None] * EDGE
tip = np.clip((s - (BL - .060)) / .060, 0, 1); lead = .0250 - .008 * tip ** 3  # 刃先の線
rows = [(-.0210, .0036), (-.0010, .0052), (.0095, .0036), (.0160, .0022), (.0250, .0)]  # 棟, しのぎ, 焼け際, 刃, 刃先: (刃の向き, 厚みの半分)
line = []
for w, th in rows:
    w_ = np.minimum(np.full_like(s, w), 9) + (lead - w) * tip ** 1.7; w_ = np.where(w == .0250, lead, w_)
    line.append((w_, th * (1 - tip ** 2.2)))
for sg in (1, -1):
    for (wa, ta), (wb, tb), mat in zip(line[:-1], line[1:], ('Blade', 'Blade', 'Heat', 'Glow')):
        P = np.stack([cen(s) + wa[:, None] * EDGE + sg * ta[:, None] * FLAT, cen(s) + wb[:, None] * EDGE + sg * tb[:, None] * FLAT], 1)
        n = np.cross(np.gradient(P[:, 0], axis=0), P[:, 1] - P[:, 0] + 1e-9 * EDGE); n[-1] = n[-2]; n = unit(n); n *= np.sign(n @ FLAT)[:, None] * sg
        m.grid(mat, 'HandL', P, np.repeat(n[:, None], 2, 1), np.dstack([np.repeat(s[:, None], 2, 1), np.stack([wa, wb], 1)]), mirror=False)
P = np.stack([cen(s) + line[0][0][:, None] * EDGE + k * line[0][1][:, None] * FLAT for k in (1, -1)], 1)
m.grid('Blade', 'HandL', P, np.broadcast_to(-EDGE, P.shape), np.dstack([np.repeat(s[:, None], 2, 1), np.tile([[0, .006]], (len(s), 1))]), mirror=False)


# ---------- さや（左腰） ----------
S0, S1 = V(.252, 1.085, .150), V(.300, .800, -.690); sd = unit(S1 - S0); SL = np.linalg.norm(S1 - S0); su = unit(Y - sd * sd[1]); sw = np.cross(sd, su); m.raw = True
case = loft([(0, 0, 0, .0135, .0235, .0235, 2.4), (SL * .5, 0, -.018, .0130, .0225, .0225, 2.4), (SL, 0, 0, .0105, .0185, .0185, 2.4)], axis=sd, front=su, side=sw, origin=S0)
m.tube('Shell', 'Hips', case, 0, SL, 26, 26, cap=.006, mirror=False)
for a, b, mat_ in ((-.004, .030, 'Bronze'), (.150, .172, C), (.245, .267, C), (SL - .085, SL + .004, 'Bronze')):
    ring = loft([(v, 0, -.018 * (1 - (2 * v / SL - 1) ** 2), .0165 - .003 * v / SL, .0270 - .005 * v / SL, .0270 - .005 * v / SL, 2.4) for v in (a, b)], axis=sd, front=su, side=sw, origin=S0); m.tube(mat_, 'Hips', ring, a, b, 4, 26, cap=.003, mirror=False)
m.raw = False


# ---------- 腰布 ----------
def sash(shift, width, length, cut, fold, bias):
    """腰の留め具から下がる布。骨 SashR0〜4 に沿わせる"""
    nu, nv = 13, 40; a = np.linspace(-.5, .5, nu)[None]; q = np.linspace(0, 1, nv)[:, None]
    v = q * (length - cut * (a + .5)) / rig.SASH_LEN  # すそを斜めに切る
    c, d = rig.sash_curve(np.clip(v, 0, None)); n = unit(np.cross(rig.SASH_WIDE, d)); n *= np.sign(n[..., :1])
    w = width * (.60 + .55 * np.clip(v * 1.6, 0, 1)); wave = fold * np.sin(a * 2 * np.pi * 1.25 + bias) * (.25 + .75 * np.clip(v * 2, 0, 1))
    P = c + (a * w)[..., None] * rig.SASH_WIDE + (wave + shift[0])[..., None] * n + (shift[1] * np.clip(v * 2.5, .3, 1))[..., None] * rig.SASH_WIDE
    N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))); N *= np.sign((N * n).sum(-1, keepdims=True))
    uv = np.dstack([a * width + 0 * v, v * rig.SASH_LEN])
    m.grid('Sash', 'SashR', P, N, uv)
    # 縁を少し折り返して、布の厚みを見せる
    for i in (0, -1):
        r = np.stack([P[:, i] - N[:, i] * .0022, P[:, i] + N[:, i] * .0022], 1); e = unit(P[:, i] - P[:, 1 if i == 0 else -2]); m.grid('Sash', 'SashR', r, np.repeat(e[:, None], 2, 1), np.repeat(uv[:, i][:, None], 2, 1))


sash((.004, .014), .128, .650, .150, .012, .4)
sash((-.012, -.036), .110, .570, -.110, .011, 2.1)

rig.export(m, OUT)
