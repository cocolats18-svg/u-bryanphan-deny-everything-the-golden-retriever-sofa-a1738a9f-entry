#!/usr/bin/env python3
"""Deny Everything: a golden retriever, an exploded cushion, total innocence.
Pure-stdlib rasterizer + PNG encoder. Deterministic. Writes entry.png to
MAKEFUN_OUTPUT_DIR (or /output)."""
import math, os, struct, zlib

W = H = 1024
px = bytearray(W * H * 3)

def C(hexs):
    return bytes.fromhex(hexs)

INK    = C("2b2118")
WALL   = C("f6e3bd")
WALL2  = C("eed3a3")
FLOOR  = C("b97a4e")
RUG    = C("a63d40")
RUG2   = C("c4554d")
TEAL   = C("147d78")
TEAL_D = C("0d5c5e")
TEAL_L = C("2a9d94")
GOLD   = C("e8a83e")
GOLD_D = C("c67f24")
GOLD_L = C("f7c65c")
CREAM  = C("fff3d6")
FLUFF  = C("ffffff")
FLUFF_S= C("dfe9ee")
PINK   = C("e88ca0")
RED    = C("c0392b")

def put(x, y, col):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i+3] = col

def fill_all(col):
    px[:] = col * (W * H)

def rect(x0, y0, x1, y1, col):
    x0, x1 = max(0, int(x0)), min(W, int(x1))
    y0, y1 = max(0, int(y0)), min(H, int(y1))
    row = col * max(0, x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        px[i:i+len(row)] = row

def ellipse(cx, cy, rx, ry, col, rot=0.0):
    r = max(rx, ry) + 2
    ca, sa = math.cos(rot), math.sin(rot)
    for y in range(int(cy-r), int(cy+r)+1):
        for x in range(int(cx-r), int(cx+r)+1):
            dx, dy = x-cx, y-cy
            u = dx*ca + dy*sa
            v = -dx*sa + dy*ca
            if (u/rx)**2 + (v/ry)**2 <= 1.0:
                put(x, y, col)

def ell_o(cx, cy, rx, ry, col, ow=7, rot=0.0, outline=INK):
    ellipse(cx, cy, rx+ow, ry+ow, outline, rot)
    ellipse(cx, cy, rx, ry, col, rot)

def rrect(x0, y0, x1, y1, r, col):
    rect(x0+r, y0, x1-r, y1, col)
    rect(x0, y0+r, x1, y1-r, col)
    for cx, cy in ((x0+r, y0+r), (x1-r, y0+r), (x0+r, y1-r), (x1-r, y1-r)):
        ellipse(cx, cy, r, r, col)

def rrect_o(x0, y0, x1, y1, r, col, ow=8):
    rrect(x0-ow, y0-ow, x1+ow, y1+ow, r+ow, INK)
    rrect(x0, y0, x1, y1, r, col)

def poly(pts, col):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys))+1):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i+1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y-y1) * (x2-x1) / (y2-y1))
        nodes.sort()
        for i in range(0, len(nodes)-1, 2):
            rect(nodes[i], y, nodes[i+1]+1, y+1, col)

def poly_o(pts, col, ow=6):
    # outline by stroking edges thick, then fill
    for i in range(len(pts)):
        line(pts[i], pts[(i+1) % len(pts)], ow*2, INK)
    poly(pts, col)

def line(p, q, w, col):
    r = w/2 + 1
    x0, x1 = int(min(p[0], q[0])-r), int(max(p[0], q[0])+r)
    y0, y1 = int(min(p[1], q[1])-r), int(max(p[1], q[1])+r)
    dx, dy = q[0]-p[0], q[1]-p[1]
    L2 = dx*dx + dy*dy or 1
    for y in range(y0, y1+1):
        for x in range(x0, x1+1):
            t = max(0.0, min(1.0, ((x-p[0])*dx + (y-p[1])*dy) / L2))
            ex, ey = p[0]+t*dx-x, p[1]+t*dy-y
            if ex*ex + ey*ey <= (w/2)**2:
                put(x, y, col)

def polyline(pts, w, col):
    for i in range(len(pts)-1):
        line(pts[i], pts[i+1], w, col)

def arc(cx, cy, rx, ry, a0, a1, w, col):
    steps = 60
    prev = None
    for i in range(steps+1):
        a = a0 + (a1-a0)*i/steps
        p = (cx+rx*math.cos(a), cy+ry*math.sin(a))
        if prev:
            line(prev, p, w, col)
        prev = p

def cloud(cx, cy, s, col=FLUFF, shade=FLUFF_S, ow=5):
    """A puff of cushion stuffing: overlapping outlined circles."""
    blobs = [(-0.9, 0.15, 0.55), (-0.45, -0.25, 0.7), (0.05, -0.4, 0.8),
             (0.55, -0.2, 0.68), (0.95, 0.15, 0.52), (0.0, 0.2, 0.85)]
    for dx, dy, r in blobs:
        ellipse(cx+dx*s, cy+dy*s, r*s+ow, r*s*0.82+ow, INK)
    for dx, dy, r in blobs:
        ellipse(cx+dx*s, cy+dy*s, r*s, r*s*0.82, col)
    # soft shading crescents
    for dx, dy, r in blobs[::2]:
        arc(cx+dx*s, cy+dy*s+4, r*s*0.62, r*s*0.42, 0.25, 2.4, 4, shade)

# ---- tiny 5x7 bitmap font (only glyphs used) ----
FONT = {
 'A':"01110 10001 10001 11111 10001 10001 10001",
 'B':"11110 10001 10001 11110 10001 10001 11110",
 'C':"01110 10001 10000 10000 10000 10001 01110",
 'E':"11111 10000 10000 11110 10000 10000 11111",
 'F':"11111 10000 10000 11110 10000 10000 10000",
 'H':"10001 10001 10001 11111 10001 10001 10001",
 'I':"01110 00100 00100 00100 00100 00100 01110",
 'L':"10000 10000 10000 10000 10000 10000 11111",
 'M':"10001 11011 10101 10101 10001 10001 10001",
 'N':"10001 11001 10101 10011 10001 10001 10001",
 'O':"01110 10001 10001 10001 10001 10001 01110",
 'R':"11110 10001 10001 11110 10100 10010 10001",
 'S':"01111 10000 10000 01110 00001 00001 11110",
 'T':"11111 00100 00100 00100 00100 00100 00100",
 'V':"10001 10001 10001 10001 10001 01010 00100",
 'W':"10001 10001 10001 10101 10101 10101 01010",
 'Y':"10001 10001 01010 00100 00100 00100 00100",
 '.':"00000 00000 00000 00000 00000 01100 01100",
 "'":"00100 00100 01000 00000 00000 00000 00000",
 ' ':"00000 00000 00000 00000 00000 00000 00000",
}
def text(s, cx, cy, scale, col=INK):
    w = len(s) * 6 * scale - scale
    x = cx - w/2
    for ch in s:
        rows = FONT[ch].split()
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == '1':
                    rect(x+rx*scale, cy+ry*scale, x+(rx+1)*scale, cy+(ry+1)*scale, col)
        x += 6*scale

def draw():
    fill_all(WALL)
    # wallpaper stripes + floor
    for x in range(0, W, 128):
        rect(x, 0, x+56, 812, WALL2)
    rect(0, 812, W, H, FLOOR)
    line((0, 812), (W, 812), 8, INK)
    for x in range(-200, W, 220):
        line((x, H), (x+130, 812), 4, C("9c6338"))
    ellipse(512, 928, 430, 78, RUG)
    ellipse(512, 928, 372, 60, RUG2)
    ellipse(512, 928, 300, 42, RUG)

    # crooked picture frame (right) with a paw print; clock knocked askew (left top is bubble)
    poly_o([(812, 96), (962, 72), (978, 222), (828, 248)], C("fff8e7"), 7)
    poly([(812, 96), (962, 72), (978, 222), (828, 248)], C("fff8e7"))
    ellipse(895, 178, 34, 27, GOLD_D, 0.2)
    for dx, dy in ((-42, -34), (-15, -46), (14, -46), (40, -32)):
        ellipse(895+dx, 178+dy, 13, 17, GOLD_D, dx/90)

    # ---------- SOFA ----------
    # back
    rrect_o(96, 352, 928, 700, 70, TEAL, 9)
    # back cushion seams (sides intact)
    line((300, 380), (300, 640), 6, TEAL_D)
    line((724, 380), (724, 640), 6, TEAL_D)
    for cx in (198, 826):
        for cy in (470, 580):
            ellipse(cx, cy, 13, 13, TEAL_D)
    # explosion halo of stuffing behind the dog
    for ang in range(0, 360, 24):
        a = math.radians(ang)
        cx, cy = 512+math.cos(a)*255, 545+math.sin(a)*215
        if cy < 760:
            cloud(cx, cy, 62)
    # seat base + side cushions
    rrect_o(96, 648, 928, 812, 46, TEAL_D, 9)
    rrect_o(128, 618, 356, 716, 34, TEAL_L, 7)
    rrect_o(668, 618, 896, 716, 34, TEAL_L, 7)
    # arms
    rrect_o(58, 500, 196, 800, 58, TEAL, 9)
    rrect_o(828, 500, 966, 800, 58, TEAL, 9)
    ellipse(127, 520, 62, 34, TEAL_L)
    ellipse(897, 520, 62, 34, TEAL_L)
    # little wooden feet
    for x in (150, 850):
        poly_o([(x-26, 812), (x+26, 812), (x+16, 862), (x-16, 862)], C("7a4a26"), 5)

    # torn centre cushion: jagged fabric flaps around a stuffing crater
    poly_o([(330, 700), (420, 636), (470, 692), (540, 630), (600, 694),
            (690, 640), (700, 724), (330, 724)], TEAL_L, 6)
    poly([(356, 712), (440, 662), (512, 706), (590, 660), (668, 712),
          (640, 730), (390, 730)], C("0a4a4d"))

    # ---------- DOG (sitting proudly in the crater) ----------
    # tail thumping happily, sticking out right with fluff on the tip
    polyline([(700, 730), (828, 664), (902, 548)], 64, INK)
    polyline([(700, 730), (828, 664), (902, 548)], 46, GOLD)
    polyline([(852, 606), (902, 548)], 30, GOLD_L)  # feathery pale tip
    arc(902, 548, 74, 74, -1.5, -0.35, 7, INK)   # wag motion
    arc(902, 548, 102, 102, -1.5, -0.35, 7, INK)
    # haunches
    ell_o(512, 716, 252, 128, GOLD, 9)
    ell_o(318, 736, 104, 84, GOLD, 8, rot=0.35)
    ell_o(706, 736, 104, 84, GOLD, 8, rot=-0.35)
    # body, chest held high
    ell_o(512, 560, 196, 218, GOLD, 9)
    ellipse(512, 596, 118, 158, CREAM)
    # soft chest-fur scallops
    for y in range(540, 700, 52):
        arc(472, y, 42, 26, 0.15, math.pi-0.15, 5, C("e8d3a8"))
        arc(552, y, 42, 26, 0.15, math.pi-0.15, 5, C("e8d3a8"))
    # red collar with a gold tag: a good boy, allegedly
    arc(512, 452, 150, 92, 0.35, math.pi-0.35, 30, INK)
    arc(512, 452, 150, 92, 0.35, math.pi-0.35, 20, RED)
    ell_o(512, 552, 24, 24, GOLD_L, 5)
    ellipse(512, 552, 9, 7, GOLD_D)
    # front legs planted either side, paws resting ON piles of fluff like a throne
    for sx in (-1, 1):
        polyline([(512+sx*128, 620), (512+sx*168, 782)], 86, INK)
        polyline([(512+sx*128, 620), (512+sx*168, 782)], 66, GOLD)
    cloud(330, 812, 74)
    cloud(694, 812, 74)
    for sx in (-1, 1):
        ell_o(512+sx*176, 796, 66, 38, GOLD_L, 7)
        for t in (-30, 0, 30):
            line((512+sx*176+t, 772), (512+sx*176+t, 800), 6, INK)
    # ears: broad retriever flaps, utterly unbothered
    ell_o(340, 368, 82, 128, GOLD_D, 8, rot=0.28)
    ell_o(684, 368, 82, 128, GOLD_D, 8, rot=-0.28)
    ellipse(352, 392, 42, 88, C("a96a1c"), 0.28)
    ellipse(672, 392, 42, 88, C("a96a1c"), -0.28)
    # head held high
    ell_o(512, 336, 190, 162, GOLD, 9)
    ellipse(512, 252, 128, 74, GOLD_L)          # sunny crown
    # muzzle
    ell_o(512, 428, 104, 76, CREAM, 7)
    ell_o(512, 392, 44, 32, INK, 0)
    ellipse(496, 380, 15, 9, C("6b5a4a"), -0.4)  # nose shine
    # smug smirk, curling up on one side
    polyline([(512, 424), (512, 450), (552, 470), (598, 446)], 11, INK)
    polyline([(512, 450), (474, 464), (448, 450)], 11, INK)
    # a tell-tale wisp of fluff stuck to the corner of the mouth
    cloud(606, 442, 26)
    # eyes: wide, innocent, and pointed firmly away from the accuser
    for sx in (-1, 1):
        ex = 512 + sx*80
        ell_o(ex, 326, 36, 40, FLUFF, 6)
        ellipse(ex+17, 330, 16, 20, INK)         # pupil glancing right
        ellipse(ex+23, 322, 6, 7, FLUFF)
        # one smug upper-lid line
        arc(ex, 326, 38, 42, math.pi*1.08, math.pi*1.72, 9, INK)
        # raised innocent eyebrow
        arc(ex, 292, 42, 24, math.pi*1.15, math.pi*1.85, 11, INK)
    # blush of pure innocence
    ellipse(392, 410, 30, 17, PINK)
    ellipse(632, 410, 30, 17, PINK)
    # one small puff of fluff perched on the crown, worn like a hat
    cloud(586, 182, 42)

    # ---------- FLUFF EVERYWHERE ----------
    for cx, cy, s in [(150, 330, 46), (884, 330, 50), (210, 470, 40),
                      (826, 452, 42), (120, 640, 44), (912, 626, 40),
                      (262, 268, 34), (772, 252, 36), (512, 120, 30)]:
        cloud(cx, cy, s)
    # drifts on the floor + a trail of paw prints in fluff
    cloud(196, 884, 88); cloud(828, 888, 92); cloud(512, 892, 70)
    for i, (x, y) in enumerate([(300, 940), (392, 972), (640, 972), (724, 940)]):
        ellipse(x, y, 26, 19, FLUFF)
        for dx in (-24, 0, 24):
            ellipse(x+dx, y-24, 9, 12, FLUFF)
    # floating single puffs
    for x, y, r in [(180, 180, 20), (700, 140, 16), (920, 470, 18),
                    (96, 452, 15), (330, 120, 14), (640, 84, 13)]:
        ell_o(x, y, r, r*0.8, FLUFF, 4)
    # chewed cushion tag dangling from the left arm
    line((150, 640), (128, 700), 5, INK)
    poly_o([(70, 700), (188, 692), (196, 762), (104, 776), (78, 742)], CREAM, 5)
    text("NEVER", 133, 708, 3)
    text("CHEW", 133, 734, 3, RED)

    # torn cushion flaps in front of the haunches: the smoking gun, sat upon
    poly_o([(238, 800), (316, 748), (372, 796), (438, 752), (472, 814),
            (300, 830)], TEAL_L, 6)
    poly_o([(786, 800), (708, 748), (652, 796), (586, 752), (552, 814),
            (724, 830)], TEAL, 6)
    for x0, x1 in ((300, 430), (594, 724)):      # burst cross-stitching
        for i in range(5):
            x = x0 + i*(x1-x0)/4
            line((x-9, 796), (x+9, 778), 5, CREAM)
            line((x-9, 778), (x+9, 796), 5, CREAM)
    cloud(512, 824, 52)
    # front paws planted back on top of the wreckage, like a throne
    for sx in (-1, 1):
        cloud(512+sx*182, 820, 56)
        ell_o(512+sx*176, 796, 62, 36, GOLD_L, 7)
        for t in (-28, 0, 28):
            line((512+sx*176+t, 774), (512+sx*176+t, 800), 6, INK)

    # ---------- SPEECH BUBBLE ----------
    poly_o([(352, 182), (424, 272), (462, 168)], FLUFF, 6)  # tail
    rrect_o(28, 30, 472, 202, 42, FLUFF, 8)
    text("I HAVE NEVER SEEN", 250, 54, 4)
    text("THIS SOFA BEFORE", 250, 102, 4)
    text("IN MY LIFE.", 250, 150, 4)

def png_bytes():
    raw = b"".join(b"\x00" + bytes(px[y*W*3:(y+1)*W*3]) for y in range(H))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))

def main():
    draw()
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "entry.png"), "wb") as f:
        f.write(png_bytes())

if __name__ == "__main__":
    main()
