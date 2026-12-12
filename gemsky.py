"""0.114: Stage 4 "Sky Raid" aus soleil0815s Gemini-Blaettern (gfxsrc/flug_*.jpg).

Gleiche Schnittstelle wie gemworld.py / gemlab.py (tiles2 waehlt das Modul je Level ueber tiles2.GW):
  rock_tile / metal_tile   Biomech-Tunnel (flug_biotunnel.jpg): Rohre, Kabel, Rippen, gruene Lichter
  background               brennende Industriestadt bei Sonnenuntergang (flug_hintergrund.jpg) + Himmelsverlauf
Dazu die Figuren des Fluglevels:
  glider(f)      Gleiter "Aether Wing" (Heldenpalette FLYPAL, 48 x 48, Bild 2/3 geneigt)
  thruster(f)    Doppelflamme hinter dem Gleiter (32 x 16)
  pod(f)         Kampfkugel (32 x 24)
  dart/wave/carrier/turret(f)  Pfeil-Jaeger, Wellenflieger, Kapseltraeger, Dachgeschuetz (32 x 24, Blick links)
  gunship(f)     Kanonenboot (Zwischenboss, 64 x 48)
  leviathan(f)   Endgegner (128 x 96): 0 Kern dunkel, 1 Kern offen
Vordergrundfarben: FGPAL mit Sky-Raid-Ersatz (7/8 Gruen fuer Lichter und Augen, 13 Weinrot fuer den Pod).
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage
import sprites2
import pixconv
import gemworld
from gemworld import _img, _mag, periodic_x, periodic_xy

PAL = np.array(sprites2.FGPAL, float)          # 0.115: wird unten an soleil0815s Blaetter angepasst (_tune_pal)
STEEL = (1, 9, 10, 11, 12)
RUST = (2, 3, 4, 5)
ENEMY = STEEL + RUST + (7, 8, 6, 14)
_c = {}
T = "flug_biotunnel.jpg"


def to_idx(rgb, allowed, pal=PAL):
    P = pal[np.array(allowed) - 1]
    w = np.array([0.3, 0.45, 0.25])
    d = (((rgb[..., None, :] - P) * w) ** 2).sum(-1)
    return np.array(allowed)[d.argmin(-1)]


def _cache(k, fn):
    if k not in _c:
        _c[k] = fn()
    return _c[k]


def crop(f, box, s, flip=False):
    """Ausschnitt um Faktor s verkleinert -> RGB, Deckmaske (Magenta = durchsichtig)."""
    a = _img(f); x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1]; m = ~_mag(c)
    m = ndimage.binary_opening(m, np.ones((3, 3)))
    if (~m).any() and m.any():
        idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
        c = c[idx[0], idx[1]]
    W = max(1, round((x1 - x0) * s)); H = max(1, round((y1 - y0) * s))
    rgb = pixconv.shrink(c.astype(float), W, H)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BOX)) > 120
    if flip:
        rgb, al = rgb[:, ::-1], al[:, ::-1]
    return rgb, al





def place(rgb, al, W, H, x, y):
    """RGB/Maske in einen W x H-Rahmen an (x, y) setzen (abschneiden, was uebersteht)."""
    out = np.zeros((H, W, 3)); m = np.zeros((H, W), bool)
    h, w = al.shape
    for yy in range(h):
        ty = y + yy
        if not 0 <= ty < H:
            continue
        for xx in range(w):
            tx = x + xx
            if 0 <= tx < W and al[yy, xx]:
                out[ty, tx] = rgb[yy, xx]; m[ty, tx] = True
    return out, m





def finish(rgb, m, allowed, gain=1.0, outline=True, pal=PAL, dither=True):
    rgb = np.clip(rgb * gain, 0, 255)
    ix = (pixconv.to_idx_dither(rgb, allowed, pal) if dither else to_idx(rgb, allowed, pal)); ix[~m] = 0
    if outline:
        edge = m & ~ndimage.binary_erosion(m, np.ones((3, 3)), border_value=0)
        ix[edge] = 1
    return ix.astype(np.uint8)


# ---------------------------------------------------------------- Gleiter (Hardware-Sprite, Heldenpalette)
# Fluglevel-Heldenpalette: 1 Kontur, 2-6 Stahlgrau, 7/8/12 Weinrot, 9/10 Kanzel blau, 11 weiss,
# 13-15 Schuesse (Sprite 6 teilt sich diese drei Farben mit dem Helden).
# 0.121 (soleil0815: "die Schuesse/Raketen sind weiss, die Farben passen nicht zum Spiel"): die Schuesse des Gleiters
# waren blau-weiss, weil Sprite 6 die Kanzelfarben 13-15 mitbenutzte - Kanzel jetzt auf 9-11 (dort lag nichts),
# 13-15 Glut wie die Triebwerksflammen und soleil0815s Sonnenuntergang (Rand, Leuchten, heller Kern)
FLYPAL = [(8, 9, 16), (34, 36, 46), (70, 74, 88), (116, 122, 136), (172, 178, 190), (226, 230, 236),
          (66, 14, 24), (124, 26, 40), (60, 168, 220), (170, 228, 255), (244, 250, 255), (182, 52, 66),
          (196, 82, 26), (255, 166, 46), (255, 238, 178)]
GL_ALLOW = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12)


def _glider_base():
    def mk():
        rgb, al = crop("flug_gleiter.jpg", (175, 210, 561, 374), 44 / 386)
        rgb, m = place(rgb, al, 48, 48, 2, 21 - 10)
        ix = finish(rgb, m, GL_ALLOW, 1.05, pal=np.array(FLYPAL, float))
        return ix
    return _cache("gl", mk)


def glider(f=0):
    import glider4
    ix = _glider_base().copy()
    f %= 4
    if f == 2:
        ix = glider4._tilt(ix, -1)
    if f == 3:
        ix = glider4._tilt(ix, 1)
    return ix


# ---------------------------------------------------------------- Triebwerksflamme (FG-Bob 32 x 16)
FLAME = (3, 4, 5, 6, 14, 12, 13)
_FL_BOX = [(1226, 237, 1490, 435), (425, 237, 730, 435), (785, 236, 1126, 436)]   # mittel, lang, sehr lang


def thruster(f=0):
    def mk(k):
        x0, y0, x1, y1 = _FL_BOX[k]
        s = 11 / (y1 - y0)
        rgb, al = crop("flug_flamme.jpg", _FL_BOX[k], s)
        h, w = al.shape
        rgb, m = place(rgb, al, 32, 16, 32 - w, 8 - h // 2)
        return finish(rgb, m, FLAME, 1.0, outline=False)
    return _cache(("thr", f % 3), lambda: mk(f % 3))


# ---------------------------------------------------------------- Pod (FG-Bob 32 x 24, Blick rechts)
_POD = [(22, 35, 330, 304), (1230, 35, 1542, 304), (22, 368, 330, 635), (429, 368, 737, 635)]


def pod(f=0):
    def mk(k):
        rgb, al = crop("flug_pod.jpg", _POD[k], 23 / 269)
        rgb, m = place(rgb, al, 32, 24, 1, 0)
        return finish(rgb, m, STEEL + (2, 3, 13, 14), 1.08)
    return _cache(("pod", f % 4), lambda: mk(f % 4))


# ---------------------------------------------------------------- Gegner (32 x 24, Blick links)
def _enemy(f, box, s, ax, ay, anchor, flip=True, allowed=ENEMY, gain=1.08, W=32, H=24):
    rgb, al = crop(f, box, s, flip)
    h, w = al.shape
    x = ax if anchor[0] == "l" else ax - w
    y = ay - h // 2 if anchor[1] == "c" else (ay - h if anchor[1] == "b" else ay)
    rgb, m = place(rgb, al, W, H, x, y)
    return finish(rgb, m, allowed, gain)


_DART = [(114, 157, 442, 360), (582, 157, 957, 360), (1065, 157, 1506, 360), (1635, 157, 2002, 360)]


def dart(f=0):
    """Pfeil-Jaeger: Nase links bei x=1 (im Blatt rechts - gespiegelt), Flamme rechts (wird abgeschnitten)."""
    b = _DART[f % 4]
    return _cache(("dart", f % 4), lambda: _enemy("flug_pfeil.jpg", b, 30 / 328, 1, 12, "lc"))


# Wellenflieger: Rumpfmitte (Auge) liegt im Blatt bei x = Kastenrechts - 70, y = 260
_WAVE = [(135, 11, 401, 467), (566, 155, 1003, 369), (1126, 155, 1480, 462), (1614, 155, 2047, 357)]


_WAVE_EYE = [366, 885, 1424, 1924]                   # Augenmitte x im Blatt (y = 254)


def wave(f=0):
    """Wellenflieger: Auge bei (7, 12) nach dem Spiegeln, Fluegel duerfen oben/unten abgeschnitten werden."""
    def mk(k):
        x0, y0, x1, y1 = _WAVE[k]
        s = 0.062
        rgb, al = crop("flug_welle.jpg", _WAVE[k], s, flip=True)
        ex = round((x1 - _WAVE_EYE[k]) * s)
        ey = round((254 - y0) * s)
        rgb, m = place(rgb, al, 32, 24, 7 - ex, 12 - ey)
        return finish(rgb, m, ENEMY, 1.1)
    return _cache(("wave", f % 4), lambda: mk(f % 4))


_CARR = [(120, 151, 399, 398), (569, 151, 933, 398), (1617, 151, 1970, 398)]


def carrier(f=0):
    """Kapseltraeger: traegt eine Kapsel in den Greifern (Blatt Bild 1, 2, 4, 2 - das grelle Bild 3 nicht)."""
    def mk(k):
        x0, y0, x1, y1 = _CARR[k]
        s = 23 / (y1 - y0)
        rgb, al = crop("flug_kapseltraeger.jpg", _CARR[k], s, flip=True)
        return finish(*place(rgb, al, 32, 24, 1, 0), ENEMY, 1.1)
    return _cache(("carr", f % 3), lambda: mk(f % 3))


_TURR = [(726, 70, 1026, 384), (1847, 35, 2265, 384)]   # Rohr nach links oben, feuernd


def turret(f=0):
    def mk(k):
        x0, y0, x1, y1 = _TURR[k]
        s = 22 / 314
        rgb, al = crop("flug_turm.jpg", _TURR[k], s)
        h, w = al.shape
        return finish(*place(rgb, al, 32, 24, 32 - w - 2, 24 - h), ENEMY, 1.1)
    return _cache(("turr", f % 2), lambda: mk(f % 2))


# ---------------------------------------------------------------- Kanonenboot (Zwischenboss 64 x 48)
_GUN = [(67, 69, 483, 377), (571, 69, 988, 377), (571, 69, 988, 377), (1611, 69, 2040, 395)]


def gunship(f=0):
    """0 Ruhe, 1 Glut flackert, 2 feuert (Muendungsfeuer vorn an der Nasenkanone), 3 beschaedigt."""
    def mk(k):
        x0, y0, x1, y1 = _GUN[k]
        s = 60 / 420
        rgb, al = crop("flug_kanonenboot.jpg", _GUN[k], s)
        h, w = al.shape
        rgb, m = place(rgb, al, 64, 48, 2, 46 - h)
        if k == 2:                                          # Muendungsfeuer aus dem Blatt, vorn links angesetzt
            frgb, fal = crop("flug_kanonenboot.jpg", (1440, 200, 1565, 300), s, flip=True)
            fh, fw = fal.shape
            y = 46 - h + round((318 - y0) * s) - fh // 2
            for yy in range(fh):
                for xx in range(fw):
                    tx, ty = xx, y + yy
                    if fal[yy, xx] and 0 <= ty < 48 and 0 <= tx < 64 and not m[ty, tx]:
                        rgb[ty, tx] = frgb[yy, xx]; m[ty, tx] = True
        return finish(rgb, m, ENEMY + (13,), 1.1)
    return _cache(("gun", f % 4), lambda: mk(f % 4))


# ---------------------------------------------------------------- Leviathan (Endgegner, 128 x 128)
LEV_ALLOW = (1, 9, 10, 11, 12, 2, 3, 4, 5, 6, 7, 8, 14)


def leviathan(f=0):
    """Bild 0: Rumpf mit abgedunkeltem Kern (gepanzert). Bild 1: soleil0815s Schadensbild - wenn der Kern offen ist,
    brechen die Platten auf (und ab 25 % Energie bleibt er so, game.s boss_overdrive)."""
    def mk(k):
        if k == 1:
            return leviathan_damaged()
        box = (49, 41, 563, 417)
        s = 114 / (box[2] - box[0])                  # 0.114: oben/unten 7 Zeilen Rand (sonst Spuren beim Steigen)
        rgb, al = crop("flug_leviathan.jpg", box, s)
        h, w = al.shape
        rgb, m = place(rgb, al, 128, 96, 7, 48 - h // 2)
        g = (rgb[..., 1] > rgb[..., 0] * 1.25) & (rgb[..., 1] > 70) & m
        rgb[g] = rgb[g] * np.array([0.5, 0.42, 0.5])
        return _levgun(finish(rgb, m, LEV_ALLOW, 1.1))
    return _cache(("lev", f % 2), lambda: mk(f % 2))


def _levgun(o):
    """0.123 (soleil0815: "wieder ein sichtbares Geschuetz, aber eingebaut, nicht aufgesetzt"): Kasemattgeschuetz
    vorn oben im Rumpf - Kugellager in einer dunklen Mulde, die Rumpfplatte schliesst unten darueber ab,
    Rohr laeuft schraeg nach vorn oben (Schussrichtung der Bio-Raketen) und schaut nur mit der Muendung heraus."""
    o = o.copy()
    keep = o.copy()
    H, W = o.shape
    Y, X = np.mgrid[0:H, 0:W]
    cx, cy = LEVGUN_C
    d = np.hypot((X - cx) * 0.9, Y - cy)
    o[d <= 7.0] = 1                                     # Mulde
    ball = d <= 5.6
    lx, ly = X - cx + 1.5, Y - cy + 1.5                 # Licht von oben links
    sh = np.hypot(lx, ly)
    o[ball] = 10                                        # Bob-Nummern: 9/10/11 Stahl dunkel..hell, 12 Glanz
    o[ball & (sh < 3.4)] = 11
    o[ball & (sh < 1.5)] = 12
    o[ball & (X - cx + Y - cy > 4.5)] = 9
    # Rohr: von der Kugel zur Muendung, 3 Pixel stark, dunkel umrandet
    mx, my = BOSS2_GUN_TOP
    L = np.hypot(cx - mx, cy - my); ux, uy = (mx - cx) / L, (my - cy) / L
    nx, ny = -uy, ux                                    # Normale (zeigt nach oben links)
    t = (X - cx) * ux + (Y - cy) * uy
    n = (X - cx) * nx + (Y - cy) * ny
    seg = (t >= 2) & (t <= L)
    o[seg & (np.abs(n) <= 2.8)] = 1
    tube = seg & (np.abs(n) <= 1.9)
    o[tube] = 10
    o[tube & (n < -0.5)] = 9
    o[tube & (n > 0.5)] = 11
    ring = tube & (t > L - 3.2) & (t < L - 1.6)        # Muendungsring
    o[ring] = 11
    o[ring & (n > 0.5)] = 12
    o[seg & (t > L - 1.2) & (np.abs(n) <= 0.8)] = 1     # Bohrung
    # Rumpfplatte unten ueber die Mulde legen - wirkt eingelassen statt aufgesetzt
    lip = (Y >= cy + 4) & (d <= 7.2) & (keep != 0) & ~seg
    o[lip] = keep[lip]
    o[(Y == cy + 4) & (d <= 6.8) & ~seg] = 1            # Kante der Platte
    return o


LEVGUN_C = (44, 21)           # Mitte der Geschuetzmulde (0.123)
BOSS2_MOUTH = (66, 46)        # Kern-Mitte (70, 46) minus coreadj 4 (game.s); Rahmen 128 x 96
BOSS2_GUN_TOP = (31, 15)      # 0.123: Muendung des eingebauten Rohrs (Feuerblitz und Raketen kommen hier heraus)
BOSS2_GUN_BOTTOM = (60, 84)


def leviathan_damaged():
    """soleil0815s Schadensbild (Risse, aufgebrochene Platten, Kern flackernd) - ab 25 % Energie statt Bild 0."""
    def mk():
        box = (56, 43, 1132, 838)
        s = 120 / (box[2] - box[0])
        rgb, al = crop("flug_leviathan_schaden.jpg", box, s)
        h, w = al.shape
        rgb, m = place(rgb, al, 128, 96, 4, 48 - h // 2)
        m[:7] = False; m[89:] = False                # Funken am Rand weg (7 Zeilen Rand wie Bild 0)
        return _levgun(finish(rgb, m, LEV_ALLOW + (13,), 1.1))
    return _cache("levd", mk)


# ---------------------------------------------------------------- Tunnel-Kacheln
TUN = (1, 2, 3, 4, 9, 10, 11, 7, 8)


def _tun(box, W, H, gain=1.0):
    a = _img(T); x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1]
    c = np.where(_mag(c)[..., None], np.array([30, 28, 30.0]), c)
    W = max(W, round((x1 - x0) * H / (y1 - y0)))   # 0.118: Seitenverhaeltnis bleibt (vorher waagrecht gestaucht)
    return pixconv.shrink(c.astype(float), W, H) * gain


FILLW = 256                                    # 0.118: Fuellung 256 breit (vorher 128, gestaucht aus einem Stueck)


def wall_fill():
    """0.118 (soleil0815: "zusammengesetzte Kacheln - ich hatte mir die Umrandung wie auf dem Bild vorgestellt"):
    dichtes Biomech-Gewebe aus dem oberen Band des Biotunnel-Bildes, zwei grosse Stuecke ohne Verzerrung
    (Seitenverhaeltnis bleibt), nahtlos 256 x 64."""
    def mk():
        a = _img(T).astype(float)
        parts = []
        for (x0, y0, x1, y1) in ((100, 10, 1050, 135), (1350, 10, 2000, 135)):
            c = a[y0:y1, x0:x1]
            c = np.where(_mag(c)[..., None], np.array([30, 28, 30.0]), c)
            W = round((x1 - x0) * 64 / (y1 - y0))
            parts.append(pixconv.shrink(c, W, 64) * 1.15)
        t = periodic_x(np.clip(np.concatenate(parts, 1), 0, 255), FILLW, 12)
        t = np.swapaxes(periodic_x(np.concatenate([np.swapaxes(t, 0, 1)] * 2, 1), 64, 8), 0, 1)
        return to_idx(t, TUN)
    return _cache("wfill", mk)


def wall_top():
    """Oberkante (Boden des Tunnels): Gitter-Laufband mit Rohren - 16 hoch, nahtlos 128 breit."""
    def mk():
        rgb = _tun((560, 405, 1640, 470), 140, 16, 1.25)
        ix = to_idx(periodic_x(rgb, 128, 10), TUN)
        ix[0] = np.where(ix[0] > 0, 11, 0)
        return ix
    return _cache("wtop", mk)


def wall_bottom():
    """Unterkante (Decke des Tunnels): Rohre, haengende Kabel, gruene Lampen - 16 hoch, nahtlos 128 breit."""
    def mk():
        rgb = _tun((200, 70, 1640, 150), 160, 16, 1.3)
        ix = to_idx(periodic_x(rgb, 128, 12), TUN)
        ix[-1] = 1
        return ix
    return _cache("wbot", mk)


def wall_side(left):
    """Seitenkante: nur eine schmale Stahlkante (Kontur, Kante, Lichtkante) - innen bleibt das Gewebe sichtbar."""
    def mk():
        ix = np.zeros((64, 16), int)
        c = [1, 9, 10, 11] if left else [11, 10, 9, 1]
        for k, v in enumerate(c):
            ix[:, k if left else 12 + k] = v
        ix[::8, 1 if left else 14] = 12                 # Nieten
        return ix
    return _cache(("wside", left), mk)


def rock_tile(at, tx, ty, v, solids):
    import gemlab
    f = wall_fill()
    ix = f[(ty % 4) * 16:(ty % 4) * 16 + 16, (tx % 16) * 16:(tx % 16) * 16 + 16]
    flags, ix = gemlab._edge_mix(ix, at, tx, ty, solids, wall_top(), wall_bottom(), wall_side(True), wall_side(False))
    up0, dn0 = flags[0], flags[1]
    if up0:
        k = ("swall_t", tx % 8) + flags
    elif dn0:
        k = ("swall_b", tx % 8) + flags
    else:
        k = ("swall", tx % 16, ty % 4) + flags
    return k, ix, ix > 0


def metal_tile(at, tx, ty, solids):
    k, ix, mk = rock_tile(at, tx, ty, 1, solids)
    return k, ix


def overhang_tile(at, tx, ty, solids):
    return None


def deco_on_ground(ix, at, tx, ty, solids, key):
    return key, ix



# ---------------------------------------------------------------- Deko (soleil0815s Blatt flug_deko.jpg, Plasmawand)
DK = "flug_deko.jpg"
DECO = STEEL + RUST + (13, 14, 7, 8)


def _fit(ix, W=16, H=16, bottom=True):
    t = np.zeros((H, W), np.uint8)
    h, w = ix.shape
    h = min(h, H); w = min(w, W)
    x0 = (W - w) // 2
    if bottom:
        t[H - h:, x0:x0 + w] = ix[-h:, :w]
    else:
        t[:h, x0:x0 + w] = ix[:h, :w]
    return t


def _girder():
    def mk():
        rgb, al = crop(DK, (362, 138, 1015, 271), 16 / 133)
        return finish(rgb, al, DECO, 1.25)
    return _cache("gird", mk)


def g_pipe(joint):
    """PIPE = waagrechter Stahltraeger mit Kreuzstreben (statt Rohr)."""
    g = _girder()
    if joint:
        return ("sgird", "j"), g[:16, 0:16].copy()
    return ("sgird", 0), g[:16, 24:40].copy()


def _antenna():
    def mk():
        rgb, al = crop(DK, (1151, 22, 1244, 391), 16 / 93)
        return finish(rgb, al, DECO, 1.3)
    return _cache("ant", mk)


def pillar_tile(ty, top, bot):
    """PILLAR = Gittermast mit Warnlichtern (Spitze oben)."""
    a = _antenna()
    if top:
        return ("sant", "t"), _fit(a[:16], bottom=False)
    return ("sant", ty % 2), _fit(a[32 + (ty % 2) * 16:48 + (ty % 2) * 16], bottom=False)


def g_girder(odd):
    a = _antenna()
    return ("sant", 2 + odd), _fit(a[32 + odd * 16:48 + odd * 16], bottom=False)


def stal_tile(var):
    """STAL = Kranhaken an einem Seil (haengt von der Decke)."""
    def mk():
        rgb, al = crop(DK, (548, 560, 609, 715), 16 / 61)
        return finish(rgb, al, DECO, 1.3)
    h = _cache("hook", mk)
    t = np.zeros((16, 16), np.uint8)
    t[:, 7] = 10; t[:, 8] = 1
    hh = min(h.shape[0], 16)
    sub = h[-hh:]
    x0 = (16 - sub.shape[1]) // 2
    if var == 0:
        t[16 - hh:, x0:x0 + sub.shape[1]] = np.where(sub > 0, sub, t[16 - hh:, x0:x0 + sub.shape[1]])
    return ("shook", var), t


def crys_tile(var):
    """CRYS = Warnleuchte auf dem Boden (gruen, pulsiert mit den Leuchtfarben)."""
    t = np.zeros((16, 16), np.uint8)
    t[12:16, 4:12] = 9; t[12, 4:12] = 10; t[15, 4:12] = 1; t[12:16, 4] = 1; t[12:16, 11] = 1
    t[8:12, 6:10] = 7; t[9:11, 7:9] = 8; t[7, 6:10] = 1; t[8:12, 5] = 1; t[8:12, 10] = 1
    if var == 1:
        t = t[:, ::-1].copy()
    return ("slamp", var % 2), t


def grass_tile(var):
    """GRASS = kleine Antenne mit Blinklicht."""
    t = np.zeros((16, 16), np.uint8)
    t[13:16, 5:11] = 10; t[13, 5:11] = 11; t[15, 5:11] = 1
    t[4:13, 7] = 11; t[4:13, 8] = 1
    t[2:4, 6:9] = 13; t[2, 7] = 14
    return ("santn", 0), t


def g_cwall(px, py):
    """0.115: BREAK = soleil0815s zerschiessbare Sperre (flug_sperre.jpg, Stufe 0) - die gruene Plasmasperre gefiel nicht."""
    return barrier(0, px, py)


# ---------------------------------------------------------------- 0.115: Sky Raid komplett (soleil0815s weitere Blaetter)
FX = (1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 14)           # Feuer, Rauch, Truemmer
GREEN = (1, 7, 8, 9, 10, 11, 12, 2, 3, 4)            # Leviathan-Waffen: Gruen, Stahl, Rost


def _fitbox(f, box, W, H, allowed, gain=1.08, smax=1.0, flip=False, ax="c", ay="c", outline=True):
    """Ausschnitt so gross wie moeglich in W x H einpassen (hoechstens Faktor smax)."""
    x0, y0, x1, y1 = box
    s = min((W - 2) / (x1 - x0), (H - 2) / (y1 - y0), smax)
    rgb, al = crop(f, box, s, flip)
    h, w = al.shape
    x = {"c": (W - w) // 2, "l": 1, "r": W - w - 1}[ax]
    y = {"c": (H - h) // 2, "t": 1, "b": H - h - 1}[ay]
    rgb, m = place(rgb, al, W, H, x, y)
    return finish(rgb, m, allowed, gain, outline)


_BOOM = [(30, 60, 470, 360), (1075, 10, 1430, 410), (1440, 10, 1800, 410), (1780, 30, 2100, 400)]


def glider_boom(f=0):
    """Gleiter-Explosion (flug_explosion.jpg Bild 1, 3, 4, 6): Blitz am Rumpf, Feuerball mit Truemmern, Brand, Rauch.
    48 x 32, gleicher Massstab wie der Gleiter, wo es passt."""
    return _cache(("boom", f % 4), lambda: _fitbox("flug_explosion.jpg", _BOOM[f % 4], 48, 32, FX, 1.05, 0.105))


_SHIP = [(70, 320, 482, 475), (586, 320, 1000, 475)]


def smallship(f=0):
    """Kleines Bio-Schiff (flug_kreuzer.jpg untere Reihe, Blick links) - 32 x 24, Triebwerke flackern."""
    return _cache(("ship", f % 2), lambda: _fitbox("flug_kreuzer.jpg", _SHIP[f % 2], 32, 24, ENEMY, 1.12))


def cruiser():
    """Bio-Kreuzer (flug_kreuzer.jpg oben, gespiegelt: Blick links) - 96 x 32, Zwischengegner."""
    return _cache("cruis", lambda: _fitbox("flug_kreuzer.jpg", (646, 25, 1430, 268), 96, 32, ENEMY, 1.12, flip=True))


def satbit(f=0):
    """0.121 (soleil0815: Satelliten 'drangeklatscht', 'passt nicht in den Stil'): eigener kleiner Satellit wie ein
    R-Type-Bit - Stahlkugel mit den weinroten Schalen und dem gluehenden Auge des Pods (flug_pod.jpg), 12 Pixel statt
    des verkleinerten Pods (der bei 16 Pixeln zu Brei wurde); Bild 1 pulsiert mit Lichtkranz."""
    ix = np.zeros((16, 16), int)
    c = 7.5; R = 5.4
    L = np.array([-0.55, -0.65, 0.52]); L /= np.linalg.norm(L)
    for y in range(16):
        for x in range(16):
            dx, dy = x - c, y - c
            r = np.hypot(dx, dy)
            if r <= R:
                z = np.sqrt(max(0.0, R * R - r * r)) / R
                n = np.array([dx / R, dy / R, z]); sh = n @ L
                steel = abs(dx) < 1.7
                if steel:
                    ix[y, x] = 12 if sh > 0.9 else 11 if sh > 0.5 else 10 if sh > 0.0 else 9
                else:
                    ix[y, x] = 12 if sh > 0.975 else 13 if sh > -0.25 else 2
            elif r <= R + 0.85:
                ix[y, x] = 1
    # Auge (wie beim Pod): dunkler Ring, gluehender Kern, Glanzpunkt
    for y in range(16):
        for x in range(16):
            r = np.hypot(x - c, y - c)
            if r <= 2.3:
                ix[y, x] = 9
            if r <= 1.45:
                ix[y, x] = 14 if f % 2 == 0 else 6
    ix[7, 7] = 6 if f % 2 == 0 else 12
    if f % 2:                                  # Puls: das Auge strahlt ueber den Ring hinaus
        for (y, x) in ((5, 7), (5, 8), (10, 7), (10, 8), (7, 5), (8, 5), (7, 10), (8, 10)):
            ix[y, x] = 5
    return ix


def plasmabeam(f=0):
    """0.118 (soleil0815: "komische Strahlen"): Leviathan-Strahl aus soleil0815s Waffenblatt 1 (Mittelstueck, nahtlos):
    64 x 16, Bild 0/1 zwei Stellen des Stuecks (flackert), Bild 2 = duenne Warnlinie (Blatt 2)."""
    def mk(k):
        if k < 2:
            a = _img("flug_lev_waffen1.jpg").astype(float)
            c = a[40:136, 486:890]
            W = round(c.shape[1] * 16 / c.shape[0])
            rgb = pixconv.shrink(c, W, 16)
            t = periodic_x(rgb, 64, 3)
            if k == 1:
                t = np.roll(t, 32, axis=1)[::-1]          # flackert: versetzt und gespiegelt
            ix = to_idx(np.clip(t * 1.05, 0, 255), GREEN)
            m = ~((t[..., 0] > 150) & (t[..., 2] > 150) & (t[..., 1] < 110))
            ix[~m] = 0
        else:
            rgb, al = crop("flug_lev_waffen2.jpg", (240, 285, 496, 322), 1.0)
            rgb = np.asarray(Image.fromarray(rgb.astype(np.uint8)).resize((64, 6), Image.BOX)).astype(float)
            al = np.asarray(Image.fromarray((al * 255).astype(np.uint8)).resize((64, 6), Image.BOX)) > 80
            ix = np.zeros((16, 64), np.uint8)
            ix[5:11] = finish(rgb, al, (1, 7, 8, 9, 10), 1.3, outline=False, dither=False)
            ix[:, 63] = ix[:, 0]
        return ix
    return _cache(("pbeam", f % 3), lambda: mk(f % 3))


def beamburst():
    """0.118: Muendungsfeuer am Leviathan-Kern, wenn der Strahl feuert (Waffenblatt 1, Bild links) - 32 x 24."""
    def mk():
        return _fitbox("flug_lev_waffen1.jpg", (300, 12, 420, 165), 32, 24, GREEN, 1.1, ax="r", outline=False)
    return _cache("bburst", mk)


def levshot(kind, f=0):
    """Leviathan-Geschosse 16 x 10, fliegen nach links: pod (Fleischkapsel), miss (Bio-Rakete),
    fire (Glutkugel der Kapseltraeger, flug_kapseltraeger2_geschosse.jpg)."""
    def mk():
        if kind == "pod":
            box = [(735, 172, 952, 328), (1061, 177, 1269, 319)][f % 2]
            return _fitbox("flug_lev_waffen1.jpg", box, 16, 10, GREEN, 1.35, flip=True)
        if kind == "miss":
            box = [(450, 348, 651, 441), (760, 348, 1000, 441)][f % 2]
            return _fitbox("flug_lev_waffen1.jpg", box, 16, 10, GREEN, 1.35, flip=True)
        box = [(55, 360, 143, 411), (897, 346, 1004, 425)][f % 2]
        return _fitbox("flug_kapseltraeger2_geschosse.jpg", box, 16, 10, FX, 1.1, flip=True)
    return _cache(("lshot", kind, f % 2), mk)


def levring(f=0):
    """Gruene Energiewelle (flug_lev_waffen1.jpg Reihe 4), waechst: 32 x 24."""
    box = [(374, 465, 592, 616), (670, 465, 1000, 616), (1040, 465, 1324, 616)][f % 3]
    return _cache(("ring", f % 3), lambda: _fitbox("flug_lev_waffen1.jpg", box, 32, 24, GREEN, 1.2, outline=False))


def impact(f=0):
    """Einschlag der Gleiterschuesse (flug_kapseltraeger2_geschosse.jpg Blitze): 16 x 16."""
    box = [(1104, 262, 1356, 508), (1410, 327, 1529, 448)][f % 2]
    return _cache(("imp", f % 2), lambda: _fitbox("flug_kapseltraeger2_geschosse.jpg", box, 16, 16, FX, 1.05, outline=False))


_BAR = [(84, 58, 480, 460), (589, 58, 997, 460), (1060, 44, 1561, 487)]


def barrier(stage, px, py):
    """Zerschiessbare Sperre (flug_sperre.jpg) als 2 x 2 Kacheln: Stufe 0 heil, 1 Risse, 2 zerbrochen."""
    def mk():
        rgb, al = crop("flug_sperre.jpg", _BAR[stage], 32 / (_BAR[stage][2] - _BAR[stage][0]))
        rgb, m = place(rgb, al, 32, 32, 0, (32 - al.shape[0]) // 2)
        ix = finish(rgb, m, (1, 9, 10, 11, 2, 3, 7, 8), 1.2)
        # Glutrisse und Lichter aus dem grossen Bild herueberretten (beim Verkleinern verschwinden sie sonst)
        a = _img("flug_sperre.jpg"); x0, y0, x1, y1 = _BAR[stage]
        c = a[y0:y1, x0:x1].astype(float)
        hot = (c[..., 0] > 190) & (c[..., 1] > 60) & (c[..., 1] < 170) & (c[..., 2] < 90)
        grn = (c[..., 1] > 215) & (c[..., 0] < 120) & (c[..., 2] < 120)
        sx = 32 / (x1 - x0); oy = (32 - round((y1 - y0) * sx)) // 2
        for msk, col in ((hot, 14), (grn, 8)):
            ys, xs = np.nonzero(msk)
            for yy, xx in zip((ys * sx).astype(int) + oy, (xs * sx).astype(int)):
                if 0 <= yy < 32 and 0 <= xx < 32 and m[yy, xx] and ix[yy, xx] != 1:
                    ix[yy, xx] = col
        if stage < 2:
            ix[ix == 0] = 1
        return ix
    w = _cache(("bar", stage), mk)
    return ("sbar", stage, px, py), w[py:py + 16, px:px + 16].copy()


def aegis_cell(f=0):
    """Aegis-Energiezelle (aegis_zelle.jpg) 16 x 16: 0 ruhig, 1 hell. Ohne weichen Schein (geht auf dem Amiga nicht)."""
    def mk():
        box = [(129, 101, 465, 416), (1662, 104, 1978, 416)][f % 2]
        rgb, al = crop("aegis_zelle.jpg", box, 15 / (box[3] - box[1]))
        h, w = al.shape
        # Schein weg: nur der Rahmen und der Kern decken (helles Magenta-Gemisch zaehlt nicht)
        sat = rgb.max(-1) - rgb.min(-1)
        pinkish = (rgb[..., 0] > 150) & (rgb[..., 2] > rgb[..., 1] + 10)
        al = al & ~pinkish
        rgb, m = place(rgb, al, 16, 16, (16 - w) // 2, (16 - h) // 2)
        return finish(rgb, m, (1, 9, 10, 11, 12, 6, 5, 14, 4), 1.1)
    return _cache(("cell", f % 2), mk)


def _bg_props(big, s):
    """0.115 Gebaeude aus flug_deko.jpg in die Stadt setzen (Ruine mit Brand, Schlot mit Warnlicht, Funkmast, Kran,
    schwebender Lastkahn) - etwas abgedunkelt, damit sie hinter dem Spielgeschehen bleiben."""
    a = _img("flug_deko.jpg")
    H, W = big.shape[:2]
    items = [((1031, 434, 1312, 712), 46, 40, 1.0), ((112, 36, 248, 733), 92, 150, 1.0),      # Hoehe in Bildpunkten
             ((1154, 25, 1241, 388), 60, 250, 1.0), ((351, 423, 606, 712), 38, 330, 1.0),
             ((1031, 434, 1312, 712), 36, 450, 1.0), ((681, 487, 939, 670), 16, 540, 0.0)]
    base = int(H * 0.86)
    for (x0, y0, x1, y1), sc, px, anchor in items:
        c = a[y0:y1, x0:x1].astype(float); mm = ~_mag(c)
        mm &= ~((c[..., 0] > c[..., 1] + 35) & (c[..., 2] > c[..., 1] + 35))   # auch der rosa Saum gilt als leer
        mm = ndimage.binary_opening(mm, np.ones((2, 2)))
        h = sc; w = max(1, round((x1 - x0) * h / (y1 - y0)))
        if (~mm).any():                                            # Magenta nicht einmischen (Saum)
            ii = ndimage.distance_transform_edt(~mm, return_distances=False, return_indices=True)
            c = c[ii[0], ii[1]]
        rgb = pixconv.shrink(c.astype(float), w, h)
        al = np.asarray(Image.fromarray((mm * 255).astype(np.uint8)).resize((w, h), Image.BOX)) > 140
        fire = (rgb[..., 0] > 170) & (rgb[..., 1] > 60) & (rgb[..., 2] < 90)           # Brandherde leuchten weiter
        rgb = np.where(fire[..., None], rgb * 0.85, rgb * 0.42 + np.array([38, 26, 32]) * 0.58)   # sonst Silhouette im Dunst
        y = base - h if anchor else int(H * 0.5) - h // 2
        for yy in range(h):
            ty = y + yy
            if not 0 <= ty < H:
                continue
            for xx in range(w):
                tx = (px + xx) % W
                if al[yy, xx]:
                    big[ty, tx] = rgb[yy, xx]
    return big


# ---------------------------------------------------------------- Hintergrund
HH = 240                      # Bildhoehe der Stadt im Spiel
TOP = 96                      # Oberkante im Hintergrund (Bildschirm zeigt Zeilen 92.. - Kamera fest auf y=184)
BGOFF = 92


def background(W=640, H=624, top=TOP):
    """Stadt-Silhouette: Bild auf ~270 Zeilen, Oberkante bei 'top'; darueber und im flachen Himmel durchsichtig
    (Copper-Verlauf sky()). Rueckgabe RGB 0..1, Maske."""
    a = _img("flug_hintergrund.jpg")
    h0, w0 = a.shape[:2]
    hh = HH
    s = hh / h0
    big = np.asarray(Image.fromarray(a.astype(np.uint8)).resize((round(w0 * s), hh), Image.LANCZOS)).astype(float)
    while big.shape[1] < W + 60:
        big = np.concatenate([big, big[:, ::-1]], 1)
    big = periodic_x(big, W, 50)
    big = _bg_props(big, s)
    out = np.zeros((H, W, 3)); mk = np.zeros((H, W), bool)
    out[top:top + hh] = big
    # unter dem Bild: dunkler Boden
    out[top + hh:] = big[-1].mean(0) * 0.9
    mk[top + hh:] = True
    # Himmel: Pixel, die der Zeilenfarbe des Himmels gleichen, bleiben durchsichtig
    sk = sky_rows()
    for y in range(hh):
        if y >= int(HH * 0.44):                                   # unterhalb des Horizonts: alles fest
            mk[top + y] = True
            continue
        d = np.abs(big[y] - np.array(sk[min(y, len(sk) - 1)], float)).sum(-1)
        mk[top + y] = d > 30
    mk = ndimage.binary_opening(mk, np.ones((2, 2))) | (np.arange(H)[:, None] >= top + hh)
    out = ndimage.median_filter(out, size=(3, 3, 1))
    return np.clip(out, 0, 255) / 255.0, mk


def sky_rows():
    """Himmelsfarbe je Bildzeile (Median der linken Bildkante, wo nur Himmel ist), im Massstab 270 Zeilen."""
    def mk():
        a = _img("flug_hintergrund.jpg")
        h0 = a.shape[0]
        rows = []
        for y in range(HH):
            yy = int(y * h0 / HH)
            seg = a[yy, 0:1584]
            rows.append(tuple(np.median(seg, 0)))
        return rows
    return _cache("sky", mk)


def sky_line(i, top=TOP):
    """Copper-Himmel: Eintrag i gilt fuer Spielzeile i - 20 (gen.GAMEY_SKY), also Hintergrundzeile i - 20 + BGOFF."""
    rows = sky_rows()
    yy = i - 20 + BGOFF - top
    if yy < 0:
        c = np.array(rows[0]) * max(0.45, 1 + yy / 200)
    else:
        c = np.array(rows[min(yy, len(rows) - 1)])
    return tuple(int(v) for v in c)


# ---------------------------------------------------------------- 0.115: Farben aus soleil0815s Bildern
# Statt der festen Spielpalette (Stahl blaeulich, dadurch wurde sein graues Metall braun/blau) werden die Farben
# 2-11 an die Pixel seiner Sky-Raid-Blaetter angepasst (gedaempfter Lloyd-Schritt: jede Farbe behaelt ihre Rolle -
# Rost-Rampe, Gruen, Stahl-Rampe). 1 Kontur, 12 Weiss, 13 Pod-Rot, 14 Orange, 15 Tuerkis (Kristalle) bleiben.
_TUNE_SRC = [("flug_kapseltraeger.jpg", None), ("flug_kanonenboot.jpg", None), ("flug_leviathan.jpg", None),
             ("flug_turm.jpg", None), ("flug_kreuzer.jpg", None), ("flug_pfeil.jpg", None), ("flug_welle.jpg", None),
             ("flug_sperre.jpg", None), ("flug_pod.jpg", None), (T, (1790, 100, 2064, 420))]


def _tune_pal():
    px = []
    for f, box in _TUNE_SRC:
        a = _img(f)
        if box:
            a = a[box[1]:box[3], box[0]:box[2]]
        m = ndimage.binary_erosion(~_mag(a), np.ones((5, 5)))          # Magenta-Saum weglassen
        step = max(1, int(np.sqrt(m.sum() / 6000)))
        sel = a[::step, ::step][m[::step, ::step]].reshape(-1, 3).astype(float)
        sel = sel[~((sel[:, 0] > sel[:, 1] + 18) & (sel[:, 2] > sel[:, 1] + 18))]
        px.append(sel)
    px = np.concatenate(px)
    pal = np.array(sprites2.FGPAL, float)
    for k_, c_ in {7: (14, 62, 34), 8: (92, 226, 100), 13: (176, 38, 58)}.items():
        pal[k_ - 1] = c_
    tune = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11]
    w = np.array([0.3, 0.45, 0.25])
    for _ in range(8):
        d = (((px[:, None, :] - pal[None]) * w) ** 2).sum(-1)
        near = d.argmin(1) + 1
        for k in tune:
            sel = px[near == k]
            if len(sel) > 200:
                pal[k - 1] = 0.35 * pal[k - 1] + 0.65 * sel.mean(0)
    orig = np.array(sprites2.FGPAL, float)
    for k in (4, 5, 6):                                   # Rost/Glut nur halb hinziehen (Fleischtoene zogen sie ins Rote)
        pal[k - 1] = 0.5 * orig[k - 1] + 0.5 * pal[k - 1]
    # Rampen hell/dunkel geordnet halten
    for grp in ((2, 3, 4, 5, 6), (9, 10, 11), (7, 8)):
        cols = sorted([pal[k - 1] for k in grp], key=lambda c: c @ w)
        for k, c in zip(grp, cols):
            pal[k - 1] = c
    return np.round(pal).astype(int)


_TP = _tune_pal()
PAL[:] = _TP
FGPAL_SKY = {k: tuple(int(v) for v in _TP[k - 1]) for k in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13)}


def __getattr__(name):
    return getattr(gemworld, name)
