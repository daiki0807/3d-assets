"""AXION の動き。構える・走る・撃ちながら歩く・二丁の連射・回り撃ち・噴射で跳ぶ・旋回光線。

体・足・2丁の銃の位置と向きだけを表で決め、腕と足の曲がりは逆算する。座標は 1 = 1m、+Z が正面、-X が本人の右。角度は度で、上から見て左回りが +。
体と足の考え方は kestrel/blender/gunplay.py と同じで、足・歩き・角度の計算はそこから使う。両手がそれぞれ銃を持つので、左右の腕を別々に決める。
撃ちながら歩く動きは、上半身（Auto）と下半身（Stride…）をゲームで重ねる。そのため、どちらも腰の向きは HIP で同じにしてある。
反動の大きさ・秒数・速さ・跳ぶ高さは見ばえで決めた値で、計測値ではない。"""
from types import SimpleNamespace
import numpy as np
import run
import gunplay as base
from gunplay import feet, yaw, pitch, roll, v3
from armor_kit import unit
from glaive import Solver
from slash import FPS, blur, curve, quat, basis, limb, steady

HIP, CHEST = -12, -8                 # 構えたときの、腰と胸のひねり
base.HIP = HIP
AIM_R, AIM_L = (-.125, .035, .545, 1, 0, 6), (.115, .035, .575, -1, 0, -6)   # 構え。にぎりの位置（胸から見て 左右 上下 前後）| 左右の向き 上下の向き かたむき
LOW_R, LOW_L = (-.285, -.300, .235, -10, -38, 8), (.285, -.300, .235, 10, -38, -8)   # 銃口を下げて待つ
TUCK_R, TUCK_L = (-.185, -.090, .330, -4, 34, 10), (.185, -.090, .330, 4, 34, -10)   # 胸の前で銃口を上へ
WIDE_R, WIDE_L = (-.770, .050, .090, -86, 0, 10), (.790, .050, .060, 86, 0, -10)     # 両腕を真横へ
DOWN_R, DOWN_L = (-.215, -.100, .400, -6, -52, 8), (.215, -.100, .400, 6, -52, -8)   # 足もとの敵へ
B0 = (0, -.065, 0, -14, -10, 4, 0); BA = (0, -.115, 0, HIP, CHEST, 9, 0)
R0, L0 = (-.15, -.14, 0, -26, 0), (.14, .16, 0, 10, 0); RA, LA = base.RA, base.LA
E_R, E_L = (-.62, -.76, -.12), (.62, -.76, -.12)  # ひじの張る向き


def move(name, end, **k):
    d = dict(TURN=[(0, 0), (end, 0)], GO=[(0, 0), (end, 0)], HEAD=[(0, 0, 0, 2), (end, 0, 0, 2)], SHOULDER=[(0, 2, 8), (end, 2, 8)], ELBOW=[(0, *E_R, *E_L), (end, *E_R, *E_L)], LOOP=False, KICK_R=(), KICK_L=(), POWER=(.030, 7.))
    return SimpleNamespace(NAME=name, END=end, **{**d, **k})


two = lambda t, r, l: (t, *r, *l)
#  BODY : 秒   腰 左右 上下 前後 | ひねり 腰 胸 | 前かがみ 左へのかたむき      GO : 秒   体ごと前へ進む m
#  GUNS : 秒   右の銃 6つ | 左の銃 6つ          HEAD : 秒   左右の向き 右へのかたむき 前かがみ
#  RIGHT・LEFT : 秒   左右 前後 高さ | 足の向き かかとの上がり     KICK : 撃つ時刻、POWER : 反動（後ろへ m、上へ 度）
IDLE = move('Idle', 3.2, LOOP=True, BODY=[(0, *B0), (1.6, .008, -.078, .006, -14, -12, 5.5, 0), (3.2, *B0)], HEAD=[(0, 0, 0, 0), (1.2, 5, 0, 1), (2.3, -4, 0, 0), (3.2, 0, 0, 0)],
    GUNS=[two(0, LOW_R, LOW_L), (1.7, -.290, -.312, .232, -11, -41, 8, .290, -.312, .232, 11, -41, -8), two(3.2, LOW_R, LOW_L)], RIGHT=[(0, *R0), (3.2, *R0)], LEFT=[(0, *L0), (3.2, *L0)])

# 二丁の連射。右、左、右、左と、0.1秒に1発。4発ぶんをくり返す
AUTO = move('Auto', .40, LOOP=True, BODY=[(0, *BA), (.10, 0, -.115, 0, HIP, CHEST - 3, 9, 0), (.20, *BA), (.30, 0, -.115, 0, HIP, CHEST + 3, 9, 0), (.40, *BA)], GUNS=[two(0, AIM_R, AIM_L), two(.40, AIM_R, AIM_L)], RIGHT=[(0, *RA), (.40, *RA)], LEFT=[(0, *LA), (.40, *LA)], KICK_R=(.02, .22), KICK_L=(.12, .32))

# 回り撃ち。低く沈んで、床をすべりながら一回転し、両腕を広げてまわりへ撃つ（SPIN の間に撃つ）
SPIN = .14, .62
_r, _l = (-.19, -.06), (.19, .10)
PIROUETTE = move('Pirouette', 1.02, TURN=[(0, 0), (.10, -24), (.18, 10), (.60, 352), (.70, 360), (1.02, 360)], GO=[(0, 0), (.10, .25), (.30, 1.35), (.55, 2.35), (.74, 2.62), (1.02, 2.66)], HEAD=[(0, 0, 0, 2), (.20, 0, 0, 6), (.62, 0, 0, 6), (1.02, 0, 0, 2)],
    BODY=[(0, *BA), (.10, 0, -.26, 0, -20, -26, 16, 0), (.22, 0, -.20, 0, HIP, CHEST, 6, 3), (.40, 0, -.14, 0, HIP, CHEST, 3, 4), (.58, 0, -.20, 0, HIP, CHEST, 5, 2), (.70, 0, -.28, 0, HIP, CHEST, 13, 0), (1.02, *BA)],
    GUNS=[two(0, AIM_R, AIM_L), (.10, -.06, -.05, .40, 26, 0, 8, .10, .06, .42, -26, 0, -8), two(.20, WIDE_R, WIDE_L), two(.58, WIDE_R, WIDE_L), two(.76, AIM_R, AIM_L), two(1.02, AIM_R, AIM_L)],
    RIGHT=[(0, *RA), (.12, -.17, -.16, .02, -30, 24), (.24, *_r, .05, -20, 34), (.42, -.17, -.10, .10, -18, 36), (.58, *_r, .03, -24, 26), (.70, *RA), (1.02, *RA)], LEFT=[(0, *LA), (.12, .16, .18, 0, 4, 10), (.24, *_l, .01, 12, 30), (.42, .15, .08, .02, 12, 34), (.58, *_l, .01, 8, 26), (.70, *LA), (1.02, *LA)],
    KICK_R=tuple(np.arange(.16, .62, .08)), KICK_L=tuple(np.arange(.20, .62, .08)), POWER=(.022, 4.))

# 噴射で跳ぶ。背中の噴射で真上へ跳び、足もとへ撃ち下ろして、ゆっくり降りる（ROCKET に噴き出す。VOLLEY の間に撃つ）
ROCKET, VOLLEY = .20, (.44, .92)
BOOST = move('Boost', 1.44, HEAD=[(0, 0, 0, 2), (.16, 0, 0, 6), (.36, 0, 0, 14), (.95, 0, 0, 16), (1.44, 0, 0, 2)],
    BODY=[(0, *BA), (.17, 0, -.34, 0, -14, -12, 22, 0), (.24, 0, -.05, 0, HIP, CHEST, 2, 0), (.42, 0, .86, -.04, HIP, CHEST, 10, 0), (.58, 0, 1.18, -.06, HIP, CHEST, 18, 0), (.80, 0, 1.12, -.06, HIP, CHEST, 18, 0), (1.00, 0, .58, -.03, HIP, CHEST, 12, 0), (1.14, 0, -.10, 0, HIP, CHEST, 10, 0), (1.20, 0, -.30, 0, HIP, CHEST, 16, 0), (1.44, *BA)],
    GUNS=[two(0, AIM_R, AIM_L), two(.17, TUCK_R, TUCK_L), two(.26, TUCK_R, TUCK_L), two(.42, DOWN_R, DOWN_L), two(.94, DOWN_R, DOWN_L), two(1.16, AIM_R, AIM_L), two(1.44, AIM_R, AIM_L)],
    RIGHT=[(0, *RA), (.19, *RA), (.26, -.15, -.24, .16, -34, 46), (.44, -.15, -.36, 1.02, -24, 56), (.80, -.15, -.38, 1.26, -24, 54), (1.00, -.16, -.28, .68, -32, 30), (1.13, *RA), (1.44, *RA)], LEFT=[(0, *LA), (.19, *LA), (.26, .13, .18, .16, 2, 40), (.44, .13, .08, 1.18, 2, 26), (.80, .13, .10, 1.40, 2, 22), (1.00, .14, .20, .74, 2, 12), (1.13, *LA), (1.44, *LA)],
    KICK_R=tuple(np.arange(.44, .92, .12)), KICK_L=tuple(np.arange(.50, .92, .12)), POWER=(.030, 6.))

# 必殺: 力をためて噴射で浮き、両腕を広げて一回転半しながら、2本の光線でまわりをなぎはらう（BEAM の間、光線が出る）
BEAM = 1.30, 2.06
_cr, _cl = (-.07, -.05, .37, 30, 24, 14), (.10, .05, .40, -30, 24, -14)
_br, _bl = (-.750, -.03, .090, -86, -13, 10), (.765, -.03, .060, 86, -13, -10)
BURST = move('Burst', 2.60, TURN=[(0, 0), (.9, 0), (1.22, -40), (1.34, -14), (2.02, 346), (2.16, 360), (2.60, 360)], HEAD=[(0, 0, 0, 2), (.5, 0, 0, 12), (1.0, 0, 0, 14), (1.3, 0, 0, 8), (2.0, 0, 0, 8), (2.60, 0, 0, 2)],
    BODY=[(0, *BA), (.20, 0, -.24, -.02, -14, -12, 17, 0), (.80, 0, -.29, -.02, -14, -12, 21, 0), (.98, 0, -.35, 0, -14, -12, 24, 0), (1.10, 0, .10, 0, HIP, CHEST, 4, 0), (1.26, 0, .66, 0, HIP, CHEST, 2, 0), (1.44, 0, .84, 0, HIP, CHEST, 3, 0), (1.82, 0, .82, 0, HIP, CHEST, 3, 0), (2.04, 0, .48, 0, HIP, CHEST, 5, 0), (2.17, 0, -.06, 0, HIP, CHEST, 8, 0), (2.26, 0, -.33, 0, HIP, CHEST, 18, 0), (2.42, 0, -.18, 0, HIP, CHEST, 12, 0), (2.60, *BA)],
    GUNS=[two(0, AIM_R, AIM_L), two(.24, _cr, _cl), two(.98, _cr, _cl), two(1.22, _br, _bl), two(2.04, _br, _bl), two(2.24, AIM_R, AIM_L), two(2.60, AIM_R, AIM_L)],
    RIGHT=[(0, *RA), (.98, *RA), (1.08, -.15, -.24, .10, -36, 44), (1.28, -.14, -.24, .70, -24, 52), (1.82, -.14, -.26, .84, -24, 52), (2.06, -.16, -.24, .40, -36, 26), (2.175, *RA), (2.60, *RA)],
    LEFT=[(0, *LA), (.98, *LA), (1.08, .13, .20, .10, 2, 40), (1.28, .12, .08, .82, 4, 34), (1.82, .12, .10, .96, 4, 32), (2.06, .14, .22, .42, 2, 14), (2.175, *LA), (2.60, *LA)], KICK_R=tuple(np.arange(1.30, 2.0, .05)), KICK_L=tuple(np.arange(1.30, 2.0, .05)), POWER=(.006, .5))

# 回避: 銃を胸に引きつけ、低くすべるように抜ける（進むのはゲーム側）
EVADE = move('Evade', .50, BODY=[(0, 0, -.16, 0, -16, -14, 16, 0), (.09, 0, -.37, .02, -20, -18, 28, 0), (.28, 0, -.38, .03, -20, -18, 28, 0), (.50, 0, -.13, 0, -14, -10, 9, 0)], HEAD=[(0, 0, 0, -4), (.50, 0, 0, 0)],
    GUNS=[two(0, LOW_R, LOW_L), (.10, -.270, -.20, .200, -6, -14, 8, .240, -.16, .300, 4, -6, -8), (.28, -.270, -.20, .200, -6, -14, 8, .240, -.16, .300, 4, -6, -8), two(.50, LOW_R, LOW_L)], RIGHT=[(0, -.15, -.30, .02, -30, 22), (.09, -.16, -.54, .01, -28, 42), (.28, -.16, -.54, .01, -28, 42), (.50, *R0)], LEFT=[(0, .14, .30, .02, 4, 0), (.09, .15, .44, .02, 4, -4), (.28, .15, .44, .01, 4, -3), (.50, *L0)])

MOVES = (IDLE, AUTO, PIROUETTE, BOOST, BURST, EVADE)


class Twin(Solver):
    def hand(self, G, P, a, hold, bore, top, pole):
        """銃のにぎりが hold に、銃身が bore に向くように、腕と手を決める"""
        k = self.k; qmul, qinv, rot = k.qmul, k.qinv, k.rot; m = 1 if a == 'L' else k.FLIP; arm, el, ha = 'Arm' + a, 'Elbow' + a, 'Hand' + a
        q = steady(quat(basis(bore, top) @ basis(k.BORE[None], k.TOP[None])[0].T)); w = hold - rot(q, k.GRIP * m - self.bind[ha]); U, F, far = limb(P[arm], w, pole, .295, .258, False)
        rel = steady(qmul(qinv(F), q)); tw = 2 * np.unwrap(np.arctan2(rel[:, 1], rel[:, 3])); tw -= 2 * np.pi * np.round(np.median(tw) / 2 / np.pi); h = tw * .65 / 2; bend = np.degrees(2 * np.arccos(np.clip(np.hypot(rel[:, 3], rel[:, 1]), 0, 1)))
        G[arm], G[el], G[ha] = U, steady(qmul(F, np.c_[0 * h, np.sin(h), 0 * h, np.cos(h)])), q; miss = np.linalg.norm(P[arm] + rot(U, self.bind[el] - self.bind[arm]) + rot(F, self.bind[ha] - self.bind[el]) - w, axis=1).max() * 100
        return f"{'右' if a == 'L' else '左'}腕 のび{far.min():.2f}〜{far.max():.2f} 手首{bend.max():.0f} ひねり{np.degrees(tw).min():.0f}〜{np.degrees(tw).max():.0f} ずれ{miss:.1f}cm"

    def channels(self, t, G, P):
        k = self.k; out = {('Hips', 'translation'): (t, P['Hips'])}
        for c in G: p = self.rig.parent[c]; W = k.qmul(G[c], self.q0); out[c, 'rotation'] = (t, steady(W if p is None else k.qmul(k.qinv(k.qmul(G[p], self.q0)), W)))
        return out


def aim(az, el, ca):
    """左右・上下の向きとかたむき（度）から、銃身と銃の上の向き"""
    az, el, ca = np.radians(az), np.radians(el), np.radians(ca); bore = v3(np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)); up = v3(-np.sin(el) * np.sin(az), np.cos(el), -np.sin(el) * np.cos(az)); return bore, up * np.cos(ca)[:, None] + np.cross(up, bore) * np.sin(ca)[:, None]


def build(rig, S, m):
    k = S.k; qmul, rot = k.qmul, k.rot; bind = S.bind; n = int(round(m.END * FPS)) + 1; t = np.linspace(0, m.END, n)

    def track(rows, s=1.):
        if m.LOOP: R = [(r[0] + c * m.END, *r[1:]) for c in (-1, 0, 1) for r in rows[:-1]]; T = np.arange(-n + 1, 2 * n - 1) / FPS; v = blur(curve([r[0] for r in R], [np.ravel(r[1:]) for r in R], np.clip(T, R[0][0], R[-1][0])), s)[n - 1:2 * n - 1]; v[-1] = v[0]; return v
        return blur(curve([r[0] for r in rows], [np.ravel(r[1:]) for r in rows], t), s)

    def recoil(times):
        out = np.zeros(n)  # 撃った次のコマがいちばん大きく、すぐもどる
        for s in times:
            for c in ((-1, 0, 1) if m.LOOP else (0,)): x = t - s - c * m.END; out += np.where(x >= -1e-6, np.minimum(1, x * FPS) * np.exp(-np.maximum(x - 1 / FPS, 0) / .038), 0)
        return np.minimum(out, 1.2)
    th = track(m.TURN, 1.2)[:, 0]; b = track(m.BODY, 1.2); hd = track(m.HEAD, 1.6); sh = track(m.SHOULDER, 2.); g = track(m.GUNS, .9); go = track(m.GO, 1.2)[:, 0]; G, P, note = {}, {}, []; hip, chest, lean = b[:, 3], b[:, 4], b[:, 5]
    P['Hips'] = S.base['Hips'][0] * [0, 1, 0] + b[:, :3]
    G['Hips'] = qmul(yaw(th + hip), roll(-b[:, 6] * .4)); G['Spine'] = qmul(yaw(th + (hip + chest) / 2), qmul(roll(-b[:, 6] * .7), pitch(lean / 2))); G['Chest'] = qmul(yaw(th + chest), qmul(roll(-b[:, 6]), pitch(lean))); G['Helmet'] = qmul(yaw(th + hd[:, 0]), qmul(roll(hd[:, 1]), pitch(hd[:, 2] + lean * .35)))
    for c, p in (('Spine', 'Hips'), ('Chest', 'Spine'), ('Helmet', 'Chest'), ('ClavicleL', 'Chest'), ('ClavicleR', 'Chest'), ('ArmL', 'ClavicleL'), ('ArmR', 'ClavicleR'), ('ThighL', 'Hips'), ('ThighR', 'Hips')):
        if c.startswith('Clav'): e = -1 if c[-1] == 'L' else 1; G[c] = qmul(G['Chest'], qmul(yaw(-e * sh[:, 1]), roll(e * sh[:, 0])))
        P[c] = P[p] + rot(G[p], bind[c] - bind[p])
    feet(S, G, P, (track(m.RIGHT, 1.), track(m.LEFT, 1.)), th, hip, note); pole = track([(r[0], *unit(np.array(r[1:4])), *unit(np.array(r[4:]))) for r in m.ELBOW], 3)
    for a, q, times, e in (('L', g[:, :6], m.KICK_R, pole[:, :3]), ('R', g[:, 6:], m.KICK_L, pole[:, 3:])):
        kick = recoil(times); bore, top = aim(th + q[:, 3], q[:, 4] + kick * m.POWER[1], q[:, 5]); note.append(S.hand(G, P, a, P['Chest'] + rot(yaw(th), q[:, :3] + [0, .10, 0]) - bore * (kick * m.POWER[0])[:, None], bore, top, rot(yaw(th), e)))
    P['Hips'] = P['Hips'] + v3(0 * go, 0 * go, go); print(f'{m.NAME:10}', ' | '.join(note), f'腰の高さ {P["Hips"][:, 1].min():.2f}〜{P["Hips"][:, 1].max():.2f}'); return S.channels(t, G, P)


def build_run(rig, stance, S):
    """走る。体と足は KAGERO の走りと同じ（秒速 6.2m で足がすべらない）。両手の銃を下げたまま、腕を大きく振る"""
    k = S.k; ready = SimpleNamespace(qmul=k.qmul, qinv=k.qinv, rot=k.rot, GRIP=k.GRIP, BLADE=unit(np.array([-.16, -.56, .81])), LEFT_FINGERS={}); src = run.build(rig, stance, ready); t = src['Hips', 'translation'][0]; n = len(t)
    W = rig.world({c: (v[1] if len(v[1]) == n else np.repeat(v[1][:1], n, 0)) for c, v in src.items()}, n); G = {c: k.qmul(W[c][1], k.qinv(S.q0)) for c, kind in src if kind == 'rotation'}; P = {c: W[c][0].copy() for c in W}; u = 2 * np.pi * t / t[-1]; one = np.ones(n); note = []
    for a, e, ph in (('L', -1, np.pi), ('R', 1, 0.)):  # 右腕は左足と、左腕は右足といっしょに前へ
        s = np.cos(u - .25 + ph); bore, top = aim(e * (8 - 14 * s), -36 + 30 * s, e * -8 * one); hold = P['Chest'] + v3(e * (.300 - .075 * np.maximum(s, 0)), -.265 + .085 * s ** 2 * np.sign(s) + .03, .085 + .215 * s)
        note.append(S.hand(G, P, a, hold, bore, top, np.tile(unit(np.array([e * .55, -.35, -.80])), (n, 1))))
    print('Run       ', ' | '.join(note)); out = S.channels(t, G, P)
    for c, (T, v) in out.items(): v[-1] = v[0] * (1 if c[1] == 'translation' else np.sign(v[0] @ v[-1]))
    return out


def build_all(rig, stance, k):
    S = Twin(rig, stance, k); out = {m.NAME: build(rig, S, m) for m in MOVES}; out['Run'] = build_run(rig, stance, S)
    for i in range(8): a = np.radians(45 * i); out[f'Stride{i}'] = base.stride(rig, S, f'Stride{i}', (float(np.sin(a)), float(np.cos(a))))  # 0 = 前、左回りに 45度ずつ
    return out
