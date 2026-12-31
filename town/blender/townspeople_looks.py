# build_townspeople.py から読みこむ、4人それぞれの体つき・髪・服。
# MATS: 材質名 -> (粗さ, 布の画像, でこぼこの強さ, 画像1枚の大きさ m)
MATS = {'Skin': (.52, None, 0, 1), 'Hair': (.46, 'hair', .8, .10), 'Wool': (.86, 'twill', .5, .06), 'Jersey': (.92, 'jersey', .7, .07), 'Knit': (.95, 'knit', 1., .12), 'Denim': (.88, 'denim', .7, .07),
        'Cotton': (.80, 'jersey', .3, .05), 'Leather': (.38, 'leather', .5, .08), 'Metal': (.3, None, 0, 1)}
MALE = [(.86, .150, .105, -.012), (.92, .163, .114, -.014), (.99, .164, .112, -.012), (1.08, .149, .104, -.004), (1.20, .151, .107, .002), (1.32, .165, .116, .002), (1.42, .166, .108, -.008), (1.50, .118, .080, -.018), (1.56, .070, .060, -.020)]
WOMAN = [(.86, .160, .108, -.014), (.92, .172, .116, -.016), (.99, .163, .108, -.012), (1.09, .128, .092, -.002), (1.20, .132, .093, .002), (1.32, .146, .098, .000), (1.42, .144, .090, -.010), (1.50, .096, .066, -.018), (1.56, .058, .050, -.018)]
ALL = dict(lo=(-.62, .0, -.30), hi=(.62, 1.62, .30))
band = lambda lo, hi, x=.62, z=.28: dict(lo=(-x, lo, -z), hi=(x, hi, z))
abs3 = lambda p: [np.abs(p[0]), p[1], p[2]]


lean = lambda p: 1.5 * np.tanh(p[0] / .07)  # しわを左右で変える


def arm_folds(p, w, amp, seed):
    """ひじの内側・わき・そで口のしわ"""
    a = arm(p, w['sx']); s = np.where(p[0] > 0, 1., 2.3)
    q = lambda t: folds(a, (0, t, 0), (0, 1, .15), .10, .036, amp, seed, (0, 0, 1))
    return q(UP) + folds(a, (0, .07, 0), (.3, 1, 0), .06, .040, amp * .8, seed + 1, (-1, 0, 0)) * step(-.02, .05, a[1]) + folds(a, (0, UP + LOW - .06, 0), (0, 1, .1), .05, .026, amp * .7, seed + s, None) * step(.3, .4, a[1])


def trousers(w, r, amp, hem, seed, mat, col, crease=0., paint=None, tris=3000, top=1.05):
    def fn(p):
        x, y, z = abs3(p); d = join(leg(p, r, hem, 1.02), both(torso(p, w, .008), y - 1.05, .01), .05); d = np.maximum(d, y - top)
        d = d - folds([x, y, z], (.092, .54, 0), (0, 1, .12), .12, .046, amp, seed + (p[0] > 0) * 1.7, (0, 0, -1)) - folds([x, y, z], (.092, hem + .05, 0), (0, 1, .1), .075, .034, amp * 1.15, seed + 2 + (p[0] > 0) * 2.1)
        d = d - folds([x, y, z], (.05, .90, .06), (.55, 1, 0), .07, .040, amp * .7, seed + 4, (0, 0, 1)) - ripple(p, .0012, .16, seed)
        if crease: d = d - crease * np.exp(-((x - .092) / .006) ** 2) * step(0, .03, np.abs(z)) * (y < .86)
        return d
    return dict(mat=mat, bone='legs', col=col, fn=fn, tris=tris, cell=.0055, **({'paint': paint} if paint else {}), **band(hem - .02, 1.07, .26, .24))


def skin(w, **k): return [dict(mat='Skin', bone='head', col=(1, 1, 1), fn=lambda p: both(head(p, w), 1.475 - p[1]), tris=4600, cell=.0034, lo=(-.12, 1.46, -.13), hi=(.12, 1.83, .14), **k),
                          dict(mat='Skin', bone='hand', col=(1, 1, 1), fn=lambda p: both(hand(p, w), UP + LOW - .06 - arm(p, w['sx'])[1]), tris=3400, cell=.0030, lo=(-.62, .74, -.10), hi=(.62, 1.10, .11))]


def shoes(w, mat, col, solecol, tris=1500, sole_mat=None, **k):
    f = dict(cell=.0042, lo=(-.17, -.006, -.10), hi=(.17, k.get('tall', .10) + .02, .22))
    return [dict(mat=mat, bone='shoe', col=col, fn=lambda p: shoe(p, w, **k)[0], tris=tris, **f), dict(mat=sole_mat or mat, bone='shoe', col=solecol, fn=lambda p: shoe(p, w, **k)[1], tris=tris // 2, **f)]


def short_hair(w, col, amp, n, seed, front=1.752, lift=.016, tris=2600):
    """短い髪。生えぎわ・もみあげ・えりあしで切る"""
    def fn(p):
        s = w['head']; x, y, z = p[0] / s, (p[1] - 1.56) / s + 1.56, p[2] / s; ax = np.abs(x); d = egg([x, y, z], (0, 1.708, -.014), (.0785 + lift * .45, .096 + lift, .100 + lift * .6))
        d = join(d, egg([x, y, z], (.012, 1.785, .050), (.052, .020 + lift * .35, .042)), .03) - locks(p, w, amp, n, seed, -.018)
        line = front - .030 * step(.03, .07, ax) - .055 * step(.058, .074, ax) + .004 * np.sin(x * 160 + seed) ; nape = 1.632 - .02 * step(0, .05, -z - .05)
        d = cut(d, np.maximum(y - line, .020 - z - .10 * (line - y)), .006)
        return both(d, nape - y + .004 * np.sin(x * 210), .008) * s
    return dict(mat='Hair', bone='Helmet', col=col, fn=fn, tris=tris, cell=.0036, lo=(-.13, 1.58, -.15), hi=(.13, 1.86, .15))


def long_hair(w, col, amp, n, seed, end, fringe=True, tris=3600):
    """肩より長い髪。後ろと横に流れ、前髪がかかる"""
    def fn(p):
        s = w['head']; x, y, z = p[0] / s, (p[1] - 1.56) / s + 1.56, p[2] / s; ax = np.abs(x); d = egg([x, y, z], (0, 1.708, -.014), (.088, .108, .109))
        fall = stack(y, x, z, [(end - .02, .080, .030, -.088), (end + .07, .094, .036, -.082), (1.50, .098, .044, -.066), (1.60, .092, .062, -.042), (1.70, .088, .092, -.020), (1.74, .084, .096, -.016)], 2.3); fall = both(fall, np.maximum(y - 1.74, end - y + .012 * np.sin(x * 70 + seed)), .012); d = join(d, fall, .02)
        d = d - locks(p, w, amp, n, seed, .012); bang = 1.7135 + .006 * np.sin(x * 75 + seed) + .006 * np.sin(x * 190) if fringe else 1.752 - .9 * np.maximum(ax - .012, 0)
        line = bang - step(.052, .072, ax); return cut(d, np.maximum(y - line, .036 - z), .006) * s
    return dict(mat='Hair', bone='hair', col=col, fn=fn, tris=tris, cell=.0040, lo=(-.13, end - .04, -.16), hi=(.13, 1.86, .15))


# ---------- スーツの会社員 ----------
def salaryman(w):
    navy, white, tie = rgb(0x2a3142), rgb(0xf1f1ee), rgb(0x8c2030); R = [(0, .062), (.10, .062), (.22, .055), (.30, .053), (.42, .046), (.55, .041)]
    vee = lambda y: .074 * clamp((y - 1.225) / .255) ** .9
    def jacket(p):
        x, y, z = abs3(p); d = torso(p, w, .017 + .010 * step(1.1, .9, y) * 1.); d = join(d, sleeve(p, w, R, .522), .028); d = both(d, .845 + .035 * step(.05, .0, x) * (z > 0) - y, .006); d = np.maximum(d, y - 1.575)
        d = d - arm_folds(p, w, .0042, 1.) - folds([x, y, z], (.10, 1.14, .06), (.45, 1, 0), .07, .05, .0020, 3. + lean(p), (0, 0, 1)) - ripple(p, .0014, .2, 2); front = (z > .02) * 1.
        hole = np.maximum(np.maximum(x - vee(y), 1.225 - y), .03 - z); d = cut(d, hole, .003); d = cut(d, np.maximum(rod([x, y, z], (0, 1.50, -.02), (0, 1.60, -.01), .064), 1.46 - y), .004)
        slit = np.maximum(np.abs(p[0] + .004) - .0016, np.maximum(y - 1.225, .03 - z)); d = d + .006 * np.exp(-(np.maximum(slit, 0) / .002) ** 2); return d
    def lapel(p):
        x, y, z = abs3(p); g = jacket_in(p, .0235); v = vee(y); wide = .046 * clamp((y - 1.225) / .20) ** .7 * (1 - .55 * step(1.462, 1.478, y)) + .02 * step(1.475, 1.50, y)
        d = both(g, np.maximum(np.maximum(v - .002 - x, x - v - wide), np.maximum(1.232 - y, y - 1.535)), .004); return both(np.maximum(d, -.0 - z), -(jacket_in(p, .012)), .001)
    jacket_in = lambda p, g: torso(p, w, g)
    shirt = lambda p: both(both(torso(p, w, .007), np.maximum(np.abs(p[0]) - .115, np.maximum(1.19 - p[1], p[1] - 1.50)), .004), .0 - p[2], .004)
    def collar(p):
        x, y, z = abs3(p); a = rod(p, (0, 1.46, -.024), (0, 1.60, -.008), w['neck'] + .024, w['neck'] + .018); top = 1.545 - .030 * step(.0, .06, z); d = both(a, np.maximum(y - top, 1.485 - y - .0 * x), .004); wing = both(rod([x, y, z], (.018, 1.512, .046), (.046, 1.470, .066), .010, .006), .001 - x, .002)
        return cut(join(d, wing, .006), rod(p, (0, 1.40, -.024), (0, 1.62, -.008), w['neck'] + .003), .002)
    cuffs = lambda p: both(sleeve(p, w, R, UP + LOW + .003, -.007), UP + LOW - .06 - arm(p, w['sx'])[1], .003)
    def necktie(p):
        x, y, z = abs3(p); g = torso(p, w, .0135); wd = .012 + .024 * clamp((1.50 - y) / .30); d = both(g, np.maximum(x - wd, np.maximum(1.18 - y, y - 1.500)), .004); d = np.maximum(d, -z); return join(d, both(egg(p, (0, 1.496, .066), (.017, .019, .014)), -z), .004)
    def buttons(p): x, y, z = p; g = torso(p, w, .0245 ); return np.minimum(*[both(np.hypot(x - .012, y - c) - .0085, g, .002) + (z < 0) * .1 for c in (1.195, 1.095)])
    def flaps(p): x, y, z = abs3(p); g = torso(p, w, .0275); return both(np.maximum(g, -torso(p, w, .015)), np.maximum(np.maximum(np.abs(x - .108) - .046, np.abs(y - 1.005 + .10 * (x - .108)) - .017), .01 - z), .003)
    slacks = [(.075, .056, -.012), (.20, .060, -.014), (.36, .066, -.012), (.54, .072, -.002), (.70, .084, -.002), (.86, .086, -.004), (.98, .076, -.006)]
    def bag(p): c = (w['sx'] + .012, .665, .0); d = box(p, c, (.046, .135, .195), .014); d = d + .004 * np.exp(-((p[1] - .74) / .003) ** 2) * 1.; return np.minimum(d, np.maximum(np.abs(np.hypot(p[2] / 1.45, p[1] - .812) - .040) - .0075, np.abs(p[0] - c[0]) - .009))
    return skin(w) + [short_hair(w, rgb(0x1d1918), .0030, 15, 1., 1.756, .012), dict(mat='Wool', bone='body', col=navy, fn=jacket, tris=6400, cell=.0046, **band(.82, 1.60)), dict(mat='Wool', bone='body', col=navy * .92, fn=lapel, tris=900, cell=.0036, **band(1.20, 1.56, .17, .2)),
                      dict(mat='Cotton', bone='inner', col=white, fn=shirt, tris=700, cell=.005, **band(1.16, 1.53, .2, .2)), dict(mat='Cotton', bone='body', col=white, fn=collar, tris=1300, cell=.0030, **band(1.45, 1.57, .1, .12)), dict(mat='Cotton', bone='body', col=white, fn=cuffs, tris=500, cell=.004, **band(.90, 1.10, .56, .1)),
                      dict(mat='Cotton', bone='body', col=tie, fn=necktie, tris=600, cell=.0034, **band(1.16, 1.53, .06, .2)), dict(mat='Leather', bone='body', col=rgb(0x15161a), fn=buttons, tris=160, cell=.003, **band(1.07, 1.22, .04, .2)), dict(mat='Wool', bone='body', col=navy * .85, fn=flaps, tris=400, cell=.0036, **band(.97, 1.04, .2, .2)),
                      trousers(w, slacks, .0040, .045, 1., 'Wool', navy * .95, .004), *shoes(w, 'Leather', rgb(0x241a16), rgb(0x100d0c), sole=.02, toe=.030, tall=.085), dict(mat='Leather', bone='Bag', col=rgb(0x33221a), fn=bag, tris=1000, cell=.005, lo=(.08, .50, -.24), hi=(.36, .90, .24), straight=True)]


# ---------- パーカーの若者 ----------
def hoodie_youth(w):
    green, denim, dark = rgb(0x3f6b52), rgb(0x3c5277), rgb(0x23262c); R = [(0, .068), (.10, .070), (.22, .064), (.30, .061), (.42, .057), (.49, .053), (.515, .041), (.545, .040)]
    def hoodie(p):
        x, y, z = abs3(p); g = .026 + .014 * np.exp(-((y - 1.02) / .05) ** 2) - .006 * step(.965, .945, y); d = join(torso(p, w, g), sleeve(p, w, R, .538), .045); d = both(d, .915 - y, .008); d = np.maximum(d, y - 1.575)
        d = d - arm_folds(p, w, .0075, 2.) - folds([x, y, z], (.06, 1.03, .05), (.2, 1, 0), .06, .045, .0022, 1. + lean(p)) - folds([x, y, z], (.13, 1.36, .05), (.8, 1, 0), .06, .05, .0014, 5. + lean(p), (0, 0, 1)) - ripple(p, .0030, .17, 4)
        rib = np.exp(-((y - .935) / .022) ** 8); d = d - rib * .0014 * np.sin(np.arctan2(p[0], z) * 90); a = arm(p, w['sx']); d = d - step(.505, .515, a[1]) * .0014 * np.sin(np.arctan2(a[0], a[2]) * 34)
        pocket = np.maximum(np.maximum(x - .118 + .5 * np.maximum(y - 1.03, 0), np.abs(y - 1.045) - .068), .02 - z); d = d - .0075 * step(.004, -.004, pocket)
        return cut(d, np.maximum(rod(p, (0, 1.50, -.01), (0, 1.60, .01), w['neck'] + .014, w['neck'] + .026), 1.45 - y), .008)
    def hood(p):
        x, y, z = abs3(p); a = chain([x, y, z], [(0, 1.500, -.112, .046), (.050, 1.515, -.090, .044), (.088, 1.535, -.030, .031), (.066, 1.515, .042, .024), (.018, 1.474, .086, .017)], .03); a = join(a, egg(p, (0, 1.455, -.118), (.082, .070, .036)), .04)
        a = a - folds([x, y, z], (.04, 1.50, -.09), (1, .5, .4), .10, .04, .0050, 2.) - ripple(p, .002, .1, 8); return cut(a, rod(p, (0, 1.48, -.018), (0, 1.64, .0), w['neck'] + .010, w['neck'] + .030), .01)
    cords = lambda p: np.minimum(*[chain(p, [(s * .020, 1.478, .098, .0028), (s * .027, 1.41, .1335, .0028), (s * .024, e, .1430, .0034)], .001) for s, e in ((-1, 1.315), (1, 1.335))])
    tee = lambda p: both(rod(p, (0, 1.45, -.022), (0, 1.60, -.008), w['neck'] + .016, w['neck'] + .005), np.maximum(1.47 - p[1], p[1] - 1.528 + .3 * np.maximum(p[2], 0)), .003)
    jeans = [(.070, .057, -.012), (.20, .058, -.014), (.36, .064, -.012), (.54, .068, -.002), (.70, .080, -.002), (.86, .080, -.004), (.98, .066, -.006)]
    def wash(P, N, c): f = np.exp(-((P[:, 1] - .72) / .13) ** 2) * step(.0, .06, P[:, 2]) * .55 + np.exp(-((P[:, 1] - .54) / .05) ** 2) * step(0, .05, P[:, 2]) * .35; seam = np.exp(-((np.abs(P[:, 0]) - .165) / .004) ** 2) * 0; return c * (1 + f - seam)[:, None]
    def pack(p):
        x, y, z = abs3(p); d = join(box(p, (0, 1.235, -.205), (.135, .195, .060), .045), box(p, (0, 1.155, -.262), (.105, .095, .024), .022), .012); d = d + .0035 * np.exp(-((np.hypot(x / .118, (y - 1.24) / .185) - 1) * .15 / .003) ** 2) - ripple(p, .002, .14, 3); return join(d, np.maximum(np.abs(np.hypot(p[0], y - 1.44) - .026) - .006, np.abs(z + .165) - .008), .004)
    def straps(p): x, y, z = abs3(p); g = np.abs(torso(p, w, .036) - .002) - .0065; return both(both(g, np.abs(x - .098 - .10 * np.maximum(1.30 - y, 0)) - .024, .004), np.maximum(1.10 - y, -z - .15), .004)
    return skin(w) + [short_hair(w, rgb(0x2a2220), .0062, 11, 4., 1.728, .021, 3400), dict(mat='Jersey', bone='body', col=green, fn=hoodie, tris=6800, cell=.005, **band(.89, 1.60)), dict(mat='Jersey', bone='Chest', col=green * .93, fn=hood, tris=1900, cell=.0045, **band(1.36, 1.60, .16, .2)), dict(mat='Cotton', bone='Chest', col=rgb(0xe4e4de), fn=cords, tris=300, cell=.0028, **band(1.29, 1.50, .05, .17)),
                      dict(mat='Cotton', bone='Chest', col=rgb(0xe9e8e2), fn=tee, tris=300, cell=.004, **band(1.46, 1.54, .1, .1)), trousers(w, jeans, .0068, .052, 3., 'Denim', denim, 0, wash, 3400), *shoes(w, 'Leather', rgb(0xe8e6e0), rgb(0xf4f3ee), sole=.034, toe=.036, tall=.095, wide=1.06),
                      dict(mat='Cotton', bone='Chest', col=dark, fn=pack, tris=1700, cell=.0055, **band(1.0, 1.50, .18, .32)), dict(mat='Cotton', bone='body', col=dark * .9, fn=straps, tris=1000, cell=.0042, **band(1.08, 1.56, .2, .2))]


# ---------- カーディガンの人 ----------
def casual_woman(w):
    camel, cream, green = rgb(0xc08e58), rgb(0xf2ece0), rgb(0x59683f); R = [(0, .056), (.10, .057), (.22, .052), (.30, .050), (.42, .048), (.49, .046), (.515, .036), (.545, .035)]
    gap = lambda y: .038 + .035 * clamp((y - 1.20) / .28) + .012 * clamp((1.15 - y) / .2)
    def cardigan(p):
        x, y, z = abs3(p); d = join(torso(p, w, .020 + .006 * step(1.1, .95, y)), sleeve(p, w, R, .535), .035); d = both(d, .900 - y, .008); d = np.maximum(d, y - 1.575); d = d - arm_folds(p, w, .0052, 3.) - folds([x, y, z], (.09, 1.08, .04), (.35, 1, 0), .08, .05, .0022, 2. + lean(p)) - ripple(p, .0020, .17, 6)
        edge = np.exp(-((x - gap(y) - .012) / .010) ** 4) * (z > 0); d = d - .0035 * edge; d = cut(d, np.maximum(x - gap(y), .02 - z), .004); return cut(d, np.maximum(rod(p, (0, 1.47, -.02), (0, 1.60, .0), w['neck'] + .020, w['neck'] + .035), 1.42 - y), .006)
    def blouse(p):
        x, y, z = abs3(p); d = both(torso(p, w, .009), np.maximum(x - .094, np.maximum(1.02 - y, y - 1.52)), .006); d = cut(d, egg(p, (0, 1.545, .055), (.062, .075, .070)), .004); return d - .0016 * np.sin(p[0] * 260 + 3 * np.sin(y * 20)) * step(1.42, 1.1, y) * (z > 0)
    def skirt(p):
        x, y, z = p; a = np.arctan2(x, z); t = clamp((1.07 - y) / .60); d = stack(y, x, z, [(.40, .262, .222, -.004), (.60, .232, .192, -.006), (.80, .204, .156, -.010), (.93, .186, .132, -.013), (1.02, .150, .108, -.008), (1.10, .134, .098, -.003)], 2.1)
        d = d - (.013 * t ** 1.2) * np.sin(a * 13 + .8 * np.sin(a * 3) + .5 * np.sin(y * 7)) - .004 * t * np.sin(a * 29 + 1); hem = .44 + .006 * np.sin(a * 5); shell = d + .013; d = both(d, np.maximum(hem - y, y - 1.085), .004); return cut(d, np.maximum(shell, y - .80), .003)
    legs = lambda p: leg(p, [(.05, .036, -.014), (.10, .035, -.014), (.20, .044, -.018), (.33, .054, -.018), (.44, .050, -.008), (.54, .054, 0.), (.70, .070, 0.)], .05, .56)
    def tote(p):
        c = (-(w['sx'] + .122), .975, -.03); d = box(p, c, (.036, .150, .175), .022); d = d - ripple(p, .0045, .16, 5) - .003 * np.sin(p[2] * 40) * step(1.05, 1.12, p[1]); s = [chain([p[0], p[1], p[2]], [(c[0] + .02 * k, 1.12, -.085, .0065), (-w['sx'] - .035, 1.40, -.092, .0065), (-w['sx'] - .002, 1.500, -.055, .0065), (-w['sx'] + .030, 1.532, -.018, .0065), (-w['sx'] - .002, 1.500, .028, .0065), (-w['sx'] - .035, 1.40, .066, .0065), (c[0] + .02 * k, 1.12, .070, .0065)], .01) for k in (1,)]; return np.minimum(d, s[0])
    pendant = lambda p: np.minimum(np.maximum(np.abs(np.hypot(p[0], (p[1] - 1.505) * 1.0) - .052) - .0012, np.abs(torso(p, w, .004)) - .002) + (p[1] > 1.50) * .05, 1.)
    return skin(w) + [long_hair(w, rgb(0x4a2f22), .0042, 16, 2., 1.36), dict(mat='Knit', bone='body', col=camel, fn=cardigan, tris=6200, cell=.0046, **band(.88, 1.60, .58, .24)), dict(mat='Cotton', bone='inner', col=cream, fn=blouse, tris=1500, cell=.005, **band(1.0, 1.54, .2, .2)), dict(mat='Skin', bone='Chest', col=(1, 1, 1), fn=lambda p: both(torso(p, w, .001), np.maximum(1.42 - p[1], p[1] - 1.53), .004), tris=500, cell=.005, **band(1.40, 1.55, .17, .14)),
                      dict(mat='Wool', bone='skirt', col=green, fn=skirt, tris=3600, cell=.0062, **band(.40, 1.10, .31, .27)), dict(mat='Skin', bone='legs', col=(.97, .95, .94), fn=legs, tris=900, cell=.005, **band(.04, .70, .2, .12)), *shoes(w, 'Leather', rgb(0x6b3f26), rgb(0x2a1a12), sole=.020, toe=.031, tall=.150, heel=.012), dict(mat='Cotton', bone='Chest', col=rgb(0xd9cbb0), fn=tote, tris=1500, cell=.0055, lo=(-.42, .79, -.24), hi=(-.08, 1.58, .22), straight=True)]


# ---------- コートの人 ----------
def coat_woman(w):
    beige, black, rust = rgb(0xc3a273), rgb(0x26262b), rgb(0x9a4a36); R = [(0, .061), (.10, .062), (.22, .058), (.30, .057), (.42, .054), (.55, .050)]
    vee = lambda y: .078 * clamp((y - 1.285) / .20) ** .9
    body = lambda p, g: join(torso(p, w, g), stack(p[1], p[0], p[2], [(.52, .218 + g, .176 + g, -.012), (.70, .196 + g, .154 + g, -.013), (.88, .174 + g, .122 + g, -.015), (.98, .150 + g, .100 + g, -.010), (1.08, .118 + g, .084 + g, -.002)], 2.2) + (p[1] > 1.12) * .1, .02)
    def coat(p):
        x, y, z = abs3(p); a = np.arctan2(p[0], z); d = join(body(p, .022), sleeve(p, w, R, .530), .034); t = clamp((1.02 - y) / .45); d = d - .010 * t * np.sin(a * 9 + 1 + .6 * np.sin(y * 9)); shell = d + .014; d = both(d, .555 - y, .006); d = np.maximum(d, y - 1.575)
        d = d - arm_folds(p, w, .0050, 4.) - folds([x, y, z], (.05, 1.10, .0), (.12, 1, 0), .055, .040, .0042, 2. + lean(p)) - ripple(p, .0018, .19, 7); d = cut(d, np.maximum(np.maximum(x - vee(y), 1.285 - y), .03 - z), .003); d = cut(d, np.maximum(rod(p, (0, 1.49, -.02), (0, 1.60, -.0), w['neck'] + .020), 1.45 - y), .004)
        slit = np.abs(p[0] - .052 - .03 * t); d = d + .0065 * np.exp(-(slit / .0035) ** 2) * (z > 0) * (y < 1.285); return cut(d, np.maximum(shell, y - .82), .003)
    def lapel(p):
        x, y, z = abs3(p); v = vee(y); wide = .062 * clamp((y - 1.285) / .13) ** .7 * (1 - .5 * step(1.455, 1.470, y)); d = both(torso(p, w, .0305), np.maximum(np.maximum(v - .003 - x, x - v - wide), np.maximum(1.29 - y, y - 1.50)), .004); return np.maximum(both(d, -torso(p, w, .016), .001), -z)
    def collar(p):
        x, y, z = abs3(p); o = rod(p, (0, 1.46, -.030), (0, 1.60, -.024), w['neck'] + .046, w['neck'] + .030); d = both(o, np.maximum(y - 1.585 + .55 * np.maximum(z + .02, 0), 1.475 - y - .25 * np.maximum(z, 0)), .006); d = np.maximum(d, z - .060); return cut(d, rod(p, (0, 1.40, -.026), (0, 1.66, -.016), w['neck'] + .024, w['neck'] + .024), .004)
    def belt(p):
        x, y, z = p; d = both(both(body(p, .0315), np.abs(y - 1.095 - .006 * np.sin(np.arctan2(x, z) * 2)) - .021, .004), -torso(p, w, .012), .001); tail = chain(p, [(.030, 1.09, .118, .011), (.050, 1.02, .134, .013), (.058, .90, .150, .012)], .01); return np.minimum(d, join(tail, egg(p, (.024, 1.095, .120), (.020, .018, .014)), .006))
    def buttons(p): x, y, z = p; g = body(p, .030); return np.minimum.reduce([both(np.hypot(x - a, y - b) - .0105, g, .002) + (z < 0) * .1 for a in (-.045, .100) for b in (1.225, 1.165, .985)])
    def turtle(p): d = rod(p, (0, 1.45, -.024), (0, 1.60, -.010), w['neck'] + .018, w['neck'] + .013); d = both(d, p[1] - 1.568 + .2 * np.maximum(p[2], 0), .008); return join(d - .0014 * np.sin(np.arctan2(p[0], p[2] + .02) * 44), both(torso(p, w, .009), np.maximum(np.abs(p[0]) - .105, np.maximum(1.25 - p[1], p[1] - 1.50)), .004), .012)
    slim = [(.10, .046, -.014), (.20, .050, -.017), (.33, .058, -.017), (.44, .056, -.008), (.54, .060, 0.), (.70, .074, 0.), (.86, .086, -.004), (.98, .085, -.006)]
    def tail(p):
        s = w['head']; x, y, z = p[0] / s, (p[1] - 1.56) / s + 1.56, p[2] / s; d = chain([x, y, z], [(0, 1.728, -.112, .020), (0, 1.700, -.142, .027), (0, 1.610, -.146, .030), (.004, 1.500, -.130, .022), (.010, 1.420, -.128, .006)], .02); return (d - .003 * np.sin(np.arctan2(x, z + .14) * 9 + y * 25)) * s
    def cap(p):
        s = w['head']; x, y, z = p[0] / s, (p[1] - 1.56) / s + 1.56, p[2] / s; ax = np.abs(x); d = egg([x, y, z], (0, 1.708, -.014), (.0825, .102, .104)); a = np.arctan2(ax, y - 1.728); d = d - .0022 * np.sin(np.arctan2(x, y - 1.72 + .3 * (z + .11)) * 22)
        side = np.maximum(egg([ax, y, z], (.070, 1.665, .032), (.010, .050, .013)), 1.60 - y); line = 1.758 - 9 * np.maximum(ax - .010, 0) ** 2 * 1.6 - .06 * step(.058, .076, ax); d = cut(d, np.maximum(y - line, .018 - z), .006); return join(both(d, 1.640 - y, .010), side, .008) * s
    def purse(p): c = (w['sx'] + .012, .735, .0); d = box(p, c, (.040, .080, .115), .020); d = d + .003 * np.exp(-((p[1] - .765) / .003) ** 2); return np.minimum(d, np.maximum(np.abs(np.hypot(p[2] / 1.0, (p[1] - .820) * .95) - .062) - .0055, np.abs(p[0] - c[0]) - .006))
    hair = rgb(0x231b19)
    return skin(w) + [dict(mat='Hair', bone='Helmet', col=hair, fn=cap, tris=2400, cell=.0036, lo=(-.12, 1.56, -.15), hi=(.12, 1.85, .14)), dict(mat='Hair', bone='hair', col=hair, fn=tail, tris=900, cell=.004, lo=(-.06, 1.38, -.21), hi=(.07, 1.80, -.05)), dict(mat='Wool', bone='skirt', col=beige, fn=coat, tris=7400, cell=.0052, **band(.53, 1.60, .60, .26)), dict(mat='Wool', bone='body', col=beige * .95, fn=lapel, tris=900, cell=.0038, **band(1.26, 1.53, .19, .2)),
                      dict(mat='Wool', bone='Chest', col=beige * .95, fn=collar, tris=900, cell=.0038, **band(1.45, 1.60, .13, .15)), dict(mat='Wool', bone='body', col=beige * .86, fn=belt, tris=1100, cell=.0042, **band(.87, 1.13, .2, .2)), dict(mat='Leather', bone='body', col=rgb(0x3b2a1e), fn=buttons, tris=420, cell=.0034, **band(.96, 1.25, .13, .2)), dict(mat='Knit', bone='inner', col=rust, fn=turtle, tris=1200, cell=.004, **band(1.23, 1.58, .2, .15)),
                      trousers(w, slim, .0030, .11, 5., 'Wool', black, 0, None, 1500, .66), *shoes(w, 'Leather', rgb(0x1b1718), rgb(0x0e0c0c), sole=.018, toe=.030, tall=.17, heel=.028), dict(mat='Leather', bone='Bag', col=rgb(0x5d2b20), fn=purse, tris=900, cell=.0045, lo=(.06, .62, -.15), hi=(.34, .92, .15), straight=True)]


LOOKS = {
    'salaryman': dict(layers=salaryman, female=False, torso=MALE, sx=.172, neck=.056, head=1., scale=.965, skin=rgb(0xdcb08e), hair=rgb(0x1d1918), lip=rgb(0xb8776a), beard=.20),
    'casual_woman': dict(layers=casual_woman, female=True, torso=WOMAN, sx=.146, neck=.043, head=1.04, hand=.92, bust=True, scale=.895, skin=rgb(0xecc4a6), hair=rgb(0x4a2f22), lip=rgb(0xc8685f)),
    'hoodie_youth': dict(layers=hoodie_youth, female=False, torso=MALE, sx=.170, neck=.054, head=1.02, scale=.955, skin=rgb(0xe2b896), hair=rgb(0x2a2220), lip=rgb(0xc08072), beard=.05),
    'coat_woman': dict(layers=coat_woman, female=True, torso=WOMAN, sx=.148, neck=.044, head=1.03, hand=.92, bust=True, scale=.92, skin=rgb(0xe8bfa0), hair=rgb(0x231b19), lip=rgb(0xb84f4c)),
}
