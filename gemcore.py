"""0.131: 7-2 "Nexus Core" aus soleil0815s Gemini-Blaettern (gfxsrc/g131_core_*.jpg).

Gleiche Schnittstelle wie gemspire.py:
  rock_tile      Wandplatten aus Geschuetzmetall mit glimmenden roten Fugen, Oberkante = Bodenplatte (FLOOR TOP)
  plat_tile      Gitterrost (GRATING)
  pillar_tile    senkrechtes Rohr
  background     das Maschinenherz (RGB, nahtlos)
Farben: 2-4 Geschuetzmetall, 7/8 Glutrot.
"""
import numpy as np
import pixconv
from PIL import Image
from scipy import ndimage
import sprites2
import gemworld
from gemworld import _img, _mag, periodic_x, periodic_xy

FGPAL_CORE = {2: (26, 26, 32), 3: (52, 54, 62), 4: (96, 98, 110), 7: (120, 22, 16), 8: (255, 76, 44)}
PAL = np.array(sprites2.FGPAL, float)
for _k, _c_ in FGPAL_CORE.items():
    PAL[_k - 1] = _c_
STONEI = (1, 2, 3, 4, 7, 9, 10)
EDGEI = (1, 2, 3, 4, 7, 8, 9, 10)
BRASSI = (1, 2, 3, 4, 7, 8, 9, 10)
K = "g131_core_kacheln.jpg"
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
WALLB = [(220, 44, 322, 143), (352, 44, 455, 143), (471, 44, 574, 143), (591, 44, 695, 143),
         (711, 44, 810, 143), (826, 44, 930, 143), (1044, 44, 1146, 143)]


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
        t[:32, :32] = b[0]; t[:32, 32:] = b[3]; t[32:, :32] = b[4]; t[32:, 32:] = b[6]
        return t
    return _cache("fill", mk)


def wall_top():
    """Oberkante: Bodenplatte (FLOOR TOP, vier gleiche Felder) - 16 hoch, 128 breit."""
    def mk():
        rgb, _ = crop(K, (471, 158, 1382, 255), 128, 16, inset=2)
        ix = to_idx(rgb * 1.05, EDGEI)
        ix[0] = 1
        return ix
    return _cache("top", mk)


def wall_bottom():
    """Unterkante: Stein mit dunkler Fuge, darunter eine duenne Messingleiste."""
    def mk():
        b = _blocks(WALLB[2:6], 0.85)
        ix = np.concatenate(b, 1)[16:]
        ix[-2] = 2; ix[-1] = 1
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
        k = ("cwall_t", tx % 8) + flags
    elif flags[1]:
        k = ("cwall_b", tx % 4) + flags
    else:
        k = ("cwall", tx % 4, ty % 4) + flags
    return k, ix, ix > 0


def metal_tile(at, tx, ty, solids):
    k, ix, mk = rock_tile(at, tx, ty, 1, solids)
    return k, ix


# ---------------------------------------------------------------- Simse, Saeulen
def _ledge():
    def mk():
        ix = piece(K, (220, 271, 456, 366), 64, 26, EDGEI, outline=True, gain=1.1)
        return np.concatenate([ix[:8], ix[-8:]], 0)
    return _cache("ledge", mk)


def plat_tile(tx, lend, rend):
    l = _ledge()
    if lend:
        return ("cgrat", "l"), l[:, :16].copy()
    if rend:
        return ("cgrat", "r"), l[:, -16:].copy()
    return ("cgrat", tx % 2), l[:, 16 + (tx % 2) * 16:32 + (tx % 2) * 16].copy()


def pillar_tile(ty, top, bot):
    """senkrechtes Rohr (das waagerechte Rohr aus dem Blatt, gedreht)."""
    def mk():
        ix = piece(K, (708, 410, 934, 447), 64, 10, BRASSI, outline=True, gain=1.1)
        t = np.zeros((32, 16), int); t[:, 3:13] = np.rot90(ix)[:32]
        return t
    p = _cache("pill", mk)
    return ("cpill", ty % 2), p[(ty % 2) * 16:(ty % 2) * 16 + 16].copy()


def g_girder(odd):
    k, ix = pillar_tile(odd, False, False)
    return ("cgird", odd), ix


def g_pipe(joint):
    """Rohr waagerecht (mit Ventil an den Stossstellen)."""
    def mk():
        a = piece(K, (708, 410, 934, 447), 32, 6, BRASSI, outline=True, gain=1.1)
        j = piece(K, (220, 380, 456, 468), 64, 24, BRASSI, outline=True, gain=1.1)
        t = np.zeros((16, 32), int); t[5:11] = a
        jj = np.zeros((16, 16), int); jj[:] = j[8:24, 24:40]
        return t, jj
    t, jj = _cache("pipe", mk)
    return ("cpipe", bool(joint)), jj.copy() if joint else t[:, :16].copy()


def g_lamp():
    return ("clamp",), np.zeros((16, 16), int)


def g_cwall(px, py):
    f = wall_fill()
    return ("ccw", px, py), f[py:py + 16, px:px + 16].copy()


def _rubble():
    def mk():
        ix = piece(K, (949, 484, 1026, 572), 14, 14, STONEI, outline=True)
        t = np.zeros((16, 16), int); t[2:, 1:15] = ix
        return t
    return _cache("rub", mk)


def stal_tile(var):
    return ("cstal", 0), np.zeros((16, 16), int)


def crys_tile(var):
    t = _rubble()
    return ("crub", var % 2), (t if var % 2 == 0 else t[:, ::-1]).copy()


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
    """Das Maschinenherz (Rohre, Kabel, das Skelett), nahtlos W breit."""
    a = _img("g131_core_hintergrund.jpg") * 0.9
    h0, w0 = a.shape[:2]
    s = H / h0
    big = pixconv.resize(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (round(w0 * s), H)).astype(float)
    out = periodic_x(big, W, 48) if big.shape[1] >= W + 48 else periodic_x(np.concatenate([big, big], 1), W, 48)
    out = ndimage.median_filter(out, size=(3, 3, 1))
    return np.clip(out, 0, 255) / 255.0


def sky_line(y):
    t = min(1.0, y / 220)
    top, bot = np.array([8, 8, 10]), np.array([20, 12, 12])
    return tuple(int(v) for v in top * (1 - t) + bot * t)


def __getattr__(name):
    return getattr(gemworld, name)


# ---------------------------------------------------------------- Endboss NEXUS HEART (soleil0815s Blatt g131_endboss.jpg)
# Je Bild 128 x 96: das Herz mit beiden Kanonen, freigestellt (die dunkle Maschinenwand des Blatts bleibt weg - im
# Spiel liegt dahinter der Hintergrund des Kerns). Bilder: 0 Ruhe (Kern zu), 1 Kern offen, 2 Angriff (Kanonen gluehen),
# 3 beschaedigt (Risse), 4 schwer beschaedigt (Funken), 5 Kern offen + Risse.
HB = "g131_endboss.jpg"
HCOLS = [6, 349, 691, 1033]
HROWS = [31, 289, 546]
HSEL = {0: (0, 0), 1: (0, 2), 2: (1, 1), 3: (2, 0), 4: (2, 1), 5: (1, 3)}
HEARTI = (1, 2, 3, 4, 7, 8, 9, 10, 11, 12, 13, 14)
BOSS6_MOUTH = (64, 46)        # Kern (Schwachpunkt) im Bild
BOSS6_GUN2 = (6, 66)          # Muendung der linken Kanone


def heart(f=0):
    def mk():
        r_, c_ = HSEL[f]
        x0, y0 = HCOLS[c_], HROWS[r_]
        a = _img(HB)[y0 + 4:y0 + 221, x0 + 4:x0 + 334].astype(float)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        # Form des Herzens (in allen Bildern an derselben Stelle): Herzkoerper als Vieleck, dazu beide Kanonen
        from PIL import ImageDraw
        mi = Image.new("L", (a.shape[1], a.shape[0]), 0)
        dr = ImageDraw.Draw(mi)
        dr.polygon([(98, 44), (138, 30), (169, 50), (200, 30), (240, 44), (258, 88), (244, 140), (206, 190),
                    (169, 208), (132, 190), (94, 140), (80, 88)], fill=255)
        m = np.asarray(mi) > 0
        # Kanonen als Walzen (stark gerundet) mit Arm zum Herzen
        dr.rounded_rectangle((1, 118, 72, 166), 20, fill=255)
        dr.rectangle((66, 126, 100, 152), fill=255)
        dr.rounded_rectangle((252, 118, 330, 166), 20, fill=255)
        dr.rectangle((230, 126, 258, 152), fill=255)
        m = np.asarray(mi) > 0
        m = ndimage.binary_fill_holes(m)
        ys, xs = np.nonzero(m)
        y0b = max(0, ys.min() - 2)
        a = a[y0b:]; m = m[y0b:]
        idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
        a = a[idx[0], idx[1]]
        H0, W0 = m.shape
        s = min(128 / W0, 96 / H0)
        w2, h2 = int(round(W0 * s)), int(round(H0 * s))
        rgb = pixconv.resize(Image.fromarray(np.clip(a * 1.25, 0, 255).astype(np.uint8)), (w2, h2)).astype(float)
        al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w2, h2), Image.BOX)) > 110
        ix = to_idx(rgb, HEARTI); ix[~al] = 0
        edge = al & ~ndimage.binary_erosion(al, np.ones((3, 3)), border_value=0)
        ix[edge] = 1
        t = np.zeros((96, 128), int)
        ox = (128 - w2) // 2
        t[96 - h2:, ox:ox + w2] = ix[:96, :128]
        return t
    return _cache(("heart", f), mk)


def heart_shot(k):
    """Geschosse 16 x 16: 0 Feuerkugel, 1 Blitz, 2 Drohne."""
    boxes = [(699, 682, 784, 766), (790, 682, 876, 766), (882, 682, 967, 766)]
    a = _img(HB)
    x0, y0, x1, y1 = boxes[k]
    c = a[y0 + 3:y1 - 3, x0 + 3:x1 - 3].astype(float)
    lum = c.mean(-1)
    m = lum > (60 if k != 2 else 45)
    rgb = pixconv.resize(Image.fromarray(np.clip(c * 1.2, 0, 255).astype(np.uint8)), (16, 16)).astype(float)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((16, 16), Image.BOX)) > 90
    ix = to_idx(rgb, HEARTI); ix[~al] = 0
    return ix


def crumble_tiles():
    """0.132: broeckelnde Platte (soleil0815s Reaktorblatt; die Risse gluehen hier in der Glutfarbe 7/8)."""
    import gemreactor
    return gemreactor.crumble_tiles()
