"""0.131: 7-1 "The Spire" aus soleil0815s Gemini-Blaettern (gfxsrc/g131_spire_*.jpg, g131_elemente.jpg).

Gleiche Schnittstelle wie gemlab.py (tiles2 waehlt das Modul je Level ueber tiles2.GW):
  rock_tile      ROCK/CAVE = blau-violettes Mauerwerk, Oberkante mit Messingleiste
  plat_tile      Steinsims (LEDGE), crumble_tiles() die broeckelnde Plattform (heil, gerissen)
  pillar_tile    Saeule mit Messingringen
  background     das Innere des Turms (RGB, nahtlos)
Farben: 2-4 Stein (blau-violett), 7/8 Messing.
"""
import numpy as np
import pixconv
from PIL import Image
from scipy import ndimage
import sprites2
import gemworld
from gemworld import _img, _mag, periodic_x, periodic_xy

FGPAL_SPIRE = {2: (34, 34, 78), 3: (62, 66, 132), 4: (108, 114, 196), 7: (138, 92, 30), 8: (246, 204, 92)}
PAL = np.array(sprites2.FGPAL, float)
for _k, _c_ in FGPAL_SPIRE.items():
    PAL[_k - 1] = _c_
STONEI = (1, 2, 3, 4, 9, 10)
EDGEI = (1, 2, 3, 4, 7, 8, 9, 10)
BRASSI = (1, 2, 7, 8, 14)
K = "g131_spire_kacheln.jpg"
_c = {}


def _cache(k, fn):
    if k not in _c:
        _c[k] = fn()
    return _c[k]


def to_idx(rgb, allowed):
    if np.ndim(rgb) == 3 and min(np.shape(rgb)[:2]) >= 2:
        return pixconv.to_idx_dither(np.asarray(rgb, float), allowed, PAL, (0.3, 0.45, 0.25))
    P = PAL[np.array(allowed) - 1]
    d = (((np.asarray(rgb)[..., None, :] - P) * np.array([0.3, 0.45, 0.25])) ** 2).sum(-1)
    return np.array(allowed)[d.argmin(-1)]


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


def piece(f, box, W, H, allowed, outline=True, gain=1.0, inset=0):
    rgb, al = crop(f, box, W, H, inset)
    ix = to_idx(np.clip(rgb * gain, 0, 255), allowed); ix[~al] = 0
    if outline:
        edge = al & ~ndimage.binary_erosion(al, np.ones((3, 3)), border_value=0)
        ix[edge] = 1
    return ix


# Bloecke im Blatt (je ~110 Pixel = 32 Spielpixel)
WALLB = [(259, 12, 370, 122), (388, 12, 499, 122), (500, 12, 611, 122), (628, 12, 739, 122),
         (755, 12, 862, 122), (882, 12, 991, 122)]
TOPB = [(260, 135, 370, 245), (387, 135, 498, 245), (500, 135, 611, 245), (627, 135, 740, 245),
        (755, 135, 862, 245), (882, 135, 991, 245), (1014, 135, 1122, 245)]


def _blocks(boxes, gain=1.0, allowed=STONEI):
    out = []
    for b in boxes:
        rgb, _ = crop(K, b, 32, 32, inset=3)
        out.append(to_idx(np.clip(rgb * gain, 0, 255), allowed))
    return out


def wall_fill():
    """Mauerwerk 64 x 64 aus vier Bloecken (etwas dunkler - der Hintergrund bleibt vorn lesbar)."""
    def mk():
        b = _blocks(WALLB, 0.9)
        t = np.zeros((64, 64), int)
        t[:32, :32] = b[0]; t[:32, 32:] = b[1]; t[32:, :32] = b[3]; t[32:, 32:] = b[4]
        return t
    return _cache("fill", mk)


def wall_top():
    """Oberkante: Messingleiste ueber dem Stein, 16 hoch, 128 breit (vier Bloecke aus TOP EDGE)."""
    def mk():
        b = _blocks(TOPB[:4], 1.0, EDGEI)
        ix = np.concatenate(b, 1)[:16]
        ix[0] = np.where(ix[0] > 0, 1, 0)
        return ix
    return _cache("top", mk)


def wall_bottom():
    """Unterkante: Stein mit dunkler Fuge, darunter eine duenne Messingleiste."""
    def mk():
        b = _blocks(WALLB[2:6], 0.85)
        ix = np.concatenate(b, 1)[16:]
        ix[-3] = 7; ix[-2] = 8; ix[-1] = 1
        return ix
    return _cache("bot", mk)


def wall_side(left):
    def mk():
        f = wall_fill()
        ix = (f[:, :16] if left else f[:, -16:]).copy()
        if left:
            ix[:, 0] = 1; ix[:, 1] = np.where(ix[:, 1] > 0, 2, 0)
        else:
            ix[:, -1] = 1; ix[:, -2] = np.where(ix[:, -2] > 0, 2, 0)
        return ix
    return _cache(("side", left), mk)


def _edge_mix(ix, at, tx, ty, solids):
    sol = lambda x, y: at(x, y) in solids
    up0, dn0 = not sol(tx, ty - 1), not sol(tx, ty + 1)
    lf, rt = not sol(tx - 1, ty), not sol(tx + 1, ty)
    py = (ty % 4) * 16
    ix = ix.copy()
    if lf:
        ix = wall_side(True)[py:py + 16].copy()
    if rt:
        ix = wall_side(False)[py:py + 16].copy()
    if up0:
        top = wall_top()
        px = (tx % (top.shape[1] // 16)) * 16
        ix = top[:, px:px + 16].copy()
    elif dn0:
        bot = wall_bottom()
        px = (tx % (bot.shape[1] // 16)) * 16
        ix = bot[:, px:px + 16].copy()
    if up0 or dn0:
        if lf:
            ix[:, 0] = 1
        if rt:
            ix[:, -1] = 1
    return (up0, dn0, lf, rt), ix


def rock_tile(at, tx, ty, v, solids):
    f = wall_fill()
    ix = f[(ty % 4) * 16:(ty % 4) * 16 + 16, (tx % 4) * 16:(tx % 4) * 16 + 16]
    flags, ix = _edge_mix(ix, at, tx, ty, solids)
    if flags[0]:
        k = ("swall_t", tx % 8) + flags
    elif flags[1]:
        k = ("swall_b", tx % 4) + flags
    else:
        k = ("swall", tx % 4, ty % 4) + flags
    return k, ix, ix > 0


def metal_tile(at, tx, ty, solids):
    k, ix, mk = rock_tile(at, tx, ty, 1, solids)
    return k, ix


# ---------------------------------------------------------------- Simse, Saeulen
def _ledge():
    def mk():
        ix = piece(K, (262, 647, 510, 733), 64, 22, EDGEI, outline=True, gain=1.05)
        return ix[:16]
    return _cache("ledge", mk)


def plat_tile(tx, lend, rend):
    l = _ledge()
    if lend:
        return ("sledge", "l"), l[:, :16].copy()
    if rend:
        return ("sledge", "r"), l[:, -16:].copy()
    return ("sledge", tx % 2), l[:, 16 + (tx % 2) * 16:32 + (tx % 2) * 16].copy()


def crumble_tiles():
    """0.131: broeckelnde Plattform je 3 Kacheln (l, m, r): heil und gerissen (16 hoch)."""
    def mk():
        a = piece(K, (263, 530, 510, 610), 48, 16, EDGEI, outline=True, gain=1.05)
        b = piece(K, (545, 530, 793, 610), 48, 16, EDGEI, outline=True, gain=1.0)
        return [a[:, i * 16:i * 16 + 16] for i in range(3)], [b[:, i * 16:i * 16 + 16] for i in range(3)]
    return _cache("crumble", mk)


def pillar_tile(ty, top, bot):
    def mk():
        ix = piece(K, (269, 379, 340, 499), 16, 28, EDGEI, outline=True)
        t = np.zeros((32, 16), int); t[2:30] = ix
        return t
    p = _cache("pill", mk)
    return ("spill", ty % 2), p[(ty % 2) * 16:(ty % 2) * 16 + 16].copy()


def g_girder(odd):
    k, ix = pillar_tile(odd, False, False)
    return ("sgird", odd), ix


def g_pipe(joint):
    """Messingleiste waagerecht (statt Rohr)."""
    def mk():
        ix = piece(K, (404, 288, 552, 327), 32, 8, BRASSI, outline=True)
        t = np.zeros((16, 32), int); t[4:12] = ix
        return t
    t = _cache("trim", mk)
    return ("strim", bool(joint)), t[:, :16].copy() if joint else t[:, 16:].copy()


def g_lamp():
    return ("slamp",), np.zeros((16, 16), int)


def g_cwall(px, py):
    f = wall_fill()
    return ("scw", px, py), f[py:py + 16, px:px + 16].copy()


def _rubble():
    def mk():
        ix = piece(K, (812, 517, 948, 616), 16, 12, STONEI, outline=True)
        t = np.zeros((16, 16), int); t[4:] = ix
        return t
    return _cache("rub", mk)


def stal_tile(var):
    return ("sstal", 0), np.zeros((16, 16), int)


def crys_tile(var):
    t = _rubble()
    return ("srub", var % 2), (t if var % 2 == 0 else t[:, ::-1]).copy()


def grass_tile(var):
    return crys_tile(var)


def g_crate():
    return gemworld.g_crate()


def overhang_tile(at, tx, ty, solids):
    return None


def deco_on_ground(ix, at, tx, ty, solids, key):
    return key, ix


# ---------------------------------------------------------------- Hintergrund
def background(W=384, H=624):
    """Das Innere des Turms (Ringe, Galerien, Licht von oben), nahtlos W breit, dunkel und kuehl."""
    a = _img("g131_spire_hintergrund.jpg") * 0.7
    h0, w0 = a.shape[:2]
    s = H / h0
    big = pixconv.resize(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (round(w0 * s), H)).astype(float)
    out = periodic_x(big, W, 48) if big.shape[1] >= W + 48 else periodic_x(np.concatenate([big, big], 1), W, 48)
    out = ndimage.median_filter(out, size=(3, 3, 1))
    return np.clip(out, 0, 255) / 255.0


def sky_line(y):
    t = min(1.0, y / 220)
    top, bot = np.array([10, 10, 30]), np.array([24, 22, 52])
    return tuple(int(v) for v in top * (1 - t) + bot * t)


def __getattr__(name):
    return getattr(gemworld, name)
