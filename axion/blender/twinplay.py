"""AXION の動き。構える・走る・撃ちながら歩く・二丁の連射・近づいた敵への3連の型・回り撃ち・噴射で跳ぶ・旋回光線。

体・足・2丁の銃の位置と向きだけを表で決め、腕と足の曲がりは逆算する。座標は 1 = 1m、+Z が正面、-X が本人の右。角度は度で、上から見て左回りが +。
体と足の考え方は kestrel/blender/gunplay.py と同じで、足・歩き・角度の計算はそこから使う。両手がそれぞれ銃を持つので、左右の腕を別々に決める。
撃ちながら歩く動きは、上半身（Auto）と下半身（Stride…）をゲームで重ねる。そのため、みぞおち（Spine）の向きは、どちらも WAIST で同じにしてある。
反動の大きさ・秒数・速さ・跳ぶ高さは見ばえで決めた値で、計測値ではない。"""
from types import SimpleNamespace
import numpy as np
import run
from gunplay import feet, yaw, pitch, roll, v3
from armor_kit import unit
from glaive import Solver
from slash import FPS, blur, curve, quat, basis, limb, steady

HIP, CHEST = -26, -14                # 構えたときの、腰と胸のひねり
PACE, STEP, WAIST = 4.0, .56, (HIP + CHEST) / 2   # 撃ちながら動く速さ（m/s）、左右1歩ずつの秒数、みぞおちの向き（歩く向きが変わっても動かさない）
#  にぎりの位置（胸から見て 左右 上下 前後）| 左右の向き 上下の向き かたむき。銃を内へ寝かせると、かたむきは右が +、左が -
V_R, V_L = (-.125, .095, .600, 2, 0, 16), (.130, .095, .630, -2, 0, -16)             # 構え。両腕を肩の高さでまっすぐ前へ伸ばす。手首は折らず、銃はほぼ立てる
X_R, X_L = (.035, .065, .530, 0, 0, 34), (-.035, .165, .530, 0, 0, -34)              # 伸ばした腕を、手首の上で重ねる（左手が上）
S_R, S_L = (-.300, .080, .570, -3, 0, 20), (.300, .080, .600, 3, 0, -20)             # 腕を肩幅より広く開いて伸ばす
H_R, H_L = (-.300, -.170, .110, -4, 4, 12), (.300, -.170, .110, 4, 4, -12)           # 脇をしめて、腰の横へ引いた手。ここからまっすぐ突き出す
RAIN_R, RAIN_L = (-.270, .470, .190, -14, 76, 20), (.270, .470, .190, 14, 76, -20)   # 逆さになったとき、頭の先（地面）へ向ける
LOW_R, LOW_L = (-.330, -.370, .120, -14, -58, 10), (.330, -.370, .120, 14, -58, -10)   # 待つ。両腕を力を抜いて下げる
TUCK_R, TUCK_L = (-.240, -.020, .270, -12, 62, 14), (.240, -.020, .270, 12, 62, -14)  # 胸の前で銃口を上へ
WIDE_R, WIDE_L = (-.740, .040, .120, -84, 0, 16), (.830, .070, .020, 88, 0, -16)   # 両腕を、肩の高さでまっすぐ横へ
B0 = (.01, -.050, 0, -22, -14, 2, -1); BA = (0, -.105, -.035, HIP, CHEST, 1, 0); DIP = -.062  # DIP: 撃ちながら走るときの、腰の低さ。落としすぎると、中腰でこそこそ歩いて見える
R0, L0 = (-.165, -.14, 0, -40, 0), (.165, .14, 0, 10, 0); RA, LA = (-.195, -.30, 0, -48, 4), (.160, .27, 0, 8, 0)
D_R, D_L = (-.42, -.90, -.10), (.42, -.90, -.10)  # ひじは下。横へ張ると、なよっと見える
E_R, E_L = (-.70, -.66, -.28), (.70, -.66, -.28)  # ひじの張る向き
OUT_R, OUT_L = (-.80, -.42, -.42), (.80, -.42, -.42)   # ひじを横へ高く張る


def move(name, end, **k):
    d = dict(TURN=[(0, 0), (end, 0)], GO=[(0, 0), (end, 0)], HEAD=[(0, 0, 0, 2), (end, 0, 0, 2)], SHOULDER=[(0, 2, 8), (end, 2, 8)], ELBOW=[(0, *E_R, *E_L), (end, *E_R, *E_L)], LOOP=False, STILL=False, KICK_R=(), KICK_L=(), POWER=(.030, 7.), TWIRL_R=(), TWIRL_L=(), PUMP=(0., 0.), FLIP=(), SOFT=1.)
    return SimpleNamespace(NAME=name, END=end, **{**d, **k})


two = lambda t, r, l: (t, *r, *l)
#  BODY : 秒   腰 左右 上下 前後 | ひねり 腰 胸 | 前かがみ 左へのかたむき      GO : 秒   体ごと前へ進む m
#  GUNS : 秒   右の銃 6つ | 左の銃 6つ          HEAD : 秒   左右の向き 右へのかたむき 前かがみ
#  RIGHT・LEFT : 秒   左右 前後 高さ | 足の向き かかとの上がり     KICK : 撃つ時刻、POWER : 反動（後ろへ m、銃口が上へ 度、手が上へ m）
#  PUMP : 撃つ腕を突き出し、反対の腕を引く幅（m）と、それに合わせた肩の入れかえ（度）      FLIP : 秒   前へ宙返りする角度
#  SOFT : 動きを時間方向にならす強さ（1 がふつう。大きいほど、切り返しがなめらか）
#  TWIRL : 始まり 終わり 回数。銃を指で回す      STILL : みぞおちの向きを止める（Auto だけ。下半身は Stride と入れかわるため）
IDLE = move('Idle', 4.0, LOOP=True, BODY=[(0, *B0), (2.0, .028, -.062, .004, -23, -16, 4, -1), (4.0, *B0)], HEAD=[(0, 0, 0, 0), (1.5, 8, 2, 1), (2.9, -6, -1, 0), (4.0, 0, 0, 0)],
    GUNS=[two(0, LOW_R, LOW_L), (2.0, -.330, -.382, .118, -21, -60, 10, .331, -.380, .118, 15, -60, -10), (2.45, -.335, -.300, .190, -16, -34, 10, .331, -.380, .118, 15, -60, -10), (2.95, -.335, -.300, .190, -16, -34, 10, .331, -.380, .118, 15, -60, -10), two(4.0, LOW_R, LOW_L)],
    ELBOW=[(0, *E_R, *E_L), (4.0, *E_R, *E_L)], RIGHT=[(0, *R0), (4.0, *R0)], LEFT=[(0, *L0), (4.0, *L0)], TWIRL_R=(2.42, 2.96, 2))

# 連射。0.1秒に1発、左右交互。体はどっしり動かさず、撃った腕だけがひじから大きくはね上がる。まっすぐ → 深い踏みこみ → 手首を重ねる → 大きく開く、と0.8秒ごとに構えを変える
_a = dict(a=BA, l=(0, -.300, -.02, HIP, -18, 5, 0), x=(0, -.165, -.07, HIP, -8, -4, 0), s=(0, -.200, 0, HIP, -12, 3, 0))
_b = lambda t, n: (t, *_a[n])
#  足も構えに合わせて踏みかえる。どの構えも肩幅より広く、体重はうしろ足に残す
_fr = dict(a=RA, l=(-.215, -.44, 0, -54, 6), x=(-.200, -.28, 0, -50, 0), s=(-.250, -.26, 0, -44, 0)); _fl = dict(a=LA, l=(.165, .43, 0, 6, 0), x=(.165, .33, 0, 8, 0), s=(.220, .26, 0, 14, 0))
def _walk(F, late):
    """構えの切りかわりごとに、足を1歩ずつ上げて運ぶ。late: 右と左をずらす秒"""
    out = [(0, *F['a'])]
    for t, p, q in ((.56, 'a', 'l'), (1.36, 'l', 'x'), (2.16, 'x', 's'), (2.84, 's', 'a')): a, b = np.array(F[p]), np.array(F[q]); m = (a + b) / 2; m[2], m[4] = .055, 14; t += late; out += [(t, *a), (t + .08, *m), (t + .16, *b)]
    return out + [(3.2, *F['a'])]
AUTO = move('Auto', 3.2, LOOP=True, STILL=True, BODY=[_b(0, 'a'), _b(.56, 'a'), _b(.84, 'l'), _b(1.36, 'l'), _b(1.64, 'x'), _b(2.16, 'x'), _b(2.44, 's'), _b(2.84, 's'), _b(3.2, 'a')],
    HEAD=[(0, 0, 0, 3), (.56, 0, 0, 3), (.84, 0, 0, 2), (1.36, 0, 0, 2), (1.64, 0, 3, 4), (2.16, 0, 3, 4), (2.44, 0, 0, 3), (3.2, 0, 0, 3)],
    GUNS=[two(0, V_R, V_L), two(1.36, V_R, V_L), two(1.64, X_R, X_L), two(2.14, X_R, X_L), two(2.42, S_R, S_L), two(2.88, S_R, S_L), two(3.2, V_R, V_L)],
    ELBOW=[(0, *D_R, *D_L), (3.2, *D_R, *D_L)], RIGHT=_walk(_fr, 0), LEFT=_walk(_fl, .13),
    KICK_R=tuple(np.arange(.02, 3.2, .2)), KICK_L=tuple(np.arange(.12, 3.2, .2)), POWER=(.035, 34., .055), PUMP=(0., 1.2), SOFT=1.8)

AHEAD, REAR = (.045, .115, .885, 0, 0, -20), (-.045, .095, -.845, -180, 0, 20)   # 半身になり、両腕を肩の線で前後へ一直線に開く
_sr, _sr2 = (-.380, -.120, .060, -40, 0, 14), (-.560, -.010, -.220, -112, 0, 18)     # 右の銃を、体の横を通して後ろへ運ぶ途中
# 回り撃ち。ためてから低く踏みこみ、半身で両腕を前後へ一直線に開いたまま、床をすべって一回転する。最後は深く踏みこんで止まり、両腕を前へそろえる（SPIN の間に撃つ）
#  頭は回りはじめに敵を見て残り、あとから追いつく。腰は止まったあと少し沈んでからもどる
SPIN = .14, .62
PIROUETTE = move('Pirouette', 1.02, TURN=[(0, 0), (.09, -20), (.17, 24), (.54, 322), (.66, 360), (1.02, 360)], GO=[(0, 0), (.09, .12), (.30, 1.15), (.55, 2.25), (.72, 2.60), (1.02, 2.66)], HEAD=[(0, 0, 0, 3), (.09, 14, 0, 6), (.25, -46, 0, 4), (.42, -40, 0, 3), (.60, -8, 0, 3), (.72, 0, 0, 6), (1.02, 0, 0, 3)],
    BODY=[(0, *BA), (.09, 0, -.26, -.03, -38, -40, 9, 0), (.22, 0, -.285, .07, -50, -74, 4, 7), (.34, 0, -.285, .11, -54, -84, 1, 10), (.52, 0, -.290, .11, -54, -84, 1, 10), (.64, 0, -.325, .10, -40, -46, 6, 4), (.73, 0, -.350, .09, -28, -16, 10, 0), (.84, 0, -.310, .07, HIP, CHEST, 6, 0), (1.02, *BA)],
    GUNS=[two(0, V_R, V_L), (.09, -.290, -.090, .230, -3, 2, 14, .120, .080, .600, 0, 0, -18), two(.155, _sr, AHEAD), two(.215, _sr2, AHEAD), two(.29, REAR, AHEAD), two(.52, REAR, AHEAD), two(.595, _sr2, AHEAD), (.665, *_sr, .100, .090, .720, 0, 0, -18), two(.76, V_R, V_L), two(1.02, V_R, V_L)], ELBOW=[(0, *D_R, *D_L), (1.02, *D_R, *D_L)],
    RIGHT=[(0, *RA), (.10, -.200, -.36, 0, -52, 20), (.21, -.180, -.60, .01, -78, 4), (.54, -.180, -.60, .01, -78, 4), (.68, -.205, -.54, 0, -58, 14), (.84, -.210, -.48, 0, -54, 12), (1.02, *RA)], LEFT=[(0, *LA), (.07, .165, .36, .05, 8, -6), (.16, .140, .44, .01, -4, 2), (.54, .140, .44, .01, -4, 2), (.66, .160, .46, 0, 4, 0), (.84, .165, .43, 0, 6, 0), (1.02, *LA)],
    KICK_R=tuple(np.arange(.16, .62, .08)), KICK_L=tuple(np.arange(.20, .62, .08)), POWER=(.025, 12., .015), SOFT=1.3)

# 噴射で跳ぶ。背中の噴射で真上へ跳び、宙返りの途中、逆さのまま回りながら真下へ撃ちまくり、もう半回転して片ひざで着地する（ROCKET に噴き出す。VOLLEY の間に撃つ）
ROCKET, VOLLEY = .20, (.44, .92)
_down = .9, -.15, -.35
BOOST = move('Boost', 1.44, TURN=[(0, 0), (.20, -16), (.36, 0), (.94, 360), (1.06, 360), (1.44, 360)], FLIP=[(0, 0), (.25, 0), (.46, 180), (.90, 180), (1.10, 360), (1.44, 360)], HEAD=[(0, 0, 0, 2), (.16, 0, 0, 6), (.42, 0, 0, -34), (.92, 0, 0, -34), (1.10, 0, 0, 8), (1.44, 0, 0, 2)],
    BODY=[(0, *BA), (.17, 0, -.42, 0, -24, -22, 28, 0), (.24, 0, -.05, 0, HIP, CHEST, -4, 0), (.42, 0, .98, 0, -8, 0, 4, 0), (.58, 0, 1.26, 0, 0, 0, -8, 0), (.80, 0, 1.22, 0, 0, 0, -8, 0), (1.00, 0, .66, 0, HIP, CHEST, 20, 0), (1.14, 0, -.12, 0, HIP, CHEST, 12, 0), (1.21, 0, -.42, 0, HIP, CHEST, 23, 0), (1.44, *BA)],
    GUNS=[two(0, V_R, V_L), two(.17, TUCK_R, TUCK_L), two(.28, TUCK_R, TUCK_L), two(.44, RAIN_R, RAIN_L), two(.91, RAIN_R, RAIN_L), (1.01, -.420, .180, .330, -14, 66, 18, .420, .180, .330, 14, 66, -18), (1.18, -.540, -.05, .300, -36, -6, 50, .540, -.05, .300, 36, -6, -50), two(1.44, V_R, V_L)],
    ELBOW=[(0, *E_R, *E_L), (.28, *E_R, *E_L), (.44, -_down[0], *_down[1:], *_down), (.91, -_down[0], *_down[1:], *_down), (1.16, *E_R, *E_L), (1.44, *E_R, *E_L)],
    RIGHT=[(0, *RA), (.19, *RA), (.27, -.15, -.20, .20, -30, 46), (.46, -.11, -.06, 1.20, -8, 60), (.84, -.11, -.06, 1.42, -8, 60), (1.00, -.19, -.20, .86, -32, 34), (1.13, -.22, -.44, 0, -44, 40), (1.24, -.22, -.44, 0, -44, 40), (1.44, *RA)], LEFT=[(0, *LA), (.19, *LA), (.27, .13, .18, .20, 2, 40), (.46, .11, .16, 1.50, 2, 40), (.84, .11, .16, 1.74, 2, 40), (1.00, .15, .26, .96, 2, 8), (1.13, .18, .34, 0, 2, 0), (1.44, *LA)],
    KICK_R=tuple(np.arange(.44, .92, .12)), KICK_L=tuple(np.arange(.50, .92, .12)), POWER=(.040, 8.))

# 必殺: 両手を胸で十字に組んで力をため、噴射で浮き、両腕を広げて一回転しながら、2本の光線でまわりをなぎはらう（BEAM の間、光線が出る）。着地で両腕を開いて決める
BEAM = 1.30, 2.06
_cr, _cl = (.060, .030, .300, 32, 50, 20), (-.060, .090, .270, -32, 50, -20)
_br, _bl = (-.750, -.03, .090, -86, -13, 10), (.765, -.03, .060, 86, -13, -10)
BURST = move('Burst', 2.60, TURN=[(0, 0), (.9, 0), (1.22, -40), (1.34, -14), (2.02, 346), (2.16, 360), (2.60, 360)], HEAD=[(0, 0, 0, 2), (.5, 0, 0, 16), (1.0, 0, 0, 18), (1.2, 0, 0, -6), (2.0, 0, 0, 4), (2.60, 0, 0, 2)],
    BODY=[(0, *BA), (.20, 0, -.34, -.02, HIP, CHEST, 18, 0), (.80, 0, -.40, -.02, HIP, CHEST, 23, 0), (.98, 0, -.45, 0, HIP, CHEST, 27, 0), (1.10, 0, .10, 0, HIP, CHEST, 0, 0), (1.26, 0, .66, 0, HIP, CHEST, -9, 0), (1.44, 0, .84, 0, HIP, CHEST, -6, 9), (1.82, 0, .82, 0, HIP, CHEST, -4, 9), (2.04, 0, .48, 0, HIP, CHEST, 5, 0), (2.17, 0, -.06, 0, HIP, CHEST, 10, 0), (2.26, 0, -.45, 0, HIP, CHEST, 24, 0), (2.42, 0, -.40, 0, HIP, CHEST, 18, 0), (2.60, *BA)],
    GUNS=[two(0, V_R, V_L), two(.24, _cr, _cl), two(.98, _cr, _cl), (1.10, -.38, .02, .36, -26, 24, 16, .40, .05, .36, 26, 24, -16), two(1.24, _br, _bl), two(2.04, _br, _bl), (2.24, -.560, -.03, .310, -36, -4, 60, .560, -.03, .310, 36, -4, -60), (2.40, -.560, -.02, .310, -36, -2, 60, .560, -.02, .310, 36, -2, -60), two(2.60, V_R, V_L)],
    RIGHT=[(0, *RA), (.98, *RA), (1.08, -.15, -.24, .10, -36, 44), (1.28, -.14, -.30, .78, -24, 60), (1.82, -.14, -.34, .94, -24, 62), (2.06, -.18, -.34, .42, -36, 34), (2.175, -.23, -.48, 0, -44, 42), (2.42, -.23, -.48, 0, -44, 42), (2.60, *RA)],
    LEFT=[(0, *LA), (.98, *LA), (1.08, .13, .20, .10, 2, 40), (1.28, .12, .24, 1.06, 4, 30), (1.82, .12, .24, 1.22, 4, 28), (2.06, .15, .30, .50, 2, 14), (2.175, .18, .36, 0, 2, 0), (2.42, .18, .36, 0, 2, 0), (2.60, *LA)], KICK_R=tuple(np.arange(1.30, 2.0, .05)), KICK_L=tuple(np.arange(1.30, 2.0, .05)), POWER=(.006, .5))

# 近づいた敵への3連。回らず、くねらず、踏みこんだ足の上から、まっすぐ打って、まっすぐ撃つ。次の技は、前の技の終わりの姿勢から始まる
at = lambda row, z: (*row[:2], row[2] + z, *row[3:]) if len(row) == 7 else (row[0], row[1] + z, *row[2:])
# 1. 左足を大きく踏みこみ、右の銃を拳のようにまっすぐ突き出す。そのまま腕を引かずに、ゼロ距離で3発
JAB_R, JAB_L = (-.030, .080, .760, 0, 0, 20), (.030, .080, .760, 0, 0, -20)
CLASH = move('Clash', .66, BODY=[(0, *BA), (.07, 0, -.19, -.01, -38, -44, 4, 0), (.16, 0, -.25, .34, 8, 34, 11, 0), (.42, 0, -.25, .36, 8, 36, 10, 0), (.66, *at(BA, .36))], HEAD=[(0, 0, 0, 3), (.16, 0, 0, 6), (.42, 0, 0, 6), (.66, 0, 0, 3)],
    GUNS=[two(0, V_R, V_L), (.085, -.270, -.070, .250, -3, 2, 14, .150, .060, .560, 0, 0, -16), (.165, *JAB_R, *H_L), (.44, *JAB_R, *H_L), two(.66, V_R, V_L)], ELBOW=[(0, *D_R, *D_L), (.66, *D_R, *D_L)],
    LEFT=[(0, *LA), (.07, .165, .46, .07, 8, -8), (.14, .170, .68, 0, 8, 0), (.66, .165, .66, 0, 8, 0)], RIGHT=[(0, *RA), (.12, -.195, -.28, 0, -44, 20), (.24, -.200, -.10, .01, -42, 26), (.42, -.200, -.06, 0, -44, 22), (.66, *at(RA, .36))],
    KICK_R=(.24, .30, .36), POWER=(.040, 20., .030), SOFT=1.2)

# 2. もう一歩踏みこんで左の銃で突き、右腕を体の横からまうしろへまっすぐ開く。両腕が肩の線で一直線になり、前と後ろを同時に撃つ（後ろは見ない）
CROSS = move('Cross', .84, HEAD=[(0, 0, 0, 6), (.16, 0, 0, 6), (.34, 0, 0, 3), (.54, 0, 0, 3), (.84, 0, 0, 3)],
    BODY=[(0, 0, -.25, 0, 8, 36, 10, 0), (.07, 0, -.22, .08, 10, 44, 10, 0), (.17, 0, -.27, .44, -36, -38, 9, 0), (.23, 0, -.27, .46, -42, -48, 5, 0), (.33, 0, -.285, .54, -54, -82, 0, 9), (.45, 0, -.300, .55, -54, -84, 0, 10), (.57, 0, -.295, .55, -54, -84, 0, 10), (.84, *at(BA, .46))],
    GUNS=[two(0, JAB_R, H_L), two(.07, (-.060, .060, .600, 0, 0, 20), H_L), two(.165, H_R, JAB_L), two(.21, (-.380, -.120, .060, -40, 0, 14), JAB_L), (.265, -.560, -.010, -.220, -112, 0, 18, *AHEAD), two(.33, REAR, AHEAD), two(.56, REAR, AHEAD), (.65, -.560, -.010, -.220, -112, 0, 18, .100, .090, .720, 0, 0, -18), (.74, -.380, -.060, .260, -30, 0, 16, *V_L), two(.84, V_R, V_L)], ELBOW=[(0, *D_R, *D_L), (.84, *D_R, *D_L)],
    LEFT=[(0, .165, .30, 0, 8, 0), (.08, .165, .56, .07, 8, -8), (.15, .170, .84, 0, 4, 0), (.60, .170, .84, 0, 4, 0), (.72, .165, .78, .03, 8, 4), (.84, *at(LA, .46))], RIGHT=[(0, -.200, -.42, 0, -44, 22), (.12, -.200, -.40, 0, -44, 26), (.22, -.205, -.12, .03, -60, 20), (.30, -.185, -.16, 0, -78, 2), (.60, -.185, -.16, 0, -78, 2), (.84, *at(RA, .46))],
    KICK_R=(.34, .40, .46, .52), KICK_L=(.34, .40, .46, .52), POWER=(.040, 20., .030), SOFT=1.2)

# 3. 左の銃で狙ったまま右ひざを引き上げ、足の裏でまっすぐ蹴りぬく。蹴った足をそのまま前へ踏みおろし、深い構えで両腕を伸ばして決める
WHEEL = move('Wheel', 1.10, HEAD=[(0, 0, 0, 3), (.20, 0, 0, 10), (.34, 0, 0, 10), (.54, 0, 0, 3), (1.10, 0, 0, 3)],
    BODY=[(0, 0, -.295, .09, -54, -84, 0, 10), (.10, 0, -.15, .22, -20, -46, 6, 3), (.17, 0, -.07, .32, 6, -24, -8, 0), (.24, 0, -.06, .38, 24, -18, -20, 0), (.32, 0, -.06, .40, 24, -18, -20, 0), (.42, 0, -.16, .54, 20, 6, 0, 0), (.53, 0, -.345, .78, 24, 12, 9, 0), (.84, 0, -.35, .79, 24, 12, 8, 0), (1.10, *at(BA, .74))],
    GUNS=[two(0, REAR, AHEAD), (.06, -.560, -.010, -.220, -112, 0, 18, .110, .090, .700, 0, 0, -18), two(.12, (-.380, -.120, .060, -40, 0, 14), V_L), two(.19, H_R, V_L), two(.38, H_R, V_L), two(.53, V_R, V_L), two(1.10, V_R, V_L)], ELBOW=[(0, *D_R, *D_L), (1.10, *D_R, *D_L)],
    RIGHT=[(0, -.185, -.62, 0, -78, 2), (.06, -.190, -.44, .06, -60, 26), (.14, -.170, .24, .50, -12, 20), (.20, -.140, .78, .84, 0, -16), (.25, -.110, 1.19, .98, 0, -40), (.33, -.110, 1.20, .98, 0, -40), (.41, -.150, 1.06, .46, 0, -8), (.49, -.175, 1.17, 0, -6, 0), (.84, -.175, 1.17, 0, -6, 0), (.97, -.190, .78, .06, -30, 14), (1.10, *at(RA, .74))],
    LEFT=[(0, .170, .38, 0, 4, 0), (.20, .170, .38, 0, 24, 0), (.36, .170, .38, 0, 30, 6), (.54, .190, .38, 0, 44, 24), (.90, .190, .38, 0, 44, 24), (1.00, .175, .72, .05, 20, 6), (1.10, *at(LA, .74))],
    KICK_R=(.60, .72), KICK_L=(.60, .66, .72), POWER=(.045, 26., .040), SOFT=1.2)

# 撃ち終わり。両手の銃を指で回しながら体を起こし、待つ構えへもどる
SETTLE = move('Settle', .96, BODY=[(0, *BA), (.16, 0, -.085, 0, -24, -14, 0, 0), (.58, .01, -.055, 0, -22, -14, 1, -1), (.96, *B0)], HEAD=[(0, 0, 0, 2), (.30, 0, 6, 4), (.96, 0, 0, 0)],
    GUNS=[two(0, V_R, V_L), (.20, -.310, .020, .330, -12, 34, 20, .290, .060, .350, 12, 40, -22), (.56, -.325, .0, .315, -14, 30, 14, .300, .040, .340, 14, 46, -22), two(.84, LOW_R, LOW_L), two(.96, LOW_R, LOW_L)], ELBOW=[(0, *D_R, *D_L), (.24, *E_R, *E_L), (.96, *E_R, *E_L)],
    RIGHT=[(0, *RA), (.30, *RA), (.42, -.12, -.22, .035, -48, 16), (.54, *R0), (.96, *R0)], LEFT=[(0, *LA), (.14, *LA), (.24, .12, .23, .03, 0, 8), (.34, *L0), (.96, *L0)], TWIRL_R=(.10, .60, 2), TWIRL_L=(.20, .70, 2))

# 回避: 床すれすれに低くすべりこむ。左の銃は前へ、右の銃は横へ流す（進むのはゲーム側）
_er, _el = (-.560, -.300, -.020, -70, -40, 20), (.230, -.030, .540, 4, -4, -18)
EVADE = move('Evade', .50, BODY=[(0, 0, -.20, 0, -36, -34, 16, 0), (.09, 0, -.47, .02, -48, -56, 16, 7), (.28, 0, -.48, .03, -48, -56, 15, 8), (.50, 0, -.16, 0, -36, -30, 8, -1)], HEAD=[(0, 0, 0, -2), (.50, 0, 0, 0)],
    GUNS=[two(0, LOW_R, LOW_L), two(.15, _er, _el), two(.28, _er, _el), two(.50, LOW_R, LOW_L)], ELBOW=[(0, *E_R, *E_L), (.50, *E_R, *E_L)], RIGHT=[(0, -.18, -.34, .02, -50, 22), (.09, -.18, -.60, .01, -56, 44), (.28, -.18, -.60, .01, -56, 44), (.50, *R0)], LEFT=[(0, .15, .34, .02, 0, 0), (.09, .16, .50, .02, 0, -4), (.28, .16, .50, .01, 0, -3), (.50, *L0)])

MOVES = (IDLE, AUTO, CLASH, CROSS, WHEEL, SETTLE, PIROUETTE, BOOST, BURST, EVADE)


class Twin(Solver):
    def hand(self, G, P, a, hold, bore, top, pole):
        """銃のにぎりが hold に、銃身が bore に向くように、腕と手を決める"""
        k = self.k; qmul, qinv, rot = k.qmul, k.qinv, k.rot; m = 1 if a == 'L' else k.FLIP; arm, el, ha = 'Arm' + a, 'Elbow' + a, 'Hand' + a
        q = steady(quat(basis(bore, top) @ basis(k.BORE[None], k.TOP[None])[0].T)); w = hold - rot(q, k.GRIP * m - self.bind[ha])
        r = w - P[arm]; d = np.linalg.norm(r, axis=1); lo, hi = .88 * .553, .985 * .553; w = P[arm] + r * (np.where(d > lo, lo + (hi - lo) * (1 - np.exp(-(np.maximum(d, lo) - lo) / (hi - lo))), d) / d)[:, None]  # 伸びきる手前でやわらかく止める。伸びきると、ひじが1コマで急に開く
        U, F, far = limb(P[arm], w, pole, .295, .258, False)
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
        if m.LOOP: R = [(r[0] + c * m.END, *r[1:]) for c in (-1, 0, 1) for r in rows[:-1]]; T = np.arange(-n + 1, 2 * n - 1) / FPS; v = blur(curve([r[0] for r in R], [np.ravel(r[1:]) for r in R], np.clip(T, R[0][0], R[-1][0])), s * m.SOFT)[n - 1:2 * n - 1]; v[-1] = v[0]; return v
        return blur(curve([r[0] for r in rows], [np.ravel(r[1:]) for r in rows], t), s * m.SOFT)

    def recoil(times):
        out = np.zeros(n)  # 3コマかけて立ち上がり、なめらかにもどる。1コマで跳ねさせると、腕がふるえて見える
        for s in times:
            for c in ((-1, 0, 1) if m.LOOP else (0,)): x = t - s - c * m.END; out += np.where(x >= -1e-6, (lambda u: u * u * (3 - 2 * u))(np.clip(x * FPS / 3, 0, 1)) * np.exp(-np.maximum(x - 2 / FPS, 0) / .036), 0)
        return np.minimum(out, 1.2)
    th = track(m.TURN, 1.2)[:, 0]; b = track(m.BODY, 1.2); hd = track(m.HEAD, 1.6); sh = track(m.SHOULDER, 2.); g = track(m.GUNS, .9); go = track(m.GO, 1.2)[:, 0]; G, P, note = {}, {}, []; beat = np.cos(10 * np.pi * (t - .035)); g[:, 2] += m.PUMP[0] * beat; g[:, 8] -= m.PUMP[0] * beat; b[:, 4] += m.PUMP[1] * beat; kr, kl = recoil(m.KICK_R), recoil(m.KICK_L); b[:, 4] += 2.6 * (kl - kr); b[:, 5] -= 1.1 * (kl + kr)
    if not m.LOOP: b[:, 3] = np.interp(t + .020, t, b[:, 3]); b[:, 4] = np.interp(t - .010, t, b[:, 4]); hd = np.stack([np.interp(t - .020, t, c) for c in hd.T], 1)  # 腰が先に動き、胸、頭の順に遅れてつづく
    hip, chest, lean = b[:, 3], b[:, 4], b[:, 5]  # 0.2秒で左右ひと組
    P['Hips'] = S.base['Hips'][0] * [0, 1, 0] + b[:, :3]
    G['Hips'] = qmul(yaw(th + hip), roll(-b[:, 6] * .4)); G['Spine'] = qmul(yaw(th + WAIST), pitch(0 * th + BA[5] / 2)) if m.STILL else qmul(yaw(th + (hip + chest) / 2), qmul(roll(-b[:, 6] * .7), pitch(lean / 2))); G['Chest'] = qmul(yaw(th + chest), qmul(roll(-b[:, 6]), pitch(lean))); G['Helmet'] = qmul(yaw(th + hd[:, 0]), qmul(roll(hd[:, 1]), pitch(hd[:, 2] + lean * .35)))
    for c, p in (('Spine', 'Hips'), ('Chest', 'Spine'), ('Helmet', 'Chest'), ('ClavicleL', 'Chest'), ('ClavicleR', 'Chest'), ('ArmL', 'ClavicleL'), ('ArmR', 'ClavicleR'), ('ThighL', 'Hips'), ('ThighR', 'Hips')):
        if c.startswith('Clav'): e = -1 if c[-1] == 'L' else 1; G[c] = qmul(G['Chest'], qmul(yaw(-e * sh[:, 1]), roll(e * sh[:, 0])))
        P[c] = P[p] + rot(G[p], bind[c] - bind[p])
    feet(S, G, P, (track(m.RIGHT, 1.), track(m.LEFT, 1.)), th, hip, note); pole = track([(r[0], *unit(np.array(r[1:4])), *unit(np.array(r[4:]))) for r in m.ELBOW], 3)
    for a, q, times, e in (('L', g[:, :6], m.KICK_R, pole[:, :3]), ('R', g[:, 6:], m.KICK_L, pole[:, 3:])):
        kick = recoil(times); bore, top = aim(th + q[:, 3], q[:, 4] + kick * m.POWER[1], q[:, 5]); note.append(S.hand(G, P, a, P['Chest'] + rot(yaw(th), q[:, :3] + [0, .10, 0] + np.outer(kick * (m.POWER[2] if len(m.POWER) > 2 else 0), [0, 1, 0])) - bore * (kick * m.POWER[0])[:, None], bore, top, rot(yaw(th), e)))
    P['Hips'] = P['Hips'] + v3(0 * go, 0 * go, go); print(f'{m.NAME:10}', ' | '.join(note), f'腰の高さ {P["Hips"][:, 1].min():.2f}〜{P["Hips"][:, 1].max():.2f}'); out = S.channels(t, G, P)
    if m.FLIP: f = track(m.FLIP, 1.5)[:, 0]; T, q = out['Hips', 'rotation']; out['Hips', 'rotation'] = (T, steady(qmul(qmul(yaw(th), qmul(pitch(f), yaw(-th))), q)))
    for bone, w in (('GunL', m.TWIRL_R), ('GunR', m.TWIRL_L)):  # 骨の名前の L は本人の右手
        if w: u = np.clip((t - w[0]) / (w[1] - w[0]), 0, 1); a = np.radians(-360 * w[2] * u * u * (3 - 2 * u)) / 2; x = rot(k.qinv(rig.B0), np.array([1., 0, 0])); out[bone, 'rotation'] = (t, steady(np.c_[np.sin(a)[:, None] * x, np.cos(a)]))
    return out


def stride(rig, S, name, turn):
    """撃ちながら動く足。turn: 進む向き（0 = 前、左回りに 度）。腰を進む向きへひねって走り、みぞおちから上は前を向いたまま残す。
    後ろへは、腰を前へ向けたまま下がる。地面についた足は PACE の速さで後ろへ動くので、同じ速さで進めると足がすべらない"""
    k = S.k; n = int(round(STEP * FPS / 2)) * 2 + 1; t = np.linspace(0, STEP, n); u = t / STEP; G, P, note = {}, {}, []; one = np.ones(n); on = .32; reach = PACE * STEP * on / 2
    off = (turn + 180) % 360 - 180; back = abs(off) > 100; psi = np.clip((off - np.sign(off) * 180 if back else off) * .74, -62, 62) + (HIP * .5 if off in (0, -180) else 0); way = np.radians(off); w = np.radians(psi); side = abs(np.sin(way))
    P['Hips'] = S.base['Hips'][0] * [0, 1, 0] + v3(0 * u, DIP + .013 * np.cos(4 * np.pi * (u + .07)), 0 * u); G['Hips'] = k.qmul(yaw(psi + 7 * np.cos(2 * np.pi * (u - .03)) * (-1 if back else 1)), k.qmul(roll(-3 * np.sin(2 * np.pi * (u + .05))), pitch(one * (0 if back else 4))))  # 踏み出す足の側の腰が前へ出て、体重の乗った足の側が少し上がる
    lean = 5.; G['Spine'] = k.qmul(yaw(one * WAIST), pitch(one * BA[5] / 2)); G['Spine'] = k.qmul(k.qmul(roll(one * -lean * np.sin(way)), pitch(one * (lean if not back else -lean * .4) * np.cos(way) * (1 if not back else -1))), G['Spine'])
    P['Spine'] = P['Hips'] + k.rot(G['Hips'], S.bind['Spine'] - S.bind['Hips'])
    for c in ('ThighL', 'ThighR'): P[c] = P['Hips'] + k.rot(G['Hips'], S.bind[c] - S.bind['Hips'])
    rows = []
    for lat, toe, ph in ((-.092, -4, 0.), (.092, 4, .5)):  # 足は腰の幅、つま先はほぼ進む向き。広げるとがに股に、せばめると内股に見える
        T = np.arange(-n + 1, 2 * n - 1) / (n - 1); x = (T + ph) % 1; s = np.clip((x - on) / (1 - on), 0, 1); go = np.where(x < on, 1 - 2 * x / on, -1 + 2 * (s * s * (3 - 2 * s))); lift = (.12 if back else .22) * np.sin(np.pi * s ** (1.1 if back else .8)) ** 1.1
        heel = np.where(x < on, 26 * np.clip(1 - x / on / .5, 0, 1), 26 * s + 12 * np.sin(np.pi * s)) if back else np.where(x < on, 40 * np.clip(x / on - .45, 0, 1) / .55, 40 + 22 * np.sin(np.pi * s) - 40 * s); go = go + (.055 if back else -.055) / reach  # 前へは体の後ろまで地面をけり、後ろへはつま先から遠くへ着く
        f = np.stack([lat * np.cos(w) + np.sin(way) * reach * go, -lat * np.sin(w) + np.cos(way) * reach * go, lift, psi + toe + 0 * go, heel], 1); f = blur(f, .7)[n - 1:2 * n - 1]; f[-1] = f[0]; rows.append(f)
    feet(S, G, P, rows, 0 * u, one * psi, note, out=.07); print(f'{name:8}', f'腰 {psi:4.0f}度', ' | '.join(note)); out = S.channels(t, G, P)
    for c, (T, v) in out.items(): v[-1] = v[0]
    return out



def build_run(rig, stance, S):
    """走る。体と足は KAGERO の走りと同じ（秒速 6.2m で足がすべらない）。両手の銃を下げたまま、腕を大きく振る"""
    k = S.k; ready = SimpleNamespace(qmul=k.qmul, qinv=k.qinv, rot=k.rot, GRIP=k.GRIP, BLADE=unit(np.array([-.16, -.56, .81])), LEFT_FINGERS={}); src = run.build(rig, stance, ready); t = src['Hips', 'translation'][0]; n = len(t)
    W = rig.world({c: (v[1] if len(v[1]) == n else np.repeat(v[1][:1], n, 0)) for c, v in src.items()}, n); G = {c: k.qmul(W[c][1], k.qinv(S.q0)) for c, kind in src if kind == 'rotation'}; P = {c: W[c][0].copy() for c in W}; u = 2 * np.pi * t / t[-1]; one = np.ones(n); note = []
    for a, e, ph in (('L', -1, np.pi), ('R', 1, 0.)):  # 右腕は左足と、左腕は右足といっしょに前へ
        s = np.cos(u - .25 + ph); bore, top = aim(e * (26 - 10 * s), -38 + 20 * s, e * -24 * one); hold = P['Chest'] + v3(e * (.400 - .050 * np.maximum(s, 0)), -.255 + .05 * s, -.010 + .150 * s)
        note.append(S.hand(G, P, a, hold, bore, top, np.tile(unit(np.array([e * .55, -.35, -.80])), (n, 1))))
    print('Run       ', ' | '.join(note)); out = S.channels(t, G, P)
    for c, (T, v) in out.items(): v[-1] = v[0] * (1 if c[1] == 'translation' else np.sign(v[0] @ v[-1]))
    return out


def build_all(rig, stance, k):
    S = Twin(rig, stance, k); out = {m.NAME: build(rig, S, m) for m in MOVES}; out['Run'] = build_run(rig, stance, S)
    for i in range(8): out[f'Stride{i}'] = stride(rig, S, f'Stride{i}', 45 * i)  # 0 = 前、左回りに 45度ずつ
    return out
