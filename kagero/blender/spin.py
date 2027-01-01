"""KAGERO の「回転斬り」。脇構え（刀を右腰のうしろに隠す構え）で沈み、ふみこみながら左へ1回転して、まわりをなぎ払う。

  足   … 左足を軸に回りこみ、右足を前へ着いたら軸を移して、左足を前へ回す。軸足は地面をすべらせない
  刀   … 手が先に動き、刀は遅れて走って最後に追いこす。低い位置から胸の高さへ、少しのぼりながら回る
  顔   … できるだけ前を見て、体より遅れて一気に振り向く
`斬る` の2太刀目が終わった姿勢から始まる（続けて出す技なので）。表の角度は度、向きは上から見て左回りが +。座標は slash.py と同じ。"""
import sys
import numpy as np
from armor_kit import unit
from slash import FPS, HANDS, blur, curve, quat, basis, limb, fist, steady

NAME, END = 'SpinSlash', 1.30
#  秒   体の回転
TURN = [(.00, 0), (.17, -8), (.235, 22), (.37, 178), (.47, 290), (.56, 358), (.63, 371), (.74, 366), (1.30, 362)]
#  秒   腰: 左右 上下 前後 | 回転からのひねり: 腰 胸 | 前かがみ 左へのかたむき
BODY = [(.00, -.01, -.185, 0, -36, -44, 11, 0), (.10, -.03, -.215, -.02, -40, -56, 12, 0), (.18, -.03, -.250, .00, -40, -62, 14, 0), (.25, .03, -.235, .12, -18, -40, 10, 2),
        (.37, .05, -.170, .46, 2, -4, 4, 6), (.47, .02, -.190, .74, 10, 16, 5, 6), (.56, .05, -.29, .93, 16, 38, 13, 2), (.65, .06, -.365, .985, 18, 50, 18, 0), (.76, .05, -.335, .97, 16, 46, 15, 0), (1.02, .05, -.33, .97, 16, 45, 14, 0), (1.30, .03, -.20, .95, 4, 10, 6, 0)]
#  秒   顔の向き（回転もふくむ）
HEAD = [(.00, -8), (.18, -12), (.27, 8), (.34, 90), (.42, 300), (.50, 358), (.60, 364), (1.30, 360)]
#  秒   体の回転から見た、手の向き  刀の向き | 刀の上下の角度 | 手の遠さ  手の高さ（胸の中心から） | 刃の向き（0 = 回る向き、90 = 下）
SWORD = [(.00, -39, -26, -33, .35, -.30, 132), (.10, -66, -84, -30, .36, -.28, 112), (.18, -80, -126, -24, .38, -.27, 84), (.235, -70, -124, -18, .41, -.25, 40), (.30, -44, -90, -11, .47, -.21, 6),
         (.37, -14, -38, -6, .53, -.17, 0), (.47, 8, 8, 0, .55, -.11, 0), (.56, 30, 56, 6, .55, -.05, 0), (.63, 44, 88, 10, .52, -.01, 0), (.74, 41, 80, 7, .52, -.04, 0), (1.02, 41, 78, 5, .51, -.06, 4), (1.30, 24, 44, 20, .40, -.12, 20)]
#  秒   左手が柄をにぎっている度合い | はなした左手の位置（胸から見て）: 左 上 前
GRIP = [(.00, 1, .30, -.20, .25), (.45, 1, .38, -.18, .22), (.57, 0, .50, -.12, -.02), (.66, 0, .46, -.16, -.22), (1.02, 0, .44, -.18, -.20), (1.30, 0, .34, -.26, .06)]
#  秒   肩の骨: 上がり 前への伸び
SHOULDER = [(.00, -5, 10), (.18, 2, 4), (.37, -3, 15), (.60, -4, 15), (1.30, 0, 4)]
#  秒   左右  前後  高さ | 足の向き  かかとの上がり
RIGHT = [(.00, -.17, -.21, 0, -10, 0), (.10, -.19, -.21, 0, -14, 0), (.20, -.19, -.21, 0, -10, 10), (.285, -.34, .25, .085, 70, 14), (.375, -.03, .74, 0, 186, 4), (.47, -.03, .74, 0, 262, 10), (.565, -.03, .74, 0, 322, 6), (.66, -.03, .74, 0, 326, 14), (1.30, -.03, .74, 0, 326, 10)]
LEFT = [(.00, .17, .23, 0, 8, 0), (.18, .17, .23, 0, 14, 0), (.25, .17, .23, 0, 48, 10), (.375, .17, .23, 0, 150, 18), (.43, -.02, .25, .07, 205, 24), (.50, -.26, .78, .12, 290, 10), (.575, .17, 1.28, .02, 366, -8), (.61, .20, 1.30, 0, 374, 0), (1.30, .20, 1.30, 0, 374, 0)]
#  秒   ひじの張る向き（胸から見て）: 右腕、左腕
ELBOW = [(.00, (-.30, -.75, -.60), (.60, -.80, .05)), (.18, (-.75, -.35, -.55), (.45, -.85, .25)), (.37, (-.70, -.70, .0), (.55, -.80, .10)), (.60, (-.45, -.85, .20), (.75, -.30, -.60)), (1.30, (-.6, -.75, 0), (.65, -.60, -.45))]


def build(rig, stance, k, m=None):
    """k は rig.py、m は表を持つモジュール（なければ回転斬り）。戻り値は {(骨, 種類): (時刻, 値)}"""
    m = m or sys.modules[__name__]; qmul, qinv, rot = k.qmul, k.qinv, k.rot; n = int(round(m.END * FPS)) + 1; t = np.linspace(0, m.END, n); B0 = rig.bind['Hips'][1][0]; one = np.ones(n)
    W0 = rig.world({c: v[1][:1] for c, v in stance.items()}, 1); base = {b: (p[0], qmul(q[0], qinv(B0))) for b, (p, q) in W0.items()}; bind = {b: rig.bind[b][0][0] for b in rig.names}
    track = lambda rows, s=1.: blur(curve([r[0] for r in rows], [np.ravel(r[1:]) for r in rows], t), s)
    turn = lambda axis, a: np.concatenate([np.sin(np.radians(a) / 2)[:, None] * axis, np.cos(np.radians(a) / 2)[:, None]], 1)
    yaw, pitch, roll = (lambda a, x=np.array(x, float): turn(x, a) for x in ((0, 1, 0), (1, 0, 0), (0, 0, 1)))
    mix = lambda a, b, w: unit(a + (b * np.where((a * b).sum(1, keepdims=True) < 0, -1, 1) - a) * w)
    th = track(m.TURN, 1.2)[:, 0]; b = track(m.BODY, 1.4); sh = track(m.SHOULDER, 1.6); hip, chest = th + b[:, 3], th + b[:, 4]; G, P, note = {}, {}, []
    # 体
    P['Hips'] = base['Hips'][0] * [0, 1, 0] + b[:, :3]; G['Hips'] = qmul(yaw(hip), roll(-b[:, 6] * .4)); G['Spine'] = qmul(yaw((hip + chest) / 2), qmul(roll(-b[:, 6] * .7), pitch(b[:, 5] / 2))); G['Chest'] = qmul(yaw(chest), qmul(roll(-b[:, 6]), pitch(b[:, 5])))
    G['Helmet'] = qmul(yaw(track(m.HEAD, 1.2)[:, 0]), pitch(b[:, 5] * .45))
    for c, p in (('Spine', 'Hips'), ('Chest', 'Spine'), ('ClavicleL', 'Chest'), ('ClavicleR', 'Chest'), ('ArmL', 'ClavicleL'), ('ArmR', 'ClavicleR'), ('ThighL', 'Hips'), ('ThighR', 'Hips')):
        if c.startswith('Clav'): e = -1 if c[-1] == 'L' else 1; G[c] = qmul(G['Chest'], qmul(yaw(-e * sh[:, 1]), roll(e * sh[:, 0])))
        P[c] = P[p] + rot(G[p], bind[c] - bind[p])
    # 刀
    s = track(m.SWORD, .9); ha, az, el, ro = (np.radians(x) for x in (th + s[:, 0], th + s[:, 1], s[:, 2], s[:, 5])); z = 0 * az; v3 = lambda *a: np.stack(a, 1)
    blade = v3(np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)); along = v3(np.cos(az), z, -np.sin(az)); up = v3(-np.sin(el) * np.sin(az), np.cos(el), -np.sin(el) * np.cos(az)); edge = np.cos(ro)[:, None] * along - np.sin(ro)[:, None] * up
    e0 = unit(np.array([0, -1., 0]) - k.BLADE * -k.BLADE[1]); hand = steady(quat(basis(blade, edge) @ basis(k.BLADE[None], e0[None])[0].T))
    hold = P['Chest'] + [0, .150, 0] + v3(np.sin(ha) * s[:, 3], s[:, 4], np.cos(ha) * s[:, 3]); wrist = hold - rot(hand, k.GRIP - bind['HandL']); pole = track([(r[0], unit(r[1]), unit(r[2])) for r in m.ELBOW], 3)

    def arm(a, w, pole, q):
        G['Arm' + a], G['Elbow' + a], far = limb(P['Arm' + a], w, rot(yaw(chest), pole), .295, .258, False)
        q = q(G['Elbow' + a]) if callable(q) else q
        # 手首のねじれは、ひじから先にも分ける
        rel = steady(qmul(qinv(G['Elbow' + a]), q)); tw = 2 * np.unwrap(np.arctan2(rel[:, 1], rel[:, 3])); tw -= 2 * np.pi * np.round(np.median(tw) / 2 / np.pi); tw = np.degrees(blur(tw[:, None], 2)[:, 0]); G['Elbow' + a] = qmul(G['Elbow' + a], yaw(tw * .65)); G['Hand' + a] = q
        rel = qmul(qinv(G['Elbow' + a]), q); bend = np.degrees(2 * np.arccos(np.clip(np.hypot(rel[:, 3], rel[:, 1]), 0, 1))); note.append(f"{'右' if a == 'L' else '左'}腕 のび{far.max():.2f}@{t[far.argmax()]:.2f} ひねり{tw.min():.0f}〜{tw.max():.0f} 手首{bend.max():.0f}度@{t[bend.argmax()]:.2f}"); build.bend[a] = bend

    arm('L', wrist, pole[:, :3], hand)
    mir = np.array([-1, 1, 1.]); lq = steady(quat(basis(blade, rot(hand, e0)) @ basis((k.BLADE * mir)[None], (e0 * mir)[None])[0].T)); on = hold - blade * HANDS - rot(lq, k.GRIP * mir - bind['HandR']); g = track(m.GRIP, 1.2); w = np.clip(g[:, :1], 0, 1); free_q = qmul(qinv(base['ElbowR'][1]), base['HandR'][1])
    arm('R', P['Chest'] + rot(yaw(chest), g[:, 1:]) * (1 - w) + (on - P['Chest']) * w, pole[:, 3:], lambda f: mix(qmul(f, free_q), lq, w))
    axis, curl = fist(k); fingers = {c: turn(axis, np.degrees(a) * (.35 + .65 * w[:, 0])) for c, a in curl.items()}
    # 足
    for a, rows in (('L', m.RIGHT), ('R', m.LEFT)):
        f = track(rows, .9); foot = v3(f[:, 0], base['Boot' + a][0][1] + np.maximum(f[:, 2], 0) + .10 * np.sin(np.radians(np.maximum(f[:, 4], 0))), f[:, 1]); kn = yaw(f[:, 3] * .6 + hip * .4)
        G['Thigh' + a], G['Shin' + a], x = limb(P['Thigh' + a], foot, rot(kn, unit(np.array([.22 * (-1 if a == 'L' else 1), 0, 1.]))), .44, .44, True); G['Boot' + a] = qmul(yaw(f[:, 3]), qmul(base['Boot' + a][1], pitch(f[:, 4]))); note.append(f"{'右' if a == 'L' else '左'}足 のび{x.max():.2f}@{t[x.argmax()]:.2f}")
    v = lambda x: np.linalg.norm(np.gradient(x, 1 / FPS, axis=0), axis=1); tip = hold + blade * k.BLADE_TIP
    print(f"{m.NAME}    手 最高{v(hold).max():.1f}m/s  腰 最高{v(P['Hips']).max():.1f}m/s  刀先 最高{v(tip).max():.0f}m/s  前へ{P['Hips'][-1, 2]:.2f}m | " + ' | '.join(note))
    out = {('Hips', 'translation'): (t, P['Hips'])}
    for c in G: p = rig.parent[c]; W = qmul(G[c], B0); out[c, 'rotation'] = (t, steady(W if p is None else qmul(qinv(qmul(G[p], B0)), W)))
    for c, q in fingers.items(): out[c, 'rotation'] = (t, steady(qmul(qmul(qinv(B0), q), B0)))
    return out


build.bend = {}
