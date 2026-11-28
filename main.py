#!/usr/bin/env python3
"""news-image-20261128: one front-page image summing up Saturday 28 November 2026.

Pure Python 3.13 standard library only. No network, no files read, no clock,
no randomness: every run writes the same bytes. A newspaper front page
("THE WORLD TODAY") drawn entirely in code: a hand-rolled PNG encoder, a
5x7 bitmap font stored as integer bit-rows, and flat vector scenes.

Every story below happened, or was first reported, on 28 November 2026
(checked against AP / Reuters / BBC / ABC / One Turn day-roundups, 29 Nov):
  * KUNAR, AFGHANISTAN: blast at an explosives depot beside a school in
    Asadabad kills pupils and injures dozens.
  * UKRAINE: Russia claims a record 1,246 Ukrainian drones shot down
    overnight; Kyiv offers a Black Sea ceasefire.
  * RIYADH: Saudi defences destroy a Houthi cruise missile aimed at the
    capital, the third attack in 72 hours.
  * VICTORIA, AUSTRALIA: Liberals win in a landslide; Jess Wilson to become
    the state's first woman elected premier after 12 years of Labor.
  * TAIWAN: local elections and a nuclear-power referendum as China sends
    33 warplanes and 8 warships around the island.
  * GERMANY: Bundestag passes a record 556bn-euro budget for 2027, 317-260.
  * KENYA: cult leader Paul Mackenzie guilty of the manslaughter of 123
    followers in the Shakahola fasting deaths.
  * PERU: army helicopter crashes in the VRAEM valley on a rescue mission;
    8 dead, the pilot the sole survivor.
  Also today (strip): Gaza MSF deaths; Spain's final polls before Sunday's
  snap vote; US disables the ship Pacific Archer; Uganda's Ebola mRNA trial.

Output: /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png), 1024x1024 PNG.
"""

import binascii
import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 242, 228)
INK = (22, 32, 58)
RED = (196, 38, 42)
BLUE = (28, 108, 182)
SKY = (176, 214, 240)
DUSK = (238, 196, 138)
TEAL = (13, 122, 121)
GOLD = (234, 164, 24)
ORANGE = (234, 108, 24)
FLAME = (246, 158, 11)
GREEN = (44, 122, 48)
GREY = (108, 114, 128)
LIGHT = (212, 210, 200)
WHITE = (255, 255, 255)
BLACK = (14, 14, 14)
SEA = (22, 90, 138)
SEALIGHT = (66, 150, 198)
BROWN = (122, 74, 34)
NIGHT = (15, 23, 62)
STORM = (96, 104, 124)
CREAM = (250, 246, 236)

# ------------------------------------------- 5x7 bitmap font, int bit-rows
# Each glyph: 7 rows, bit 4 = leftmost pixel, bit 0 = rightmost.
FONT = {
    'A': [14, 17, 17, 31, 17, 17, 17],
    'B': [30, 17, 17, 30, 17, 17, 30],
    'C': [14, 17, 16, 16, 16, 17, 14],
    'D': [30, 17, 17, 17, 17, 17, 30],
    'E': [31, 16, 16, 30, 16, 16, 31],
    'F': [31, 16, 16, 30, 16, 16, 16],
    'G': [14, 17, 16, 23, 17, 17, 15],
    'H': [17, 17, 17, 31, 17, 17, 17],
    'I': [14, 4, 4, 4, 4, 4, 14],
    'J': [7, 2, 2, 2, 2, 18, 12],
    'K': [17, 18, 20, 24, 20, 18, 17],
    'L': [16, 16, 16, 16, 16, 16, 31],
    'M': [17, 27, 21, 21, 17, 17, 17],
    'N': [17, 25, 21, 19, 17, 17, 17],
    'O': [14, 17, 17, 17, 17, 17, 14],
    'P': [30, 17, 17, 30, 16, 16, 16],
    'Q': [14, 17, 17, 17, 21, 18, 13],
    'R': [30, 17, 17, 30, 20, 18, 17],
    'S': [15, 16, 16, 14, 1, 1, 30],
    'T': [31, 4, 4, 4, 4, 4, 4],
    'U': [17, 17, 17, 17, 17, 17, 14],
    'V': [17, 17, 17, 17, 17, 10, 4],
    'W': [17, 17, 17, 21, 21, 21, 10],
    'X': [17, 17, 10, 4, 10, 17, 17],
    'Y': [17, 17, 10, 4, 4, 4, 4],
    'Z': [31, 1, 2, 4, 8, 16, 31],
    '0': [14, 17, 19, 21, 25, 17, 14],
    '1': [4, 12, 4, 4, 4, 4, 14],
    '2': [14, 17, 1, 6, 8, 16, 31],
    '3': [31, 2, 4, 2, 1, 17, 14],
    '4': [2, 6, 10, 18, 31, 2, 2],
    '5': [31, 16, 30, 1, 1, 17, 14],
    '6': [6, 8, 16, 30, 17, 17, 14],
    '7': [31, 1, 2, 4, 8, 8, 8],
    '8': [14, 17, 17, 14, 17, 17, 14],
    '9': [14, 17, 17, 15, 1, 2, 12],
    ' ': [0, 0, 0, 0, 0, 0, 0],
    '.': [0, 0, 0, 0, 0, 12, 12],
    ',': [0, 0, 0, 0, 12, 4, 8],
    ':': [0, 12, 12, 0, 12, 12, 0],
    '-': [0, 0, 0, 14, 0, 0, 0],
    '!': [4, 4, 4, 4, 4, 0, 4],
    '?': [14, 17, 1, 6, 4, 0, 4],
    "'": [4, 4, 8, 0, 0, 0, 0],
    '(': [2, 4, 8, 8, 8, 4, 2],
    ')': [8, 4, 2, 2, 2, 4, 8],
    '&': [12, 18, 20, 8, 21, 18, 13],
    '/': [1, 2, 2, 4, 8, 8, 16],
    '%': [25, 26, 2, 4, 8, 22, 19],
    '$': [4, 15, 20, 14, 5, 30, 4],
    '+': [0, 4, 4, 14, 4, 4, 0],
    '=': [0, 0, 31, 0, 31, 0, 0],
    ';': [0, 12, 12, 0, 12, 4, 8],
}


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def wrap(s, max_w, scale):
    """Greedy word wrap into lines fitting max_w pixels."""
    out = []
    for raw in s.split("\n"):
        words = raw.split(" ")
        cur = ""
        for wd in words:
            trial = wd if not cur else cur + " " + wd
            if text_w(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                out.append(cur)
                cur = wd
        if cur:
            out.append(cur)
    return out


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, len(self.buf), 3):
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = r, g, b

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = c

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                j = base + (xx - x0) * 3
                self.buf[j], self.buf[j + 1], self.buf[j + 2] = c

    def frame(self, x, y, w, h, c, t=3):
        self.rect(x, y, w, t, c)
        self.rect(x, y + h - t, w, t, c)
        self.rect(x, y, t, h, c)
        self.rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, wd=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err, x, y = dx - dy, x0, y0
        r = max(1, wd // 2)
        while True:
            self.disc(x, y, r, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def disc(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)

    def oval(self, cx, cy, rx, ry, c):
        for dy in range(-ry, ry + 1):
            dx = int(rx * math.sqrt(max(0.0, 1.0 - (dy * dy) / float(ry * ry))))
            self.rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)

    def poly(self, pts, c):
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if y0 == y1:
                    continue
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.rect(int(math.ceil(xs[k])), y,
                          int(math.floor(xs[k + 1])) - int(math.ceil(xs[k])) + 1, 1, c)

    def text(self, x, y, s, c, scale=2):
        cx = x
        for ch in s.upper():
            rows = FONT.get(ch, FONT[' '])
            for r in range(7):
                bits = rows[r]
                for col in range(5):
                    if bits >> (4 - col) & 1:
                        self.rect(cx + col * scale, y + r * scale, scale, scale, c)
            cx += 6 * scale
        return cx

    def centre(self, cx, y, s, c, scale=2):
        self.text(cx - text_w(s, scale) // 2, y, s, c, scale)

    def para(self, x, y, s, c, max_w, scale=2, leading=None):
        lh = leading if leading is not None else 9 * scale
        for ln in wrap(s, max_w, scale):
            self.text(x, y, ln, c, scale)
            y += lh
        return y


def card(cv, x, y, w, h, tag, tag_c=RED):
    """White story panel with a dark tag bar on top."""
    cv.rect(x, y, w, h, WHITE)
    cv.frame(x, y, w, h, INK, 3)
    cv.rect(x, y, w, 26, INK)
    cv.text(x + 10, y + 5, tag, WHITE, 2)


# ------------------------------------------------------------------- scenes
def scene_kunar(cv, x, y, w, h):
    """Dawn mountains, a white school, an orange blast burst."""
    cv.rect(x, y, w, h, DUSK)
    cv.disc(x + w - 46, y + 22, 15, GOLD)
    cv.poly([(x, y + h), (x + 150, y + 12), (x + 300, y + h)], (150, 120, 96))
    cv.poly([(x + 200, y + h), (x + 380, y + 4), (x + 560, y + h)], (128, 100, 80))
    # school: white block, red roof, door, windows
    cv.rect(x + 36, y + h - 62, 190, 62, WHITE)
    cv.poly([(x + 26, y + h - 62), (x + 131, y + h - 88), (x + 236, y + h - 62)], RED)
    cv.rect(x + 116, y + h - 34, 30, 34, INK)
    for wx in range(x + 52, x + 200, 34):
        cv.rect(wx, y + h - 50, 18, 16, SKY)
    # blast burst above the school roof, right
    ex, ey = x + 300, y + 52
    for ang in range(0, 360, 30):
        rad = math.radians(ang)
        cv.line(ex, ey, int(ex + 26 * math.cos(rad)), int(ey + 26 * math.sin(rad)),
                ORANGE, 6)
    cv.disc(ex, ey, 15, FLAME)
    cv.disc(ex, ey, 7, WHITE)
    cv.disc(ex - 26, ey - 18, 11, GREY)
    cv.disc(ex + 10, ey - 24, 13, GREY)
    cv.disc(ex + 28, ey - 10, 9, GREY)


def scene_drones(cv, x, y, w, h):
    """Night sky, drone silhouettes over a city, a sea strip below."""
    cv.rect(x, y, w, h, NIGHT)
    for sx, sy in ((x + 26, y + 14), (x + 90, y + 26), (x + 200, y + 12),
                   (x + 300, y + 24), (x + 340, y + 10)):
        cv.disc(sx, sy, 2, WHITE)
    cv.disc(x + w - 36, y + 18, 12, (238, 228, 188))
    # skyline
    for bx, bw, bh in ((x + 8, 34, 44), (x + 48, 30, 60), (x + 84, 38, 38),
                       (x + 240, 36, 52), (x + 282, 30, 66), (x + 318, 34, 44)):
        cv.rect(bx, y + h - 26 - bh, bw, bh, (42, 50, 92))
        for wy in range(y + h - 26 - bh + 8, y + h - 30, 12):
            for wx in range(bx + 6, bx + bw - 6, 12):
                cv.rect(wx, wy, 5, 6, GOLD)
    # three drones in the sky
    for dx, dy, s in ((x + 130, y + 30, 1), (x + 190, y + 48, 1), (x + 160, y + 66, 0)):
        cv.rect(dx - 22 * s - 8, dy, 60 * s + 16, 5, WHITE)
        cv.disc(dx - 22 * s - 8, dy + 2, 7, WHITE)
        cv.disc(dx + 38 * s + 8, dy + 2, 7, WHITE)
        cv.rect(dx - 6, dy + 5, 12, 8, RED)
    # sea strip (Black Sea) at the base
    cv.rect(x, y + h - 26, w, 26, SEA)
    cv.line(x + 20, y + h - 14, x + 90, y + h - 14, SEALIGHT, 2)
    cv.line(x + 120, y + h - 8, x + 200, y + h - 8, SEALIGHT, 2)
    cv.line(x + 240, y + h - 18, x + 330, y + h - 18, SEALIGHT, 2)


def scene_riyadh(cv, x, y, w, h):
    """Night over Riyadh: towers, an incoming missile, an interceptor burst."""
    cv.rect(x, y, w, h, NIGHT)
    cv.disc(x + 30, y + 14, 2, WHITE)
    cv.disc(x + w - 30, y + 20, 2, WHITE)
    cv.disc(x + w // 2, y + 10, 12, (238, 228, 188))
    # towers with lit windows
    for tx, th, tw in ((x + 14, 52, 30), (x + 52, 68, 28), (x + 88, 46, 34),
                       (x + 230, 60, 30), (x + 268, 48, 28), (x + 304, 66, 26)):
        cv.rect(tx, y + h - th, tw, th, (42, 50, 92))
        for wy in range(y + h - th + 8, y + h - 6, 12):
            for wx in range(tx + 6, tx + tw - 6, 12):
                cv.rect(wx, wy, 5, 6, GOLD)
    # missile streaking down from top right, interceptor rising to meet it
    cv.line(x + w - 60, y + 6, x + w - 130, y + 56, ORANGE, 4)
    cv.disc(x + w - 60, y + 6, 5, FLAME)
    cv.line(x + 150, y + h - 6, x + 200, y + 50, WHITE, 4)
    # interception burst
    bx, by = x + 195, y + 46
    for ang in range(0, 360, 45):
        rad = math.radians(ang)
        cv.line(bx, by, int(bx + 16 * math.cos(rad)), int(by + 16 * math.sin(rad)),
                GOLD, 4)
    cv.disc(bx, by, 9, WHITE)
    # thin shield arc over the city (outline only, no filled blob)
    cx, base, rx, ry = x + w // 2, y + h - 4, w // 2 - 14, 28
    prev = None
    for deg in range(180, -1, -10):
        rad = math.radians(deg)
        pt = (int(cx + rx * math.cos(rad)), int(base - ry * math.sin(rad)))
        if prev is not None:
            cv.line(prev[0], prev[1], pt[0], pt[1], TEAL, 3)
        prev = pt


def scene_ballot(cv, x, y, w, h, accent=GREEN):
    """Ballot box with a paper slip going in, a big tick, confetti dots."""
    cv.rect(x, y, w, h, SKY)
    cv.disc(x + w - 34, y + 18, 14, GOLD)
    # ballot box (kept fully inside the scene: paper 30px above the lid)
    bx, by = x + w // 2 - 52, y + h - 36
    cv.rect(bx, by, 104, 36, accent)
    cv.rect(bx - 8, by - 8, 120, 10, INK)
    cv.rect(bx + 34, by - 4, 36, 5, WHITE)
    # ballot paper slip sticking out of the slot
    cv.poly([(bx + 44, by - 30), (bx + 74, by - 30), (bx + 74, by - 6),
             (bx + 44, by - 6)], WHITE)
    cv.line(bx + 50, by - 24, bx + 68, by - 24, INK, 2)
    cv.line(bx + 50, by - 17, bx + 68, by - 17, INK, 2)
    # big tick
    cv.line(x + 26, y + h - 40, x + 44, y + h - 22, RED, 6)
    cv.line(x + 44, y + h - 22, x + 78, y + h - 56, RED, 6)
    # confetti
    for cx, cy, c in ((x + 30, y + 16, RED), (x + 60, y + 30, GOLD),
                      (x + w - 60, y + 40, TEAL), (x + w - 30, y + 60, RED)):
        cv.rect(cx, cy, 8, 8, c)


def scene_jets(cv, x, y, w, h):
    """Ballot paper under a sky crossed by three jets."""
    cv.rect(x, y, w, h, SKY)
    cv.disc(x + 30, y + 16, 13, GOLD)
    # jets: small triangles with contrails
    for jx, jy in ((x + 120, y + 22), (x + 190, y + 38), (x + 260, y + 18)):
        cv.line(jx - 60, jy + 6, jx - 8, jy + 2, WHITE, 2)
        cv.poly([(jx, jy), (jx + 34, jy + 8), (jx, jy + 16)], INK)
        cv.poly([(jx + 6, jy + 4), (jx + 16, jy - 6), (jx + 20, jy + 4)], INK)
    # ballot paper, bottom left
    cv.poly([(x + 30, y + h - 52), (x + 110, y + h - 52), (x + 110, y + h - 8),
             (x + 30, y + h - 8)], WHITE)
    cv.line(x + 40, y + h - 40, x + 100, y + h - 40, INK, 2)
    cv.line(x + 40, y + h - 28, x + 100, y + h - 28, INK, 2)
    cv.line(x + 40, y + h - 16, x + 80, y + h - 16, INK, 2)
    # tick on the paper
    cv.line(x + 118, y + h - 44, x + 128, y + h - 34, RED, 4)
    cv.line(x + 128, y + h - 34, x + 148, y + h - 56, RED, 4)


def scene_parliament(cv, x, y, w, h):
    """Parliament building with dome, columns, black-red-gold band."""
    cv.rect(x, y, w, h, SKY)
    cv.disc(x + w - 36, y + 18, 13, GOLD)
    # dome
    cv.oval(x + w // 2, y + 34, 52, 26, INK)
    cv.rect(x + w // 2 - 52, y + 34, 104, 10, INK)
    # columns
    for cx in range(x + 40, x + w - 40, 44):
        cv.rect(cx, y + 44, 14, h - 44, WHITE)
    cv.rect(x + 20, y + 44, w - 40, 6, INK)
    cv.rect(x, y + h - 8, w, 8, INK)
    # black-red-gold band at the base
    cv.rect(x, y + h - 26, w, 6, BLACK)
    cv.rect(x, y + h - 20, w, 6, RED)
    cv.rect(x, y + h - 14, w, 6, GOLD)


def scene_scales(cv, x, y, w, h):
    """Scales of justice on a court floor, gavel beside them (fits inside h)."""
    cv.rect(x, y, w, h, CREAM)
    # court floor
    cv.rect(x, y + h - 12, w, 12, LIGHT)
    # scales, centre: pole sy..sy+44, pans at sy+26
    sx, sy = x + w // 2 - 30, y + 10
    cv.line(sx, sy, sx, sy + 44, GOLD, 5)
    cv.line(sx - 40, sy + 6, sx + 40, sy + 6, GOLD, 5)
    cv.line(sx - 40, sy + 6, sx - 47, sy + 26, GOLD, 3)
    cv.line(sx - 40, sy + 6, sx - 33, sy + 26, GOLD, 3)
    cv.line(sx + 40, sy + 6, sx + 47, sy + 26, GOLD, 3)
    cv.line(sx + 40, sy + 6, sx + 33, sy + 26, GOLD, 3)
    cv.oval(sx - 40, sy + 26, 15, 5, GOLD)
    cv.oval(sx + 40, sy + 26, 15, 5, GOLD)
    cv.disc(sx, sy - 4, 6, GOLD)
    # gavel, right
    gx, gy = x + w - 72, y + h - 34
    cv.rect(gx, gy, 32, 12, BROWN)
    cv.rect(gx - 8, gy - 4, 48, 5, BROWN)
    cv.line(gx + 40, gy + 5, gx + 60, gy - 10, BROWN, 5)


def scene_heli(cv, x, y, w, h):
    """Mountains and a helicopter with spinning rotor over a valley."""
    cv.rect(x, y, w, h, SKY)
    cv.disc(x + 30, y + 16, 13, GOLD)
    cv.poly([(x, y + h), (x + 90, y + 14), (x + 180, y + h)], (150, 120, 96))
    cv.poly([(x + 140, y + h), (x + 260, y + 6), (x + 340, y + h)], (128, 100, 80))
    # helicopter, centre sky
    hx, hy = x + w // 2, y + 34
    cv.line(hx - 52, hy - 8, hx + 52, hy - 8, INK, 4)
    cv.oval(hx, hy + 6, 34, 16, RED)
    cv.rect(hx + 30, hy + 2, 34, 8, RED)
    cv.poly([(hx + 64, hy + 2), (hx + 78, hy + 6), (hx + 64, hy + 10)], RED)
    cv.disc(hx - 16, hy + 2, 8, SKY)
    cv.line(hx - 6, hy + 22, hx + 6, hy + 22, INK, 3)
    cv.line(hx - 20, hy + 22, hx - 20, hy + 34, INK, 3)
    cv.line(hx + 20, hy + 22, hx + 20, hy + 34, INK, 3)


# ------------------------------------------------------------------- layout
def story(cv, x, y, w, h, tag, scene, scene_h, headlines, body, hscale=3):
    """One story panel: tag bar, scene, headline lines, body (scale 2)."""
    card(cv, x, y, w, h, tag)
    scene(cv, x + 3, y + 29, w - 6, scene_h)
    ty = y + 29 + scene_h + 7
    for ln in headlines:
        cv.text(x + 12, ty, ln, INK, hscale)
        ty += 9 * hscale
    cv.para(x + 12, ty + 2, body, INK, w - 24, 2, leading=16)


def build():
    cv = Canvas(W, H, PAPER)
    # masthead
    cv.rect(0, 0, W, 8, RED)
    cv.centre(W // 2, 18, "THE WORLD TODAY", INK, 6)
    cv.rect(12, 88, W - 24, 3, INK)
    cv.rect(12, 96, W - 24, 38, RED)
    cv.centre(W // 2, 105, "SATURDAY 28 NOVEMBER 2026", WHITE, 3)
    cv.centre(W // 2, 140, "THE DAY'S WORLD NEWS - IN ONE PICTURE", INK, 1)

    # ---- row A: lead Kunar (left, wide) + Ukraine (right)
    story(cv, 12, 156, 608, 306, "DISASTER - KUNAR, AFGHANISTAN",
          scene_kunar, 100,
          ["BLAST BESIDE", "A SCHOOL KILLS", "7 PUPILS"],
          "An explosives depot blows up beside a school in Asadabad, killing 7 pupils and hurting nearly 100.",
          hscale=4)
    story(cv, 632, 156, 380, 306, "WAR - UKRAINE",
          scene_drones, 92,
          ["RECORD DRONE", "NIGHT"],
          "Russia claims 1,246 Ukrainian drones shot down overnight; Kyiv offers a Black Sea ceasefire.")

    # ---- row B: Riyadh, Victoria, Taiwan
    story(cv, 12, 474, 324, 210, "CONFLICT - RIYADH",
          scene_riyadh, 70,
          ["MISSILE OVER", "RIYADH STOPPED"],
          "Saudi defences destroy a Houthi missile aimed at Riyadh.")
    story(cv, 350, 474, 324, 210, "POLITICS - VICTORIA",
          scene_ballot, 70,
          ["LABOR OUT AFTER", "12 YEARS"],
          "Liberals win big; Jess Wilson to be first elected woman premier.")
    story(cv, 688, 474, 324, 210, "POLITICS - TAIWAN",
          scene_jets, 70,
          ["TAIWAN VOTES", "AS JETS CIRCLE"],
          "Local polls and a nuclear vote as China sends jets and warships.")

    # ---- row C: Germany, Kenya, Peru
    story(cv, 12, 696, 324, 210, "ECONOMY - BERLIN",
          scene_parliament, 70,
          ["RECORD 556BN", "EURO BUDGET"],
          "Bundestag passes the 2027 budget, 317 votes to 260.")
    story(cv, 350, 696, 324, 210, "JUSTICE - KENYA",
          scene_scales, 70,
          ["CULT LEADER", "GUILTY: 123 DEAD"],
          "Paul Mackenzie guilty over the Shakahola fasting deaths.")
    story(cv, 688, 696, 324, 210, "DISASTER - PERU",
          scene_heli, 70,
          ["HELICOPTER", "CRASH KILLS 8"],
          "Army helicopter crashes in the VRAEM; the pilot survives.")

    # ---- also-today strip
    card(cv, 12, 918, 1000, 54, "ALSO TODAY - SATURDAY 28 NOVEMBER 2026")
    cv.text(24, 950, "GAZA: STRIKE KILLS TWO MSF STAFF OUTSIDE A CLINIC  -  SPAIN: FINAL POLLS BEFORE SUNDAY'S SNAP VOTE",
            INK, 1)
    cv.text(24, 962, "US DISABLES SHIP 'PACIFIC ARCHER' IN THE GULF OF OMAN  -  UGANDA STARTS AFRICA'S FIRST EBOLA MRNA TRIAL",
            INK, 1)
    # footer
    cv.rect(12, 982, W - 24, 3, INK)
    cv.centre(W // 2, 992, "KUNAR - KYIV - RIYADH - MELBOURNE - TAIPEI - BERLIN - MOMBASA - LIMA", INK, 1)
    return cv


# ---------------------------------------------------------------- PNG writer
def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw.extend(cv.buf[y * cv.w * 3:(y + 1) * cv.w * 3])
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = encode_png(build())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path}: {len(data)} bytes, {W}x{H}")


if __name__ == "__main__":
    main()
