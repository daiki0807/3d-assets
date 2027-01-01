"""ゾンビの動き（10種と、走る型だけの「飛びかかり」、大型だけの「構え」「構えを崩される」「大振り」）。角度は度、長さは m。戻り値は 30コマ/秒 の姿勢。

姿勢の部品:
  h* 腰 (hx hy hz ずれ / hp 前傾 / hw 向き / hr 横傾き)、s* 腰の上、c* 胸、n* 頭 (p 前傾 / w 向き / r 横傾き)、jaw 口
  うで a* (f 前へ上げる / b 外へ開く / r 内へひねる / e ひじ / t 手のひらを下へ / h 手首 / w 手首を腕の向きへ曲げる)。最後の L・R が左右（R は +X 側）
  足 f* (x y z 足首のずれ / p つま先下げ / w 向き) と、足の位置を使わないときの t* (f ももを前へ / b 外へ / k ひざ / a 足首)
  ik 1: 足の位置から脚の角度を決める、0: t* を使う。ground 1: 体の一番低い所を地面にそろえる
"""
import numpy as np
from zombie_body import J, JN, SY, SZ, UP, LOW

FPS = 30; rad = np.radians
CH = ['hx', 'hy', 'hz', 'hp', 'hw', 'hr', 'sp', 'sw', 'sr', 'cp', 'cw', 'cr', 'np', 'nw', 'nr', 'jaw', 'ik', 'ground'] + [a + b + s for s in 'LR' for a, b in ('af', 'ab', 'ar', 'ae', 'at', 'ah', 'aw', 'fx', 'fy', 'fz', 'fp', 'fw', 'tf', 'tb', 'tk', 'ta')]
UPB = {'Spine': 'Hips', 'Chest': 'Spine', 'Helmet': 'Chest', 'Jaw': 'Helmet', **{a + s: b + (s if b not in ('Chest', 'Hips') else '') for s in 'LR' for a, b in (('Arm', 'Chest'), ('Elbow', 'Arm'), ('Hand', 'Elbow'), ('Thigh', 'Hips'), ('Shin', 'Thigh'), ('Boot', 'Shin'))}}


def joints(w):
    at = {'Hips': (0, .98, 0), 'Spine': (0, 1.10, 0), 'Chest': (0, 1.271, 0), 'Helmet': (0, 1.555, -.012), 'Jaw': (0, 1.56 + .085 * w['head'], .002)}
    for s, k in (('L', -1), ('R', 1)): at.update({'Arm' + s: (k * w['sx'], SY, SZ), 'Elbow' + s: (k * w['sx'], SY - UP, SZ), 'Hand' + s: (k * w['sx'], SY - UP - LOW, SZ), 'Thigh' + s: (k * w['lx'], .98, 0), 'Shin' + s: (k * w['lx'], .54, 0), 'Boot' + s: (k * w['lx'], .10, 0)})
    return {k: np.array(v, float) for k, v in at.items()}


def R(axis, d):
    c, s = np.cos(rad(d)), np.sin(rad(d)); return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


def quat(m):
    t = np.trace(m)
    if t > 0: s = np.sqrt(t + 1) * 2; q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
    else:
        i = int(np.argmax(np.diag(m))); j, k = (i + 1) % 3, (i + 2) % 3; s = np.sqrt(max(1 + m[i, i] - m[j, j] - m[k, k], 1e-12)) * 2; q = [0] * 4; q[i] = s / 4; q[j] = (m[j, i] + m[i, j]) / s; q[k] = (m[k, i] + m[i, k]) / s; q[3] = (m[k, j] - m[j, k]) / s
    q = np.array(q); return q / np.linalg.norm(q)


def mix(a, b, t):
    """回転の中間"""
    if t <= 0: return a
    if t >= 1: return b
    q = quat(a.T @ b); q = q if q[3] >= 0 else -q; h = np.arccos(min(q[3], 1.)); n = np.linalg.norm(q[:3])
    if n < 1e-7: return a
    v = q[:3] / n; k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); g = 2 * h * t; return a @ (np.eye(3) + np.sin(g) * k + (1 - np.cos(g)) * k @ k)


def solve(p, at):
    """姿勢 -> 骨ごとの、親から見た回転と、腰の位置"""
    L = {'Hips': R('y', p['hw']) @ R('z', p['hr']) @ R('x', p['hp']), 'Spine': R('y', p['sw']) @ R('z', p['sr']) @ R('x', p['sp']), 'Chest': R('y', p['cw']) @ R('z', p['cr']) @ R('x', p['cp']), 'Helmet': R('y', p['nw']) @ R('z', p['nr']) @ R('x', p['np']), 'Jaw': R('x', p['jaw'])}
    H = at['Hips'] + [p['hx'], p['hy'], p['hz']]; G = L['Hips']
    for s, k in (('L', -1), ('R', 1)):
        g = lambda c: p[c + s]
        L['Arm' + s] = R('z', k * g('ab')) @ R('x', -g('af')) @ R('y', -k * g('ar')); L['Elbow' + s] = R('x', -g('ae')) @ R('y', -k * g('at') * .5); L['Hand' + s] = R('y', -k * g('at') * .5) @ R('z', -k * g('ah')) @ R('x', g('aw'))
        fk = R('z', k * g('tb')) @ R('x', -g('tf')), R('x', g('tk')), R('x', g('ta'))
        if p['ik'] > 0:
            hip = H + G @ (at['Thigh' + s] - at['Hips']); foot = at['Boot' + s] + [g('fx'), g('fy'), g('fz')]; d = foot - hip; l = min(np.linalg.norm(d), .8795); u = d / max(np.linalg.norm(d), 1e-6)
            fw = R('y', g('fw') * .6 + p['hw'] * .4) @ [0, 0, 1.]; f = fw - u * (fw @ u); f /= np.linalg.norm(f); bend = np.arccos(np.clip(l / .88, -1, 1)); th = u * np.cos(bend) + f * np.sin(bend); sh = u * np.cos(bend) - f * np.sin(bend); x = np.cross(f, u); x = -x if x @ (G @ [1., 0, 0]) < 0 else x
            M = lambda v: np.c_[x, -v, np.cross(x, -v)]; T, S, B = M(th), M(sh), R('y', g('fw')) @ R('x', g('fp')); ik = G.T @ T, T.T @ S, S.T @ B; fk = tuple(mix(a, b, p['ik']) for a, b in zip(fk, ik))
        L['Thigh' + s], L['Shin' + s], L['Boot' + s] = fk
    return L, H


def world(L, H, at):
    G, T = {'Hips': L['Hips']}, {'Hips': H}
    for n in JN[1:]: u = UPB[n]; G[n] = G[u] @ L[n]; T[n] = T[u] + G[u] @ (at[n] - at[u])
    return G, T


def curve(t, y, x, loop=False):
    """行きすぎない なめらかな曲線"""
    t, y = np.array(t, float), np.array(y, float)
    if loop: n = len(t); d = t[-1]; t = np.r_[t[:-1] - d, t, t[1:] + d]; y = np.r_[y[:-1], y, y[1:]]
    h = np.diff(t); s = np.diff(y) / h; m = np.zeros(len(t))
    for i in range(1, len(t) - 1):
        if s[i - 1] * s[i] > 0: a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / s[i - 1] + b / s[i])
    i = np.clip(np.searchsorted(t, x, 'right') - 1, 0, len(t) - 2); u = (x - t[i]) / h[i]; return y[i] * (1 + 2 * u) * (1 - u) ** 2 + h[i] * m[i] * u * (1 - u) ** 2 + y[i + 1] * u * u * (3 - 2 * u) + h[i] * m[i + 1] * u * u * (u - 1)


def frames(keys, loop=False, over=None):
    """キー [(秒, {部品: 値}), ...] -> 1コマずつの姿勢。書いていない部品は前のキーの値のまま"""
    now = dict.fromkeys(CH, 0.); now['ik'] = 1.; table = []
    for t, k in keys: assert set(k) <= set(CH), set(k) - set(CH); now = {**now, **k}; table.append(now)
    if loop: table[-1] = table[0]
    ts = [k[0] for k in keys]; x = np.arange(round(ts[-1] * FPS) + 1) / FPS; x[-1] = ts[-1]; c = {n: curve(ts, [r[n] for r in table], x, loop) for n in CH}
    if over: over(c, x, 2 * np.pi * x / ts[-1])
    return [{n: float(c[n][i]) for n in CH} for i in range(len(x))]


both_ = lambda **k: {a + s: v for a, v in k.items() for s in 'LR'}


def clips(w):
    """型ごとの全部の動き。w['style'] で、猫背の強さ・腕の上げ方・歩はばを変える"""
    if w.get('style', {}).get('boss'): import boss_motion; return boss_motion.clips(frames, both_)
    S = {'hunch': 1., 'afL': 82, 'afR': 50, 'ab': 9, 'ae': 34, 'walk': 1.5, 'stride': .22, 'run': .62, 'rstride': .36, 'heavy': 0, 'tilt': 14, 'leap': 0, **w.get('style', {})}; u = S['hunch']; spread = .015 + .03 * S['heavy']
    base = dict(hy=-.035, hz=-.01, hp=7 * u, sp=9 * u, cp=12 * u, np=-15 * u, nr=S['tilt'], jaw=4, afL=S['afL'], afR=S['afR'], abL=S['ab'], abR=S['ab'] + 4, aeL=S['ae'], aeR=S['ae'] + 12, atL=70, atR=55, ahL=34, ahR=48, fxL=-spread, fxR=spread, fzL=.05, fzR=-.07, fwL=-8, fwR=20, tfL=8, tfR=4, tkL=12, tkR=14)
    out = {}

    # その場でゆらゆら
    def sway(c, x, q):
        s = np.sin; c['hx'] += .022 * s(q); c['hr'] += -2.2 * s(q); c['sr'] += 3 * s(q - .5); c['cw'] += 5 * s(q + .8); c['cp'] += 1.8 * s(2 * q); c['hy'] += -.006 * (1 + s(2 * q)); c['nw'] += 9 * s(q - 1.1); c['nr'] += 6 * s(q + 2) + 3 * np.exp(-((x - 2.1) / .07) ** 2); c['np'] += 3 * s(2 * q + 1); c['jaw'] += 4 * s(3 * q)
        for k, d in (('L', 0), ('R', 2)): c['af' + k] += 5 * s(q + d); c['ae' + k] += 6 * s(2 * q + d); c['ah' + k] += 7 * s(2 * q + d + 1)
    out['Idle'] = frames([(0, base), (3.2, {})], True, sway)

    # 歩く・走る。足は地面にある間、一定の速さで後ろへ流す
    def gait(T, stride, duty, lift, run):
        def over(c, x, q):
            s = np.sin
            for k, ph, drag in (('L', 0., .45 if not run else 1.), ('R', .5 + (.04 if not run else 0), 1.)):
                t = (x / T + ph) % 1; on = t < duty; v = np.clip((t - duty) / (1 - duty), 0, 1); e = v * v * (3 - 2 * v); c['fz' + k] = np.where(on, stride * (1 - 2 * t / duty), stride * (-1 + 2 * e)); c['fy' + k] = np.where(on, 0, lift * drag * np.sin(np.pi * v) ** (1.1)) + np.where(on, .05 * np.clip((t / duty - .72) / .28, 0, 1) ** 2, .05 * (1 - v) ** 3); c['fp' + k] = np.where(on, 42 * np.clip((t / duty - .72) / .28, 0, 1) ** 2 * (1.3 if run else 1), (42 * (1.3 if run else 1)) * (1 - v) ** 2 - 14 * drag * v ** 3 * (1 - v) * 6)
                c['fx' + k] *= .6
            a = 1.6 if run else 1.; c['hy'] += (-.055 if run else -.022) + (.030 if run else .014) * s(2 * q + (.6 if run else 2.6)); c['hx'] += (.012 if run else .034) * -s(q + .3); c['hw'] += 7 * a * -np.cos(q); c['cw'] += 11 * a * np.cos(q - .3); c['hr'] += 4 * s(q + .5); c['sr'] += (-4 if run else -8) * s(q + .3); c['nr'] += 6 * s(q + 1.4); c['nw'] += -5 * np.cos(q); c['np'] += 4 * s(2 * q + 1); c['jaw'] += 3 * s(2 * q)
            for k, d in (('L', 0), ('R', np.pi)): c['af' + k] += (18 if run else 9) * s(q + d + 1.2); c['ae' + k] += 7 * s(2 * q + d); c['ah' + k] += 9 * s(2 * q + d)
        return over
    out['Walk'] = frames([(0, {**base, 'fwL': -4, 'fwR': 26}), (S['walk'], {})], True, gait(S['walk'], S['stride'], .64, .085, False))
    out['Run'] = frames([(0, {**base, 'hp': 15, 'sp': 12, 'cp': 15, 'np': -32, 'nr': 5, 'jaw': 13, 'afL': 112 - 45 * S['heavy'], 'afR': 96 - 45 * S['heavy'], 'aeL': 28, 'aeR': 36, 'fwL': -3, 'fwR': 8}), (S['run'], {})], True, gait(S['run'], S['rstride'], .44, .22, True))

    # 襲う
    if S['heavy']:  # 両手を振り上げて、たたきつける
        out['Attack'] = frames([(0, base), (.55, both_(af=150, ae=55, ab=14, ah=10) | dict(hp=-6, sp=-10, cp=-14, np=6, hy=-.02, hz=-.05, jaw=20, nr=0, fzR=-.10)), (.80, both_(af=168, ae=62) | dict(cp=-18)), (.98, both_(af=116, ae=10, ab=2) | dict(hp=24, sp=22, cp=24, np=-24, hy=-.17, hz=.10, fzL=.20, jaw=26)),
                                 (1.10, both_(af=102, ae=12) | dict(hp=28, sp=25, cp=27, hy=-.20)), (1.38, both_(af=98, ae=18) | dict(jaw=10)), (2.0, base)])
    else:  # ふみこんで、両手でつかみかかり、かみつく
        out['Attack'] = frames([(0, base), (.28, dict(hz=-.06, hy=-.05, hp=0, sp=2, cp=0, cw=-22, np=-4, nr=4, jaw=14, afL=72, aeL=92, afR=118, aeR=84, abR=34, abL=20, ahL=10, ahR=8)), (.46, dict(hz=.17, hy=-.10, hp=17, sp=15, cp=17, cw=24, np=-30, fzL=.30, fyL=0, jaw=24, afL=126, aeL=12, afR=132, aeR=10, abL=6, abR=0, ahL=42, ahR=50)), (.58, dict(hz=.20, cw=30, afR=112, abR=-12, aeR=18)),
                                 (.74, dict(hp=21, cp=21, np=-16, jaw=27, afL=116, aeL=58, afR=112, aeR=62, cw=4)), (.84, dict(jaw=-7, np=-6)), (1.0, dict(jaw=14)), (1.4, base)])

    if S['heavy']:
        # 構え。両腕を顔と胸の前で立て、足を広げて腰を落とす
        guard = base | both_(af=62, ab=4, ar=58, ae=104, at=0, ah=0) | dict(afL=74, aeL=98, arL=62, hy=-.15, hz=-.02, hp=12, sp=11, cp=14, cw=-5, np=-22, nr=0, jaw=2, fxL=-.10, fxR=.10, fzL=.16, fzR=-.16, fwL=-10, fwR=32)

        def breath(c, x, q):
            s = np.sin; c['hy'] += -.010 * (1 + s(q)); c['cp'] += 2 * s(q + .6); c['hx'] += .012 * s(q + 1); c['nw'] += 3 * s(q + 2)
            for k, d in (('L', 0), ('R', .5)): c['af' + k] += 2.5 * s(q + d); c['ae' + k] += 2 * s(q + d + 1)
        out['Guard'] = frames([(0, guard), (1.6, {})], True, breath)
        # 構えを崩される。腕がはね上がり、よろめいて、うなだれる
        out['Break'] = frames([(0, guard), (.09, both_(af=128, ab=46, ar=0, ae=38, ah=20) | dict(hp=-12, sp=-14, cp=-22, np=-26, cw=8, jaw=34, hy=-.06, hz=-.10)), (.26, both_(af=112, ab=62, ae=26) | dict(hp=-17, sp=-16, cp=-22, np=-10, hy=-.08, hz=-.24, fzR=-.40, cw=14)), (.52, both_(af=34, ab=34, ae=22, ah=40) | dict(hp=6, sp=10, cp=12, np=12, hy=-.17, hz=-.18, cw=-10, hr=4, jaw=18)),
                               (.85, both_(af=22, ab=16, ae=14) | dict(hp=20, sp=22, cp=24, np=18, hy=-.24, hz=-.14, cw=6, hr=-4, nr=10, jaw=12)), (1.20, dict(hp=22, sp=23, cp=25, np=24, cw=-5, hr=3, nr=-8)), (1.50, dict(hp=18, sp=18, cp=20, np=0, hy=-.16)), (2.0, base)])
        # 大振り。うしろへ引いて両こぶしを高く上げ、ためてから（1.05秒まで）、1.22秒に地面へたたきつける。こぶしが刺さって 2.1秒まで動けない。ふみこむ分はゲームの側で動かす
        pound = both_(af=116, ab=-6, ae=4, at=20, ah=0) | dict(hp=54, sp=27, cp=26, np=-58, nr=0, cw=0, hy=-.47, hz=.06, fzL=.34, fzR=-.28, fpR=24, jaw=34)
        out['Smash'] = frames([(0, base), (.22, both_(af=30, ab=30, ae=60, ah=10) | dict(hp=18, sp=14, cp=16, np=-26, nr=0, hy=-.18, fxL=-.09, fxR=.09, fzR=-.20, jaw=10)), (.62, both_(af=158, ab=20, ae=58, ah=0) | dict(hp=-9, sp=-12, cp=-17, np=4, hy=-.03, hz=-.12, fzL=.10, fzR=-.28, jaw=30)), (.88, both_(af=174, ab=12, ae=74) | dict(hp=-13, sp=-16, cp=-22, np=10, hy=-.01, hz=-.16, jaw=36)), (1.05, both_(af=178, ae=80) | dict(hp=-14, cp=-24)),
                               (1.15, both_(af=150, ab=2, ae=24) | dict(hp=18, sp=8, cp=6, np=-22, hy=-.12, hz=.02, fzL=.34)), (1.22, pound), (1.30, both_(af=111, ae=12) | dict(hy=-.49, hp=56)), (1.44, both_(af=115, ae=5) | dict(hy=-.47, hp=54, jaw=16)), (1.75, dict(np=-44, cw=6, hr=3)), (1.92, dict(cw=-7, hr=-3, hy=-.44, jaw=26)), (2.10, dict(cw=4, hr=0, hy=-.46)), (2.34, both_(af=62, ab=12, ae=34) | dict(hp=26, sp=18, cp=18, np=-26, cw=0, hy=-.20, hz=0, fpR=8, jaw=12)), (2.8, base | dict(fpR=0))])

    # 飛びかかる。沈んでためる（0.45秒まで）→ 両手をのばして飛ぶ → 0.98秒に腹から落ちてすべる → 起き上がる。前へ進む分はゲームの側で動かす
    if S['leap']:
        belly = dict(ik=0, ground=1, hp=84, hw=0, hr=0, sp=-8, sw=0, sr=0, cp=-12, cw=0, cr=0, np=-34, nw=0, nr=0, jaw=24, hz=.30, hy=-.84, afL=158, afR=150, abL=12, abR=14, aeL=14, aeR=22, tfL=-4, tfR=2, tbL=12, tbR=10, tkL=8, tkR=14, taL=60, taR=58)
        out['Leap'] = frames([(0, base | dict(jaw=12)), (.16, dict(hy=-.26, hz=-.10, hp=34, sp=20, cp=14, np=-52, nr=0, jaw=18, afL=10, afR=4, abL=34, abR=36, aeL=46, aeR=50, fzL=.16, fzR=-.20, fpR=22)), (.40, dict(hy=-.36, hz=-.14, hp=42, sp=24, cp=16, np=-66, jaw=34, afL=-28, afR=-34, abL=44, abR=46, aeL=34, aeR=38, fpR=34)),
                              (.47, dict(hy=-.10, hz=.06, hp=34, sp=10, cp=4, np=-40, afL=50, afR=42, abL=26, abR=28, aeL=30, aeR=34, fpL=40, fpR=52)), (.56, dict(ik=0, hy=.24, hz=.16, hp=54, sp=2, cp=-6, np=-44, jaw=40, afL=122, afR=114, abL=14, abR=16, aeL=14, aeR=18, tfL=-14, tfR=-4, tkL=22, tkR=46, taL=50, taR=50, fpL=0, fpR=0)),
                              (.72, dict(hy=.20, hp=72, sp=-6, cp=-12, np=-46, afL=142, afR=134, abL=8, abR=8, aeL=8, aeR=10, tfL=-18, tfR=-10, tkL=34, tkR=26)), (.88, dict(hy=-.34, hp=80, np=-40, afL=150, afR=142)), (.98, belly), (1.10, dict(np=-14, cp=-4, jaw=8, tkL=26, tkR=34)), (1.50, dict(np=6, nw=24, tkL=6, tkR=8)),
                              (1.80, dict(np=-26, nw=0, cp=-26, sp=-16, afL=62, afR=54, abL=34, abR=36, aeL=70, aeR=76, jaw=16)), (2.10, dict(ik=.7, ground=.4, hp=56, hy=-.50, hz=.05, sp=12, cp=6, np=-40, afL=70, afR=60, aeL=22, aeR=26, tfL=80, tkL=96, tfR=30, tkR=70, fzL=.18, fzR=-.22)), (2.40, dict(ik=1, ground=0, hp=34, hy=-.24, hz=.02, sp=18, cp=14, np=-34)), (2.75, base)])

    # 斬られてのけぞる（短い。続けて当てられる）
    k = .55 if S['heavy'] else 1
    out['Hit'] = frames([(0, base), (.08, dict(hp=7 - 18 * k, sp=9 - 22 * k, cp=12 - 32 * k, cw=-22 * k, np=-15 - 20 * k, nw=18 * k, nr=-8, hz=-.10 * k, hy=-.06, jaw=24, afL=40, abL=42 * k, aeL=40, afR=20, abR=50 * k, aeR=48)), (.20, dict(hz=-.14 * k, np=-6, afL=54, afR=36, fzR=-.07 - .12 * k)), (.55, base)])

    limp = both_(at=40, ah=30)
    lie = dict(ik=0, ground=1, hp=-90, hw=8, hr=0, sp=2, sw=4, sr=5, cp=3, cw=-4, cr=4, np=6, nw=30, nr=8, jaw=14, hz=-.35, hy=-.82, hx=0, afL=12, abL=62, aeL=38, afR=8, abR=34, aeR=22, tfL=24, tbL=12, tkL=46, taL=28, tfR=3, tbR=9, tkR=6, taR=32) | limp  # あおむけ
    prone = dict(ik=0, ground=1, hp=91, hw=-6, hr=0, sp=-2, sw=0, sr=-5, cp=-2, cw=3, cr=0, np=-6, nw=-62, nr=0, jaw=12, hz=.45, hy=-.84, hx=0, afL=176, abL=26, aeL=8, afR=-4, abR=26, aeR=8, tfL=1, tbL=14, tkL=3, taL=66, tfR=2, tbR=10, tkR=8, taR=62) | limp  # うつぶせ

    # 吹き飛ぶ。上下の動きだけ入れてあり、後ろへ飛ばすのはゲームの側で行う
    top = .95 - .35 * S['heavy']
    fly = [(0, base), (.07, dict(ik=.5, ground=0, hp=-16, sp=-14, cp=-22, np=14, hy=.10, jaw=26, afL=70, afR=64, abL=30, abR=34, aeL=12, aeR=16, tfL=20, tfR=34, tkL=20, tkR=30)), (.20, dict(ik=0, hp=-46, hw=14, hy=top * .62, sp=12, cp=14, np=20, afL=88, afR=78, tfL=42, tfR=58, tkL=24, tkR=46, tbL=12, tbR=16, taL=30, taR=34)),
           (.40, dict(hp=-84, hw=30, hr=10, hy=top, sp=4, cp=-4, np=-10, afL=110, abL=58, aeL=30, afR=72, abR=70, aeR=20, tfL=20, tfR=44, tkL=44, tkR=22)), (.62, dict(hp=-104, hw=34, hr=0, hy=top * .42, sp=-6, cp=-10, np=-20, afL=92, afR=64, tfL=36, tfR=26)), (.76, lie | dict(hw=30, ground=.9, sp=8, cp=12, np=26, hz=-.20, afL=60, afR=52, abL=64, abR=60, tfL=50, tkL=50, tfR=38, tkR=30)),
           (.88, dict(ground=0, hy=-.68, tfL=34, tfR=22, np=4)), (1.02, lie | dict(hw=30, hz=-.25, afL=22, afR=14)), (1.3, lie | dict(hw=30, hz=-.25))]
    out['Blow'] = frames(fly)

    # 倒れる（あおむけ / うつぶせ）
    out['DeathBack'] = frames([(0, base), (.14, dict(hp=-8, sp=-12, cp=-22, cw=-16, np=-32, hz=-.07, jaw=26, afL=58, abL=46, afR=36, abR=52, fzR=-.16)), (.42, dict(hp=-16, sp=-9, cp=-12, np=10, hz=-.18, hy=-.13, fzL=-.02, fzR=-.30, afL=72, afR=58, aeL=24, aeR=22)), (.68, lie | dict(ik=.25, ground=.6, hp=-48, hy=-.50, hz=-.36, sp=12, cp=16, np=28, afL=74, abL=40, afR=66, abR=44, tfL=58, tkL=62, tfR=40, tkR=50)),
                                  (.92, lie | dict(np=-4, afL=34, afR=26, tfL=40, tkL=52, tfR=18, tkR=18)), (1.02, dict(np=14, afL=20, afR=14)), (1.35, lie), (1.8, {})])
    kneel = dict(ik=0, ground=1, hy=-.50, hz=.02, tfL=6, tkL=100, taL=42, tfR=-2, tkR=92, taR=42, tbL=7, tbR=8)
    out['DeathFront'] = frames([(0, base), (.16, dict(hp=18, sp=18, cp=20, np=-22, jaw=26, hy=-.07, afL=34, afR=26, aeL=50, aeR=52)), (.50, kneel | dict(hp=4, sp=12, cp=14, np=14, cr=6, afL=10, afR=8, aeL=20, aeR=18, abL=10, abR=12)), (.86, dict(hp=8, sp=8, cp=6, np=24, nr=22, hr=3)), (1.12, dict(hp=46, hy=-.62, hz=.20, sp=4, cp=0, np=-8, tfL=16, tkL=72, tfR=8, tkR=66, afL=120, afR=14)), (1.32, prone | dict(afL=168, np=-14, tkL=16, tkR=24)), (1.42, dict(np=-10, tkL=9, tkR=16)), (1.65, prone), (2.0, {})])

    # 起き上がる（あおむけから）
    out['GetUp'] = frames([(0, lie), (.30, dict(np=34, cp=16, jaw=20, afL=30, afR=26, tfL=34, tkL=56)), (.75, dict(hp=-38, hw=4, hy=-.80, hz=-.30, sp=26, cp=24, np=2, nw=0, nr=-10, afL=-42, abL=26, aeL=10, afR=-38, abR=26, aeR=14, tfL=100, tkL=104, taL=8, tfR=56, tkR=8, taR=10)), (.90, dict(hp=-14, hy=-.80, hz=-.30, sp=30, cp=25, tfL=126, tkL=108, taL=8, tfR=112, tkR=92, taR=8, afL=-16, afR=-30)), (1.05, dict(ik=.45, hp=10, hw=0, hy=-.78, hz=-.27, sp=30, cp=24, np=-10, afL=10, afR=-20, tfL=150, tkL=116, taL=8, tfR=146, tkR=112, taR=8)), (1.30, dict(ik=1, ground=.6, hp=36, hy=-.56, hz=-.10, sp=27, cp=20, np=-26, afL=48, afR=30, aeL=18, aeR=24, abL=14, abR=18)),
                              (1.55, dict(ground=0, hp=44, hy=-.30, hz=-.06, sp=26, cp=22, np=-32, afL=52, afR=46, atL=60, atR=50)), (1.90, dict(hp=20, hy=-.10, sp=16, cp=18, np=6, nr=-16)), (2.3, base)])

    # 地面から出てくる。Y = 0 より下から始まる
    down = dict(ik=0, tfL=4, tkL=8, tfR=2, tkR=10, taL=50, taR=50); out['Rise'] = frames([(0, base | down | dict(hy=-2.02, hp=0, sp=2, cp=0, np=-20, afL=168, afR=150, abL=4, abR=8, aeL=8, aeR=30, atL=20, atR=20, ahL=0, ahR=10)), (.38, dict(hy=-1.55, afL=172, aeL=4, ahL=-8)), (.58, dict(hy=-1.52, ahL=62, aeL=20)), (.95, dict(hy=-1.22, afL=118, aeL=58, afR=164, aeR=12, np=-26, jaw=22, cw=14)), (1.15, dict(hy=-1.18, afR=128, aeR=52, ahR=60, cw=-4)),
                             (1.60, dict(hy=-.74, hp=16, sp=16, cp=14, np=-34, afL=58, aeL=44, afR=62, aeR=40, nr=-12)), (1.80, dict(hy=-.72, hr=5)), (2.20, dict(hy=-.50, hz=-.04, hp=34, sp=20, cp=16, afL=40, afR=36, aeL=26, aeR=24, tfL=100, tkL=118, taL=10, tfR=30, tkR=30, hr=0)), (2.60, dict(ik=1, hy=-.26, hz=.0, hp=36, np=-30, jaw=10, fzL=.10, fzR=-.10)), (3.0, dict(hp=18, hy=-.09, nr=-14, np=0)), (3.4, base)])
    return out


ONCE = {'Attack', 'Leap', 'Smash', 'Break', 'Hit', 'Blow', 'DeathBack', 'DeathFront', 'GetUp', 'Rise'}
