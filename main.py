"""The 3 A.M. Egg Escape: one PNG, drawn with the standard library only.

A runaway egg sprints out of its sleeping carton toward the fridge-door
light, red sneakers on, suitcase in hand, while the wall clock reads 3:00.
Rendered at 2x and box-downsampled for smooth edges; fully deterministic.
"""
import math
import os
import struct
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS
px = bytearray(W * H * 3)


def blend(i, c, a):
    px[i] = int(px[i] * (1 - a) + c[0] * a)
    px[i + 1] = int(px[i + 1] * (1 - a) + c[1] * a)
    px[i + 2] = int(px[i + 2] * (1 - a) + c[2] * a)


def put(x, y, c, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            px[i], px[i + 1], px[i + 2] = c
        else:
            blend(i, c, a)


def rect(x0, y0, x1, y1, c, a=1.0):
    x0, y0 = max(0, int(x0 * SS)), max(0, int(y0 * SS))
    x1, y1 = min(W, int(x1 * SS)), min(H, int(y1 * SS))
    row = bytes(c) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        if a >= 1.0:
            px[i:i + len(row)] = row
        else:
            for x in range(x0, x1):
                blend((y * W + x) * 3, c, a)


def poly(pts, c, a=1.0):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        nodes = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                nodes.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            xa, xb = max(0, int(nodes[k])), min(W - 1, int(nodes[k + 1]))
            if a >= 1.0:
                i = (y * W + xa) * 3
                px[i:i + (xb - xa + 1) * 3] = bytes(c) * (xb - xa + 1)
            else:
                for x in range(xa, xb + 1):
                    blend((y * W + x) * 3, c, a)


def ellipse(cx, cy, rx, ry, c, a=1.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = max(0, int(cy - ry)), min(H - 1, int(cy + ry))
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        xa, xb = max(0, int(cx - dx)), min(W - 1, int(cx + dx))
        if a >= 1.0:
            i = (y * W + xa) * 3
            px[i:i + (xb - xa + 1) * 3] = bytes(c) * (xb - xa + 1)
        else:
            for x in range(xa, xb + 1):
                blend((y * W + x) * 3, c, a)


def line(x1, y1, x2, y2, w, c, a=1.0):
    # capsule: distance-to-segment test inside the bounding box
    r = w * SS / 2
    ax, ay, bx, by = x1 * SS, y1 * SS, x2 * SS, y2 * SS
    x0, x9 = int(min(ax, bx) - r - 1), int(max(ax, bx) + r + 1)
    y0, y9 = int(min(ay, by) - r - 1), int(max(ay, by) + r + 1)
    dx, dy = bx - ax, by - ay
    ll = dx * dx + dy * dy or 1
    for y in range(max(0, y0), min(H - 1, y9) + 1):
        for x in range(max(0, x0), min(W - 1, x9) + 1):
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / ll))
            ex, ey = ax + t * dx - x, ay + t * dy - y
            if ex * ex + ey * ey <= r * r:
                put(x, y, c, a)


def rrect(x0, y0, x1, y1, r, c, a=1.0):
    rect(x0 + r, y0, x1 - r, y1, c, a)
    rect(x0, y0 + r, x1, y1 - r, c, a)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, c, a)


def egg_pts(cx, cy, rx, ry, lean=0.0):
    pts = []
    for i in range(72):
        t = i / 72 * 2 * math.pi
        # narrower at the top, fuller at the bottom: an egg, not an oval
        wdt = 1.0 - 0.22 * math.cos(t)
        x = cx + rx * math.sin(t) * wdt + lean * (-math.cos(t))
        y = cy - ry * math.cos(t)
        pts.append((x, y))
    return pts


INK = (24, 32, 44)
CREAM = (255, 246, 226)
RED = (226, 54, 62)
DARKRED = (168, 32, 44)


def background():
    # back wall: vertical gradient, deep teal night
    for y in range(1024):
        t = y / 1024
        c = (int(16 + 14 * t), int(42 + 22 * t), int(62 + 26 * t))
        rect(0, y, 1024, y + 1, c)
    # side walls catching a little light
    poly([(0, 0), (86, 60), (86, 964), (0, 1024)], (44, 78, 98))
    poly([(1024, 0), (938, 60), (938, 964), (1024, 1024)], (58, 92, 110))
    rect(0, 0, 1024, 58, (36, 68, 88))
    # door light: warm wedge pouring in from the right
    poly([(1024, 120), (1024, 920), (520, 800), (640, 260)],
         (255, 214, 130), 0.30)
    poly([(1024, 210), (1024, 850), (660, 760), (740, 320)],
         (255, 226, 160), 0.30)
    rect(986, 90, 1024, 950, (255, 238, 190))
    rect(972, 90, 986, 950, (214, 180, 120))
    # shelves
    for sy in (352, 852):
        rect(86, sy, 938, sy + 16, (150, 190, 205))
        rect(86, sy + 16, 938, sy + 26, (70, 110, 132))
    rect(86, 964, 938, 1024, (28, 56, 76))
    # bulb glow on the ceiling
    for r, a in ((150, 0.10), (105, 0.14), (66, 0.20)):
        ellipse(700, 96, r, r * 0.72, (255, 224, 150), a)
    ellipse(700, 84, 34, 26, (255, 240, 190))
    ellipse(700, 84, 34, 26, INK, 0.0)
    rrect(678, 48, 722, 66, 6, (120, 140, 155))


def shelf_props():
    # muted back-shelf food so the hero pops: milk, jam, cheese
    # milk carton
    poly([(150, 352), (150, 238), (196, 196), (242, 238), (242, 352)],
         (196, 216, 228))
    poly([(150, 238), (196, 196), (242, 238)], (120, 170, 205))
    rect(150, 286, 242, 316, (120, 170, 205))
    ellipse(196, 262, 17, 17, (240, 248, 252))
    # jam jar
    rrect(292, 252, 372, 352, 16, (150, 52, 72))
    rect(292, 252, 372, 278, (196, 84, 96))
    rrect(306, 292, 358, 334, 8, (238, 222, 200))
    ellipse(332, 313, 13, 13, (190, 60, 84))
    # cheese wedge, asleep under a rind blanket
    poly([(420, 352), (560, 352), (560, 268)], (232, 178, 84))
    for cx, cy, r in ((512, 322, 17), (548, 296, 12), (478, 338, 11)):
        ellipse(cx, cy, r, r, (198, 140, 56))
    # pickle jar far right, dim
    rrect(796, 222, 892, 352, 18, (84, 128, 92))
    rect(796, 222, 892, 248, (60, 96, 70))
    for cx in (826, 862):
        ellipse(cx, 300, 17, 44, (110, 162, 104))


def clock():
    ellipse(168, 150, 74, 74, INK)
    ellipse(168, 150, 64, 64, CREAM)
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        ellipse(168 + 50 * math.sin(a), 150 - 50 * math.cos(a), 5, 5, INK)
    line(168, 150, 168, 104, 11, INK)          # minute hand: twelve
    line(168, 150, 208, 150, 13, RED)          # hour hand: three
    ellipse(168, 150, 9, 9, INK)


def carton():
    # open egg carton, left, on the lower shelf; siblings asleep inside
    ellipse(212, 856, 190, 26, (10, 26, 38), 0.45)
    # lid flung open behind
    poly([(58, 700), (44, 556), (120, 520), (150, 690)], (168, 142, 112))
    poly([(150, 690), (120, 520), (330, 520), (366, 690)], (188, 160, 126))
    # sleeping eggs peeking over the rim
    for cx, cy in ((140, 640), (232, 626), (322, 640)):
        poly(egg_pts(cx, cy, 52, 66), INK)
        poly(egg_pts(cx, cy, 45, 59), (244, 234, 214))
        # closed eyes: two calm arcs
        line(cx - 25, cy - 2, cx - 16, cy + 6, 6, INK)
        line(cx - 16, cy + 6, cx - 7, cy - 2, 6, INK)
        line(cx + 7, cy - 2, cx + 16, cy + 6, 6, INK)
        line(cx + 16, cy + 6, cx + 25, cy - 2, 6, INK)
        ellipse(cx, cy + 22, 7, 5, (214, 140, 120))
    # one empty cup where the hero used to sleep
    ellipse(232, 700, 46, 20, (120, 96, 70))
    # carton body with moulded cups
    poly([(52, 690), (372, 690), (344, 852), (80, 852)], (198, 168, 130))
    poly([(52, 690), (372, 690), (364, 736), (60, 736)], (216, 188, 148))
    for cx in (128, 212, 296):
        poly([(cx - 42, 736), (cx + 42, 736), (cx + 26, 838),
              (cx - 26, 838)], (178, 148, 112))
    # sleep marks drifting up
    for x, y, s in ((386, 548, 28), (414, 478, 38), (452, 398, 48)):
        line(x, y, x + s, y, 9, (170, 214, 235))
        line(x + s, y, x, y + s, 9, (170, 214, 235))
        line(x, y + s, x + s, y + s, 9, (170, 214, 235))


def suitcase():
    # little brown suitcase swinging behind the hero
    line(492, 612, 482, 692, 17, INK)
    rrect(380, 692, 518, 826, 22, INK)
    rrect(392, 704, 506, 814, 16, (146, 94, 58))
    rect(436, 704, 462, 814, (110, 68, 40))
    rrect(430, 676, 474, 704, 10, INK)
    ellipse(416, 744, 15, 15, (240, 196, 84))     # travel stickers
    ellipse(486, 782, 13, 13, (96, 178, 196))
    poly([(484, 726), (498, 744), (470, 744)], (226, 120, 96))


def hero():
    # speed lines
    for y, x0, x1 in ((330, 356, 470), (430, 330, 452), (530, 356, 466)):
        line(x0, y, x1, y, 13, (190, 226, 242), 0.85)
    # ground shadow on the shelf
    ellipse(620, 856, 215, 30, (10, 26, 38), 0.5)
    # back leg, kicked up behind
    line(560, 726, 452, 792, 30, INK)
    line(452, 792, 418, 726, 27, INK)
    # back sneaker
    poly([(356, 700), (452, 690), (470, 736), (372, 758), (348, 730)], INK)
    poly([(364, 706), (446, 697), (458, 728), (376, 746), (358, 726)], RED)
    poly([(356, 736), (466, 724), (470, 742), (362, 758)], CREAM)
    # scarf streaming behind
    poly([(520, 400), (372, 356), (318, 410), (452, 452), (520, 470)],
         DARKRED)
    poly([(520, 430), (400, 442), (352, 500), (486, 512)], RED)
    # body: big egg, leaning into the run
    poly(egg_pts(622, 486, 168, 238, lean=26), INK)
    poly(egg_pts(622, 486, 154, 224, lean=26), CREAM)
    # warm light kissing the right side
    poly(egg_pts(664, 486, 118, 210, lean=26), (255, 226, 168), 0.55)
    poly(egg_pts(622, 486, 154, 224, lean=26), CREAM, 0.0)
    # crack of shell still worn like a cap, tilted
    poly([(540, 322), (576, 272), (606, 316), (640, 262), (672, 312),
          (706, 282), (724, 348), (640, 376), (556, 366)], INK)
    poly([(552, 322), (580, 286), (606, 324), (638, 278), (668, 320),
          (700, 298), (710, 340), (640, 362), (566, 354)],
         (255, 252, 244))
    # face: glancing back, thrilled and guilty
    ellipse(566, 452, 30, 38, (255, 255, 255))
    ellipse(566, 452, 30, 38, INK, 0.0)
    ellipse(552, 446, 14, 19, INK)
    ellipse(547, 438, 5, 7, (255, 255, 255))
    ellipse(652, 446, 30, 38, (255, 255, 255))
    ellipse(638, 440, 14, 19, INK)
    ellipse(633, 432, 5, 7, (255, 255, 255))
    line(528, 398, 586, 384, 13, INK)           # raised brows
    line(618, 380, 680, 392, 13, INK)
    # open grin
    poly([(560, 522), (668, 512), (648, 586), (588, 592)], INK)
    poly([(574, 530), (654, 522), (640, 574), (596, 578)], (122, 44, 52))
    poly([(592, 562), (638, 558), (632, 578), (600, 580)], (240, 128, 140))
    rect(576, 524, 652, 540, (255, 255, 255))
    ellipse(516, 522, 30, 19, (246, 158, 138), 0.8)   # cheeks
    ellipse(706, 510, 30, 19, (246, 158, 138), 0.8)
    # front arm pumping forward
    line(724, 560, 816, 500, 28, INK)
    ellipse(828, 492, 27, 27, INK)
    ellipse(828, 492, 20, 20, CREAM)
    # front leg reaching for the light
    line(668, 716, 764, 788, 32, INK)
    line(764, 788, 846, 772, 29, INK)
    # front sneaker, huge
    poly([(820, 724), (936, 736), (952, 792), (830, 806), (806, 762)], INK)
    poly([(828, 734), (928, 744), (940, 782), (838, 794), (818, 760)], RED)
    poly([(824, 784), (946, 778), (950, 800), (832, 808)], CREAM)
    line(862, 744, 884, 772, 9, CREAM)
    line(894, 748, 914, 774, 9, CREAM)


def sparkles():
    for cx, cy, s in ((896, 330, 26), (848, 620, 20), (930, 520, 16),
                      (520, 190, 18)):
        poly([(cx, cy - s), (cx + s // 4, cy - s // 4), (cx + s, cy),
              (cx + s // 4, cy + s // 4), (cx, cy + s),
              (cx - s // 4, cy + s // 4), (cx - s, cy),
              (cx - s // 4, cy - s // 4)], (255, 240, 190))


def write_png(path):
    # box-downsample 2x, then encode a plain RGB PNG
    out = bytearray()
    for y in range(1024):
        out.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(1024):
            i = r0 + 6 * x
            j = r1 + 6 * x
            out.append((px[i] + px[i + 3] + px[j] + px[j + 3]) // 4)
            out.append((px[i + 1] + px[i + 4] + px[j + 1] + px[j + 4]) // 4)
            out.append((px[i + 2] + px[i + 5] + px[j + 2] + px[j + 5]) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(out), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    background()
    shelf_props()
    clock()
    carton()
    hero()
    suitcase()
    sparkles()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if not os.path.isdir(out_dir):
        out_dir = "."
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
