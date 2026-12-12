"""0.128: soleil0815s Gemini-Blaetter (November 2026) fuer Geschosse, Muendungsfeuer, Funken, Explosionen und den
Ladeschuss im Flug. Jedes Teil wird ganz freigestellt und mit Rand in die Spielgroesse eingepasst - nichts wird
abgeschnitten (soleil0815: "der Schuss ist nur halb zu sehen", "der Funke an der Waffe ist abgeschnitten").

Blaetter in gfxsrc/: g128_laufgeschosse.jpg, g128_fluggeschosse.jpg, g128_ladeschuss.jpg, g128_explosionen.jpg,
g128_explosion_gross.jpg, g128_bosseffekte.jpg, g128_bosseffekte2.jpg.
Rueckgabe: Indexbilder (Bob-Palette 1..15, 0 = durchsichtig) bzw. Sprite-Formen (1..3).
"""
import numpy as np
from PIL import Image
from scipy import ndimage

import pixconv
import gemsprites as G

SRC = "gfxsrc/"
_C = {}


def _img(f):
    if f not in _C:
        _C[f] = np.asarray(Image.open(SRC + f).convert("RGB")).astype(int)
    return _C[f]


def _mask(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mag = (r > 150) & (b > 120) & (g < 120) & (abs(r - b) < 95)
    frame = (r < 150) & (r - g > 30) & (b - g > 30) & (r > 35)      # duenne Rahmen (dunkles Lila), nicht grauer Rauch
    return ~mag & ~frame


def _fit(c, m, W, H, margin, thr, flip, allowed=None):
    if flip:
        c = c[:, ::-1]; m = m[:, ::-1]
    ys, xs = np.nonzero(m)
    if len(ys) == 0:
        return np.zeros((H, W), int)
    c = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    bh, bw = m.shape
    s = min((W - 2 * margin) / bw, (H - 2 * margin) / bh)
    w2, h2 = max(1, int(round(bw * s))), max(1, int(round(bh * s)))
    cc = c.astype(float).copy()
    cc[~m] = cc[m].mean(0) * 0.6                           # Rand nicht ins Magenta mischen
    rgb = pixconv.resize(Image.fromarray(np.clip(cc, 0, 255).astype(np.uint8)), (w2, h2)).astype(float)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w2, h2), Image.BOX)).astype(float)
    ix = G.to_idx(np.clip(rgb * 1.08, 0, 255), list(allowed or range(1, 16))).astype(int)
    ix[al <= thr] = 0
    out = np.zeros((H, W), int)
    y0, x0 = (H - h2) // 2, (W - w2) // 2
    out[y0:y0 + h2, x0:x0 + w2] = ix
    return out


def cell(sheet, box, W, H, margin=1, thr=70, flip=False, allowed=None):
    """Teil im Rechteck box (x0, y0, x1, y1) des Blatts -> W x H, ganz sichtbar, mittig."""
    a = _img(sheet)
    x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1]
    m = _mask(c)
    lab, n = ndimage.label(ndimage.binary_dilation(m, np.ones((3, 3))))
    if n > 1 and thr >= 50:                                 # nur das groesste Stueck (keine Nachbarteile am Rand)
        sizes = ndimage.sum(m, lab, range(1, n + 1))
        keep = np.isin(lab, [i + 1 for i, s_ in enumerate(sizes) if s_ >= 0.12 * sizes.max()])
        m = m & keep
    return _fit(c, m, W, H, margin, thr, flip, allowed)


WARM = (1, 2, 3, 4, 5, 6, 12, 14)          # Feuer: Weiss, Gold, Orange, Braun (kein Pink, kein Cyan)
SMOKE = WARM + (9, 10, 11)
LG = "g128_laufgeschosse.jpg"
FG = "g128_fluggeschosse.jpg"
LS = "g128_ladeschuss.jpg"
EX = "g128_explosionen.jpg"
EG = "g128_explosion_gross.jpg"
BE = "g128_bosseffekte.jpg"
BE2 = "g128_bosseffekte2.jpg"


# ------------------------------------------------------------- Gegnerschuesse (16 x 10, je 2 Bilder)
def enemy_orb(f):                       # FIRE: runde orange Plasmakugel (gilt fuer beide Richtungen)
    return cell(LG, ((533, 194, 613, 263), (277, 325, 385, 429))[f], 16, 10, allowed=WARM)


def enemy_fireball(f):                  # FIREB: Feuerball mit Schweif; Bild zeigt nach rechts (_L), gespiegelt nach links
    return cell(LG, (522, 326, 690, 428), 16, 10, allowed=WARM)


def enemy_needle(f):                    # FIREC: rote Nadel, nach links
    return cell(LG, ((25, 240, 142, 256), (981, 240, 1107, 256))[f], 16, 10, margin=0, thr=40)


def enemy_ring(f):                      # FIRED: weisser Energiering
    return cell(LG, ((989, 275, 1033, 316), (1174, 270, 1227, 322))[f], 16, 10, margin=0)


def _flicker(ix):
    """zweites Bild: hellste Toene einen Schritt heller/dunkler (Flackern ohne zweite Vorlage)"""
    out = ix.copy()
    out[ix == 12] = 15
    out[ix == 15] = 12
    return out


# ------------------------------------------------------------- Muendungsfeuer, Funken
def muzzle(f):                          # MUZ 32 x 16: Bild 0 grosser Stern (ohne Laufstueck), Bild 1 kleiner Blitz.
    if f == 1:                          # zeigt nach links (_L); gespiegelt (_R) fuer Blick nach rechts
        return cell(LG, (994, 358, 1042, 392), 32, 16, margin=1, allowed=WARM, flip=True)
    return cell(LG, (1530, 324, 1673, 429), 32, 16, margin=0, allowed=WARM, flip=True)


SPARKS = [(5, 432, 100, 486), (528, 432, 672, 492), (1138, 432, 1262, 492)]


def spark(f):                           # SPARK 16 x 12 (0.128): soleil0815s Muendungsstern klein (12, dann 8 Pixel),
    if f < 2:                           # zuletzt sein Funkenbuschel - die duennen Funkenstriche allein wurden bei
        W = (12, 8)[f]                  # 16 x 12 nur noch ein paar lose Punkte
        a = cell(LG, (1528, 322, 1640, 428), W, W, margin=0, thr=60, allowed=WARM)
        o = np.zeros((12, 16), int)
        o[(12 - W) // 2:(12 - W) // 2 + W, (16 - W) // 2:(16 - W) // 2 + W] = a
        return o
    x0, y0, x1, y1 = SPARKS[2]
    c = _img(LG)[y0:y1, x0:x1].astype(float)
    m = _mask(c)
    for _ in range(2):                  # Striche verdicken (hellster Nachbar), sonst bleibt nichts uebrig
        for ch in range(3):
            v = np.where(m, c[..., ch], 0)
            c[..., ch] = np.where(m, c[..., ch], ndimage.maximum_filter(v, 3))
        m = ndimage.binary_dilation(m, np.ones((3, 3)))
    return _fit(c.astype(np.uint8), m, 16, 12, 0, 90, False, WARM)


# ------------------------------------------------------------- Explosionen
EXG = [(8, 6, 312, 304), (340, 6, 642, 304), (670, 6, 958, 304), (982, 6, 1270, 304), (1297, 6, 1610, 304),
       (1624, 6, 1928, 304), (1954, 6, 2258, 304), (2284, 6, 2570, 304)]
EXS = [(6, 6, 186, 170), (206, 6, 388, 170), (409, 6, 590, 170), (611, 6, 791, 170), (812, 6, 994, 170),
       (1015, 6, 1194, 170)]


def expl(f):                            # EXPL 32 x 32: Blitz, Feuerball, Aufplatzen, Rauch
    return cell(EG, EXG[(0, 1, 3, 5)[f]], 32, 32, margin=1, thr=60, allowed=SMOKE)


def expls(f):                           # EXPLS 16 x 16: kleine Explosion
    return cell(EX, EXS[(0, 3, 4, 5)[f]], 16, 16, margin=0, thr=60, allowed=SMOKE)


# ------------------------------------------------------------- Ladeschuss im Flug (3 Groessen, Spitze nach rechts)
def charge_ball(f):                     # 16 x 16, 2 Bilder: kleiner Wirbel
    return cell(LS, ((276, 105, 400, 200), (714, 100, 846, 204))[f], 16, 16, margin=0, flip=True, allowed=WARM)


def charge_mid(f):                      # 32 x 16, 2 Bilder
    return cell(LS, ((8, 356, 214, 442), (455, 356, 662, 442))[f], 32, 16, margin=0, flip=True, allowed=WARM)


def charge_big(f):                      # 64 x 16, 3 Bilder: der lange Wirbelstrahl
    return cell(LS, ((4, 592, 892, 724), (4, 746, 892, 896), (4, 994, 892, 1160))[f], 64, 16, margin=0, flip=True, allowed=WARM)


# ------------------------------------------------------------- Heldengeschosse (Sprites 16 x 5, Toene 1..3)
def _sprite(sheet, box, W, H=5, flip=False):
    a = _img(sheet)
    x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1]; m = _mask(c)
    if flip:
        c = c[:, ::-1]; m = m[:, ::-1]
    ys, xs = np.nonzero(m)
    c = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    rgb = pixconv.resize(Image.fromarray(c.astype(np.uint8)), (W, H)).astype(float)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BOX)) > 80
    lum = rgb.mean(-1)
    ix = np.where(lum > 205, 3, np.where(lum > 125, 2, 1)); ix[~al] = 0
    t = np.zeros((H, 16), int); t[:, (16 - W) // 2:(16 - W) // 2 + W] = ix
    return t


def hero_bolt():                        # Gewehrbolzen: heller Kopf rechts, Schweif
    return _sprite(LG, (14, 8, 149, 37), 13)


def fly_bolt():                         # Gleiter: Plasmapfeil (Blatt zeigt nach links -> spiegeln)
    return _sprite(FG, (16, 4, 149, 63), 12, flip=True)


def fly_bob(f=0):                       # 0.130: Gleiterschuss als Bob (16 x 5) - wenn mehrere auf einer Hoehe fliegen,
    t = fly_bolt()                      # passt nur einer ins Sprite; die anderen zeichnet der Blitter (gleiche Form)
    return np.choose(t, (0, 4, 14, 12)).astype(int)       # dunkel, Orange, weisser Kern wie im Sprite


def hero_missile():                     # Rakete (Spitze rechts)
    return _sprite(FG, (4, 282, 139, 334), 15)


# ------------------------------------------------------------- Bosseffekte
def molten(f):                          # FIREE 16 x 10: Schmelzklumpen des Kolosses (gross / klein)
    return cell(BE, ((20, 92, 135, 195), (208, 119, 281, 194))[f], 16, 10, allowed=WARM)


def red_bolt(f):                        # Leviathan-Geschuetz (16 x 10): rote Plasmakugel mit Schweif, fliegt nach links
    return cell(BE2, (306, 380, 596, 520), 16, 10, flip=True, allowed=WARM + (13,))


