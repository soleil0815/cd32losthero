"""0.104 (soleil0815: "Gegner sollen zur Umgebung passen"): eigene Gegner fuer Giesserei und Labor aus soleil0815s
Gemini-Blaettern. Sie ersetzen dort nur die Grafik von Kriecher (32x24), Waechter (32x32) und Drohne (32x24) -
Verhalten bleibt (die Abwehrgeschuetze bleiben ueberall). Ausrichtung wie gemsprites.beetle/trooper/drone."""
import numpy as np
import gemsprites as G

# Blatt, Bildauswahl, Zielhoehe der Figur, Breite, Hoehe, Blickrichtung auf dem Blatt ("l"/"r"), unten verankert?
SETS = {
    "foundry": {
        "crawl": ("gegner_schlackekriecher.jpg", (0, 1, 2, 3), 20, 32, 24, "l", True),
        "troop": ("gegner_hammerwaechter.jpg", (0, 1, 2, 3), 31, 32, 32, "r", True),
        "drone": ("gegner_funkendrohne.jpg", (0, 1, 2, 3), 22, 32, 24, "l", False),
    },
    "lab": {
        "crawl": ("gegner_tankmutant.jpg", (0, 1, 2, 3), 21, 32, 24, "r", True),
        "troop": ("gegner_laborwaechter.jpg", (1, 2, 3, 4), 31, 32, 32, "r", True),
        "drone": ("gegner_scannerdrohne.jpg", (0, 1, 2, 3), 16, 32, 24, "l", False),
    },
}
_c = {}
GAIN = {("lab", "crawl"): 0.82, ("lab", "troop"): 1.2, ("lab", "drone"): 0.9}   # Labor-Blaetter sind sehr hell (sonst nur Weiss)


TW, TH = 48, 36            # 0.106: Waechter breiter und hoeher (soleil0815: "der Hammer ist abgeschnitten")
TSEL = {"foundry": ("gegner_hammerwaechter.jpg", (0, 1, 2, 3, 4, 5), 36 / 322, "o", 21),    # 4 Laufen, Ausholen, Schlag
        "lab": ("labor_roboter_lauf.jpg", (1, 2, 4, 6, 7, 9), 34 / 300, "e", 33)}           # 0.125: Laufroboter, 6 Laufbilder
# 0.125 (soleil0815: "der Laborgegner steht stocksteif", "sieht aus wie der Held"): Laborwaechter = soleil0815s Laufroboter
# (labor_roboter_lauf.jpg). Die gestauchten Bilder 1 und 6 des Blatts fallen weg; von den uebrigen acht passen sechs
# in den Puffer (Musikpuffer B ist bis auf 256 Bytes voll) - je Schritt drei Bilder (1, 2, 4 | 6, 7, 9).
# letzte Zahl: Spalte, in der das Visier (Blatt-Ausrichtung: Blick rechts) in jedem Bild liegt - Koerper mittig


def troop_frames(theme, pal=None):
    """0.106: 6 Bilder 48 x 36, Blick links (wie die anderen Gegner). Alle Bilder im selben Massstab, waagerecht
    am Visier ausgerichtet (Laufbilder wackeln nicht, Ausholen/Schlag bleiben am Koerper), unten verankert."""
    from PIL import Image
    from scipy import ndimage
    key = ("troop6", theme, None if pal is None else tuple(map(tuple, pal)))
    if key in _c:
        return _c[key]
    f, sel, sc, vis, VISX = TSEL[theme]
    a = G.load(f); m = G.fgmask(a)
    bx = G._sorted(f, minarea=3000)
    gain = GAIN.get((theme, "troop"), 1.05)
    allowed = G.ENEMY if theme != "lab" else tuple(i for i in G.ENEMY if i not in (5, 6, 14))
    out = []
    for k in sel:
        x0, y0, x1, y1 = bx[k]
        if f == "gegner_laborwaechter.jpg" and k == 6:
            x1 = 2110                                   # Muendungsblitz kuerzen (Nachbarbild ragt hinein)
        c = a[y0:y1, x0:x1].astype(float); mm = m[y0:y1, x0:x1].copy()
        lab_, n = ndimage.label(mm)
        if n > 1:
            sz = ndimage.sum(mm, lab_, range(1, n + 1))
            mm = np.isin(lab_, [i + 1 for i, v in enumerate(sz) if v > sz.max() * 0.06])
        hh = y1 - y0
        r_, g_, b_ = c[..., 0], c[..., 1], c[..., 2]
        if vis == "e":                                  # rotes Auge des Laufroboters
            vm = (r_ > 180) & (g_ < 90) & (b_ < 90)
        else:
            vm = ((r_ > 200) & (g_ > 100) & (g_ < 200) & (b_ < 80)) if vis == "o" else ((b_ > 200) & (g_ > 200) & (r_ < 150))
        vm[int(hh * (0.5 if vis in "oe" else 0.22)):] = False
        if k == 4 and vis == "o":
            vm[:int(hh * 0.2)] = False                  # Ausholen: Hammerkopf oben ist kein Visier
        vx = np.nonzero(vm & mm)[1].mean()
        idx = ndimage.distance_transform_edt(~mm, return_distances=False, return_indices=True)
        c = c[idx[0], idx[1]]
        W2 = max(1, round((x1 - x0) * sc)); H2 = max(1, round(hh * sc))
        rgb = np.asarray(Image.fromarray(c.astype(np.uint8)).resize((W2, H2), Image.LANCZOS)).astype(float)
        rgb = np.clip(rgb * gain, 0, 255)
        al = np.asarray(Image.fromarray((mm * 255).astype(np.uint8)).resize((W2, H2), Image.BOX)) > 120
        edge = al & ~ndimage.binary_erosion(al)
        lit = al & ~edge & (np.roll(edge, 1, 0) | np.roll(edge, 1, 1))
        rgb[lit] = np.clip(rgb[lit] * 1.5 + 20, 0, 255)
        ix = G.to_idx(rgb, allowed, pal); ix[~al] = 0
        t = np.zeros((TH, TW), int)
        ox = int(round(VISX - vx * sc)); oy = TH - H2
        for y in range(H2):
            for x in range(W2):
                Y, X = y + oy, x + ox
                if 0 <= Y < TH and 0 <= X < TW - 1 and ix[y, x]:
                    t[Y, X] = ix[y, x]
        mk = t > 0
        t[ndimage.binary_dilation(mk) & ~mk] = 1
        out.append(np.asarray(t[:, ::-1], np.uint8))   # Blick links
    _c[key] = out
    return out


def crawl_pose(theme, pal=None):
    """0.106: Warnbild des Kriechers - Giesserei: Schlackekriecher glueht auf (Risse weissgelb), Labor: Tankmutant
    duckt sich zum Sprung (gestaucht, breiter). 32 x 24, Blick links."""
    from PIL import Image
    f0 = frames(theme, "crawl", pal)[0]
    if theme == "foundry":
        t = f0.copy()
        for a_, b_ in ((14, 12), (6, 14), (5, 14), (4, 6), (13, 14)):
            t[f0 == a_] = b_
        return t
    ys, xs = np.nonzero(f0)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    cut = f0[y0:y1, x0:x1]
    h2 = max(4, int(round((y1 - y0) * 0.74))); w2 = min(31, int(round((x1 - x0) * 1.08)))
    sq = np.asarray(Image.fromarray(cut).resize((w2, h2), Image.NEAREST))
    t = np.zeros_like(f0)
    ox = (32 - w2) // 2
    t[24 - h2:24, ox:ox + w2] = sq
    return t


def frames(theme, kind, pal=None):
    """pal: Palette des Levels (15 Farben, wie gen.py fpal) - 0.104 (soleil0815: "Farben ordentlich anpassen"):
    die Gegner werden auf die Farben gelegt, die im Abschnitt wirklich gelten (Labor: Tuerkisstahl statt Braun)."""
    key = (theme, kind, None if pal is None else tuple(map(tuple, pal)))
    if key in _c:
        return _c[key]
    f, sel, H, w, h, look, bottom = SETS[theme][kind]
    bx = G._sorted(f, minarea=3000)
    bx = [bx[i] for i in sel]
    if f == "gegner_scannerdrohne.jpg":            # Scanstrahl weg (zeichnet das Spiel nicht mit) - nur der Koerper
        bx = [(x0, y0, x1, min(y1, y0 + 150)) for (x0, y0, x1, y1) in bx]
    flip = (look == "r")                            # Ergebnis schaut nach links (wie Kaefer/Waechter/Drohne)
    out = G.frames(f, bx, H, w, h, flip=flip, bottom=bottom, gain=GAIN.get((theme, kind), 1.05), pal=pal,
                   rim=True, allowed=(G.ENEMY if theme != "lab" else tuple(i for i in G.ENEMY if i not in (5, 6, 14))))   # Labor: keine Orange-Spritzer
    if theme == "lab" and kind == "crawl":         # 0.104: Bild 1 hat mehr Panzer, Bild 3 ist heller - angleichen
        out[0] = out[3].copy() if np.count_nonzero(out[0]) > 1.15 * np.count_nonzero(out[3]) else out[0]
    _c[key] = [np.asarray(o, np.uint8) for o in out]
    return _c[key]
