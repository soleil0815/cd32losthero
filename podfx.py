"""Effekte fuer Gleiter und Held im Zielstil, Palette mock.FG (Index 1..15):
1 Kontur, 2-6 Rost/Orange/Hellgold, 7-8 Tuerkis dunkel, 9-12 Stahl bis Weiss, 13 Rot, 14 Gelb, 15 Cyan.

thruster(f)  32x16, 3 Bilder: Triebwerksflamme nach links (weisser Kern, gelb, orange, cyan Saum)
cglow(f)     16x16, 3 Bilder: Ladeglimmen am Bug (klein, mittel, voll)
muzzle(f)    32x16, 2 Bilder: grosses Muendungsfeuer, zeigt nach LINKS (Spiegelbild = rechts)
"""
import numpy as np

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def thruster(f=0):
    W, H = 32, 16
    a = np.zeros((H, W), np.uint8)
    ln = (26, 31, 22)[f % 3]                    # Flammenlaenge flackert
    wob = (0.0, 0.5, -0.5)[f % 3]
    for y in range(H):
        for x in range(W):
            t = (W - 1 - x) / ln                # 0 an der Duese (rechts), 1 an der Spitze
            if t > 1:
                continue
            cy = 7.5 + wob * t * 2
            half = 6.2 * (1 - t) ** 0.75 * (0.75 + 0.25 * min(1, t * 6))
            d = abs(y - cy) / max(half, 0.01)
            if d > 1:
                continue
            b = BAYER[y % 4, x % 4] - 0.5
            heat = d * 0.9 + t * 0.75 + b * 0.22
            if t > 0.7 and BAYER[y % 4, x % 4] < (t - 0.7) * 2.2:
                continue                        # Spitze zerfasert
            a[y, x] = 12 if heat < 0.38 else 14 if heat < 0.72 else 5 if heat < 1.02 else 15 if d > 0.72 else 4
    return a


def bseg(f=0):
    """Glied des Boss-Fangarms: gepanzerte Stahlkugel 16x16 mit Rostring (2 Bilder: Ring wandert)"""
    a = np.zeros((16, 16), np.uint8)
    yy, xx = np.mgrid[0:16, 0:16]
    d = np.hypot(xx - 7.5, yy - 7.5)
    a[d <= 7.4] = 1
    a[d <= 6.4] = 9
    a[(d <= 6.4) & (xx + yy < 17)] = 10
    a[(d <= 5.0) & (xx + yy < 13)] = 11
    a[(np.hypot(xx - 5, yy - 4.5) <= 1.3)] = 12
    band = (np.abs(yy - 8.5 - (f % 2)) <= 1.0) & (d <= 6.4)
    a[band] = np.where(xx[band] < 8, 4, 3)
    a[(d <= 6.4) & (xx + yy > 22)] = 1
    return a


def bclaw(f=0):
    """Kopf des Fangarms 32x24: Stachelkeule mit gluehendem Auge (2 Bilder: Stacheln gespreizt / angelegt)"""
    a = np.zeros((24, 32), np.uint8)
    yy, xx = np.mgrid[0:24, 0:32]
    cx, cy = 15.5, 11.5
    n = 8
    for k in range(n):                                     # Stacheln
        ang = 2 * np.pi * k / n + (0.2 if f % 2 else 0.0)
        ln = 11.5 if f % 2 == 0 else 10.0
        for t in np.linspace(6, ln, 30):
            w = 1.6 * (1 - (t - 6) / (ln - 5.5))
            x, y = cx + np.cos(ang) * t, cy + np.sin(ang) * t * 0.92
            m = np.hypot(xx - x, yy - y) <= max(w, 0.6)
            a[m & (a == 0)] = 10 if t < ln - 2 else 12
    d = np.hypot(xx - cx, (yy - cy) * 1.05)
    a[d <= 8.2] = 1
    a[d <= 7.2] = 3
    a[(d <= 7.2) & (xx + yy < 26)] = 4
    a[(d <= 5.8) & (xx + yy < 22)] = 5
    a[d <= 3.6] = 1
    a[d <= 2.8] = 13
    a[d <= 1.4] = 14
    o = a.copy()                                           # Kontur um die Stacheln
    f_ = a > 0
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nb = np.roll(np.roll(f_, dy, 0), dx, 1)
        o[(~f_) & nb] = 1
    o[0, :] = np.where(a[0, :] > 0, a[0, :], 0); o[-1, :] = np.where(a[-1, :] > 0, a[-1, :], 0)
    return o


def ember(f=0):
    """Schwebeteilchen 16x8 (nur ein paar Pixel): Bild 0/1 Glutfunke (gelb/orange), Bild 2/3 Leuchtspore (cyan)"""
    a = np.zeros((8, 16), np.uint8)
    hot, mid = ((12, 14), (14, 5), (12, 15), (15, 8))[f % 4]
    if f % 2 == 0:
        a[3, 4] = hot; a[3, 5] = mid; a[4, 4] = mid
    else:
        a[3, 4] = mid; a[2, 4] = hot; a[4, 5] = mid
    return a


def cglow(f=0):
    a = np.zeros((16, 16), np.uint8)
    r = (3.0, 5.0, 7.4)[f % 3]
    yy, xx = np.mgrid[0:16, 0:16]
    d = np.hypot(xx - 7.5, yy - 7.5)
    a[d <= r] = 8
    a[d <= r * 0.78] = 15
    a[d <= r * 0.45] = 12
    if f % 3 == 2:                              # Strahlenkranz bei voller Ladung
        a[7:9, :] = np.where(a[7:9, :] == 0, 15, a[7:9, :])
        a[:, 7:9] = np.where(a[:, 7:9] == 0, 15, a[:, 7:9])
    return a


def muzzle(f=0):
    """Stern aus Mittelzunge und zwei schraegen Zungen; Muendung am rechten Rand."""
    W, H = 32, 16
    a = np.zeros((H, W), np.uint8)
    ln = (24.0, 16.0)[f % 2]
    for y in range(H):
        for x in range(W):
            px = W - 1 - x; py = y - 7.5
            best = 9.0
            for ang, l, w in ((0.0, ln, 3.4), (0.62, ln * 0.62, 2.2), (-0.62, ln * 0.62, 2.2)):
                c, s = np.cos(ang), np.sin(ang)
                u = px * c + py * s; v = -px * s + py * c
                if 0 <= u <= l:
                    best = min(best, abs(v) / max(w * (1 - u / l) ** 0.8, 0.01))
            if best > 1:
                continue
            a[y, x] = 12 if best < 0.4 else 14 if best < 0.75 else 5
    return a


def shield(f=0):
    """Schutzschild 48x48: duenne Energieblase, 2 Bilder (Lichtpunkte wandern)."""
    a = np.zeros((48, 48), np.uint8)
    yy, xx = np.mgrid[0:48, 0:48]
    d = np.hypot((xx - 23.5) / 23.0, (yy - 23.5) / 23.5)
    ang = np.arctan2(yy - 23.5, xx - 23.5)
    ring = (d <= 1.0) & (d > 0.90)
    a[ring] = 8
    a[ring & (d < 0.97) & (d > 0.92)] = 15
    hot = ring & (np.cos(ang * 3 + f * 1.05 + 0.6) > 0.72)
    a[hot] = 12
    inner = (d <= 0.90) & (d > 0.80) & (((xx + yy + f) % 4) == 0) & (np.cos(ang - 2.3) > 0.2)
    a[inner] = 8                               # Glanz oben links, gerastert
    return a


if __name__ == "__main__":
    from PIL import Image
    import mock, pod
    pal = np.array([(40, 30, 60)] + [tuple(c) for c in mock.FG], np.uint8)
    S = np.zeros((26, 500), np.uint8); x = 0
    for fn, n in ((thruster, 3), (cglow, 3), (muzzle, 2), (pod.pod, 2)):
        for f in range(n):
            g = np.asarray(fn(f)); S[:g.shape[0], x:x + g.shape[1]] = g; x += g.shape[1] + 2
    Image.fromarray(pal[S]).resize((500 * 4, 26 * 4), Image.NEAREST).save("/tmp/podfx.png")


def fire(f=0):
    """Flamme 16x24, 4 Bilder: roter Mantel, oranger Koerper, gelb-weisser Kern; zuengelt nach oben (0.55)"""
    a = np.zeros((24, 16), np.uint8)
    rng = np.random.default_rng(40 + f)
    lean = (0, 1, 0, -1)[f % 4]
    top = (2, 0, 3, 1)[f % 4]
    for y in range(top, 24):
        t = (y - top) / (23 - top)                      # 0 Spitze .. 1 Fuss
        w = 0.8 + 6.2 * np.sin(min(1, t * 1.25) * np.pi / 2) - (1.6 if t > 0.9 else 0)
        cx = 7.5 + lean * (1 - t) * 3 + np.sin(y * 0.9 + f * 1.7) * (1 - t) * 1.2
        for x in range(16):
            d = abs(x + 0.5 - cx) / max(w, 0.1)
            if d <= 1:
                a[y, x] = 13 if d > 0.72 or t < 0.12 else (5 if d > 0.42 or t < 0.3 else (14 if d > 0.2 or t < 0.5 else 12))
    for _ in range(3):                                  # Funken ueber der Spitze
        x, y = int(rng.integers(4, 12)), int(rng.integers(0, 5))
        if a[y, x] == 0:
            a[y, x] = 14
    return a


def glint(f=0):
    """0.65 Schutzschild als Glitzern (soleil0815: "Schild soll glitzern statt Blase"): Funkelstern 16x16,
    4 Bilder vom Punkt zum vollen Stern mit Diagonalstrahlen (weiss/cyan)."""
    a = np.zeros((16, 16), np.uint8)
    c = 7
    L = (1, 3, 6, 4)[f % 4]
    for k in range(-L, L + 1):
        col = 12 if abs(k) <= max(1, L // 3) else (15 if abs(k) <= L * 2 // 3 else 8)
        a[c, c + k] = max(a[c, c + k], col) if a[c, c + k] != 12 else 12
        a[c + k, c] = max(a[c + k, c], col) if a[c + k, c] != 12 else 12
    if f % 4 == 2:
        for k in (1, 2, 3):
            for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                a[c + sy * k, c + sx * k] = 15 if k == 1 else 8
    a[c, c] = 12
    return a


def aglint(f=0):
    """0.164l (soleil0815: \"der Schutz zum Zuenden soll nie aussehen wie der normale Schild\"): Aegis-Funkeln golden
    (cyan -> gelb, dunkel -> orange), sonst wie glint."""
    a = glint(f)
    b = a.copy()
    b[a == 15] = 14
    b[a == 8] = 5
    return b


def _flame(a, x0, x1, ytop, ybot, f, seed, lean=0.0):
    """Flammenkoerper in a[ytop:ybot, x0:x1]: Zungen, roter Mantel, orange, gelb, weisser Kern unten"""
    rng = np.random.default_rng(seed + f * 17)
    H_ = ybot - ytop
    cxm = (x0 + x1 - 1) / 2
    wmax = (x1 - x0) / 2
    for y in range(ytop, ybot):
        t = (y - ytop) / max(1, H_ - 1)               # 0 Spitze .. 1 Fuss
        w = wmax * (0.25 + 0.75 * np.sin(min(1, t * 1.15) * np.pi / 2)) + np.sin(y * 0.8 + f * 2.1) * 0.9 * (1 - t)
        cx = cxm + lean * (1 - t) * 3 + np.sin(y * 0.55 + f * 1.9) * (1 - t) * 1.6
        for x in range(x0, x1):
            d = abs(x + 0.5 - cx) / max(w, 0.3)
            if d <= 1:
                if d > 0.78 or t < 0.10:
                    c = 13
                elif d > 0.50 or t < 0.28:
                    c = 5
                elif d > 0.25 or t < 0.55:
                    c = 14
                else:
                    c = 12
                a[y, x] = c
    # Zungen und Funken oberhalb der Spitze
    for _ in range(4):
        x = int(rng.integers(x0 + 2, x1 - 2)); y = int(rng.integers(max(0, ytop - 6), ytop + 2))
        if 0 <= y < a.shape[0] and a[y, x] == 0:
            a[y, x] = 14 if rng.random() < 0.6 else 12


def brazier(f=0):
    """0.68 Feuerschale 16x32 (statt der frei sitzenden Flamme): Stahlschale mit Rand, glimmende Kohlen,
    Flamme waechst aus der Schale (soleil0815: 'das Feuer braucht eine Begrenzung')."""
    a = np.zeros((32, 16), np.uint8)
    _flame(a, 2, 14, (4, 1, 5, 2)[f % 4], 24, f, 60, lean=(0, 0.6, 0, -0.6)[f % 4])
    # Schale: Rand mit Glanz, Bauch, Fuss
    a[23, 0:16] = 1
    a[24, 1:15] = 11; a[24, 2:6] = 12
    a[25, 1:15] = 10
    for y, (l, r) in zip(range(26, 30), ((2, 14), (3, 13), (4, 12), (5, 11))):
        a[y, l:r] = 9
        a[y, l] = 10
        a[y, r - 1] = 1
    a[26, 4:12:2] = 14                                   # Gluehoeffnungen
    a[30, 6:10] = 9; a[31, 4:12] = 10; a[31, 4] = 11
    a[25, 3:13] = np.where(np.arange(3, 13) % 2, 14, 5)  # Kohlen
    return a


def jet(f=0):
    """0.68 Feuerduese im Boden 16x64 (Turrican-3-Art): Brennertopf mit Gitter; Bild 0 nur Zuendflamme,
    Bild 1 halbe Saeule, Bild 2/3 volle Saeule, die nach oben spruehen."""
    a = np.zeros((64, 16), np.uint8)
    if f == 0:
        _flame(a, 5, 11, 46, 54, 0, 80)
    elif f == 1:
        _flame(a, 2, 14, 26, 54, 1, 81)
    else:
        _flame(a, 1, 15, 2 + (f - 2) * 3, 54, f, 82)
        rng = np.random.default_rng(90 + f)
        for _ in range(10):                              # Funkenspruehen an der Spitze
            x = int(rng.integers(0, 16)); y = int(rng.integers(0, 10))
            if a[y, x] == 0:
                a[y, x] = 14 if rng.random() < 0.5 else 12
    # Brennertopf, bis zum Boden eingelassen: Rand, Gitter, Leuchtschlitz
    a[54, 0:16] = 1
    a[55, 0:16] = 11; a[55, 1:5] = 12
    for y in range(56, 64):
        a[y, 0:16] = 9 if y < 62 else 1
        a[y, 0] = 10; a[y, 15] = 1
    for x in range(2, 14, 3):
        a[57:61, x] = 1
    a[58, 3:13] = np.where(np.arange(3, 13) % 3 == 2, 1, 14 if f else 13)
    return a
