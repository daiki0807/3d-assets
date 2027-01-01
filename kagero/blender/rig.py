"""KAGERO の骨組み・動き・腰布の揺れと、GLB の書き出し"""
import json, struct, sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from armor_kit import unit
import kagero_materials as mats
import slash, spin, helmsplit, dash, rise, run

SOURCE = Path(__file__).resolve().parents[2] / 'gravis' / 'Gravis.glb'
ARM_X, GRAVIS_ARM_X = .262, .285  # 肩の位置
SASH_LEN, SASH_N = .66, 5
SASH_WIDE = unit(np.array([.60, 0, .80]))
_B = np.array([[.196, 1.080, -.060], [.262, .740, -.090], [.385, .420, -.200]])
WIND = {'Walk': 1.14, 'Run': run.SPEED, 'Flight': 8., 'Hover': .5}  # その場で動く動作の、前から受ける風 m/s
# 刀: 右手の中での柄の中心と、刀先の向き
GRIP = np.array([-ARM_X + .035, .838, .008]); BLADE = unit(np.array([-.16, -.56, .81])); BLADE_TIP = .97


def _fingers():
    """左手（骨の名前は R）の指。付け根と、節ごとの先の位置、太さ"""
    out = {}
    for j, z in enumerate((.054, .023, -.008, -.038)):
        p = np.array([ARM_X, .842, z]); L = [p]
        for k, l in enumerate((.038, .029, .021)): a = np.radians((10, 30, 50)[k]); L.append(L[-1] + l * np.array([-np.sin(a), -np.cos(a), 0]))
        out[f'FingerR{j}'] = (L[0], L[1:], (.0128, .0134, .0128, .0114)[j])
    L = [np.array([ARM_X - .006, .902, .036])]
    for d, l in zip(((-.18, -.62, .76), (-.26, -.82, .50), (-.30, -.93, .20)), (.036, .030, .022)): L.append(L[-1] + unit(np.array(d)) * l)
    out['ThumbR'] = (L[0], L[1:], .0130); return out


LEFT_FINGERS = _fingers()
# GRAVIS から受けついだ動きのうち、刀が急に跳ねるもの。上半身を時間方向にならす強さ（秒）
SOFTEN = {'Shockwave': .09, 'Gravity': .06, 'Dash': .07, 'HeroLanding': .06, 'Jump': .05}
UPPER = ('Spine', 'Chest', 'Helmet', 'ClavicleL', 'ClavicleR', 'ArmL', 'ArmR', 'ElbowL', 'ElbowR', 'HandL', 'HandR')
LOOPS = ('Stance', 'Idle', 'Walk', 'Run', 'Hover', 'Flight')


def sash_curve(v):
    v = np.asarray(v, float)[..., None]
    p = (1 - v) ** 2 * _B[0] + 2 * v * (1 - v) * _B[1] + v * v * _B[2]
    return p, unit(2 * (1 - v) * (_B[1] - _B[0]) + 2 * v * (_B[2] - _B[1]))


# ---------- 回転（x, y, z, w） ----------
def qmul(a, b):
    ax, ay, az, aw = np.moveaxis(np.asarray(a, float), -1, 0); bx, by, bz, bw = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)


qinv = lambda q: np.asarray(q) * [-1, -1, -1, 1]


def rot(q, v):
    q, v = np.asarray(q, float), np.asarray(v, float); t = 2 * np.cross(q[..., :3], v); return v + q[..., 3:] * t + np.cross(q[..., :3], t)


def align(a, b):
    a, b = unit(a), unit(b); q = np.concatenate([np.cross(a, b), 1 + (a * b).sum(-1, keepdims=True)], -1); return unit(q)


def euler(x=0, y=0, z=0):
    q = np.array([0, 0, 0, 1.])
    for i, a in enumerate((x, y, z)):
        h = np.radians(a) / 2; k = np.zeros(4); k[i], k[3] = np.sin(h), np.cos(h); q = qmul(k, q)
    return q


# 設定画の立ち姿。骨の中の向き: x=本人の左右、y=後ろ、z=上
POSE = {
    'ArmL': euler(-3, 19, 0), 'ElbowL': euler(-12, 3, 0), 'HandL': euler(22, 0, 0),
    'ArmR': euler(3, -19, 0), 'ElbowR': euler(-14, -3, 0), 'HandR': euler(-4, 0, 0),
    'ThighL': euler(-2, 10, -12), 'ThighR': euler(-2, -10, 12), 'ShinL': euler(4, 0, 0), 'ShinR': euler(4, 0, 0), 'BootL': euler(-2, -10, -4), 'BootR': euler(-2, 10, 4),
}


class Source:
    def __init__(self):
        raw = SOURCE.read_bytes(); n = struct.unpack('<I', raw[12:16])[0]; self.g = json.loads(raw[20:20 + n]); self.B = raw[28 + n:]

    def read(self, i):
        CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8, 5122: np.int16}; NC = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
        a = self.g['accessors'][i]; v = self.g['bufferViews'][a['bufferView']]; c = NC[a['type']]
        d = np.frombuffer(self.B, CT[a['componentType']], a['count'] * c, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, c)
        return np.maximum(d / 32767., -1) if d.dtype == np.int16 else d.astype(float)


def sample(t, T, v, quat):
    t = np.clip(t, T[0], T[-1]); i = np.clip(np.searchsorted(T, t, 'right') - 1, 0, max(len(T) - 2, 0)); j = np.minimum(i + 1, len(T) - 1)
    k = ((t - T[i]) / np.maximum(T[j] - T[i], 1e-9))[:, None]; a, b = v[i], v[j]
    if quat: b = np.where((a * b).sum(1, keepdims=True) < 0, -b, b)
    r = a + (b - a) * k; return unit(r) if quat else r


class Rig:
    def __init__(self, src):
        g = src.g; keep = [n['name'] for n in g['nodes'] if not n['name'].startswith('Silk') and n['name'] not in ('GRAVIS', 'Motion')]
        self.parent, self.t, self.r = {}, {}, {}
        for n in g['nodes']:
            if n['name'] in keep: self.t[n['name']] = np.array(n.get('translation', [0, 0, 0]), float); self.r[n['name']] = np.array(n.get('rotation', [0, 0, 0, 1]), float)
            for c in n.get('children', []):
                k = g['nodes'][c]['name']
                if k in keep: self.parent[k] = n['name'] if n['name'] in keep else None
        self.k = (ARM_X - .045) / (GRAVIS_ARM_X - .045)
        for a in ('ArmL', 'ArmR'): self.t[a] = self.t[a] * [self.k, 1, 1]
        knots = sash_curve(np.arange(SASH_N + 1) / SASH_N)[0]; hr = self.r['Hips']; hp = self.t['Hips']
        self.knots = {'R': knots, 'L': knots * [-1, 1, 1]}
        for s in 'LR':
            for i in range(SASH_N):
                n = f'Sash{s}{i}'; self.parent[n] = 'Hips' if i == 0 else f'Sash{s}{i - 1}'; self.r[n] = np.array([0, 0, 0, 1.])
                self.t[n] = rot(qinv(hr), self.knots[s][i] - (hp if i == 0 else self.knots[s][i - 1]))
        for n, (p, q, _) in LEFT_FINGERS.items():  # 刀をにぎれるように、指の節を足す
            hand = np.array([ARM_X, .924, 0])
            for k, s in enumerate(('', 'b', 'c')):
                if n + s in self.t: continue
                at, up = (p, hand) if k == 0 else (q[k - 1], p if k == 1 else q[k - 2]); self.parent[n + s] = 'HandR' if k == 0 else n + ('', 'b')[k - 1]; self.r[n + s] = np.array([0, 0, 0, 1.]); self.t[n + s] = rot(qinv(self.r['Hips']), at - up)
        self.names = []
        def visit(n):
            self.names.append(n)
            for c in [c for c, p in self.parent.items() if p == n]: visit(c)
        visit('Hips'); self.parent['Hips'] = None; self.J = {n: i for i, n in enumerate(self.names)}
        self.bind = self.world({}, 1)
        # もとの動き
        self.clips = {}
        for a in g['animations']:
            ch = {}
            for c in a['channels']:
                n = g['nodes'][c['target']['node']]['name']; s = a['samplers'][c['sampler']]
                if n in self.t and c['target']['path'] in ('rotation', 'translation'):
                    v = src.read(s['output'])
                    if n in ('ArmL', 'ArmR') and c['target']['path'] == 'translation': v = v * [self.k, 1, 1]
                    if n == 'HandL' and c['target']['path'] == 'rotation': v = qmul(v, euler(16, 0, 0))  # 刀先を下げて持つ
                    ch[n, c['target']['path']] = (src.read(s['input']).ravel(), v)
            self.clips[a['name']] = ch
        st = self.stance(); self.clips = {'Stance': st, 'Slash': self.clear_blade('Slash', slash.build(self, st, sys.modules[__name__])), **{m.NAME: self.clear_blade(m.NAME, m.build(self, st, sys.modules[__name__])) for m in (spin, helmsplit, dash)}, **{m.NAME: self.clear_blade(m.NAME, spin.build(self, st, sys.modules[__name__], m)) for m in (rise.RISE, rise.AIR)}, **{k: self.clear_blade(k, run.build(self, st, sys.modules[__name__]) if k == run.NAME else self.soften(k, v)) for k, v in self.clips.items()}}

    def world(self, ch, count):
        """各コマの、骨の位置と向き"""
        out = {}
        for n in self.names:
            t = ch.get((n, 'translation'), np.repeat(self.t[n][None], count, 0)); r = ch.get((n, 'rotation'), np.repeat(self.r[n][None], count, 0)); p = self.parent[n]
            out[n] = (t, r) if p is None else (out[p][0] + rot(out[p][1], t), qmul(out[p][1], r))
        return out

    def soften(self, name, ch):
        if name not in SOFTEN: return ch
        end = max(T[-1] for T, _ in ch.values()); T = np.linspace(0, end, int(round(end * slash.FPS)) + 1); s = SOFTEN[name] * slash.FPS
        return {k: (T, unit(slash.blur(slash.steady(sample(T, *v, True)), s))) if k[0] in UPPER and k[1] == 'rotation' else v for k, v in ch.items()}

    def clear_blade(self, name, ch):
        """刀が地面や体に当たるコマだけ、手首をひねって逃がす（前後のコマとなめらかにつなぐ）"""
        end = max(T[-1] for T, _ in ch.values()); n = max(int(round(end * 30)), 2); T = np.linspace(0, end, n + 1); W = self.world({k: sample(T, *v, k[1] == 'rotation') for k, v in ch.items()}, n + 1)
        bp, bq = self.bind['HandL'][0][0], self.bind['HandL'][1][0]; s = np.linspace(.16, BLADE_TIP, 18); pts = rot(qinv(bq), GRIP + s[:, None] * BLADE - bp); axis = rot(qinv(bq), BLADE)
        a = unit(np.cross(axis, [.3, .5, .8])); b = np.cross(axis, a); vec = [np.zeros(3)] + [np.radians(g) * (np.cos(t) * a + np.sin(t) * b) for g in range(6, 91, 6) for t in np.arange(16) * np.pi / 8]; vec = np.array(vec)
        ang = np.linalg.norm(vec, axis=1, keepdims=True); Q = np.c_[np.sin(ang / 2) * vec / np.maximum(ang, 1e-9), np.cos(ang / 2)]
        P = rot(Q[:, None], pts[None]); H = W['HandL']; world = H[0][:, None, None] + rot(H[1][:, None, None], P[None])  # コマ, 候補, 点
        bad = np.maximum(.075 - world[..., 1], 0).sum(-1)
        for p, q, r in (('ThighL', 'ShinL', .130), ('ThighR', 'ShinR', .130), ('ShinL', 'BootL', .11), ('ShinR', 'BootR', .11), ('Hips', 'Chest', .20), ('Chest', 'Helmet', .15), ('ArmR', 'ElbowR', .10), ('ElbowR', 'HandR', .10)):
            A, B = W[p][0][:, None, None], W[q][0][:, None, None]; e = B - A; t = np.clip(((world - A) * e).sum(-1) / (e * e).sum(-1), 0, 1); bad += np.maximum(r - np.linalg.norm(world - A - t[..., None] * e, axis=-1), 0).sum(-1)
        cost = ang[:, 0] ** 2 * .25 + bad * 60; reps = 3 if name in LOOPS else 1; seq = np.concatenate([np.arange(n)] * reps + [[n]]); step = ((vec[:, None] - vec[None]) ** 2).sum(-1) * 14
        best, link = cost[seq[0]], []
        for f in seq[1:]: k = best[:, None] + step; i = k.argmin(0); link.append(i); best = k[i, np.arange(len(vec))] + cost[f]
        path = [int(best.argmin())]
        for i in link[::-1]: path.append(int(i[path[-1]]))
        v = vec[path[::-1]]; w = np.exp(-np.linspace(-1.8, 1.8, 7) ** 2 / 2); w /= w.sum(); v = np.stack([np.convolve(np.pad(v[:, i], 3, 'edge'), w, 'valid') for i in range(3)], 1)
        v = v[n:2 * n + 1] if reps == 3 else v; now = bad[np.arange(n + 1), 0]; g = np.linalg.norm(v, axis=1, keepdims=True); q = np.c_[np.sin(g / 2) * v / np.maximum(g, 1e-9), np.cos(g / 2)]
        tip = H[0] + rot(qmul(H[1], q), pts[-1]); print(f'{name:12} 当たっていたコマ {int((now > 0).sum()):3}/{n + 1}  手首の補正 最大{np.degrees(g.max()):3.0f}度  刀先の最低 {tip[:, 1].min():.3f}m')
        if g.max() < 1e-3: return ch
        T0, v0 = ch.get(('HandL', 'rotation'), (T, np.repeat(self.r['HandL'][None], n + 1, 0)))
        if name not in LOOPS:  # 手首の補正も細かいコマでなめらかに
            F = np.linspace(0, end, int(round(end * slash.FPS)) + 1); v = slash.blur(np.stack([np.interp(F, T, v[:, i]) for i in range(3)], 1), 3); T = F; g = np.linalg.norm(v, axis=1, keepdims=True); q = np.c_[np.sin(g / 2) * v / np.maximum(g, 1e-9), np.cos(g / 2)]
        return {**ch, ('HandL', 'rotation'): (T, unit(qmul(sample(T, T0, v0, True), q)))}

    def stance(self):
        T = np.linspace(0, 4, 41); w = np.sin(2 * np.pi * T / 4)[:, None]; b = np.cos(2 * np.pi * T / 4)[:, None]; one = np.ones((len(T), 1)); ch = {}
        for n, q in POSE.items(): ch[n, 'rotation'] = (T, one * q)
        turn = lambda k, amp, base=np.array([0, 0, 0, 1.]): (T, np.array([qmul(euler(*(np.array(k) * amp * x)), base) for x in w[:, 0]]))
        ch['Spine', 'rotation'] = turn((1, 0, 0), .5); ch['Chest', 'rotation'] = turn((-1, 0, 0), .8); ch['Helmet', 'rotation'] = turn((1, 0, 0), .4)
        for s, k in (('L', 1), ('R', -1)): ch['Arm' + s, 'rotation'] = turn((0, k, 0), .7, POSE['Arm' + s])
        # 足の裏が床につく高さに腰を下げる
        rest = self.world({k: v[1][:1] for k, v in ch.items()}, 1); drop = min(rest['BootL'][0][0, 1], rest['BootR'][0][0, 1]) - .10
        ch['Hips', 'translation'] = (T, one * (self.t['Hips'] - [0, drop, 0]) + b * [0, .0015, 0] - [0, .0015, 0])
        return ch

    def cloth(self, name, ch):
        """腰布をひもの物理で揺らし、骨の回転にする"""
        end = max(T[-1] for T, _ in ch.values()); fps, sub = 30, 8; n = max(int(round(end * fps)), 2); T = np.linspace(0, end, n + 1); loop = name in LOOPS
        fine = np.linspace(0, end, n * sub + 1); W = self.world({k: sample(fine, *v, k[1] == 'rotation') for k, v in ch.items()}, len(fine)); dt = end / (n * sub)
        hq0 = self.bind['Hips'][1][0]; hp0 = self.bind['Hips'][0][0]; wind = np.array([0, .0, -WIND.get(name, 0)]); out = {}
        for s in 'LR':
            K = self.knots[s]; seg = np.linalg.norm(np.diff(K, axis=0), axis=1); local = rot(qinv(hq0), K - hp0)
            target = W['Hips'][0][:, None] + rot(W['Hips'][1][:, None], local[None])  # 揺れないときの形
            legs = [(W[a + s][0], W[b + s][0], r) for a, b, r in (('Thigh', 'Shin', .132), ('Shin', 'Boot', .110))]
            p = target[0].copy(); q = p.copy(); rec = []
            cycles = max(3, int(np.ceil(4 / end))) if loop else 1
            if not loop: order = [0] * int(2 / dt) + list(range(len(fine)))
            else: order = list(range(len(fine) - 1)) * cycles + list(range(len(fine)))
            start = len(order) - len(fine)
            for step, f in enumerate(order):
                v = (p - q) / dt; q = p.copy(); flow = wind + (.35 * np.sin(step * dt * 3.1) * np.array([1, 0, .4]) if name in ('Hover',) else 0)
                rel = flow - v; rel *= np.minimum(1, 6 / np.maximum(np.linalg.norm(rel, axis=1, keepdims=True), 1e-6)); acc = np.array([0, -9.8, 0]) + rel * (1.6 + .55 * np.linalg.norm(rel, axis=1, keepdims=True))
                acc += (target[f] - p) * np.array([0, 60, 34, 20, 12, 8])[:, None] + np.array([0, 9.8, 0]) * np.array([0, .8, .6, .5, .4, .35])[:, None]
                p = p + np.clip(v, -14, 14) * dt + acc * dt * dt; p[0] = target[f][0]; p[1] = p[0] + unit(p[1] - p[0]) * seg[0]
                for _ in range(6):
                    for i in range(SASH_N):
                        d = p[i + 1] - p[i]; L = np.linalg.norm(d); e = d * (1 - seg[i] / L)
                        if i == 0: p[1] -= e
                        else: p[i] += e / 2; p[i + 1] -= e / 2
                    for a, b, r in legs:  # 足にめりこませない
                        ab = b[f] - a[f]; t = np.clip(((p - a[f]) @ ab) / (ab @ ab), 0, 1); c = a[f] + t[:, None] * ab; d = p - c; L = np.linalg.norm(d, axis=1); hit = (L < r) & (np.arange(SASH_N + 1) > 0)
                        p[hit] = c[hit] + d[hit] / L[hit, None] * r
                    p[1:, 1] = np.maximum(p[1:, 1], .03); p[0] = target[f][0]
                if step >= start and (step - start) % sub == 0: rec.append(p.copy())
            rec = np.array(rec)
            if loop:  # 終わりを始まりへなじませる
                k = np.clip((np.linspace(0, 1, len(rec)) - .7) / .3, 0, 1); k = (k * k * (3 - 2 * k))[:, None, None]; rec = rec + (rec[:1] - rec[-1:]) * k
            G = W['Hips'][1][::sub]; prev = G
            for i in range(SASH_N):
                b = rot(prev, local[i + 1] - local[i]); G = qmul(align(b, rec[:, i + 1] - rec[:, i]), prev); r = unit(qmul(qinv(prev), G)); prev = G
                for j in range(1, len(r)):
                    if r[j] @ r[j - 1] < 0: r[j] = -r[j]
                out[f'Sash{s}{i}', 'rotation'] = (T, r)
        return out


def torso_weights(P, J, n):
    y = P[:, 1]; s = lambda a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((y - a) / (b - a), 0, 1))
    up, mid = s(1.20, 1.31), s(1.09, 1.16); W = np.zeros((len(P), n)); W[:, J['Chest']] = up; W[:, J['Spine']] = mid * (1 - up); W[:, J['Hips']] = (1 - mid) * (1 - up); return W / W.sum(1, keepdims=True)


def sash_weights(P, side, J, n):
    q = P * ([-1, 1, 1] if side == 'L' else [1, 1, 1]); s = np.linspace(0, 1.1, 221); c = sash_curve(s)[0]
    v = s[((q[:, None] - c[None]) ** 2).sum(-1).argmin(1)]; k = np.clip(v * SASH_N - .5, 0, SASH_N - 1); i = np.minimum(k.astype(int), SASH_N - 2); f = k - i
    W = np.zeros((len(P), n)); a = np.array([J[f'Sash{side}{j}'] for j in range(SASH_N)]); r = np.arange(len(P)); W[r, a[i]] = 1 - f; W[r, a[i + 1]] = f; return W


def occlusion(P, N, F, tree, reach=.032):
    i = np.arange(40) + .5; ph = np.pi * (1 + 5 ** .5) * i; cz = np.sqrt(1 - i / 40); H = np.stack([np.cos(ph) * np.sqrt(1 - cz ** 2), np.sin(ph) * np.sqrt(1 - cz ** 2), cz], 1)
    out = np.ones(len(P)); a = np.where(np.abs(N[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]]); t = unit(np.cross(a, N)); b = np.cross(N, t)
    for i in range(len(P)):
        s = 0.; o = Vector(P[i] + N[i] * .0012)
        for q in H[:, :1] * t[i] + H[:, 1:2] * b[i] + H[:, 2:] * N[i]:
            hit = tree.ray_cast(o, Vector(q), reach)[3]
            if hit is not None: s += 1 - hit / reach
        out[i] = 1 - s / len(H)
    for _ in range(2):
        t, n = out.copy(), np.ones(len(out))
        for a, b in ((0, 1), (1, 2), (2, 0)): np.add.at(t, F[:, a], out[F[:, b]]); np.add.at(n, F[:, a], 1)
        out = t / n
    return out


def export(mesh, out):
    src = Source(); rig = Rig(src); J, nj = rig.J, len(rig.names); groups = {}; allP, allF, k = [], [], 0
    for mat, bone, P, N, UV, F in mesh.parts:
        if bone == 'Torso': W = torso_weights(P, J, nj)
        elif bone in ('SashR', 'SashL'): W = sash_weights(P, bone[-1], J, nj)
        else: W = np.zeros((len(P), nj)); W[:, J[bone]] = 1
        groups.setdefault(mat, []).append((P, N, UV, W, F)); allP.append(P); allF.append(F + k); k += len(P)
    allP, allF = np.concatenate(allP), np.concatenate(allF); tree = BVHTree.FromPolygons(allP.tolist(), allF.tolist())
    buf, views, acc, seen = bytearray(), [], [], {}
    CT = {np.float32: 5126, np.uint32: 5125, np.uint16: 5123, np.uint8: 5121, np.int16: 5122}

    def put(data, target=None):
        if (data, target) in seen: return seen[data, target]
        while len(buf) % 4: buf.append(0)
        v = {'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(data)}
        if target: v['target'] = target
        buf.extend(data); views.append(v); seen[data, target] = len(views) - 1; return len(views) - 1

    def accessor(a, kind, target=None, norm=False, bounds=False):
        a = np.ascontiguousarray(a); d = {'bufferView': put(a.tobytes(), target), 'componentType': CT[a.dtype.type], 'count': len(a), 'type': kind}
        if norm: d['normalized'] = True
        if bounds: d['min'], d['max'] = a.reshape(len(a), -1).min(0).tolist(), a.reshape(len(a), -1).max(0).tolist()
        acc.append(d); return len(acc) - 1

    images = mats.images(); names = list(images); order = [n for n in mats.MATERIALS if n in groups]
    g = {'asset': {'version': '2.0', 'generator': 'build_kagero.py'}, 'scene': 0, 'scenes': [{'name': 'KAGERO', 'nodes': [nj + 1]}],
         'images': [{'name': n, 'mimeType': 'image/png', 'bufferView': put(images[n])} for n in names], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}],
         'textures': [{'sampler': 0, 'source': i} for i in range(len(names))], 'materials': [mats.material(n, names) for n in order]}
    g['extensionsUsed'] = sorted({e for q in g['materials'] for e in q.get('extensions', {})})
    g['nodes'] = [{'name': n, 'translation': rig.t[n].tolist(), 'rotation': rig.r[n].tolist(), **({'children': c} if (c := [J[k] for k in rig.names if rig.parent[k] == n]) else {})} for n in rig.names]
    g['nodes'] += [{'name': 'KAGERO', 'mesh': 0, 'skin': 0}, {'name': 'Motion', 'children': [nj, 0]}]
    ibm = []
    for n in rig.names:
        t, q = rig.bind[n][0][0], rig.bind[n][1][0]; M = np.eye(4); R = np.stack([rot(q, e) for e in np.eye(3)], 1); M[:3, :3] = R.T; M[:3, 3] = -R.T @ t; ibm.append(M.T.ravel())
    g['skins'] = [{'joints': list(range(nj)), 'skeleton': 0, 'inverseBindMatrices': accessor(np.array(ibm, np.float32), 'MAT4')}]
    prims, tri, vert = [], 0, 0
    for mat in order:
        L = groups[mat]; P, N, UV, W = (np.concatenate([q[i] for q in L]) for i in range(4)); o = np.cumsum([0] + [len(q[0]) for q in L[:-1]]); F = np.concatenate([q[4] + k for q, k in zip(L, o)])
        top4 = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, top4, 1); w8 = np.round(w / w.sum(1, keepdims=True) * 255).astype(int); w8[:, 0] += 255 - w8.sum(1); top4 = np.where(w8 > 0, top4, 0)
        N = unit(N); ao = np.ones(len(P)) if mat in ('Glow', 'Heat', 'Sash') else np.clip(.14 + .97 * occlusion(P, N, F, tree), 0, 1)
        c = np.c_[np.repeat(np.round(ao * 255)[:, None], 3, 1), np.full(len(P), 255)].astype(np.uint8)
        prims.append({'attributes': {'POSITION': accessor(P.astype(np.float32), 'VEC3', 34962, bounds=True), 'NORMAL': accessor(N.astype(np.float32), 'VEC3', 34962), 'TEXCOORD_0': accessor((UV * mats.TILES.get(mat, 20)).astype(np.float32), 'VEC2', 34962),
                                     'COLOR_0': accessor(c, 'VEC4', 34962, True), 'JOINTS_0': accessor(top4.astype(np.uint8), 'VEC4', 34962), 'WEIGHTS_0': accessor(w8.astype(np.uint8), 'VEC4', 34962, True)},
                      'indices': accessor(F.ravel().astype(np.uint32 if len(P) > 65535 else np.uint16), 'SCALAR', 34963), 'material': order.index(mat)})
        tri += len(F); vert += len(P); print(f'{mat:9} {len(P):6} 頂点 {len(F):6} 面')
    g['meshes'] = [{'name': 'Kagero', 'primitives': prims}]; g['animations'] = []
    for name, ch in rig.clips.items():
        a = {'name': name, 'channels': [], 'samplers': []}
        for (n, path), (T, v) in {**ch, **rig.cloth(name, ch)}.items():
            if len(T) > 2 and np.ptp(v, 0).max() < 1e-7: T, v = T[[0, -1]], v[[0, -1]]
            q = path == 'rotation'; v = np.round(np.clip(v, -1, 1) * 32767).astype(np.int16) if q else v.astype(np.float32)
            a['samplers'].append({'input': accessor(np.asarray(T, np.float32)[:, None], 'SCALAR', bounds=True), 'output': accessor(v, 'VEC4' if q else 'VEC3', norm=q), 'interpolation': 'LINEAR'})
            a['channels'].append({'sampler': len(a['samplers']) - 1, 'target': {'node': J[n], 'path': path}})
        g['animations'].append(a)
    while len(buf) % 4: buf.append(0)
    g['accessors'], g['bufferViews'], g['buffers'] = acc, views, [{'byteLength': len(buf)}]
    js = json.dumps(g, ensure_ascii=False, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    Path(out).write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(buf)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(buf), b'BIN\0') + bytes(buf))
    print('合計', vert, '頂点', tri, '面', Path(out).stat().st_size, 'bytes', 'OK' if np.isfinite(allP).all() else 'NaN あり')
