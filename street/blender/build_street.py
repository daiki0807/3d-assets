"""道ばたの小物を作る（Blender 5.x）。自転車・駐輪場・ポスト・標識・ガードレール・看板・のぼり・コーン・段ボール。

使い方:
  blender --background --python street/blender/build_street.py             # 全部
  blender --background --python street/blender/build_street.py -- bicycle  # 1種だけ
正面は glTF の +Z（Blender の -Y）、原点は接地面の中央。単位は m。
標識や看板の絵は signs.html を等倍で撮った textures/street_signs.png（1枚を全部で共用する）。
"""
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "city", "blender"))
import build_sento as k  # noqa: E402
import realism as rl  # noqa: E402
from build_sento import A, bp, disc, flat, grid, pipe, unit  # noqa: E402

OUT = os.path.join(ROOT, "street", "models")
SIGNS = os.path.join(HERE, "textures", "street_signs.png")
WHITE, STEEL, BLACK, RED = (.80, .80, .78), (.52, .54, .55), (.022, .022, .024), (.50, .014, .012)
ORANGE, YELLOW, WOOD = (.72, .13, .012), (.80, .47, .015), (.30, .17, .08)
rnd = np.random.default_rng(12)


# ---------------------------------------------------------------- 形の道具
def box(m, x0, x1, y0, y1, z0, z1, col=(1, 1, 1), bevel=.006, tile=1.0):
    rl.cbox(m, x0, x1, y0, y1, z0, z1, col, min(bevel, min(x1 - x0, y1 - y0, z1 - z0) * .3), tile)


def bend(pts, n=14):
    """通る点をなめらかにつなぐ"""
    p = A(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        m = max(2, n // (len(p) - 3))
        for t in np.linspace(0, 1, m, endpoint=False):
            a, b, c, d = p[i - 1:i + 3]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return A(out + [p[-2]])


def ring(m, c, R, r, segs=40, sides=6, col=(1, 1, 1), axis=0, squash=1.0):
    """輪（タイヤ・リム）。axis は軸の向き。法線がなめらかにつながる"""
    c = A(c, float)
    a = np.zeros(3)
    a[axis] = 1
    u = unit(np.cross(a, [.3, .5, .8]))
    v = np.cross(a, u)
    P, U, N = [], [], []
    for t in np.linspace(0, math.tau, segs + 1):
        o = u * math.cos(t) + v * math.sin(t)
        row = [o * math.cos(q) + a * math.sin(q) * squash for q in np.linspace(0, math.tau, sides + 1)]
        P.append([c + o * R + w * r for w in row])
        N.append([unit(o * math.cos(q) * squash + a * math.sin(q)) for q in np.linspace(0, math.tau, sides + 1)])
        U.append([(t * R, q / sides * r * 6) for q in range(sides + 1)])
    P, N, U = A(P), A(N), A(U)
    b = sides + 1
    F = [(i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j) for i in range(segs) for j in range(sides)]
    p = P.reshape(-1, 3)
    n = np.cross(p[F[0][1]] - p[F[0][0]], p[F[0][2]] - p[F[0][0]])
    if np.dot(n, N.reshape(-1, 3)[F[0][0]]) < 0:
        F = [f[::-1] for f in F]
    k.geo(m).add(p, F, U.reshape(-1, 2), col, N.reshape(-1, 3))


def lathe(m, x, y, prof, segs=28, col=(1, 1, 1)):
    """(半径, 高さ) の折れ線を回した形。折れ線ごとに面を分けて角を出す"""
    for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
        d = unit([z1 - z0, r0 - r1])
        th = np.linspace(0, math.tau, segs + 1)
        V = [(x + r * math.cos(t), y + r * math.sin(t), z) for r, z in ((r0, z0), (r1, z1)) for t in th]
        N = [(math.cos(t) * d[0], math.sin(t) * d[0], d[1]) for _ in (0, 1) for t in th]
        U = [(t * .3, z + r) for r, z in ((r0, z0), (r1, z1)) for t in th]
        n = segs + 1
        k.geo(m).add(V, [(i, i + 1, n + i + 1, n + i) for i in range(segs)], U, col, A(N))


def picture(m, pts, px, col=(1, 1, 1)):
    """絵の一部（x, y, 幅, 高さ。左上が原点の画素）をはる。pts は左下・右下・右上・左上"""
    x, y, w, h = px
    e = 1.5
    x, y, w, h = (x + e) / 1024, (y + e) / 1024, (w - 2 * e) / 1024, (h - 2 * e) / 1024
    flat(m, pts, [(0, 1, 2, 3)], [(x, 1 - y - h), (x + w, 1 - y - h), (x + w, 1 - y), (x, 1 - y)], col)


def plate(outline, y, px, size, center, back=STEEL, thick=.004):
    """標識の板。outline は絵の画素で書いた輪郭。表に絵、裏とふちは金属"""
    cx, cz = center
    s = size / 300
    P = [(cx + (x - px[0] - 150) * s, y, cz - (q - px[1] - 150) * s) for x, q in outline]
    U = [(x / 1024, 1 - q / 1024) for x, q in outline]
    n = len(P)
    f = tuple(range(n))
    a, b, c = (A(P[i]) for i in (0, n // 3, 2 * n // 3))
    if np.cross(b - a, c - a)[1] > 0:
        f = f[::-1]
    flat("Sign", P, [f], U)
    B = [(p[0], y + thick, p[2]) for p in P]
    flat("Metal", B, [f[::-1]], col=back)
    mid = A([cx, 0, cz])
    for i in range(n):
        j = (i + 1) % n
        q = [P[i], P[j], B[j], B[i]]
        w = np.cross(A(q[1]) - A(q[0]), A(q[2]) - A(q[0]))
        flat("Metal", q, [(0, 1, 2, 3) if np.dot(w, A(q[0]) - mid) > 0 else (3, 2, 1, 0)], col=back)


def rounded(pts, r, n=5):
    """多角形の角を丸める"""
    out = []
    for i, p in enumerate(pts):
        p, a, b = A(p, float), A(pts[i - 1], float), A(pts[(i + 1) % len(pts)], float)
        s, e = p + unit(a - p) * r, p + unit(b - p) * r
        out += [tuple((1 - t) ** 2 * s + 2 * t * (1 - t) * p + t * t * e) for t in np.linspace(0, 1, n)]
    return out


def post(h, r=.030, col=WHITE, y=0.0, m="Coat"):
    """標識の柱。根元の巻き立てとキャップ、板をとめる金具つき"""
    pipe(m, [(0, y, 0), (0, y, h)], r, 16, col)
    lathe("Matte", 0, y, [(.085, 0), (.080, .022), (r, .030)], 18, (.36, .35, .33))
    lathe("Matte", 0, y, [(r + .002, h - .012), (r + .003, h + .006), (0.001, h + .014)], 14, (.10, .10, .10))


def clamp(z, y=0.0, r=.030):
    pipe("Metal", [(0, y, z - .02), (0, y, z + .02)], r + .006, 14, STEEL)
    box("Metal", -.045, .045, y - r - .012, y - r, z - .02, z + .02, STEEL, .002)
    for s in (-1, 1):
        pipe("Metal", [(s * (r + .012), y + r + .014, z), (s * (r + .012), y - r - .010, z)], .006, 6, STEEL)


# ---------------------------------------------------------------- 自転車
def bicycle():
    R, rear, front = .325, (.52, .33), (-.56, .33)
    P = lambda x, q: (x, q[0], q[1])
    for hub in (rear, front):
        ring("Matte", P(0, hub), R - .017, .0185, 44, 8, BLACK)
        ring("Metal", P(0, hub), R - .041, .010, 44, 6, (.74, .75, .76), squash=1.5)
        pipe("Metal", [P(-.045, hub), P(.045, hub)], .016 if hub is front else .030, 12, (.6, .61, .62))
        for s in (-1, 1):
            pipe("Metal", [P(s * .026, hub), P(s * .030, hub)], .029, 14, (.6, .61, .62))
        n = 24
        for i in range(n):
            t = i * math.tau / n
            q = t + (.42 if (i // 2) % 2 else -.42)
            s = 1 if i % 2 else -1
            pipe("Metal", [(s * .028, hub[0] + .026 * math.cos(q), hub[1] + .026 * math.sin(q)), (0, hub[0] + (R - .045) * math.cos(t), hub[1] + (R - .045) * math.sin(t))], .0016, 3, (.8, .8, .8), cap=False)
        # どろよけ
        a0, a1 = (-.35, 2.85) if hub is rear else (.75, 3.02)
        Q, U = [], []
        for t in np.linspace(a0, a1, 22):
            row = []
            for x, d in ((-.030, -.010), (-.022, .006), (0, .012), (.022, .006), (.030, -.010)):
                row.append((x, hub[0] + math.cos(t) * (R + .012 + d), hub[1] + math.sin(t) * (R + .012 + d)))
            Q.append(row), U.append([(t * R, i * .015) for i in range(5)])
        grid("Metal", Q, U, (.66, .67, .69)), grid("Metal", A(Q) - [0, 0, .001], U, (.35, .35, .36), flip=True)
        for s in (-1, 1):
            t = .1 if hub is rear else 2.75
            pipe("Metal", [P(s * .052, hub), (s * .031, hub[0] + math.cos(t) * (R + .006), hub[1] + math.sin(t) * (R + .006))], .0028, 5, (.7, .7, .7))
    bb, seat, hb, ht = (.10, .275), (.225, .70), (-.425, .635), (-.378, .80)
    tube = lambda pts, r, m="Frame", c=(1, 1, 1), n=14, s=10: pipe(m, bend(pts, n), r, s, c)
    # 車体（またぎやすい、低い2本のパイプ）
    tube([P(0, bb), P(0, seat)], .0155)
    pipe("Frame", [P(0, hb), P(0, ht)], .020, 14)
    tube([P(0, (-.415, .665)), (0, -.30, .47), (0, -.10, .325), P(0, bb)], .019)
    tube([P(0, (-.392, .745)), (0, -.26, .565), (0, -.02, .43), (0, .15, .435)], .0135)
    pipe("Metal", [(-.052, *bb), (.052, *bb)], .024, 14, STEEL)
    for s in (-1, 1):
        tube([(s * .020, .115, .28), (s * .052, .30, .295), (s * .056, *rear)], .0095, s=8)
        tube([(s * .012, .205, .64), (s * .050, .36, .49), (s * .056, *rear)], .0075, s=8)
        pipe("Metal", [(s * .050, *rear), (s * .066, *rear)], .014, 6, STEEL)
        # 前のフォーク
        tube([(s * .012, -.428, .63), (s * .044, -.450, .575), (s * .052, -.505, .43), (s * .052, *front)], .0105, s=8)
        pipe("Metal", [(s * .050, *front), (s * .064, *front)], .011, 6, STEEL)
    pipe("Metal", [(-.045, -.445, .60), (.045, -.445, .60)], .015, 10, STEEL)
    # サドル
    pipe("Metal", [P(0, seat), (0, .262, .845)], .0125, 12, (.75, .76, .77))
    pipe("Metal", [(0, .217, .678), (0, .230, .715)], .0205, 12, STEEL)
    Q, U = [], []
    for t in np.linspace(0, 1, 12):
        w = .022 + .093 * bp.smooth(t, .28, .82) * (1 - .55 * bp.smooth(t, .90, 1.0))
        y, h = .125 + .265 * t, .895 + .022 * bp.smooth(t, .5, 1) + .006 * math.cos(t * 6)
        Q.append([(w * math.cos(a), y, h + .030 * math.sin(a) - .035 * max(0, -math.sin(a)) - .020 * abs(math.cos(a)) ** 3) for a in np.linspace(-.5, math.pi + .5, 11)])
        U.append([(t, i * .1) for i in range(11)])
    grid("Matte", Q, U, (.035, .030, .027), flip=True)
    for q, f in ((Q[0], (0, -1, 0)), (Q[-1], (0, 1, 0))):
        flat("Matte", q, [tuple(range(11)) if np.dot(np.cross(A(q[1]) - A(q[0]), A(q[5]) - A(q[0])), f) > 0 else tuple(range(11))[::-1]], col=(.035, .030, .027))
    flat("Matte", [Q[0][0], Q[-1][0], Q[-1][-1], Q[0][-1]], [(0, 1, 2, 3)], col=BLACK), flat("Matte", [Q[0][0], Q[-1][0], Q[-1][-1], Q[0][-1]], [(3, 2, 1, 0)], col=BLACK)
    for s in (-1, 1):
        for y in (.30, .345):
            pipe("Metal", bend([(s * .045, y, .848), (s * .045, y, .885)], 3), .011, 7, STEEL)
    # ハンドル
    top = (-.352, .905)
    pipe("Metal", [P(0, ht), P(0, top)], .0125, 12, (.75, .76, .77))
    tube([P(0, top), (0, -.36, .935), (0, -.385, .955)], .012, "Metal", (.75, .76, .77), 8)
    for s in (-1, 1):
        bar = bend([(0, -.385, .955), (s * .10, -.390, .965), (s * .215, -.345, .985), (s * .265, -.22, .978), (s * .272, -.115, .965)], 20)
        pipe("Metal", bar, .011, 10, (.75, .76, .77))
        pipe("Matte", [bar[-1] + A([0, .004, 0]), bar[-6]], .0165, 12, (.05, .042, .036))
        pipe("Metal", bend([(s * .262, -.262, .962), (s * .285, -.225, .945), (s * .288, -.12, .935)], 8), .005, 6, (.7, .7, .7))
    pipe("Metal", [(-.11, -.372, .985), (-.11, -.372, 1.003)], .024, 14, (.8, .8, .8))
    # 前かご
    x0, x1, y0, y1, z0, z1 = -.165, .165, -.735, -.475, .690, .925
    wide = lambda z: 1 + .16 * (z - z0) / (z1 - z0)
    cx, cy = 0, (y0 + y1) / 2
    at = lambda x, y, z: (cx + (x - cx) * wide(z), cy + (y - cy) * wide(z), z)
    wire = lambda pts, r=.0021: pipe("Metal", pts, r, 4, (.62, .63, .64), cap=False)
    for z in np.linspace(z0, z1, 6):
        q = [at(x0, y0, z), at(x1, y0, z), at(x1, y1, z), at(x0, y1, z), at(x0, y0, z)]
        for a, b in zip(q[:-1], q[1:]):
            wire([a, b], .0045 if z == z1 else .0021)
    for t in np.linspace(0, 1, 11):
        x = x0 + (x1 - x0) * t
        wire([at(x, y0, z1), at(x, y0, z0)]), wire([at(x, y0, z0), at(x, y1, z0)]), wire([at(x, y1, z0), at(x, y1, z1)])
    for t in np.linspace(0, 1, 9)[1:-1]:
        y = y0 + (y1 - y0) * t
        wire([at(x0, y, z1), at(x0, y, z0)]), wire([at(x0, y, z0), at(x1, y, z0)]), wire([at(x1, y, z0), at(x1, y, z1)])
    for s in (-1, 1):
        pipe("Metal", [(s * .055, *front), (s * .10, -.64, z0)], .005, 6, (.6, .6, .6))
    box("Metal", -.05, .05, -.475, -.36, .80, .812, STEEL, .002)
    # ライト・荷台・反射板・スタンド・かぎ・チェーンカバー・ペダル
    pipe("Matte", [(.075, -.585, .600), (.075, -.500, .600)], [.030, .022], 14, BLACK)
    disc("Metal", A([.075, -.5865, .600]), (0, -1, 0), .026, 14, (.9, .9, .88))
    pipe("Metal", [(.045, -.47, .58), (.075, -.52, .585)], .005, 6, STEEL)
    for x in (-.055, 0, .055):
        pipe("Metal", bend([(x, .30, .700), (x, .50, .705), (x, .72, .705)], 6), .005, 6, (.7, .7, .71))
    pipe("Metal", bend([(-.055, .34, .705), (-.058, .70, .705), (0, .745, .705), (.058, .70, .705), (.055, .34, .705)], 24), .0055, 6, (.7, .7, .71))
    for s in (-1, 1):
        pipe("Metal", [(s * .055, .62, .705), (s * .058, *rear)], .0042, 6, (.7, .7, .71))
        pipe("Metal", bend([(s * .050, .545, .315), (s * .085, .60, .16), (s * .105, .635, .012)], 8), .0075, 7, STEEL)
    pipe("Metal", [(-.105, .635, .012), (.105, .635, .012)], .0075, 7, STEEL)
    box("Lamp", -.035, .035, .748, .758, .660, .695, (.45, .008, .006), .003)
    pipe("Matte", bend([(-.04, .29, .56), (-.050, .33, .60), (0, .345, .625), (.050, .33, .60), (.04, .29, .56)], 14), .011, 7, (.03, .03, .032))
    th = np.linspace(math.pi / 2, 3 * math.pi / 2, 9)
    cover = [(bb[0] + .070 * math.cos(t), bb[1] + .070 * math.sin(t)) for t in th] + [(rear[0] + .040 * math.cos(t + math.pi), rear[1] + .040 * math.sin(t + math.pi)) for t in th]
    F = [(.066, *p) for p in cover]
    n = len(F)
    f = tuple(range(n))
    if np.cross(A(F[4]) - A(F[0]), A(F[12]) - A(F[0]))[0] < 0:
        f = f[::-1]
    flat("Metal", F, [f], col=(.62, .63, .65)), flat("Metal", [(.046, y, z) for _, y, z in F], [f[::-1]], col=(.5, .5, .5))
    for i in range(n):
        a, b = F[i], F[(i + 1) % n]
        q = [a, b, (.046, *b[1:]), (.046, *a[1:])]
        w = np.cross(A(q[1]) - A(q[0]), A(q[2]) - A(q[0]))
        mid = A([.056, (bb[0] + rear[0]) / 2, .30])
        flat("Metal", q, [(0, 1, 2, 3) if np.dot(w, A(a) - mid) > 0 else (3, 2, 1, 0)], col=(.55, .56, .58))
    for s, d in ((1, -1), (-1, 1)):
        e = (s * .078, bb[0] + d * -.115, bb[1] + d * -.115)
        pipe("Metal", [(s * .072, *bb), e], [.012, .009], 8, (.7, .71, .72))
        y, z = e[1], e[2]
        box("Matte", min(s * .085, s * .175), max(s * .085, s * .175), y - .034, y + .034, z - .011, z + .011, (.03, .03, .032), .004)
        for q in (-.036, .036):
            box("Lamp", min(s * .10, s * .16), max(s * .10, s * .16), y + q - .002, y + q + .002, z - .006, z + .006, (.75, .22, .01), .001)
    for s in (-1, 1):
        pipe("Matte", bend([(s * .18, -.35, .960), (s * .09, -.44, .90), (s * .02, -.425, .78), (s * .012, -.38, .60)], 14), .0028, 5, BLACK)


# ---------------------------------------------------------------- 駐輪場の屋根
def cycle_shelter():
    W2, FR, BK = 2.0, -.95, .85
    G = (.50, .52, .53)
    for x in (-W2 + .12, W2 - .12):
        pipe("Coat", bend([(x, BK - .12, 0), (x, BK - .12, 1.75), (x, BK - .20, 2.05), (x, .25, 2.24), (x, FR + .05, 2.36)], 22), .038, 12, G)
        box("Metal", x - .09, x + .09, BK - .21, BK - .03, 0, .012, STEEL, .002)
        for sx in (-1, 1):
            for sy in (-1, 1):
                pipe("Metal", [(x + sx * .068, BK - .12 + sy * .068, .010), (x + sx * .068, BK - .12 + sy * .068, .030)], .010, 6, STEEL)
    zr = lambda y: float(np.interp(-y, [-BK, -.55, -.25, -FR], [1.93, 2.135, 2.255, 2.40]))
    ys = np.linspace(BK, FR, 14)
    for y in (BK - .08, .25, -.35, FR + .08):
        box("Coat", -W2, W2, y - .02, y + .02, zr(y) - .035, zr(y) - .005, G, .004)
    P = [[(x, y, zr(y) + .012) for x in np.linspace(-W2, W2, 9)] for y in ys]
    U = [[(x, y) for x in np.linspace(-W2, W2, 9)] for y in ys]
    grid("Clear", P, U, (1, 1, 1))
    for x in np.linspace(-W2, W2, 5):
        pipe("Coat", [(x, y, zr(y) + .016) for y in ys], .011, 6, G)
    pipe("Metal", [(-W2, BK + .02, 1.915), (W2, BK + .02, 1.915)], .035, 10, (.62, .63, .64))
    pipe("Metal", [(W2 - .12, BK - .06, 1.90), (W2 - .12, BK - .06, .02)], .022, 10, (.62, .63, .64))
    # 前輪をさす台
    for y in (-.45, .45):
        box("Metal", -W2 + .15, W2 - .15, y - .02, y + .02, .004, .036, (.55, .56, .57), .003)
    for i in range(6):
        x = -1.55 + i * .62
        for s in (-1, 1):
            pipe("Metal", bend([(x + s * .034, -.42, .036), (x + s * .034, .28, .05), (x + s * .034, .42, .20), (x + s * .034, .50, .40)], 12), .009, 6, (.66, .67, .68))
        pipe("Metal", bend([(x - .034, .50, .40), (x, .515, .435), (x + .034, .50, .40)], 6), .009, 6, (.66, .67, .68))
    box("Metal", -.62, .62, FR - .012, FR + .004, 2.13, 2.36, STEEL, .002)
    picture("Sign", [(-.615, FR - .0135, 2.135), (.615, FR - .0135, 2.135), (.615, FR - .0135, 2.355), (-.615, FR - .0135, 2.355)], (0, 900, 400, 124))


# ---------------------------------------------------------------- 郵便ポスト
def postbox():
    R = (.52, .016, .012)
    lathe("Matte", 0, 0, [(.20, 0), (.19, .05), (.10, .055)], 24, (.40, .39, .37))
    box("Coat", -.075, .075, -.055, .055, .05, .56, R, .012)
    box("Coat", -.215, .215, -.18, .18, .545, .575, R, .008)
    # 本体。角を丸く、上をなだらかに
    prof = rounded([(-.225, -.19), (.225, -.19), (.225, .19), (-.225, .19)], .045, 6)
    zs = [(.57, .0), (1.24, .0), (1.262, .004), (1.285, .016), (1.300, .040), (1.306, .080)]
    P = []
    for z, e in zs:
        P.append([(x * (1 - e / .225), y * (1 - e / .19), z) for x, y in prof + prof[:1]])
    P, n = A(P), len(prof)
    N = [unit([x - max(-.18, min(.18, x)), y - max(-.145, min(.145, y)), 0]) for x, y in prof + prof[:1]]
    tilt = [0, 0, .35, .75, 1.2, 1.5]
    V, NN, U = [], [], []
    for row, t in zip(P, tilt):
        for i, p in enumerate(row):
            V.append(p), NN.append(A(N[i]) * math.cos(t) + A([0, 0, math.sin(t)])), U.append((i * .06, p[2]))
    F = [(i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j) for i in range(len(zs) - 1) for j in range(n)]
    k.geo("Coat").add(V, F, U, R, A(NN))
    flat("Coat", P[-1][:-1], [tuple(range(n))], col=R)
    f = -.19
    # 差入口2つ・ひさし・とびら・かぎ・収集時刻の札
    for x0, x1 in ((-.185, -.012), (.012, .185)):
        box("Coat", x0 - .008, x1 + .008, f - .014, f + .002, 1.095, 1.185, (.42, .012, .010), .004)
        box("Matte", x0, x1, f - .0155, f - .010, 1.118, 1.150, (.004, .004, .004), .001)
        box("Metal", x0, x1, f - .030, f - .012, 1.152, 1.162, STEEL, .002)
    picture("Sign", [(-.125, f - .002, .985), (.125, f - .002, .985), (.125, f - .002, 1.082), (-.125, f - .002, 1.082)], (400, 900, 300, 124))
    box("Coat", -.170, .170, f - .008, f + .002, .625, .965, (.49, .014, .011), .004)
    box("Coat", -.085, .085, f - .012, f - .004, .760, .930, WHITE, .002)
    for i in range(7):
        box("Matte", -.07, .07 - .05 * (i % 3 == 2), f - .0128, f - .0115, .775 + i * .020, .782 + i * .020, (.12, .12, .14), .0002)
    pipe("Metal", [(.135, f - .006, .79), (.135, f - .016, .79)], .013, 14, (.75, .74, .70))
    for z in (.68, .91):
        pipe("Coat", [(-.176, f - .006, z - .035), (-.176, f - .006, z + .035)], .007, 8, R)


# ---------------------------------------------------------------- 標識・カーブミラー
def sign_stop():
    post(2.72)
    pts = rounded([(150 - 172 * .866, 712 - 86), (150 + 172 * .866, 712 - 86), (150, 712 + 172)], 26)
    plate(pts, -.046, (0, 600), .80, (0, 2.38))
    clamp(2.58), clamp(2.24)


def sign_speed30():
    post(2.72)
    plate([(450 + 146 * math.cos(t), 750 + 146 * math.sin(t)) for t in np.linspace(0, math.tau, 41)[:-1]], -.046, (300, 600), .62, (0, 2.40))
    clamp(2.56), clamp(2.24)


def sign_crosswalk():
    post(2.80)
    plate(rounded([(750, 604), (896, 690), (896, 896), (604, 896), (604, 690)], 14), -.046, (600, 600), .72, (0, 2.42))
    clamp(2.58), clamp(2.22)


def curve_mirror():
    O = (.74, .20, .015)
    post(3.05, .038, O)
    pipe("Coat", bend([(-.52, 0, 2.66), (0, 0, 2.62), (.52, 0, 2.66)], 12), .026, 12, O)
    for s in (-1, 1):
        c, yaw = A([s * .46, -.12, 2.72]), s * .42
        n = unit([math.sin(yaw) * 1, -math.cos(yaw), -.16])
        u = unit(np.cross([0, 0, 1], n)) * -1
        v = np.cross(u, n)
        if v[2] < 0:
            v = -v
        r = .335
        # ふくらんだ鏡・ふち・背中・ひさし
        P, U, Nn = [], [], []
        for q in np.linspace(0, 1, 9):
            for t in np.linspace(0, math.tau, 37):
                d = u * math.cos(t) + v * math.sin(t)
                P.append(c + d * r * q + n * (.055 * (1 - q * q))), U.append((q * math.cos(t), q * math.sin(t))), Nn.append(unit(n + d * q * .34))
        F = [(i * 37 + j, i * 37 + j + 1, (i + 1) * 37 + j + 1, (i + 1) * 37 + j) for i in range(8) for j in range(36)]
        w = np.cross(P[F[40][1]] - P[F[40][0]], P[F[40][2]] - P[F[40][0]])
        k.geo("Mirror").add(P, F if np.dot(w, n) > 0 else [g[::-1] for g in F], U, (.86, .88, .90), A(Nn))
        th = np.linspace(0, math.tau, 37)
        rim = [c + (u * math.cos(t) + v * math.sin(t)) * (r + .008) + n * .004 for t in th]
        pipe("Coat", rim, .020, 8, O, cap=False)
        B = [[c + (u * math.cos(t) + v * math.sin(t)) * r * q - n * (.010 + .075 * (1 - q ** 2.4)) for t in th] for q in (1, .8, .5, .02)]
        UV = [[(t, q) for t in th] for q in range(4)]
        d = np.cross(A(B[0][1]) - A(B[0][0]), A(B[1][0]) - A(B[0][0]))
        grid("Coat", B, UV, O, flip=np.dot(np.cross(A(B[1][0]) - A(B[0][0]), A(B[0][1]) - A(B[0][0])), n) > 0 and False or np.dot(d, n) > 0)
        hood = [[c + (u * math.cos(t) + v * math.sin(t)) * (r + .022) + n * q for t in np.linspace(.25, math.pi - .25, 19)] for q in (-.02, .13)]
        uv = [[(t, q) for t in range(19)] for q in range(2)]
        grid("Coat", hood, uv, O), grid("Coat", A(hood) - A([0, 0, .002]), uv, O, flip=True)
        pipe("Coat", [(s * .46, 0, 2.65), tuple(c - n * .08)], .018, 8, O)
    box("Metal", -.095, .095, -.050, -.046, 1.62, 2.08, STEEL, .001)
    picture("Sign", [(-.093, -.0508, 1.625), (.093, -.0508, 1.625), (.093, -.0508, 2.075), (-.093, -.0508, 2.075)], (900, 600, 124, 300))
    clamp(1.72, r=.038), clamp(1.98, r=.038)


# ---------------------------------------------------------------- ガードレール
def guardrail():
    L = 4.0
    prof = [(-.000, .440), (-.012, .452), (-.050, .487), (-.068, .510), (-.068, .540), (-.050, .563), (-.016, .598), (-.008, .615), (-.016, .632), (-.050, .667), (-.068, .690), (-.068, .720), (-.050, .743), (-.012, .778), (-.000, .790)]
    xs = np.linspace(-L / 2 + .12, L / 2 - .12, 5)
    P = [[(x, -.075 + y, z) for y, z in prof] for x in xs]
    U = [[(x, i * .05) for i in range(len(prof))] for x in xs]
    n = np.cross(A(P[1][5]) - A(P[0][5]), A(P[0][6]) - A(P[0][5]))
    grid("Coat", P, U, WHITE, flip=n[1] < 0), grid("Coat", A(P) + [0, .004, 0], U, (.62, .62, .60), flip=n[1] > 0)
    for s in (-1, 1):  # 丸い端
        c = (s * (L / 2 - .12), -.075)
        rows = [[(c[0] + s * .095 * math.sin(t) * (1 if t < 2 else 1), c[1] - .068 + .095 - .095 * math.cos(t), z) for z in np.linspace(.44, .79, 5)] for t in np.linspace(0, math.pi, 12)]
        uv = [[(t * .03, z * .1) for z in range(5)] for t in range(12)]
        m = np.cross(A(rows[1][0]) - A(rows[0][0]), A(rows[0][1]) - A(rows[0][0]))
        out = (rows[5][0][0] - c[0], 0, 0)
        q = np.cross(A(rows[6][0]) - A(rows[5][0]), A(rows[5][1]) - A(rows[5][0]))
        grid("Coat", rows, uv, WHITE, flip=np.dot(q, out) < 0), grid("Coat", A(rows) - A([s * .003, 0, 0]), uv, (.5, .5, .48), flip=np.dot(q, out) > 0)
    for x in (-1.5, 0, 1.5):
        pipe("Coat", [(x, .045, 0), (x, .045, .80)], .057, 18, WHITE)
        lathe("Coat", x, .045, [(.059, .795), (.050, .815), (.001, .825)], 18, WHITE)
        lathe("Matte", x, .045, [(.095, 0), (.088, .012), (.057, .016)], 16, (.33, .32, .30))
        box("Metal", x - .035, x + .035, -.075, -.005, .575, .655, STEEL, .003)
        pipe("Metal", [(x, -.095, .615), (x, -.080, .615)], .014, 6, STEEL)
    for x in (-.75, .75):  # 反射材
        box("Metal", x - .035, x + .035, -.098, -.082, .580, .650, STEEL, .002)
        box("Lamp", x - .028, x + .028, -.1005, -.097, .587, .643, (.80, .30, .01), .001)


# ---------------------------------------------------------------- 看板・のぼり
def shop_board():
    h, w = 1.05, .30
    for s in (-1, 1):
        y = lambda z, s=s: s * (.03 + .23 * (1 - z / h))
        n = unit([0, s * h, .23])
        q = lambda x, z, o=0: tuple(A([x, y(z), z]) + n * o)
        for x in (-w, w - .035):
            V = [q(x, 0, -.02), q(x + .035, 0, -.02), q(x + .035, h, -.02), q(x, h, -.02), q(x, 0), q(x + .035, 0), q(x + .035, h), q(x, h)]
            solid("Matte", V, WOOD)
        for z in (.13, h - .045):
            V = [q(-w + .035, z, -.018), q(w - .035, z, -.018), q(w - .035, z + .045, -.018), q(-w + .035, z + .045, -.018), q(-w + .035, z, -.001), q(w - .035, z, -.001), q(w - .035, z + .045, -.001), q(-w + .035, z + .045, -.001)]
            solid("Matte", V, (.27, .15, .07))
        p = [q(-w + .035, .175, -.006), q(w - .035, .175, -.006), q(w - .035, h - .045, -.006), q(-w + .035, h - .045, -.006)]
        picture("Sign", p if s < 0 else [p[1], p[0], p[3], p[2]], (600, 0, 424, 600))
        b = [q(-w + .035, .175, -.013), q(w - .035, .175, -.013), q(w - .035, h - .045, -.013), q(-w + .035, h - .045, -.013)]
        flat("Matte", b, [(3, 2, 1, 0) if s < 0 else (0, 1, 2, 3)], col=(.16, .09, .045))
    for x in (-.2, .2):
        box("Metal", x - .03, x + .03, -.034, .034, h - .004, h + .004, (.65, .55, .3), .001)
    for x in (-w + .018, w - .018):
        pipe("Metal", [(x, -.14, .50), (x, 0, .47), (x, .14, .50)], .003, 4, (.6, .6, .6))


def solid(m, V, col):
    """8つの角（奥4・手前4）の箱"""
    V = A(V, float)
    mid = V.mean(0)
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        w = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
        flat(m, V, [f if np.dot(w, V[list(f)].mean(0) - mid) > 0 else f[::-1]], [(p[0] + p[1], p[2]) for p in V], col)


def nobori(i):
    def f():
        lathe("Matte", 0, 0, [(.19, 0), (.19, .05), (.165, .10), (.045, .125), (.035, .17), (.015, .17)], 24, (.05, .10, .26) if i != 0 else (.06, .06, .065))
        pipe("Coat", [(0, 0, .05), (0, 0, 1.35)], .0125, 10, WHITE)
        pipe("Coat", [(0, 0, 1.33), (0, 0, 2.42)], .0095, 10, WHITE)
        pipe("Coat", [(0, 0, 1.32), (0, 0, 1.36)], .016, 10, (.10, .10, .10))
        pipe("Coat", [(-.02, 0, 2.385), (.61, 0, 2.385)], .006, 8, WHITE)
        lathe("Matte", 0, 0, [(.013, 2.36), (.016, 2.41), (.001, 2.43)], 10, (.10, .10, .10))
        # 布。竿と横棒につり、すそへ行くほど大きく波うつ
        xs, zs = np.linspace(.018, .605, 13), np.linspace(.575, 2.375, 25)
        w = lambda x, z: .050 * (x / .6) ** 1.2 * (1 - (z - .575) / 1.8) ** .8 * math.sin(x * 9 + z * 3.1 + i * 2) + .018 * (x / .6) * math.sin(z * 7 + i)
        P = [[(x, w(x, z), z) for x in xs] for z in zs]
        x0 = i * 200 / 1024
        U = [[(x0 + (1.5 + 197 * (x - .018) / .587) / 1024, 1 - (598.5 - 597 * (z - .575) / 1.8) / 1024) for x in xs] for z in zs]
        a = np.cross(A(P[0][1]) - A(P[0][0]), A(P[1][0]) - A(P[0][0]))
        grid("Cloth", P, U, flip=a[1] < 0)
        grid("Cloth", A(P) + [0, .0015, 0], U, (.86, .86, .86), flip=a[1] > 0)
        for z in np.linspace(.65, 2.30, 6):  # 竿に通す輪
            pipe("Matte", [(-.012, 0, z - .02), (-.012, 0, z + .02)], .006, 6, WHITE)
            box("Matte", -.012, .035, -.010, .010, z - .02, z + .02, WHITE, .003)
    return f


# ---------------------------------------------------------------- コーン・段ボール（街では攻撃で飛ぶ）
def traffic_cone():
    pts = rounded([(-.19, -.19), (.19, -.19), (.19, .19), (-.19, .19)], .05, 5)
    n = len(pts)
    flat("Matte", [(x, y, 0) for x, y in pts] + [(x, y, .030) for x, y in pts], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], col=(.035, .035, .037))
    r = lambda z: .140 - .163 * (z - .03)
    lathe("Coat", 0, 0, [(.152, .030), (.150, .045), (r(.045), .050), (r(.27), .27)], 28, ORANGE)
    lathe("Coat", 0, 0, [(r(.27) + .0015, .27), (r(.41) + .0015, .41)], 28, (.88, .88, .86))
    lathe("Coat", 0, 0, [(r(.41), .41), (r(.50), .50)], 28, ORANGE)
    lathe("Coat", 0, 0, [(r(.50) + .0015, .50), (r(.58) + .0015, .58)], 28, (.88, .88, .86))
    lathe("Coat", 0, 0, [(r(.58), .58), (r(.69), .69), (r(.70) - .006, .70), (r(.70) - .010, .67)], 28, ORANGE)


def cardboard_box():
    X, Y, Z, C = .23, .17, .30, (.44, .275, .135)
    box("Matte", -X, X, -Y, Y, 0, Z - .004, C, .004)
    for s in (-1, 1):  # 上のふた。まん中にすき間とテープ
        box("Matte", -X - .001, X + .001, min(s * .002, s * (Y + .001)), max(s * .002, s * (Y + .001)), Z - .005, Z, (.46, .29, .145), .0015)
    box("Matte", -X - .0016, X + .0016, -.026, .026, Z - .001, Z + .0010, (.52, .38, .20), .0004)
    for s in (-1, 1):
        box("Matte", min(s * X, s * (X + .0014)), max(s * X, s * (X + .0014)), -.026, .026, Z - .075, Z, (.52, .38, .20), .0004)
        box("Matte", min(s * X, s * (X + .0012)), max(s * X, s * (X + .0012)), -.040, .040, .185, .207, (.02, .013, .008), .0003)
    p = [(-.150, -Y - .0012, .055), (.150, -Y - .0012, .055), (.150, -Y - .0012, .170), (-.150, -Y - .0012, .170)]
    picture("Sign", p, (700, 900, 324, 124), (.88, .88, .88))
    picture("Sign", [(-x, -y, z) for x, y, z in p], (700, 900, 324, 124), (.88, .88, .88))


PARTS = {"bicycle": bicycle, "cycle_shelter": cycle_shelter, "postbox": postbox, "sign_stop": sign_stop, "sign_speed30": sign_speed30, "sign_crosswalk": sign_crosswalk,
         "curve_mirror": curve_mirror, "guardrail": guardrail, "shop_board": shop_board, "nobori_ramen": nobori(0), "nobori_welcome": nobori(1), "nobori_open": nobori(2),
         "traffic_cone": traffic_cone, "cardboard_box": cardboard_box}


def materials():
    coat = dict(tex="fire_coat.jpg", normal="fire_coat_n.jpg", orm="fire_coat_r.jpg")
    M = lambda n, *a, **kw: rl.pbr("Street_" + n, *a, **kw)
    t = {"Coat": M("Coat", **coat), "Frame": M("Frame", rough=.28), "Metal": M("Metal", tex="fire_metal.jpg", orm="fire_metal_r.jpg"), "Matte": M("Matte", rough=.86),
         "Sign": M("Sign", tex=SIGNS, rough=.42), "Cloth": M("Cloth", tex=SIGNS, rough=.92), "Mirror": M("Mirror", rough=.03, metal=1), "Lamp": M("Lamp", rough=.18, ior=1.7), "Clear": M("Clear", rough=.12)}
    p = next(n for n in t["Clear"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Alpha"].default_value = .42
    t["Clear"].surface_render_method = "BLENDED"
    # 車体の色は材質の色で決める（頂点の色はかげりだけ）。街では1台ずつ変える
    mix = next(n for n in t["Frame"].node_tree.nodes if n.type == "MIX")
    next(i for i in mix.inputs if i.type == "RGBA").default_value = (.05, .16, .33, 1)
    return t


def main():
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    mats, shown = materials(), []
    for i, (name, fn) in enumerate(PARTS.items()):
        if only and name not in only:
            continue
        k.G.clear()
        fn()
        for m, g in k.G.items():
            plain = not any(n.type == "TEX_IMAGE" for n in mats[m].node_tree.nodes)
            g.c = [np.concatenate(g.c) * (A([.62, .72, .76]) if m == "Clear" else 1) / (rl.BASE if plain else 1)]
            if m not in ("Clear", "Cloth"):
                rl.cut(g, .35)
        rl.bake(k.G, ("Clear", "Cloth", "Mirror", "Lamp"), lambda p: False, [], rays=32)
        objs = [g.obj(f"{name}_{m}", mats[m]) for m, g in k.G.items()]
        path = os.path.join(OUT, f"street_{name}.glb")
        bp.export(objs, path)
        lo, hi = (f([f([v.co[a] for v in o.data.vertices]) for o in objs]) for a in (0,) for f in (min, max))
        size = [max(v.co[a] for o in objs for v in o.data.vertices) - min(v.co[a] for o in objs for v in o.data.vertices) for a in (0, 2, 1)]
        print(f"[STREET] {name:16} tris {sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons):6} size {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} {os.path.getsize(path) / 1e6:.2f} MB")
        for o in objs:
            o.location.x = i * 3
        shown += objs
    if not only:
        for im in bpy.data.images:
            if im.source == "FILE":
                im.pack()
        bpy.context.preferences.filepaths.save_version = 0
        bp.save_blend(os.path.join(HERE, "street.blend"))


if __name__ == "__main__":
    main()
