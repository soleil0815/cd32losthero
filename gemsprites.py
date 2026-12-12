"""0.69: Gegner, Effekte und Extras aus soleil0815s Gemini-Blaettern (gfxsrc/).

Jede Funktion liefert ein Indexbild (h x w, Werte 0..15 = FGPAL), Blickrichtung links wie die alten Bilder.
Farben 7/8 werden nicht benutzt (die Level faerben sie um).
"""
import numpy as np
import pixconv
from PIL import Image
from scipy import ndimage
import sprites2

G = "/home/claude/lh/gfxsrc/"
PAL = np.array(sprites2.FGPAL, float)
ENEMY = (1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 15)
FIREI = (1, 2, 3, 4, 5, 6, 12, 14)          # 0.82: ohne Pink (13) - Flammenrand dunkelrot statt rosa
_c = {}


def load(f):
    if f not in _c:
        _c[f] = np.asarray(Image.open(G + f).convert("RGB")).astype(float)
    return _c[f]


def fgmask(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mag = (r > 150) & (b > 150) & (g < 115) & (abs(r - b) < 95)
    grid = (r > g + 30) & (b > g + 30) & (r < 160) & (g < 60) & (abs(r - b) < 60)
    return ndimage.binary_opening(~(mag | grid), np.ones((3, 3)))


def boxes(f, minarea=400, gap=6):
    a = load(f); m = fgmask(a)
    lab, n = ndimage.label(ndimage.binary_dilation(m, np.ones((gap, gap))))
    out = []
    for sl in ndimage.find_objects(lab):
        if sl is not None and (m[sl] & (lab[sl] > 0)).sum() >= minarea:
            out.append((sl[1].start, sl[0].start, sl[1].stop, sl[0].stop))
    return out


def _to_idx_plain(rgb, allowed, pal=None):
    P = (PAL if pal is None else np.asarray(pal, float))[np.array(allowed) - 1]   # 0.104: Palette des Levels moeglich
    w = np.array([0.35, 0.45, 0.2])
    d = (((rgb[..., None, :] - P) * w) ** 2).sum(-1)
    return np.array(allowed)[d.argmin(-1)]

def to_idx(rgb, allowed, pal=None):
    """0.115: mit leichtem 2x2-Raster fuer Zwischentoene (pixconv) - nur fuer Bildflaechen (H x W x 3)."""
    if np.ndim(rgb) == 3 and min(np.shape(rgb)[:2]) >= 2:
        return pixconv.to_idx_dither(np.asarray(rgb, float), allowed, (PAL if pal is None else np.asarray(pal, float)), (0.35, 0.45, 0.2))
    return _to_idx_plain(rgb, allowed, pal)


SHARP = 0.0


def frames(f, bxs, H, w, h, flip=True, allowed=ENEMY, keep_main=True, bottom=True, outline=True, gain=1.45, rim=True,
           anchor_body=True, pal=None, sharp=None):
    """Ausschnitte bxs (gleicher Massstab: groesste Hoehe -> H) in h x w Bilder setzen."""
    a = load(f); m = fgmask(a)
    s = H / max(b[3] - b[1] for b in bxs)
    out = []
    for (x0, y0, x1, y1) in bxs:
        c = a[y0:y1, x0:x1]; mm = m[y0:y1, x0:x1].copy()
        if keep_main:
            lab, n = ndimage.label(mm)
            if n > 1:
                sz = ndimage.sum(mm, lab, range(1, n + 1))
                mm = np.isin(lab, [i + 1 for i, v in enumerate(sz) if v > sz.max() * 0.06])
        idx = ndimage.distance_transform_edt(~mm, return_distances=False, return_indices=True)
        c = c[idx[0], idx[1]]
        W2 = max(1, round((x1 - x0) * s)); H2 = max(1, round((y1 - y0) * s))
        rgb = pixconv.resize(Image.fromarray(c.astype(np.uint8)), (W2, H2)).astype(float)
        if (SHARP if sharp is None else sharp) > 0:   # 0.129: nach dem Verkleinern leicht nachschaerfen (Held, Gegner, Bosse)
            k_ = SHARP if sharp is None else sharp
            rgb = np.clip(rgb + k_ * (rgb - ndimage.gaussian_filter(rgb, (0.8, 0.8, 0))), 0, 255)
        rgb = np.clip(rgb * gain, 0, 255)
        al = np.asarray(Image.fromarray((mm * 255).astype(np.uint8)).resize((W2, H2), Image.BOX)) > 120
        if rim:                                   # Lichtkante oben links: hebt die Figur vom dunklen Hintergrund ab
            edge = al & ~ndimage.binary_erosion(al)
            lit = al & ~edge & (np.roll(edge, 1, 0) | np.roll(edge, 1, 1))
            rgb[lit] = np.clip(rgb[lit] * 1.5 + 20, 0, 255)
        ix = to_idx(rgb, allowed, pal); ix[~al] = 0
        if flip:
            ix = ix[:, ::-1]
        # ins Zielbild setzen (unten oder mittig). 0.72: waagerecht nach dem Oberkoerper (Schwerpunkt der oberen
        # Haelfte) statt nach der Bildbreite - sonst wackeln Laufbilder unterschiedlicher Breite seitlich
        t = np.zeros((h, w), int)
        hh, ww = ix.shape
        top_ = ix[:max(1, hh // 2)] > 0
        cx_ = np.where(top_)[1].mean() if top_.any() else ww / 2
        ox = int(round(w / 2 - cx_)) if anchor_body else (w - ww) // 2
        oy = (h - hh) if bottom else (h - hh) // 2
        for y in range(hh):
            for x in range(ww):
                Y, X = y + oy, x + ox
                if 0 <= Y < h and 0 <= X < w and ix[y, x]:
                    t[Y, X] = ix[y, x]
        if outline:
            mk = t > 0
            ring = ndimage.binary_dilation(mk) & ~mk
            t[ring] = 1
        out.append(t)
    return out


def _sorted(f, **kw):
    return sorted(boxes(f, **kw), key=lambda b: b[0])


def _cache(key, fn):
    if key not in _c:
        _c[key] = fn()
    return _c[key]


# ---------------------------------------------------------------- Gegner (32 x 24 / 32 x 32)
def beetle(f):
    fr = _cache("beetle", lambda: frames("input_file_24.png", _sorted("input_file_24.png"), 20, 32, 24))
    return fr[f % 4]


def trooper(f):
    def mk():
        bx = [b for b in _sorted("input_file_28.png") if b[3] - b[1] > 100][:7]
        sel = [bx[i] for i in (1, 2, 4, 5)]          # 4 Laufbilder
        return frames("input_file_28.png", sel, 31, 32, 32)
    return _cache("trooper", mk)[f % 4]


def drone(f):
    fr = _cache("drone", lambda: frames("input_file_26.png", _sorted("input_file_26.png"), 22, 32, 24, bottom=False))
    return fr[f % 4]


def swarm(f):
    fr = _cache("swarm", lambda: frames("gegner_schwarm.jpg", _sorted("gegner_schwarm.jpg"), 18, 32, 24, flip=False, bottom=False))
    return fr[f % 4]


def turret(f):
    def mk():
        # 0.98: soleil0815s neues Geschuetz (Gatling auf Sockel): Bild 0 ruhig, Bild 1 feuert. Quelle schaut nach rechts
        # (das Feuer-Bild auf dem Blatt nach links - wird gespiegelt), frames() spiegelt beide nach links.
        src = Image.open(G + "geschuetz_l1.jpg").convert("RGB")
        a = src.crop((82, 60, 520, 450))
        b = src.crop((1520, 60, 2010, 450)).transpose(Image.FLIP_LEFT_RIGHT)
        comp = Image.new("RGB", (a.width + b.width + 60, 390), (255, 0, 255))
        comp.paste(a, (0, 0)); comp.paste(b, (a.width + 60, 0))
        comp.save(G + "geschuetz_l1_comp.png")
        _c.pop("geschuetz_l1_comp.png", None)
        bx = _sorted("geschuetz_l1_comp.png")
        bx = sorted(bx, key=lambda q: (q[2] - q[0]) * (q[3] - q[1]), reverse=True)[:2]
        bx = sorted(bx)
        return frames("geschuetz_l1_comp.png", bx, 22, 32, 24)
    return _cache("turret", mk)[f % 2]


def hopper(f):
    def mk():
        bx = _sorted("gegner_springer.jpg")
        return frames("gegner_springer.jpg", [bx[0], bx[1]], 23, 32, 24)
    return _cache("hopper", mk)[f % 2]


# ---------------------------------------------------------------- Effekte
def explosion(f):
    def mk():
        bx = [(10 + k * 171 + 8, 299 + 8, 10 + k * 171 + 156, 299 + 161) for k in range(8)]
        sel = [bx[i] for i in (1, 2, 3, 5)]
        return frames("explosion_klein.jpg", sel, 32, 32, 32, flip=False, allowed=(1, 2, 3, 4, 5, 6, 10, 11, 12, 13, 14),
                      bottom=False, outline=False, keep_main=False, gain=1.0, rim=False)
    return _cache("expl", mk)[f % 4]


def fireball(f):
    def mk():
        bx = _sorted("input_file_22.png")
        return frames("input_file_22.png", [bx[0], bx[2]], 10, 16, 10, flip=True, allowed=FIREI, bottom=False, gain=1.0, rim=False)
    return _cache("fireball", mk)[f % 2]


def jet(f):
    """0.82: Feuerduese 32 x 64 (vorher 16 breit - Flamme war zusammengequetscht). Bilder: 0 Zuendflamme,
    1 aufsteigend, 2/3 volle Saeule (3 gespiegelt und versetzt: Flackern), 4 sinkend, 5 Ausklingen mit Rauch."""
    def mk():
        a = load("feuerduese.jpg"); m = fgmask(a)
        bx = []
        for k in range(4):
            x0, x1 = k * 344, (k + 1) * 344
            ys, xs = np.where(m[:, x0:x1])
            bx.append((x0 + xs.min(), ys.min(), x0 + xs.max() + 1, ys.max() + 1))
        fr = frames("feuerduese.jpg", bx, 64, 32, 64, flip=False, allowed=FIREI + (9, 10, 11), keep_main=False, gain=1.08,
                    rim=False, anchor_body=False)
        def nozzle_fix(t):                                  # Duese immer gleich: unten mittig aus Bild 2
            return t
        def core(t):                                        # weisser Kern nur in der Mitte, Rand gelb gesprenkelt
            t = t.copy(); body = t[:-12] > 0
            d = ndimage.distance_transform_edt(body)
            w = t[:-12]
            yy, xx = np.mgrid[0:w.shape[0], 0:w.shape[1]]
            hot = w == 12
            w[hot & (d < 4)] = 14
            w[hot & (d >= 4) & (d < 7)] = 6
            w[hot & (d >= 4) & (d < 7) & ((xx + yy) % 2 == 0)] = 12
            return t
        fr = [core(t) for t in fr]
        full2 = np.zeros_like(fr[2])
        flipped = fr[2][:, ::-1]
        full2[:-1] = flipped[1:]                            # gespiegelt und 1 Pixel hoeher: lebendiges Flackern
        full2[-12:] = fr[2][-12:]                           # Duese bleibt stehen
        sink = fr[1][:, ::-1].copy(); sink[-12:] = fr[1][-12:]
        return [fr[0], fr[1], fr[2], full2, sink, fr[3]]
    return _cache("jet", mk)[f % 6]


# ---------------------------------------------------------------- Extras (16 x 16)
def _extra(row, k=0):
    def mk():
        bx = sorted(boxes("extras.jpg"), key=lambda b: (b[1] // 200, b[0]))
        return bx
    bx = _cache("extrasbx", mk)
    b = [x for x in bx if (x[1] // 200) == [0, 1, 2][row]][k]
    return frames("extras.jpg", [b], 14, 16, 16, flip=False, bottom=False)[0]


def heart():
    return _cache("heart", lambda: _extra(0, 0))


def oneup():
    return _cache("oneup", lambda: _extra(1, 0))


def powercap():
    return _cache("pcap", lambda: _extra(2, 0))


def weaponbox(letter):
    """Waffenkapseln: Kaesten S L B M W aus dem HUD-Blatt."""
    def mk():
        bx = sorted(boxes("hud_symbole2.jpg", minarea=100), key=lambda b: (b[1] // 250, b[0]))
        top = [b for b in bx if b[1] < 250][2:5]          # S, L(hell), L
        mid = [b for b in bx if 250 <= b[1] < 520][0:3]   # B, M, W
        d = {"S": top[0], "L": top[1], "B": mid[0], "M": mid[1], "W": mid[2]}
        return {k: frames("hud_symbole2.jpg", [v], 15, 16, 16, flip=False, bottom=False, outline=False, gain=1.1, rim=False)[0] for k, v in d.items()}
    return _cache("wbox", mk)[letter]


def crystal():
    import gemitems                                    # 0.123: Kristall aus soleil0815s Gemini-Blatt (hochkant)
    return _cache("crys2", lambda: gemitems.item("crystal", PAL))


if __name__ == "__main__":
    P = np.array([(255, 0, 255)] + sprites2.FGPAL, np.uint8)
    rows = []
    for fn, n in ((beetle, 4), (trooper, 4), (drone, 4), (swarm, 4), (turret, 2), (hopper, 2), (explosion, 4), (fireball, 2)):
        fr = [np.pad(fn(k), 1) for k in range(n)]
        h = max(x.shape[0] for x in fr)
        fr = [np.pad(x, ((0, h - x.shape[0]), (0, 0))) for x in fr]
        rows.append(np.concatenate(fr, 1))
    W = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 0), (0, W - r.shape[1]))) for r in rows]
    im = np.concatenate(rows, 0)
    Image.fromarray(P[im]).resize((im.shape[1] * 4, im.shape[0] * 4), Image.NEAREST).save("/tmp/p/gemsprites.png")
    ex = [heart(), oneup(), powercap(), crystal()] + [weaponbox(k) for k in "SLBMW"] + [jet(k) for k in range(4)]
    ex = [np.pad(np.pad(x, ((0, 64 - x.shape[0]), (0, 0))), 1) for x in ex]
    im = np.concatenate(ex, 1)
    Image.fromarray(P[im]).resize((im.shape[1] * 5, im.shape[0] * 5), Image.NEAREST).save("/tmp/p/gemextras.png")


# ---------------------------------------------------------------- Boss 1: Stahlskorpion
def boss1(f):
    """144 x 96: Panzerkoerper (Blick links), Bild 1 mit hell gluehendem Kern."""
    def mk():
        bx = _sorted("input_file_17.png")
        body = frames("input_file_17.png", [bx[0]], 84, 128, 92, flip=False)[0]
        t = np.zeros((96, 144), int); t[2:94, 8:136] = body
        t2 = t.copy(); t2[t2 == 15] = 12
        return [t, t2]
    return _cache("boss1", mk)[f % 2]


def bclaw(f):
    """32 x 24 Schere: Bild 0 offen, 1 zu (Blick links)."""
    def mk():
        bx = _sorted("boss1_schere.jpg")
        return frames("boss1_schere.jpg", bx[:2], 24, 32, 24, flip=True, bottom=False)
    return _cache("bclaw", mk)[f % 2]


def bseg(f):
    """16 x 16 Schwanzglied (0) und Stachel (1)."""
    def mk():
        seg = frames("input_file_17.png", [(686, 285, 800, 372)], 15, 16, 16, flip=False, bottom=False)[0]
        sting = frames("input_file_17.png", [(890, 295, 989, 480)], 16, 16, 16, flip=False, bottom=False)[0]
        return [seg, sting]
    return _cache("bseg", mk)[f % 2]


# ---------------------------------------------------------------- Muendungsfeuer, Funken, Feuerschale, Kampflaeufer


def torch(f):
    """16 x 32 Feuerschale: Schale aus dem Deko-Blatt, Flamme aus dem Feuerduesen-Blatt (4 Bilder, flackernd)."""
    def mk():
        bowl = frames("welt1_deko.jpg", [(1248, 100, 1344, 190)], 10, 16, 10, flip=False, allowed=(1, 2, 3, 4, 5, 6, 9, 10, 11, 14),
                      gain=1.1, rim=False)[0]
        a = load("feuerduese.jpg"); m = fgmask(a)
        x0, x1 = 344, 688                          # zweites Bild: mittlere Flamme
        ys, xs = np.where(m[:, x0:x1])
        fl_box = (x0 + xs.min(), ys.min(), x0 + xs.max() + 1, ys.max() - 60)
        flame = frames("feuerduese.jpg", [fl_box], 24, 16, 24, flip=False, allowed=FIREI, keep_main=False, gain=1.0, rim=False,
                       outline=False)[0]
        res = []
        for k in range(4):
            fl = flame.copy()
            if k in (1, 3):
                fl = fl[:, ::-1]
            if k == 2:
                fl = np.vstack([fl[2:], np.zeros((2, 16), int)])
            t = np.zeros((32, 16), int)
            t[0:24][fl > 0] = fl[fl > 0]
            t[22:32][bowl > 0] = bowl[bowl > 0]
            res.append(t)
        return res
    return _cache("torch", mk)[f % 4]


def walker(f):
    """48 x 48 Kampflaeufer (Zwischenboss): Bilder 0-3 Laufen, 4 Feuern. Blick links."""
    def mk():
        bx = _sorted("zwischenboss.jpg")
        fr = frames("zwischenboss.jpg", bx[:4], 46, 48, 48)
        # Feuerbild: gleicher Massstab wie die Laufbilder, Koerper an derselben Stelle (Blitz ragt links heraus)
        fire = frames("zwischenboss.jpg", [bx[4]], round(46 * (bx[4][3] - bx[4][1]) / max(b[3] - b[1] for b in bx[:4])), 64, 48)[0]
        ref = fr[0] > 0; cxr = np.where(ref)[1].max()
        cxf = np.where(fire > 0)[1].max()
        sh = cxr - cxf + 8
        fire2 = np.zeros((48, 48), int)
        for x in range(64):
            X = x + sh - 8
            if 0 <= X < 48:
                fire2[:, X] = fire[:, x]
        return fr + [fire2]
    return _cache("walker", mk)[f % 5]


_LUM = {i + 1: sum(c) / 3 for i, c in enumerate(sprites2.FGPAL)}
_DARKEN = {11: 2, 12: 3, 10: 9, 4: 2, 5: 3, 6: 4, 3: 2, 9: 9, 2: 2, 14: 4, 13: 2, 15: 9}
_LIGHTEN = {2: 10, 9: 10, 10: 11, 3: 11, 4: 11, 1: 1, 11: 11, 5: 12, 6: 12, 14: 14, 13: 13, 15: 15, 12: 12}


def swap_legs(t, y0=28):
    """0.78: Beine tauschen (helles <-> dunkles Bein) unterhalb der Huefte. Gemini hat im Lauf-Blatt immer
    dasselbe Bein vorn - mit getauschten Farben ist das andere Bein vorn (zweite Haelfte des Doppelschritts).
    Zuordnung je Pixel nach Farbe: grau (10-12) = helles Bein, dunkelbraun (2, 9) = dunkles Bein,
    Rost/Zwischentoene nach der Mehrheit der Umgebung (auch wenn sich die Beine ueberkreuzen)."""
    t = t.copy(); sub = t[y0:]
    L = np.isin(sub, (10, 11, 12)).astype(float); D = np.isin(sub, (2, 9)).astype(float)
    k = np.ones((7, 7))
    nl = ndimage.convolve(L, k, mode="constant"); nd = ndimage.convolve(D, k, mode="constant")
    out = sub.copy()
    for y in range(sub.shape[0]):
        for x in range(sub.shape[1]):
            v = sub[y, x]
            if v <= 1:
                continue
            light = L[y, x] > 0 or (not D[y, x] and nl[y, x] > nd[y, x])
            out[y, x] = _DARKEN.get(v, v) if light else _LIGHTEN.get(v, v)
    t[y0:] = out
    return t


def walker3(f):
    """0.80: Kampflaeufer aus soleil0815s drittem Lauf-Blatt kampflaeufer_lauf3.jpg (Eiroboter, nahes Bein hell,
    fernes dunkel). Gemini-Reihenfolge stimmte nicht; sortiert nach dem dunklen Bein: vorn aufgesetzt (0) ->
    unter dem Koerper (3) -> hinten (7) -> angehoben (1) -> schwingt vor (2) -> greift vor (6). Das helle Bein
    laeuft dabei genau gegenlaeufig. 6 Laufbilder + Feuerbild (Bild 0; das Muendungsfeuer zeichnet game.s als eigenes Bild). 48 x 48, Blick links."""
    def mk():
        bx = sorted(boxes("kampflaeufer_lauf3.jpg"), key=lambda b: (round(b[1] / 300), b[0]))
        allf = frames("kampflaeufer_lauf3.jpg", bx, 46, 48, 48)
        fr = [allf[i] for i in (0, 3, 7, 1, 2, 6)]
        fr[5] = np.concatenate([fr[5][2:], np.zeros((2, 48), int)], 0)   # Bild 6 im Blatt tief geduckt: Einknicken halbieren
        fire = fr[0].copy()                                 # 0.128: Muendungsfeuer ist ein eigenes Bild (MUZ, game.s)
        return fr + [fire]
    return _cache("walker3", mk)[f % 7]


def bullets():
    """Heldengeschosse 16 x 5 (Sprite 4, Farben 1-3 = dunkel, mittel, hell) aus dem Schuss-Blatt."""
    a = load("schuesse_held.jpg"); m = fgmask(a)

    def shape(box, W, H=5):
        x0, y0, x1, y1 = box
        c = a[y0:y1, x0:x1]; mm = m[y0:y1, x0:x1]
        rgb = pixconv.resize(Image.fromarray(c.astype(np.uint8)), (W, H)).astype(float)
        al = np.asarray(Image.fromarray((mm * 255).astype(np.uint8)).resize((W, H), Image.BOX)) > 90
        lum = rgb.mean(-1)
        ix = np.where(lum > 200, 3, np.where(lum > 120, 2, 1)); ix[~al] = 0
        t = np.zeros((5, 16), int); t[:, (16 - W) // 2:(16 - W) // 2 + W] = ix
        return t
    # 0.99 (soleil0815: "Metallkugeln statt brauner Kugeln"): Rebound-Kugel als Stahlkugel mit Glanzpunkt oben links
    # (die Farben 1-3 werden im Spiel bei dieser Waffe stahlgrau, game.s ball_pal)
    ball = rebound_ball()
    # 0.108 (soleil0815: "der Schuss sieht grobschlaechtig aus, eher wie eine Rakete"): schlanker Energiebolzen,
    # 3 Pixel hoch, 11 lang - heller Kern vorn, kurzer Schweif
    bolt = np.zeros((5, 16), int)
    bolt[1, 7:13] = [1, 1, 2, 2, 2, 1]
    bolt[2, 3:15] = [1, 1, 1, 2, 2, 2, 3, 3, 3, 3, 3, 2]
    bolt[3, 7:13] = [1, 1, 2, 2, 2, 1]
    # 0.112 (soleil0815: "die Rakete fuer beides verwenden"): Heldenrakete in der Form von soleil0815s Rakete (Blatt
    # geschosse5, die der Schmelzkoloss seit 0.101 schiesst) - Spitze rechts, Ringband, Leitwerk, Flamme hinten.
    # Im Spiel blau-tuerkis (game.s ball_pal), damit man sie von der roten Boss-Rakete unterscheidet.
    missile = np.array([[0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
                        [0, 3, 0, 1, 2, 2, 2, 1, 2, 2, 2, 2, 2, 1, 0, 0],
                        [3, 3, 3, 1, 3, 3, 3, 1, 3, 3, 3, 3, 3, 3, 2, 0],
                        [0, 3, 0, 1, 2, 2, 2, 1, 2, 2, 2, 2, 2, 1, 0, 0],
                        [0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]])
    return {"bolt": bolt, "ball": ball, "missile": missile}


def wallflame(f):
    """16 x 32 Flamme ohne Schale fuer die Feuerwand (4 Bilder)."""
    def mk():
        a = load("feuerduese.jpg"); m = fgmask(a)
        x0, x1 = 344, 688
        ys, xs = np.where(m[:, x0:x1])
        box = (x0 + xs.min(), ys.min(), x0 + xs.max() + 1, ys.max() - 60)
        fl = frames("feuerduese.jpg", [box], 32, 16, 32, flip=False, allowed=FIREI, keep_main=False, gain=1.0, rim=False,
                    outline=False)[0]
        return [fl, fl[:, ::-1], np.vstack([fl[3:], np.zeros((3, 16), int)]), np.vstack([fl[3:], np.zeros((3, 16), int)])[:, ::-1]]
    return _cache("wallf", mk)[f % 4]


# ---------------------------------------------------------------- 0.72: Kastenbuchstaben wie im Original (P, R) und Splitter
def _glyph_mask(ch, h=10):
    from PIL import ImageFont, ImageDraw
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
    im = Image.new("L", (20, 20), 0); d = ImageDraw.Draw(im); d.fontmode = "1"
    d.text((2, 0), ch, font=f, fill=255)
    m = np.array(im) > 0
    ys, xs = np.where(m); m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    hh, ww = m.shape
    yi = (np.arange(h) * hh / h).astype(int); w = max(5, round(ww * h / hh))
    xi = (np.arange(w) * ww / w).astype(int)
    return m[yi][:, xi]


def letterbox(src_letter, ch, main, hi, dark):
    """Kasten aus soleil0815s Blatt nehmen, Buchstaben ersetzen (Farbe main, Glanz hi, Schatten dark)."""
    b = weaponbox(src_letter).copy()
    inner = b[3:13, 3:13]
    vals, cnt = np.unique(inner[inner > 0], return_counts=True)
    dark_ = [(c, v) for v, c in zip(vals, cnt) if PAL[v - 1].sum() < 330]       # Kastengrund ist dunkel, der Buchstabe hell
    bg = max(dark_)[1] if dark_ else vals[cnt.argmax()]
    b[3:13, 3:13] = bg
    g = _glyph_mask(ch, 9)
    hh, ww = g.shape; oy, ox = 3 + (10 - hh) // 2, 3 + (10 - ww) // 2
    for y in range(hh):
        for x in range(ww):
            if g[y, x]:
                b[oy + y, ox + x] = hi if (y < 2 or (x == 0 and y < hh - 1)) else main
                if oy + y + 1 < 13 and ox + x + 1 < 13 and not (y + 1 < hh and x + 1 < ww and g[y + 1, x + 1]):
                    if b[oy + y + 1, ox + x + 1] == bg:
                        b[oy + y + 1, ox + x + 1] = dark
    return b


def box_P():
    return _cache("boxP", lambda: letterbox("S", "P", 14, 6, 1))


def box_R():
    return _cache("boxR", lambda: letterbox("B", "R", 13, 12, 1))


def debris(f):
    """16 x 8 Truemmer. 0.108 (soleil0815: "zerbroeselt in Quadrate"): Bild 0 unregelmaessiger Felsbrocken (braun,
    Licht oben links), Bild 1 gezackter Metallsplitter (stahlgrau mit Glanzkante) - keine Rechtecke mehr."""
    def poly(pts):
        from PIL import ImageDraw
        im = Image.new("L", (16, 8), 0); ImageDraw.Draw(im).polygon(pts, fill=1)
        return np.array(im) > 0

    def mk():
        rock = poly([(3, 3), (6, 0), (10, 1), (12, 3), (11, 6), (7, 7), (4, 6)])
        t0 = np.zeros((8, 16), int)
        yy, xx = np.mgrid[0:8, 0:16]
        lit = (xx - 7) * -0.5 + (yy - 3.5) * -1.0         # Licht von oben links
        t0[rock] = np.where(lit[rock] > 1.2, 4, np.where(lit[rock] > -1.0, 3, 2))
        t0[rock & ~ndimage.binary_erosion(rock)] = 1
        t0[2, 6] = 4; t0[5, 9] = 2                           # Kante / Riss
        shard = poly([(2, 5), (8, 1), (13, 0), (11, 3), (14, 5), (7, 7)])
        t1 = np.zeros((8, 16), int)
        t1[shard] = 9
        t1[shard & ~ndimage.binary_erosion(shard)] = 8
        for x, y in ((8, 2), (9, 1), (10, 1), (11, 1), (7, 3)):
            if shard[y, x]: t1[y, x] = 11
        for x, y in ((6, 4), (9, 3), (10, 4)):
            if shard[y, x]: t1[y, x] = 10
        return [t0, t1]
    return _cache("debris108", mk)[f % 2]


# 0.73 (soleil0815): Waffenkaesten farbig - P gruen, R orange, W blau, L rot, M gelb; Rahmen leuchtet in der Kastenfarbe
BOXRAMP = {"P": (7, 8, 12), "R": (4, 5, 6), "W": (10, 15, 12), "L": (2, 13, 12), "M": (5, 14, 12),
           "B": (11, 12, 12)}             # 0.81: B = Bombe (weiss)


def colorbox(ch):
    def mk():
        dk, md, hi = BOXRAMP[ch]
        b = np.zeros((16, 16), int)
        b[:, :] = 1
        b[1:15, 1:15] = md
        b[1, 1:15] = hi; b[1:15, 1] = hi                      # Licht oben links
        b[14, 1:15] = dk; b[1:15, 14] = dk
        b[3:13, 3:13] = 1                                      # dunkles Fenster
        b[4:12, 4:12] = 9
        for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):    # Nieten
            b[y, x] = 12 if (x, y) == (2, 2) else dk
        import pixfont                                         # klare 5x7-Pixelschrift, fett (doppelte Spalten)
        m = pixfont.text_mask(ch, 16)
        ys, xs = np.where(m)
        g = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        g = g | np.pad(g, ((0, 0), (1, 0)))[:, :-1]
        g = np.pad(g, ((0, 0), (0, 1))); g[:, -1] |= g[:, -2]
        hh, ww = g.shape
        oy, ox = 4 + (8 - hh) // 2, 4 + (8 - ww) // 2
        for y in range(hh):
            for x in range(ww):
                if g[y, x] and 0 <= ox + x < 12:
                    b[oy + y, ox + x] = hi if y == 0 else md
                    if oy + y + 1 < 12 and ox + x + 1 < 12 and not (y + 1 < hh and x + 1 < ww and g[y + 1, x + 1]):
                        if b[oy + y + 1, ox + x + 1] == 9:
                            b[oy + y + 1, ox + x + 1] = 1
        return b
    return _cache("cbox" + ch, mk)


def rebound_ball():
    """0.101: soleil0815s Rebound-Kugel (rebound_kugel.jpg, erste Kugel) als Sprite 16 x 8 (0.103: kleiner, passend
    zu den anderen Waffen - soleil0815: "zu gross"), drei Farben:
    1 Stahl dunkel, 2 gluehender Rand (orange), 3 Glanzlicht - game.s ball_pal setzt sie bei dieser Waffe."""
    a = load("rebound_kugel.jpg")[338:606, 0:296]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mag = (r > 170) & (b > 170) & (g < 100)
    lum = (r + g + b) / 3
    ora = (r > 140) & (g < 150) & (b < 90) & ~mag
    lig = (lum > 150) & ~mag & ~ora
    cls = np.where(mag, 0, np.where(ora, 2, np.where(lig, 3, 1)))
    H_, W_ = 8, 8
    out = np.zeros((H_, 16), int)
    ch, cw = a.shape[0] / H_, a.shape[1] / W_
    for y in range(H_):
        for x in range(W_):
            blk = cls[int(y * ch):int((y + 1) * ch), int(x * cw):int((x + 1) * cw)]
            cnt = np.bincount(blk.ravel(), minlength=4)
            if cnt[0] <= 0.55 * blk.size:
                cnt[0] = 0
                out[y, x + 4] = int(np.argmax(cnt))
    return out


def boss_shot(kind, f):
    """0.101 soleil0815s Geschoss-Blaetter: Boss-Schuesse 16 x 10 - Plasma-Orb (Skorpion), Rakete (Schmelzkoloss),
    Rotorblatt (Robo-Aal). Je 2 Bilder."""
    def mk():
        if kind == "orb":
            bx = [(418, 206, 599, 315), (851, 207, 1011, 315)]
            return frames("geschosse3.jpg", bx, 10, 16, 10, flip=False, allowed=FIREI, bottom=False, rim=False,
                          anchor_body=False, gain=1.1)
        if kind == "rocket":
            bx = [(260, 412, 466, 486), (549, 412, 703, 486)]
            fr = frames("geschosse5.jpg", bx, 7, 16, 10, flip=False, allowed=FIREI, bottom=False, rim=False,
                        anchor_body=False, gain=1.1)
            return fr
        bx = [(287, 560, 406, 678), (635, 560, 754, 678)]
        return frames("geschosse4.jpg", bx, 10, 16, 10, flip=False, bottom=False, rim=False, anchor_body=False)
    return _cache("bshot_" + kind, mk)[f % 2]


# ---------------------------------------------------------------- Extras (0.123: aus items_gemini.jpg, siehe gemitems.py)
def capsule(kind, bright=False):
    """0.123: aus soleil0815s Gemini-Blatt items_gemini.jpg (gemitems) - Scheiben statt Pillen, Herz, Helm, Satellit."""
    import gemitems
    return gemitems.item(kind, PAL)
