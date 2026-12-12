"""0.69: Level-1-Welt aus soleil0815s Gemini-Blaettern (gfxsrc/welt1_*.jpg).

Liefert periodische Index-Texturen (Werte 1..15 = FGPAL) fuer tiles2.build_fg:
  fill(grey)     64x64 Fuellung (Felsbrocken), nahtlos
  top(grey)      64 x 32 Oberkante; Zeilen ueber GROUND sind die Hoecker (Kachel darueber)
  ceil(grey)     64 x 32 Unterkante (Decke) mit Hoeckern nach unten
  side(grey)     16 x 64 linke Kante (rechte = gespiegelt)
und den Hintergrund (RGB, nahtlos 640 breit).
"""
import os
import numpy as np
import pixconv
from PIL import Image
from scipy import ndimage
import sprites2

G = "/home/claude/lh/gfxsrc/"
S = 0.32                       # Massstab Gemini -> Amiga (Felsbrocken ~15-25 px)
PAL = np.array(sprites2.FGPAL, float)
ROCKI = (1, 2, 3, 4, 5, 6)     # braune Rampe
GREY = {1: 1, 2: 1, 3: 9, 4: 10, 5: 11, 6: 12}     # braun -> grauer Hoehlenfels

_c = {}


def _img(f):
    if f not in _c:
        _c[f] = np.asarray(Image.open(G + f).convert("RGB")).astype(float)
    return _c[f]


def _mag(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (r > 165) & (b > 165) & (g < 125)


def _piece(f, box, s=S):
    a = _img(f); x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1]; m = ~_mag(c)
    m = ndimage.binary_opening(m, np.ones((3, 3)))
    idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
    c = c[idx[0], idx[1]]
    W = max(1, round((x1 - x0) * s)); H = max(1, round((y1 - y0) * s))
    rgb = pixconv.resize(Image.fromarray(c.astype(np.uint8)), (W, H)).astype(float)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BOX)) > 128
    return rgb, al


def _to_idx_plain(rgb, allowed):
    """Naechste erlaubte FGPAL-Farbe (gewichtet: Helligkeit zaehlt mehr)."""
    P = PAL[np.array(allowed) - 1]
    w = np.array([0.35, 0.45, 0.2])
    d = (((rgb[..., None, :] - P) * w) ** 2).sum(-1)
    return np.array(allowed)[d.argmin(-1)]

def to_idx(rgb, allowed):
    """0.115: mit leichtem 2x2-Raster fuer Zwischentoene (pixconv) - nur fuer Bildflaechen (H x W x 3)."""
    if np.ndim(rgb) == 3 and min(np.shape(rgb)[:2]) >= 2:
        return pixconv.to_idx_dither(np.asarray(rgb, float), allowed, PAL, (0.35, 0.45, 0.2))
    return _to_idx_plain(rgb, allowed)


def _seam_cols(err):
    """Minimaler senkrechter Schnitt durch err (H x o): liefert je Zeile die Schnittspalte."""
    H, o = err.shape
    E = err.copy(); back = np.zeros((H, o), int)
    for y in range(1, H):
        for x in range(o):
            lo, hi = max(0, x - 1), min(o, x + 2)
            k = lo + int(np.argmin(E[y - 1, lo:hi])); back[y, x] = k; E[y, x] += E[y - 1, k]
    path = np.zeros(H, int); path[-1] = int(np.argmin(E[-1]))
    for y in range(H - 1, 0, -1):
        path[y - 1] = back[y, path[y]]
    return path


def periodic_x(t, P, o):
    """t (H x >=P+o) -> H x P, rechts/links nahtlos ueber einen Schnitt entlang dunkler Fugen."""
    t = t[:, :P + o].copy()
    err = ((t[:, P:P + o] - t[:, :o]) ** 2).sum(-1) if t.ndim == 3 else (t[:, P:P + o] - t[:, :o]) ** 2
    path = _seam_cols(err)
    out = t[:, :P].copy()
    for y in range(t.shape[0]):
        out[y, :path[y]] = t[y, P:P + path[y]]
    return out


def periodic_xy(t, P, o):
    t = periodic_x(t, P, o)
    return np.swapaxes(periodic_x(np.swapaxes(t, 0, 1), P, o), 0, 1)


def _fill_rgb():
    rgb, al = _piece("welt1_boden.jpg", (143, 140, 516, 382))
    return periodic_xy(rgb, 64, 10)


def _patch_center(A, P):
    """Mitte [16:48,16:48] von A durch P (32x32) ersetzen, Raender per Schnitt entlang der Fugen (Ring bleibt gleich)."""
    out = A.copy(); R = A[16:48, 16:48]
    M = np.ones((32, 32), bool); b = 7
    e = ((R[:, :b] - P[:, :b]) ** 2).sum(-1); c = _seam_cols(e)
    for y in range(32): M[y, :c[y] + 1] = False
    e = ((R[:, -b:] - P[:, -b:]) ** 2).sum(-1); c = _seam_cols(e)
    for y in range(32): M[y, 32 - b + c[y]:] = False
    e = ((R[:b] - P[:b]) ** 2).sum(-1).T; c = _seam_cols(e)
    for x in range(32): M[:c[x] + 1, x] = False
    e = ((R[-b:] - P[-b:]) ** 2).sum(-1).T; c = _seam_cols(e)
    for x in range(32): M[32 - b + c[x]:, x] = False
    out[16:48, 16:48][M] = P[M]
    return out


def _fill_rgb_var(var):
    A = _fill_rgb()
    if var == 0:
        return A
    box = [(550, 140, 826, 382), (860, 140, 1233, 382)][var - 1]
    rgb, al = _piece("welt1_boden.jpg", box)
    # Ausschnitt ohne dunkle Loecher: Helligkeit wie die Fuellung, wenig sehr dunkle Pixel
    ref = A[16:48, 16:48].mean()
    best = None
    for oy in range(0, rgb.shape[0] - 32, 2):
        for ox in range(0, rgb.shape[1] - 32, 2):
            p = rgb[oy:oy + 32, ox:ox + 32]
            if not al[oy:oy + 32, ox:ox + 32].all():
                continue
            lum = p.mean(-1)
            sc = abs(lum.mean() - ref) + 400 * (lum < 45).mean()
            if best is None or sc < best[0]:
                best = (sc, oy, ox)
    _, oy, ox = best
    return _patch_center(A, rgb[oy:oy + 32, ox:ox + 32])


def fill(grey=False, var=0):
    k = ("fill", grey, var)
    if k not in _c:
        ix = to_idx(_fill_rgb_var(var), ROCKI)
        _c[k] = np.vectorize(GREY.get)(ix) if grey else ix
    return _c[k]


def _strip(box, flip=False):
    rgb, al = _piece("welt1_boden.jpg", box)
    if flip:
        rgb, al = rgb[::-1], al[::-1]
    # Hoehe auf 32 bringen: Bodenlinie = erste Zeile mit >= 85 % Deckung
    cov = al.mean(1); g = int(np.argmax(cov > 0.85))
    return rgb, al, g


def top(grey=False, ceiling=False, phase=0):
    """64 x 48: Zeilen 0..15 Hoecker (Kachel darueber), 16..47 Oberkante + Uebergang in die Fuellung.
    phase: Fuellungszeile, die zu Zeile 0 gehoert (absolute Ausrichtung der Fuellung)."""
    k = ("top", grey, ceiling, phase)
    if k in _c:
        return _c[k]
    box = (143, 386, 516, 470) if ceiling else (143, 18, 516, 136)
    rgb, al, g = _strip(box, flip=ceiling)
    rgb, al = rgb[:g + 16], al[:g + 16]          # Streifen endet in der Kante: keine Extra-Kacheln darunter
    H, W = al.shape
    t = np.zeros((48, W, 3)); a = np.zeros((48, W), bool)
    y0 = 16 - g                              # Bodenlinie auf Zeile 16
    for y in range(H):
        Y = y + y0
        if 0 <= Y < 48:
            t[Y] = rgb[y]; a[Y] = al[y]
    # unten in die Fuellung uebergehen: Schnitt entlang der geringsten Abweichung
    f = _fill_rgb()
    if ceiling:
        f = f[::-1]
    last = min(48, y0 + H)
    ff = np.tile(f, (1, (W + 63) // 64, 1))[:, :W]
    o = min(14, last - 18)                    # Ueberlappung: Schnitt entlang der Fugen statt gerader Kante
    err = ((t[last - o:last] - ff[(np.arange(last - o, last) + phase) % 64]) ** 2).sum(-1)
    cut = _seam_cols(np.swapaxes(err, 0, 1))  # je Spalte die Schnittzeile im Ueberlappbereich
    for x in range(W):
        for Y in range(last - o + cut[x], 48):
            t[Y, x] = ff[(Y + phase) % 64, x]; a[Y, x] = True
    rgbp = periodic_x(t, 64, 10); ap = periodic_x(a.astype(float)[..., None], 64, 10)[..., 0] > 0.5
    ix = to_idx(rgbp, ROCKI); ix[~ap] = 0
    # Kontur oben (aussen)
    ring = ndimage.binary_dilation(ap, np.ones((3, 1))) & ~ap
    ix[ring] = 1
    if grey:
        ix = np.where(ix > 0, np.vectorize(GREY.get)(np.maximum(ix, 1)), 0)
    if ceiling:
        ix = ix[::-1]
    _c[k] = ix
    return ix


def side(grey=False):
    """16 x 64 linke Felskante (Spalte 0 aussen), senkrecht nahtlos."""
    k = ("side", grey)
    if k in _c:
        return _c[k]
    rgb, al = _piece("welt1_boden.jpg", (69, 140, 139, 382))
    rgb = rgb[:, :16]; al = al[:, :16]
    rgbp = periodic_x(np.swapaxes(rgb, 0, 1), 64, 8); alp = periodic_x(np.swapaxes(al.astype(float), 0, 1)[..., None], 64, 8)[..., 0] > 0.5
    rgbp = np.swapaxes(rgbp, 0, 1); alp = np.swapaxes(alp, 0, 1)
    ix = to_idx(rgbp, ROCKI); ix[~alp] = 0
    # 0.69: rechts eine dunkle Fuge entlang der dunkelsten Linie (Spalten 9-14): die Kantensteine enden sauber,
    # die Fuellung daneben beginnt hinter der Fuge - keine harte senkrechte Linie mehr
    lum = rgbp.mean(-1)
    path = _seam_cols(np.concatenate([lum[:, 12:15], lum[:, 12:15]], 0))[:64] + 12
    for y in range(64):
        p = path[y]
        ix[y, p] = 1
        ix[y, p + 1:] = 2
    if grey:
        ix = np.where(ix > 0, np.vectorize(GREY.get)(np.maximum(ix, 1)), 0)
    _c[k] = ix
    return ix


BG_X0 = 0.22


def background(W=640, H=640):
    """Hoehlen-Hintergrund, nahtlos W breit (RGB 0..1)."""
    # 0.83: soleil0815s neues Gemini-Bild welt1_hintergrund3.jpg (Wurzelhoehle mit Rohren und Stahlgeruesten).
    # Ist schon dunkel und neblig -> nur leicht abdunkeln. Ausschnitt ab X0 (Baum links, Rohre, Geruest),
    # Raender werden ueber 40 px ineinander geblendet (periodic_x), damit die Wiederholung nicht auffaellt.
    a = _img("welt1_hintergrund3.jpg")
    h0, w0 = a.shape[:2]
    s = H / h0
    a = a.copy()
    a = np.clip((a - 40) * 1.35 + 40, 0, 255) * 0.72         # mehr Kontrast, dunkler: Nebel nicht milchig
    big = pixconv.resize(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (round(w0 * s), H)).astype(float)
    X0 = int(big.shape[1] * BG_X0)
    big = np.concatenate([big[:, X0:], big[:, :X0]], 1)
    if big.shape[1] < W + 40:
        big = np.concatenate([big, big[:, ::-1]], 1)
    out = periodic_x(big, W, 40)
    out = ndimage.median_filter(out, size=(3, 3, 1))       # ruhigere Flaechen: packt besser, wirkt weniger verrauscht
    return out / 255.0


if __name__ == "__main__":
    P = np.array([(255, 0, 255)] + sprites2.FGPAL, np.uint8)
    f = fill(); fg = fill(True); t = top(); c = top(ceiling=True); sd = side()
    rows = [np.tile(f, (1, 2)), np.tile(fg, (1, 2))]
    im = np.zeros((48 + 64 + 64 + 48, 128), int)
    im[0:48] = np.tile(t, (1, 2)); im[48:112] = rows[0]; im[112:176] = rows[1]; im[176:224] = np.tile(c, (1, 2))
    im[48:112, :16] = np.where(sd > 0, sd, im[48:112, :16])
    Image.fromarray(P[im]).resize((128 * 5, 224 * 5), Image.NEAREST).save("/tmp/p/gemworld.png")
    bg = background()
    Image.fromarray((bg * 255).astype(np.uint8)).save("/tmp/p/gembg.png")


# ---------------------------------------------------------------- Kacheln fuer tiles2.build_fg
def _darker(ix):
    d = {6: 5, 5: 4, 4: 3, 3: 2, 12: 11, 11: 10, 10: 9}
    return np.vectorize(lambda v: d.get(v, v))(ix)


def rock_tile(at, tx, ty, v, solids):
    """(key, Index-Kachel 16x16, Maske) fuer Fels (v=1 braun) / Hoehlenfels (v=5 grau)."""
    grey = v == 5
    sol = lambda x, y: at(x, y) in solids
    px = (tx % 4) * 16
    up0 = not sol(tx, ty - 1); up1 = not up0 and not sol(tx, ty - 2)
    dn0 = not sol(tx, ty + 1); dn1 = not dn0 and not sol(tx, ty + 2)
    lf = not sol(tx - 1, ty); rt = not sol(tx + 1, ty)
    if up0:
        ph = ((ty - 1) * 16) % 64
        ix = top(grey, phase=ph)[16:32, px:px + 16].copy()
        if (ix == top(grey)[16:32, px:px + 16]).all():
            ph = 0
        key = ("top", grey, px, ph)
    elif up1:
        ph = ((ty - 2) * 16) % 64
        key = ("tail", grey, px, ph); ix = top(grey, phase=ph)[32:48, px:px + 16].copy()
    elif dn0:
        ph = (32 - ty * 16) % 64
        ix = top(grey, ceiling=True, phase=ph)[16:32, px:px + 16].copy()
        key = ("ceil", grey, px, ph)
    elif dn1:
        ph = (16 - ty * 16) % 64
        key = ("ctail", grey, px, ph); ix = top(grey, ceiling=True, phase=ph)[0:16, px:px + 16].copy()
    else:
        py = (ty % 4) * 16
        var = 0
        if 1 <= tx % 4 <= 2 and 1 <= ty % 4 <= 2:          # 0.69: wechselnde Mitte je 64er-Block gegen sichtbare Wiederholung
            var = ((tx // 4) * 7349 ^ (ty // 4) * 9151) % 3 if not NOVAR else 0
        key = ("fill", grey, px, py, var); ix = fill(grey, var)[py:py + 16, px:px + 16].copy()
    mk = ix > 0
    if lf or rt:                               # 0.69: Seitenkanten unabhaengig vom Inhalt (spart Kacheln)
        py = (ty % 4) * 16
        if up0 or dn0:                         # Ecke: Ober-/Unterkante mit Seitenumriss
            py = 0
            pxc = 0 if lf else 48
            base = top(grey, ceiling=dn0 and not up0)[16:32, pxc:pxc + 16].copy()
            if lf and rt:
                base = np.concatenate([top(grey, ceiling=dn0 and not up0)[16:32, 0:8], top(grey, ceiling=dn0 and not up0)[16:32, 56:64]], 1)
            ix = base; key = ("corner2", grey, lf, rt, up0, dn0)
        elif lf and rt:                        # schmale Saeule: gestapelte Kantensteine von beiden Seiten
            sd = side(grey)[py:py + 16].copy()
            sd2 = np.roll(side(grey), -24, 0)[py:py + 16][:, ::-1]      # rechte Haelfte versetzt: keine Spiegelsymmetrie
            ix = np.concatenate([sd[:, :8], sd2[:, 8:]], 1)
            key = ("side2", grey, py)
        else:                                  # 0.75: Kante folgt den Fugen der Felsbrocken (runde Steine statt Streifen)
            ix = fill(grey, 0)[py:py + 16, px:px + 16].copy()
            key = ("edge", grey, lf, rt, px, py)
            if lf:
                ix = _contour_left(ix, _edge_path(px, False)[py:py + 16])
            else:
                ix = _contour_left(ix[:, ::-1], _edge_path(px, True)[py:py + 16])[:, ::-1]
            return key, ix, ix > 0
        ix = round_edges(ix, lf, rt, up0 and not dn0, dn0 and not up0, py, up0 and dn0)
        mk = ix > 0
    elif ty >= 1 and v == 1 and at(tx, ty + 1) == 5 and not dn0:
        # 0.75: Uebergang braun -> grau: graue Brocken wachsen in den braunen Fels (keine gerade Linie)
        hp = top(True)[0:16, px:px + 16]
        ix = np.where(hp > 0, hp, ix)
        key = key + ("seam",)
        mk = ix > 0
    return key, ix, mk


# 0.75: runde Kanten - Kantensteine mit Wellenumriss, runde Ecken (soleil0815: Felsen sahen abgeschnitten aus)
BOULDERS = (18, 13, 19, 14)                   # Steinhoehen der Kante, Summe 64 (Periode der Seitenkacheln)
CORNER_R = 9
NOVAR = os.environ.get("NOVAR", "1") == "1"      # 0.75: keine Mittel-Varianten (Kacheln fuer runde Kanten)
NOINNER = os.environ.get("NOINNER", "1") == "1"


def _edge_path(px, right):
    """Je Zeile (64, periodisch) wie viele Pixel am Rand wegfallen: entlang dunkler Fugen, 1..7."""
    k = ("epath", px, right)
    if k not in _c:
        col = fill(False, 0)[:, px:px + 16].astype(float)
        if right:
            col = col[:, ::-1]
        err = col[:, 1:8] + 0.45 * np.abs(np.arange(7) - 2)[None, :]
        e3 = np.concatenate([err, err, err], 0)
        _c[k] = _seam_cols(e3)[64:128] + 1
    return _c[k]


def _side_profile():
    ins = np.zeros(64, int); joints = set(); y0 = 0
    for h in BOULDERS:
        for y in range(h):
            t = (y + 0.5 - h / 2) / (h / 2)
            ins[y0 + y] = int(round(3.5 * (1 - np.sqrt(max(0.0, 1 - t * t)))))
        joints.add(y0); y0 += h
    return ins, joints


def _contour_left(ix, ins, joints=()):
    """Schneidet links je Zeile ins[r] Pixel weg, setzt Kontur (1) und dunkelt die Pixel daneben ab."""
    ix = ix.copy(); H = ix.shape[0]
    for r in range(H):
        k = min(16, max(0, int(ins[r])))
        ix[r, :k] = 0
        nz = np.nonzero(ix[r])[0]
        if len(nz) == 0:
            continue
        x = nz[0]
        ix[r, x] = 1
        if x + 1 < 16 and ix[r, x + 1] > 1:
            ix[r, x + 1] = _darker(_darker(np.array(ix[r, x + 1])))
        if x + 2 < 16 and ix[r, x + 2] > 1:
            ix[r, x + 2] = _darker(np.array(ix[r, x + 2]))
        if r in joints:                        # Fuge zwischen zwei Kantensteinen
            ix[r, x:min(16, x + 4)] = np.where(ix[r, x:min(16, x + 4)] > 0, 1, 0)
    # Kontur auch oben/unten an Stufen des Umrisses
    for r in range(H):
        for x in range(16):
            if ix[r, x] > 1:
                if (r > 0 and ix[r - 1, x] == 0 and ins[r - 1] > x) or (r + 1 < H and ix[r + 1, x] == 0 and ins[r + 1] > x):
                    ix[r, x] = 1
    return ix


def round_edges(ix, lf, rt, up, dn, py, both=False):
    prof, jn = _side_profile()
    ins = np.array([prof[(py + r) % 64] for r in range(16)])
    joints = [r for r in range(16) if (py + r) % 64 in jn]
    if up or dn:
        R = CORNER_R
        cir = np.array([R - np.sqrt(max(0.0, R * R - (R - r - 0.5) ** 2)) if r < R else 0 for r in range(16)])
        if dn:
            cir = cir[::-1]
        ins = np.maximum(ins, np.round(cir).astype(int)); joints = []
    if both:
        joints = []
    out = ix
    if lf:
        out = _contour_left(out, ins, joints)
    if rt:
        out = _contour_left(out[:, ::-1], ins, joints)[:, ::-1]
    return out


def overhang_tile(at, tx, ty, solids):
    """Hoecker ueber einer Felsoberkante / unter einer Decke (Kachel ist leer in der Karte)."""
    px = (tx % 4) * 16
    b = at(tx, ty + 1); a = at(tx, ty - 1)
    if b in solids and b in (1, 5):
        lf = at(tx - 1, ty + 1) not in solids; rt = at(tx + 1, ty + 1) not in solids
        if lf or rt:                           # 0.75: an Ecken feste Variante (spart Kacheln)
            px = 16 if lf else 32
        ix = _cap(_squash(top(b == 5)[0:16, px:px + 16]), lf, rt)
        if (ix > 0).any():
            return ("hump", b == 5, px, lf, rt), ix
    if a in solids and a in (1, 5):
        lf = at(tx - 1, ty - 1) not in solids; rt = at(tx + 1, ty - 1) not in solids
        ph = (32 - (ty - 1) * 16) % 64
        if lf or rt:
            px = 16 if lf else 32; ph = 0
        ix = _cap(top(a == 5, ceiling=True, phase=ph)[32:48, px:px + 16], lf, rt)
        if (ix > 0).any():
            return ("hang", a == 5, px, ph, lf, rt), ix
    return None


HUMP_SCALE = 0.6      # 0.81 (soleil0815: Held/Gegner/Deko "stehen im Felsen"): Hoecker nur noch bis ~5 px ueber der Standlinie


def _squash(ix):
    """Felshoecker ueber der Oberkante senkrecht stauchen: Brocken bleiben rund, ragen aber weniger ueber die
    Linie, auf der Held, Gegner und Deko stehen (vorher bis 9 px - die Fuesse steckten im Fels)."""
    out = np.zeros_like(ix)
    for r in range(16):
        src = 15 - int(round((15 - r) / HUMP_SCALE))
        if src >= 0:
            out[r] = ix[src]
    for x in range(16):                              # oberste Reihe jedes Brockens wieder als Kontur
        col = np.nonzero(out[:, x])[0]
        if len(col):
            out[col[0], x] = 1
    return out


def deco_on_ground(ix, at, tx, ty, solids, key):
    """0.81: Deko (Pflanze, Kristall, Schild, Saeule, Lampe, Zapfen) ueber die Felshoecker bzw. Deckenzapfen legen,
    statt sie zu ersetzen - vorher entstand um die Deko ein quadratisches Loch im Fels."""
    r_ = overhang_tile(at, tx, ty, solids)
    if not r_:
        return key, ix
    base = r_[1].copy()
    base[ix > 0] = ix[ix > 0]
    return (key, r_[0]), base


def _cap(ix, lf, rt):
    """0.75: Hoecker/Zapfen an einer runden Ecke nicht ueber den Rand ragen lassen."""
    ix = ix.copy()
    k = CORNER_R + 2
    for (on, sl) in ((lf, slice(0, k)), (rt, slice(16 - k, 16))):
        if on:
            ix[:, sl] = 0
    if lf or rt:
        a = ix > 0
        edge = a & ~ndimage.binary_erosion(a, np.ones((3, 3)), border_value=0)
        ix[edge & ((np.arange(16)[None, :] < k + 1) if lf else False)] = 1
        if rt:
            ix[edge & (np.arange(16)[None, :] >= 16 - k - 1)] = 1
    return ix


# ---------------------------------------------------------------- Deko-Kacheln (Plattform, Saeule, Tropfstein, Kristall, Pilze)
DEKO = "welt1_deko.jpg"
METALI = (1, 9, 10, 11, 12, 3, 4, 5)       # Stahl mit Rost
STONEI = (1, 2, 3, 4, 5, 6, 9, 10, 11)
CRYSI = (1, 9, 15, 12)
SHROOMI = (1, 7, 8, 15, 12, 3, 4)


def _fit(box, W=None, H=None, src=DEKO):
    a = _img(src); x0, y0, x1, y1 = box
    s = (W / (x1 - x0)) if W else (H / (y1 - y0))
    return _piece(src, box, s)


def _cut(rgb, al, allowed):
    ix = to_idx(rgb, allowed); ix[~al] = 0
    ring = ndimage.binary_dilation(al) & ~al
    out = np.zeros((ix.shape[0] + 2, ix.shape[1] + 2), int); out[1:-1, 1:-1] = ix
    r2 = np.zeros_like(out, bool); r2[1:-1, 1:-1] = al
    ring = ndimage.binary_dilation(r2) & ~r2
    out[ring] = 1
    return out


def plat_tex():
    """Fachwerk-Plattform: 16 hoch, Mitte periodisch 64, dazu linkes/rechtes Ende."""
    if "plat" in _c:
        return _c["plat"]
    rgb, al = _fit((947, 29, 1226, 97), H=14)
    core = np.concatenate([rgb[:, 6:-6], al[:, 6:-6, None] * 255.0], -1)
    core = np.concatenate([core, core, core], 1)
    pm = periodic_x(core, 64, 8)
    mid = pm[..., :3]; amid = pm[..., 3] > 127
    ixm = to_idx(mid, METALI); ixm[~amid] = 0
    ixl = to_idx(rgb[:, :16], METALI); ixl[~al[:, :16]] = 0
    ixr = to_idx(rgb[:, -16:], METALI); ixr[~al[:, -16:]] = 0
    def pad(ix):
        t = np.zeros((16, ix.shape[1]), int); t[0:14] = ix; t[14][ix[13] > 0] = 1
        return t
    _c["plat"] = (pad(ixm), pad(ixl), pad(ixr))
    return _c["plat"]


def plat_tile(tx, l, r):
    mid, le, ri = plat_tex()
    if l and not r:
        return ("plat", "l"), le.copy()
    if r and not l:
        return ("plat", "r"), ri.copy()
    px = (tx % 4) * 16
    return ("plat", px), mid[:, px:px + 16].copy()


def pillar_tex():
    """Steinsaeule aus der Feuerschalen-Saeule: 16 breit, Schaft periodisch 32, Kopf und Fuss."""
    if "pill" in _c:
        return _c["pill"]
    rgb, al = _fit((1248, 180, 1344, 355), W=16)
    ix = to_idx(rgb, STONEI); ix[~al] = 0
    H = ix.shape[0]
    shaft = ix[8:8 + 32] if H >= 48 else np.tile(ix[8:], (3, 1))[:32]
    _c["pill"] = (ix[:16], shaft, ix[-16:])
    return _c["pill"]


def pillar_tile(ty, top, bot):
    head, shaft, foot = pillar_tex()
    if top:
        return ("pill", "t"), head.copy()
    if bot:
        return ("pill", "b"), foot.copy()
    py = (ty % 2) * 16
    return ("pill", py), shaft[py:py + 16].copy()


def stal_tile(var):
    if "stal" not in _c:
        rgb, al = _fit((164, 393, 435, 630), W=48)
        ix = to_idx(rgb, ROCKI); ix[~al] = 0
        _c["stal"] = ix
    ix = _c["stal"]
    return ("stal", var), ix[:16, var * 16:var * 16 + 16].copy()


def crys_tile(var):
    if "crys" not in _c:
        rgb, al = _fit((899, 554, 1078, 750), H=16)
        ix = to_idx(rgb, CRYSI); ix[~al] = 0
        t = np.zeros((16, 16), int); w = min(16, ix.shape[1]); t[:, (16 - w) // 2:(16 - w) // 2 + w] = ix[:, :w]
        _c["crys"] = t
    t = _c["crys"]
    return ("crys", var), (t if var != 1 else t[:, ::-1]).copy()


def grass_tile(var):
    """Leuchtpilze (Variante 0/2) und kleiner Pilz (1)."""
    if "shroom" not in _c:
        rgb, al = _fit((676, 566, 862, 750), H=16)
        ix = to_idx(rgb, SHROOMI); ix[~al] = 0
        t = np.zeros((16, 16), int); w = min(16, ix.shape[1]); t[:, (16 - w) // 2:(16 - w) // 2 + w] = ix[:, :w]
        _c["shroom"] = t
        rgb, al = _fit((676, 566, 862, 750), H=10)
        ix = to_idx(rgb, SHROOMI); ix[~al] = 0
        s = np.zeros((16, 16), int); w = min(16, ix.shape[1]); s[6:, (16 - w) // 2:(16 - w) // 2 + w] = ix[:, :w]
        _c["shroom_s"] = s
    t = _c["shroom_s"] if var == 1 else _c["shroom"]
    return ("grass", var), (t if var != 2 else t[:, ::-1]).copy()


# ---------------------------------------------------------------- Stahl (Bunker, Boss-Arena): genietete Rostplatten aus dem HUD-Rahmenblatt
def metal_tex(dark=False):
    """32 x 32 periodisch: zwei Reihen Stahlplatten (Nieten an den Enden, Rost), versetzt wie Mauerwerk."""
    k = ("metal", dark)
    if k in _c:
        return _c[k]
    a = _img("hud_rahmen.jpg")

    def plate(x0, x1):
        c = a[4:44, x0:x1]
        return pixconv.resize(Image.fromarray(c.astype(np.uint8)), (32, 16)).astype(float)
    pa = plate(92, 396); pb = plate(965, 1290)
    t = np.zeros((32, 32, 3)); t[:16] = pa; t[16:] = np.roll(pb, 16, 1)
    ix = to_idx(t, (1, 9, 10, 11, 12, 3, 4))
    ix[15, :] = 1; ix[31, :] = 1                               # Fugen
    ix[16:32, 15] = 1; ix[0:16, 31] = 1
    if dark:
        ix = _darker(ix)
    _c[k] = ix
    return ix


def metal_tile(at, tx, ty, solids):
    sol = lambda x, y: at(x, y) in solids
    up = not sol(tx, ty - 1); dn = not sol(tx, ty + 1); lf = not sol(tx - 1, ty); rt = not sol(tx + 1, ty)
    inner = not NOINNER and not (up or dn or lf or rt) and all(sol(tx + dx, ty + dy) for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2))
    px, py = (tx % 2) * 16, (ty % 2) * 16
    ix = metal_tex(inner)[py:py + 16, px:px + 16].copy()
    if up:                                                     # Oberkante: Warnstreifen gelb-schwarz
        for y in range(0, 4):
            for x in range(16):
                ix[y, x] = 14 if ((x + y) // 4) % 2 == 0 else 1
        ix[0, :] = 12; ix[4, :] = 1
    if dn:
        ix[13:15, :] = 9; ix[15, :] = 1
    if lf:
        ix[:, 0] = 11; ix[:, 1] = np.where(ix[:, 1] > 1, 10, ix[:, 1])
    if rt:
        ix[:, 15] = 1; ix[:, 14] = np.where(ix[:, 14] > 1, 9, ix[:, 14])
    key = ("metal", px, py, up, dn, lf, rt, inner)
    return key, ix


# ---------------------------------------------------------------- 0.69b: restliche Level-1-Kacheln aus den vorhandenen Blaettern
PIPEI = (1, 7, 8, 3, 4, 9)                  # Level 1 faerbt 7/8 gruen (Bio-Rohre)


def pipe_tile(joint):
    """Waagrechtes Bio-Rohr (Zeilen 3-12) aus dem Deko-Blatt; Verbindung mit Ventilrad."""
    k = ("pipe", joint)
    if k in _c:
        return _c[k]
    if not joint:
        rgb, al = _fit((610, 30, 690, 92), H=10)            # glattes Rohrstueck mit Rost
        rgb = pixconv.resize(Image.fromarray(rgb.astype(np.uint8)), (16, 10)).astype(float)
        ix = to_idx(rgb, PIPEI)
        t = np.zeros((16, 16), int); t[3:13] = ix; t[3] = 1; t[12] = 1
    else:
        rgb, al = _fit((700, 22, 775, 110), H=16)           # Ventilrad mit Flansch
        ix = to_idx(rgb, PIPEI + (14, 12)); ix[~al] = 0
        base = pipe_tile(False)[1].copy()
        w = ix.shape[1]; ox = (16 - w) // 2
        for y in range(16):
            for x in range(w):
                if ix[y, x] and 0 <= x + ox < 16:
                    base[y, x + ox] = ix[y, x]
        t = base
    _c[k] = (("pipe", joint), t)
    return _c[k]


def girder_tile(odd):
    """Senkrechter Stahltraeger mit Kreuzstreben: das Fachwerk aus dem Deko-Blatt, um 90 Grad gedreht."""
    k = ("gird", odd)
    if k not in _c:
        rgb, al = _fit((947, 29, 1226, 97), H=14)
        core = np.concatenate([rgb[:, 6:-6], al[:, 6:-6, None] * 255.0], -1)
        core = np.concatenate([core, core, core], 1)
        pm = periodic_x(core, 32, 8)
        ix = to_idx(pm[..., :3], METALI); ix[pm[..., 3] < 128] = 0
        ix = np.rot90(ix, -1)                               # 32 hoch, 14 breit
        t = np.zeros((32, 16), int); t[:, 1:15] = ix
        _c[k] = t
    t = _c[k]
    return ("gird", odd), t[odd * 16:odd * 16 + 16].copy()


def crystal_wall(px, py):
    """Zerstoerbare Kristallwand 32x32 nahtlos: dunkler Fels mit eingewachsenen Kristallen."""
    if "cwall" not in _c:
        base = _darker(_darker(fill(True)))[0:32, 0:32].copy()
        rgb, al = _fit((899, 554, 1078, 750), H=22)
        cr = to_idx(rgb, (1, 9, 15, 12)); cr[~al] = 0
        h, w = cr.shape
        for (oy, ox) in ((2, 2), (18, 18), (16, -6)):
            for y in range(h):
                for x in range(w):
                    if cr[y, x]:
                        base[(y + oy) % 32, (x + ox) % 32] = cr[y, x]
        _c["cwall"] = base
    return ("cwall", px, py), _c["cwall"][py:py + 16, px:px + 16].copy()


def crate_tile():
    """Bonuskiste 16x16: Rahmen aus den Rostplatten, Nieten, leuchtende orange Mitte (bis soleil0815s Bild kommt)."""
    m = metal_tex()
    t = np.zeros((16, 16), int)
    t[:] = 9
    t[1:15, 1:15] = m[1:15, 2:16]                           # Plattenstruktur
    t[0, :] = 11; t[:, 0] = 11; t[15, :] = 1; t[:, 15] = 1
    t[1, 1:15] = 12; t[1:15, 1] = 10
    t[4:12, 4:12] = 1                                       # Fenster
    for y in range(5, 11):
        for x in range(5, 11):
            d = abs(x - 7.5) + abs(y - 7.5)
            t[y, x] = 12 if d < 1.5 else 6 if d < 2.6 else 14 if d < 3.6 else 5
    for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        t[y, x] = 12; t[y + 1 if y < 15 else y, x] = 1
    return ("crate",), t


def spike_tile():
    """Bodenstacheln: 4 Stahldornen mit Licht oben links auf genieteter Grundplatte."""
    t = np.zeros((16, 16), int)
    for k in range(4):
        cx = k * 4 + 2
        for y in range(1, 12):
            w = (y - 1) // 4
            for x in range(cx - w - 1, cx + w + 1):
                if 0 <= x < 16:
                    t[y, x] = 12 if (x < cx - w and y < 6) else 11 if x < cx else 10 if x == cx else 9
            if cx - w - 2 >= 0 and y > 4:
                t[y, cx - w - 2] = 1
            if cx + w + 1 < 16:
                t[y, cx + w + 1] = 1
        t[0, cx - 1] = 1
    t[12:16] = metal_tex()[12:16, 0:16]
    t[12, :] = 11; t[15, :] = 1
    for x in (2, 7, 12):
        t[13, x] = 12; t[14, x] = 1
    return ("spike",), t


def lamp_tile():
    """Haengende Grubenlampe: Kette, Stahlkaefig, warmes oranges Licht."""
    t = np.zeros((16, 16), int)
    t[0:4, 7] = 10; t[0:4, 8] = 1; t[1, 7] = 11; t[3, 7] = 11
    t[4, 5:11] = 11; t[5, 4:12] = 10; t[4, 4] = 1; t[4, 11] = 1
    for y in range(6, 13):
        for x in range(4, 12):
            d = ((x - 7.5) ** 2 + (y - 9) ** 2) ** 0.5
            t[y, x] = 12 if d < 1.3 else 6 if d < 2.3 else 14 if d < 3.3 else 5
        t[y, 4] = 9; t[y, 11] = 1
        if y % 2 == 0:
            t[y, 5:11] = np.where(t[y, 5:11] == 5, 9, t[y, 5:11])
    t[6:13, 7] = np.where(t[6:13, 7] == 5, 9, t[6:13, 7])
    t[13, 4:12] = 10; t[14, 5:11] = 1; t[13, 4] = 11
    return ("lamp",), t


def sign_tile(kind):
    """Wegweiser: Rostplatte auf kurzem Pfosten mit oranger Leuchtpfeil (kind 'r', 'd', 'u')."""
    m = metal_tex()
    t = np.zeros((16, 16), int)
    t[12:16, 7] = 10; t[12:16, 8] = 1
    t[2:12, 1:15] = m[0:10, 0:14]
    t[2, 1:15] = 12; t[2:12, 1] = 11; t[11, 1:15] = 1; t[2:12, 14] = 1
    t[3:11, 2:14] = np.where(t[3:11, 2:14] > 0, 9, 0)
    arrow = ["..#...", "..##..", "######", "######", "..##..", "..#..."]
    a = np.array([[c == "#" for c in r] for r in arrow])
    if kind == "d":
        a = a.T
    elif kind == "u":
        a = a.T[::-1]
    ys, xs = np.where(a)
    for y, x in zip(ys, xs):
        t[4 + y, 5 + x] = 14
    for y, x in zip(ys, xs):
        if y + 1 < 6 and not a[y + 1, x]:
            t[5 + y, 5 + x] = 5
    t[4 + ys.min(), 5 + xs.min()] = 6
    return ("sign", kind), t


# ---------------------------------------------------------------- 0.75: soleil0815s Gemini-Blatt "welt1_rest" (Kiste, Stacheln,
# Kristallwand, Rohr, Ventil, Traeger, Lampe, Wegweiser). Gleiche Kachelzahl wie die Ersatzgrafik.
REST = "welt1_rest.jpg"
L1PAL = PAL.copy(); L1PAL[6] = (26, 78, 34); L1PAL[7] = (86, 176, 66)     # Level 1: Farben 7/8 gruen


def to_idx_l1(rgb, allowed):
    P = L1PAL[np.array(allowed) - 1]
    w = np.array([0.35, 0.45, 0.2])
    d = (((rgb[..., None, :] - P) * w) ** 2).sum(-1)
    return np.array(allowed)[d.argmin(-1)]


def rest(box, W, H, allowed, outline=True, gain=1.0):
    """Ausschnitt aus dem Rest-Blatt auf W x H, auf erlaubte Farben, Magenta transparent, Kontur 1."""
    a = _img(REST); x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1].astype(float); m = ~_mag(c.astype(np.uint8)) if c.dtype != np.uint8 else ~_mag(c)
    m = ndimage.binary_opening(m, np.ones((3, 3)))
    idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
    c = c[idx[0], idx[1]]
    rgb = pixconv.resize(Image.fromarray(c.astype(np.uint8)), (W, H)).astype(float)
    rgb = np.clip(rgb * gain, 0, 255)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BOX)) > 110
    ix = to_idx_l1(rgb, allowed); ix[~al] = 0
    if outline:
        edge = al & ~ndimage.binary_erosion(al, np.ones((3, 3)), border_value=1)
        ix[edge] = 1
    return ix


def _paste(t, ix, ox, oy):
    h, w = ix.shape
    for y in range(h):
        for x in range(w):
            if ix[y, x] and 0 <= y + oy < 16 and 0 <= x + ox < 16:
                t[y + oy, x + ox] = ix[y, x]
    return t


GLOWI = (1, 2, 3, 4, 5, 6, 14, 12, 9, 10, 11)


def g_crate():
    return ("crate",), rest((36, 44, 251, 267), 16, 16, GLOWI)


def g_spike():
    """Zwei Gemini-Dornen je Kachel (passt nahtlos nebeneinander, Abstand wie im Blatt), flache Grundplatte."""
    t = np.zeros((16, 16), int)
    t[0:12] = rest((625, 62, 745, 136), 16, 12, (1, 9, 10, 11, 12))
    t[12:16] = rest((625, 136, 745, 187), 16, 4, (1, 9, 10, 11, 3, 4), outline=False)
    t[12] = np.where(t[12] > 0, 11, 0); t[15] = 1
    return ("spike",), t


def g_cwall(px, py):
    if "gcwall" not in _c:
        ix = rest((1112, 155, 1376, 430), 32, 32, (1, 9, 10, 15, 12, 11), outline=False, gain=0.8)
        _c["gcwall"] = ix
    return ("cwall", px, py), _c["gcwall"][py:py + 16, px:px + 16].copy()


def g_pipe(joint):
    k = ("gpipe", joint)
    if k in _c:
        return _c[k]
    if not joint:
        body = rest((180, 377, 340, 471), 16, 10, PIPEI + (11,), outline=False)
        t = np.zeros((16, 16), int); t[3:13] = body; t[3] = 1; t[12] = 1
        t[9:12] = np.where(t[9:12] == 8, 7, t[9:12])          # Unterseite im Schatten
        t[5] = np.where(t[5] == 8, 11, t[5]) if False else t[5]
    else:                                       # Ventilrad aus dem Deko-Blatt (im Rest-Blatt zu klein) auf dem neuen Rohr
        rgb, al = _fit((700, 22, 775, 110), H=16)
        ix = to_idx(rgb, PIPEI + (14, 12)); ix[~al] = 0
        t = g_pipe(False)[1].copy()
        _paste(t, ix, (16 - ix.shape[1]) // 2, 0)
    _c[k] = (("pipe", joint), t)
    return _c[k]


def g_girder(odd):
    if "ggird" not in _c:
        ix = rest((558, 318, 654, 512), 14, 32, METALI)
        t = np.zeros((32, 16), int); t[:, 1:15] = ix
        _c["ggird"] = t
    return ("gird", odd), _c["ggird"][odd * 16:odd * 16 + 16].copy()


def g_lamp():
    t = np.zeros((16, 16), int)
    _paste(t, rest((782, 453, 794, 478), 2, 3, (1, 9, 10, 11)), 7, 0)              # Kette
    return ("lamp",), _paste(t, rest((750, 476, 826, 628), 10, 13, GLOWI, gain=1.35), 3, 3)


def g_sign(kind):
    """Gemini-Tafel mit Pfosten; Pfeil kraeftig nachgezeichnet, damit er in 16x16 lesbar bleibt."""
    box = {"r": (926, 529, 1048, 707), "d": (1080, 529, 1202, 707), "u": (1234, 529, 1356, 707)}[kind]
    t = np.zeros((16, 16), int)
    _paste(t, rest(box, 14, 16, (1, 2, 3, 4, 9, 10, 11)), 1, 0)
    arrow = ["..#...", "..##..", "######", "######", "..##..", "..#..."]
    a = np.array([[c == "#" for c in r] for r in arrow])
    if kind == "d":
        a = a.T
    elif kind == "u":
        a = a.T[::-1]
    ys, xs = np.where(a)
    for y, x in zip(ys, xs):
        t[3 + y, 5 + x] = 14
    t[3 + ys.min(), 5 + xs.min()] = 12
    return ("sign", kind), t


def spike_tile(tx):
    """0.83: einheitliche Schnittstelle (gemfoundry hat Varianten je Spalte)."""
    return g_spike()
