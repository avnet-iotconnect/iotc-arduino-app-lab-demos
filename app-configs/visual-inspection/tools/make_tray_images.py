#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (C) 2026 Avnet
"""Renders synthetic top-down pictures of a procedure-kit tray for the visual inspection example.

The pictures are drawings, not photographs. They exist so the example can be trained and run without a real
tray and camera: every good tray shows the same parts in the same nests with the small differences a real
station would have (the tray is put down a few millimetres off, the parts sit slightly differently, the light
and the sensor noise change), and every defective tray has one defect.

    python make_tray_images.py --out tray-pictures

writes three folders:

    training/   good trays only, named "no anomaly.<id>.jpg"          -> Edge Impulse training set
    testing/    good trays and defects, "no anomaly.*" / "anomaly.*"  -> Edge Impulse test set
    samples/    a few good and defective trays, not in either set     -> the app's assets/samples/tray folder

Edge Impulse takes the label from the file name up to the first dot. The same --seed always gives the same
pictures. Needs only Pillow (pip install pillow).
"""

from __future__ import annotations

import argparse
import math
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

SIZE = 1024  # side of the finished picture, in pixels
SS = 2  # everything is drawn at twice the size and scaled down, for smooth edges

# Nests of the tray (x0, y0, x1, y1, corner radius) and where each part sits, in finished-picture pixels
POCKETS = {
    "syringe": (112, 112, 912, 300, 40),
    "caps": (112, 340, 340, 912, 40),
    "vial": (380, 340, 912, 570, 40),
    "pad": (380, 610, 640, 912, 36),
    "clamp": (680, 610, 912, 912, 36),
}
HOME = {
    "syringe": (512, 206),
    "cap1": (226, 480),
    "cap2": (226, 760),
    "vial": (646, 455),
    "pad": (510, 761),
    "clamp": (796, 761),
}
ORANGE = (236, 124, 38)
BLUE = (46, 112, 204)

DEFECTS = [
    "missing-cap",
    "missing-syringe",
    "missing-vial",
    "missing-pad",
    "missing-clamp",
    "wrong-colour-cap",
    "syringe-reversed",
    "vial-unseated",
    "cap-misplaced",
    "extra-cap",
    "foreign-thread",
    "foreign-debris",
    "stain",
]


def s(value: float) -> int:
    """Finished-picture pixels to drawing pixels."""
    return int(round(value * SS))


def font(size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.load_default(size=s(size))  # Pillow's built-in font: the same on every machine


def layer(width: float, height: float) -> Image.Image:
    return Image.new("RGBA", (s(width), s(height)), (0, 0, 0, 0))


def clip_to(overlay: Image.Image, sprite: Image.Image) -> Image.Image:
    """Keeps an overlay only where the sprite is solid."""
    overlay.putalpha(ImageChops.multiply(overlay.getchannel("A"), sprite.getchannel("A")))
    return Image.alpha_composite(sprite, overlay)


def gloss(sprite: Image.Image, box: tuple[float, float, float, float], light: int = 120, dark: int = 70) -> Image.Image:
    """Shades a lying cylinder: a highlight along the top, a shadow along the bottom."""
    x0, y0, x1, y1 = box
    height = y1 - y0
    overlay = Image.new("RGBA", sprite.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rounded_rectangle(
        [s(x0 + height * 0.12), s(y0 + height * 0.14), s(x1 - height * 0.12), s(y0 + height * 0.30)],
        radius=s(height * 0.08),
        fill=(255, 255, 255, light),
    )
    draw.rectangle([s(x0), s(y0 + height * 0.74), s(x1), s(y1)], fill=(0, 0, 0, dark))
    overlay = overlay.filter(ImageFilter.GaussianBlur(s(height * 0.07)))
    return clip_to(overlay, sprite)


# ---- Parts: each returns a sprite drawn lying flat, seen from above ----

def syringe_sprite() -> Image.Image:
    """A 10 mL syringe, tip to the left, plunger pushed in."""
    w, h = 640, 150
    sprite = layer(w, h)
    d = ImageDraw.Draw(sprite)
    cy = h / 2
    # luer tip and collar
    d.rounded_rectangle([s(6), s(cy - 9), s(52), s(cy + 9)], radius=s(4), fill=(232, 238, 245, 255), outline=(150, 162, 180, 255), width=s(1.5))
    d.rounded_rectangle([s(40), s(cy - 20), s(66), s(cy + 20)], radius=s(5), fill=(226, 233, 242, 255), outline=(150, 162, 180, 255), width=s(1.5))
    # plunger rod behind the barrel, with thumb rest
    d.rectangle([s(430), s(cy - 13), s(598), s(cy + 13)], fill=(246, 247, 249, 255), outline=(168, 176, 190, 255), width=s(1.5))
    for x in range(446, 596, 16):
        d.line([s(x), s(cy - 12), s(x), s(cy + 12)], fill=(196, 202, 212, 255), width=s(1.5))
    d.rounded_rectangle([s(596), s(cy - 46), s(612), s(cy + 46)], radius=s(6), fill=(240, 242, 246, 255), outline=(150, 160, 176, 255), width=s(1.5))
    # barrel
    barrel = (62, cy - 40, 424, cy + 40)
    d.rounded_rectangle([s(barrel[0]), s(barrel[1]), s(barrel[2]), s(barrel[3])], radius=s(10), fill=(233, 240, 248, 255), outline=(138, 152, 172, 255), width=s(2))
    # plunger rod and rubber stopper seen through the barrel
    d.rectangle([s(112), s(cy - 12), s(422), s(cy + 12)], fill=(247, 248, 250, 255))
    d.rounded_rectangle([s(74), s(cy - 35), s(112), s(cy + 35)], radius=s(5), fill=(58, 62, 70, 255))
    d.line([s(86), s(cy - 34), s(86), s(cy + 34)], fill=(92, 97, 106, 255), width=s(2))
    d.line([s(100), s(cy - 34), s(100), s(cy + 34)], fill=(92, 97, 106, 255), width=s(2))
    # graduation
    small = font(13)
    for i in range(0, 21):
        x = 126 + i * 13.5
        d.line([s(x), s(cy - 38), s(x), s(cy - (22 if i % 4 == 0 else 30))], fill=(60, 70, 90, 255), width=s(1.6))
        if i % 4 == 0 and i > 0:
            d.text((s(x), s(cy - 12)), str(i // 2), font=small, fill=(60, 70, 90, 255), anchor="mm")
    d.text((s(408), s(cy + 22)), "mL", font=small, fill=(60, 70, 90, 255), anchor="rm")
    # finger flange
    d.rounded_rectangle([s(420), s(cy - 66), s(436), s(cy + 66)], radius=s(7), fill=(228, 235, 244, 255), outline=(138, 152, 172, 255), width=s(2))
    return gloss(sprite, barrel, light=150, dark=46)


def cap_sprite(colour: tuple[int, int, int]) -> Image.Image:
    """A ribbed luer cap standing upright, so it shows as a disc."""
    size, radius = 136, 60
    sprite = layer(size, size)
    d = ImageDraw.Draw(sprite)
    c = size / 2
    dark = tuple(int(v * 0.62) for v in colour)
    light = tuple(min(255, int(v * 1.18 + 26)) for v in colour)
    d.ellipse([s(c - radius), s(c - radius), s(c + radius), s(c + radius)], fill=(*colour, 255), outline=(*dark, 255), width=s(3))
    for i in range(24):
        a = math.radians(i * 15)
        d.line(
            [s(c + math.cos(a) * (radius - 15)), s(c + math.sin(a) * (radius - 15)), s(c + math.cos(a) * (radius - 3)), s(c + math.sin(a) * (radius - 3))],
            fill=(*dark, 255),
            width=s(2.5),
        )
    d.ellipse([s(c - 40), s(c - 40), s(c + 40), s(c + 40)], fill=(*light, 255), outline=(*dark, 255), width=s(2))
    d.ellipse([s(c - 17), s(c - 17), s(c + 17), s(c + 17)], fill=(*dark, 255))
    d.ellipse([s(c - 11), s(c - 11), s(c + 11), s(c + 11)], fill=(250, 244, 236, 255))
    overlay = Image.new("RGBA", sprite.size, (0, 0, 0, 0))
    ImageDraw.Draw(overlay).ellipse([s(c - 46), s(c - 50), s(c + 6), s(c - 14)], fill=(255, 255, 255, 105))
    overlay = overlay.filter(ImageFilter.GaussianBlur(s(7)))
    return clip_to(overlay, sprite)


def vial_sprite(label_shift: float = 0.0) -> Image.Image:
    """A glass vial lying on its side, flip-off cap to the left. label_shift rolls the label around the body."""
    w, h = 380, 140
    sprite = layer(w, h)
    d = ImageDraw.Draw(sprite)
    cy = h / 2
    # flip-off cap, aluminium crimp, neck
    d.rounded_rectangle([s(8), s(cy - 42), s(34), s(cy + 42)], radius=s(6), fill=(52, 104, 190, 255), outline=(28, 62, 128, 255), width=s(2))
    d.rectangle([s(34), s(cy - 37), s(62), s(cy + 37)], fill=(198, 203, 210, 255), outline=(128, 134, 144, 255), width=s(2))
    d.line([s(48), s(cy - 36), s(48), s(cy + 36)], fill=(150, 156, 166, 255), width=s(1.5))
    d.rectangle([s(62), s(cy - 27), s(80), s(cy + 27)], fill=(208, 226, 230, 255), outline=(118, 146, 156, 255), width=s(2))
    # shoulder and body with liquid
    body = (78, cy - 54, 368, cy + 54)
    d.rounded_rectangle([s(body[0]), s(body[1]), s(body[2]), s(body[3])], radius=s(22), fill=(206, 228, 232, 255), outline=(108, 140, 152, 255), width=s(2.5))
    d.rounded_rectangle([s(84), s(cy - 4), s(362), s(cy + 49)], radius=s(16), fill=(186, 214, 222, 255))
    # label
    x0, x1 = 138, 336
    y0, y1 = cy - 54 + 3, cy + 54 - 3
    d.rectangle([s(x0), s(y0), s(x1), s(y1)], fill=(250, 250, 248, 255))
    band_y = cy - 34 + label_shift
    d.rectangle([s(x0), s(max(y0, band_y)), s(x1), s(min(y1, band_y + 26))], fill=(22, 132, 140, 255))
    d.text((s(x0 + 12), s(band_y + 13)), "SODIUM CHLORIDE 0.9%", font=font(13), fill=(255, 255, 255, 255), anchor="lm")
    d.text((s(x0 + 12), s(band_y + 46)), "10 mL", font=font(20), fill=(34, 40, 52, 255), anchor="lm")
    d.text((s(x1 - 12), s(band_y + 46)), "STERILE", font=font(13), fill=(34, 40, 52, 255), anchor="rm")
    for i in range(3):
        y = band_y + 66 + i * 9
        if y < y1 - 4:
            d.line([s(x0 + 12), s(y), s(x1 - 40 - i * 22), s(y)], fill=(150, 156, 166, 255), width=s(1.6))
    return gloss(sprite, body, light=165, dark=52)


def pad_sprite() -> Image.Image:
    """A foil sachet with an alcohol prep pad."""
    w = h = 196
    sprite = layer(w, h)
    d = ImageDraw.Draw(sprite)
    d.rounded_rectangle([s(3), s(3), s(w - 3), s(h - 3)], radius=s(5), fill=(246, 247, 249, 255), outline=(170, 176, 188, 255), width=s(2))
    for x in range(8, w - 6, 5):  # crimped seals top and bottom
        d.line([s(x), s(6), s(x), s(18)], fill=(206, 211, 220, 255), width=s(1.4))
        d.line([s(x), s(h - 18), s(x), s(h - 6)], fill=(206, 211, 220, 255), width=s(1.4))
    d.rectangle([s(3), s(30), s(w - 3), s(78)], fill=(38, 92, 176, 255))
    d.text((s(w / 2), s(46)), "ALCOHOL", font=font(19), fill=(255, 255, 255, 255), anchor="mm")
    d.text((s(w / 2), s(65)), "PREP PAD", font=font(15), fill=(255, 255, 255, 255), anchor="mm")
    d.text((s(w / 2), s(100)), "70% ISOPROPYL", font=font(13), fill=(44, 52, 68, 255), anchor="mm")
    d.text((s(w / 2), s(122)), "STERILE", font=font(17), fill=(190, 40, 48, 255), anchor="mm")
    for i, y in enumerate((142, 152, 162)):
        d.line([s(28 + i * 8), s(y), s(w - 28 - i * 8), s(y)], fill=(156, 162, 174, 255), width=s(1.6))
    overlay = Image.new("RGBA", sprite.size, (0, 0, 0, 0))
    ImageDraw.Draw(overlay).polygon([(s(20), s(h)), (s(90), s(0)), (s(132), s(0)), (s(62), s(h))], fill=(255, 255, 255, 60))
    overlay = overlay.filter(ImageFilter.GaussianBlur(s(9)))
    return clip_to(overlay, sprite)


def clamp_sprite() -> Image.Image:
    """A blue pinch clamp for tubing."""
    w, h = 140, 184
    sprite = layer(w, h)
    d = ImageDraw.Draw(sprite)
    dark = (24, 66, 138, 255)
    d.rounded_rectangle([s(6), s(6), s(w - 6), s(h - 6)], radius=s(22), fill=(*BLUE, 255), outline=dark, width=s(3))
    for y in range(22, 62, 8):  # thumb grip
        d.line([s(30), s(y), s(w - 30), s(y)], fill=dark, width=s(2.5))
    overlay = Image.new("RGBA", sprite.size, (0, 0, 0, 0))
    ImageDraw.Draw(overlay).rounded_rectangle([s(16), s(14), s(46), s(h - 30)], radius=s(12), fill=(255, 255, 255, 80))
    overlay = overlay.filter(ImageFilter.GaussianBlur(s(8)))
    sprite = clip_to(overlay, sprite)
    # the tubing slot is a hole: the tray shows through
    hole = Image.new("L", sprite.size, 0)
    hd = ImageDraw.Draw(hole)
    hd.ellipse([s(w / 2 - 23), s(76), s(w / 2 + 23), s(122)], fill=255)
    hd.rounded_rectangle([s(w / 2 - 8), s(112), s(w / 2 + 8), s(166)], radius=s(8), fill=255)
    sprite.putalpha(ImageChops.subtract(sprite.getchannel("A"), hole))
    edge = Image.new("RGBA", sprite.size, (0, 0, 0, 0))
    ed = ImageDraw.Draw(edge)
    ed.ellipse([s(w / 2 - 25), s(74), s(w / 2 + 25), s(124)], outline=dark, width=s(3))
    ed.rounded_rectangle([s(w / 2 - 10), s(110), s(w / 2 + 10), s(168)], radius=s(9), outline=dark, width=s(3))
    return clip_to(edge, sprite)


# ---- Scene ----

def place(scene: Image.Image, sprite: Image.Image, centre: tuple[float, float], angle: float, shadow: tuple[float, float] = (5, 7)) -> None:
    """Puts a part on the scene with a soft shadow under it."""
    rotated = sprite.rotate(angle, resample=Image.BICUBIC, expand=True)
    x = s(centre[0]) - rotated.width // 2
    y = s(centre[1]) - rotated.height // 2
    pad = s(24)
    alpha = Image.new("L", (rotated.width + 2 * pad, rotated.height + 2 * pad), 0)
    alpha.paste(rotated.getchannel("A"), (pad, pad))
    alpha = alpha.filter(ImageFilter.GaussianBlur(s(6))).point(lambda v: int(v * 0.36))
    dark = Image.new("RGBA", alpha.size, (20, 26, 40, 0))
    dark.putalpha(alpha)
    scene.alpha_composite(dark, (max(0, x - pad + s(shadow[0])), max(0, y - pad + s(shadow[1]))))
    scene.alpha_composite(rotated, (max(0, x), max(0, y)))


def inset(scene: Image.Image, mask: Image.Image) -> None:
    """Makes the masked area look pressed into the tray: shaded along its top-left edge, lit along the bottom-right."""
    for (dx, dy), colour, strength in (((7, 9), (30, 38, 54), 0.50), ((-5, -6), (255, 255, 255), 0.85)):
        band = ImageChops.subtract(mask, ImageChops.offset(mask, s(dx), s(dy)))
        band = band.filter(ImageFilter.GaussianBlur(s(5))).point(lambda v, k=strength: int(v * k))
        band = ImageChops.multiply(band, mask)
        shade = Image.new("RGBA", scene.size, (*colour, 0))
        shade.putalpha(band)
        scene.alpha_composite(shade)


def draw_tray() -> Image.Image:
    """The empty thermoformed tray on a transparent background."""
    tray = layer(SIZE, SIZE)
    d = ImageDraw.Draw(tray)
    d.rounded_rectangle([s(62), s(62), s(962), s(962)], radius=s(64), fill=(249, 250, 251, 255), outline=(176, 183, 194, 255), width=s(2.5))
    d.rounded_rectangle([s(84), s(84), s(940), s(940)], radius=s(50), fill=(238, 240, 243, 255), outline=(206, 211, 219, 255), width=s(2))
    pockets = Image.new("L", tray.size, 0)
    pd = ImageDraw.Draw(pockets)
    for x0, y0, x1, y1, radius in POCKETS.values():
        d.rounded_rectangle([s(x0), s(y0), s(x1), s(y1)], radius=s(radius), fill=(223, 227, 233, 255))
        pd.rounded_rectangle([s(x0), s(y0), s(x1), s(y1)], radius=s(radius), fill=255)
    inset(tray, pockets)
    return tray


def noise(rnd: random.Random, size: tuple[int, int], amount: float, cell: int = 1) -> Image.Image:
    """Grey-centred noise: colour grain, or with `cell` above 1 soft grey blotches."""
    w, h = max(2, size[0] // cell), max(2, size[1] // cell)
    if cell > 1:
        img = Image.frombytes("L", (w, h), rnd.randbytes(w * h)).resize(size, Image.BICUBIC).convert("RGB")
    else:
        img = Image.frombytes("RGB", (w, h), rnd.randbytes(w * h * 3))
    return Image.blend(Image.new("RGB", size, (128, 128, 128)), img, amount)


def add_noise(img: Image.Image, grain: Image.Image) -> Image.Image:
    return ImageChops.add(img, grain, scale=1.0, offset=-128)


def thread(scene: Image.Image, rnd: random.Random) -> None:
    """A dark thread lying across the tray."""
    x, y = rnd.uniform(240, 780), rnd.uniform(240, 780)
    heading = rnd.uniform(0, math.tau)
    points = []
    for _ in range(26):
        points.append((s(x), s(y)))
        heading += rnd.uniform(-0.55, 0.55)
        x += math.cos(heading) * 13
        y += math.sin(heading) * 13
    over = Image.new("RGBA", scene.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    od.line(points, fill=(38, 30, 34, 255), width=s(7), joint="curve")
    for px, py in (points[0], points[-1]):
        od.ellipse([px - s(3.5), py - s(3.5), px + s(3.5), py + s(3.5)], fill=(38, 30, 34, 255))
    scene.alpha_composite(over)


def debris(scene: Image.Image, rnd: random.Random) -> None:
    """A cluster of dark particles."""
    cx, cy = rnd.uniform(200, 820), rnd.uniform(200, 820)
    d = ImageDraw.Draw(scene)
    for _ in range(rnd.randint(9, 14)):
        x, y = cx + rnd.gauss(0, 34), cy + rnd.gauss(0, 34)
        r = rnd.uniform(5, 12)
        d.ellipse([s(x - r), s(y - r * rnd.uniform(0.6, 1.0)), s(x + r), s(y + r * rnd.uniform(0.6, 1.0))], fill=(46, 40, 40, 255))


def stain(scene: Image.Image, rnd: random.Random) -> None:
    """A brown stain, soaked into whatever it lies on."""
    cx, cy = rnd.uniform(220, 800), rnd.uniform(220, 800)
    blot = Image.new("L", scene.size, 0)
    bd = ImageDraw.Draw(blot)
    for _ in range(9):
        x, y = cx + rnd.gauss(0, 22), cy + rnd.gauss(0, 22)
        rx, ry = rnd.uniform(26, 52), rnd.uniform(22, 46)
        bd.ellipse([s(x - rx), s(y - ry), s(x + rx), s(y + ry)], fill=255)
    blot = blot.filter(ImageFilter.GaussianBlur(s(9))).point(lambda v: int(v * 0.74))
    blot = ImageChops.multiply(blot, scene.getchannel("A"))
    colour = Image.new("RGBA", scene.size, (128, 62, 26, 0))
    colour.putalpha(blot)
    scene.alpha_composite(colour)


def render(seed: int, defect: str | None = None) -> Image.Image:
    """One picture. `defect` is None for a good tray or one of DEFECTS."""
    rnd = random.Random(seed)
    jitter = lambda spread: rnd.uniform(-spread, spread)  # noqa: E731

    scene = draw_tray()

    cap_colours = [ORANGE, ORANGE]
    present = {name: True for name in HOME}
    pose = {
        "syringe": (HOME["syringe"][0] + jitter(8), HOME["syringe"][1] + jitter(6), jitter(1.5)),
        "cap1": (HOME["cap1"][0] + jitter(10), HOME["cap1"][1] + jitter(10), rnd.uniform(0, 360)),
        "cap2": (HOME["cap2"][0] + jitter(10), HOME["cap2"][1] + jitter(10), rnd.uniform(0, 360)),
        "vial": (HOME["vial"][0] + jitter(12), HOME["vial"][1] + jitter(8), jitter(2.5)),
        "pad": (HOME["pad"][0] + jitter(10), HOME["pad"][1] + jitter(10), jitter(7)),
        "clamp": (HOME["clamp"][0] + jitter(10), HOME["clamp"][1] + jitter(10), jitter(6)),
    }
    label_shift = jitter(12)
    extra_cap = None

    which_cap = rnd.choice(["cap1", "cap2"])
    if defect == "missing-cap":
        present[which_cap] = False
    elif defect in ("missing-syringe", "missing-vial", "missing-pad", "missing-clamp"):
        present[defect.split("-", 1)[1]] = False
    elif defect == "wrong-colour-cap":
        cap_colours[0 if which_cap == "cap1" else 1] = BLUE
    elif defect == "syringe-reversed":
        x, y, a = pose["syringe"]
        pose["syringe"] = (x, y, a + 180)
    elif defect == "vial-unseated":
        x, y, a = pose["vial"]
        pose["vial"] = (x + jitter(10), y + jitter(6), a + rnd.choice([-1, 1]) * rnd.uniform(16, 26))
    elif defect == "cap-misplaced":
        pose[which_cap] = (850 + jitter(4), 206 + jitter(8), rnd.uniform(0, 360))  # in the syringe nest
    elif defect == "extra-cap":
        extra_cap = (226 + jitter(8), 620 + jitter(6), rnd.uniform(0, 360))

    if present["syringe"]:
        place(scene, syringe_sprite(), pose["syringe"][:2], pose["syringe"][2])
    if present["vial"]:
        place(scene, vial_sprite(label_shift), pose["vial"][:2], pose["vial"][2])
    if present["pad"]:
        place(scene, pad_sprite(), pose["pad"][:2], pose["pad"][2], shadow=(3, 4))
    if present["clamp"]:
        place(scene, clamp_sprite(), pose["clamp"][:2], pose["clamp"][2])
    for name, colour in zip(("cap1", "cap2"), cap_colours):
        if present[name]:
            place(scene, cap_sprite(colour), pose[name][:2], pose[name][2])
    if extra_cap:
        place(scene, cap_sprite(ORANGE), extra_cap[:2], extra_cap[2])

    if defect == "foreign-thread":
        thread(scene, rnd)
    elif defect == "foreign-debris":
        debris(scene, rnd)
    elif defect == "stain":
        stain(scene, rnd)

    # The tray is never put down in exactly the same place
    angle, shift = jitter(0.7), (s(jitter(7)), s(jitter(7)))
    scene = scene.rotate(angle, resample=Image.BICUBIC, translate=shift)

    # Work surface, with the tray's shadow on it
    full = (s(SIZE), s(SIZE))
    table = add_noise(Image.new("RGB", full, (196, 201, 208)), noise(rnd, full, 0.07, cell=s(64)))
    shadow = ImageChops.offset(scene.getchannel("A"), s(9), s(13)).filter(ImageFilter.GaussianBlur(s(14))).point(lambda v: int(v * 0.42))
    table.paste((34, 40, 54), mask=shadow)
    table.paste(scene, mask=scene.getchannel("A"))

    img = table.resize((SIZE, SIZE), Image.LANCZOS)

    # Light that is not perfectly even, a camera that is not perfectly neutral, and sensor noise
    strength = rnd.uniform(0.03, 0.08)
    ramp = Image.linear_gradient("L").rotate(rnd.uniform(0, 360), resample=Image.BICUBIC, expand=True)
    inner = int(ramp.width * 0.2)
    ramp = ramp.crop((inner, inner, ramp.width - inner, ramp.height - inner)).resize((SIZE, SIZE), Image.BICUBIC)
    brightness = rnd.uniform(0.97, 1.03)
    img = Image.composite(ImageEnhance.Brightness(img).enhance(brightness * (1 + strength)), ImageEnhance.Brightness(img).enhance(brightness * (1 - strength)), ramp)
    red, green, blue = img.split()
    red_gain, blue_gain = rnd.uniform(0.98, 1.02), rnd.uniform(0.98, 1.02)
    img = Image.merge("RGB", (red.point(lambda v: min(255, int(v * red_gain))), green, blue.point(lambda v: min(255, int(v * blue_gain)))))
    img = img.filter(ImageFilter.GaussianBlur(rnd.uniform(0.5, 0.9)))
    return add_noise(img, noise(rnd, (SIZE, SIZE), rnd.uniform(0.035, 0.055)))


# ---- Output ----

def job(task: tuple[int, str | None, str, int]) -> str:
    seed, defect, path, quality = task
    render(seed, defect).save(path, quality=quality)
    return path


def plan(out: Path, train: int, test_good: int, per_defect: int, sample_good: int, seed: int, quality: int) -> list[tuple[int, str | None, str, int]]:
    """Every picture gets its own seed, so the three sets never share one."""
    tasks = []
    for i in range(train):
        tasks.append((seed * 100000 + i, None, str(out / "training" / f"no anomaly.tray-{i + 1:04d}.jpg"), quality))
    for i in range(test_good):
        tasks.append((seed * 100000 + 20000 + i, None, str(out / "testing" / f"no anomaly.tray-t{i + 1:03d}.jpg"), quality))
    for d, defect in enumerate(DEFECTS):
        for i in range(per_defect):
            tasks.append((seed * 100000 + 30000 + d * 100 + i, defect, str(out / "testing" / f"anomaly.{defect}-{i + 1:02d}.jpg"), quality))
    for i in range(sample_good):
        tasks.append((seed * 100000 + 50000 + i, None, str(out / "samples" / f"good-{i + 1:02d}.jpg"), quality))
    for d, defect in enumerate(DEFECTS):
        tasks.append((seed * 100000 + 60000 + d, defect, str(out / "samples" / f"defect-{defect}.jpg"), quality))
    return tasks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True, help="folder to write training/, testing/ and samples/ into")
    parser.add_argument("--train", type=int, default=160, help="good trays for training (default 160)")
    parser.add_argument("--test-good", type=int, default=30, help="good trays for testing (default 30)")
    parser.add_argument("--test-per-defect", type=int, default=4, help="test pictures of each defect (default 4)")
    parser.add_argument("--sample-good", type=int, default=5, help="good trays among the app samples (default 5)")
    parser.add_argument("--seed", type=int, default=2026, help="the same seed gives the same pictures (default 2026)")
    parser.add_argument("--quality", type=int, default=90, help="JPEG quality (default 90)")
    parser.add_argument("--workers", type=int, default=None, help="parallel processes (default: one per CPU core)")
    args = parser.parse_args()

    for folder in ("training", "testing", "samples"):
        (args.out / folder).mkdir(parents=True, exist_ok=True)
    tasks = plan(args.out, args.train, args.test_good, args.test_per_defect, args.sample_good, args.seed, args.quality)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for done, _ in enumerate(pool.map(job, tasks, chunksize=4), start=1):
            if done % 25 == 0 or done == len(tasks):
                print(f"{done}/{len(tasks)} pictures")
    print(f"Wrote {len(tasks)} pictures to {args.out}")


if __name__ == "__main__":
    main()
