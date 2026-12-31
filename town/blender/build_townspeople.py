"""街を歩く4人を作り、town/models/townspeople.glb に書き出す。

  blender -b --factory-startup --python town/blender/build_townspeople.py

体・服・髪・かばんは body_kit.py の式、顔と布の画像もここで計算して作る（外部の素材は使わない）。
骨の名前と長さは GRAVIS と同じなので、town/js/gait.js の動きがそのまま使える。
"""
import json
import struct
import sys
import zlib
from ctypes import cdll, c_bool, c_char_p, c_size_t, c_uint8, c_uint32, c_uint64, c_void_p
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from body_kit import *  # noqa

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = Path(args[0]) if args else Path(__file__).parents[1] / 'models' / 'townspeople.glb'
ONLY = args[1].split(',') if len(args) > 1 else None

A = np.radians(28); SA, CA = np.sin(A), np.cos(A)  # うでは少し開いた姿勢で形を作り、書き出すときに下ろす
SY, SZ, UP, LOW = 1.462, -.012, .285, .25
rgb = lambda h: np.where((c := np.array([h >> 16, h >> 8 & 255, h & 255]) / 255) <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


# ---------- 画像 ----------
def png(a):
    a = np.clip(np.round(a), 0, 255).astype(np.uint8); h, w, c = a.shape
    k = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    f = np.zeros((h, 1 + w * c), np.uint8); f[:, 0] = 2; b = a.reshape(h, -1).astype(int); f[:, 1:] = np.diff(b, axis=0, prepend=0) & 255
    return b'\x89PNG\r\n\x1a\n' + k(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {1: 0, 3: 2}[c], 0, 0, 0)) + k(b'IDAT', zlib.compress(f.tobytes(), 9)) + k(b'IEND', b'')


def noise(n, power, seed, sx=1., sy=1.):
    r = np.random.default_rng(seed); f = np.hypot(np.fft.fftfreq(n)[:, None] * sy, np.fft.fftfreq(n)[None] * sx); f[0, 0] = 1
    a = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) / (f * n) ** power).real; return (a - a.mean()) / a.std()


def bumps(h, k):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = np.dstack([-gx, gy, np.ones_like(h)]); return png((n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5) * 255)


def fabrics():
    n = 256; y, x = np.mgrid[0:n, 0:n] / n; t = 2 * np.pi; out = {}
    s = .5 + .5 * np.sin(t * (32 * x + 32 * y)); out['twill_n'] = bumps(s * .6 + noise(n, 1.2, 1) * .22, 1.3)
    out['jersey_n'] = bumps(noise(n, 1., 2) * .32 + .25 * np.sin(t * 40 * x) * np.sin(t * 40 * y), 1.2)
    c = x * 14 % 1; v = (y * 18 + np.abs(c - .5) * 1.5) % 1; k = np.sqrt(np.clip(1 - (np.abs(c - .5) * 2 - .5) ** 2 * 4, 0, 1)) * (.55 + .45 * np.sin(np.pi * v)); out['knit_n'] = bumps(k, 2.6); out['knit_c'] = png((.62 + .38 * k + noise(n, .8, 3) * .03)[..., None] * 255)
    d = np.sin(t * (40 * x + 40 * y)); w = noise(n, .7, 4, .12, 1); out['denim_n'] = bumps(d * .35 + w * .2, 1.4); out['denim_c'] = png(np.clip(.82 + .07 * d + .05 * w, 0, 1)[..., None] * 255)
    out['leather_n'] = bumps(np.abs(noise(n, 1.4, 5)) * .7, 2.0)
    h = noise(n, 1.1, 6, .22, 9) * .8 + np.sin(t * 24 * x + noise(n, 2, 7) * .8) * .5; out['hair_n'] = bumps(h, 1.8); out['hair_c'] = png(np.clip(.74 + .13 * h, .3, 1)[..., None] * 255)
    return out


FX, FY0, FY1 = .1, 1.54, 1.80  # 顔の画像が受け持つ範囲


def face(p):
    n = 1024; X, Y = np.meshgrid((np.arange(n) + .5) / n * 2 * FX - FX, FY1 - (np.arange(n) + .5) / n * (FY1 - FY0)); tone = np.array(p['skin'], float); im = np.ones((n, n, 3)) * tone
    px = .0004
    def lay(mask, col): im[:] = im * (1 - mask[..., None]) + np.array(col, float) * mask[..., None]
    soft = lambda d, w=px: clamp(.5 - d / w); blob = lambda cx, cy, rx, ry: np.exp(-((X - cx) / rx) ** 2 - ((Y - cy) / ry) ** 2)
    fem = p['female']; im *= (1 + .025 * np.kron(noise(256, 1.3, 9), np.ones((4, 4))))[..., None]; x = np.abs(X)
    lay(blob(0, 1.652, .015, .012) * .16, tone * [1, .74, .68]); lay(np.exp(-((x - .043) / .02) ** 2 - ((Y - 1.653) / .017) ** 2) * (.30 if fem else .14), tone * [1, .66, .60])
    lay(np.exp(-((x - .0315) / .019) ** 2 - ((Y - 1.690) / .010) ** 2) * .22, tone * [.78, .62, .56])
    if not fem: lay(np.exp(-(np.maximum(np.abs(np.hypot(X / .040, (Y - 1.608) / .036) - .72) - .25, 0) / .18) ** 2) * (Y < 1.645) * p.get('beard', .12), tone * [.62, .62, .66])
    hw, hi, lo = (.0150, .0066, .0046) if fem else (.0146, .0050, .0040); u = (x - .0315) / hw; cy = 1.6885 + u * .0011; e = clamp(1 - u * u)
    top, bot = cy + hi * e ** .75, cy - lo * e ** .9; inside = clamp(np.minimum(top - Y, Y - bot) / px + .5) * (np.abs(u) < 1)
    lay(inside, [.70, .66, .62]); lay(inside * clamp((Y - top) / .0035 + 1) * .55, [.22, .15, .13])
    r = np.hypot(x - .0312, Y - 1.6888); lay(inside * soft(r - .0061), np.array(p.get('iris', [.055, .026, .013]))); lay(inside * soft(np.abs(r - .0058) - .0005, .0006) * .7, [.012, .007, .005]); lay(inside * soft(r - .0028, .0006), [.004, .003, .003])
    lay(inside * soft(np.hypot(X - .0315 * np.sign(X) + .0018, Y - 1.6912) - .0013), [.95, .95, .95])
    lash = soft(np.abs(Y - top - .0004) - (.0011 if fem else .0007) * (1 + .5 * u), .0006) * (np.abs(u) < 1.08) * clamp((1.08 - np.abs(u)) * 9); lay(lash * (.95 if fem else .8), [.018, .011, .009]); lay(soft(np.abs(Y - bot + .0002) - .0002, .0007) * (np.abs(u) < .95) * .35, [.10, .05, .04])
    lay(soft(np.abs(Y - top - .0034 - .001 * u) - .0003, .0009) * clamp((1.1 - np.abs(u)) * 4) * .5, tone * [.55, .38, .32])
    b = (x - .033) / .0195; arch = 1.7055 + (.0030 if fem else .0016) * (1 - b * b) + .0012 * b; th = (.0019 if fem else .0032) * clamp(1.15 - .5 * np.maximum(b, 0) - .15 * np.maximum(-b, 0)); hairs = .72 + .28 * np.sin((x * 1.0 + Y * .55) * 5200 + 3 * np.sin(Y * 1500))
    lay(soft(np.abs(Y - arch) - th, .0014) * clamp((1.04 - np.abs(b)) * 7) * hairs * .85, np.array(p['hair'], float) * .8 + .004)
    m = x / (.0225 if fem else .0245); mid = 1.6215 - .0008 * np.cos(m * 3) + .0012 * m * m; ut = mid + clamp(1 - m) ** .7 * (.0052 - .0016 * np.exp(-(X / .0035) ** 2)) * (1.05 if fem else .8); ub = mid - clamp(1 - m * m) ** .7 * (.0072 if fem else .0058)
    lip = np.array(p['lip'], float); lay(soft(np.maximum(mid - Y, Y - ut), .0011) * (m < 1) * .82, lip * .85); lay(soft(np.maximum(ub - Y, Y - mid), .0013) * (m < 1) * .78, lip); lay(blob(0, 1.6180, .009, .0014) * .25, [.75, .5, .45]); lay(soft(np.abs(Y - mid) - .00035, .0009) * clamp((1.04 - m) * 8) * .6, lip * .3)
    lay(np.exp(-((x - .0072) / .0028) ** 2 - ((Y - 1.6475) / .0014) ** 2) * .75, tone * [.22, .12, .10]); lay(blob(0, 1.6085, .014, .0022) * .16, tone * .55)
    im = im.reshape(512, 2, 512, 2, 3).mean((1, 3)); im = np.where(im <= .0031308, im * 12.92, 1.055 * np.maximum(im, 1e-6) ** (1 / 2.4) - .055)
    im[:6, :6] = np.where(tone <= .0031308, tone * 12.92, 1.055 * tone ** (1 / 2.4) - .055); return png(im * 255)


# ---------- 体 ----------
def arm(p, sx):
    """左右をたたんで、肩からの (外, 腕に沿った距離, 前後) にする"""
    q0, q1 = np.abs(p[0]) - sx, p[1] - SY; return [q0 * CA + q1 * SA, q0 * SA - q1 * CA, p[2] - SZ]


def torso(p, w, g=0.):
    """胴。g だけ外へふくらませる"""
    x, y, z = np.abs(p[0]), p[1], p[2]
    d = both(stack(y, x, z, w['torso'], 2.35, g), np.abs(y - 1.20) - .320 - g, .03)
    d = join(d, rod([x, y, z], (.03, 1.502, -.028), (w['sx'] - .018, 1.440, -.016), .031 + g, .040 + g), .05)
    if w.get('bust'): d = join(d, egg([x, y, z], (.066, 1.352, .070), (.064 + g, .058 + g, .050 + g)), .04)
    return d


def sleeve(p, w, r, end, g=0.):
    """そで。r: [(肩からの距離, 太さ), ...]"""
    a = arm(p, w['sx']); rr = spline([k for k, _ in r], [v + g for _, v in r])(np.broadcast_to(a[1], np.broadcast_shapes(*(np.shape(q) for q in a)))); k = np.sqrt(a[0] ** 2 + (a[2] - .006 * step(.2, .5, a[1])) ** 2)
    return both(k - rr, np.maximum(-.01 - a[1] - np.sqrt(np.maximum(rr ** 2 - k * k, 0)) * .8, a[1] - end), .006)


def hand(p, w):
    a = arm(p, w['sx']); s = w.get('hand', 1.); a = [a[0] / s, (a[1] - UP - LOW) / s, a[2] / s]; T = lambda *c: tuple(c)
    d = join(rod(a, (0, -.08, .004), (0, .012, .004), .027, .024), both(egg(a, (.002, .046, .004), (.0175, .058, .043)), a[1] - .080, .008), .02)
    for i, (z, l) in enumerate(((.032, .072), (.0115, .082), (-.0095, .076), (-.0295, .060))):
        r = .0084 - .0005 * i; e = chain(a, [T(-.001, .076, z, r), T(-.004, .076 + l * .48, z * 1.16, r), T(-.018, .076 + l * .92, z * 1.2, r * .84)], .004); d = join(d, e, .0035)
    d = join(d, chain(a, [T(-.004, .018, .030, .013), T(-.012, .052, .056, .0112), T(-.020, .082, .060, .0092)], .006), .014)
    return d * s


def head(p, w):
    s = w['head']; x, y, z = np.abs(p[0]) / s, (p[1] - 1.56) / s + 1.56, p[2] / s; q = [x, y, z]; f = w['female']
    d = join(egg(q, (0, 1.704, -.012), (.0755, .093, .097)), egg(q, (0, 1.648, .020), (.053 if f else .057, .074, .067)), .035)
    d = join(d, egg(q, (0, 1.590, .058), (.022 if f else .029, .018, .022)), .035); d = join(d, rod(q, (.052, 1.632, .005), (.022, 1.594, .050), .013 if f else .018), .03)
    d = join(d, egg(q, (.036, 1.647, .047), (.024, .030, .021)), .03); d = join(d, rod(q, (0, 1.706, .074), (.034, 1.707, .064), .011 if f else .014), .02)
    d = cut(d, egg(q, (.0315, 1.689, .098), (.021, .013, .020)), .016); d = join(d, egg(q, (.0312, 1.6885, .0705), (.0165, .0115, .0125)), .007)
    d = join(d, chain(q, [(0, 1.700, .078, .0062), (0, 1.672, .0905, .0072), (0, 1.657, .0985, .0092)], .006), .012); d = join(d, egg(q, (.0090, 1.6535, .0875), (.0066, .0064, .0090)), .007)
    d = cut(d, egg(q, (.0065, 1.6455, .0935), (.0035, .003, .005)), .003)
    d = join(d, egg(q, (0, 1.6240, .0790), (.019, .0052, .0080)), .008); d = join(d, egg(q, (0, 1.6168, .0772), (.0165, .0058, .0086)), .007); d = cut(d, egg(q, (0, 1.6213, .0905), (.019, .0008, .0045)), .003); d = cut(d, egg(q, (0, 1.6065, .090), (.016, .004, .008)), .010)
    ear = cut(egg(q, (.0775, 1.672, -.010), (.0085, .0315, .0190)), egg(q, (.0870, 1.675, -.004), (.0065, .019, .010)), .005); d = join(d, ear, .006)
    n = w['neck']; d = join(d * s, rod([np.abs(p[0]), p[1], p[2]], (0, 1.44, -.022), (0, 1.60, -.008), n + .006, n), .03)
    if not f: d = join(d, egg(p, (0, 1.548, .040), (.009, .011, .009)), .014)
    return d


def leg(p, r, lo, hi, front=1.12):
    """脚。r: [(高さ, 太さ, 前後のずれ), ...]"""
    x, y, z = np.abs(p[0]), p[1], p[2]
    return both(stack(y, x, z, [(h, a, a * front, c, .092 if len(k) == 0 else k[0]) for h, a, c, *k in r], 2.), np.maximum(lo - y, y - hi), .006)


def shoe(p, w, sole=.022, toe=.036, heel=0., tall=.10, wide=1.):
    x, y, z = np.abs(p[0]) - .092 - .006 * step(0, .2, p[2]), p[1], p[2]; lift = heel * (1 - step(-.03, .10, z)); yy = y - lift
    last = chain([x / wide, yy, z], [(0, .044, -.032, .036), (0, .046, .030, .037), (0, .038, .110, .041), (-.004, toe - .002, .160, toe)], .03)
    last = join(last, rod([x, y, z], (0, .06, -.022), (0, tall, -.012), .040, .043), .04)
    last = both(last, y - tall, .006); last = both(last, sole * .5 - yy, .004)
    line = rod([x / wide, 0 * y, z], (0, 0, -.036), (-.002, 0, .152), .0385, .0450); line = np.minimum(line, rod([x / wide, 0 * y, z], (0, 0, .08), (0, 0, .13), .0450, .0465))
    base = both(line, np.maximum(yy - sole, -y), .003)
    if heel: base = both(base, -(yy - .001 - (0 if heel < .02 else 1) * 0), .002); base = join(base, both(rod([x, 0 * y, z], (0, 0, -.050), (0, 0, -.036), .025), np.maximum(y - heel - .02, -y), .003), .004)
    return last, base


def locks(p, w, amp, n, seed, part=.0):
    """髪の束。つむじから放射状に流れる"""
    s = w['head']; x, y, z = p[0] / s, (p[1] - 1.56) / s + 1.56, p[2] / s; a = np.arctan2(x - part, z + .02); r = np.hypot(x - part, z + .02) + 1e-4
    t = a * n + 2.2 * np.sin(a * 3 + seed) + 14 * (y - 1.7) * np.sin(a * 2 + seed * 2)
    return amp * (np.abs(np.sin(t)) ** .7 - .5) * step(.012, .05, r) + amp * .5 * np.sin(a * n * 2.7 + seed + y * 40)


# ---------- 重み ----------
JN = ['Hips', 'Spine', 'Chest', 'Helmet', 'ArmL', 'ElbowL', 'HandL', 'ArmR', 'ElbowR', 'HandR', 'ThighL', 'ShinL', 'BootL', 'ThighR', 'ShinR', 'BootR', 'Bag']; J = {n: i for i, n in enumerate(JN)}


def weights(P, mode, w):
    W = np.zeros((len(P), len(JN))); x, y, z = P.T; side = ['L', 'R']
    if mode in J: W[:, J[mode]] = 1; return W
    if mode == 'shoe':
        k = step(.085, .15, y)
        for s, c in zip(side, (x < 0, x >= 0)): W[c, J['Boot' + s]] = 1 - k[c]; W[c, J['Shin' + s]] = k[c]
        return W
    if mode == 'head': k = step(1.50, 1.59, y); W[:, J['Helmet']] = k; W[:, J['Chest']] = 1 - k; return W
    if mode == 'hair': k = step(1.40, 1.60, y); W[:, J['Helmet']] = .35 + .65 * k; W[:, J['Chest']] = .65 * (1 - k); return W
    o, a, _ = arm([x, y, z], w['sx']); c = -(.045 + .12 * a)
    k = step(-.045, .06, a) * step(c - .022, c + .022, o) if mode not in ('legs', 'inner') else 0 * x
    if mode == 'hand': k = 0 * x + 1
    e, h = step(UP - .05, UP + .05, a), step(UP + LOW - .025, UP + LOW + .03, a)
    for s, m in zip(side, (x < 0, x >= 0)): W[m, J['Arm' + s]] = (k * (1 - e))[m]; W[m, J['Elbow' + s]] = (k * e * (1 - h))[m]; W[m, J['Hand' + s]] = (k * e * h)[m]
    skirt = mode == 'skirt'; L = (1 - k) * (1 - step(.82, 1.02, y)) * (.97 if skirt else 1); b = .095 if skirt else .022; R = step(-b, b, x); kn = 0 if skirt else 1 - step(.475, .605, y); bt = 0 if skirt else 1 - step(.06, .13, y)
    for s, q in (('L', 1 - R), ('R', R)): W[:, J['Thigh' + s]] = L * q * (1 - kn); W[:, J['Shin' + s]] = L * q * kn * (1 - bt); W[:, J['Boot' + s]] = L * q * kn * bt
    T = 1 - k - L; up, mid = step(1.19, 1.32, y), step(1.02, 1.14, y); W[:, J['Chest']] += T * up; W[:, J['Spine']] += T * mid * (1 - up); W[:, J['Hips']] += T * (1 - mid)
    return W


exec((Path(__file__).parent / 'townspeople_looks.py').read_text())

# ---------- 組み立て ----------
def lower_arms(P, N, W, sx):
    """開いた腕を、まっすぐ下ろす"""
    k = sum(W[:, J[n + s]] for n in ('Arm', 'Elbow', 'Hand') for s in 'LR'); Q, M = P.copy(), N.copy()
    for s, m in ((-1, P[:, 0] < 0), (1, P[:, 0] >= 0)):
        c, d = np.cos(-A * s), np.sin(-A * s); R = np.array([[c, -d, 0], [d, c, 0], [0, 0, 1]]); o = np.array([s * sx, SY, SZ])
        Q[m] = P[m] * (1 - k[m, None]) + ((P[m] - o) @ R.T + o) * k[m, None]; M[m] = N[m] * (1 - k[m, None]) + (N[m] @ R.T) * k[m, None]
    return Q, unit(M)


def cube_uv(P, N, T, size):
    """面の向きに合わせて、布の画像を3方向から貼る"""
    f = np.abs(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])); a = np.argmax(f * [1, .75, 1], 1); key = T + (a * len(P))[:, None]; ids, inv = np.unique(key, return_inverse=True); v, a = ids % len(P), ids // len(P)
    q = P[v]; uv = np.where((a == 0)[:, None], q[:, [2, 1]], np.where((a == 1)[:, None], q[:, [0, 2]], q[:, [0, 1]])); return v, uv / size * [1, -1], inv.reshape(-1, 3)


def make(name, detail):
    w = LOOKS[name]; raw = []
    for L in w['layers'](w):
        cell, tris = L.get('cell', .005), int(L['tris'] * detail)
        if detail < .5: cell = max(cell, .006)
        P, N, T = surface(L['fn'], L['lo'], L['hi'], cell, tris); raw.append((L, P, N, T))
    ao = shade([(P, N, T) for _, P, N, T in raw], rays=36 if detail > .5 else 20); prims = {}
    for (L, P, N, T), s in zip(raw, ao):
        W = weights(P, L['bone'], w); col = np.ones((len(P), 3)) * L['col']
        if 'paint' in L: col = L['paint'](P, N, col)
        mat = L['mat']; low = .5 if mat == 'Skin' else .22; col = col * (low + (1 - low) * np.clip(s * 1.12, 0, 1) ** 1.25)[:, None]; size = MATS[mat][3]
        if mat == 'Skin':
            h = w['head']; uv = np.c_[P[:, 0] / h / (2 * FX) + .5, (FY1 - ((P[:, 1] - 1.56) / h + 1.56)) / (FY1 - FY0)]; uv = np.where((P[:, 2] < 0)[:, None], np.c_[.5 + np.sign(P[:, 0]) * .48, uv[:, 1]], np.clip(uv, .02, .985)); uv = uv if L['bone'] == 'head' else uv * 0 + .004; v, t = np.arange(len(P)), T
        elif mat == 'Hair': a = np.arctan2(P[:, 0], P[:, 2] + .02); v, uv, t = np.arange(len(P)), np.c_[np.abs(a) * .085 / size, P[:, 1] / size / 2.5], T
        else: v, uv, t = cube_uv(P, N, T, size)
        if not L.get('straight'): P, N = lower_arms(P, N, W, w['sx'])
        prims.setdefault(mat, []).append((P[v], N[v], uv, W[v], col[v], t))
    return {k: [np.concatenate([q[i] for q in L]) for i in range(5)] + [np.concatenate([q[5] + o for q, o in zip(L, np.cumsum([0] + [len(q[0]) for q in L[:-1]]))])] for k, L in prims.items()}


buf, views, acc = bytearray(), [], []


def put(data, target=None):
    while len(buf) % 4: buf.append(0)
    views.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(data), **({'target': target} if target else {})}); buf.extend(data); return len(views) - 1


def accessor(a, kind, target=34962, norm=False, bounds=False):
    a = np.ascontiguousarray(a); ct = {np.float32: 5126, np.uint16: 5123, np.uint8: 5121}[a.dtype.type]
    acc.append({'bufferView': put(a.tobytes(), target), 'componentType': ct, 'count': len(a), 'type': kind, **({'normalized': True} if norm else {}), **({'min': a.min(0).tolist(), 'max': a.max(0).tolist()} if bounds else {})}); return len(acc) - 1


gl = {'extensionsUsed': ['KHR_draco_mesh_compression'], 'extensionsRequired': ['KHR_draco_mesh_compression'], 'asset': {'version': '2.0', 'generator': 'build_townspeople.py'}, 'scene': 0, 'nodes': [], 'meshes': [], 'skins': [], 'materials': [], 'images': [], 'textures': [], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}]}


def draco(attrs, tri):
    """面と頂点を Draco で小さくする（Blender に入っている部品を使う）"""
    e = D.encoderCreate(len(attrs['POSITION'][0])); ids = {}
    for k, (a, kind, norm) in attrs.items(): ids[k] = D.encoderSetAttribute(e, k.encode(), {np.float32: 5126, np.uint8: 5121}[a.dtype.type], kind.encode(), np.ascontiguousarray(a).tobytes(), norm)
    D.encoderSetIndices(e, 5125, tri.size, tri.astype(np.uint32).tobytes()); D.encoderSetCompressionLevel(e, 7); D.encoderSetQuantizationBits(e, 14, 9, 13, 9, 10); assert D.encoderEncode(e, False)
    data = bytes(D.encoderGetByteLength(e)); D.encoderCopy(e, data); n, m = D.encoderGetEncodedVertexCount(e), D.encoderGetEncodedIndexCount(e); D.encoderRelease(e); out = {}
    for k, (a, kind, norm) in attrs.items():
        acc.append({'componentType': {np.float32: 5126, np.uint8: 5121}[a.dtype.type], 'count': n, 'type': kind, **({'normalized': True} if norm else {}), **({'min': a.min(0).tolist(), 'max': a.max(0).tolist()} if k == 'POSITION' else {})}); out[k] = len(acc) - 1
    acc.append({'componentType': 5125, 'count': m, 'type': 'SCALAR'}); return {'attributes': out, 'indices': len(acc) - 1, 'extensions': {'KHR_draco_mesh_compression': {'bufferView': put(data), 'attributes': ids}}}


from io_scene_gltf2.io.exp import draco as bridge  # noqa
D = cdll.LoadLibrary(str(bridge.dll_path('bf_intern_draco_bridge', 'Draco').resolve()))
for f, back, take in (('Create', c_void_p, [c_uint32]), ('Release', None, [c_void_p]), ('SetCompressionLevel', None, [c_void_p, c_uint32]), ('SetQuantizationBits', None, [c_void_p] + [c_uint32] * 5), ('SetIndices', None, [c_void_p, c_size_t, c_uint32, c_void_p]),
                      ('SetAttribute', c_uint32, [c_void_p, c_char_p, c_size_t, c_char_p, c_void_p, c_bool]), ('Encode', c_bool, [c_void_p, c_uint8]), ('GetEncodedVertexCount', c_uint32, [c_void_p]), ('GetEncodedIndexCount', c_uint32, [c_void_p]), ('GetByteLength', c_uint64, [c_void_p]), ('Copy', None, [c_void_p, c_void_p])):
    getattr(D, 'encoder' + f).restype = back; getattr(D, 'encoder' + f).argtypes = take


def texture(name, data):
    gl['images'].append({'name': name, 'mimeType': 'image/png', 'bufferView': put(data)}); gl['textures'].append({'sampler': 0, 'source': len(gl['images']) - 1}); return len(gl['textures']) - 1


tex, matids = {k: texture(k, v) for k, v in fabrics().items()}, {}


def material(name, mat):
    rough, fab, k, _ = MATS[mat]; key = (name if mat == 'Skin' else '', mat)
    if key not in matids:
        m = {'name': mat, 'pbrMetallicRoughness': {'metallicFactor': .9 if mat == 'Metal' else 0, 'roughnessFactor': rough}}
        if mat == 'Skin': m['pbrMetallicRoughness']['baseColorTexture'] = {'index': texture(name + '_face', face(LOOKS[name]))}
        if fab: m['normalTexture'] = {'index': tex[fab + '_n'], 'scale': k}
        if fab and fab + '_c' in tex: m['pbrMetallicRoughness']['baseColorTexture'] = {'index': tex[fab + '_c']}
        gl['materials'].append(m); matids[key] = len(gl['materials']) - 1
    return matids[key]


roots, info = [], {}
for name in ONLY or LOOKS:
    w = LOOKS[name]; sx = w['sx']; base = len(gl['nodes'])
    at = {'Hips': (0, .98, 0), 'Spine': (0, 1.10, 0), 'Chest': (0, 1.271, 0), 'Helmet': (0, 1.555, -.012)}
    for s, k in (('L', -1), ('R', 1)): at.update({'Arm' + s: (k * sx, SY, SZ), 'Elbow' + s: (k * sx, SY - UP, SZ), 'Hand' + s: (k * sx, SY - UP - LOW, SZ), 'Thigh' + s: (k * .092, .98, 0), 'Shin' + s: (k * .092, .54, 0), 'Boot' + s: (k * .092, .10, 0)})
    at['Bag'] = at['HandR']; up = {'Bag': 'Hips', 'Spine': 'Hips', 'Chest': 'Spine', 'Helmet': 'Chest', **{a + s: b + (s if b != 'Chest' and b != 'Hips' else '') for s in 'LR' for a, b in (('Arm', 'Chest'), ('Elbow', 'Arm'), ('Hand', 'Elbow'), ('Thigh', 'Hips'), ('Shin', 'Thigh'), ('Boot', 'Shin'))}}
    for n in JN:
        d = np.subtract(at[n], at[up[n]]) if n in up else None
        gl['nodes'].append({'name': f'{name}:{n}', **({'translation': [float(d[0]), float(-d[2]), float(d[1])]} if n in up else {'translation': list(at[n]), 'rotation': [-.5 ** .5, 0, 0, .5 ** .5]})})
    for n in JN:
        c = [base + J[k] for k in up if up[k] == n]
        if c: gl['nodes'][base + J[n]]['children'] = c
    R = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float); ib = []
    for n in JN: M = np.eye(4); M[:3, :3] = R; M[:3, 3] = at[n]; ib.append(np.linalg.inv(M).T.ravel())
    gl['skins'].append({'joints': [base + i for i in range(len(JN))], 'skeleton': base, 'inverseBindMatrices': accessor(np.array(ib, np.float32), 'MAT4', None)}); roots.append(base)
    for tag, detail in (('', .74), ('_far', .17)):
        prims, tri = [], 0
        for mat, (P, N, uv, W, col, T) in make(name, detail).items():
            top = np.argsort(-W, 1)[:, :4]; q = np.take_along_axis(W, top, 1); b = np.round(q / q.sum(1, keepdims=True) * 255).astype(int); b[:, 0] += 255 - b.sum(1); top = np.where(b > 0, top, 0)
            f = lambda a: a.astype(np.float32)
            prims.append({**draco({'POSITION': (f(P), 'VEC3', False), 'NORMAL': (f(N), 'VEC3', False), 'TEXCOORD_0': (f(uv), 'VEC2', False), 'COLOR_0': (f(np.clip(col, 0, 1)), 'VEC3', False), 'JOINTS_0': (top.astype(np.uint8), 'VEC4', False), 'WEIGHTS_0': (b.astype(np.uint8), 'VEC4', True)}, T), 'material': material(name, mat)}); tri += len(T)
        gl['meshes'].append({'name': name + tag, 'primitives': prims}); gl['nodes'].append({'name': name + tag, 'mesh': len(gl['meshes']) - 1, 'skin': len(gl['skins']) - 1, 'extras': {'scale': w['scale']}}); roots.append(len(gl['nodes']) - 1)
        print(f'{name + tag:20} {tri:6} 面  {[(q["attributes"]["POSITION"], ) and gl["materials"][q["material"]]["name"] for q in prims]}')
gl['scenes'] = [{'nodes': roots}]; gl['accessors'], gl['bufferViews'] = acc, views
while len(buf) % 4: buf.append(0)
gl['buffers'] = [{'byteLength': len(buf)}]; js = json.dumps(gl, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
OUT.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(buf)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(buf), b'BIN\0') + bytes(buf)); print('合計', OUT.stat().st_size, 'bytes')
