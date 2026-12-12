"""0.131: Gegner und Mechaniken der letzten Abschnitte aus soleil0815s Blaettern (g131_gegner.jpg, g131_elemente.jpg,
g131_stampfer_ring.jpg, g131_core_kacheln.jpg).

  7-1 The Spire:  Kriecher = Steinwaechter (gleitet, Auge glueht auf, spuckt), Drohne = Turm-Fledermaus
  7-2 Nexus Core: Kriecher = Kernkrabbler (duckt sich, springt), Drohne = Funkenirrlicht, Waechter = Laborroboter
Mechaniken (Bobs im Sperren-Block musbufB+8192): Riss der broeckelnden Plattform, Aufwind-Teilchen, Deckenstampfer
(Kopf, Kolben), Zeit-Schott (zu/offen, gross und klein), Energiebarriere (statt Membran).
Die rosa Teile der Blaetter (Fluegelspur, Aufwind, Staub) werden umgefaerbt bzw. entfernt (soleil0815: Pink war nur
Platzhalter des Generators)."""
import numpy as np
from PIL import Image
from scipy import ndimage
import pixconv
import gemsprites as G

GE = "g131_gegner.jpg"
EL = "g131_elemente.jpg"
ST = "g131_stampfer_ring.jpg"
BAT = [(14, 49, 224, 165), (423, 66, 668, 165), (744, 46, 984, 175), (1141, 55, 1391, 166)]
SENT = [(51, 244, 179, 370), (285, 244, 415, 370), (518, 244, 647, 370), (744, 244, 979, 370), (1180, 244, 1384, 370)]
CRAWL = [(28, 462, 204, 555), (254, 456, 446, 558), (483, 444, 688, 561), (715, 436, 928, 564), (951, 444, 1162, 561)]
WISP = [(79, 647, 155, 736), (309, 641, 392, 749), (539, 627, 631, 754), (765, 616, 875, 760), (1018, 638, 1097, 745)]
_c = {}


def _mask(a, pink_off=False):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mag = (r > 150) & (b > 150) & (g < 120) & (np.abs(r - b) < 95)
    m = ~mag
    if pink_off:                                        # rosa Bewegungsspur / Staub: helles Rosa raus
        m &= ~((r > 170) & (b > 140) & (g < 190) & (r - g > 50))
    m = ndimage.binary_opening(m, np.ones((3, 3)))
    lab, n = ndimage.label(m)
    if n > 1:
        sz = ndimage.sum(m, lab, range(1, n + 1))
        m = np.isin(lab, [i + 1 for i, v in enumerate(sz) if v > sz.max() * 0.04])
    return m


def _fit(f, box, W, H, maxw, maxh, pal, allowed=G.ENEMY, gain=1.05, bottom=True, flip=False, pink_off=False,
         crop_w=None):
    """Ausschnitt -> Indexbild W x H (Figur hoechstens maxw x maxh, mittig, unten oder mittig verankert)."""
    a = G.load(f)
    x0, y0, x1, y1 = box
    if crop_w:
        x1 = min(x1, x0 + crop_w)
    c = a[y0:y1, x0:x1].copy()
    m = _mask(c, pink_off)
    ys, xs = np.nonzero(m)
    c = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
    c = c[idx[0], idx[1]]
    h0, w0 = m.shape
    s = min(maxw / w0, maxh / h0)
    w2, h2 = max(1, round(w0 * s)), max(1, round(h0 * s))
    rgb = pixconv.resize(Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)), (w2, h2)).astype(float)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w2, h2), Image.BOX)) > 110
    ix = G.to_idx(np.clip(rgb * gain, 0, 255), allowed, pal).astype(np.uint8); ix[~al] = 0
    edge = al & ~ndimage.binary_erosion(al, np.ones((3, 3)), border_value=0)
    ix[edge] = 1
    t = np.zeros((H, W), np.uint8)
    ox = (W - w2) // 2
    oy = H - h2 if bottom else (H - h2) // 2
    t[oy:oy + h2, ox:ox + w2] = ix
    if flip:
        t = t[:, ::-1].copy()
    return t


# ---------------------------------------------------------------- Gegner
def crawl(theme, pal):
    """4 Laufbilder + Warnbild, 32 x 24, Blick links."""
    key = ("crawl", theme)
    if key not in _c:
        if theme == "spire":                            # Steinwaechter: zu, halb, zu, halb - Warnbild: Auge offen
            fr = [_fit(GE, SENT[k], 32, 24, 24, 24, pal) for k in (0, 1, 0, 1)]
            fr.append(_fit(GE, SENT[2], 32, 24, 24, 24, pal))
        else:                                            # Kernkrabbler (Blatt schaut nach rechts)
            fr = [_fit(GE, CRAWL[k], 32, 24, 32, 22, pal, flip=True) for k in range(5)]
        _c[key] = fr
    return _c[key]


def drone(theme, pal):
    """4 Bilder 32 x 24 (Blick links)."""
    key = ("drone", theme)
    if key not in _c:
        if theme == "spire":
            _c[key] = [_fit(GE, BAT[k], 32, 24, 32, 20, pal, bottom=False, pink_off=True) for k in range(4)]
        else:
            _c[key] = [_fit(GE, WISP[k], 32, 24, 22, 22, pal, bottom=False, gain=1.15) for k in range(4)]
    return _c[key]


def troop(theme, pal):
    """6 Bilder 48 x 36 (4 Laufen, Ausholen, Schlag/Schuss), Blick links."""
    key = ("troop", theme)
    if key not in _c:
        if theme == "spire":                            # Steinwaechter gross: zu/halb, Auge, Feuer
            fr = [_fit(GE, SENT[k], 48, 36, 36, 34, pal) for k in (0, 1, 0, 1, 2)]
            fr.append(_fit(GE, SENT[3], 48, 36, 46, 34, pal, crop_w=200, flip=True))
            fr = [f if i < 5 else f for i, f in enumerate(fr)]
        else:
            import enem104
            fr = enem104.troop_frames("lab", pal)
        _c[key] = [np.asarray(f, np.uint8) for f in fr]
    return _c[key]


# ---------------------------------------------------------------- Mechaniken
def crack(pal):
    """Riss auf der broeckelnden Plattform: das gerissene Bild 48 x 16 (wird ueber die Kacheln gelegt)."""
    import gemreactor                                   # 0.132: Reaktorplatte mit gruen leuchtenden Rissen
    return np.asarray(gemreactor.crumble(1), np.uint8)


def updraft(pal):
    """Aufwind: 4 Teilchenbilder 16 x 16, hell (Weiss/Hellgrau/Cyan statt Rosa)."""
    boxes = [(36, 598, 160, 716), (202, 582, 335, 710), (378, 577, 492, 719), (554, 579, 616, 709)]
    a = G.load(EL)
    out = []
    for (x0, y0, x1, y1) in boxes:
        c = a[y0:y1, x0:x1]
        r, g, b = c[..., 0], c[..., 1], c[..., 2]
        mag = (r > 200) & (b > 200) & (g < 90)
        lum = c.mean(-1)
        m = ~mag & (lum > 120)
        m = ndimage.binary_opening(m, np.ones((2, 2)))
        al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((16, 16), Image.BOX)) > 70
        l2 = np.asarray(Image.fromarray(lum.astype(np.uint8)).resize((16, 16), Image.BOX))
        t = np.where(l2 > 205, 12, np.where(l2 > 170, 15, 11)).astype(np.uint8)
        t[~al] = 0
        out.append(t)
    return out


def crusher(pal):
    """Deckenstampfer: Kopf 32 x 32 (Ruhe, Warnung mit rotem Licht) und Kolben 32 x 16 (nahtlos)."""
    boxes = [(12, 52, 344, 274), (362, 52, 695, 284)]
    out = []
    for k, (x0, y0, x1, y1) in enumerate(boxes):
        a = G.load(ST)
        c = a[y0:y1, x0:x1].copy()
        m = _mask(c, pink_off=True)
        ys, xs = np.nonzero(m)
        # Kopf: unterer Teil (ab ~45 % der Hoehe), Kolben: das schmale Stueck darueber
        H0 = ys.max() + 1
        yh = int(H0 * 0.44)
        head = c[yh:H0]; mh = m[yh:H0]
        xs2 = np.nonzero(mh.any(0))[0]
        head = head[:, xs2.min():xs2.max() + 1]; mh = mh[:, xs2.min():xs2.max() + 1]
        idx = ndimage.distance_transform_edt(~mh, return_distances=False, return_indices=True)
        head = head[idx[0], idx[1]]
        rgb = pixconv.resize(Image.fromarray(np.clip(head, 0, 255).astype(np.uint8)), (32, 28)).astype(float)
        al = np.asarray(Image.fromarray((mh * 255).astype(np.uint8)).resize((32, 28), Image.BOX)) > 110
        ix = G.to_idx(np.clip(rgb * 1.25, 0, 255), (1, 2, 3, 4, 9, 10, 11, 12, 13, 8, 7), pal).astype(np.uint8)
        ix[~al] = 0
        edge = al & ~ndimage.binary_erosion(al, np.ones((3, 3)), border_value=0); ix[edge] = 1
        t = np.zeros((32, 32), np.uint8); t[4:] = ix
        if k == 1:                                    # Warnung: rotes Licht kraeftig
            t[(t == 13) | (t == 7)] = 8
        out.append(t)
    # Kolben: aus dem schmalen Hals des ersten Bildes, waagerecht nahtlos genug, senkrecht wiederholt
    a = G.load(ST)
    x0, y0, x1, y1 = boxes[0]
    c = a[y0:y1, x0:x1]
    m = _mask(c)
    ys, xs = np.nonzero(m)
    band = c[int((ys.max() + 1) * 0.26):int((ys.max() + 1) * 0.40)]
    mb = m[int((ys.max() + 1) * 0.26):int((ys.max() + 1) * 0.40)]
    xs2 = np.nonzero(mb.any(0))[0]
    band = band[:, xs2.min():xs2.max() + 1]; mb = mb[:, xs2.min():xs2.max() + 1]
    rgb = pixconv.resize(Image.fromarray(np.clip(band, 0, 255).astype(np.uint8)), (12, 16)).astype(float)
    ix = G.to_idx(np.clip(rgb * 1.3, 0, 255), (1, 2, 3, 4, 9, 10, 11, 12), pal).astype(np.uint8)
    ix[:, 0] = 1; ix[:, -1] = 1
    rod = np.zeros((16, 32), np.uint8); rod[:, 10:22] = ix
    out.append(rod)
    return out


def shutter(pal, h):
    """Zeit-Schott: zu und offen, 32 x h (64 = 4 Kacheln, 32 = im Rollschacht)."""
    boxes = [(894, 48, 1113, 336), (1127, 48, 1348, 336)]
    a = G.load(EL)
    out = []
    for (x0, y0, x1, y1) in boxes:
        c = a[y0 + 2:y1 - 2, x0 + 2:x1 - 2]
        rgb = pixconv.resize(Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)), (32, h)).astype(float)
        ix = G.to_idx(np.clip(rgb * 1.1, 0, 255), (1, 2, 3, 4, 9, 10, 11, 12, 14, 7, 8), pal).astype(np.uint8)
        ix[ix == 0] = 1
        ix[0] = 1; ix[-1] = 1; ix[:, 0] = 1; ix[:, -1] = 1
        out.append(ix)
    return out


BARR = "g139_barriere.jpg"
BAR_ON = [(215, 55, 515, 248), (893, 55, 1193, 248)]
BAR_BRK = [(214, 526, 515, 727), (554, 526, 854, 727), (893, 526, 1194, 727)]
BAR_OFF = ((554, 292, 854, 338), (554, 443, 854, 487))


def barrier_frames(pal):
    """0.139 (soleil0815: "man sieht nicht, welche Barrieren entleert sind"): soleil0815s neues Blatt - Sender oben und unten,
    dazwischen das rote Energiefeld. 0/1 an (pulsiert), 2-4 Zerplatzen (Blatt BREAK 1-3), 5 Funkenreste, 6 AUS (nur
    die leeren Sender - so bleibt sie nach dem Zerplatzen sichtbar). Je 6 Scheiben 32 x 16 (oben Sender, unten Sender)."""
    import sheets103 as S
    a = G.load(BARR).astype(float)
    AL = (1, 2, 3, 4, 9, 10, 11, 5, 6, 14, 12, 13, 8, 7)

    def q(c, W, H, keep_alpha=True, gain=1.0):
        m = _mask(c.astype(np.uint8) if c.dtype != np.uint8 else c)
        if not keep_alpha:                                     # stehendes Feld: ganz deckend (das Rosa ist Energie)
            m[:] = True
        if (~m).any() and m.any():
            idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
            c = c[idx[0], idx[1]]
        rgb = pixconv.resize(Image.fromarray(np.clip(c * gain, 0, 255).astype(np.uint8)), (W, H)).astype(float)
        al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BOX)) > 110
        ix = G.to_idx(rgb, AL, pal).astype(np.uint8)
        ix[~al] = 0
        return ix

    def caps(box):
        x0, y0, x1, y1 = box
        top = q(a[y0:y0 + 46, x0:x1], 32, 8)
        bot = q(a[y1 - 46:y1, x0:x1], 32, 8)
        return top, bot

    def field(box, gain=1.0, solid=False):
        x0, y0, x1, y1 = box
        cx = (x0 + x1) // 2
        c = a[y0 + 50:y1 - 50, cx - 60:cx + 60]
        t = q(c, 32, 30, keep_alpha=not solid, gain=gain)
        f = np.vstack([t, t[:, ::-1], t, t[::-1]])[:80]           # gekachelt (gespiegelt - keine harte Naht)
        return f

    def frame(cbox, fbox, gain=1.0, emptyf=False, solid=False):
        top, bot = caps(cbox)
        img = np.zeros((96, 32), np.uint8)
        if not emptyf:
            img[8:88] = field(fbox, gain, solid)
        img[0:8] = np.where(top > 0, top, img[0:8])
        img[88:96] = np.where(bot > 0, bot, img[88:96])
        img[0, :] = np.where(img[0] > 0, 1, 0); img[95, :] = np.where(img[95] > 0, 1, 0)
        return img
    out = [S.slices(frame(BAR_ON[0], BAR_ON[0], solid=True)), S.slices(frame(BAR_ON[1], BAR_ON[1], 1.15, solid=True))]
    for b in BAR_BRK:
        out.append(S.slices(frame(BAR_ON[0], b)))
    # 5: nur noch Funken im leeren Rahmen
    f5 = frame(BAR_ON[0], BAR_BRK[2])
    rng = np.random.default_rng(139)
    mid = f5[8:88]; keep = rng.random(mid.shape) < 0.35
    mid[~keep] = 0
    out.append(S.slices(f5))
    # 6: AUS - leere Sender oben und unten
    top = q(a[BAR_OFF[0][1]:BAR_OFF[0][3], BAR_OFF[0][0]:BAR_OFF[0][2]], 32, 8)
    bot = q(a[BAR_OFF[1][1]:BAR_OFF[1][3], BAR_OFF[1][0]:BAR_OFF[1][2]], 32, 8)
    img = np.zeros((96, 32), np.uint8); img[0:8] = top; img[88:96] = bot
    out.append(S.slices(img))
    return out


def barrier_shreds(pal):
    """0.132: Splitter der Energiebarriere (statt der Membranfetzen): 4 Bilder 16 x 16, gezackte helle Scherben."""
    rng = np.random.default_rng(7)
    out = []
    for k in range(4):
        t = np.zeros((16, 16), np.uint8)
        from PIL import ImageDraw
        im = Image.new("L", (16, 16), 0); d = ImageDraw.Draw(im)
        cx, cy = 8, 8
        pts = []
        for i in range(5):
            a = (i / 5.0) * 2 * np.pi + rng.uniform(-0.4, 0.4) + k
            r = rng.uniform(3, 7)
            pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
        d.polygon(pts, fill=1)
        m = np.asarray(im) > 0
        t[m] = 15 if k % 2 == 0 else 8
        inner = ndimage.binary_erosion(m, np.ones((3, 3)))
        t[inner] = 12
        edge = m & ~ndimage.binary_erosion(m, np.ones((3, 3)), border_value=0)
        t[edge] = 1
        out.append(t)
    return out


# ---------------------------------------------------------------- 0.132: Panzertor, Geblaese, Luftsaeule
BL = "g132_panzertor.jpg"
GB = "g132_geblaese.jpg"
BLASTB = [(20, 131, 255, 685), (296, 131, 530, 684), (570, 131, 806, 685), (846, 132, 1081, 685), (1121, 132, 1355, 685)]
FANB = [(11, 41, 347, 233), (367, 41, 691, 233), (714, 41, 1041, 233), (1060, 41, 1399, 234)]
AIRB = [(94, 292, 263, 572), (440, 292, 607, 572), (787, 292, 948, 572), (1136, 292, 1304, 572)]
DEBB = [(264, 667, 318, 729), (424, 648, 506, 732), (593, 667, 653, 717), (763, 673, 799, 714)]
DOORI = (1, 2, 3, 4, 9, 10, 11, 12, 14, 5, 6, 7, 8, 13)


def _plain(f, box, W, H, allowed, pal, gain=1.0, outline=True, arr=None):
    a = G.load(f) if arr is None else arr
    x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1].copy()
    m = _mask(c)
    idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
    c = c[idx[0], idx[1]]
    rgb = pixconv.resize(Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)), (W, H)).astype(float)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BOX)) > 110
    ix = G.to_idx(np.clip(rgb * gain, 0, 255), allowed, pal).astype(np.uint8); ix[~al] = 0
    if outline:
        edge = al & ~ndimage.binary_erosion(al, np.ones((3, 3)), border_value=0)
        ix[edge] = 1
    return ix


def blast_door(pal, h):
    """Panzertor 32 x h (64 gross, 32 im Rollschacht = untere Haelfte), 5 Bilder: 0 offen (Lampe gruen), 1 offen
    (Lampe rot - gleich schliesst es), 2 halb zu, 3 schlaegt zu (Funken), 4 zu. soleil0815: "Schotts nicht deutlich
    genug - ein Panzertor mit Warnstreifen und Warnlicht"."""
    out = []
    for b in BLASTB:
        ix = _plain(BL, b, 32, 64, DOORI, pal, 1.1)
        k = len(out)
        if k <= 2:                                      # offen: die schwarze Oeffnung ist frei (man sieht hindurch)
            hole = np.zeros_like(ix, bool); hole[8:, 6:26] = True
            blk = (ix == 1) & hole
            lab, n = ndimage.label(blk)
            if n:
                sz = ndimage.sum(blk, lab, range(1, n + 1))
                ix[np.isin(lab, [i + 1 for i, v in enumerate(sz) if v > 40])] = 0
        out.append(ix if h == 64 else ix[32:].copy())
    return out


def fan(pal):
    """Bodengeblaese 48 x 24, 4 Bilder (Fluegel drehen), gruenes Leuchten darunter.
    0.135 (soleil0815: "die Luefter wackeln wie bloede"): soleil0815s vier Bilder haben verschiedene Gehaeuse und das Rad
    sitzt jedes Mal woanders - jetzt ein Gehaeuse (Bild 4, das vollstaendige) und nur das Rad dreht sich darin
    (je 22,5 Grad, vier Fluegel: nach 4 Bildern wieder gleich)."""
    a = np.asarray(G.load(GB), float)
    x0, y0, x1, y1 = FANB[3]
    cx, cy, r = x0 + 169, y0 + 88, 70
    yy, xx = np.mgrid[y0:y1, x0:x1]
    disc = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
    out = []
    for k in range(4):
        b = a.copy()
        if k:
            sub = Image.fromarray(a[cy - r:cy + r + 1, cx - r:cx + r + 1].astype(np.uint8))
            rot = np.asarray(sub.rotate(-22.5 * k, resample=Image.BICUBIC), float)
            blk = b[y0:y1, x0:x1]
            yi, xi = np.where(disc)
            blk[yi, xi] = rot[yi + y0 - (cy - r), xi + x0 - (cx - r)]
        out.append(_plain(GB, FANB[3], 48, 24, (1, 2, 3, 4, 9, 10, 11, 12, 7, 8), pal, 1.1, arr=b))
    return out


def air(pal):
    """Luftsaeule 32 x 32, 4 Bilder: helle Schlieren (weiss/hellgruen), halbdurchsichtig als Raster."""
    out = []
    a = G.load(GB)
    for (x0, y0, x1, y1) in AIRB:
        c = a[y0:y1, x0:x1].astype(float)
        r, g, b = c[..., 0], c[..., 1], c[..., 2]
        st = np.clip((g - 60) / 140.0, 0, 1)            # Schliere: Gruenanteil ueber dem Magenta
        st = pixconv.resize(Image.fromarray((st * 255).astype(np.uint8)), (32, 32)).astype(float) / 255.0
        if st.ndim == 3:
            st = st.mean(-1)
        t = np.zeros((32, 32), np.uint8)
        yy, xx = np.mgrid[0:32, 0:32]
        chk = (yy + xx) % 2 == 0
        t[(st > 0.8) & chk] = 12                       # nur als Raster - der Held bleibt in der Saeule sichtbar
        t[(st > 0.62) & (st <= 0.8) & chk] = 8
        t[(st > 0.45) & (st <= 0.62) & ((yy % 2 == 0) & (xx % 4 == 0))] = 7
        out.append(t)
    return out


def debris(pal):
    """Mitgerissene Teilchen 16 x 16: Funke, Staubwirbel, Blechsplitter, Schraube."""
    out = []
    for b in DEBB:
        ix = _plain(GB, b, 12, 12, (1, 2, 3, 4, 9, 10, 11, 12, 14, 8), pal, 1.15)
        t = np.zeros((16, 16), np.uint8); t[2:14, 2:14] = ix
        out.append(t)
    return out
