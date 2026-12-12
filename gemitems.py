"""0.123 (soleil0815: "die neuen Items gefallen mir nicht - lass sie von Gemini machen"): Extras aus soleil0815s Blatt
gfxsrc/items_gemini.jpg. Waffen = nur die runde Scheibe mit Buchstaben (soleil0815: "die Pillenform weglassen"),
Herz, Helm (Extraleben), Satellit und Kristall (hochkant, dreht sich nicht) wie gezeichnet. Alles 16 x 16."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import pixconv

F = "gfxsrc/items_gemini.jpg"
DISC = {"P": (97, 110), "L": (280, 108), "W": (461, 110), "R": (643, 109), "M": (824, 109), "S": (1006, 109),
        "B": (1187, 109), "O": (1370, 109)}
SOLO = {"heart": (20, 270, 210, 440), "oneup": (520, 270, 710, 450), "sat": (760, 270, 940, 450),
        "crystal": (1030, 265, 1150, 450)}
_C = {}
FONT = {
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
}


def _img():
    if "a" not in _C:
        _C["a"] = np.asarray(Image.open(F).convert("RGB")).astype(float)
    return _C["a"]


def _mag(c):
    return (c[..., 0] > 170) & (c[..., 2] > 170) & (c[..., 1] < 120)


# Bob-Farben, die in allen Abschnitten gleich bleiben (2-4, 7, 8 setzt jedes Level selbst - Giesserei orange,
# Labor tuerkis ...): Extras nur daraus, damit sie ueberall gleich aussehen
STABLE = (1, 5, 6, 9, 10, 11, 12, 13, 14, 15)


def _fit(c, m, size, pal, gain=1.0):
    ys, xs = np.nonzero(m)
    c = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = m.shape
    s = min(size / w, size / h)
    W, H = max(1, round(w * s)), max(1, round(h * s))
    ii = nd.distance_transform_edt(~m, return_distances=False, return_indices=True)
    rgb = pixconv.shrink(c[ii[0], ii[1]], W, H) * gain
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BOX)) > 100
    ix = pixconv.to_idx_dither(np.clip(rgb, 0, 255), STABLE, np.asarray(pal, float))
    ix[~al] = 0
    edge = al & ~nd.binary_erosion(al, np.ones((3, 3)), border_value=0)
    ix[edge] = 1                                            # dunkle Umrandung wie im Blatt
    out = np.zeros((16, 16), int)
    oy, ox = (16 - H) // 2, (16 - W) // 2
    out[oy:oy + H, ox:ox + W] = ix
    return out


def item(kind, pal):
    a = _img()
    if kind in DISC:
        # Scheibe nach soleil0815s Blatt: dunkler Rand, Farbring (Farbe aus dem Blatt), innen etwas dunkler,
        # weisser Buchstabe mit Schatten - auf 16 Pixeln von Hand gesetzt, damit er lesbar bleibt
        # Farben fest aus der Bob-Palette (Ring, Glanz, innen) - soleil0815s Farben, soweit die Palette sie hat
        # (kein Gruen/Violett: P tuerkis, O silber)
        cr, hi, lo = {"P": (15, 12, 9), "L": (12, 12, 15), "W": (10, 11, 9), "R": (14, 12, 5), "M": (13, 14, 9),
                      "S": (6, 12, 5), "B": (13, 14, 14), "O": (11, 12, 10)}[kind]
        wi, bk = 12, 1
        out = np.zeros((16, 16), int)
        Y, X = np.mgrid[0:16, 0:16]; d = np.hypot(X - 7.5, Y - 7.5)
        out[d <= 7.6] = bk
        out[d <= 6.6] = cr
        out[(d <= 6.6) & (d > 5.6) & (X + Y < 10)] = hi             # Glanz oben links am Ring (schmal)
        out[d <= 5.0] = lo if kind != "B" else cr
        if kind == "B":                                           # Warnstreifen wie im Blatt
            out[(d <= 5.0) & (((X - Y) // 2) % 2 == 0)] = bk
        g = FONT[kind]
        for rr in range(7):
            for cc in range(5):
                if g[rr][cc] == "#":
                    out[5 + rr, 6 + cc] = bk                      # Schatten
        for rr in range(7):
            for cc in range(5):
                if g[rr][cc] == "#":
                    out[4 + rr, 5 + cc] = wi
        return out
    x0, y0, x1, y1 = SOLO[kind]
    c = a[y0:y1, x0:x1]
    m = ~_mag(c) & (c.max(2) - c.min(2) > 18) | (~_mag(c) & (c.mean(2) < 90))
    m = nd.binary_opening(m, np.ones((3, 3)))
    lab, n = nd.label(m)
    if n > 1:
        sz = nd.sum(m, lab, range(1, n + 1)); m = lab == (np.argmax(sz) + 1)
    m = nd.binary_fill_holes(m)
    return _fit(c, m, 15 if kind != "crystal" else 16, pal, 1.2)
