#!/usr/bin/env python3
"""Night Shift Operator mission patch, drawn shape by shape.

The emblem is the 3 a.m. keyholder: a shield patch, a glowing arched
door, and one oversized key whose bow holds a crescent moon with a
small operator face in its shadow. Flat screen-print colours, a
dot-matrix lettering style borrowed from night consoles, and big
ribbon banners so the words still read at sleeve size.

No image files, no fonts, no network. Renders at twice final size
and averages down to 1024 x 1024 for clean edges.
"""

import math
import os

from PIL import Image, ImageDraw

SS = 2                      # supersample factor
W = 1024 * SS

NAVY = (10, 15, 36)
NAVY_SOFT = (18, 26, 56)
TEAL = (24, 64, 78)
CREAM = (246, 234, 205)
AMBER = (245, 166, 35)
AMBER_PALE = (252, 196, 84)
RED = (205, 52, 44)
RED_DARK = (148, 34, 32)


def u(v):
    return v * SS


def box(x0, y0, x1, y1):
    return [u(x0), u(y0), u(x1), u(y1)]


# ---------------------------------------------------------------- letters
# 5x7 dot-matrix glyphs, only the characters this patch uses.
GLYPHS = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    ":": ["00000", "00100", "00000", "00000", "00000", "00100", "00000"],
    " ": ["00000"] * 7,
}


def text_width(text, px, gap):
    return len(text) * (5 * px + gap) - gap


def draw_text(draw, text, cx, cy, px, gap, colour):
    """Dot-matrix text centred on (cx, cy). px is one dot's size."""
    x = cx - text_width(text, px, gap) / 2
    y = cy - 7 * px / 2
    r = px * 0.42
    for ch in text:
        glyph = GLYPHS[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    dx = x + col * px + px / 2
                    dy = y + row * px + px / 2
                    draw.ellipse(box(dx - r, dy - r, dx + r, dy + r),
                                 fill=colour)
        x += 5 * px + gap


# ---------------------------------------------------------------- shapes
def shield_points(inset):
    """Arched-top shield outline, clockwise from the top."""
    cx, cy, r = 512, 408, 372 - inset
    flank_top, flank_bot = cy, 742
    tip_y = 958 - inset
    pts = []
    for deg in range(-90, 1, 3):             # arch: top down to right side
        a = math.radians(deg)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append((cx + r, flank_bot))          # right flank
    for t in range(1, 25):                   # curve into the bottom point
        f = t / 24
        pts.append((cx + r * (1 - f) ** 0.8,
                    flank_bot + (tip_y - flank_bot) * f ** 1.35))
    for t in range(23, -1, -1):              # mirror back up the left
        f = t / 24
        pts.append((cx - r * (1 - f) ** 0.8,
                    flank_bot + (tip_y - flank_bot) * f ** 1.35))
    pts.append((cx - r, flank_top))          # left flank
    for deg in range(180, 271, 3):           # arch: left side up to top
        a = math.radians(deg)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return [(u(x), u(y)) for x, y in pts]


def sparkle(draw, cx, cy, r, colour):
    pts = [(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
           (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
           (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
           (cx - r * 0.22, cy - r * 0.22)]
    draw.polygon([(u(x), u(y)) for x, y in pts], fill=colour)


def arch_mask(cx, top_y, half_w, bottom_y):
    mask = Image.new("L", (W, W), 0)
    d = ImageDraw.Draw(mask)
    d.pieslice(box(cx - half_w, top_y, cx + half_w, top_y + 2 * half_w),
               180, 360, fill=255)
    d.rectangle(box(cx - half_w, top_y + half_w, cx + half_w, bottom_y),
                fill=255)
    return mask


def main():
    img = Image.new("RGB", (W, W), NAVY)
    draw = ImageDraw.Draw(img)

    # a few faint stars on the ground outside the patch
    for x, y, r in [(70, 120, 10), (950, 90, 12), (60, 860, 9),
                    (962, 820, 10), (120, 470, 7), (905, 450, 7)]:
        sparkle(draw, x, y, r, TEAL)

    # ---- patch body: cream edge, navy field, stitched inner line
    draw.polygon(shield_points(0), fill=CREAM)
    inner = shield_points(26)
    draw.polygon(inner, fill=NAVY_SOFT)

    scene = Image.new("RGB", (W, W), NAVY_SOFT)
    sd = ImageDraw.Draw(scene)

    # halftone dots fading down the upper corners of the field
    for row in range(9):
        for col in range(26):
            x = 170 + col * 27 + (13 if row % 2 else 0)
            y = 150 + row * 27
            if abs(x - 512) < 215 and y > 210:
                continue                     # keep the door area clean
            r = max(1.5, 5.5 - row * 0.55)
            sd.ellipse(box(x - r, y - r, x + r, y + r), fill=TEAL)

    # seven stars, no more
    for x, y, r in [(238, 300, 17), (792, 282, 20), (205, 500, 13),
                    (826, 492, 14), (300, 196, 11), (728, 188, 11),
                    (512, 150, 0)]:
        if r:
            sparkle(sd, x, y, r, CREAM)

    # ---- the glowing arched door, sunburst rays inside it
    door = Image.new("RGB", (W, W), AMBER)
    dd = ImageDraw.Draw(door)
    for i in range(13):
        if i % 2:
            continue
        a0 = math.radians(180 + i * 15)
        a1 = math.radians(180 + (i + 1) * 15)
        pts = [(512, 835),
               (512 + 620 * math.cos(a0), 835 + 620 * math.sin(a0)),
               (512 + 620 * math.cos(a1), 835 + 620 * math.sin(a1))]
        dd.polygon([(u(x), u(y)) for x, y in pts], fill=AMBER_PALE)
    scene.paste(door, (0, 0), arch_mask(512, 252, 196, 835))
    sd = ImageDraw.Draw(scene)
    # door frame: cream arch line hugging the glow
    sd.arc(box(512 - 212, 236, 512 + 212, 236 + 424), 180, 360,
           fill=CREAM, width=u(7))
    sd.line([u(300), u(448), u(300), u(835)], fill=CREAM, width=u(7))
    sd.line([u(724), u(448), u(724), u(835)], fill=CREAM, width=u(7))

    # ---- skyline of server blocks along the base
    blocks = [(150, 700, 96), (246, 648, 78), (324, 716, 70),
              (630, 716, 70), (700, 648, 78), (778, 700, 96)]
    for x, top, wdt in blocks:
        sd.rectangle(box(x, top, x + wdt, 880), fill=NAVY)
        for wy in range(top + 26, 852, 34):
            for wx in range(x + 16, x + wdt - 10, 26):
                if (wx * 7 + wy * 3) % 5:
                    sd.rectangle(box(wx, wy, wx + 10, wy + 13), fill=AMBER)

    # ---- the oversized key, navy against the amber door
    # shaft and teeth first, bow on top of them
    sd.rounded_rectangle(box(480, 452, 544, 764), radius=u(26), fill=NAVY)
    sd.rectangle(box(544, 616, 652, 662), fill=NAVY)     # upper tooth
    sd.rectangle(box(544, 684, 618, 730), fill=NAVY)     # lower tooth
    sd.rectangle(box(462, 548, 562, 584), fill=NAVY)     # collar
    sd.rectangle(box(494, 470, 503, 776), fill=AMBER_PALE)  # shaft highlight
    # bow: thick ring holding the moon
    sd.ellipse(box(512 - 138, 372 - 138, 512 + 138, 372 + 138), fill=NAVY)
    sd.ellipse(box(512 - 96, 372 - 96, 512 + 96, 372 + 96), fill=CREAM)
    # crescent: navy disc shifted right leaves a cream crescent at left
    sd.ellipse(box(512 - 58, 372 - 92, 512 + 126, 372 + 92), fill=NAVY)
    # operator face awake in the moon's shadow
    for ex in (548, 592):
        sd.ellipse(box(ex - 10, 352, ex + 10, 372), fill=AMBER)
    for gy in (392, 406, 420):               # speaker grille, not a smile
        sd.rounded_rectangle(box(548, gy, 592, gy + 7), radius=u(3),
                             fill=AMBER)
    sparkle(sd, 440, 300, 15, RED)

    # clip the whole scene into the shield field
    mask = Image.new("L", (W, W), 0)
    ImageDraw.Draw(mask).polygon(inner, fill=255)
    img.paste(scene, (0, 0), mask)
    draw = ImageDraw.Draw(img)

    # stitched line just inside the cream edge
    stitch = shield_points(46)
    for i in range(0, len(stitch) - 1, 2):
        draw.line([stitch[i], stitch[i + 1]], fill=CREAM, width=u(4))

    # ---- ribbon banners carrying the words
    # top ribbon, red, tails tucked behind the shield edge
    draw.polygon([(u(120), u(140)), (u(196), u(140)), (u(196), u(224)),
                  (u(120), u(224)), (u(152), u(182))], fill=RED_DARK)
    draw.polygon([(u(904), u(140)), (u(828), u(140)), (u(828), u(224)),
                  (u(904), u(224)), (u(872), u(182))], fill=RED_DARK)
    draw.rectangle(box(176, 124, 848, 208), fill=RED)
    draw.rectangle(box(176, 124, 848, 130), fill=CREAM)
    draw_text(draw, "NIGHT SHIFT", 512, 170, 10, 12, CREAM)

    # shift hours on a navy pill above the bottom ribbon
    draw.rounded_rectangle(box(348, 762, 676, 816), radius=u(27), fill=NAVY)
    draw.rounded_rectangle(box(348, 762, 676, 816), radius=u(27),
                           outline=CREAM, width=u(4))
    draw_text(draw, "EST 03:00", 512, 790, 5, 8, AMBER_PALE)

    # bottom ribbon, cream, navy letters
    draw.polygon([(u(168), u(838)), (u(238), u(838)), (u(238), u(918)),
                  (u(168), u(918)), (u(198), u(878))], fill=AMBER)
    draw.polygon([(u(856), u(838)), (u(786), u(838)), (u(786), u(918)),
                  (u(856), u(918)), (u(826), u(878))], fill=AMBER)
    draw.rectangle(box(222, 826, 802, 916), fill=CREAM)
    draw.rectangle(box(222, 904, 802, 916), fill=RED)
    draw_text(draw, "OPERATOR", 512, 868, 11, 14, NAVY)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    final = img.resize((1024, 1024), Image.LANCZOS)
    final.save(os.path.join(out_dir, "entry.png"), optimize=True)
    print("wrote", os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
