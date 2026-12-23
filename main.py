#!/usr/bin/env python3
"""Caught red-pawed: a guilty dog beside the ruined Christmas dinner.

Pure-stdlib rasteriser. Draws at 2x and box-downscales for soft edges,
then writes a 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png
(default /output/entry.png).
"""
import math
import os
import struct
import zlib

S = 2            # supersample factor
W = H = 1024 * S
OUT = 1024


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def span(self, y, x0, x1, c):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0); x1 = min(W - 1, x1)
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, c):
        for yy in range(int(y * S), int((y + h) * S)):
            self.span(yy, int(x * S), int((x + w) * S) - 1, c)

    def ellipse(self, cx, cy, rx, ry, c, rot=0.0):
        if rot == 0.0:
            for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
                t = (yy / S - cy) / ry
                if abs(t) > 1:
                    continue
                dx = rx * math.sqrt(1 - t * t)
                self.span(yy, int((cx - dx) * S), int((cx + dx) * S), c)
        else:
            pts = []
            for i in range(72):
                a = 2 * math.pi * i / 72
                ex, ey = rx * math.cos(a), ry * math.sin(a)
                pts.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                            cy + ex * math.sin(rot) + ey * math.cos(rot)))
            self.poly(pts, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
            y = yy / S
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, int(xs[i] * S), int(xs[i + 1] * S), c)

    def line(self, x1, y1, x2, y2, w, c):
        n = max(2, int(math.hypot(x2 - x1, y2 - y1) * S / 2))
        for i in range(n + 1):
            t = i / n
            self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, w / 2, c)

    def arc(self, cx, cy, rx, ry, a0, a1, w, c):
        n = 60
        prev = None
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], w, c)
            prev = p

    def tri(self, a, b, cc, c):
        self.poly([a, b, cc], c)


# palette
INK = (58, 36, 28)
WALL = (146, 44, 44)
WALL2 = (128, 36, 38)
CREAM = (250, 238, 214)
FLOOR = (140, 92, 54)
FLOOR2 = (122, 78, 44)
GREEN = (34, 102, 58)
GREEN2 = (24, 78, 44)
GOLD = (244, 190, 64)
RED = (204, 42, 42)
DOG = (214, 154, 84)
DOG2 = (188, 122, 58)
DOGD = (146, 88, 40)
MUZZLE = (244, 205, 150)
WHITE = (255, 252, 244)
GRAVY = (122, 72, 32)
CRAN = (176, 24, 44)
PINK = (242, 140, 150)


def splat(cv, cx, cy, r, c):
    cv.ellipse(cx, cy, r, r * 0.55, c)
    for dx, dy, rr in [(-r, r * .2, .35), (r * .9, -r * .25, .3),
                       (r * .4, r * .45, .28), (-r * .5, -r * .4, .25),
                       (r * 1.5, r * .3, .18), (-r * 1.5, -r * .1, .16)]:
        cv.ellipse(cx + dx, cy + dy, r * rr, r * rr * 0.7, c)


def paw_print(cv, cx, cy, s, c, rot=0.0):
    cv.ellipse(cx, cy, 16 * s, 13 * s, c, rot)
    for dx, dy in [(-20, -14), (-7, -20), (7, -20), (20, -14)]:
        ca, sa = math.cos(rot), math.sin(rot)
        cv.ellipse(cx + (dx * ca - dy * sa) * s, cy + (dx * sa + dy * ca) * s,
                   6.5 * s, 8 * s, c, rot)


def draw(cv):
    # ---- room ----
    cv.rect(0, 0, 1024, 712, WALL)
    for x in range(0, 1024, 128):
        cv.rect(x, 0, 4, 712, WALL2)
    cv.rect(0, 690, 1024, 26, (104, 28, 30))
    cv.rect(0, 716, 1024, 308, FLOOR)
    for i, y in enumerate(range(716, 1024, 52)):
        cv.rect(0, y, 1024, 5, FLOOR2)
        for x in range((i % 2) * 180, 1024, 360):
            cv.rect(x, y, 5, 52, FLOOR2)
    # rug under dog
    cv.ellipse(380, 930, 330, 78, (116, 30, 36))
    cv.ellipse(380, 930, 296, 62, (150, 44, 44))
    cv.ellipse(380, 930, 250, 46, (116, 30, 36))

    # garland swags + lights across the top
    for gx in (170, 512, 854):
        cv.arc(gx, -60, 190, 150, 0.25, math.pi - 0.25, 26, GREEN2)
        cv.arc(gx, -60, 190, 150, 0.25, math.pi - 0.25, 15, GREEN)
        for i in range(9):
            a = 0.4 + i * (math.pi - 0.8) / 8
            lx, ly = gx + 190 * math.cos(a), -60 + 150 * math.sin(a)
            col = [GOLD, RED, (90, 180, 240), PINK][i % 4]
            cv.ellipse(lx, ly + 12, 10, 13, col)
            cv.ellipse(lx - 3, ly + 8, 3, 4, WHITE)

    # ---- crooked Christmas tree, left background ----
    cv.poly([(118, 700), (196, 700), (186, 640), (128, 640)], (96, 58, 34))
    for (cx, cy, w, h) in [(150, 600, 230, 190), (162, 470, 190, 180),
                           (176, 350, 145, 165), (190, 245, 100, 140)]:
        cv.tri((cx - w / 2, cy), (cx + w / 2, cy), (cx + 14, cy - h), GREEN2)
        cv.tri((cx - w / 2 + 14, cy - 8), (cx + w / 2 - 10, cy - 8),
               (cx + 14, cy - h + 22), GREEN)
    # crooked star
    sx, sy = 222, 128
    star = []
    for i in range(10):
        a = -math.pi / 2 + 0.55 + i * math.pi / 5
        r = 34 if i % 2 == 0 else 15
        star.append((sx + r * math.cos(a), sy + r * math.sin(a)))
    cv.poly(star, GOLD)
    for (ox, oy, oc) in [(120, 560, RED), (205, 520, GOLD), (150, 430, (90, 180, 240)),
                         (215, 400, RED), (180, 300, PINK), (120, 640, GOLD),
                         (235, 610, (90, 180, 240))]:
        cv.ellipse(ox, oy, 13, 13, oc)
        cv.ellipse(ox - 4, oy - 4, 4, 4, WHITE)
    # fallen ornaments
    for (ox, oy, oc) in [(270, 742, RED), (96, 770, GOLD), (310, 790, (90, 180, 240))]:
        cv.ellipse(ox, oy, 15, 15, oc)
        cv.ellipse(ox - 5, oy - 5, 4, 4, WHITE)

    # ---- ruined dinner table, right ----
    # fallen chair on the floor
    cv.poly([(880, 850), (990, 800), (1005, 835), (895, 888)], (96, 58, 34))
    cv.line(905, 855, 870, 930, 15, (96, 58, 34))
    cv.line(975, 815, 960, 895, 15, (96, 58, 34))
    cv.line(920, 840, 905, 770, 13, (110, 68, 40))
    cv.line(965, 822, 950, 752, 13, (110, 68, 40))
    cv.line(905, 770, 950, 752, 13, (110, 68, 40))
    # table legs + cloth front (torn, gravy-stained)
    cv.rect(610, 620, 26, 190, (96, 58, 34))
    cv.rect(945, 590, 26, 220, (96, 58, 34))
    cv.poly([(585, 600), (995, 545), (985, 760), (930, 720), (880, 775),
             (820, 725), (760, 780), (700, 730), (640, 770), (595, 725)], CREAM)
    for x in range(620, 980, 60):
        cv.line(x, 585 - (x - 620) * 0.14, x - 6, 745, 7, (232, 200, 170))
    splat(cv, 760, 690, 42, GRAVY)
    splat(cv, 905, 640, 30, CRAN)
    # tabletop
    cv.poly([(565, 545), (820, 478), (1010, 520), (995, 585), (585, 640)], WHITE)
    cv.poly([(565, 545), (820, 478), (1010, 520), (1002, 552), (590, 605)], (240, 228, 200))
    splat(cv, 700, 565, 55, GRAVY)
    splat(cv, 925, 545, 38, CRAN)
    # peas + carrot coins scattered on table and floor
    for (px, py) in [(640, 590), (675, 605), (720, 530), (880, 575), (950, 565),
                     (600, 820), (660, 870), (740, 830), (830, 880), (920, 845)]:
        cv.ellipse(px, py, 9, 9, (86, 168, 62))
        cv.ellipse(px - 3, py - 3, 3, 3, (150, 210, 110))
    for (px, py) in [(700, 600), (855, 600), (705, 900), (870, 815)]:
        cv.ellipse(px, py, 12, 8, (240, 130, 40))

    # turkey platter: nothing left but the skeleton
    cv.ellipse(800, 535, 150, 42, (196, 206, 216))
    cv.ellipse(800, 528, 132, 34, (226, 234, 242))
    cv.ellipse(800, 518, 78, 30, (232, 220, 196))          # carcass
    for i in range(5):                                       # ribs
        rx = 752 + i * 24
        cv.arc(rx, 520, 13, 26, math.pi * 1.05, math.pi * 1.95, 7, WHITE)
    cv.line(742, 512, 700, 492, 13, WHITE)                   # drumstick bones
    cv.ellipse(694, 490, 15, 12, WHITE); cv.ellipse(706, 480, 13, 11, WHITE)
    cv.line(862, 512, 902, 490, 13, WHITE)
    cv.ellipse(908, 488, 15, 12, WHITE); cv.ellipse(896, 478, 13, 11, WHITE)
    cv.ellipse(800, 498, 30, 14, (196, 130, 76))             # last scrap of meat
    # knocked-over goblet + candle, upside-down plate
    cv.poly([(640, 520), (690, 505), (700, 528), (650, 545)], (170, 40, 60))
    cv.line(688, 518, 722, 510, 7, GOLD)
    splat(cv, 735, 528, 26, (140, 26, 52))
    cv.line(955, 500, 990, 478, 16, CREAM)
    cv.ellipse(995, 474, 9, 13, GOLD)
    cv.ellipse(690, 845, 62, 20, (226, 234, 242))
    cv.ellipse(690, 838, 44, 14, (196, 206, 216))
    splat(cv, 640, 880, 48, GRAVY)
    splat(cv, 880, 915, 40, CRAN)
    # smashed pie
    cv.ellipse(575, 760, 58, 22, (170, 176, 186))
    cv.ellipse(565, 752, 46, 18, (206, 140, 70))
    cv.ellipse(620, 785, 26, 12, (206, 140, 70))

    # red paw-print trail: table -> dog
    paw_print(cv, 735, 925, 0.95, CRAN, -0.5)
    paw_print(cv, 655, 960, 1.05, CRAN, -0.4)

    # ---- the dog (foreground, centre-left) ----
    # tail thumping behind, motion arcs
    cv.arc(150, 800, 95, 70, math.pi * 0.75, math.pi * 1.45, 34, DOG2)
    for r in (120, 150):
        cv.arc(150, 800, r, r * 0.72, math.pi * 0.95, math.pi * 1.35, 7, CREAM)
    # body
    cv.ellipse(375, 775, 205, 185, INK)
    cv.ellipse(375, 768, 196, 176, DOG)
    cv.ellipse(375, 800, 120, 130, MUZZLE)                  # chest/belly
    splat(cv, 330, 735, 34, GRAVY)                           # gravy on chest
    # haunches + back paws
    cv.ellipse(215, 880, 78, 62, DOG2)
    cv.ellipse(540, 880, 78, 62, DOG2)
    cv.ellipse(205, 928, 62, 30, DOG)
    cv.ellipse(550, 928, 62, 30, DOG)
    for tx in (178, 205, 232, 523, 550, 577):
        cv.line(tx, 912, tx, 936, 6, DOGD)
    # front leg down (clean) and front leg UP, caught red-pawed
    cv.ellipse(326, 795, 42, 34, DOG)
    cv.poly([(292, 790), (360, 790), (352, 920), (300, 920)], DOG)
    cv.line(296, 800, 302, 915, 6, DOGD)
    cv.line(356, 800, 350, 915, 6, DOGD)
    cv.ellipse(326, 928, 44, 25, DOG)
    for tx in (306, 326, 346):
        cv.line(tx, 914, tx, 938, 6, DOGD)
    cv.line(465, 790, 575, 690, 62, DOG)                     # raised leg
    cv.ellipse(592, 672, 46, 52, DOG, -0.5)                  # raised paw
    cv.ellipse(592, 672, 34, 40, CRAN, -0.5)                 # ...dipped in cranberry
    for (tx, ty) in [(566, 632), (592, 624), (618, 634)]:
        cv.ellipse(tx, ty, 13, 16, CRAN)
    cv.ellipse(592, 686, 17, 13, (140, 18, 36))              # paw pad
    # drumstick bone dangling from the raised paw's side
    cv.line(630, 700, 672, 748, 14, WHITE)
    cv.ellipse(680, 756, 17, 14, WHITE); cv.ellipse(664, 764, 15, 13, WHITE)
    cv.ellipse(624, 694, 22, 16, (196, 130, 76))

    # ears: flat down, maximum guilt
    cv.ellipse(196, 470, 62, 150, DOGD, 0.28)
    cv.ellipse(200, 485, 40, 118, DOG2, 0.28)
    cv.ellipse(560, 455, 58, 138, DOGD, -0.34)
    cv.ellipse(556, 470, 37, 108, DOG2, -0.34)
    # head
    cv.ellipse(378, 468, 192, 178, INK)
    cv.ellipse(378, 460, 183, 169, DOG)
    cv.ellipse(300, 385, 70, 46, (228, 176, 106))            # forehead highlight
    # muzzle with gravy smear + cranberry on chin
    cv.ellipse(378, 565, 112, 78, MUZZLE)
    splat(cv, 315, 585, 30, GRAVY)
    splat(cv, 445, 610, 22, CRAN)
    cv.ellipse(378, 532, 42, 30, INK)                        # nose
    cv.ellipse(362, 520, 13, 9, (120, 100, 96))
    cv.line(378, 560, 378, 588, 7, INK)
    cv.arc(352, 582, 28, 18, 0.15, math.pi * 0.95, 7, INK)   # wobbly guilty mouth
    cv.arc(404, 582, 28, 18, 0.05, math.pi * 0.85, 7, INK)
    cv.ellipse(452, 600, 20, 30, PINK, -0.4)                 # tongue peeking out
    # HUGE innocent eyes, looking up-and-away from the table
    for (ex, ey) in [(292, 448), (462, 438)]:
        cv.ellipse(ex, ey, 56, 66, INK)
        cv.ellipse(ex, ey, 50, 60, WHITE)
        cv.ellipse(ex - 22, ey - 26, 21, 25, (40, 26, 22))   # pupils: far corner
        cv.ellipse(ex - 29, ey - 36, 7, 9, WHITE)
        cv.ellipse(ex - 14, ey - 14, 4, 5, WHITE)
    # raised, pleading eyebrows
    cv.arc(292, 380, 54, 32, math.pi * 1.1, math.pi * 1.9, 16, INK)
    cv.arc(462, 370, 54, 32, math.pi * 1.1, math.pi * 1.9, 16, INK)
    # sweat drops of pure innocence
    for (dx, dy) in [(168, 360), (592, 330), (620, 420)]:
        cv.tri((dx - 13, dy + 16), (dx + 13, dy + 16), (dx, dy - 22), (120, 195, 240))
        cv.ellipse(dx, dy + 16, 13, 12, (120, 195, 240))
    # Santa hat, knocked crooked
    cv.poly([(255, 305), (445, 265), (545, 150), (585, 220), (500, 312), (455, 328)], RED)
    cv.poly([(255, 305), (445, 265), (455, 328), (285, 350)], (176, 30, 36))
    cv.ellipse(352, 314, 122, 27, WHITE, -0.16)
    cv.ellipse(578, 233, 36, 36, WHITE)
    cv.ellipse(565, 220, 12, 12, (232, 228, 220))


def encode_png(cv):
    # box downscale 2x -> 1024
    raw = bytearray()
    px = cv.px
    for y in range(OUT):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(OUT):
            i0 = r0 + 2 * x * 3
            i1 = r1 + 2 * x * 3
            for ch in range(3):
                raw.append((px[i0 + ch] + px[i0 + 3 + ch] +
                            px[i1 + ch] + px[i1 + 3 + ch] + 2) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    cv = Canvas()
    draw(cv)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(encode_png(cv))
    print(path)


if __name__ == "__main__":
    main()
