#!/usr/bin/env python3
"""Night Shift Operator retro poster, drawn shape by shape.

A flat-vector night console: huge block lettering over a wide
window, a crescent moon and lit skyline outside, and the operator
seen from behind in headphones at three glowing monitors. A wall
clock reads three. Program-drawn throughout, no image assets.

Standard library only: this file carries its own tiny rasterizer and
PNG encoder, so it runs on a plain Python with nothing installed.
No fonts, no network. Renders at twice final size and averages
down to 1024 x 1024 for clean edges.
"""

import binascii
import math
import os
import struct
import zlib

SS = 2                      # supersample factor
SIZE = 1024
W = SIZE * SS

BG_TOP = (8, 10, 34)
BG_BOT = (15, 34, 60)
NAVY = (13, 18, 46)
INK = (10, 13, 34)
SKY_TOP = (17, 24, 66)
SKY_BOT = (10, 52, 66)
TEAL = (45, 178, 172)
TEAL_DARK = (24, 96, 104)
CREAM = (247, 236, 208)
AMBER = (246, 168, 38)
AMBER_PALE = (253, 208, 106)
RED = (214, 58, 46)
RED_DARK = (152, 38, 36)
STEEL = (34, 44, 88)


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


def rounded_rect_pts(x0, y0, x1, y1, r, steps=7):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def rect(cv, x0, y0, x1, y1, colour):
    cv.polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], colour)


def rrect(cv, x0, y0, x1, y1, r, colour):
    cv.polygon(rounded_rect_pts(x0, y0, x1, y1, r), colour)


def gradient_rect(cv, x0, y0, x1, y1, top, bottom):
    steps = int(y1 - y0)
    for i in range(steps):
        f = i / max(1, steps - 1)
        colour = tuple(int(top[c] + (bottom[c] - top[c]) * f)
                       for c in range(3))
        rect(cv, x0, y0 + i, x1, y0 + i + 1, colour)


def polyline(cv, pts, width, colour):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        cv.thick_line(x0, y0, x1, y1, width, colour)


def arc(cv, cx, cy, r, a0, a1, width, colour):
    pts = []
    for i in range(33):
        a = a0 + (a1 - a0) * i / 32
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    polyline(cv, pts, width, colour)


def sparkle(cv, cx, cy, r, colour):
    pts = [(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
           (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
           (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
           (cx - r * 0.22, cy - r * 0.22)]
    cv.polygon(pts, colour)


# ---------------------------------------------------------------- letters
# 5x7 block glyphs, only the characters this poster uses. Filled
# cells with a hairline gap, so the words stay readable small.
GLYPHS = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    ":": ["00000", "00100", "00000", "00000", "00000", "00100", "00000"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    " ": ["00000"] * 7,
}


def draw_text(cv, text, cx, cy, px, gap, colour):
    """Block text centred on (cx, cy)."""
    width = len(text) * (5 * px + gap) - gap
    x = cx - width / 2
    y = cy - 7 * px / 2
    inset = 0.35
    for ch in text:
        glyph = GLYPHS[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    rect(cv, x + col * px + inset, y + row * px + inset,
                         x + (col + 1) * px - inset,
                         y + (row + 1) * px - inset, colour)
        x += 5 * px + gap


# ---------------------------------------------------------------- scene
def monitor(cv, x0, y0, x1, y1, kind):
    """One glowing console screen with a stand."""
    rrect(cv, x0 - 7, y0 - 7, x1 + 7, y1 + 7, 16, CREAM)
    rrect(cv, x0, y0, x1, y1, 11, INK)
    # title bar with three window dots
    rect(cv, x0 + 12, y0 + 12, x1 - 12, y0 + 30, STEEL)
    for i, c in enumerate((RED, AMBER, TEAL)):
        cv.circle(x0 + 26 + i * 22, y0 + 21, 6, c)
    sx0, sy0, sx1, sy1 = x0 + 16, y0 + 44, x1 - 16, y1 - 16
    if kind == "chart":
        for gy in range(1, 4):                      # grid lines
            y = sy0 + (sy1 - sy0) * gy / 4
            cv.thick_line(sx0, y, sx1, y, 3, STEEL)
        pts = [(sx0 + (sx1 - sx0) * i / 6,
                sy1 - (sy1 - sy0) * v)
               for i, v in enumerate((0.22, 0.42, 0.34, 0.62, 0.52,
                                      0.82, 0.96))]
        polyline(cv, pts, 8, TEAL)
        for x, y in pts[::2]:
            cv.circle(x, y, 8, AMBER)
    elif kind == "bars":
        heights = (0.38, 0.66, 0.5, 0.88, 0.72, 1.0)
        bw = (sx1 - sx0) / (len(heights) * 1.7)
        for i, h in enumerate(heights):
            bx = sx0 + i * bw * 1.7
            rect(cv, bx, sy1 - (sy1 - sy0) * h, bx + bw, sy1,
                 AMBER if i % 2 else TEAL)
        cv.thick_line(sx0, sy1, sx1, sy1, 5, CREAM)
    else:                                           # log lines
        widths = (0.82, 0.58, 0.92, 0.44, 0.74, 0.62)
        colours = (TEAL, CREAM, AMBER, TEAL, RED, CREAM)
        for i, (wf, c) in enumerate(zip(widths, colours)):
            y = sy0 + 8 + i * (sy1 - sy0 - 12) / 6
            cv.circle(sx0 + 7, y + 5, 6, c)
            rect(cv, sx0 + 24, y, sx0 + 24 + (sx1 - sx0 - 24) * wf,
                 y + 10, c)
    # stand
    mx = (x0 + x1) / 2
    rect(cv, mx - 10, y1 + 7, mx + 10, y1 + 30, STEEL)
    rrect(cv, mx - 46, y1 + 28, mx + 46, y1 + 40, 6, STEEL)


def main():
    cv = Canvas(W)
    gradient_rect(cv, 0, 0, SIZE, SIZE, BG_TOP, BG_BOT)

    # poster frame: cream rule, amber pinstripe
    rect(cv, 26, 26, 998, 998, CREAM)
    gradient_rect(cv, 38, 38, 986, 986, BG_TOP, BG_BOT)
    for x0, y0, x1, y1 in ((54, 54, 970, 58), (54, 966, 970, 970),
                           (54, 54, 58, 970), (966, 54, 970, 970)):
        rect(cv, x0, y0, x1, y1, AMBER)

    # ---- headline block
    draw_text(cv, "ON CALL SINCE 03:00", 512, 88, 6.2, 9, AMBER_PALE)
    draw_text(cv, "NIGHT SHIFT", 519, 175, 13.2, 13, TEAL_DARK)
    draw_text(cv, "NIGHT SHIFT", 512, 168, 13.2, 13, CREAM)
    draw_text(cv, "OPERATOR", 519, 289, 16.6, 17, RED_DARK)
    draw_text(cv, "OPERATOR", 512, 282, 16.6, 17, AMBER)
    rect(cv, 212, 350, 452, 358, RED)
    rect(cv, 572, 350, 812, 358, RED)
    sparkle(cv, 512, 354, 15, CREAM)

    # ---- the window: moon, clock, skyline
    rrect(cv, 150, 372, 874, 792, 34, CREAM)
    gradient_rect(cv, 166, 388, 858, 776, SKY_TOP, SKY_BOT)
    # glass shine, top left pane
    cv.polygon([(196, 776), (356, 388), (452, 388), (292, 776)],
               (26, 52, 84))
    cv.polygon([(330, 776), (490, 388), (528, 388), (368, 776)],
               (23, 47, 78))
    # stars
    for x, y, r in ((238, 560, 12), (452, 452, 13), (560, 540, 10),
                    (806, 620, 11), (372, 612, 9)):
        sparkle(cv, x, y, r, CREAM)
    # dotted orbit sweeping the sky
    for i in range(26):
        t = i / 25
        x = 210 + 600 * t
        y = 640 - 210 * math.sin(math.pi * t)
        cv.circle(x, y, 4.6, TEAL if i % 2 else AMBER_PALE)
    # crescent moon, upper right
    cv.circle(700, 500, 94, AMBER)
    cv.circle(742, 472, 82, (19, 32, 72))
    sparkle(cv, 612, 428, 16, RED)
    # wall clock reading three, upper left
    cv.circle(272, 486, 52, CREAM)
    cv.circle(272, 486, 43, NAVY)
    for deg in range(0, 360, 30):
        a = math.radians(deg)
        cv.circle(272 + 34 * math.cos(a), 486 + 34 * math.sin(a),
                  3.4, AMBER_PALE)
    cv.thick_line(272, 486, 272, 458, 8, CREAM)     # minute hand up
    cv.thick_line(272, 486, 300, 486, 8, AMBER)     # hour hand at 3
    cv.circle(272, 486, 7, RED)
    # skyline silhouette with lit windows
    buildings = ((166, 622, 238), (238, 668, 316), (316, 600, 392),
                 (632, 640, 712), (712, 596, 788), (788, 656, 858))
    for bx0, top, bx1 in buildings:
        rect(cv, bx0, top, bx1, 776, INK)
        for wy in range(top + 22, 752, 34):
            for wx in range(bx0 + 16, bx1 - 12, 30):
                if (wx * 7 + wy * 13) % 5 in (0, 2):
                    rect(cv, wx, wy, wx + 11, wy + 15, AMBER_PALE)
    # window mullions over the sky, under the console
    rect(cv, 382, 388, 392, 776, NAVY)
    rect(cv, 632, 388, 642, 776, NAVY)

    # ---- operator from behind, chair, headphones
    rrect(cv, 424, 636, 600, 806, 42, RED_DARK)     # chair back
    rrect(cv, 438, 650, 586, 806, 36, RED)
    cv.circle(512, 596, 62, CREAM)                  # rim light
    cv.circle(512, 592, 56, INK)                    # head
    arc(cv, 512, 596, 66, math.pi * 1.08, math.pi * 1.92, 13, AMBER)
    rrect(cv, 434, 580, 466, 646, 14, AMBER)        # ear cups
    rrect(cv, 558, 580, 590, 646, 14, AMBER)
    rrect(cv, 442, 594, 458, 632, 8, RED)
    rrect(cv, 566, 594, 582, 632, 8, RED)
    # shoulders and torso, cream rim then ink
    cv.polygon(rounded_rect_pts(400, 644, 624, 800, 56), CREAM)
    cv.polygon(rounded_rect_pts(408, 650, 616, 800, 50), INK)
    # hoodie drawstrings down the back, a small moon patch
    cv.thick_line(484, 662, 480, 692, 6, TEAL)
    cv.thick_line(540, 662, 544, 692, 6, TEAL)
    cv.circle(512, 676, 14, AMBER)
    cv.circle(519, 671, 11, INK)

    # ---- three monitors on the desk
    monitor(cv, 192, 682, 382, 818, "bars")
    monitor(cv, 642, 682, 832, 818, "log")
    monitor(cv, 404, 700, 620, 836, "chart")

    # ---- desk
    cv.polygon([(138, 856), (886, 856), (918, 916), (106, 916)], STEEL)
    rect(cv, 138, 848, 886, 860, AMBER)
    # keyboard with key dots
    rrect(cv, 416, 866, 608, 900, 10, INK)
    for row in range(3):
        for col in range(11):
            cv.circle(438 + col * 15, 876 + row * 9, 3.4,
                      TEAL if (col + row) % 4 else AMBER)
    # mug with steam, right of the keyboard
    rrect(cv, 700, 862, 748, 904, 8, RED)
    arc(cv, 756, 883, 17, -math.pi / 2, math.pi / 2, 8, RED)
    for mx in (714, 734):
        polyline(cv, [(mx, 850), (mx - 7, 832), (mx, 814)], 6, CREAM)
    # notebook and pen, left of the keyboard
    rrect(cv, 226, 864, 330, 902, 6, CREAM)
    for i in range(3):
        rect(cv, 242, 874 + i * 9, 306 - i * 22, 878 + i * 9, STEEL)
    cv.thick_line(338, 902, 376, 868, 8, RED)

    # ---- sign-off
    draw_text(cv, ">_ STILL AWAKE", 512, 940, 6.0, 9, CREAM)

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
