"""The Lost Hero - Vordergrund-Kacheln, Fassung 2 (0.7): feste Palette, mehr Material und Deko.

Logik-Kacheln:
  0 leer   1 Fels   2 Einweg-Plattform   3 Kristallwand (zerstoerbar)   4 Technik-Paneel
  5 Hoehlenfels   6 Stacheln (Schaden)   7 Saeule   8 Gras   9 Kristall-Deko
  10 Schild rechts   11 Schild runter   12 Schild hoch   13 Stalaktit   14 Lampe
  15 Rohr   16 Traeger   17 Bonuskiste (zerstoerbar, gibt Extra)
"""
import numpy as np
from tiles import BAY, ramp, pfbm, worley_periodic, LV, RV
from sprites2 import FGPAL

(EMPTY, ROCK, PLAT, BREAK, METAL, CAVE, SPIKE, PILLAR, GRASS, CRYS, SIGN_R, SIGN_D, SIGN_U,
 STAL, LAMP, PIPE, GIRDER, CRATE, PCRYS, PHEART, P1UP, PWEAP, PSAT, HIDDEN, FAKE) = range(25)
BPIPE = 25            # 0.98b: Brennerrohr der Giesserei - feste Wand (soleil0815s Gemini-Rohr)
ACID = 27             # 0.102: steigende Saeure/Flut (Abschnitte 1-2, 2-2, 3-2) - Oberflaeche, gefaehrlich, nicht fest
ACIDB = 28            # 0.102: Fluessigkeit darunter (Merker Bit 7: die Flut findet so ihre Kachel)
CRUMB = 29            # 0.131: broeckelnde Plattform (7-1 The Spire, mv.s Sperrenart 8)
MGAP = 26             # 0.99 (soleil0815: "Barrieren durchsichtig, kein schwarzer Balken"): fest, aber unsichtbar -
                      # die Membran selbst ist ein Bob, dahinter soll der Hintergrund zu sehen sein
NCODES = 26
# 0.86: HIDDEN = Geheimwand (sieht aus wie Fels, laesst sich zerschiessen), FAKE = Scheinfels (begehbar, verdeckt
# den geheimen Raum, verschwindet, sobald der Held hineingeht)
SOLIDS = (ROCK, BREAK, METAL, CAVE, HIDDEN, FAKE)
F_SOLID, F_ONEWAY, F_BREAK, F_HURT, F_BONUS, F_PICK = 1, 2, 4, 8, 16, 32
F_CRACK = 64            # 0.100: rissige Geheimwand - braucht 4 Treffer und broeckelt

PAL = np.array(FGPAL, float) / 255


def M(*ids):
    return np.array([PAL[i - 1] for i in ids])


ROCKR = M(1, 2, 3, 3, 4, 5, 6)
MOSS = M(1, 7, 7, 8, 8, 6)
CAVER = M(1, 1, 9, 9, 10, 10, 11)


def rock_texture(seed, mat, S=64, n=14, bright=1.0, veins=None):
    d1, d2, vec = worley_periodic(S, n, seed)
    e = np.clip(d1 / ((d1 + d2) / 2 + 1e-6), 0, 0.999)
    vl = np.hypot(vec[..., 0], vec[..., 1]) + 1e-6
    nx = vec[..., 0] / vl * e; ny = vec[..., 1] / vl * e; nz = np.sqrt(1 - e * e)
    diff = np.clip(nx * LV[0] + ny * LV[1] + nz * LV[2], 0, 1)
    nn = pfbm(S, S, S // 8, S // 8, seed + 9, 3)
    yy, xx = np.mgrid[0:S, 0:S]
    b = BAY[yy % 4, xx % 4]
    t = np.clip((0.0 + diff * 0.92 + (nn - 0.5) * 0.42) * bright, 0, 1)
    c = ramp(mat, t, b)
    crack = (d2 - d1) < 1.3
    c[crack] = mat[0]
    if veins is not None:
        c[crack & (nn > 0.5)] = veins
    return c


B16 = BAY[np.mgrid[0:16, 0:16][0] % 4, np.mgrid[0:16, 0:16][1] % 4]


def dith(a, lo, hi, tfun, y0=0, y1=16, x0=0, x1=16):
    """Flaeche mit gerastertem Verlauf zwischen zwei Farbindizes fuellen (tfun(y, x) = Anteil 'hi')"""
    for y in range(y0, y1):
        for x in range(x0, x1):
            a[y, x] = hi if tfun(y, x) > B16[y, x] else lo


def from_idx(a):
    """Indexbild (0 = durchsichtig) -> rgb, Maske"""
    a = np.array(a)
    mk = a > 0
    c = np.zeros(a.shape + (3,))
    c[mk] = PAL[a[mk] - 1]
    return c, mk


def grime(c, mk, seed, amount=1.0):
    """Gebrauchsspuren wie in den Vorlagen: Schmutzflecken, Koernung, Risse mit Lichtkante, Rostschlieren.
    Arbeitet in RGB; die spaetere Abbildung auf die feste Palette rastet auf die dunkleren Rampenstufen ein."""
    rng = np.random.default_rng(seed)
    c = c.copy()
    h, w = mk.shape
    # Flecken: grobes Rauschen, hochskaliert
    low = rng.uniform(0, 1, (5, 5))
    low = np.kron(low, np.ones((4, 4)))[:h, :w]
    stain = (low > 0.62)
    c[stain] *= np.array([0.80, 0.70, 0.62]) ** amount
    # Koernung: einzelne dunkle und wenige helle Koerner
    r = rng.uniform(0, 1, (h, w))
    c[r < 0.10 * amount] *= 0.55
    c[(r > 1 - 0.035 * amount)] = np.minimum(1, c[(r > 1 - 0.035 * amount)] * 1.25)
    # Risse: kurze Zufallswege, dunkel mit heller Kante darunter
    for _ in range(int(rng.integers(0, 3) * amount + 0.5)):
        x, y = int(rng.integers(2, w - 2)), int(rng.integers(2, h - 2))
        for _ in range(int(rng.integers(4, 10))):
            if 0 <= x < w and 0 <= y < h and mk[y, x]:
                c[y, x] *= 0.3
                if y + 1 < h and mk[y + 1, x]:
                    c[y + 1, x] = np.minimum(1, c[y + 1, x] * 1.18)
            x += int(rng.integers(-1, 2)); y += int(rng.choice([-1, 0, 1, 1]))
    # Rostschlieren: senkrechte Laeufe von oben
    if rng.uniform() < 0.35 * amount:
        x = int(rng.integers(1, w - 1))
        for y in range(int(rng.integers(3, h))):
            c[y, x] *= np.array([0.85, 0.62, 0.45])
    c[~mk] = 0
    return np.clip(c, 0, 1)


THEME = "bio"          # wird von gen.py je Level gesetzt: bio, foundry
GEMWORLD = False       # 0.69: Fels aus soleil0815s Gemini-Blaettern (GW.py)
GW = None              # 0.83: Grafikmodul des Levels (gemworld = Hoehle, gemfoundry = Giesserei)
CRACKTECH = False      # 0.149: 7-x - rissige Technikwand deutlich sichtbar (soleil0815: "dicker und erkennbar")
# Riss ueber die ganze Wand (Pixel relativ zur linken oberen Ecke der Wand, 2 x 4 Kacheln = 32 x 64)
_TCRACK = [(5, 0), (11, 9), (7, 17), (16, 26), (12, 33), (21, 42), (15, 50), (19, 58), (14, 63)]
_TBRANCH = [((11, 9), (24, 14)), ((16, 26), (28, 24)), ((21, 42), (30, 46)), ((12, 33), (3, 38))]
BOULDER = False        # 0.68: runde Felsbrocken statt Platten (Level 1, Turrican-3-Art)
CAVEBIO = False        # 0.60: Hoehlenfels als organisches Gewebe, auch in den Stilen ruin/foundry


def build_fg(m):
    TH, TW = m.shape
    import mock, mock2

    def mtex(N, n, seed, ramp, k=1.0, bev=10.0, hmax=8.0):
        tone, gap = mock.rock_tex(N, n, seed, bev, hmax)
        ix = mock.ramp_idx(tone * k, ramp, dith=0.9)
        ix[gap] = ramp[1]
        return PAL[ix - 1]
    import world
    # Stil der Zielbilder: genietete Rostplatten (Wand), bio-mechanische Masse (Hoehle)
    texI = world.panel_tex(1); deepI = world.panel_tex(1, True)
    cavI = world.organic_tex(4); cavdI = world.organic_tex(4, dark=True)
    R6, S5 = (1, 2, 3, 4, 5, 6), (1, 9, 10, 11, 12)          # 0.64: detailreiche Platten (Verlauf, Fase, Nieten, Rost)
    if THEME == "foundry":
        texI = world.plate_tex2(S5, 11, S=32, rust=(2, 3)); deepI = world.plate_tex2(S5, 11, S=32, dark=True, rust=(2, 3))
        cavI = world.plate_tex2(R6, 12, S=32, rust=(2, 1)); cavdI = world.plate_tex2(R6, 12, S=32, dark=True, rust=(2, 1))
    if THEME == "asteroid":                # 0.124: soleil0815s Erzfels (orebelt.py) - Fuellung 64 x 64, Kanten aus seinem Band
        import orebelt
        _p5 = orebelt.pal5()
        texI = deepI = cavI = cavdI = orebelt.fill(_p5)
        ORE_RIM = (orebelt.rim(_p5, True), orebelt.rim(_p5, False))
        ORE_MET = orebelt.metal(_p5)
    if THEME == "ruin":                    # 0.52 Hoehle: Quader aus Rost-Stein oben, dunkle Stahlplatten in der Tiefe
        texI = world.plate_tex2(R6, 5, S=32, ph=16, rust=(2, 1)); deepI = world.plate_tex2(R6, 5, S=32, dark=True, ph=16, rust=(2, 1))
        cavI = world.plate_tex2(S5, 8, S=32, rust=(2, 3)); cavdI = world.plate_tex2(S5, 8, S=32, dark=True, rust=(2, 3))
    if BOULDER:                            # 0.68: Hoehle aus runden Steinen - braun oben, grauer Fels in der Tiefe
        texI = world.boulder_tex(R6, 61); deepI = world.boulder_tex(R6, 61, dark=True)
        cavI = world.boulder_tex(S5, 62); cavdI = world.boulder_tex(S5, 62, dark=True)
    if CAVEBIO:                            # 0.60: NEXUS-Gewebe ueberwuchert die Fabrik (Sky Raid)
        cavI = world.organic_tex(4); cavdI = world.organic_tex(4, dark=True)

    def from_i(ix):
        mk_ = ix > 0
        c_ = np.zeros(ix.shape + (3,)); c_[mk_] = PAL[ix[mk_] - 1]
        return c_, mk_
    crys = rock_texture(7, M(9, 9, 10, 15, 15, 12, 12), veins=PAL[11])
    tiles = [(np.zeros((16, 16, 3)), np.zeros((16, 16), bool))]
    flags = [0]
    key2idx = {}
    tmap = np.zeros((TH, TW), np.int32)
    b16 = BAY[np.mgrid[0:16, 0:16][0] % 4, np.mgrid[0:16, 0:16][1] % 4]

    def add(key, maker, fl):
        if key not in key2idx:
            c, mk = maker()
            if not fl & F_PICK and THEME not in ("foundry", "ruin", "asteroid"):       # Zielstil: saubere, klare Flaechen
                c = grime(c, mk, hash(key) & 0xffffffff, 0.6 if fl & F_BONUS else 1.0)
            key2idx[key] = len(tiles); tiles.append((c, mk)); flags.append(fl)
        return key2idx[key]
    global LASTKEYS
    LASTKEYS = key2idx

    def at(x, y):
        if x < 0 or x >= TW or y < 0 or y >= TH:
            return ROCK
        return m[y, x]

    def H(tx, ty, k=0):
        return (tx * 73856093 ^ ty * 19349663 ^ k * 83492791) & 0xffff

    if GEMWORLD and getattr(GW, "__name__", "") == "gemsky":   # 0.115: Sperre in 3 Stufen - feste Kachelnummern 1..12
        for st_ in range(3):                                     # (game.s: Treffer -> Nummer + 4, Stufe 2 bricht)
            for py_ in (0, 16):
                for px_ in (0, 16):
                    k_, ix_ = GW.barrier(st_, px_, py_)
                    add(k_, lambda ix_=ix_: from_idx(ix_), F_SOLID | F_BREAK)
        assert key2idx[("sbar", 0, 0, 0)] == 1 and key2idx[("sbar", 2, 16, 16)] == 12
    for ty in range(TH):
        for tx in range(TW):
            v = m[ty, tx]
            if v == EMPTY:
                if GEMWORLD:                        # Felshoecker ueber Oberkanten / unter Decken
                    import gemworld
                    r_ = GW.overhang_tile(at, tx, ty, SOLIDS)
                    if r_:
                        k_, ix_ = r_
                        tmap[ty, tx] = add(k_, lambda ix_=ix_: from_idx(ix_), 0)
                continue
            if v == MGAP:
                tmap[ty, tx] = add(("mgap",), lambda: from_idx(np.zeros((16, 16), np.uint8)), F_SOLID)
                continue
            if v == CRUMB:                          # 0.131: broeckelnde Plattform (Spire) - einseitig wie PLAT
                l_ = at(tx - 1, ty) != CRUMB; r_ = at(tx + 1, ty) != CRUMB
                part_ = 0 if l_ else (2 if r_ else 1)
                tmap[ty, tx] = add(("crumb", part_), lambda p_=part_: from_idx(GW.crumble_tiles()[0][p_]), F_ONEWAY)
                continue
            if v in (ACID, ACIDB):                  # 0.102: soleil0815s Saeure-/Wasser-Blatt, in den Leuchtfarben des
                surf_ = v == ACID                    # Levels (7 dunkel, 8 hell, 12 Glanz): Hoehle gruen, Labor blau,
                pt_ = tx & 1 if FLUIDSHEET in FLUIDNEW else 0      # 0.135: neue Blaetter 32 breit (zwei Kacheln)
                tmap[ty, tx] = add(("fluid", surf_, pt_), lambda s_=surf_, p_=pt_: from_idx(fluid_tile(s_, p_)), F_HURT | 128)   # 0.112: Bit 7 = Fluessigkeit (Oberflaeche und Koerper; Becken ohne Strom sicher)
                continue
            if v == BPIPE:
                kind_ = 0 if at(tx, ty - 1) != BPIPE else (2 if ty % 3 == 0 else 1)
                tmap[ty, tx] = add(("bpipe", kind_), lambda k_=kind_: from_idx(GW.g_bpipe(k_)), F_SOLID)
                continue
            if GEMWORLD and v in (PLAT, PILLAR, STAL, CRYS, GRASS):
                import gemworld
                if v == PLAT:
                    k_, ix_ = GW.plat_tile(tx, at(tx - 1, ty) != PLAT, at(tx + 1, ty) != PLAT); f_ = F_ONEWAY
                elif v == PILLAR:
                    k_, ix_ = GW.pillar_tile(ty, at(tx, ty - 1) != PILLAR, at(tx, ty + 1) != PILLAR); f_ = 0
                elif v == STAL:
                    k_, ix_ = GW.stal_tile(H(tx, ty, 6) % 3); f_ = 0
                elif v == CRYS:
                    k_, ix_ = GW.crys_tile(H(tx, ty, 4) % 3); f_ = 0
                else:
                    k_, ix_ = GW.grass_tile(H(tx, ty, 3) % 3); f_ = 0
                if v != PLAT:
                    k_, ix_ = GW.deco_on_ground(ix_, at, tx, ty, SOLIDS, k_)
                tmap[ty, tx] = add(k_, lambda ix_=ix_: from_idx(ix_), f_)
                continue
            if GEMWORLD and v in (PIPE, GIRDER, BREAK, CRATE, SPIKE, LAMP, SIGN_R, SIGN_D, SIGN_U):   # 0.69b
                import gemworld
                f_ = 0
                if v == PIPE:
                    k_, ix_ = GW.g_pipe(tx % 4 == 0)
                elif v == GIRDER:
                    k_, ix_ = GW.g_girder(ty % 2)
                elif v == BREAK:
                    k_, ix_ = GW.g_cwall((tx % 2) * 16, (ty % 2) * 16); f_ = F_SOLID | F_BREAK
                elif v == CRATE:
                    k_, ix_ = GW.g_crate(); f_ = F_SOLID | F_BREAK | F_BONUS
                elif v == SPIKE:
                    k_, ix_ = GW.spike_tile(tx)       # 0.104: Becken bis an den Rand voll (keine Schraegen)
                    f_ = F_HURT
                elif v == LAMP:
                    k_, ix_ = GW.g_lamp()
                else:
                    k_, ix_ = GW.g_sign({SIGN_R: "r", SIGN_D: "d", SIGN_U: "u"}[v])
                if v in (LAMP, SIGN_R, SIGN_D, SIGN_U):
                    k_, ix_ = GW.deco_on_ground(ix_, at, tx, ty, SOLIDS, k_)
                tmap[ty, tx] = add(k_, lambda ix_=ix_: from_idx(ix_), f_)
                continue
            if GEMWORLD and v == METAL:                # 0.69: genietete Stahlplatten (Bunker, Boss-Arena)
                import gemworld
                k_, ix_ = GW.metal_tile(at, tx, ty, SOLIDS)
                tmap[ty, tx] = add(k_, lambda ix_=ix_: from_idx(ix_), F_SOLID)
                continue
            if GEMWORLD and v in (HIDDEN, FAKE):       # 0.86: Geheimwand / Scheinfels im Material der Umgebung
                import gemworld
                cnt_ = {ROCK: 0, CAVE: 0, METAL: 0}
                for dy_ in range(-4, 5):
                    for dx_ in range(-4, 5):
                        w_ = at(tx + dx_, ty + dy_)
                        if w_ in cnt_:
                            cnt_[w_] += 1
                mat_ = max(cnt_, key=cnt_.get)
                if mat_ == METAL:
                    k_, ix_ = GW.metal_tile(at, tx, ty, SOLIDS)
                else:
                    k_, ix_, mk_ = GW.rock_tile(at, tx, ty, mat_, SOLIDS)
                ix_ = np.array(ix_).copy()
                if v == HIDDEN and CRACKTECH:            # 0.149: 7-x - durchgehender Riss mit hellem Rand
                    rgb_ = from_idx(ix_)[0].sum(-1)
                    dark_ = ix_[np.unravel_index(np.argmin(rgb_ + (ix_ == 0) * 9999), ix_.shape)]
                    lite_ = ix_[np.unravel_index(np.argmax(rgb_ * (ix_ != 0)), ix_.shape)]
                    x0_, y0_ = tx, ty
                    while at(x0_ - 1, ty) == HIDDEN:
                        x0_ -= 1
                    while at(tx, y0_ - 1) == HIDDEN:
                        y0_ -= 1
                    ox_, oy_ = (tx - x0_) * 16, (ty - y0_) * 16
                    w_, h_ = 0, 0                        # Groesse der Wand (Kacheln)
                    while at(x0_ + w_, y0_) == HIDDEN:
                        w_ += 1
                    while at(x0_, y0_ + h_) == HIDDEN:
                        h_ += 1
                    W_, H_ = w_ * 16, h_ * 16
                    for yy_ in range(16):                # Rahmen: dunkle Fuge aussen, heller Grat innen
                        for xx_ in range(16):
                            gx_, gy_ = xx_ + ox_, yy_ + oy_
                            if gx_ in (0, W_ - 1) or gy_ in (0, H_ - 1):
                                ix_[yy_, xx_] = dark_
                            elif gx_ in (1,) or gy_ in (1,):
                                ix_[yy_, xx_] = lite_
                    segs_ = list(zip(_TCRACK, _TCRACK[1:])) + _TBRANCH
                    for (a_, b_) in segs_:
                        n_ = max(abs(b_[0] - a_[0]), abs(b_[1] - a_[1])) + 1
                        for i_ in range(n_):
                            px_ = round(a_[0] + (b_[0] - a_[0]) * i_ / max(1, n_ - 1)) - ox_
                            py_ = round(a_[1] + (b_[1] - a_[1]) * i_ / max(1, n_ - 1)) - oy_
                            main_ = (a_, b_) in zip(_TCRACK, _TCRACK[1:])
                            for dx_ in ((-1, 0, 1) if main_ else (0, 1)):
                                if 0 <= px_ + dx_ < 16 and 0 <= py_ < 16:
                                    ix_[py_, px_ + dx_] = dark_
                            e_ = 2 if main_ else 2
                            if 0 <= px_ + e_ < 16 and 0 <= py_ < 16:
                                ix_[py_, px_ + e_] = lite_
                    tmap[ty, tx] = add(("hidt", tx - x0_, ty - y0_, k_), lambda ix_=ix_: from_idx(ix_), F_SOLID | F_BREAK | F_CRACK)
                elif v == HIDDEN:                        # feiner Riss als Hinweis
                    rgb_ = from_idx(ix_)[0].sum(-1)
                    dark_ = ix_[np.unravel_index(np.argmin(rgb_ + (ix_ == 0) * 9999), ix_.shape)]
                    for (yy_, xx_) in ((4, 6), (5, 6), (6, 7), (7, 7), (8, 8), (9, 8), (10, 9), (11, 9)):
                        if ix_[yy_, xx_]:
                            ix_[yy_, xx_] = dark_
                    tmap[ty, tx] = add(("hid", k_), lambda ix_=ix_: from_idx(ix_), F_SOLID | F_BREAK | F_CRACK)
                else:                                    # 0.100: Scheinfels = gewoehnlicher Fels (fest, gleiche Kachel);
                    tmap[ty, tx] = add(k_, lambda ix_=ix_: from_idx(ix_), F_SOLID)   # der Raum oeffnet sich am Eingang
                continue
            if GEMWORLD and v in (ROCK, CAVE):
                import gemworld
                k_, ix_, mk_ = GW.rock_tile(at, tx, ty, v, SOLIDS)
                tmap[ty, tx] = add(k_, lambda ix_=ix_: from_idx(ix_), F_SOLID)
                continue
            sol = lambda dx, dy: at(tx + dx, ty + dy) in SOLIDS
            exp = (0 if sol(0, -1) else 1) | (0 if sol(0, 1) else 2) | (0 if sol(-1, 0) else 4) | (0 if sol(1, 0) else 8)
            inner = exp == 0 and all(sol(dx, dy) for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2))

            if v in (ROCK, CAVE):
                if v == ROCK:
                    px, py = (tx % 4) * 16, (ty % 4) * 16
                    base = deepI if inner else texI
                else:
                    px, py = (tx % 4) * 16, ((ty // 2 + tx // 4) % 2) * 16 + (ty % 2) * 16 * 0
                    py = ((ty + (tx // 4)) % 2) * 16
                    if THEME in ("foundry", "ruin", "asteroid") and not CAVEBIO:
                        py = (ty % 4) * 16
                    base = cavdI if inner else cavI
                if THEME in ("foundry", "ruin") and not (CAVEBIO and v == CAVE):     # 0.64: Periode 32 (detailreiche Platten)
                    px, py = (tx % 2) * 16, (ty % 2) * 16
                if THEME == "asteroid":
                    px, py = (tx % 4) * 16, (ty % 4) * 16
                    base = texI

                def mk(px=px, py=py, exp=exp, base=base, v=v, tx=tx):
                    ia = base[py:py + 16, px:px + 16].copy()
                    if THEME == "asteroid":                  # 0.124: Felslippe oben/unten aus soleil0815s Kantenband
                        if exp & 1:
                            ia[:8] = ORE_RIM[0][:, px:px + 16]
                        if exp & 2:
                            ia[-8:] = ORE_RIM[1][:, px:px + 16]
                    elif exp & 1:
                        ia = (world.boulder_rim(ia, tx * 16, R6 if v == ROCK else S5, (7, 8)) if BOULDER else
                              world.plate_rim2(ia, tx * 16, (S5 if v == ROCK else R6) if THEME == "foundry" else (R6 if v == ROCK else S5),
                                               (7, 8) if THEME == "ruin" and v == ROCK else None)
                              if THEME in ("foundry", "ruin") and not (CAVEBIO and v == CAVE) else world.overgrowth(ia, tx * 16))
                    c = PAL[ia - 1]
                    if exp & 4:
                        c[:, :1] = PAL[0]; c[:, 1:2] *= (1.0 if THEME == "asteroid" else 0.6)
                    if exp & 8:
                        c[:, -1:] = PAL[0]
                    if exp & 2:
                        c[-1:] = PAL[0]
                        if THEME != "asteroid":               # 0.124: im Ore Belt keine gedimmten Mischfarben (Kruemel)
                            c[-3:-1] *= 0.55
                    mk_ = np.ones((16, 16), bool)
                    if THEME == "asteroid":                    # freie Ecken abrunden: Brocken statt Treppen
                        yy_, xx_ = np.mgrid[0:16, 0:16]
                        for (bit_v, bit_h, cy_, cx_) in ((1, 4, 0, 0), (1, 8, 0, 15), (2, 4, 15, 0), (2, 8, 15, 15)):
                            if exp & bit_v and exp & bit_h:
                                d_ = np.hypot(yy_ - (8 if cy_ == 0 else 7) + (0.5 if cy_ == 0 else -0.5) * 0, xx_ - (8 if cx_ == 0 else 7))
                                cut = d_ > 8.2
                                cut &= ((yy_ < 8) if cy_ == 0 else (yy_ > 7)) & ((xx_ < 8) if cx_ == 0 else (xx_ > 7))
                                mk_ &= ~cut
                                ring = (d_ > 7.2) & ~cut & ((yy_ < 8) if cy_ == 0 else (yy_ > 7)) & ((xx_ < 8) if cx_ == 0 else (xx_ > 7))
                                c[ring] = PAL[0]
                        c[~mk_] = 0
                    return np.clip(c, 0, 1), mk_
                tmap[ty, tx] = add((v, px, py, exp, inner if THEME != "asteroid" else False), mk, F_SOLID)

            elif v == BREAK:
                px, py = (tx % 4) * 16, (ty % 4) * 16

                def mk(px=px, py=py, exp=exp):
                    c = crys[py:py + 16, px:px + 16].copy()
                    if exp & 4:
                        c[:, 0] = PAL[11]
                    if exp & 8:
                        c[:, -1] = PAL[0]
                    return c, np.ones((16, 16), bool)
                tmap[ty, tx] = add((v, px, py, exp & 12), mk, F_SOLID | F_BREAK)

            elif v == METAL and THEME == "asteroid":   # 0.124: Stahltuerme aus soleil0815s Bergbau-Traeger
                def mk(exp=exp, px=(tx % 2) * 16, py=(ty % 2) * 16):
                    a = ORE_MET[py:py + 16, px:px + 16].copy()
                    if exp & 1:
                        a[0, :] = 11; a[1, :] = 10
                    if exp & 2:
                        a[15, :] = 1
                    if exp & 4:
                        a[:, 0] = 1; a[:, 1] = 11
                    if exp & 8:
                        a[:, 15] = 1
                    return from_idx(a)
                tmap[ty, tx] = add(("ometal", tx % 2, ty % 2, exp), mk, F_SOLID)

            elif v == METAL:
                var = 9 if inner else H(tx, ty) % 5

                def mk(var=var, exp=exp):
                    a = np.full((16, 16), 10)
                    if var == 9:
                        dith(a, 1, 9, lambda y, x: 0.75)
                        a[0, :] = 1; a[:, 0] = 1
                        a[8, :] = 1; a[:, 8] = 1
                        return from_idx(a)
                    dith(a, 9, 10, lambda y, x: 0.95 - y / 22 - x / 60)       # Stahlplatte: oben heller
                    dith(a, 10, 11, lambda y, x: 0.45 - y / 9, 1, 5)
                    a[0, :] = 11; a[:, 0] = 10; a[15, :] = 1; a[:, 15] = 9; a[14, 1:15] = 9
                    for (rx, ry) in ((2, 2), (13, 2), (2, 12), (13, 12)):
                        a[ry, rx] = 11; a[ry + 1, rx] = 1
                    if var == 1:
                        a[7, 1:15] = 1; a[8, 1:15] = 9; a[9, 1:15] = 11
                    elif var == 2:
                        for y in (5, 7, 9, 11):
                            a[y, 4:12] = 1; a[y + 1, 4:12] = 10
                    elif var == 3:
                        a[5:11, 5:11] = 1; a[6:10, 6:10] = 9
                        a[7:9, 6:10] = 13; a[7, 6:8] = 14
                    elif var == 4:
                        a[3:13, 7] = 1; a[3:13, 8] = 9; a[3:13, 9] = 11
                        a[5, 3:7] = 1; a[10, 10:13] = 1
                    if exp & 1:                     # Oberkante: Warnstreifen
                        for y in range(1, 4):
                            for x in range(16):
                                a[y, x] = 14 if ((x + y) // 3) % 2 == 0 else 1
                        a[0, :] = 11; a[4, :] = 1
                    if exp & 2:
                        a[13:15, :] = 9; a[15, :] = 1
                    if exp & 4:
                        a[:, 0] = 11
                    if exp & 8:
                        a[:, 15] = 1; a[:, 14] = 9
                    return from_idx(a)
                tmap[ty, tx] = add((v, var, exp), mk, F_SOLID)

            elif v == PLAT:
                l = at(tx - 1, ty) != PLAT
                r = at(tx + 1, ty) != PLAT

                def mk(l=l, r=r):
                    a = np.zeros((16, 16), int)
                    a[0, :] = 11; a[1, :] = 10
                    dith(a, 9, 10, lambda y, x: 0.8 - (y - 2) / 4, 2, 5)
                    a[5, :] = 1
                    for x in range(16):                          # Traeger-Gitter darunter
                        a[6, x] = 9; a[7, x] = 9 if (x // 2) % 2 == 0 else 1; a[8, x] = 1
                    a[2, 1::4] = 11; a[3, 1::4] = 1
                    for x in (3, 11):
                        a[6, x] = 14
                    if l:
                        a[:9, 0] = 0; a[0:5, 1] = 11; a[9:12, 2:5] = 9; a[9:12, 2] = 1; a[12, 3] = 1
                    if r:
                        a[:9, 15] = 0; a[0:8, 14] = 1; a[9:12, 11:14] = 9; a[9:12, 13] = 1; a[12, 12] = 1
                    if THEME in ("foundry", "ruin"):                                 # Stahltraeger mit Fachwerk darunter
                        a[:] = 0
                        a[0, :] = 12; a[1, :] = 11; a[2:4, :] = 10; a[4, :] = 9; a[5, :] = 1
                        a[2, 3::8] = 12; a[3, 3::8] = 1
                        for x in range(16):
                            d_ = x if x < 8 else 15 - x
                            a[6 + d_ // 2, x] = 9; a[7 + d_ // 2, x] = 1
                        a[10, :] = 9; a[11, :] = 1
                        if l:
                            a[:12, 0] = 0
                        if r:
                            a[:12, 15] = 0
                        return from_idx(a)
                    cu = {11: 6, 10: 5, 9: 3, 14: 6}                       # Kupfertraeger mit Nieten
                    a = np.vectorize(lambda v_: cu.get(v_, v_))(a)
                    a[2, 1::4] = 6; a[3, 1::4] = 1
                    return from_idx(a)
                tmap[ty, tx] = add((v, l, r), mk, F_ONEWAY)

            elif v == SPIKE and THEME == "foundry":          # Schmelze statt Stacheln
                g0 = (tx % 4) * 16

                def mk(g0=g0):
                    return from_idx(world.molten(g0))
                tmap[ty, tx] = add((v, g0), mk, F_HURT)

            elif v == SPIKE:
                def mk():
                    a = np.zeros((16, 16), int)
                    for k in range(4):
                        cx = k * 4 + 1
                        for y in range(2, 15):
                            w = 0 if y < 7 else 1
                            a[y, cx] = 11 if y < 10 else 10
                            if w:
                                a[y, cx + 1] = 9
                                a[y, cx - 1 if cx > 0 else cx] = 10 if cx > 0 else a[y, cx]
                            if y >= 11:
                                a[y, cx + 2] = 1
                        a[1, cx] = 12
                    a[15, :] = 9; a[14, 3::4] = 1; a[15, ::4] = 1
                    return from_idx(a)
                tmap[ty, tx] = add((v,), mk, F_HURT)

            elif v == PILLAR:
                top = at(tx, ty - 1) != PILLAR
                bot = at(tx, ty + 1) != PILLAR
                broken = top and H(tx, 0, 5) % 3 == 0
                var = H(tx, ty, 2) % 3

                def mk(top=top, bot=bot, broken=broken, var=var):
                    a = np.zeros((16, 16), int)
                    cols = [1, 6, 5, 5, 4, 5, 4, 4, 3, 3, 2, 1]          # x = 2..13
                    for i, cidx in enumerate(cols):
                        a[:, 2 + i] = cidx
                    if var == 1:
                        a[5, 5:9] = 2; a[6, 7:11] = 2
                    elif var == 2:
                        a[10, 3:8] = 2; a[11, 6:8] = 2; a[3, 9:12] = 6
                    if top and not broken:
                        a[0:2, :] = 0
                        a[0, 0:16] = 1; a[1, 0:16] = 6; a[2, 0:16] = 5; a[3, 0:16] = 3; a[4, 1:15] = 1
                        a[1:4, 0] = 1; a[1:4, 15] = 1
                    elif top:
                        prof = [9, 7, 6, 8, 5, 3, 4, 2, 4, 6, 5, 8]
                        for i, h0 in enumerate(prof):
                            a[:h0, 2 + i] = 0
                            a[h0, 2 + i] = 1
                    if bot:
                        a[12, 0:16] = 1; a[13, 0:16] = 5; a[14, 0:16] = 4; a[15, 0:16] = 2
                        a[13:16, 0] = 1; a[13:16, 15] = 1
                    return from_idx(a)
                tmap[ty, tx] = add((v, top, bot, broken, var), mk, 0)

            elif v == GRASS:
                var = H(tx, ty, 3) % 3

                def mk(var=var):
                    a = np.zeros((16, 16), int)
                    rng = np.random.default_rng(50 + var)
                    for x in range(0, 16):
                        h0 = int(rng.integers(2, 8))
                        if rng.random() < 0.25:
                            continue
                        for y in range(16 - h0, 16):
                            a[y, x] = 8 if (y == 16 - h0 or rng.random() < 0.4) else 7
                    if var == 2:                    # kleine Blume
                        a[6:9, 7] = 7; a[5, 7] = 14; a[4, 7] = 6; a[5, 6] = 14; a[5, 8] = 14
                    return from_idx(a)
                tmap[ty, tx] = add((v, var), mk, 0)

            elif v == CRYS:
                var = H(tx, ty, 4) % 3

                def mk(var=var):
                    a = np.zeros((16, 16), int)
                    shards = [[(4, 9, 3), (9, 3, 4), (13, 10, 2)], [(3, 6, 3), (8, 10, 3), (12, 2, 3)],
                              [(5, 4, 4), (11, 8, 3)]][var]
                    for cx, top, hw in shards:
                        for y in range(top, 16):
                            w = min(hw, 1 + (y - top) // 2)
                            for x in range(cx - w, cx + w + 1):
                                if 0 <= x < 16:
                                    a[y, x] = 15 if x <= cx else 9
                            if 0 <= cx - w < 16:
                                a[y, cx - w] = 12
                            if 0 <= cx + w < 16:
                                a[y, cx + w] = 1
                        a[top, cx] = 12
                    return from_idx(a)
                tmap[ty, tx] = add((v, var), mk, 0)

            elif v in (SIGN_R, SIGN_D, SIGN_U):
                def mk(v=v):
                    a = np.zeros((16, 16), int)
                    a[12:16, 7] = 10; a[12:16, 8] = 9
                    a[3:12, 2:14] = 9
                    a[3, 2:14] = 10; a[11, 2:14] = 1; a[3:12, 2] = 10; a[3:12, 13] = 1
                    chev = ["#....", ".#...", "..#..", ".#...", "#...."]          # kleiner Leuchtpfeil
                    for k in (0, 3):
                        for j, row in enumerate(chev):
                            for i, ch in enumerate(row):
                                if ch != "#":
                                    continue
                                if v == SIGN_R:
                                    a[5 + j, 4 + k + i] = 14 if k else 3
                                elif v == SIGN_D:
                                    a[4 + k // 2 + i + (1 if k else 0), 5 + j] = 14 if k else 3
                                else:
                                    a[10 - k // 2 - i - (1 if k else 0), 5 + j] = 14 if k else 3
                    return from_idx(a)
                tmap[ty, tx] = add((v,), mk, 0)

            elif v == STAL:
                cave_above = at(tx, ty - 1) == CAVE
                var = H(tx, ty, 6) % 3

                def mk(cave_above=cave_above, var=var):
                    a = np.zeros((16, 16), int)
                    li, mi, da = (11, 10, 9) if cave_above else (5, 4, 3)
                    for cx, ln, hw in [[(4, 13, 3), (11, 8, 2)], [(8, 15, 4)], [(3, 7, 2), (8, 11, 2), (13, 5, 2)]][var]:
                        for y in range(ln):
                            w = max(0, int(round(hw * (1 - y / ln))))
                            for x in range(cx - w, cx + w + 1):
                                if 0 <= x < 16:
                                    a[y, x] = mi if x <= cx else da
                            if 0 <= cx - w < 16:
                                a[y, cx - w] = li if w else mi
                            if w and 0 <= cx + w < 16:
                                a[y, cx + w] = 1
                    return from_idx(a)
                tmap[ty, tx] = add((v, cave_above, var), mk, 0)

            elif v == LAMP:
                def mk():
                    a = np.zeros((16, 16), int)
                    a[0:3, 6:10] = 9; a[0, 6:10] = 11
                    a[3:5, 7:9] = 10
                    a[5:11, 5:11] = 14
                    a[6:10, 6:10] = 6; a[7:9, 7:9] = 12
                    a[5, 5] = a[5, 10] = a[10, 5] = a[10, 10] = 0
                    a[11, 6:10] = 9
                    return from_idx(a)
                tmap[ty, tx] = add((v,), mk, 0)

            elif v == PIPE:
                joint = tx % 4 == 0

                def mk(joint=joint):
                    a = np.zeros((16, 16), int)
                    for y, cidx in zip(range(4, 11), (1, 11, 10, 10, 9, 9, 1)):
                        a[y, :] = cidx
                    if joint:
                        a[3:12, 6:10] = 9; a[3, 6:10] = 11; a[11, 6:10] = 1; a[3:12, 6] = 11; a[3:12, 9] = 1
                        a[5, 7] = 14
                    return from_idx(a)
                tmap[ty, tx] = add((v, joint), mk, 0)

            elif v == CRATE:
                def mk():
                    return from_i(mock.crate())
                tmap[ty, tx] = add((v,), mk, F_SOLID | F_BREAK | F_BONUS)   # Kisten: fest, nur Schuesse oeffnen sie

            elif v in (PCRYS, PHEART, P1UP, PWEAP, PSAT):
                def mk(v=v):
                    import sprites2
                    import items
                    import gemsprites                  # 0.69: Extras aus soleil0815s Gemini-Blaettern
                    if v == PCRYS:
                        return from_i(gemsprites.crystal())
                    return from_i({PHEART: lambda: gemsprites.capsule("heart", True), P1UP: lambda: gemsprites.capsule("oneup"),
                                   PWEAP: lambda: gemsprites.capsule("P"), PSAT: lambda: gemsprites.capsule("sat", True)}[v]())   # 0.118
                tmap[ty, tx] = add((v,), mk, F_PICK)

            elif v == GIRDER:
                def mk(odd=ty % 2):
                    a = np.zeros((16, 16), int)
                    a[:, 2] = 11; a[:, 3] = 10; a[:, 4] = 1
                    a[:, 11] = 11; a[:, 12] = 10; a[:, 13] = 1
                    for y in range(16):
                        x = 4 + (y // 2 if not odd else 7 - y // 2)
                        a[y, x] = 10; a[y, x + 1] = 9
                    return from_idx(a)
                tmap[ty, tx] = add((v, ty % 2), mk, 0)
    return tiles, tmap, flags


# =============================================================================
# Hintergrund Stage 2: Weltraum mit Nebel, Ringplanet und Mond (periodisch 640 px)
def sky_space():
    stops = [(0, (2, 2, 10)), (70, (6, 6, 30)), (140, (22, 10, 52)), (200, (40, 14, 66)), (256, (12, 6, 30))]
    out = np.zeros((256, 3))
    for y in range(256):
        for (ya, ca), (yb, cb) in zip(stops, stops[1:]):
            if ya <= y <= yb:
                out[y] = np.array(ca) + (np.array(cb) - np.array(ca)) * (y - ya) / (yb - ya)
    return out / 255


def build_bg_space(bgw_tiles, bgh_tiles):
    from tiles import R
    Pw = 640; H = bgh_tiles * 16
    C = np.zeros((H, Pw, 3)); Mk = np.zeros((H, Pw), bool)
    yy, xx = np.mgrid[0:H, 0:Pw].astype(float)
    b = BAY[yy.astype(int) % 4, xx.astype(int) % 4]
    rng = np.random.default_rng(12)
    Y0, Y1 = 64, 368                      # nur dieser Streifen ist im Fluglevel sichtbar
    for _ in range(260):
        x, y = rng.integers(0, Pw), rng.integers(Y0, Y1)
        k = rng.random()
        C[y, x] = (1, 1, 1) if k > 0.85 else ((0.7, 0.8, 1.0) if k > 0.5 else (0.4, 0.45, 0.7)); Mk[y, x] = True
        if k > 0.95:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                C[y + dy, (x + dx) % Pw] = (0.6, 0.7, 1.0); Mk[y + dy, (x + dx) % Pw] = True
    # Nebel
    n = pfbm(H, Pw, 5, 5, 71)
    n2 = pfbm(H, Pw, 10, 10, 72)
    cover = np.clip((n - 0.56) / 0.12, 0, 1) * ((yy > Y0 + 10) & (yy < Y1 - 10))
    NEB = R((30, 12, 70), (70, 24, 120), (130, 40, 150), (200, 80, 170), (255, 150, 200))
    t = np.clip((n - 0.56) * 3.2 + (n2 - 0.5) * 0.8, 0, 1)
    cm = cover > b
    C[cm] = ramp(NEB, t[cm], b[cm]); Mk |= cm
    # Ringplanet
    cx, cy, rad = 470.0, 190.0, 62.0
    d = np.hypot(xx - cx, yy - cy)
    pm = d < rad
    nz = np.sqrt(np.clip(1 - (d / rad) ** 2, 0, 1))
    lit = np.clip(((xx - cx) * -0.55 + (yy - cy) * -0.6) / rad + nz * 0.5, 0, 1)
    bands = 0.12 * np.sin((yy - cy) * 0.33 + 0.02 * (xx - cx)) + 0.06 * np.sin((yy - cy) * 0.9)
    PLA = R((8, 20, 40), (16, 50, 80), (30, 100, 120), (70, 160, 150), (150, 220, 180), (230, 250, 220))
    C[pm] = ramp(PLA, np.clip(lit + bands, 0, 1), b)[pm]; Mk |= pm
    ex = (xx - cx) / (rad * 1.9); ey = (yy - cy + (xx - cx) * 0.18) / (rad * 0.32)
    rr = np.hypot(ex, ey)
    ring = (rr > 0.72) & (rr < 1.0) & ~(pm & (ey < 0))
    RING = R((60, 40, 90), (130, 90, 140), (210, 170, 190), (250, 230, 220))
    C[ring] = ramp(RING, np.clip(0.3 + 0.5 * np.sin(rr * 40) + 0.3 * lit, 0, 1), b)[ring]; Mk |= ring
    # Mond
    mx, my, mr = 150.0, 120.0, 20.0
    d2 = np.hypot(xx - mx, yy - my)
    mm = d2 < mr
    lit2 = np.clip(((xx - mx) * -0.6 + (yy - my) * -0.6) / mr + 0.45, 0, 1)
    MOON = R((20, 16, 40), (60, 50, 90), (130, 120, 150), (220, 210, 220))
    crat = pfbm(H, Pw, 40, 40, 5)
    C[mm] = ramp(MOON, np.clip(lit2 + (crat - 0.5) * 0.5, 0, 1), b)[mm]; Mk |= mm
    # Kacheln schneiden
    tiles = [(np.zeros((16, 16, 3)), np.zeros((16, 16), bool))]
    keys = {}
    pmap = np.zeros((bgh_tiles, Pw // 16), np.int32)
    for ty in range(bgh_tiles):
        for tx in range(Pw // 16):
            c = C[ty * 16:ty * 16 + 16, tx * 16:tx * 16 + 16]
            mk = Mk[ty * 16:ty * 16 + 16, tx * 16:tx * 16 + 16]
            if not mk.any():
                continue
            k = (np.round(c[mk] * 255).astype(np.uint8).tobytes(), mk.tobytes())
            if k not in keys:
                keys[k] = len(tiles); tiles.append((c.copy(), mk.copy()))
            pmap[ty, tx] = keys[k]
    bmap = np.zeros((bgh_tiles, bgw_tiles), np.int32)
    for tx in range(bgw_tiles):
        bmap[:, tx] = pmap[:, tx % (Pw // 16)]
    return tiles, bmap, C, Mk


FLUIDSHEET = "saeure_becken.jpg"     # gen.py setzt je Level (Labor: wasser.jpg, Giesserei: schmelze_becken.jpg)


# 0.135 (soleil0815: "die Becken sehen komisch aus - wir brauchen zwei neue Assets"): seine neuen Gemini-Blaetter fuer
# die Saeure (1-2) und die Schmelze (2-2): Oberflaeche und Koerper je 32 x 16 (zwei Kacheln im Wechsel, waagerecht
# nahtlos), in die Farben des Levels gelegt (Index: Levelfarbe - 7/8 sind die pulsierenden Leuchtfarben).
FLUIDNEW = {
    "saeure_becken.jpg": dict(surf=(18, 76, 328, 150), body=(19, 319, 327, 464), sramp=[7, 7, 8, 8, 8, 8],
                              bramp=[7, 7, 7, 7, 7, 7, 7, 8], grey=11,
                              spal={7: (26, 78, 34), 8: (86, 176, 66), 12: (226, 232, 240), 11: (120, 136, 160)},
                              bpal={7: (26, 78, 34), 8: (86, 176, 66)}),
    "schmelze_becken.jpg": dict(surf=(20, 60, 345, 154), body=(372, 323, 687, 462),
                                spal={1: (8, 9, 16), 2: (40, 22, 22), 3: (78, 40, 30), 7: (170, 50, 14),
                                      14: (255, 170, 40), 6: (232, 170, 86), 8: (255, 210, 90), 12: (226, 232, 240)},
                                bpal={2: (40, 22, 22), 3: (78, 40, 30), 7: (170, 50, 14), 14: (255, 170, 40),
                                      6: (232, 170, 86), 8: (255, 210, 90)}),
}


def _fluid_rgb(box, h):
    """Ausschnitt des Blatts -> 32 x h (RGB, Deckung), rechts nahtlos in den linken Anfang uebergeblendet."""
    from PIL import Image as _I
    x0, y0, x1, y1 = box
    a = np.asarray(_I.open("/home/claude/lh/gfxsrc/" + FLUIDSHEET).convert("RGB")).astype(float)[y0:y1, x0:x1]
    mag = (a[..., 0] > 170) & (a[..., 2] > 170) & (a[..., 1] < 120)
    W_, B_ = 32, 5
    rgb = np.asarray(_I.fromarray(a.astype(np.uint8)).resize((W_ + B_, h), _I.LANCZOS)).astype(float)
    al = np.asarray(_I.fromarray((~mag * 255).astype(np.uint8)).resize((W_ + B_, h), _I.BOX)).astype(float) / 255
    for k in range(B_):
        w = (k + 1) / (B_ + 1)
        rgb[:, k] = rgb[:, k] * w + rgb[:, W_ + k] * (1 - w)
        al[:, k] = al[:, k] * w + al[:, W_ + k] * (1 - w)
    return rgb[:, :W_], al[:, :W_]


def _fluid_pal(rgb, pal):
    ids = np.array(sorted(pal))
    cols = np.array([pal[i] for i in ids], float)
    bay = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47) * 12
    yy, xx = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]
    q = rgb + bay[yy % 4, xx % 4][..., None]
    return ids[np.argmin(((q[..., None, :] - cols[None, None]) ** 2).sum(-1), -1)].astype(np.uint8)


def _fluid_ramp(rgb, ramp, mask=None):
    """Helligkeit (Perzentile 5..99,5 des Ausschnitts) auf eine Farbleiter, mit 4x4-Raster gemischt - so bleiben
    Schlieren und Blasen sichtbar, auch wenn der Level nur zwei Gruentoene hat."""
    lum = rgb.mean(-1)
    v = lum[mask] if mask is not None and mask.any() else lum
    lo, hi = np.percentile(v, 5), np.percentile(v, 99.5)
    t = np.clip((lum - lo) / max(1.0, hi - lo), 0, 1)
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47
    yy, xx = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]
    k = np.clip((t * len(ramp) + bay[yy % 4, xx % 4] * 0.9).astype(int), 0, len(ramp) - 1)
    return np.array(ramp, np.uint8)[k]


def _fluid_new(surface, part):
    sp = FLUIDNEW[FLUIDSHEET]
    body, _ = _fluid_rgb(sp["body"], 20)               # Koerper 32 x 16, senkrecht nahtlos (4 Zeilen Ueberblendung)
    for k in range(4):
        w = (k + 1) / 5
        body[k] = body[k] * w + body[16 + k] * (1 - w)
    bix = _fluid_ramp(body[:16], sp["bramp"]) if "bramp" in sp else _fluid_pal(body[:16], sp["bpal"])
    if surface:                                        # Oberflaeche: Dampf/Funken und Kante oben (8 Zeilen), darunter
        top, al = _fluid_rgb(sp["surf"], 8)            # die untere Haelfte des Koerpers (dann passt der Koerper darunter)
        if "sramp" in sp:
            sat = top.max(-1) - top.min(-1)
            grey = (sat < 70) & (al >= 0.5)
            tix = _fluid_ramp(top, sp["sramp"], (al >= 0.5) & ~grey)
            tix[grey] = sp["grey"]
        else:
            tix = _fluid_pal(top, sp["spal"])
        tix[al < 0.5] = 0
        ix = np.vstack([tix, bix[8:]])
    else:
        ix = bix
    return ix[:, part * 16:part * 16 + 16]


def fluid_tile(surface, part=0):
    """0.102: 16x16 aus soleil0815s Blatt (Bild 1 der Oberflaeche bzw. Koerper), nach Helligkeit auf 7/8/12 gelegt."""
    if FLUIDSHEET in FLUIDNEW:
        return _fluid_new(surface, part)
    from PIL import Image as _I
    import gemsprites as _g
    boxes = {"wasser.jpg": ((2, 161, 253, 386), (259, 596, 508, 836))}      # 0.139: alte Saeure-Vorlage entfernt
    b = boxes[FLUIDSHEET][0 if surface else 1]
    a = np.asarray(_I.open("/home/claude/lh/gfxsrc/" + FLUIDSHEET).convert("RGB")).astype(float)[b[1]:b[3], b[0]:b[2]]
    if not surface:
        a = a[a.shape[0] // 4:]
    t = np.asarray(_I.fromarray(a.astype(np.uint8)).resize((16, 16), _I.BOX)).astype(float)
    mag = (t[..., 0] > 150) & (t[..., 2] > 150) & (t[..., 1] < 110)
    lum = t.mean(-1)
    lo, hi = np.percentile(lum[~mag], 35), np.percentile(lum[~mag], 88)
    ix = np.where(lum < lo, 7, np.where(lum < hi, 7, 8)).astype(np.uint8)
    ix[(lum >= hi) & (lum > np.percentile(lum[~mag], 97))] = 12
    ix[mag] = 0
    if surface:                                   # 0.103 (soleil0815: Grafikfehler an der Saeure): Oberflaeche liegt eine
        x_ = np.arange(16)                        # Handbreit unter dem Boden, mit Wellenkamm (nahtlos), darunter Koerper
        top_ = (5 + np.round(np.sin(x_ * 2 * np.pi / 16) * 1.2)).astype(int)
        body_ = ix.copy()
        ix = np.zeros((16, 16), np.uint8)
        for xx in range(16):
            t0 = top_[xx]
            ix[t0, xx] = 12 if xx % 5 else 8
            ix[t0 + 1, xx] = 8
            ix[t0 + 2:, xx] = np.where(body_[t0 + 2:, xx] == 12, 8, 7)
        return ix
    if not surface:                               # Koerper: dunkel mit wenigen hellen Schlieren (nahtlos)
        rng_ = np.random.default_rng(28)
        ix = np.full((16, 16), 7, np.uint8)
        for _ in range(6):
            y_, x_ = rng_.integers(0, 16), rng_.integers(0, 16)
            for k_ in range(3):
                ix[y_, (x_ + k_) % 16] = 8
    return ix
