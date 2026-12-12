"""0.140: soleil0815s Gemini-Blaetter vom 05.12.2026 (gfxsrc/g140_*.jpg) - Todesexplosion, Splitter, Boss-Geschosse,
kleine Effekte. Zuschnitt wie fx128.cell (ganz freigestellt, mittig, nichts abgeschnitten)."""
import numpy as np
import fx128

EXP = "g140_explosion.jpg"
EFF = "g140_effekte.jpg"
BG1 = "g140_bossgeschosse1.jpg"
BG2 = "g140_bossgeschosse2.jpg"

# Rechtecke der Teile (aus sheetcut.parts, Beschriftungen weggelassen)
DEATH = [(20, 74, 135, 190), (168, 76, 282, 189), (310, 72, 435, 193), (453, 64, 588, 200), (604, 66, 733, 199),
         (753, 66, 885, 199)]
ROCK = [(31, 1019, 124, 1133), (178, 1019, 277, 1133), (324, 1019, 423, 1133), (473, 1026, 572, 1129)]
SHIP = [(16, 548, 138, 667), (167, 551, 287, 663), (313, 548, 437, 664), (459, 554, 586, 657)]
METAL = [(126, 1114, 202, 1189), (235, 1114, 309, 1189), (344, 1114, 418, 1189)]


def expl(f):
    """EXPL 32 x 32 (0.140, soleil0815: "Todesexplosion eckig"): runder Feuerball aus soleil0815s Blatt - Blitz, Feuerball,
    aufgeblaeht, Rauch (gleiches Tempo wie bisher: 4 Bilder)"""
    return fx128.cell(EXP, DEATH[(0, 2, 3, 5)[f]], 32, 32, margin=0, thr=60, allowed=fx128.SMOKE)


def debris(f):
    """DEBRIS 16 x 12: 0 Felssplitter, 1 Metallsplitter (gluehende Kanten) - soleil0815s Blatt statt Vielecke"""
    if f == 0:
        return fx128.cell(EXP, ROCK[1], 16, 12, margin=1, thr=60)
    return fx128.cell(EXP, SHIP[1], 16, 12, margin=1, thr=60)   # Wrackteil (das Effektblatt hat schwarzen Grund)


# ------------------------------------------------------------- Boss- und Zwischenboss-Geschosse (16 x 10)
# 0.140 (soleil0815: "jeder Boss eigene Waffen statt gleicher Kugeln"): Teile der Blaetter 1/2, je Geschoss die Bilder;
# gerichtet = zeigt nach rechts (fuer Fluege nach links gespiegelt)
PROJ = {
    "acid": (BG1, [(51, 52, 178, 139), (492, 52, 624, 133)], True),
    "needle": (BG1, [(40, 190, 190, 250), (265, 190, 410, 250)], True),
    "spore": (BG1, [(57, 301, 170, 413), (499, 300, 612, 413)], False),
    "lava": (BG1, [(58, 646, 170, 757), (503, 646, 615, 757)], False),
    "flame": (BG1, [(17, 804, 219, 910), (457, 804, 660, 910)], False),
    "orb": (BG1, [(58, 958, 171, 1066), (502, 958, 615, 1066)], False),
    "torpedo": (BG1, [(97, 1123, 222, 1179), (311, 1123, 437, 1179)], True),
    "rock": (BG2, [(17, 46, 127, 158), (320, 46, 428, 161)], False),
    "disc": (BG2, [(14, 208, 130, 321), (315, 208, 431, 321)], False),
    "tendril": (BG2, [(21, 380, 140, 464), (290, 380, 410, 464)], False),
    "spark": (BG2, [(296, 528, 370, 572), (437, 528, 508, 572)], True),
    "shell": (BG2, [(0, 627, 231, 695), (243, 627, 477, 695)], True),
    "spray": (BG2, [(15, 888, 104, 974), (281, 888, 369, 974)], False),
    "laser": (BG2, [(9, 1020, 174, 1072), (209, 1020, 373, 1072)], True),
    "rocket": (BG2, [(12, 1120, 214, 1182), (453, 1120, 655, 1182)], True),
}


def proj(name, f, left=False, pal=None):
    """Geschoss name, Bild f (0/1), left = fliegt nach links (gerichtete Teile gespiegelt) -> 16 x 10 Index.
    pal = Palette des Boss-Levels (15 Farben RGB 0..255; die Levels ersetzen einzelne Bob-Farben)"""
    sheet, boxes, directional = PROJ[name]
    box = boxes[f % len(boxes)]
    if pal is None:
        return fx128.cell(sheet, box, 16, 10, margin=0, thr=60, flip=directional and left)
    rgb, al = _rgb(sheet, box, 16, 10, directional and left)
    if name in ("tendril", "spark"):           # violett gibt es in der Bob-Palette nicht - zum Magenta (13) hin
        rgb = rgb.copy(); rgb[..., 1] *= 0.3; rgb[..., 0] = np.minimum(255, rgb[..., 0] * 1.1)
    P = np.asarray(pal, float)
    d = ((rgb[:, :, None, :] - P[None, None]) ** 2).sum(3)
    ix = d.argmin(2) + 1
    ix[al <= 60] = 0
    return ix


def _rgb(sheet, box, W, H, flip):
    """wie fx128.cell, aber RGB + Deckung (fuer eine eigene Palette)"""
    from scipy import ndimage
    from PIL import Image
    a = fx128._img(sheet)
    x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1]
    m = fx128._mask(c)
    lab, n = ndimage.label(ndimage.binary_dilation(m, np.ones((3, 3))))
    if n > 1:
        sizes = ndimage.sum(m, lab, range(1, n + 1))
        m = m & np.isin(lab, [i + 1 for i, s_ in enumerate(sizes) if s_ >= 0.12 * sizes.max()])
    if flip:
        c = c[:, ::-1]; m = m[:, ::-1]
    ys, xs = np.nonzero(m)
    c = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    bh, bw = m.shape
    s = min(W / bw, H / bh)
    w2, h2 = max(1, int(round(bw * s))), max(1, int(round(bh * s)))
    cc = c.astype(float).copy()
    cc[~m] = cc[m].mean(0) * 0.6
    rgb = fx128.pixconv.resize(Image.fromarray(np.clip(cc, 0, 255).astype(np.uint8)), (w2, h2)).astype(float)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w2, h2), Image.BOX)).astype(float)
    R = np.zeros((H, W, 3)); A = np.zeros((H, W))
    oy, ox = (H - h2) // 2, (W - w2) // 2
    R[oy:oy + h2, ox:ox + w2] = np.clip(rgb * 1.08, 0, 255); A[oy:oy + h2, ox:ox + w2] = al
    return R, A


def proj_set(name, frames=2, pal=None):
    """vier Eintraege wie in firegfx: Bild 0 rechts, Bild 0 links, Bild 1 rechts, Bild 1 links"""
    out = []
    for f in range(2):
        ff = f if frames > 1 else 0
        out += [proj(name, ff, False, pal), proj(name, ff, True, pal)]
    return out


# je Boss (lv_boss 0..6): (Schussart A, Geschoss, Bilder), (Schussart B, Geschoss, Bilder) - Art = firetype 1..8
BOSSPROJ = {
    0: ((6, "acid", 2), (5, "needle", 2)),      # Stahlskorpion: Saeurespucke (Faecher), Schwanzstachel (Boden)
    1: ((2, "spore", 2), None),                 # Leviathan: Sporenminen
    2: ((7, "lava", 2), (5, "flame", 2)),       # Schmelzkoloss: Lavabomben, Bodenflammen
    3: ((8, "orb", 2), (7, "torpedo", 2)),      # Robo-Aal: Stromkugel, Torpedo
    4: ((5, "rock", 2), (1, "disc", 2)),        # Erzfresser: Erzbrocken, Saegeblatt
    5: ((6, "spark", 2), (5, "tendril", 2)),    # Nexus Heart: Suchfunken, Plasmaranke
    6: ((6, "shell", 1), None),                 # Riesenroboter: Granaten (ein Bild - Levelpuffer voll)
}


def levpal(which):
    """Bob-Palette eines Levels (Basis + Levelfarben)"""
    import sprites2
    pal = [tuple(c) for c in sprites2.FGPAL]
    ov = __import__({"reactor": "gemreactor", "core": "gemcore"}[which]).__dict__["FGPAL_" + which.upper()]
    for k, c in ov.items():
        pal[k - 1] = tuple(c)
    return pal
