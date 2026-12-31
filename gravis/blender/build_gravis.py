"""GRAVIS の体を作り直して Gravis.glb に書き戻す。

骨組み・動き・マフラーは今の Gravis.glb のものをそのまま使うので、何度実行しても同じ結果になる。
  blender -b --python gravis/blender/build_gravis.py
"""
import io, json, struct, sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).parent))
from armor_kit import *  # noqa
import armor_textures as tex

GLB = Path(__file__).parents[1] / 'Gravis.glb'
OUT = Path(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv else GLB
m = Mesh()
V = lambda *a: np.array(a, float)

# ---------- 胴 ----------
torso = loft([(.862, 0, .002, .070, .062, .070, 2), (.90, 0, 0, .118, .092, .100, 2.2), (.97, 0, 0, .164, .110, .122, 2.3), (1.04, 0, 0, .158, .107, .112, 2.4), (1.10, 0, 0, .139, .101, .101, 2.4),
              (1.18, 0, 0, .150, .109, .106, 2.4), (1.28, 0, 0, .188, .128, .127, 2.4), (1.37, 0, 0, .217, .143, .141, 2.5), (1.45, 0, 0, .218, .138, .140, 2.5),
              (1.51, 0, 0, .178, .110, .118, 2.3), (1.56, 0, 0, .112, .084, .092, 2.1), (1.60, 0, 0, .080, .072, .078, 2)])
m.tube('Suit', 'Torso', torso, .862, 1.60, 28, 44, cap=.03, mirror=False)
neck = loft([(1.52, 0, 0, .082, .078, .084, 2), (1.60, 0, .004, .066, .064, .068, 2), (1.72, 0, .008, .062, .060, .064, 2)])
m.tube('Rubber', 'Chest', neck, 1.53, 1.71, 20, 20, h=lambda u, v: .0022 * np.cos((v - 1.53) * 2 * np.pi / .018), mirror=False)

crease = lambda c, w, h: lambda u, v: h * (1 - np.sqrt(((u - c) / w) ** 2 + .0012))
fold = lambda t, w, h: h * (1 - np.sqrt((t / w) ** 2 + .0012))
# 胸
m.plate('Indigo', 'Chest', torso, [(4, 1.312), (4, 1.332), (17, 1.345), (27, 1.376), (28, 1.424), (20, 1.460), (30, 1.474), (52, 1.462), (71, 1.424), (64, 1.358), (42, 1.316), (18, 1.304)], .016, bevel=.0045, crown=.010, soft=.02,
        ridge=lambda u, v: .4 * fold(v - 1.382 - .0007 * u, .075, .034), seam=[[(20, 1.396), (74, 1.434)]])
m.plate('Pearl', 'Chest', torso, [(4, 1.456), (17, 1.487), (50, 1.477), (80, 1.436), (96, 1.452), (92, 1.500), (62, 1.522), (30, 1.540), (13, 1.523)], .020, bevel=.005, crown=.007, soft=.014,
        ridge=lambda u, v: fold(v - 1.503 + .0004 * u, .04, .009), seam=[[(4, 1.501), (96, 1.465)]])
# 腹。中央を境に、下へ行くほど細くなる6枚
for i, (a, b, w) in enumerate([(1.247, 1.300, 35), (1.183, 1.239, 33), (1.112, 1.175, 30)]):
    m.plate('Carbon', 'Torso', torso, [(2.5, a + .010), (2.5, b), (w * .55, b + .004), (w, b - .008), (w - 1, a + .008), (w * .62, a - .003)], .009, bevel=.0035, crown=.008, soft=.018)
# わき腹
m.plate('Indigo', 'Torso', torso, [(40, 1.236), (45, 1.292), (66, 1.338), (84, 1.345), (86, 1.262), (74, 1.214), (56, 1.196)], .010, bevel=.004, crown=.007, soft=.02)
m.plate('Indigo', 'Torso', torso, [(37, 1.120), (39, 1.222), (56, 1.183), (75, 1.200), (86, 1.240), (88, 1.150), (70, 1.106), (50, 1.098)], .009, bevel=.004, crown=.006, soft=.02)
# 背中（遊ぶ人がいちばん長く見るところ）
m.plate('Indigo', 'Chest', torso, [(175, 1.342), (175, 1.352), (160, 1.366), (147, 1.396), (146, 1.446), (155, 1.480), (175, 1.498), (150, 1.507), (124, 1.476), (107, 1.432), (112, 1.392), (134, 1.352), (160, 1.340)], .016, bevel=.0045, crown=.013, soft=.03,
        ridge=lambda u, v: fold(v - 1.388 - .0010 * (180 - u), .08, .015), seam=[[(178, 1.390), (104, 1.464)]])
m.plate('Pearl', 'Chest', torso, [(171, 1.312), (170, 1.334), (136, 1.340), (108, 1.380), (99, 1.424), (94, 1.424), (99, 1.366), (128, 1.318)], .016, bevel=.0045, crown=.004, soft=.01)
m.plate('Carbon', 'Torso', torso, [(170, 1.148), (171, 1.300), (130, 1.306), (99, 1.350), (92, 1.340), (94, 1.250), (106, 1.176), (140, 1.128)], .009, bevel=.0035, crown=.007, soft=.025,
        ridge=lambda u, v: .004 * np.cos((v + .0009 * (180 - u)) * 2 * np.pi / .046))
for i, y in enumerate(np.linspace(1.135, 1.312, 6)):
    w = 7.5 + i * .5
    m.plate('Titanium', 'Torso', torso, [(180 - w, y + .003), (180 - w * .6, y + .013), (180 + w * .6, y + .013), (180 + w, y + .003), (180 + w * .45, y - .012), (180 - w * .45, y - .012)], .015, bevel=.0035, corner=.004, mirror=False)
    if i % 2: m.plate('Ion', 'Torso', torso, [(180 - 1.5, y - .006), (180 - 1.5, y + .008), (180 + 1.5, y + .008), (180 + 1.5, y - .006)], .004, .0145, .0015, corner=.0015, step=.02, mirror=False)
# 腰
m.plate('Titanium', 'Hips', torso, [(15, 1.047), (15, 1.079), (60, 1.082), (87, 1.084), (87, 1.056), (60, 1.052)], .011, bevel=.004, crown=.002)
m.plate('Titanium', 'Hips', torso, [(93, 1.056), (93, 1.084), (130, 1.084), (178.5, 1.086), (178.5, 1.050), (130, 1.054)], .011, bevel=.004, crown=.002)
m.plate('Pearl', 'Hips', torso, [(0, 1.036), (9, 1.044), (13, 1.066), (8, 1.090), (0, 1.095)], .021, bevel=.005, crown=.004, soft=.01, sym=True, mirror=False)
m.plate('Ion', 'Hips', torso, [(0, 1.054), (4, 1.067), (0, 1.080)], .003, .0245, .0015, corner=.001, sym=True, step=.02, mirror=False)
m.plate('Indigo', 'Hips', torso, [(0, .914), (10, .932), (20, .985), (27, 1.040), (11, 1.036), (0, 1.028)], .011, bevel=.004, crown=.007, soft=.02, sym=True, mirror=False)
m.plate('Pearl', 'Hips', torso, [(66, 1.040), (112, 1.042), (110, .985), (97, .945), (84, .936), (70, .975)], .014, bevel=.0045, crown=.007, soft=.018, ridge=crease(90, 60, .008))
m.plate('Carbon', 'Hips', torso, [(118, 1.042), (176, 1.040), (176, 1.000), (160, .985), (138, .978), (122, .992)], .009, bevel=.0035, crown=.004, soft=.015)


# 胸と背中の動力炉
def reactor(z, r, y, d, bone='Chest'):
    o, a = V(0, y, z), V(0, 0, d)
    m.lathe('Titanium', bone, o, a, [(r * 1.0, -.03), (r * 1.0, .006), (r * .93, .013), (r * .80, .013), (r * .76, .008), (r * .76, -.004)], 44, mirror=False)
    m.lathe('Ion', bone, o, a, [(r * .765, .0035), (r * .70, .0065), (r * .655, .0035)], 44, mirror=False)
    m.lathe('Visor', bone, o, a, [(r * .67, .001), (r * .64, .0085), (r * .45, .0125), (r * .22, .0145), (.0004, .0152)], 44, mirror=False)
    flat = plane(o + a * .0125, X, Y, a, bend=1.0)
    for k in range(3):  # 重力の渦
        t = np.radians(np.linspace(0, 86, 10) + 120 * k + 20); w = np.sin(np.linspace(.12, np.pi, 10)) ** .8 * r * .060; c = np.linspace(.50, .33, 10) * r
        pts = [((c + w)[i] * np.cos(q), (c + w)[i] * np.sin(q)) for i, q in enumerate(t)] + [((c - w)[i] * np.cos(q), (c - w)[i] * np.sin(q)) for i, q in reversed(list(enumerate(t)))]
        m.plate('Ion', bone, flat, pts, .003, 0, .001, corner=.0008, step=.006, mirror=False)
    m.lathe('Pearl', bone, o, a, [(r * .20, .010), (r * .19, .018), (r * .13, .0205), (.0004, .021)], 32, mirror=False)


reactor(.160, .066, 1.400, 1)
reactor(-.158, .080, 1.424, -1)


# ---------- 頭 ----------
HC = V(0, 1.785, -.004)


def head(d):
    x, y, z = d[..., 0], d[..., 1], d[..., 2]; low = np.clip(-y, 0, 1)
    P = np.stack([x * .124 * (1 - .30 * low ** 1.5 * (.5 + .5 * np.tanh(3 * z)) - .16 * low ** 2), y * np.where(y > 0, .160, .166),
                  z * (.155 - .010 * np.tanh(3 * z)) * (1 - .34 * low ** 1.7 * (.5 - .5 * np.tanh(4 * z))) - .020 * np.clip(y, 0, 1) ** 2], -1)
    return HC + P


face = dome(head, HC, Z, Y); ear = dome(head, HC, X, Y); top = dome(head, HC, V(0, .92, -.12), -Z)
t, l = np.meshgrid(np.linspace(0, 2 * np.pi, 49), np.linspace(-1.5605, 1.5605, 27))
D = np.stack([np.sin(l), np.cos(l) * np.sin(t), np.cos(l) * np.cos(t)], -1); e = 1e-3
Dt = np.stack([np.sin(l), np.cos(l) * np.sin(t + e), np.cos(l) * np.cos(t + e)], -1); Dl = np.stack([np.sin(l + e), np.cos(l + e) * np.sin(t), np.cos(l + e) * np.cos(t)], -1)
P = head(D); N = unit(np.cross(head(Dt) - P, head(Dl) - P)); N *= np.sign((N * (P - HC)).sum(-1, keepdims=True))
m.grid('Indigo', 'Helmet', P, N, np.dstack([t * .14, l * .13]), mirror=False)
# 目もと: 黒いガラスの上に、つり上がった光の刃
m.plate('Visor', 'Helmet', face, [(0, 27), (30, 30), (62, 31), (84, 22), (86, 9), (66, -6), (40, -14), (16, -25), (0, -29)], .0075, .001, .004, crown=.004, soft=.02, sym=True, corner=.012, mirror=False)
m.plate('Ion', 'Helmet', face, [(0, -13), (12, -6.5), (38, 6), (70, 19), (73, 15), (62, 6), (38, -3.5), (14, -15), (0, -21)], .0028, .0112, .0012, sym=True, corner=.003, step=.008, mirror=False)
# ひたいから後ろへ抜ける稜線
m.plate('Pearl', 'Helmet', top, [(0, -76), (7, -66), (10, -30), (8, 20), (5, 62), (0, 84)], .013, .001, .0045, sym=True, corner=.010, ridge=crease(0, 11, .011), seam=[[(0, -72), (0, 80)]], mirror=False)
m.plate('Indigo', 'Helmet', top, [(14, -61), (34, -48), (50, -14), (45, 24), (24, 52), (10, 62), (13, 22), (15, -28)], .008, .001, .004, crown=.005, soft=.02)
# ほほ・あご
m.plate('Pearl', 'Helmet', face, [(23, -29), (44, -19), (69, -10), (90, 3), (98, -8), (88, -30), (62, -52), (34, -66), (21, -56)], .012, .001, .0045, crown=.006, soft=.016, ridge=lambda u, v: fold(v + 27 - (u - 60) * .55, 34, .013), seam=[[(24, -47), (96, -7)]])
m.plate('Titanium', 'Helmet', face, [(0, -36), (14, -32), (19, -38), (18, -57), (12, -70), (0, -74)], .014, .001, .0045, crown=.004, soft=.012, sym=True, ridge=crease(0, 26, .010), seam=[[(0, -72), (0, -37)]], mirror=False)
for v0 in (-44, -51, -58): m.plate('Rubber', 'Helmet', face, [(4.5, v0), (14.5, v0 + 3), (14, v0 - .4), (5, v0 - 3)], .0012, .018, .0008, corner=.0015, step=.01, ridge=crease(0, 26, .010))
# 後頭部。うなじを守る板と、放熱の溝
rear = dome(head, HC, -Z, Y)
m.plate('Pearl', 'Helmet', rear, [(-74, -8), (-40, -20), (0, -26), (40, -20), (74, -8), (66, -34), (40, -52), (0, -60), (-40, -52), (-66, -34)], .011, .001, .0045, crown=.004, soft=.014, ridge=lambda u, v: fold(v + 36 - np.abs(u) * .16, 26, .008), seam=[[(-70, -24), (0, -36), (70, -24)]], mirror=False)
m.plate('Carbon', 'Helmet', rear, [(12, -16), (40, -11), (72, 2), (64, 20), (34, 12), (12, 8)], .006, .001, .003, crown=.003, soft=.012)
m.plate('Ion', 'Helmet', rear, [(-9, -40), (0, -44), (9, -40), (9, -43), (0, -47), (-9, -43)], .003, .0165, .0012, corner=.001, step=.01, mirror=False)
# 耳の円盤と、後ろへ流れる羽根
eo = V(.1175, 1.772, -.018); ea = unit(V(1, .02, -.10))
m.lathe('Titanium', 'Helmet', eo, ea, [(.040, -.02), (.040, .006), (.036, .011), (.027, .011), (.025, .007), (.025, .002)], 40)
m.lathe('Ion', 'Helmet', eo, ea, [(.0252, .005), (.0225, .008), (.0195, .005)], 40)
m.lathe('Pearl', 'Helmet', eo, ea, [(.0195, .003), (.0185, .010), (.012, .0125), (.0004, .013)], 32)
fin = plane(V(.129, 1.79, -.02), unit(V(.05, .10, -.985)), unit(V(.34, .93, .10)), unit(V(.93, -.34, .02)), bend=.25)
m.plate('Pearl', 'Helmet', fin, [(-.050, .012), (-.012, .036), (.060, .070), (.168, .128), (.118, .066), (.060, .024), (.022, .004), (-.020, -.006)], .009, 0, .004, corner=.004, crown=.004, soft=.01, back=True)
m.plate('Ion', 'Helmet', fin, [(.030, .021), (.066, .043), (.112, .082), (.070, .040), (.034, .017)], .002, .0125, .0008, corner=.001, step=.01)
m.plate('Indigo', 'Helmet', fin, [(.020, -.012), (.060, .010), (.128, .040), (.082, -.004), (.040, -.028)], .007, -.002, .003, corner=.003, back=True)

# ---------- 脚 ----------
hx = .109
thigh = loft([(.49, hx, 0, .050, .052, .052, 2.1), (.56, hx, .002, .059, .063, .060, 2.2), (.66, hx, .003, .069, .077, .071, 2.3), (.78, hx, .002, .081, .089, .085, 2.3),
              (.88, hx, 0, .087, .092, .095, 2.3), (.96, hx - .002, 0, .084, .086, .096, 2.2), (1.03, hx - .006, 0, .066, .066, .080, 2.1)])
m.tube('Suit', 'ThighR', thigh, .50, 1.02, 14, 28, cap=.03)
m.plate('Indigo', 'ThighR', thigh, [(-36, .700), (-34, .810), (-14, .892), (16, .905), (48, .880), (66, .800), (60, .690), (36, .632), (0, .616), (-22, .640)], .013, bevel=.0045, crown=.009, soft=.03, ridge=lambda u, v: fold(u - 16 - (v - .76) * 90, 52, .017), seam=[[(3, .620), (28, .900)]])
m.plate('Pearl', 'ThighR', thigh, [(72, .820), (60, .893), (92, .915), (118, .880), (112, .770), (90, .668), (74, .650), (78, .740)], .012, bevel=.0045, crown=.005, soft=.014, ridge=crease(92, 50, .010), seam=[[(92, .670), (92, .912)]])
m.plate('Carbon', 'ThighR', thigh, [(124, .850), (150, .876), (214, .860), (226, .760), (206, .648), (160, .625), (118, .650), (122, .760)], .009, bevel=.0035, crown=.010, soft=.035)
knee = V(hx, .54, 0)
m.sphere('Rubber', 'ShinR', knee, .0605, ribs=15, depth=.035)
shin = loft([(.07, hx, 0, .040, .044, .044, 2.1), (.14, hx, 0, .043, .047, .047, 2.1), (.22, hx, -.002, .051, .053, .064, 2.2), (.32, hx, -.006, .060, .058, .084, 2.2),
             (.42, hx, -.004, .062, .060, .082, 2.2), (.49, hx, 0, .056, .058, .062, 2.1), (.54, hx, 0, .046, .048, .046, 2)])
m.tube('Suit', 'ShinR', shin, .07, .535, 14, 26, cap=.02)
keel = crease(0, 44, .022)
m.plate('Pearl', 'ShinR', shin, [(0, .128), (24, .146), (42, .205), (58, .318), (40, .345), (18, .330), (0, .310)], .013, bevel=.0045, crown=.003, soft=.012, sym=True, ridge=keel, seam=[[(0, .130), (0, .31)]])
m.plate('Pearl', 'ShinR', shin, [(0, .318), (18, .338), (40, .353), (60, .326), (64, .430), (48, .470), (24, .452), (0, .438)], .016, bevel=.0045, crown=.003, soft=.012, sym=True, ridge=keel, seam=[[(0, .32), (0, .436)]])
m.plate('Ion', 'ShinR', shin, [(70, .250), (67, .270), (74, .425), (79, .440), (80, .420), (76, .262)], .005, .003, .002, corner=.002, step=.014)
m.plate('Indigo', 'ShinR', shin, [(84, .270), (90, .440), (122, .468), (172, .452), (172, .300), (160, .215), (118, .180), (88, .205)], .012, bevel=.0045, crown=.010, soft=.028, ridge=lambda u, v: fold(v - .372 - .0008 * (u - 130), .12, .014), seam=[[(84, .335), (174, .407)]])
m.plate('Indigo', 'ShinR', shin, [(276, .270), (270, .440), (238, .468), (188, .452), (188, .300), (200, .215), (242, .180), (272, .205)], .012, bevel=.0045, crown=.010, soft=.028, ridge=lambda u, v: fold(v - .372 - .0008 * (230 - u), .12, .014), seam=[[(276, .335), (186, .407)]])
m.plate('Ion', 'ShinR', shin, [(176.5, .312), (176.5, .428), (183.5, .428), (183.5, .312)], .004, .003, .002, corner=.002, step=.014)
half = lambda L: [((x * k, y, z), d) for (x, y, z), d in L for k in ((1, -1) if x else (1,))]
kshape = lambda g: facets(knee, half([((.42, .50, 1), .076 + g), ((.42, -.42, 1), .075 + g), ((1, .0, .42), .064 + g), ((.3, 1, .3), .088 + g), ((.3, -1, .3), .082 + g)]))
kd = lambda g: dome(kshape(g), knee, V(0, .06, 1), Y)
m.plate('Indigo', 'ShinR', kd(-.004), [(0, 74), (16, 62), (47, 32), (54, -6), (32, -44), (0, -57)], .009, 0, .004, sym=True, corner=.004, step=.011, seam=[[(0, -54), (0, 70)]])
m.plate('Pearl', 'ShinR', kd(0), [(0, 63), (11, 49), (36, 24), (42, 2), (22, -29), (0, -42)], .010, .003, .0035, sym=True, corner=.004, step=.009, seam=[[(0, -40), (0, 60)], [(-40, 2), (0, 3)], [(0, 3), (40, 2)]])
kh = V(hx + .056, .54, 0)
m.lathe('Titanium', 'ShinR', kh, X, [(.030, -.02), (.030, .006), (.026, .011), (.014, .011), (.012, .007), (.0004, .007)], 36)

# ---------- 足 ----------
ank = V(hx, .10, 0)
m.sphere('Rubber', 'BootR', ank, .049)
boot = loft([(-.083, 0, .055, .026, .034, .030, 2.4), (-.070, 0, .055, .039, .050, .034, 2.6), (-.035, 0, .056, .047, .066, .036, 2.6), (.005, 0, .056, .050, .068, .036, 2.6), (.045, 0, .052, .051, .056, .032, 2.7),
             (.090, 0, .046, .055, .044, .026, 2.8), (.135, 0, .043, .057, .034, .023, 2.8), (.175, 0, .040, .050, .027, .020, 2.7), (.203, 0, .038, .034, .016, .018, 2.4)], axis=Z, front=Y, side=X, origin=(hx, 0, 0))
m.tube('Suit', 'BootR', boot, -.083, .203, 14, 26, cap=.012)
collar = loft([(.085, hx, -.004, .052, .060, .056, 2.3), (.125, hx, -.004, .052, .056, .056, 2.2), (.168, hx, -.004, .056, .058, .062, 2.2), (.185, hx, -.004, .058, .060, .066, 2.2)])
m.tube('Carbon', 'BootR', collar, .088, .160, 6, 28, cap=.008)
m.plate('Indigo', 'BootR', collar, [(98, .100), (90, .150), (120, .176), (180, .192), (240, .176), (270, .150), (262, .100), (220, .084), (140, .084)], .009, bevel=.0035, crown=.006, soft=.015)
tc = V(hx + .001, .045, .132)
toe = dome(facets(tc, half([((0, 1, .30), .043), ((.75, .9, .25), .052), ((0, .30, 1), .070), ((.62, .22, 1), .067), ((1, .12, .05), .055)]), 14), tc, V(0, .5, 1), Y)
m.plate('Pearl', 'BootR', toe, [(0, 90), (34, 86), (66, 58), (88, 26), (93, -6), (62, -28), (32, -38), (0, -41)], .008, .001, .0035, sym=True, corner=.004, step=.0095, seam=[[(0, -39), (0, 88)]])
m.plate('Indigo', 'BootR', boot, [(-52, .004), (-34, .030), (0, .040), (34, .030), (52, .004), (66, .050), (60, .088), (38, .094), (0, .086), (-38, .094), (-60, .088), (-66, .050)], .010, bevel=.004, crown=.003, soft=.012, ridge=crease(0, 60, .010), seam=[[(0, .042), (0, .084)]])
heel = dome(ball((hx, .064, -.034), (.052, .052, .054)), (hx, .064, -.034), -Z, Y)
m.plate('Pearl', 'BootR', heel, [(0, 46), (30, 40), (66, 14), (70, -30), (34, -40), (0, -42)], .008, .001, .004, sym=True, crown=.004, soft=.012)
m.plate('Ion', 'BootR', heel, [(0, 10), (16, 12), (17, 5), (0, 2)], .003, .0135, .0015, sym=True, corner=.0015, step=.012)
sole = [(-.022, -.080), (.022, -.080), (.043, -.058), (.046, -.010), (.047, .045), (.058, .100), (.060, .145), (.046, .190), (.018, .2105), (-.018, .2105), (-.044, .190), (-.056, .145), (-.054, .100), (-.045, .045), (-.045, -.010), (-.043, -.058)]
for mat, y, th, grow in (('Rubber', .003, .014, 1.03), ('Pearl', .015, .017, 1.0)):
    m.plate(mat, 'BootR', plane((hx, y, 0), X, Z, Y), [(a * grow, b if grow == 1 else b * 1.012) for a, b in sole], th, 0, .004, corner=.014)
m.plate('Rubber', 'BootR', plane((hx, .0032, 0), X, Z, -Y), [(a * 1.0, b) for a, b in sole], .0032, 0, .001, corner=.014, step=.05)
ao = V(hx + .050, .108, -.006); aa = unit(V(1, .05, 0))
m.lathe('Titanium', 'BootR', ao, aa, [(.034, -.02), (.034, .006), (.030, .012), (.023, .012), (.021, .007), (.021, .002)], 40)
m.lathe('Ion', 'BootR', ao, aa, [(.0215, .005), (.0185, .009), (.0155, .005)], 40)
m.lathe('Visor', 'BootR', ao, aa, [(.0157, .004), (.014, .008), (.0004, .010)], 28)

# ---------- 腕 ----------
ax = .285; sh = V(ax, 1.477, 0)
upper = loft([(1.16, ax, 0, .042, .044, .044, 2.1), (1.22, ax, 0, .050, .053, .052, 2.2), (1.30, ax, 0, .060, .065, .063, 2.2), (1.39, ax, 0, .065, .069, .067, 2.2), (1.47, ax, 0, .062, .066, .066, 2.1), (1.535, ax, 0, .040, .044, .044, 2)])
m.tube('Suit', 'ArmR', upper, 1.165, 1.535, 10, 24, cap=.022)
m.sphere('Rubber', 'ArmR', sh, .074)
armfold = lambda u, v: fold(u - 90, 76, .012) + fold(v - 1.318, .10, .008)
m.plate('Indigo', 'ArmR', upper, [(30, 1.300), (34, 1.372), (90, 1.392), (146, 1.372), (150, 1.300), (128, 1.248), (90, 1.226), (52, 1.248)], .011, bevel=.004, crown=.005, soft=.018, ridge=armfold, seam=[[(90, 1.228), (90, 1.390)], [(34, 1.318), (88, 1.318)], [(92, 1.318), (148, 1.318)]])
# 右腕に機体番号 05（切りぬき文字ふう）。横 0〜1、縦 0〜1 の字を腕に巻く
w, h, k = .27, .17, .10
half0 = [(.5 - k / 2, 1), (.16, 1), (0, .9), (0, .1), (.16, 0), (.5 - k / 2, 0), (.5 - k / 2, h), (w, h), (w, 1 - h), (.5 - k / 2, 1 - h)]
five = [(1, 1), (0, 1), (0, .42), (1 - w, .42), (1 - w, h), (0, h), (0, 0), (.84, 0), (1, .1), (1, .5), (.84, .59), (w, .59), (w, 1 - h), (1, 1 - h)]
for x0, line in ((65, half0), (65, [(1 - a, b) for a, b in half0]), (95, five)):
    m.plate('Pearl', 'ArmR', upper, [(x0 + a * 22, 1.266 + b * .038) for a, b in line], .0014, .0174, .0005, corner=.0006, step=.008, crown=0, ridge=armfold, mirror=False)
m.plate('Carbon', 'ArmR', upper, [(22, 1.262), (20, 1.392), (-40, 1.400), (-62, 1.330), (-40, 1.252), (0, 1.236)], .007, bevel=.0035, crown=.009, soft=.022)
m.plate('Carbon', 'ArmR', upper, [(158, 1.262), (160, 1.392), (214, 1.400), (238, 1.330), (216, 1.252), (180, 1.236)], .007, bevel=.0035, crown=.009, soft=.022)
# 肩: 3枚重ね。外へ張り出す稜線と、後ろへ流れる先端
sd = lambda r: dome(ball(sh, r), sh, V(1, .62, 0), Y)
both = lambda L: [((x, y, z * k), d) for (x, y, z), d in L for k in ((1, -1) if z else (1,))]
sshape = lambda g: facets(sh, both([((1, .42, .42), .099 + g), ((.42, 1, .34), .094 + g), ((1, -.62, .40), .098 + g), ((.28, .22, 1), .101 + g), ((-.7, 1, .3), .100 + g), ((.3, -.8, 1), .108 + g)]))
sf = lambda g: dome(sshape(g), sh, V(1, .62, 0), Y)
m.plate('Indigo', 'ArmR', sf(-.006), [(-64, -20), (-50, -46), (-22, -76), (0, -86), (22, -76), (50, -46), (64, -20), (40, 0), (-40, 0)], .009, 0, .004, corner=.005, step=.012, seam=[[(0, -84), (0, -2)]])
m.plate('Titanium', 'ArmR', sf(-.002), [(-74, 0), (-56, -28), (-24, -55), (0, -65), (24, -55), (56, -28), (74, 0), (44, 14), (-44, 14)], .008, .001, .0035, corner=.005, step=.013, seam=[[(0, -63), (0, 12)]])
# 上の1枚は、面で折った兜の形。後ろの角は少し張り出す
wing = lambda u, v: .016 * np.clip(-(u + 45) / 50, 0, 1) ** 1.5
m.plate('Pearl', 'ArmR', sf(.002), [(-40, 66), (-74, 50), (-100, 28), (-80, 4), (-54, -14), (-24, -36), (0, -47), (24, -36), (52, -14), (76, 6), (82, 28), (62, 52), (34, 66), (0, 71)], .012, .005, .0045, corner=.005, step=.0105,
        ridge=wing, seam=[[(0, -45), (0, 69)]])
m.plate('Indigo', 'ArmR', sf(.002), [(-12, 21), (-24, 26), (-27, 50), (-12, 57), (12, 57), (27, 50), (24, 26), (12, 21), (0, 18)], .0025, .0165, .0015, corner=.003, step=.012, seam=[[(0, 20), (0, 56)]])
m.plate('Ion', 'ArmR', sf(.002), [(-7, -14), (0, -19), (7, -14), (7, -18), (0, -23), (-7, -18)], .003, .0160, .0012, corner=.001, step=.01)

el = V(ax, 1.182, 0)
m.sphere('Rubber', 'ElbowR', el, .0505, ribs=13, depth=.035, nu=32, nv=12)
fore = loft([(.925, ax, 0, .031, .034, .034, 2.2), (.97, ax, 0, .036, .040, .038, 2.2), (1.05, ax, 0, .048, .052, .050, 2.3), (1.12, ax, 0, .053, .057, .056, 2.3), (1.18, ax, 0, .042, .044, .044, 2.1)])
m.tube('Suit', 'ElbowR', fore, .93, 1.175, 9, 24, cap=.015)
m.plate('Pearl', 'ElbowR', fore, [(4, 1.040), (12, 1.120), (48, 1.146), (90, 1.154), (132, 1.146), (168, 1.120), (172, 1.030), (150, .974), (90, .952), (32, .974)], .013, bevel=.0045, crown=.003, soft=.012, ridge=lambda u, v: crease(90, 80, .018)(u, v) + fold(v - 1.090, .12, .008), seam=[[(90, .955), (90, 1.152)], [(8, 1.09), (87, 1.09)], [(93, 1.09), (170, 1.09)]])
m.plate('Indigo', 'ElbowR', fore, [(-6, 1.036), (-4, 1.120), (-50, 1.138), (-90, 1.142), (-130, 1.138), (-178, 1.120), (-180, 1.030), (-150, .976), (-90, .958), (-30, .976)], .010, bevel=.004, crown=.007, soft=.022)
m.plate('Ion', 'ElbowR', fore, [(43, 1.000), (38, 1.020), (40, 1.112), (46, 1.120), (49, 1.105), (49, 1.008)], .003, .0155, .0015, corner=.002, step=.012, ridge=lambda u, v: crease(90, 80, .018)(u, v) + fold(v - 1.090, .12, .008))
m.lathe('Titanium', 'ElbowR', V(ax, .952, 0), -Y, [(.040, -.012), (.045, -.008), (.046, .008), (.041, .013), (.033, .013)], 36)
bl = plane(V(ax + .040, 1.06, -.026), Y, unit(V(.80, 0, -.60)), unit(V(.60, 0, .80)), bend=.2)
m.plate('Titanium', 'ElbowR', bl, [(-.070, .010), (-.020, .030), (.050, .044), (.132, .058), (.088, .026), (.070, .004), (-.050, .0)], .005, -.0025, .0028, corner=.003, back=True)
ed = dome(facets(el, half([((.45, .5, -1), .064), ((.45, -.5, -1), .063), ((1, 0, -.4), .056), ((.3, 1, -.3), .074), ((.3, -1, -.3), .070)])), el, V(.06, 0, -1), Y)
m.lathe('Titanium', 'ElbowR', el + V(.042, 0, 0), X, [(.025, -.02), (.025, .006), (.021, .010), (.012, .010), (.010, .006), (.0004, .006)], 32)
m.plate('Pearl', 'ElbowR', ed, [(0, 58), (14, 46), (42, 12), (32, -28), (0, -50)], .009, 0, .0035, sym=True, corner=.004, step=.009, seam=[[(0, -48), (0, 56)], [(-40, 2), (0, 2)], [(0, 2), (40, 2)]])

# ---------- 手 ----------
hand = loft([(.836, ax, .008, .014, .040, .044, 2.8), (.862, ax, .008, .0185, .045, .047, 3), (.895, ax, .004, .0205, .041, .042, 2.8), (.925, ax, 0, .022, .032, .032, 2.4), (.948, ax, 0, .024, .027, .027, 2.2)])
m.tube('Suit', 'HandR', hand, .838, .948, 8, 24, cap=.009)
m.plate('Pearl', 'HandR', hand, [(48, .862), (90, .850), (132, .862), (128, .905), (112, .926), (68, .926), (52, .905)], .008, bevel=.003, crown=.004, soft=.01, ridge=crease(90, 60, .004))


def digit(bone, base, d, lens, r, side, plates=True):
    """指。内側へ少しずつ曲がる3節"""
    p, a = np.array(base, float), 0
    for j, L in enumerate(lens):
        a = (8, 24, 42)[j]; q = unit(d * np.cos(np.radians(a)) - side * np.sin(np.radians(a))); f = unit(np.cross(q, side)); s = unit(np.cross(f, q)); s = s if s @ side > 0 else -s
        k = r * (1 - .10 * j); seg = loft([(-k * .7, 0, 0, k * .80, k * .85, k * .85, 2.3), (L * .25, 0, 0, k * .98, k, k, 2.5), (L * .75, 0, 0, k * .92, k * .95, k * .95, 2.5), (L + k * .45, 0, 0, k * .72, k * .76, k * .76, 2.2)], axis=q, front=f, side=s, origin=p)
        m.tube('Suit', bone, seg, -k * .7, L + k * .45, 4, 10, cap=k * .6)
        if j < 2: m.plate('Indigo', bone, seg, [(42, L * .08), (90, -L * .04), (138, L * .08), (132, L * .82), (90, L * .95), (48, L * .82)], .0035, 0, .0015, corner=.003, step=.02)
        p = p + q * L


for j, z in enumerate((.056, .024, -.008, -.040)): digit(f'FingerR{j}', (ax, .842, z), -Y, (.037, .028, .020), (.0152, .0158, .0152, .0138)[j], X)
digit('HandR', (ax - .006, .900, .040), unit(V(-.10, -.72, .66)), (.034, .028, .020), .0148, unit(V(.7, .3, .6)))

# ---------- 今の Gravis.glb から、骨組み・動き・マフラーを受けつぐ ----------
raw = GLB.read_bytes(); n = struct.unpack('<I', raw[12:16])[0]; g = json.loads(raw[20:20 + n]); B = raw[28 + n:]
CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8, 5122: np.int16}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def read(i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; c = NC[a['type']]
    d = np.frombuffer(B, CT[a['componentType']], a['count'] * c, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, c)
    return np.maximum(d / 32767., -1).astype(np.float32) if d.dtype == np.int16 else d


names = [g['nodes'][j]['name'] for j in g['skins'][0]['joints']]; J = {n: i for i, n in enumerate(names)}


def torso_weights(P):
    y = P[:, 1]; s = lambda a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((y - a) / (b - a), 0, 1))
    up, mid = s(1.20, 1.31), s(1.04, 1.13); W = np.zeros((len(P), len(names)))
    W[:, J['Chest']] = up; W[:, J['Spine']] = mid * (1 - up); W[:, J['Hips']] = 1 - mid
    return W / W.sum(1, keepdims=True)


groups = {}
for mat, bone, P, N, UV, F in m.parts:
    if bone == 'Torso': W = torso_weights(P)
    else: W = np.zeros((len(P), len(names))); W[:, J[bone]] = 1
    groups.setdefault(mat, []).append((P, N, UV, W, F))
for p in g['meshes'][0]['primitives']:
    name = g['materials'][p['material']]['name']
    if name not in ('Vermilion', 'Scarf edge', 'Scarf'): continue
    P, N = read(p['attributes']['POSITION']).astype(float), read(p['attributes']['NORMAL']).astype(float); q, w = read(p['attributes']['JOINTS_0']), read(p['attributes']['WEIGHTS_0']).astype(float)
    if w.max() > 1.5: w = w / 255
    W = np.zeros((len(P), len(names))); np.add.at(W, (np.arange(len(P))[:, None], q), w); W /= W.sum(1, keepdims=True)
    a = np.arctan2(P[:, 0], P[:, 2]); UV = np.where((P[:, 2] > -.16)[:, None], np.c_[a * .14, P[:, 1] * 1.3], P[:, [0, 2]])
    groups.setdefault('Scarf', []).append((P, N, UV, W, read(p['indices']).reshape(-1, 3).astype(int)))

# ---------- すき間の陰を焼きこむ ----------
allP, allF, k = [], [], 0
for L in groups.values():
    for P, N, UV, W, F in L: allP.append(P); allF.append(F + k); k += len(P)
allP, allF = np.concatenate(allP), np.concatenate(allF)
tree = BVHTree.FromPolygons(allP.tolist(), allF.tolist())
rng = np.random.default_rng(5); i = np.arange(40) + .5; ph = np.pi * (1 + 5 ** .5) * i; cz = np.sqrt(1 - i / 40); HEMI = np.stack([np.cos(ph) * np.sqrt(1 - cz ** 2), np.sin(ph) * np.sqrt(1 - cz ** 2), cz], 1)


def occlusion(P, N, F, reach=.032):
    out = np.ones(len(P)); a = np.where(np.abs(N[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]]); t = unit(np.cross(a, N)); b = np.cross(N, t)
    for i in range(len(P)):
        d = HEMI[:, :1] * t[i] + HEMI[:, 1:2] * b[i] + HEMI[:, 2:] * N[i]; o = Vector(P[i] + N[i] * .0012); s = 0.
        for q in d:
            hit = tree.ray_cast(o, Vector(q), reach)[3]
            if hit is not None: s += 1 - hit / reach
        out[i] = 1 - s / len(d)
    for _ in range(3):  # となりの点とならして、むらを消す
        t, n = out.copy(), np.ones(len(out))
        for a, b in ((0, 1), (1, 2), (2, 0)): np.add.at(t, F[:, a], out[F[:, b]]); np.add.at(n, F[:, a], 1)
        out = t / n
    return out


# ---------- 書き出し ----------
buf, views, acc, seen = bytearray(), [], [], {}


def put(data, target=None):
    if (data, target) in seen: return seen[data, target]  # 同じ中身は1つだけ持つ
    while len(buf) % 4: buf.append(0)
    v = {'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(data)}
    if target: v['target'] = target
    buf.extend(data); views.append(v); seen[data, target] = len(views) - 1; return len(views) - 1


def accessor(a, kind, target=None, norm=False, bounds=False):
    a = np.ascontiguousarray(a); d = {'bufferView': put(a.tobytes(), target), 'componentType': {v: k for k, v in CT.items()}[a.dtype.type], 'count': len(a), 'type': kind}
    if norm: d['normalized'] = True
    if bounds: d['min'], d['max'] = a.reshape(len(a), -1).min(0).tolist(), a.reshape(len(a), -1).max(0).tolist()
    acc.append(d); return len(acc) - 1


def thin(t, v, tol):
    """前後から直線でなぞれるコマを省く（ずれは tol まで）"""
    t = t.ravel(); keep = np.zeros(len(t), bool); keep[[0, -1]] = True; todo = [(0, len(t) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        k = ((t[a + 1:b] - t[a]) / (t[b] - t[a]))[:, None]; e = np.abs(v[a] + (v[b] - v[a]) * k - v[a + 1:b]).max(1); i = int(e.argmax())
        if e[i] > tol: keep[a + 1 + i] = True; todo += [(a, a + 1 + i), (a + 1 + i, b)]
    return t[keep][:, None], v[keep]


for anim in g['animations']:
    for s in anim['samplers']:
        t, v, kind = read(s['input']), read(s['output']), g['accessors'][s['output']]['type']
        if len(t) > 2 and np.ptp(v, 0).max() < 1e-7: t, v = t[[0, -1]], v[[0, -1]]  # 動かない部位は、始めと終わりだけで足りる
        if s.get('interpolation', 'LINEAR') == 'LINEAR' and len(t) > 2 and g['asset'].get('generator') != 'build_gravis.py': t, v = thin(t, v, 2e-4 if kind == 'VEC4' else 5e-5)
        if kind == 'VEC4': v = np.round(np.clip(v, -1, 1) * 32767).astype(np.int16)
        s['input'], s['output'] = accessor(t, 'SCALAR', bounds=True), accessor(v, kind, norm=kind == 'VEC4')
g['skins'][0]['inverseBindMatrices'] = accessor(read(g['skins'][0]['inverseBindMatrices']), 'MAT4')
images = {k: put(v) for k, v in tex.images().items()}
g['images'] = [{'name': k, 'mimeType': 'image/png' if tex.PNG in raw_ else 'image/jpeg', 'bufferView': i} for (k, i), raw_ in zip(images.items(), tex.images().values())]
g['samplers'] = [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}]
g['textures'] = [{'sampler': 0, 'source': i} for i in range(len(images))]
order = list(tex.MATERIALS); g['materials'] = [tex.material(k, list(images)) for k in order]
g['extensionsUsed'] = sorted({e for q in g['materials'] for e in q.get('extensions', {})})
prims, tri, vert = [], 0, 0
for mat in order:
    L = groups[mat]; P, N, UV, W = (np.concatenate([q[i] for q in L]) for i in range(4)); o = np.cumsum([0] + [len(q[0]) for q in L[:-1]]); F = np.concatenate([q[4] + k for q, k in zip(L, o)])
    top4 = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, top4, 1); w8 = np.round(w / w.sum(1, keepdims=True) * 255).astype(int); w8[:, 0] += 255 - w8.sum(1); top4 = np.where(w8 > 0, top4, 0)
    ao = np.ones(len(P)) if mat == 'Ion' else np.clip(.16 + .96 * occlusion(P, N, F), 0, 1)
    c = np.c_[np.repeat(np.round(ao * 255)[:, None], 3, 1), np.full(len(P), 255)].astype(np.uint8)
    prims.append({'attributes': {'POSITION': accessor(P.astype(np.float32), 'VEC3', 34962, bounds=True), 'NORMAL': accessor(unit(N).astype(np.float32), 'VEC3', 34962), 'TEXCOORD_0': accessor((UV * tex.TILES.get(mat, 20)).astype(np.float32), 'VEC2', 34962),
                                 'COLOR_0': accessor(c, 'VEC4', 34962, True), 'JOINTS_0': accessor(top4.astype(np.uint8), 'VEC4', 34962), 'WEIGHTS_0': accessor(w8.astype(np.uint8), 'VEC4', 34962, True)},
                  'indices': accessor(F.ravel().astype(np.uint32 if len(P) > 65535 else np.uint16), 'SCALAR', 34963), 'material': order.index(mat)})
    tri += len(F); vert += len(P); print(f'{mat:9} {len(P):6} 頂点 {len(F):6} 面')
g['meshes'][0]['primitives'] = prims; g['accessors'], g['bufferViews'] = acc, views
while len(buf) % 4: buf.append(0)
g['buffers'] = [{'byteLength': len(buf)}]; g['asset']['generator'] = 'build_gravis.py'
js = json.dumps(g, ensure_ascii=False, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
OUT.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(buf)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(buf), b'BIN\0') + bytes(buf))
print('動き', sum(views[v]['byteLength'] for v in {acc[s[k]]['bufferView'] for q in g['animations'] for s in q['samplers'] for k in ('input', 'output')}) // 1000, 'KB'); print({k: g['bufferViews'][v]['byteLength'] // 1000 for k, v in images.items()}); print('合計', vert, '頂点', tri, '面', OUT.stat().st_size, 'bytes', 'NaN' if not np.isfinite(allP).all() else 'OK')
