"""リアル系の車3台（セダン / SUV / 軽ハイトワゴン）を生成して .glb / .blend / 画像を書き出す。

使い方（Blender 5.x）:
  blender --background --python vehicles/blender/build_vehicles.py -- [--only sedan] [--preview DIR]

車体は数式（陰関数）で定義した1枚の滑らかな面を、窓・ドア・ライトなどの境界で正確に
切り分けて作る。法線は数式から直接求めるので、映り込みが乱れない。
作業座標: 前 = -x, 左右 = y, 上 = z。書き出し時に前を glTF の +Z にそろえる。
"""
import bpy, bmesh, sys, os, math, glob
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
ONLY, PREVIEW = arg("--only"), arg("--preview")
CELL = float(arg("--cell", "0.036"))

# ------------------------------------------------------------------ 数式の道具
def smax(*a, k=0.05):
    r = a[0]
    for b in a[1:]:
        h = np.clip(0.5 + 0.5 * (r - b) / k, 0, 1)
        r = b * (1 - h) + r * h + k * h * (1 - h)
    return r
def smin(a, b, k=0.05):
    return -smax(-a, -b, k=k)
def curve(pts, sigma=0.08):
    """折れ線をガウスでならした滑らかな曲線"""
    px, py = np.array(pts, float).T
    t = np.linspace(px[0] - 1, px[-1] + 1, 3000)
    d = t[1] - t[0]
    # 端は傾きを保って延長
    y = np.interp(t, px, py)
    s0 = (py[1] - py[0]) / (px[1] - px[0]); s1 = (py[-1] - py[-2]) / (px[-1] - px[-2])
    y = np.where(t < px[0], py[0] + s0 * (t - px[0]), y)
    y = np.where(t > px[-1], py[-1] + s1 * (t - px[-1]), y)
    n = int(4 * sigma / d) + 1
    k = np.exp(-0.5 * (np.arange(-n, n + 1) * d / sigma) ** 2); k /= k.sum()
    y = np.convolve(np.pad(y, n, mode="edge"), k, mode="valid")
    return lambda x: np.interp(x, t, y)
def grad(f, p, h=0.002):
    g = np.empty_like(p)
    for i in range(3):
        e = np.zeros(3); e[i] = h
        g[:, i] = (f(p + e) - f(p - e)) / (2 * h)
    return g
def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
def project(f, p, it=6):
    for _ in range(it):
        g = grad(f, p)
        step = (f(p) / np.maximum((g * g).sum(1), 0.05))[:, None] * g
        p = p - np.clip(step, -0.03, 0.03)
    return p
def surface_net(f, lo, hi, cell):
    """陰関数 f<0 の表面を三角形にする（surface nets + 厳密な投影）"""
    lo, hi = np.array(lo, float), np.array(hi, float)
    n = np.ceil((hi - lo) / cell).astype(int) + 1
    ax = [lo[i] + cell * np.arange(n[i]) for i in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing="ij"), -1)
    F = f(G.reshape(-1, 3)).reshape(n)
    S = F < 0
    c = n - 1
    cnt = np.zeros(c); pos = np.zeros((*c, 3))
    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    sl = lambda o: tuple(slice(o[i], o[i] + c[i]) for i in range(3))
    for a in corners:
        for d in range(3):
            if a[d]: continue
            b = list(a); b[d] = 1
            Fa, Fb = F[sl(a)], F[sl(b)]
            m = (Fa < 0) != (Fb < 0)
            t = np.where(m, Fa / np.where(m, Fa - Fb, 1), 0)
            q = np.stack([np.full(c, float(v)) for v in a], -1); q[..., d] += t
            pos += q * m[..., None]; cnt += m
    act = cnt > 0
    idx = -np.ones(c, int); idx[act] = np.arange(act.sum())
    V = lo + cell * (np.argwhere(act) + pos[act] / cnt[act][:, None])
    quads = []
    for d in range(3):
        u, v = (d + 1) % 3, (d + 2) % 3
        s0 = [slice(None)] * 3; s1 = [slice(None)] * 3
        s0[d] = slice(0, -1); s1[d] = slice(1, None)
        for flip in (False, True):
            m = (S[tuple(s0)] & ~S[tuple(s1)]) if not flip else (~S[tuple(s0)] & S[tuple(s1)])
            e = np.argwhere(m)
            e = e[(e[:, u] > 0) & (e[:, v] > 0) & (e[:, u] < c[u]) & (e[:, v] < c[v])]
            q = []
            for du, dv in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                w = e.copy(); w[:, u] += du; w[:, v] += dv
                q.append(idx[w[:, 0], w[:, 1], w[:, 2]])
            q = np.stack(q, 1)
            quads.append(q[:, ::-1] if flip else q)
    Q = np.concatenate(quads)
    V = project(f, V)
    d1 = np.linalg.norm(V[Q[:, 0]] - V[Q[:, 2]], axis=1); d2 = np.linalg.norm(V[Q[:, 1]] - V[Q[:, 3]], axis=1)
    A = np.where((d1 <= d2)[:, None], Q[:, [0, 1, 2]], Q[:, [0, 1, 3]])
    B = np.where((d1 <= d2)[:, None], Q[:, [0, 2, 3]], Q[:, [1, 2, 3]])
    return V, np.concatenate([A, B])

class Skin:
    """境界線で切り分けられる三角形メッシュ。label ごとに奥行きと材質を変えられる"""
    def __init__(s, f, lo, hi, cell):
        s.f = f
        s.V, s.T = surface_net(f, lo, hi, cell)
        s.L = np.full(len(s.T), "paint", dtype=object)
    def _sd(s, g):
        def q(p):
            v = g(p); n = unit(grad(s.f, p)); G = grad(g, p)
            G = G - (G * n).sum(1, keepdims=True) * n
            return v / np.clip(np.linalg.norm(G, axis=1), 0.15, 10)
        return q
    def split(s, g, on=None, where=None, fine=0):
        """g=0 の線で三角形を切る。on / where に当たる所だけ切り、隣は隙間ができないように割る"""
        # 線のすぐ近くの頂点は線の上へ寄せる（細かすぎる三角形を防ぐ）
        d = g(s.V); i = np.flatnonzero(np.abs(d) < 0.03)
        if where is not None and len(i): i = i[where(s.V[i])]
        if len(i):
            n = unit(grad(s.f, s.V[i])); G = grad(g, s.V[i]); G -= (G * n).sum(1, keepdims=True) * n; l = np.linalg.norm(G, axis=1)
            c = np.abs(d[i]) < 0.0015 * l; i, G, l = i[c], G[c], l[c]
            s.V[i] = project(s.f, s.V[i] - G * (d[i] / l ** 2)[:, None], 2); d[i] = 0
        nv = len(s.V)
        def mask():
            q = d[s.T]; m = (q > 0).any(1) & (q < 0).any(1)
            if on is not None: m &= np.isin(s.L, on)
            if where is not None and m.any():
                i = np.flatnonzero(m); q = s.T[i]; m[i] = where(s.V[q].mean(1)) | where(s.V[q[:, 0]]) | where(s.V[q[:, 1]]) | where(s.V[q[:, 2]])
            return m
        m = mask()
        if not m.any(): return
        if fine:  # 角の丸い所だけ細かくする
            w = np.flatnonzero(m); q = s.T[w]; G = [unit(grad(g, s.V[q[:, i]])) for i in range(3)]
            w = w[np.min([(G[a] * G[b]).sum(1) for a, b in ((0, 1), (1, 2), (2, 0))], 0) < 0.985]
            if len(w):
                s.refine(w); return s.split(g, on, where, fine - 1)
        ek = lambda a, b: np.minimum(a, b).astype(np.int64) * nv + np.maximum(a, b)
        T = s.T; al = np.stack([ek(T[:, 0], T[:, 1]), ek(T[:, 1], T[:, 2]), ek(T[:, 2], T[:, 0])], 1)
        e = np.unique(al[m]); a, b = e // nv, e % nv; x = d[a] * d[b] < 0; e, a, b = e[x], a[x], b[x]
        p0, p1, d0, d1 = s.V[a], s.V[b], d[a], d[b]
        lo, hi = np.zeros(len(e)), np.ones(len(e))
        for i in range(12):
            u = (lo + hi) / 2 if i else d0 / (d0 - d1)
            v = g(p0 + (p1 - p0) * u[:, None]); same = (v > 0) == (d0 > 0)
            lo = np.where(same, u, lo); hi = np.where(same, hi, u)
        s.V = np.concatenate([s.V, project(s.f, p0 + (p1 - p0) * ((lo + hi) / 2)[:, None], 2)])
        pos = np.minimum(np.searchsorted(e, al), len(e) - 1); s._cut(e[pos] == al, nv + pos)
    def _cut(s, has, new):
        T = s.T; c = has.sum(1)
        oT, oL = [T[c == 0]], [s.L[c == 0]]
        for n in (1, 2):
            w = np.flatnonzero(c == n)
            if not len(w): continue
            # n=1: 切れた辺が先頭 / n=2: 切れていない辺が 1-2 になるよう回す
            sh = has[w].argmax(1) if n == 1 else ((~has[w]).argmax(1) + 2) % 3
            ix = (sh[:, None] + np.arange(3)) % 3; t_ = np.take_along_axis(T[w], ix, 1); q = np.take_along_axis(new[w], ix, 1); A, B_, C_ = t_.T
            if n == 1: oT += [np.stack([A, q[:, 0], C_], 1), np.stack([q[:, 0], B_, C_], 1)]; oL += [s.L[w]] * 2
            else: oT += [np.stack([A, q[:, 0], q[:, 2]], 1), np.stack([q[:, 0], B_, C_], 1), np.stack([q[:, 0], C_, q[:, 2]], 1)]; oL += [s.L[w]] * 3
        w = np.flatnonzero(c == 3)
        if len(w):
            (A, B_, C_), q = T[w].T, new[w]
            oT += [np.stack([A, q[:, 0], q[:, 2]], 1), np.stack([q[:, 0], B_, q[:, 1]], 1), np.stack([q[:, 2], q[:, 1], C_], 1), q]; oL += [s.L[w]] * 4
        s.T, s.L = np.concatenate(oT), np.concatenate(oL)
    def refine(s, w):
        T, nv = s.T, len(s.V); ek = lambda a, b: np.minimum(a, b).astype(np.int64) * nv + np.maximum(a, b)
        al = np.stack([ek(T[:, 0], T[:, 1]), ek(T[:, 1], T[:, 2]), ek(T[:, 2], T[:, 0])], 1); e = np.unique(al[w])
        e = e[np.linalg.norm(s.V[e // nv] - s.V[e % nv], axis=1) > 0.009]
        if not len(e): return
        s.V = np.concatenate([s.V, project(s.f, (s.V[e // nv] + s.V[e % nv]) / 2, 2)])
        pos = np.minimum(np.searchsorted(e, al), len(e) - 1); has = e[pos] == al; s._cut(has, nv + pos)
    def cen(s): return s.V[s.T].mean(1)
    def region(s, g, label, on=("paint",), where=None):
        s.split(g, on, where, 2); c = s.cen()
        m = (g(c) < 0) & np.isin(s.L, on)
        if where is not None: m &= where(c)
        s.L[m] = label
    def band(s, axis, c0, w, label, on=("paint",), g=None, where=None):
        """axis(q) が c0±w の細い帯。格子より細くても正確に切れる"""
        near = lambda q: (np.abs(axis(q) - c0) < w + 0.08) & (where(q) if where is not None else True)
        s.split(lambda p: axis(p) - c0 - w, on, near); s.split(lambda p: axis(p) - c0 + w, on, near)
        if g is not None: s.split(g, on, near)
        c = s.cen(); m = (np.abs(axis(c) - c0) < w) & np.isin(s.L, on)
        if g is not None: m &= g(c) < 0
        if where is not None: m &= where(c)
        s.L[m] = label
    def seam(s, g, w=0.0022, on=("paint",), label="gap", where=None):
        q = s._sd(g)
        s.split(lambda p: q(p) - w, on, where); s.split(lambda p: q(p) + w, on, where)
        c = s.cen(); m = (np.abs(q(c)) < w) & np.isin(s.L, on)
        if where is not None: m &= where(c)
        s.L[m] = label
    def drop(s, label):
        k = s.L != label; s.T, s.L = s.T[k], s.L[k]
    def build(s, depth, mats, wallmat, labels=None):
        """label→奥行き で押し込み、段差に壁を張る。戻り値 (V, faces, 材質名, 法線 per corner)"""
        n = unit(grad(s.f, s.V))
        T, L = s.T, s.L
        if labels is not None:
            k = np.isin(L, labels); T, L = T[k], L[k]
        D = np.array([depth.get(x, 0.0) for x in L])
        ud, di = np.unique(D, return_inverse=True)
        key = T + di[:, None] * len(s.V)
        uq, inv = np.unique(key, return_inverse=True); inv = inv.reshape(key.shape)
        vi, dd = uq % len(s.V), ud[uq // len(s.V)]
        V = s.V[vi] - n[vi] * dd[:, None]
        F = [inv]; M = [np.array([mats.get(x, x) for x in L], object)]; N = [n[T]]
        E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); own = np.tile(np.arange(len(T)), 3)
        key = {}
        for (a, b), o in zip(E.tolist(), own.tolist()): key[(a, b)] = o
        look = {k: i for i, k in enumerate(uq.tolist())}
        w, wm = [], []
        for (a, b), o in key.items():
            o2 = key.get((b, a))
            if o2 is None or D[o] >= D[o2]: continue
            i, j = di[o] * len(s.V), di[o2] * len(s.V)
            A, B, C, G = look[a + i], look[b + i], look[b + j], look[a + j]
            w += [(B, A, G), (B, G, C)]
            wm += [wallmat.get(L[o2], "black")] * 2
        if w:
            w = np.array(w); fn = unit(np.cross(V[w[:, 1]] - V[w[:, 0]], V[w[:, 2]] - V[w[:, 0]]))
            F.append(w); M.append(np.array(wm, object)); N.append(np.repeat(fn[:, None], 3, 1))
        return V, np.concatenate(F), np.concatenate(M), np.concatenate(N)

# ------------------------------------------------------------------ 材質
def make_mats(spec):
    M = {}
    def m(name, col, rough=0.5, metal=0.0, coat=0.0, alpha=1.0, emis=None, es=0.0, ior=0.5):
        a = bpy.data.materials.new(f"{spec['id']}_{name}"); a.use_nodes = True
        b = next(n for n in a.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); I = b.inputs
        I["Base Color"].default_value = (*col, 1); I["Roughness"].default_value = rough; I["Metallic"].default_value = metal
        I["Coat Weight"].default_value = coat; I["Coat Roughness"].default_value = 0.03; I["Alpha"].default_value = alpha
        I["Specular IOR Level"].default_value = ior
        if emis: I["Emission Color"].default_value = (*emis, 1); I["Emission Strength"].default_value = es
        if alpha < 1:
            try: a.surface_render_method = "BLENDED"
            except Exception: pass
        a.diffuse_color = (*col, alpha); M[name] = a
    m("paint", spec["color"], spec.get("rough", 0.32), spec.get("metal", 0.6), 1.0)
    m("glass", (0.012, 0.018, 0.018), 0.02, alpha=0.62, ior=0.9)
    m("privacy", (0.006, 0.007, 0.008), 0.02, alpha=0.88, ior=0.9)
    m("lens", (0.05, 0.055, 0.06), 0.02, alpha=0.14, ior=0.9)
    m("redlens", (0.42, 0.006, 0.008), 0.06, coat=1.0, emis=(1, 0.02, 0.01), es=0.12)
    m("redglow", (0.8, 0.02, 0.02), 0.2, emis=(1, 0.03, 0.02), es=1.6)
    m("amber", (0.8, 0.25, 0.02), 0.15, coat=1.0)
    m("black", (0.008, 0.008, 0.009), 0.55)
    m("gloss", (0.006, 0.006, 0.007), 0.08, coat=1.0)
    m("plastic", (0.022, 0.022, 0.024), 0.62)
    m("chrome", (0.82, 0.83, 0.85), 0.09, 1.0)
    m("lampbase", (0.018, 0.019, 0.022), 0.16, 0.5)
    m("proj", (0.35, 0.40, 0.48), 0.04, 0.2, 1.0, emis=(0.8, 0.9, 1.0), es=0.35)
    m("led", (1, 1, 1), 0.2, emis=(0.92, 0.96, 1.0), es=3.0)
    m("alloy", spec.get("alloy", (0.55, 0.56, 0.58)), 0.26, 0.95, 0.4)
    m("steel", (0.35, 0.35, 0.36), 0.32, 1.0)
    m("rubber", (0.016, 0.016, 0.017), 0.82)
    m("mirror", (0.9, 0.92, 0.94), 0.02, 1.0)
    m("cabin", spec.get("cabin", (0.03, 0.03, 0.033)), 0.85)
    m("seat", spec.get("seat", (0.05, 0.048, 0.046)), 0.8)
    m("plate", spec["plate"], 0.4)
    m("platetext", spec["platetext"], 0.5)
    return M

# ------------------------------------------------------------------ 部品
class Car:
    def __init__(s, spec):
        s.p = spec; s.col = bpy.data.collections.new(spec["id"]); bpy.context.scene.collection.children.link(s.col)
        s.root = bpy.data.objects.new(spec["id"], None); s.col.objects.link(s.root); s.M = make_mats(spec); s.parts = {}
    def add(s, name, V, F, mats, N=None, sharp=None, parent=None, loc=None):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in f) for f in F])
        if isinstance(mats, str): mats = [mats] * len(F)
        names = list(dict.fromkeys(mats))
        for x in names: me.materials.append(s.M[x])
        me.polygons.foreach_set("material_index", [names.index(x) for x in mats])
        me.polygons.foreach_set("use_smooth", [True] * len(F))
        if N is not None: me.normals_split_custom_set(np.asarray(N).reshape(-1, 3).tolist())
        elif sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
        me.update(); return s.obj(name, me, loc)
    def obj(s, name, me, loc=None):
        o = bpy.data.objects.new(name, me); s.col.objects.link(o); o.parent = s.root
        if loc is not None: o.location = loc
        return o
    def bm(s, name, bm, mat, sharp=35, loc=None):
        bm.normal_update(); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(s.M[mat])
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(sharp))
        return s.obj(name, me, loc)
    def box(s, name, size, loc, mat, bevel=0.01, rot=(0, 0, 0), seg=3, taper=None):
        b = bmesh.new(); bmesh.ops.create_cube(b, size=1)
        for v in b.verts:
            if taper and v.co.z > 0: v.co.x *= taper; v.co.y *= taper
            v.co = Vector(v.co[i] * size[i] for i in range(3))
        bmesh.ops.bevel(b, geom=b.edges[:], offset=min(bevel, min(size) * 0.48), segments=seg, affect="EDGES", profile=0.5)
        R = Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")
        bmesh.ops.transform(b, matrix=R, verts=b.verts); return s.bm(name, b, mat, 50)
    def tube(s, name, pts, r, mat, n=8, flat=1.0):
        pts = np.asarray(pts, float); t = np.gradient(pts, axis=0); t = unit(t); V, F = [], []
        for p, d in zip(pts, t):
            up = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
            a = np.cross(d, up); a /= np.linalg.norm(a); b = np.cross(a, d)
            V += [p + r * (math.cos(q) * a + flat * math.sin(q) * b) for q in np.linspace(0, 2 * math.pi, n, endpoint=False)]
        for i in range(len(pts) - 1):
            for j in range(n):
                k = (j + 1) % n; F.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j))
        F += [tuple(range(n))[::-1], tuple(range((len(pts) - 1) * n, len(pts) * n))]
        return s.add(name, V, F, mat, sharp=60)
    def lathe(s, prof, n, mats, arc=(0, 2 * math.pi)):
        """(半径, y) の断面をy軸まわりに回した V,F,材質"""
        prof = np.array(prof, float); full = arc[1] - arc[0] > 6.28; m = n if full else n + 1
        an = np.linspace(*arc, n + 1)[:m]
        V = [(r * math.cos(a), y, r * math.sin(a)) for a in an for r, y in prof]; k = len(prof); F, M = [], []
        for i in range(n):
            j = (i + 1) % m
            for q in range(k - 1):
                F.append((i * k + q, i * k + q + 1, j * k + q + 1, j * k + q)); M.append(mats if isinstance(mats, str) else mats[q])
        return V, F, M

# ------------------------------------------------------------------ 車体の数式
def body_field(p):
    Zt = curve(p["top"], p.get("top_s", 0.09)); Pl = curve(p["plan"], 0.16); Se = curve(p["section"], 0.022)
    Fz = curve(p["front"], 0.045); Rz = curve(p["rear"], 0.04); Zr = curve(p["roof"], 0.2); Zb = curve(p["under"], 0.08)
    Wg = curve(p["cabin_w"], 0.05); Wx = curve(p["cabin_plan"], 0.15)
    L2 = p["L"] / 2; Ra = p["arch"]; za = p["R"]
    B = {}
    B["W"] = lambda x, z: Pl(x) + Se(z)
    def side(q):
        x, y, z = q.T; w = Pl(x) + Se(z)
        for xa in p["axles"]:
            r = np.hypot(x - xa, z - za)
            w = w + p["flare"] * np.exp(-((r - Ra) / 0.075) ** 2) * np.clip((z - 0.2) / 0.2, 0, 1)
        return np.abs(y) - w
    pc = p["plan_curve"]
    B["front"] = lambda q: (-L2 + Fz(q[:, 2]) + pc[0] * np.abs(q[:, 1] / 0.9) ** pc[1]) - q[:, 0]
    B["rear"] = lambda q: q[:, 0] - (L2 - Rz(q[:, 2]) - pc[2] * np.abs(q[:, 1] / 0.9) ** pc[3])
    B["top"] = lambda q: q[:, 2] - (Zt(q[:, 0]) - p["crown"] * q[:, 1] ** 2)
    def lower(q):
        a = smax(side(q), B["front"](q), k=p["kc"]); a = smax(a, B["rear"](q), k=p["kc"])
        a = smax(a, B["top"](q), k=p["kt"]); return smax(a, Zb(q[:, 0]) - q[:, 2], k=0.05)
    (wx, wz, wa), (rx, rz, ra) = p["ws"], p["rs"]; wa, ra = math.radians(wa), math.radians(ra)
    B["ws"] = lambda q: -(q[:, 0] - wx - p["wsc"] * q[:, 1] ** 2) * math.sin(wa) + (q[:, 2] - wz) * math.cos(wa)
    B["rs"] = lambda q: (q[:, 0] - rx + p["rsc"] * q[:, 1] ** 2) * math.sin(ra) + (q[:, 2] - rz) * math.cos(ra)
    B["roof"] = lambda q: q[:, 2] - (Zr(q[:, 0]) - 0.10 * q[:, 1] ** 2)
    B["cw"] = lambda q: np.abs(q[:, 1]) - (Wg(q[:, 2]) + Wx(q[:, 0]))
    def green(q):
        a = smax(B["roof"](q), B["ws"](q), k=0.09); a = smax(a, B["rs"](q), k=p.get("krs", 0.08))
        a = smax(a, B["cw"](q), k=p.get("kcw", 0.075)); a = smax(a, B["rear"](q) + 0.035, k=0.05); return smax(a, 0.6 - q[:, 2], k=0.02)
    B["f"] = lambda q: smin(lower(q), green(q), k=p["kb"])
    B["belt"] = curve(p["belt"], 0.12); B["side"] = side; B["Zt"] = Zt; B["L2"] = L2
    return B

def hit(f, o, d, tmax=3.0):
    """外側の点 o から d 方向へ進み、車体表面に当たる点"""
    o, d = np.array(o, float), np.array(d, float); t = np.linspace(0, tmax, 3000); q = o + t[:, None] * d
    i = int((f(q) < 0).argmax()); a, b = t[max(i - 1, 0)], t[i]
    for _ in range(25):
        c = (a + b) / 2
        if f((o + c * d)[None])[0] < 0: b = c
        else: a = c
    return o + b * d

# ------------------------------------------------------------------ 車1台
def build(p):
    C = Car(p); B = body_field(p); f = B["f"]; L2, W2, H = p["L"] / 2, p["W"] / 2, p["H"]; Ra, R = p["arch"], p["R"]
    S = Skin(f, (-L2 - 0.08, -W2 - 0.08, 0.08), (L2 + 0.08, W2 + 0.08, H + 0.08), CELL)
    X = lambda q: q[:, 0]; Y = lambda q: np.abs(q[:, 1]); Z = lambda q: q[:, 2]
    nrm = lambda q: unit(grad(f, q))
    outer = lambda q: nrm(q)[:, 1] * np.sign(q[:, 1]) > 0.35
    # タイヤハウス
    for xa in p["axles"]:
        S.region(lambda q: np.hypot(X(q) - xa, Z(q) - R) - Ra, "hole", on=("paint",), where=lambda q: Y(q) > W2 - 0.42)
    S.drop("hole")
    c = S.cen(); S.L[(nrm(c)[:, 2] < -0.93) & (np.abs(c[:, 1]) < W2 - 0.12)] = "floor"; S.drop("floor")
    zb_ = float(np.min([z for _, z in p["under"]])) + 0.012
    C.box("Underbody", (p["L"] * 0.80, p["W"] - 0.56, 0.03), (0.0, 0, zb_ + 0.06), "black", 0.01)
    # 窓
    sidewin = lambda q: smax(B["belt"](X(q)) + 0.012 - Z(q), B["ws"](q) + p["pillar"][0], B["roof"](q) + 0.055, B["rs"](q) + p["pillar"][1], k=0.035)
    cab = lambda q: outer(q) & (Z(q) > B["belt"](X(q)) - 0.05)
    S.region(lambda q: sidewin(q) - 0.010, "trim", where=cab)
    S.region(sidewin, "win", on=("trim",), where=cab)
    for i, (a, b) in enumerate(p["posts"]):
        S.band(X, a, b, "post", on=("win",), where=cab)
    S.L[(S.L == "win") & (S.cen()[:, 0] > p["posts"][0][0])] = "winr"
    edge = p["a_pillar"]
    ws = lambda q: smax(B["cw"](q) + edge, p["ws_z"][0] + p.get("ws_crv", 0.0) * Y(q) ** 2 - Z(q), Z(q) + 0.05 * Y(q) ** 2 - p["ws_z"][1], k=0.05)
    fw = lambda q: (X(q) < p["ws_x"]) & (nrm(q)[:, 0] < -0.12) & (Z(q) > p["ws_z"][0] - 0.05)
    S.region(ws, "frit", where=fw); S.region(lambda q: ws(q) + 0.022, "wind", on=("frit",))
    rs = lambda q: smax(B["cw"](q) + p["c_pillar"], p["rs_z"][0] - Z(q), Z(q) + 0.05 * Y(q) ** 2 - p["rs_z"][1], k=0.06)
    rw = lambda q: (X(q) > p["rs_x"]) & (nrm(q)[:, 0] > 0.1)
    S.region(rs, "frit", where=rw); S.region(lambda q: rs(q) + 0.022, "winb", on=("frit",))
    # 前まわり
    fr = lambda q: nrm(q)[:, 0] < -0.25
    h = p["head"]
    head = lambda q: smax(h["yi"] - Y(q), Z(q) - (h["zt"] + h["st"] * (Y(q) - h["yi"])), (h["zb"] + h["sb"] * (Y(q) - h["yi"])) - Z(q), X(q) + L2 - h["wrap"], k=h.get("k", 0.03))
    S.region(head, "lamp", where=lambda q: X(q) < 0)
    for g in p["grilles"]:
        G = lambda q: smax(Y(q) - (g["w"] + g.get("s", 0) * (Z(q) - g["z"][0])), g["z"][0] - Z(q), Z(q) - g["z"][1], k=g.get("k", 0.03))
        if g.get("rim"): S.region(lambda q: G(q) - g["rim"], g.get("rimmat", "chrome"), where=fr)
        S.region(G, "grille", on=("paint", "chrome", "gloss", "plastic"), where=fr)
        n = g["bars"]; z0, z1 = g["z"]; pitch = (z1 - z0) / n
        for i in range(1, n):
            S.band(Z, z0 + i * pitch, pitch * g.get("bw", 0.2), "gbar", on=("grille",))
    if p.get("fog"):
        fo = p["fog"]
        S.region(lambda q: smax(fo["y"][0] - Y(q), Y(q) - fo["y"][1], fo["z"][0] - Z(q), Z(q) - fo["z"][1] + fo.get("s", 0) * (fo["y"][1] - Y(q)), k=0.03), "duct", where=fr)
    # 後ろまわり
    t = p["tail"]
    tail = lambda q: smax(t["yi"] - Y(q), Z(q) - t["zt"], t["zb"] + t.get("s", 0) * (Y(q) - t["yi"]) - Z(q), (L2 - t["wrap"]) - X(q), k=t.get("k", 0.03))
    S.region(tail, "tail", where=lambda q: X(q) > 0)
    bar = t["bar"]
    S.band(Z, bar[0], bar[1], "tailbar", on=("tail",), g=lambda q: t["yi"] + 0.025 - Y(q))
    if len(t.get("rev", ())):
        S.band(Z, t["rev"][0], t["rev"][1], "chrome", on=("tail",), g=lambda q: np.maximum(t["yi"] + 0.03 - Y(q), Y(q) - t["rev"][2]))
    if t.get("link"): S.band(Z, t["link"][0], t["link"][1], t["link"][2], g=lambda q: Y(q) - t["yi"] - 0.02, where=lambda q: nrm(q)[:, 0] > 0.4)
    ry, rz = p["reflector"][:2]
    S.band(Z, rz, 0.011, "refl", g=lambda q: np.abs(Y(q) - ry) - 0.065, where=lambda q: nrm(q)[:, 0] > 0.3)
    # 下まわり・樹脂部
    lo = p["cladding"]
    if lo["arch"]:
        for xa in p["axles"]:
            S.region(lambda q: np.hypot(X(q) - xa, Z(q) - R) - Ra - lo["arch"], "plastic", where=lambda q: Y(q) > W2 - 0.42)
    low = curve(lo["z"], 0.05)
    S.region(lambda q: Z(q) - low(X(q)), "plastic")
    # 合わせ目
    za, zb, zc = p["door"]
    top = lambda q: smax(B["ws"](q) + p["pillar"][0] - 0.04, B["roof"](q) + 0.022, B["rs"](q) + p["pillar"][1] - 0.045, k=0.04)
    side = lambda q: outer(q)
    sill = p["sill"]
    d1 = lambda q: smax(za + 0.10 * (0.7 - Z(q)) * (Z(q) < 0.7) - X(q), X(q) - zb, sill - Z(q), top(q), k=0.05)
    xr = p["axles"][1]
    d2 = lambda q: smax(zb - X(q), X(q) - zc, sill - Z(q), top(q), Ra + p.get("dgap", 0.05) - np.hypot(X(q) - xr, Z(q) - R), k=0.05)
    on = ("paint", "plastic", "post")
    S.seam(d1, where=side, on=on); S.seam(d2, where=lambda q: outer(q) & (X(q) > zb + 0.014), on=on)
    hx = p["hood"]
    hood = lambda q: smax(X(q) - hx[1] - p["wsc"] * Y(q) ** 2, -B["front"](q) * -1 + hx[0], Y(q) - (B["W"](X(q), 0.8) - hx[2]), k=0.05)
    S.seam(hood, where=lambda q: (nrm(q)[:, 2] > 0.35) & (X(q) < hx[1] + 0.3))
    tg = p["gate"]
    gate = lambda q: smax(Y(q) - tg["w"] - tg.get("wz", 0) * (1.0 - Z(q)), tg["z"] - Z(q), tg["x"] - X(q), (B["roof"](q) + 0.02) if tg.get("roof") else tg["x"] - X(q), k=0.05)
    S.seam(gate, where=lambda q: X(q) > tg["x"] - 0.05, on=("paint", "plastic", "tail"))
    # バンパーとフェンダーの境
    for sgn, xx, zz in p["bumper"]:
        S.seam(lambda q: sgn * (X(q) - xx) + 0.25 * (Z(q) - zz), where=lambda q: outer(q) & (Z(q) < zz) & (Y(q) > 0.5) & (np.hypot(X(q) - p["axles"][0 if sgn > 0 else 1], Z(q) - R) > Ra))
    if p.get("fuel"):
        fx, fz = p["fuel"]
        S.seam(lambda q: smax(np.abs(X(q) - fx) - 0.075, np.abs(Z(q) - fz) - 0.075, k=0.05), w=0.0016, where=lambda q: side(q) & (q[:, 1] > 0))
    # 立体化
    depth = {"gap": 0.007, "win": 0.005, "winr": 0.005, "post": 0.003, "trim": -0.002, "wind": 0.0025, "winb": 0.0025, "frit": 0.0025,
             "lamp": 0.055, "grille": 0.045, "gbar": 0.010, "duct": 0.05, "tail": -0.002, "refl": -0.002, "tailbar": -0.002, "plastic": -0.0015, "chrome": -0.003}
    mats = {"gap": "black", "win": "glass", "wind": "glass", "winr": "privacy", "winb": "privacy", "post": "gloss", "trim": p.get("trim", "gloss"), "frit": "gloss",
            "lamp": "lampbase", "grille": "black", "gbar": p.get("gbar", "gloss"), "duct": "black", "tail": "redlens", "refl": "redlens", "tailbar": "redglow"}
    V, F, M, N = S.build(depth, mats, {"lamp": "gloss", "grille": "gloss", "duct": "plastic", "tail": "black", "paint": "paint", "plastic": "plastic"})
    C.add("Body", V, F, M, N)
    lens = S.build({"lamp": 0.0}, {"lamp": "lens"}, {}, labels=["lamp"]); C.add("HeadlampLens", *lens)
    # 内張り（窓越しに見える面）
    keep = np.isin(S.L, ["paint", "gap", "trim", "post", "frit"]); c = S.cen(); Tl = S.T[keep & (c[:, 2] > 0.62) & (c[:, 0] > p["ws"][0] + 0.02) & (c[:, 0] < p["liner"])]
    n = unit(grad(f, S.V)); u, inv = np.unique(Tl, return_inverse=True); inv = inv.reshape(Tl.shape)
    C.add("Liner", S.V[u] - n[u] * 0.03, inv[:, ::-1], "cabin", -n[Tl[:, ::-1]])
    # タイヤハウスの縁と内側
    for xa in p["axles"]:
        for sg in (-1, 1):
            an = np.linspace(-0.35, math.pi + 0.35, 49); pts = []
            for a in an:
                x, z = xa + Ra * math.cos(a), R + Ra * math.sin(a); z = max(z, 0.13)
                yy = np.linspace(0.3, W2 + 0.06, 400); q = np.stack([np.full(400, x), sg * yy, np.full(400, z)], 1); ins = f(q) < 0
                pts.append((x, yy[ins].max() if ins.any() else W2 - 0.08, z))
            pts = np.array(pts); y = pts[:, 1]
            rows = [np.stack([pts[:, 0], sg * (y - d), pts[:, 2]], 1) for d in (0.0, 0.03)]
            rows.append(np.stack([xa + (pts[:, 0] - xa) * 1.03, sg * (y - 0.031), R + (pts[:, 2] - R) * 1.03], 1))
            rows.append(np.stack([xa + (pts[:, 0] - xa) * 1.03, np.full(len(y), sg * (W2 - 0.40)), R + (pts[:, 2] - R) * 1.03], 1))
            V = np.concatenate(rows + [np.array([[xa, sg * (W2 - 0.40), R]])]); k = len(an); F, M = [], []
            for r in range(3):
                for i in range(k - 1):
                    F.append((r * k + i, r * k + i + 1, (r + 1) * k + i + 1, (r + 1) * k + i)); M.append((("plastic" if lo["arch"] else "paint"), "black", "black")[r])
            for i in range(k - 1): F.append((3 * k + i, 3 * k + i + 1, 4 * k)); M.append("black")
            C.add("WheelWell", V, F, M, sharp=40)
    details(C, B, S, head)
    wheels(C)
    # 向きをそろえて結合
    finish(C)
    return C

def details(C, B, S, head):
    p = C.p; f = B["f"]; L2, W2 = p["L"] / 2, p["W"] / 2
    sy = lambda x, z: hit(f, (x, W2 + 0.3, z), (0, -1, 0))[1]
    front = lambda y, z: hit(f, (-L2 - 0.3, y, z), (1, 0, 0)); rear = lambda y, z: hit(f, (L2 + 0.3, y, z), (-1, 0, 0))
    h = p["head"]
    for sg in (-1, 1):
        # ヘッドライト内部
        for yy, rr in h["proj"]:
            zc = (h["zt"] + h["zb"] + (h["st"] + h["sb"]) * (yy - h["yi"])) / 2 + h.get("pz", 0)
            q = front(sg * yy, zc)
            V, F, M = C.lathe([(0, -0.006), (rr * 0.5, -0.003), (rr * 0.8, 0.004), (rr, 0.014), (rr * 1.12, 0.004), (rr * 1.2, 0.012), (rr * 1.2, 0.05)], 28, ["lens", "lens", "lens", "chrome", "chrome", "gloss"])
            V = np.array(V)[:, [1, 0, 2]] + q + [0.022, 0, 0]; C.add("Projector", V, F, M, sharp=40)
            V, F, M = C.lathe([(0, 0.02), (rr * 0.98, 0.02)], 28, "proj"); C.add("ProjectorGlow", np.array(V)[:, [1, 0, 2]] + q + [0.022, 0, 0], F, M)
        ys = np.linspace(h["yi"] + 0.03, h["drl"], 26); pts = []
        for y in ys:
            z = (h["zb"] + h["sb"] * (y - h["yi"]) + 0.018) if h.get("drlpos", "b") == "b" else (h["zt"] + h["st"] * (y - h["yi"]) - 0.018)
            q = front(sg * y, z); g = unit(grad(f, q[None]))[0]; pts.append(q - g * 0.012)
        C.tube("DRL", pts, 0.0065, "led", 8)
        # ドアハンドル
        for x, z in p["handles"]:
            y = sy(x, z); y1, y2 = sy(x - 0.09, z), sy(x + 0.09, z); r = math.atan2(y2 - y1, 0.18)
            C.box("Handle", (0.19, 0.020, 0.026), (x, sg * (y + 0.016), z), p.get("handlemat", "paint"), 0.009, (0, 0, sg * r))
            C.box("HandleCup", (0.115, 0.012, 0.036), (x, sg * (y - 0.003), z), "black", 0.006, (0, 0, sg * r))
        # ドアミラー
        mx, mz = p["mirror"]; my = hit(f, (mx, 1.2, mz), (0, -1, 0))[1]; cx, cy, cz = mx - 0.0, my + 0.145, mz + 0.045
        a, b, c = p.get("mirror_size", (0.075, 0.115, 0.075))
        def mf(q):
            x, y, z = (q - [cx, cy, cz]).T
            return smax(np.sqrt((np.minimum(x, 0) / a) ** 2 + (y / b) ** 2 * 1.0 + (z / c) ** 2 + 0.0) * c - c, x - 0.035, np.abs(y) - b * 0.93, np.abs(z) - c * 0.88, k=0.022)
        ms = Skin(mf, (cx - a - .04, cy - b - .04, cz - c - .04), (cx + .08, cy + b + .04, cz + c + .04), 0.018)
        ms.region(lambda q: smax(np.abs(q[:, 1] - cy) - b * 0.80, np.abs(q[:, 2] - cz) - c * 0.73, k=0.03), "mirror", where=lambda q: q[:, 0] > cx + 0.02)
        ms.region(lambda q: q[:, 2] - cz + c * 0.45, "gloss", on=("paint",))
        ms.band(lambda q: q[:, 2], cz - c * 0.12, 0.005, "amber", on=("paint",), where=lambda q: (q[:, 0] < cx) & (q[:, 1] > cy - 0.02))
        V, F, M, N = ms.build({"mirror": 0.004}, {}, {})
        if sg < 0: V = V * [1, -1, 1]; N = N[:, ::-1] * [1, -1, 1]; F = F[:, ::-1]
        C.add("Mirror", V, F, M, N)
        C.box("MirrorStalk", (0.07, 0.10, 0.026), (cx + 0.0, sg * (my + 0.03), mz - 0.01), "gloss", 0.01, (sg * 0.35, 0, 0))
    for y in p.get("exhaust", []):
        q = rear(y, 0.30); V, F, M = C.lathe([(0.034, 0.2), (0.034, 0.0), (0.040, -0.004), (0.043, 0.0), (0.043, 0.2)], 28, ["black", "chrome", "chrome", "chrome"])
        C.add("Exhaust", np.array(V)[:, [1, 0, 2]] * [-1, 1.35, 1] + [q[0] - 0.045, y, p["exz"]], F, M, sharp=40)
    # ナンバープレート
    for name, (q, d) in {"Front": (front(0, p["plate_f"]), -1), "Rear": (rear(0, p["plate_r"]), 1)}.items():
        x = q[0] + d * 0.016; z = q[2]
        C.box(f"Plate{name}Frame", (0.012, 0.345, 0.180), (x - d * 0.006, 0, z), "gloss", 0.004)
        C.box(f"Plate{name}", (0.006, 0.330, 0.165), (x + d * 0.002, 0, z), "plate", 0.002)
        for s, size, yy, zz in (("見本 " + p["pclass"], 0.040, 0, 0.040), (p["pnum"], 0.086, 0.012, -0.036), ("さ", 0.036, -0.135, -0.030)):
            cu = bpy.data.curves.new("t", "FONT"); cu.body = s; cu.size = size; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.resolution_u = 2
            if FONT: cu.font = FONT
            o = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
            me.materials.clear(); me.materials.append(C.M["platetext"])
            # 文字の面を後方(+x)または前方(-x)へ向ける
            me.transform(Matrix.Translation((x + d * 0.0056, d * yy, z + zz)) @ Matrix.Rotation(d * math.pi / 2, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"))
            C.obj("PlateText", me)
    # ワイパー
    for y0, y1 in p["wipers"]:
        pts = []
        for t in np.linspace(0, 1, 14):
            y = y0 + (y1 - y0) * t; z = p["ws_z"][0] + 0.03 + p.get("ws_crv", 0) * y * y + 0.05 * t
            q = hit(f, (-L2 - 0.3, y, z), (1, 0, 0)); g = unit(grad(f, q[None]))[0]; pts.append(q + g * 0.012)
        C.tube("Wiper", pts, 0.0065, "black", 6, 1.5)
    if p.get("rails"):
        x0, x1, yy = p["rails"]
        for sg in (-1, 1):
            pts = []
            for t in np.linspace(0, 1, 24):
                x = x0 + (x1 - x0) * t; q = hit(f, (x, sg * yy, 2.3), (0, 0, -1)); pts.append(q + [0, 0, 0.034 * min(1, math.sin(math.pi * t) * 4) - 0.004])
            C.tube("RoofRail", pts, 0.015, p.get("railmat", "alloy"), 10)
    # アンテナ
    q0 = np.array([hit(f, (p["antenna"] + d, 0, 2.4), (0, 0, -1)) for d in np.linspace(0, .17, 9)]); V, F = [], []
    for i, (q, u) in enumerate(zip(q0, np.linspace(0, 1, 9))):
        hh = .058 * math.sin(math.pi / 2 * min(1, u * 1.15)) ** 1.6 * (1 if u < .95 else .82); ww = .030 * math.sin(math.pi * (0.12 + .80 * u))
        for a in np.linspace(-1, 1, 9): V.append(q + [0, ww * a * (1 - .15 * (1 - abs(a))), -.006 + (hh + .006) * (1 - abs(a) ** 1.7)])
    for i in range(8):
        for j in range(8): F.append((i * 9 + j, (i + 1) * 9 + j, (i + 1) * 9 + j + 1, i * 9 + j + 1))
    F.append(tuple(range(72, 81))); C.add("Antenna", V, F, "gloss", sharp=50)
    if p.get("rearwiper"):
        z = p["rs_z"][0] + 0.045; pts = [rear(y, z + 0.02 * (y + 0.05)) + [0.014, 0, 0] for y in np.linspace(-0.02, 0.33, 10)]; C.tube("RearWiper", pts, 0.008, "black", 6)
    # 室内
    I = p["interior"]; fz = I["floor"]
    C.box("Floor", (I["x1"] - I["x0"], W2 * 1.55, 0.03), ((I["x0"] + I["x1"]) / 2, 0, fz), "cabin", 0.005)
    C.box("Dash", (0.42, W2 * 1.52, 0.20), (I["dash"], 0, I["dashz"]), "cabin", 0.07, (0, -0.12, 0))
    C.box("Meter", (0.05, 0.62, 0.11), (I["dash"] + 0.19, 0.16, I["dashz"] + 0.115), "gloss", 0.012, (0, -0.25, 0))
    for y in (-I["sy"], I["sy"]):
        for x, w in ((I["s1"], min(.50, I["sy"] * 1.45)), (I["s2"], min(.60, I["sy"] * 1.8))):
            sh = I["seat"]; z = fz + sh
            C.box("SeatBase", (0.52, w, 0.17), (x, y, z), "seat", 0.06, (0, -0.10, 0))
            C.box("SeatBack", (0.15, w * 0.94, I["back"]), (x + 0.23 + I["back"] * .12, y, z + I["back"] / 2 + .02), "seat", 0.06, (0, 0.24, 0), taper=0.86)
            C.box("Headrest", (0.10, 0.25, 0.17), (x + 0.23 + I["back"] * .24, y, z + I["back"] + .09), "seat", 0.045, (0, 0.15, 0))
    # 右ハンドル（前を向いて右 = +y）
    V, F = [], []
    for i in range(36):
        a = 2 * math.pi * i / 36
        for j in range(8):
            b = 2 * math.pi * j / 8; r = 0.178 + 0.014 * math.cos(b); V.append((0.014 * math.sin(b), r * math.cos(a), r * math.sin(a)))
            F.append((i * 8 + j, i * 8 + (j + 1) % 8, ((i + 1) % 36) * 8 + (j + 1) % 8, ((i + 1) % 36) * 8 + j))
    rot = np.array(Matrix.Rotation(-0.42, 3, "Y")); at = np.array([I["dash"] + 0.40, I["sy"], I["dashz"] + 0.03])
    C.add("Steering", np.array(V) @ rot.T + at, F, "black", sharp=80)
    C.box("SteeringHub", (0.05, 0.33, 0.05), at, "black", 0.015, (0, -0.42, 0)); C.box("SteeringHub", (0.06, 0.12, 0.11), at, "black", 0.025, (0, -0.42, 0))

def wheels(C):
    p = C.p; R, w = p["R"], p["tw"]; rr = p["rim"]; h = w / 2; n = 64
    T = [(rr - .004, -h + .022), (rr + .010, -h + .006), (rr + (R - rr) * .45, -h - .004), (R - .030, -h + .004), (R - .010, -h + .016), (R - .002, -h + .034)]
    g = []
    for y in (-0.052, -0.018, 0.018, 0.052):
        y *= w / .215; g += [(R, y - .0052), (R - .0075, y - .0040), (R - .0075, y + .0040), (R, y + .0052)]
    prof = T + g + [(r, -y) for r, y in T[::-1]]
    V, F, M = C.lathe(prof, n, "rubber"); V, F, M = list(V), list(F), list(M)
    parts = [(np.array(V), F, M)]
    lip = [(rr - .006, -h + .02), (rr - .030, -h + .03), (rr - .036, 0), (rr - .022, h - .045), (rr - .012, h - .014), (rr + .002, h - .006), (rr + .010, h - .010), (rr + .006, h - .018)]
    parts.append(C.lathe(lip, n, ["steel", "steel", "steel", "alloy", "alloy", "alloy", "alloy"]))
    st = p["spoke"]; yh = h - st["dish"]
    parts.append(C.lathe([(0, yh + .004), (.026, yh + .004), (.029, yh + .001), (.030, yh - .004), (.052, yh - .004), (st["hub"], yh - .012), (st["hub"] + .006, yh - .035), (st["hub"], yh - .06)], 40, ["gloss", "chrome", "chrome", "alloy", "alloy", "alloy", "alloy"]))
    for i in range(st["n"]):
        base = 2 * math.pi * i / st["n"] + math.pi / 2
        for o0, o1 in st["pair"]:
            V, F = [], []; rs = np.linspace(st["hub"] - .012, rr - .014, 9); k = 8
            for r in rs:
                t = (r - rs[0]) / (rs[-1] - rs[0]); wd = (st["w"][0] * (1 - t) + st["w"][1] * t) / 2; yo = yh - .008 + (st["dish"] - .010) * t ** 1.6 + .006 * math.sin(math.pi * t); dp = .034 - .010 * t; c = .0045
                a = o0 * (1 - t) + o1 * t
                for s, y in ((-wd, yo - dp), (-wd, yo - c * 1.4), (-wd + c, yo), (-wd * .3, yo - .001), (wd * .3, yo - .001), (wd - c, yo), (wd, yo - c * 1.4), (wd, yo - dp)):
                    x_, z_ = r, s + a; V.append((x_ * math.cos(base) - z_ * math.sin(base), y, x_ * math.sin(base) + z_ * math.cos(base)))
            for a in range(8):
                for b in range(k): F.append((a * k + b, a * k + (b + 1) % k, (a + 1) * k + (b + 1) % k, (a + 1) * k + b))
            parts.append((np.array(V), F, [("gloss" if (b in (0, 6, 7) and st.get("two")) else "alloy") for a in range(8) for b in range(k)]))
    for i in range(5):
        a = 2 * math.pi * i / 5 + .3; V, F, M = C.lathe([(0, yh + .006), (.007, yh + .006), (.0085, yh + .003), (.0085, yh - .014)], 8, "steel")
        parts.append((np.array(V) + [.041 * math.cos(a), 0, .041 * math.sin(a)], F, M))
    parts.append(C.lathe([(.05, -.004), (rr - .062, -.004), (rr - .060, -.008), (rr - .060, -.022), (rr - .062, -.026), (.05, -.026)], 48, "steel"))
    parts.append(C.lathe([(0, -.03), (.055, -.03), (.06, yh - .05)], 24, "black"))
    V, F, M = [], [], []; off = 0
    for v, fa, m in parts:
        v = np.array(v); V.append(v); F += [tuple(i + off for i in q) for q in fa]; M += m; off += len(v)
    V = np.concatenate(V)
    # 向きの統一（外向き）
    base = C.add("Wheel", V, F, M); me = base.data; b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); me.set_sharp_from_angle(angle=math.radians(32))
    bpy.data.objects.remove(base)
    for xi, xa in enumerate(p["axles"]):
        for sg in (-1, 1):
            o = C.obj("Wheel_" + "FR"[xi] + ("R" if sg > 0 else "L"), me, (xa, sg * (W2t(p) - w / 2), R))
            if sg < 0: o.rotation_euler = (0, 0, math.pi)
            c = C.box("Caliper", (.075, .055, .15), (xa + .0 + (rr - .075) * (1 if xi == 0 else -1), sg * (W2t(p) - w / 2 - .012), R + .03), p.get("caliper", "steel"), .018)
W2t = lambda p: p["W"] / 2 - p.get("inset", 0.018)

def finish(C):
    """車体側を1つに結合し、車輪は回せるように別ノードで残す。前 = glTF +Z"""
    rot = Matrix.Rotation(math.pi / 2, 4, "Z")
    bpy.context.view_layer.update()
    objs = [o for o in C.col.objects if o.type == "MESH"]; W = [o for o in objs if o.name.startswith("Wheel_")]
    B = [o for o in objs if o not in W]
    bpy.ops.object.select_all(action="DESELECT")
    main = next(o for o in B if o.name.startswith("Body"))
    for o in B: o.select_set(True)
    bpy.context.view_layer.objects.active = main; bpy.ops.object.join()
    # 透明部は描画順のために分ける
    main.name = main.data.name = C.p["id"] + "_Body"; main.data.transform(rot)
    for o in W:
        o.location = rot @ o.location; o.rotation_euler = (0, 0, o.rotation_euler.z + math.pi / 2); o.name = C.p["id"] + "_" + o.name.split(".")[0]
        o.data.name = C.p["id"] + "_Wheel"
    C.objs = [C.root, main] + W

FONT = None
for fp in ("/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc", "/System/Library/Fonts/Hiragino Sans GB.ttc"):
    if os.path.exists(fp): FONT_PATH = fp; break
else: FONT_PATH = None

exec(open(os.path.join(HERE, "vehicle_specs.py"), encoding="utf-8").read())

# ------------------------------------------------------------------ 撮影
def stage():
    sc = bpy.context.scene; sc.render.engine = "CYCLES"
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices()
        for d in pr.devices: d.use = True
        sc.cycles.device = "GPU"
    except Exception as e: print("CPU render", e)
    sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 24
    w = bpy.data.worlds.new("Studio"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    ex = glob.glob(os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles", "studiolights", "world", "*.exr")); pick = [e for e in ex if "city" in e] or ex
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(pick[0]); nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.9
    me = bpy.data.meshes.new("Ground"); me.from_pydata([(-500, -500, 0), (500, -500, 0), (500, 500, 0), (-500, 500, 0)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new("Ground", me); sc.collection.objects.link(g)
    m = bpy.data.materials.new("GroundMat"); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (.055, .057, .06, 1); b.inputs["Roughness"].default_value = .42; me.materials.append(m)
    for loc, rot, size, e in (((-4, -5, 6), (0.75, 0, -0.65), 6, 160), ((5, 4, 5), (-0.8, 0, -0.9 + math.pi), 5, 90)):
        l = bpy.data.lights.new("Key", "AREA"); l.size = size; l.energy = e; o = bpy.data.objects.new("Key", l); o.location = loc; o.rotation_euler = (Vector((0, 0, .6)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
    return cam
def shot(cam, eye, tgt, path, res=(1100, 620), lens=60, spp=48):
    sc = bpy.context.scene; cam.location = eye; cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
    sc.render.resolution_x, sc.render.resolution_y = res; sc.cycles.samples = spp; sc.render.filepath = path; sc.render.use_stamp_filename = False; sc.render.image_settings.file_format = "PNG"; bpy.ops.render.render(write_still=True)

def main():
    global FONT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if FONT_PATH: FONT = bpy.data.fonts.load(FONT_PATH)
    cars = []
    for p in SPECS:
        if ONLY and p["id"] not in ONLY.split(","): continue
        C = build(p); cars.append(C); d = C.objs[1].dimensions; print("BUILT", p["id"], [round(v, 3) for v in d], "body tris", sum(len(q.vertices) - 2 for q in C.objs[1].data.polygons), "wheel tris", sum(len(q.vertices) - 2 for q in C.objs[2].data.polygons))
    if not PREVIEW:
        for C in cars:
            bpy.ops.object.select_all(action="DESELECT")
            for o in C.objs: o.select_set(True)
            bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "models", f"vehicle_{C.p['id']}.glb"), export_format="GLB", use_selection=True, export_apply=True, export_yup=True)
    cam = stage()
    if PREVIEW:
        for C in cars:
            for D in cars: D.root.hide_render = False; [setattr(o, "hide_render", D is not C) for o in D.objs]
            i = C.p["id"]; k = max(C.p["L"] / 4.7, C.p["H"] / 1.75)
            V = {"f34": ((-4.6 * k, -6.0 * k, 1.75), (0, -.1, .62)), "r34": ((4.4 * k, 6.2 * k, 1.9), (0, .1, .65)), "side": ((-9 * k, 0, 1.0), (0, 0, .7)), "front": ((0, -8 * k, 1.0), (0, 0, .7)), "nose": ((-1.9 * k, -4.2 * k, 1.1), (-.35, -1.6 * k, .6)), "post": ((-3.2, -.6, 1.3), (-.8, -.1, .9))}
            for n in (arg("--views") or "f34,r34,side").split(","): shot(cam, *V[n], os.path.join(PREVIEW, f"{i}_{n}.png"), res=(960, 540), spp=int(arg("--spp", "12")))
        if len(cars) < 3: return
    for D in cars: [setattr(o, "hide_render", False) for o in D.objs]
    for C, (x, y, r) in zip(cars, ((0, 0, 0), (-2.7, 1.1, 0), (2.5, 0.9, 0))): C.root.location = (x, y, 0)
    bpy.ops.file.pack_all() if False else None
    shot(cam, (-5.6, -11.4, 2.1), (-.15, .2, .72), os.path.join(PREVIEW or HERE, "vehicles_showcase.png"), (960, 540) if PREVIEW else (1920, 1080), 57, 16 if PREVIEW else 128)
    if PREVIEW: return
    shot(cam, (5.6, 12.6, 2.5), (-.55, .3, .72), os.path.join(HERE, "vehicles_showcase_rear.png"), (1920, 1080), 54, 128)
    path = os.path.join(HERE, "vehicles_pack.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=False)
    # ファイルに残るパソコンのユーザー名を伏せる（公開リポジトリのため）
    user = os.path.basename(os.path.expanduser("~")).encode()
    with open(path, "rb") as f:
        data = f.read()
    with open(path, "wb") as f:
        f.write(data.replace(b"/" + user, b"/" + b"x" * len(user)))
if __name__ == "__main__": main()
