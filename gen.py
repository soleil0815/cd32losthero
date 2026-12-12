"""The Lost Hero - Prototyp: erzeugt alle Amiga-Daten (AGA, Dual Playfield) aus den Mockup-Renderern.

Ausgabe in build/:
  pf1.bin   Vordergrund, 4 Bitplanes interleaved, Breite LW+16
  pf2.bin   Hintergrund, 4 Bitplanes interleaved, Breite BW+16
  hud.bin   Anzeige, 8 Bitplanes interleaved, 336 x 20
  coll.bin  Kollisionskarte 8x8 (1 = fest)
  pal.bin   256 Farben je hi/lo-Wort (AGA 24 Bit)
  sky.bin   Copper-Himmel: 256 Zeilen je hi/lo-Wort
  hero.bin  Sprite-Frames (6 Sprites je Frame, 3 attached Paare)
  shot.bin  Schuss-Sample (8 Bit signed)
  consts.i  Konstanten fuer den Assembler
"""
import os, struct
import numpy as np
from math import sin, cos, pi
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "build")
os.makedirs(OUT, exist_ok=True)
SRC = open(os.path.join(HERE, "mockup3.py")).read()   # Zeichen-Grundlage, liegt seit 0.59 im Quellcode
PRE = SRC.split("# ================= HINTERGRUND")[0]

GH = 236          # Hoehe Spielbereich (Bildschirmzeilen 20..255)
HUDH = 20         # Hoehe der HUD-Leiste (seit 0.63 unten)
GAMEY_SKY = 20    # Himmelsverlauf wie bisher: Spielzeile 0 nimmt die Farbe von Bildzeile 20
LW = 2048         # Levelbreite
BW = 320 + (LW - 320) // 2   # Hintergrundbreite (halbe Scrollgeschwindigkeit)
SPR_H = 48        # Sprite-Hoehe Held
SPR_W = 48        # 3 Sprites a 16 Pixel


def ns_for(w, h):
    code = PRE.replace("W, H, HUD = 320, 256, 20", f"W, H, HUD = {w}, {h}, 0")
    g = {}
    exec(code, g)
    return g


# ----------------------------------------------------------------------------
# Hilfen: Quantisieren und Bitplanes
# ----------------------------------------------------------------------------
def quantize(rgb, mask, n, fixed=None):
    """rgb float(H,W,3), mask bool -> idx (0 = transparent, 1..n), palette list"""
    px = (np.clip(rgb[mask], 0, 1) * 255).astype(np.uint8)
    fixed = fixed or []
    nfree = n - len(fixed)
    if nfree > 0:
        im = Image.fromarray(px.reshape(-1, 1, 3))
        q = im.quantize(nfree, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        pal = np.array(q.getpalette()[:nfree * 3]).reshape(-1, 3)
        pal = np.vstack([pal] + ([np.array(fixed)] if fixed else [])).astype(float)
    else:
        pal = np.array(fixed).astype(float)
    d = ((px[:, None, :].astype(float) - pal[None, :, :]) ** 2).sum(2)
    ids = d.argmin(1) + 1
    idx = np.zeros(mask.shape, np.uint8)
    idx[mask] = ids
    return idx, [tuple(int(v) for v in c) for c in pal]


def planes_interleaved(idx, nplanes, pad_left=16):
    h, w = idx.shape
    full = np.zeros((h, w + pad_left), np.uint8)
    full[:, pad_left:] = idx
    rb = (w + pad_left) // 8
    out = bytearray()
    for y in range(h):
        for p in range(nplanes):
            bits = ((full[y] >> p) & 1).astype(np.uint8)
            out += np.packbits(bits).tobytes()
    return bytes(out), rb


def aga(c):
    r, g, b = c
    hi = ((r >> 4) << 8) | ((g >> 4) << 4) | (b >> 4)
    lo = ((r & 15) << 8) | ((g & 15) << 4) | (b & 15)
    return hi, lo


# ----------------------------------------------------------------------------
# Level-Layout (Spielkoordinaten: y=0 ist Bildschirmzeile 20)
# ----------------------------------------------------------------------------
GROUND = [  # (x0, x1, top)
    (0, 400, 192), (400, 560, 176), (560, 640, 160),
    (720, 1000, 176), (1000, 1104, 192),
    (1184, 1504, 168), (1504, 1600, 144), (1600, 1808, 176), (1808, 2048, 160),
]
PLATFORMS = [(296, 376, 136), (632, 720, 128), (1096, 1184, 136), (1344, 1432, 112), (1696, 1776, 120)]
END_WALL = (2016, 2048)
START_X, START_FEET = 48, 192


def build_foreground():
    g = ns_for(LW, GH)
    YY, XX, B = g["YY"], g["XX"], g["B"]
    rng = np.random.default_rng(5)
    top = np.full(LW, 9999.0)
    for x0, x1, t in GROUND:
        top[x0:x1] = t
    top[END_WALL[0]:END_WALL[1]] = 24
    mC = YY >= top[None, :]
    plat = np.zeros_like(mC)
    for x0, x1, y in PLATFORMS:
        plat[y:y + 10, x0:x1] = True

    # Worley-Steine
    C = np.zeros((GH, LW, 3))
    pts = np.column_stack([rng.uniform(-10, LW + 10, 900), rng.uniform(0, GH + 15, 900)])
    rows_y, cols_x = np.nonzero(mC)
    P = np.column_stack([cols_x + .5, rows_y + .5])
    # in Bloecken rechnen (Speicher)
    ROCK = g["R"]((10, 6, 18), (28, 14, 30), (56, 26, 40), (92, 46, 50), (138, 76, 64), (190, 116, 82), (240, 170, 110))
    nC = g["fbm"](GH, LW, 6, 6, 81, 3)
    LV, RV, SUN = g["LV"], g["RV"], g["SUN"]
    colR = np.zeros((len(P), 3))
    for s in range(0, len(P), 20000):
        Pp = P[s:s + 20000]
        near = np.abs(pts[None, :, 0] - Pp[:, None, 0]) < 40
        D = np.hypot(Pp[:, None, 0] - pts[None, :, 0], Pp[:, None, 1] - pts[None, :, 1])
        D[~near] = 1e9
        idx = np.argpartition(D, 1, axis=1)[:, :2]
        da = np.take_along_axis(D, idx[:, :1], 1)[:, 0]
        db = np.take_along_axis(D, idx[:, 1:2], 1)[:, 0]
        sw = da > db
        d1 = np.where(sw, db, da); d2 = np.where(sw, da, db)
        i1 = np.where(sw, idx[:, 1], idx[:, 0])
        e = np.clip(d1 / ((d1 + d2) / 2 + 1e-6), 0, 0.999)
        vx = Pp[:, 0] - pts[i1, 0]; vy = Pp[:, 1] - pts[i1, 1]; vl = np.hypot(vx, vy) + 1e-6
        nx_, ny_ = vx / vl * e, vy / vl * e
        nz_ = np.sqrt(1 - e * e)
        diff = np.clip(nx_ * LV[0] + ny_ * LV[1] + nz_ * LV[2], 0, 1)
        xi = Pp[:, 0].astype(int); yi = Pp[:, 1].astype(int)
        depth = yi - top[xi]
        t = np.clip(0.08 + diff * 0.85 + (nC[yi, xi] - 0.5) * 0.35 - depth / 140, 0, 1)
        c = g["ramp"](ROCK, t, B[yi, xi])
        rimc = np.clip(nx_ * RV[0] + ny_ * RV[1] + nz_ * RV[2], 0, 1) ** 2 * (1 - nz_)
        c = c + (rimc * 0.5)[:, None] * SUN
        c[(d2 - d1) < 1.1] = ROCK[0]
        colR[s:s + 20000] = c
    C[rows_y, cols_x] = colR
    # Moos-Kante
    MOSS = g["R"]((4, 30, 34), (8, 70, 60), (24, 120, 80), (70, 180, 100), (150, 230, 130), (220, 255, 190))
    dep = YY - top[None, :]
    mv = (g["fbm1"](4, 91, 2) * 4).astype(int)
    mossm = mC & (dep < 3 + mv[None, :])
    tm = np.clip(1 - dep / 7 + (B - 0.5) * 0.2, 0, 1)
    C[mossm] = g["ramp"](MOSS, tm[mossm], B[mossm])
    # Seitenkanten dunkler
    side = mC & ~np.roll(mC, 1, axis=1) | mC & ~np.roll(mC, -1, axis=1)
    side = g["dilate"](side) & mC
    C[side & ~mossm] *= 0.6
    mask = mC.copy()
    # Grashalme (nur Deko, ueber der Kollisionskante)
    for x in range(LW):
        if top[x] < 999 and rng.random() < 0.5:
            h = rng.integers(1, 5); lean = rng.choice([-1, 0, 1])
            for k in range(h):
                yy = int(top[x]) - 1 - k; xx = int(x + lean * k / 3)
                if 0 <= xx < LW and yy >= 0:
                    C[yy, xx] = MOSS[min(5, 2 + k)]; mask[yy, xx] = True
    # Tech-Plattformen
    METAL = g["METAL"]
    for x0, x1, y0 in PLATFORMS:
        for x in range(x0, x1):
            for y in range(y0, y0 + 10):
                tt = 1 - (y - y0) / 10
                c = METAL[min(5, int(1 + tt * 3.5 + B[y, x] * 0.5))]
                if (x - x0) % 16 == 0 or y == y0 + 4:
                    c = METAL[0]
                if y in (y0 + 1, y0 + 2):
                    c = np.array([1, 0.78, 0.15]) if (x // 3) % 2 == 0 else np.array([0.08, 0.07, 0.08])
                if y == y0:
                    c = METAL[5]
                if y == y0 + 8 and x0 + 2 < x < x1 - 2:
                    c = np.array([0.3, 0.9, 1.0])
                C[y, x] = c; mask[y, x] = True
    # Endwand: Tor
    for y in range(24, GH):
        for x in range(END_WALL[0], END_WALL[1]):
            C[y, x] = METAL[2 + ((x // 4 + y // 8) % 2)] if (y % 16) else METAL[0]
    mask[24:, END_WALL[0]:END_WALL[1]] = True
    # Kollisionskarte 8x8
    solid = mC | plat
    solid[:, END_WALL[0]:END_WALL[1]] |= (YY[:, END_WALL[0]:END_WALL[1]] >= 24)
    rows = (GH + 7) // 8
    coll = np.zeros((rows, LW // 8), np.uint8)
    for cy in range(rows):
        for cx in range(LW // 8):
            blk = solid[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8]
            coll[cy, cx] = 1 if blk.mean() > 0.5 else 0
    return C, mask, coll


def build_background():
    g = ns_for(BW, GH)
    YY, XX, B = g["YY"], g["XX"], g["B"]
    rng = np.random.default_rng(9)
    C = np.zeros((GH, BW, 3))
    mask = np.zeros((GH, BW), bool)
    sky = sky_colors()[HUDH:HUDH + GH] / 255.0
    off = HUDH
    # Sterne
    for _ in range(260):
        x, y = rng.integers(0, BW), rng.integers(0, 80)
        C[y, x] = (0.85, 0.85, 1.0) if rng.random() > 0.5 else (0.5, 0.5, 0.8); mask[y, x] = True
    # Wolkenbaender
    n = g["fbm"](GH, BW, 110, 13, 5)
    gg = n - np.roll(n, -3, axis=0)
    cover = np.clip((n - 0.53) / 0.07, 0, 1) * ((YY > 35) & (YY < 130))
    CLOUD = g["R"]((40, 14, 60), (80, 26, 86), (150, 50, 100), (230, 110, 100), (255, 190, 140))
    t = np.clip(0.15 + (YY - 35) / 130 + gg * 7, 0, 1)
    cm = cover > B
    C[cm] = g["ramp"](CLOUD, t[cm], B[cm]); mask |= cm
    # Ruinentuerme
    for tx in range(20, BW, 70):
        th = 50 + (tx * 37) % 50; tw = 6 + (tx // 70) % 3 * 3
        topy = 150 - th
        for y in range(topy, 160):
            w = tw if y > topy + 6 else tw - 3
            xs = slice(max(0, tx - w // 2), min(BW, tx + w // 2 + 1))
            C[y, xs] = g["lerp"](np.array([0.28, 0.1, 0.3]), sky[y], 0.45); mask[y, xs] = True
            if tx + w // 2 < BW:
                C[y, tx + w // 2] = g["lerp"](np.array([0.9, 0.45, 0.35]), sky[y], 0.35)
        for _ in range(th // 8):
            wy = rng.integers(topy + 4, 150); wx = tx + rng.integers(-tw // 2 + 1, tw // 2)
            C[wy, wx] = (1, 0.8, 0.45)
    # Gebirge
    hA = 122 + (g["fbm1"](70, 21) - 0.5) * 90
    nA = g["fbm"](GH, BW, 26, 26, 31)
    gxA = nA - np.roll(nA, 1, axis=1)
    MTN = g["R"]((22, 8, 40), (44, 16, 64), (76, 30, 86), (120, 50, 100), (190, 90, 110))
    mA = YY >= hA[None, :]
    tA = np.clip(0.4 + gxA * 14 + (nA - 0.5) * 0.7 - (YY - hA[None, :]) / 160, 0, 1)
    colA = g["ramp"](MTN, tA, B)
    rimA = (YY - hA[None, :] < 1.5) & mA
    colA[rimA] = colA[rimA] + g["SUN"] * 0.5
    fog = np.exp(-((YY - 156) ** 2) / 260)[..., None]
    colA = g["lerp"](colA, sky[YY.astype(int)], 0.42 + 0.4 * fog)
    C[mA] = colA[mA]; mask |= mA
    # Mittelgrund: Felsen, Boegen, Saeulen
    hB = 168 + (g["fbm1"](36, 41) - 0.5) * 50
    mB = YY >= hB[None, :]
    for ax, ar in [(150, 44), (560, 50), (930, 40)]:
        u = (XX - ax) / ar; v = (YY - 132) / (ar + 2)
        rr = np.sqrt(u * u + v * v)
        mB |= (rr > 0.78) & (rr < 1.0) & (YY < 168)
    for px_ in (30, 380, 760, 1100):
        mB |= (XX >= px_ - 16) & (XX <= px_ + 16) & (YY >= 72 + np.abs(XX - px_) * 0.4)
    nB = g["fbm"](GH, BW, 30, 7, 51)
    gxB = nB - np.roll(nB, 1, axis=1); gyB = nB - np.roll(nB, 1, axis=0)
    ROCKB = g["R"]((14, 6, 24), (32, 14, 44), (58, 26, 62), (96, 46, 78), (150, 76, 96), (215, 120, 110))
    tB = np.clip(0.32 + gxB * 16 - gyB * 10 + (nB - 0.5) * 0.6, 0, 1)
    colB = g["ramp"](ROCKB, tB, B)
    eB = mB & ~g["erode"](mB)
    eR = eB & ~np.roll(mB, -1, axis=1)
    colB[eR] = colB[eR] + g["SUN"] * 0.55
    colB = g["lerp"](colB, sky[YY.astype(int)], 0.18 + 0.25 * fog)
    C[mB] = colB[mB]; mask |= mB
    # Wasserfaelle neben den Saeulen
    wn = g["vnoise"](GH, BW, 2, 22, 61)
    for px_ in (30, 760):
        for y in range(84, GH):
            for x in range(px_ + 17, px_ + 27):
                if y > hB[x] + 4:
                    continue
                s = wn[y, x] + (x - px_ - 17) * 0.02
                C[y, x] = (0.55, 0.75, 0.95) if s < 0.45 else (0.8, 0.92, 1.0) if s < 0.75 else (1, 1, 1)
                mask[y, x] = True
    idx, pal = quantize(C, mask, 15)
    preview = np.where(mask[..., None], C, sky[:, None, :])
    return idx, pal, preview


def sky_colors():
    stops = [(0, (6, 4, 30)), (60, (40, 14, 70)), (105, (120, 36, 96)), (140, (220, 96, 92)),
             (162, (255, 170, 110)), (178, (255, 225, 170)), (256, (255, 235, 190))]
    out = np.zeros((256, 3))
    for y in range(256):
        for (ya, ca), (yb, cb) in zip(stops, stops[1:]):
            if ya <= y <= yb:
                t = (y - ya) / (yb - ya)
                out[y] = np.array(ca) + (np.array(cb) - np.array(ca)) * t
    return out


# ----------------------------------------------------------------------------
# Held: Sprite-Frames
# ----------------------------------------------------------------------------
HEROMAT = {}


def build_hero():
    g = ns_for(160, 120)
    ell, cap, poly, begin, end = g["ell"], g["cap"], g["poly"], g["begin"], g["end"]
    ARMOR, DARK, METAL, VISOR, SCARF, REDA = (g[k] for k in ("ARMOR", "DARK", "METAL", "VISOR", "SCARF", "REDA"))

    def leg(hx, hy, a, bend):
        kx, ky = hx + 8 * sin(a), hy + 8 * cos(a)
        return (kx, ky), (kx + 7 * sin(a - bend), ky + 7 * cos(a - bend))

    R = g["R"]
    STEEL = R((8, 12, 28), (26, 36, 66), (54, 72, 112), (96, 118, 160), (160, 178, 212), (232, 238, 255))
    COPPER = R((60, 20, 8), (140, 60, 20), (210, 110, 40), (245, 165, 80), (255, 220, 160))
    SKIN = R((214, 150, 112), (214, 150, 112))
    GLASS = R((10, 60, 90), (40, 160, 220), (170, 240, 255))
    HEROMAT.update(STEEL=STEEL, COPPER=COPPER)

    def draw(X0, gy, p, aF, aB, bF, bB):
        kF, fF = leg(15, 27, aF, bF)
        kB, fB = leg(12, 27, aB, bB)
        Y0 = gy - (max(fF[1], fB[1]) + 1.6)

        def P(x, y):
            return X0 + x, Y0 + y
        begin()
        # Rueckenkanone (hinter allem)
        cap(*P(5.5, 13), *P(3.5, 0.5), 2.7, METAL, edge=True, rings=3)
        cap(*P(3.5, 0.5), *P(3.2, -1.2), 2.0, DARK)
        ell(*P(6, 16), 4.6, 7.0, METAL, edge=True)
        ell(*P(5.5, 11), 3.0, 2.6, COPPER, edge=True)
        # hinteres Bein
        cap(*P(12, 27), *P(*kB), 3.3, STEEL, bias=-0.2)
        cap(*P(*kB), *P(*fB), 3.0, STEEL, bias=-0.2)
        ell(*P(*kB), 2.4, 2.3, COPPER, bias=-0.2)
        ell(*P(fB[0] + 1.2, fB[1] + 0.6), 4.4, 2.3, METAL, edge=True, bias=-0.15)
        # hinterer Arm
        cap(*P(10, 14), *P(8 + 1.5 * sin(p + pi), 22), 2.7, STEEL, bias=-0.25)
        # Torso
        cap(*P(13, 13), *P(14, 14), 2.2, DARK)
        ell(*P(13, 18), 7.4, 8.8, STEEL, edge=True)
        ell(*P(15.5, 15.2), 4.4, 3.6, COPPER, edge=True)
        ell(*P(14, 22.5), 3.6, 2.6, STEEL, edge=True, bias=0.1)
        cap(*P(8, 26.5), *P(18.5, 26.5), 1.8, COPPER)
        # vorderes Bein
        cap(*P(15, 27), *P(*kF), 3.7, STEEL, edge=True)
        cap(*P(*kF), *P(*fF), 3.4, STEEL, edge=True)
        ell(*P(*kF), 2.9, 2.7, COPPER, edge=True)
        ell(*P(fF[0] + 1.6, fF[1] + 0.6), 5.0, 2.4, METAL, edge=True)
        # Helm mit offenem Visier
        ell(*P(14, 7), 6.3, 6.5, STEEL, edge=True)
        ell(*P(18.2, 9.2), 3.0, 3.0, SKIN)
        cap(*P(13.5, 5.4), *P(20.4, 5.8), 1.2, GLASS, emis=True)
        cap(*P(16.5, 12.4), *P(20.5, 12.4), 0.9, STEEL)
        cap(*P(10, 1.5), *P(10.5, -1.5), 0.7, METAL)
        # Kupfer-Schulter
        ell(*P(17.5, 12.0), 5.6, 4.4, COPPER, edge=True, bias=0.05)
        # Gatling-Arm
        cap(*P(18, 14), *P(20.5, 18.5), 2.8, DARK)
        cap(*P(19, 17.2), *P(26, 17.2), 3.4, METAL, edge=True, rings=3)
        ell(*P(24, 17.2), 3.3, 3.8, COPPER, edge=True)
        for dy in (-1.6, 0.0, 1.6):
            cap(*P(27, 17.2 + dy), *P(33.5, 17.2 + dy), 0.85, METAL)
        cap(*P(33.5, 15.6), *P(33.5, 18.8), 0.9, DARK)
        end()

    poses = []
    for i in range(10):
        p = 2 * pi * i / 10
        poses.append((p, 0.55 * sin(p), 0.55 * sin(p + pi), 0.15 + 0.95 * max(0, cos(p)), 0.15 + 0.95 * max(0, cos(p + pi))))
    poses.append((0.0, 0.75, -0.25, 1.35, 1.0))      # 10: Sprung
    poses.append((0.0, 0.12, -0.12, 0.15, 0.15))     # 11: Stehen
    poses.append((0.0, 1.5, 0.05, 1.5, 1.62))        # 12: Ducken
    X0, GY = 60, 90
    def y0_of(aF, aB, bF, bB):
        kF, fF = leg(15, 27, aF, bF); kB, fB = leg(12, 27, aB, bB)
        return GY - (max(fF[1], fB[1]) + 1.6)
    global DUCK_DY
    DUCK_DY = round(y0_of(*poses[12][1:]) - y0_of(*poses[11][1:]))
    crops = []
    for (p, aF, aB, bF, bB) in poses:
        res = []
        for bgc in (0.0, 0.5):
            g["C"][:] = bgc
            draw(X0, GY, p, aF, aB, bF, bB)
            res.append(g["C"].copy())
        opaque = np.all(np.abs(res[0] - res[1]) < 1e-6, axis=2)
        x0, y0 = X0 - 8, GY - SPR_H + 1
        crops.append((res[0][y0:y0 + SPR_H, x0:x0 + SPR_W], opaque[y0:y0 + SPR_H, x0:x0 + SPR_W]))
    allrgb = np.concatenate([c for c, m in crops], axis=1)
    allm = np.concatenate([m for c, m in crops], axis=1)
    fixed = [(8, 10, 24), (30, 40, 72), (60, 80, 122), (104, 126, 168), (165, 184, 218), (236, 242, 255),
             (84, 30, 10), (170, 78, 26), (232, 140, 56), (255, 212, 150), (214, 150, 112), (52, 52, 72),
             (70, 150, 255), (160, 225, 255), (250, 255, 255)]   # 13-15 = Schuss/Visier (Energie blau)
    idx_all, pal = quantize(allrgb, allm, 15, fixed=fixed)
    frames = [idx_all[:, i * SPR_W:(i + 1) * SPR_W] for i in range(len(crops))]
    frames += [f[:, ::-1] for f in frames]          # Blick nach links
    data = bytearray()
    for f in frames:
        for s in range(3):
            part = f[:, s * 16:(s + 1) * 16]
            for spr in range(2):            # gerades Sprite: Bits 0,1 ; ungerades (attached): Bits 2,3
                data += struct.pack(">HH", 0, 0)
                for y in range(SPR_H):
                    row = part[y]
                    a = b = 0
                    for x in range(16):
                        v = int(row[x])
                        if spr == 0:
                            a |= (v & 1) << (15 - x); b |= ((v >> 1) & 1) << (15 - x)
                        else:
                            a |= ((v >> 2) & 1) << (15 - x); b |= ((v >> 3) & 1) << (15 - x)
                    data += struct.pack(">HH", a, b)
                data += struct.pack(">HH", 0, 0)
    prev = np.concatenate([np.where((f > 0)[..., None], np.array([pal[max(0, int(v) - 1)] for v in f.ravel()]).reshape(SPR_H, SPR_W, 3) / 255, 0.1)
                           for f in frames[:13]], axis=1)
    return bytes(data), pal, len(frames), prev


# ----------------------------------------------------------------------------
# HUD (8 Bitplanes, Farben 64..127)
# ----------------------------------------------------------------------------
def build_hud():
    W, H = 320, HUDH
    C = np.zeros((H, W, 3))
    yy = np.arange(H)[:, None, None] / H
    C[:] = np.array([0.08, 0.06, 0.1]) * (1 - yy) + np.array([0.0, 0.0, 0.02]) * yy
    C[H - 2] = (0.45, 0.5, 0.75); C[H - 1] = (0.02, 0.02, 0.05); C[0] = (0.5, 0.55, 0.8)
    img = Image.fromarray((C * 255).astype(np.uint8))
    font = ImageFont.load_default(size=8)
    YY = np.mgrid[0:H, 0:W][0]

    def text(img, x, y, s, tc, bc):
        mask = Image.new("L", (W, H), 0)
        dd = ImageDraw.Draw(mask); dd.fontmode = "1"
        dd.text((x, y), s, font=font, fill=255)
        m = np.array(mask) > 0
        arr = np.array(img).astype(float) / 255
        sh = np.roll(np.roll(m, 1, 0), 1, 1) & ~m
        arr[sh] = 0
        tt = np.clip((YY[m] - y - 1) / 8, 0, 1)[:, None]
        arr[m] = np.array(tc) + (np.array(bc) - np.array(tc)) * tt
        return Image.fromarray((arr * 255).astype(np.uint8))
    L1, L2 = (1, 0.55, 0.45), (0.75, 0.05, 0.05)
    V1, V2 = (1, 0.85, 0.8), (0.9, 0.15, 0.1)
    img = text(img, 4, 1, "SCORE", L1, L2); img = text(img, 4, 9, "0000000", V1, V2)
    img = text(img, 62, 1, "STAGE", L1, L2); img = text(img, 62, 9, "1-1", V1, V2)
    img = text(img, 100, 1, "THE LOST HERO", (0.6, 0.9, 1), (0.1, 0.4, 0.7))
    img = text(img, 100, 9, "PROTOTYP 0.1", (0.8, 0.8, 0.9), (0.4, 0.4, 0.55))
    img = text(img, 212, 1, "ENERGY", L1, L2)
    C = np.array(img).astype(float) / 255
    for i in range(12):
        x0 = 212 + i * 8
        for y in range(10, 17):
            tt = 1 - abs(y - 12) / 5
            base = np.array([0.2, 1, 0.4]) if i < 8 else np.array([1, 0.85, 0.2]) if i < 10 else np.array([0.9, 0.2, 0.15])
            C[y, x0:x0 + 6] = base * (0.45 + 0.55 * tt) + (0.3 if y == 11 else 0)
    idx, pal = quantize(C, np.ones((H, W), bool), 63)
    idx = idx.astype(int) - 1 + 64            # 64..126
    return idx.astype(np.uint8), pal, C


# ----------------------------------------------------------------------------
# Sound: Schuss
# ----------------------------------------------------------------------------
def _s8(s, amp=118):
    return np.clip(s * amp, -127, 127).astype(np.int8).tobytes()


def _drive(s, k):
    """Uebersteuern wie ein kraeftiger Verstaerker: macht kurze Effekte laut und knackig."""
    s = np.tanh(s * k)
    return s / max(1e-6, np.max(np.abs(s)))


def _crush(s, hold):
    """Sample-and-hold: grobkoernig wie alte Spielsamples."""
    idx = (np.arange(len(s)) // hold) * hold
    return s[idx]


def build_pick():
    """0.95: Kristall nach soleil0815s Vorlage (kristall_fm_delay): FM-Pling mit Echo, sanft abgerundet, 0,5 s"""
    import soundfile as sf
    from scipy import signal
    x, sr = sf.read("/home/claude/lh/assets/gemini/sfx/kristall_fm_delay.wav")
    if x.ndim > 1:
        x = x.mean(1)
    x = x[:int(sr * 0.5)]
    b, a = signal.butter(2, 3600 / (sr / 2))          # Spitzen etwas weicher
    x = signal.lfilter(b, a, x)
    y = signal.resample_poly(x, 11000, sr)
    f = len(y) // 4
    y[-f:] *= np.linspace(1, 0, f)
    y = y / (np.abs(y).max() + 1e-9)
    if len(y) & 1:
        y = np.append(y, 0.0)
    return _s8(y, 120)


def build_tablet():
    """0.150 (soleil0815: "Tafel klingt noch wie ein Kristall - etwas Passendes zum Anschauen einer Tafel, nichts
    Aufgeregtes"): ruhiges, tiefes Anschalten eines Bildschirms - weicher Quint-Klang (A3/E4) mit langsamem
    Einschwingen und Ausklingen, leichtes Schweben, darunter ein kaum hoerbares Rauschen. 0,30 s, 5,5 kHz,
    ohne hohen Anschlag (der Kristall ist ein hohes Pling mit Echo)."""
    sr = 5500                                            # tiefer Klang - halbe Rate spart Chip-RAM
    d = 0.30
    n = int(sr * d)
    t = np.arange(n) / sr
    x = np.sin(2 * pi * 220.0 * t) + 0.55 * np.sin(2 * pi * 329.6 * t) + 0.12 * np.sin(2 * pi * 440.0 * t)
    x *= 1.0 + 0.12 * np.sin(2 * pi * 6.0 * t)          # leichtes Schweben
    rng = np.random.default_rng(150)
    nz = rng.standard_normal(n)
    nz = np.convolve(nz, np.ones(12) / 12, mode="same")  # dumpfes Rauschen
    x += 0.5 * nz * np.exp(-t / 0.08)
    att = np.minimum(1.0, t / 0.07)                      # weich einschwingen
    rel = np.clip((d - t) / 0.18, 0.0, 1.0) ** 1.5       # langsam ausklingen
    x *= att * rel
    y = x / (np.abs(x).max() + 1e-9)
    if len(y) & 1:
        y = np.append(y, 0.0)
    return _s8(y, 100)


def build_hurt():
    """Held getroffen: harter, abfallender Summer mit Rauschanteil (deutliches Warnsignal)"""
    n = 2400
    t = np.arange(n)
    f = 520 * np.exp(-t / 900) + 90
    ph = np.cumsum(f / 11000)
    s = np.sign(np.sin(2 * pi * ph)) * 0.7 + np.sign(np.sin(2 * pi * ph * 1.5)) * 0.3
    s += np.random.default_rng(2).uniform(-1, 1, n) * np.exp(-t / 300) * 0.6
    return _s8(_drive(s, 1.8) * np.exp(-t / 1100) * np.minimum(1, (n - t) / 300), 127)


def build_hit():
    """Gegner getroffen (nicht zerstoert): 0.82 knackiger 'Tock' - Metallklang mit Rauschknall und kurzem Bass"""
    n = 520
    t = np.arange(n)
    rng = np.random.default_rng(8)
    s = np.sin(2 * pi * 1900 * t / 11000) * np.exp(-t / 70) * 0.7
    s += np.sin(2 * pi * np.cumsum((420 * np.exp(-t / 60) + 120) / 11000)) * np.exp(-t / 110) * 0.8
    s += rng.uniform(-1, 1, n) * np.exp(-t / 22) * 0.9
    return _s8(_drive(s * np.minimum(1, (n - t) / 60), 1.8), 124)


def build_flame():
    """0.82 (soleil0815: 'wie ein Gasbrenner'): kurzes 'Puff' beim Zuenden, dann kraeftiges, dumpfes Fauchen,
    das anschwillt, leicht flattert und wieder abebbt. Gefiltertes Rauschen in zwei Baendern + tiefes Grollen."""
    sr = 16574
    n = int(0.48 * sr)
    t = np.arange(n); ts = t / sr
    rng = np.random.default_rng(21)
    w = rng.uniform(-1, 1, n)
    def lp(x, a):
        y = np.zeros_like(x); v = 0.0
        for i in range(len(x)):
            v += (x[i] - v) * a; y[i] = v
        return y
    roar = lp(w, 0.10)                               # Fauchen (Hauptanteil, dumpf)
    band = lp(w, 0.30) - lp(w, 0.06)                 # Brennerrauschen 'ffff'
    rumble = lp(w, 0.012) * 6.0                      # Grollen
    flutter = 1 + 0.18 * np.sin(2 * pi * 23 * ts) + 0.10 * np.sin(2 * pi * 37 * ts + 1)   # Flattern der Flamme
    body = (roar * 2.6 + band * 1.6 + rumble) * flutter
    env = np.minimum(1, np.maximum(0, (ts - 0.03)) / 0.07) * np.minimum(1, (0.48 - ts) / 0.22)   # anschwellen, abebben
    puff_t = ts
    puff = (np.sin(2 * pi * np.cumsum((140 * np.exp(-puff_t * 40) + 60) / sr)) * 0.9 + lp(w, 0.5) * 1.2) * np.exp(-puff_t * 45)
    s = body * env + puff
    return _s8(_drive(s / np.abs(s).max(), 2.0), 118)


def build_clink():
    """Abpraller nach soleil0815s Vorlage (sfx_armor_ricochet): FM-Klang 1450 Hz, moduliert mit 620 Hz, 140 ms"""
    sr = 11000
    n = int(0.14 * sr)
    t = np.arange(n) / sr
    fm = np.sin(2 * pi * 620.0 * t) * 550.0
    s = np.sin(2 * pi * (1450.0 + fm) * t) * np.exp(-t * 28.0) * 0.8
    return _s8(s, 127)


def build_power():
    """Waffe/Satellit/Leben: aufsteigender Vierklang mit Glanz"""
    n = 3600
    t = np.arange(n)
    notes = [523.25, 659.25, 783.99, 1046.5]
    seg = np.minimum(t // 700, 3)
    f = np.array(notes)[seg]
    ph = np.cumsum(f / 11000)
    env = np.where(seg < 3, np.exp(-(t % 700) / 500), np.exp(-(t - 2100) / 700))
    s = (np.sign(np.sin(2 * pi * ph)) * 0.4 + np.sin(2 * pi * ph * 2.01) * 0.35 + np.sin(2 * pi * ph * 0.5) * 0.25) * env
    return _s8(s, 105)


# Bosse: Name der Grafik, Schluessel fuer Schwachpunkt und Zweitwaffe (Reihenfolge = Nummer im Levelkopf)
DETAIL_ALL = {"DART", "BOSSB", "BOSSE"}       # 0.99: BOSSD ist soleil0815s Gemini-Aal       # 0.83: BOSSC ist soleil0815s Gemini-Schmelzkoloss
DETAIL_CMP = []
_RAMPS = ([2, 3, 4, 5, 6], [9, 10, 11, 12])


def detail_pass(a, big):
    """Mehr Tiefe mit denselben 15 Farben: obere Kanten eine Stufe heller, untere eine Stufe dunkler,
    bei grossen Figuren zusaetzlich Nieten und Plattennaehte in ruhigen Flaechen."""
    a = np.asarray(a).copy()
    src = a.copy()
    H, W = a.shape
    pos = {}
    for r in _RAMPS:
        for i, c in enumerate(r):
            pos[c] = (r, i)
    edge = lambda y, x: not (0 <= y < H and 0 <= x < W) or src[y, x] in (0, 1)
    for y in range(H):
        for x in range(W):
            c = src[y, x]
            if c not in pos:
                continue
            r, i = pos[c]
            if edge(y - 1, x) and i < len(r) - 1:
                a[y, x] = r[i + 1]
            elif edge(y + 1, x) and i > 0:
                a[y, x] = r[i - 1]
            elif edge(y, x + 1) and i > 0 and (x + y) % 2 == 0:
                a[y, x] = r[i - 1]
            elif big:
                flat = 2 <= y < H - 2 and 2 <= x < W - 3 and (src[y - 2:y + 3, x - 2:x + 4] == c).all()
                if flat and y % 7 == 3 and x % 7 == 3:
                    a[y, x] = r[min(i + 1, len(r) - 1)]; a[y + 1, x + 1] = r[max(i - 1, 0)]       # Niete
                elif flat and y % 14 == 9 and i > 0:
                    a[y, x] = r[i - 1]                                                           # Plattennaht
    return a


BOSSLIST = [("BOSS", "BOSS1_MOUTH", "BOSS1_GUN2"), ("BOSSB", "BOSS2_MOUTH", "BOSS2_GUN_TOP"),
            ("BOSSC", "BOSS3_MOUTH", "BOSS3_GUN2"), ("BOSSD", "BOSS4_MOUTH", "BOSS4_GUN2"),
            ("BOSSE", "BOSS5_MOUTH", "BOSS5_GUN2"),           # 0.59: Erzfresser (Stage 5)
            ("BOSSF", "BOSS6_MOUTH", "BOSS6_GUN2"),           # 0.131: Nexus Heart (0.132: Vorboss am Ende von 7-1)
            ("BOSSG", "BOSS7_MOUTH", "BOSS7_GUN2")]           # 0.132: Endboss - der Riesenroboter aus dem Intro (7-2)


def build_copper(sky):
    """Copperliste mit Platzhaltern; Offsets landen in consts.i.
    0.63: Spielbild ab Bildzeile 0, HUD-Leiste unten (Zeilen 236..255), davor eine helle Trennlinie (Zeile 235).
    Sprite-DMA ist ueber dem HUD aus (der Held faellt sonst ueber die Anzeige) und oben wieder an."""
    w = []
    off = {}
    def mv(reg, val): w.extend([reg, val & 0xffff])
    def wait(v, h=0): w.extend([((v & 0xff) << 8) | (h & 0xfe) | 1, 0xfffe])
    def col0(c):
        hi, lo = aga(tuple(int(v) for v in c))
        mv(0x106, 0x1020); mv(0x180, hi); mv(0x106, 0x1220); mv(0x180, lo)
    mv(0x1fc, 5); mv(0x106, 0x1020); mv(0x10c, 0x0022)      # FMODE 5: 32-Bit-Abholung fuer Bitplanes und Sprites
    mv(0x96, 0x8020)                                         # Sprite-DMA an (wird ueber dem HUD abgeschaltet)
    mv(0x8e, 0x2c81); mv(0x90, 0x2cc1); mv(0x1e4, 0x2100)
    mv(0x92, 0x28); mv(0x94, 0xc8); mv(0x104, 0x24)         # 11 x 32 px abholen (320 sichtbar + 32 Scrollreserve); ab $28 bleiben Sprites 0-4
    mv(0x100, 0x0201)
    off["COP_SPR"] = len(w) * 2
    for i in range(8):
        mv(0x120 + 4 * i, 0); mv(0x122 + 4 * i, 0)
    off["COP_CYC"] = len(w) * 2          # Farben 7 und 8 (Leuchtfarben), jedes Bild vom Programm gesetzt
    mv(0x106, 0x1020); mv(0x18e, 0); mv(0x190, 0)
    mv(0x106, 0x1220); mv(0x18e, 0); mv(0x190, 0)
    mv(0x106, 0x1020)
    off["COP_BPLCON1"] = len(w) * 2
    mv(0x102, 0)
    off["COP_MOD1"] = len(w) * 2
    mv(0x108, 0); mv(0x10a, 0)
    off["COP_GAMEPT"] = len(w) * 2
    for i in range(8):
        mv(0xe0 + 4 * i, 0); mv(0xe2 + 4 * i, 0)
    col0(sky[GAMEY_SKY])
    mv(0x100, 0x0611)
    for y in range(0, GH - 1):
        v = 0x2c + y
        if v == 0x100:
            w.extend([0xffdf, 0xfffe])
        if y:
            wait(v)
            col0(sky[min(255, y + GAMEY_SKY)])
    # Trennlinie und Umschalten auf das HUD
    v = 0x2c + GH - 1
    if v == 0x100:
        w.extend([0xffdf, 0xfffe])
    wait(v)
    mv(0x100, 0x0201); mv(0x96, 0x0020)
    col0((150, 170, 245))
    mv(0x102, 0); mv(0x108, 8 * 44 - 44); mv(0x10a, 8 * 44 - 44)
    off["COP_HUDPT"] = len(w) * 2
    for i in range(8):
        mv(0xe0 + 4 * i, 0); mv(0xe2 + 4 * i, 0)
    v = 0x2c + GH
    if v == 0x100:
        w.extend([0xffdf, 0xfffe])
    wait(v)
    col0((0, 0, 0))
    mv(0x100, 0x0211)
    w.extend([0xffff, 0xfffe])
    return b"".join(struct.pack(">H", x) for x in w), off


LDH = 39                        # 0.111: 39 statt 37 (Levelname 15 statt 13 Zeilen hoch - lesbarer)   # 0.84: Levelwechsel "LEVEL n" + Name in soleil0815s Gemini-Schrift (zwei Zeilen)
LDTXT = ["LOADING", "INSERT DISK 1", "INSERT DISK 2", "INSERT DISK 3", "INSERT DISK 4", "INSERT DISK 5"]   # 0.131: Diskette 5
LDLEVELS = [("LEVEL 1-1", "BIOWORK CAVERNS"), ("LEVEL 1-2", "THE DEPTHS"),            # 0.102: zwei Abschnitte
            ("LEVEL 2-1", "THE FOUNDRY"), ("LEVEL 2-2", "SMELTER CORE"),
            ("LEVEL 3-1", "DEEP LAB"), ("LEVEL 3-2", "FLOODED VAULT"),
            ("LEVEL 4", "SKY RAID"), ("LEVEL 5", "ORE BELT"),
            ("LEVEL 6-1", "THE VALLEY"), ("LEVEL 6-2", "VALLEY GATE"),       # 0.125: das Tal
            ("LEVEL 7-1", "REACTOR"), ("LEVEL 7-2", "NEXUS CORE")]         # 0.131: die letzten Abschnitte
LD_B1 = (0, 18)                 # Zeilen der grossen Schrift
LD_B2 = (22, 37)                # Zeilen des Levelnamens (0.111: 15 hoch)


def build_ldtxt():
    """Ladebildschirm-Texte: 1 Bitplane, 352 Pixel je Zeile (32 Pixel Vorlauf wie beim HUD).
    0..3 wie bisher, 4.. je Level: grosse Zeile 'LEVEL n' und darunter der Name."""
    import clearfont                     # 0.123: eine klare Schrift fuer Levelwechsel und Vorspann
    out = bytearray()
    def line(m, text, y0, h):
        _, mk = clearfont.render(text, h)
        w = mk.shape[1]
        assert w <= 320, (text, w)
        x = 32 + (320 - w) // 2
        m[y0:y0 + h, x:x + w] |= mk
    for t in LDTXT:
        m = np.zeros((LDH, 352), bool)
        line(m, t, LD_B1[0], LD_B1[1] - LD_B1[0])
        out += np.packbits(m.astype(np.uint8), axis=1).tobytes()
    assert len(LDLEVELS) == len(LEVELS), "Ladetexte: je Abschnitt einer"
    for a_, b_ in LDLEVELS:
        m = np.zeros((LDH, 352), bool)
        line(m, a_, LD_B1[0], LD_B1[1] - LD_B1[0])
        line(m, b_, LD_B2[0], LD_B2[1] - LD_B2[0])
        out += np.packbits(m.astype(np.uint8), axis=1).tobytes()
    return bytes(out)


def ld_grad():
    """Metallverlauf je Bildzeile (wie soleil0815s Schrift): weiss-gelb oben, orange, tiefrot unten - je Textzeile."""
    cols = []
    for y in range(LDH):
        for (y0, y1) in (LD_B1, LD_B2):
            if y0 <= y < y1:
                t = (y - y0) / max(1, y1 - y0 - 1)
                break
        else:
            t = 1.0
        stops = [(0, (255, 255, 240)), (0.35, (255, 238, 150)), (0.7, (255, 196, 80)), (1.0, (255, 146, 44))]   # 0.111 (soleil0815: "schlecht lesbar"): hell bis unten, kein dunkles Rot mehr
        for (ta, ca), (tb, cb) in zip(stops, stops[1:]):
            if ta <= t <= tb:
                u = (t - ta) / (tb - ta)
                cols.append(tuple(int(ca[i] + (cb[i] - ca[i]) * u) for i in range(3)))
                break
    return cols


def build_ldfade():
    """Copper-Farbwerte (hi, lo) je Zeile fuer 17 Helligkeitsstufen (Ein-/Ausblenden)."""
    out = bytearray()
    ring = (41, 15, 3)                         # 0.157 (soleil0815): dunkler Rand wie beim Vorspann "HELFI.SPACE PRESENTS"
    for k in range(17):
        for c in ld_grad():
            hi, lo = aga(tuple(v * k // 16 for v in c))
            rh, rl = aga(tuple(v * k // 16 for v in ring))
            out += struct.pack(">HHHH", hi, lo, rh, rl)
    return bytes(out)


def vivid(pal, sat=1.3, con=1.12, lift=0.0, keep_dark=24):
    """0.82 (soleil0815: 'kraeftigere Farben, prachtvoller wie Turrican'): Ausgabe-Palette satter und kontrastreicher.
    Aendert nur die angezeigten Farben, nicht die Grafik selbst. Sehr dunkle Farben (Kontur) bleiben."""
    import colorsys
    out = []
    for c in pal:
        r, g, b = [v / 255 for v in c]
        if max(c) <= keep_dark:
            out.append(tuple(c)); continue
        h, l, s_ = colorsys.rgb_to_hls(r, g, b)
        s_ = min(1.0, s_ * sat)
        l = min(1.0, max(0.0, (l - 0.5) * con + 0.5 + lift))
        r, g, b = colorsys.hls_to_rgb(h, l, s_)
        out.append(tuple(int(round(v * 255)) for v in (r, g, b)))
    return out


VIVID = os.environ.get("VIVID", "1") == "1"


def build_loadcop(hudpal):
    """0.63 Ladebildschirm: schwarz, in der Mitte gross 'LOADING NEXT STAGE' (bzw. 'INSERT DISK n'),
    1 Bitplane, Farbverlauf gelb -> orange -> rot je Zeile per Copper."""
    w = []; off = {}
    def mv(reg, val): w.extend([reg, val & 0xffff])
    def wait(v): w.extend([((v & 0xff) << 8) | 1, 0xfffe])
    # 0.65: Der Ladetext benutzt die Farben 224/225 (BPLAM $E0, Bank 7) statt Farbe 1 - Farbe 1 ist die
    # Umrissfarbe des Spiels und blieb sonst nach dem Laden rot (soleil0815: "Grafik rot umrandet am Anfang").
    mv(0x1fc, 5); mv(0x10c, 0xE022)
    mv(0x106, 0xE020); mv(0x180, 0); mv(0x106, 0xE220); mv(0x180, 0); mv(0x106, 0x0020)
    mv(0x8e, 0x2c81); mv(0x90, 0x2cc1); mv(0x1e4, 0x2100)
    mv(0x92, 0x28); mv(0x94, 0xc8); mv(0x104, 0x24)
    mv(0x100, 0x0201); mv(0x102, 0)
    mv(0x108, 0); mv(0x10a, 0)
    off["LC_SPR"] = len(w) * 2
    for i in range(8):
        mv(0x120 + 4 * i, 0); mv(0x122 + 4 * i, 0)
    mv(0x180, 0)
    y0 = 118
    wait(0x2c + y0 - 1)
    off["LC_HUDPT"] = len(w) * 2               # Zeiger auf den Text (Plane 1)
    mv(0xe0, 0); mv(0xe2, 0)
    off["LC_OUTPT"] = len(w) * 2               # 0.157: Plane 2 = Rand (zur Laufzeit aus dem Text berechnet)
    mv(0xe4, 0); mv(0xe6, 0)
    off["LC_GRAD"] = len(w) * 2               # 0.157: je Zeile 44 Bytes - Verlauf hi bei +14/+18, Rand hi +22,
    for y in range(LDH):                      # Verlauf lo +30/+34, Rand lo +38 (Ausblenden: ld_fade)
        wait(0x2c + y0 + y)
        mv(0x100, 0x2201)
        mv(0x106, 0xE020); mv(0x182, 0); mv(0x186, 0); mv(0x184, 0)
        mv(0x106, 0xE220); mv(0x182, 0); mv(0x186, 0); mv(0x184, 0); mv(0x106, 0x0020)
    wait(0x2c + y0 + LDH)
    mv(0x100, 0x0201)
    w.extend([0xffff, 0xfffe])
    return b"".join(struct.pack(">H", x) for x in w), off


# ---------------- Soundpaket von soleil0815 (sfx/*.raw, 8 Bit, 16574 Hz = Periode 214) ----------------
def _raw(name):
    d = open(os.path.join(HERE, "sfx", name + ".raw"), "rb").read()
    return d + b"\0" * (len(d) % 2)


def _punch(name, drive=2.6, click=0.5, sub=0.0):
    """0.50: knackiger - verdichten bis an die Grenze, harter Anschlag vorn, optional ein tiefer Schlag darunter"""
    x = np.frombuffer(_raw(name), np.int8).astype(float) / 127
    n = len(x); t = np.arange(n)
    if sub:
        x = x + sub * np.sin(2 * np.pi * np.cumsum(140 * np.exp(-t / 1500) + 45) / 16574) * np.exp(-t / 2600)
    x = np.tanh(x * drive)
    k = min(n, 60)
    x[:k] += click * np.random.default_rng(7).uniform(-1, 1, k) * np.linspace(1, 0, k)
    x = x / np.abs(x).max()
    b = (x * 126).astype(np.int8).tobytes()
    return b + b"\0" * (len(b) % 2)


# 0.82 (soleil0815: "knackiger, ist ein Actionspiel"): soleil0815s Klaenge bleiben, nur haerter verdichtet,
# mit kraeftigerem Anschlag und mehr Bass bei Explosion und Landung
build_boom = lambda: _punch("sfx_10_explosion", 2.8, 0.9, sub=1.4)
build_efire = lambda: _punch("sfx_05_enemy_shot", 2.3, 0.4)
build_jump = lambda: _punch("sfx_08_hero_jump", 1.9, 0.25)
build_charge = lambda: _punch("sfx_03_charge_blast", 2.4, 0.6, sub=0.6)
build_poddock = lambda: _raw("sfx_04_pod_dock")


import wsfx as _wsfx                  # 0.104: alle Waffenklaenge neu (wsfx.py), 11 kHz
build_mshot = _wsfx.missile
# 0.108 (soleil0815, eigene Aufnahmen): normaler Schuss, Laserschuss, Rebound, Landen
import msfx107 as _m107
build_shot = lambda: _m107.load("shot")
build_laser = lambda: _m107.load("laser")
build_rshot = lambda: _m107.load("rebound")
build_land = lambda: _m107.load("land")
build_bounce = _m107.bounce_rev                # 0.109: Abprall = soleil0815s Rebound rueckwaerts
build_wshot = _m107.wave_hum                   # 0.109: Welle = weiches Summen im Zickzack


def _soften(b_, sr_, fc_=2600):
    """0.109 (soleil0815: "nichts Schrilles"): helle Klaenge sanft abdunkeln (Tiefpass), Lautstaerke bleibt"""
    from scipy import signal as _sg
    x_ = np.frombuffer(b_, np.int8).astype(float)
    pk_ = np.abs(x_).max() + 1e-9
    bb_, aa_ = _sg.butter(2, fc_ / (sr_ / 2))
    y_ = _sg.lfilter(bb_, aa_, x_)
    y_ = y_ / (np.abs(y_).max() + 1e-9) * pk_
    return np.clip(np.round(y_), -127, 127).astype(np.int8).tobytes()


def build_stone(brk):
    """0.123 (soleil0815: die Wand klingt nach "Bluepp", soll nach zerspringendem Stein klingen).
    Treffer: kurzer, trockener Steinschlag (dumpfer Klopfer + koerniges Knirschen, 80 ms).
    Bruch: tiefer Schlag, dann prasseln viele Brocken und Kiesel nach (0,55 s), Periode 322."""
    from scipy import signal as sg_
    sr_ = 3546895 / 322
    rng_ = np.random.default_rng(23 if brk else 7)
    n_ = int(sr_ * (0.55 if brk else 0.08))
    t_ = np.arange(n_) / sr_
    x_ = np.zeros(n_)
    # dumpfer Schlag (Fels gibt nach), Tonhoehe faellt
    f0_ = 95 if brk else 170
    ph_ = 2 * pi * np.cumsum(f0_ * (1 - 0.35 * t_ / t_[-1])) / sr_
    x_ += np.sin(ph_) * np.exp(-t_ / (0.07 if brk else 0.018)) * (1.0 if brk else 0.8)
    # Knirschen: Rauschen, Bandpass, schnell abklingend
    b_, a_ = sg_.butter(2, [350 / (sr_ / 2), 2600 / (sr_ / 2)], "band")
    nz_ = sg_.lfilter(b_, a_, rng_.standard_normal(n_))
    nz_ /= np.abs(nz_).max()
    x_ += nz_ * np.exp(-t_ / (0.12 if brk else 0.02)) * (0.9 if brk else 0.7)
    # einzelne Brocken/Kiesel: kurze, unterschiedlich helle Klicks, zum Ende seltener und leiser
    k_ = 46 if brk else 4
    for i_ in range(k_):
        st_ = int(abs(rng_.normal(0, 0.33 if brk else 0.03)) * sr_) % n_
        ln_ = int(sr_ * rng_.uniform(0.004, 0.014))
        if st_ + ln_ >= n_:
            continue
        fc_ = rng_.uniform(600, 2400)
        bb_, aa_ = sg_.butter(2, [fc_ * 0.6 / (sr_ / 2), min(0.95, fc_ * 1.4 / (sr_ / 2))], "band")
        g_ = sg_.lfilter(bb_, aa_, rng_.standard_normal(ln_)) * np.exp(-np.arange(ln_) / (ln_ / 4))
        x_[st_:st_ + ln_] += g_ / (np.abs(g_).max() + 1e-9) * rng_.uniform(0.25, 0.7) * (1 - st_ / n_)
    x_[:8] *= np.linspace(0, 1, 8)
    f_ = int(sr_ * 0.02); x_[-f_:] *= np.linspace(1, 0, f_)
    x_ = np.tanh(x_ / np.abs(x_).max() * 1.6) / np.tanh(1.6)
    q_ = np.clip(np.round(x_ * 122), -127, 127).astype(np.int8)
    return q_.tobytes() + (b"\0" if len(q_) % 2 else b"")


_bp_, _bc_, _bd_ = build_pick, build_clink, build_poddock
build_pick = lambda: _soften(_bp_(), 11025)
build_clink = lambda: _soften(_bc_(), 11025, 2000)
build_poddock = lambda: _soften(_bd_(), 16574)


def build_sboom():
    """0.88 (soleil0815: kleine Explosion klang wie eine Snare): wieder soleil0815s Explosion, nur mit weniger
    Bass-Schlag darunter und kuerzer ausklingend - klar eine Explosion, aber leichter als beim Boss."""
    x = np.frombuffer(_punch("sfx_10_explosion", 2.6, 0.8, sub=0.35), np.int8).astype(float)
    n = min(len(x), 6400)
    x = x[:n] * np.minimum(1, np.linspace(n / 1800, 0, n))
    b = np.clip(x, -127, 127).astype(np.int8).tobytes()
    return b + b"\0" * (len(b) % 2)


def build_warn():
    """0.89 (soleil0815: "dieses Duet-Duet klingt doof, passt nicht rein"): Warnung vor einem Boss-Angriff als
    tiefes, kurzes Anschwellen eines rauen Brummens - man hoert es ueber der Musik, aber es piept nicht."""
    sr = 16574
    n = int(sr * 0.24); t = np.arange(n) / sr
    f = 150 - 50 * t / t[-1]
    ph = np.cumsum(f) / sr
    x = (ph % 1) * 2 - 1 + 0.6 * ((ph * 1.007 % 1) * 2 - 1) + 0.35 * np.sin(2 * np.pi * ph * 3)
    x += 0.25 * np.random.default_rng(3).uniform(-1, 1, n) * np.exp(-t / 0.03)
    x = np.convolve(x, np.ones(5) / 5, mode="same")
    env = np.minimum(1, t / 0.03) * np.exp(-np.maximum(0, t - 0.08) / 0.07)
    x = np.tanh(x * env * 1.8)
    b = (x / np.abs(x).max() * 118).astype(np.int8).tobytes()
    return b + b"\0" * (len(b) % 2)


def build_doom():
    """0.89 Boss naht (soleil0815: "da erwarte ich was Archaisches"): tiefes Grollen aus der Erde, darueber ein
    metallisches Aechzen, das langsam absinkt. Abgespielt mit Periode 600 (5,9 kHz)."""
    sr = 3546895 / 600
    n = int(sr * 1.6); t = np.arange(n) / sr
    rng = np.random.default_rng(17)
    nz = rng.uniform(-1, 1, n)
    rum = np.convolve(nz, np.ones(24) / 24, mode="same") * 3.0
    sub = np.sin(2 * np.pi * np.cumsum(48 - 12 * t / t[-1]) / sr)
    gf = 150 - 60 * t / t[-1]
    ph = np.cumsum(gf) / sr
    groan = ((ph % 1) * 2 - 1) * (0.6 + 0.4 * np.sin(2 * np.pi * 5.5 * t)) * 0.5
    groan = np.convolve(groan, np.ones(4) / 4, mode="same")
    x = 0.9 * sub + 0.7 * rum + groan
    env = np.minimum(1, t / 0.35) * np.minimum(1, (t[-1] - t) / 0.45)
    x = np.tanh(x * env * 1.6)
    b = (x / np.abs(x).max() * 120).astype(np.int8).tobytes()
    return b + b"\0" * (len(b) % 2)


def build_roar():
    """Boss-Gebruell: tiefes, raues Grollen, das absinkt (Auftritt und Phasenwechsel), 0,9 s"""
    sr = 16574
    n = int(sr * 0.9); t = np.arange(n) / sr
    f = 95 * np.exp(-t * 0.9) + 38
    ph = 2 * np.pi * np.cumsum(f) / sr
    x = 0.7 * (2 * ((ph / (2 * np.pi)) % 1) - 1) + 0.5 * np.sin(ph * 0.5) + 0.35 * np.sin(ph * 2.01)
    x *= 1 + 0.5 * np.sin(2 * np.pi * 23 * t)                       # Flattern
    nz = np.random.default_rng(9).uniform(-1, 1, n)
    nz = np.convolve(nz, np.ones(12) / 12, "same") * 3
    x = x + 0.6 * nz
    env = np.minimum(1, t / 0.05) * np.exp(-t / 0.55)
    x = np.tanh(x * env * 2.5)
    b = (x / np.abs(x).max() * 126).astype(np.int8).tobytes()
    return b + b"\0" * (len(b) % 2)


def build_core():
    """Treffer auf die Schwachstelle: tiefer, satter Schlag (Gegenstueck zum hellen Klonk der Panzerung)"""
    sr = 16574
    n = int(sr * 0.11); t = np.arange(n)
    f = 260 * np.exp(-t / 500) + 70
    x = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t / 700)
    x += 0.35 * np.random.default_rng(4).uniform(-1, 1, n) * np.exp(-t / 120)
    b = (np.clip(x * 1.3, -1, 1) * 124).astype(np.int8).tobytes()
    return b + b"\0" * (len(b) % 2)


LEVELS = [
    dict(n=1, mod="level1", mode=0, bg="cave", msg=0, song=0, theme="ruin", boulder=True, gemworld=True, fgpal={7: (26, 78, 34), 8: (86, 176, 66)},
         # 0.92: keine Einstuerze mehr in Level 1 - im dicken Gemini-Fels blieb ein eckiges Loch stehen (soleil0815s Foto)
         # 0.96 Metroidvania (soleil0815: "es soll sich aufbauen"): Kettenblitz am Start, Dash als einzige neue
         # Faehigkeit - Kapsel kurz vor der ersten Sperre, dann Sperrlinien (gates.py), Membran vor der Arena
         gates=[("memb", 440, 12, 12)],
         abcaps={"B": "arc"},      # 0.103 (soleil0815: "fast ein Cheat"): Kettenblitz erst in 1-2, kurz vor einem Hinterhalt
         # 0.97 (soleil0815: Faehigkeiten oefter nutzen): drei Dash-Sperren statt zwei
         plan=[("dash", "memb", 60, 180, True), ("dash", "memb", 190, 300, False), ("dash", "memb", 310, 400, False),
               ("dash", "memb", 400, 470, False),    # 0.122 (soleil0815: "man kann einfach geradeaus durchrennen"): mehr Pflicht-Sperren
               ("dash", "memb", 168, 207, False)],   # 0.123: dritte Membran in 1-1 (Gang wird bei Bedarf ausgeformt)
         secrets=[(110, 180), (190, 330), (340, 400)], rests=[(100, 240), (330, 380)],       # 0.99
         auto_amb=[0.33, 0.55, 0.78],                                                        # 0.101
         events=[("secret", 3, 5, 55, 57),
                 ("ambush", 80, 84, 38, 4), ("ambush", 100, 104, 58, 4), ("ambush", 194, 198, 20, 3), ("ambush", 284, 288, 58, 5),
                
                 ("chase", 314, 318, 58, 4968, 5584), ("guard", 205, 209, 20, 219), ("guard", 414, 419, 38, 426)],
         # 0.81: keine Farbzonen mehr - sie stammten aus der alten Grafik (0.54) und faerbten soleil0815s Gemini-Fels
         # beige/grau, die Traeger gelb und ab Spalte 313 den Fels fast schwarz (sah aus wie fehlende Felsen)
         ),
    dict(n=3,
         ersatz={"A": ["arc"]},   # 0.149 (soleil0815): Kettenblitz am Anfang von 2-1 nachholen, falls in 1-2 liegen gelassen
         # 0.96: Kugel und Schutz (Haken kommt ins Labor) - Kapsel jeweils kurz vor der ersten Sperre, Sperrlinien
         # (Tunnel, Laser), Laserzaun vor der Arena. Geheime Kammer am Start: mit der Kugel (zurueckgehen)
         gates=[("memb", 440, 6, 18)],      # 0.103: Membran vor der Arena (der Schutz fuer Laser kommt erst in 3-1)
         # 0.97: dazu eine Dash-Membran aus Level 1 (Kombination: Kugel, Dash, Kugel, Schutz)
         plan=[("ball", "tunnel", 40, 200, True), ("dash", "memb", 150, 250, False), ("ball", "tunnel", 255, 340, False),
               ("ball", "tunnel", 135, 190, False), ("dash", "memb", 60, 110, False),   # 0.123: 2-1 mehr Pflicht-Sperren
               ("dash", "memb", 340, 400, False), ("hook", "pit", 380, 460, False), ("ball", "tunnel", 430, 480, False),
               ],   # 0.122 (soleil0815: "mehr mit den Faehigkeiten arbeiten, um weiterzukommen"): 2-2 mit Dash, Haken, Kugel
               # 0.103 Fortschritt (soleil0815): 2-1 Kugel, 2-2 Haken - der Schutz (Aegis) kommt erst in 3-1
         niches=(140, 420, 3), niche_caps="hook", auto_amb=[0.2, 0.5, 0.75],   # 0.101: mehr Hinterhalte   # Haken: Nischen mit Extras in der Decke (Kapsel vor der ersten)
         carves=[("carve", 6, 50, 13, 51, 0), ("carve", 2, 46, 5, 51, 0)],
         extras=[("oneup", 3, 51), ("crystal", 4, 51), ("crystal", 5, 51), ("heart", 2, 51)],
         events=[("secret", 160, 165, 40, 43), ("collapse", 57, 62, 30), ("ambush", 163, 168, 20, 4), ("ambush", 330, 334, 41, 4),
                 ("chase", 302, 306, 58, 4760, 6840), ("guard", 405, 410, 23, 424, 6)],   # 0.129 (soleil0815: "das Vieh, das sich so kreiselmaessig dreht - der ist geil"): der Springer mit Chromring ist zurueck (0.121 war er dem Hammerwaechter gewichen)
         # 0.83: soleil0815s Gemini-Giesserei (gemfoundry.py), keine Farbzonen mehr
         dense=True, fillempty=True, heartgap=60,   # 0.163 (soleil0815: "in der Giesserei duenn - Massstab 1-1/1-2, dazu mehr Herzen")
         mod="level3", mode=0, bg="foundry", msg=17, song=3, theme="foundry", boss=2, cyc=0.38, disk=2, gemworld=True, gw="foundry",
         fgpal={7: (170, 50, 14), 8: (255, 210, 90)}),
    dict(n=4, puzzle=0.6, plan=[("shield", "laser", 90, 200, True), ("dash", "memb", 232, 249, False),   # 0.106: Dash direkt vor der Hakengrube (Kombi)
                    ("hook", "pit", 200, 300, False),     # 0.103: Aegis-Kapsel in 3-1
                    ("dash", "memb", 250, 340, False), ("card", "kdoor", 140, 240, True),
                    ("dash", "memb", 340, 368, False),    # 0.106: Raetsel in 3-2 - Dash, dann Kugel durch den Tunnel
                    ("ball", "tunnel", 370, 430, False), ("shield", "laser", 400, 456, False),   # 0.96: alles Gelernte
                    ("card", "kdoor", 420, 456, True)],   # 0.164o (soleil0815: "3-2 zum Boss zu schnell"): Laserzaun am Anfang,
                                                          # Labortuer vor dem Boss - die Karte liegt weit hinten im Labyrinth
         events=[("ambush", 136, 140, 38, 4), ("ambush", 280, 284, 38, 5), ("guard", 392, 396, 38, 410, 2)],
         cutrange=(285, 330),                                                               # 0.102: Hakengrube (251) in 3-1
         fillempty=True,                                                                    # 0.129: leere Raeume beleben
         auto_amb=[0.42, 0.7],                                                              # 0.101
         # 0.99: Gemini-Labor - Farbzonen nur noch hell/dunkel (kein Gruen mehr), 224-272 Stromausfall: nur Lichter leuchten
         zones=[(104, (0, 1.0, 1.0), (0, 1.0, 1.0)), (224, (0, .7, .4), (0, .8, .25), True), (272, (0, 1.0, 1.0), (0, 1.0, 1.0)), (320, (0, .9, .88), (0, .9, .85))], mod="level4", mode=0, bg="lab", msg=29, song=5, theme="foundry", boss=3, cyc=0.30, disk=2, gemworld=True, gw="lab",
         fgpal={2: (12, 34, 44), 3: (20, 58, 66), 4: (34, 92, 96), 7: (16, 70, 130), 8: (110, 220, 255)}),
    # 0.60: Sky Raid als R-Type-Seitenscroller: Schlachtschiff mit Hangar, Biomech-Nest, Waechter im Flug
    dict(n=2,       # 0.114: keine Farbzonen mehr (sie faerbten soleil0815s Stadt gruen und lila)
         events=[ ("ambush", 243, 247, 22, 4), ("ambush", 310, 314, 22, 3),   # 0.121: im Nest und im Stollen
                 ("guard", 204, 208, 20, 228, 3),       # 0.115: soleil0815s Bio-Kreuzer (erster Waechter)
                 ("guard", 336, 340, 22, 356, 3),],     # 0.121: Kanonenboot im offenen Himmel
         mod="level2", mode=1, bg="sky", msg=4, song=1, theme="ruin", disk=3, gemworld=True, gw="sky",   # 0.114: soleil0815s Blaetter
         fgpal={}),   # 0.115: Farben kommen aus gemsky.FGPAL_SKY (an soleil0815s Blaetter angepasst)
    # 0.59: Stage 5 "Ore Belt" - erstes hohes Fluglevel (448 x 56), Kamera folgt dem Gleiter auch senkrecht
    dict(n=5, mod="level5", mode=1, bg="belt", msg=38, song=6, theme="asteroid", boss=4, disk=3, flyfree=1, camy=316, arenay=332, cyc=0.34,
         fgpal=__import__("orebelt").FGPAL5,      # 0.124: Farben aus soleil0815s Erzfels (tuerkise Adern)
         bgfixed=__import__("orebelt").BGFIXED),  # 0.124: keine Farbzonen mehr (verfaelschten soleil0815s Farben)
]
# 0.102 (soleil0815): jedes Lauf-Level in zwei Abschnitte - A (Erkunden, Ausgang am Ende), B (neue Mechanik, Boss).
_EXP = []
for _L in LEVELS:
    if _L.get("mode", 0) == 0 and _L["n"] in (1, 3, 4):
        _EXP.append(dict(_L, part="A", noboss=True))
        _EXP.append(dict(_L, part="B", n={1: 6, 3: 7, 4: 8}[_L["n"]], base=_L["n"], disk=4,                # 0.102: zweite Abschnitte auf Diskette 4 (soleil0815)
                        
                         flood={1: "acid", 3: "lava", 4: "water"}.get(_L["n"]), bgpanel={1: 0, 3: 1, 4: 2}[_L["n"]],
                         puzzle={3: 0.6, 4: 0.55}.get(_L["n"])))     # 0.106: Raetselraum ab 2-2     # 0.102: 2-2 Schmelze steigt
    else:
        _EXP.append(_L)
LEVELS = _EXP
# 0.125 (soleil0815: "dann das Tal"): nach dem Absturz (Bild nach dem Erzfresser) zwei Lauf-Abschnitte im Tal - ohne
# Waffen, ohne Kaempfe. 1: Kugel im Wrack, spaeter der Haken. 2: Dash, kurz vor dem Ausgang der Kettenblitz, damit
# die Waffenkiste aufsprengen (game.s: Abschnitte 8 und 9 = Tal, Extra-Art 17 = Waffenkiste).
# 0.126 (soleil0815: "Was ist 'n das fuer 'ne Scheisse" - "verschachteltes Level", "Logikraetsel", "ueberwucherte Ruinen"):
# das Tal neu aus soleil0815s Blaettern tal2_* (gemtal2.py), Karten von Hand (level9/10.py) mit Raetseln (tal.s):
# Energieknoten, Runenbloecke auf Druckplatten (Saeule hebt sich, Wasser laeuft ab), Runenschalter, Spiegel und Strahl.
import level9 as _l9, level10 as _l10
LEVELS.append(dict(n=9, mod="level9", mode=0, bg="tal", msg=77, song=0, theme="ruin", gemworld=True, gw="tal", base=9,
                   fgpal=__import__("gemtal2").FGPAL_TAL, noboss=True, disk=2, tal=1, cyc=0.45, puz=True,
                   gates=list(_l9.GATES), _gl=list(_l9.GL), events=list(_l9.EVENTS), tabs=list(_l9.TABS),
                   **({"crate": _l9.CRATE} if hasattr(_l9, "CRATE") else {})))
LEVELS.append(dict(n=10, mod="level10", mode=0, bg="tal", msg=77, song=0, theme="ruin", gemworld=True, gw="tal", base=9,
                   fgpal=__import__("gemtal2").FGPAL_TAL, noboss=True, disk=4, tal=2, cyc=0.45, puz=True,
                   gates=list(_l10.GATES), _gl=list(_l10.GL), events=list(_l10.EVENTS), tabs=list(_l10.TABS),
                   **({"crate": _l10.CRATE} if hasattr(_l10, "CRATE") else {})))
# 0.131 (soleil0815: "zwei Action-Abschnitte vor dem Endboss, die Faehigkeiten staerker nutzen - Rolle, Dash, Haken"):
# 7-1 THE SPIRE - Turmaufstieg (Hakenringe, broeckelnde Plattformen, Aufwind), 7-2 NEXUS CORE - Maschinenherz
# (Dash-Barrieren, Rollschaechte unter Stampfern, Zeit-Schotts), am Ende der Endboss Nexus Heart. Karten von Hand
# (level11/12.py), Grafik aus soleil0815s Blaettern g131_* (gemspire/gemcore.py). Diskette 5.
import level11 as _l11, level12 as _l12
# 0.132 (soleil0815: "lieblos dahingerotzt - das muss das Highlight werden, Raetsel und Action"): 7-1 REACTOR neu - dunkler
# Maschinenstil in Giftgruen (gemreactor.py), Raetsel wie im Tal (Energieknoten, Kiste/Druckplatte/Kuehlmittel),
# Geblaese, Panzertore, am Ende der Vorboss NEXUS HEART.
LEVELS.append(dict(n=11, mod="level11", mode=0, dense=True, fillempty=True, heartgap=60, heartkeep=((215, 41),), bg="reactor", msg=87, song=5, theme="ruin", gemworld=True, gw="reactor", base=11,
                   fgpal=__import__("gemreactor").FGPAL_REACTOR, boss=5, disk=5, cyc=0.40, hand=True, puz=True, puzmod="gemreactor",
                   gates=list(_l11.GATES), _gl=list(_l11.GL), events=list(_l11.EVENTS), mech=list(_l11.MECH)))
LEVELS.append(dict(n=12, mod="level12", mode=0, dense=True, fillempty=True, heartgap=60, bg="core", msg=88, song=3, theme="foundry", gemworld=True, gw="core", base=12,
                   fgpal=__import__("gemcore").FGPAL_CORE, boss=6, disk=5, cyc=0.36, hand=True, puz=True, puzmod="gemreactor",
                   gates=list(_l12.GATES), _gl=list(_l12.GL), events=list(_l12.EVENTS), mech=list(_l12.MECH)))
FLY_CAMY = 184
BGCAP = int(os.environ.get("BGCAP", 880))       # 0.109: hoechstens so viele Hintergrundkacheln je Level (Chip-RAM)
BGMAXD = float(os.environ.get("BGMAXD", 40))     # 0.109: und nur fast gleiche zusammenlegen
MAXTW, MAXTH = 480, 64        # groesste Karte (bestimmt Puffergroessen und Speicherbedarf)
DECOMAX = 135168              # 0.118: Deko-Block in musbufA hoechstens so gross - dahinter liegen Zusatzkacheln
ATMOEND = 162560              # 0.120: Deko + Hintergrundgeraeusche (DC_ATMO + ATMOBUF) enden spaetestens hier
LDIM = {}                     # Kartengroesse je Level (Spalten, Zeilen)


# Heldenfarben 9-11 und 13-15 tauschen: Sprite 4 (Schuesse, nicht attached) zeigt die Bankfarben 9-11,
# dort liegen damit die Leuchtfarben der Schuesse.
HPERM = list(range(16))
for _a, _b in ((9, 13), (10, 14), (11, 15)):
    HPERM[_a], HPERM[_b] = _b, _a


def encode_hero_frames(frames):
    """Indexbilder 48x48 -> Sprite-Daten im 32-Bit-Format (FMODE SPR32): 2 attached Paare je Bild,
    je Sprite: POS,0,CTL,0 / je Zeile Daten A (32 Bit), Daten B (32 Bit) / Endmarke 8 Byte."""
    data = bytearray()
    for f in frames:
        g = np.zeros((f.shape[0], 64), np.uint8)
        g[:, :f.shape[1]] = np.array(HPERM, np.uint8)[f]
        for s_ in range(2):
            part = g[:, s_ * 32:(s_ + 1) * 32]
            for spr in range(2):
                data += struct.pack(">HHHH", 0, 0, 0, 0)
                for y in range(SPR_H):
                    row = part[y]
                    a = b = 0
                    for x in range(32):
                        v = int(row[x])
                        if spr == 0:
                            a |= (v & 1) << (31 - x); b |= ((v >> 1) & 1) << (31 - x)
                        else:
                            a |= ((v >> 2) & 1) << (31 - x); b |= ((v >> 3) & 1) << (31 - x)
                    data += struct.pack(">II", a, b)
                data += struct.pack(">II", 0, 0)
    return bytes(data)


def puzzle_room(n, m, L, objs):
    """0.106 (soleil0815: "Raetselraeume, in denen man zwei Faehigkeiten kombinieren muss" - ab 2-2): neben dem Weg
    eine Kammer im Fels. Eingang: leuchtende Membran (nur mit dem Dash), dahinter eine 18 breite Stachelgrube mit
    drei Ringen an der Decke (nur mit dem Haken), am Ende der Lohn (Kristalle, Herz bzw. Waffenkraft).
    Die Kammer ist Zusatz - der Weg zum Ausgang fuehrt nicht hindurch."""
    import doors as _d, gates as _g
    st_ = [(tx, ty) for k, tx, ty in objs if k == "start"][0]
    bo_ = [(tx, ty) for k, tx, ty in objs if k == "boss"]
    gx_ = (bo_[0][0] if bo_ else m.shape[1] - 40) - 12
    mo_ = _g.apply(m, L.get("gates", []), reach=True) if L.get("gates") else m
    d0_, _ok = _d._dist(mo_, st_, gx_)
    H_, W_ = m.shape
    used_ = [g[1] for g in L.get("gates", [])] + [e[1] for e in L.get("events", [])]
    sol_ = lambda r, c: 0 <= r < H_ and 0 <= c < W_ and m[r, c] in (1, 3, 4, 5, 17)
    emp_ = lambda r, c: 0 <= r < H_ and 0 <= c < W_ and m[r, c] == 0
    want_ = int(W_ * L.get("puzzle", 0.6))
    LW_, OH_ = 1 + 2 + 18 + 4, 6                      # Breite (Membran, Anlauf, Grube, Lohn), offene Hoehe
    best_ = (0, None)
    caps_ = [g[1] for g in L.get("gates", []) if g[0] == "caps"]
    after_ = max(caps_) + 6 if caps_ else 20                # erst hinter den Kapseln (Haken muss man schon haben)
    for (cx_, cy_) in sorted(d0_, key=lambda t: abs(t[0] - want_)):
        if any(abs(cx_ - u_) < 12 for u_ in used_) or cx_ < after_ or cx_ > gx_ - 30:
            continue
        if not all(emp_(cy_ - k_, cx_) for k_ in (1, 2, 3)) or not sol_(cy_, cx_):
            continue
        for dir_ in (1, -1):
            w_ = cx_ + dir_
            cols_ = [w_ + dir_ * i_ for i_ in range(LW_ + 1)]
            rows_ = range(cy_ - OH_ - 1, cy_ + 4)
            fr_ = sum(sol_(r_, c_) for c_ in cols_ for r_ in rows_) / (len(cols_) * len(rows_))
            if fr_ > best_[0]:
                best_ = (fr_, (cx_, cy_, dir_))
            if fr_ < 0.8 or not all(0 <= c_ < W_ for c_ in cols_) or cy_ - OH_ - 1 < 1 or cy_ + 4 >= H_:
                continue
            if any(min(cols_) <= o_[1] <= max(cols_) and cy_ - OH_ - 1 <= o_[2] <= cy_ + 4 for o_ in objs):
                continue
            if any(min(cols_) <= x_ <= max(cols_) and cy_ - OH_ - 1 <= y_ <= cy_ + 4 for (x_, y_) in d0_ if (x_, y_) != (cx_, cy_)):
                continue                               # dort laeuft man schon - nichts zuschuetten
            keep_ = m.copy()
            for c_ in cols_:                            # erst versiegeln, dann aushoehlen
                for r_ in rows_:
                    m[r_, c_] = 1 if m[r_, c_] not in (3, 4, 5, 17) else m[r_, c_]
            for i_, c_ in enumerate(cols_[:-1]):
                if i_ == 0:
                    m[cy_ - OH_:cy_, c_] = 4                # Membran (im Spiel Stahl + Membran-Bob)
                else:
                    m[cy_ - OH_:cy_, c_] = 0
            pit_ = cols_[3:3 + 18]
            for c_ in pit_:
                m[cy_:cy_ + 2, c_] = 0
                m[cy_ + 2, c_] = _g.SPIKE
            lohn_ = sorted(cols_[21:24], key=lambda c: abs(c - w_))
            for j_, c_ in enumerate(lohn_):
                m[cy_ - 1, c_] = (18, 18, 19 if n in (7, 4) else 21)[j_]
            gl_ = L.get("gates", []) + [("memb", w_, cy_ - OH_, OH_)]
            mo2_ = _g.apply(m, gl_, reach=True)
            for g__ in gl_:
                if g__[0] in ("memb", "laser", "kdoor"):
                    for c__ in range(g__[1] - 1, g__[1] + 3):
                        if 0 <= c__ < mo2_.shape[1]:
                            sl__ = mo2_[g__[2]:g__[2] + g__[3], c__]
                            sl__[sl__ == 4] = 0
            d2_, ok2_ = _d._dist(mo2_, st_, gx_)
            dz_, _z = _d._dist(m, st_, gx_)              # Membran zu: Lohn darf nicht erreichbar sein
            if (_ok and not ok2_) or any(abs(x_ - c_) <= 1 and abs(y_ - cy_) <= 1 for (x_, y_) in dz_ for c_ in lohn_):
                m[:, :] = keep_
                continue
            p0_ = min(pit_)
            for k_ in (3, 8, 13):
                L["gates"].append(("anchor", p0_ + k_, cy_ - OH_))
            L["gates"].append(("memb", w_, cy_ - OH_, OH_))
            print(f"  Raetselraum (Dash + Haken) bei Spalte {min(cols_)}-{max(cols_)}, Boden {cy_}, Eingang Spalte {w_}")
            L["_puzzle"] = (w_, cy_)
            return m
    print(f"  Raetselraum: kein Platz im Fels gefunden (bester Ort {best_[1]} zu {best_[0]:.0%} Fels)")
    return m


def wall_check(n, m, L, objs):
    """0.106 (soleil0815: "eine zerschiessbare Wand, die nirgendwo hinfuehrt - weg oder mit Sinn"): jede rissige Wand
    (Kachel 23) muss etwas oeffnen - Geheimraum, Lohn, Weg oder Abkuerzung (>= 12 Schritte). Sonst wird sie Fels.
    Geprueft auf der fertigen Karte: Erreichbarkeit mit allen Rissen zu gegen mit diesem einen Riss offen."""
    import doors as _d
    from scipy import ndimage as _nd
    st_ = [(tx, ty) for k, tx, ty in objs if k == "start"]
    if not st_ or not (m == 23).any():
        return m
    st_ = st_[0]
    bo_ = [(tx, ty) for k, tx, ty in objs if k == "boss"]
    gx_ = (bo_[0][0] if bo_ else m.shape[1] - 40) - 12
    items_ = {(tx, ty) for k, tx, ty in objs if k not in ("start", "boss")}
    ys_, xs_ = np.nonzero((m >= 18) & (m <= 22))
    items_ |= set(zip(xs_.tolist(), (ys_ + 1).tolist()))
    secs_ = [(e[1], e[2], e[3], e[4]) for e in L.get("events", []) if e[0] == "secret"]
    base_ = m.copy()
    base_[base_ == 24] = 0                         # Scheinfels: dahinter liegt der Geheimraum
    import gates as _g
    base_ = _g.apply(base_, L.get("_gl", []), reach=True)
    for g__ in L.get("gates", []):
        if g__[0] in ("memb", "laser", "kdoor"):
            for c__ in range(g__[1] - 1, g__[1] + 3):
                if 0 <= c__ < base_.shape[1]:
                    sl__ = base_[g__[2]:g__[2] + g__[3], c__]
                    sl__[sl__ == 4] = 0
    d0_, ok0_ = _d._dist(base_, st_, gx_)
    best0_ = min([v for (x, y), v in d0_.items() if x >= gx_] or [10 ** 6])
    # 0.107 (soleil0815: "eine Wand, die man nicht zerschiessen kann - oder so halb"; "Gegner im verschlossenen Raum"):
    # eine Wand ist EIN Stueck (benachbarte Risse gehoeren zusammen, auch ueber eine Kachel Luecke), und sie wird nur
    # Fels, wenn hinter ihr wirklich gar nichts Neues erreichbar ist (kein Standplatz, kein Weg, keine Abkuerzung).
    # Luecken in einer Wandspalte (z. B. ein Kristall mitten in der Wand) werden Wand - sonst steht sie "halb" da
    lab0_, nn0_ = _nd.label(_nd.binary_dilation(m == 23, structure=np.ones((3, 1), bool)))
    for i_ in range(1, nn0_ + 1):
        ys_, xs_ = np.nonzero((lab0_ == i_) & (m == 23))
        for c_ in set(xs_.tolist()):
            rr_ = ys_[xs_ == c_]
            for r_ in range(rr_.min(), rr_.max() + 1):
                if m[r_, c_] != 23 and m[r_, c_] not in (1, 4, 5):
                    print(f"  Rissige Wand Spalte {c_}: Luecke in Zeile {r_} (Inhalt {m[r_, c_]}) wird Wand")
                    m[r_, c_] = 23
    grp_ = _nd.binary_dilation(m == 23, structure=np.ones((3, 3), bool), iterations=1)
    lab_, nn_ = _nd.label(grp_)
    for i_ in range(1, nn_ + 1):
        cells_ = (lab_ == i_) & (m == 23)
        if not cells_.any():
            continue
        m2_ = base_.copy(); m2_[cells_] = 0
        d1_, ok1_ = _d._dist(m2_, st_, gx_)
        new_ = set(d1_) - set(d0_)
        why_ = None
        yy0_, xx0_ = np.nonzero(cells_)
        if any(any(abs(x - a) <= 2 and -2 <= b - y <= 4 for (a, b) in items_) for (x, y) in new_) or \
                any(xx0_.min() - 5 <= a <= xx0_.max() + 5 and yy0_.min() - 3 <= b <= yy0_.max() + 4 for (a, b) in items_):
            why_ = "Lohn"                              # (auch: Lohn liegt gleich hinter der Wand)
        elif any(a <= x <= b and r0 <= y - 1 <= r1 + 1 for (x, y) in new_ for (a, b, r0, r1) in secs_):
            why_ = "Geheimraum"
        elif ok1_ and not ok0_:
            why_ = "Weg"
        elif new_:
            why_ = f"oeffnet {len(new_)} neue Standplaetze"
        else:
            best1_ = min([v for (x, y), v in d1_.items() if x >= gx_] or [10 ** 6])
            if best0_ - best1_ >= 6:
                why_ = "Abkuerzung"
        yy_, xx_ = np.nonzero(cells_)
        if why_:
            print(f"  Rissige Wand Spalte {xx_.min()}-{xx_.max()}, Zeile {yy_.min()}-{yy_.max()}: {why_}")
        else:
            ring_ = _nd.binary_dilation(cells_, structure=np.ones((3, 3), bool)) & ~cells_
            vals_ = [v for v in m[ring_].tolist() if v in (1, 3, 4, 5, 17)]
            fill_ = max(set(vals_), key=vals_.count) if vals_ else 1       # wie die Wand drumherum (kein Fremdkoerper)
            m[cells_] = fill_
            print(f"  Rissige Wand Spalte {xx_.min()}-{xx_.max()}, Zeile {yy_.min()}-{yy_.max()}: fuehrt nirgendwo hin -> ganz Fels ({fill_})")
    return m


def enemy_reach_check(n, m, L, objs, spawns):
    """0.107 (soleil0815: "ein Gegner steckt in einem verschlossenen Raum"): jeder Gegner am Boden muss in einem Raum
    stehen, in den der Held hineinkommt (Luft zusammenhaengend mit dem Start, rissige Waende und Sperren offen).
    Sonst bricht der Bau ab."""
    from scipy import ndimage as _nd
    import gates as _g
    st_ = [(tx, ty) for k, tx, ty in objs if k == "start"]
    if not st_:
        return
    import doors as _dq
    air_ = _g.apply(m, L.get("gates", []), reach=True)
    air_ = ~np.isin(air_, [v for v in _dq.SOLID if v not in (23, 24)])
    for g__ in L.get("gates", []):
        if g__[0] in ("memb", "laser", "kdoor"):
            air_[g__[2]:g__[2] + g__[3], max(0, g__[1] - 1):g__[1] + 3] = True
    lab_, _n = _nd.label(air_)
    sx_, sy_ = st_[0]
    home_ = lab_[min(sy_ - 1, m.shape[0] - 1), sx_]
    bad_ = []
    for q_ in spawns:
        t_ = q_[0] & 0xff
        cx_, cy_ = q_[1] // 16 + 1, q_[2] // 16 + 1
        if 0 <= cy_ < m.shape[0] and 0 <= cx_ < m.shape[1] and home_ and lab_[cy_, cx_] not in (0, home_):
            bad_.append((t_, cx_, cy_))
    if bad_:
        raise SystemExit(f"FEHLER Level {n}: Gegner in unerreichbarem Raum: {bad_}")
    print(f"  Gegner-Pruefung: alle {len(spawns)} Gegner in erreichbaren Raeumen")


def fit_check(n, m, L, decol):
    """0.104 (soleil0815: "nichts darf wie reingeklebt aussehen"): jedes gesetzte Teil muss sauber sitzen.
    Sperren: Decke und Boden gerade (3 Spalten fest), daneben frei. Becken: fester Boden, Rand fest.
    Was nicht passt, bricht den Bau ab (Ausgabe: Art, Spalte, Grund)."""
    H_, W_ = m.shape
    sol = lambda r, c: 0 <= r < H_ and 0 <= c < W_ and m[r, c] in (1, 3, 4, 5, 25)
    bad = []
    for g in L.get("gates", []):
        if g[0] in ("memb", "laser"):
            c, t, ln = g[1], g[2], g[3]
            if not all(sol(t - 1, cc) for cc in (c - 1, c, c + 1)):
                bad.append((g[0], c, "Decke nicht gerade"))
            if not all(sol(t + ln, cc) for cc in (c - 1, c, c + 1)):
                bad.append((g[0], c, "Boden nicht gerade"))
            if any(sol(r, cc) for r in range(t, t + ln) for cc in (c - 1, c + 1)):
                bad.append((g[0], c, "ragt in den Fels"))
    if L.get("mode", 0) == 0 and not L.get("noboss") and L.get("gates") is not None and "_bosscheck" not in L:
        L["_bosscheck"] = 1                  # 0.104: der Boss wird ohne Maske gezeichnet - in seinem Rechteck
        for c in range(W_ - 15, W_ - 2):     # (ab 80 Pixel im Arenabild, Zeilen 16-23) darf nichts liegen
            for r in range(16, 24):
                if m[r, c] != 0:
                    bad.append(("Arena", c, f"Kachel {m[r, c]} im Boss-Rechteck (Zeile {r}) - waere unsichtbar"))
                    break
    pw = L.get("_poolw", 3)
    for (c0, cy) in L.get("_pools", []):
        if not all(sol(cy + 2, cc) for cc in range(c0, c0 + pw)) or not (sol(cy, c0 - 1) and sol(cy, c0 + pw)):
            bad.append(("Becken", c0, "Rand oder Boden offen"))
    for d in decol:
        k, x, y = d[0], d[1], d[2]
        size = {8: (32, 32), 9: (48, 64), 10: (32, 24), 11: (48, 40), 12: (16, 16)}.get(k)
        if not size:
            continue
        c0, c1, rb = x // 16, (x + size[0] - 1) // 16, (y + size[1]) // 16
        if k in (8, 9, 10) and not all(sol(rb, cc) for cc in range(c0, c1 + 1)):
            bad.append((f"Deko {k}", c0, "steht nicht auf festem Boden"))
        if any(sol(r, cc) for r in range(y // 16, rb) for cc in range(c0, c1 + 1)) and k != 11:
            bad.append((f"Deko {k}", c0, "steckt im Fels"))
    for b_ in bad:
        print(f"  SITZT NICHT: {b_[0]} bei Spalte {b_[1]}: {b_[2]}")
    assert not bad, f"Level {n}: {len(bad)} Teile sitzen nicht sauber"
    print(f"  Sitz-Pruefung: alle Teile sauber")
    return m


def pockets(n, m, objs, L):
    """0.101: keine abgeschlossenen Raeume. Luft, die vom Start aus nicht erreichbar ist (Sperren, Tueren,
    Geheimwaende, Kristallwaende zaehlen als durchlaessig), wird geoeffnet: eine duenne Felswand (1-2 Spalten,
    3 Reihen ueber einem Boden) zum Hauptweg wird zur Geheimwand mit Rissen. Kleine leere Taschen werden Fels.
    Liegt dann noch etwas in einer geschlossenen Tasche, bricht der Bau ab."""
    from scipy import ndimage as _nd
    H_, W_ = m.shape
    gc_ = []                                   # 0.104: nur die Zeilen der Sperre (nicht ihre Fassung)
    for g_ in L.get("gates", []):
        if g_[0] in ("memb", "laser", "kdoor", "door"):
            r0_, r1_ = g_[2], g_[2] + (g_[3] if g_[0] != "door" else 3)
            gc_ += [(c_, r0_, r1_) for c_ in range(g_[1] - 1, g_[1] + 3)]
    def passable():
        p_ = ~np.isin(m, (1, 4, 5, 25))
        for c_, r0_, r1_ in gc_:
            if 0 <= c_ < W_:
                p_[r0_:r1_, c_] |= m[r0_:r1_, c_] == 4
        return p_
    st_ = [(tx, ty) for k, tx, ty in objs if k == "start"][0]
    log_ = []
    for _round in range(8):
        p_ = passable()
        lab_, k_ = _nd.label(p_)
        main_ = lab_[st_[1] - 1, st_[0]]
        bad_ = [i for i in range(1, k_ + 1) if i != main_]
        if not bad_:
            break
        changed_ = False
        for i_ in bad_:
            cells_ = lab_ == i_
            ys_, xs_ = np.where(cells_)
            has_ = [o for o in objs if o[0] not in ("start", "boss") and 0 <= o[2] - 1 < H_ and cells_[min(o[2] - 1, H_ - 1), o[1]]]
            if len(ys_) <= 12 and not has_:
                m[cells_] = 1
                log_.append(f"Tasche {xs_.min()}-{xs_.max()}/{ys_.min()} zugeschuettet")
                changed_ = True
                continue
            best_ = None                       # senkrechte Wand 1-2 dick, 3 hoch, Boden auf beiden Seiten
            for y_ in range(ys_.min() + 2, ys_.max() + 1):
                for x_ in range(xs_.min() - 1, xs_.max() + 2):
                    for d_ in (1, -1):
                        for t_ in (1, 2):
                            a_ = x_                      # Taschenspalte
                            w_ = [a_ + d_ * (j_ + 1) for j_ in range(t_)]
                            b_ = a_ + d_ * (t_ + 1)      # Spalte auf der anderen Seite
                            if not (0 <= min(w_ + [b_]) and max(w_ + [b_]) < W_ and 3 <= y_ < H_ - 1):
                                continue
                            rows_ = range(y_ - 2, y_ + 1)
                            if not all(cells_[r_, a_] for r_ in rows_):
                                continue
                            if not all(m[r_, c_] == 1 for r_ in rows_ for c_ in w_):
                                continue
                            if not all(lab_[r_, b_] == main_ and p_[r_, b_] for r_ in rows_):
                                continue
                            if not (m[y_ + 1, a_] in (1, 2, 4, 5) and any(0 <= b_ + d_ * e_ < W_ and r_ < H_ and
                                    m[r_, b_ + d_ * e_] in (1, 2, 4, 5) and m[r_ - 1, b_ + d_ * e_] == 0
                                    for e_ in (0, 1, 2, 3) for r_ in range(y_ - 1, y_ + 4))):
                                continue
                            sc_ = (t_, -y_)
                            if best_ is None or sc_ < best_[0]:
                                best_ = (sc_, w_, y_, a_, b_)
            if best_ and not has_ and len(ys_) <= 200:   # 0.103 (soleil0815: "Wand zerschossen - und nichts"): leere
                m[cells_] = 1                               # Kammer nicht oeffnen, sondern zuschuetten
                log_.append(f"Tasche {xs_.min()}-{xs_.max()}/{ys_.min()}-{ys_.max()} ({len(ys_)}, leer) zugeschuettet")
                changed_ = True
                continue
            if best_ and not has_:                          # grosse leere Kammer: hinter der Geheimwand liegt ein Lohn
                _, w_, y_, a_, b_ = best_
                d_ = 1 if w_[0] < a_ else -1
                for j_, k_ in enumerate(("weapon", "crystal", "crystal", "crystal")):
                    c_ = a_ + d_ * j_
                    if 0 <= c_ < W_ and cells_[y_, c_] and m[y_ + 1, c_] in (1, 4, 5):
                        objs = objs + [(k_, c_, y_ + 1)]
                log_.append(f"Tasche {xs_.min()}-{xs_.max()}/{ys_.min()}: Lohn hinter der Geheimwand")
            if best_:
                _, w_, y_, a_, b_ = best_
                rr_ = [r_ for r_ in range(ys_.min(), ys_.max() + 1)        # ganze Hoehe der Oeffnung
                       if cells_[r_, a_] and p_[r_, b_] and all(m[r_, c_] == 1 for c_ in w_)]
                # 0.164n (soleil0815, Labor 3-2: "Abstecher mit zwei Schiesswaenden ergibt keinen Sinn"): nur das
                # zusammenhaengende Stueck an der gewaehlten Stelle - eine Tasche hat genau eine rissige Wand
                rs_ = set(rr_)
                lo_, hi_ = y_, y_
                while lo_ - 1 in rs_:
                    lo_ -= 1
                while hi_ + 1 in rs_:
                    hi_ += 1
                rr_ = [r_ for r_ in rr_ if lo_ <= r_ <= hi_] or rr_
                for c_ in w_:
                    for r_ in rr_:
                        m[r_, c_] = 23
                log_.append(f"Tasche {xs_.min()}-{xs_.max()}/{ys_.min()}-{ys_.max()}: Geheimwand bei Spalte "
                            f"{min(w_)}-{max(w_)}, Zeile {y_ - 2}")
                changed_ = True
            else:
                # Wand dicker oder ungeeignet - ohne Inhalt zuschuetten, sonst Abbruch unten
                if has_:                       # 0.102: nicht zu oeffnen (z. B. hinter dem Schnitt) - Inhalt weg
                    objs = [o for o in objs if o not in has_]
                    log_.append(f"Tasche {xs_.min()}-{xs_.max()}/{ys_.min()}-{ys_.max()}: {len(has_)} Dinge entfernt")
                    has_ = []
                    changed_ = True
                if not has_ and len(ys_) <= 200:
                    m[cells_] = 1
                    log_.append(f"Tasche {xs_.min()}-{xs_.max()}/{ys_.min()}-{ys_.max()} ({len(ys_)}) zugeschuettet")
                    changed_ = True
        if not changed_:
            break
    p_ = passable()
    lab_, k_ = _nd.label(p_)
    main_ = lab_[st_[1] - 1, st_[0]]
    for l_ in log_:
        print("  " + l_)
    rest_ = [(o[0], o[1], o[2]) for o in objs if o[0] != "start" and 0 < o[2] <= H_ and lab_[o[2] - 1, o[1]] not in (0, main_)]
    assert not rest_, f"Level {n}: unerreichbar eingeschlossen: {rest_[:6]}"
    print(f"  Raum-Pruefung: alles erreichbar ({k_ - 1 if k_ else 0} Restfelder ohne Inhalt)")
    return m, objs


def cut_level(L, m, objs):
    """0.102 (soleil0815: "die grossen Level in zwei Abschnitte"): Abschnitt A = Anfang bis Spalte k plus Ausgangsgang,
    Abschnitt B = Eingangsgang plus ab Spalte k bis zum Boss. k liegt um die Mitte an einer engen Stelle des Weges
    (eine Standstelle in der Spalte). Alle Spalten-Angaben der Levelbeschreibung werden umgerechnet."""
    import doors
    H_, W_ = m.shape
    EXT = 26
    st_ = [(tx, ty) for k_, tx, ty in objs if k_ == "start"][0]
    bo_ = [(tx, ty) for k_, tx, ty in objs if k_ == "boss"][0]
    key_ = ("cut", L["n"])
    if key_ not in _CUTS:
        d_, _ = doors._dist(m, st_, bo_[0] - 12)
        best_ = None
        lo_, hi_ = L.get("cutrange", (int(W_ * 0.42), int(W_ * 0.58)))
        for k_ in range(lo_, hi_):
            rows_ = sorted({cy for (cx, cy) in d_ if cx == k_})
            ok_ = [r for r in rows_ if m[r, k_] in (1, 4, 5) and all(m[r - j, k_] == 0 for j in (1, 2, 3))
                   and all(m[r, c] in (1, 2, 3, 4, 5, 17) for c in (k_ - 1, k_ + 1))]
            if not rows_ or not ok_:
                continue
            r_ = ok_[-1]
            air_ = int((m[:, k_] == 0).sum())
            sc_ = (len(rows_), air_, abs(k_ - W_ // 2))
            if best_ is None or sc_ < best_[0]:
                best_ = (sc_, k_, r_)
        assert best_, f"Level {L['n']}: keine Schnittstelle gefunden"
        _CUTS[key_] = best_[1:]
    k_, r_ = _CUTS[key_]
    top_ = r_ - 1
    while top_ > max(1, r_ - 6) and m[top_ - 1, k_] == 0:     # Gang hoechstens 6 Reihen hoch
        top_ -= 1
    top_ = min(top_, r_ - 5)                 # 0.104: der Aufzug (4 Kacheln hoch) braucht Platz - Gang mind. 5 hoch
    def corridor(n_):
        c_ = np.ones((H_, n_), m.dtype)
        c_[top_:r_, :] = 0
        return c_
    part = L["part"]
    if part == "A":
        m2 = np.concatenate([m[:, :k_ + 1], corridor(EXT)], 1)
        m2[:, -2:] = 1
        off_ = 0
        objs2 = [o for o in objs if o[0] != "boss" and o[1] <= k_ - 2]
        objs2.append(("boss", m2.shape[1] - 5, r_))       # Ausgang (kein Boss: lv_noboss)
        m2[r_ - 1, m2.shape[1] - 14] = 10                 # Schild: weiter nach rechts
        keep = lambda c: c <= k_ - 4
    else:
        m2 = np.concatenate([corridor(EXT), m[:, k_:]], 1)
        m2[:, :2] = 1
        off_ = EXT - k_
        objs2 = [(o[0], o[1] + off_, o[2]) for o in objs if o[0] != "start" and o[1] >= k_ + 4]
        objs2.append(("start", 5, r_))
        keep = lambda c: c >= k_ + 4
    W2_ = m2.shape[1]
    L2 = dict(L)
    sh = lambda c: c + off_
    L2["gates"] = [(g[0], sh(g[1])) + tuple(g[2:]) for g in L.get("gates", []) if keep(g[1])]
    L2["plan"] = []
    for p_ in L.get("plan", []):
        a_, b_ = max(p_[2], (k_ + 4) if part == "B" else 0), min(p_[3], (k_ - 4) if part == "A" else 10 ** 6)
        if b_ - a_ >= 30:
            L2["plan"].append((p_[0], p_[1], sh(a_), sh(b_)) + tuple(p_[4:]))
    for key in ("secrets", "rests"):
        L2[key] = [(sh(max(a, 0 if part == "A" else k_ + 4)), sh(min(b, k_ - 4 if part == "A" else 10 ** 6)))
                   for a, b in L.get(key, []) if (b <= k_ - 4 if part == "A" else a >= k_ + 4) or
                   (part == "A" and a < k_ - 20) or (part == "B" and b > k_ + 20)]
    ev2 = []
    for ev in L.get("events", []):
        if not (keep(ev[1]) and keep(ev[2])):
            continue
        e_ = list(ev)
        e_[1] = sh(e_[1]); e_[2] = sh(e_[2])
        if ev[0] == "chase":
            e_[4] = e_[4] + off_ * 16; e_[5] = min(e_[5] + off_ * 16, (W2_ - 24) * 16)
        if ev[0] == "guard":
            e_[4] = sh(e_[4])
        ev2.append(tuple(e_))
    L2["events"] = ev2
    if L.get("niches"):
        a_, b_, n_ = L["niches"]
        a2_, b2_ = (a_, min(b_, k_ - 4)) if part == "A" else (max(a_, k_ + 4), b_)
        if b2_ - a2_ >= 40:
            L2["niches"] = (sh(a2_), sh(b2_), n_)
        else:
            L2.pop("niches", None); L2.pop("niche_caps", None)
    if L.get("zones"):
        z2 = []
        for z_ in L["zones"]:
            c2 = sh(z_[0])
            if c2 < 0:
                z2 = [(0,) + tuple(z_[1:])]
            elif c2 < W2_:
                z2.append((c2,) + tuple(z_[1:]))
        if part == "A" and L["zones"][0][0] > 0:
            pass
        L2["zones"] = z2
    print(f"  Abschnitt {part}: Schnitt bei Spalte {k_}, Gang Zeile {top_}-{r_ - 1}, Breite {W2_}")
    return L2, m2, objs2


_CUTS = {}
ROUTE_OK = {}

def _solid_code(m, r, c):
    v = int(m[r, c]) if 0 <= r < m.shape[0] else 1
    return v if v in (1, 4, 5) else 0


def hazard_fix(n, m, L):
    """0.125 (soleil0815: "die Lava haengt in der Luft, und vor dem Schalter liegt auch wieder ein Stueck - dumme Stelle";
    "vor der Membran kommt man immer mit der Lava in Beruehrung"):
    1. Lava (Stacheln-Kachel der Giesserei) nur in Becken: eine Reihe Lava, deren Enden nicht an Wand stossen
       oder unter der kein Boden liegt, liegt frei auf dem Steg -> weg.
    2. Vor und hinter Sperren (Membran, Laser, Tunnel) 7 Spalten weit keine Lava/Stacheln: dort wird Boden draus."""
    m = m.copy()
    H, W = m.shape
    SP = 6
    gone = near = 0
    if L.get("gw") == "foundry":
        for r in range(1, H - 1):
            c = 0
            while c < W:
                if int(m[r, c]) != SP:
                    c += 1
                    continue
                c0 = c
                while c < W and int(m[r, c]) == SP:
                    c += 1
                c1 = c                                   # Lava c0..c1-1
                walls = (c0 > 0 and _solid_code(m, r, c0 - 1)) and (c1 < W and _solid_code(m, r, c1))
                floor = all(_solid_code(m, r + 1, x) for x in range(c0, c1))
                if not (walls and floor):
                    m[r, c0:c1] = 0
                    gone += c1 - c0
    cols = [g[1] for g in list(L.get("_gl", [])) + list(L.get("gates", []))
            if g[0] in ("col", "memb", "laser", "kdoor", "tunnel", "neck")]
    for gc in cols:
        for x in range(max(0, gc - 7), min(W, gc + 9)):
            for r in range(H):
                if int(m[r, x]) == SP:
                    m[r, x] = _solid_code(m, r + 1, x) or 0
                    near += 1
    if gone or near:
        print(f"  Lava: {gone} Felder frei auf dem Steg entfernt, {near} vor/hinter Sperren zu Boden")
    return m


def bg_clean(bC):
    """0.123: Hintergrund der Lauf-Abschnitte glatter - Koernung und Sprenkel weg (kantenerhaltend geglaettet), etwas
    weniger Kontrast und Saettigung, damit er ruhig hinter dem Vordergrund liegt (weniger Farbflecken nach dem
    Umrechnen auf 15 Farben)."""
    import cv2
    a = (np.clip(bC, 0, 1) * 255).astype(np.uint8)
    for _ in range(2):
        a = cv2.bilateralFilter(a, 5, 18, 5)
    a = a.astype(float)
    g = a.mean(2, keepdims=True)
    a = g + (a - g) * 0.8
    m = a.mean()
    a = m + (a - m) * 0.85
    return np.clip(a * 0.9, 0, 255) / 255.0


def section_bg(panel, W, H):
    """0.102: Hintergrund aus soleil0815s Blatt hg_abschnitte.jpg (3 Bilder nebeneinander): dunkel und ruhig,
    gespiegelt angesetzt und nahtlos ueber dunkle Fugen geschnitten (Wiederholung faellt weniger auf)."""
    import gemworld
    from scipy import ndimage as _nd
    a = np.asarray(Image.open(os.path.join(HERE, "gfxsrc", "hg_abschnitte.jpg")).convert("RGB")).astype(float)
    x0 = (0, 437, 877)[panel]
    a = a[0:776, x0 + 4:x0 + 432]
    a = a * 0.6
    lum = a.mean(-1, keepdims=True)
    a = a * 0.8 + lum * 0.2
    s_ = H / a.shape[0]
    big = np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((round(a.shape[1] * s_), H), Image.LANCZOS)).astype(float)
    big = np.concatenate([big, big[:, ::-1]], 1)
    while big.shape[1] < W + 40:
        big = np.concatenate([big, big], 1)
    out = gemworld.periodic_x(big, W, 40)
    out = _nd.median_filter(out, size=(3, 3, 1))
    return np.clip(out, 0, 255) / 255.0


def main():
    import importlib
    import enemies, tiles, tiles2, sprites2, hero_gem as heromod, mock, mock2
    global DUCK_DY
    base_pal = np.array(sprites2.FGPAL, float)

    def mapc(rgb, mk, pal=base_pal):
        px = np.clip(rgb[mk], 0, 1) * 255
        idx = np.zeros(mk.shape, np.uint8)
        if len(px):
            d = ((px[:, None, :] - pal[None]) ** 2).sum(2)
            idx[mk] = d.argmin(1) + 1
        return idx

    def tile_bytes(idx):
        out = bytearray()
        for y in range(16):
            for p in range(4):
                out += np.packbits((idx[y] >> p) & 1).tobytes()
        return bytes(out)

    def decode(tb):
        a = np.frombuffer(tb, np.uint8).reshape(16, 4, 2)
        bits = np.unpackbits(a, axis=2)
        return (bits * (1 << np.arange(4))[None, :, None]).sum(1)

    # ---------------- gemeinsame Daten: Gegner, Held, HUD, Ton ----------------
    print("Gegner ...")
    objs = sprites2.build_objects(ns_for(160, 120))

    def lascap(p):                      # Laser-Kapsel (wird aus Kisten und von Gegnern fallen gelassen)
        p.cap(4, 8, 12, 8, 5.2, sprites2.STEEL)
        p.cap(4.5, 8, 11.5, 8, 3.4, sprites2.M(1, 9), emis=True)
        p.cap(3.5, 8, 12.5, 8, 1.3, sprites2.CYN, emis=True, bias=0.3)
        p.cap(5, 8, 11, 8, 0.5, sprites2.M(12, 12), emis=True)
    c_, m_ = sprites2.render(16, 16, lascap)
    objs.append(("LASCAP_0", 16, 16, c_, m_))
    # ---- neuer Stil: alle Gegner, Bosse und Extras aus der neuen Zeichenmethode ----
    palf = np.array(sprites2.FGPAL, float) / 255
    old = {n: (w, h, c, mk) for (n, w, h, c, mk) in objs}

    def old_idx(name):
        w, h, c, mk = old[name]
        return mapc(c, mk)

    def fit(ix, w, h):
        full = np.zeros((h, w), np.uint8)
        hh, ww_ = min(h, ix.shape[0]), min(w, ix.shape[1])
        full[:hh, :ww_] = ix[:hh, :ww_]
        return full

    def opt(modname):
        try:
            return importlib.import_module(modname)
        except Exception as e:
            print("  (noch ohne", modname, "-", type(e).__name__, e, ")")
            return None
    EG, EA, B2 = opt("enemies_ground"), opt("enemies_air"), opt("bosses2")

    def pick(mod, fn, fallback):
        f_ = getattr(mod, fn, None) if mod else None
        if f_ is None:
            return fallback

        def safe(k, f_=f_, fb=fallback):
            try:
                return f_(k)
            except Exception as e:
                print("  Fehler in", fn, k, e)
                return fb(k)
        return safe
    import items, shots, podfx, enemies_new, detail, gemsprites   # detail: 0.66 Glanz- und Schattenkanten
    import pod as podmod

    def _half(ix):                    # 0.73: Indexbild auf halbe Groesse (je 2x2 der hellste gesetzte Punkt)
        ix = np.asarray(ix)[:32, :32]
        out = np.zeros((16, 16), np.uint8)
        lum = np.r_[0, (np.array(sprites2.FGPAL) @ np.array([0.3, 0.6, 0.1]))]
        for y in range(16):
            for x in range(16):
                blk = ix[2 * y:2 * y + 2, 2 * x:2 * x + 2].ravel()
                nz = blk[blk > 0]
                if len(nz) >= 2:
                    out[y, x] = nz[np.argmax(lum[nz])]
        return out
    spec = [   # Name, Breite, Hoehe, Bilder, gespiegelt?, Zeichner
        ("BEETLE", 32, 24, 4, True, gemsprites.beetle),          # 0.69: soleil0815s Gemini-Kaefer
        ("GOBLIN", 32, 32, 4, True, gemsprites.trooper),         # 0.69: Gemini-Wachroboter
        ("DRONE", 32, 24, 4, False, gemsprites.drone),           # 0.69: Gemini-Bio-Drohne
        ("SWARM", 32, 24, 4, False, gemsprites.swarm),
        ("TURRET", 32, 24, 2, True, gemsprites.turret),
        ("HOPPER", 32, 24, 2, True, gemsprites.hopper),          # 0.69: Gemini-Springer
        ("DART", 32, 24, 4, False, __import__("gemsky").dart),   # 0.114: soleil0815s Pfeil-Jaeger (nur noch in Fluglevels)
        # 0.128: Gegnerschuesse, Muendungsfeuer, Funken, Explosionen aus soleil0815s neuen Blaettern (fx128.py)
        ("FIRE", 16, 10, 2, False, __import__("fx128").enemy_orb),
        ("FIREB", 16, 10, 2, True, __import__("fx128").enemy_fireball), ("FIREC", 16, 10, 2, True, __import__("fx128").enemy_needle),
        ("FIRED", 16, 10, 2, False, __import__("fx128").enemy_ring), ("FIREE", 16, 10, 2, False, __import__("fx128").molten),
        ("FIREF", 16, 10, 2, True, lambda f: gemsprites.boss_shot("orb", f)),       # 0.101 soleil0815s Blaetter
        ("FIREG", 16, 10, 2, True, lambda f: gemsprites.boss_shot("rocket", f)),
        ("FIREH", 16, 10, 2, False, lambda f: gemsprites.boss_shot("blade", f)),
        ("CORE", 16, 16, 3, False, shots.core),
        ("SPARK", 16, 12, 3, False, __import__("fx128").spark),
        ("FLYB", 16, 5, 1, False, __import__("fx128").fly_bob),   # 0.130: Gleiterschuss als Bob (mehrere auf einer Hoehe)
        ("DEBRIS", 16, 12, 2, False, __import__("g140").debris),   # 0.140: Splitter aus soleil0815s Blatt (vorher Vielecke)
        ("THR", 32, 16, 3, False, __import__("gemsky").thruster), ("RBEAM", 64, 16, 3, False, __import__("gemsky").plasmabeam),   # 0.115: soleil0815s Strahlen (Gleiter: Blatt Kapseltraeger 2, Leviathan: Waffenblatt)
        ("EMBER", 16, 8, 4, False, podfx.ember), ("TORCH", 16, 32, 4, False, gemsprites.torch), ("JET", 32, 64, 5, False, lambda f: gemsprites.jet((0, 1, 2, 3, 5)[f])), ("PIPEV", 16, 16, 1, False, lambda f: __import__("gemfoundry").g_bpipe(1)), ("BSEG", 16, 16, 2, False, gemsprites.bseg), ("BCLAW", 32, 24, 2, False, gemsprites.bclaw),
        ("MUZ", 32, 16, 2, True, __import__("fx128").muzzle),   # 0.128: CGLOW (gruene Glimmkugel) raus - nicht mehr benutzt
        ("PBS", 16, 16, 2, False, __import__("fx128").charge_ball), ("PBM", 32, 16, 2, False, __import__("fx128").charge_mid),
        ("PBL", 64, 16, 3, False, __import__("fx128").charge_big),   # 0.128: Ladeschuss im Flug (soleil0815s Blatt)
        ("POD", 32, 24, 4, True, __import__("gemsky").pod),        # 0.114: soleil0815s Kampfkugel
        ("CRACK", 32, 8, 2, False, shots.crack),
        ("BOLT", 32, 16, 4, False, lambda f: __import__("sheets103").bolt_frames()[f]),   # 0.103: soleil0815s Kettenblitz-Blatt   # 0.92: Kettenblitz nach soleil0815s Gemini-Bild
        ("ZAPH", 32, 24, 3, False, lambda f: __import__("sheets103").hit_frames()[f]),   # 0.103: Blatt-Bilder 3, 1, verblassend   # 0.97: 32 breit (24 ergab Muell - soleil0815s "gruenes Gelumpe")    # 0.92: Einschlag am Gegner
        ("ZAPG", 16, 16, 2, False, __import__("gemini_arc").gun),
        ("ARMR", 16, 16, 2, False, __import__("fx106").armor),   # 0.106: sichtbarer Panzer (heil / gesprungen), symmetrisch
        ("RAGE", 32, 24, 1, False, __import__("fx106").rage),    # 0.106: Raserei - rot gluehende Risse
        ("SCAN", 16, 16, 1, False, __import__("fx106").scan),    # 0.106: Scanstrahl der Laborsonde
        # 0.93: Faehigkeiten und Sperren (mv_gfx.py, soleil0815s Gemini-Blaetter)
        ("CAPS", 32, 32, 6, False, __import__("mv_gfx").caps), ("DSPUR", 48, 16, 1, True, __import__("mv_gfx").spur),
        ("CLAW", 16, 16, 2, True, __import__("mv_gfx").claw),
        ("CHAIN", 16, 8, 1, False, __import__("mv_gfx").chain), ("RING", 16, 16, 1, False, __import__("mv_gfx").ring),
    # 0.92: knisternde Kugel an der Waffe                 # 0.89: gluehender Bodenriss (Schmelzkoloss)
        ("EXPL", 32, 32, 4, False, __import__("g140").expl),
        # 0.140: Geschosse der Zwischenbosse aus soleil0815s Blatt (Kuehlwaechter in den Farben von 7-1, Kernwaechter 7-2)
        ("MBSPR", 16, 10, 2, False, lambda f: __import__("g140").proj("spray", f, False, __import__("g140").levpal("reactor"))),
        ("MBLASR", 16, 10, 1, False, lambda f: __import__("g140").proj("laser", 0, False, __import__("g140").levpal("core"))),
        ("MBLASL", 16, 10, 1, False, lambda f: __import__("g140").proj("laser", 0, True, __import__("g140").levpal("core"))),
        ("MBROCR", 16, 10, 1, False, lambda f: __import__("g140").proj("rocket", 0, False)),
        ("MBROCL", 16, 10, 1, False, lambda f: __import__("g140").proj("rocket", 0, True)),      # 0.140: runder Feuerball (soleil0815: "Todesexplosion eckig")
        ("EXPLS", 16, 16, 4, False, __import__("fx128").expls),   # 0.128: kleine Explosion
        ("BOSS", 144, 96, 2, False, gemsprites.boss1),             # 0.69: Gemini-Stahlskorpion
        ("BOSSB", 128, 96, 2, False, __import__("gemsky").leviathan),   # 0.114: soleil0815s Leviathan
        ("BOSSC", 144, 112, 2, False, lambda f: np.pad(__import__("gemfoundry").boss2(f, 112), ((0, 0), (8, 8)))),      # 0.83: soleil0815s Schmelzkoloss (Level 2 Giesserei)
        ("BOSSD", 144, 96, 2, False, lambda f: __import__("gemlab").boss4(f)),     # 0.99: soleil0815s Robo-Aal (Labor)
        # Erzfresser bewegt sich senkrecht: wie der Leviathan ein Rahmen mit leerem Rand oben/unten (128 x 112)
        ("BOSSE", 128, 112, 2, False, lambda f: np.pad(__import__("orebelt").erzfresser(f, __import__("orebelt").pal5()), ((8, 8), (0, 0)))),   # 0.124: soleil0815s Erzfresser
        ("BOSSF", 128, 96, 2, False, lambda f: __import__("gemcore").heart(f)),   # 0.131: soleil0815s Nexus Heart
        ("BOSSG", 112, 144, 2, False, lambda f: __import__("gemrobot").torso(f)),   # 0.132: Riesenroboter (Rumpf)
        ("CRYSTAL", 16, 16, 1, False, lambda f: gemsprites.crystal()),
        ("HEART", 16, 16, 1, False, lambda f: gemsprites.capsule("heart", True)),   # 0.118: soleil0815s Kapselblatt
        ("ONEUP", 16, 16, 1, False, lambda f: gemsprites.capsule("oneup")),
        ("TABLET", 16, 16, 2, False, __import__("fx106").tablet),   # 0.125: Datentafel
        ("WCRATE", 32, 32, 2, False, __import__("gemtal2").crate),   # 0.125: Waffenkiste im Tal (Runenwuerfel)
        ("ASTAT", 32, 32, 6, False, __import__("gemtal2").aegis_station),   # 0.164s: Aegis-Ladestation (soleil0815s Blatt)
        ("WEAPON", 16, 16, 1, False, lambda f: gemsprites.capsule("P")),     # 0.73: P = Power, gruen
        ("LASCAP", 16, 16, 1, False, lambda f: gemsprites.capsule("L")),
        ("SAT", 16, 16, 2, False, lambda f: __import__("gemsky").satbit(f)),   # 0.121: eigener Bit-Satellit, pulsiert   # 0.115: Satellit in der Optik des Pods
        ("ACELL", 16, 16, 2, False, lambda f: __import__("gemsky").aegis_cell(f)),   # 0.115: Aegis-Energiezelle (soleil0815s Blatt)
        ("SATCAP", 16, 16, 1, False, lambda f: gemsprites.capsule("sat", True)),
        ("WAVECAP", 16, 16, 1, False, lambda f: gemsprites.capsule("W")),
        ("BNCCAP", 16, 16, 1, False, lambda f: gemsprites.capsule("R")),     # 0.73: R = Rebound, orange
        ("MISCAP", 16, 16, 1, False, lambda f: gemsprites.capsule("M")),          # 0.62 Lenkraketen
        ("BOMBCAP", 16, 16, 1, False, lambda f: gemsprites.capsule("B")),         # 0.81 Bombe (Superwaffe +1)
        ("PODCAP", 16, 16, 1, False, lambda f: gemsprites.capsule("O")), ("SHCAP", 16, 16, 1, False, lambda f: gemsprites.capsule("S")),
        ("GLINT", 16, 16, 4, False, podfx.glint),             # 0.65: Schild als Glitzern (ersetzt die 48x48-Blase)
        ("AGLINT", 16, 16, 4, False, podfx.aglint),           # 0.164l (soleil0815): Aegis-Schutz golden - nie wie der Schild aus der Kapsel
        ("WALKER", 48, 48, 7, False, gemsprites.walker3),   # 0.128: Feuerbild ohne Muendungsfeuer - das ganze kommt als eigenes Bild (MUZ, game.s)   # 0.80: soleil0815s 3. Lauf-Blatt, 6 Laufbilder + Feuern   # 0.72 Kampflaeufer 48x48: 4 Laufbilder + Feuer, nur Blick links (Chip-RAM)
        ("WALLF", 16, 32, 2, False, gemsprites.wallflame),     # 0.69 Feuerwand ohne Schalen (0.70: 2 Bilder)
    ]
    objs = []
    for (nm, w, h, nf, mir, fn) in spec:
        frs = [fit(np.asarray(fn(f)), w, h) for f in range(nf)]
        if nm in DETAIL_ALL and frs[0].ndim == 2:          # 0.58: Feinzeichnung - Lichtkanten, Schattenkanten, Nieten, Naehte
            _before = [f_.copy() for f_ in frs]
            frs = [detail_pass(f_, nm.startswith("BOSS")) for f_ in frs]
            DETAIL_CMP.append((nm, _before[0], frs[0]))
        if nm in ("BOSS", "BOSSC", "BOSSD"):
            for f_ in frs:
                f_[:, :8] = 0; f_[:, 136:] = 0
        if nm == "BOSSB":
            for f_ in frs:
                f_[:8] = 0; f_[120:] = 0
        if nm == "BOSSE":
            for f_ in frs:
                f_[:8] = 0; f_[104:] = 0
        if nm == "BOSSG":                              # 0.132: Roboter - leerer Rand links/rechts (ohne Maske gezeichnet)
            for f_ in frs:
                f_[:, :8] = 0; f_[:, 104:] = 0
        for f, ix in enumerate(frs):
            for tag, arr in ((("_L", ix), ("_R", ix[:, ::-1])) if mir else (("_", ix),)):
                mk_ = arr > 0
                c2 = np.zeros((h, w, 3)); c2[mk_] = palf[arr[mk_] - 1]
                objs.append((f"{nm}{tag}{f}", w, h, c2, mk_))
    for nm in ("BOSS", "BOSSB", "BOSSC", "BOSSD", "BOSSE", "BOSSF", "BOSSG"):
        w, h, c, mk = [(o[1], o[2], o[3], o[4]) for o in objs if o[0] == f"{nm}_0"][0]
        objs.append((f"{nm}_2", w, h, np.where(mk[..., None], palf[11], 0), mk))
    bm = dict(BOSS1_MOUTH=(10, 54), BOSS1_GUN2=(60, 12), BOSS2_MOUTH=(16, 72), BOSS2_GUN_TOP=(40, 22), BOSS2_GUN_BOTTOM=(40, 100), BOSS3_MOUTH=(10, 58), BOSS3_GUN2=(40, 4), BOSS5_MOUTH=(12, 50), BOSS5_GUN2=(52, 6))
    if B2:
        for k_ in bm:
            bm[k_] = tuple(int(v) for v in getattr(B2, k_, bm[k_]))
    import gemfoundry as _gf                      # 0.83: Maul/Kanonen des neuen Schmelzkolosses
    bm.update(BOSS3_MOUTH=_gf.BOSS2_MOUTH, BOSS3_GUN2=_gf.BOSS2_GUN_BOTTOM)
    import gemsky as _gs                          # 0.114: Kern des neuen Leviathan
    bm.update(BOSS2_MOUTH=_gs.BOSS2_MOUTH, BOSS2_GUN_TOP=_gs.BOSS2_GUN_TOP, BOSS2_GUN_BOTTOM=_gs.BOSS2_GUN_BOTTOM)
    import gemlab as _gl                          # 0.99: Kern im Maul / Zweitwaffe des neuen Robo-Aals
    bm.update(BOSS4_MOUTH=_gl.BOSS4_MOUTH, BOSS4_GUN2=_gl.BOSS4_GUN2)
    import orebelt as _ob                         # 0.124: Kern/Ruecken des neuen Erzfressers
    bm.update(BOSS5_MOUTH=_ob.BOSS5_MOUTH, BOSS5_GUN2=_ob.BOSS5_GUN2)
    import gemcore as _gco                        # 0.131: Kern und Kanone des Nexus Heart
    bm.update(BOSS6_MOUTH=_gco.BOSS6_MOUTH, BOSS6_GUN2=_gco.BOSS6_GUN2)
    import gemrobot as _grb                       # 0.132: Kern und Raketenwerfer des Riesenroboters
    bm.update(BOSS7_MOUTH=_grb.BOSS7_MOUTH, BOSS7_GUN2=_grb.BOSS7_GUN2)
    globals()["BOSSPTS"] = bm
    import gemsky as _gs2            # 0.114: soleil0815s Gleiter "Aether Wing" (vorher glider4 Entwurf A)
    globals()["GLIDER"] = [np.asarray(_gs2.glider(f)) for f in range(4)]
    bobdata = bytearray(); bobinfo = []
    BOSSF0 = {}
    # Bossgrafik liegt nicht im Programm, sondern in der Leveldatei (ein Boss je Level im Speicher)
    blobs = {}; bdefs = {}
    for (n, w, h, c, mk) in objs:
        idx = mapc(c, mk)
        d, mm, ww = enemies.bob_bytes(idx, mk, w, h)
        base = n.rsplit("_", 1)[0]
        if n.endswith("_0") and base in [b_[0] for b_ in BOSSLIST]:
            BOSSF0[base] = (idx.copy(), mk.copy())      # 0.91: Vorlage fuer die Bruchstuecke
        if base in [b_[0] for b_ in BOSSLIST]:
            bl = blobs.setdefault(base, bytearray())
            if base == "BOSSG":                       # 0.132: Roboter-Rumpf wird ohne Maske gezeichnet - keine Maske ablegen
                bdefs.setdefault(base, dict(offs=[], ww=ww, h=h))["offs"] += [len(bl), len(bl)]
                bl += d
                continue
            bdefs.setdefault(base, dict(offs=[], ww=ww, h=h))["offs"] += [len(bl), len(bl) + len(d)]
            bl += d + mm
            continue
        bobinfo.append((n, len(bobdata), len(bobdata) + len(d), ww, h))
        bobdata += d + mm
    globals()["BOSSBLOBS"] = [bytes(blobs[b_[0]]) for b_ in BOSSLIST]
    # 0.59: treibende Erzbrocken (Gegnerart 8) liegen nicht im Programm, sondern hinter der Bossgrafik von Stage 5
    # im Levelpuffer - so kostet die neue Gegnerart kein zusaetzliches Chip-RAM.
    import orebelt as _ob2                       # 0.124: soleil0815s Erzbrocken (taumelnd: vier Vierteldrehungen)
    _rk_ = _ob2.chunk(2, _ob2.pal5())
    rb_ = bytearray()
    for f_ in range(4):
        ix_ = np.rot90(_rk_, -f_).copy()
        mk_ = ix_ > 0
        c2_ = np.zeros(ix_.shape + (3,)); c2_[mk_] = palf[ix_[mk_] - 1]
        d_, mm_, ww_ = enemies.bob_bytes(mapc(c2_, mk_), mk_, 32, 32)
        assert ww_ == 3 and len(d_) == 768
        rb_ += d_ + mm_
    globals()["ROCKOFF"] = len(BOSSBLOBS[4])
    BOSSBLOBS[4] = BOSSBLOBS[4] + bytes(rb_)
    # 0.100: beschaedigter Kopf des Robo-Aals (soleil0815s Blatt) - ersetzt in der Schlussphase das Bild "Maul zu"
    import gemlab as _gl2
    ix_ = np.asarray(_gl2.boss4(2)); mk_ = ix_ > 0
    c2_ = np.zeros(ix_.shape + (3,)); c2_[mk_] = palf[ix_[mk_] - 1]
    d_, mm_, ww_ = enemies.bob_bytes(mapc(c2_, mk_), mk_, 144, 96)
    globals()["DMGOFF"] = len(BOSSBLOBS[3]); globals()["DMGLEN"] = len(d_)
    BOSSBLOBS[3] = BOSSBLOBS[3] + bytes(d_) + bytes(mm_)
    # 0.131: Nexus Heart - Risse, schwere Risse (je 128 x 96, wie Bild 0)
    HRT = {}
    for k_, f_ in (("HRTDM1", 3), ("HRTDM2", 4)):      # (Angriffsbild und offen+Risse: kein Platz im Levelpuffer)
        ix_ = np.asarray(__import__("gemcore").heart(f_)); mk_ = ix_ > 0
        c2_ = np.zeros(ix_.shape + (3,)); c2_[mk_] = palf[ix_[mk_] - 1]
        d_, mm_, ww_ = enemies.bob_bytes(mapc(c2_, mk_), mk_, 128, 96)
        HRT[k_] = (len(BOSSBLOBS[5]), len(BOSSBLOBS[5]) + len(d_))
        BOSSBLOBS[5] = BOSSBLOBS[5] + bytes(d_) + bytes(mm_)
    # 0.132: Riesenroboter - Schadensbilder (112 x 144, ohne Maske) und die Arme (48 x 96): links 0 Ruhe, 1 Ausholen,
    # 2 Faust, 3 zerstoert; 4 rechts (gespiegelt) Ruhe - mehr passt nicht in den Levelpuffer
    import gemrobot as _grb2
    for k_, ix_ in (("RBTDM1", _grb2.torso(3)),):   # 0.157 (soleil0815): RBTDM2 raus - Platz fuer den zweiten Arm
        ix_ = np.asarray(ix_).copy(); ix_[:, :8] = 0; ix_[:, 104:] = 0; mk_ = ix_ > 0
        c2_ = np.zeros(ix_.shape + (3,)); c2_[mk_] = palf[ix_[mk_] - 1]
        d_, mm_, ww_ = enemies.bob_bytes(mapc(c2_, mk_), mk_, 112, 144)
        HRT[k_] = (len(BOSSBLOBS[6]), len(BOSSBLOBS[6]))
        BOSSBLOBS[6] = BOSSBLOBS[6] + bytes(d_)
    # 0.157 (soleil0815: "der Roboter soll auch mit dem anderen Arm zuschlagen"): 5 = Ausholen gespiegelt (nur 57 Zeilen -
    # darunter ist das Bild leer - auch Bild 1 jetzt so), 6 = Faust gespiegelt - dafuer ist das zweite Schadensbild RBTDM2 raus
    for k_, (a_, mir_, h_) in enumerate([(0, 0, 92), (1, 0, 57), (2, 0, 92), (4, 0, 92), (0, 1, 92), (1, 1, 57), (2, 1, 92)]):
        ix_ = np.asarray(_grb2.arm(a_)); ix_ = ix_[:, ::-1].copy() if mir_ else ix_
        assert not ix_[h_:].any(), ("Arm", a_, "reicht unter Zeile", h_)
        ix_ = ix_[:h_].copy()
        mk_ = ix_ > 0
        c2_ = np.zeros(ix_.shape + (3,)); c2_[mk_] = palf[ix_[mk_] - 1]
        d_, mm_, ww_ = enemies.bob_bytes(mapc(c2_, mk_), mk_, 48, h_)
        HRT[f"RBARM{k_}"] = (len(BOSSBLOBS[6]), len(BOSSBLOBS[6]) + len(d_))
        BOSSBLOBS[6] = BOSSBLOBS[6] + bytes(d_) + bytes(mm_)
        globals()["RBARMWW"] = ww_
    globals()["HRTOFF"] = HRT
    # 0.114: beschaedigter Leviathan = Bild 1 ("Kern offen") - ab 25 % Energie auch statt "Kern zu"
    globals()["DMGOFFL"] = bdefs["BOSSB"]["offs"][2]; globals()["DMGLENL"] = bdefs["BOSSB"]["offs"][3] - bdefs["BOSSB"]["offs"][2]
    # 0.114: Sky-Raid-Gegner (Kapseltraeger, Wellenflieger, Dachgeschuetz, Kanonenboot) liegen hinter dem Leviathan
    # im Levelpuffer - nur Stage 4 braucht sie, so kosten sie kein Chip-RAM im Programm (wie die Erzbrocken)
    SKYOFF = {}
    def _sky_add(name, ix_, w_, h_):
        ix_ = np.asarray(ix_); mk_ = ix_ > 0
        c2_ = np.zeros(ix_.shape + (3,)); c2_[mk_] = palf[ix_[mk_] - 1]
        d_, mm_, ww_ = enemies.bob_bytes(mapc(c2_, mk_), mk_, w_, h_)
        SKYOFF[name] = (len(BOSSBLOBS[1]), len(BOSSBLOBS[1]) + len(d_))
        BOSSBLOBS[1] = BOSSBLOBS[1] + bytes(d_) + bytes(mm_)
    for f_ in range(3):                         # je 3 Bilder (das vierte im Ablauf wiederholt Bild 1 - Chip-RAM)
        _sky_add(f"SKC{f_}", _gs2.carrier(f_), 32, 24)
        _sky_add(f"SKW{f_}", _gs2.wave((0, 1, 2)[f_]), 32, 24)
    for f_ in range(2):
        _sky_add(f"SKTL{f_}", _gs2.turret(f_), 32, 24)
        _sky_add(f"SKTR{f_}", np.asarray(_gs2.turret(f_))[:, ::-1], 32, 24)
    for f_ in (0, 2):                            # Kanonenboot: Ruhe, Feuer
        _sky_add(f"SKG{f_}", _gs2.gunship(f_), 64, 48)
    # 0.115: Sky Raid komplett - Gleiter-Explosion, kleine Bio-Schiffe, Bio-Kreuzer, Leviathan-Waffen und -Geschuetz,
    # Glutkugeln der Kapseltraeger, Einschlaege der Gleiterschuesse (alles nur in Stage 4, darum im Levelpuffer)
    for f_ in range(4):
        _sky_add(f"SKB{f_}", _gs2.glider_boom(f_), 48, 32)
    for f_ in range(2):
        _sky_add(f"SKS{f_}", _gs2.smallship(f_), 32, 24)
    _sky_add("SKK0", _gs2.cruiser(), 96, 32)
    for f_ in range(2):
        for k_, nm_ in (("pod", "LP"), ("miss", "LM"), ("fire", "LF")):     # 0.128: "orb" (LO) raus - soleil0815s Geschuetzkugel (LR)
            _sky_add(f"SK{nm_}{f_}", _gs2.levshot(k_, f_), 16, 10)
        import fx128 as _fx2                       # 0.128: soleil0815s Bosseffekt - Geschuetzkugel
        _sky_add(f"SKLR{f_}", _fx2.red_bolt(f_), 16, 10)
    for f_ in range(3):
        r_ = np.zeros((16, 32), np.uint8); r_[:] = np.asarray(_gs2.levring(f_))[4:20]
        _sky_add(f"SKR{f_}", r_, 32, 16)
    _sky_add("SKBB", _gs2.beamburst(), 32, 24)   # 0.118: Muendungsfeuer des Leviathan-Strahls
    for f_ in range(2):
        _sky_add(f"SKI{f_}", np.asarray(_gs2.impact(f_))[2:14], 16, 12)   # wie SPARK 16 x 12
    # 0.125 (soleil0815: "keine Fliegen im Weltall"): Ore-Belt-Gegner aus seinem Blatt orebelt_gegner.jpg - hinter
    # Erzfresser und Erzbrocken im Levelpuffer (nur Stage 5): Bergbaudrohne (Welle), Stachelmine (Schwarm),
    # Erzkrabbler (Geschuetz, links/rechts), Erzfrachter (Kapseltraeger)
    def _ore_add(name, ix_):
        ix_ = np.asarray(ix_); mk_ = ix_ > 0
        c2_ = np.zeros(ix_.shape + (3,)); c2_[mk_] = palf[ix_[mk_] - 1]
        d_, mm_, ww_ = enemies.bob_bytes(mapc(c2_, mk_), mk_, 32, 24)
        SKYOFF[name] = (len(BOSSBLOBS[4]), len(BOSSBLOBS[4]) + len(d_))
        BOSSBLOBS[4] = BOSSBLOBS[4] + bytes(d_) + bytes(mm_)
    _p5_ = _ob2.pal5()
    for f_ in range(4):
        _ore_add(f"OBD{f_}", _ob2.enemy("drone", f_, _p5_))
        _ore_add(f"OBM{f_}", _ob2.enemy("mine", f_, _p5_))
        _cr_ = _ob2.enemy("crab", f_, _p5_)
        _ore_add(f"OBCL{f_}", _cr_)
        _ore_add(f"OBCR{f_}", _cr_[:, ::-1])
    for f_ in range(2):
        _ore_add(f"OBH{f_}", _ob2.enemy("hauler", f_, _p5_))
    globals()["SKYOFF"] = SKYOFF
    # 0.140 (soleil0815: "jeder Boss eigene Waffen statt gleicher Kugeln"): je Boss zwei eigene Geschosse aus soleil0815s
    # Blaettern g140_bossgeschosse1/2 (16 x 10 wie die Gegnerschuesse), im Levelpuffer des Bosses, in den Farben
    # seines Levels. game.s (boss_begin) zeichnet die Schussarten A/B damit (bfxtab).
    import g140 as _g140
    _bnl = {0: 1, 1: 2, 2: 3, 3: 4, 4: 5, 5: 11, 6: 12}
    BFX = []
    for bi_ in range(7):
        L_ = [l_ for l_ in LEVELS if l_["n"] == _bnl[bi_]][0]
        pal_ = [tuple(c_) for c_ in sprites2.FGPAL]
        ov_ = __import__("gemsky").FGPAL_SKY if L_.get("gw") == "sky" else (L_.get("fgpal") or {})
        for k__, c__ in ov_.items():
            pal_[k__ - 1] = tuple(c__)
        ent_ = []
        for sp_ in _g140.BOSSPROJ[bi_]:
            if sp_ is None:
                ent_.append((0, [0] * 8))
                continue
            t_, nm_, fr_ = sp_
            ims_ = _g140.proj_set(nm_, fr_, pal_)
            offs_ = []
            seen_ = {}
            for im_ in ims_:
                key_ = np.asarray(im_).tobytes()
                if key_ not in seen_:
                    im_ = np.asarray(im_, np.uint8)
                    d_, mm_, ww_ = enemies.bob_bytes(im_, im_ > 0, 16, 10)
                    seen_[key_] = (len(BOSSBLOBS[bi_]), len(BOSSBLOBS[bi_]) + len(d_))
                    BOSSBLOBS[bi_] = BOSSBLOBS[bi_] + bytes(d_) + bytes(mm_)
                offs_ += list(seen_[key_])
            ent_.append((t_, offs_))
        BFX.append(ent_)
    globals()["BFX"] = BFX
    # 0.91 (soleil0815: "grosse, unregelmaessig ausgerissene Stuecke aus dem Boss, keine Lego-Steinchen"): jeder Boss
    # zerbricht in 6 grosse Bruchstuecke mit gezackten Bruchkanten, ausgeschnitten aus seiner eigenen Grafik.
    import bosschunks
    lum_ = (base_pal * np.array([0.3, 0.59, 0.11])).sum(1)
    dark_ = int(lum_.argmin()) + 1
    BCHUNK = []
    for bi_, (nm_, _m, _g) in enumerate(BOSSLIST):
        idx0_, mk0_ = BOSSF0[nm_]
        ents_ = []
        for (x0_, y0_, cidx_, cmk_) in bosschunks.pieces(idx0_, mk0_, dark_, seed=bi_):
            hh_, ww_ = cidx_.shape
            wpad_ = (ww_ + 15) // 16 * 16
            ci_ = np.zeros((hh_, wpad_), np.uint8); ci_[:, :ww_] = cidx_
            cm_ = np.zeros((hh_, wpad_), bool); cm_[:, :ww_] = cmk_
            d_, mm_, wW_ = enemies.bob_bytes(ci_, cm_, wpad_, hh_)
            ents_.append((len(BOSSBLOBS[bi_]), wW_, hh_, x0_, y0_))
            BOSSBLOBS[bi_] = BOSSBLOBS[bi_] + d_ + mm_
        BCHUNK.append(ents_)
        # Vorschau: Boss ganz und auseinandergezogen
        try:
            from PIL import Image as _I
            hh0_, ww0_ = idx0_.shape
            cv_ = np.zeros((hh0_ * 2 + 40, ww0_ * 3 + 40, 3), np.uint8); cv_[:] = (24, 20, 30)
            pl_ = (np.vstack([[0, 0, 0], base_pal]) ).clip(0, 255).astype(np.uint8)
            cv_[10:10 + hh0_, 10:10 + ww0_][mk0_] = pl_[idx0_[mk0_]]
            cx0_, cy0_ = ww0_ / 2, hh0_ / 2
            for (x0_, y0_, cidx_, cmk_) in bosschunks.pieces(idx0_, mk0_, dark_, seed=bi_):
                hh_, ww_ = cidx_.shape
                ox_ = int(ww0_ + 30 + x0_ + (x0_ + ww_ / 2 - cx0_) * 0.6)
                oy_ = int(20 + hh0_ / 2 + y0_ + (y0_ + hh_ / 2 - cy0_) * 0.6)
                reg_ = cv_[oy_:oy_ + hh_, ox_:ox_ + ww_]
                reg_[cmk_] = pl_[cidx_[cmk_]]
            _I.fromarray(cv_).resize((cv_.shape[1] * 2, cv_.shape[0] * 2), _I.NEAREST).save(f"{OUT}/bosschunks_{bi_}.png")
        except Exception as e_:
            print("Vorschau Bruchstuecke:", e_)
    globals()["BCHUNK"] = BCHUNK
    with open(f"{OUT}/sin256.i", "w") as f_:        # feine Sinustabelle (256 Schritte, Ausschlag 64) fuer den Boss-Fangarm
        import math as _m
        f_.write("sin256:\n")
        for r_ in range(0, 256, 16):
            f_.write("\tdc.b\t" + ",".join(str(int(round(_m.sin(2 * _m.pi * (r_ + k_) / 256) * 64))) for k_ in range(16)) + "\n")
        f_.write("\teven\n")
    with open(f"{OUT}/bossdefs.i", "w") as f_:
        f_.write(f"BOSSBUF\tequ\t{(max(len(b_) for b_ in BOSSBLOBS) + 15) & ~15}\nROCKOFF\tequ\t{ROCKOFF}\n"
                 f"DMGOFF\tequ\t{DMGOFF}\nDMGLEN\tequ\t{DMGLEN}\nDMGOFFL\tequ\t{DMGOFFL}\nDMGLENL\tequ\t{DMGLENL}\n"
                 + "".join(f"{k_}\tequ\t{v_[0]}\n{k_}M\tequ\t{v_[1]}\n" for k_, v_ in list(SKYOFF.items()) + list(HRTOFF.items()))
                 + f"RBARMWW\tequ\t{RBARMWW}\nRBARM5H\tequ\t57\n"
                 + f"BOSS2_GUN_TOP_X\tequ\t{bm['BOSS2_GUN_TOP'][0]}\nBOSS2_GUN_TOP_Y\tequ\t{bm['BOSS2_GUN_TOP'][1]}\n" + "bossdefs:\n")
        print("Bossbloecke:", [len(b_) for b_ in BOSSBLOBS])
        assert max(len(b_) for b_ in BOSSBLOBS) <= 102400, "Levelpuffer waechst - Chip-RAM ist knapp (0.115: hoechstens 102400 - Sky Raid komplett)"
        for (nm_, mk_, gk_) in BOSSLIST:
            o_ = bdefs[nm_]["offs"]
            assert len(o_) == 6, (nm_, o_)
            f_.write("\tdc.l\t" + ",".join(str(v) for v in o_) + "\n")
            f_.write(f"\tdc.w\t{bdefs[nm_]['ww']},{bdefs[nm_]['h']},{bm[mk_][0]},{bm[mk_][1]},{bm[gk_][0]},{bm[gk_][1]}\n")
        f_.write("NBCH\tequ\t8\nbosschunks:\t\t; je Boss: Anzahl, dann 8 x (Versatz.l, Wortbreite, Hoehe, dx, dy)\n")
        for ents_ in BCHUNK:
            assert len(ents_) <= 8
            f_.write(f"\tdc.w\t{len(ents_)}\n")
            for k_ in range(8):
                o_, w_, h_, x_, y_ = ents_[k_] if k_ < len(ents_) else (0, 0, 0, 0, 0)
                f_.write(f"\tdc.l\t{o_}\n\tdc.w\t{w_},{h_},{x_},{y_}\n")
        f_.write("bfxtab:\t\t; 0.140: je Boss Schussart A, B (0 = keine), dann je 8 Versaetze (Daten/Maske: Bild 0 rechts/links, Bild 1 rechts/links)\n")
        for ent_ in BFX:
            f_.write(f"\tdc.w\t{ent_[0][0]},{ent_[1][0]}\n")
            for t_, o_ in ent_:
                f_.write("\tdc.l\t" + ",".join(str(v_) for v_ in o_) + "\n")
    bossh = [h for (n, w, h, c, mk) in objs if n == "BOSS_0"][0]
    print("Held ...")
    hero, hpal, nframes, hprev = heromod.build_hero()
    import gemsky as _gs3
    hpal_fly = [_gs3.FLYPAL[HPERM[i + 1] - 1] for i in range(len(hpal))]   # 0.114: Farben des neuen Gleiters
    hpal = [hpal[HPERM[i + 1] - 1] for i in range(len(hpal))]
    DUCK_DY = heromod.DUCK_DY
    ship = GLIDER if GLIDER is not None else sprites2.ship_frames()
    hero = hero + encode_hero_frames(ship)
    nframes += len(ship)
    # 0.93: Faehigkeiten aus soleil0815s Gemini-Blaettern (mv_gfx.py). Bilder ab 30: rechts 30 Dash, 31 Einrollen,
    # 32-35 Kugel rollt, 36 Haken werfen, 37 Haken haengen, 38 Haken schwingen; links (gespiegelt) 39 Dash,
    # 40 Einrollen, 41-43 Haken. Die Kugel rollt links rueckwaerts. (0.125: Salto-Bild entfernt)
    import mv_gfx
    mvf = mv_gfx.hero_set()
    hero = hero + encode_hero_frames(mvf)
    nframes += len(mvf)
    print("HUD ...")
    import hud_gem                     # 0.69: HUD aus soleil0815s Gemini-Ziffern und -Symbolen
    hi, hudpal, glyphs, msgs = hud_gem.build_hud(quantize)
    hud, rbh = planes_interleaved(hi, 8, pad_left=32)
    open(f"{OUT}/hud.bin", "wb").write(hud)
    open(f"{OUT}/glyphs.bin", "wb").write(glyphs)
    # 0.131 (Speicher fuer die letzten Abschnitte): Meldungen gepackt - jede Zeile hat eine feste Schriftfarbe, dazu
    # Rand (124) und Grund (115). Statt 8 Ebenen je Meldung zwei Masken (Schrift, Rand): 128 statt 512 Bytes. Die
    # beiden Bilder des Boss-Lebensbalkens (56/57) bleiben vollstaendig dahinter (game.s: MSG_BARF).
    _md = np.frombuffer(msgs, np.uint8).reshape(-1, 8, 8, 8)            # Meldung, Zeile, Ebene, Byte
    _mi = (np.unpackbits(_md, axis=3) * (1 << np.arange(8))[None, None, :, None]).sum(2)   # Meldung, Zeile, 64
    MSG_BG, MSG_OL, MSG_BARF_ = 115, 124, 56
    _rowc = []
    for r_ in range(8):
        v_, c_ = np.unique(_mi[[k_ for k_ in range(len(_mi)) if k_ not in (56, 57)], r_], return_counts=True)
        cand_ = [(cc_, vv_) for vv_, cc_ in zip(v_, c_) if vv_ not in (MSG_BG, MSG_OL)]
        _rowc.append(int(max(cand_)[1]) if cand_ else MSG_BG)
    _pk = bytearray()
    for k_ in range(len(_mi)):
        if k_ in (56, 57):
            _pk += bytes(128)
            continue
        for r_ in range(8):
            row_ = _mi[k_, r_]
            assert set(np.unique(row_)) <= {MSG_BG, MSG_OL, _rowc[r_]}, (k_, r_, np.unique(row_))
            _pk += np.packbits(row_ == _rowc[r_]).tobytes() + np.packbits(row_ == MSG_OL).tobytes()
    _pk += msgs[56 * 512:58 * 512]
    globals()["MSGROWC"] = _rowc
    globals()["MSGROWC_N"] = list(range(len(_mi)))
    open(f"{OUT}/msgs.bin", "wb").write(bytes(_pk))
    open(f"{OUT}/bobs.bin", "wb").write(bytes(bobdata))
    open(f"{OUT}/hero.bin", "wb").write(hero)
    open(f"{OUT}/shot.bin", "wb").write(build_shot())
    open(f"{OUT}/boom.bin", "wb").write(build_boom())
    open(f"{OUT}/pick.bin", "wb").write(build_pick())
    open(f"{OUT}/tablet.bin", "wb").write(build_tablet())   # 0.149: eigener Ton fuer Datentafeln
    open(f"{OUT}/clink.bin", "wb").write(build_clink())
    for nm_, fn_ in (("wshot", build_wshot), ("rshot", build_rshot), ("mshot", build_mshot), ("bounce", build_bounce)):
        open(f"{OUT}/{nm_}.bin", "wb").write(fn_())     # 0.103/0.104: eigene Waffenklaenge (wsfx.py)
    open(f"{OUT}/efire.bin", "wb").write(build_efire())
    open(f"{OUT}/flame.bin", "wb").write(build_flame())
    open(f"{OUT}/hurt.bin", "wb").write(build_hurt())
    open(f"{OUT}/hit.bin", "wb").write(build_hit())
    open(f"{OUT}/jump.bin", "wb").write(build_jump())
    open(f"{OUT}/land.bin", "wb").write(build_land())
    open(f"{OUT}/power.bin", "wb").write(build_power())
    import speech
    speech.build(OUT)
    open(f"{OUT}/laser.bin", "wb").write(build_laser())
    open(f"{OUT}/arc.bin", "wb").write(__import__("wsfx").chain())     # 0.104: schweres elektrisches Krachen
    for nm_, fn_ in (("charge", build_charge), ("poddock", build_poddock),
                     ("warn", build_warn), ("core", build_core), ("doom", build_doom)):
        open(f"{OUT}/{nm_}.bin", "wb").write(fn_())
    # 0.164 (soleil0815: "das Spiel ist exklusiv CD32 und A1200 mit CD-ROM - die computergenerierte Musik raus, damit
    # der Speicher frei wird"): kein Titelsong (T.dat) und keine Level-/Boss-/Outro-Songs (M*.dat) mehr
    for _old in ("data/T.dat", "data2/M2.dat", "data3/M1.dat", "data3/M6.dat", "data5/M9.dat"):
        if os.path.exists(f"{OUT}/{_old}"):
            os.remove(f"{OUT}/{_old}")
    open(f"{OUT}/secret.bin", "wb").write(__import__("sfxgem").take("sfx_geheimraum", 0))   # 0.86: soleil0815s Gemini-Fanfare
    def _ping():                                   # 0.87: helles, leises Metall-"Pling" (Kiste getroffen)
        sr_ = 3546895 / 214; n_ = int(sr_ * 0.09); t_ = np.arange(n_) / sr_
        x_ = (np.sin(2 * pi * 2350 * t_) + 0.45 * np.sin(2 * pi * 3960 * t_) + 0.2 * np.sin(2 * pi * 5800 * t_)) * np.exp(-t_ / 0.022)
        x_[:12] *= np.linspace(0, 1, 12)
        q_ = np.clip(np.round(x_ / np.abs(x_).max() * 100), -128, 127).astype(np.int8)
        return q_.tobytes() + (b"\0" if len(q_) % 2 else b"")
    open(f"{OUT}/ping.bin", "wb").write(_soften(_ping(), 16574))
    open(f"{OUT}/stonehit.bin", "wb").write(build_stone(False))   # 0.123: Stein statt "Pling" an der rissigen Wand
    open(f"{OUT}/stonebrk.bin", "wb").write(build_stone(True))    # 0.123: Wand zerspringt - Gesteinsbrocken prasseln
    open(f"{OUT}/scream.bin", "wb").write(_m107.scream())     # 0.109: soleil0815s Sterbeschrei (Helm)
    globals()["PINGLEN_"] = len(_ping())
    open(f"{OUT}/sboom.bin", "wb").write(build_sboom())   # 0.88: soleil0815s Explosion, leichter

    # ---------------- je Level ----------------
    TABLETS = [3, 2, 3, 2, 3, 3, 0, 0, 3, 2, 1]   # 0.164i (soleil0815): 7-1 eine Tafel am Anfang (Schalter, Platten, Knoten)   # 0.127: Tal 1 - dritte Tafel am Hebel   # 0.125: Datentafeln je Lauf-Abschnitt (Spielreihenfolge 1-1 .. 3-2, Tal)
    TYPES = {"beetle": 1, "goblin": 2, "drone": 3, "swarm": 4, "turret": 5, "hopper": 6, "dart": 7, "rock": 8, "wave": 9}
    HINTS = {}
    PICKS = {"crystal": 1, "heart": 2, "oneup": 3, "weapon": 4, "sat": 5}
    HAZC = (6, 27, 28)            # 0.126: Stacheln/Lava (6), Flut/Saeure (27/28)

    def haz_map(m_, L_):
        """0.126 (soleil0815: "Tafeln teilweise in Stacheln oder im Lava"): Schaden-Kacheln so, wie sie im Spiel liegen
        (auch die Stachelgruben der Sperren) - als bool-Karte."""
        import gates as _gh
        mg_ = _gh.apply(m_, L_.get("_gl", []), reach=False)
        h_ = np.isin(m_, HAZC) | np.isin(mg_, HAZC)
        for p_ in L_.get("_puz", []):           # 0.126: Raetselwasser und Raetselteile: dort liegt nichts
            if p_[0] == "water":
                h_[p_[2]:p_[2] + p_[5], p_[1]:p_[1] + p_[4]] = True
            elif p_[0] in ("block", "rune", "node", "mirror", "lever", "reset", "rise", "plate"):
                h_[max(0, p_[2] - 1):p_[2] + 2, p_[1]] = True
        return h_

    def trap_cols(L_):
        """0.126: Stellen, an denen Fallen ausloesen (Einsturz: der Boden bricht weg) - dort liegt nichts. Die Feuerwand
        zaehlt nicht: sie jagt den Helden, die Kristalle auf ihrem Weg sind Absicht."""
        cs_ = set()
        for e_ in L_.get("events", []):
            if e_[0] == "collapse":              # Kacheln e1..e2 in Zeile e3 brechen weg
                cs_.update((r_, c_) for c_ in range(e_[1] - 2, e_[2] + 3) for r_ in range(e_[3] - 5, e_[3] + 2))
        for mc_ in L_.get("mech", []):           # 0.149 (soleil0815: Schild lag unten im Luftstrahl vor dem 7-2-Boss):
            if mc_[0] == "updraft":              # nie ein Extra in eine Aufwind-Saeule - man kommt nicht ran
                cs_.update((r_, c_) for c_ in range(mc_[1] - 1, mc_[1] + 4) for r_ in range(mc_[2] - 1, mc_[2] + mc_[3] + 1))
        return cs_

    def unsafe_at(H_, tc_, c, r0, r1):
        """0.126: Gegenstand belegt Spalte c, Zeilen r0..r1 (r1 = unterste). Unsicher, wenn Schaden bis 2 Spalten
        daneben auf seiner Hoehe oder im Boden darunter liegt (wer ihn nimmt, stuende darin) oder wenn er in einer
        Fallen-Spalte liegt. Rueckgabe: Grund oder None."""
        TH__, TW__ = H_.shape
        if any((rr, c) in tc_ for rr in range(r0, r1 + 1)):
            return "Falle"
        for rr in range(max(0, r0 - 1), min(TH__, r1 + 2)):
            for cc in range(max(0, c - 2), min(TW__, c + 3)):
                if H_[rr, cc]:
                    return f"Schaden bei Spalte {cc}, Zeile {rr}"
        return None
    lev_i = []
    PREVAB = []
    maxbg = 0
    coff = None
    for L in LEVELS:
        if os.environ.get("GENONLY") and str(L["n"]) not in os.environ["GENONLY"].split(","):
            continue                                  # 0.106: nur zur Entwicklung (einzelne Abschnitte pruefen)
        n = L["n"]
        nb = L.get("base", n)                   # 0.102: Thema (Abschnitt B von Level 1 ist wieder Hoehle usw.)
        if os.environ.get("GENONLY") and n >= 11:        # 0.131: Einzeltest der letzten Abschnitte - Tal schon geschafft
            globals()["_ABACC"] = globals().get("_ABACC", 0) | 0x2e
        mod = importlib.import_module(L["mod"])
        m, objs_lvl = mod.build()
        L["_puz"] = list(getattr(mod, "PUZ", [])) if L.get("puz") else []
        if L.get("hand"):                      # 0.131: Mechaniken entstehen erst beim Bau der Karte
            L["mech"] = list(getattr(mod, "MECH", []))
            if getattr(mod, "GLDYN", False):   # 0.132: Sperren von Hand ebenso (Geblaese-Sprossen fuer die Wegpruefung)
                L["_gl"] = list(getattr(mod, "GL", []))
                L["gates"] = list(getattr(mod, "GATES", []))       # 0.136: Tore und Ereignisse ebenso erst beim Bau
                L["events"] = list(getattr(mod, "EVENTS", []))
        if n == 5:                             # 0.127 (soleil0815, Ore Belt: "Warnlicht oder herabrieselnde Brocken, nie wie
            # reingeklebt"): vor jeder Engstelle (groesster Luftraum der Spalte hoechstens 10 Kacheln, davor weit) rieseln
            # Brocken aus der Felskante oben und springen von unten - sobald die Stelle rechts ins Bild kommt
            H5_, W5_ = m.shape
            def _run5(x_):
                col_ = m[:, x_] != 0; rs_ = []; y_ = 0
                while y_ < H5_:
                    if not col_[y_]:
                        s_ = y_
                        while y_ < H5_ and not col_[y_]:
                            y_ += 1
                        rs_.append((s_, y_))
                    else:
                        y_ += 1
                return max(rs_, key=lambda r_: r_[1] - r_[0]) if rs_ else (0, 0)
            rr5_ = [_run5(x_) for x_ in range(W5_)]
            last5_ = -99
            for x_ in range(11, W5_ - 30):
                t_, b_ = rr5_[x_]
                w_ = b_ - t_
                pw_ = [rr5_[x_ - k_][1] - rr5_[x_ - k_][0] for k_ in range(1, 11)]
                if ((w_ <= 10 and all(v_ > 12 for v_ in pw_[:6])) or (w_ <= 7 and max(pw_) >= w_ + 5)) and x_ - last5_ > 30:
                    L.setdefault("events", []).append(("trickle", x_, t_, b_))
                    last5_ = x_
                    print(f"  Engstelle bei Spalte {x_} (Luft Zeile {t_}-{b_ - 1}): Brocken rieseln vorher")
        if L.get("puz"):                       # 0.127: wer einen Runenstein nimmt, weckt die Waechter (Flieger)
            for p_ in L["_puz"]:
                if p_[0] == "stone":
                    L.setdefault("events", []).append(("ambush", p_[1] - 3, p_[1] + 3, p_[2] + 1, 3))
        if (L.get("puz") or L.get("hand")) and L.get("_gl"):   # 0.126: Tal - Sperren von Hand (Grube mit Ringen, Membran) wie im Spiel
            import gates as _gtp
            m = _gtp.apply(m, L["_gl"])
        # 0.93: Metroidvania - Umbauten (Nischen, Tunnel), Extras darin und Sperren (Membran = feste Kacheln)
        for cv in L.get("carves", []):
            _, x0_, y0_, x1_, y1_, v_ = cv
            m[y0_:y1_ + 1, x0_:x1_ + 1] = v_
        objs_lvl = list(objs_lvl) + list(L.get("extras", []))
        if L.get("part"):                        # 0.102: zwei Abschnitte je Lauf-Level
            L, m, objs_lvl = cut_level(L, m, objs_lvl)
        _gl = []
        for gt in L.get("gates", []):
            if gt[0] in ("memb", "laser"):              # 0.98b (soleil0815): feste Sperre reicht bis auf den Boden -
                y_ = gt[2] + gt[3]                        # keine Luecke unter der Membran vor der Arena
                # 0.100 (soleil0815: "soll auf der Kante enden, nicht bis ganz unten"): bis zur ersten festen Kante -
                # in der eigenen Spalte oder direkt daneben (dort steht der Held)
                sol__ = lambda r, c: 0 <= c < m.shape[1] and m[r, c] in (1, 4, 5, 23, 24)
                while y_ < m.shape[0] and not any(sol__(y_, gt[1] + d_) for d_ in (-1, 0, 1)):
                    y_ += 1
                gt = (gt[0], gt[1], gt[2], y_ - gt[2])
            _gl.append(gt)
        L["gates"] = _gl
        # 0.104 (soleil0815: "Barrieren sauber an den Kanten, nicht reingeklebt"): eine fest gesetzte Sperre, die nicht
        # zwischen gerader Decke und geradem Boden steht, wandert zur naechsten Stelle davor, an der sie sauber sitzt
        # und den Weg trotzdem sperrt.
        if L.get("mode", 0) == 0 and not L.get("hand"):   # 0.138: Hand-Karten (7-x) setzen ihre Sperren selbst
            import gates as _gf, doors as _df
            st_f = [(tx, ty) for k, tx, ty in objs_lvl if k == "start"][0]
            bo_f = [(tx, ty) for k, tx, ty in objs_lvl if k == "boss"]
            gx_f = (bo_f[0][0] if bo_f else m.shape[1] - 40) - 8
            sol_f = lambda r, c: 0 <= r < m.shape[0] and 0 <= c < m.shape[1] and m[r, c] in (1, 3, 4, 5, 25)
            _gl2 = []
            for gt in L["gates"]:
                if gt[0] in ("memb", "laser"):
                    c_, t_, n_ = gt[1], gt[2], gt[3]
                    ok_ = (all(sol_f(t_ - 1, cc) for cc in (c_ - 1, c_, c_ + 1)) and
                           all(sol_f(t_ + n_, cc) for cc in (c_ - 1, c_, c_ + 1)))
                    if not ok_:
                        best_ = None
                        for (cc_, yy_, info_) in _gf.candidates(m, gt[0], c_ - 40, c_ + 6):
                            mc_ = _gf.close(m, gt[0], cc_, yy_, info_)
                            if _df._dist(mc_, st_f, gx_f)[1]:
                                continue                  # sperrt nicht
                            if best_ is None or abs(cc_ - c_) < abs(best_[0] - c_):
                                best_ = (cc_, info_)
                        if best_:
                            print(f"  Feste Sperre {gt[0]} {c_} -> Spalte {best_[0]} (sitzt sauber)")
                            gt = (gt[0], best_[0], best_[1][0], best_[1][1] - best_[1][0])
                        else:
                            print(f"  Feste Sperre {gt[0]} {c_}: keine saubere Stelle gefunden")
                _gl2.append(gt)
            L["gates"] = _gl2
        for gt in L.get("gates", []):
            if gt[0] == "memb":
                m[gt[2]:gt[2] + gt[3], gt[1]] = 4          # METAL: fest, bis der Dash sie aufbricht
        if L.get("mode", 0) == 0 and (L.get("plan") or L.get("niches")):   # 0.96: Sperren und Kapseln automatisch
            import gates as _gt
            st_ = [(tx, ty) for k, tx, ty in objs_lvl if k == "start"][0]
            bo_ = [(tx, ty) for k, tx, ty in objs_lvl if k == "boss"]
            gx_ = (bo_[0][0] if bo_ else m.shape[1] - 40) - 12
            av_ = [g[1] for g in L.get("gates", [])]
            for ev in L.get("events", []):
                av_ += list(range(ev[1], ev[2] + 1))
            for g_ in L.get("gates", []):      # Ziel vor der festen Sperre (Membran/Laser vor der Arena)
                if g_[0] in ("memb", "laser"):
                    gx_ = min(gx_, g_[1] - 2)
            mreach_ = m
            if L.get("plan"):
                mpre_ = m
                m, gl_, log_ = _gt.place(m, st_, gx_, L["plan"], av_)
                # 0.164o (soleil0815, 3-2: "rechts lang, an der Seite hoch, schnell zum Wasserbecken - und schon bin ich
                # da, richtig sinnfrei"): die Labortuer vor dem Boss-Schacht braucht die Karte - und die liegt nicht
                # gleich davor, sondern in der Kammer des Labyrinths, die vom Start am weitesten weg ist (Umweg Pflicht)
                for i_, g_ in enumerate(gl_):
                    if g_[0] == "card" and g_[1] > m.shape[1] * 0.6:
                        mr_ = _gt.apply(mpre_, gl_, reach=True)
                        import doors as _dd
                        d_, _ok = _dd._dist(mr_, st_, gx_)
                        far_ = [(v, x, y) for (x, y), v in d_.items() if x < g_[1] - 20 and _gt._floor_ok(m, y, x, x + 1)
                                and all(abs(x - a_) > 3 for a_ in av_)]
                        if far_:
                            v_, x_, y_ = max(far_)
                            gl_[i_] = ("card", x_, y_)
                            log_.append(f"Schluesselkarte verlegt nach Spalte {x_}, Boden {y_} (Weg {v_} Schritte)")
                L["_gl"] = gl_
                mreach_ = _gt.apply(mpre_, gl_, reach=True)
                for t_ in log_:
                    print("  " + t_)
                L["gates"] = [g for g in L.get("gates", []) if g[0] in ("caps", "memb", "laser", "anchor", "kdoor", "card")] + \
                    [g for g in gl_ if g[0] in ("caps", "memb", "laser", "anchor", "kdoor", "card")]
                av_ += [g[1] for g in gl_]
            if L.get("niches"):
                a_, b_, k_ = L["niches"]
                m, ng_, nx_ = _gt.niches(m, a_, b_, k_, av_)
                L["gates"] += ng_
                objs_lvl += nx_
                print(f"  {len(ng_)} Haken-Nischen bei " + ", ".join(str(g[1]) for g in ng_))
                if ng_ and L.get("niche_caps"):
                    c0_ = min(g[1] for g in ng_)
                    mreach_ = _gt.niches(mreach_, a_, b_, k_, av_)[0]
                    cx0_, cx1_ = c0_ - 40, c0_ - 6
                    ch_ = [e_ for e_ in L.get("events", []) if e_[0] == "chase"]
                    if ch_ and L["niche_caps"] == "hook":   # 0.164n (soleil0815: "den Haken dort hinlegen, wo es in den Schacht zur
                        cx0_, cx1_ = ch_[0][1] - 30, ch_[0][1] - 3   # Feuerwalze runtergeht" - jeder kommt vorbei und braucht ihn gleich)
                    _, cg_, clog_ = _gt.place(mreach_, st_, gx_, [(L["niche_caps"], "caps", cx0_, cx1_, False)], av_)
                    if ch_ and L["niche_caps"] == "hook":
                        L["_hooktab"] = [(g_[1], g_[2]) for g_ in cg_ if g_[0] == "caps"]
                    L["gates"] += cg_
                    for t_ in clog_:
                        print("  " + t_)
        if L.get("mode", 0) == 0 and n != 1 and L.get("part") != "B" and not L.get("puz") and not L.get("hand"):   # 0.98: Hinweispfeil-Tabelle (ab Level 2,
            # 0.127: nicht im Tal - dort gibt es keinen Weg "nach rechts", und die leere Tabelle kostete 1760 Bytes
            # ohne feste Schilder; 0.102: nur in den Erkundungs-Abschnitten A - B ist kurz und geradlinig, Speicher)
            import hints as _hn
            st_ = [(tx, ty) for k, tx, ty in objs_lvl if k == "start"][0]
            bo_ = [(tx, ty) for k, tx, ty in objs_lvl if k == "boss"]
            HINTS[n] = _hn.table(mreach_ if L.get("plan") else m, st_, (bo_[0][0] if bo_ else m.shape[1] - 40) - 12)
            print(f"  Hinweis-Tabelle: {sum(1 for v in HINTS[n] if v)} Punkte mit Richtung")
        if L.get("mode", 0) == 0:              # 0.95: Abkuerzungstueren (Schott) - Umweg hin, Tuer zurueck
            import doors
            st_ = [(tx, ty) for k, tx, ty in objs_lvl if k == "start"][0]
            bo_ = [(tx, ty) for k, tx, ty in objs_lvl if k == "boss"]
            gx_ = (bo_[0][0] if bo_ else m.shape[1] - 40) - 12
            av_ = [g[1] for g in L.get("gates", [])]
            for ev in L.get("events", []):
                av_ += list(range(ev[1], ev[2] + 1))
            L["gates"] = [g for g in L.get("gates", []) if g[0] != "door"]
            # 0.106 (soleil0815: "Tuer zwischen zwei Platten fuehrt nirgendwo hin"): Abkuerzungstueren gehen nur von
            # hinten auf - wer nach rechts spielt, sieht eine Tuer ohne Sinn. Keine mehr.
            for (c_, t_, li_) in []:
                m[t_:t_ + 3, c_:c_ + 2] = 4                 # zu, bis man sie von rechts oeffnet
                if li_:
                    m[t_ - li_:t_, c_:c_ + 2] = 4           # Stahl ueber der Tuer bis zur Decke
                L["gates"].append(("door", c_, t_, 0))
                print(f"  Abkuerzungstuer bei Spalte {c_}, Zeile {t_}" + (" (mit Sturz)" if li_ else ""))
        if L.get("mode", 0) == 0 and (L.get("secrets") or L.get("rests") or L.get("auto_amb") or L.get("flood")):
            # 0.99 (soleil0815: Hoehle - "Geheimraeume und ruhige Raeume zwischen der Action"):
            # Geheimraum: an einer Felswand am Weg eine Kammer 5 x 3 hinter einer rissigen Wand (zerschiessbar),
            # drinnen Scheinfels, der beim Betreten verschwindet - dann liegt der Schatz da (Ereignis "secret").
            # Rastplatz: flaches Stueck Weg ohne Gegner, mit Herz und Leuchtpilzen.
            import doors
            st_ = [(tx, ty) for k, tx, ty in objs_lvl if k == "start"][0]
            bo_ = [(tx, ty) for k, tx, ty in objs_lvl if k == "boss"]
            gx_ = (bo_[0][0] if bo_ else m.shape[1] - 40) - 12
            dd_, _ = doors._dist(mreach_ if L.get("plan") else m, st_, gx_)   # mit Faehigkeiten (Sperren offen)
            used_ = [g[1] for g in L.get("gates", [])] + [ev[1] for ev in L.get("events", [])]
            H_, W_ = m.shape
            sol_ = lambda r, c: 0 <= r < H_ and 0 <= c < W_ and m[r, c] in (1, 4, 5)
            emp_ = lambda r, c: 0 <= r < H_ and 0 <= c < W_ and m[r, c] == 0
            spots_ = sorted(set(dd_.keys()))
            for (x0s_, x1s_) in L.get("secrets", []):
                done_ = False
                for (cx_, cy_) in spots_:
                    if done_ or not (x0s_ <= cx_ <= x1s_) or any(abs(cx_ - u_) < 14 for u_ in used_):
                        continue
                    for dir_ in (1, -1):
                        w_ = cx_ + dir_                        # Wand direkt neben dem Standplatz
                        if not all(emp_(cy_ - k_, cx_) for k_ in (1, 2, 3)):
                            continue
                        cols_ = [w_ + dir_ * i_ for i_ in range(6)]
                        if not all(sol_(r_, c_) for c_ in cols_ for r_ in range(cy_ - 4, cy_ + 1)):
                            continue
                        room_ = sorted(cols_[1:5])
                        m[cy_ - 3:cy_, w_] = 23                       # rissige Wand (zerschiessbar)
                        m[cy_ - 3:cy_, room_[0]:room_[-1] + 1] = 24   # Scheinfels
                        # 0.161 (soleil0815, Foto 1-1: "herausgebrochenes Stueck", "gerade Wand wie frueher"): die gewoelbte
                        # Kammer von 0.140 ist wieder ein gerader Kasten (4 x 3) - der Zweig bleibt fuer spaeter abschaltbar
                        if False and L["n"] == 1 and all(sol_(cy_ - 5, c_) for c_ in room_):
                            # 0.140 (soleil0815: "Geheimraeume in der Hoehle wie ein Kasten ausgeschnitten"): gewoelbte
                            # Decke (mittlere Spalten eine Reihe hoeher) und eine abgerundete hintere Ecke
                            far_ = room_[-1] if dir_ > 0 else room_[0]
                            m[cy_ - 4, room_[1]:room_[2] + 1] = 24
                            m[cy_ - 3, far_] = 1
                            L.setdefault("events", []).append(("secret", room_[0], room_[-1], cy_ - 4, cy_ - 1,
                                                               0 if dir_ > 0 else 1))
                        else:
                            L.setdefault("events", []).append(("secret", room_[0], room_[-1], cy_ - 3, cy_ - 1))
                        used_.append(cx_)
                        print(f"  Geheimraum bei Spalte {room_[0]}-{room_[-1]}, Zeile {cy_ - 3}")
                        done_ = True
                        break
            for (x0r_, x1r_) in L.get("rests", []):
                best_ = None
                for (cx_, cy_) in spots_:
                    if not (x0r_ <= cx_ <= x1r_) or any(abs(cx_ - u_) < 12 for u_ in used_):
                        continue
                    run_ = all(sol_(cy_, c_) and all(emp_(cy_ - k_, c_) for k_ in (1, 2, 3, 4)) for c_ in range(cx_ - 4, cx_ + 6))
                    if run_:
                        sc_ = abs(cx_ - (x0r_ + x1r_) // 2)
                        if best_ is None or sc_ < best_[0]:
                            best_ = (sc_, cx_, cy_)
                if best_:
                    _, cx_, cy_ = best_
                    L.setdefault("restzones", []).append((cx_ - 14, cx_ + 14))
                    objs_lvl = [o_ for o_ in objs_lvl if not (o_[0] == "heart" and abs(o_[1] - cx_) < 30)]
                    objs_lvl.append(("heart", cx_, cy_ - 1))
                    for c_ in (cx_ - 3, cx_ - 2, cx_ + 3, cx_ + 4):
                        if m[cy_ - 1, c_] == 0:
                            m[cy_ - 1, c_] = 8                   # Leuchtpilze
                    used_.append(cx_)
                    print(f"  Rastplatz bei Spalte {cx_}, Boden {cy_}")
            # 0.101 (soleil0815: "da muss mehr passieren"): weitere Hinterhalte auf dem Weg - Drohnen brechen aus
            # der Decke, links und rechts vom Helden (schneiden den Rueckweg ab). Nicht an Rastplaetzen.
            rz_ = L.get("restzones", [])
            for fr_ in L.get("auto_amb", []):
                want_ = int(W_ * fr_)
                best_ = None
                for (cx_, cy_) in spots_:
                    if abs(cx_ - want_) > 30 or any(abs(cx_ - u_) < 18 for u_ in used_) or \
                            any(a__ - 4 <= cx_ <= b__ + 4 for a__, b__ in rz_):
                        continue
                    if not all(emp_(cy_ - k_, c_) for k_ in range(1, 7) for c_ in range(cx_ - 3, cx_ + 4)):
                        continue
                    if not all(sol_(cy_, c_) for c_ in range(cx_ - 3, cx_ + 4)):
                        continue
                    sc_ = abs(cx_ - want_)
                    if best_ is None or sc_ < best_[0]:
                        best_ = (sc_, cx_, cy_)
                if best_:
                    _, cx_, cy_ = best_
                    L.setdefault("events", []).append(("ambush", cx_ - 2, cx_ + 2, cy_, 4))
                    used_.append(cx_)
                    print(f"  Hinterhalt bei Spalte {cx_}, Boden {cy_}")
            # 0.103 Fortschritt: Faehigkeit des Abschnitts als Kapsel kurz vor dem ersten Hinterhalt (dort wird sie gebraucht)
            abn_ = L.get("abcaps", {}).get(L.get("part", ""))
            if abn_:
                import gates as _gq
                amb_ = sorted(ev_[1] for ev_ in L.get("events", []) if ev_[0] == "ambush")
                want_ = (amb_[0] - 14) if amb_ else int(W_ * 0.2)
                best_ = None
                for (cx_, cy_) in spots_:
                    if cx_ < 12 or any(abs(cx_ - u_) < 4 for u_ in used_ if u_ not in amb_):
                        continue
                    if not all(emp_(cy_ - k_, cx_ + d_) for k_ in (1, 2, 3) for d_ in (0, 1)) or not sol_(cy_, cx_ + 1):
                        continue
                    sc_ = abs(cx_ - want_)
                    if best_ is None or sc_ < best_[0]:
                        best_ = (sc_, cx_, cy_)
                assert best_, "kein Platz fuer die Kapsel " + abn_
                L["gates"] = list(L.get("gates", [])) + [("caps", best_[1], best_[2], _gq.AB[abn_])]
                used_.append(best_[1])
                print(f"  Kapsel {abn_} (Fortschritt) bei Spalte {best_[1]}, Boden {best_[2]}")
            # 0.103 (soleil0815: "das Steigen passt nicht rein - die Saeure soll einfach auf ihrer Hoehe bleiben"):
            # feste Becken im Boden, 3 Kacheln breit (mit normalem Sprung zu ueberwinden), 2 tief, auf dem Weg.
            # Nur in flachen Bodenstuecken (9 Spalten, 4 Reihen Luft), mit Abstand zueinander und zu Sperren.
            if L.get("flood"):
                gcol_ = [g_[1] for g_ in L.get("gates", [])] + [ev_[1] for ev_ in L.get("events", [])]
                pools_ = []
                fl_ok_ = lambda r, c: sol_(r, c) or (0 <= r < H_ and 0 <= c < W_ and m[r, c] in (15, 16))
                # 0.112 (soleil0815: "die Becken sind einfach nur so da, es lohnt sich gar nicht, dort lang zu gehen"):
                # im Labor liegen die Becken auf dem Hauptweg (kuerzester Weg Start -> Ziel) und sind 5 breit -
                # man muss sie ueberspringen (Doppelsprung, Dash oder Haken). Sonst wie bisher 3 breit irgendwo.
                pw_ = 5 if L["flood"] == "water" else 3
                main_ = None
                if pw_ == 5:
                    import reach as _rc
                    _rc.analyse(doors._norm(mreach_ if L.get("plan") else m), st_, gx_)
                    ed_, s0_ = _rc.analyse.edges, _rc.analyse.s0
                    par_ = {s0_: None}; q_ = [s0_]; qi_ = 0
                    while qi_ < len(q_):
                        c_ = q_[qi_]; qi_ += 1
                        for nb_ in ed_.get(c_, []):
                            if nb_ not in par_:
                                par_[nb_] = c_; q_.append(nb_)
                    tg_ = [k_ for k_ in q_ if k_[0] >= gx_ - 2]
                    if tg_:
                        k_ = tg_[0]; main_ = set()
                        while k_ is not None:
                            main_.add(k_)
                            pk_ = par_[k_]
                            if pk_ is not None and pk_[1] == k_[1]:      # gleiche Bodenhoehe: dazwischen wird gelaufen
                                for x_ in range(min(pk_[0], k_[0]), max(pk_[0], k_[0]) + 1):
                                    main_.add((x_, k_[1]))
                            k_ = pk_
                for (mg_, gap_, sp_) in ((2, 8, 20), (1, 5, 14)):    # erst grosszuegig, sonst enger (kurze Abschnitte)
                    for (cx_, cy_) in sorted(spots_):
                        if len(pools_) >= L.get("npools", 5) or (pools_ and mg_ == 1 and len(pools_) >= 3):
                            break
                        if main_ is not None and not all((cx_ + k_, cy_) in main_ for k_ in range(-2, pw_ + 1)):
                            continue                    # nicht auf dem Hauptweg
                        if cx_ < 30 or cx_ > W_ - 40 or any(abs(cx_ - u_) < gap_ for u_ in gcol_ + used_) or \
                                any(abs(cx_ - p_[0]) < sp_ for p_ in pools_):
                            continue
                        c0_ = cx_ - 1
                        air_ = all(fl_ok_(cy_, c_) and all(emp_(cy_ - k_, c_) for k_ in (1, 2, 3))
                                   for c_ in range(c0_ - mg_ - (1 if pw_ == 5 else 0), c0_ + pw_ + mg_))
                        if not air_:
                            continue
                        if not all(fl_ok_(cy_ + 1, c_) and sol_(cy_ + 2, c_) for c_ in range(c0_ - 1, c0_ + pw_ + 1)):
                            # 0.112: Laborstege sind 2 Kacheln dick - fehlt der Wannenboden darunter, kommt eine Reihe Metall
                            # unter das Becken, aber nur wo darunter 3 Reihen frei sind (unten wird nichts zugebaut)
                            if pw_ != 5 or not all(fl_ok_(cy_ + 1, c_) and (sol_(cy_ + 2, c_) or
                                                   all(emp_(cy_ + k_, c_) for k_ in (2, 3, 4)))
                                                   for c_ in range(c0_ - 1, c0_ + pw_ + 1)):
                                continue
                            for c_ in range(c0_ - 1, c0_ + pw_ + 1):
                                if not sol_(cy_ + 2, c_):
                                    m[cy_ + 2, c_] = 4
                            print(f"  Becken bei Spalte {c0_}: Wannenboden unter dem Steg")
                        if pw_ == 5:
                            m[cy_, c0_ - 1] = 4 if m[cy_, c0_ - 1] in (15, 16) else m[cy_, c0_ - 1]   # fester Rand
                            m[cy_, c0_ + pw_] = 4 if m[cy_, c0_ + pw_] in (15, 16) else m[cy_, c0_ + pw_]
                        m[cy_, c0_:c0_ + pw_] = 27
                        m[cy_ + 1, c0_:c0_ + pw_] = 28
                        pools_.append((c0_, cy_))
                    if pools_:
                        break
                L["_pools"] = pools_
                L["_poolw"] = pw_
                if pw_ == 5:
                    # 0.112: die Belohnung erscheint erst, wenn der Schaltkasten zerschossen ist (deco.s cab_hit) - unten
                    # im Becken, im ersten ein Extraleben, in den anderen drei Kristalle
                    print(f"  Becken auf dem Hauptweg ({len(pools_)}), Belohnung unten: Extraleben im ersten, sonst Kristalle")
                print(f"  Becken ({L['flood']}): {len(pools_)} bei " + ", ".join(f"{p_[0]}/{p_[1]}" for p_ in pools_))
        if L.get("mode", 0) == 0 and L.get("puzzle"):   # 0.106: Raetselraum (Dash + Haken)
            m = puzzle_room(n, m, L, objs_lvl)
        if L.get("mode", 0) == 0:                 # 0.101 (soleil0815: "Raum, in den man nicht reinkommt"): Pruefung
            m = hazard_fix(n, m, L)
            m, objs_lvl = pockets(n, m, objs_lvl, L)
            # 0.102: durchspielbar? Vom Start bis zum Ziel (Boss bzw. Ausgang) mit allen Faehigkeiten des Abschnitts
            import doors as _dd
            st__ = [(tx, ty) for k, tx, ty in objs_lvl if k == "start"][0]
            bo__ = [(tx, ty) for k, tx, ty in objs_lvl if k == "boss"][0]
            import gates as _gq
            if n == 6:
                # 0.111 (soleil0815: "in 1-2 kann man ganz oben bis zum Boss durchlaufen und sich den Rest sparen"):
                # Trennwand im oberen Gang links vom letzten Schacht (Metall wie Decke und Boden daneben); der Boss
                # bleibt ueber den Schacht erreichbar (Pruefung "Durchspielbar" gleich danach).
                assert (m[13:20, 213:215] == 0).all() and m[11, 213] == 4 and m[20, 213] == 4, "1-2: Wandstelle anders"
                m = m.copy()
                m[12:20, 213:215] = 4
                print("  1-2: Trennwand im oberen Gang (Spalte 213-214) - keine Abkuerzung zum Boss")
            mr__ = _gq.apply(m, L.get("_gl", []), reach=True)
            for g__ in L.get("gates", []):               # Sperren gelten als offen (die Faehigkeit hat man dann)
                if g__[0] in ("memb", "laser", "kdoor"):
                    for c__ in range(g__[1] - 1, g__[1] + 3):
                        if 0 <= c__ < mr__.shape[1]:
                            sl__ = mr__[g__[2]:g__[2] + g__[3], c__]     # 0.104: nur die Sperre, nicht die Fassung
                            sl__[sl__ == 4] = 0
            ok__ = _dd._dist(mr__, st__, bo__[0] - 8)[1]
            # 0.103: jede Sperre braucht eine Faehigkeit, die man bis hierher schon hat (Fortschritt Abschnitt fuer
            # Abschnitt - in 0.103 stand sonst ein Laserzaun in 2-2, bevor es den Schutz gibt)
            have__ = globals().get("_ABACC", 0) | sum(1 << g__[3] for g__ in L.get("gates", []) if g__[0] == "caps")
            need__ = {"memb": "dash", "laser": "shield", "tunnel": "ball", "neck": "ball", "pit": "hook", "anchor": "hook"}
            # 0.104 (soleil0815: "hat er den Haken verpasst, muss er ihn im naechsten Abschnitt finden"): fuer jede
            # Faehigkeit, die hier gebraucht, aber nicht in diesem Abschnitt gefunden wird, liegt eine Ersatz-Kapsel
            # kurz vor der ersten Stelle, die sie braucht (wer sie schon hat, sieht sie nicht).
            own__ = {g__[3] for g__ in L.get("gates", []) if g__[0] == "caps"}
            first__ = {}
            for g__ in list(L.get("gates", [])) + list(L.get("_gl", [])):
                k__ = g__[0] if g__[0] != "col" else ("memb" if any(h_[0] == "memb" and h_[1] == g__[1]
                                                                    for h_ in L.get("gates", [])) else "laser")
                if k__ in need__ and k__ != "anchor" or (k__ == "anchor" and False):
                    b__ = _gq.AB[need__[k__]]
                    if b__ not in own__:
                        first__[b__] = min(first__.get(b__, 10 ** 6), g__[1])
            if first__:
                dd__ = _dd._dist(mr__, st__, bo__[0] - 8)[0]
                for b__, c__ in sorted(first__.items()):
                    best__ = None
                    for (sx_, sy_) in dd__:
                        if not (c__ - 30 <= sx_ <= c__ - 6):
                            continue
                        if not (m[sy_, sx_] in (1, 4, 5) and m[sy_, sx_ + 1] in (1, 4, 5) and
                                all(m[sy_ - k_, sx_ + d_] == 0 for k_ in (1, 2, 3) for d_ in (0, 1))):
                            continue
                        sc_ = abs(sx_ - (c__ - 12))
                        if best__ is None or sc_ < best__[0]:
                            best__ = (sc_, sx_, sy_)
                    if best__:
                        L["gates"] = list(L["gates"]) + [("caps", best__[1], best__[2], b__)]
                        print(f"  Ersatz-Kapsel {[k for k, v in _gq.AB.items() if v == b__][0]} bei Spalte {best__[1]} "
                              f"(vor Spalte {c__}, falls im Abschnitt davor verpasst)")
                    else:
                        print(f"  FEHLER: kein Platz fuer die Ersatz-Kapsel (Faehigkeit {b__}) vor Spalte {c__}")
                        ok__ = False
            # 0.149 (soleil0815: "wenn man den Kettenblitz am Anfang nicht findet - kann man ihn spaeter wiederfinden?"):
            # Faehigkeiten, die man nicht braucht (Kettenblitz, nur in 1-2), bekommen eine Ersatz-Kapsel kurz nach dem
            # Start des Abschnitts in L["ersatz"][Abschnitt A/B] - wer sie schon hat, sieht sie nicht (mv.s .caps).
            for nm__ in L.get("ersatz", {}).get(L.get("part", ""), []):
                b__ = _gq.AB[nm__]
                if any(g__[0] == "caps" and g__[3] == b__ for g__ in L.get("gates", [])):
                    continue
                dd2__ = _dd._dist(mr__, st__, bo__[0] - 8)[0]
                capc_ = {g__[1] for g__ in L.get("gates", [])}
                hz2_, tc2_ = haz_map(m, L), trap_cols(L)   # nicht auf Einsturzboden, nicht neben Schaden
                best__ = None
                for (sx_, sy_) in dd2__:
                    if not (st__[0] + 20 <= sx_ <= st__[0] + 60) or any(abs(sx_ - c2_) < 6 for c2_ in capc_):
                        continue
                    if not (m[sy_, sx_] in (1, 4, 5) and m[sy_, sx_ + 1] in (1, 4, 5) and
                            all(m[sy_ - k_, sx_ + d_] == 0 for k_ in (1, 2, 3) for d_ in (0, 1))):
                        continue
                    if any(unsafe_at(hz2_, tc2_, cc_, sy_ - 3, sy_ - 1) for cc_ in (sx_, sx_ + 1)):
                        continue
                    sc_ = abs(sx_ - (st__[0] + 26)) + 3 * abs(sy_ - st__[1])
                    if best__ is None or sc_ < best__[0]:
                        best__ = (sc_, sx_, sy_)
                assert best__, f"kein Platz fuer die Ersatz-Kapsel {nm__}"
                L["gates"] = list(L["gates"]) + [("caps", best__[1], best__[2], b__)]
                print(f"  Ersatz-Kapsel {nm__} bei Spalte {best__[1]}, Boden {best__[2]} (falls frueher verpasst)")
            for g__ in list(L.get("gates", [])) + list(L.get("_gl", [])):
                k__ = g__[0] if g__[0] != "col" else ("memb" if any(h_[0] == "memb" and h_[1] == g__[1]
                                                                    for h_ in L.get("gates", [])) else "laser")
                if k__ in need__ and not have__ & (1 << _gq.AB[need__[k__]]):
                    print(f"  FEHLER: {g__[0]} bei Spalte {g__[1]} braucht {need__[k__]} - noch nicht gefunden")
                    ok__ = False
            # 0.164h (soleil0815: "manche Plattformen kleben direkt uebereinander - sieht aus wie vom Zufallsgenerator"):
            # liegen zwei Einweg-Plattformen 1-2 Zeilen uebereinander und ueberlappen sich, bleibt nur die obere
            # (die untere bringt keinen Hoehengewinn). Die Pruefung "Durchspielbar" gleich danach sichert den Weg.
            if L["mode"] == 0 and n not in (3,):     # 2-1: die kurze Platte unter dem Steg gehoert zum sicheren Weg ueber die Lava
                runs_ = []
                for r_ in range(m.shape[0]):
                    c_ = 0
                    while c_ < m.shape[1]:
                        if m[r_, c_] == 2:
                            e_ = c_
                            while e_ + 1 < m.shape[1] and m[r_, e_ + 1] == 2:
                                e_ += 1
                            runs_.append((r_, c_, e_))
                            c_ = e_ + 1
                        else:
                            c_ += 1
                gone_ = 0
                # 0.164k (soleil0815: "im Labor schwimmt ein Rebound im Wasser, im Reaktor Wavegun-Munition in der Saeure"):
                # eine Platte, auf der etwas liegt oder steht (Extra, Waffe, Gegner), bleibt immer
                sup_ = {(o_[2], o_[1]) for o_ in objs_lvl}
                for g_ in list(L.get("gates", [])) + list(L.get("_gl", [])):   # Kapseln/Waffen: Platz darunter
                    if g_[0] == "caps":
                        sup_ |= {(g_[2] + d_, g_[1] + e_) for d_ in (0, 1, 2) for e_ in (-1, 0, 1, 2)}
                held_ = lambda r_, a_, b_: any((r_, c_) in sup_ for c_ in range(a_, b_ + 1))
                for (r1_, a1_, b1_) in runs_:
                    for (r2_, a2_, b2_) in runs_:
                        if r2_ - r1_ == 1 and a2_ <= b1_ + 1 and a1_ <= b2_ + 1:   # direkt aneinander, auch Ecke an Ecke (0.164l)
                            # nur das Stueck unter der oberen weg - ragt die untere seitlich hervor, bleibt
                            # dieser Teil als Stufe (auf dem verdeckten Teil kann man ohnehin nicht stehen)
                            lo_, hi_ = max(a1_, a2_), min(b1_, b2_)
                            if held_(r2_, lo_, hi_):
                                continue
                            if (m[r2_, lo_:hi_ + 1] == 2).any():
                                m[r2_, lo_:hi_ + 1] = np.where(m[r2_, lo_:hi_ + 1] == 2, 0, m[r2_, lo_:hi_ + 1])
                                gone_ += 1
                            # 0.164l (soleil0815: "halb drangeklatscht"): bleibt von der unteren Platte nur ein Stummel
                            # (unter 3 Kacheln) neben der oberen, faellt er ganz weg
                            for (u_, v_) in ((a2_, min(b2_, lo_ - 1)), (max(a2_, hi_ + 1), b2_)):
                                if u_ <= v_ and v_ - u_ + 1 < 3 and (m[r2_, u_:v_ + 1] == 2).all() and not held_(r2_, u_, v_):
                                    m[r2_, u_:v_ + 1] = 0
                                    gone_ += 1
                # Leitern aus kurzen Platten mit nur einer Zeile Luft dazwischen (wirkt wie zusammengeklebt):
                # die mittlere faellt weg, wenn darunter (2-4 Zeilen tiefer) noch eine Stufe oder Boden liegt -
                # der Sprung (4 Kacheln) reicht dann von dort zur oberen
                sol_ = lambda r, c: 0 <= r < m.shape[0] and m[r, c] in (1, 2, 4, 5, 23, 25)
                for (r1_, a1_, b1_) in runs_:
                    for (r2_, a2_, b2_) in runs_:
                        if r2_ - r1_ != 2 or not (a2_ <= b1_ and a1_ <= b2_) or not (m[r2_, a2_:b2_ + 1] == 2).all():
                            continue
                        if not (m[r1_, a1_:b1_ + 1] == 2).all():
                            continue
                        lo_, hi_ = max(a1_, a2_), min(b1_, b2_)
                        if held_(r2_, a2_, b2_):
                            continue
                        if any(sol_(r1_ + d_, c_) for d_ in (3, 4) for c_ in range(lo_, hi_ + 1)):
                            m[r2_, a2_:b2_ + 1] = 0
                            gone_ += 1
                print(f"  Plattformen aufgeraeumt: {gone_} zu dicht unter einer anderen")
            if L["mode"] == 0:
                for r_ in range(1, m.shape[0] - 1):        # 0.164l: Pruefung - einzelne Plattenkachel an einer anderen Platte?
                    for c_ in range(1, m.shape[1] - 1):
                        if m[r_, c_] == 2 and m[r_, c_ - 1] != 2 and m[r_, c_ + 1] != 2 and \
                           any(m[r_ + d_, c_ + e_] == 2 for d_ in (-1, 1) for e_ in (-1, 0, 1)):
                            print(f"  STUMMEL: Plattenkachel Spalte {c_}, Zeile {r_}")
            # 0.109 (soleil0815: "keine Sackgassen - nie darf dem Spieler spaeter etwas fehlen"): Schritt fuer Schritt
            # nachspielen - am Anfang nur die Faehigkeiten frueherer Abschnitte; eine Sperre ist nur offen, wenn
            # man ihre Faehigkeit schon hat; eine Kapsel zaehlt erst, wenn man sie so erreicht. Am Ende muss das
            # Ziel erreichbar sein.
            hv_ = globals().get("_ABACC", 0)
            for _it in range(8):
                ms_ = _gq.apply(m, L.get("_gl", []), reach=True)
                for g__ in L.get("gates", []):
                    if g__[0] in ("memb", "laser", "kdoor"):
                        nd_ = need__.get(g__[0])
                        if nd_ and not hv_ & (1 << _gq.AB[nd_]):
                            continue                         # Sperre bleibt zu
                        for c__ in range(g__[1] - 1, g__[1] + 3):
                            if 0 <= c__ < ms_.shape[1]:
                                sl__ = ms_[g__[2]:g__[2] + g__[3], c__]
                                sl__[sl__ == 4] = 0
                dd_, okk_ = _dd._dist(ms_, st__, bo__[0] - 8)
                new_hv_ = hv_
                for g__ in L.get("gates", []):
                    if g__[0] == "caps" and _dd._near(dd_, g__[1] - 2, g__[1] + 2, g__[2]) is not None:
                        new_hv_ |= 1 << g__[3]
                if new_hv_ == hv_:
                    break
                hv_ = new_hv_
            # 0.124 (soleil0815: "in 1-2 in eine Sackgasse gelaufen - kleiner Spalt, ohne die Rolle kam ich nicht raus"):
            # Fallen suchen - mit dem Doppelsprung (so weit kommt der Spieler wirklich hinein) muss man von JEDEM
            # erreichbaren Standplatz wieder zum Ziel kommen. Rechnet nur mit den Faehigkeiten, die man hier hat.
            import reach as _rch
            # 0.125 (soleil0815: Sackgasse in 2-2 unten bei der Feuerwand - hinein nur als Kugel, heraus nicht mehr):
            # Kugel-Tunnel so, wie sie im Spiel sind (2 hoch, nur als Kugel, die Kugel springt nicht), Lava/Stacheln/
            # Flut sind kein Weg (ohne Schaden).
            mg_ = _gq.apply(m, L.get("_gl", []), reach=False)
            msb_ = ms_.copy()
            for g__ in L.get("_gl", []):
                if g__[0] in ("tunnel", "neck"):
                    msb_[g__[2]:g__[3] - 2, g__[1]:g__[1] + 2] = mg_[g__[2]:g__[3] - 2, g__[1]:g__[1] + 2]
            bl_ = bool(hv_ & (1 << _gq.AB["ball"]))
            if hv_ & (1 << _gq.AB["hook"]):           # 0.125: mit dem Haken ueber die Grube (die Ringe tragen) - das
                for g__ in L.get("_gl", []):          # Wasser/die Stacheln liegen dann nicht auf dem Pflichtweg
                    if g__[0] == "pit":
                        sl__ = msb_[g__[2]:g__[2] + 3, g__[1]:g__[1] + _gq.PITW]
                        sl__[sl__ == 6] = 1
            rb_ = _dd._norm(msb_, haz=True)
            se_, go_, _, _ = _rch.analyse(rb_, st__, bo__[0] - 8, jump_up=6, jump_x=7, ball=bl_)   # Doppelsprung
            _, _, tr4_, _ = _rch.analyse(rb_, list(se_), bo__[0] - 8, jump_up=4, jump_x=6, ball=bl_)   # ein Sprung (2,4 px/Bild, 46 Bilder Flug)
            tr_ = sorted(set(se_) & tr4_)      # hinein mit Doppelsprung, heraus mit einem sicheren Sprung
            _, gos_, _, _ = _rch.analyse(rb_, st__, bo__[0] - 8, jump_up=4, jump_x=6, ball=bl_)
            if not gos_:
                print("  FEHLER: Pflichtweg nicht ohne Schaden (Lava/Stacheln/Flut) mit sicherem Sprung machbar")
                L["_nosafe"] = True
            rr_ = _dd._norm(ms_); so_ = np.isin(rr_, (1, 4)); sp_ = set()
            for (x_, y_) in se_:                     # 0.124: 2 hohe Spalten direkt neben einem Standplatz
                for d_ in (-1, 1):
                    c_ = x_ + d_
                    if 0 <= c_ < rr_.shape[1] and y_ >= 3 and so_[y_, c_] and not so_[y_ - 1, c_] and not so_[y_ - 2, c_] and so_[y_ - 3, c_]:
                        sp_.add((c_, y_))
            if sp_:
                print(f"  Spalten 2 hoch neben Standplaetzen: {sorted(sp_)[:30]}")
            if tr_:
                print(f"  FALLE: {len(tr_)} Standplaetze ohne Rueckweg, z. B. {tr_[:8]}")
                if os.environ.get("TRAPDBG"):
                    sx__, _, _, _ = _rch.analyse(rb_, [tr_[0]], bo__[0] - 8, jump_up=4, jump_x=6, ball=bl_)
                    print("   von", tr_[0], "erreichbar (Sprung 4):", sorted(sx__)[:5], "...", sorted(sx__)[-5:], len(sx__))
                    print("   alle Fallen:", tr_)
                L["_traps"] = tr_
            else:
                print("  Fallen-Pruefung (mit Doppelsprung, nur Faehigkeiten, die man hier hat): keine")
            print(f"  Sackgassen-Pruefung (nur Faehigkeiten, die man sicher hat): {'ja' if okk_ else 'NEIN'}")
            ok__ = ok__ and okk_ and not tr_ and not L.get("_nosafe")   # 0.124/0.125: Falle oder Schaden-Pflicht bricht ab
            print(f"  Durchspielbar (Start -> {'Ausgang' if L.get('noboss') else 'Boss'}): {'ja' if ok__ else 'NEIN'}")
            assert ok__ or os.environ.get("NOASSERT"), f"Level {n}: Ziel nicht erreichbar"
            ROUTE_OK[n] = ok__
        level_mod = importlib.import_module("level1")
        level_mod.export_tmx(m, objs_lvl, os.path.join(HERE, "levels", f"level{n}.tmx"))
        TH_, TW_ = m.shape
        # 0.59: Kartengroesse je Level. Grenzen: Breite <= MAXTW (Gegner-x als Wort*4), Hoehe <= MAXTH
        # (die Spielfeldpuffer sind so hoch wie die hoechste Karte - Chip-RAM), mindestens 2 Bildschirme breit.
        assert 40 <= TW_ <= MAXTW and 16 <= TH_ <= MAXTH, f"Level {n}: Karte {TW_} x {TH_} ausserhalb der Grenzen"
        LDIM[n] = (TW_, TH_)
        if L.get("mode", 0) == 1:
            import flycheck
            bad = flycheck.bad_items(m, objs_lvl)
            assert not bad, f"Level {n}: Extras zu nah an der Wand: {bad}"
        LW_, LH_ = TW_ * 16, TH_ * 16
        BGW_T = ((LW_ - 320) // 2 + 320) // 16 + 2
        BGH_T = ((LH_ - GH) // 2 + GH + 15) // 16
        print(f"Level {n}: Vordergrund ...")
        m = m.copy()
        pickpos = {}
        ncrys_ = 0
        if L.get("mode", 0) == 0:                 # 0.97 (soleil0815): Herzen nur dort, wo man sie braucht - nicht
            _hs = sorted([o for o in objs_lvl if o[0] == "heart"], key=lambda o: o[1])   # mehrere auf einem Fleck,
            _keep = []                                                          # keins gleich hinter dem Start
            for o in _hs:
                if (o[1], o[2]) in L.get("heartkeep", ()):   # 1.0: fest gesetzte Belohnung (7-1 Sims im Kuehlwerk)
                    _keep.append(o)
                    continue
                if o[1] < 24:
                    continue
                if any(abs(o[1] - q[1]) < L.get("heartgap", 100) for q in _keep):   # 0.104: hoechstens eins je 100 Spalten
                    # (0.163: in den dichten Abschnitten eins je 60 - mehr Gegner, mehr Herzen)
                    continue
                _keep.append(o)
            _drop = [o for o in _hs if o not in _keep]
            objs_lvl = [o for o in objs_lvl if o not in _drop]
            print(f"  Herzen: {len(_keep)} behalten, {len(_drop)} gestrichen")
            # 0.104 (soleil0815: "nicht so viele Extraleben"): hoechstens ein Extraleben je Abschnitt, und nur versteckt
            # (in einem Geheimraum oder hinter einer Geheimwand) - die anderen werden Kristalle
            _ups = [o for o in objs_lvl if o[0] == "oneup"]
            _sec = [(e_[1] - 2, e_[2] + 8) for e_ in L.get("events", []) if e_[0] == "secret"]
            _hid = [o for o in _ups if any(a_ <= o[1] <= b_ for a_, b_ in _sec) or
                    any(m[o[2] - 1, c_] == 23 for c_ in range(max(0, o[1] - 8), min(m.shape[1], o[1] + 9)))]
            _one = [] if _sec else _hid[:1]   # ein Geheimraum gibt schon ein Extraleben (das erste im Abschnitt)
            if not _sec and not _one and _ups:  # kein Versteck im Abschnitt: das Extraleben, das am weitesten abseits liegt
                _sy = [ty for k, tx, ty in objs_lvl if k == "start"][0]
                _one = [max(_ups, key=lambda o: abs(o[2] - _sy))]
            objs_lvl = [o if (o[0] != "oneup" or o in _one) else ("crystal", o[1], o[2]) for o in objs_lvl]
            print(f"  Extraleben: {len(_ups)} -> {len(_one)} (versteckt)")
        _H0_ = haz_map(m, L) if L.get("mode", 0) == 0 else np.zeros(m.shape, bool)
        _tc0_ = trap_cols(L) if L.get("mode", 0) == 0 else set()
        _fl_ = lambda r_, c_: 0 <= r_ < m.shape[0] and 0 <= c_ < m.shape[1] and int(m[r_, c_]) in (1, 4, 5)
        def _below(r_, c_):                    # erster nicht leerer Platz unter (r_, c_)
            while r_ + 1 < m.shape[0] and int(m[r_ + 1, c_]) == 0:
                r_ += 1
            return r_ + 1
        objs2_ = []; _used_ = set((tx_, ty_) for (k_, tx_, ty_) in objs_lvl if k_ in PICKS)
        for (k, tx, ty) in objs_lvl:          # 0.126: Extras nur auf sicherem Boden (nicht in/ueber Stacheln, Lava, Flut)
            if k in PICKS and L.get("mode", 0) == 0 and 0 < ty - 1 < m.shape[0] and 0 <= tx < m.shape[1]:
                rb_ = _below(ty - 1, tx)
                bad_ = unsafe_at(_H0_, _tc0_, tx, ty - 1, min(ty - 1, rb_ - 1)) or \
                       (rb_ < m.shape[0] and _H0_[rb_, tx] and "Schaden darunter")
                if bad_ and k == "crystal":   # 0.164l (soleil0815, Giesserei: "ein Edelstein ausserhalb der Reihe"): Kristalle
                    print(f"  Extra crystal bei Spalte {tx}, Zeile {ty - 1} unsicher ({bad_}) - weggelassen (Reihe bleibt gerade)")
                    continue                   # einzeln umsetzen zerriss ihre Reihe - unsichere fallen weg
                if bad_:
                    best_ = None
                    for d_ in sorted(range(-14, 15), key=abs):
                        c_ = tx + d_
                        if not (2 <= c_ < m.shape[1] - 2):
                            continue
                        for r_ in range(max(2, ty - 6), min(m.shape[0] - 1, ty + 7)):
                            if _fl_(r_ + 1, c_) and int(m[r_, c_]) == 0 and int(m[r_ - 1, c_]) == 0 and (c_, r_ + 1) not in _used_ and \
                               not unsafe_at(_H0_, _tc0_, c_, r_ - 1, r_):
                                best_ = (c_, r_ + 1); break
                        if best_:
                            break
                    if best_:
                        print(f"  Extra {k} bei Spalte {tx}, Zeile {ty - 1} unsicher ({bad_}) -> Spalte {best_[0]}, Zeile {best_[1] - 1}")
                        tx, ty = best_
                        _used_.add(best_)
                    else:
                        print(f"  Extra {k} bei Spalte {tx}, Zeile {ty - 1} unsicher ({bad_}) - kein sicherer Platz, weggelassen")
                        continue
            objs2_.append((k, tx, ty))
        objs_lvl = objs2_
        for (k, tx, ty) in objs_lvl:          # feste Extras werden Kacheln (kosten keine Blitterzeit)
            if k in PICKS and int(m[ty - 1, tx]) in (1, 4, 5):   # 0.96: steckt in einer Sperr-Spalte - weglassen
                continue
            if k in PICKS:
                m[ty - 1, tx] = 17 + PICKS[k]
                pickpos[PICKS[k]] = (ty - 1, tx)
                if k == "crystal":
                    ncrys_ += 1                  # 0.98: nur wirklich gesetzte zaehlen (fuer "alle Kristalle")
        if L.get("gemworld"):                     # 0.72 (soleil0815): weniger Kisten - je Stapel eine, mindestens 12 Spalten Abstand
            from scipy import ndimage as _nd
            lab_, nlab_ = _nd.label(m == 17)
            keep_, lastx_ = [], -99
            comps_ = []
            for sl_ in _nd.find_objects(lab_):
                ys_, xs_ = sl_
                comps_.append((xs_.start, ys_.stop - 1))         # untere linke Kiste (steht auf dem Boden)
            for (x_, y_) in sorted(comps_):
                if x_ - lastx_ >= 12:
                    keep_.append((x_, y_)); lastx_ = x_
            ncr_ = int((m == 17).sum())
            m[m == 17] = 0
            for (x_, y_) in keep_:
                m[y_, x_] = 17
            print(f"  Kisten: {ncr_} -> {len(keep_)}", [x_ for x_, y_ in keep_])
        if L.get("mode", 0) == 0:                 # 0.126: Kisten nicht neben Stacheln/Lava/Flut (wer sie aufbricht, steht darin)
            for (r_, c_) in zip(*np.where(m == 17)):
                w_ = unsafe_at(_H0_, _tc0_, int(c_), int(r_), int(r_))
                if w_:
                    m[r_, c_] = 0
                    print(f"  Kiste bei Spalte {c_}, Zeile {r_} unsicher ({w_}) - entfernt")
        tiles2.THEME = L.get("theme", "bio")
        tiles2.CRACKTECH = L.get("gw") in ("reactor", "core")     # 0.149: rissige Technikwand sichtbar
        tiles2.BOULDER = L.get("boulder", False)
        tiles2.GEMWORLD = L.get("gemworld", False)
        import gemworld as _gw1, gemfoundry as _gw2, gemlab as _gw3, gemsky as _gw4
        import gemtal2 as _gw5, gemspire as _gw6, gemcore as _gw7, gemreactor as _gw8
        tiles2.GW = {"foundry": _gw2, "lab": _gw3, "sky": _gw4, "tal": _gw5, "spire": _gw6, "core": _gw7, "reactor": _gw8}.get(L.get("gw"), _gw1)    # 0.99: Labor aus soleil0815s Gemini-Blaettern
        _gw5.WRECK = None
        if L.get("tal") == 1:                     # 0.125: Wrack um die Kugel-Kapsel (6 x 4 Kacheln, Kapsel vorn)
            _cb_ = [g_ for g_ in L.get("gates", []) if g_[0] == "caps" and g_[3] == 2]
            if _cb_:
                _gw5.WRECK = (_cb_[0][1] - 4, _cb_[0][2])
        if L.get("gemworld") and L.get("gw") != "sky" and L.get("part") in ("A", "B"):
            # 0.116: Huelle (Fels/Stahl, Kanten) aus soleil0815s grossem Umgebungsbild je Abschnitt - umgerechnet mit der
            # Palette, die im Spiel angezeigt wird (Levelfarben + vivid)
            import gemhuelle, sprites2 as _sp2
            _fp = [tuple(c) for c in _sp2.FGPAL]
            for k__, c__ in L["fgpal"].items():
                _fp[k__ - 1] = c__
            _key = (L.get("gw") or "cave", L["part"])
            if _key == ("cave", "A"):                  # 0.118: 1-1 - Farben aus soleil0815s Umgebungsbild (statt vivid); 1-2 nicht (Rost der Stege wurde grau);
                _fp = gemhuelle.tune_palette(_key, _fp)  # Giesserei/Labor nicht (Kisten, Stege, Gegner wurden grau)
                L["_fpal"] = _fp
            elif VIVID:
                _fp = vivid(_fp, 1.45, 1.18, 0.02)
            tiles2.GW = gemhuelle.Huelle(tiles2.GW, _key, _fp)
        BGPER = 24 if L.get("gemworld") else 40       # 0.123: 24 statt 30 Spalten - kaum noch zusammengelegte (klotzige) Hintergrundkacheln
        tiles2.CAVEBIO = L.get("cavebio", False)       # 0.60: Hoehlenfels als NEXUS-Gewebe (Sky Raid: Biomech-Nest)
        hangf_, pipes_ = [], []
        if L["mode"] == 0 and nb == 3:
            # 0.86 (soleil0815: Feuer "endet im Leeren"): in der Giesserei haengen die Brenner an einem Rohr von
            # Decke oder Laufsteg und schiessen die Flamme genau bis auf den Boden darunter. Rohrlaenge in Bit 10-13.
            last_ = 12
            sol_ = lambda r, c: m[r, c] in (1, 3, 4, 5, 17)
            hang_ = lambda r, c: m[r, c] in (1, 2, 3, 4, 5, 17)
            for tx_ in range(14, TW_ - 44):
                if tx_ - last_ < 14:
                    continue
                for ty_ in range(1, TH_ - 6):
                    if not all(hang_(ty_, c) for c in (tx_, tx_ + 1)):
                        continue
                    g_ = 0
                    while ty_ + g_ + 1 < TH_ and all(m[ty_ + g_ + 1, c] == 0 for c in (tx_ - 1, tx_, tx_ + 1, tx_ + 2)):
                        g_ += 1
                    fl_ = ty_ + g_ + 1
                    if 4 <= g_ <= 9 and fl_ < TH_ and all(sol_(fl_, c) for c in (tx_ - 1, tx_, tx_ + 1, tx_ + 2)):
                        hangf_.append((tx_ * 16, ((fl_ - 4) * 16) | 0xc000 | ((g_ - 4) << 10)))
                        pipes_.append((tx_, ty_ + 1, fl_ - 4))
                        last_ = tx_
                        break
        for tx_, y0_, y1_ in pipes_:
            m[y0_:y1_, tx_] = 25                  # 0.98b: Rohr = feste Wand (soleil0815: nicht drueber springen)
        if L["mode"] == 0:                            # 0.104 (soleil0815: "nichts darf reingeklebt aussehen")
            for gt in L.get("gates", []):
                if gt[0] in ("memb", "laser"):        # Fassung oben/unten auch fuer fest gesetzte Sperren
                    c_, t_, n_ = gt[1], gt[2], gt[3]
                    for cc_ in range(c_ - 1, c_ + 2):
                        for r_ in (t_ - 1, t_ + n_):
                            if 0 <= r_ < m.shape[0] and m[r_, cc_] in (1, 5):
                                m[r_, cc_] = 4
            if os.environ.get("DUMPM"):
                c0_, r0_ = map(int, os.environ["DUMPM"].split(","))
                ch_ = lambda v: "#" if v in (1, 5, 23, 25) else ("M" if v == 4 else ("-" if v == 2 else ("." if v == 0 else ("^" if v == 6 else ("~" if v in (27, 28) else "0123456789abcdefghijklmnopqrstuvwxyz"[int(v) % 36])))))
                print("DUMP", n, "\n" + "\n".join(f"{r:2d} " + "".join(ch_(int(m[r, c])) for c in range(max(0, c0_ - 35), min(m.shape[1], c0_ + 36))) for r in range(max(0, r0_ - 22), min(m.shape[0], r0_ + 14))))
            m = wall_check(n, m, L, objs_lvl)
            m = fit_check(n, m, L, [])
        # 0.108: die Hebel-Aufgaben (Felsdecke, Lohn, Extraleben) veraendern die Karte - deshalb VOR dem Kachelbau
        # (vorher lief das erst nach dem Schreiben von fgmap.bin: Lohn unter der Flamme kam nie im Spiel an)
        LEVDECO_ = []
        if L["mode"] == 0 and nb == 3 and hangf_:     # 0.98b (soleil0815): Hebel vor den Brennern - stoppt die Flammen
            grp_, cur_ = [], []                          # einer Gruppe ein paar Sekunden, dann schnell durch
            for fx_, fy_ in sorted(hangf_):
                if cur_ and fx_ - cur_[-1][0] > 24 * 16:
                    grp_.append(cur_); cur_ = []
                cur_.append((fx_, fy_))
            if cur_:
                grp_.append(cur_)
            # 0.104 (soleil0815: "am ersten Hebel kann ich vorbeigehen - der hat keinen Sinn"): der erste Hebel des
            # Abschnitts sitzt an einem Brenner, an dem man zur ersten Kapsel NICHT vorbeikommt (Brenner = Wand).
            # Gibt es keinen solchen, faellt der erste Hebel weg - keine Hebel ohne Aufgabe.
            caps_ = [g_ for g_ in L.get("gates", []) if g_[0] == "caps"]
            if caps_:
                import doors as _dd2, gates as _gq2
                cx_, cy_ = caps_[0][1], caps_[0][2]
                st2_ = [(tx, ty) for k, tx, ty in objs_lvl if k == "start"][0]
                mo_ = _gq2.apply(m, L.get("_gl", []), reach=True)
                for g__ in L.get("gates", []):
                    if g__[0] in ("memb", "laser", "kdoor"):
                        for c__ in range(g__[1] - 1, g__[1] + 3):
                            if 0 <= c__ < mo_.shape[1]:
                                sl__ = mo_[g__[2]:g__[2] + g__[3], c__]
                                sl__[sl__ == 4] = 0
                at_caps_ = lambda mm_: any(abs(k_[0] - cx_) <= 1 and abs(k_[1] - cy_) <= 1
                                           for k_ in _dd2._dist(mm_, st2_, cx_)[0])
                must_ = None
                if at_caps_(mo_):
                    for fx_, fy_ in sorted(hangf_):
                        if fx_ // 16 >= cx_:
                            break
                        mb_ = mo_.copy()
                        fl2_ = (fy_ & 0x3ff) // 16 + 4
                        mb_[:fl2_, fx_ // 16] = np.where(mb_[:fl2_, fx_ // 16] == 0, 1, mb_[:fl2_, fx_ // 16])
                        if not at_caps_(mb_):
                            must_ = (fx_, fy_)
                            break
                if must_:
                    grp_ = [[must_]] + [[f_ for f_ in g_ if f_ != must_] for g_ in grp_ if [f_ for f_ in g_ if f_ != must_]]
                    print(f"  Erster Hebel: Pflicht-Brenner bei x={must_[0]} vor der Kapsel (Spalte {cx_})")
                else:
                    grp_ = [g_ for g_ in grp_ if g_[0][0] // 16 >= cx_] if any(g_[0][0] // 16 < cx_ for g_ in grp_) else grp_
                    print(f"  Erster Hebel: kein Brenner sperrt den Weg zur Kapsel - Hebel davor entfallen")
            # 0.106 (soleil0815: "die Hebel in der Giesserei haben keinen Sinn"): jeder Hebel hat genau eine Aufgabe -
            # WEG: die Brennergruppe sperrt den Weg zum Ausgang (Flamme = Wand), ohne Hebel kommt man nicht weiter;
            # LOHN: sonst liegt der Lohn sichtbar UNTER der Flamme (Kristall + Herz/Waffenkraft), nur mit Hebel sicher.
            # Geht beides nicht (kein Platz fuer den Hebel), entfaellt der Hebel und der Brenner pulsiert wie die anderen.
            import doors as _dd3, gates as _gq3
            st3_ = [(tx, ty) for k, tx, ty in objs_lvl if k == "start"][0]
            goal3_ = [tx for k, tx, ty in objs_lvl if k == "boss"][-1] - 6
            mo3_ = _gq3.apply(m, L.get("_gl", []), reach=True)
            for g__ in L.get("gates", []):
                if g__[0] in ("memb", "laser", "kdoor"):
                    for c__ in range(g__[1] - 1, g__[1] + 3):
                        if 0 <= c__ < mo3_.shape[1]:
                            sl__ = mo3_[g__[2]:g__[2] + g__[3], c__]
                            sl__[sl__ == 4] = 0
            free3_ = _dd3._dist(mo3_, st3_, goal3_)[1]

            # 0.109 (soleil0815: "ueber den Strahl springen und den Hebel ignorieren", "Hebel nur durch die Schmelze
            # erreichbar"): (1) ob die Flamme sperrt, wird grosszuegig geprueft - Doppel- und Supersprung, Dash
            # (9 Kacheln hoch, 8 weit); (2) der Hebel muss vom Start aus gefahrlos erreichbar sein (kein Schritt
            # in Saeure/Schmelze, normale Spruenge).
            def _dist_opt(mm_, gx_):
                import reach as _rch
                o_ = (_rch.JUMP_UP, _rch.JUMP_X)
                _rch.JUMP_UP, _rch.JUMP_X = 9, 8
                try:
                    return _dd3._dist(mm_, st3_, gx_)
                finally:
                    _rch.JUMP_UP, _rch.JUMP_X = o_
            pool_nodes_ = {(c_, cy_ + 2) for c0_, cy_ in L.get("_pools", []) for c_ in range(c0_, c0_ + 3)}

            def _safe_reach(mm_):
                import reach as _rch
                _rch.analyse(_dd3._norm(mm_), st3_, goal3_)
                ed_, s0_ = _rch.analyse.edges, _rch.analyse.s0
                seen_ = {s0_}; q_ = [s0_]
                while q_:
                    c_ = q_.pop()
                    for nb_ in ed_.get(c_, []):
                        if nb_ not in seen_ and nb_ not in pool_nodes_:
                            seen_.add(nb_); q_.append(nb_)
                return seen_
            nlev_ = 0
            levx_ = set()
            LEVJOB_ = []
            for gr_ in grp_:
                fx_, fy_ = gr_[0]
                tx_, fl_ = fx_ // 16, (fy_ & 0x3ff) // 16 + 4
                spot_ = None
                for c_ in range(tx_ - 6, tx_ - 14, -1):
                    if c_ < 2:
                        break
                    if all(m[fl_, cc] in (1, 3, 4, 5) for cc in (c_, c_ + 1)) and \
                            all(m[r_, cc] == 0 for r_ in (fl_ - 1, fl_ - 2) for cc in (c_, c_ + 1)):
                        spot_ = c_
                        break
                if spot_ is None:
                    print(f"  Hebel fuer Brenner ab x={fx_}: kein Platz - entfaellt (Brenner pulsiert)")
                    continue
                mb3_ = mo3_.copy()
                for f__ in gr_:
                    # 0.107 (soleil0815: "Hebel, die man umgehen kann"): Wand ist nur Flamme + Rohr bis zur Decke, an der
                    # der Brenner haengt - nicht die ganze Spalte. Kommt man darueber hinweg, ist es kein "Weg"-Hebel.
                    t__, l__ = f__[0] // 16, (f__[1] & 0x3ff) // 16 + 4
                    top__ = l__ - 5
                    while top__ > 0 and m[top__ - 1, t__] == 0:
                        top__ -= 1
                    for cc in (t__, t__ + 1):
                        sl3_ = mb3_[top__:l__, cc]
                        sl3_[sl3_ == 0] = 1
                safe_ = _safe_reach(mo3_)
                if not any((c_, fl_) in safe_ for c_ in range(spot_ - 1, spot_ + 3)):
                    print(f"  Hebel bei Spalte {spot_} fuer Brenner ab x={fx_}: nicht gefahrlos erreichbar - entfaellt")
                    continue
                job_ = "Weg" if (free3_ and not _dist_opt(mb3_, goal3_)[1]) else None
                got_ = []
                if job_ is None and nlev_ == 0 and free3_:
                    # 0.108 (soleil0815: "der erste Hebel ist kein Hindernis, man kommt ohne Probleme drueber"): der
                    # Laufsteg, an dem der Brenner haengt, wird zu einer Felsdecke (2 dick) bis zur naechsten Wand rechts -
                    # die Halle dahinter (mit dem zweiten Hebel und dem Extraleben) erreicht man nur unter der Flamme durch.
                    mp_ = m.copy()
                    t__, l__ = tx_, fl_
                    th_ = l__ - 5
                    while th_ > 0 and m[th_, t__] == 25:
                        th_ -= 1
                    solid_ = lambda r_, c_: mp_[r_, c_] in (1, 3, 4, 5, 25)
                    c_ = t__ + 2                   # der Laufsteg selbst (Sprungleiter) bleibt, rechts davon Fels
                    while c_ < min(m.shape[1], t__ + 44) and not solid_(th_, c_):
                        if mp_[th_, c_] in (0, 2):
                            mp_[th_, c_] = 1
                        c_ += 1
                    mop_ = _gq3.apply(mp_, L.get("_gl", []), reach=True)
                    for g__ in L.get("gates", []):
                        if g__[0] in ("memb", "laser", "kdoor"):
                            for c__ in range(g__[1] - 1, g__[1] + 3):
                                if 0 <= c__ < mop_.shape[1]:
                                    sl__ = mop_[g__[2]:g__[2] + g__[3], c__]
                                    sl__[sl__ == 4] = 0
                    mbp_ = mop_.copy()
                    for cc in (t__, t__ + 1):
                        sl3_ = mbp_[th_:l__, cc]
                        sl3_[sl3_ == 0] = 1
                    dy_ = _dd3._dist(mop_, st3_, goal3_)
                    dn_ = _dist_opt(mbp_, goal3_)
                    inn_ = _dd3._near(dy_[0], t__ + 3, t__ + 8, l__ - 1) is not None and _dd3._near(dn_[0], t__ + 3, t__ + 8, l__ - 1) is None
                    nxt_ = [g_ for g_ in grp_ if g_[0][0] > fx_ and g_[0][0] // 16 <= c_]
                    if c_ < min(m.shape[1], t__ + 44) and dy_[1] and dn_[1] and inn_ and nxt_:
                        m[:] = mp_
                        mo3_ = mop_
                        job_ = "Zugang"
                        print(f"  Hebel-Brenner x={fx_}: Felsdecke Zeile {th_}, Spalte {t__ + 2}-{c_ - 1} - "
                              f"Halle mit Brenner x={nxt_[0][0][0]} nur unter der Flamme erreichbar")
                    else:
                        print(f"  Hebel-Brenner x={fx_}: Felsdecke passt nicht (Ende {c_}, frei {dy_[1]}/{dn_[1]}, innen {inn_}, {len(nxt_)})")
                if job_ is None:
                    # 0.108 (soleil0815: "hinter der Tuer ein Extraleben"): liegt hinter der Flamme eine abgeschlossene
                    # Nische (ohne Hebel unerreichbar), kommt dort sichtbar ein Extraleben (mit Kristall) hin
                    d_no_ = _dist_opt(mb3_, goal3_)[0]
                    d_yes_ = _dd3._dist(mo3_, st3_, goal3_)[0]
                    behind_ = lambda c_, r_: _dd3._near(d_yes_, c_, c_, r_) is not None and _dd3._near(d_no_, c_, c_, r_) is None
                    for c_ in range(tx_ + 3, tx_ + 10):
                        if c_ + 1 < m.shape[1] and all(m[fl_, cc] in (1, 3, 4, 5) and m[fl_ - 1, cc] == 0 and
                                                       behind_(cc, fl_ - 1) for cc in (c_, c_ + 1)):
                            m[fl_ - 1, c_] = 18
                            m[fl_ - 1, c_ + 1] = 20
                            got_ = [(c_, fl_ - 1), (c_ + 1, fl_ - 1)]
                            job_ = "Extraleben"
                            break
                if job_ is None:
                    for f__ in gr_:                      # Lohn unter die Flamme legen
                        t__, l__ = f__[0] // 16, (f__[1] & 0x3ff) // 16 + 4
                        cells_ = [cc for cc in (t__, t__ + 1) if m[l__, cc] in (1, 3, 4, 5) and m[l__ - 1, cc] == 0]
                        if len(cells_) == 2:
                            m[l__ - 1, cells_[0]] = 18
                            m[l__ - 1, cells_[1]] = 19 if nlev_ % 2 == 0 else 21
                            ncrys_ += 1
                            got_ = [(cells_[0], l__ - 1), (cells_[1], l__ - 1)]
                            job_ = "Lohn"
                            break
                if job_ is None:
                    print(f"  Hebel fuer Brenner ab x={fx_}: weder Weg noch Lohn moeglich - entfaellt")
                    continue
                LEVDECO_.append((8, spot_ * 16, fl_ * 16 - 32, gr_[0][0] - 16, gr_[-1][0] + 16))
                for x__ in range(max(0, spot_ - 5), min(m.shape[1], spot_ + 6)):   # 0.125: keine Lava vor dem Hebel
                    for r__ in range(max(0, fl_ - 3), min(m.shape[0], fl_ + 2)):
                        if int(m[r__, x__]) == 6:
                            m[r__, x__] = _solid_code(m, r__ + 1, x__) or 0
                            print(f"  Hebel Spalte {spot_}: Lava bei {x__}/{r__} zu Boden")
                levx_.update(f__[0] for f__ in gr_)
                nlev_ += 1
                LEVJOB_.append((spot_, job_))
                print(f"  Hebel bei Spalte {spot_}, Boden {fl_} fuer Brenner ab x={gr_[0][0]}: Aufgabe {job_}" + (f", Lohn {got_}" if got_ else ""))
            assert all(j_ in ("Weg", "Lohn", "Extraleben", "Zugang") for _s, j_ in LEVJOB_), "Hebel ohne Aufgabe"
            LEVX_ = levx_                                # 0.100: Brenner mit Hebel brennen dauerhaft (unten)
            print(f"  Hebel: {nlev_} fuer {len(grp_)} Brenner-Gruppen, {len(levx_)} Brenner dauerhaft an")
        PZC_ = {}                                     # 0.126: Raetselzelle (Zeile, Spalte) -> Kachel-Name im Anfangszustand
        for p_ in L.get("_puz", []):
            k_, c_, r_, g_, a_, b_ = p_
            if k_ == "gate":
                for rr in range(r_, r_ + b_):
                    for cc in range(c_, c_ + a_):
                        PZC_[(rr, cc)] = ("GATE_T" if rr == r_ else "GATE_") + ("L" if (cc - c_) % 2 == 0 else "R")
            elif k_ == "node":
                PZC_[(r_, c_)] = "NODE0_T"; PZC_[(r_ + 1, c_)] = "NODE0_B"
            elif k_ == "block":
                PZC_[(r_, c_)] = "BLOCK"
            elif k_ == "rune":
                PZC_[(r_, c_)] = "RUNE0_0"            # 0.128: leerer Sockel ohne Zeichen
            elif k_ == "hint":
                PZC_[(r_, c_)] = f"HINT_{b_}"
            elif k_ == "plate":
                PZC_[(r_, c_)] = "PLATE_UP"
            elif k_ == "mirror":
                PZC_[(r_, c_)] = "MIRROR_B" if a_ else "MIRROR_A"
            elif k_ in ("lever", "reset"):
                PZC_[(r_, c_)] = "LEVER0"
            elif k_ == "emit":
                PZC_[(r_, c_)] = "EMIT0" if b_ else "EMIT"
            elif k_ == "stone":
                PZC_[(r_, c_)] = f"STONE_{a_}"
            elif k_ == "fake":
                for rr in range(r_, r_ + b_):
                    for cc in range(c_, c_ + a_):
                        PZC_[(rr, cc)] = "FAKE"
            elif k_ == "lock":
                PZC_[(r_, c_)] = "LOCK0"
            elif k_ == "water":
                for rr in range(r_, r_ + b_):
                    for cc in range(c_, c_ + a_):
                        PZC_[(rr, cc)] = "WATER"
            elif k_ == "rise":
                for rr in range(r_ - a_ + 1, r_ + 1):
                    if m[rr, c_] != 0:
                        print(f"  FEHLER: Saeule Spalte {c_} Zeile {rr} nicht frei"); raise SystemExit(1)
        if PZC_:
            for (rr, cc), nm_ in PZC_.items():
                m[rr, cc] = 1 if (nm_.startswith("PLATE") or nm_ in ("EMIT", "EMIT0", "LOCK0") or nm_.startswith("HINT")) else 0
            import gemtal2 as _gt2
            _gt2.DECO_OFF = set((cc, rr) for (rr, cc) in PZC_) | set((p_[1], p_[2] - k__) for p_ in L["_puz"] if p_[0] == "rise" for k__ in range(p_[4]))
            # 0.128 (soleil0815: "der Block bleibt an der Laterne haengen"): im ganzen Raum eines Rueckstell-Hebels (dort
            # werden Bloecke geschoben) keine Deko - eine Fackel ist fuer den Block eine besetzte Kachel
            for p_ in L["_puz"]:
                if p_[0] == "reset":
                    _gt2.DECO_OFF |= set((cc, rr) for cc in range(p_[4], p_[5] + 1) for rr in range(p_[2] - 16, p_[2] + 1))
            if isinstance(L.get("crate"), tuple):     # 0.129 (soleil0815: "die Kiste steht direkt auf der Laterne"): rund um
                cx__, gy__ = L["crate"]                   # die Waffenkiste keine Deko
                _gt2.DECO_OFF |= set((cc, rr) for cc in range(cx__ - 2, cx__ + 4) for rr in range(gy__ - 4, gy__ + 1))
            print(f"  Raetsel: {len(L['_puz'])} Teile, {len(PZC_)} Zellen")
        m_fg = m.copy()                               # 0.99: Membranspalten als unsichtbare feste Kacheln zeichnen
        for (rr, cc), nm_ in PZC_.items():            # 0.127: Scheinwand - Nachbarn zeichnen sie wie Fels (kein verraeterischer Rand)
            if nm_ == "FAKE":
                m_fg[rr, cc] = 1
        for gt in L.get("gates", []):
            if gt[0] in ("memb", "kdoor"):            # 0.99: auch die Labortuer (Bob davor)
                for r_ in range(gt[2], gt[2] + gt[3]):
                    if m_fg[r_, gt[1]] == 4:
                        m_fg[r_, gt[1]] = 26
        tiles2.FLUIDSHEET = {4: "wasser.jpg", 3: "schmelze_becken.jpg"}.get(nb, "saeure_becken.jpg")   # 0.135: neue Becken-Blaetter (Saeure, Schmelze)     # 0.102: Labor Wasser, sonst Saeure-Form
        ftiles, fmap, fflags = tiles2.build_fg(m_fg)
        PIDX_ = {}
        if L.get("puz"):
            import gemtal2 as _gt2
            ftiles = list(ftiles); fflags = list(fflags)
            _ptm_ = __import__(L.get("puzmod", "gemtal2"))     # 0.132: Raetselteile im Stil des Abschnitts
            if hasattr(_ptm_, "THEME"):                         # 0.139: 7-2 hat andere Lichtfarben (Lampen tuerkis)
                _ptm_.THEME = "core" if L.get("boss") == 6 else "reactor"
            _pfl_ = _ptm_._flags() if hasattr(_ptm_, "_flags") else _gt2.P_FLAGS   # 0.139: Torkoepfe mit Lampen fest
            for nm_ in _gt2.P_IDS:
                ix_ = _ptm_.puzzle_tiles()[nm_]
                mk_ = ix_ > 0
                c_ = np.zeros((16, 16, 3)); c_[mk_] = tiles2.PAL[ix_[mk_] - 1]
                PIDX_[nm_] = len(ftiles); ftiles.append((c_, mk_)); fflags.append(_pfl_.get(nm_, 0))
            for (rr, cc), nm_ in PZC_.items():
                fmap[rr, cc] = PIDX_[nm_]
            if hasattr(_ptm_, "rim_tiles"):            # 0.139 (soleil0815: "Saeure ohne Umrandung"): Beckenrand
                RT_ = _ptm_.rim_tiles(); RIDX_ = {}; nrim_ = 0
                for p_ in L.get("_puz", []):
                    if p_[0] != "water":
                        continue
                    _, c_, r_, g_, a_, b_ = p_
                    cells_ = [((rr, c_ - 1), "RIM_L") for rr in range(r_, r_ + b_)] + \
                             [((rr, c_ + a_), "RIM_R") for rr in range(r_, r_ + b_)] + \
                             [((r_ + b_, cc), "RIM_B") for cc in range(c_, c_ + a_)] + \
                             [((r_ + b_, c_ - 1), "RIM_BL"), ((r_ + b_, c_ + a_), "RIM_BR")]
                    for (rr, cc), nm_ in cells_:
                        if not (0 <= rr < m.shape[0] and 0 <= cc < m.shape[1]) or (rr, cc) in PZC_ or m[rr, cc] == 0:
                            continue
                        if nm_ not in RIDX_:
                            ix_ = RT_[nm_]; mk_ = ix_ > 0
                            c2_ = np.zeros((16, 16, 3)); c2_[mk_] = tiles2.PAL[ix_[mk_] - 1]
                            RIDX_[nm_] = len(ftiles); ftiles.append((c2_, mk_)); fflags.append(1)
                        fmap[rr, cc] = RIDX_[nm_]; nrim_ += 1
                print(f"  Beckenrand: {nrim_} Kacheln")
        fbytes = []; remap = []; seen = {}; fflags2 = []
        for i, (c, mk) in enumerate(ftiles):
            tb = tile_bytes(mapc(c, mk))
            k = (tb, fflags[i])
            if k not in seen:
                seen[k] = len(fbytes); fbytes.append(tb); fflags2.append(fflags[i])
            remap.append(seen[k])
        # 0.118 (soleil0815: "Baukasten" - mehr verschiedene Kacheln): bis 4 Banken zu 256, Zusatzkacheln liegen hinter der
        # Deko in musbufA (nur Lauf-Level) und hinter dem Boss in bossbuf (ohne Boss: der ganze Puffer)
        _bl_ = len(BOSSBLOBS[L.get("boss", L["mode"])]) if not L.get("noboss") else 0
        _bbuf_ = (max(len(b_) for b_ in BOSSBLOBS) + 15) & ~15
        CAPA_ = (163840 - ATMOEND) // 128 if L["mode"] == 0 else 0   # 0.120: hinter Deko UND Geraeuschen
        CAPB_ = (_bbuf_ - ((_bl_ + 15) & ~15)) // 128
        TCAP_ = min(1024, 256 + CAPA_ + CAPB_)
        if len(fbytes) > TCAP_ and L.get("gemworld"):
            # 0.75: fast gleiche Kacheln zusammenlegen (Fuellungs-Phasen, die sich nur in wenigen Pixeln unterscheiden)
            # 0.100 (soleil0815: "graue Kleckerreste auf dem braunen Fels"): Kacheln, bei denen an derselben Stelle
            # grau gegen braun stuende, werden nie zusammengelegt
            pal_ = np.vstack([[0, 0, 0], base_pal]).astype(float)
            for k__, v__ in (__import__("gemsky").FGPAL_SKY if L.get("gw") == "sky" else (L.get("fgpal") or {})).items():
                pal_[k__] = v__
            if L.get("_fpal"):
                pal_[1:16] = np.array(L["_fpal"], float)
            dec_ = np.array([np.array(decode(tb)).ravel() for tb in fbytes])
            rgb_ = pal_[dec_]                                   # n x 256 x 3
            lum__ = rgb_.mean(-1)
            warm_ = ((rgb_[..., 0] - rgb_[..., 2]) > 25) & (lum__ > 40)          # brauner Fels, Rost
            cool_ = ((rgb_[..., 0] - rgb_[..., 2]) < 8) & (lum__ > 60)           # grauer Stein, Stahl
            nT_ = len(fbytes)
            cost_ = np.full((nT_, nT_), np.inf)
            for a_ in range(1, nT_):
                d__ = (dec_[a_ + 1:] != dec_[a_]).astype(float)                # wie bisher: Zahl der Pixel ...
                d__[(dec_[a_ + 1:] == 0) != (dec_[a_] == 0)] = 4                # durchsichtig gegen fest: teurer
                d__[(warm_[a_ + 1:] & cool_[a_]) | (cool_[a_ + 1:] & warm_[a_])] = 1000   # grau auf braun: nie
                c__ = d__.sum(-1)
                ok__ = np.array([fflags2[b_] == fflags2[a_] for b_ in range(a_ + 1, nT_)], dtype=bool)
                c__[~ok__] = np.inf
                cost_[a_, a_ + 1:] = c__
            for i_ in set(remap[v_] for v_ in PIDX_.values()):     # 0.126: Raetselkacheln bleiben, wie sie sind
                cost_[i_, :] = np.inf; cost_[:, i_] = np.inf
            alias_ = list(range(nT_))
            alive_ = [True] * nT_
            uses_ = np.bincount(np.array(remap)[fmap].ravel(), minlength=nT_)
            worst_ = 0
            while sum(alive_) > TCAP_:
                a_, b_ = np.unravel_index(np.argmin(cost_), cost_.shape)
                c_ = cost_[a_, b_]
                if uses_[a_] < uses_[b_]:
                    a_, b_ = b_, a_
                alive_[b_] = False; worst_ = max(worst_, c_)
                cost_[b_, :] = np.inf; cost_[:, b_] = np.inf
                uses_[a_] += uses_[b_]
                for i in range(len(alias_)):
                    if alias_[i] == b_:
                        alias_[i] = a_
            print(f"  fast gleiche Kacheln zusammengelegt: {nT_ - TCAP_}, hoechstens {int(worst_)} Pixel Unterschied")
            assert worst_ < 1000, "graue Pixel wuerden auf braunem Fels landen" 
            keep_ = [i for i in range(len(fbytes)) if alive_[i]]
            newi_ = {o: n_ for n_, o in enumerate(keep_)}
            remap = [newi_[alias_[r]] for r in remap]
            fbytes = [fbytes[i] for i in keep_]; fflags2 = [fflags2[i] for i in keep_]
        fmap = np.array(remap)[fmap]
        # ---- 0.118: Banken - Spaltenbereiche mit je hoechstens 256 Kacheln; Kacheln mit Sonderflags (Kisten, Sperren,
        # Extras, Fluessigkeit, Einwege) bekommen in allen Banken dieselbe Nummer (der Code vergleicht Nummern)
        fmapU = fmap.copy()                            # Kachel-Nr. in fbytes (fuer Vorschau und Speicher)
        G_ = [0] + [i for i in range(1, len(fbytes)) if fflags2[i] not in (0, 1)]
        PZT_ = {}
        if PIDX_:                                      # 0.126: Raetselkacheln haben in allen Banken dieselbe Nummer
            PZT_ = {nm_: int(remap[v_]) for nm_, v_ in PIDX_.items()}
            G_ = G_ + sorted(set(PZT_.values()) - set(G_))
        gpos_ = {t: k for k, t in enumerate(G_)}
        if PZT_:
            import gemtal2 as _gt2
            L["_ptl"] = [gpos_[PZT_[nm_]] for nm_ in _gt2.P_IDS]
            assert max(L["_ptl"]) < 256 and len(G_) < 200, (len(G_),)
            print(f"  Raetselkacheln: Nummern {L['_ptl']}")
        banks_ = []; colbank_ = np.zeros(MAXTW, np.uint8); cur_ = set()
        for c_ in range(fmap.shape[1]):
            colset_ = set(int(v) for v in np.unique(fmap[:, c_])) - set(G_)
            if banks_ and len(G_) + len(cur_ | colset_) <= 256:
                cur_ |= colset_
            else:
                cur_ = set(colset_); banks_.append(cur_)
            colbank_[c_] = len(banks_) - 1
        assert len(banks_) <= 4, f"Level {n}: {len(banks_)} Kachelbanken (hoechstens 4), {len(fbytes)} Kacheln"
        bankmap_ = []                                  # je Bank: Byte -> Kachel-Nr.
        for bset_ in banks_:
            lst_ = G_ + sorted(bset_)
            assert len(lst_) <= 256
            bankmap_.append(lst_)
        inv_ = [{t: k for k, t in enumerate(lst_)} for lst_ in bankmap_]
        fmapB = np.zeros_like(fmap)
        for c_ in range(fmap.shape[1]):
            iv_ = inv_[colbank_[c_]]
            fmapB[:, c_] = [iv_[int(v)] for v in fmap[:, c_]]
        flagsB_ = bytearray(1024)
        for b_, lst_ in enumerate(bankmap_):
            for k_, t_ in enumerate(lst_):
                flagsB_[b_ * 256 + k_] = fflags2[t_]
        if len(banks_) > 1:
            print(f"  Kachelbanken: {len(banks_)} ({len(G_)} gemeinsam), Spalten je Bank "
                  f"{[int((colbank_[:fmap.shape[1]] == b_).sum()) for b_ in range(len(banks_))]}")
        fmap = fmapB
        if len(fbytes) > TCAP_ or os.environ.get("TILESTAT"):
            import collections
            cat_ = collections.Counter()
            seen2_ = set()
            for key_, ix_ in sorted(tiles2.LASTKEYS.items(), key=lambda t: t[1]):
                r_ = remap[ix_]
                if r_ not in seen2_:
                    seen2_.add(r_); cat_[str(key_[0]) if isinstance(key_, tuple) else "x"] += 1
            print("unique:", cat_)
            print("MET", collections.Counter(tuple(bool(x) for x in k[3:7]) for k in tiles2.LASTKEYS if isinstance(k, tuple) and k[0] == "metal"))
            print("EDG", collections.Counter((bool(k[1]),bool(k[2]),bool(k[3])) for k in tiles2.LASTKEYS if isinstance(k, tuple) and k[0] == "edge"))
        assert len(fbytes) <= TCAP_, len(fbytes)
        print(f"  {len(fbytes)} Vordergrund-Kacheln (Platz {TCAP_}); Hintergrund ...")
        if L["bg"] == "space":
            btiles, bmap, bC, bM = tiles2.build_bg_space(BGW_T, BGH_T)
            sky = (tiles2.sky_space() * 255).astype(int)
        else:
            if L["bg"] in ("cave", "sunset", "foundry", "lab", "belt", "sky", "tal", "spire", "core", "reactor"):
                import world
                if L["bg"] == "sky":                       # 0.114: soleil0815s brennende Stadt (gemsky)
                    bC, bM = tiles2.GW.background(640, BGH_T * 16)
                elif L["bg"] == "tal":                       # 0.125: soleil0815s Tal, Himmel frei (Copper-Verlauf)
                    bC, bM = tiles2.GW.background(BGPER * 16, BGH_T * 16)
                elif L["bg"] == "belt":                      # 0.124: soleil0815s Hintergrund (Ringplanet, Asteroidenband)
                    bC, bM = __import__("orebelt").background(640, BGH_T * 16)
                elif L["bg"] in ("cave", "foundry", "lab", "spire", "core", "reactor"):
                    # 0.69/0.83/0.99: soleil0815s Gemini-Hintergruende (Hoehle, Giesserei, Labor), 480 breit (Chip-RAM)
                    if L.get("bgpanel") is not None:     # 0.102: soleil0815s Abschnitts-Hintergruende (Depths, Smelter, Vault)
                        bC = section_bg(L["bgpanel"], BGPER * 16, BGH_T * 16)
                    else:
                        bC = tiles2.GW.background(BGPER * 16, BGH_T * 16)
                    bC = bg_clean(bC)                    # 0.123 (soleil0815: "Hintergruende sauberer, nicht so schmutzig")
                    bM = np.ones(bC.shape[:2], bool)
                else:
                    bC, bM = world.sunset_bg(640, BGH_T * 16)
                bi = ((bC * 15).astype(np.uint8) + 1) * bM[..., None]      # nur als Schluessel zum Zusammenfassen gleicher Kacheln
            else:
                bi = mock.background_game(640, BGH_T * 16)
                bpal_f = np.array(mock.BGP, float) / 255
                bM = bi > 0
                bC = np.zeros(bi.shape + (3,)); bC[bM] = bpal_f[bi[bM] - 1]
            btiles = [(np.zeros((16, 16, 3)), np.zeros((16, 16), bool))]; keys = {}
            BGP_ = bC.shape[1] // 16                    # Periode des Hintergrunds in Kacheln (meist 40, Gemini-Hoehle 30)
            pmap = np.zeros((BGH_T, BGP_), np.int32)
            for ty in range(BGH_T):
                for tx in range(BGP_):
                    c = bC[ty * 16:ty * 16 + 16, tx * 16:tx * 16 + 16]; mk = bM[ty * 16:ty * 16 + 16, tx * 16:tx * 16 + 16]
                    if not mk.any():
                        continue
                    kk = (bi[ty * 16:ty * 16 + 16, tx * 16:tx * 16 + 16].tobytes())
                    if kk not in keys:
                        keys[kk] = len(btiles); btiles.append((c.copy(), mk.copy()))
                    pmap[ty, tx] = keys[kk]
            bmap = np.zeros((BGH_T, BGW_T), np.int32)
            for tx in range(BGW_T):
                bmap[:, tx] = pmap[:, tx % BGP_]
            if L["bg"] in ("cave", "foundry", "lab") and L["mode"] == 0:
                # 0.106 (soleil0815: "der Hintergrund sieht gekachelt aus"): nicht mehr stur alle 480 Pixel dasselbe Bild -
                # der Hintergrund laeuft in Stuecken von 6..18 Spalten, und an passenden Naehten (die Pixelspalten links
                # und rechts der Naht aehneln sich so sehr wie im Bild selbst) springt er an eine andere Stelle des Bildes.
                # Keine neuen Kacheln (Chip-RAM).
                rng_bg = np.random.default_rng(1060 + n)
                g_ = bC.mean(axis=2) * bM
                lc_ = g_[:, 0::16]; rc_ = g_[:, 15::16]                  # linke / rechte Pixelspalte jeder Kachelspalte
                cost_ = np.abs(rc_[:, :, None] - lc_[:, None, :]).mean(axis=0)   # [von, nach]
                nat_ = np.array([cost_[a, (a + 1) % BGP_] for a in range(BGP_)])
                col_, run_, seams_ = 0, int(rng_bg.integers(6, 19)), 0
                for tx in range(BGW_T):
                    bmap[:, tx] = pmap[:, col_]
                    run_ -= 1
                    nxt_ = (col_ + 1) % BGP_
                    if run_ <= 0:
                        lim_ = max(nat_[col_] * 1.5, np.percentile(nat_, 90) * 1.6)
                        cand_ = sorted((cost_[col_, b], b) for b in range(BGP_) if 4 <= (b - nxt_) % BGP_ <= BGP_ - 4)
                        cand_ = [b for c_, b in cand_[:4] if c_ <= lim_]
                        if cand_:
                            nxt_ = int(rng_bg.choice(cand_)); seams_ += 1
                        run_ = int(rng_bg.integers(6, 19))
                    col_ = nxt_
                print(f"  Hintergrund: {seams_} Spruenge statt fester Wiederholung (Periode {BGP_} Spalten)")
            sky = np.array([mock.sky_line(min(255, y)) for y in range(256)])
            if L["bg"] == "cave":
                sky = np.array([(4, 14 + y // 24, 22 + y // 16) for y in range(256)])
            if L["bg"] == "sunset":
                sky = np.array([world.sunset_sky(y) for y in range(256)])
            if L["bg"] == "sky":
                sky = np.array([tiles2.GW.sky_line(y) for y in range(256)])
            if L["bg"] == "foundry":
                sky = np.array([(6 + y // 14, 8 + y // 40, 22 - y // 24) for y in range(256)])   # 0.94: kuehl oben, Glut unten
            if L["bg"] == "lab":
                sky = np.array([(2, 10 + y // 14, 22 + y // 9) for y in range(256)])
            if L["bg"] == "belt":
                sky = np.array([(7, 8, 19)] * 256)       # 0.124: so dunkel wie der Rand von soleil0815s Bild
            if L["bg"] == "tal":
                sky = np.array([tiles2.GW.sky_line(y) for y in range(256)])   # 0.125: Pastellhimmel
            if L["bg"] in ("spire", "core", "reactor"):   # 0.131: Turm / Maschinenherz (0.132 Reaktor)
                sky = np.array([tiles2.GW.sky_line(y) for y in range(256)])
        # Hintergrund dunkler, matter und koerniger als der Vordergrund (wie in den Vorlagen)
        def dim(c, mk, seed):
            g = c.mean(axis=2, keepdims=True)
            c = (c * 0.7 + g * 0.3) * 0.58
            r_ = np.random.default_rng(seed).uniform(0, 1, c.shape[:2])
            c = c * np.where(r_ < 0.12, 0.7, 1.0)[..., None]
            c[~mk] = 0
            return c
        if L["bg"] == "ruins":
            bC = dim(bC, bM, 5)
            btiles = [(dim(c_, m_, 11 + i_), m_) for i_, (c_, m_) in enumerate(btiles)]
            sky = (sky * 0.82).astype(int)
        _, bpal = quantize(bC, bM, 15, L.get("bgfixed"))     # 0.124: Ore Belt - feste Planetenfarben
        bpalarr = np.array(bpal, float)
        # 0.103 (soleil0815: "boese Grafikfehler", schwarze Kaesten im Hintergrund): Kachel 0 bedeutet im Spiel "leer"
        # (draw_bg_column ueberspringt sie) - sie muss die leere Kachel sein, sonst fehlt jede Stelle mit der
        # zufaellig ersten Kachel des Bildes
        bbytes = [bytes(128)]; seen = {bytes(128): 0}; bremap = []
        for (c, mk) in btiles:
            tb = tile_bytes(mapc(c, mk, bpalarr))
            if tb not in seen:
                seen[tb] = len(bbytes); bbytes.append(tb)
            bremap.append(seen[tb])
        bmap = np.array(bremap)[bmap]
        # 0.109 (soleil0815: "Speicher entruempeln, Start aus der Workbench"): der Puffer fuer Hintergrundkacheln ist so
        # gross wie der reichste Hintergrund. Fast gleiche, selten benutzte Kacheln werden zusammengelegt, bis
        # hoechstens BGCAP uebrig sind - nur wenn sie sich kaum unterscheiden (Leer-Pixel zaehlen vierfach).
        if len(bbytes) > BGCAP:
            dec_ = np.array([decode(b_).ravel() for b_ in bbytes])
            pl_ = np.vstack([[0, 0, 0], bpalarr])
            use_ = np.bincount(bmap.ravel(), minlength=len(bbytes))
            alive_ = np.ones(len(bbytes), bool); alive_[0] = True
            tgt_ = np.arange(len(bbytes)); worst_ = 0
            for c_ in np.argsort(use_, kind="stable"):
                if alive_.sum() <= BGCAP:
                    break
                if c_ == 0 or not alive_[c_]:
                    continue
                cand_ = np.where(alive_)[0]; cand_ = cand_[(cand_ != c_) & (cand_ != 0)]
                a_, b_ = dec_[c_][None], dec_[cand_]
                hole_ = ((a_ == 0) != (b_ == 0)).sum(1)
                col_ = np.sqrt(((pl_[a_] - pl_[b_]) ** 2).sum(-1)).sum(1) / 255
                cost_ = col_ + hole_ * 4
                k_ = int(np.argmin(cost_))
                if cost_[k_] > BGMAXD:
                    continue
                worst_ = max(worst_, float(cost_[k_]))
                alive_[c_] = False; tgt_[c_] = cand_[k_]
            for i_ in range(len(tgt_)):                  # Ketten aufloesen
                while not alive_[tgt_[i_]]:
                    tgt_[i_] = tgt_[tgt_[i_]]
            keep_ = np.where(alive_)[0]
            new_ = -np.ones(len(bbytes), int); new_[keep_] = np.arange(len(keep_))
            bmap = new_[tgt_][bmap]
            print(f"  Hintergrund: {len(bbytes)} -> {len(keep_)} Kacheln (fast gleiche zusammengelegt, groesste Abweichung {worst_:.1f})")
            bbytes = [bbytes[i_] for i_ in keep_]
        print(f"  {len(bbytes)} Hintergrund-Kacheln")
        maxbg = max(maxbg, len(bbytes))
        fpal = [tuple(c) for c in sprites2.FGPAL]
        for k, c in (__import__("gemsky").FGPAL_SKY if L.get("gw") == "sky" else L["fgpal"]).items():   # 0.115: Sky Raid - Farben aus soleil0815s Blaettern
            fpal[k - 1] = c
        if L.get("_fpal"):                                   # 0.118: Lauf-Abschnitt - Farben aus soleil0815s Umgebungsbild
            fpal = list(L["_fpal"])
        pal = [(0, 0, 0)] * 256
        bpal_out = bpal
        hp_out = hpal_fly if L["mode"] == 1 else hpal
        hud_out = hudpal
        if VIVID:                                        # 0.82: kraeftigere Farben
            if L.get("gemworld"):                        # Level-Grafik: erst Level 1 (andere Level, wenn ihre Gemini-Grafik kommt)
                fpal = vivid(fpal, 1.45, 1.18, 0.02) if (L.get("gw") != "sky" and not L.get("_fpal")) else fpal   # 0.115: Sky Raid - Farben stammen aus soleil0815s Blaettern, nicht verfaelschen
                if L.get("gw") != "sky":                 # 0.114: Stadt-Hintergrund muss zum Copper-Himmel passen
                    bpal_out = vivid(bpal, 1.55, 1.08, 0.05)
            hp_out = vivid(hp_out, 1.4, 1.14, 0.02)      # Held und HUD in allen Leveln
            hud_out = vivid(hudpal, 1.3, 1.1)
        for i, c in enumerate(fpal):
            pal[1 + i] = c
        for i, c in enumerate(bpal_out):
            pal[17 + i] = c
        for i, c in enumerate(hp_out):
            pal[33 + i] = c
        for i, c in enumerate(hud_out):
            pal[64 + i] = c

        def ground_row(tx, ty):
            for r in range(max(ty, 0), TH_):
                if m[r, tx] in (1, 2, 3, 4, 5, 17):
                    return r
            return ty
        spawns = []; picks = []; start = (3, 20); boss = (230, 24)
        expl_ = {}                                      # 0.121: ausdrueckliche Formationen (Fluglevel): Index -> Name
        for (k, tx, ty) in objs_lvl:
            if "@" in k:                                # "dart@v1": Art und Formationsname
                k, gn_ = k.split("@")
                expl_[len(spawns)] = gn_
            if k in ("beetle", "goblin", "turret", "hopper"):
                g = ground_row(tx, ty)
                h = 32 if k == "goblin" else 24
                spawns.append((TYPES[k], tx * 16, g * 16 - h))
            elif k in ("drone", "swarm", "dart", "rock", "wave"):
                spawns.append((TYPES[k], tx * 16, ty * 16 - 24))
            elif k in PICKS:
                pass
            elif k == "start":
                start = (tx, ty if L["mode"] else ground_row(tx, ty))
            elif k == "boss":
                boss = (tx, ground_row(tx, ty))
        if L.get("mode", 0) == 0:
            # 0.111 (soleil0815: "direkt vor so einer Muendung, wenn man nach unten muss, steht ein Gegner"): wer durch
            # ein Loch im Boden (Schacht, hoechstens 5 breit, beidseitig fest) mindestens 5 Kacheln tief faellt, landet
            # auf freiem Boden - Bodengegner im Umkreis von 4 Spalten um die Landestelle fallen weg.
            import reach as _rs, doors as _ds, gates as _gs
            mrr_ = _ds._norm(_gs.apply(m, L.get("_gl", []), reach=True))
            _rs.analyse(mrr_, (start[0], start[1]), boss[0] - 8)
            solid_s = lambda r, c: 0 <= r < TH_ and 0 <= c < TW_ and mrr_[r, c] in (1, 3)
            lands_ = set()
            for (x0, y0), nbs in _rs.analyse.edges.items():
                for (x1, y1) in nbs:
                    if y1 - y0 < 5:
                        continue
                    a_ = x1
                    while a_ - 1 >= 0 and not solid_s(y0, a_ - 1):
                        a_ -= 1
                    b_ = x1
                    while b_ + 1 < TW_ and not solid_s(y0, b_ + 1):
                        b_ += 1
                    if b_ - a_ + 1 <= 5:                   # durch ein Loch im Boden gefallen
                        lands_.add((x1, y1))
            gtypes_ = (TYPES["beetle"], TYPES["goblin"], TYPES["turret"], TYPES["hopper"])
            keep_ = []
            for sp_ in spawns:
                t_, x_, y_ = sp_
                if (t_ & 255) in gtypes_:
                    tx_ = x_ // 16; gy_ = ground_row(tx_, y_ // 16)
                    if any(abs(tx_ - lx) <= 4 and abs(gy_ - ly) <= 1 for lx, ly in lands_):
                        print(f"  Gegner unter einem Schacht entfernt: Art {t_ & 255} bei Spalte {tx_}")
                        continue
                keep_.append(sp_)
            spawns[:] = keep_
        # 0.65: je Alarmzone eine Sirene (Gegnerart 10) auf festem Boden nahe der Zonenmitte; das obere Byte
        # traegt die Nummer des Ereignisses (zerschossen -> evdone, Alarm aus)
        evoff_ = 5 if (os.environ.get("TESTEV") and n == 1) else 0
        sir_solid = lambda r, c: 0 <= r < TH_ and 0 <= c < TW_ and m[r, c] in (1, 2, 3, 4, 5, 17)
        for ei_, ev in enumerate(L.get("events", [])):
            if ev[0] != "alarm":
                continue
            _, a_, b_, r0_, r1_ = ev
            mid_ = (a_ + b_) // 2
            best = None
            for c in range(a_, b_ - 1):
                for r in range(max(r0_, 2), min(r1_ + 3, TH_)):
                    if all(not sir_solid(rr, cc) for rr in (r - 2, r - 1) for cc in (c, c + 1)) and sir_solid(r, c) and sir_solid(r, c + 1):
                        d = abs(c - mid_)
                        if best is None or d < best[0]:
                            best = (d, c, r)
            if best:
                spawns.append((10 | ((ei_ + evoff_ + 1) << 8), best[1] * 16, best[2] * 16 - 24))
                print(f"  Sirene fuer Alarm {a_}-{b_} bei Spalte {best[1]}, Zeile {best[2]}")
            else:
                print(f"  Alarm {a_}-{b_}: kein Platz fuer die Sirene")
        # 0.125 (soleil0815: "Datentafeln mit kurzen Texten, die auch den Weg zeigen"): 2-3 Tafeln je Lauf-Abschnitt auf dem
        # Pflichtweg (kuerzester Weg vom Start zum Ziel), als Extra-Art 14+i (game.s: Text nach Abschnitt und Nummer).
        # 3-1: die zweite Tafel erklaert die Scanner - sie steht 6 Spalten vor der ersten Drohne (Uebungsdrohne:
        # erwischt sie einen, gibt es nur Alarm, oberes Byte 8).
        if L.get("mode", 0) == 0:
            from collections import deque as _dq
            _ord_ = [L_["n"] for L_ in LEVELS]
            _pi_ = _ord_.index(n)
            _ntab_ = TABLETS[_pi_] if _pi_ < len(TABLETS) else 0
            _mt_ = mrr_.copy()                           # feste Sperren (Membran, Laser) offen - der Spieler kommt durch
            for g_ in L.get("gates", []):
                if g_[0] in ("memb", "laser"):
                    _mt_[g_[2]:g_[2] + g_[3], g_[1]] = 0
            _rs.analyse(_mt_, (start[0], start[1]), TW_ - 2, jump_up=6, jump_x=7)   # mit Doppelsprung (wie gespielt)
            _ed_ = _rs.analyse.edges
            _st_ = min(_ed_, key=lambda q: abs(q[0] - start[0]) + abs(q[1] - start[1]))
            _prev_ = {_st_: None}; _q_ = _dq([_st_]); _end_ = None
            while _q_:
                c_ = _q_.popleft()
                if _end_ is None or c_[0] > _end_[0]:      # Ziel: der am weitesten rechts erreichbare Standplatz
                    _end_ = c_
                for d_ in _ed_.get(c_, ()):
                    if d_ not in _prev_:
                        _prev_[d_] = c_; _q_.append(d_)
            _path_ = []
            while _end_ is not None:
                _path_.append(_end_); _end_ = _prev_[_end_]
            _path_.reverse()
            print(f"  Tafel-Weg: {len(_path_)} Schritte, {_path_[0] if _path_ else None} -> {_path_[-1] if _path_ else None}" +
                  (f", Uebungsdrohne bei Spalte {_prac_x_}" if False else ""))
            _flat_ = lambda q: all(0 <= q[0] + dx_ < TW_ and _mt_[q[1], q[0] + dx_] in (1, 4) and
                                   all(_mt_[q[1] - k_, q[0] + dx_] == 0 for k_ in (1, 2, 3)) for dx_ in (-1, 0, 1))
            _gx_ = {g_[1] for g_ in L.get("_gl", [])}
            _Ht_ = haz_map(m, L); _tct_ = trap_cols(L)
            _flat0_ = _flat_
            _flat_ = lambda q: _flat0_(q) and not unsafe_at(_Ht_, _tct_, q[0], q[1] - 2, q[1] - 1)   # 0.126: sicher
            _tabs_ = []
            _prac_ = None
            if n == 4:                                   # Uebungsdrohne: erste Drohne auf dem Weg
                _dr_ = sorted([sp_ for sp_ in spawns if (sp_[0] & 255) == TYPES["drone"] and sp_[1] // 16 > start[0] + 12],
                              key=lambda sp_: sp_[1])
                if _dr_:
                    _prac_ = _dr_[0]
                    print(f"  Uebungsdrohne bei Spalte {_prac_[1] // 16}, Zeile {_prac_[2] // 16}")
                    spawns[spawns.index(_prac_)] = ((_prac_[0] & 255) | (8 << 8), _prac_[1], _prac_[2])
            _tord_ = ([1] + [k_ for k_ in range(_ntab_) if k_ != 1]) if _prac_ is not None else list(range(_ntab_))
            _nodes_ = [q for q in set(_ed_) | {d_ for v_ in _ed_.values() for d_ in v_} if _flat_(q)]
            def _near_path(q):                           # liegt am Pflichtweg: Wegpunkt in der Naehe auf gleicher Hoehe
                return any(abs(p_[0] - q[0]) <= 8 and abs(p_[1] - q[1]) <= 2 for p_ in _path_)
            if L.get("tabs"):                            # 0.127: Tal - Tafeln von Hand gesetzt (Hinweise an der richtigen Stelle)
                for i_, (tx_, ty_) in enumerate(L["tabs"]):
                    picks.append((14 + i_, tx_ * 16, (ty_ - 1) * 16))
                    print(f"  Tafel {i_ + 1} bei Spalte {tx_}, Zeile {ty_} (fest)")
                _tord_ = []
            for i_ in _tord_:
                if _prac_ is not None and i_ == 1:
                    tx_ = _prac_[1] // 16 - 7             # ausserhalb ihres Wegs (sie pendelt 3 Spalten weit)
                    cand_ = [q for q in _nodes_ if abs(q[0] - tx_) <= 4 and _near_path(q) and q[0] < _prac_[1] // 16 - 4]
                    cand_.sort(key=lambda q: abs(q[0] - tx_))
                else:
                    fr_ = (0.10, 0.46, 0.80)[i_] if _ntab_ == 3 else (0.12, 0.62)[i_]
                    tq_ = _path_[min(len(_path_) - 1, int(len(_path_) * fr_))]
                    cand_ = sorted([q for q in _nodes_ if _near_path(q)],
                                   key=lambda q: abs(q[0] - tq_[0]) + 3 * abs(q[1] - tq_[1]))
                cand_ = [q for q in cand_ if all(abs(q[0] - g_) > 4 for g_ in _gx_) and all(abs(q[0] - t_[0]) > 10 for t_ in _tabs_)
                         and (_prac_ is None or i_ == 1 or abs(q[0] - _prac_[1] // 16) > 7)]
                if not cand_:
                    print(f"  FEHLER: kein Platz fuer Tafel {i_ + 1}")
                    L["_notab"] = True
                    continue
                q_ = cand_[0]
                _tabs_.append(q_)
                picks.append((14 + i_, q_[0] * 16, (q_[1] - 1) * 16))
                print(f"  Tafel {i_ + 1} bei Spalte {q_[0]}, Zeile {q_[1]}" + (" (Scanner-Uebung)" if _prac_ is not None and i_ == 1 else ""))
            if L.get("_hooktab") and _ntab_ < 3:     # 0.164n (soleil0815): neugierige Tafel neben dem Haken am Schacht
                hx_, hy_ = L["_hooktab"][0]
                cand_ = sorted([q for q in _nodes_ if abs(q[1] - hy_) <= 1 and 3 <= abs(q[0] - hx_) <= 8
                                and all(abs(q[0] - t_[0]) > 6 for t_ in _tabs_)], key=lambda q: abs(abs(q[0] - hx_) - 4))
                if cand_:
                    q_ = cand_[0]
                    picks.append((14 + 2, q_[0] * 16, (q_[1] - 1) * 16))
                    print(f"  Haken-Tafel bei Spalte {q_[0]}, Zeile {q_[1]} (Haken bei {hx_}/{hy_})")
                else:
                    print("  Haken-Tafel: kein Platz neben dem Haken")
        if L.get("tal") == 2:                     # 0.125: Waffenkiste (Extra-Art 17, 32 x 32) vor dem Ausgang
            cx_ = boss[0] - 24
            gy_ = ground_row(cx_, boss[1] - 3)
            if L.get("crate"):                    # 0.127: Platz von Hand
                cx_, gy_ = L["crate"]
            picks.append((17, cx_ * 16, (gy_ - 2) * 16))
            print(f"  Waffenkiste bei Spalte {cx_}, Boden {gy_}")
        # 0.130 (soleil0815: "ein Schild, obwohl du es gar nicht brauchst - und wo du es gebraucht haettest, ist es vorbei"):
        # Schilde fallen nicht mehr zufaellig aus Gegnern, sie liegen kurz vor den gefaehrlichen Stellen - vor jedem
        # Hinterhalt, vor jedem Zwischenboss und vor der Boss-Arena (10 Sekunden reichen fuer den ersten Ansturm)
        print(f"  Boss bei Spalte {boss[0]}, Boden {boss[1]}")
        if L.get("mode", 0) == 0 and not L.get("tal"):
            spots_sh_ = [(ev_[1] - 8, ev_[3]) for ev_ in L.get("events", []) if ev_[0] in ("ambush", "guard")]
            spots_sh_.append((boss[0] - 34, boss[1]))
            _Hs_ = haz_map(m, L); _ts_ = trap_cols(L)
            for (sc_, sr_) in spots_sh_:
                done_sh_ = False
                for d_ in (0, -1, 1, -2, 2, -3, 3, -4, 4, -6, 6, -8, 8, -10, 10, -12, 12, -14, 14, -16):
                    c_ = sc_ + d_
                    if not (2 <= c_ < TW_ - 2):
                        continue
                    g_ = ground_row(c_, max(1, sr_ - 6))
                    if not (0 < g_ < TH_) or m[g_, c_] not in (1, 3, 4, 5) or m[g_, c_ + 1] not in (1, 3, 4, 5):
                        continue
                    if any(m[g_ - k_, c_ + e_] != 0 for k_ in (1, 2, 3) for e_ in (0, 1)):
                        continue
                    if unsafe_at(_Hs_, _ts_, c_, g_ - 1, g_ - 1):
                        continue
                    if any(abs(p_[1] - c_ * 16) < 48 and abs(p_[2] - (g_ - 1) * 16) < 48 for p_ in picks):
                        continue
                    picks.append((9, c_ * 16, (g_ - 1) * 16))
                    print(f"  Schild vor Gefahr bei Spalte {c_}, Boden {g_}")
                    done_sh_ = True
                    break
                if not done_sh_:
                    print(f"  kein Platz fuer Schild bei Spalte {sc_}")
            # 0.164s (soleil0815: "aufladen waere gut an einer Station, weil man sich sonst aussperrt"): vor jedem
            # Laserzaun eine Aegis-Ladestation (Extra-Art 18) - bleibt stehen, fuellt Aegis bei jeder Beruehrung
            # wieder auf. Ohne sie konnte man sich aussperren (Aegis verbraucht, keine Gegner/Kisten mehr davor).
            seen_l_ = set()
            for g_l_ in list(L.get("_gl", [])) + list(L.get("gates", [])):
                if g_l_[0] != "laser" or g_l_[1] in seen_l_:
                    continue
                seen_l_.add(g_l_[1])
                lc_, ltop_, llen_ = g_l_[1], g_l_[2], g_l_[3]
                done_st_ = False
                for c_ in range(lc_ - 4, lc_ - 16, -1):
                    if not (2 <= c_ < TW_ - 2):
                        continue
                    g_ = ground_row(c_, ltop_)
                    if not (ltop_ < g_ <= ltop_ + llen_ + 1) or m[g_, c_] not in (1, 3, 4, 5) or m[g_, c_ + 1] not in (1, 3, 4, 5):
                        continue
                    if any(m[g_ - k_, c_ + e_] != 0 for k_ in (1, 2, 3) for e_ in (0, 1)):
                        continue
                    if unsafe_at(_Hs_, _ts_, c_, g_ - 1, g_ - 1):
                        continue
                    picks[:] = [p_ for p_ in picks if not (p_[0] in (1, 9, 13) and abs(p_[1] - c_ * 16) < 24
                                                            and abs(p_[2] - (g_ - 1) * 16) < 24)]
                    if any(abs(p_[1] - c_ * 16) < 24 and abs(p_[2] - (g_ - 1) * 16) < 24 for p_ in picks):
                        continue
                    picks.append((18, c_ * 16, (g_ - 2) * 16))           # 32 x 32, steht auf dem Boden
                    print(f"  Aegis-Station vor Laserzaun {lc_} bei Spalte {c_}, Boden {g_}")
                    done_st_ = True
                    break
                assert done_st_ or os.environ.get("NOASSERT"), f"Level {n}: kein Platz fuer Aegis-Station vor Laserzaun {lc_}"
        # Flieger nie im Fels starten; Schwaerme einer Reihe bilden eine Formation (oberes Byte)
        solid_ = lambda r, c: 0 <= r < TH_ and 0 <= c < TW_ and m[r, c] in (1, 3, 4, 5, 17)
        fixed = []
        grp = 0; last = None; gmap_ = {}
        for si_, (t_, x_, y_) in enumerate(spawns):
            if t_ in (TYPES["drone"], TYPES["swarm"], TYPES["dart"], TYPES["rock"], TYPES["wave"]):
                tx_, ty_ = x_ // 16, (y_ + 24) // 16
                # 0.164r (soleil0815, 3-2: "die Drohnen sind teilweise unsichtbar"): ausserhalb der Karte zaehlt als Fels -
                # vorher schob die Suche zwei Drohnen im Boss-Schacht ueber den oberen und unter den unteren Kartenrand,
                # dort flogen sie unsichtbar; findet sich kein freier Platz, faellt der Flieger weg
                def blocked(ty):
                    return any(not (0 <= r < TH_) or solid_(r, c) for r in (ty - 2, ty - 1)
                               for c in range(tx_, (x_ + 31) // 16 + 1))
                if blocked(ty_):
                    for d in range(1, 12):
                        if not blocked(ty_ - d):
                            ty_ -= d; break
                        if not blocked(ty_ + d):
                            ty_ += d; break
                    else:
                        print(f"  Flieger im Fels bei Spalte {tx_}, Zeile {ty_ - 2}: kein freier Platz - entfernt")
                        continue
                y_ = ty_ * 16 - 24
            g_ = 0
            if L["mode"] == 1 and si_ in expl_:          # 0.121: Formation aus dem Levelplan (auch quer, V, Keil)
                if expl_[si_] not in gmap_:
                    grp = grp % 255 + 1; gmap_[expl_[si_]] = grp
                g_ = gmap_[expl_[si_]]; last = None
            elif L["mode"] == 1 and t_ in (TYPES["swarm"], TYPES["wave"]):
                if not (last and last[1] == y_ and 0 < x_ - last[0] <= 48):
                    grp = grp % 255 + 1
                g_ = grp; last = (x_, y_)
            fixed.append((t_ | (g_ << 8), x_, y_))
        spawns = fixed
        if L["mode"] == 1:
            # 0.120 (soleil0815: "bei R-Type fliegt man erst mal ruhig, dann kommen die ersten Gegner"): die ersten
            # 6 Sekunden (Bildlauf 1 Pixel je Bild = 300 Pixel hinter dem ersten Bild) ohne Gegner - Extras bleiben
            n0_ = len(spawns)
            spawns = [sp_ for sp_ in spawns if sp_[1] >= 320 + 300]
            print(f"  Ruhiger Start: {n0_ - len(spawns)} Gegner am Anfang entfernt")
            # 0.164 (soleil0815: "Sky Raid beim zweiten Zwischenboss sehr viel Feindaufkommen - Frame-Einbrueche"): um jeden
            # Waechter im Flug (vom Ausloeser bis 30 Spalten hinter seiner Stelle) nur jeder zweite Gegner
            # (soleil0815: "beim zweiten Zwischenboss flog alles rum - weniger Zusatzgegner, dafuer der Boss kraeftiger"):
            # nur noch jeder vierte, bis 40 Spalten hinter der Stelle
            for ev_ in L.get("events", []):
                if ev_[0] == "guard":
                    a_, b_ = (ev_[1] - 12) * 16, (ev_[4] + 40) * 16
                    n0_ = len(spawns); k_ = 0; kept_ = []
                    for sp_ in spawns:
                        if a_ <= sp_[1] <= b_ and (sp_[0] & 255) != 10:
                            k_ += 1
                            if k_ % 4 != 1:
                                continue
                        kept_.append(sp_)
                    spawns = kept_
                    print(f"  Waechter bei Spalte {ev_[4]}: {n0_ - len(spawns)} Gegner weniger")
        elif not L.get("tal"):
            # 0.130: zu Fuss kein Gegner am Startpunkt - mit dem haerteren Schaden toetete der Kaefer, der dort pendelt,
            # den Springer, der dort lauert, den Helden schon beim Levelstart (und nach jedem Neustart wieder):
            # 18 Spalten um den Start bleiben frei - man kommt erst in Ruhe an (wie bei Turrican)
            n0_ = len(spawns)
            spawns = [sp_ for sp_ in spawns if not (abs(sp_[1] // 16 - start[0]) < 18 and abs(sp_[2] // 16 - start[1]) < 10)]
            if n0_ - len(spawns):
                print(f"  Ruhiger Start: {n0_ - len(spawns)} Gegner am Startpunkt entfernt")
        # 0.65: Bodengegner nie in der Wand (soleil0815: "Gegner haengen in der Wand"): der Koerper (2 Spalten,
        # Hoehe h) muss frei sein und auf festem Boden stehen - sonst die naechste freie Stelle suchen.
        def body_free(c, top, bot):
            return all(not solid_(r, cc) and m[r, cc] not in (2,) for r in range(top, bot) for cc in (c, c + 1)) \
                and all(solid_(bot, cc) or m[bot, cc] == 2 for cc in (c, c + 1) if 0 <= bot < TH_)
        moved_ = 0; fixed = []
        for (t_, x_, y_) in spawns:
            if L["mode"] == 0 and (t_ & 255) in (TYPES["beetle"], TYPES["goblin"], TYPES["turret"], TYPES["hopper"]):
                h_ = 2 if (t_ & 255) == TYPES["goblin"] else 2
                c_, bot_ = x_ // 16, (y_ + (32 if (t_ & 255) == TYPES["goblin"] else 24) + 8) // 16
                if not body_free(c_, bot_ - h_, bot_):
                    best = None
                    for dc in (0, -1, 1, -2, 2, -3, 3, -4, 4, -6, 6):
                        for r in range(2, TH_):
                            cc = c_ + dc
                            if 0 <= cc < TW_ - 1 and body_free(cc, r - h_, r) and abs(r - bot_) < 12:
                                d = abs(dc) * 3 + abs(r - bot_)
                                if best is None or d < best[0]:
                                    best = (d, cc, r)
                    if best:
                        moved_ += 1
                        hh = 32 if (t_ & 255) == TYPES["goblin"] else 24
                        x_, y_ = best[1] * 16, best[2] * 16 - hh
                    else:
                        print(f"  Gegner bei {x_ // 16},{y_ // 16} entfernt (keine freie Stelle)")
                        continue
            fixed.append((t_, x_, y_))
        spawns = fixed
        if moved_:
            print(f"  {moved_} Bodengegner aus der Wand geholt")
        # 0.163 (soleil0815: "in den Schaechten stehen Geschuetze - springt man hinunter, kann man sie nie abschiessen,
        # von oben platzen sie nicht, unfair"): kein Geschuetz am Grund eines Schachts. Schacht = ueber dem Geschuetz
        # ist die Luft in mindestens 4 der 6 Reihen darueber hoechstens 8 Kacheln breit. Dann auf demselben Boden
        # zur Seite (aus dem Schacht heraus), sonst entfernen.
        def _crushq(c, top, bot):
            for mc in L.get("mech", []):
                if mc[0] == "crusher" and c + 1 >= mc[1] - 1 and c <= mc[1] + 2 and bot >= mc[2]:
                    return True
            return False
        def _span(r_, c_):
            if not (0 <= r_ < TH_) or solid_(r_, c_):
                return 0
            a_ = c_
            while a_ > 0 and not solid_(r_, a_ - 1):
                a_ -= 1
            b_ = c_
            while b_ < TW_ - 1 and not solid_(r_, b_ + 1):
                b_ += 1
            return b_ - a_ + 1
        def in_shaft(c_, bot_):
            narrow_ = 0
            for r_ in range(bot_ - 8, bot_ - 2):
                w_ = max(_span(r_, c_), _span(r_, c_ + 1))
                if 0 < w_ <= 8:
                    narrow_ += 1
            return narrow_ >= 4
        # Landestellen: von jeder Kante (fester Boden oder Einweg-Plattform, daneben Luft) faellt man mindestens
        # 3 Kacheln tief - dort, wo man aufkommt, und 4 Spalten daneben steht kein Geschuetz.
        land_ = set()
        if L["mode"] == 0:
            air_ = lambda r, c: 0 <= r < TH_ and 0 <= c < TW_ and not solid_(r, c) and m[r, c] != 2
            for r_ in range(1, TH_):
                for c_ in range(1, TW_ - 1):
                    if not (solid_(r_, c_) or m[r_, c_] == 2) or not air_(r_ - 1, c_):
                        continue
                    for dc_ in (-1, 1):
                        cc_ = c_ + dc_
                        if not (air_(r_ - 1, cc_) and air_(r_, cc_)):
                            continue
                        rr_ = r_
                        while rr_ < TH_ and air_(rr_, cc_):
                            rr_ += 1
                        if rr_ < TH_ and rr_ - r_ >= 3:
                            land_.add((cc_, rr_))
        def near_land(c_, bot_):
            return any(lr_ == bot_ and abs(lc_ - c_) <= 4 or lr_ == bot_ and abs(lc_ - (c_ + 1)) <= 4
                       for (lc_, lr_) in land_)
        if L["mode"] == 0:
            fixed = []
            for (t_, x_, y_) in spawns:
                if (t_ & 127) == TYPES["turret"]:
                    c_, bot_ = x_ // 16, (y_ + 24 + 8) // 16
                    if in_shaft(c_, bot_) or near_land(c_, bot_):
                        best = None
                        for dc in sorted(range(-24, 25), key=abs):
                            cc = c_ + dc
                            if 0 <= cc < TW_ - 1 and body_free(cc, bot_ - 2, bot_) and not in_shaft(cc, bot_) \
                                    and not near_land(cc, bot_) and not _crushq(cc, bot_ - 2, bot_ - 1):
                                best = cc
                                break
                        if best is None:            # kein Platz daneben: statt des Geschuetzes ein Kaefer (von oben
                            print(f"  Geschuetz unter einem Absprung bei {c_},{bot_} -> Kaefer")   # angreifbar)
                            fixed.append((TYPES["beetle"] | (t_ & ~127), x_, y_))
                            continue
                        print(f"  Geschuetz unter einem Absprung bei {c_},{bot_} -> Spalte {best}")
                        x_ = best * 16
                fixed.append((t_, x_, y_))
            spawns = fixed
        # 0.161 (soleil0815: "unter dem linken Stampfer stand ein Geschuetz - das muesste ja kaputt gehen", Drohne unter
        # dem Stampfer am Boden in 7-1): kein Gegner im Fallweg eines Deckenstampfers (Spalten col-1 .. col+2, von
        # seiner Decke bis zum Boden). Bodengegner ruecken auf demselben Boden zur Seite, Flieger zur Seite und
        # mindestens zwei Kacheln ueber den Boden.
        crs_ = []
        for mc in L.get("mech", []):
            if mc[0] == "crusher":
                fl_ = mc[2] + 1
                while fl_ < TH_ and m[fl_, mc[1]] not in (1, 3, 4, 5, 23):
                    fl_ += 1
                crs_.append((mc[1], mc[2], fl_))
        def in_crush(c, top, bot):
            return any(c + 1 >= cc - 1 and c <= cc + 2 and top <= fl and bot >= t0 for (cc, t0, fl) in crs_)
        if crs_:
            fixed = []; cmv_ = 0
            for (t_, x_, y_) in spawns:
                k_ = t_ & 127
                hh = 32 if k_ == TYPES["goblin"] else 24
                c_ = x_ // 16
                top_, bot_ = y_ // 16, (y_ + hh + 8) // 16
                if L["mode"] == 0 and in_crush(c_, top_, bot_ - 1):
                    best = None
                    for dc in sorted(range(-12, 13), key=abs):
                        cc = c_ + dc
                        if not (0 <= cc < TW_ - 1) or in_crush(cc, top_, bot_ - 1):
                            continue
                        if k_ in (TYPES["beetle"], TYPES["goblin"], TYPES["turret"], TYPES["hopper"]):
                            if body_free(cc, bot_ - 2, bot_):
                                best = (cc, y_); break
                        else:
                            ty_ = (y_ + 24) // 16
                            while ty_ > 2 and any(solid_(r, q) for r in (ty_, ty_ + 1) for q in (cc, cc + 1)) \
                                    and not any(solid_(r, q) for r in (ty_ - 2, ty_ - 1) for q in (cc, cc + 1)):
                                ty_ -= 1                    # nicht auf dem Boden sitzen
                            if not any(solid_(r, q) for r in (ty_ - 2, ty_ - 1) for q in (cc, cc + 1)):
                                best = (cc, ty_ * 16 - 24); break
                    if best is None:
                        print(f"  Gegner bei {c_},{top_} unter einem Stampfer entfernt (kein Platz daneben)")
                        continue
                    print(f"  Gegner {k_} unter einem Stampfer: Spalte {c_},{top_} -> {best[0]},{best[1] // 16}")
                    x_, y_ = best[0] * 16, best[1]; cmv_ += 1
                fixed.append((t_, x_, y_))
            spawns = fixed
        spawns.sort(key=lambda t: t[1])
        if L["mode"] == 0 and not L.get("dense"):   # 0.163: dichte Abschnitte (2-x, 7-x) nicht ausduennen
                                              # 0.95 (soleil0815): mehr Erkunden, weniger Gegnerhorden - in ruhigen
            hot_ = set()                      # Abschnitten nur noch jeder zweite Gegner; volle Besetzung an
            for ev in L.get("events", []):    # Ereignissen (Hinterhalt, Waechter, Alarm), Sperren, Tueren und vor
                hot_.update(range(ev[1] - 6, ev[2] + 7))      # der Boss-Arena
            for g in L.get("gates", []):
                hot_.update(range(g[1] - 8, g[1] + 9))
            hot_.update(range(boss[0] - 34, TW_ + 1))
            kept_, k_ = [], 0
            for sp_ in spawns:
                if (sp_[0] & 255) == 10 or sp_[1] // 16 in hot_:
                    kept_.append(sp_)
                    continue
                k_ += 1
                if k_ % 2:
                    kept_.append(sp_)
            print(f"  Gegner ausgeduennt: {len(spawns)} -> {len(kept_)}")
            spawns = kept_
        if L.get("restzones"):                 # 0.99: Rastplaetze ohne Gegner
            n0_ = len(spawns)
            spawns = [s_ for s_ in spawns if not any(a_ * 16 <= s_[1] <= b_ * 16 for a_, b_ in L["restzones"])]
            print(f"  Rastplaetze: {n0_ - len(spawns)} Gegner entfernt")
        _updw_, _ECAP_ = None, 99
        if L["mode"] == 0:
            # 0.106 (soleil0815: "Ruckler, wenn viele Gegner da sind - auch in Level 3"): feste Obergrenze - hoechstens
            # ECAP_ Gegner in einem Bildschirm (320 x 236). Zu viele werden ausgeduennt; danach prueft der Bau hart.
            ECAP_ = 4               # 0.164n (soleil0815: "nimm einfach ein paar Gegner raus und fertig"): 5 -> 4   # 0.164e (soleil0815: "etliche Stellen, wo mal mehr Feindaufkommen ist - das muss verschwinden"): 6 -> 5
            # 0.164n (Messung WinUAE, 7-1 am Aufwind: 15 verlorene Bilder je 4 s, ohne die Luftsaeule 0): eine sichtbare
            # Aufwind-Saeule kostet so viel Blitter wie drei Gegner - im selben Bildschirm duerfen entsprechend weniger stehen
            upd_ = [(mc_[1] * 16 + 24, mc_[2] * 16, (mc_[2] + mc_[3]) * 16) for mc_ in L.get("mech", []) if mc_[0] == "updraft"]
            crs_ = [(mc_[1] * 16 + 16, mc_[2] * 16 + 64) for mc_ in L.get("mech", []) if mc_[0] == "crusher"]
            def updw_(x_, y_):
                # 0.164n: eine Saeule hoeher als ein Bildschirm zaehlt wie ECAP_ Gegner - in ihrem Bild steht keiner mehr
                # (Messung 7-1 Spalte 329: mit einem Gegner neben der Saeule noch verlorene Bilder, ohne keine)
                w_ = 0
                for cx_, cy_ in crs_:                  # 0.164n (Messung 7-2: Stampfer + Laserdrohne + Hinterhalt = 2-3 verlorene
                    if abs(cx_ - x_) < 176 and abs(cy_ - y_) < 150:   # Bilder je 4 s): ein Stampfer im Bild zaehlt wie ein Gegner
                        w_ = max(w_, 1)
                for ux_, uy0_, uy1_ in upd_:
                    if abs(ux_ - x_) < 176 and uy0_ - 118 < y_ < uy1_ + 118:
                        w_ = max(w_, ECAP_ if uy1_ - uy0_ > 14 * 16 else 3)
                return w_
            _updw_, _ECAP_ = updw_, ECAP_
            def crowd_(sp_, x_, y_):
                c_ = [i_ for i_, q_ in enumerate(sp_) if (q_[0] & 0xff) != 10 and abs(q_[1] - x_) < 160 and abs(q_[2] - y_) < 118]
                return c_ + [-1] * updw_(x_, y_) if c_ else c_
            thin_ = 0
            while True:
                worst_ = max(((len(crowd_(spawns, q_[1], q_[2])), i_) for i_, q_ in enumerate(spawns) if (q_[0] & 0xff) != 10),
                             default=(0, -1))
                if worst_[0] <= ECAP_:
                    break
                grp_ = [i_ for i_ in crowd_(spawns, spawns[worst_[1]][1], spawns[worst_[1]][2]) if i_ >= 0]
                drop_ = max(grp_, key=lambda i_: (abs(spawns[i_][1] - spawns[worst_[1]][1]) + abs(spawns[i_][2] - spawns[worst_[1]][2]), i_))
                spawns.pop(drop_); thin_ += 1
            if nb == 4:                              # 0.107: Labor - hoechstens 2 Scannerdrohnen je Bildschirm
                while True:
                    dr_ = [i_ for i_, q_ in enumerate(spawns) if (q_[0] & 0xff) == 3]
                    over_ = [i_ for i_ in dr_ if sum(1 for j_ in dr_ if abs(spawns[j_][1] - spawns[i_][1]) < 160
                                                     and abs(spawns[j_][2] - spawns[i_][2]) < 118) > 2]
                    if not over_:
                        break
                    spawns.pop(over_[-1]); thin_ += 1
            assert all(len(crowd_(spawns, q_[1], q_[2])) <= ECAP_ for q_ in spawns if (q_[0] & 0xff) != 10), "Gegner-Obergrenze"
            print(f"  Gegner-Obergrenze {ECAP_} je Bildschirm: {thin_} ausgeduennt")
            if upd_ or crs_:                         # 0.164n: Hinterhalte neben einer Aufwind-Saeule - zwei Gegner weniger
                ev3_ = []
                for ev_ in L.get("events", []):
                    if ev_[0] == "ambush" and nb in (11, 12) and ev_[4] >= 3 and not updw_((ev_[1] + ev_[2]) * 8, ev_[3] * 16):
                        # 0.164n (Messung WinUAE: an Hinterhalten in 7-1/7-2 noch 1-2 verlorene Bilder je 4 s; soleil0815:
                        # "dann muessen eben ein oder zwei Feinde weniger auf dem Bildschirm sein"): einer weniger
                        print(f"  Hinterhalt {ev_[1]}-{ev_[2]}: {ev_[4]} -> {ev_[4] - 1} Gegner")
                        ev_ = ev_[:4] + (ev_[4] - 1,) + tuple(ev_[5:])
                    if ev_[0] == "ambush" and updw_((ev_[1] + ev_[2]) * 8, ev_[3] * 16):
                        # hohe Saeule (ueber 14 Kacheln) fuellt das ganze Bild - dort gar kein Hinterhalt (7-1 Spalte 329:
                        # 10-15 verlorene Bilder je 4 s auch mit nur einem Gegner)
                        tall_ = any(abs(ux_ - (ev_[1] + ev_[2]) * 8) < 176 and uy1_ - uy0_ > 14 * 16 and
                                    uy0_ - 118 < ev_[3] * 16 < uy1_ + 118 for ux_, uy0_, uy1_ in upd_)
                        k_ = 0 if tall_ else max(1, ev_[4] - 2)
                        print(f"  Hinterhalt {ev_[1]}-{ev_[2]} an Aufwind oder Stampfer: {ev_[4]} -> {k_} Gegner")
                        if not k_:
                            continue
                        ev_ = ev_[:4] + (k_,) + tuple(ev_[5:])
                    ev3_.append(ev_)
                L["events"] = ev3_
            # 0.106: volle Stellen fuer die Leistungsprobe (tools/perfcheck.sh liest build/perf_n<Level>.txt):
            # die dichtesten Bildschirme (Gegner + Brenner) und jeder Hinterhalt; der Held steht auf einem Standplatz.
            try:
                import doors as _dp
                st_p = [(tx, ty) for k, tx, ty in objs_lvl if k == "start"][0]
                import gates as _gp
                mp_ = _gp.apply(m, L.get("gates", []), reach=True)
                for g__ in L.get("gates", []):
                    if g__[0] in ("memb", "laser", "kdoor"):
                        for c__ in range(g__[1] - 1, g__[1] + 3):
                            if 0 <= c__ < mp_.shape[1]:
                                sl__ = mp_[g__[2]:g__[2] + g__[3], c__]
                                sl__[sl__ == 4] = 0
                stands_ = list(_dp._dist(mp_, st_p, boss[0] - 6)[0].keys())
                fl_ = [(f_[0], (f_[1] & 0x3ff)) for f_ in (hangf_ if nb == 3 else [])]
                score_ = []
                for x0_ in range(0, m.shape[1] * 16, 80):
                    for y0_ in range(0, m.shape[0] * 16, 64):
                        c_ = sum(1 for q_ in spawns if x0_ <= q_[1] < x0_ + 320 and y0_ <= q_[2] < y0_ + 236)
                        c_ += sum(1 for f_ in fl_ if x0_ <= f_[0] < x0_ + 320 and y0_ <= f_[1] < y0_ + 236)
                        score_.append((c_, x0_, y0_))
                score_.sort(reverse=True)
                pick_ = []
                for c_, x0_, y0_ in score_:
                    if len(pick_) >= 3 or c_ < 3:
                        break
                    if all(abs(x0_ - p_[1]) >= 400 or abs(y0_ - p_[2]) >= 240 for p_ in pick_):
                        pick_.append((c_, x0_, y0_))
                for ev_ in L.get("events", []):
                    if ev_[0] == "ambush":
                        pick_.append((-1, ev_[1] * 16 - 100, ev_[3] * 16 - 120))
                        # 0.108 (soleil0815: Einbrueche, wenn die Drohnen kommen): auch im Laufen hinein (TESTWALK)
                        pick_.append((-2, ev_[1] * 16 - 260, ev_[3] * 16 - 120))
                for g__ in L.get("gates", []):      # 0.108 (soleil0815: "vor allem bei der Barriere"): jeder Laserzaun
                    if g__[0] == "laser":
                        pick_.append((-3, g__[1] * 16 - 200, g__[2] * 16 - 40))
                lines_ = []
                for k_, (c_, x0_, y0_) in enumerate(pick_):
                    cx_, cy_ = x0_ + 160, y0_ + 118
                    sx_, sy_ = min(stands_, key=lambda t_: abs(t_[0] * 16 - cx_) + 2 * abs(t_[1] * 16 - cy_))
                    nm_ = {-1: "hinterhalt", -2: "hinterhaltlauf", -3: "sperre"}.get(c_, "voll") + str(k_)
                    lines_.append(f"n{n}_{nm_} {sx_ * 16} {sy_ * 16 - 56} {c_}")
                open(f"{OUT}/perf_n{n}.txt", "w").write("\n".join(lines_) + "\n")
                print(f"  Leistungsprobe: {len(lines_)} Stellen -> perf_n{n}.txt")
                # 0.129 (soleil0815: "in 3-1 sind manche Raeume leer, nicht mal ein Item"): jeder erreichbare Bildschirm
                # (320 x 192) ohne Gegner und ohne Extra bekommt einen Gegner, der zum Abschnitt passt
                if L.get("fillempty"):
                    st_set_ = set(stands_)
                    added_ = 0
                    for y0_ in range(0, m.shape[0] * 16, 192):
                        for x0_ in range(0, m.shape[1] * 16, 320):
                            if any(x0_ <= q_[1] < x0_ + 320 and y0_ <= q_[2] < y0_ + 192 for q_ in spawns):
                                continue
                            if any(x0_ <= p2_[1] < x0_ + 320 and y0_ <= p2_[2] < y0_ + 192 for p2_ in picks):
                                continue
                            if updw_(x0_ + 160, y0_ + 96) >= ECAP_:   # 0.164n: nicht neben eine hohe Luftsaeule
                                continue
                            cand_ = [(sx_, sy_) for (sx_, sy_) in st_set_ if x0_ + 48 <= sx_ * 16 < x0_ + 272
                                     and y0_ + 32 <= sy_ * 16 < y0_ + 192 and abs(sx_ - st_p[0]) > 24
                                     and abs(sx_ - boss[0]) > 24]
                            cand_ = [c2_ for c2_ in cand_ if all(m[c2_[1] - k2_, c2_[0] + d2_] == 0
                                     for k2_ in (1, 2, 3) for d2_ in (0, 1)) and m[c2_[1], c2_[0]] in (1, 3, 4, 5)
                                     and m[c2_[1], c2_[0] + 1] in (1, 3, 4, 5) and not _crushq(c2_[0], c2_[1] - 3, c2_[1] - 1)]
                            if not cand_:
                                continue
                            cx2_ = x0_ / 16 + 10
                            sx_, sy_ = min(cand_, key=lambda t_: abs(t_[0] - cx2_))
                            # 0.163: Mischung je Abschnitt - Labor: Wachroboter, Scannerdrohne, Springer; Giesserei: dazu
                            # Kriecher; 7-1: Steinwaechter, Krabbler, Fledermaus; 7-2: Kernkrabbler, Fledermaus, Irrlicht
                            mix_ = {3: (1, 2, 3, 6), 7: (1, 2, 3, 6), 11: (1, 129, 3), 12: (1, 131, 3)}.get(nb, (2, 3, 6))
                            k3_ = mix_[added_ % len(mix_)]
                            if any(a_ * 16 <= sx_ * 16 <= b_ * 16 for a_, b_ in L.get("restzones", [])):
                                continue                          # Rastplaetze bleiben frei
                            spawns.append((k3_, sx_ * 16, sy_ * 16 - {1: 24, 2: 32, 3: 56, 6: 24, 129: 24, 131: 56}[k3_]))
                            added_ += 1
                            print(f"  leerer Raum bei Spalte {x0_ // 16}, Zeile {y0_ // 16}: Art {k3_} bei {sx_}/{sy_}")
                    print(f"  {added_} leere Raeume belebt")
                    if L.get("dense"):
                        # 0.163 (soleil0815: "Massstab sind 1-1 und 1-2 - die sind am actiongeladensten"): weiter auffuellen,
                        # bis etwa 1,6 Gegner je Bildschirm Luft erreicht sind - erst Raeume mit einem Gegner, dann mit
                        # zweien; der neue steht mindestens 6 Spalten von den anderen im Raum (nie Grueppchen)
                        tgt_ = int(1.6 * float((m == 0).sum()) / 240)
                        more_ = 0
                        _Hd_ = haz_map(m, L); _tcd_ = trap_cols(L)
                        for lim_ in (0, 1, 2):
                            for y0_ in range(0, m.shape[0] * 16, 192):
                                for x0_ in range(0, m.shape[1] * 16, 320):
                                    if len(spawns) >= tgt_:
                                        break
                                    inr_ = [q_ for q_ in spawns if x0_ <= q_[1] < x0_ + 320 and y0_ <= q_[2] < y0_ + 192]
                                    if len(inr_) != lim_:
                                        continue
                                    cand_ = [(sx_, sy_) for (sx_, sy_) in st_set_ if x0_ + 48 <= sx_ * 16 < x0_ + 272
                                             and y0_ + 32 <= sy_ * 16 < y0_ + 192 and abs(sx_ - st_p[0]) > 24
                                             and abs(sx_ - boss[0]) > 24
                                             and all(abs(sx_ - q_[1] // 16) >= 6 for q_ in inr_)
                                             and not any(a_ <= sx_ <= b_ for a_, b_ in L.get("restzones", []))]
                                    cand_ = [c2_ for c2_ in cand_ if all(m[c2_[1] - k2_, c2_[0] + d2_] == 0
                                             for k2_ in (1, 2, 3) for d2_ in (0, 1)) and m[c2_[1], c2_[0]] in (1, 2, 3, 4, 5)
                                             and m[c2_[1], c2_[0] + 1] in (1, 2, 3, 4, 5)
                                             and not unsafe_at(_Hd_, _tcd_, c2_[0], c2_[1] - 2, c2_[1] - 1)
                                             and not unsafe_at(_Hd_, _tcd_, c2_[0] + 1, c2_[1] - 2, c2_[1] - 1)
                                             and not _crushq(c2_[0], c2_[1] - 3, c2_[1] - 1)
                                             and len(crowd_(spawns, c2_[0] * 16, c2_[1] * 16 - 40)) < ECAP_   # 0.164n: Obergrenze
                                             and updw_(c2_[0] * 16, c2_[1] * 16 - 40) < ECAP_]                 # gilt auch hier
                                    if not cand_:
                                        continue
                                    sx_, sy_ = max(cand_, key=lambda t_: min([abs(t_[0] - q_[1] // 16) for q_ in inr_] + [99]))
                                    mix_ = {3: (1, 2, 3, 6), 11: (1, 129, 3), 12: (1, 131, 3)}.get(nb, (2, 3, 6))
                                    k3_ = mix_[(added_ + more_) % len(mix_)]
                                    spawns.append((k3_, sx_ * 16, sy_ * 16 - {1: 24, 2: 32, 3: 56, 6: 24, 129: 24, 131: 56}[k3_]))
                                    more_ += 1
                        print(f"  dicht: {more_} Gegner dazu (Ziel {tgt_}, jetzt {len(spawns)})")
                        # mehr Gegner - mehr Herzen: etwa alle 60 Spalten eins (auf sicherem Stand, nicht neben anderen)
                        hz_ = 0
                        for cx3_ in range(40, m.shape[1] - 30, 60):
                            if any(p_[0] == PICKS["heart"] and abs(p_[1] // 16 - cx3_) < 40 for p_ in picks):
                                continue
                            cand_ = [(sx_, sy_) for (sx_, sy_) in st_set_ if abs(sx_ - cx3_) <= 12
                                     and m[sy_ - 1, sx_] == 0 and m[sy_ - 2, sx_] == 0 and m[sy_, sx_] in (1, 3, 4, 5)
                                     and not unsafe_at(_Hd_, _tcd_, sx_, sy_ - 1, sy_ - 1)]
                            if not cand_ or len(picks) >= 88:
                                continue
                            sx_, sy_ = min(cand_, key=lambda t_: abs(t_[0] - cx3_))
                            picks.append((PICKS["heart"], sx_ * 16, (sy_ - 1) * 16))
                            hz_ += 1
                        print(f"  dicht: {hz_} Herzen dazu")
                # 0.164 (soleil0815: "gelegentlich wieder ein paar Bomben finden - an engen Stellen eine Notwaffe"):
                # etwa alle 70 Spalten eine Bombe (B-Kapsel), wenn in 45 Spalten Umkreis noch keine liegt - auf sicherem
                # Stand, nicht im Tal (dort ohne Waffe) und nicht am Start
                if not L.get("tal"):
                    _Hb_ = haz_map(m, L); _tcb_ = trap_cols(L); bm_ = 0
                    st_b_ = set(stands_)
                    for cx3_ in range(50, m.shape[1] - 30, 70):
                        if any(p_[0] == 11 and abs(p_[1] // 16 - cx3_) < 45 for p_ in picks):
                            continue
                        cand_ = [(sx_, sy_) for (sx_, sy_) in st_b_ if abs(sx_ - cx3_) <= 15
                                 and abs(sx_ - st_p[0]) > 20 and abs(sx_ - boss[0]) > 12
                                 and m[sy_ - 1, sx_] == 0 and m[sy_ - 2, sx_] == 0 and m[sy_, sx_] in (1, 3, 4, 5)
                                 and not unsafe_at(_Hb_, _tcb_, sx_, sy_ - 1, sy_ - 1)
                                 and not any(abs(p_[1] // 16 - sx_) < 3 and abs(p_[2] // 16 - (sy_ - 1)) < 3 for p_ in picks)]
                        if not cand_ or len(picks) >= 88:
                            continue
                        sx_, sy_ = min(cand_, key=lambda t_: abs(t_[0] - cx3_))
                        picks.append((11, sx_ * 16, (sy_ - 1) * 16))
                        bm_ += 1
                    print(f"  Bomben: {bm_} dazu, jetzt {sum(1 for p_ in picks if p_[0] == 11)}")
            except Exception as e_:
                print("  Leistungsprobe: keine Stellen", e_)
        # 0.164 (soleil0815: "im letzten Abschnitt kommt die Feuerwand - da ist richtig was los, die Framerate bricht ein,
        # wenn ich fliehen muss"): in dichten Abschnitten auf der Fluchtstrecke vor einer Feuerwand nur jeder zweite Gegner
        if L["mode"] == 0 and L.get("dense"):
            for ev_ in L.get("events", []):
                if ev_[0] == "chase" and len(ev_) >= 6:
                    a_, b_ = ev_[4] - 160, ev_[5] + 160
                    n0_ = len(spawns); k_ = 0; kept_ = []
                    for sp_ in spawns:
                        if a_ <= sp_[1] <= b_ and (sp_[0] & 255) != 10:
                            k_ += 1
                            if k_ % 2 == 0:
                                continue
                        kept_.append(sp_)
                    spawns = kept_
                    print(f"  Feuerwand {ev_[1]}: {n0_ - len(spawns)} Gegner weniger auf der Fluchtstrecke")
        # 0.164 (soleil0815: "wenn man eine Membran durchbricht, steht direkt dahinter ein Gegner - dann rennt man immer
        # rein, unfair"; 3-1: "ein Geschuetz mitten in einer Barriere"): kein Gegner in einer Sperre (Membran, Laserzaun,
        # Schott, Kartentuer) und keiner 10 Spalten dahinter bzw. 3 davor - weiter nach hinten ruecken, sonst weg.
        if L["mode"] == 0:
            gbx_ = []
            for g_ in L.get("gates", []):
                if g_[0] in ("memb", "laser", "door", "kdoor", "card"):
                    t0_ = g_[2] if len(g_) > 2 and isinstance(g_[2], (int, np.integer)) else 0
                    hl_ = g_[3] if len(g_) > 3 and isinstance(g_[3], (int, np.integer)) and g_[3] > 0 else 3
                    gbx_.append((g_[1] - 4, g_[1] + 12, t0_ - 3, t0_ + hl_ + 2, g_[0], g_[1]))
            def in_gate(c_, r0_, r1_):
                return next((b_ for b_ in gbx_ if c_ + 1 >= b_[0] and c_ <= b_[1] and r1_ >= b_[2] and r0_ <= b_[3]), None)
            fixed = []; gmv_ = 0; gdel_ = 0
            for (t_, x_, y_) in spawns:
                k_ = t_ & 127
                hh = {TYPES["goblin"]: 32}.get(k_, 24)
                c_, r0_, r1_ = x_ // 16, y_ // 16, (y_ + hh) // 16
                b_ = in_gate(c_, r0_, r1_)
                if b_ is not None and k_ != 10:
                    best = None
                    ground_ = k_ in (TYPES["beetle"], TYPES["goblin"], TYPES["turret"], TYPES["hopper"])
                    bot_ = (y_ + hh + 8) // 16
                    for cc in range(b_[1] + 1, b_[1] + 20):
                        if not (0 <= cc < TW_ - 1) or in_gate(cc, r0_, r1_) or _crushq(cc, r0_, r1_):
                            continue
                        if ground_:
                            if body_free(cc, bot_ - 2, bot_):
                                best = cc; break
                        elif not any(solid_(r, q) for r in range(r0_, r1_ + 1) for q in (cc, cc + 1) if 0 <= r < TH_):
                            best = cc; break
                    if best is not None and _updw_ and _updw_(best * 16, y_) >= _ECAP_:   # 0.164n: nicht in eine hohe Luftsaeule
                        best = None
                    if best is None:
                        print(f"  Gegner {k_} an Sperre {b_[4]} {b_[5]} bei {c_},{r0_} entfernt")
                        gdel_ += 1
                        continue
                    print(f"  Gegner {k_} an Sperre {b_[4]} {b_[5]}: Spalte {c_} -> {best}")
                    x_ = best * 16; gmv_ += 1
                fixed.append((t_, x_, y_))
            spawns = fixed
            if gmv_ or gdel_:
                print(f"  Sperren frei: {gmv_} Gegner nach hinten, {gdel_} entfernt")
        if L["mode"] == 0:
            enemy_reach_check(n, m, L, objs_lvl, spawns)
        assert len(spawns) <= 230 and len(picks) <= 90, (len(spawns), len(picks))   # NENEMY in game.s
        if L.get("mode", 0) == 0:              # 0.126: jede Tafel, Kiste und jedes Extra auf sicherem Boden - sonst Abbruch
            _Hc_ = haz_map(m, L); _tcc_ = trap_cols(L); _bad_ = []
            for (a_, x_, y_) in picks:
                c_, r_ = x_ // 16, y_ // 16
                h_ = 2 if a_ == 17 else 1
                for cc_ in ((c_, c_ + 1) if a_ == 17 else (c_,)):
                    w_ = unsafe_at(_Hc_, _tcc_, cc_, r_, r_ + h_ - 1)
                    if w_:
                        _bad_.append((f"Objekt {a_}", c_, r_, w_)); break
            for (r_, c_) in zip(*np.where((m >= 17) & (m <= 22))):
                w_ = unsafe_at(_Hc_, _tcc_, int(c_), int(r_), int(r_))
                rb_ = int(r_) + 1
                while rb_ < m.shape[0] and int(m[rb_, c_]) == 0:
                    rb_ += 1
                if not w_ and rb_ < m.shape[0] and _Hc_[rb_, c_]:
                    w_ = "Schaden darunter"
                if w_:
                    _bad_.append((f"Kachel {int(m[r_, c_])}", int(c_), int(r_), w_))
            for b_ in _bad_:
                print(f"  FEHLER: {b_[0]} bei Spalte {b_[1]}, Zeile {b_[2]} nicht sicher: {b_[3]}")
            assert not _bad_ or os.environ.get("NOASSERT"), f"Level {n}: Tafeln/Extras auf unsicherem Boden"
            print(f"  Sicherheit: {len(picks)} Objekte und {int(((m >= 17) & (m <= 22)).sum())} Extras auf sicherem Boden")
        if L["mode"] == 0:
            sx, sy = start[0] * 16, start[1] * 16 - 47 - 8
            assert boss[1] == 24 or L.get("noboss"), "Boss-Arena muss den Boden in Zeile 24 haben"
        else:
            sx, sy = start[0] * 16, start[1] * 16 - 24
        cop, coff = build_copper(sky)
        p = f"{OUT}/L{n}_"
        open(p + "fgtiles.bin", "wb").write(b"".join(fbytes[:256]))
        open(p + "fgmap.bin", "wb").write(fmap.astype(np.uint8).tobytes())
        open(p + "fgflags.bin", "wb").write(bytes(flagsB_[:256]))
        open(p + "bgtiles.bin", "wb").write(b"".join(bbytes))
        open(p + "bgmap.bin", "wb").write(b"".join(struct.pack(">H", int(v)) for v in bmap.ravel()))
        open(p + "pal.bin", "wb").write(b"".join(struct.pack(">HH", *aga(c)) for c in pal))
        open(p + "cop.bin", "wb").write(cop)
        # 0.149 (soleil0815: "in 2-1 gibt es ein Extraleben, aber das wird nicht gezaehlt"): Extras, die erst nach dem
        # Verteilen in die Karte kommen (Hebel-Lohn hinter der Feuerduese: Kristall + Extraleben), standen nicht in
        # pickpos - ihre Kachel fehlte in lv_picktiles (255), beim Einsammeln verschwand sie ohne Wirkung.
        # Jetzt zaehlt jede Extra-Kachel, die wirklich in der Karte liegt; alle Stellen einer Art muessen gleich sein.
        for i in range(1, 6):
            at_ = [tuple(int(v) for v in q) for q in np.argwhere(m == 17 + i)]
            if at_ and i not in pickpos:
                pickpos[i] = at_[0]
            assert len({int(fmap[q]) for q in at_}) <= 1, f"Extra {i}: verschiedene Kacheln in der Karte"
        ptl = [int(fmap[pickpos[i]]) if i in pickpos else 255 for i in range(1, 6)]
        for i in range(1, 6):
            assert not (m == 17 + i).any() or ptl[i - 1] != 255, f"Extra {i} liegt in der Karte, zaehlt aber nicht"
        # grosse Daten in eine eigene Datei (wird beim Stagewechsel ueber AmigaOS geladen)
        fgt = b"".join(fbytes); bgt = b"".join(bbytes)
        palb = b"".join(struct.pack(">HH", *aga(c)) for c in pal)
        import lzss
        fgt = b"".join(fbytes[:256])                   # 0.118: die ersten 256 Kacheln in fgtiles, der Rest siehe unten
        segs = [fmap.astype(np.uint8).tobytes(), bytes(flagsB_), fgt,
                b"".join(struct.pack(">H", int(v)) for v in bmap.ravel()), bgt, cop, palb,
                BOSSBLOBS[L.get("boss", L["mode"])] if not L.get("noboss") else b"", __import__("sfxgem").boss_blob(nb, not L.get("noboss")),   # 0.86: Bossstimme je Level (0.104: ohne Boss nur Gebruell)
                __import__("atmo").blob(nb)]           # 0.87: Hintergrundgeraeusche (nur bei Musik aus)
        # 0.94: Stimmungs-Deko (soleil0815s Gemini-Bilder) + Gefahr-/Kapsel-Stueck -> Musikpuffer A (Lauf-Level ohne Musik)
        import deco_gfx as _dg
        DECOL = _dg.place(m, nb, L.get("gates", []), start, boss[0]) if (L["mode"] == 0 and nb in (1, 3, 4)) else []
        DECOL += LEVDECO_                              # 0.108: Hebel (oben bestimmt)
        if L.get("tal"):                               # 0.164i (soleil0815: "die durchfliegende Fledermaus im Valley wieder
            DECOL.append((7, 0, 0, 0, 0))              # einblenden - lockert auf, dort ist nicht viel los")
        if L.get("noboss"):                      # 0.102: Ausgang - soleil0815s Aufzug am Gangende (Art 9)
            DECOL.append((9, (boss[0] - 2) * 16, boss[1] * 16 - 64, 0, 0))
        if L.get("_pools") and nb in (1, 4):      # 0.102: Warnschild vor dem ersten Becken (Art 10)
            p_ = L["_pools"][0]                   # 0.104: steht auf dem Boden (schwebte 2 Kacheln hoch)
            for cs_ in range(p_[0] - 3, p_[0] - 8, -1):
                if all(m[p_[1], c__] in (1, 3, 4, 5) and m[p_[1] - 1, c__] == 0 and m[p_[1] - 2, c__] == 0
                       for c__ in (cs_, cs_ + 1)):
                    DECOL.append((10, cs_ * 16, p_[1] * 16 - 24, 0, 0))
                    break
        if L.get("_pools") and nb == 4:          # 0.103: an jedem Wasserbecken das Stromkabel (Art 11)
            for p_ in L["_pools"]:               # 0.111: Kasten steht links neben dem Becken auf dem Boden
                DECOL.append((11, (p_[0] - 1) * 16, p_[1] * 16 - 32, 0, L.get("_poolw", 3) * 16))   # 0.112: q = Beckenbreite
        if L["mode"] == 0 and nb in (1, 3, 4):    # 0.112: Warnleuchte an jedem Hinterhalt (Art 12) - auf dem Boden kurz
            for ev_ in L.get("events", []):     # hinter dem Ausloeser, dreht sich, wenn er losgeht
                if ev_[0] != "ambush":
                    continue
                a_, b_, r_ = ev_[1], ev_[2], ev_[3]
                for cs_ in list(range(b_ + 2, b_ + 9)) + list(range(a_ - 2, a_ - 9, -1)):
                    if 0 < cs_ < m.shape[1] - 1 and m[r_, cs_] in (1, 3, 4, 5) and all(m[r_ - k_, cs_] == 0 for k_ in (1, 2)) \
                            and not any(abs(d_[1] - cs_ * 16) < 32 and abs(d_[2] - (r_ * 16 - 16)) < 48 for d_ in DECOL):
                        DECOL.append((12, cs_ * 16, r_ * 16 - 16, 0, 0))
                        print(f"  Warnleuchte fuer Hinterhalt {a_}-{b_} bei Spalte {cs_}")
                        break
                else:
                    print(f"  Hinterhalt {a_}-{b_}: kein Platz fuer die Warnleuchte")
        if L["mode"] == 0:                     # 0.104: Deko (Aufzug, Schild, Hebel, Kabel) sitzt sauber?
            fit_check(n, m, {"gates": [], "_pools": [], "noboss": True}, DECOL)
        if DECOL or L["mode"] == 0:            # 0.102: Lauf-Level immer (Feuerduesen, Aufzug liegen dort)
            _db, _dc = _dg.blob(fpal, enemies.bob_bytes, nb)
            assert len(_db) <= DECOMAX, len(_db)     # 0.118: dahinter Zusatzkacheln
            if nb in (11, 12):                       # 0.139: Zwischenbosse (Kuehlwaechter / Kernwaechter) im Deko-Bereich
                import mb139 as _mb
                assert not DECOL, "7-x: Deko und Zwischenboss teilen sich den Bereich"
                _mbd, _mbc = _mb.blob(fpal, enemies.bob_bytes, nb)
                assert len(_mbd) <= _dc["DC_LIFT_0_D"], (len(_mbd), _dc["DC_LIFT_0_D"])
                _db = _mbd + _db[len(_mbd):]
                globals().setdefault("MBCST", {}).update(_mbc)
                print(f"  Zwischenboss: {len(_mbd)} Bytes")
            globals()["DECOCST"] = _dc
            print(f"  Deko: {len(DECOL)} Stellen, {len(_db)} Bytes")
        else:
            _db = b""
        segs.append(_db)
        if L["mode"] == 0:                     # 0.103: Sperren aus soleil0815s Blaettern - musbufB+8192 (nur Lauf-Level)
            import sheets103 as _s3
            use_ = {g_[0] for g_ in L.get("gates", [])} | ({"cable"} if (L.get("_pools") and nb == 4) else set()) | \
                ({"enemy"} if nb in (3, 4, 11, 12) else set()) | ({"mech", "memb"} if nb in (11, 12) else set())   # 0.104: eigene Gegner fuer Giesserei und Labor (0.131: Turm, Kern)
            _rbb, globals()["RBCST"] = _s3.rb_blob(enemies.bob_bytes, use_, nb, fpal)
            print(f"  RB (Sperren {sorted(use_ & {'memb', 'laser', 'door'})}): {len(_rbb)} Bytes")
            segs.append(_rbb)
        else:
            segs.append(b"")
        # 0.120 (soleil0815: "friert sofort ein, Ton kratzt"): Lauf-Level - die Hintergrundgeraeusche (bei Musik aus)
        # gehoeren in denselben Abschnitt wie die Deko, an ihre feste Stelle DC_ATMO. Vorher lud erst atmobuf, dann
        # Deko + Zusatzkacheln darueber -> Paula spielte Kachelbytes, das Spiel stand.
        if L["mode"] == 0:
            dca_ = DECOCST["DC_ATMO"]
            assert len(segs[10]) <= dca_, (len(segs[10]), dca_)
            segs[10] = segs[10] + bytes(dca_ - len(segs[10])) + segs[9]
            assert len(segs[10]) <= ATMOEND, len(segs[10])
            segs[9] = b""
        else:
            segs[9] = b""                      # 0.121: Fluglevel - keine Geraeusche, die 64 Leerbytes trafen die Musik
        # 0.118: Zusatzkacheln hinter Deko (musbufA) und Boss (bossbuf), Banktabelle mit Bereich im oberen Byte
        extra_ = fbytes[256:]
        addr_ = [(0, 128 * i) for i in range(min(256, len(fbytes)))]
        if extra_:
            # 0.120 (soleil0815: "friert sofort ein, kratzt"): die Hintergrundgeraeusche liegen ab DC_ATMO in musbufA -
            # Zusatzkacheln erst dahinter, sonst ueberschreiben sie sich gegenseitig (nur bei Musik aus = Geraeusche an)
            da_ = segs[10] + bytes((-len(segs[10])) % 16)
            assert len(da_) <= ATMOEND
            da_ = da_ + bytes(ATMOEND - len(da_)) if L["mode"] == 0 else da_   # Kacheln erst hinter den Geraeuschen
            na_ = min(len(extra_), (163840 - len(da_)) // 128) if L["mode"] == 0 else 0
            addr_ += [(1, len(da_) + 128 * k_) for k_ in range(na_)]
            segs[10] = da_ + b"".join(extra_[:na_])
            db_ = segs[7] + bytes((-len(segs[7])) % 16)
            nb_ = len(extra_) - na_
            assert len(db_) + 128 * nb_ <= _bbuf_, f"Level {n}: Kacheln passen nicht ({len(fbytes)})"
            addr_ += [(2, len(db_) + 128 * k_) for k_ in range(nb_)]
            segs[7] = db_ + b"".join(extra_[na_:])
            assert len(segs[10]) <= 163840
            print(f"  Zusatzkacheln: {na_} in musbufA, {nb_} in bossbuf")
        tt_ = bytearray()
        for b_ in range(4):
            lst_ = bankmap_[b_] if b_ < len(bankmap_) else bankmap_[0]
            for k_ in range(256):
                r_, o_ = addr_[lst_[k_]] if k_ < len(lst_) else (0, 0)
                tt_ += struct.pack(">I", (r_ << 24) | o_)
        segs += [bytes(colbank_), bytes(tt_)]
        blob = b""
        for sg in segs:                       # jeder Abschnitt einzeln gepackt (Ziele liegen getrennt)
            pk = lzss.pack(sg)
            if len(pk) % 2:
                pk += b"\0"
            assert lzss.unpack(pk, len(sg)) == sg
            blob += struct.pack(">II", len(sg), len(pk)) + pk
            globals()["LOADBUF"] = max(globals().get("LOADBUF", 0), len(pk))
        ddir = {1: "data", 2: "data2", 3: "data3", 4: "data4", 5: "data5"}[L.get("disk", 1)]     # Diskette n: Ordner data/data2/data3
        os.makedirs(f"{OUT}/{ddir}", exist_ok=True)
        open(f"{OUT}/{ddir}/L{n}.dat", "wb").write(blob)
        camy0 = L.get("camy", FLY_CAMY)      # Flug: Start-Kamerahoehe; Boss-Arena: Kamerahoehe beim Bosskampf
        arenay = L.get("arenay", FLY_CAMY)
        assert 0 <= camy0 <= LH_ - GH and 0 <= arenay <= LH_ - GH, (camy0, arenay)
        t = [f"lvl{n}:\tdc.w\t{L['mode']},{sx},{sy},{camy0},{L['msg']},{L['song']},{L.get('boss', L['mode']) | (256 if L.get('noboss') else 0)},{ncrys_}",
             f"\tdc.w\t{TW_},{TH_},{BGW_T},{BGH_T},{arenay},{int(L.get('flyfree', 0))}",
             "\tdc.b\t" + ",".join(str(v) for v in ptl) + ",0",
             f"\tdc.l\tl{n}_spawn,l{n}_pick,l{n}_cyc," + (f"l{n}_zone" if L.get("zones") else "0") + f",l{n}_fire,l{n}_event,l{n}_gate,l{n}_deco",
             f"\tdc.b\t\"PROGDIR:{ddir}/L{n}.dat\",0", "\teven",
             f"l{n}_spawn:"]
        # Farbzyklus der Leuchtfarben 7/8: 16 Stufen (hi7, hi8, lo7, lo8), weich pulsierend
        amp = L.get("cyc", 0.18)
        cyc = []
        for s_ in range(16):
            k_ = 1 + amp * sin(2 * pi * s_ / 16)
            cc = []
            for base in (fpal[6], fpal[7]):
                c_ = np.array(base, float) * k_ + (np.array([255, 240, 200]) * max(0, k_ - 1) * 0.6)
                cc.append(tuple(int(min(255, max(0, v))) for v in c_))
            (h7, l7), (h8, l8) = aga(cc[0]), aga(cc[1])
            cyc.append(f"{h7},{h8},{l7},{l8}")
        t = t[:-1] + [f"l{n}_cyc:"] + [f"\tdc.w\t{c_}" for c_ in cyc] + [t[-1]]
        if L["mode"] == 1:
            # 0.144 (soleil0815: "ich will kein unfaires Spiel" - Sky Raid an Engstellen zu viele Gegner auf einmal): in jedem
            # Bildfenster (320 Pixel), dessen engster Durchgang hoechstens 6 Kacheln hoch ist, hoechstens 6 Gegner -
            # ueberzaehlige Einzelgegner (Drohnen, Pfeilflieger) fliegen raus, Formationen und Geschuetze bleiben.
            sol_ = np.array([[c_ < 256 and (flagsB_[c_] & 1) for c_ in row_] for row_ in fmap])
            def _gap(c_):
                b_ = r_ = 0
                for v_ in sol_[:, c_]:
                    r_ = 0 if v_ else r_ + 1
                    b_ = max(b_, r_)
                return b_
            gaps_ = [_gap(c_) for c_ in range(sol_.shape[1])]
            drop_ = set()
            for x0_ in range(0, sol_.shape[1] * 16 - 320, 80):
                cols_ = gaps_[x0_ // 16:(x0_ + 320) // 16]
                if min(cols_) > 6:
                    continue
                cn_ = x0_ // 16 + cols_.index(min(cols_))
                inw_ = [i_ for i_, sp_ in enumerate(spawns) if x0_ <= sp_[1] < x0_ + 320 and i_ not in drop_]
                single_ = sorted([i_ for i_ in inw_ if spawns[i_][0] < 256 and spawns[i_][0] in (TYPES["drone"], TYPES["dart"])],
                                 key=lambda i_: abs(spawns[i_][1] // 16 - cn_))
                while len(inw_) > 6 and single_:
                    i_ = single_.pop(0)
                    drop_.add(i_)
                    inw_.remove(i_)
            if drop_:
                print(f"  Engstellen: {len(drop_)} Einzelgegner weniger")
            spawns = [sp_ for i_, sp_ in enumerate(spawns) if i_ not in drop_]
        if L.get("mode", 0) == 0:
            # 0.161 (soleil0815: "da klebt noch so eine Fledermaus in der Wand", 1-1): Flieger nach den fertigen Kacheln
            # pruefen (Flagge fest) - die Logik-Karte kennt duenne Streben/Saeulen nicht als Fels. Steckt der Flieger
            # (32 x 24) in einer festen Kachel, an die naechste freie Stelle (erst senkrecht, dann seitlich).
            solf_ = np.array([[c_ < 256 and (flagsB_[c_] & 1) for c_ in row_] for row_ in fmap])
            def _ffree(px_, py_):
                return not any(solf_[r_, c_] if 0 <= r_ < solf_.shape[0] and 0 <= c_ < solf_.shape[1] else True
                               for r_ in range(py_ // 16, (py_ + 23) // 16 + 1) for c_ in range(px_ // 16, (px_ + 31) // 16 + 1))
            fx_ = []
            for (t_, x_, y_) in spawns:
                if (t_ & 127) in (TYPES["drone"], TYPES["swarm"], TYPES["dart"], TYPES["rock"], TYPES["wave"]) \
                        and not _ffree(x_, y_):
                    best_ = None
                    for d_ in range(1, 97):
                        for (dx_, dy_) in ((0, -d_), (0, d_), (-d_, 0), (d_, 0)):
                            if best_ is None and y_ + dy_ >= 0 and x_ + dx_ >= 0 and _ffree(x_ + dx_, y_ + dy_):
                                best_ = (x_ + dx_, y_ + dy_)
                        if best_:
                            break
                    if best_:
                        print(f"  Flieger in fester Kachel bei {x_ // 16},{y_ // 16} -> {best_[0] // 16},{best_[1] // 16}")
                        x_, y_ = best_
                fx_.append((t_, x_, y_))
            spawns = fx_
            # 0.164o (soleil0815, Foto 3-2: "Mobs, die in der Wand haengen"): auch Bodengegner nach den fertigen Kacheln
            # pruefen - steckt der Koerper in einer festen Kachel, aufs naechste freie Stueck Boden (sonst entfernen)
            gx_ = []
            for (t_, x_, y_) in spawns:
                if (t_ & 255) in (TYPES["beetle"], TYPES["goblin"], TYPES["turret"], TYPES["hopper"]):
                    h_ = 32 if (t_ & 255) == TYPES["goblin"] else 24
                    def _gfree(px_, py_):
                        return not any(solf_[r_, c_] if 0 <= r_ < solf_.shape[0] and 0 <= c_ < solf_.shape[1] else True
                                       for r_ in range(py_ // 16, (py_ + h_ - 1) // 16 + 1)
                                       for c_ in range((px_ + 4) // 16, (px_ + 27) // 16 + 1))
                    def _gfloor(px_, py_):
                        r_ = (py_ + h_ + 8) // 16
                        return 0 <= r_ < solf_.shape[0] and all(solf_[r_, c_] for c_ in range((px_ + 4) // 16, (px_ + 27) // 16 + 1)
                                                               if 0 <= c_ < solf_.shape[1])
                    if not _gfree(x_, y_):
                        best_ = None
                        for d_ in range(16, 160, 16):
                            for (dx_, dy_) in ((-d_, 0), (d_, 0), (0, -d_), (0, d_)):
                                if best_ is None and x_ + dx_ >= 0 and y_ + dy_ >= 0 and _gfree(x_ + dx_, y_ + dy_) \
                                        and _gfloor(x_ + dx_, y_ + dy_):
                                    best_ = (x_ + dx_, y_ + dy_)
                            if best_:
                                break
                        if best_:
                            print(f"  Bodengegner in fester Kachel bei {x_ // 16},{y_ // 16} -> {best_[0] // 16},{best_[1] // 16}")
                            x_, y_ = best_
                        else:
                            print(f"  Bodengegner in fester Kachel bei {x_ // 16},{y_ // 16} entfernt")
                            continue
                gx_.append((t_, x_, y_))
            spawns = gx_
            # 0.164r (soleil0815, 3-2: "da stehen Gegner bloed"): Laeufer (Kaefer, Wachroboter, Springer) brauchen Boden
            # zum Laufen - auf einem 2 Kacheln breiten Steg stehen sie nur herum (halb in der Luft). Auf das naechste
            # Bodenstueck mit mindestens 5 freien Kacheln, sonst raus. Geschuetze bleiben, wo sie sind.
            _lnd = lambda r, c: 0 <= r < m.shape[0] and 0 <= c < m.shape[1] and (bool(solf_[r, c]) or m[r, c] == 2)
            _air = lambda r, c: 0 <= r < m.shape[0] and 0 <= c < m.shape[1] and not solf_[r, c]
            def _run(r_, c_):
                if not (_lnd(r_, c_) and _air(r_ - 1, c_) and _air(r_ - 2, c_)):
                    return 0
                a_ = b_ = c_
                while _lnd(r_, a_ - 1) and _air(r_ - 1, a_ - 1) and _air(r_ - 2, a_ - 1):
                    a_ -= 1
                while _lnd(r_, b_ + 1) and _air(r_ - 1, b_ + 1) and _air(r_ - 2, b_ + 1):
                    b_ += 1
                return b_ - a_ + 1
            wx_ = []; nmv_ = nrm_ = 0
            taken_ = [(x_ // 16, y_ // 16) for (t_, x_, y_) in spawns]
            for (t_, x_, y_) in spawns:
                if n == 8 and (t_ & 255) in (TYPES["beetle"], TYPES["goblin"], TYPES["hopper"]):   # (nur 3-2 - die
                    h_ = 32 if (t_ & 255) == TYPES["goblin"] else 24                             # anderen Abschnitte
                    r_ = (y_ + h_ + 8) // 16                                                     # hat soleil0815 abgenommen)
                    c_ = (x_ + 16) // 16
                    if _run(r_, c_) < 5:
                        best_ = None
                        for rr_ in range(max(2, r_ - 12), min(m.shape[0], r_ + 13)):
                            for cc_ in range(max(1, c_ - 12), min(m.shape[1] - 1, c_ + 13)):
                                if _run(rr_, cc_) >= 5 and _lnd(rr_, cc_ - 1) and _lnd(rr_, cc_ + 1) and \
                                        not any(abs(cc_ - a_) < 3 and abs(rr_ - 2 - b_) < 3 for a_, b_ in taken_):
                                    d_ = abs(cc_ - c_) + 2 * abs(rr_ - r_)
                                    if best_ is None or d_ < best_[0]:
                                        best_ = (d_, cc_, rr_)
                        if best_:
                            x_, y_ = best_[1] * 16 - 16, y_ + (best_[2] - r_) * 16    # gleicher Abstand zum Boden
                            taken_.append((x_ // 16, y_ // 16)); nmv_ += 1
                            print(f"  Laeufer auf schmalem Steg bei {c_},{r_} -> Boden bei {best_[1]},{best_[2]}")
                        else:
                            nrm_ += 1
                            print(f"  Laeufer auf schmalem Steg bei {c_},{r_} - kein Boden in der Naehe, entfernt")
                            continue
                wx_.append((t_, x_, y_))
            spawns = wx_
            if nmv_ or nrm_:
                print(f"  Laeufer umgesetzt: {nmv_}, entfernt: {nrm_}")
        if L.get("mode", 0) == 0:
            # 0.149 (soleil0815: "wenn man einen Schacht runterspringt, steht dort ein Mob im Weg, z. B. ein Geschuetz -
            # man kommt nicht vorbei, ohne Schaden zu nehmen, unfair"): die Regel von 0.111 lief, bevor Gegner
            # verteilt, aufgefuellt und aus Waenden geholt wurden - und nur fuer Bodengegner ab 5 Kacheln Fall.
            # Jetzt ganz am Ende, fuer jede Gegnerart ausser der Sirene: wer durch ein Loch (hoechstens 6 breit)
            # mindestens 4 Kacheln tief faellt, landet frei - 4 Spalten links/rechts, vom Boden bis 5 Kacheln darueber.
            import reach as _rs2, doors as _ds2, gates as _gs2
            mr2_ = _ds2._norm(_gs2.apply(m, L.get("_gl", []), reach=True))
            _rs2.analyse(mr2_, (start[0], start[1]), boss[0] - 8)
            sol2_ = lambda r, c: 0 <= r < TH_ and 0 <= c < TW_ and mr2_[r, c] in (1, 3)
            land2_ = set()
            for (x0, y0), nbs in _rs2.analyse.edges.items():
                for (x1, y1) in nbs:
                    if y1 - y0 < 4:
                        continue
                    a_ = b_ = x1
                    while a_ - 1 >= 0 and not sol2_(y0, a_ - 1):
                        a_ -= 1
                    while b_ + 1 < TW_ and not sol2_(y0, b_ + 1):
                        b_ += 1
                    if b_ - a_ + 1 <= 6:
                        land2_.add((x1, y1))
            keep2_ = []
            for sp_ in spawns:
                t_, x_, y_ = sp_
                if (t_ & 255) != 10:
                    c_ = x_ // 16 + 1
                    r_ = (y_ + 24) // 16
                    hit_ = [(lx, ly) for lx, ly in land2_ if abs(c_ - lx) <= 4 and ly - 5 <= r_ <= ly + 1]
                    if hit_:
                        print(f"  Gegner unter einem Schacht entfernt (Ende): Art {t_ & 255} bei Spalte {x_ // 16}, "
                              f"Zeile {y_ // 16} (Landung {hit_[0][0]}/{hit_[0][1]})")
                        continue
                keep2_.append(sp_)
            spawns = keep2_
        if n == 12:
            # 0.149 (Leistung, Messung: bis 58 von 500 Bildern verloren): die Arena des Kernwaechters im Kuehlschacht
            # (Spalten 160-197) bleibt frei von anderen Gegnern - Fledermaus-Funken, Geschuetz und Luftsaeule zugleich
            # waren zu viel. Kein Einbruch, Turrican ist der Massstab.
            n0_ = len(spawns)
            spawns = [s_ for s_ in spawns if not (160 * 16 <= s_[1] <= 197 * 16 and s_[2] >= 46 * 16)]   # x, y in Pixeln
            print(f"  Waechter-Arena 7-2 frei: {n0_ - len(spawns)} Gegner entfernt")
        if n in (11, 12):
            # 0.149 (soleil0815: "7-1 Steinwaechter + Krabbler, 7-2 Krabbler + Irrlicht + Fledermaeuse, Scanner deutlich
            # weniger"): Bit 7 = zweite Grafik (game.s). 7-1: jeder zweite Kriecher ist ein Krabbler. 7-2: zwei von drei
            # Fliegern sind Fledermaeuse, nur jeder dritte bleibt Scanner.
            k_ = 0; out_ = []; nd_ = 0
            for (a_, x_, y_) in sorted(spawns, key=lambda s_: s_[1]):
                if n == 11 and a_ == TYPES["drone"]:
                    nd_ += 1
                    if nd_ % 3 == 0 or nd_ > 24:     # 7-1: hoechstens 8 Scanner, gleichmaessig verteilt
                        continue
                    if sum(1 for s_ in out_ if s_[0] == TYPES["drone"]) >= 8:
                        continue
                if n == 11 and a_ == TYPES["goblin"]:
                    a_ = TYPES["beetle"]           # 0.151 (soleil0815: "die grossen Steinwaechter sehen zu gross aus, mir
                    out_.append((a_, x_, y_))      # reichen die kleinen"): an ihrer Stelle ein kleiner Steinwaechter
                    continue
                if n == 11 and a_ == TYPES["beetle"]:
                    k_ += 1
                    if k_ % 2 == 0:
                        a_ |= 0x80
                elif n == 12 and a_ == TYPES["drone"]:
                    k_ += 1
                    if k_ % 3 != 0:
                        a_ |= 0x80
                out_.append((a_, x_, y_))
            spawns = out_
            print(f"  7-x Gegner: " + ", ".join(f"{nm_} {sum(1 for s_ in spawns if s_[0] == v_)}" for nm_, v_ in
                  (("Kriecher", 1), ("Krabbler", 0x81), ("Waechter", 2), ("Geschuetz", 5), ("Scanner", 3), ("Fledermaus", 0x83))))
        if n in (11, 12):
            # 0.154 (soleil0815: "Steinwaechter haengen halb in der Luft und bewegen sich nicht, einer sitzt auf Stacheln"):
            # jeder Kriecher steht auf festem Boden ohne Stacheln - sonst eine Zeile tiefer/hoeher suchen oder weglassen
            out_ = []
            for (a_, x_, y_) in spawns:
                if (a_ & 0x7f) == TYPES["beetle"]:
                    cx_ = min(m.shape[1] - 1, (x_ + 8) // 16)
                    r0_ = y_ // 16
                    ok_ = None
                    for dr_ in (0, 1, -1, 2, -2, 3):
                        r_ = r0_ + dr_
                        if 0 <= r_ < m.shape[0] - 2 and m[r_, cx_] == 0 and m[r_ + 1, cx_] == 0 \
                                and m[r_ + 2, cx_] in (1, 3, 4, 5, 23):     # y = Oberkante, Kriecher 2 Kacheln hoch
                            ok_ = r_
                            break
                    if ok_ is None:
                        print(f"  Kriecher Spalte {cx_} Zeile {r0_}: kein Boden - entfernt")
                        continue
                    if ok_ != r0_:
                        print(f"  Kriecher Spalte {cx_}: Zeile {r0_} -> {ok_} (auf den Boden)")
                        y_ = ok_ * 16
                out_.append((a_, x_, y_))
            spawns = out_
        if L.get("bg") in ("lab", "reactor", "core") and L.get("mode") == 0:
            # 0.151 (soleil0815: "die Wachdrohnen haengen manchmal zu weit oben - ich habe keinen Schuss, der schraeg
            # schiesst; ueberall pruefen, wo es Wachdrohnen gibt"): die Scannerdrohne gleitet auf ihrer Hoehe - sie
            # schwebt jetzt immer 3 Kacheln ueber dem Boden darunter, in Hoehe des Gewehrs (stehend zu treffen)
            out_ = []; mv_ = 0
            for (a_, x_, y_) in spawns:
                if a_ == TYPES["drone"]:
                    cx_ = min(m.shape[1] - 1, (x_ + 16) // 16)
                    r_ = max(0, y_ // 16)
                    while r_ < m.shape[0] and m[r_, cx_] == 0:
                        r_ += 1
                    # 0.153 (soleil0815: "jetzt hast du einige zu weit nach unten gesetzt"): nur Drohnen, die hoeher als
                    # 5 Kacheln ueber dem Boden schweben, kommen herunter - auf 5 Kacheln (im Sprung zu treffen, nicht
                    # im Weg), und hoechstens 4 Kacheln tiefer als geplant (ueber Gruben nicht hinab in die Grube)
                    # 0.153: soleil0815 meinte EINE Drohne - alle bleiben an ihrem geplanten Platz; hier nur melden,
                    # welche hoeher als 5 Kacheln ueber dem Boden schweben (Kandidaten zum Nachsehen)
                    if (r_ * 16 - y_) > 5 * 16:
                        mv_ += 1
                        print(f"    hoch: Drohne Spalte {x_ // 16}, Zeile {y_ // 16}, Boden {r_}")
                out_.append((a_, x_, y_))
            spawns = out_
            print(f"  Wachdrohnen hoeher als 5 Kacheln (unveraendert): {mv_}")
        t += [f"\tdc.w\t{a},{x},{y}" for a, x, y in spawns] + ["\tdc.w\t0", f"l{n}_pick:"]
        t += [f"\tdc.w\t{a},{x},{y}" for a, x, y in picks] + ["\tdc.w\t0"]
        lev_i += t
        evl = [f"l{n}_event:"]                 # 0.56: Ereignisse (Einsturz, Hinterhalt, Alarm, Verfolgung, Waechter)
        evs_ = list(L.get("events", []))
        if os.environ.get("TESTEV") and n == 1:     # Pruefstand: alle Ereignisarten gleich am Levelanfang
            evs_ = [("ambush", 8, 12, 22, 4), ("guard", 14, 18, 22, 26), ("guard", 40, 44, 22, 52, 3), ("chase", 20, 24, 22, 250, 900),] + evs_
        for ev in evs_:
            k_ = ev[0]
            if k_ == "collapse":
                _, a_, b_, r_ = ev
                row = (1, a_ * 16 + 8, r_ * 16 - 72, b_ * 16 + 8, r_ * 16 - 40, a_, b_, r_)
            elif k_ == "ambush":
                _, a_, b_, r_, n_ = ev
                row = (2, a_ * 16, r_ * 16 - 110, b_ * 16 + 16, r_ * 16 - 30, n_, 3, r_ * 16 - 60)
            elif k_ == "alarm":
                _, a_, b_, r0_, r1_ = ev
                row = (3, a_ * 16, r0_ * 16 - 20, b_ * 16 + 16, r1_ * 16 - 30, 0, 0, 0)
            elif k_ == "secret":                 # 0.86: geheimer Raum (Spalten a..b, Zeilen r0..r1)
                _, a_, b_, r0_, r1_ = ev[:5]
                # 0.100: ausgeloest schon im Eingang (eine Spalte links/rechts) - der Scheinfels ist jetzt fest
                # 0.140: Bit 15 = gewoelbte Kammer (oberste Reihe nur die Mitte, hintere Ecke darunter bleibt Fels),
                # Bit 14 = hintere Ecke links
                fl_ = (0x8000 | (0x4000 if ev[5] else 0)) if len(ev) > 5 else 0
                row = (7, a_ * 16 - 16, r0_ * 16 - 48, b_ * 16 + 32, r1_ * 16, a_, b_, (r0_ << 8) | r1_ | fl_)
                if n in (11, 12):                # 0.151 (soleil0815: "Extraleben, obwohl ich nur auf die Wand gehopst bin"):
                    # in 7-x liegt die Kammer hinter einer rissigen Wand - Schatz erst, wenn der Held wirklich drin ist
                    # (Wand zerschossen), nicht schon oben auf der Wand oder davor
                    row = (7, a_ * 16, r0_ * 16 - 32, b_ * 16 + 8, r1_ * 16, a_, b_, (r0_ << 8) | r1_ | fl_)
            elif k_ == "trickle":                # 0.127: Engstelle im Ore Belt - Ausloeser, wenn sie rechts ins Bild kommt
                _, c_, t_, b_ = ev
                row = (9, c_ * 16 - 300, 0, c_ * 16 - 230, 4095, c_ * 16, t_ * 16, b_ * 16)
            elif k_ == "chase":
                _, a_, b_, r_, s_, e_ = ev
                print(f"  Feuerwand (Abschnitt-Nr. {n}): Ausloeser Spalte {a_}-{b_}, Bodenzeile {r_}, laeuft von x {s_} bis {e_}")   # 0.159: fuer den Durchspiel-Test
                row = (5, a_ * 16, r_ * 16 - 110, b_ * 16 + 16, r_ * 16 - 30, s_, e_, r_ * 16)
            else:
                _, a_, b_, r_, gx_ = ev[:5]
                gt_ = ev[5] if len(ev) > 5 else 5
                gy_ = r_ * 16 - {3: 70, 2: 32}.get(gt_, 24)
                if gt_ == 2 and L["mode"] == 0:          # 0.121: Waechter zu Fuss steht auf dem Boden an seiner Stelle
                    s_ = r_ - 6                          # 0.139: im niedrigen Gang (4 hoch) erst im Freien suchen
                    while L.get("hand") and s_ < r_ and m[s_, gx_] != 0:
                        s_ += 1
                    gr_ = min(ground_row(gx_, s_), ground_row(gx_ + 2, s_))
                    gy_ = gr_ * 16 - 32
                    print(f"  Zwischenboss (Waechter) bei Spalte {gx_}, Boden {gr_}")
                print(f"  Waechter Art {gt_}: Ausloeser Spalte {a_}-{b_}, Stelle {gx_}, y {gy_}")
                row = (6, a_ * 16, r_ * 16 - 110, b_ * 16 + 16, r_ * 16 - 30, gx_ * 16, gt_, gy_)
            if L["mode"] == 1:                 # 0.60 Flug: Ausloesebereich ueber die ganze Hoehe (der Gleiter ist frei)
                assert k_ != "chase", "Feuerwall gibt es im Fluglevel nicht (das Bild scrollt ohnehin)"
                row = (row[0], row[1], 0, row[3], LH_) + tuple(row[5:])
            evl.append("\tdc.w\t" + ",".join(str(v_) for v_ in row))
        lev_i += evl + ["\tdc.w\t0"]
        # 0.93: Kapseln und Sperren: Art, Spalte, Zeile, Laenge/Faehigkeit (Kapsel: Zeile = Boden darunter)
        GK = {"caps": 1, "memb": 2, "anchor": 3, "laser": 4, "door": 5, "kdoor": 6, "card": 7}
        if L.get("tal") == 1:                              # 0.125: nach dem Absturz ist alles weg - neu sammeln
            globals()["_ABACC"] = 0
        PREVAB.append(globals().get("_ABACC", 0))          # 0.96: Faehigkeiten aus den Leveln davor (auch nach Continue)
        for gt in L.get("gates", []):
            if gt[0] == "caps":
                globals()["_ABACC"] = globals().get("_ABACC", 0) | (1 << gt[3])
        # 0.151 (soleil0815: "die Haken haengen mitten in der Luft - physikalischer Nonsens, die duerfen nie in der Luft
        # haengen"): der Ankerring ist ein Deckenring (Halteplatte oben) - jeder Ring rueckt hinauf unter die Decke.
        # Liegt die Decke zu hoch fuer den Haken (Hand bis Ring hoechstens 208 Pixel), bricht der Bau ab.
        ga_ = []
        for gt in L.get("gates", []):
            if gt[0] == "anchor":
                x_, y_ = gt[1], gt[2]
                y0_ = y_
                while y_ > 0 and m[y_ - 1, x_] not in (1, 3, 4, 5, 23):
                    y_ -= 1
                fl_ = y0_ + 1
                while fl_ < m.shape[0] and m[fl_, x_] == 0:
                    fl_ += 1
                if y_ != y0_:
                    print(f"  Ankerring Spalte {x_}: Zeile {y0_} -> {y_} (unter die Decke), Boden {fl_}")
                assert (fl_ - y_) * 16 <= 15 * 16, f"Ankerring Spalte {x_}: Decke {y_} zu hoch ueber dem Boden {fl_}"
                gt = (gt[0], x_, y_) + tuple(gt[3:])
            ga_.append(gt)
        L["gates"] = ga_
        gl = [f"l{n}_gate:"]
        for gt in L.get("gates", []):
            gl.append(f"\tdc.w\t{GK[gt[0]]},{gt[1]},{gt[2]},{gt[3] if len(gt) > 3 else 0}")
        # 0.131: Mechaniken der letzten Abschnitte (mv.s): 8 broeckelnde Plattform (Laenge), 9 Aufwind (Hoehe, 3 breit),
        # 10 Deckenstampfer (Phase | Fallhoehe << 8), 11 Zeit-Schott (Hoehe | Phase << 8)
        for mc in L.get("mech", []):
            if mc[0] == "crumble":
                gl.append(f"\tdc.w\t8,{mc[1]},{mc[2]},{mc[3]}")
            elif mc[0] == "updraft":
                gl.append(f"\tdc.w\t9,{mc[1]},{mc[2]},{mc[3]}")
            elif mc[0] == "crusher":
                fl_ = mc[2] + 1
                while fl_ < m.shape[0] and m[fl_, mc[1]] not in (1, 3, 4, 5, 23):
                    fl_ += 1
                gl.append(f"\tdc.w\t10,{mc[1]},{mc[2]},{(mc[3] & 255) | ((fl_ - mc[2]) << 8)}")
            elif mc[0] == "shutter":
                gl.append(f"\tdc.w\t11,{mc[1]},{mc[2]},{mc[3] | ((mc[4] & 255) << 8)}")
        assert len(gl) <= 65, f"hoechstens 64 Sperren je Level (gdone, mv.s - 0.149: vorher 32): {len(gl) - 1}, " \
            f"{__import__('collections').Counter(g_[0] for g_ in L.get('gates', []))}"
        print(f"  Sperren und Mechaniken: {len(gl) - 1} (hoechstens 64)")
        lev_i += gl + ["\tdc.w\t0"]
        lev_i += [f"l{n}_deco:"] + [f"\tdc.w\t{a},{b},{c},{d},{e}" for (a, b, c, d, e) in DECOL] + ["\tdc.w\t0"]
        if L.get("_puz"):                         # 0.126: Raetsel des Tals (tal.s): Art, Spalte, Zeile, Gruppe, a, b
            PT_ = {"node": 1, "gate": 2, "rune": 3, "plate": 4, "rise": 5, "water": 6, "mirror": 7, "emit": 8,
                   "lock": 9, "lever": 10, "reset": 11, "block": 12, "stone": 13, "fake": 14,
                   "hint": 15}                     # 0.129: Wandbild-Zeichen (Reihenfolge wird je Spiel neu gewuerfelt)
            pl_ = [p_ for p_ in L["_puz"] if p_[0] in PT_]
            assert len(pl_) <= 40, "hoechstens 40 Raetselteile (tal.s NPUZ)"
            lev_i += [f"l{n}_puz:"] + [f"\tdc.w\t{PT_[k_]},{c_},{r_},{max(g_, 0) if g_ >= 0 else 15},{a_},{b_}" for (k_, c_, r_, g_, a_, b_) in pl_] + ["\tdc.w\t0"]
            lev_i += [f"l{n}_ptl:\tdc.b\t" + ",".join(str(v_) for v_ in L["_ptl"]), "\teven"]
        fires = []                            # 0.55: echte Flammen - ueber der Schmelze und auf Saeulenstuempfen
        for ty_ in range(1, TH_):
            for tx_ in range(TW_):
                # 0.65: keine frei stehenden Flammen mehr ueber der Schmelze (soleil0815: "sieht hilflos aus") -
                # die Schmelze leuchtet ohnehin; Flammen nur noch auf Saeulen (Level 1) und Schloten (Objekt "fire")
                if nb == 1 and m[ty_, tx_] == 7 and m[ty_ - 1, tx_] == 0:
                    fires.append((tx_ * 16, ty_ * 16 - 32))         # 0.68: Feuerschale auf der Saeule
        fires += [(tx_ * 16, ty_ * 16 - 32) for (k_, tx_, ty_) in objs_lvl if k_ == "fire"]   # 0.60: Flammen als Objekt
        # 0.68: Feuerduesen im Boden (Turrican-3-Art): Zuendflamme, dann schiesst eine Saeule hoch und verbrennt.
        # Nur auf breitem, festem Boden mit 4 Kacheln Luft darueber, nie in der Bossarena, mit Abstand.
        fires += hangf_                       # 0.98b: haengende Brenner schon vor den Kacheln bestimmt
        if L["mode"] == 0 and nb in (1, 4):
            gap_ = {1: 34, 3: 22, 4: 30}[nb]
            last_ = 12
            solid_g = lambda r, c: m[r, c] in (1, 3, 4, 5, 17)
            for tx_ in range(14, TW_ - 44):
                if tx_ - last_ < gap_:
                    continue
                for ty_ in range(5, TH_ - 1):
                    if solid_g(ty_, tx_) and solid_g(ty_, tx_ - 1) and solid_g(ty_, tx_ + 1) \
                            and all(m[ty_ - k, c] == 0 for k in range(1, 5) for c in (tx_ - 1, tx_, tx_ + 1)) \
                            and any(all(m[ty_ - k, c] in (1, 3, 4, 5, 17) for c in (tx_, tx_ + 1)) for k in (5, 6)):
                        # 0.95 (soleil0815): nur noch eine Flamme - darum nur unter niedriger Decke, die Flamme
                        # fuellt den Gang, man kann nicht darueber springen, sondern muss warten
                        fires.append((tx_ * 16, (ty_ * 16 - 64) | 0x8000))
                        last_ = tx_
                        break
        if L["mode"] == 0 and nb == 3 and hangf_:    # 0.100: Brenner mit Hebel brennen dauerhaft (Bit 13 der x-Koordinate)
            fires = [((x__ | 0x2000) if (x__, y__) in hangf_ and x__ in LEVX_ else x__, y__) for x__, y__ in fires]
        fires.sort(key=lambda f_: (f_[0] & 0x1fff, f_[1]))
        lev_i += [f"l{n}_fire:"] + [f"\tdc.w\t{x_},${y_ & 0xffff:04x}" for x_, y_ in fires[:400]] + ["\tdc.w\t-1"]
        print(f"  {len(fires)} Flammen, davon {sum(1 for f_ in fires if f_[1] & 0x8000)} Feuerduesen, {sum(1 for f_ in fires if f_[1] & 0x4000)} haengend")
        if L.get("zones"):                    # 0.54: Farbzonen - die Palette wandert mit dem Ort im Level
            import colorsys
            def tint_(c, tr):
                h_, s_, v_ = colorsys.rgb_to_hsv(*(np.array(c, float) / 255))
                r_ = colorsys.hsv_to_rgb((h_ + tr[0]) % 1, min(1, s_ * tr[1]), min(1, v_ * tr[2]))
                return tuple(int(round(x_ * 255)) for x_ in r_)
            base = [pal[i] for i in range(1, 32)]
            zp = [base]
            for (bx_, ftr, btr) in [z_[:3] for z_ in L["zones"]]:
                zp.append([tint_(c, ftr) if (i + 1) in (2, 3, 4, 5, 6, 9, 10, 11, 12) else (tint_(c, btr) if i + 1 >= 17 else c)
                           for i, c in enumerate(base)])
            zl = [f"l{n}_zone:\tdc.w\t{len(L['zones'])}," + ",".join(str(z_[0] * 16 + (1 if len(z_) > 3 else 0)) for z_ in L["zones"])]
            for zi in range(len(zp)):
                for st in range(8 if zi < len(zp) - 1 else 1):
                    a_, b_ = np.array(zp[zi], float), np.array(zp[min(zi + 1, len(zp) - 1)], float)
                    mix = a_ + (b_ - a_) * st / 8
                    zl.append("\tdc.w\t" + ",".join("%d,%d" % aga(tuple(int(v_) for v_ in c)) for c in mix))
            lev_i += zl
        if n == 1:           # Startinhalt der Copperliste
            open(f"{OUT}/cop.bin", "wb").write(cop)
            copsize = len(cop)
        assert len(cop) == copsize
        # Vorschau
        fdec = [decode(tb) for tb in fbytes]
        fparr = np.array(fpal, float)
        img = np.zeros((LH_, LW_, 3))
        for y in range(LH_):
            img[y] = sky[min(255, HUDH + int(y * 236 / LH_))] / 255
        for ty in range(TH_):
            for tx in range(TW_):
                i = fmapU[ty, tx]
                if i:
                    d = fdec[i]; mk = d > 0
                    img[ty * 16:ty * 16 + 16, tx * 16:tx * 16 + 16][mk] = fparr[d[mk] - 1] / 255
        Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(f"{OUT}/preview_level{n}.png")
        Image.fromarray((np.clip(np.where(bM[..., None], bC, 0.05), 0, 1) * 255).astype(np.uint8)).save(f"{OUT}/preview_bg{n}.png")
        print(f"  {len(spawns)} Gegner, {len(picks)} Objekte")
    with open(f"{OUT}/level.i", "w") as f:
        f.write(f"NLEVELS\tequ\t{len(LEVELS)}\nleveltab:\tdc.l\t" + ",".join(f"lvl{L['n']}" for L in LEVELS) + "\n")
        f.write("puztab:\tdc.l\t" + ",".join((f"l{L_['n']}_puz,l{L_['n']}_ptl" if L_.get("_puz") else "0,0") for L_ in LEVELS) + "\n")   # 0.126
        open(f"{OUT}/levelfiles.txt", "w").write("\n".join(          # 0.102: Leveldateien in Spielreihenfolge
            f"data{'' if L_.get('disk', 1) == 1 else L_.get('disk')}/L{L_['n']}.dat" for L_ in LEVELS) + "\n")
        cut_, k_ = [-1], 0                      # 0.102: Zwischensequenz nach jedem Boss eines Lauf-Levels
        for L_ in LEVELS:
            if L_.get("mode", 0) == 0 and not L_.get("noboss") and k_ < 3:
                cut_.append(k_); k_ += 1
            else:
                cut_.append(-1)
        for i_, L_ in enumerate(LEVELS):               # 0.125: Absturzbild (szene4) vor dem ersten Tal-Abschnitt
            if L_.get("tal") == 1:
                cut_[i_] = 3
            if L_["n"] == 11:                          # 0.131: Uebergangsbild (szene5) vor dem Turm
                cut_[i_] = 4
        f.write("lvcut:\tdc.b\t" + ",".join(str(v) for v in cut_) + "\n\teven\n")
        # 0.144 (soleil0815: "in 7-2 habe ich kein Schutzschild - wir waren doch im Valley"): in 7-1/7-2 hat man alles aus der
        # Kiste im Tal wieder - dazu gehoert der volle Schild (Bit 4); die Abschnittswahl/Testfassungen bekommen ihn jetzt auch
        PREVAB = [v | (16 if i_ in (10, 11) else 0) for i_, v in enumerate(PREVAB)]
        f.write("prevabil:\tdc.b\t" + ",".join(str(v) for v in PREVAB) + "\n\teven\n")      # 0.96
        _hx = vivid(hpal, 1.4, 1.14, 0.02) if VIVID else hpal         # 0.97: Roentgenbild des Helden im Laserzaun
        _xw = []
        for (r_, g_, b_) in _hx[:15]:
            L_ = 0.3 * r_ + 0.59 * g_ + 0.11 * b_
            c_ = (int(min(255, L_ * 0.6 + 90)), int(min(255, L_ * 0.3 + 200)), 255)   # hell leuchtend cyan-weiss
            hi_ = ((c_[0] >> 4) << 8) | ((c_[1] >> 4) << 4) | (c_[2] >> 4)
            lo_ = ((c_[0] & 15) << 8) | ((c_[1] & 15) << 4) | (c_[2] & 15)
            _xw += [hi_, lo_]
        f.write("hinttab:\tdc.l\t" + ",".join((f"hint{L['n']}" if L['n'] in HINTS else "0") for L in LEVELS) + "\n")
        for k_, v_ in HINTS.items():                  # 0.99: zwei Zellen je Byte (Diskette 1 war voll)
            f.write(f"hint{k_}:\n")
            v_ = list(v_) + [0] * (len(v_) & 1)
            pk_ = [(v_[i_] << 4) | v_[i_ + 1] for i_ in range(0, len(v_), 2)]
            assert max(v_) < 16
            for i_ in range(0, len(pk_), 32):
                f.write("\tdc.b\t" + ",".join(str(x_) for x_ in pk_[i_:i_ + 32]) + "\n")
        f.write("\teven\n")
        f.write("xraypal:\tdc.w\t" + ",".join(f"${v:04x}" for v in _xw) + "\n")
        f.write("\n".join(lev_i) + "\n")
    LW_, LH_, TW_, TH_ = MAXTW * 16, MAXTH * 16, MAXTW, MAXTH      # nur noch fuer die Puffergroessen
    MAXBGW = ((LW_ - 320) // 2 + 320) // 16 + 2
    MAXBGH = ((LH_ - GH) // 2 + GH + 15) // 16
    BOSS_Y = 24 * 16 - bossh                 # Lauf-Arenen: Boden immer in Zeile 24 (unabhaengig von der Kartengroesse)
    RBW = 48
    import flameshot
    import gemsprites as _gs                     # 0.69: Heldengeschosse aus soleil0815s Schuss-Blatt (Sprite 4, 16 x 5)
    with open(f"{OUT}/bul.i", "w") as f:
        def _rows(sh):
            out = []
            for y in range(sh.shape[0]):
                A = B = 0
                for x in range(16):
                    v = int(sh[y, x]); A |= (v & 1) << (31 - x); B |= ((v >> 1) & 1) << (31 - x)
                out.append(f"\tdc.l\t${A:08x},${B:08x}")
            return out
        lines = ["\tcnop\t0,4"]
        _bl = dict(_gs.bullets())                 # Kugel (ball) aus dem alten Schuss-Blatt
        import fx128 as _fx                       # 0.128: Bolzen, Rakete, Gleiterschuss aus soleil0815s neuen Blaettern
        _bl["bolt"] = _fx.hero_bolt(); _bl["missile"] = _fx.hero_missile(); _bl["fly"] = _fx.fly_bolt()
        for lab, key in (("bulgfx", "bolt"), ("bul_ball", "ball"), ("bul_rock", "missile"), ("bul_fly", "fly")):
            sh = _bl[key]
            lines += [f"{lab}:"] + _rows(sh) + [f"{lab}l:"] + _rows(sh[:, ::-1])
        f.write("\n".join(lines) + "\n")
    with open(f"{OUT}/laser.i", "w") as f:
        f.write(flameshot.asm())
    with open(f"{OUT}/consts.i", "w") as f:
        lc, loff = build_loadcop(hudpal)
        open(f"{OUT}/loadcop.bin", "wb").write(lc)
        # 0.158: Ladetexte gepackt (je Text ein LZSS-Stueck, davor Versatz-Tabelle) - set_loadmsg entpackt den
        # gezeigten Text nach ldtbuf. Spart rund 25 KB (Platz fuer die Sprachausgabe).
        import lzss
        _lt = build_ldtxt()
        _n = len(_lt) // (LDH * 44)
        assert _n * LDH * 44 == len(_lt)
        _pk = []
        for _i in range(_n):
            _r = _lt[_i * LDH * 44:(_i + 1) * LDH * 44]
            _p = lzss.pack(_r)
            assert lzss.unpack(_p, len(_r)) == _r
            _pk.append(_p + (b"\0" if len(_p) % 2 else b""))
        _o = 4 * _n
        _tab = b""
        for _p in _pk:
            _tab += struct.pack(">I", _o); _o += len(_p)
        open(f"{OUT}/ldtxt.bin", "wb").write(_tab + b"".join(_pk))
        print(f"  Ladetexte: {len(_lt)} -> {_o} Bytes gepackt")
        open(f"{OUT}/ldfade.bin", "wb").write(build_ldfade())
        f.write(f"LDH\tequ\t{LDH}\nGAMEY0\tequ\t0\nHUDY\tequ\t{GH}\n")
        coff.update(loff)
        for k, v in coff.items():
            f.write(f"{k}\tequ\t{v}\n")
        f.write("".join(f"MSGRC{i_}\tequ\t{c_}\n" for i_, c_ in enumerate(MSGROWC)) + "MSGBG\tequ\t115\nMSGOL\tequ\t124\n" + f"MSGPKN\tequ\t{len(MSGROWC_N)}\n")
        import screens
        _, scrpk = screens.build(OUT)
        # 0.59: Gegnergrafik, Meldungen und Heldengrafik liegen gepackt in data/gfx.dat statt ungepackt im
        # Programm (Diskette 1 war voll). Gleicher Speicherbedarf, das Programm wird beim Start damit gefuellt.
        import lzss
        gfxblob = b""; gpk = 0
        for nm_ in ("bobs", "msgs", "hero"):
            raw_ = open(f"{OUT}/{nm_}.bin", "rb").read()
            pk_ = lzss.pack(raw_)
            if len(pk_) % 2:
                pk_ += b"\0"
            assert lzss.unpack(pk_, len(raw_)) == raw_
            gfxblob += struct.pack(">II", len(raw_), len(pk_)) + pk_
            gpk = max(gpk, len(pk_))
            f.write(f"{nm_.upper()}SIZE\tequ\t{(len(raw_) + 7) & ~7}\n")
        # 0.101: Klaenge und Sprache ebenfalls gepackt in gfx.dat (Diskette 1 war voll) - als Differenzen
        # (Delta) gepackt, das Programm rechnet sie nach dem Laden zurueck. Zwei Teile (Ladepuffer).
        SFXN_ = [("shot", "shotsnd"), ("boom", "boomsnd"), ("pick", "picksnd"), ("tablet", "tabsnd"), ("clink", "clinksnd"),
                 ("efire", "efiresnd"), ("flame", "flamesnd"), ("jump", "jumpsnd"), ("land", "landsnd"),
                 ("hurt", "hurtsnd"), ("hit", "hitsnd"), ("power", "powsnd"), ("laser", "lassnd"), ("arc", "arcsnd"),
                 ("charge", "chargesnd"), ("poddock", "podsnd"),
                 ("warn", "warnsnd"), ("doom", "doomsnd"), ("core", "coresnd"), ("secret", "secretsnd"),
                 ("sboom", "sboomsnd"), ("ping", "pingsnd"), ("stonehit", "stonehsnd"), ("stonebrk", "stonebsnd"),
                 ("wshot", "wshotsnd"), ("rshot", "rshotsnd"), ("mshot", "mshotsnd"), ("bounce", "bouncesnd"),
                 ("scream", "screamsnd")]
        def _delta(b_):
            a_ = np.frombuffer(b_, np.int8).astype(np.int16)
            return (np.diff(np.concatenate([[0], a_])) & 0xff).astype(np.uint8).tobytes()
        sfx_ = b""
        for fn_, lb_ in SFXN_:
            d_ = open(f"{OUT}/{fn_}.bin", "rb").read()
            f.write(f"{lb_}\tequ\tsfxblk+{len(sfx_)}\n")
            sfx_ += d_ + (b"\0" if len(d_) % 2 else b"")
        sp_ = open(f"{OUT}/speech.bin", "rb").read()
        f.write(f"speechsnd\tequ\tsfxblk+{len(sfx_)}\n")
        all_ = sfx_ + sp_
        CH_ = 60000
        dall_ = _delta(all_)                     # Differenzen ueber alles (das Programm rechnet in einem Zug zurueck)
        chunks_ = [dall_[i_:i_ + CH_] for i_ in range(0, len(dall_), CH_)]
        assert len(chunks_) <= 4, len(chunks_)
        f.write(f"SFXSIZE\tequ\t{(len(all_) + 7) & ~7}\nSFXCH\tequ\t{CH_}\nSFXNCH\tequ\t{len(chunks_)}\n")
        for raw_ in chunks_:
            pk_ = lzss.pack(raw_)
            if len(pk_) % 2:
                pk_ += b"\0"
            assert lzss.unpack(pk_, len(raw_)) == raw_
            gfxblob += struct.pack(">II", len(raw_), len(pk_)) + pk_
            gpk = max(gpk, len(pk_))
        assert bytes((np.cumsum(np.frombuffer(dall_, np.uint8).astype(np.int64)) & 0xff).astype(np.uint8)) == all_
        print(f"  Klaenge und Sprache: {len(sfx_) + len(sp_)} Bytes, gepackt in gfx.dat")
        os.makedirs(f"{OUT}/data", exist_ok=True)
        open(f"{OUT}/data/gfx.dat", "wb").write(gfxblob)
        assert gpk <= max(LOADBUF, scrpk), ("gfx.dat: Segment groesser als der Ladepuffer", gpk, LOADBUF)
        f.write(f"LOADBUF\tequ\t{(max(LOADBUF, scrpk) + 15) & ~15}\n")
        f.write(f"COPSIZE\tequ\t{copsize}\nBGTILES_SIZE\tequ\t{maxbg * 128}\n")
        f.write(f"RBW\tequ\t{RBW}\nSTRIDE\tequ\t{RBW * 4}\nMOD1\tequ\t{RBW * 4 - 44}\nMOD2\tequ\t{RBW * 4 - 44}\n")
        # 0.59: keine festen Kartenmasse mehr - nur Hoechstwerte fuer die Puffer; die echten Werte stehen im Levelkopf
        f.write(f"MAXTW\tequ\t{TW_}\nMAXTH\tequ\t{TH_}\nMAXLH\tequ\t{LH_}\nGH\tequ\t{GH}\nHUDH\tequ\t{HUDH}\n")
        f.write(f"MAXBGW\tequ\t{MAXBGW}\nMAXBGH\tequ\t{MAXBGH}\nRBH\tequ\t{rbh}\n")
        f.write(f"PF1SIZE\tequ\t{LH_ * RBW * 4 + 2048}\nPF2SIZE\tequ\t{MAXBGH * 16 * RBW * 4 + 1024}\n")
        f.write(f"SPR_H\tequ\t{SPR_H}\nNFRAMES\tequ\t{nframes}\nDUCK_DY\tequ\t{DUCK_DY}\n")
        f.write(f"SPRBYTES\tequ\t{(SPR_H + 2) * 8}\nFRAMEBYTES\tequ\t{(SPR_H + 2) * 8 * 4}\n")
        # Arena: ARENA_X = Kartenbreite - 320 (je Level); Boss-Ausloeser und Laufbereich relativ dazu
        f.write(f"BOSS_Y\tequ\t{BOSS_Y}\nA_TRIG\tequ\t40\nA_XMIN\tequ\t96\nA_XMAX\tequ\t152\n")
        bp = BOSSPTS
        f.write(f"B1_MX\tequ\t{bp['BOSS1_MOUTH'][0]}\nB1_MY\tequ\t{bp['BOSS1_MOUTH'][1]}\nB1_GX\tequ\t{bp['BOSS1_GUN2'][0]}\nB1_GY\tequ\t{bp['BOSS1_GUN2'][1]}\n")
        f.write(f"B2_MX\tequ\t{bp['BOSS2_MOUTH'][0]}\nB2_MY\tequ\t{bp['BOSS2_MOUTH'][1]}\nB2_GX\tequ\t{bp['BOSS2_GUN_TOP'][0]}\nB2_GY\tequ\t{bp['BOSS2_GUN_TOP'][1]}\nB2_GDY\tequ\t{bp['BOSS2_GUN_BOTTOM'][1] - bp['BOSS2_GUN_TOP'][1]}\n")
        f.write(f"B3_MX\tequ\t{bp['BOSS3_MOUTH'][0]}\nB3_MY\tequ\t{bp['BOSS3_MOUTH'][1]}\nB3_GX\tequ\t{bp['BOSS3_GUN2'][0]}\nB3_GY\tequ\t{bp['BOSS3_GUN2'][1]}\n")
        f.write(f"SHOTLEN\tequ\t{len(build_shot())}\nBOOMLEN\tequ\t{len(build_boom())}\n")
        f.write(f"CLINKLEN\tequ\t{len(build_clink())}\n")
        f.write(f"WSHOTLEN\tequ\t{len(build_wshot())}\nRSHOTLEN\tequ\t{len(build_rshot())}\n"
                f"MSHOTLEN\tequ\t{len(build_mshot())}\nBOUNCELEN\tequ\t{len(build_bounce())}\n"
                f"SCREAMLEN\tequ\t{os.path.getsize(OUT + '/scream.bin')}\n")
        f.write(f"CHARGELEN\tequ\t{len(build_charge())}\nPODLEN\tequ\t{len(build_poddock())}\n")
        f.write(f"ARCLEN\tequ\t{os.path.getsize(OUT + '/arc.bin')}\n")
        f.write(f"WARNLEN\tequ\t{len(build_warn())}\nDOOMLEN\tequ\t{len(build_doom())}\nCORELEN\tequ\t{len(build_core())}\n")
        import sfxgem as _sg
        f.write(f"BSNDBUF\tequ\t{max(len(_sg.boss_blob(k_)) for k_ in _sg.BOSSFILE)}\nSECRETLEN\tequ\t{len(_sg.take('sfx_geheimraum', 0))}\nSBOOMLEN\tequ\t{len(build_sboom())}\n")
        f.write(f"PINGLEN\tequ\t{globals().get('PINGLEN_', 1494)}\n")
        f.write(f"STONEHLEN\tequ\t{len(build_stone(False))}\nSTONEBLEN\tequ\t{len(build_stone(True))}\n")
        import atmo as _at
        f.write(f"ATMOBUF\tequ\t{max(len(_at.blob(k_)) for k_ in (1, 3, 4))}\n")
        import mb139 as _mb2                                     # (GENONLY: Versaetze des anderen Abschnitts nachrechnen)
        for nb_, k0_ in ((11, "MB_WB"), (12, "MB_SN")):
            if k0_ not in globals().get("MBCST", {}):
                globals().setdefault("MBCST", {}).update(_mb2.blob(np.array(sprites2.FGPAL, float), enemies.bob_bytes, nb_)[1])
        for k_, v_ in globals().get("MBCST", {}).items():        # 0.139: Zwischenbosse 7-1/7-2 (musbufA)
            f.write(f"{k_}\tequ\t{v_}\n")
        for k_, v_ in globals().get("DECOCST", {}).items():      # 0.94: Deko im Musikpuffer A
            f.write(f"{k_}\tequ\t{v_}\n")
        for k_, v_ in globals().get("RBCST", {}).items():        # 0.103: Sperren im Musikpuffer B
            f.write(f"{k_}\tequ\t{v_}\n")
        f.write(f"HURTLEN\tequ\t{len(build_hurt())}\nHITLEN\tequ\t{len(build_hit())}\n")
        f.write(f"FLAMELEN\tequ\t{len(build_flame())}\n")
        f.write(f"EFIRELEN\tequ\t{len(build_efire())}\nJUMPLEN\tequ\t{len(build_jump())}\nLANDLEN\tequ\t{len(build_land())}\n")
        f.write(f"TABLEN\tequ\t{len(build_tablet())}\n")
        f.write(f"PICKLEN\tequ\t{len(build_pick())}\nPOWLEN\tequ\t{len(build_power())}\nLASLEN\tequ\t{len(build_laser())}\n")
        f.write(f"SCORE_X\tequ\t{enemies.SCORE_X}\nLIVES_X\tequ\t{enemies.LIVES_X}\nEN_X\tequ\t{enemies.EN_X}\n")
        f.write(f"MSG_X\tequ\t{enemies.MSG_X}\nMSG_W\tequ\t{enemies.MSG_W}\nBOMB_X\tequ\t{enemies.BOMB_X}\n")
        f.write(f"CRY_X\tequ\t{enemies.CRY_X}\n")
        f.write(f"DIGY\tequ\t{enemies.DIGY}\nDIGH\tequ\t{enemies.DIGH}\nSMY\tequ\t{enemies.SMY}\nSMH\tequ\t{enemies.SMH}\n")
        f.write(f"MSGY\tequ\t{enemies.MSGY}\nCELL\tequ\t{enemies.CELL}\nNGLYPH\tequ\t{enemies.NGLYPH}\nG_ARC\tequ\t{enemies.G_ARC}\nG_SHD\tequ\t{enemies.G_SHD}\nARC_X\tequ\t144\nSHD_X\tequ\t152\n")
        f.write(f"G_ENON\tequ\t{enemies.G_ENON}\nG_ENOFF\tequ\t{enemies.G_ENOFF}\nG_BOMB\tequ\t{enemies.G_BOMB}\nG_NOBOMB\tequ\t{enemies.G_NOBOMB}\n")
        for (n, do, mo, ww, h) in bobinfo:
            f.write(f"{n}_D\tequ\t{do}\n{n}_M\tequ\t{mo}\n")
        sizes = {}
        for (n, do, mo, ww, h) in bobinfo:
            sizes[n.rsplit("_", 1)[0]] = (ww, h)
        for k, (ww, h) in sizes.items():
            f.write(f"{k}_WW\tequ\t{ww}\n{k}_H\tequ\t{h}\n")
    if DETAIL_CMP:
        pal_ = np.array([(20, 16, 30)] + [tuple(c) for c in sprites2.FGPAL], np.uint8)
        hh = max(x[1].shape[0] for x in DETAIL_CMP); ww = sum(x[1].shape[1] * 2 + 8 for x in DETAIL_CMP)
        cv = np.zeros((hh, ww, 3), np.uint8) + 40; xx = 0
        for (_, b0, b1) in DETAIL_CMP:
            for im_ in (b0, b1):
                cv[:im_.shape[0], xx:xx + im_.shape[1]] = pal_[im_]; xx += im_.shape[1] + 2
            xx += 4
        Image.fromarray(cv).resize((ww * 3, hh * 3), Image.NEAREST).save(f"{OUT}/detail_cmp.png")
    print("fertig")


if __name__ == "__main__":
    main()
