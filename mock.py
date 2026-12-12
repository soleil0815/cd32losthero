"""Stiltest 0.11: ein Bild in echter Amiga-Aufloesung (320 x 256) mit den echten Farbgrenzen:
Vordergrund 15 Farben, Hintergrund 15 Farben, Held 15 Sprite-Farben, Himmel per Copper, Anzeige eigene Farben.
"""
import numpy as np
from math import sin, cos, pi
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
from forge import Sheet, Mat, BAY, LIGHT, HALF, S, from_ascii

# Welt im Stil des Panzeranzugs: Geschuetzmetall, gedeckter Rost/Bronze, Leuchtfarben nur als Akzent
FG = [(8, 9, 16), (40, 22, 22), (78, 40, 30), (128, 70, 42), (186, 112, 52), (232, 170, 86),
      (12, 48, 56), (32, 116, 120), (30, 36, 50), (62, 74, 96), (120, 136, 160), (226, 232, 240),
      (230, 50, 90), (255, 170, 40), (40, 210, 220)]
# Panzeranzug in Geschuetzmetall, tuerkises Visier, orange Akzente; Gold fuer den Gleiter
HERO = [(8, 9, 16), (26, 30, 44), (44, 52, 72), (70, 82, 106), (108, 124, 150), (184, 196, 214),
        (122, 46, 14), (224, 112, 34), (255, 180, 88), (150, 104, 26), (234, 186, 66), (34, 38, 50),
        (14, 150, 160), (110, 240, 228), (255, 246, 210)]


# ============================================================ Held
def hero(ph=None, pose=None):
    """schlanker Held in Kampfhaltung. ph None = Stand, sonst Laufphase 0..1; pose 'jump' / 'duck'"""
    sh = Sheet(48, 48)
    D = 0.18
    ST = Mat([2, 3, 4, 5, 6], dith=D); RD = Mat([7, 8, 8, 9, 6], dith=D); GD = Mat([10, 10, 11, 6], dith=D)
    GN = Mat([12, 12, 3, 4, 5], dith=D); VS = Mat([13, 14, 6], "glow", dith=0.2); BL = Mat([2, 3, 3, 4], dith=D)
    DK = Mat([1, 12, 12, 3], dith=D)
    run = ph is not None
    if not run:
        a1, s1, a2, s2 = -0.36, -0.20, 0.34, 0.02
        HY = 27.4; lean = 0.0
    else:
        # Rennzyklus aus Schluesselbildern: Aufsetzen, Abfedern, Stand, Abdruck, Abheben,
        # Ferse hoch, Durchschwung, Knie hoch, Ausholen, Strecken (zweites Bein um 5 Bilder versetzt)
        KA = [0.78, 0.46, 0.04, -0.42, -0.78, -0.62, -0.05, 0.66, 0.98, 0.92]
        KB = [0.12, 0.58, 0.36, 0.14, 0.34, 1.50, 1.80, 1.56, 0.86, 0.34]
        i = int(round(ph * 10)) % 10; j = (i + 5) % 10
        a2, s2 = KA[i], KA[i] - KB[i]
        a1, s1 = KA[j], KA[j] - KB[j]
        reach = lambda a, s_: cos(a) * 9.2 + cos(s_) * 8.6
        HY = min(28.2, 44.6 - max(reach(a1, s1), reach(a2, s2))) - (1.4 if i in (4, 9) else 0.0)
        lean = 2.0
    if pose == "jump":
        a1, s1, a2, s2 = -0.55, -1.25, 0.95, -0.35
        HY = 26.0; lean = 0.6
    if pose == "duck":
        a1, s1, a2, s2 = -0.2, -1.5, 1.15, -0.25
        HY = 33.6; lean = 0.8
    dy = HY - 26.6                                  # Oberkoerper folgt der Huefte
    if pose == "jump":
        dy = 0.0

    def leg(hipx, a_th, a_sh, base, front):
        kx, ky = hipx + sin(a_th) * 9.2, HY + cos(a_th) * 9.2
        ax, ay = kx + sin(a_sh) * 8.6, ky + cos(a_sh) * 8.6
        ay = min(ay, 44.6)
        if pose == "jump" and not front:
            ay = min(ay, 40.0)
        sh.part(sh.cap(hipx, HY, kx, ky, 3.2, 2.5), ST, base, 2.6, 2.6)                       # Oberschenkel
        sh.part(sh.cap(hipx + 0.9, HY + 1.0, kx + 0.8, ky - 2.8, 0.9), BL, base + 1.6, 0.5, 0.8)   # Seitenplatte
        sh.part(sh.cap(kx, ky + 1.0, ax, ay, 2.8, 2.0), ST, base + 0.5, 2.3, 2.3)              # Schienbeinschale
        sh.part(sh.cap(kx - 0.9, ky + 2.2, ax - 0.9, ay - 1.0, 0.8), DK, base + 0.2, 0.5, 0.6)  # Wade
        sh.part(sh.ell(kx + 0.4, ky, 2.5, 2.3), ST, base + 3, 1.6, 1.9)
        sh.flat(sh.ell(kx + 0.9, ky - 0.2, 0.9, 0.8), Mat([8]), 1, 50 + base)                         # Knie
        sh.groove(sh.line(kx - 1.4, ky + 4.6, kx + 2.0, ky + 4.2), 0.35)
        fx = ax
        sh.part(sh.poly([(fx - 2.0, ay + 2.4), (fx - 2.0, ay - 0.2), (fx + 0.8, ay - 1.2), (fx + 2.4, ay + 0.2),
                         (fx + 4.8, ay + 1.2), (fx + 5.2, ay + 2.4)]), ST, base + 1, 1.6, 1.5)
        sh.part(sh.poly([(fx + 2.2, ay + 0.6), (fx + 4.8, ay + 1.3), (fx + 5.2, ay + 2.4), (fx + 2.0, ay + 2.4)]), BL, base + 2.5, 0.9, 0.9)  # Kappe
        sh.part(sh.box(fx - 2.0, ay + 1.8, fx + 5.2, ay + 2.5), DK, base + 4, 0.4, 0.4, "bevel")
        sh.part(sh.box(fx - 1.6, ay - 1.0, fx + 1.4, ay - 0.2), GD, base + 4, 0.4, 0.4)
    L = lean
    leg(21.8 + L * 0.4, a1, s1, 0, False)
    # hinterer Arm: greift von unten an die Waffe
    sh.part(sh.cap(19.8 + L, 14.6 + dy, 22.6 + L, 20.4 + dy, 1.5), DK, 1, 1.3, 1.3)
    sh.part(sh.cap(22.6 + L, 20.6 + dy, 32.0, 23.6, 1.3), ST, 1.2, 1.1, 1.1)
    # Tornister mit Duesen und Antenne
    bx = 14.4 + L * 0.6
    sh.part(sh.box(bx, 12.2 + dy, bx + 4.2, 20.4 + dy, 1.0), GN, 2, 1.6, 1.5)
    sh.groove(sh.line(bx + 0.6, 14.8 + dy, bx + 3.6, 14.8 + dy), 0.35); sh.groove(sh.line(bx + 0.6, 17.4 + dy, bx + 3.6, 17.4 + dy), 0.35)
    sh.part(sh.box(bx + 0.5, 20.0 + dy, bx + 1.9, 21.9 + dy), GD, 2.5, 0.7, 0.6); sh.part(sh.box(bx + 2.3, 20.0 + dy, bx + 3.7, 21.9 + dy), GD, 2.5, 0.7, 0.6)
    sh.part(sh.cap(bx + 1.0, 12.4 + dy, bx - 0.2, 6.4 + dy, 0.45), DK, 2, 0.4, 0.4)
    sh.flat(sh.ell(bx - 0.3, 6.0 + dy, 0.75, 0.75), Mat([8]), 1, 3)
    # Becken und Bauchsegmente
    sh.part(sh.poly([(20.0 + L * 0.4, 22.6 + dy), (26.4 + L * 0.4, 22.6 + dy), (27.0, 27.8 + dy), (23.4, 29.2 + dy), (19.8, 27.8 + dy)]), DK, 4, 1.6, 1.8)
    sh.part(sh.poly([(20.4 + L * 0.6, 17.4 + dy), (26.2 + L * 0.6, 17.4 + dy), (25.8 + L * 0.4, 23.0 + dy), (20.8 + L * 0.4, 23.0 + dy)]), ST, 5, 1.8, 2.0)
    sh.groove(sh.line(20.8 + L * 0.5, 19.3 + dy, 26.0 + L * 0.5, 19.1 + dy), 0.4); sh.groove(sh.line(20.9 + L * 0.5, 21.0 + dy, 25.9 + L * 0.5, 20.8 + dy), 0.4)
    sh.part(sh.box(19.8 + L * 0.4, 22.0 + dy, 26.8 + L * 0.4, 23.6 + dy), RD, 8, 0.7, 0.7)                   # Guertel
    for bx_ in (20.2, 22.6, 25.0):                                                                                # Taschen
        sh.part(sh.box(bx_ + L * 0.4, 21.8 + dy, bx_ + 1.9 + L * 0.4, 24.6 + dy, 0.3), RD, 9, 0.9, 0.9)
        sh.groove(sh.line(bx_ + L * 0.4, 22.6 + dy, bx_ + 1.9 + L * 0.4, 22.6 + dy, 0.22), 0.45)
    # Brustkorb: breite Schultern, schmale Taille
    sh.part(sh.poly([(17.4 + L, 11.0 + dy), (28.6 + L, 11.0 + dy), (29.8 + L, 14.6 + dy), (26.8 + L * 0.7, 18.4 + dy), (19.8 + L * 0.7, 18.4 + dy), (17.0 + L, 15.0 + dy)]), ST, 6, 2.8, 3.0)
    sh.part(sh.poly([(22.6 + L, 12.0 + dy), (27.6 + L, 12.0 + dy), (28.2 + L, 14.4 + dy), (25.6 + L, 16.6 + dy), (22.8 + L, 16.0 + dy)]), ST, 7.6, 1.5, 1.7)     # Brustplatte
    sh.part(sh.poly([(19.0 + L, 12.4 + dy), (22.0 + L, 12.4 + dy), (22.2 + L, 15.8 + dy), (20.2 + L, 17.0 + dy)]), BL, 7.2, 0.9, 1.2)                         # Flanke
    sh.flat(sh.box(24.8 + L, 13.3 + dy, 27.0 + L, 14.2 + dy), VS, 1.0, 20)
    sh.groove(sh.line(23.2 + L, 15.2 + dy, 26.4 + L, 15.6 + dy), 0.3)
    leg(24.6 + L * 0.4, a2, s2, 6, True)
    # Kopf: Helm mit Stirnwulst, breitem Visier und Atemmaske
    hx, hy = 23.4 + L * 1.2, 6.0 + dy
    sh.part(sh.box(hx - 1.6, hy + 3.2, hx + 1.2, hy + 5.6), DK, 5.5, 0.8, 0.8)
    sh.part(sh.ell(hx, hy, 4.9, 4.9), ST, 9, 4.2, 4.6)
    sh.part(sh.poly([(hx - 3.6, hy - 1.4), (hx - 6.4, hy - 3.6), (hx - 2.6, hy - 3.0), (hx - 1.8, hy - 1.6)]), RD, 8.5, 0.9, 1.0)     # Finne
    sh.part(sh.poly([(hx - 3.0, hy - 3.0), (hx + 0.2, hy - 4.9), (hx + 2.6, hy - 3.9), (hx + 0.2, hy - 2.4)]), BL, 12, 0.7, 1.0)      # Scheitelplatte
    sh.part(sh.poly([(hx - 0.6, hy - 1.9), (hx + 4.3, hy - 1.3), (hx + 4.4, hy - 0.5), (hx - 0.6, hy - 1.1)]), ST, 13, 0.6, 0.6)      # Stirnwulst
    sh.flat(sh.poly([(hx - 0.4, hy - 0.7), (hx + 4.2, hy - 0.3), (hx + 4.0, hy + 1.9), (hx - 0.4, hy + 1.5)]), VS, 0.35, 30)        # Visier
    sh.flat(sh.poly([(hx + 0.6, hy - 0.5), (hx + 3.6, hy - 0.2), (hx + 3.5, hy + 0.5), (hx + 0.6, hy + 0.2)]), VS, 1.0, 31)
    sh.flat(sh.box(hx + 2.4, hy - 0.4, hx + 3.2, hy + 0.2), Mat([6]), 1, 32)
    sh.part(sh.poly([(hx + 0.2, hy + 2.0), (hx + 3.8, hy + 2.3), (hx + 3.2, hy + 4.2), (hx + 0.6, hy + 4.0)]), DK, 13, 0.7, 0.8)       # Atemmaske
    sh.groove(sh.line(hx + 1.0, hy + 3.1, hx + 3.0, hy + 3.2), 0.3)
    # Waffenarm: Ellbogen angewinkelt, die Waffe liegt am Koerper an
    gy = 7.0 if pose == "duck" else 0.0
    if run:
        gy = (0.0, 0.7, 0.4, -0.5, -0.7, 0.0, 0.7, 0.4, -0.5, -0.7)[int(round(ph * 10)) % 10]
    sx, sy = 20.4 + L, 13.8 + dy
    ex, ey = 22.8 + L * 0.6, 19.4 + dy * 0.6 + gy * 0.4
    sh.part(sh.cap(sx, sy, ex, ey, 2.4, 2.0), ST, 14, 2.0, 2.0)
    sh.part(sh.cap(ex, ey, 27.0, 21.6 + gy, 2.0, 1.7), ST, 14.5, 1.6, 1.6)
    sh.part(sh.ell(ex, ey, 1.5, 1.5), BL, 15.5, 0.9, 1.2)
    sh.part(sh.ell(sx - 0.2, sy - 0.6, 4.2, 3.6), ST, 16.5, 2.6, 2.8)
    sh.part(sh.poly([(sx - 4.0, sy + 0.8), (sx + 3.8, sy + 0.8), (sx + 3.2, sy + 2.6), (sx - 3.4, sy + 2.6)]), RD, 16.8, 0.8, 0.8)
    sh.oy = gy
    # Waffe: schlankes Gewehr - Schaft, Gehaeuse, Kuehlmantel, langer Lauf (Mitte y = 21, Ende x = 42)
    sh.part(sh.poly([(22.4, 20.0), (25.0, 19.6), (25.0, 22.4), (22.8, 23.2)]), DK, 12, 0.8, 0.9)                      # Schaft
    sh.part(sh.poly([(24.6, 19.4), (30.4, 19.2), (30.8, 22.4), (28.0, 23.0), (24.6, 22.6)]), GN, 12.5, 1.3, 1.5)        # Gehaeuse
    sh.part(sh.box(30.2, 19.6, 35.0, 22.2, 0.4), GN, 16, 1.2, 1.2)                                                    # Kuehlmantel
    for x in (31.0, 32.5, 34.0):
        sh.flat(sh.box(x, 20.2, x + 0.6, 21.6), Mat([1]), 0, 44)
    sh.part(sh.cap(34.8, 20.7, 41.0, 20.7, 0.85), GN, 15, 0.85, 0.85)                                                  # Lauf
    sh.part(sh.box(37.2, 19.6, 38.0, 21.8), ST, 17, 0.4, 0.4)                                                          # Laufring
    sh.part(sh.box(40.4, 19.4, 41.7, 22.0, 0.4), GD, 18, 0.6, 0.6)                                                     # Muendung
    sh.part(sh.box(25.6, 18.2, 29.0, 19.4, 0.4), DK, 17, 0.5, 0.5)                                                     # Visierschiene
    sh.flat(sh.box(26.4, 18.3, 27.4, 18.9), VS, 1.0, 45)
    sh.part(sh.poly([(26.8, 22.8), (28.8, 22.6), (28.4, 25.6), (26.6, 25.2)]), DK, 13, 0.7, 0.8)                        # Griff
    sh.part(sh.poly([(30.6, 22.2), (33.4, 22.2), (32.8, 24.6), (31.0, 24.4)]), DK, 13, 0.6, 0.7)                        # Magazin
    sh.part(sh.ell(27.4, 21.8, 1.4, 1.3), ST, 19, 1.0, 1.2)                                                            # Hand
    sh.oy = 0.0
    # Schulterpanzer: kantig, mit Goldrand und Glanzkante
    px, py = 19.8 + L, 13.2 + dy
    sh.part(sh.poly([(px - 2.6, py - 1.2), (px + 0.4, py - 2.6), (px + 3.0, py - 1.6), (px + 2.6, py + 1.4), (px - 0.2, py + 2.4), (px - 2.6, py + 1.0)]), ST, 20, 1.7, 1.9)
    sh.part(sh.poly([(px - 2.4, py + 0.8), (px - 0.2, py + 2.0), (px + 2.5, py + 1.1), (px + 2.6, py + 1.8), (px - 0.2, py + 2.9), (px - 2.7, py + 1.4)]), DK, 22, 0.4, 0.4)
    return sh.render(outline=1, outline_hi=2)


# ============================================================ Fels (periodisch)
def rock_tex(N=64, n=15, seed=21, bev=10.0, hmax=8.0):
    rng = np.random.default_rng(seed)
    M = N * S
    pts = rng.uniform(0, M, (n, 2))
    tilt = rng.uniform(-0.04, 0.04, (n, 2))
    yy, xx = np.mgrid[0:M, 0:M] + 0.5
    best = np.full((M, M), 1e9); lab = np.zeros((M, M), int); vx = np.zeros((M, M)); vy = np.zeros((M, M))
    for i, (px, py) in enumerate(pts):
        for ox in (-M, 0, M):
            for oy in (-M, 0, M):
                dx = xx - px - ox; dy = (yy - py - oy) * 1.2          # etwas flachere Brocken
                d = np.hypot(dx, dy)
                c = d < best
                best[c] = d[c]; lab[c] = i; vx[c] = dx[c]; vy[c] = dy[c]
    bnd = (lab != np.roll(lab, 1, 0)) | (lab != np.roll(lab, 1, 1))
    big = np.tile(~bnd, (3, 3))
    d = ndi.distance_transform_edt(big)[M:2 * M, M:2 * M] / S
    k = np.clip(d / bev, 0, 1)
    hgt = hmax * np.sqrt(1 - (1 - k) ** 2) + (tilt[lab, 0] * vx + tilt[lab, 1] * vy) / S
    nz_ = pnoise(M, 16, seed + 3) * 0.5 + pnoise(M, 64, seed + 4) * 0.45
    hgt = ndi.gaussian_filter(hgt, 2.2 * S, mode="wrap") * 1.35 + nz_
    hgt = hgt + pnoise(M, 96, seed + 7) * 0.5
    gx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * S / 2
    gy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * S / 2
    nz = 1 / np.sqrt(gx * gx + gy * gy + 1); nx = -gx * nz; ny = -gy * nz
    diff = np.clip(nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2], 0, 1)
    tone = 0.10 + 1.05 * diff ** 1.25
    spec = np.clip(nx * HALF[0] + ny * HALF[1] + nz * HALF[2], 0, 1) ** 10
    tone = np.clip(tone + spec * 0.4 - 0.12 * (1 - k) ** 2, 0, 1)
    gap = d < 0.85
    tone[gap] = 0
    t = tone.reshape(N, S, N, S).mean((1, 3))
    grain = np.random.default_rng(seed + 11).random((N, N))
    t = np.clip(t + (grain - 0.5) * 0.16 + (grain > 0.965) * 0.25 - (grain < 0.03) * 0.25, 0, 1)
    g = gap.reshape(N, S, N, S).mean((1, 3)) > 0.45
    return t, g


def pnoise(M, cells, seed):
    g = np.random.default_rng(seed).random((cells, cells))
    y = np.arange(M) * cells / M; x = y.copy()
    y0 = np.floor(y).astype(int); x0 = y0.copy()
    f = y - y0; f = f * f * (3 - 2 * f)
    fy = f[:, None]; fx = f[None, :]
    y1 = (y0 + 1) % cells; x1 = y1.copy()
    return (g[y0][:, x0] * (1 - fx) + g[y0][:, x1] * fx) * (1 - fy) + (g[y1][:, x0] * (1 - fx) + g[y1][:, x1] * fx) * fy


def ramp_idx(t, ramp, ox=0, oy=0, dith=1.0):
    h, w = t.shape
    yy, xx = np.mgrid[0:h, 0:w]
    b = BAY[(yy + oy) % 4, (xx + ox) % 4]
    n = len(ramp)
    i = np.clip(np.floor(t * (n - 1) + (b - 0.5) * dith + 0.5), 0, n - 1).astype(int)
    return np.array(ramp)[i]


# ============================================================ Gegner und Dinge (Vordergrund-Palette)
STL = lambda: Mat([9, 10, 11, 12]); DRK = lambda: Mat([1, 9, 10, 11]); RDM = lambda: Mat([2, 13, 13, 6, 12])
YLW = lambda: Mat([4, 5, 14, 12]); CYG = lambda: Mat([9, 15, 12], "glow", dith=0.6); RDG = lambda: Mat([13, 14, 12], "glow", dith=0.6)


def walker(ph=0.0, size=(40, 36), k=1.0, oy=0.0):
    sh = Sheet(size[0], size[1], k, 0.0, oy)
    s = sin(ph * 2 * pi)
    for hipx, sg, base in ((24, -1, 0), (17, 1, 8)):
        kx, ky = hipx + 4 + 2.5 * s * sg, 23
        fx, fy = kx - 5 - 2 * s * sg, 31.5
        sh.part(sh.cap(hipx, 17, kx, ky, 2.6, 2.0), STL(), base, 2.2, 2.2)
        sh.part(sh.cap(kx, ky, fx, fy, 2.0, 1.6), STL(), base + 0.5, 1.8, 1.8)
        sh.part(sh.ell(kx, ky, 2.4, 2.4), YLW(), base + 3, 1.6, 2.0)
        sh.part(sh.poly([(fx - 4.5, 34), (fx - 3, 31), (fx + 2.5, 30.6), (fx + 3.5, 34)]), DRK(), base + 2, 1.6, 1.6)
    sh.part(sh.ell(21, 13, 11.5, 8.5), STL(), 4, 6.0, 7.0)                       # Rumpfkapsel
    sh.part(sh.poly([(11, 15), (31, 15), (29, 20.5), (13, 20.5)]), DRK(), 3.5, 2.0, 2.0)
    sh.part(sh.poly([(9.6, 9.5), (17.5, 6.2), (19, 12.4), (11, 14.6)]), Mat([9, 15, 15, 12]), 9, 1.6, 2.2)  # Kanzel
    sh.groove(sh.line(20.5, 5.2, 22, 20.4)); sh.groove(sh.line(27, 7, 28, 19))
    sh.part(sh.box(22.5, 15.4, 30.5, 17.2), YLW(), 10, 0.7, 0.7)
    for x in (23.5, 26, 28.5):
        sh.flat(sh.poly([(x, 15.4), (x + 1.2, 15.4), (x + 0.4, 17.2), (x - 0.8, 17.2)]), Mat([1]), 0, 60)
    sh.part(sh.cap(12, 17.5, 3, 18.5, 1.6), DRK(), 9, 1.5, 1.5)                 # Kanone
    sh.part(sh.box(1.6, 16.6, 4.2, 20.4, 0.6), STL(), 11, 1.0, 0.8)
    sh.flat(sh.ell(24.4, 9.4, 1.5, 1.3), RDG(), 1.0, 61)
    sh.part(sh.cap(30, 7, 34, 2.5, 0.6), DRK(), 2, 0.5, 0.5); sh.flat(sh.ell(34.2, 2.2, 1.0, 1.0), RDG(), 0.8, 62)
    return sh.render(outline=1)


def flyer(ph=0, size=(40, 26), k=1.0, oy=0.0):
    sh = Sheet(size[0], size[1], k, 0.0, oy)
    sh.part(sh.poly([(4, 13.5), (20, 8.5), (36, 13.5), (20, 18.5)]), STL(), 2, 4.0, 5.5)        # Diskus
    sh.part(sh.ell(20, 11.5, 8.5, 6.5), STL(), 4, 5.5, 6.0)
    sh.part(sh.ell(17.5, 9.6, 5.2, 3.3), Mat([9, 15, 15, 12]), 9, 2.2, 2.8)                    # Kuppel
    sh.part(sh.poly([(8, 14.4), (32, 14.4), (27, 19.6), (13, 19.6)]), DRK(), 1.5, 2.2, 2.2)
    sh.part(sh.poly([(26, 6.5), (35.5, 1.8), (33.6, 8.8)]), RDM(), 6, 1.2, 1.4)                # Finne
    sh.part(sh.poly([(27, 17.5), (36, 22.5), (31, 17)]), RDM(), 0.5, 1.2, 1.4)
    sh.part(sh.cap(13, 19.5, 6, 21.5, 1.3), DRK(), 6, 1.2, 1.2)
    sh.flat(sh.ell(5.2, 21.7, 1.1, 1.1), RDG(), 1.0, 60)
    for x in (12.5, 17, 21.5, 26):
        sh.flat(sh.ell(x, 15.8, 0.9, 0.8), YLW() if ph == 0 else RDG(), 1.0, 61)
    sh.flat(sh.poly([(35, 12), (39.5, 13.5), (35, 15)]), RDG(), 0.7 if ph else 1.0, 59)
    return sh.render(outline=1)


def turret(size=(32, 22), oy=0.0):
    sh = Sheet(size[0], size[1], 1.0, 0.0, oy)
    sh.part(sh.poly([(4, 21), (28, 21), (25, 15), (7, 15)]), STL(), 2, 2.4, 2.4, "bevel")
    sh.part(sh.box(5, 19.2, 27, 20.8), YLW(), 6, 0.6, 0.6)
    for x in range(6, 27, 4):
        sh.flat(sh.poly([(x, 19.2), (x + 1.6, 19.2), (x + 0.6, 20.8), (x - 1, 20.8)]), Mat([1]), 0, 60)
    sh.part(sh.ell(17, 11.5, 7.6, 6.8), STL(), 5, 5.0, 6.0)
    sh.part(sh.cap(13, 9, 3, 6, 1.9, 1.5), DRK(), 8, 1.7, 1.7)
    sh.part(sh.cap(13.5, 12.2, 3.6, 10.2, 1.7, 1.4), DRK(), 8.5, 1.5, 1.5)
    sh.part(sh.box(1.4, 4.2, 4, 8, 0.6), STL(), 10, 0.9, 0.8); sh.part(sh.box(2, 8.6, 4.6, 12, 0.6), STL(), 10, 0.9, 0.8)
    sh.groove(sh.line(17.5, 5, 18.5, 17.5))
    sh.flat(sh.ell(20.6, 9.8, 1.7, 1.5), RDG(), 1.0, 61)
    return sh.render(outline=1)


def orb(kind):
    """Extras 16 x 16: 'P' Plasma, 'L' Laser, 'E' Energie, 'S' Satellit"""
    sh = Sheet(16, 16)
    core = {"P": YLW(), "L": CYG(), "E": RDG(), "S": STL()}[kind]
    sh.part(sh.ell(8, 8, 6.6, 6.6), STL(), 0, 5.5, 6.4)
    sh.part(sh.ell(8, 8, 4.4, 4.4), Mat([1, 9]), 5, 0.4, 0.6)
    glow = {"P": Mat([5, 14, 12], "glow", dith=0.6), "L": CYG(), "E": RDG(), "S": Mat([9, 10, 11, 12])}[kind]
    sh.part(sh.ell(8, 8, 3.6, 3.6), glow, 6, 2.4, 3.6)
    sh.flat(sh.ell(6.6, 6.4, 1.1, 0.9), Mat([12]), 1, 50)
    for a in range(4):
        x, y = 8 + 5.6 * cos(a * pi / 2 + pi / 4), 8 + 5.6 * sin(a * pi / 2 + pi / 4)
        sh.flat(sh.ell(x, y, 0.75, 0.75), Mat([14 if kind != "L" else 15]), 1, 51)
    return sh.render(outline=1)


K = {"o": 1, "w": 12, "c": 15, "d": 9, "m": 10, "s": 11, "r": 13, "y": 14, "5": 5, "6": 6, "4": 4, "3": 3, "2": 2, "g": 8, "G": 7}
GEM = [from_ascii(r, K) for r in ([
    "................", ".......oo.......", "......owwo......", ".....owcwmo.....", "....owccwcmo....",
    "...owcccwccmo...", "..owwwwwwmmmmo..", "..occcccwcccdo..", "..odcccwcccddo..", "...odccwccddo...",
    "....odcwcddo....", ".....odwddo.....", "......oddo......", ".......oo.......", "................",
    "................"], [
    "................", ".......oo.......", "......owwo......", "......owco......", ".....owccmo.....",
    ".....owccmo.....", "....owwwmmmo....", "....occwccdo....", "....odcwcddo....", ".....ocwcdo.....",
    ".....odwddo.....", "......owdo......", "......oddo......", ".......oo.......", "................",
    "................"])]


def platform(wt=3):
    sh = Sheet(16 * wt, 16)
    W = 16 * wt
    sh.part(sh.box(0.5, 1, W - 0.5, 9.5, 1.2), STL(), 2, 2.6, 2.6, "bevel")
    sh.part(sh.box(2, 9, W - 2, 12.5), DRK(), 1, 1.2, 1.2, "bevel")
    for x in range(8, W - 4, 16):
        sh.part(sh.poly([(x - 4, 12), (x + 4, 12), (x + 2, 15.6), (x - 2, 15.6)]), DRK(), 0.5, 1.0, 1.0, "bevel")
    sh.part(sh.box(2.5, 2.2, W - 2.5, 4.2), YLW(), 6, 0.5, 0.5)
    for x in range(3, W - 3, 5):
        sh.flat(sh.poly([(x, 2.2), (x + 2.2, 2.2), (x + 0.8, 4.2), (x - 1.4, 4.2)]), Mat([1]), 0, 60)
    for x in range(4, W - 2, 8):
        sh.part(sh.ell(x, 7, 0.9, 0.9), STL(), 7, 0.8, 0.9)
    sh.flat(sh.box(W / 2 - 3, 10.2, W / 2 + 3, 11.4), CYG(), 1.0, 61)
    return sh.render(outline=1)


def crate():
    sh = Sheet(16, 16)
    sh.part(sh.box(0.5, 0.5, 15.5, 15.5, 1.0), STL(), 0, 2.2, 2.2, "bevel")
    sh.part(sh.box(3, 3, 13, 13, 0.6), DRK(), 3, 1.0, 1.0, "bevel")
    sh.part(sh.poly([(8, 4.4), (11.6, 8), (8, 11.6), (4.4, 8)]), YLW(), 5, 1.4, 1.8)
    for (x, y) in ((2, 2), (14, 2), (2, 14), (14, 14)):
        sh.part(sh.ell(x, y, 0.8, 0.8), STL(), 6, 0.7, 0.8)
    return sh.render(outline=0)


def explosion(r=15):
    N = 34
    yy, xx = np.mgrid[0:N, 0:N]
    rng = np.random.default_rng(3)
    nz = pnoise(N, 5, 9)
    d = np.hypot(xx - N / 2, yy - N / 2) + (nz - 0.5) * 9
    t = np.clip(1 - d / r, 0, 1) ** 0.6
    out = ramp_idx(t, [2, 3, 13, 5, 14, 6, 12], dith=1.2)
    out[d > r] = 0
    for _ in range(14):
        a = rng.uniform(0, 2 * pi); rr = rng.uniform(r * 0.8, r + 3)
        y, x = int(N / 2 + sin(a) * rr), int(N / 2 + cos(a) * rr)
        if 0 <= y < N and 0 <= x < N:
            out[y, x] = 14
    return out


# ============================================================ Hintergrund (eigene 15 Farben) + Himmel
BGP = [(255, 255, 255), (255, 214, 206), (232, 150, 176), (150, 232, 222), (214, 250, 240), (124, 156, 206),
       (92, 112, 184), (70, 62, 152), (112, 82, 172), (170, 112, 184), (242, 172, 152), (40, 26, 92),
       (26, 14, 60), (190, 120, 150), (96, 190, 200)]


def sky_line(y):
    stops = [(0, (6, 10, 52)), (60, (14, 64, 134)), (120, (60, 170, 200)), (170, (236, 226, 160)), (215, (255, 176, 112)), (256, (240, 120, 110))]
    for (ya, ca), (yb, cb) in zip(stops, stops[1:]):
        if ya <= y <= yb:
            f = (y - ya) / (yb - ya)
            return tuple(int(ca[i] + (cb[i] - ca[i]) * f) for i in range(3))


def background(W=320, H=236):
    idx = np.zeros((H, W), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    b = BAY[yy.astype(int) % 4, xx.astype(int) % 4]
    rng = np.random.default_rng(2)
    for _ in range(40):                                   # Sterne oben
        y, x = rng.integers(0, 70), rng.integers(0, W)
        idx[y, x] = 1 if rng.random() > 0.5 else 6
    # grosser Mond mit Ring
    cx, cy, r = 236.0, 62.0, 40.0
    d = np.hypot(xx - cx, yy - cy)
    m = d < r
    lit = np.clip(((xx - cx) * -0.55 + (yy - cy) * -0.62) / r * 0.9 + np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)) * 0.75, 0, 1)
    cr = pnoise(256, 9, 4)[yy.astype(int) % 256, xx.astype(int) % 256]
    band = 0.10 * np.sin((yy - cy) * 0.5 + 3 * cr)
    ti = np.clip(lit + band, 0, 1)
    idx[m] = ramp_idx(ti, [8, 7, 6, 15, 4, 5], dith=1.0)[m]
    ex = (xx - cx) / (r * 1.75); ey = (yy - cy - (xx - cx) * 0.22) / (r * 0.30)
    rr = np.hypot(ex, ey)
    ring = (rr > 0.74) & (rr < 1.0) & ~(m & (ey < 0))
    idx[ring] = ramp_idx(np.clip(0.45 + 0.4 * np.sin(rr * 46), 0, 1), [9, 10, 3, 2], dith=0.8)[ring]
    # Wolkenbaender
    n = pnoise(256, 6, 11)[(yy * 3.2).astype(int) % 256, (xx * 0.8).astype(int) % 256]
    cm = (n > 0.60) & (yy > 96) & (yy < 168)
    t = np.clip(0.75 - (n - np.roll(n, 3, 0)) * 14, 0, 1)
    idx[cm] = ramp_idx(t, [3, 14, 2, 1, 1], dith=0.5)[cm]
    # ferne Tafelberge und Felsnadeln
    def ridge(base, amp, seed, freq):
        x = np.arange(W)
        r_ = np.random.default_rng(seed)
        h = np.zeros(W)
        for k in range(1, 6):
            h += amp / k * np.sin(x * freq * k + r_.uniform(0, 6.28))
        steps = np.round(h / 6) * 6
        return base - (h * 0.4 + steps * 0.6)
    for (base, amp, seed, freq, ramp) in ((176, 26, 3, 0.021, [7, 6, 6, 15]), (200, 34, 8, 0.027, [8, 9, 10, 11]), (226, 30, 5, 0.033, [13, 12, 8, 9])):
        hgt = ridge(base, amp, seed, freq)
        m = yy >= hgt[None, :]
        nn = pnoise(256, 24, seed)[yy.astype(int) % 256, xx.astype(int) % 256]
        gxn = nn - np.roll(nn, 2, 1)
        depth = (yy - hgt[None, :])
        t = np.clip(0.55 + gxn * 7 - depth / 90 + (depth < 2) * 0.5, 0, 1)
        idx[m] = ramp_idx(t, ramp, dith=1.0)[m]
    return idx


def background_game(P=640, H=640):
    """Hintergrund fuers Spiel: oben Himmel-Szene (periodisch 640), unten Hoehlenwand"""
    idx = np.zeros((H, P), np.uint8)
    top = np.concatenate([background(320, 300), background(320, 300)[:, ::1]], 1)
    yy, xx = np.mgrid[0:300, 0:P].astype(float)
    # zweite Haelfte ohne Mond: Mond nur einmal je Periode
    cx, cy, r = 236.0 + 320, 62.0, 78.0
    moon2 = (np.hypot(xx - cx, (yy - cy) * 1.0) < r) & (yy < 110) & (top > 0)
    keep = np.isin(top, (1, 6)) & (yy < 70)
    top[moon2 & ~keep] = 0
    idx[:300] = top
    tone, gap = rock_tex(64, 9, 31, 7.0, 5.0)
    wall = ramp_idx(tone * 0.9, [13, 13, 12, 12, 8, 8, 9], dith=0.6)
    wall[gap] = 13
    idx[300:] = np.tile(wall, (6, 10))[:H - 300, :P]
    idx[296:300] = 13
    return idx


# ============================================================ Anzeige oben (eigener Bereich mit eigenen Farben)
def hud(W=320, H=20):
    img = np.zeros((H, W, 3), np.uint8)
    for y in range(H):
        t = y / (H - 1)
        base = np.array([70, 84, 120]) * (1 - t) + np.array([22, 26, 50]) * t
        img[y] = base
    img[0] = (190, 206, 236); img[1] = (120, 140, 180); img[H - 2] = (14, 16, 36); img[H - 1] = (4, 4, 14)
    im = Image.fromarray(img); d = ImageDraw.Draw(im)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 9)

    def well(x0, x1):
        d.rectangle([x0, 3, x1, H - 4], fill=(8, 10, 26))
        d.line([x0, 3, x1, 3], fill=(4, 4, 12)); d.line([x0, 3, x0, H - 4], fill=(4, 4, 12))
        d.line([x0, H - 4, x1, H - 4], fill=(150, 170, 210)); d.line([x1, 3, x1, H - 4], fill=(110, 130, 170))
    for x in (2, 78, 150, 232, 317):
        d.line([x, 1, x, H - 2], fill=(160, 180, 220)); d.line([x + 1, 1, x + 1, H - 2], fill=(20, 24, 50))
    well(6, 74); d.text((9, 4), "0024750", font=f, fill=(255, 226, 60))
    well(82, 146)
    for i in range(4):                                    # Leben als Helme
        x = 86 + i * 11
        d.ellipse([x, 5, x + 8, 13], fill=(120, 160, 220), outline=(10, 10, 30)); d.rectangle([x + 4, 8, x + 8, 9], fill=(140, 255, 230))
    d.text((132, 4), "3", font=f, fill=(255, 130, 110))
    well(154, 228)
    for i in range(12):                                   # Energie
        c = (80, 220, 150) if i < 7 else ((255, 226, 60) if i < 9 else (60, 30, 50))
        d.rectangle([157 + i * 6, 6, 161 + i * 6, 13], fill=c)
        if i < 9:
            d.line([157 + i * 6, 6, 161 + i * 6, 6], fill=(255, 255, 255))
    well(236, 313)
    d.ellipse([240, 5, 248, 13], fill=(255, 226, 60), outline=(120, 30, 44)); d.text((252, 4), "PLASMA 2", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 8), fill=(60, 220, 255))
    return np.array(im)


# ============================================================ Zusammenbau
def paste(dst, idx, x, y, pal, flip=False):
    if flip:
        idx = idx[:, ::-1]
    h, w = idx.shape
    pal = np.array([(0, 0, 0)] + list(pal), np.uint8)
    for j in range(h):
        for i in range(w):
            v = idx[j, i]
            if v and 0 <= y + j < dst.shape[0] and 0 <= x + i < dst.shape[1]:
                dst[y + j, x + i] = pal[v]


def build():
    W, H, HUDH = 320, 256, 20
    img = np.zeros((H, W, 3), np.uint8)
    for y in range(H):
        img[y] = sky_line(y)
    bg = background(W, H - HUDH)
    paste(img, bg, 0, HUDH, BGP)
    # ---- Vordergrund-Kachelkarte (20 x 15, Zeile 0 = y 20) ----
    T = [[0] * 20 for _ in range(15)]
    def fill(x0, x1, top):
        for x in range(x0, x1 + 1):
            for y in range(top, 15):
                T[y][x] = 1
    fill(0, 6, 11); fill(7, 9, 13); fill(13, 15, 10); fill(16, 19, 8)
    fg = np.zeros((H, W), np.uint8)
    tone, gap = rock_tex()
    rk = ramp_idx(tone, [2, 2, 3, 4, 5, 5, 6], dith=0.6)
    rk[gap] = 1
    rng = np.random.default_rng(1)
    for ty in range(15):
        for tx in range(20):
            if not T[ty][tx]:
                continue
            y0, x0 = HUDH + ty * 16, tx * 16
            blk = rk[(ty * 16) % 64:(ty * 16) % 64 + 16, (tx * 16) % 64:(tx * 16) % 64 + 16].copy()
            top = ty == 0 or not T[ty - 1][tx]
            left = tx > 0 and not T[ty][tx - 1]
            right = tx < 19 and not T[ty][tx + 1]
            if left:
                blk[:, 0] = 1; blk[:, 1] = np.where(blk[:, 1] > 2, blk[:, 1] - 1, blk[:, 1])
            if right:
                blk[:, 15] = 1
            # tiefer im Fels dunkler
            depth = sum(1 for k in range(1, 4) if ty - k >= 0 and T[ty - k][tx])
            if depth >= 3:
                blk = np.where(blk > 2, blk - 1, blk)
            if top:                                         # Bewuchs: leuchtende Moosdecke mit Ranken
                for x in range(16):
                    gx = x0 + x
                    hgt = 5 + int(2.5 * (0.5 + 0.5 * sin(gx * 0.7)) + (gx * 7 % 5 == 0))
                    for y in range(hgt):
                        blk[y, x] = 8 if (y <= 1 or (y == 2 and (gx + y) % 2) or (y == 3 and gx % 4 == 0)) else (7 if y < hgt - 1 else 1)
                    if gx % 4 == 1:
                        blk[0, x] = 14 if gx % 12 == 1 else 12
                    if (gx * 13) % 11 == 0:
                        for y in range(hgt, hgt + 3 + gx % 4):
                            blk[y, x] = 7 if y % 2 else 8
            hh_ = min(16, H - y0)
            fg[y0:y0 + hh_, x0:x0 + 16] = blk[:hh_]
    # Pflanzen auf dem Boden
    def plant(x, ground, hgt, sway):
        for k in range(hgt):
            px = int(x + sway * sin(k * 0.5))
            fg[ground - k, px] = 8 if k % 3 else 7
            fg[ground - k, px + 1] = 7
            if k % 4 == 2:
                fg[ground - k - 1, px + 2] = 8; fg[ground - k - 1, px + 3] = 8; fg[ground - k, px + 3] = 7
            if k % 4 == 0 and k:
                fg[ground - k - 1, px - 1] = 8; fg[ground - k - 1, px - 2] = 8
        fg[ground - hgt, int(x + sway * sin(hgt * 0.5))] = 14
    for (x, g, hh, sw) in ((14, HUDH + 175, 14, 2), (20, HUDH + 175, 9, -2), (236, HUDH + 127, 16, 2.5), (300, HUDH + 127, 10, -2), (208, HUDH + 159, 8, 1.5)):
        plant(x, g, hh, sw)
    paste(img, fg, 0, 0, FG)
    # Plattform, Kisten, Extras
    pf = platform(4)
    paste(img, pf, 112, HUDH + 104, FG)
    paste(img, crate(), 264, HUDH + 112, FG); paste(img, crate(), 280, HUDH + 112, FG); paste(img, crate(), 272, HUDH + 96, FG)
    for i, x in enumerate((118, 134, 150, 166)):
        paste(img, GEM[i % 2], x, HUDH + 84 - (2 if i % 2 else 0), FG)
    paste(img, orb("P"), 58, HUDH + 120, FG); paste(img, orb("L"), 196, HUDH + 60, FG)
    paste(img, orb("E"), 228, HUDH + 60, FG); paste(img, orb("S"), 180, HUDH + 84, FG)
    # Gegner
    paste(img, walker(0.2), 214, HUDH + 160 - 35, FG)
    paste(img, flyer(0), 150, HUDH + 40, FG); paste(img, flyer(1), 258, HUDH + 24, FG)
    paste(img, turret(), 120, HUDH + 104 - 21, FG)
    paste(img, explosion(), 186, HUDH + 118, FG)
    # Held + Schuesse (Sprite-Farben)
    paste(img, hero(None), 30, HUDH + 176 - 48, HERO)
    paste(img, hero(0.13), 76, HUDH + 176 - 48, HERO)
    bolt = from_ascii(["...oooooooo.....", ".ooyyyyyyyyoo...", "oyywwwwwwwwyyo..", ".ooyyyyyyyyoo...", "...oooooooo....."], {"o": 13, "y": 14, "w": 6})
    for (x, y) in ((126, 148), (150, 141), (152, 155), (176, 132)):
        paste(img, bolt, x, HUDH + y - 20, HERO)
    img[:HUDH] = hud()
    return img


if __name__ == "__main__":
    img = build()
    Image.fromarray(img).save("/home/claude/tlh/build/stiltest_1x.png")
    Image.fromarray(img).resize((960, 768), Image.NEAREST).save("/home/claude/tlh/build/stiltest.png")
    print("ok")
