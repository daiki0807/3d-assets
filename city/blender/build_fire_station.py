"""「さくら消防署」を作る（Blender 5.x）。白いタイル張りの2階建て・火の見の塔・消防車の入った車庫。

使い方: blender --background --python city/blender/build_fire_station.py
正面は glTF の +Z（Blender の -Y）。単位は m。形を作る道具は build_sento.py と共用する。
"""
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_sento as k  # noqa: E402
import realism as rl  # noqa: E402
from build_sento import A, UP, beam, bp, disc, fbm, flat, normal_from, pipe, ramp, smooth, text, unit  # noqa: E402

# ---------------------------------------------------------------- 寸法
X0, X1, DEP = -8.0, 8.0, 10.0  # 建物の幅と奥行き（正面の壁は y=0）
GX = 2.2  # 車庫と事務所の境
F1, TOP = 4.35, 7.95  # 2階の床、屋上
BAYS = ((-7.45, -3.25), (-2.45, 1.75))  # 車庫の間口（左はシャッターが閉じている）
BH = 3.75  # 間口の高さ
DOOR = (2.95, 5.05)  # 玄関
TX, TY, TR, TH = 6.05, 6.4, 1.6, 13.4  # 塔の中心・幅の半分・見張り台の床の高さ
FRONT = -5.0
W = (1, 1, 1)


def textures():
    r = np.random.default_rng(33)
    n = 1024
    gy, gx = np.meshgrid(np.arange(n) / n, np.arange(n) / n, indexing="ij")
    line = lambda d, w: np.exp(-(d / w) ** 2)
    fine, mid, big = fbm(r, n, 300, 300), fbm(r, n, 60, 60), fbm(r, n, 5, 5)
    stain = fbm(r, n, 45, 2.2)
    # 二丁掛タイル（2m に横8枚・縦30段）。1枚ごとに色・つや・わずかな傾きを変える
    row = np.floor(gy * 30)
    q = gx * 8 + (row % 2) * .5
    iu, u, v = (np.floor(q) % 8).astype(int), q % 1, (gy * 30) % 1
    pick = lambda lo, hi: r.uniform(lo, hi, (30, 8))[row.astype(int), iu]
    eu, ev = np.minimum(u, 1 - u) * .25, np.minimum(v, 1 - v) * .0667  # 目地までの距離(m)
    wob = (fbm(r, n, 130, 130) - .5) * .0022
    e = np.minimum(eu, ev) + wob
    tile = smooth(e, .0026, .0044)
    c = ramp(pick(0, 1), [(0, (.745, .715, .655)), (.2, (.80, .775, .72)), (.7, (.835, .815, .765)), (1, (.875, .86, .82))])
    c = c * (.95 + .07 * fine[..., None]) * (.95 + .07 * mid[..., None]) * (.96 + .05 * stain[..., None])
    c *= (1 - .16 * (1 - smooth(e, .005, .013)))[..., None]
    joint = ramp(.6 * mid + .4 * stain, [(.1, (.46, .445, .415)), (.6, (.56, .545, .515)), (.95, (.63, .615, .585))])
    bp.save("fire_tile", joint * (1 - tile[..., None]) + c * tile[..., None])
    nn = normal_from(smooth(e, .002, .010) * .9 + fine * .05 + mid * .06, 2.6) * 2 - 1
    nn[..., 0] += pick(-.035, .035) * tile
    nn[..., 1] += pick(-.05, .05) * tile
    bp.save("fire_tile_n", unit(nn) * .5 + .5, data=True)
    rl.save_orm("fire_tile_r", np.where(tile > .5, .26 + pick(0, .14) + .22 * smooth(stain, .5, 1) + .10 * fine, .95))
    # 吹き付け塗装のコンクリート壁（粒・雨すじ・細いひび）
    lump = smooth(fbm(r, n, 85, 85), .35, .85)
    a = fbm(r, n, 9, 9)
    crack = line(a - .5, .0022) * smooth(big, .55, .75)
    c = ramp(.45 * stain + .35 * big + .2 * mid, [(.1, (.66, .645, .61)), (.45, (.755, .745, .715)), (.85, (.82, .81, .785))])
    c = c * (.94 + .07 * lump[..., None]) * (1 - .35 * crack[..., None])
    bp.save("fire_wall", c)
    bp.save("fire_wall_n", normal_from(lump * .5 + fine * .12 - crack, 2.4), data=True)
    # 土間コンクリート（3m。ごま粒・しみ・ひび・目地）
    j = np.maximum(line(np.minimum(gx, 1 - gx), .0022), line(np.minimum(gy, 1 - gy), .0022))
    a = fbm(r, n, 6, 6)
    crack = line(a - .47, .0013) * smooth(fbm(r, n, 3, 3), .5, .7)
    wet = smooth(fbm(r, n, 7, 7), .62, .9)
    c = ramp(.4 * big + .3 * mid + .3 * fbm(r, n, 18, 18), [(.1, (.46, .45, .43)), (.5, (.54, .53, .51)), (.9, (.61, .60, .58))])
    c *= (.86 + .20 * fine)[..., None]
    c *= (1 - .16 * wet)[..., None]
    c = np.where((r.random((n, n)) > .985)[..., None], c * .72, c)
    c *= (1 - .75 * j)[..., None] * (1 - .6 * crack)[..., None]
    bp.save("fire_floor", c)
    bp.save("fire_floor_n", normal_from(fine * .22 + mid * .12 - j * 1.4 - crack * .8, 1.6), data=True)
    rl.save_orm("fire_floor_r", np.clip(.92 - .34 * wet - .10 * big + .06 * fine, .3, 1))
    # 塗装した鉄板（色は頂点の色。ここは白に近いムラと、ほこり・すり傷）
    scr = np.zeros((n, n))
    for _ in range(90):
        x, y, L, t = r.integers(0, n), r.integers(0, n), r.integers(20, 160), r.uniform(0, math.pi)
        o = np.arange(L)
        scr[(y + o * math.sin(t)).astype(int) % n, (x + o * math.cos(t)).astype(int) % n] = r.uniform(.3, 1)
    dust = .5 * stain + .3 * big + .2 * mid
    half = lambda im: im.reshape(n // 2, 2, n // 2, 2, 3).mean((1, 3))
    bp.save("fire_coat", half(np.dstack([.86 + .12 * dust + .05 * scr, .85 + .13 * dust + .07 * scr, .83 + .15 * dust + .09 * scr])))
    bp.save("fire_coat_n", half(normal_from(fbm(r, n, 75, 75) * .10 + fbm(r, n, 4, 4) * 1.2, 1.0)), data=True)
    rl.save_orm("fire_coat_r", np.clip(.30 + .30 * dust + .12 * fine + .2 * scr, 0, 1))
    # アルミ・ステンレス（ヘアラインと手あか）
    hair = fbm(r, n, 3, 420)
    bp.save("fire_metal", half(np.dstack([.80 + .12 * hair + .08 * dust] * 3)))
    rl.save_orm("fire_metal_r", np.clip(.27 + .16 * hair + .20 * dust, 0, 1), 1.0)
    window_texture(r)
    grime_texture(r)


def window_texture(r):
    """ガラスの奥に見える部屋。2×2 に4種類（ブラインド少し・ブラインド多め・事務室・玄関ホール）"""
    n = 512
    y, x = np.meshgrid(np.arange(n) / n, np.arange(n) / n, indexing="ij")  # y は下から上
    out = np.zeros((2 * n, 2 * n, 3))
    def rect(im, a, b, c, d, col, soft=.004):
        m = smooth(x, a - soft, a + soft) * (1 - smooth(x, b - soft, b + soft)) * smooth(y, c - soft, c + soft) * (1 - smooth(y, d - soft, d + soft))
        im[:] = im * (1 - m[..., None]) + A(col) * m[..., None]
    for t in range(4):
        im = np.ones((n, n, 3)) * A([.20, .20, .185]) * (.65 + .5 * y[..., None])  # 奥の壁
        ceil = y > .70 + .10 * abs(x - .5) * 2
        im = np.where(ceil[..., None], A([.30, .30, .285]) * (.75 + .5 * (y[..., None] - .7)), im)
        for cx in (.30, .70):  # 奥へのびる蛍光灯
            d = (y - .72) / .28
            w = abs(x - (.5 + (cx - .5) * (.55 + .7 * d)))
            im = np.where(((w < .012 + .028 * d) & (d > .06) & (d < .9))[..., None], A([.95, .94, .86]), im)
        if t == 3:
            rect(im, .0, 1, .0, .16, (.24, .22, .19))
            rect(im, .16, .62, .10, .42, (.33, .24, .15)), rect(im, .14, .64, .41, .44, (.46, .40, .31))
            rect(im, .70, .90, .14, .62, (.13, .15, .15)), rect(im, .20, .44, .50, .64, (.42, .43, .40)), rect(im, .50, .60, .48, .66, (.45, .10, .08))
        else:
            for i in range(5):
                a = r.uniform(-.05, .9)
                rect(im, a, a + r.uniform(.10, .22), 0, r.uniform(.22, .52), A([.17, .175, .17]) * r.uniform(.6, 1.7))
            rect(im, 0, 1, 0, .17, (.10, .095, .085))
            for i in range(4):
                a = r.uniform(.02, .85)
                rect(im, a, a + .10, .15, r.uniform(.24, .30), (.045, .05, .055))
        im *= (.80 + .35 * fbm(r, n, 6, 6))[..., None]
        low = {0: .66, 1: .24, 2: 1.01, 3: 1.01}[t]
        tilt = low + .012 * (x - .5)
        s = (y * 46) % 1
        slat = (.40 + .30 * smooth(s, .05, .85)) * (.93 + .12 * r.random(60)[(y * 46).astype(int)])
        bl = np.dstack([slat, slat * .985, slat * .93])
        for cx in (.15, .5, .85):
            bl *= (1 - .35 * np.exp(-((x - cx) / .004) ** 2))[..., None]
        im = np.where((y > tilt)[..., None], np.where((s < .10)[..., None], im * .5, bl), im)
        rect(im, 0, 1, low - .018, low + .004, (.50, .49, .46)) if low < 1 else None
        a, b = divmod(t, 2)
        out[a * n:(a + 1) * n, b * n:(b + 1) * n] = im
    bp.save("fire_window", out)


def grime_texture(r):
    """汚れの層（透ける画像）。上半分＝雨だれ、その下＝泥はね、一番下＝油じみ・タイヤのあと・さびだれ・すす"""
    n = 1024
    al, col = np.zeros((n, n)), np.ones((n, n, 3)) * A([.17, .145, .115])
    s, wide = fbm(r, n, 170, 1.6), fbm(r, n, 14, 1.0)
    L = .18 + .82 * fbm(r, n, 60, .01)[0] ** 1.6
    t = 1 - np.arange(512)[:, None] / 512  # 0 が上
    t = np.repeat(1 - np.arange(512)[:, None] / 511, n, 1)
    a = (.25 * wide[:512] + .75 * smooth(s[:512], .45, 1)) * (1 - smooth(t, L * .25, L)) ** 1.3 * (1 - smooth(t, .8, .97))
    al[512:] = .34 * a
    t = np.repeat(np.arange(256)[:, None] / 255, n, 1)
    b = fbm(r, n, 40, 40)[:256] * .5 + fbm(r, n, 8, 8)[:256] * .5
    al[256:512] = .42 * np.clip(np.exp(-t * 5) * 1.0 + .30 * smooth(b, .4, 1) * np.exp(-t * 3), 0, 1) * (1 - smooth(t, .75, .95)) * (.55 + .5 * b)
    y, x = np.meshgrid(np.linspace(-1, 1, 256), np.linspace(-1, 1, 256), indexing="ij")
    w = fbm(r, 256, 5, 5) - .5
    d = np.hypot(x, y) + w * .7
    al[:256, :256] = (.30 * (1 - smooth(d, .25, .62)) + .14 * (1 - smooth(d, .5, .85))) * (1 - smooth(np.hypot(x, y), .8, .97))
    col[:256, :256] = (.06, .055, .05)
    tread = .55 + .45 * (np.sin(y * 70 + abs(x) * 9) > -.2)
    al[:256, 256:512] = .30 * (1 - smooth(abs(x), .45, .75)) * tread * (.35 + .8 * fbm(r, 256, 9, 3)) * (1 - smooth(abs(y), .7, .97))
    col[:256, 256:512] = (.07, .07, .07)
    dw = 1 - (y + 1) / 2
    al[:256, 512:768] = .45 * np.exp(-(x / (.12 + .22 * dw)) ** 2) * (1 - smooth(dw, .25, .95)) * (.3 + .9 * smooth(fbm(r, 256, 40, 1.2), .3, .9))
    col[:256, 512:768] = (.30, .17, .085)
    al[:256, 768:] = .6 * (1 - smooth(d, .0, .9)) * (1 - smooth(np.hypot(x, y), .7, .97))
    col[:256, 768:] = (.05, .05, .05)
    bp.save("fire_grime", col, np.clip(al, 0, 1), fmt="PNG")
    # すり減った路面の線（色は頂点の色）
    m = 512
    worn = smooth(.55 * fbm(r, m, 60, 60) + .45 * fbm(r, m, 9, 9), .20, .42)
    bp.save("fire_worn", (.80 + .2 * fbm(r, m, 90, 90))[..., None] * A([.93, .72, .20]), .30 + .65 * worn, fmt="PNG")


# ---------------------------------------------------------------- 道具
def put(axis, at, out):
    """壁にはり付ける箱。axis 0 は正面・裏、1 は横の壁。t0→t1 は壁からの出"""
    def f(m, a, b, z0, z1, t0, t1, col=W, **kw):
        lo, hi = sorted((at + out * t0, at + out * t1))
        box(m, *((a, b, lo, hi) if axis == 0 else (lo, hi, a, b)), z0, z1, col, **kw)
    return f


def box(m, x0, x1, y0, y1, z0, z1, col=W, bevel=None, tile=1.0, **kw):
    """箱。5cm より厚いものは、角を細く面取りする"""
    t = min(x1 - x0, y1 - y0, z1 - z0)
    if bevel is None:
        bevel = min(.010, t * .16) if t >= .075 and m not in ("Inner", "Floor", "GFloor") else 0
    if bevel:
        rl.cbox(m, x0, x1, y0, y1, z0, z1, col, bevel, tile)
    else:
        k.box(m, x0, x1, y0, y1, z0, z1, col, tile=tile, **kw)


def on(axis, at, out):
    """壁の上の位置（横 u、高さ z、壁からの出 o）を座標にする"""
    return lambda u, z, o=0: (u, at + out * o, z) if axis == 0 else (at + out * o, u, z)


def nrm(axis, out):
    return (0, out, 0) if axis == 0 else (out, 0, 0)


def face(m, pts, out, uv, col=W):
    V = A(pts, float)
    f = tuple(range(len(V)))
    if np.dot(np.cross(V[1] - V[0], V[2] - V[0]), out) < 0:
        f = f[::-1]
    flat(m, V, [f], uv=uv, col=col)


def wall(m, axis, at, out, a, b, z0, z1, holes=(), depth=.12, uv=2.0):
    """穴のあいた壁。holes[(a, b, z0, z1, 奥行き)] の内側に、奥へ入る面もつける"""
    P = on(axis, at, out)
    us = sorted({a, b} | {q for h in holes for q in h[:2] if a < q < b})
    zs = sorted({z0, z1} | {q for h in holes for q in h[2:4] if z0 < q < z1})
    for u0, u1 in zip(us[:-1], us[1:]):
        for v0, v1 in zip(zs[:-1], zs[1:]):
            c = ((u0 + u1) / 2, (v0 + v1) / 2)
            if any(h[0] < c[0] < h[1] and h[2] < c[1] < h[3] for h in holes):
                continue
            q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            face(m, [P(*i) for i in q], nrm(axis, out), [(i[0] / uv, i[1] / uv) for i in q])
    for h in holes:
        d = h[4] if len(h) > 4 else depth
        mid = A(P((h[0] + h[1]) / 2, (h[2] + h[3]) / 2, -d / 2))
        for q0, q1 in (((h[0], h[2]), (h[0], h[3])), ((h[1], h[2]), (h[1], h[3])), ((h[0], h[3]), (h[1], h[3])), ((h[0], h[2]), (h[1], h[2]))):
            V = [P(*q0), P(*q1), P(*q1, -d), P(*q0, -d)]
            side = q0[0] == q1[0]
            t0, t1 = (q0[1], q1[1]) if side else (q0[0], q1[0])
            T = [(q0[0] / uv, t0 / uv), (q0[0] / uv, t1 / uv), ((q0[0] + d) / uv, t1 / uv), ((q0[0] + d) / uv, t0 / uv)] if side else [(t0 / uv, q0[1] / uv), (t1 / uv, q0[1] / uv), (t1 / uv, (q0[1] + d) / uv), (t0 / uv, (q0[1] + d) / uv)]
            face(m, V, mid - np.mean(V, 0), T)


RND = np.random.default_rng(71)


def grime(kind, axis, at, out, a, b, z0, z1, o=.004, col=W):
    """汚れの層。kind: 雨だれ streak／泥はね splash／さびだれ rust"""
    P, du = on(axis, at, out), RND.uniform(0, 1)
    if kind == "rust":
        u0, u1, v0, v1 = .505, .745, .005, .245
    else:
        u0, u1 = du, du + (b - a) / 2.4
        v0, v1 = (.505, .995) if kind == "streak" else (.255, .495)
    face("Grime", [P(a, z0, o), P(b, z0, o), P(b, z1, o), P(a, z1, o)], nrm(axis, out), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], col)


def spot(kind, x, y, w, d, z=.03, turn=0):
    """床の汚れ。kind: 0 油じみ、1 タイヤのあと、3 すす"""
    c, s = math.cos(turn), math.sin(turn)
    q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    face("Grime", [(x + (a * w * c - b * d * s) / 2, y + (a * w * s + b * d * c) / 2, z) for a, b in q], (0, 0, 1), [((kind + .03 + .94 * (a + 1) / 2) / 4, .005 + .24 * (b + 1) / 2) for a, b in q])


HOLES = {}


def window(axis, at, out, a, b, z0, z1, n=2, var=None, dep=.13, sill=True):
    """壁に引っこんだアルミの引き違い窓。var は奥に見える部屋の種類"""
    HOLES.setdefault((axis, at), []).append((a, b, z0, z1, dep))
    P, B = on(axis, at, out), put(axis, at, out)
    var = int(RND.integers(0, 3)) if var is None else var
    i, j = divmod(var, 2)
    flip = (axis == 0) == (out > 0)
    us = (1, 0) if flip else (0, 1)
    q = [(a, z0, us[0], 0), (b, z0, us[1], 0), (b, z1, us[1], 1), (a, z1, us[0], 1)]
    face("Glass", [P(u, z, -dep + .02) for u, z, _, _ in q], nrm(axis, out), [((j + .01 + .98 * u) / 2, (i + .01 + .98 * v) / 2) for _, _, u, v in q])
    for u0, u1, v0, v1 in ((a, a + .04, z0, z1), (b - .04, b, z0, z1), (a + .04, b - .04, z0, z0 + .045), (a + .04, b - .04, z1 - .04, z1)):
        B("Alu", u0, u1, v0, v1, -dep, -.045)
    w = (b - a - .08) / n
    for i in range(n):
        p, q_, t = a + .04 + w * i - (.02 if i else 0), a + .04 + w * (i + 1) + (.02 if i < n - 1 else 0), -.085 if i % 2 else -.062
        for u0, u1, v0, v1 in ((p, p + .035, z0 + .045, z1 - .04), (q_ - .035, q_, z0 + .045, z1 - .04), (p + .035, q_ - .035, z0 + .045, z0 + .10), (p + .035, q_ - .035, z1 - .075, z1 - .04)):
            B("Alu", u0, u1, v0, v1, -dep + .015, t, (.92, .92, .92))
        for u0, u1, v0, v1 in ((p + .035, q_ - .035, z0 + .10, z0 + .108), (p + .035, q_ - .035, z1 - .083, z1 - .075)):
            B("Ink", u0, u1, v0, v1, -dep + .02, t - .008)
    if sill:
        B("Alu", a - .03, b + .03, z0 - .035, z0 + .004, -dep, .045, (.95, .95, .95))
        grime("streak", axis, at, out, a - .10, b + .10, z0 - 1.15, z0 - .02)


def quad(m, pts, col=W, out=None):
    """4点（以上）の板。out の向きに表を向ける"""
    V = A(pts, float)
    n = np.cross(V[1] - V[0], V[2] - V[0])
    f = tuple(range(len(V)))
    flat(m, V, [f if np.dot(n, out) > 0 else f[::-1]], col=col)


def emblem(c, r, nrm=(0, -1, 0)):
    """消防章：雪の結晶の形の土台に、丸い芯"""
    c, f = A(c, float), A(nrm, float)
    x = unit(np.cross(UP, f)) * -1
    pts = []
    for i in range(6):
        a = i * math.tau / 6
        for da, q in ((-.20, .56), (-.17, .86), (0, 1.0), (.17, .86), (.20, .56), (.5236, .44)):
            pts.append((math.sin(a + da) * q, math.cos(a + da) * q))
    n = len(pts)
    V = [c + (x * u + UP * v) * r + f * .05 for u, v in pts] + [c + (x * u + UP * v) * r for u, v in pts] + [c + f * .09]
    F = [(2 * n, i, (i + 1) % n) for i in range(n)] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    if np.dot(np.cross(V[0] - V[2 * n], V[1] - V[2 * n]), f) < 0:
        F = [q[::-1] for q in F]
    flat("Gold", V, F)
    pipe("Gold", [c + f * .05, c + f * .12], r * .34, 24)
    pipe("Red", [c + f * .12, c + f * .135], r * .24, 24)


def vtext(m, s, size, x, y, z, pitch, **kw):
    for i, ch in enumerate(s):
        text(m, ch, size, lambda a, b, c, i=i: (x + a, y - c, z - i * pitch + b), font=1, **kw)


# ---------------------------------------------------------------- 建物
def body():
    t = .22
    # 2階の窓（正面は横に連なる窓）
    zs = (5.25, 6.75)
    for i, m in enumerate((-6.6, -4.25, -1.9, .45)):
        window(0, 0, -1, m - 1.05, m + 1.05, *zs, 2, (0, 1, 0, 2)[i])
    window(0, 0, -1, 5.55, 7.35, *zs, 2, 0)
    for i, y in enumerate((2.0, 5.0, 8.0)):
        window(1, X0, -1, y - .9, y + .9, *zs, 2, (2, 0, 1)[i])
        window(1, X0, -1, y - .7, y + .7, 2.35, 3.15, 2, 2)
    window(1, X1, 1, 1.1, 2.7, *zs, 2, 1)
    window(1, X1, 1, 1.1, 2.7, 1.1, 2.6, 2, 0)
    for i, m in enumerate((-6, -3, 0, 2.6)):
        window(0, DEP, 1, m - .85, m + .85, *zs, 2, (0, 2, 1, 0)[i])
        if m != -3:
            window(0, DEP, 1, m - .7, m + .7, 1.5, 2.7, 2, (0, 2, 1, 0)[i])
    window(0, 0, -1, 6.05, 7.55, 1.75, 2.85, 2, 0)
    # 壁（窓・車庫・玄関の穴をあける）
    front = HOLES[0, 0] + [(a, b, 0, BH, t) for a, b in BAYS] + [(DOOR[0], DOOR[1], .15, 2.72, .2)]
    back = HOLES[0, DEP] + [(-3.55, -2.5, .15, 2.32, .12)]
    wall("Tile", 0, 0, -1, X0, X1, 0, TOP + .55, front)
    wall("Tile", 0, DEP, 1, X0, X1, 0, TOP + .55, back)
    for x, s in ((X0, -1), (X1, 1)):
        wall("Tile", 1, x, s, 0, DEP, 0, TOP + .55, HOLES[1, x])
    for ax, at, s, a, b in ((0, t, 1, X0, X1), (0, DEP - t, -1, X0, X1), (1, X0 + t, 1, 0, DEP), (1, X1 - t, -1, 0, DEP)):
        wall("Wall", ax, at, s, a, b, TOP - .05, TOP + .56, uv=3)
        grime("streak", ax, at, s, a + t, b - t, TOP, TOP + .55)
    # 車庫の壁のうら
    for a, b, z0, z1 in ((X0 + t, BAYS[0][0], 0, F1), (BAYS[0][1], BAYS[1][0], 0, F1), (BAYS[1][1], GX, 0, F1), (BAYS[0][0], BAYS[0][1], BH, F1), (BAYS[1][0], BAYS[1][1], BH, F1)):
        wall("Inner", 0, t, 1, a, b, z0, z1, uv=3)
    # 屋上と笠木
    box("Floor", X0 + t, X1 - t, t, DEP - t, TOP - .1, TOP, (.80, .80, .78), tile=3)
    for a, b, c, d in ((X0 - .04, X1 + .04, -.04, .28), (X0 - .04, X1 + .04, DEP - .28, DEP + .04), (X0 - .04, X0 + .28, .28, DEP - .28), (X1 - .28, X1 + .04, .28, DEP - .28)):
        box("Alu", a, b, c, d, TOP + .55, TOP + .61)
    for x in np.arange(X0 + 2, X1, 2.0):  # 笠木のつぎ目
        for y in (-.045, DEP + .04):
            box("Ink", x - .004, x + .004, y, y + .005, TOP + .55, TOP + .612)
    for i in range(7):  # 屋上の水じみ
        spot(0, RND.uniform(-6.5, 3), RND.uniform(1.2, 8.8), RND.uniform(1.5, 3.2), RND.uniform(1.2, 2.6), TOP + .006, RND.uniform(0, 3))
    # 赤い帯（2階の床の高さ）と、足もとの石
    for ax, at, out, a, b in ((1, X0, -1, 0, DEP), (1, X1, 1, 0, DEP), (0, DEP, 1, X0, X1)):
        put(ax, at, out)("Red", a, b, F1 - .16, F1 + .02, -.01, .03)
        grime("streak", ax, at, out, a, b, F1 - 1.5, F1 - .16, col=(.8, .8, .8))
    for ax, at, out, a, b in ((0, 0, -1, GX, DOOR[0] - .08), (0, 0, -1, DOOR[1] + .08, X1), (1, X0, -1, 0, DEP), (1, X1, 1, 0, DEP), (0, DEP, 1, X0, -3.6), (0, DEP, 1, -2.45, X1)):
        put(ax, at, out)("Stone", a, b, 0, .30, -.01, .04, (.80, .79, .77), tile=2)
        grime("splash", ax, at, out, a, b, .30, .85)
        grime("splash", ax, at, out, a, b, .0, .30, .044)
    for ax, at, out, a, b in ((0, 0, -1, X0, X1), (1, X0, -1, 0, DEP), (1, X1, 1, 0, DEP), (0, DEP, 1, X0, X1)):
        grime("streak", ax, at, out, a, b, TOP - 1.35, TOP + .55, .0045)  # 笠木からの雨だれ
        for u in ((-2.85, 2.25) if at == 0 else (-2.0, 1.4) if ax == 0 else (3.5, 6.5)):  # 伸縮目地
            put(ax, at, out)("Seal", u - .009, u + .009, (F1 + .15) if at == 0 else .30, TOP + .55, -.01, .003)
        put(ax, at, out)("Seal", a, b, F1 + .235, F1 + .25, -.01, .003)
    # 車庫のひさし。鉄板を張った小口に署名を入れる
    box("Wall", X0 - .1, GX + .15, -1.55, .0, F1 - .42, F1 + .14, (.95, .95, .95), tile=3)
    box("Red", X0 - .13, GX + .18, -1.60, -1.55, F1 - .46, F1 + .18, tile=2, bevel=.008)
    for s, x in ((-1, X0 - .1), (1, GX + .15)):
        a, b = sorted((x, x + s * .03))
        box("Red", a, b, -1.55, 0, F1 - .46, F1 + .18, tile=2)
    for x in np.arange(X0 + 1.7, GX, 2.0):  # 鉄板のつぎ目とビス
        box("Ink", x - .003, x + .003, -1.6025, -1.59, F1 - .455, F1 + .175)
        for s in (-1, 1):
            for z in (F1 - .40, F1 + .12):
                pipe("Alu", [(x + s * .035, -1.60, z), (x + s * .035, -1.604, z)], .008, 6)
    box("Alu", X0 - .15, GX + .20, -1.62, .02, F1 + .18, F1 + .215)
    grime("streak", 0, -1.60, -1, X0 - .13, GX + .18, F1 - .46, F1 + .18, .003, (.9, .9, .9))
    for i in range(5):
        spot(0, RND.uniform(-7, 1.5), -.85, RND.uniform(1.2, 2.4), RND.uniform(.8, 1.3), F1 + .218)
    text("White", "さくら消防署", .50, lambda a, b, c: (-3.5 + a * 1.25, -1.612 - c, F1 - .14 + b), depth=.05, font=1)
    text("White", "SAKURA FIRE STATION", .17, lambda a, b, c: (.45 + a * 1.05, -1.605 - c, F1 - .30 + b), depth=.02, font=1)
    for x in (-6.4, -4.3, -1.4, .7):  # ひさし裏の灯り
        pipe("Alu", [(x, -.8, F1 - .42), (x, -.8, F1 - .435)], .13, 18)
        pipe("Light", [(x, -.8, F1 - .435), (x, -.8, F1 - .440)], .10, 16)
    for a, b in ((X0 + .25, 1.66),):
        put(0, 0, -1)("Red", a, b, zs[0] - .34, zs[0] - .20, 0, .05, tile=2)
        put(0, 0, -1)("Red", a, b, zs[1] + .14, zs[1] + .24, 0, .14, tile=2)
        grime("streak", 0, 0, -1, a, b, F1 + .2, zs[0] - .34)
    # 換気口（さびだれ）・監視カメラ・配線の管
    for ax, at, out, u, z in ((1, X0, -1, 3.4, 3.75), (1, X0, -1, 6.6, 3.75), (1, X0, -1, 6.6, 7.3), (0, DEP, 1, -4.6, 3.6), (0, DEP, 1, 1.3, 3.6), (0, DEP, 1, 5.2, 2.6), (0, DEP, 1, 6.0, 2.6), (1, X1, 1, 4.6, 3.3), (1, X1, 1, 4.6, 7.2), (0, 0, -1, 3.35, 7.45)):
        P = on(ax, at, out)
        pipe("Alu", [P(u, z), P(u, z, .035)], .115, 20)
        pipe("Alu", [P(u, z, .035), P(u, z, .07), P(u, z, .10)], [.095, .085, .03], 18, (.85, .85, .85))
        for i in range(3):
            put(ax, at, out)("Ink", u - .07, u + .07, z - .075 + i * .03, z - .065 + i * .03, .05, .092)
        grime("rust", ax, at, out, u - .24, u + .24, z - 1.0, z - .06)
    P = on(1, X1, 1)
    pipe("Alu", [P(3.4, .3, .05), P(3.4, 7.4, .05)], .024, 8, (.8, .8, .8))
    for z in np.arange(.8, 7.4, 1.1):
        put(1, X1, 1)("Alu", 3.36, 3.44, z, z + .025, 0, .078)
    put(1, X1, 1)("Steel", 3.0, 3.75, 1.2, 2.1, 0, .20, (.8, .8, .78), bevel=.012)
    put(1, X1, 1)("Ink", 3.68, 3.70, 1.55, 1.75, .20, .212)
    grime("rust", 1, X1, 1, 3.1, 3.7, .35, 1.2)
    box("White", 2.30, 2.42, -.16, 0, 3.62, 3.72, bevel=.01)
    pipe("White", [(2.36, -.10, 3.62), (2.36, -.24, 3.55), (2.36, -.42, 3.49)], [.03, .055, .055], 14)
    pipe("Ink", [(2.36, -.42, 3.49), (2.36, -.425, 3.488)], .045, 14)
    # 裏口
    B = put(0, DEP, 1)
    B("Steel", -3.51, -2.54, .17, 2.28, -.10, -.05, (.62, .70, .74), tile=1.3)
    for u0, u1, v0, v1 in ((-3.55, -3.50, .15, 2.32), (-2.55, -2.50, .15, 2.32), (-3.50, -2.55, 2.27, 2.32)):
        B("Alu", u0, u1, v0, v1, -.12, .012)
    pipe("Chrome", [(-2.68, DEP - .05, 1.15), (-2.68, DEP + .01, 1.15), (-2.80, DEP + .01, 1.15)], .013, 8)
    grime("splash", 0, DEP, 1, -3.5, -2.55, .17, .8, -.046)
    box("Wall", -3.75, -2.3, DEP, DEP + .75, 2.42, 2.52, tile=3)
    box("Stone", -3.7, -2.35, DEP, DEP + .9, 0, .15, (.85, .84, .82), tile=2)
    # 雨どい
    for x, y in ((X0 - .06, .5), (X0 - .06, DEP - .5), (X1 + .06, DEP - .5)):
        pipe("Alu", [(x, y, .1), (x, y, TOP + .1)], .045, 12, (.72, .72, .70))
        for z in (1.5, 3.5, 5.5, 7.5):
            pipe("Alu", [(x, y, z - .02), (x, y, z + .02)], .056, 12, (.5, .5, .5))


def office():
    """事務所の玄関：自動ドア・赤い門灯・掲示板・垂れ幕"""
    B = put(0, 0, -1)
    a, b = DOOR
    for u0, u1, v0, v1 in ((a, a + .05, .15, 2.72), (b - .05, b, .15, 2.72), (a + .05, b - .05, 2.66, 2.72)):
        B("Alu", u0, u1, v0, v1, -.18, .015)
    P = on(0, 0, -1)
    for u0, u1, o, uv in ((a, (a + b) / 2, -.12, (.505, .75)), ((a + b) / 2, b, -.12, (.75, .995))):
        face("Glass", [P(u0, .18, o), P(u1, .18, o), P(u1, 2.66, o), P(u0, 2.66, o)], (0, -1, 0), [(uv[0], .505), (uv[1], .505), (uv[1], .995), (uv[0], .995)])
    for x in (a + .07, a + .52, (a + b) / 2 - .028, (a + b) / 2 + .028, b - .52, b - .07):
        B("Alu", x - .022, x + .022, .18, 2.12, -.13, -.085, (.9, .9, .9))
    B("Alu", a + .05, b - .05, 2.10, 2.24, -.14, -.05, (.9, .9, .9))
    B("Alu", a + .05, b - .05, .15, .24, -.13, -.09, (.8, .8, .8))
    B("Ink", (a + b) / 2 - .13, (a + b) / 2 + .13, 2.15, 2.19, -.05, -.035)
    for s in (-1, 1):
        m = (a + b) / 2 + s * .27
        B("Red", m - .13, m + .13, 1.22, 1.28, -.119, -.117)
    box("Ink", 3.15, 4.85, -.95, -.15, .15, .162, (3, 3, 3))  # 玄関マット
    # 段とスロープ、手すり
    box("Stone", 2.35, 5.65, -1.35, 0, 0, .15, (.92, .91, .89), tile=2, bevel=.012)
    for i in range(6):
        box("Mark", 2.55 + i * .30, 2.55 + i * .30 + .28, -1.30, -1.02, .15, .156)
    V = [(5.65, -1.35, 0), (7.6, -1.35, 0), (7.6, -.25, 0), (5.65, -.25, 0), (5.65, -1.35, .15), (5.65, -.25, .15)]
    flat("Stone", V, [(4, 1, 2, 5), (0, 1, 4), (3, 5, 2)], uv=[(q[0] / 2, q[1] / 2 + q[2]) for q in V], col=(.85, .84, .82))
    for y in (-1.30,):
        pipe("Alu", [(5.7, y, .15), (5.7, y, .95), (7.55, y, .80), (7.55, y, 0)], .022, 8)
        pipe("Alu", [(5.7, y, .60), (7.55, y, .45)], .014, 8)
        pipe("Alu", [(6.6, y, .07), (6.6, y, .88)], .018, 8)
    # 玄関のひさしと、赤い丸い灯り
    box("Wall", 2.45, 5.55, -1.45, 0, 2.95, 3.13, tile=3)
    grime("streak", 0, -1.49, -1, 2.42, 5.58, 2.92, 3.17, .003)
    grime("streak", 0, 0, -1, 2.35, 5.65, 3.13 - .9, 3.0)
    box("Red", 2.42, 5.58, -1.49, -1.45, 2.92, 3.17)
    for s, x in ((-1, 2.45), (1, 5.55)):
        lo, hi = sorted((x, x + s * .03))
        box("Red", lo, hi, -1.45, 0, 2.92, 3.17)
    for x in (3.3, 4.7):
        pipe("Light", [(x, -.7, 2.945), (x, -.7, 2.93)], .09, 14)
    for x in (2.60, 5.40):
        pipe("Alu", [(x, 0, 2.42), (x, -.24, 2.42), (x, -.24, 2.48)], .022, 8)
        pipe("Alu", [(x, -.24, 2.46), (x, -.24, 2.50)], .09, 14)
        k.ball("RedLamp", (x, -.24, 2.62), .15)
    # 消防章と「119」
    emblem((4.0, 0, 6.05), .72)
    text("Red", "119", .62, lambda a, b, c: (4.0 + a * 1.15, -.02 - c, 4.86 + b), depth=.05, font=1)
    # 掲示板
    B("Alu", 6.02, 7.58, .62, 1.50, 0, .07)
    B("Cork", 6.07, 7.53, .67, 1.45, .07, .075)
    for x, z, w, h, m, c in ((6.13, .74, .34, .62, "Paint", (.80, .10, .07)), (6.53, .80, .38, .52, "Paint", (.93, .90, .82)), (6.97, .74, .24, .34, "Paint", (.16, .40, .66)), (6.97, 1.13, .24, .25, "Paint", (.95, .75, .15)), (7.25, .84, .22, .48, "Paint", (.93, .93, .9))):
        B(m, x, x + w, z, z + h, .075, .078, c)
    text("White", "火の用心", .085, lambda a, b, c: (6.30 + a * .8, -.081 - c, 1.18 + b), depth=.004, font=1)
    text("Ink", "防火訓練", .085, lambda a, b, c: (6.72 + a, -.081 - c, 1.20 + b), depth=.004, font=1)
    for i in range(4):
        B("Ink", 6.57, 6.86, .88 + i * .055, .892 + i * .055, .08, .082)
    # 垂れ幕（ゆるく波打つ赤い布）
    x, w, z1, z0 = 2.62, .66, 7.72, 4.70
    zs = np.linspace(z1, z0, 25)
    xs = np.linspace(-w / 2, w / 2, 5)
    dep = lambda a, z: .09 + .022 * math.sin((z1 - z) * 2.6) + .012 * math.sin(a * 6 + z)
    P = [[(x + a, -dep(a, z), z) for a in xs] for z in zs]
    k.grid("Banner", P, [[(a, z) for a in xs] for z in zs], [[[.86 + .14 * math.cos((z1 - z) * 2.6)] * 3 for a in xs] for z in zs], flip=True)
    k.grid("Banner", A(P) + A([0, .005, 0]), [[(a, z) for a in xs] for z in zs], (.6, .6, .6))
    for z in (z1, z0):
        pipe("Alu", [(x - w / 2 - .06, -dep(0, z), z), (x + w / 2 + .06, -dep(0, z), z)], .022, 8)
        for s in (-1, 1):
            pipe("Alu", [(x + s * w * .5, 0, z), (x + s * w * .5, -dep(0, z), z)], .012, 6)
    for i, ch in enumerate("火の用心"):
        zc = z1 - .46 - i * .70
        text("White", ch, .56, lambda a, b, c, zc=zc: (x + a, -dep(a, zc + b) - .006 - c * .3, zc + b), depth=.012, font=1)


def garage():
    """車庫の中：床の白線・ロッカー・防火衣・ホース・天井の灯り"""
    x0, x1, y1 = X0 + .22, GX - .12, DEP - .9
    box("GFloor", x0, x1, 0, y1, .0, .03, (.80, .84, .80), tile=3)
    top = F1 - .30
    wall("Inner", 1, x0, 1, .22, y1, .03, top, uv=3)
    wall("Inner", 1, x1, -1, .22, y1, .03, top, uv=3)
    wall("Inner", 0, y1, -1, x0, x1, .03, top, uv=3)
    q = [(x0, .22), (x1, .22), (x1, y1), (x0, y1)]
    face("Inner", [(*p, top) for p in q], (0, 0, -1), [(p[0] / 3, p[1] / 3) for p in q], (.85, .85, .85))
    # 腰の高さまでの塗り分け、天井の梁、配管、床の汚れ
    for ax, at, out, a, b in ((1, x0, 1, .22, y1), (1, x1, -1, .22, y1), (0, y1, -1, x0, x1)):
        put(ax, at, out)("Steel", a, b, .03, 1.12, -.01, .006, (.52, .60, .58), tile=2)
        grime("splash", ax, at, out, a, b, .03, .75, .010)
        grime("streak", ax, at, out, a, b, top - .7, top, .004)
    for y in (1.3, 3.8, 6.3, 8.6):
        box("Steel", x0, x1, y - .10, y + .10, top - .022, top, (.62, .63, .62))
        box("Steel", x0, x1, y - .012, y + .012, top - .20, top - .022, (.62, .63, .62))
        box("Steel", x0, x1, y - .10, y + .10, top - .222, top - .20, (.62, .63, .62))
    for i, (z, w, m) in enumerate(((top - .34, .045, "Red"), (top - .34, .022, "Alu"), (top - .34, .022, "Alu"))):
        x = x1 - .16 - i * .11
        pipe(m, [(x, .3, z), (x, y1 - .06, z)], w, 10)
    pipe("Red", [(x1 - .16, 4.9, top - .34), (x1 - .16, 4.9, .06)], .04, 10)
    for y in (.9, 3.2, 7.9):
        box("Steel", x1 - .45, x1, y - .015, y + .015, top - .40, top - .385)
    box("Steel", x1 - .16, x1, 3.0, 3.55, 1.35, 2.1, (.75, .75, .72), bevel=.01)
    box("White", x0, x0 + .03, 3.2, 5.4, 1.35, 2.35, bevel=.006)  # 予定の白板
    for i in range(6):
        box("Ink", x0 + .03, x0 + .032, 3.28, 5.32, 1.48 + i * .14, 1.484 + i * .14)
    for i in range(16):
        y, z = 3.35 + (i * .47) % 1.8, 1.51 + (i % 6) * .14
        box("Ink" if i % 3 else "Red", x0 + .03, x0 + .0325, y, y + RND.uniform(.12, .3), z, z + .055)
    pipe("White", [(-1, y1 - .001, 3.0), (-1, y1 - .05, 3.0)], .20, 28)
    pipe("Ink", [(-1, y1, 3.0), (-1, y1 - .045, 3.0)], .215, 28)
    beam("Ink", (-1, y1 - .056, 3.0), (-1.07, y1 - .056, 3.09), .008, .016)
    beam("Ink", (-1, y1 - .056, 3.0), (-1 + .001, y1 - .056, 3.15), .008, .010)
    for a, b in BAYS:
        m = (a + b) / 2
        for s in (-1, 1):
            for y in (1.0, 3.6, 6.2):
                spot(1, m + s * .95, y, .42, 3.0, .034)
        spot(0, m + .1, 1.9, 1.5, 1.2, .0345)
        spot(0, m - .3, 4.8, .9, .8, .0345, 1)
    box("Steel", x0 + .3, x1 - .2, .30, .42, .03, .034, (.5, .5, .5))  # 排水のみぞ
    for i in range(110):
        x = x0 + .33 + i * (x1 - x0 - .56) / 110
        box("Ink", x, x + .03, .315, .405, .034, .0355)
    for ax, at, out, a, b in ((1, x0, 1, .22, y1), (1, x1, -1, .22, y1), (0, y1, -1, x0, x1)):
        put(ax, at, out)("Red", a, b, 1.12, 1.18, -.01, .008, tile=2)
    for a, b in BAYS:
        m = (a + b) / 2
        for s in (-1, 1):
            box("Mark", m + s * 1.55 - .05, m + s * 1.55 + .05, .4, 7.9, .03, .034)
        for y in (2.2, 5.4):
            box("Alu", m - .12, m + .12, y - .75, y + .75, F1 - .40, F1 - .32)
            for q_ in (-.05, .05):
                pipe("Light", [(m + q_, y - .70, F1 - .418), (m + q_, y + .70, F1 - .418)], .016, 10)
        # シャッターの枠とまき取り
        box("Steel", a, b, .06, .22, BH - .22, BH, (.8, .8, .8))
        for x in (a, b):
            lo, hi = (x, x + .07) if x == a else (x - .07, x)
            box("Alu", lo, hi, -.03, .20, 0, BH)
            lo, hi = (x - .16, x) if x == a else (x, x + .16)
            for i in range(8):  # 黄色と黒の注意
                box("Yellow" if i % 2 else "Ink", lo, hi, -.012, 0, .02 + i * .15, .17 + i * .15)
    # 左の間口：赤いシャッター（のぞき窓つき）
    a, b = BAYS[0]
    n = 33
    for i in range(n):
        z = .03 + i * (BH - .25) / n
        h = (BH - .25) / n
        if i in (17, 18, 19):
            continue
        box("Red", a + .07, b - .07, .07, .10, z, z + h - .012, (.95, .95, .95))
        box("Red", a + .07, b - .07, .085, .12, z + h - .014, z + h, (.55, .55, .55))
    z0, h = .03 + 17 * (BH - .25) / n, 3 * (BH - .25) / n
    box("Red", a + .07, b - .07, .08, .12, z0, z0 + h, (.9, .9, .9))
    for i in range(6):
        x = a + .32 + i * .62
        face("Glass", [(x, .066, z0 + .05), (x + .46, .066, z0 + .05), (x + .46, .066, z0 + h - .05), (x, .066, z0 + h - .05)], (0, -1, 0), [(.06 + .06 * i, .56), (.12 + .06 * i, .56), (.12 + .06 * i, .62), (.06 + .06 * i, .62)])
    box("Alu", a + .07, b - .07, .06, .12, .0, .05)
    grime("streak", 0, .07, -1, a + .07, b - .07, 1.1, BH - .22, .002, (.7, .7, .7))
    grime("splash", 0, .07, -1, a + .07, b - .07, .05, 1.1, .002)
    text("White", "消防", .62, lambda p, q, c: ((a + b) / 2 + p * 1.6, .055 - c, 2.95 + q), depth=.02, font=1)
    # 奥の壁：防火衣とヘルメットの列
    y = y1 - .03
    box("Steel", -2.35, 1.95, y - .42, y, 1.86, 1.90, (.8, .8, .8))
    for i in range(7):
        x = -2.05 + i * .60
        box("Steel", x - .30, x - .28, y - .42, y, .03, 1.86, (.75, .75, .75))
        c = (.10, .11, .13) if i % 3 else (.72, .42, .10)
        # 上着
        P = [(-.17, 1.02), (.17, 1.02), (.19, 1.52), (.09, 1.62), (-.09, 1.62), (-.19, 1.52)]
        prism_y("Cloth", P, x, y - .34, y - .16, c)
        for s in (-1, 1):
            beam("Cloth", (x + s * .19, y - .25, 1.52), (x + s * .24, y - .25, 1.06), .12, .10, A(c) * .9)
            beam("Yellow", (x + s * .232, y - .25, 1.17), (x + s * .236, y - .25, 1.12), .128, .108)
        for z in (1.12, 1.36):
            box("Yellow", x - .185, x + .185, y - .348, y - .34, z, z + .05)
        # 長ぐつ
        for s in (-1, 1):
            box("Ink", x + s * .09 - .055, x + s * .09 + .055, y - .36, y - .12, .03, .10)
            box("Ink", x + s * .09 - .05, x + s * .09 + .05, y - .26, y - .14, .10, .36)
        # ヘルメット
        k.ball("Silver", (x, y - .22, 1.95), .135, .85)
        pipe("Silver", [(x, y - .22, 1.915), (x, y - .22, 1.93)], .175, 18)
        box("Gold", x - .035, x + .035, y - .368, y - .35, 1.97, 2.04)
    # 右の壁：巻いたホースの棚と消火器
    for j in range(3):
        z = .55 + j * .55
        box("Steel", x1 - .50, x1 - .02, 5.6, 8.0, z - .03, z, (.75, .75, .75))
        for i in range(5):
            c = A([x1 - .27, 5.86 + i * .46, z + .19])
            for q, col in ((.19, .92), (.15, .72), (.11, .9), (.07, .7)):
                pipe("Cloth", [c - A([.045, 0, 0]) * (1.2 - q), c + A([.045, 0, 0]) * (1.2 - q)], q, 16, A([.9, .87, .76]) * col)
            pipe("Gold", [c - A([.06, 0, 0]), c + A([.06, 0, 0])], .035, 10)
    for y in (5.6, 8.0):
        for x in (x1 - .48, x1 - .05):
            box("Steel", x - .02, x + .02, y - .02, y + .02, .03, 2.1, (.7, .7, .7))


def prism_y(m, prof, cx, y0, y1, col=W):
    """正面から見た形 prof[(x, z)] を奥行き方向に押し出す"""
    n = len(prof)
    V = [(cx + a, y0, b) for a, b in prof] + [(cx + a, y1, b) for a, b in prof]
    s = np.sum([prof[i][0] * prof[(i + 1) % n][1] - prof[(i + 1) % n][0] * prof[i][1] for i in range(n)])
    F = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    flat(m, V, F if s > 0 else [f[::-1] for f in F], col=col)


# ---------------------------------------------------------------- 火の見の塔
def tower():
    x, y, r = TX, TY, TR
    for ax, at, out, m in ((0, y - r, -1, x), (0, y + r, 1, x), (1, x - r, -1, y), (1, x + r, 1, y)):
        wall("Wall", ax, at, out, m - r, m + r, TOP, TH, [(y - .26, y + .26, z, z + .92, .12) for z in (8.95, 10.35, 11.75)] if at == x - r else (), uv=3)
        grime("streak", ax, at, out, m - r, m + r, TH - 2.6, TH - .35)
        grime("streak", ax, at, out, m - r, m + r, TH - 4.9, TH - 2.4, .0045, (.9, .9, .9))
        grime("splash", ax, at, out, m - r, m + r, TOP, TOP + .55)
        for z in (9.75, 11.6):
            put(ax, at, out)("Seal", m - r, m + r, z, z + .014, -.01, .003)
    # 縦の目地とスリット窓
    for i, z in enumerate((8.95, 10.35, 11.75)):
        P = on(1, x - r, -1)
        face("Glass", [P(y - .26, z, -.10), P(y + .26, z, -.10), P(y + .26, z + .92, -.10), P(y - .26, z + .92, -.10)], (-1, 0, 0), [(.1, .52), (.3, .52), (.3, .8), (.1, .8)])
        for u0, u1, v0, v1 in ((-.26, -.225, 0, .92), (.225, .26, 0, .92), (-.225, .225, 0, .04), (-.225, .225, .88, .92), (-.225, .225, .44, .47)):
            put(1, x - r, -1)("Alu", y + u0, y + u1, z + v0, z + v1, -.12, -.05)
        grime("rust", 1, x - r, -1, y - .4, y + .4, z - .42, z)
    for z in (8.55, 13.05):
        box("Red", x - r - .03, x + r + .03, y - r - .03, y + r + .03, z, z + .16)
    vtext("Red", "消防", 1.2, x, y - r - .01, 12.3, 1.36, depth=.06)
    # 見張り台
    q = r + .42
    box("Wall", x - q, x + q, y - q, y + q, TH, TH + .22, tile=3)
    box("Red", x - q - .03, x + q + .03, y - q - .03, y + q + .03, TH + .02, TH + .12)
    for ax in (0, 1):
        for s in (-1, 1):
            e = s * (q - .06)
            for z, w in ((TH + 1.22, .032), (TH + .95, .018), (TH + .70, .018), (TH + .45, .018)):
                p0, p1 = ((x - q + .06, y + e, z), (x + q - .06, y + e, z)) if ax == 0 else ((x + e, y - q + .06, z), (x + e, y + q - .06, z))
                pipe("White", [p0, p1], w, 8)
            for u in np.linspace(-q + .06, q - .06, 6):
                p = (x + u, y + e) if ax == 0 else (x + e, y + u)
                pipe("White", [(*p, TH + .2), (*p, TH + 1.22)], .024, 8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            a, b = x + sx * (r - .15), y + sy * (r - .15)
            box("Wall", a - .13, a + .13, b - .13, b + .13, TH + .22, TH + 2.55)
    box("Wall", x - r - .25, x + r + .25, y - r - .25, y + r + .25, TH + 2.55, TH + 2.78, tile=3)
    box("Red", x - r - .28, x + r + .28, y - r - .28, y + r + .28, TH + 2.60, TH + 2.72)
    pipe("Light", [(x, y, TH + 2.55), (x, y, TH + 2.50)], .22, 16)
    # 双眼鏡の台
    pipe("Steel", [(x, y - r + .1, TH + .2), (x, y - r + .1, TH + 1.35)], [.09, .05], 10)
    box("Steel", x - .13, x + .13, y - r - .08, y - r + .22, TH + 1.35, TH + 1.52, (.6, .7, .8), bevel=.03)
    for s in (-1, 1):
        pipe("Ink", [(x + s * .07, y - r - .15, TH + 1.44), (x + s * .07, y - r - .06, TH + 1.44)], .045, 10)
    # 屋根の上：サイレンのスピーカー・赤色灯・アンテナ
    zt = TH + 2.78
    pipe("Steel", [(x, y, zt), (x, y, zt + 1.15)], .06, 10)
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        d = A([math.cos(a), math.sin(a), 0])
        c = A([x, y, zt + .85])
        pipe("Blind", [c + d * .1, c + d * .28, c + d * .50, c + d * .66], [.05, .07, .15, .27], 16, cap=False)
        pipe("Ink", [c + d * .50, c + d * .52], .14, 12)
        pipe("Blind", [c + d * .66, c + d * .50], [.265, .145], 16, (.7, .7, .7), cap=False)
    pipe("Steel", [(x, y, zt + 1.15), (x, y, zt + 1.22)], .12, 14)
    k.ball("RedLamp", (x, y, zt + 1.36), .15)
    ax, ay = x + r - .3, y + r - .3
    zs = np.linspace(zt, zt + 4.0, 9)
    for i in range(8):
        pipe("Red" if i % 2 == 0 else "White", [(ax, ay, zs[i]), (ax, ay, zs[i + 1])], .035, 8)
    for z in (zt + 2.6, zt + 3.2, zt + 3.7):
        beam("Alu", (ax - .45, ay, z), (ax + .45, ay, z), .02, .02)
    # 干してあるホース（塔の右がわ）
    beam("Steel", (x + r + .30, y - 1.25, TH - .35), (x + r + .30, y + 1.25, TH - .35), .07, .07)
    for yy in (y - 1.15, y + 1.15):
        beam("Steel", (x + r, yy, TH - .35), (x + r + .33, yy, TH - .35), .06, .06)
    for i in range(6):
        yy = y - .95 + i * .38
        L = (1.0, .92, 1.0, .85, .97, .9)[i]
        zs = np.linspace(TH - .32, TH - .32 - 3.9 * L, 10)
        for s in (-1, 1):
            pts = [(x + r + .30 + s * (.045 + .012 * math.sin(z * 1.3 + i)), yy + .02 * math.sin(z * .9 + i * 2), z) for z in zs]
            for a, b in zip(pts[:-1], pts[1:]):
                quad_strip(a, b, i)
            pipe("Gold", [A(pts[-1]), A(pts[-1]) - UP * .12], .035, 10)
        k.ball("Cloth", (x + r + .30, yy, TH - .33), .06)
    # 屋上の室外機と、塔のはしご
    for a in (-5.5, -3.9, -2.3):
        box("Blind", a - .5, a + .5, 6.6, 7.2, TOP + .08, TOP + 1.0, (.9, .9, .9))
        pipe("Ink", [(a - .12, 6.60, TOP + .55), (a - .12, 6.585, TOP + .55)], .32, 20)
        for u in np.linspace(-.30, .30, 7):
            h = math.sqrt(max(0, .32 ** 2 - u * u))
            box("Alu", a - .12 + u - .006, a - .12 + u + .006, 6.57, 6.585, TOP + .55 - h, TOP + .55 + h)
        for s in (-1, 1):
            box("Stone", a + s * .38 - .07, a + s * .38 + .07, 6.55, 7.25, TOP, TOP + .08)
    lx = x + .6
    for s in (-1, 1):
        beam("Alu", (lx + s * .2, y + r + .14, TOP + .1), (lx + s * .2, y + r + .14 + .001, TH), .035, .035)
        pipe("Alu", [(lx + s * .2, y + r + .14, TOP + .1), (lx + s * .2, y + r + .14, TH)], .02, 6)
    for i in range(18):
        z = TOP + .3 + i * .29
        pipe("Alu", [(lx - .2, y + r + .14, z), (lx + .2, y + r + .14, z)], .013, 6)


def quad_strip(a, b, i):
    """平たくなったホース（表と裏）"""
    c = A([.90, .87, .78]) * (1 if i % 2 else .9)
    w = A([0, .045, 0])
    a, b = A(a), A(b)
    quad("Cloth", [a - w, a + w, b + w, b - w], c, (1, 0, 0))
    e = A([.006, 0, 0])
    quad("Cloth", [a - w - e, a + w - e, b + w - e, b - w - e], c * .8, (-1, 0, 0))


# ---------------------------------------------------------------- 消防車
def engine():
    """ポンプ車（いすの2列ある箱形）。先頭を -Y に向けて右の間口に入れる"""
    cx, cy = (BAYS[1][0] + BAYS[1][1]) / 2, .75  # 先頭の位置
    hw = 1.10
    P = lambda x, y, z: (cx + x, cy + y, z)

    def b_(m, x0, x1, y0, y1, z0, z1, col=W, **kw):
        box(m, cx + x0, cx + x1, cy + y0, cy + y1, z0, z1, col, **kw)

    def side(m, y0, y1, z0, z1, t0, t1, col=W, sides=(-1, 1), **kw):
        for s in sides:
            a, b = sorted((s * (hw + t0), s * (hw + t1)))
            b_(m, a, b, y0, y1, z0, z1, col, **kw)

    WH = ((1.05, .47), (4.75, .47))  # 車輪の前後位置と半径
    arch = lambda y, r: [(y + (r + .09) * math.cos(t), .47 + (r + .09) * math.sin(t)) for t in np.linspace(math.pi, 0, 11)]
    # 運転席（2列）を1つの丸みのある殻で作る
    a_ = arch(1.05, .43)[1:-1]
    lo = [(.0, .60), (.03, .50), (.53, .50)] + a_ + [(1.57, .50), (2.72, .50), (2.72, 2.50), (.44, 2.50), (.06, 1.42)]
    rl.shell("Truck", lo, [.05, .05, .05] + [.05] * len(a_) + [.05, .05, .10, .20, .16], -hw, hw, .05, cx, cy)
    # 前面ガラス（傾いた面に合わせる）
    f0, f1 = A([.06, 1.42]), A([.44, 2.50])
    d = f1 - f0
    nn = unit(A([-d[1], d[0]]))
    at = lambda t, o=.006: f0 + d * t + nn * o
    for a, b, m, o in ((.09, .84, "Ink", .006), (.125, .81, "CarGlass", .012)):
        e = .98 if m == "Ink" else .94
        p, q = at(a, o), at(b, o)
        quad(m, [P(-e, p[0], p[1]), P(e, p[0], p[1]), P(e * .985, q[0], q[1]), P(-e * .985, q[0], q[1])], out=(0, -1, .3))
    for s in (-1, .15):  # ワイパー
        p, q = at(.13, .03), at(.52, .03)
        beam("Ink", P(s * .55 + .1, p[0], p[1]), P(s * .55 + .62, q[0], q[1]), .02, .02)
    # 横の窓とドア
    for y0, y1, y2 in ((.48, 1.32, .36), (1.50, 2.52, 1.50)):
        for s in (-1, 1):
            for m, g, o in (("Ink", .0, .003), ("CarGlass", .035, .007)):
                pts = [(y2 + g, 1.52 + g), (y1 - g, 1.52 + g), (y1 - g, 2.30 - g), (y0 + g + (.12 if y2 < y0 else 0), 2.30 - g)]
                quad(m, [P(s * (hw + o), a, b) for a, b in pts], out=(s, 0, 0))
    for y in (.28, 1.40, 2.60):
        side("Ink", y - .008, y + .008, .72, 2.36, 0, .003)
    for y in (1.22, 2.44):
        side("Chrome", y - .10, y + .05, 1.28, 1.32, .0, .035)
    side("Chrome", .35, 1.25, .40, .46, -.25, .02)
    side("Chrome", 1.62, 2.62, .40, .46, -.25, .02)
    # 前まわり：バンパー・グリル・ライト・ナンバー
    b_("White", -hw - .01, hw + .01, -.16, .10, .42, .72, (.95, .95, .95), bevel=.05)
    b_("Ink", -.62, .62, -.17, -.155, .50, .62)
    b_("Alu", -.17, .17, -.185, -.17, .50, .665, (1.1, 1.1, 1.1))
    text("Ink", "・119", .085, lambda a, b, c: (cx + a, cy - .186 - c, .58 + b), depth=.003, font=1)
    b_("Ink", -.60, .60, -.012, .04, .82, 1.14)
    for i in range(5):
        b_("Chrome", -.58, .58, -.03, .0, .845 + i * .062, .870 + i * .062)
    emblem((cx, cy - .035, .99), .13)
    for s in (-1, 1):
        a, b = sorted((s * .66, s * 1.03))
        b_("Chrome", a, b, -.02, .06, .80, 1.12, bevel=.02)
        pipe("Light", [P(s * .80, -.02, .97), P(s * .80, -.045, .97)], .095, 18)
        pipe("Amber", [P(s * .965, -.02, .97), P(s * .965, -.04, .97)], .048, 12)
        pipe("RedLamp", [P(s * .845, -.02, 1.24), P(s * .845, -.05, 1.24)], .062, 14)
        # ミラー
        pipe("Ink", [P(s * hw, .20, 2.10), P(s * (hw + .20), -.02, 2.14), P(s * (hw + .20), -.02, 1.62), P(s * hw, .14, 1.60)], .014, 6)
        b_("Ink", *sorted((s * (hw + .11), s * (hw + .29))), -.06, .0, 1.70, 2.06, bevel=.015)
        b_("Chrome", *sorted((s * (hw + .125), s * (hw + .275))), .0, .004, 1.72, 2.04)
    text("White", "さくら", .20, lambda a, b, c: (cx + a * 1.3, cy + .026 - c + (b * 0), 1.30 + b), depth=.01, font=1)
    # 屋根の赤色灯
    b_("Alu", -.86, .86, .62, .98, 2.50, 2.55)
    for s in (-1, 1):
        a, b = sorted((s * .24, s * .86))
        b_("RedLamp", a, b, .64, .96, 2.55, 2.74, bevel=.05)
    b_("Blind", -.22, .22, .66, .94, 2.55, 2.72, bevel=.03)
    for i in range(5):
        b_("Ink", -.18, .18, .652, .66, 2.575 + i * .027, 2.587 + i * .027)
    # うしろの箱：ポンプ室とシャッター
    y0, y1 = 2.80, 6.35
    b_("Ink", -hw + .12, hw - .12, 2.68, 2.84, .55, 2.3)
    lo = [(y0, .50), (4.75 - .56, .50)] + arch(4.75, .43)[1:-1] + [(4.75 + .56, .50), (y1, .62), (y1, 2.36), (y0, 2.36)]
    rl.shell("Truck", lo, [.03] * len(lo), -hw, hw, .025, cx, cy)
    b_("Alu", -hw + .03, hw - .03, y0 + .03, y1 - .03, 2.36, 2.40, (.85, .85, .85))
    # ポンプの操作盤（計器・放水口）
    side("Alu", y0 + .06, y0 + .82, .62, 2.26, 0, .012)
    for s in (-1, 1):
        X = lambda o: s * (hw + o)
        for yy, z, r in ((y0 + .25, 1.98, .085), (y0 + .47, 1.98, .085), (y0 + .66, 2.00, .055), (y0 + .25, 1.76, .055), (y0 + .41, 1.76, .055)):
            pipe("Chrome", [P(X(.012), yy, z), P(X(.035), yy, z)], r, 16)
            pipe("White", [P(X(.035), yy, z), P(X(.037), yy, z)], r * .82, 16)
            c = A(P(X(.040), yy, z))
            beam("Ink", c, c + A([0, r * .45, r * .55]), .006, .012)
        for yy in (y0 + .25, y0 + .60):
            pipe("Chrome", [P(X(.0), yy, 1.28), P(X(.10), yy, 1.28), P(X(.16), yy, 1.24)], [.085, .08, .075], 16)
            pipe("Red", [P(X(.16), yy, 1.24), P(X(.20), yy, 1.222)], .088, 16)
            pipe("Chrome", [P(X(.02), yy, 1.46), P(X(.12), yy, 1.46)], .012, 6)
            k.ball("Ink", P(X(.13), yy, 1.46), .028)
        pipe("Chrome", [P(X(0), y0 + .43, .88), P(X(.12), y0 + .43, .88)], .125, 20)
        pipe("Ink", [P(X(.12), y0 + .43, .88), P(X(.13), y0 + .43, .88)], .10, 20)
        for i in range(6):
            pipe("RedLamp" if i % 3 == 0 else "Amber" if i % 3 == 1 else "Light", [P(X(.012), y0 + .53 + (i % 3) * .07, 1.80 - (i // 3) * .07), P(X(.022), y0 + .53 + (i % 3) * .07, 1.80 - (i // 3) * .07)], .018, 8)
    # 銀色のシャッター3枚
    for a, b, z0 in ((3.72, 4.14, .66), (4.20, 5.32, 1.16), (5.38, 6.22, .66)):
        side("Ink", a, b, z0, 2.24, 0, .004)
        n = int((2.20 - z0) / .062)
        for i in range(n):
            z = z0 + .03 + i * (2.18 - z0) / n
            side("Alu", a + .035, b - .035, z, z + (2.18 - z0) / n - .010, .002, .014, A(W) * (.98 if i % 2 else .90))
        side("Chrome", (a + b) / 2 - .10, (a + b) / 2 + .10, z0 + .06, z0 + .085, .014, .035)
        for q in (a, b):
            side("Alu", q - .02, q + .02, z0, 2.24, 0, .02)
    # 白い帯と文字
    side("White", .08, 2.66, 1.02, 1.12, .0, .004)
    side("Yellow", .08, 2.66, 1.125, 1.145, .0, .004)
    b_("White", -1.03, 1.03, -.004, .02, 1.17, 1.21)
    side("White", 3.64, 6.33, 2.27, 2.33, .0, .004)
    for s in (-1, 1):
        text("White", "さくら消防署", .15, lambda a, b, c, s=s: P(s * (hw + .004 + c), 2.0 + s * a * 1.02, .88 + b), depth=.006, font=1)
    # うしろ
    b_("Ink", -.98, .98, y1, y1 + .006, .74, 2.24)
    n = 24
    for i in range(n):
        z = .78 + i * 1.44 / n
        b_("Alu", -.93, .93, y1 + .002, y1 + .016, z, z + 1.44 / n - .01, A(W) * (.98 if i % 2 else .9))
    b_("Chrome", -hw, hw, y1, y1 + .30, .46, .54)
    for s in (-1, 1):
        grime("splash", 1, cx + s * hw, s, cy + 2.85, cy + 6.3, .54, 1.25, .016)
        grime("splash", 1, cx + s * hw, s, cy + .1, cy + 2.68, .54, 1.0, .005)
        for z, m in ((.66, "RedLamp"), (2.12, "RedLamp"), (.80, "Amber")):
            a, b = sorted((s * 1.0, s * 1.08))
            b_(m, a, b, y1, y1 + .03, z - .06, z + .06)
        pipe("Chrome", [P(s * 1.03, y1 + .05, .95), P(s * 1.03, y1 + .05, 1.95)], .016, 8)
        pipe("Chrome", [P(s * hw * .96, y0 + .1, 2.52), P(s * hw * .96, y1 - .1, 2.52)], .018, 8)
        for yy in np.linspace(y0 + .1, y1 - .1, 5):
            pipe("Chrome", [P(s * hw * .96, yy, 2.38), P(s * hw * .96, yy, 2.52)], .012, 6)
    # はしご・吸い込みホース・放水銃
    for lx, z in ((-.52, 2.60), (-.52, 2.70)):
        for s in (-1, 1):
            beam("Alu", P(lx + s * .20, y0 - .35, z), P(lx + s * .20, y1 + .15, z), .035, .06, (1.05, 1.05, 1.05))
        for yy in np.arange(y0 - .2, y1 + .1, .30):
            pipe("Alu", [P(lx - .2, yy, z), P(lx + .2, yy, z)], .014, 6)
    for yy in (y0 + .5, y1 - .5):
        b_("Steel", -.80, -.24, yy - .03, yy + .03, 2.40, 2.57)
    for i, xx in enumerate((.42, .64)):
        pts = [P(xx, yy, 2.52) for yy in np.linspace(y0 + .9, y1 - .15, 26)]
        pipe("Ink", pts, [.085 if j % 2 else .075 for j in range(26)], 12, (1.6, 1.6, 1.6))
        pipe("Gold", [pts[0], A(pts[0]) + A([0, -.10, 0])], .095, 14)
    pipe("Steel", [P(.50, y0 + .38, 2.40), P(.50, y0 + .38, 2.62)], .08, 14)
    pipe("Chrome", [P(.50, y0 + .50, 2.66), P(.50, y0 + .20, 2.74), P(.50, y0 - .28, 2.86)], [.075, .06, .035], 14)
    pipe("Red", [P(.50, y0 - .28, 2.86), P(.50, y0 - .36, 2.88)], .05, 14)
    # 車台とタイヤ
    b_("Ink", -.55, .55, .3, 6.2, .42, .56)
    b_("Ink", -hw + .06, hw - .06, .45, 1.65, .5, 1.05)
    b_("Ink", -hw + .06, hw - .06, 4.15, 5.35, .5, 1.05)
    for wy, r in WH:
        for s in (-1, 1):
            xo, xi = s * (hw - .02), s * (hw - .30)
            c = lambda x: P(x, wy, r - .035)
            R = r - .035
            pipe("Tire", [c(xi), c(xi + s * .03), c(xo - s * .04), c(xo - s * .006), c(xo)], [R * .93, R, R, R * .93, R * .62], 28, cap=False)
            pipe("Wheel", [c(xo - s * .02), c(xo + s * .008)], [R * .66, R * .62], 28)
            pipe("Wheel", [c(xo), c(xo + s * .022)], [R * .36, R * .32], 20)
            for i in range(8):  # 飾り穴とナット
                a = i * math.tau / 8
                disc("Ink", A(c(xo + s * .010)) + A([0, math.cos(a), math.sin(a)]) * R * .48, A([s, 0, 0]), R * .075, 12)
                q = A(c(xo + s * .02)) + A([0, math.cos(a + .39), math.sin(a + .39)]) * R * .26
                pipe("Chrome", [q, q + A([s * .02, 0, 0])], .014, 6)
            pipe("Chrome", [c(xo + s * .02), c(xo + s * .055)], [R * .17, R * .13], 16)
            pipe("Ink", [c(xi), c(0)], .06, 8)


# ---------------------------------------------------------------- 表まわり
def yard():
    box("Floor", X0 - .3, X1 + .3, FRONT + .05, 0, -.05, .022, tile=3)
    for a, b in BAYS:
        m = (a + b) / 2
        for s in (-1, 1):
            for y in (-3.6, -1.2):
                spot(1, m + s * .95 + .04 * y, y, .44, 2.9, .0245, -.03)
        spot(0, m + .3, -2.1, 1.1, .9, .025, 2)
    for i in range(6):
        spot(0, RND.uniform(-7.5, 7.5), RND.uniform(-4.4, -.6), RND.uniform(1.0, 2.6), RND.uniform(.8, 1.8), .0235, RND.uniform(0, 3))
    # 出動口のしま模様と文字
    a, b = BAYS[0][0] - .1, BAYS[1][1] + .1
    for y in (-4.75, -2.95):
        box("YellowMark", a, b, y - .06, y + .06, .022, .028)
    for x in (a, b):
        box("YellowMark", x - .06, x + .06, -4.75, -2.95, .022, .028)
    n = 9
    for i in range(n):
        x = a + .5 + i * (b - a - 1.6) / (n - 1)
        if 2 <= i <= 6:
            continue
        flat("YellowMark", [(x - .1, -4.69, .028), (x + .12, -4.69, .028), (x + .72, -3.01, .028), (x + .50, -3.01, .028)], [(0, 1, 2, 3)])
    text("YellowMark", "消防車出口", .80, lambda p, q, c: ((a + b) / 2 + p * 1.12, -3.85 + q * 1.25, .026 + c * .1), depth=.01, font=1)
    # 消火栓の標識・赤い消火栓
    x, y = 7.55, -4.45
    pipe("Red", [(x, y, 0), (x, y, 3.0)], .038, 12)
    pipe("White", [(x, y - .035, 2.72), (x, y - .055, 2.72)], .33, 32)
    pipe("Red", [(x, y - .055, 2.72), (x, y - .06, 2.72)], .30, 32)
    text("White", "消火栓", .19, lambda p, q, c: (x + p, y - .061 - c, 2.72 + q), depth=.006, font=1)
    x, y = 6.75, -4.4
    pipe("Red", [(x, y, z) for z in (0, .06, .08, .62, .66, .74, .80)], [.15, .15, .10, .10, .135, .13, .06], 18)
    pipe("Red", [(x, y, .80), (x, y, .86)], .035, 6)
    for s in (-1, 1):
        pipe("Red", [(x, y, .50), (x + s * .17, y, .50)], .055, 14)
        pipe("Gold", [(x + s * .17, y, .50), (x + s * .20, y, .50)], .062, 12)
    pipe("Red", [(x, y, .46), (x, y - .17, .46)], .07, 14)
    pipe("Gold", [(x, y - .17, .46), (x, y - .21, .46)], .078, 12)
    # カラーコーン
    for x, y in ((-7.95, -3.2), (2.3, -3.2), (2.3, -4.6)):
        box("Ink", x - .18, x + .18, y - .18, y + .18, .02, .05)
        zs = (.05, .28, .28, .42, .42, .70)
        R = lambda z: .135 - .155 * (z - .05)
        for z0, z1, m in ((.05, .28, "Cone"), (.28, .42, "White"), (.42, .72, "Cone")):
            pipe(m, [(x, y, z0), (x, y, z1)], [R(z0), R(z1)], 16)
    # ベンチと植え込み
    for i in range(3):
        box("Wood", 3.3, 4.9, -3.05 + i * .13, -3.05 + i * .13 + .11, .42, .46)
    for x in (3.5, 4.65):
        box("Steel", x, x + .06, -3.03, -2.70, .02, .42, (.6, .6, .6))
    r = np.random.default_rng(4)
    for px, w in ((6.0, 1.0),):
        box("Stone", px - w, px + w, -3.2, -2.55, 0, .42, (1.05, 1.05, 1.05), tile=1.5, bevel=.03)
        box("Ink", px - w + .06, px + w - .06, -3.14, -2.61, .40, .425)
        for i in range(330):
            u, v = r.uniform(-1, 1) * (w - .10), r.uniform(-1, 1) * .22
            z = .42 + r.uniform(0, .30) * (1 - .5 * (u / w) ** 2)
            o = unit(A([u * .5 + r.uniform(-.6, .6), v * 1.8 + r.uniform(-.6, .6), r.uniform(.2, 1)]))
            bp.leaf(k.geo("Leaf"), A([px + u, -2.875 + v, z]), o, UP * .6 + A([r.uniform(-.5, .5), r.uniform(-.5, .5), .3]), r.uniform(.07, .11), .05, (.06, .15, .035), (.15, .29, .08), fold=.2, curl=.2, nu=3, nv=3)
        for i in range(26):  # 赤い花
            u, v = r.uniform(-1, 1) * (w - .12), r.uniform(-1, 1) * .22
            c = A([px + u, -2.875 + v, .60 + r.uniform(.05, .16) * (1 - .4 * (u / w) ** 2)])
            for q in range(5):
                t = q * math.tau / 5 + i
                o = A([math.cos(t), math.sin(t), .45])
                bp.leaf(k.geo("Leaf"), c, o, UP, .055, .045, (.55, .02, .03), (.85, .08, .08), fold=.1, curl=.2, nu=3, nv=3)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    textures()
    body(); office(); garage(); tower(); engine(); yard()
    M = lambda n, *a, **kw: rl.pbr("Fire_" + n, *a, **kw)
    coat = dict(tex="fire_coat.jpg", normal="fire_coat_n.jpg", orm="fire_coat_r.jpg")
    metal = dict(tex="fire_metal.jpg", orm="fire_metal_r.jpg")
    # 色（頂点の色にかける）と材質
    table = {
        "Tile": (W, M("Tile", "fire_tile.jpg", "fire_tile_n.jpg", "fire_tile_r.jpg")), "Wall": (W, M("Wall", "fire_wall.jpg", "fire_wall_n.jpg", rough=.9)),
        "Floor": (W, M("Floor", "fire_floor.jpg", "fire_floor_n.jpg", "fire_floor_r.jpg")), "GFloor": (W, M("GFloor", "fire_floor.jpg", "fire_floor_n.jpg", "fire_floor_r.jpg", glow=(1, .95, .85), power=.03)),
        "Stone": (W, M("Stone", "fire_wall.jpg", "fire_wall_n.jpg", rough=.85)), "Inner": (W, M("Inner", "fire_wall.jpg", "fire_wall_n.jpg", rough=.9, glow=(1, .94, .80), power=.05)),
        "Wood": (W, M("Wood", "sento_wood.jpg", "sento_wood_n.jpg", rough=.75)),
        "Red": ((.36, .013, .011), M("Red", **coat)), "Truck": ((.40, .008, .008), M("Truck", "fire_coat.jpg", rough=.16, ior=1.75, glow=(1, .02, .02), power=.02)), "White": ((.78, .77, .74), M("White", **coat)),
        "Glass": ((.8, .8, .8), M("Glass", "fire_window.jpg", rough=.045, ior=2.0, glow_tex=True, power=1.1)), "CarGlass": ((.012, .016, .018), M("CarGlass", rough=.03, ior=1.9)),
        "Blind": ((.66, .66, .62), M("Blind", **coat)), "Alu": ((.62, .63, .64), M("Alu", **metal)), "Steel": ((.40, .42, .43), M("Steel", **coat)), "Wheel": ((.75, .76, .77), M("Wheel", **metal)),
        "Chrome": ((.80, .81, .82), M("Chrome", rough=.10, metal=1)), "Silver": ((.80, .81, .83), M("Silver", rough=.2, metal=1)), "Gold": ((.78, .52, .17), M("Gold", rough=.34, metal=.55)),
        "Light": ((.90, .89, .84), M("Light", rough=.3, glow=(1, .95, .82), power=1.4)), "RedLamp": ((.50, .010, .008), M("RedLamp", rough=.12, ior=1.7, glow=(1, .03, .02), power=.8)), "Amber": ((.65, .22, .01), M("Amber", rough=.15, glow=(1, .4, .02), power=.2)),
        "Yellow": ((.68, .44, .02), M("Yellow", **coat)), "Ink": ((.020, .020, .022), M("Ink", rough=.55)), "Seal": ((.10, .10, .095), M("Seal", rough=.8)), "Tire": ((.022, .022, .023), M("Tire", rough=.88)),
        "Cloth": (W, M("Cloth", rough=.95)), "Paint": (W, M("Paint", rough=.6)), "Banner": ((.38, .010, .012), M("Banner", rough=.92)), "Cork": ((.34, .21, .11), M("Cork", rough=1)), "Cone": ((.70, .10, .012), M("Cone", **coat)), "Leaf": (W, M("Leaf", rough=.7, solid=False)),
        "Grime": (W, M("Grime", "fire_grime.png", rough=.95, blend=True)), "YellowMark": (W, M("YellowMark", "fire_worn.png", rough=.85, blend=True)), "Mark": (W, M("Mark", "fire_worn.png", rough=.85, blend=True)),
    }
    for n, g in k.G.items():
        g.c = [np.concatenate(g.c) * A(table[n][0]) / (1 if any(x.type == "TEX_IMAGE" for x in table[n][1].node_tree.nodes) else rl.BASE)]
        if n not in ("Grime", "YellowMark", "Mark", "Leaf"):
            rl.cut(g, .5)
    lamps = [A([(a + b) / 2, y + d, F1 - .46]) for a, b in BAYS for y in (2.2, 5.4) for d in (-.5, .5)]
    rl.bake(k.G, ("Grime", "YellowMark", "Mark", "Light"), lambda p: X0 < p[0] < GX and .1 < p[1] < DEP - .8 and p[2] < F1 - .2, lamps)
    objs = [g.obj("Fire_" + n, table[n][1]) for n, g in k.G.items()]
    path = os.path.join(k.ROOT, "city", "models", "city_fire_station.glb")
    bp.export(objs, path)
    print("[FIRE]", {o.name[5:]: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs})
    print(f"[FIRE] 合計 {sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)}  {os.path.getsize(path) / 1e6:.2f} MB")
    for im in bpy.data.images:
        if im.source == "FILE":
            im.pack()
    bpy.context.preferences.filepaths.save_version = 0
    bp.save_blend(os.path.join(HERE, "fire_station.blend"))


if __name__ == "__main__":
    main()
