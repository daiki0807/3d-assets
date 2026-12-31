"""川のアセットを作る（Blender 5.x）。渓流のジオラマ・川石・ススキ・稲・道路の橋・朱色の太鼓橋。

使い方:
  blender --background --python river/blender/build_river.py             # 全部
  blender --background --python river/blender/build_river.py -- stones   # 1種だけ（画像は作り済みのものを使う）
正面は glTF の +Z（Blender の -Y）。単位は m。流れる水の描き方は ../js/water.js（街でも同じものを使う）。
"""
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for d in ("city", "street", "nature"):
    sys.path.insert(0, os.path.join(ROOT, d, "blender"))
import build_plants as pl  # noqa: E402
import build_street as st  # noqa: E402
from build_plants import Geo, UP, fbm, normal_from, ramp, smooth, unit  # noqa: E402
from build_street import box, k, lathe, rl  # noqa: E402
from build_sento import A, pipe  # noqa: E402

TEX = os.path.join(HERE, "textures")
OUT = os.path.join(ROOT, "river", "models")
NATURE = os.path.join(ROOT, "nature", "blender", "textures")


# ---------------------------------------------------------------- 画像
def gravel():
    """川原の玉石。大きい石から順に、楕円の石をすき間なく置く（つなぎ目なし、1枚で 2.4 m）"""
    r = np.random.default_rng(8)
    n = 1024
    H = np.zeros((n, n))
    C = ramp(fbm(r, n, 60, 60), [(0, (.30, .27, .22)), (1, (.52, .47, .39))])
    kinds = np.array([(.50, .50, .49), (.62, .61, .58), (.38, .40, .42), (.55, .49, .42), (.72, .70, .66), (.42, .37, .32), (.47, .51, .48)])
    fine = fbm(r, n, 150, 150, 2)
    band = fbm(r, n, 30, 9)
    for R, count in ((58, 60), (38, 190), (24, 620), (14, 1900), (8, 4200)):
        for _ in range(count):
            cx, cy = r.uniform(0, n, 2)
            a, q, t = R * r.uniform(.75, 1.25), r.uniform(.62, .95), r.uniform(0, math.pi)
            w = int(a * 1.15) + 2
            ys, xs = np.mgrid[int(cy) - w:int(cy) + w, int(cx) - w:int(cx) + w]
            dx, dy = xs - cx, ys - cy
            u, v = (dx * math.cos(t) + dy * math.sin(t)) / a, (-dx * math.sin(t) + dy * math.cos(t)) / (a * q)
            e = np.abs(u) ** 2.4 + np.abs(v) ** 2.4
            top = r.uniform(.7, 1.15) * R
            h = np.where(e < 1, top * np.clip(1 - e, 0, 1) ** .42 + R * .25, -1)
            ix = (ys % n, xs % n)
            old = H[ix]
            on = h > old + (R * .3 if R < 30 else 0) * (old > R)
            c = kinds[r.integers(len(kinds))] * r.uniform(.78, 1.16) * (1 + r.uniform(-.03, .03, 3))
            col = c * (.80 + .26 * fine[ix][..., None] + .16 * (band[ix][..., None] - .5)) * (.62 + .38 * np.clip(1 - e, 0, 1) ** .3)[..., None]
            H[ix] = np.where(on, h, old)
            C[ix] = np.where(on[..., None], col, C[ix])
    low = smooth(H, 0, 16)[..., None]
    pl.save("river_gravel", C * (.42 + .58 * low))
    pl.save("river_gravel_n", normal_from(H + fine * 1.6, .30), data=True)
    # 水面のさざ波（法線）。青の代わりに、泡に使うまだら模様を入れておく
    n = 512
    a, b, c = fbm(r, n, 9, 5, 3.2), fbm(r, n, 22, 13, 3), fbm(r, n, 44, 34, 3)
    N = normal_from(.62 * a + .28 * b + .10 * c, 9)
    N[..., 2] = np.clip(.62 * fbm(r, n, 34, 20, 2.4) + .38 * fbm(r, n, 80, 60, 2), 0, 1)
    pl.save("river_ripple", N, data=True, fmt="PNG")


def tex_material(name, tex=None, normal=None, folder=TEX, rough=.8):
    keep, pl.TEX = pl.TEX, folder
    m = pl.material(name, tex, normal, rough=rough, solid=True)
    pl.TEX = keep
    return m


# ---------------------------------------------------------------- 石
def triplanar(g, V, tri, N, col, tile):
    """3方向から模様を貼る（向きがかわるところで頂点を分ける）"""
    ax = np.abs(N[tri].mean(1)).argmax(1)
    ids, VV, UU, CC, NN, FF = {}, [], [], [], [], []
    for t, a in zip(tri, ax):
        q = []
        for i in t:
            if (i, a) not in ids:
                ids[i, a] = len(VV)
                VV.append(V[i]); CC.append(col[i]); NN.append(N[i]); UU.append(np.delete(V[i], a) / tile)
            q.append(ids[i, a])
        FF.append(tuple(q))
    g.add(VV, FF, UU, CC, NN)


def stone(seed, size, moss=.4, sub=4, tone=(.40, .40, .385), wet=0.0):
    """水にもまれて角のとれた石。size は (幅, 奥行, 高さ)"""
    r = np.random.default_rng(seed)
    fields = [(r.normal(0, 1, 3) * q, r.uniform(0, 6.3), .5 ** i) for i, q in enumerate((1.1, 1.8, 3, 5, 9, 15)) for _ in range(3)]
    noise = lambda p, a=0, b=18: sum(np.sin(p @ f[0] + f[1]) * f[2] for f in fields[a:b])
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1)
    o = bpy.context.object
    P = np.array([v.co[:] for v in o.data.vertices])
    tri = np.array([tuple(p.vertices) for p in o.data.polygons])
    bpy.data.objects.remove(o)
    d = []
    for _ in range(9):  # 平らな面で切ってから、角をなめらかにする
        n = unit(r.normal(0, 1, 3) * [1, 1, .8])
        d.append(np.where(P @ n > .05, r.uniform(.70, .96) / np.maximum(P @ n, .05), 9))
    d = np.minimum(np.array(d), 1.06)
    d = -np.log(np.exp(-14 * d).mean(0) * 1.0) / 14 - .11
    q = P * d[:, None]
    q = q * (1 + .045 * noise(q, 0, 9) + .012 * noise(q * 1.5, 6))[:, None]
    q = (q - q.min(0)) / (q.max(0) - q.min(0)) - [.5, .5, .22]  # 下の2割は土に埋まる
    V = q * np.array(size)
    fn = np.zeros_like(V)
    cr = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]])
    for j in range(3):
        np.add.at(fn, tri[:, j], cr)
    N = unit(fn)
    s = max(size)
    m = smooth(N[:, 2] + .24 * noise(q * 2.2, 0, 12), 1.25 - moss, 1.5 - moss)
    base = np.array(tone) * (1 + .12 * noise(q * 2.4, 3, 15))[:, None]
    base = base * (.55 + .45 * smooth(q[:, 2], -.02, .30))[:, None]
    green = np.array([.13, .19, .05]) + np.array([.11, .09, .02]) * smooth(noise(q * 4, 6), -.3, .6)[:, None]
    V = V + N * (m * .012 * s)[:, None]
    g = Geo()
    triplanar(g, V, tri, N, base * (1 - m[:, None]) + green * m[:, None], .8)
    return g


STONES = [(3, (1.9, 1.5, 1.15), .52, 4, (.40, .40, .385)), (14, (1.35, 1.0, .72), .40, 4, (.46, .45, .42)), (25, (1.0, .82, .60), .30, 3, (.37, .39, .40)),
          (37, (.72, .52, .36), .10, 3, (.50, .47, .42)), (41, (.46, .38, .26), .0, 3, (.44, .45, .45))]


def rock_material():
    return tex_material("River_Rock", "rock_detail.jpg", "rock_detail_n.jpg", NATURE, .86)


def stones():
    m = rock_material()
    out = []
    for i, (seed, size, moss, sub, tone) in enumerate(STONES):
        o = stone(seed, size, moss, sub, tone).obj(f"river_stone_{i + 1}", m)
        o.location = ((-2.2, 0, 0), (0, .3, 0), (1.7, 0, 0), (-.7, -1.4, 0), (.7, -1.3, 0))[i]
        out.append(o)
    return out


# ---------------------------------------------------------------- 草
def blade(g, p, a, H, lean, w, c, segs=4, droop=1.8):
    """1枚の細長い葉。先がしなって垂れる"""
    o, s = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
    V, C = [], []
    for i in range(segs + 1):
        t = i / segs
        q = p + o * lean * H * t ** droop + UP * H * (t - .32 * lean * t ** 3)
        e = w * (1 - t ** 2.2) * (.7 + .6 * min(t * 3, .5))
        V += [q - s * e, q + s * e] if i < segs else [q]
        C += [np.array(c) * (.42 + .75 * t)] * (2 if i < segs else 1)
    F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(segs - 1)] + [(2 * segs - 2, 2 * segs - 1, 2 * segs)]
    n, nor = len(V), unit(UP + o * .5)
    g.add(V + V, F + [tuple(j + n for j in f[::-1]) for f in F], col=np.array(C + C), nor=nor)


def susuki():
    """ススキ。株から葉がしだれ、銀色の穂が立つ"""
    r = np.random.default_rng(19)
    g = Geo()
    for _ in range(64):
        a, d = r.uniform(0, math.tau), .16 * r.random() ** .5
        p = np.array([math.cos(a) * d, math.sin(a) * d, -.02])
        c = np.array([(.13, .21, .055), (.19, .26, .07), (.30, .31, .13)][r.integers(3)]) * r.uniform(.8, 1.15)
        blade(g, p, a + r.uniform(-.6, .6), r.uniform(.75, 1.35), r.uniform(.3, .85), r.uniform(.006, .010), c)
    for _ in range(9):
        a = r.uniform(0, math.tau)
        H, l = r.uniform(1.35, 1.75), r.uniform(.12, .30)
        o = np.array([math.cos(a), math.sin(a), 0])
        q = [o * (.05 + l * t ** 2) + UP * H * t for t in np.linspace(0, 1, 5)]
        pl.tube(g, q, np.linspace(.004, .002, 5), 4, (.34, .31, .15))
        for i in range(17):  # 穂
            t = i / 16
            b = o * r.uniform(.1, .5) + np.array([r.normal(0, .3), r.normal(0, .3), .9])
            blade(g, q[-1] - UP * .16 * (1 - t), math.atan2(b[1], b[0]), r.uniform(.15, .26) * (1.1 - .5 * t), r.uniform(.25, .6), .0055, (.80, .74, .62), 3)
    return [g.obj("susuki", tex_material("River_Blade", rough=.9))]


def rice():
    """稲の1列（1 m に4株）。田んぼにならべて使う"""
    r = np.random.default_rng(27)
    g = Geo()
    for i in range(4):
        for _ in range(8):
            a = r.uniform(0, math.tau)
            p = np.array([-.375 + i * .25 + math.cos(a) * .025, math.sin(a) * .025, 0])
            c = np.array([(.17, .31, .05), (.24, .37, .07), (.31, .41, .10)][r.integers(3)]) * r.uniform(.85, 1.15)
            blade(g, p, a, r.uniform(.42, .62), r.uniform(.15, .55), .009, c, 2)
    return [g.obj("rice", tex_material("River_Blade", rough=.9))]


# ---------------------------------------------------------------- 渓流のジオラマ（glTF の -Z から +Z へ流れる。奥行 26 m、幅 18 m）
L, W = 13.0, 9.0
mid = lambda z: 2.5 * np.sin(z / 4.6 + .4) + .7 * np.sin(z / 2.1)
half = lambda z: 2.0 + .45 * np.sin(z / 3.1 + 1)
level = lambda z: .62 - .024 * z - .34 * smooth(z, -4.6, -2.9) - .30 * smooth(z, 4.2, 5.6)  # 水面の高さ。瀬で落ちる
rapid = lambda z: np.exp(-((z + 3.4) / 1.5) ** 2) + np.exp(-((z - 5.2) / 1.4) ** 2)


def lumps(seed, scale):
    r = np.random.default_rng(seed)
    f = [(r.normal(0, 1, 2) * q / scale, r.uniform(0, 6.3), .55 ** i) for i, q in enumerate((1, 2, 4, 8)) for _ in range(4)]
    return lambda x, z: sum(np.sin(x * a[0] + z * a[1] + b) * c for a, b, c in f) / 4


bumpy, edgy = lumps(3, 1.8), lumps(9, 1.1)


def ground(x, z):
    """地面の高さと、川べりからの距離"""
    s = np.abs(x - mid(z)) - half(z)
    y = level(z)
    bed = y - .52 * np.clip(-s / 1.5, 0, 1) ** .7 + .22 * rapid(z) * (s < 0) * np.clip(-s, 0, 1)
    bank = y + .16 * np.clip(s, 0, 1.6) + 1.15 * smooth(s, 1.0, 4.6) + .10 * np.clip(s - 3, 0, 9)
    return np.where(s < 0, bed, bank) + .05 * bumpy(x, z) + .25 * bumpy(x / 3, z / 3) * smooth(s, 1.5, 4), s


def surface(xs, zs, f):
    X, Z = np.meshgrid(xs, zs)
    V, uv, col = f(X, Z)
    n = len(xs)
    F = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(len(zs) - 1) for i in range(n - 1)]
    return np.column_stack([X.ravel(), -Z.ravel(), V.ravel()]), F, uv, col


def stream():
    rng = np.random.default_rng(33)
    soil, grassy, rock = tex_material("River_Gravel", "river_gravel.jpg", "river_gravel_n.jpg", rough=.92), tex_material("River_Grass", "lawn.jpg", folder=NATURE, rough=1), rock_material()
    out = []
    xs, zs = np.linspace(-W, W, 121), np.linspace(-L, L, 175)
    # 川底と川原。水ぎわは、ぬれて暗い
    def bed(X, Z):
        y, s = ground(X, Z)
        wet = .46 + .54 * smooth(y - level(Z), .0, .16)
        c = np.stack([wet * a for a in (1.0, .99, .95)], -1) * (.88 + .16 * bumpy(X / 2, Z / 2))[..., None]
        return y, np.column_stack([X.ravel(), -Z.ravel()]) / 2.4, c.reshape(-1, 3)
    g = Geo()
    V, F, U, C = surface(xs, zs, bed)
    g.add(V, F, U, C)
    # ジオラマの側面（土の断面）
    n = len(xs)
    rim = [list(range(n)), [j * n + n - 1 for j in range(len(zs))], list(range(len(V) - 1, len(V) - n - 1, -1)), [j * n for j in range(len(zs) - 1, -1, -1)]]
    for line in rim:
        P = V[line]
        t = np.cumsum(np.r_[0, np.linalg.norm(np.diff(P, axis=0), axis=1)])
        m = len(P)
        B = P.copy(); B[:, 2] = -.75
        q = np.concatenate([P, B])
        f = [(i, i + 1, i + 1 + m, i + m) for i in range(m - 1)]
        w = np.cross(q[f[0][1]] - q[f[0][0]], q[f[0][2]] - q[f[0][0]])
        if w @ (P[m // 2] * [1, 1, 0]) < 0:
            f = [a[::-1] for a in f]
        g.add(q, f, np.column_stack([np.r_[t, t], q[:, 2]]) / 2.4, np.repeat([(.50, .40, .30), (.34, .27, .20)], m, 0))
    out.append(g.obj("Stream_Bed", soil))
    # 草の層。ふちが川原へもぐりこむので、境目が自然にギザギザになる
    cover = lambda x, z: smooth(ground(x, z)[1] + .55 * edgy(x, z), 1.5, 2.3)
    def turf(X, Z):
        y, s = ground(X, Z)
        c = cover(X, Z)
        shade = (.80 + .22 * bumpy(X / 1.7, Z / 1.7))[..., None] * np.array([.86, .92, .80])
        return y - .09 + .15 * c, np.column_stack([X.ravel(), -Z.ravel()]) / 3.2, (shade * (.55 + .45 * c[..., None])).reshape(-1, 3)
    g = Geo()
    V, F, U, C = surface(xs, zs, turf)
    keep = cover(V[:, 0], -V[:, 1]) > .02
    g.add(V, [f for f in F if keep[list(f)].any()], U, C)
    out.append(g.obj("Stream_Turf", grassy))
    # 石：川の中・水ぎわ・瀬に多く置く
    meshes = [stone(a, b, c, d, e).obj(f"Stone_{i}", rock) for i, (a, b, c, d, e) in enumerate(STONES)]
    placed = []
    def put(i, x, z, sc, sink=0.0):
        y = float(ground(np.array(x), np.array(z))[0])
        o = bpy.data.objects.new(f"Stream_Stone_{len(placed)}", meshes[i].data)
        bpy.context.scene.collection.objects.link(o)
        o.location, o.rotation_euler, o.scale = (x, -z, y - sink), (rng.uniform(-.12, .12), rng.uniform(-.12, .12), rng.uniform(0, math.tau)), (sc,) * 3
        placed.append((x, z, max(STONES[i][1][:2]) * sc * .5, y + STONES[i][1][2] * .78 * sc - sink, i))
        out.append(o)
    clear = lambda x, z, r: all(math.hypot(x - p[0], z - p[1]) > r + p[2] * .85 for p in placed)
    for z, x, i, sc in ((-3.6, .5, 0, 1.0), (-3.0, -1.2, 1, 1.05), (-3.9, 1.9, 1, .8), (4.7, .55, 0, .9), (5.3, -1.0, 1, .95), (5.0, 1.75, 2, 1.1), (-9.2, 1.0, 1, 1.0), (.6, -1.5, 0, .75), (9.4, -.7, 1, 1.05), (10.3, 1.0, 2, 1.1)):
        put(i, float(mid(z)) + x, z, sc, .06)
    for _ in range(900):
        z = rng.uniform(-L + .6, L - .6)
        s = rng.normal(.5, 1.0) if rng.random() < .8 else rng.uniform(-1.6, 3.5)
        x = float(mid(z) + rng.choice([-1, 1]) * (half(z) + s))
        i = int(rng.choice([1, 2, 3, 4], p=[.08, .2, .34, .38]))
        sc = rng.uniform(.6, 1.15)
        if len(placed) < 112 and abs(x) < W - .8 and clear(x, z, STONES[i][1][0] * sc * .5):
            put(i, x, z, sc, .03)
    for m in meshes:
        bpy.data.objects.remove(m)
    # 水面。UV は横と下流への距離（m）。2つ目の UV に、水の深さと泡の量を入れる
    us, vs = np.linspace(-1, 1, 49), np.linspace(-L, L, 201)
    U_, Z = np.meshgrid(us, vs)
    X = mid(Z) + U_ * (half(Z) + .75)
    y = level(Z) + .030 * rapid(Z) * np.sin(Z * 5 + X * 2) + .012 * np.sin(Z * 2.3 + X * 3)
    depth = y - ground(X, Z)[0]
    foam = .62 * rapid(Z) * smooth(depth, .0, .2)
    for (px, pz, pr, top, i) in placed:
        yy = float(level(np.array(pz)))
        if abs(px - float(mid(np.array(pz)))) > float(half(np.array(pz))) + .3 or top < yy - .02:
            continue
        dx, dz = X - px, Z - pz
        r_ = np.hypot(dx, dz)
        around = np.exp(-(np.clip(r_ - pr, 0, 9) / .14) ** 2)
        tail = (dz > 0) * np.exp(-dz / (pr * 3.4 + .3)) * np.exp(-(dx / (pr * .55 + .10 * dz + .05)) ** 2)
        foam = np.maximum(foam, np.maximum(.72 * around, .85 * tail))
    n = len(us)
    F = [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(len(vs) - 1) for i in range(n - 1)]
    g = Geo()
    g.add(np.column_stack([X.ravel(), -Z.ravel(), y.ravel()]), F, np.column_stack([(X - mid(Z)).ravel(), Z.ravel()]))
    water = tex_material("River_Water", rough=.06)
    p = next(q for q in water.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
    for l in list(p.inputs["Base Color"].links):
        water.node_tree.links.remove(l)
    p.inputs["Base Color"].default_value, p.inputs["Alpha"].default_value = (.05, .16, .15, 1), .55
    water.surface_render_method = "BLENDED"
    o = g.obj("Stream_Water", water)
    o.data.color_attributes.remove(o.data.color_attributes["Color"])
    li = np.empty(len(o.data.loops), int)
    o.data.loops.foreach_get("vertex_index", li)
    o.data.uv_layers.new(name="Flow").data.foreach_set("uv", np.column_stack([np.clip(depth, 0, 1).ravel(), 1 - np.clip(foam, 0, 1).ravel()])[li].ravel())  # 書き出すと縦が反転する
    out.append(o)
    # 草むらとススキ
    g = Geo()
    for _ in range(5200):
        x, z = rng.uniform(-W + .15, W - .15), rng.uniform(-L + .15, L - .15)
        c = float(cover(np.array(x), np.array(z)))
        if c < .12 or rng.random() > .35 + .4 * float(bumpy(x, z)) + (.6 if c < .8 else 0) or not clear(x, z, .02):
            continue
        h = .10 + .12 * rng.random() + (.12 if c < .8 else 0)
        pl.blades(g, rng, 9, .10, h, pl.GRASS, width=.006, center=(x, -z), z=float(ground(np.array(x), np.array(z))[0]) + .04)
    out.append(g.obj("Stream_Grass", tex_material("River_Blade", rough=.9)))
    clump = susuki()[0]
    for x, z in ((-4.6, -9.6), (-5.3, -8.8), (6.0, -6.3), (5.5, -5.2), (-5.2, 1.6), (-4.6, 2.6), (6.4, 1.0), (4.9, 8.2), (5.7, 9.2), (-5.6, 9.6), (-6.4, 7.4)):
        o = bpy.data.objects.new("Stream_Susuki", clump.data)
        bpy.context.scene.collection.objects.link(o)
        o.location, o.rotation_euler[2], o.scale = (x, -z, float(ground(np.array(x), np.array(z))[0]) + .03), rng.uniform(0, 6), (rng.uniform(.8, 1.15),) * 3
        out.append(o)
    bpy.data.objects.remove(clump)
    return out


# ---------------------------------------------------------------- 橋
CONCRETE, PALE, IRON = (.60, .59, .56), (.72, .70, .66), (.10, .13, .12)
SPAN = 20.0


def bridge_road():
    """道路の橋（長さ 40 m・幅 15.6 m）。車道は高さ 0、歩道は 0.15。川底は 3.5 m 下"""
    box("Concrete", -7.8, 7.8, -SPAN, SPAN, -.30, -.035, CONCRETE, .02, 2)
    box("Asphalt", -4.5, 4.5, -SPAN, SPAN, -.05, -.030, (.20, .20, .21), .004, 2)
    for s in (-1, 1):
        box("Concrete", min(s * 4.5, s * 7.8), max(s * 4.5, s * 7.8), -SPAN, SPAN, -.06, .125, PALE, .02, 2)
        box("Concrete", min(s * 7.45, s * 7.95), max(s * 7.45, s * 7.95), -SPAN, SPAN, -.42, .28, PALE, .03, 2)  # 地覆
        for y in np.arange(-SPAN + 1, SPAN, 2.0):  # 高欄
            box("Iron", s * 7.7 - .05, s * 7.7 + .05, y - .035, y + .035, .27, 1.13, IRON, .008)
        for z, r in ((1.15, .045), (.88, .022), (.66, .022), (.44, .022)):
            pipe("Iron", [(s * 7.7, -SPAN + .3, z), (s * 7.7, SPAN - .3, z)], r, 8, IRON)
        for e in (-1, 1):  # 親柱
            y = e * (SPAN - .3)
            box("Stone", s * 7.7 - .30, s * 7.7 + .30, y - .30, y + .30, -.4, 1.42, (.50, .49, .47), .03)
            box("Stone", s * 7.7 - .36, s * 7.7 + .36, y - .36, y + .36, 1.42, 1.54, (.58, .57, .54), .03)
            lathe("Stone", s * 7.7, y, [(.26, 1.54), (.24, 1.60), (.10, 1.68), (.001, 1.70)], 20, (.58, .57, .54))
    for x in (-6.3, -3.8, -1.27, 1.27, 3.8, 6.3):  # 桁
        box("Concrete", x - .11, x + .11, -SPAN + .6, SPAN - .6, -.62, -.28, CONCRETE, .015, 2)
        box("Concrete", x - .26, x + .26, -SPAN + .6, SPAN - .6, -.70, -.60, CONCRETE, .015, 2)
    for y in (-7.0, 7.0):  # 橋脚
        box("Concrete", -7.2, 7.2, y - .55, y + .55, -1.05, -.68, CONCRETE, .04, 2)
        for x in (-4.6, 4.6):
            lathe("Concrete", x, y, [(.55, -4.2), (.55, -1.03)], 24, CONCRETE)
    for e in (-1, 1):  # 橋台
        y = e * (SPAN - .4)
        box("Concrete", -7.9, 7.9, y - .5, y + .5, -4.2, -.3, CONCRETE, .03, 2)


def bridge_arch():
    """朱色の太鼓橋（長さ 39 m・幅 3 m・まん中の高さ 2.05 m）"""
    H, S = 1.9, 19.5
    top = lambda y: .15 + H * (1 - (y / S) ** 2)
    rng = np.random.default_rng(5)
    red, dark = (.56, .055, .028), (.40, .035, .02)
    ys = np.arange(-S, S - .01, .30)
    for y in ys:  # 床板
        c = A([.36, .25, .16]) * rng.uniform(.78, 1.15)
        a, b = top(y + .008), top(y + .292)
        q = [(-1.42, y + .008, a), (1.42, y + .008, a), (1.42, y + .292, b), (-1.42, y + .292, b)]
        st.solid("Wood", [(*p[:2], p[2] - .07) for p in q] + q, c)
    n = 40
    e = np.linspace(-S, S, n + 1)
    for s in (-1, 1):
        for i in range(n):
            y0, y1 = e[i], e[i + 1]
            bar = lambda x, w, lo, hi, c: st.solid("Red", [(x - w, y0, top(y0) + lo), (x + w, y0, top(y0) + lo), (x + w, y1, top(y1) + lo), (x - w, y1, top(y1) + lo), (x - w, y0, top(y0) + hi), (x + w, y0, top(y0) + hi), (x + w, y1, top(y1) + hi), (x - w, y1, top(y1) + hi)], c)
            bar(s * 1.40, .13, -.46, .05, red)      # 桁
            bar(s * 1.40, .075, 1.00, 1.11, red)    # 手すり
            bar(s * 1.40, .038, .66, .74, red)
            bar(s * 1.40, .038, .26, .34, red)
            if i % 2 == 0:
                z = top(y0)
                big = i % 8 == 0
                w = .095 if big else .062
                box("Red", s * 1.40 - w, s * 1.40 + w, y0 - w, y0 + w, z, z + (1.24 if big else 1.02), red, .012)
                if big:  # 擬宝珠
                    lathe("Brass", s * 1.40, y0, [(.105, z + 1.20), (.105, z + 1.30), (.055, z + 1.33), (.085, z + 1.38), (.105, z + 1.45), (.085, z + 1.52), (.03, z + 1.57), (.001, z + 1.62)], 16, (.62, .46, .17))
        for t in (0, ):
            box("Red", s * 1.40 - .095, s * 1.40 + .095, S - .095, S + .095, .15, 1.39, red, .012)
            lathe("Brass", s * 1.40, S, [(.105, 1.35), (.105, 1.45), (.055, 1.48), (.085, 1.53), (.105, 1.60), (.085, 1.67), (.03, 1.72), (.001, 1.77)], 16, (.62, .46, .17))
    for y in (-13.5, -7.6, 7.6, 13.5):  # 橋脚
        z = top(y) - .46
        box("Red", -1.75, 1.75, y - .15, y + .15, z - .28, z + .02, dark, .02)
        for s in (-1, 1):
            pipe("Red", [(s * 1.32, y, z - .2), (s * 1.62, y, -4.2)], .15, 14, dark)
            lathe("Stone", s * 1.59, y, [(.34, -4.2), (.34, -2.72), (.28, -2.62), (.10, -2.61)], 18, (.46, .45, .43))
        box("Red", -1.60, 1.60, y - .06, y + .06, -1.25, -1.02, dark, .015)


def bridge(fn, name, step):
    def f():
        coat = dict(tex="fire_coat.jpg", normal="fire_coat_n.jpg", orm="fire_coat_r.jpg")
        M = lambda n, **kw: rl.pbr("Bridge_" + n, **kw)
        mats = {"Concrete": M("Concrete", tex="sento_concrete.jpg", rough=.9), "Asphalt": M("Asphalt", rough=.95), "Iron": M("Iron", **coat), "Stone": M("Stone", tex="sento_concrete.jpg", rough=.8),
                "Red": M("Red", **coat), "Wood": M("Wood", tex="sento_wood.jpg", normal="sento_wood_n.jpg", rough=.8), "Brass": M("Brass", rough=.32, metal=1)}
        k.G.clear()
        fn()
        for m, g in k.G.items():
            plain = not any(n.type == "TEX_IMAGE" for n in mats[m].node_tree.nodes)
            g.c = [np.concatenate(g.c) / (rl.BASE if plain else 1)]
            rl.cut(g, step)
        rl.bake(k.G, ("Brass",), lambda p: False, [], rays=24)
        return [g.obj(f"{name}_{m}", mats[m]) for m, g in k.G.items()]
    return f


ASSETS = {"river_mountain_stream": stream, "river_stones": stones, "river_susuki": susuki, "river_rice": rice,
          "river_bridge_road": bridge(bridge_road, "bridge_road", 1.3), "river_bridge_arch": bridge(bridge_arch, "bridge_arch", .8)}


def main():
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(TEX, exist_ok=True)
    keep, pl.TEX = pl.TEX, TEX
    if not only or "textures" in only:
        gravel()
    pl.TEX = keep
    at = {"river_stones": (14, 9), "river_susuki": (14, 5), "river_rice": (14, 3), "river_bridge_road": (32, 0), "river_bridge_arch": (46, 0)}
    for name, fn in ASSETS.items():
        if only and not any(w in name for w in only):
            continue
        objs = fn()
        path = os.path.join(OUT, name + ".glb")
        bpy.context.view_layer.update()
        pl.export(objs, path)
        P = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in objs])
        s = P.max(0) - P.min(0)
        print(f"[RIVER] {name:22} tris {sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons):7} size {s[0]:.2f} x {s[2]:.2f} x {s[1]:.2f}  {os.path.getsize(path) / 1e6:.2f} MB")
        for o in objs:
            o.location.x += at.get(name, (0, 0))[0]
            o.location.y += at.get(name, (0, 0))[1]
    if not only:
        for im in bpy.data.images:
            if im.source == "FILE":
                im.pack()
        bpy.context.preferences.filepaths.save_version = 0
        pl.save_blend(os.path.join(HERE, "river_assets_pack.blend"))


if __name__ == "__main__":
    main()
