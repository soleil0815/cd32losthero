"""0.115 (soleil0815: "die Bilder nicht so zermanschen - fuer alles"): gemeinsamer Umrechner fuer soleil0815s Gemini-Blaetter.

  shrink(c, W, H)            verkleinern, Konturen/Glanzlichter/Leuchtpunkte bleiben sichtbar, leicht nachgeschaerft
  to_idx_dither(rgb, al, P)  Farbwahl mit leichtem 2x2-Raster fuer echte Zwischentoene (wie die Amiga-Spiele damals)
  resize(img, (W, H))        Ersatz fuer PIL-resize mit LANCZOS beim Verkleinern
"""
import numpy as np
from PIL import Image

DITHER = False          # 0.118 (soleil0815: "da sind so viele Punkte drin, als wuerden Pixel fehlen"): kein 2x2-Raster mehr
from scipy import ndimage


def shrink(c, W, H):
    """0.115 (soleil0815: "nicht so zermanschen"): Verkleinern, ohne dass Konturen, Glanzlichter und Leuchtpunkte im
    Mittelwert untergehen. Flaechenmittel (BOX statt LANCZOS - kein Ueberschwingen), dann je Zielpixel die extremen
    Werte des Quellblocks einmischen, wo der Block klar hell oder dunkel ist, zuletzt leicht nachschaerfen."""
    h0, w0 = c.shape[:2]
    img = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
    avg = np.asarray(img.resize((W, H), Image.BOX)).astype(float)
    if w0 < 2 * W or h0 < 2 * H:
        return avg
    lum = c @ np.array([0.3, 0.59, 0.11])
    ys = (np.arange(H + 1) * h0 / H).astype(int); xs = (np.arange(W + 1) * w0 / W).astype(int)
    out = avg.copy()
    alum = avg @ np.array([0.3, 0.59, 0.11])
    for y in range(H):
        for x in range(W):
            bl = lum[ys[y]:ys[y + 1], xs[x]:xs[x + 1]]
            if bl.size < 4:
                continue
            hi = np.unravel_index(bl.argmax(), bl.shape); lo = np.unravel_index(bl.argmin(), bl.shape)
            vmax, vmin, a = bl[hi], bl[lo], alum[y, x]
            blk = c[ys[y]:ys[y + 1], xs[x]:xs[x + 1]]
            if vmax - a > 85 and (bl > a + 60).mean() > 0.18:      # Leuchtpunkt / Glanz: sichtbar halten
                out[y, x] = 0.45 * avg[y, x] + 0.55 * blk[hi]
            elif a - vmin > 60 and (bl < a - 45).mean() > 0.3:     # Kontur / dunkle Fuge: sichtbar halten
                out[y, x] = 0.5 * avg[y, x] + 0.5 * blk[lo]
    blur = ndimage.gaussian_filter(out, (0.8, 0.8, 0))
    return np.clip(out + 0.45 * (out - blur), 0, 255)


def resize(img, size):
    """PIL-Bild -> numpy float (H, W, 3), verkleinert mit shrink (vergroessern wie bisher mit LANCZOS)."""
    W, H = size
    a = np.asarray(img).astype(float)
    if a.ndim == 3 and a.shape[1] >= W and a.shape[0] >= H:
        rgb = shrink(a[..., :3], W, H)
        if a.shape[2] == 4:                                   # Deckkanal wie bisher als Flaechenmittel
            al = np.asarray(Image.fromarray(a[..., 3].astype(np.uint8)).resize((W, H), Image.BOX)).astype(float)
            rgb = np.dstack([rgb, al])
        return rgb
    return np.asarray(img.resize((W, H), Image.LANCZOS)).astype(float)


_BAY2 = np.array([[0.125, 0.625], [0.875, 0.375]])


def to_idx_dither(rgb, allowed, pal, w=(0.3, 0.45, 0.25)):
    """0.115: Farbwahl mit leichtem 2x2-Raster (wie die Amiga-Spiele damals): liegt ein Pixel zwischen zwei
    Palettenfarben, wird es im Schachbrett gemischt statt hart auf eine gerundet."""
    al = np.array(allowed)
    P = pal[al - 1]
    w = np.array(w)
    d = (((rgb[..., None, :] - P) * w) ** 2).sum(-1)
    o = np.argsort(d, -1)
    i1, i2 = o[..., 0], o[..., 1]
    c1, c2 = P[i1], P[i2]
    v = c2 - c1
    t = ((rgb - c1) * v * w * w).sum(-1) / np.maximum((v * v * w * w).sum(-1), 1e-6)
    dist12 = np.sqrt(((v * w) ** 2).sum(-1))
    H, W = rgb.shape[:2]
    thr = np.tile(_BAY2, ((H + 1) // 2, (W + 1) // 2))[:H, :W]
    use2 = (t > 0.3) & (t > thr) & (dist12 < 60) & DITHER     # 0.118: aus (soleil0815: "die vielen Punkte")
    return np.where(use2, al[i2], al[i1])


def to_idx_clean(rgb, allowed, pal, w=(0.3, 0.45, 0.25), wrap=True, passes=2):
    """0.124 (soleil0815: "Grafik feiner - weniger Kruemel"): naechste Palettenfarbe ohne Raster, danach Einzelpixel weg -
    ein Pixel ohne gleichfarbigen Nachbarn (oben/unten/links/rechts) nimmt die haeufigste Farbe seiner 8 Nachbarn.
    wrap=True: nahtlose Kacheln (Nachbarn ueber den Rand hinweg)."""
    al = np.array(allowed)
    P = np.asarray(pal, float)[al - 1]
    d = (((rgb[..., None, :] - P) * np.array(w)) ** 2).sum(-1)
    ix = al[np.argmin(d, -1)]
    H, W = ix.shape
    for _ in range(passes):
        pad = np.pad(ix, 1, mode="wrap" if wrap else "edge")
        nb4 = np.stack([pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]])
        lone = ~(nb4 == ix).any(0)
        if not lone.any():
            break
        nb8 = np.stack([pad[y:y + H, x:x + W] for y in range(3) for x in range(3) if (y, x) != (1, 1)])
        out = ix.copy()
        for y, x in zip(*np.nonzero(lone)):
            v, c = np.unique(nb8[:, y, x], return_counts=True)
            out[y, x] = v[c.argmax()]
        ix = out
    return ix
