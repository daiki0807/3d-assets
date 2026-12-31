"""街あるき用の軽量モデルを作る。

各フォルダの .glb を読み込み、次の処理をして town/models/ に1つにまとめる。元の .glb は変更しない。
  - アセットごとに1メッシュへ結合し、同じ材質と画像は共有する
  - 車はポリゴンを減らし、人は手足を分けて歩けるようにする
  - 当たり判定に使う箱と寸法を town_assets.json に書き出す

使い方（リポジトリのどこからでも可）:
  blender --background --python town/blender/build_town_models.py
"""
import json
import os
import re

import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "town", "models")
CITY = ["office_tower", "commercial_building", "apartment_building", "convenience_store", "townhouse_shop",
        "police_box", "ramen_shop", "parking_tower", "utility_pole", "traffic_light", "bus_stop_corner", "public_bath", "elementary_school", "fire_station"]
# 玄関の下に入れる建物は、当たり判定の箱を手で決める（glTF の x0, z0, x1, z1。5つ目の 1 は、カメラも通さない壁）
BOXES = {"public_bath": [[-5.1, -6.1, 5.1, 4.7], [-2.24, 6.72, -1.81, 7.14], [1.81, 6.72, 2.24, 7.14], [-2.0, 4.7, -1.6, 6.47], [1.6, 4.7, 2.0, 6.47],
                         [-1.65, -8.3, 2.05, -6], [2.15, -8.7, 4.05, -6.8], [-4.65, -7.5, -1.9, -6.8], [-4.65, 5.25, -3.05, 5.65], [2.77, 6.3, 3.23, 6.8], [3.3, 4.7, 4.95, 5.65]],
         "elementary_school": [[-13.1, -7.7, 13.1, .1], [-3.2, 0, 3.2, 2.35], [-2.55, 4.35, -1.8, 4.75], [1.8, 4.35, 2.55, 4.75], [-2.62, 6.7, -2.0, 7.3], [2.0, 6.7, 2.62, 7.3],
                               [-13.5, 6.83, -2.6, 7.17], [2.6, 6.83, 13.5, 7.17], [-2.05, 5.0, -1.92, 6.7], [1.92, 5.0, 2.05, 6.7], [-12.75, .3, -3.55, 1.45], [3.55, .3, 12.75, 1.45],
                               [-12.6, 1.85, -9.1, 2.25], [-10.75, 4.15, -10.05, 4.85], [6.15, 4.33, 10.75, 4.47], [4.1, 2.65, 5.9, 3.35], [-5.26, 4.74, -4.14, 5.06], [-2.55, 2.35, -2.15, 3.2]],
         # 消防署は車庫の中を歩ける：事務所・裏の壁・左の壁・閉じたシャッター・柱・消防車・棚・ホース棚・表まわり
         "fire_station": [[2.08, -10, 8, 0], [-8, -10, 2.08, -9.1, 1], [-8, -9.1, -7.76, 0, 1], [-7.76, -.22, -2.45, 0, 1], [1.75, -.22, 2.08, 0], [-1.5, -7.42, .8, -.58, 1], [-2.37, -9.1, 1.97, -8.66], [1.58, -8.05, 2.08, -5.55],
                          [3.3, 2.68, 4.9, 3.07], [5, 2.55, 7, 3.2], [5.65, 1.24, 7.6, 1.36], [6.52, 4.2, 6.98, 4.65], [7.48, 4.38, 7.62, 4.52], [-8.1, 3.05, -7.8, 3.35], [2.15, 3.05, 2.45, 3.35], [2.15, 4.45, 2.45, 4.75]]}
NATURE = ["bamboo_grove", "broadleaf_tree", "cedar_tree", "hydrangea_bush", "mossy_boulder", "sakura_tree", "grass_tuft"]
VEHICLES = ["sedan", "suv", "kei"]
STREET = ["bicycle", "cycle_shelter", "postbox", "sign_stop", "sign_speed30", "sign_crosswalk", "curve_mirror", "guardrail", "shop_board",
          "nobori_ramen", "nobori_welcome", "nobori_open", "traffic_cone", "cardboard_box"]
RIVER = ["susuki", "rice", "bridge_road", "bridge_arch"]  # 川石は river_stones.glb の5つを、別々に使う
# 小物の当たり判定。コーンと段ボールは js/debris.js が動かすので、箱を持たない
PROP_BOXES = {"cycle_shelter": [[-2.0, -.85, 2.0, .6]], "guardrail": [[-1.98, -.06, 1.98, .12]], "traffic_cone": [], "cardboard_box": [],
              **{n: [[-.09, -.09, .09, .09]] for n in ("sign_stop", "sign_speed30", "sign_crosswalk", "curve_mirror")}, **{f"nobori_{n}": [[-.17, -.17, .17, .17]] for n in ("ramen", "welcome", "open")}}
CAR_BODY_TRIS, CAR_WHEEL_TRIS = 17000, 1300

meta, images, materials = {}, {}, {}


def base(name):
    return re.sub(r"\.\d{3}$", "", name)


def share_materials(pack, objs):
    """読み込みのたびに増える同名の材質と画像を1つにまとめる"""
    for o in objs:
        for slot in o.material_slots:
            m = slot.material
            key = (pack, base(m.name))
            if key in materials:
                slot.material = materials[key]
                continue
            materials[key] = m
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    k = ("city" if pack in ("street", "river") else pack, base(n.image.name))  # 小物は建物と同じ塗装の画像を使う
                    n.image = images.setdefault(k, n.image)


def load(pack, rel):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, rel))
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    meshes = [o for o in new if o.type == "MESH"]
    for o in meshes:
        world = o.matrix_world.copy()
        if o.data.users > 1:
            o.data = o.data.copy()
        o.parent = None
        o.data.transform(world)
        if world.determinant() < 0:
            o.data.flip_normals()
        o.matrix_world = Matrix()
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    share_materials(pack, meshes)
    return meshes


def gl_bounds(objs):
    """glTF の座標（Y が上、+Z が正面）での範囲"""
    pts = [(v.co.x, v.co.z, -v.co.y) for o in objs for v in o.data.vertices]
    return [round(min(p[i] for p in pts), 3) for i in range(3)], [round(max(p[i] for p in pts), 3) for i in range(3)]


def join(objs, name, pivot=(0, 0, 0)):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = name
    p = Vector((pivot[0], -pivot[2], pivot[1]))
    o.data.transform(Matrix.Translation(-p))
    return o


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def reduce(o, target):
    n = tris(o)
    if n > target:
        mod = o.modifiers.new("d", "DECIMATE")
        mod.ratio = target / n
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier="d")


def solid_boxes(objs):
    """歩く高さ（0.35〜1.7m）にある部品の箱。ほかの箱に含まれるものは省く"""
    boxes = []
    for o in objs:
        lo, hi = gl_bounds([o])
        if hi[1] > 0.35 and lo[1] < 1.7:
            boxes.append([lo[0], lo[2], hi[0], hi[2]])
    boxes.sort(key=lambda b: -(b[2] - b[0]) * (b[3] - b[1]))
    keep = []
    for b in boxes:
        if not any(k[0] - .02 <= b[0] and k[1] - .02 <= b[1] and k[2] + .02 >= b[2] and k[3] + .02 >= b[3] for k in keep):
            keep.append(b)
    return keep


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    for n in CITY:
        objs = load("city", f"city/models/city_{n}.glb")
        lo, hi = gl_bounds(objs)
        meta[n] = {"min": lo, "max": hi, "boxes": BOXES.get(n) or solid_boxes(objs)}
        join(objs, n)
    trunk = {"broadleaf_tree": .55, "cedar_tree": .5, "sakura_tree": .45, "hydrangea_bush": .8, "mossy_boulder": 1.35, "bamboo_grove": 1.7, "grass_tuft": 0}
    for n in NATURE:
        objs = load("nature", f"nature/models/nature_{n}.glb")
        lo, hi = gl_bounds(objs)
        r = trunk[n]
        meta[n] = {"min": lo, "max": hi, "boxes": [[-r, -r, r, r]]}
        join(objs, n)
    for n in STREET:
        objs = load("street", f"street/models/street_{n}.glb")
        lo, hi = gl_bounds(objs)
        meta[n] = {"min": lo, "max": hi, "boxes": PROP_BOXES.get(n, [[lo[0], lo[2], hi[0], hi[2]]])}
        join(objs, n)
    for n in RIVER:
        objs = load("river", f"river/models/river_{n}.glb")
        lo, hi = gl_bounds(objs)
        meta[n] = {"min": lo, "max": hi, "boxes": []}
        join(objs, n)
    for o in sorted(load("river", "river/models/river_stones.glb"), key=lambda o: o.name):
        lo, hi = gl_bounds([o])  # ならべて置いてあるので、1つずつ原点へもどす
        cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
        n = base(o.name)
        join([o], n, (cx, 0, cz))
        r = round((hi[0] - lo[0]) * .36, 3)
        lo, hi = gl_bounds([o])
        meta[n] = {"min": lo, "max": hi, "boxes": [[-r, -r, r, r]]}
    for n in VEHICLES:
        objs = load("vehicles", f"vehicles/models/vehicle_{n}.glb")
        lo, hi = gl_bounds(objs)
        body = next(o for o in objs if "Body" in o.name)
        wheels = {}
        for o in objs:
            m = re.search(r"_Wheel_(..)", o.name)
            if m:
                a, b = gl_bounds([o])
                wheels[m[1]] = [round((a[i] + b[i]) / 2, 3) for i in range(3)]
                radius = round((b[1] - a[1]) / 2, 3)
                if m[1] == "FL":
                    fl = o
        for o in objs:
            if o not in (body, fl):
                bpy.data.objects.remove(o)
        reduce(join([body], f"{n}__Body"), CAR_BODY_TRIS)
        reduce(join([fl], f"{n}__Wheel", wheels["FL"]), CAR_WHEEL_TRIS)
        meta[n] = {"min": lo, "max": hi, "wheels": wheels, "radius": radius}

    for (pack, name), m in materials.items():
        m.name = f"{pack}:{name}"

    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in objs:  # 頂点の色（かげり）を必ず書き出す
        c = o.data.color_attributes
        if "Color" in c:
            c.active_color = c["Color"]
            c.render_color_index = c.active_color_index
    for o in sorted(objs, key=lambda o: o.name):
        print(f"[TOWN] {o.name:32} tris {tris(o):6} mats {len(o.data.materials)}")
    path = os.path.join(OUT, "town_assets.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_image_format="WEBP",
                              export_image_quality=82, export_vertex_color="ACTIVE", export_animations=False, export_tangents=False,
                              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6, export_draco_position_quantization=15,
                              export_draco_normal_quantization=10, export_draco_texcoord_quantization=14, export_draco_color_quantization=10)
    with open(os.path.join(OUT, "town_assets.json"), "w") as f:
        json.dump(meta, f, separators=(",", ":"))
    print(f"[TOWN] {path} {os.path.getsize(path) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
