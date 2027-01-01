"""書き出した GLB から、Blender の元ファイルと紹介画像を作る。
  blender -b --factory-startup --python zombies/blender/make_showcase.py
"""
import math, os, shutil, tempfile
from pathlib import Path
os.environ['HOME'] = tempfile.gettempdir()  # 元ファイルにホームフォルダの名前を書きこませない
import bpy
from mathutils import Vector
HERE = Path(__file__).resolve().parent; GLB = HERE.parent / 'models'
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.fps = 30; s.name = 'ZOMBIES'; node = lambda t, kind: next(n for n in t.nodes if n.type == kind)


def bring(name, x, y, turn, clip):
    old = set(bpy.data.objects); acts = set(bpy.data.actions); s.frame_set(0); bpy.ops.import_scene.gltf(filepath=str(GLB / f'zombie_{name}.glb')); new = [o for o in bpy.data.objects if o not in old]; arm = next(o for o in new if o.type == 'ARMATURE')
    for t in arm.animation_data.nla_tracks: t.mute = True
    for a in list(bpy.data.actions):
        if a not in acts: a.name = f"{name}_{a.name.split('.')[0]}"; a.use_fake_user = True
    act = bpy.data.actions[f'{name}_{clip}']; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]; arm.name = name
    top = bpy.data.objects.new('View_' + name, None); s.collection.objects.link(top); top.location = x, y, 0; top.rotation_euler.z = math.radians(turn)
    for o in new:
        if o.parent is None: o.parent = top
        if o.type == 'MESH' and o.name.startswith(('Icosphere', 'oni')): o.hide_render = o.hide_viewport = True
    return arm


def area(loc, aim, size, energy, col=(1, 1, 1)):
    l = bpy.data.lights.new('Light', 'AREA'); l.size, l.energy, l.color = size, energy, col; o = bpy.data.objects.new('Light', l); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(o)


def look(loc, aim): cam.location = loc; cam.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


s.world = bpy.data.worlds.new('Studio'); s.world.use_nodes = True; b = node(s.world.node_tree, 'BACKGROUND'); b.inputs[0].default_value = (.36, .42, .44, 1); b.inputs[1].default_value = .55
bpy.ops.mesh.primitive_plane_add(size=80); floor = bpy.context.object; floor.name = 'Floor'; mat = bpy.data.materials.new('Floor'); mat.use_nodes = True; p = node(mat.node_tree, 'BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value = (.30, .33, .33, 1); p.inputs['Roughness'].default_value = .75; floor.data.materials.append(mat)
cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera')); s.collection.objects.link(cam); s.camera = cam; cam.data.lens = 70
for k in ('filename', 'scene', 'camera', 'date', 'time', 'frame', 'render_time'): setattr(s.render, 'use_stamp_' + k, False)
s.render.engine = 'CYCLES'; s.cycles.samples = 40; s.cycles.use_denoising = True; s.view_settings.look = 'AgX - Medium High Contrast'
try:
    c = bpy.context.preferences.addons['cycles'].preferences; c.compute_device_type = 'METAL'; c.get_devices(); s.cycles.device = 'GPU'
    for d in c.devices: d.use = True
except Exception as e: print('CPUで描きます:', e)

four = [bring('walker', -1.75, 0, 14, 'Walk'), bring('runner', -.55, 0, 8, 'Run'), bring('drifter', .55, 0, -6, 'Idle'), bring('brute', 1.85, 0, -14, 'Idle')]
bring('boss', 5.5, 0, -14, 'Idle')  # 骸大将。紹介画像の外に立たせておく
area((-4, -5, 4.5), (0, 0, 1), 3, 520, (1, .93, .84)); area((4, 4, 3.6), (0, 0, 1.2), 2, 420, (.70, .85, 1)); area((-4, 4, 3), (0, 0, 1.2), 2, 260, (.75, .88, 1)); area((3, -5, 2), (0, 0, 1), 3, 120)
bpy.context.view_layer.update(); look((.1, -10.4, 1.6), (.1, 0, 1.08)); s.frame_end = 102; bpy.ops.file.pack_all(); s.render.filepath = '//'; tmp = Path(tempfile.gettempdir()) / 'zombies.blend'; bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(tmp), compress=True); shutil.move(tmp, HERE / 'zombies.blend')
s.render.resolution_x, s.render.resolution_y = 1920, 960; s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 90; s.render.filepath = str(HERE / 'zombies_showcase.jpg'); s.frame_set(3); bpy.ops.render.render(write_still=True)
# 一覧ページ用。少し寄せて、手前の顔を見せる
for a, (x, y, t) in zip(four, ((-.50, -.55, 8), (-1.25, .75, 16), (.40, -.15, -4), (.85, 1.25, -8))): o = a.parent if a.parent else a; o.location = x, y, 0; o.rotation_euler.z = math.radians(t)
cam.data.lens = 60; look((-.15, -5.0, 1.45), (-.12, 0, 1.24)); s.render.resolution_x, s.render.resolution_y = 1200, 750; s.render.image_settings.quality = 88; s.render.filepath = str(HERE.parent / 'preview.jpg'); bpy.ops.render.render(write_still=True)
