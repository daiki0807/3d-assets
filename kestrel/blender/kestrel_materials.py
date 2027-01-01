"""KESTREL の質感。画像は KAGERO と同じもの（計算で作成）を使い、色だけを変える"""
from kagero_materials import images  # noqa: F401

TILES = {'Suit': 12, 'Plate': 7, 'Dark': 6, 'Steel': 8, 'Bronze': 7, 'Boot': 9, 'Pouch': 12, 'Gun': 9, 'Rubber': 20}
coat = lambda k, r: {'KHR_materials_clearcoat': {'clearcoatFactor': k, 'clearcoatRoughnessFactor': r}}
glow = lambda s: {'KHR_materials_emissive_strength': {'emissiveStrength': s}}
MATERIALS = {
    # 名前: 色, 金属, 粗さ, 法線, 粗さ画像, 法線の強さ, 発光, 追加
    'Suit': ((.017, .018, .020), .0, .86, 'suit_n', 'suit_r', .5, None, {}),
    'Rubber': ((.0078, .0080, .0088), .0, .60, None, None, 1, None, {}),
    'Plate': ((.165, .172, .188), .62, .46, 'paint_n', 'metal_r', .5, None, coat(.18, .35)),
    'Dark': ((.068, .071, .079), .48, .50, 'paint_n', 'paint_r', .6, None, coat(.20, .35)),
    'Steel': ((.080, .083, .091), .8, .46, None, 'metal_r', 1, None, {}),
    'Bronze': ((.46, .245, .145), .72, .42, 'paint_n', 'metal_r', .5, None, coat(.15, .3)),
    'Boot': ((.022, .023, .026), .1, .58, 'hide_n', 'hide_r', .8, None, coat(.1, .4)),
    'Pouch': ((.020, .021, .022), .0, .78, 'hide_n', None, .8, None, {}),
    'Gun': ((.048, .050, .056), .75, .44, 'paint_n', 'metal_r', .4, None, {}),
    'Light': ((.04, .18, .42), .0, .45, None, None, 1, (.035, .34, .95), glow(1.2)),
    'Glow': ((.08, .35, .60), .0, .40, None, None, 1, (.10, .55, 1.), glow(2.2)),
    'Mode': ((.08, .35, .60), .0, .40, None, None, 1, (.10, .55, 1.), glow(2.2)),  # 銃の光。ゲームで、連写とショットガンの色を変える
}
NO_AO = ('Glow', 'Light', 'Mode')


def material(name, names):
    c, metal, r, n, rt, k, e, ext = MATERIALS[name]
    d = {'name': name, 'pbrMetallicRoughness': {'baseColorFactor': [*c, 1], 'metallicFactor': metal, 'roughnessFactor': r}}
    if rt: d['pbrMetallicRoughness']['metallicRoughnessTexture'] = {'index': names.index(rt)}
    if n: d['normalTexture'] = {'index': names.index(n), 'scale': k}
    if e: d['emissiveFactor'] = list(e)
    if ext: d['extensions'] = ext
    return d
