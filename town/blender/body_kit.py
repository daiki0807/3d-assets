"""人の体と服を、距離の式（表面までの距離）で組み立てる道具。

形どうしをなめらかにつなげるので、肩や首に継ぎ目が出ない。式を格子に写して面を張り、
面を減らしてから、もう一度もとの式の表面にそろえる。座標は glTF と同じ（Y が上、+Z が正面、単位 m）。
"""
import bpy
import numpy as np
import openvdb as vdb
from mathutils import Vector
from mathutils.bvhtree import BVHTree

F = np.float32


def V(*a): return np.array(a, F)


def clamp(x, a=0., b=1.): return np.minimum(np.maximum(x, a), b)


def step(a, b, x):
    t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t)


def join(a, b, k):
    """なめらかな和"""
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25


def both(a, b, k=0.):
    """なめらかな積（両方の内側）"""
    return -join(-a, -b, k)


def cut(a, b, k=0.):
    """a から b をくりぬく"""
    return -join(-a, b, k)


def egg(p, c, r):
    x, y, z = (p[i] - c[i] for i in range(3))
    k0 = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2); k1 = np.sqrt((x / r[0] ** 2) ** 2 + (y / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2)
    return k0 * (k0 - 1) / (k1 + 1e-6)


def rod(p, a, b, ra, rb=None):
    """両端の太さが違う丸い棒"""
    rb = ra if rb is None else rb; ab = np.subtract(b, a); L = float(ab @ ab)
    q = [p[i] - a[i] for i in range(3)]; t = clamp((q[0] * ab[0] + q[1] * ab[1] + q[2] * ab[2]) / L)
    return np.sqrt(sum((q[i] - ab[i] * t) ** 2 for i in range(3))) - (ra + (rb - ra) * t)


def chain(p, pts, k=.01):
    """rod をつないだもの。pts: [(x, y, z, 太さ), ...]"""
    d = None
    for a, b in zip(pts[:-1], pts[1:]):
        e = rod(p, a[:3], b[:3], a[3], b[3]); d = e if d is None else join(d, e, k)
    return d


def box(p, c, half, r=.004):
    q = [np.abs(p[i] - c[i]) - (half[i] - r) for i in range(3)]
    return np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r


def spline(xs, ys):
    """自然な3次曲線。はみ出した所は端の値"""
    xs, ys = np.array(xs, float), np.array(ys, float); n = len(xs); h = np.diff(xs); A = np.eye(n); B = np.zeros(ys.shape)
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; B[i] = 6 * ((ys[i + 1] - ys[i]) / h[i] - (ys[i] - ys[i - 1]) / h[i - 1])
    m = np.linalg.solve(A, B)

    def f(x):
        x = np.clip(x, xs[0], xs[-1]); i = np.clip(np.searchsorted(xs, x, 'right') - 1, 0, n - 2); w = h[i]; b = (x - xs[i]) / w; a = 1 - b
        e = (...,) + (None,) * (ys.ndim - 1)
        return (a[e] * ys[i] + b[e] * ys[i + 1] + (w * w)[e] / 6 * ((a ** 3 - a)[e] * m[i] + (b ** 3 - b)[e] * m[i + 1])).astype(F)
    return f


def stack(t, x, z, keys, power=2.2, g=0.):
    """だ円の断面を積み重ねた形。keys: (高さ, 横の半径, 前後の半径, 前後のずれ[, 横のずれ])、g: 外へふくらませる量"""
    keys = np.array(keys, float); keys = keys[np.argsort(keys[:, 0])]
    s = spline(keys[:, 0], keys[:, 1:])(np.asarray(t)); rx, rz, cz = s[..., 0] + g, s[..., 1] + g, s[..., 2]; cx = s[..., 3] if keys.shape[1] > 4 else 0
    k = (np.abs((x - cx) / rx) ** power + np.abs((z - cz) / rz) ** power + 1e-12) ** (1 / power)
    return (k - 1) * np.minimum(rx, rz) * .92


def folds(p, c, axis, reach, gap, amp, seed=0., toward=None):
    """関節に寄る布のしわ。axis の向きに gap おきに並び、toward の側で深くなる"""
    axis = np.array(axis, float) / np.linalg.norm(axis); q = [p[i] - c[i] for i in range(3)]; t = sum(q[i] * axis[i] for i in range(3))
    side = np.cross(axis, [0, 0, 1.]); side /= np.linalg.norm(side); up = np.cross(side, axis)
    a = sum(q[i] * side[i] for i in range(3)); b = sum(q[i] * up[i] for i in range(3)); ang = np.arctan2(a, b)
    s = np.sin(2 * np.pi * t / gap + 1.5 * np.sin(ang * 2 + seed) + .9 * np.sin(ang * 3 - seed * 1.7)) * .5 + .5
    w = np.exp(-(t / reach) ** 2) * amp
    if toward is not None: w = w * (.3 + .7 * step(-.6, .9, (a * float(np.dot(toward, side)) + b * float(np.dot(toward, up))) / np.sqrt(a * a + b * b + 1e-6)))
    return w * s ** 1.4


def ripple(p, amp, size, seed=0):
    """布全体のゆるいうねり"""
    r = np.random.default_rng(int(seed)); out = 0
    for _ in range(4):
        k = r.normal(size=3) * [1, .55, 1]; k *= 2 * np.pi / size / np.linalg.norm(k) * r.uniform(.7, 1.5); out = out + np.sin(p[0] * F(k[0]) + p[1] * F(k[1]) + p[2] * F(k[2]) + F(r.uniform(0, 6.28)))
    return out * F(amp / 3)


def gradient(fn, P, e=.0012):
    g = np.zeros_like(P)
    for i in range(3):
        q = [P[:, 0].copy(), P[:, 1].copy(), P[:, 2].copy()]; q[i] += e; a = fn(q); q[i] -= 2 * e; g[:, i] = (a - fn(q)) / (2 * e)
    return g


def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def surface(fn, lo, hi, cell, tris, keep=None):
    """式の表面を三角形にする。戻り値: 頂点, 法線, 三角形"""
    n = np.ceil((np.array(hi) - lo) / cell).astype(int) + 1; ax = [(lo[i] + np.arange(n[i]) * cell).astype(F) for i in range(3)]
    d = np.broadcast_to(fn((ax[0][:, None, None], ax[1][None, :, None], ax[2][None, None, :])), n).astype(F)
    g = vdb.FloatGrid(float(cell * 3)); g.copyFromArray(np.clip(np.ascontiguousarray(d), -cell * 3, cell * 3)); pts, quads = g.convertToQuads(0.)
    pts = pts * cell + np.array(lo); T = np.r_[quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]]
    me = bpy.data.meshes.new('m'); me.from_pydata(pts.tolist(), [], T.tolist()); o = bpy.data.objects.new('m', me); bpy.context.collection.objects.link(o)
    if len(T) > tris:
        q = o.modifiers.new('d', 'DECIMATE'); q.ratio = tris / len(T)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
    P = np.array([v.co[:] for v in e.vertices], F); T = np.array([t.vertices[:] for t in e.loop_triangles], int); bpy.data.objects.remove(o)
    for _ in range(2):
        G = gradient(fn, P); P = P - np.clip(fn([P[:, 0], P[:, 1], P[:, 2]])[:, None] / np.maximum((G * G).sum(1, keepdims=True), .2), -.003, .003) * G
    N = unit(gradient(fn, P, cell * .35)); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    if (f * N[T].sum(1)).sum() < 0: T = T[:, ::-1]
    return P, N, T


def shade(parts, reach=.09, rays=36):
    """すき間の陰。parts: [(P, N, T), ...] をまとめて調べ、部品ごとに 0〜1 で返す"""
    P = np.concatenate([q[0] for q in parts]); k = np.cumsum([0] + [len(q[0]) for q in parts]); T = np.concatenate([q[2] + a for q, a in zip(parts, k)])
    tree = BVHTree.FromPolygons(P.tolist(), T.tolist()); i = np.arange(rays) + .5; ph = np.pi * (1 + 5 ** .5) * i; c = np.sqrt(1 - i / rays); s = np.sqrt(1 - c * c); H = np.c_[np.cos(ph) * s, np.sin(ph) * s, c]
    N = np.concatenate([q[1] for q in parts]); a = np.where(np.abs(N[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]]); t = unit(np.cross(a, N)); b = np.cross(N, t); out = np.ones(len(P))
    for j in range(len(P)):
        o = Vector(P[j] + N[j] * .0025); w = 0.
        for q in H @ np.stack([t[j], b[j], N[j]]):
            h = tree.ray_cast(o, Vector(q), reach)[3]
            if h is not None: w += 1 - h / reach
        out[j] = 1 - w / rays
    return [out[x:y] for x, y in zip(k[:-1], k[1:])]
