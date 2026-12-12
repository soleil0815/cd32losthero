"""0.94: Stimmungs-Deko aus soleil0815s Gemini-Blaettern (assets/gemini/atmo/) fuer die Lauf-Level.

Die Grafik liegt nicht im Programm, sondern als eigener Abschnitt in der Leveldatei und wird in den Musikpuffer A
geladen (in den Lauf-Leveln spielt keine Levelmusik mehr). Gleiches Layout in jedem Level, Farben je Level.
Enthaelt ausserdem zwei kurze Stuecke als Samples: Gefahr (AMBUSH!, RUN! ...) und Kapsel-Fanfare.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

D = "/home/claude/lh/assets/gemini/atmo/"


def _key(c):
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    return ~((r > 140) & (b > 140) & (g < 120) & (np.abs(r - b) < 100))


def _cells(name, n, rows=None, drop_dark=False):
    a = np.asarray(Image.open(D + name).convert("RGB")).astype(float)
    if rows:
        a = a[rows[0]:rows[1]]
    W = a.shape[1] // n
    out = []
    for i in range(n):
        c = a[:, i * W:(i + 1) * W]
        m = _key(c)
        if drop_dark:
            m &= c.max(2) > 45
        m = ndimage.binary_opening(m, iterations=1)
        lab, k = ndimage.label(m)
        if k > 1:                                       # Krümel weg
            s = ndimage.sum(m, lab, range(1, k + 1))
            m = np.isin(lab, [j + 1 for j, v in enumerate(s) if v > max(6, s.max() * 0.004)])
        out.append((c, m))
    return out


def _bbox(m):
    ys, xs = np.where(m)
    return ys.min(), ys.max() + 1, xs.min(), xs.max() + 1


def _fit(c, m, box, w, h, valign="bottom", scale=None):
    y0, y1, x0, x1 = box
    c = c[y0:y1, x0:x1]; m = m[y0:y1, x0:x1]
    if (~m).any() and m.any():
        idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
        c = c[idx[0], idx[1]]
    s = scale if scale else min(w / c.shape[1], h / c.shape[0])
    W2, H2 = max(1, round(c.shape[1] * s)), max(1, round(c.shape[0] * s))
    W2, H2 = min(W2, w), min(H2, h)
    rgb = np.asarray(Image.fromarray(c.astype(np.uint8)).resize((W2, H2), Image.BOX)).astype(float)
    mm = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W2, H2), Image.BOX)) > 100
    R = np.zeros((h, w, 3)); M = np.zeros((h, w), bool)
    oy = {"bottom": h - H2, "top": 0, "center": (h - H2) // 2}[valign]
    ox = (w - W2) // 2
    R[oy:oy + H2, ox:ox + W2] = rgb; M[oy:oy + H2, ox:ox + W2] = mm
    return R, M


def _group(cells, w, h, valign="bottom", own=False):
    """alle Bilder mit gemeinsamem Ausschnitt (Lage bleibt erhalten) oder je eigenem"""
    if own:
        return [_fit(c, m, _bbox(m), w, h, valign) for c, m in cells]
    bb = [_bbox(m) for c, m in cells if m.any()]
    box = (min(b[0] for b in bb), max(b[1] for b in bb), min(b[2] for b in bb), max(b[3] for b in bb))
    s = min(w / (box[3] - box[2]), h / (box[1] - box[0]))
    return [_fit(c, m, box, w, h, valign, s) for c, m in cells]


def warn_domes():
    """0.129 (soleil0815: "Gegner bleiben stehen, ich habe sie erwischt, sie sind immer noch da"): die Warnleuchte war
    mit Wandhalter auf 16 x 16 gestaucht und sah aus wie ein kleiner Roboter - jetzt nur die Kuppel mit Ring, so gross
    wie moeglich (die Lichtkegel bleiben als Drehung im Glas)"""
    cells = _cells("warnlicht2.jpg", 4)
    y0, y1, x0, x1 = _bbox(cells[3][1])
    cut = y0 + int((y1 - y0) * 0.60)
    xs = np.where(cells[3][1][y0:cut].any(0))[0]
    out = []
    for c, m in cells:
        m = m.copy()
        m[cut:] = False
        m[:, :xs.min()] = False
        m[:, xs.max() + 1:] = False
        out.append((c, m))
    return out


# ---------------------------------------------------------------- Rohbilder (RGB, Maske)
def raw():
    R = {}
    dr = _cells("tropfen.jpg", 6)
    R["DRIP"] = ([_fit(*dr[0], _bbox(dr[0][1]), 16, 16, "top"), _fit(*dr[1], _bbox(dr[1][1]), 16, 16, "center", 0.11)] +
                 [_fit(*dr[i], _bbox(dr[i][1]), 16, 16, "bottom", 0.11) for i in (3, 4, 5)])
    R["SPORE"] = _group(_cells("sporen.jpg", 4, drop_dark=True), 16, 16, "center")
    R["BAT"] = _group(_cells("fledermaus.jpg", 4), 32, 16, "center", own=True)
    R["STEAM"] = steam_frames()                   # 0.97: sauber gezeichnet (soleil0815s Bild liess Reste stehen)
    R["SPARK"] = _group(_cells("funken.jpg", 4), 32, 32, "top")
    R["WARN"] = _group(warn_domes(), 16, 16, "bottom")
    gl = _cells("glut.jpg", 4)
    top = []
    for c, m in gl[:3]:                                   # Tiegel mit Tropfen (oberer Teil)
        mm = m.copy(); mm[300:] = False
        top.append((c, mm))
    R["GLUTC"] = _group(top, 32, 24, "top")
    c2, m2 = gl[2]
    m2d = m2.copy(); m2d[:240] = False                     # fallender Tropfen allein
    c3, m3 = gl[3]
    m3s = m3.copy(); m3s[:480] = False                     # Spritzer am Boden
    R["GLUTD"] = [_fit(c2, m2d, _bbox(m2d), 16, 16, "center", 0.085)]
    R["GLUTS"] = [_fit(c3, m3s, _bbox(m3s), 16, 16, "bottom", 0.085)]
    # 0.139: Schott-Tuer und Tuerlampe (seit 0.103 ungenutzt) entfernt
    # 0.98: Schriftzug WARNING fuer den Auftritt des Skorpions (soleil0815s Gemini-Blatt, Magenta-Grund)
    a = np.asarray(Image.open("/home/claude/lh/gfxsrc/boss_warnung.jpg").convert("RGB")).astype(float)
    c = a[150:360, 100:1280]
    m = _key(c)
    m = ndimage.binary_opening(m, iterations=1)
    R["WARNB"] = [_fit(c, m, _bbox(m), 160, 24, "center")]
    # 0.99: Labortuer mit Kartenleser (soleil0815s Blatt labortuer_karte.jpg): zu/rot, halb, fast, offen/gruen.
    # Das schwarze Innere der offenen Tuer wird durchsichtig (soleil0815: keine schwarzen Balken).
    a = np.asarray(Image.open("/home/claude/lh/gfxsrc/labortuer_karte.jpg").convert("RGB")).astype(float)
    ld = []
    for x0, x1 in ((28, 336), (366, 676), (710, 1018), (1054, 1362)):
        c = a[262:748, x0:x1]
        m = _key(c)
        dk = c.max(2) < 40
        lab, k = ndimage.label(dk)
        if k:
            sz = ndimage.sum(dk, lab, range(1, k + 1))
            for i, s_ in enumerate(sz):
                if s_ > 3000:
                    m &= lab != i + 1
        m = ndimage.binary_opening(m, iterations=1)
        ld.append((c, m))
    R["LDOOR"] = [_fit(c, m, (0, ld[0][0].shape[0], 0, ld[0][0].shape[1]), 32, 48, "bottom") for c, m in ld]
    cd = []
    for x0, x1 in ((28, 218), (246, 436)):
        c = a[25:213, x0:x1]
        m = _key(c) & ~((c[..., 0] > 120) & (c[..., 2] > 120) & (c[..., 1] < 60))   # auch das dunkle Lila weg
        m = ndimage.binary_opening(m, iterations=2)
        cd.append((c, m))
    R["CARD"] = _group(cd, 16, 16, "center")
    import gemlab                                        # 0.99: Kugelblitze des Robo-Aals (soleil0815s Blatt)
    zz = []
    for f in range(4):
        ix = np.asarray(gemlab.zap(f))
        zz.append(((gemlab.PAL[np.maximum(ix, 1) - 1]).astype(float), ix > 0))
    R["ZAP"] = [(c, m) for c, m in zz]
    # 0.98b: Hebel der Giesserei (soleil0815s Blatt): oben/rot = Feuer an, unten/gruen = Feuer aus
    a = np.asarray(Image.open("/home/claude/lh/gfxsrc/hebel.jpg").convert("RGB")).astype(float)
    lv = []
    for x0, x1 in ((170, 540), (900, 1275)):
        c = a[95:635, x0:x1]
        m = _key(c)
        m = ndimage.binary_opening(m, iterations=1)
        lv.append(_fit(c, m, (0, c.shape[0], 0, c.shape[1]), 32, 32, "bottom"))
    R["LEVER"] = lv
    # 0.102: soleil0815s Aufzuege (Ausgang am Ende der ersten Abschnitte) und Warnschilder (Saeure/Flut)
    G_ = "/home/claude/lh/gfxsrc/"
    def crop_(f, box):
        a_ = np.asarray(Image.open(G_ + f).convert("RGB")).astype(float)
        x0, y0, x1, y1 = box
        c_ = a_[y0:y1, x0:x1]
        m_ = ndimage.binary_opening(_key(c_), iterations=1)
        return c_, m_
    for th_, (cl_, op_) in {1: ((158, 5, 358, 233), (364, 5, 568, 233)), 3: ((159, 262, 357, 488), (365, 262, 567, 488)),
                            4: ((159, 518, 353, 745), (365, 518, 565, 745))}.items():
        R[f"LIFT{th_}"] = [_fit(*crop_("aufzuege.jpg", b_), _bbox(crop_("aufzuege.jpg", b_)[1]), 48, 64, "bottom") for b_ in (cl_, op_)]
    import gemtal as _gt_                              # 0.125: Tal - soleil0815s Steintor als Ausgang
    R["LIFT9"] = [_fit(c_, m_, _bbox(m_), 48, 64, "bottom") for c_, m_ in
                  [(_r * 1.0, _a) for _r, _a in _gt_.door_frames()]]
    # 0.131: 7-1 The Spire - soleil0815s Turmtor (zu / offen) als Ausgang
    R["LIFT11"] = [_fit(*crop_("g131_spire_tor.jpg", b_), _bbox(crop_("g131_spire_tor.jpg", b_)[1]), 48, 64, "bottom")
                   for b_ in ((51, 140, 642, 726), (733, 140, 1325, 726))]
    for th_, (off_, on_) in {1: ((136, 121, 446, 339), (531, 106, 912, 390)), 4: ((136, 613, 436, 825), (526, 572, 902, 861))}.items():
        R[f"HSIGN{th_}"] = [_fit(*crop_("schilder_acid_flood.jpg", b_), _bbox(crop_("schilder_acid_flood.jpg", b_)[1]), 32, 24, "center")
                            for b_ in (off_, on_)]
    return R


def steam_frames():
    """Dampfstoss 32x48: Bild 0-4 Wolke steigt aus dem Rohr und loest sich auf, Bild 5 nur das Rohr (Ruhe).
    RGB + Maske; weiche Ballen, ohne einzelne Streupunkte."""
    out = []
    yy, xx = np.mgrid[0:48, 0:32].astype(float)
    rng = np.random.default_rng(7)
    blobs = [(16 + rng.uniform(-3, 3), 0.0, rng.uniform(4.5, 6.5)) for _ in range(7)]
    for f in range(6):
        rgb = np.zeros((48, 32, 3)); m = np.zeros((48, 32), bool)
        if f < 5:
            dens = np.zeros((48, 32))
            for i, (bx, _, br) in enumerate(blobs):
                t = f + i * 0.45
                cy = 40 - t * 7.5
                cx = bx + np.sin(t * 1.3 + i) * (1 + t * 0.8)
                r = br * (0.6 + t * 0.25)
                if cy + r < 0:
                    continue
                dens += np.clip(1 - np.hypot(xx - cx, (yy - cy) * 1.1) / r, 0, 1) * (1 - f * 0.17)
            dens *= 1 - np.clip((44 - yy) / 60, 0, 1) * 0.2
            m = dens > 0.28 + f * 0.04
            m = ndimage.binary_opening(m, iterations=1)
            lab, k = ndimage.label(m)
            if k > 1:
                sz = ndimage.sum(m, lab, range(1, k + 1))
                m = np.isin(lab, [j + 1 for j, v in enumerate(sz) if v >= 12])
            g = np.clip(dens, 0, 1)
            col = np.where(g[..., None] > 0.7, (236, 242, 255), np.where(g[..., None] > 0.45, (170, 182, 205), (110, 124, 150)))
            rgb[:] = col
        pipe = (yy >= 42) & (np.abs(xx - 15.5) <= 4)           # kurzes Rohr
        rgb[pipe] = (120, 142, 174)
        rgb[pipe & (np.abs(xx - 15.5) <= 2.5)] = (52, 68, 99)
        rgb[(yy >= 42) & (yy <= 43) & (np.abs(xx - 15.5) <= 5)] = (170, 182, 205)
        m = m | pipe | ((yy >= 42) & (yy <= 43) & (np.abs(xx - 15.5) <= 5))
        out.append((rgb, m))
    return out


SPEC = [("DRIP", 16, 16, False), ("SPORE", 16, 16, False), ("BAT", 32, 16, False), ("STEAM", 32, 48, False),
        ("SPARK", 32, 32, False), ("WARN", 16, 16, False), ("GLUTC", 32, 24, False), ("GLUTD", 16, 16, False),
        ("GLUTS", 16, 16, False), ("WARNB", 160, 24, False), ("LEVER", 32, 32, False),
        ("LDOOR", 32, 48, False), ("CARD", 16, 16, False), ("ZAP", 16, 16, False),
        ("LIFT", 48, 64, False), ("HSIGN", 32, 24, False),          # 0.102: Ausgang, Warnschild (je Thema eigene Bilder)
        ("JETD", 32, 64, False)]                                    # 0.102: haengende Brenner (vorher im Gegner-Speicher)
OUTLINE = {"BAT", "WARN", "GLUTC", "GLUTD", "DRIP"}
ALLOW = {"SPORE": [1, 7, 8, 12], "SPARK": [1, 6, 7, 8, 14, 12], "STEAM": [9, 10, 11, 12],
         "DRIP": [1, 9, 10, 11, 12, 15], "WARN": [1, 2, 5, 6, 9, 10, 11, 12, 14], "GLUTC": [1, 2, 9, 10, 11, 12, 6, 7, 8, 14],
         "GLUTD": [1, 6, 7, 8, 14, 12], "GLUTS": [1, 6, 7, 8, 14, 12], "BAT": [1, 2, 3, 9, 10, 11, 12, 14]}
_RAW = None


def frames(pal, n=None):
    """pal: 15 Farben (Index 1..15) des Levels -> {Name: [Indexbilder]}"""
    global _RAW
    if _RAW is None:
        _RAW = raw()
    P = np.array(pal, float)
    out = {}
    for nm, w, h, mir in SPEC:
        fl = []
        if nm == "JETD":                           # 0.102: schon Indexbilder (Spielpalette)
            import gemsprites
            fl = [np.asarray(gemsprites.jet(k)).astype(np.uint8) for k in (0, 1, 2, 3, 5)]
            if nm == "JETD":
                fl = [f[::-1].copy() for f in fl]
            out[nm] = fl
            continue
        src_ = _RAW[nm] if nm in _RAW else (_RAW.get(f"{nm}{n}") or [(np.zeros((h, w, 3)), np.zeros((h, w), bool))] * 2)
        for rgb, m in src_:
            g = rgb * (1.35 if nm == "BAT" else 1.0)                  # Fledermaus sonst unsichtbar dunkel
            al = np.array(ALLOW.get(nm, range(1, 16)))
            d = (((g[..., None, :] - P[al - 1]) * np.array([0.35, 0.45, 0.2])) ** 2).sum(-1)
            ix = al[d.argmin(-1)].astype(np.uint8)
            ix[~m] = 0
            if nm in OUTLINE:
                ring = ndimage.binary_dilation(m) & ~m
                ix[ring] = 1
            fl.append(ix)
        if nm == "BAT":                                   # fliegt nach links
            fl = [f[:, ::-1].copy() for f in fl]
        out[nm] = fl
        if mir:
            out[nm + "L"] = [f[:, ::-1].copy() for f in fl]
    return out


# ---------------------------------------------------------------- Stuecke (warme Instrumente, als Sample)
STRATE = 3546895 / 642            # Abspielrate bei Periode 642 (Diskettenplatz)


def _render_piece(kind):
    import sys
    sys.path.insert(0, "/home/claude/lh/tracker")
    import songkit as sk, warm
    S = sk.Song(132)
    S.I = warm.instruments()
    p = sk.Pat()
    if kind == "danger":                               # Gefahr: Motiv in d-Moll, gehetzt, dunkel
        warm.bars_pad(p, ["Dm", "Bb"], 34, 3)
        for st in range(0, 32, 2):
            p.note(st, 3, "bass", sk.midi("D2") if st < 16 else sk.midi("Bb1"), 46)
        for st in (0, 4, 8, 12, 16, 20, 24, 28):
            p.note(st, 1, "kick" if st % 8 == 0 else "snare", 0, 44)
        warm.bars_lead(S, p, ["D5 . . . A4 . . . D5 . E5 . F5 . . .", "E5 . . . D5 . . . A4 . . . . . . -"], 44)
        n = 1.95
    else:                                              # Kapsel gefunden: Motiv aufwaerts in D-Dur, hell
        warm.bars_pad(p, ["D", "G"], 30, 3)
        p.note(0, 3, "bass", sk.midi("D2"), 40); p.note(16, 3, "bass", sk.midi("G2") - 12, 40)
        p.note(0, 1, "crash", 0, 24)
        warm.bars_lead(S, p, ["A4 . D5 . E5 . F#5 . A5 . . . . . . .", "B5 . . . A5 . . . D6 . . . . . . -"], 46)
        n = 1.85
    S.pats = [p]; S.order = [0]; S.loop = 0
    st = sk.render(S.blob(), seconds=n, rate=44100)
    x = st.mean(1)
    fade = int(44100 * 0.25)
    x[-fade:] *= np.linspace(1, 0, fade)
    from scipy import signal
    y = signal.resample_poly(x, 5525, 44100)
    y = y / (np.abs(y).max() + 1e-9) * 0.95
    b = np.clip(np.round(y * 127), -128, 127).astype(np.int8).tobytes()
    return b + b"\0" * (len(b) % 2)


_PIECES = {}


def synth_sfx(k, n=None):
    """0.97: eigene Klaenge (8287 Hz): rip = Membran reisst (Gewebe + nasses Platzen, kurzer Hall)"""
    from scipy import signal
    sr = 8287
    rng = np.random.default_rng(5)
    if k == "rip":
        t = np.arange(int(sr * 0.5)) / sr
        nz = rng.uniform(-1, 1, len(t))
        out = np.zeros(len(t))
        for f0, f1, a in ((2600, 500, 1.0), (900, 160, 0.8)):
            fc = f0 * (f1 / f0) ** (t / t[-1])
            seg = []
            for i in range(0, len(t), 256):              # Bandpass gleitet nach unten (Reissen)
                w = fc[i] / (sr / 2)
                b_, a_ = signal.butter(2, [max(0.02, w * 0.7), min(0.95, w * 1.3)], "band")
                seg.append(signal.lfilter(b_, a_, nz[i:i + 256]))
            out += np.concatenate(seg)[:len(t)] * a
        crack = (rng.random(len(t)) < 0.012) * rng.uniform(-1, 1, len(t)) * 3
        out = out * np.exp(-t * 6) + crack * np.exp(-t * 9)
        pop = np.sin(2 * np.pi * np.cumsum(140 * np.exp(-t * 8) + 50) / sr) * np.exp(-t * 18) * 1.2
        out += pop
        verb = np.zeros_like(out)                        # kurzer Hall
        for d_, g_ in ((int(sr * 0.031), 0.45), (int(sr * 0.047), 0.35), (int(sr * 0.073), 0.25)):
            verb[d_:] += out[:-d_] * g_
        y = out + verb
    elif k == "tell":                                    # Boss-Angriff kuendigt sich an
        # 0.108 (soleil0815: "Plingel-Kindergartengeraeusche, Bosse wuerdig"): statt heller Glocken ein tiefes,
        # drohendes Doppel-Grollen (Saegezahn 55/82 Hz, abgedunkelt, mit Rauschen) - gleiche Laenge wie vorher
        t = np.arange(int(sr * 0.32)) / sr
        y = np.zeros(len(t))
        for t0, f, a in ((0.0, 55.0, 0.8), (0.11, 82.0, 1.0)):
            tt = np.clip(t - t0, 0, None); on = t >= t0
            ph = np.cumsum(np.full(len(t), f) * (1 - 0.12 * tt)) / sr
            saw = 2 * (ph % 1.0) - 1 + 0.5 * (2 * ((ph * 1.5) % 1.0) - 1)
            env = np.minimum(tt / 0.02, 1) * np.exp(-tt * 7)
            y += on * saw * env * a
        y += rng.uniform(-1, 1, len(t)) * 0.25 * np.exp(-t * 10)
        b_, a_ = signal.butter(3, 700 / (sr / 2))
        y = np.tanh(signal.lfilter(b_, a_, y) * 2.2)
    y = y / (np.abs(y).max() + 1e-9) * 0.95
    b = np.clip(np.round(y * 127), -128, 127).astype(np.int8).tobytes()
    return b"\0\0" + b + b"\0" * (len(b) % 2)


def gem_sfx(k):
    """0.95: soleil0815s Gemini-Klaenge: Alarm (zwei Zyklen) und Fundklang, 8287 Hz, 8 Bit"""
    import soundfile as sf
    from scipy import signal
    fn = {"alarm": "alarm_gefahr.wav", "fund": "item_fund_kurz.wav", "dash": "dash_jetpack.wav",
          "hook": "haken_schuss.wav", "claw": "haken_greift.wav"}[k]
    x, sr = sf.read("/home/claude/lh/assets/gemini/sfx/" + fn)
    if x.ndim > 1:
        x = x.mean(1)
    if k == "alarm":
        x = x[:int(sr * 1.7)]                       # zwei Zyklen
        f = int(sr * 0.08)
        x[-f:] *= np.linspace(1, 0, f)
    rate = 8287
    if k == "dash":                                 # 0.96 (soleil0815: "etwas langgezogen"): gedehnt und tiefer,
        b_, a_ = signal.butter(2, 2600 / (sr / 2))  # weicher Anfang, langer Ausklang
        x = signal.lfilter(b_, a_, x)
        x = signal.resample_poly(x, 3, 2)           # 1,5-mal so lang (bei gleicher Abspielrate tiefer)
        n_ = len(x)
        env = np.minimum(1, np.arange(n_) / (sr * 0.05)) * np.linspace(1, 0, n_) ** 0.6
        x = x * env
    elif k == "hook":                               # Abschuss + Seil: nur 0,4 s, sanft aus
        x = x[:int(sr * 0.4)]
        f = int(sr * 0.12)
        x[-f:] *= np.linspace(1, 0, f)
    elif k == "claw":                               # Einrasten: kurz
        x = x[:int(sr * 0.22)]
        f = int(sr * 0.08)
        x[-f:] *= np.linspace(1, 0, f)
    y = signal.resample_poly(x, rate, sr)
    y = y / (np.abs(y).max() + 1e-9) * 0.97
    b = np.clip(np.round(y * 127), -128, 127).astype(np.int8).tobytes()
    return b"\0\0" + b + b"\0" * (len(b) % 2)


def piece(kind):
    if kind not in _PIECES:
        _PIECES[kind] = _render_piece(kind)
    return _PIECES[kind]


USE = {1: {"DRIP", "SPORE", "BAT", "WARN", "WARNB", "LIFT", "HSIGN"},     # 0.103: Schott liegt in musbufB
       3: {"STEAM", "SPARK", "GLUTC", "GLUTD", "GLUTS", "WARN", "LEVER", "LIFT", "JETD"},
       4: {"DRIP", "STEAM", "WARN", "LDOOR", "CARD", "ZAP", "LIFT", "HSIGN"},
       9: {"LIFT", "WARN", "BAT"}, 10: {"BAT"}, 11: {"LIFT"}, 12: {"WARNB"}}   # 0.141: 7-2 - grosses WARNING vor dem Endboss                                # 0.125: Tal - Steintor      # 0.99: Labor mit soleil0815s Tuer (auch die Abkuerzungen)


def blob(pal, bob_bytes, n=None):
    """Abschnitt fuer musbufA: Bobs (Daten, Maske) und die zwei Stuecke. Rueckgabe (bytes, {Konstante: Wert})"""
    fr = frames(pal, n)
    data = bytearray(); cst = {}
    for nm, w, h, mir in SPEC:
        for tag in ([nm] + ([nm + "L"] if mir else [])):
            for i, ix in enumerate(fr[tag]):
                d, mm, ww = bob_bytes(ix, ix > 0, w, h)
                if n is not None and nm not in USE.get(n, set()):      # im Level unbenutzt: Nullen (packt sich weg)
                    d, mm = bytes(len(d)), bytes(len(mm))
                cst[f"DC_{tag}_{i}_D"] = len(data); data += d
                cst[f"DC_{tag}_{i}_M"] = len(data); data += mm
            cst[f"DC_{nm}_WW"] = ww; cst[f"DC_{nm}_H"] = h
    import sfx106
    for k in ("alarm", "fund", "rip", "tell") + sfx106.ABIL + tuple(sfx106.ENEMY):   # 0.95: soleil0815s Alarm/Fund, 0.97 eigene
        if k in ("rip", "tell"):
            s = synth_sfx(k)
        elif k in ("alarm", "fund"):
            s = gem_sfx(k)
        else:                                           # 0.106: Faehigkeiten und Gegner - eigene Klaenge
            s = sfx106.make(k)
            if k in ("hiss", "claw", "hook"):    # 0.109 (soleil0815: "nichts Schrilles"): sanft abdunkeln
                from scipy import signal as _sg
                x_ = np.frombuffer(s, np.int8).astype(float); pk_ = np.abs(x_).max() + 1e-9
                bb_, aa_ = _sg.butter(2, 2000 / (8287 / 2))
                y_ = _sg.lfilter(bb_, aa_, x_); y_ = y_ / (np.abs(y_).max() + 1e-9) * pk_
                s = np.clip(np.round(y_), -127, 127).astype(np.int8).tobytes()
            if n is not None and sfx106.ENEMY.get(k, n) != n:
                s = bytes(len(s))                       # im Level unbenutzt: Nullen (packt sich weg)
        cst[f"DC_{k.upper()}"] = len(data); cst[f"DC_{k.upper()}LEN"] = len(s) // 2
        data += s
    # 0.97: Alarm je Level - Tonhoehe (Periode) und Echo (Bilder): Hoehle hallend, Giesserei tief wie ein
    # Industriehorn, Labor hoeher und trocken
    per, echo = {1: (428, 7), 3: (540, 0), 4: (360, 0)}.get(n, (428, 0))
    cst["DC_ALPER"] = len(data); data += per.to_bytes(2, "big")
    cst["DC_ALECHO"] = len(data); data += echo.to_bytes(2, "big")
    while len(data) % 8:
        data += b"\0"
    cst["DC_ATMO"] = len(data)                          # dahinter: Hintergrundgeraeusche (atmo.py, eigener Abschnitt)
    return bytes(data), cst


def preview(path, pal):
    fr = frames(pal)
    P = np.vstack([[30, 30, 40], pal]).astype(np.uint8)
    rows = []
    for nm, w, h, mir in SPEC:
        row = np.concatenate([np.pad(P[f], ((2, 2), (2, 2), (0, 0)), constant_values=70) for f in fr[nm]], 1)
        rows.append(row)
    W = max(r.shape[1] for r in rows)
    im = np.concatenate([np.pad(r, ((3, 3), (0, W - r.shape[1]), (0, 0)), constant_values=10) for r in rows], 0)
    Image.fromarray(im).resize((im.shape[1] * 5, im.shape[0] * 5), Image.NEAREST).save(path)


# ---------------------------------------------------------------- Platzierung (gen.py, je Level)
SOLID = {1, 3, 4, 5, 17, 23, 24}
FLOOR = SOLID | {2}
BLOCK = SOLID | {2, 6, 7}
T_DRIP, T_SPORE, T_STEAM, T_SPARK, T_GLUT, T_WARN, T_BAT, T_LEVER = 1, 2, 3, 4, 5, 6, 7, 8


def place(m, n, gates, start, arena_x):
    """-> Liste (Art, x, y, p, q) in Pixeln. Hoehle: Tropfen, Sporen, Fledermaus; Giesserei: Dampf, Funken,
    Glut-Tiegel; Labor: Tropfen, Dampf. Warnlichter an Laserzaun/Membran."""
    H, W = m.shape
    sol = lambda x, y: 0 <= x < W and 0 <= y < H and int(m[y, x]) in SOLID
    emp = lambda x, y: 0 <= x < W and 0 <= y < H and int(m[y, x]) not in BLOCK
    out = []
    rng = np.random.default_rng(100 + n)
    sx = start[0]

    def ceil_spots(minfall=4, maxfall=13):
        res = []
        for x in range(2, W - 2):
            for y in range(0, H - 6):
                if sol(x, y) and all(emp(x, y + k) for k in range(1, minfall + 1)):
                    yf = None
                    for k in range(minfall + 1, maxfall + 1):
                        if y + k < H and int(m[y + k, x]) in FLOOR:
                            yf = y + k
                            break
                        if not emp(x, y + k):
                            break
                    if yf:
                        res.append((x, y, yf))
        return res

    def clear(c):                                    # 0.96: keine Extras/Kisten im Bereich des Bobs (sonst
        x0, y0 = c[0], c[1]                          # bleiben beim Wiederherstellen Reste stehen - Dampf)
        return not any(17 <= int(m[yy, xx]) <= 24 and int(m[yy, xx]) not in (23, 24)
                       for yy in range(max(0, y0 - 5), min(H, y0 + 6)) for xx in range(max(0, x0 - 2), min(W, x0 + 4)))

    def pick(cands, num, gap, avoid_start=0, avoid_arena=True):
        res = []
        idx = rng.permutation(len(cands))
        for i in idx:
            c = cands[i]
            if not clear(c):
                continue
            if abs(c[0] - sx) < avoid_start:
                continue
            if avoid_arena and c[0] > arena_x - 6:
                continue
            if all(abs(c[0] - r[0]) >= gap for r in res):
                res.append(c)
            if len(res) >= num:
                break
        return sorted(res)

    def fall(y0, y1):                                # Bilder bis zum Aufprall bei y = y0 + d*d/8
        d = 0
        while y0 + d * d // 8 < y1:
            d += 1
        return d

    cs = ceil_spots()
    if n in (1, 4):
        for (x, y, yf) in pick(cs, 14 if n == 1 else 9, 12):
            y0 = (y + 1) * 16
            out.append((T_DRIP, x * 16, y0, yf * 16, fall(y0 + 8, yf * 16 - 16)))
    if n == 1:
        free = [(x, y) for x in range(4, W - 4) for y in range(2, H - 3)
                if all(emp(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1))]
        for (x, y) in pick(free, 16, 16, 0, False):
            out.append((T_SPORE, x * 16, y * 16, 0, 0))
        out.append((T_BAT, 0, 0, 0, 0))
    if n == 3:
        for (x, y, yf) in pick([c for c in cs if c[2] - c[1] >= 6], 8, 22, 18):
            y0 = (y + 1) * 16
            out.append((T_GLUT, x * 16, y0, yf * 16, fall(y0 + 20, yf * 16 - 16)))
        sp = [c for c in cs if c not in out]
        for (x, y, yf) in pick(sp, 9, 18):
            out.append((T_SPARK, x * 16, (y + 1) * 16, 0, 0))
    if n in (3, 4):
        fl = [(x, y) for x in range(2, W - 3) for y in range(4, H)
              if sol(x, y) and sol(x + 1, y) and all(emp(x, y - k) and emp(x + 1, y - k) for k in (1, 2, 3))]
        for (x, y) in pick(fl, 10 if n == 3 else 6, 20, 6):
            out.append((T_STEAM, x * 16, y * 16, 0, 0))
    # 0.129 (soleil0815: "zwei Gegner bleiben im Bild einfach so stehen"): die Warnlichter neben Laserzaun und Membran
    # sahen aus wie stehengebliebene Gegner - raus (die Warnleuchte am Hinterhalt bleibt, sie dreht sich ja)
    out.sort(key=lambda e: e[1])
    assert len(out) <= 80
    return out
