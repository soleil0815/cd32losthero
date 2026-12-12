"""0.122 (soleil0815: "das Spiel sieht so schmutzig aus, das koennte glatter sein"): saubere Wandmassen fuer die
Lauf-Abschnitte statt aus vielen Schnipseln zusammengesetzt (halbe Steine, Moos- und Wurzelfetzen, Rostspritzer).

  cobble(f, pal)        Hoehle: ganze Steine aus soleil0815s Bild (Wasserscheide auf dem Fels), auf einer nahtlosen
                        Zelle 256 x 64 neu verlegt - Licht oben links, dunkle Fugen, keine Fetzen dazwischen
  plates(f, pal, acc)   Giesserei/Labor: genietete Stahlplatten in soleil0815s Plattenfarbe + Gittertraeger aus seinem
                        Bild (Russflecken weg), dazu einzelne Lampen (Giesserei orange, Labor tuerkis)
"""
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as nd
import pixconv

G = "gfxsrc/"


def _img(f):
    return np.asarray(Image.open(G + f).convert("RGB")).astype(float)


def _rocks(f, cool=False):
    a = _img(f)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]; lum = a @ [.3, .59, .11]
    mag = (r > 170) & (b > 170) & (g < 110)
    body = ((lum > 55) & (b > r * 0.9) if cool else (lum > 52) & (r > g * 1.08) & (r > b * 1.3)) & ~mag
    body = nd.binary_opening(nd.binary_fill_holes(nd.binary_closing(body, np.ones((3, 3)))), np.ones((3, 3)))
    dt = nd.distance_transform_edt(body)
    pk = (dt == nd.maximum_filter(dt, size=31)) & (dt > 10)
    mk, n = nd.label(nd.binary_dilation(pk, np.ones((3, 3))))
    ws = np.where(body, cv2.watershed(a.astype(np.uint8), mk.astype(np.int32)), 0)
    out = []
    for i in range(1, n + 1):
        m = ws == i
        if m.sum() < 1200:
            continue
        ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        h, w = y1 - y0, x1 - x0
        if h > 150 or w > 160 or max(h, w) / min(h, w) > 1.8:
            continue
        mm = nd.binary_fill_holes(m[y0:y1, x0:x1]); c = a[y0:y1, x0:x1]
        if mm.sum() / mm.size < 0.62:
            continue
        green = ((c[..., 1] > c[..., 0] * 0.9) & (c[..., 1] > 70) & (c[..., 1] > c[..., 2]))[mm].mean()
        grey = ((np.abs(c[..., 0] - c[..., 2]) < 18) & (np.abs(c[..., 1] - c[..., 2]) < 18) & (c.mean(2) > 50))[mm].mean()
        if green > 0.04 or (not cool and grey > 0.06):
            continue
        s = cv2.bilateralFilter(c.astype(np.uint8), 7, 30, 7).astype(float)
        ii = nd.distance_transform_edt(~mm, return_distances=False, return_indices=True)
        out.append(s[ii[0], ii[1]])
    assert len(out) >= 6, (f, len(out))
    return out


def _cells(W, H, r, seed):
    rng = np.random.default_rng(seed); pts = []
    for _ in range(6000):
        p = np.array([rng.uniform(0, W), rng.uniform(0, H)])
        ok = True
        for q in pts:
            d = np.abs(p - q); d = np.minimum(d, [W, H] - d)
            if (d[0] / 1.25) ** 2 + d[1] ** 2 < r * r:
                ok = False; break
        if ok:
            pts.append(p)
    yy, xx = np.mgrid[0:H, 0:W]
    best = np.full((H, W), 1e9); lab = np.zeros((H, W), int)
    for i, (px, py) in enumerate(pts):
        dx = np.abs(xx - px); dx = np.minimum(dx, W - dx); dy = np.abs(yy - py); dy = np.minimum(dy, H - dy)
        d = (dx / 1.25) ** 2 + dy ** 2
        m = d < best; best[m] = d[m]; lab[m] = i
    return lab, len(pts)


def cobble(f, pal, cool=False, W=256, H=64, r=23, seed=4):
    rocks = _rocks(f, cool)
    rng = np.random.default_rng(seed)
    lab, n = _cells(W, H, r, seed)
    rgb = np.zeros((H, W, 3)); mask = np.zeros((H, W), bool); idc = np.full((H, W), -1)
    rr = 6.5 * r / 23                                  # 0.123: Rundung mit der Steingroesse
    disk = np.hypot(*np.mgrid[-7:8, -7:8]) <= rr
    for i in range(n):
        m = lab == i
        ys, xs = np.nonzero(m)
        sy = (np.arange(H) + ys[0] - H // 2) % H; sx = (np.arange(W) + xs[0] - W // 2) % W
        mm = m[np.ix_(sy, sx)]
        yy, xx = np.nonzero(mm); y0, y1, x0, x1 = yy.min(), yy.max() + 1, xx.min(), xx.max() + 1
        cm = nd.binary_erosion(mm[y0:y1, x0:x1], np.ones((2, 2)), border_value=0)
        cm = nd.binary_opening(np.pad(cm, 8), disk)[8:-8, 8:-8]          # runde Steine statt Pflaster
        h, w = cm.shape
        if not cm.any():
            continue
        s = rocks[rng.integers(len(rocks))]
        if rng.random() < 0.5:
            s = s[:, ::-1]
        t = pixconv.shrink(s, w, h)
        dt = nd.distance_transform_edt(cm)
        gy, gx = np.mgrid[0:h, 0:w]; u = (gx - (w - 1) / 2) / max(1, w / 2); v = (gy - (h - 1) / 2) / max(1, h / 2)
        t = t * ((1.04 - 0.15 * (u + v)) * np.clip(0.74 + 0.13 * dt, 0.74, 1.0))[..., None]
        Y = np.broadcast_to(sy[y0:y1][:, None], (h, w))[cm]; X = np.broadcast_to(sx[x0:x1][None, :], (h, w))[cm]
        rgb[Y, X] = t[cm]; mask[Y, X] = True; idc[Y, X] = i
    P = np.array(pal, float)
    ix = pixconv.to_idx_clean(np.clip(rgb, 0, 255), tuple(range(1, 16)), P)   # 0.124: ohne Raster (weniger Kruemel)
    lum = np.r_[0, P @ [.3, .59, .11]]; order = np.argsort(lum[1:]) + 1
    ix[~mask] = order[0]
    e = np.zeros_like(mask)
    for dy, dx in ((0, 1), (1, 0)):
        e |= np.roll(np.roll(idc, dy, 0), dx, 1) != idc
    ix[e & mask] = order[1]
    out = ix.copy()                                                          # Einzelpixel weg
    for y in range(H):
        for x in range(W):
            nb = ix[np.ix_([(y - 1) % H, y, (y + 1) % H], [(x - 1) % W, x, (x + 1) % W])].ravel()
            if (nb == ix[y, x]).sum() <= 1:
                vv, cc = np.unique(nb, return_counts=True); out[y, x] = vv[cc.argmax()]
    return out


def _desmooth(c):
    s = c.astype(np.uint8)
    for _ in range(2):
        s = cv2.bilateralFilter(s, 7, 28, 7)
    s = s.astype(float)
    g = s.mean(2, keepdims=True); warm = (s[..., 0] > s[..., 2] * 1.3)[..., None]
    return np.where(warm, g + (s - g) * 0.45, s)


def _period_v(c):
    l = c.mean(2).mean(1); l = l - l.mean()
    ac = [(l[:-p] * l[p:]).mean() for p in range(40, 200)]
    return 40 + int(np.argmax(ac))


def plates(f, pal, accent=(255, 150, 40), band=(200, 0, 1370, 80), truss=(108, 175, 196, 570),
           xs=(92, 220), tw=32, seed=3):
    a = _img(f); b = a[band[1]:band[3], band[0]:band[2]]
    L = b @ [.3, .59, .11]
    sel = (L > np.percentile(L, 55)) & (L < np.percentile(L, 85))
    base = np.median(b[sel], 0)
    hi = np.clip(base * 1.7 + 20, 0, 255); sh = base * 0.55; seam = base * 0.32; rust = np.array([150, 72, 34.])
    out = np.zeros((64, 256, 3)); out[:] = base
    rng = np.random.default_rng(seed)
    for r in range(2):
        y0 = r * 32; off = 0 if r == 0 else 40
        for j, x0 in enumerate([(off + i * 80) % 256 for i in range(4)]):
            for x in range(80):
                X = (x0 + x) % 256
                out[y0, X] = seam; out[y0 + 1, X] = hi; out[y0 + 30, X] = sh; out[y0 + 31, X] = seam
                if x == 0:
                    out[y0:y0 + 32, X] = seam
                elif x == 1:
                    out[y0 + 1:y0 + 31, X] = hi
                elif x == 79:
                    out[y0 + 1:y0 + 31, X] = sh
            for rx in range(6, 78, 10):                                      # Nieten oben und unten
                for ry in (4, 26):
                    X = (x0 + rx) % 256
                    out[y0 + ry, X] = hi; out[y0 + ry, (X + 1) % 256] = base * 0.85
                    out[y0 + ry + 1, X] = sh; out[y0 + ry + 1, (X + 1) % 256] = seam
            if rng.random() < 0.5:                                           # eine Rostnase an einer Niete
                rx = (x0 + 6 + 10 * rng.integers(7)) % 256
                for k in range(rng.integers(3, 7)):
                    out[y0 + 6 + k, rx] = rust * (1 - 0.06 * k)
            if (r + j) % 3 == 1:                                             # Lampe (wie in soleil0815s Bild)
                X = (x0 + 70) % 256
                out[y0 + 14:y0 + 18, X:X + 3] = seam
                out[y0 + 15:y0 + 17, X + 1] = accent
    t = _desmooth(a[truss[1]:truss[3], truss[0]:truss[2]]); p = _period_v(t)
    tr = pixconv.shrink(t[20:20 + 2 * p], tw, 64)
    for x in xs:
        out[:, x:x + tw] = tr; out[:, x - 1] = seam; out[:, (x + tw) % 256] = seam
    return pixconv.to_idx_clean(np.clip(out, 0, 255), tuple(range(1, 16)), np.array(pal, float), passes=0)   # von Hand gesetzt: Nieten bleiben


# ---- 0.123 (soleil0815: "Giesserei und Labor viel weniger schmutzig - leicht rostig, aber poliert") ----------------
def platebase(f, band=(200, 0, 1370, 80)):
    """Plattenfarbe aus soleil0815s Bild (mittlere Helligkeit des Deckenbandes, ohne Russ)."""
    a = _img(f); b = a[band[1]:band[3], band[0]:band[2]]
    L = b @ [.3, .59, .11]
    sel = (L > np.percentile(L, 55)) & (L < np.percentile(L, 85))
    return np.median(b[sel], 0)


def bricks(f, pal, box=(200, 0, 1370, 80), W=256, H=64, seed=5):
    """Ofenmauer der Giesserei: saubere Ziegel 32 x 16 im Verband, Ziegelfarbe aus soleil0815s 2-2-Bild, je Ziegel leicht
    andere Toenung, Licht oben links, dunkle Fugen - ohne Russ, Rostnasen und Glutrisse."""
    base = platebase(f, box)
    rng = np.random.default_rng(seed)
    out = np.zeros((H, W, 3))
    mortar = base * 0.30
    for r in range(H // 16):
        off = 0 if r % 2 == 0 else 16
        for j in range(W // 32):
            x0 = (off + j * 32) % W; y0 = r * 16
            c = base * rng.uniform(0.80, 1.06) * (0.85 if rng.random() < 0.2 else 1.0)   # leicht rostig: einzelne dunklere Ziegel
            hi = np.clip(c * 1.35 + 12, 0, 255); sh = c * 0.68
            for y in range(16):
                for x in range(32):
                    X = (x0 + x) % W; Y = y0 + y
                    if y == 15 or x == 31:
                        v = mortar
                    elif y == 0 or x == 0:
                        v = hi
                    elif y == 14 or x == 30:
                        v = sh
                    else:
                        v = c * (1.03 - 0.06 * (y / 14))
                    out[Y, X] = v
    return pixconv.to_idx_clean(np.clip(out, 0, 255), tuple(range(1, 16)), np.array(pal, float), passes=0)   # von Hand gesetzt: Nieten bleiben


def walk(f, pal, accent, top=True, W=128, seed=6):
    """Saubere Kante fuer Giesserei/Labor (16 Zeilen, nahtlos W).
    top: Laufsteg - helle Kante, Riffelblech, Schatten, darunter ein Traeger mit Nieten (Lampe in Abschnittsfarbe).
    bot: Unterseite - Traeger mit Nieten, unten dunkle Kante und kurze Rohrstutzen."""
    base = platebase(f)
    hi = np.clip(base * 1.7 + 20, 0, 255); mid = base * 1.15; sh = base * 0.55; dk = base * 0.32
    out = np.zeros((16, W, 3)); out[:] = base
    X = np.arange(W)
    if top:
        out[0] = dk; out[1] = hi; out[2] = mid
        for y in (3, 4, 5):                                  # Riffelblech: regelmaessige Schraegrippen
            out[y] = base
            out[y, ((X + y) % 4) == 0] = hi * 0.85
            out[y, ((X + y) % 4) == 1] = sh
        out[6] = sh; out[7] = dk
        out[8] = mid; out[15] = dk
        for x0 in range(0, W, 32):                           # Traegerstoesse und Nieten
            out[8:15, x0] = dk; out[9:15, (x0 + 1) % W] = hi * 0.8
            for rx in (6, 16, 26):
                out[11, (x0 + rx) % W] = hi; out[12, (x0 + rx) % W] = dk
        out[10:13, 60:68] = dk; out[11, 61:67] = accent       # eine Lampe je 128 Pixel
    else:
        out[0] = mid; out[1] = hi * 0.8
        for x0 in range(0, W, 32):
            out[0:12, x0] = dk; out[1:12, (x0 + 1) % W] = hi * 0.8
            for rx in (6, 16, 26):
                out[5, (x0 + rx) % W] = hi; out[6, (x0 + rx) % W] = dk
        out[10] = sh; out[11] = dk
        out[12:16] = 0
        for x0 in (20, 84):                                  # Rohrstutzen
            out[12:15, x0:x0 + 6] = mid; out[12:15, x0] = dk; out[12:15, x0 + 5] = dk; out[12:15, x0 + 1] = hi * 0.8
            out[15, x0:x0 + 6] = dk
    m = out.sum(2) > 0
    ix = pixconv.to_idx_clean(np.clip(out, 0, 255), tuple(range(1, 16)), np.array(pal, float), passes=0)   # von Hand gesetzt: Nieten bleiben
    ix[~m] = 0
    return ix
