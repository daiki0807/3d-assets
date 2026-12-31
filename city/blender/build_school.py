"""木造校舎の「さくら小学校」を作る（Blender 5.x）。下見板の壁・赤茶の瓦屋根・時計のある玄関・鐘の塔・校門と前庭。

使い方: blender --background --python city/blender/build_school.py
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
from build_sento import A, UP, beam, box, bp, disc, fbm, flat, geo, grid, normal_from, pipe, plain, ramp, smooth, text, unit  # noqa: E402

# ---------------------------------------------------------------- 寸法
BX, BY = 13.0, 7.6  # 校舎の幅の半分と奥行き（正面の壁は y=0）
WX, WY = 3.1, -2.2  # 玄関棟の幅の半分と、前への出
F0, F1, WT = .5, 3.75, 7.05  # 1階の床、2階の床、壁の上
OUT, EZ, PITCH = .75, 7.0, .60  # 軒の出、軒先の高さ、屋根の傾き
GATE = -7.0  # 校門の線
WHITE, BROWN = (1, 1, 1), (.62, .58, .55)


# ---------------------------------------------------------------- 画像
def textures():
    r = np.random.default_rng(21)
    n = 512
    gy, gx = np.meshgrid(np.arange(n) / n, np.arange(n) / n, indexing="ij")
    # 下見板：1m に6段。下の板の上に重なるので、段の下端が手前に出る
    row, v = np.floor(gy * 6).astype(int), (gy * 6) % 1
    grain = .6 * fbm(r, n, 1.5, 70) + .4 * fbm(r, n, 5, 160)
    shift = r.uniform(0, 1, 6)[row]
    butt = np.exp(-((((gx + shift) % 1) - .5) / .0022) ** 2)  # 板の継ぎ目
    nail = np.exp(-(((((gx + shift) * 2) % 1 - .5) / .008) ** 2 + ((v - .16) / .045) ** 2))
    tone = r.uniform(.86, 1.12, 6)[row]
    ao = .5 + .5 * smooth(1 - v, .0, .16)  # 上の板の影
    c = ramp(grain, [(.1, (.20, .125, .08)), (.5, (.335, .215, .14)), (.9, (.46, .315, .215))])
    c = c * (tone * ao * (1 - .5 * butt) * (1 - .45 * nail))[..., None]
    bp.save("school_board", c)
    bp.save("school_board_n", normal_from((1 - v) * .5 + grain * .10 - butt * .2, 7), data=True)
    # 赤茶の桟瓦：横4枚×縦4段（1.06m×0.96m）
    u, v = (gx * 4) % 1, (gy * 4) % 1
    wave = np.where(u < .72, -.5 * np.sin(math.pi * u / .72) ** .8, np.sin(math.pi * np.clip((u - .72) / .28, 0, 1)) ** .7)
    ti = (np.floor(gx * 4) * 7 + np.floor(gy * 4) * 3).astype(int) % 16
    t = np.clip(r.uniform(.2, .8, 16)[ti] + .3 * (fbm(r, n, 12, 12) - .5), 0, 1)
    ao = (smooth(1 - v, .0, .14) * .6 + .4) * (1 - .35 * smooth(-wave, .1, .5)) * (1 - .4 * np.exp(-((u - .72) / .025) ** 2))
    c = ramp(t, [(.0, (.33, .145, .10)), (.5, (.43, .20, .135)), (1, (.52, .275, .19))])
    bp.save("school_kawara", c * (ao * (.93 + .14 * fbm(r, n, 80, 80)))[..., None])
    bp.save("school_kawara_n", normal_from(wave * .5 + (1 - v) * .55, 11), data=True)
    # れんが（1m に横4・縦14 段の長手積み）
    row = np.floor(gy * 14)
    q = gx * 4 + (row % 2) * .5
    u, v = q % 1, (gy * 14) % 1
    joint = np.maximum(1 - smooth(np.minimum(u, 1 - u), .012, .035), 1 - smooth(np.minimum(v, 1 - v), .05, .13))
    tone = r.uniform(0, 1, (14, 4))[row.astype(int), (np.floor(q) % 4).astype(int)]
    c = ramp(tone, [(0, (.30, .12, .085)), (.6, (.46, .20, .14)), (1, (.56, .29, .20))]) * (.82 + .36 * fbm(r, n, 60, 60)[..., None])
    bp.save("school_brick", c * (1 - joint[..., None]) + .58 * joint[..., None])
    bp.save("school_brick_n", normal_from(-joint + .15 * fbm(r, n, 90, 90), 3), data=True)
    # 校庭の土
    a, b = fbm(r, n, 4, 4), fbm(r, n, 170, 170)
    bp.save("school_sand", ramp(.5 * a + .5 * b, [(.2, (.60, .52, .40)), (.5, (.70, .62, .49)), (.85, (.78, .70, .57))]))


# ---------------------------------------------------------------- 屋根
def roof_sheet(P, L, th=.13, tile=(1.06, .96), edge=True):
    """P[i][j]：i は軒→棟、j は軒に沿う向き。L[i] は軒からの斜面の長さ。上向きの面を自動で選ぶ"""
    P = np.asarray(P, float)
    n = np.cross(P[0, -1] - P[0, 0], P[-1, 0] - P[0, 0])
    along = unit(P[0, -1] - P[0, 0])
    UV = [[(np.dot(q, along) / tile[0], l / tile[1]) for q in row] for row, l in zip(P, L)]
    up = n[2] > 0
    grid("Kawara", P, UV, flip=not probe(P, up))
    grid("White", P - UP * th, UV, col=(.62, .60, .56), flip=probe(P, up))
    if edge:
        for a, b in zip(P[0][:-1], P[0][1:]):
            beam("KawaraPlain", a - UP * .06, b - UP * .06, .05, .12)


def probe(P, _):
    """grid() の既定の向きが上向きになるか"""
    a, b, c = P[0][0], P[0][1], P[1][1]
    return np.cross(b - a, c - a)[2] > 0


def ridge(pts, w, layers, cap):
    pts = np.asarray(pts, float)
    for i in range(layers):
        for a, b in zip(pts[:-1], pts[1:]):
            o = UP * (.02 + i * .06)
            beam("KawaraPlain", a + o, b + o, w - i * .03, .052, (1, 1, 1) if i % 2 else (.76, .76, .76))
    pipe("KawaraPlain", pts + UP * (.02 + layers * .06 + cap * .2), cap, 10)


def cap_tile(p, d, s=1.0):
    """棟の端の丸い飾り瓦"""
    p, d = A(p, float), unit(A(d, float))
    pipe("KawaraPlain", [p - d * .1, p + d * .06], .2 * s, 16)
    pipe("KawaraPlain", [p + d * .06, p + d * .09], .13 * s, 16, (1.25, 1.2, 1.2))


HALF = BY / 2 + OUT  # 軒から棟までの水平距離
CY = BY / 2
TOP = EZ + HALF * PITCH


def main_roof():
    ex = BX + OUT
    ds = np.linspace(0, HALF, 9)
    sl = math.hypot(1, PITCH)
    for f in (-1, 1):  # 正面と裏
        roof_sheet([[(x, CY + f * (HALF - d), EZ + d * PITCH) for x in np.linspace(-(ex - d), ex - d, 29)] for d in ds], ds * sl)
    for s in (-1, 1):  # 両わき（寄棟）
        roof_sheet([[(s * (ex - d), y, EZ + d * PITCH) for y in np.linspace(CY - (HALF - d), CY + (HALF - d) + 1e-4, 13)] for d in ds], ds * sl)
        ridge([(s * (ex - HALF), CY, TOP)] + [(s * (ex - HALF + a), CY - a, TOP - a * PITCH) for a in np.linspace(.3, HALF - .05, 7)], .24, 2, .075)
        ridge([(s * (ex - HALF), CY, TOP)] + [(s * (ex - HALF + a), CY + a, TOP - a * PITCH) for a in np.linspace(.3, HALF - .05, 7)], .24, 2, .075)
        cap_tile((s * (ex - .02), -OUT + .02, EZ + .13), (s, -1, 0), .8)
        cap_tile((s * (ex - .02), BY + OUT - .02, EZ + .13), (s, 1, 0), .8)
        cap_tile((s * (ex - HALF + .12), CY, TOP + .25), (s, 0, 0), 1.1)
    ridge([(-(ex - HALF), CY, TOP), (ex - HALF, CY, TOP)], .36, 4, .09)
    # 軒天（白い板）と、たる木、雨どい
    box("White", -ex + .05, ex - .05, -OUT + .05, BY + OUT - .05, EZ - .16, EZ - .13, (.7, .68, .64))
    for x in np.arange(-ex + .25, ex, .45):
        for y0, y1 in ((-OUT + .06, 0), (BY, BY + OUT - .06)):
            if not (y0 < 0 and abs(x) < WX):
                box("White", x - .03, x + .03, y0, y1, EZ - .24, EZ - .15, (.82, .80, .76))
    for y in np.arange(.1, BY, .45):
        for s in (-1, 1):
            a, b = sorted((s * BX, s * (ex - .06)))
            box("White", a, b, y - .03, y + .03, EZ - .24, EZ - .15, (.82, .80, .76))
    g = EZ - .07
    for a, b in (((-ex - .05, -OUT - .05), (-WX - .7, -OUT - .05)), ((WX + .7, -OUT - .05), (ex + .05, -OUT - .05)), ((-ex - .05, BY + OUT + .05), (ex + .05, BY + OUT + .05)),
                 ((-ex - .05, -OUT - .05), (-ex - .05, BY + OUT + .05)), ((ex + .05, -OUT - .05), (ex + .05, BY + OUT + .05))):
        pipe("Gutter", [(*a, g), (*b, g)], .062, 8, (.9, .9, .9))
    for s in (-1, 1):
        for y, w in ((-OUT - .05, -.07), (BY + OUT + .05, BY + .07)):
            x = s * (BX - .22)
            pipe("Gutter", [(x, y, g), (x, y, g - .12), (x, w, g - .55), (x, w, .12)], .042, 8, (.85, .85, .85))
            for z in (1.2, 3.2, 5.2):
                pipe("Gutter", [(x, w, z - .03), (x, w, z + .03)], .055, 8, (.6, .6, .6))


# ---------------------------------------------------------------- 壁と窓
wall_shade = lambda z: .74 + .26 * float(smooth(z, .3, 1.5)) - .22 * float(smooth(z, 6.0, 7.1))


def put(axis, at, out):
    """壁にはり付ける箱。t0→t1 は壁からの出"""
    def f(m, a, b, z0, z1, t0, t1, col=WHITE, **kw):
        lo, hi = sorted((at + out * t0, at + out * t1))
        box(m, *((a, b, lo, hi) if axis == 0 else (lo, hi, a, b)), z0, z1, col, **kw)
    return f


def window(axis, at, out, a, b, z0, z1, n=4, curtain=0, bars=(1, 2), hood=True):
    """木の引き違い窓。n 枚の建具を互いちがいに出し、奥にカーテンを見せる"""
    B = put(axis, at, out)
    B("Glass", a, b, z0, z1, 0, .015)
    w = (b - a) / n
    if curtain:  # 両はしに寄せたカーテン
        for lo, hi in ((a, a + w * curtain), (b - w * curtain, b)):
            m = max(4, int((hi - lo) / .055))
            for i in range(m):
                p, q = lo + (hi - lo) * i / m, lo + (hi - lo) * (i + 1) / m
                B("Curtain", p, q, z0 + .03, z1, .015, .018 + .012 * (i % 2), A(WHITE) * (.86 if i % 2 else .68))
    fr = .085
    B("White", a - fr, a, z0 - fr, z1 + fr, 0, .13, (.94, .93, .90))
    B("White", b, b + fr, z0 - fr, z1 + fr, 0, .13, (.94, .93, .90))
    B("White", a, b, z1, z1 + fr, 0, .13, (.94, .93, .90))
    B("White", a - fr - .05, b + fr + .05, z0 - fr, z0, 0, .19, (.98, .97, .94))  # 窓台
    if hood:  # 小さなひさし
        B("KawaraPlain", a - fr - .08, b + fr + .08, z1 + fr + .02, z1 + fr + .05, 0, .30, (1, 1, 1))
        B("White", a - fr - .04, b + fr + .04, z1 + fr - .02, z1 + fr + .02, 0, .26, (.8, .78, .74))
    for i in range(n):
        p, q = a + w * i, a + w * (i + 1)
        t = .045 if i % 2 else .075
        s = .042
        for u0, u1, v0, v1 in ((p, p + s, z0, z1), (q - s, q, z0, z1), (p + s, q - s, z0, z0 + .07), (p + s, q - s, z1 - s, z1)):
            B("White", u0, u1, v0, v1, .02, t, (.97, .96, .93))
        for j in range(1, bars[0] + 1):
            x = p + (q - p) * j / (bars[0] + 1)
            B("White", x - .011, x + .011, z0 + .07, z1 - s, .025, t - .012, (.92, .91, .88))
        for j in range(1, bars[1] + 1):
            z = z0 + (z1 - z0) * j / (bars[1] + 1)
            B("White", p + s, q - s, z - .011, z + .011, .025, t - .010, (.92, .91, .88))


def wall(axis, at, out, a, b, top=WT, corners=True):
    t = .18
    B = put(axis, at, out)
    B("Stone", a - .04, b + .04, 0, F0, -t, .06, (.95, .95, .95), tile=2)
    B("Board", a, b, F0, top, -t, 0, shade=wall_shade, seg=7, grain=2)
    B("White", a, b, F0, F0 + .14, -.02, .035, (.86, .84, .80))  # 土台
    B("White", a, b, F1 - .16, F1 + .08, -.02, .05, (.95, .93, .89))  # 階の境
    B("White", a, b, F1 + .08, F1 + .11, -.02, .10, (.98, .96, .92))
    B("White", a, b, top - .30, top, -.02, .045, (.80, .78, .74))
    if corners:
        for p, q in ((a, a + .16), (b - .16, b)):
            B("White", p, q, F0, top, -.02, .05, (.95, .93, .89))
    for x in np.arange(a + 1.4, b - .8, 3.3):  # 床下の風抜き
        B("Dark", x, x + .5, .16, .36, 0, .065)
        for i in range(6):
            B("Metal", x + .05 + i * .08, x + .07 + i * .08, .16, .36, .06, .08, (.7, .7, .7))


W1, W2 = (1.28, 3.08), (4.62, 6.42)  # 窓の高さ（1階・2階）


def body():
    cur = [.55, .8, .35, .7, .45, .9, .6, .3, .75, .5]
    c = 0
    for s in (-1, 1):
        a, b = sorted((s * WX, s * BX))
        wall(0, 0, -1, a, b)
        for i in range(3):
            m = s * (WX + .12 + 3.22 * (i + .5))
            for z0, z1 in (W1, W2):
                window(0, 0, -1, m - 1.34, m + 1.34, z0, z1, 4, cur[c % 10])
                c += 1
            if i:  # 教室の境の柱
                x = s * (WX + .12 + 3.22 * i)
                box("White", x - .06, x + .06, -.05, .02, F0, WT - .02, (.90, .88, .84))
        wall(1, s * BX, s, 0, BY)
        for y in (1.95, 5.65):
            for z0, z1 in (W1, W2):
                window(1, s * BX, s, y - .95, y + .95, z0, z1, 3, cur[c % 10] * .8)
                c += 1
    wall(0, BY, 1, -BX, BX)
    for i in range(8):  # 裏：ろうかの窓
        m = -BX + 1.7 + i * (2 * BX - 3.4) / 7
        for j, (z0, z1) in enumerate((W1, W2)):
            if j == 0 and i == 5:
                door(m)
            else:
                window(0, BY, 1, m - 1.05, m + 1.05, z0, z1, 3)


def door(x):
    """裏の出入り口"""
    B = put(0, BY, 1)
    B("White", x - .95, x + .95, F0, 2.75, 0, .10, (.88, .86, .82))
    for s in (-1, 1):
        p, q = sorted((x + s * .03, x + s * .85))
        B("Board", p, q, F0 + .04, 1.35, .1, .14, (1.1, 1.05, 1), grain=0)
        B("Glass", p + .07, q - .07, 1.45, 2.6, .1, .115)
        for u0, u1, v0, v1 in ((p, p + .07, 1.35, 2.68), (q - .07, q, 1.35, 2.68), (p, q, 1.35, 1.45), (p, q, 2.6, 2.68), (p + .07, q - .07, 2.0, 2.03)):
            B("Board", u0, u1, v0, v1, .1, .14, (1.1, 1.05, 1), grain=2)
    for i, h in enumerate((.42, .28, .14)):
        box("Stone", x - 1.2, x + 1.2, BY, BY + .45 + i * .3, h - .14 if i < 2 else 0, h, (1.05, 1.05, 1.05), tile=1.3)
    beam("KawaraPlain", (x - 1.3, BY + .45, 3.0), (x + 1.3, BY + .45, 3.0), .95, .06)
    for s in (-1, 1):
        beam("White", (x + s * 1.1, BY, 2.6), (x + s * 1.1, BY + .8, 2.96), .07, .07, (.9, .88, .84))


# ---------------------------------------------------------------- 玄関棟
GE, GH = 7.45, WX + .62  # 玄関棟の軒の高さと、屋根の幅の半分
GT = GE + GH * .68


def hall():
    # 壁（正面・両わき）。三角の部分まで板を張る
    wall(0, WY, -1, -WX, WX, top=GE + .1)
    for s in (-1, 1):
        wall(1, s * WX, s, WY, .1, top=GE + .1, corners=False)
        box("White", *sorted((s * WX, s * (WX + .05))), WY, WY + .16, F0, GE, (.95, .93, .89))
        for z0, z1 in (W1, W2):
            window(1, s * WX, s, WY + .55, WY + 1.65, z0, z1, 2)
    y = WY
    V = [(-WX, y, GE), (WX, y, GE), (0, y, GE + WX * .68 + .3)]
    flat("Board", V, [(0, 1, 2)], [(p[0], p[2]) for p in V], (.95, .95, .95))
    box("White", -WX, WX, y - .06, y, GE - .02, GE + .16, (.95, .93, .89))
    # 屋根
    sl = math.hypot(1, .68)
    y0, y1 = WY - .62, CY
    ds = np.linspace(0, GH, 7)
    for s in (-1, 1):
        P = [[(s * (GH - d), yy, GE - .02 + d * .68) for yy in np.linspace(y0, y1, 13)] for d in ds]
        roof_sheet(P, ds * sl)
        for a, b in zip(P[:-1], P[1:]):  # 破風板
            for w, t, o, col in ((.30, .06, 0, (.98, .96, .92)), (.08, .10, .09, (.80, .78, .74))):
                beam("White", A(a[0]) - UP * (.10 + w / 2 - o), A(b[0]) - UP * (.10 + w / 2 - o), t, w, col)
        for yy in np.arange(y0 + .3, -.3, .42):
            beam("White", (s * WX, yy, GE + .23), (s * (GH - .05), yy, GE - .13), .06, .08, (.82, .80, .76))
        cap_tile((s * (GH - .04), y0 + .2, GE + .12), (s, 0, 0), .7)
        pipe("Gutter", [(s * (GH + .05), y0, GE - .08), (s * (GH + .05), -OUT - .1, GE - .08)], .062, 8, (.9, .9, .9))
    ridge([(0, y0, GT + .02), (0, y1, GT + .02)], .34, 4, .09)
    cap_tile((0, y0 - .03, GT + .24), (0, -1, 0), 1.25)
    # 時計
    clock((0, y - .05, GE + 1.02), .64)
    # 2階の窓（3つ並び）と、校章
    for m, h in ((-1.95, .72), (0, .98), (1.95, .72)):
        window(0, y, -1, m - h, m + h, 4.72, 6.42, 2 if h < .9 else 3, .4)
    text("White", "さくら小学校", .50, lambda a, b, c: (a * 1.12, y - .06 - c, GE - .36 + b), depth=.05, font=1)


def clock(c, r):
    c = A(c, float)
    f = A([0, -1, 0.])
    pipe("White", [c + f * .0, c + f * .07], r + .10, 40, (.92, .90, .86))
    pipe("Brass", [c + f * .07, c + f * .10], r + .03, 40)
    pipe("Face", [c + f * .10, c + f * .108], r - .02, 40)
    for i in range(12):
        a = i * math.tau / 12
        if i % 3:
            d = A([math.sin(a), 0, math.cos(a)])
            beam("Ink", c + d * (r * .78) + f * .115, c + d * (r * .90) + f * .115, .035, .02)
        else:
            o = c + A([math.sin(a), 0, math.cos(a)]) * r * .76
            text("Ink", str(i or 12), .22, lambda x, y, z, o=o: (o[0] + x, o[1] - .108 - z, o[2] + y), depth=.012, font=1)
    for a, l, w in ((math.tau * (8 + 15 / 60) / 12, .32, .055), (math.tau / 4, .50, .036)):  # 8時15分
        d = A([math.sin(a), 0, math.cos(a)])
        q = c + f * (.13 if l < .4 else .145)
        s = A([d[2], 0, -d[0]]) * w / 2
        V = [q - d * .1 - s, q - d * .1 + s, q + d * l + s * .5, q + d * l - s * .5]
        n = np.cross(V[1] - V[0], V[2] - V[0])
        flat("Ink", V, [(0, 1, 2, 3) if n[1] < 0 else (3, 2, 1, 0)])
    pipe("Brass", [c + f * .10, c + f * .16], .035, 12)


PX, PY, PE = 2.35, -4.55, 3.32  # 玄関ポーチ


def porch():
    for i, (d, h) in enumerate(((0, .5), (.32, .34), (.64, .17))):
        box("Stone", -2.75 - d * .5, 2.75 + d * .5, PY - .28 - d, WY, 0, h, A(WHITE) * (1.02 + .05 * i), tile=1.4)
    for s in (-1, 1):
        for x, w in ((s * PX, .15), (s * (PX - .42), .10)):
            y = PY
            box("Stone", x - w - .05, x + w + .05, y - w - .05, y + w + .05, .5, .68, (1.12, 1.12, 1.12), bevel=.02)
            box("White", x - w, x + w, y - w, y + w, .68, PE - .1, (.97, .95, .91), bevel=.03)
            box("White", x - w - .04, x + w + .04, y - w - .04, y + w + .04, PE - .42, PE - .34, (.92, .9, .86))
        beam("White", (s * PX, PY, PE - .2), (s * PX, WY, PE - .2), .16, .22, (.92, .90, .86))
        # 柱と梁のすみの曲がった板
        pts = [A([s * (PX - .55 - .75 * math.sin(t)), PY, PE - .32 - .62 * (1 - math.sin(t))]) + A([s * .12, 0, 0]) * math.cos(t) for t in np.linspace(0, math.pi / 2, 7)]
        for a, b in zip(pts[:-1], pts[1:]):
            beam("White", a, b, .07, .07, (.93, .91, .87))
    beam("White", (-PX - .2, PY, PE - .2), (PX + .2, PY, PE - .2), .18, .24, (.96, .94, .90))
    box("White", -PX - .1, PX + .1, PY, WY, PE - .10, PE - .07, (.74, .72, .68))
    hw, y0 = PX + .5, PY - .5
    ds = np.linspace(0, hw, 5)
    for s in (-1, 1):
        P = [[(s * (hw - d), yy, PE - .02 + d * .42) for yy in np.linspace(y0, WY, 6)] for d in ds]
        roof_sheet(P, ds * math.hypot(1, .42), .09)
        for a, b in zip(P[:-1], P[1:]):
            beam("White", A(a[0]) - UP * .19, A(b[0]) - UP * .19, .05, .20, (.98, .96, .92))
        cap_tile((s * (hw - .03), y0 + .15, PE + .1), (s, 0, 0), .55)
    top = PE - .02 + hw * .42
    ridge([(0, y0, top), (0, WY, top)], .24, 2, .07)
    cap_tile((0, y0 - .02, top + .13), (0, -1, 0), .9)
    V = [(-PX - .15, PY - .02, PE - .08), (PX + .15, PY - .02, PE - .08), (0, PY - .02, top - .10)]
    flat("White", V, [(0, 1, 2)], col=(.9, .88, .84))
    # 校章（桜の花）
    o = A([0, PY - .05, PE + .40])
    for i in range(5):
        a = i * math.tau / 5
        d, e = A([math.sin(a), 0, math.cos(a)]), A([math.cos(a), 0, -math.sin(a)])
        q = [o + d * r_ + e * w_ for r_, w_ in ((.05, 0), (.17, .10), (.27, .085), (.31, .035), (.265, 0), (.31, -.035), (.27, -.085), (.17, -.10))]
        n = len(q)
        V = [p + A([0, -.045, 0]) for p in q] + q + [o + d * .17 + A([0, -.06, 0])]
        F = [(2 * n, j, (j + 1) % n) for j in range(n)] + [(j, n + j, n + (j + 1) % n, (j + 1) % n) for j in range(n)]
        nn = np.cross(V[1] - V[0], V[2] - V[0])
        F = F if np.cross(V[0] - V[2 * n], V[1] - V[2 * n])[1] < 0 else [f_[::-1] for f_ in F]
        flat("Brass", V, F)
    pipe("Brass", [o, o + A([0, -.08, 0])], .055, 12)
    # とびら：両開き2組と、上の明かり窓
    B = put(0, WY, -1)
    B("White", -1.95, 1.95, .5, 3.12, 0, .09, (.90, .88, .84))
    for m in (-.93, .93):
        for s in (-1, 1):
            p, q = sorted((m + s * .015, m + s * .86))
            B("Door", p, q, .54, 1.30, .09, .14)
            B("Door", p + .10, q - .10, .66, 1.18, .14, .155, (1.2, 1.2, 1.2))
            B("Glass", p + .1, q - .1, 1.30, 2.42, .09, .105)
            for u0, u1, v0, v1 in ((p, p + .1, 1.3, 2.5), (q - .1, q, 1.3, 2.5), (p + .1, q - .1, 2.42, 2.5), (p + .1, q - .1, 1.66, 1.69), (p + .1, q - .1, 2.04, 2.07), ((p + q) / 2 - .014, (p + q) / 2 + .014, 1.3, 2.42)):
                B("Door", u0, u1, v0, v1, .09, .14)
            h = m + s * .10
            pipe("Brass", [(h, WY - .20, 1.18), (h, WY - .20, 1.52)], .016, 8)
            for z in (1.2, 1.5):
                pipe("Brass", [(h, WY - .14, z), (h, WY - .20, z)], .012, 6)
        B("Glass", m - .86, m + .86, 2.62, 3.02, .09, .10)
        for x in np.linspace(m - .86, m + .86, 5):
            B("White", x - .016, x + .016, 2.62, 3.02, .09, .125, (.96, .94, .9))
    # げんかんマット、かさ立て、つり下げ電灯
    box("Mat", -1.5, 1.5, WY - 1.25, WY - .35, .5, .52)
    for x in (-2.35,):
        for a in (0, .5):
            box("Metal", x - .02, x + .02, WY - .75 + a - .02, WY - .75 + a + .02, .5, 1.1)
        for z in (.62, 1.08):
            beam("Metal", (x, WY - .77, z), (x, WY - .23, z), .3, .025)
        for i, c in enumerate(((.85, .72, .08), (.10, .28, .62), (.72, .10, .10))):
            yy = WY - .66 + i * .16
            pipe("Paint", [(x, yy, .53), (x, yy, .60), (x, yy, 1.12)], [.012, .05, .035], 8, c)
            pipe("Paint", [(x, yy, 1.12), (x, yy, 1.32), (x + .03, yy, 1.36), (x + .06, yy, 1.32)], .012, 6, c)
    pipe("Metal", [(0, -3.4, PE - .1), (0, -3.4, PE - .34)], .012, 6)
    k.ball("Lamp", (0, -3.4, PE - .46), .15)


# ---------------------------------------------------------------- 鐘の塔
def tower():
    r, z0, z1, z2 = .92, TOP - .75, TOP + .72, TOP + 2.35
    y = CY
    box("Board", -r, r, y - r, y + r, z0, z1, grain=2, shade=lambda z: 1.0)
    box("White", -r - .08, r + .08, y - r - .08, y + r + .08, z1, z1 + .10, (.96, .94, .9))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x_, y_ = sx * (r - .11), y + sy * (r - .11)
            box("White", x_ - .10, x_ + .10, y_ - .10, y_ + .10, z1 + .1, z2, (.96, .94, .9), bevel=.02)
            box("White", sx * r - .07, sx * r + .07, y + sy * r - .07, y + sy * r + .07, z0, z1, (.95, .93, .89))
    # 手すりと、上のアーチ
    for ax in (0, 1):
        for s in (-1, 1):
            def P(u, z, o=0):
                return (u, y + s * (r - .11 + o), z) if ax == 0 else (s * (r - .11 + o), y + u, z)
            for z in (z1 + .16, z1 + .56):
                beam("White", P(-r + .2, z), P(r - .2, z), .06, .06, (.96, .94, .9))
            for u in np.linspace(-r + .3, r - .3, 7):
                p = P(u, 0)
                box("White", p[0] - .018, p[0] + .018, p[1] - .018, p[1] + .018, z1 + .16, z1 + .56, (.92, .9, .86))
            t = np.linspace(0, math.pi, 13)
            arc = [(-(r - .2) * math.cos(a), z2 - .50 + .36 * math.sin(a)) for a in t]
            for face, o in ((1, .07), (-1, -.05)):
                V = [P(u, z, o) for u, z in arc] + [P(u, z2, o) for u, _ in arc]
                F = [(i, i + 1, 14 + i, 13 + i) for i in range(12)]
                n = np.cross(A(V[1]) - A(V[0]), A(V[14]) - A(V[0]))
                want = s * face
                flat("White", V, F if n[1 if ax == 0 else 0] * want > 0 else [f[::-1] for f in F], col=(.93, .91, .87))
    box("White", -r - .06, r + .06, y - r - .06, y + r + .06, z2, z2 + .12, (.96, .94, .9))
    box("White", -r - .30, r + .30, y - r - .30, y + r + .30, z2 + .12, z2 + .17, (.80, .78, .74))
    # 銅板の屋根（すそが少し広がる）
    prof = [(r + .36, 0), (r + .10, .16), (r - .24, .48), (r - .55, .95), (.10, 1.62)]
    zz = z2 + .15
    for q in range(4):
        c, s_ = [(1, 0), (0, 1), (-1, 0), (0, -1)][q]
        P = [[(c * w - s_ * u * w, y + s_ * w + c * u * w, zz + h) for u in np.linspace(-1, 1, 5)] for w, h in prof]
        P = A(P)
        L = np.concatenate([[0], np.cumsum([math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(prof[:-1], prof[1:])])])
        UV = [[(u * w / 1.5, l / 1.5) for u in np.linspace(-1, 1, 5)] for (w, _), l in zip(prof, L)]
        grid("Copper", P, UV, flip=not probe(P, 0))
        for a, b in zip(P[:-1], P[1:]):
            pipe("Copper", [a[0] + UP * .01, b[0] + UP * .01], .035, 6, (.85, .85, .85), cap=False)
    # 風見（にわとりの代わりに、つばめ形の矢）
    t = zz + 1.6
    pipe("Brass", [(0, y, t - .05), (0, y, t + .05), (0, y, t + .14), (0, y, t + .22)], [.11, .13, .08, .03], 12)
    pipe("Metal", [(0, y, t + .2), (0, y, t + 1.15)], .018, 6)
    for d in ((1, 0), (0, 1)):
        beam("Metal", (-.26 * d[0], y - .26 * d[1], t + .52), (.26 * d[0], y + .26 * d[1], t + .52), .02, .02)
    w = [(-.5, .0), (-.62, .13), (-.42, .10), (-.30, .02), (.30, .02), (.30, .09), (.52, 0), (.30, -.09), (.30, -.02), (-.30, -.02), (-.42, -.10), (-.62, -.13)]
    V = [(a * .9, y + a * .35 + e, t + .98 + b) for e in (-.012, .012) for a, b in w]
    tri = [(0, 1, 2), (0, 2, 3), (0, 3, 9), (0, 9, 10), (0, 10, 11), (3, 4, 8, 9), (5, 6, 4), (4, 6, 8), (8, 6, 7)]
    flat("Metal", V, tri + [f[::-1] for f in tri] + [tuple(12 + i for i in f) for f in tri] + [tuple(12 + i for i in f[::-1]) for f in tri], col=(.5, .5, .5))
    # 鐘
    c = z2 - .28
    prof = [(.03, 0), (.12, -.02), (.17, -.12), (.19, -.32), (.24, -.48), (.31, -.58), (.30, -.62)]
    pipe("Brass", [(0, y, c + h) for _, h in prof], [q for q, _ in prof], 20)
    beam("Board", (-r + .15, y, c + .07), (r - .15, y, c + .07), .12, .12)
    k.ball("Metal", (0, y, c - .63), .06)
    box("Dark", -r + .02, r - .02, y - r + .02, y + r - .02, z1 + .09, z1 + .11)


# ---------------------------------------------------------------- 校門と前庭
def tulip(x, y, z, h, col, r):
    d = unit(A([r.uniform(-.12, .12), r.uniform(-.12, .12), 1]))
    p = A([x, y, z])
    bp.tube(geo("Leaf"), A([p, p + d * h]), A([.006, .005]), 5, (.16, .30, .09), (1, 1))
    a0 = r.uniform(0, 6)
    for i in range(2):
        a = a0 + i * 2.6
        o = A([math.cos(a), math.sin(a), 0])
        bp.leaf(geo("Leaf"), p, o * .35 + UP, o * -1 + UP * .3, h * .85, .045, (.10, .24, .07), (.22, .38, .15), fold=.25, curl=.3, nu=3, nv=4)
    for i in range(6):
        a = a0 + i * math.tau / 6
        o = A([math.cos(a), math.sin(a), 0])
        bp.leaf(geo("Leaf"), p + d * h + o * .012, o * (.42 if i % 2 else .30) + UP, o * -1 + UP * .3, .075, .05, A(col) * .75, col, fold=.1, curl=-.5, nu=3, nv=3)


COLS = [(.78, .06, .07), (.92, .62, .05), (.88, .30, .42), (.90, .86, .78), (.55, .14, .42)]


def yard():
    r = np.random.default_rng(5)
    box("Sand", -13.5, 13.5, GATE + .12, 0, -.05, .025, tile=3)
    # 門から玄関への石だたみ
    for i in range(5):
        for j in range(4):
            y = GATE + .15 + i * .33
            x = -1.32 + j * .66
            if y + .31 < PY - .92:
                box("Stone", x + .012, x + .648, y + .012, y + .318, 0, .045, A(WHITE) * r.uniform(.92, 1.12), tile=1.1)
    # 門柱・校名板・開いた鉄の門
    for s in (-1, 1):
        x = s * 2.3
        box("Brick", x - .28, x + .28, GATE - .28, GATE + .28, 0, 1.85, shade=lambda z: .8 + .2 * float(smooth(z, 0, .5)), seg=3, bevel=.02, grain=2)
        box("Stone", x - .34, x + .34, GATE - .34, GATE + .34, 0, .16, (1.05, 1.05, 1.05))
        box("Stone", x - .35, x + .35, GATE - .35, GATE + .35, 1.85, 1.97, (1.12, 1.12, 1.12), bevel=.03)
        box("Stone", x - .25, x + .25, GATE - .25, GATE + .25, 1.97, 2.03, (1.05, 1.05, 1.05), bevel=.03)
        k.ball("Lamp", (x, GATE, 2.19), .16)
        # 内側に開いた門
        gx = s * 1.98
        for z in (.18, .95, 1.42):
            beam("Iron", (gx, GATE + .32, z), (gx, GATE + 1.95, z), .035, .045)
        for i in range(13):
            y = GATE + .36 + i * .13
            pipe("Iron", [(gx, y, .18), (gx, y, 1.42 + .10 * math.sin(math.pi * i / 12))], .011, 5)
            if i % 2 == 0:
                k_ = 1.42 + .10 * math.sin(math.pi * i / 12)
                pipe("Iron", [(gx, y, k_), (gx, y, k_ + .035), (gx, y, k_ + .10)], [.012, .026, .003], 6)
        for q in np.linspace(GATE + .55, GATE + 1.7, 4):  # 丸い飾り
            t = np.linspace(0, math.tau, 13)
            pipe("Iron", [(gx, q + .13 * math.cos(a), 1.185 + .13 * math.sin(a)) for a in t], .010, 5, cap=False)
        # れんがの低い塀と鉄さく
        a, b = sorted((s * 2.58, s * 13.4))
        box("Brick", a, b, GATE - .13, GATE + .13, 0, .62, shade=lambda z: .8 + .2 * float(smooth(z, 0, .4)), seg=2, grain=2)
        box("Stone", a, b, GATE - .17, GATE + .17, .62, .70, (1.12, 1.12, 1.12))
        n = 5
        for i in range(n + 1):
            x_ = s * (2.75 + (13.25 - 2.75) * i / n)
            if i:
                box("Brick", x_ - .17, x_ + .17, GATE - .17, GATE + .17, .70, 1.28, grain=2)
                box("Stone", x_ - .21, x_ + .21, GATE - .21, GATE + .21, 1.28, 1.36, (1.12, 1.12, 1.12), bevel=.02)
        for z in (.80, 1.16):
            beam("Iron", (a, GATE, z), (b, GATE, z), .025, .035)
        for x_ in np.arange(a + .1, b, .14):
            box("Iron", x_ - .008, x_ + .008, GATE - .008, GATE + .008, .70, 1.24)
    # 校名の板（右の門柱）
    box("Brass", 2.3 - .15, 2.3 + .15, GATE - .30, GATE - .275, .52, 1.70)
    for i, ch in enumerate("さくら小学校"):
        text("Ink", ch, .165, lambda a, b, c, i=i: (2.3 + a, GATE - .302 - c, 1.60 - i * .195 + b), depth=.012)
    # 校舎ぞいの花だん（れんがのふち・チューリップ）
    for s in (-1, 1):
        a, b = sorted((s * 3.7, s * 12.6))
        for y0, y1, x0, x1 in ((-1.42, -1.30, a, b), (-.42, -.30, a, b), (-1.42, -.30, a - .12, a), (-1.42, -.30, b, b + .12)):
            box("Brick", x0, x1, y0, y1, 0, .22, grain=2)
        box("Soil", a, b, -1.30, -.42, 0, .17)
        for i, x in enumerate(np.arange(a + .16, b - .1, .215)):
            for j in range(3):
                g = int(((x - a) // 1.3)) + (0 if s < 0 else 2)
                tulip(x + r.uniform(-.05, .05), -1.14 + j * .27 + r.uniform(-.05, .05), .16, r.uniform(.26, .36), COLS[g % 5], r)
    # 1年生の青い植木ばち
    for i in range(7):
        x = -12.4 + i * .52
        y = -2.05
        pipe("Pot", [(x, y, .02), (x, y, .24), (x, y, .27), (x, y, .275)], [.115, .15, .165, .14], 14)
        pipe("Soil", [(x, y, .25), (x, y, .278)], .135, 12)
        for j in range(2):
            tulip(x + (j - .5) * .12, y + .01, .27, r.uniform(.22, .30), COLS[(i + j) % 5], r)
        box("Face", x - .05, x + .05, y - .165, y - .150, .12, .19)
    # 百葉箱
    x, y = -10.4, -4.5
    for a in (-1, 1):
        for b in (-1, 1):
            box("White", x + a * .30 - .035, x + a * .30 + .035, y + b * .30 - .035, y + b * .30 + .035, 0, 1.95, (.95, .95, .94))
    box("White", x - .32, x + .32, y - .32, y + .32, 1.08, 1.86, (.62, .62, .61))
    for i in range(9):
        z = 1.15 + i * .083
        for s in (-1, 1):
            beam("White", (x - .28, y + s * .335, z), (x + .28, y + s * .335, z), .05, .055, (1, 1, .99))
            beam("White", (x + s * .335, y - .28, z), (x + s * .335, y + .28, z), .05, .055, (1, 1, .99))
    for s in (-1, 1):
        q = [A([x + s * .52, y - .5, 1.90]), A([x + s * .52, y + .5, 1.90]), A([x, y + .5, 2.12]), A([x, y - .5, 2.12])]
        for o in (0, .03):
            V = [p + UP * o for p in q]
            n = np.cross(V[1] - V[0], V[2] - V[0])[2]
            flat("White", V, [(0, 1, 2, 3) if (n > 0) == (o > 0) else (3, 2, 1, 0)], col=(1, 1, .99))
        for yy in (y - .5, y + .5):
            beam("White", (x + s * .52, yy, 1.915), (x, yy, 2.135), .03, .04, (.96, .96, .95))
    flat("White", [(x - .32, y - .32, 1.86), (x + .32, y - .32, 1.86), (x, y - .32, 2.08)], [(0, 1, 2)])
    flat("White", [(x - .32, y + .32, 1.86), (x + .32, y + .32, 1.86), (x, y + .32, 2.08)], [(2, 1, 0)])
    # 鉄棒（低・中・高）
    y = -4.4
    xs, hs = (6.2, 7.7, 9.2, 10.7), (.95, 1.15, 1.35)
    for i, x in enumerate(xs):
        h = max(hs[max(0, i - 1)], hs[min(2, i)])
        pipe("Paint", [(x, y, 0), (x, y, h + .06)], .038, 10, (.10, .30, .55))
        pipe("Paint", [(x, y, h + .06), (x, y, h + .085)], .045, 10, (.85, .75, .15))
    for i, h in enumerate(hs):
        pipe("Metal", [(xs[i], y, h), (xs[i + 1], y, h)], .016, 8, (1.3, 1.3, 1.3))
    # 水飲み場
    x, y = 5.0, -3.0
    box("Stone", x - .9, x + .9, y - .32, y + .32, 0, .72, (1.05, 1.05, 1.05), tile=1.4, bevel=.02)
    box("Tile", x - .86, x + .86, y - .10, y + .05, .72, 1.08)
    box("Stone", x - .9, x + .9, y - .13, y + .08, 1.08, 1.13, (1.12, 1.12, 1.12))
    box("Dark", x - .8, x + .8, y - .29, y - .12, .715, .725)
    for i in range(4):
        q = x - .63 + i * .42
        pipe("Metal", [(q, y - .1, .97), (q, y - .19, .98), (q, y - .235, .95), (q, y - .24, .89)], .014, 7, (1.4, 1.4, 1.4))
        pipe("Metal", [(q, y - .17, .99), (q, y - .17, 1.04)], [.01, .024], 7, (1.4, 1.4, 1.4))
        pipe("Net", [(q + .10, y - .20, .74), (q + .10, y - .20, .79)], .035, 8)
    # 旗ざお（2本）
    for x, h in ((-5.1, 8.2), (-4.3, 7.4)):
        pipe("Metal", [(x, -4.9, 0), (x, -4.9, h)], [.045, .028], 10, (1.35, 1.35, 1.35))
        box("Stone", x - .16, x + .16, -5.06, -4.74, 0, .14, (1.1, 1.1, 1.1))
        k.ball("Brass", (x, -4.9, h + .05), .065)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    textures()
    main_roof(); body(); hall(); porch(); tower(); yard()
    T = lambda n, tex, rough, nor=True: bp.material("School_" + n, tex + ".jpg", tex + "_n.jpg" if nor else None, rough=rough, solid=True)
    P = lambda n, *a: plain("School_" + n, *a)
    mats = {
        "Kawara": T("Kawara", "school_kawara", .72), "Board": T("Board", "school_board", .8), "Brick": T("Brick", "school_brick", .85), "Sand": T("Sand", "school_sand", .95, False),
        "Stone": T("Stone", "sento_concrete", .85, False), "Copper": T("Copper", "sento_copper", .6), "Tile": T("Tile", "sento_tile", .3),
        "KawaraPlain": P("KawaraPlain", (.155, .045, .028), .65), "Gutter": P("Gutter", (.055, .10, .085), .55), "White": P("White", (.74, .71, .62), .65), "Glass": P("Glass", (.055, .085, .10), .16, 0, (1, .80, .5), .30),
        "Curtain": P("Curtain", (.66, .52, .30), .95, 0, (1, .80, .5), .10), "Brass": P("Brass", (.62, .43, .16), .38, .85), "Door": P("Door", (.05, .13, .10), .5), "Dark": P("Dark", (.02, .02, .02), .9),
        "Metal": P("Metal", (.40, .41, .42), .4, .6), "Iron": P("Iron", (.025, .045, .035), .5), "Face": P("Face", (.88, .86, .80), .5, 0, (1, .85, .6), .25), "Ink": P("Ink", (.02, .02, .025), .6),
        "Lamp": P("Lamp", (.92, .88, .78), .5, 0, (1, .78, .45), .9), "Mat": P("Mat", (.09, .16, .08), 1), "Paint": P("Paint", (1, 1, 1), .5), "Soil": P("Soil", (.09, .055, .035), 1),
        "Pot": P("Pot", (.05, .22, .55), .45), "Net": P("Net", (.85, .45, .08), .7), "Leaf": plain("Leaf", (1, 1, 1), .8),
    }
    objs = [g.obj("School_" + n, mats[n]) for n, g in k.G.items()]
    path = os.path.join(k.ROOT, "city", "models", "city_elementary_school.glb")
    bp.export(objs, path)
    for o in objs:
        print(f"[SCHOOL] {o.name:22} tris {sum(len(p.vertices) - 2 for p in o.data.polygons)}")
    print(f"[SCHOOL] 合計 {sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)}  {os.path.getsize(path) / 1e6:.2f} MB")
    for im in bpy.data.images:
        if im.source == "FILE":
            im.pack()
    bpy.context.preferences.filepaths.save_version = 0
    bp.save_blend(os.path.join(HERE, "elementary_school.blend"))


if __name__ == "__main__":
    main()
