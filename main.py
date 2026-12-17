#!/usr/bin/env python3
"""I Was Meditating.

Editorial cartoon, standard library only: a golden retriever sits in
serene lotus pose on a mountain of exploded sofa cushion fluff, paws
pressed together, eyes closed, incense smoking, denying everything.
Rendered at double size, averaged down to a smooth 1024x1024 PNG at
/output/entry.png (local fallback beside this file).
"""
import math
import os
import struct
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS

INK = (46, 34, 40)
WALL = (244, 222, 178)
RAY = (238, 205, 145)
FLOOR = (196, 138, 92)
FLOOR_D = (172, 114, 72)
SOFA = (146, 44, 58)
SOFA_D = (112, 30, 44)
SOFA_L = (178, 70, 84)
GOLD = (240, 178, 84)
GOLD_D = (206, 134, 50)
GOLD_L = (252, 210, 132)
CREAM_FUR = (253, 234, 194)
FLUFF = (255, 253, 248)
FLUFF_S = (228, 220, 208)
PINK = (244, 150, 160)
SAGE = (116, 152, 120)
WHITE = (255, 255, 255)


class Canvas:
    """Tiny scanline rasteriser over an RGB byte buffer."""

    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        row = y * W * 3
        self.buf[row + x0 * 3:row + (x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self._span(y, x0 * SS, x1 * SS - 1, color)

    def ellipse(self, cx, cy, rx, ry, color, outline=0):
        if outline:
            self.ellipse(cx, cy, rx + outline, ry + outline, INK)
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = ((yy / SS) - cy) / ry
            if -1.0 <= t <= 1.0:
                dx = rx * math.sqrt(1.0 - t * t)
                self._span(yy, (cx - dx) * SS, (cx + dx) * SS - 1, color)

    def poly(self, pts, color):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(H - 1, int(max(ys)) + 1)):
            yc = y + 0.5
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    nodes.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(y, math.ceil(nodes[i]), math.floor(nodes[i + 1]) - 1, color)

    def line(self, x0, y0, x1, y1, width, color):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS))
        r = width / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        steps = 90
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p

    def blob(self, cx, cy, rx, ry, color, outline=0, bumps=7, seed=0):
        """Cloud-like puff: overlapping circles around an ellipse core."""
        if outline:
            self.blob(cx, cy, rx + outline, ry + outline, INK, 0, bumps, seed)
        self.ellipse(cx, cy, rx, ry, color)
        for i in range(bumps):
            a = 2 * math.pi * i / bumps + seed
            bx = cx + rx * 0.78 * math.cos(a)
            by = cy + ry * 0.78 * math.sin(a)
            r = 0.34 * (rx + ry) / 2 * (0.85 + 0.3 * abs(math.sin(seed * 3 + i * 1.7)))
            self.ellipse(bx, by, r, r * 0.82, color)

    def rrect(self, x0, y0, x1, y1, rad, color, outline=0):
        if outline:
            self.rrect(x0 - outline, y0 - outline, x1 + outline, y1 + outline,
                       rad + outline, INK)
        self.rect(x0 + rad, y0, x1 - rad, y1, color)
        self.rect(x0, y0 + rad, x1, y1 - rad, color)
        for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                       (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
            self.ellipse(cx, cy, rad, rad, color)


FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["00000"] * 7,
}


def draw_text(c, cx, y, s, cell, color):
    width = len(s) * 6 * cell - cell
    x = cx - width / 2
    for ch in s:
        glyph = FONT[ch]
        for r, row in enumerate(glyph):
            for col, bit in enumerate(row):
                if bit == "1":
                    c.rect(x + col * cell, y + r * cell,
                           x + (col + 1) * cell + 1.5, y + (r + 1) * cell + 1.5,
                           color)
        x += 6 * cell
    return width


def draw_room(c):
    c.rect(0, 0, 1024, 1024, WALL)
    # Sunburst rays behind the serene defendant.
    for i in range(12):
        a0 = math.radians(i * 30)
        a1 = math.radians(i * 30 + 14)
        c.poly([(512, 450),
                (512 + 900 * math.cos(a0), 450 + 900 * math.sin(a0)),
                (512 + 900 * math.cos(a1), 450 + 900 * math.sin(a1))], RAY)
    c.rect(0, 792, 1024, 918, FLOOR)
    for x in range(-200, 1200, 170):
        c.line(x, 918, x + 90, 792, 5, FLOOR_D)
    c.line(0, 792, 1024, 792, 7, INK)
    # Framed picture of an intact sofa: the alibi, hanging crooked.
    c.poly([(96, 96), (286, 76), (300, 226), (110, 246)], INK)
    c.poly([(112, 110), (272, 94), (284, 212), (124, 228)], WHITE)
    c.rrect(140, 140, 258, 196, 16, SOFA_L)
    c.rrect(132, 168, 266, 206, 14, SOFA)
    c.ellipse(199, 158, 10, 10, SOFA_D)
    # A calm houseplant, untouched. Suspiciously untouched.
    c.poly([(856, 300), (946, 300), (928, 392), (874, 392)], (176, 96, 62))
    c.line(856, 300, 946, 300, 10, INK)
    for dx, dy in ((-52, -96), (-18, -128), (22, -122), (56, -84), (0, -88)):
        c.line(901, 300, 901 + dx, 300 + dy, 9, SAGE)
        c.ellipse(901 + dx, 300 + dy, 26, 15, SAGE)


def draw_sofa(c):
    # Backrest and arms of a burgundy sofa, low and wide.
    c.rrect(112, 368, 912, 688, 64, SOFA, outline=8)
    c.rrect(150, 402, 392, 622, 42, SOFA_L, outline=6)
    c.rrect(632, 402, 874, 622, 42, SOFA_L, outline=6)
    c.ellipse(271, 512, 13, 13, SOFA_D)
    c.ellipse(753, 512, 13, 13, SOFA_D)
    c.rrect(56, 520, 214, 846, 58, SOFA, outline=8)
    c.rrect(810, 520, 968, 846, 58, SOFA, outline=8)
    c.rrect(82, 548, 188, 640, 38, SOFA_L)
    c.rrect(836, 548, 942, 640, 38, SOFA_L)
    c.rrect(96, 668, 928, 852, 40, SOFA_D, outline=8)
    # The crater where the middle cushion used to be.
    c.ellipse(512, 692, 238, 72, (74, 20, 32), outline=6)
    # Torn cushion halves flung to each side, burst zigzag seams up.
    c.poly([(196, 700), (352, 648), (386, 730), (238, 786), (182, 752)], SOFA_L)
    c.poly([(828, 700), (672, 648), (638, 730), (786, 786), (842, 752)], SOFA_L)
    for pts in ([(220, 712), (262, 684), (292, 716), (330, 682), (362, 716)],
                [(804, 712), (762, 684), (732, 716), (694, 682), (662, 716)]):
        for a, b in zip(pts, pts[1:]):
            c.line(a[0], a[1], b[0], b[1], 9, WHITE)
            c.line(a[0], a[1], b[0], b[1], 4, INK)


def fluff_field(c):
    # Eruption behind the dog: a mountain of cushion stuffing.
    c.blob(512, 656, 308, 138, FLUFF, outline=7, bumps=9, seed=0.4)
    c.blob(356, 612, 150, 92, FLUFF, outline=6, bumps=8, seed=1.3)
    c.blob(668, 612, 150, 92, FLUFF, outline=6, bumps=8, seed=2.1)
    c.blob(512, 586, 196, 104, FLUFF_S, bumps=8, seed=0.9)
    c.blob(512, 566, 178, 94, FLUFF, bumps=8, seed=2.8)
    # Airborne puffs, still settling. The dog notices none of them.
    for x, y, r, s in ((168, 330, 44, 0.2), (252, 238, 34, 1.1),
                       (856, 452, 40, 2.0), (782, 262, 30, 0.7),
                       (128, 492, 36, 1.6), (906, 620, 34, 2.6),
                       (330, 150, 26, 0.5), (700, 140, 28, 1.9)):
        c.blob(x, y, r, r * 0.72, FLUFF, outline=5, bumps=6, seed=s)


def draw_dog(c):
    # Tail curled around the fluff, tip wagging in denial.
    c.arc(668, 700, 96, 52, -30, 190, 34, GOLD_D)
    c.arc(668, 700, 96, 52, -30, 190, 22, GOLD)
    c.blob(756, 668, 34, 24, CREAM_FUR, outline=5, bumps=5, seed=1.0)
    # Crossed hind legs in lotus pose, big proud paws up front.
    c.ellipse(404, 706, 118, 54, GOLD, outline=7)
    c.ellipse(620, 706, 118, 54, GOLD, outline=7)
    c.ellipse(372, 700, 58, 36, CREAM_FUR, outline=6)
    c.ellipse(652, 700, 58, 36, CREAM_FUR, outline=6)
    for x in (348, 374, 628, 654):
        c.line(x, 682, x, 706, 5, INK)
    # Upright torso, chest out, utterly at peace.
    c.ellipse(512, 542, 152, 172, GOLD, outline=8)
    c.ellipse(512, 586, 92, 118, CREAM_FUR)
    # Front legs folded so the paws meet at the chest.
    c.line(408, 508, 492, 548, 52, INK)
    c.line(408, 508, 492, 548, 40, GOLD)
    c.line(616, 508, 532, 548, 52, INK)
    c.line(616, 508, 532, 548, 40, GOLD)
    c.ellipse(496, 528, 24, 48, CREAM_FUR, outline=6)
    c.ellipse(528, 528, 24, 48, CREAM_FUR, outline=6)
    c.line(496, 496, 496, 522, 5, INK)
    c.line(528, 496, 528, 522, 5, INK)
    # Floppy ears first, then the noble head.
    c.blob(392, 356, 52, 104, GOLD_D, outline=7, bumps=6, seed=0.6)
    c.blob(632, 356, 52, 104, GOLD_D, outline=7, bumps=6, seed=2.2)
    c.ellipse(512, 338, 140, 120, GOLD, outline=8)
    c.ellipse(512, 282, 96, 52, GOLD_L)
    # Muzzle, nose, and the smuggest little smile.
    c.ellipse(512, 398, 76, 50, CREAM_FUR, outline=6)
    c.ellipse(512, 372, 30, 20, INK)
    c.ellipse(502, 365, 9, 6, WHITE)
    c.line(512, 390, 512, 404, 6, INK)
    c.arc(486, 398, 27, 20, 15, 150, 7, INK)
    c.arc(538, 398, 27, 20, 30, 165, 7, INK)
    # Eyes serenely closed, brows raised in innocence.
    c.arc(452, 330, 34, 22, 20, 160, 9, INK)
    c.arc(572, 330, 34, 22, 20, 160, 9, INK)
    c.arc(452, 306, 36, 20, 200, 330, 7, GOLD_D)
    c.arc(572, 306, 36, 20, 210, 340, 7, GOLD_D)
    c.ellipse(416, 384, 26, 15, PINK)
    c.ellipse(608, 384, 26, 15, PINK)
    # One tuft of fluff on the head, worn as a halo. It knows nothing.
    c.arc(512, 196, 88, 22, 0, 360, 10, (214, 164, 64))
    c.blob(512, 222, 42, 26, FLUFF, outline=5, bumps=6, seed=1.4)
    # Fluff stuck in the chest fur, unnoticed by the defendant.
    c.blob(448, 616, 30, 20, FLUFF, outline=4, bumps=5, seed=0.3)
    c.blob(588, 640, 26, 18, FLUFF, outline=4, bumps=5, seed=2.4)


def foreground(c):
    # Fluff drifts burying the sofa base and spilling to the floor.
    for x, y, rx, ry, s in ((238, 828, 150, 52, 0.8), (786, 828, 150, 52, 1.7),
                            (512, 856, 210, 56, 2.5), (120, 884, 110, 40, 0.2),
                            (904, 884, 110, 40, 1.2)):
        c.blob(x, y, rx, ry, FLUFF, outline=6, bumps=8, seed=s)
    c.blob(512, 770, 170, 58, FLUFF, outline=6, bumps=8, seed=0.5)
    # The two torn cushion halves, burst seams facing the viewer.
    c.poly([(128, 742), (292, 706), (330, 788), (176, 836), (118, 800)], SOFA_L)
    c.poly([(896, 742), (732, 706), (694, 788), (848, 836), (906, 800)], SOFA_L)
    for pts in ([(150, 758), (196, 732), (228, 764), (272, 734), (308, 768)],
                [(874, 758), (828, 732), (796, 764), (752, 734), (716, 768)]):
        for a, b in zip(pts, pts[1:]):
            c.line(a[0], a[1], b[0], b[1], 11, WHITE)
            c.line(a[0], a[1], b[0], b[1], 5, INK)
    # Incense bowl: the meditation was clearly well established.
    c.line(492, 824, 478, 768, 7, (120, 78, 48))
    c.line(512, 824, 512, 760, 7, (120, 78, 48))
    c.line(532, 824, 546, 768, 7, (120, 78, 48))
    c.ellipse(478, 766, 7, 7, (232, 96, 52))
    c.ellipse(512, 758, 7, 7, (232, 96, 52))
    c.ellipse(546, 766, 7, 7, (232, 96, 52))
    smoke = (170, 168, 176)
    c.arc(500, 716, 26, 40, 90, 330, 8, smoke)
    c.arc(528, 656, 24, 38, 200, 470, 8, smoke)
    c.poly([(452, 824), (572, 824), (540, 872), (484, 872)], SAGE)
    c.line(452, 824, 572, 824, 10, INK)
    c.ellipse(512, 846, 16, 10, WHITE)
    # Editorial caption banner: the official statement.
    c.rect(0, 918, 1024, 1024, INK)
    draw_text(c, 512, 940, "I WAS MEDITATING.", 9, WHITE)


def write_png(c, path):
    raw = bytearray()
    buf = c.buf
    for y in range(1024):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for ch in range(3):
                raw.append((buf[i0 + ch] + buf[i0 + 3 + ch] +
                            buf[i1 + ch] + buf[i1 + 3 + ch]) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    c = Canvas()
    draw_room(c)
    draw_sofa(c)
    fluff_field(c)
    draw_dog(c)
    foreground(c)
    out = "/output/entry.png"
    if not os.path.isdir("/output"):
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    size = write_png(c, out)
    print(f"wrote {out} 1024x1024 {size} bytes")


if __name__ == "__main__":
    main()
