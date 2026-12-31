#!/usr/bin/env python3
"""
Generates high-resolution (512x512) architectural PBR textures (Albedo, Normal, Roughness, Emissive)
for all 11 Japanese city 3D assets in Blender 4.0 & glTF 2.0 (.glb).
"""
import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def get_font(size):
    for path in (
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def height_to_normal(height_img, strength=3.0):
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


def add_grain_and_streaks(img, seed=1, grain_std=7.0, streak_count=55):
    rng = np.random.default_rng(seed)
    arr = np.asarray(img, dtype=np.float32)
    noise = rng.normal(0.0, grain_std, size=arr.shape[:2])[..., None]
    arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
    out = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(out, "RGBA")
    w, h = out.size
    py_rng = random.Random(seed + 99)
    for _ in range(streak_count):
        x = py_rng.randint(0, w - 1)
        y = py_rng.randint(0, h // 2)
        ln = py_rng.randint(35, int(h * 0.6))
        rw = py_rng.randint(2, 6)
        for dy in range(0, ln, 4):
            alpha = int(26 * (1.0 - dy / ln))
            draw.rectangle((x, y + dy, x + rw, y + dy + 4), fill=(18, 20, 24, alpha))
    return out


def gen_office_curtainwall():
    """1. Modern Japanese glass curtain-wall office facade (Albedo + Roughness + Normal + Emissive)."""
    S = 512
    c_img = Image.new("RGB", (S, S), (52, 60, 72))
    r_img = Image.new("L", (S, S), 145)
    h_img = Image.new("L", (S, S), 225)
    e_img = Image.new("RGB", (S, S), (0, 0, 0))

    cd = ImageDraw.Draw(c_img, "RGBA")
    rd = ImageDraw.Draw(r_img)
    hd = ImageDraw.Draw(h_img)
    ed = ImageDraw.Draw(e_img)
    rng = random.Random(101)

    cols, rows = 4, 4
    cw, ch = S // cols, S // rows

    for r in range(rows):
        sy = r * ch
        sp_h = int(ch * 0.25)
        # Spandrel concrete/aluminum panel band
        cd.rectangle((0, sy, S, sy + sp_h), fill=(44, 52, 64, 255))
        cd.rectangle((0, sy + sp_h - 4, S, sy + sp_h), fill=(18, 22, 28, 220))
        rd.rectangle((0, sy, S, sy + sp_h), fill=195)
        hd.rectangle((0, sy, S, sy + sp_h), fill=250)

        for c in range(cols):
            gx = c * cw + 6
            gy = sy + sp_h + 4
            gw = cw - 12
            gh = ch - sp_h - 8

            lit = rng.random() > 0.42
            # Deep reflective architectural glass with interior depth
            for dy in range(gh):
                t = dy / max(1, gh - 1)
                if lit:
                    rc = int(68 + (1 - t) * 38)
                    gc = int(96 + (1 - t) * 42)
                    bc = int(120 + (1 - t) * 44)
                else:
                    rc = int(28 + (1 - t) * 26)
                    gc = int(44 + (1 - t) * 34)
                    bc = int(64 + (1 - t) * 42)
                cd.line([(gx, gy + dy), (gx + gw, gy + dy)], fill=(rc, gc, bc, 255))

            # Subtle interior blinds & ceiling light strip
            blind_h = int(gh * rng.uniform(0.15, 0.42))
            cd.rectangle((gx, gy, gx + gw, gy + blind_h), fill=(220, 232, 245, 34 if lit else 18))
            # Top recess AO shadow under spandrel
            for ao_y in range(10):
                cd.line([(gx, gy + ao_y), (gx + gw, gy + ao_y)], fill=(0, 0, 0, int(115 * (1 - ao_y / 10))))

            # Ultra-glossy glass in roughness map (~0.07) & recessed in heightmap
            rd.rectangle((gx, gy, gx + gw, gy + gh), fill=18)
            hd.rectangle((gx, gy, gx + gw, gy + gh), fill=42)

            if lit:
                warm = rng.random() > 0.32
                ec = (255, 224, 174) if warm else (206, 234, 255)
                ed.rectangle((gx + 3, gy + 3, gx + gw - 3, gy + gh - 3), fill=ec)

    c_img = add_grain_and_streaks(c_img, seed=11, grain_std=3.5, streak_count=28)
    n_img = height_to_normal(h_img.filter(ImageFilter.GaussianBlur(0.8)), strength=3.4)
    c_img.save(os.path.join(TEX_DIR, "office_albedo.png"))
    r_img.save(os.path.join(TEX_DIR, "office_roughness.png"))
    n_img.save(os.path.join(TEX_DIR, "office_normal.png"))
    e_img.save(os.path.join(TEX_DIR, "office_emissive.png"))


def gen_commercial_facade():
    """2. Weathered Japanese downtown ceramic-tiled zakkyo building facade."""
    S = 512
    c_img = Image.new("RGB", (S, S), (124, 112, 98))
    r_img = Image.new("L", (S, S), 228)
    h_img = Image.new("L", (S, S), 115)
    e_img = Image.new("RGB", (S, S), (0, 0, 0))

    cd = ImageDraw.Draw(c_img, "RGBA")
    rd = ImageDraw.Draw(r_img)
    hd = ImageDraw.Draw(h_img)
    ed = ImageDraw.Draw(e_img)
    rng = random.Random(202)

    tw, th = 32, 16
    for y in range(0, S, th):
        off = ((y // th) % 2) * (tw // 2)
        for x in range(-tw, S + tw, tw):
            d = rng.randint(-12, 12)
            col = (196 + d, 179 + d, 156 + d)
            cd.rectangle((x + off + 1, y + 1, x + off + tw - 2, y + th - 2), fill=col)
            rd.rectangle((x + off + 1, y + 1, x + off + tw - 2, y + th - 2), fill=150)
            hd.rectangle((x + off + 1, y + 1, x + off + tw - 2, y + th - 2), fill=220)

    c_img = add_grain_and_streaks(c_img, seed=22, grain_std=5.5, streak_count=55)
    cd = ImageDraw.Draw(c_img, "RGBA")

    cols, rows = 3, 3
    cw, ch = S // cols, S // rows
    for r in range(rows):
        for c in range(cols):
            wx = c * cw + 20
            wy = r * ch + 28
            ww = cw - 40
            wh = ch - 56

            # Rain grime streaks dripping below window sill
            for dy in range(28):
                cd.rectangle((wx - 2, wy + wh + 6 + dy, wx + ww + 2, wy + wh + 7 + dy), fill=(26, 22, 18, int(68 * (1 - dy / 28))))

            # Dark aluminum outer frame
            cd.rectangle((wx - 6, wy - 6, wx + ww + 6, wy + wh + 6), fill=(36, 40, 48, 255))
            rd.rectangle((wx - 6, wy - 6, wx + ww + 6, wy + wh + 6), fill=95)
            hd.rectangle((wx - 6, wy - 6, wx + ww + 6, wy + wh + 6), fill=252)

            lit = rng.random() > 0.36
            cd.rectangle((wx, wy, wx + ww, wy + wh), fill=(92, 114, 134, 255) if lit else (34, 46, 58, 255))
            cd.rectangle((wx, wy, wx + ww, wy + 8), fill=(0, 0, 0, 110))
            rd.rectangle((wx, wy, wx + ww, wy + wh), fill=22)
            hd.rectangle((wx, wy, wx + ww, wy + wh), fill=32)

            # Center sash divider
            cd.rectangle((wx + ww // 2 - 2, wy, wx + ww // 2 + 2, wy + wh), fill=(36, 40, 48, 255))
            hd.rectangle((wx + ww // 2 - 2, wy, wx + ww // 2 + 2, wy + wh), fill=185)

            if lit:
                ec = (255, 222, 166) if rng.random() > 0.4 else (206, 234, 255)
                ed.rectangle((wx + 3, wy + 3, wx + ww // 2 - 4, wy + wh - 3), fill=ec)
                ed.rectangle((wx + ww // 2 + 4, wy + 3, wx + ww - 3, wy + wh - 3), fill=ec)

    n_img = height_to_normal(h_img.filter(ImageFilter.GaussianBlur(0.8)), strength=3.2)
    c_img.save(os.path.join(TEX_DIR, "commercial_albedo.png"))
    r_img.save(os.path.join(TEX_DIR, "commercial_roughness.png"))
    n_img.save(os.path.join(TEX_DIR, "commercial_normal.png"))
    e_img.save(os.path.join(TEX_DIR, "commercial_emissive.png"))


def gen_tiled_material(prefix, base_rgb, grout_rgb, tw, th, seed, rough_val=190, tie_holes=False, strength=2.6):
    """Generates architectural concrete (uchippanashi), mansion ceramic tile, dark granite stone, or cedar planks."""
    S = 512
    c_img = Image.new("RGB", (S, S), grout_rgb)
    r_img = Image.new("L", (S, S), min(255, rough_val + 45))
    h_img = Image.new("L", (S, S), 105)
    cd = ImageDraw.Draw(c_img)
    rd = ImageDraw.Draw(r_img)
    hd = ImageDraw.Draw(h_img)
    rng = random.Random(seed)

    for y in range(0, S, th):
        off = 0 if tie_holes else ((y // th) % 2) * (tw // 2)
        for x in range(-tw, S + tw, tw):
            d = rng.randint(-10, 10)
            col = tuple(max(0, min(255, c + d)) for c in base_rgb)
            cd.rectangle((x + off + 1, y + 1, x + off + tw - 2, y + th - 2), fill=col)
            rd.rectangle((x + off + 1, y + 1, x + off + tw - 2, y + th - 2), fill=max(30, min(250, rough_val + d)))
            hd.rectangle((x + off + 1, y + 1, x + off + tw - 2, y + th - 2), fill=220 + d)
            if tie_holes:
                # Japanese uchippanashi concrete formwork tie holes (Pコン跡)
                for hx_f in (0.25, 0.75):
                    for hy_f in (0.3, 0.7):
                        hx = int(x + tw * hx_f)
                        hy = int(y + th * hy_f)
                        cd.ellipse((hx - 3, hy - 3, hx + 3, hy + 3), fill=(115, 118, 124))
                        hd.ellipse((hx - 3, hy - 3, hx + 3, hy + 3), fill=45)

    c_img = add_grain_and_streaks(c_img, seed=seed + 50, grain_std=6.5, streak_count=35)
    n_img = height_to_normal(h_img.filter(ImageFilter.GaussianBlur(0.8)), strength=strength)
    c_img.save(os.path.join(TEX_DIR, f"{prefix}_albedo.png"))
    r_img.save(os.path.join(TEX_DIR, f"{prefix}_roughness.png"))
    n_img.save(os.path.join(TEX_DIR, f"{prefix}_normal.png"))


def gen_kawara_roof():
    """Corrugated Japanese dark ceramic kawara roof tiles."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    wave = 0.5 + 0.5 * np.sin((xx / 32.0) * math.tau)
    course = (yy % 48.0) / 48.0
    lap = np.where(course < 0.14, 0.52, 0.84 + course * 0.16)

    h_arr = np.clip((wave * 185.0 * lap + 45.0), 0, 255).astype(np.uint8)
    c_r = np.clip((36.0 + wave * 28.0) * lap, 0, 255).astype(np.uint8)
    c_g = np.clip((40.0 + wave * 30.0) * lap, 0, 255).astype(np.uint8)
    c_b = np.clip((48.0 + wave * 34.0) * lap, 0, 255).astype(np.uint8)
    r_arr = np.clip(115.0 - wave * 35.0, 45, 200).astype(np.uint8)

    c_img = add_grain_and_streaks(Image.fromarray(np.stack([c_r, c_g, c_b], axis=-1), "RGB"), seed=404, grain_std=4.0, streak_count=20)
    n_img = height_to_normal(Image.fromarray(h_arr, "L").filter(ImageFilter.GaussianBlur(0.8)), strength=4.2)
    c_img.save(os.path.join(TEX_DIR, "kawara_albedo.png"))
    Image.fromarray(r_arr, "L").save(os.path.join(TEX_DIR, "kawara_roughness.png"))
    n_img.save(os.path.join(TEX_DIR, "kawara_normal.png"))


def gen_asphalt():
    """Granular dark weathered street asphalt."""
    S = 512
    rng = np.random.default_rng(707)
    base = rng.normal(46.0, 12.0, size=(S, S)).clip(22, 86)
    c_arr = np.stack([base, base + 2, base + 5], axis=-1).clip(0, 255).astype(np.uint8)
    h_arr = rng.integers(60, 205, size=(S, S), dtype=np.uint8)
    Image.fromarray(c_arr, "RGB").save(os.path.join(TEX_DIR, "asphalt_albedo.png"))
    height_to_normal(Image.fromarray(h_arr, "L").filter(ImageFilter.GaussianBlur(0.6)), strength=2.2).save(os.path.join(TEX_DIR, "asphalt_normal.png"))


def gen_signboards():
    """Crisp Japanese street signage & vending machine front textures."""
    # 1. Konbini fascia
    img = Image.new("RGB", (512, 128), (246, 248, 252))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 12, 512, 38), fill=(14, 159, 118))
    d.rectangle((0, 44, 512, 58), fill=(232, 93, 36))
    d.rectangle((0, 94, 512, 116), fill=(27, 109, 193))
    d.text((256, 76), "24H CITY MART", fill=(28, 36, 48), font=get_font(28), anchor="mm")
    img.save(os.path.join(TEX_DIR, "konbini_sign.png"))

    # 2. Koban sign
    img = Image.new("RGB", (512, 128), (24, 43, 73))
    d = ImageDraw.Draw(img)
    d.rectangle((8, 8, 504, 120), outline=(229, 190, 88), width=6)
    d.text((256, 64), "KOBAN", fill=(255, 255, 255), font=get_font(54), anchor="mm")
    img.save(os.path.join(TEX_DIR, "koban_sign.png"))

    # 3. Ramen sign
    img = Image.new("RGB", (512, 160), (245, 234, 214))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, 502, 150), outline=(145, 34, 28), width=10)
    d.text((256, 80), "RAMEN", fill=(32, 24, 22), font=get_font(62), anchor="mm")
    img.save(os.path.join(TEX_DIR, "ramen_sign.png"))

    # 4. Parking P sign
    img = Image.new("RGB", (256, 256), (20, 88, 168))
    d = ImageDraw.Draw(img)
    d.rectangle((14, 14, 242, 242), outline=(255, 255, 255), width=12)
    d.text((128, 112), "P", fill=(255, 255, 255), font=get_font(132), anchor="mm")
    d.text((128, 206), "24H OPEN", fill=(253, 224, 71), font=get_font(28), anchor="mm")
    img.save(os.path.join(TEX_DIR, "parking_sign.png"))

    # 5. Red & Blue vertical side signs
    for name, bg, acc, txt in [
        ("sign_red.png", (184, 36, 36), (255, 212, 59), ["C", "A", "F", "E"]),
        ("sign_blue.png", (22, 90, 156), (116, 192, 252), ["B", "L", "D", "G"]),
    ]:
        img = Image.new("RGB", (128, 512), bg)
        d = ImageDraw.Draw(img)
        d.rectangle((8, 8, 120, 504), outline=acc, width=8)
        fnt = get_font(54)
        for i, ch in enumerate(txt):
            d.text((64, 96 + i * 105), ch, fill=(255, 255, 255), font=fnt, anchor="mm")
        img.save(os.path.join(TEX_DIR, name))

    # 6. Vending machine front
    img = Image.new("RGB", (256, 512), (201, 42, 42))
    d = ImageDraw.Draw(img)
    d.rectangle((16, 24, 240, 274), fill=(234, 246, 255))
    cols = [(43, 138, 62), (25, 113, 194), (232, 89, 12), (245, 159, 0), (201, 42, 42), (103, 65, 217), (12, 166, 120)]
    for row in range(3):
        y = 42 + row * 78
        d.rectangle((20, y + 54, 236, y + 62), fill=(203, 213, 225))
        for col_i in range(7):
            d.rectangle((26 + col_i * 30, y + 6, 46 + col_i * 30, y + 52), fill=cols[(row * 3 + col_i) % len(cols)])
            d.rectangle((28 + col_i * 30, y + 10, 33 + col_i * 30, y + 46), fill=(255, 255, 255))
    d.rectangle((16, 290, 240, 342), fill=(30, 41, 59))
    d.rectangle((28, 304, 84, 328), fill=(56, 189, 248))
    d.rectangle((24, 376, 232, 450), fill=(15, 23, 42))
    img.save(os.path.join(TEX_DIR, "vending_front.png"))

    # 7. Bus stop sign
    img = Image.new("RGB", (256, 256), (248, 250, 252))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 256, 94), fill=(29, 78, 216))
    d.text((128, 48), "BUS", fill=(255, 255, 255), font=get_font(44), anchor="mm")
    d.text((128, 152), "STATION", fill=(15, 23, 42), font=get_font(34), anchor="mm")
    d.text((128, 206), "STOP 1", fill=(100, 116, 139), font=get_font(26), anchor="mm")
    img.save(os.path.join(TEX_DIR, "bus_sign.png"))

    # 8. Hazard stripe
    img = Image.new("RGB", (256, 64), (234, 179, 8))
    d = ImageDraw.Draw(img)
    for x in range(-64, 320, 48):
        d.polygon([(x, 64), (x + 24, 64), (x + 48, 0), (x + 24, 0)], fill=(24, 24, 27))
    img.save(os.path.join(TEX_DIR, "hazard_stripe.png"))


if __name__ == "__main__":
    gen_office_curtainwall()
    gen_commercial_facade()
    gen_tiled_material("concrete", (180, 184, 190), (118, 122, 128), 128, 64, seed=301, rough_val=215, tie_holes=True, strength=2.4)
    gen_tiled_material("stone", (62, 68, 76), (32, 36, 42), 64, 32, seed=302, rough_val=135, strength=2.8)
    gen_tiled_material("mansion", (222, 210, 194), (156, 144, 130), 32, 16, seed=303, rough_val=182, strength=2.8)
    gen_tiled_material("cedar", (134, 86, 52), (72, 44, 26), 24, 256, seed=304, rough_val=192, strength=3.0)
    gen_kawara_roof()
    gen_asphalt()
    gen_signboards()
    print("GENERATED_ALL_CITY_PBR_TEXTURES_OK")
