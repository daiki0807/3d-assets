"""HAYATE の質感。画像は KAGERO と同じもの（計算で作成）を使い、色だけを変える"""
from kagero_materials import images  # noqa: F401

TILES = {'Suit': 12, 'Armor': 6, 'Teal': 6, 'Steel': 8, 'Frame': 12, 'Strap': 10, 'Cape': 12, 'CapeLine': 12, 'Boot': 9, 'Riser': 14, 'Limb': 9, 'Rubber': 20}
coat = lambda k, r: {'KHR_materials_clearcoat': {'clearcoatFactor': k, 'clearcoatRoughnessFactor': r}}
glow = lambda s: {'KHR_materials_emissive_strength': {'emissiveStrength': s}}
sheen = {'KHR_materials_sheen': {'sheenColorFactor': [.05, .15, .18], 'sheenRoughnessFactor': .5}}
MATERIALS = {
    # 名前: 色, 金属, 粗さ, 法線, 粗さ画像, 法線の強さ, 発光, 追加
    'Suit': ((.036, .041, .052), .0, .88, 'suit_n', 'suit_r', .5, None, {}),
    'Rubber': ((.0085, .0095, .0115), .0, .62, None, None, 1, None, {}),
    'Armor': ((.56, .575, .59), .05, .50, 'paint_n', 'paint_r', .8, None, coat(.25, .25)),
    'Teal': ((.0085, .056, .076), .25, .48, 'paint_n', 'paint_r', .7, None, coat(.35, .22)),
    'Steel': ((.040, .056, .072), .55, .42, 'paint_n', 'paint_r', .5, None, coat(.5, .18)),
    'Fin': ((.034, .046, .058), .2, .62, None, None, 1, None, {}),
    'Frame': ((.125, .135, .145), .7, .50, None, 'metal_r', 1, None, {}),
    'Strap': ((.050, .048, .046), .0, .80, 'sash_n', None, .8, None, {}),
    'Pouch': ((.046, .044, .042), .0, .78, None, None, 1, None, {}),
    'Boot': ((.030, .033, .038), .0, .70, 'hide_n', 'hide_r', .9, None, {}),
    'Riser': ((.044, .049, .056), .5, .52, None, 'metal_r', 1, None, {}),
    'Limb': ((.022, .026, .031), .4, .42, 'hide_n', 'hide_r', .2, None, coat(.4, .2)),
    'Cape': ((.0085, .040, .054), .0, .86, 'sash_n', None, .6, None, sheen),
    'CapeLine': ((.022, .125, .155), .0, .60, None, None, 1, (.004, .035, .046), {}),
    'Light': ((.03, .28, .36), .0, .45, None, None, 1, (.02, .42, .56), {}),
    'Glow': ((.05, .55, .65), .0, .40, None, None, 1, (.10, .80, 1.), glow(2.2)),
}
NO_AO = ('Glow', 'Light')


def material(name, names):
    c, metal, r, n, rt, k, e, ext = MATERIALS[name]
    d = {'name': name, 'pbrMetallicRoughness': {'baseColorFactor': [*c, 1], 'metallicFactor': metal, 'roughnessFactor': r}}
    if rt: d['pbrMetallicRoughness']['metallicRoughnessTexture'] = {'index': names.index(rt)}
    if n: d['normalTexture'] = {'index': names.index(n), 'scale': k}
    if e: d['emissiveFactor'] = list(e)
    if name == 'Cape': d['doubleSided'] = True
    if ext: d['extensions'] = ext
    return d
