#!/usr/bin/env python3
"""
Generates high-res realistic PBR textures (Albedo + Normal) for 4 Japanese civilian 3D assets:
- 1024x1024 realistic painted male & female face textures (clear eyes, irises, brows, nose/lip shading)
- Deeply textured tailored fabrics (wool suit, cable knit, indigo denim, trench gabardine, leather, hair)
"""
import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

TEX_DIR = "/home/antigravity/city-building-assets/people/blender/textures"
os.makedirs(TEX_DIR, exist_ok=True)


def height_to_normal(height_img, strength=2.6):
    h = np.asarray(height_img.convert("L"), dtype=np.float32) / 255.0
    hp = np.pad(h, 1, mode="wrap")
    tl, t, tr = hp[:-2, :-2], hp[:-2, 1:-1], hp[:-2, 2:]
    l, r = hp[1:-1, :-2], hp[1:-1, 2:]
    bl, b, br = hp[2:, :-2], hp[2:, 1:-1], hp[2:, 2:]

    dx = (tr + 2.0 * r + br - (tl + 2.0 * l + bl)) * strength
    dy = (bl + 2.0 * b + br - (tl + 2.0 * t + tr)) * strength
    dz = np.ones_like(dx)

    inv = 1.0 / np.sqrt(dx * dx + dy * dy + dz * dz)
    nx = (-dx * inv * 0.5 + 0.5) * 255.0
    ny = (dy * inv * 0.5 + 0.5) * 255.0
    nz = (dz * inv * 0.5 + 0.5) * 255.0
    return Image.fromarray(np.stack([nx, ny, nz], axis=-1).clip(0, 255).astype(np.uint8), mode="RGB")


def gen_fabric(prefix, base_rgb, weave_step=4, noise_std=7.0, strength=2.8, seed=1, fold_amp=14.0):
    """Generates rich woven fabric with subtle natural cloth folds & AO shading."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    warp = np.sin(xx * (math.tau / weave_step)) * 0.5 + 0.5
    weft = np.sin(yy * (math.tau / weave_step)) * 0.5 + 0.5
    weave = warp * 0.55 + weft * 0.45

    # Soft organic cloth creases/folds
    folds = (
        np.sin(xx * 0.035 + np.sin(yy * 0.025) * 1.4) * 0.6
        + np.cos(yy * 0.045 - xx * 0.015) * 0.4
    ) * fold_amp

    rng = np.random.default_rng(seed)
    grain = rng.normal(0.0, noise_std, size=(S, S))

    r = np.clip(base_rgb[0] + (weave - 0.5) * 20.0 + folds + grain, 0, 255)
    g = np.clip(base_rgb[1] + (weave - 0.5) * 20.0 + folds + grain, 0, 255)
    b = np.clip(base_rgb[2] + (weave - 0.5) * 20.0 + folds + grain, 0, 255)
    col = Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB")

    h_arr = np.clip(128.0 + (weave - 0.5) * 85.0 + folds * 2.5 + grain * 1.8, 0, 255).astype(np.uint8)
    norm = height_to_normal(Image.fromarray(h_arr, "L").filter(ImageFilter.GaussianBlur(0.7)), strength=strength)
    col.save(os.path.join(TEX_DIR, f"{prefix}_albedo.png"))
    norm.save(os.path.join(TEX_DIR, f"{prefix}_normal.png"))


def gen_hair(prefix, base_rgb, seed=10):
    S = 512
    col = Image.new("RGB", (S, S), base_rgb)
    hgt = Image.new("L", (S, S), 128)
    cd = ImageDraw.Draw(col, "RGBA")
    hd = ImageDraw.Draw(hgt)
    rng = random.Random(seed)

    for _ in range(1200):
        x = rng.randint(0, S - 1)
        bright = rng.random() > 0.45
        d = rng.randint(12, 30) if bright else -rng.randint(10, 24)
        c = tuple(max(0, min(255, ch + d)) for ch in base_rgb) + (165,)
        dx = rng.randint(-8, 8)
        cd.line([(x, 0), (x + dx, S)], fill=c, width=rng.randint(1, 3))
        hd.line([(x, 0), (x + dx, S)], fill=195 if bright else 65, width=2)

    norm = height_to_normal(hgt.filter(ImageFilter.GaussianBlur(0.8)), strength=3.0)
    col.save(os.path.join(TEX_DIR, f"{prefix}_albedo.png"))
    norm.save(os.path.join(TEX_DIR, f"{prefix}_normal.png"))


def gen_skin():
    S = 512
    rng = np.random.default_rng(77)
    base = np.array([218.0, 174.0, 148.0])
    noise = rng.normal(0.0, 3.8, size=(S, S, 1))
    arr = np.clip(base + noise, 0, 255).astype(np.uint8)
    Image.fromarray(arr, "RGB").save(os.path.join(TEX_DIR, "skin_albedo.png"))

    h_arr = np.clip(128.0 + rng.normal(0.0, 14.0, size=(S, S)), 0, 255).astype(np.uint8)
    height_to_normal(Image.fromarray(h_arr, "L").filter(ImageFilter.GaussianBlur(0.8)), strength=0.9).save(
        os.path.join(TEX_DIR, "skin_normal.png")
    )


def gen_face_texture(prefix, is_male=True):
    """
    Generates a 1024x1024 realistic Japanese face texture mapped onto the head sphere:
    - Front center of face is at u = 0.5 (x = 512), eye level at v = 0.52 (y = 492 in image coords).
    - Draws clear sclera, dark-brown iris, pupil, specular catchlight, upper eyelid crease,
      distinct eyebrows, subtle nose shadow, natural cheeks, and realistic lips.
    """
    S = 1024
    base_skin = (212, 168, 142) if is_male else (226, 184, 160)
    img = Image.new("RGB", (S, S), base_skin)
    hgt = Image.new("L", (S, S), 128)
    d = ImageDraw.Draw(img, "RGBA")
    hd = ImageDraw.Draw(hgt)

    # Subtle ambient facial shading (warmer cheeks, slightly darker jaw/under-brow AO)
    # Under-chin / jaw shadow
    for y in range(620, 820):
        a = int(38 * ((y - 620) / 200.0))
        d.line([(280, y), (744, y)], fill=(120, 78, 60, a))

    # Soft cheek warmth
    cheek_col = (205, 130, 118, 22 if is_male else 38)
    for cx in (418, 606):
        for r in range(65, 15, -10):
            d.ellipse((cx - r, 535 - r * 0.65, cx + r, 535 + r * 0.65), fill=cheek_col)

    # Subtle nose bridge highlight & nostril shadows
    d.line([(512, 470), (512, 548)], fill=(242, 206, 184, 55), width=10)
    d.ellipse((492, 548, 532, 566), fill=(150, 102, 82, 52))
    d.ellipse((496, 552, 507, 560), fill=(95, 58, 46, 125))
    d.ellipse((517, 552, 528, 560), fill=(95, 58, 46, 125))

    # --- EYES (Clear, crisp, expressive for BOTH men and women!) ---
    eye_y = 482
    eye_rx = 26 if is_male else 27
    eye_ry = 13 if is_male else 15

    for side, ex in ((-1, 444), (1, 580)):
        # Subtle eye socket shadow above eye
        d.ellipse((ex - eye_rx - 12, eye_y - eye_ry - 16, ex + eye_rx + 12, eye_y + eye_ry + 4), fill=(142, 96, 78, 42))

        # Sclera (warm off-white eye white)
        eye_box = (ex - eye_rx, eye_y - eye_ry, ex + eye_rx, eye_y + eye_ry)
        d.ellipse(eye_box, fill=(244, 240, 236, 255))
        hd.ellipse(eye_box, fill=165)

        # Dark brown iris
        ir = 12 if is_male else 13
        d.ellipse((ex - ir, eye_y - ir + 1, ex + ir, eye_y + ir + 1), fill=(52, 34, 24, 255))
        d.ellipse((ex - ir + 3, eye_y - ir + 4, ex + ir - 3, eye_y + ir - 2), fill=(76, 50, 34, 255))
        # Black pupil
        pr = 6
        d.ellipse((ex - pr, eye_y - pr + 1, ex + pr, eye_y + pr + 1), fill=(14, 12, 14, 255))
        # Bright specular catchlight dot so eyes look alive!
        d.ellipse((ex - 5, eye_y - 5, ex - 1, eye_y - 1), fill=(255, 255, 255, 245))
        d.ellipse((ex + 3, eye_y + 2, ex + 5, eye_y + 4), fill=(255, 255, 255, 160))

        # Crisp dark upper lash line & subtle lower rim
        d.arc((ex - eye_rx - 2, eye_y - eye_ry - 2, ex + eye_rx + 2, eye_y + eye_ry + 2), 192, 348, fill=(24, 18, 18, 255), width=5 if is_male else 6)
        d.arc((ex - eye_rx, eye_y - eye_ry, ex + eye_rx, eye_y + eye_ry), 20, 160, fill=(115, 78, 66, 150), width=2)
        # Double eyelid fold line
        d.arc((ex - eye_rx + 2, eye_y - eye_ry - 9, ex + eye_rx - 2, eye_y + eye_ry - 4), 205, 335, fill=(125, 82, 66, 130), width=2)

        # Well-defined eyebrows (stronger & straighter for men, softer arch for women)
        brow_y = eye_y - 30 if is_male else eye_y - 33
        brow_w = 8 if is_male else 5
        brow_col = (34, 28, 26, 235) if is_male else (66, 48, 38, 215)
        if side == -1:
            pts = [(ex - 32, brow_y + 4), (ex - 4, brow_y - 4), (ex + 28, brow_y + 1)]
        else:
            pts = [(ex - 28, brow_y + 1), (ex + 4, brow_y - 4), (ex + 32, brow_y + 4)]
        d.line(pts, fill=brow_col, width=brow_w, joint="curve")
        hd.line(pts, fill=190, width=brow_w)

    # --- LIPS / MOUTH ---
    mouth_y = 602
    lip_col = (176, 114, 102, 225) if is_male else (206, 116, 118, 235)
    # Upper & lower lip shape
    d.polygon([(476, mouth_y), (498, mouth_y - 7), (512, mouth_y - 4), (526, mouth_y - 7), (548, mouth_y), (512, mouth_y + 2)], fill=lip_col)
    d.polygon([(480, mouth_y + 1), (544, mouth_y + 1), (526, mouth_y + 12), (498, mouth_y + 12)], fill=(lip_col[0] + 12, lip_col[1] + 10, lip_col[2] + 10, 220))
    # Subtle mouth center parting line
    d.line([(478, mouth_y + 1), (512, mouth_y + 3), (546, mouth_y + 1)], fill=(112, 62, 56, 200), width=2)
    # Soft chin shadow below lower lip
    d.arc((492, mouth_y + 8, 532, mouth_y + 24), 20, 160, fill=(132, 86, 68, 95), width=3)

    # Subtle skin pore grain
    arr = np.asarray(img, dtype=np.float32)
    n = np.random.default_rng(99 if is_male else 100).normal(0, 2.8, size=(S, S, 1))
    img = Image.fromarray(np.clip(arr + n, 0, 255).astype(np.uint8), "RGB")

    norm = height_to_normal(hgt.filter(ImageFilter.GaussianBlur(1.5)), strength=1.2)
    img.save(os.path.join(TEX_DIR, f"{prefix}_albedo.png"))
    norm.save(os.path.join(TEX_DIR, f"{prefix}_normal.png"))


if __name__ == "__main__":
    gen_skin()
    gen_face_texture("face_male", is_male=True)
    gen_face_texture("face_female", is_male=False)
    # Deeper, richer realistic fabric tones
    gen_fabric("suit_navy", (26, 36, 56), weave_step=4, noise_std=5.0, strength=2.4, seed=11, fold_amp=12.0)
    gen_fabric("shirt_white", (224, 228, 234), weave_step=3, noise_std=3.0, strength=1.4, seed=12, fold_amp=8.0)
    gen_fabric("tie_red", (138, 24, 30), weave_step=5, noise_std=3.5, strength=2.0, seed=13, fold_amp=8.0)
    gen_fabric("knit_camel", (176, 134, 94), weave_step=7, noise_std=7.0, strength=3.4, seed=14, fold_amp=15.0)
    gen_fabric("skirt_olive", (66, 84, 64), weave_step=5, noise_std=5.5, strength=2.5, seed=15, fold_amp=16.0)
    gen_fabric("hoodie_green", (42, 72, 60), weave_step=6, noise_std=6.5, strength=2.8, seed=16, fold_amp=16.0)
    gen_fabric("denim_indigo", (34, 50, 82), weave_step=4, noise_std=8.5, strength=3.0, seed=17, fold_amp=14.0)
    gen_fabric("coat_trench", (166, 130, 92), weave_step=4, noise_std=5.0, strength=2.5, seed=18, fold_amp=14.0)
    gen_fabric("trouser_charcoal", (38, 42, 48), weave_step=4, noise_std=5.0, strength=2.2, seed=19, fold_amp=12.0)
    gen_fabric("leather_dark", (34, 24, 18), weave_step=7, noise_std=8.5, strength=2.8, seed=20, fold_amp=8.0)
    gen_fabric("leather_brown", (96, 56, 32), weave_step=7, noise_std=8.0, strength=2.8, seed=21, fold_amp=8.0)
    gen_fabric("canvas_cream", (204, 192, 170), weave_step=6, noise_std=6.5, strength=2.8, seed=22, fold_amp=12.0)
    gen_hair("hair_black", (22, 20, 24), seed=31)
    gen_hair("hair_brown", (56, 36, 26), seed=32)
    print("GENERATED_REALISTIC_FACES_AND_FABRICS_OK")
