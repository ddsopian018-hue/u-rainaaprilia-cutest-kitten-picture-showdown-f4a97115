#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown - entry program.

Draws one endearing kitten picture (a ginger kitten, face forward, huge in
frame, playing with a ball of yarn in warm morning light) and writes it as
entry.png into MAKEFUN_OUTPUT_DIR. Pure standard library only: the PNG is
encoded by hand with zlib + struct, no PIL, no network, no external assets.
Deterministic: same run, byte-identical output.
"""

import math
import os
import random
import struct
import zlib

W, H = 768, 768
SEED = 7

# ---------------------------------------------------------------- palette
CREAM_TOP = (255, 239, 214)
CREAM_BOT = (255, 214, 168)
GLOW = (255, 248, 226)
FUR = (245, 165, 92)        # ginger
FUR_DARK = (217, 126, 43)   # tabby stripes
FUR_LIGHT = (253, 227, 184) # muzzle / chest cream
EAR_PINK = (247, 168, 184)
NOSE_PINK = (232, 106, 122)
EYE_AMBER = (232, 134, 46)
EYE_DARK = (43, 26, 18)
YARN = (228, 87, 107)
YARN_DARK = (178, 52, 74)
BOW = (228, 87, 107)
RUG = (246, 184, 160)
RUG_DARK = (232, 150, 128)
WHISKER = (120, 84, 60)
BUTTERFLY = (255, 190, 120)

# ---------------------------------------------------------------- canvas
buf = bytearray(W * H * 3)


def put(x, y, rgb):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = rgb


def blend(x, y, rgb, a):
    """Alpha-blend one pixel (a in 0..1)."""
    if 0 <= x < W and 0 <= y < H and a > 0:
        if a >= 1:
            put(x, y, rgb)
            return
        i = (y * W + x) * 3
        buf[i] = int(buf[i] * (1 - a) + rgb[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + rgb[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + rgb[2] * a)


def hline(y, x0, x1, rgb):
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x0 > x1 or not (0 <= y < H):
        return
    i = (y * W + x0) * 3
    span = bytes(rgb) * (x1 - x0 + 1)
    buf[i:i + len(span)] = span


def fill_ellipse(cx, cy, rx, ry, rgb):
    for dy in range(-ry, ry + 1):
        t = 1 - (dy * dy) / (ry * ry)
        if t <= 0:
            continue
        dx = int(rx * math.sqrt(t))
        hline(cy + dy, cx - dx, cx + dx, rgb)


def soft_disc(cx, cy, r, rgb, a_max):
    """Disc with a soft feathered edge (alpha falls to 0 at the rim)."""
    r2 = r * r
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if d2 < r2:
                d = math.sqrt(d2) / r
                a = a_max * max(0.0, 1 - d * d)
                blend(x, y, rgb, a)


def disc(cx, cy, r, rgb):
    fill_ellipse(cx, cy, r, r, rgb)


def fill_poly(points, rgb):
    """Scanline polygon fill."""
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H - 1, max(ys)) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / (y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        if len(xs) >= 2:
            xs.sort()
            hline(y, int(xs[0]), int(xs[-1]), rgb)


def thick_line(x0, y0, x1, y1, rgb, w):
    steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    r = max(1, w // 2)
    for s in range(steps + 1):
        t = s / steps
        x = int(x0 + (x1 - x0) * t)
        y = int(y0 + (y1 - y0) * t)
        fill_ellipse(x, y, r, r, rgb)


def arc(cx, cy, r, a0, a1, rgb, w):
    n = max(8, int(abs(a1 - a0) * r / 3))
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        x = int(cx + r * math.cos(a))
        y = int(cy + r * math.sin(a))
        fill_ellipse(x, y, max(1, w // 2), max(1, w // 2), rgb)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- scene
def background():
    for y in range(H):
        hline(y, 0, W - 1, lerp(CREAM_TOP, CREAM_BOT, y / H))
    # warm glow behind the kitten
    soft_disc(384, 350, 330, GLOW, 0.55)
    soft_disc(384, 350, 210, (255, 252, 240), 0.5)
    # soft bokeh dots, seeded (deterministic)
    rng = random.Random(SEED)
    for _ in range(14):
        x = rng.randint(40, W - 40)
        y = rng.randint(40, 300)
        r = rng.randint(8, 26)
        soft_disc(x, y, r, (255, 255, 255), 0.18)
    # tiny floating dust motes in the light
    for _ in range(26):
        x = rng.randint(60, W - 60)
        y = rng.randint(60, H - 120)
        soft_disc(x, y, rng.randint(2, 4), (255, 244, 200), 0.5)


def rug():
    fill_ellipse(384, 672, 310, 74, RUG)
    fill_ellipse(384, 664, 310, 74, (250, 200, 176))
    # stitched edge along the rug's lower rim (elliptical arc, inside the rim)
    pts = []
    for i in range(41):
        a = math.pi * (0.12 + 0.76 * i / 40)
        pts.append((384 + 272 * math.cos(a), 668 + 62 * math.sin(a)))
    for i in range(len(pts) - 1):
        thick_line(int(pts[i][0]), int(pts[i][1]),
                   int(pts[i + 1][0]), int(pts[i + 1][1]), RUG_DARK, 5)


def tail():
    # curled tail sweeping up beside the body, drawn AFTER the body so the
    # whole curl stays visible; plump rounded tip
    pts = []
    for i in range(41):
        t = i / 40
        x = 545 + 100 * t
        y = 648 - 165 * math.sin(t * math.pi * 0.62) - 28 * t
        pts.append((x, y))
    for i in range(len(pts) - 1):
        thick_line(int(pts[i][0]), int(pts[i][1]),
                   int(pts[i + 1][0]), int(pts[i + 1][1]), FUR, 36)
    # tabby bands across the tail
    for tt in (0.45, 0.7):
        x = int(545 + 100 * tt)
        y = int(648 - 165 * math.sin(tt * math.pi * 0.62) - 28 * tt)
        thick_line(x - 13, y - 8, x + 13, y + 8, FUR_DARK, 9)
    # tail tip
    disc(int(pts[-1][0]), int(pts[-1][1]), 21, FUR_DARK)
    disc(int(pts[-1][0]), int(pts[-1][1]), 14, FUR)


def body():
    fill_ellipse(384, 585, 185, 128, FUR)
    # cream chest
    fill_ellipse(384, 610, 108, 88, FUR_LIGHT)
    # tabby stripes on the back
    for dx, wdt in ((-90, 14), (-30, 16), (34, 16), (92, 14)):
        arc(384 + dx, 560, 60, math.pi * 1.15, math.pi * 1.85, FUR_DARK, wdt)


def paws():
    for cx in (318, 450):
        fill_ellipse(cx, 668, 52, 30, FUR_LIGHT)
        fill_ellipse(cx, 662, 52, 26, (253, 236, 205))
        # toe lines
        for dx in (-18, 0, 18):
            thick_line(cx + dx, 660, cx + dx, 682, (214, 164, 120), 3)


def ear(cx, tip_x, tip_y, flip):
    # outer ear triangle
    base_l = (cx - 62, 268)
    base_r = (cx + 62, 268)
    fill_poly([(tip_x, tip_y), base_l, base_r], FUR)
    # inner ear
    ix = cx + (14 if flip else -14)
    fill_poly([(tip_x + (10 if flip else -10), tip_y + 34),
               (cx - 34, 258), (cx + 34, 258)], EAR_PINK)
    # ear fluff strokes
    for k in range(3):
        thick_line(cx - 26 + k * 22, 246, cx - 18 + k * 20, 214,
                   FUR_LIGHT, 4)


def bow(cx, cy, s):
    fill_poly([(cx, cy), (cx - s, cy - s // 2), (cx - s, cy + s // 2)], BOW)
    fill_poly([(cx, cy), (cx + s, cy - s // 2), (cx + s, cy + s // 2)], BOW)
    disc(cx, cy, s // 3 + 3, YARN_DARK)


def head():
    fill_ellipse(384, 350, 205, 198, FUR)
    # lighter forehead + cheeks
    fill_ellipse(384, 268, 120, 74, FUR_LIGHT)
    fill_ellipse(292, 420, 74, 56, FUR_LIGHT)
    fill_ellipse(476, 420, 74, 56, FUR_LIGHT)
    # forehead tabby stripes
    arc(384, 300, 58, math.pi * 1.2, math.pi * 1.8, FUR_DARK, 10)
    arc(340, 296, 44, math.pi * 1.15, math.pi * 1.75, FUR_DARK, 9)
    arc(428, 296, 44, math.pi * 1.25, math.pi * 1.85, FUR_DARK, 9)
    # muzzle
    fill_ellipse(384, 448, 96, 62, FUR_LIGHT)


def eyes():
    for cx in (296, 472):
        # eye white rim + amber iris
        fill_ellipse(cx, 348, 52, 58, (255, 250, 238))
        fill_ellipse(cx, 350, 44, 50, EYE_AMBER)
        # iris shading: darker ring at the top
        arc(cx, 350, 40, math.pi * 1.05, math.pi * 1.95, (176, 92, 24), 8)
        # tall kitten pupil
        fill_ellipse(cx, 352, 13, 34, EYE_DARK)
        # sparkle highlights - the melt factor
        disc(cx - 16, 330, 13, (255, 255, 255))
        disc(cx + 14, 366, 6, (255, 255, 255))
    # happy eye curve above each eye
    arc(296, 344, 56, math.pi * 1.12, math.pi * 1.88, FUR_DARK, 5)
    arc(472, 344, 56, math.pi * 1.12, math.pi * 1.88, FUR_DARK, 5)


def nose_mouth():
    # tiny pink triangle nose
    fill_poly([(364, 424), (404, 424), (384, 448)], NOSE_PINK)
    disc(384, 430, 8, (240, 130, 145))
    # little "w" mouth
    arc(372, 452, 16, math.pi * 0.15, math.pi * 0.85, WHISKER, 4)
    arc(396, 452, 16, math.pi * 0.15, math.pi * 0.85, WHISKER, 4)
    # blush
    soft_disc(288, 448, 26, (244, 150, 160), 0.45)
    soft_disc(480, 448, 26, (244, 150, 160), 0.45)


def whiskers():
    for side in (-1, 1):
        for k, (dy, spread) in enumerate(((-14, 150), (2, 158), (18, 148))):
            x0 = 384 + side * 78
            y0 = 446 + dy
            x1 = 384 + side * (78 + spread)
            y1 = y0 + (k - 1) * 16
            thick_line(x0, y0, x1, y1, WHISKER, 3)


def fur_speckles():
    # faint darker fur flecks on the cheeks and forehead, seeded
    rng = random.Random(SEED + 1)
    for _ in range(90):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(120, 195)
        x = int(384 + r * math.cos(a) * 1.02)
        y = int(350 + r * math.sin(a) * 0.96)
        if 150 < y < 540:
            blend(x, y, FUR_DARK, 0.16)


def yarn_ball():
    cx, cy, r = 606, 636, 58
    disc(cx, cy, r, YARN)
    # wound-yarn curves
    arc(cx, cy, 44, math.pi * 0.1, math.pi * 0.9, YARN_DARK, 6)
    arc(cx, cy, 30, math.pi * 1.1, math.pi * 1.9, YARN_DARK, 6)
    arc(cx, cy, 50, math.pi * 1.2, math.pi * 2.0, YARN_DARK, 5)
    arc(cx - 8, cy + 6, 18, math.pi * 0.2, math.pi * 1.2, YARN_DARK, 5)
    disc(cx - 18, cy - 20, 10, (255, 255, 255))
    # loose strand curling back toward the kitten's paw
    pts = []
    for i in range(31):
        t = i / 30
        x = 560 - 95 * t
        y = 668 + 26 * math.sin(t * math.pi * 1.4) - 8 * t
        pts.append((x, y))
    for i in range(len(pts) - 1):
        thick_line(int(pts[i][0]), int(pts[i][1]),
                   int(pts[i + 1][0]), int(pts[i + 1][1]), YARN, 7)


def butterfly():
    cx, cy = 620, 168
    fill_ellipse(cx - 26, cy - 8, 24, 15, BUTTERFLY)
    fill_ellipse(cx + 26, cy - 8, 24, 15, BUTTERFLY)
    fill_ellipse(cx - 20, cy + 14, 16, 10, (255, 205, 150))
    fill_ellipse(cx + 20, cy + 14, 16, 10, (255, 205, 150))
    thick_line(cx, cy - 12, cx, cy + 18, (90, 60, 40), 4)
    arc(cx - 6, cy - 12, 12, math.pi * 1.1, math.pi * 1.6, (90, 60, 40), 3)
    arc(cx + 6, cy - 12, 12, math.pi * 1.4, math.pi * 1.9, (90, 60, 40), 3)


def draw():
    background()
    rug()
    body()
    paws()
    tail()
    ear(232, 196, 118, flip=False)
    ear(536, 572, 118, flip=True)
    head()
    bow(196, 128, 30)
    eyes()
    nose_mouth()
    whiskers()
    fur_speckles()
    yarn_ball()
    butterfly()


# ---------------------------------------------------------------- PNG encode
def chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * W * 3:(y + 1) * W * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    draw()
    size = write_png(os.path.join(out_dir, "entry.png"))
    print(f"wrote entry.png: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
