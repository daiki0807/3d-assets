#!/usr/bin/env python3
"""
Generates 512x512 PBR textures (Albedo + Normal) for 4 Japanese civilian 3D assets:
- Natural skin & gentle stylized face texture
- Suit wool weave, knit cardigan, denim, trench coat gabardine, leather, hair strands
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


def gen_fabric(prefix, base_rgb, weave_step=4, noise_std=6.0, strength=2.2, seed=1):
    """Generates woven fabric / wool / denim / knit / leather albedo + normal map."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S]
    warp = np.sin(xx * (math.tau / weave_step)) * 0.5 + 0.5
    weft = np.sin(yy * (math.tau / weave_step)) * 0.5 + 0.5
    weave = (warp * 0.55 + weft * 0.45)

    rng = np.random.default_rng(seed)
    grain = rng.normal(0.0, noise_std, size=(S, S))

    r = np.clip(base_rgb[0] + (weave - 0.5) * 18.0 + grain, 0, 255)
    g = np.clip(base_rgb[1] + (weave - 0.5) * 18.0 + grain, 0, 255)
    b = np.clip(base_rgb[2] + (weave - 0.5) * 18.0 + grain, 0, 255)
    col = Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB")

    h_arr = np.clip(128.0 + (weave - 0.5) * 95.0 + grain * 2.0, 0, 255).astype(np.uint8)
    norm = height_to_normal(Image.fromarray(h_arr, "L").filter(ImageFilter.GaussianBlur(0.6)), strength=strength)
    col.save(os.path.join(TEX_DIR, f"{prefix}_albedo.png"))
    norm.save(os.path.join(TEX_DIR, f"{prefix}_normal.png"))


def gen_hair(prefix, base_rgb, seed=10):
    """Generates fine vertical hair strand albedo + normal map."""
    S = 512
    col = Image.new("RGB", (S, S), base_rgb)
    hgt = Image.new("L", (S, S), 128)
    cd = ImageDraw.Draw(col, "RGBA")
    hd = ImageDraw.Draw(hgt)
    rng = random.Random(seed)

    for _ in range(900):
        x = rng.randint(0, S - 1)
        bright = rng.random() > 0.45
        d = rng.randint(10, 26) if bright else -rng.randint(10, 22)
        c = tuple(max(0, min(255, ch + d)) for ch in base_rgb) + (150,)
        cd.line([(x, 0), (x + rng.randint(-6, 6), S)], fill=c, width=rng.randint(1, 3))
        hd.line([(x, 0), (x + rng.randint(-6, 6), S)], fill=185 if bright else 75, width=2)

    norm = height_to_normal(hgt.filter(ImageFilter.GaussianBlur(0.8)), strength=2.6)
    col.save(os.path.join(TEX_DIR, f"{prefix}_albedo.png"))
    norm.save(os.path.join(TEX_DIR, f"{prefix}_normal.png"))


def gen_skin():
    """Generates warm natural skin tone with subtle pores & gentle cheek warmth."""
    S = 512
    rng = np.random.default_rng(77)
    base = np.array([236.0, 198.0, 174.0])
    noise = rng.normal(0.0, 3.5, size=(S, S, 1))
    arr = np.clip(base + noise, 0, 255).astype(np.uint8)
    Image.fromarray(arr, "RGB").save(os.path.join(TEX_DIR, "skin_albedo.png"))

    h_arr = np.clip(128.0 + rng.normal(0.0, 14.0, size=(S, S)), 0, 255).astype(np.uint8)
    height_to_normal(Image.fromarray(h_arr, "L").filter(ImageFilter.GaussianBlur(0.8)), strength=0.8).save(
        os.path.join(TEX_DIR, "skin_normal.png")
    )


if __name__ == "__main__":
    gen_skin()
    gen_fabric("suit_navy", (34, 44, 66), weave_step=4, noise_std=4.5, strength=2.0, seed=11)
    gen_fabric("shirt_white", (236, 239, 244), weave_step=3, noise_std=2.5, strength=1.2, seed=12)
    gen_fabric("tie_red", (152, 32, 38), weave_step=5, noise_std=3.0, strength=1.8, seed=13)
    gen_fabric("knit_camel", (196, 158, 118), weave_step=8, noise_std=6.5, strength=3.0, seed=14)
    gen_fabric("skirt_olive", (84, 102, 82), weave_step=5, noise_std=5.0, strength=2.2, seed=15)
    gen_fabric("hoodie_green", (54, 86, 74), weave_step=6, noise_std=6.0, strength=2.4, seed=16)
    gen_fabric("denim_indigo", (42, 60, 92), weave_step=4, noise_std=7.5, strength=2.6, seed=17)
    gen_fabric("coat_trench", (186, 152, 112), weave_step=4, noise_std=4.5, strength=2.1, seed=18)
    gen_fabric("trouser_charcoal", (48, 52, 58), weave_step=4, noise_std=4.5, strength=1.9, seed=19)
    gen_fabric("leather_dark", (42, 30, 24), weave_step=7, noise_std=8.5, strength=2.5, seed=20)
    gen_fabric("leather_brown", (112, 68, 42), weave_step=7, noise_std=8.0, strength=2.4, seed=21)
    gen_fabric("canvas_cream", (224, 214, 194), weave_step=6, noise_std=6.0, strength=2.6, seed=22)
    gen_hair("hair_black", (30, 28, 32), seed=31)
    gen_hair("hair_brown", (68, 46, 34), seed=32)
    print("GENERATED_ALL_PEOPLE_PBR_TEXTURES_OK")
