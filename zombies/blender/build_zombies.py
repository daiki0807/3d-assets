"""4種類のゾンビと骸大将（boss）を作り、zombies/models/ に近く用と大勢用の GLB を書き出す。Blender 5.3 で確認。

  blender -b --factory-startup --python zombies/blender/build_zombies.py
  一部だけ: ... -- 出力フォルダ walker,runner
"""
import json, os, struct, sys, tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from zombie_skin import *  # noqa
import zombie_motion as mo

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = Path(args[0]) if args else Path(__file__).resolve().parents[1] / 'models'; OUT.mkdir(parents=True, exist_ok=True)
ONLY = args[1].split(',') if len(args) > 1 else list(LOOKS)
f32 = lambda a: np.ascontiguousarray(a, np.float32)


# ---------- 画像 ----------
def jpeg(a, quality=88):
    """(縦, 横, 3) の 0〜1 の画像を JPEG にする"""
    h, w, _ = a.shape; im = bpy.data.images.new('t', w, h); px = np.ones((h, w, 4), np.float32); px[..., :3] = np.clip(a[::-1], 0, 1); im.pixels.foreach_set(px.ravel())
    f = Path(tempfile.gettempdir()) / f'zombie_{os.getpid()}.jpg'; im.file_format = 'JPEG'; im.filepath_raw = str(f); im.save(quality=quality); bpy.data.images.remove(im); d = f.read_bytes(); f.unlink(); return d


def noise(n, power, seed, sx=1., sy=1.):
    r = np.random.default_rng(seed); f = np.hypot(np.fft.fftfreq(n)[:, None] * sy, np.fft.fftfreq(n)[None] * sx); f[0, 0] = 1; a = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) / (f * n) ** power).real; return (a - a.mean()) / a.std()


def bumps(h, k):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; n = np.dstack([-gx, gy, np.ones_like(h)]); return jpeg(n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5, 90)


def pictures():
    n = 256; y, x = np.mgrid[0:n, 0:n] / n; t = 2 * np.pi; o = {}
    o['twill_n'] = bumps((.5 + .5 * np.sin(t * (32 * x + 32 * y))) * .5 + noise(n, 1.2, 1) * .30, 1.3); o['jersey_n'] = bumps(noise(n, 1., 2) * .4 + .25 * np.sin(t * 40 * x) * np.sin(t * 40 * y), 1.2); o['denim_n'] = bumps(np.sin(t * (40 * x + 40 * y)) * .35 + noise(n, .7, 4, .12, 1) * .25, 1.4)
    o['leather_n'] = bumps(np.abs(noise(n, 1.4, 5)) * .7, 2.2); o['hair_n'] = bumps(noise(n, 1.1, 6, .22, 9) * .8 + np.sin(t * 24 * x + noise(n, 2, 7) * .8) * .5, 1.8); o['flesh_n'] = bumps(-np.abs(noise(n, 1.5, 8)) * .9 + noise(n, 1., 9) * .28, 1.7)
    return o


def head_picture(w, n=1024):
    """頭の表面を全方向から調べて、その場所の色をぬる"""
    m = n // 2; b, a = np.meshgrid((np.arange(m) + .5) / m, (np.arange(m) + .5) / m, indexing='ij'); lo, la = (a - .5) * 2 * np.pi, (.5 - b) * np.pi; d = np.stack([np.sin(lo) * np.cos(la), np.sin(la), np.cos(lo) * np.cos(la)], -1).reshape(-1, 3).astype(F)
    one = {**w, 'head': 1.}; r = np.full(len(d), .17, F); c = np.array(HC, F)
    for _ in range(46): q = c + d * r[:, None]; r = np.maximum(r - .75 * head([q[:, 0], q[:, 1], q[:, 2]], one), .02)
    q = (c + d * r[:, None]).reshape(m, m, 3); up = np.concatenate([q[:, -1:], q, q[:, :1]], 1); up = np.concatenate([up[:1], up, up[-1:]], 0); k = (np.arange(n) + .5) / 2 + .5; i = np.floor(k).astype(int); t = (k - i).astype(F)
    up = up[i] * (1 - t)[:, None, None] + up[np.minimum(i + 1, m + 1)] * t[:, None, None]; up = up[:, i] * (1 - t)[None, :, None] + up[:, np.minimum(i + 1, m + 1)] * t[None, :, None]
    return jpeg(srgb(paint_head(up.reshape(-1, 3), one).reshape(n, n, 3) * np.clip(1 + .05 * noise(n, 1.0, 16), .8, 1.2)[..., None]), 90)


# ---------- 形 ----------
def lower_arms(P, N, W, sx):
    k = sum(W[:, J[n + s]] for n in ('Arm', 'Elbow', 'Hand') for s in 'LR'); Q, M = P.copy(), N.copy()
    for s, m in ((-1, P[:, 0] < 0), (1, P[:, 0] >= 0)):
        c, d = np.cos(-A * s), np.sin(-A * s); r = np.array([[c, -d, 0], [d, c, 0], [0, 0, 1]]); o = np.array([s * sx, SY, SZ]); Q[m] = P[m] * (1 - k[m, None]) + ((P[m] - o) @ r.T + o) * k[m, None]; M[m] = N[m] * (1 - k[m, None]) + (N[m] @ r.T) * k[m, None]
    return Q, unit(M)


def cube_uv(P, T, size):
    f = np.abs(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])); a = np.argmax(f * [1, .75, 1], 1); ids, inv = np.unique(T + (a * len(P))[:, None], return_inverse=True); v, a = ids % len(P), ids // len(P); q = P[v]
    return v, np.where((a == 0)[:, None], q[:, [2, 1]], np.where((a == 1)[:, None], q[:, [0, 2]], q[:, [0, 1]])) / size * [1, -1], inv.reshape(-1, 3)


def round_uv(P, T, w):
    """頭の後ろの合わせ目で、画像が逆向きに流れないようにする"""
    uv = skull_uv(P, w); u = uv[:, 0][T]; far = (u.max(1) - u.min(1) > .5)[:, None] & (u < .5); ids, inv = np.unique(T + far * len(P), return_inverse=True); v = ids % len(P); return v, uv[v] + np.c_[ids // len(P), 0 * v], inv.reshape(-1, 3)


def bones(w): return JN + [n for n, _, _ in w.get('extra', ())]


def pull(P, mode, w):
    """重み。背中のうで（Oni*）は、左右それぞれの骨に丸ごとつける"""
    names = bones(w); extra = mode.startswith('Oni'); W = np.zeros((len(P), len(names)))
    if extra:
        for s, m in (('L', P[:, 0] < 0), ('R', P[:, 0] >= 0)): W[m, names.index(mode + s)] = 1
    else: W[:, :len(JN)] = weights(P, mode, w)
    return W


def shapes(w, detail):
    """服に隠れて見えない面は捨てる"""
    L = w['layers'](w); raw = [(l, *surface(l['fn'], l['lo'], l['hi'], l['cell'] * (1 if detail > .5 else 1.25), max(int(l['tris'] * detail), 60))) for l in L]; ao = shade([r[1:] for r in raw], rays=36 if detail > .5 else 24); out = []
    for i, ((l, P, N, T), s) in enumerate(zip(raw, ao)):
        hid = np.zeros(len(P), bool)
        for k, q in enumerate(L):
            if k != i and q['mat'] not in ('Hair', 'Eye', 'Bone') and not (q['mat'] == 'Head' and l['mat'] in ('Eye', 'Bone')):
                m = np.all((P > np.array(q['lo']) + .004) & (P < np.array(q['hi']) - .004), 1)
                if m.any(): p = P[m]; h = hid[m]; h |= q['fn']([p[:, 0], p[:, 1], p[:, 2]]) < (-.0045 if detail > .5 else -.006); hid[m] = h
        T = T[~hid[T].all(1)]; use, inv = np.unique(T, return_inverse=True)
        if len(use): out.append((l, P[use], N[use], inv.reshape(-1, 3), s[use]))
    return out


BAKED = ('Flesh', 'Cloth', 'Jersey', 'Denim', 'Leather', 'Iron', 'Steel')  # 近く用で、体の画像に色を焼きつける材質


def unfold(groups):
    """面を平らに広げて、1枚の画像に並べる。groups: [(P, T, 大きさの倍率), ...] -> 面の角ごとの座標"""
    P = np.concatenate([p * k + [3. * i, 0, 0] for i, (p, _, k) in enumerate(groups)]); T = np.concatenate([t + o for (_, t, _), o in zip(groups, np.cumsum([0] + [len(g[0]) for g in groups[:-1]]))])
    me = bpy.data.meshes.new('u'); me.from_pydata(P.tolist(), [], T.tolist()); o = bpy.data.objects.new('u', me); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=np.radians(50), island_margin=.003, area_weight=.3); bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); assert len(me.polygons) == len(T); bpy.data.objects.remove(o); return uv.reshape(-1, 3, 2)


def pack(im, far):
    """焼きつけた画像を、GLB に入れる JPEG にする。でこぼこは大勢用だけ（近く用は布目の画像を使う）"""
    small = half(im); gl = np.dstack([np.ones(small.shape[:2]), small[..., 6], small[..., 7]]); return {'body': jpeg(im[..., :3], 86), 'gloss': jpeg(gl, 84), **({'relief': jpeg(im[..., 3:6], 86), 'glow': jpeg(small[..., 8:], 84)} if far else {})}


def mesh(w, far=False):
    """材質ごとの [位置, 法線, 画像の座標, 布目の座標, 重み, 色, 面] と、体の画像（色・でこぼこ・つや・光る所）。far: 全部を1つの材質にまとめる"""
    w = {**w, 'far': far}; S = shapes(w, w.get('thin', .34) if far else 1.); pick = [i for i, s in enumerate(S) if far or s[0]['mat'] in BAKED]; out, parts = {}, []; zoom = {'Head': 1.9, 'Eye': 1.9, 'Bone': 1.3} if far else {}
    flat = dict(zip(pick, np.split(U := unfold([(S[i][1], S[i][3], zoom.get(S[i][0]['mat'], 1.)) for i in pick]), np.cumsum([len(S[i][3]) for i in pick])[:-1])))
    for i, (l, P, N, T, s) in enumerate(S):
        mat = l['mat']; base = l.get('col', (1, 1, 1)); tint = l.get('paint') or (lambda P, N, c: c); low = {'Head': .45, 'Flesh': .35, 'Eye': .8}.get(mat, .22); ao = (low + (1 - low) * np.clip(s * 1.12, 0, 1) ** 1.25)[:, None]; col = np.ones((len(P), 3)); W = pull(P, l['bone'], w); uv = np.zeros((len(P), 2)); v, tile, t = np.arange(len(P)), uv, T
        if i in flat:
            gain = 1.5 if mat == 'Eye' else 1.; parts.append(dict(uv=flat[i], P=P[T], N=N[T], mat=mat, fn=l['fn'], glow=l.get('glow') or (eye_glow(w, w.get('eye', (1., .42, .07))) if mat == 'Eye' else None), paint=(lambda q, w=w: paint_head(np.stack(hp(q.T, w), 1), w)) if mat == 'Head' and 'paint' not in l else (lambda q, f=tint, b=base, g=gain: f(q, None, np.ones((len(q), 3)) * b) * g)))
            v, tile, t = cube_uv(P, T, MATS[mat][3]) if not far else (v, tile, t); key = np.c_[v[t].ravel(), np.round(flat[i].reshape(-1, 2) * 8192), np.round(tile[t].reshape(-1, 2) * 64)]; _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); tile = tile[t].reshape(-1, 2)[first]; v = v[t].ravel()[first]; uv = flat[i].reshape(-1, 2)[first] * [1, -1] + [0, 1]; t = inv.reshape(-1, 3)
        elif mat == 'Head': col[in_mouth(np.stack(hp(P.T, w), 1))] = [.16, .025, .025]; v, uv, t = round_uv(P, T, w); tile = uv * [5, 3]
        else: col = tint(P, N, col * base); tile = np.c_[np.abs(np.arctan2(P[:, 0], P[:, 2] + .02)) * .085, P[:, 1] / 2.5] / MATS[mat][3]
        P, N = lower_arms(P, N, W, w['sx']); out.setdefault('One' if far else mat, []).append((P[v], N[v], uv, tile, W[v], (col * ao)[v], t))
    return {k: [np.concatenate([q[i] for q in L]) for i in range(6)] + [np.concatenate([q[6] + o for q, o in zip(L, np.cumsum([0] + [len(q[0]) for q in L[:-1]]))])] for k, L in out.items()}, pack(bake_skin(parts, [s[0] for s in S], w, w.get('pixels', 1024) if far else 2048), far)


# ---------- 動き ----------
def bake(w, P, W):
    """全部の動きを計算する。体の一番低い所を調べ、地面にめりこむコマは持ち上げる"""
    at = mo.joints(w); rest = np.array([at[n] for n in JN]); out, report = {}, {}
    for name, poses in mo.clips(w).items():
        qs, hs, lows = [], [], []
        for p in poses:
            L, H = mo.solve(p, at); G, T = mo.world(L, H, at); g, t = np.array([G[n] for n in JN]), np.array([T[n] for n in JN]); y = np.einsum('vb,bv->v', W, np.einsum('bj,bvj->bv', g[:, 1], P[None] - rest[:, None]) + t[:, 1:2]); low = y.min(); move = -low * (p['ground'] if low > 0 else 1) if name != 'Rise' or p['ik'] > .99 else 0
            H = H + [0, move, 0]; lows.append(low + move); hs.append(H); qs.append([mo.quat(L[n]) for n in JN])
        q = np.array(qs)
        for i in range(1, len(q)): q[i] *= np.where((q[i] * q[i - 1]).sum(-1, keepdims=True) < 0, -1, 1)
        h = np.array(hs)
        if name != 'Rise': s = h[:, 1].copy(); h[1:-1, 1] = np.maximum((s[:-2] + 2 * s[1:-1] + s[2:]) / 4, s[1:-1] - .004)  # 持ち上げた量のがたつきをならす
        out[name] = (q, h); report[name] = (min(lows), max(lows), len(q))
    return out, report


# ---------- 書き出し ----------
class Glb:
    def __init__(s): s.buf = bytearray(); s.g = {'asset': {'version': '2.0', 'generator': 'build_zombies.py'}, 'scene': 0, 'nodes': [], 'meshes': [], 'skins': [], 'materials': [], 'images': [], 'textures': [], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}], 'animations': [], 'accessors': [], 'bufferViews': []}; s.tex = {}

    def put(s, d, target=None):
        while len(s.buf) % 4: s.buf.append(0)
        s.g['bufferViews'].append({'buffer': 0, 'byteOffset': len(s.buf), 'byteLength': len(d), **({'target': target} if target else {})}); s.buf.extend(d); return len(s.g['bufferViews']) - 1

    def acc(s, a, kind, target=None, norm=False, bounds=False):
        a = np.ascontiguousarray(a); s.g['accessors'].append({'bufferView': s.put(a.tobytes(), target), 'componentType': {'f4': 5126, 'u4': 5125, 'u2': 5123, 'u1': 5121}[a.dtype.str[1:]], 'count': len(a), 'type': kind, **({'normalized': True} if norm else {}), **({'min': np.atleast_1d(a.min(0)).tolist(), 'max': np.atleast_1d(a.max(0)).tolist()} if bounds else {})}); return len(s.g['accessors']) - 1

    def image(s, name, data):
        if name not in s.tex: s.g['images'].append({'name': name, 'mimeType': 'image/jpeg', 'bufferView': s.put(data)}); s.g['textures'].append({'sampler': 0, 'source': len(s.g['images']) - 1}); s.tex[name] = len(s.g['textures']) - 1
        return s.tex[name]

    def save(s, path):
        while len(s.buf) % 4: s.buf.append(0)
        g = {k: v for k, v in s.g.items() if v != []}; g['buffers'] = [{'byteLength': len(s.buf)}]; j = json.dumps(g, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); path.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(s.buf)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(s.buf), b'BIN\0') + bytes(s.buf))


def material(G, mat, w, name, skin):
    rough, nor, k, _, glow = MATS.get(mat, (.85, None, 0, 1, None)); p = {'metallicFactor': METAL.get(mat, 0), 'roughnessFactor': rough}; m = {'name': 'Zombie' if mat == 'One' else mat, 'pbrMetallicRoughness': p}
    if nor: m['normalTexture'] = {'index': G.image(nor + '_n', PICS[nor + '_n']), 'scale': k, 'texCoord': 1}
    if mat == 'Head': p['baseColorTexture'] = {'index': G.image(name + '_head', head_picture(w))}
    elif mat == 'One' or mat in BAKED: p.update(baseColorTexture={'index': G.image(name + '_body', skin['body'])}, metallicRoughnessTexture={'index': G.image(name + '_gloss', skin['gloss'])}, metallicFactor=1, roughnessFactor=1)
    if mat == 'One': m.update(normalTexture={'index': G.image(name + '_relief', skin['relief'])}, emissiveTexture={'index': G.image(name + '_glow', skin['glow'])}, emissiveFactor=[1, 1, 1])
    if glow: m['emissiveFactor'] = list(glow)
    return m


def write(path, name, w, models, motion):
    """models: [(部品の名前, mesh の戻り値), ...]。2つ目からは同じ骨につく別の姿"""
    G = Glb(); g = G.g; h = w['height']; at = mo.joints(w); tri = 0; names, more = bones(w), w.get('extra', ()); at.update({n: p for n, _, p in more}); up = {**mo.UPB, **{n: b for n, b, _ in more}}; at_ = {n: i for i, n in enumerate(names)}; C = lambda v: [float(v[0]), float(-v[2]), float(v[1])]  # 骨の向きは GRAVIS と同じ（骨の中では Z が上）
    for n in names: g['nodes'].append({'name': n, **({'translation': C((at[n] - at[up[n]]) * h)} if n in up else {'translation': (at[n] * h).tolist(), 'rotation': [-.5 ** .5, 0, 0, .5 ** .5]})})
    for n in names:
        c = [at_[k] for k in names if up.get(k) == n]
        if c: g['nodes'][at_[n]]['children'] = c
    r = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float); ib = []
    for n in names: M = np.eye(4); M[:3, :3] = r; M[:3, 3] = at[n] * h; ib.append(np.linalg.inv(M).T.ravel())
    g['skins'].append({'joints': list(range(len(names))), 'skeleton': 0, 'inverseBindMatrices': G.acc(f32(ib), 'MAT4')}); kids = []
    for label, (prims, skin) in models:
        ps = []
        for mat, (P, N, uv, tile, W, col, T) in prims.items():
            top = np.argsort(-W, 1)[:, :4]; q = np.take_along_axis(W, top, 1); b = np.round(q / q.sum(1, keepdims=True) * 255).astype(int); b[:, 0] += 255 - b.sum(1); top = np.where(b > 0, top, 0); V = 34962
            a = {'POSITION': G.acc(f32(P * h), 'VEC3', V, bounds=True), 'NORMAL': G.acc(f32(N), 'VEC3', V), 'COLOR_0': G.acc(np.round(np.c_[np.clip(col, 0, 1), np.ones(len(P))] * 65535).astype(np.uint16), 'VEC4', V, True), 'JOINTS_0': G.acc(top.astype(np.uint8), 'VEC4', V), 'WEIGHTS_0': G.acc(b.astype(np.uint8), 'VEC4', V, True)}
            if mat not in ('Hair', 'Eye', 'Bone'): a['TEXCOORD_0'] = G.acc(f32(uv), 'VEC2', V)
            if mat != 'One' and MATS[mat][1]: a.setdefault('TEXCOORD_0', G.acc(f32(tile), 'VEC2', V)); a['TEXCOORD_1'] = G.acc(f32(tile), 'VEC2', V)
            g['materials'].append(material(G, mat, w, label, skin)); ps.append({'attributes': a, 'indices': G.acc(T.ravel().astype(np.uint16 if len(P) < 65535 else np.uint32), 'SCALAR', 34963), 'material': len(g['materials']) - 1}); tri += len(T)
        g['meshes'].append({'name': label, 'primitives': ps}); g['nodes'].append({'name': label, 'mesh': len(g['meshes']) - 1, 'skin': 0}); kids.append(len(g['nodes']) - 1)
    g['nodes'].append({'name': 'Zombie', 'children': [0, *kids]}); g['scenes'] = [{'nodes': [len(g['nodes']) - 1]}]
    for clip, (q, hip) in motion.items():
        t = {}; an = {'name': clip, 'samplers': [], 'channels': []}; n = len(q); tk = G.acc(f32(np.arange(n) / mo.FPS), 'SCALAR', bounds=True); s5 = .5 ** .5
        for i, b in enumerate(JN):
            v = q[:, i]
            if i: v = np.c_[v[:, 0], -v[:, 2], v[:, 1], v[:, 3]]
            else: x, y, z, ww = v.T; v = np.c_[x * s5 - ww * s5, y * s5 - z * s5, z * s5 + y * s5, ww * s5 + x * s5]
            if np.ptp(v, 0).max() < 1e-5: k = G.acc(f32(v[[0]]), 'VEC4'); one = t.setdefault('one', G.acc(f32([0.]), 'SCALAR', bounds=True)) ; an['samplers'].append({'input': one, 'output': k, 'interpolation': 'STEP'})
            else: an['samplers'].append({'input': tk, 'output': G.acc(f32(v), 'VEC4'), 'interpolation': 'LINEAR'})
            an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': i, 'path': 'rotation'}})
        an['samplers'].append({'input': tk, 'output': G.acc(f32(hip * h), 'VEC3'), 'interpolation': 'LINEAR'}); an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': 0, 'path': 'translation'}}); g['animations'].append(an)
    G.save(path); print(f'{path.name:26} {tri:6} 面  描画 {sum(len(m['primitives']) for m in g['meshes'])} 回  {path.stat().st_size / 1e6:.2f} MB', flush=True)


if __name__ == '__main__':
    PICS = pictures()
    for name in ONLY:
        w = LOOKS[name]; near, far = [(name, mesh(w))], [(name + '_far', mesh(w, True))]; body = [q for k, q in near[0][1][0].items() if k != 'Steel']; P = np.concatenate([q[0] for q in body]); W = np.concatenate([q[4] for q in body])[:, :len(JN)]; pick = np.arange(0, len(P), 3); motion, rep = bake(w, P[pick], W[pick])
        if 'extra' in w: near.append(('oni', mesh({**w, 'rage': True}))); far.append(('oni_far', mesh({**w, 'rage': True}, True)))
        for k, (a, b, n) in rep.items(): print(f'   {k:11} {(n - 1) / mo.FPS:.2f}秒  一番低い所 {a * 100:+.1f}〜{b * 100:+.1f} cm')
        write(OUT / f'zombie_{name}.glb', name, w, near, motion); write(OUT / f'zombie_{name}_far.glb', name + '_far', w, far, motion)
