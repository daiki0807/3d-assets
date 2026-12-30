import bpy
import bmesh
import math
import os
from mathutils import Vector, Euler

OUT_DIR = "/home/antigravity/city-building-assets/people"
MODEL_DIR = os.path.join(OUT_DIR, "models")
TEX_DIR = os.path.join(OUT_DIR, "blender", "textures")
BLEND_PATH = os.path.join(OUT_DIR, "blender", "people_assets_pack.blend")
RENDER_PATH = os.path.join(OUT_DIR, "blender", "people_cycles_showcase.png")

os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(os.path.dirname(BLEND_PATH), exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_img(filename, colorspace="sRGB"):
    img = bpy.data.images.load(os.path.join(TEX_DIR, filename), check_existing=True)
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def make_pbr(name, prefix, roughness=0.78, metallic=0.0, normal_strength=0.95, subsurface=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (200, 0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if subsurface > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.015
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    ta = nodes.new("ShaderNodeTexImage")
    ta.location = (-260, 180)
    ta.image = load_img(f"{prefix}_albedo.png", "sRGB")
    links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])

    tn = nodes.new("ShaderNodeTexImage")
    tn.location = (-360, -180)
    tn.image = load_img(f"{prefix}_normal.png", "Non-Color")
    nm = nodes.new("ShaderNodeNormalMap")
    nm.location = (-60, -180)
    nm.inputs["Strength"].default_value = normal_strength
    links.new(tn.outputs["Color"], nm.inputs["Color"])
    links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_solid(name, rgb, roughness=0.5, metallic=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def create_materials():
    return {
        "skin": make_pbr("Mat_Skin", "skin", roughness=0.56, normal_strength=0.4, subsurface=0.22),
        "face_male": make_pbr("Mat_Face_Male", "face_male", roughness=0.52, normal_strength=0.65, subsurface=0.20),
        "face_female": make_pbr("Mat_Face_Female", "face_female", roughness=0.50, normal_strength=0.65, subsurface=0.22),
        "suit_navy": make_pbr("Mat_Suit_Navy", "suit_navy", roughness=0.82, normal_strength=0.9),
        "shirt_white": make_pbr("Mat_Shirt_White", "shirt_white", roughness=0.72, normal_strength=0.55),
        "tie_red": make_pbr("Mat_Tie_Red", "tie_red", roughness=0.45, normal_strength=0.65),
        "knit_camel": make_pbr("Mat_Knit_Camel", "knit_camel", roughness=0.92, normal_strength=1.25),
        "skirt_olive": make_pbr("Mat_Skirt_Olive", "skirt_olive", roughness=0.84, normal_strength=0.85),
        "hoodie_green": make_pbr("Mat_Hoodie_Green", "hoodie_green", roughness=0.88, normal_strength=1.0),
        "denim_indigo": make_pbr("Mat_Denim_Indigo", "denim_indigo", roughness=0.86, normal_strength=1.15),
        "coat_trench": make_pbr("Mat_Coat_Trench", "coat_trench", roughness=0.76, normal_strength=0.85),
        "trouser_charcoal": make_pbr("Mat_Trouser_Charcoal", "trouser_charcoal", roughness=0.82, normal_strength=0.85),
        "leather_dark": make_pbr("Mat_Leather_Dark", "leather_dark", roughness=0.36, metallic=0.06, normal_strength=0.9),
        "leather_brown": make_pbr("Mat_Leather_Brown", "leather_brown", roughness=0.40, metallic=0.05, normal_strength=0.9),
        "canvas_cream": make_pbr("Mat_Canvas_Cream", "canvas_cream", roughness=0.90, normal_strength=1.05),
        "hair_black": make_pbr("Mat_Hair_Black", "hair_black", roughness=0.42, normal_strength=1.0),
        "hair_brown": make_pbr("Mat_Hair_Brown", "hair_brown", roughness=0.44, normal_strength=1.0),
        "eye_dark": make_solid("Mat_Eye_Dark", (0.04, 0.04, 0.05), roughness=0.12),
        "buckle_metal": make_solid("Mat_Metal_Buckle", (0.78, 0.72, 0.52), roughness=0.25, metallic=0.88),
        "sneaker_white": make_solid("Mat_Sneaker_White", (0.92, 0.92, 0.93), roughness=0.52),
    }


def apply_cylindrical_uv(mesh, uv_scale=1.8):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for loop in f.loops:
            c = loop.vert.co
            u = (math.atan2(c.y, c.x) / math.tau + 0.5) * uv_scale
            v = c.z * uv_scale
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()


class HumanBuilder:
    """
    Sculpts anatomical, tailored human figures in glTF coordinates:
    gx = right (+X), gy = height (+Y up, feet at 0.0), gz = front (+Z facing camera).
    Converted cleanly to Blender Z-up (x, -z, y) for glTF export_yup=True!
    """
    def __init__(self, prefix, col):
        self.prefix = prefix
        self.col = col
        self.objs = []

    def _bl(self, gx, gy, gz):
        return Vector((gx, -gz, gy))

    def _link(self, name, bm, mat, uv_scale=2.2):
        mesh = bpy.data.meshes.new(f"{self.prefix}_{name}")
        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()
        apply_cylindrical_uv(mesh, uv_scale)
        obj = bpy.data.objects.new(f"{self.prefix}_{name}", mesh)
        obj.data.materials.append(mat)
        self.col.objects.link(obj)
        self.objs.append(obj)
        return obj

    def loft(self, name, rings_spec, mat, segs=20, cap_bottom=True, cap_top=True, uv_scale=2.2):
        """
        Lofts a smooth anatomical tube/torso/skirt along height slices:
        each ring_spec is (gx, gy, gz, rx, rz) where rx = half-width, rz = half-depth.
        """
        bm = bmesh.new()
        rings = []
        for gx, gy, gz, rx, rz in rings_spec:
            ring = []
            for s in range(segs):
                a = (s / segs) * math.tau
                vx = gx + math.cos(a) * rx
                vz = gz + math.sin(a) * rz
                ring.append(bm.verts.new(self._bl(vx, gy, vz)))
            rings.append(ring)

        for i in range(len(rings) - 1):
            ra, rb = rings[i], rings[i + 1]
            for s in range(segs):
                sn = (s + 1) % segs
                f = bm.faces.new((ra[s], ra[sn], rb[sn], rb[s]))
                f.smooth = True

        if cap_bottom and len(rings) > 0:
            f = bm.faces.new(list(reversed(rings[0])))
            f.smooth = True
        if cap_top and len(rings) > 0:
            f = bm.faces.new(rings[-1])
            f.smooth = True

        return self._link(name, bm, mat, uv_scale)

    def limb(self, name, pts_rad, mat, segs=14, uv_scale=2.5):
        """Lofts a smooth arm or leg along (gx, gy, gz, r) waypoints."""
        bm = bmesh.new()
        pts = [self._bl(p[0], p[1], p[2]) for p in pts_rad]
        rads = [p[3] for p in pts_rad]
        rings = []
        for i, p in enumerate(pts):
            if i == 0:
                t_vec = (pts[1] - pts[0]).normalized()
            elif i == len(pts) - 1:
                t_vec = (pts[-1] - pts[-2]).normalized()
            else:
                t_vec = (pts[i + 1] - pts[i - 1]).normalized()
            up = Vector((0, 0, 1)) if abs(t_vec.z) < 0.92 else Vector((1, 0, 0))
            bi = t_vec.cross(up).normalized()
            nm = bi.cross(t_vec).normalized()
            r = rads[i]
            ring = [bm.verts.new(p + (nm * math.cos((s / segs) * math.tau) + bi * math.sin((s / segs) * math.tau)) * r) for s in range(segs)]
            rings.append(ring)

        for i in range(len(rings) - 1):
            ra, rb = rings[i], rings[i + 1]
            for s in range(segs):
                sn = (s + 1) % segs
                f = bm.faces.new((ra[s], ra[sn], rb[sn], rb[s]))
                f.smooth = True

        bm.faces.new(list(reversed(rings[0]))).smooth = True
        bm.faces.new(rings[-1]).smooth = True
        obj = self._link(name, bm, mat, uv_scale)
        # Add smooth rounded shoulder/hip cap at start of arms so sleeves blend seamlessly into torso
        if name.startswith("Arm_"):
            p0 = pts_rad[0]
            self.ellip(f"{name}_ShoulderCap", p0[0], p0[1], p0[2], p0[3] * 1.05, p0[3] * 1.08, p0[3] * 1.05, mat, segs=14)
        return obj

    def ellip(self, name, gx, gy, gz, rx, ry, rz, mat, rot_x=0.0, rot_y=0.0, rot_z=0.0, segs=18):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=12, radius=1.0)
        bmesh.ops.scale(bm, vec=(rx, rz, ry), verts=bm.verts)
        for f in bm.faces:
            f.smooth = True
        obj = self._link(name, bm, mat, uv_scale=3.0)
        obj.location = self._bl(gx, gy, gz)
        obj.rotation_euler = Euler((rot_x, -rot_z, rot_y), "XYZ")
        return obj

    def box(self, name, w, h, d, gx, gy, gz, mat, rot_x=0.0, rot_y=0.0, rot_z=0.0, bevel=0.012):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
        if bevel > 0.0 and min(w, h, d) > bevel * 3.0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
        for f in bm.faces:
            f.smooth = True
        obj = self._link(name, bm, mat, uv_scale=2.5)
        obj.location = self._bl(gx, gy, gz)
        obj.rotation_euler = Euler((rot_x, -rot_z, rot_y), "XYZ")
        return obj

    def add_head_and_face(self, head_y, head_rx, head_ry, head_rz, m, hair_mat, hair_style="short", is_male=True):
        # Sculpted neck
        self.loft("Neck", [
            (0, head_y - head_ry - 0.08, -0.005, 0.052, 0.050),
            (0, head_y - head_ry + 0.02, 0.0, 0.048, 0.046),
        ], m["skin"], segs=16)

        # Sculpted head with exact frontal spherical UV mapping for 1024px painted face texture!
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1.0)
        for v in bm.verts:
            # Subtle chin taper on lower half for natural jawline
            jaw_taper = 0.84 if v.co.z < -0.25 else 1.0
            v.co = Vector((v.co.x * head_rx * jaw_taper, v.co.y * head_rz, v.co.z * head_ry))
        for f in bm.faces:
            f.smooth = True

        uv_layer = bm.loops.layers.uv.verify()
        for f in bm.faces:
            for loop in f.loops:
                # Normalize on unit sphere; front of face is Blender -Y (glTF +Z)
                nx = loop.vert.co.x / max(1e-5, head_rx)
                ny = loop.vert.co.y / max(1e-5, head_rz)
                nz = loop.vert.co.z / max(1e-5, head_ry)
                # Angle around vertical Z where -Y (front) -> angle = 0 -> u = 0.5
                ang = math.atan2(nx, -ny)  # [-pi, pi], front=0, right=+pi/2, left=-pi/2
                u = 0.5 + (ang / math.pi) * 0.52
                v_coord = 0.5 + (math.asin(max(-1.0, min(1.0, nz))) / (math.pi * 0.5)) * 0.48
                loop[uv_layer].uv = (u, v_coord)

        mesh = bpy.data.meshes.new(f"{self.prefix}_Head")
        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()
        head_obj = bpy.data.objects.new(f"{self.prefix}_Head", mesh)
        head_obj.location = self._bl(0, head_y, 0.005)
        head_obj.data.materials.append(m["face_male"] if is_male else m["face_female"])
        self.col.objects.link(head_obj)
        self.objs.append(head_obj)

        # Subtle sculpted nose bridge & ears
        self.ellip("Nose", 0, head_y - 0.010, head_rz + 0.003, 0.011, 0.019, 0.014, m["skin"], segs=10)
        for sgn, side in ((-1, "L"), (1, "R")):
            self.ellip(f"Ear_{side}", sgn * (head_rx * 0.96), head_y - 0.005, -0.005, 0.013, 0.026, 0.016, m["skin"], segs=10)

        # Hairstyles positioned cleanly above the eyebrows so BOTH eyes & brows are clearly visible!
        if hair_style == "short":
            self.ellip("Hair_Crown", 0, head_y + 0.036, -0.014, head_rx * 1.07, head_ry * 0.88, head_rz * 1.05, hair_mat, segs=22)
            self.ellip("Hair_Fringe", 0.008, head_y + 0.088, head_rz * 0.56, head_rx * 0.86, 0.028, 0.038, hair_mat, rot_z=-0.08, segs=16)
        elif hair_style == "tousled":
            self.ellip("Hair_Crown", 0, head_y + 0.038, -0.014, head_rx * 1.11, head_ry * 0.92, head_rz * 1.08, hair_mat, segs=22)
            self.ellip("Hair_Bangs", 0.012, head_y + 0.086, head_rz * 0.60, head_rx * 0.90, 0.032, 0.040, hair_mat, rot_z=-0.10, segs=16)
        elif hair_style == "bob":
            self.ellip("Hair_Top", 0, head_y + 0.034, -0.014, head_rx * 1.10, head_ry * 0.92, head_rz * 1.06, hair_mat, segs=22)
            self.loft("Hair_BobDrape", [
                (0, head_y - 0.145, -0.028, head_rx * 1.22, head_rz * 0.96),
                (0, head_y - 0.055, -0.024, head_rx * 1.14, head_rz * 1.00),
                (0, head_y + 0.028, -0.016, head_rx * 1.06, head_rz * 1.00),
            ], hair_mat, segs=20, cap_bottom=True, cap_top=True)
            self.ellip("Hair_Bangs", 0, head_y + 0.082, head_rz * 0.58, head_rx * 0.88, 0.028, 0.036, hair_mat, segs=16)
        elif hair_style == "ponytail":
            self.ellip("Hair_Top", 0, head_y + 0.034, -0.014, head_rx * 1.08, head_ry * 0.90, head_rz * 1.06, hair_mat, segs=22)
            self.ellip("Hair_Bangs", 0, head_y + 0.082, head_rz * 0.58, head_rx * 0.86, 0.026, 0.036, hair_mat, segs=16)
            self.limb("Hair_Ponytail", [
                (0, head_y + 0.015, -head_rz * 0.95, 0.032),
                (0, head_y - 0.055, -head_rz * 1.38, 0.048),
                (0, head_y - 0.195, -head_rz * 1.52, 0.038),
                (0, head_y - 0.300, -head_rz * 1.46, 0.014),
            ], hair_mat, segs=14)

    def add_shoes(self, left_x, right_x, shoe_mat, length=0.25, width=0.095, height=0.075):
        for sgn, x, side in ((-1, left_x, "L"), (1, right_x, "R")):
            self.ellip(f"Shoe_{side}", x, height * 0.5, 0.035, width * 0.52, height * 0.52, length * 0.52, shoe_mat, segs=16)
            self.box(f"Sole_{side}", width * 0.96, 0.022, length * 0.95, x, 0.011, 0.035, shoe_mat, bevel=0.006)


# ==============================================================================
# 1. SALARYMAN (スーツの会社員・男性 / 1.74 m)
# ==============================================================================
def build_salaryman(m, col):
    h = HumanBuilder("Salaryman", col)
    h.add_head_and_face(1.62, 0.090, 0.112, 0.098, m, m["hair_black"], hair_style="short")

    # Tailored navy wool suit jacket torso
    h.loft("Jacket_Torso", [
        (0, 0.80, 0.0, 0.172, 0.108),
        (0, 0.94, 0.0, 0.158, 0.102),
        (0, 1.12, 0.005, 0.176, 0.116),
        (0, 1.32, 0.008, 0.215, 0.122),
        (0, 1.44, 0.0, 0.192, 0.105),
        (0, 1.48, -0.005, 0.082, 0.072),
    ], m["suit_navy"], segs=24)

    # White dress shirt V-front & collar + crimson silk tie
    h.box("Shirt_Front", 0.11, 0.24, 0.035, 0, 1.33, 0.106, m["shirt_white"], bevel=0.006)
    h.box("Tie_Blade", 0.042, 0.26, 0.018, 0, 1.29, 0.124, m["tie_red"], bevel=0.004)
    # Suit lapels
    h.box("Lapel_L", 0.042, 0.24, 0.024, -0.068, 1.33, 0.116, m["suit_navy"], rot_z=0.22, bevel=0.005)
    h.box("Lapel_R", 0.042, 0.24, 0.024, 0.068, 1.33, 0.116, m["suit_navy"], rot_z=-0.22, bevel=0.005)

    # Arms + hands (left relaxed, right carrying briefcase)
    h.limb("Arm_L", [(-0.20, 1.40, 0.0, 0.056), (-0.24, 1.12, -0.01, 0.046), (-0.23, 0.85, 0.03, 0.038)], m["suit_navy"])
    h.ellip("Hand_L", -0.228, 0.80, 0.04, 0.034, 0.048, 0.026, m["skin"])

    h.limb("Arm_R", [(0.20, 1.40, 0.0, 0.056), (0.25, 1.12, 0.01, 0.046), (0.26, 0.84, 0.03, 0.038)], m["suit_navy"])
    h.ellip("Hand_R", 0.262, 0.79, 0.035, 0.034, 0.048, 0.026, m["skin"])

    # Tailored navy trousers
    h.limb("Leg_L", [(-0.095, 0.86, 0.0, 0.082), (-0.10, 0.48, 0.01, 0.064), (-0.105, 0.08, 0.0, 0.052)], m["suit_navy"])
    h.limb("Leg_R", [(0.095, 0.86, 0.0, 0.082), (0.10, 0.48, 0.01, 0.064), (0.105, 0.08, 0.0, 0.052)], m["suit_navy"])
    h.add_shoes(-0.105, 0.105, m["leather_dark"], length=0.27, width=0.10, height=0.075)

    # Dark leather business briefcase in right hand
    h.box("Briefcase_Body", 0.09, 0.30, 0.40, 0.285, 0.57, 0.04, m["leather_dark"], bevel=0.014)
    h.box("Briefcase_Handle", 0.025, 0.07, 0.12, 0.285, 0.75, 0.04, m["leather_dark"], bevel=0.005)
    h.box("Briefcase_Clasp", 0.096, 0.03, 0.05, 0.285, 0.66, 0.04, m["buckle_metal"], bevel=0.003)
    return h.objs


# ==============================================================================
# 2. CASUAL WOMAN (カジュアルな女性 / 1.62 m)
# ==============================================================================
def build_casual_woman(m, col):
    h = HumanBuilder("CasualWoman", col)
    h.add_head_and_face(1.50, 0.082, 0.104, 0.090, m, m["hair_brown"], hair_style="bob", is_male=False)

    # Warm camel knit cardigan torso
    h.loft("Cardigan_Torso", [
        (0, 0.90, 0.0, 0.132, 0.092),
        (0, 1.04, 0.005, 0.126, 0.090),
        (0, 1.20, 0.012, 0.155, 0.108),
        (0, 1.33, 0.0, 0.168, 0.095),
        (0, 1.37, -0.005, 0.070, 0.062),
    ], m["knit_camel"], segs=24)

    # Cream inner blouse
    h.box("Blouse_Center", 0.095, 0.34, 0.03, 0, 1.16, 0.092, m["shirt_white"], bevel=0.008)

    # Flared olive-sage midi skirt
    h.loft("Midi_Skirt", [
        (0, 0.42, 0.0, 0.245, 0.195),
        (0, 0.62, 0.0, 0.205, 0.155),
        (0, 0.80, 0.0, 0.168, 0.122),
        (0, 0.92, 0.0, 0.134, 0.094),
    ], m["skirt_olive"], segs=26)

    # Arms + hands
    h.limb("Arm_L", [(-0.165, 1.30, 0.0, 0.046), (-0.21, 1.04, 0.02, 0.038), (-0.19, 0.82, 0.09, 0.030)], m["knit_camel"])
    h.ellip("Hand_L", -0.185, 0.78, 0.10, 0.028, 0.040, 0.022, m["skin"])

    h.limb("Arm_R", [(0.165, 1.30, 0.0, 0.046), (0.20, 1.05, -0.01, 0.038), (0.195, 0.80, 0.02, 0.030)], m["knit_camel"])
    h.ellip("Hand_R", 0.195, 0.76, 0.025, 0.028, 0.040, 0.022, m["skin"])

    # Lower legs + brown ankle boots
    h.limb("Leg_L", [(-0.075, 0.46, 0.0, 0.046), (-0.078, 0.16, 0.0, 0.036)], m["skin"])
    h.limb("Leg_R", [(0.075, 0.46, 0.0, 0.046), (0.078, 0.16, 0.0, 0.036)], m["skin"])
    h.limb("BootTop_L", [(-0.078, 0.17, 0.0, 0.042), (-0.078, 0.06, 0.0, 0.040)], m["leather_brown"])
    h.limb("BootTop_R", [(0.078, 0.17, 0.0, 0.042), (0.078, 0.06, 0.0, 0.040)], m["leather_brown"])
    h.add_shoes(-0.078, 0.078, m["leather_brown"], length=0.23, width=0.085, height=0.068)

    # Cream canvas tote bag carried on left arm
    h.box("Tote_Bag", 0.11, 0.30, 0.28, -0.23, 0.64, 0.08, m["canvas_cream"], bevel=0.018)
    h.box("Tote_StrapF", 0.02, 0.20, 0.02, -0.22, 0.86, 0.14, m["canvas_cream"], bevel=0.004)
    h.box("Tote_StrapB", 0.02, 0.20, 0.02, -0.22, 0.86, 0.02, m["canvas_cream"], bevel=0.004)
    return h.objs


# ==============================================================================
# 3. HOODIE YOUTH (パーカーの学生・若者 / 1.71 m)
# ==============================================================================
def build_hoodie_youth(m, col):
    h = HumanBuilder("HoodieYouth", col)
    h.add_head_and_face(1.59, 0.088, 0.110, 0.095, m, m["hair_black"], hair_style="tousled")

    # Relaxed-fit forest green pullover hoodie torso
    h.loft("Hoodie_Torso", [
        (0, 0.82, 0.0, 0.176, 0.116),
        (0, 0.98, 0.004, 0.172, 0.118),
        (0, 1.18, 0.006, 0.184, 0.124),
        (0, 1.36, 0.004, 0.206, 0.122),
        (0, 1.44, -0.005, 0.086, 0.078),
    ], m["hoodie_green"], segs=24)

    # Sculpted folded hood resting on back of neck & kangaroo front pocket
    h.ellip("Hoodie_Hood", 0, 1.42, -0.105, 0.115, 0.075, 0.078, m["hoodie_green"], rot_x=-0.35, segs=18)
    h.box("Hoodie_Pocket", 0.22, 0.14, 0.035, 0, 0.96, 0.115, m["hoodie_green"], bevel=0.012)

    # Arms + hands
    h.limb("Arm_L", [(-0.195, 1.37, 0.0, 0.056), (-0.235, 1.10, 0.01, 0.048), (-0.21, 0.85, 0.06, 0.038)], m["hoodie_green"])
    h.ellip("Hand_L", -0.205, 0.80, 0.07, 0.032, 0.045, 0.025, m["skin"])

    h.limb("Arm_R", [(0.195, 1.37, 0.0, 0.056), (0.235, 1.10, 0.01, 0.048), (0.21, 0.85, 0.06, 0.038)], m["hoodie_green"])
    h.ellip("Hand_R", 0.205, 0.80, 0.07, 0.032, 0.045, 0.025, m["skin"])

    # Indigo denim jeans + crisp white sneakers
    h.limb("Jeans_L", [(-0.095, 0.86, 0.0, 0.084), (-0.10, 0.47, 0.01, 0.066), (-0.102, 0.08, 0.0, 0.054)], m["denim_indigo"])
    h.limb("Jeans_R", [(0.095, 0.86, 0.0, 0.084), (0.10, 0.47, 0.01, 0.066), (0.102, 0.08, 0.0, 0.054)], m["denim_indigo"])
    h.add_shoes(-0.102, 0.102, m["sneaker_white"], length=0.27, width=0.102, height=0.082)

    # Navy daypack backpack + front straps
    h.box("Backpack_Main", 0.29, 0.42, 0.15, 0, 1.18, -0.185, m["suit_navy"], bevel=0.035)
    h.box("Backpack_Pocket", 0.23, 0.18, 0.06, 0, 1.07, -0.265, m["suit_navy"], bevel=0.018)
    for sgn, side in ((-1, "L"), (1, "R")):
        h.box(f"Pack_Strap_{side}", 0.042, 0.36, 0.022, sgn * 0.125, 1.24, 0.118, m["suit_navy"], bevel=0.005)
    return h.objs


# ==============================================================================
# 4. COAT WOMAN (トレンチコートの女性 / 1.65 m)
# ==============================================================================
def build_coat_woman(m, col):
    h = HumanBuilder("CoatWoman", col)
    h.add_head_and_face(1.53, 0.083, 0.106, 0.091, m, m["hair_black"], hair_style="ponytail", is_male=False)

    # Tailored belted camel trench coat (flares gracefully below waist to knee)
    h.loft("TrenchCoat_Body", [
        (0, 0.50, 0.0, 0.240, 0.180),
        (0, 0.74, 0.0, 0.190, 0.138),
        (0, 0.98, 0.004, 0.142, 0.100),
        (0, 1.20, 0.012, 0.165, 0.112),
        (0, 1.36, 0.0, 0.175, 0.100),
        (0, 1.40, -0.005, 0.074, 0.066),
    ], m["coat_trench"], segs=26)

    # Trench coat waist belt + metal buckle + wide lapels
    h.loft("Coat_Belt", [
        (0, 0.955, 0.004, 0.148, 0.106),
        (0, 1.005, 0.004, 0.148, 0.106),
    ], m["coat_trench"], segs=24)
    h.box("Coat_Buckle", 0.048, 0.052, 0.02, 0, 0.98, 0.112, m["buckle_metal"], bevel=0.004)
    h.box("Coat_LapelL", 0.048, 0.22, 0.024, -0.065, 1.27, 0.114, m["coat_trench"], rot_z=0.25, bevel=0.005)
    h.box("Coat_LapelR", 0.048, 0.22, 0.024, 0.065, 1.27, 0.114, m["coat_trench"], rot_z=-0.25, bevel=0.005)

    # Arms + hands
    h.limb("Arm_L", [(-0.172, 1.33, 0.0, 0.048), (-0.21, 1.06, 0.0, 0.040), (-0.20, 0.80, 0.03, 0.032)], m["coat_trench"])
    h.ellip("Hand_L", -0.198, 0.76, 0.035, 0.028, 0.042, 0.022, m["skin"])

    h.limb("Arm_R", [(0.172, 1.33, 0.0, 0.048), (0.215, 1.06, 0.02, 0.040), (0.205, 0.82, 0.07, 0.032)], m["coat_trench"])
    h.ellip("Hand_R", 0.205, 0.78, 0.075, 0.028, 0.042, 0.022, m["skin"])

    # Charcoal slim trousers + dark leather loafers
    h.limb("Trouser_L", [(-0.082, 0.56, 0.0, 0.062), (-0.082, 0.08, 0.0, 0.044)], m["trouser_charcoal"])
    h.limb("Trouser_R", [(0.082, 0.56, 0.0, 0.062), (0.082, 0.08, 0.0, 0.044)], m["trouser_charcoal"])
    h.add_shoes(-0.082, 0.082, m["leather_dark"], length=0.235, width=0.086, height=0.065)

    # Structured brown leather handbag in right hand
    h.box("Handbag_Body", 0.10, 0.21, 0.27, 0.23, 0.59, 0.08, m["leather_brown"], bevel=0.018)
    h.box("Handbag_Handle", 0.02, 0.09, 0.11, 0.23, 0.73, 0.08, m["leather_brown"], bevel=0.004)
    h.box("Handbag_Clasp", 0.106, 0.028, 0.038, 0.23, 0.65, 0.08, m["buckle_metal"], bevel=0.003)
    return h.objs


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


def setup_cycles_showcase(all_groups):
    offsets = {
        "salaryman": Vector((-1.35, 0.0, 0.0)),
        "casual_woman": Vector((-0.45, 0.08, 0.0)),
        "hoodie_youth": Vector((0.45, 0.05, 0.0)),
        "coat_woman": Vector((1.35, 0.0, 0.0)),
    }
    for key, objs in all_groups.items():
        off = offsets[key]
        for o in objs:
            o.location += off

    # Export combined 4-person lineup GLB
    pack_objs = [o for objs in all_groups.values() for o in objs]
    pack_glb = os.path.join(MODEL_DIR, "people_civilians_pack_4.glb")
    export_objects_glb(pack_objs, pack_glb)
    print(f"[EXPORTED] people_civilians_pack_4.glb ({os.path.getsize(pack_glb) / 1024.0:.1f} KB)")

    # Clean darker architectural studio floor for rich contrast & crisp shadows
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=18.0, fill_type="NGON", location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.name = "Showcase_Ground"
    ground.data.materials.append(make_solid("Mat_Studio_Floor", (0.14, 0.15, 0.18), roughness=0.86))

    # Dramatic 45-deg side-front Nishita sunlight for sculpted shadows & fabric depth
    world = bpy.data.worlds.new("PeopleWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    w_out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.58
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(22.0)
    sky.sun_rotation = math.radians(108.0)
    sky.air_density = 1.35
    sky.dust_density = 1.45
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

    cam_data = bpy.data.cameras.new("PeopleCam")
    cam_data.lens = 52.0
    cam_obj = bpy.data.objects.new("PeopleCam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector((0.0, -4.9, 1.36))
    cam_obj.rotation_euler = (Vector((0.0, 0.0, 0.96)) - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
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
    scene.view_settings.exposure = -1.55


def main():
    clear_scene()
    mats = create_materials()
    col = bpy.context.scene.collection

    specs = [
        ("salaryman", "people_salaryman.glb", build_salaryman),
        ("casual_woman", "people_casual_woman.glb", build_casual_woman),
        ("hoodie_youth", "people_hoodie_youth.glb", build_hoodie_youth),
        ("coat_woman", "people_coat_woman.glb", build_coat_woman),
    ]

    all_groups = {}
    for key, glb_name, fn in specs:
        objs = fn(mats, col)
        all_groups[key] = objs
        glb_path = os.path.join(MODEL_DIR, glb_name)
        export_objects_glb(objs, glb_path)
        print(f"[EXPORTED] {glb_name} ({os.path.getsize(glb_path) / 1024.0:.1f} KB)")

    setup_cycles_showcase(all_groups)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"[SAVED] {BLEND_PATH}")

    bpy.ops.render.render(write_still=True)
    print(f"[RENDERED] {RENDER_PATH}")


if __name__ == "__main__":
    main()
