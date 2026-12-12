"""0.91: Boss zerbricht in grosse, unregelmaessig ausgerissene Stuecke (soleil0815: "keine kleinen Lego-Steinchen").

pieces(idx, mask, dark, seed) teilt die Bossgrafik in 6 Bruchstuecke:
  - Saatpunkte in einem 3x2-Raster ueber der Figur (leicht verschoben)
  - Zuordnung je Pixel zum naechsten Saatpunkt, die Abstaende mit einem Rauschfeld verzerrt -> gezackte,
    unregelmaessige Bruchkanten statt gerader Schnitte
  - Splitter unter 60 Pixeln gehen im Nachbarstueck auf
  - Bruchkante: eine dunkle Pixellinie innen am Rand (sieht aus wie aufgerissenes Metall/Gestein)
Rueckgabe: Liste (x0, y0, idx_ausschnitt, maske_ausschnitt)."""
import numpy as np
from scipy import ndimage


def pieces(idx, mask, dark, seed=0, cols=3, rows=2):
    rng = np.random.default_rng(1000 + seed)
    h, w = mask.shape
    ys, xs = np.where(mask)
    if len(ys) == 0:
        return []
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    seeds = []
    for r in range(rows):
        for c in range(cols):
            cx = x0 + (c + 0.5) * (x1 - x0) / cols + rng.uniform(-0.18, 0.18) * (x1 - x0) / cols
            cy = y0 + (r + 0.5) * (y1 - y0) / rows + rng.uniform(-0.2, 0.2) * (y1 - y0) / rows
            seeds.append((cx, cy))
    # Rauschfeld fuer gezackte Kanten: grob (Verlauf der Bruchlinie) + fein (Zacken)
    coarse = ndimage.gaussian_filter(rng.standard_normal((h, w)), 6)
    fine = ndimage.gaussian_filter(rng.standard_normal((h, w)), 1.2)
    noise = coarse / (np.abs(coarse).max() + 1e-9) * 14 + fine / (np.abs(fine).max() + 1e-9) * 5
    gy, gx = np.mgrid[0:h, 0:w]
    d = np.stack([np.hypot(gx - sx, gy - sy) for sx, sy in seeds]) + noise[None] * np.array(
        [1, -1, 1, -1, 1, -1][:len(seeds)])[:, None, None]
    lab = d.argmin(0)
    lab[~mask] = -1
    # kleine abgetrennte Inseln dem groessten Nachbarn zuschlagen
    for k in range(len(seeds)):
        comp, n = ndimage.label(lab == k)
        if n <= 1:
            continue
        sizes = ndimage.sum(np.ones_like(comp), comp, range(1, n + 1))
        keep = 1 + int(np.argmax(sizes))
        for j in range(1, n + 1):
            if j == keep:
                continue
            isl = comp == j
            ring = ndimage.binary_dilation(isl, iterations=2) & ~isl & mask
            nb = lab[ring]
            nb = nb[(nb >= 0) & (nb != k)]
            if len(nb):
                lab[isl] = np.bincount(nb).argmax()
    out = []
    for k in range(len(seeds)):
        m = lab == k
        if m.sum() < 60:
            continue
        yy, xx = np.where(m)
        a, b, c_, d_ = yy.min(), yy.max() + 1, xx.min(), xx.max() + 1
        sub = idx[a:b, c_:d_].copy()
        sm = m[a:b, c_:d_]
        edge = sm & ~ndimage.binary_erosion(sm)
        # nur echte Bruchkanten (an ein anderes Stueck grenzend), nicht der Aussenumriss der Figur
        other = ndimage.binary_dilation((lab >= 0) & ~m)[a:b, c_:d_]
        sub[edge & other] = dark
        sub[~sm] = 0
        out.append((int(c_), int(a), sub, sm))
    return out
