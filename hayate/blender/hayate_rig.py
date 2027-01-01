"""HAYATE の骨組み・動き・片マントの揺れと、GLB の書き出し

骨組みともとの動きは gravis/Gravis.glb から受けつぐ。回転の計算などは kagero/blender/rig.py を共用する。
骨の名前の R は +X 側（本人の左手）。弓は HandR が持ち、HandL が弦を引く。"""
import json, struct, sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
from armor_kit import unit, loft
from rig import qmul, qinv, rot, align, euler, sample, Source, torso_weights, occlusion
from slash import blur, steady
import hayate_materials as mats

ARM_X, GRAVIS_ARM_X = .252, .285  # 肩の位置
WIND = {'Walk': 1.1, 'Run': 6.2, 'Flight': 8., 'Hover': .5}  # その場で動く動作の、前から受ける風 m/s
LOOPS = ('Stance', 'Idle', 'Walk', 'Run', 'Hover', 'Flight')
SOFTEN = {'Shockwave': .07, 'Gravity': .05, 'Dash': .06, 'HeroLanding': .05, 'Jump': .04}
UPPER = ('Spine', 'Chest', 'Helmet', 'ClavicleL', 'ClavicleR', 'ArmL', 'ArmR', 'ElbowL', 'ElbowR', 'HandL', 'HandR')
FPS = 60

# ---------- 弓（手の中での向き） ----------
GRIP = np.array([ARM_X - .030, .840, .010])
BOW_A = np.array([0, 0, 1.])  # 上の先の向き
BOW_S = unit(np.array([.34, -.94, 0]))  # 矢の飛ぶ向き。弦が前腕に当たらないよう少しひねる
BOW_W = np.cross(BOW_A, BOW_S)
bow = lambda a, s, w=0.: GRIP + np.multiply.outer(np.asarray(a, float), BOW_A) + np.multiply.outer(np.asarray(s, float), BOW_S) + np.multiply.outer(np.asarray(w, float), BOW_W)
TIP, STRING, NOCK, HINGE = (.505, -.138), -.138, .030, (.185, .050)  # 弦のかかる所、弦の位置、矢をつがえる高さ、しなりの中心
REST_W = .020  # 矢の通る横ずれ
DRAW_BEND = 16  # 引ききったときの、しなり（度）
HOOK = np.array([-ARM_X + .034, .827, .008])  # 弦をかける指の位置（右手の中）

# ---------- 片マント ----------
CAPE = loft([(1.02, .006, -.004, .365, .170, .205, 2.3), (1.20, .006, -.002, .360, .172, .206, 2.3), (1.35, .004, 0, .352, .172, .203, 2.3), (1.44, 0, 0, .342, .168, .198, 2.3),
             (1.505, 0, 0, .328, .156, .186, 2.25), (1.545, 0, 0, .296, .142, .168, 2.2), (1.572, 0, 0, .222, .124, .142, 2.1), (1.596, 0, 0, .110, .098, .110, 2.0)])
CAPE_U = np.array([45., 70, 92, 115, 140, 162, 181]); CAPE_N = 4; CAPE_TOP = 1.505
HEM = np.array([(-34, 1.560), (-15, 1.532), (0, 1.508), (24, 1.440), (50, 1.385), (76, 1.340), (92, 1.322), (112, 1.296), (135, 1.255), (150, 1.205), (165, 1.140), (181, 1.060)])  # すその高さ
hem = lambda u: np.interp(u, HEM[:, 0], HEM[:, 1])


def _fingers(s):
    out = {}
    for j, z in enumerate((.054, .023, -.008, -.038)):
        L = [np.array([ARM_X, .842, z])]
        for k, l in enumerate((.038, .029, .021)): a = np.radians((10, 30, 50)[k]); L.append(L[-1] + l * np.array([-np.sin(a), -np.cos(a), 0]))
        out[f'Finger{s}{j}'] = (L[0], L[1:], (.0128, .0134, .0128, .0114)[j])
    L = [np.array([ARM_X - .006, .902, .036])]
    for d, l in zip(((-.18, -.62, .76), (-.26, -.82, .50), (-.30, -.93, .20)), (.036, .030, .022)): L.append(L[-1] + unit(np.array(d)) * l)
    out['Thumb' + s] = (L[0], L[1:], .0130); m = np.array([-1, 1, 1]) if s == 'L' else 1
    return {k: (a * m, [q * m for q in b], r) for k, (a, b, r) in out.items()}


FREE_FINGERS = _fingers('L')

# 設定画の立ち姿。骨の中の向き: x=本人の左右、y=後ろ、z=上
POSE = {
    'ArmL': euler(-2, 17, 0), 'ElbowL': euler(-13, 3, 0), 'HandL': euler(-4, 0, 0),
    'ArmR': euler(0, -19, 0), 'ElbowR': euler(-16, -4, 0), 'HandR': euler(-2, 4, 22),
    'ThighL': euler(-2, 8, -10), 'ThighR': euler(-2, -8, 10), 'ShinL': euler(4, 0, 0), 'ShinR': euler(4, 0, 0), 'BootL': euler(-2, -8, -5), 'BootR': euler(-2, 8, 5),
}


class Rig:
    def __init__(self, src, fast=False):
        g = src.g; keep = [n['name'] for n in g['nodes'] if not n['name'].startswith('Silk') and n['name'] not in ('GRAVIS', 'Motion')]
        self.parent, self.t, self.r, self.s = {}, {}, {}, {}
        for n in g['nodes']:
            if n['name'] in keep: self.t[n['name']] = np.array(n.get('translation', [0, 0, 0]), float); self.r[n['name']] = np.array(n.get('rotation', [0, 0, 0, 1]), float)
            for c in n.get('children', []):
                k = g['nodes'][c]['name']
                if k in keep: self.parent[k] = n['name'] if n['name'] in keep else None
        self.k = (ARM_X - .045) / (GRAVIS_ARM_X - .045)
        for a in ('ArmL', 'ArmR'): self.t[a] = self.t[a] * [self.k, 1, 1]
        self.parent['Hips'] = None; B0 = self.r['Hips']; self.B0 = B0; one = np.array([0, 0, 0, 1.]); pos = {}

        def where(n): return self.t[n] if self.parent[n] is None else where(self.parent[n]) + rot(B0, self.t[n])

        def bone(n, parent, at):  # 世界の位置 at に骨を足す
            at = np.asarray(at, float); up = pos[parent] if parent in pos else where(parent)
            self.parent[n] = parent; self.r[n] = one; self.t[n] = rot(qinv(B0), at - up); pos[n] = at
        for n, (p, q, _) in FREE_FINGERS.items():
            for k, s in enumerate(('', 'b', 'c')): bone(n + s, 'HandL' if k == 0 else n + ('', 'b')[k - 1], p if k == 0 else q[k - 1])
        bone('BowU', 'HandR', bow(*HINGE)); bone('BowD', 'HandR', bow(-HINGE[0], HINGE[1])); bone('BowString', 'HandR', bow(NOCK, STRING)); bone('Arrow', 'HandR', bow(NOCK, STRING)); self.s['Arrow'] = .001  # ふだん矢は見えない
        self.knots = np.array([CAPE.f(np.full(CAPE_N + 1, u), np.linspace(CAPE_TOP, hem(u), CAPE_N + 1)) for u in CAPE_U])
        bone('PadL', 'ClavicleL', where('ArmL'))  # 右の肩当て。腕のひねりには付いていかない
        for c in range(len(CAPE_U)):
            for i in range(CAPE_N): bone(f'Cape{c}{i}', 'Chest' if i == 0 else f'Cape{c}{i - 1}', self.knots[c, i])
        self.names = []

        def visit(n):
            self.names.append(n)
            for c in [c for c, p in self.parent.items() if p == n]: visit(c)
        visit('Hips'); self.J = {n: i for i, n in enumerate(self.names)}; self.bind = self.world({}, 1)
        clips = {}
        for a in g['animations']:
            ch = {}
            for c in a['channels']:
                n = g['nodes'][c['target']['node']]['name']; s = a['samplers'][c['sampler']]
                if n in keep and c['target']['path'] in ('rotation', 'translation') and not n.startswith('Finger'):
                    v = src.read(s['output'])
                    if n in ('ArmL', 'ArmR') and c['target']['path'] == 'translation': v = v * [self.k, 1, 1]
                    if n == 'HandR' and c['target']['path'] == 'rotation': v = qmul(v, euler(-10, 0, 14))  # 弓の上の先を少し上げて外へ向ける
                    ch[n, c['target']['path']] = (src.read(s['input']).ravel(), v)
            clips[a['name']] = ch
        st = self.stance(); self.clips = {'Stance': self.clear_bow('Stance', st)}
        import shoot
        me = sys.modules[__name__]; self.clips['Shoot'] = shoot.build(self, self.clips['Stance'], me)
        if not fast: self.clips.update({k: self.clear_bow(k, self.soften(k, v)) for k, v in clips.items()})
        import game_moves
        self.clips.update(game_moves.build(self, self.clips['Stance'], me))

    def world(self, ch, count):
        """各コマの、骨の位置と向き"""
        out = {}
        for n in self.names:
            t = ch.get((n, 'translation'), np.repeat(self.t[n][None], count, 0)); r = ch.get((n, 'rotation'), np.repeat(self.r[n][None], count, 0)); p = self.parent[n]
            out[n] = (t, r) if p is None else (out[p][0] + rot(out[p][1], t), qmul(out[p][1], r))
        return out

    def pad(self, ch):
        """肩当ての向き。腕の上げ下げにだけ、少し控えめに付いていく"""
        if ('ArmL', 'rotation') not in ch: return {}
        T, q = ch['ArmL', 'rotation']; twist = unit(np.c_[np.zeros((len(q), 2)), q[:, 2:]] + [0, 0, 0, 1e-9]); w = steady(qmul(q, qinv(twist))); w = w * np.where(w[:, 3:] < 0, -1, 1)
        return {('PadL', 'rotation'): (T, steady(unit(w * .62 + np.array([0, 0, 0, .38]))))}

    def soften(self, name, ch):
        if name not in SOFTEN: return ch
        end = max(T[-1] for T, _ in ch.values()); T = np.linspace(0, end, int(round(end * FPS)) + 1); s = SOFTEN[name] * FPS
        return {k: (T, unit(blur(steady(sample(T, *v, True)), s))) if k[0] in UPPER and k[1] == 'rotation' else v for k, v in ch.items()}

    def clear_bow(self, name, ch):
        """弓が地面や体に当たるコマだけ、手首をひねって逃がす（前後のコマとなめらかにつなぐ）"""
        end = max(T[-1] for T, _ in ch.values()); n = max(int(round(end * 30)), 2); T = np.linspace(0, end, n + 1); W = self.world({k: sample(T, *v, k[1] == 'rotation') for k, v in ch.items()}, n + 1)
        bp, bq = self.bind['HandR'][0][0], self.bind['HandR'][1][0]; a_ = np.r_[np.linspace(.10, .545, 9), -np.linspace(.10, .545, 9), np.linspace(-.4, .4, 7)]; s_ = np.r_[np.tile(np.interp(np.linspace(.10, .545, 9), [.1, .25, .33, .41, .475, .545], [.05, .055, .03, -.03, -.095, -.15]), 2), np.full(7, STRING)]
        pts = rot(qinv(bq), bow(a_, s_) - bp); vec = [np.zeros(3)] + [np.radians(g) * d for g in range(8, 73, 8) for d in unit(np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], float))]; vec = np.array(vec)
        ang = np.linalg.norm(vec, axis=1, keepdims=True); Q = np.c_[np.sin(ang / 2) * vec / np.maximum(ang, 1e-9), np.cos(ang / 2)]
        P = rot(Q[:, None], pts[None]); H = W['HandR']; world = H[0][:, None, None] + rot(H[1][:, None, None], P[None])  # コマ, 候補, 点
        def hits(world):
            bad = np.maximum(.04 - world[..., 1], 0).sum(-1)
            for p, q, r in (('ThighL', 'ShinL', .115), ('ThighR', 'ShinR', .125), ('ShinL', 'BootL', .09), ('ShinR', 'BootR', .09), ('Hips', 'Chest', .19), ('Chest', 'Helmet', .15), ('ArmL', 'ElbowL', .08), ('ElbowL', 'HandL', .07)):
                A, B = W[p][0][:, None, None], W[q][0][:, None, None]; e = B - A; t = np.clip(((world - A) * e).sum(-1) / (e * e).sum(-1), 0, 1); bad += np.maximum(r - np.linalg.norm(world - A - t[..., None] * e, axis=-1), 0).sum(-1)
            return bad
        bad = hits(world)
        cost = ang[:, 0] ** 2 * .25 + bad * 60; reps = 3 if name in LOOPS else 1; seq = np.concatenate([np.arange(n)] * reps + [[n]]); step = ((vec[:, None] - vec[None]) ** 2).sum(-1) * 14
        best, link = cost[seq[0]], []
        for f in seq[1:]: k = best[:, None] + step; i = k.argmin(0); link.append(i); best = k[i, np.arange(len(vec))] + cost[f]
        path = [int(best.argmin())]
        for i in link[::-1]: path.append(int(i[path[-1]]))
        v = vec[path[::-1]]; w = np.exp(-np.linspace(-1.8, 1.8, 7) ** 2 / 2); w /= w.sum(); v = np.stack([np.convolve(np.pad(v[:, i], 3, 'edge'), w, 'valid') for i in range(3)], 1)
        v = v[n:2 * n + 1] if reps == 3 else v; now = bad[:, 0]; g = np.linalg.norm(v, axis=1, keepdims=True); q = np.c_[np.sin(g / 2) * v / np.maximum(g, 1e-9), np.cos(g / 2)]
        left = hits(H[0][:, None, None] + rot(H[1][:, None, None], rot(q[:, None], pts[None])[:, None]))[:, 0]
        print(f'{name:12} 弓が当たるコマ {int((now > 0).sum()):3} → {int((left > 0).sum()):3} /{n + 1}（残りの深さの合計 最大{left.max() * 100:.1f}cm）  手首の補正 最大{np.degrees(g.max()):3.0f}度')
        if g.max() < 1e-3: return ch
        T0, v0 = ch.get(('HandR', 'rotation'), (T, np.repeat(self.r['HandR'][None], n + 1, 0)))
        return {**ch, ('HandR', 'rotation'): (T, unit(qmul(sample(T, T0, v0, True), q)))}

    def stance(self):
        T = np.linspace(0, 4, 41); w = np.sin(2 * np.pi * T / 4)[:, None]; b = np.cos(2 * np.pi * T / 4)[:, None]; one = np.ones((len(T), 1)); ch = {}
        for n, q in POSE.items(): ch[n, 'rotation'] = (T, one * q)
        turn = lambda k, amp, base=np.array([0, 0, 0, 1.]): (T, np.array([qmul(euler(*(np.array(k) * amp * x)), base) for x in w[:, 0]]))
        ch['Spine', 'rotation'] = turn((1, 0, 0), .5); ch['Chest', 'rotation'] = turn((-1, 0, 0), .8); ch['Helmet', 'rotation'] = turn((1, 0, 0), .4)
        for s, k in (('L', 1), ('R', -1)): ch['Arm' + s, 'rotation'] = turn((0, k, 0), .7, POSE['Arm' + s])
        rest = self.world({k: v[1][:1] for k, v in ch.items()}, 1); drop = min(rest['BootL'][0][0, 1], rest['BootR'][0][0, 1]) - .10  # 足の裏が床につく高さに腰を下げる
        ch['Hips', 'translation'] = (T, one * (self.t['Hips'] - [0, drop, 0]) + b * [0, .0015, 0] - [0, .0015, 0])
        return ch

    def cloth(self, name, ch):
        """片マントを、粒をつないだ布として揺らし、骨の回転にする"""
        end = max(T[-1] for T, _ in ch.values()); fps, sub = 30, 8; n = max(int(round(end * fps)), 2); T = np.linspace(0, end, n + 1); loop = name in LOOPS
        fine = np.linspace(0, end, n * sub + 1); W = self.world({k: sample(fine, *v, k[1] == 'rotation') for k, v in ch.items() if k[1] != 'scale'}, len(fine)); dt = end / (n * sub)
        cp, cq = self.bind['Chest'][0][0], self.bind['Chest'][1][0]; K = self.knots; C = len(K); local = rot(qinv(cq), K - cp); wind = np.array([0, 0, -WIND.get(name, 0)])
        target = W['Chest'][0][:, None, None] + rot(W['Chest'][1][:, None, None], local[None]); seg = np.linalg.norm(np.diff(K, axis=1), axis=-1); side = np.linalg.norm(np.diff(K, axis=0), axis=-1)
        off = lambda b, v: W[b][0] + rot(W[b][1], rot(qinv(self.B0), np.array(v, float)))  # 骨についた点
        caps = [(W['ArmR'][0], W['ElbowR'][0], .088), (W['ElbowR'][0], W['HandR'][0], .074)] + [(off('Hips', (x, .04, -.01)), off('Chest', (x * 1.2, .17, -.005)), .136) for x in (-.05, .05)] + [(off('Hips', (.155, .07, -.02)), off('Hips', (.155, .14, -.02)), .075)]
        stiff = np.array([0, 90, 46, 24, 14])[None, :, None]; hold = np.array([0, .8, .62, .5, .42])[None, :, None]
        p = target[0].copy(); q = p.copy(); rec = []; order = list(range(len(fine) - 1)) * max(3, int(np.ceil(4 / end))) + list(range(len(fine))) if loop else [0] * int(1.5 / dt) + list(range(len(fine))); start = len(order) - len(fine)
        for step, f in enumerate(order):
            v = np.clip((p - q) / dt, -14, 14); q = p.copy(); flow = wind + (.35 * np.sin(step * dt * 3.1) * np.array([1, 0, .4]) if name == 'Hover' else 0)
            rel = flow - v; rel *= np.minimum(1, 6 / np.maximum(np.linalg.norm(rel, axis=-1, keepdims=True), 1e-6)); acc = np.array([0, -9.8, 0]) * (1 - hold) + rel * (1.8 + .5 * np.linalg.norm(rel, axis=-1, keepdims=True)) + (target[f] - p) * stiff
            p = p + v * dt + acc * dt * dt; p[:, 0] = target[f][:, 0]
            for _ in range(7):
                for i in range(CAPE_N):
                    d = p[:, i + 1] - p[:, i]; L = np.linalg.norm(d, axis=1, keepdims=True); e = d * (1 - seg[:, i:i + 1] / L)
                    if i == 0: p[:, 1] -= e
                    else: p[:, i] += e / 2; p[:, i + 1] -= e / 2
                for a in (0, 1):  # となりの列との間かく
                    i = np.arange(a, C - 1, 2); d = p[i + 1, 1:] - p[i, 1:]; L = np.linalg.norm(d, axis=-1, keepdims=True); s0 = side[i, 1:, None]; e = d * (1 - np.clip(L, s0 * .72, s0 * 1.06) / L) * .5; p[i, 1:] += e; p[i + 1, 1:] -= e
                for a, b, r in caps:
                    ab = b[f] - a[f]; t = np.clip(((p - a[f]) @ ab) / (ab @ ab), 0, 1); c = a[f] + t[..., None] * ab; d = p - c; L = np.linalg.norm(d, axis=-1); hit = L < r; hit[:, 0] = False; p[hit] = c[hit] + d[hit] / L[hit, None] * r
                p[:, 1:, 1] = np.maximum(p[:, 1:, 1], .03)
            if step >= start and (step - start) % sub == 0: rec.append(p.copy())
        rec = np.array(rec)
        if loop: k = np.clip((np.linspace(0, 1, len(rec)) - .7) / .3, 0, 1); k = (k * k * (3 - 2 * k))[:, None, None, None]; rec = rec + (rec[:1] - rec[-1:]) * k  # 終わりを始まりへなじませる
        out = {}; G0 = W['Chest'][1][::sub]
        for c in range(C):
            prev = G0
            for i in range(CAPE_N):
                b = rot(prev, local[c, i + 1] - local[c, i]); G = qmul(align(b, rec[:, c, i + 1] - rec[:, c, i]), prev); out[f'Cape{c}{i}', 'rotation'] = (T, steady(unit(qmul(qinv(prev), G)))); prev = G
        return out


def cape_weights(P, J, n):
    """マントの頂点を、まわりの骨になめらかに割りふる"""
    u = np.linspace(-40, 184, 225); v = np.linspace(1.04, 1.59, 111); U, V = np.meshgrid(u, v); S = CAPE.f(U, V).reshape(-1, 3); near = np.concatenate([((q[:, None] - S[None]) ** 2).sum(-1).argmin(1) for q in np.array_split(P, max(1, len(P) // 400))]); pu, pv = U.ravel()[near], V.ravel()[near]
    W = np.zeros((len(P), n)); r = np.arange(len(P)); depth = np.clip((CAPE_TOP - pv) / np.maximum(CAPE_TOP - hem(pu), .03), 0, 1.02); on = np.clip((pu - 32) / 28, 0, 1); on = on * on * (3 - 2 * on)
    x = np.clip(np.interp(pu, CAPE_U, np.arange(len(CAPE_U))), 0, len(CAPE_U) - 1.001); c = x.astype(int); fx = x - c; y = np.clip(depth * CAPE_N - .5, -1, CAPE_N - 1); i = np.floor(y).astype(int); fy = y - i
    for dc, a in ((0, 1 - fx), (1, fx)):
        for di, b in ((0, 1 - fy), (1, fy)):
            k = np.array([J['Chest'] if ii < 0 else J[f'Cape{cc}{min(ii, CAPE_N - 1)}'] for cc, ii in zip(c + dc, i + di)]); np.add.at(W, (r, k), a * b * on)
    np.add.at(W, (r, J['Chest']), 1 - on); return W


def string_weights(P, J, n):
    """弦: 先はしなる腕に、まん中は弦の骨につく"""
    a = (P - GRIP) @ BOW_A; W = np.zeros((len(P), n)); k = np.clip(np.where(a > NOCK, (a - NOCK) / (TIP[0] - NOCK), (NOCK - a) / (TIP[0] + NOCK)), 0, 1); r = np.arange(len(P))
    W[:, J['BowString']] = 1 - k; W[r, np.where(a > NOCK, J['BowU'], J['BowD'])] = k; return W


def export(mesh, out, fast=False):
    rig = Rig(Source(), fast); J, nj = rig.J, len(rig.names); groups = {}; allP, allF, k = [], [], 0
    for mat, bone, P, N, UV, F in mesh.parts:
        if bone == 'Torso': W = torso_weights(P, J, nj)
        elif bone == 'Cape': W = cape_weights(P, J, nj)
        elif bone == 'String': W = string_weights(P, J, nj)
        else: W = np.zeros((len(P), nj)); W[:, J[bone]] = 1
        groups.setdefault(mat, []).append((P, N, UV, W, F))
        if bone in ('Cape', 'String', 'Arrow'): continue  # 動く布の影は焼きこまない
        allP.append(P); allF.append(F + k); k += len(P)
    allP, allF = np.concatenate(allP), np.concatenate(allF); tree = BVHTree.FromPolygons(allP.tolist(), allF.tolist())
    buf, views, acc, seen = bytearray(), [], [], {}; CT = {np.float32: 5126, np.uint32: 5125, np.uint16: 5123, np.uint8: 5121, np.int16: 5122}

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

    images = mats.images(); order = [n for n in mats.MATERIALS if n in groups]; used = {x for n in order for x in mats.MATERIALS[n][3:5] if x}; names = [n for n in images if n in used]
    g = {'asset': {'version': '2.0', 'generator': 'build_hayate.py'}, 'scene': 0, 'scenes': [{'name': 'HAYATE', 'nodes': [nj + 1]}],
         'images': [{'name': n, 'mimeType': 'image/png', 'bufferView': put(images[n])} for n in names], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}],
         'textures': [{'sampler': 0, 'source': i} for i in range(len(names))], 'materials': [mats.material(n, names) for n in order]}
    g['extensionsUsed'] = sorted({e for q in g['materials'] for e in q.get('extensions', {})})
    g['nodes'] = [{'name': n, 'translation': rig.t[n].tolist(), 'rotation': rig.r[n].tolist(), **({'scale': [rig.s[n]] * 3} if n in rig.s else {}), **({'children': c} if (c := [J[k] for k in rig.names if rig.parent[k] == n]) else {})} for n in rig.names]
    g['nodes'] += [{'name': 'HAYATE', 'mesh': 0, 'skin': 0}, {'name': 'Motion', 'children': [nj, 0]}]; ibm = []
    for n in rig.names:
        t, q = rig.bind[n][0][0], rig.bind[n][1][0]; M = np.eye(4); R = np.stack([rot(q, e) for e in np.eye(3)], 1); M[:3, :3] = R.T; M[:3, 3] = -R.T @ t; ibm.append(M.T.ravel())
    g['skins'] = [{'joints': list(range(nj)), 'skeleton': 0, 'inverseBindMatrices': accessor(np.array(ibm, np.float32), 'MAT4')}]; prims, tri, vert = [], 0, 0
    for mat in order:
        L = groups[mat]; P, N, UV, W = (np.concatenate([q[i] for q in L]) for i in range(4)); o = np.cumsum([0] + [len(q[0]) for q in L[:-1]]); F = np.concatenate([q[4] + k for q, k in zip(L, o)])
        top4 = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, top4, 1); w8 = np.round(w / w.sum(1, keepdims=True) * 255).astype(int); w8[:, 0] += 255 - w8.sum(1); top4 = np.where(w8 > 0, top4, 0)
        N = unit(N); ao = np.ones(len(P)) if fast or mat in mats.NO_AO else np.clip(.14 + .97 * occlusion(P, N, F, tree), 0, 1)
        if mat in ('Cape', 'CapeLine'): ao = np.maximum(ao, .55)
        c = np.c_[np.repeat(np.round(ao * 255)[:, None], 3, 1), np.full(len(P), 255)].astype(np.uint8)
        prims.append({'attributes': {'POSITION': accessor(P.astype(np.float32), 'VEC3', 34962, bounds=True), 'NORMAL': accessor(N.astype(np.float32), 'VEC3', 34962), 'TEXCOORD_0': accessor((UV * mats.TILES.get(mat, 20)).astype(np.float32), 'VEC2', 34962),
                                     'COLOR_0': accessor(c, 'VEC4', 34962, True), 'JOINTS_0': accessor(top4.astype(np.uint8), 'VEC4', 34962), 'WEIGHTS_0': accessor(w8.astype(np.uint8), 'VEC4', 34962, True)},
                      'indices': accessor(F.ravel().astype(np.uint32 if len(P) > 65535 else np.uint16), 'SCALAR', 34963), 'material': order.index(mat)})
        tri += len(F); vert += len(P); print(f'{mat:9} {len(P):6} 頂点 {len(F):6} 面')
    g['meshes'] = [{'name': 'Hayate', 'primitives': prims}]; g['animations'] = []
    for name, ch in rig.clips.items():
        a = {'name': name, 'channels': [], 'samplers': []}
        for (n, path), (T, v) in {**ch, **rig.pad(ch), **rig.cloth(name, ch)}.items():
            if len(T) > 2 and np.ptp(v, 0).max() < 1e-7: T, v = T[[0, -1]], v[[0, -1]]
            q = path == 'rotation'; v = np.round(np.clip(v, -1, 1) * 32767).astype(np.int16) if q else v.astype(np.float32)
            a['samplers'].append({'input': accessor(np.asarray(T, np.float32)[:, None], 'SCALAR', bounds=True), 'output': accessor(v, 'VEC4' if q else 'VEC3', norm=q), 'interpolation': 'LINEAR'})
            a['channels'].append({'sampler': len(a['samplers']) - 1, 'target': {'node': J[n], 'path': path}})
        g['animations'].append(a)
    while len(buf) % 4: buf.append(0)
    g['accessors'], g['bufferViews'], g['buffers'] = acc, views, [{'byteLength': len(buf)}]
    js = json.dumps(g, ensure_ascii=False, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    Path(out).write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(buf)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(buf), b'BIN\0') + bytes(buf))
    print('合計', vert, '頂点', tri, '面', len(rig.names), '骨', Path(out).stat().st_size, 'bytes', 'OK' if np.isfinite(allP).all() else 'NaN あり')
