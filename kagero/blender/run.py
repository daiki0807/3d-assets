"""KAGERO の「走る」。深く前に倒れ、刀を右うしろへ流して持ち、大きく蹴って宙に浮く。くり返しの動き。

その場で走る動きなので、進む速さは SPEED（秒速 m）。地面についた足は、この速さでまっすぐ後ろへ動くので、同じ速さで進めれば足がすべらない。
表の「時」は1周（左右1歩ずつ）を 0〜1 とした割合。右足が着く瞬間が 0、左足は半周おくれて同じ動きをする。座標と向きは spin.py と同じ。"""
import numpy as np
from armor_kit import unit
from slash import FPS, blur, curve, quat, basis, limb, steady

NAME, PERIOD, SPEED = 'Run', .60, 6.2
#  時   足首: 前後  高さ | つま先の下がり（度） 左右（体の中心から）
FOOT = [(0, .40, .00, -4, .085), (.08, .102, .00, 2, .085), (.16, -.196, .00, 16, .085), (.235, -.475, .02, 44, .09), (.33, -.655, .30, 84, .10), (.44, -.57, .50, 98, .115), (.56, -.14, .49, 74, .125), (.68, .34, .44, 34, .12), (.80, .585, .34, 4, .11), (.91, .535, .14, -12, .09)]
#  時   左手の位置（胸から見て）: 左 上 前
LEFT_HAND = [(0, .20, .02, .40), (.12, .28, -.10, .30), (.25, .33, -.23, .02), (.42, .33, -.17, -.22), (.52, .33, -.16, -.25), (.64, .33, -.23, -.05), (.80, .26, -.08, .30), (.92, .19, .03, .42)]


def build(rig, stance, k):
    """k は rig.py。戻り値は {(骨, 種類): (時刻, 値)}"""
    qmul, qinv, rot = k.qmul, k.qinv, k.rot; n = int(round(PERIOD * FPS)); u = np.arange(n + 1) / n; B0 = rig.bind['Hips'][1][0]; G, P, note = {}, {}, []
    W0 = rig.world({c: v[1][:1] for c, v in stance.items()}, 1); base = {b: (p[0], qmul(q[0], qinv(B0))) for b, (p, q) in W0.items()}; bind = {b: rig.bind[b][0][0] for b in rig.names}

    def loop(rows, at=0., s=.8):
        """始まりと終わりがなめらかにつながる曲線"""
        R = np.array([(r[0] + c, *r[1:]) for c in (-2, -1, 0, 1, 2) for r in rows]); v = blur(curve(R[:, 0], R[:, 1:], np.arange(-n, 2 * n + 1) / n + at), s)[n:2 * n + 1]; v[-1] = v[0]; return v

    turn = lambda axis, a: np.concatenate([np.sin(np.radians(a) / 2)[:, None] * axis, np.cos(np.radians(a) / 2)[:, None]], 1)
    yaw, pitch, roll = (lambda a, x=np.array(x, float): turn(x, a * np.ones(n + 1)) for x in ((0, 1, 0), (1, 0, 0), (0, 0, 1)))
    wave = lambda at, times=1: np.cos(2 * np.pi * times * (u - at)); v3 = lambda *a: np.stack([x * np.ones(n + 1) for x in a], 1)
    # 体。片足で支える間に沈み、宙にいる間に浮く。腰は出す足の側が前へ、胸は逆へねじれる
    P['Hips'] = base['Hips'][0] * [0, 1, 0] + v3(-.022 * wave(.11), -.135 + .042 * wave(.37, 2), .012 * wave(.25, 2)); hip, chest = 13 * wave(.94), -13 - 15 * wave(.95)
    G['Hips'] = qmul(yaw(hip), qmul(roll(-4 * wave(.11)), pitch(13))); G['Spine'] = qmul(yaw((hip + chest) / 2), qmul(roll(1 * wave(.11)), pitch(23 + 2 * wave(.12, 2)))); G['Chest'] = qmul(yaw(chest), qmul(roll(3 * wave(.11)), pitch(33 + 2.5 * wave(.14, 2))))
    G['Helmet'] = qmul(yaw(chest * .12), pitch(9 + 2 * wave(.18, 2)))
    for c, p in (('Spine', 'Hips'), ('Chest', 'Spine'), ('ClavicleL', 'Chest'), ('ClavicleR', 'Chest'), ('ArmL', 'ClavicleL'), ('ArmR', 'ClavicleR'), ('ThighL', 'Hips'), ('ThighR', 'Hips')):
        if c == 'ClavicleL': G[c] = qmul(G['Chest'], qmul(yaw(-9 + 3 * wave(.95)), roll(3)))
        if c == 'ClavicleR': G[c] = qmul(G['Chest'], qmul(yaw(-9 * wave(.93)), roll(-2)))
        P[c] = P[p] + rot(G[p], bind[c] - bind[p])

    def arm(a, w, pole, q):
        G['Arm' + a], G['Elbow' + a], far = limb(P['Arm' + a], w, rot(yaw(chest), unit(pole)), .295, .258, False); q = q(G['Elbow' + a]) if callable(q) else q
        rel = steady(qmul(qinv(G['Elbow' + a]), q)); tw = 2 * np.unwrap(np.arctan2(rel[:, 1], rel[:, 3])); tw -= 2 * np.pi * np.round(np.median(tw) / 2 / np.pi); G['Elbow' + a] = qmul(G['Elbow' + a], yaw(np.degrees(tw) * .65)); G['Hand' + a] = q
        rel = qmul(qinv(G['Elbow' + a]), q); bend = np.degrees(2 * np.arccos(np.clip(np.hypot(rel[:, 3], rel[:, 1]), 0, 1))); return f"{'右' if a == 'L' else '左'}腕 のび{far.max():.2f} ひねり{np.degrees(tw).min():.0f}〜{np.degrees(tw).max():.0f} 手首{bend.max():.0f}度", bend.max()

    # 刀。腕をうしろへのばし、刀身がその先へ続く。刃の向きは、手首がいちばん楽な向きを探す
    az, el = np.radians(-163 + 4 * wave(.95)), np.radians(-3 + 3 * wave(.30, 2)); blade = v3(np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)); up = v3(-np.sin(el) * np.sin(az), np.cos(el), -np.sin(el) * np.cos(az)); side = np.cross(blade, up)
    e0 = unit(np.array([0, -1., 0]) - k.BLADE * -k.BLADE[1]); grip0 = basis(k.BLADE[None], e0[None])[0]; hold = P['Chest'] + rot(yaw(chest * .5), v3(-.39, -.315 + .018 * wave(.30, 2), -.235 - .05 * wave(.95))); best = None
    for r in range(0, 360, 15):
        edge = np.cos(np.radians(r)) * side + np.sin(np.radians(r)) * up; hand = steady(quat(basis(blade, edge) @ grip0.T)); text, bend = arm('L', hold - rot(hand, k.GRIP - bind['HandL']), np.array([-.55, .30, -.60]), hand)
        if best is None or bend < best[0]: best = bend, text, G['ArmL'], G['ElbowL'], hand, r
    _, text, G['ArmL'], G['ElbowL'], G['HandL'], r = best; note.append(text + f' 刃の向き{r}'); free = qmul(qinv(base['ElbowR'][1]), base['HandR'][1])
    note.append(arm('R', P['Chest'] + rot(yaw(chest * .4), loop(LEFT_HAND)), np.array([.34, -.45, -.82]), lambda f: qmul(f, free))[0])
    # 足
    for a, at, m in (('L', 0., -1), ('R', .5, 1)):
        f = loop(FOOT, at, .5); foot = v3(m * f[:, 3] + P['Hips'][:, 0] * .3, base['Boot' + a][0][1] + np.maximum(f[:, 1], 0) + .10 * np.sin(np.radians(np.clip(f[:, 2], 0, 90))) * np.clip(1 - f[:, 1] / .3, 0, 1), f[:, 0])
        G['Thigh' + a], G['Shin' + a], x = limb(P['Thigh' + a], foot, np.tile(unit(np.array([m * .10, .25, 1.])), (n + 1, 1)), .44, .44, True); G['Boot' + a] = qmul(yaw(m * 5), qmul(pitch(f[:, 2]), qmul(base['Boot' + a][1] * 0 + unit(base['Boot' + a][1] * [1, .35, 1, 1]), [0, 0, 0, 1.]))); note.append(f"{'右' if a == 'L' else '左'}足 のび{x.max():.2f}")
    on = (u > .03) & (u < .20); f = loop(FOOT, 0, .5); print(f"{NAME}    接地中の足の速さ {-np.gradient(f[:, 0], 1 / FPS)[on].mean():.2f}m/s（進む速さ {SPEED}） | " + ' | '.join(note))
    t = u * PERIOD; out = {('Hips', 'translation'): (t, P['Hips'])}
    for c in G: p = rig.parent[c]; W = qmul(G[c], B0); q = steady(W if p is None else qmul(qinv(qmul(G[p], B0)), W)); q[-1] = q[0] * np.sign(q[0] @ q[-1]); out[c, 'rotation'] = (t, q)
    curl = qmul(qmul(qinv(B0), turn(-np.array(k.BLADE * [-1, 1, 1]), np.full(n + 1, 48.))), B0)
    for c in k.LEFT_FINGERS:
        for s in ('', 'b', 'c') if c != 'ThumbR' else (): out[c + s, 'rotation'] = (t, curl)  # 左手は軽くにぎる
    return out
