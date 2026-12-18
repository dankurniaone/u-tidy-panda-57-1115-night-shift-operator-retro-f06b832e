#!/usr/bin/env python3
"""Night Shift Operator mission patch, drawn shape by shape.

Round Apollo-style patch. A server rack with a red nose cone rides a
dotted orbit ring past a crescent moon, its exhaust trailing off as a
line of log dashes that ends in a shell prompt. Dot-matrix letters
curve around the rim, the way a night console would print them.

Standard library only: this file carries its own tiny rasterizer and
PNG encoder, so it runs on a plain Python with nothing installed.
No image files, no fonts, no network. Renders at twice final size
and averages down to 1024 x 1024 for clean edges.
"""

import binascii
import math
import os
import struct
import zlib

SS = 2                      # supersample factor
SIZE = 1024
W = SIZE * SS

BG = (7, 9, 26)
NAVY = (13, 18, 46)
FIELD_TOP = (18, 24, 60)
FIELD_BOT = (9, 42, 56)
TEAL = (38, 110, 116)
CREAM = (246, 234, 205)
AMBER = (245, 166, 35)
AMBER_PALE = (252, 205, 102)
RED = (205, 52, 44)
RED_DARK = (150, 36, 34)
STEEL = (32, 40, 78)
STEEL_DARK = (18, 24, 54)


# ---------------------------------------------------------------- canvas
class Canvas:
    """RGB raster with span fills and an optional circular clip."""

    def __init__(self, size):
        self.size = size
        self.rows = [bytearray(size * 3) for _ in range(size)]
        self.clip = None            # (cx, cy, r) in logical units

    def span(self, y, x0, x1, colour):
        """Fill device row y between device x0..x1 inclusive."""
        if y < 0 or y >= self.size:
            return
        if self.clip is not None:
            cx, cy, r = self.clip
            ly = (y + 0.5) / SS
            dy = ly - cy
            if abs(dy) >= r:
                return
            half = math.sqrt(r * r - dy * dy) * SS
            x0 = max(x0, int((cx * SS) - half))
            x1 = min(x1, int((cx * SS) + half))
        x0 = max(0, x0)
        x1 = min(self.size - 1, x1)
        if x1 < x0:
            return
        row = self.rows[y]
        row[x0 * 3:(x1 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)

    def fill_all(self, colour):
        pat = bytes(colour) * self.size
        for i in range(self.size):
            self.rows[i][:] = pat

    def circle(self, cx, cy, r, colour):
        y0 = int((cy - r) * SS)
        y1 = int((cy + r) * SS)
        for y in range(y0, y1 + 1):
            ly = (y + 0.5) / SS
            dy = ly - cy
            if abs(dy) >= r:
                continue
            half = math.sqrt(r * r - dy * dy)
            self.span(y, int((cx - half) * SS), int((cx + half) * SS),
                      colour)

    def gradient_circle(self, cx, cy, r, top, bottom):
        y0 = int((cy - r) * SS)
        y1 = int((cy + r) * SS)
        for y in range(y0, y1 + 1):
            ly = (y + 0.5) / SS
            dy = ly - cy
            if abs(dy) >= r:
                continue
            f = (ly - (cy - r)) / (2 * r)
            colour = tuple(int(top[i] + (bottom[i] - top[i]) * f)
                           for i in range(3))
            half = math.sqrt(r * r - dy * dy)
            self.span(y, int((cx - half) * SS), int((cx + half) * SS),
                      colour)

    def polygon(self, pts, colour):
        """Scanline fill. pts are logical (x, y) pairs."""
        dev = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in dev]
        y0 = max(0, int(min(ys)))
        y1 = min(self.size - 1, int(max(ys)))
        n = len(dev)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                x1, yy1 = dev[i]
                x2, yy2 = dev[(i + 1) % n]
                if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                    nodes.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, int(nodes[i]), int(nodes[i + 1]), colour)

    def thick_line(self, x0, y0, x1, y1, width, colour):
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], colour)
        self.circle(x0, y0, width / 2, colour)
        self.circle(x1, y1, width / 2, colour)


def rounded_rect_pts(x0, y0, x1, y1, r, steps=6):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def sparkle(cv, cx, cy, r, colour):
    pts = [(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
           (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
           (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
           (cx - r * 0.22, cy - r * 0.22)]
    cv.polygon(pts, colour)


def crescent(cv, cx, cy, r, dx, r2, colour):
    """Moon opening to the right: outer arc minus an offset disc."""
    # intersection of the two circles
    a = (r * r - r2 * r2 + dx * dx) / (2 * dx)
    h = math.sqrt(max(0.0, r * r - a * a))
    top = math.atan2(-h, a)          # angle of upper intersection
    bot = math.atan2(h, a)           # angle of lower intersection
    pts = []
    steps = 48
    for i in range(steps + 1):       # outer arc, the long way round left
        ang = bot + (2 * math.pi - (bot - top)) * i / steps
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    itop = math.atan2(-h, a - dx)
    ibot = math.atan2(h, a - dx)
    # inner arc from the top intersection back to the bottom one,
    # bulging left through the inner circle's leftmost point
    for i in range(1, steps):
        ang = itop + (ibot - 2 * math.pi - itop) * i / steps
        pts.append((cx + dx + r2 * math.cos(ang),
                    cy + r2 * math.sin(ang)))
    cv.polygon(pts, colour)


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
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    " ": ["00000"] * 7,
}


def draw_text(cv, text, cx, cy, px, gap, colour):
    """Straight dot-matrix text centred on (cx, cy)."""
    width = len(text) * (5 * px + gap) - gap
    x = cx - width / 2
    y = cy - 7 * px / 2
    for ch in text:
        glyph = GLYPHS[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    cv.circle(x + col * px + px / 2,
                              y + row * px + px / 2, px * 0.42, colour)
        x += 5 * px + gap


def draw_arc_text(cv, text, cx, cy, radius, px, gap, colour, bottom=False):
    """Dot-matrix text curved around (cx, cy).

    Top text: letter tops point outward, radius is the outer edge.
    Bottom text: letter tops point inward, radius is the inner edge,
    so the words still read left to right.
    """
    advance = 5 * px + gap
    total = len(text) * advance - gap
    mid_r = radius - 3.5 * px if not bottom else radius + 3.5 * px
    span = total / mid_r                       # radians of arc covered
    for i, ch in enumerate(text):
        glyph = GLYPHS[ch]
        if bottom:
            theta = math.pi / 2 + span / 2 - (i * advance + 2.5 * px) / mid_r
        else:
            theta = -math.pi / 2 - span / 2 + (i * advance + 2.5 * px) / mid_r
        ux, uy = math.cos(theta), math.sin(theta)      # radial, outward
        tx, ty = -math.sin(theta), math.cos(theta)     # tangent
        if bottom:
            tx, ty = -tx, -ty
        for row in range(7):
            for col in range(5):
                if glyph[row][col] != "1":
                    continue
                gx = (col - 2) * px
                gy = row * px + px / 2
                r = radius + gy if bottom else radius - gy
                cv.circle(cx + ux * r + tx * gx,
                          cy + uy * r + ty * gx, px * 0.42, colour)


# ---------------------------------------------------------------- scene
def main():
    cv = Canvas(W)
    cv.fill_all(BG)

    # faint stars on the ground outside the patch
    for x, y, r in [(66, 130, 11), (952, 96, 13), (58, 862, 10),
                    (966, 826, 11), (110, 480, 8), (918, 452, 8)]:
        sparkle(cv, x, y, r, TEAL)

    cx = cy = 512

    # patch body: cream edge, red ring with stitching, gradient field
    cv.circle(cx, cy, 472, CREAM)
    cv.circle(cx, cy, 448, RED)
    for deg in range(0, 360, 4):               # stitch dots on the ring
        a = math.radians(deg)
        cv.circle(cx + 438 * math.cos(a), cy + 438 * math.sin(a),
                  4.2, CREAM)
    cv.gradient_circle(cx, cy, 428, FIELD_TOP, FIELD_BOT)

    cv.clip = (cx, cy, 428)                    # scene stays in the field

    # halftone dots fading across the upper right of the field
    for row in range(8):
        for col in range(16):
            x = 560 + col * 26 + (13 if row % 2 else 0)
            y = 128 + row * 26
            if math.hypot(x - 512, y - 512) > 292:
                continue
            r = max(1.4, 5.2 - row * 0.55 - col * 0.12)
            cv.circle(x, y, r, TEAL)

    # stars
    for x, y, r in [(238, 470, 15), (806, 250, 17), (648, 676, 12),
                    (300, 640, 11), (856, 560, 13)]:
        sparkle(cv, x, y, r, CREAM)

    # crescent moon, upper left inside the lettering
    crescent(cv, 338, 374, 64, 44, 50, CREAM)
    sparkle(cv, 428, 330, 14, RED)

    # dotted orbit ring, tilted, clipped by the field edge
    tilt = math.radians(-24)
    for i in range(90):
        a = 2 * math.pi * i / 90
        ex, ey = 355 * math.cos(a), 145 * math.sin(a)
        x = cx + ex * math.cos(tilt) - ey * math.sin(tilt)
        y = cy + 14 + ex * math.sin(tilt) + ey * math.cos(tilt)
        cv.circle(x, y, 5.0, TEAL if i % 2 else CREAM)
    # small satellite riding the ring at lower right
    sx, sy = 716, 578
    cv.polygon(rounded_rect_pts(sx - 52, sy - 13, sx - 16, sy + 13, 5), TEAL)
    cv.polygon(rounded_rect_pts(sx + 16, sy - 13, sx + 52, sy + 13, 5), TEAL)
    cv.circle(sx, sy, 17, CREAM)
    cv.circle(sx, sy, 9, AMBER)

    # ---- exhaust trail: log dashes curving away from the flame,
    #      ending in a shell prompt
    p0, p1, p2 = (384, 612), (298, 698), (240, 714)
    for i in range(15):
        t = i / 14
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        r = 10 - 6 * t
        cv.circle(x, y, r, AMBER if i % 3 else CREAM)
    draw_text(cv, ">_", 192, 764, 5.5, 7, AMBER_PALE)

    # ---- the server-rack rocket, nose up and to the right
    ang = math.radians(-38)
    ca, sa = math.cos(ang), math.sin(ang)
    ox, oy = 566, 462

    def local(x, y):
        return (ox + x * ca - y * sa, oy + x * sa + y * ca)

    def local_pts(pts):
        return [local(x, y) for x, y in pts]

    # flame first, behind the hull
    flame = [(-146, -34), (-196, -16), (-238, 0), (-196, 16), (-146, 34)]
    cv.polygon(local_pts(flame), AMBER)
    flame_in = [(-146, -19), (-182, -8), (-206, 0), (-182, 8), (-146, 19)]
    cv.polygon(local_pts(flame_in), AMBER_PALE)
    flame_core = [(-146, -9), (-168, 0), (-146, 9)]
    cv.polygon(local_pts(flame_core), RED)

    # fins, cream outline pass then red
    for side in (-1, 1):
        fin = [(-148, side * 40), (-96, side * 52),
               (-128, side * 118), (-162, side * 112)]
        grow = [(-152, side * 34), (-90, side * 48),
                (-126, side * 126), (-170, side * 118)]
        cv.polygon(local_pts(grow), CREAM)
        cv.polygon(local_pts(fin), RED)
        stripe = [(-140, side * 66), (-112, side * 72),
                  (-124, side * 104), (-146, side * 100)]
        cv.polygon(local_pts(stripe), RED_DARK)

    # hull: cream outline, steel body
    cv.polygon(local_pts(rounded_rect_pts(-156, -68, 116, 68, 30)), CREAM)
    cv.polygon(local_pts(rounded_rect_pts(-148, -60, 108, 60, 24)), STEEL)
    # nose cone
    nose = [(96, -58), (150, -38), (198, -12), (210, 0),
            (198, 12), (150, 38), (96, 58)]
    nose_grow = [(92, -66), (150, -46), (204, -16), (220, 0),
                 (204, 16), (150, 46), (92, 66)]
    cv.polygon(local_pts(nose_grow), CREAM)
    cv.polygon(local_pts(nose), RED)
    cv.polygon(local_pts([(150, -38), (198, -12), (210, 0), (198, 12),
                          (150, 38), (138, 0)]), RED_DARK)

    # server slots across the hull, with status lights
    for sy in (-40, -14, 14, 40):
        a = local(-134, sy)
        b = local(88, sy)
        cv.thick_line(a[0], a[1], b[0], b[1], 7, (54, 66, 112))
    led_colours = [AMBER, TEAL, CREAM, RED]
    for i, lx in enumerate(range(-126, 84, 30)):
        for j, ly in enumerate((-27, 0, 27)):
            if (i * 3 + j) % 4 == 3:
                continue                    # a few lights stay dark
            p = local(lx, ly)
            cv.circle(p[0], p[1], 7.5,
                      led_colours[(i + j) % len(led_colours)])
    # amber pinstripe along the hull's lower edge
    a = local(-138, 52)
    b = local(94, 52)
    cv.thick_line(a[0], a[1], b[0], b[1], 6, AMBER)
    # vent slits near the tail
    for lx in (-140, -128):
        a = local(lx, -44)
        b = local(lx, 44)
        cv.thick_line(a[0], a[1], b[0], b[1], 6, STEEL_DARK)

    # porthole with the operator awake inside
    px_, py_ = local(58, 0)
    cv.circle(px_, py_, 37, CREAM)
    cv.circle(px_, py_, 29, NAVY)
    for ex in (-12, 12):
        e = local(58 + ex, -7)
        cv.circle(e[0], e[1], 6, AMBER)
    for gy in (8, 17):                      # speaker grille, not a smile
        a = local(44, gy)
        b = local(72, gy)
        cv.thick_line(a[0], a[1], b[0], b[1], 5, AMBER)

    cv.clip = None

    # ---- lettering around the rim
    draw_arc_text(cv, "NIGHT SHIFT", cx, cy, 378, 10, 12, CREAM)
    draw_arc_text(cv, "OPERATOR", cx, cy, 306, 10, 12, CREAM, bottom=True)
    sparkle(cv, 148, 512, 19, RED)
    sparkle(cv, 876, 512, 19, RED)

    # shift hours on a small pill, clear of the bottom lettering
    cv.polygon(rounded_rect_pts(366, 722, 658, 776, 27), NAVY)
    for i in range(41):                     # cream edge dots on the pill
        t = i / 40
        x = 396 + t * (628 - 396)
        cv.circle(x, 726, 2.6, CREAM)
        cv.circle(x, 772, 2.6, CREAM)
    draw_text(cv, "EST 03:00", 512, 750, 5.5, 8, AMBER_PALE)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(encode_png(downsample(cv), SIZE, SIZE))
    print("wrote", path)


# ---------------------------------------------------------------- output
def downsample(cv):
    """Average each SS x SS block down to one output pixel."""
    out = []
    for y in range(SIZE):
        top = cv.rows[2 * y]
        bot = cv.rows[2 * y + 1]
        row = bytearray(SIZE * 3)
        for x in range(SIZE):
            i = x * 6
            o = x * 3
            row[o] = (top[i] + top[i + 3] + bot[i] + bot[i + 3]) >> 2
            row[o + 1] = (top[i + 1] + top[i + 4] +
                          bot[i + 1] + bot[i + 4]) >> 2
            row[o + 2] = (top[i + 2] + top[i + 5] +
                          bot[i + 2] + bot[i + 5]) >> 2
        out.append(bytes(row))
    return out


def encode_png(rows, width, height):
    raw = b"".join(b"\x00" + row for row in rows)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    main()
