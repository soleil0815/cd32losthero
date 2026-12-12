"""The Lost Hero - Bosse im neuen Stil (forge): viele Einzelteile, Chromglanz, dunkle Zwischenraeume.

boss1(f)  Stage 1 "Stahlskorpion": Rahmen 144 x 96, Figur 128 x 96 in den Spalten 8..135
boss2(f)  Stage 2 "Leviathan":     Rahmen 128 x 128, Figur 128 x 112 in den Zeilen 8..119
f = 0 normal, f = 1 Angriff. Rueckgabe: Indexbild (0 = durchsichtig) in der Palette mock.FG.
Die Konstanten unten sind relativ zur Figur (ohne den leeren Rand).
"""
import numpy as np
from math import sin, cos, pi, atan2, hypot
from forge import Sheet, Mat

BOSS1_MOUTH = (4, 62)
BOSS1_GUN2 = (63, 12)
BOSS2_MOUTH = (13, 74)
BOSS2_GUN_TOP = (34, 6)
BOSS2_GUN_BOTTOM = (34, 106)
BOSS3_MOUTH = (10, 58)
BOSS3_GUN2 = (40, 4)

D = 0.2
ST = lambda: Mat([9, 10, 11, 12], dith=D)                 # Chromstahl
STL = lambda: Mat([10, 11, 11, 12], dith=D)               # heller Stahl
STD = lambda: Mat([1, 9, 10, 11], dith=D)                 # dunkler Stahl
BLKS = lambda: Mat([1, 1, 9, 10], dith=D)                 # fast schwarz
CU = lambda: Mat([2, 3, 4, 5, 6], dith=D)                 # Kupfer / Bronze
CUD = lambda: Mat([1, 2, 3, 4], dith=D)
RD = lambda: Mat([2, 13, 13, 5, 12], dith=D)              # roter Lack
YL = lambda: Mat([4, 14, 14, 12], dith=D)
RG = lambda: Mat([13, 14, 12], "glow", dith=D)            # rot-gelbes Gluehen
CY = lambda: Mat([9, 15, 12], "glow", dith=D)
GR = lambda: Mat([7, 8, 12], "glow", dith=D)
BLK = lambda: Mat([1])
WHT = lambda: Mat([12])


class Kit:
    """Bauteile, die auf einem Sheet immer wieder gebraucht werden"""

    def __init__(s, sh):
        s.sh = sh; s.n = 0

    def P(s, mask, mat, base, hmax=2.0, bevel=2.0, profile="dome", bias=0.0):
        s.n += 1
        return s.sh.part(mask, mat, base, hmax, bevel, profile, bias=bias)

    def F(s, mask, mat, tone=1.0, base=200.0):
        s.n += 1
        return s.sh.flat(mask, mat, tone, base)

    def rivets(s, pts, base, r=0.9, mat=ST):
        for (x, y) in pts:
            s.P(s.sh.ell(x, y, r, r), mat(), base, r * 0.9, r)

    def pipe(s, pts, r, mat, base, rings=0, ringmat=ST):
        """Rohr/Schlauch entlang einer Punktfolge, optional mit Schellen"""
        for (a, b) in zip(pts, pts[1:]):
            s.P(s.sh.cap(a[0], a[1], b[0], b[1], r), mat(), base, r * 0.95, r)
        if rings:
            for (a, b) in zip(pts, pts[1:]):
                L = hypot(b[0] - a[0], b[1] - a[1])
                k = max(1, int(L / rings))
                for i in range(1, k + 1):
                    t = (i - 0.5) / k
                    x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    ang = atan2(b[1] - a[1], b[0] - a[0]) + pi / 2
                    dx, dy = cos(ang) * (r + 0.5), sin(ang) * (r + 0.5)
                    s.P(s.sh.cap(x - dx, y - dy, x + dx, y + dy, 0.75), ringmat(), base + 0.8, 0.7, 0.75)

    def hydraulic(s, a, b, r, base):
        """Zylinder (dunkel) mit blanker Kolbenstange"""
        mx, my = a[0] + (b[0] - a[0]) * 0.55, a[1] + (b[1] - a[1]) * 0.55
        s.P(s.sh.cap(a[0], a[1], mx, my, r), STD(), base, r * 0.95, r)
        s.P(s.sh.cap(mx, my, b[0], b[1], r * 0.55), STL(), base - 0.2, r * 0.5, r * 0.55)
        s.P(s.sh.ell(mx, my, r + 0.5, r + 0.5), CU(), base + 0.6, 0.8, r)
        s.P(s.sh.ell(a[0], a[1], r * 0.9, r * 0.9), CU(), base + 0.8, 0.8, r)
        s.P(s.sh.ell(b[0], b[1], r * 0.8, r * 0.8), ST(), base + 0.8, 0.8, r)

    def vents(s, x0, y0, n, w, step=2.0, vertical=False, lit=True):
        for i in range(n):
            if vertical:
                s.F(s.sh.box(x0 + i * step, y0, x0 + i * step + 0.9, y0 + w), BLK(), 0)
                if lit:
                    s.F(s.sh.box(x0 + i * step + 0.9, y0, x0 + i * step + 1.3, y0 + w), Mat([11]), 0)
            else:
                s.F(s.sh.box(x0, y0 + i * step, x0 + w, y0 + i * step + 0.9), BLK(), 0)
                if lit:
                    s.F(s.sh.box(x0, y0 + i * step + 0.9, x0 + w, y0 + i * step + 1.3), Mat([11]), 0)

    def lights(s, pts, mats, r=0.8):
        for i, (x, y) in enumerate(pts):
            s.F(s.sh.ell(x, y, r + 0.5, r + 0.5), BLK(), 0, 198)
            s.F(s.sh.ell(x, y, r, r), mats[i % len(mats)](), 1.0, 199)

    def stripes(s, x0, y0, x1, y1, base, step=4.0):
        s.P(s.sh.box(x0, y0, x1, y1), YL(), base, 0.4, 0.5)
        x = x0
        while x < x1:
            s.F(s.sh.poly([(x, y0), (min(x + step * 0.5, x1), y0), (min(x + step * 0.5, x1) - (y1 - y0) * 0.5, y1),
                           (max(x - (y1 - y0) * 0.5, x0), y1)]), BLK(), 0)
            x += step

    def teeth(s, x0, x1, y, n, length, up, base, mat=STL):
        w = (x1 - x0) / n
        for i in range(n):
            xa = x0 + i * w
            ln = length * (1.0 if i % 2 == 0 else 0.7)
            tip = y - ln if up else y + ln
            s.P(s.sh.poly([(xa + 0.3, y), (xa + w - 0.3, y), (xa + w * 0.5 - 0.6, tip)]), mat(), base, 0.9, 1.0)

    def rpoly(s, cx, cy, ang, pts):
        """Polygon in lokalen Koordinaten (u laengs, v quer), um ang gedreht"""
        c, n = cos(ang), sin(ang)
        return s.sh.poly([(cx + u * c - v * n, cy + u * n + v * c) for (u, v) in pts])

    def groove(s, a, b, amt=0.45, r=0.3):
        s.sh.groove(s.sh.line(a[0], a[1], b[0], b[1], r), amt)


# =============================================================================
#  BOSS 1 - Stahlskorpion
# =============================================================================
def boss1(f=0):
    sh = Sheet(144, 96, 1.0, 8.0, 0.0)
    K = Kit(sh)
    jo = 6.0 if f else 0.0                                 # Unterkiefer klappt auf

    # ---------- hintere Beinreihe (dunkel, im Schatten) ----------
    for (hx, kx, fx) in ((50, 40, 34), (64, 60, 62), (82, 88, 90), (98, 110, 118)):
        K.P(sh.cap(hx, 62, kx, 74, 2.6, 2.2), BLKS(), 1, 2.2, 2.4)
        K.P(sh.cap(kx, 74, fx, 91, 2.2, 1.6), BLKS(), 1.3, 1.9, 2.0)
        K.P(sh.ell(kx, 74, 2.6, 2.6), CUD(), 2.2, 1.6, 2.2)
        K.P(sh.poly([(fx - 4, 95), (fx - 2, 90), (fx + 3, 90), (fx + 5, 95)]), BLKS(), 2, 1.2, 1.4)

    # ---------- Schwanz: Glieder in weitem Bogen ueber den Ruecken ----------
    tail = [(108, 40, 7.4), (115, 31, 6.8), (118, 21, 6.2), (115, 12, 5.6), (107, 6.4, 5.0), (97, 4.8, 4.4), (88, 5.6, 3.9)]
    for i in range(len(tail) - 1):                          # dunkler Kern + Kupferleitung zwischen den Gliedern
        a, b = tail[i], tail[i + 1]
        K.P(sh.cap(a[0], a[1], b[0], b[1], 2.6), CUD(), 9, 2.2, 2.4)
        K.pipe([(a[0] + 2.0, a[1] + 1.4), (b[0] + 2.0, b[1] + 1.4)], 0.9, CU, 9.6)
    for i, (x, y, r) in enumerate(tail):
        ang = atan2(y - 25, x - 99)                         # nach aussen
        ux, uy = cos(ang), sin(ang)
        tx, ty = -uy, ux
        bz = 11 + i * 0.3
        rr = r * 0.9
        K.P(sh.poly([(x + ux * rr * 0.5 - tx * 2.6, y + uy * rr * 0.5 - ty * 2.6), (x + ux * rr * 0.5 + tx * 2.6, y + uy * rr * 0.5 + ty * 2.6),
                     (x + ux * (rr + 4.6) + tx * 1.6, y + uy * (rr + 4.6) + ty * 1.6)]), RD() if i % 2 == 0 else STL(), bz - 1, 1.1, 1.4)       # Dorn
        K.P(sh.ell(x, y, rr, rr), ST(), bz, rr * 0.8, rr)
        K.P(sh.ell(x + ux * rr * 0.3, y + uy * rr * 0.3, rr * 0.72, rr * 0.72), STL() if i % 2 == 0 else ST(), bz + 1, rr * 0.4, rr * 0.5)      # Schale
        K.P(sh.cap(x - tx * rr * 0.9 - ux * rr * 0.35, y - ty * rr * 0.9 - uy * rr * 0.35, x + tx * rr * 0.9 - ux * rr * 0.35, y + ty * rr * 0.9 - uy * rr * 0.35, 0.8), CU(), bz + 2.4, 0.6, 0.8)
        K.F(sh.ell(x - ux * rr * 0.35, y - uy * rr * 0.35, 0.8, 0.8), RG() if i % 2 else CY(), 1.0)
        K.rivets([(x + ux * rr * 0.5 + tx * rr * 0.45, y + uy * rr * 0.5 + ty * rr * 0.45)], bz + 3, 0.65)
    # Stachelkanone an der Schwanzspitze (zeigt nach links unten)
    K.P(sh.poly([(90, 2.0), (80, 3.4), (76, 8.6), (82, 11.4), (91, 9.6)]), ST(), 16, 2.6, 3.0)
    K.P(sh.poly([(89, 2.6), (82, 3.8), (80, 6.2), (88, 5.6)]), RD(), 17, 0.9, 1.1)
    K.P(sh.cap(79, 7.6, 66.6, 11.0, 2.3, 2.0), STD(), 15, 2.0, 2.2)
    K.P(sh.cap(78, 11.0, 69.0, 13.6, 1.0), CUD(), 14.5, 0.8, 0.9)
    K.P(sh.cap(74.0, 8.4, 72.4, 12.0, 1.0), ST(), 17, 0.8, 0.9)
    K.P(sh.cap(70.0, 9.4, 68.6, 12.8, 1.0), ST(), 17, 0.8, 0.9)
    K.P(sh.cap(66.6, 8.6, 65.4, 13.6, 1.5), CU(), 18, 1.2, 1.4); K.F(sh.ell(64.6, 11.2, 0.7, 1.5), BLK(), 0)
    K.P(sh.poly([(85, 11), (88, 16.5), (82, 13.6)]), STL(), 15.5, 0.8, 1.0)        # Giftdorn
    K.F(sh.ell(84.6, 6.6, 1.1, 1.0), CY(), 1.0)
    if f:
        K.F(sh.ell(64.4, 11.8, 2.4, 2.2), RG(), 0.7); K.F(sh.ell(64.2, 11.8, 1.2, 1.1), WHT(), 1.0)

    # ---------- Bauch: dunkle Wanne mit Rippen, Schlaeuchen, Luken ----------
    K.P(sh.poly([(38, 56), (106, 54), (110, 62), (100, 70), (46, 71), (36, 64)]), BLKS(), 4, 2.4, 3.2)
    for x in range(44, 104, 6):
        K.P(sh.cap(x, 58.5, x - 1.6, 69.4, 1.1), CUD(), 6, 0.9, 1.0)
    K.pipe([(40, 66.4), (58, 69.2), (84, 69.0), (104, 65.4)], 1.3, CU, 7.5, rings=6)
    K.pipe([(44, 61.2), (70, 62.8), (100, 60.6)], 0.9, STD, 7.0, rings=7, ringmat=CU)
    K.lights([(52, 65.6), (66, 66.4), (80, 66.2), (94, 64.6)], [GR, RG], 0.7)

    # ---------- Rumpf: drei Panzersegmente mit dunklen Fugen ----------
    K.P(sh.poly([(40, 36), (106, 34), (112, 46), (108, 57), (40, 59)]), BLKS(), 5, 2.0, 2.6)       # Unterbau
    segs = [([(37, 37), (50, 28.4), (68, 27.6), (70.4, 57.4), (40, 59.4), (35.4, 48)], 20),
            ([(73.6, 28.4), (89.4, 29.6), (91, 55.8), (73.8, 57.2)], 19),
            ([(94.2, 30.8), (105.2, 34.4), (111.4, 44.4), (107.6, 54.4), (94.4, 55.6)], 18)]
    for pts, bz in segs:
        K.P(sh.poly(pts), ST(), bz, 6.0, 9.0)
    # Thorax: Deckplatten, Sehschlitzleiste, Warnband, Gitter
    K.P(sh.poly([(40.6, 37.4), (50.6, 30.4), (59.4, 29.8), (57.6, 41.4), (40.4, 45.4)]), STL(), 27, 1.6, 2.2)
    K.P(sh.poly([(61.4, 29.8), (67.4, 29.6), (68.6, 43.6), (59.8, 42.4)]), ST(), 27, 1.4, 2.0)
    K.P(sh.poly([(39.4, 47.6), (68.8, 45.8), (69.4, 50.8), (40.4, 53.0)]), STD(), 28, 0.9, 1.4, "bevel")
    K.stripes(42.4, 48.3, 58.0, 51.3, 30, 4.0)
    K.lights([(61, 48.8), (63.6, 48.7), (66.2, 48.6)], [CY, RG, CY], 0.7)
    K.P(sh.poly([(41.4, 54.4), (69.4, 52.6), (69.8, 56.4), (42.4, 58.2)]), CU(), 27, 1.0, 1.4)
    K.vents(45, 54.9, 8, 1.9, 2.9, vertical=True, lit=False)
    K.P(sh.poly([(51.4, 31.2), (58.6, 30.6), (57.6, 36.2), (49.4, 37.4)]), RD(), 29, 0.9, 1.3)                         # rote Schulterplatte
    K.vents(44.4, 41.2, 5, 2.6, 2.4, vertical=True, lit=False)
    K.F(sh.ell(64.4, 36.6, 1.3, 1.3), BLK(), 0, 198); K.F(sh.ell(64.4, 36.6, 0.8, 0.8), CY(), 1.0, 199)
    K.vents(97.2, 37.6, 2, 7.0, 2.0)
    K.rivets([(42.6, 39.6), (51, 32.4), (57.4, 31.6), (55.4, 39.4), (62.6, 31.8), (66.4, 31.8), (66.8, 41.4), (43, 43.4)], 31, 0.8)
    K.groove((49.4, 31.4), (47.6, 43.4), 0.4); K.groove((62.2, 44.4), (62.8, 46.2), 0.3)
    # Mittelsegment: Schornsteine, Lueftungsgitter, Luke
    for i, x in enumerate((77, 81.6, 86.2)):
        K.P(sh.cap(x, 30, x + 0.8, 21.0 - i * 1.2, 1.6), STD(), 16, 1.4, 1.5)
        K.P(sh.box(x - 1.4, 19.6 - i * 1.2, x + 3.0, 21.6 - i * 1.2, 0.5), CU(), 22, 0.9, 0.9)
        K.F(sh.ell(x + 0.9, 19.6 - i * 1.2, 1.0, 0.6), RG(), 0.9 if f else 0.5)
    K.P(sh.poly([(75, 30.6), (88.6, 31.4), (89.2, 38.4), (75.2, 38.0)]), STL(), 26, 1.3, 1.8)
    K.P(sh.box(75.4, 40.2, 89.6, 47.6, 0.8), STD(), 26, 0.9, 1.2, "bevel")
    K.vents(76.6, 41.2, 3, 11.6, 2.1)
    K.P(sh.poly([(75, 49.4), (90, 48.6), (90.4, 55.2), (75.2, 56.2)]), CU(), 26, 1.0, 1.6)
    K.P(sh.ell(82.6, 52.4, 2.6, 2.4), ST(), 29, 1.6, 2.2); K.F(sh.ell(82.6, 52.4, 1.0, 0.9), RG(), 1.0)
    K.rivets([(76.6, 32.6), (87.4, 33.2), (76.8, 50.8), (88.6, 50.4)], 30, 0.75)
    # Hinterleib: Lichterkette, Triebwerksduese
    K.P(sh.poly([(95.4, 32.4), (104.4, 35.4), (108.6, 42.6), (95.6, 43.4)]), STL(), 25, 1.4, 2.0)
    K.P(sh.poly([(95.4, 45.4), (109.6, 44.6), (106.8, 53.6), (95.4, 54.4)]), ST(), 25, 1.3, 1.8)
    K.lights([(97.4, 48.2), (100.4, 48.0), (103.4, 47.8), (106.2, 47.6)], [RG, YL, RG, YL], 0.7)
    K.rivets([(97, 34.6), (103.6, 37.2), (97.2, 52.4), (104.6, 51.6)], 29, 0.75)
    K.P(sh.cap(110, 49, 118.6, 51.4, 4.2, 4.8), STD(), 10, 3.4, 4.0)
    K.P(sh.box(116.6, 45.6, 119.6, 57.2, 0.8), CU(), 14, 1.4, 1.4)
    K.P(sh.ell(121.2, 51.6, 2.6, 4.6), BLKS(), 12, 0.8, 2.4)
    K.F(sh.ell(121.8, 51.6, 1.6, 3.2), CY(), 0.9 if f else 0.55)
    # Kupferleitungen ueber die Fugen
    K.pipe([(68, 33.6), (72, 31.6), (76, 33.4)], 1.0, CU, 33)
    K.pipe([(89, 35.2), (92.6, 33.6), (96, 35.4)], 1.0, CU, 33)
    K.pipe([(69.6, 52.6), (72.2, 54.4), (75, 52.6)], 0.9, CUD, 33)
    # Rueckenkamm: Klingen
    for i, x in enumerate((44.4, 51.4, 58.4, 65.4)):
        K.P(sh.poly([(x - 2.4, 31.6 - i * 0.6), (x + 2.6, 30.4 - i * 0.6), (x + 4.6, 20.8 - (i % 2) * 2.6)]), RD() if i % 2 == 0 else STL(), 17 - i * 0.1, 1.2, 1.6)

    # ---------- Kopf ----------
    # Hals: Faltenbalg
    for i in range(4):
        K.P(sh.box(31.6 + i * 2.4, 40.4, 33.4 + i * 2.4, 60.8, 0.8), STD() if i % 2 else CUD(), 15, 0.9, 0.9)
    # Schaedeldach
    K.P(sh.poly([(4.4, 49.6), (11.4, 40.4), (24.4, 35.4), (33.4, 38.4), (35.2, 54.4), (27.4, 58.4), (8.4, 57.4)]), ST(), 22, 5.0, 7.0)
    K.P(sh.poly([(12.4, 41.2), (24.2, 36.6), (31.6, 39.4), (30.4, 45.4), (14.4, 46.6)]), STL(), 27, 1.4, 2.0)          # Stirnplatte
    K.P(sh.poly([(5.6, 49.6), (13.6, 47.4), (32.6, 46.2), (33.2, 48.6), (14, 50.4), (6.4, 51.6)]), CU(), 29, 0.8, 1.2)  # Brauenleiste
    K.P(sh.poly([(9.4, 51.2), (27.4, 49.6), (28.6, 53.4), (10.6, 54.8)]), BLKS(), 28, 0.5, 1.0, bias=-0.3)              # Sehschlitz
    K.F(sh.poly([(10.8, 51.9), (26.6, 50.5), (27.2, 52.6), (11.4, 53.9)]), RG(), 0.45)
    K.F(sh.box(13, 51.7, 19, 52.6), RG(), 1.0); K.F(sh.box(14.4, 51.8, 16.0, 52.4), WHT(), 1.0)
    K.P(sh.poly([(2.0, 52.4), (8.4, 50.0), (8.8, 56.6), (3.4, 56.4)]), CU(), 30, 1.2, 1.6)                              # Nasenpanzer
    K.rivets([(15.4, 43.2), (23.6, 39.2), (29.6, 41.4), (31.4, 51.6), (30.8, 55.6)], 31, 0.75)
    K.vents(15.4, 42.4, 4, 2.6, 2.3, vertical=True, lit=False)
    K.F(sh.poly([(20.4, 38.8), (30.4, 40.4), (30.2, 41.6), (20.2, 40.2)]), RD(), 0.8)
    K.F(sh.box(59.2, 30.4, 60.2, 42.4), BLK(), 0)
    K.groove((19.6, 37.6), (18.6, 45.6), 0.4); K.groove((27, 38), (26.4, 45.4), 0.35)
    # Antennen und Hoerner
    K.P(sh.poly([(22.4, 37.4), (16.4, 24.4), (26.4, 35.6)]), STL(), 20, 1.0, 1.3)
    K.P(sh.poly([(28.4, 37.6), (27.4, 25.4), (32.4, 37.4)]), RD(), 20, 1.0, 1.3)
    K.pipe([(13.4, 41.4), (7.4, 30.4)], 0.5, STD, 19); K.F(sh.ell(7.2, 29.8, 1.1, 1.1), RG(), 1.0)
    # Oberkiefer mit Zahnreihe
    K.P(sh.poly([(4.4, 56.6), (30.4, 56.4), (32.4, 60.4), (5.4, 60.6)]), STD(), 24, 0.9, 1.4, "bevel")
    K.teeth(6.2, 30.2, 60.2, 8, 3.6, False, 26)
    # Rachen: dunkel, mit Kanonenrohr
    K.P(sh.poly([(7.4, 58.6), (34.4, 58.4), (36.4, 66.4 + jo * 0.5), (9.4, 66.4 + jo * 0.5)]), BLKS(), 12, 0.4, 1.0, bias=-0.3)
    K.P(sh.cap(30, 62.4 + jo * 0.3, 9.4, 61.4 + jo * 0.3, 2.0, 1.7), STD(), 14, 1.8, 1.9)
    K.P(sh.box(7.2, 58.8 + jo * 0.3, 10.2, 64.2 + jo * 0.3, 0.6), CU(), 16, 1.2, 1.2)
    K.F(sh.ell(7.2, 61.4 + jo * 0.3, 0.9, 1.7), BLK(), 0)
    if f:
        K.F(sh.ell(5.6, 61.4 + jo * 0.3, 3.4, 3.2), RG(), 0.55); K.F(sh.ell(5.2, 61.4 + jo * 0.3, 1.8, 1.7), RG(), 1.0)
        K.F(sh.ell(5.0, 61.4 + jo * 0.3, 0.9, 0.9), WHT(), 1.0)
    # Unterkiefer (klappt)
    K.P(sh.poly([(6.4, 66.6 + jo), (28.4, 64.4 + jo), (36.4, 60.4 + jo * 0.3), (37.4, 68.4 + jo * 0.6), (27.4, 73.6 + jo), (10.4, 72.6 + jo)]), ST(), 23, 3.0, 4.0)
    K.P(sh.poly([(11.4, 69.6 + jo), (27, 68.4 + jo), (26.4, 72.2 + jo), (12.4, 71.6 + jo)]), CU(), 27, 0.8, 1.2)
    K.teeth(8.2, 27.4, 66.6 + jo, 6, 3.2, True, 26)
    K.P(sh.ell(34.4, 62.6 + jo * 0.3, 3.0, 3.0), CU(), 30, 2.0, 2.6); K.F(sh.ell(34.4, 62.6 + jo * 0.3, 1.0, 1.0), YL(), 1.0)   # Kiefergelenk
    K.hydraulic((33.6, 54.6), (30.4, 67.0 + jo * 0.7), 1.5, 31.5)
    K.rivets([(14, 70.6 + jo), (24.4, 70 + jo)], 32, 0.7)

    # ---------- Scheren ----------
    o = 5.0 if f else 0.6
    # hintere Schere (dunkel, im Schatten)
    K.P(sh.cap(41, 62, 33, 78, 2.8), BLKS(), 8, 2.4, 2.6)
    K.P(sh.poly([(35, 75), (20, 73 - o * 0.6), (14, 76 - o * 0.6), (24, 78.4)]), BLKS(), 9, 1.4, 1.8)
    K.P(sh.poly([(35, 81), (22, 83.4), (15, 81), (25, 79.4)]), BLKS(), 9, 1.4, 1.8)
    K.P(sh.ell(33, 78, 3.4, 3.4), CUD(), 10, 2.0, 2.8)
    # vordere Schere: Oberarm, Unterarm, Greifer mit Haken
    K.P(sh.cap(45, 63, 39, 78, 3.2), STD(), 44, 2.8, 3.0)
    K.hydraulic((48.4, 66), (41.4, 80), 1.2, 43)
    K.P(sh.cap(39, 79, 27, 86.4, 4.2, 3.8), ST(), 46, 3.4, 3.8)
    K.P(sh.poly([(37.4, 77.4), (30, 81.6), (31.4, 84.4), (39.4, 80.6)]), RD(), 50, 0.8, 1.2)
    K.groove((35.6, 84.6), (29.4, 88.4), 0.4)
    K.P(sh.ell(40, 78.6, 4.0, 4.0), CU(), 51, 2.6, 3.4); K.P(sh.ell(40, 78.6, 1.6, 1.6), ST(), 53, 1.0, 1.4)
    K.P(sh.poly([(29, 81.4), (17, 78.4 - o), (7, 79.6 - o), (2.2, 84.6 - o), (9, 83.6 - o * 0.7), (17, 84.6 - o * 0.4), (27, 86.4)]), STL(), 47, 2.0, 2.6)     # oberer Haken
    K.P(sh.poly([(18, 79.6 - o), (9, 80.4 - o), (10, 81.8 - o), (19, 81.4 - o * 0.9)]), RD(), 50, 0.5, 0.7)
    K.teeth(9, 21, 84.2 - o * 0.6, 4, 2.2, False, 46.4)
    K.P(sh.poly([(29, 91.6), (18, 94.4), (7, 94.2), (2.4, 89.6), (9, 90.2), (18, 89.4), (27, 86.6)]), ST(), 46.6, 2.0, 2.6)                                 # unterer Haken
    K.teeth(10, 20, 89.6, 3, 1.8, True, 46.2)
    K.P(sh.ell(27, 86.6, 4.6, 4.6), STD(), 52, 3.0, 4.0); K.P(sh.ell(27, 86.6, 2.2, 2.2), CU(), 54, 1.2, 1.8)
    K.F(sh.ell(27, 86.6, 0.9, 0.9), RG(), 1.0)

    # ---------- vordere Beinreihe: Huefte, Schenkel, Hydraulik, Klaue ----------
    for i, (hx, kx, fx) in enumerate(((54, 46, 42), (68, 66, 70), (86, 94, 98), (101, 114, 122))):
        K.P(sh.cap(hx, 64, kx, 77, 3.4, 2.8), ST(), 36, 2.8, 3.0)
        K.P(sh.poly([(hx - 2.4, 66), (hx + 2.0, 65), (kx + 1.6, 74), (kx - 2.0, 75)]), STL(), 38, 0.8, 1.2)                # Schenkelplatte
        K.P(sh.cap(kx, 77, fx, 90, 2.8, 2.0), STD(), 35, 2.4, 2.6)
        K.P(sh.cap(kx + 1.0, 79, fx + 0.6, 88, 1.0), STL(), 36.5, 0.8, 0.9)
        K.hydraulic((hx + 3.4, 66.4), (kx + 3.0, 79.6), 1.1, 34.5)
        K.P(sh.ell(hx, 64, 3.6, 3.4), CUD(), 39, 2.4, 3.0)
        if True:
            K.P(sh.poly([(hx - 5.4, 57.6), (hx + 5.4, 57.0), (hx + 6.2, 64.6), (hx + 0.4, 69.2), (hx - 6.0, 65.2)]), ST() if i % 2 else STL(), 42, 1.8, 2.4)
            K.F(sh.poly([(hx - 3.6, 62.6), (hx + 0.2, 65.6), (hx + 3.8, 62.2), (hx + 3.8, 63.8), (hx + 0.2, 67.2), (hx - 3.6, 64.2)]), RD(), 0.75)
            K.rivets([(hx - 3.4, 59.6), (hx + 3.6, 59.2)], 45, 0.7)
        K.P(sh.ell(kx, 77, 3.4, 3.4), CU(), 39, 2.2, 3.0); K.F(sh.ell(kx, 77, 0.9, 0.9), YL(), 1.0)
        K.P(sh.poly([(fx - 5.4, 95), (fx - 3.4, 89.4), (fx + 3.0, 88.8), (fx + 5.8, 95)]), ST(), 37, 1.8, 2.0)             # Fuss
        K.P(sh.poly([(fx - 6.4, 95), (fx - 5.0, 92.4), (fx - 2.6, 95)]), STL(), 38, 0.6, 0.8)
        K.P(sh.poly([(fx + 3.4, 95), (fx + 5.6, 92.2), (fx + 6.8, 95)]), STL(), 38, 0.6, 0.8)
        K.P(sh.box(fx - 3.0, 90.0, fx + 3.0, 91.2), RD(), 39, 0.4, 0.5)

    img = sh.render(outline=1, outline_hi=9)
    img[:, :8] = 0; img[:, 136:] = 0
    boss1.parts = K.n
    return img


# =============================================================================
#  BOSS 2 - Leviathan
# =============================================================================
def boss2(f=0):
    sh = Sheet(128, 128, 1.0, 0.0, 8.0)
    K = Kit(sh)
    jo = 8.0 if f else 2.0

    # ---------- Halsblock (rechts): dunkles Maschinenhaus mit Rohrbuendeln ----------
    K.P(sh.poly([(84, 16), (129, 12), (129, 100), (88, 98), (80, 60)]), BLKS(), 2, 2.4, 3.0)
    for i, x in enumerate((101.6, 108.0, 114.4, 120.8)):                    # senkrechte Rohre
        K.pipe([(x, 14), (x + 0.6, 98)], 2.3, CU if i % 2 == 0 else STD, 5, rings=11, ringmat=ST if i % 2 == 0 else CU)
    K.P(sh.box(98, 22, 129, 28, 0.8), ST(), 9, 1.6, 2.0, "bevel"); K.stripes(100, 23.3, 127, 26.6, 11, 4.4)
    K.P(sh.box(98, 86, 129, 92, 0.8), ST(), 9, 1.6, 2.0, "bevel"); K.stripes(100, 87.3, 127, 90.6, 11, 4.4)
    K.P(sh.box(104, 46, 129, 66, 1.4), STD(), 9, 1.4, 2.0, "bevel")
    K.vents(106.4, 48.4, 7, 19.6, 2.4)
    K.lights([(101.4, 32.6), (101.6, 37.6), (101.8, 42.6), (102.2, 70.6), (102.2, 75.6), (102.0, 80.6)], [RG, YL, RG, CY, GR, CY], 0.8)
    K.rivets([(100, 20.2), (126, 18.6), (100, 94.6), (126, 95.4), (106.4, 44.2), (126.4, 44.0), (106.4, 67.8), (126.4, 67.8)], 12, 0.8)
    # Rueckenflossen
    for i, (x, hgt) in enumerate(((92, 13), (102, 15), (112, 13), (121, 10))):
        K.P(sh.poly([(x - 4.4, 15.6), (x + 3.6, 14.4), (x + 6.6, 15.6 - hgt)]), RD() if i % 2 == 0 else STL(), 4 - i * 0.1, 1.3, 1.8)
    for i, (x, hgt) in enumerate(((94, 10), (106, 12), (118, 9))):
        K.P(sh.poly([(x - 4, 97.6), (x + 4, 98.8), (x + 6.4, 98.6 + hgt)]), STL() if i % 2 == 0 else RD(), 4 - i * 0.1, 1.3, 1.8)

    # ---------- obere und untere Kanone ----------
    for (cy, sgn) in ((6.0, 1), (106.0, -1)):
        my = cy + sgn * 7.0
        K.P(sh.poly([(74, my - 3), (100, my - 4), (104, my + 3.6), (76, my + 4)]), STD(), 13, 1.6, 2.2, "bevel")          # Lafette
        K.P(sh.cap(96, cy, 44, cy, 2.7, 2.4), STD(), 15, 2.5, 2.6)
        K.P(sh.cap(96, cy + sgn * 3.4, 56, cy + sgn * 3.4, 1.2), CUD(), 14, 1.0, 1.1)
        for x in (54, 62, 70):
            K.P(sh.box(x, cy - 3.4, x + 2.4, cy + 3.4, 0.6), ST(), 17, 1.2, 1.2)
        K.P(sh.box(38.6, cy - 3.9, 44.6, cy + 3.9, 0.9), CU(), 18, 1.8, 1.8)                                              # Muendungsbremse
        K.vents(40.0, cy - 2.2, 2, 4.4, 2.0, vertical=True, lit=False)
        K.F(sh.ell(38.4, cy, 0.9, 2.2), BLK(), 0)
        K.P(sh.ell(88, cy + sgn * 1.0, 8.6, 5.6), ST(), 19, 4.0, 5.2)                                                    # Turm
        K.P(sh.ell(86, cy + sgn * 0.2, 5.0, 3.0), STL(), 21, 1.2, 2.2)
        K.F(sh.ell(92.6, cy + sgn * 1.2, 1.3, 1.1), CY(), 1.0)
        K.rivets([(81.6, cy + sgn * 3.6), (94.6, cy + sgn * 4.2)], 22, 0.7)
        K.stripes(77, my + sgn * 0.2 - 1.2, 99, my + sgn * 0.2 + 1.2, 16, 3.6)
        if f:
            K.F(sh.ell(36.4, cy, 2.8, 2.6), RG(), 0.6); K.F(sh.ell(36.0, cy, 1.4, 1.3), WHT(), 1.0)

    # ---------- Schaedel: Grundkoerper dunkel, darauf Rippenplatten ----------
    K.P(sh.poly([(16, 50), (26, 32), (46, 20), (76, 15.6), (96, 22), (101, 52), (92, 60), (22, 58)]), BLKS(), 20, 3.0, 4.0)
    plates = [([(27.4, 33.4), (39.4, 24.6), (43.6, 25.6), (41.2, 47.6), (24.6, 48.6)], STL),
              ([(88.8, 20.4), (95.4, 23.4), (99.6, 47.6), (92.8, 45.4)], STD)]
    for i, (pts, mt) in enumerate(plates):
        K.P(sh.poly(pts), mt(), 24 + i * 0.4, 3.4, 4.6)
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        cx = sum(xs) / len(xs)
        K.groove((cx - 0.6, min(ys) + 3), (cx + 0.8, max(ys) - 3), 0.35)
        K.rivets([(min(xs) + 2.4, min(ys) + 4.4), (max(xs) - 2.4, max(ys) - 3.4)], 30, 0.75)
    # Rippenbogen ueber dunklem Maschinenraum
    K.pipe([(46, 30.4), (68, 28.4), (90, 31.4)], 1.5, CU, 21.5)
    K.pipe([(46, 38.4), (68, 36.6), (91, 39.4)], 1.1, RD, 21.5)
    for i in range(6):
        x = 47.4 + i * 7.5
        K.P(sh.cap(x + 1.2, 19.6, x - 0.6, 30, 2.3), ST() if i % 2 else STL(), 25 + i * 0.2, 2.1, 2.2)
        K.P(sh.cap(x - 0.6, 30, x + 1.6, 44.4, 2.3, 2.0), ST() if i % 2 else STL(), 25 + i * 0.2, 2.1, 2.2)
        K.rivets([(x - 0.4, 30)], 29, 0.8, CU)
        K.F(sh.ell(x + 4.2, 24.6 + (i % 2) * 9.4, 0.8, 0.8), GR() if i % 2 else RG(), 1.0, 23.0)
    K.P(sh.poly([(44, 21.6), (58, 17.2), (74, 15.4), (90, 18.6), (95, 22.4), (90, 23.2), (74, 20.4), (58, 22.0), (45, 25.4)]), STD(), 28, 1.4, 2.0)   # Scheitelkamm
    K.F(sh.poly([(60, 18.2), (74, 16.8), (86, 19.2), (86, 20.4), (74, 18.2), (60, 19.6)]), RD(), 0.8)
    # Schaedelnaht mit Kupferleitung und Lichtern
    K.pipe([(27, 47.4), (44, 47.0), (62, 45.2), (80, 44.4), (98, 47.6)], 1.3, CU, 31, rings=7)
    K.lights([(35.6, 30.4)], [CY], 0.8)
    # Hoerner / Klingen auf dem Scheitel
    K.P(sh.poly([(36, 26.6), (22.4, 13.4), (43.6, 22.8)]), CU(), 22, 1.4, 1.8)
    K.P(sh.poly([(52, 20.6), (46.4, 9.4), (60.4, 18.4)]), STL(), 22.4, 1.3, 1.7)
    K.P(sh.poly([(68, 17.8), (66.4, 9.6), (76.4, 16.8)]), CU(), 22.6, 1.2, 1.6)
    # Wangenpanzer mit Kiemengitter
    K.P(sh.poly([(60, 47.6), (98, 50.4), (97, 58.4), (62, 57.4)]), STD(), 26, 1.2, 1.8, "bevel")
    K.vents(66, 50.4, 9, 5.6, 3.3, vertical=True)
    # Augenhoehle: tief, dunkel, kleiner gluehender Sensor
    K.P(sh.ell(38.6, 39.6, 9.6, 6.8), BLKS(), 32, 0.4, 3.0, bias=-0.35)
    K.P(sh.poly([(27.6, 33.6), (49.4, 30.4), (50.6, 34.4), (28.6, 38.2)]), CU(), 35, 1.3, 1.8)             # Brauenwulst
    K.P(sh.ell(39.4, 40.4, 4.2, 3.6), STD(), 34, 1.6, 2.6)
    K.F(sh.ell(38.6, 40.4, 2.5, 2.2), RG(), 0.5); K.F(sh.ell(38.2, 40.2, 1.4, 1.3), RG(), 1.0); K.F(sh.ell(37.8, 39.8, 0.6, 0.6), WHT(), 1.0)
    K.pipe([(46.4, 42.6), (54, 46.4)], 0.8, CUD, 33)
    K.rivets([(29.6, 42.4), (47.6, 44.0)], 36, 0.7)

    # ---------- Oberkiefer / Schnabel ----------
    K.P(sh.poly([(2.0, 59.6), (15.6, 50.4), (30, 53.6), (96, 58.6), (97, 66.6), (30, 66.6), (6.4, 65.4)]), ST(), 34, 4.0, 5.4)
    K.P(sh.poly([(3.6, 59.4), (15.6, 52.2), (26, 54.4), (24.6, 59.4), (8, 62.4)]), CU(), 38, 1.6, 2.2)          # Schnabelkappe
    K.P(sh.poly([(29, 55.6), (58, 57.2), (58.6, 61.2), (28.4, 60.2)]), STL(), 38, 1.0, 1.6)
    K.P(sh.poly([(61, 57.6), (94, 59.8), (94.6, 63.6), (61.6, 61.6)]), STL(), 38, 1.0, 1.6)
    K.groove((8, 63.4), (95, 65.4), 0.4)
    K.F(sh.poly([(30, 54.4), (94, 59.0), (94, 60.0), (30, 55.5)]), RD(), 0.8)
    K.F(sh.box(58.8, 57.2, 60.8, 62.4), BLK(), 0)
    K.F(sh.poly([(28, 62.0), (94, 64.0), (94, 65.4), (28, 63.5)]), BLK(), 0)
    for i in range(11):
        K.F(sh.box(30 + i * 6.0, 62.4 + i * 0.18, 31.4 + i * 6.0, 63.4 + i * 0.18), (RG, YL, CY)[i % 3](), 1.0, 201)
    K.lights([(50, 21.2), (92.6, 21.6)], [CY], 0.8)
    K.rivets([(31, 57.8), (44, 58.6), (56, 59.2), (64, 59.6), (78, 60.6), (91, 61.6)], 40, 0.7)
    K.F(sh.ell(8.4, 57.2, 1.0, 0.9), BLK(), 0); K.F(sh.ell(12.4, 55.4, 1.0, 0.9), BLK(), 0)                # Nuestern
    K.teeth(8.4, 76.4, 66.2, 17, 5.4, False, 36)
    K.P(sh.poly([(3.2, 61.4), (0.8, 70.4), (8.0, 65.2)]), STL(), 37, 1.0, 1.3)                            # Hakenzahn

    # ---------- Rachen mit Hauptkanone ----------
    my = 71.0 + jo * 0.45
    K.P(sh.poly([(10, 64.4), (96, 64.4), (97, 80 + jo * 0.6), (14, 78 + jo * 0.8)]), BLKS(), 16, 0.4, 1.2, bias=-0.3)
    for x in range(34, 90, 8):                                                                              # Gaumenrippen
        K.P(sh.cap(x, 65, x + 2.4, 78 + jo * 0.6, 1.1), CUD(), 17, 0.9, 1.0)
    K.P(sh.cap(70, my, 22, my, 3.2, 2.8), STD(), 19, 2.9, 3.0)
    for x in (30, 40, 50, 60):
        K.P(sh.box(x, my - 3.8, x + 2.2, my + 3.8, 0.6), ST(), 21, 1.2, 1.2)
    K.P(sh.box(17.4, my - 4.3, 23.4, my + 4.3, 0.9), CU(), 22, 2.0, 2.0)
    K.F(sh.ell(17.2, my, 1.1, 2.7), BLK(), 0)
    if f:
        K.F(sh.ell(14.4, my, 5.4, 5.0), RG(), 0.5); K.F(sh.ell(13.8, my, 3.2, 3.0), RG(), 1.0); K.F(sh.ell(13.4, my, 1.6, 1.5), WHT(), 1.0)
    else:
        K.F(sh.ell(17.6, my, 0.7, 1.4), RG(), 0.6)

    # ---------- Unterkiefer (klappt) ----------
    K.P(sh.poly([(10, 79.6 + jo), (34, 76.4 + jo), (94, 72.6 + jo * 0.3), (98, 84.4 + jo * 0.4), (62, 94.6 + jo), (20, 91.6 + jo)]), ST(), 33, 4.0, 5.6)
    K.P(sh.poly([(12, 82 + jo), (33, 79 + jo), (32, 88.4 + jo), (20, 89.4 + jo)]), CU(), 37, 1.4, 2.0)
    K.P(sh.poly([(36, 79.6 + jo), (62, 77.4 + jo * 0.7), (62.6, 90.6 + jo), (36.4, 89.6 + jo)]), STL(), 37, 1.2, 1.8)
    K.P(sh.poly([(65, 77.4 + jo * 0.7), (92, 75.4 + jo * 0.35), (95, 83.4 + jo * 0.4), (65.6, 91.4 + jo * 0.9)]), ST(), 37, 1.2, 1.8)
    K.teeth(13, 78, 77.2 + jo * 0.9, 15, 5.0, True, 35)
    K.vents(40, 82.4 + jo, 3, 18, 2.3)
    K.F(sh.box(33.6, 79.6 + jo, 35.2, 90.4 + jo), BLK(), 0); K.F(sh.box(62.9, 78.0 + jo * 0.8, 64.5, 91.6 + jo * 0.9), BLK(), 0)
    K.pipe([(22, 90.0 + jo), (60, 92.4 + jo), (92, 84.4 + jo * 0.5)], 1.2, CU, 39, rings=6)
    K.F(sh.poly([(66.4, 79.0 + jo * 0.7), (91, 77.2 + jo * 0.4), (91.4, 78.6 + jo * 0.4), (66.6, 80.6 + jo * 0.7)]), RD(), 0.8)
    K.rivets([(15, 85 + jo), (29, 82 + jo), (38.6, 81.4 + jo), (60, 79.6 + jo * 0.8), (68, 80 + jo * 0.7), (90, 78.4 + jo * 0.4)], 40, 0.7)
    K.lights([(70, 86 + jo * 0.8), (75, 84.8 + jo * 0.75), (80, 83.6 + jo * 0.7), (85, 82.4 + jo * 0.6)], [YL, RG], 0.75)
    K.P(sh.poly([(12, 90.4 + jo), (20, 91.8 + jo), (14, 97.4 + jo)]), STL(), 31, 1.0, 1.3)                  # Kinnsporn
    K.P(sh.poly([(30, 92.4 + jo), (40, 93.6 + jo), (34, 97.4 + jo)]), RD(), 31, 1.0, 1.3)
    # Kiefergelenk, Hydraulik, Schlaeuche zum Hals
    K.P(sh.ell(92, 70 + jo * 0.2, 6.4, 6.4), CU(), 41, 3.6, 5.0)
    K.P(sh.ell(92, 70 + jo * 0.2, 3.0, 3.0), ST(), 43, 1.8, 2.6); K.F(sh.ell(92, 70 + jo * 0.2, 1.1, 1.1), YL(), 1.0)
    K.hydraulic((99, 56), (84, 84 + jo * 0.5), 2.0, 44)
    K.pipe([(100, 74), (93, 86 + jo * 0.4), (78, 92 + jo * 0.9)], 1.6, CUD, 30, rings=5, ringmat=CU)
    K.pipe([(101, 80), (96, 92 + jo * 0.3), (84, 96.4 + jo * 0.6)], 1.3, RD, 29, rings=5)
    K.pipe([(98, 48), (104, 54), (104, 62)], 1.5, CU, 32, rings=5)

    img = sh.render(outline=1, outline_hi=9)
    img[:8] = 0; img[120:] = 0
    boss2.parts = K.n
    return img


# =============================================================================
#  BOSS 3 - Schmelzkoloss (Giesserei): schwarzer Ofen auf Stampfbeinen,
#  Kern hinter Panzerklappen (f = 1: Klappen offen, Kern gluehend), Giesskelle auf der Schulter
# =============================================================================
def boss3(f=0):
    sh = Sheet(144, 96, 1.0, 8.0, 0.0)
    K = Kit(sh)
    op = 7.0 if f else 0.0

    # ---------- hinteres Bein (Schatten) ----------
    K.P(sh.cap(92, 60, 100, 78, 6.0, 5.0), BLKS(), 1, 3.0, 4.0)
    K.P(sh.cap(100, 78, 96, 90, 5.0, 4.4), BLKS(), 1.2, 2.6, 3.0)
    K.P(sh.poly([(84, 95), (88, 88), (106, 88), (110, 95)]), BLKS(), 2, 1.6, 2.0)
    K.hydraulic((106, 62), (104, 86), 1.6, 3)

    # ---------- Schornsteine auf dem Ruecken ----------
    for i, (x, h) in enumerate(((84, 6), (94, 2), (104, 9))):
        K.P(sh.box(x - 3.4, h, x + 3.4, 30, 0.6), BLKS(), 4 + i * 0.1, 2.2, 2.6)
        K.P(sh.box(x - 4.6, h - 1.6, x + 4.6, h + 1.6, 0.5), CU(), 6, 1.0, 1.2)
        K.F(sh.ell(x, h - 1.0, 2.6, 1.0), RG(), 0.9 if f else 0.55)
        for yy in range(int(h) + 5, 28, 6):
            K.P(sh.box(x - 3.8, yy, x + 3.8, yy + 1.0, 0.3), STD(), 7, 0.6, 0.6)

    # ---------- Ofenleib ----------
    body = [(20, 30), (40, 18), (96, 20), (116, 32), (120, 62), (108, 72), (30, 74), (14, 62)]
    K.P(sh.poly(body), BLKS(), 10, 7.0, 10.0)
    # Panzerplatten mit Fugen
    plates = [[(24, 32), (42, 22), (66, 22), (64, 40), (26, 44)],
              [(68, 22), (94, 23), (110, 34), (104, 44), (68, 42)],
              [(70, 45), (104, 47), (112, 58), (104, 68), (72, 68)]]
    for i, pl in enumerate(plates):
        K.P(sh.poly(pl), STD() if i != 1 else BLKS(), 16 + i * 0.2, 3.0, 4.0)
    K.rivets([(30, 36), (40, 26), (60, 25), (62, 37), (72, 26), (90, 26), (104, 36), (76, 50), (100, 50), (78, 64), (100, 64)], 22, 0.8)
    K.vents(74, 28, 4, 22, 3.0, lit=False)
    K.stripes(28, 46, 64, 49, 21, 4.0)
    K.lights([(80, 57), (86, 57), (92, 57), (98, 57)], [RG, YL], 0.8)
    K.groove((66, 22), (66, 42), 0.45); K.groove((68, 44), (108, 46), 0.4)
    # Kupferleitungen zum Kern
    K.pipe([(110, 40), (116, 50), (110, 66), (70, 70), (44, 68)], 1.6, CU, 24, rings=6)
    K.pipe([(64, 24), (54, 16), (44, 14), (38, 10)], 1.2, CUD, 9, rings=5)

    # ---------- Kern: runde Ofentuer vorne ----------
    cx, cy = BOSS3_MOUTH[0] + 14, BOSS3_MOUTH[1]
    K.P(sh.ell(cx, cy, 15, 15), ST(), 26, 3.0, 4.0)                 # Stahlring
    K.P(sh.ell(cx, cy, 11.6, 11.6), BLKS(), 27, 0.6, 1.2, bias=-0.3)
    if f:                                                            # offen: weissgluehender Kern
        K.F(sh.ell(cx, cy, 10.0, 10.0), RG(), 0.55)
        K.F(sh.ell(cx, cy, 7.0, 7.0), RG(), 0.9)
        K.F(sh.ell(cx, cy, 4.4, 4.4), YL(), 1.0)
        K.F(sh.ell(cx - 1, cy - 1, 2.0, 2.0), WHT(), 1.0)
    else:                                                            # zu: nur ein schmaler Glutspalt zwischen den Klappen
        K.F(sh.box(cx - 9, cy - 0.8, cx + 9, cy + 0.8), RG(), 0.6, 201)
    # Panzerklappen (oben/unten), gehen auf
    K.P(sh.poly([(cx - 12, cy - 1 - op), (cx + 12, cy - 1 - op), (cx + 10, cy - 11 - op), (cx - 10, cy - 11 - op)]), STL(), 30, 1.6, 2.0)
    K.P(sh.poly([(cx - 12, cy + 1 + op), (cx + 12, cy + 1 + op), (cx + 10, cy + 11 + op), (cx - 10, cy + 11 + op)]), ST(), 30, 1.6, 2.0)
    K.F(sh.box(cx - 10, cy - 3 - op, cx + 10, cy - 2 - op), RD(), 0.9)
    K.F(sh.box(cx - 10, cy + 2 + op, cx + 10, cy + 3 + op), RD(), 0.9)
    K.rivets([(cx - 13, cy), (cx + 13, cy), (cx, cy - 14), (cx, cy + 14)], 33, 0.9, CU)

    # ---------- Kopf: flache Panzerhaube mit Sehschlitz ----------
    K.P(sh.poly([(30, 26), (36, 12), (54, 8), (62, 14), (60, 24), (34, 30)]), ST(), 34, 3.0, 4.0)
    K.P(sh.poly([(36, 17), (58, 13), (59, 17), (37, 21)]), BLKS(), 36, 0.5, 1.0, bias=-0.3)
    K.F(sh.poly([(38, 17.6), (56, 14.4), (56.4, 16.4), (38.4, 19.6)]), RG(), 0.5)
    K.F(sh.box(40, 17, 46, 18.4), RG(), 1.0); K.F(sh.box(41.4, 17.2, 43, 18), WHT(), 1.0)
    K.rivets([(34, 24), (58, 22), (50, 10)], 38, 0.7)

    # ---------- Giesskelle auf der Schulter (Zweitwaffe, wirft Glut) ----------
    gx, gy = BOSS3_GUN2
    K.P(sh.cap(64, 20, gx + 6, gy + 6, 2.4), STD(), 40, 2.0, 2.2)
    K.P(sh.ell(gx + 4, gy + 6, 7.0, 5.0), BLKS(), 41, 2.6, 3.4)
    K.P(sh.poly([(gx - 4, gy + 4), (gx + 12, gy + 2), (gx + 10, gy + 6), (gx - 3, gy + 7)]), CU(), 43, 0.8, 1.2)
    K.F(sh.ell(gx + 3, gy + 3.6, 5.0, 1.4), RG(), 1.0 if f else 0.7)

    # ---------- Arm mit Schmiedehammer (vorne unten) ----------
    K.P(sh.cap(46, 62, 34, 78, 4.0, 3.4), STD(), 44, 3.0, 3.4)
    K.hydraulic((50, 60), (38, 80), 1.3, 45)
    K.P(sh.ell(46, 62, 4.6, 4.6), CU(), 47, 2.6, 3.4)
    K.P(sh.box(14, 76, 40, 90, 1.2), ST(), 46, 3.6, 4.0)             # Hammerkopf
    K.P(sh.box(14, 76, 40, 79, 0.6), STL(), 48, 0.8, 1.0)
    K.stripes(16, 84, 38, 87, 49, 4.0)
    K.rivets([(18, 81), (36, 81)], 50, 0.8)

    # ---------- vorderes Stampfbein ----------
    K.P(sh.cap(70, 66, 64, 80, 7.0, 6.0), ST(), 50, 3.6, 4.4)
    K.P(sh.cap(64, 80, 68, 90, 6.0, 5.4), STD(), 49, 3.0, 3.6)
    K.hydraulic((78, 66), (74, 88), 1.6, 51)
    K.P(sh.ell(64, 80, 5.0, 5.0), CU(), 53, 2.6, 3.6); K.F(sh.ell(64, 80, 1.4, 1.4), YL(), 1.0)
    K.P(sh.poly([(52, 95), (56, 88), (80, 88), (84, 95)]), ST(), 52, 2.0, 2.4)
    K.P(sh.box(56, 89.4, 80, 91, 0.4), RD(), 54, 0.4, 0.5)

    img = sh.render(outline=1, outline_hi=9)
    img[:, :8] = 0; img[:, 136:] = 0
    boss3.parts = K.n
    return img


# 0.99: BOSS 4 (Robo-Aal) kommt aus soleil0815s Gemini-Blatt (gemlab.boss4).


# =============================================================================
def _check():
    for f in (0, 1):
        a = boss1(f)
        assert a.shape == (96, 144) and a.dtype == np.uint8
        assert not a[:, :8].any() and not a[:, 136:].any()
        b = boss2(f)
        assert b.shape == (128, 128) and b.dtype == np.uint8
        assert not b[:8].any() and not b[120:].any()
    return True


def sheet():
    from PIL import Image
    import mock
    pal = np.array([(0, 0, 0)] + list(mock.FG), np.uint8)
    fr = [boss3(0), boss3(1)]
    W = sum(a.shape[1] + 8 for a in fr) + 8
    img = np.zeros((136, W, 3), np.uint8); img[:] = (22, 26, 48)
    x = 8
    for a in fr:
        h, w = a.shape
        blk = img[4:4 + h, x:x + w]
        blk[a > 0] = pal[a[a > 0]]
        x += w + 8
    Image.fromarray(img).resize((W * 4, 136 * 4), Image.NEAREST).save("/tmp/boss_all.png")
    for nm, a in (("boss1", fr[0]), ("boss2", fr[2])):
        h, w = a.shape
        im = np.zeros((h, w, 3), np.uint8); im[:] = (22, 26, 48)
        im[a > 0] = pal[a[a > 0]]
        Image.fromarray(im).resize((w * 6, h * 6), Image.NEAREST).save(f"/tmp/{nm}_zoom.png")
    return boss1.parts, boss2.parts


if __name__ == "__main__":
    _check()
    print("Teile:", sheet())
