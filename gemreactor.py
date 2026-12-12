"""0.132: 7-1 "Reactor" (soleil0815: "der dunkle Kern-Stil ist gut, aber nicht der blaue Stein - ein anderer Farbton")
aus soleil0815s Gemini-Blaettern gfxsrc/g132_71_kacheln.jpg (Kacheln) und g132_71_hintergrund.jpg (Reaktorschacht).

Gleiche Schnittstelle wie gemcore.py:
  rock_tile      Maschinenwand (WALL, sechs Platten), Oberkante = Bodenplatte mit gruenem Leuchtrand (FLOOR TOP)
  plat_tile      Gitterrost (GRATING) - durch die Loecher sieht man den Hintergrund
  pillar_tile    senkrechtes Rohr (PIPES), g_pipe waagerecht mit Ventil an den Stossstellen
  coolant        Kuehlmittel-Oberflaeche (COOLANT, 4 Bilder) - giftgruen, wie die Saeure (Schaden)
  crumble        broeckelnde Platte (CRUMBLE: heil, Risse, zerbrochen)
  background     der Reaktorschacht (RGB, nahtlos)
Farben: 2-4 Geschuetzmetall, 7/8 Giftgruen (Kuehlmittel, Lichter).
"""
import numpy as np
import pixconv
from PIL import Image
from scipy import ndimage
import sprites2
import gemworld
from gemworld import _img, _mag, periodic_x

FGPAL_REACTOR = {2: (22, 26, 28), 3: (44, 52, 52), 4: (86, 98, 96), 7: (26, 104, 36), 8: (126, 250, 84)}
PAL = np.array(sprites2.FGPAL, float)
for _k, _c_ in FGPAL_REACTOR.items():
    PAL[_k - 1] = _c_
METALI = (1, 2, 3, 4, 9, 10, 7, 8)          # Metall mit gruenen Lichtern
EDGEI = (1, 2, 3, 4, 7, 8, 9, 10)
PIPEI = (1, 2, 3, 4, 9, 10, 7, 8, 5, 6)     # Ventil: Messing
K = "g132_71_kacheln.jpg"
WALLB = [(6, 24, 232, 132), (240, 24, 466, 132), (474, 24, 700, 132), (708, 24, 934, 132),
         (942, 24, 1168, 132), (1176, 24, 1402, 132)]
TOPB = [(6, 163, 232, 254), (240, 163, 466, 254), (474, 163, 700, 254), (708, 163, 934, 254)]
GRATB = [(6, 285, 232, 376), (240, 285, 466, 376), (474, 285, 700, 376)]
PIPEH = (7, 425, 232, 474)
PIPEV = (396, 389, 443, 499)
PIPET = (579, 389, 742, 499)
COOLB = [(7, 527, 348, 617), (358, 527, 699, 617), (709, 524, 1050, 617), (1060, 527, 1401, 617)]
CRUMB = [(6, 651, 465, 742), (474, 646, 934, 742), (943, 646, 1402, 750)]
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


def _blocks(boxes, W, H, gain=1.0, allowed=METALI, inset=2):
    out = []
    for b in boxes:
        rgb, _ = crop(K, b, W, H, inset=inset)
        out.append(to_idx(np.clip(rgb * gain, 0, 255), allowed))
    return out


def wall_fill():
    """Maschinenwand 128 x 64: die sechs Platten (je 64 x 32) zu zwei Reihen, gegeneinander versetzt."""
    def mk():
        b = _blocks(WALLB, 64, 32, 0.92)
        t = np.zeros((64, 128), int)
        t[:32, :64] = b[0]; t[:32, 64:] = b[2]
        t[32:, :64] = b[4]; t[32:, 64:] = b[1]
        return t
    return _cache("fill", mk)


def wall_fill2():
    def mk():
        b = _blocks(WALLB, 64, 32, 0.92)
        t = np.zeros((64, 128), int)
        t[:32, :64] = b[3]; t[:32, 64:] = b[5]
        t[32:, :64] = b[2]; t[32:, 64:] = b[0]
        return t
    return _cache("fill2", mk)


def wall_top():
    """Oberkante: die Bodenplatte mit dem gruenen Leuchtrand - 16 hoch, 128 breit (zwei Platten)."""
    def mk():
        b = _blocks(TOPB[:2], 64, 26, 1.05, EDGEI, inset=1)
        ix = np.concatenate([x[:16] for x in b], 1)
        ix[0] = np.where(ix[0] > 0, 1, 0)
        return ix
    return _cache("top", mk)


def wall_bottom():
    """Unterkante: untere Haelfte der Platten, darunter eine dunkle Kante."""
    def mk():
        b = _blocks(WALLB[1:3], 64, 32, 0.85)
        ix = np.concatenate([x[16:] for x in b], 1)
        ix[-1] = 1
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
    alt = ((tx // 8) + (ty // 4)) % 2
    f = wall_fill2() if alt else wall_fill()
    ix = f[(ty % 4) * 16:(ty % 4) * 16 + 16, (tx % 8) * 16:(tx % 8) * 16 + 16]
    flags, ix = _edge_mix(ix, at, tx, ty, solids)
    if flags[0]:
        k = ("rwall_t", tx % 8) + flags
    elif flags[1]:
        k = ("rwall_b", tx % 8) + flags
    else:
        k = ("rwall", alt, tx % 8, ty % 4) + flags
    return k, ix, ix > 0


def metal_tile(at, tx, ty, solids):
    k, ix, mk = rock_tile(at, tx, ty, 1, solids)
    return k, ix


# ---------------------------------------------------------------- Simse, Rohre
def _ledge():
    """Gitterrost 64 x 16: oberer und unterer Rahmen des Blatts, dazwischen das Gitter (Loecher bleiben offen)."""
    def mk():
        ix = piece(K, GRATB[0], 64, 26, EDGEI, outline=True, gain=1.1)
        return np.concatenate([ix[:9], ix[-7:]], 0)
    return _cache("ledge", mk)


def plat_tile(tx, lend, rend):
    l = _ledge()
    if lend:
        return ("rgrat", "l"), l[:, :16].copy()
    if rend:
        return ("rgrat", "r"), l[:, -16:].copy()
    return ("rgrat", tx % 2), l[:, 16 + (tx % 2) * 16:32 + (tx % 2) * 16].copy()


def pillar_tile(ty, top, bot):
    """senkrechtes Rohr mit gruenem Schauglas (PIPES, senkrecht)."""
    def mk():
        ix = piece(K, PIPEV, 14, 32, METALI, outline=True, gain=1.1)
        t = np.zeros((32, 16), int); t[:, 1:15] = ix
        return t
    p = _cache("pill", mk)
    return ("rpill", ty % 2), p[(ty % 2) * 16:(ty % 2) * 16 + 16].copy()


def g_girder(odd):
    k, ix = pillar_tile(odd, False, False)
    return ("rgird", odd), ix


def g_pipe(joint):
    """Rohr waagerecht; an den Stossstellen das Messingventil (T-Stueck)."""
    def mk():
        a = piece(K, PIPEH, 64, 14, METALI, outline=True, gain=1.1)
        j = piece(K, PIPET, 16, 16, PIPEI, outline=True, gain=1.15)
        t = np.zeros((16, 64), int); t[1:15] = a
        jj = j.copy()
        return t, jj
    t, jj = _cache("pipe", mk)
    return ("rpipe", bool(joint)), jj.copy() if joint else t[:, 16:32].copy()


def g_lamp():
    return ("rlamp",), np.zeros((16, 16), int)


def g_cwall(px, py):
    f = wall_fill()
    return ("rcw", px, py), f[py:py + 16, px:px + 16].copy()


def stal_tile(var):
    return ("rstal", 0), np.zeros((16, 16), int)


def crys_tile(var):
    return ("rcrys", 0), np.zeros((16, 16), int)


def grass_tile(var):
    return crys_tile(var)


def g_crate():
    return gemworld.g_crate()


def overhang_tile(at, tx, ty, solids):
    return None


def deco_on_ground(ix, at, tx, ty, solids, key):
    return key, ix


# ---------------------------------------------------------------- Kuehlmittel, broeckelnde Platte
def coolant(k):
    """Kuehlmittel-Oberflaeche, Bild k (0..3): 32 x 16, waagerecht nahtlos (Rand weich ueberblendet)."""
    def mk():
        rgb, _ = crop(K, COOLB[k], 64, 18, inset=2)
        rgb = rgb[2:18]
        rgb = periodic_x(rgb, 32, 12) if rgb.shape[1] >= 44 else rgb[:, :32]
        ix = to_idx(np.clip(rgb * 0.9, 0, 255), (7, 8, 12, 2, 3))
        ix[0] = np.where(ix[0] == 2, 7, ix[0])
        return ix
    return _cache(("cool", k), mk)


def crumble(k):
    """Broeckelnde Platte 48 x 16: 0 heil, 1 Risse (gruen leuchtend), 2 zerbrochen."""
    def mk():
        ix = piece(K, CRUMB[k], 48, 16 if k < 2 else 18, METALI + (14, 12), outline=True, gain=1.1, inset=1)
        return ix[-16:]
    return _cache(("crumb", k), mk)


# ---------------------------------------------------------------- Hintergrund
def background(W=384, H=624):
    """Der Reaktorschacht (Rohre, Laufstege, Kuehlmitteltanks), nahtlos W breit."""
    a = _img("g132_71_hintergrund.jpg") * 0.95
    h0, w0 = a.shape[:2]
    s = H / h0
    big = pixconv.resize(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (round(w0 * s), H)).astype(float)
    out = periodic_x(big, W, 48) if big.shape[1] >= W + 48 else periodic_x(np.concatenate([big, big], 1), W, 48)
    out = ndimage.median_filter(out, size=(3, 3, 1))
    return np.clip(out, 0, 255) / 255.0


def sky_line(y):
    t = min(1.0, y / 220)
    top, bot = np.array([4, 8, 6]), np.array([8, 18, 10])
    return tuple(int(v) for v in top * (1 - t) + bot * t)


def __getattr__(name):
    return getattr(gemworld, name)


# ---------------------------------------------------------------- 0.132 Raetselteile (tal.s) im Maschinenstil
# soleil0815s Blatt g132_raetsel.jpg: Schalter, Druckplatte, Kiste, Energieknoten (tot / laedt / an), Leitung, Schluesselkarte.
# Gleiche Namen wie gemtal2.P_IDS (Runen, Hinweise, Steine, Scheinwand bleiben aus dem Tal - in 7-1/7-2 gibt es sie nicht).
RZ = "g132_raetsel.jpg"
SWB = [(23, 58, 163, 200), (216, 46, 363, 188)]
CRATEB = (27, 267, 261, 457)
NODEB = [(445, 299, 575, 428), (645, 293, 788, 428), (853, 295, 997, 427)]
CONDB = [(319, 522, 493, 584), (536, 522, 787, 584), (827, 501, 962, 587), (1015, 501, 1161, 587)]
CARDB = [(436, 668, 572, 746), (625, 668, 761, 746), (811, 668, 947, 746)]
GLOWI = (1, 2, 3, 4, 9, 10, 7, 8, 12)


def puzzle_tiles():
    def mk():
        import gemtal2
        T = {k: v.copy() for k, v in gemtal2.puzzle_tiles().items()}
        T["BLOCK"] = piece(RZ, CRATEB, 16, 16, (1, 2, 3, 4, 9, 10, 14, 5, 6), outline=True, gain=1.1)
        # Druckplatte flach im Boden (Bodenplatte mit gruenem Rand), gedrueckt: abgesenkt, leuchtet
        fl = wall_top()[:, :16].copy()
        up = fl.copy(); up[:5] = 0
        up[0, 2:14] = 1; up[1, 2:14] = 8; up[2, 2:14] = 4; up[3, 2:14] = 3; up[4, 1:15] = 1
        up[1:4, 1] = 1; up[1:4, 14] = 1; up[5] = 1
        dn = fl.copy(); dn[:5] = 0
        dn[3, 2:14] = 1; dn[4, 1:15] = 8; dn[4, 1] = 1; dn[4, 14] = 1; dn[5] = 1
        dn[2, 4:12] = 12
        T["PLATE_UP"], T["PLATE_DN"] = up, dn
        # Energieknoten: Kugel auf einem Sockel (Rohrstueck), 16 x 32 - aus: tote Kugel mit gruenem Rand (benutzen!),
        # an: leuchtend gruen
        ped = pillar_tile(0, False, False)[1]
        for k_, b_ in (("NODE0", NODEB[0]), ("NODE1", NODEB[2])):
            orb = piece(RZ, b_, 14, 14, GLOWI, outline=True, gain=1.15)
            t = np.zeros((32, 16), int); t[2:16, 1:15] = orb; t[16:] = ped
            T[k_ + "_T"], T[k_ + "_B"] = t[:16], t[16:]
        n0 = T["NODE0_T"]; ring = (n0 == 1) & ndimage.binary_dilation(n0 > 1); n0[ring] = 7
        # Leitung (Strahl): an - waagerecht / senkrecht
        ch = piece(RZ, CONDB[1], 16, 6, GLOWI, outline=True, gain=1.1)
        bh = np.zeros((16, 16), int); bh[5:11] = ch
        T["BEAM_H"], T["BEAM_V"] = bh, bh.T.copy()
        # Umlenker (/ und \): Metallfuss mit schraeger Leitplatte, gruener Rand = drehbar
        for k_, d_ in (("MIRROR_A", 1), ("MIRROR_B", -1)):
            t = np.zeros((16, 16), int)
            t[12:16, 3:13] = 3; t[12, 3:13] = 4; t[15, 3:13] = 1; t[12:16, 3] = 1; t[12:16, 12] = 1
            t[13, 3:13] = 8
            for s_ in range(12):
                x = 2 + s_ if d_ == -1 else 13 - s_
                t[s_, x] = 12
                t[s_, min(15, x + 1)] = 4
                t[s_, max(0, x - 1)] = 1
            T[k_] = t
        # Empfaenger (Schloss): Knoten laedt / an; Quelle: Kiste mit Kugel
        T["LOCK0"] = piece(RZ, NODEB[1], 16, 16, GLOWI + (13, 14), outline=True)
        T["LOCK1"] = piece(RZ, NODEB[2], 16, 16, GLOWI, outline=True, gain=1.2)
        em = piece(RZ, NODEB[2], 16, 16, GLOWI, outline=True, gain=1.25)
        T["EMIT"] = em
        T["EMIT0"] = piece(RZ, NODEB[0], 16, 16, GLOWI, outline=True)
        T["RISE"] = wall_top()[:, 16:32].copy(); T["RISE"][:, 0] = 1; T["RISE"][:, -1] = 1; T["RISE"][-1] = 1
        T["WATER"] = coolant(0)[:, :16].copy()
        T["LEVER0"] = piece(RZ, SWB[0], 16, 16, GLOWI + (13,), outline=True)
        T["LEVER1"] = piece(RZ, SWB[1], 16, 16, GLOWI, outline=True)
        # Tor: Panzertor (Warnstreifen) - oben der Sturz, darunter die Fluegel
        a = _img("g132_panzertor.jpg")
        x0, y0, x1, y1 = (1121, 132, 1355, 685)
        rgb = pixconv.resize(Image.fromarray(a[y0:y1, x0:x1].astype(np.uint8)), (32, 64)).astype(float)
        g = to_idx(np.clip(rgb * 1.1, 0, 255), (1, 2, 3, 4, 9, 10, 5, 6, 14))
        g[:, 0] = 1; g[:, -1] = 1
        T["GATE_TL"], T["GATE_TR"] = g[8:24, :16].copy(), g[8:24, 16:].copy()
        T["GATE_L"], T["GATE_R"] = g[32:48, :16].copy(), g[32:48, 16:].copy()
        _g139(T)
        for k_ in T:
            T[k_] = np.asarray(T[k_], int)
            assert T[k_].shape == (16, 16), (k_, T[k_].shape)
        return T
    return _cache(("puz", THEME), mk)


# ---------------------------------------------------------------- 0.139 soleil0815s neue Blaetter (g139_*.jpg)
# soleil0815: "Kisten haengen in der Luft, man sieht nicht, welche Barriere leer ist, alles zusammengeschludert" - Kiste
# (Warnstreifen, Licht), Druckplatte oben (rotes Licht) / unten (gruenes Licht), Hebel aus/an, Panzertor mit drei
# Lampen ueber der Tuer. Die Lampen zeigen, wie viel zum Oeffnen schon erfuellt ist (tal.s setzt die Kacheln: die
# Rune-Kacheln gibt es in 7-x nicht, ihre Plaetze tragen die Torkoepfe mit 0..3 Lampen).
THEME = "reactor"                  # gen.py setzt "core" fuer 7-2 (dort sind 7/8 rot - Licht "an" ist dann tuerkis 15)
KPH = "g139_kiste_platte_hebel.jpg"
TORB = [(45, 146, 252, 642), (259, 146, 467, 642), (474, 146, 681, 642), (689, 146, 896, 642)]


def _lpal():
    import gemcore
    P = np.array(sprites2.FGPAL, float)
    for k_, c_ in (gemcore.FGPAL_CORE if THEME == "core" else FGPAL_REACTOR).items():
        P[k_ - 1] = c_
    return P


def _q(rgb, allowed):
    """Farbwahl in der echten Levelpalette (7-2 hat andere Farben auf 7/8)."""
    return pixconv.to_idx_clean(np.asarray(rgb, float), allowed, _lpal(), wrap=False, passes=1)


def _cut(f, box, W, H, allowed, gain=1.0, outline=True):
    a = _img(f); x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1].astype(float); m = ~_mag(c)
    m = ndimage.binary_opening(m, np.ones((3, 3)))
    if (~m).any() and m.any():
        idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
        c = c[idx[0], idx[1]]
    rgb = pixconv.resize(Image.fromarray(np.clip(c * gain, 0, 255).astype(np.uint8)), (W, H)).astype(float)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BOX)) > 110
    ix = _q(rgb, allowed); ix[~al] = 0
    if outline:
        edge = al & ~ndimage.binary_erosion(al, np.ones((3, 3)), border_value=0)
        ix[edge] = 1
    return ix, rgb, al


def _lit():
    return 15 if THEME == "core" else 8


def _g139(T):
    LIT, OFF = _lit(), 13
    metal = (1, 2, 3, 4, 9, 10, 11)
    # Kiste: Rahmen mit Warnstreifen (gelb 14 / schwarz), Stahlplatte aus dem Blatt, Licht in der Mitte
    ix, rgb, al = _cut(KPH, (622, 58, 786, 228), 16, 16, metal, gain=1.05)
    t = ix.copy()
    yy, xx = np.mgrid[0:16, 0:16]
    ring = (np.minimum(np.minimum(yy, xx), np.minimum(15 - yy, 15 - xx)) <= 2)
    t[ring] = np.where(((xx + yy) // 2) % 2 == 0, 14, 1)[ring]
    t[0, :] = 1; t[15, :] = 1; t[:, 0] = 1; t[:, 15] = 1
    t[3, 3:13] = 4; t[3:13, 3] = 4; t[12, 3:13] = 2; t[3:13, 12] = 2          # Kante der Platte (Licht oben links)
    t[6:10, 6:10] = 1; t[7:9, 7:9] = LIT
    for (y_, x_) in ((4, 4), (4, 11), (11, 4), (11, 11)):
        t[y_, x_] = 11                                                         # Nieten
    T["BLOCK"] = t
    # Druckplatte im Boden: oben mit rotem Licht, unten (gedrueckt) flach mit gruenem/tuerkisem Licht
    fl = wall_top()[:, :16].copy()
    for k_, box_, h_, y_, lamp_ in (("PLATE_UP", (481, 357, 663, 469), 8, 0, OFF), ("PLATE_DN", (745, 375, 927, 469), 6, 3, LIT)):
        pl, _, al_ = _cut(KPH, box_, 16, h_, metal + (5, 6), gain=1.1)
        t = fl.copy(); t[:y_ + h_] = 0
        t[y_:y_ + h_][al_] = pl[al_]
        cy = y_ + h_ // 2 - (1 if k_ == "PLATE_UP" else 0)
        t[cy, 6:10] = lamp_; t[cy - 1, 7:9] = lamp_ if k_ == "PLATE_DN" else t[cy - 1, 7:9]
        T[k_] = t
    # Hebel aus / an: Wandplatte mit Schlitz, heller Griff schraeg nach oben links (aus) bzw. unten rechts (an, Licht)
    for k_ in ("LEVER0", "LEVER1"):
        t = np.zeros((16, 16), int)
        t[3:15, 4:12] = 3; t[3, 4:12] = 4; t[3:15, 4] = 4; t[14, 4:12] = 2; t[3:15, 11] = 2
        t[2, 4:12] = 1; t[15, 4:12] = 1; t[2:16, 3] = 1; t[2:16, 12] = 1
        t[5:13, 7:9] = 1                                                      # Schlitz
        t[4, 5] = 11; t[13, 10] = 11
        pts = [(9, 8), (8, 7), (7, 6), (6, 5), (5, 4), (4, 3)] if k_ == "LEVER0" else \
              [(9, 8), (10, 9), (11, 10), (12, 11), (13, 12), (14, 13)]
        for (y_, x_) in pts:
            t[y_, x_] = 11; t[y_ + 1, x_] = 1
        ky, kx = pts[-1]
        t[ky - 1:ky + 2, kx - 1:kx + 2] = 1
        t[ky - 1:ky + 1, kx - 1:kx + 1] = 12                                  # Knauf
        t[ky, kx] = 10
        t[13, 5:7] = LIT if k_ == "LEVER1" else OFF                           # Lampe
        T[k_] = t
    # Kuehlmittel im Becken: soleil0815s neue Schlieren (g139_becken.jpg COOLANT), nahtlos in beide Richtungen
    c_, _, _ = _cut("g139_becken.jpg", (240, 500, 360, 610), 20, 20, (7, 8), gain=1.0, outline=False)
    w_ = c_[2:18, 2:18].copy()
    T["WATER"] = np.where(w_ == 0, 7, w_)
    # Panzertor 32 x 64: Kopf mit 0..3 Lampen (RUNE0_k links, RUNE1_k rechts), Fluegel darunter
    for k in range(4):
        g, _, _ = _cut("g139_panzertor.jpg", TORB[k], 32, 64, metal + (14, 6), gain=1.05, outline=False)
        g[:, 0] = 1; g[:, -1] = 1
        hd = g[2:18].copy()
        # Lampen sicher setzen: drei runde Lichter (an = LIT, aus = dunkelrot 13 mit schwarzem Rand)
        yy, xx = np.mgrid[0:16, 0:32]
        hd[4:12, 3:29] = 1                                                    # Lampenleiste
        hd[4, 3:29] = 2
        for j, cx in enumerate((8, 16, 24)):
            col = LIT if j < k else 13
            r = np.hypot(yy - 8.0, xx - cx)
            hd[(r <= 3.3)] = 2
            hd[(r <= 2.6)] = col
            hd[(r <= 1.0) & (yy < 8) & (xx < cx)] = 12 if j < k else 4        # Glanz
        T[f"RUNE0_{k}"], T[f"RUNE1_{k}"] = hd[:, :16].copy(), hd[:, 16:].copy()
        if k == 0:
            T["GATE_TL"], T["GATE_TR"] = hd[:, :16].copy(), hd[:, 16:].copy()
            T["GATE_L"], T["GATE_R"] = g[30:46, :16].copy(), g[30:46, 16:].copy()


def _flags():
    import gemtal2
    f = dict(gemtal2.P_FLAGS)
    for k in range(4):
        f[f"RUNE0_{k}"] = 1; f[f"RUNE1_{k}"] = 1
    return f


def crumble_tiles():
    """broeckelnde Platte je 3 Kacheln (l, m, r): heil und gerissen."""
    a, b = crumble(0), crumble(1)
    return [a[:, i * 16:i * 16 + 16] for i in range(3)], [b[:, i * 16:i * 16 + 16] for i in range(3)]


# ---------------------------------------------------------------- 0.139 Beckenrand (soleil0815: "die Saeure schwebt ohne
# Umrandung in der Luft"): Stahlplatten aus seinem Blatt g139_becken.jpg mit Leuchtleiste zur Fluessigkeit hin -
# links/rechts (Wand), unten (Boden), Ecken unten. gen.py setzt sie um jedes Becken.
BECKB = (610, 105, 796, 313)


def rim_tiles():
    def mk():
        LIT = 8
        base, _, _ = _cut("g139_becken.jpg", (618, 112, 700, 200), 16, 16, (1, 2, 3, 4, 9, 10), gain=0.62,
                          outline=False)
        base = np.where(base == 0, 3, base)
        def trim(t, side):
            if side == "r":                                   # Fluessigkeit rechts
                t[:, 15] = 4; t[:, 14] = LIT; t[:, 13] = 1; t[:, 12] = np.where(t[:, 12] > 0, 2, 2)
            if side == "l":
                t[:, 0] = 4; t[:, 1] = LIT; t[:, 2] = 1; t[:, 3] = 2
            if side == "t":                                   # Fluessigkeit oben (Beckenboden)
                t[0, :] = 4; t[1, :] = LIT; t[2, :] = 1; t[3, :] = 2
        R = {}
        for nm, sides in (("RIM_L", "r"), ("RIM_R", "l"), ("RIM_B", "t"), ("RIM_BL", ""), ("RIM_BR", "")):
            t = base.copy()
            for sd in sides:
                trim(t, sd)
            if nm == "RIM_BL":                                # Ecke unten links: Leisten treffen sich oben rechts
                t[0:3, 13] = 1; t[2, 13:16] = 1; t[0:2, 14] = LIT; t[1, 14:16] = LIT; t[0, 15] = 4
            if nm == "RIM_BR":
                t[0:3, 2] = 1; t[2, 0:3] = 1; t[0:2, 1] = LIT; t[1, 0:2] = LIT; t[0, 0] = 4
            for (y_, x_) in ((6, 6), (9, 9)):
                t[y_, x_] = 11
            R[nm] = np.asarray(t, int)
        return R
    return _cache(("rim", THEME), mk)
