import bpy
import bmesh
import math
import os
import random
import numpy as np
from PIL import Image
from mathutils import Vector, Euler, Matrix

OUT_DIR = "/home/antigravity/city-building-assets/rocks"
MODEL_DIR = os.path.join(OUT_DIR, "models")
TEX_DIR = os.path.join(OUT_DIR, "blender", "textures")
BLEND_PATH = os.path.join(OUT_DIR, "blender", "rocks_assets_pack.blend")
RENDER_PATH = os.path.join(OUT_DIR, "blender", "rocks_cycles_showcase.png")
CLOSEUP_DIR = os.path.join(OUT_DIR, "blender", "closeups")

os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(CLOSEUP_DIR, exist_ok=True)


# ==============================================================================
# 1. HIGH-RES 1024x1024 GEOLOGICAL PBR TEXTURE GENERATOR (VORONOI CRACKS + GRAIN)
# ==============================================================================
def hash2d(ix, iy, seed=42):
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0x00FFFFFF) / float(0x01000000)


def value_noise_2d(x, y, period=8, seed=42):
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    uy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)
    ix0, iy0 = ix % period, iy % period
    ix1, iy1 = (ix + 1) % period, (iy + 1) % period
    a = hash2d(ix0, iy0, seed)
    b = hash2d(ix1, iy0, seed)
    c = hash2d(ix0, iy1, seed)
    d = hash2d(ix1, iy1, seed)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def tileable_fbm(u, v, base_freq=4, octaves=6, seed=42):
    val = np.zeros_like(u, dtype=np.float64)
    amp = 0.5
    freq = base_freq
    for o in range(octaves):
        val += value_noise_2d(u * freq, v * freq, period=freq, seed=seed + o * 29) * amp
        freq *= 2
        amp *= 0.5
    return val


def tileable_voronoi_cracks(u, v, cells=8, seed=77):
    """True tileable 2D Voronoi F2 - F1 crack distance field (0 = razor-sharp crack)."""
    gx = u * cells
    gy = v * cells
    ix = np.floor(gx).astype(np.int64)
    iy = np.floor(gy).astype(np.int64)
    f1 = np.full_like(u, 10.0)
    f2 = np.full_like(u, 10.0)

    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx = ix + dx
            cy = iy + dy
            px = cx + hash2d(cx % cells, cy % cells, seed)
            py = cy + hash2d(cx % cells, cy % cells, seed + 193)
            dist = np.sqrt((gx - px) ** 2 + (gy - py) ** 2)
            mask = dist < f1
            f2 = np.where(mask, f1, np.minimum(f2, dist))
            f1 = np.where(mask, dist, f1)

    return np.clip(f2 - f1, 0.0, 1.0), f1


def height_to_normal_rgb(h, strength=8.0):
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy
    nz = np.ones_like(nx)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([
        (nx * inv * 0.5 + 0.5) * 255.0,
        (ny * inv * 0.5 + 0.5) * 255.0,
        (nz * inv * 0.5 + 0.5) * 255.0,
    ], axis=-1).clip(0, 255).astype(np.uint8)
    return rgb


def save_pbr_set(name, albedo_rgb, rough_f, height_f, normal_strength=9.0):
    Image.fromarray(albedo_rgb.clip(0, 255).astype(np.uint8), "RGB").save(os.path.join(TEX_DIR, f"{name}_albedo.png"))
    Image.fromarray((rough_f * 255.0).clip(20, 250).astype(np.uint8), "L").save(os.path.join(TEX_DIR, f"{name}_roughness.png"))
    Image.fromarray(height_to_normal_rgb(height_f, normal_strength), "RGB").save(os.path.join(TEX_DIR, f"{name}_normal.png"))


def generate_rock_textures(size=1024):
    lin = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float64)
    uu, vv = np.meshgrid(lin, lin)

    # ------------------------------------------------------------------
    # 1. WEATHERED JAPANESE GRANITE (crisp quartz/biotite crystals + deep Voronoi cracks + lichen)
    # ------------------------------------------------------------------
    f_macro = tileable_fbm(uu, vv, base_freq=4, octaves=5, seed=101)
    f_mid = tileable_fbm(uu, vv, base_freq=16, octaves=4, seed=113)
    # High-frequency crystalline granite salt-and-pepper grain (128..256 freq!)
    crystal_w = (value_noise_2d(uu * 128, vv * 128, 128, seed=127) > 0.68).astype(np.float64)
    crystal_b = (value_noise_2d(uu * 128, vv * 128, 128, seed=131) < 0.24).astype(np.float64)
    fine_grit = value_noise_2d(uu * 256, vv * 256, 256, seed=137)

    # Domain-warped Voronoi fracture cracks (major + hairline)
    wu = (uu + (f_macro - 0.5) * 0.08) % 1.0
    wv = (vv + (f_mid - 0.5) * 0.08) % 1.0
    c_major, _ = tileable_voronoi_cracks(wu, wv, cells=6, seed=149)
    c_minor, _ = tileable_voronoi_cracks(wu, wv, cells=14, seed=163)
    crack_mask = np.clip(1.0 - c_major / 0.055, 0.0, 1.0) * 0.85 + np.clip(1.0 - c_minor / 0.04, 0.0, 1.0) * 0.45
    crack_mask = np.clip(crack_mask, 0.0, 1.0)

    # Subtle weathered ochre/lichen staining
    stain = np.clip((tileable_fbm(uu, vv, base_freq=6, octaves=4, seed=173) - 0.56) * 3.0, 0.0, 1.0)

    base_r = 76.0 + f_macro * 38.0 + f_mid * 20.0 + crystal_w * 34.0 - crystal_b * 36.0 + (fine_grit - 0.5) * 20.0
    base_g = 75.0 + f_macro * 36.0 + f_mid * 18.0 + crystal_w * 34.0 - crystal_b * 36.0 + (fine_grit - 0.5) * 18.0
    base_b = 72.0 + f_macro * 32.0 + f_mid * 16.0 + crystal_w * 32.0 - crystal_b * 34.0 + (fine_grit - 0.5) * 16.0

    # Warm weathered iron/lichen mottling + deep dark charcoal cracks
    base_r = base_r * (1.0 - stain * 0.25) + 96.0 * (stain * 0.25)
    base_g = base_g * (1.0 - stain * 0.25) + 92.0 * (stain * 0.25)
    base_b = base_b * (1.0 - stain * 0.25) + 74.0 * (stain * 0.25)

    ao = 1.0 - crack_mask * 0.72
    r1, g1, b1 = base_r * ao, base_g * ao, base_b * ao
    rough1 = np.clip(0.84 - crystal_w * 0.16 + crack_mask * 0.14 + (fine_grit - 0.5) * 0.08, 0.62, 0.98)
    height1 = f_macro * 0.35 + f_mid * 0.25 - crack_mask * 0.55 + (fine_grit - 0.5) * 0.14
    save_pbr_set("rock_granite", np.stack([r1, g1, b1], axis=-1), rough1, height1, normal_strength=11.0)

    # ------------------------------------------------------------------
    # 2. DAMP MOUNTAIN RIVER STONE + DEEP FOREST MOSS (authentic damp stone + gritty dark moss)
    # ------------------------------------------------------------------
    f2 = tileable_fbm(uu, vv, base_freq=4, octaves=6, seed=201)
    grain2 = tileable_fbm(uu, vv, base_freq=32, octaves=4, seed=211)
    grit2 = value_noise_2d(uu * 256, vv * 256, 256, seed=219)
    wu2 = (uu + (f2 - 0.5) * 0.14) % 1.0
    wv2 = (vv + (grain2 - 0.5) * 0.10) % 1.0
    c2, _ = tileable_voronoi_cracks(wu2, wv2, cells=8, seed=223)
    crack2 = np.clip(1.0 - c2 / 0.04, 0.0, 1.0)
    vein = np.clip(1.0 - np.abs(tileable_fbm(uu * 2.0, vv * 2.0, base_freq=4, octaves=4, seed=227) - 0.5) * 32.0, 0.0, 1.0)

    # Organic clumpy deep Japanese forest moss (dark moss green, gritty texture)
    moss_macro = tileable_fbm(uu, vv, base_freq=6, octaves=5, seed=233)
    moss_fiber = value_noise_2d(uu * 192, vv * 192, 192, seed=239)
    moss_raw = (0.42 - vv) * 2.1 + (moss_macro - 0.50) * 1.85 + crack2 * 0.35 + (moss_fiber - 0.5) * 0.25
    moss_mask = np.clip((moss_raw - 0.14) * 3.4, 0.0, 1.0)

    # Damp dark river andesite/slate with fine mineral grit
    rock_r = (38.0 + f2 * 26.0 + grain2 * 14.0 + (grit2 - 0.5) * 16.0) * (1.0 - crack2 * 0.55) + vein * 36.0
    rock_g = (41.0 + f2 * 28.0 + grain2 * 14.0 + (grit2 - 0.5) * 16.0) * (1.0 - crack2 * 0.55) + vein * 38.0
    rock_b = (44.0 + f2 * 29.0 + grain2 * 15.0 + (grit2 - 0.5) * 16.0) * (1.0 - crack2 * 0.55) + vein * 40.0

    # Deep natural forest moss (dark olive-pine green, never neon)
    moss_r = 22.0 + moss_macro * 16.0 + moss_fiber * 12.0
    moss_g = 38.0 + moss_macro * 24.0 + moss_fiber * 14.0
    moss_b = 15.0 + moss_macro * 10.0 + moss_fiber * 6.0

    r2 = rock_r * (1.0 - moss_mask) + moss_r * moss_mask
    g2 = rock_g * (1.0 - moss_mask) + moss_g * moss_mask
    b2 = rock_b * (1.0 - moss_mask) + moss_b * moss_mask
    # Damp satin stone (~0.60..0.76) vs matte velvety moss (~0.96)
    rough2 = (0.58 + f2 * 0.18 + crack2 * 0.16) * (1.0 - moss_mask) + 0.96 * moss_mask
    height2 = f2 * 0.30 - crack2 * 0.38 + (grit2 - 0.5) * 0.14 + moss_mask * (0.16 + moss_fiber * 0.24)
    save_pbr_set("rock_river_moss", np.stack([r2, g2, b2], axis=-1), rough2, height2, normal_strength=10.5)

    # ------------------------------------------------------------------
    # 3. STRATIFIED SEDIMENTARY CLIFF SHALE (irregular geological bedding + vertical fractures)
    # ------------------------------------------------------------------
    warp = tileable_fbm(uu, vv, base_freq=4, octaves=5, seed=307)
    s_coord = vv * 9.0 + warp * 1.45
    strata_step = np.abs(((s_coord % 1.0) - 0.5) * 2.0)
    strata_line = np.clip(1.0 - np.abs((s_coord % 1.0) - 0.5) * 14.0, 0.0, 1.0)
    fine_bed = np.sin(s_coord * 3.0 * math.tau) * 0.5 + 0.5
    c3, _ = tileable_voronoi_cracks((uu * 1.2 + warp * 0.12) % 1.0, (vv * 0.8 + warp * 0.12) % 1.0, cells=8, seed=317)
    v_crack = np.clip(1.0 - c3 / 0.036, 0.0, 1.0)
    grit3 = value_noise_2d(uu * 256, vv * 256, 256, seed=331)
    ochre = np.clip((tileable_fbm(uu, vv, base_freq=5, octaves=4, seed=337) - 0.48) * 2.6, 0.0, 1.0)

    layer_tone = strata_step * 0.6 + fine_bed * 0.4
    r3 = 54.0 + layer_tone * 44.0 + ochre * 24.0 + (grit3 - 0.5) * 18.0
    g3 = 50.0 + layer_tone * 38.0 + ochre * 14.0 + (grit3 - 0.5) * 16.0
    b3 = 46.0 + layer_tone * 32.0 + ochre * 4.0 + (grit3 - 0.5) * 14.0

    crevice3 = np.clip(1.0 - strata_line * 0.55 - v_crack * 0.48, 0.28, 1.0)
    r3, g3, b3 = r3 * crevice3, g3 * crevice3, b3 * crevice3
    rough3 = np.clip(0.84 + strata_line * 0.12 + (grit3 - 0.5) * 0.08, 0.72, 0.98)
    height3 = strata_step * 0.42 + fine_bed * 0.16 - strata_line * 0.50 - v_crack * 0.40 + grit3 * 0.14
    save_pbr_set("rock_cliff_strata", np.stack([r3, g3, b3], axis=-1), rough3, height3, normal_strength=11.5)

    # ------------------------------------------------------------------
    # 4. VOLCANIC COLUMNAR BASALT (dark vesicular charcoal-slate + subtle organic fractures)
    # ------------------------------------------------------------------
    f4 = tileable_fbm(uu, vv, base_freq=4, octaves=6, seed=401)
    f4_mid = tileable_fbm(uu, vv, base_freq=16, octaves=4, seed=409)
    pores = (value_noise_2d(uu * 192, vv * 192, 192, seed=419) < 0.20).astype(np.float64)
    # Strongly domain-warped sparse volcanic fissures (NO uniform polygon grid!)
    wu4 = (uu + (f4 - 0.5) * 0.22) % 1.0
    wv4 = (vv + (f4_mid - 0.5) * 0.18) % 1.0
    c4, _ = tileable_voronoi_cracks(wu4, wv4, cells=5, seed=431)
    crack4 = np.clip(1.0 - c4 / 0.026, 0.0, 1.0) * (f4 > 0.44).astype(np.float64)
    cool_joint = np.clip(1.0 - np.abs(((vv * 4.5 + f4 * 0.35) % 1.0) - 0.5) * 20.0, 0.0, 1.0)
    grit4 = value_noise_2d(uu * 256, vv * 256, 256, seed=443)

    r4 = (34.0 + f4 * 22.0 + f4_mid * 10.0 + (grit4 - 0.5) * 16.0 - pores * 12.0) * np.clip(1.0 - crack4 * 0.36 - cool_joint * 0.38, 0.38, 1.0)
    g4 = (37.0 + f4 * 23.0 + f4_mid * 10.0 + (grit4 - 0.5) * 16.0 - pores * 12.0) * np.clip(1.0 - crack4 * 0.36 - cool_joint * 0.38, 0.38, 1.0)
    b4 = (42.0 + f4 * 26.0 + f4_mid * 11.0 + (grit4 - 0.5) * 18.0 - pores * 12.0) * np.clip(1.0 - crack4 * 0.36 - cool_joint * 0.38, 0.38, 1.0)
    rough4 = np.clip(0.78 + f4 * 0.14 + pores * 0.12, 0.62, 0.96)
    height4 = f4 * 0.28 + f4_mid * 0.18 - crack4 * 0.32 - cool_joint * 0.34 - pores * 0.18 + grit4 * 0.12
    save_pbr_set("rock_basalt", np.stack([r4, g4, b4], axis=-1), rough4, height4, normal_strength=10.0)

    print("[TEX] Generated 4 high-detail 1024x1024 geological rock PBR sets")


# ==============================================================================
# 2. BLENDER 4.0 VFX ROCK SCULPTING PIPELINE (BISECT CLEAVAGE + VOXEL REMESH + VORONOI DISPLACE)
# ==============================================================================
def load_img(path, colorspace="sRGB"):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def make_rock_material(mat_name, tex_prefix, normal_strength=1.65):
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    ta = nodes.new("ShaderNodeTexImage")
    ta.location = (-260, 220)
    ta.image = load_img(os.path.join(TEX_DIR, f"{tex_prefix}_albedo.png"), "sRGB")
    links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])

    tr = nodes.new("ShaderNodeTexImage")
    tr.location = (-260, -10)
    tr.image = load_img(os.path.join(TEX_DIR, f"{tex_prefix}_roughness.png"), "Non-Color")
    links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])

    tn = nodes.new("ShaderNodeTexImage")
    tn.location = (-360, -280)
    tn.image = load_img(os.path.join(TEX_DIR, f"{tex_prefix}_normal.png"), "Non-Color")
    nm = nodes.new("ShaderNodeNormalMap")
    nm.location = (-60, -280)
    nm.inputs["Strength"].default_value = normal_strength
    links.new(tn.outputs["Color"], nm.inputs["Color"])
    links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_blender_texture(name, tex_type, **kwargs):
    tex = bpy.data.textures.new(name, type=tex_type)
    for k, v in kwargs.items():
        if hasattr(tex, k):
            setattr(tex, k, v)
    return tex


def create_fractured_rock_object(
    name,
    scale_xyz,
    seed=1,
    n_cuts=20,
    voxel_size=0.042,
    voronoi_strength=0.14,
    voronoi_scale=0.65,
    crag_strength=0.09,
    crag_scale=0.28,
    strata_strength=0.0,
    decimate_ratio=0.32,
    auto_smooth_deg=42.0,
    col=None,
):
    """
    True VFX rock generator:
    1. Start with a sharp cube/box and slice with `n_cuts` real `bisect_plane` cleavage cuts -> crisp polyhedral rock!
    2. Voxel Remesh for uniform high-detail surface mesh.
    3. Multi-stage 3D Displace modifiers: Voronoi (sharp fracture facets/crevices) + Musgrave/Clouds (rough mineral crags) + optional horizontal strata shelves!
    4. Collapse Decimate to keep crisp silhouette ridges at game-ready polycount (~3k-7k tris).
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.35)

    # 1. Real geological planar cleavage cuts via bisect_plane (NO spherical/blobby shapes!)
    for i in range(n_cuts):
        nx = rng.gauss(0.0, 1.0)
        ny = rng.gauss(0.0, 1.0)
        nz = rng.gauss(0.15, 0.85)
        n = Vector((nx, ny, nz)).normalized()
        dist = rng.uniform(0.58, 1.02)
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        res = bmesh.ops.bisect_plane(
            bm,
            geom=geom,
            plane_co=n * dist,
            plane_no=n,
            clear_outer=True,
        )
        cut_edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if cut_edges:
            bmesh.ops.holes_fill(bm, edges=cut_edges)

    # Slice flat bottom base so rock sits solidly into terrain
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    res = bmesh.ops.bisect_plane(
        bm,
        geom=geom,
        plane_co=Vector((0, 0, -0.58)),
        plane_no=Vector((0, 0, -1)),
        clear_outer=True,
    )
    cut_edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if cut_edges:
        bmesh.ops.holes_fill(bm, edges=cut_edges)

    # Non-uniform rock proportions + natural orientation
    sx, sy, sz = scale_xyz
    rot = Euler((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), rng.uniform(0, math.tau))).to_matrix()
    for v in bm.verts:
        p = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
        v.co = rot @ p

    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)

    # 2. Voxel Remesh for uniform high-detail sculptable mesh
    m_remesh = obj.modifiers.new("Remesh", "REMESH")
    m_remesh.mode = "VOXEL"
    m_remesh.voxel_size = voxel_size
    m_remesh.use_smooth_shade = False

    # 3A. Sharp Voronoi cellular fracture displacement (creates genuine sharp rock ridges & V-crevices!)
    if voronoi_strength > 0.0:
        tex_v = make_blender_texture(
            f"{name}_Voronoi",
            "VORONOI",
            noise_scale=voronoi_scale,
            distance_metric="DISTANCE",
            weight_1=-1.0,
            weight_2=1.0,  # F2 - F1 sharp crystalline ridge/crack profile!
        )
        m_v = obj.modifiers.new("Disp_Voronoi", "DISPLACE")
        m_v.texture = tex_v
        m_v.texture_coords = "LOCAL"
        m_v.strength = voronoi_strength
        m_v.mid_level = 0.28

    # 3B. Secondary rough mineral crag displacement (HARD Clouds noise)
    if crag_strength > 0.0:
        tex_c = make_blender_texture(
            f"{name}_Crag",
            "CLOUDS",
            noise_scale=crag_scale,
            noise_depth=4,
            noise_type="HARD_NOISE",
        )
        m_c = obj.modifiers.new("Disp_Crag", "DISPLACE")
        m_c.texture = tex_c
        m_c.texture_coords = "LOCAL"
        m_c.strength = crag_strength
        m_c.mid_level = 0.5

    # 4. Decimate cleanly to preserve crisp angular facets & ridges
    m_dec = obj.modifiers.new("Decimate", "DECIMATE")
    m_dec.decimate_type = "COLLAPSE"
    m_dec.ratio = decimate_ratio

    # Apply all modifiers
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)

    # Optional irregular chunky sedimentary cliff ledges (NOT uniform sawtooth)
    if strata_strength > 0.0:
        bm2 = bmesh.new()
        bm2.from_mesh(obj.data)
        for v in bm2.verts:
            z_phase = v.co.z * 2.6 + math.sin(v.co.x * 1.1 + v.co.y * 0.9) * 0.55
            ledge = math.sin(z_phase) * 0.55 + math.sin(z_phase * 2.3 + 1.1) * 0.30 + math.cos(z_phase * 4.1) * 0.15
            r_xy = math.hypot(v.co.x, v.co.y)
            if r_xy > 1e-4:
                v.co.x += (v.co.x / r_xy) * ledge * strata_strength
                v.co.y += (v.co.y / r_xy) * ledge * strata_strength
        bm2.normal_update()
        bm2.to_mesh(obj.data)
        bm2.free()

    # Crisp auto-smooth normals (sharp edges > auto_smooth_deg stay razor sharp!)
    obj.data.use_auto_smooth = True
    obj.data.auto_smooth_angle = math.radians(auto_smooth_deg)
    for p in obj.data.polygons:
        p.use_smooth = True

    obj.select_set(False)
    return obj


def join_and_uv_rocks(name, parts, mat, col, uv_mode="box", uv_scale=0.45, auto_smooth_deg=40.0):
    """Joins rock parts into one clean mesh, grounds bottom at z=0, assigns crisp UVs, and preserves sharp edges."""
    bm = bmesh.new()
    for obj in parts:
        # Bake world transform into mesh before merging
        obj.data.transform(obj.matrix_world)
        bm.from_mesh(obj.data)
        bpy.data.objects.remove(obj, do_unlink=True)

    bm.normal_update()
    if bm.verts:
        min_z = min(v.co.z for v in bm.verts)
        for v in bm.verts:
            v.co.z -= min_z

    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if uv_mode == "cliff":
                u = (co.y if ax >= ay else co.x) * uv_scale
                v = co.z * uv_scale * 0.72
                lp[uv_layer].uv = (u, v)
            else:
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * uv_scale, co.y * uv_scale)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * uv_scale, co.z * uv_scale)
                else:
                    lp[uv_layer].uv = (co.x * uv_scale, co.z * uv_scale)

    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    mesh.use_auto_smooth = True
    mesh.auto_smooth_angle = math.radians(auto_smooth_deg)
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


# ==============================================================================
# 3. BUILD ALL 5 HYPER-REALISTIC GEOLOGICAL ROCK ASSETS
# ==============================================================================
def build_granite_boulder(mat, col):
    """1. 花崗岩の巨石 — Sharp cleaved angular granite massif with wedged fracture chunks."""
    p1 = create_fractured_rock_object(
        "Granite_Main", (1.42, 1.12, 1.02), seed=101, n_cuts=24,
        voxel_size=0.042, voronoi_strength=0.18, voronoi_scale=0.62,
        crag_strength=0.08, crag_scale=0.22, decimate_ratio=0.30, auto_smooth_deg=38.0, col=col
    )
    p1.location = (0.0, 0.0, 0.72)

    p2 = create_fractured_rock_object(
        "Granite_Side1", (0.64, 0.52, 0.46), seed=102, n_cuts=18,
        voxel_size=0.036, voronoi_strength=0.11, voronoi_scale=0.45,
        crag_strength=0.05, crag_scale=0.18, decimate_ratio=0.32, auto_smooth_deg=38.0, col=col
    )
    p2.location = (0.98, -0.58, 0.28)

    p3 = create_fractured_rock_object(
        "Granite_Side2", (0.48, 0.42, 0.34), seed=103, n_cuts=16,
        voxel_size=0.034, voronoi_strength=0.09, voronoi_scale=0.38,
        crag_strength=0.04, crag_scale=0.16, decimate_ratio=0.34, auto_smooth_deg=38.0, col=col
    )
    p3.location = (-0.92, 0.52, 0.22)

    return join_and_uv_rocks("Rock_GraniteBoulder", [p1, p2, p3], mat, col, uv_mode="box", uv_scale=0.42, auto_smooth_deg=38.0)


def build_mossy_river_stones(mat, col):
    """2. 苔むした川石群 — Chiseled water-worn dark river stones (faceted yet stream-eroded, NOT smooth potatoes) + realistic crevice moss."""
    specs = [
        ("River_1", (0.0, 0.0, 0.42), (1.12, 0.88, 0.56), 201, 0.038),
        ("River_2", (-0.86, -0.36, 0.28), (0.68, 0.54, 0.38), 202, 0.034),
        ("River_3", (0.82, 0.36, 0.26), (0.60, 0.48, 0.34), 203, 0.034),
        ("River_4", (0.28, -0.82, 0.18), (0.46, 0.38, 0.24), 204, 0.030),
        ("River_5", (-0.44, 0.76, 0.16), (0.40, 0.32, 0.22), 205, 0.030),
    ]
    bm_all = bmesh.new()
    for nm, loc, sc, sd, vs in specs:
        obj = create_fractured_rock_object(
            nm, sc, seed=sd, n_cuts=18, voxel_size=vs,
            voronoi_strength=0.10, voronoi_scale=0.52,
            crag_strength=0.055, crag_scale=0.20, decimate_ratio=0.32, auto_smooth_deg=44.0, col=col
        )
        obj.location = loc
        bpy.context.view_layer.update()
        obj.data.transform(obj.matrix_world)

        # Assign per-stone spherical UV so moss clings realistically to each stone's upper ledges & cracks!
        bm_tmp = bmesh.new()
        bm_tmp.from_mesh(obj.data)
        uv_l = bm_tmp.loops.layers.uv.verify()
        c_vec = Vector(loc)
        for f in bm_tmp.faces:
            for lp in f.loops:
                d = lp.vert.co - c_vec
                r = max(d.length, 1e-5)
                u = 0.5 + math.atan2(d.y, d.x) / math.tau
                v = 0.5 + math.asin(max(-1.0, min(1.0, d.z / r))) / math.pi
                lp[uv_l].uv = (u, v)
        bm_tmp.to_mesh(obj.data)
        bm_tmp.free()

        bm_all.from_mesh(obj.data)
        bpy.data.objects.remove(obj, do_unlink=True)

    bm_all.normal_update()
    min_z = min(v.co.z for v in bm_all.verts)
    for v in bm_all.verts:
        v.co.z -= min_z

    mesh = bpy.data.meshes.new("Rock_MossyRiverStones")
    bm_all.normal_update()
    bm_all.to_mesh(mesh)
    bm_all.free()
    mesh.use_auto_smooth = True
    mesh.auto_smooth_angle = math.radians(42.0)
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("Rock_MossyRiverStones", mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def build_layered_cliff(mat, col):
    """3. 断層・地層の岩壁 — Dramatic sharp stratified sedimentary cliff with solid grounded base & fractured talus."""
    p1 = create_fractured_rock_object(
        "Cliff_Main", (1.82, 1.04, 1.75), seed=301, n_cuts=24,
        voxel_size=0.052, voronoi_strength=0.22, voronoi_scale=0.68,
        crag_strength=0.10, crag_scale=0.28, strata_strength=0.09,
        decimate_ratio=0.30, auto_smooth_deg=36.0, col=col
    )
    p1.location = (0.0, 0.12, 1.05)

    p2 = create_fractured_rock_object(
        "Cliff_Left", (1.05, 0.82, 1.15), seed=302, n_cuts=22,
        voxel_size=0.046, voronoi_strength=0.16, voronoi_scale=0.58,
        crag_strength=0.08, crag_scale=0.24, strata_strength=0.08,
        decimate_ratio=0.30, auto_smooth_deg=36.0, col=col
    )
    p2.location = (-1.05, -0.06, 0.68)

    p3 = create_fractured_rock_object(
        "Cliff_Right", (0.92, 0.78, 0.88), seed=303, n_cuts=20,
        voxel_size=0.044, voronoi_strength=0.14, voronoi_scale=0.52,
        crag_strength=0.07, crag_scale=0.22, strata_strength=0.07,
        decimate_ratio=0.30, auto_smooth_deg=36.0, col=col
    )
    p3.location = (1.12, -0.18, 0.50)

    t1 = create_fractured_rock_object(
        "Cliff_Talus1", (0.50, 0.38, 0.30), seed=304, n_cuts=16,
        voxel_size=0.032, voronoi_strength=0.08, voronoi_scale=0.36,
        crag_strength=0.04, crag_scale=0.16, decimate_ratio=0.35, auto_smooth_deg=35.0, col=col
    )
    t1.location = (0.38, -0.96, 0.22)

    t2 = create_fractured_rock_object(
        "Cliff_Talus2", (0.42, 0.34, 0.26), seed=305, n_cuts=16,
        voxel_size=0.030, voronoi_strength=0.07, voronoi_scale=0.34,
        crag_strength=0.04, crag_scale=0.15, decimate_ratio=0.35, auto_smooth_deg=35.0, col=col
    )
    t2.location = (-0.68, -0.84, 0.18)

    return join_and_uv_rocks("Rock_LayeredCliff", [p1, p2, p3, t1, t2], mat, col, uv_mode="cliff", uv_scale=0.34, auto_smooth_deg=36.0)


def build_basalt_columns(mat, col):
    """4. 玄武岩の柱状節理 — Sharp chipped hexagonal volcanic columns with horizontal cooling notches."""
    bm = bmesh.new()
    rng = random.Random(404)

    col_specs = [
        (0.0, 0.0, 2.75, 0.44),
        (0.68, 0.12, 2.32, 0.42),
        (-0.66, 0.18, 2.15, 0.40),
        (0.32, 0.62, 1.98, 0.39),
        (-0.34, 0.64, 1.74, 0.38),
        (0.36, -0.58, 1.66, 0.40),
        (-0.38, -0.56, 1.48, 0.38),
        (1.02, -0.42, 1.20, 0.36),
        (-0.98, -0.36, 1.06, 0.35),
        (0.95, 0.68, 1.26, 0.36),
        (-0.92, 0.72, 0.94, 0.35),
        (0.02, -1.06, 0.78, 0.34),
        (0.68, -0.98, 0.62, 0.32),
    ]

    for idx, (cx, cy, h, rad) in enumerate(col_specs):
        segs = 6
        z_steps = 14
        tilt_x = rng.uniform(-0.045, 0.045)
        tilt_y = rng.uniform(-0.045, 0.045)
        rot_z = rng.uniform(-0.14, 0.14)
        top_slope_x = rng.uniform(-0.24, 0.24)
        top_slope_y = rng.uniform(-0.24, 0.24)

        rings = []
        for zi in range(z_steps + 1):
            t = zi / z_steps
            # Sharp horizontal cooling-joint groove every ~0.55m
            joint_notch = -0.028 if (zi in (4, 9) and h > 1.2) else 0.0
            ring = []
            for s in range(segs):
                ang = s * (math.tau / segs) + rot_z
                chip = rng.uniform(-0.018, 0.018)
                r_jit = rad * (1.02 - 0.05 * t) + joint_notch + chip
                px = math.cos(ang) * r_jit
                py = math.sin(ang) * r_jit
                pz = t * h + (px * top_slope_x + py * top_slope_y) * (t * t)
                px += pz * tilt_x + cx
                py += pz * tilt_y + cy
                ring.append(bm.verts.new((px, py, max(0.0, pz))))
            rings.append(ring)

        for zi in range(z_steps):
            for s in range(segs):
                sn = (s + 1) % segs
                bm.faces.new((rings[zi][s], rings[zi][sn], rings[zi + 1][sn], rings[zi + 1][s]))

        # Chipped beveled fracture top
        top_ring = rings[-1]
        cap_center = sum((v.co for v in top_ring), Vector()) / segs + Vector((0, 0, rng.uniform(0.01, 0.05)))
        inner_ring = [bm.verts.new(v.co.lerp(cap_center, 0.18) + Vector((0, 0, rng.uniform(0.015, 0.035)))) for v in top_ring]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((top_ring[s], top_ring[sn], inner_ring[sn], inner_ring[s]))
        bm.faces.new(inner_ring)
        bm.faces.new(list(reversed(rings[0])))

    bm.normal_update()
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_layer].uv = (co.x * 0.52, co.y * 0.52)
            elif ax >= ay:
                lp[uv_layer].uv = (co.y * 0.52, co.z * 0.52)
            else:
                lp[uv_layer].uv = (co.x * 0.52, co.z * 0.52)
        f.smooth = False  # Razor-sharp basalt column cleavage!

    mesh = bpy.data.meshes.new("Rock_BasaltColumns")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Rock_BasaltColumns", mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def build_scree_cluster(mat, col):
    """5. ガレ場・砕石クラスター — 14 razor-sharp cleaved alpine scree & talus shards."""
    rng = random.Random(505)
    parts = []
    for i in range(14):
        if i < 3:
            ang = i * (math.tau / 3.0) + 0.4
            dist = rng.uniform(0.36, 0.76)
            sc = (rng.uniform(0.46, 0.68), rng.uniform(0.36, 0.56), rng.uniform(0.28, 0.46))
            vs = 0.032
        else:
            ang = rng.uniform(0, math.tau)
            dist = rng.uniform(0.55, 1.50)
            sc = (rng.uniform(0.18, 0.36), rng.uniform(0.15, 0.30), rng.uniform(0.11, 0.22))
            vs = 0.026
        obj = create_fractured_rock_object(
            f"Scree_{i}", sc, seed=510 + i, n_cuts=15, voxel_size=vs,
            voronoi_strength=0.07, voronoi_scale=0.35,
            crag_strength=0.035, crag_scale=0.14, decimate_ratio=0.38, auto_smooth_deg=34.0, col=col
        )
        obj.location = (math.cos(ang) * dist, math.sin(ang) * dist, sc[2] * 0.48)
        bpy.context.view_layer.update()
        parts.append(obj)

    return join_and_uv_rocks("Rock_ScreeCluster", parts, mat, col, uv_mode="box", uv_scale=0.65, auto_smooth_deg=34.0)


# ==============================================================================
# 4. EXPORT GLBs + CYCLES SHOWCASE & CLOSE-UP VERIFICATION RENDERS
# ==============================================================================
def export_selected_glb(objs, filename):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    path = os.path.join(MODEL_DIR, filename)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
    )
    print(f"[EXPORTED] {filename} ({os.path.getsize(path) / 1024.0:.1f} KB)")


def setup_cycles_world_and_ground():
    world = bpy.data.worlds.new("RocksWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    w_out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.65
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(19.0)  # Crisp side-raking light to accentuate sharp rock facets!
    sky.sun_rotation = math.radians(124.0)
    sky.air_density = 1.3
    sky.dust_density = 1.2
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=65.0, fill_type="NGON", location=(0, 0, -0.01))
    gnd = bpy.context.active_object
    gnd.name = "Showcase_Ground"
    gm = bpy.data.materials.new("Mat_EarthGround")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.068, 0.078, 0.056, 1.0)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
    gnd.data.materials.append(gm)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = -1.65


def render_closeup_contact_sheet(objs):
    """Renders individual close-up shots of all 5 rocks and stitches a 1280x720 inspection sheet."""
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("CloseupCam")
    cam_data.lens = 50.0
    cam_obj = bpy.data.objects.new("CloseupCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    scene.render.resolution_x = 512
    scene.render.resolution_y = 384
    scene.cycles.samples = 36

    cam_specs = [
        (Vector((2.4, -3.2, 1.65)), Vector((0.0, 0.0, 0.72))),  # Granite
        (Vector((2.2, -2.8, 1.55)), Vector((0.0, 0.0, 0.38))),  # Mossy River
        (Vector((3.2, -4.4, 2.15)), Vector((0.0, 0.0, 1.32))),  # Cliff
        (Vector((2.8, -3.8, 2.00)), Vector((0.0, 0.0, 1.15))),  # Basalt
        (Vector((2.3, -2.9, 1.65)), Vector((0.0, 0.0, 0.30))),  # Scree
    ]

    imgs = []
    for idx, (obj, (cloc, ctgt)) in enumerate(zip(objs, cam_specs)):
        for o in objs:
            o.hide_render = (o != obj)
        obj.location = (0.0, 0.0, 0.0)
        obj.rotation_euler = (0.0, 0.0, 0.0)
        cam_obj.location = cloc
        cam_obj.rotation_euler = (ctgt - cloc).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(CLOSEUP_DIR, f"rock_{idx + 1}.png")
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        imgs.append(Image.open(p))

    for o in objs:
        o.hide_render = False
    bpy.data.objects.remove(cam_obj, do_unlink=True)

    # Stitch 3+2 contact sheet for crisp close-up inspection
    sheet = Image.new("RGB", (512 * 3, 384 * 2), (18, 20, 24))
    positions = [(0, 0), (512, 0), (1024, 0), (256, 384), (768, 384)]
    for im, pos in zip(imgs, positions):
        sheet.paste(im, pos)
    sheet_path = os.path.join(OUT_DIR, "blender", "rocks_closeups_sheet.png")
    sheet.save(sheet_path)
    print(f"[RENDERED] Close-up contact sheet: {sheet_path}")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    generate_rock_textures(size=1024)

    col = bpy.context.scene.collection
    m_granite = make_rock_material("Mat_Rock_Granite", "rock_granite", normal_strength=1.75)
    m_river = make_rock_material("Mat_Rock_RiverMoss", "rock_river_moss", normal_strength=1.55)
    m_cliff = make_rock_material("Mat_Rock_CliffStrata", "rock_cliff_strata", normal_strength=1.85)
    m_basalt = make_rock_material("Mat_Rock_Basalt", "rock_basalt", normal_strength=1.65)

    assets = [
        (build_granite_boulder(m_granite, col), "rock_granite_boulder.glb"),
        (build_mossy_river_stones(m_river, col), "rock_mossy_river.glb"),
        (build_layered_cliff(m_cliff, col), "rock_layered_cliff.glb"),
        (build_basalt_columns(m_basalt, col), "rock_basalt_columns.glb"),
        (build_scree_cluster(m_granite, col), "rock_scree_cluster.glb"),
    ]

    for obj, fname in assets:
        obj.location = (0.0, 0.0, 0.0)
        export_selected_glb([obj], fname)

    setup_cycles_world_and_ground()
    objs = [o for o, _ in assets]

    # Render individual close-up contact sheet first!
    render_closeup_contact_sheet(objs)

    # Arrange all 5 for the combined pack & hero showcase render
    layout = [
        (-4.3, 0.3, 0.0, 0.35),
        (-2.0, -0.9, 0.0, -0.25),
        (0.5, 0.9, 0.0, 0.12),
        (3.5, 0.1, 0.0, -0.45),
        (1.1, -2.0, 0.0, 0.60),
    ]
    for obj, (x, y, z, rz) in zip(objs, layout):
        obj.location = (x, y, z)
        obj.rotation_euler = (0.0, 0.0, rz)

    export_selected_glb(objs, "rocks_pack_5.glb")

    cam_data = bpy.data.cameras.new("RocksCam")
    cam_data.lens = 38.0
    cam_obj = bpy.data.objects.new("RocksCam", cam_data)
    col.objects.link(cam_obj)
    cam_obj.location = Vector((-0.3, -13.6, 4.7))
    cam_obj.rotation_euler = (Vector((-0.2, -0.2, 1.15)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.cycles.samples = 56
    scene.render.filepath = RENDER_PATH

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"[SAVED] {BLEND_PATH}")

    bpy.ops.render.render(write_still=True)
    print(f"[RENDERED] {RENDER_PATH}")


if __name__ == "__main__":
    main()
