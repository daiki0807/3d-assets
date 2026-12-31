"""日本の植物アセット7種を作る（Blender 5.x）。

  1. 葉・花・針葉を実寸の立体で作り、真上から撮影して「小枝の画像」にする
  2. 枝は空間コロニー法（光を取り合って伸びる計算）で伸ばし、太さは枝の合流から決める
  3. 小枝の板を枝先に付け、葉の茂みの外向きに法線をそろえて、やわらかい陰影にする

使い方:
  blender --background --python nature/blender/build_plants.py              # 全部
  blender --background --python nature/blender/build_plants.py -- sakura_tree  # 1種だけ（画像は作り済みのものを使う）
"""
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "textures")
OUT = os.path.join(os.path.dirname(HERE), "models")
UP = np.array([0, 0, 1.0])


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def smooth(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- メッシュ
class Geo:
    """頂点・面・UV・色・法線をためて、1つのメッシュにする"""

    def __init__(self):
        self.v, self.f, self.uv, self.c, self.n, self.k = [], [], [], [], [], 0

    def add(self, v, f, uv=None, col=(1, 1, 1), nor=None):
        v = np.asarray(v, float)
        self.v.append(v)
        self.f += [tuple(i + self.k for i in q) for q in f]
        self.uv.append(np.zeros((len(v), 2)) if uv is None else np.asarray(uv, float))
        self.c.append(np.broadcast_to(np.asarray(col, float), (len(v), 3)))
        self.n.append(np.full((len(v), 3), np.nan) if nor is None else np.broadcast_to(nor, (len(v), 3)))
        self.k += len(v)

    def obj(self, name, mat):
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.concatenate(self.v).tolist(), [], self.f)
        li = np.empty(len(me.loops), int)
        me.loops.foreach_get("vertex_index", li)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate(self.uv)[li].ravel())
        a = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
        c = np.concatenate(self.c)
        a.data.foreach_set("color", np.column_stack([c, np.ones(len(c))]).ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        me.update()
        n = np.concatenate(self.n)
        if not np.isnan(n).all():
            auto = np.array([v.normal for v in me.vertices])
            me.normals_split_custom_set_from_vertices(np.where(np.isnan(n), auto, n).tolist())
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o


def tube(g, pts, rad, segs, col=(1, 1, 1), uvs=(1, 1.0), flare=0):
    pts, rad = np.asarray(pts, float), np.asarray(rad, float)
    t = unit(np.gradient(pts, axis=0))
    a = unit(np.cross(t[0], [0.31, 0.87, 0.2]))
    V, U, L = [], [], 0
    th = np.linspace(0, math.tau, segs + 1)
    for i, p in enumerate(pts):
        a = unit(a - t[i] * np.dot(a, t[i]))
        b = np.cross(t[i], a)
        L += np.linalg.norm(p - pts[i - 1]) if i else 0
        r = np.full(segs + 1, rad[i])
        if flare:
            e = math.exp(-max(0, p[2]) / .33)
            r = r * (1 + e * flare * (.55 + .45 * np.cos(th * 5 + .6)) + .05 * np.cos(th * 3 + p[2] * 1.3))
        V.append(p + np.outer(np.cos(th) * r, a) + np.outer(np.sin(th) * r, b))
        U.append(np.column_stack([th / math.tau * uvs[0], np.full(segs + 1, L / uvs[1])]))
    s = segs + 1
    F = [(i * s + j, i * s + j + 1, (i + 1) * s + j + 1, (i + 1) * s + j) for i in range(len(pts) - 1) for j in range(segs)]
    c = np.asarray(col, float)
    if c.ndim == 2:
        c = np.repeat(c, s, axis=0)
    nor = np.concatenate([unit(v - p) for v, p in zip(V, pts)])
    g.add(np.concatenate(V), F, np.concatenate(U), c, nor)


def card(g, base, grow, face, length, width, nor, col, bend=.12, segs=2, uv=(0, 0, 1, 1), fold=0):
    """根元 base から grow 向きに伸びる小枝の板。表と裏を別の面にして、どこから見ても同じ陰影にする"""
    y = unit(grow)
    z = unit(face - y * np.dot(face, y))
    x = np.cross(y, z)
    cols = [-.5, .5] if not fold else [-.5, 0, .5]
    V, U = [], []
    for i in range(segs + 1):
        t = i / segs
        for s in cols:
            V.append(base + y * t * length + x * s * width - z * (bend * length * t * t - fold * width * abs(s)))
            U.append((uv[0] + (s + .5) * (uv[2] - uv[0]), uv[1] + t * (uv[3] - uv[1])))
    n, F = len(cols), []
    for i in range(segs):
        for j in range(n - 1):
            q = (i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j)
            F += [q]
    V = np.array(V)
    N = nor(V) if callable(nor) else np.broadcast_to(nor, V.shape)
    m = len(V)
    g.add(np.concatenate([V, V]), F + [tuple(i + m for i in q[::-1]) for q in F], U + U, col, np.concatenate([N, N]))


# ---------------------------------------------------------------- 画像
def fbm(rng, n, sx, sy, power=2.0):
    """つなぎ目の出ないノイズ（0〜1）。sx・sy は模様の細かさ"""
    fy, fx = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n, indexing="ij")
    k = np.sqrt((fx / sx) ** 2 + (fy / sy) ** 2)
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) / (1 + k ** power)).real
    r = np.argsort(np.argsort(a.ravel())).reshape(n, n) / (n * n)
    return r


def ramp(t, stops):
    xs = [s[0] for s in stops]
    return np.stack([np.interp(t, xs, [s[1][i] for s in stops]) for i in range(3)], -1)


def save(name, rgb, alpha=None, data=False, fmt="JPEG"):
    h, w = rgb.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    if data:
        im.colorspace_settings.name = "Non-Color"
    a = np.ones((h, w)) if alpha is None else alpha
    im.pixels.foreach_set(np.dstack([np.clip(rgb, 0, 1), a]).astype("f").ravel())
    path = os.path.join(TEX, name + (".jpg" if fmt == "JPEG" else ".png"))
    im.filepath_raw, im.file_format = path, fmt
    im.save(quality=88) if fmt == "JPEG" else im.save()
    bpy.data.images.remove(im)


def normal_from(h, k):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    return unit(np.dstack([-dx, -dy, np.ones_like(h)])) * .5 + .5


def surface_textures():
    r = np.random.default_rng(5)
    n = 512
    # クスノキ：縦に短く割れた灰褐色の樹皮
    a, b, c = fbm(r, n, 14, 4), fbm(r, n, 5, 9), fbm(r, n, 60, 40)
    crack = 1 - np.clip(np.minimum(abs(a - .5) * 7, abs(b - .5) * 12 + .25), 0, 1)
    h = (1 - crack ** 2) * .8 + c * .2
    save("bark_kusunoki", ramp(h, [(0, (.13, .1, .08)), (.45, (.30, .25, .2)), (.8, (.45, .40, .33)), (1, (.56, .52, .45))]) * (.88 + .24 * fbm(r, n, 3, 3)[..., None]))
    save("bark_kusunoki_n", normal_from(h, 3.2), data=True)
    # 杉：縦に長く裂ける赤褐色の樹皮
    a, b, c = fbm(r, n, 22, 1.6), fbm(r, n, 46, 3), fbm(r, n, 90, 30)
    h = np.clip(.55 * a + .3 * b + .15 * c, 0, 1)
    save("bark_sugi", ramp(h, [(.15, (.16, .09, .06)), (.45, (.36, .22, .15)), (.7, (.50, .34, .25)), (.95, (.62, .50, .41))]))
    save("bark_sugi_n", normal_from(h, 4), data=True)
    # 桜：つやのある暗い樹皮に、横向きの皮目
    a, b, c = fbm(r, n, 5, 26), fbm(r, n, 4, 4), fbm(r, n, 60, 60)
    len_ = smooth(a, .8, .9)
    h = .45 + .25 * c + .5 * len_ - .25 * smooth(b, .7, .95)
    save("bark_sakura", ramp(h, [(.2, (.15, .11, .10)), (.55, (.29, .23, .21)), (.85, (.42, .34, .30)), (1.1, (.55, .45, .39))]))
    save("bark_sakura_n", normal_from(h, 2), data=True)
    # 岩：灰色の花崗岩（苔の色は頂点の色でのせる）
    a, b, c = fbm(r, n, 6, 6), fbm(r, n, 120, 120, 3), fbm(r, n, 30, 30)
    h = .45 * a + .3 * c + .25 * b
    save("rock_detail", ramp(h, [(.1, (.50, .49, .47)), (.5, (.74, .73, .70)), (.9, (.95, .94, .91))]))
    save("rock_detail_n", normal_from(h, 5), data=True)
    # 芝生の地面
    n = 1024
    a, b, c, d = fbm(r, n, 5, 5), fbm(r, n, 170, 110, 3), fbm(r, n, 40, 40), fbm(r, n, 14, 14)
    t = .5 * b + .25 * c + .25 * a
    rgb = ramp(t, [(.1, (.20, .27, .11)), (.45, (.33, .42, .19)), (.75, (.45, .53, .26)), (.98, (.60, .63, .36))])
    dry = smooth(d, .72, .97)[..., None] * .5
    save("lawn", rgb * (1 - dry) + np.array([.55, .50, .32]) * (.7 + .5 * t[..., None]) * dry)


def leaf(g, origin, y, z, L, W, col, tip, fold=.25, curl=.15, widest=.42, nu=5, nv=7, veins=0, notch=0, point=1.0, rib=.35):
    """1枚の葉（または花びら）。中心の葉脈を明るくする"""
    y = unit(y)
    z = unit(z - y * np.dot(z, y))
    x = np.cross(y, z)
    u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv))
    e = math.log(.5) / math.log(widest)
    prof = np.sin(math.pi * np.clip(v, 0, 1) ** e) ** (.8 if point < 1 else point) if not notch else np.sqrt(np.clip(1 - ((v - .62) / .62) ** 2, 0, 1)) * (v < 1) + (v >= 1) * .55
    if notch:
        prof = np.where(v > .62, np.sqrt(np.clip(1 - ((v - .62) / .40) ** 2, 0, 1)), .12 + .88 * smooth(v, 0, .62))
    yy = v - (notch * (1 - abs(u)) * smooth(v, .6, 1) if notch else 0)
    P = origin + (u * prof * W / 2)[..., None] * x + (yy * L)[..., None] * y + (fold * abs(u) * prof * W / 2 - curl * L * v ** 2)[..., None] * z
    c = np.asarray(col) + (np.asarray(tip) - np.asarray(col)) * v[..., None]
    k = np.exp(-(u / .13) ** 2) * rib
    if veins:
        s = (v * veins - abs(u) * 1.6) % 1
        k = np.maximum(k, np.exp(-((s - .5) / .09) ** 2) * rib * .55)
        c = c * (.93 + .14 * abs(s - .5) * 2)[..., None]
    c = c * (1 - k[..., None]) + np.minimum(c * 1.7 + .05, 1) * k[..., None]
    F = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)]
    g.add(P.reshape(-1, 3), F, col=c.reshape(-1, 3))


def stick(g, pts, r0, r1, col):
    tube(g, pts, np.linspace(r0, r1, len(pts)), 5, col)


def curve(p, d, L, n, turn, rng, wob=.12):
    pts = [np.asarray(p, float)]
    d = unit(d)
    for _ in range(n):
        d = unit(d + np.asarray(turn) / n + rng.normal(0, wob / n ** .5, 3) * [1, 1, .5])
        pts.append(pts[-1] + d * L / n)
    return np.array(pts)


def along(pts, t):
    i = min(int(t * (len(pts) - 1)), len(pts) - 2)
    f = t * (len(pts) - 1) - i
    return pts[i] * (1 - f) + pts[i + 1] * f, unit(pts[i + 1] - pts[i])


def rot2(d, a):
    c, s = math.cos(a), math.sin(a)
    return np.array([d[0] * c - d[1] * s, d[0] * s + d[1] * c, d[2]])


def spray_kusunoki(r):
    g = Geo()
    main = curve((0, 0, 0), (0, 1, 0), .80, 8, (.15, 0, 0), r)
    twigs = [(main, .1)]
    for i in range(11):
        t = .1 + i * .08
        p, d = along(main, t)
        s = 1 if i % 2 else -1
        twigs.append((curve(p, rot2(d, s * r.uniform(.8, 1.15)), .52 * (1 - t * .6), 6, (0, .35, 0), r), 0))
    for tw, t0 in twigs:
        stick(g, tw, .006, .002, (.28, .26, .10))
        L = np.linalg.norm(np.diff(tw, axis=0), axis=1).sum()
        m = int(L / .021)
        for k in range(m + 1):
            t = min(.999, t0 + (1 - t0) * k / m)
            p, d = along(tw, t)
            young = smooth(t, .72, 1) * r.uniform(.3, 1)
            base = np.array([.055, .135, .03]) * r.uniform(.75, 1.35)
            c = base * (1 - young) + np.array([.24, .34, .06]) * young
            a = r.uniform(.5, 1.25) * (1 if k % 2 else -1) * (1 - .6 * (k == m))
            leaf(g, p + [0, 0, r.uniform(-.03, .03)], rot2(d, a) + [0, 0, r.uniform(-.45, .3)], np.array([r.normal(0, .5), r.normal(0, .5), 1]), r.uniform(.072, .108), r.uniform(.034, .046), c, c * 1.12, curl=r.uniform(0, .25))
    return g, .98


def flower(g, p, n, R, r):
    n = unit(n)
    a = unit(np.cross(n, [.3, .8, .1]))
    b = np.cross(n, a)
    o = r.uniform(0, math.tau)
    w = r.uniform(0, 1)
    edge = np.array([.93, .74, .79]) * (1 - w) + np.array([.96, .87, .89]) * w
    for i in range(5):
        t = o + i * math.tau / 5
        y = a * math.cos(t) + b * math.sin(t) + n * r.uniform(.15, .4)
        leaf(g, p, y, n, R, R * .86, (.86, .42, .52), edge, fold=.18, curl=-.12, nu=5, nv=6, notch=.16, rib=0)
    for i in range(7):
        t = i * .9 + o
        q = p + (a * math.cos(t) + b * math.sin(t)) * R * .22 + n * R * .32
        stick(g, np.array([p, q]), .0006, .0006, (.8, .45, .5))
        leaf(g, q - a * .0016, a, n, .0034, .003, (.75, .5, .12), (.75, .5, .12), nu=3, nv=3)


def spray_sakura(r):
    g = Geo()
    main = curve((0, 0, 0), (0, 1, 0), .70, 8, (-.2, 0, 0), r)
    twigs = [(main, .06)]
    for i in range(9):
        t = .1 + i * .095
        p, d = along(main, t)
        twigs.append((curve(p, rot2(d, (1 if i % 2 else -1) * r.uniform(.75, 1.15)), .44 * (1 - t * .55), 6, (0, .35, 0), r), .1))
    for tw, t0 in twigs:
        stick(g, tw, .006, .0025, (.10, .065, .055))
        L = np.linalg.norm(np.diff(tw, axis=0), axis=1).sum()
        m = max(3, int(L / .038))
        for k in range(m + 1):
            p, d = along(tw, min(.999, t0 + (1 - t0) * k / m))
            c = p + r.normal(0, .012, 3)
            for _ in range(r.integers(5, 9)):
                n = unit(r.normal(0, 1, 3) + [0, 0, .7])
                q = c + n * r.uniform(.028, .05)
                stick(g, np.array([p, q]), .0009, .0007, (.36, .30, .12))
                flower(g, q, n + r.normal(0, .25, 3), r.uniform(.017, .022), r)
            if r.random() < .3:
                leaf(g, p, r.normal(0, 1, 3) + d, UP, .035, .014, (.30, .15, .07), (.36, .22, .08))
    return g, .84


def spray_sugi(r):
    g = Geo()
    V, C = [], []

    def cord(tw, w):
        stick(g, tw, .004, .0015, (.20, .13, .06))
        L = np.linalg.norm(np.diff(tw, axis=0), axis=1).sum()
        m = int(L / .0021)
        for k in range(m):
            t = k / m
            p, d = along(tw, t)
            a = unit(np.cross(d, r.normal(0, 1, 3)))
            q = unit(d * r.uniform(.9, 1.3) + a)
            l = w * (1 - .45 * smooth(t, .8, 1)) * r.uniform(.8, 1.2)
            s = unit(np.cross(q, [0, 0, 1])) * .0021
            V.append([p - s, p + s, p + q * l * .6 + s * .7, p + q * l, p + q * l * .6 - s * .7])
            c = np.array([.045, .105, .035]) * r.uniform(.7, 1.35) * (1 - .35 * (a[2] < 0)) + np.array([.10, .13, .02]) * smooth(t, .75, 1)
            C.append(np.repeat([c], 5, 0) * np.array([.7, .7, 1, 1.25, 1])[:, None])

    main = curve((0, 0, 0), (0, 1, 0), .84, 8, (.1, 0, 0), r, .08)
    cord(main, .024)
    for i in range(17):
        t = .05 + i * .054
        p, d = along(main, t)
        s = 1 if i % 2 else -1
        L = .44 * (1 - t) ** .7 + .07
        tw = curve(p, rot2(d, s * r.uniform(.75, 1.0)), L * r.uniform(.85, 1.1), 6, (0, .9, r.uniform(-.2, .2)), r, .1)
        cord(tw, .021)
        for j in range(int(L / .034)):
            q, e = along(tw, .12 + j / max(1, int(L / .034)) * .8)
            cord(curve(q, rot2(e, (1 if j % 2 else -1) * r.uniform(.55, .85)), r.uniform(.05, .11), 4, (0, .4, 0), r, .1), .017)
    n = len(V)
    g.add(np.concatenate(V), [(i * 5, i * 5 + 1, i * 5 + 2, i * 5 + 3, i * 5 + 4) for i in range(n)], col=np.concatenate(C))
    return g, .94


def spray_take(r):
    g = Geo()
    main = curve((0, 0, 0), (0, 1, 0), .66, 8, (.25, 0, 0), r)
    twigs = [main]
    for i in range(8):
        p, d = along(main, .12 + i * .1)
        twigs.append(curve(p, rot2(d, (1 if i % 2 else -1) * r.uniform(.7, 1.1)), r.uniform(.22, .34), 5, (0, .2, 0), r))
    for tw in twigs:
        stick(g, tw, .003, .0013, (.24, .30, .09))
        for k in range(11):
            t = .2 + .8 * k / 10
            p, d = along(tw, min(t, .999))
            c = np.array([.10, .19, .035]) * r.uniform(.7, 1.45) + np.array([.10, .07, .0]) * (r.random() < .15)
            leaf(g, p + [0, 0, r.uniform(-.02, .02)], rot2(d, (1 if k % 2 else -1) * r.uniform(.15, .85) * (k < 10)) + [0, 0, r.uniform(-.3, .2)], np.array([r.normal(0, .5), r.normal(0, .3), 1]), r.uniform(.10, .165), r.uniform(.013, .019), c, c * 1.15, widest=.28, curl=r.uniform(0, .3), nv=9)
    return g, .84


def leaf_ajisai(r):
    g = Geo()
    leaf(g, np.array([0, .06, 0]), (0, 1, 0), UP, .92, .66, (.065, .17, .035), (.10, .23, .05), fold=0, curl=0, widest=.42, nu=61, nv=181, veins=8, rib=.5)
    v = g.v[0].reshape(181, 61, 3)  # ふちの小さなギザギザ
    v[:, :, 0] *= 1 + .035 * np.abs(np.linspace(-1, 1, 61))[None] ** 4 * ((np.arange(181) % 6) / 6 - .5)[:, None] * 2
    stick(g, np.array([[0, 0, 0], [0, .1, 0]]), .016, .013, (.16, .25, .07))
    return g, 1.0


def floret_ajisai(r):
    g = Geo()
    for i in range(4):
        t = i * math.pi / 2 + .785
        y = np.array([math.cos(t), math.sin(t), 0])
        leaf(g, np.array([0, .5, .01 * (i % 2)]), y, UP, .47, .52, (.80, .84, .80), (.95, .95, .97), fold=.1, curl=.02, widest=.58, nu=13, nv=21, veins=5, rib=.12, point=.8)
    leaf(g, np.array([-.045, .5, .05]), (1, 0, 0), UP, .09, .09, (.55, .62, .45), (.6, .65, .5))
    return g, 1.0


SPRAYS = {"kusunoki": (spray_kusunoki, 1024), "sakura": (spray_sakura, 1024), "sugi": (spray_sugi, 1024), "take": (spray_take, 1024),
          "ajisai_leaf": (leaf_ajisai, 512), "ajisai_floret": (floret_ajisai, 256)}


def render_setup(res, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    pr = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("METAL", "OPTIX", "CUDA"):
        try:
            pr.compute_device_type = kind
            pr.get_devices()
            for d in pr.devices:
                d.use = True
            sc.cycles.device = "GPU"
            break
        except TypeError:
            pass
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = samples, False, 4
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    w = bpy.data.worlds.get("W") or bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (1, 1, 1, 1)
    return sc, bg


def ortho(sc, loc, rot, scale):
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", scale
    cam.location, cam.rotation_euler = loc, rot
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def dilate(path):
    """透明な部分にも近くの葉の色を広げる（ふちが黒くならないように）"""
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, "f")
    im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    bpy.data.images.remove(im)
    rgb, al = a[..., :3].copy(), a[..., 3]
    ok = al > .5
    mean = rgb[ok].mean(0)
    for _ in range(24):
        s, c = np.zeros_like(rgb), np.zeros((h, w))
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            m = np.roll(ok, (dy, dx), (0, 1))
            s += np.roll(rgb, (dy, dx), (0, 1)) * m[..., None]
            c += m
        new = ~ok & (c > 0)
        rgb[new] = s[new] / c[new][:, None]
        ok |= new
    rgb[~ok] = mean
    name = os.path.splitext(os.path.basename(path))[0]
    al = np.where(al < .02, 0, al)
    save(name, rgb, al, fmt="PNG")
    return float((al > .4).mean())


def spray_textures():
    m = bpy.data.materials.new("spray")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o, d, a = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "Color"
    nt.links.new(a.outputs[0], d.inputs[0])
    nt.links.new(d.outputs[0], o.inputs[0])
    for i, (name, (fn, res)) in enumerate(SPRAYS.items()):
        sc, bg = render_setup(res, 48)
        bg.inputs[1].default_value = 1.0
        g, size = fn(np.random.default_rng(20 + i))
        ob = g.obj(name, m)
        cam = ortho(sc, (0, size / 2, 5), (0, 0, 0), size)
        path = os.path.join(TEX, f"spray_{name}.png")
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(ob)
        bpy.data.objects.remove(cam)
        print(f"[PLANT] 画像 {name} うまり {dilate(path):.2f}")


# ---------------------------------------------------------------- 材質
def material(name, tex=None, normal=None, cut=0, rough=.8, solid=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Roughness"].default_value = rough
    m.use_backface_culling = solid
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    if not tex:
        nt.links.new(vc.outputs[0], p.inputs["Base Color"])
        return m
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(TEX, tex), check_existing=True)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs["Factor"].default_value = 1
    ci = [s for s in mix.inputs if s.type == "RGBA"]
    nt.links.new(t.outputs["Color"], ci[0])
    nt.links.new(vc.outputs[0], ci[1])
    nt.links.new(next(s for s in mix.outputs if s.type == "RGBA"), p.inputs["Base Color"])
    if cut:
        less, sub = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
        less.operation, sub.operation = "LESS_THAN", "SUBTRACT"
        less.inputs[1].default_value, sub.inputs[0].default_value = cut, 1
        nt.links.new(t.outputs["Alpha"], less.inputs[0])
        nt.links.new(less.outputs[0], sub.inputs[1])
        nt.links.new(sub.outputs[0], p.inputs["Alpha"])
        m.use_backface_culling = True
    if normal:
        ni, nm = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeNormalMap")
        ni.image = bpy.data.images.load(os.path.join(TEX, normal), check_existing=True)
        ni.image.colorspace_settings.name = "Non-Color"
        nt.links.new(ni.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    return m


# ---------------------------------------------------------------- 枝
def colonize(trunk, attract, step, kill, r, up=.12, jitter=.12):
    """attract（光の点）に向かって枝を伸ばす。戻り値は節の位置と親の番号"""
    P, par = [np.asarray(p, float) for p in trunk], list(range(-1, len(trunk) - 1))
    A = np.asarray(attract, float)
    first = max(1, len(trunk) // 2)
    for _ in range(160):
        if not len(A):
            break
        N = np.array(P)
        d = np.linalg.norm(A[:, None] - N[None, first:], axis=2)
        near = d.argmin(1) + first
        grew = False
        for i in np.unique(near):
            v = unit(unit(A[near == i] - N[i]).sum(0) + r.normal(0, jitter, 3) + UP * up)
            q = N[i] + v * step
            if np.linalg.norm(N - q, axis=1).min() < step * .45:
                continue
            P.append(q)
            par.append(int(i))
            grew = True
        if not grew:
            break
        N = np.array(P)
        A = A[np.linalg.norm(A[:, None] - N[None], axis=2).min(1) > kill]
    return np.array(P), np.array(par)


def branches(g, P, par, trunk_r, tip_r, uv_len, col, flare, exp=2.3, min_r=.006):
    n = len(P)
    kids = [[] for _ in range(n)]
    for i, p in enumerate(par):
        if p >= 0:
            kids[p].append(i)
    R = np.zeros(n)
    for i in range(n - 1, -1, -1):
        R[i] = sum(R[k] ** exp for k in kids[i]) ** (1 / exp) if kids[i] else tip_r
    R = tip_r + (R - tip_r) * (trunk_r - tip_r) / (R[0] - tip_r)
    todo = [(0, None)]
    while todo:
        i, start = todo.pop()
        ch, rad = ([P[start]] if start is not None else []), ([min(R[i] * 1.15, R[start])] if start is not None else [])
        while True:
            ch.append(P[i])
            rad.append(R[i])
            if not kids[i]:
                break
            back = unit(P[i] - P[par[i]]) if par[i] >= 0 else UP
            ks = sorted(kids[i], key=lambda k: -R[k] * (.4 + max(0, unit(P[k] - P[i]) @ back)))  # なるべくまっすぐ続く枝を選ぶ
            todo += [(k, i) for k in ks[1:]]
            i = ks[0]
        if len(ch) < 2 or max(rad) < min_r:
            continue
        ch, rad = np.array(ch), np.array(rad)
        for _ in range(2):
            ch[1:-1] = ch[1:-1] * .5 + (ch[:-2] + ch[2:]) * .25
        if rad[0] < .05 and len(ch) > 4:
            keep = sorted(set(range(0, len(ch), 2)) | {len(ch) - 1})
            ch, rad = ch[keep], rad[keep]
        s = 14 if rad[0] > .2 else 8 if rad[0] > .07 else 5 if rad[0] > .02 else 3
        tube(g, ch, rad, s, col, (max(1, round(math.tau * rad[0] / .55)), uv_len), flare if start is None else 0)
    tips = [i for i in range(n) if not kids[i]]
    dirs = np.array([P[i] - P[par[i]] if par[i] >= 0 else UP for i in range(n)])
    return R, tips, unit(dirs)


class Crown:
    """だ円体を集めた茂みの形。外向きの法線と、内側の暗さを返す"""

    def __init__(self, lobes, center):
        self.c = np.array([l[:3] for l in lobes], float)
        self.r = np.array([l[3:6] for l in lobes], float)
        self.o = np.asarray(center, float)

    def sample(self, r, n, shell=.55):
        w = self.r.prod(1) ** (2 / 3)
        k = r.choice(len(self.c), n, p=w / w.sum())
        return self.c[k] + unit(r.normal(0, 1, (n, 3))) * self.r[k] * (shell + (1 - shell) * r.random((n, 1)) ** .6)

    def depth(self, p):
        p = np.atleast_2d(p)
        return (np.linalg.norm((p[:, None] - self.c) / self.r, axis=2)).min(1)

    def normal(self, p):
        p = np.atleast_2d(p)
        k = np.linalg.norm((p[:, None] - self.c) / self.r, axis=2).argmin(1)
        return unit(unit((p - self.c[k]) / self.r[k]) * .65 + unit(p - self.o) * .35 + UP * .22)


def foliage(g, crown, P, D, picks, r, size, tint, droop=.15, spread=.7, dark=.5, bend=.16, aspect=1.0):
    zmin, zmax = P[picks, 2].min(), P[picks, 2].max()
    for i in picks:
        p = P[i]
        out = crown.normal(p)[0]
        gdir = unit(D[i] * .7 + out * .5 + r.normal(0, spread * .5, 3) - UP * droop)
        face = unit(out + UP * .3 + r.normal(0, spread, 3))
        L = size * r.uniform(.8, 1.2)
        base = p - gdir * L * .28
        ao = dark + (1 - dark) * smooth(crown.depth(p + gdir * L * .3)[0], .45, 1.05)
        ao *= .82 + .18 * smooth(p[2], zmin, zmax)
        c = np.array(tint(r)) * ao * r.uniform(.9, 1.08)
        card(g, base, gdir, face, L, L * aspect, crown.normal, np.clip(c, 0, 1), bend=bend * r.uniform(.4, 1.6))


# ---------------------------------------------------------------- 7種
def broadleaf_tree():
    r = np.random.default_rng(11)
    lobes = [(0, 0, 5.8, 2.3, 2.3, 1.6)]
    for i in range(7):
        a = i / 7 * math.tau + r.uniform(-.2, .2)
        lobes.append((math.cos(a) * 1.95, math.sin(a) * 1.95, r.uniform(4.2, 5.1), r.uniform(1.4, 1.75), r.uniform(1.4, 1.75), r.uniform(1.1, 1.35)))
    for i in range(3):
        a = i * 2.1 + .5
        lobes.append((math.cos(a) * 1.5, math.sin(a) * 1.5, 6.1 + .2 * i, 1.5, 1.5, 1.15))
    cr = Crown(lobes, (0, 0, 4.6))
    trunk = [(0, 0, -.12), (.02, 0, .25), (.06, .02, .7), (.1, .0, 1.2), (.08, -.05, 1.7), (.02, -.04, 2.2), (0, 0, 2.7)]
    P, par = colonize(trunk, cr.sample(r, 620), .32, .52, r)
    w, l = Geo(), Geo()
    R, tips, D = branches(w, P, par, .30, .009, 1.1, (1, 1, 1), .75)
    thin = [i for i in range(len(P)) if R[i] < .02]
    picks = tips + list(r.choice(thin, max(0, 1050 - len(tips))))
    foliage(l, cr, P, D, picks, r, .92, lambda q: (1.0 + q.uniform(-.12, .15), 1.0, .9 + q.uniform(-.1, .1)), dark=.42)
    return [w.obj("Kusunoki_Wood", material("Bark_Kusunoki", "bark_kusunoki.jpg", "bark_kusunoki_n.jpg", rough=.95)),
            l.obj("Kusunoki_Leaves", material("Leaves_Kusunoki", "spray_kusunoki.png", cut=.4, rough=.88))]


def sakura_tree():
    r = np.random.default_rng(23)
    lobes = [(0, 0, 4.6, 1.5, 1.5, .95)]
    for i in range(8):
        a = i / 8 * math.tau + r.uniform(-.2, .2)
        lobes.append((math.cos(a) * 2.35, math.sin(a) * 2.35, r.uniform(3.2, 4.0), r.uniform(1.05, 1.4), r.uniform(1.05, 1.4), r.uniform(.62, .85)))
    for i in range(4):
        a = i * 1.6 + .5
        lobes.append((math.cos(a) * 1.25, math.sin(a) * 1.25, 4.55 + .15 * (i % 2), 1.15, 1.15, .8))
    cr = Crown(lobes, (0, 0, 3.0))
    trunk = [(0, 0, -.12), (.03, .01, .22), (.10, .03, .6), (.16, .02, 1.0), (.12, -.04, 1.4), (.04, -.02, 1.75)]
    P, par = colonize(trunk, cr.sample(r, 620), .28, .46, r, up=.05, jitter=.2)
    w, l = Geo(), Geo()
    R, tips, D = branches(w, P, par, .235, .008, .8, (1, 1, 1), .6)
    thin = [i for i in range(len(P)) if R[i] < .02]
    picks = tips + list(r.choice(thin, max(0, 1150 - len(tips))))
    foliage(l, cr, P, D, picks, r, .74, lambda q: (1, .97 + q.uniform(-.05, .03), .98 + q.uniform(-.04, .02)), droop=.25, dark=.66)
    for _ in range(170):  # 散った花びら
        a, d = r.uniform(0, math.tau), 3.3 * r.random() ** .6 + .3
        p = np.array([math.cos(a) * d, math.sin(a) * d, r.uniform(.006, .014)])
        t = r.uniform(0, math.tau)
        x, y = np.array([math.cos(t), math.sin(t), 0]) * .017, np.array([-math.sin(t), math.cos(t), 0]) * .013
        l.add([p - x, p - y, p + x, p + y], [(0, 1, 2, 3)], [(.5, .5)] * 4 if False else [(.497, .5)] * 4, (1, .93, .95), UP)
    return [w.obj("Sakura_Wood", material("Bark_Sakura", "bark_sakura.jpg", "bark_sakura_n.jpg", rough=.8)),
            l.obj("Sakura_Blossoms", material("Blossoms_Sakura", "spray_sakura.png", cut=.4, rough=.75))]


def cedar_tree():
    r = np.random.default_rng(31)
    H, w, l = 11.4, Geo(), Geo()
    z = np.array([-.12, .2, .7, 1.6, 3, 5, 7, 9, 10.4, H - .35])
    cx = .05 * np.sin(z * .9)
    rad = .31 * (1 - np.clip(z, 0, None) / H) ** .8 + .012
    tube(w, np.column_stack([cx, .04 * np.cos(z), z]), rad, 12, (1, 1, 1), (3, 1.6), .5)

    def reach(h):
        t = (h - 1.7) / (H - 1.7)
        return 2.25 * (1 - t) ** .75 * (.55 + .45 * smooth(t, 0, .22)) + .12

    n = 190
    for i in range(n):
        t = (i + .5) / n
        h = 1.9 + (H - 2.2) * t ** .92
        a = i * 2.39996 + r.uniform(-.3, .3)
        L = reach(h) * r.uniform(.72, 1.12)
        o = np.array([math.cos(a), math.sin(a), 0])
        rise = -.28 + .75 * t
        p0 = np.array([0, 0, h])
        pts = np.array([p0, p0 + o * L * .4 + UP * L * (rise * .4 - .03), p0 + o * L * .75 + UP * L * (rise * .7 - .05), p0 + o * L + UP * L * (rise * .85 + .06)])
        tube(w, pts, np.linspace(.035 * (1 - t) + .012, .006, 4), 4, (.9, .9, .9), (1, 1))
        side = np.cross(UP, o)
        m = max(2, int(round(L / .36)))
        for k in range(m + 1):
            f = .22 + .72 * k / m
            q, d = along(pts, f)
            for s in ((-1, 1) if k < m else (0,)):
                gdir = unit(d + side * s * r.uniform(.5, .95) + UP * r.uniform(-.3, .12))
                S = (.86 - .25 * t) * r.uniform(.85, 1.15)
                nor = lambda V, o=o, h=h: unit(unit(V * [1, 1, 0]) * .8 + UP * .45 + unit(V - (p0 + o * L * .6)) * .25)
                e = np.linalg.norm(q[:2]) / max(.3, reach(q[2]))
                ao = (.40 + .60 * smooth(e, .15, .95)) * (.8 + .2 * t)
                c = np.array([1 + r.uniform(-.08, .2), 1, .92]) * ao * r.uniform(.88, 1.1)
                card(l, q - gdir * .08, gdir, UP * .7 + o * .9 + r.normal(0, .35, 3), S, S * .9, nor, np.clip(c, 0, 1), bend=r.uniform(.05, .3))
    for k in range(7):
        a = k * .9
        card(l, np.array([0, 0, H - .95 + .06 * k]), UP + np.array([math.cos(a), math.sin(a), 0]) * .28, np.array([math.cos(a), math.sin(a), .1]), .62, .5, lambda V: unit(V * [1, 1, 0] + UP * .5), (1.0, 1.0, .9), bend=.05)
    return [w.obj("Sugi_Wood", material("Bark_Sugi", "bark_sugi.jpg", "bark_sugi_n.jpg", rough=.95)),
            l.obj("Sugi_Needles", material("Needles_Sugi", "spray_sugi.png", cut=.35, rough=.8))]


def bamboo_grove():
    r = np.random.default_rng(41)
    w, l = Geo(), Geo()
    spots = []
    while len(spots) < 11:
        p = r.uniform(-1.35, 1.35, 2)
        if np.linalg.norm(p) < 1.45 and all(np.linalg.norm(p - q) > .42 for q in spots):
            spots.append(p)
    for j, s in enumerate(spots):
        H, R0 = r.uniform(6.6, 8.8), r.uniform(.034, .05)
        lean = unit(np.append(s + r.normal(0, .5, 2), 0)) * r.uniform(.5, 1.25)
        axis = lambda t: np.array([s[0], s[1], 0]) + lean * t ** 2.6 + UP * H * (t - .05 * t ** 6)
        old = r.random()
        green = np.array([.075, .165, .035]) * (1 - old) + np.array([.22, .25, .06]) * old
        green = green * r.uniform(.8, 1.15)
        zs, t, gap = [], .0, .012
        while t < .97:
            zs.append(t)
            t += gap + .034 * smooth(t, 0, .35) * (1 - .45 * smooth(t, .6, 1))
        pts, rad, col = [axis(-.01)], [R0], [green * .6]
        for k, t in enumerate(zs[1:]):
            q = R0 * (1 - .82 * t ** 1.5)
            for dt, m, c in ((-.0045, .99, 1.0), (-.0022, .985, 0), (0, 1.12, .7), (.0016, .98, .85)):
                pts.append(axis(t + dt))
                rad.append(q * m)
                col.append(np.array([.36, .42, .30]) if c == 0 else green * c)  # 節の下の白い粉
        pts.append(axis(1))
        rad.append(.003)
        col.append(green)
        tube(w, pts, rad, 6, np.array(col))
        side = r.uniform(0, math.tau)
        for k, t in enumerate(zs):
            if t < .36 + .1 * (j % 3):
                continue
            side += math.pi + r.uniform(-.5, .5)
            for b in range(2):
                a = side + (b - .5) * .9
                o = np.array([math.cos(a), math.sin(a), 0])
                L = (1.05 - .55 * smooth(t, .55, 1)) * r.uniform(.75, 1.15)
                p0 = axis(t)
                br = np.array([p0, p0 + o * L * .35 + UP * L * .38, p0 + o * L * .7 + UP * L * .5, p0 + o * L + UP * L * .42])
                tube(w, br, [.0075, .006, .004, .002], 3, green * 1.05)
                for f, S in ((.45, .55), (.72, .62), (.98, .62)):
                    q, d = along(br, f)
                    for _ in range(1 if f < .5 else 2):
                        gd = unit(d * .5 + o * .3 + r.normal(0, .55, 3) - UP * r.uniform(.25, .9))
                        nor = lambda V, p=p0: unit(unit((V - p) * [1, 1, .4]) * .5 + UP * .7)
                        c = np.array([1 + r.uniform(-.12, .22), 1, .85]) * r.uniform(.68, 1.05) * (.72 + .28 * t)
                        card(l, q, gd, UP * .5 + r.normal(0, .8, 3), S * r.uniform(.85, 1.15), S * .95, nor, np.clip(c, 0, 1), bend=r.uniform(.1, .4), segs=1)
    for _ in range(260):  # 地面の落ち葉
        a, d = r.uniform(0, math.tau), 1.9 * r.random() ** .5
        p, t = np.array([math.cos(a) * d, math.sin(a) * d, r.uniform(.005, .02)]), r.uniform(0, math.tau)
        x, y = np.array([math.cos(t), math.sin(t), .1]) * .065, np.array([-math.sin(t), math.cos(t), 0]) * .009
        w.add([p - x, p - y, p + x, p + y], [(0, 1, 2, 3)], col=np.array([.50, .41, .22]) * r.uniform(.6, 1.1), nor=UP)
    return [w.obj("Take_Culms", material("Culm_Take", rough=.42)), l.obj("Take_Leaves", material("Leaves_Take", "spray_take.png", cut=.38, rough=.88))]


def hydrangea_bush():
    r = np.random.default_rng(53)
    w, l, f = Geo(), Geo(), Geo()
    dome = np.array([.80, .80, .92])
    nor = lambda V: unit((V - [0, 0, .12]) / dome + UP * .25)
    heads = []
    for i in range(26):
        t = (i + .5) / 26
        ph, a = math.acos(1 - t * .92), i * 2.39996 + r.uniform(-.25, .25)
        d = np.array([math.sin(ph) * math.cos(a), math.sin(ph) * math.sin(a), math.cos(ph)])
        p = d * dome * r.uniform(.86, 1.02) + [0, 0, .06]
        root = np.array([d[0] * .1, d[1] * .1, 0])
        tube(w, [root, (root + p) / 2 + UP * .06, p], [.013, .009, .006], 4, (.24, .24, .11))
        if i % 5 != 4:
            heads.append((p, d))
        x = unit(np.cross(d, [.2, .1, 1]))
        y = np.cross(d, x)
        for lv in range(4):  # 向かい合わせの葉
            q = p - d * (.05 + lv * .12)
            for s in (1, -1):
                o = (x if lv % 2 else y) * s
                L = r.uniform(.15, .21) * (1 + .12 * lv)
                ao = 1.0 - .17 * lv
                c = np.array([1 + r.uniform(-.1, .2), 1, .9]) * ao * r.uniform(.8, 1.1)
                card(l, q, o + d * r.uniform(.1, .5), d + UP * .4 - o * .2, L, L * .78, nor, np.clip(c, 0, 1), bend=.3, fold=.22)
    for _ in range(230):
        d = unit(r.normal(0, 1, 3) * [1, 1, .8] + UP * .15)
        d[2] = abs(d[2])
        p = d * dome * r.uniform(.62, .93) + UP * .05
        L = r.uniform(.15, .22)
        card(l, p, d + r.normal(0, .5, 3) - UP * .25, d + UP * .5 + r.normal(0, .3, 3), L, L * .78, nor, np.array([1.05, 1, .9]) * smooth(np.linalg.norm(p / dome), .4, 1.05) * r.uniform(.75, 1), bend=.3, fold=.22)
    pal = [(.36, .50, .92), (.47, .47, .90), (.62, .48, .88), (.50, .62, .96), (.80, .56, .86)]
    for i, (p, d) in enumerate(heads):
        R = r.uniform(.082, .112)
        base = np.array(pal[int(r.choice(5, p=[.3, .25, .18, .2, .07]))])
        ctr = p + d * R * .45
        m = 46
        for k in range(m):
            t = (k + .5) / m
            ph, a = math.acos(1 - t * 1.45), k * 2.39996
            x = unit(np.cross(d, [.3, .2, .9]))
            y = np.cross(d, x)
            n = unit((x * math.cos(a) + y * math.sin(a)) * math.sin(ph) + d * math.cos(ph))
            q = ctr + n * [R, R, R * .85] * r.uniform(.93, 1.04)
            n2 = unit(n + r.normal(0, .22, 3))
            u = unit(np.cross(n2, r.normal(0, 1, 3)))
            v = np.cross(n2, u)
            s = .026 * r.uniform(.85, 1.15)
            c = base * (.72 + .35 * (1 - t)) * r.uniform(.88, 1.1) + np.array([.10, .12, .02]) * (k < 4)
            f.add([q - u * s - v * s, q + u * s - v * s, q + u * s + v * s, q - u * s + v * s], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], np.clip(c, 0, 1), unit(n * .8 + UP * .25))
        V = [ctr + unit((math.cos(a) * math.sin(b) * x + math.sin(a) * math.sin(b) * y) + d * math.cos(b)) * R * .86 for b in (.02, .8, 1.5, 2.2, 3.1) for a in np.linspace(0, math.tau, 7)[:-1]]
        w.add(V, [(j * 6 + k, (j + 1) * 6 + k, (j + 1) * 6 + (k + 1) % 6, j * 6 + (k + 1) % 6) for j in range(4) for k in range(6)], col=base * .42)
    return [w.obj("Ajisai_Stems", material("Stem_Ajisai", rough=.9)), l.obj("Ajisai_Leaves", material("Leaves_Ajisai", "spray_ajisai_leaf.png", cut=.4, rough=.88)),
            f.obj("Ajisai_Flowers", material("Flowers_Ajisai", "spray_ajisai_floret.png", cut=.4, rough=.7))]


def blades(g, r, n, R, h, cols, lean=.45, width=.005, center=(0, 0), z=0):
    for _ in range(n):
        a, d = r.uniform(0, math.tau), R * r.random() ** .6
        p = np.array([center[0] + math.cos(a) * d, center[1] + math.sin(a) * d, z - .01])
        t = a + r.uniform(-1, 1)
        o = np.array([math.cos(t), math.sin(t), 0]) * lean * r.uniform(.2, 1.2)
        H = h * r.uniform(.55, 1.15)
        s = np.array([-math.sin(t + r.uniform(-.7, .7)), math.cos(t), 0]) * width * r.uniform(.7, 1.2)
        c = np.array(cols[r.integers(len(cols))]) * r.uniform(.8, 1.15)
        V = [p - s, p + s, p + o * H * .35 + UP * H * .6 + s * .8, p + o * H * .35 + UP * H * .6 - s * .8, p + o * H + UP * H]
        n_ = unit(UP + o * .6)
        C = np.array([c * .5, c * .5, c, c, c * 1.25])
        m = len(V)
        g.add(V + V, [(0, 1, 2, 3), (3, 2, 4), (m + 3, m + 2, m + 1, m), (m + 4, m + 2, m + 3)], col=np.concatenate([C, C]), nor=n_)


GRASS = [(.10, .19, .04), (.14, .24, .05), (.18, .27, .07), (.28, .30, .11)]


def grass_tuft():
    r = np.random.default_rng(61)
    g = Geo()
    blades(g, r, 34, .16, .13, GRASS, width=.006)
    return [g.obj("Grass_Blades", material("Grass", rough=.95, solid=True))]


def mossy_boulder():
    r = np.random.default_rng(71)
    g = Geo()
    fields = [(r.normal(0, 1, 3) * k, r.uniform(0, 6.3), .5 ** i) for i, k in enumerate((1.2, 1.6, 2.6, 3.4, 5.5, 7, 11, 14)) for _ in range(3)]
    noise = lambda p, a=0, b=24: sum(np.sin(p @ f[0] + f[1]) * f[2] for f in fields[a:b])
    for c, s, sub in (((0, 0, .42), (1.32, 1.02, .92), 5), ((1.22, -.62, .14), (.52, .44, .38), 4), ((-1.12, -.62, .10), (.42, .36, .30), 4), ((.75, -1.0, .04), (.24, .2, .16), 3)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1)
        o = bpy.context.object
        P = np.array([v.co[:] for v in o.data.vertices])
        F = [tuple(p.vertices) for p in o.data.polygons]
        bpy.data.objects.remove(o)
        d = np.ones(len(P)) * 1.08
        for _ in range(15):  # 平らな割れ面で切る
            n = unit(r.normal(0, 1, 3))
            h = r.uniform(.74, .98)
            d = np.minimum(d, np.where(P @ n > .05, h / np.maximum(P @ n, .05), 9))
        q = P * d[:, None]
        q = q + P * (noise(q * .9 + c, 3) * .017)[:, None]
        V = q * s + c
        fn = np.zeros_like(V)
        tri = np.array(F)
        cr = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]])
        for k in range(3):
            np.add.at(fn, tri[:, k], cr)
        N = unit(fn)
        moss = smooth(N[:, 2] + noise(V * 1.3, 0, 12) * .20 + .22 * (.5 - V[:, 2]), .52, .82)
        V = V + N * (moss * .018)[:, None]
        rock = np.array([.36, .35, .33]) * (1 + .10 * noise(V * 1.7, 3, 15))[:, None]
        rock = rock * (.55 + .45 * smooth(V[:, 2], -.05, .35))[:, None]
        green = np.array([.13, .20, .045]) + np.array([.12, .10, .02]) * smooth(noise(V * 2.6, 6, 20), -.3, .6)[:, None]
        col = rock * (1 - moss[:, None]) + green * moss[:, None]
        # 3方向から模様を貼る（面ごとに頂点を分ける）
        ax = np.abs(N[tri].mean(1)).argmax(1)
        ids = {}
        VV, UU, CC, NN, FF = [], [], [], [], []
        for t, a in zip(tri, ax):
            q3 = []
            for i in t:
                key = (i, a)
                if key not in ids:
                    ids[key] = len(VV)
                    VV.append(V[i]); CC.append(col[i]); NN.append(N[i])
                    UU.append(np.delete(V[i], a) / .9)
                q3.append(ids[key])
            FF.append(tuple(q3))
        g.add(VV, FF, UU, CC, NN)
    b = Geo()
    for a in np.linspace(0, math.tau, 13)[:-1]:
        blades(b, r, 14, .16, .2, GRASS, center=(math.cos(a) * 1.42 + r.normal(0, .08), math.sin(a) * 1.12 + r.normal(0, .08)))
    return [g.obj("Rock", material("Rock_Moss", "rock_detail.jpg", "rock_detail_n.jpg", rough=.95)), b.obj("Rock_Grass", material("Grass", rough=.95, solid=True))]


ASSETS = {f.__name__: f for f in (broadleaf_tree, cedar_tree, sakura_tree, bamboo_grove, mossy_boulder, hydrangea_bush, grass_tuft)}


def save_blend(path):
    """保存したあと、ファイルに残るパソコンのユーザー名を伏せる（公開リポジトリのため）"""
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=False)
    user = os.path.basename(os.path.expanduser("~")).encode()
    with open(path, "rb") as f:
        data = f.read()
    with open(path, "wb") as f:
        f.write(data.replace(b"/" + user, b"/" + b"x" * len(user)))


def export(objs, path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_animations=False, export_tangents=False)


def far_trees():
    """遠くの山に植える木。杉とクスノキを真横から撮った画像（左が杉、右がクスノキ）"""
    tiles = []
    for fn in (cedar_tree, broadleaf_tree):
        objs = fn()
        for o in objs:
            for m in o.data.materials:  # 陰影は頂点の暗さと上からの光だけにして、時間帯は街の光にまかせる
                nt = m.node_tree
                p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
                e = nt.nodes.new("ShaderNodeEmission")
                nt.links.new(p.inputs["Base Color"].links[0].from_socket, e.inputs[0])
                out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
                al = p.inputs["Alpha"].links
                g, mul, add = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeMath")
                mul.operation, mul.inputs[1].default_value = "DOT_PRODUCT", (.35, -.15, .65)
                nt.links.new(g.outputs["Normal"], mul.inputs[0])
                add.operation, add.inputs[1].default_value = "ADD", .55
                nt.links.new(mul.outputs["Value"], add.inputs[0])
                nt.links.new(add.outputs[0], e.inputs[1])
                top = e.outputs[0]
                if al:
                    mx, tr = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent")
                    nt.links.new(al[0].from_socket, mx.inputs[0])
                    nt.links.new(tr.outputs[0], mx.inputs[1])
                    nt.links.new(top, mx.inputs[2])
                    top = mx.outputs[0]
                nt.links.new(top, out.inputs[0])
        sc, bg = render_setup(512, 24)
        sc.cycles.transparent_max_bounces = 64
        H = max(v.co.z for o in objs for v in o.data.vertices)
        cam = ortho(sc, (0, -40, H / 2), (math.pi / 2, 0, 0), H)
        path = os.path.join(TEX, "far_tmp.png")
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        dilate(path)
        im = bpy.data.images.load(path)
        a = np.empty(512 * 512 * 4, "f")
        im.pixels.foreach_get(a)
        tiles.append(a.reshape(512, 512, 4))
        for x in objs + [cam]:
            bpy.data.objects.remove(x)
        bpy.data.images.remove(im)
        os.remove(path)
    a = np.concatenate(tiles, 1)
    save("far_trees", a[..., :3], a[..., 3], fmt="PNG")


def main():
    want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(TEX, exist_ok=True)
    if not want or "textures" in want:
        surface_textures()
        spray_textures()
    if not want or "far" in want:
        far_trees()
    names = [n for n in ASSETS if not want or n in want]
    groups = {}
    for n in names:
        bpy.context.scene.cursor.location = (0, 0, 0)
        objs = groups[n] = ASSETS[n]()
        path = os.path.join(OUT, f"nature_{n}.glb")
        export(objs, path)
        t = sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)
        print(f"[PLANT] {n:16} tris {t:6}  {os.path.getsize(path) / 1e6:.2f} MB")
    if want:
        return
    # 6種＋草をならべたセットと、.blend
    place = {"broadleaf_tree": (-5.5, 5), "cedar_tree": (0, 6.5), "sakura_tree": (5.8, 4.5), "bamboo_grove": (-8.5, -.5), "mossy_boulder": (0, 0), "hydrangea_bush": (3.4, -1.2), "grass_tuft": (-2.6, -1.4)}
    for n, objs in groups.items():
        for o in objs:
            o.location = (*place[n], 0)
    export([o for g in groups.values() for o in g], os.path.join(OUT, "nature_forest_pack_6.glb"))
    for im in bpy.data.images:
        if im.source == "FILE":
            im.pack()
    bpy.context.preferences.filepaths.save_version = 0
    save_blend(os.path.join(HERE, "nature_assets_pack.blend"))


if __name__ == "__main__":
    main()
