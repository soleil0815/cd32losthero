"""Gleiter-Entwuerfe (0.69) im R-Type-Geist: klein, schlank, weiss-blau, gluehender Antrieb.
Bauteile mit flachen Farbflaechen, Lichtkante oben, Schattenkante unten, Trennlinien, Kontur.
Nur Farben der Heldenpalette (der Gleiter ist ein Hardware-Sprite wie der Held). 48x48, Muendung ~(42,21)."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HPAL = [(8, 9, 16), (24, 30, 48), (46, 58, 84), (80, 96, 124), (128, 146, 172), (222, 232, 244), (54, 28, 14),
        (112, 62, 28), (170, 108, 50), (226, 180, 116), (150, 120, 100), (32, 34, 46), (70, 150, 255), (160, 225, 255),
        (250, 255, 255)]
WH = [HPAL[2], HPAL[3], HPAL[4], HPAL[5], HPAL[14]]
BL = [HPAL[1], HPAL[2], HPAL[12], HPAL[13], HPAL[14]]
DK = [HPAL[0], HPAL[1], HPAL[2], HPAL[3], HPAL[4]]
OR = [HPAL[6], HPAL[7], HPAL[8], HPAL[9], HPAL[14]]
O = HPAL[0]
W = H = 48


def shade(img, owner, pts, R, pid, spec=True):
    m = Image.new("1", (W, H), 0)
    ImageDraw.Draw(m).polygon(pts, fill=1)
    mk = np.asarray(m, bool)
    if not mk.any():
        return
    up = mk & ~np.roll(mk, 1, 0); dn = mk & ~np.roll(mk, -1, 0)
    lf = mk & ~np.roll(mk, 1, 1); rt = mk & ~np.roll(mk, -1, 1)
    ys, xs = np.where(mk); y0 = ys.min()
    for y, x in zip(ys, xs):
        c = R[2]
        if y <= y0 + 1: c = R[3]
        if up[y, x]: c = R[4] if x < xs.mean() + 4 else R[3]
        if dn[y, x]: c = R[1]
        if (up[y, x] or dn[y, x] or lf[y, x] or rt[y, x]) and owner[y, x] >= 0 and owner[y, x] != pid:
            c = R[0]
        img[y, x] = c; owner[y, x] = pid


def finish(img, owner):
    m = owner >= 0
    ring = ndimage.binary_dilation(m) & ~m
    img[ring] = O
    return img, m | ring


def design_a():
    """R-9-Art: lange Nadelnase, Kanzel, kleine Pfeilfluegel oben/unten, kraeftiger Triebwerksblock"""
    img = np.zeros((H, W, 3), np.uint8); ow = np.full((H, W), -1)
    S = lambda p, R, k: shade(img, ow, p, R, k)
    S([(8, 15), (14, 15), (19, 19), (12, 19)], WH, 1)                         # Leitwerk oben
    S([(10, 27), (17, 23), (21, 23), (15, 30)], DK, 2)                        # Flosse unten
    S([(4, 17), (16, 17), (16, 26), (4, 26)], DK, 3)                          # Triebwerksblock
    S([(2, 18), (5, 18), (5, 21), (2, 21)], OR, 4); S([(2, 22), (5, 22), (5, 25), (2, 25)], OR, 5)
    S([(14, 17), (30, 16), (44, 20), (46, 21), (44, 22), (30, 25), (14, 25)], WH, 6)   # Rumpf + Nadel
    S([(16, 22), (32, 22), (36, 23), (16, 23)], BL, 7)                        # Zierstreifen
    S([(21, 13), (27, 12), (32, 15), (31, 17), (21, 17)], BL, 8)              # Kanzel
    S([(17, 20), (26, 20), (22, 28), (15, 28)], WH, 9)                        # Fluegel vorn
    return finish(img, ow)


def design_b():
    """Gabelbug: zwei Zinken mit Energie-Emitter dazwischen, kompakter Rumpf, Doppeltriebwerk"""
    img = np.zeros((H, W, 3), np.uint8); ow = np.full((H, W), -1)
    S = lambda p, R, k: shade(img, ow, p, R, k)
    S([(6, 13), (13, 13), (18, 18), (10, 18)], WH, 1)
    S([(3, 17), (15, 17), (15, 27), (3, 27)], DK, 2)
    S([(1, 18), (4, 18), (4, 21), (1, 21)], OR, 3); S([(1, 23), (4, 23), (4, 26), (1, 26)], OR, 4)
    S([(13, 16), (30, 16), (34, 18), (34, 26), (30, 27), (13, 27)], WH, 5)        # Rumpf
    S([(32, 16), (45, 18), (45, 20), (33, 20)], WH, 6)                           # Zinke oben
    S([(32, 23), (45, 23), (45, 25), (33, 27)], WH, 7)                           # Zinke unten
    S([(33, 20), (40, 20), (40, 23), (33, 23)], BL, 8)                           # Emitter
    S([(18, 12), (26, 11), (30, 15), (29, 17), (18, 17)], BL, 9)                 # Kanzel
    S([(16, 26), (25, 26), (20, 32), (13, 32)], DK, 10)                          # Flosse
    return finish(img, ow)


def design_c():
    """Delta-Abfangjaeger: breiter gepfeilter Deltafluegel, kurze Nase, flaches Profil"""
    img = np.zeros((H, W, 3), np.uint8); ow = np.full((H, W), -1)
    S = lambda p, R, k: shade(img, ow, p, R, k)
    S([(5, 11), (20, 18), (12, 18)], WH, 1)                                       # oberer Deltafluegel
    S([(4, 18), (14, 18), (14, 25), (4, 25)], DK, 2)
    S([(2, 19), (5, 19), (5, 24), (2, 24)], OR, 3)
    S([(12, 18), (34, 17), (43, 21), (34, 24), (12, 24)], WH, 4)                  # Rumpf
    S([(6, 31), (14, 24), (30, 24)], WH, 5)                                       # unterer Deltafluegel
    S([(14, 21), (30, 20), (30, 21), (14, 22)], BL, 6)
    S([(22, 14), (29, 14), (33, 18), (22, 18)], BL, 7)                            # Kanzel
    return finish(img, ow)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "/home/claude/lh")
    import glider2
    P = np.array([(0, 0, 0)] + HPAL, np.uint8)
    old = glider2.glider(0); oi = P[old]; om = old > 0
    bgc = np.array([10, 8, 22], np.uint8)
    cells = []
    for img, a in [(oi, om)] + [d() for d in (design_a, design_b, design_c)]:
        c = np.zeros((H, W, 3), np.uint8) + bgc
        c[a] = img[a]
        # Triebwerksflamme
        if img is not oi:
            for k, (y0, y1) in enumerate(((18, 21), (22, 25))):
                for x in range(0, 2):
                    c[y0:y1, x] = (250, 200, 90)
        cells.append(np.pad(c, ((4, 4), (4, 4), (0, 0)), constant_values=0))
    im = np.concatenate(cells, 1)
    Image.fromarray(im).resize((im.shape[1] * 6, im.shape[0] * 6), Image.NEAREST).save("/tmp/s/glider4.png")


def design_a2():
    """A mit mehr Details: Plattenfugen, Lufteinlass, Kanzelglanz und -rahmen, Sensorspitze, Zierstreifen,
    Raketenhalter unter dem Fluegel, Kuehlrippen am Triebwerk, Positionslicht, Antenne."""
    img = np.zeros((H, W, 3), np.uint8); ow = np.full((H, W), -1)
    S = lambda p, R, k: shade(img, ow, p, R, k)
    S([(8, 15), (14, 15), (19, 19), (12, 19)], WH, 1)                         # Leitwerk oben
    S([(10, 27), (17, 23), (21, 23), (15, 30)], DK, 2)                        # Flosse unten
    S([(4, 17), (16, 17), (16, 26), (4, 26)], DK, 3)                          # Triebwerksblock
    S([(2, 18), (5, 18), (5, 21), (2, 21)], OR, 4); S([(2, 22), (5, 22), (5, 25), (2, 25)], OR, 5)
    S([(14, 17), (30, 16), (44, 20), (46, 21), (44, 22), (30, 25), (14, 25)], WH, 6)   # Rumpf + Nadel
    S([(16, 22), (32, 22), (36, 23), (16, 23)], BL, 7)                        # Zierstreifen
    S([(21, 13), (27, 12), (32, 15), (31, 17), (21, 17)], BL, 8)              # Kanzel
    S([(17, 20), (26, 20), (22, 28), (15, 28)], WH, 9)                        # Fluegel
    S([(17, 28), (25, 28), (25, 30), (17, 30)], DK, 10)                       # Raketenhalter
    S([(25, 28), (28, 29), (25, 30)], OR, 11)                                 # Raketenspitze
    img, a = finish(img, ow)
    D, M, L, Wt = HPAL[1], HPAL[3], HPAL[5], HPAL[14]
    # Kuehlrippen am Triebwerk
    for x in (7, 9, 11, 13):
        for y in range(18, 25): img[y, x] = D if y % 2 == 0 else M
    # Plattenfugen am Rumpf
    for x in (20, 27, 34):
        for y in range(17, 22):
            if ow[y, x] == 6: img[y, x] = HPAL[3]
    img[18, 15:19] = D; img[19, 15:19] = M                                    # Lufteinlass
    # Nieten
    for x in (18, 24, 30, 37):
        if ow[19, x] == 6: img[19, x] = HPAL[4]
    # Kanzelrahmen und Glanz
    img[13, 23:26] = Wt; img[14, 22] = Wt
    img[13:17, 28] = HPAL[2]
    # Sensorspitze und Positionslicht
    img[21, 46] = HPAL[9]; img[20, 45] = Wt
    img[15, 9] = HPAL[12]; img[14, 9] = Wt
    # Antenne
    img[10:13, 25] = HPAL[3]; img[9, 25] = HPAL[9]; a[9:13, 25] = True
    # orangefarbene Markierung auf dem Fluegel
    img[24, 19:22] = HPAL[8]; img[25, 18:21] = HPAL[8]
    # Kennnummer-Andeutung
    img[20, 39] = D; img[20, 41] = D
    return img, a


# ---------------------------------------------------------------- Einbau (0.69)
# Echte Heldenpalette (mock.HERO); in Fluglevels werden 13/14 durch Blau ersetzt (Kanzel, Schuesse).
import mock as _mock
REAL = [tuple(int(v) for v in c) for c in _mock.HERO]
FLYPAL = list(REAL)
FLYPAL[11] = (34, 40, 62)
FLYPAL[12] = (70, 150, 255)
FLYPAL[13] = (170, 228, 255)
FLYPAL[14] = (244, 250, 255)


def _remap_to_fly(img, a):
    """Entwurfsfarben (glider4.HPAL) -> Indizes der Flugpalette (1..15)."""
    m = {}
    for i, c in enumerate(HPAL):
        m[c] = i + 1
    # Orange-Rampe des Entwurfs auf die echte Orange-Rampe legen
    fix = {HPAL[6]: 7, HPAL[7]: 7, HPAL[8]: 8, HPAL[9]: 9}
    out = np.zeros(img.shape[:2], np.uint8)
    for y, x in zip(*np.where(a)):
        c = tuple(int(v) for v in img[y, x])
        out[y, x] = fix.get(c, m.get(c, 1))
    return out


def _tilt(ix, d):
    """Neigung ohne Drehung: Spalten stufenweise verschieben (d=-1 Nase hoch, +1 Nase runter)."""
    out = np.zeros_like(ix)
    for x in range(ix.shape[1]):
        s = 0
        if x < 14: s = -d
        elif x >= 34: s = d
        if x >= 42: s = 2 * d
        out[:, x] = np.roll(ix[:, x], s)
    return out


def glider(f=0):
    img, a = design_a2()
    img = img.copy(); img[28, 25:28] = HPAL[8]; img[29, 26:28] = HPAL[9]; img[29, 25] = HPAL[7]   # Raketenspitze heller
    ix = _remap_to_fly(img, a)
    f %= 4
    if f == 1:                      # Duesenglut flackert
        ix[ix == 9] = 8
    if f == 2: ix = _tilt(ix, -1)
    if f == 3: ix = _tilt(ix, 1)
    return ix
