"""0.125: "Das Tal" - Lauf-Abschnitte nach dem Absturz, aus soleil0815s Gemini-Blaettern (gfxsrc/tal_*.jpg).

Gleiche Schnittstelle wie gemworld.py / gemlab.py (tiles2 waehlt das Modul je Level ueber tiles2.GW):
  rock_tile      ROCK/CAVE = Erde mit geschwungenen Schichten (Fuellblock aus tal_boden.jpg, Welle geglaettet),
                 Oberkante Gras mit Blumen, Unterkante Erdwelle, Seiten mit Moosrand
  metal_tile     METAL = heller Stein mit Moos (grosser Steinblock)
  plat_tile      Steinplatte mit Moos (Plattformen aus dem Blatt)
  pillar_tile    Steinsaeule
  overhang_tile  Wurzeln unter Decken, Blumenbuesche, Pilze und das Wrack des Gleiters (WRECK) auf dem Boden
  background     Tal mit Riesenpilzen, Fluss und schwebenden Felsen (Himmel bleibt frei: Copper-Verlauf)
Farben (Level-Eintraege 2, 3, 4, 7, 8): dunkle Erde, Erde/Steinschatten, heller Stein, dunkles und helles Gras.
"""
import numpy as np
import pixconv
from PIL import Image
from scipy import ndimage
import sprites2
import gemworld
from gemworld import _img, _mag, periodic_x, periodic_xy

FGPAL_TAL = {2: (58, 40, 30), 3: (128, 96, 64), 4: (204, 194, 156), 7: (46, 106, 40), 8: (124, 194, 66)}
PAL = np.array(sprites2.FGPAL, float)
for _k, _c_ in FGPAL_TAL.items():
    PAL[_k - 1] = _c_
EARTHI = (1, 2, 3, 5, 6)
GRASSI = (1, 2, 3, 5, 7, 8, 13, 14, 15, 12, 11)
STONEI = (1, 2, 3, 4, 6, 7, 8, 12)
DECOI = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15)
_c = {}
B = "tal_boden.jpg"
D = "tal_deko.jpg"
WRECK = None                 # (Spalte, Bodenzeile) - setzt der Levelbau (Wrack, darin die Kugel-Kapsel)


def _to_idx_plain(rgb, allowed):
    P = PAL[np.array(allowed) - 1]
    w = np.array([0.3, 0.45, 0.25])
    d = (((rgb[..., None, :] - P) * w) ** 2).sum(-1)
    return np.array(allowed)[d.argmin(-1)]


def to_idx(rgb, allowed):
    if np.ndim(rgb) == 3 and min(np.shape(rgb)[:2]) >= 2:
        return pixconv.to_idx_clean(np.asarray(rgb, float), allowed, PAL, (0.3, 0.45, 0.25))
    return _to_idx_plain(rgb, allowed)


def crop(f, box, W, H, inset=0):
    a = _img(f); x0, y0, x1, y1 = box
    c = a[y0 + inset:y1 - inset, x0 + inset:x1 - inset]; m = ~_mag(c)
    m = ndimage.binary_opening(m, np.ones((3, 3)))
    if (~m).any() and m.any():
        idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
        c = c[idx[0], idx[1]]
    rgb = pixconv.resize(Image.fromarray(c.astype(np.uint8)), (W, H)).astype(float)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BOX)) > 110
    return rgb, al


def piece(f, box, W, H, allowed, outline=True, gain=1.0, inset=0, keep=False):
    """keep: Seitenverhaeltnis behalten (unten mittig in W x H)."""
    if keep:
        a = _img(f); x0, y0, x1, y1 = box
        m = ~_mag(a[y0:y1, x0:x1])
        ys, xs = np.nonzero(ndimage.binary_opening(m, np.ones((3, 3))))
        box = (x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1)
        bw, bh = box[2] - box[0], box[3] - box[1]
        s = min(W / bw, H / bh)
        w2, h2 = max(2, round(bw * s)), max(2, round(bh * s))
        ix2 = piece(f, box, w2, h2, allowed, outline, gain)
        out = np.zeros((H, W), int)
        out[H - h2:, (W - w2) // 2:(W - w2) // 2 + w2] = ix2
        return out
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


# ---------------------------------------------------------------- Erde
def earth_fill():
    """Erde 64 x 64, nahtlos: die braunen Schichten aus soleil0815s Fuellblock (oben links, ohne den hellen Stein).
    soleil0815: "die Welle im Fuellblock selber glaetten" - die Schichten werden waagerecht geglaettet und nahtlos
    gemacht, damit sich beim Kacheln keine Stufen bilden."""
    def mk():
        rgb, _ = crop(B, (872, 30, 1150, 190), 128, 80, inset=2)
        rgb = ndimage.gaussian_filter(rgb, (0.6, 3.0, 0))          # Welle waagerecht weich
        rgb = periodic_xy(rgb, 64, 10)
        return to_idx(rgb * 1.02, EARTHI)
    return _cache("efill", mk)


def earth_top():
    """Oberkante: Gras mit Blumen ueber einer Erdkante, 16 hoch, nahtlos 64 breit."""
    def mk():
        rgb, al = crop(B, (0, 38, 728, 128), 192, 19)
        rgb = periodic_x(rgb, 128, 12)
        al = periodic_x(al.astype(float)[..., None], 128, 12)[..., 0] > 0.5
        ix = to_idx(rgb * 1.05, GRASSI)
        ix[~al] = 0
        ix = ix[1:17]
        ring = ndimage.binary_dilation(ix > 0, np.ones((3, 1))) & (ix == 0)
        ix[ring] = 1
        return ix
    return _cache("etop", mk)


def earth_bottom():
    """Unterkante (Decke von unten): geschwungene Erdwelle, 16 hoch, nahtlos 64 breit."""
    def mk():
        rgb, al = crop(B, (728, 405, 1456, 462), 160, 13)
        rgb = periodic_x(rgb, 128, 12)
        ix = np.zeros((16, 128), int)
        ix[:13] = to_idx(rgb, EARTHI + (4,))
        ix[13:] = to_idx(rgb[-3:], EARTHI)
        ix[-1] = 1
        return ix
    return _cache("ebot", mk)


def earth_side(left):
    """Seitenkante: Erde mit Moosrand (vom Steinbogen im Blatt), 16 breit, nahtlos 64 hoch."""
    def mk():
        f = earth_fill()
        moss, _ = crop(B, (608, 230, 634, 500), 6, 64)
        mi = to_idx(moss, (1, 7, 8))
        ix = f[:, :16].copy() if left else f[:, -16:].copy()
        if left:
            ix[:, 1:5] = mi[:, :4]; ix[:, 0] = 1
        else:
            ix[:, -5:-1] = mi[:, ::-1][:, :4]; ix[:, -1] = 1
        return ix
    return _cache(("eside", left), mk)


def _edge_mix(ix, at, tx, ty, solids, top, bot, sideL, sideR):
    sol = lambda x, y: at(x, y) in solids
    up0, dn0 = not sol(tx, ty - 1), not sol(tx, ty + 1)
    lf, rt = not sol(tx - 1, ty), not sol(tx + 1, ty)
    py = (ty % 4) * 16
    ix = ix.copy()
    if lf:
        ix = np.where(sideL[py:py + 16] > 0, sideL[py:py + 16], ix)
    if rt:
        ix = np.where(sideR[py:py + 16] > 0, sideR[py:py + 16], ix)
    if up0:
        px = (tx % (top.shape[1] // 16)) * 16
        t = top[:, px:px + 16].copy()
        t = np.where(t > 0, t, ix)                   # zwischen den Grashalmen die Erde darunter (kein Loch)
        if lf:
            t[:, 0] = np.where(t[:, 0] > 0, 1, 0)
        if rt:
            t[:, -1] = np.where(t[:, -1] > 0, 1, 0)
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
    f = earth_fill()
    ix = f[(ty % 4) * 16:(ty % 4) * 16 + 16, (tx % 4) * 16:(tx % 4) * 16 + 16]
    flags, ix = _edge_mix(ix, at, tx, ty, solids, earth_top(), earth_bottom(), earth_side(True), earth_side(False))
    up0, dn0 = flags[0], flags[1]
    if up0:
        k = ("tearth_t", tx % (earth_top().shape[1] // 16), ty % 4) + flags
    elif dn0:
        k = ("tearth_b", tx % (earth_bottom().shape[1] // 16)) + flags
    else:
        k = ("tearth", tx % 4, ty % 4) + flags
    return k, ix, ix > 0


# ---------------------------------------------------------------- Stein (METAL)
def stone_fill():
    """Heller Stein wie soleil0815s Steinbloecke, 64 x 64 nahtlos: grosse Quader (Fugen dunkel), oben links Licht.
    Die Bloecke im Blatt sind fast einfarbig - die Quaderteilung kommt hier dazu, sonst wirkt die Flaeche leer."""
    def mk():
        rng = np.random.default_rng(91)
        t = np.full((64, 64), 4, int)
        rows = [0, 22, 42]
        for ri, y0 in enumerate(rows):
            y1 = rows[ri + 1] if ri + 1 < len(rows) else 64
            off = (ri * 23) % 64
            xs = [off, (off + 30) % 64]
            for k in range(2):
                x0 = xs[k]
                w = (xs[(k + 1) % 2] - x0) % 64 or 64
                for y in range(y0, y1):
                    for x in range(w):
                        X = (x0 + x) % 64
                        if y == y0 or x == 0:
                            t[y, X] = 3                       # Fuge
                        elif y == y0 + 1 or x == 1:
                            t[y, X] = 6                       # Licht oben links
                        elif y == y1 - 1 or x == w - 1:
                            t[y, X] = 3 if rng.random() < 0.5 else 4
            for _ in range(10):                               # feine Risse und Flecken
                y = int(rng.integers(y0 + 3, y1 - 2)); x = int(rng.integers(0, 64))
                t[y, x] = 3
                if rng.random() < 0.5:
                    t[y, (x + 1) % 64] = 3
        return t
    return _cache("sfill", mk)


def metal_tile(at, tx, ty, solids):
    f = stone_fill()
    ix = f[(ty % 4) * 16:(ty % 4) * 16 + 16, (tx % 4) * 16:(tx % 4) * 16 + 16].copy()
    sol = lambda x, y: at(x, y) in solids
    up0, dn0, lf, rt = not sol(tx, ty - 1), not sol(tx, ty + 1), not sol(tx - 1, ty), not sol(tx + 1, ty)
    if up0:
        ix[0] = 1; ix[1] = 8; ix[2] = np.where(ix[2] % 2, 7, 8); ix[3] = 7      # Moos oben
    if dn0:
        ix[-1] = 1; ix[-2] = 3
    if lf:
        ix[:, 0] = 1; ix[:, 1] = np.where(np.arange(16) % 3, 4, 12)
    if rt:
        ix[:, -1] = 1; ix[:, -2] = 3
    return ("tstone", tx % 4, ty % 4, up0, dn0, lf, rt), ix


# ---------------------------------------------------------------- Plattform, Saeule
def _slab():
    def mk():
        ix = piece(B, (728, 597, 1090, 666), 96, 18, STONEI, outline=True, gain=1.05)[1:17]
        return ix[:, :16], ix[:, 32:64], ix[:, -16:]
    return _cache("slab", mk)


def plat_tile(tx, lend, rend):
    l, m, r = _slab()
    if lend:
        return ("tslab", "l"), l.copy()
    if rend:
        return ("tslab", "r"), r.copy()
    return ("tslab", tx % 2), m[:, (tx % 2) * 16:(tx % 2) * 16 + 16].copy()


def pillar_tile(ty, top, bot):
    def mk():
        ix = piece(B, (452, 214, 518, 520), 14, 64, STONEI, outline=True)
        t = np.zeros((64, 16), int); t[:, 1:15] = ix
        return t
    p = _cache("pill", mk)
    py = (ty % 4) * 16
    return ("tpill", ty % 4), p[py:py + 16].copy()


def grass_tile(var):
    """kleiner Blumenbusch (statt Pilzen der Hoehle)"""
    t = _cache(("tgr",), lambda: piece(D, (12, 20, 500, 300), 16, 12, (1, 2, 7, 8, 13, 14, 15), keep=True, gain=1.15))
    out = np.zeros((16, 16), int); out[4:] = t
    return ("tgrass", var), (out if var != 1 else out[:, ::-1]).copy()


def crys_tile(var):
    """kleiner Pilz"""
    t = _cache(("tmsh",), lambda: piece(D, (565, 388, 686, 498), 14, 13, STONEI + (5, 6), keep=True))
    out = np.zeros((16, 16), int); out[3:, 1:15] = t
    return ("tmush", var), (out if var != 1 else out[:, ::-1]).copy()


def stal_tile(var):
    """Wurzeln, die von der Decke haengen"""
    return ("troot", var), _roots()[:, (var % 4) * 16:(var % 4) * 16 + 16].copy()


def _roots():
    def mk():
        rgb, al = crop(B, (728, 455, 1456, 535), 160, 18)
        ix = to_idx(rgb, (1, 2, 3, 5, 6, 7, 8)); ix[~al] = 0
        return ix[:16, :64]
    return _cache("roots", mk)


# ---------------------------------------------------------------- grosse Deko auf dem Boden (nicht fest)
def _bush():
    return _cache("bush", lambda: piece(D, (12, 20, 500, 300), 48, 32, (1, 2, 7, 8, 13, 14, 15, 12), keep=True, gain=1.15))


def _mushroom():
    return _cache("mush", lambda: piece(D, (740, 345, 882, 496), 32, 32, STONEI + (5, 6), keep=True))


def wreck():
    """Wrack des Gleiters (soleil0815s Blatt), 96 x 64 - hier findet der Held die Kugel."""
    return _cache("wreck", lambda: piece(D, (1110, 330, 1436, 596), 96, 64, (1, 2, 3, 9, 10, 11, 12, 13, 14, 6), keep=True, gain=1.35))


def _multi(at, tx, ty, solids, k_, W, H, img, tag):
    """Teil eines W x H Kacheln grossen Bildes, das unten auf festem Boden steht; k_ = Spalte im Bild."""
    x0 = tx - k_
    for dy in range(0, H):
        yb = ty + dy
        if at(tx, yb + 1) in solids:
            if all(at(x0 + i, yb + 1) in solids for i in range(W)) and \
               all(at(x0 + i, yb - j) == 0 for i in range(W) for j in range(H)):
                row = H - 1 - dy
                return (tag, k_, row), img[row * 16:row * 16 + 16, k_ * 16:k_ * 16 + 16].copy()
            return None
        if at(tx, yb) != 0:
            return None
    return None


def overhang_tile(at, tx, ty, solids):
    if at(tx, ty) != 0:
        return None
    if WRECK is not None and 0 <= tx - WRECK[0] < 6 and WRECK[1] - 4 <= ty < WRECK[1]:
        w = wreck()
        r_ = _multi(at, tx, ty, solids, tx - WRECK[0], 6, 4, w, "twreck")
        if r_:
            return r_
    k_ = (tx - 5) % 23
    if k_ < 3:
        r_ = _multi(at, tx, ty, solids, k_, 3, 2, _bush(), "tbush")
        if r_:
            return r_
    k_ = (tx - 16) % 29
    if k_ < 2:
        r_ = _multi(at, tx, ty, solids, k_, 2, 2, _mushroom(), "tmushb")
        if r_:
            return r_
    if tx % 13 == 4:                                   # Wurzeln unter Decken
        a = at(tx, ty - 1)
        if a in (1, 5) and all(at(tx, ty + j) == 0 for j in range(0, 4)):
            return stal_tile(tx // 13)
    return None


def spike_tile(tx):
    """Hakengruben und Mulden im Tal: ein Bach (Wasser mit hellen Wellen) statt Stahldornen - wer hineinfaellt,
    nimmt Schaden wie an Stacheln."""
    t = np.full((16, 16), 10, int)
    t[8:] = 9
    ph = (tx * 5) % 16
    for x in range(16):
        y = 1 + int(round(1.2 * np.sin((x + ph) / 16 * 2 * np.pi)))
        t[:y, x] = 0
        t[y, x] = 12 if (x + ph) % 7 < 2 else 15
        t[y + 1, x] = 15
    for x in range(2, 16, 6):
        t[6 + (x // 6) % 3, (x + ph) % 16] = 15
    return ("twater", tx % 16), t


def crate(f):
    """Waffenkiste (0.125): soleil0815s Runenwuerfel, 32 x 32 als Gegnerbild (nur feste Farben). Bild 1 heller (Blinken)."""
    def mk():
        return piece(D, (1170, 18, 1408, 258), 30, 30, (1, 9, 10, 11, 12, 15), keep=True, gain=1.05)
    ix = _cache("crate", mk)
    out = np.zeros((32, 32), int); out[1:31, 1:31] = ix
    if f:
        out = np.vectorize({9: 10, 10: 11, 11: 12, 15: 12}.get)(out, out)
    return out


def door_frames():
    """Steintor (Ausgang des Abschnitts): zu, offen mit Lichtspalt - RGB und Maske je Bild (48 x 64)."""
    out = []
    for box in ((18, 346, 258, 646), (278, 346, 502, 646)):
        rgb, al = crop(D, box, 48, 64)
        out.append((rgb, al))
    return out


def deco_on_ground(ix, at, tx, ty, solids, key):
    return key, ix


# ---------------------------------------------------------------- Hintergrund
def background(W=384, H=320):
    """Tal (soleil0815s Bild): Berge, Riesenpilze, Fluss, schwebende Felsen. Der Himmel bleibt frei (Maske) - dort
    zeigt der Copper den Verlauf (sky_line). Rueckgabe RGB (0..1) und Maske."""
    a = _img("tal_hintergrund.jpg")
    h0, w0 = a.shape[:2]
    s = H / h0
    big = pixconv.resize(Image.fromarray(np.clip(a * 0.86, 0, 255).astype(np.uint8)), (round(w0 * s), H)).astype(float)
    X0 = int(big.shape[1] * 0.12)
    big = np.concatenate([big[:, X0:], big[:, :X0]], 1)
    out = periodic_x(big, W, 40)
    out = ndimage.median_filter(out, size=(3, 3, 1))
    r, g, b = out[..., 0], out[..., 1], out[..., 2]
    sky = (b > 150) & (np.abs(r - b) < 70) & (g > 150) & (np.mgrid[0:H, 0:W][0] < H * 0.55)
    sky = ndimage.binary_opening(sky, np.ones((3, 3)))
    return np.clip(out, 0, 255) / 255.0, ~sky


def sky_line(y):
    """Pastellhimmel: oben hellblau, zum Horizont rosa (0..255 Zeilen)."""
    t = min(1.0, y / 200)
    top, hor = np.array([150, 190, 225]), np.array([236, 206, 214])
    c = top * (1 - t) + hor * t
    return tuple(int(v) for v in c)


def __getattr__(name):
    """Alles, was das Tal nicht selbst hat (Stacheln, Schilder, Kisten ...), aus Level 1."""
    return getattr(gemworld, name)
