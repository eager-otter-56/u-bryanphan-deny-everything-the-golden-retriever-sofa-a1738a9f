#!/usr/bin/env python3
"""Deny Everything: a golden retriever sits proudly in an exploded sofa
cushion, pretending nothing happened. Pure-stdlib deterministic rasteriser:
draws flat cartoon shapes with scanline fills at 2x, box-downsamples to
1024x1024, writes PNG via zlib/struct. No network, no randomness."""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = H = 1024
SW, SH = W * SS, H * SS
fb = bytearray(SW * SH * 3)

# palette
INK = (38, 34, 30)
WALL = (246, 231, 199)
WALL_SH = (238, 218, 178)
FLOOR = (196, 138, 90)
FLOOR_D = (172, 116, 72)
RUG = (176, 74, 58)
RUG_IN = (198, 102, 78)
SOFA = (31, 122, 114)
SOFA_L = (44, 146, 136)
SOFA_D = (22, 94, 88)
GOLD = (232, 163, 61)
GOLD_D = (201, 122, 36)
GOLD_L = (244, 190, 96)
CREAM = (252, 240, 214)
FLUFF = (255, 253, 245)
FLUFF_SH = (222, 212, 188)
WHITE = (255, 255, 255)


def _span(y, x0, x1, col):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0)
    x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    fb[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, col):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        _span(y, int(x0 * SS), int(x1 * SS), col)


def ellipse(cx, cy, rx, ry, col):
    cyi, ryi = cy * SS, ry * SS
    for y in range(int(cyi - ryi), int(cyi + ryi) + 1):
        t = (y - cyi) / ryi
        if abs(t) > 1:
            continue
        dx = rx * SS * math.sqrt(1 - t * t)
        _span(y, int(cx * SS - dx), int(cx * SS + dx), col)


def ellipse_o(cx, cy, rx, ry, col, ow=5):
    """Ellipse with ink outline."""
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, col)


def polygon(pts, col):
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(p)
        for i in range(n):
            x0, y0 = p[i]
            x1, y1 = p[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(xs[i]), int(xs[i + 1]), col)


def stroke(pts, r, col, closed=False):
    """Thick polyline: stamp circles along each segment."""
    seq = list(pts) + ([pts[0]] if closed else [])
    for (x0, y0), (x1, y1) in zip(seq, seq[1:]):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / (r * 0.5)))
        for s in range(steps + 1):
            t = s / steps
            ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, col)


def rrect(x0, y0, x1, y1, rad, col, outline=0):
    if outline:
        rrect(x0 - outline, y0 - outline, x1 + outline, y1 + outline,
              rad + outline, INK)
    rect(x0 + rad, y0, x1 - rad, y1, col)
    rect(x0, y0 + rad, x1, y1 - rad, col)
    for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                   (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
        ellipse(cx, cy, rad, rad, col)


def blob(cx, cy, r, col=FLUFF, shadow=True):
    """A puff of cushion stuffing: cluster of circles."""
    bumps = [(0, 0, 1.0), (-0.62, 0.18, 0.62), (0.62, 0.15, 0.66),
             (-0.3, -0.42, 0.6), (0.34, -0.4, 0.58), (0, 0.42, 0.7)]
    if shadow:
        for dx, dy, s in bumps:
            ellipse(cx + dx * r, cy + dy * r + 4, r * s + 4, r * s * 0.82 + 4,
                    FLUFF_SH)
    for dx, dy, s in bumps:
        ellipse(cx + dx * r, cy + dy * r, r * s, r * s * 0.82, col)


# tiny stroke font, unit box, y down
FONT = {
    "W": [[(0, 0), (0.24, 1), (0.5, 0.32), (0.76, 1), (1, 0)]],
    "H": [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, 0.5), (1, 0.5)]],
    "A": [[(0, 1), (0.5, 0), (1, 1)], [(0.24, 0.62), (0.76, 0.62)]],
    "T": [[(0, 0), (1, 0)], [(0.5, 0), (0.5, 1)]],
    "?": [[(0.18, 0.22), (0.38, 0.02), (0.68, 0.02), (0.86, 0.2),
           (0.82, 0.42), (0.52, 0.58), (0.52, 0.74)]],
}


def text(s, cx, cy, size, col=INK):
    w = size * 0.72
    total = w * len(s) + size * 0.22 * (len(s) - 1)
    x = cx - total / 2
    for ch in s:
        for seg in FONT[ch]:
            stroke([(x + px * w, cy - size / 2 + py * size) for px, py in seg],
                   size * 0.085, col)
        if ch == "?":
            ellipse(x + 0.52 * w, cy + size * 0.46, size * 0.09,
                    size * 0.09, col)
        x += w + size * 0.22


def scene():
    # room
    rect(0, 0, W, H, WALL)
    rect(0, 742, W, H, FLOOR)
    for i in range(6):
        rect(0, 782 + i * 44, W, 786 + i * 44, FLOOR_D)
    rect(0, 730, W, 744, WALL_SH)
    ellipse(512, 898, 452, 108, RUG)
    ellipse(512, 898, 392, 84, RUG_IN)

    # crooked picture frame, top-left, fluff stuck to it
    fr = [(86, 96), (286, 74), (302, 224), (102, 248)]
    polygon(fr, INK)
    polygon([(104, 112), (272, 94), (284, 210), (118, 230)], (168, 205, 220))
    polygon([(118, 230), (180, 150), (232, 196), (262, 160), (284, 210)],
            (96, 150, 104))
    ellipse(246, 128, 22, 22, (250, 214, 92))
    blob(292, 96, 30)

    # sofa
    rrect(118, 288, 906, 648, 56, SOFA, outline=6)          # back
    rrect(150, 318, 492, 600, 40, SOFA_L)                   # back cushions
    rrect(532, 318, 874, 600, 40, SOFA_L)
    stroke([(512, 330), (512, 596)], 4, SOFA_D)
    rrect(104, 612, 920, 806, 36, SOFA_D, outline=6)        # seat base
    rrect(58, 452, 216, 796, 52, SOFA, outline=6)           # arms
    rrect(808, 452, 966, 796, 52, SOFA, outline=6)
    ellipse(137, 470, 66, 30, SOFA_L)
    ellipse(887, 470, 66, 30, SOFA_L)
    rect(150, 800, 186, 848, INK)                           # legs
    rect(838, 800, 874, 848, INK)

    # torn cushion cover draped on left arm, stuffing spilling
    polygon([(70, 470), (200, 452), (216, 560), (150, 520), (120, 586),
             (84, 528)], SOFA_D)
    blob(150, 520, 44)
    blob(112, 612, 34)

    # exploded centre cushion: fabric flaps + fluff mound
    for pts in ([(250, 690), (392, 612), (380, 716), (300, 742)],
                [(774, 690), (632, 612), (644, 716), (724, 742)],
                [(330, 760), (452, 690), (470, 790), (380, 806)],
                [(694, 760), (572, 690), (554, 790), (644, 806)]):
        polygon(pts, SOFA_D)
        stroke(pts, 4, INK, closed=True)
    ellipse(512, 716, 318, 118, FLUFF_SH)
    ellipse(512, 704, 318, 118, FLUFF)
    for cx, cy, r in ((252, 700, 62), (356, 742, 74), (512, 762, 84),
                      (668, 742, 74), (772, 700, 62), (300, 648, 52),
                      (724, 648, 52), (420, 792, 58), (604, 792, 58)):
        blob(cx, cy, r, shadow=False)

    # tail, sweeping out to the right over the fluff
    stroke([(640, 700), (760, 724), (852, 688)], 34, INK)
    stroke([(640, 700), (760, 724), (852, 688)], 27, GOLD)
    blob(866, 682, 30, col=CREAM, shadow=False)

    # dog body, sitting very upright and proud
    ellipse_o(512, 566, 178, 216, GOLD, ow=6)
    ellipse_o(366, 714, 80, 94, GOLD, ow=6)                 # haunches
    ellipse_o(658, 714, 80, 94, GOLD, ow=6)
    ellipse(512, 590, 104, 158, CREAM)                      # chest
    for x in (446, 578):                                    # front legs
        rrect(x - 30, 596, x + 30, 806, 28, GOLD, outline=6)
        ellipse_o(x, 812, 48, 30, GOLD_L, ow=5)             # paws on fluff
        stroke([(x - 16, 800), (x - 16, 824)], 4, INK)
        stroke([(x + 16, 800), (x + 16, 824)], 4, INK)
    blob(512, 856, 54, shadow=False)                        # fluff at feet
    for cx, cy, r in ((298, 812, 50), (726, 812, 50), (396, 858, 42),
                      (628, 858, 42)):
        blob(cx, cy, r, shadow=False)
    for pts in ([(228, 610), (326, 676), (258, 706), (314, 754), (230, 778)],
                [(796, 610), (698, 676), (766, 706), (710, 754), (794, 778)]):
        polygon(pts, SOFA_L)
        stroke(pts, 4, INK, closed=True)
    blob(252, 690, 40, shadow=False)
    blob(772, 690, 40, shadow=False)

    # ears behind head
    ellipse_o(356, 372, 58, 128, GOLD_D, ow=6)
    ellipse_o(668, 372, 58, 128, GOLD_D, ow=6)
    ellipse(362, 392, 30, 88, GOLD)
    ellipse(662, 392, 30, 88, GOLD)

    # head
    ellipse_o(512, 338, 172, 152, GOLD, ow=6)
    ellipse(512, 262, 120, 62, GOLD_L)                      # forehead light
    # muzzle
    ellipse_o(512, 414, 92, 64, CREAM, ow=5)
    ellipse(512, 384, 38, 27, INK)                          # nose
    ellipse(498, 374, 13, 8, (120, 116, 110))
    stroke([(512, 408), (512, 432)], 5, INK)                # flat, innocent mouth
    stroke([(470, 436), (518, 444), (560, 432)], 6, INK)
    # side-eye: pupils slid hard to the viewer's left
    for cx in (442, 582):
        ellipse_o(cx, 326, 34, 40, WHITE, ow=5)
        ellipse(cx - 17, 334, 12, 15, INK)
        ellipse(cx - 21, 328, 4, 5, WHITE)
        ellipse(cx, 296, 36, 22, GOLD)                      # heavy, unimpressed lid
        stroke([(cx - 34, 306), (cx, 298), (cx + 34, 306)], 6, INK)
    # raised brows
    stroke([(404, 262), (442, 244), (482, 258)], 9, GOLD_D)
    stroke([(542, 272), (582, 266), (620, 272)], 9, GOLD_D)
    # fluff on head and nose: the evidence
    blob(486, 192, 44)
    blob(548, 368, 20, shadow=False)

    # airborne fluff + drifts everywhere
    for cx, cy, r in ((168, 330, 40), (856, 320, 44), (238, 512, 34),
                      (792, 516, 36), (120, 856, 52), (904, 862, 56),
                      (300, 912, 44), (726, 916, 46), (512, 946, 40),
                      (660, 150, 30), (392, 128, 26)):
        blob(cx, cy, r)
    for x, y in ((210, 420), (820, 420), (300, 250), (724, 246)):
        stroke([(x - 26, y), (x + 26, y - 8)], 4, FLUFF_SH)

    # speech bubble: total denial
    polygon([(742, 238), (676, 330), (796, 300)], WHITE)
    stroke([(742, 238), (676, 330)], 5, INK)
    stroke([(796, 300), (676, 330)], 5, INK)
    ellipse_o(788, 162, 196, 102, WHITE, ow=6)
    text("WHAT?", 788, 166, 78)


def downsample():
    out = bytearray(W * H * 3)
    src = fb
    for y in range(H):
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            out[j + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] +
                          src[i1 + 4]) >> 2
            out[j + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] +
                          src[i1 + 5]) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    scene()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
