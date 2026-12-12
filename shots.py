"""Kleine Hilfsbilder in Palette mock.FG (Index 1..15): Kern (CORE), Warnzeichen (WARN), Riss (CRACK).
0.128: die alten gezeichneten Gegnerschuesse (Plasmabolzen, Nadel, Ring, Glutbrocken, Funke, Truemmer, Blitz) sind
raus - die Schuesse kommen jetzt aus soleil0815s Gemini-Blaettern (fx128.py).
"""
import numpy as np

W, H = 16, 10


def _blank():
    return np.zeros((H, W), np.uint8)


def _ell(a, cx, cy, rx, ry, v):
    yy, xx = np.mgrid[0:H, 0:W]
    a[((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2 <= 1] = v


def core(f=0):
    """Pulsierender Schwachpunkt (16 x 16): 3 Stufen, weiss -> gelb -> orange, Radius pulsiert"""
    a = np.zeros((16, 16), np.uint8)
    yy, xx = np.mgrid[0:16, 0:16]
    d = np.hypot(xx - 7.5, yy - 7.5)
    r = (5.0, 6.4, 7.6)[f]
    a[d <= r] = 13
    a[d <= r - 1.2] = 14
    a[d <= r - 2.6] = 6
    a[d <= r - 4.0] = 12
    if f == 2:                                  # Funkenkranz
        for ang in range(0, 360, 45):
            import math
            x = int(7.5 + 7.4 * math.cos(math.radians(ang))); y = int(7.5 + 7.4 * math.sin(math.radians(ang)))
            if 0 <= x < 16 and 0 <= y < 16:
                a[y, x] = 12
    return a


def warn(f=0):
    """Einschlag-Warnung (16 x 16): Pfeil nach unten ueber einer Ziellinie, blinkt rot/gelb"""
    a = np.zeros((16, 16), np.uint8)
    c = 13 if f == 0 else 14
    for y in range(2, 10):
        w_ = (y - 2) if y < 6 else 0
        if y < 6:
            a[y, 6:10] = c
        else:
            a[y, 3 + (y - 6):13 - (y - 6)] = c
    a[1, 6:10] = 12
    a[12:14, 1:15] = c; a[12, 1:15] = 12
    a[14, 3:13] = 1
    return a


def crack(f=0):
    """0.89 Schmelzkoloss (soleil0815: "die Pfeile nach unten gefallen mir nicht"): gluehender Riss im Boden
    (32 x 8) - zeigt, wo gleich fluessiges Metall hochschiesst. Bild 0 glimmt, Bild 1 gluet hell."""
    a = np.zeros((8, 32), np.uint8)
    ys = [4, 4, 3, 3, 4, 5, 5, 4, 4, 3, 2, 3, 4, 4, 5, 5, 4, 3, 3, 4, 4, 5, 4, 4, 3, 3, 4, 4]
    hot, mid, dim = (12, 14, 13) if f else (14, 13, 1)
    for i, y in enumerate(ys):
        x = 2 + i
        a[y, x] = hot if 4 <= i <= 23 else mid
        if 0 < y < 7:
            if a[y - 1, x] == 0:
                a[y - 1, x] = mid if 6 <= i <= 21 else dim
            if a[y + 1, x] == 0:
                a[y + 1, x] = dim
    for bx, by, d in ((9, 3, -1), (18, 5, 1), (24, 3, -1)):      # Seitenrisse
        a[by + d, bx + 1] = mid
        if 0 <= by + 2 * d < 8:
            a[by + 2 * d, bx + 2] = dim
    return a

