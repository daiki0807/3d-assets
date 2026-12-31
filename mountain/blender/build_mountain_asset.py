import bpy
import bmesh
import math
import os
import random
import numpy as np
from PIL import Image, ImageFilter
from mathutils import Vector, Euler

OUT_DIR = "/home/antigravity/city-building-assets/mountain"
MODEL_DIR = os.path.join(OUT_DIR, "models")
TEX_DIR = os.path.join(OUT_DIR, "blender", "textures")
NATURE_TEX_DIR = "/home/antigravity/city-building-assets/nature/blender/textures"
BLEND_PATH = os.path.join(OUT_DIR, "blender", "mountain_assets_pack.blend")
RENDER_PATH = os.path.join(OUT_DIR, "blender", "mountain_cycles_showcase.png")

os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)


# ==============================================================================
# 1. DETERMINISTIC 2D VALUE / RIDGED MULTIFRACTAL NOISE (NumPy vectorized)
# ==============================================================================
def hash2d(ix, iy, seed=42):
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0x00FFFFFF) / float(0x01000000)


def value_noise_2d(x, y, seed=42):
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    uy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)

    a = hash2d(ix, iy, seed)
    b = hash2d(ix + 1, iy, seed)
    c = hash2d(ix, iy + 1, seed)
    d = hash2d(ix + 1, iy + 1, seed)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def ridged_fbm(x, y, octaves=7, seed=42):
    val = np.zeros_like(x, dtype=np.float64)
    amp = 0.56
    freq = 1.0
    weight = np.ones_like(x, dtype=np.float64)
    for o in range(octaves):
        n = value_noise_2d(x * freq, y * freq, seed + o * 31)
        r = 1.0 - np.abs(n * 2.0 - 1.0)
        r = r * r * weight
        weight = np.clip(r * 2.1, 0.2, 1.0)
        val += r * amp
        freq *= 2.12
        amp *= 0.48
    return val


def fbm(x, y, octaves=5, seed=99):
    val = np.zeros_like(x, dtype=np.float64)
    amp = 0.5
    freq = 1.0
    for o in range(octaves):
        val += value_noise_2d(x * freq, y * freq, seed + o * 17) * amp
        freq *= 2.05
        amp *= 0.5
    return val


def evaluate_mountain_height(u, v):
    """
    Evaluates a dramatic eroded Japanese Northern Alps massif (in meters) over u, v in [-1, 1].
    - Sweeping foothills + sharp arête ridges + carved glacial gullies + main peak & 2 sub-peaks.
    - Smoothly tapers to y = 0.0 at r >= 0.96 so it sits seamlessly on any terrain.
    """
    r = np.sqrt(u * u + v * v)
    mask = np.clip((0.97 - r) / 0.97, 0.0, 1.0)
    mask = mask * mask * (3.0 - 2.0 * mask)

    # Broad mountain massif with main summit + West/East dramatic sub-peaks + sweeping front spur
    p_main = np.exp(-(((u - 0.03) / 0.46) ** 2 + ((v - 0.04) / 0.44) ** 2)) * 18.8
    p_west = np.exp(-(((u + 0.40) / 0.34) ** 2 + ((v + 0.12) / 0.34) ** 2)) * 11.4
    p_east = np.exp(-(((u - 0.38) / 0.36) ** 2 + ((v - 0.20) / 0.32) ** 2)) * 12.6
    p_front = np.exp(-(((u + 0.06) / 0.58) ** 2 + ((v + 0.36) / 0.36) ** 2)) * 6.4
    p_apron = np.exp(-((r / 0.78) ** 2)) * 2.8

    base_mass = p_main + p_west + p_east + p_front + p_apron

    # Domain-warped ridged multifractal for sharp craggy arêtes & deep erosion gullies
    wx = u * 2.6 + (fbm(u * 2.2 + 3.1, v * 2.2 - 1.7, octaves=3, seed=11) - 0.5) * 0.72
    wy = v * 2.6 + (fbm(u * 2.2 - 2.3, v * 2.2 + 4.2, octaves=3, seed=23) - 0.5) * 0.72
    ridges = ridged_fbm(wx, wy, octaves=7, seed=77)
    fine_crags = (ridged_fbm(u * 6.8, v * 6.8, octaves=4, seed=191) - 0.35) * 1.45

    h = (base_mass * (0.58 + 0.68 * ridges) + fine_crags * np.clip(base_mass / 5.5, 0.0, 1.0)) * mask
    return np.maximum(0.0, h)


# ==============================================================================
# 2. GENERATE 1024x1024 GEOLOGICAL PBR MAPS (ALBEDO + ROUGHNESS + NORMAL)
#    Note: NO flipud! PIL row 0 = top of image = Blender UV v=1 (matches iy=0).
# ==============================================================================
def generate_mountain_pbr_maps(size=1024, span_m=60.0):
    lin = np.linspace(-1.0, 1.0, size, dtype=np.float64)
    uu, vv = np.meshgrid(lin, lin)
    h = evaluate_mountain_height(uu, vv)

    step_m = span_m / (size - 1)
    dh_dy, dh_dx = np.gradient(h, step_m)
    slope = np.sqrt(dh_dx * dh_dx + dh_dy * dh_dy)

    # Multi-scale geological strata, fractures, and moss patterns
    strata = np.sin(h * 3.1 + fbm(uu * 9.0, vv * 9.0, 4, seed=201) * 5.2) * 0.5 + 0.5
    fractures = ridged_fbm(uu * 14.0, vv * 14.0, octaves=4, seed=313)
    micro = fbm(uu * 28.0, vv * 28.0, 4, seed=303)
    moss_n = fbm(uu * 11.0 + 5.2, vv * 11.0 - 3.4, 4, seed=405)
    autumn_n = fbm(uu * 16.0 - 2.1, vv * 16.0 + 4.3, 3, seed=509)

    # 1. Deep Japanese cedar-forest floor (rich dark mossy green & damp loam)
    forest_r = 22.0 + moss_n * 22.0 + micro * 10.0
    forest_g = 42.0 + moss_n * 30.0 + micro * 12.0
    forest_b = 18.0 + moss_n * 12.0 + micro * 6.0

    # 2. Subalpine shrub & autumn-touched heather belt
    meadow_r = 52.0 + moss_n * 30.0 + autumn_n * 24.0
    meadow_g = 62.0 + moss_n * 28.0 + autumn_n * 8.0
    meadow_b = 26.0 + moss_n * 12.0

    # 3. Dark stratified volcanic granite / basalt cliff rock
    rock_r = 38.0 + strata * 26.0 + fractures * 20.0 + micro * 14.0
    rock_g = 40.0 + strata * 25.0 + fractures * 19.0 + micro * 14.0
    rock_b = 45.0 + strata * 24.0 + fractures * 18.0 + micro * 15.0

    # 4. Crisp alpine snow (bright sunlit white with cool shadow tint)
    snow_r = 232.0 + micro * 18.0
    snow_g = 238.0 + micro * 15.0
    snow_b = 248.0 + micro * 7.0

    # Layer 1: Foothill forest -> Subalpine meadow (4.5m -> 10.5m)
    t_meadow = np.clip((h - 4.2) / 6.2, 0.0, 1.0)
    r = forest_r * (1.0 - t_meadow) + meadow_r * t_meadow
    g = forest_g * (1.0 - t_meadow) + meadow_g * t_meadow
    b = forest_b * (1.0 - t_meadow) + meadow_b * t_meadow
    rough = np.full_like(h, 238.0)

    # Layer 2: Exposed stratified dark rock on cliffs (slope > 0.50) OR above timberline (h > 9.5m)
    rock_slope = np.clip((slope - 0.48) / 0.36, 0.0, 1.0)
    rock_alt = np.clip((h - 9.2 + (moss_n - 0.5) * 3.0) / 3.8, 0.0, 1.0)
    t_rock = np.clip(np.maximum(rock_slope, rock_alt), 0.0, 1.0)
    r = r * (1.0 - t_rock) + rock_r * t_rock
    g = g * (1.0 - t_rock) + rock_g * t_rock
    b = b * (1.0 - t_rock) + rock_b * t_rock
    rough = rough * (1.0 - t_rock) + (188.0 + micro * 38.0) * t_rock

    # Layer 3: Alpine snow cap (accumulates above ~11.8m on ridges & couloirs, slides off sheer cliffs > 1.25)
    # Also collects slightly lower in concave gullies (cavity snow streaks!)
    h_img = Image.fromarray(np.clip(h / 28.0 * 255.0, 0, 255).astype(np.uint8), "L")
    h_blur = np.asarray(h_img.filter(ImageFilter.GaussianBlur(radius=9)), dtype=np.float64) / 255.0 * 28.0
    gully_depth = np.clip(h_blur - h, 0.0, 4.0)  # positive inside gullies

    snow_alt = np.clip((h + gully_depth * 0.85 - 12.0 + (moss_n - 0.5) * 2.8) / 3.6, 0.0, 1.0)
    # High summit ridges retain wind-packed snow even on steeper faces
    high_bonus = np.clip((h - 17.5) / 8.0, 0.0, 0.55)
    snow_slope_keep = np.clip((1.32 + high_bonus - slope) / 0.48, 0.0, 1.0)
    t_snow = np.clip(snow_alt * snow_slope_keep, 0.0, 1.0)
    r = r * (1.0 - t_snow) + snow_r * t_snow
    g = g * (1.0 - t_snow) + snow_g * t_snow
    b = b * (1.0 - t_snow) + snow_b * t_snow
    rough = rough * (1.0 - t_snow) + (90.0 + micro * 28.0) * t_snow

    # Strong cavity AO darkening in deep valleys & rock crevices (less on snow)
    cavity = np.clip((h - h_blur) * 0.28 + 0.90, 0.56, 1.08)
    cavity = cavity * (1.0 - 0.55 * t_snow) + 1.0 * (0.55 * t_snow)
    r = np.clip(r * cavity, 0, 255).astype(np.uint8)
    g = np.clip(g * cavity, 0, 255).astype(np.uint8)
    b = np.clip(b * cavity, 0, 255).astype(np.uint8)

    albedo_rgb = np.stack([r, g, b], axis=-1)
    rough_u8 = np.clip(rough, 45, 250).astype(np.uint8)

    # Crisp high-frequency geological Normal Map (strata + fractures + micro grain)
    detail_h = (strata * 0.42 + fractures * 0.36 + micro * 0.22) * (0.30 + 0.70 * t_rock) * (1.0 - 0.65 * t_snow)
    dy_d, dx_d = np.gradient(detail_h * 2.2)
    nx = -dx_d * 3.2
    ny = dy_d * 3.2
    nz = np.ones_like(nx)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    norm_rgb = np.stack([
        (nx * inv * 0.5 + 0.5) * 255.0,
        (ny * inv * 0.5 + 0.5) * 255.0,
        (nz * inv * 0.5 + 0.5) * 255.0,
    ], axis=-1).clip(0, 255).astype(np.uint8)

    Image.fromarray(albedo_rgb, "RGB").save(os.path.join(TEX_DIR, "mountain_albedo.png"))
    Image.fromarray(rough_u8, "L").save(os.path.join(TEX_DIR, "mountain_roughness.png"))
    Image.fromarray(norm_rgb, "RGB").save(os.path.join(TEX_DIR, "mountain_normal.png"))
    print(f"[TEX] Generated 1024x1024 mountain PBR maps (max peak height = {h.max():.2f} m)")


# ==============================================================================
# 3. BLENDER 4.0 MOUNTAIN MASSIF + DENSE FOOTHILL FOREST + SCREE BOULDERS
# ==============================================================================
def load_img(path, colorspace="sRGB"):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def make_mountain_material():
    mat = bpy.data.materials.new("Mat_Mountain_Terrain")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (540, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    ta = nodes.new("ShaderNodeTexImage")
    ta.location = (-260, 220)
    ta.image = load_img(os.path.join(TEX_DIR, "mountain_albedo.png"), "sRGB")
    links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])

    tr = nodes.new("ShaderNodeTexImage")
    tr.location = (-260, -10)
    tr.image = load_img(os.path.join(TEX_DIR, "mountain_roughness.png"), "Non-Color")
    links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])

    tn = nodes.new("ShaderNodeTexImage")
    tn.location = (-360, -280)
    tn.image = load_img(os.path.join(TEX_DIR, "mountain_normal.png"), "Non-Color")
    nm = nodes.new("ShaderNodeNormalMap")
    nm.location = (-60, -280)
    nm.inputs["Strength"].default_value = 1.65
    links.new(tn.outputs["Color"], nm.inputs["Color"])
    links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_pine_and_rock_materials():
    bark_mat = bpy.data.materials.new("Mat_Alpine_Bark")
    bark_mat.use_nodes = True
    nt = bark_mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.92
    ta = nt.nodes.new("ShaderNodeTexImage")
    ta.image = load_img(os.path.join(NATURE_TEX_DIR, "bark_cedar_albedo.png"), "sRGB")
    nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])

    leaf_mat = bpy.data.materials.new("Mat_Alpine_Needles")
    leaf_mat.use_nodes = True
    leaf_mat.blend_method = "CLIP"
    leaf_mat.alpha_threshold = 0.42
    leaf_mat.use_backface_culling = False
    nt2 = leaf_mat.node_tree
    bsdf2 = nt2.nodes["Principled BSDF"]
    bsdf2.inputs["Roughness"].default_value = 0.68
    if "Subsurface Weight" in bsdf2.inputs:
        bsdf2.inputs["Subsurface Weight"].default_value = 0.12
    ta2 = nt2.nodes.new("ShaderNodeTexImage")
    ta2.image = load_img(os.path.join(NATURE_TEX_DIR, "cedar_frond_albedo.png"), "sRGB")
    nt2.links.new(ta2.outputs["Color"], bsdf2.inputs["Base Color"])
    nt2.links.new(ta2.outputs["Alpha"], bsdf2.inputs["Alpha"])

    tn2 = nt2.nodes.new("ShaderNodeTexImage")
    tn2.image = load_img(os.path.join(NATURE_TEX_DIR, "cedar_frond_normal.png"), "Non-Color")
    nm2 = nt2.nodes.new("ShaderNodeNormalMap")
    nm2.inputs["Strength"].default_value = 1.15
    nt2.links.new(tn2.outputs["Color"], nm2.inputs["Color"])
    nt2.links.new(nm2.outputs["Normal"], bsdf2.inputs["Normal"])

    boulder_mat = bpy.data.materials.new("Mat_Alpine_Granite")
    boulder_mat.use_nodes = True
    nt3 = boulder_mat.node_tree
    bsdf3 = nt3.nodes["Principled BSDF"]
    bsdf3.inputs["Roughness"].default_value = 0.88
    ta3 = nt3.nodes.new("ShaderNodeTexImage")
    ta3.image = load_img(os.path.join(NATURE_TEX_DIR, "granite_moss_albedo.png"), "sRGB")
    hsv = nt3.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.25
    hsv.inputs["Value"].default_value = 0.36
    nt3.links.new(ta3.outputs["Color"], hsv.inputs["Color"])
    nt3.links.new(hsv.outputs["Color"], bsdf3.inputs["Base Color"])
    tn3 = nt3.nodes.new("ShaderNodeTexImage")
    tn3.image = load_img(os.path.join(NATURE_TEX_DIR, "granite_moss_normal.png"), "Non-Color")
    nm3 = nt3.nodes.new("ShaderNodeNormalMap")
    nm3.inputs["Strength"].default_value = 1.35
    nt3.links.new(tn3.outputs["Color"], nm3.inputs["Color"])
    nt3.links.new(nm3.outputs["Normal"], bsdf3.inputs["Normal"])

    return bark_mat, leaf_mat, boulder_mat


def build_mountain_mesh(mat, col, grid_n=160, span_m=60.0):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    lin = np.linspace(-1.0, 1.0, grid_n, dtype=np.float64)
    uu, vv = np.meshgrid(lin, lin)
    hh = evaluate_mountain_height(uu, vv)

    verts_grid = []
    half = span_m * 0.5
    for iy in range(grid_n):
        row = []
        for ix in range(grid_n):
            u = lin[ix]
            v = lin[iy]
            x = float(u * half)
            y = float(-v * half)
            z = float(hh[iy, ix])
            row.append(bm.verts.new((x, y, z)))
        verts_grid.append(row)

    for iy in range(grid_n - 1):
        for ix in range(grid_n - 1):
            # Omit far outer square corners beyond r > 0.99 for a natural circular island footprint!
            u_mid = (lin[ix] + lin[ix + 1]) * 0.5
            v_mid = (lin[iy] + lin[iy + 1]) * 0.5
            if u_mid * u_mid + v_mid * v_mid > 0.985 * 0.985:
                continue

            v00 = verts_grid[iy][ix]
            v10 = verts_grid[iy][ix + 1]
            v11 = verts_grid[iy + 1][ix + 1]
            v01 = verts_grid[iy + 1][ix]
            f = bm.faces.new((v00, v01, v11, v10))
            f.smooth = True
            u0 = ix / (grid_n - 1)
            u1 = (ix + 1) / (grid_n - 1)
            tv0 = 1.0 - (iy / (grid_n - 1))
            tv1 = 1.0 - ((iy + 1) / (grid_n - 1))
            for loop, uv in zip(f.loops, ((u0, tv0), (u0, tv1), (u1, tv1), (u1, tv0))):
                loop[uv_layer].uv = uv

    # Clean unused corner vertices
    for v in list(bm.verts):
        if not v.link_faces:
            bm.verts.remove(v)

    mesh = bpy.data.meshes.new("Mountain_Massif")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Mountain_Massif", mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def build_foothill_forest_and_boulders(bark_mat, leaf_mat, boulder_mat, col, span_m=60.0):
    """Scatters ~210 full alpine conifers across foothills & lower ridges + 32 scree boulders."""
    rng = random.Random(808)
    bm_trunk = bmesh.new()
    uv_t = bm_trunk.loops.layers.uv.verify()
    bm_leaf = bmesh.new()
    uv_l = bm_leaf.loops.layers.uv.verify()
    bm_rock = bmesh.new()
    uv_r = bm_rock.loops.layers.uv.verify()

    half = span_m * 0.5
    placed = 0
    attempts = 0

    while placed < 210 and attempts < 2200:
        attempts += 1
        u = rng.uniform(-0.90, 0.90)
        v = rng.uniform(-0.90, 0.90)
        if u * u + v * v > 0.88 * 0.88:
            continue

        eps = 0.015
        h_c = float(evaluate_mountain_height(np.array([u]), np.array([v]))[0])
        h_x = float(evaluate_mountain_height(np.array([u + eps]), np.array([v]))[0])
        h_y = float(evaluate_mountain_height(np.array([u]), np.array([v + eps]))[0])
        slope = math.hypot((h_x - h_c) / (eps * half), (h_y - h_c) / (eps * half))

        # Grow lush evergreen belt across foothills & mid-mountain ridges (0.35m .. 9.8m)
        if h_c < 0.35 or h_c > 9.8 or slope > 0.78:
            continue

        placed += 1
        base = Vector((u * half, -v * half, h_c - 0.22))
        alt_scale = max(0.52, 1.0 - (h_c / 12.5) * 0.45)
        tree_h = rng.uniform(2.5, 4.4) * alt_scale
        trunk_r = tree_h * 0.036

        # Tapered 6-sided trunk hidden inside foliage spire (stops at 82% height!)
        segs = 6
        bot_ring = [bm_trunk.verts.new(base + Vector((math.cos(s * math.tau / segs) * trunk_r, math.sin(s * math.tau / segs) * trunk_r, 0))) for s in range(segs)]
        top_ring = [bm_trunk.verts.new(base + Vector((math.cos(s * math.tau / segs) * trunk_r * 0.22, math.sin(s * math.tau / segs) * trunk_r * 0.22, tree_h * 0.82))) for s in range(segs)]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm_trunk.faces.new((bot_ring[s], bot_ring[sn], top_ring[sn], top_ring[s]))
            f.smooth = True
            for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                lp[uv_t].uv = uv

        # 5 lush feathery cedar-frond tiers from bottom skirt up to the full pointed spire
        tiers = 5
        for t_i in range(tiers):
            tf = t_i / (tiers - 1)
            tz = tree_h * (0.18 + tf * 0.74)
            frond_len = tree_h * (0.50 - tf * 0.34)
            frond_w = frond_len * 0.90
            n_cards = 5 if t_i < 2 else (4 if t_i < 4 else 3)
            for c_i in range(n_cards):
                ang = (c_i / n_cards) * math.tau + t_i * 0.72 + rng.uniform(-0.22, 0.22)
                pitch = rng.uniform(-0.32, -0.12) if t_i < 4 else rng.uniform(0.35, 0.65)
                rot = Euler((pitch, 0.0, ang)).to_matrix()
                org = base + Vector((0, 0, tz))
                p0 = org + rot @ Vector((-frond_w * 0.5, 0.0, 0.0))
                p1 = org + rot @ Vector((frond_w * 0.5, 0.0, 0.0))
                p2 = org + rot @ Vector((frond_w * 0.5, frond_len, -frond_len * 0.14))
                p3 = org + rot @ Vector((-frond_w * 0.5, frond_len, -frond_len * 0.14))
                f = bm_leaf.faces.new((bm_leaf.verts.new(p0), bm_leaf.verts.new(p1), bm_leaf.verts.new(p2), bm_leaf.verts.new(p3)))
                f.smooth = True
                for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                    lp[uv_l].uv = uv

    # Scatter 32 angular granite boulders along talus & foothill slopes
    rocks_placed = 0
    r_att = 0
    while rocks_placed < 32 and r_att < 500:
        r_att += 1
        u = rng.uniform(-0.85, 0.85)
        v = rng.uniform(-0.85, 0.85)
        if u * u + v * v > 0.84 * 0.84:
            continue
        h_c = float(evaluate_mountain_height(np.array([u]), np.array([v]))[0])
        if h_c < 0.8 or h_c > 11.5:
            continue
        rocks_placed += 1
        center = Vector((u * half, -v * half, h_c - 0.18))
        rad = rng.uniform(0.45, 1.15)
        res = bmesh.ops.create_icosphere(bm_rock, subdivisions=2, radius=rad)
        sx, sy, sz = rng.uniform(0.9, 1.5), rng.uniform(0.8, 1.3), rng.uniform(0.55, 0.95)
        rot_r = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))).to_matrix()
        vset = set(res["verts"])
        for rv in res["verts"]:
            n_bump = 0.82 + 0.36 * rng.random()
            p = Vector((rv.co.x * sx * n_bump, rv.co.y * sy * n_bump, rv.co.z * sz * n_bump))
            rv.co = center + (rot_r @ p)
        for rf in bm_rock.faces:
            if all(v in vset for v in rf.verts):
                rf.smooth = True
                for lp in rf.loops:
                    d = (lp.vert.co - center).normalized()
                    lp[uv_r].uv = (0.5 + math.atan2(d.y, d.x) / math.tau, 0.5 + math.asin(max(-1, min(1, d.z))) / math.pi)

    m_t = bpy.data.meshes.new("Mountain_Forest_Trunks")
    bm_trunk.normal_update()
    bm_trunk.to_mesh(m_t)
    bm_trunk.free()
    obj_t = bpy.data.objects.new("Mountain_Forest_Trunks", m_t)
    obj_t.data.materials.append(bark_mat)
    col.objects.link(obj_t)

    m_l = bpy.data.meshes.new("Mountain_Forest_Needles")
    bm_leaf.normal_update()
    bm_leaf.to_mesh(m_l)
    bm_leaf.free()
    obj_l = bpy.data.objects.new("Mountain_Forest_Needles", m_l)
    obj_l.data.materials.append(leaf_mat)
    col.objects.link(obj_l)

    m_r = bpy.data.meshes.new("Mountain_Scree_Boulders")
    bm_rock.normal_update()
    bm_rock.to_mesh(m_r)
    bm_rock.free()
    obj_r = bpy.data.objects.new("Mountain_Scree_Boulders", m_r)
    obj_r.data.materials.append(boulder_mat)
    col.objects.link(obj_r)

    print(f"[FOREST] Placed {placed} alpine evergreen trees & {rocks_placed} granite boulders")
    return [obj_t, obj_l, obj_r]


def setup_cycles_render():
    world = bpy.data.worlds.new("MountainWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    w_out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.62
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(15.5)  # Raking golden-hour sunlight carving deep valley shadows
    sky.sun_rotation = math.radians(126.0)
    sky.air_density = 1.5
    sky.dust_density = 1.3
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

    # Subtle dark pine-valley horizon ground
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=180.0, fill_type="NGON", location=(0, 0, -0.06))
    gnd = bpy.context.active_object
    gnd.name = "Showcase_HorizonGround"
    gm = bpy.data.materials.new("Mat_HorizonGround")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.045, 0.075, 0.038, 1.0)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.96
    gnd.data.materials.append(gm)

    # Hero monumental alpine camera angle (fits full 27.7m summit with sky headroom)
    cam_data = bpy.data.cameras.new("MountainCam")
    cam_data.lens = 36.0
    cam_obj = bpy.data.objects.new("MountainCam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector((42.0, -68.0, 22.0))
    cam_obj.rotation_euler = (Vector((0.0, 0.0, 12.2)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 56
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.cycles.transparent_max_bounces = 14
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = RENDER_PATH
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = -1.85


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    generate_mountain_pbr_maps(size=1024, span_m=60.0)

    col = bpy.context.scene.collection
    m_mat = make_mountain_material()
    bark_mat, leaf_mat, boulder_mat = make_pine_and_rock_materials()

    mountain_obj = build_mountain_mesh(m_mat, col, grid_n=160, span_m=60.0)
    forest_objs = build_foothill_forest_and_boulders(bark_mat, leaf_mat, boulder_mat, col, span_m=60.0)
    export_objs = [mountain_obj] + forest_objs

    bpy.ops.object.select_all(action="DESELECT")
    for o in export_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mountain_obj

    glb_path = os.path.join(MODEL_DIR, "mountain_japanese_peak.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
    )
    print(f"[EXPORTED] mountain_japanese_peak.glb ({os.path.getsize(glb_path) / 1024.0:.1f} KB)")

    setup_cycles_render()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"[SAVED] {BLEND_PATH}")

    bpy.ops.render.render(write_still=True)
    print(f"[RENDERED] {RENDER_PATH}")


if __name__ == "__main__":
    main()
