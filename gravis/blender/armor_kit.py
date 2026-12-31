"""装甲づくりの道具。曲面の上に、角を落とした板を好きな輪郭で張る。

座標は glTF と同じ（Yが上、+Zが前、+Xがヒーローの R 側）。長さはメートル、角度は度。
"""
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

X, Y, Z = np.eye(3)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def spline(xs, ys):
    """自然3次スプライン（曲率まで続くので、映り込みが折れない）"""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    n = len(xs); h = np.diff(xs); A = np.eye(n); r = np.zeros_like(ys)
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        r[i] = 6 * ((ys[i + 1] - ys[i]) / h[i] - (ys[i] - ys[i - 1]) / h[i - 1])
    m = np.linalg.solve(A, r)

    def f(x):
        x = np.clip(x, xs[0], xs[-1]); i = np.clip(np.searchsorted(xs, x, 'right') - 1, 0, n - 2)
        b = ((x - xs[i]) / h[i])[..., None]; a = 1 - b; k = h[i][..., None]
        return a * ys[i] + b * ys[i + 1] + k * k / 6 * ((a ** 3 - a) * m[i] + (b ** 3 - b) * m[i + 1])
    return f


class Surface:
    """(u, v) -> 位置。法線は外向き"""
    def __init__(self, f, inside, eps=(.05, .0004)):
        self.f, self.inside, self.eps = f, inside, eps

    def frame(self, u, v, h=None):
        h = h or (lambda a, b: 0.)
        g = lambda a, b: self.f(a, b) + self._n(a, b) * np.asarray(h(a, b) + 0 * a)[..., None]
        return g(u, v), self._cross(g, u, v)

    def _cross(self, g, u, v):
        a, b = self.eps
        n = unit(np.cross(g(u + a, v) - g(u - a, v), g(u, v + b) - g(u, v - b)))
        s = np.sign((n * (self.f(u, v) - self.inside(u, v))).sum(-1, keepdims=True))
        return n * np.where(s == 0, 1, s)

    def _n(self, u, v): return self._cross(self.f, u, v)

    def scale(self, u, v):
        u, v = np.array([float(u)]), np.array([float(v)]); a, b = self.eps
        d = lambda p, q: float(np.linalg.norm(p - q))
        return d(self.f(u + a, v), self.f(u - a, v)) / (2 * a), d(self.f(u, v + b), self.f(u, v - b)) / (2 * b)


def loft(keys, axis=Y, front=Z, side=X, origin=(0, 0, 0)):
    """断面をつないだ筒。keys: (軸の位置, 横ずれ, 前後ずれ, 横半径, 前半径, 後半径, 角ばり)
    u: 0=前 90=外側 180=後ろ、v: 軸の位置"""
    keys = np.array(keys, float); s = spline(keys[:, 0], keys[:, 1:]); o = np.array(origin, float)

    def center(u, v):
        k = s(v)
        return o + v[..., None] * axis + k[..., :1] * side + k[..., 1:2] * front

    def f(u, v):
        k = s(v); t = np.radians(u); c, d = np.cos(t), np.sin(t); e = 2 / k[..., 5]
        depth = k[..., 3] * (.5 + .5 * np.tanh(c * 4)) + k[..., 4] * (.5 - .5 * np.tanh(c * 4))
        r = (np.abs(c) ** k[..., 5] + np.abs(d) ** k[..., 5]) ** (-1 / k[..., 5])
        return center(u, v) + (k[..., 2] * r * d)[..., None] * side + (depth * r * c)[..., None] * front
    return Surface(f, center)


def dome(shape, center, forward, up):
    """球に近い形の上の、forward を中心にした角度の地図。shape: 向き -> 位置"""
    n = unit(np.array(forward, float)); up = np.array(up, float); v_ = unit(up - n * (up @ n)); u_ = np.cross(v_, n)
    c = np.array(center, float)

    def f(u, v):
        p, q = np.radians(u), np.radians(v); r = np.hypot(p, q) + 1e-9; k = np.sin(r) / r
        return shape(np.cos(r)[..., None] * n + (k * p)[..., None] * u_ + (k * q)[..., None] * v_)
    return Surface(f, lambda u, v: np.broadcast_to(c, np.shape(u) + (3,)), eps=(.05, .05))


def ball(center, radii):
    c, r = np.array(center, float), np.array(radii, float) * np.ones(3)
    return lambda d: c + d * r


def facets(center, planes, sharp=18):
    """角を丸めた多面体。planes: (面の向き, 中心からの距離)。sharp が大きいほど角が立つ"""
    c = np.array(center, float); n = np.array([unit(np.array(a, float)) for a, _ in planes]); w = np.array([b for _, b in planes])
    return lambda d: c + d * (np.sum(np.maximum(d @ n.T, 0) ** sharp / w ** sharp, -1) ** (-1 / sharp))[..., None]


def plane(origin, u_, v_, normal, bend=0.):
    o, u_, v_, n = (np.array(k, float) for k in (origin, u_, v_, normal))
    return Surface(lambda u, v: o + u[..., None] * u_ + v[..., None] * v_ - (bend * (u * u + v * v))[..., None] * n,
                   lambda u, v: o + u[..., None] * u_ + v[..., None] * v_ - 9 * n, eps=(.0005, .0005))


class Mesh:
    def __init__(self): self.parts = []

    def add(self, mat, bone, P, N, UV, F, mirror=True):
        P, N, UV, F = np.asarray(P, float), unit(np.asarray(N, float)), np.asarray(UV, float), np.asarray(F, int)
        # 面の表裏を法線に合わせる
        g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        ok = np.linalg.norm(g, axis=1) > 1e-11; F, g = F[ok], g[ok]
        bad = (g * N[F].sum(1)).sum(1) < 0; F[bad] = F[bad][:, ::-1]
        self.parts.append((mat, bone, P, N, UV, F))
        if mirror:
            m = np.array([-1, 1, 1])
            b = bone[:-1] + 'L' if isinstance(bone, str) and bone.endswith('R') else bone
            if isinstance(b, str) and b[:-2] == 'FingerR' or isinstance(b, str) and b.startswith('FingerR'): b = 'FingerL' + b[-1]
            self.parts.append((mat, b, P * m, N * m, UV * [-1, 1], F[:, ::-1]))

    def grid(self, mat, bone, P, N, UV, wrap=False, **k):
        a, b = P.shape[:2]; i = np.arange(a * b).reshape(a, b)
        q, r, s, t = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
        self.add(mat, bone, P.reshape(-1, 3), N.reshape(-1, 3), UV.reshape(-1, 2), np.r_[np.c_[q, r, s], np.c_[q, s, t]], **k)

    def tube(self, mat, bone, s, v0, v1, nv=16, nu=40, cap=.012, h=None, **k):
        """筒の全周。両端は丸めて閉じる"""
        u = np.linspace(0, 360, nu + 1); a = np.radians(np.linspace(-90, 0, 4)); w = (v1 - v0)
        cap = min(cap, w * .45)
        v = np.r_[v0 + cap * (1 + np.sin(a[1:])) - 0, np.linspace(v0 + cap, v1 - cap, nv)[1:-1], v1 - cap * (1 + np.sin(a[1:]))[::-1]]
        shrink = np.r_[np.cos(a[1:]), np.ones(nv - 2), np.cos(a[1:])[::-1]]
        U, V = np.meshgrid(u, v); P, N = s.frame(U, V, h); c = s.inside(U, V)
        rad = np.linalg.norm(P - c, axis=-1, keepdims=True)
        P = c + (P - c) * (1 - np.minimum(cap / rad, 1) * (1 - shrink[:, None, None]))
        ax = unit(s.inside(U[-1:], V[-1:]) - s.inside(U[:1], V[:1]))[0, 0]
        t = np.r_[-np.sin(-a[1:]), np.zeros(nv - 2), np.sin(-a[1:])[::-1]]
        N = unit(N * shrink[:, None, None] + ax * t[:, None, None])
        su, sv = s.scale(90, (v0 + v1) / 2); UV = np.dstack([U * su, V * sv])
        ends = lambda i, d: (np.repeat(c[i:i + 1] if i >= 0 else c[-1:], 1, 0) + ax * 0)
        for i, d in ((0, -1), (-1, 1)):
            q = c[i][None] + ax * (((P[i] - c[i]) @ ax)[:, None])[None]
            P = np.concatenate([q, P] if i == 0 else [P, q]); M = np.broadcast_to(ax * d, q.shape); N = np.concatenate([M, N] if i == 0 else [N, M])
            UV = np.concatenate([UV[:1], UV] if i == 0 else [UV, UV[-1:]])
        self.grid(mat, bone, P, N, UV, **k)

    def sphere(self, mat, bone, center, r, axis=X, ribs=0, depth=.0, nu=28, nv=11, **k):
        """関節の玉。ribs で、曲がる向きに直交する蛇腹をつける"""
        a = unit(np.array(axis, float)); b = unit(np.cross(a, [.3, .5, .8])); c = np.cross(a, b); nu = max(nu, ribs * 5)
        if ribs: b, c = Z, np.cross(a, Z)
        T, L = np.meshgrid(np.linspace(0, 2 * np.pi, nu + 1), np.linspace(-np.pi / 2, np.pi / 2, nv))
        g = lambda T, L: (np.sin(L)[..., None] * a + (np.cos(L) * np.cos(T))[..., None] * b + (np.cos(L) * np.sin(T))[..., None] * c) * (r * (1 + depth * np.cos(L)**.5 * np.cos(ribs * T) if ribs else r / r) if ribs else r * np.ones_like(T))[..., None]
        L = np.clip(L, -1.5607, 1.5607); e = 1e-3
        P = g(T, L); N = unit(np.cross(g(T + e, L) - g(T - e, L), g(T, L + e) - g(T, L - e))); N *= np.sign((N * P).sum(-1, keepdims=True))
        self.grid(mat, bone, P + np.array(center, float), N, np.dstack([T * r, L * r]), **k)

    def lathe(self, mat, bone, origin, axis, profile, nu=36, **k):
        """profile: (半径, 高さ) の折れ線。角は自動で少し丸める"""
        a = unit(np.array(axis, float)); b = unit(np.cross(a, [.31, .9, .2])); c = np.cross(a, b); p = np.array(profile, float)
        pts, nor = [], []
        for i in range(len(p) - 1):
            d = p[i + 1] - p[i]; n = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-9)
            pts += [p[i], p[i + 1]]; nor += [n, n]
        for i in range(1, len(pts) - 1, 2):  # 浅い角はなめらかに
            if nor[i] @ nor[i + 1] > .55: nor[i] = nor[i + 1] = (nor[i] + nor[i + 1]) / np.linalg.norm(nor[i] + nor[i + 1])
        pts, nor = np.array(pts), np.array(nor); t = np.linspace(0, 2 * np.pi, nu + 1)
        ring = np.cos(t)[:, None] * b + np.sin(t)[:, None] * c
        P = np.array(origin, float) + pts[:, None, :1] * ring + pts[:, None, 1:] * a; N = -(nor[:, None, :1] * ring + nor[:, None, 1:] * a)
        if (N[..., :] @ a).mean() < 0: N = -N
        self.grid(mat, bone, P, N, np.dstack([np.broadcast_to(t * p[:, 0].max(), P.shape[:2]), np.broadcast_to(pts[:, :1] + pts[:, 1:], P.shape[:2])]), **k)

    def plate(self, mat, bone, s, outline, thick=.012, lift=.002, bevel=.004, crown=.0, soft=.02, ridge=None, corner=.007, step=.0155, sym=False, back=False, seam=(), **k):
        """曲面 s の上に、outline の形の板を張る。crown: 中央のふくらみ、ridge: 稜線の高さ、
        seam: 稜線の通り道 [(u, v), ...]（面の折れ目をここにそろえる）"""
        o = [tuple(p) for p in outline]
        if sym: o = o + [(-u, v) for u, v in o[::-1] if abs(u) > 1e-6]
        o = np.array(o, float); mid = o.mean(0); S = np.array(s.scale(*mid)); q = o * S
        if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - q[:, 1] * np.roll(q[:, 0], -1)) < 0: q = q[::-1]
        ring = []  # 角を丸める
        for i in range(len(q)):
            a, b, c = q[i - 1], q[i], q[(i + 1) % len(q)]; r = min(corner, .42 * np.linalg.norm(a - b), .42 * np.linalg.norm(c - b))
            p0, p1 = b + unit(a - b) * r, b + unit(c - b) * r
            for t in np.linspace(0, 1, 4): ring.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * b + t * t * p1)
        pts = []
        for i, a in enumerate(ring):
            b = ring[(i + 1) % len(ring)]; n = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
            pts += [a + (b - a) * j / n for j in range(n)]
        pts = np.array(pts); d = unit(np.roll(pts, -1, 0) - np.roll(pts, 1, 0)); out = np.c_[d[:, 1], -d[:, 0]]
        A, B = pts, np.roll(pts, -1, 0)

        def edge(p):  # 縁までの距離
            p = p.reshape(-1, 2)[:, None]; e = B - A; t = np.clip(((p - A) * e).sum(-1) / (e * e).sum(-1), 0, 1)
            return np.linalg.norm(p - A - e * t[..., None], axis=-1).min(1)

        def height(u, v):
            h = lift + thick
            if crown: h = h + crown * (1 - np.exp(-(edge(np.stack([u * S[0], v * S[1]], -1)) / soft) ** 1.5)).reshape(np.shape(u))
            return h + (ridge(u, v) if ridge else 0)
        base = lambda u, v: height(u, v) - lift - thick
        P, N, UV, F = [], [], [], []; m = len(pts); phi = np.radians([0, 0, 45, 90])
        for j, a in enumerate(phi):
            inset = bevel * (1 - np.cos(a)); p = pts - out * inset; uv = p / S
            h = -.003 if j == 0 else lift + thick - bevel + bevel * np.sin(a) + base(*(uv.T))
            pos, n = s.frame(uv[:, 0], uv[:, 1]); side = s.f(*(((p + out * 1e-3) / S).T)) - s.f(*(uv.T)); side = unit(side - n * (side * n).sum(-1, keepdims=True))
            P.append(pos + n * np.broadcast_to(h, (m,))[:, None]); N.append(side * np.cos(a) + n * np.sin(a)); UV.append(p)
            if j:
                i = np.arange(m); i2 = np.roll(i, -1); w = (j - 1) * m; F += [np.c_[i + w, i2 + w, i2 + w + m], np.c_[i + w, i2 + w + m, i + w + m]]
        top = UV[-1]; lo, hi = top.min(0), top.max(0)
        g = np.stack(np.meshgrid(np.arange(lo[0] + step * .5, hi[0], step), np.arange(lo[1] + step * .5, hi[1], step * .87)), -1); g[1::2, :, 0] += step / 2; g = g.reshape(-1, 2)
        # 内側にあって、縁から離れた点だけ使う
        x, y = g[:, :1], g[:, 1:]; a, b = top, np.roll(top, -1, 0)
        cross = ((a[:, 1] > y) != (b[:, 1] > y)) & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1] + 1e-15) + a[:, 0])
        g = g[(cross.sum(1) % 2 == 1)]; g = g[edge(g) > bevel + step * .45] if len(g) else g
        for line in seam:  # 折れ目の線と、その両わき
            line = np.array(line, float) * S; row = []
            for a_, b_ in zip(line[:-1], line[1:]):
                c = max(2, int(np.ceil(np.linalg.norm(b_ - a_) / (step * .8)))); t = np.linspace(0, 1, c + 1)[:, None]; w_ = unit(b_ - a_)[::-1] * [-1, 1] * .0022; p = a_ + (b_ - a_) * t
                row += [p, p + w_, p - w_]
            row = np.concatenate(row); x, y = row[:, :1], row[:, 1:]
            cross = ((a[:, 1] > y) != (b[:, 1] > y)) & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1] + 1e-15) + a[:, 0]); row = row[cross.sum(1) % 2 == 1]
            if len(row): row = row[edge(row) > bevel + .0015]
            if len(row):
                if len(g): g = g[np.linalg.norm(g[:, None] - row[None], axis=2).min(1) > step * .55]
                g = np.r_[g.reshape(-1, 2), row]
        allp = np.r_[top, g] if len(g) else top
        vs, _, fs, orig, _, _ = delaunay_2d_cdt([Vector(p) for p in allp], [(i, (i + 1) % m) for i in range(m)], [], 1, 1e-7)
        vs = np.array([tuple(p) for p in vs]); uv = vs / S; P_, N_ = s.frame(uv[:, 0], uv[:, 1], height); w = len(phi) * m
        rim = [i for i, q in enumerate(orig) if any(j < m for j in q)]
        for i in rim: N_[i] = unit(.5 * N_[i] + .5 * N[-1][min(orig[i])])
        P.append(P_); N.append(N_); UV.append(vs); F.append(np.array([f[:3] for f in fs]) + w)
        if back:  # 裏側も見える薄い板
            P.append(P_ - N_ * thick * 2); N.append(-N_); UV.append(vs); F.append(np.array([f[:3] for f in fs]) + w + len(vs))
            j = 0; P[0] = P[1] - unit(s._n(*(pts / S).T)) * thick * 1.6
        self.add(mat, bone, np.concatenate(P), np.concatenate(N), np.concatenate(UV), np.concatenate(F), **k)
