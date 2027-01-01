"""Kestrel.glb から、Blender の元ファイルと、設定画と同じ並びの紹介画像を作る。
  blender -b --factory-startup --python kestrel/blender/make_showcase.py
"""
import math, os, shutil, tempfile
from pathlib import Path
os.environ['HOME'] = tempfile.gettempdir()  # 元ファイルにホームフォルダの名前を書きこませない
import bpy
from mathutils import Vector
HERE = Path(__file__).resolve().parent; GLB = HERE.parent / 'Kestrel.glb'
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.fps = 30; s.name = 'KESTREL'
node = lambda t, kind: next(n for n in t.nodes if n.type == kind)


def bring(x, turn):
    old = set(bpy.data.objects); acts = set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath=str(GLB)); new = [o for o in bpy.data.objects if o not in old]
    arm = next(o for o in new if o.type == 'ARMATURE')
    for t in arm.animation_data.nla_tracks: t.mute = True
    act = next(a for a in bpy.data.actions if a not in acts and a.name.startswith('Stance')); arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    top = bpy.data.objects.new('View', None); s.collection.objects.link(top); top.location.x = x; top.rotation_euler.z = math.radians(turn)
    for o in new:
        if o.parent is None: o.parent = top
        if o.type == 'MESH' and o.name.startswith('Icosphere'): o.hide_render = o.hide_viewport = True


def area(loc, aim, size, energy):
    l = bpy.data.lights.new('Light', 'AREA'); l.size, l.energy = size, energy; o = bpy.data.objects.new('Light', l); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(o)


s.world = bpy.data.worlds.new('Studio'); s.world.use_nodes = True; b = node(s.world.node_tree, 'BACKGROUND'); b.inputs[0].default_value = (.62, .64, .69, 1); b.inputs[1].default_value = .75
bpy.ops.mesh.primitive_plane_add(size=80); floor = bpy.context.object; floor.name = 'Floor'; mat = bpy.data.materials.new('Floor'); mat.use_nodes = True; p = node(mat.node_tree, 'BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value = (.62, .64, .68, 1); p.inputs['Roughness'].default_value = .6; floor.data.materials.append(mat)
cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera')); s.collection.objects.link(cam); s.camera = cam; cam.data.lens = 85
for k in ('filename', 'scene', 'camera', 'date', 'time', 'frame', 'render_time'): setattr(s.render, 'use_stamp_' + k, False)
s.render.engine = 'CYCLES'; s.cycles.samples = 48; s.cycles.use_denoising = True; s.view_settings.look = 'AgX - Medium High Contrast'
try:
    c = bpy.context.preferences.addons['cycles'].preferences; c.compute_device_type = 'METAL'; c.get_devices(); s.cycles.device = 'GPU'
    for d in c.devices: d.use = True
except Exception as e: print('CPUで描きます:', e)


def look(loc, aim): cam.location = loc; cam.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


# 1人だけの元ファイル
bring(0, 0); area((-3, -4, 4.2), (0, 0, 1.1), 2.2, 300); area((4, -2, 2.4), (0, 0, 1.1), 2.5, 110); area((2.5, 3, 3.4), (0, 0, 1.1), 1.6, 190); area((-2.5, 3, 3), (0, 0, 1.1), 1.6, 160)
look((-3.2, -4.6, 1.35), (0, 0, .97)); s.frame_end = 120; bpy.ops.file.pack_all(); s.render.filepath = '//'
tmp = Path(tempfile.gettempdir()) / 'kestrel.blend'  # 元ファイルに自分のフォルダ名を残さないよう、よそで保存して移す
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=str(tmp), compress=True); shutil.move(tmp, HERE / 'kestrel.blend')
s.render.resolution_x, s.render.resolution_y = 1200, 750; look((-2.9, -5.0, 1.62), (-.22, 0, 1.38)); s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 88; s.render.filepath = str(HERE.parent / 'preview.jpg'); bpy.ops.render.render(write_still=True)
# 設定画と同じ4方向
for o in [o for o in bpy.data.objects if o.name.startswith('View')]: o.location.x = -2.35
bring(-.95, 90); bring(.95, 180); bring(3.15, -40)
for x in (-2.55, -.8, .95, 3.15): area((x - 1.5, -4, 4.2), (x, 0, 1.1), 2.2, 70); area((x + 1, 3, 3.4), (x, 0, 1.1), 1.6, 60)
cam.data.lens = 100; look((.15, -23, 1.6), (.15, 0, .98)); s.render.resolution_x, s.render.resolution_y = 1920, 760; s.render.image_settings.file_format = 'PNG'; s.render.filepath = str(HERE / 'kestrel_showcase.png'); bpy.ops.render.render(write_still=True)
