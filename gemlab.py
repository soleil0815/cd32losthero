"""0.99: Level 3 "Deep Lab" aus soleil0815s Gemini-Blaettern (gfxsrc/labor_*.jpg).

Gleiche Schnittstelle wie gemworld.py / gemfoundry.py (tiles2 waehlt das Modul je Level ueber tiles2.GW):
  rock_tile      ROCK/CAVE = Laborwand (tuerkise Paneele mit Lichtleisten), Ober-/Unterkante und Seiten aus dem Boden-Blatt
  metal_tile     METAL = dieselbe Wand
  plat_tile      Gittersteg (Deko-Blatt)
  g_girder       Kabelstrang, g_pipe Rohr mit rotem Ventil, g_lamp Warnleuchte, g_cwall Lueftungsgitter
  stal_tile      herabhaengende Kabel, crys_tile Monitor, grass_tile Bodenluefter
  overhang_tile  Kabel unter den Decken und Tanks mit Praeparaten auf dem Boden (nicht fest)
  background     Laborhalle mit Regalen und Kabeln (RGB, nahtlos)
Indizes 1..15 = FGPAL mit den Laborfarben (2-4 Tuerkis, 7/8 Leuchtblau). Beim Stromausfall (dunkle Farbzone)
leuchten nur 7, 8, 13-15 weiter: Monitore, Tanks, Lichtleisten.
"""
import numpy as np
import pixconv
from PIL import Image
from scipy import ndimage
import sprites2
import gemworld
from gemworld import _img, _mag, periodic_x, periodic_xy

PAL = np.array(sprites2.FGPAL, float)
for _k, _c_ in {2: (12, 34, 44), 3: (20, 58, 66), 4: (34, 92, 96), 7: (16, 70, 130), 8: (110, 220, 255)}.items():
    PAL[_k - 1] = _c_
STEELI = (1, 2, 3, 4, 9, 10, 11, 15)
EDGEI = (1, 2, 3, 4, 9, 10, 11, 12, 15, 14)
DECOI = (1, 2, 3, 4, 9, 10, 11, 12, 15)
CABLEI = (1, 2, 3, 9, 10, 7, 13, 14, 15)
GLOWI = (1, 2, 3, 4, 7, 8, 15, 12, 9, 10)
_c = {}
B = "labor_boden.jpg"
D = "labor_deko.jpg"


def _to_idx_plain(rgb, allowed):
    P = PAL[np.array(allowed) - 1]
    w = np.array([0.3, 0.45, 0.25])
    d = (((rgb[..., None, :] - P) * w) ** 2).sum(-1)
    return np.array(allowed)[d.argmin(-1)]

def to_idx(rgb, allowed):
    """0.115: mit leichtem 2x2-Raster fuer Zwischentoene (pixconv) - nur fuer Bildflaechen (H x W x 3)."""
    if np.ndim(rgb) == 3 and min(np.shape(rgb)[:2]) >= 2:
        return pixconv.to_idx_dither(np.asarray(rgb, float), allowed, PAL, (0.3, 0.45, 0.25))
    return _to_idx_plain(rgb, allowed)


def flat(rgb, sigma=14):
    lum = rgb.mean(-1)
    big = ndimage.gaussian_filter(lum, sigma, mode="wrap")
    k = np.clip(lum.mean() / np.maximum(big, 1), 0.6, 1.6)
    return np.clip(rgb * k[..., None], 0, 255)


def crop(f, box, W, H, inset=0):
    """Ausschnitt -> (W x H) RGB und Deckmaske (Magenta = durchsichtig)."""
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


def _cache(k, fn):
    if k not in _c:
        _c[k] = fn()
    return _c[k]


def _fit16(ix, h=16, bottom=True):
    """Indexbild mittig in eine 16 x 16-Kachel (unten oder oben ausgerichtet)."""
    t = np.zeros((16, 16), int)
    hh, ww = ix.shape
    hh = min(hh, 16); ww = min(ww, 16)
    x0 = (16 - ww) // 2
    if bottom:
        t[16 - hh:, x0:x0 + ww] = ix[-hh:, :ww]
    else:
        t[:hh, x0:x0 + ww] = ix[:hh, :ww]
    return t


# ---------------------------------------------------------------- Wand
def wall_fill():
    """Paneelwand mit Lichtleisten, nahtlos 64 x 64 (vier Kacheln je Richtung)."""
    def mk():
        rgb, _ = crop(B, (657, 205, 1065, 610), 74, 74, inset=3)
        return to_idx(periodic_xy(flat(rgb * 1.08, 16), 64, 8), STEELI)
    return _cache("wfill", mk)


def wall_top():
    """Oberkante: Gitterrost mit Kante, Lichtleiste, Warnstreifen - 16 hoch, nahtlos 64 breit."""
    def mk():
        rgb, _ = crop(B, (0, 25, 873, 152), 140, 20)
        rgb = periodic_x(rgb, 128, 10)
        ix = to_idx(rgb * 1.05, EDGEI)[2:18]
        ix[0] = np.where(ix[0] > 0, 12, 0)
        return ix
    return _cache("wtop", mk)


def wall_bottom():
    """Unterkante: Platte mit Lichtleiste und Kabelbogen."""
    def mk():
        rgb, _ = crop(B, (247, 635, 1065, 745), 132, 18)
        ix = to_idx(periodic_x(rgb, 128, 4), EDGEI)[:16]
        ix[-1] = 1
        return ix
    return _cache("wbot", mk)


def wall_side(left):
    """Seitenkante (Stahlrahmen mit Rautenmuster), 16 breit, nahtlos 64 hoch. left: Rand links."""
    def mk():
        box = (0, 205, 132, 816) if left else (1180, 205, 1312, 816)
        rgb, _ = crop(B, box, 22, 102)
        rgb = np.swapaxes(periodic_x(np.swapaxes(rgb, 0, 1), 64, 12), 0, 1)
        ix = to_idx(rgb, EDGEI)
        ix = ix[:, :16] if left else ix[:, -16:]
        if left:
            ix[:, 0] = 1
        else:
            ix[:, -1] = 1
        return ix
    return _cache(("wside", left), mk)


def monitor():
    """Wandmonitor 32 x 32 (2 x 2 Kacheln) - leuchtet auch beim Stromausfall."""
    return _cache("mon", lambda: piece(D, (652, 55, 852, 210), 32, 26, GLOWI + (14, 13), outline=True, gain=1.1))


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
    f = wall_fill()
    # Monitore in grossen Wandflaechen (2 x 2 Kacheln, alle 22 Spalten / 12 Zeilen)
    wx, wy = (tx - 7) % 22, (ty - 4) % 12
    if wx < 2 and wy < 2:
        x0, y0 = tx - wx, ty - wy
        if all(at(x0 + i, y0 + j) in solids and at(x0 + i, y0 + j) in (1, 4, 5)
               for i in range(-1, 3) for j in range(-1, 3)):
            mon = monitor()
            t = np.zeros((32, 32), int); t[3:29] = mon
            base = f[(ty % 4) * 16:(ty % 4) * 16 + 16, (tx % 4) * 16:(tx % 4) * 16 + 16].copy()
            part = t[wy * 16:wy * 16 + 16, wx * 16:wx * 16 + 16]
            base[part > 0] = part[part > 0]
            return ("lmon", wx, wy, tx % 4, ty % 4), base, base > 0
    ix = f[(ty % 4) * 16:(ty % 4) * 16 + 16, (tx % 4) * 16:(tx % 4) * 16 + 16]
    flags, ix = _edge_mix(ix, at, tx, ty, solids, wall_top(), wall_bottom(), wall_side(True), wall_side(False))
    up0, dn0 = flags[0], flags[1]
    if up0:
        k = ("lwall_t", tx % (wall_top().shape[1] // 16)) + flags
    elif dn0:
        k = ("lwall_b", tx % (wall_bottom().shape[1] // 16)) + flags
    else:
        k = ("lwall", tx % 4, ty % 4) + flags
    return k, ix, ix > 0


def metal_tile(at, tx, ty, solids):
    k, ix, mk = rock_tile(at, tx, ty, 1, solids)
    return k, ix


# ---------------------------------------------------------------- Deko
def _catwalk():
    def mk():
        ix = piece(D, (600, 578, 1345, 660), 128, 16, DECOI + (5, 6), outline=True, gain=1.2)
        return ix[:, :16], ix[:, 40:72], ix[:, -16:]
    return _cache("cat", mk)


def plat_tile(tx, lend, rend):
    l, m, r = _catwalk()
    if lend:
        return ("lcat", "l"), l.copy()
    if rend:
        return ("lcat", "r"), r.copy()
    return ("lcat", tx % 2), m[:, (tx % 2) * 16:(tx % 2) * 16 + 16].copy()


def g_girder(odd):
    """Kabelstrang mit Schelle (senkrecht, 2 Kacheln Periode)."""
    def mk():
        ix = piece(D, (388, 40, 518, 360), 12, 32, CABLEI, outline=True, gain=1.3)
        t = np.zeros((32, 16), int); t[:, 2:14] = ix
        return t
    g = _cache("gird", mk)
    return ("lgird", odd), g[odd * 16:odd * 16 + 16].copy()


def g_pipe(joint):
    def mk():
        body = piece(D, (946, 170, 1300, 222), 48, 8, DECOI, outline=False, gain=1.25)
        t = np.zeros((16, 32), int); t[4:12] = body[:, 8:40]; t[3] = 1; t[12] = 1
        j = t[:, :16].copy()                       # Flansch statt Ventil (rote Ventile in der Luft wirkten verloren)
        j[2:14, 6:10] = 10; j[2:14, 6] = 1; j[2:14, 9] = 1; j[2, 6:10] = 1; j[13, 6:10] = 1; j[3:13, 7] = 11
        return t, j
    t, j = _cache("pipe", mk)
    if joint:
        return ("lpipe", "j"), j.copy()
    return ("lpipe", 0), t[:, :16].copy()


def g_lamp():
    """Rote Warnleuchte auf dem Boden."""
    return ("llamp",), _cache("lamp", lambda: _fit16(piece(D, (408, 462, 508, 586), 12, 14, (1, 9, 10, 11, 12, 13, 2), outline=True)))


def g_cwall(px, py):
    w = _cache("vent", lambda: np.concatenate([piece(D, (40, 467, 316, 599), 32, 16, DECOI, outline=True)] * 2, 0))
    return ("lvent", px, py), w[py:py + 16, px:px + 16].copy()


def stal_tile(var):
    """Herabhaengende Kabel mit Funken an den Enden (statt Tropfsteinen)."""
    def mk():
        rgb, al = crop(B, (247, 660, 1065, 790), 96, 16)
        ix = to_idx(rgb, CABLEI); ix[~al] = 0
        ix[0] = np.where(ix[0] > 0, 1, 0)
        return ix
    t = _cache("stal", mk)
    return ("lstal", var), t[:, var * 16 + 16:var * 16 + 32].copy()


def crys_tile(var):
    """Kleiner Monitor auf dem Boden (Kristall-Deko der Hoehle)."""
    t = _cache("smon", lambda: _fit16(piece(D, (652, 55, 852, 210), 16, 12, GLOWI + (13,), outline=True)))
    return ("lsmon", var), (t if var != 1 else t[:, ::-1]).copy()


def grass_tile(var):
    """Bodenluefter (statt Pilzen)."""
    t = _cache("svent", lambda: _fit16(piece(D, (40, 467, 316, 599), 16, 7, DECOI, outline=True)))
    return ("lsvent", 0), t.copy()


def pillar_tile(ty, top, bot):
    """Stuetze: Kabelstrang."""
    k, ix = g_girder(ty % 2)
    return ("lpill", ty % 2), ix


def g_crate():
    return gemworld.g_crate()


# Tank mit Praeparat (3 x 4 Kacheln, auf dem Boden, nicht fest) und Kabelbuendel unter Decken
def _tank():
    return _cache("tank", lambda: piece(D, (68, 40, 272, 400), 40, 64, GLOWI + (5, 6, 13), outline=True, gain=0.82))


def overhang_tile(at, tx, ty, solids):
    if at(tx, ty) != 0:
        return None
    # Tank: Fuss steht auf festem Boden, alle 31 Spalten, 3 breit x 4 hoch frei
    k_ = (tx - 9) % 31
    if k_ < 3:
        x0 = tx - k_
        for dy in range(0, 4):
            yb = ty + dy
            if at(tx, yb + 1) in solids and at(tx, yb + 1) in (1, 4, 5):
                if all(at(x0 + i, yb + 1) in solids for i in range(3)) and \
                   all(at(x0 + i, yb - j) == 0 for i in range(3) for j in range(4)) and \
                   all(at(x0 + i, yb - 4) == 0 for i in range(3)):
                    t = np.zeros((64, 48), int); t[:, 4:44] = _tank()
                    row = 3 - dy
                    return ("ltank", k_, row), t[row * 16:row * 16 + 16, k_ * 16:k_ * 16 + 16].copy()
                break
            if at(tx, yb) != 0:
                break
    # Kabelbuendel unter Decken (2 Kacheln), alle 17 Spalten
    if tx % 17 == 5:
        for k in (1, 2):
            a = at(tx, ty - k)
            if a in (1, 4, 5):
                if any(at(tx, ty + j) != 0 for j in range(0, 4)):
                    return None
                c = _cache("hcab", lambda: piece(D, (388, 40, 518, 360), 10, 32, CABLEI, outline=True, gain=1.2))
                t = np.zeros((32, 16), int); t[:, 3:13] = c
                return ("lcab", k), t[(k - 1) * 16:(k - 1) * 16 + 16].copy()
            if a != 0:
                return None
    return None


def deco_on_ground(ix, at, tx, ty, solids, key):
    return key, ix


# ---------------------------------------------------------------- Hintergrund
def background(W=480, H=624):
    """Laborhalle (Regale, Praeparate, Kabelstraenge), nahtlos W breit, dunkel und kuehl."""
    a = _img("labor_hintergrund.jpg")
    h0, w0 = a.shape[:2]
    s = H / h0
    a = a * 0.62
    lum = a.mean(-1, keepdims=True)
    a = a * 0.75 + lum * np.array([0.55, 0.95, 1.05]) * 0.25
    big = pixconv.resize(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (round(w0 * s), H)).astype(float)
    X0 = int(big.shape[1] * 0.08)
    big = np.concatenate([big[:, X0:], big[:, :X0]], 1)
    out = periodic_x(big, W, 40)
    out = ndimage.median_filter(out, size=(3, 3, 1))
    return np.clip(out, 0, 255) / 255.0


def __getattr__(name):
    """Alles, was das Labor nicht selbst hat (Stacheln, Schilder, Kisten ...), aus Level 1."""
    return getattr(gemworld, name)


# ---------------------------------------------------------------- Boss: Robo-Aal (soleil0815s Blatt boss3_roboaal.jpg)
# Der Aal liegt als U im Rahmen 144 x 96 (nutzbar x 8..135): Kopf unten links (blickt nach links), rechts ein
# senkrechtes Rumpfglied, oben der Schwanz mit Flosse (nach links). Bild 0: Maul zu, Bild 1: Maul offen mit
# leuchtendem Kern (Schwachpunkt), Bild 2 (nur Vorschau): beschaedigter Kopf.
BA = "boss3_roboaal.jpg"
EELI = (1, 2, 3, 4, 9, 10, 11, 12, 15, 8, 7, 14, 13)
BOSS4_MOUTH = (22, 70)          # Kern im offenen Maul (Spielkoordinaten im Rahmen, Treffer bei +14)
BOSS4_GUN2 = (112, 8)           # Auge des senkrechten Glieds: Zweitwaffe


def _eel_piece(box, W, H, rot=False, flip=False):
    rgb, al = crop(BA, box, W if not rot else H, H if not rot else W)
    ix = to_idx(rgb, EELI); ix[~al] = 0
    edge = al & ~ndimage.binary_erosion(al, np.ones((3, 3)), border_value=0)
    ix[edge] = 1
    if rot:
        ix = np.rot90(ix, 1)
    if flip:
        ix = ix[:, ::-1]
    return ix


def boss4(f=0):
    def mk(f_):
        t = np.zeros((96, 144), int)
        def put(ix, x, y):
            h, w = ix.shape
            sub = t[y:y + h, x:x + w]
            m = ix[:sub.shape[0], :sub.shape[1]] > 0
            sub[m] = ix[:sub.shape[0], :sub.shape[1]][m]
        put(_eel_piece((45, 540, 610, 760), 100, 39, flip=True), 10, 4)            # Schwanz oben
        put(_eel_piece((740, 310, 1265, 512), 30, 78, rot=True), 104, 12)         # senkrechtes Glied rechts
        if f_ == 1:
            put(_eel_piece((725, 25, 1310, 288), 118, 53), 10, 43)                 # Kopf, Maul offen
        elif f_ == 2:
            put(_eel_piece((45, 285, 625, 515), 116, 46), 10, 48)                  # Kopf beschaedigt
        else:
            put(_eel_piece((55, 25, 600, 255), 110, 46), 10, 48)                   # Kopf, Maul zu
        return t
    return _cache(("boss4", f), lambda: mk(f))


def zap(f):
    """Kugelblitz 16 x 16 (4 Bilder) aus soleil0815s Blatt - kreist um den Aal."""
    boxes = ((682, 600, 762, 680), (790, 560, 960, 720), (990, 550, 1170, 730), (1195, 570, 1340, 715))
    return _cache(("zap", f), lambda: _eel_piece(boxes[f % 4], 16, 16))
