"""質感の画像（すべて計算で作る。写真や配布素材は使わない）と、材質の一覧"""
import struct, zlib
import numpy as np

PNG = b'\x89PNG'
S = 256
yy, xx = np.mgrid[0:S, 0:S] / S


def png(a):
    a = np.clip(np.round(a * 255), 0, 255).astype(np.uint8); h, w, c = a.shape
    raw = b''.join(b'\0' + a[i].tobytes() for i in range(h)); chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    return PNG + b'\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {1: 0, 3: 2}[c], 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')


def normal(h, k):
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = np.dstack([-dx, dy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5


def noise(seed, lo, hi):
    f = np.fft.fft2(np.random.default_rng(seed).standard_normal((S, S))); r = np.hypot(*np.meshgrid(np.fft.fftfreq(S) * S, np.fft.fftfreq(S) * S))
    n = np.fft.ifft2(f * ((r > lo) & (r < hi))).real; return n / n.std()


def hexes(n=8):
    """スーツ: 六角形の編み目"""
    r = np.array([1, 3 ** .5]) ; p = np.dstack([xx * n, yy * n * 3 ** .5 * round(n / 3 ** .5) / (n / 3 ** .5) / 1.0]) ; p = np.dstack([xx * n, yy * round(n / 3 ** .5) * 3 ** .5])
    a = np.mod(p, r) - r / 2; b = np.mod(p - r / 2, r) - r / 2
    q = np.abs(np.where(((a ** 2).sum(2) < (b ** 2).sum(2))[..., None], a, b)); d = np.maximum(q @ np.array([.5, 3 ** .5 / 2]), q[..., 0])
    t = np.clip((.5 - d) / .13, 0, 1); return t * t * (3 - 2 * t)


def twill(n=8):
    """炭素繊維: 2/2 の綾織り"""
    i, j = np.floor(xx * n), np.floor(yy * n); over = np.mod(i + j, 4) < 2; u, v = np.mod(xx * n, 1), np.mod(yy * n, 1)
    s = np.mod(i + j, 2); warp = np.sin(np.pi * (np.mod(yy * n + i, 4) % 2) / 2) * .7 + .3 * np.sin(np.pi * u) ** .5; weft = np.sin(np.pi * (np.mod(xx * n + j, 4) % 2) / 2) * .7 + .3 * np.sin(np.pi * v) ** .5
    return np.where(over, warp, weft), over


def cloth(n=32):
    a, b = np.sin(np.pi * xx * n) ** 2, np.sin(np.pi * yy * n) ** 2; k = np.mod(np.floor(xx * n) + np.floor(yy * n), 2)
    return np.where(k > 0, a, b) + .10 * noise(4, 2, 30)


def images():
    h = hexes(); t, over = twill(); rough = lambda r: np.dstack([np.ones_like(r), r, np.ones_like(r)])
    brushed = np.repeat(noise(8, 3, 120).mean(0, keepdims=True), S, 0); brushed = brushed / brushed.std()
    return {'suit_n': png(normal(h + .05 * noise(1, 20, 90), 1.5)), 'suit_r': png(rough(np.clip(.80 - .30 * h + .03 * noise(2, 1, 12), 0, 1))),
            'carbon_n': png(normal(t, 1.6)), 'carbon_r': png(rough(np.where(over, .72, 1.0))),
            'cloth_n': png(normal(cloth(), 1.3)), 'paint_n': png(normal(noise(3, 30, 110), .055)),
            'paint_r': png(rough(np.clip(.86 + .07 * noise(6, 1, 9) + .05 * noise(7, 9, 60), 0, 1))), 'metal_r': png(rough(np.clip(.80 + .11 * brushed + .06 * noise(9, 1, 10), 0, 1)))}


# 1mあたりの模様のくり返し
TILES = {'Suit': 17, 'Carbon': 26, 'Scarf': 16, 'Indigo': 22, 'Pearl': 9, 'Titanium': 14, 'Rubber': 20}
coat = lambda k, r: {'KHR_materials_clearcoat': {'clearcoatFactor': k, 'clearcoatRoughnessFactor': r}}
MATERIALS = {
    # 名前: 色, 金属, 粗さ, 法線, 粗さ画像, 法線の強さ, 追加
    'Suit': ((.0105, .0135, .026), .0, .92, 'suit_n', 'suit_r', .9, {}),
    'Rubber': ((.010, .011, .014), .0, .55, None, None, 1, {}),
    'Carbon': ((.030, .036, .052), .35, .52, 'carbon_n', 'carbon_r', .8, coat(.9, .10)),
    'Indigo': ((.011, .030, .140), .68, .34, 'paint_n', 'paint_r', .8, coat(1, .045)),
    'Pearl': ((.60, .585, .545), .0, .38, None, None, 1, coat(1, .06)),
    'Titanium': ((.40, .43, .49), 1., .34, None, 'metal_r', 1, {}),
    'Visor': ((.0022, .0032, .008), .0, .10, None, None, 1, {**coat(1, .02), 'KHR_materials_iridescence': {'iridescenceFactor': .55, 'iridescenceIor': 1.7, 'iridescenceThicknessMinimum': 280, 'iridescenceThicknessMaximum': 280}}),
    'Ion': ((.0, .30, .32), .0, .3, None, None, 1, {'KHR_materials_emissive_strength': {'emissiveStrength': 1.5}}),
    'Scarf': ((.86, .062, .008), .0, .85, 'cloth_n', None, .8, {'KHR_materials_sheen': {'sheenColorFactor': [.55, .16, .07], 'sheenRoughnessFactor': .5}}),
}


def material(name, images):
    c, metal, r, n, rt, k, ext = MATERIALS[name]
    d = {'name': name, 'pbrMetallicRoughness': {'baseColorFactor': [*c, 1], 'metallicFactor': metal, 'roughnessFactor': r}}
    if rt: d['pbrMetallicRoughness']['metallicRoughnessTexture'] = {'index': images.index(rt)}
    if n: d['normalTexture'] = {'index': images.index(n), 'scale': k}
    if name == 'Ion': d['emissiveFactor'] = [.0, .70, .92]
    if name == 'Scarf': d['doubleSided'] = True
    if ext: d['extensions'] = ext
    return d
