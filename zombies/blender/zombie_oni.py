"""怒った骸大将の姿「骸鬼（むくろおに）」。よろいの上が砕け、角・白い髪・光るあばら・背中から生えた4本の骨のうでが出る。

骨はよろいの姿と同じものを使い、背中のうでの骨（ONI）だけを足す。うでの動きはゲーム側（musou/js/oni.js）で付ける。
"""
from zombie_body import *  # noqa

# 背中のうで: 付け根・ひじ・手首（+X 側。-X 側は左右対称）
ARMS = {'A': ((.10, 1.43, -.12), (.46, 1.76, -.32), (.66, 2.10, -.04)), 'C': ((.12, 1.24, -.12), (.55, 1.24, -.38), (.86, 1.36, -.04))}
ONI = [(f'Oni{k}{s}', f'Oni{"AC"["BD".index(k)]}{s}' if k in 'BD' else 'Chest', np.array(at) * [m, 1, 1]) for key, (a, e, h) in ARMS.items() for s, m in (('L', -1), ('R', 1)) for k, at in ((key, a), ('BD'['AC'.index(key)], e))]
GHOST, BONE, HIDE = np.array([.10, .62, 1.]), rgb(0xc9bd9c), rgb(0x3b3f48)
side = lambda P, N=None: list(np.asarray(P).T.astype(F))


def skull(p, c, r):
    """飾りのどくろ。r は頭の半径"""
    x, y, z = np.abs(p[0] - c[0]) / r, (p[1] - c[1]) / r, (p[2] - c[2]) / r; d = join(egg([x, y, z], (0, .1, -.1), (.92, .95, 1.05)), egg([x, y, z], (0, -.62, .35), (.52, .48, .52)), .25)
    d = cut(d, egg([x, y, z], (.36, .0, .95), (.26, .25, .42)), .08); d = cut(d, egg([x, y, z], (0, -.33, .98), (.11, .17, .3)), .05); return cut(d, np.maximum(np.abs(y + .72) - .05, .3 - z), .03) * r


def beads(w, g=.066, n=25, r=.030):
    """左肩から右の腰へかける大きな数珠。体の表面をさぐって玉をならべる"""
    at = []
    for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
        u = np.array([np.sin(a), 0, np.cos(a)]); y = 1.265 - .215 * np.sin(a); t = np.linspace(.02, .6, 400); d = torso([u[0] * t, 0 * t + y, u[2] * t], w, g); k = t[np.argmax(d > 0)]; at.append((u[0] * k, y, u[2] * k))
    def fn(p):
        d = egg(p, at[0], (r,) * 3)
        for i, c in enumerate(at[1:], 1): d = np.minimum(d, skull(p, (c[0], c[1], c[2] + .01), .052) if i == 2 else egg(p, c, (r, r, r)))
        return d
    return fn


def horns(p, w):
    """額から生えた2本の大角と、小さな2本"""
    s = w['head']; x, y, z = abs3(hp(p, w)); t = y - 1.76 + .4 * x
    d = chain([x, y, z], [(.036, 1.752, .060, .0270), (.072, 1.800, .078, .0255), (.118, 1.850, .078, .0225), (.152, 1.915, .060, .0190), (.160, 1.990, .046, .0150), (.143, 2.062, .052, .0105), (.112, 2.125, .074, .0025)], .012) - .0016 * np.sin(t * 330)
    return np.minimum(d, chain([x, y, z], [(.018, 1.765, .078, .0125), (.022, 1.805, .096, .0095), (.018, 1.845, .106, .0020)], .006)) * s


def fangs(p, w):
    s = w['head']; x, y, z = abs3(hp(p, w)); up = chain([x, y, z], [(.0185, 1.636, .078, .0062), (.0200, 1.612, .088, .0050), (.0190, 1.580, .090, .0008)], .003); lo = chain([x, y, z], [(.0125, 1.590, .074, .0058), (.0135, 1.612, .088, .0046), (.0150, 1.646, .096, .0008)], .003); return np.minimum(up, lo) * s


def mane(p, w):
    """逆立つ白い髪"""
    s = w['head']; r = hp(p, w); x, y, z = r; rg = np.random.default_rng(7); d = both(egg(r, (0, 1.712, -.022), (.088, .104, .104)), .030 - .6 * (y - 1.70) + z * 1.0 - .035, .01)
    for i in range(46):
        a = np.pi * (i * .618 % 1 * 1.5 + .25); h = rg.uniform(-.35, 1.); u = np.array([np.sin(a) * np.cos(h * 1.2), np.sin(h * 1.2), np.cos(a) * np.cos(h * 1.2)]); b = np.array([0, 1.712, -.022]) + u * [.070, .085, .085]; l = rg.uniform(.15, .34) * (1.1 if h > .3 else 1.)
        v = u * [1, .8, 1] + [0, .30, -.45]; v /= np.linalg.norm(v); k = np.array([rg.uniform(-.05, .05), -.02, -.03]); q = [b, b + (u * .5 + v * .5) * l * .4, b + v * l * .75 + k, b + v * l * 1.05 + k * 2.4 + [0, .05 * (h > 0) - .06, 0]]; d = join(d, chain(r, [(*q[0], .021), (*q[1], .0165), (*q[2], .0095), (*q[3], .0012)], .010), .007)
    for s_ in (-1, 1): d = join(d, chain(r, [(s_ * .066, 1.755, .030, .013), (s_ * .092, 1.680, .052, .014), (s_ * .100, 1.580, .066, .012), (s_ * .082, 1.450, .090, .009), (s_ * .096, 1.330, .104, .002)], .01), .010)
    return (d - strands(r, .0042, 19, 3.)) * s


def ribs(p):
    """あばらの間のみぞの深さ 0〜1"""
    x, y, z = abs3(p); u = (y + .55 * np.maximum(x - .02, 0) - .30 * np.maximum(x - .13, 0) - 1.115) / .052; on = step(-.2, .3, u) * step(5.0, 4.6, u) * step(.012, .030, x) * step(-.10, -.02, z) * step(.205, .175, x); gap = step(.45, .95, np.abs((u % 1) - .5) * 2); return gap * on


def chest(p, w):
    x, y, z = abs3(p); d = torso(p, w, .004); d = join(d, egg([x, y, z], (.085, 1.415, .085), (.085, .050, .050)), .03); d = d + .016 * ribs(p) + .010 * np.exp(-(x / .010) ** 2) * (z > 0) * step(1.06, 1.12, y); d = d + .012 * np.exp(-((y - 1.085) / .010) ** 2) * (z > 0) + .006 * np.exp(-((np.abs(x - .05)) / .008) ** 2) * (z > 0) * step(1.13, 1.09, y)
    return np.maximum(d, np.maximum(1.00 - y, y - 1.53))


def spikes(p):
    x, y, z = abs3(p); d = None
    for h, l in ((1.08, .07), (1.17, .09), (1.26, .12), (1.35, .15), (1.44, .16)): e = chain([x, y, z], [(0, h, -.105, .024), (0, h + .012, -.16 - l * .25, .017), (0, h + .055, -.16 - l, .0015)], .01); d = e if d is None else np.minimum(d, e)
    return d


def limb(key, fore):
    """背中の骨のうで。fore: ひじから先と、かぎづめの手"""
    a, e, h = (np.array(v) for v in ARMS[key]); u = unit(h - e); f = unit(u * .55 + np.array([.10, .05, 1.]) * .75); s = unit(np.cross(f, [0, 1., 0])); n = np.cross(s, f)
    def fn(p):
        q = abs3(p)
        if not fore: m = a + (e - a) * .5 + [0, .02, -.01]; d = chain(q, [(*a, .046), (*(a + (m - a) * .4), .028), (*m, .025), (*(e + (m - e) * .25), .030), (*e, .040)], .02); return join(d, egg(q, e, (.046, .046, .046)), .02)
        o = np.cross(u, f); o = unit(o) * .020; d = np.minimum(chain(q, [(*(e + o), .030), (*((e + h) / 2 + o * 1.5), .0165), (*(h + o * .8), .024)], .015), chain(q, [(*(e - o), .026), (*((e + h) / 2 - o * 1.6), .0150), (*(h - o * .8), .021)], .015)); c = h + f * .045; d = join(d, rod(q, h, c, .034, .038), .02)
        for i in range(4): b = c + s * (i - 1.5) * .030 + f * .012; l = (.9, 1.05, 1., .85)[i]; g = s * (i - 1.5) * .020; d = join(d, chain(q, [(*b, .0165), (*(b + f * .070 * l + n * .030 + g), .0140), (*(b + f * .140 * l + n * .012 + g * 2), .0120), (*(b + f * .215 * l - n * .070 + g * 2.4), .0012)], .005), .008)
        b = h + f * .01 - s * .03; return join(d, chain(q, [(*b, .016), (*(b + f * .05 - s * .055 + n * .01), .013), (*(b + f * .125 - s * .065 - n * .045), .0012)], .006), .01)
    return fn


def rope(p, w):
    """腰の太いしめなわと、たれ下がる紙"""
    x, y, z = p; a = np.arctan2(x, z); ring = torso(p, w, .018); k = np.hypot(ring, y - 1.050 + .012 * np.cos(a)) - .034 + .0075 * np.abs(np.sin(a * 13 + np.arctan2(y - 1.05, ring)))
    return k


def paper(p):
    x, y, z = p; d = None
    for c in (-.135, -.045, .045, .135):
        zz = .236 - 1.9 * c * c
        for i in range(4): o = c + (.016 if i % 2 else -.016); e = np.maximum(np.maximum(np.abs(x - o) - .021, np.abs(y - (.985 - i * .056)) - .034), np.abs(z - zz - i * .007 - .2 * (x - o)) - .0035); d = e if d is None else np.minimum(d, e)
    return d


# ---------- 色 ----------
def hide_paint(w, cracks=True):
    def f(P, N, _):
        p = side(P); c = np.ones((len(P), 3)) * HIDE; lay = lambda m, col: np.add(c * (1 - m[:, None]), np.array(col) * m[:, None], out=c)
        lay(step(0, 1.5, n3(p, .11, 301)) * .55, HIDE * [1.5, 1.35, 1.25]); lay(step(.1, 1.4, n3(p, .05, 302)) * .6, HIDE * [.45, .42, .55]); lay(step(.8, 1.7, n3(p, .07, 303)) * .5, [.16, .03, .035]); a = arm(p, w['sx'])[1]; lay(step(UP + LOW - .10, UP + LOW + .12, a) * (np.abs(P[:, 0]) > w['sx'] + .08) * .8, [.012, .012, .018]); lay(step(.35, .9, ribs(p)) * (P[:, 1] < 1.5), [.02, .05, .08]); return c
    return f


def hide_glow(P):
    """ひび割れと、あばらのすき間からもれる光"""
    p = side(P); v = n3(p, .17, 311); k = np.exp(-(v / .030) ** 2) * step(.2, .9, n3(p, .20, 312)) * step(.5, .8, P[:, 1]); r = step(.55, 1., ribs(p)) * step(.20, .04, np.abs(P[:, 0])) * (np.abs(P[:, 0]) < .2); return np.clip(k * .9 + r * .95, 0, 1)[:, None] * GHOST


def face_paint(w):
    """骨のように白い顔に、歌舞伎の隈取のような赤い筋"""
    def f(P, N, _):
        q = np.stack(hp(P.T, w), 1); c = paint_head(q, {**w, 'scalp': False, 'gash': ()}); x, y, z = q.T; x = np.abs(x); red = np.zeros(len(q)); front = step(-.02, .03, z)
        for a, b, t in (((.016, 1.706), (.062, 1.752), .0052), ((.046, 1.686), (.078, 1.716), .0046), ((.040, 1.668), (.070, 1.640), .0050), ((.030, 1.650), (.050, 1.605), .0044), ((.010, 1.742), (.016, 1.790), .0034)):
            d, e = np.array(b) - a, np.stack([x, y], 1) - a; k = clamp((e @ d) / (d @ d)); m = np.hypot(*(e - k[:, None] * d + np.c_[0 * k, .006 * np.sin(k * np.pi)]).T); red = np.maximum(red, step(1.25, .7, m / (t * (1.15 - .75 * k))))
        red *= front; return c * (1 - red[:, None]) + np.array([.34, .008, .010]) * red[:, None]
    return f


def bone_paint(dark=.5, seed=321):
    def f(P, N, c):
        p = side(P); m = step(-.2, 1.3, n3(p, .05, seed)) * .6; k = step(.5, 1.5, n3([p[0], p[1] * .5, p[2]], .022, seed + 1)) * dark; c = np.ones((len(P), 3)) * BONE; c = c * (1 - m[:, None]) + BONE * [.52, .42, .32] * m[:, None]; return c * (1 - k[:, None]) + np.array([.09, .020, .018]) * k[:, None]
    return f


def mane_paint(w):
    """根もとは灰色、先は白い。毛の流れにそってむら"""
    def f(P, N, c):
        p = side(P); q = np.stack(hp(P.T, w), 1) - [0, 1.712, -.022]; t = step(.10, .30, np.linalg.norm(q, axis=1))[:, None]; c = rgb(0x4a4c50) * (1 - t) + rgb(0xdadbd4) * t; return c * np.clip(1 + .30 * n3([p[0], p[1], p[2] * .3], .010, 391) + .18 * n3(p, .06, 392), .3, 1.3)[:, None]
    return f


def horn_paint(w):
    def f(P, N, c): y = hp(P.T, w)[1]; t = step(1.78, 2.06, y)[:, None]; return bone_paint(.25, 331)(P, N, c) * (1 - t) + np.array([.030, .008, .012]) * t
    return f


def claw_glow(key):
    a, e, h = (np.array(v) for v in ARMS[key])
    def f(P): p = side(P); v = np.exp(-(n3(p, .10, 341) / .05) ** 2) * step(.2, 1., n3(p, .12, 342)); return (v * .7)[:, None] * GHOST
    return f


def third_eye(p, w): return np.maximum(egg(hp(p, w), (0, 1.738, .0745), (.0085, .0165, .0150)), -1) * w['head']
def third_paint(P, N, c): return np.ones((len(P), 3)) * [.5, .65, .7]
def third_glow(w):
    def f(P): x, y, z = hp(P.T, w); return (step(1.1, .5, np.hypot(x / .0085, (y - 1.738) / .0165)) * step(.0012, .0024, np.abs(x)))[:, None] * np.array([.75, .95, 1.])
    return f


def oni(w, armour):
    """armour: よろいの姿の部品。腰から下と右のこて、刀、左の大袖は残る"""
    keep = [l for l in armour if l.get('id') in ('tassets', 'greave', 'trousers', 'shin', 'hilt', 'blade', 'shoes', 'kote')]; left = next(l for l in armour if l.get('id') == 'sode'); w = {**w, 'skin': rgb(0xc4c2b4), 'head': w['head'] * 1.36, 'jaw': 1.42, 'blood': 1.}; h = w['head'] * .14; big = {**w, 'arm': [(k, r * 1.16) for k, r in w['arm']]}
    for l in keep:
        if l['id'] == 'kote': f = l['fn']; l['fn'] = lambda p, f=f: np.maximum(f(p), .05 - p[0])
    out = keep + [{**left, 'fn': lambda p, f=left['fn']: np.maximum(f(p), p[0] + .05), 'tris': left['tris'] // 2},
        dict(mat='Flesh', bone='head', fn=lambda p: both(head(p, w), 1.465 - p[1]), paint=face_paint(w), tris=4600, cell=.0032, lo=(-h, 1.455, -h), hi=(h, 1.56 + .255 * w['head'], h)),
        dict(mat='Eye', bone='Helmet', fn=lambda p: eyes(p, w), paint=third_paint, glow=lambda P: (step(.0100, .0050, np.hypot(np.abs(hp(P.T, w)[0]) - EYE[0], hp(P.T, w)[1] - 1.688)))[:, None] * np.array([.35, .85, 1.]), tris=500, cell=.002, lo=(-h, 1.64, 0), hi=(h, 1.56 + .17 * w['head'], h)),
        dict(mat='Eye', bone='Helmet', fn=lambda p: third_eye(p, w), paint=third_paint, glow=third_glow(w), tris=200, cell=.002, lo=(-.04, 1.74, .03), hi=(.04, 1.88, .18)),
        dict(mat='Bone', bone='teeth', col=rgb(0xc8b98a), fn=lambda p: np.minimum(teeth(p, w), fangs(p, w)), tris=1100, cell=.0018, lo=(-h * .5, 1.52, .03), hi=(h * .5, 1.76, h)),
        dict(mat='Bone', bone='Helmet', fn=lambda p: horns(p, w), paint=horn_paint(w), tris=2400, cell=.0044, lo=(-.30, 1.76, -.03), hi=(.30, 2.46, .22)),
        dict(mat='Hair', bone='Helmet', paint=mane_paint(w), fn=lambda p: mane(p, w), tris=9500, cell=.0060, lo=(-.60, 1.12, -.72), hi=(.60, 2.42, .22)),
        dict(mat='Flesh', bone='body', fn=lambda p: chest(p, w), paint=hide_paint(w), glow=hide_glow, tris=5200, cell=.0055, **dict(lo=(-.40, .98, -.36), hi=(.40, 1.56, .36))),
        dict(mat='Flesh', bone='arm', fn=lambda p: tube(p, big, big['arm'], -.03, .545) - n3(p, .05, 86) * .002 + .003 * np.abs(np.sin(arm(p, w['sx'])[1] * 60)), paint=hide_paint(w), glow=hide_glow, tris=3200, cell=.0055, lo=(-.74, .88, -.2), hi=(.74, 1.62, .2)),
        dict(mat='Flesh', bone='hand', fn=lambda p: both(hand(p, w), UP + LOW - .045 - arm(p, w['sx'])[1]), paint=hide_paint(w), glow=hide_glow, tris=2600, cell=.0038, lo=(-.80, .60, -.16), hi=(.80, 1.12, .18)),
        dict(mat='Bone', bone='body', fn=spikes, paint=bone_paint(.5, 351), tris=1200, cell=.0052, lo=(-.05, 1.02, -.36), hi=(.05, 1.54, -.06)),
        dict(mat='Cloth', bone='body', fn=lambda p: rope(p, w), paint=lambda P, N, c: np.ones((len(P), 3)) * rgb(0xa79566) * (1 + .22 * n3(side(P), .012, 361))[:, None], tris=2600, cell=.0055, lo=(-.34, .98, -.32), hi=(.34, 1.12, .34)),
        dict(mat='Cloth', bone='Hips', fn=paper, paint=lambda P, N, c: np.ones((len(P), 3)) * rgb(0xd8d3c2) * (1 - .35 * step(.2, 1.3, n3(side(P), .05, 362)))[:, None], tris=900, cell=.0042, lo=(-.20, .76, .15), hi=(.20, 1.03, .27)),
        dict(mat='Leather', bone='body', fn=beads(w, .034), paint=bead_paint, tris=3200, cell=.0052, lo=(-.34, .98, -.34), hi=(.34, 1.56, .40))]
    for key in 'AC':
        pts = np.array(ARMS[key]); lo, hi = pts.min(0), pts.max(0); m = .10
        out.append(dict(mat='Bone', bone='Oni' + key, fn=limb(key, False), paint=bone_paint(.7, 371), glow=claw_glow(key), tris=1500, cell=.0068, lo=(-hi[0] - m, lo[1] - m, lo[2] - m), hi=(hi[0] + m, hi[1] + m, hi[2] + m)))
        out.append(dict(mat='Bone', bone='Oni' + 'BD'['AC'.index(key)], fn=limb(key, True), paint=bone_paint(.7, 372), glow=claw_glow(key), tris=3600, cell=.0062, lo=(-1.22, lo[1] - m, lo[2] - m), hi=(1.22, hi[1] + .34, hi[2] + .34)))
    return out


def bead_paint(P, N, c):
    p = side(P); k = step(.3, 1.4, n3(p, .05, 381)); c = np.ones((len(P), 3)) * rgb(0x3a1512) * (1 + .3 * n3(p, .02, 382))[:, None]; return c * (1 - .5 * k[:, None]) + np.array([.10, .05, .03]) * .5 * k[:, None]
