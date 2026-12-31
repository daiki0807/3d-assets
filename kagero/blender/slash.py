"""KAGERO の「斬る」動き。右上から斬り下ろし、返す刀で斬り上げて、立ち姿に戻る。

刀と体の通り道だけを下の表で決め、腕と足の曲がりは逆算する。表の点のあいだは、なめらかな曲線でつなぐ。
座標は 1 = 1m、+Z が正面、-X が本人の右。手とひじは胸といっしょに動く座標、腰と足は床の座標。"""
import numpy as np
from armor_kit import unit

FPS = 60
TEMPO = 1.2  # 大きいほど、ゆっくり
#  秒     手首の位置             刀先の向き            刃の向き            ひじの張る向き
SWORD = [
    (.00, None,                 None,                None,               None),                 # 立ち姿
    (.24, (-.46, 1.18, .24),    (-.45, .40, .80),    (-.10, -.90, .40),  (-.60, -.70, -.40)),
    (.50, (-.40, 1.70, .06),    (-.12, .72, -.68),   (.10, .68, .72),    (-.85, -.30, .30)),    # 振りかぶり
    (.60, (-.38, 1.72, .12),    (-.10, .85, -.50),   (.15, .50, .85),    (-.85, -.35, .25)),
    (.72, (-.12, 1.46, .47),    (.12, .42, .90),     (.42, -.85, .35),   (-.70, -.70, 0)),      # 斬り下ろし
    (.81, (.02, 1.21, .35),     (.60, -.25, .76),    (.45, -.80, -.45),  (-.55, -.80, .20)),
    (.96, (.05, 1.17, .27),     (.80, -.45, .42),    (.25, -.70, -.62),  (-.50, -.80, .30)),    # 振りぬき
    (1.08, (.05, 1.19, .28),    (.82, -.42, .42),    (-.50, -.78, .20),  (-.48, -.80, .35)),    # 刃を返す
    (1.20, (.05, 1.21, .30),    (.82, -.35, .45),    (-.35, .45, .85),   (-.45, -.80, .40)),
    (1.30, (.02, 1.24, .34),    (.74, -.18, .62),    (-.50, .55, .65),   (-.50, -.80, .30)),
    (1.42, (-.16, 1.36, .49),   (.05, .15, .98),     (-.85, .52, -.05),  (-.60, -.80, 0)),      # 斬り上げ
    (1.51, (-.48, 1.50, .33),   (-.68, .50, .56),    (-.62, .05, -.55),  (-.50, -.80, -.20)),
    (1.68, (-.56, 1.50, .20),   (-.80, .52, .32),    (-.45, -.82, .15),  (-.55, -.80, -.25)),   # 残心
    (2.02, (-.52, 1.30, .24),   (-.62, .30, .72),    (-.45, -.80, -.10), (-.50, -.75, -.40)),
    (2.60, None,                None,                None,               None),
]
#  秒    左手首の位置           ひじの張る向き
OFF = [(.00, None, None), (.50, (.30, 1.30, .38), (.75, -.65, 0)), (.76, (.47, 1.14, .02), (.60, -.30, -.75)), (.96, (.50, 1.12, -.08), (.55, -.30, -.80)), (1.24, (.40, 1.16, .20), (.70, -.55, -.45)),
       (1.50, (.46, 1.10, .10), (.65, -.40, -.65)), (1.72, (.48, 1.10, .04), (.60, -.40, -.70)), (2.60, None, None)]
#  秒    腰: 左右  上下   前後   ひねり | 胸: ひねり  前かがみ | 顔のひねり
BODY = [(.00, 0, 0, 0, 0, 0, 0, 0), (.50, -.03, -.05, -.07, -16, -40, -5, -6), (.60, -.03, -.06, -.04, -13, -36, -3, -4), (.72, 0, -.10, .10, 1, 5, 8, 1), (.81, .01, -.13, .15, 9, 32, 14, 4), (.96, .02, -.14, .17, 13, 42, 16, 5),
        (1.20, .02, -.13, .17, 11, 38, 13, 5), (1.30, .01, -.13, .18, 8, 28, 11, 3), (1.42, -.01, -.12, .20, -1, -4, 7, 0), (1.51, -.02, -.10, .20, -8, -30, 3, -3), (1.68, -.02, -.09, .19, -12, -40, 0, -5), (2.02, -.01, -.05, .12, -7, -22, 1, -2), (2.60, 0, 0, 0, 0, 0, 0, 0)]
#  秒    右足: 前後  高さ
STEP = [(.00, 0, 0), (.44, 0, 0), (.58, .22, .07), (.72, .40, 0), (1.86, .40, 0), (2.08, .20, .05), (2.30, 0, 0), (2.60, 0, 0)]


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


def build(rig, stance, k):
    """k は rig.py（回転の計算を借りる）。戻り値は {(骨, 種類): (時刻, 値)}"""
    qmul, qinv, rot, euler = k.qmul, k.qinv, k.rot, k.euler; end = SWORD[-1][0] * TEMPO; t = np.linspace(0, end, int(round(end * FPS)) + 1); n = len(t); B0 = rig.bind['Hips'][1][0]
    W0 = rig.world({c: v[1][:1] for c, v in stance.items()}, 1); base = {b: (p[0], qmul(q[0], qinv(B0))) for b, (p, q) in W0.items()}; bind = {b: rig.bind[b][0][0] for b in rig.names}  # 向きは「もとの形からの回転」
    track = lambda rows, s=2.2: blur(curve([r[0] * TEMPO for r in rows], [r[1] for r in rows], t), s)
    yaw = lambda a: np.c_[np.zeros((n, 1)), np.sin(np.radians(a) / 2)[:, None], np.zeros((n, 1)), np.cos(np.radians(a) / 2)[:, None]]
    pitch = lambda a: np.c_[np.sin(np.radians(a) / 2)[:, None], np.zeros((n, 2)), np.cos(np.radians(a) / 2)[:, None]]
    # 体
    b = track([(r[0], r[1:]) for r in BODY], 3); G = {}; P = {}; P['Hips'] = base['Hips'][0] + b[:, :3]; G['Hips'] = yaw(b[:, 3]); G['Spine'] = qmul(yaw((b[:, 3] + b[:, 4]) / 2), pitch(b[:, 5] / 2)); G['Chest'] = qmul(yaw(b[:, 4]), pitch(b[:, 5])); G['Helmet'] = qmul(yaw(b[:, 6]), pitch(b[:, 5] * .35))
    for c, p in (('Spine', 'Hips'), ('Chest', 'Spine'), ('ClavicleL', 'Chest'), ('ClavicleR', 'Chest'), ('ArmL', 'ClavicleL'), ('ArmR', 'ClavicleR'), ('Helmet', 'Chest'), ('ThighL', 'Hips'), ('ThighR', 'Hips')):
        if c.startswith('Clav'): G[c] = G['Chest']
        P[c] = P[p] + rot(G[p], bind[c] - bind[p])
    down = P['Chest'][0] - bind['Chest']; body = lambda v: P['Chest'] + rot(G['Chest'], v - bind['Chest'])  # 胸といっしょに動く座標 → 床の座標
    def settle(a, near):
        """まっすぐに近い腕は、曲がる向きが決まらない。始めと終わりのねじれを立ち姿に合わせ、ゆっくりほどく"""
        for c in ('Arm' + a, 'Elbow' + a):
            d = qmul(qinv(G[c][0]), base[c][1]); g = 2 * np.degrees(np.arctan2(d[1], d[3])); g = (g + 180) % 360 - 180; G[c] = qmul(G[c], yaw(g * near))
    x = np.clip(np.minimum(t / (.55 * TEMPO), (end - t) / (.75 * TEMPO)), 0, 1); near = 1 - x ** 3 * (10 - 15 * x + 6 * x * x)
    # 右腕と刀
    e0 = unit(np.array([0, -1., 0]) - k.BLADE * -k.BLADE[1]); hq = base['HandL'][1]; elbow = lambda s: unit(base['Elbow' + s][0] - (base['Arm' + s][0] + base['Hand' + s][0]) / 2)
    first = (base['HandL'][0] - down, rot(hq, k.BLADE), rot(hq, e0), elbow('L')); rows = [(r[0], *(first if r[1] is None else r[1:])) for r in SWORD]
    grip0 = basis(k.BLADE[None], e0[None])[0]; Q = quat([basis(np.array(r[2], float)[None], np.array(r[3], float)[None])[0] @ grip0.T for r in rows])
    wrist = body(track([(r[0], r[1]) for r in rows])); hand = qmul(G['Chest'], unit(track([(r[0], q) for r, q in zip(rows, Q)]))); pole = rot(G['Chest'], track([(r[0], unit(r[4])) for r in rows], 4))
    G['ArmL'], G['ElbowL'], far = limb(P['ArmL'], wrist, pole, .295, .258, False); settle('L', near); G['HandL'] = hand
    # 手首のひねりの一部を、前腕に受けもたせる
    rel = steady(qmul(qinv(G['ElbowL']), hand)); tw = 2 * np.unwrap(np.arctan2(rel[:, 1], rel[:, 3])); tw = blur(tw[:, None], 3)[:, 0]; tw -= 2 * np.pi * np.round(np.median(tw) / 2 / np.pi); G['ElbowL'] = qmul(G['ElbowL'], yaw(np.degrees(tw) * .62))
    rel = qmul(qinv(G['ElbowL']), hand); bend = np.degrees(2 * np.arccos(np.clip(np.abs(rel[:, 3]), 0, 1)))
    # 左腕
    first = (base['HandR'][0] - down, elbow('R')); rows = [(r[0], *(first if r[1] is None else r[1:])) for r in OFF]
    G['ArmR'], G['ElbowR'], far2 = limb(P['ArmR'], body(track([(r[0], r[1]) for r in rows], 4)), rot(G['Chest'], track([(r[0], unit(r[2])) for r in rows], 4)), .295, .258, False); settle('R', near); G['HandR'] = qmul(G['ElbowR'], qmul(qinv(base['ElbowR'][1]), base['HandR'][1]))
    # 足
    s = track([(r[0], r[1:]) for r in STEP], 1.5); s[:, 1] = np.maximum(s[:, 1], 0); legs = []
    for a in 'LR':
        foot = np.repeat(base['Boot' + a][0][None], n, 0); foot = foot + (np.c_[np.zeros(n), s[:, 1], s[:, 0]] if a == 'L' else 0); kn = unit(rot(base['Thigh' + a][1], np.array([0, 0, 1.])))
        G['Thigh' + a], G['Shin' + a], x = limb(P['Thigh' + a], foot, rot(yaw(b[:, 3] * .5), kn), .44, .44, True); G['Boot' + a] = qmul(np.repeat(base['Boot' + a][1][None], n, 0), pitch(s[:, 1] * 220 if a == 'L' else 0 * t)); legs.append(x.max())
    # 骨ごとの回転に直し、両はしは立ち姿にぴったり合わせる
    out = {('Hips', 'translation'): (t, P['Hips'])}; ease = np.clip(np.minimum(t, end - t) / .2, 0, 1); ease = (ease ** 3 * (10 - 15 * ease + 6 * ease ** 2))[:, None]
    for c in G:
        p = rig.parent[c]; W = qmul(G[c], B0); q = W if p is None else qmul(qinv(qmul(G[p], B0)), W); r0 = stance.get((c, 'rotation'), (0, rig.r[c][None]))[1][0]
        q = q * np.where((q * r0).sum(1, keepdims=True) < 0, -1, 1) if np.abs((steady(q) @ r0)).min() > .02 else steady(q) * np.sign(steady(q)[0] @ r0); out[c, 'rotation'] = (t, steady(unit(r0 + (q - r0) * ease)))
    print(f'Slash        腕ののび {far.max():.2f}  左腕 {far2.max():.2f}  足 {legs[0]:.2f}/{legs[1]:.2f}（1以下なら届く）  手首の角度 最大{bend.max():.0f}度 @{t[bend.argmax()]:.2f}秒  前腕のひねり {np.degrees(tw.min()) * .62:.0f}〜{np.degrees(tw.max()) * .62:.0f}度')
    return out
