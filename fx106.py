"""0.106: kleine Zusatzgrafiken (Indexbilder, Farben 1..15 wie sprites2.FGPAL - 9..12 Stahl, 13 Rot, 14 Glut, 12 Weiss)
ARMR  16x16, 2 Bilder: Panzerplatte vorn am Kriecher (heil / gesprungen) - Blick links, gespiegelt fuer rechts
RAGE  32x24, 1 Bild : rot gluehende Risse auf dem Koerper (Panzer ab -> Raserei), flackert (jedes 2. Bild)
SCAN  16x16, 2 Bilder: Scanstrahl-Stueck (senkrecht, rot) / Zielpunkt am Boden"""
import numpy as np
from scipy import ndimage


def armor(f):
    t = np.zeros((16, 16), np.uint8)
    yy, xx = np.mgrid[0:16, 0:16]
    # gewoelbte Platte, symmetrisch (fuer beide Blickrichtungen): 12 breit, 14 hoch
    shape = ((xx - 7.5) ** 2 / 6.3 ** 2 + (yy - 8.5) ** 2 / 7.2 ** 2 <= 1)
    t[shape] = 10
    t[shape & (yy < 6)] = 11                           # Licht oben
    t[shape & (yy < 3)] = 12
    t[shape & (yy >= 13)] = 9                          # Schatten unten
    for (y, x) in ((5, 4), (5, 11), (11, 4), (11, 11), (8, 7)):
        if shape[y, x]:
            t[y, x] = 12                               # Nieten
            if y + 1 < 16 and shape[y + 1, x]:
                t[y + 1, x] = 9
    if f == 1:                                         # gesprungen: Riss quer, ein Stueck fehlt
        for (y, x) in ((3, 7), (4, 7), (5, 8), (6, 8), (7, 9), (8, 8), (9, 9), (10, 10), (11, 10)):
            t[y, x] = 1
        t[(xx < 5) & (yy > 10)] = 0
    mk = t > 0
    t[ndimage.binary_dilation(mk) & ~mk] = 1
    return t


def rage(f=0):
    rng = np.random.default_rng(106)
    t = np.zeros((24, 32), np.uint8)
    yy, xx = np.mgrid[0:24, 0:32]
    body = (xx - 16) ** 2 / 10.0 ** 2 + (yy - 13) ** 2 / 5.5 ** 2 <= 1
    for _ in range(7):                                 # verzweigte Risse
        y, x = rng.integers(9, 17), rng.integers(8, 24)
        for _s in range(9):
            if body[y, x]:
                t[y, x] = 13 if t[y, x] != 14 else 14
            y += rng.integers(-1, 2); x += rng.integers(-1, 2)
            y = int(np.clip(y, 0, 23)); x = int(np.clip(x, 0, 31))
    core = ndimage.binary_erosion(t > 0)
    t[(t > 0) & ~core & (rng.random((24, 32)) < 0.35)] = 14     # heisse Stellen
    for (y, x) in zip(*np.nonzero(t == 13)):
        if rng.random() < 0.15:
            t[y, x] = 12
    return t


def scan(f):
    t = np.zeros((16, 16), np.uint8)
    if f == 0:
        t[:, 7] = 13; t[:, 8] = 12; t[::3, 9] = 13         # Strahl mit flackernder Kante
    else:
        yy, xx = np.mgrid[0:16, 0:16]
        d = np.hypot(xx - 7.5, (yy - 12) * 2)
        t[(d < 7.5) & (d >= 5.5)] = 13                      # Zielring am Boden (flach)
        t[d < 2.5] = 12
        t[(abs(xx - 7.5) < 1) & (yy < 12)] = 13
    return t


def tablet(f):
    """0.125: Datentafel (Extra-Art 14-16) - Stahlrahmen, leuchtender Bildschirm mit Textzeilen, Bild 1 heller."""
    t = np.zeros((16, 16), np.uint8)
    t[2:15, 2:14] = 10                                # Gehaeuse
    t[2, 2:14] = 11; t[2:15, 2] = 11                  # Licht oben links
    t[14, 3:14] = 9; t[3:15, 13] = 9                  # Schatten
    t[4:12, 4:12] = 1                                 # Bildschirm (dunkel)
    for y in (5, 7, 9):
        t[y, 5:(11 if y != 9 else 9)] = 15 if f == 0 else 12   # Textzeilen
    t[13, 7:9] = 15 if f == 0 else 12                 # Knopf
    mk = t > 0
    out = np.zeros((16, 16), np.uint8)
    out[mk] = t[mk]
    from scipy import ndimage
    ring = ndimage.binary_dilation(mk) & ~mk
    out[ring] = 1
    return out
