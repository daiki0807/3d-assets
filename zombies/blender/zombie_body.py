"""ゾンビの体・顔・服の形と色。座標は glTF と同じ（Y が上、+Z が正面、単位 m）。

形は town/blender/body_kit.py の「距離の式」で作る。うでは少し開いた姿勢で形を作り、書き出すときに下ろす。
"""
import sys
from pathlib import Path
import bpy
if hasattr(bpy.utils, 'expose_bundled_modules'): bpy.utils.expose_bundled_modules()
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'town' / 'blender'))
from body_kit import *  # noqa

A = np.radians(28); SA, CA = np.sin(A), np.cos(A)
SY, SZ, UP, LOW = 1.462, -.012, .285, .25  # 肩の高さ・前後、上腕と前腕の長さ（GRAVIS や街の人と同じ）
rgb = lambda h: np.where((c := np.array([h >> 16, h >> 8 & 255, h & 255]) / 255) <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
abs3 = lambda p: [np.abs(p[0]), p[1], p[2]]


def n3(p, size, seed=0, waves=9):
    """立体のむら。だいたい -1〜1"""
    r = np.random.default_rng(seed); out = 0
    for _ in range(waves):
        k = r.normal(size=3); k *= 2 * np.pi / size / np.linalg.norm(k) * r.uniform(.6, 1.6); out = out + np.sin(p[0] * F(k[0]) + p[1] * F(k[1]) + p[2] * F(k[2]) + F(r.uniform(0, 6.28)))
    return out * F(1 / np.sqrt(waves * .9))


def hole(d, p, c, r, seed=0):
    """布のやぶれ。ふちがぎざぎざの穴をあける"""
    return cut(d, egg(p, c, r) + n3(p, .05, seed) * .010 + n3(p, .017, seed + 1) * .005, .0015)


# ---------- 体 ----------
def arm(p, sx):
    """左右をたたんで、肩からの (外, 腕に沿った距離, 前後) にする"""
    q0, q1 = np.abs(p[0]) - sx, p[1] - SY; return [q0 * CA + q1 * SA, q0 * SA - q1 * CA, p[2] - SZ]


def torso(p, w, g=0.):
    x, y, z = abs3(p); b = w.get('bulk', 1.)
    d = both(stack(y, x, z, w['torso'], 2.35, g), np.abs(y - 1.20) - .320 - g, .03)
    d = join(d, rod([x, y, z], (.03, 1.502, -.028), (w['sx'] - .018, 1.440, -.016), .031 * b + g, .040 * b + g), .05)
    if 'yoke' in w: d = join(d, rod([x, y, z], (.035, 1.535, -.045), (w['sx'] - .010, 1.440, -.018), .060 + g, w['yoke'] + g), .05)  # 首から肩への盛り上がり
    if 'belly' in w: d = join(d, egg(p, w['belly'][0], [v + g for v in w['belly'][1]]), .07)
    if 'hump' in w: d = join(d, egg([x, y, z], w['hump'][0], [v + g for v in w['hump'][1]]), .06)
    return d


def tube(p, w, r, start, end, g=0.):
    """うで・そで。r: [(肩からの距離, 太さ), ...]"""
    a = arm(p, w['sx']); rr = spline([k for k, _ in r], [v + g for _, v in r])(np.broadcast_to(a[1], np.broadcast_shapes(*(np.shape(q) for q in a)))); k = np.sqrt(a[0] ** 2 + (a[2] - .006 * step(.2, .5, a[1])) ** 2)
    return both(k - rr, np.maximum(start - a[1] - np.sqrt(np.maximum(rr ** 2 - k * k, 0)) * .8, a[1] - end), .006)


def legs(p, w, lo, hi, g=0.):
    x, y, z = abs3(p); return both(stack(y, x, z, [(h, a + g, (a + g) * 1.1, c, w['lx'] + o) for h, a, c, o in w['leg']], 2.), np.maximum(lo - y, y - hi), .006)


def hand(p, w):
    """指をかぎづめのように曲げた手"""
    a = arm(p, w['sx']); s = w.get('hand', 1.); a = [a[0] / s, (a[1] - UP - LOW) / s, a[2] / s]
    d = join(rod(a, (0, -.07, .004), (0, .012, .004), .0235, .0215), both(egg(a, (.002, .046, .004), (.0165, .058, .043)), a[1] - .080, .008), .02)
    for i, (z, l) in enumerate(((.036, .078), (.0125, .090), (-.0115, .084), (-.0345, .066))):
        k = (.9, 1.25, .8, 1.15)[i]; e = chain(a, [(.001, .074, z * .92, .0080), (.007, .076 + l * .42, z * 1.25, .0074), (-.010 * k, .076 + l * .78, z * 1.42, .0064), (-.030 * k, .076 + l * .98, z * 1.48, .0036)], .0035); d = join(d, e, .0035)
        d = join(d, egg(a, (.0055, .078, z * .94), (.008, .010, .008)), .006)
    if w.get('grip'):  # 右手は刀の柄をにぎる
        g = join(rod(a, (0, -.07, .004), (0, .012, .004), .0235, .0215), both(egg(a, (.002, .046, .004), (.0165, .058, .043)), a[1] - .080, .008), .02)
        for z, l in ((.036, 1.), (.0125, 1.06), (-.0115, 1.03), (-.0345, .92)): g = join(g, chain(a, [(.002, .066, z * .95, .0095), (.002, .066 + .034 * l, z * 1.02, .0092), (-.024, .066 + .046 * l, z * 1.02, .0088), (-.050, .066 + .030 * l, z, .0080), (-.046, .070, z, .0066)], .005), .005)
        g = join(g, chain(a, [(-.004, .018, .030, .0130), (-.030, .044, .046, .0110), (-.052, .070, .030, .0092), (-.050, .092, .012, .0066)], .006), .012); left = join(d, chain(a, [(-.004, .018, .030, .0125), (-.014, .050, .062, .0100), (-.026, .080, .070, .0075), (-.038, .096, .068, .0036)], .005), .013); return np.where(p[0] > 0, g, left) * s
    return join(d, chain(a, [(-.004, .018, .030, .0125), (-.014, .050, .062, .0100), (-.026, .080, .070, .0075), (-.038, .096, .068, .0036)], .005), .013) * s


def foot(p, w):
    """はだしの足"""
    x, y, z = np.abs(p[0]) - w['lx'] - .006 * step(0, .2, p[2]), p[1], p[2]
    d = chain([x, y, z], [(0, .032, -.034, .030), (0, .040, .020, .032), (.002, .026, .095, .026)], .03); d = join(d, rod([x, y, z], (0, .05, -.014), (0, .15, -.012), .032, .034), .035); d = join(d, egg([x, y, z], (.002, .022, .090), (.042, .020, .040)), .02)
    for i, t in enumerate((-.027, -.008, .008, .022, .034)): r = (.0125, .0092, .0086, .008, .0075)[i]; d = join(d, rod([x, y, z], (t * .9, .016, .118 - i * .006), (t, .012, .152 - i * .009), r), .004)
    return both(d, -y, .003)


def shoe(p, w, sole=.022, toe=.034, tall=.10, wide=1.):
    x, y, z = np.abs(p[0]) - w['lx'] - .006 * step(0, .2, p[2]), p[1], p[2]
    d = chain([x / wide, y, z], [(0, .044, -.032, .036), (0, .046, .030, .037), (0, .038, .110, .041), (-.004, toe - .002, .160, toe)], .03); d = join(d, rod([x, y, z], (0, .06, -.022), (0, tall, -.012), .040 * wide, .043 * wide), .04)
    d = both(both(d, y - tall, .006), sole * .5 - y, .004) - ripple(p, .0016, .06, 3)
    line = np.minimum(rod([x / wide, 0 * y, z], (0, 0, -.036), (-.002, 0, .152), .0385, .0450), rod([x / wide, 0 * y, z], (0, 0, .08), (0, 0, .13), .0450, .0465)); return d, both(line, np.maximum(y - sole, -y), .003)


# ---------- 頭 ----------
EYE = (.0315, 1.6885, .0655); HC = (0, 1.665, -.005)  # 目の位置、顔の画像を巻きつける中心


def hp(p, w): s = w['head']; return [p[0] / s, (p[1] - 1.56) / s + 1.56, p[2] / s]


def head(p, w):
    """やせこけて、口をあけた頭"""
    s = w['head']; r = hp(p, w); q = abs3(r); x, y, z = q; j = w.get('jaw', 1.)
    d = join(egg(q, (0, 1.704, -.012), (.0745, .093, .097)), egg(q, (0, 1.655, .018), (.052, .070, .064)), .035)
    d = join(d, egg(q, (0, 1.566, .050), (.025 * j, .017, .021)), .030); d = join(d, rod(q, (.0500 * j, 1.632, .002), (.021 * j, 1.571, .044), .0115 * j), .018)  # 下がったあご
    d = join(d, egg(q, (.041, 1.655, .046), (.021, .014, .020)), .018); d = cut(d, egg(q, (.0625, 1.622, .050), (.022, .028, .032)), .020)  # ほお骨とこけたほお
    d = join(d, rod(q, (.004, 1.7045, .078), (.040, 1.709, .064), .0125), .016)
    d = cut(d, egg(q, (EYE[0], 1.690, .096), (.0235, .0175, .0235)), .012)
    lid = cut(egg(q, EYE, (.0168, .0150, .0158)), egg(q, (EYE[0], 1.6878, .0830), (.0138, .0066, .020)), .002); d = join(d, lid, .006); d = cut(d, egg(q, EYE, (.0128,) * 3), .001)
    d = join(d, chain(q, [(0, 1.700, .078, .0060), (0, 1.674, .0895, .0066), (0, 1.659, .0955, .0078)], .006), .011); d = join(d, egg(q, (.0088, 1.6540, .0850), (.0062, .0062, .0088)), .006); d = cut(d, egg(q, (.0060, 1.6465, .0930), (.0038, .0045, .0070)), .002)
    d = join(d, egg(q, (0, 1.6365, .0765), (.023, .0052, .0085)), .008); d = join(d, egg(q, (0, 1.5935, .0640), (.021, .0055, .0095)), .008)
    d = cut(d, egg(q, (0, 1.6145, .0760), (.0225, .0185, .044)), .005)  # あいた口
    d = join(d, cut(egg(q, (.0765, 1.672, -.010), (.0085, .0315, .0190)), egg(q, (.0860, 1.675, -.004), (.0065, .019, .010)), .005), .006)
    for k in w.get('gash', ()): d = cut(d, egg(r, *k) + n3(r, .018, 5) * .0015, .004)
    d = d - n3(r, .030, 11) * .0005 - .0009 * np.sin(y * 620 + 30 * x * x * 40) * np.exp(-((y - 1.735) / .018) ** 2) * (z > .03)
    n = w['neck']; d = join(d * s, rod(abs3(p), (0, 1.44, -.024), (0, 1.60, -.014), n + .005, n - .003), .018)
    return join(d, rod(abs3(p), (w['neck'] * .86, 1.600, -.020), (.013, 1.475, .030), .0085), .010)  # 首すじ


def teeth(p, w):
    """歯。すき間と、欠けた所がある"""
    s = w['head']; r = hp(p, w); x, y, z = r; a = np.hypot(x / .0205, (z - .050) / .0215); arc = np.abs(a - 1) * .0208 - .0030; gap = .0011 * np.abs(np.sin(x * 480)) ** .5
    up = both(arc, np.abs(y - 1.6275 - .0016 * np.sin(x * 330)) - .0055, .002); lo = both(arc, np.abs(y - 1.6005 - .0014 * np.sin(x * 410 + 1)) - .0048, .002)
    lost = np.maximum(np.minimum(np.abs(x - .0078) - .0030, np.abs(x + .0125) - .0028), y - 1.6262); return np.maximum(cut(np.minimum(up, lo), lost, .0005) + .0012 - gap, .052 - z) * s


def eyes(p, w): q = abs3(hp(p, w)); return egg(q, EYE, (.0127,) * 3) * w['head']


def skull_uv(P, w):
    """頭に画像を巻きつける座標（経度・緯度）"""
    q = np.stack(hp(P.T, w), 1) - HC; return np.c_[np.arctan2(q[:, 0], q[:, 2]) / (2 * np.pi) + .5, .5 - np.arcsin(q[:, 1] / np.linalg.norm(q, axis=1)) / np.pi]


def paint_head(q, w):
    """頭の点 q（頭の大きさ1のときの座標）の色"""
    x, y, z = q.T.astype(F); ax = np.abs(x); p = [x, y, z]; tone = np.array(w['skin'], float); c = np.ones((len(x), 3)) * tone
    def lay(m, col): c[:] = c * (1 - clamp(m)[:, None]) + np.array(col, float) * clamp(m)[:, None]
    near = lambda a, r: np.exp(-sum(((p[i] if i else (ax if a[0] >= 0 else x)) - a[i]) ** 2 / r[i] ** 2 for i in range(3)))
    lay(step(-.2, 1.3, n3(p, .055, 1)) * .55, tone * [1.18, 1.10, .92]); lay(step(0, 1.5, n3(p, .035, 2)) * .55, tone * [.62, .66, .74]); lay(step(.5, 1.5, n3(p, .022, 3)) * .40, tone * [.95, .58, .52])
    for size, seed, k in ((.060, 21, .55), (.034, 22, .38)):  # すけて見える血管
        v = n3([x + .006 * n3(p, .02, seed + 5), y, z], size, seed); lay(np.exp(-(v / .045) ** 2) * k * step(-.2, .8, n3(p, .09, seed + 9) + .9 * (ax > .03)), tone * [.34, .40, .56])
    lay(np.exp(-((np.hypot(ax - EYE[0], (y - 1.688) * 1.05) / .0235) ** 4)) * (z > .02) * .80, tone * [.30, .24, .28]); lay(np.exp(-((np.hypot((ax - EYE[0]) * .8, (y - 1.6878) * 1.5) - .0105) / .0024) ** 2) * (z > .03) * .75, [.16, .022, .018])
    lay(near((0, 1.655, .098), (.012, .012, .012)) * .45, tone * [.72, .42, .40]); lay(near((.064, 1.625, .05), (.016, .026, .03)) * .5, tone * [.50, .48, .54])
    m = np.hypot(x / .0265, (y - 1.6145) / .0250); rag = n3(p, .010, 31) * .10
    lay((1 - step(1.05, 1.5, m + rag)) * (z > .03) * .7, tone * [.42, .22, .22]); lay((1 - step(.80, .95, m)) * (z > .02), [.030, .004, .004]); lay(np.exp(-((x / .012) ** 2 + ((y - 1.602) / .008) ** 2)) * (z > .02) * (m < .8) * .6, [.11, .025, .025])
    drip = step(.15, .9, np.sin(x * 420 + 2 * np.sin(x * 130)) + .5 * n3(p, .02, 33) - 30 * np.maximum(1.585 - y, 0) - 26 * np.maximum(ax - .012, 0)); lay(drip * (y < 1.606) * (z > .02) * w.get('blood', .8), [.085, .009, .007])
    for a, r in w.get('gash', ()):
        k = np.sqrt(sum(((p[i] - a[i]) / r[i]) ** 2 for i in range(3))) + n3(p, .012, 41) * .12; lay(1 - step(1.05, 1.7, k), tone * [.55, .20, .20]); lay(1 - step(.75, 1.1, k), [.13, .012, .010]); lay((1 - step(.3, .7, k)) * step(-.2, .8, n3(p, .006, 42)), [.30, .05, .035])
    if 'stitch' in w:  # 縫いあと
        t = (x - w['stitch'][0]) / w['stitch'][1]; l = w['stitch'][2] + .010 * np.sin(t * 3); on = (np.abs(t) < 1) * (z > 0); lay(np.exp(-((y - l) / .0016) ** 2) * on, [.10, .018, .016]); lay((np.abs(np.sin(t * 15)) > .93) * (np.abs(y - l) < .0075) * on, [.012, .010, .010])
    if w.get('scalp'): lay(step(1.735, 1.755, y + .05 * np.maximum(-z, 0) + .012 * n3(p, .03, 51) + .3 * np.maximum(ax - .05, 0)) * .65, np.array(w['hair']) * .9 + tone * .06)
    return np.clip(c * (1 + .07 * n3(p, .006, 52))[:, None], 0, 1)


def in_mouth(q):
    """口の中かどうか（頭の画像は外側の色しか持たないので、中は頂点の色で暗くする）"""
    x, y, z = q.T; return (np.sqrt((x / .0225) ** 2 + ((y - 1.6145) / .0185) ** 2 + ((z - .076) / .044) ** 2) < 1.12) & (z < .074)


# ---------- 髪 ----------
def strands(r, amp, n, seed):
    x, y, z = r; a = np.arctan2(x, z + .02); t = a * n + 2.4 * np.sin(a * 3 + seed) + 16 * (y - 1.7) * np.sin(a * 2 + seed * 2)
    return amp * (np.abs(np.sin(t)) ** .7 - .5) * step(.012, .05, np.hypot(x, z + .02)) + amp * .5 * np.sin(a * n * 2.7 + seed + y * 40)


def short_hair(p, w, lift=.007, amp=.0060, seed=1., front=1.757):
    """ぼさぼさの短い髪。ところどころ抜けている"""
    r = hp(p, w); x, y, z = r; ax = np.abs(x); d = egg(r, (0, 1.708, -.014), (.0785 + lift * .5, .096 + lift, .100 + lift * .6)) - strands(r, amp, 12, seed) - n3(r, .035, 61 + int(seed)) * .0035
    line = front - .028 * step(.03, .07, ax) - .055 * step(.058, .074, ax) + .008 * np.sin(x * 190 + seed) + .006 * np.sin(x * 77); d = cut(d, np.maximum(y - line, .018 - z - .10 * (line - y)), .005); d = both(d, 1.632 - y + .006 * np.sin(x * 230), .006)
    return cut(d, egg(r, (.060, 1.765, -.030), (.030, .030, .034)) + n3(r, .02, 63) * .004, .003) * w['head']


def long_hair(p, w, end=1.30, seed=2.):
    """顔に半分かかる、もつれた長い髪"""
    r = hp(p, w); x, y, z = r; ax = np.abs(x); d = egg(r, (0, 1.708, -.014), (.087, .106, .108)); rag = .030 * np.sin(x * 95 + seed) + .018 * np.sin(x * 240)
    back = stack(y, x, z, [(end - .05, .074, .024, -.096), (end + .07, .096, .032, -.090), (1.50, .102, .042, -.070), (1.60, .094, .060, -.042), (1.70, .088, .092, -.020), (1.74, .084, .096, -.016)], 2.3); d = join(d, both(back, np.maximum(y - 1.74, end - y + rag), .01), .02)
    for k, (a, b, c, e) in enumerate(((-.060, -.080, 1.36, .012), (.066, .084, 1.33, .012), (-.044, -.052, 1.50, .009), (-.026, -.036, 1.585, .007))):  # 顔の横と前にたれる束
        d = join(d, chain(r, [(a * .5, 1.800, .030, e * .8), (a, 1.740, .074, e), (a * 1.18, 1.665, .086 - .018 * (k < 2), e), ((a + b) / 2, 1.60, .070, e * .9), (b, c, .072, .003)], .01), .008)
    d = d - strands(r, .0045, 17, seed) - .0016 * np.sin(x * 330 + 5 * np.sin(y * 22))
    face = np.maximum(np.maximum(y - 1.752 + .9 * np.maximum(ax - .012, 0) - .004 * np.sin(x * 260), ax - .060), .050 - z); keep = np.minimum(np.abs(x + .047) - .0125, np.abs(x + .030) - .006 - .010 * (y > 1.68)); return cut(d, np.maximum(face, -keep), .004) * w['head']


# ---------- 重み ----------
JN = ['Hips', 'Spine', 'Chest', 'Helmet', 'Jaw', 'ArmL', 'ElbowL', 'HandL', 'ArmR', 'ElbowR', 'HandR', 'ThighL', 'ShinL', 'BootL', 'ThighR', 'ShinR', 'BootR']; J = {n: i for i, n in enumerate(JN)}


def weights(P, mode, w):
    W = np.zeros((len(P), len(JN))); x, y, z = P.T; side = ['L', 'R']
    if mode in J: W[:, J[mode]] = 1; return W
    if mode == 'shoe':
        k = step(.085, .15, y)
        for s, c in zip(side, (x < 0, x >= 0)): W[c, J['Boot' + s]] = 1 - k[c]; W[c, J['Shin' + s]] = k[c]
        return W
    if mode in ('head', 'hair'):
        k = step(1.50, 1.59, y) if mode == 'head' else .35 + .65 * step(1.36, 1.58, y); _, v, f = hp(P.T, w); j = (1 - step(1.606, 1.622, v + .25 * np.maximum(.05 - f, 0))) * step(-.005, .035, f) * step(1.545, 1.565, v) if mode == 'head' else 0 * x
        W[:, J['Helmet']] = k * (1 - j); W[:, J['Jaw']] = k * j; W[:, J['Chest']] = 1 - k; return W
    if mode == 'teeth': v = hp(P.T, w)[1]; W[:, J['Jaw']] = v < 1.614; W[:, J['Helmet']] = v >= 1.614; return W
    o, a, _ = arm([x, y, z], w['sx']); c = -(.045 + .12 * a); k = step(-.045, .06, a) * step(c - .022, c + .022, o) if mode != 'legs' else 0 * x
    if mode == 'arm': k = np.maximum(k, step(.03, .08, a))
    if mode == 'hand': k = 0 * x + 1
    e, h = step(UP - .05, UP + .05, a), step(UP + LOW - .035, UP + LOW + .03, a)
    for s, m in zip(side, (x < 0, x >= 0)): W[m, J['Arm' + s]] = (k * (1 - e))[m]; W[m, J['Elbow' + s]] = (k * e * (1 - h))[m]; W[m, J['Hand' + s]] = (k * e * h)[m]
    skirt = mode == 'skirt'; L = (1 - k) * (1 - step(.82, 1.02, y)) * (.97 if skirt else 1); b = .095 if skirt else .022; R = step(-b, b, x); kn = (1 - step(.475, .605, y)) * (.35 if skirt else 1); bt = 0 if skirt else 1 - step(.06, .13, y)
    for s, q in (('L', 1 - R), ('R', R)): W[:, J['Thigh' + s]] = L * q * (1 - kn); W[:, J['Shin' + s]] = L * q * kn * (1 - bt); W[:, J['Boot' + s]] = L * q * kn * bt
    T = 1 - k - L; up, mid = step(1.19, 1.32, y), step(1.02, 1.14, y); W[:, J['Chest']] += T * up; W[:, J['Spine']] += T * mid * (1 - up); W[:, J['Hips']] += T * (1 - mid)
    return W
