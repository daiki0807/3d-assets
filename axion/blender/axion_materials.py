"""AXION の質感。画像は KAGERO と同じもの（計算で作成）を使い、色だけを変える"""
from kagero_materials import images  # noqa: F401

TILES = {'Suit': 12, 'Blue': 7, 'White': 7, 'Dark': 6, 'Steel': 8, 'Boot': 9, 'Gun': 9, 'Rubber': 20}
coat = lambda k, r: {'KHR_materials_clearcoat': {'clearcoatFactor': k, 'clearcoatRoughnessFactor': r}}
glow = lambda s: {'KHR_materials_emissive_strength': {'emissiveStrength': s}}
MATERIALS = {
    # 名前: 色, 金属, 粗さ, 法線, 粗さ画像, 法線の強さ, 発光, 追加
    'Suit': ((.017, .018, .021), .0, .84, 'suit_n', 'suit_r', .5, None, {}),
    'Rubber': ((.0078, .0080, .0090), .0, .60, None, None, 1, None, {}),
    'Blue': ((.032, .066, .178), .60, .38, 'paint_n', 'metal_r', .45, None, coat(.45, .22)),
    'Fin': ((.026, .066, .215), .0, .70, None, None, 1, None, {'KHR_materials_specular': {'specularFactor': .35}}),  # 角。うすい板なので、正面から白く光らないようにする
    'White': ((.50, .52, .55), .25, .46, 'paint_n', 'metal_r', .4, None, coat(.25, .3)),
    'Dark': ((.050, .053, .062), .40, .50, 'paint_n', 'paint_r', .6, None, coat(.20, .35)),
    'Steel': ((.060, .066, .084), .8, .46, None, 'metal_r', 1, None, {}),
    'Boot': ((.020, .021, .025), .1, .58, 'hide_n', 'hide_r', .8, None, coat(.1, .4)),
    'Gun': ((.060, .063, .070), .70, .44, 'paint_n', 'metal_r', .4, None, {}),
    'Light': ((.30, .07, .005), .0, .45, None, None, 1, (.80, .17, .008), glow(1.0)),
    'Glow': ((.50, .19, .015), .0, .40, None, None, 1, (1., .37, .022), glow(1.7)),
}
NO_AO = ('Glow', 'Light')


def material(name, names):
    c, metal, r, n, rt, k, e, ext = MATERIALS[name]
    d = {'name': name, 'pbrMetallicRoughness': {'baseColorFactor': [*c, 1], 'metallicFactor': metal, 'roughnessFactor': r}}
    if rt: d['pbrMetallicRoughness']['metallicRoughnessTexture'] = {'index': names.index(rt)}
    if n: d['normalTexture'] = {'index': names.index(n), 'scale': k}
    if e: d['emissiveFactor'] = list(e)
    if ext: d['extensions'] = ext
    return d
