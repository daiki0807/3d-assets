import bpy
import bmesh
import math
import os
import random
import numpy as np
from PIL import Image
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
RIVER_SPAN_X = 16.0
SLOPE_DROP = 0.92


def river_center_x(y):
    """Natural winding mountain gorge S-curve centerline along Y in [-12, +12]."""
    return 1.75 * np.sin(y * 0.23 + 0.35) + 0.48 * np.cos(y * 0.46 - 0.5)


def river_half_width(y):
    """Variable mountain stream width (2.4m to 3.4m half-width => 4.8m to 6.8m wide)."""
    return 2.75 + 0.42 * np.sin(y * 0.31 + 1.1) + 0.24 * np.cos(y * 0.68)


def water_surface_z(y):
    """Downstream elevation profile with 2 natural rocky rapids drops."""
    t = (y + RIVER_LEN * 0.5) / RIVER_LEN
    base = t * SLOPE_DROP
    riffle1 = 0.16 / (1.0 + np.exp(-(y - 3.6) * 1.5))
    riffle2 = 0.14 / (1.0 + np.exp(-(y + 4.0) * 1.5))
    return 0.24 + base + riffle1 + riffle2


# ==============================================================================
# 1. HIGH-DETAIL 1024px PHOTOREALISTIC RIVERBED, GORGE BANKS, WATER & FOAM MAPS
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


def tileable_fbm(u, v, fx=8, fy=8, octaves=6, seed=42):
    val = np.zeros_like(u, dtype=np.float64)
    amp = 0.5
    cx, cy = fx, fy
    for o in range(octaves):
        val += value_noise_2d(u * cx, v * cy, cx, cy, seed + o * 31) * amp
        cx *= 2
        cy *= 2
        amp *= 0.5
    return val


def voronoi_pebbles(u, v, cx=48, cy=72, seed=99):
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


def height_to_normal_rgb(h, strength=10.0):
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
    """Evaluates rugged Japanese mountain gorge riverbed & rocky mossy banks."""
    cx = river_center_x(y)
    hw = river_half_width(y)
    wz = water_surface_z(y)
    dist = np.abs(x - cx)
    u_norm = dist / hw

    channel_depth = 0.78 * np.exp(-((u_norm * 1.12) ** 2.4))
    bank_t = np.clip((u_norm - 0.86) / 1.55, 0.0, 1.0)
    bank_rise = (bank_t * bank_t * (3.0 - 2.0 * bank_t)) * 1.95

    u_tex = (x / RIVER_SPAN_X + 0.5) % 1.0
    v_tex = (y / RIVER_LEN + 0.5) % 1.0
    macro = (tileable_fbm(u_tex, v_tex, fx=4, fy=6, octaves=5, seed=55) - 0.5) * 0.65
    crags = (tileable_fbm(u_tex, v_tex, fx=14, fy=20, octaves=4, seed=73) - 0.5) * 0.22

    bank_rough_scale = np.clip(u_norm - 0.35, 0.16, 1.0)
    return wz - channel_depth + bank_rise + (macro + crags) * bank_rough_scale


def generate_river_textures(size=1024):
    # ------------------------------------------------------------------
    # A. 1024px PHOTOREALISTIC GORGE RIVERBED & FOREST FLOOR PBR
    #    Dark wet river gravel -> jagged bank rock -> damp loam/leaf litter -> dark forest moss
    # ------------------------------------------------------------------
    xs = np.linspace(-RIVER_SPAN_X * 0.5, RIVER_SPAN_X * 0.5, size, dtype=np.float64)
    ys = np.linspace(RIVER_LEN * 0.5, -RIVER_LEN * 0.5, size, dtype=np.float64)
    xx, yy = np.meshgrid(xs, ys)

    z_terr = evaluate_terrain_height(xx, yy)
    z_wat = water_surface_z(yy)
    depth = z_wat - z_terr
    above = -depth

    # Compute real terrain slope to expose dark rock on steep bank cuts!
    dz_dy, dz_dx = np.gradient(z_terr, RIVER_LEN / size, RIVER_SPAN_X / size)
    slope = np.sqrt(dz_dx * dz_dx + dz_dy * dz_dy)

    uu = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float64)
    vv = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float64)
    u_g, v_g = np.meshgrid(uu, vv)

    # Multi-scale river cobbles + finer gravel
    f1_big, edge_big, cid_big = voronoi_pebbles(u_g, v_g, cx=38, cy=58, seed=101)
    f1_sm, edge_sm, cid_sm = voronoi_pebbles(u_g, v_g, cx=76, cy=116, seed=109)
    pebble_h = np.clip(1.0 - f1_big * 1.4, 0.0, 1.0) * np.clip(edge_big * 7.0, 0.0, 1.0) * 0.65 + \
               np.clip(1.0 - f1_sm * 1.4, 0.0, 1.0) * np.clip(edge_sm * 7.0, 0.0, 1.0) * 0.35

    f_soil = tileable_fbm(u_g, v_g, fx=8, fy=12, octaves=6, seed=111)
    f_moss = tileable_fbm(u_g, v_g, fx=12, fy=18, octaves=5, seed=121)
    f_leaves = tileable_fbm(u_g, v_g, fx=28, fy=42, octaves=4, seed=127)
    grit = value_noise_2d(u_g * 256, v_g * 256, 256, 256, seed=131)

    # 1. Dark wet riverbed stones & silt (deep slate, brown-grey, dark olive algae)
    stone_var = cid_big * 0.65 + cid_sm * 0.35
    peb_r = (26.0 + stone_var * 42.0 + f_soil * 16.0 + (grit - 0.5) * 14.0) * (0.58 + 0.42 * pebble_h)
    peb_g = (28.0 + stone_var * 40.0 + f_soil * 16.0 + (grit - 0.5) * 14.0) * (0.58 + 0.42 * pebble_h)
    peb_b = (28.0 + stone_var * 36.0 + f_soil * 14.0 + (grit - 0.5) * 12.0) * (0.58 + 0.42 * pebble_h)

    deep_t = np.clip(depth / 0.72, 0.0, 1.0)
    bed_r = peb_r * (1.0 - deep_t * 0.55) + 10.0 * (deep_t * 0.55)
    bed_g = peb_g * (1.0 - deep_t * 0.48) + 20.0 * (deep_t * 0.48)
    bed_b = peb_b * (1.0 - deep_t * 0.50) + 18.0 * (deep_t * 0.50)

    # 2. Exposed damp gorge bank rock & dark forest earth (rich umber/charcoal, fallen brown leaves)
    leaf_fleck = np.clip((f_leaves - 0.56) * 3.8, 0.0, 1.0)
    earth_r = 34.0 + f_soil * 28.0 + leaf_fleck * 34.0 + (grit - 0.5) * 18.0
    earth_g = 28.0 + f_soil * 22.0 + leaf_fleck * 20.0 + (grit - 0.5) * 14.0
    earth_b = 21.0 + f_soil * 14.0 + leaf_fleck * 8.0 + (grit - 0.5) * 10.0

    # 3. Deep shaded Japanese forest moss & dark pine-needle bank ground (NEVER bright pastel green!)
    forest_r = 18.0 + f_moss * 20.0 + leaf_fleck * 26.0 + (grit - 0.5) * 12.0
    forest_g = 32.0 + f_moss * 28.0 + leaf_fleck * 14.0 + (grit - 0.5) * 14.0
    forest_b = 14.0 + f_moss * 11.0 + leaf_fleck * 5.0 + (grit - 0.5) * 6.0

    t_earth = np.clip((above - 0.10 + (f_soil - 0.5) * 0.25) / 0.34, 0.0, 1.0)
    # Steep bank walls stay rocky/earthy instead of turning green!
    slope_keep_earth = np.clip((slope - 0.38) / 0.35, 0.0, 1.0)
    t_forest = np.clip((above - 0.45 + (f_moss - 0.5) * 0.40) / 0.55, 0.0, 1.0) * (1.0 - slope_keep_earth * 0.85)

    r = bed_r * (1.0 - t_earth) + earth_r * t_earth
    g = bed_g * (1.0 - t_earth) + earth_g * t_earth
    b = bed_b * (1.0 - t_earth) + earth_b * t_earth

    r = r * (1.0 - t_forest) + forest_r * t_forest
    g = g * (1.0 - t_forest) + forest_g * t_forest
    b = b * (1.0 - t_forest) + forest_b * t_forest

    # Strong wet shoreline darkening & glossy wet sheen band (-0.05m to +0.34m above water)
    wet_mask = np.clip((0.32 - above) / 0.26, 0.0, 1.0)
    r *= (1.0 - wet_mask * 0.42)
    g *= (1.0 - wet_mask * 0.40)
    b *= (1.0 - wet_mask * 0.38)

    rough_bed = (0.16 + f_soil * 0.10) * wet_mask + (0.86 + f_moss * 0.09) * (1.0 - wet_mask)
    height_bed = pebble_h * (1.0 - t_forest * 0.92) * 0.55 + f_soil * 0.22 + leaf_fleck * 0.10 + grit * 0.12

    Image.fromarray(np.stack([r, g, b], axis=-1).clip(0, 255).astype(np.uint8), "RGB").save(os.path.join(TEX_DIR, "riverbed_albedo.png"))
    Image.fromarray((rough_bed * 255.0).clip(25, 250).astype(np.uint8), "L").save(os.path.join(TEX_DIR, "riverbed_roughness.png"))
    Image.fromarray(height_to_normal_rgb(height_bed, strength=10.5), "RGB").save(os.path.join(TEX_DIR, "riverbed_normal.png"))

    # ------------------------------------------------------------------
    # B. 512px CRISP DIRECTIONAL WATER RIPPLE NORMAL & DEEP EMERALD FLOW ALBEDO
    # ------------------------------------------------------------------
    ws = 512
    wu_1 = np.linspace(0.0, 1.0, ws, endpoint=False, dtype=np.float64)
    wu, wv = np.meshgrid(wu_1, wu_1)
    w_flow1 = tileable_fbm(wu, wv, fx=14, fy=4, octaves=6, seed=301)
    w_flow2 = tileable_fbm((wu + 0.37) % 1.0, (wv + 0.19) % 1.0, fx=28, fy=10, octaves=5, seed=313)
    w_micro = value_noise_2d(wu * 96, wv * 48, 96, 48, seed=331)
    chevron = np.sin((wu * 10.0 + wv * 4.0 + w_flow1 * 1.6) * math.tau) * 0.14 + \
              np.sin((-wu * 10.0 + wv * 4.0 + w_flow2 * 1.6) * math.tau) * 0.14
    water_h = w_flow1 * 0.50 + w_flow2 * 0.28 + chevron * 0.14 + w_micro * 0.08
    Image.fromarray(height_to_normal_rgb(water_h, strength=13.5), "RGB").save(os.path.join(TEX_DIR, "water_flow_normal.png"))

    # Realistic deep clear mountain-gorge water (subtle dark emerald-teal + fine bright current glints)
    streak = np.clip((w_flow1 * 0.6 + w_flow2 * 0.4 - 0.58) * 4.2, 0.0, 1.0)
    wr = 18.0 + streak * 155.0
    wg = 46.0 + streak * 145.0
    wb = 48.0 + streak * 145.0
    wa = (0.44 + streak * 0.38) * 255.0
    Image.fromarray(np.stack([wr, wg, wb, wa], axis=-1).clip(0, 255).astype(np.uint8), "RGBA").save(os.path.join(TEX_DIR, "water_flow_albedo.png"))

    # ------------------------------------------------------------------
    # C. 512px LACE-LIKE FROTHY WHITEWATER SPRAY & BUBBLE FOAM (NOT SOLID WHITE PAINT!)
    # ------------------------------------------------------------------
    fm1 = tileable_fbm(wu, wv, fx=12, fy=3, octaves=6, seed=401)
    fm2 = tileable_fbm(wu, wv, fx=32, fy=10, octaves=5, seed=419)
    # Fine lace-like cellular web & tiny spray droplets so water shows THROUGH the foam!
    f_b, edge_b, _ = voronoi_pebbles(wu, wv, cx=26, cy=10, seed=439)
    lace = np.clip(1.0 - edge_b * 5.2, 0.0, 1.0)
    bubbles = value_noise_2d(wu * 128, wv * 64, 128, 64, seed=433)
    edge_fade = np.sin(wu * math.pi) ** 1.15

    # Wispy frothy filaments rather than thick solid white sheet
    raw_foam = fm1 * 0.50 + fm2 * 0.30 + lace * 0.25 + bubbles * 0.12
    foam_density = np.clip((raw_foam - 0.56) * 3.4, 0.0, 1.0) * edge_fade
    fr = np.full_like(wu, 232.0)
    fg = np.full_like(wu, 240.0)
    fb = np.full_like(wu, 244.0)
    fa = (foam_density * 185.0).clip(0, 255)
    Image.fromarray(np.stack([fr, fg, fb, fa], axis=-1).astype(np.uint8), "RGBA").save(os.path.join(TEX_DIR, "water_foam_rgba.png"))

    # ------------------------------------------------------------------
    # D. 256px REALISTIC DARK WET RIVER BOULDER TEXTURE (dark charcoal wet slate + subtle crevice moss)
    # ------------------------------------------------------------------
    bs = 512
    bu1 = np.linspace(0.0, 1.0, bs, endpoint=False, dtype=np.float64)
    bu, bv = np.meshgrid(bu1, bu1)
    bf1 = tileable_fbm(bu, bv, fx=6, fy=6, octaves=6, seed=501)
    bf2 = tileable_fbm(bu, bv, fx=24, fy=24, octaves=4, seed=511)
    bgrit = value_noise_2d(bu * 256, bv * 256, 256, 256, seed=521)
    # Subtle dark olive moss ONLY on very top crown (bv < 0.24) + wet glossy dark base (bv > 0.55)
    moss_m = np.clip(((0.24 - bv) * 3.2 + (bf1 - 0.52) * 1.8), 0.0, 1.0)
    wet_b = np.clip((bv - 0.50) * 3.0, 0.0, 1.0)

    sr = (38.0 + bf1 * 28.0 + bf2 * 14.0 + (bgrit - 0.5) * 16.0) * (1.0 - wet_b * 0.45)
    sg = (40.0 + bf1 * 28.0 + bf2 * 14.0 + (bgrit - 0.5) * 16.0) * (1.0 - wet_b * 0.44)
    sb = (43.0 + bf1 * 29.0 + bf2 * 15.0 + (bgrit - 0.5) * 16.0) * (1.0 - wet_b * 0.42)

    mr = 20.0 + bf1 * 14.0 + bgrit * 10.0
    mg = 34.0 + bf1 * 20.0 + bgrit * 12.0
    mb = 14.0 + bf1 * 8.0 + bgrit * 5.0

    br = sr * (1.0 - moss_m * 0.78) + mr * (moss_m * 0.78)
    bg = sg * (1.0 - moss_m * 0.78) + mg * (moss_m * 0.78)
    bb = sb * (1.0 - moss_m * 0.78) + mb * (moss_m * 0.78)
    # Very wet dark base (roughness ~0.18), damp satin mid (~0.58), matte moss top (~0.94)
    brough = (0.58 + bf2 * 0.16) * (1.0 - wet_b) + 0.18 * wet_b
    brough = brough * (1.0 - moss_m) + 0.94 * moss_m
    bheight = bf1 * 0.42 + bf2 * 0.28 + bgrit * 0.16 + moss_m * 0.14

    Image.fromarray(np.stack([br, bg, bb], axis=-1).clip(0, 255).astype(np.uint8), "RGB").save(os.path.join(TEX_DIR, "gorge_boulder_albedo.png"))
    Image.fromarray((brough * 255.0).clip(20, 250).astype(np.uint8), "L").save(os.path.join(TEX_DIR, "gorge_boulder_roughness.png"))
    Image.fromarray(height_to_normal_rgb(bheight, strength=11.0), "RGB").save(os.path.join(TEX_DIR, "gorge_boulder_normal.png"))

    print("[TEX] Generated photorealistic 1024px gorge riverbed + water + lace foam + wet boulder PBR maps")


# ==============================================================================
# 2. BLENDER 4.0 MATERIALS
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
    nm.inputs["Strength"].default_value = 1.65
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
    bsdf.inputs["Roughness"].default_value = 0.02
    bsdf.inputs["IOR"].default_value = 1.333
    if for_cycles and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.94
        bsdf.inputs["Base Color"].default_value = (0.14, 0.34, 0.34, 1.0)
    else:
        ta = nodes.new("ShaderNodeTexImage")
        ta.image = load_img(os.path.join(TEX_DIR, "water_flow_albedo.png"), "sRGB")
        links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
        links.new(ta.outputs["Alpha"], bsdf.inputs["Alpha"])

    tn = nodes.new("ShaderNodeTexImage")
    tn.image = load_img(os.path.join(TEX_DIR, "water_flow_normal.png"), "Non-Color")
    nm = nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 1.85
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
    bsdf.inputs["Roughness"].default_value = 0.42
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
    ta.image = load_img(os.path.join(TEX_DIR, "gorge_boulder_albedo.png"), "sRGB")
    links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])

    tr = nodes.new("ShaderNodeTexImage")
    tr.image = load_img(os.path.join(TEX_DIR, "gorge_boulder_roughness.png"), "Non-Color")
    links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])

    tn = nodes.new("ShaderNodeTexImage")
    tn.image = load_img(os.path.join(TEX_DIR, "gorge_boulder_normal.png"), "Non-Color")
    nm = nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 1.65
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
    # Deep dark forest sedge green (NOT pale lime!)
    bsdf.inputs["Base Color"].default_value = (0.048, 0.11, 0.032, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.78
    return mat


# ==============================================================================
# 3. BUILD GORGE RIVERBED, FLOW-UV WATER SURFACE, LACE FOAM, FRACTURED BOULDERS & REEDS
# ==============================================================================
def build_riverbed_mesh(mat, col, nx=140, ny=180):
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


def build_water_surface_mesh(mat, col, nu=44, nv=160):
    """Flow-aligned S-curve water surface with realistic directional current wave ripples."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    ys = np.linspace(RIVER_LEN * 0.5, -RIVER_LEN * 0.5, nv, dtype=np.float64)
    us = np.linspace(-1.0, 1.0, nu, dtype=np.float64)

    grid = []
    for iv in range(nv):
        y = float(ys[iv])
        cx = float(river_center_x(y))
        hw = float(river_half_width(y)) * 1.18
        wz = float(water_surface_z(y))
        row = []
        for iu in range(nu):
            x = cx + float(us[iu]) * hw
            # Natural current wavelets + choppier ripples over riffles
            wave = 0.022 * math.sin(y * 3.1 + x * 1.8) + 0.014 * math.cos(y * 6.4 - x * 3.2)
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
            u0 = iu / (nu - 1) * 1.6
            u1 = (iu + 1) / (nu - 1) * 1.6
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
    """Places 42 rugged fractured gorge boulders (banks + mid-stream + submerged cobbles) & wispy whitewater wakes."""
    rng = random.Random(707)
    bm_boulders = bmesh.new()
    bm_foam = bmesh.new()
    uv_f = bm_foam.loops.layers.uv.verify()

    def add_fractured_boulder(center, radii, seed):
        r_loc = random.Random(seed)
        bm_tmp = bmesh.new()
        bmesh.ops.create_icosphere(bm_tmp, subdivisions=2, radius=1.25)
        for _ in range(18):
            n = Vector((r_loc.gauss(0, 1), r_loc.gauss(0, 1), r_loc.gauss(0.15, 0.85))).normalized()
            d = r_loc.uniform(0.55, 0.96)
            res = bmesh.ops.bisect_plane(bm_tmp, geom=bm_tmp.verts[:] + bm_tmp.edges[:] + bm_tmp.faces[:], plane_co=n * d, plane_no=n, clear_outer=True)
            ce = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if ce:
                bmesh.ops.holes_fill(bm_tmp, edges=ce)
        bmesh.ops.subdivide_edges(bm_tmp, edges=bm_tmp.edges[:], cuts=2, use_grid_fill=True)
        rot = Euler((r_loc.uniform(-0.22, 0.22), r_loc.uniform(-0.22, 0.22), r_loc.uniform(0, math.tau))).to_matrix()
        rx, ry, rz = radii
        for v in bm_tmp.verts:
            p = v.co
            crag = 1.0 + 0.11 * math.sin(p.x * 5.2 + seed) * math.cos(p.y * 4.8 - p.z * 4.2) + 0.05 * math.sin(p.z * 9.5 + p.x * 7.0)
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
        rows = []
        for i in range(segs + 1):
            t = i / segs
            y = start_y - t * length
            drift = float(river_center_x(y) - river_center_x(start_y)) * 0.65
            cx = start_x + drift
            env = math.sin(t * math.pi) ** 0.85
            w = width * (0.18 + 0.88 * env)
            z_off = 0.026 * env - 0.015 * (1.0 - env)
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

    # 1. 9 hero mid-stream boulders with wispy frothy downstream wakes
    mid_stream_ys = [9.2, 6.2, 3.8, 1.4, -1.2, -3.9, -6.2, -8.4, -10.2]
    for i, by in enumerate(mid_stream_ys):
        cx = float(river_center_x(by))
        hw = float(river_half_width(by))
        offset = rng.uniform(-0.56, 0.56) * hw
        bx = cx + offset
        wz = float(water_surface_z(by))
        rx = rng.uniform(0.48, 0.92)
        ry = rng.uniform(0.44, 0.84)
        rz = rng.uniform(0.36, 0.66)
        add_fractured_boulder(Vector((bx, by, wz - 0.16)), (rx, ry, rz), seed=800 + i)
        add_foam_wake_ribbon(bx, by + ry * 0.28, width=rx * 1.65, length=rng.uniform(2.4, 3.9))

    # 2. 2 subtle riffle rapids foam bands across elevation drops
    for ry_drop in (3.9, -3.9):
        cx = float(river_center_x(ry_drop))
        hw = float(river_half_width(ry_drop))
        add_foam_wake_ribbon(cx, ry_drop + 0.35, width=hw * 1.45, length=3.2)

    # 3. 34 dense rugged gorge bank boulders lining BOTH shorelines & rocky cutbanks
    for i in range(34):
        side = -1.0 if i % 2 == 0 else 1.0
        by = -11.4 + (i / 33.0) * 22.8 + rng.uniform(-0.35, 0.35)
        cx = float(river_center_x(by))
        hw = float(river_half_width(by))
        bx = cx + side * (hw * rng.uniform(0.84, 1.42))
        bz = float(evaluate_terrain_height(np.array([bx]), np.array([by]))[0])
        rx = rng.uniform(0.45, 1.25)
        ry = rng.uniform(0.42, 1.12)
        rz = rng.uniform(0.35, 0.88)
        add_fractured_boulder(Vector((bx, by, bz + rz * 0.14)), (rx, ry, rz), seed=900 + i)

    m_b = bpy.data.meshes.new("River_Boulders")
    bm_boulders.normal_update()
    bm_boulders.to_mesh(m_b)
    bm_boulders.free()
    m_b.use_auto_smooth = True
    m_b.auto_smooth_angle = math.radians(36.0)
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
    """Dense natural dark-green arching riverside sedge clumps tucked around bank boulders."""
    rng = random.Random(606)
    bm = bmesh.new()
    for i in range(95):
        side = -1.0 if i % 2 == 0 else 1.0
        ry = rng.uniform(-11.4, 11.4)
        cx = float(river_center_x(ry))
        hw = float(river_half_width(ry))
        rx = cx + side * (hw * rng.uniform(1.02, 1.95))
        if abs(rx) > RIVER_SPAN_X * 0.48:
            continue
        rz = float(evaluate_terrain_height(np.array([rx]), np.array([ry]))[0])
        base = Vector((rx, ry, rz - 0.05))
        # 8 fine arching dark sedge blades per natural clump
        for _ in range(8):
            ang = rng.uniform(0, math.tau)
            bh = rng.uniform(0.28, 0.72)
            bw = 0.024
            lean = rng.uniform(0.18, 0.42)
            dx, dy = math.cos(ang), math.sin(ang)
            px, py = -dy * bw, dx * bw
            v0 = bm.verts.new(base + Vector((-px, -py, 0.0)))
            v1 = bm.verts.new(base + Vector((px, py, 0.0)))
            v2 = bm.verts.new(base + Vector((dx * lean * 0.45 + px * 0.5, dy * lean * 0.45 + py * 0.5, bh * 0.62)))
            v3 = bm.verts.new(base + Vector((dx * lean * 0.45 - px * 0.5, dy * lean * 0.45 - py * 0.5, bh * 0.62)))
            vt = bm.verts.new(base + Vector((dx * lean, dy * lean, bh * 0.88)))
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
# 4. EXPORT GLB + CINEMATIC EYE-LEVEL CYCLES SHOWCASE RENDER
# ==============================================================================
def setup_cycles_render(water_obj, cycles_water_mat):
    water_obj.data.materials[0] = cycles_water_mat

    world = bpy.data.worlds.new("RiverWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    w_out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.68
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(17.5)  # Low cinematic afternoon sun catching specular water glints!
    sky.sun_rotation = math.radians(118.0)
    sky.air_density = 1.4
    sky.dust_density = 1.2
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

    # Low human-scale cinematic camera angle looking upstream along the rocky gorge!
    cam_data = bpy.data.cameras.new("RiverCam")
    cam_data.lens = 40.0
    cam_obj = bpy.data.objects.new("RiverCam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector((3.2, -13.2, 2.95))
    cam_obj.rotation_euler = (Vector((-0.3, 2.8, 0.72)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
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
    scene.cycles.transparent_max_bounces = 16
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = RENDER_PATH
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = -1.92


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
