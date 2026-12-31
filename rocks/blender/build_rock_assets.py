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

os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)


# ==============================================================================
# 1. VECTORIZED 2D NOISE & PROCEDURAL GEOLOGICAL PBR TEXTURE GENERATOR (512px)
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

    ix0 = ix % period
    iy0 = iy % period
    ix1 = (ix + 1) % period
    iy1 = (iy + 1) % period

    a = hash2d(ix0, iy0, seed)
    b = hash2d(ix1, iy0, seed)
    c = hash2d(ix0, iy1, seed)
    d = hash2d(ix1, iy1, seed)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def tileable_fbm(u, v, base_freq=4, octaves=5, seed=42):
    val = np.zeros_like(u, dtype=np.float64)
    amp = 0.5
    freq = base_freq
    for o in range(octaves):
        val += value_noise_2d(u * freq, v * freq, period=freq, seed=seed + o * 29) * amp
        freq *= 2
        amp *= 0.5
    return val


def tileable_ridged(u, v, base_freq=4, octaves=5, seed=77):
    val = np.zeros_like(u, dtype=np.float64)
    amp = 0.55
    freq = base_freq
    for o in range(octaves):
        n = value_noise_2d(u * freq, v * freq, period=freq, seed=seed + o * 37)
        r = 1.0 - np.abs(n * 2.0 - 1.0)
        val += (r * r) * amp
        freq *= 2
        amp *= 0.48
    return val


def height_to_normal_rgb(h, strength=3.0):
    # Tileable wrap-around central difference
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


def save_pbr_set(name, albedo_rgb, rough_f, height_f, normal_strength=3.2):
    Image.fromarray(albedo_rgb.clip(0, 255).astype(np.uint8), "RGB").save(os.path.join(TEX_DIR, f"{name}_albedo.png"))
    Image.fromarray((rough_f * 255.0).clip(20, 250).astype(np.uint8), "L").save(os.path.join(TEX_DIR, f"{name}_roughness.png"))
    Image.fromarray(height_to_normal_rgb(height_f, normal_strength), "RGB").save(os.path.join(TEX_DIR, f"{name}_normal.png"))


def generate_rock_textures(size=512):
    lin = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float64)
    uu, vv = np.meshgrid(lin, lin)

    # 1. Weathered Japanese Granite (speckled quartz/biotite + dark fracture crevices + subtle lichen)
    f1 = tileable_fbm(uu, vv, base_freq=4, octaves=5, seed=101)
    cracks = tileable_ridged(uu, vv, base_freq=4, octaves=5, seed=113)
    speck = tileable_fbm(uu, vv, base_freq=32, octaves=3, seed=127)
    lichen = np.clip((tileable_fbm(uu, vv, base_freq=6, octaves=4, seed=139) - 0.64) * 4.5, 0.0, 1.0)
    crevice = np.clip((1.0 - cracks) * 1.15, 0.48, 1.05)

    r = (92.0 + f1 * 48.0 + (speck - 0.5) * 46.0) * crevice
    g = (90.0 + f1 * 46.0 + (speck - 0.5) * 44.0) * crevice
    b = (86.0 + f1 * 42.0 + (speck - 0.5) * 40.0) * crevice
    # Subtle pale olive-grey alpine lichen patches
    r = r * (1.0 - lichen * 0.45) + 112.0 * (lichen * 0.45)
    g = g * (1.0 - lichen * 0.45) + 120.0 * (lichen * 0.45)
    b = b * (1.0 - lichen * 0.45) + 92.0 * (lichen * 0.45)
    rough = np.clip(0.84 + (1.0 - cracks) * 0.12 - speck * 0.08, 0.68, 0.96)
    height = f1 * 0.45 - cracks * 0.42 + speck * 0.16
    save_pbr_set("rock_granite", np.stack([r, g, b], axis=-1), rough, height, normal_strength=6.5)

    # 2. Wet Mossy River Stone (smooth dark slate river rock + lush deep velvet moss on upper V)
    f2 = tileable_fbm(uu, vv, base_freq=4, octaves=5, seed=201)
    grain2 = tileable_fbm(uu, vv, base_freq=16, octaves=4, seed=211)
    moss_noise = tileable_fbm(uu, vv, base_freq=6, octaves=4, seed=223)
    # PIL row 0 (vv=0) = Blender UV v=1 = TOP of boulder!
    moss_mask = np.clip(((0.46 - vv) * 2.8 + (moss_noise - 0.48) * 1.4), 0.0, 1.0)

    rock_r = 32.0 + f2 * 24.0 + grain2 * 12.0
    rock_g = 36.0 + f2 * 26.0 + grain2 * 12.0
    rock_b = 40.0 + f2 * 28.0 + grain2 * 14.0

    moss_r = 26.0 + moss_noise * 32.0 + grain2 * 12.0
    moss_g = 56.0 + moss_noise * 48.0 + grain2 * 16.0
    moss_b = 18.0 + moss_noise * 16.0 + grain2 * 8.0

    r2 = rock_r * (1.0 - moss_mask) + moss_r * moss_mask
    g2 = rock_g * (1.0 - moss_mask) + moss_g * moss_mask
    b2 = rock_b * (1.0 - moss_mask) + moss_b * moss_mask
    # Wet sheen on bare river rock (roughness ~0.46), matte velvet on moss (~0.94)
    rough2 = (0.44 + f2 * 0.18) * (1.0 - moss_mask) + 0.94 * moss_mask
    height2 = f2 * 0.35 + grain2 * 0.14 + moss_mask * (0.18 + grain2 * 0.22)
    save_pbr_set("rock_river_moss", np.stack([r2, g2, b2], axis=-1), rough2, height2, normal_strength=5.2)

    # 3. Stratified Sedimentary / Volcanic Cliff (strong horizontal bedding layers + iron-ochre streaks)
    warp = tileable_fbm(uu, vv, base_freq=4, octaves=4, seed=307)
    strata = np.sin((vv * 10.0 + warp * 1.45) * math.tau) * 0.5 + 0.5
    fine_strata = np.sin((vv * 26.0 + warp * 2.2) * math.tau) * 0.5 + 0.5
    cracks3 = tileable_ridged(uu, vv, base_freq=4, octaves=5, seed=317)
    ochre = np.clip((tileable_fbm(uu, vv, base_freq=5, octaves=3, seed=331) - 0.52) * 2.8, 0.0, 1.0)

    band = strata * 0.65 + fine_strata * 0.35
    r3 = (64.0 + band * 48.0 + ochre * 26.0) * np.clip(1.06 - cracks3 * 0.42, 0.45, 1.05)
    g3 = (60.0 + band * 42.0 + ochre * 16.0) * np.clip(1.06 - cracks3 * 0.42, 0.45, 1.05)
    b3 = (56.0 + band * 34.0 + ochre * 4.0) * np.clip(1.06 - cracks3 * 0.42, 0.45, 1.05)
    rough3 = np.clip(0.86 + (1.0 - band) * 0.10, 0.74, 0.96)
    height3 = band * 0.55 - cracks3 * 0.38 + warp * 0.18
    save_pbr_set("rock_cliff_strata", np.stack([r3, g3, b3], axis=-1), rough3, height3, normal_strength=7.2)

    # 4. Dark Columnar Basalt (charcoal-blue volcanic stone + crisp vertical striations & mineral dust)
    f4 = tileable_fbm(uu, vv, base_freq=4, octaves=5, seed=401)
    v_streak = tileable_fbm(uu * 3.0, vv * 0.5, base_freq=4, octaves=4, seed=419)
    cracks4 = tileable_ridged(uu, vv, base_freq=6, octaves=4, seed=431)
    dust = np.clip((vv - 0.72) * 3.0 * f4, 0.0, 0.65)

    r4 = (38.0 + f4 * 26.0 + v_streak * 14.0) * np.clip(1.04 - cracks4 * 0.38, 0.45, 1.05) + dust * 46.0
    g4 = (41.0 + f4 * 27.0 + v_streak * 14.0) * np.clip(1.04 - cracks4 * 0.38, 0.45, 1.05) + dust * 48.0
    b4 = (47.0 + f4 * 30.0 + v_streak * 16.0) * np.clip(1.04 - cracks4 * 0.38, 0.45, 1.05) + dust * 40.0
    rough4 = np.clip(0.76 + f4 * 0.16, 0.62, 0.94)
    height4 = f4 * 0.32 + v_streak * 0.25 - cracks4 * 0.35
    save_pbr_set("rock_basalt", np.stack([r4, g4, b4], axis=-1), rough4, height4, normal_strength=6.0)

    print("[TEX] Generated 4 rock PBR texture sets (albedo / roughness / normal @ 512px)")


# ==============================================================================
# 2. BLENDER 4.0 MATERIAL & SCULPTED GEOLOGICAL ROCK GEOMETRY HELPERS
# ==============================================================================
def load_img(path, colorspace="sRGB"):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def make_rock_material(mat_name, tex_prefix, normal_strength=1.45):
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


def noise3d(p, seed=0):
    """Smooth deterministic 3D trig-fractal noise for geological vertex sculpting."""
    x, y, z = p.x + seed * 1.37, p.y - seed * 0.91, p.z + seed * 2.13
    n = (
        math.sin(x * 1.7 + y * 1.3) * math.cos(z * 1.5 - x * 0.8) * 0.50
        + math.sin(y * 3.1 - z * 2.7) * math.cos(x * 2.9 + y * 1.4) * 0.28
        + math.sin(z * 5.9 + x * 5.1) * math.cos(y * 5.3 - z * 3.8) * 0.14
        + math.sin(x * 11.3 - y * 9.7 + z * 8.9) * 0.08
    )
    return n


def apply_spherical_or_triplanar_uv(bm, uv_layer, scale=0.45, mode="spherical"):
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if mode == "spherical":
                r = max(co.length, 1e-5)
                u = (0.5 + math.atan2(co.y, co.x) / math.tau)
                v = (0.5 + math.asin(max(-1.0, min(1.0, co.z / r))) / math.pi)
                lp[uv_layer].uv = (u, v)
            elif mode == "cliff":
                # Keep V strictly proportional to Z height so horizontal strata align cleanly!
                if ax >= ay:
                    u = co.y * scale
                else:
                    u = co.x * scale
                v = co.z * scale * 0.85
                lp[uv_layer].uv = (u, v)
            else:
                # Box/triplanar projection for crisp angular facets
                if az >= ax and az >= ay:
                    lp[uv_layer].uv = (co.x * scale, co.y * scale)
                elif ax >= ay:
                    lp[uv_layer].uv = (co.y * scale, co.z * scale)
                else:
                    lp[uv_layer].uv = (co.x * scale, co.z * scale)


def sculpt_angular_rock(bm, center, radii, seed=1, subdiv=4, n_planes=11, sharpness=0.82, strata_amp=0.0, flatten_bottom=True):
    """Creates an authentic fractured rock using icosphere + Voronoi-style cleavage plane cuts + 3D noise."""
    rng = random.Random(seed)
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    verts = res["verts"]

    # Generate random geological cleavage planes (normal + distance from center)
    planes = []
    for _ in range(n_planes):
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.85))).normalized()
        dist = rng.uniform(0.68, 0.96)
        planes.append((d, dist))

    rx, ry, rz = radii
    rot = Euler((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(0, math.tau))).to_matrix()

    for v in verts:
        p = v.co.copy()
        # Apply planar cleavage flattening for sharp realistic rock facets!
        for n_dir, p_dist in planes:
            proj = p.dot(n_dir)
            if proj > p_dist:
                excess = proj - p_dist
                p -= n_dir * (excess * sharpness)

        # Multi-frequency geological crag displacement
        disp = 1.0 + 0.16 * noise3d(p * 1.4, seed=seed) + 0.06 * noise3d(p * 3.8, seed=seed + 19)
        p *= disp

        # Optional horizontal sedimentary ledges
        if strata_amp > 0.0:
            ledge = math.sin(p.z * 11.5 + noise3d(p * 2.0, seed=seed + 7) * 1.8)
            p.x *= 1.0 + ledge * strata_amp
            p.y *= 1.0 + ledge * strata_amp

        # Scale into non-uniform boulder dimensions & rotate
        p = Vector((p.x * rx, p.y * ry, p.z * rz))
        p = rot @ p
        p += center

        # Ground cleanly so rock sits solidly on z = 0
        if flatten_bottom and p.z < 0.0:
            p.z = p.z * 0.10
        v.co = p

    return verts


def finalize_mesh_obj(name, bm, mat, col, uv_mode="box", uv_scale=0.42, auto_ground=True):
    bm.normal_update()
    if auto_ground and bm.verts:
        min_z = min(v.co.z for v in bm.verts)
        for v in bm.verts:
            v.co.z -= min_z
    uv_layer = bm.loops.layers.uv.verify()
    apply_spherical_or_triplanar_uv(bm, uv_layer, scale=uv_scale, mode=uv_mode)
    for f in bm.faces:
        f.smooth = True

    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


# ==============================================================================
# 3. BUILD THE 5 DISTINCT ROCK ASSETS
# ==============================================================================
def build_granite_boulder(mat, col):
    bm = bmesh.new()
    # Main massive angular granite boulder + 2 wedged side stones
    sculpt_angular_rock(bm, Vector((0.0, 0.0, 0.72)), (1.35, 1.05, 0.96), seed=101, subdiv=4, n_planes=14, sharpness=0.86)
    sculpt_angular_rock(bm, Vector((0.95, -0.55, 0.32)), (0.58, 0.48, 0.42), seed=102, subdiv=3, n_planes=10, sharpness=0.84)
    sculpt_angular_rock(bm, Vector((-0.88, 0.58, 0.24)), (0.46, 0.40, 0.32), seed=103, subdiv=3, n_planes=9, sharpness=0.82)
    return finalize_mesh_obj("Rock_GraniteBoulder", bm, mat, col, uv_mode="box", uv_scale=0.38)


def build_mossy_river_stones(mat, col):
    bm = bmesh.new()
    # Smooth water-worn river boulders with rounded silhouettes (low cleavage sharpness)
    specs = [
        (Vector((0.0, 0.0, 0.40)), (1.05, 0.82, 0.54), 201),
        (Vector((-0.82, -0.35, 0.28)), (0.64, 0.52, 0.36), 202),
        (Vector((0.78, 0.38, 0.24)), (0.58, 0.46, 0.32), 203),
        (Vector((0.25, -0.78, 0.18)), (0.44, 0.36, 0.24), 204),
        (Vector((-0.45, 0.72, 0.16)), (0.38, 0.32, 0.22), 205),
    ]
    for c, rad, sd in specs:
        verts = sculpt_angular_rock(bm, c, rad, seed=sd, subdiv=4, n_planes=6, sharpness=0.32)
        # Assign per-boulder spherical UVs so moss sits naturally on the TOP of EVERY stone!
        bm.normal_update()
        uv_layer = bm.loops.layers.uv.verify()
        vset = set(verts)
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.smooth = True
                for lp in f.loops:
                    d = (lp.vert.co - c)
                    r = max(d.length, 1e-5)
                    u = 0.5 + math.atan2(d.y, d.x) / math.tau
                    v = 0.5 + math.asin(max(-1.0, min(1.0, d.z / r))) / math.pi
                    lp[uv_layer].uv = (u, v)

    min_z = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= min_z

    mesh = bpy.data.meshes.new("Rock_MossyRiverStones")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Rock_MossyRiverStones", mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def build_layered_cliff(mat, col):
    bm = bmesh.new()
    # Tall dramatic stratified cliff outcrop + overhanging shoulder + talus base rocks
    sculpt_angular_rock(bm, Vector((0.0, 0.15, 1.48)), (1.75, 0.92, 1.65), seed=301, subdiv=4, n_planes=16, sharpness=0.88, strata_amp=0.11)
    sculpt_angular_rock(bm, Vector((-1.05, -0.10, 0.92)), (0.95, 0.72, 1.05), seed=302, subdiv=4, n_planes=14, sharpness=0.88, strata_amp=0.10)
    sculpt_angular_rock(bm, Vector((1.15, -0.22, 0.68)), (0.82, 0.68, 0.78), seed=303, subdiv=3, n_planes=12, sharpness=0.86, strata_amp=0.09)
    # Fallen cliff talus chunks at front base
    sculpt_angular_rock(bm, Vector((0.35, -0.92, 0.24)), (0.48, 0.36, 0.28), seed=304, subdiv=3, n_planes=10, sharpness=0.86)
    sculpt_angular_rock(bm, Vector((-0.65, -0.82, 0.20)), (0.40, 0.32, 0.24), seed=305, subdiv=3, n_planes=10, sharpness=0.86)
    return finalize_mesh_obj("Rock_LayeredCliff", bm, mat, col, uv_mode="cliff", uv_scale=0.35)


def build_basalt_columns(mat, col):
    """Volcanic hexagonal basalt column cluster (柱状節理) with chipped tops & natural fractures."""
    bm = bmesh.new()
    rng = random.Random(404)

    # Hexagonal lattice layout of 13 staggered columns
    col_specs = [
        (0.0, 0.0, 2.65, 0.44),
        (0.68, 0.12, 2.25, 0.42),
        (-0.66, 0.18, 2.10, 0.40),
        (0.32, 0.62, 1.95, 0.39),
        (-0.34, 0.64, 1.72, 0.38),
        (0.36, -0.58, 1.65, 0.40),
        (-0.38, -0.56, 1.48, 0.38),
        (1.02, -0.42, 1.18, 0.36),
        (-0.98, -0.36, 1.05, 0.35),
        (0.95, 0.68, 1.25, 0.36),
        (-0.92, 0.72, 0.92, 0.35),
        (0.02, -1.06, 0.78, 0.34),
        (0.68, -0.98, 0.62, 0.32),
    ]

    for idx, (cx, cy, h, rad) in enumerate(col_specs):
        # Create 6-sided subdivided column with slight taper, chipped bevel top & organic tilt
        segs = 6
        z_steps = 8
        tilt_x = rng.uniform(-0.04, 0.04)
        tilt_y = rng.uniform(-0.04, 0.04)
        rot_z = rng.uniform(-0.12, 0.12)
        top_slope_x = rng.uniform(-0.18, 0.18)
        top_slope_y = rng.uniform(-0.18, 0.18)

        rings = []
        for zi in range(z_steps + 1):
            t = zi / z_steps
            ring = []
            for s in range(segs):
                ang = s * (math.tau / segs) + rot_z
                # Slight organic chipped radius along column
                r_jit = rad * (1.02 - 0.06 * t + 0.05 * math.sin(t * 7.0 + idx + s))
                px = math.cos(ang) * r_jit
                py = math.sin(ang) * r_jit
                pz = t * h + (px * top_slope_x + py * top_slope_y) * (t * t)
                # Slight natural tilt
                px += pz * tilt_x + cx
                py += pz * tilt_y + cy
                ring.append(bm.verts.new((px, py, max(0.0, pz))))
            rings.append(ring)

        for zi in range(z_steps):
            for s in range(segs):
                sn = (s + 1) % segs
                bm.faces.new((rings[zi][s], rings[zi][sn], rings[zi + 1][sn], rings[zi + 1][s]))

        # Slightly recessed bevel cap on top for crisp basalt fracture edge
        top_ring = rings[-1]
        cap_center = sum((v.co for v in top_ring), Vector()) / segs + Vector((0, 0, rng.uniform(0.02, 0.06)))
        inner_ring = [bm.verts.new(v.co.lerp(cap_center, 0.22) + Vector((0, 0, 0.03))) for v in top_ring]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((top_ring[s], top_ring[sn], inner_ring[sn], inner_ring[s]))
        bm.faces.new(inner_ring)
        # Bottom cap
        bm.faces.new(list(reversed(rings[0])))

    bm.normal_update()
    uv_layer = bm.loops.layers.uv.verify()
    apply_spherical_or_triplanar_uv(bm, uv_layer, scale=0.48, mode="box")
    # Flat-shade hexagonal column faces for authentic sharp volcanic crystal cleavage!
    for f in bm.faces:
        f.smooth = False

    mesh = bpy.data.meshes.new("Rock_BasaltColumns")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Rock_BasaltColumns", mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def build_scree_cluster(mat, col):
    """Scattered alpine scree & mountain trail rock cluster (~14 sharp angular stones)."""
    bm = bmesh.new()
    rng = random.Random(505)
    # 3 medium anchor stones + 11 smaller sharp scree rocks
    for i in range(14):
        if i < 3:
            ang = i * (math.tau / 3.0) + 0.4
            dist = rng.uniform(0.35, 0.72)
            rx = rng.uniform(0.45, 0.68)
            ry = rng.uniform(0.36, 0.56)
            rz = rng.uniform(0.28, 0.46)
            subdiv = 3
        else:
            ang = rng.uniform(0, math.tau)
            dist = rng.uniform(0.55, 1.48)
            rx = rng.uniform(0.16, 0.34)
            ry = rng.uniform(0.14, 0.30)
            rz = rng.uniform(0.10, 0.22)
            subdiv = 2
        cx = math.cos(ang) * dist
        cy = math.sin(ang) * dist
        sculpt_angular_rock(bm, Vector((cx, cy, rz * 0.55)), (rx, ry, rz), seed=510 + i, subdiv=subdiv, n_planes=9, sharpness=0.88)

    return finalize_mesh_obj("Rock_ScreeCluster", bm, mat, col, uv_mode="box", uv_scale=0.62)


# ==============================================================================
# 4. EXPORT INDIVIDUAL GLBs + COMBINED PACK + CYCLES RAYTRACED SHOWCASE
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


def setup_cycles_showcase(objs):
    # Arrange the 5 rocks in a scenic natural studio arc for the showcase render
    layout = [
        (-4.3, 0.3, 0.0, 0.35),    # Granite Boulder
        (-2.0, -0.9, 0.0, -0.25),  # Mossy River Stones
        (0.5, 0.9, 0.0, 0.12),     # Layered Cliff Outcrop (hero center-back)
        (3.5, 0.1, 0.0, -0.45),    # Basalt Columns
        (1.1, -2.0, 0.0, 0.60),    # Scree Cluster (foreground)
    ]
    for obj, (x, y, z, rz) in zip(objs, layout):
        obj.location = (x, y, z)
        obj.rotation_euler = (0.0, 0.0, rz)

    # Export combined showcase pack at these natural positions
    export_selected_glb(objs, "rocks_pack_5.glb")

    # Nishita golden-afternoon sunlight for dramatic geological shadow relief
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
    sky.sun_elevation = math.radians(21.0)
    sky.sun_rotation = math.radians(122.0)
    sky.air_density = 1.3
    sky.dust_density = 1.2
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

    # Natural dark mossy earth ground disc
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=65.0, fill_type="NGON", location=(0, 0, -0.01))
    gnd = bpy.context.active_object
    gnd.name = "Showcase_Ground"
    gm = bpy.data.materials.new("Mat_EarthGround")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.075, 0.088, 0.062, 1.0)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.94
    gnd.data.materials.append(gm)

    # Hero 3/4 camera framing all 5 rock formations cleanly
    cam_data = bpy.data.cameras.new("RocksCam")
    cam_data.lens = 38.0
    cam_obj = bpy.data.objects.new("RocksCam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector((-0.3, -13.6, 4.7))
    cam_obj.rotation_euler = (Vector((-0.2, -0.2, 1.15)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 56
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = RENDER_PATH
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = -1.65


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    generate_rock_textures(size=512)

    col = bpy.context.scene.collection
    m_granite = make_rock_material("Mat_Rock_Granite", "rock_granite", normal_strength=1.55)
    m_river = make_rock_material("Mat_Rock_RiverMoss", "rock_river_moss", normal_strength=1.35)
    m_cliff = make_rock_material("Mat_Rock_CliffStrata", "rock_cliff_strata", normal_strength=1.65)
    m_basalt = make_rock_material("Mat_Rock_Basalt", "rock_basalt", normal_strength=1.45)

    assets = [
        (build_granite_boulder(m_granite, col), "rock_granite_boulder.glb"),
        (build_mossy_river_stones(m_river, col), "rock_mossy_river.glb"),
        (build_layered_cliff(m_cliff, col), "rock_layered_cliff.glb"),
        (build_basalt_columns(m_basalt, col), "rock_basalt_columns.glb"),
        (build_scree_cluster(m_granite, col), "rock_scree_cluster.glb"),
    ]

    # Export each rock cleanly at origin (0, 0, 0)
    for obj, fname in assets:
        obj.location = (0.0, 0.0, 0.0)
        export_selected_glb([obj], fname)

    setup_cycles_showcase([o for o, _ in assets])
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"[SAVED] {BLEND_PATH}")

    bpy.ops.render.render(write_still=True)
    print(f"[RENDERED] {RENDER_PATH}")


if __name__ == "__main__":
    main()
