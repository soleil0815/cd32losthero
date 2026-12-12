"""The Lost Hero - Gegner, Boss, Effekte (BOBs) und HUD mit Glyphen."""
import struct
import numpy as np
from math import sin, cos, pi
from PIL import Image, ImageDraw, ImageFont


def render(g, drawfn, w, h, ox=40, oy=30):
    """zeichnet mit dem Primitiv-Renderer, liefert rgb (h,w,3) und Maske"""
    res = []
    for bgc in (0.0, 0.5):
        g["C"][:] = bgc
        drawfn(ox, oy)
        res.append(g["C"].copy())
    op = np.all(np.abs(res[0] - res[1]) < 1e-6, axis=2)
    return res[0][oy:oy + h, ox:ox + w], op[oy:oy + h, ox:ox + w]


def build_objects(g):
    ell, cap, poly, begin, end, R = g["ell"], g["cap"], g["poly"], g["begin"], g["end"], g["R"]
    METAL, DARK, RED = g["METAL"], g["DARK"], g["RED"]
    BRONZE = R((26, 14, 8), (64, 36, 18), (112, 70, 34), (162, 112, 58), (214, 166, 98), (246, 214, 150))
    GOB = R((10, 28, 10), (28, 64, 24), (56, 108, 42), (100, 156, 66), (170, 208, 112))
    FIRE = R((120, 30, 10), (230, 90, 20), (255, 170, 60), (255, 240, 180))
    CRY = R((20, 70, 140), (60, 150, 230), (160, 230, 255), (240, 255, 255))
    HEART = R((90, 10, 20), (200, 30, 40), (255, 90, 90), (255, 200, 200))
    objs = {}

    # ---------- Kaefer 32x24 (Blick nach links) ----------
    def beetle(ph):
        def d(X, Y):
            begin()
            for i, lx in enumerate((10, 16, 22)):
                a = sin(ph * pi + i * 1.7) * 2.5
                cap(X + lx, Y + 14, X + lx - 4 + a, Y + 22, 1.2, DARK)
            ell(X + 17, Y + 11, 12, 8, BRONZE, edge=True, seams=6)
            ell(X + 6, Y + 14, 4.8, 4.2, BRONZE, edge=True, bias=-0.1)
            cap(X + 3, Y + 16, X + 0.5, Y + 19, 1.0, DARK)
            ell(X + 4.5, Y + 12.5, 1.2, 1.2, RED, emis=True)
            for i, lx in enumerate((12, 18, 24)):
                a = sin(ph * pi + i * 1.7 + 1) * 2.5
                cap(X + lx, Y + 15, X + lx + 2 + a, Y + 22.5, 1.3, BRONZE)
            end()
        return d
    objs["BEETLE"] = (32, 24, [beetle(0), beetle(1)], True)

    # ---------- Goblin 32x32 ----------
    def goblin(ph):
        def d(X, Y):
            begin()
            s = sin(ph * pi)
            cap(X + 17, Y + 21, X + 14 - 3 * s, Y + 30, 2.0, GOB, bias=-0.2)
            cap(X + 19, Y + 21, X + 21 + 3 * s, Y + 30, 2.2, GOB)
            ell(X + 14 - 3 * s, Y + 30.5, 2.6, 1.3, DARK); ell(X + 21 + 3 * s, Y + 30.5, 2.6, 1.3, DARK)
            cap(X + 18, Y + 13, X + 9, Y + 19, 1.8, GOB, bias=-0.2)
            ell(X + 19, Y + 17, 6.0, 6.8, GOB, edge=True)
            poly([(X + 9, Y + 8), (X + 2, Y + 3), (X + 8, Y + 11)], GOB, lambda A, B: 0.8 + 0 * A)
            poly([(X + 16, Y + 6), (X + 22, Y + 1), (X + 17, Y + 10)], GOB, lambda A, B: 0.5 + 0 * A)
            ell(X + 12, Y + 9, 5.2, 4.8, GOB, edge=True)
            ell(X + 9.5, Y + 8.5, 1.3, 1.1, RED, emis=True)
            cap(X + 8, Y + 12, X + 11, Y + 12.5, 0.7, DARK)
            cap(X + 19, Y + 14, X + 9 + 2 * s, Y + 21, 2.0, GOB)
            cap(X + 9 + 2 * s, Y + 21, X + 6 + 2 * s, Y + 22, 1.0, DARK)
            end()
        return d
    objs["GOBLIN"] = (32, 32, [goblin(0), goblin(1)], True)

    # ---------- Rotor-Drohne 32x24 ----------
    def drone(ph):
        def d(X, Y):
            begin()
            cap(X + 16, Y + 12, X + 6, Y + 6, 1.2, DARK); cap(X + 16, Y + 12, X + 26, Y + 6, 1.2, DARK)
            rw = 6.5 if ph == 0 else 3.0
            ell(X + 6, Y + 4.5, rw, 1.3, METAL); ell(X + 26, Y + 4.5, rw, 1.3, METAL)
            cap(X + 13, Y + 18, X + 11, Y + 22, 1.1, BRONZE); cap(X + 19, Y + 18, X + 21, Y + 22, 1.1, BRONZE)
            ell(X + 16, Y + 13, 7, 6, METAL, edge=True)
            ell(X + 16, Y + 10, 6, 2.5, BRONZE, edge=True)
            ell(X + 13, Y + 14, 2.4, 2.4, RED, emis=True)
            end()
        return d
    objs["DRONE"] = (32, 24, [drone(0), drone(1)], False)

    # ---------- Explosion 32x32 ----------
    EXP = R((40, 20, 30), (100, 34, 26), (210, 70, 20), (255, 150, 40), (255, 225, 110), (255, 255, 235))

    def expl(k):
        def d(X, Y):
            rng = np.random.default_rng(k + 3)
            n = g["vnoise"](g["H"], g["W"], 3, 3, 40 + k)
            r = [6, 11, 14, 13][k]
            dd = np.hypot(g["XX"] + .5 - (X + 16), g["YY"] + .5 - (Y + 16)) + (n - 0.5) * 7
            m = dd < r
            t = np.clip(1 - dd / r, 0, 1) ** 0.8 * [1.0, 1.0, 0.8, 0.45][k]
            col = g["ramp"](EXP, t, g["B"])
            if k >= 2:
                sm = m & (dd > r * 0.55) & (g["B"] > 0.35)
                col[sm] = EXP[0]
            g["C"][m] = col[m]
            for _ in range(6 + 3 * k):
                a = rng.uniform(0, 2 * pi); rr = rng.uniform(r * 0.7, min(15, r + 4))
                yy, xx = int(Y + 16 + sin(a) * rr), int(X + 16 + cos(a) * rr)
                g["C"][yy, xx] = (1, 0.85, 0.4)
        return d
    objs["EXPL"] = (32, 32, [expl(k) for k in range(4)], False)

    # ---------- Boss: Bronze-Insekt 80x64 ----------
    def boss(open_):
        def d(X, Y):
            begin()
            for lx, fx in ((40, 34), (50, 50), (60, 66)):
                cap(X + lx, Y + 46, X + fx - 4, Y + 52, 2.6, BRONZE * 0.55)
                cap(X + fx - 4, Y + 52, X + fx - 8, Y + 63, 2.0, BRONZE * 0.55)
            seg = [(64, 46, 9), (71, 38, 8), (75, 29, 7.5), (74, 20, 7), (69, 12, 6.5), (61, 7, 6), (52, 6, 5.5)]
            for x_, y_, r_ in seg:
                ell(X + x_, Y + y_, r_, r_ * 0.9, BRONZE, edge=True)
            poly([(X + 48, Y + 4), (X + 40, Y + 10), (X + 47, Y + 9)], RED, lambda A, B: 0.7 + 0 * A)
            ell(X + 47, Y + 42, 18, 12, BRONZE, edge=True, seams=7)
            ell(X + 26, Y + 38, 11, 9.5, BRONZE, edge=True, bias=0.05)
            for ex, ey in ((19, 34), (23, 31)):
                ell(X + ex, Y + ey, 1.8, 1.8, RED, emis=True)
            cap(X + 14, Y + 30, X + 10, Y + 20, 0.8, DARK); cap(X + 16, Y + 29, X + 15, Y + 18, 0.8, DARK)
            # Scherenarme
            for cy, sgn in ((28, -1), (46, 1)):
                cap(X + 26, Y + 40, X + 14, Y + cy, 3.2, BRONZE, edge=True)
                o = 6 if open_ else 1.5
                poly([(X + 15, Y + cy - 3), (X + 1, Y + cy - 3 - o), (X + 6, Y + cy + 1)], BRONZE, lambda A, B: 0.85 + 0 * A)
                poly([(X + 15, Y + cy + 3), (X + 1, Y + cy + 3 + o), (X + 6, Y + cy - 1)], BRONZE, lambda A, B: 0.45 + 0 * A)
                ell(X + 15, Y + cy, 4.5, 4.5, BRONZE, edge=True)
            for lx, fx in ((36, 26), (46, 44), (56, 60)):
                cap(X + lx, Y + 50, X + fx - 3, Y + 54, 2.8, BRONZE, edge=True)
                cap(X + fx - 3, Y + 54, X + fx - 6, Y + 63, 2.2, BRONZE, edge=True)
            if open_:
                ell(X + 6, Y + 37, 2.6, 2.6, FIRE, emis=True)
            end()
        return d
    objs["BOSS"] = (80, 64, [boss(False), boss(True)], False)

    def fireball(X, Y):
        begin(); ell(X + 8, Y + 8, 5.5, 5.5, FIRE, emis=True); end((0.4, 0.08, 0.02))
    objs["FIRE"] = (16, 16, [fireball], False)

    def crystal(X, Y):
        begin()
        poly([(X + 8, Y + 1), (X + 3, Y + 8), (X + 8, Y + 15)], CRY, lambda A, B: 0.9 + 0 * A)
        poly([(X + 8, Y + 1), (X + 13, Y + 8), (X + 8, Y + 15)], CRY, lambda A, B: 0.45 + 0 * A)
        end((0.02, 0.05, 0.15))
    objs["CRYSTAL"] = (16, 16, [crystal], False)

    def heart(X, Y):
        begin()
        ell(X + 5.5, Y + 6, 4, 4, HEART, edge=True); ell(X + 10.5, Y + 6, 4, 4, HEART, edge=True)
        poly([(X + 1.6, Y + 7.5), (X + 14.4, Y + 7.5), (X + 8, Y + 14.5)], HEART, lambda A, B: 0.6 + 0 * A)
        end((0.2, 0, 0.05))
    objs["HEART"] = (16, 16, [heart], False)

    STEEL = R((8, 12, 28), (26, 36, 66), (54, 72, 112), (96, 118, 160), (160, 178, 212), (232, 238, 255))
    GLASS = R((10, 60, 90), (40, 160, 220), (170, 240, 255))

    def oneup(X, Y):
        begin()
        ell(X + 8, Y + 8, 6.6, 6.8, STEEL, edge=True)
        cap(X + 4, Y + 7, X + 13, Y + 7, 1.6, GLASS, emis=True)
        ell(X + 9, Y + 11, 2.6, 2.0, R((214, 150, 112), (214, 150, 112)))
        end((0.02, 0.02, 0.1))
    objs["ONEUP"] = (16, 16, [oneup], False)

    WGREEN = R((10, 50, 20), (40, 150, 60), (120, 230, 120), (220, 255, 210))

    def weapon(X, Y):
        begin()
        cap(X + 3, Y + 8, X + 13, Y + 8, 5.2, FIRE, edge=True)
        cap(X + 6.5, Y + 4.5, X + 6.5, Y + 11.5, 1.3, WGREEN, emis=True)
        ell(X + 8.5, Y + 6, 2.3, 1.8, WGREEN, emis=True)
        end((0.1, 0.02, 0.0))
    objs["WEAPON"] = (16, 16, [weapon], False)

    frames = []   # (name, w, h, rgb, mask)
    for name, (w, h, fns, mirror) in objs.items():
        rend = [render(g, fn, w, h) for fn in fns]
        if mirror:
            for i, (c, m) in enumerate(rend):
                frames.append((f"{name}_L{i}", w, h, c, m))
            for i, (c, m) in enumerate(rend):
                frames.append((f"{name}_R{i}", w, h, c[:, ::-1], m[:, ::-1]))
        else:
            for i, (c, m) in enumerate(rend):
                frames.append((f"{name}_{i}", w, h, c, m))
    # Boss-Trefferblitz: alle Pixel hell
    c, m = [(f[3], f[4]) for f in frames if f[0] == "BOSS_0"][0]
    frames.append(("BOSS_2", 80, 64, np.where(m[..., None], np.array([1.0, 0.95, 0.85]), 0), m))
    return frames


def bob_bytes(idx, mask, w, h):
    """interleaved: je Zeile 4 Planes, Breite w+16 (Leerwort fuer Verschiebung)"""
    W2 = w + 16
    full = np.zeros((h, W2), np.uint8); full[:, :w] = idx
    fm = np.zeros((h, W2), np.uint8); fm[:, :w] = mask
    data = bytearray(); msk = bytearray()
    for y in range(h):
        mrow = np.packbits(fm[y]).tobytes()
        for p in range(4):
            data += np.packbits((full[y] >> p) & 1).tobytes()
            msk += mrow
    return bytes(data), bytes(msk), W2 // 16


# ----------------------------------------------------------------------------
# HUD mit austauschbaren Glyphen (Ziffern, Energie, Meldungen)
# ----------------------------------------------------------------------------
# 0.63: HUD unten am Bildrand wie bei den Arcade-Klassikern (soleil0815s Vorlage): grosse hohe Ziffern mit Verlauf,
# kleine rote Beschriftungen darueber, Helm x Leben, Superwaffen als Symbole, Energiebalken rot -> gelb -> gruen.
# Alle Felder byte-genau (Zellen 8 Pixel breit). Zeilen: 0 Trennlinie, 1-5 Beschriftung/Kristalle, 6-19 Ziffern.
LIVES_X = 24                   # 2 hohe Ziffern (Helm und x davor)
SCORE_X = 48                   # 7 hohe Ziffern
CRY_X = 80                     # 3 kleine Ziffern in der Beschriftungszeile (Kristall davor)
MSG_X, MSG_W = 112, 80         # Meldungsfeld
BOMB_X = 192                   # 3 Bombensymbole
EN_X = 224                     # 12 Energiesegmente
DIGY, DIGH = 6, 14             # hohe Zellen
SMY, SMH = 1, 5                # kleine Zellen (Kristalle)
MSGY = 9                       # Meldungen (8 Zeilen)
CELL = DIGH * 8                # Bytes je hoher Zelle (8 Planes)
G_DIG, G_ENON, G_ENOFF, G_BOMB, G_NOBOMB, G_X = 0, 10, 22, 23, 24, 25
NGLYPH = 26


_HUD_VAR = ["", "STAGE CLEAR!", "GAME OVER", "BOSS!", "SKY RAID", "", "", "", "",
            "HERO DOWN!", "FULL ENERGY", "EXTRA LIFE!", "SATELLITE!", "PLASMA UP!", "LASER UP!", "WAVE GUN!", "REBOUND!", "FOUNDRY", "FORMATION!", "LOADING...", "HIT MOUTH!", "CRYSTALS!", "PERFECT!", "NEED DISK 1", "NEED DISK 2", "MOVE AWAY!", "JUMP!", "SHOOT CORE!", "FIND GAP!", "DEEP LAB", "POD ONLINE!", "POD UPGRADE", "SHIELD ON!", "AMBUSH!", "ALARM!", "RUN!", "GUARDIAN!", "COLLAPSE!",
            "ORE BELT", "NEED DISK 3", "BREAK FREE!", "ROCK STORM!",       # 0.59: 38-41
            "MISSILES!",                                                   # 0.62: 42
            "ALARM OFF!",                                                  # 0.65: 43
            "WARNING!", "BOMB +1", "SECRET ROOM!",
            "WELL DONE!",
            "SUPER JUMP!", "AIR DASH!", "ROLL BALL!", "GRAPPLE!", "AEGIS SKIN!", "CHAIN BOLT!",
            "SEALED!", "SHORTCUT!",      # 0.95: 54-55 Schott-Tuer
            "\x01", "\x02",              # 0.97: 56-57 Lebensbalken des Bosses (voll / leer)
            "ARMORED!",                   # 0.97: 58 Panzer getroffen - jetzt nicht verwundbar
            "PAUSED",                     # 0.98: 59 Pause
            "NAV DOWN!",                  # 0.98: 60 Level 2: Navigation ausgefallen (keine Pfeile mehr)
            "ALL FOUND!",                 # 0.98: 61
            ">> GO >>", "<< GO <<", "GO UP!", "GO DOWN!", "NEED CARD!", "KEY CARD!", "POWER OFF!", "FIRE OFF!",
            "100 GEMS!", "3/4 FOUND!", "AEGIS CELL!", "BEAM READY!", "ENERGY UP!", "AEGIS FULL!", "GO UNDER!", "THE VALLEY", "WEAPONS!",
            "NEED NODES", "NEED RUNE!", "RUNES 1/3", "RUNES 2/3", "RUNES 3/3",
            "QUIT?<NO>", "QUIT?<YES>",
            "WRONG RUNE", "REACTOR", "NEXUS CORE",
            "NODES 1/3", "NODES 2/3", "NODES 3/3", "SEALED",
            "SHIELD!",
            "MUSIC <ON>", "MUSIC<OFF>",
            "TAKE COVER!", "JUMP ON!"]   # 0.164x: 96/97 Koloss - Deckung unter dem Podest / aufs Podest   # 0.160: 94/95 CD32 - Musik an/aus (Pause, S-Taste)   # 0.140: 93 grosser Bossangriff - Schild an (oder ausweichen)   # 0.138: 89-92 Knoten-Zaehler und geschlossenes Tor in 7-x   # 0.132: 87/88 Namen von 7-1 und 7-2   # 0.128: 86 falsch eingesetzt   # 0.127: 84/85 ESC-Abfrage (soleil0815: "ob ich das Spiel beenden will")   # 0.127: 79-83 Tal (Luke, Sockel, Runensteine)   # 0.125: 74 Geheimraum - mehr Energie, 75 Aegis-Station (0.164s) (0.164: Erfolge entfernt)   # 0.115: 72-73   # 0.109 (soleil0815): 70-71 - wofuer es das Extraleben gibt   # 0.106: Bilanz jetzt gross in der Bildmitte (panel.s) - 70-72 entfallen   # 0.99: 66-68 Labor   # 0.98: 62-65 Hinweispfeil                 # 0.98: 61 alle Kristalle      # 0.93: 48-53 Faehigkeiten                                                   # 0.89b: 47 Ausgang (nach dem Boss)                                                    # 0.74: 44 Boss-Ankuendigung                                                  # 0.65: 43


def build_hud(quantize):
    """0.63: HUD-Leiste unten (320 x 20). Rueckgabe: Grundbild (Indizes 64..), Palette, Zellen (hoch + klein), Meldungen."""
    W, H = 320, 20
    VAR = _HUD_VAR
    font = ImageFont.load_default(size=8)
    BG0, BG1 = np.array([0.02, 0.03, 0.16]), np.array([0.01, 0.01, 0.07])      # tiefes Blau wie in der Vorlage

    def base_bg(n=W):
        out = np.zeros((H, n, 3))
        for y in range(H):
            out[y] = BG0 + (BG1 - BG0) * (y / H)
        out[0] = (0.55, 0.62, 0.95); out[1] = (0.10, 0.12, 0.40)            # helle Trennkante oben
        return out

    GRAD = [(1.0, 0.97, 0.60), (1.0, 0.92, 0.42), (1.0, 0.84, 0.28), (1.0, 0.74, 0.20), (1.0, 0.62, 0.14), (1.0, 0.50, 0.10),
            (0.98, 0.38, 0.08), (0.92, 0.26, 0.06), (0.84, 0.16, 0.06), (0.74, 0.10, 0.06), (0.62, 0.06, 0.06), (0.50, 0.04, 0.06)]
    EDGE = (0.10, 0.01, 0.03)
    CYAN = [(0.85, 1.0, 1.0), (0.55, 0.92, 1.0), (0.35, 0.80, 1.0), (0.22, 0.60, 0.95), (0.14, 0.42, 0.85)]
    LABEL = (0.95, 0.20, 0.22)

    # hohe Ziffern: schmale fette Schrift, 7 x 14, senkrechter Verlauf gelb -> orange -> rot, dunkle Kontur
    tall = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf", 17)

    def tall_glyph(ch):
        im = Image.new("L", (16, 24), 0)
        d = ImageDraw.Draw(im); d.fontmode = "1"
        d.text((1, -3), ch, font=tall, fill=255)
        m = np.array(im) > 0
        ys, xs = np.where(m)
        m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        out = np.zeros((DIGH, 8), bool)
        h, w = m.shape
        if h > DIGH:                                   # auf 14 Zeilen bringen
            idx = (np.arange(DIGH) * h / DIGH).astype(int)
            m = m[idx]; h = DIGH
        if w > 7:
            idx = (np.arange(7) * w / 7).astype(int)
            m = m[:, idx]; w = 7
        oy = DIGH - h; ox = (7 - w) // 2
        out[oy:oy + h, ox:ox + w] = m
        return out

    def put_tall(arr, x, mask, grad=GRAD):
        g = np.array(grad)
        for j in range(DIGH):
            for i in range(8):
                if mask[j, i]:
                    arr[DIGY + j, x + i] = g[min(len(g) - 1, j * len(g) // DIGH)]
        pm = np.pad(mask, 1)
        ring = (pm[:-2, 1:-1] | pm[2:, 1:-1] | pm[1:-1, :-2] | pm[1:-1, 2:]) & ~mask
        for j in range(DIGH):
            for i in range(8):
                if ring[j, i]:
                    arr[DIGY + j, x + i] = EDGE

    # winzige Pixelschrift fuer Beschriftungen (3 x 5)
    TINY = {"S": ["###", "#..", "###", "..#", "###"], "C": ["###", "#..", "#..", "#..", "###"], "O": ["###", "#.#", "#.#", "#.#", "###"],
            "R": ["##.", "#.#", "##.", "#.#", "#.#"], "E": ["###", "#..", "##.", "#..", "###"], "N": ["#.#", "###", "###", "#.#", "#.#"],
            "G": ["###", "#..", "#.#", "#.#", "###"], "Y": ["#.#", "#.#", "###", ".#.", ".#."], "L": ["#..", "#..", "#..", "#..", "###"],
            "I": ["###", ".#.", ".#.", ".#.", "###"], "V": ["#.#", "#.#", "#.#", "#.#", ".#."], "B": ["##.", "#.#", "##.", "#.#", "##."],
            "M": ["#.#", "###", "###", "#.#", "#.#"], " ": ["...", "...", "...", "...", "..."],
            "0": ["###", "#.#", "#.#", "#.#", "###"], "1": [".#.", "##.", ".#.", ".#.", "###"], "2": ["###", "..#", "###", "#..", "###"],
            "3": ["###", "..#", ".##", "..#", "###"], "4": ["#.#", "#.#", "###", "..#", "..#"], "5": ["###", "#..", "###", "..#", "###"],
            "6": ["###", "#..", "###", "#.#", "###"], "7": ["###", "..#", "..#", ".#.", ".#."], "8": ["###", "#.#", "###", "#.#", "###"],
            "9": ["###", "#.#", "###", "..#", "###"]}

    def tiny(arr, x, y, s, col, gradcol=None):
        for k, ch in enumerate(s):
            for j, row in enumerate(TINY[ch]):
                for i, c in enumerate(row):
                    if c == "#":
                        arr[y + j, x + k * 4 + i] = gradcol[j] if gradcol else col

    def icon(arr, x, y, rows, cols):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != ".":
                    arr[y + j, x + i] = cols[ch]

    ICOL = {"o": EDGE, "S": (0.75, 0.80, 0.95), "s": (0.45, 0.50, 0.70), "C": (0.3, 0.9, 1.0), "W": (1, 1, 1),
            "R": (0.95, 0.25, 0.12), "r": (0.60, 0.08, 0.06), "Y": (1, 0.9, 0.3), "D": (0.12, 0.45, 0.85), "K": (0.18, 0.18, 0.30),
            "k": (0.10, 0.10, 0.18), "G": (0.42, 0.52, 0.26), "g": (0.24, 0.32, 0.14)}
    # 0.65: Helm des Helden als kleines Portraet (Visier, Glanz, Kinnschutz, Antenne) und Bomben als
    # Handgranaten mit Bügel und Zugring (vorher wirkten sie wie Kirschen)
    HELM = ["......o.........", ".....oYo........", "...ooooooo......", "..oSWWSSSSo.....", ".oSWSSSSSSso....", ".oSSSSSSSSso....",
            "oCCCCCCCWSsso...", "oCWCCCCCCSsso...", "oCCCCCCCCSsso...", "osSSSSSSSssso...", ".osSKKKKSsso.....", ".ossKoKoKsso....",
            "..ossssssoo.....", "...oooooo......."]
    BOMB = [".....oo.", "...ooYYo", "..oKo..o", "..oKKo..", ".ooooooo", "oGWGGGGo", "oGGgGgGo", "oGgGgGgo", "oGGgGgGo",
            "oGgGgGgo", "ogGGGGgo", ".oggggo.", "..oooo..", "........"]
    BOMBOFF = ["........", "........", "...o....", "..oKo...", ".ooooooo", "oKKKKKKo", "oKkKkKKo", "oKKkKkKo", "oKkKkKKo",
               "oKKkKkKo", "oKKKKKKo", ".oKKKKo.", "..oooo..", "........"]
    GEM = ["..oo..", ".oWCo.", "oCCCDo", ".oCDo.", "..oo.."]

    hud = base_bg()
    # 0.65: Helm-Portraet 20 x 18 ueber die ganze Leistenhoehe (Kuppel schattiert, Visier mit Verlauf und Glanz)
    yy_, xx_ = np.mgrid[0:18, 0:20]
    cx_, cy_ = 8.0, 9.2
    d_ = np.hypot((xx_ - cx_) / 7.8, (yy_ - cy_) / 8.4)
    dome = d_ <= 1.0
    lit = np.clip(0.65 - ((xx_ - cx_) * 0.55 + (yy_ - cy_) * 0.8) / 9.0, 0, 1)
    STEEL_ = [(0.10, 0.11, 0.18), (0.22, 0.25, 0.36), (0.40, 0.45, 0.60), (0.66, 0.72, 0.86), (0.92, 0.95, 1.0)]
    vis = dome & (yy_ >= 7) & (yy_ <= 11) & (xx_ >= 3)
    chin = dome & (yy_ >= 13)
    for y in range(18):
        for x in range(20):
            if not dome[y, x]:
                continue
            t = lit[y, x]
            if chin[y, x]:
                t *= 0.6
            c = STEEL_[min(4, int(t * 4.99))]
            if vis[y, x]:
                k = (x - 3) / 16
                c = (0.10 + 0.5 * (1 - k) * (y < 9), 0.55 + 0.40 * (1 - k), 0.85 + 0.15 * (1 - k))
            hud[1 + y, x] = c
    ring = dome & ~(np.pad(dome, 1)[2:, 1:-1] & np.pad(dome, 1)[:-2, 1:-1] & np.pad(dome, 1)[1:-1, 2:] & np.pad(dome, 1)[1:-1, :-2])
    hud[1:19, 0:20][ring] = EDGE
    vrow = vis.any(1)
    hud[1 + 6, 3:16][dome[6, 3:16]] = EDGE; hud[1 + 12, 3:16][dome[12, 3:16]] = EDGE   # Visierrahmen
    hud[1 + 8, 4:7] = (1, 1, 1)                                                 # Glanz auf dem Visier
    hud[1 + 2, 5:7] = (1, 1, 1); hud[1 + 3, 4] = (0.9, 0.95, 1)                 # Glanz auf der Kuppel
    for x in (5, 8, 11):
        hud[1 + 15, x] = EDGE                                                   # Luftschlitze
    hud[1 + 0, 12] = (1, 0.85, 0.3)                                             # Antennenlicht
    tiny(hud, SCORE_X, SMY, "SCORE", LABEL)
    icon(hud, CRY_X - 7, SMY, GEM, ICOL)
    tiny(hud, BOMB_X, SMY, "BOMBS", LABEL)
    BIGBOMB = ["..........oo....", "........ooYYo...", ".......oKo..o...", "......oKKo......", "....oooooooo....",
               "...oGWWGGGGGo...", "..oGWGGgGgGGGo..", "..oGGGgGgGgGGo..", "..oGgGgGgGgGgo..", "..oGGgGgGgGgGo..",
               "..ogGgGgGgGggo..", "...oggGgGgggo...", "....oggggggo....", ".....oooooo....."]
    assert all(len(r_) == 16 for r_ in BIGBOMB)
    icon(hud, BOMB_X, DIGY, BIGBOMB, ICOL)
    tiny(hud, EN_X, SMY, "ENERGY", LABEL)

    # Zellen: hohe Ziffern 0-9, Energie an (12 Farben), aus, Bombe an/aus, Malzeichen
    cells = []
    for dgt in "0123456789":
        a = base_bg(8); put_tall(a, 0, tall_glyph(dgt)); cells.append(a)
    for k in range(12):                                     # Segmentfarbe wandert von rot ueber gelb nach gruen
        t = k / 11
        col = np.array((1.0, 0.18 + 0.82 * min(1, t * 2), 0.10)) if t < 0.5 else np.array((1.0 - (t - 0.5) * 1.6, 1.0, 0.12 + 0.2 * (t - 0.5)))
        a = base_bg(8)
        for j in range(2, 12):
            tt = 1 - abs(j - 5) / 7
            a[DIGY + j, 1:7] = np.clip(col * (0.45 + 0.55 * tt), 0, 1)
        a[DIGY + 3, 2:6] = np.clip(col * 0.4 + 0.6, 0, 1)                # Glanz
        a[DIGY + 1, 1:7] = EDGE; a[DIGY + 12, 1:7] = EDGE
        a[DIGY + 2:DIGY + 12, 0] = EDGE; a[DIGY + 2:DIGY + 12, 7] = EDGE
        cells.append(a)
    a = base_bg(8)
    a[DIGY + 1:DIGY + 13, 0:8] = (0.04, 0.05, 0.14)
    for j in range(2, 12):
        a[DIGY + j, 1:7] = (0.16, 0.12, 0.26)
    cells.append(a)
    for rows in (BOMB, BOMBOFF):
        a = base_bg(8); icon(a, 0, DIGY, rows, ICOL); cells.append(a)
    a = base_bg(8)
    xm = np.zeros((DIGH, 8), bool)
    for k in range(5):
        xm[6 + k, 1 + k] = xm[6 + k, 5 - k] = True
    put_tall(a, 0, xm); cells.append(a)
    assert len(cells) == NGLYPH
    small = []
    for dgt in "0123456789":                                # kleine Ziffern fuer die Kristalle (cyan)
        a = base_bg(8); tiny(a, 2, SMY, dgt, None, CYAN); small.append(a)

    def msgimg(v):                   # 0.65: klare 5x7-Pixelschrift mit Schlagschatten (vorher unscharf)
        import pixfont
        a = base_bg(MSG_W)
        if v:
            m = np.zeros((H, MSG_W), bool)
            m[MSGY:MSGY + 8] = pixfont.text_mask(v, MSG_W)
            sh = np.zeros_like(m)
            sh[1:, 1:] = m[:-1, :-1]
            sh[:, 1:] |= m[:, :-1]
            a[sh & ~m] = EDGE
            ys = np.mgrid[0:H, 0:MSG_W][0]
            k = np.clip(ys[m] - MSGY, 0, 6)
            a[m] = np.array([(1.0, 1.0, 1.0), (0.80, 1.0, 1.0), (0.60, 0.96, 1.0), (0.45, 0.88, 1.0), (0.36, 0.78, 1.0),
                             (0.28, 0.66, 0.96), (0.22, 0.54, 0.90)])[k]
        return a
    msgsrc = [msgimg(v) for v in VAR]

    # alles gemeinsam auf 63 Farben bringen
    blocks = [hud] + cells + small + msgsrc
    C = np.concatenate([b_.reshape(-1, 3) for b_ in blocks])[:, None, :]
    idx, pal = quantize(C, np.ones(C.shape[:2], bool), 63)
    idx = (idx[:, 0].astype(int) - 1 + 64).astype(np.uint8)
    pos = 0
    out = []
    for b_ in blocks:
        n_ = b_.shape[0] * b_.shape[1]
        out.append(idx[pos:pos + n_].reshape(b_.shape[:2])); pos += n_
    main = out[0]
    ci = out[1:1 + NGLYPH]; si = out[1 + NGLYPH:1 + NGLYPH + 10]; mi = out[1 + NGLYPH + 10:]

    def gbytes(block):               # Zeilen x 8 Planes x (Breite/8) Bytes
        o = bytearray()
        for y in range(block.shape[0]):
            for p in range(8):
                o += np.packbits((block[y] >> p) & 1).tobytes()
        return bytes(o)
    # Startzustand: Score 0000000, Leben 03, Bomben 3, Energie voll, Kristalle 000
    for i in range(7):
        main[DIGY:DIGY + DIGH, SCORE_X + 8 * i:SCORE_X + 8 * i + 8] = ci[0][DIGY:DIGY + DIGH]
    main[DIGY:DIGY + DIGH, LIVES_X - 8:LIVES_X] = ci[G_X][DIGY:DIGY + DIGH]
    main[DIGY:DIGY + DIGH, LIVES_X:LIVES_X + 8] = ci[0][DIGY:DIGY + DIGH]
    main[DIGY:DIGY + DIGH, LIVES_X + 8:LIVES_X + 16] = ci[3][DIGY:DIGY + DIGH]
    # 0.89b (soleil0815: "Bombe groesser, daneben die Zahl x1, x2, x3"): grosse Granate + x fest, nur die Ziffer wechselt
    main[DIGY:DIGY + DIGH, BOMB_X + 16:BOMB_X + 24] = ci[G_X][DIGY:DIGY + DIGH]
    main[DIGY:DIGY + DIGH, BOMB_X + 24:BOMB_X + 32] = ci[3][DIGY:DIGY + DIGH]
    for i in range(12):
        main[DIGY:DIGY + DIGH, EN_X + 8 * i:EN_X + 8 * i + 8] = ci[G_ENON + i][DIGY:DIGY + DIGH]
    for i in range(3):
        main[SMY:SMY + SMH, CRY_X + 8 * i:CRY_X + 8 * i + 8] = si[0][SMY:SMY + SMH]
    glyphs = b"".join(gbytes(c[DIGY:DIGY + DIGH]) for c in ci) + b"".join(gbytes(c[SMY:SMY + SMH]) for c in si)
    msgs = b"".join(gbytes(m_[MSGY:MSGY + 8]) for m_ in mi)
    return main, pal, glyphs, msgs