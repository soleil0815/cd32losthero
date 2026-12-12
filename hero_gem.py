"""0.69: Held aus soleil0815s Gemini-Blaettern (gfxsrc/). 48x48, Fuesse unten (y 47), Muendung ~(43, 21).
Bilder: 0-9 Lauf (8 echte Bilder + 2 Platzhalter), 10 Sprung, 11 Stand, 12 Hocke."""
import numpy as np
import pixconv
from PIL import Image
from scipy import ndimage
import sheetcut

SHOT = [(200, 70, 20), (255, 170, 40), (255, 245, 200)]       # Farben 13-15: Schuesse (Sprite 4), 0.69 orange wie im Gemini-Blatt
DUCK_DY = 7


def _load(n):
    if isinstance(n, str):
        return np.asarray(Image.open(f"/home/claude/lh/gfxsrc/{n}.jpg").convert("RGB")).astype(int)
    return sheetcut.load(n)


def grab(n, k):
    a = _load(n); m, p = sheetcut.parts(a)
    x0, y0, x1, y1 = p[k]
    a = a[y0:y1, x0:x1]; m = m[y0:y1, x0:x1]
    lab, nn = ndimage.label(m)
    if nn > 1:                                   # nur zusammenhaengende Hauptteile (Muendungsfeuer weg)
        s = ndimage.sum(m, lab, range(1, nn + 1))
        m = np.isin(lab, [i + 1 for i, v in enumerate(s) if v > s.max() * 0.08])
        if (n, k) in ((27, 3), (27, 7)):          # 0.75: Rahmen reicht ins Nachbarbild (fremder Fuss) - nur die Figur
            m = lab == (int(np.argmax(s)) + 1)
    return a, m


def shrink(a, m, H):
    ys, xs = np.where(m)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
    a = a[idx[0], idx[1]]
    h, w = m.shape; W = max(1, round(w * H / h))
    rgb = pixconv.resize(Image.fromarray(a.astype(np.uint8)), (W, H)).astype(float)
    rgb = np.clip((rgb / 255.0) ** 0.85 * 255 * 1.08, 0, 255)          # etwas heller und kraeftiger
    mm = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BOX)) > 110
    return rgb, mm


def place(rgb, mm, muzzle_x=43, bottom=47, anchor="muzzle"):
    H, W = mm.shape
    out = np.zeros((48, 48, 3)); om = np.zeros((48, 48), bool)
    if anchor == "muzzle":
        top = np.where(mm[: H * 2 // 3].any(0))[0]
        dx = muzzle_x - top.max()
    else:
        dx = anchor
    dy = bottom - (H - 1)
    for y in range(H):
        for x in range(W):
            X, Y = x + dx, y + dy
            if mm[y, x] and 0 <= X < 48 and 0 <= Y < 48:
                out[Y, X] = rgb[y, x]; om[Y, X] = True
    return out, om


def _sharp(c, m, k=0.8):
    """0.129 (soleil0815: Held neu aus den Gemini-Blaettern): nach dem Verkleinern leicht nachschaerfen - Platten,
    Gelenke und Helmkante lesen sich klarer, Farbzahl und Groesse bleiben gleich"""
    c = c.astype(float)
    b = ndimage.gaussian_filter(c, (0.8, 0.8, 0))
    s = np.clip(c + k * (c - b), 0, 255)
    s[~m] = c[~m]
    return s, m


def frames_rgb(old=False):
    if not old:
        return [_sharp(c, m) for c, m in _frames_rgb(old)]
    return _frames_rgb(old)


def _frames_rgb(old=False):
    fr = []
    # 0.72: Lauf aus Blatt 27 (deutlicher Schritt). soleil0815: Blatt 14 wirkte wie Hinken (fast gleiche Bilder,
    # jedes Bild einzeln skaliert und an der Muendung ausgerichtet). Jetzt: ein Massstab fuer alle Bilder,
    # Ausrichtung am Oberkoerper, Reihenfolge Schritt -> halb -> Durchzug -> Schritt, Durchzug 1 Pixel hoeher.
    # 0.73: nach Fussstellung geordnet (vorderer Fuss wandert relativ zum Koerper stetig nach hinten, dann Durchzug):
    # Aufsetzen -> Mitte -> Abdruck -> Durchzug, zweimal mit verschiedenen Bildern desselben Ablaufs
    # 0.75: 10 Bilder, Stand-Fuss wandert stetig nach hinten (gemessen): Aufsetzen (weit) -> Belasten (8) ->
    # Durchzug, Fuss unter dem Koerper (3) -> Knie vorn hoch (2) -> Abdruck, Schwungbein greift vor (7) -> naechster Schritt.
    # Nur noch 2 von 10 Bildern mit beiden Fuessen am Boden (vorher 4 von 8: wirkte wie Rutschen).
    SEQ = [(4, 0), (8, 0), (3, -1), (2, -2), (7, -1), (9, 0), (8, 0), (3, -1), (2, -2), (7, -1)]
    raw = {k: grab(27, k) for k in set(k for k, _ in SEQ)}
    hmax = max(m_.any(1).sum() for _, m_ in raw.values())
    scaled = {}
    for k, (a_, m_) in raw.items():
        h_ = m_.any(1).sum()
        scaled[k] = shrink(a_, m_, max(1, round(43 * h_ / hmax)))
    # Oberkoerper-Mitte (obere 45 %) aller Bilder auf dieselbe Spalte; Muendung im Mittel bei x 43
    def torso(mm):
        ys, xs = np.where(mm[:int(mm.shape[0] * 0.45)]); return xs.mean()
    def muzzle(mm):
        return np.where(mm[: mm.shape[0] * 2 // 3].any(0))[0].max()
    off = np.mean([muzzle(mm) - torso(mm) for _, mm in scaled.values()])
    for k, bob in SEQ:
        rgb, mm = scaled[k]
        fr.append(place(rgb, mm, anchor=int(round(43 - off - torso(mm))), bottom=47 + bob))
    if not old:                                            # 0.77: neue Beine + alter Oberkoerper, 8 Bilder (+2 Platzhalter)
        # 0.79: soleil0815s zweites Lauf-Blatt held_lauf2.jpg - Held mit Rucksack und orangem Gewehr, aufrecht,
        # kein Einknicken. Reihenfolge nach der Fussstellung des hellen (nahen) Beins gemessen: vorn aufsetzen (7, 4),
        # Stand wandert nach hinten (3, 1, 6, 2), abheben (0), vorschwingen (5)
        fr = run_new("held_lauf2", (7, 4, 3, 1, 6, 2, 0, 5))
        fr += [fr[0], fr[4]]
    fr.append(place(*shrink(*grab(18, 1), 38), bottom=44))  # Sprung
    fr.append(place(*shrink(*grab(10, 0), 44)))           # Stand
    fr.append(place(*shrink(*grab(15, 0), 34)))           # Hocke
    if not old:                                            # 0.134 (soleil0815: "im Stehen schiesst er aus der Huefte"):
        fr[8] = aim_stand(fr)                              # Bild 8 (bisher Platzhalter) = Stehen mit angelegter Waffe
    return fr


def aim_stand(fr, up=4, cut=32):
    """Oberkoerper mit angelegtem Gewehr aus dem Laufbild, Beine aus dem Standbild (an der Huefte ausgerichtet) -
    Muendung an derselben Stelle wie beim Laufen."""
    cu, mu = fr[up]
    cs, ms = fr[11]
    cen = lambda m_, r0, r1: np.where(m_[r0:r1])[1].mean()
    dx = int(round(cen(mu, cut - 3, cut) - cen(ms, cut, cut + 3)))
    c = cu.copy(); m = mu.copy()
    c[cut:] = np.roll(cs, dx, 1)[cut:]
    m[cut:] = np.roll(ms, dx, 1)[cut:]
    return c, m


def run_new(sheet="held_lauf", ORDER=(0, 4, 6, 7, 1, 5, 2, 3)):
    """0.77: soleil0815s Lauf-Blatt held_lauf.jpg (8 Bilder, hinteres Bein dunkel). Ein Massstab; Hoehenschwung
    im Blatt (bis 57 px) auf 30 % gedaempft, Ausrichtung am Oberkoerper."""
    a = _load(sheet); m_, p = sheetcut.parts(a)
    base = max(b[3] for b in p)
    raw = [grab(sheet, k) for k in range(len(p))]
    hmax = max(mm.any(1).sum() for _, mm in raw)
    S = 43.0 / hmax
    tops = [b[1] for b in p]; bots = [b[3] for b in p]
    mt = np.mean(tops)
    sc = [shrink(a_, mm, max(1, round(mm.any(1).sum() * S))) for a_, mm in raw]
    def torso(mm):
        ys, xs = np.where(mm[:int(mm.shape[0] * 0.45)]); return xs.mean()
    def muzzle(mm):
        return np.where(mm[: mm.shape[0] * 2 // 3].any(0))[0].max()
    off = np.mean([muzzle(mm) - torso(mm) for _, mm in sc])
    out = []
    # 0.78: Gemini hat die Bilder in falscher Reihenfolge geliefert (zwischen Bild 0 und 1 tauschen die Beine
    # schlagartig vorn/hinten -> wirkt wie Hopsen). Richtige Folge, gemessen am hellen (nahen) Bein:
    # hell setzt auf (0, 4) -> dunkles Bein schwingt vor (6, 7) -> dunkel setzt auf (1, 5) -> helles schwingt vor (2, 3)
    for k in ORDER:
        rgb, mm = sc[k]
        # Kopfhoehe im Blatt -> gedaempfter Schwung; Fuss so, dass der Kopf dort landet
        head = 47 - 43 + (tops[k] - min(tops)) * S * 0.3
        bottom = int(round(head + mm.shape[0] - 1))
        out.append(place(rgb, mm, anchor=int(round(43 - off - torso(mm))), bottom=min(47, bottom)))
    return out


def run_combo(cut=0.50, upper_from=0):
    """0.77 (soleil0815: 'neu + nachmalen'): Beine aus dem neuen Lauf-Blatt (klar abwechselnd), Oberkoerper mit
    Rucksack und orange leuchtendem Gewehr aus dem bisherigen Laufbild - so sieht der Held beim Laufen,
    Stehen und Springen gleich aus. Huefte des alten Oberkoerpers auf die Huefte des neuen Beins gesetzt."""
    old = _frames_rgb(old=True)[upper_from]
    orgb, om = old
    ys = np.where(om.any(1))[0]; ot, ob = ys.min(), ys.max()
    hip_o = int(ot + (ob - ot) * cut)
    up_m = om.copy(); up_m[hip_o + 1:] = False
    ox = np.where(om[ot:ot + (ob - ot) // 3].any(0))[0]; ocx = (ox.min() + ox.max()) / 2   # Kopf/Rumpf-Mitte
    out = []
    for nrgb, nm in run_new():
        ys2 = np.where(nm.any(1))[0]; nt, nb = ys2.min(), ys2.max()
        # Huefte des neuen Bildes: Hoehe wie im alten Bild ueber dem Boden, plus Schwung des neuen Bildes
        hip_n = int(round(nb - (ob - hip_o) + (nt - (47 - 43)) * 0)) if False else int(round(nt + (hip_o - ot)))
        nx = np.where(nm[nt:nt + (nb - nt) // 3].any(0))[0]; ncx = (nx.min() + nx.max()) / 2
        dy = hip_n - hip_o; dx = int(round(ncx - ocx))
        rgb = nrgb.copy(); m = nm.copy()
        m[:hip_n + 1] = False; rgb[~m] = 0
        for y in range(48):
            for x in range(48):
                if up_m[y, x]:
                    Y, X = y + dy, x + dx
                    if 0 <= Y < 48 and 0 <= X < 48:
                        rgb[Y, X] = orgb[y, x]; m[Y, X] = True
        out.append((rgb, m))
    return out


def build_palette(fr, n=12):
    from scipy.cluster.vq import kmeans2
    px = np.concatenate([c[ndimage.binary_erosion(m)] for c, m in fr]).astype(float)
    np.random.seed(3)
    cen, _ = kmeans2(px, n - 1, minit="++", iter=40, seed=3)
    pal = sorted([tuple(int(np.clip(v, 0, 255)) for v in c) for c in cen], key=lambda c: sum(c))
    return [(8, 9, 16)] + pal + SHOT


def index(fr, pal):
    P = np.array(pal[:12], float)
    out = []
    for c, m in fr:
        c = c.copy()
        edge = m & ~ndimage.binary_erosion(m)
        up = np.roll(edge, 1, 0); lf = np.roll(edge, 1, 1)
        rim = m & ~edge & (up | lf)                  # Lichtkante oben links
        c[rim] = np.clip(c[rim] * 1.45 + 10, 0, 255)
        d = ((c[..., None, :] - P[None, None]) ** 2).sum(-1)
        ix = (d.argmin(-1) + 1).astype(np.uint8); ix[~m] = 0
        ring = ndimage.binary_dilation(m) & ~m       # Kontur
        ix[ring] = 1
        out.append(ix)
    return out


_cache = {}


def push_pose(k=1, H=34):
    """0.141 (soleil0815: "wenn der Held die Kisten schiebt, sieht das ... aus"): tiefe Schiebe-Haltung aus seinem
    Gemini-Blatt g141_held_schieben_tief.jpg (4 Bilder in Rahmen, Kiste rechts mitgemalt). Die Kiste und der Rahmen
    werden weggeschnitten; 36 Pixel hoch (geduckt), die Haende liegen damit auf Hoehe der Kistenoberkante (16 Pixel
    hohe Kiste), Haende vorn an Spalte 30 (direkt an der Kiste, Trefferbox endet bei 29), Fuesse unten."""
    a = _load("g141_held_schieben_tief")
    boxes = [(16, 236, 350, 590), (366, 236, 698, 590), (712, 236, 1044, 590), (1058, 236, 1390, 590)]
    x0, y0, x1, y1 = boxes[k]
    c = a[y0 + 8:y1 - 8, x0 + 8:x1 - 8]
    r_, g_, b_ = c[..., 0], c[..., 1], c[..., 2]
    m = ~((r_ > 150) & (b_ > 150) & (g_ < 110))                  # Magenta weg
    m &= ~((r_ < 40) & (g_ < 40) & (b_ < 40) & (np.arange(c.shape[1])[None, :] > c.shape[1] - 30))   # Rahmen
    w = c.shape[1]
    m[:, int(w * 0.85):] = False                                 # Kiste beginnt bei 85 % der Rahmenbreite (gemessen)
    lab, nn = ndimage.label(m)
    if nn > 1:
        sz = ndimage.sum(m, lab, range(1, nn + 1))
        m = lab == (int(np.argmax(sz)) + 1)
    rgb, mm = shrink(c, m, H)
    return place(rgb, mm, anchor=30 - mm.shape[1] + 1, bottom=47)


def get():
    if not _cache:
        fr = frames_rgb(); pal = build_palette(fr)
        fr[9] = push_pose()                                      # 0.141: Bild 9 (Platzhalter) = Schieben (Farben wie bisher)
        _cache["fr"] = index(fr, pal); _cache["pal"] = pal
    return _cache["fr"], _cache["pal"]


def build_hero():
    import gen
    fr, pal = get()
    fr = fr + [f[:, ::-1] for f in fr]
    return gen.encode_hero_frames(fr), pal, len(fr), None


if __name__ == "__main__":
    import hero2, mock
    fr, pal = get()
    P = np.array([(60, 40, 30)] + pal, np.uint8)
    old = [np.asarray(f) for f in hero2.frames()]
    OP = np.array([(60, 40, 30)] + [tuple(c) for c in mock.HERO], np.uint8)
    pad = lambda im: np.pad(im, ((2, 2), (2, 2), (0, 0)), constant_values=20)
    row1 = np.concatenate([pad(OP[f]) for f in old[:8] + old[10:13]], 1)
    row2 = np.concatenate([pad(P[f]) for f in fr[:8] + fr[10:13]], 1)
    im = np.concatenate([row1, row2], 0)
    Image.fromarray(im).resize((im.shape[1] * 4, im.shape[0] * 4), Image.NEAREST).save("/tmp/p/hero_vn.png")
    print(pal)
