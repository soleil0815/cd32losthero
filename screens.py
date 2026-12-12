#!/usr/bin/env python3
"""The Lost Hero - Bildschirme ausserhalb des Spiels: Titel, Intro, Outro, Abspann, Schrift, Laufschrift.

Bildformat fuer die Bildschirm-Routinen (screens.s):
  4 Bitplanes je 42 Byte x SCR_H Zeilen (die ersten 16 Pixel jeder Zeile liegen links ausserhalb des Bildes,
  sie werden fuer das weiche Scrollen geholt), danach 16 Farben als 24-Bit RGB.
  Die Datei data/<name>.dat besteht aus zwei LZSS-Segmenten (Kopf: entpackt u32, gepackt u32): Planes, Palette.
Abspann (credits.dat): 1 Bitplane 42 Byte x CRED_H Zeilen, ein Segment.
Text wird im Spiel mit der 8x8-Schrift (font8.bin, Zeichen 32..95) gezeichnet; Farbe 15 ist reserviert fuer Text,
14 fuer Hervorhebung, 13 fuer gedimmten Text, 0 ist schwarz.
"""
import os, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import lzss

SCR_H = 236            # Bildhoehe (wie das Spielfeld), darunter die Laufschrift
ROWB = 42              # Bytes je Zeile und Plane
TEXTPAL = {29: (200, 52, 20), 30: (255, 150, 36), 31: (255, 240, 170)}     # 0.84: Metallverlauf rot/orange/gelb
NPL = 5                # 5 Bitplanes: 32 Farben (29 fuer das Bild, 3 fuer Text)
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SERIFB = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
HERE = os.path.dirname(os.path.abspath(__file__))


INTRO = [
    ("presents", ["", "", "", ""]),                 # 0.66: Kino-Vorspann "HELFI.SPACE PRESENTS"
    ("intro1", ["THE YEAR 2391.",
                "MINING WORLD VESPERA, FAR BEYOND",
                "THE OUTER RIM. DEEP BELOW ITS CRUST",
                "SLEEPS NEXUS, THE OLD TERRAFORM CORE."]),
    ("intro2", ["ONE NIGHT NEXUS AWAKES - AND WITH IT",   # 0.166a (soleil0815): der grosse Gegner heisst
                "THE CONTROLLER. IT FUSES STEEL AND",     # THE CONTROLLER
                "FLESH INTO AN ARMY OF MACHINES. THE",
                "COLONY FALLS BEFORE THE SUN RISES."]),
    ("intro3", ["ONLY ONE SURVIVES: MICHAEL,",
                "TEST PILOT OF THE AEGIS BATTLE SUIT,",
                "FROZEN IN AN ESCAPE POD IN THE",
                "CAVES BELOW THE COLONY."]),
    ("intro4", ["YEARS LATER THE POD OPENS.",
                "ALONE. FORGOTTEN. THE LOST HERO.",
                "TWELVE SECTORS LIE BETWEEN HIM",
                "AND THE CONTROLLER. IT IS TIME."]),
    ("logocard", ["", "", "", ""]),                 # 0.66: Kino-Titelkarte, aus dem Blitz eingeblendet
]
OUTRO = [
    ("outro1", ["THE CONTROLLER HAS FALLEN.",          # 0.166a (soleil0815)
                "THE CORE GOES DARK. ALL OVER",
                "VESPERA THE MACHINES FALL",
                "SILENT AT ONCE."]),
    ("outro2", ["MICHAEL WATCHES THE FIRST",
                "SUNRISE OVER A FREE WORLD.",
                "THE LOST HERO HAS COME HOME.",
                ""]),
]
# 0.98 (soleil0815): Zwischensequenzen nach den Bossen - soleil0815s Gemini-Bilder, Text eingetippt wie im Intro
CUTS = [
    ("szene1", ["THE SCORPION FALLS. ITS DYING BLAST",
                "TEARS THROUGH THE AEGIS SYSTEMS.",
                "NAVIGATION OFFLINE. MICHAEL",
                "DESCENDS INTO THE FOUNDRY, ALONE."]),
    ("szene2", ["THE FURNACES GO SILENT. BEHIND THE",
                "SLAG WAITS A SEALED LAB DOOR.",
                "SOMEONE WAS HERE BEFORE HIM -",
                "AND TRIED TO STOP NEXUS."]),
    ("szene3", ["IN THE FLOODED HANGAR WAITS THE",
                "AETHER WING. MICHAEL CLIMBS IN.",
                "THE WAY TO THE CORE LEADS",
                "THROUGH THE SKY."]),
    ("szene4", ["THE AETHER WING CRASHES INTO",        # 0.125: Absturz nach dem Erzfresser
                "A HIDDEN VALLEY. THE CRASH",            # 0.140 (soleil0815): der Notschild uebersteht den Absturz
                "DESTROYED HIS WEAPONS. ONLY THE",
                "SUIT'S EMERGENCY SHIELD WORKS."]),
    ("szene5", ["THE VALLEY GATE OPENS ONTO",         # 0.131: Uebergang vom Tal zum Turm (soleil0815s Bild)
                "THE REACTOR TOWER OF NEXUS.",          # 0.132: 7-1 ist jetzt der Reaktor
                "DEEP INSIDE, ITS HEART BEATS.",
                "MICHAEL GOES IN."]),
]
CREDITS = ["THE LOST HERO", "", "A TRIBUTE TO A LEGENDARY GAME", "FROM DAYS GONE BY", "", "", "",
           # 0.62: Laudatio auf die goldene Zeit der Heimcomputer (soleil0815s Wunsch)
           "*  THOSE WERE THE DAYS  *", "", "",
           "THIS GAME IS DEDICATED TO A TIME", "WHEN THE C64, THE AMIGA", "AND THE ATARI RULED OUR BEDROOMS.", "",
           # 0.160: Zeilen fuer die klare Schrift neu umbrochen (gleicher Text, sonst breiter als 320 Pixel)
           "WHEN A LOADING SCREEN", "WAS A PROMISE AND THE DISK DRIVE", "SANG ITS SONG.", "",
           "WHEN WE SWAPPED DISKS", "IN THE SCHOOLYARD", "AND HIGH SCORES ON THE PHONE,", "WHEN FRIENDS CROWDED AROUND",
           "ONE SCREEN AND ONE JOYSTICK.", "",
           "WHEN PAULA SANG IN FOUR VOICES", "AND THE COPPER PAINTED SKIES,", "ONE LINE AFTER THE OTHER.", "",
           "WHEN A FEW HUNDRED KILOBYTES", "HELD WHOLE WORLDS - AND THE DEMO", "SCENE SQUEEZED MAGIC OUT OF", "EVERY LAST CYCLE.", "",
           "TO THE GAMES THAT RAISED US,", "TO THE MUSICIANS WHO GAVE US", "OUR FIRST SOUNDTRACKS,",
           "TO THE ARTISTS WHO PAINTED", "WORLDS PIXEL BY PIXEL,", "AND TO THE CODERS WHO MADE", "THE IMPOSSIBLE RUN AT FIFTY FRAMES:", "",
           "THANK YOU.", "", "THOSE WERE THE DAYS -", "AND IN OUR HEARTS", "THEY NEVER ENDED.", "", "", "",
           "*  CREDITS  *", "", "",
           "GAME DESIGN AND IDEA", "SOLEIL0815", "", "",
           "PROGRAMMING", "CLAUDE", "", "",
           "ARTWORK", "SOLEIL0815", "WITH GOOGLE GEMINI", "", "",
           "PIXEL CONVERSION", "CLAUDE", "", "",
           "MUSIC AND SOUND", "CLAUDE", "", "",
           "TESTING", "SOLEIL0815", "", "",
           "MADE FOR THE AMIGA 1200", "68020 - AGA - PAULA", "", "",   # CD32: Zeilen in credits_cd32()
           "VISIT", "HTTPS://HELFI.SPACE", "", "",
           "NO MACHINES WERE HARMED", "IN THE MAKING OF THIS GAME.", "", "WELL... MOST OF THEM.", "", "", "",
           "THE CONTROLLER HAS FALLEN.", "", "", "",   # 0.166a (soleil0815)
           "THANK YOU FOR PLAYING!", "", "", "", "", "", "", "", "", "", ""]


# ---------------------------------------------------------------------------- Schrift
def font8():
    """0.84: kantige fette Schrift im Stil von soleil0815s Gemini-Schrift (gemfont.mask8b), Zeichen 32..95"""
    import gemfont
    out = bytearray()
    for c in range(32, 96):
        out += bytes(gemfont.mask8b(chr(c)))
    return bytes(out)


def big_text(s, size, font=BOLD):
    f = ImageFont.truetype(font, size)
    bb = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), s, font=f)
    im = Image.new("L", (bb[2] - bb[0] + 4, bb[3] - bb[1] + 4), 0)
    ImageDraw.Draw(im).text((2 - bb[0], 2 - bb[1]), s, font=f, fill=255)
    return np.array(im) > 127


def credits_cd32():
    """0.160: Abspann der CD32-Fassung - Musik von soleil0815/Gemini (CD), gemacht fuer das CD32"""
    c = list(CREDITS)
    i = c.index("MUSIC AND SOUND")
    c[i:i + 2] = ["MUSIC", "SOLEIL0815", "WITH GOOGLE GEMINI", "", "", "SOUND EFFECTS", "CLAUDE"]
    i = c.index("MADE FOR THE AMIGA 1200")
    c[i:i + 2] = ["MADE FOR THE AMIGA CD32", "68020 - AGA - AKIKO - CD AUDIO"]
    return c


# ---------------------------------------------------------------------------- Malhilfen
def grad(H, W, stops):
    ys = np.linspace(0, 1, H)
    out = np.zeros((H, W, 3))
    for c in range(3):
        out[..., c] = np.interp(ys, [s[0] for s in stops], [s[1][c] for s in stops])[:, None]
    return out


def stars(img, n, seed, ymax=None):
    rng = np.random.default_rng(seed)
    H, W, _ = img.shape
    ymax = ymax or H
    for _ in range(n):
        x, y = rng.integers(0, W), rng.integers(0, ymax)
        b = rng.choice([0.45, 0.65, 1.0], p=[0.6, 0.3, 0.1])
        img[y, x] = np.maximum(img[y, x], np.array([0.8, 0.85, 1.0]) * b)
        if b == 1.0 and 0 < x < W - 1 and 0 < y < H - 1:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                img[y + dy, x + dx] = np.maximum(img[y + dy, x + dx], np.array([0.4, 0.45, 0.6]))


def planet(img, cx, cy, r, base, rim, seed=1, lights=0):
    H, W, _ = img.shape
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx - cx, yy - cy)
    m = d <= r
    rng = np.random.default_rng(seed)
    nz = np.zeros((H, W))
    for k in (6, 12, 24):
        g = rng.random((H // k + 2, W // k + 2))
        nz += np.kron(g, np.ones((k, k)))[:H, :W] / 3
    lit = np.clip(((xx - cx) * -0.5 + (yy - cy) * -0.8) / r * 0.6 + 0.5, 0, 1)
    col = np.array(base)[None, None] * (0.35 + 0.65 * lit[..., None]) * (0.75 + 0.35 * nz[..., None])
    img[m] = col[m]
    a = np.clip(1 - np.abs(d - r) / 6, 0, 1) * (0.4 + 0.6 * lit)
    img[:] = img * (1 - a[..., None]) + np.array(rim)[None, None] * a[..., None]
    if lights:
        for _ in range(lights):
            x, y = rng.integers(0, W), rng.integers(0, H)
            if d[y, x] < r - 4 and lit[y, x] < 0.45:
                img[y, x] = (1.0, 0.75, 0.3)


def paste_idx(img, idx, pal, x, y, scale=1, flip=False):
    idx = np.asarray(idx)
    if flip:
        idx = idx[:, ::-1]
    if scale > 1:
        idx = np.kron(idx, np.ones((scale, scale), np.uint8))
    h, w = idx.shape
    pal = np.array(pal, float) / 255
    H, W, _ = img.shape
    for j in range(h):
        yy = y + j
        if not 0 <= yy < H:
            continue
        for i in np.nonzero(idx[j])[0]:
            xx = x + i
            if 0 <= xx < W:
                img[yy, xx] = pal[idx[j, i] - 1]


def glow(img, cx, cy, r, col, k=1.0):
    H, W, _ = img.shape
    yy, xx = np.mgrid[0:H, 0:W]
    a = np.clip(1 - np.hypot(xx - cx, yy - cy) / r, 0, 1) ** 2 * k
    img[:] = img * (1 - a[..., None]) + np.array(col)[None, None] * a[..., None]


def logo(img, y):
    """Schriftzug: Chrom mit orangem Rand, eigener Entwurf aus einer freien Schrift"""
    m = big_text("THE LOST HERO", 29, SERIFB)
    h, w = m.shape
    x0 = (img.shape[1] - w) // 2
    edge = np.zeros_like(m)
    for dx in (-2, -1, 0, 1, 2):
        for dy in (-2, -1, 0, 1, 2):
            edge |= np.roll(np.roll(m, dy, 0), dx, 1)
    sh = np.roll(np.roll(edge, 3, 0), 3, 1)
    reg = img[y:y + h, x0:x0 + w]
    reg[sh & ~edge] = reg[sh & ~edge] * 0.3
    reg[edge] = (0.75, 0.32, 0.06)
    t = np.linspace(0, 1, h)[:, None]
    chrome = np.stack([np.interp(t, [0, 0.45, 0.5, 1], v) for v in
                       ([0.95, 0.55, 0.25, 0.75], [0.97, 0.62, 0.30, 0.88], [1.0, 0.75, 0.38, 0.92])], -1)[:, 0]
    chrome = np.repeat(chrome[:, None, :], w, 1)
    reg[m] = chrome[m]


def hero_big(img, x, y, scale=2, flip=False, pose=None):
    import mock
    paste_idx(img, mock.hero(None, pose) if pose else mock.hero(None), mock.HERO, x, y, scale, flip)


# ---------------------------------------------------------------------------- Bilder
def noise2(H, W, seed, octs=(64, 32, 16, 8)):
    rng = np.random.default_rng(seed)
    out = np.zeros((H, W)); amp = 1.0; tot = 0
    for k in octs:
        g = rng.random((H // k + 3, W // k + 3))
        im = Image.fromarray((g * 255).astype(np.uint8)).resize(((W // k + 3) * k, (H // k + 3) * k), Image.BICUBIC)
        out += np.asarray(im, float)[:H, :W] / 255 * amp; tot += amp; amp *= 0.55
    return out / tot


def hero_bust():
    """Grosses Brustbild des Helden (Helm mit tuerkisem Visier, Schulterpanzer, Waffe), eigens gezeichnet"""
    import bosses2 as B
    from forge import Sheet
    sh = Sheet(190, 196, 1.0, 0.0, 0.0)
    K = B.Kit(sh)
    # Waffe (hinter der Schulter, schraeg nach oben)
    K.P(sh.cap(160, 196, 176, 70, 8.0, 6.0), B.BLKS(), 4, 4.0, 5.0)
    K.P(sh.cap(176, 70, 180, 40, 4.0, 3.4), B.STD(), 5, 2.5, 3.0)
    for yy_ in (150, 124, 98):
        K.P(sh.box(154 + (196 - yy_) * 0.12, yy_, 176 + (196 - yy_) * 0.12, yy_ + 5, 1.0), B.ST(), 6, 1.2, 1.6)
    K.F(sh.ell(180, 38, 3.0, 3.0), B.GR(), 1.0)
    # Rumpf
    K.P(sh.poly([(14, 196), (176, 196), (166, 132), (128, 108), (62, 108), (22, 136)]), B.STD(), 10, 9.0, 12.0)
    K.P(sh.poly([(58, 196), (64, 128), (126, 128), (134, 196)]), B.ST(), 12, 5.0, 8.0)          # Brustplatte
    K.P(sh.poly([(70, 138), (120, 138), (114, 160), (76, 160)]), B.BLKS(), 14, 1.5, 2.5, bias=-0.3)
    K.F(sh.box(78, 144, 112, 147), B.GR(), 1.0); K.F(sh.box(78, 151, 100, 153), B.GR(), 0.6)
    K.stripes(66, 176, 126, 182, 15, 6.0)
    K.rivets([(66, 134), (124, 134), (62, 190), (130, 190)], 16, 1.6, B.CU)
    # Schulterpanzer: hinten dunkel, vorn hell mit Kupferrand
    K.P(sh.ell(36, 134, 26, 20), B.BLKS(), 9, 7.0, 9.0)
    K.P(sh.ell(148, 132, 36, 28), B.ST(), 18, 10.0, 14.0)
    K.P(sh.ell(148, 150, 37, 10), B.CU(), 19, 2.0, 3.0)
    K.P(sh.ell(150, 126, 14, 10), B.STL(), 20, 2.0, 4.0)
    K.rivets([(122, 140), (136, 152), (160, 153), (174, 142)], 21, 1.5)
    # Hals
    K.P(sh.box(76, 92, 116, 114, 3.0), B.BLKS(), 11, 3.0, 4.0)
    for yy_ in (98, 104):
        K.P(sh.box(76, yy_, 116, yy_ + 2.4, 0.5), B.STD(), 12, 0.8, 1.0)
    # Helm
    K.P(sh.ell(96, 58, 40, 44), B.ST(), 30, 12.0, 16.0)
    K.P(sh.poly([(60, 70), (64, 96), (92, 108), (124, 96), (132, 66), (110, 78), (76, 80)]), B.STD(), 32, 5.0, 7.0)   # Kinnschutz
    K.P(sh.poly([(54, 46), (112, 36), (122, 58), (106, 70), (62, 74)]), B.BLKS(), 34, 2.0, 3.0, bias=-0.3)          # Visierrahmen
    K.F(sh.poly([(58, 49), (110, 40), (117, 57), (104, 66), (64, 70)]), B.GR(), 0.75)                              # Visier
    K.F(sh.poly([(62, 51), (104, 43), (106, 47), (63, 55)]), B.GR(), 1.0)
    K.F(sh.poly([(66, 52), (88, 48), (89, 50), (66, 54)]), B.WHT(), 1.0)
    K.P(sh.poly([(84, 14), (108, 12), (114, 34), (90, 36)]), B.CU(), 36, 3.0, 4.0)                                 # Helmkamm
    K.P(sh.ell(126, 62, 10, 11), B.CU(), 38, 3.0, 5.0)                                                              # Ohrscheibe
    K.P(sh.ell(126, 62, 4.5, 5), B.BLKS(), 39, 1.0, 2.0)
    K.F(sh.ell(126, 62, 1.6, 1.8), B.RG(), 1.0)
    K.P(sh.cap(130, 52, 142, 14, 1.4, 0.9), B.STD(), 37, 1.0, 1.0)                                                  # Antenne
    K.F(sh.ell(142, 13, 2.2, 2.2), B.RG(), 1.0)
    for k in range(4):                                                                                              # Atemschlitze
        K.P(sh.box(74 + k * 7, 86, 77 + k * 7, 96, 0.6), B.BLKS(), 40, 0.5, 0.8, bias=-0.3)
    return sh.render(outline=1, outline_hi=9)


def logo2(img, y, text="THE LOST HERO", size=40):
    """Schriftzug: geneigtes Chrom mit Horizontlinie, dunkler Kontur und tuerkisem Schein"""
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf", size * 3)
    bb = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), text, font=f)
    big = Image.new("L", (bb[2] - bb[0] + 60, bb[3] - bb[1] + 20), 0)
    ImageDraw.Draw(big).text((30 - bb[0], 10 - bb[1]), text, font=f, fill=255)
    big = big.transform(big.size, Image.AFFINE, (1, 0.22, -0.11 * big.size[1], 0, 1, 0), Image.BICUBIC)   # Neigung
    w = min(304, big.size[0] // 3)
    h = int(big.size[1] / big.size[0] * w)
    m = np.asarray(big.resize((w, h), Image.LANCZOS), float) / 255 > 0.5
    x0 = (img.shape[1] - w) // 2
    def grow(a, n):
        o = a.copy()
        for dx in range(-n, n + 1):
            for dy in range(-n, n + 1):
                if dx * dx + dy * dy <= n * n + 1:
                    o |= np.roll(np.roll(a, dy, 0), dx, 1)
        return o
    edge = grow(m, 2)
    gl = np.asarray(Image.fromarray((grow(m, 3) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), float) / 255
    reg = img[y:y + h, x0:x0 + w]
    reg[:] = reg * (1 - gl[..., None] * 0.8) + np.array([0.10, 0.75, 0.80]) * gl[..., None] * 0.8
    sh_ = np.roll(np.roll(edge, 3, 0), 3, 1) & ~edge
    reg[sh_] *= 0.25
    reg[edge] = (0.03, 0.03, 0.08)
    t = np.linspace(0, 1, h)[:, None]
    stops = [0, 0.18, 0.48, 0.52, 0.56, 0.85, 1]
    R = np.interp(t, stops, [0.35, 0.75, 1.0, 0.25, 0.55, 1.0, 0.95])
    G = np.interp(t, stops, [0.55, 0.88, 1.0, 0.12, 0.28, 0.68, 0.85])
    Bc = np.interp(t, stops, [0.95, 1.0, 1.0, 0.10, 0.10, 0.20, 0.45])
    chrome = np.repeat(np.stack([R, G, Bc], -1), w, 1)
    reg[m] = chrome[m]
    inner = m & ~np.roll(m, 1, 0)                         # helle Oberkante
    reg[inner] = (1, 1, 1)
    return y + h


# Seit 0.42 kommen alle Bilder aus manga.py (Comic-Stil: Tuschekontur, flaechige Farben, Rasterpunkte, Bildfelder).
# Die alten Zeichenroutinen stehen in screens_v041.py.
def pic_title():
    """0.66: neues Titelbild (title2.py): Held auf dem Wrackberg vor der Explosion, Chrom-Logo"""
    import title2
    return title2.title()


def pic_presents():
    import title2
    return title2.presents()


def pic_logocard():
    import title2
    return title2.logocard()


def pic_intro1():
    import gemintro                       # 0.72: Intro aus soleil0815s Gemini-Bildern
    return gemintro.intro1_tall()            # 236 Zeilen hoch: das Intro faehrt mit der Kamera von oben herunter


def pic_intro2():
    import gemintro
    return gemintro.intro2()


def pic_intro3():
    import gemintro
    return gemintro.intro3()


def pic_intro4():
    import gemintro
    return gemintro.intro4()


def pic_szene1():
    import gemintro
    return gemintro.szene("szene1_nav.jpg", 0.47)


def pic_szene2():
    import gemintro
    return gemintro.szene("szene2_labortuer.jpg", 0.62)


def pic_szene4():
    """0.125: soleil0815s Absturzbild (Gleiter im Tal). 0.127: sein zweites Bild - Wrack zerstoerter, Gewehr kaputt."""
    import gemintro
    return gemintro.szene("zwischen_absturz.jpg", 0.57)


def pic_szene5():
    """0.131: soleil0815s Uebergangsbild - der Held vor dem Turm (Valley -> Spire)."""
    import gemintro
    return gemintro.szene("g131_uebergang_spire.jpg", 0.55)


def pic_szene3():
    import gemintro
    return gemintro.szene("szene3_flieger.jpg", 0.58)


def pic_outro1():
    import gemintro                       # 0.85: Outro im Gemini-Stil (soleil0815s NEXUS-Maschine, erloschen)
    return gemintro.outro1()


def pic_outro2():
    import gemintro                       # 0.85: Sonnenaufgang mit soleil0815s Gemini-Held
    return gemintro.outro2()


# ---------------------------------------------------------------------------- Umwandlung
def to_planes(img, full_h=SCR_H):
    """RGB (0..1) -> 4 Planes, 16 Farben; 13-15 sind fuer Text reserviert"""
    h, w, _ = img.shape
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    # Palette: die Farben der Ruestung (Stahl, Visier-Cyan, Orange, Tusche) sind fest gesetzt, damit die Figur
    # in jedem Bild gleich aussieht; die uebrigen Plaetze waehlt der Median-Schnitt aus dem Bild.
    import manga
    must = [manga.INK, manga.ST_L, manga.ST_M, manga.ST_D, manga.ST_K, manga.OR_M, manga.OR_D, manga.CY_L, manga.CY_M, manga.CY_D]
    arr = np.asarray(im).reshape(-1, 3).astype(int)
    used = [m for m in must if (np.abs(arr - np.array(m)).sum(1) < 24).sum() > 12]
    rest = im.quantize(colors=29 - len(used), method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    rp = rest.getpalette()[:(29 - len(used)) * 3]
    palrgb = np.array(used + [tuple(rp[i:i + 3]) for i in range(0, len(rp), 3)], int).reshape(-1, 3)
    d = ((arr[:, None, :] - palrgb[None, :, :]) ** 2 * np.array([3, 6, 1])).sum(2)
    near = d.argmin(1).astype(np.uint8)
    q = Image.fromarray(near.reshape(h, w), "P")
    q.putpalette([int(v) for c_ in palrgb for v in c_])
    p = q.getpalette()[:29 * 3]
    idx = np.array(q, np.uint8)
    n_ = len(p) // 3
    pal = [tuple(p[i * 3:i * 3 + 3]) for i in range(n_)] + [(0, 0, 0)] * (29 - n_)
    # dunkelste Farbe auf Index 0 legen (Rand und Texthintergrund)
    lum = [0.3 * r + 0.6 * g + 0.1 * b for r, g, b in pal[:29]]
    k = int(np.argmin(lum))
    perm = list(range(29)); perm[0], perm[k] = perm[k], perm[0]
    inv = np.argsort(perm)
    idx = inv[idx].astype(np.uint8)
    pal = [pal[i] for i in perm]
    pal[0] = (0, 0, 0) if lum[k] < 30 else pal[0]
    pal += [TEXTPAL[29], TEXTPAL[30], TEXTPAL[31]]
    full = np.zeros((full_h, ROWB * 8), np.uint8)
    full[:h, 16:16 + w] = idx
    planes = b"".join(np.packbits((full >> p_) & 1, axis=1).tobytes() for p_ in range(NPL))
    return planes, pal, idx


def credit_roll(lines):
    """Abspann-Bild (1 Plane) -> (Hoehe, Bytes)"""
    H = len(lines) * 16 + 2 * SCR_H
    cb = np.zeros((H, ROWB * 8), bool)
    for i, s in enumerate(lines):
        if not s:
            continue
        big = i == 0 or s.startswith("*")
        # 0.160 (soleil0815: "die Schrift im Abspann leserlich machen"): die klare Schrift der Levelwechsel (0.123,
        # Poppins Bold) statt der verkleinerten Gemini-Blockschrift (dort sah S wie 9 und G wie 0 aus)
        import clearfont
        _, a = clearfont.render(s.replace("*", "").strip() if big else s, 14 if big else 10)
        a = a[:16]
        assert a.shape[1] <= 320, ("Abspann-Zeile zu breit", s, a.shape[1])
        y = SCR_H + i * 16
        x = 16 + (320 - a.shape[1]) // 2
        cb[y:y + a.shape[0], x:x + a.shape[1]] |= a
    return H, np.packbits(cb, axis=1).tobytes()


def pack(*segs):
    out = b""
    for s in segs:
        pk = lzss.pack(s)
        out += struct.pack(">II", len(s), len(pk)) + pk
    return out


def build(outdir="build"):
    os.makedirs(f"{outdir}/data", exist_ok=True)
    os.makedirs(f"{outdir}/data3", exist_ok=True)
    DISK5 = {"outro1", "outro2"}   # 0.131: Outro auf Diskette 5 (dort liegt auch der Endboss)
    DISK4 = {"szene5"}   # 0.139: Uebergang Tal -> Reaktor auf Diskette 4 (dort liegt 6-2, Diskette 5 ist voll)
    DISK3 = {"szene4"}   # 0.125: Absturzbild auf Diskette 3 (nach Ore Belt)          # 0.64: liegen auf Diskette 3 (Ordner data3), Diskette 2 ist voll
    DISK2 = {"szene1", "szene2", "szene3", "intro1", "intro2", "intro3", "intro4"}   # 0.98: Zwischensequenzen, 0.119: Intro auf Diskette 2 (Diskette 1 voll, Festplatte ist Pflicht)
    os.makedirs(f"{outdir}/data2", exist_ok=True)
    os.makedirs(f"{outdir}/data5", exist_ok=True)
    os.makedirs(f"{outdir}/data4", exist_ok=True)
    ddir = lambda n_: "data4" if n_ in DISK4 else "data5" if n_ in DISK5 else ("data3" if n_ in DISK3 else ("data2" if n_ in DISK2 else "data"))
    f8 = font8()
    open(f"{outdir}/font8.bin", "wb").write(f8)
    maxpk = 0
    pics = [("title", pic_title)] + [(n, globals()["pic_" + n]) for n, _ in INTRO + OUTRO + CUTS]
    previews = []
    for name, fn in pics:
        img = fn()
        planes, pal, idx = to_planes(img)
        pb = bytes(v for c in pal for v in c)
        blob = pack(planes, pb)
        open(f"{outdir}/{ddir(name)}/{name}.dat", "wb").write(blob)
        maxpk = max(maxpk, len(lzss.pack(planes)))
        previews.append(np.array(pal, np.uint8)[idx])
    # Animierte Introseiten: zweites Bild mit derselben Palette (im Spiel wechseln beide alle 8 Bilder)
    import gemintro
    for name, fn in ():                     # 0.72: keine Zweitbilder mehr (Diskette 1 voll)
        a, b = fn(), fn(alt=True)
        _, pal, idx = to_planes(np.vstack([a, b]), full_h=a.shape[0] * 2)
        pb = bytes(v for c in pal for v in c)
        for suf, part in (("", idx[:a.shape[0]]), ("b", idx[a.shape[0]:])):
            full = np.zeros((SCR_H, ROWB * 8), np.uint8)
            full[:part.shape[0], 16:16 + part.shape[1]] = part
            planes = b"".join(np.packbits((full >> p_) & 1, axis=1).tobytes() for p_ in range(NPL))
            open(f"{outdir}/data/{name}{suf}.dat", "wb").write(pack(planes, pb))
            maxpk = max(maxpk, len(lzss.pack(planes)))
    # 0.132: Outtakes (Diskette 5): Bild 0 + Palette + weitere Trickfilmbilder (gleiche Palette), je volle Seite
    import outtakes
    otinfo = []
    for name, fn, _t in outtakes.SCENES:
        frs = outtakes.frames(fn)
        h_ = frs[0].shape[0]
        _, pal, idx = to_planes(np.vstack(frs), full_h=h_ * len(frs))
        pb = bytes(v for c in pal for v in c)
        segs = []
        for k_ in range(len(frs)):
            full = np.zeros((SCR_H, ROWB * 8), np.uint8)
            full[:h_, 16:16 + idx.shape[1]] = idx[k_ * h_:(k_ + 1) * h_]
            segs.append(b"".join(np.packbits((full >> p_) & 1, axis=1).tobytes() for p_ in range(NPL)))
        blob = pack(segs[0], pb, *segs[1:])
        open(f"{outdir}/data5/{name}.dat", "wb").write(blob)
        otinfo.append((name, len(frs)))
        maxpk = max(maxpk, max(len(lzss.pack(sg)) for sg in segs))
        previews.append(np.array(pal, np.uint8)[idx[:h_]])
    # Abspann: 1 Plane, Zeilen zentriert, 16 Pixel Zeilenabstand, oben und unten ein Bildschirm leer
    # 0.160: zweimal - Disketten/Festplatte (data5/credits.dat) und CD32 (cd32/credits.dat, mkcd.sh legt ihn
    # auf der CD nach data5/)
    os.makedirs(f"{outdir}/cd32", exist_ok=True)
    for lines, cpath in ((credits_cd32(), f"{outdir}/cd32/credits.dat"), (CREDITS, f"{outdir}/data5/credits.dat")):
        H, cbytes = credit_roll(lines)
        open(cpath, "wb").write(pack(cbytes))
        maxpk = max(maxpk, len(lzss.pack(cbytes)))
        if cpath.endswith("cd32/credits.dat"):
            Hc, sizec = H, len(cbytes)
    with open(f"{outdir}/screens.i", "w") as f:
        f.write(f"SCR_H\tequ\t{SCR_H}\nSCR_ROWB\tequ\t{ROWB}\nSCR_PLANE\tequ\t{ROWB * SCR_H}\n")
        f.write("\tifd\tCD32\n")
        f.write(f"CRED_H\tequ\t{Hc}\nCRED_SIZE\tequ\t{sizec}\n")
        f.write("\telse\n")
        f.write(f"CRED_H\tequ\t{H}\nCRED_SIZE\tequ\t{len(cbytes)}\n")
        f.write("\tendif\n")
        # 0.62: der Abspann rollt aus dem (dann freien) Spielfeldpuffer pf1a - beliebig lang, spart Speicher
        assert max(sizec, len(cbytes)) + 64 <= 198656, "Abspann laenger als der Spielfeldpuffer"
        f.write(f"SCR_MAXPK\tequ\t{maxpk}\nSCRBUF\tequ\t{NPL * ROWB * SCR_H}\n")
    with open(f"{outdir}/screens_txt.i", "w") as f:
        for k, (n, lines_) in enumerate(INTRO + OUTRO + CUTS):
            f.write(f"txt_{n}:\n")
            for s in lines_:
                f.write(f"\tdc.b\t\"{s}\",0\n")
            f.write("\tdc.b\t-1\n\teven\n")
        for name, _ in pics:
            f.write(f"fn_{name}:\tdc.b\t\"PROGDIR:{ddir(name)}/{name}.dat\",0\n")
        f.write("fn_credits:\tdc.b\t\"PROGDIR:data5/credits.dat\",0\n\teven\n")
        for name, fn, lines_ in outtakes.SCENES:     # 0.132: Outtakes
            f.write(f"txt_{name}:\n")
            for s_ in lines_:
                assert "'" not in s_
                f.write(f"\tdc.b\t'{s_}',0\n")         # Anfuehrungszeichen im Text: in Hochkommas setzen
            f.write("\tdc.b\t-1\n")
            f.write(f"fn_{name}:\tdc.b\t\"PROGDIR:data5/{name}.dat\",0\n\teven\n")
        f.write("otpages:\n")
        for name, n_ in otinfo:
            f.write(f"\tdc.l\tfn_{name}\n\tdc.w\t{n_}\n\tdc.l\ttxt_{name}\n")
        f.write("\tdc.l\t0\n")
    return previews, maxpk


if __name__ == "__main__":
    prev, mp = build()
    W = 320
    sheet = np.zeros((sum(p.shape[0] + 4 for p in prev), W + 16 + 32, 3), np.uint8)
    y = 0
    for p in prev:
        sheet[y:y + p.shape[0], :p.shape[1]] = p
        y += p.shape[0] + 4
    Image.fromarray(sheet).save("/tmp/screens.png")
    print("max gepackt:", mp)
