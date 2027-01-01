"""HAYATE の「弓を射る」動き。つがえる → 引きしぼる → 放つ → 残心 → 立ち姿。

体を横に向けて左手で弓を押し出し、右手の指で光の弦を右のほおまで引く。弓と弦の位置だけを下の表で決め、腕と足の曲がりは逆算する。
座標は 1 = 1m、+Z が正面（矢の飛ぶ向き）、+X が本人の左。秒数や速さは見ばえで決めた値で、計測値ではない。"""
import sys
import numpy as np
from armor_kit import unit
from slash import blur, steady, curve, quat, basis, limb

NAME, END, FPS = 'Shoot', 2.70, 60
NOCKED, FULL, RELEASE = .52, 1.12, 1.45  # 弦に指がかかる、引ききる、放つ
ARROW_SPEED = 42.  # m/s
#  秒   腰: 左右  上下  前後 | 向き: 腰  胸  頭 | 前かがみ
BODY = [(.00, 0, 0, 0, 0, 0, 0, 0), (.28, -.01, -.03, .01, -22, -18, -6, 3), (.52, -.01, -.055, .01, -40, -36, -8, 3), (.80, -.005, -.065, .0, -50, -60, -10, 1), (1.12, 0, -.07, -.01, -54, -74, -12, -1), (1.45, 0, -.07, -.01, -54, -75, -12, -1), (1.53, 0, -.065, .0, -54, -79, -12, -2), (1.95, 0, -.065, .0, -53, -76, -12, -1), (2.35, 0, -.03, .0, -20, -24, -6, 1), (2.70, 0, 0, 0, 0, 0, 0, 0)]
#  秒   弓を持つ手の位置: 左右  高さ  前後 | 弓のかたむき（度）  上下の向き（度）
BOW = [(.00, .0, 1.20, .44, -16, -24), (.30, .0, 1.34, .46, -14, -12), (.52, -.030, 1.45, .555, -10, -3), (.82, -.048, 1.55, .67, -8, 0), (1.12, -.052, 1.568, .775, -7, 0), (1.45, -.052, 1.568, .78, -7, 0), (1.51, -.046, 1.560, .80, -9, 4), (1.95, -.046, 1.555, .79, -9, 2), (2.35, .10, 1.30, .50, -16, -24), (2.70, .10, 1.20, .44, -16, -24)]
#  秒   引いた長さ
DRAW = [(.00, 0), (.52, 0), (.62, .02), (.84, .27), (1.00, .46), (1.12, .525), (1.45, .535)]
#  秒   左右  前後  高さ | 足の向き  かかとの上がり
RIGHT = [(.00, 0, 0, 0, 0, 0), (.08, 0, 0, 0, 0, 6), (.24, -.02, -.16, .06, -34, 18), (.42, -.02, -.30, 0, -62, 0), (1.95, -.02, -.30, 0, -62, 0), (2.03, -.02, -.28, .015, -56, 12), (2.20, -.01, -.14, .06, -26, 14), (2.38, 0, 0, 0, 0, 0), (2.70, 0, 0, 0, 0, 0)]
LEFT = [(.00, 0, 0, 0, 0, 0), (.36, 0, 0, 0, 0, 0), (.46, 0, .05, .04, -10, -6), (.60, 0, .12, 0, -22, 0), (2.12, 0, .12, 0, -22, 0), (2.24, 0, .05, .04, -10, 6), (2.38, 0, 0, 0, 0, 0), (2.70, 0, 0, 0, 0, 0)]
#  秒   弦にかけた指の曲げ（付け根、中、先）
CURL = [(.00, 0, 0, 0), (.34, -4, -10, -20), (.52, 22, 42, 18), (1.445, 24, 46, 20), (1.49, 2, 4, -4), (1.95, 4, 2, 0), (2.50, 0, 0, 0)]
#  秒   ひじの張る向き: 右腕、左腕
ELBOW = [(.00, None, None), (.30, (-.75, -.55, -.25), (.75, -.60, -.10)), (.52, (-.85, -.10, -.15), (.70, -.70, .0)), (.85, (-.75, .08, -.62), (.65, -.75, .0)), (1.12, (-.60, .06, -.80), (.60, -.80, .0)), (1.60, (-.55, .04, -.82), (.60, -.80, .0)), (1.95, (-.60, .05, -.75), (.60, -.80, .0)), (2.35, (-.75, -.55, -.30), (.75, -.60, -.10)), (2.70, None, None)]

NEAR = (0, .42, 2.05, END)  # 腕の曲がりを立ち姿から離しはじめる・離しきる、もどしはじめる・もどしきる時刻
TAKE = (.06, NOCKED - .02, 1.90, 2.62)  # 右手を弦へ運ぶ・とどく、もどす・もどしきる時刻
EASE = (.2, .2)  # 始めと終わりを立ち姿へなじませる秒数。0 なら、なじませない
TILT = [(.00, 0), (END, 0)]  # 秒  上体を的の側へたおす角度（マイナスは、のけぞる）
JUMP = [(.00, 0), (END, 0)]  # 秒  体ごと浮く高さ
ARROW = True  # 矢を見せる


def build(rig, stance, k, m=None):
    """k は hayate_rig.py、m は表を持つもの（書かなければ「弓を射る」）。戻り値は {(骨, 種類): (時刻, 値)}"""
    m = m or sys.modules[__name__]; NAME, END, NOCKED, RELEASE, BODY, BOW, DRAW, RIGHT, LEFT, CURL, ELBOW, NEAR, TAKE, EASE = (getattr(m, x) for x in 'NAME END NOCKED RELEASE BODY BOW DRAW RIGHT LEFT CURL ELBOW NEAR TAKE EASE'.split())
    qmul, qinv, rot = k.qmul, k.qinv, k.rot; B0 = rig.B0; t = np.linspace(0, END, int(round(END * FPS)) + 1); n = len(t); one = np.array([0, 0, 0, 1.])
    W0 = rig.world({c: v[1][:1] for c, v in stance.items()}, 1); base = {b: (p[0], qmul(q[0], qinv(B0))) for b, (p, q) in W0.items()}; bind = {b: rig.bind[b][0][0] for b in rig.names}
    track = lambda rows, s=1.: blur(curve([r[0] for r in rows], [np.ravel(r[1:]) for r in rows], t), s)
    turn = lambda ax, a: np.concatenate([np.sin(np.radians(a) / 2)[:, None] * ax, np.cos(np.radians(a) / 2)[:, None]], 1)
    yaw = lambda a: turn(np.array([0, 1., 0]), a); pitch = lambda a: turn(np.array([1., 0, 0]), a)
    mix = lambda a, b, w: unit(a + (b * np.where((a * b).sum(1, keepdims=True) < 0, -1, 1) - a) * w)
    ramp = lambda a, b: (lambda x: x ** 3 * (10 - 15 * x + 6 * x * x))(np.clip((t - a) / (b - a), 0, 1))[:, None]
    # 体
    b = track(BODY, 2); G = {'Hips': yaw(b[:, 3])}; P = {'Hips': base['Hips'][0] + b[:, :3]}
    G['Spine'] = qmul(yaw((b[:, 3] + b[:, 4]) / 2), pitch(b[:, 6] / 2)); G['Chest'] = qmul(yaw(b[:, 4]), pitch(b[:, 6])); G['Helmet'] = qmul(yaw(b[:, 5]), pitch(b[:, 6] * .3)); lean = track(m.TILT, 2)[:, 0]
    for c, s in (('Spine', .5), ('Chest', 1), ('Helmet', np.where(lean < 0, 1.8, 1.25))): G[c] = qmul(pitch(lean * s), G[c])  # のけぞるときは、顔をより上へ向ける
    for c, p in (('Spine', 'Hips'), ('Chest', 'Spine'), ('ClavicleL', 'Chest'), ('ClavicleR', 'Chest'), ('ArmL', 'ClavicleL'), ('ArmR', 'ClavicleR'), ('Helmet', 'Chest'), ('ThighL', 'Hips'), ('ThighR', 'Hips')):
        if c.startswith('Clav'): G[c] = G['Chest']
        P[c] = P[p] + rot(G[p], bind[c] - bind[p])
    out_ = lambda a: unit(base['Elbow' + a][0] - (base['Arm' + a][0] + base['Hand' + a][0]) / 2)
    poles = track([(r[0], unit(np.array(r[1])) if r[1] else out_('L'), unit(np.array(r[2])) if r[2] else out_('R')) for r in ELBOW], 3); note = []

    def arm(a, w, pole, q, near):  # q: 手の向き（前腕の向きから決めるときは関数）
        G['Arm' + a], G['Elbow' + a], far = limb(P['Arm' + a], w, pole, .295, .258, False)
        for c in ('Arm' + a, 'Elbow' + a): d = qmul(qinv(G[c][0]), base[c][1]); g = (2 * np.degrees(np.arctan2(d[1], d[3])) + 180) % 360 - 180; G[c] = qmul(G[c], yaw(g * near[:, 0]))  # 始めと終わりのねじれを立ち姿に合わせる
        q = q(G['Elbow' + a]) if callable(q) else q; rel = steady(qmul(qinv(G['Elbow' + a]), q)); tw = 2 * np.unwrap(np.arctan2(rel[:, 1], rel[:, 3])); tw -= 2 * np.pi * np.round(np.median(tw) / 2 / np.pi); tw = np.degrees(blur(tw[:, None], 2)[:, 0])
        G['Elbow' + a] = qmul(G['Elbow' + a], yaw(tw * .65)); G['Hand' + a] = q; rel = qmul(qinv(G['Elbow' + a]), q); bend = np.degrees(2 * np.arccos(np.clip(np.hypot(rel[:, 3], rel[:, 1]), 0, 1)))
        note.append(f"{'右' if a == 'L' else '左'}腕 のび{far.max():.2f}@{t[far.argmax()]:.2f} ひねり{tw.min():.0f}〜{tw.max():.0f} 手首{bend.max():.0f}度@{t[bend.argmax()]:.2f}")

    near = 1 - ramp(*NEAR[:2]) + ramp(*NEAR[2:])
    # 弓を持つ左手
    w = track(BOW, 2); ca, pi = np.radians(w[:, 3]), np.radians(w[:, 4]); S = np.c_[0 * pi, np.sin(pi), np.cos(pi)]; up = np.c_[-np.sin(ca), np.cos(ca), 0 * ca]; up = unit(up - S * (up * S).sum(1, keepdims=True))
    bq = steady(quat(basis(S, up) @ basis(k.BOW_S[None], k.BOW_A[None])[0].T)); hq = steady(mix(bq, np.tile(base['HandR'][1], (n, 1)), near)); S, up = rot(hq, k.BOW_S), rot(hq, k.BOW_A); side = rot(hq, k.BOW_W)
    wrist = w[:, :3] - rot(hq, k.GRIP - bind['HandR']); wrist = wrist + (base['HandR'][0] - wrist) * near; grip = wrist + rot(hq, k.GRIP - bind['HandR']); arm('R', wrist, poles[:, 3:], hq, near)
    # 弦と矢。放したあと、弦は小さくふるえて止まる
    d = curve([r[0] for r in DRAW], [[r[1]] for r in DRAW], np.minimum(t, RELEASE))[:, 0]; x = np.maximum(t - RELEASE, 0); d = np.where(t > RELEASE + 1e-6, np.where(x < .034, d[-1] * 0, .030 * np.exp(-x * 14) * np.cos(x * 75)), d)
    at = lambda s: grip + up * k.NOCK + S * s[:, None]; nock = at(k.STRING - d)
    # 弦を引く右手
    hold = np.clip(t, 0, RELEASE); dh = curve([r[0] for r in DRAW], [[r[1]] for r in DRAW], hold)[:, 0]; i = int(round(RELEASE * FPS)); hook = at(k.STRING - dh); hook[i:] = hook[i]; go = np.clip((t - RELEASE) / .14, 0, 1); hook += (1 - (1 - go) ** 3)[:, None] * np.array([-.050, -.020, -.085])
    lq = steady(quat(basis(S, up) @ basis(np.array([[.10, -1., 0]]), np.array([[0, 0, 1.]]))[0].T)); lq[i:] = lq[i]; lw = hook - rot(lq, k.HOOK - bind['HandL'])
    take = ramp(*TAKE[:2]) * (1 - ramp(*TAKE[2:])); free = P['Chest'] + rot(G['Chest'], base['HandL'][0] - base['Chest'][0]); arc = (take * (1 - take)) * np.array([-.12, .10, .24]); arc[t > RELEASE + .05] *= [1.4, 0, -.2]
    arm('L', free + (lw - free) * take + arc, poles[:, :3], lambda f: steady(mix(qmul(f, qmul(qinv(base['ElbowL'][1]), base['HandL'][1])), lq, take)), near)
    # 足
    for a, rows in (('L', RIGHT), ('R', LEFT)):
        f = track(rows, 1.2); foot = base['Boot' + a][0] + np.c_[f[:, 0], np.maximum(f[:, 2], 0), f[:, 1]]; kn = rot(qmul(yaw(f[:, 3] * .8 + b[:, 3] * .1), np.tile(base['Thigh' + a][1], (n, 1))), np.array([0, 0, 1.]))
        G['Thigh' + a], G['Shin' + a], x_ = limb(P['Thigh' + a], foot, unit(kn), .44, .44, True); G['Boot' + a] = qmul(yaw(f[:, 3]), qmul(np.tile(base['Boot' + a][1], (n, 1)), pitch(f[:, 4]))); note.append(f"{'右' if a == 'L' else '左'}足 のび{x_.max():.2f}@{t[x_.argmax()]:.2f}")
    print(f'{NAME:12} 引いた長さ{d.max():.2f}m  ' + ' | '.join(note)); i1 = max(int(round(RELEASE * FPS)) - 2, 0); print('             引ききり: 弦', nock[i1].round(3), '頭', P['Helmet'][i1].round(3), '弓', grip[i1].round(3))
    # 骨ごとの回転に直し、両はしは立ち姿にぴったり合わせる
    jump = track(m.JUMP, 1.5); out = {('Hips', 'translation'): (t, P['Hips'] + jump * [0, 1, 0])}; ease = np.clip(np.minimum(t / max(EASE[0], 1e-9) + (EASE[0] == 0), (END - t) / max(EASE[1], 1e-9) + (EASE[1] == 0)), 0, 1); ease = (ease ** 3 * (10 - 15 * ease + 6 * ease ** 2))[:, None]
    for c in G:
        p = rig.parent[c]; W = qmul(G[c], B0); q = W if p is None else qmul(qinv(qmul(G[p], B0)), W); r0 = stance.get((c, 'rotation'), (0, rig.r[c][None]))[1][0]
        q = steady(q); s = np.where((q * r0).sum(1, keepdims=True) < 0, -1, 1); out[c, 'rotation'] = (t, steady(unit(r0 + (q * s - r0) * ease)))
    loc = lambda v: rot(qinv(B0), v); spin = lambda ax, a: steady(qmul(qmul(qinv(B0), turn(ax, a)), B0))
    curl = track(CURL, 1.)
    for j in range(3):
        for l, s in enumerate(('', 'b', 'c')): out[f'FingerL{j}{s}', 'rotation'] = (t, spin(np.array([0, 0, 1.]), curl[:, l]))
    for l, s in enumerate(('', 'b', 'c')): out[f'FingerL3{s}', 'rotation'] = (t, spin(np.array([0, 0, 1.]), curl[:, l] * (1.5, 1.1, 1.3)[l]))  # 小指は弦にかけず、深めにたたむ
    bend = k.DRAW_BEND * d / .535; out['BowU', 'rotation'] = (t, spin(k.BOW_W, -bend)); out['BowD', 'rotation'] = (t, spin(k.BOW_W, bend))
    shift = k.BOW_S * -d[:, None]; out['BowString', 'translation'] = (t, rig.t['BowString'] + loc(shift))
    # 矢。つがえると現れ、放つと飛んで消える（矢は放した瞬間の弓の向きへまっすぐ飛ぶ）
    T = np.unique(np.r_[t, RELEASE + 1e-3]); T = T[T <= END]; fly = np.maximum(T - RELEASE, 0) * ARROW_SPEED; near_ = np.array([np.interp(T, t, nock[:, j]) for j in range(3)]).T; near_[T > RELEASE] = nock[i] + S[i] * (fly[T > RELEASE])[:, None]
    Hp = np.array([np.interp(T, t, wrist[:, j]) for j in range(3)]).T; Hq = unit(np.array([np.interp(T, t, hq[:, j]) for j in range(4)]).T); rest = grip + up * k.NOCK + side * k.REST_W; aim = unit(rest - nock); aim[i + 1:] = aim[i]; aim = unit(np.array([np.interp(T, t, aim[:, j]) for j in range(3)]).T)
    Aq = qmul(qinv(qmul(Hq, B0)), qmul(k.align(rot(Hq, k.BOW_S), aim), qmul(Hq, B0)))
    size = np.where(T < RELEASE, np.clip((T - NOCKED + .02) / .16, 0, 1), np.where(T < RELEASE + .36, 1, 0)); size = np.maximum(size * size * (3 - 2 * size) * m.ARROW, .001)
    out['Arrow', 'translation'] = (T, rot(qinv(qmul(Hq, B0)), near_ - Hp)); out['Arrow', 'rotation'] = (T, steady(Aq)); out['Arrow', 'scale'] = (T, np.repeat(size[:, None], 3, 1))
    return out
