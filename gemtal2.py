"""0.126: "Das Tal" neu - ueberwucherte Ruinen, uralte Technik, Nebel, Ranken, Fackeln, cyan Runen.
soleil0815: "Was ist 'n das fuer 'ne Scheisse ... sieht aus wie Super Mario". Aus seinen neuen Blaettern:
  tal2_boden.jpg       Kacheln: Oberkante mit Ranken, Fuellbloecke (Mauerwerk), Raender mit Runen, Decke, Platten
  tal2_raetsel.jpg     Raetselteile: Runenblock (schiebbar), Druckplatte (im Blatt schraeg - hier flach neu gemalt),
                       Energieknoten aus/an, Hebel, vier Runenschalter, Spiegel, Lichtstrahl, Schloss, Tor, Steinplatte
  tal2_hintergrund.jpg Mond, Ruinen, tote Baeume, Nebel (Himmel frei: Copper-Verlauf)
  tal2_stimmung.jpg    Stimmungsbild - daraus Fackeln, Maschinen der alten Technik, Runentafeln
Gleiche Schnittstelle wie gemtal.py (tiles2.GW). Dazu puzzle_tiles(): die Kacheln der Raetsel (alle Zustaende).
Farben (Level-Eintraege): 2-4 Stein dunkel/mittel/hell (gruenlich grau), 5 Moos/Ranken, 7/8 pulsierendes Gold (benutzbare Teile).
"""
import numpy as np
import pixconv
from PIL import Image
from scipy import ndimage
import sprites2
import gemworld
from gemworld import _img, _mag, periodic_x, periodic_xy

FGPAL_TAL = {2: (34, 46, 44), 3: (62, 84, 76), 4: (110, 132, 120), 5: (84, 150, 66), 7: (150, 92, 22), 8: (255, 200, 76)}
# 0.127 (soleil0815: "alles grau in grau - man muss sehen, was man machen muss"): 7/8 sind im Tal das pulsierende Gold
# aller Dinge, mit denen man etwas tun kann (Knoten, Hebel, Bloecke, Platten, Spiegel, Sockel, Runensteine).
# Ranken und Moos deshalb in 5 (Moosgruen) und den Steinfarben - nie in 7/8.
PAL = np.array(sprites2.FGPAL, float)
for _k, _c_ in FGPAL_TAL.items():
    PAL[_k - 1] = _c_
STONEI = (1, 2, 3, 4, 9, 11)
VINEI = (1, 2, 3, 4, 5, 9, 11)
ALLI = (1, 2, 3, 4, 6, 9, 11, 12, 14, 15)
B = "tal2_boden.jpg"
R = "tal2_raetsel.jpg"
S = "tal2_stimmung.jpg"
_c = {}
WRECK = None


def _cache(k, fn):
    if k not in _c:
        _c[k] = fn()
    return _c[k]


def to_idx(rgb, allowed):
    if np.ndim(rgb) == 3 and min(np.shape(rgb)[:2]) >= 2:
        return pixconv.to_idx_clean(np.asarray(rgb, float), allowed, PAL, (0.3, 0.45, 0.25))
    P = PAL[np.array(allowed) - 1]
    d = (((np.asarray(rgb)[..., None, :] - P) * np.array([0.3, 0.45, 0.25])) ** 2).sum(-1)
    return np.array(allowed)[d.argmin(-1)]


def crop(f, box, W, H, inset=0, mag=True):
    a = _img(f); x0, y0, x1, y1 = box
    c = a[y0 + inset:y1 - inset, x0 + inset:x1 - inset]
    m = ~_mag(c) if mag else np.ones(c.shape[:2], bool)
    m = ndimage.binary_opening(m, np.ones((3, 3)))
    if (~m).any() and m.any():
        idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
        c = c[idx[0], idx[1]]
    rgb = pixconv.shrink(c, W, H)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BOX)) > 110
    return rgb, al


def piece(f, box, W, H, allowed, outline=True, gain=1.0, inset=0, mag=True):
    rgb, al = crop(f, box, W, H, inset, mag)
    ix = to_idx(np.clip(rgb * gain, 0, 255), allowed); ix[~al] = 0
    if outline:
        edge = al & ~ndimage.binary_erosion(al, np.ones((3, 3)), border_value=0)
        ix[edge] = 1
    return ix


# ---------------------------------------------------------------- Mauerwerk (ROCK/CAVE)
FILLB = [(190, 192, 358, 355), (372, 192, 540, 355), (554, 192, 722, 355),
         (736, 192, 904, 355), (918, 192, 1086, 355), (1100, 192, 1268, 355)]


def fill_blocks():
    """sechs Mauerwerk-Bloecke je 32 x 32 (soleil0815s Fuellbloecke, etwas abgedunkelt: Hintergrund bleibt vorn lesbar)"""
    def mk():
        out = []
        for b in FILLB:
            rgb, _ = crop(B, b, 32, 32, inset=4, mag=False)
            ix = to_idx(rgb * 0.92, (1, 2, 3, 4, 9, 11))
            out.append(ix)
        return out
    return _cache("fill", mk)


def top_strip():
    """Oberkante: Ranken ueber dem Stein, 16 hoch, nahtlos 96 breit (drei Stuecke aus dem Blatt)"""
    def mk():
        parts = []
        for b in ((190, 40, 358, 180), (372, 40, 540, 180), (554, 40, 722, 180)):
            rgb, al = crop(B, b, 34, 28)
            parts.append((rgb[:18, 1:33], al[:18, 1:33]))
        rgb = np.concatenate([p[0] for p in parts] + [parts[0][0]], 1)
        al = np.concatenate([p[1] for p in parts] + [parts[0][1]], 1).astype(float)
        rgb = periodic_x(rgb, 96, 12); al = periodic_x(al[..., None], 96, 12)[..., 0] > 0.5
        ix = to_idx(rgb * 1.05, VINEI); ix[~al] = 0
        ix = ix[1:17]
        ring = ndimage.binary_dilation(ix > 0, np.ones((3, 1))) & (ix == 0)
        ix[ring] = 1
        return ix
    return _cache("top", mk)


def bottom_strip():
    """Unterkante (Decke von unten): Steinkante mit Ranken, 16 hoch, nahtlos 64 breit"""
    def mk():
        parts = []
        for b in ((736, 26, 904, 176), (918, 26, 1086, 176)):
            rgb, al = crop(B, b, 34, 30)
            parts.append((rgb[8:26, 1:33], al[8:26, 1:33]))
        rgb = np.concatenate([p[0] for p in parts] + [parts[0][0]], 1)
        al = np.concatenate([p[1] for p in parts] + [parts[0][1]], 1).astype(float)
        rgb = periodic_x(rgb, 64, 12); al = periodic_x(al[..., None], 64, 12)[..., 0] > 0.5
        ix = to_idx(rgb, VINEI + (6,)); ix[~al] = 0
        return ix[:16]
    return _cache("bot", mk)


def side_strip(left):
    """Seitenrand mit Ranken (und Runen innen), 16 breit, nahtlos 48 hoch"""
    def mk():
        b = (6, 212, 150, 494) if left else (1306, 212, 1450, 494)
        rgb, al = crop(B, b, 28, 56)
        rgb = rgb[:, :16] if left else rgb[:, -16:]
        al = al[:, :16] if left else al[:, -16:]
        rgb = np.swapaxes(periodic_x(np.swapaxes(rgb, 0, 1), 48, 6), 0, 1)
        al = np.swapaxes(periodic_x(np.swapaxes(al.astype(float), 0, 1)[..., None], 48, 6)[..., 0], 0, 1) > 0.5
        ix = to_idx(rgb, VINEI + (15,)); ix[~al] = 0
        if left:
            ix[:, 0] = np.where(ix[:, 0] > 0, 1, 0)
        else:
            ix[:, -1] = np.where(ix[:, -1] > 0, 1, 0)
        return ix
    return _cache(("side", left), mk)


def rune_panel():
    """Runentafel aus dem Stimmungsbild (2 x 2 Kacheln) - sitzt im Mauerwerk"""
    return _cache("rpanel", lambda: piece(S, (198, 362, 308, 468), 32, 32, STONEI + (15, 12), outline=False, mag=False))


def _H(tx, ty, k=0):
    return (tx * 73856093 ^ ty * 19349663 ^ k * 83492791) & 0xffff


def rock_tile(at, tx, ty, v, solids):
    fb = fill_blocks()
    blk = fb[_H(tx // 2, ty // 2) % len(fb)]
    ix = blk[(ty % 2) * 16:(ty % 2) * 16 + 16, (tx % 2) * 16:(tx % 2) * 16 + 16].copy()
    sol = lambda x, y: at(x, y) in solids
    up0, dn0, lf, rt = not sol(tx, ty - 1), not sol(tx, ty + 1), not sol(tx - 1, ty), not sol(tx + 1, ty)
    rp = False
    if not (up0 or dn0 or lf or rt) and tx % 2 == 0 and ty % 2 == 0 and _H(tx, ty, 9) % 7 == 0:
        if all(sol(tx + i, ty + j) for i in (-1, 0, 1, 2) for j in (-1, 0, 1, 2)):
            rp = True
    if not (up0 or dn0 or lf or rt) and not rp and tx % 2 == 1 and ty % 2 == 1:
        if all(sol(tx - 1 + i, ty - 1 + j) for i in (-1, 0, 1, 2) for j in (-1, 0, 1, 2)) and _H(tx - 1, ty - 1, 9) % 7 == 0:
            rp = True
    if rp:
        p = rune_panel()
        ox, oy = (tx % 2) * 16, (ty % 2) * 16
        ix = p[oy:oy + 16, ox:ox + 16].copy()
        return ("trune", tx % 2, ty % 2), ix, ix > 0
    if lf:                                            # Seitenkante: Kontur, Licht von links oben, Ranke ab und zu
        ix[:, 0] = 1; ix[:, 1] = np.where(ix[:, 1] > 1, 4, ix[:, 1])
        if _H(tx, ty, 5) % 3 == 0:
            ys_ = np.arange(16); ix[ys_, 1 + (np.sin(ys_ / 3 + tx) > 0.3)] = 5   # 0.127: Ranke moosgruen (7/8 = Gold)
    if rt:
        ix[:, -1] = 1; ix[:, -2] = np.where(ix[:, -2] > 1, 2, ix[:, -2])
    top = top_strip(); bot = bottom_strip()
    if up0:
        px = (tx % 6) * 16
        t = top[:, px:px + 16].copy()
        t = np.where(t > 0, t, 0)
        under = ix.copy()
        t2 = np.where(t > 0, t, 0)
        t2[8:] = np.where(t2[8:] > 0, t2[8:], under[8:])      # unter den Ranken der Stein
        if lf:
            t2[:, 0] = np.where(t2[:, 0] > 0, 1, 0)
        if rt:
            t2[:, -1] = np.where(t2[:, -1] > 0, 1, 0)
        ix = t2
        k = ("ttop", tx % 6, _H(tx // 2, ty // 2) % 6, tx % 2, ty % 2, lf, rt, (_H(tx, ty, 5) % 3 == 0) if lf else 0)
    elif dn0:
        pb = (tx % 4) * 16
        b = bot[:, pb:pb + 16].copy()
        b[:8] = np.where(b[:8] > 0, b[:8], ix[:8])
        if lf:
            b[:, 0] = np.where(b[:, 0] > 0, 1, 0)
        if rt:
            b[:, -1] = np.where(b[:, -1] > 0, 1, 0)
        ix = b
        k = ("tbot", tx % 4, _H(tx // 2, ty // 2) % 6, tx % 2, ty % 2, lf, rt, (_H(tx, ty, 5) % 3 == 0) if lf else 0)
    else:
        k = ("tfill", _H(tx // 2, ty // 2) % 6, tx % 2, ty % 2, lf, rt, (_H(tx, ty, 5) % 3 == 0) if lf else 0)
    return k, ix, ix > 0


# ---------------------------------------------------------------- METAL = Mauer der alten Anlage (Tor, Bauwerk)
def metal_tile(at, tx, ty, solids):
    def mk():
        out = []
        for b in ((6, 554, 176, 716), (190, 554, 360, 716), (374, 554, 544, 716)):
            rgb, _ = crop(B, b, 32, 32, inset=3, mag=False)
            out.append(to_idx(rgb * 0.95, VINEI))
        return out
    fb = _cache("mfill", mk)
    blk = fb[_H(tx // 2, ty // 2, 3) % 3]
    ix = blk[(ty % 2) * 16:(ty % 2) * 16 + 16, (tx % 2) * 16:(tx % 2) * 16 + 16].copy()
    sol = lambda x, y: at(x, y) in solids
    up0, dn0, lf, rt = not sol(tx, ty - 1), not sol(tx, ty + 1), not sol(tx - 1, ty), not sol(tx + 1, ty)
    if up0:
        ix[0] = 1; ix[1] = np.where(ix[1] > 0, 4, 0)
    if dn0:
        ix[-1] = 1
    if lf:
        ix[:, 0] = 1
    if rt:
        ix[:, -1] = 1
    return ("tmasonry", _H(tx // 2, ty // 2, 3) % 3, tx % 2, ty % 2, up0, dn0, lf, rt), ix


# ---------------------------------------------------------------- Plattform, Saeule
def _slab():
    def mk():
        mid = piece(B, (600, 400, 846, 470), 48, 14, VINEI, outline=True)
        le = piece(B, (206, 396, 512, 470), 64, 16, VINEI, outline=True)
        ri = piece(B, (918, 396, 1090, 470), 36, 16, VINEI, outline=True)
        z = lambda a: np.pad(a, ((0, 16 - a.shape[0]), (0, 0)))
        return z(le[:, :16]), z(mid), z(ri[:, -16:])
    return _cache("slab", mk)


def plat_tile(tx, lend, rend):
    l, m, r = _slab()
    if lend:
        return ("tslab", "l"), l.copy()
    if rend:
        return ("tslab", "r"), r.copy()
    k = tx % 3
    return ("tslab", k), m[:, k * 16:k * 16 + 16].copy()


def pillar_tile(ty, top, bot):
    def mk():
        rgb, _ = crop(B, (1316, 574, 1410, 668), 14, 14, mag=False)
        t = np.zeros((16, 16), int); t[1:15, 1:15] = to_idx(rgb, STONEI); t[0, 1:15] = 1; t[15, 1:15] = 1
        t[:, 1] = 1; t[:, 14] = 1
        return t
    return ("tpill", 0), _cache("pill", mk).copy()


def grass_tile(var):
    """Rankenbusch auf dem Boden"""
    return ("tgr", var), _roots(True)[:, (var % 3) * 16:(var % 3) * 16 + 16].copy()


def crys_tile(var):
    return grass_tile(var + 1)


def stal_tile(var):
    """Ranken, die von der Decke haengen"""
    return ("troot", var), _roots(False)[:, (var % 4) * 16:(var % 4) * 16 + 16].copy()


def _roots(up):
    def mk():
        rgb, al = crop(B, (600, 466, 846, 540), 64, 20)
        ix = to_idx(rgb, (1, 2, 3, 5)); ix[~al] = 0
        ix = ix[2:18]
        if up:
            ix = ix[::-1]
        return ix
    return _cache(("roots", up), mk)


# ---------------------------------------------------------------- Deko: Fackeln, Maschinen der alten Technik
def torch():
    def mk():
        ix = piece(S, (558, 104, 600, 182), 14, 30, (1, 2, 3, 6, 9, 11, 12, 14), outline=False, mag=False)
        t = np.zeros((32, 16), int); t[1:31, 1:15] = ix
        bg = t == 0
        # Hintergrund aus dem Bild weg: nur Flamme, Halter und Glut behalten
        rgb, _ = crop(S, (558, 104, 600, 182), 14, 30, mag=False)
        lum = rgb.mean(-1); keep = (lum > 70) | (rgb[..., 0] - rgb[..., 2] > 40)
        keep = ndimage.binary_dilation(keep, np.ones((2, 2)))
        k2 = np.zeros((32, 16), bool); k2[1:31, 1:15] = keep
        t[~k2] = 0
        edge = ndimage.binary_dilation(t > 0) & (t == 0); t[edge] = 1
        return t
    return _cache("torch", mk)


def _multi(at, tx, ty, solids, k_, W, H, img, tag):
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


DECO_OFF = set()            # Zellen (Spalte, Zeile), auf denen keine Deko stehen darf (Raetselteile) - setzt gen.py


def overhang_tile(at, tx, ty, solids):
    if at(tx, ty) != 0 or (tx, ty) in DECO_OFF:
        return None
    if WRECK is not None and 0 <= tx - WRECK[0] < 6 and WRECK[1] - 4 <= ty < WRECK[1]:
        r_ = _multi(at, tx, ty, solids, tx - WRECK[0], 6, 4, wreck(), "twreck")
        if r_:
            return r_
    if any((tx + d, ty + e) in DECO_OFF for d in range(-3, 4) for e in range(-3, 3)):
        return None
    # 0.129 (soleil0815: "der Kasten hat die gleiche Farbe wie die Wand - da denke ich, da kann man nie langlaufen"):
    # der Maschinenkasten (ohne Aufgabe) ist raus
    if tx % 11 == 3:                                  # Fackel auf einem Stab (2 hoch) am Boden
        if at(tx, ty + 1) in solids and at(tx, ty - 1) == 0:
            return ("ttorch", 1), torch()[16:].copy()
        if at(tx, ty + 1) == 0 and at(tx, ty + 2) in solids:
            return ("ttorch", 0), torch()[:16].copy()
    return None                                       # 0.127: keine haengenden Ranken-Stuecke mehr (soleil0815: "einzelne Bloecke an der Decke")


def spike_tile(tx):
    """Wasser in Gruben und Becken (Schaden wie Stacheln): dunkles Gruen-Blau mit hellen Wellen"""
    t = np.full((16, 16), 9, int)
    t[6:] = 2
    ph = (tx * 5) % 16
    for x in range(16):
        y = 1 + int(round(1.2 * np.sin((x + ph) / 16 * 2 * np.pi)))
        t[:y, x] = 0
        t[y, x] = 15 if (x + ph) % 7 < 2 else 11
        t[y + 1, x] = 3
    return ("twater", tx % 16), t


def wreck():
    import gemtal
    return gemtal.wreck()


def crate(f):
    """Waffenkiste (0.129, soleil0815: "sieht aus wie ein Runenstein - kennzeichnen, dass es wie eine Waffenkiste
    aussieht"): soleil0815s rostige Bonuskiste mit gluehendem Kern (Blatt welt1_rest), 32 x 32, Bild 1 heller"""
    def mk():
        return piece("welt1_rest.jpg", (36, 44, 251, 267), 30, 30, (1, 9, 10, 11, 7, 8, 14), outline=True)
    ix = _cache("crate", mk)
    out = np.zeros((32, 32), int); out[2:32, 1:31] = ix          # steht auf dem Boden
    if f:
        out = np.vectorize({2: 3, 3: 4, 4: 11, 9: 11, 15: 12}.get)(out, out)
    return out


def door_frames():
    """Steintor (Ausgang des Abschnitts): zu, offen - RGB und Maske je Bild (48 x 64)"""
    out = []
    for box in ((24, 418, 342, 698), (380, 418, 716, 698)):
        rgb, al = crop(R, box, 48, 64)
        out.append((rgb, al))
    return out


def deco_on_ground(ix, at, tx, ty, solids, key):
    return key, ix


# ---------------------------------------------------------------- Raetselteile (alle Zustaende) -> 16 x 16 Indexbilder
P_IDS = ["BLOCK", "PLATE_UP", "PLATE_DN", "NODE0_T", "NODE0_B", "NODE1_T", "NODE1_B",
         "RUNE0_0", "RUNE0_1", "RUNE0_2", "RUNE0_3", "RUNE1_0", "RUNE1_1", "RUNE1_2", "RUNE1_3",
         "MIRROR_A", "MIRROR_B", "BEAM_H", "BEAM_V", "LOCK0", "LOCK1", "RISE", "WATER",
         "LEVER0", "LEVER1", "EMIT", "HINT_0", "HINT_1", "HINT_2", "HINT_3", "GATE_TL", "GATE_TR", "GATE_L", "GATE_R",
         "STONE_0", "STONE_1", "STONE_2", "STONE_3", "EMIT0", "FAKE"]        # 0.127: Runensteine, Quelle aus, Scheinwand
# Flags: 1 fest, 8 Schaden
P_FLAGS = {"BLOCK": 1, "PLATE_UP": 1, "PLATE_DN": 1, "RISE": 1, "EMIT": 1, "EMIT0": 1, "WATER": 8, "LOCK0": 1, "LOCK1": 1,
           "GATE_TL": 1, "GATE_TR": 1, "GATE_L": 1, "GATE_R": 1}
RUNECOL = (15, 15, 15, 15)         # 0.128: alle Zeichen gleich hell - man erkennt sie nur an der Form
# 0.128 (soleil0815: "keine Buchstaben" - vorher C, R, G): Bildzeichen Welle, Blitz, Auge, Sonne
GLYPHS = [["........", "..X...X.", ".X.X.X.X", "X...X...", "..X...X.", ".X.X.X.X", "X...X..."],    # 0 Welle
          ["....XX..", "...XX...", "..XX....", ".XXXXX..", "...XX...", "..XX....", ".XX....."],    # 1 Blitz
          ["........", "..XXXX..", ".X....X.", "X..XX..X", ".X....X.", "..XXXX..", "........"],    # 2 Auge
          ["...X....", ".X.X.X..", "..XXX...", "XXXXXXX.", "..XXX...", ".X.X.X..", "...X...."]]    # 3 Sonne
GLYNAME = ("WAVE", "BOLT", "EYE", "SUN")


def _floor16():
    return fill_blocks()[0][:16, :16]


def puzzle_tiles():
    def mk():
        T = {}
        # Runenblock (schiebbar): soleil0815s Wuerfel
        T["BLOCK"] = piece(R, (26, 28, 166, 180), 16, 16, (1, 2, 3, 4, 9, 11, 12, 15), outline=True)
        # Druckplatte flach (soleil0815: "im Blatt schraeg - flach von der Seite neu malen"): Steinboden, darauf eine Platte
        fl = _floor16().copy()
        up = fl.copy(); up[:5] = 0
        up[0, 2:14] = 1; up[1, 2:14] = 4; up[2, 2:14] = 3; up[3, 2:14] = 3; up[4, 1:15] = 1
        up[1:4, 1] = 1; up[1:4, 14] = 1
        up[5] = 1
        dn = fl.copy(); dn[:5] = 0
        dn[3, 2:14] = 1; dn[4, 1:15] = 15; dn[4, 1] = 1; dn[4, 14] = 1; dn[5] = 1
        dn[2, 4:12] = 15                      # Leuchten: gedrueckt
        T["PLATE_UP"], T["PLATE_DN"] = up, dn
        # Energieknoten (Saeule, 16 x 32): aus / an
        n0 = piece(R, (752, 20, 842, 188), 14, 30, (1, 2, 3, 4, 9, 11, 15), outline=True)
        n1 = piece(R, (912, 18, 1004, 188), 14, 30, (1, 2, 3, 4, 9, 11, 12, 15), outline=True)
        for k_, n_ in (("NODE0", n0), ("NODE1", n1)):
            t = np.zeros((32, 16), int); t[2:32, 1:15] = n_
            T[k_ + "_T"], T[k_ + "_B"] = t[:16], t[16:]
        # Runenschalter (rund, vier Farben): an = soleil0815s Bild, aus = dunkel (nur die Rune glimmt)
        rb = [(20, 262, 98, 348), (112, 262, 190, 348), (204, 262, 282, 348), (296, 262, 374, 348)]
        GLY = GLYPHS
        for i, b in enumerate(rb):
            base = piece(R, b, 14, 14, (1, 2, 3, 4, 9, 11), outline=True)
            gl = np.zeros((14, 14), bool)
            for y, row in enumerate(GLY[i]):
                for x, ch in enumerate(row):
                    if ch == "X":
                        gl[3 + y, 3 + x] = True
            t0 = np.zeros((16, 16), int); t0[2:16, 1:15] = base
            t0[2:16, 1:15][gl] = 2                   # aus: Rune als dunkle Kerbe
            t1 = t0.copy(); t1[2:16, 1:15][gl] = RUNECOL[i]
            T[f"RUNE1_{i}"], T[f"RUNE0_{i}"] = t1, t0
            # Wandhinweis: die Rune leuchtend auf dem Mauerwerk
            h = fill_blocks()[(i + 2) % 6][16:, :16].copy()
            msk = gl
            hh = h.copy(); hh[2:16, 1:15][ndimage.binary_dilation(msk) & ~msk] = 1
            hh[2:16, 1:15][msk] = RUNECOL[i]
            T[f"HINT_{i}"] = hh
        # Spiegel auf einem Steinfuss: / und \ (selbst gemalt - soleil0815s Spiegel stehen frontal)
        base = piece(R, (636, 300, 682, 356), 10, 6, STONEI, outline=True)
        for k_, d_ in (("MIRROR_A", 1), ("MIRROR_B", -1)):
            t = np.zeros((16, 16), int)
            t[10:16, 3:13] = base
            for s_ in range(11):
                x = 3 + s_ if d_ == -1 else 13 - s_
                y = s_
                if 0 <= y < 11:
                    t[y, x] = 12
                    if 0 <= x - d_ < 16:
                        t[y, x - d_ if d_ == 1 else x + 1] = 11
                    if y + 1 < 16:
                        t[y + 1, x] = 1
            T[k_] = t
        # Lichtstrahl waagerecht / senkrecht
        bh = np.zeros((16, 16), int); bh[6, :] = 15; bh[7, :] = 12; bh[8, :] = 12; bh[9, :] = 15
        T["BEAM_H"], T["BEAM_V"] = bh, bh.T.copy()
        # Schloss (Lichtempfaenger): aus / an
        T["LOCK0"] = piece(R, (1148, 248, 1262, 360), 16, 16, (1, 2, 3, 4, 9, 11), outline=True)
        T["LOCK1"] = piece(R, (1302, 248, 1418, 360), 16, 16, (1, 2, 3, 4, 9, 11, 12, 15), outline=True)
        # Strahlquelle: Runenblock mit leuchtendem Auge
        em = T["BLOCK"].copy(); em[5:11, 5:11] = 15; em[6:10, 6:10] = 12; em[5, 5] = em[5, 10] = em[10, 5] = em[10, 10] = 1
        T["EMIT"] = em
        # Hebeplattform (Steinplatte aus dem Blatt)
        sl = piece(R, (778, 540, 1032, 618), 48, 16, STONEI, outline=True)
        T["RISE"] = sl[:, 16:32].copy()
        T["RISE"][:, 0] = 1; T["RISE"][:, -1] = 1
        T["WATER"] = spike_tile(0)[1]
        # Hebel aus / an
        T["LEVER0"] = piece(R, (1142, 52, 1248, 168), 16, 16, (1, 2, 3, 4, 9, 11, 12), outline=True)
        T["LEVER1"] = T["LEVER0"][:, ::-1].copy()
        # Tor: Fluegel (oben mit Sturz-Kante) - 2 breit; dazu die Pfeiler des Rahmens
        g = piece(R, (24, 418, 342, 698), 64, 56, (1, 2, 3, 4, 9, 11, 12), outline=True)
        g2 = np.zeros((64, 64), int); g2[8:] = g
        T["GATE_TL"] = g2[16:32, 16:32].copy(); T["GATE_TR"] = g2[16:32, 32:48].copy()
        T["GATE_L"] = g2[32:48, 16:32].copy(); T["GATE_R"] = g2[32:48, 32:48].copy()
        # 0.127: Gold (7/8 pulsiert) an allem, was benutzt werden will - nach dem Benutzen kein Gold mehr
        def regold(t, frm, to):
            t = t.copy()
            for f_, g_ in zip(frm, to):
                t[t == f_] = g_
            return t
        T["BLOCK"] = regold(T["BLOCK"], (15, 4), (8, 8))
        T["EMIT"] = regold(T["EMIT"], (), ())
        up = T["PLATE_UP"].copy(); up[1, 2:14] = 8; up[2, 2:14] = 7; T["PLATE_UP"] = up
        T["NODE0_T"] = regold(T["NODE0_T"], (15, 4, 3), (8, 8, 7)); T["NODE0_B"] = regold(T["NODE0_B"], (15, 4, 3), (8, 8, 7))
        r0 = T["RUNE0_0"].copy()                  # 0.128: leerer Sockel ohne Zeichen - goldene Mulde in der Mitte
        r0[2:16, 1:15][3:10, 3:11] = np.where(r0[2:16, 1:15][3:10, 3:11] == 2, 3, r0[2:16, 1:15][3:10, 3:11])
        cav = r0[2:16, 1:15]
        cav[4:9, 4:10] = 1; cav[5:8, 5:9] = 2; cav[4, 4:10] = 8; cav[8, 4:10] = 7; cav[4:9, 4] = 8; cav[4:9, 9] = 7
        for i in range(4):
            T[f"RUNE0_{i}"] = r0.copy()
        for k_ in ("MIRROR_A", "MIRROR_B"):
            t = T[k_].copy(); t[10, 3:13] = np.where(t[10, 3:13] > 0, 8, 0); t[11, 3:13] = np.where(t[11, 3:13] > 0, 7, 0)
            T[k_] = t
        T["LEVER0"] = regold(T["LEVER0"], (12, 11, 4), (8, 7, 8))
        T["LOCK0"] = regold(T["LOCK0"], (11, 4), (7, 8))
        e0 = T["BLOCK"].copy(); e0[5:11, 5:11] = 2; e0[6:10, 6:10] = 7; e0[5, 5] = e0[5, 10] = e0[10, 5] = e0[10, 10] = 1
        T["EMIT0"] = e0                                  # Strahlquelle ohne Runenstein: dunkles Auge, goldener Rand
        # Runenstein (zum Aufheben): kleiner Steinquader mit der Rune in ihrer Farbe, goldener Schimmer drumherum
        for i in range(4):
            t = np.zeros((16, 16), int)
            t[3:15, 3:13] = 3; t[3, 3:13] = 4; t[3:15, 3] = 4; t[14, 3:13] = 2; t[3:15, 12] = 2
            gl = np.zeros((14, 14), bool)
            for y, row in enumerate(GLY[i]):
                for x, ch in enumerate(row):
                    if ch == "X":
                        gl[y, x] = True
            g8 = gl[:, :8][:7]
            sub = t[5:12, 4:12]; sub[g8] = RUNECOL[i]
            ring = ndimage.binary_dilation(t > 0, np.ones((3, 3))) & (t == 0)
            t[ring] = 1
            ring2 = ndimage.binary_dilation(t > 0, np.ones((3, 3))) & (t == 0)
            t[ring2] = 8
            t[15] = np.where(t[15] == 8, 7, t[15])
            T[f"STONE_{i}"] = t
        # Scheinwand: sieht aus wie Mauerwerk (mit feinem Riss), ist aber nicht fest
        fk = fill_blocks()[1][:16, :16].copy()
        for y in range(16):
            x = 7 + int(round(1.5 * np.sin(y / 2.5)))
            if fk[y, x] > 1:
                fk[y, x] = 1 if y % 5 else 2
        T["FAKE"] = fk
        for k_ in P_IDS:
            assert k_ in T, k_
            assert T[k_].shape == (16, 16), (k_, T[k_].shape)
        return T
    return _cache("puz", mk)


# ---------------------------------------------------------------- Hintergrund
def background(W=384, H=320):
    """soleil0815s Tal-Hintergrund: Mond, Ruinen, tote Baeume, Nebel. Der Nachthimmel bleibt frei (Copper-Verlauf)."""
    a = _img("tal2_hintergrund.jpg")
    h0, w0 = a.shape[:2]
    s = H / (h0 * 0.86)
    big = pixconv.resize(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (round(w0 * s), round(h0 * s))).astype(float)
    big = big[big.shape[0] - H:]
    out = periodic_x(np.concatenate([big, big[:, :60]], 1), W, 40) if big.shape[1] < W + 40 else periodic_x(big, W, 40)
    out = ndimage.median_filter(out, size=(2, 2, 1))
    r, g, b = out[..., 0], out[..., 1], out[..., 2]
    yy = np.mgrid[0:H, 0:W][0]
    # 0.127: die Maske stanzte auch Fenster und Luecken in den Ruinen aus und schnitt den Himmel waagerecht ab -
    # klotzige lila Flecken. Jetzt nur der zusammenhaengende Himmel von oben, Loecher gefuellt, Rand geglaettet.
    sky = (b > r + 4) & (b > g + 4) & (b > 70)
    lab, n_ = ndimage.label(sky)
    top = [v for v in np.unique(lab[0]) if v]
    sky = np.isin(lab, top)
    sky = ndimage.binary_closing(sky, np.ones((7, 7)))
    sky = ndimage.binary_fill_holes(sky)
    sky = ndimage.binary_opening(sky, np.ones((5, 5)))
    return np.clip(out, 0, 255) / 255.0, ~sky


def sky_line(y):
    """Nachthimmel: oben tiefes Violett, zum Horizont blaeulich (0..255 Zeilen)."""
    t = min(1.0, y / 180)
    top, hor = np.array([34, 30, 58]), np.array([80, 84, 110])
    c = top * (1 - t) + hor * t
    return tuple(int(v) for v in c)


def __getattr__(name):
    return getattr(gemworld, name)


def aegis_station(f):
    """0.164s Aegis-Ladestation vor dem Laserzaun (soleil0815s Blatt aegis_station.jpg), 32 x 32:
    Bild 0-3 ruhig (Kern pulsiert), 4-5 laedt auf (Kern flammt, Funken)"""
    boxes = [(41, 75, 327, 360), (367, 75, 652, 360), (692, 75, 977, 360), (1017, 75, 1303, 360),
             (41, 430, 327, 715), (367, 430, 652, 715)]
    return _cache(("astat", f), lambda: piece("aegis_station.jpg", boxes[f], 32, 32, (1, 2, 8, 9, 10, 11, 3, 4, 5, 13, 14),
                                              outline=True))
