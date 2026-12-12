"""Stiltest 4: Maschinen-Stage mit Boss - durchgezeichneter Hintergrund, viele Einzelteile.
320 x 256, Vordergrund 15 Farben, Hintergrund 15 Farben, Held 15 Sprite-Farben."""
import numpy as np
from math import sin, cos, pi
from PIL import Image
from forge import Sheet, Mat, BAY, from_ascii
import mock
from mock import paste, ramp_idx, pnoise, HERO

# Vordergrund: 1 Kontur, 2-6 Kupfer/Bronze, 7-8 Violett, 9-12 Stahl, 13 Rot, 14 Gelb, 15 Cyan
FG = [(8, 8, 20), (44, 20, 30), (100, 46, 38), (164, 88, 46), (222, 142, 70), (255, 216, 132),
      (104, 36, 150), (236, 96, 224), (38, 50, 92), (90, 116, 170), (166, 196, 232), (255, 255, 255),
      (232, 44, 52), (255, 226, 60), (70, 224, 255)]
# Hintergrund: 1-6 dunkles Blaugruen, 7-10 Rost, 11-13 Violett, 14-15 Tuerkis
BG = [(6, 8, 20), (12, 20, 40), (20, 34, 60), (30, 50, 82), (46, 72, 106), (72, 104, 138),
      (40, 18, 22), (78, 34, 28), (122, 60, 34), (170, 98, 48), (44, 16, 70), (96, 36, 130),
      (176, 84, 200), (16, 96, 92), (70, 190, 170)]

D = 0.2
ST = lambda: Mat([9, 10, 11, 12], dith=D)
STD = lambda: Mat([1, 9, 10, 11], dith=D)
CU = lambda: Mat([2, 3, 4, 5, 6], dith=D)
RDM = lambda: Mat([2, 13, 13, 5, 12], dith=D)
YL = lambda: Mat([4, 14, 14, 12], dith=D)
VI = lambda: Mat([7, 8, 12], "glow", dith=D)
CY = lambda: Mat([9, 15, 12], "glow", dith=D)
RG = lambda: Mat([13, 14, 12], "glow", dith=D)
BLK = lambda: Mat([1])


# ============================================================ Hintergrund-Muster 64 x 64 (kachelbar)
def bg_pattern():
    sh = Sheet(64, 64)
    PL = Mat([1, 2, 3, 4, 5], dith=0.5); PLD = Mat([1, 1, 2, 3, 4], dith=0.5)
    RU = Mat([7, 8, 9, 10], dith=0.4); VL = Mat([11, 12, 13], "glow", dith=0.3); TL = Mat([14, 15], "glow", dith=0.3)
    sh.part(sh.box(-2, -2, 66, 66), PLD, 0, 0, 1, "flat", bias=-0.34)
    for (x0, y0) in ((2, 2), (34, 2), (2, 34), (34, 34)):                      # vier Paneele
        sh.part(sh.box(x0, y0, x0 + 28, y0 + 28, 2.0), PL, 1, 1.6, 2.4, "bevel", bias=-0.16)
        sh.part(sh.box(x0 + 5, y0 + 5, x0 + 23, y0 + 23, 1.0), PLD, 2, 0.8, 1.2, "bevel", bias=-0.18)
        for (rx, ry) in ((2.6, 2.6), (25.4, 2.6), (2.6, 25.4), (25.4, 25.4)):
            sh.part(sh.ell(x0 + rx, y0 + ry, 0.9, 0.9), PL, 3, 0.7, 0.9)
    # Lueftungsgitter, Chip, Ringe in den Paneelen
    for k in range(5):
        sh.part(sh.box(9, 9 + k * 3, 23, 10.4 + k * 3), PL, 4, 0.5, 0.6, "bevel", bias=-0.1)
    sh.part(sh.ell(48, 16, 7.5, 7.5), PL, 4, 1.4, 1.6, bias=-0.1); sh.part(sh.ell(48, 16, 4.6, 4.6), PLD, 5, 0.5, 2.5, bias=-0.3)
    sh.part(sh.ell(48, 16, 2.0, 2.0), VL, 6, 1.0, 2.0)
    sh.part(sh.box(9, 41, 23, 55, 1.0), PL, 4, 1.0, 1.2, "bevel", bias=-0.08)
    for k in range(4):
        sh.part(sh.box(6, 43 + k * 3, 9, 44.2 + k * 3), RU, 3.5, 0.4, 0.5); sh.part(sh.box(23, 43 + k * 3, 26, 44.2 + k * 3), RU, 3.5, 0.4, 0.5)
    sh.flat(sh.box(12, 44, 14.4, 45.4), TL, 1.0, 20); sh.flat(sh.box(16, 44, 20, 45.4), TL, 0.3, 20)
    sh.part(sh.poly([(40, 40), (56, 40), (56, 46), (50, 46), (50, 56), (40, 56)]), PL, 4, 1.0, 1.4, "bevel", bias=-0.1)
    sh.part(sh.ell(53.5, 51.5, 2.6, 2.6), PL, 4, 1.2, 1.6); sh.flat(sh.ell(53.5, 51.5, 1.0, 1.0), TL, 0.8, 21)
    # Rohre in den Fugen (laufen ueber den Rand weiter)
    sh.part(sh.cap(-4, 32, 68, 32, 2.2), RU, 6, 2.0, 2.2, bias=-0.05)
    sh.part(sh.cap(32, -4, 32, 68, 1.7), PL, 5, 1.6, 1.7, bias=0.05)
    for x in (16, 48):
        sh.part(sh.box(x - 1.6, 28.8, x + 1.6, 35.2, 0.5), PL, 8, 1.0, 1.0, bias=0.08)
    sh.part(sh.box(28, 28, 36, 36, 1.2), PL, 9, 1.6, 1.8, "bevel", bias=0.05)
    sh.part(sh.ell(32, 32, 2.2, 2.2), RU, 10, 1.2, 1.8)
    for y in (12, 52):
        sh.part(sh.box(29.6, y - 1.4, 34.4, y + 1.4, 0.5), RU, 8, 0.8, 0.8)
    return sh.render(outline=0, inner=True)


# ============================================================ Vordergrund-Bausteine
def deck(wt):
    """Stahldeck: 16 hoch, wt Kacheln breit"""
    W = 16 * wt
    sh = Sheet(W, 16)
    sh.part(sh.box(-2, 0.5, W + 2, 15.5), ST(), 0, 2.0, 2.4, "bevel")
    sh.part(sh.box(-2, 1.4, W + 2, 4.2), YL(), 4, 0.5, 0.6)
    for x in range(-2, W + 4, 6):
        sh.flat(sh.poly([(x, 1.4), (x + 2.8, 1.4), (x + 0.2, 4.2), (x - 2.6, 4.2)]), BLK(), 0, 50)
    sh.part(sh.box(-2, 6.4, W + 2, 12.6), STD(), 3, 1.0, 1.2, "bevel")
    for x in range(8, W, 16):
        sh.part(sh.box(x - 5, 7.4, x + 5, 11.6, 0.8), ST(), 5, 0.9, 1.0, "bevel")
        sh.flat(sh.box(x - 3, 8.8, x + 3, 10.2), CY() if (x // 16) % 3 == 0 else BLK(), 0.9, 51)
        sh.part(sh.ell(x - 7.4, 9.5, 0.8, 0.8), ST(), 6, 0.7, 0.8); sh.part(sh.ell(x + 7.4, 9.5, 0.8, 0.8), ST(), 6, 0.7, 0.8)
    sh.part(sh.box(-2, 13.4, W + 2, 15.6), CU(), 5, 0.9, 1.0)
    return sh.render(outline=0)


def pipe_h(L, r=5.0, mat=CU):
    sh = Sheet(L, 16)
    sh.part(sh.cap(-8, 8, L + 8, 8, r), mat(), 0, r * 0.9, r)
    for x in range(8, L, 24):
        sh.part(sh.box(x - 2.4, 1.2, x + 2.4, 14.8, 0.8), ST(), 4, 1.6, 1.6)
        sh.part(sh.ell(x, 3, 0.8, 0.8), ST(), 6, 0.6, 0.8); sh.part(sh.ell(x, 13, 0.8, 0.8), ST(), 6, 0.6, 0.8)
    return sh.render(outline=1)


def pipe_v(L, r=4.5, mat=ST):
    sh = Sheet(16, L)
    sh.part(sh.cap(8, -8, 8, L + 8, r), mat(), 0, r * 0.9, r)
    for y in range(10, L, 28):
        sh.part(sh.box(1.6, y - 2.4, 14.4, y + 2.4, 0.8), CU(), 4, 1.6, 1.6)
    return sh.render(outline=1)


def column(L):
    """violette Energiesaeule"""
    sh = Sheet(24, L)
    sh.part(sh.box(1, -2, 23, L + 2), STD(), 0, 2.0, 2.4, "bevel")
    sh.part(sh.box(5, -2, 19, L + 2), Mat([1, 7, 7, 8, 12], dith=D), 3, 2.6, 6.5)
    for y in range(6, L, 14):
        sh.part(sh.box(0.5, y - 2.2, 23.5, y + 2.2, 0.8), ST(), 6, 1.6, 1.6)
        sh.part(sh.ell(4, y, 0.9, 0.9), ST(), 8, 0.7, 0.9); sh.part(sh.ell(20, y, 0.9, 0.9), ST(), 8, 0.7, 0.9)
    return sh.render(outline=1)


def icon(kind):
    """Extras als Symbolblock 16 x 16"""
    sh = Sheet(16, 16)
    sh.part(sh.box(0.5, 0.5, 15.5, 15.5, 1.6), ST(), 0, 1.8, 2.0, "bevel")
    sh.part(sh.box(2.6, 2.6, 13.4, 13.4, 0.8), Mat([1, 9], dith=0), 3, 0.4, 0.6, "bevel", bias=-0.3)
    col = {"P": YL, "L": CY, "S": ST, "E": RG, "B": VI}[kind]
    if kind == "P":                                       # Plasma: Faecher aus drei Strahlen
        for a in (-0.5, 0, 0.5):
            sh.part(sh.cap(4.6, 8, 4.6 + 6.6 * cos(a), 8 + 6.6 * sin(a), 0.9, 0.5), YL(), 5, 0.8, 0.9)
        sh.part(sh.ell(4.8, 8, 1.4, 1.4), RG(), 6, 1.0, 1.4)
    elif kind == "L":                                     # Laser: Strahl mit Kern
        sh.part(sh.box(3.4, 6.6, 12.6, 9.4), CY(), 5, 1.2, 1.4)
        sh.flat(sh.box(3.4, 7.6, 12.6, 8.4), Mat([12]), 1, 30)
    elif kind == "S":                                     # Satellit: Kugel mit Ring
        sh.part(sh.ell(8, 8, 3.2, 3.2), ST(), 5, 2.6, 3.2)
        sh.part(sh.ell(8, 8, 4.8, 1.3), CU(), 4.5, 0.6, 0.8); sh.flat(sh.ell(7, 7, 0.9, 0.8), CY(), 1, 30)
    elif kind == "E":                                     # Energie: Zelle
        sh.part(sh.box(5.4, 4, 10.6, 12.4, 1.0), RG(), 5, 1.6, 2.2)
        sh.part(sh.box(6.6, 3, 9.4, 4.4), ST(), 6, 0.5, 0.5); sh.flat(sh.box(6.4, 5.4, 7.4, 10.6), Mat([12]), 1, 30)
    else:                                                 # Bombe
        sh.part(sh.ell(8, 8.6, 3.6, 3.6), Mat([1, 7, 8, 12], dith=D), 5, 3.0, 3.6)
        sh.part(sh.box(7.2, 3.6, 8.8, 5.4), ST(), 6, 0.5, 0.5); sh.flat(sh.ell(6.8, 7.4, 0.9, 0.8), Mat([12]), 1, 30)
    return sh.render(outline=1)


def fireball(r, seed=0):
    N = int(r * 2 + 6)
    yy, xx = np.mgrid[0:N, 0:N]
    nz = pnoise(64, 6, 20 + seed)[:N, :N]
    d = np.hypot(xx - N / 2 + 0.5, yy - N / 2 + 0.5) + (nz - 0.5) * r * 0.55
    t = np.clip(1 - d / r, 0, 1)
    # heisser Kern nach links oben versetzt, dunkler Rauchrand
    d2 = np.hypot(xx - N / 2 + r * 0.22, yy - N / 2 + r * 0.25)
    t2 = np.clip(1 - d2 / (r * 0.95), 0, 1)
    tone = np.clip(0.25 * t ** 0.5 + 0.85 * t2 ** 1.1, 0, 1)
    out = ramp_idx(tone, [2, 3, 13, 4, 5, 14, 6, 12], dith=0.5)
    out[d > r] = 0
    ring = (d > r - 1.2) & (d <= r)
    out[ring] = 2
    return out


def flame_shot():
    return from_ascii(["....2333........", "..23555542......", ".2456666e6542...", "2456eeeeeee6542.", ".2456666e6542...",
                       "..23555542......", "....2333........"], {"2": 13, "3": 13, "4": 5, "5": 14, "6": 14, "e": 12})


# ============================================================ Boss "Vulture" 152 x 100
def boss():
    sh = Sheet(152, 100)
    # --- hintere Triebwerke (rechts) ---
    for cy in (30, 66):
        sh.part(sh.cap(96, cy, 140, cy, 10.5), ST(), 2, 8.0, 10.0)
        sh.part(sh.box(132, cy - 11.5, 137, cy + 11.5, 1.0), CU(), 6, 1.8, 1.8)
        sh.part(sh.box(120, cy - 11, 123.4, cy + 11, 0.8), STD(), 5.5, 1.2, 1.2)
        sh.part(sh.box(108, cy - 11, 111.4, cy + 11, 0.8), STD(), 5.5, 1.2, 1.2)
        sh.part(sh.ell(144, cy, 5.5, 8.5), STD(), 4, 1.0, 3.0, bias=-0.3)
        sh.part(sh.ell(145, cy, 3.4, 6.0), VI(), 6, 2.0, 4.0)
        for k in range(4):
            sh.flat(sh.box(113.4 + k * 1.9, cy - 6, 114.2 + k * 1.9, cy + 6), BLK(), 0, 70)
        sh.part(sh.cap(98, cy - 12.5, 126, cy - 13.5, 1.5), CU(), 7, 1.3, 1.4)
    # Verbindungssteg der Triebwerke
    sh.part(sh.box(100, 38, 128, 58, 2.0), STD(), 1, 2.0, 2.6, "bevel")
    for y in (42, 47, 52):
        sh.part(sh.cap(102, y, 126, y, 1.3), CU(), 3, 1.2, 1.3)
    # --- Rumpf ---
    hull = [(18, 44), (30, 26), (56, 14), (92, 12), (112, 22), (116, 48), (110, 72), (88, 82), (52, 82), (28, 68)]
    sh.part(sh.poly(hull), ST(), 8, 9.0, 16.0)
    # Panzerplatten oben
    sh.part(sh.poly([(34, 27), (56, 16), (72, 15), (70, 34), (40, 40)]), ST(), 14, 2.4, 3.0)
    sh.part(sh.poly([(74, 15), (92, 14), (108, 23), (106, 38), (74, 34)]), ST(), 14, 2.4, 3.0)
    sh.part(sh.poly([(44, 42), (104, 40), (108, 56), (46, 60)]), STD(), 13, 1.6, 2.4, "bevel")           # Mittelband
    sh.part(sh.poly([(36, 62), (104, 58), (100, 74), (86, 80), (54, 80), (36, 70)]), ST(), 14, 2.4, 3.0)
    for (x0, y0, x1, y1) in ((57, 17, 55, 37), (88, 15, 88, 36), (66, 62, 66, 79), (84, 60, 84, 79), (50, 62, 49, 76)):
        sh.groove(sh.line(x0, y0, x1, y1, 0.35), 0.5)
    # Warnstreifen und Kennung auf dem Mittelband
    sh.part(sh.box(50, 44, 76, 48.4), YL(), 16, 0.5, 0.6)
    for x in range(51, 78, 5):
        sh.flat(sh.poly([(x, 44), (x + 2.4, 44), (x + 0.6, 48.4), (x - 1.8, 48.4)]), BLK(), 0, 71)
    for k in range(6):
        sh.flat(sh.box(80 + k * 3.4, 44, 81.8 + k * 3.4, 48.4), CY() if k % 2 == 0 else RG(), 0.9, 72)
    for k in range(7):                                    # Lueftungsschlitze
        sh.flat(sh.box(52 + k * 6, 51.4, 56 + k * 6, 53), BLK(), 0, 73)
        sh.part(sh.box(52 + k * 6, 53, 56 + k * 6, 54), ST(), 15, 0.3, 0.3)
    # Nieten
    for (x, y) in ((38, 31), (46, 26), (62, 19), (78, 19), (96, 19), (103, 28), (40, 66), (58, 76), (74, 77), (94, 73), (100, 63)):
        sh.part(sh.ell(x, y, 1.0, 1.0), ST(), 18, 0.9, 1.0)
    # --- Bug: Sensorkopf mit Rammsporn ---
    sh.part(sh.poly([(2, 46), (22, 34), (34, 36), (36, 56), (24, 60)]), ST(), 16, 5.0, 7.0)
    sh.part(sh.poly([(0, 46.5), (12, 42.6), (12, 49.6)]), CU(), 19, 1.4, 1.6)
    sh.part(sh.poly([(14, 40), (30, 37.4), (32, 43.6), (15, 45.6)]), STD(), 20, 0.6, 1.2, bias=-0.35)   # Sehschlitz
    sh.flat(sh.poly([(16, 41.2), (29.6, 39.2), (30.4, 42.2), (16.6, 43.8)]), RG(), 0.55, 74)
    sh.flat(sh.box(18, 41.0, 24, 42.0), RG(), 1.0, 75)
    sh.part(sh.poly([(20, 50), (34, 49), (34, 55), (24, 57.6)]), CU(), 20, 1.2, 1.6)                   # Kinnpanzer
    for k in range(4):
        sh.flat(sh.box(22.6 + k * 2.8, 51, 23.8 + k * 2.8, 55), BLK(), 0, 76)
    # Antennen
    sh.part(sh.cap(30, 30, 20, 12, 0.7), STD(), 6, 0.6, 0.7); sh.flat(sh.ell(19.6, 11.4, 1.3, 1.3), RG(), 1.0, 77)
    sh.part(sh.cap(36, 26, 32, 6, 0.7), STD(), 6, 0.6, 0.7); sh.flat(sh.ell(31.8, 5.4, 1.3, 1.3), CY(), 1.0, 77)
    # --- Rueckenaufbau: Geschuetzturm ---
    sh.part(sh.box(62, 4, 88, 16, 2.0), ST(), 12, 3.0, 4.0)
    sh.part(sh.ell(75, 8, 8.5, 6.0), ST(), 16, 4.0, 5.5)
    sh.part(sh.cap(70, 7, 48, 2.6, 1.6, 1.3), STD(), 15, 1.4, 1.5); sh.part(sh.cap(70, 10.4, 50, 7, 1.5, 1.2), STD(), 15.5, 1.3, 1.4)
    sh.part(sh.box(46, 0.8, 49.6, 4.4, 0.6), CU(), 17, 0.9, 0.9); sh.part(sh.box(48, 5.2, 51.4, 8.8, 0.6), CU(), 17, 0.9, 0.9)
    sh.flat(sh.ell(78, 7, 1.6, 1.3), RG(), 1.0, 78)
    sh.part(sh.poly([(92, 12), (104, 2), (108, 4), (100, 16)]), RDM(), 10, 1.4, 1.8)                    # Heckflosse
    sh.part(sh.poly([(104, 14), (118, 6), (120, 9), (110, 20)]), RDM(), 9, 1.2, 1.6)
    # --- Bauch: drei Kanonen an Kugelgelenken, Greifklaue ---
    for i, (bx, by) in enumerate(((50, 84), (66, 87), (82, 86))):
        sh.part(sh.ell(bx, by - 1, 5.0, 4.4), CU(), 12, 3.0, 4.0)
        ex, ey = bx - 13 + i * 1.5, by + 10
        sh.part(sh.cap(bx - 1, by + 1, ex, ey, 2.0, 1.5), STD(), 11, 1.7, 1.8)
        sh.part(sh.cap(ex + 2, ey - 1.6, ex - 1.6, ey + 1.6, 2.3), ST(), 13, 1.2, 1.4)
        sh.flat(sh.ell(bx + 0.6, by - 1.6, 1.1, 1.0), YL(), 1.0, 79)
    sh.part(sh.cap(98, 80, 104, 92, 1.6), STD(), 6, 1.4, 1.5)
    sh.part(sh.poly([(100, 90), (110, 92), (108, 99), (104, 95), (99, 99)]), ST(), 9, 1.4, 1.6)
    sh.part(sh.ell(98, 80, 3.2, 3.2), CU(), 10, 2.0, 2.6)
    # Kupferleitungen am Rumpf
    sh.part(sh.cap(38, 60, 30, 64, 1.2), CU(), 17, 1.0, 1.2); sh.part(sh.cap(106, 40, 112, 30, 1.3), CU(), 17, 1.1, 1.2)
    sh.part(sh.cap(104, 58, 112, 66, 1.3), CU(), 17, 1.1, 1.2)
    return sh.render(outline=1)


def laser(L):
    """Laserstrahl mit weissem Kern und Muendungsblitz (Vordergrund-Farben)"""
    a = np.zeros((13, L), np.uint8)
    for y, c in zip(range(3, 10), (5, 14, 14, 12, 14, 14, 5)):
        a[y, 10:] = c
    fl = ["....5........", "...55..5.....", "5..5e5.55....", ".5.5eee5e5...", "..5eeeeeee5..", "55eeeeeeeeee5", "..5eeeeeee5..",
          ".5.5eee5e5...", "5..5e5.55....", "...55..5.....", "....5........"]
    f = from_ascii(fl, {"5": 5, "e": 14})
    a[1:12, 0:13] = np.where(f > 0, f, a[1:12, 0:13])
    a[5:8, 3:11] = 12
    return a


def hud_bar(W=320, H=20):
    from PIL import ImageDraw, ImageFont
    img = np.zeros((H, W, 3), np.uint8)
    for y in range(H):
        t = y / (H - 1)
        img[y] = np.array([64, 76, 112]) * (1 - t) + np.array([18, 22, 46]) * t
    img[0] = (190, 206, 236); img[1] = (120, 140, 180); img[H - 2] = (14, 16, 36); img[H - 1] = (4, 4, 14)
    im = Image.fromarray(img); d = ImageDraw.Draw(im)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 9)

    def well(x0, x1):
        d.rectangle([x0, 3, x1, H - 4], fill=(6, 8, 22))
        d.line([x0, 3, x1, 3], fill=(2, 2, 10)); d.line([x0, 3, x0, H - 4], fill=(2, 2, 10))
        d.line([x0, H - 4, x1, H - 4], fill=(150, 170, 210)); d.line([x1, 3, x1, H - 4], fill=(110, 130, 170))
    for x in (1, 62, 112, 160, 208, 318):
        d.line([x, 1, x, H - 2], fill=(160, 180, 220)); d.line([x + 1, 1, x + 1, H - 2], fill=(20, 24, 50))
        for yy in (3, H - 5):
            d.point((x - 2, yy), fill=(210, 226, 250)); d.point((x + 3, yy), fill=(210, 226, 250))
    well(5, 59); d.text((8, 4), "0252000", font=f, fill=(255, 226, 60))
    well(66, 109); d.ellipse([69, 5, 77, 13], fill=(120, 160, 220), outline=(10, 10, 30)); d.rectangle([73, 8, 77, 9], fill=(140, 255, 230))
    d.text((82, 4), "x04", font=f, fill=(255, 255, 255))
    well(116, 157); d.polygon([(124, 4), (129, 9), (124, 14), (119, 9)], fill=(70, 224, 255), outline=(255, 255, 255)); d.text((134, 4), "046", font=f, fill=(255, 255, 255))
    well(164, 205); d.ellipse([168, 5, 176, 13], fill=(236, 96, 224), outline=(104, 36, 150)); d.text((182, 4), "x03", font=f, fill=(255, 255, 255))
    well(212, 315)
    for i in range(16):
        c = (80, 220, 150) if i < 9 else ((255, 226, 60) if i < 12 else (60, 26, 44))
        d.rectangle([215 + i * 6, 6, 219 + i * 6, 13], fill=c)
        if i < 12:
            d.line([215 + i * 6, 6, 219 + i * 6, 6], fill=(255, 255, 255))
    return np.array(im)


def build():
    W, H, HUDH = 320, 256, 20
    img = np.zeros((H, W, 3), np.uint8)
    pat = bg_pattern()
    bgi = np.tile(pat, (4, 5))[:H - HUDH, :W]
    img[HUDH:] = np.array(BG, np.uint8)[bgi - 1]
    # ---- Vordergrund ----
    paste(img, pipe_h(320), 0, HUDH + 2, FG)                     # Deckenrohr
    paste(img, pipe_h(200, 3.4, ST), 120, HUDH + 16, FG)
    paste(img, column(196), 4, HUDH + 20, FG)                    # Energiesaeule links
    paste(img, pipe_v(120), 296, HUDH + 20, FG)
    dk = deck(20)
    paste(img, dk, 0, H - 20, FG); paste(img, dk, 0, H - 6, FG)
    paste(img, deck(5), 40, HUDH + 132, FG)                      # Plattform
    paste(img, pipe_v(64, 3.2, CU), 72, HUDH + 148, FG)
    for i, k in enumerate("PLSEB"):
        paste(img, icon(k), 44 + i * 15, HUDH + 114, FG)
    # Boss mit Treffern
    paste(img, boss(), 150, HUDH + 44, FG)
    paste(img, fireball(13, 1), 176, HUDH + 78, FG); paste(img, fireball(9, 2), 196, HUDH + 96, FG)
    paste(img, fireball(6, 3), 168, HUDH + 100, FG); paste(img, fireball(16, 4), 228, HUDH + 112, FG)
    for (x, y) in ((120, 100), (96, 150), (140, 176), (60, 70)):
        paste(img, flame_shot(), x, HUDH + y, FG)
    # Held feuert den Laser
    hy = H - 20 - 48
    paste(img, laser(120), 68, hy + 14, FG)
    paste(img, mock.hero(None), 26, hy, HERO)
    paste(img, mock.walker(0.3), 236, H - 20 - 35, mock.FG)
    img[:HUDH] = hud_bar()
    return img


if __name__ == "__main__":
    img = build()
    Image.fromarray(img).save("/home/claude/tlh/build/stiltest4_1x.png")
    Image.fromarray(img).resize((960, 768), Image.NEAREST).save("/home/claude/tlh/build/stiltest4.png")
    print("ok")
