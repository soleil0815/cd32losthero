"""The Lost Hero - Kachel-Grafiken: Vordergrund (Autotiling) und Hintergrund (periodisch)."""
import numpy as np
from math import pi

EMPTY, ROCK, PLAT, BREAK, METAL = 0, 1, 2, 3, 4
F_SOLID, F_ONEWAY, F_BREAK = 1, 2, 4

BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def R(*c):
    return np.array(c, float) / 255


def ramp(mat, t, b, dith=0.35):
    idx = np.clip(np.round(t * (len(mat) - 1) + (b - 0.5) * dith), 0, len(mat) - 1).astype(int)
    return mat[idx]


def pnoise(h, w, cx, cy, seed):
    """periodische Value-Noise: cx x cy Gitterzellen ueber w x h"""
    g = np.random.default_rng(seed).random((cy, cx))
    y = np.arange(h) * cy / h; x = np.arange(w) * cx / w
    y0 = np.floor(y).astype(int); x0 = np.floor(x).astype(int)
    fy = y - y0; fx = x - x0
    fy = (fy * fy * (3 - 2 * fy))[:, None]; fx = (fx * fx * (3 - 2 * fx))[None, :]
    y1 = (y0 + 1) % cy; x1 = (x0 + 1) % cx; y0 %= cy; x0 %= cx
    a = g[y0][:, x0]; b = g[y0][:, x1]; c = g[y1][:, x0]; d = g[y1][:, x1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def pfbm(h, w, cx, cy, seed, oct=4):
    s = 0; a = 1; t = 0
    for o in range(oct):
        s = s + a * pnoise(h, w, cx * 2 ** o, cy * 2 ** o, seed + o); t += a; a *= 0.5
    return s / t


def worley_periodic(size, n, seed):
    rng = np.random.default_rng(seed)
    pts = rng.uniform(0, size, (n, 2))
    yy, xx = np.mgrid[0:size, 0:size] + 0.5
    best = np.full((size, size, 2), 1e9); cid = np.zeros((size, size), int)
    vec = np.zeros((size, size, 2))
    for i, (px, py) in enumerate(pts):
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                dx = xx - (px + ox); dy = yy - (py + oy)
                d = np.hypot(dx, dy)
                closer = d < best[..., 0]
                best[..., 1] = np.where(closer, best[..., 0], np.minimum(best[..., 1], d))
                best[..., 0] = np.where(closer, d, best[..., 0])
                vec[..., 0] = np.where(closer, dx, vec[..., 0]); vec[..., 1] = np.where(closer, dy, vec[..., 1])
    return best[..., 0], best[..., 1], vec


LV = np.array([-0.55, -0.7, 0.45]); LV /= np.linalg.norm(LV)
RV = np.array([0.95, -0.15, 0.2]); RV /= np.linalg.norm(RV)
SUN = np.array([1.0, 0.55, 0.28])
ROCKR = R((10, 6, 18), (28, 14, 30), (56, 26, 40), (92, 46, 50), (138, 76, 64), (190, 116, 82), (240, 170, 110))
MOSS = R((4, 30, 34), (8, 70, 60), (24, 120, 80), (70, 180, 100), (150, 230, 130), (220, 255, 190))
METALR = R((14, 14, 26), (40, 44, 62), (78, 86, 110), (130, 140, 165), (190, 200, 220), (245, 248, 255))


def rock_texture(seed=3, bright=1.0, crystal=False):
    S = 64
    d1, d2, vec = worley_periodic(S, 14, seed)
    e = np.clip(d1 / ((d1 + d2) / 2 + 1e-6), 0, 0.999)
    vl = np.hypot(vec[..., 0], vec[..., 1]) + 1e-6
    nx = vec[..., 0] / vl * e; ny = vec[..., 1] / vl * e; nz = np.sqrt(1 - e * e)
    diff = np.clip(nx * LV[0] + ny * LV[1] + nz * LV[2], 0, 1)
    n = pfbm(S, S, 8, 8, seed + 9, 3)
    b = BAY[np.mgrid[0:S, 0:S][0] % 4, np.mgrid[0:S, 0:S][1] % 4]
    t = np.clip((0.05 + diff * 0.75 + (n - 0.5) * 0.35) * bright, 0, 1)
    c = ramp(ROCKR, t, b)
    rim = np.clip(nx * RV[0] + ny * RV[1] + nz * RV[2], 0, 1) ** 2 * (1 - nz)
    c = c + (rim * 0.45)[..., None] * SUN
    crack = (d2 - d1) < 1.1
    c[crack] = ROCKR[0]
    if crystal:
        c[crack] = (0.45, 0.9, 1.0)
    return np.clip(c, 0, 1)


def build_fg(m):
    """Autotiling: liefert Kachelbilder (rgb, Maske), Karte (Indizes), Flags je Kachel"""
    TH, TW = m.shape
    tex = rock_texture(3)
    deep = rock_texture(3, bright=0.55)
    crys = rock_texture(7, crystal=True)
    rng = np.random.default_rng(11)
    tiles = [(np.zeros((16, 16, 3)), np.zeros((16, 16), bool))]
    flags = [0]
    key2idx = {}
    tmap = np.zeros((TH, TW), np.int32)
    b16 = BAY[np.mgrid[0:16, 0:16][0] % 4, np.mgrid[0:16, 0:16][1] % 4]

    def opaque_solid(v):
        return v in (ROCK, BREAK, METAL)

    def add(key, maker, fl):
        if key not in key2idx:
            c, mk = maker()
            key2idx[key] = len(tiles); tiles.append((c, mk)); flags.append(fl)
        return key2idx[key]

    for ty in range(TH):
        for tx in range(TW):
            v = m[ty, tx]
            if v == EMPTY:
                continue

            def nb(dx, dy):
                x, y = tx + dx, ty + dy
                if x < 0 or x >= TW or y < 0 or y >= TH:
                    return True
                return opaque_solid(m[y, x])
            exp = (0 if nb(0, -1) else 1) | (0 if nb(0, 1) else 2) | (0 if nb(-1, 0) else 4) | (0 if nb(1, 0) else 8)
            # Tiefe unter der Oberflaeche (fuer dunklere Innenkacheln)
            depth = 0
            for k in range(1, 4):
                if ty - k >= 0 and opaque_solid(m[ty - k, tx]):
                    depth += 1
            px, py = (tx % 4) * 16, (ty % 4) * 16
            if v == ROCK:
                def mk(px=px, py=py, exp=exp, depth=depth):
                    base = tex if depth < 3 else deep
                    c = base[py:py + 16, px:px + 16].copy()
                    mask = np.ones((16, 16), bool)
                    if exp & 4:
                        c[:, :2] *= 0.6
                    if exp & 8:
                        c[:, -2:] = c[:, -2:] * 0.7 + SUN * 0.25
                    if exp & 2:                       # Decke: dunkle Kante, Tropfmoos
                        c[-3:] *= 0.55
                        for x in range(16):
                            if (x * 7 + px) % 5 == 0:
                                c[-2:, x] = MOSS[1]
                    if exp & 1:                       # Moos oben
                        for x in range(16):
                            hgt = 3 + ((x * 13 + px * 3) % 4 == 0)
                            for y in range(hgt):
                                c[y, x] = ramp(MOSS, np.array(1 - y / 6), np.array(b16[y, x]))
                            c[0, x] = MOSS[5] if x % 3 else MOSS[4]
                    return np.clip(c, 0, 1), mask
                tmap[ty, tx] = add(("R", px, py, exp, depth >= 3), mk, F_SOLID)
            elif v == BREAK:
                def mk(px=px, py=py):
                    return crys[py:py + 16, px:px + 16].copy(), np.ones((16, 16), bool)
                tmap[ty, tx] = add(("B", px, py), mk, F_SOLID | F_BREAK)
            elif v == METAL:
                def mk(var=(tx + ty) % 2):
                    c = np.zeros((16, 16, 3))
                    for y in range(16):
                        for x in range(16):
                            t = 0.75 - y / 30 - x / 60
                            c[y, x] = ramp(METALR, np.array(t), np.array(b16[y, x]))
                    c[0, :] = METALR[5]; c[:, 0] = METALR[4]; c[-1, :] = METALR[0]; c[:, -1] = METALR[1]
                    for (rx, ry) in ((3, 3), (12, 3), (3, 12), (12, 12)):
                        c[ry, rx] = METALR[5]; c[ry + 1, rx + 1] = METALR[0]
                    if var:
                        c[7:9, 2:14] = METALR[1]
                    return c, np.ones((16, 16), bool)
                tmap[ty, tx] = add(("M", (tx + ty) % 2), mk, F_SOLID)
            elif v == PLAT:
                l = tx == 0 or m[ty, tx - 1] != PLAT
                r = tx == TW - 1 or m[ty, tx + 1] != PLAT
                def mk(l=l, r=r):
                    c = np.zeros((16, 16, 3)); mask = np.zeros((16, 16), bool)
                    for y in range(0, 9):
                        for x in range(16):
                            if (l and x < 1) or (r and x > 14):
                                continue
                            tt = 1 - y / 9
                            col = ramp(METALR, np.array(0.2 + tt * 0.6), np.array(b16[y, x]))
                            if y in (1, 2):
                                col = np.array([1, 0.78, 0.15]) if (x // 3) % 2 == 0 else np.array([0.08, 0.07, 0.08])
                            if y == 0:
                                col = METALR[5]
                            if y == 4 or y == 8:
                                col = METALR[0]
                            if y == 6 and 2 < x < 13:
                                col = np.array([0.3, 0.9, 1.0])
                            c[y, x] = col; mask[y, x] = True
                    if l:
                        mask[9:12, 2:5] = True; c[9:12, 2:5] = METALR[2]
                    if r:
                        mask[9:12, 11:14] = True; c[9:12, 11:14] = METALR[2]
                    return c, mask
                tmap[ty, tx] = add(("P", l, r), mk, F_ONEWAY)
    return tiles, tmap, flags


def sky_colors():
    stops = [(0, (6, 4, 30)), (60, (40, 14, 70)), (105, (120, 36, 96)), (140, (220, 96, 92)),
             (162, (255, 170, 110)), (178, (255, 225, 170)), (256, (255, 235, 190))]
    out = np.zeros((256, 3))
    for y in range(256):
        for (ya, ca), (yb, cb) in zip(stops, stops[1:]):
            if ya <= y <= yb:
                out[y] = np.array(ca) + (np.array(cb) - np.array(ca)) * (y - ya) / (yb - ya)
    return out / 255


def build_bg(bgw_tiles, bgh_tiles):
    """Hintergrund: Himmel/Gebirge oben (periodisch 640 px), darunter Felsband und Hoehlenwand"""
    P = 640; H = bgh_tiles * 16
    C = np.zeros((H, P, 3)); M = np.zeros((H, P), bool)
    yy, xx = np.mgrid[0:H, 0:P].astype(float)
    b = BAY[yy.astype(int) % 4, xx.astype(int) % 4]
    sky = sky_colors()
    skyc = sky[np.clip(yy.astype(int) + 40, 0, 255)]
    rng = np.random.default_rng(4)
    # Sterne
    for _ in range(140):
        x, y = rng.integers(0, P), rng.integers(0, 90)
        C[y, x] = (0.85, 0.85, 1.0) if rng.random() > 0.5 else (0.5, 0.5, 0.8); M[y, x] = True
    # Wolken
    n = pfbm(H, P, 6, 30, 5)
    g = n - np.roll(n, -3, axis=0)
    cover = np.clip((n - 0.55) / 0.07, 0, 1) * ((yy > 50) & (yy < 150))
    CLOUD = R((40, 14, 60), (80, 26, 86), (150, 50, 100), (230, 110, 100), (255, 190, 140))
    t = np.clip(0.15 + (yy - 50) / 130 + g * 7, 0, 1)
    cm = cover > b
    C[cm] = ramp(CLOUD, t[cm], b[cm]); M |= cm
    # Ruinentuerme
    for tx in range(30, P, 80):
        th = 50 + (tx * 37) % 50; tw = 6 + (tx // 80) % 3 * 3
        top = 200 - th
        for y in range(top, 210):
            w = tw if y > top + 6 else tw - 3
            C[y, tx - w // 2:tx + w // 2 + 1] = 0.55 * np.array([0.28, 0.1, 0.3]) + 0.45 * skyc[y, 0]
            M[y, tx - w // 2:tx + w // 2 + 1] = True
            C[y, tx + w // 2] = 0.65 * np.array([0.9, 0.45, 0.35]) + 0.35 * skyc[y, 0]
        for _ in range(th // 8):
            C[rng.integers(top + 4, 200), tx + rng.integers(-tw // 2 + 1, tw // 2)] = (1, 0.8, 0.45)
    # Gebirge (periodische Sinus-Summe)
    x = np.arange(P)
    hA = 170 - (22 * np.sin(2 * pi * 2 * x / P) + 12 * np.sin(2 * pi * 5 * x / P + 1) + 6 * np.sin(2 * pi * 13 * x / P + 2))
    nA = pfbm(H, P, 24, 24, 31)
    gxA = nA - np.roll(nA, 1, axis=1)
    MTN = R((22, 8, 40), (44, 16, 64), (76, 30, 86), (120, 50, 100), (190, 90, 110))
    mA = yy >= hA[None, :]
    tA = np.clip(0.4 + gxA * 14 + (nA - 0.5) * 0.7 - (yy - hA[None, :]) / 160, 0, 1)
    colA = ramp(MTN, tA, b)
    rimA = (yy - hA[None, :] < 1.5) & mA
    colA[rimA] = colA[rimA] + SUN * 0.5
    fog = np.exp(-((yy - 210) ** 2) / 300)[..., None]
    colA = colA * (1 - (0.4 + 0.4 * fog)) + skyc * (0.4 + 0.4 * fog)
    C[mA] = colA[mA]; M |= mA
    # Felsband (naeheres Gebirge, dunkler)
    hB = 250 - (18 * np.sin(2 * pi * 3 * x / P + 0.5) + 9 * np.sin(2 * pi * 7 * x / P + 2))
    mB = yy >= hB[None, :]
    nB = pfbm(H, P, 20, 40, 51)
    gxB = nB - np.roll(nB, 1, axis=1)
    ROCKB = R((14, 6, 24), (32, 14, 44), (58, 26, 62), (96, 46, 78), (150, 76, 96), (215, 120, 110))
    tB = np.clip(0.3 + gxB * 16 + (nB - 0.5) * 0.6 - np.clip((yy - hB[None, :]) / 200, 0, 0.3), 0, 1)
    colB = ramp(ROCKB, tB, b)
    eR = mB & ~np.roll(mB, 1, axis=0)
    colB[eR] = colB[eR] + SUN * 0.4
    C[mB] = colB[mB]; M |= mB
    # Hoehlenwand ab y=336 (periodisch 64)
    cave = rock_texture(21, bright=0.42)
    cy0 = 336
    for y in range(cy0, H):
        row = cave[(y - cy0) % 64]
        C[y] = np.tile(row, (P // 64, 1)) * 0.85 + np.array([0.02, 0.0, 0.05])
        M[y] = True
    # Uebergang: Felsband laeuft in Hoehlenwand
    tr = (yy >= cy0 - 24) & (yy < cy0)
    C[tr & M] = C[tr & M] * 0.8
    # Kacheln schneiden + deduplizieren
    tiles = [(np.zeros((16, 16, 3)), np.zeros((16, 16), bool))]
    keys = {}
    pmap = np.zeros((bgh_tiles, P // 16), np.int32)
    for ty in range(bgh_tiles):
        for tx in range(P // 16):
            c = C[ty * 16:ty * 16 + 16, tx * 16:tx * 16 + 16]
            mk = M[ty * 16:ty * 16 + 16, tx * 16:tx * 16 + 16]
            if not mk.any():
                continue
            k = (np.round(c[mk] * 255).astype(np.uint8).tobytes(), mk.tobytes())
            if k not in keys:
                keys[k] = len(tiles); tiles.append((c.copy(), mk.copy()))
            pmap[ty, tx] = keys[k]
    bmap = np.zeros((bgh_tiles, bgw_tiles), np.int32)
    for tx in range(bgw_tiles):
        bmap[:, tx] = pmap[:, tx % (P // 16)]
    return tiles, bmap, C, M
