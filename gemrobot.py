"""0.132: Endboss - der Riesenroboter aus dem Intro (soleil0815: "der grosse Endboss ist der Roboter aus dem Intro"),
aus soleil0815s Blaettern g132_endboss_rumpf.jpg (Rumpf mit Raketenwerfern), g132_endboss_arm.jpg (Arm: Ruhe, Ausholen,
Faust, Greifen, zerstoert), g132_endboss_werfer.jpg (Werfer, Geschosse, Explosion).

Rumpf 112 x 144 (Inhalt 96 breit, 8 Pixel leerer Rand je Seite - er wird ohne Maske gezeichnet), Bilder:
  0 Ruhe (Kern gedimmt)  1 Kern offen (leuchtet)  3 beschaedigt  4 schwer beschaedigt (Rauch)
Arm 48 x 96 (links; rechts gespiegelt): 0 Ruhe, 1 Ausholen, 2 Faust, 3 Greifen, 4 zerstoert.
"""
import numpy as np
import pixconv
from PIL import Image
from scipy import ndimage
import sprites2
import gemcore
from gemworld import _img

RU = "g132_endboss_rumpf.jpg"
AR = "g132_endboss_arm.jpg"
TORSO = [(27, 78, 324, 530), (644, 78, 941, 530), (952, 78, 1247, 530), (1260, 64, 1557, 545)]
ARMS = [(41, 79, 300, 637), (328, 78, 620, 423), (686, 79, 934, 609), (958, 79, 1257, 586), (1317, 79, 1561, 629)]
ROBI = (1, 2, 3, 4, 9, 10, 11, 12, 15, 7, 8, 13, 14)
TW, TH = 112, 144
AW, AH = 48, 92
BOSS7_MOUTH = (56, 74)        # Kern (Schwachpunkt) im Rumpfbild
BOSS7_GUN2 = (20, 14)         # linker Raketenwerfer
_c = {}


def _mask(c):
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    mag = (r > 150) & (b > 140) & (g < 110) & (np.abs(r - b) < 90)
    m = ~mag
    m = ndimage.binary_opening(m, np.ones((3, 3)))
    lab, n = ndimage.label(m)
    if n > 1:
        sz = ndimage.sum(m, lab, range(1, n + 1))
        m = np.isin(lab, [i + 1 for i, v in enumerate(sz) if v > sz.max() * 0.02])
    return m


def _fit(f, box, W, H, gain=1.15, pal=None):
    a = _img(f).astype(float)
    x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1]
    m = _mask(c)
    ys, xs = np.nonzero(m)
    c = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
    c = c[idx[0], idx[1]]
    h0, w0 = m.shape
    s = min(W / w0, H / h0)
    w2, h2 = max(1, round(w0 * s)), max(1, round(h0 * s))
    rgb = pixconv.resize(Image.fromarray(np.clip(c * gain, 0, 255).astype(np.uint8)), (w2, h2)).astype(float)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w2, h2), Image.BOX)) > 110
    ix = gemcore.to_idx(rgb, ROBI); ix[~al] = 0
    edge = al & ~ndimage.binary_erosion(al, np.ones((3, 3)), border_value=0)
    ix[edge] = 1
    return ix, w2, h2


def torso(f):
    """f: 0 Ruhe, 1 Kern offen, 3 beschaedigt, 4 schwer beschaedigt -> 144 x 112 (Hoehe x Breite)."""
    def mk():
        k = {0: 0, 1: 1, 3: 2, 4: 3}[f]
        ix, w2, h2 = _fit(RU, TORSO[k], 96, TH)
        if f == 0:                                   # Ruhe: Kern gedimmt (das Blatt zeigt ihn schon hell)
            ix = ix.copy()
            ix[ix == 12] = 15
        t = np.zeros((TH, TW), int)
        ox = (TW - w2) // 2
        t[TH - h2:, ox:ox + w2] = ix
        return t
    if ("t", f) not in _c:
        _c[("t", f)] = mk()
    return _c[("t", f)]


def arm(k):
    """Arm k (0 Ruhe, 1 Ausholen, 2 Faust, 3 Greifen, 4 zerstoert) - 96 hoch, 48 breit, oben am Schultergelenk."""
    if ("a", k) not in _c:
        ix, w2, h2 = _fit(AR, ARMS[k], AW, AH)
        t = np.zeros((AH, AW), int)
        ox = (AW - w2) // 2
        t[:h2, ox:ox + w2] = ix
        _c[("a", k)] = t
    return _c[("a", k)]
