"""AETHER の質感。画像は KAGERO と同じもの（計算で作成）を使い、色だけを変える"""
from kagero_materials import images  # noqa: F401

TILES = {'Suit': 12, 'Silver': 7, 'Navy': 6, 'Steel': 8, 'Coat': 12, 'Boot': 9, 'Shaft': 12, 'Edge': 9, 'Rubber': 20}
coat = lambda k, r: {'KHR_materials_clearcoat': {'clearcoatFactor': k, 'clearcoatRoughnessFactor': r}}
glow = lambda s: {'KHR_materials_emissive_strength': {'emissiveStrength': s}}
sheen = {'KHR_materials_sheen': {'sheenColorFactor': [.07, .09, .20], 'sheenRoughnessFactor': .5}}
MATERIALS = {
    # 名前: 色, 金属, 粗さ, 法線, 粗さ画像, 法線の強さ, 発光, 追加
    'Suit': ((.016, .017, .021), .0, .86, 'suit_n', 'suit_r', .5, None, {}),
    'Rubber': ((.0075, .0080, .0100), .0, .60, None, None, 1, None, {}),
    'Silver': ((.36, .368, .395), .74, .44, 'paint_n', 'metal_r', .5, None, coat(.25, .25)),
    'Navy': ((.018, .024, .052), .35, .46, 'paint_n', 'paint_r', .6, None, coat(.45, .2)),
    'Steel': ((.060, .062, .072), .8, .46, None, 'metal_r', 1, None, {}),
    'Boot': ((.018, .024, .050), .1, .58, 'hide_n', 'hide_r', .8, None, coat(.2, .3)),
    'Shaft': ((.050, .052, .060), .75, .48, None, 'metal_r', 1, None, {}),
    'Edge': ((.20, .205, .23), .9, .36, None, 'metal_r', 1, None, {}),
    'Coat': ((.0140, .0178, .037), .0, .80, 'sash_n', None, .5, None, sheen),
    'Trim': ((.20, .205, .22), .7, .48, None, 'metal_r', 1, None, {}),
    'Light': ((.14, .05, .42), .0, .45, None, None, 1, (.24, .065, .95), glow(1.15)),
    'Glow': ((.22, .08, .60), .0, .40, None, None, 1, (.34, .10, 1.), glow(2.1)),
}
NO_AO = ('Glow', 'Light')


def material(name, names):
    c, metal, r, n, rt, k, e, ext = MATERIALS[name]
    d = {'name': name, 'pbrMetallicRoughness': {'baseColorFactor': [*c, 1], 'metallicFactor': metal, 'roughnessFactor': r}}
    if rt: d['pbrMetallicRoughness']['metallicRoughnessTexture'] = {'index': names.index(rt)}
    if n: d['normalTexture'] = {'index': names.index(n), 'scale': k}
    if e: d['emissiveFactor'] = list(e)
    if name in ('Coat', 'Trim'): d['doubleSided'] = True
    if ext: d['extensions'] = ext
    return d
