"""4種類のゾンビの体つき・服・色。形の道具は zombie_body.py。"""
from zombie_body import *  # noqa

# 材質名 -> (粗さ, でこぼこ画像, でこぼこの強さ, 画像1枚の大きさ m, 光る色)
MATS = {'Head': (.58, 'flesh', .22, .12, None), 'Flesh': (.62, 'flesh', .30, .12, None), 'Eye': (.25, None, 0, 1, (.26, .18, .04)), 'Bone': (.45, None, 0, 1, None), 'Hair': (.62, 'hair', .45, .13, None),
        'Cloth': (.90, 'twill', .6, .06, None), 'Jersey': (.94, 'jersey', .8, .07, None), 'Denim': (.90, 'denim', .8, .07, None), 'Leather': (.60, 'leather', .8, .08, None)}
band = lambda lo, hi, x=.66, z=.34: dict(lo=(-x, lo, -z), hi=(x, hi, z))
dirt, old_blood = rgb(0x4a3f31), np.array([.060, .009, .007])
lean = lambda p: 1.5 * np.tanh(p[0] / .07)


def soil(base, spots=(), low=1.0, seed=70, much=1.):
    """布の色。すそほど泥でよごれ、spots（中心, 半径）に乾いた血のしみ"""
    def f(P, N, _):
        p = list(P.T.astype(F)); c = np.ones((len(P), 3)) * base * (1 + .07 * n3(p, .012, seed + 5))[:, None]; n = n3(p, .16, seed) + .5 * n3(p, .05, seed + 1)
        m = clamp(step(-.1, 1.5, n) * .55 + step(low, low - .55, P[:, 1]) * .55 * (1 + .5 * n)) * much; c = c * (1 - m[:, None]) + (dirt * .55 + c * .25) * m[:, None]
        for a, r in spots: k = np.linalg.norm((P - a) * [1, .75, 1], axis=1) / r + .26 * n3(p, .08, seed + 2) + .16 * n3(p, .030, seed + 3) + .06 * n3(p, .010, seed + 4); m = (1 - step(.90, 1.0, k)) * (.72 + .2 * step(.9, .5, k)); c = c * (1 - m[:, None]) + old_blood * m[:, None]
        return c
    return f


def skin_paint(w, spots=()):
    """体の肌。むら・血管・傷"""
    tone = np.array(w['skin'])

    def f(P, N, _):
        p = list(P.T.astype(F)); c = np.ones((len(P), 3)) * tone; lay = lambda m, col: np.add(c * (1 - m[:, None]), np.array(col) * m[:, None], out=c)
        lay(step(0, 1.5, n3(p, .10, 81)) * .5, tone * [1.15, 1.05, .9]); lay(step(0, 1.5, n3(p, .06, 82)) * .5, tone * [.62, .64, .72]); lay(np.exp(-(n3(p, .09, 83) / .05) ** 2) * .5 * step(-.3, .6, n3(p, .12, 84)), tone * [.42, .48, .62])
        a = arm(p, w['sx'])[1]; tip = step(UP + LOW + .03, UP + LOW + .16 * w.get('hand', 1), a) * (P[:, 1] > .6) * (np.abs(P[:, 0]) > w['sx'] + .1); lay(tip * .75, tone * [.22, .17, .17])
        for q, r in spots: k = np.linalg.norm(P - q, axis=1) / r + .25 * n3(p, .03, 85); lay(1 - step(.9, 1.35, k), tone * [.55, .2, .2]); lay(1 - step(.6, .8, k), [.12, .012, .010]); lay((1 - step(.2, .6, k)) * step(-.2, .8, n3(p, .008, 88)), [.27, .05, .035])
        return np.clip(c, 0, 1)
    return f


def eye_paint(P, N, c, w):
    """にごった目"""
    q = np.stack(hp(P.T, w), 1); s = np.sign(q[:, 0]); r = np.hypot(q[:, 0] - s * (EYE[0] - .0008), q[:, 1] - 1.6882); c = np.ones((len(P), 3)) * [.30, .22, .13]; c = np.where((r < .0062)[:, None], [.14, .10, .03], c); c = np.where((r < .0050)[:, None], [.62, .50, .20], c); return np.where((r < .0021)[:, None], [.03, .02, .01], c)


def flesh(w, arms=(-.01, .545), leg=None, trunk=None, spots=(), tris=(4200, 2400, 2400)):
    """頭・手・布からのぞく肌"""
    P = skin_paint(w, spots); h = w['head'] * .14
    out = [dict(mat='Head', bone='head', fn=lambda p: both(head(p, w), 1.465 - p[1]), tris=tris[0], cell=.0030, lo=(-h, 1.455, -h), hi=(h, 1.56 + .255 * w['head'], h)),
           dict(mat='Eye', bone='Helmet', fn=lambda p: eyes(p, w), paint=lambda P, N, c: eye_paint(P, N, c, w), tris=700, cell=.0018, lo=(-h, 1.64, 0), hi=(h, 1.56 + .17 * w['head'], h)),
           dict(mat='Bone', bone='teeth', col=rgb(0xb0a070), fn=lambda p: teeth(p, w), tris=420, cell=.0016, lo=(-h * .5, 1.57, .03), hi=(h * .5, 1.66, h)),
           dict(mat='Flesh', bone='hand', fn=lambda p: both(hand(p, w), UP + LOW - .045 - arm(p, w['sx'])[1]), paint=P, tris=tris[1], cell=.0032 * w.get('hand', 1) ** .5, lo=(-.80, .60, -.16), hi=(.80, 1.12, .18))]
    if arms: out.append(dict(mat='Flesh', bone='arm', fn=lambda p: tube(p, w, w['arm'], *arms) - n3(p, .05, 86) * .0012, paint=P, tris=tris[2], cell=.0050, **band(.88, 1.60, .74, .2)))
    if leg: out.append(dict(mat='Flesh', bone='legs', fn=lambda p: legs(p, w, *leg) - n3(p, .05, 87) * .0012, paint=P, tris=1500, cell=.0052, **band(leg[0] - .02, leg[1] + .02, .34, .24)))
    if trunk: out.append(dict(mat='Flesh', bone='body', fn=lambda p: np.maximum(torso(p, w, .001), np.maximum(trunk[0] - p[1], p[1] - trunk[1])), paint=P, tris=1800, cell=.006, **band(trunk[0] - .02, trunk[1] + .02, .40, .40)))
    return out


def trousers(w, mat, paint, ease=.012, amp=.006, hem=.07, holes=(), seed=1., top=1.04, tris=3000):
    def fn(p):
        x, y, z = abs3(p); rag = .020 * np.sin(np.arctan2(x - w['lx'], z) * 5 + seed + (p[0] > 0) * 2) + .010 * np.sin(np.arctan2(x - w['lx'], z) * 13)
        d = join(legs(p, w, hem - .05, 1.02, ease), both(torso(p, w, .009), y - 1.05, .01), .05); d = np.maximum(d, y - top); d = np.maximum(d, hem + rag - y)
        d = d - folds([x, y, z], (w['lx'], .54, 0), (0, 1, .12), .12, .046, amp, seed + (p[0] > 0) * 1.7, (0, 0, -1)) - folds([x, y, z], (w['lx'], hem + .06, 0), (0, 1, .1), .075, .034, amp, seed + 2) - folds([x, y, z], (w['lx'] * .6, .90, .06), (.55, 1, 0), .07, .040, amp * .7, seed + 4, (0, 0, 1)) - ripple(p, .0022, .14, seed)
        for i, (c, r) in enumerate(holes): d = hole(d, p, c, r, 90 + i * 2)
        return d
    return dict(mat=mat, bone='legs', fn=fn, paint=paint, tris=tris, cell=.0052, **band(hem - .06, top + .02, .34, .34))


def shoes(w, col, sole, tris=1300, rim=.022, **k):
    f = dict(mat='Leather', bone='shoe', cell=.0044, lo=(-.24, -.006, -.12), hi=(.24, k.get('tall', .10) + .02, .24))
    return [dict(fn=lambda p: shoe(p, w, rim, **k)[0], paint=soil(col, low=.4), tris=tris, **f), dict(fn=lambda p: shoe(p, w, rim, **k)[1], col=sole, tris=tris // 2, **f)]


def arm_folds(p, w, amp, seed):
    a = arm(p, w['sx']); return folds(a, (0, UP, 0), (0, 1, .15), .10, .036, amp, seed, (0, 0, 1)) + folds(a, (0, .07, 0), (.3, 1, 0), .06, .040, amp * .8, seed + 1, (-1, 0, 0)) * step(-.02, .05, a[1])


def sleeve_end(p, w, left, right, seed):
    """左右で長さの違う、ちぎれたそで"""
    a = arm(p, w['sx']); g = np.arctan2(a[0], a[2]); return a[1] - np.where(p[0] < 0, F(left), F(right)) + .016 * np.sin(g * 4 + seed) + .010 * np.sin(g * 11 + seed * 2)


neck_hole = lambda d, p, w, y=1.46, a=.020, b=.034: cut(d, np.maximum(rod(p, (0, 1.48, -.018), (0, 1.62, .004), w['neck'] + a, w['neck'] + b), y - p[1]), .006)


# ---------- 会社員 ----------
def walker(w):
    white, grey, tie = rgb(0xaeaa9a), rgb(0x3b3f4a), rgb(0x7c2430); R = [(0, .064), (.10, .064), (.22, .058), (.30, .056), (.42, .050), (.55, .044)]; cuts = [((.085, 1.16, .115), (.050, .060, .060)), ((-.150, 1.30, .02), (.035, .050, .060)), ((.05, 1.30, -.12), (.050, .075, .050))]
    def shirt(p):
        x, y, z = abs3(p); tail = .945 + .045 * np.sin(p[0] * 17 + 1) + .014 * np.sin(p[0] * 61 + z * 40); d = join(torso(p, w, .013 + .012 * step(1.12, .98, y)), both(tube(p, w, R, -.01, .6), sleeve_end(p, w, .17, .47, 1.), .003), .028); d = np.maximum(both(d, tail - y, .003), y - 1.575)
        d = d - arm_folds(p, w, .0060, 1.) - folds([x, y, z], (.10, 1.10, .06), (.45, 1, 0), .09, .05, .0042, 3. + lean(p), (0, 0, 1)) - ripple(p, .0030, .15, 2); d = neck_hole(d, p, w)
        d = cut(d, np.maximum(x - .045 * clamp((y - 1.40) / .09), np.maximum(1.40 - y, .02 - z)), .003); d = d + .0030 * np.exp(-((p[0] - .013) / .0022) ** 2) * (z > 0)
        for i, (c, r) in enumerate(cuts): d = hole(d, p, c, r, 100 + i * 2)
        return d
    def collar(p):
        x, y, z = abs3(p); a = rod(p, (0, 1.46, -.024), (0, 1.60, -.008), w['neck'] + .027, w['neck'] + .022); d = both(a, np.maximum(y - 1.540 + .034 * step(0, .06, z) + .006 * np.sin(p[0] * 50), 1.480 - y), .004); d = join(d, both(rod([x, y, z], (.026, 1.505, .052), (.066, 1.462, .070), .011, .006), .012 - x, .002), .006); return cut(d, rod(p, (0, 1.40, -.024), (0, 1.62, -.008), w['neck'] + .007), .002)
    def necktie(p):  # ゆるんで横にずれたネクタイ
        x, y, z = p; t = clamp((1.46 - y) / .40); xx = x - .012 - .050 * t ** 1.5; d = both(torso([x, y, z], w, .022 + .012 * t), np.maximum(np.abs(xx) - .010 - .024 * t, np.maximum(1.060 + .5 * np.abs(xx) - y, y - 1.462)), .004); d = both(np.maximum(d, -z), -torso(p, w, .006), .001); loop = np.maximum(np.abs(rod(p, (0, 1.40, .012), (0, 1.60, -.020), w['neck'] + .035, w['neck'] + .028)) - .003, np.abs(y - 1.500 + .42 * z) - .009)
        return join(np.minimum(d, loop), egg(p, (.010, 1.464, .098), (.018, .020, .014)), .006)
    belt = lambda p: both(both(torso(p, w, .0165), np.abs(p[1] - 1.010) - .017, .003), -torso(p, w, .004), .001)
    hurt = [(np.array([.085, 1.16, .11]), .105), (np.array([-.05, 1.43, .08]), .085), (np.array([-.19, 1.36, .0]), .085)]
    return flesh(w, trunk=(1.02, 1.52), leg=(.08, .66), spots=[(np.array([.085, 1.16, .11]), .045), (np.array([-.30, 1.20, .03]), .05)]) + [dict(mat='Hair', bone='Helmet', col=w['hair'], fn=lambda p: short_hair(p, w), tris=2000, cell=.0036, lo=(-.13, 1.58, -.15), hi=(.13, 1.87, .15)),
        dict(mat='Cloth', bone='body', fn=shirt, paint=soil(white, hurt, 1.05, 70, .9), tris=4600, cell=.0048, **band(.86, 1.60)), dict(mat='Cloth', bone='body', fn=collar, paint=soil(white, hurt[1:2], 1.0, 70), tris=800, cell=.0032, **band(1.44, 1.58, .13, .14)), dict(mat='Cloth', bone='body', fn=necktie, paint=soil(tie, (), 1.0, 72, .8), tris=800, cell=.0032, **band(1.04, 1.56, .16, .24)),
        dict(mat='Leather', bone='body', fn=belt, col=rgb(0x1c1512), tris=500, cell=.0044, **band(.98, 1.04, .24, .24)), trousers(w, 'Cloth', soil(grey, [(np.array([.10, .60, .08]), .10)], .9, 73), holes=[((.092, .56, .085), (.040, .055, .050)), ((-.10, .30, .05), (.035, .07, .05))])] + shoes(w, rgb(0x2a1d17), rgb(0x120e0c), tall=.085)


# ---------- パーカー（走る） ----------
def runner(w):
    col, denim = rgb(0x8a6d2c), rgb(0x33435e); R = [(0, .066), (.10, .068), (.22, .060), (.30, .058), (.42, .055), (.49, .052), (.515, .042), (.56, .042)]; cuts = [((-.09, 1.18, .13), (.045, .07, .06)), ((.14, 1.10, -.05), (.05, .06, .06)), ((-.06, 1.36, -.12), (.06, .09, .05))]
    def hoodie(p):
        x, y, z = abs3(p); g = .022 + .014 * np.exp(-((y - 1.02) / .05) ** 2); rag = .020 * np.sin(p[0] * 31 + z * 20) + .010 * np.sin(p[0] * 90 + z * 70); d = join(torso(p, w, g), both(tube(p, w, R, -.01, .6), sleeve_end(p, w, .530, .25, 2.), .003), .04); d = np.maximum(both(d, .925 + rag - y, .003), y - 1.575)
        d = d - arm_folds(p, w, .0080, 2.) - folds([x, y, z], (.06, 1.03, .05), (.2, 1, 0), .08, .045, .0034, 1. + lean(p)) - ripple(p, .0036, .16, 4); pocket = np.maximum(np.maximum(x - .112 + .5 * np.maximum(y - 1.03, 0), np.abs(y - 1.045) - .066), .02 - z); d = d - .0075 * step(.004, -.004, pocket); d = neck_hole(d, p, w, 1.45, .014, .030)
        for i, (c, r) in enumerate(cuts): d = hole(d, p, c, r, 110 + i * 2)
        return d
    def hood(p):
        x, y, z = abs3(p); a = chain([x, y, z], [(0, 1.500, -.112, .046), (.050, 1.515, -.090, .044), (.088, 1.535, -.030, .031), (.066, 1.510, .042, .024), (.018, 1.468, .086, .017)], .03); a = join(a, egg(p, (0, 1.445, -.118), (.082, .078, .036)), .04)
        return cut(a - folds([x, y, z], (.04, 1.50, -.09), (1, .5, .4), .10, .04, .0055, 2.) - ripple(p, .003, .09, 8), rod(p, (0, 1.46, -.018), (0, 1.64, .0), w['neck'] + .010, w['neck'] + .032), .01)
    hurt = [(np.array([-.09, 1.20, .12]), .11), (np.array([.0, 1.43, .10]), .10), (np.array([.28, 1.22, .0]), .07)]
    return flesh(w, trunk=(1.00, 1.52), leg=(.08, .66), spots=[(np.array([-.09, 1.18, .11]), .045), (np.array([.33, 1.14, .02]), .05)]) + [dict(mat='Hair', bone='Helmet', col=w['hair'], fn=lambda p: short_hair(p, w, .016, .0095, 4., 1.744), tris=2400, cell=.0036, lo=(-.14, 1.58, -.16), hi=(.14, 1.89, .16)),
        dict(mat='Jersey', bone='body', fn=hoodie, paint=soil(col, hurt, 1.05, 75, .85), tris=5000, cell=.0050, **band(.88, 1.60)), dict(mat='Jersey', bone='Chest', fn=hood, paint=soil(col * .9, hurt[1:2], 1.0, 76), tris=1300, cell=.0046, **band(1.34, 1.60, .17, .22)),
        trousers(w, 'Denim', soil(denim, (), .85, 77, .8), .008, .0070, .075, [((.092, .55, .075), (.045, .05, .05)), ((-.092, .53, .075), (.050, .065, .05)), ((-.11, .78, .07), (.03, .06, .05))], 3.)] + shoes(w, rgb(0x9a958a), rgb(0xa8a294), rim=.032, toe=.036, tall=.095, wide=1.06)


# ---------- ワンピース（長い髪） ----------
def drifter(w):
    col = rgb(0x7f8894); R = [(0, .055), (.08, .058), (.16, .060), (.24, .062), (.30, .064)]; cuts = [((.07, 1.22, .10), (.035, .055, .05)), ((-.10, 1.05, .08), (.04, .05, .05))]
    def dress(p):
        x, y, z = p; a = np.arctan2(x, z); t = clamp((1.07 - y) / .60); d = stack(y, x, z, [(.36, .236, .204, -.004), (.60, .212, .178, -.006), (.80, .192, .150, -.010), (.93, .178, .128, -.013), (1.02, .150, .110, -.008), (1.10, .136, .100, -.003)], 2.1); d = d - (.014 * t ** 1.1) * np.sin(a * 9 + .9 * np.sin(a * 3) + .6 * np.sin(y * 7)) - .005 * t * np.sin(a * 23 + 1)
        hem = .47 + .050 * np.sin(a * 3 + 1) + .030 * np.sin(a * 8) + .006 * np.sin(a * 21); slit = np.maximum(np.abs(a - .85) - .05 - .10 * clamp((.78 - y) / .3), y - .78); d = np.maximum(both(d, y - 1.085, .01), hem - y); d = cut(d, slit * .18, .002)
        top = join(both(torso(p, w, .014), np.maximum(1.0 - y, y - 1.575), .01), both(tube(p, w, R, -.01, .6), sleeve_end(p, w, .26, .15, 3.), .003), .026); top = top - ripple(p, .0024, .13, 6) - .0020 * np.sin(x * 210 + 3 * np.sin(y * 16)) * step(1.20, 1.08, y)
        d = join(d, top, .02); d = neck_hole(d, p, w, 1.44, .030, .048); d = d if w.get('far') else cut(d, np.maximum(d + .024, y - .80), .002)
        for i, (c, r) in enumerate(cuts): d = hole(d, p, c, r, 120 + i * 2)
        return d
    hurt = [(np.array([.03, 1.38, .09]), .085), (np.array([.07, 1.22, .10]), .07), (np.array([-.10, 1.05, .10]), .085), (np.array([.14, .58, .16]), .09)]
    return flesh(w, trunk=(1.02, 1.53), leg=(.08, .80), spots=[(np.array([.07, 1.22, .09]), .04), (np.array([-.12, .33, .03]), .05), (np.array([.27, 1.22, .02]), .045)]) + [dict(mat='Hair', bone='hair', col=w['hair'], fn=lambda p: long_hair(p, w), tris=3800, cell=.0038, lo=(-.14, 1.20, -.17), hi=(.14, 1.87, .16)),
        dict(mat='Cloth', bone='skirt', fn=dress, paint=soil(col, hurt, .95, 78, .75), tris=5200, cell=.0056, **band(.36, 1.60, .50, .28)), dict(mat='Flesh', bone='shoe', fn=lambda p: foot(p, w), paint=skin_paint(w), tris=1500, cell=.0036, lo=(-.16, -.006, -.08), hi=(.16, .17, .18))]


# ---------- 大型 ----------
def brute(w):
    tank, cargo = rgb(0x8f8a78), rgb(0x3d4232); cuts = [((.10, 1.12, .24), (.06, .07, .09)), ((-.14, 1.30, .14), (.045, .08, .08))]
    def shirt(p):
        x, y, z = abs3(p); rag = .028 * np.sin(p[0] * 21 + 2) + .012 * np.sin(p[0] * 67 + z * 50); d = np.maximum(torso(p, w, .008), np.maximum(1.00 + rag - y - .10 * step(.05, .2, z), y - 1.56)); d = d - folds([x, y, z], (.16, 1.14, .08), (.6, 1, 0), .11, .05, .0046, 2. + lean(p)) - ripple(p, .0028, .18, 7)
        d = cut(d, egg([x, y, z], (w['sx'] + .040, 1.42, -.01), (.085, .150, .26)), .006); d = cut(d, egg(p, (0, 1.56, .08), (.100, .120, .16)), .006)
        for i, (c, r) in enumerate(cuts): d = hole(d, p, c, r, 130 + i * 2)
        return d
    strap = lambda p: both(both(torso(p, w, .016), np.abs(p[0] * .80 + (p[1] - 1.24) * .60 - .01) - .020, .003), np.maximum(-torso(p, w, .0), np.maximum(1.02 - p[1], p[1] - 1.52)), .002)
    belt = lambda p: np.minimum(both(both(torso(p, w, .036), np.abs(p[1] - .955) - .024, .003), -torso(p, w, .010), .001), box(p, (0, .955, .205), (.034, .028, .014), .005))
    hurt = [(np.array([.10, 1.14, .22]), .12), (np.array([-.05, 1.42, .12]), .10)]
    return flesh(w, trunk=(.94, 1.54), spots=[(np.array([.10, 1.12, .23]), .06), (np.array([-.42, 1.22, .05]), .07), (np.array([.36, 1.40, .06]), .05)], tris=(4200, 2400, 3400)) + [dict(mat='Jersey', bone='body', fn=shirt, paint=soil(tank, hurt, 1.15, 79), tris=3400, cell=.0060, **band(.86, 1.60, .40, .42)),
        dict(mat='Leather', bone='body', fn=strap, paint=soil(rgb(0x3a2618), (), .5, 80), tris=900, cell=.0055, **band(1.0, 1.54, .40, .42)), dict(mat='Leather', bone='body', fn=belt, paint=soil(rgb(0x2a1d14), (), .5, 80), tris=800, cell=.0055, **band(.91, 1.0, .34, .34)),
        trousers(w, 'Cloth', soil(cargo, [(np.array([-.13, .70, .1]), .12)], .85, 81, .9), .016, .0090, .12, [((.13, .55, .11), (.055, .06, .06))], 5., 1.00, 3600), dict(mat='Flesh', bone='legs', fn=lambda p: legs(p, w, .44, .66), paint=skin_paint(w), tris=500, cell=.006, **band(.42, .68, .34, .24))] + shoes(w, rgb(0x2c231b), rgb(0x14100d), tris=1600, rim=.034, toe=.042, tall=.170, wide=1.28)


SLIM = [(.86, .142, .098, -.012), (.92, .152, .106, -.014), (.99, .150, .104, -.012), (1.08, .130, .090, -.006), (1.20, .134, .096, -.002), (1.32, .154, .108, -.002), (1.42, .158, .102, -.012), (1.50, .114, .078, -.022), (1.56, .066, .058, -.022)]
LADY = [(.86, .152, .102, -.014), (.92, .164, .110, -.016), (.99, .154, .102, -.012), (1.09, .122, .086, -.004), (1.20, .124, .088, .000), (1.32, .138, .096, .002), (1.42, .138, .088, -.010), (1.50, .094, .066, -.018), (1.56, .056, .050, -.018)]
HUGE = [(.86, .205, .150, -.008), (.92, .222, .165, -.004), (.99, .232, .172, .004), (1.08, .240, .178, .008), (1.20, .248, .176, .002), (1.32, .262, .172, -.010), (1.42, .250, .150, -.026), (1.50, .180, .120, -.036), (1.56, .110, .092, -.034)]
THIN = [(.05, .034, -.014, 0), (.10, .034, -.014, 0), (.20, .042, -.018, 0), (.33, .050, -.018, 0), (.44, .046, -.008, 0), (.54, .050, 0, 0), (.70, .062, 0, 0), (.86, .072, -.004, 0), (.98, .070, -.006, 0)]
BONY = [(0, .046), (.10, .043), (.20, .039), (.285, .036), (.36, .037), (.48, .027), (.56, .024)]
LOOKS = {
    'walker': dict(layers=walker, torso=SLIM, sx=.172, lx=.092, neck=.050, head=1.0, arm=BONY, leg=THIN, height=.97, skin=rgb(0x7d8370), hair=rgb(0x1f1b18), scalp=True, gash=[((.050, 1.632, .066), (.012, .016, .012))]),
    'runner': dict(style=dict(hunch=1.25, afL=96, afR=78, ae=26, walk=1.15, stride=.27, run=.53, rstride=.43, tilt=-10, leap=1), layers=runner, torso=SLIM, sx=.168, lx=.092, neck=.047, head=1.0, arm=BONY, leg=THIN, height=.95, skin=rgb(0x717b79), hair=rgb(0x2b2119), scalp=True, blood=1., gash=[((-.030, 1.735, .078), (.016, .010, .010))]),
    'drifter': dict(style=dict(hunch=.85, afL=66, afR=30, ae=26, walk=1.9, stride=.17, tilt=24), layers=drifter, torso=LADY, sx=.146, lx=.085, neck=.041, head=1.0, hand=.95, arm=[(k, v * .88) for k, v in BONY], leg=[(h, r * .93, c, o) for h, r, c, o in THIN], height=.91, skin=rgb(0x8e928a), hair=rgb(0x14110f), scalp=True, blood=.7, gash=[((.046, 1.640, .068), (.010, .020, .012))]),
    'brute': dict(style=dict(hunch=.75, afL=42, afR=36, ab=20, ae=30, walk=1.8, stride=.25, run=.80, rstride=.36, heavy=1, tilt=5), layers=brute, torso=HUGE, bulk=1.9, yoke=.078, belly=((0, 1.09, .070), (.190, .170, .165)), hump=((.10, 1.455, -.075), (.13, .085, .085)), sx=.262, lx=.128, neck=.078, head=1.02, jaw=1.3, hand=1.62, height=1.24, skin=rgb(0x696d5c), hair=rgb(0x1a1613), blood=.9, stitch=(.012, .050, 1.758),
                  arm=[(0, .088), (.10, .092), (.18, .088), (.285, .066), (.36, .076), (.46, .060), (.56, .042)], leg=[(.05, .050, -.012, 0), (.10, .052, -.014, 0), (.20, .068, -.020, 0), (.33, .078, -.020, 0), (.44, .070, -.008, 0), (.54, .078, 0, 0), (.70, .098, 0, 0), (.86, .112, -.004, 0), (.98, .108, -.006, 0)]),
}
