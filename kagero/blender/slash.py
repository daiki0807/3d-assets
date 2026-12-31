"""KAGERO の「斬る」動き。両手で、右の袈裟斬り → 左の袈裟斬り → 残心 → 立ち姿。

実際の太刀筋を手本にしている（出典は README）。
  刃筋   … 刀は1枚の平面の中で回し、刃をいつも進む向きに向ける
  序破急 … ゆっくり振りかぶり、斬る瞬間に一気に速くする。手は秒速8〜10m、重心は秒速約2m
  体     … 肩と腰をそろえて回し、上体はあまり倒さない。足の着地と斬る瞬間を合わせ、止めずに斬り抜く
刀と体の通り道だけを下の表で決め、腕と足の曲がりは逆算する。座標は 1 = 1m、+Z が正面、-X が本人の右。"""
import numpy as np
from armor_kit import unit

FPS = 60
TEMPO = 1.0  # 大きいほど、ゆっくり
HANDS = .118  # 右手と左手の間かく
CENTER = np.array([0, .150, .02])  # 刀を振る円の中心（胸の骨から）
# 刀の通り道。斬る平面のかたむき（+ は右上から左下、- は左上から右下）と、その平面の中での角度（90 = 真上、0 = 正面、- = 下）
#  秒   かたむき  刀の角度  手の角度  手の遠さ
SWORD = [
    (.00, 20, None, -70, .45),                                          # 立ち姿
    (.34, 12, 42, -14, .33),                                            # 左手をそえる
    (0.700, 34, 124, 78, .45), (0.840, 34, 140, 84, .465),                   # 振りかぶって、ためる
    (0.895, 34, 144, 68, 0.48), (0.932, 34, 122, 50, 0.51), (0.968, 34, 72, 22, 0.535), (1.004, 34, 18, -9, 0.54), (1.040, 34, -24, -34, 0.525), (1.075, 34, -41, -51, 0.49),  # 手が先に下り、刀は遅れて走る
    (1.170, 34, -38, -54, .465), (1.300, 34, -40, -55, .465),   # ピタッと止める
    (1.56, 4, 44, 8, .34),
    (1.830, -34, 124, 78, .45), (1.970, -34, 140, 84, .465),                   # 振りかぶって、ためる
    (2.025, -34, 144, 68, 0.48), (2.062, -34, 122, 50, 0.49), (2.098, -34, 72, 22, 0.50), (2.134, -34, 18, -9, 0.495), (2.170, -34, -24, -34, 0.485), (2.205, -34, -41, -51, 0.475),  # 手が先に下り、刀は遅れて走る
    (2.300, -34, -38, -54, .465), (2.430, -34, -40, -55, .465),   # ピタッと止める
    (2.72, -33, -41, -56, .46),                                         # 残心
    (3.06, -4, 14, -30, .34), (3.46, 16, -14, -52, .38), (4.05, 20, None, -70, .45)]
#  秒   腰: 左右  上下   前後 | ひねり: 腰  胸 | 前かがみ
BODY = [(.00, 0, 0, 0, 0, 0, 0), (.34, 0, -.03, -.02, -8, -10, 0), (.68, -.03, -.05, -.05, -27, -33, -5), (.83, -.035, -.085, -.02, -31, -39, -7), (.90, -.015, -.10, .115, -12, -24, -2), (.96, 0, -.125, .25, 22, 21, 7), (1.01, .01, -.165, .345, 36, 42, 12), (1.06, .01, -.195, .40, 38, 47, 13), (1.18, .01, -.18, .405, 37, 45, 11), (1.32, .01, -.18, .41, 36, 45, 11),
        (1.56, .01, -.12, .42, 14, 18, 4), (1.81, .025, -.09, .44, 26, 33, -5), (1.96, .03, -.12, .475, 30, 38, -7), (2.03, .015, -.13, .59, 11, 22, -2), (2.09, 0, -.15, .715, -22, -21, 7), (2.14, -.01, -.18, .81, -36, -42, 12), (2.19, -.01, -.205, .865, -37, -46, 13), (2.31, -.01, -.185, .87, -36, -44, 11), (2.72, -.01, -.18, .87, -35, -44, 10),
        (3.06, 0, -.10, .42, -12, -15, 2), (3.46, 0, -.05, .16, -3, -4, 0), (3.80, 0, -.01, .02, 0, 0, 0), (4.05, 0, 0, 0, 0, 0, 0)]
LAG = .010, .010  # 力は 腰 → 胸 → 腕 の順に伝わる。前かがみ・胸のひねりが、腰からおくれる秒数
#  秒   肩の骨: 上がり 前への伸び（度）
SHOULDER = [(.00, 0, 0), (.34, 2, 5), (.70, 16, 2), (.87, 18, 0), (.95, 6, 12), (1.02, -5, 17), (1.10, -7, 12), (1.32, -5, 10), (1.56, 3, 6), (1.83, 16, 2), (2.00, 18, 0), (2.08, 6, 12), (2.15, -5, 17), (2.23, -7, 12), (2.72, -5, 10), (3.20, 0, 4), (3.80, 0, 0), (4.05, 0, 0)]
#  秒   前後  高さ  かかとの上がり（度）。後ろ足で地面をけってから、体と刀が出る
RIGHT = [(.00, 0, 0, 0), (.74, 0, 0, 0), (.86, .24, .085, -8), (.985, .66, 0, 0), (1.90, .66, 0, 0), (2.04, .66, .035, 24), (2.13, .66, .05, 32), (2.32, .66, .035, 24), (2.70, .66, .035, 22), (3.16, .66, 0, 0), (3.36, .32, .05, 4), (3.58, 0, 0, 0), (4.05, 0, 0, 0)]
LEFT = [(.00, 0, 0, 0), (.77, 0, 0, 0), (.91, 0, .035, 24), (1.00, 0, .05, 32), (1.19, 0, .035, 24), (1.80, 0, .035, 22), (1.97, .48, .085, -6), (2.115, 1.10, 0, 0), (2.72, 1.10, 0, 0), (2.94, .50, .055, 4), (3.16, 0, 0, 0), (4.05, 0, 0, 0)]
#  秒   左手が柄をにぎっている度合い  指の曲げ
GRIP = [(.00, 0, 0), (.08, 0, 0), (.38, 1, .35), (.48, 1, 1), (2.80, 1, 1), (2.92, 1, .35), (3.40, 0, 0), (4.05, 0, 0)]
#  秒   ひじの張る向き: 右腕、左腕
ELBOW = [(.00, None, None), (.34, (-.7, -.7, -.2), (.7, -.7, -.2)), (.70, (-.95, -.05, .35), (.90, -.10, .45)), (.90, (-.75, -.60, .20), (.70, -.65, .25)), (1.05, (-.60, -.80, .05), (.30, -.75, -.60)), (1.30, (-.60, -.80, .05), (.28, -.75, -.62)), (1.54, (-.65, -.75, .05), (.65, -.75, .05)),
         (1.86, (-.90, -.10, .45), (.95, -.05, .35)), (2.03, (-.70, -.65, .25), (.75, -.60, .20)), (2.18, (-.30, -.75, -.60), (.60, -.80, .05)), (2.66, (-.28, -.75, -.62), (.60, -.80, .05)), (3.06, (-.65, -.75, -.10), (.65, -.75, -.10)), (4.05, None, None)]


def blur(v, sigma):
    """両はしの値を変えずに、時間方向になめらかにする（sigma はコマ数）"""
    n = min(int(np.ceil(sigma * 3)), len(v) - 1); w = np.exp(-np.arange(-n, n + 1) ** 2 / (2 * sigma ** 2)); w /= w.sum()
    p = np.concatenate([2 * v[:1] - v[n:0:-1], v, 2 * v[-1:] - v[-2:-n - 2:-1]]); return np.stack([np.convolve(p[:, i], w, 'valid') for i in range(v.shape[1])], 1)


def steady(q):
    q = np.array(q, float)
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0: q[i] = -q[i]
    return q


def curve(T, v, t):
    """行きすぎない3次曲線（PCHIP）"""
    T, v = np.asarray(T, float), np.asarray(v, float); h = np.diff(T)[:, None]; d = np.diff(v, axis=0) / h; m = np.zeros_like(v); a, b = d[:-1], d[1:]; w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; ok = a * b > 0
    m[1:-1] = np.where(ok, (w1 + w2) / np.where(ok, w1 / np.where(ok, a, 1) + w2 / np.where(ok, b, 1), 1), 0)
    i = np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2); s = ((t - T[i]) / h[i, 0])[:, None]
    return (1 + 2 * s) * (1 - s) ** 2 * v[i] + s * (1 - s) ** 2 * h[i] * m[i] + s * s * (3 - 2 * s) * v[i + 1] + s * s * (s - 1) * h[i] * m[i + 1]


def quat(M):
    """回転行列（列が軸）→ x, y, z, w"""
    out = []
    for m in M:
        K = np.array([[m[0, 0] - m[1, 1] - m[2, 2], m[0, 1] + m[1, 0], m[0, 2] + m[2, 0], m[2, 1] - m[1, 2]], [0, m[1, 1] - m[0, 0] - m[2, 2], m[1, 2] + m[2, 1], m[0, 2] - m[2, 0]], [0, 0, m[2, 2] - m[0, 0] - m[1, 1], m[1, 0] - m[0, 1]], [0, 0, 0, m[0, 0] + m[1, 1] + m[2, 2]]])
        out.append(np.linalg.eigh(np.triu(K) + np.triu(K, 1).T)[1][:, -1])
    return steady(out)


def basis(a, b):
    a = unit(a); b = unit(b - a * (a * b).sum(-1, keepdims=True)); return np.stack([a, b, np.cross(a, b)], -1)


def limb(S, T, pole, l1, l2, knee):
    """付け根 S と先 T から、ひじ・ひざの曲がった2本の骨の向きを逆算する"""
    d = T - S; L = np.linalg.norm(d, axis=1, keepdims=True); reach = np.minimum(L, (l1 + l2) * .998); d = d / L; p = unit(pole - d * (pole * d).sum(1, keepdims=True))
    c = np.clip((l1 ** 2 + reach ** 2 - l2 ** 2) / (2 * l1 * reach), -1, 1); u = d * c + p * np.sqrt(1 - c * c); f = unit(S + d * reach - S - u * l1); h = np.cross(d, p) * (-1 if knee else 1)
    M = lambda y: quat(np.stack([h, -y, np.cross(h, -y)], -1)); return M(u), M(f), L[:, 0] / (l1 + l2)


def fist(k):
    """左手の指を柄に巻きつける角度。指の節が柄の表面にそう組み合わせを総当たりで選ぶ"""
    ax = np.array(k.BLADE * [-1, 1, 1]); c0 = np.array(k.GRIP * [-1, 1, 1]); out = {}
    for name, (base, pts, r) in k.LEFT_FINGERS.items():
        thumb = name == 'ThumbR'; first, rest = (np.arange(-60, 61, 6.), np.arange(-50, 51, 10.)) if thumb else (np.arange(0, 91, 6.), np.arange(10, 86, 6.)); A = np.stack(np.meshgrid(first, rest, rest, indexing='ij'), -1).reshape(-1, 3); T = np.radians(np.cumsum(A, 1)); p = np.tile(base, (len(A), 1)); miss = 0; old = np.asarray(base)
        for i, q in enumerate(pts):
            D = k.rot(np.c_[np.sin(T[:, i] / 2)[:, None] * -ax, np.cos(T[:, i] / 2)], np.asarray(q) - old); old = np.asarray(q)
            for f in (.5, 1.): x = p + D * f - c0; e = np.linalg.norm(x - (x @ ax)[:, None] * ax, axis=1) - .0165 - r; miss = miss + np.where(e < 0, 4, 1) * e ** 2 * (0 if i == 0 and f < 1 else 1)
            p = p + D
        b = miss.argmin(); out.update({name + s: np.radians(a) for s, a in zip(('', 'b', 'c'), A[b])}); fist.miss[name] = float(np.sqrt(miss[b] / 5))
    return -ax, out


fist.miss = {}


def build(rig, stance, k):
    """k は rig.py（回転の計算を借りる）。戻り値は {(骨, 種類): (時刻, 値)}"""
    qmul, qinv, rot, euler = k.qmul, k.qinv, k.rot, k.euler; end = SWORD[-1][0] * TEMPO; t = np.linspace(0, end, int(round(end * FPS)) + 1); n = len(t); B0 = rig.bind['Hips'][1][0]
    W0 = rig.world({c: v[1][:1] for c, v in stance.items()}, 1); base = {b: (p[0], qmul(q[0], qinv(B0))) for b, (p, q) in W0.items()}; bind = {b: rig.bind[b][0][0] for b in rig.names}  # 向きは「もとの形からの回転」
    track = lambda rows, s=1., lag=0: blur(curve([r[0] * TEMPO for r in rows], [np.ravel(r[1:]) for r in rows], np.clip(t - lag, 0, end)), s)
    turn = lambda axis, a: np.concatenate([np.sin(np.radians(a) / 2)[:, None] * axis, np.cos(np.radians(a) / 2)[:, None]], 1)
    yaw = lambda a: turn(np.array([0, 1., 0]), a); pitch = lambda a: turn(np.array([1., 0, 0]), a); mix = lambda a, b, w: unit(a + (b * np.where((a * b).sum(1, keepdims=True) < 0, -1, 1) - a) * w)
    ramp = lambda a, b: (lambda x: x ** 3 * (10 - 15 * x + 6 * x * x))(np.clip((t / TEMPO - a) / (b - a), 0, 1))
    near = 1 - ramp(0, .45) + ramp(3.30, 4.05)  # 立ち姿に近い度合い
    # 体
    b = track(BODY, 1.6); b[:, 5] = track(BODY, 1.6, LAG[0])[:, 5]; b[:, 4] = track(BODY, 1.6, LAG[1])[:, 4]; sh = track(SHOULDER, 1.6); G = {}; P = {'Hips': base['Hips'][0] + b[:, :3]}; G['Hips'] = yaw(b[:, 3]); G['Spine'] = qmul(yaw((b[:, 3] + b[:, 4]) / 2), pitch(b[:, 5] / 2)); G['Chest'] = qmul(yaw(b[:, 4]), pitch(b[:, 5])); G['Helmet'] = qmul(yaw(b[:, 4] * .15), pitch(b[:, 5] * .45))
    for c, p in (('Spine', 'Hips'), ('Chest', 'Spine'), ('ClavicleL', 'Chest'), ('ClavicleR', 'Chest'), ('ArmL', 'ClavicleL'), ('ArmR', 'ClavicleR'), ('Helmet', 'Chest'), ('ThighL', 'Hips'), ('ThighR', 'Hips')):
        if c.startswith('Clav'): m = -1 if c[-1] == 'L' else 1; G[c] = qmul(G['Chest'], qmul(yaw(-m * sh[:, 1]), turn(np.array([0, 0, 1.]), m * sh[:, 0])))
        P[c] = P[p] + rot(G[p], bind[c] - bind[p])
    # 刀。胸の位置についていくが、胸のひねりには引きずられない（刃筋を保つ）
    e0 = unit(np.array([0, -1., 0]) - k.BLADE * -k.BLADE[1]); hq = base['HandL'][1]; b0 = rot(hq, k.BLADE); phi0 = np.degrees(np.arctan2(b0[1], b0[2]))
    s = track([(r[0], r[1], phi0 if r[2] is None else r[2], *r[3:]) for r in SWORD], .8); al, ph, ps = np.radians(s[:, :3]).T; F = np.array([0, 0, 1.]); U = np.c_[-np.sin(al), np.cos(al), 0 * al]; c, d = np.cos, lambda x: np.sin(x)[:, None]
    blade = c(ph)[:, None] * F + d(ph) * U; edge = d(ph) * F - c(ph)[:, None] * U; grip0 = basis(k.BLADE[None], e0[None])[0]; Q = quat(basis(blade, edge) @ grip0.T)
    fix = qmul(qinv(Q[0]), hq); fix = fix * np.sign(fix[3]); hand = qmul(Q, mix(np.tile([0, 0, 0, 1.], (n, 1)), np.tile(fix, (n, 1)), near[:, None]))
    hand = steady(hand); hold = P['Chest'] + CENTER + s[:, 3:] * (c(ps)[:, None] * F + d(ps) * U); g0 = base['HandL'][0] + rot(hq, k.GRIP - bind['HandL'])
    hold = hold + near[:, None] * (g0 - hold[0]); wrist = hold - rot(hand, k.GRIP - bind['HandL']); blade = rot(hand, k.BLADE)
    out_ = lambda a: unit(base['Elbow' + a][0] - (base['Arm' + a][0] + base['Hand' + a][0]) / 2); poles = track([(r[0], unit(r[1]) if r[1] else out_('L'), unit(r[2]) if r[2] else out_('R')) for r in ELBOW], 4)
    note = []

    def arm(a, w, pole, q):
        G['Arm' + a], G['Elbow' + a], far = limb(P['Arm' + a], w, pole, .295, .258, False)
        for c in ('Arm' + a, 'Elbow' + a):  # まっすぐに近い腕のねじれを、始めと終わりで立ち姿に合わせる
            d = qmul(qinv(G[c][0]), base[c][1]); g = (2 * np.degrees(np.arctan2(d[1], d[3])) + 180) % 360 - 180; G[c] = qmul(G[c], yaw(g * near))
        q = q if q is not None else qmul(G['Elbow' + a], qmul(qinv(base['Elbow' + a][1]), base['Hand' + a][1])); q = q(G['Elbow' + a]) if callable(q) else q
        rel = steady(qmul(qinv(G['Elbow' + a]), q)); tw = 2 * np.unwrap(np.arctan2(rel[:, 1], rel[:, 3])); tw -= 2 * np.pi * np.round(np.median(tw) / 2 / np.pi); tw = np.degrees(blur(tw[:, None], 2)[:, 0]); G['Elbow' + a] = qmul(G['Elbow' + a], yaw(tw * .65)); G['Hand' + a] = q
        rel = qmul(qinv(G['Elbow' + a]), q); bend = np.degrees(2 * np.arccos(np.clip(np.hypot(rel[:, 3], rel[:, 1]), 0, 1))); note.append(f"{'右' if a == 'L' else '左'}腕 のび{far.max():.2f}@{t[far.argmax()]:.2f} ひねり{tw.min():.0f}〜{tw.max():.0f} 手首{bend.max():.0f}度@{t[bend.argmax()]:.2f}")

    arm('L', wrist, poles[:, :3], hand)
    # 左手。柄のうしろをにぎる
    m = np.array([-1, 1, 1.]); lq = quat(basis(blade, rot(hand, e0)) @ basis((k.BLADE * m)[None], (e0 * m)[None])[0].T); g = track(GRIP, 2); w = np.clip(g[:, :1], 0, 1); lw = hold - blade * HANDS - rot(lq, k.GRIP * m - bind['HandR'])
    free = P['Chest'] + rot(G['Chest'], base['HandR'][0] - base['Chest'][0]) + (w * (1 - w)) * np.array([.10, 0, .30]); free_q = qmul(qinv(base['ElbowR'][1]), base['HandR'][1])
    arm('R', free + (lw - free) * w, poles[:, 3:], lambda f: mix(qmul(f, free_q), lq, w))
    axis, curl = fist(k); fingers = {b: turn(axis, np.degrees(a) * np.clip(g[:, 1], 0, 1)) for b, a in curl.items()}
    # 足
    for a, rows in (('L', RIGHT), ('R', LEFT)):
        f = track(rows, 1.2); foot = base['Boot' + a][0] + np.c_[np.zeros(n), np.maximum(f[:, 1], 0), f[:, 0]]; kn = unit(rot(base['Thigh' + a][1], np.array([0, 0, 1.])))
        G['Thigh' + a], G['Shin' + a], x = limb(P['Thigh' + a], foot, rot(yaw(b[:, 3] * .4), kn), .44, .44, True); G['Boot' + a] = qmul(np.tile(base['Boot' + a][1], (n, 1)), pitch(f[:, 2])); note.append(f"{'右' if a == 'L' else '左'}足 のび{x.max():.2f}@{t[x.argmax()]:.2f}")
    # 手本の数字と比べる
    peak = lambda x: t[30:75][np.abs(np.gradient(x, 1 / FPS))[30:75].argmax()]; print('CHAIN 1本目の速さの山(秒): 腰%.3f 胸%.3f 手%.3f 刀%.3f' % tuple(map(peak, (b[:, 3], b[:, 4], s[:, 2], s[:, 1]))))
    v = lambda x: np.gradient(x, 1 / FPS, axis=0); L = lambda x: np.linalg.norm(x, axis=1); tip = hold + blade * k.BLADE_TIP; vt = v(tip); vt = vt - blade * (vt * blade).sum(1, keepdims=True); cut = L(vt) > 10; off = np.degrees(np.arccos(np.clip((unit(vt) * rot(hand, e0)).sum(1), -1, 1)))[cut & (np.gradient(ph) < 0)]
    print(f"Slash        手 最高{L(v(hold)).max():.1f}m/s  腰 最高{L(v(P['Hips'])).max():.1f}m/s  刀先 最高{L(v(tip)).max():.0f}m/s  刃筋のずれ 平均{off.mean():.0f}度 最大{off.max():.0f}度 | " + ' | '.join(note))
    # 骨ごとの回転に直し、両はしは立ち姿にぴったり合わせる
    out = {('Hips', 'translation'): (t, P['Hips'])}; ease = np.clip(np.minimum(t, end - t) / .2, 0, 1); ease = (ease ** 3 * (10 - 15 * ease + 6 * ease ** 2))[:, None]
    for c in G:
        p = rig.parent[c]; W = qmul(G[c], B0); q = W if p is None else qmul(qinv(qmul(G[p], B0)), W); r0 = stance.get((c, 'rotation'), (0, rig.r[c][None]))[1][0]
        q = steady(q); near0 = np.where((q * r0).sum(1, keepdims=True) < 0, -1, 1); out[c, 'rotation'] = (t, steady(unit(r0 + (q * near0 - r0) * ease)))
    for c, q in fingers.items(): out[c, 'rotation'] = (t, steady(qmul(qmul(qinv(B0), q), B0)))
    return out
