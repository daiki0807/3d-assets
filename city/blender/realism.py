"""実物に近い質感を出すための道具（Blender 5.x）。build_fire_station.py などから使う。

  - pbr        … 色・凹凸・つや（粗さと金属）の画像を使う材質
  - cbox       … 角を細く面取りした箱（角に光の線が出る）
  - shell      … 横から見た形を押し出し、角を丸めた車体など
  - cut / bake … 大きい面を細かく分け、すき間や室内のかげりを頂点の色に焼きこむ
"""
import math
import os

import bpy
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

import build_sento as k
from build_sento import A, bp, flat, unit


# ---------------------------------------------------------------- 材質
BASE = .95  # 画像のない材質の基準の色


def save_orm(name, rough, metal=0.0):
    """glTF の並び（緑＝粗さ、青＝金属）で保存する"""
    rough = rough.reshape(rough.shape[0] // 2, 2, -1, 2).mean((1, 3))  # つやの画像は半分の大きさで足りる
    bp.save(name, np.dstack([np.ones_like(rough), rough, np.full_like(rough, metal)]), data=True)


def pbr(name, tex=None, normal=None, orm=None, rough=.7, metal=0.0, glow=None, power=0, glow_tex=False, blend=False, ior=None, solid=True):
    m = bp.material(name, tex, normal, rough=rough, solid=solid)
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Metallic"].default_value = metal
    if not tex:  # 画像がないときも、頂点の色がかけ算で書き出されるようにする
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1
        ci = [s for s in mix.inputs if s.type == "RGBA"]
        ci[0].default_value = (BASE, BASE, BASE, 1)  # ちょうど 1 だと、街用にまとめるときに頂点の色が落ちることがある
        nt.links.new(next(n for n in nt.nodes if n.type == "VERTEX_COLOR").outputs[0], ci[1])
        nt.links.new(next(s for s in mix.outputs if s.type == "RGBA"), p.inputs["Base Color"])
    img = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and n.image.colorspace_settings.name != "Non-Color"), None)
    if orm:
        t, s = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeSeparateColor")
        t.image = bpy.data.images.load(os.path.join(bp.TEX, orm), check_existing=True)
        t.image.colorspace_settings.name = "Non-Color"
        nt.links.new(t.outputs["Color"], s.inputs[0])
        nt.links.new(s.outputs[1], p.inputs["Roughness"])
        nt.links.new(s.outputs[2], p.inputs["Metallic"])
    if glow or glow_tex:
        p.inputs["Emission Strength"].default_value = power
        if glow_tex:
            nt.links.new(img.outputs["Color"], p.inputs["Emission Color"])
        else:
            p.inputs["Emission Color"].default_value = (*glow, 1)
    if blend:
        nt.links.new(img.outputs["Alpha"], p.inputs["Alpha"])
        m.surface_render_method = "BLENDED"
    if ior:
        p.inputs["IOR"].default_value = ior
    return m


# ---------------------------------------------------------------- 形
def cbox(m, x0, x1, y0, y1, z0, z1, col=(1, 1, 1), bevel=.01, tile=1.0):
    """12本の角を面取りした箱。面取りの部分は法線をなめらかにつなぐ"""
    lo, hi = A([x0, y0, z0], float), A([x1, y1, z1], float)
    V, N, U, idx = [], [], [], {}
    for sx in (0, 1):
        for sy in (0, 1):
            for sz in (0, 1):
                s = (sx, sy, sz)
                for a in range(3):
                    p = A([hi[i] - bevel * (i != a) if s[i] else lo[i] + bevel * (i != a) for i in range(3)])
                    n = np.zeros(3)
                    n[a] = 1 if s[a] else -1
                    o = [i for i in range(3) if i != a]
                    idx[s, a] = len(V)
                    V.append(p), N.append(n), U.append((p[o[0]] / tile + x0 * .37, p[o[1]] / tile + y0 * .21))
    F = []
    mid = (lo + hi) / 2

    def add(f):
        P = [V[i] for i in f]
        n = np.cross(P[1] - P[0], P[2] - P[0])
        F.append(tuple(f) if np.dot(n, np.mean(P, 0) - mid) > 0 else tuple(f[::-1]))

    for a in range(3):
        b, c = [i for i in range(3) if i != a]
        for e in (0, 1):
            q = []
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                s = [0, 0, 0]
                s[a], s[b], s[c] = e, u, v
                q.append(idx[tuple(s), a])
            add(q)
        for u in (0, 1):  # a の向きに走る角
            for v in (0, 1):
                s0, s1 = [0, 0, 0], [0, 0, 0]
                s0[b], s0[c], s1[b], s1[c], s1[a] = u, v, u, v, 1
                add([idx[tuple(s0), b], idx[tuple(s1), b], idx[tuple(s1), c], idx[tuple(s0), c]])
    for sx in (0, 1):
        for sy in (0, 1):
            for sz in (0, 1):
                add([idx[(sx, sy, sz), a] for a in range(3)])
    k.geo(m).add(V, F, U, col, A(N))


def round_profile(P, R, segs=5):
    """多角形（反時計回り）の角を丸める。点と外向きの法線を返す"""
    P = A(P, float)
    n, pts, nor = len(P), [], []
    for i in range(n):
        p, a, b = P[i], P[i - 1] - P[i], P[(i + 1) % n] - P[i]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        th = math.acos(np.clip(np.dot(a, b), -1, 1))
        n0, n1 = A([-a[1], a[0]]), A([b[1], -b[0]])
        if th > math.pi - .12:
            m = unit(n0 + n1)
            pts.append(p), nor.append(m)
            continue
        t = min(R[i] / math.tan(th / 2), .46 * la, .46 * lb)
        r = t * math.tan(th / 2)
        c = p + unit(a + b) * r / math.sin(th / 2)
        convex = np.dot(n0, b) < 0
        for q in np.linspace(0, 1, segs):
            w = unit(n0 * (1 - q) + n1 * q)
            pts.append(c + w * r * (1 if convex else -1)), nor.append(w)
    return A(pts), A(nor)


def shell(m, prof, R, x0, x1, bev, cx=0, cy=0, col=(1, 1, 1), steps=5):
    """prof[(y, z)] を x 方向に押し出し、両わきの角も丸める"""
    P = A(prof, float)
    if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) < 0:
        P, R = P[::-1], R[::-1]
    P, N = round_profile(P, R)
    rings = [(x0 + bev * (1 - math.sin(t)), bev * (1 - math.cos(t)), -math.sin(t), math.cos(t)) for t in np.linspace(math.pi / 2, 0, steps)]
    rings += [(x1 - bev * (1 - math.sin(t)), bev * (1 - math.cos(t)), math.sin(t), math.cos(t)) for t in np.linspace(0, math.pi / 2, steps)]
    n = len(P)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    V, NN, U = [], [], []
    for x, inset, nx, w in rings:
        q = P - N * inset
        V += [(cx + x, cy + a, b) for a, b in q]
        NN += [(nx, a * w, b * w) for a, b in N]
        U += [(x, l) for l in L]
    F = [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(len(rings) - 1) for i in range(n)]
    k.geo(m).add(V, F, U, col, A(NN))
    q = P - N * bev
    flat(m, [(cx + x0, cy + a, b) for a, b in q], [tuple(range(n))[::-1]], col=col)
    flat(m, [(cx + x1, cy + a, b) for a, b in q], [tuple(range(n))], col=col)


# ---------------------------------------------------------------- 焼きこみ
def cut(g, step):
    """平らで大きい面を step ごとに切り分ける（かげりを細かくのせるため）"""
    V, U, C, N = (np.concatenate(x) for x in (g.v, g.uv, g.c, g.n))
    D = np.column_stack([V, U, C])
    out, nor, F = [], [], []

    def split(poly, ax, at):
        s = poly[:, ax] - at
        a, b = [], []
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            if s[i] <= 0:
                a.append(poly[i])
            if s[i] >= 0:
                b.append(poly[i])
            if s[i] * s[j] < 0:
                q = poly[i] + (poly[j] - poly[i]) * s[i] / (s[i] - s[j])
                a.append(q), b.append(q)
        return A(a), A(b)

    for f in g.f:
        f = list(f)
        P, n = D[f], N[f]
        ext = np.ptp(P[:, :3], axis=0)
        if ext.max() < step * 1.4 or np.isnan(n).any() or np.ptp(n, axis=0).max() > 1e-3:
            F.append(tuple(range(len(out), len(out) + len(f))))
            out += list(P)
            nor += list(n)
            continue
        polys = [P] if len(f) <= 4 else [P[list(t)] for t in tessellate_polygon([[Vector(q[:3]) for q in P]])]
        for p in polys:
            c = np.cross(p[1, :3] - p[0, :3], p[2, :3] - p[0, :3])
            if np.dot(c, n[0]) < 0:
                p = p[::-1]
            work = [p]
            for ax in range(3):
                if ext[ax] < step * 1.4:
                    continue
                for at in np.arange(math.floor(P[:, ax].min() / step) + 1, P[:, ax].max() / step) * step + .0137:
                    nxt = []
                    for w in work:
                        if w[:, ax].min() < at - 1e-4 and w[:, ax].max() > at + 1e-4:
                            nxt += [q for q in split(w, ax, at) if len(q) > 2]
                        else:
                            nxt.append(w)
                    work = nxt
            for w in work:
                F.append(tuple(range(len(out), len(out) + len(w))))
                out += list(w)
                nor += [n[0]] * len(w)
    out = A(out)
    g.v, g.uv, g.c, g.n, g.f, g.k = [out[:, :3]], [out[:, 3:5]], [out[:, 5:]], [A(nor)], F, len(out)


def bake(G, skip, indoor, lamps, rays=40):
    """かげりを頂点の色にかける。indoor(p) は室内かどうか、lamps は室内の灯りの位置"""
    VV, FF, n0 = [], [], 0
    for name, g in G.items():
        if name in skip:
            continue
        v = np.concatenate(g.v)
        VV.append(v)
        FF += [tuple(i + n0 for i in f) for f in g.f]
        n0 += len(v)
    VV.append(A([[-60, -60, -.03], [60, -60, -.03], [60, 60, -.03], [-60, 60, -.03]]))
    FF.append((n0, n0 + 1, n0 + 2, n0 + 3))
    tree = BVHTree.FromPolygons(np.concatenate(VV).tolist(), FF)
    i = np.arange(rays) + .5
    r, ph = np.sqrt(i / rays), i * 2.39996
    H = np.column_stack([r * np.cos(ph), r * np.sin(ph), np.sqrt(1 - i / rays)])
    total = 0

    def light(p, n, H):
        a = unit(np.cross(n, [.31, .87, .2] if abs(n[1]) < .8 else [1, 0, 0]))
        D = H @ np.stack([a, np.cross(n, a), n])
        o = Vector(p + n * .004)
        near = esc = 0
        for d in D:
            loc, _, _, dist = tree.ray_cast(o, Vector(d), 30)
            if loc is None:
                near += 1
                esc += 1
            else:
                near += 1 - math.exp(-dist / .38)
                esc += loc.z < .07 and not indoor(loc)
        near, esc = near / len(D), esc / len(D)
        base = .42 + .58 * min(1, esc / .42)
        if indoor(p):
            for L in lamps:
                d = L - p
                q = np.linalg.norm(d)
                d = d / q
                c = float(np.dot(d, n)) * d[2]
                if c > 0 and tree.ray_cast(o, Vector(d), q - .08)[0] is None:
                    base += .62 * c / (.5 + q * q)
        return near * base

    for name, g in G.items():
        if name in skip:
            continue
        V, N, C = np.concatenate(g.v), np.concatenate(g.n), np.concatenate(g.c).copy()
        cen, cnt, size = np.zeros_like(V), np.zeros(len(V)), np.zeros(len(V))
        fn = np.zeros_like(V)
        for f in g.f:
            f = list(f)
            p = V[f]
            c = p.mean(0)
            cen[f] += c
            cnt[f] += 1
            size[f] = np.maximum(size[f], np.ptp(p, axis=0).max())
            fn[f] += np.cross(p[1] - p[0], p[2] - p[0])
        cen /= np.maximum(cnt, 1)[:, None]
        N = np.where(np.isnan(N), unit(fn), N)
        S, memo = np.ones(len(V)), {}
        small = H[::2]
        for j in range(len(V)):
            if size[j] < .10:
                q = cen[j] if cnt[j] == 1 else V[j]
                key = tuple(np.round(q, 2)) + tuple(np.round(N[j], 1))
                if key not in memo:
                    memo[key] = light(q, N[j], small)
            else:
                d = cen[j] - V[j]
                q = V[j] + d * min(.4, .02 / max(np.linalg.norm(d), 1e-6))
                key = tuple(np.round(q, 2)) + tuple(np.round(N[j], 1))
                if key not in memo:
                    memo[key] = light(q, N[j], H)
            S[j] = memo[key]
        total += len(memo)
        S = np.clip(S, .06, 1)
        W = A([1 + .10 * noise.noise(Vector(p) * .55) + .05 * noise.noise(Vector(p) * 2.1) for p in V])
        g.c = [np.clip(C * np.column_stack([S ** .93, S, S ** 1.08]) * W[:, None], 0, 1)]
    print(f"[BAKE] かげりを計算した点 {total}")
