"""Welt im Stil der Zielbilder: Bio-Mechanik-Hoehle (Stage 1) und Industrie im Abendlicht (Fluglevel).
Hintergruende werden als RGB gemalt (0..1), periodisch in x (Periode P), und spaeter auf 15 Farben gebracht."""
import numpy as np

BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def _smooth_noise(rng, P, H, cx, cy):
    """periodische weiche Rauschflaeche: cx x cy Gitter, bilinear auf P x H"""
    g = rng.uniform(0, 1, (cy + 1, cx))
    g = np.concatenate([g, g[:, :1]], 1)
    ys = np.linspace(0, cy, H, endpoint=False); xs = np.linspace(0, cx, P, endpoint=False)
    y0 = ys.astype(int); x0 = xs.astype(int); fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
    return a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + d * fx * fy


def _mix(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)[..., None]


def cave_bg(P=640, H=640, seed=3):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:P].astype(float)
    bay = BAY[yy.astype(int) % 4, xx.astype(int) % 4]
    TEAL_D = np.array([0.02, 0.07, 0.11]); TEAL = np.array([0.10, 0.42, 0.50]); TEAL_L = np.array([0.36, 0.80, 0.80])
    VIO_D = np.array([0.08, 0.05, 0.16]); VIO = np.array([0.36, 0.22, 0.56]); VIO_L = np.array([0.66, 0.50, 0.90])
    ROCK_D = np.array([0.03, 0.05, 0.08])
    # Grundlicht: leuchtende Hoehlenmitte, Violett-Anteil wandert periodisch
    viol = 0.5 + 0.5 * np.sin(xx / P * 2 * np.pi * 2 + 0.6)
    band = np.exp(-((yy % 320 - 170) / 120.0) ** 2)
    glow = band * (0.55 + 0.45 * _smooth_noise(rng, P, H, 8, 6))
    base_d = _mix(TEAL_D, VIO_D, viol); base = _mix(TEAL, VIO, viol); base_l = _mix(TEAL_L, VIO_L, viol)
    img = _mix(base_d, base, glow * 1.3)
    img = _mix(img, base_l, np.clip(glow - 0.62, 0, 1) * 2.0)
    # ferne Tropfsteine (helle Silhouetten im Licht), von oben und unten je Hoehlenstockwerk (320)
    far = np.zeros((H, P), bool)
    for layer, (n, lmax, wmax) in enumerate(((40, 110, 14), (22, 150, 22))):
        for i in range(n):
            x0 = rng.uniform(0, P); w = rng.uniform(5, wmax); L = rng.uniform(30, lmax)
            for base_y in range(0, H, 320):
                for top in (True, False):
                    ln = L * rng.uniform(0.5, 1.0)
                    y_ = (yy % 320) if top else (320 - yy % 320)
                    dx = ((xx - x0 + P / 2) % P) - P / 2
                    sh = (np.abs(dx) < w * (1 - y_ / ln)) & (y_ < ln) & (yy >= base_y) & (yy < base_y + 320)
                    far |= sh
    rough = _smooth_noise(rng, P, H, 160, 160)
    farcol = _mix(base_d, base, glow * 0.45) * (0.8 + 0.35 * rough)[..., None]
    img[far] = farcol[far] * (0.9 + 0.2 * (bay[far] > 0.5))[:, None]
    # Kanten im Licht: helle Saeume an den fernen Tropfsteinen
    edge = far & ~np.roll(far, 1, 1)
    img[edge] = _mix(farcol, base_l, glow * 0.8)[edge]
    # nahe Felspfeiler: dunkel, gezackt, mit Lichtkante zur Hoehlenmitte
    near = np.zeros((H, P), bool)
    nz = _smooth_noise(rng, P, H, 40, 30)
    for i in range(4):
        x0 = (i + rng.uniform(0.1, 0.9)) * P / 4; w = rng.uniform(10, 22)
        dx = ((xx - x0 + P / 2) % P) - P / 2
        wid = w * (0.6 + 0.6 * np.sin(yy / rng.uniform(40, 90) + i) ** 2) + nz * 10
        near |= np.abs(dx) < wid * (1 - band * rng.uniform(0.55, 0.9))
    img[near] = ROCK_D[None, :] * (0.7 + 0.9 * rough[near])[:, None]
    rim = near & ~np.roll(near, -2, 1)
    img[rim] = _mix(TEAL_D, base, glow)[rim]
    # haengende Wurzeln und Ranken mit Leuchtknospen
    for i in range(34):
        x = rng.uniform(0, P); y = rng.uniform(0, H); L = rng.uniform(40, 150); ph = rng.uniform(0, 6.28)
        for t in range(int(L)):
            px = int(x + 6 * np.sin(t / 14.0 + ph)) % P; py = int(y + t) % H
            for k in (-1, 0, 1):
                img[py, (px + k) % P] = ROCK_D * (1.0 if k else 2.2)
            if t == int(L) - 1 or (t > 20 and rng.uniform() < 0.012):
                for dy in (-2, -1, 0, 1, 2):
                    for dx in (-2, -1, 0, 1, 2):
                        if abs(dx) + abs(dy) > 3:
                            continue
                        img[(py + dy) % H, (px + dx) % P] = TEAL_L if (dx, dy) != (0, 0) else np.array([0.85, 1.0, 0.95])
    # feine Koernung
    img *= (0.92 + 0.16 * (bay > 0.5))[..., None]
    return np.clip(img, 0, 1)


if __name__ == "__main__":
    from PIL import Image
    im = cave_bg(640, 640)
    Image.fromarray((im * 255).astype(np.uint8)).save("/tmp/cave_bg.png")


# ======================= Vordergrund-Texturen (Indizes der Vordergrund-Palette) =======================
# 1 Kontur, 2-6 Rost/Kupfer dunkel->hell, 7-8 Rankentuerkis, 9-11 Geschuetzmetall, 12 Weiss,
# 13 Magenta (Kapseln, Energie), 14 Orange-Leuchten, 15 Tuerkis-Leuchten

def _dith(a, lo, hi, t, y0, y1, x0, x1):
    for y in range(y0, y1):
        for x in range(x0, x1):
            a[y, x] = hi if t(y, x) > BAY[y % 4, x % 4] else lo


def panel_tex(seed=1, dark=False, S=64):
    """genietete Rostplatten 32x32 mit Fugen, Nieten, Rostflecken; manche mit Energieleitung oder Schlitzen"""
    rng = np.random.default_rng(seed)
    a = np.full((S, S), 3, np.int32)
    for py in range(0, S, 32):
        for px in range(0, S, 32):
            _dith(a, 3, 4, lambda y, x: 0.85 - (y - py) / 40.0, py, py + 32, px, px + 32)
            blot = rng.uniform(0, 1, (8, 8)) > 0.7
            for by in range(8):
                for bx in range(8):
                    if blot[by, bx]:
                        _dith(a, 2, 3, lambda y, x: 0.6, py + by * 4, py + by * 4 + 4, px + bx * 4, px + bx * 4 + 4)
            a[py, px:px + 32] = 5; a[py:py + 32, px] = 5                        # Lichtkante
            a[py + 31, px:px + 32] = 1; a[py:py + 32, px + 31] = 1              # Fuge
            a[py + 30, px + 1:px + 31] = 2; a[py + 1:py + 31, px + 30] = 2
            for k in range(3, 30, 6):                                          # Nieten
                for (ry, rx) in ((py + 2, px + k), (py + 28, px + k), (py + k, px + 2), (py + k, px + 28)):
                    a[ry, rx] = 6; a[ry + 1, rx] = 1
            kind = int(rng.choice(4, p=[0.4, 0.25, 0.2, 0.15]))
            if kind == 1:                                                      # Energieleitung
                y = py + 13
                a[y, px + 1:px + 31] = 1; a[y + 1, px + 1:px + 31] = 10; a[y + 2, px + 1:px + 31] = 15
                a[y + 3, px + 1:px + 31] = 12; a[y + 4, px + 1:px + 31] = 15; a[y + 5, px + 1:px + 31] = 9
                a[y + 6, px + 1:px + 31] = 1
                for x in range(px + 4, px + 30, 9):
                    a[y:y + 7, x] = 10; a[y:y + 7, x + 1] = 1
            elif kind == 2:                                                    # Lueftungsschlitze
                for y in range(py + 8, py + 24, 3):
                    a[y, px + 8:px + 24] = 1; a[y + 1, px + 8:px + 24] = 5
            elif kind == 3:                                                    # Wartungsklappe
                a[py + 9:py + 23, px + 9:px + 23] = 2
                a[py + 9, px + 9:px + 23] = 1; a[py + 9:py + 23, px + 9] = 1
                a[py + 22, px + 9:px + 23] = 5; a[py + 9:py + 23, px + 22] = 5
                a[py + 15:py + 17, px + 12:px + 15] = 14
    if dark:
        a = np.where((a >= 3) & (a <= 6), a - 1, a)
    return a


def organic_tex(seed=4, S=64, dark=False):
    """bio-mechanische Masse: verschlungene Ranken, Knoten, Leuchtknospen, Kapseln (periodisch S)"""
    rng = np.random.default_rng(seed)
    a = np.full((S, S), 1, np.int32)
    _dith(a, 1, 9, lambda y, x: 0.35, 0, S, 0, S)
    for i in range(18):
        y0 = rng.uniform(0, S); amp = rng.uniform(2, 6); fr = rng.integers(1, 3); ph = rng.uniform(0, 6.28)
        th = rng.integers(2, 4)
        for x in range(S):
            yc = y0 + amp * np.sin(2 * np.pi * fr * x / S + ph)
            for k in range(th):
                a[int(yc + k) % S, x] = 8 if k == 0 else 7
            a[int(yc + th) % S, x] = 1
    for i in range(7):                                                         # Knoten mit Leuchten
        y, x = rng.integers(0, S, 2)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                a[(y + dy) % S, (x + dx) % S] = 7
        a[y % S, x % S] = 15
    for _ in range(2):                                                         # Kapselbuendel
        y, x = rng.integers(4, S - 4, 2)
        for (dy, dx) in ((0, 0), (0, 3), (2, 1)):
            for yy in range(2):
                for xx in range(2):
                    a[(y + dy + yy) % S, (x + dx + xx) % S] = 13
            a[(y + dy) % S, (x + dx) % S] = 12
    if dark:
        a = np.where(a == 8, 7, np.where(a == 15, 8, a))
    return a


def overgrowth(a, gx0, seed=0):
    """Ranken ueber eine Oberkante drapieren (a: 16x16 Indizes, gx0 = Weltpixel x der Kachel)"""
    for x in range(16):
        gx = gx0 + x
        h = 3 + int(2 * (0.5 + 0.5 * np.sin(gx * 0.55)) + (gx * 7 % 5 == 0))
        for y in range(h):
            a[y, x] = 8 if y == 0 else (7 if y < h - 1 else 1)
        if (gx * 13) % 9 == 0:                                                 # herabhaengende Wurzel
            L = 4 + gx % 7
            for y in range(h, min(16, h + L)):
                a[y, x] = 7 if y % 3 else 1
            if h + L < 16:
                a[h + L - 1, x] = 15
        if gx % 11 == 3:
            a[0, x] = 15                                                       # Leuchtknospe
        if gx % 23 == 7 and x < 14:
            a[0, x] = 13; a[0, x + 1] = 13; a[1, x] = 12
    return a


def sunset_bg(P=640, H=640, horizon=300, seed=9):
    """Fluglevel: Industrie-Silhouetten im Abendlicht. Oberhalb der Skyline durchsichtig (Copper-Himmel).
    Rueckgabe: RGB, Maske"""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:P].astype(float)
    bay = BAY[yy.astype(int) % 4, xx.astype(int) % 4]
    img = np.zeros((H, P, 3)); mk = np.zeros((H, P), bool)
    HAZE = np.array([0.62, 0.34, 0.20]); FAR = np.array([0.36, 0.18, 0.12]); MID = np.array([0.16, 0.08, 0.07])
    NEAR = np.array([0.06, 0.04, 0.05])

    def blocks(n, ymin, ymax, wmin, wmax, col, edge):
        m = np.zeros((H, P), bool)
        for i in range(n):
            x0 = rng.uniform(0, P); w = rng.uniform(wmin, wmax); top = horizon - rng.uniform(ymin, ymax)
            dx = ((xx - x0 + P / 2) % P) - P / 2
            kind = rng.integers(0, 4)
            if kind == 0:                                   # Turm mit Antenne
                m |= (np.abs(dx) < w / 2) & (yy > top)
                m |= (np.abs(dx) < 1.2) & (yy > top - 30) & (yy <= top)
            elif kind == 1:                                 # Tank (Kuppel)
                r = w / 2
                m |= ((dx / r) ** 2 + ((yy - top - r) / r) ** 2 < 1) | ((np.abs(dx) < r) & (yy > top + r))
            elif kind == 2:                                 # Schornstein, leicht schief/zerbrochen
                m |= (np.abs(dx + (yy - top) * 0.04) < w / 5) & (yy > top - 40)
            else:                                           # Kran / Gerippe
                m |= (np.abs(dx) < 2) & (yy > top)
                m |= (dx > -2) & (dx < w * 1.5) & (np.abs(yy - top) < 2)
                m |= (np.abs(dx - w * 1.4) < 1) & (yy > top) & (yy < top + 26)
        img[m] = col * (0.85 + 0.3 * (bay[m] > 0.6))[:, None]
        ed = m & ~np.roll(m, 1, 0)
        img[ed] = edge
        return m

    # Dunst und ferne Ruinen
    haze = (yy > horizon - 40) & (yy < horizon + 20)
    img[haze] = HAZE * 0.75; mk |= haze
    mk |= blocks(30, 20, 110, 10, 34, FAR, FAR * 1.5)
    mk |= blocks(22, 10, 80, 14, 40, MID, FAR)
    # Boden: Industrieebene mit Rohren
    ground = yy >= horizon
    img[ground] = (MID * 0.9 + (NEAR - MID * 0.9) * np.clip((yy[ground] - horizon) / 160, 0, 1)[:, None])
    mk |= ground
    for i in range(6):
        y = horizon + 14 + i * 22 + rng.uniform(-4, 4)
        pipe = (np.abs(yy - y) < 3) & ground
        img[pipe] = MID * 1.6
        img[(np.abs(yy - y + 2) < 1) & ground] = FAR * 1.4
    # Rauchfahnen
    for i in range(10):
        x0 = rng.uniform(0, P); y0 = horizon - rng.uniform(60, 130)
        for t in range(60):
            cx_ = (x0 - t * 1.4) % P; cy_ = y0 - t * 0.9; r = 2 + t * 0.12
            d = (((xx - cx_ + P / 2) % P - P / 2) ** 2 + (yy - cy_) ** 2) < r * r
            d &= bay < 0.45
            img[d] = HAZE * 0.55; mk |= d
    return np.clip(img, 0, 1), mk


def sunset_sky(y):
    stops = [(0, (40, 16, 18)), (70, (96, 36, 24)), (150, (178, 82, 38)), (210, (226, 132, 64)), (256, (240, 168, 92))]
    for (ya, ca), (yb, cb) in zip(stops, stops[1:]):
        if ya <= y <= yb:
            f = (y - ya) / (yb - ya)
            return tuple(int(ca[i] + (cb[i] - ca[i]) * f) for i in range(3))


# ======================= Stage 3: Giesserei =======================
# Vordergrund-Indizes wie oben; im Giesserei-Level sind 7 (Glut dunkel) und 8 (Glut hell) umgefaerbt.

def iron_tex(seed=11, S=64, dark=False):
    """schwere Eisenplatten mit Schweissnaehten, Nieten, Russ und gluehenden Fugen"""
    rng = np.random.default_rng(seed)
    a = np.full((S, S), 9, np.int32)
    for py in range(0, S, 32):
        for px in range(0, S, 32):
            _dith(a, 9, 10, lambda y, x: 0.75 - (y - py) / 36.0, py, py + 32, px, px + 32)
            for by in range(8):
                for bx in range(8):
                    if rng.uniform() < 0.25:                                   # Russflecken
                        _dith(a, 1, 9, lambda y, x: 0.45, py + by * 4, py + by * 4 + 4, px + bx * 4, px + bx * 4 + 4)
            a[py, px:px + 32] = 11; a[py:py + 32, px] = 10
            a[py + 31, px:px + 32] = 1; a[py:py + 32, px + 31] = 1
            for k in range(4, 30, 8):
                for (ry, rx) in ((py + 3, px + k), (py + 27, px + k)):
                    a[ry, rx] = 11; a[ry + 1, rx] = 1
            if rng.uniform() < 0.35:                                           # gluehende Schweissnaht
                y = py + int(rng.integers(8, 24))
                a[y, px + 2:px + 30] = 7
                a[y, px + 6:px + 26:3] = 8
            if rng.uniform() < 0.3:                                            # Warnstreifen
                y = py + 12
                for x in range(px + 2, px + 30):
                    a[y:y + 4, x] = 14 if ((x + y) // 3) % 2 else 1
    if dark:
        a = np.where(a == 10, 9, np.where(a == 11, 10, a))
    return a


def brick_tex(seed=12, S=32, dark=False):
    """Ofenmauer: Schamottsteine, Fugen gluehen stellenweise"""
    rng = np.random.default_rng(seed)
    a = np.full((S, S), 3, np.int32)
    for row in range(S // 8):
        off = 8 if row % 2 else 0
        y0 = row * 8
        _dith(a, 2, 3, lambda y, x: 0.35, y0, y0 + 8, 0, S)
        a[y0 + 1, :] = 4
        a[y0 + 7, :] = 1
        for x in range(off, S + off, 16):
            a[y0:y0 + 8, x % S] = 1
        if rng.uniform() < 0.5 and not dark:
            x = int(rng.integers(0, S - 6))
            a[y0 + 7, x:x + 6] = 7
            a[y0 + 7, x + 2] = 8
    return a


def molten(gx0):
    """Schmelze (16x16): hell gluehende Oberflaeche mit Blasen, unten dunkler"""
    a = np.zeros((16, 16), np.int32)
    for y in range(16):
        for x in range(16):
            gx = gx0 + x
            wave = int(1.5 + 1.5 * np.sin(gx * 0.5))
            if y < wave:
                continue
            t = (y - wave) / 10.0 + 0.25 * np.sin(gx * 0.9 + y)
            a[y, x] = 12 if t < 0.05 else (8 if t < 0.25 else (14 if t < 0.55 else (7 if t < 0.9 else 13)))
    for x in range(16):                                                       # Blasen
        if (gx0 + x) % 7 == 3:
            a[6, x] = 8; a[5, x] = 12
    return a


def rim(a, gx0):
    """Oberkante in der Giesserei: Stahlkante mit Warnstreifen statt Ranken"""
    a[0, :] = 11
    for x in range(16):
        a[1:3, x] = 14 if ((gx0 + x) // 3) % 2 else 1
    a[3, :] = 1
    return a


def foundry_bg(P=640, H=640, seed=21):
    """Hintergrund Giesserei: riesige Zahnraeder, Rohre, Kessel, Glut von unten, Dampf (RGB, ganz deckend)"""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:P].astype(float)
    bay = BAY[yy.astype(int) % 4, xx.astype(int) % 4]
    BASE = np.array([0.05, 0.03, 0.04]); WARM = np.array([0.42, 0.14, 0.05]); HOT = np.array([0.95, 0.48, 0.12])
    MET = np.array([0.14, 0.11, 0.12]); MET_L = np.array([0.46, 0.32, 0.26])
    glow = np.clip(((yy % 320) - 140) / 180.0, 0, 1) ** 1.5
    img = BASE + (WARM - BASE) * glow[..., None]
    # Zahnraeder
    for i in range(5):
        cx = (i + rng.uniform(0.2, 0.8)) * P / 5; cy = rng.uniform(60, 220); R = rng.uniform(55, 110)
        for base_y in (0, 320):
            dx = ((xx - cx + P / 2) % P) - P / 2; dy = yy - (cy + base_y)
            r = np.hypot(dx, dy); ang = np.arctan2(dy, dx)
            teeth = R + 7 * (np.sin(ang * 14) > 0.2)
            body = (r < teeth) & (r > R * 0.32)
            spokes = (np.abs(np.sin(ang * 3)) < 0.18) & (r < R)
            hub = r < R * 0.2
            g = (body & ~((r < R * 0.82) & (r > R * 0.35) & ~spokes)) | hub
            col = MET + (MET_L - MET) * np.clip(-dy / R * 0.5 + 0.5, 0, 1)[..., None]
            img[g] = col[g] + (WARM * 0.5 * glow[..., None])[g]
            lit = g & (r > teeth - 3) & (dy > 0)                                # Glutlicht an der Unterkante
            img[lit] = (HOT * 0.55)
    # Rohre waagerecht und senkrecht
    for i in range(3):
        y = rng.uniform(20, 300); th = rng.uniform(5, 9)
        for base_y in (0, 320):
            p = np.abs(yy - y - base_y) < th
            shade = 1 - np.abs(yy - y - base_y) / th
            img[p] = (MET + (MET_L - MET) * shade[..., None])[p]
            for x0 in np.arange(rng.uniform(0, 60), P, 64):                     # Flansche
                f = p & (np.abs(xx - x0) < 2)
                img[f] = MET_L * 1.2
    for i in range(2):
        x = rng.uniform(0, P); th = rng.uniform(4, 7)
        p = np.abs(((xx - x + P / 2) % P) - P / 2) < th
        img[p] = (MET + (MET_L - MET) * (1 - np.abs(((xx - x + P / 2) % P) - P / 2) / th)[..., None])[p]
    # Druckkessel: stehende Zylinder mit Kuppel und Manometer
    for i in range(3):
        x = (i + rng.uniform(0.2, 0.8)) * P / 3; w = rng.uniform(26, 40); top = rng.uniform(150, 200)
        for base_y in (0, 320):
            dx = ((xx - x + P / 2) % P) - P / 2
            body = (np.abs(dx) < w) & (yy > top + base_y) & (yy < 300 + base_y)
            dome = ((dx / w) ** 2 + ((yy - top - base_y) / (w * 0.6)) ** 2 < 1)
            k = body | dome
            sh = np.clip(0.5 - dx / w * 0.5, 0, 1)
            img[k] = (MET + (MET_L - MET) * sh[..., None])[k]
            band = k & (np.abs((yy - base_y - top) % 28 - 14) < 1.5)
            img[band] = MET_L * 1.15
            gauge = (dx ** 2 + (yy - top - base_y - 30) ** 2) < 25
            img[gauge] = np.array([0.85, 0.80, 0.70])
    # Glut-Fenster der Oefen unten
    for i in range(8):
        x = rng.uniform(0, P)
        for base_y in (0, 320):
            win = (np.abs(((xx - x + P / 2) % P) - P / 2) < 9) & (np.abs(yy - 270 - base_y) < 14)
            img[win] = HOT * (0.75 + 0.3 * (bay[win] > 0.5))[:, None]
    # Dampf
    for i in range(12):
        x0 = rng.uniform(0, P); y0 = rng.uniform(60, 280)
        for base_y in (0, 320):
            d = (((xx - x0 + P / 2) % P - P / 2) ** 2 / 400 + (yy - y0 - base_y) ** 2 / 900) < 1
            d &= bay < 0.35
            img[d] = img[d] * 0.5 + np.array([0.35, 0.30, 0.30]) * 0.5
    img *= (0.93 + 0.14 * (bay > 0.5))[..., None]
    return np.clip(img, 0, 1)


def lab_bg(P=640, H=640, seed=33):
    """Hintergrund Tiefenlabor: Wasser hinter Panzerglas, Zuchtroehren mit schwebenden Gestalten,
    Stahlrahmen, aufsteigende Blasen, Lichtkegel von oben (RGB, ganz deckend, 320 hoch gekachelt)"""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:P].astype(float)
    bay = BAY[yy.astype(int) % 4, xx.astype(int) % 4]
    y2 = yy % 320
    DEEP = np.array([0.01, 0.05, 0.10]); MID = np.array([0.03, 0.20, 0.28]); LITE = np.array([0.10, 0.46, 0.50])
    t = np.clip(1 - y2 / 320.0 + (bay - 0.5) * 0.10, 0, 1)
    img = DEEP + (MID - DEEP) * t[..., None]
    for i in range(4):                                           # Lichtkegel
        cx = (i + rng.uniform(0.2, 0.8)) * P / 4
        dx = ((xx - cx + P / 2) % P) - P / 2
        beam = np.clip(1 - np.abs(dx - (y2 - 160) * 0.25) / (18 + y2 * 0.12), 0, 1) * np.clip(1 - y2 / 300, 0, 1)
        img += (LITE - MID)[None, None] * (beam * 0.55)[..., None]
    for i in range(5):                                           # Tentakel-Silhouetten im Wasser
        cx = rng.uniform(0, P); amp = rng.uniform(10, 26); ph = rng.uniform(0, 6)
        for base_y in (0, 320):
            dx = ((xx - cx - amp * np.sin((yy - base_y) / 34.0 + ph) + P / 2) % P) - P / 2
            wdt = 2 + (y2 / 320.0) * 7
            tn = (np.abs(dx) < wdt) & (y2 > 60)
            img[tn] = img[tn] * 0.45
    GL = np.array([0.20, 0.62, 0.66]); MET = np.array([0.07, 0.11, 0.16]); MET_L = np.array([0.26, 0.36, 0.44])
    for i in range(4):                                           # Zuchtroehren
        cx = (i + 0.5) * P / 4 + rng.uniform(-20, 20); rw = rng.uniform(22, 30)
        dx = ((xx - cx + P / 2) % P) - P / 2
        for base_y in (0, 320):
            top, bot = base_y + 70, base_y + 250
            tube = (np.abs(dx) < rw) & (yy > top) & (yy < bot)
            shade = 1 - (dx / rw) ** 2
            col = img * 0.6 + GL[None, None] * 0.30 * shade[..., None]
            img[tube] = col[tube]
            hl = tube & (np.abs(dx + rw * 0.55) < 2.2)
            img[hl] = img[hl] + 0.22
            body = ((dx / (rw * 0.38)) ** 2 + ((yy - (top + bot) / 2) / 48.0) ** 2) < 1     # Gestalt in der Roehre
            img[body & tube] = img[body & tube] * 0.35
            for (a, b) in ((top - 12, top), (bot, bot + 14)):                               # Sockel und Deckel
                cap = (np.abs(dx) < rw + 5) & (yy >= a) & (yy < b)
                cs = MET + (MET_L - MET) * np.clip(1 - np.abs(dx) / (rw + 5), 0, 1)[..., None]
                img[cap] = cs[cap]
    for base_y in (0, 320):                                      # Stahlrahmen mit Nieten
        for (a, b) in ((base_y + 0, base_y + 10), (base_y + 300, base_y + 320)):
            fr = (yy >= a) & (yy < b)
            img[fr] = MET + (MET_L - MET) * 0.4
            img[fr & (xx.astype(int) % 32 == 8) & ((yy - a).astype(int) == 4)] = MET_L
    for i in range(140):                                         # Blasen
        x, y = int(rng.uniform(0, P)), int(rng.uniform(0, H))
        img[y, x] = img[y, x] + 0.35
        if rng.uniform() < 0.3 and 0 < x < P - 1 and 0 < y < H - 1:
            img[y - 1, x] += 0.2; img[y, x + 1] += 0.2
    return np.clip(img, 0, 1)


# =============================================================================
#  Stil der Zielbilder (0.37): klare, harte Flaechen statt Rauschen - genietete Platten mit
#  Lichtkante oben/links, Schattenkante unten/rechts, wenige gezielte Details.
# =============================================================================
def plate_tex(ramp, seed=1, S=64, dark=False, pw=32, ph=32):
    """ramp = (Kontur, Schatten, Flaeche, Licht, Glanz) als Palettenindizes"""
    o, sh, mid, li, gl = ramp
    if dark:
        mid, li, gl = sh, mid, li
    rng = np.random.default_rng(seed)
    a = np.full((S, S), mid, np.int32)
    for py in range(0, S, ph):
        for px in range(0, S, pw):
            k = (0.9, 0.1, 0.45, 0.9)[((py // ph) * 2 + px // pw + seed) % 4]     # ruhig: 2 glatt, 1 Schlitze, 1 Naht
            a[py, px:px + pw] = gl; a[py + 1, px:px + pw] = li          # Lichtkante oben
            a[py:py + ph, px] = li
            a[py + ph - 1, px:px + pw] = o; a[py + ph - 2, px + 1:px + pw] = sh
            a[py:py + ph, px + pw - 1] = o; a[py + 1:py + ph, px + pw - 2] = sh
            for (ry, rx) in ((py + 4, px + 4), (py + 4, px + pw - 6), (py + ph - 7, px + 4), (py + ph - 7, px + pw - 6)):
                a[ry, rx] = gl; a[ry, rx + 1] = li; a[ry + 1, rx] = li; a[ry + 1, rx + 1] = o      # Niete 2x2
            if k < 0.22:                                                 # Lueftungsschlitze
                for y in range(py + 11, py + ph - 10, 4):
                    a[y, px + 9:px + pw - 9] = o; a[y + 1, px + 9:px + pw - 9] = li
            elif k < 0.40:                                               # eingelassenes Feld
                a[py + 9:py + ph - 9, px + 9:px + pw - 9] = sh
                a[py + 9, px + 9:px + pw - 9] = o; a[py + 9:py + ph - 9, px + 9] = o
                a[py + ph - 10, px + 9:px + pw - 9] = li
            elif k < 0.52:                                               # Schweissnaht quer
                y = py + ph // 2
                a[y, px + 2:px + pw - 2] = sh; a[y + 1, px + 2:px + pw - 2] = li
            # weiche Abdunklung der unteren Haelfte (grobes Raster, ruhig)
            for y in range(py + ph // 2 + 2, py + ph - 2):
                for x in range(px + 2, px + pw - 2):
                    if a[y, x] == mid and (x + y) % 2 == 0 and (y % 4 < 2):
                        a[y, x] = sh if not dark else mid
    return a


def girder_rim(a, gx0, ramp):
    """Oberkante: Traegerflansch mit Nietenreihe und Schattenfuge"""
    o, sh, mid, li, gl = ramp
    a[0, :] = gl; a[1, :] = li; a[2:5, :] = mid; a[5, :] = sh; a[6, :] = o
    for x in range(16):
        if (gx0 + x) % 8 == 3:
            a[3, x] = gl
        if (gx0 + x) % 8 == 4:
            a[3, x] = o
    return a


STEEL = (1, 9, 10, 11, 12)
RUST = (1, 2, 3, 4, 5)


def foundry_bg2(P=640, H=640, seed=21):
    """Hintergrund Giesserei nach Zielbild: fast schwarze Halle, riesige Zahnraeder als ruhige Silhouetten,
    dicke Rohre, Fachwerktraeger, Ketten; unten warmer Glutschein mit Funken. Flaechig, kaum Rasterung."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:P].astype(float)
    y2 = yy % 320
    C0 = np.array([0.030, 0.030, 0.055]); C1 = np.array([0.075, 0.045, 0.050]); C2 = np.array([0.20, 0.075, 0.035])
    t = np.clip((y2 - 150) / 170.0, 0, 1)
    band = np.floor(t * 6) / 6.0                                         # klare Stufen statt Rauschen
    img = C0 + (C1 - C0) * np.clip(y2 / 200, 0, 1)[..., None]
    img = img + (C2 - C1) * band[..., None]
    G_D = np.array([0.085, 0.055, 0.055]); G_M = np.array([0.150, 0.090, 0.075]); G_L = np.array([0.250, 0.150, 0.105])
    wrap = lambda d: ((d + P / 2) % P) - P / 2
    gears = [(110, 150, 118, 16), (360, 210, 92, 14), (545, 110, 74, 12), (250, 60, 46, 10)]
    for (cx, cy, R, nt) in gears:
        for by in (0, 320):
            dx = wrap(xx - cx); dy = yy - (cy + by)
            r = np.hypot(dx, dy); ang = np.arctan2(dy, dx)
            tooth = (np.cos(ang * nt) > 0.25)
            outer = r < (R + 9 * tooth)
            ring = outer & (r > R * 0.78)
            hub = r < R * 0.26
            spoke = (r < R * 0.80) & (np.abs(np.sin(ang * 3)) < 0.16)
            g = ring | hub | spoke
            img[g] = G_M
            img[g & (r > R * 0.78) & (r < R * 0.83)] = G_D                # Innenkante
            img[hub & (r > R * 0.20)] = G_D
            img[r < R * 0.07] = C0
            edge = g & ~np.roll(g, 1, 0) & (dy < 0)                      # Lichtkante oben
            img[edge] = G_L
            low = g & ~np.roll(g, -1, 0)
            img[low] = G_D
    S_D = np.array([0.055, 0.065, 0.095]); S_M = np.array([0.105, 0.125, 0.170]); S_L = np.array([0.210, 0.250, 0.320])
    for (py, th) in ((92, 11), (236, 8)):                                # Rohre
        for by in (0, 320):
            d = yy - (py + by)
            p = np.abs(d) < th
            img[p] = S_M
            img[p & (d < -th * 0.35)] = S_L * 0.8
            img[p & (np.abs(d + th * 0.6) < 1)] = S_L
            img[p & (d > th * 0.35)] = S_D
            fl = (np.abs(d) < th + 3) & (((xx + py) % 96) < 6)           # Flansche
            img[fl] = S_M; img[fl & (((xx + py) % 96) < 1)] = S_L; img[fl & (((xx + py) % 96) >= 5)] = S_D
    for cx in (40, 300, 470):                                            # Fachwerkstuetzen
        dx = wrap(xx - cx)
        col = (np.abs(np.abs(dx) - 14) < 2.2)
        cross = (np.abs(dx) < 14) & ((np.abs(((yy + dx) % 28) - 14) < 1.6) | (np.abs(((yy - dx) % 28) - 14) < 1.6))
        img[cross] = S_D; img[col] = S_M
        img[col & (np.abs(dx + 14) < 0.8)] = S_L * 0.8
    for cx in (190, 420, 600):                                           # Ketten
        dx = wrap(xx - cx)
        link = (np.abs(dx) < 3) & ((y2 % 10) < 7) & (y2 < 150 + (cx % 60))
        hole = (np.abs(dx) < 1) & ((y2 % 10) > 1) & ((y2 % 10) < 5)
        img[link & ~hole] = S_M
        img[link & ~hole & (dx < -1.5)] = S_L * 0.8
    HOT = np.array([1.0, 0.55, 0.12])
    for _ in range(170):                                                 # Funken ueber der Glut
        x = int(rng.uniform(0, P)); y = int(320 - rng.uniform(0, 1) ** 2 * 150)
        for by in (0, 320):
            if 0 <= y + by - 1 < H:
                img[y + by - 1, x] = HOT if rng.uniform() < 0.6 else HOT * 0.6
    return np.clip(img, 0, 1)


# =============================================================================
# 0.59 Stage 5 "Shattered Belt": Asteroidenfels und Kristallfels (periodisch 64 x 64, Palettenindizes)
# =============================================================================
#  0.64 Grafik-Feinschliff (soleil0815: "so viel Detail und Liebe wie bei den Klassikern"):
#  Platten mit Verlauf (geordnetes Raster zwischen den Rampenstufen), Fase mit Glanzkante,
#  dreistufige Nieten mit Schlagschatten, Kratzer, Rostfahnen unter Nieten und Kanten.
# =============================================================================
BAY8 = np.array([[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26], [12, 44, 4, 36, 14, 46, 6, 38],
                 [60, 28, 52, 20, 62, 30, 54, 22], [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
                 [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]]) / 64.0 + 1 / 128


def _rq(v, ramp, y, x):
    """Helligkeit v (0..1) auf die Rampe mit 8x8-Raster"""
    n = len(ramp) - 1
    f = np.clip(v, 0, 1) * n
    i = np.floor(f).astype(int)
    t = f - i
    i = np.where(t > BAY8[y % 8, x % 8], i + 1, i)
    return np.asarray(ramp)[np.clip(i, 0, n)]


def plate_tex2(ramp, seed=1, S=64, dark=False, pw=32, ph=32, rust=None, grime=True):
    """ramp: dunkel -> hell (5-6 Indizes). Rueckgabe Indexbild S x S (Periode S)."""
    rng = np.random.default_rng(seed + (101 if dark else 0))
    yy, xx = np.mgrid[0:S, 0:S]
    v = np.zeros((S, S))
    edge = np.zeros((S, S), int)       # 0 Flaeche, 1 Licht, 2 Glanz, 3 Schatten, 4 Kontur
    sh = 0.50 if dark else 1.0
    for py in range(0, S, ph):
        for px in range(0, S, pw):
            ly, lx = yy[py:py + ph, px:px + pw] - py, xx[py:py + ph, px:px + pw] - px
            kind = rng.integers(0, 5)
            base = 0.46 - 0.30 * (ly / ph) + 0.08 * (1 - lx / pw)            # Licht von oben links
            base += rng.uniform(-0.04, 0.04)
            # breite Glanzbahn schraeg ueber die Platte
            d = (lx + ly * 0.7) / (pw + ph * 0.7)
            base += 0.14 * np.exp(-((d - 0.30) / 0.07) ** 2)
            if kind == 0:              # eingelassenes Feld mit eigener Fase
                inn = (ly > 6) & (ly < ph - 7) & (lx > 6) & (lx < pw - 7)
                base = np.where(inn, base - 0.16 + 0.10 * (ly - 6) / ph, base)
            v[py:py + ph, px:px + pw] = base * sh
            e = edge[py:py + ph, px:px + pw]
            e[0, :] = 2; e[1, :] = 1; e[:, 0] = 1; e[1:, 1] = np.where(e[1:, 1] == 0, 1, e[1:, 1])
            e[0, 0] = 2
            e[ph - 1, :] = 4; e[ph - 2, 1:] = 3; e[:, pw - 1] = 4; e[1:ph - 1, pw - 2] = 3
            if kind == 0:
                e[6, 6:pw - 7] = 4; e[6:ph - 7, 6] = 4
                e[7:ph - 7, 7] = 3; e[7, 7:pw - 7] = 3
                e[ph - 7, 7:pw - 6] = 1; e[7:ph - 6, pw - 7] = 1
            elif kind == 1:            # Lueftungsschlitze mit Tiefe
                for y in range(9, ph - 9, 4):
                    e[y, 8:pw - 8] = 4; e[y + 1, 8:pw - 8] = 3; e[y + 2, 8:pw - 8] = 1
            elif kind == 2:            # Schweissnaht
                y = ph // 2 + rng.integers(-3, 3)
                e[y, 2:pw - 2] = 3; e[y + 1, 2:pw - 2] = 1
                for x in range(3, pw - 3, 3):
                    e[y, x] = 1
            elif kind == 3 and ph >= 32:   # Typenschild mit Kennzeichen (grosse Platten: Warnstreifen waeren zu laut)
                e[ph - 13, 8:pw - 8] = 4; e[ph - 8, 8:pw - 8] = 1; e[ph - 13:ph - 7, 8] = 4; e[ph - 13:ph - 7, pw - 9] = 1
                for x in range(10, pw - 10, 3):
                    e[ph - 11, x] = 2; e[ph - 10, x + 1] = 3
            elif kind == 3:            # Warnstreifen
                if rng.random() < 0.5:
                    for y in range(ph - 12, ph - 7):
                        for x in range(6, pw - 6):
                            e[y, x] = 4 if ((x + y) // 3) % 2 else 2
                    e[ph - 13, 5:pw - 5] = 4; e[ph - 7, 5:pw - 5] = 1
            # Nieten 3x3: Glanzpunkt, Koerper, Schlagschatten unten rechts
            for (ry, rx) in ((3, 3), (3, pw - 6), (ph - 7, 3), (ph - 7, pw - 6)):
                e[ry, rx:rx + 2] = 2; e[ry + 1, rx] = 1; e[ry + 1, rx + 1] = 0
                e[ry + 2, rx + 1:rx + 3] = 4; e[ry + 1, rx + 2] = 3
            # Kratzer (helle Linien mit dunklem Saum)
            for _ in range(rng.integers(1, 4)):
                sx, sy = rng.integers(4, pw - 10), rng.integers(4, ph - 8)
                L = rng.integers(3, 8); dy = rng.choice([0, 1])
                for t in range(L):
                    yk, xk = sy + (t * dy) // 2, sx + t
                    if 2 < yk < ph - 3 and 2 < xk < pw - 3 and e[yk, xk] == 0:
                        e[yk, xk] = 1
                        if e[yk + 1, xk] == 0:
                            e[yk + 1, xk] = 3
    # Kanten gegen die Flaeche
    a = _rq(v, ramp[1:-1], yy, xx)
    up = 1 if dark else 0              # tiefe Waende: Kanten eine Stufe dunkler, damit sie zuruecktreten
    a = np.where(edge == 1, ramp[-2 - up], a)
    a = np.where(edge == 2, ramp[-1 - up], a)
    a = np.where(edge == 3, ramp[1], a)
    a = np.where(edge == 4, ramp[0], a)
    if rust is not None and grime:     # Rostfahnen unter Nieten/Kanten (Rasterstreifen nach unten)
        for _ in range(S // 6):
            x = rng.integers(2, S - 2); y = rng.integers(0, S - 10)
            L = rng.integers(4, 12)
            for t in range(L):
                yk = (y + t) % S
                if edge[yk, x] in (0, 1) and BAY8[yk % 8, x % 8] < 0.75 - t / L * 0.6:
                    a[yk, x] = rust[0] if t % 3 else rust[1]
    return a.astype(np.int32)


def plate_rim2(a, gx0, ramp, moss=None):
    """Oberkante: Flansch mit Glanz, Nietenreihe, Schattenfuge; optional Moos/Bewuchs"""
    r = list(ramp)
    a[0, :] = r[-1]; a[1, :] = r[-2]; a[2, :] = r[-3]; a[3, :] = r[-3]; a[4, :] = r[-4]; a[5, :] = r[1]; a[6, :] = r[0]
    for x in range(16):
        g = gx0 + x
        if g % 8 == 3:
            a[2, x] = r[-1]; a[3, x] = r[-2]
        if g % 8 == 4:
            a[3, x] = r[0]; a[2, x] = r[-2]
        if (g * 7) % 5 == 0:
            a[1, x] = r[-1]
    if moss is not None:
        for x in range(16):
            g = gx0 + x
            h = ((g % 32) * 2654435761 >> 7) % 7
            if h < 3:
                a[0, x] = moss[1]
                if h == 0:
                    a[1, x] = moss[0]
    return a


def _shade_ramp(cols, t):
    """t (0..1) linear durch eine Farbliste"""
    cols = np.asarray(cols, float)
    n = len(cols) - 1
    f = np.clip(t, 0, 1) * n
    i = np.clip(np.floor(f).astype(int), 0, n - 1)
    w = (f - i)[..., None]
    return cols[i] * (1 - w) + cols[i + 1] * w


def _odith(img, levels=10):
    """grobes geordnetes Raster: die Verlaeufe zerfallen beim Herunterrechnen in saubere Rasterstufen"""
    H_, W_ = img.shape[:2]
    yy, xx = np.mgrid[0:H_, 0:W_]
    b = BAY8[yy % 8, xx % 8][..., None] - 0.5
    return np.clip(np.round(img * levels + b) / levels, 0, 1)


def palettize(img, pal, spread=0.06):
    """Handpalette mit geordnetem Raster (wie gepixelt): jedes Pixel auf die naechste Palettenfarbe nach Rasterversatz"""
    pal = np.asarray(pal, float)
    H_, W_ = img.shape[:2]
    yy, xx = np.mgrid[0:H_, 0:W_]
    b = (BAY8[yy % 8, xx % 8] - 0.5)[..., None] * spread
    q = np.clip(img, 0, 1) + b
    out = np.empty_like(img)
    for y0 in range(0, H_, 64):
        blk = q[y0:y0 + 64]
        d = ((blk[:, :, None, :] - pal[None, None]) ** 2).sum(-1)
        out[y0:y0 + 64] = pal[d.argmin(-1)]
    return out


def boulder_tex(ramp=(1, 2, 3, 4, 5, 6), seed=61, S=32, dark=False, n=4):
    """0.68 Runde Felsbrocken wie in Turrican 3 (soleil0815: 'alles zu kantig'): dicht gepackte Steine,
    jeder als Kuppel schattiert (Licht oben links, Glanzfleck, dunkle Unterkante), tiefe Fugen dazwischen.
    Periode S (32: passt in die 256 Kacheln)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:S, 0:S].astype(float)
    g = int(round(n ** 0.5))
    pts = []
    for i in range(g):
        for j in range(g):
            pts.append(((i + 0.5 + rng.uniform(-0.28, 0.28)) * S / g, (j + 0.5 + rng.uniform(-0.28, 0.28)) * S / g,
                        rng.uniform(0.85, 1.15)))
    d1 = np.full((S, S), 1e9); d2 = np.full((S, S), 1e9); idx = np.zeros((S, S), int); cen = np.zeros((S, S, 2))
    for k, (px, py, w) in enumerate(pts):
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                d = np.hypot(xx - px - ox, yy - py - oy) / w
                closer = d < d1
                d2 = np.where(closer, d1, np.minimum(d2, d))
                cen[closer] = np.stack([px + ox, py + oy], -1)[None, None] if False else np.array([px + ox, py + oy])
                idx = np.where(closer, k, idx)
                d1 = np.where(closer, d, d1)
    edge = d2 - d1                                   # Abstand zur Fuge
    rad = S / g * 0.55
    gap = (edge < 1.3) | (d1 > rad)           # runde Steine: an den Ecken bleibt die Fuge offen
    dx = (xx - cen[..., 0]) / rad; dy = (yy - cen[..., 1]) / rad
    rr = np.clip(dx * dx + dy * dy, 0, 1)
    nz = np.sqrt(1 - rr * 0.85)
    lam = np.clip((-0.55 * dx - 0.75 * dy + 0.65 * nz) / 1.25, 0, 1)
    rim = np.clip(np.minimum(edge / 4.0, (rad - d1) / 3.5), 0, 1)   # zur Fuge hin abdunkeln (Rundung)
    tone = lam * (0.35 + 0.65 * rim)
    var = np.array([rng.uniform(-0.08, 0.08) for _ in pts])[idx]
    tone = np.clip(tone + var, 0, 1) * (0.62 if dark else 1.0)
    r = list(ramp)
    levels = r[1:]
    f = tone * (len(levels) - 1)
    i0 = np.floor(f).astype(int)
    b4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32
    fr = f - i0                                      # nur im Uebergang rastern, sonst saubere Flaechen
    thr = 0.5 + (b4[yy.astype(int) % 4, xx.astype(int) % 4] - 0.5) * 0.45
    i0 = np.where(fr > thr, i0 + 1, i0)
    a = np.asarray(levels)[np.clip(i0, 0, len(levels) - 1)]
    # Glanzfleck oben links auf jedem Stein
    spec = (dx + 0.45) ** 2 + (dy + 0.5) ** 2 < 0.035
    a = np.where(spec & ~gap & (rim > 0.5) & (not dark), r[-1], a)
    a = np.where(gap, r[0], a)
    a = np.where(~gap & (rim < 0.3) & (dy > 0.05), r[1], a)   # Schattenkante unten
    return a.astype(np.int32)


def boulder_rim(a, gx0, ramp=(1, 2, 3, 4, 5, 6), moss=None):
    """Oberkante aus runden Steinen: heller Grat, darueber haengendes Moos in Bueschen"""
    r = list(ramp)
    top = a[0:3].copy()
    a[0] = np.where(a[0] == r[0], r[0], r[-1])
    a[1] = np.where(a[1] == r[0], r[0], np.maximum(a[1], r[-2]))
    if moss is not None:
        for x in range(16):
            g = (gx0 + x) % 32
            h = ((g * 2654435761) >> 9) % 5
            if h < 3:
                a[0, x] = moss[1]
                if h < 2:
                    a[1, x] = moss[1] if h == 0 else moss[0]
                if h == 0:
                    a[2, x] = moss[0]
    return a
