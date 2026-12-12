#!/usr/bin/env python3
"""Generate the companion app icon (original artwork, CC0-1.0).

Run from the repo root:

    python3 assets/make_icon.py
"""

import math
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = 256

TOP = (34, 18, 62)
BOTTOM = (150, 52, 200)
ACCENT = (240, 160, 255)
WHITE = (255, 255, 255)


def gradient(size, top, bottom):
    img = Image.new("RGB", (size, size))
    px = img.load()
    for y in range(size):
        t = y / float(size - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(size):
            px[x, y] = color
    return img


def rounded_mask(size, radius):
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1],
                                          radius=radius, fill=255)
    return mask


def gear(draw, cx, cy, color):
    radius = 44
    draw.ellipse([cx - 38, cy - 38, cx + 38, cy + 38],
                 outline=color + (255,), width=7)
    for angle in range(0, 360, 45):
        x = cx + math.cos(math.radians(angle)) * radius
        y = cy + math.sin(math.radians(angle)) * radius
        draw.ellipse([x - 8, y - 8, x + 8, y + 8], fill=color + (255,))


def node_graph(draw, cx, cy, color):
    satellites = [(cx, cy - 56), (cx + 56, cy), (cx, cy + 56), (cx - 56, cy)]
    for x, y in satellites:
        draw.line([cx, cy, x, y], fill=color + (180,), width=6)
        draw.ellipse([x - 12, y - 12, x + 12, y + 12], fill=color + (255,))
    draw.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=WHITE + (255,))


def make():
    base = gradient(SIZE, TOP, BOTTOM).convert("RGBA")
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    gear(draw, 128, 128, ACCENT)
    node_graph(draw, 128, 128, ACCENT)
    base.alpha_composite(layer)
    base.putalpha(rounded_mask(SIZE, 56))
    png = os.path.join(HERE, "icon.png")
    base.save(png)
    base.save(os.path.join(HERE, "icon.ico"),
              format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64),
                                   (128, 128), (256, 256)])
    print("wrote", png, "and icon.ico")


if __name__ == "__main__":
    make()
