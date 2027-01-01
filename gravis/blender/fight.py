"""GRAVIS の戦う動き。武器を持たない格闘。動きだけを gravis/Fight.glb に書き出す（形は入れない。Gravis.glb は変えない）。
  blender -b --factory-startup --python gravis/blender/fight.py

体・足・両手の通り道だけを表で決め、腕と足の曲がりは逆算する。座標は 1 = 1m、+Z が正面、-X が本人の右。角度は度で、上から見て左回りが +。
骨の名前の R は +X 側（本人の左手）。走り・突進・打ち上げ・空中・必殺の体と足は KAGERO の動きをもとにしている。跳ぶ高さと速さは見ばえ優先で、計測値ではない。"""
import json, struct, sys
from pathlib import Path
from types import SimpleNamespace
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'kagero' / 'blender')]
import numpy as np
from armor_kit import unit
from rig import Source, qmul, qinv, rot, align
from slash import FPS, blur, curve, limb, steady
import dash, helmsplit, rise, run

OUT = HERE.parent / 'Fight.glb'
WIND = {'Run': 6.2, 'Evade': 8., 'Idle': .8}  # その場で動く動作の、前から受ける風 m/s
LOOPS = ('Idle', 'Run')
# ---------- 構え（ほかの動きの始まりと終わり） ----------
B0 = (0, -.15, 0, -22, -28, 8, 0); R0 = (-.17, -.22, 0, -20, 6); L0 = (.17, .22, 0, 8, 0)
GR, GL = (-.13, .10, .27), (.10, .15, .38)  # 両手の構え
ER, EL = (-.50, -.80, -.10), (.50, -.80, -.10)  # ひじの張る向き: 右、左
at = lambda row, z: (row[0], row[1] + z, *row[2:])
fwd = lambda row, z: (*row[:2], row[2] + z, *row[3:])


def deep(rows, a, b, c, d):
    """地面をたたくあいだ（a〜b で入り、c〜d で抜ける）、腰を落として体を深く倒す"""
    k = lambda t: np.interp(t, (a, b, c, d), (0, 1, 1, 0)); return [(t, x, y - .05 * k(t), z, h, s, p + 20 * k(t), r) for t, x, y, z, h, s, p, r in rows]


def twist(rows, table):
    t = np.array(table, float); return [(r[0], *r[1:4], *(np.interp(r[0], t[:, 0], t[:, i]) for i in (1, 2, 3)), 0) for r in rows]


def move(name, end, **k):
    base = dict(TURN=[(0, 0), (end, 0)], HEAD=[(0, 0), (end, 0)], SHOULDER=[(0, 2, 6, 2, 6), (end, 2, 6, 2, 6)], ELBOW=[(0, *ER, *EL), (end, *ER, *EL)], FIST=[(0, 1, 1), (end, 1, 1)])
    return SimpleNamespace(NAME=name, END=end, **{**base, **k})


#  BODY  : 秒   腰 左右 上下 前後 | ひねり 腰 胸 | 前かがみ 左へのかたむき
#  RH・LH : 秒   右手・左手の位置（胸の骨から）: 左 上 前
#  SHOULDER : 秒  右肩の上がり 前への伸び | 左肩
#  FIST  : 秒   右手・左手のにぎり（1 = こぶし、0 = 開く）
#  RIGHT・LEFT : 秒   左右 前後 高さ | 足の向き かかとの上がり
IDLE = move('Idle', 2.4, BODY=[(0, *B0), (.6, .006, -.166, .004, -22, -29, 8.6, 0), (1.2, 0, -.15, .008, -21, -27, 8, 0), (1.8, -.006, -.166, .004, -22, -29, 8.6, 0), (2.4, *B0)],
    RH=[(0, *GR), (.7, -.135, .088, .262), (1.3, -.125, .104, .276), (1.9, -.135, .09, .266), (2.4, *GR)], LH=[(0, *GL), (.5, .104, .14, .386), (1.1, .096, .156, .374), (1.7, .104, .138, .388), (2.4, *GL)], RIGHT=[(0, *R0), (2.4, *R0)], LEFT=[(0, *L0), (2.4, *L0)])

# 1. ふみこんで右ストレート
STRAIGHT = move('Straight', .84, BODY=[(0, *B0), (.07, -.01, -.18, -.03, -34, -48, 7, 0), (.13, 0, -.19, .08, -24, -30, 11, 0), (.19, 0, -.20, .28, 14, 26, 15, 0), (.25, .01, -.215, .39, 28, 52, 17, 0), (.36, .01, -.21, .41, 30, 54, 16, 0), (.58, 0, -.18, .41, 2, 6, 11, 0), (.84, *fwd(B0, .40))],
    RH=[(0, *GR), (.07, -.25, .05, .06), (.13, -.24, .12, .18), (.18, -.13, .20, .54), (.225, -.02, .22, .80), (.34, -.01, .22, .80), (.46, -.10, .15, .48), (.62, -.16, .10, .30), (.84, *GR)], LH=[(0, *GL), (.08, .08, .18, .42), (.20, .20, .08, .18), (.36, .24, .05, .06), (.58, .14, .13, .28), (.84, *GL)],
    SHOULDER=[(0, 2, 6, 2, 6), (.07, 0, 0, 2, 12), (.24, 3, 22, 0, 0), (.36, 3, 20, 0, 0), (.84, 2, 6, 2, 6)], ELBOW=[(0, *ER, *EL), (.15, -.75, -.55, -.30, *EL), (.26, -.75, -.55, .0, .55, -.60, -.55), (.40, -.75, -.60, .0, .55, -.60, -.55), (.84, *ER, *EL)],
    RIGHT=[(0, *R0), (.12, -.17, -.22, 0, -12, 16), (.24, -.17, -.17, 0, -4, 38), (.38, -.17, -.08, .01, -6, 34), (.50, -.17, .10, .04, -14, 14), (.62, -.17, .18, 0, -20, 6), (.84, *at(R0, .40))], LEFT=[(0, *L0), (.06, .17, .26, .04, 8, -4), (.12, .17, .50, .05, 7, -6), (.18, .17, .64, 0, 6, 0), (.84, *at(L0, .40))])

# 2. 右ストレートの終わりから、体を返して左フック
HOOK = move('Hook', .88, BODY=[(0, .01, -.21, 0, 30, 54, 16, 0), (.07, .03, -.24, .02, 36, 66, 15, -3), (.13, .02, -.23, .11, 18, 32, 13, 0), (.18, .0, -.21, .20, -10, -12, 11, 2), (.235, -.01, -.20, .26, -28, -48, 10, 4), (.34, -.01, -.20, .29, -34, -58, 9, 4), (.58, 0, -.175, .30, -28, -40, 8, 2), (.88, *fwd(B0, .30))],
    RH=[(0, -.01, .22, .80), (.07, -.05, .18, .56), (.16, -.20, .11, .24), (.34, -.24, .06, .02), (.58, -.18, .09, .18), (.88, *GR)], LH=[(0, .24, .05, .06), (.07, .44, .08, -.10), (.12, .56, .18, .12), (.165, .46, .23, .42), (.21, .18, .24, .62), (.26, -.12, .22, .58), (.34, -.24, .18, .44), (.44, -.18, .16, .40), (.62, .04, .15, .38), (.88, *GL)],
    SHOULDER=[(0, 3, 20, 0, 0), (.08, 2, 8, 4, -4), (.21, 0, 0, 8, 20), (.34, 0, 0, 6, 20), (.88, 2, 6, 2, 6)], ELBOW=[(0, -.75, -.60, .0, .55, -.60, -.55), (.09, *ER, .88, -.10, -.35), (.20, *ER, .92, .10, .15), (.34, *ER, .90, .05, .25), (.60, *ER, .70, -.60, .10), (.88, *ER, *EL)],
    RIGHT=[(0, -.17, -.49, 0, -6, 34), (.10, -.17, -.49, 0, -8, 30), (.20, -.17, -.34, .05, -14, 24), (.30, -.17, -.02, .03, -20, 8), (.38, -.17, .06, 0, -22, 4), (.88, *at(R0, .30))], LEFT=[(0, .17, .23, 0, 6, 0), (.08, .17, .23, .01, 8, 6), (.15, .17, .36, .05, -4, 10), (.21, .17, .50, 0, -24, 16), (.36, .17, .50, 0, -32, 16), (.60, .17, .51, .01, -8, 6), (.88, *at(L0, .30))])

# 3. 右へ1回転する後ろ回し蹴り。左足を軸に、右足を高く振りまわす
_t = [(0, 0), (.07, 6), (.13, -22), (.21, -112), (.28, -204), (.335, -268), (.39, -322), (.46, -354), (.56, -366), (.66, -362), (1.10, -360)]
_b = [(0, -.01, -.20, 0, -34, -58, 9, 4), (.07, .02, -.25, .06, -30, -50, 14, 2), (.14, .08, -.20, .20, -24, -46, 12, 4), (.21, .13, -.08, .34, -10, -30, 8, 14), (.28, .14, -.04, .40, 2, -14, 2, 26), (.335, .14, -.03, .44, 6, -6, 0, 32), (.39, .13, -.04, .46, 4, -4, 0, 28), (.47, .09, -.10, .46, -2, -8, 6, 16), (.56, .03, -.22, .44, -14, -20, 13, 4), (.66, .01, -.25, .42, -20, -28, 14, 0), (1.10, *fwd(B0, .42))]
ROUND = move('Round', 1.10, TURN=_t, BODY=_b, HEAD=[(0, 0), (.10, -14), (.16, -120), (.22, -260), (.29, -338), (.36, -358), (1.10, -360)],
    RH=[(0, -.24, .06, .02), (.10, -.22, .08, .18), (.20, -.34, .04, .12), (.32, -.50, -.06, -.16), (.42, -.40, -.02, -.06), (.58, -.22, .10, .22), (1.10, *GR)], LH=[(0, -.24, .18, .44), (.10, .02, .14, .34), (.20, .22, .10, .20), (.33, .36, .12, .22), (.48, .22, .14, .30), (1.10, *GL)],
    ELBOW=[(0, *ER, .90, .05, .25), (.14, *ER, .70, -.60, .0), (.32, -.60, -.50, -.60, .70, -.60, -.20), (.60, *ER, *EL), (1.10, *ER, *EL)],
    RIGHT=rise.feet([(0, -.17, -.24, 0, -14, 4, 1, -.24), (.10, -.17, -.24, 0, -10, 26, 1, -.24), (.16, -.20, -.28, .14, -4, 50, 0, -.24), (.22, -.34, -.18, .52, 0, 30, 0, 0), (.28, -.66, -.06, .86, 0, 6, 0, 0), (.335, -.84, .04, .97, 0, -4, 0, 0), (.39, -.82, .12, .92, 0, 0, 0, 0), (.45, -.56, .08, .60, 0, 10, 0, .18), (.52, -.26, -.14, .30, -10, 14, 0, .18), (.585, -.18, -.22, .04, -18, 10, .7, .18), (.61, -.17, -.22, 0, -20, 6, 1, .18), (1.10, -.17, -.22, 0, -20, 6, 1, .20)], _t, _b),
    LEFT=[(0, .17, .21, 0, -32, 16), (.05, .17, .26, .04, -30, 8), (.11, .15, .46, .01, -50, 0), (.15, .14, .48, 0, -76, 10), (.21, .14, .48, 0, -130, 16), (.28, .14, .48, 0, -214, 16), (.335, .14, .48, 0, -276, 16), (.39, .14, .48, 0, -322, 16), (.47, .14, .49, 0, -348, 10), (.58, .15, .54, .02, -352, 4), (.66, .17, .62, 0, -352, 0), (1.10, .17, .64, 0, -352, 0)])

# 走りこみ: 飛びこみパンチ
STRIKE = move('Strike', 1.20, BODY=twist(dash.BODY, [(0, -26, -34, 12), (.12, -34, -50, 18), (.19, -22, -30, 30), (.28, 16, 26, 42), (.34, 32, 54, 34), (.47, 36, 62, 17), (.82, 32, 56, 14), (1.02, 2, 6, 11), (1.20, -18, -26, 7)]), RIGHT=dash.RIGHT, LEFT=dash.LEFT,
    RH=[(0, *GR), (.10, -.30, .02, -.06), (.18, -.30, .06, .0), (.24, -.20, .16, .34), (.29, -.05, .22, .76), (.35, .0, .20, .84), (.62, .0, .18, .82), (.82, -.05, .14, .66), (1.00, -.15, .10, .34), (1.20, *GR)], LH=[(0, *GL), (.14, .12, .20, .44), (.24, .28, .08, .22), (.34, .42, -.06, -.16), (.50, .44, -.12, -.24), (.82, .38, -.10, -.14), (1.02, .18, .10, .26), (1.20, *GL)],
    SHOULDER=[(0, 2, 6, 2, 6), (.14, 0, -2, 2, 12), (.32, 3, 24, 0, 0), (.80, 2, 18, 0, 0), (1.20, 2, 6, 2, 6)], ELBOW=[(0, *ER, *EL), (.16, -.60, -.30, -.70, *EL), (.30, -.75, -.60, .0, .60, -.30, -.70), (.82, -.75, -.60, .0, .60, -.30, -.70), (1.20, *ER, *EL)])

# 打ち上げ: しずんでから、右アッパーで跳び上がる
_k = rise.RISE
UPPER = move('Upper', 1.60, TURN=_k.TURN, BODY=_k.BODY, HEAD=_k.HEAD, RIGHT=_k.RIGHT, LEFT=_k.LEFT,
    RH=[(0, *GR), (.08, -.26, -.10, .08), (.17, -.28, -.30, .06), (.22, -.24, -.26, .24), (.265, -.14, -.02, .46), (.31, -.06, .34, .44), (.36, -.05, .62, .24), (.44, -.08, .74, .08), (.64, -.10, .74, .06), (.82, -.24, .46, .18), (1.02, -.22, .14, .26), (1.20, *GR), (1.60, *GR)], LH=[(0, *GL), (.16, .12, .14, .40), (.26, .20, .04, .28), (.36, .30, -.12, .12), (.64, .36, -.10, .02), (.88, .32, .04, .16), (1.16, *GL), (1.60, *GL)],
    SHOULDER=[(0, 2, 6, 2, 6), (.18, -4, 4, 2, 10), (.36, 20, 8, 0, 2), (.66, 20, 6, 0, 2), (1.00, 4, 6, 2, 6), (1.60, 2, 6, 2, 6)], ELBOW=[(0, *ER, *EL), (.20, -.55, -.50, -.65, *EL), (.34, -.75, -.30, .55, .65, -.45, -.55), (.66, -.75, -.20, .60, .65, -.45, -.55), (1.10, *ER, *EL), (1.60, *ER, *EL)])

# 空中: 腕を広げて1回転し、組んだ両手を地面へたたきつける
_k = rise.AIR; _up = [(-.08, .74, .02), (.08, .74, .02)]
METEOR = move('Meteor', 1.30, TURN=_k.TURN, BODY=deep(_k.BODY, .50, .62, .94, 1.20), HEAD=_k.HEAD, RIGHT=_k.RIGHT, LEFT=_k.LEFT,
    RH=[(0, -.10, .74, .06), (.07, -.48, .30, .16), (.13, -.66, .16, .10), (.28, -.66, .16, .10), (.36, -.34, .56, .10), (.43, *_up[0]), (.48, -.07, .72, -.10), (.53, -.07, .52, .36), (.57, -.07, .06, .58), (.61, -.08, -.42, .50), (.64, -.09, -.60, .42), (.94, -.09, -.60, .42), (1.12, -.14, -.14, .36), (1.30, *GR)], LH=[(0, .36, -.10, .02), (.07, .54, .06, .06), (.13, .66, .16, .10), (.28, .66, .16, .10), (.36, .34, .56, .10), (.43, *_up[1]), (.48, .07, .72, -.10), (.53, .07, .52, .36), (.57, .07, .06, .58), (.61, .08, -.42, .50), (.64, .09, -.60, .42), (.94, .09, -.60, .42), (1.12, .12, -.10, .42), (1.30, *GL)],
    SHOULDER=[(0, 20, 6, 0, 2), (.16, 6, 4, 6, 4), (.42, 20, 0, 20, 0), (.56, 4, 16, 4, 16), (.94, -2, 18, -2, 18), (1.30, 2, 6, 2, 6)], ELBOW=[(0, -.75, -.20, .60, .65, -.45, -.55), (.16, -.4, -.8, -.4, .4, -.8, -.4), (.42, -.90, .10, .40, .90, .10, .40), (.56, -.85, -.45, .0, .85, -.45, .0), (.94, -.85, -.45, -.1, .85, -.45, -.1), (1.30, *ER, *EL)], FIST=[(0, 1, 1), (.10, 0, 0), (.30, 0, 0), (.42, 1, 1), (1.30, 1, 1)])

# 必殺: 両手で重力をあやつり、まわりの敵を浮かせて引き寄せ、跳んで地面へたたきつける（IMPACT 秒に着地）
IMPACT = 1.50
COLLAPSE = move('Collapse', 2.50, TURN=helmsplit.TURN, BODY=deep(helmsplit.BODY, 1.40, 1.51, 2.02, 2.32), HEAD=helmsplit.HEAD, RIGHT=helmsplit.RIGHT, LEFT=helmsplit.LEFT,
    RH=[(0, *GR), (.16, -.36, -.18, .24), (.30, -.50, -.26, .22), (.60, -.60, .02, .20), (.80, -.52, .36, .22), (.94, -.28, .62, .14), (1.10, -.10, .74, .0), (1.28, -.07, .72, -.12), (1.37, -.07, .60, .20), (1.43, -.07, .14, .56), (1.48, -.08, -.38, .52), (1.52, -.09, -.60, .42), (2.02, -.09, -.60, .42), (2.26, -.14, -.12, .36), (2.50, *GR)], LH=[(0, *GL), (.16, .34, -.16, .28), (.30, .50, -.26, .22), (.60, .60, .02, .20), (.80, .52, .36, .22), (.94, .28, .62, .14), (1.10, .10, .74, .0), (1.28, .07, .72, -.12), (1.37, .07, .60, .20), (1.43, .07, .14, .56), (1.48, .08, -.38, .52), (1.52, .09, -.60, .42), (2.02, .09, -.60, .42), (2.26, .12, -.08, .42), (2.50, *GL)],
    SHOULDER=[(0, 2, 6, 2, 6), (.30, -4, 4, -4, 4), (.80, 12, 4, 12, 4), (1.25, 20, 0, 20, 0), (1.44, 4, 16, 4, 16), (2.02, -2, 18, -2, 18), (2.50, 2, 6, 2, 6)], ELBOW=[(0, *ER, *EL), (.30, -.60, -.60, -.50, .60, -.60, -.50), (.80, -.70, -.70, .0, .70, -.70, .0), (1.20, -.90, .10, .40, .90, .10, .40), (1.44, -.85, -.45, .0, .85, -.45, .0), (2.02, -.85, -.45, -.1, .85, -.45, -.1), (2.50, *ER, *EL)], FIST=[(0, 1, 1), (.16, 0, 0), (.86, 0, 0), (1.06, 1, 1), (2.50, 1, 1)])

# 回避: 低く沈んで、地面をすべるように抜ける（進むのはゲーム側）
EVADE = move('Evade', .50, BODY=[(0, 0, -.18, 0, -22, -28, 13, 0), (.09, 0, -.37, .02, -28, -40, 27, 0), (.28, 0, -.38, .03, -28, -40, 27, 0), (.50, *B0)], RH=[(0, *GR), (.10, -.28, -.06, -.02), (.28, -.28, -.06, -.02), (.50, *GR)], LH=[(0, *GL), (.10, .12, .10, .40), (.28, .12, .10, .40), (.50, *GL)],
    RIGHT=[(0, -.16, -.32, .02, -14, 24), (.09, -.17, -.56, .01, -10, 42), (.28, -.17, -.56, .01, -10, 42), (.50, *R0)], LEFT=[(0, .16, .28, .02, 8, 0), (.09, .16, .44, .02, 6, -4), (.28, .16, .44, .01, 6, -3), (.50, *L0)])

MOVES = (IDLE, STRAIGHT, HOOK, ROUND, STRIKE, UPPER, METEOR, COLLAPSE, EVADE)


class Rig:
    """Gravis.glb の骨組み。world・bind の意味は kagero/blender/rig.py と同じ"""
    def __init__(self):
        g = Source().g; N = g['nodes']; self.parent, self.t, self.r, self.names = {}, {}, {}, []

        def visit(i, p):
            n = N[i]; k = n['name']; self.names.append(k); self.parent[k] = p; self.t[k] = np.array(n.get('translation', [0, 0, 0]), float); self.r[k] = np.array(n.get('rotation', [0, 0, 0, 1]), float)
            for c in n.get('children', []): visit(c, k)
        visit(next(i for i, n in enumerate(N) if n['name'] == 'Hips'), None); self.bind = self.world({}, 1)

    def world(self, ch, count):
        out = {}
        for n in self.names:
            t = ch.get((n, 'translation'), np.repeat(self.t[n][None], count, 0)); r = ch.get((n, 'rotation'), np.repeat(self.r[n][None], count, 0)); p = self.parent[n]
            out[n] = (t, r) if p is None else (out[p][0] + rot(out[p][1], t), qmul(out[p][1], r))
        return out

    def scarf(self, name, ch, n):
        """マフラーの2本の端を、ひもの物理で揺らす。コマは動きと同じ 60fps"""
        sub, loop = 5, name in LOOPS; W = self.world(ch, n); q0 = self.bind['Chest'][1][0]; p0 = self.bind['Chest'][0][0]; out = {}; fine = np.linspace(0, n - 1, (n - 1) * sub + 1); dt = 1 / FPS / sub; i = np.minimum(fine.astype(int), n - 2); f = (fine - i)[:, None]
        mix = lambda v: v[i] + (v[i + 1] - v[i]) * f; C = mix(W['Chest'][0]); Q = unit(mix(steady(W['Chest'][1]))); top = mix(W['Helmet'][0])
        for s in 'LR':
            K = np.array([self.bind[f'Silk{s}{j}'][0][0] for j in range(7)]); K = np.r_[K, [2 * K[-1] - K[-2]]]; local = rot(qinv(q0), K - p0); seg = np.linalg.norm(np.diff(K, axis=0), axis=1); side = 1 if s == 'R' else -1
            hang = local + rot(qinv(q0), np.linspace(0, 1, 8)[:, None] ** 1.2 * np.array([.10 * side, -.34, .22])); target = C[:, None] + rot(Q[:, None], hang[None]); p = target[0].copy(); q = p.copy(); rec = []
            order = list(range(len(fine) - 1)) * max(3, int(np.ceil(4 * FPS / n))) + list(range(len(fine))) if loop else [0] * int(1.5 / dt) + list(range(len(fine))); start = len(order) - len(fine)
            for step, k in enumerate(order):
                v = np.clip((p - q) / dt, -14, 14); q = p.copy(); flow = np.array([.5 * np.sin(step * dt * 2 * np.pi * (5 / 3) + side) if name == 'Run' else .25 * np.sin(step * dt * 2 * np.pi * (5 / 6) + side), .4 * np.cos(step * dt * 2 * np.pi * (5 / 3)) if name == 'Run' else 0, -WIND.get(name, 0)]); rel = flow - v; rel = rel * np.minimum(1, 6 / np.maximum(np.linalg.norm(rel, axis=1, keepdims=True), 1e-6))
                p = p + v * dt + (np.array([0, -5., 0]) + rel * (3.4 + .7 * np.linalg.norm(rel, axis=1, keepdims=True)) + (target[k] - p) * np.array([0, 90, 50, 26, 16, 11, 8, 6])[:, None]) * dt * dt; p[0] = target[k][0]
                for _ in range(6):
                    for j in range(7):
                        d = p[j + 1] - p[j]; e = d * (1 - seg[j] / np.linalg.norm(d))
                        if j == 0: p[1] -= e
                        else: p[j] += e / 2; p[j + 1] -= e / 2
                    ab = top[k] - C[k]; u = np.clip(((p - C[k]) @ ab) / (ab @ ab), -1.2, .8); c = C[k] + u[:, None] * ab; d = p - c; L = np.linalg.norm(d, axis=1); hit = (L < .185) & (np.arange(8) > 0); p[hit] = c[hit] + d[hit] / L[hit, None] * .185  # 背中にめりこませない
                    back = rot(Q[k], np.array([0, 1., 0])); deep_ = np.maximum(.13 - (p - C[k]) @ back, 0) * np.array([0, .5, 1, 1, 1, 1, 1, 1]); p += deep_[:, None] * back; p[1:, 1] = np.maximum(p[1:, 1], .03); p[0] = target[k][0]  # 胸の前へは回らない
                if step >= start and (step - start) % sub == 0: rec.append(p.copy())
            rec = np.array(rec)
            if loop: w = np.clip((np.linspace(0, 1, n) - .7) / .3, 0, 1); rec = rec + (rec[:1] - rec[-1:]) * (w * w * (3 - 2 * w))[:, None, None]
            prev = W['Chest'][1]
            for j in range(7): G = qmul(align(rot(prev, local[j + 1] - local[j]), rec[:, j + 1] - rec[:, j]), prev); out[f'Silk{s}{j}', 'rotation'] = steady(unit(qmul(qinv(prev), G))); prev = G
        return out


turn = lambda axis, a: np.concatenate([np.sin(np.radians(a) / 2)[:, None] * axis, np.cos(np.radians(a) / 2)[:, None]], 1)
yaw, pitch, roll = (lambda a, x=np.array(x, float): turn(x, a) for x in ((0, 1, 0), (1, 0, 0), (0, 0, 1)))


def arm(G, P, bind, a, hand, pole):
    """手首が hand に届くように、上腕と前腕の向きを決める。こぶしは前腕の先にまっすぐ続く"""
    U, F, far = limb(P['Arm' + a], hand, pole, .295, .258, False); U, F = steady(unit(blur(steady(U), 1.))), steady(unit(blur(steady(F), 1.))); G['Arm' + a], G['Elbow' + a], G['Hand' + a] = U, F, F
    P['Elbow' + a] = P['Arm' + a] + rot(U, bind['Elbow' + a] - bind['Arm' + a]); P['Hand' + a] = P['Elbow' + a] + rot(F, bind['Hand' + a] - bind['Elbow' + a]); return far


def channels(rig, G, hips, fist):
    q0 = rig.bind['Hips'][1][0]; out = {('Hips', 'translation'): hips}
    for c in G: p = rig.parent[c]; W = qmul(G[c], q0); out[c, 'rotation'] = steady(unit(W if p is None else qmul(qinv(qmul(G[p], q0)), W)))
    for i, a in enumerate('LR'):
        for j in range(4): h = np.radians(8 + 64 * fist[:, i]) / 2 * (-1 if a == 'L' else 1); out[f'Finger{a}{j}', 'rotation'] = np.c_[0 * h, np.sin(h), 0 * h, np.cos(h)]
    return out


def build(rig, m):
    bind = {b: rig.bind[b][0][0] for b in rig.names}; n = int(round(m.END * FPS)) + 1; t = np.linspace(0, m.END, n); v3 = lambda *a: np.stack(a, 1); loop = m.NAME in LOOPS

    def track(rows, s=1.):
        if loop: R = [(r[0] + c * m.END, *r[1:]) for c in (-1, 0, 1) for r in rows[:-1]]; T = np.arange(-n + 1, 2 * n - 1) / FPS; v = blur(curve([r[0] for r in R], [r[1:] for r in R], np.clip(T, R[0][0], R[-1][0])), s)[n - 1:2 * n - 1]; v[-1] = v[0]; return v
        return blur(curve([r[0] for r in rows], [r[1:] for r in rows], t), s)
    th = track(m.TURN, 1.2)[:, 0]; b = track(m.BODY, 1.6); sh = track(m.SHOULDER, 2.); hip, chest = th + b[:, 3], th + b[:, 4]; G, P, note = {}, {}, []
    P['Hips'] = bind['Hips'] * [0, 1, 0] + b[:, :3]; G['Hips'] = qmul(yaw(hip), roll(-b[:, 6] * .4)); G['Spine'] = qmul(yaw((hip + chest) / 2), qmul(roll(-b[:, 6] * .7), pitch(b[:, 5] / 2))); G['Chest'] = qmul(yaw(chest), qmul(roll(-b[:, 6]), pitch(b[:, 5]))); G['Helmet'] = qmul(yaw(track(m.HEAD, 1.4)[:, 0]), qmul(roll(-b[:, 6] * .5), pitch(b[:, 5] * .45)))
    for c in ('Spine', 'Chest', 'Helmet', 'ClavicleL', 'ClavicleR', 'ArmL', 'ArmR', 'ThighL', 'ThighR'):
        p = rig.parent[c]
        if c[:4] == 'Clav': i, e = (0, -1) if c[-1] == 'L' else (2, 1); G[c] = qmul(G['Chest'], qmul(yaw(-e * sh[:, i + 1]), roll(e * sh[:, i])))
        P[c] = P[p] + rot(G[p], bind[c] - bind[p])
    for a, rows in (('L', m.RIGHT), ('R', m.LEFT)):
        f = track(rows, 1.); up = np.clip(f[:, 2] / .5, 0, 1); foot = v3(f[:, 0], bind['Boot' + a][1] + np.maximum(f[:, 2], 0) + .10 * np.sin(np.radians(np.maximum(f[:, 4], 0))) * (1 - up), f[:, 1]); face = f[:, 3] * .6 + hip * .4
        G['Thigh' + a], G['Shin' + a], x = limb(P['Thigh' + a], foot, rot(yaw(face), unit(np.array([.22 * (-1 if a == 'L' else 1), 0, 1.]))), .44, .44, True); P['Shin' + a] = P['Thigh' + a] + rot(G['Thigh' + a], bind['Shin' + a] - bind['Thigh' + a]); G['Boot' + a] = qmul(yaw(f[:, 3]), pitch(f[:, 4])); note.append(f"{'右' if a == 'L' else '左'}足 のび{x.max():.2f}@{t[x.argmax()]:.2f}")
        k = (f[:, 2] > .5)[:, None] * 1.  # 高く上げた足は、すねの先へ続ける
        k = blur(k, 3.); G['Boot' + a] = unit(G['Boot' + a] * (1 - k) + k * G['Shin' + a] * np.where((G['Boot' + a] * G['Shin' + a]).sum(1, keepdims=True) < 0, -1, 1))
    el = track(m.ELBOW, 3.); hands = []
    for a, rows, e in (('L', m.RH, el[:, :3]), ('R', m.LH, el[:, 3:])): h = P['Chest'] + rot(yaw(th), track(rows, 1.)); far = arm(G, P, bind, a, h, rot(yaw(th), unit(e))); hands.append(P['Hand' + a]); note.append(f"{'右' if a == 'L' else '左'}手 とどかない{max((far.max() - 1) * 55, 0):.0f}cm 最高{np.linalg.norm(np.gradient(P['Hand' + a], 1 / FPS, axis=0), axis=1).max():.0f}m/s 最低{P['Hand' + a][:, 1].min():.2f}m")
    spin_ = {c: np.degrees(2 * np.arccos(np.clip(np.abs((unit(G[c])[1:] * unit(G[c])[:-1]).sum(1)), 0, 1))) for c in ('ArmL', 'ArmR', 'ElbowL', 'ElbowR', 'ShinL', 'ShinR', 'ThighL', 'ThighR')}; w = max(spin_, key=lambda c: spin_[c].max()); print(f"{m.NAME:9} " + ' | '.join(note) + f" | 1コマの回転 最大{spin_[w].max():.0f}度 {w}@{t[spin_[w].argmax()]:.2f}")
    return channels(rig, G, P['Hips'], track(m.FIST, 2.)), n


def build_run(rig):
    """走る。体と足は KAGERO の走りと同じ（秒速 6.2m で足がすべらない）。腕は左右を半周ずらして振る"""
    k = SimpleNamespace(qmul=qmul, qinv=qinv, rot=rot, GRIP=np.array([-.25, .838, .008]), BLADE=unit(np.array([-.16, -.56, .81])), LEFT_FINGERS={}); src = run.build(rig, {}, k); n = len(src['Hips', 'translation'][0]); q0 = rig.bind['Hips'][1][0]; bind = {b: rig.bind[b][0][0] for b in rig.names}
    W = rig.world({c: v[1] if len(v[1]) == n else np.repeat(v[1][:1], n, 0) for c, v in src.items()}, n); G = {c: qmul(W[c][1], qinv(q0)) for c, kind in src if kind == 'rotation'}; u = np.arange(n) / (n - 1); wave = lambda a: np.cos(2 * np.pi * (u - a)); P = {c: W[c][0].copy() for c in W}
    for a, e, s in (('L', -1, .5), ('R', 1, 0.)):
        c = 'Clavicle' + a; G[c] = qmul(G['Chest'], qmul(yaw(-e * (4 + 8 * wave(.95 + s))), roll(np.full(n, e * 2.)))); P[c] = P['Chest'] + rot(G['Chest'], bind[c] - bind['Chest']); P['Arm' + a] = P[c] + rot(G[c], bind['Arm' + a] - bind[c])
        R = np.array([(r[0] + c_, *r[1:]) for c_ in (-2, -1, 0, 1, 2) for r in run.LEFT_HAND]); h = blur(curve(R[:, 0], R[:, 1:], np.arange(-n, 2 * n) / (n - 1) + s), 1.2)[n:2 * n] * [e, 1, 1]; arm(G, P, bind, a, P['Chest'] + h, np.tile(unit(np.array([.34 * e, -.45, -.82])), (n, 1)))
    out = channels(rig, G, P['Hips'], np.ones((n, 2)))
    for v in out.values(): v[-1] = v[0]
    return out, n


def write(rig, clips):
    buf, views, acc, seen = bytearray(), [], [], {}

    def put(a, kind, norm=False, bounds=False):
        a = np.ascontiguousarray(a); data = a.tobytes()
        if data not in seen: buf.extend(b'\0' * (-len(buf) % 4)); views.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(data)}); buf.extend(data); seen[data] = len(views) - 1
        d = {'bufferView': seen[data], 'componentType': {np.float32: 5126, np.int16: 5122}[a.dtype.type], 'count': len(a), 'type': kind}
        if norm: d['normalized'] = True
        if bounds: d['min'], d['max'] = [float(a.min())], [float(a.max())]
        acc.append(d); return len(acc) - 1
    J = {n: i for i, n in enumerate(rig.names)}; g = {'asset': {'version': '2.0', 'generator': 'fight.py'}, 'scene': 0, 'scenes': [{'name': 'GRAVIS fight', 'nodes': [0]}], 'animations': []}
    g['nodes'] = [{'name': n, 'translation': rig.t[n].tolist(), 'rotation': rig.r[n].tolist(), **({'children': c} if (c := [J[k] for k in rig.names if rig.parent[k] == n]) else {})} for n in rig.names]
    for name, (ch, n) in clips.items():
        a = {'name': name, 'channels': [], 'samplers': []}
        for (b, path), v in ch.items():
            T = np.arange(n) / FPS
            if np.ptp(v, 0).max() < 1e-7: T, v = T[[0, -1]], v[[0, -1]]
            assert np.isfinite(v).all(), (name, b); q = path == 'rotation'; v = np.round(np.clip(v, -1, 1) * 32767).astype(np.int16) if q else v.astype(np.float32)
            a['samplers'].append({'input': put(T.astype(np.float32)[:, None], 'SCALAR', bounds=True), 'output': put(v, 'VEC4' if q else 'VEC3', norm=q), 'interpolation': 'LINEAR'}); a['channels'].append({'sampler': len(a['samplers']) - 1, 'target': {'node': J[b], 'path': path}})
        g['animations'].append(a)
    buf.extend(b'\0' * (-len(buf) % 4)); g['accessors'], g['bufferViews'], g['buffers'] = acc, views, [{'byteLength': len(buf)}]; js = json.dumps(g, ensure_ascii=False, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    OUT.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(buf)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(buf), b'BIN\0') + bytes(buf)); print('書き出し', OUT.name, OUT.stat().st_size, 'bytes', list(clips))


if __name__ == '__main__':
    R = Rig(); made = {m.NAME: build(R, m) for m in MOVES}; made['Run'] = build_run(R); write(R, {k: ({**ch, **R.scarf(k, ch, n)}, n) for k, (ch, n) in made.items()})
