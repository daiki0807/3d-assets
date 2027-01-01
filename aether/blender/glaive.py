"""AETHER の槍（グレイブ）の動き。

体・足・槍の通り道だけを表で決め、腕と足の曲がりは逆算する。座標は 1 = 1m、+Z が正面、-X が本人の右。角度は度で、上から見て左回りが +。
槍は手に固定せず、次の2つを許す。長い槍を、体に当てずになめらかに振るため。
  すべり … 手の中で柄がすべる。払うときは石突きの近くを持って遠くまで届かせ、構えでは中ほどを持つ
  ゆるみ … 手首の曲がりが LIMIT 度をこえる分は、手の中で柄が回る（頭上で回す技は、手をほとんどひねらない）
槍が体や地面に当たるコマは、両手の位置を決める前に槍の向きを少し逃がす。
跳ぶ高さと速さは見ばえ優先で、計測値ではない。"""
from types import SimpleNamespace
import numpy as np
import dash, helmsplit, rise, run, spin
from armor_kit import unit
from slash import FPS, blur, curve, quat, basis, limb, fist, steady

LIMIT = 62
# ---------- 構え（ほかの動きの始まりと終わり） ----------
B0 = (0, -.13, 0, 30, 42, 6, 0); S0 = (10, -20, -10, .467, -.30, 90, .12); R0 = (-.14, .25, 0, 6, 0); L0 = (.15, -.25, 0, 48, 0)
FREE = (.52, -.20, -.10)  # はなした左手の位置（胸から見て 左 上 前）
at = lambda row, z: (row[0], row[1] + z, *row[2:])  # 足を z だけ前へ
fwd = lambda row, z: (*row[:2], row[2] + z, *row[3:])  # 腰を z だけ前へ
upright = lambda rows: [(*r[:6], r[6] * .5, *r[7:]) for r in rows]  # 前かがみを半分に。柄が頭に当たらないように、体を起こして突く
E0 = (-.55, -.80, -.15), (.65, -.65, -.35)  # ひじの張る向き（胸から見て）: 右、左


def move(name, end, **k):
    base = dict(TURN=[(0, 0), (end, 0)], HEAD=[(0, 0), (end, 0)], GRIP=[(0, 1, .45, *FREE), (end, 1, .45, *FREE)], SHOULDER=[(0, 0, 8), (end, 0, 8)], ELBOW=[(0, *E0), (end, *E0)], TIGHT=[(0, 1), (end, 1)], LOOP=False, FLOOR=.04)
    return SimpleNamespace(NAME=name, END=end, **{**base, **k})


#  BODY  : 秒   腰 左右 上下 前後 | ひねり 腰 胸 | 前かがみ 左へのかたむき
#  SWORD : 秒   手の向き 刃先の向き 刃先の上下 | 手の遠さ 高さ（胸の中心から） | 刃の向き（0 = 左回り、90 = 下、180 = 右回り） | すべり（前へ出した長さ m）
#  GRIP  : 秒   左手がにぎる度合い 右手との間かく | はなした左手の位置
#  RIGHT・LEFT : 秒   左右 前後 高さ | 足の向き かかとの上がり
IDLE = move('Idle', 3.2, LOOP=True, BODY=[(0, *B0), (1.6, .012, -.147, .008, 31, 44, 7.5, 0), (3.2, *B0)], HEAD=[(0, 0), (1.3, 2), (3.2, 0)],
    SWORD=[(0, *S0), (1.7, 10, -19, -7, .460, -.292, 90, .12), (3.2, *S0)], RIGHT=[(0, *R0), (3.2, *R0)], LEFT=[(0, *L0), (3.2, *L0)])

# 1. 右上から左下へ払う
SWEEP = move('Sweep', 1.05, HEAD=[(0, 0), (.22, -6), (.44, 8), (1.05, 0)],
    BODY=[(0, *B0), (.12, -.02, -.17, -.03, 0, -6, 4, 0), (.22, -.02, -.20, .02, -14, -34, 4, 2), (.30, 0, -.20, .20, 0, -16, 8, 2), (.36, .01, -.22, .34, 26, 22, 12, 0), (.44, .02, -.26, .46, 44, 56, 14, -2), (.56, .02, -.25, .50, 46, 60, 12, -2), (.75, .01, -.20, .50, 40, 52, 9, 0), (1.05, *fwd(B0, .5))],
    SWORD=[(0, *S0), (.12, -22, -62, 24, .42, -.02, 70, .10), (.22, -38, -112, 34, .40, .12, 30, .10), (.28, -34, -98, 24, .46, .08, 20, .20), (.33, -16, -44, 6, .54, -.04, 20, .36), (.37, 4, 8, -8, .56, -.14, 20, .45), (.41, 22, 54, -18, .53, -.22, 20, .45), (.46, 34, 92, -22, .47, -.26, 20, .42), (.58, 36, 100, -20, .45, -.27, 24, .38), (.72, 28, 78, 36, .47, -.18, 50, .40), (.82, 18, 20, 58, .48, -.16, 80, .40), (.93, 10, -18, 26, .47, -.24, 90, .28), (1.05, *S0)],
    GRIP=[(0, 1, .45, *FREE), (.22, 1, .42, *FREE), (.37, 1, .30, *FREE), (.50, .95, .24, *FREE), (.70, 0, .22, .44, -.16, .12), (.84, 0, .34, .46, -.18, .10), (1.05, 1, .45, *FREE)], SHOULDER=[(0, 0, 8), (.22, 8, 2), (.40, -3, 15), (1.05, 0, 8)],
    RIGHT=[(0, *R0), (.14, -.14, .25, 0, 6, 12), (.24, -.14, .46, .07, 4, -6), (.35, -.14, .75, 0, 6, 0), (1.05, *at(R0, .5))], LEFT=[(0, *L0), (.16, *L0), (.38, .15, -.25, 0, 48, 30), (.52, .15, -.20, .02, 46, 34), (.68, .15, .10, .05, 46, 12), (.80, .15, .25, 0, 48, 0), (1.05, *at(L0, .5))])

# 2. 刃を返して、左下から右上へ払いもどす
RETURN = move('Return', 1.05, HEAD=[(0, 8), (.14, 8), (.40, -8), (1.05, 0)],
    BODY=[(0, .02, -.25, 0, 46, 60, 12, -2), (.12, .03, -.27, -.01, 50, 70, 12, -4), (.20, .02, -.25, .06, 40, 54, 10, -2), (.27, 0, -.22, .22, 10, 12, 8, 0), (.33, -.01, -.20, .36, -16, -22, 6, 2), (.41, -.01, -.21, .44, -28, -44, 4, 3), (.55, -.01, -.20, .45, -28, -46, 4, 2), (.75, 0, -.17, .45, 0, -4, 5, 0), (1.05, *fwd(B0, .45))],
    SWORD=[(0, 36, 100, -22, .45, -.27, 24, .38), (.12, 42, 118, -18, .42, -.26, 150, .26), (.19, 36, 104, -13, .47, -.22, 186, .28), (.25, 18, 54, -4, .54, -.15, 194, .42), (.30, -4, -6, 6, .56, -.07, 196, .46), (.35, -26, -60, 16, .53, .02, 196, .44), (.41, -40, -98, 24, .47, .06, 194, .38), (.55, -42, -106, 24, .45, .06, 188, .30), (.76, -20, -60, 8, .43, -.14, 120, .20), (1.05, *S0)],
    GRIP=[(0, 0, .22, .44, -.16, .12), (.14, 0, .24, .46, -.14, .10), (.30, .3, .32, .50, -.14, .0), (.43, 1, .40, *FREE), (.60, 1, .42, *FREE), (1.05, 1, .45, *FREE)], SHOULDER=[(0, -3, 15), (.20, 0, 12), (.42, 4, 2), (1.05, 0, 8)],
    RIGHT=[(0, *R0), (.12, -.14, .25, 0, 6, 10), (.20, -.14, .46, .06, 2, -5), (.29, -.14, .70, 0, 4, 0), (1.05, *at(R0, .45))], LEFT=[(0, .15, -.60, 0, 46, 30), (.10, .15, -.45, .05, 46, 20), (.20, .15, -.22, 0, 48, 4), (.40, .15, -.22, 0, 48, 24), (.56, .15, -.02, .05, 48, 14), (.70, .15, .20, 0, 48, 0), (1.05, *at(L0, .45))])

# 3. 石突きの近くを持ち、ふみこみながら左へ1回転してなぎ払う（体と足は KAGERO の回転斬りと同じ）
WHIRL = move('Whirl', 1.30, TURN=spin.TURN, BODY=spin.BODY, HEAD=spin.HEAD, RIGHT=spin.RIGHT, LEFT=spin.LEFT,
    SWORD=[(0, -40, -98, 22, .46, .04, 40, .34), (.10, -56, -104, 4, .42, -.08, 10, .30), (.18, -62, -112, -8, .42, -.18, 5, .30), (.235, -54, -104, -10, .46, -.18, 3, .38), (.30, -36, -74, -8, .52, -.16, 0, .46), (.37, -12, -28, -5, .56, -.14, 0, .50), (.47, 10, 18, -2, .57, -.10, 0, .50), (.56, 30, 62, 3, .56, -.05, 0, .50), (.63, 42, 90, 8, .53, -.01, 0, .48), (.74, 40, 84, 7, .51, -.03, 4, .42), (.92, 36, 78, 6, .49, -.06, 20, .36), (1.06, 22, 50, 52, .48, -.08, 50, .42), (1.17, 4, -26, 40, .46, -.14, 80, .36), (1.30, -6, -40, 4, .42, -.24, 90, .14)],
    GRIP=[(0, 1, .40, *FREE), (.30, 1, .34, *FREE), (.40, .8, .28, .56, -.14, .10), (.52, 0, .28, .62, -.06, -.04), (.66, 0, .28, .58, -.08, -.20), (1.00, 0, .30, .52, -.18, -.10), (1.30, .6, .36, .44, -.24, .10)], SHOULDER=[(0, 0, 8), (.18, 2, 4), (.37, -3, 15), (.60, -4, 15), (1.30, 0, 8)])

# 走りこんで突く。槍を引いて、飛びこみながら一気に突き出す（進み方と足は KAGERO の突進斬りと同じ）
_twist = np.array([(0, 28, 38, 10), (.12, 18, 26, 17), (.20, 22, 32, 26), (.32, 44, 62, 29), (.47, 50, 70, 15), (.82, 46, 62, 12), (1.20, 30, 42, 6)])
LUNGE = move('Lunge', 1.20, ELBOW=[(0, (-.55, -.30, -.80), E0[1]), (.18, (-.55, -.30, -.80), E0[1]), (.34, *E0), (.84, *E0), (1.20, *E0)], BODY=[(t, x, y, z, *(np.interp(t, _twist[:, 0], _twist[:, i]) for i in (1, 2, 3)), 0) for t, x, y, z, *_ in dash.BODY], RIGHT=dash.RIGHT, LEFT=dash.LEFT,
    SWORD=[(0, -34, -10, -4, .38, -.22, 90, .06), (.08, -40, -10, 0, .36, -.18, 90, .02), (.14, -40, -8, 0, .34, -.14, 90, 0), (.21, -32, -4, -2, .46, -.12, 90, .18), (.28, -25, -2, -2, .60, -.08, 90, .42), (.34, -22, 0, -1, .68, -.05, 90, .50), (.56, -22, 0, 0, .67, -.05, 90, .50), (.80, -22, 2, 6, .56, -.10, 90, .44), (.98, -4, -14, 48, .46, -.16, 90, .34), (1.20, *S0)],
    GRIP=[(0, 0, .45, .40, -.16, .22), (.14, 0, .42, .36, -.10, .34), (.24, 0, .4, .50, -.10, .10), (.36, 0, .32, .56, -.10, -.20), (.82, 0, .34, .54, -.16, -.12), (1.02, .3, .40, *FREE), (1.20, 1, .45, *FREE)], SHOULDER=[(0, 0, 8), (.14, 0, 2), (.34, 0, 20), (.80, 0, 16), (1.20, 0, 8)])

# 跳びながら下から上へ斬り上げる。刃は右の外側から回して、地面に当てない（体と足は KAGERO の打ち上げ斬りと同じ）
_k = rise.RISE
VAULT = move('Vault', 1.60, TURN=_k.TURN, BODY=_k.BODY, HEAD=_k.HEAD, RIGHT=_k.RIGHT, LEFT=_k.LEFT,
    SWORD=[(0, -22, -58, -4, .38, -.24, 90, .12), (.08, -48, -84, -12, .42, -.26, 40, .14), (.15, -64, -122, -16, .42, -.24, 20, .20), (.205, -58, -110, -16, .45, -.24, 10, .28), (.245, -40, -72, -14, .50, -.24, -10, .36), (.28, -18, -30, -2, .55, -.16, -40, .42), (.315, -2, -6, 26, .56, .04, -80, .44), (.36, 6, 4, 62, .49, .30, -90, .40), (.42, 8, 6, 90, .42, .46, -90, .30), (.52, 6, 4, 102, .38, .50, -90, .20), (.68, 4, 0, 94, .36, .48, -80, .12), (.84, -4, -24, 62, .40, .24, 0, .10), (1.00, -14, -52, 20, .40, -.04, 84, .12), (1.16, -22, -58, -4, .38, -.22, 90, .12), (1.60, -22, -56, -4, .38, -.24, 90, .12)],
    GRIP=[(0, 1, .42, *FREE), (.20, 1, .38, *FREE), (.30, .8, .32, .56, -.10, .10), (.42, 0, .30, .60, -.14, -.12), (.70, 0, .34, .62, -.02, -.10), (1.02, 1, .42, *FREE), (1.60, 1, .45, *FREE)], SHOULDER=[(0, 0, 8), (.16, 0, 8), (.30, 4, 14), (.44, 20, 6), (.66, 18, 4), (.90, 6, 8), (1.60, 0, 8)])

# 空中で1回転して払い、槍を下へ向けて落ち、地面を突く（体と足は KAGERO の空中斬りと同じ）
_k = rise.AIR
DIVE = move('Dive', 1.30, FLOOR=-.24, TURN=_k.TURN, BODY=upright(_k.BODY), HEAD=_k.HEAD, RIGHT=_k.RIGHT, LEFT=_k.LEFT,
    SWORD=[(0, 4, 2, 90, .36, .44, -60, .15), (.06, -46, -76, 24, .42, .06, 0, .25), (.11, -54, -96, 2, .46, -.06, 0, .36), (.17, -22, -44, -6, .55, -.10, 0, .46), (.23, 8, 14, -4, .57, -.08, 0, .50), (.29, 22, 46, 0, .54, .06, 10, .40), (.35, 12, 40, -34, .46, .30, 50, .20), (.41, -4, 20, -62, .44, .31, 90, .05), (.47, -10, 0, -80, .44, .31, 90, .0), (.55, -10, 0, -82, .46, .24, 90, .0), (.60, -10, 0, -79, .52, .05, 90, .02), (.63, -10, 0, -77, .54, -.03, 90, .02), (.94, -10, 0, -77, .53, -.03, 90, .02), (1.12, -14, -52, -44, .46, -.14, 90, .10), (1.30, -22, -58, -6, .38, -.24, 90, .12)],
    GRIP=[(0, 0, .30, .62, .04, -.06), (.28, 0, .30, .62, .0, .06), (.44, 1, .13, .5, .2, .2), (.96, 1, .17, *FREE), (1.30, 1, .45, *FREE)], SHOULDER=[(0, 12, 4), (.14, 0, 8), (.24, -3, 15), (.40, 18, 6), (.52, 8, 12), (.63, -2, 15), (.94, -2, 14), (1.30, 0, 8)])

# 必殺: 頭上で槍を2回転させて力をため、高く跳び、槍ごと落ちて地面を突く（体と足は KAGERO の兜割りと同じ。IMPACT 秒に着地）
IMPACT = 1.50
SKYFALL = move('Skyfall', 2.50, FLOOR=-.26, TURN=helmsplit.TURN, BODY=upright(helmsplit.BODY), HEAD=helmsplit.HEAD, RIGHT=helmsplit.RIGHT, LEFT=helmsplit.LEFT, TIGHT=[(0, 1), (.10, 1), (.20, 0), (.86, 0), (1.00, 1), (2.5, 1)],
    SWORD=[(0, -22, -58, -6, .38, -.24, 90, .12), (.12, -28, -70, 14, .36, .22, 50, .04), (.24, -20, 40, 10, .20, .57, 0, 0), (.44, -20, 300, 6, .18, .60, 0, 0), (.64, -20, 560, 6, .18, .60, 0, 0), (.82, -12, 706, 4, .22, .57, 40, 0), (.94, -4, 722, -8, .32, .48, 90, 0), (1.08, -8, 720, -46, .42, .31, 90, 0), (1.25, -10, 720, -76, .44, .31, 90, 0), (1.38, -10, 720, -82, .46, .27, 90, 0), (1.46, -10, 720, -79, .53, .10, 90, .02), (1.515, -10, 720, -77, .55, -.03, 90, .02), (2.04, -10, 720, -77, .54, -.03, 90, .02), (2.26, -14, 668, -44, .46, -.14, 90, .10), (2.50, -22, 662, -6, .38, -.24, 90, .12)],
    GRIP=[(0, 1, .45, *FREE), (.14, 0, .40, .54, -.06, .20), (.30, 0, .40, .60, .0, .14), (.82, 0, .34, .56, .04, .20), (1.02, 1, .13, .5, .1, .2), (2.06, 1, .17, *FREE), (2.50, 1, .45, *FREE)], SHOULDER=[(0, 0, 8), (.24, 18, 4), (.82, 18, 4), (1.25, 20, 6), (1.40, 8, 12), (1.50, -2, 15), (2.00, -2, 14), (2.50, 0, 8)])

# 回避: 低く沈んで、地面をすべるように抜ける（進むのはゲーム側）
EVADE = move('Evade', .50, HEAD=[(0, 0), (.50, 0)], BODY=[(0, 0, -.18, 0, 32, 46, 14, 0), (.09, 0, -.37, .02, 42, 60, 27, 0), (.28, 0, -.38, .03, 42, 60, 27, 0), (.50, 0, -.17, 0, 31, 44, 10, 0)],
    SWORD=[(0, *S0), (.10, 20, -24, -4, .40, -.24, 90, .06), (.28, 20, -24, -4, .40, -.24, 90, .06), (.50, *S0)], RIGHT=[(0, -.14, .30, .02, 6, 0), (.09, -.15, .44, .02, 4, -4), (.28, -.15, .44, .01, 4, -3), (.50, *R0)], LEFT=[(0, .15, -.32, .02, 44, 24), (.09, .16, -.56, .01, 40, 42), (.28, .16, -.56, .01, 40, 42), (.50, .15, -.26, 0, 48, 6)])

MOVES = (IDLE, SWEEP, RETURN, WHIRL, LUNGE, VAULT, DIVE, SKYFALL, EVADE)


class Solver:
    def __init__(self, rig, stance, k):
        self.rig, self.k = rig, k; q0 = rig.bind['Hips'][1][0]; self.q0 = q0; W = rig.world({c: v[1][:1] for c, v in stance.items()}, 1)
        self.base = {b: (p[0], k.qmul(q[0], k.qinv(q0))) for b, (p, q) in W.items()}; self.bind = {b: rig.bind[b][0][0] for b in rig.names}  # 向きは「もとの形からの回転」
        self.e0 = unit(np.array([0, -1., 0]) - k.BLADE * -k.BLADE[1]); self.grip0 = basis(k.BLADE[None], self.e0[None])[0]; self.axis, self.curl = fist(k)

    def avoid(self, hold, blade, slide, P, floor, loop):
        """槍が体や地面に当たるコマの、逃がす回転。前後のコマとなめらかにつながる組み合わせを選ぶ"""
        k, n = self.k, len(hold); s = np.r_[np.linspace(k.BUTT, -.10, 12), np.linspace(.12, k.TIP, 16)]; out_ = np.where(s < 0, .03, floor)
        a = unit(np.cross(blade, np.where(np.abs(blade[:, 1:2]) > .8, [[0., 0, 1]], [[0, 1., 0]]))); b = np.cross(blade, a); ang = np.radians([0] + [g for g in range(4, 61, 4) for _ in range(12)]); az = np.r_[0, np.tile(np.arange(12) * np.pi / 6, 15)]
        side = np.cos(az)[None, :, None] * a[:, None] + np.sin(az)[None, :, None] * b[:, None]; D = np.cos(ang)[None, :, None] * blade[:, None] + np.sin(ang)[None, :, None] * side; pts = hold[:, None, None] + (s[None, None, :] + slide[:, None, None])[..., None] * D[:, :, None]
        near = (np.abs(s[None] + slide[:, None]) < .12)[:, None, :]; bad = np.where(near, 0, np.maximum(out_ - pts[..., 1], 0)).sum(-1); self.log = [('床', bad[:, 0] > 0)]; top = P['Helmet'] + (P['Helmet'] - P['Chest']) * .45
        for what, p, q, r in (('右もも', P['ThighL'], P['ShinL'], .105), ('左もも', P['ThighR'], P['ShinR'], .105), ('右すね', P['ShinL'], P['BootL'], .085), ('左すね', P['ShinR'], P['BootR'], .085), ('腹', P['Hips'], P['Chest'], .160), ('胸', P['Chest'], P['Helmet'], .165), ('頭', P['Helmet'], top, .13)):
            A, e = p[:, None, None], (q - p)[:, None, None]; u = np.clip(((pts - A) * e).sum(-1) / (e * e).sum(-1), 0, 1); hit = np.where(near, 0, np.maximum(r - np.linalg.norm(pts - A - u[..., None] * e, axis=-1), 0)).sum(-1); bad += hit; self.log.append((what, hit[:, 0] > 0))
        cost = ang[None] ** 2 * .4 + bad * 40; flat = np.c_[np.cos(az) * ang, np.sin(az) * ang]; step = ((flat[:, None] - flat[None]) ** 2).sum(-1) * 30; reps = 3 if loop else 1; seq = np.concatenate([np.arange(n - 1)] * reps + [[n - 1]]); best, link = cost[seq[0]], []
        for f in seq[1:]: c = best[:, None] + step; i = c.argmin(0); link.append(i); best = c[i, np.arange(len(ang))] + cost[f]
        path = [int(best.argmin())]
        for i in link[::-1]: path.append(int(i[path[-1]]))
        v = blur(flat[path[::-1]], 3.); v = v[(n - 1) * (reps // 2):][:n]; g = np.linalg.norm(v, axis=1, keepdims=True); d = np.cos(g) * blade + np.sin(g) * (v[:, :1] * a + v[:, 1:] * b) / np.maximum(g, 1e-9)
        return unit(d), int((bad[:, 0] > 0).sum()), np.degrees(g.max())

    def arm(self, G, P, a, hold, blade, pole, tight, soft=1.2):
        """手が hold で柄（向き blade）をにぎるように、腕と手を決める。実際ににぎった位置を返す"""
        k = self.k; qmul, qinv, rot = k.qmul, k.qinv, k.rot; m = np.array([1, 1, 1.]) if a == 'L' else np.array([-1, 1, 1.]); arm_, el, ha = 'Arm' + a, 'Elbow' + a, 'Hand' + a; n = len(hold); g = k.GRIP * m - self.bind[ha]; ax0 = k.BLADE * m
        rel = qmul(qinv(self.base[el][1]), self.base['HandR'][1] * ([1, -1, -1, 1] if a == 'L' else 1)) if a == 'L' else qmul(qinv(self.base[el][1]), self.base[ha][1]); q = np.tile([0, 0, 0, 1.], (n, 1)); one = np.array([0, 0, 0, 1.])
        for i in range(14):
            w = hold - rot(q, g) if i else hold - unit(hold - P[arm_]) * .09; U, Fq, far = limb(P[arm_], w, pole, .295, .258, False); nat = qmul(Fq, rel); al = k.align(rot(nat, ax0), blade); al = al * np.where(al[:, 3:] < 0, -1, 1)
            half = np.arccos(np.clip(al[:, 3:], -1, 1)); far = np.clip((np.radians(82) - half) / np.radians(30), 0, 1); use = np.minimum(1, np.radians(LIMIT) / 2 / np.maximum(half, 1e-6)) * tight * far * far * (3 - 2 * far);  # 柄が逆さを向くときは、ひねらずに手の中で回す
            part = np.concatenate([unit(al[:, :3] + 1e-12) * np.sin(half * use), np.cos(half * use)], 1); new = qmul(part, nat)
            q = new if i == 0 else unit(q + (new * np.where((new * q).sum(1, keepdims=True) < 0, -1, 1) - q) * .5)
        q = unit(blur(steady(q), soft)); w = hold - rot(q, g); U, Fq, far = limb(P[arm_], w, pole, .295, .258, False); rel = steady(qmul(qinv(Fq), q)); tw = 2 * np.unwrap(np.arctan2(rel[:, 1], rel[:, 3])); tw -= 2 * np.pi * np.round(np.median(tw) / 2 / np.pi); tw = blur(tw[:, None], 2) * .65 / 2
        bend = np.degrees(2 * np.arccos(np.clip(np.hypot(rel[:, 3], rel[:, 1]), 0, 1))); G[arm_], G[el], G[ha] = steady(U), steady(qmul(Fq, np.c_[0 * tw, np.sin(tw), 0 * tw, np.cos(tw)])), q
        P[el] = P[arm_] + rot(U, self.bind[el] - self.bind[arm_]); P[ha] = P[el] + rot(Fq, self.bind[ha] - self.bind[el]); return P[ha] + rot(q, g), f"{'右' if a == 'L' else '左'}腕 のび{far.max():.2f} 手首{bend.max():.0f}"

    def glaive(self, G, P, blade, edge, slide):
        G['Glaive'] = steady(quat(basis(blade, edge) @ self.grip0.T)); self.slid = self.rig.t['Glaive'] + self.k.rot(self.k.qinv(self.k.qmul(G['HandL'], self.q0)), blade * slide[:, None])

    def channels(self, t, G, P, fingers):
        k = self.k; qmul, qinv = k.qmul, k.qinv; out = {('Hips', 'translation'): (t, P['Hips']), ('Glaive', 'translation'): (t, self.slid)}
        for c in G: p = self.rig.parent[c]; W = qmul(G[c], self.q0); out[c, 'rotation'] = (t, steady(W if p is None else qmul(qinv(qmul(G[p], self.q0)), W)))
        for c, a in self.curl.items(): h = a * fingers / 2; q = np.c_[np.sin(h)[:, None] * self.axis, np.cos(h)]; out[c, 'rotation'] = (t, steady(qmul(qmul(qinv(self.q0), q), self.q0)))
        return out


def build(rig, stance, k, m):
    qmul, rot = k.qmul, k.rot; S = Solver(rig, stance, k); base, bind = S.base, S.bind; n = int(round(m.END * FPS)) + 1; t = np.linspace(0, m.END, n); z = np.zeros(n); v3 = lambda *a: np.stack(a, 1)

    def track(rows, s=1.):
        if m.LOOP: R = [(r[0] + c * m.END, *r[1:]) for c in (-1, 0, 1) for r in rows[:-1]]; T = np.arange(-n + 1, 2 * n - 1) / FPS; v = blur(curve([r[0] for r in R], [np.ravel(r[1:]) for r in R], np.clip(T, R[0][0], R[-1][0])), s)[n - 1:2 * n - 1]; v[-1] = v[0]; return v
        return blur(curve([r[0] for r in rows], [np.ravel(r[1:]) for r in rows], t), s)
    turn = lambda axis, a: np.concatenate([np.sin(np.radians(a) / 2)[:, None] * axis, np.cos(np.radians(a) / 2)[:, None]], 1); yaw, pitch, roll = (lambda a, x=np.array(x, float): turn(x, a) for x in ((0, 1, 0), (1, 0, 0), (0, 0, 1)))
    th = track(m.TURN, 1.2)[:, 0]; b = track(m.BODY, 1.6); sh = track(m.SHOULDER, 2.); hip, chest = th + b[:, 3], th + b[:, 4]; G, P, note = {}, {}, []
    # 体
    P['Hips'] = base['Hips'][0] * [0, 1, 0] + b[:, :3]; G['Hips'] = qmul(yaw(hip), roll(-b[:, 6] * .4)); G['Spine'] = qmul(yaw((hip + chest) / 2), qmul(roll(-b[:, 6] * .7), pitch(b[:, 5] / 2))); G['Chest'] = qmul(yaw(chest), qmul(roll(-b[:, 6]), pitch(b[:, 5])))
    G['Helmet'] = qmul(yaw(track(m.HEAD, 1.4)[:, 0]), pitch(b[:, 5] * .45))
    for c, p in (('Spine', 'Hips'), ('Chest', 'Spine'), ('Helmet', 'Chest'), ('ClavicleL', 'Chest'), ('ClavicleR', 'Chest'), ('ArmL', 'ClavicleL'), ('ArmR', 'ClavicleR'), ('ThighL', 'Hips'), ('ThighR', 'Hips')):
        if c.startswith('Clav'): e = -1 if c[-1] == 'L' else 1; G[c] = qmul(G['Chest'], qmul(yaw(-e * sh[:, 1]), roll(e * sh[:, 0])))
        P[c] = P[p] + rot(G[p], bind[c] - bind[p])
    # 足
    for a, rows in (('L', m.RIGHT), ('R', m.LEFT)):
        f = track(rows, 1.); foot = v3(f[:, 0], base['Boot' + a][0][1] + np.maximum(f[:, 2], 0) + .10 * np.sin(np.radians(np.maximum(f[:, 4], 0))), f[:, 1]); kn = yaw(f[:, 3] * .6 + hip * .4)
        G['Thigh' + a], G['Shin' + a], x = limb(P['Thigh' + a], foot, rot(kn, unit(np.array([.22 * (-1 if a == 'L' else 1), 0, 1.]))), .44, .44, True); P['Shin' + a] = P['Thigh' + a] + rot(G['Thigh' + a], bind['Shin' + a] - bind['Thigh' + a]); P['Boot' + a] = foot
        flat = unit(base['Boot' + a][1] * [1, 0, 1, 1]); G['Boot' + a] = qmul(yaw(f[:, 3]), qmul(flat, pitch(f[:, 4]))); note.append(f"{'右' if a == 'L' else '左'}足 のび{x.max():.2f}")
    # 槍
    s = track(m.SWORD, 1.1); ha, az, el, ro = (np.radians(x) for x in (th + s[:, 0], th + s[:, 1], s[:, 2], s[:, 5])); slide = s[:, 6]
    blade = v3(np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)); along = v3(np.cos(az), z, -np.sin(az)); up = v3(-np.sin(el) * np.sin(az), np.cos(el), -np.sin(el) * np.cos(az)); edge = np.cos(ro)[:, None] * along - np.sin(ro)[:, None] * up
    hold = P['Chest'] + [0, .150, 0] + v3(np.sin(ha) * s[:, 3], s[:, 4], np.cos(ha) * s[:, 3]); new, hit, fix = S.avoid(hold, blade, slide, P, m.FLOOR, m.LOOP); edge = rot(k.align(blade, new), edge); blade = new
    pole = track([(r[0], unit(np.array(r[1])), unit(np.array(r[2]))) for r in m.ELBOW], 3); real, x = S.arm(G, P, 'L', hold, blade, rot(yaw(chest), pole[:, :3]), track(m.TIGHT, 2.)[:, :1]); note.append(x); miss = np.linalg.norm(real - hold, axis=1)
    g = track(m.GRIP, 2.); w = np.clip(g[:, :1], 0, 1); pole[:, 3:] = pole[:, 3:] * w + unit(np.array([.1, -.45, -.9])) * (1 - w); free = P['Chest'] + [0, .05, 0] + rot(yaw(chest), g[:, 2:]); _, x = S.arm(G, P, 'R', free * (1 - w) + (real - blade * g[:, 1:2]) * w, blade, rot(yaw(chest), pole[:, 3:]), w, 1.6); note.append(x)
    S.glaive(G, P, blade, edge, slide); tip = real + blade * (k.TIP + slide)[:, None]; v = lambda x: np.linalg.norm(np.gradient(x, 1 / FPS, axis=0), axis=1); hinge = max(np.degrees(2 * np.arccos(np.clip(np.abs((G[c][1:] * G[c][:-1]).sum(1)), 0, 1))).max() for c in ('ArmL', 'ArmR', 'HandL', 'HandR'))
    print(f"{m.NAME:8} 当たるコマ{hit:3}/{n} 逃がし{fix:3.0f}度 | 手のとどかない長さ 最大{miss.max() * 100:.0f}cm@{t[miss.argmax()]:.2f} | 刃先 最高{v(tip).max():.0f}m/s 最低{tip[:, 1].min():.2f}m | 腕の1コマの回転 最大{hinge:.0f}度 | " + ' '.join(note) + ''.join(f' [{w} {t[h][0]:.2f}-{t[h][-1]:.2f}]' for w, h in S.log if h.any()) + f' 胸の向き {chest[0]:.0f}→{chest[-1]:.0f}')
    return S.channels(t, G, P, .30 + .70 * w[:, 0])


def build_run(rig, stance, k):
    """走る。体と足は KAGERO の走りと同じ（秒速 6.2m で足がすべらない）。槍は右の腰で、刃先を前へ向けて持つ"""
    ready = SimpleNamespace(qmul=k.qmul, qinv=k.qinv, rot=k.rot, GRIP=np.array([-k.ARM_X + .035, .838, .008]), BLADE=unit(np.array([-.16, -.56, .81])), LEFT_FINGERS={}); src = run.build(rig, stance, ready); S = Solver(rig, stance, k)
    t = src['Hips', 'translation'][0]; n = len(t); W = rig.world({c: v[1] for c, v in src.items()} , n) if False else rig.world({c: (v[1] if len(v[1]) == n else np.repeat(v[1][:1], n, 0)) for c, v in src.items()}, n)
    G = {c: k.qmul(W[c][1], k.qinv(S.q0)) for c, kind in src if kind == 'rotation'}; P = {c: W[c][0].copy() for c in W}; u = 2 * np.pi * t / t[-1]; one = np.ones(n); v3 = lambda *a: np.stack([x * one for x in a], 1)
    az, el = np.radians(-9 + 3 * np.cos(u - .3)), np.radians(-3 + 2.5 * np.cos(2 * u - 2.)); blade = v3(np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)); up = v3(-np.sin(el) * np.sin(az), np.cos(el), -np.sin(el) * np.cos(az))
    hold = P['Chest'] + v3(-.335 + .012 * np.cos(u), -.335 + .016 * np.cos(2 * u - 2.2), .07 + .045 * np.cos(u - .2)); slide = .06 * one; new, hit, fix = S.avoid(hold, blade, slide, P, .04, True); edge = k.rot(k.align(blade, new), -up)
    real, x = S.arm(G, P, 'L', hold, new, np.tile(unit(np.array([-.55, -.10, -.80])), (n, 1)), one[:, None]); S.glaive(G, P, new, edge, slide); print(f'Run      当たるコマ{hit:3}/{n} 逃がし{fix:3.0f}度 | 手のとどかない長さ {np.linalg.norm(real - hold, axis=1).max() * 100:.0f}cm | {x}')
    out = S.channels(t, G, P, .55 * one)
    for c, (T, v) in out.items(): v[-1] = v[0]
    return out


def build_all(rig, stance, k):
    return {**{m.NAME: build(rig, stance, k, m) for m in MOVES}, 'Run': build_run(rig, stance, k)}
