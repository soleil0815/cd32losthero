"""0.66 Detail-Durchgang fuer Figuren (soleil0815: "so viel Detail und Liebe wie bei den Klassikern").
Nimmt ein fertiges Indexbild (FGPAL, 0 = durchsichtig, 1 = Umriss) und setzt pro Material mehr Schattierung:
Licht von oben links als gerasterter Verlauf ueber die Rampe, Glanzkante oben, Schattenkante unten,
Umgebungsverdunkelung am Fuss. Augen, Leuchtfarben und Akzente bleiben, wie sie gezeichnet sind."""
import numpy as np

RAMPS = [(1, 2, 3, 4, 5, 6), (1, 9, 10, 11, 12)]
BAY4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32


def enrich(a, strength=0.0, light=(-0.6, -1.0), foot=False):
    a = np.asarray(a).astype(np.int32)
    H, W = a.shape
    out = a.copy()
    lut = {}
    for r in RAMPS:
        for i, c in enumerate(r):
            if i > 0:
                lut[c] = (r, i)
    solid = a > 0
    ys, xs = np.where(solid)
    if len(ys) == 0:
        return a
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    cy, cx = (y0 + y1) / 2, (x0 + x1) / 2
    hh, ww = max(1, y1 - y0), max(1, x1 - x0)
    lx, ly = light
    for y in range(H):
        for x in range(W):
            c = a[y, x]
            if c not in lut:
                continue
            r, i = lut[c]
            up = a[y - 1, x] if y > 0 else 0
            dn = a[y + 1, x] if y < H - 1 else 0
            lf = a[y, x - 1] if x > 0 else 0
            rt = a[y, x + 1] if x < W - 1 else 0
            # weicher Verlauf ueber die ganze Figur (oben links hell, unten rechts dunkel)
            g = -((y - cy) / hh * -ly + (x - cx) / ww * -lx) * 0.9 * strength
            s = g + (BAY4[y % 4, x % 4] - 0.5) * (1 if strength else 0)
            shift = int(np.floor(s + 0.5))
            # Kanten: oben/links an Umriss oder Luft -> Glanz, unten/rechts -> Schatten
            if up in (0, 1) and c != up:
                shift = max(shift, 1)
            if lf in (0, 1) and up not in (0, 1):
                shift = max(shift, 0)
            if dn in (0, 1):
                shift = min(shift, -1)
            if rt in (0, 1) and dn not in (0, 1):
                shift = min(shift, 0)
            # Fuss: unterstes Viertel etwas dunkler (Umgebungsverdunkelung)
            if foot and y > y1 - hh * 0.22 and BAY4[y % 4, x % 4] < 0.5:
                shift -= 1
            j = int(np.clip(i + max(-1, min(1, shift)), 1, len(r) - 1))
            out[y, x] = r[j]
    return out.astype(np.uint8)
