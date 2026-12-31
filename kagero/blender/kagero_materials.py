"""KAGERO の質感（画像はすべて計算で作る）。道具は GRAVIS の armor_textures.py を共用する"""
import numpy as np
import armor_textures as tex
from armor_textures import S, xx, yy, cloth, noise, normal, png

rough = lambda r: png(np.dstack([np.ones_like(r), np.clip(r, 0, 1), np.ones_like(r)]))


def images():
    grain = noise(11, 14, 60); worn = noise(12, 1, 8); fine = noise(13, 40, 120)
    scratch = np.zeros((S, S)); rng = np.random.default_rng(14)
    for _ in range(26):  # 塗装の細いすり傷
        x, y, a, n = *rng.uniform(0, S, 2), rng.uniform(-.5, .5) + .8, rng.integers(12, 60); t = np.arange(n)
        scratch[(y + t * np.sin(a)).astype(int) % S, (x + t * np.cos(a)).astype(int) % S] = rng.uniform(.4, 1)
    brushed = np.repeat(noise(8, 3, 120).mean(0, keepdims=True), S, 0); brushed /= brushed.std()
    return {'suit_n': png(normal(cloth(32), .7)), 'suit_r': rough(.88 + .02 * worn),
            'hide_n': png(normal(grain * .5 + fine * .2, .32)), 'hide_r': rough(.80 + .08 * worn + .05 * grain),
            'paint_n': png(normal(.35 * noise(3, 30, 110) - 2.2 * scratch, .10)), 'paint_r': rough(.80 + .09 * worn + .04 * grain + .16 * scratch),
            'metal_r': rough(.80 + .10 * brushed + .08 * worn), 'sash_n': png(normal(cloth(32), 1.1))}


TILES = {'Suit': 12, 'Shell': 8, 'Leather': 9, 'Crimson': 6, 'Gunmetal': 14, 'Bronze': 14, 'Sash': 14, 'Wrap': 26, 'Blade': 10, 'Rubber': 20}
coat = lambda k, r: {'KHR_materials_clearcoat': {'clearcoatFactor': k, 'clearcoatRoughnessFactor': r}}
glow = lambda s: {'KHR_materials_emissive_strength': {'emissiveStrength': s}}
MATERIALS = {
    # 名前: 色, 金属, 粗さ, 法線, 粗さ画像, 法線の強さ, 発光, 追加
    'Suit': ((.0100, .0104, .0118), .0, .95, 'suit_n', 'suit_r', .5, None, {}),
    'Rubber': ((.0070, .0072, .0080), .0, .62, None, None, 1, None, {}),
    'Leather': ((.0105, .0105, .0115), .0, .66, 'hide_n', 'hide_r', .9, None, {}),
    'Shell': ((.0130, .0138, .0155), .35, .50, 'hide_n', 'hide_r', .22, None, coat(.35, .28)),
    'Crimson': ((.140, .0088, .0150), .40, .56, 'paint_n', 'paint_r', .7, None, coat(.28, .30)),
    'Gunmetal': ((.150, .138, .120), 1., .50, None, 'metal_r', 1, None, {}),
    'Bronze': ((.345, .235, .125), 1., .46, None, 'metal_r', 1, None, {}),
    'Blade': ((.060, .043, .035), .9, .42, None, None, 1, None, {}),
    'Heat': ((.080, .035, .015), .6, .45, None, None, 1, (.85, .20, .025), glow(.55)),
    'Glow': ((.60, .30, .06), .0, .40, None, None, 1, (1., .47, .09), glow(1.7)),
    'Wrap': ((.0120, .0110, .0105), .0, .85, 'sash_n', None, .8, None, {}),
    'Sash': ((.130, .0070, .0120), .0, .88, 'sash_n', None, .7, None, {'KHR_materials_sheen': {'sheenColorFactor': [.30, .05, .06], 'sheenRoughnessFactor': .55}}),
}


def material(name, names):
    c, metal, r, n, rt, k, e, ext = MATERIALS[name]
    d = {'name': name, 'pbrMetallicRoughness': {'baseColorFactor': [*c, 1], 'metallicFactor': metal, 'roughnessFactor': r}}
    if rt: d['pbrMetallicRoughness']['metallicRoughnessTexture'] = {'index': names.index(rt)}
    if n: d['normalTexture'] = {'index': names.index(n), 'scale': k}
    if e: d['emissiveFactor'] = list(e)
    if name == 'Sash': d['doubleSided'] = True
    if ext: d['extensions'] = ext
    return d
