#!/usr/bin/env python3
"""Brewed to Perfection: a sleepy owl barista's first latte art.

Pure-stdlib procedural illustration. Draws at 2x supersampling with simple
raster primitives, box-downsamples to exactly 1024x1024, and hand-writes a
PNG via zlib/struct. Fully deterministic: identical bytes on every run.
"""
import math
import os
import struct
import zlib

S = 2                 # supersample factor
W = 1024 * S          # internal canvas width/height
OUT = 1024

# Warm cafe palette
INK = (74, 44, 28)
WALL_TOP = (250, 222, 178)
WALL_BOT = (238, 183, 124)
WOOD = (146, 90, 52)
WOOD_D = (112, 64, 36)
CREAM = (255, 243, 219)
OWL = (166, 108, 62)
OWL_D = (128, 78, 42)
OWL_L = (196, 140, 88)
FACE = (250, 226, 188)
BELLY = (252, 234, 199)
APRON = (58, 128, 116)
APRON_D = (42, 98, 88)
ORANGE = (238, 145, 44)
PINK = (244, 154, 140)
TEAL_CUP = (214, 84, 66)
COFFEE = (110, 62, 34)
FOAM = (255, 240, 210)
STEEL = (198, 206, 214)
STEEL_D = (140, 152, 164)
WHITE = (255, 255, 255)
SKY = (255, 224, 150)
LEAF = (96, 150, 84)

buf = bytearray(W * W * 3)


def _span(y, x0, x1, color):
    if y < 0 or y >= W:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    buf[i:i + n * 3] = bytes(color) * n


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0 * S), int(y1 * S) + 1):
        _span(y, int(x0 * S), int(x1 * S), color)


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, int(cx - dx), int(cx + dx), color)


def ellipse_outline(cx, cy, rx, ry, color, grow=7):
    ellipse(cx, cy, rx + grow, ry + grow, INK)
    ellipse(cx, cy, rx, ry, color)


def rot_ellipse(cx, cy, rx, ry, deg, color):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    ext = math.hypot(rx, ry)
    for py in range(int((cy - ext) * S), int((cy + ext) * S) + 1):
        y = py / S - cy
        x_start = None
        for px in range(int((cx - ext) * S), int((cx + ext) * S) + 1):
            x = px / S - cx
            u = (x * ca + y * sa) / rx
            v = (-x * sa + y * ca) / ry
            inside = u * u + v * v <= 1
            if inside and x_start is None:
                x_start = px
            elif not inside and x_start is not None:
                _span(py, x_start, px - 1, color)
                x_start = None
        if x_start is not None:
            _span(py, x_start, int((cx + ext) * S), color)


def polygon(points, color):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(xs[i]), int(xs[i + 1]), color)


def poly_outline(points, color, grow=7):
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)
    big = []
    for x, y in points:
        d = math.hypot(x - cx, y - cy) or 1
        big.append((x + (x - cx) / d * grow, y + (y - cy) / d * grow))
    polygon(big, INK)
    polygon(points, color)


def line(x1, y1, x2, y2, width, color):
    r = width / 2
    x_lo, x_hi = min(x1, x2) - r, max(x1, x2) + r
    y_lo, y_hi = min(y1, y2) - r, max(y1, y2) + r
    dx, dy = x2 - x1, y2 - y1
    length2 = dx * dx + dy * dy or 1
    for py in range(int(y_lo * S), int(y_hi * S) + 1):
        y = py / S
        x_start = None
        for px in range(int(x_lo * S), int(x_hi * S) + 1):
            x = px / S
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length2))
            dist = math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))
            inside = dist <= r
            if inside and x_start is None:
                x_start = px
            elif not inside and x_start is not None:
                _span(py, x_start, px - 1, color)
                x_start = None
        if x_start is not None:
            _span(py, x_start, int(x_hi * S), color)


def polyline(points, width, color):
    for i in range(len(points) - 1):
        line(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1],
             width, color)


def arc(cx, cy, rx, ry, a0, a1, width, color, steps=40):
    pts = [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
            for i in range(steps + 1)]
    polyline(pts, width, color)


def rounded_rect(x0, y0, x1, y1, r, color):
    for y in range(int(y0 * S), int(y1 * S) + 1):
        yy = y / S
        if yy < y0 + r:
            dy = y0 + r - yy
            inset = r - math.sqrt(max(0, r * r - dy * dy))
        elif yy > y1 - r:
            dy = yy - (y1 - r)
            inset = r - math.sqrt(max(0, r * r - dy * dy))
        else:
            inset = 0
        _span(y, int((x0 + inset) * S), int((x1 - inset) * S), color)


def heart_points(cx, cy, size, tilt_deg, squash=1.0, lopsided=0.0):
    """Parametric heart; lopsided>0 fattens the left lobe, tilt rotates it."""
    pts = []
    a = math.radians(tilt_deg)
    ca, sa = math.cos(a), math.sin(a)
    for i in range(90):
        t = 2 * math.pi * i / 90
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        if x < 0:
            x *= 1 + lopsided
            y += lopsided * 6
        else:
            x *= 1 - lopsided * 0.55
        x, y = x * size / 16, -y * size / 16 * squash
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def zzz(x, y, size, color):
    w = size * 0.16
    polyline([(x, y), (x + size, y), (x, y + size), (x + size, y + size)],
             w, color)


def draw():
    # --- wall gradient + floor -------------------------------------------
    for y in range(W):
        t = y / W
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                  for i in range(3))
        _span(y, 0, W - 1, c)
    rect(0, 852, 1024, 1024, WOOD)
    rect(0, 852, 1024, 868, WOOD_D)
    for x in range(60, 1024, 150):
        line(x, 876, x - 26, 1024, 5, WOOD_D)

    # --- window with morning sun (right) ----------------------------------
    rounded_rect(688, 64, 972, 408, 90, INK)
    rounded_rect(700, 76, 960, 396, 82, SKY)
    ellipse(880, 160, 52, 52, (255, 196, 84))
    ellipse(880, 160, 38, 38, (255, 220, 120))
    ellipse(786, 344, 82, 42, (168, 196, 120))      # distant hill
    ellipse(902, 356, 56, 40, (140, 178, 104))
    rect(822, 76, 838, 396, INK)
    rect(700, 228, 960, 244, INK)
    rounded_rect(676, 396, 984, 424, 10, WOOD_D)    # sill
    # plant on sill
    polygon([(716, 396), (764, 396), (756, 356), (724, 356)], TEAL_CUP)
    for dx, dy, ang in [(-16, -34, -30), (0, -46, 0), (16, -34, 30)]:
        rot_ellipse(740 + dx, 356 + dy, 13, 30, ang, LEAF)

    # --- shelf with cups (left) -------------------------------------------
    rect(36, 196, 352, 214, WOOD_D)
    rect(36, 196, 352, 204, WOOD)
    for i, col in enumerate([TEAL_CUP, APRON, ORANGE, (120, 96, 168)]):
        x = 62 + i * 76
        rounded_rect(x, 146, x + 52, 196, 8, col)
        arc(x + 56, 170, 14, 16, -80, 80, 8, col)
        rect(x, 146, x + 52, 158, CREAM)
    # jars below shelf
    rect(36, 300, 352, 318, WOOD_D)
    for i, col in enumerate([(150, 96, 54), (196, 150, 92), (110, 62, 34)]):
        x = 70 + i * 96
        rounded_rect(x, 238, x + 62, 300, 10, col)
        rect(x - 3, 230, x + 65, 244, WOOD_D)
        ellipse(x + 31, 272, 16, 12, CREAM)

    # --- hanging lamps ------------------------------------------------------
    for lx in (150, 520):
        line(lx, 0, lx, 84, 6, INK)
        polygon([(lx - 56, 140), (lx + 56, 140), (lx + 26, 82),
                 (lx - 26, 82)], (52, 84, 80))
        ellipse(lx, 142, 56, 12, (255, 214, 120))
        ellipse(lx, 150, 20, 14, (255, 236, 170))

    # --- bunting ------------------------------------------------------------
    pts = [(360 + i * 40, 52 + 26 * math.sin(i / 8 * math.pi))
           for i in range(9)]
    polyline(pts, 4, INK)
    for i in range(8):
        x, y = pts[i]
        col = [TEAL_CUP, ORANGE, APRON, PINK][i % 4]
        polygon([(x + 4, y + 2), (x + 36, y + 4), (x + 20, y + 40)], col)

    # ============================ THE OWL ==================================
    # tail feathers peeking behind, left
    for i, ang in enumerate((-38, -18, 2)):
        rot_ellipse(196, 806 + i * 8, 34, 92, ang, OWL_D)
    # body
    ellipse_outline(402, 592, 226, 282, OWL, grow=8)
    # ruffled side feathers (jagged tufts along body edge)
    for i in range(7):
        y = 430 + i * 62
        polygon([(190, y), (156, y + 24), (194, y + 42)], OWL)
        polygon([(614, y), (646, y + 24), (610, y + 42)], OWL)
    # belly
    ellipse(402, 660, 158, 196, BELLY)
    for row in range(4):
        for col in range(3):
            arc(330 + col * 72, 560 + row * 66, 30, 20, 15, 165, 6,
                (226, 192, 146))

    # head
    ellipse_outline(402, 356, 212, 196, OWL_L, grow=8)
    # ear tufts, ruffled
    polygon([(238, 252), (196, 128), (268, 176), (252, 108), (330, 196)],
            OWL_D)
    polygon([(566, 252), (608, 128), (536, 176), (552, 108), (474, 196)],
            OWL_D)
    polygon([(252, 238), (226, 158), (282, 196)], OWL)
    polygon([(552, 238), (578, 158), (522, 196)], OWL)
    # stray ruffled feathers on top
    arc(402, 168, 10, 34, 180, 330, 9, OWL_D)
    arc(438, 172, 8, 28, 200, 350, 8, OWL_D)
    arc(366, 172, 8, 28, 190, 340, 8, OWL_D)
    # face disc (two overlapping cream lobes)
    ellipse(330, 372, 104, 112, FACE)
    ellipse(474, 372, 104, 112, FACE)
    ellipse(402, 452, 96, 76, FACE)

    # wide awake eye (viewer left), pupil glancing down at the mug
    ellipse_outline(326, 368, 56, 62, WHITE, grow=6)
    ellipse(344, 388, 27, 30, INK)
    ellipse(354, 376, 10, 12, WHITE)
    ellipse(334, 398, 5, 6, WHITE)
    # sleepy brow over wide eye
    arc(326, 316, 58, 30, 195, 330, 11, OWL_D)
    # half-shut eye (viewer right): heavy lid + curved lash line
    ellipse_outline(478, 368, 56, 62, WHITE, grow=6)
    ellipse(492, 396, 22, 24, INK)                    # peeking pupil
    # lid covers top two-thirds
    lid = [(478 + 62 * math.cos(math.radians(a)),
            368 + 68 * math.sin(math.radians(a))) for a in range(180, 361, 6)]
    lid += [(540, 404), (416, 404)]
    polygon(lid, OWL)
    arc(478, 404, 62, 26, 8, 172, 13, INK)            # droopy lash curve
    for lx in (446, 478, 510):                        # little lashes
        line(lx, 424, lx - 4, 442, 7, INK)
    arc(478, 312, 58, 30, 210, 345, 11, OWL_D)

    # beak: small, slightly open yawn diamond
    poly_outline([(402, 428), (440, 456), (402, 492), (364, 456)], ORANGE,
                 grow=5)
    line(372, 456, 432, 456, 6, (196, 104, 24))
    # blush
    ellipse(272, 452, 34, 20, PINK)
    ellipse(532, 452, 34, 20, PINK)

    # sleepy Zzz drifting up-right from the head
    zzz(598, 250, 34, (96, 84, 140))
    zzz(646, 196, 46, (96, 84, 140))
    zzz(706, 128, 60, (96, 84, 140))

    # --- apron --------------------------------------------------------------
    # neck straps
    line(336, 548, 364, 600, 18, APRON_D)
    line(468, 548, 440, 600, 18, APRON_D)
    apron = [(300, 588), (504, 588), (548, 856), (256, 856)]
    poly_outline(apron, APRON, grow=7)
    rect(256, 838, 548, 856, APRON_D)
    # waist tie bow at side
    ellipse(252, 640, 30, 18, APRON_D)
    ellipse(252, 676, 30, 18, APRON_D)
    ellipse(258, 658, 14, 14, APRON)
    # pocket with a tiny spoon + heart patch
    rounded_rect(336, 726, 468, 824, 14, APRON_D)
    rounded_rect(346, 736, 458, 814, 10, APRON)
    line(430, 700, 446, 770, 10, STEEL_D)
    ellipse(428, 692, 15, 20, STEEL)
    polygon(heart_points(386, 778, 34, -10), PINK)
    # buttons
    ellipse(330, 612, 10, 10, CREAM)
    ellipse(474, 612, 10, 10, CREAM)

    # left wing resting on hip, feather lines
    rot_ellipse(212, 664, 62, 148, 18, OWL_D)
    for i in range(3):
        arc(206 + i * 6, 600 + i * 62, 34, 44, 40, 150, 7, OWL)
    # feet on the counter
    for fx in (318, 486):
        for toe in (-26, 0, 26):
            ellipse(fx + toe, 884, 20, 14, ORANGE)

    # ===================== PITCHER + POUR ==================================
    # right wing reaching out to hold the pitcher
    rot_ellipse(618, 540, 130, 56, -32, OWL_D)
    for i in range(3):
        arc(566 + i * 44, 566 - i * 26, 40, 26, 200, 330, 7, OWL)
    # pitcher body (tilted jug), spout at lower right
    jug = [(648, 384), (792, 416), (772, 542), (664, 534)]
    poly_outline(jug, STEEL, grow=7)
    polygon([(648, 384), (792, 416), (786, 464), (654, 436)], STEEL_D)
    ellipse(718, 412, 54, 14, FOAM)                   # milk surface
    # spout lip pointing down toward mug
    polygon([(766, 468), (852, 528), (770, 546)], STEEL_D)
    # handle
    arc(646, 460, 40, 52, 90, 300, 16, STEEL_D)
    # wing-tip feathers gripping handle
    for i in range(3):
        rot_ellipse(632 + i * 8, 428 + i * 26, 16, 34, 24, OWL_D)

    # ===================== THE MUG (foreground) ============================
    # saucer
    ellipse_outline(800, 972, 196, 34, CREAM, grow=6)
    ellipse(800, 968, 140, 22, (232, 208, 176))
    # handle behind body, right side
    arc(956, 836, 44, 74, -78, 78, 30, INK)
    arc(956, 836, 44, 74, -78, 78, 18, TEAL_CUP)
    # body
    mug = [(618, 712), (982, 712), (958, 944), (642, 944)]
    poly_outline(mug, TEAL_CUP, grow=8)
    polygon([(618, 712), (982, 712), (976, 776), (624, 776)],
            (232, 110, 88))
    # little cream dots + stripe on mug
    for i in range(5):
        ellipse(676 + i * 62, 856, 13, 13, CREAM)
    rect(634, 896, 966, 912, CREAM)
    # latte surface
    ellipse_outline(800, 712, 182, 62, COFFEE, grow=7)
    ellipse(800, 712, 164, 50, (138, 84, 46))
    # THE crooked heart: tilted, left lobe much bigger, tip bent
    polygon(heart_points(792, 712, 112, 13, squash=0.60, lopsided=0.26), INK)
    polygon(heart_points(792, 712, 102, 13, squash=0.60, lopsided=0.26), FOAM)
    # foam blobs where the pour lands + a stray drip
    ellipse(668, 700, 13, 7, FOAM)
    # milk stream last, so it lands visibly on the heart
    stream = [(848, 532), (840, 592), (846, 646), (840, 698)]
    polyline(stream, 23, (214, 196, 176))
    polyline(stream, 16, WHITE)
    ellipse(840, 702, 24, 10, FOAM)                   # splash

    # croissant on a plate, bottom left
    ellipse_outline(150, 952, 118, 26, CREAM, grow=5)
    rot_ellipse(150, 920, 88, 40, -8, (214, 150, 74))
    for i, dx in enumerate((-52, -18, 18, 52)):
        arc(150 + dx, 922, 20, 34, 200, 340, 8, (176, 112, 48))
    # scattered coffee beans on counter
    for bx, by, ang in ((556, 936, 30), (596, 972, -20), (512, 978, 55),
                        (96, 880, 15)):
        rot_ellipse(bx, by, 15, 21, ang, COFFEE)
        a = math.radians(ang)
        line(bx - 12 * math.sin(a), by - 16 * math.cos(a),
             bx + 12 * math.sin(a), by + 16 * math.cos(a), 4, INK)


def downsample():
    out = bytearray(OUT * OUT * 3)
    for y in range(OUT):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * OUT * 3
        for x in range(OUT):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1]
                          + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2]
                          + buf[i1 + 5]) >> 2
    return bytes(out)


def write_png(path, pixels):
    raw = bytearray()
    stride = OUT * 3
    for y in range(OUT):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def output_path():
    env = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env:
        os.makedirs(env, exist_ok=True)
        return os.path.join(env, "entry.png")
    if os.path.isdir("/output"):
        return "/output/entry.png"
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")


def main():
    draw()
    write_png(output_path(), downsample())


if __name__ == "__main__":
    main()
