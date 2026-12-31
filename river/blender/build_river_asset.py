import bpy
import bmesh
import math
import os
import random
import numpy as np
from PIL import Image, ImageFilter
from mathutils import Vector, Euler

OUT_DIR = "/home/antigravity/city-building-assets/river"
MODEL_DIR = os.path.join(OUT_DIR, "models")
TEX_DIR = os.path.join(OUT_DIR, "blender", "textures")
ROCK_TEX_DIR = "/home/antigravity/city-building-assets/rocks/blender/textures"
BLEND_PATH = os.path.join(OUT_DIR, "blender", "river_assets_pack.blend")
RENDER_PATH = os.path.join(OUT_DIR, "blender", "river_cycles_showcase.png")

os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)

# River geometry parameters (1 unit = 1 meter, length along Y from -12m to +12m, flow from +Y -> -Y)
RIVER_LEN = 24.0
RIVER_SPAN_X = 14.0
SLOPE_DROP = 0.85  # Upstream (+Y) is +0.85m higher than downstream (-Y)


def river_center_x(y):
    """Graceful natural S-curve centerline along Y in [-12, +12]."""
    return 1.85 * np.sin(y * 0.24 + 0.35) + 0.55 * np.cos(y * 0.48 - 0.5)


def river_half_width(y):
    """Natural variable river width (2.3m to 3.4m half-width => 4.6m to 6.8m wide)."""
    return 2.65 + 0.45 * np.sin(y * 0.32 + 1.1) + 0.22 * np.cos(y * 0.71)


def water_surface_z(y):
    """Downstream elevation profile with 2 subtle riffle/rapids drops."""
    t = (y + RIVER_LEN * 0.5) / RIVER_LEN  # 0 at downstream (-12), 1 at upstream (+12)
    base = t * SLOPE_DROP
    # Gentle natural stepped riffles
    riffle1 = 0.14 / (1.0 + np.exp(-(y - 3.5) * 1.4))
    riffle2 = 0.12 / (1.0 + np.exp(-(y + 4.2) * 1.4))
    return 0.22 + base + riffle1 + riffle2


# ==============================================================================
# 1. VECTORIZED NOISE & 1024px RIVERBED + FLOWING WATER + FOAM PBR TEXTURES
# ==============================================================================
def hash2d(ix, iy, seed=42):
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0x00FFFFFF) / float(0x01000000)


def value_noise_2d(x, y, period_x=16, period_y=16, seed=42):
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    uy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)
    ix0, iy0 = ix % period_x, iy % period_y
    ix1, iy1 = (ix + 1) % period_x, (iy + 1) % period_y
    a = hash2d(ix0, iy0, seed)
    b = hash2d(ix1, iy0, seed)
    c = hash2d(ix0, iy1, seed)
    d = hash2d(ix1, iy1, seed)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def tileable_fbm(u, v, fx=8, fy=8, octaves=5, seed=42):
    val = np.zeros_like(u, dtype=np.float64)
    amp = 0.5
    cx, cy = fx, fy
    for o in range(octaves):
        val += value_noise_2d(u * cx, v * cy, cx, cy, seed + o * 31) * amp
        cx *= 2
        cy *= 2
        amp *= 0.5
    return val


def voronoi_pebbles(u, v, cx=24, cy=24, seed=99):
    gx = u * cx
    gy = v * cy
    ix = np.floor(gx).astype(np.int64)
    iy = np.floor(gy).astype(np.int64)
    f1 = np.full_like(u, 10.0)
    f2 = np.full_like(u, 10.0)
    cid = np.zeros_like(u, dtype=np.float64)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            px_i = ix + dx
            py_i = iy + dy
            px = px_i + hash2d(px_i % cx, py_i % cy, seed)
            py = py_i + hash2d(px_i % cx, py_i % cy, seed + 131)
            d = np.sqrt((gx - px) ** 2 + (gy - py) ** 2)
            m = d < f1
            f2 = np.where(m, f1, np.minimum(f2, d))
            f1 = np.where(m, d, f1)
            cid = np.where(m, hash2d(px_i % cx, py_i % cy, seed + 257), cid)
    return f1, np.clip(f2 - f1, 0.0, 1.0), cid


def height_to_normal_rgb(h, strength=8.0):
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy
    nz = np.ones_like(nx)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([
        (nx * inv * 0.5 + 0.5) * 255.0,
        (ny * inv * 0.5 + 0.5) * 255.0,
        (nz * inv * 0.5 + 0.5) * 255.0,
    ], axis=-1).clip(0, 255).astype(np.uint8)


def evaluate_terrain_height(x, y):
    """Evaluates carved riverbed & sloping mossy embankments."""
    cx = river_center_x(y)
    hw = river_half_width(y)
    wz = water_surface_z(y)
    dist = np.abs(x - cx)
    u_norm = dist / hw  # 0 = center, 1 = water edge

    # Smooth carved channel depth (0.68m deep in center, rising cleanly to banks)
    channel_depth = 0.72 * np.exp(-((u_norm * 1.15) ** 2.4))
    # Bank rise beyond shoreline
    bank_t = np.clip((u_norm - 0.88) / 1.45, 0.0, 1.0)
    bank_rise = (bank_t * bank_t * (3.0 - 2.0 * bank_t)) * 1.55

    # Natural terrain undulation along banks
    u_tex = (x / RIVER_SPAN_X + 0.5) % 1.0
    v_tex = (y / RIVER_LEN + 0.5) % 1.0
    macro = (tileable_fbm(u_tex, v_tex, fx=4, fy=6, octaves=4, seed=55) - 0.5) * 0.42
    micro = (tileable_fbm(u_tex, v_tex, fx=16, fy=24, octaves=3, seed=73) - 0.5) * 0.09

    # Keep riverbed smooth enough for clear water depth, rougher on banks
    bank_rough_scale = np.clip(u_norm - 0.3, 0.18, 1.0)
    return wz - channel_depth + bank_rise + macro * bank_rough_scale + micro


def generate_river_textures(size=1024):
    # ------------------------------------------------------------------
    # A. 1024px RIVERBED & EMBANKMENT PBR (exact world-mapped over X[-7,7], Y[-12,12])
    # ------------------------------------------------------------------
    xs = np.linspace(-RIVER_SPAN_X * 0.5, RIVER_SPAN_X * 0.5, size, dtype=np.float64)
    ys = np.linspace(RIVER_LEN * 0.5, -RIVER_LEN * 0.5, size, dtype=np.float64)  # row 0 = +Y (UV v=1)
    xx, yy = np.meshgrid(xs, ys)

    z_terr = evaluate_terrain_height(xx, yy)
    z_wat = water_surface_z(yy)
    depth = z_wat - z_terr  # > 0 underwater, < 0 above water

    uu = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float64)
    vv = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float64)
    u_g, v_g = np.meshgrid(uu, vv)

    # Cobblestone / river pebbles inside bed & shoreline
    f1, edge_p, cid = voronoi_pebbles(u_g, v_g, cx=36, cy=60, seed=101)
    pebble_h = np.clip(1.0 - f1 * 1.35, 0.0, 1.0) * np.clip(edge_p * 6.0, 0.0, 1.0)
    f_soil = tileable_fbm(u_g, v_g, fx=8, fy=12, octaves=5, seed=111)
    f_grass = tileable_fbm(u_g, v_g, fx=12, fy=18, octaves=5, seed=121)
    grit = value_noise_2d(u_g * 256, v_g * 256, 256, 256, seed=131)

    # 1. Underwater & shoreline wet river pebbles (varied slate, grey-brown, ochre river stones)
    peb_r = (36.0 + cid * 46.0 + f_soil * 20.0) * (0.65 + 0.35 * pebble_h)
    peb_g = (38.0 + cid * 44.0 + f_soil * 20.0) * (0.65 + 0.35 * pebble_h)
    peb_b = (38.0 + cid * 40.0 + f_soil * 18.0) * (0.65 + 0.35 * pebble_h)

    # Subtle dark algae/sand tint in deep river center
    deep_t = np.clip(depth / 0.65, 0.0, 1.0)
    bed_r = peb_r * (1.0 - deep_t * 0.48) + 18.0 * (deep_t * 0.48)
    bed_g = peb_g * (1.0 - deep_t * 0.42) + 32.0 * (deep_t * 0.42)
    bed_b = peb_b * (1.0 - deep_t * 0.45) + 28.0 * (deep_t * 0.45)

    # 2. Damp dark earthen/gravel bank edge
    earth_r = 44.0 + f_soil * 32.0 + (grit - 0.5) * 16.0
    earth_g = 38.0 + f_soil * 26.0 + (grit - 0.5) * 14.0
    earth_b = 28.0 + f_soil * 18.0 + (grit - 0.5) * 10.0

    # 3. Lush Japanese mossy riverside grass & forest floor on upper banks
    grass_r = 22.0 + f_grass * 24.0 + (grit - 0.5) * 12.0
    grass_g = 42.0 + f_grass * 34.0 + (grit - 0.5) * 14.0
    grass_b = 16.0 + f_grass * 12.0 + (grit - 0.5) * 6.0

    # Smooth natural height-based transition above waterline
    above = -depth  # > 0 above water
    t_earth = np.clip((above - 0.14 + (f_soil - 0.5) * 0.22) / 0.32, 0.0, 1.0)
    t_grass = np.clip((above - 0.38 + (f_grass - 0.5) * 0.35) / 0.42, 0.0, 1.0)

    r = bed_r * (1.0 - t_earth) + earth_r * t_earth
    g = bed_g * (1.0 - t_earth) + earth_g * t_earth
    b = bed_b * (1.0 - t_earth) + earth_b * t_earth

    r = r * (1.0 - t_grass) + grass_r * t_grass
    g = g * (1.0 - t_grass) + grass_g * t_grass
    b = b * (1.0 - t_grass) + grass_b * t_grass

    # Wet darkening band right at the waterline (-0.05m to +0.28m above water)!
    wet_mask = np.clip((0.26 - above) / 0.22, 0.0, 1.0)
    r *= (1.0 - wet_mask * 0.38)
    g *= (1.0 - wet_mask * 0.36)
    b *= (1.0 - wet_mask * 0.34)

    # Low roughness on wet shoreline pebbles (~0.20), matte on dry grass (~0.95)
    rough_bed = (0.20 + f_soil * 0.10) * wet_mask + (0.88 + f_grass * 0.07) * (1.0 - wet_mask)
    height_bed = pebble_h * (1.0 - t_grass * 0.96) * 0.52 + f_soil * 0.18 + grit * 0.10

    Image.fromarray(np.stack([r, g, b], axis=-1).clip(0, 255).astype(np.uint8), "RGB").save(os.path.join(TEX_DIR, "riverbed_albedo.png"))
    Image.fromarray((rough_bed * 255.0).clip(30, 250).astype(np.uint8), "L").save(os.path.join(TEX_DIR, "riverbed_roughness.png"))
    Image.fromarray(height_to_normal_rgb(height_bed, strength=9.5), "RGB").save(os.path.join(TEX_DIR, "riverbed_normal.png"))

    # ------------------------------------------------------------------
    # B. 512px TILEABLE DIRECTIONAL FLOWING WATER NORMAL & STREAK ALBEDO
    #    Stretched along V (flow direction) so ripples visibly stream downhill!
    # ------------------------------------------------------------------
    ws = 512
    wu_1 = np.linspace(0.0, 1.0, ws, endpoint=False, dtype=np.float64)
    wu, wv = np.meshgrid(wu_1, wu_1)
    # Anisotropic flow ripples: higher frequency across X (u), elongated streaks along Y (v)
    w_flow1 = tileable_fbm(wu, wv, fx=12, fy=4, octaves=5, seed=301)
    w_flow2 = tileable_fbm((wu + 0.37) % 1.0, (wv + 0.19) % 1.0, fx=24, fy=8, octaves=4, seed=313)
    # Subtle diagonal chevron current waves (V-ripples pointing downstream!)
    chevron = np.sin((wu * 8.0 + wv * 4.0 + w_flow1 * 1.4) * math.tau) * 0.12 + np.sin((-wu * 8.0 + wv * 4.0 + w_flow2 * 1.4) * math.tau) * 0.12
    water_h = w_flow1 * 0.55 + w_flow2 * 0.30 + chevron * 0.15
    Image.fromarray(height_to_normal_rgb(water_h, strength=10.5), "RGB").save(os.path.join(TEX_DIR, "water_flow_normal.png"))

    # Subtle translucent emerald-teal mountain stream tint + bright directional current foam streaks
    streak = np.clip((w_flow1 * 0.65 + w_flow2 * 0.35 - 0.54) * 3.8, 0.0, 1.0)
    wr = 32.0 + streak * 165.0
    wg = 78.0 + streak * 145.0
    wb = 82.0 + streak * 142.0
    # Alpha: clear emerald water (~0.56) becoming brighter/more opaque on current streaks (~0.84)
    wa = (0.52 + streak * 0.34) * 255.0
    Image.fromarray(np.stack([wr, wg, wb, wa], axis=-1).clip(0, 255).astype(np.uint8), "RGBA").save(os.path.join(TEX_DIR, "water_flow_albedo.png"))

    # ------------------------------------------------------------------
    # C. 512px WHITEWATER RAPIDS & ROCK-WAKE FOAM RIBBON (RGBA)
    #    Elongated bubbly white foam streaks flowing along V!
    # ------------------------------------------------------------------
    fm1 = tileable_fbm(wu, wv, fx=10, fy=3, octaves=5, seed=401)
    fm2 = tileable_fbm(wu, wv, fx=28, fy=8, octaves=4, seed=419)
    bubbles = value_noise_2d(wu * 96, wv * 48, 96, 48, seed=433)
    # Soft fade at left/right edges of foam ribbon (u near 0 or 1)
    edge_fade = np.sin(wu * math.pi) ** 0.7
    foam_density = np.clip((fm1 * 0.65 + fm2 * 0.35 + bubbles * 0.16 - 0.44) * 3.2, 0.0, 1.0) * edge_fade
    fr = np.full_like(wu, 242.0)
    fg = np.full_like(wu, 248.0)
    fb = np.full_like(wu, 255.0)
    fa = (foam_density * 235.0).clip(0, 255)
    Image.fromarray(np.stack([fr, fg, fb, fa], axis=-1).astype(np.uint8), "RGBA").save(os.path.join(TEX_DIR, "water_foam_rgba.png"))

    print("[TEX] Generated 1024px riverbed PBR + 512px directional flowing water & whitewater foam maps")


# ==============================================================================
# 2. BLENDER 4.0 MATERIALS (GLB-READY + CYCLES TRANSMISSIVE WATER)
# ==============================================================================
def load_img(path, colorspace="sRGB"):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def make_riverbed_material():
    mat = bpy.data.materials.new("Mat_River_BedAndBanks")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    ta = nodes.new("ShaderNodeTexImage")
    ta.image = load_img(os.path.join(TEX_DIR, "riverbed_albedo.png"), "sRGB")
    links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])

    tr = nodes.new("ShaderNodeTexImage")
    tr.image = load_img(os.path.join(TEX_DIR, "riverbed_roughness.png"), "Non-Color")
    links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])

    tn = nodes.new("ShaderNodeTexImage")
    tn.image = load_img(os.path.join(TEX_DIR, "riverbed_normal.png"), "Non-Color")
    nm = nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 1.45
    links.new(tn.outputs["Color"], nm.inputs["Color"])
    links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_water_material(for_cycles=False):
    mat = bpy.data.materials.new("Mat_River_Water")
    mat.use_nodes = True
    mat.blend_method = "BLEND"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["IOR"].default_value = 1.333
    if for_cycles and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.92
        bsdf.inputs["Base Color"].default_value = (0.16, 0.42, 0.44, 1.0)
    else:
        ta = nodes.new("ShaderNodeTexImage")
        ta.image = load_img(os.path.join(TEX_DIR, "water_flow_albedo.png"), "sRGB")
        links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
        links.new(ta.outputs["Alpha"], bsdf.inputs["Alpha"])

    tn = nodes.new("ShaderNodeTexImage")
    tn.image = load_img(os.path.join(TEX_DIR, "water_flow_normal.png"), "Non-Color")
    nm = nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 1.65
    links.new(tn.outputs["Color"], nm.inputs["Color"])
    links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_foam_material():
    mat = bpy.data.materials.new("Mat_River_Foam")
    mat.use_nodes = True
    mat.blend_method = "BLEND"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.35
    bsdf.inputs["Metallic"].default_value = 0.0

    ta = nodes.new("ShaderNodeTexImage")
    ta.image = load_img(os.path.join(TEX_DIR, "water_foam_rgba.png"), "sRGB")
    links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(ta.outputs["Alpha"], bsdf.inputs["Alpha"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_river_boulder_material():
    mat = bpy.data.materials.new("Mat_River_Boulders")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0

    ta = nodes.new("ShaderNodeTexImage")
    ta.image = load_img(os.path.join(ROCK_TEX_DIR, "rock_river_moss_albedo.png"), "sRGB")
    links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])

    tr = nodes.new("ShaderNodeTexImage")
    tr.image = load_img(os.path.join(ROCK_TEX_DIR, "rock_river_moss_roughness.png"), "Non-Color")
    links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])

    tn = nodes.new("ShaderNodeTexImage")
    tn.image = load_img(os.path.join(ROCK_TEX_DIR, "rock_river_moss_normal.png"), "Non-Color")
    nm = nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 1.55
    links.new(tn.outputs["Color"], nm.inputs["Color"])
    links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_reed_material():
    mat = bpy.data.materials.new("Mat_River_Reeds")
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.12, 0.24, 0.08, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    return mat


# ==============================================================================
# 3. BUILD CARVED RIVERBED, FLOW-UV WATER SURFACE, WHITEWATER FOAM, BOULDERS & REEDS
# ==============================================================================
def build_riverbed_mesh(mat, col, nx=120, ny=160):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    xs = np.linspace(-RIVER_SPAN_X * 0.5, RIVER_SPAN_X * 0.5, nx, dtype=np.float64)
    ys = np.linspace(RIVER_LEN * 0.5, -RIVER_LEN * 0.5, ny, dtype=np.float64)
    xx, yy = np.meshgrid(xs, ys)
    zz = evaluate_terrain_height(xx, yy)

    grid = []
    for iy in range(ny):
        row = []
        for ix in range(nx):
            row.append(bm.verts.new((float(xx[iy, ix]), float(yy[iy, ix]), float(zz[iy, ix]))))
        grid.append(row)

    for iy in range(ny - 1):
        for ix in range(nx - 1):
            v00 = grid[iy][ix]
            v10 = grid[iy][ix + 1]
            v11 = grid[iy + 1][ix + 1]
            v01 = grid[iy + 1][ix]
            f = bm.faces.new((v00, v01, v11, v10))
            f.smooth = True
            u0 = ix / (nx - 1)
            u1 = (ix + 1) / (nx - 1)
            # iy=0 is +Y (top of riverbed PNG -> UV v=1.0)
            tv0 = 1.0 - iy / (ny - 1)
            tv1 = 1.0 - (iy + 1) / (ny - 1)
            for lp, uv in zip(f.loops, ((u0, tv0), (u0, tv1), (u1, tv1), (u1, tv0))):
                lp[uv_layer].uv = uv

    mesh = bpy.data.meshes.new("River_BedAndBanks")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("River_BedAndBanks", mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def build_water_surface_mesh(mat, col, nu=36, nv=140):
    """Flow-aligned S-curve water surface (UV.y strictly increases upstream -> scrolling UV.y animates flow!)."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    ys = np.linspace(RIVER_LEN * 0.5, -RIVER_LEN * 0.5, nv, dtype=np.float64)
    us = np.linspace(-1.0, 1.0, nu, dtype=np.float64)

    grid = []
    for iv in range(nv):
        y = float(ys[iv])
        cx = float(river_center_x(y))
        # Extend slightly into banks so zero gaps ever appear along shoreline
        hw = float(river_half_width(y)) * 1.18
        wz = float(water_surface_z(y))
        row = []
        for iu in range(nu):
            x = cx + float(us[iu]) * hw
            # Tiny sculpted current waves along flow direction
            wave = 0.018 * math.sin(y * 2.8 + x * 1.6) + 0.010 * math.cos(y * 5.2 - x * 2.4)
            row.append(bm.verts.new((x, y, wz + wave)))
        grid.append(row)

    for iv in range(nv - 1):
        for iu in range(nu - 1):
            v00 = grid[iv][iu]
            v10 = grid[iv][iu + 1]
            v11 = grid[iv + 1][iu + 1]
            v01 = grid[iv + 1][iu]
            f = bm.faces.new((v00, v01, v11, v10))
            f.smooth = True
            u0 = iu / (nu - 1) * 1.5
            u1 = (iu + 1) / (nu - 1) * 1.5
            # V tiles 6x along the 24m river length (scroll -V in Three.js -> flows +Y to -Y!)
            tv0 = (1.0 - iv / (nv - 1)) * 6.0
            tv1 = (1.0 - (iv + 1) / (nv - 1)) * 6.0
            for lp, uv in zip(f.loops, ((u0, tv0), (u0, tv1), (u1, tv1), (u1, tv0))):
                lp[uv_layer].uv = uv

    mesh = bpy.data.meshes.new("River_WaterSurface")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("River_WaterSurface", mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def build_river_boulders_and_foam(boulder_mat, foam_mat, col):
    """Places 24 fractured angular river boulders along banks & mid-stream + trailing whitewater foam wakes!"""
    rng = random.Random(707)
    bm_boulders = bmesh.new()
    bm_foam = bmesh.new()
    uv_f = bm_foam.loops.layers.uv.verify()

    def add_fractured_boulder(center, radii, seed):
        r_loc = random.Random(seed)
        bm_tmp = bmesh.new()
        bmesh.ops.create_icosphere(bm_tmp, subdivisions=2, radius=1.2)
        for _ in range(15):
            n = Vector((r_loc.gauss(0, 1), r_loc.gauss(0, 1), r_loc.gauss(0.15, 0.85))).normalized()
            d = r_loc.uniform(0.58, 0.96)
            res = bmesh.ops.bisect_plane(bm_tmp, geom=bm_tmp.verts[:] + bm_tmp.edges[:] + bm_tmp.faces[:], plane_co=n * d, plane_no=n, clear_outer=True)
            ce = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if ce:
                bmesh.ops.holes_fill(bm_tmp, edges=ce)
        bmesh.ops.subdivide_edges(bm_tmp, edges=bm_tmp.edges[:], cuts=2, use_grid_fill=True)
        rot = Euler((r_loc.uniform(-0.2, 0.2), r_loc.uniform(-0.2, 0.2), r_loc.uniform(0, math.tau))).to_matrix()
        rx, ry, rz = radii
        for v in bm_tmp.verts:
            p = v.co
            crag = 1.0 + 0.08 * math.sin(p.x * 5.0 + seed) * math.cos(p.y * 5.0 - p.z * 4.0)
            p = Vector((p.x * rx * crag, p.y * ry * crag, p.z * rz * crag))
            v.co = (rot @ p) + center

        uv_t = bm_tmp.loops.layers.uv.verify()
        for f in bm_tmp.faces:
            f.smooth = False
            for lp in f.loops:
                d = lp.vert.co - center
                r = max(d.length, 1e-5)
                lp[uv_t].uv = (0.5 + math.atan2(d.y, d.x) / math.tau, 0.5 + math.asin(max(-1.0, min(1.0, d.z / r))) / math.pi)

        m_tmp = bpy.data.meshes.new("_tmp_rb")
        bm_tmp.normal_update()
        bm_tmp.to_mesh(m_tmp)
        bm_tmp.free()
        bm_boulders.from_mesh(m_tmp)
        bpy.data.meshes.remove(m_tmp)

    def add_foam_wake_ribbon(start_x, start_y, width, length, segs=22):
        """Creates a curved whitewater foam wake trailing downstream (-Y) with feathered start/end dips."""
        rows = []
        for i in range(segs + 1):
            t = i / segs
            y = start_y - t * length
            drift = float(river_center_x(y) - river_center_x(start_y)) * 0.65
            cx = start_x + drift
            # Smooth teardrop profile: emerges organically, fans out, then trails to a fine point
            env = math.sin(t * math.pi) ** 0.75
            w = width * (0.22 + 0.92 * env)
            # Dip very start (t<0.08) and tail (t>0.85) slightly under water surface to eliminate hard seam!
            z_off = 0.028 * env - 0.012 * (1.0 - env)
            wz = float(water_surface_z(y)) + z_off
            v_l = bm_foam.verts.new((cx - w * 0.5, y, wz))
            v_r = bm_foam.verts.new((cx + w * 0.5, y, wz))
            rows.append((v_l, v_r, t))
        for i in range(segs):
            v00, v10, t0 = rows[i]
            v01, v11, t1 = rows[i + 1]
            f = bm_foam.faces.new((v00, v01, v11, v10))
            f.smooth = True
            for lp, uv in zip(f.loops, ((0.0, 1.0 - t0), (0.0, 1.0 - t1), (1.0, 1.0 - t1), (1.0, 1.0 - t0))):
                lp[uv_f].uv = uv

    # 1. Place 8 hero mid-stream boulders with unmistakable downstream whitewater foam wakes!
    mid_stream_ys = [8.5, 5.2, 3.6, 1.0, -1.8, -4.1, -6.8, -9.2]
    for i, by in enumerate(mid_stream_ys):
        cx = float(river_center_x(by))
        hw = float(river_half_width(by))
        offset = rng.uniform(-0.55, 0.55) * hw
        bx = cx + offset
        wz = float(water_surface_z(by))
        rx = rng.uniform(0.45, 0.85)
        ry = rng.uniform(0.42, 0.78)
        rz = rng.uniform(0.38, 0.62)
        add_fractured_boulder(Vector((bx, by, wz - 0.14)), (rx, ry, rz), seed=800 + i)
        # Trailing whitewater wake curling downstream behind the rock!
        add_foam_wake_ribbon(bx, by + ry * 0.35, width=rx * 1.9, length=rng.uniform(2.6, 4.4))

    # 2. Add 2 wide riffle rapids foam bands across the natural elevation drops (y=3.8 and y=-4.0)
    for ry_drop in (3.9, -3.9):
        cx = float(river_center_x(ry_drop))
        hw = float(river_half_width(ry_drop))
        add_foam_wake_ribbon(cx, ry_drop + 0.4, width=hw * 1.65, length=3.6)

    # 3. Place 18 riverbank boulders lining both left & right shorelines
    for i in range(18):
        side = -1.0 if i % 2 == 0 else 1.0
        by = -10.8 + (i / 17.0) * 21.6 + rng.uniform(-0.4, 0.4)
        cx = float(river_center_x(by))
        hw = float(river_half_width(by))
        bx = cx + side * (hw * rng.uniform(0.88, 1.32))
        bz = float(evaluate_terrain_height(np.array([bx]), np.array([by]))[0])
        rx = rng.uniform(0.42, 1.05)
        ry = rng.uniform(0.40, 0.92)
        rz = rng.uniform(0.34, 0.72)
        add_fractured_boulder(Vector((bx, by, bz + rz * 0.18)), (rx, ry, rz), seed=900 + i)

    m_b = bpy.data.meshes.new("River_Boulders")
    bm_boulders.normal_update()
    bm_boulders.to_mesh(m_b)
    bm_boulders.free()
    m_b.use_auto_smooth = True
    m_b.auto_smooth_angle = math.radians(38.0)
    obj_b = bpy.data.objects.new("River_Boulders", m_b)
    obj_b.data.materials.append(boulder_mat)
    col.objects.link(obj_b)

    m_f = bpy.data.meshes.new("River_FlowFoam")
    bm_foam.normal_update()
    bm_foam.to_mesh(m_f)
    bm_foam.free()
    obj_f = bpy.data.objects.new("River_FlowFoam", m_f)
    obj_f.data.materials.append(foam_mat)
    col.objects.link(obj_f)

    return obj_b, obj_f


def build_bank_reeds(reed_mat, col):
    """Places natural riverside grass/sedge tufts along both embankments."""
    rng = random.Random(606)
    bm = bmesh.new()
    for i in range(65):
        side = -1.0 if i % 2 == 0 else 1.0
        ry = rng.uniform(-11.2, 11.2)
        cx = float(river_center_x(ry))
        hw = float(river_half_width(ry))
        rx = cx + side * (hw * rng.uniform(1.08, 1.85))
        if abs(rx) > RIVER_SPAN_X * 0.48:
            continue
        rz = float(evaluate_terrain_height(np.array([rx]), np.array([ry]))[0])
        base = Vector((rx, ry, rz - 0.04))
        # 5 arching grass blades per tuft
        for b_i in range(5):
            ang = rng.uniform(0, math.tau)
            bh = rng.uniform(0.32, 0.72)
            bw = 0.038
            lean = rng.uniform(0.12, 0.28)
            dx, dy = math.cos(ang), math.sin(ang)
            px, py = -dy * bw, dx * bw
            v0 = bm.verts.new(base + Vector((-px, -py, 0.0)))
            v1 = bm.verts.new(base + Vector((px, py, 0.0)))
            v2 = bm.verts.new(base + Vector((dx * lean * 0.45 + px * 0.5, dy * lean * 0.45 + py * 0.5, bh * 0.55)))
            v3 = bm.verts.new(base + Vector((dx * lean * 0.45 - px * 0.5, dy * lean * 0.45 - py * 0.5, bh * 0.55)))
            vt = bm.verts.new(base + Vector((dx * lean, dy * lean, bh)))
            bm.faces.new((v0, v1, v2, v3))
            bm.faces.new((v3, v2, vt))

    mesh = bpy.data.meshes.new("River_BankReeds")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("River_BankReeds", mesh)
    obj.data.materials.append(reed_mat)
    col.objects.link(obj)
    return obj


# ==============================================================================
# 4. EXPORT GLB + CYCLES RAYTRACED SHOWCASE RENDER
# ==============================================================================
def setup_cycles_render(water_obj, cycles_water_mat):
    # Swap in physically refractive Cycles water shader for the raytraced showcase render
    water_obj.data.materials[0] = cycles_water_mat

    world = bpy.data.worlds.new("RiverWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    w_out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.72
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(26.0)  # Bright sunlit reflections sparkling on flowing ripples!
    sky.sun_rotation = math.radians(142.0)
    sky.air_density = 1.2
    sky.dust_density = 1.0
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

    # Hero downstream-looking upstream camera showing the full S-curve flow, riffles & rock wakes
    cam_data = bpy.data.cameras.new("RiverCam")
    cam_data.lens = 34.0
    cam_obj = bpy.data.objects.new("RiverCam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector((4.8, -14.8, 5.2))
    cam_obj.rotation_euler = (Vector((-0.3, 1.5, 0.5)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 14
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = RENDER_PATH
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = -1.55


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    generate_river_textures(size=1024)

    col = bpy.context.scene.collection
    m_bed = make_riverbed_material()
    m_water_glb = make_water_material(for_cycles=False)
    m_water_cycles = make_water_material(for_cycles=True)
    m_foam = make_foam_material()
    m_boulder = make_river_boulder_material()
    m_reed = make_reed_material()

    bed_obj = build_riverbed_mesh(m_bed, col)
    water_obj = build_water_surface_mesh(m_water_glb, col)
    boulder_obj, foam_obj = build_river_boulders_and_foam(m_boulder, m_foam, col)
    reed_obj = build_bank_reeds(m_reed, col)

    export_objs = [bed_obj, water_obj, boulder_obj, foam_obj, reed_obj]
    bpy.ops.object.select_all(action="DESELECT")
    for o in export_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = bed_obj

    glb_path = os.path.join(MODEL_DIR, "river_mountain_stream.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
    )
    print(f"[EXPORTED] river_mountain_stream.glb ({os.path.getsize(glb_path) / 1024.0:.1f} KB)")

    setup_cycles_render(water_obj, m_water_cycles)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"[SAVED] {BLEND_PATH}")

    bpy.ops.render.render(write_still=True)
    print(f"[RENDERED] {RENDER_PATH}")


if __name__ == "__main__":
    main()
