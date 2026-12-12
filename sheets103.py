"""0.103: soleil0815s Blaetter fuer Sperren und Kettenblitz -> Indexbilder (Spielpalette FGPAL).
Membran (membran_riss.jpg), Laserzaun (laserzaun.jpg), Schott (schott.jpg), Kettenblitz (kettenblitz.jpg).
Hohe Sperren werden in 6 Scheiben zu je 16 Zeilen geschnitten: Scheibe 0 = oben, 5 = unten, 1-4 = Mitte (im Spiel
reihum wiederholt, je nach Hoehe der Sperre)."""
import numpy as np
import pixconv
from PIL import Image
from scipy import ndimage
import gemsprites as G

D = "/home/claude/lh/gfxsrc/"
_c = {}


def _img(f):
    if f not in _c:
        _c[f] = np.asarray(Image.open(D + f).convert("RGB")).astype(float)
    return _c[f]


def _mask_mag(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return ~((r > 150) & (b > 150) & (g < 110) & (np.abs(r - b) < 95))


def _cell(f, box, w, h, inset=4, gain=1.0, mask=None, keep_main=False, allowed=None):
    x0, y0, x1, y1 = box
    a = _img(f)[y0 + inset:y1 - inset, x0 + inset:x1 - inset]
    m = _mask_mag(a) if mask is None else mask(a)
    m = ndimage.binary_opening(m, iterations=1)
    if keep_main:
        lab, n = ndimage.label(m)
        if n > 1:
            sz = ndimage.sum(m, lab, range(1, n + 1))
            m = np.isin(lab, [i + 1 for i, v in enumerate(sz) if v > sz.max() * 0.05])
    if (~m).any() and m.any():
        idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
        a = a[idx[0], idx[1]]
    rgb = pixconv.resize(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (w, h)).astype(float)
    rgb = np.clip(rgb * gain, 0, 255)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w, h), Image.BOX)) > 110
    ix = G.to_idx(rgb, allowed or list(range(1, 16))).astype(np.uint8)
    ix[~al] = 0
    return ix


def slices(ix):
    """96 hoch -> 6 Scheiben 16 hoch"""
    return [ix[k * 16:(k + 1) * 16].copy() for k in range(6)]


# ---------------------------------------------------------------- Membran
MEMB_BOX = [(194, 41, 370, 442), (388, 41, 563, 442), (582, 41, 756, 442), (776, 41, 950, 442),
            (966, 41, 1140, 442), (1158, 41, 1332, 442)]


def memb_frames():
    """Bild 0/1: stehende Membran (pulsiert: normal / heller), 2..6: Durchbruch (Blatt 2-6). Je 6 Scheiben 32x16."""
    out = [slices(_cell("membran_riss.jpg", MEMB_BOX[0], 32, 96)),
           slices(_cell("membran_riss.jpg", MEMB_BOX[0], 32, 96, gain=1.25))]
    for k in range(1, 6):
        out.append(slices(_cell("membran_riss.jpg", MEMB_BOX[k], 32, 96)))
    # 0.164l (soleil0815: "unten sieht die Membran komisch aus"): im Blatt laeuft sie unten in Wurzeln ohne Rahmen aus -
    # die unterste Scheibe ist jetzt die gespiegelte oberste (Rahmen bis auf die untere Platte, wie oben)
    for f in out:
        f[5] = f[0][::-1].copy()
    return out


# ---------------------------------------------------------------- Laserzaun
LAS_BOX = [(194, 22, 462, 273), (479, 22, 748, 273), (767, 22, 1036, 273), (1052, 22, 1333, 273)]


def laser_frames():
    """4 Bilder, je 6 Scheiben 32x16 (oben/unten der Sender, dazwischen die Strahlen)."""
    def m(a):                                       # Strahlen sind rosa auf Magenta: nach Helligkeit/Gruen trennen
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        mag = (r > 150) & (b > 150) & (g < 110) & (np.abs(r - b) < 95) & (g < 90)
        return ~mag | (g > 120)
    out = []
    for bx in LAS_BOX:
        ix = _cell("laserzaun.jpg", bx, 32, 96, mask=m, gain=1.1)
        out.append(slices(ix))
    return out


# ---------------------------------------------------------------- Schott (Abkuerzungstuer)
SCH_BOX = [(194, 41, 370, 442), (388, 41, 563, 442), (581, 41, 759, 443), (774, 41, 953, 443),
           (964, 41, 1141, 442), (1156, 41, 1333, 442)]


def door_frames(green=15):
    """6 Bilder 32x48: zu (rot), entriegelt (gruen), Dampf, hebt sich, faehrt ein, offen. Die Lampe wird klar
    gesetzt: zu rot, danach gruen (auf dem Blatt ist Bild 3 rot; das dunkle Rot wurde beim Verkleinern braun).
    green: Farbe der offenen Lampe - in der Hoehle die gruene Leuchtfarbe 8, sonst Tuerkis 15 (die 16 Farben
    des Vordergrunds haben kein festes Gruen)."""
    out = []
    for k, bx in enumerate(SCH_BOX):
        ix = _cell("schott.jpg", bx, 32, 48, inset=3)
        if ix[1:4, 14:18].any():
            ix[1:4, 14:18] = 13 if k == 0 else green
            ix[2, 15] = 6 if k == 0 else 12          # Glanzpunkt
        out.append(ix)
    return out


# ---------------------------------------------------------------- Kettenblitz
def bolt_frames():
    """Blitzstueck 32x16, 4 Bilder (Blatt: dunkler Hintergrund -> nach Helligkeit freistellen)."""
    a = _img("kettenblitz.jpg")
    out = []
    for k in range(4):
        x0 = 222 + k * 240
        c = a[47:166, x0 + 4:x0 + 236]
        lum = c.mean(-1)
        m = (lum > 95) & (c[..., 2] > c[..., 0])
        rgb = pixconv.resize(Image.fromarray(c.astype(np.uint8)), (32, 16)).astype(float)
        al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((32, 16), Image.BOX)) > 60
        ix = G.to_idx(np.clip(rgb * 1.3, 0, 255), list(range(1, 16))).astype(np.uint8)
        ix[~al] = 0
        out.append(ix)
    return out


def hit_frames():
    """Einschlag 32x24, 3 Bilder: Blatt-Bild 1, 3, 1 (verblassend). 2 und 4 zeigen einen fremden Roboter."""
    b1 = (224, 284, 441, 519); b3 = (717, 272, 927, 519)
    f1 = _cell("kettenblitz.jpg", b1, 32, 24, inset=0, keep_main=False)
    f3 = _cell("kettenblitz.jpg", b3, 32, 24, inset=0, keep_main=False)
    f4 = f1.copy()
    f4[(f4 > 0) & ((np.arange(24)[:, None] + np.arange(32)[None]) % 2 == 0)] = 0      # ausduennen: verblasst
    return [f3, f1, f4]


# ---------------------------------------------------------------- Fetzen und Dampf
SHRED_BOX = [(411, 571, 541, 706), (599, 571, 729, 706), (790, 571, 920, 706), (981, 571, 1111, 706)]
STEAM_BOX = [(228, 586, 327, 691), (426, 586, 528, 691), (616, 586, 711, 683), (815, 586, 904, 675)]


def shred_frames():
    return [_cell("membran_riss.jpg", b, 16, 16, inset=4, keep_main=True) for b in SHRED_BOX]


def steam_frames():
    return [_cell("schott.jpg", b, 32, 24, inset=2) for b in STEAM_BOX]


def glow(ix):
    """Membran leuchtet in der Levelfarbe: Tuerkis (15) -> 8 (je Level eigene, pulsierende Leuchtfarbe)"""
    ix = ix.copy(); ix[ix == 15] = 8
    return ix


# ---------------------------------------------------------------- 0.111 Stromkasten mit Kabel ins Wasser
def cable_frames():
    """0.111 (soleil0815: "die Draehte sind nirgendwo angeschlossen"): Verteilerkasten auf dem Boden links neben dem
    Becken, ein dickes Kabel fuehrt im Bogen ueber den Rand ins Wasser, am Ende sprueht es Funken. 3 Bilder 48x40
    (Kasten links 16 breit, Boden bei Zeile 32; Wasser ab Spalte 16). Licht von oben links, dunkler Rand wie alles.
    Bild 0 Warnlampe an, Bild 1 aus; die Funken wechseln. 0.112: Bild 2 = zerschossen (Lampe aus, verrusst,
    Deckel verbeult, keine Funken - der Strom ist weg)."""
    from PIL import ImageDraw
    S = 4
    out = []
    for f in range(3):
        dead = f == 2                     # 0.112: Bild 2 = zerschossen (statt zweitem Lampe-an-Bild - RB ist voll)
        im = Image.new("RGBA", (48 * S, 40 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        # Kabel (zuerst, damit der Kasten davor liegt): Bogen vom Kasten nach rechts oben und ins Wasser
        pts = []
        for k in range(41):
            t = k / 40
            x = (13 + 22 * t) * S
            y = (17 - 12 * np.sin(np.pi * t * 0.82) + 20 * t * t) * S
            pts.append((x, y))
        d.line(pts, fill=(18, 20, 28, 255), width=int(3.4 * S), joint="curve")
        d.line([(x - S * 0.4, y - S * 0.9) for x, y in pts[:30]], fill=(70, 84, 104, 255), width=S)
        ex, ey = pts[-1]
        d.line([(ex - S, ey - S), (ex + 2 * S, ey + 2 * S)], fill=(232, 170, 86, 255), width=S)   # blanker Kupferdraht
        # Funken am Ende (wechseln je Bild) - ohne Strom keine
        rng = np.random.default_rng(7 + f)
        for _ in range(0 if dead else 6):
            a = rng.uniform(0, 2 * np.pi); r = rng.uniform(2, 6)
            sx, sy = ex + np.cos(a) * r * S, ey - abs(np.sin(a)) * r * S
            d.line([(ex, ey), (sx, sy)], fill=(226, 232, 240, 255) if _ % 2 else (40, 210, 220, 255), width=S)
        if not dead:
            d.ellipse((ex - 2 * S, ey - 2 * S, ex + 2 * S, ey + 2 * S), fill=(255, 250, 230, 255))
        # Kasten 14 x 22 auf dem Boden (Unterkante Zeile 32)
        d.rectangle((1 * S, 10 * S, 15 * S - 1, 32 * S - 1), fill=(10, 12, 18, 255))
        d.rectangle((2 * S, 11 * S, 14 * S - 1, 31 * S - 1), fill=(62, 74, 96, 255))
        d.rectangle((2 * S, 11 * S, 14 * S - 1, 13 * S - 1), fill=(120, 136, 160, 255))           # Licht oben
        d.rectangle((2 * S, 11 * S, 3 * S - 1, 31 * S - 1), fill=(100, 114, 138, 255))            # Licht links
        d.polygon([(8 * S, 16 * S), (12 * S, 23 * S), (4 * S, 23 * S)], fill=(255, 170, 40, 255))  # Warndreieck
        d.line([(8.4 * S, 17.5 * S), (7.4 * S, 20 * S), (8.8 * S, 20 * S), (7.6 * S, 22.4 * S)], fill=(12, 12, 16, 255), width=S)
        d.rectangle((4 * S, 26 * S, 12 * S - 1, 27 * S - 1), fill=(30, 36, 50, 255))               # Lueftungsschlitze
        d.rectangle((4 * S, 28 * S, 12 * S - 1, 29 * S - 1), fill=(30, 36, 50, 255))
        lamp = (230, 50, 90, 255) if f == 0 else (78, 40, 30, 255)
        d.rectangle((6 * S, 7 * S, 10 * S - 1, 10 * S - 1), fill=lamp)                            # Warnlampe oben
        if dead:                                                                                  # verrusst, Riss
            d.ellipse((3 * S, 13 * S, 13 * S, 25 * S), fill=(34, 38, 50, 255))                       # Russfleck
            d.polygon([(8 * S, 16 * S), (12 * S, 23 * S), (4 * S, 23 * S)], fill=(120, 80, 40, 255))  # Dreieck verbrannt
            d.line([(5 * S, 11 * S), (8 * S, 17 * S), (6 * S, 21 * S), (10 * S, 28 * S)], fill=(8, 8, 12, 255), width=S)
        a = pixconv.resize(im, (48, 40)).astype(float)
        al = a[..., 3] > 120
        ix = G.to_idx(a[..., :3], list(range(1, 16))).astype(np.uint8); ix[~al] = 0
        ring = ndimage.binary_dilation(ix > 0) & ~(ix > 0)
        ring[32:, :16] = False                                                                    # nicht unter den Boden
        ix[ring] = 1
        out.append(ix)
    return out


# ---------------------------------------------------------------- Abschnitt fuer musbufB+8192 (nur Lauf-Level)
RB_OFS = 8192


def rb_blob(bob_bytes, use=None, nb=None, pal=None):
    """Membran (7 Bilder x 6 Scheiben), Fetzen, Laserzaun (4 x 6), Schott (6), Dampf (4).
    Rueckgabe (bytes, {Konstante: Wert}); je Bob Daten, dann Maske. use: Menge der Sperren-Arten des Levels
    ("memb", "laser", "door") - der Rest wird Nullen (packt sich weg, Diskette 1 ist knapp)."""
    data = bytearray(); cst = {}
    need = {"MEMB": "memb", "SHRED": "memb", "LASZ": "laser", "SCHOTT": "door", "STEAM": "door", "CABLE": "cable",
            "CRACK": "mech", "UPDR": "mech", "CRHEAD": "mech", "CRROD": "mech", "SHUTB": "mech", "SHUTS": "mech"}

    def put(tag, lst, w, h):
        cst[f"RB_{tag}"] = len(data)
        for ix in lst:
            d, mm, ww = bob_bytes(ix, ix > 0, w, h)
            if use is not None and need[tag] not in use:
                d, mm = bytes(len(d)), bytes(len(mm))
            data.extend(d); data.extend(mm)
        cst[f"RB_{tag}_STEP"] = len(d) + len(mm)
        cst[f"RB_{tag}_MOFS"] = len(d)
        cst[f"RB_{tag}_WW"] = ww; cst[f"RB_{tag}_H"] = h
    import enem131 as _e1
    th1 = {11: "core", 12: "core"}.get(nb)           # 0.132: 7-1 Reaktor mit den Maschinengegnern des Kerns          # 0.131: letzte Abschnitte - Energiebarriere statt Membran
    if th1:
        put("MEMB", [s for f in _e1.barrier_frames(pal) for s in f], 32, 16)
    else:
        put("MEMB", [glow(s) for f in memb_frames() for s in f], 32, 16)
    put("SHRED", _e1.barrier_shreds(pal) if th1 else [glow(s) for s in shred_frames()], 16, 16)   # 0.132: Barriere: Scherben
    put("LASZ", [s for f in laser_frames() for s in f], 32, 16)
    put("SCHOTT", door_frames(8 if nb == 1 else 15), 32, 48)
    put("STEAM", steam_frames(), 32, 24)
    put("CABLE", cable_frames(), 48, 40)
    # 0.104: Gegner der Giesserei / des Labors (enem104.py) - Kriecher und Waechter links + gespiegelt, Drohne 4 Bilder
    import enem104 as _e
    th = {3: "foundry", 4: "lab"}.get(nb)
    def en(kind, mir):
        h_ = {"crawl": 24, "troop": _e.TH, "drone": 24}[kind]; w_ = _e.TW if kind == "troop" else 32
        n_ = {"crawl": 5, "troop": 6, "drone": 4}[kind]
        if th1:                                     # 0.131: Steinwaechter/Fledermaus (Spire), Krabbler/Irrlicht (Core)
            # 0.149 (soleil0815: "7-1: Steinwaechter klein/gross + Krabbler, 7-2: Krabbler + Funkenirrlicht + Fledermaeuse,
            # nur Gegner aus den Blaettern dieser Abschnitte"): 7-1 Kriecher = kleiner Steinwaechter, Waechter = grosser
            # Steinwaechter (symmetrisch: 6 Bilder ohne Spiegel, nur das Feuerbild gespiegelt), dahinter im Waechter-Platz
            # der Krabbler (10 Bilder, zweiter Kriecher). 7-2: Waechter-Platz = Fledermaus (zweiter Flieger, 4 Bilder).
            if nb == 11 and kind == "crawl":
                fr = _e1.crawl("spire", pal)
            elif nb == 11 and kind == "troop":
                big_ = _e1.troop("spire", pal)
                return list(big_) + [big_[5][:, ::-1].copy()] + [np.zeros((h_, w_), np.uint8)] * 5
            elif nb == 12 and kind == "troop":
                return [np.zeros((h_, w_), np.uint8)] * 12
            else:
                fr = {"crawl": _e1.crawl, "troop": _e1.troop, "drone": _e1.drone}[kind](th1, pal)
        elif th is None:
            fr = [np.zeros((h_, w_), np.uint8)] * n_
        elif kind == "troop":                       # 0.106: 4 Laufen, Ausholen/Arm hoch, Schlag/Schuss (48 x 36)
            fr = _e.troop_frames(th, pal)
        elif kind == "crawl":                       # 0.106: 4 Laufen + Warnbild (Aufgluehen / Ducken)
            fr = list(_e.frames(th, kind, pal)) + [_e.crawl_pose(th, pal)]
        else:
            fr = _e.frames(th, kind, pal)
        return fr + [f[:, ::-1].copy() for f in fr] if mir else fr
    need["ECRAWL"] = need["ETROOP"] = need["EDRONE"] = "enemy"
    put("ECRAWL", en("crawl", True), 32, 24)
    put("ETROOP", en("troop", True), _e.TW, _e.TH)
    put("EDRONE", en("drone", False), 32, 24)
    if nb in (11, 12):                              # 0.149: zweite Gegnergrafik im Waechter-Platz (s. o.)
        sec_ = [f for f in _e1.crawl("core", pal)] if nb == 11 else _e1.drone("spire", pal)
        if nb == 11:
            sec_ = sec_ + [f[:, ::-1].copy() for f in sec_]
        o2_ = cst["RB_ETROOP"] + 7 * cst["RB_ETROOP_STEP"]     # gleiche Stelle in beiden (eine Konstante fuer alle)
        for i_, ix in enumerate(sec_):
            d, mm, ww = bob_bytes(ix, ix > 0, 32, 24)
            st_ = cst["RB_ECRAWL_STEP"]
            assert len(d) + len(mm) == st_ and ww == cst["RB_ECRAWL_WW"], (len(d) + len(mm), st_)
            assert o2_ + (i_ + 1) * st_ <= cst["RB_EDRONE"], "zweite Gegnergrafik passt nicht in den Waechter-Platz"
            data[o2_ + i_ * st_:o2_ + (i_ + 1) * st_] = d + mm
    cst["RB_EALT"] = cst["RB_ETROOP"] + 7 * cst["RB_ETROOP_STEP"]   # Kriecher 2 (7-1) bzw. Fledermaus (7-2)
    # 0.131: Mechaniken der letzten Abschnitte (mv.s Sperrenarten 8-11). Kein Platz mehr hinter dem Block (Musikpuffer B
    # ist voll) - sie liegen im Bereich des Laserzauns, den es in diesen Abschnitten nicht gibt (Laser dort verboten).
    z_ = lambda w, h, n=1: [np.zeros((h, w), np.uint8)] * n
    cr_ = _e1.crusher(pal) if th1 else z_(32, 32, 2) + z_(32, 16)
    mech_ = [("CRACK", [_e1.crack(pal)] if th1 else z_(48, 16), 48, 16),
             ("UPDR", _e1.debris(pal) if th1 else z_(16, 16, 4), 16, 16),      # 0.132: mitgerissene Teilchen
             ("FAN", _e1.fan(pal) if th1 else z_(48, 24, 4), 48, 24),           # 0.132: Bodengeblaese
             ("AIR", _e1.air(pal) if th1 else z_(32, 32, 4), 32, 32),           # 0.132: Luftsaeule
             ("CRHEAD", cr_[:2], 32, 32), ("CRROD", cr_[2:], 32, 16),
             ("SHUTB", _e1.blast_door(pal, 64) if th1 else z_(32, 64, 5), 32, 64),   # 0.132: Panzertor (5 Bilder)
             ("SHUTS", _e1.blast_door(pal, 32) if th1 else z_(32, 32, 5), 32, 32)]
    mb_ = bytearray(); o_ = cst["RB_LASZ"]
    for tag, lst, w, h in mech_:
        cst[f"RB_{tag}"] = o_ + len(mb_)
        for ix in lst:
            d, mm, ww = bob_bytes(ix, ix > 0, w, h)
            mb_.extend(d); mb_.extend(mm)
        cst[f"RB_{tag}_STEP"] = len(d) + len(mm); cst[f"RB_{tag}_MOFS"] = len(d)
        cst[f"RB_{tag}_WW"] = ww; cst[f"RB_{tag}_H"] = h
    # 0.132: Laserzaun, Schott-Tuer, Dampf und Kabel liegen hintereinander - in Turm/Kern gibt es keins davon
    lsz_ = cst["RB_CABLE"] + 3 * cst["RB_CABLE_STEP"] - cst["RB_LASZ"]
    assert len(mb_) <= lsz_, (len(mb_), lsz_)
    if th1:
        assert use is None or not ({"laser", "door", "cable"} & set(use)), "0.131: kein Laserzaun/Schott/Kabel im Turm/Kern (Platz der Mechaniken)"
        data[o_:o_ + len(mb_)] = mb_
    while len(data) % 8:
        data += b"\0"
    cst["RB_SIZE"] = len(data)
    assert RB_OFS + len(data) <= 4 * 32768, len(data)
    return bytes(data), cst
