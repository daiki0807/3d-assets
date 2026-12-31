import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Euler

OUT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # city/
MODEL_DIR = os.path.join(OUT_DIR, "models")
TEX_DIR = os.path.join(OUT_DIR, "blender", "textures")
BLEND_PATH = os.path.join(OUT_DIR, "blender", "city_assets_pack.blend")
RENDER_PATH = os.path.join(OUT_DIR, "blender", "city_cycles_showcase.png")

os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(os.path.dirname(BLEND_PATH), exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_img(filename, colorspace="sRGB"):
    img = bpy.data.images.load(os.path.join(TEX_DIR, filename), check_existing=True)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def make_arch_material(
    name,
    albedo_file=None,
    normal_file=None,
    rough_file=None,
    emissive_file=None,
    base_color=(0.8, 0.8, 0.8),
    roughness=0.65,
    metallic=0.05,
    normal_strength=1.0,
    emissive_color=None,
    emissive_strength=0.0,
    alpha=1.0,
):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    if alpha < 1.0:
        mat.blend_method = "BLEND"

    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (540, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if albedo_file:
        t_a = nodes.new("ShaderNodeTexImage")
        t_a.location = (-260, 220)
        t_a.image = load_img(albedo_file, "sRGB")
        links.new(t_a.outputs["Color"], bsdf.inputs["Base Color"])

    if rough_file:
        t_r = nodes.new("ShaderNodeTexImage")
        t_r.location = (-260, -10)
        t_r.image = load_img(rough_file, "Non-Color")
        links.new(t_r.outputs["Color"], bsdf.inputs["Roughness"])

    if normal_file:
        t_n = nodes.new("ShaderNodeTexImage")
        t_n.location = (-360, -280)
        t_n.image = load_img(normal_file, "Non-Color")
        nm = nodes.new("ShaderNodeNormalMap")
        nm.location = (-60, -280)
        nm.inputs["Strength"].default_value = normal_strength
        links.new(t_n.outputs["Color"], nm.inputs["Color"])
        links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    if emissive_file:
        t_e = nodes.new("ShaderNodeTexImage")
        t_e.location = (-260, -520)
        t_e.image = load_img(emissive_file, "sRGB")
        links.new(t_e.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emissive_strength
    elif emissive_color and emissive_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emissive_color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emissive_strength

    return mat


def create_materials():
    return {
        "office": make_arch_material("Mat_Office_CurtainWall", "office_albedo.png", "office_normal.png", "office_roughness.png", "office_emissive.png", metallic=0.45, normal_strength=1.15, emissive_strength=0.45),
        "commercial": make_arch_material("Mat_Commercial_Facade", "commercial_albedo.png", "commercial_normal.png", "commercial_roughness.png", "commercial_emissive.png", metallic=0.12, normal_strength=1.2, emissive_strength=0.45),
        "cement": make_arch_material("Mat_Cast_Cement", "cast_cement.png", "cast_cement_n.png", roughness=.84, metallic=0, normal_strength=.65),
        "lime": make_arch_material("Mat_Lime", "sento_plaster.jpg", roughness=.9, metallic=0),
        "street_glass": make_arch_material("Mat_Street_Glass", "street_glass.png", roughness=.21, metallic=.22, emissive_color=(1., .64, .32), emissive_strength=.18),
        "concrete": make_arch_material("Mat_Concrete_Uchippanashi", "concrete_albedo.png", "concrete_normal.png", "concrete_roughness.png", metallic=0.04, normal_strength=0.95),
        "stone": make_arch_material("Mat_DarkGranite", "stone_albedo.png", "stone_normal.png", "stone_roughness.png", metallic=0.14, normal_strength=1.0),
        "mansion": make_arch_material("Mat_Mansion_Tile", "mansion_albedo.png", "mansion_normal.png", "mansion_roughness.png", metallic=0.05, normal_strength=1.05),
        "cedar": make_arch_material("Mat_Cedar_Timber", "cedar_albedo.png", "cedar_normal.png", "cedar_roughness.png", metallic=0.0, normal_strength=1.1),
        "kawara": make_arch_material("Mat_Kawara_Roof", "kawara_albedo.png", "kawara_normal.png", "kawara_roughness.png", metallic=0.18, normal_strength=1.45),
        "asphalt": make_arch_material("Mat_Street_Asphalt", "asphalt_albedo.png", "asphalt_normal.png", roughness=0.88, metallic=0.04, normal_strength=0.9),
        "ivory": make_arch_material("Mat_Ivory_Render", "ivory_render.png", "ivory_render_normal.png", roughness=.81, metallic=0, normal_strength=.68),
        "charcoal": make_arch_material("Mat_Charcoal_Render", "charcoal_render.png", "charcoal_render_normal.png", roughness=.92, metallic=0, normal_strength=.95),
        "white_panel": make_arch_material("Mat_White_Panel", None, "concrete_normal.png", base_color=(0.88, 0.89, 0.91), roughness=0.48, metallic=0.06, normal_strength=0.32),
        "dark_plaster": make_arch_material("Mat_Dark_Plaster", None, "concrete_normal.png", base_color=(0.16, 0.15, 0.17), roughness=0.88, normal_strength=0.45),
        "cream_plaster": make_arch_material("Mat_Cream_Plaster", None, "concrete_normal.png", base_color=(0.84, 0.78, 0.69), roughness=0.86, normal_strength=0.40),
        # 屋上・床・看板の側面用（窓・レンガ・看板の絵が水平面や裏面に出ないようにする）
        "roof": make_arch_material("Mat_Roof_Waterproof", base_color=(0.27, 0.31, 0.29), roughness=0.82),
        "deck": make_arch_material("Mat_Plain_Deck", base_color=(0.40, 0.40, 0.39), roughness=0.88),
        "sign_navy": make_arch_material("Mat_Sign_Navy", base_color=(0.018, 0.035, 0.10), roughness=0.35),
        "sign_white": make_arch_material("Mat_Sign_White", base_color=(0.80, 0.78, 0.73), roughness=0.40),
        "vending_body": make_arch_material("Mat_Vending_Body", base_color=(0.60, 0.035, 0.03), roughness=0.30, metallic=0.1),
        "dark_metal": make_arch_material("Mat_Dark_Metal", base_color=(0.12, 0.14, 0.17), roughness=0.30, metallic=0.84),
        "light_metal": make_arch_material("Mat_Light_Metal", base_color=(0.64, 0.68, 0.73), roughness=0.34, metallic=0.76),
        "gold": make_arch_material("Mat_Gold_Brass", base_color=(0.88, 0.70, 0.28), roughness=0.22, metallic=0.90),
        "warm_glass": make_arch_material("Mat_Warm_Glass", base_color=(0.24, 0.34, 0.44), roughness=0.08, metallic=0.45, emissive_color=(1.0, 0.80, 0.48), emissive_strength=0.65),
        "bright_glass": make_arch_material("Mat_Bright_ShopGlass", base_color=(0.55, 0.74, 0.86), roughness=0.08, metallic=0.32, emissive_color=(0.90, 0.96, 1.0), emissive_strength=0.85),
        "frosted_glass": make_arch_material("Mat_Frosted_Glass", base_color=(0.72, 0.82, 0.88), roughness=0.24, metallic=0.12, alpha=0.65),
        "awning_red": make_arch_material("Mat_Awning_Red", base_color=(0.58, 0.11, 0.11), roughness=0.90),
        "awning_navy": make_arch_material("Mat_Awning_Navy", base_color=(0.10, 0.18, 0.32), roughness=0.90),
        "beacon_red": make_arch_material("Mat_Beacon_Red", base_color=(0.95, 0.15, 0.12), roughness=0.20, emissive_color=(1.0, 0.16, 0.12), emissive_strength=2.2),
        "red_lantern": make_arch_material("Mat_Red_Lantern", base_color=(0.85, 0.14, 0.11), roughness=0.52, emissive_color=(1.0, 0.28, 0.14), emissive_strength=1.4),
        "lamp_glow": make_arch_material("Mat_StreetLamp_Glow", base_color=(1.0, 0.97, 0.88), roughness=0.18, emissive_color=(1.0, 0.90, 0.68), emissive_strength=1.8),
        "sig_green": make_arch_material("Mat_Signal_Green", base_color=(0.06, 0.72, 0.48), roughness=0.18, emissive_color=(0.08, 0.92, 0.62), emissive_strength=2.0),
        "sig_yellow": make_arch_material("Mat_Signal_Yellow", base_color=(0.24, 0.18, 0.05), roughness=0.24, emissive_color=(0.95, 0.65, 0.05), emissive_strength=0.15),
        "sig_red": make_arch_material("Mat_Signal_Red", base_color=(0.26, 0.06, 0.06), roughness=0.24, emissive_color=(0.95, 0.20, 0.20), emissive_strength=0.15),
        # Illuminated Signboards
        "konbini_sign": make_arch_material("Mat_Konbini_Sign", "konbini_sign.png", emissive_file="konbini_sign.png", roughness=0.28, emissive_strength=0.65),
        "koban_sign": make_arch_material("Mat_Koban_Sign", "koban_sign.png", emissive_file="koban_sign.png", roughness=0.28, emissive_strength=0.55),
        "ramen_sign": make_arch_material("Mat_Ramen_Sign", "ramen_sign.png", emissive_file="ramen_sign.png", roughness=0.38, emissive_strength=0.60),
        "parking_sign": make_arch_material("Mat_Parking_Sign", "parking_sign.png", emissive_file="parking_sign.png", roughness=0.24, emissive_strength=0.75),
        "sign_red": make_arch_material("Mat_SideSign_Red", "sign_red.png", emissive_file="sign_red.png", roughness=0.25, emissive_strength=0.75),
        "sign_blue": make_arch_material("Mat_SideSign_Blue", "sign_blue.png", emissive_file="sign_blue.png", roughness=0.25, emissive_strength=0.75),
        "vending_front": make_arch_material("Mat_Vending_Front", "vending_front.png", emissive_file="vending_front.png", roughness=0.25, metallic=0.15, emissive_strength=0.55),
        "bus_sign": make_arch_material("Mat_Bus_Sign", "bus_sign.png", emissive_file="bus_sign.png", roughness=0.32, emissive_strength=0.35),
        "hazard": make_arch_material("Mat_Hazard_Stripe", "hazard_stripe.png", roughness=0.48, metallic=0.1),
    }


def apply_box_uv(mesh, tile_size_m=4.0, stretch_unit=False):
    """Applies clean tri-planar box UVs in real-world meters (or [0,1] fit for signboards)."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()

    if stretch_unit:
        xs = [v.co.x for v in bm.verts]
        ys = [v.co.y for v in bm.verts]
        zs = [v.co.z for v in bm.verts]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        min_z, max_z = min(zs), max(zs)
        dx = max(1e-5, max_x - min_x)
        dy = max(1e-5, max_y - min_y)
        dz = max(1e-5, max_z - min_z)
        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for loop in f.loops:
                c = loop.vert.co
                if ay >= ax and ay >= az:
                    u = (c.x - min_x) / dx if n.y <= 0 else (max_x - c.x) / dx
                    v = (c.z - min_z) / dz
                elif ax >= ay and ax >= az:
                    u = (c.y - min_y) / dy if n.x >= 0 else (max_y - c.y) / dy
                    v = (c.z - min_z) / dz
                else:
                    u = (c.x - min_x) / dx
                    v = (c.y - min_y) / dy
                loop[uv_layer].uv = (u, v)
    else:
        inv = 1.0 / max(0.05, tile_size_m)
        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for loop in f.loops:
                c = loop.vert.co
                if ay >= ax and ay >= az:
                    loop[uv_layer].uv = (c.x * inv, c.z * inv)
                elif ax >= ay and ax >= az:
                    loop[uv_layer].uv = (c.y * inv, c.z * inv)
                else:
                    loop[uv_layer].uv = (c.x * inv, c.y * inv)

    bm.to_mesh(mesh)
    bm.free()


def apply_facade_uv(mesh, row_h, col_w, tex_rows, tex_cols):
    """窓つきの壁用UV。1階=1段、面の幅=整数列にそろえ、窓が階の境や角で切れないようにする"""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv = bm.loops.layers.uv.verify()
    lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
    hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
    for f in bm.faces:
        n = f.normal
        if abs(n.z) > max(abs(n.x), abs(n.y)):
            continue
        i = 0 if abs(n.y) >= abs(n.x) else 1
        cols = max(1, round((hi[i] - lo[i]) / col_w))
        flip = (n.y > 0) if i == 0 else (n.x < 0)
        shift = {(0, False): 0, (0, True): 2, (1, False): 1, (1, True): 3}[(i, flip)]
        for loop in f.loops:
            c = loop.vert.co
            s = (c[i] - lo[i]) / (hi[i] - lo[i])
            s = 1.0 - s if flip else s
            loop[uv].uv = ((s * cols + shift) / tex_cols, (c.z - lo[2]) / row_h / tex_rows)
    bm.to_mesh(mesh)
    bm.free()


class CityBuilder:
    """Helper using glTF coordinates (gx=right, gy=up, gz=front+Z) mapped cleanly to Blender Z-up."""
    def __init__(self, col):
        self.col = col
        self.objs = []

    def _to_bl(self, gx, gy, gz):
        return Vector((gx, -gz, gy))

    def glazing(self, name, w, h, d, gx, gy, gz, mats, panes, wood=False):
        frame = mats["cedar" if wood else "dark_metal"]
        self.box(name, w, h, d, gx, gy, gz, mats["street_glass"], bevel=.008,
                 fit_uv=True, art=("front",), edge=frame)
        front = gz + d/2 - .014
        for i in range(panes+1):
            x = gx + (w-.056)*(i/panes-.5)
            self.box(f"{name}_Stile_{i}", .056, h, .06, x, gy, front, frame, bevel=.005)
        levels = [.03,h-.03]
        if h >= 1.7:
            levels.append(h*.78)
        for i, level in enumerate(levels):
            self.box(f"{name}_Rail_{i}", w, .06, .056, gx, gy-h/2+level, front, frame, bevel=.005)

    def box(self, name, w, h, d, gx, gy, gz, mat, rot_x=0.0, rot_y=0.0, rot_z=0.0, bevel=0.025, uv_scale=4.0, fit_uv=False, top=None, art=None, edge=None, facade=None):
        """top: 上下面の材質 / art: 絵を出す面(front,left,right)と edge: それ以外の面の材質 / facade: 窓割り"""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
        if bevel > 0.0 and min(w, h, d) > bevel * 3.5:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
        mesh = bpy.data.meshes.new(name)
        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()
        apply_box_uv(mesh, tile_size_m=uv_scale, stretch_unit=fit_uv)

        obj = bpy.data.objects.new(name, mesh)
        obj.location = self._to_bl(gx, gy, gz)
        # Map glTF rotations to Blender Z-up
        obj.rotation_euler = Euler((rot_x, -rot_z, rot_y), "XYZ")
        obj.data.materials.append(mat)
        if facade:
            apply_facade_uv(mesh, *facade)
        if top:
            obj.data.materials.append(top)
            for p in mesh.polygons:
                if abs(p.normal.z) > 0.6:
                    p.material_index = 1
        if art:
            axes = [{"front": Vector((0, -1, 0)), "left": Vector((-1, 0, 0)), "right": Vector((1, 0, 0))}[a] for a in art]
            obj.data.materials.append(edge)
            for p in mesh.polygons:
                if max(p.normal.dot(a) for a in axes) < 0.95:
                    p.material_index = 1
        self.col.objects.link(obj)
        self.objs.append(obj)
        return obj

    def cyl(self, name, r_top, r_bot, h, gx, gy, gz, mat, segs=16, rot_x=0.0, rot_y=0.0, rot_z=0.0, uv_scale=2.0, fit_uv=False):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r_bot, radius2=r_top, depth=h)
        for f in bm.faces:
            f.smooth = True
        mesh = bpy.data.meshes.new(name)
        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()
        apply_box_uv(mesh, tile_size_m=uv_scale, stretch_unit=fit_uv)

        obj = bpy.data.objects.new(name, mesh)
        obj.location = self._to_bl(gx, gy, gz)
        obj.rotation_euler = Euler((rot_x, -rot_z, rot_y), "XYZ")
        obj.data.materials.append(mat)
        self.col.objects.link(obj)
        self.objs.append(obj)
        return obj

    def sphere(self, name, r, gx, gy, gz, mat, scale=(1, 1, 1)):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=r)
        bmesh.ops.scale(bm, vec=(scale[0], scale[2], scale[1]), verts=bm.verts)
        for f in bm.faces:
            f.smooth = True
        mesh = bpy.data.meshes.new(name)
        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        obj.location = self._to_bl(gx, gy, gz)
        obj.data.materials.append(mat)
        self.col.objects.link(obj)
        self.objs.append(obj)
        return obj


# ==============================================================================
# 11 JAPANESE CITY ASSETS (Blender 4.0 Beveled PBR)
# ==============================================================================
def build_office_tower(m, col):
    b = CityBuilder(col)
    b.box("Office_Plinth", 12.5, 0.2, 10.6, 0, 0.1, 0.15, m["stone"], uv_scale=3.0)
    b.box("Office_Lobby", 12.0, 4.0, 10.0, 0, 2.0, 0, m["stone"], bevel=0.05, uv_scale=3.5)
    b.glazing("Office_EntranceGlass", 5.2, 3.1, 0.3, 0, 1.55, 4.92, m, 4)
    b.box("Office_Canopy", 6.2, 0.32, 1.6, 0, 3.35, 5.55, m["dark_metal"], bevel=0.03)
    b.box("Office_PillarL", 0.28, 3.2, 0.28, -2.7, 1.6, 6.1, m["dark_metal"], bevel=0.02)
    b.box("Office_PillarR", 0.28, 3.2, 0.28, 2.7, 1.6, 6.1, m["dark_metal"], bevel=0.02)

    b.box("Office_TowerBody", 11.6, 22.0, 9.6, 0, 15.0, 0, m["office"], bevel=0.04, uv_scale=4.0, top=m["roof"], facade=(2.75, 1.93, 4, 4))
    for idx, (cx, cz) in enumerate([(-5.85, -4.85), (5.85, -4.85), (-5.85, 4.85), (5.85, 4.85)]):
        b.box(f"Office_CornerFin_{idx+1}", 0.48, 22.6, 0.48, cx, 15.0, cz, m["cement"], bevel=0.03, uv_scale=4.0)
    for f in range(1, 8):
        b.box(f"Office_FloorLedge_{f}", 11.95, 0.24, 9.95, 0, 4.0 + f * 2.75, 0, m["cement"], bevel=0.02, uv_scale=4.0)

    b.box("Office_ParapetF", 12.1, 1.1, 0.4, 0, 26.55, 4.85, m["cement"], bevel=0.03)
    b.box("Office_ParapetB", 12.1, 1.1, 0.4, 0, 26.55, -4.85, m["cement"], bevel=0.03)
    b.box("Office_ParapetL", 0.4, 1.1, 9.3, -5.85, 26.55, 0, m["cement"], bevel=0.03)
    b.box("Office_ParapetR", 0.4, 1.1, 9.3, 5.85, 26.55, 0, m["cement"], bevel=0.03)
    b.box("Office_Penthouse", 4.6, 2.6, 4.0, -1.8, 27.3, -1.0, m["cement"], bevel=0.04, top=m["roof"])
    b.box("Office_HVAC1", 2.2, 1.3, 1.8, 2.8, 26.65, -1.5, m["light_metal"], bevel=0.03)
    b.box("Office_HVAC2", 2.2, 1.3, 1.8, 2.8, 26.65, 1.0, m["light_metal"], bevel=0.03)
    b.cyl("Office_Antenna", 0.06, 0.14, 3.2, -1.8, 30.2, -1.0, m["light_metal"], segs=10)
    b.sphere("Office_Beacon", 0.16, -1.8, 31.85, -1.0, m["beacon_red"])
    return b.objs


def build_commercial_building(m, col):
    b = CityBuilder(col)
    b.box("Comm_1FBase", 8.0, 3.6, 8.0, 0, 1.8, 0, m["stone"], bevel=0.04, uv_scale=3.0)
    b.glazing("Comm_ShopWin", 4.6, 2.5, 0.2, -1.0, 1.35, 3.98, m, 4)
    b.box("Comm_Entry", 1.6, 2.5, 0.2, 2.5, 1.35, 3.98, m["dark_metal"], bevel=0.02)
    b.box("Comm_Awning", 5.2, 0.16, 1.25, -1.0, 2.95, 4.45, m["awning_red"], rot_x=0.28, bevel=0.02)

    b.box("Comm_Upper", 8.0, 12.4, 8.0, 0, 9.8, 0, m["commercial"], bevel=0.04, uv_scale=4.0, top=m["roof"], facade=(3.1, 2.0, 3, 3))
    for idx, y in enumerate([6.7, 9.8, 12.9, 16.0]):
        b.box(f"Comm_Ledge_{idx+1}", 8.28, 0.28, 0.44, 0, y, 4.08, m["cement"], bevel=0.02)
    for idx, y in enumerate([7.15, 10.25, 13.35]):
        b.box(f"Comm_AC_{idx+1}", 0.82, 0.62, 0.36, -2.9, y, 4.18, m["light_metal"], bevel=0.02)
        b.box(f"Comm_ACFan_{idx+1}", 0.36, 0.36, 0.04, -2.75, y, 4.37, m["dark_metal"], bevel=0.0)
    b.cyl("Comm_Pipe", 0.08, 0.08, 15.8, 3.85, 8.0, 4.08, m["dark_metal"], segs=8)

    b.box("Comm_SignRed", 0.28, 5.4, 1.05, 4.55, 10.6, 3.3, m["sign_red"], bevel=0.02, fit_uv=True, art=("left", "right"), edge=m["dark_metal"])
    for idx, (sx, sy) in enumerate([(4.2, 8.7), (4.2, 12.5), (-4.2, 10.4), (-4.2, 13.6)]):
        b.box(f"Comm_SignBracket_{idx+1}", 0.5, 0.07, 0.07, sx, sy, 3.3, m["dark_metal"], bevel=0.0)
    b.box("Comm_SignBlue", 0.28, 4.6, 0.95, -4.5, 12.0, 3.3, m["sign_blue"], bevel=0.02, fit_uv=True, art=("left", "right"), edge=m["dark_metal"])
    b.box("Comm_ParapetF", 8.2, 0.85, 0.3, 0, 16.42, 3.9, m["cement"], bevel=0.02)
    b.box("Comm_ParapetB", 8.2, 0.85, 0.3, 0, 16.42, -3.9, m["cement"], bevel=0.02)
    b.box("Comm_ParapetL", 0.3, 0.85, 7.5, -3.95, 16.42, 0, m["cement"], bevel=0.02)
    b.box("Comm_ParapetR", 0.3, 0.85, 7.5, 3.95, 16.42, 0, m["cement"], bevel=0.02)
    b.box("Comm_WaterTank", 1.8, 1.5, 1.8, -1.8, 17.55, -1.6, m["light_metal"], bevel=0.04)
    b.box("Comm_TankStand", 1.6, 0.8, 1.6, -1.8, 16.4, -1.6, m["dark_metal"], bevel=0.02)
    return b.objs


def build_apartment_building(m, col):
    b = CityBuilder(col)
    b.box("Mansion_Body", 14.0, 15.0, 8.8, 0, 7.5, -0.4, m["mansion"], bevel=0.05, uv_scale=3.8, top=m["roof"])
    b.box("Mansion_EntryFrame", 4.4, 3.0, 1.5, 0, 1.5, 4.4, m["stone"], bevel=0.04)
    b.glazing("Mansion_LobbyGlass", 3.2, 2.4, 0.2, 0, 1.25, 5.1, m, 4)
    b.box("Mansion_Canopy", 4.8, 0.26, 2.0, 0, 3.05, 4.65, m["cement"], bevel=0.03)
    b.glazing("Mansion_1FWinL", 2.6, 1.7, 0.16, -4.6, 1.55, 4.02, m, 2)
    b.glazing("Mansion_1FWinR", 2.6, 1.7, 0.16, 4.6, 1.55, 4.02, m, 2)

    for f in range(1, 5):
        fy = f * 3.0
        b.box(f"Mansion_Slab_{f}F", 14.2, 0.22, 1.4, 0, fy + 0.11, 4.65, m["cement"], bevel=0.02)
        b.box(f"Mansion_RailGlass_{f}F", 14.1, 1.05, 0.08, 0, fy + 0.72, 5.3, m["frosted_glass"], bevel=0.0)
        b.box(f"Mansion_RailTop_{f}F", 14.2, 0.08, 0.12, 0, fy + 1.26, 5.3, m["dark_metal"], bevel=0.01)
        for sIdx, sx in enumerate([-7.02, 7.02]):  # バルコニーの両端（開いたままだった）
            b.box(f"Mansion_RailSide_{f}F_{sIdx}", 0.06, 1.05, 1.26, sx, fy + 0.72, 4.63, m["frosted_glass"], bevel=0.0)
            b.box(f"Mansion_RailSideTop_{f}F_{sIdx}", 0.12, 0.08, 1.24, sx, fy + 1.26, 4.62, m["dark_metal"], bevel=0.0)
        for pIdx, px in enumerate([-2.2, 2.2]):
            b.box(f"Mansion_Div_{f}F_{pIdx}", 0.1, 2.4, 1.25, px, fy + 1.35, 4.62, m["cement"], bevel=0.01)
        for uIdx, ux in enumerate([-4.4, 0.0, 4.4]):
            b.box(f"Mansion_Door_{f}F_{uIdx}", 2.9, 2.15, 0.15, ux, fy + 1.25, 4.02, m["warm_glass"], bevel=0.01)
            b.box(f"Mansion_Mullion_{f}F_{uIdx}", 0.08, 2.17, 0.18, ux, fy + 1.25, 4.03, m["dark_metal"], bevel=0.0)

    b.box("Mansion_ParapetF", 14.2, 0.9, 0.35, 0, 15.45, 3.9, m["cement"], bevel=0.03)
    b.box("Mansion_ParapetB", 14.2, 0.9, 0.35, 0, 15.45, -4.65, m["cement"], bevel=0.03)
    b.box("Mansion_ParapetL", 0.35, 0.9, 8.2, -6.95, 15.45, -0.375, m["cement"], bevel=0.03)
    b.box("Mansion_ParapetR", 0.35, 0.9, 8.2, 6.95, 15.45, -0.375, m["cement"], bevel=0.03)
    b.box("Mansion_Penthouse", 3.6, 2.2, 3.2, 0, 16.1, -1.6, m["mansion"], bevel=0.04, uv_scale=3.8, top=m["roof"])
    b.box("Mansion_PentRoof", 3.8, 0.2, 3.4, 0, 17.25, -1.6, m["cement"], bevel=0.02, top=m["roof"])
    return b.objs


def build_convenience_store(m, col):
    b = CityBuilder(col)
    b.box("Konbini_Body", 10.0, 3.8, 7.0, 0, 1.9, 0, m["ivory"], bevel=.012, fit_uv=True)
    for side in (-1, 1):
        sx = side * 5
        b.box(f"Konbini_Flashing_{side}", .074, .044, 7.0, sx, 0.35, 0, m["light_metal"], bevel=.006)
        for corner in (-1, 1):
            b.box(f"Konbini_Trim_{side}_{corner}", .092, 2.525, .092, sx, 1.6125, corner * 3.5, m["light_metal"], bevel=.006)
        # Downspout and retaining bands just inside the plinth footprint
        px = sx + side * .048
        b.cyl(f"Konbini_Pipe_{side}", .041, .041, 2.525, px, 1.6125, -3.08, m["light_metal"])
        for j, level in enumerate((0.63, 2.555)):
            b.cyl(f"Konbini_Band_{side}_{j}", .05, .05, .033, px, level, -3.08, m["dark_metal"])
    b.box("Konbini_Base", 10.1, 0.35, 7.1, 0, 0.175, 0, m["stone"], bevel=0.02)
    b.box("Konbini_FasciaF", 10.35, 0.95, 0.35, 0, 3.35, 3.6, m["konbini_sign"], bevel=0.02, fit_uv=True, art=("front",), edge=m["sign_white"])
    b.box("Konbini_FasciaL", 0.25, 0.95, 6.97, -5.08, 3.35, -0.06, m["konbini_sign"], bevel=0.01, fit_uv=True, art=("left",), edge=m["sign_white"])
    b.box("Konbini_FasciaR", 0.25, 0.95, 6.97, 5.08, 3.35, -0.06, m["konbini_sign"], bevel=0.01, fit_uv=True, art=("right",), edge=m["sign_white"])
    b.box("Konbini_Canopy", 10.45, 0.16, 0.95, 0, 2.86, 3.88, m["dark_metal"], bevel=0.02)
    b.box("Konbini_WinL", 3.6, 2.35, 0.16, -2.8, 1.48, 3.5, m["bright_glass"], bevel=0.01)
    b.box("Konbini_WinR", 2.6, 2.35, 0.16, 3.2, 1.48, 3.5, m["bright_glass"], bevel=0.01)
    b.box("Konbini_Doors", 2.2, 2.35, 0.18, 0.4, 1.48, 3.51, m["bright_glass"], bevel=0.01)
    b.box("Konbini_DoorFrame", 0.08, 2.39, 0.22, 0.4, 1.48, 3.53, m["dark_metal"], bevel=0.0)
    for idx, mx in enumerate([-4.6, -1.0, 1.85, 4.5]):
        b.box(f"Konbini_Mullion_{idx+1}", 0.1, 2.4, 0.2, mx, 1.48, 3.52, m["dark_metal"], bevel=0.01)
    b.box("Konbini_Vending", 0.95, 1.85, 0.65, -4.3, 0.925, 3.85, m["vending_front"], bevel=0.02, fit_uv=True, art=("front",), edge=m["vending_body"])
    b.box("Konbini_Trash", 0.75, 0.85, 0.5, 4.35, 0.425, 3.8, m["light_metal"], bevel=0.02)
    for idx, bx in enumerate([-2.6, -0.9, 1.9, 3.3]):
        b.cyl(f"Konbini_Bollard_{idx+1}", 0.065, 0.065, 0.72, bx, 0.36, 4.25, m["light_metal"], segs=10)
    b.box("Konbini_HVAC1", 1.8, 0.65, 1.2, -2.0, 4.12, -1.4, m["light_metal"], bevel=0.03)
    b.box("Konbini_HVAC2", 1.4, 0.55, 1.1, 1.6, 4.07, -1.6, m["light_metal"], bevel=0.03)
    return b.objs


def build_townhouse_shop(m, col):
    b = CityBuilder(col)
    b.box("Town_1F", 6.4, 3.2, 7.8, 0, 1.6, 0, m["charcoal"], bevel=.014, fit_uv=True)
    b.box("Town_2F", 6.4, 2.8, 7.8, 0, 4.6, 0, m["lime"], bevel=0.03)
    for side in (-1, 1):
        for i, z in enumerate((-3.85, -1.3, 1.3)):
            b.box(f"Town_Timber_{side}_{i}", .14, 6., .15, side*3.17, 3., z, m["cedar"], bevel=.009)
        b.box(f"Town_Sill_{side}", .16, .19, 7.8, side*3.17, .105, 0, m["stone"], bevel=.012)
    b.box("Town_MidBeam", 6.56, 0.24, 7.96, 0, 3.22, 0, m["cedar"], bevel=0.02, uv_scale=2.5)
    b.box("Town_PostL", 0.22, 6.0, 0.22, -3.18, 3.0, 3.88, m["cedar"], bevel=0.02, uv_scale=2.5)
    b.box("Town_PostR", 0.22, 6.0, 0.22, 3.18, 3.0, 3.88, m["cedar"], bevel=0.02, uv_scale=2.5)
    b.glazing("Town_CafeWin", 3.2, 2.0, 0.16, -1.1, 1.25, 3.9, m, 4, wood=True)
    b.box("Town_Door", 1.35, 2.25, 0.18, 1.8, 1.125, 3.9, m["cedar"], bevel=0.02, uv_scale=2.0)
    b.glazing("Town_DoorGlass", 0.72, 1.0, 0.2, 1.8, 1.48, 3.92, m, 2, wood=True)
    b.box("Town_Step", 1.75, 0.14, 0.55, 1.8, 0.07, 4.18, m["stone"], bevel=0.02)
    b.box("Town_1FEave", 6.8, 0.16, 1.15, 0, 3.0, 4.3, m["kawara"], rot_x=0.24, bevel=0.02, uv_scale=2.2)
    for idx, nx in enumerate([-1.9, -1.1, -0.3]):
        b.box(f"Town_Noren_{idx+1}", 0.68, 0.72, 0.05, nx, 2.52, 4.45, m["awning_navy"], bevel=0.01)
    b.sphere("Town_Lantern", 0.18, 2.75, 2.38, 4.32, m["warm_glass"], scale=(0.85, 1.35, 0.85))
    b.cyl("Town_LanternCord", 0.012, 0.012, 0.36, 2.75, 2.77, 4.32, m["dark_metal"], segs=6)
    b.glazing("Town_2FWin", 4.2, 1.5, 0.16, 0, 4.65, 3.9, m, 1, wood=True)
    for i in range(-7, 8):
        b.box(f"Town_Koshi_{i+8}", 0.07, 1.56, 0.12, i * 0.28, 4.65, 4.02, m["cedar"], bevel=0.0, uv_scale=2.0)
    b.box("Town_RoofF", 7.1, 0.22, 5.1, 0, 6.88, 2.2, m["kawara"], rot_x=0.42, bevel=0.03, uv_scale=2.4)
    b.box("Town_RoofB", 7.08, 0.22, 5.1, 0, 6.88, -2.2, m["kawara"], rot_x=-0.42, bevel=0.03, uv_scale=2.4)
    b.box("Town_Ridge", 7.2, 0.34, 0.42, 0, 7.95, 0, m["kawara"], bevel=0.03, uv_scale=2.0)
    # Gable triangular fill wall
    bm = bmesh.new()
    v0 = bm.verts.new((-3.19, -3.9, 6.0))
    v1 = bm.verts.new((-3.19, 3.9, 6.0))
    v2 = bm.verts.new((-3.19, 0.0, 7.85))
    f = bm.faces.new((v0, v1, v2))
    res = bmesh.ops.extrude_face_region(bm, geom=[f])
    ext_v = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=ext_v, vec=(6.38, 0, 0))
    mesh = bpy.data.meshes.new("Town_Gable")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    apply_box_uv(mesh, 3.0)
    gobj = bpy.data.objects.new("Town_Gable", mesh)
    gobj.data.materials.append(m["lime"])
    col.objects.link(gobj)
    b.objs.append(gobj)
    return b.objs


def build_police_box(m, col):
    b = CityBuilder(col)
    b.box("Koban_Plinth", 5.1, 0.22, 4.3, 0, 0.11, 0, m["stone"], bevel=0.02)
    b.box("Koban_Body", 4.8, 3.3, 4.0, 0, 1.87, 0, m["ivory"], bevel=.014, fit_uv=True)
    b.box("Koban_PilL", 0.28, 3.35, 0.32, -2.38, 1.89, 1.95, m["stone"], bevel=0.02)
    b.box("Koban_PilR", 0.28, 3.35, 0.32, 2.38, 1.89, 1.95, m["stone"], bevel=0.02)
    b.glazing("Koban_Win", 2.2, 1.8, 0.18, -0.95, 1.7, 1.98, m, 2)
    b.glazing("Koban_Door", 1.2, 2.35, 0.18, 1.15, 1.38, 1.98, m, 1)
    b.box("Koban_Roof", 5.3, 0.36, 4.7, 0, 3.68, 0.25, m["stone"], bevel=0.04, top=m["roof"])
    b.box("Koban_Sign", 3.1, 0.62, 0.18, 0, 3.68, 2.62, m["koban_sign"], bevel=0.02, fit_uv=True, art=("front",), edge=m["sign_navy"])
    b.cyl("Koban_Crest", 0.24, 0.24, 0.08, 0, 2.95, 2.05, m["gold"], segs=16, rot_x=math.pi / 2)
    b.sphere("Koban_RedLamp", 0.17, 2.05, 2.92, 2.24, m["beacon_red"])
    b.box("Koban_LampBase", 0.12, 0.12, 0.16, 2.05, 2.92, 2.06, m["dark_metal"], bevel=0.0)
    b.box("Koban_AC", 1.1, 0.55, 0.75, -1.2, 4.13, -0.8, m["light_metal"], bevel=0.02)
    return b.objs


def build_ramen_shop(m, col):
    b = CityBuilder(col)
    b.box("Ramen_Plinth", 6.1, 0.18, 6.1, 0, 0.09, 0, m["stone"], bevel=0.02)
    b.box("Ramen_Body", 5.8, 3.6, 5.8, 0, 1.98, 0, m["charcoal"], bevel=.012, fit_uv=True)
    for side in (-1, 1):
        sx = side * 2.9
        b.box(f"Ramen_Flashing_{side}", .074, .044, 5.8, sx, 0.18, 0, m["dark_metal"], bevel=.006)
        for corner in (-1, 1):
            b.box(f"Ramen_Trim_{side}_{corner}", .092, 3.565, .092, sx, 1.9625000000000001, corner * 2.9, m["cedar"], bevel=.006)
        # Downspout and retaining bands just inside the plinth footprint
        px = sx + side * .048
        b.cyl(f"Ramen_Pipe_{side}", .041, .041, 3.565, px, 1.9625000000000001, -2.48, m["dark_metal"])
        for j, level in enumerate((0.46, 3.4250000000000003)):
            b.cyl(f"Ramen_Band_{side}_{j}", .05, .05, .033, px, level, -2.48, m["dark_metal"])
    b.box("Ramen_WoodBase", 5.88, 1.15, 0.12, 0, 0.75, 2.9, m["cedar"], bevel=0.02, uv_scale=2.2)
    for i in range(-5, 6):
        if -1 <= i <= 2:
            continue
        b.box(f"Ramen_Slat_{i+6}", 0.09, 2.35, 0.12, i * 0.48, 2.0, 2.94, m["cedar"], bevel=0.0, uv_scale=2.0)
    b.box("Ramen_Win", 2.2, 1.5, 0.15, -1.5, 2.05, 2.88, m["warm_glass"], bevel=0.01)
    b.box("Ramen_Door", 1.6, 2.25, 0.16, 0.75, 1.3, 2.89, m["cedar"], bevel=0.02)
    b.box("Ramen_DoorGlass", 1.15, 1.25, 0.18, 0.75, 1.62, 2.9, m["warm_glass"], bevel=0.01)
    b.box("Ramen_Eave", 6.2, 0.18, 1.3, 0, 3.15, 3.35, m["kawara"], rot_x=0.25, bevel=0.02, uv_scale=2.2)
    for idx, nx in enumerate([0.15, 0.75, 1.35]):
        b.box(f"Ramen_Noren_{idx+1}", 0.52, 0.76, 0.05, nx, 2.52, 3.42, m["awning_red"], bevel=0.01)
    for idx, lx in enumerate([-2.35, 2.35]):
        b.sphere(f"Ramen_Lantern_{idx+1}", 0.24, lx, 2.48, 3.42, m["red_lantern"], scale=(0.85, 1.45, 0.85))
        b.cyl(f"Ramen_LanternCord_{idx+1}", 0.012, 0.012, 0.28, lx, 2.94, 3.42, m["dark_metal"], segs=6)
    b.box("Ramen_Sign", 4.4, 0.95, 0.22, 0, 4.18, 2.96, m["ramen_sign"], bevel=0.02, fit_uv=True, art=("front",), edge=m["sign_white"])
    b.box("Ramen_Roof", 6.0, 0.55, 6.0, 0, 4.02, 0, m["charcoal"], fit_uv=True, bevel=0.03, top=m["roof"])
    b.cyl("Ramen_Duct", 0.26, 0.26, 1.45, -1.9, 4.65, -1.6, m["light_metal"], segs=12)
    b.box("Ramen_Hood", 0.72, 0.55, 0.72, -1.9, 5.25, -1.6, m["light_metal"], bevel=0.02)
    return b.objs


def build_parking_tower(m, col):
    b = CityBuilder(col)
    b.box("Park_Pad", 11.3, 0.2, 9.4, 0, 0.1, 0, m["asphalt"], bevel=0.01, uv_scale=4.0)
    for ix, cx in enumerate([-5.1, 0, 5.1]):
        for iz, cz in enumerate([-4.1, 4.1]):
            if ix == 1 and iz == 1:
                continue
            b.box(f"Park_Col_{ix}_{iz}", 0.52, 9.9, 0.52, cx, 4.95, cz, m["cement"], bevel=0.03)
    for lv in range(1, 4):
        yd = lv * 3.1
        b.box(f"Park_Slab_{lv}F", 11.0, 0.34, 9.0, 0, yd, 0, m["cement"], bevel=0.03, top=m["deck"])
        b.box(f"Park_PF_{lv}F", 11.1, 1.05, 0.28, 0, yd + 0.68, 4.36, m["cement"], bevel=0.02)
        b.box(f"Park_PB_{lv}F", 11.1, 1.05, 0.28, 0, yd + 0.68, -4.36, m["cement"], bevel=0.02)
        b.box(f"Park_PL_{lv}F", 0.28, 1.05, 8.44, -5.36, yd + 0.68, 0, m["cement"], bevel=0.02)
        b.box(f"Park_PR_{lv}F", 0.28, 1.05, 8.44, 5.36, yd + 0.68, 0, m["cement"], bevel=0.02)
        b.box(f"Park_Rail_{lv}F", 11.0, 0.08, 0.08, 0, yd + 1.48, 4.36, m["dark_metal"], bevel=0.0)
        for pi in range(7):
            b.box(f"Park_RailPost_{lv}F_{pi+1}", 0.06, 0.26, 0.06, -5.34 + pi * 1.78, yd + 1.32, 4.36, m["dark_metal"], bevel=0.0)
    b.box("Park_Core", 2.8, 11.1, 3.2, -3.6, 5.55, -2.4, m["stone"], bevel=0.04, top=m["roof"])
    b.box("Park_HeightBar", 7.6, 0.36, 0.24, 0.8, 2.65, 4.35, m["hazard"], bevel=0.01, fit_uv=True)
    for idx, hx in enumerate([-2.4, 4.0]):
        b.cyl(f"Park_BarHanger_{idx+1}", 0.02, 0.02, 0.18, hx, 2.88, 4.35, m["dark_metal"], segs=8)
    b.box("Park_Ticket", 0.45, 1.05, 0.45, -2.4, 0.58, 4.2, m["light_metal"], bevel=0.02)
    b.box("Park_Gate", 3.2, 0.09, 0.09, -0.65, 0.92, 4.2, m["hazard"], bevel=0.0, fit_uv=True)
    b.box("Park_BlueSign", 0.28, 2.2, 2.2, 5.75, 7.2, 3.4, m["parking_sign"], bevel=0.02, fit_uv=True, art=("left", "right"), edge=m["light_metal"])
    for idx, bz in enumerate([3.0, 3.8]):
        b.box(f"Park_SignBracket_{idx+1}", 0.18, 0.1, 0.1, 5.55, 6.9, bz, m["dark_metal"], bevel=0.0)
    return b.objs


def build_utility_pole(m, col):
    b = CityBuilder(col)
    b.cyl("Pole_Shaft", 0.11, 0.19, 9.5, 0, 4.75, 0, m["concrete"], segs=16)
    b.cyl("Pole_Hazard", 0.188, 0.198, 1.0, 0, 1.3, 0, m["hazard"], segs=16, fit_uv=True)
    b.cyl("Pole_Transformer", 0.28, 0.28, 0.92, 0.38, 6.75, 0, m["light_metal"], segs=16)
    for t, cy in enumerate([8.35, 9.05]):
        b.box(f"Pole_Arm_{t+1}", 1.95, 0.08, 0.08, 0, cy, 0, m["light_metal"], bevel=0.01)
        for idx, ix in enumerate([-0.82, -0.38, 0.38, 0.82]):
            b.cyl(f"Pole_Ins_{t+1}_{idx+1}", 0.045, 0.055, 0.14, ix, cy + 0.1, 0, m["white_panel"], segs=10)
    b.box("Pole_LampArm", 0.07, 0.07, 1.75, 0, 5.55, 0.86, m["light_metal"], rot_x=-0.14, bevel=0.0)
    b.box("Pole_LampHead", 0.32, 0.12, 0.56, 0, 5.72, 1.76, m["light_metal"], bevel=0.02)
    b.box("Pole_LampLED", 0.24, 0.05, 0.44, 0, 5.65, 1.76, m["lamp_glow"], bevel=0.0)
    b.box("Pole_CtrlBox", 0.34, 0.48, 0.22, 0, 2.6, 0.22, m["light_metal"], bevel=0.02)
    return b.objs


def build_traffic_light(m, col):
    b = CityBuilder(col)
    b.cyl("Traffic_Base", 0.22, 0.26, 0.35, 0, 0.175, 0, m["concrete"], segs=14)
    b.cyl("Traffic_Pole", 0.09, 0.13, 5.75, 0, 2.875, 0, m["light_metal"], segs=16)
    b.box("Traffic_Arm", 3.25, 0.1, 0.1, 1.62, 5.25, 0, m["light_metal"], bevel=0.01)
    b.box("Traffic_Housing", 1.38, 0.46, 0.32, 2.55, 5.22, 0.12, m["dark_metal"], bevel=0.03)
    for dx, mat, name in [(-0.42, m["sig_green"], "G"), (0.0, m["sig_yellow"], "Y"), (0.42, m["sig_red"], "R")]:
        b.cyl(f"Traffic_Lens_{name}", 0.145, 0.145, 0.06, 2.55 + dx, 5.22, 0.27, mat, segs=16, rot_x=math.pi / 2)
    b.box("Traffic_PedBox", 0.34, 0.68, 0.24, 0.24, 3.15, 0.18, m["dark_metal"], bevel=0.02)
    b.box("Traffic_PedR", 0.22, 0.22, 0.04, 0.24, 3.31, 0.3, m["sig_red"], bevel=0.0)
    b.box("Traffic_PedG", 0.22, 0.22, 0.04, 0.24, 2.99, 0.3, m["sig_green"], bevel=0.0)
    b.box("Traffic_Cabinet", 0.42, 0.78, 0.3, -0.24, 1.45, 0, m["light_metal"], bevel=0.02)
    return b.objs


def build_bus_stop_corner(m, col):
    b = CityBuilder(col)
    b.box("Bus_Pad", 5.4, 0.12, 2.2, 0, 0.06, 0, m["concrete"], bevel=0.02, top=m["deck"])
    for idx, px in enumerate([-2.2, -0.7, 0.8]):
        b.box(f"Bus_Post_{idx+1}", 0.1, 2.45, 0.1, px, 1.34, -0.75, m["dark_metal"], bevel=0.01)
    b.box("Bus_Roof", 3.35, 0.12, 1.75, -0.7, 2.6, 0.02, m["dark_metal"], rot_x=-0.08, bevel=0.02)
    b.box("Bus_Glass", 2.9, 2.0, 0.06, -0.7, 1.35, -0.75, m["frosted_glass"], bevel=0.0)
    b.box("Bus_Light", 2.2, 0.05, 0.12, -0.7, 2.52, -0.1, m["lamp_glow"], bevel=0.0)
    b.box("Bus_Seat", 2.3, 0.08, 0.45, -0.7, 0.52, -0.35, m["cedar"], bevel=0.01)
    b.box("Bus_Back", 2.3, 0.36, 0.06, -0.7, 0.78, -0.56, m["cedar"], bevel=0.01)
    for idx, lx in enumerate([-1.7, -0.7, 0.3]):
        b.box(f"Bus_BenchLeg_{idx+1}", 0.06, 0.84, 0.05, lx, 0.54, -0.615, m["dark_metal"], bevel=0.0)
        b.box(f"Bus_BenchArm_{idx+1}", 0.05, 0.05, 0.42, lx, 0.455, -0.38, m["dark_metal"], bevel=0.0)
    b.cyl("Bus_SignPole", 0.035, 0.04, 2.2, -2.38, 1.2, 0.65, m["light_metal"], segs=12)
    b.cyl("Bus_SignBase", 0.22, 0.26, 0.14, -2.38, 0.18, 0.65, m["stone"], segs=14)
    b.cyl("Bus_RoundSign", 0.28, 0.28, 0.05, -2.38, 2.28, 0.71, m["bus_sign"], segs=20, rot_x=math.pi / 2, fit_uv=True)
    b.box("Bus_Vending", 1.05, 1.88, 0.72, 1.72, 1.06, -0.35, m["vending_front"], bevel=0.03, fit_uv=True, art=("front",), edge=m["vending_body"])
    b.box("Bus_Recycle", 0.48, 0.82, 0.48, 2.48, 0.53, -0.38, m["white_panel"], bevel=0.02)
    return b.objs


def export_objects_glb(objs, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
    )


def setup_cycles_city_showcase(all_groups, mats):
    # Line up the iconic Japanese streetscape along Blender X (front facing -Y -> camera at -Y!)
    placements = {
        "office": Vector((-24.0, 0.0, 0.0)),
        "commercial": Vector((-12.0, -0.8, 0.0)),
        "apartment": Vector((1.5, -0.2, 0.0)),
        "konbini": Vector((15.2, -1.2, 0.0)),
        "townhouse": Vector((25.0, -0.8, 0.0)),
        "ramen": Vector((-18.5, -14.5, 0.0)),
        "koban": Vector((-11.2, -14.8, 0.0)),
        "bus_stop": Vector((-4.0, -13.0, 0.0)),
        "pole": Vector((1.2, -12.0, 0.0)),
        "traffic": Vector((6.2, -12.0, 0.0)),
        "parking": Vector((16.0, -16.0, 0.0)),
    }
    # Actually place the main 5 buildings + foreground street props in one cohesive avenue shot!
    street_layout = {
        "office": Vector((-21.0, 0.0, 0.0)),
        "commercial": Vector((-10.0, -0.6, 0.0)),
        "apartment": Vector((2.5, -0.2, 0.0)),
        "konbini": Vector((16.0, -1.0, 0.0)),
        "townhouse": Vector((25.5, -0.6, 0.0)),
        "koban": Vector((-29.5, -1.2, 0.0)),
        "ramen": Vector((33.0, -0.8, 0.0)),
        "parking": Vector((-39.0, 0.0, 0.0)),
        "bus_stop": Vector((-2.5, -7.2, 0.0)),
        "pole": Vector((-15.0, -7.5, 0.0)),
        "traffic": Vector((9.5, -7.5, 0.0)),
    }
    for key, objs in all_groups.items():
        off = street_layout[key]
        for o in objs:
            o.location += off

    # Asphalt street + raised concrete sidewalk curb
    b = CityBuilder(bpy.context.scene.collection)
    b.box("Showcase_Asphalt", 140.0, 0.1, 80.0, 0, -0.05, 16.0, mats["asphalt"], bevel=0.0, uv_scale=6.0)
    b.box("Showcase_Sidewalk", 120.0, 0.16, 15.0, 0, -0.07, 1.5, mats["concrete"], bevel=0.02, uv_scale=4.0)

    # Physical Nishita Golden Afternoon Sky
    world = bpy.data.worlds.new("CityWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    w_out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.72
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = next(s for s in ("NISHITA", "MULTIPLE_SCATTERING") if s in [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items])
    sky.sun_elevation = math.radians(21.0)
    sky.sun_rotation = math.radians(128.0)
    sky.air_density = 1.35
    setattr(sky, "dust_density" if hasattr(sky, "dust_density") else "aerosol_density", 1.6)  # Blender 5 で名前が変わった
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

    # Camera: crisp architectural 3/4 street angle showing buildings + reflections + long golden shadows
    cam_data = bpy.data.cameras.new("CityShowcaseCam")
    cam_data.lens = 36.0
    cam_obj = bpy.data.objects.new("CityShowcaseCam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector((20.0, -52.0, 30.0))
    cam_obj.rotation_euler = (Vector((-1.5, -1.0, 9.0)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = RENDER_PATH
    scene.render.use_stamp_filename = False  # 画像にパソコンのフォルダ名を残さない
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = -2.4


def main():
    clear_scene()
    mats = create_materials()
    col = bpy.context.scene.collection

    specs = [
        ("office", "city_office_tower.glb", build_office_tower),
        ("commercial", "city_commercial_building.glb", build_commercial_building),
        ("apartment", "city_apartment_building.glb", build_apartment_building),
        ("konbini", "city_convenience_store.glb", build_convenience_store),
        ("townhouse", "city_townhouse_shop.glb", build_townhouse_shop),
        ("koban", "city_police_box.glb", build_police_box),
        ("ramen", "city_ramen_shop.glb", build_ramen_shop),
        ("parking", "city_parking_tower.glb", build_parking_tower),
        ("pole", "city_utility_pole.glb", build_utility_pole),
        ("traffic", "city_traffic_light.glb", build_traffic_light),
        ("bus_stop", "city_bus_stop_corner.glb", build_bus_stop_corner),
    ]

    all_groups = {}
    for key, glb_name, fn in specs:
        objs = fn(mats, col)
        all_groups[key] = objs
        glb_path = os.path.join(MODEL_DIR, glb_name)
        export_objects_glb(objs, glb_path)
        print(f"[EXPORTED] {glb_name} ({os.path.getsize(glb_path) / 1024.0:.1f} KB)")

    # Export combined street packs (Initial 5 & New 6) at clean street offsets
    def export_pack(pack_keys, offsets_gltf, out_name):
        saved = {}
        pack_objs = []
        for k, (gx, gy, gz) in zip(pack_keys, offsets_gltf):
            off = Vector((gx, -gz, gy))
            for o in all_groups[k]:
                saved[o] = o.location.copy()
                o.location += off
                pack_objs.append(o)
        out_p = os.path.join(MODEL_DIR, out_name)
        export_objects_glb(pack_objs, out_p)
        print(f"[EXPORTED] {out_name} ({os.path.getsize(out_p) / 1024.0:.1f} KB)")
        for o, orig in saved.items():
            o.location = orig

    export_pack(
        ["office", "commercial", "apartment", "konbini", "townhouse"],
        [(-24.5, 0, 0), (-12.0, 0, 0.8), (1.5, 0, 0.2), (15.8, 0, 1.2), (26.2, 0, 0.8)],
        "city_street_block_5.glb",
    )
    export_pack(
        ["parking", "ramen", "koban", "bus_stop", "pole", "traffic"],
        [(-14.5, 0, -0.5), (-4.2, 0, 0.5), (3.2, 0, 0.8), (10.6, 0, 2.2), (15.5, 0, 3.2), (19.2, 0, 3.2)],
        "city_expansion_pack_6.glb",
    )

    setup_cycles_city_showcase(all_groups, mats)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=False)
    # ファイルに残るパソコンのユーザー名を伏せる（公開リポジトリのため）
    user = os.path.basename(os.path.expanduser("~")).encode()
    with open(BLEND_PATH, "rb") as f:
        data = f.read()
    with open(BLEND_PATH, "wb") as f:
        f.write(data.replace(b"/" + user, b"/" + b"x" * len(user)))
    print(f"[SAVED] {BLEND_PATH}")

    bpy.ops.render.render(write_still=True)
    print(f"[RENDERED] {RENDER_PATH}")


if __name__ == "__main__":
    main()
