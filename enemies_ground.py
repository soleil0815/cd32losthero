"""The Lost Hero - Boden-Gegner im neuen Stil (forge): Kriech-Mech, Kampfandroid, Sprung-Mech, Geschuetz.

Alle blicken nach links. Jede Funktion liefert ein Indexbild (uint8, 0 = durchsichtig) in der
Vordergrund-Palette mock.FG; die Standflaeche liegt auf der untersten Zeile.
"""
import numpy as np
from math import sin, cos, pi
from forge import Sheet, Mat

D = 0.18
ST = lambda: Mat([9, 10, 11, 12], dith=D)                 # Stahl
STH = lambda: Mat([10, 11, 11, 12], dith=D)               # heller Stahl (Lichtseite)
STD = lambda: Mat([1, 9, 9, 10], dith=D)                  # dunkler Stahl
STM = lambda: Mat([9, 9, 10, 11], dith=D)                 # mittlerer Stahl
CU = lambda: Mat([2, 3, 4, 5, 6], dith=D)                 # Kupfer
RD = lambda: Mat([2, 13, 13, 5, 6], dith=D)               # roter Lack
YL = lambda: Mat([4, 5, 14, 14, 12], dith=D)              # gelber Lack
BLK = lambda: Mat([1])
RG = lambda: Mat([13, 14, 12], "glow", dith=0.1)          # rotes Licht
CY = lambda: Mat([9, 15, 12], "glow", dith=0.1)           # cyan Licht
YG = lambda: Mat([5, 14, 12], "glow", dith=0.1)           # gelbes Licht


# ---------------------------------------------------------------- Hilfen
def rivet(sh, x, y, base=40, r=0.55):
    sh.part(sh.ell(x, y, r, r), STH(), base, 0.5, r)


def slot(sh, x0, y0, x1, y1, base=60):
    """dunkler Schlitz mit heller Unterkante"""
    sh.flat(sh.box(x0, y0, x1, y1), BLK(), 0, base)


def lamp(sh, x, y, mat, r=0.8, base=70):
    sh.flat(sh.ell(x, y, r, r), mat, 1.0, base)


def hazard(sh, x0, y0, x1, y1, base=30, step=2.4):
    sh.part(sh.box(x0, y0, x1, y1), YL(), base, 0.35, 0.4)
    x = x0
    while x < x1 + 1:
        sh.flat(sh.poly([(x, y0), (x + step * 0.5, y0), (x - 0.4, y1), (x - 0.4 - step * 0.5, y1)]) & sh.box(x0, y0, x1, y1), BLK(), 0, base + 30)
        x += step


def put(a, x, y, c):
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]:
        a[y, x] = c


def tidy(a):
    """einzelne verirrte Pixel am Rand entfernen (ohne Nachbarn in der 8er-Umgebung)"""
    m = a > 0
    p = np.pad(m, 1)
    n = sum(p[1 + dy:1 + dy + m.shape[0], 1 + dx:1 + dx + m.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) - m
    a[m & (n == 0)] = 0
    return a


def finish(sh, h):
    out = sh.render(outline=1, outline_hi=9)
    return tidy(out)


def leg2(sh, hx, hy, kx, ky, fx, fy, base, r1=1.4, r2=1.1, dark=False, knee=True):
    """zweigliedriges Bein mit Gelenk"""
    m1 = STD() if dark else STM()
    m2 = STD() if dark else ST()
    sh.part(sh.cap(hx, hy, kx, ky, r1, r1 * 0.85), m1, base, r1 * 0.9, r1)
    sh.part(sh.cap(kx, ky, fx, fy, r2, r2 * 0.7), m2, base + 0.4, r2 * 0.9, r2)
    if knee:
        sh.part(sh.ell(kx, ky, r1 * 0.95, r1 * 0.95), STD() if dark else CU(), base + 2, r1 * 0.7, r1 * 0.9)


def px(a, pts, c, force=False):
    """Pixel von Hand setzen (nur auf vorhandener Flaeche, ausser force)"""
    for (x, y) in pts:
        x = int(x); y = int(y)
        if 0 <= y < a.shape[0] and 0 <= x < a.shape[1] and (force or a[y, x] > 0):
            a[y, x] = c


def hz(a, x0, x1, y, ph=0):
    """Warnstreifen gelb/schwarz, 2 Pixel breit"""
    for x in range(int(x0), int(x1) + 1):
        px(a, [(x, y)], 14 if ((x + ph) // 2) % 2 == 0 else 1)


RD = lambda: Mat([2, 3, 13, 13, 12], dith=D)
FAR = lambda: Mat([1, 9, 9, 9], dith=0.0)             # abgewandte Teile, fast Silhouette


# ================================================================ Kriech-Mech 32 x 24
def crawler(f=0):
    f = int(f) % 4
    W, H = 32, 24
    sh = Sheet(W, H)
    G = H - 1.0
    b = (0, 1, 0, 1)[f]

    def foot(hx, off):
        t = ((f + 0.5) / 4.0 + off) % 1.0
        if t < 0.5:
            return hx - 4.0 + 5.0 * (t / 0.5), G - 0.6, 0.0
        u = (t - 0.5) / 0.5
        return hx + 1.0 - 5.0 * u, G - 0.6 - 3.2 * sin(pi * u), sin(pi * u)

    def leg(hx, off, base, far):
        fx, fy, lf = foot(hx, off)
        hy = 13.4 + b
        kx, ky = (hx + fx) / 2 - 2.4, 16.2 + b * 0.5 - lf * 2.0
        if far:
            sh.part(sh.cap(hx, hy, kx, ky, 1.0), FAR(), base, 0.8, 1.0)
            sh.part(sh.cap(kx, ky, fx, fy, 0.9, 0.5), FAR(), base, 0.8, 1.0)
            return
        sh.part(sh.cap(hx, hy, kx, ky, 1.9, 1.6), STM(), base, 1.6, 1.8)
        sh.part(sh.cap(kx, ky + 0.3, fx, fy, 1.5, 0.75), ST(), base + 0.6, 1.3, 1.4)
        sh.part(sh.ell(kx, ky, 1.35, 1.3), CU(), base + 3, 1.0, 1.3)
        sh.part(sh.ell(hx, hy, 1.6, 1.4), STD(), base + 2, 1.0, 1.4)

    for i, hx in enumerate((14.0, 21.0)):                 # abgewandte Seite: nur zwei Beine in den Luecken
        leg(hx, 0.5 + 0.5 * (i % 2), 0, True)
    # Unterboden
    sh.part(sh.box(7.0, 11.0 + b, 28.5, 14.6 + b, 1.2), STD(), 3, 1.2, 1.5)
    # Heck: Auspuff, Antenne
    sh.part(sh.cap(27.0, 9.6 + b, 30.6, 7.4 + b, 1.25, 1.1), CU(), 4, 1.1, 1.2)
    sh.part(sh.cap(25.6, 4.6 + b, 28.4, 0.9 + b, 0.45), STD(), 4, 0.35, 0.45)
    # Panzer: drei Schalen, nach vorn ueberlappend
    def shell(x0, x1, cy, ry):
        return sh.ell(17.0, cy + b, 11.8, ry) & sh.box(x0, 0, x1, 12.6 + b)
    sh.part(shell(20.5, 30.0, 8.6, 5.2), ST(), 8, 3.4, 4.2)
    sh.part(shell(12.0, 22.0, 8.2, 5.8), ST(), 10, 3.6, 4.4)
    sh.part(shell(4.0, 13.6, 8.6, 5.2), STH(), 12, 3.2, 4.0)
    sh.part(sh.box(6.5, 11.6 + b, 28.5, 12.8 + b, 0.4), STD(), 13, 0.5, 0.6)          # Schuerzenleiste
    # Rueckengeschuetz
    sh.part(sh.cap(16.5, 2.4 + b, 7.0, 1.6 + b, 0.95, 0.85), STD(), 13, 0.85, 0.95)
    sh.part(sh.box(5.2, 0.4 + b, 7.6, 2.8 + b, 0.3), CU(), 15, 0.7, 0.7)
    sh.part(sh.ell(17.6, 3.0 + b, 3.4, 2.0), STM(), 14, 1.7, 2.2)
    # Kopf
    sh.part(sh.poly([(1.0, 11.4 + b), (4.0, 8.6 + b), (8.4, 8.4 + b), (9.2, 14.6 + b), (4.4, 16.0 + b), (1.4, 14.2 + b)]), STM(), 16, 2.2, 2.8)
    sh.part(sh.poly([(4.8, 14.6 + b), (0.6, 16.0 + b), (0.4, 17.8 + b), (2.2, 17.8 + b), (5.6, 16.2 + b)]), CU(), 15, 0.9, 1.0)   # Kiefer
    sh.part(sh.cap(6.4, 8.4 + b, 3.2, 5.0 + b, 0.4), STD(), 11, 0.3, 0.4)                                         # Fuehler
    for i, hx in enumerate((10.5, 17.5, 24.5)):
        leg(hx, 0.5 * (i % 2), 20, False)
    a = finish(sh, H)
    # ---- Feinarbeit von Hand ----
    px(a, [(2, 11 + b), (3, 11 + b), (4, 11 + b), (5, 11 + b), (6, 11 + b)], 1)       # Sehschlitz
    px(a, [(3, 11 + b), (5, 11 + b)], 13); px(a, [(4, 11 + b)], 14)
    px(a, [(28, 1 + b)], 13, True); px(a, [(28, 0 + b)], 14 if f % 2 == 0 else 13, True)   # Blinklicht
    hz(a, 12, 27, 11 + b, 0)                                                         # Warnleiste an der Schuerze
    px(a, [(14, 7 + b), (14, 8 + b), (14, 9 + b)], 9); px(a, [(23, 6 + b), (23, 7 + b)], 9)   # Wartungsklappen
    px(a, [(24, 9 + b), (25, 9 + b)], 13)                                             # roter Kennstreifen
    px(a, [(18, 3 + b)], 15)                                                         # Zieloptik
    px(a, [(31, 7 + b), (31, 8 + b)], 1)
    return a


# ================================================================ Kampfandroid 32 x 32
def trooper(f=0):
    f = int(f) % 4
    W, H = 32, 32
    sh = Sheet(W, H)
    G = H - 1.0
    TH, SHN = 6.4, 6.4
    KEY = [((0.52, 0.10), (-0.50, 0.42)), ((0.06, 0.12), (0.30, 1.20)), ((-0.50, 0.42), (0.52, 0.10)), ((0.30, 1.20), (0.06, 0.12))]
    (aA, bA), (aB, bB) = KEY[f]
    reach = lambda a_, b_: cos(a_) * TH + cos(a_ - b_) * SHN
    hy = (G - 3.0) - max(reach(aA, bA), reach(aB, bB))
    dy = int(round(hy - 15.4))                       # Oberkoerper wippt in ganzen Pixeln
    hy = 15.4 + dy
    hx = 17.0

    def leg(a_, b_, base, dark):
        kx, ky = hx - sin(a_) * TH, hy + cos(a_) * TH
        ax, ay = kx - sin(a_ - b_) * SHN, ky + cos(a_ - b_) * SHN
        m1 = STD() if dark else STM(); m2 = STD() if dark else ST()
        sh.part(sh.cap(hx, hy, kx, ky, 2.2, 1.7), m1, base, 1.9, 2.1)
        sh.part(sh.cap(kx, ky + 0.4, ax, ay, 1.8, 1.3), m2, base + 0.4, 1.6, 1.7)
        if not dark:
            sh.part(sh.cap(kx + 1.2, ky + 1.2, ax + 1.1, ay - 1.4, 0.55), STD(), base + 0.2, 0.4, 0.5)
            sh.part(sh.cap(hx - 0.6, hy + 1.4, kx - 0.5, ky - 2.0, 0.8), RD(), base + 1.4, 0.5, 0.7)
        sh.part(sh.ell(kx - 0.3, ky, 1.7, 1.6), STD() if dark else CU(), base + 2.4, 1.1, 1.4)
        sh.part(sh.poly([(ax + 1.9, ay + 2.9), (ax + 1.9, ay - 0.4), (ax - 0.6, ay - 1.2), (ax - 2.4, ay + 0.2),
                         (ax - 4.6, ay + 1.5), (ax - 4.8, ay + 2.9)]), m2, base + 1, 1.3, 1.4)
        if not dark:
            sh.part(sh.poly([(ax - 2.6, ay + 0.6), (ax - 4.5, ay + 1.7), (ax - 4.7, ay + 2.9), (ax - 2.4, ay + 2.9)]), CU(), base + 2.6, 0.6, 0.7)
    leg(aB, bB, 0, True)
    # hinterer Arm
    sh.part(sh.cap(19.4, 10.6 + dy, 16.2, 14.6 + dy, 1.2), FAR(), 2, 1.0, 1.1)
    sh.part(sh.cap(16.2, 14.6 + dy, 10.6, 14.4 + dy, 1.0), FAR(), 2.2, 0.9, 1.0)
    # Tornister
    sh.part(sh.box(20.4, 6.8 + dy, 25.4, 15.4 + dy, 1.2), STM(), 3, 1.7, 1.9)
    sh.part(sh.box(21.6, 15.0 + dy, 24.6, 16.8 + dy, 0.3), CU(), 2.5, 0.6, 0.7)
    sh.part(sh.cap(24.4, 7.4 + dy, 26.6, 2.2 + dy, 0.45), STD(), 3, 0.35, 0.45)
    # Becken und Bauch
    sh.part(sh.poly([(13.8, 14.2 + dy), (20.6, 14.2 + dy), (20.8, 17.4 + dy), (17.2, 19.0 + dy), (13.6, 17.2 + dy)]), STD(), 5, 1.4, 1.6)
    sh.part(sh.box(14.4, 10.4 + dy, 20.2, 14.8 + dy, 0.6), STD(), 6, 1.3, 1.5)
    # Brustpanzer
    sh.part(sh.poly([(12.2, 6.4 + dy), (20.8, 6.0 + dy), (22.0, 8.8 + dy), (20.2, 11.6 + dy), (14.2, 12.0 + dy), (11.8, 9.6 + dy)]), ST(), 8, 2.6, 3.0)
    sh.part(sh.box(13.4, 13.6 + dy, 20.6, 14.8 + dy, 0.3), CU(), 10, 0.5, 0.55)        # Guertel
    leg(aA, bA, 12, False)
    # Kopf
    hx0, hy0 = 15.6, 3.4 + dy
    sh.part(sh.box(15.0, hy0 + 2.0, 18.4, hy0 + 3.6), STD(), 7, 0.6, 0.7)
    sh.part(sh.ell(hx0 + 0.6, hy0, 3.6, 3.3), ST(), 14, 2.9, 3.4)
    sh.part(sh.poly([(hx0 - 2.6, hy0 + 1.0), (hx0 + 0.8, hy0 + 0.8), (hx0 + 0.6, hy0 + 3.0), (hx0 - 1.6, hy0 + 3.0)]), STD(), 17, 0.7, 0.8)   # Atemmaske
    sh.part(sh.poly([(hx0 + 1.0, hy0 - 3.2), (hx0 + 4.6, hy0 - 3.8), (hx0 + 4.6, hy0 - 1.0), (hx0 + 3.4, hy0 - 2.2)]), RD(), 13, 0.6, 0.7)    # Helmfinne
    # Waffe
    gy = 13.6 + dy
    sh.part(sh.poly([(17.6, gy - 1.2), (20.4, gy - 0.6), (20.6, gy + 1.8), (18.0, gy + 1.4)]), STD(), 20, 0.7, 0.8)
    sh.part(sh.box(9.6, gy - 1.6, 18.0, gy + 1.6, 0.5), STM(), 21, 1.2, 1.4)
    sh.part(sh.box(5.4, gy - 1.1, 10.0, gy + 1.1, 0.3), STD(), 22, 0.8, 0.9)
    sh.part(sh.cap(5.6, gy, 1.8, gy, 0.7), STD(), 20.5, 0.6, 0.7)
    sh.part(sh.box(0.6, gy - 1.2, 2.4, gy + 1.2, 0.3), CU(), 23, 0.6, 0.6)
    sh.part(sh.box(11.0, gy - 2.8, 15.0, gy - 1.5, 0.3), STD(), 22.5, 0.45, 0.5)
    sh.part(sh.poly([(11.6, gy + 1.4), (14.0, gy + 1.4), (13.4, gy + 4.2), (12.0, gy + 4.0)]), CU(), 20.5, 0.6, 0.7)
    # vorderer Arm + Schulter
    sh.part(sh.cap(16.0, 8.6 + dy, 17.8, 12.4 + dy, 1.6, 1.4), STM(), 24, 1.4, 1.5)
    sh.part(sh.cap(17.8, 12.4 + dy, 14.4, gy + 0.6, 1.4, 1.2), ST(), 24.5, 1.2, 1.3)
    sh.part(sh.ell(17.8, 12.4 + dy, 1.4, 1.4), CU(), 26, 0.9, 1.2)
    sh.part(sh.ell(14.2, gy + 0.6, 1.3, 1.2), STD(), 27, 0.9, 1.1)
    sh.part(sh.ell(16.6, 8.0 + dy, 2.5, 2.2), RD(), 30, 1.8, 2.2)
    sh.part(sh.ell(16.6, 8.0 + dy, 3.1, 2.8) & sh.box(0, 9.4 + dy, 32, 32), STD(), 29, 0.6, 0.8)
    a = finish(sh, H)
    # ---- Feinarbeit ----
    vy = int(round(hy0)) 
    px(a, [(x, vy) for x in range(12, 18)], 1)                                      # Sehschlitz
    px(a, [(13, vy), (14, vy)], 13); px(a, [(12, vy)], 14)
    px(a, [(22, 9 + dy), (23, 9 + dy), (22, 10 + dy), (23, 10 + dy), (22, 11 + dy), (23, 11 + dy), (22, 12 + dy), (23, 12 + dy)], 1)   # Reaktorfenster
    px(a, [(22, 10 + dy), (22, 11 + dy), (23, 11 + dy)], 15); px(a, [(22, 9 + dy)], 12); px(a, [(23, 12 + dy)], 9)
    px(a, [(26, 2 + dy)], 13, True); px(a, [(27, 1 + dy)], 14 if f % 2 == 0 else 13, True)
    g = int(round(gy))
    px(a, [(6, g), (8, g)], 1)                                                       # Kuehlschlitze
    px(a, [(12, g - 2)], 15)                                                         # Visierlicht
    px(a, [(15, 12 + dy), (17, 12 + dy), (19, 12 + dy)], 1)                           # Bauchsegmente
    px(a, [(16, 14 + dy), (17, 14 + dy)], 14)                                         # Guertelschloss
    return a


# ================================================================ Sprung-Mech 32 x 24
def hopper(f=0):
    """Panzerkapsel auf Sprungkolben: f=0 gestaucht am Boden, f=1 gestreckt im Sprung"""
    f = int(f) % 2
    W, H = 32, 24
    sh = Sheet(W, H)
    G = H - 1.0
    up = f == 1
    cx = 16.0
    cy, rx, ry = (6.4, 8.2, 5.9) if up else (9.4, 9.4, 6.2)
    bot = cy + ry - 1.0                                   # Unterkante Kapsel

    def strut(sgn, base, far):
        hx, hy = cx + sgn * (rx - 2.2), cy + 2.6
        if up:
            kx, ky = cx + sgn * (rx + 1.6), cy + 7.0
            fx, fy = cx + sgn * (rx - 1.6), cy + 13.2
        else:
            kx, ky = cx + sgn * (rx + 3.6), cy + 2.4
            fx, fy = cx + sgn * (rx + 4.4), G - 0.8
        m = STD() if far else ST()
        sh.part(sh.cap(hx, hy, kx, ky, 1.5, 1.3), STM() if not far else STD(), base, 1.3, 1.4)
        sh.part(sh.cap(kx, ky, fx, fy, 1.3, 0.6), m, base + 0.5, 1.1, 1.2)
        sh.part(sh.ell(kx, ky, 1.5, 1.5), CU(), base + 3, 1.1, 1.4)

    strut(+1, 0, True)
    # ---- Fussteller mit Krallen ----
    fw = 5.6 if up else 7.6
    sh.part(sh.poly([(cx - fw, G + 0.5), (cx - fw + 1.6, G - 3.2), (cx + fw - 1.6, G - 3.2), (cx + fw, G + 0.5)]), ST(), 3, 1.6, 2.0)
    sh.part(sh.box(cx - fw - 0.6, G - 1.0, cx + fw + 0.6, G + 0.5, 0.3), STD(), 5, 0.5, 0.6)
    # ---- Sprungkolben ----
    y0, y1 = bot - 0.5, G - 2.6
    sh.part(sh.box(cx - 1.5, y0, cx + 1.5, y1), ST(), 2, 1.3, 1.5)                        # blanke Kolbenstange
    n = 3
    for i in range(n):                                                                   # Balgringe
        yy = y0 + (y1 - y0) * (i + 0.5) / n
        hw, hh = (2.6, 0.75) if up else (4.4, 0.8)
        sh.part(sh.box(cx - hw, yy - hh, cx + hw, yy + hh, 0.5), CU(), 6 + i * 0.1, 0.8, 0.9)
    # ---- Kapsel ----
    hull = sh.ell(cx, cy, rx, ry)
    sh.part(hull, ST(), 10, 4.6, 5.8)
    sh.part(hull & sh.box(0, cy + 2.6, 32, 24), STD(), 12, 1.2, 1.5)                       # Bauchschale
    sh.part(sh.ell(cx + 1.0, cy - ry + 1.9, rx * 0.55, 1.5), STH(), 13, 1.0, 1.4)          # Deckplatte
    sh.part(sh.box(cx - rx + 0.4, cy + 1.2, cx + rx - 0.4, cy + 2.8, 0.4), STM(), 14, 0.6, 0.7)   # Guertelring
    # Optik links
    ex, ey = cx - rx + 3.6, cy - 0.9
    sh.part(sh.ell(ex, ey, 3.0, 2.7), STD(), 16, 1.5, 1.9)
    sh.part(sh.ell(ex - 0.2, ey, 1.9, 1.7), BLK(), 20, 0, 1, "flat")
    sh.part(sh.cap(ex + 0.6, cy + 4.0, cx - rx - 1.4, cy + 4.6, 0.8, 0.7), STD(), 15, 0.7, 0.8)   # Kanone
    # Heck: Kuehler, Antenne
    sh.part(sh.box(cx + rx - 3.4, cy - 3.0, cx + rx - 0.2, cy + 0.4, 0.6), CU(), 15, 0.9, 1.1)
    sh.part(sh.cap(cx + 3.6, cy - ry + 0.8, cx + 6.4, cy - ry - (0.2 if up else 2.6), 0.4), STD(), 9, 0.3, 0.4)
    strut(-1, 22, False)
    sh.part(sh.ell(cx - rx + 2.2, cy + 2.6, 1.7, 1.6), STD(), 26, 1.0, 1.4)
    a = finish(sh, H)
    # ---- Feinarbeit ----
    X, Y = int(ex - 0.2), int(ey)
    px(a, [(X - 1, Y - 1), (X, Y - 1), (X - 1, Y), (X, Y), (X + 1, Y), (X, Y + 1)], 13)   # Linse
    px(a, [(X, Y - 1)], 14); px(a, [(X - 1, Y - 1)], 12)
    gy = int(cy + 2.0)
    hz(a, int(cx - rx + 6), int(cx + rx - 3), gy, 0)                                     # Warnring
    kx0 = int(cx + rx - 2.6)
    for yy in range(int(cy - 2.4), int(cy + 0.4)):                                       # Kuehlrippen
        if (yy - int(cy - 2.4)) % 2 == 0:
            px(a, [(kx0, yy), (kx0 + 1, yy)], 1)
    px(a, [(int(cx - 1), int(cy - ry + 2.4)), (int(cx + 2), int(cy - ry + 2.4))], 9)    # Lukenschlitze
    if not up:
        px(a, [(int(cx + 6.4), int(cy - ry - 2.9))], 15, True)
    px(a, [(int(cx - fw + 2), int(G - 1)), (int(cx + fw - 3), int(G - 1))], 11)          # Bolzen Fussteller
    return a


# ================================================================ Geschuetz 32 x 24
def turret(f=0):
    f = int(f) % 2
    W, H = 32, 24
    sh = Sheet(W, H)
    G = H - 1.0
    rc = 2 if f else 0
    # Sockel
    sh.part(sh.poly([(3.0, G + 0.5), (6.0, G - 4.6), (26.0, G - 4.6), (29.0, G + 0.5)]), ST(), 2, 2.0, 2.4)
    sh.part(sh.box(1.0, G - 1.2, 31.0, G + 0.5, 0.3), STD(), 4, 0.6, 0.7)
    sh.part(sh.box(9.0, G - 6.6, 24.0, G - 4.2, 0.6), STD(), 5, 0.9, 1.0)               # Drehkranz
    # Munitionskasten hinten
    sh.part(sh.box(21.0, 8.0, 28.0, 16.6, 1.0), STM(), 6, 1.6, 1.8)
    for k in range(3):
        sh.part(sh.box(27.6, 9.4 + k * 2.4, 30.6, 10.8 + k * 2.4, 0.3), CU(), 5, 0.6, 0.7)
    sh.part(sh.cap(25.6, 8.2, 27.8, 2.0, 0.45), STD(), 5, 0.35, 0.45)
    # Kuppel
    dome = sh.ell(16.5, 13.4, 7.6, 8.2) & sh.box(0, 0, 32, 17.2)
    sh.part(dome, ST(), 10, 4.4, 5.4)
    sh.part(dome & sh.box(0, 13.8, 32, 24), STM(), 12, 1.1, 1.4)                        # Schuerze
    sh.part(sh.ell(17.4, 6.4, 3.0, 1.5), STD(), 14, 1.0, 1.3)                           # Luke
    # Waffenwiege und Zwillingsrohre
    sh.part(sh.box(8.6 + rc * 0.5, 6.6, 13.6, 15.6, 1.0), STM(), 15, 1.7, 2.0)
    for (yy, base) in ((8.5, 16), (13.5, 17)):
        sh.part(sh.cap(10.0 + rc, yy, 2.6 + rc, yy, 1.2, 1.05), ST(), base, 1.1, 1.2)
        sh.part(sh.box(5.8 + rc, yy - 1.5, 7.2 + rc, yy + 1.5, 0.3), STD(), base + 2, 0.6, 0.7)
        sh.part(sh.box(0.8 + rc, yy - 1.5, 3.2 + rc, yy + 1.5, 0.4), CU(), base + 3, 0.8, 0.8)
    sh.part(sh.ell(12.4, 11.0, 1.7, 1.7), CU(), 19, 1.1, 1.5)                           # Drehzapfen
    if f:
        sh.flat(sh.poly([(2.8, 6.2), (0.0, 8.5), (2.8, 10.8), (2.0, 8.5)]), YG(), 0.6, 66)
        sh.flat(sh.poly([(3.0, 7.6), (1.2, 8.5), (3.0, 9.4)]), Mat([12]), 1.0, 67)
    a = finish(sh, H)
    # ---- Feinarbeit ----
    hz(a, 7, 25, 20, 0)                                                              # Warnstreifen Sockel
    px(a, [(4, 22), (27, 22)], 11)                                                   # Bolzen
    for x in (11, 14, 17, 20):
        px(a, [(x, 18)], 1)                                                          # Drehkranz-Zaehne
    px(a, [(16, 10), (17, 10), (18, 10), (19, 10), (20, 10)], 1)                       # Sensorschlitz
    px(a, [(17, 10), (18, 10)], 13); px(a, [(16, 10)], 14 if f else 13)
    px(a, [(23, 10), (24, 10), (25, 10)], 1); px(a, [(24, 10)], 14 if f else 15)       # Statusanzeige
    px(a, [(23, 14), (25, 14)], 11)                                                  # Nieten
    px(a, [(28, 2)], 13, True); px(a, [(28, 1)], 14 if f else 13, True)               # Antennenlicht
    px(a, [(13, 15), (15, 15), (19, 15), (21, 15)], 11)                               # Nieten Schuerze
    if not f:
        px(a, [(1, 8), (1, 13)], 1)                                                  # Muendungsloecher
    return a


# ================================================================ Vorschau
def _rgb(ix, bg):
    import mock
    pal = np.array([bg] + list(mock.FG), np.uint8)
    return pal[ix]


def sheet(path="/tmp/ground_all.png", zoom=6):
    from PIL import Image
    fr = [crawler(i) for i in range(4)] + [trooper(i) for i in range(4)] + [hopper(i) for i in range(2)] + [turret(i) for i in range(2)]
    W = sum(a.shape[1] + 4 for a in fr) + 4
    rows = []
    for bg in ((104, 110, 124), (20, 16, 40)):
        img = np.zeros((36, W, 3), np.uint8); img[:] = bg
        x = 4
        for a in fr:
            h, w = a.shape
            blk = _rgb(a, bg)
            img[34 - h:34, x:x + w] = blk
            x += w + 4
        rows.append(img)
    im = Image.fromarray(np.concatenate(rows, 0))
    im.resize((im.width * zoom, im.height * zoom), Image.NEAREST).save(path)
    return path


def zoomed(name, frames, zoom=8, path=None):
    from PIL import Image
    path = path or f"/tmp/ground_{name}.png"
    rows = []
    for bg in ((104, 110, 124), (20, 16, 40)):
        img = np.concatenate([np.pad(_rgb(a, bg), ((2, 2), (2, 2), (0, 0)), constant_values=0) for a in frames], 1)
        m = np.concatenate([np.pad(np.ones(a.shape, bool), ((2, 2), (2, 2))) for a in frames], 1)
        img[~m] = bg
        rows.append(img)
    im = Image.fromarray(np.concatenate(rows, 0))
    im.resize((im.width * zoom, im.height * zoom), Image.NEAREST).save(path)
    # GIF
    bg = (104, 110, 124)
    gifs = [Image.fromarray(_rgb(a, bg)).resize((a.shape[1] * 6, a.shape[0] * 6), Image.NEAREST) for a in frames]
    gifs[0].save(f"/tmp/ground_{name}.gif", save_all=True, append_images=gifs[1:], duration=100, loop=0)
    return path


if __name__ == "__main__":
    import sys
    which = sys.argv[1:] or ["crawler", "trooper", "hopper", "turret"]
    n = {"crawler": 4, "trooper": 4, "hopper": 2, "turret": 2}
    for w in which:
        fr = [globals()[w](i) for i in range(n[w])]
        for a in fr:
            assert a.shape == ((32, 32) if w == "trooper" else (24, 32)), a.shape
            assert (a[-1] > 0).any(), (w, "unterste Zeile leer")
        print(w, "ok", [int((a > 0).sum()) for a in fr], zoomed(w, fr))
    print(sheet())
