"""銭湯「松の湯」を作る（Blender 5.x）。宮造りの銭湯：入母屋の瓦屋根・唐破風の玄関・湯気抜き・煙突。

使い方: blender --background --python city/blender/build_sento.py
正面は glTF の +Z（Blender の -Y）。単位は m。
"""
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "nature", "blender"))
import build_plants as bp  # noqa: E402  メッシュ・ノイズ・材質の道具を共用する
from build_plants import Geo, UP, fbm, normal_from, ramp, smooth, unit  # noqa: E402

TEX = bp.TEX = os.path.join(HERE, "textures")
FONTS = ["/System/Library/Fonts/ヒラギノ明朝 ProN.ttc", "/System/Library/Fonts/ヒラギノ角ゴシック W8.ttc"]
A = np.array


# ---------------------------------------------------------------- 画像
def textures():
    r = np.random.default_rng(8)
    n = 512
    gy, gx = np.meshgrid(np.arange(n) / n, np.arange(n) / n, indexing="ij")
    # 桟瓦：横4枚×縦4段（1.06m×0.96m）。gy は屋根の下から上へ
    u, v = (gx * 4) % 1, (gy * 4) % 1
    wave = np.where(u < .72, -.5 * np.sin(math.pi * u / .72) ** .8, np.sin(math.pi * (u - .72) / .28) ** .7)
    h = wave * .5 + (1 - v) * .55
    ti = (np.floor(gx * 4) * 7 + np.floor(gy * 4) * 3).astype(int) % 16
    tone = r.uniform(.82, 1.15, 16)[ti]
    ao = smooth(1 - v, .0, .14) * .6 + .4
    ao = ao * (1 - .35 * smooth(-wave, .1, .5)) * (1 - .4 * np.exp(-((u - .72) / .025) ** 2))
    g = (.235 + .05 * fbm(r, n, 9, 9) + .03 * fbm(r, n, 90, 90)) * tone * ao
    bp.save("sento_kawara", np.dstack([g * .96, g, g * 1.06]))
    bp.save("sento_kawara_n", normal_from(h, 11), data=True)
    # 緑青をふいた銅板（一文字ぶき）
    row = np.floor(gy * 6)
    u, v = (gx * 3 + (row % 2) * .5) % 1, (gy * 6) % 1
    seam = np.maximum(np.exp(-(np.minimum(u, 1 - u) / .012) ** 2), np.exp(-(v / .05) ** 2))
    a, b = fbm(r, n, 6, 12), fbm(r, n, 60, 60)
    c = ramp(a * .7 + b * .3, [(.1, (.24, .33, .27)), (.5, (.36, .52, .44)), (.9, (.52, .68, .58))])
    c = c * (1 - .45 * seam[..., None]) * r.uniform(.93, 1.06, 48)[((np.floor(gx * 3 + (row % 2) * .5) % 3) * 6 + row).astype(int)][..., None]
    bp.save("sento_copper", c)
    bp.save("sento_copper_n", normal_from(-seam * .3 - v * .12, 5), data=True)
    # 古い杉板（木目は縦）
    a, b, c_ = fbm(r, n, 40, 1.2), fbm(r, n, 150, 5), fbm(r, n, 5, 5)
    t = .55 * a + .25 * b + .2 * c_
    bp.save("sento_wood", ramp(t, [(.1, (.19, .13, .085)), (.5, (.32, .225, .15)), (.9, (.45, .335, .235))]))
    bp.save("sento_wood_n", normal_from(t, 3), data=True)
    # 腰壁のタイル（10cm×5cm の馬目地）
    row = np.floor(gy * 20)
    k = gx * 10 + (row % 2) * .5
    u, v = k % 1, (gy * 20) % 1
    joint = np.maximum(1 - smooth(np.minimum(u, 1 - u), .015, .045), 1 - smooth(np.minimum(v, 1 - v), .03, .09))
    tone = r.uniform(0, 1, (20, 10))[row.astype(int), (np.floor(k) % 10).astype(int)]
    c = ramp(tone, [(0, (.22, .33, .33)), (.6, (.30, .43, .42)), (1, (.42, .53, .49))]) * (.9 + .2 * fbm(r, n, 50, 50)[..., None])
    bp.save("sento_tile", c * (1 - joint[..., None]) + .60 * joint[..., None])
    bp.save("sento_tile_n", normal_from(-joint, 2.5), data=True)
    # しっくい・コンクリート（雨だれ）
    a, b, c_ = fbm(r, n, 5, 5), fbm(r, n, 90, 90), fbm(r, n, 30, 1.5)
    t = .4 * a + .2 * b + .4 * c_
    bp.save("sento_plaster", ramp(t, [(.1, (.80, .77, .69)), (.5, (.88, .86, .79)), (.9, (.93, .915, .86))]))
    bp.save("sento_concrete", ramp(t, [(.1, (.50, .48, .44)), (.5, (.62, .60, .56)), (.9, (.70, .68, .64))]))


# ---------------------------------------------------------------- 形
G = {}


def geo(m):
    return G.setdefault(m, Geo())


def flat(m, V, F, uv=None, col=(1, 1, 1)):
    """面ごとに頂点を分けて、角をはっきり見せる"""
    V = np.asarray(V, float)
    col = np.broadcast_to(np.asarray(col, float), (len(V), 3))
    VV, FF, UU, CC, NN = [], [], [], [], []
    for f in F:
        p = V[list(f)]
        nn = sum(np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, len(p) - 1))
        nn = unit(nn)
        FF.append(tuple(range(len(VV), len(VV) + len(f))))
        VV += list(p)
        CC += list(col[list(f)])
        NN += [nn] * len(f)
        if uv is None:
            ax = int(np.abs(nn).argmax())
            UU += [np.delete(q, ax) for q in p]
        else:
            UU += [uv[i] for i in f]
    geo(m).add(VV, FF, np.array(UU), np.array(CC), np.array(NN))


def box(m, x0, x1, y0, y1, z0, z1, col=(1, 1, 1), shade=None, seg=1, rot=None, tile=1.0, grain=None, bevel=0):
    """箱。shade(z) で上下の明るさを変える。grain は木目の向き（0=x 1=y 2=z）"""
    zs = np.linspace(z0, z1, seg + 1)
    if bevel:
        b = bevel
        ring = [(x0 + b, y0), (x1 - b, y0), (x1, y0 + b), (x1, y1 - b), (x1 - b, y1), (x0 + b, y1), (x0, y1 - b), (x0, y0 + b)]
    else:
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    k = len(ring)
    V = A([(x, y, z) for z in zs for x, y in ring], float)
    F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(seg) for j in range(k)]
    F += [tuple(range(k))[::-1], tuple(seg * k + j for j in range(k))]
    C = np.outer([shade(z) if shade else 1 for z in V[:, 2]], np.asarray(col, float))
    if rot is not None:
        c = A([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
        V = (V - c) @ np.asarray(rot).T + c
    # UV：木目（画像の縦）を grain の向きに合わせる
    dims = A([x1 - x0, y1 - y0, z1 - z0])
    g = int(dims.argmax()) if grain is None else grain
    base = V if rot is None else (V - c) @ np.asarray(rot) + c
    VV, FF, UU, CC, NN = [], [], [], [], []
    for f in F:
        p, q = V[list(f)], base[list(f)]
        nn = unit(np.cross(p[1] - p[0], p[2] - p[0]))
        nb = unit(np.cross(q[1] - q[0], q[2] - q[0]))
        ax = int(np.abs(nb).argmax())
        o = [i for i in range(3) if i != ax]
        if g in o:
            o = [i for i in o if i != g] + [g]
        FF.append(tuple(range(len(VV), len(VV) + len(f))))
        VV += list(p)
        UU += [(e[o[0]] / tile + x0 * .37, e[o[1]] / tile + y0 * .21) for e in q]
        CC += list(C[list(f)])
        NN += [nn] * len(f)
    geo(m).add(VV, FF, np.array(UU), np.array(CC), np.array(NN))


def beam(m, p, q, w, h, col=(1, 1, 1)):
    """2点を結ぶ角材（h は上下の厚み）"""
    p, q = A(p, float), A(q, float)
    d = unit(q - p)
    s = unit(np.cross(d, UP)) * w / 2
    t = np.cross(s / (w / 2), d) * h / 2
    V = [p - s - t, p + s - t, p + s + t, p - s + t, q - s - t, q + s - t, q + s + t, q - s + t]
    L = np.linalg.norm(q - p)
    F = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)]
    VV, UU, FF, NN = [], [], [], []
    for f in F:
        c = [V[i] for i in f]
        n = unit(np.cross(c[1] - c[0], c[2] - c[0]))
        FF.append(tuple(range(len(VV), len(VV) + 4)))
        VV += c
        NN += [n] * 4
        UU += [(0, 0), (w, 0), (w, L), (0, L)]
    # 面の向きを外向きにそろえる
    mid = (p + q) / 2
    FF = [f if np.dot(NN[f[0]], np.mean([VV[i] for i in f], 0) - mid) > 0 else f[::-1] for f in FF]
    NN = [n if np.dot(n, np.mean(VV[i // 4 * 4:i // 4 * 4 + 4], 0) - mid) > 0 else -n for i, n in enumerate(NN)]
    geo(m).add(VV, FF, UU, col, np.array(NN))


def grid(m, P, UV, col=(1, 1, 1), flip=False, nor=None):
    """P[i][j] の点をつないだ曲面（なめらか）"""
    P = np.asarray(P, float)
    a, b = P.shape[:2]
    F = [(i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j) for i in range(a - 1) for j in range(b - 1)]
    if flip:
        F = [f[::-1] for f in F]
    n = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    n = unit(n) * (-1 if flip else 1)
    c = np.asarray(col, float)
    geo(m).add(P.reshape(-1, 3), F, np.asarray(UV, float).reshape(-1, 2), c.reshape(-1, 3) if c.ndim == 3 else c, n.reshape(-1, 3))


def pipe(m, pts, r, segs=8, col=(1, 1, 1), uv=(1, 1), cap=True):
    pts = np.asarray(pts, float)
    rad = np.full(len(pts), r) if np.isscalar(r) else np.asarray(r, float)
    bp.tube(geo(m), pts, rad, segs, col, uv)
    if cap:
        for e, o in ((0, 1), (-1, -2)):
            disc(m, pts[e], unit(pts[e] - pts[o]), rad[e], segs, col)


def disc(m, c, n, r, segs=10, col=(1, 1, 1)):
    n = unit(n)
    x = unit(np.cross(n, [.13, .31, .94] if abs(n[2]) < .9 else [1, 0, 0]))
    y = np.cross(n, x)
    V = [c + (x * math.cos(t) + y * math.sin(t)) * r for t in np.linspace(0, math.tau, segs + 1)[:-1]]
    geo(m).add(V, [tuple(range(segs))], [(math.cos(t) * r, math.sin(t) * r) for t in np.linspace(0, math.tau, segs + 1)[:-1]], col, n)


def text(m, s, size, place, col=(1, 1, 1), depth=.02, font=0):
    """文字を立体にする。place(x, y, z) で好きな面にはり付ける（x 右、y 上、z 手前）"""
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.extrude, cu.resolution_u = s, size, depth / 2, 3
    path = next((f for f in FONTS[font:] + FONTS if os.path.exists(f)), None)
    if not path:
        raise SystemExit("日本語フォントが見つかりません。FONTS に場所を書いてください")
    cu.font = bpy.data.fonts.load(path, check_existing=True)
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    o = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    V = A([v.co[:] for v in me.vertices])
    F = [tuple(p.vertices) for p in me.polygons]
    lo, hi = V.min(0), V.max(0)
    V[:, :2] -= ((lo + hi) / 2)[:2]
    bpy.data.objects.remove(o)
    flat(m, [place(*v) for v in V], F, col=col)


# ---------------------------------------------------------------- 寸法
BX, BY0, BY1 = 5.0, -4.6, 6.0  # 建物の壁
EX, EY0, EY1, EZ = 6.15, -5.75, 7.1, 4.8  # 軒先
RISE, SK = 4.1, 1.95  # 棟までの高さ、すがる部分（ひさし状の下屋根）の奥行き
OVER = .62  # 破風の出


def slope(d):
    s = d / EX
    return RISE * (.66 * s + .34 * s * s)


def lift(x, y):
    """軒の隅を反り上げる"""
    ex = smooth(abs(x) / EX, .45, 1.0) ** 1.6
    ey = max(smooth((EY0 + 3.4 - y) / 3.4, 0, 1), smooth((y - EY1 + 3.4) / 3.4, 0, 1)) ** 1.6
    return .34 * float(ex * ey)


def roof_z(x, y, upper):
    side = EX - abs(x)
    d = side if upper else min(side, y - EY0, EY1 - y)
    return EZ + slope(d) + lift(x, y)


def main_roof():
    th = .15
    shade = lambda d: .82 + .18 * smooth(d, 0, 1.2)

    def sheet(P, UV, flip, edge):
        P = np.asarray(P, float)
        grid("Kawara", P, UV, flip=flip)
        grid("Wood", P - UP * th, UV, col=(.62, .58, .54), flip=not flip)
        for e in edge:  # 屋根の厚み（小口）
            L = {"d0": P[0], "y0": P[:, 0], "y1": P[:, -1]}[e]
            q = np.stack([L, L - UP * th])
            uv = np.stack([np.column_stack([np.arange(len(L)) * .3, np.full(len(L), z)]) for z in (0, th)])
            V, F = q.reshape(-1, 3), []
            n = len(L)
            F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
            c = P.mean((0, 1))
            nn = unit(np.cross(V[1] - V[0], V[n] - V[0]))
            if np.dot(nn, V[0] - c) < 0:
                F = [f[::-1] for f in F]
            flat("KawaraPlain", V, F, uv.reshape(-1, 2), (.8, .8, .8))

    ds1, ds2 = np.linspace(0, SK, 7), np.linspace(SK, EX, 12)
    arc = lambda d: math.hypot(d, slope(d))
    for s in (-1, 1):
        for ds, up in ((ds1, False), (ds2, True)):
            P, UV = [], []
            for d in ds:
                a, b = (EY0 + d, EY1 - d) if not up else (EY0 + SK - OVER, EY1 - SK + OVER)
                ys = np.linspace(a, b, 25)
                x = s * (EX - d)
                P.append([(x, y, roof_z(x, y, True) if up else EZ + slope(d) + lift(x, y)) for y in ys])
                UV.append([(y / 1.06 * s, arc(d) / .96) for y in ys])
            sheet(P, UV, s < 0, ["d0"] if not up else ["y0", "y1"])
    for f, y_ in ((-1, EY0), (1, EY1)):
        P, UV = [], []
        for d in np.append(ds1, SK + .35):
            dd = min(d, SK + .35)
            y = y_ - f * dd
            xs = np.linspace(-(EX - min(d, SK)), EX - min(d, SK), 25)
            P.append([(x, y, EZ + slope(dd) + lift(x, y)) for x in xs])
            UV.append([(-x / 1.06 * f, arc(dd) / .96) for x in xs])
        sheet(P, UV, f > 0, ["d0"])

    # 軒先の丸瓦と、たる木（2本ずつ見えるように密に）
    for k in range(47):
        x = -EX + .14 + k * (2 * EX - .28) / 46
        for f, y in ((-1, EY0), (1, EY1)):
            z = EZ + lift(x, y) + .045
            pipe("KawaraPlain", [(x, y + f * .035, z), (x, y - f * .1, z + .05)], .058, 8, cap=False)
            disc("KawaraPlain", A([x, y + f * .035, z]), (0, f, 0), .058, 8, (1.25, 1.25, 1.25))
    for k in range(49):
        y = EY0 + .14 + k * (EY1 - EY0 - .28) / 48
        for s in (-1, 1):
            z = EZ + lift(EX, y) + .045
            pipe("KawaraPlain", [(s * (EX + .035), y, z), (s * (EX - .1), y, z + .05)], .058, 8, cap=False)
            disc("KawaraPlain", A([s * (EX + .035), y, z]), (s, 0, 0), .058, 8, (1.25, 1.25, 1.25))
    for k in range(42):
        x = -BX - .9 + k * (2 * BX + 1.8) / 41
        for f, y in ((-1, EY0), (1, EY1)):
            a, b = .1, min(1.25, EX - abs(x) - .05)
            beam("Wood", (x, y - f * a, EZ + slope(a) + lift(x, y) - .22), (x, y - f * b, EZ + slope(b) + lift(x, y - f * b) - .22), .07, .1, (.9, .82, .74))
    for k in range(42):
        y = EY0 + .3 + k * (EY1 - EY0 - .6) / 41
        for s in (-1, 1):
            a, b = .1, min(1.25, y - EY0 - .05, EY1 - y - .05)
            beam("Wood", (s * (EX - a), y, EZ + slope(a) + lift(EX - a, y) - .22), (s * (EX - b), y, EZ + slope(b) + lift(EX - b, y) - .22), .07, .1, (.9, .82, .74))

    # 棟：熨斗瓦を積み、丸瓦をのせる
    def ridge(pts, w, layers, cap):
        pts = np.asarray(pts, float)
        for i in range(layers):
            ww = w - i * .03
            for a, b in zip(pts[:-1], pts[1:]):
                o = UP * (.03 + i * .062)
                beam("KawaraPlain", a + o, b + o, ww, .05, (1, 1, 1) if i % 2 else (.72, .72, .74))
        pipe("KawaraPlain", pts + UP * (.03 + layers * .062 + cap * .2), cap, 10)

    def oni(c, f, s):
        """鬼瓦"""
        c = A(c, float)
        prof = [(-.5, 0), (-.56, .22), (-.36, .42), (-.30, .74), (-.16, .98), (0, 1.1), (.16, .98), (.30, .74), (.36, .42), (.56, .22), (.5, 0)]
        d = A(f, float) * .07
        x = unit(np.cross(UP, f))
        fr = [c + x * a * s + UP * b * s + d for a, b in prof]
        bk = [p - d * 2 for p in fr]
        n = len(prof)
        F = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
        if np.dot(np.cross(fr[1] - fr[0], fr[2] - fr[0]), f) < 0:
            F = [q[::-1] for q in F]
        flat("KawaraPlain", fr + bk, F)
        for r_, h in ((.27, .09), (.15, .13)):
            q = c + UP * .55 * s + d
            pipe("KawaraPlain", [q, q + A(f, float) * h * s], r_ * s, 14, (1.15, 1.15, 1.15))

    y0, y1 = EY0 + SK - OVER, EY1 - SK + OVER
    top = EZ + RISE
    ridge([(0, y0, top + .06), (0, y0 + 1.2, top), (0, y1 - 1.2, top), (0, y1, top + .06)], .44, 6, .095)
    for f, y in ((-1, y0), (1, y1)):
        oni((0, y + f * .06, top - .02), (0, f, 0), .72)
        for s in (-1, 1):
            # 降り棟
            ds = np.linspace(SK + .15, EX - .25, 9)
            pts = [(s * (EX - d), y - f * .34, roof_z(EX - d, y - f * .34, True)) for d in ds]
            ridge(pts, .24, 2, .075)
            oni(A(pts[0]) + A([s * .06, 0, -.03]), unit([s, 0, -.15]), .3)
            # 隅棟
            yy = EY0 if f < 0 else EY1
            ds = np.linspace(.1, SK, 7)
            pts = [(s * (EX - d), yy - f * d, EZ + slope(d) + lift(EX - d, yy - f * d)) for d in ds]
            ridge(pts, .26, 2, .08)
            oni(A(pts[0]) + A([s * .04, f * .04, -.03]), unit([s, f, 0]), .3)

    # 妻壁・破風板・懸魚（げぎょ）
    for f, yw in ((-1, EY0 + SK + .3), (1, EY1 - SK - .3)):
        xs = np.linspace(-(EX - SK) + .0, EX - SK - .0, 21)
        zb = EZ + slope(SK) - .1
        up = [(x, yw, roof_z(x, yw, True) - .12) for x in xs]
        V = up + [(x, yw, zb) for x in xs]
        F = [(i, i + 1, 22 + i, 21 + i) for i in range(20)]
        F = F if f > 0 else [q[::-1] for q in F]
        flat("Plaster", V, F, col=(.96, .96, .96))
        for x in np.arange(-3, 3.1, .75):  # 妻飾りの柱と貫
            z1 = roof_z(x, yw, True) - .16
            if z1 - zb > .3:
                box("Wood", x - .06, x + .06, yw + f * .0 - .05, yw + f * .0 + .05, zb, z1, (.75, .7, .66))
        for z in (zb + .55, zb + 1.15):
            half = next(x for x in np.linspace(EX, 0, 200) if roof_z(x, yw, True) - .3 > z)
            box("Wood", -half, half, yw - .065, yw + .065, z - .06, z + .06, (.75, .7, .66))
        ye = (y0 if f < 0 else y1) + f * .02
        for s in (-1, 1):
            ds = np.linspace(SK - .15, EX, 12)
            for w, t, c, o in ((.34, .075, (.85, .8, .74), 0), (.09, .11, (.62, .58, .54), .10)):
                pts = [A([s * (EX - d), ye, roof_z(EX - d, ye, True) - .17 - w / 2 + (0 if o == 0 else .08)]) for d in ds]
                for a, b in zip(pts[:-1], pts[1:]):
                    beam("Wood", a, b, t, w, c)
        z = top - .42
        prof = [(0, .16), (.22, .1), (.36, -.1), (.30, -.3), (.14, -.38), (.12, -.55), (0, -.72)]
        prof = prof + [(-a, b) for a, b in prof[-2:0:-1]]
        n = len(prof)
        V = [(a, ye + f * .07, z + b) for a, b in prof] + [(a, ye - f * .0, z + b) for a, b in prof]
        F = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
        flat("Wood", V, F if f > 0 else [q[::-1] for q in F], col=(.95, .88, .8))
        pipe("Brass", [(0, ye + f * .06, z - .06), (0, ye + f * .11, z - .06)], .075, 12)


def yuge_nuki():
    """湯気抜き：棟の上の小さな屋根。両側のよろい戸から湯気を逃がす"""
    top, y0, y1, w = EZ + RISE, 1.7, 4.3, 1.05
    zb = top - .75
    box("Wood", -w, w, y0, y1, zb, top + .78, (.8, .75, .7))
    for s in (-1, 1):
        for k in range(8):
            z = top - .02 + k * .09
            beam("Wood", (s * (w + .03), y0 + .14, z), (s * (w + .03), y1 - .14, z), .09, .03, (1.05, .97, .88))
        for y in np.linspace(y0 + .06, y1 - .06, 4):
            box("Wood", s * (w + .04) - .05, s * (w + .04) + .05, y - .05, y + .05, zb, top + .78, (.7, .65, .6))
    ez, hw, rise = top + .72, 1.55, .85
    f = lambda x: ez + rise * (1 - abs(x) / hw) * (.75 + .25 * (1 - abs(x) / hw))
    ys = np.linspace(y0 - .4, y1 + .4, 5)
    for s in (-1, 1):
        xs = np.linspace(hw, 0, 7)
        P = [[(s * x, y, f(x)) for y in ys] for x in xs]
        UV = [[(y / 1.06 * s, (hw - x) * 1.15 / .96) for y in ys] for x in xs]
        grid("Kawara", P, UV, flip=s < 0)
        grid("Wood", A(P) - UP * .1, UV, col=(.6, .56, .52), flip=s > 0)
        for a, b in zip(P[:-1], P[1:]):
            for e in (0, -1):
                beam("Wood", A(a[e]) - UP * .1, A(b[e]) - UP * .1, .06, .16, (.85, .8, .74))
        beam("KawaraPlain", A(P[0][0]) - UP * .04, A(P[0][-1]) - UP * .04, .05, .1)
    beam("KawaraPlain", (0, ys[0], ez + rise + .05), (0, ys[-1], ez + rise + .05), .26, .12)
    pipe("KawaraPlain", [(0, ys[0] - .03, ez + rise + .15), (0, ys[-1] + .03, ez + rise + .15)], .075, 10)
    for e in (0, -1):
        V = [(-w, ys[e] + (.4 if e == 0 else -.4), top + .7), (w, ys[e] + (.4 if e == 0 else -.4), top + .7), (0, ys[e] + (.4 if e == 0 else -.4), ez + rise - .1)]
        flat("Plaster", V, [(0, 1, 2) if e == 0 else (2, 1, 0)])


# 柱・壁の明るさ（地面近くと軒下を少し暗く）
wall_shade = lambda z: .78 + .22 * float(smooth(z, .3, 1.3)) - .24 * float(smooth(z, 3.7, 4.9))


def lattice(axis, at, out, a, b, z0, z1, pitch=.085, glow="Glass", frame=.07):
    """格子窓。axis: 0 は正面・裏（x にのびる）、1 は横の壁（y にのびる）。out は外向きの符号"""
    def bx(m, p, q, z, w, t0, t1, col):
        lo, hi = sorted((at + out * t0, at + out * t1))
        if axis == 0:
            box(m, p, q, lo, hi, z, w, col)
        else:
            box(m, lo, hi, p, q, z, w, col)
    bx(glow, a, b, z0, z1, 0, .02, (1, 1, 1))
    for p, q in ((a - frame, a), (b, b + frame)):
        bx("Wood", p, q, z0 - frame, z1 + frame, 0, .1, (.78, .73, .68))
    for p, q in ((z0 - frame, z0), (z1, z1 + frame)):
        bx("Wood", a, b, p, q, 0, .12, (.78, .73, .68))
    if pitch:
        n = max(1, round((b - a) / pitch))
        for i in range(1, n):
            x = a + (b - a) * i / n
            bx("Wood", x - .016, x + .016, z0, z1, .022, .05, (.9, .84, .77))
        m = max(2, round((z1 - z0) / .55))
        for i in range(1, m):
            z = z0 + (z1 - z0) * i / m
            bx("Wood", a, b, z - .014, z + .014, .025, .055, (.8, .75, .7))


def body():
    # 基礎と壁
    box("Concrete", -BX - .1, BX + .1, BY0 - .1, BY1 + .1, 0, .34, (.92, .92, .92), tile=2)
    t = .16
    sides = [(0, BY0, -1, -BX, BX), (0, BY1, 1, -BX, BX), (1, -BX, -1, BY0, BY1), (1, BX, 1, BY0, BY1)]
    for ax, at, out, a, b in sides:
        lo, hi = sorted((at, at - out * t))
        for z0, z1, m, tl in ((.34, 1.35, "Tile", 1.0), (1.35, 5.36, "Plaster", 3.0)):
            sh = wall_shade
            (box(m, a, b, lo, hi, z0, z1, shade=sh, seg=5 if m == "Plaster" else 2, tile=tl, grain=2) if ax == 0
             else box(m, lo, hi, a, b, z0, z1, shade=sh, seg=5 if m == "Plaster" else 2, tile=tl, grain=2))
        # 柱と横木
        n = 6
        posts = np.linspace(a, b, n + 1) if ax else A([-5, -3.72, -2.3, 2.3, 3.72, 5])
        for p in posts:
            q0, q1 = sorted((at + out * .05, at - out * .08))
            args = (p - .085, p + .085, q0, q1) if ax == 0 else (q0, q1, p - .085, p + .085)
            box("Wood", *args, .3, 5.36, (.78, .72, .66), shade=wall_shade, seg=3, bevel=.012)
        for z, h in ((1.35, .13), (3.02, .15), (4.55, .16)):
            q0, q1 = sorted((at + out * .045, at - out * .02))
            args = (a, b, q0, q1) if ax == 0 else (q0, q1, a, b)
            box("Wood", *args, z - h / 2, z + h / 2, (.74, .68, .62))
        # 窓
        if ax:
            for i, (p, q) in enumerate(zip(posts[:-1], posts[1:])):
                lattice(1, at, out, p + .3, q - .3, 3.42, 4.18, .15)  # 高窓（湯気と光）
                if i in (0, 1):
                    lattice(1, at, out, p + .32, q - .32, 1.72, 2.72, .12)
        elif out < 0:
            for s in (-1, 1):
                for p, q in ((2.3, 3.72), (3.72, 5)):
                    lo_, hi_ = sorted((s * (p + .24), s * (q - .24)))
                    lattice(0, at, out, lo_, hi_, 1.66, 2.76)
                    lattice(0, at, out, lo_, hi_, 3.44, 4.16, .15)
        else:
            for p in (-3.6, -1.4, 1.4, 3.6):
                lattice(0, at, out, p - .6, p + .6, 3.42, 4.18, .15)
    # 軒下の桁
    for s in (-1, 1):
        beam("Wood", (s * (BX + .1), BY0 - .3, 5.08), (s * (BX + .1), BY1 + .3, 5.08), .2, .26, (.8, .74, .68))
    for y in (BY0 - .1, BY1 + .1):
        beam("Wood", (-BX - .3, y, 5.08), (BX + .3, y, 5.08), .2, .26, (.8, .74, .68))


PY0, PY1, PH = -7.35, -4.62, 2.62  # 玄関の屋根（手前・奥・半分の幅）


def kara(x):
    """唐破風の曲線"""
    u = min(1.0, abs(x) / PH)
    return 3.12 + 1.02 * (.5 + .5 * math.cos(math.pi * u)) ** 1.05 + .10 * float(smooth(u, .8, 1)) - .06 * u


def porch():
    box("Stone", -2.75, 2.75, PY0 + .1, BY0, 0, .16, (1, 1, 1), tile=1.2)
    box("Stone", -2.25, 2.25, PY0 + .55, BY0, .16, .31, (1.06, 1.06, 1.06), tile=1.2)
    for s in (-1, 1):
        x = s * 2.02
        box("Stone", x - .21, x + .21, -6.93 - .21, -6.93 + .21, .31, .52, (1.1, 1.1, 1.1), bevel=.04)
        box("Wood", x - .125, x + .125, -6.93 - .125, -6.93 + .125, .52, 3.12, (.95, .88, .8), bevel=.025)
        box("Brass", x - .132, x + .132, -6.93 - .132, -6.93 + .132, .52, .66, bevel=.028)
        beam("Wood", (x, -6.93, 2.98), (x, BY0, 2.98), .16, .24, (.86, .8, .73))
        for y in (-6.93,):  # 斗と肘木
            box("Wood", x - .19, x + .19, y - .19, y + .19, 3.12, 3.24, (1, .93, .85), bevel=.03)
            box("Wood", x - .42, x + .42, y - .07, y + .07, 3.0, 3.12, (.9, .84, .77))
    # 虹梁（少し反った梁）と蟇股
    xs = np.linspace(-2.45, 2.45, 13)
    pts = [A([x, -6.93, 2.72 + .11 * (1 - (x / 2.45) ** 2)]) for x in xs]
    for a, b in zip(pts[:-1], pts[1:]):
        beam("Wood", a, b, .17, .3, (.95, .88, .8))
    prof = [(-.62, 0), (-.5, .16), (-.3, .2), (-.2, .42), (.2, .42), (.3, .2), (.5, .16), (.62, 0), (.36, 0), (.2, .13), (-.2, .13), (-.36, 0)]
    n = len(prof)
    V = [(a, -7.02, 2.98 + b) for a, b in prof] + [(a, -6.86, 2.98 + b) for a, b in prof]
    quads = [(0, 1, 10, 11), (1, 2, 10), (2, 3, 10), (3, 4, 9, 10), (4, 5, 9), (5, 6, 9), (6, 7, 8, 9)]
    F = [q for q in quads] + [tuple(n + i for i in q[::-1]) for q in quads] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    F = [f[::-1] for f in F]
    flat("Wood", V, F, col=(1.05, .96, .87))
    # 奥のかべ板（虹梁の上）
    xs = np.linspace(-PH + .25, PH - .25, 25)
    V = [(x, -6.9, kara(x) - .1) for x in xs] + [(x, -6.9, 2.86) for x in xs]
    flat("Plaster", V, [(i, 25 + i, 26 + i, i + 1) for i in range(24)], col=(.9, .9, .9))

    # 銅板の屋根
    xs = np.linspace(-PH, PH, 41)
    arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(xs), np.diff([kara(x) for x in xs])))])
    ys = np.linspace(PY0, PY1, 6)
    P = [[(x, y, kara(x) + .16) for y in ys] for x in xs]
    UV = [[(y / 1.5, a / 1.5) for y in ys] for a in arc]
    grid("Copper", P, UV, flip=True)
    grid("Wood", A(P) - UP * .15, UV, col=(.72, .67, .61))
    for i in range(40):
        a, b = A(P[i][0]), A(P[i + 1][0])
        flat("Copper", [a, b, b - UP * .15, a - UP * .15], [(0, 3, 2, 1)], [(0, 0), (.1, 0), (.1, .1), (0, .1)], (.85, .85, .85))
        for w, t, y, o, c in ((.27, .08, PY0 + .10, .0, (.95, .88, .8)), (.07, .12, PY0 + .09, .02, (.72, .66, .6))):
            beam("Wood", A([xs[i], y, kara(xs[i]) - w / 2 + o]), A([xs[i + 1], y, kara(xs[i + 1]) - w / 2 + o]), t, w, c)
    for s in (-1, 1):
        x = s * PH
        beam("Copper", (x, PY0, kara(PH) + .08), (x, PY1, kara(PH) + .08), .04, .17, (.85, .85, .85))
        box("Brass", x - .05 if s < 0 else x - .17, x + .17 if s < 0 else x + .05, PY0 + .035, PY0 + .15, kara(PH) - .27, kara(PH) + .02)
        for y in np.linspace(PY0 + .35, PY1 - .15, 10):  # 化粧たる木
            q = [A([s * x_, y, kara(x_) - .045]) for x_ in np.linspace(PH - .1, 1.2, 5)]
            for a, b in zip(q[:-1], q[1:]):
                beam("Wood", a, b, .06, .08, (.9, .83, .76))
    top = kara(0) + .16
    beam("Copper", (0, PY0 + .06, top + .06), (0, PY1 + .2, top + .06), .26, .16, (.9, .9, .9))
    pipe("Copper", [(0, PY0 + .02, top + .17), (0, PY1 + .2, top + .17)], .085, 10, (.95, .95, .95))
    prof = [(-.34, -.06), (-.38, .1), (-.2, .24), (-.14, .42), (0, .5), (.14, .42), (.2, .24), (.38, .1), (.34, -.06)]
    n = len(prof)
    V = [(a, PY0 - .03, top + b) for a, b in prof] + [(a, PY0 + .08, top + b) for a, b in prof]
    F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    flat("Copper", V, F, [(p[0], p[2]) for p in V], (.8, .8, .8))
    pipe("Brass", [(0, PY0 - .03, top + .17), (0, PY0 - .07, top + .17)], .1, 14)
    # 兎毛通（唐破風の中央の飾り）
    prof = [(0, .05), (.3, .0), (.62, .03), (.5, -.12), (.26, -.16), (.16, -.3), (0, -.4)]
    prof += [(-a, b) for a, b in prof[-2:0:-1]]
    n, z = len(prof), kara(0) - .25
    V = [(a, PY0 + .03, z + b) for a, b in prof] + [(a, PY0 + .1, z + b) for a, b in prof]
    c = n  # 中心から扇形に張る
    V += [(0, PY0 + .03, z - .1)]
    F = [(2 * n, (i + 1) % n, i) for i in range(n)] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    flat("Wood", V, F, col=(1.1, 1, .9))

    # 看板「松の湯」
    y = -6.99
    box("Sign", -1.0, 1.0, -7.12, -7.06, 2.28 + .34, 2.28 + .84, (1, 1, 1))
    for q in ((-1.05, 1.05, 2.58, 2.63), (-1.05, 1.05, 3.11, 3.16), (-1.05, -1.0, 2.58, 3.16), (1.0, 1.05, 2.58, 3.16)):
        box("Brass", q[0], q[1], -7.14, -7.05, q[2], q[3])
    text("Brass", "松の湯", .47, lambda a, b, c_: (a, -7.125 - c_, 2.87 + b), depth=.03)

    # 入口：2組の引き戸、男湯・女湯ののれん
    yb = BY0
    box("Dark", -2.2, 2.2, yb - .02, yb, .31, 2.62)
    for a, b in ((-2.16, -.2), (.2, 2.16)):
        for i in range(2):
            p = a + (b - a) * i / 2
            q = p + (b - a) / 2
            lattice(0, yb - .02 - .045 * i, -1, p + .07, q - .07, 1.05, 2.3, .1, frame=.06)
            box("Wood", p + .01, q - .01, yb - .09 - .045 * i, yb - .03 - .045 * i, .31, .99, (.85, .79, .72))
    box("Wood", -2.3, 2.3, yb - .16, yb - .0, 2.36, 2.58, (.85, .79, .72))
    box("Wood", -.2, .2, yb - .16, yb, .31, 2.58, (.92, .85, .78), bevel=.02)
    for s, m, t in ((-1, "NorenRed", "女"), (1, "NorenBlue", "男")):
        noren(s * 1.18, 1.86, yb - .24, 2.36, .98, m, t, 3)
    # 正面の大のれん
    noren(0, 3.55, -6.93, 2.56, .66, "NorenBlue", "ゆ", 5)
    # 下駄箱（玄関の両わき）
    for s in (-1, 1):
        x0, x1 = sorted((s * 1.98, s * 1.62))
        box("Wood", x0, x1, -6.45, -4.95, .31, 1.95, (.7, .64, .58))
        xf = s * 1.62
        for i in range(6):
            for j in range(6):
                a, z = -6.41 + i * .24, .38 + j * .255
                lo, hi = sorted((xf, xf - s * .022))
                box("Wood", lo, hi, a, a + .215, z, z + .23, A([1.15, 1.02, .88]) * (.92 + .16 * ((i * 7 + j * 5) % 5) / 5))
                lo, hi = sorted((xf - s * .022, xf - s * .04))
                box("Plaster", lo, hi, a + .08, a + .135, z + .11, z + .19)  # 木札の鍵
        box("Wood", x0 - .02, x1 + .02, -6.49, -4.91, 1.95, 2.0, (.95, .87, .79))
    # 天井の丸い電灯
    pipe("Brass", [(0, -5.8, 3.95), (0, -5.8, 3.5)], .012, 6)
    for k in range(6):
        pass
    ball("Lamp", (0, -5.8, 3.36), .17)


def ball(m, c, r, sq=1):
    n, k = 14, 9
    P = [[A(c) + A([math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b) * sq]) * r for a in np.linspace(0, math.tau, n + 1)] for b in np.linspace(.001, math.pi - .001, k)]
    V = A(P).reshape(-1, 3)
    geo(m).add(V, [(i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1) for i in range(k - 1) for j in range(n)], None, (1, 1, 1), unit(V - c))


def noren(cx, w, y, z, h, m, ch, parts):
    """のれん。布のゆれをつけ、文字も同じ曲面にのせる"""
    pipe("Wood", [(cx - w / 2 - .1, y, z), (cx + w / 2 + .1, y, z)], .022, 8, (.8, .72, .6))
    dep = lambda x, t: .045 * math.sin((x - cx) * 7.5 + cx) * t + .05 * t * t
    pw = w / parts
    for i in range(parts):
        a, b = cx - w / 2 + i * pw + .012, cx - w / 2 + (i + 1) * pw - .012
        xs, ts = np.linspace(a, b, 7), np.linspace(0, 1, 7)
        P = A([[(x, y - dep(x, t), z - .0 - h * t) for x in xs] for t in ts])
        UV = [[(x, t * h) for x in xs] for t in ts]
        shade = A([[[.8 + .2 * math.cos((x - cx) * 7.5 + cx + .6)] * 3 for x in xs] for t in ts])
        grid(m, P, UV, shade, flip=True)
        grid(m, P + A([0, .004, 0]), UV, shade * .7)
    s = h * .86
    text("Cloth", ch, s, lambda x, y_, c: (cx + x, y - dep(cx + x, np.clip(.52 - y_ / h, 0, 1)) - .006 - c * .1, z - h * .52 + y_), depth=.01, font=1)


def chimney():
    cx, cy, H = 3.1, 7.75, 19.5
    box("Concrete", cx - .95, cx + .95, cy - .95, cy + .75, 0, 1.3, (.85, .85, .85), tile=2)
    zs = np.linspace(1.3, H, 14)
    R = lambda z: .66 - .22 * (z - 1.3) / (H - 1.3)
    pipe("Concrete", [(cx, cy, z) for z in zs], [R(z) for z in zs], 24, A([np.full(3, .82 + .18 * (z / H) - .45 * float(smooth(z, H - 2.4, H))) for z in zs]), (2, 3), cap=False)
    pipe("Dark", [(cx, cy, H - .02), (cx, cy, H - .01)], .36, 20)
    for z in (4.5, 7.5, 10.5, 17.2, 19.0):
        pipe("Metal", [(cx, cy, z - .05), (cx, cy, z + .05)], R(z) + .02, 24, (.8, .8, .8))
    pipe("Concrete", [(cx, cy, H - .28), (cx, cy, H)], R(H) + .07, 24, (.6, .6, .6))
    for i in range(int((H - 3) / .42)):  # はしご
        z = 2.2 + i * .42
        a = [(cx + dx, cy + R(z) + dy, z) for dx, dy in ((-.17, -.03), (-.17, .12), (.17, .12), (.17, -.03))]
        for p, q in zip(a[:-1], a[1:]):
            beam("Metal", p, q, .022, .022)
    pipe("Metal", [(cx - .3, cy, H - .2), (cx - .3, cy, H + 1.3)], .014, 5)

    def wrap(z0):
        def f(x, y, c):
            z = z0 + y
            a = x / R(z)
            r = R(z) + .012 + c
            return (cx + r * math.sin(a), cy - r * math.cos(a), z)
        return f
    for ch, z in (("松", 15.9), ("の", 14.55), ("湯", 13.2)):
        text("Letter", ch, 1.12, wrap(z), depth=.02, font=1)


def yard():
    """裏のかまど小屋・まき・水槽、表のこもの"""
    x0, x1, y0, y1 = -1.6, 2.0, BY1, 8.25
    box("Wood", x0, x1, y0, y1, 0, 2.35, (.72, .67, .62), shade=lambda z: .7 + .3 * float(smooth(z, 0, .8)), seg=3, grain=2)
    for x in np.arange(x0, x1 + .01, .3):
        box("Wood", x - .02, x + .02, y1, y1 + .025, 0, 2.35, (.6, .56, .52))
    xs = np.linspace(x0 - .2, x1 + .2, 121)
    P = [[(x, y, z + .022 * math.sin(x * math.tau / .15)) for x in xs] for y, z in ((y1 + .35, 2.4), (y0, 3.0))]
    grid("Metal", P, [[(x, y) for x in xs] for y in (0, 1)], (.62, .48, .40), flip=True)
    grid("Metal", A(P) - UP * .02, [[(x, y) for x in xs] for y in (0, 1)], (.4, .33, .3))
    box("Dark", -.2, .9, y1, y1 + .03, 0, 1.9)
    # まき
    r = np.random.default_rng(3)
    for i in range(12):
        for j in range(7 - (i % 3 == 0)):
            x, z = -4.4 + i * .205 + (j % 2) * .1, .1 + j * .175
            c = A([1.1, .92, .72]) * r.uniform(.75, 1.1)
            y = 6.85 + r.uniform(-.05, .05)
            pipe("Wood", [(x, y, z), (x, y + .62, z)], r.uniform(.078, .1), 7, c)
    for x in (-4.6, -1.95):
        box("Metal", x - .03, x + .03, 6.9, 7.4, 0, 1.45, (.5, .42, .38))
    # 表：縁台・あんどん・かさ立て・植木ばち
    for i in range(4):
        box("Wood", -4.65, -3.05, -5.62 + i * .105, -5.62 + i * .105 + .09, .42, .455, (1.15, 1.03, .9))
    for x in (-4.45, -3.3):
        for y in (-5.57, -5.27):
            box("Wood", x, x + .06, y, y + .06, 0, .42, (.85, .78, .7))
    x, y = 3.0, -6.55  # 置きあんどん
    box("Wood", x - .23, x + .23, y - .23, y + .23, 0, .09, (.7, .64, .58))
    box("Lamp", x - .175, x + .175, y - .175, y + .175, .14, 1.12)
    for a in (-1, 1):
        for b in (-1, 1):
            box("Wood", x + a * .19 - .02, x + a * .19 + .02, y + b * .19 - .02, y + b * .19 + .02, .09, 1.2, (.6, .55, .5))
    box("Wood", x - .24, x + .24, y - .24, y + .24, 1.16, 1.22, (.7, .64, .58))
    text("Ink", "ゆ", .3, lambda a, b, c: (x + a, y - .18 - c, .66 + b), depth=.008)
    for px, py, s in ((3.55, -5.35, 1.0), (4.15, -5.3, .8), (4.65, -5.4, 1.1)):  # 植木ばち
        pipe("Pot", [(px, py, 0), (px, py, .26 * s), (px, py, .3 * s), (px, py, .31 * s)], [.12 * s, .17 * s, .19 * s, .16 * s], 12, cap=True)
        for k in range(26):
            a, l = k * 2.4, (.24 + .16 * ((k * .618) % 1)) * s
            o = A([math.cos(a), math.sin(a), 0])
            q = A([px, py, .28 * s])
            bp.leaf(geo("Leaf"), q + o * .03, o * (.25 + .75 * ((k * .37) % 1)) + UP * 1.0, o * -.4 + UP * .4, l, .055 * s, (.10, .22, .06), (.2, .34, .1), fold=.2, curl=.35, nu=3, nv=4)


# ---------------------------------------------------------------- 書き出し
def plain(name, col, rough=.7, metal=0.0, glow=None, power=0):
    m = bp.material(name, rough=rough)
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    vc = next(n for n in nt.nodes if n.type == "VERTEX_COLOR")
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs["Factor"].default_value = 1
    ci = [s for s in mix.inputs if s.type == "RGBA"]
    ci[0].default_value = (*col, 1)
    nt.links.new(vc.outputs[0], ci[1])
    nt.links.new(next(s for s in mix.outputs if s.type == "RGBA"), p.inputs["Base Color"])
    p.inputs["Metallic"].default_value = metal
    if glow:
        p.inputs["Emission Color"].default_value = (*glow, 1)
        p.inputs["Emission Strength"].default_value = power
    m.use_backface_culling = name != "Leaf"
    return m


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    textures()
    main_roof(); yuge_nuki(); body(); porch(); chimney(); yard()
    T = lambda n, tex, rough, nor=True: bp.material("Sento_" + n, f"sento_{tex}.jpg", f"sento_{tex}_n.jpg" if nor else None, rough=rough, solid=True)
    mats = {
        "Kawara": T("Kawara", "kawara", .5), "Copper": T("Copper", "copper", .6), "Wood": T("Wood", "wood", .75), "Tile": T("Tile", "tile", .3),
        "Plaster": T("Plaster", "plaster", .9, False), "Concrete": T("Concrete", "concrete", .9, False), "Stone": T("Stone", "concrete", .85, False),
        "KawaraPlain": plain("Sento_KawaraPlain", (.07, .073, .08), .55), "Brass": plain("Sento_Brass", (.62, .43, .16), .38, .85),
        "Glass": plain("Sento_Glass", (.78, .76, .66), .35, 0, (1, .78, .45), .35), "Lamp": plain("Sento_Lamp", (.95, .88, .72), .6, 0, (1, .74, .4), .9),
        "NorenBlue": plain("Sento_NorenBlue", (.016, .036, .12), .95), "NorenRed": plain("Sento_NorenRed", (.32, .03, .03), .95), "Cloth": plain("Sento_Cloth", (.86, .84, .78), .95),
        "Sign": plain("Sento_Sign", (.05, .03, .02), .5), "Dark": plain("Sento_Dark", (.025, .022, .02), .9), "Metal": plain("Sento_Metal", (.32, .33, .34), .55, .4),
        "Letter": plain("Sento_Letter", (.05, .055, .065), .8), "Ink": plain("Sento_Ink", (.03, .03, .035), .8), "Pot": plain("Sento_Pot", (.30, .13, .07), .7), "Leaf": plain("Leaf", (1, 1, 1), .8),
    }
    objs = [g.obj("Sento_" + k, mats[k]) for k, g in G.items()]
    path = os.path.join(ROOT, "city", "models", "city_public_bath.glb")
    bp.export(objs, path)
    for o in objs:
        print(f"[SENTO] {o.name:22} tris {sum(len(p.vertices) - 2 for p in o.data.polygons)}")
    print(f"[SENTO] 合計 {sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)}  {os.path.getsize(path) / 1e6:.2f} MB")
    for im in bpy.data.images:
        if im.source == "FILE":
            im.pack()
    bpy.context.preferences.filepaths.save_version = 0
    bp.save_blend(os.path.join(HERE, "public_bath.blend"))


if __name__ == "__main__":
    main()
