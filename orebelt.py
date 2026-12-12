"""0.124 (soleil0815: "Ore Belt gefaellt mir vom Spielen her - jetzt noch die Grafik und ein anstaendiger Boss"):
Grafik fuer Stage 5 "Ore Belt" aus soleil0815s Gemini-Blaettern.

  gfxsrc/orebelt_fels.jpg         Asteroidenfels mit tuerkisen und goldenen Erzadern (Fuellung, Ober-/Unterkante)
  gfxsrc/orebelt_deko.jpg         Bergbau-Traeger (Stahltuerme), Foerderband, Lampe, Bohrkopf, Erzbrocken
  gfxsrc/orebelt_hintergrund.jpg  Ringplanet, Asteroidenband, Nebel, ferne Bergbaustation
  gfxsrc/boss5_erzfresser.jpg     Endgegner "Erzfresser": Maul zu, Maul offen (Kern), beschaedigt; Zugstrahl; Brocken

Alle Kacheln als Farbnummern der Levelpalette (PAL = angezeigte Farben, 15 Eintraege, 0..255).
"""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import pixconv
from gemworld import periodic_x, periodic_xy

G = "gfxsrc/"
_C = {}

# Levelfarben (gen.py LEVELS n=5): 2-6 Felsrampe, 7/8 Erzader tuerkis, 14 Gold (orange) - aus soleil0815s Fels gemessen
FGPAL5 = {2: (34, 29, 28), 3: (56, 47, 43), 4: (80, 68, 61), 5: (110, 94, 81), 6: (150, 132, 108),
          7: (28, 92, 84), 8: (96, 196, 170)}
ROCKI = (1, 2, 3, 4, 5, 6, 7, 8, 14)
STEELI = (1, 9, 10, 11, 12, 14)


def _img(f):
    if f not in _C:
        _C[f] = np.asarray(Image.open(G + f).convert("RGB")).astype(float)
    return _C[f]


def _mag(a):
    return (a[..., 0] > 170) & (a[..., 2] > 170) & (a[..., 1] < 110)


def _clean(ix, keep0=True):
    """Einzelpixel weg (Kruemel): ein Pixel, das keinen gleichfarbigen Nachbarn hat, nimmt die haeufigste Nachbarfarbe."""
    H, W = ix.shape
    out = ix.copy()
    for y in range(H):
        for x in range(W):
            if keep0 and ix[y, x] == 0:
                continue
            nb = [ix[(y + dy) % H, (x + dx) % W] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
            if ix[y, x] not in nb:
                v, c = np.unique(nb, return_counts=True)
                out[y, x] = v[c.argmax()]
    return out


def _q(rgb, pal, allowed):
    return pixconv.to_idx_clean(np.clip(rgb, 0, 255), allowed, np.asarray(pal, float))


def fill(pal):
    """Fuellung 64 x 64, nahtlos: eine Periode aus soleil0815s Fuellblock (ohne die dunkle Fuge, an der Gemini die vier
    Kopien zusammengesetzt hat), auf Spielgroesse, ueber dunkle Fugen nahtlos geschnitten."""
    a = _img("orebelt_fels.jpg")[178:346, 182:354]
    s = 76 / a.shape[0]
    rgb = pixconv.shrink(a, round(a.shape[1] * s), 76)
    rgb = periodic_xy(rgb, 64, 10)
    return _clean(_q(rgb, pal, ROCKI))


def rim(pal, top=True):
    """Ober-/Unterkante 64 breit, 8 hoch: gerundete Felslippe aus soleil0815s Kantenband (oben hell, unten Schatten)."""
    a = _img("orebelt_fels.jpg")
    band = a[12:88, 548:1448] if top else a[196:268, 548:1448]
    m = ~_mag(band)
    rows = np.where(m.mean(1) > 0.9)[0]
    band = band[rows.min():rows.min() + 34] if top else band[max(0, rows.max() - 34):rows.max() + 1]
    s = 14 / band.shape[0]
    rgb = pixconv.shrink(band, round(band.shape[1] * s), 14)
    while rgb.shape[1] < 64 + 12:
        rgb = np.concatenate([rgb, rgb], 1)
    rgb = periodic_x(rgb, 64, 10)
    ix = _q(rgb, pal, ROCKI)
    return _clean(ix[:8] if top else ix[-8:])


def metal(pal):
    """Stahlturm 32 x 32 aus soleil0815s senkrechtem Traeger: Fachwerk vor dunkler Stahlplatte (Turm bleibt fest)."""
    a = _img("orebelt_deko.jpg")
    g = a[10:555, 745:897]
    m = ~_mag(g)
    back = np.array([34, 36, 44.])
    g = np.where(m[..., None], g, back)
    p = 152                                            # eine Fachwerk-Periode (senkrecht)
    seg = g[60:60 + p]
    rgb = pixconv.shrink(seg, 32, 32)
    rgb = periodic_xy(np.concatenate([np.concatenate([rgb, rgb], 0), np.concatenate([rgb, rgb], 0)], 1), 32, 6)
    return _clean(_q(rgb, pal, STEELI))


def girder(pal):
    """waagrechter Traeger 64 x 16 (Laufsteg im Ore Belt)."""
    a = _img("orebelt_deko.jpg")
    g = a[8:168, 0:672]
    m = ~_mag(g)
    s = 16 / g.shape[0]
    rgb = pixconv.shrink(np.where(m[..., None], g, 0), round(g.shape[1] * s), 16)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((rgb.shape[1], 16), Image.BOX)) > 128
    rgb = periodic_x(np.concatenate([rgb, rgb], 1), 64, 8)
    al = periodic_x(np.concatenate([al[..., None].astype(float)] * 2, 1), 64, 8)[..., 0] > 0.5
    ix = _q(rgb, pal, STEELI)
    ix[~al] = 0
    return _clean(ix)


def background(W, H):
    """Hintergrund: soleil0815s Bild auf volle Hoehe des sichtbaren Bandes, nahtlos W breit (RGB 0..1, Maske)."""
    a = _img("orebelt_hintergrund.jpg")
    h = min(H, 300)
    s = h / a.shape[0]
    big = pixconv.shrink(a, round(a.shape[1] * s), h)
    while big.shape[1] < W + 40:
        big = np.concatenate([big, big], 1)
    big = periodic_x(big, W, 40)
    out = np.zeros((H, W, 3)); mk = np.zeros((H, W), bool)
    y0 = (H - h) // 2
    g = big.mean(2, keepdims=True)
    out[y0:y0 + h] = g + (big - g) * 1.35              # kraeftiger: der Hintergrund hat nur 15 Farben, sonst wird er grau
    mk[y0:y0 + h] = True                               # ober- und unterhalb: Copper-Himmel in der Randfarbe des Bildes
    return np.clip(out, 0, 255) / 255.0, mk


# feste Hintergrundfarben (Ringplanet orange/tuerkis, Asteroiden) - sonst nimmt der Median-Schnitt nur Nebelblau
BGFIXED = [(122, 69, 53), (170, 110, 80), (55, 103, 107), (95, 155, 155)]


# ---------------------------------------------------------------- Endgegner "Erzfresser"
BOSSBOX = [(0, 20, 455, 320), (468, 20, 925, 320), (928, 20, 1376, 320)]
BOSS_ALLOW = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15)


def erzfresser(f, pal, W=128, H=96):
    """Bild 0 Maul zu, 1 Maul offen (Kern), 2 beschaedigt - auf W x H, Maul links, alle Bilder gleich gross und gleich
    ausgerichtet (gemeinsamer Massstab aus Bild 0)."""
    a = _img("boss5_erzfresser.jpg")
    def cut(k):
        x0, y0, x1, y1 = BOSSBOX[k]
        c = a[y0:y1, x0:x1]
        m = ~_mag(c) & ~((c[..., 0] > c[..., 1] + 60) & (c[..., 2] > c[..., 1] + 60))
        m = nd.binary_opening(m, np.ones((3, 3)))
        lab, n = nd.label(m)
        if n > 1:                                      # nur der Koerper, keine Funken/Splitter daneben
            sz = nd.sum(m, lab, range(1, n + 1))
            m = lab == (1 + int(np.argmax(sz)))
            m = nd.binary_fill_holes(m)
        return c, m
    c0, m0 = cut(0)
    ys, xs = np.nonzero(m0)
    s = min((W - 2) / (xs.max() - xs.min() + 1), (H - 2) / (ys.max() - ys.min() + 1))
    c, m = cut(f)
    ys, xs = np.nonzero(m)
    # gemeinsame Ausrichtung: rechte Kante (Raupen/Bohrer) und Unterkante wie in Bild 0
    y1, x1 = ys.max() + 1, xs.max() + 1
    hh, ww = round((H - 2) / s), round((W - 2) / s)
    y0, x0 = max(0, y1 - hh), max(0, x1 - ww)
    c = c[y0:y1, x0:x1]; m = m[y0:y1, x0:x1]
    ii = nd.distance_transform_edt(~m, return_distances=False, return_indices=True)
    rgb = pixconv.shrink(c[ii[0], ii[1]], W - 2, H - 2)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W - 2, H - 2), Image.BOX)) > 110
    ix = _q(rgb * 1.08, pal, BOSS_ALLOW)
    ix[~al] = 0
    ix = _clean(ix)
    edge = al & ~nd.binary_erosion(al, np.ones((3, 3)), border_value=0)
    ix[edge] = 1
    out = np.zeros((H, W), int)
    out[1:H - 1, 1:W - 1] = ix
    return out


def chunk(k, pal, S=32):
    """Erzbrocken (Geschosse des Erzfressers) 0 klein, 1 mittel, 2 gross -> S x S."""
    a = _img("boss5_erzfresser.jpg")
    box = [(830, 530, 905, 600), (975, 495, 1110, 630), (1150, 470, 1340, 665)][k]
    c = a[box[1]:box[3], box[0]:box[2]]
    m = nd.binary_fill_holes(nd.binary_opening(~_mag(c), np.ones((3, 3))))
    ys, xs = np.nonzero(m)
    c = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    sz = (10, 18, 28)[k]
    s = sz / max(m.shape)
    w, h = max(2, round(m.shape[1] * s)), max(2, round(m.shape[0] * s))
    ii = nd.distance_transform_edt(~m, return_distances=False, return_indices=True)
    rgb = pixconv.shrink(c[ii[0], ii[1]], w, h)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w, h), Image.BOX)) > 110
    ix = _q(rgb * 1.1, pal, ROCKI); ix[~al] = 0
    edge = al & ~nd.binary_erosion(al, np.ones((3, 3)), border_value=0)
    ix[edge] = 1
    out = np.zeros((S, S), int)
    out[(S - h) // 2:(S - h) // 2 + h, (S - w) // 2:(S - w) // 2 + w] = ix
    return out


BOSS5_MOUTH = (30, 58)        # Kern im offenen Maul (Rahmen 128 x 112, 8 Zeilen Rand oben)
BOSS5_GUN2 = (64, 20)         # Ruecken (zweite Waffe)


def pal5():
    import sprites2
    p = np.array(sprites2.FGPAL, float)
    for k, c in FGPAL5.items():
        p[k - 1] = c
    return p


# ---------------------------------------------------------------- Gegner (0.125, gfxsrc/orebelt_gegner.jpg)
# soleil0815: "keine Fliegen im Weltall" - Bergbaudrohne, Stachelmine, Erzkrabbler, Erzfrachter aus seinem Blatt
ENEMYBOX = {
    "drone": [(97, 47, 214, 147), (466, 47, 590, 167), (828, 47, 945, 147), (1181, 47, 1313, 175)],
    "mine": [(85, 205, 270, 355), (465, 207, 619, 355), (824, 210, 979, 355), (1183, 210, 1338, 355)],
    "crab": [(65, 404, 289, 535), (442, 404, 644, 533), (807, 404, 1009, 535), (1168, 404, 1364, 533)],
    "hauler": [(56, 579, 303, 707), (405, 579, 675, 710)],
}
ENEMYFIT = {"drone": (28, 23), "mine": (24, 23), "crab": (32, 21), "hauler": (32, 20)}
ENEMYALLOW = {"drone": (1, 7, 8, 9, 10, 11, 12, 14, 15), "mine": (1, 7, 8, 9, 10, 11, 15),
              "crab": (1, 7, 8, 9, 10, 11, 12, 15), "hauler": (1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 14, 15)}


def _ecut(kind, k):
    a = _img("orebelt_gegner.jpg")
    x0, y0, x1, y1 = ENEMYBOX[kind][k]
    c = a[y0:y1, x0:x1]
    m = nd.binary_opening(~_mag(c), np.ones((3, 3)))
    lab, n = nd.label(m)
    if n > 1:                                   # Beschriftungsreste und Kruemel weg: nur grosse Teile
        sz = nd.sum(m, lab, range(1, n + 1))
        m = np.isin(lab, [i + 1 for i in range(n) if sz[i] > 0.04 * sz.max()])
    m = nd.binary_fill_holes(m)
    ys, xs = np.nonzero(m)
    return c[ys.min():ys.max() + 1, xs.min():xs.max() + 1], m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def hauler(f):
    """0.125 Erzfrachter, 32 x 20, Bug rechts (wie im Blatt). Auf 32 Pixel verkleinert wurde soleil0815s Frachter zum
    braunen Klumpen (Fenster und Ladung verschwanden) - darum nach seinem Blatt Pixel fuer Pixel gesetzt:
    Duesen, Maschinenblock, Khaki-Rahmen, Fenster mit Erz, Buegel am Bug; Bild 1 mit Duesenfeuer."""
    W,H=32,20; a=np.zeros((H,W),int); o=4   # Schiff ab x=o (vorn rechts), Platz fuer Flammen links
    def r(x0,y0,x1,y1,c): a[y0:y1,x0+o:x1+o]=c
    # Duesen
    r(0,4,5,8,10); r(0,12,5,16,10); r(1,4,5,5,11); r(1,12,5,13,11); r(0,7,5,8,9); r(0,15,5,16,9)
    # Maschinenblock
    r(4,2,9,18,10); r(4,2,9,3,11); r(6,5,8,8,9); r(6,11,8,14,9); r(4,9,9,10,9)
    # Ladeteil: Rahmen khaki, Fenster mit Erz
    r(9,3,25,17,5); r(9,3,25,5,6); r(9,15,25,17,4)
    r(11,6,23,14,9); r(11,6,23,7,1)
    for (cx,cy,rx,ry) in ((14,11.5,2.6,2),(18.5,11,3,2.4),(21.5,12,1.6,1.4)):
        yy,xx=np.mgrid[0:H,0:W]
        e=((xx-(cx+o))/rx)**2+((yy-cy)/ry)**2<=1
        e&=(yy<14)&(yy>=7)
        a[e]=4; a[e&(yy<cy-0.6)]=5; a[e&(yy<cy-1.4)&(xx<cx+o)]=6
    r(16,6,17,14,5)                          # Strebe im Fenster
    # Bug (Buegel)
    r(25,4,28,16,6); r(28,5,30,7,5); r(28,13,30,15,5); r(29,7,30,13,4)
    if f:
        for y0 in (5,13):                      # Duesenfeuer
            a[y0:y0+2,o-4:o]=14; a[y0:y0+2,o-2:o]=12; a[y0,o-4]=0; a[y0+1,o-4]=0
            a[y0-1:y0+3,o-1]=np.where(a[y0-1:y0+3,o-1]==0,14,a[y0-1:y0+3,o-1])
    al=a>0; edge=al&~nd.binary_erosion(al,np.ones((3,3)),border_value=0)
    a[edge&(a!=14)&(a!=12)]=1
    return a


def enemy(kind, k, pal, W=32, H=24):
    """Gegnerbild kind (drone, mine, crab, hauler), Bild k -> H x W Farbnummern; alle Bilder einer Art im gleichen
    Massstab. Drohne und Frachter schauen im Blatt nach rechts - sie fliegen nach links, darum gespiegelt."""
    if kind == "hauler":
        out = np.zeros((H, W), int)
        out[2:22] = hauler(k)
        return out[:, ::-1]
    fw, fh = ENEMYFIT[kind]
    cuts = [_ecut(kind, i) for i in range(len(ENEMYBOX[kind]))]
    s = min(min(fw / c.shape[1], fh / c.shape[0]) for c, _ in cuts)
    c, m = cuts[k]
    w, h = max(2, round(c.shape[1] * s)), max(2, round(c.shape[0] * s))
    ii = nd.distance_transform_edt(~m, return_distances=False, return_indices=True)
    rgb = pixconv.shrink(c[ii[0], ii[1]], w, h)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w, h), Image.BOX)) > 110
    ix = _q(rgb * (1.25 if kind == "hauler" else 1.1), pal, ENEMYALLOW[kind])
    ix[~al] = 0
    if kind != "hauler":                        # der Frachter ist klein - seine Ladung (Erz im Fenster) bleibt
        ix = _clean(ix)
    edge = al & ~nd.binary_erosion(al, np.ones((3, 3)), border_value=0)
    ix[edge] = 1
    out = np.zeros((H, W), int)
    if kind in ("drone", "hauler"):             # oben und am Bug (rechts im Blatt) ausrichten - Flammen haengen dran
        y_, x_ = (H - fh) // 2, W - 2 - w if kind == "drone" else W - w
    elif kind == "crab":                        # auf dem Boden stehen
        y_, x_ = H - h, (W - w) // 2
    else:
        y_, x_ = (H - h) // 2, (W - w) // 2
    out[y_:y_ + h, max(0, x_):max(0, x_) + w] = ix[:, :W - max(0, x_)]
    if kind in ("drone", "hauler"):
        out = out[:, ::-1]
    return out
