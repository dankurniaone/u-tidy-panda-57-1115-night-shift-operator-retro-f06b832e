#!/usr/bin/env python3
"""Night Shift Operator mission patch.

Draws one 1024x1024 retro-futuristic mission patch with the standard
library only and writes it to /output/entry.png. The patch is drawn at
twice final size and averaged down, so edges stay smooth without any
image library. Lettering uses a small stroke font defined below, which
keeps every word crisp and spelled the way it was typed here.
"""
import math
import os
import struct
import zlib

S = 2048          # drawing size, downscaled to 1024 at the end
W = H = S

NAVY = (13, 27, 56)
NAVY_DEEP = (8, 17, 38)
CREAM = (246, 234, 205)
ORANGE = (232, 101, 38)
MUSTARD = (238, 176, 62)
TEAL = (38, 150, 148)
RED = (196, 52, 44)
INK = (10, 18, 36)

px = bytearray(W * H * 3)


def put_span(y, x0, x1, rgb):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    row = y * W * 3
    chunk = bytes(rgb) * (x1 - x0 + 1)
    px[row + x0 * 3: row + (x1 + 1) * 3] = chunk


def fill_rect(x0, y0, x1, y1, rgb):
    for y in range(int(y0), int(y1) + 1):
        put_span(y, x0, x1, rgb)


def fill_circle(cx, cy, r, rgb):
    r = int(r)
    for dy in range(-r, r + 1):
        half = math.sqrt(max(0, r * r - dy * dy))
        put_span(int(cy) + dy, cx - half, cx + half, rgb)


def fill_ring(cx, cy, r_out, r_in, rgb):
    ro = int(r_out)
    for dy in range(-ro, ro + 1):
        outer = math.sqrt(max(0, ro * ro - dy * dy))
        if abs(dy) < r_in:
            inner = math.sqrt(max(0, r_in * r_in - dy * dy))
            put_span(int(cy) + dy, cx - outer, cx - inner, rgb)
            put_span(int(cy) + dy, cx + inner, cx + outer, rgb)
        else:
            put_span(int(cy) + dy, cx - outer, cx + outer, rgb)


def fill_polygon(points, rgb):
    ys = [p[1] for p in points]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(points)
    for y in range(y0, y1 + 1):
        nodes = []
        for i in range(n):
            x_a, y_a = points[i]
            x_b, y_b = points[(i + 1) % n]
            if (y_a <= y < y_b) or (y_b <= y < y_a):
                t = (y - y_a) / (y_b - y_a)
                nodes.append(x_a + t * (x_b - x_a))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            put_span(y, nodes[i], nodes[i + 1], rgb)


def thick_line(x0, y0, x1, y1, width, rgb):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 3))
    r = width / 2
    for i in range(steps + 1):
        t = i / steps
        fill_circle(x0 + t * (x1 - x0), y0 + t * (y1 - y0), r, rgb)


def thick_polyline(points, width, rgb, close=False):
    pts = list(points)
    if close:
        pts.append(pts[0])
    for a, b in zip(pts, pts[1:]):
        thick_line(a[0], a[1], b[0], b[1], width, rgb)


def arc(cx, cy, r, a0, a1, width, rgb):
    steps = max(8, int(abs(a1 - a0) * r / 3))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], width, rgb)
        prev = p


def ellipse_ring(cx, cy, rx, ry, tilt, width, rgb, a0=0.0, a1=2 * math.pi):
    steps = 360
    prev = None
    ct, st = math.cos(tilt), math.sin(tilt)
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        p = (cx + ex * ct - ey * st, cy + ex * st + ey * ct)
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], width, rgb)
        prev = p


# Stroke font in a unit box, y pointing down. Each glyph is a list of
# polylines. Only the letters this patch needs are defined.
FONT = {
    "A": [[(0, 1), (0.5, 0), (1, 1)], [(0.22, 0.62), (0.78, 0.62)]],
    "C": [[(0.92, 0.22), (0.62, 0.02), (0.3, 0.08), (0.05, 0.35),
           (0.05, 0.68), (0.3, 0.94), (0.62, 1.0), (0.92, 0.8)]],
    "E": [[(0.9, 0), (0.08, 0), (0.08, 1), (0.9, 1)],
          [(0.08, 0.5), (0.72, 0.5)]],
    "F": [[(0.9, 0), (0.08, 0), (0.08, 1)], [(0.08, 0.5), (0.7, 0.5)]],
    "G": [[(0.92, 0.22), (0.62, 0.02), (0.3, 0.08), (0.05, 0.35),
           (0.05, 0.68), (0.3, 0.94), (0.64, 1.0), (0.95, 0.82),
           (0.95, 0.55), (0.58, 0.55)]],
    "H": [[(0.08, 0), (0.08, 1)], [(0.92, 0), (0.92, 1)],
          [(0.08, 0.5), (0.92, 0.5)]],
    "I": [[(0.5, 0), (0.5, 1)], [(0.18, 0), (0.82, 0)],
          [(0.18, 1), (0.82, 1)]],
    "M": [[(0.04, 1), (0.04, 0), (0.5, 0.55), (0.96, 0), (0.96, 1)]],
    "N": [[(0.06, 1), (0.06, 0), (0.94, 1), (0.94, 0)]],
    "O": [[(0.3, 0.03), (0.7, 0.03), (0.97, 0.3), (0.97, 0.72),
           (0.7, 0.98), (0.3, 0.98), (0.03, 0.72), (0.03, 0.3),
           (0.3, 0.03)]],
    "P": [[(0.1, 1), (0.1, 0), (0.68, 0), (0.95, 0.22), (0.95, 0.42),
           (0.68, 0.58), (0.1, 0.58)]],
    "R": [[(0.1, 1), (0.1, 0), (0.68, 0), (0.95, 0.22), (0.95, 0.42),
           (0.68, 0.58), (0.1, 0.58)], [(0.55, 0.58), (0.95, 1)]],
    "S": [[(0.9, 0.18), (0.62, 0.0), (0.28, 0.06), (0.08, 0.3),
           (0.3, 0.5), (0.72, 0.56), (0.94, 0.74), (0.74, 0.98),
           (0.34, 1.0), (0.08, 0.84)]],
    "T": [[(0.04, 0), (0.96, 0)], [(0.5, 0), (0.5, 1)]],
    "U": [[(0.06, 0), (0.06, 0.68), (0.3, 0.97), (0.7, 0.97),
           (0.94, 0.68), (0.94, 0)]],
    "0": [[(0.3, 0.03), (0.7, 0.03), (0.97, 0.3), (0.97, 0.72),
           (0.7, 0.98), (0.3, 0.98), (0.03, 0.72), (0.03, 0.3),
           (0.3, 0.03)], [(0.2, 0.82), (0.8, 0.18)]],
    "3": [[(0.12, 0.12), (0.55, 0.0), (0.88, 0.18), (0.82, 0.42),
           (0.45, 0.5)], [(0.45, 0.5), (0.85, 0.58), (0.9, 0.82),
           (0.55, 1.0), (0.12, 0.88)]],
    ":": [],
    ".": [],
    "-": [[(0.15, 0.5), (0.85, 0.5)]],
    " ": [],
}


def draw_glyph(ch, cx, cy, size, angle, width, rgb):
    """Draw one glyph centred at (cx, cy), rotated by angle radians."""
    if ch == ":":
        for dy in (-0.26, 0.26):
            ox = -math.sin(angle) * dy * size
            oy = math.cos(angle) * dy * size
            fill_circle(cx + ox, cy + oy, width * 0.62, rgb)
        return
    if ch == ".":
        ox = -math.sin(angle) * 0.42 * size
        oy = math.cos(angle) * 0.42 * size
        fill_circle(cx + ox, cy + oy, width * 0.62, rgb)
        return
    ca, sa = math.cos(angle), math.sin(angle)
    for stroke in FONT.get(ch, []):
        pts = []
        for gx, gy in stroke:
            lx = (gx - 0.5) * size * 0.78
            ly = (gy - 0.5) * size
            pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
        thick_polyline(pts, width, rgb)


def arc_text(text, cx, cy, r, centre_angle, size, width, rgb, flip=False):
    """Letters along a circular arc. flip=True for the bottom of a ring,
    where letters stand on the inside of the circle."""
    step = (size * 0.92) / r
    start = centre_angle - step * (len(text) - 1) / 2
    for i, ch in enumerate(text):
        a = start + i * step * (-1 if flip else 1)
        x = cx + r * math.cos(a)
        y = cy + r * math.sin(a)
        rot = a + math.pi / 2 + (math.pi if flip else 0)
        if flip:
            # reading order runs the other way around the bottom
            a = centre_angle + step * (len(text) - 1) / 2 - i * step
            x = cx + r * math.cos(a)
            y = cy + r * math.sin(a)
            rot = a - math.pi / 2
        draw_glyph(ch, x, y, size, rot, width, rgb)


def straight_text(text, cx, cy, size, width, rgb):
    step = size * 0.92
    x = cx - step * (len(text) - 1) / 2
    for ch in text:
        draw_glyph(ch, x, cy, size, 0.0, width, rgb)
        x += step


def star(cx, cy, r, rgb):
    pts = []
    for i in range(8):
        a = -math.pi / 2 + i * math.pi / 4
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    fill_polygon(pts, rgb)


def draw_patch():
    cx = cy = S // 2
    fill_rect(0, 0, W - 1, H - 1, NAVY_DEEP)

    # faint halftone dots in the corners, screen print style
    for gy in range(90, S, 92):
        for gx in range(90, S, 92):
            if math.hypot(gx - cx, gy - cy) > 990:
                fill_circle(gx, gy, 7, (26, 44, 82))

    # patch body
    fill_circle(cx, cy, 968, CREAM)
    fill_circle(cx, cy, 936, ORANGE)
    fill_circle(cx, cy, 884, NAVY)

    # stitched edge: cream dashes on the orange ring
    for i in range(72):
        a0 = i * 2 * math.pi / 72
        arc(cx, cy, 910, a0, a0 + 0.045, 13, CREAM)

    # inner field
    fill_circle(cx, cy, 700, NAVY_DEEP)
    fill_ring(cx, cy, 700, 684, TEAL)

    # rising disc behind the operator, split into retro bands
    disc_cx, disc_cy, disc_r = cx, cy - 60, 470
    bands = [(MUSTARD, -470, -300), (ORANGE, -300, -130),
             (RED, -130, 40), (ORANGE, 40, 210), (MUSTARD, 210, 470)]
    for rgb, y_top, y_bot in bands:
        for dy in range(y_top, y_bot):
            if abs(dy) >= disc_r:
                continue
            half = math.sqrt(disc_r * disc_r - dy * dy)
            # keep the disc inside the inner field
            fy = disc_cy + dy
            room = math.sqrt(max(0, 684 ** 2 - (fy - cy) ** 2))
            half = min(half, room)
            put_span(fy, disc_cx - half, disc_cx + half, rgb)
    # thin navy cuts between the bands
    for cut in (-300, -130, 40, 210):
        fy = disc_cy + cut
        half = math.sqrt(max(0, disc_r ** 2 - cut ** 2))
        fill_rect(disc_cx - half, fy - 7, disc_cx + half, fy + 7, NAVY_DEEP)

    # stars in the upper field
    for sx, sy, sr in [(cx - 520, cy - 430, 34), (cx + 500, cy - 470, 28),
                       (cx - 590, cy - 180, 24), (cx + 590, cy - 150, 24),
                       (cx - 380, cy - 560, 22), (cx + 360, cy - 580, 20)]:
        star(sx, sy, sr, CREAM)

    # crescent moon inside the field, clear of the lettering ring
    fill_circle(cx + 492, cy - 292, 70, CREAM)
    fill_circle(cx + 532, cy - 318, 62, NAVY_DEEP)

    # orbit ring behind the operator, ends sweeping out at the sides
    ellipse_ring(cx, cy + 90, 660, 225, -0.30, 26, CREAM,
                 math.radians(-12), math.radians(192))
    sat_a = math.radians(160)
    ex, ey = 660 * math.cos(sat_a), 225 * math.sin(sat_a)
    ct, st = math.cos(-0.30), math.sin(-0.30)
    sat_x = cx + ex * ct - ey * st
    sat_y = cy + 90 + ex * st + ey * ct
    thick_line(sat_x - 62, sat_y + 34, sat_x + 62, sat_y - 34, 18, TEAL)
    fill_circle(sat_x, sat_y, 38, MUSTARD)
    fill_circle(sat_x, sat_y, 16, ORANGE)

    # operator head silhouette, front facing, bold and simple
    head_cx, head_cy = cx, cy - 110
    fill_rect(head_cx - 105, head_cy + 300, head_cx + 105,
              head_cy + 420, INK)
    # dome
    fill_circle(head_cx, head_cy, 330, INK)
    fill_rect(head_cx - 330, head_cy, head_cx + 330, head_cy + 330, INK)
    # face plate, shorter chin than the first draft
    fill_circle(head_cx, head_cy + 40, 262, CREAM)
    fill_rect(head_cx - 262, head_cy + 40, head_cx + 262,
              head_cy + 205, CREAM)
    fill_circle(head_cx, head_cy + 205, 262, CREAM)
    # forehead badge: small crescent between two dots
    fill_circle(head_cx, head_cy - 128, 44, ORANGE)
    fill_circle(head_cx + 26, head_cy - 142, 38, CREAM)
    fill_circle(head_cx - 104, head_cy - 128, 15, TEAL)
    fill_circle(head_cx + 104, head_cy - 128, 15, TEAL)
    # visor band with one big amber eye
    fill_polygon([(head_cx - 262, head_cy - 30), (head_cx + 262, head_cy - 30),
                  (head_cx + 230, head_cy + 150), (head_cx - 230, head_cy + 150)],
                 INK)
    fill_circle(head_cx, head_cy + 60, 96, MUSTARD)
    fill_circle(head_cx, head_cy + 60, 52, ORANGE)
    fill_circle(head_cx, head_cy + 60, 24, INK)
    fill_circle(head_cx - 34, head_cy + 26, 17, CREAM)
    # small status lights on the visor corners
    fill_circle(head_cx - 196, head_cy + 58, 20, TEAL)
    fill_circle(head_cx + 196, head_cy + 58, 20, RED)
    # mouth grille
    for i in range(5):
        gx = head_cx - 96 + i * 48
        fill_rect(gx - 11, head_cy + 215, gx + 11, head_cy + 285, INK)
    # cheek vents
    for side in (-1, 1):
        for i in range(3):
            vx = head_cx + side * (168 + i * 34)
            fill_rect(vx - 8, head_cy + 225, vx + 8, head_cy + 275, TEAL)
    # headset: band over the dome and two ear cups
    arc(head_cx, head_cy + 10, 372, math.pi * 1.02, math.pi * 1.98, 44, TEAL)
    fill_circle(head_cx - 372, head_cy + 60, 86, TEAL)
    fill_circle(head_cx + 372, head_cy + 60, 86, TEAL)
    fill_circle(head_cx - 372, head_cy + 60, 44, NAVY)
    fill_circle(head_cx + 372, head_cy + 60, 44, NAVY)
    fill_circle(head_cx - 372, head_cy + 60, 18, MUSTARD)
    fill_circle(head_cx + 372, head_cy + 60, 18, MUSTARD)
    # microphone boom from the right cup to the mouth
    thick_polyline([(head_cx + 372, head_cy + 130),
                    (head_cx + 330, head_cy + 285),
                    (head_cx + 155, head_cy + 305)], 30, TEAL)
    fill_circle(head_cx + 142, head_cy + 307, 34, ORANGE)
    # antenna with a lit tip, kept inside the field and off the lettering
    thick_line(head_cx - 205, head_cy - 270, head_cx - 262,
               head_cy - 398, 26, CREAM)
    star(head_cx - 266, head_cy - 414, 52, MUSTARD)
    fill_circle(head_cx - 266, head_cy - 414, 21, RED)

    # shoulders drawn over the chin so the face ends in a clean jaw line.
    # The bottom edge follows the field circle.
    shoulder = [(head_cx - 452, cy + 470), (head_cx - 348, cy + 318),
                (head_cx - 130, cy + 248), (head_cx + 130, cy + 248),
                (head_cx + 348, cy + 318), (head_cx + 452, cy + 470)]
    for i in range(13):
        a = math.radians(47 + i * (86 / 12))
        shoulder.append((cx + 678 * math.cos(a), cy + 678 * math.sin(a)))
    fill_polygon(shoulder, (24, 92, 96))
    # collar V over the shoulders
    fill_polygon([(head_cx - 158, cy + 252), (head_cx + 158, cy + 252),
                  (head_cx, cy + 432)], CREAM)
    fill_polygon([(head_cx - 102, cy + 252), (head_cx + 102, cy + 252),
                  (head_cx, cy + 380)], ORANGE)
    fill_circle(head_cx, cy + 318, 30, NAVY)
    star(head_cx, cy + 318, 24, MUSTARD)

    # nameplate under the collar with the shift time, clear of the head
    fill_rect(cx - 308, cy + 462, cx + 308, cy + 552, NAVY_DEEP)
    fill_rect(cx - 308, cy + 462, cx + 308, cy + 475, MUSTARD)
    fill_rect(cx - 308, cy + 539, cx + 308, cy + 552, MUSTARD)
    straight_text("EST. 03:00", cx, cy + 507, 58, 15, CREAM)

    # control lights high on the shoulders, away from the nameplate
    for sx, rgb in [(cx - 360, MUSTARD), (cx + 360, RED)]:
        fill_ring(sx, cy + 408, 42, 33, CREAM)
        fill_circle(sx, cy + 408, 28, rgb)

    # lettering on the navy ring between field and stitching
    arc_text("NIGHT SHIFT", cx, cy, 792, -math.pi / 2, 150, 30, CREAM)
    arc_text("OPERATOR", cx, cy, 792, math.pi / 2, 150, 30, CREAM,
             flip=True)
    star(cx - 792, cy, 44, MUSTARD)
    star(cx + 792, cy, 44, MUSTARD)


def downscale():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        src0 = (2 * y) * W * 3
        src1 = (2 * y + 1) * W * 3
        dst = y * 1024 * 3
        for x in range(1024):
            i0 = src0 + 6 * x
            i1 = src1 + 6 * x
            j = dst + 3 * x
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
            out[j + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2
            out[j + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2
    return bytes(out)


def write_png(path, rgb, size=1024):
    raw = bytearray()
    stride = size * 3
    for y in range(size):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    draw_patch()
    rgb = downscale()
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, rgb)
    print(f"wrote {path} 1024x1024 {size} bytes")


if __name__ == "__main__":
    main()
