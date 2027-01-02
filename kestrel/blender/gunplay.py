"""KESTREL の動き。構える・走る・撃ちながら歩く・連写・ショットガン・てき弾・すべりこみ・光線。

体・足・銃の位置と向きだけを表で決め、腕と足の曲がりは逆算する。座標は 1 = 1m、+Z が正面、-X が本人の右。角度は度で、上から見て左回りが +。
右手はにぎりを、左手は銃身の下をもつ。左手の逆算は aether/blender/glaive.py、体と足の考え方は kagero/blender と同じものを使う。
撃ちながら歩く動きは、上半身（Auto・Shell）と下半身（Stride…）を別に作り、ゲームで重ねる。そのため、どちらも腰の向きは HIP で同じにしてある。
反動の大きさ・秒数・速さは見ばえで決めた値で、計測値ではない。"""
from types import SimpleNamespace
import numpy as np
import dash, run
from armor_kit import unit
from glaive import Solver
from slash import FPS, blur, curve, quat, basis, limb, steady

HIP, CHEST = -24, -46          # 銃を構えたときの、腰と胸のひねり
PACE, STEP = 3.2, .44          # 撃ちながら歩く速さ（m/s）と、左右1歩ずつの秒数
AIM = (-.115, .035, .325, 0, 0, 4)   # 構え。銃のにぎりの位置（胸から見て 左右 上下 前後）| 左右の向き 上下の向き かたむき
LOW = (-.165, -.245, .245, 24, -27, 14)  # 銃口を下げて待つ
B0 = (0, -.065, 0, -14, -26, 4, 0); BA = (0, -.115, 0, HIP, CHEST, 9, 0)
R0, L0 = (-.15, -.16, 0, -26, 0), (.14, .17, 0, 8, 0); RA, LA = (-.16, -.25, 0, -40, 0), (.14, .24, 0, 2, 0)
HELD = (1, 0, .30, -.20, .15)  # 左手: にぎる度合い 前後のずれ | はなしたときの位置
E0 = (-.62, -.76, -.12), (.52, -.84, -.05)


def move(name, end, **k):
    base = dict(TURN=[(0, 0), (end, 0)], HEAD=[(0, 0, 7, 2), (end, 0, 7, 2)], HAND=[(0, *HELD), (end, *HELD)], SHOULDER=[(0, 2, 10), (end, 2, 10)], ELBOW=[(0, *E0), (end, *E0)], LOOP=False, KICK=(), POWER=(0, 0))
    return SimpleNamespace(NAME=name, END=end, **{**base, **k})


fwd = lambda row, z: (*row[:2], row[2] + z, *row[3:])
at = lambda row, z: (row[0], row[1] + z, *row[2:])
#  BODY : 秒   腰 左右 上下 前後 | ひねり 腰 胸 | 前かがみ 左へのかたむき
#  GUN  : 秒   にぎりの位置 | 左右の向き 上下の向き かたむき      HEAD : 秒   左右の向き 右へのかたむき 前かがみ
#  RIGHT・LEFT : 秒   左右 前後 高さ | 足の向き かかとの上がり     KICK : 撃つ時刻、POWER : 反動（後ろへ m、上へ 度）
IDLE = move('Idle', 3.2, LOOP=True, BODY=[(0, *B0), (1.6, .008, -.078, .006, -14, -28, 5.5, 0), (3.2, *B0)], HEAD=[(0, 0, 0, 0), (1.2, 5, 0, 1), (2.3, -4, 0, 0), (3.2, 0, 0, 0)],
    GUN=[(0, *LOW), (1.7, -.165, -.255, .243, 25, -29, 14), (3.2, *LOW)], RIGHT=[(0, *R0), (3.2, *R0)], LEFT=[(0, *L0), (3.2, *L0)])

# 連写。0.1秒に1発で、4発ぶんをくり返す
AUTO = move('Auto', .40, LOOP=True, BODY=[(0, *BA), (.40, *BA)], GUN=[(0, *AIM), (.40, *AIM)], RIGHT=[(0, *RA), (.40, *RA)], LEFT=[(0, *LA), (.40, *LA)], KICK=(.02, .12, .22, .32), POWER=(.022, .9))

# ショットガン。大きな反動のあと、左手で先台を引いてもどす
SHELL = move('Shell', .68, BODY=[(0, *BA), (.06, 0, -.115, -.035, HIP, -52, 1, 0), (.16, 0, -.120, -.045, HIP, -54, 0, 0), (.34, 0, -.13, -.02, HIP, -48, 7, 1), (.50, 0, -.12, 0, HIP, -45, 9, 0), (.68, *BA)],
    GUN=[(0, *AIM), (.04, *AIM), (.09, -.115, .060, .265, 1, 13, 4), (.17, -.115, .050, .275, 2, 11, 6), (.30, -.120, .005, .300, 5, 4, 13), (.44, -.120, .010, .305, 4, 3, 11), (.58, *AIM), (.68, *AIM)],
    HAND=[(0, *HELD), (.20, *HELD), (.31, 1, -.075, *HELD[2:]), (.36, 1, -.075, *HELD[2:]), (.47, 1, .004, *HELD[2:]), (.68, *HELD)], RIGHT=[(0, *RA), (.68, *RA)], LEFT=[(0, *LA), (.68, *LA)])

# てき弾。銃口を上げて、銃身の下の筒から撃つ
GRENADE = move('Grenade', .98, BODY=[(0, *BA), (.16, 0, -.21, -.01, HIP, -48, 7, 0), (.28, 0, -.20, 0, HIP, -48, 4, 0), (.35, 0, -.17, -.07, HIP, -56, -5, 0), (.48, 0, -.16, -.07, HIP, -55, -4, 0), (.70, 0, -.13, -.02, HIP, -48, 5, 0), (.98, *BA)], HEAD=[(0, 0, 7, 2), (.20, 0, 5, -4), (.45, 0, 4, -6), (.98, 0, 7, 2)],
    GUN=[(0, *AIM), (.16, -.125, -.050, .300, 0, 17, 4), (.285, -.125, -.040, .305, 0, 21, 4), (.34, -.125, -.010, .235, 1, 35, 4), (.46, -.125, -.015, .245, 2, 31, 5), (.68, -.120, .0, .305, 2, 8, 8), (.98, *AIM)], RIGHT=[(0, *RA), (.98, *RA)], LEFT=[(0, *LA), (.98, *LA)])

# すべりこみ。体を後ろへたおし、左足を前へのばして地面をすべりながら撃つ（進み方は KAGERO の突進斬りと同じ）
_z = lambda t: float(np.interp(t, [r[0] for r in dash.BODY], [r[3] for r in dash.BODY])); _end = _z(1.20)
_low = [(0, -.13, -20, -40, 18), (.10, -.34, -26, -46, 10), (.18, -.53, -30, -48, -14), (.30, -.57, -32, -50, -22), (.60, -.56, -32, -50, -18), (.76, -.46, -30, -48, 4), (.92, -.26, -26, -46, 14), (1.20, BA[1], HIP, CHEST, 9)]
SLIDE = move('Slide', 1.20, BODY=[(t, 0, y, _z(t), h, c, p, 0) for t, y, h, c, p in _low], HEAD=[(0, 0, 4, 2), (.25, 0, 4, 6), (.70, 0, 4, 4), (1.20, 0, 7, 2)],
    GUN=[(0, -.13, -.10, .29, 4, -6, 8), (.16, -.125, .0, .315, 0, 0, 6), (.30, *AIM), (.345, *AIM), (.39, -.115, .055, .270, 1, 11, 4), (.52, -.115, .030, .310, 0, 2, 5), (.80, *AIM), (1.20, *AIM)],
    RIGHT=[(0, -.16, -.30, 0, -30, 20), (.10, -.17, _z(.10) - .22, .05, -30, 40), (.18, -.20, _z(.18) + .02, .03, -34, 22), (.30, -.22, _z(.30) + .05, .01, -40, 10), (.66, -.22, _z(.66) + .05, .01, -40, 8), (.90, -.17, _end - .22, .02, -40, 6), (1.20, *at(RA, _end))],
    LEFT=[(0, .14, .25, 0, 4, 0), (.10, .14, _z(.10) + .48, .07, 4, -14), (.18, .13, _z(.18) + .66, .05, 2, -24), (.30, .12, _z(.30) + .70, .03, 0, -26), (.60, .12, _z(.60) + .66, .03, 0, -24), (.80, .13, _z(.80) + .44, .01, 0, -8), (.94, .14, _end + .24, 0, 2, 0), (1.20, *at(LA, _end))])

# 必殺: 力をためて跳び、宙で一回転しながら光線でなぎはらう（BEAM の間、光線が出る）
BEAM = 1.30, 2.02
_hip = (-.20, -.20, .25, 6, -4, 8)
BURST = move('Burst', 2.55, TURN=[(0, 0), (1.24, -10), (1.34, 0), (2.00, 340), (2.14, 360), (2.55, 360)], HEAD=[(0, 0, 4, 2), (.9, 0, 3, 8), (1.25, 0, 5, 12), (2.0, 0, 5, 12), (2.55, 0, 7, 2)],
    BODY=[(0, *BA), (.20, 0, -.24, -.03, -28, -50, 15, 0), (.80, 0, -.29, -.04, -30, -54, 18, 0), (.98, 0, -.34, -.02, -30, -52, 20, 0), (1.10, 0, .10, 0, -28, -48, 8, 0), (1.26, 0, .62, 0, HIP, CHEST, 8, 0), (1.44, 0, .80, 0, HIP, CHEST, 10, 0), (1.80, 0, .78, 0, HIP, CHEST, 10, 0), (2.02, 0, .46, 0, HIP, CHEST, 8, 0), (2.15, 0, -.06, 0, HIP, CHEST, 8, 0), (2.24, 0, -.33, 0, HIP, -48, 18, 0), (2.40, 0, -.18, 0, HIP, -47, 12, 0), (2.55, *BA)],
    GUN=[(0, *AIM), (.22, *_hip), (.80, -.205, -.215, .235, 7, -5, 9), (.98, -.205, -.21, .23, 6, -6, 9), (1.20, -.13, -.02, .31, 0, -14, 5), (1.30, -.118, .02, .31, 0, -15, 4), (2.02, -.118, .02, .305, 0, -15, 4), (2.16, -.12, .0, .315, 0, -10, 5), (2.30, *AIM), (2.55, *AIM)],
    RIGHT=[(0, *RA), (.98, *RA), (1.08, -.15, -.24, .10, -36, 44), (1.28, -.15, -.30, .66, -30, 50), (1.80, -.15, -.32, .80, -30, 50), (2.04, -.16, -.24, .40, -36, 26), (2.155, *RA), (2.55, *RA)],
    LEFT=[(0, *LA), (.98, *LA), (1.08, .13, .20, .10, 2, 40), (1.28, .13, .12, .76, 2, 30), (1.80, .13, .14, .92, 2, 28), (2.04, .14, .22, .42, 2, 14), (2.155, *LA), (2.55, *LA)], KICK=tuple(np.arange(1.30, 2.0, .05)), POWER=(.006, .5))

# 回避: 銃を胸に引きつけ、低くすべるように抜ける（進むのはゲーム側）
EVADE = move('Evade', .50, BODY=[(0, 0, -.16, 0, -20, -34, 16, 0), (.09, 0, -.37, .02, -28, -44, 28, 0), (.28, 0, -.38, .03, -28, -44, 28, 0), (.50, 0, -.13, 0, -18, -32, 9, 0)], HEAD=[(0, 0, 0, -4), (.50, 0, 0, 0)],
    GUN=[(0, *LOW), (.10, -.150, -.20, .215, 42, 8, 16), (.28, -.150, -.20, .215, 42, 8, 16), (.50, *LOW)], RIGHT=[(0, -.15, -.30, .02, -30, 22), (.09, -.16, -.54, .01, -28, 42), (.28, -.16, -.54, .01, -28, 42), (.50, *R0)], LEFT=[(0, .14, .30, .02, 4, 0), (.09, .15, .44, .02, 4, -4), (.28, .15, .44, .01, 4, -3), (.50, *L0)])

MOVES = (IDLE, AUTO, SHELL, GRENADE, SLIDE, BURST, EVADE)


class Gunner(Solver):
    def hands(self, G, P, hold, bore, top, poles, hand):
        """右手はにぎりを、左手は銃身の下をもつ。hand: 左手のにぎる度合い・前後のずれ・はなした位置（世界）"""
        k = self.k; qmul, qinv, rot = k.qmul, k.qinv, k.rot; q = steady(quat(basis(bore, top) @ basis(k.BORE[None], k.TOP[None])[0].T)); w = hold - rot(q, k.GRIP - self.bind['HandL'])
        U, F, far = limb(P['ArmL'], w, poles[:, :3], .295, .258, False); rel = steady(qmul(qinv(F), q)); tw = 2 * np.unwrap(np.arctan2(rel[:, 1], rel[:, 3])); tw -= 2 * np.pi * np.round(np.median(tw) / 2 / np.pi); h = tw * .65 / 2; bend = np.degrees(2 * np.arccos(np.clip(np.hypot(rel[:, 3], rel[:, 1]), 0, 1)))
        G['ArmL'], G['ElbowL'], G['HandL'] = U, steady(qmul(F, np.c_[0 * h, np.sin(h), 0 * h, np.cos(h)])), q; miss = np.linalg.norm(P['ArmL'] + rot(U, self.bind['ElbowL'] - self.bind['ArmL']) + rot(F, self.bind['HandL'] - self.bind['ElbowL']) - w, axis=1).max() * 100
        on = np.clip(hand[:, :1], 0, 1); real = hold + bore * (k.GUARD[0] + hand[:, 1:2]) + top * k.GUARD[1]; want = hand[:, 2:] * (1 - on) + real * on; got, text = self.arm(G, P, 'R', want, bore, poles[:, 3:], on, 1.0); off = (np.linalg.norm(got - want, axis=1) * on[:, 0]).max() * 100
        return f'右腕 のび{far.max():.2f} 手首{bend.max():.0f} ずれ{miss:.1f}cm | {text} ずれ{off:.1f}cm'

    def channels(self, t, G, P, grip):
        k = self.k; qmul, qinv = k.qmul, k.qinv; out = {('Hips', 'translation'): (t, P['Hips'])}
        for c in G: p = self.rig.parent[c]; W = qmul(G[c], self.q0); out[c, 'rotation'] = (t, steady(W if p is None else qmul(qinv(qmul(G[p], self.q0)), W)))
        for c, a in self.curl.items(): h = a * grip / 2; q = np.c_[np.sin(h)[:, None] * self.axis, np.cos(h)]; out[c, 'rotation'] = (t, steady(qmul(qmul(qinv(self.q0), q), self.q0)))
        return out


turn = lambda axis, a: np.concatenate([np.sin(np.radians(a) / 2)[:, None] * axis, np.cos(np.radians(a) / 2)[:, None]], 1)
yaw, pitch, roll = (lambda a, x=np.array(x, float): turn(x, a) for x in ((0, 1, 0), (1, 0, 0), (0, 0, 1)))
v3 = lambda *a: np.stack(np.broadcast_arrays(*a), 1)


def feet(S, G, P, rows, th, hip, note, out=.20):
    """足首の位置から、ももとすねの向きを逆算する。out: ひざを外へ向ける量。th: 体ごと回った角度（宙で回るとき、足もいっしょに回る）"""
    k = S.k; qmul, rot = k.qmul, k.rot; base, bind = S.base, S.bind
    for a, f in zip('LR', rows):
        foot = rot(yaw(th), v3(f[:, 0], 0 * th, 0 * th)) + v3(0 * th, base['Boot' + a][0][1] + np.maximum(f[:, 2], 0) + .10 * np.sin(np.radians(np.maximum(f[:, 4], 0))), 0 * th) + rot(yaw(th), v3(0 * th, 0 * th, f[:, 1])); kn = yaw(th + f[:, 3] * .6 + hip * .4)
        G['Thigh' + a], G['Shin' + a], x = limb(P['Thigh' + a], foot, rot(kn, unit(np.array([out * (-1 if a == 'L' else 1), .25, 1.]))), .44, .44, True); G['Boot' + a] = qmul(yaw(th + f[:, 3]), qmul(unit(base['Boot' + a][1] * [1, 0, 1, 1]), pitch(f[:, 4]))); note.append(f"{'右' if a == 'L' else '左'}足 のび{x.max():.2f}")


def build(rig, S, m):
    k = S.k; qmul, rot = k.qmul, k.rot; base, bind = S.base, S.bind; n = int(round(m.END * FPS)) + 1; t = np.linspace(0, m.END, n)

    def track(rows, s=1.):
        if m.LOOP: R = [(r[0] + c * m.END, *r[1:]) for c in (-1, 0, 1) for r in rows[:-1]]; T = np.arange(-n + 1, 2 * n - 1) / FPS; v = blur(curve([r[0] for r in R], [np.ravel(r[1:]) for r in R], np.clip(T, R[0][0], R[-1][0])), s)[n - 1:2 * n - 1]; v[-1] = v[0]; return v
        return blur(curve([r[0] for r in rows], [np.ravel(r[1:]) for r in rows], t), s)
    th = track(m.TURN, 1.2)[:, 0]; b = track(m.BODY, 1.2); hd = track(m.HEAD, 1.6); sh = track(m.SHOULDER, 2.); g = track(m.GUN, .7); G, P, note = {}, {}, []; hip, chest = b[:, 3], b[:, 4]
    kick = np.zeros(n)  # 反動。撃った次のコマがいちばん大きく、すぐもどる
    for s in m.KICK:
        for c in ((-1, 0, 1) if m.LOOP else (0,)): x = t - s - c * m.END; kick += np.where(x >= -1e-6, np.minimum(1, x * FPS) * np.exp(-np.maximum(x - 1 / FPS, 0) / .030), 0)
    P['Hips'] = base['Hips'][0] * [0, 1, 0] + b[:, :3]; lean = b[:, 5] - kick * m.POWER[1] * .5
    G['Hips'] = qmul(yaw(th + hip), roll(-b[:, 6] * .4)); G['Spine'] = qmul(yaw(th + (hip + chest) / 2), qmul(roll(-b[:, 6] * .7), pitch(lean / 2))); G['Chest'] = qmul(yaw(th + chest), qmul(roll(-b[:, 6]), pitch(lean))); G['Helmet'] = qmul(yaw(th + hd[:, 0]), qmul(roll(hd[:, 1]), pitch(hd[:, 2] + lean * .35)))
    for c, p in (('Spine', 'Hips'), ('Chest', 'Spine'), ('Helmet', 'Chest'), ('ClavicleL', 'Chest'), ('ClavicleR', 'Chest'), ('ArmL', 'ClavicleL'), ('ArmR', 'ClavicleR'), ('ThighL', 'Hips'), ('ThighR', 'Hips')):
        if c.startswith('Clav'): e = -1 if c[-1] == 'L' else 1; G[c] = qmul(G['Chest'], qmul(yaw(-e * sh[:, 1] * (1 if e > 0 else .3)), roll(e * sh[:, 0])))
        P[c] = P[p] + rot(G[p], bind[c] - bind[p])
    feet(S, G, P, (track(m.RIGHT, 1.), track(m.LEFT, 1.)), th, hip, note)
    az, el, ca = np.radians(th + g[:, 3]), np.radians(g[:, 4] + kick * m.POWER[1]), np.radians(g[:, 5]); bore = v3(np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)); up = v3(-np.sin(el) * np.sin(az), np.cos(el), -np.sin(el) * np.cos(az)); side = np.cross(up, bore); top = up * np.cos(ca)[:, None] + side * np.sin(ca)[:, None]
    hold = P['Chest'] + rot(yaw(th), g[:, :3] + [0, .10, 0]) - bore * (kick * m.POWER[0])[:, None]; h = track(m.HAND, 1.2); h[:, 2:] = P['Chest'] + rot(yaw(th), h[:, 2:]); pole = track([(r[0], unit(np.array(r[1])), unit(np.array(r[2]))) for r in m.ELBOW], 3)
    note.append(S.hands(G, P, hold, bore, top, np.c_[rot(yaw(th), pole[:, :3]), rot(yaw(th), pole[:, 3:])], h)); print(f'{m.NAME:8}', ' | '.join(note), f'腰の高さ {P["Hips"][:, 1].min():.2f}〜{P["Hips"][:, 1].max():.2f}')
    return S.channels(t, G, P, .25 + .75 * np.clip(h[:, 0], 0, 1))


def stride(rig, S, name, way):
    """撃ちながら歩く足。way: 進む向き（左右、前後）。地面についた足は PACE の速さで後ろへ動くので、同じ速さで進めると足がすべらない"""
    k = S.k; n = int(round(STEP * FPS / 2)) * 2 + 1; t = np.linspace(0, STEP, n); u = t / STEP; G, P, note = {}, {}, []; one = np.ones(n); on = .56; reach = PACE * STEP * on / 2
    P['Hips'] = S.base['Hips'][0] * [0, 1, 0] + v3(0 * u, BA[1] - .025 + .014 * np.cos(4 * np.pi * (u - .10)), 0 * u); G['Hips'] = yaw(one * HIP)
    for c in ('ThighL', 'ThighR'): P[c] = P['Hips'] + k.rot(G['Hips'], S.bind[c] - S.bind['Hips'])
    rows = []
    for stand, off in ((RA, 0.), (LA, .5)):
        T = np.arange(-n + 1, 2 * n - 1) / (n - 1); x = (T + off) % 1; s = np.clip((x - on) / (1 - on), 0, 1); go = np.where(x < on, 1 - 2 * x / on, -1 + 2 * (s * s * (3 - 2 * s))); lift = .085 * np.sin(np.pi * s) ** 1.2; heel = np.where(x < on, 20 * np.clip(x / on - .7, 0, 1) / .3, 20 * (1 - s) - 8 * np.sin(np.pi * s)) * max(way[1], .25)
        f = np.stack([stand[0] * 1.05 + way[0] * reach * go, stand[1] * (1.15 - .43 * abs(way[1])) + way[1] * reach * go, lift, one[0] * (stand[3] * (.8 - .3 * abs(way[1]))) + 0 * go, heel], 1); f = blur(f, .7)[n - 1:2 * n - 1]; f[-1] = f[0]; rows.append(f)
    feet(S, G, P, rows, 0 * u, one * HIP, note); print(f'{name:8}', ' | '.join(note)); out = {('Hips', 'translation'): (t, P['Hips'])}
    for c in G: p = rig.parent[c]; W = k.qmul(G[c], S.q0); q = steady(W if p is None else k.qmul(k.qinv(k.qmul(G[p], S.q0)), W)); q[-1] = q[0]; out[c, 'rotation'] = (t, q)
    return out


def build_run(rig, stance, S):
    """走る。体と足は KAGERO の走りと同じ（秒速 6.2m で足がすべらない）。銃は胸の前に、ななめに抱える"""
    k = S.k; ready = SimpleNamespace(qmul=k.qmul, qinv=k.qinv, rot=k.rot, GRIP=np.array([-k.ARM_X + .035, .838, .008]), BLADE=unit(np.array([-.16, -.56, .81])), LEFT_FINGERS={}); src = run.build(rig, stance, ready); t = src['Hips', 'translation'][0]; n = len(t)
    W = rig.world({c: (v[1] if len(v[1]) == n else np.repeat(v[1][:1], n, 0)) for c, v in src.items()}, n); G = {c: k.qmul(W[c][1], k.qinv(S.q0)) for c, kind in src if kind == 'rotation'}; P = {c: W[c][0].copy() for c in W}; u = 2 * np.pi * t / t[-1]; one = np.ones(n)
    az, el, ca = np.radians(50 + 5 * np.cos(u - .3)), np.radians(-16 + 3 * np.cos(2 * u - 2.)), np.radians(18 * one); bore = v3(np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)); up = v3(-np.sin(el) * np.sin(az), np.cos(el), -np.sin(el) * np.cos(az)); top = up * np.cos(ca)[:, None] + np.cross(up, bore) * np.sin(ca)[:, None]
    hold = P['Chest'] + v3(-.165 + .020 * np.cos(u), -.190 + .016 * np.cos(2 * u - 2.2), .270 + .012 * np.cos(u - .2)); h = np.tile([1., -.02, 0, 0, 0], (n, 1)); print('Run     ', S.hands(G, P, hold, bore, top, np.tile(np.r_[unit(np.array([-.80, -.50, -.30])), unit(np.array([.70, -.70, .0]))], (n, 1)), h)); out = S.channels(t, G, P, one)
    for c, (T, v) in out.items(): v[-1] = v[0]
    return out


def build_all(rig, stance, k):
    S = Gunner(rig, stance, k); out = {m.NAME: build(rig, S, m) for m in MOVES}; out['Run'] = build_run(rig, stance, S)
    for i in range(8): a = np.radians(45 * i); out[f'Stride{i}'] = stride(rig, S, f'Stride{i}', (float(np.sin(a)), float(np.cos(a))))  # 0 = 前、左回りに 45度ずつ
    return out
