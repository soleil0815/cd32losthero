"""0.83: Level 2 "Giesserei" aus soleil0815s Gemini-Blaettern (gfxsrc/giesserei_*.jpg).

Gleiche Schnittstelle wie gemworld.py (tiles2 waehlt das Modul je Level ueber tiles2.GW):
  rock_tile      ROCK = Stahlwand (genietete Platten), CAVE = Ofenmauer (Schamottsteine)
  metal_tile     METAL = Stahlwand
  plat_tile      Gittersteg
  g_girder       Krantraeger, g_pipe Dampfrohr/Ventil, g_lamp Kaefiglampe, g_cwall Schrottblock,
  g_spike        Schmelze (toedlich), g_crate Bonuskiste (aus Level 1)
  overhang_tile  Ketten mit Kranhaken unter Stahldecken
  background     Giesshalle (RGB, nahtlos)
Indizes 1..15 = FGPAL mit den Level-Farben 7/8 (Glut orange, Schmelze gelb).
"""
import numpy as np
import pixconv
from PIL import Image
from scipy import ndimage
import sprites2
import gemworld
from gemworld import _img, _mag, periodic_x, periodic_xy

PAL = np.array(sprites2.FGPAL, float)
PAL[6] = (170, 50, 14)          # Farbe 7: Glut (wie fgpal von Level 2)
PAL[7] = (255, 210, 90)         # Farbe 8: Schmelze hell
STEELI = (1, 2, 3, 4, 5, 9, 10, 11, 12, 8)
BRICKI = (1, 2, 3, 4, 5, 6, 7, 13, 14)
LAVAI = (2, 5, 6, 7, 8, 12, 13, 14)
METALI = (1, 2, 3, 4, 9, 10, 11, 12)
GLOWI = (1, 2, 3, 9, 10, 11, 12, 14, 6, 8)
_c = {}


def _to_idx_plain(rgb, allowed):
    P = PAL[np.array(allowed) - 1]
    w = np.array([0.35, 0.45, 0.2])
    d = (((rgb[..., None, :] - P) * w) ** 2).sum(-1)
    return np.array(allowed)[d.argmin(-1)]

def to_idx(rgb, allowed):
    """0.115: mit leichtem 2x2-Raster fuer Zwischentoene (pixconv) - nur fuer Bildflaechen (H x W x 3)."""
    if np.ndim(rgb) == 3 and min(np.shape(rgb)[:2]) >= 2:
        return pixconv.to_idx_dither(np.asarray(rgb, float), allowed, PAL, (0.35, 0.45, 0.2))
    return _to_idx_plain(rgb, allowed)


def _bgmask(c):
    """Magenta und das dunkle Lila hinter dem Boss gelten als durchsichtig."""
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    return _mag(c) | ((b > 100) & (r > 80) & (g < 70) & (b > g * 2.2) & (r > g * 1.8))


def flat(rgb, sigma=14):
    """Grosse Helligkeitsflecken ausgleichen (sonst sieht man das Muster sich wiederholen)."""
    lum = rgb.mean(-1)
    big = ndimage.gaussian_filter(lum, sigma, mode="wrap")
    k = np.clip(lum.mean() / np.maximum(big, 1), 0.6, 1.6)
    return np.clip(rgb * k[..., None], 0, 255)


def crop(f, box, W, H, inset=0):
    """Ausschnitt -> (W x H) RGB und Deckmaske (Magenta = durchsichtig)."""
    a = _img(f); x0, y0, x1, y1 = box
    c = a[y0 + inset:y1 - inset, x0 + inset:x1 - inset]; m = ~_bgmask(c)
    m = ndimage.binary_opening(m, np.ones((3, 3)))
    if (~m).any():
        idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
        c = c[idx[0], idx[1]]
    rgb = pixconv.resize(Image.fromarray(c.astype(np.uint8)), (W, H)).astype(float)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BOX)) > 110
    return rgb, al


def piece(f, box, W, H, allowed, outline=True, gain=1.0, inset=0):
    rgb, al = crop(f, box, W, H, inset)
    ix = to_idx(np.clip(rgb * gain, 0, 255), allowed); ix[~al] = 0
    if outline:
        edge = al & ~ndimage.binary_erosion(al, np.ones((3, 3)), border_value=0)
        ix[edge] = 1
    return ix


def _cache(k, fn):
    if k not in _c:
        _c[k] = fn()
    return _c[k]


# ---------------------------------------------------------------- Stahlwand (ROCK, METAL)
B = "giesserei_boden.jpg"
O = "giesserei_ofen.jpg"
D = "giesserei_deko.jpg"


def steel_fill():
    def mk():
        rgb, _ = crop(B, (837, 19, 1353, 548), 106, 106, inset=3)
        return to_idx(periodic_xy(flat(rgb, 18), 96, 10), STEELI)
    return _cache("sfill", mk)


def steel_top():
    """Oberkante: heller Rand + Warnstreifen, 16 hoch, nahtlos 64 breit."""
    def mk():
        rgb, _ = crop(B, (22, 19, 802, 135), 150, 22, inset=0)
        rgb = periodic_x(rgb, 128, 12)
        return to_idx(rgb, STEELI)[2:18]
    return _cache("stop", mk)


def steel_bottom():
    def mk():
        rgb, _ = crop(B, (710, 582, 1354, 748), 120, 31)
        ix = to_idx(periodic_x(rgb, 96, 12), STEELI)[15:31]
        ix[-1] = 1
        return ix
    return _cache("sbot", mk)


def steel_side(left):
    """Seitenkante, 16 breit, nahtlos 64 hoch. left: Wand liegt rechts (Rand links)."""
    def mk():
        box = (516, 278, 654, 748) if left else (22, 278, 172, 748)
        w0 = box[2] - box[0]
        W = round(w0 * 0.186)
        rgb, _ = crop(B, box, W, 76)
        rgb = np.swapaxes(periodic_x(np.swapaxes(rgb, 0, 1), 64, 12), 0, 1)
        ix = to_idx(rgb, STEELI)
        ix = ix[:, :16] if left else ix[:, -16:]
        if left:
            ix[:, 0] = 1
        else:
            ix[:, -1] = 1
        return ix
    return _cache(("sside", left), mk)


# ---------------------------------------------------------------- Ofenmauer (CAVE)
def brick_fill():
    """0.94 (soleil0815: "braun in braun, dreckig verpixelt"): saubere Schamottsteine statt verrauschtem Zuschnitt -
    helle Steine mit Lichtkante oben, Schatten unten, dunkle Fugen, versetzte Reihen; nahtlos 64 x 64."""
    def mk():
        ix = np.zeros((64, 64), np.int64)
        rng = np.random.default_rng(23)
        for row in range(8):
            y0 = row * 8
            off = 8 if row % 2 else 0
            for b in range(5):
                x0 = (b * 16 - off) % 64
                tone = rng.choice([3, 3, 4, 3, 4, 3])
                hi = tone + 1
                lo = tone - 1 if tone > 3 else 2
                for dx in range(16):
                    x = (x0 + dx) % 64
                    if dx == 15:
                        ix[y0:y0 + 8, x] = 1                     # senkrechte Fuge
                        continue
                    ix[y0, x] = 1                                # waagrechte Fuge
                    ix[y0 + 1, x] = hi
                    ix[y0 + 2:y0 + 6, x] = tone
                    ix[y0 + 6, x] = lo
                    ix[y0 + 7, x] = lo
                    if dx == 0:
                        ix[y0 + 1:y0 + 7, x] = hi if tone != 3 else 4
                    if dx == 14:
                        ix[y0 + 1:y0 + 8, x] = lo
                if rng.uniform() < 0.25:                         # wenige Russflecken / Risse, ruhig gesetzt
                    cx = (x0 + 3 + int(rng.integers(0, 9))) % 64
                    ix[y0 + 3, cx] = lo
                    ix[y0 + 4, (cx + 1) % 64] = lo
        return ix
    return _cache("bfill", mk)


def brick_top():
    """Oberkante der Ofenmauer: Stahlabdeckung wie bei den Stahlwaenden (ruhig, blaugrau - Abwechslung zum Stein)."""
    return steel_top()


def brick_side(left):
    def mk():
        f = brick_fill()
        ix = f[:, :16].copy() if left else f[:, -16:].copy()
        if left:
            ix[:, 0] = 1
            ix[:, 1] = np.where(ix[:, 1] > 2, 3, ix[:, 1])
        else:
            ix[:, -1] = 1
            ix[:, -2] = np.where(ix[:, -2] > 2, 3, ix[:, -2])
        return ix
    return _cache(("bside", left), mk)


def window():
    """Ofenfenster 32 x 48 (2 x 3 Kacheln) - glueht hinter dem Gitter."""
    return _cache("win", lambda: piece(O, (194, 278, 494, 749), 32, 48, BRICKI + (8, 12, 9, 10, 11), outline=False, gain=1.08))


def _edge_mix(ix, at, tx, ty, solids, top, bot, sideL, sideR):
    """Kanten auf eine Kachel legen (Ober-, Unterkante, Seiten)."""
    sol = lambda x, y: at(x, y) in solids
    up0, dn0 = not sol(tx, ty - 1), not sol(tx, ty + 1)
    lf, rt = not sol(tx - 1, ty), not sol(tx + 1, ty)
    py = (ty % 4) * 16
    ix = ix.copy()
    if lf:
        ix = np.where(sideL[py:py + 16] > 0, sideL[py:py + 16], ix)
    if rt:
        ix = np.where(sideR[py:py + 16] > 0, sideR[py:py + 16], ix)
    px = (tx % (top.shape[1] // 16)) * 16
    if up0:
        t = top[:, px:px + 16].copy()
        if lf:
            t[:, 0] = 1
        if rt:
            t[:, -1] = 1
        ix = t
    elif dn0:
        pb = (tx % (bot.shape[1] // 16)) * 16
        b = bot[:, pb:pb + 16].copy()
        if lf:
            b[:, 0] = 1
        if rt:
            b[:, -1] = 1
        ix = b
    return (up0, dn0, lf, rt), ix


def rock_tile(at, tx, ty, v, solids):
    if v == 5:                                       # Ofenmauer
        f = brick_fill()
        ix = f[(ty % 4) * 16:(ty % 4) * 16 + 16, (tx % 4) * 16:(tx % 4) * 16 + 16]
        # Ofenfenster in grossen Mauerflaechen (2 x 3 Kacheln, alle 24 Spalten / 14 Zeilen)
        wx, wy = (tx - 5) % 24, (ty - 3) % 14
        if wx < 2 and wy < 3:
            x0, y0 = tx - wx, ty - wy
            if all(at(x0 + i, y0 + j) == 5 for i in range(-1, 3) for j in range(-1, 4)):
                w = window()
                t = w[wy * 16:wy * 16 + 16, wx * 16:wx * 16 + 16]
                return ("fwin", wx, wy), t, t > 0
        flags, ix = _edge_mix(ix, at, tx, ty, solids, brick_top(), _brick_bot(), brick_side(True), brick_side(False))
        key = ("fbrick", tx % 4 if not (flags[0] or flags[1]) else tx % (brick_top().shape[1] // 16), ty % 4) + flags
        return key, ix, ix > 0
    f = steel_fill()
    P = f.shape[0] // 16
    ix = f[(ty % P) * 16:(ty % P) * 16 + 16, (tx % P) * 16:(tx % P) * 16 + 16]
    flags, ix = _edge_mix(ix, at, tx, ty, solids, steel_top(), steel_bottom(), steel_side(True), steel_side(False))
    up0, dn0 = flags[0], flags[1]
    if up0:
        k = ("fsteel_t", tx % (steel_top().shape[1] // 16)) + flags
    elif dn0:
        k = ("fsteel_b", tx % (steel_bottom().shape[1] // 16)) + flags
    else:
        k = ("fsteel", tx % P, ty % P if not (flags[2] or flags[3]) else ty % 4) + flags
    return k, ix, ix > 0


def _brick_bot():
    def mk():
        f = brick_fill()[48:64].copy()
        f = np.tile(f, (1, 1))
        f[-1] = 1
        f[-2] = np.where(f[-2] > 1, 2, f[-2])
        return f
    return _cache("bbot", mk)


def metal_tile(at, tx, ty, solids):
    k, ix, mk = rock_tile(at, tx, ty, 1, solids)
    return k, ix


# ---------------------------------------------------------------- Deko
def _catwalk():
    def mk():
        ix = piece(D, (42, 46, 1078, 187), 118, 16, METALI + (5,), outline=True, gain=1.4)
        mid = ix[:, 40:72]
        return ix[:, :16], mid, ix[:, -16:]
    return _cache("cat", mk)


def plat_tile(tx, lend, rend):
    l, m, r = _catwalk()
    if lend:
        return ("fcat", "l"), l.copy()
    if rend:
        return ("fcat", "r"), r.copy()
    return ("fcat", tx % 2), m[:, (tx % 2) * 16:(tx % 2) * 16 + 16].copy()


def g_girder(odd):
    def mk():
        ix = piece(D, (1204, 120, 1313, 399), 14, 36, METALI, outline=True, gain=1.35)
        rgb_ok = ix
        t = np.zeros((32, 16), int)
        t[:, 1:15] = np.concatenate([rgb_ok, rgb_ok], 0)[2:34]
        return t
    g = _cache("gird", mk)
    return ("fgird", odd), g[odd * 16:odd * 16 + 16].copy()


def g_pipe(joint):
    def mk():
        body = piece(D, (120, 272, 700, 338), 64, 9, METALI + (5,), outline=False, gain=1.3)
        body = body[:, 8:40]
        t = np.zeros((16, 32), int); t[4:13] = body; t[4] = 1; t[12] = 1
        v = piece(D, (819, 226, 1000, 352), 22, 15, METALI + (13, 7, 5), outline=True)
        j = t[:, :16].copy()
        sub = v[:, 3:19]
        j[1:16] = np.where(sub > 0, sub, j[1:16])
        return t, j
    t, j = _cache("pipe", mk)
    if joint:
        return ("fpipe", "j"), j.copy()
    return ("fpipe", 0), t[:, :16].copy()


def g_bpipe(kind):
    """0.98b: soleil0815s Brennerrohr (gfxsrc/brennerrohr.jpg) als feste Wand-Kacheln, 16 x 16:
    0 = Halterung an der Decke, 1 = Rohrstueck, 2 = Rohrstueck mit Schweissring."""
    def mk():
        f = "brennerrohr.jpg"
        out = []
        seg_rgb, seg_m = crop(f, (452, 250, 572, 345), 11, 16)
        ring_rgb, ring_m = crop(f, (452, 196, 572, 291), 11, 16)
        mnt_rgb, mnt_m = crop(f, (395, 40, 632, 168), 16, 9)
        allowed = METALI + (5, 6, 7, 13)
        for rgb, m, w in ((seg_rgb, seg_m, 11), (ring_rgb, ring_m, 11)):
            ix = to_idx(rgb, allowed); ix[~m] = 0
            t = np.zeros((16, 16), int); t[:, 2:2 + w] = ix
            t[:, 2] = np.where(t[:, 2] > 0, 1, 0); t[:, 1 + w] = np.where(t[:, 1 + w] > 0, 1, 0)   # Kontur
            out.append(t)
        mi = to_idx(mnt_rgb, allowed); mi[~mnt_m] = 0
        t0 = out[0].copy(); t0[0:9] = np.where(mi > 0, mi, t0[0:9])
        return [t0, out[0], out[1]]
    return _cache("bpipe", mk)[kind].copy()


def g_lamp():
    def mk():
        t = np.zeros((16, 16), int)
        ix = piece(D, (454, 374, 541, 588), 8, 16, GLOWI, outline=True, gain=1.15)
        t[:, 4:12] = ix
        return t
    return ("flamp",), _cache("lamp", mk).copy()


def g_cwall(px, py):
    w = _cache("scrap", lambda: piece(D, (68, 484, 303, 719), 32, 32, METALI + (5, 6), outline=True))
    return ("fscrap", px, py), w[py:py + 16, px:px + 16].copy()


def lava_strip():
    """Schmelze: gluehende Oberflaeche, toedlich (F_HURT)."""
    def mk():
        rgb, _ = crop(O, (709, 581, 1354, 749), 76, 20)
        ix = to_idx(periodic_x(rgb * 1.05, 64, 12), LAVAI)
        return ix[2:18]
    return _cache("lava", mk)


def spike_tile(tx):
    """Schmelzbecken-Kachel (4 Spalten-Varianten). 0.104 (soleil0815: "das Feuer ist schraeg - voll auffuellen"):
    keine abfallenden Raender mehr, das Becken ist bis an den Rand voll."""
    l = lava_strip()
    return ("flava", tx % 4), l[:, (tx % 4) * 16:(tx % 4) * 16 + 16].copy()


def g_crate():
    return gemworld.g_crate()


# Ketten mit Kranhaken unter Stahldecken (reine Deko, nicht fest)
def _chain():
    def mk():
        ch = piece(D, (789, 384, 856, 640), 6, 32, METALI, outline=True)
        hook = piece(D, (789, 640, 856, 734), 8, 13, METALI, outline=True)
        c = np.zeros((16, 16), int); c[:, 5:11] = ch[:16]
        h = np.zeros((16, 16), int); h[:3, 5:11] = ch[16:19]; h[3:16, 4:12] = hook
        return c, h
    return _cache("chain", mk)


def overhang_tile(at, tx, ty, solids):
    """Kette (3 Glieder-Kacheln + Haken) unter Stahldecken alle 23 Spalten, nur in freier Luft."""
    if at(tx, ty) != 0 or tx % 23 != 11:
        return None
    for k in range(1, 5):
        a = at(tx, ty - k)
        if a == 1:
            # Kette haengt k Kacheln unter der Decke; Laenge 4 (3 Kette + Haken), darunter Luft
            if k > 4:
                return None
            if any(at(tx, ty + j) != 0 for j in range(0, 5 - k + 2)):
                return None
            c, h = _chain()
            return (("fchain", k < 4), c.copy()) if k < 4 else (("fhook",), h.copy())
        if a != 0:
            return None
    return None


def deco_on_ground(ix, at, tx, ty, solids, key):
    return key, ix


# ---------------------------------------------------------------- Hintergrund
def background(W=480, H=624):
    """Giesshalle, nahtlos W breit. Mittig ausgeschnitten (Kraene, Ketten, Schmelze unten)."""
    a = _img("giesserei_hintergrund.jpg")
    h0, w0 = a.shape[:2]
    s = H / h0
    g_ = a.mean(-1, keepdims=True)
    a = (a * 0.8 + g_ * 0.2) * 0.5                  # deutlich dunkler: Stege und Figuren muessen sich abheben
    # 0.94: nicht mehr braun in braun - Rauch und Stahl kuehl blaugrau, nur Glut und Schmelze bleiben warm
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = a.mean(-1, keepdims=True)
    heat = np.clip((r - b) / (r + 1) * 1.6 - 0.35, 0, 1) * np.clip((lum[..., 0] - 28) / 40, 0, 1)
    cool = lum * np.array([0.62, 0.86, 1.32]) + np.array([2, 4, 10])
    yy = np.linspace(0, 1, a.shape[0])[:, None]
    heat = np.clip(heat + np.clip((yy - 0.55) * 1.6, 0, 0.6) * np.clip((r - b) / 40, 0, 1), 0, 1)   # unten waermer
    a = cool * (1 - heat[..., None]) * 0.85 + a * 1.25 * heat[..., None] + (a * 0.15) * (1 - heat[..., None])
    big = pixconv.resize(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (round(w0 * s), H)).astype(float)
    X0 = int(big.shape[1] * 0.18)
    big = np.concatenate([big[:, X0:], big[:, :X0]], 1)
    out = periodic_x(big, W, 40)
    out = ndimage.median_filter(out, size=(3, 3, 1))
    return np.clip(out, 0, 255) / 255.0


# ---------------------------------------------------------------- Boss: Schmelzkoloss
BOSS2_MOUTH = (50, 28)
BOSS2_GUN_TOP = (16, 38)
BOSS2_GUN_BOTTOM = (16, 68)


def boss2(f, H=112):
    """128 breit x H hoch, Bild 0 ruhig, Bild 1 Angriff (Maul offen, Kanonen gluehen)."""
    def mk():
        out = []
        for box in ((23, 23, 450, 456), (472, 23, 902, 456)):
            W = round(H * 427 / 433)
            ix = piece("boss2_schmelzkoloss.jpg", box, W, H, (1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14), outline=True)
            t = np.zeros((H, 128), int); t[:, (128 - W) // 2:(128 - W) // 2 + W] = ix
            out.append(t)
        return out
    return _cache(("boss2", H), mk)[f % 2]


def __getattr__(name):
    """Alles, was die Giesserei nicht selbst hat (Saeulen, Kristalle, Schilder ...), aus Level 1."""
    return getattr(gemworld, name)
