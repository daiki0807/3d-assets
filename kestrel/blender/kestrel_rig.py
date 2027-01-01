"""KESTREL の骨組み・立ち姿と、GLB の書き出し

骨組みは gravis/Gravis.glb から受けつぐ。回転の計算などは kagero/blender/rig.py を共用する。
骨の名前の R は +X 側（本人の左手）。銃は本人の右手（HandL）の中の骨 Gun につく。Muzzle は銃口（ゲームで弾が出る所）、Barrel は銃身のつけ根で、2つを結ぶと銃身の向きになる。"""
import json, struct, sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
from armor_kit import unit
from rig import qmul, qinv, rot, align, euler, Source, torso_weights, occlusion  # align は glaive.py が使う
from slash import steady
import kestrel_materials as mats

ARM_X, GRAVIS_ARM_X = .258, .285  # 肩の位置
LOOPS = ('Stance', 'Idle', 'Run', 'Auto', 'Stride')
FPS = 60

# ---------- 銃（右手の中での位置と向き） ----------
# 腕を下げた姿での値。銃身 BORE は前腕の先へ、銃の上 TOP は親指の側へ向く。BLADE はにぎりの軸（親指の側が +）
GRIP = np.array([-ARM_X + .035, .838, .008]); BORE, TOP = np.array([0, -1., 0]), np.array([0, 0, 1.]); BLADE = unit(TOP + BORE * .32)
BARREL, MUZZLE, GUARD = .092, .72, (.262, .046)  # 銃身の高さ、銃口までの長さ、左手がにぎる所（前へ、上へ）


def _fingers():
    """左手（骨の名前は R）の指。付け根と、節ごとの先の位置、太さ"""
    out = {}
    for j, z in enumerate((.054, .023, -.008, -.038)):
        L = [np.array([ARM_X, .842, z])]
        for k, l in enumerate((.038, .029, .021)): a = np.radians((10, 30, 50)[k]); L.append(L[-1] + l * np.array([-np.sin(a), -np.cos(a), 0]))
        out[f'FingerR{j}'] = (L[0], L[1:], (.0128, .0134, .0128, .0114)[j])
    L = [np.array([ARM_X - .006, .902, .036])]
    for d, l in zip(((-.18, -.62, .76), (-.26, -.82, .50), (-.30, -.93, .20)), (.036, .030, .022)): L.append(L[-1] + unit(np.array(d)) * l)
    out['ThumbR'] = (L[0], L[1:], .0130); return out


LEFT_FINGERS = _fingers()
# 設定画の立ち姿。骨の中の向き: x=本人の左右、y=後ろ、z=上
POSE = {
    'ArmL': euler(-4, 21, 0), 'ElbowL': euler(-20, 3, 0), 'HandL': euler(-8, 4, 0),
    'ArmR': euler(2, -20, 0), 'ElbowR': euler(-14, -3, 0), 'HandR': euler(-4, 0, 0),
    'ThighL': euler(-2, 9, -11), 'ThighR': euler(-2, -9, 11), 'ShinL': euler(4, 0, 0), 'ShinR': euler(4, 0, 0), 'BootL': euler(-2, -9, -5), 'BootR': euler(-2, 9, 5),
}


class Rig:
    def __init__(self, src, fast=False):
        g = src.g; keep = [n['name'] for n in g['nodes'] if not n['name'].startswith(('Silk', 'Finger')) and n['name'] not in ('GRAVIS', 'Motion')]
        self.parent, self.t, self.r = {}, {}, {}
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
        bone('Gun', 'HandL', GRIP); bone('Barrel', 'Gun', GRIP + TOP * BARREL); bone('Muzzle', 'Gun', GRIP + BORE * MUZZLE + TOP * BARREL)
        for n, (p, q, _) in LEFT_FINGERS.items():
            for k, s in enumerate(('', 'b', 'c')): bone(n + s, 'HandR' if k == 0 else n + ('', 'b')[k - 1], p if k == 0 else q[k - 1])
        for s in 'LR': bone('Pad' + s, 'Clavicle' + s, where('Arm' + s))  # 肩当て。腕のひねりには付いていかない
        self.names = []

        def visit(n):
            self.names.append(n)
            for c in [c for c, p in self.parent.items() if p == n]: visit(c)
        visit('Hips'); self.J = {n: i for i, n in enumerate(self.names)}; self.bind = self.world({}, 1)
        st = self.stance(); self.clips = {'Stance': st}
        if not fast:
            import gunplay
            self.clips.update(gunplay.build_all(self, st, sys.modules[__name__]))

    def world(self, ch, count):
        """各コマの、骨の位置と向き"""
        out = {}
        for n in self.names:
            t = ch.get((n, 'translation'), np.repeat(self.t[n][None], count, 0)); r = ch.get((n, 'rotation'), np.repeat(self.r[n][None], count, 0)); p = self.parent[n]
            out[n] = (t, r) if p is None else (out[p][0] + rot(out[p][1], t), qmul(out[p][1], r))
        return out

    def pad(self, ch):
        """肩当ての向き。腕の上げ下げにだけ、少し控えめに付いていく"""
        out = {}
        if ('ArmL', 'rotation') not in ch: return out  # 下半身だけの動き
        for s in 'LR':
            T, q = ch['Arm' + s, 'rotation']; twist = unit(np.c_[np.zeros((len(q), 2)), q[:, 2:]] + [0, 0, 0, 1e-9]); w = steady(qmul(q, qinv(twist))); w = w * np.where(w[:, 3:] < 0, -1, 1)
            out['Pad' + s, 'rotation'] = (T, steady(unit(w * .55 + np.array([0, 0, 0, .45]))))
        return out

    def stance(self):
        T = np.linspace(0, 4, 41); w = np.sin(2 * np.pi * T / 4)[:, None]; b = np.cos(2 * np.pi * T / 4)[:, None]; one = np.ones((len(T), 1)); ch = {}
        for n, q in POSE.items(): ch[n, 'rotation'] = (T, one * q)
        turn = lambda k, amp, base=np.array([0, 0, 0, 1.]): (T, np.array([qmul(euler(*(np.array(k) * amp * x)), base) for x in w[:, 0]]))
        ch['Spine', 'rotation'] = turn((1, 0, 0), .5); ch['Chest', 'rotation'] = turn((-1, 0, 0), .8); ch['Helmet', 'rotation'] = turn((1, 0, 0), .4)
        for s, k in (('L', 1), ('R', -1)): ch['Arm' + s, 'rotation'] = turn((0, k, 0), .7, POSE['Arm' + s])
        rest = self.world({k: v[1][:1] for k, v in ch.items()}, 1); drop = min(rest['BootL'][0][0, 1], rest['BootR'][0][0, 1]) - .10  # 足の裏が床につく高さに腰を下げる
        ch['Hips', 'translation'] = (T, one * (self.t['Hips'] - [0, drop, 0]) + b * [0, .0015, 0] - [0, .0015, 0])
        return ch


def export(mesh, out, fast=False, plain=False):
    rig = Rig(Source(), fast); J, nj = rig.J, len(rig.names); groups = {}; allP, allF, k = [], [], 0
    for mat, bone, P, N, UV, F in mesh.parts:
        if bone == 'Torso': W = torso_weights(P, J, nj)
        else: W = np.zeros((len(P), nj)); W[:, J[bone]] = 1
        groups.setdefault(mat, []).append((P, N, UV, W, F))
        if bone == 'Gun': continue  # 手から動く銃の影は、体に焼きこまない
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
    g = {'asset': {'version': '2.0', 'generator': 'build_kestrel.py'}, 'scene': 0, 'scenes': [{'name': 'KESTREL', 'nodes': [nj + 1]}],
         'images': [{'name': n, 'mimeType': 'image/png', 'bufferView': put(images[n])} for n in names], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}],
         'textures': [{'sampler': 0, 'source': i} for i in range(len(names))], 'materials': [mats.material(n, names) for n in order]}
    g['extensionsUsed'] = sorted({e for q in g['materials'] for e in q.get('extensions', {})})
    g['nodes'] = [{'name': n, 'translation': rig.t[n].tolist(), 'rotation': rig.r[n].tolist(), **({'children': c} if (c := [J[k] for k in rig.names if rig.parent[k] == n]) else {})} for n in rig.names]
    g['nodes'] += [{'name': 'KESTREL', 'mesh': 0, 'skin': 0}, {'name': 'Motion', 'children': [nj, 0]}]; ibm = []
    for n in rig.names:
        t, q = rig.bind[n][0][0], rig.bind[n][1][0]; M = np.eye(4); R = np.stack([rot(q, e) for e in np.eye(3)], 1); M[:3, :3] = R.T; M[:3, 3] = -R.T @ t; ibm.append(M.T.ravel())
    g['skins'] = [{'joints': list(range(nj)), 'skeleton': 0, 'inverseBindMatrices': accessor(np.array(ibm, np.float32), 'MAT4')}]; prims, tri, vert = [], 0, 0
    for mat in order:
        L = groups[mat]; P, N, UV, W = (np.concatenate([q[i] for q in L]) for i in range(4)); o = np.cumsum([0] + [len(q[0]) for q in L[:-1]]); F = np.concatenate([q[4] + k for q, k in zip(L, o)])
        top4 = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, top4, 1); w8 = np.round(w / w.sum(1, keepdims=True) * 255).astype(int); w8[:, 0] += 255 - w8.sum(1); top4 = np.where(w8 > 0, top4, 0)
        N = unit(N); ao = np.ones(len(P)) if fast or plain or mat in mats.NO_AO else np.clip(.14 + .97 * occlusion(P, N, F, tree), 0, 1)
        if mat == 'Gun': ao = np.maximum(ao, .6)
        c = np.c_[np.repeat(np.round(ao * 255)[:, None], 3, 1), np.full(len(P), 255)].astype(np.uint8)
        prims.append({'attributes': {'POSITION': accessor(P.astype(np.float32), 'VEC3', 34962, bounds=True), 'NORMAL': accessor(N.astype(np.float32), 'VEC3', 34962), 'TEXCOORD_0': accessor((UV * mats.TILES.get(mat, 20)).astype(np.float32), 'VEC2', 34962),
                                     'COLOR_0': accessor(c, 'VEC4', 34962, True), 'JOINTS_0': accessor(top4.astype(np.uint8), 'VEC4', 34962), 'WEIGHTS_0': accessor(w8.astype(np.uint8), 'VEC4', 34962, True)},
                      'indices': accessor(F.ravel().astype(np.uint32 if len(P) > 65535 else np.uint16), 'SCALAR', 34963), 'material': order.index(mat)})
        tri += len(F); vert += len(P); print(f'{mat:9} {len(P):6} 頂点 {len(F):6} 面')
    g['meshes'] = [{'name': 'Kestrel', 'primitives': prims}]; g['animations'] = []
    for name, ch in rig.clips.items():
        a = {'name': name, 'channels': [], 'samplers': []}
        for (n, path), (T, v) in {**ch, **rig.pad(ch)}.items():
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
