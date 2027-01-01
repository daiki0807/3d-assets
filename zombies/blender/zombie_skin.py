"""体の画像を焼きつける。色のほかに、細かいでこぼこ・つや・金属らしさ・光る所を、形の式（距離の式）から直接もとめる。

軽いモデル（大勢用）でも、しわ・傷・毛穴・よろいの段が画像から出るので、面を増やさずに質感が上がる。
"""
from zombie_looks import *  # noqa

ridge = lambda p, size, seed: -np.abs(n3(p, size, seed))  # とがったしわ


def relief(mat, p, w):
    """形の式に入っていない、ごく細かい高さ（m）"""
    if mat in ('Cloth', 'Jersey', 'Denim'): return ridge(p, .060, 201) * .0016 + ridge(p, .024, 202) * .0008 + n3(p, .009, 203) * .00022 + (n3(p, .0045, 204) * .00020 if mat == 'Jersey' else 0)
    if mat in ('Head', 'Flesh'):
        s = w['head'] if mat == 'Head' else 1.; vein = np.exp(-(n3(p, .09 * s, 83) / .07) ** 2) * step(-.3, .6, n3(p, .12, 84)); return vein * .0009 + ridge(p, .020 * s, 211) * .0006 + n3(p, .0062 * s, 212) * .00024 + step(.9, 1.7, n3(p, .017, 213)) * .0008
    if mat == 'Hair': return n3([p[0], p[1] * .12, p[2]], .0065, 221) * .0011
    if mat in ('Iron', 'Steel'): k = 1. if mat == 'Iron' else .35; return (n3(p, .030, 231) * .0007 - step(1.0, 1.7, n3(p, .012, 232)) * .0007 - np.exp(-(n3(p, .05, 233) / .025) ** 2) * step(.4, 1.1, n3(p, .07, 234)) * .0007) * k
    if mat == 'Leather': return ridge(p, .016, 241) * .0008 + n3(p, .006, 242) * .0002
    if mat == 'Bone': return ridge(p, .018, 251) * .0006 + n3([p[0], p[1] * .3, p[2]], .006, 252) * .0003
    return 0 * p[0]


def gloss(mat, c, p):
    """(粗さ, 金属らしさ)。血はぬれて光り、さびた所は光らない"""
    r, g, b = c.T; red = clamp((r - 2.6 * np.maximum(g, b)) / (r + .02) * 2.2) * step(.03, .08, r) * (r < .5); base = {'Head': .56, 'Flesh': .58, 'Eye': .12, 'Bone': .42, 'Hair': .46, 'Cloth': .92, 'Jersey': .95, 'Denim': .90, 'Leather': .52, 'Iron': .40, 'Steel': .26}[mat] + .07 * n3(p, .03, 261)
    if mat in METAL: rust = clamp((r - 1.5 * b) / (r + .01)) * step(.02, .06, r) * (1 - red); return base + .42 * rust, METAL[mat] * 1.15 * (1 - .75 * rust)
    if mat in ('Eye', 'Hair'): return base, 0 * r
    wet = red * (.9 if mat in ('Head', 'Flesh') else .62) * step(-1.2, .6, n3(p, .05, 262)); return base * (1 - wet) + .17 * wet, 0 * r


def texels(part, n):
    """画像の点ごとの (行・列, 体の上の位置, なめらかな法線, 画像の向き T・B)"""
    out = [[] for _ in range(5)]
    for q, x, nn in zip(part['uv'] * n - .5, part['P'], part['N']):
        lo, hi = np.maximum(np.floor(q.min(0)).astype(int), 0), np.minimum(np.ceil(q.max(0)).astype(int), n - 1); e, f = q[1] - q[0], q[2] - q[0]; det = e[0] * f[1] - e[1] * f[0]
        if abs(det) < 1e-9 or (hi < lo).any(): continue
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1)); dx, dy = gx - q[0, 0], gy - q[0, 1]; b, c = (dx * f[1] - dy * f[0]) / det, (e[0] * dy - e[1] * dx) / det; m = (b > -.02) & (c > -.02) & (b + c < 1.02); k = int(m.sum())
        if not k: continue
        b, c = b[m][:, None], c[m][:, None]; a, d = x[1] - x[0], x[2] - x[0]; U, V_ = (a * f[1] - d * e[1]) / det, (d * e[0] - a * f[0]) / det
        for o, v in zip(out, (np.c_[gy[m], gx[m]], x[0] + b * a + c * d, nn[0] + b * (nn[1] - nn[0]) + c * (nn[2] - nn[0]), np.repeat(U[None], k, 0), np.repeat(V_[None], k, 0))): o.append(v)
    return [np.concatenate(o) for o in out]


def near_gap(q, N, layers, w):
    """くぼみやすき間の暗さ 0〜1。表面から少し浮いた点が、ほかの形にどれだけ近いか"""
    out = np.ones(len(q))
    for reach, much in ((.008, .45), (.030, .55)):
        p = q + N * reach; d = np.full(len(q), reach, F)
        for l in layers:
            m = np.all((p > np.array(l['lo']) - reach) & (p < np.array(l['hi']) + reach), 1)
            if m.any(): d[m] = np.minimum(d[m], l['fn'](list(p[m].T)))
        out -= much * (1 - clamp(d / reach))
    return out


def bake_skin(parts, layers, w, n):
    """parts: uv（面の角の座標。下が 0）・P・N・mat・paint・fn・glow。戻り値: 色・でこぼこ・つや・光る所の画像"""
    im, got = np.zeros((n, n, 11), F), np.zeros((n, n), bool); im[..., 3:6] = .5, .5, 1
    for s in parts:
        ij, x, N, T, B = texels(s, n); N = unit(N); fn, mat = s['fn'], s['mat']; x = x.astype(F); g = gradient(fn, x, .0016); l2 = np.maximum((g * g).sum(1, keepdims=True), .3); d = fn(list(x.T))[:, None]; q = (x - np.clip(d / l2, -.006, .006) * g).astype(F)
        fine = gradient(fn, q, .0013) - gradient(lambda p: relief(mat, p, w) + 0 * p[0], q, .0011); m = unit(fine); bad = (m * N).sum(1) < .25; m[bad] = N[bad]
        t = unit(T - N * (T * N).sum(1, keepdims=True)); b = -(B - N * (B * N).sum(1, keepdims=True)); b = unit(b - t * (b * t).sum(1, keepdims=True)); nor = np.stack([(m * t).sum(1), (m * b).sum(1), np.maximum((m * N).sum(1), .2)], 1); nor = unit(nor)
        c = np.clip(s['paint'](q), 0, 1); gap = near_gap(q, m, layers, w); p = list(q.T)
        if mat in METAL: edge = step(.25, .75, 1 - clamp(-fn(list((q - m * .007).T)) / .007)) * step(-.5, .8, n3(p, .025, 271)); c = c * (1 + 1.1 * edge[:, None]) + .03 * edge[:, None]  # かどは、塗りがはげて明るい
        if mat in ('Cloth', 'Jersey', 'Denim'): c = c * (1 + 60 * np.clip(relief(mat, p, w) + .0012, -.002, .002))[:, None]
        ro, me = gloss(mat, c, p); c = c * (.34 + .66 * np.clip(gap, 0, 1) ** 1.2)[:, None] if mat != 'Eye' else c
        light = s['glow'](q) if s.get('glow') else np.zeros((len(q), 3)); v = np.c_[srgb(c), nor * .5 + .5, np.clip(ro + .12 * (1 - gap), .08, 1), np.clip(me, 0, 1), srgb(light)]; im[ij[:, 0], ij[:, 1]] = v; got[ij[:, 0], ij[:, 1]] = True
    mean = im[got].mean(0); mean[3:6] = .5, .5, 1; mean[8:] = 0
    for _ in range(6):  # 島の外へのばして、合わせ目を見えなくする
        a, k = np.zeros_like(im), np.zeros((n, n), F)
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)): g = np.roll(got, d, ax); a += np.roll(im, d, ax) * g[..., None]; k += g
        new = ~got & (k > 0); im[new] = a[new] / k[new][:, None]; got |= new
    im[~got] = mean; return np.clip(im[::-1], 0, 1)


srgb = lambda c: np.where(np.asarray(c) <= .0031308, np.asarray(c) * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
half = lambda a: (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4


def eye_glow(w, col=(1., .42, .07)):
    """にごった目の、黒目のまわりだけが光る"""
    def f(P):
        q = np.stack(hp(P.T, w), 1); r = np.hypot(q[:, 0] - np.sign(q[:, 0]) * (EYE[0] - .0008), q[:, 1] - 1.6882); return (step(.0072, .0040, r) * (.35 + .65 * step(.0016, .0026, r)))[:, None] * np.array(col)
    return f
