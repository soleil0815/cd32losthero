#!/usr/bin/env python3
"""The Lost Hero - Titel- und Introbilder im Manga-/Anime-Stil.

Alles wird als Vektorzeichnung in 4-facher Groesse gemalt (PIL) und dann verkleinert:
dicke Tuschekonturen, flaechige Farben mit harten Schattenkanten (Cel-Shading), Rasterpunkte,
Tempolinien und Bildfelder (Panels) wie auf einer Comicseite. Eigene Figuren, nichts ist abgezeichnet.
Die Funktionen liefern RGB-Bilder 0..1, screens.to_planes macht daraus 29 Farben.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SS = 4
INK = (10, 8, 22)

# Farben der Ruestung (wie im Spiel: Stahl, Cyan-Visier, Orange)
ST_L, ST_M, ST_D, ST_K = (196, 206, 226), (118, 130, 162), (62, 70, 104), (30, 32, 58)
OR_L, OR_M, OR_D = (255, 196, 90), (240, 128, 40), (150, 62, 30)
CY_L, CY_M, CY_D = (210, 255, 255), (60, 220, 240), (16, 110, 150)


class Cv:
    def __init__(self, W, H, bg=(0, 0, 0)):
        self.W, self.H = W, H
        self.im = Image.new("RGB", (W * SS, H * SS), bg)
        self.d = ImageDraw.Draw(self.im)

    def _p(self, pts):
        return [(x * SS, y * SS) for x, y in pts]

    def poly(self, pts, fill, ink=1.6, inkcol=INK):
        p = self._p(pts)
        self.d.polygon(p, fill=fill)
        if ink:
            self.d.line(p + [p[0], p[1]], fill=inkcol, width=max(1, int(ink * SS)), joint="curve")

    def line(self, pts, col=INK, w=1.6):
        self.d.line(self._p(pts), fill=col, width=max(1, int(w * SS)), joint="curve")

    def ell(self, cx, cy, rx, ry, fill, ink=1.6, inkcol=INK):
        box = [(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS]
        self.d.ellipse(box, fill=fill, outline=inkcol if ink else None, width=max(1, int(ink * SS)) if ink else 0)

    def clip(self, base, fn):
        """fn(cv2) malt auf eine Kopie; uebernommen wird nur, was innerhalb des Vielecks base liegt"""
        m = Image.new("L", self.im.size, 0)
        ImageDraw.Draw(m).polygon(self._p(base), fill=255)
        c2 = Cv(self.W, self.H); c2.im = self.im.copy(); c2.d = ImageDraw.Draw(c2.im)
        fn(c2)
        self.im.paste(c2.im, (0, 0), m)
        self.d = ImageDraw.Draw(self.im)

    def clip_ell(self, cx, cy, rx, ry, fn):
        m = Image.new("L", self.im.size, 0)
        ImageDraw.Draw(m).ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], fill=255)
        c2 = Cv(self.W, self.H); c2.im = self.im.copy(); c2.d = ImageDraw.Draw(c2.im)
        fn(c2)
        self.im.paste(c2.im, (0, 0), m)
        self.d = ImageDraw.Draw(self.im)

    def vgrad(self, y0, y1, stops, x0=0, x1=None):
        x1 = self.W if x1 is None else x1
        for y in range(int(y0 * SS), int(y1 * SS)):
            t = (y / SS - y0) / max(1e-6, (y1 - y0))
            c = tuple(int(np.interp(t, [s[0] for s in stops], [s[1][k] for s in stops])) for k in range(3))
            self.d.line([(x0 * SS, y), (x1 * SS, y)], fill=c)

    def speed(self, fx, fy, n, r0, r1, col, seed=1, wmax=2.2, a0=0.0, a1=2 * math.pi):
        """Tempolinien: schmale Keile, die auf den Punkt (fx, fy) zulaufen"""
        rng = np.random.default_rng(seed)
        for _ in range(n):
            a = rng.uniform(a0, a1); w = rng.uniform(0.3, wmax) / max(r1, 1) ; s = rng.uniform(r0, r0 + (r1 - r0) * 0.5)
            p = [(fx + math.cos(a) * s, fy + math.sin(a) * s),
                 (fx + math.cos(a - w) * r1, fy + math.sin(a - w) * r1),
                 (fx + math.cos(a + w) * r1, fy + math.sin(a + w) * r1)]
            self.d.polygon(self._p(p), fill=col)

    def tone(self, base, col, pitch=4.0, rfn=None, ang=0.6):
        """Rasterpunkte (Screentone) innerhalb des Vielecks base; rfn(x, y) -> Punktradius 0..1"""
        def f(c):
            ca, sa = math.cos(ang), math.sin(ang)
            n = int((self.W + self.H) / pitch) + 4
            for i in range(-n, n):
                for j in range(-n, n):
                    x = (i * ca - j * sa) * pitch + self.W / 2; y = (i * sa + j * ca) * pitch + self.H / 2
                    if -4 < x < self.W + 4 and -4 < y < self.H + 4:
                        r = (rfn(x, y) if rfn else 0.6) * pitch * 0.62
                        if r > 0.25:
                            c.ell(x, y, r, r, col, ink=0)
        self.clip(base, f)

    def frame(self, pts, w=2.4, col=(240, 240, 250)):
        """Panelrahmen: weisse Linie mit Tuschekante"""
        p = self._p(pts)
        self.d.line(p + [p[0], p[1]], fill=INK, width=int((w + 2.2) * SS), joint="curve")
        self.d.line(p + [p[0], p[1]], fill=col, width=int(w * SS), joint="curve")

    def out(self):
        im = self.im.resize((self.W, self.H), Image.LANCZOS)
        return np.asarray(im, float) / 255


def T(pts, ox, oy, s=1.0, flip=False):
    return [(ox + (-x if flip else x) * s, oy + y * s) for x, y in pts]


# ---------------------------------------------------------------------------- der Held (Brustbild)
RIM = (255, 150, 170)          # Gegenlicht (Kante auf der Schattenseite)


def hero_bust(c, ox, oy, s=1.0, flip=False, visor_on=True, rifle=True, rim=RIM):
    """Brustbild in Dreiviertelansicht, blickt nach links. Nullpunkt = Helmmitte. Etwa 190 x 190 Einheiten.
    Kantiger Helm mit schmalem, nach innen geneigtem Visier, breite Schulterpanzer, Gewehr aufrecht rechts."""
    t = lambda pts: T(pts, ox, oy, s, flip)
    k = 1.7 * s
    # Hals und Kragen
    c.poly(t([(-18, 34), (22, 32), (30, 62), (-26, 64)]), ST_K, k)
    c.poly(t([(-34, 50), (-14, 44), (-10, 66), (-36, 70)]), ST_D, k)
    c.poly(t([(20, 42), (40, 48), (42, 68), (18, 64)]), ST_K, k)
    # Brustpanzer: zwei Platten, Mittelgrat
    chest = [(-66, 60), (0, 54), (62, 58), (82, 150), (-86, 150)]
    c.poly(t(chest), ST_M, k)
    c.clip(t(chest), lambda q: (q.poly(t([(2, 50), (70, 50), (90, 150), (10, 150)]), ST_D, 0),
                                 q.poly(t([(40, 50), (70, 50), (90, 150), (58, 150)]), ST_K, 0),
                                 q.poly(t([(-66, 60), (-44, 58), (-60, 150), (-86, 150)]), ST_L, 0),
                                 q.poly(t([(70, 62), (74, 62), (92, 150), (86, 150)]), rim, 0)))
    c.line(t([(0, 54), (6, 150)]), INK, k * 0.8)
    c.poly(t([(-30, 68), (-4, 64), (-2, 100), (-22, 104)]), ST_K, k)            # Reaktorfenster
    c.poly(t([(-24, 73), (-8, 71), (-7, 95), (-19, 98)]), CY_M if visor_on else ST_D, k * 0.6)
    c.clip(t([(-24, 73), (-8, 71), (-7, 95), (-19, 98)]), lambda q: q.poly(t([(-26, 86), (-4, 82), (-4, 100), (-26, 100)]), CY_D if visor_on else ST_K, 0))
    c.line(t([(-72, 116), (-24, 124), (6, 122), (40, 120), (78, 112)]), INK, k * 0.8)
    c.poly(t([(14, 70), (44, 68), (46, 76), (14, 78)]), OR_M, k * 0.7)
    c.poly(t([(14, 84), (46, 82), (47, 88), (14, 90)]), ST_K, k * 0.6)
    # Gewehr aufrecht (rechts im Bild), Faust davor
    if rifle:
        c.poly(t([(84, 150), (92, 20), (112, 22), (108, 150)]), ST_D, k)
        c.clip(t([(84, 150), (92, 20), (112, 22), (108, 150)]), lambda q: (q.poly(t([(84, 150), (92, 20), (97, 20), (90, 150)]), ST_M, 0),
                                                                           q.poly(t([(106, 20), (114, 20), (110, 150), (104, 150)]), rim, 0)))
        c.poly(t([(95, 22), (97, -52), (107, -52), (109, 22)]), ST_K, k)
        c.poly(t([(94, -52), (95, -66), (109, -66), (110, -52)]), OR_M, k)
        c.poly(t([(90, 40), (114, 42), (113, 52), (89, 50)]), OR_M, k * 0.8)
        c.poly(t([(96, -30), (108, -30), (108, -24), (96, -24)]), CY_M, k * 0.6)
    # Schulterpanzer: rechts (hinten, im Schatten) und links (vorn, im Licht)
    for (cx, cy, rx, ry, back) in ((76, 62, 36, 30, True), (-82, 70, 50, 38, False)):
        top = [(cx - rx, cy + ry * 0.5), (cx - rx * 0.92, cy - ry * 0.35), (cx - rx * 0.55, cy - ry * 0.9), (cx + rx * 0.35, cy - ry),
               (cx + rx * 0.9, cy - ry * 0.45), (cx + rx, cy + ry * 0.5)]
        c.poly(t(top), ST_M, k * 1.1)
        def sh(q, cx=cx, cy=cy, rx=rx, ry=ry, back=back):
            q.poly(t([(cx + rx * 0.05, cy - ry * 1.1), (cx + rx * 1.1, cy - ry * 1.1), (cx + rx * 1.1, cy + ry), (cx + rx * 0.3, cy + ry)]), ST_D, 0)
            q.poly(t([(cx + rx * 0.62, cy - ry * 1.1), (cx + rx * 1.1, cy - ry * 1.1), (cx + rx * 1.1, cy + ry), (cx + rx * 0.74, cy + ry)]), ST_K, 0)
            q.poly(t([(cx + rx * 0.84, cy - ry * 0.5), (cx + rx * 0.92, cy - ry * 0.4), (cx + rx * 1.0, cy + ry * 0.5), (cx + rx * 0.93, cy + ry * 0.5)]), rim, 0)
            if not back:
                q.poly(t([(cx - rx * 0.82, cy - ry * 0.2), (cx - rx * 0.5, cy - ry * 0.8), (cx - rx * 0.2, cy - ry * 0.88), (cx - rx * 0.6, cy - ry * 0.05)]), ST_L, 0)
                q.poly(t([(cx - rx * 0.9, cy + ry * 0.1), (cx - rx * 0.8, cy - ry * 0.05), (cx - rx * 0.7, cy + ry * 0.3), (cx - rx * 0.84, cy + ry * 0.4)]), ST_L, 0)
        c.clip(t(top), sh)
        c.line(t([(cx - rx * 0.1, cy - ry * 0.96), (cx + rx * 0.1, cy + ry * 0.5)]), INK, k * 0.7)
        band = [(cx - rx, cy + ry * 0.5), (cx + rx, cy + ry * 0.5), (cx + rx * 0.9, cy + ry * 0.92), (cx - rx * 0.9, cy + ry * 0.92)]
        c.poly(t(band), OR_M, k)
        c.clip(t(band), lambda q, cx=cx, cy=cy, rx=rx, ry=ry: (q.poly(t([(cx + rx * 0.15, cy), (cx + rx * 1.1, cy), (cx + rx, cy + ry), (cx + rx * 0.25, cy + ry)]), OR_D, 0),
                                                                 q.poly(t([(cx - rx, cy + ry * 0.5), (cx - rx * 0.4, cy + ry * 0.5), (cx - rx * 0.44, cy + ry * 0.64), (cx - rx, cy + ry * 0.64)]), OR_L, 0)))
        c.line(t(band + [band[0]]), INK, k)
        for i in range(3):                                                      # Nieten
            bx = cx - rx * 0.6 + i * rx * 0.6
            c.ell(*T([(bx, cy + ry * 0.71)], ox, oy, s, flip)[0], 1.6 * s, 1.6 * s, INK, 0)
    # ---- Helm: kantige Schale ----
    dome = [(-40, 14), (-46, -8), (-40, -30), (-22, -46), (4, -52), (28, -44), (42, -24), (46, 0), (40, 24), (26, 38), (-30, 36)]
    c.poly(t(dome), ST_M, k * 1.2)
    def dsh(q):
        q.poly(t([(10, -56), (50, -56), (50, 44), (22, 44), (26, 8), (18, -26)]), ST_D, 0)          # Schattenseite
        q.poly(t([(30, -56), (50, -56), (50, 44), (36, 44), (38, 0), (34, -34)]), ST_K, 0)
        q.poly(t([(41, -22), (44, -2), (39, 22), (36, 22), (40, -2), (38, -22)]), rim, 0)            # Gegenlicht
        q.poly(t([(-36, -30), (-20, -44), (0, -49), (-8, -40), (-28, -24)]), ST_L, 0)                # Glanz
        q.poly(t([(-43, -10), (-39, -24), (-33, -20), (-37, -6)]), ST_L, 0)
    c.clip(t(dome), dsh)
    c.line(t([(-22, -46), (-14, -22)]), INK, k * 0.6)
    # Kammflosse
    fin = [(-8, -50), (6, -62), (34, -50), (48, -22), (36, -26), (24, -40), (4, -46)]
    c.poly(t(fin), OR_M, k)
    c.clip(t(fin), lambda q: (q.poly(t([(18, -66), (52, -66), (52, -16), (30, -20), (26, -44)]), OR_D, 0),
                              q.poly(t([(-6, -51), (6, -60), (14, -56), (2, -48)]), OR_L, 0)))
    c.line(t(fin + [fin[0]]), INK, k)
    # Kinn- und Wangenschutz, spitz zulaufend
    mask = [(-38, 10), (-10, 16), (22, 8), (32, 24), (20, 44), (0, 58), (-18, 56), (-38, 36)]
    c.poly(t(mask), ST_D, k)
    c.clip(t(mask), lambda q: (q.poly(t([(-40, 8), (-12, 14), (-16, 60), (-42, 60)]), ST_M, 0),
                               q.poly(t([(-40, 8), (-30, 10), (-34, 40), (-42, 40)]), ST_L, 0),
                               q.poly(t([(8, 6), (36, 6), (32, 60), (6, 60)]), ST_K, 0)))
    c.line(t([(-12, 16), (-16, 56)]), INK, k * 0.7)
    for i in range(3):                                                          # Atemschlitze
        c.poly(t([(-9 + i * 8, 28 + i * -1), (-4 + i * 8, 27 - i), (-6 + i * 8, 44 - i * 2), (-11 + i * 8, 45 - i * 2)]), INK, 0)
    c.poly(t([(-34, 30), (-20, 34), (-21, 40), (-35, 36)]), OR_M, k * 0.6)
    # Visier: schmal, zur Mitte hin nach unten geneigt (entschlossener Blick)
    vis = [(-48, -18), (-12, -6), (28, -18), (38, -6), (26, 8), (-10, 16), (-42, 10), (-50, -2)]
    c.poly(t(vis), CY_M if visor_on else ST_K, k * 1.2)
    if visor_on:
        c.clip(t(vis), lambda q: (q.poly(t([(-52, 2), (-10, 8), (40, -2), (40, 20), (-52, 20)]), CY_D, 0),
                                  q.poly(t([(-12, -8), (40, -22), (40, 20), (6, 20)]), CY_D, 0),
                                  q.poly(t([(10, -14), (40, -22), (40, 20), (20, 20)]), (10, 60, 96), 0),
                                  q.poly(t([(-42, -17), (-32, -14), (-38, 12), (-48, 10)]), CY_L, 0),
                                  q.poly(t([(-27, -12), (-22, -10), (-27, 14), (-32, 13)]), CY_L, 0),
                                  q.ell(*T([(-18, 1)], ox, oy, s, flip)[0], 5 * s, 4 * s, (255, 255, 255), 0)))
    else:
        c.clip(t(vis), lambda q: q.poly(t([(-42, -17), (-32, -14), (-38, 12), (-48, 10)]), ST_D, 0))
    c.line(t(vis + [vis[0]]), INK, k * 1.2)
    # Ohrkapsel mit Antenne
    c.poly(t([(40, -6), (52, -40), (56, -38), (46, -2)]), ST_K, k * 0.8)
    c.ell(*T([(36, 14)], ox, oy, s, flip)[0], 11 * s, 12 * s, ST_D, k)
    c.ell(*T([(37, 15)], ox, oy, s, flip)[0], 5 * s, 5.5 * s, OR_M, k * 0.7)
    c.line(t([(40, 26), (46, 44), (40, 56)]), INK, k * 1.5)


# ---------------------------------------------------------------------------- Hintergruende
def skyline(c, base, col, seed, hmin, hmax, x0=0, x1=320, lit=None):
    rng = np.random.default_rng(seed)
    x = x0
    while x < x1:
        w = rng.integers(8, 26); h = rng.integers(hmin, hmax)
        c.poly([(x, base), (x, base - h), (x + w, base - h), (x + w, base)], col, 0)
        if rng.random() < 0.4:
            c.poly([(x + w // 2 - 1, base - h), (x + w // 2 - 1, base - h - rng.integers(6, 18)), (x + w // 2 + 1, base - h)], col, 0)
        if lit:
            for _ in range(int(w * h / 60)):
                wx = x + rng.integers(1, max(2, w - 2)); wy = base - rng.integers(2, max(3, h - 1))
                c.poly([(wx, wy), (wx + 1.2, wy), (wx + 1.2, wy + 1.6), (wx, wy + 1.6)], lit, 0)
        x += w + rng.integers(-2, 4)


def title():
    """Titelbild: grosses Brustbild des Helden rechts vor dem Mond, Tempolinien, unten die Festung von NEXUS.
    Links unten bleibt es ruhig und dunkel - dort steht das Menue."""
    W, H = 320, 236
    c = Cv(W, H)
    c.vgrad(0, H, [(0, (14, 8, 44)), (0.45, (62, 22, 96)), (0.72, (190, 52, 110)), (0.86, (250, 150, 80)), (1, (40, 12, 40))])
    fx, fy = 236, 114
    c.speed(fx, fy, 70, 96, 420, (34, 14, 70), seed=4, wmax=3.0)
    c.speed(fx, fy, 46, 104, 420, (240, 90, 130), seed=9, wmax=1.2)
    c.speed(fx, fy, 34, 108, 420, (255, 220, 170), seed=12, wmax=0.7)
    c.ell(fx, fy - 8, 84, 84, (255, 226, 200), 2.2)                       # Mond als Heiligenschein
    c.clip_ell(fx, fy - 8, 84, 84, lambda q: (q.ell(fx + 24, fy + 10, 88, 88, (255, 176, 170), 0),
                                              q.ell(fx + 48, fy + 30, 92, 92, (226, 110, 150), 0)))
    c.tone([(fx - 90, fy - 96), (fx + 90, fy - 96), (fx + 90, fy + 80), (fx - 90, fy + 80)], (255, 240, 226), 5.0,
           lambda x, y: max(0.0, 0.75 - math.hypot(x - (fx - 36), y - (fy - 50)) / 76) if math.hypot(x - fx, y - fy + 8) < 82 else 0)
    skyline(c, 236, (70, 24, 78), 3, 30, 70, 0, 170)
    c.poly([(30, 236), (42, 150), (48, 150), (52, 114), (56, 150), (62, 150), (76, 236)], (36, 12, 52), 0)
    c.ell(52, 120, 3.2, 3.2, (255, 80, 120), 0)
    skyline(c, 236, (22, 8, 36), 8, 14, 44, 0, 170, lit=(255, 190, 90))
    hero_bust(c, fx - 10, fy + 12, 0.80)
    img = c.out()
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    dark = np.clip((yy - 124) / 44, 0, 1) * np.clip((198 - xx) / 34, 0, 1)
    img *= (1 - 0.88 * dark)[..., None]
    return img


# ---------------------------------------------------------------------------- Bausteine fuer das Intro
def hero_sil(c, ox, oy, s=1.0, col=INK, rim=None, visor=CY_M, flip=False):
    """Ganze Figur als Schattenriss, breitbeinig, Gewehr gesenkt. Nullpunkt = Fuesse Mitte, Hoehe etwa 100."""
    t = lambda pts: T(pts, ox, oy, s, flip)
    parts = [
        [(-9, -103), (4, -106), (12, -97), (11, -85), (5, -77), (-7, -77), (-13, -87), (-13, -96)],       # Helm
        [(-2, -105), (5, -112), (14, -102), (12, -96)],                                                  # Kammflosse
        [(-17, -78), (17, -79), (19, -62), (10, -40), (-10, -40), (-19, -60)],                           # Rumpf
        [(-28, -80), (-12, -84), (-10, -68), (-27, -64)], [(12, -85), (28, -81), (28, -66), (11, -68)],  # Schultern
        [(-27, -66), (-18, -66), (-20, -42), (-29, -40)], [(-30, -42), (-20, -42), (-22, -24), (-31, -26)],
        [(19, -67), (27, -66), (31, -46), (23, -44)], [(23, -46), (32, -47), (34, -30), (26, -29)],
        [(-13, -42), (13, -42), (15, -30), (-15, -30)],                                                  # Huefte
        [(-15, -32), (-2, -32), (-6, -4), (-19, -4)], [(-20, -6), (-6, -6), (-5, 0), (-24, 0)],          # linkes Bein
        [(2, -32), (15, -32), (21, -4), (9, -4)], [(8, -6), (22, -6), (27, 0), (8, 0)],                  # rechtes Bein
        [(24, -34), (37, -36), (56, -8), (52, -4), (36, -22), (26, -26)],                                # Gewehr
    ]
    for p in parts:
        c.poly(t(p), col, 0.8 * s, col)
    if rim:
        for p in ([(5, -102), (11, -94), (10, -84)], [(16, -79), (20, -62), (13, -40)], [(12, -85), (28, -81), (28, -66)],
                  [(27, -66), (31, -46)], [(32, -47), (34, -30)], [(15, -32), (21, -4)], [(22, -6), (27, 0)], [(37, -36), (56, -8)]):
            c.line(t(p), rim, 1.1 * s)
    if visor:
        c.poly(t([(-12, -96), (2, -97), (4, -90), (-11, -89)]), visor, 0)


def nexus_eye(c, cx, cy, r, on=True):
    """Das Auge von NEXUS: Stahlfassung mit Bolzen, rote Iris aus Ringen, senkrechte Schlitzpupille."""
    n = 12
    ring = [(cx + math.cos(a) * r * 1.22, cy + math.sin(a) * r * 1.22) for a in np.linspace(0, 2 * math.pi, n, endpoint=False) + 0.26]
    for i in range(10):                                                         # Kabel nach aussen
        a = i * 0.63 + 0.2
        p0 = (cx + math.cos(a) * r * 1.1, cy + math.sin(a) * r * 1.1)
        p1 = (cx + math.cos(a + 0.15) * r * 2.0, cy + math.sin(a + 0.15) * r * 2.0)
        p2 = (cx + math.cos(a + 0.05) * r * 3.6, cy + math.sin(a + 0.05) * r * 3.6 + 10)
        c.line([p0, p1, p2], INK, 5.0); c.line([p0, p1, p2], (52, 30, 60), 2.6)
    c.poly(ring, (60, 56, 84), 2.2)
    c.clip(ring, lambda q: (q.poly([(cx, cy - r * 2), (cx + r * 2, cy - r * 2), (cx + r * 2, cy + r * 2), (cx + r * 0.3, cy + r * 2)], (34, 30, 56), 0),
                            q.poly([(cx - r * 1.2, cy - r * 0.9), (cx - r * 0.5, cy - r * 1.25), (cx - r * 0.3, cy - r * 1.1), (cx - r * 1.05, cy - r * 0.7)], (120, 116, 150), 0)))
    for a in np.linspace(0, 2 * math.pi, n, endpoint=False):
        c.ell(cx + math.cos(a) * r * 1.1, cy + math.sin(a) * r * 1.1, r * 0.05, r * 0.05, INK, 0)
    cols = [(90, 10, 30), (190, 20, 40), (255, 70, 40), (255, 190, 70)] if on else [(20, 18, 34), (34, 30, 50), (44, 40, 62), (54, 50, 72)]
    c.ell(cx, cy, r, r, (16, 8, 22), 2.0)
    for kk, col in zip((0.88, 0.70, 0.52, 0.30), cols):
        c.ell(cx, cy, r * kk, r * kk, col, 0)
    for a in np.linspace(0, 2 * math.pi, 28, endpoint=False):                   # Irisstrahlen
        c.line([(cx + math.cos(a) * r * 0.34, cy + math.sin(a) * r * 0.34), (cx + math.cos(a) * r * 0.86, cy + math.sin(a) * r * 0.86)], cols[0], 0.9)
    c.poly([(cx, cy - r * 0.62), (cx + r * 0.13, cy), (cx, cy + r * 0.62), (cx - r * 0.13, cy)], INK, 0)
    if on:
        c.ell(cx - r * 0.34, cy - r * 0.40, r * 0.13, r * 0.09, (255, 240, 220), 0)
    else:
        for pts in ([(cx - r * 0.9, cy - r * 0.5), (cx - r * 0.3, cy - r * 0.1), (cx - r * 0.5, cy + r * 0.3), (cx + r * 0.1, cy + r * 0.9)],
                    [(cx - r * 0.3, cy - r * 0.1), (cx + r * 0.4, cy - r * 0.5), (cx + r * 0.9, cy - r * 0.3)],
                    [(cx + r * 0.4, cy - r * 0.5), (cx + r * 0.3, cy - r * 1.0)]):
            c.line(pts, (150, 150, 180), 1.0)


def machine_sil(c, x, base, s, seed, eye=(255, 60, 60)):
    """Kampfmaschine als Schattenriss mit gluehendem Auge (zwei Bauformen)"""
    if seed % 2 == 0:       # Laeufer
        pts = [(-14, -30), (-6, -40), (10, -40), (16, -30), (14, -20), (20, -8), (16, 0), (10, 0), (10, -16), (-8, -16), (-10, 0), (-18, 0), (-20, -8), (-12, -20)]
        ex, ey = 2, -32
    else:                   # Panzer mit Rohr
        pts = [(-22, 0), (-24, -8), (-16, -12), (-14, -22), (2, -26), (10, -22), (30, -30), (32, -27), (12, -16), (16, -12), (24, -8), (22, 0)]
        ex, ey = -4, -19
    c.poly([(x + px * s, base + py * s) for px, py in pts], INK, 0.8, INK)
    c.ell(x + ex * s, base + ey * s, 2.2 * s, 1.6 * s, eye, 0)


def intro1():
    """Vespera: Planet im Streiflicht, Ringstation, Frachter im Anflug; kleines Bildfeld mit dem Foerderturm."""
    W, H = 320, 150
    c = Cv(W, H)
    c.vgrad(0, H, [(0, (6, 6, 30)), (1, (40, 16, 70))])
    rng = np.random.default_rng(3)
    for _ in range(140):
        x, y = rng.uniform(0, W), rng.uniform(0, H); r = rng.choice([0.4, 0.6, 1.0], p=[0.6, 0.3, 0.1])
        c.ell(x, y, r, r, (230, 236, 255), 0)
    px, py, pr = 118, 96, 86
    c.ell(px, py, pr, pr, (232, 150, 80), 2.4)
    def pl(q):
        q.ell(px - 40, py - 10, 60, 14, (250, 190, 110), 0); q.ell(px + 20, py - 44, 50, 9, (250, 190, 110), 0)
        q.ell(px - 10, py + 30, 70, 10, (196, 104, 60), 0); q.ell(px + 34, py + 4, 34, 6, (196, 104, 60), 0)
        q.ell(px + 46, py + 30, 96, 96, (120, 50, 70), 0)            # Schattenseite, harte Kante
        q.ell(px + 76, py + 50, 100, 100, (54, 22, 58), 0)
    c.clip_ell(px, py, pr, pr, pl)
    c.tone([(px - 90, py - 90), (px + 90, py - 90), (px + 90, py + 90), (px - 90, py + 90)], (120, 50, 70), 4.4,
           lambda x, y: (0.7 if 60 < math.hypot(x - (px + 46), y - (py + 30)) - 96 + 100 < 108 and math.hypot(x - px, y - py) < pr - 2 else 0))
    c.ell(px, py, pr, pr, None, 2.4)
    # Ringstation
    c.line([(px - 128, py + 22), (px - 60, py - 4), (px + 40, py - 30), (px + 150, py - 52)], INK, 4.2)
    c.line([(px - 128, py + 22), (px - 60, py - 4), (px + 40, py - 30), (px + 150, py - 52)], (150, 160, 200), 1.8)
    for xx_, yy_ in ((px + 104, py - 43), (px + 128, py - 48)):
        c.poly([(xx_ - 5, yy_ - 4), (xx_ + 5, yy_ - 6), (xx_ + 6, yy_ + 3), (xx_ - 4, yy_ + 5)], (200, 208, 236), 1.2)
    # Frachter vorn rechts mit Triebwerksstrahl
    c.poly([(318, 96), (236, 110), (232, 116), (318, 122)], (255, 230, 170), 0)
    c.poly([(318, 102), (250, 112), (250, 114), (318, 116)], (255, 255, 240), 0)
    ship = [(214, 104), (236, 100), (262, 92), (286, 96), (292, 108), (280, 122), (238, 124), (216, 118), (204, 112)]
    c.poly([(x - 60, y + 2) for x, y in ship], ST_M, 1.8)
    c.clip([(x - 60, y + 2) for x, y in ship], lambda q: (q.poly([(140, 114), (240, 108), (240, 130), (140, 130)], ST_D, 0),
                                                          q.poly([(170, 96), (200, 92), (196, 100), (166, 104)], ST_L, 0)))
    c.poly([(148, 108), (162, 104), (166, 110), (152, 114)], CY_M, 1.0)
    c.poly([(196, 100), (216, 96), (218, 104), (198, 108)], OR_M, 1.0)
    c.poly([(228, 104), (236, 102), (238, 122), (230, 124)], ST_K, 1.2)
    # kleines Bildfeld: Foerderturm
    fr = [(232, 8), (312, 8), (312, 78), (232, 78)]
    def tower(q):
        q.vgrad(8, 78, [(0, (250, 150, 80)), (1, (120, 40, 70))], 232, 312)
        q.speed(272, 78, 22, 20, 120, (255, 200, 120), seed=5, wmax=1.4, a0=math.pi, a1=2 * math.pi)
        q.poly([(256, 78), (264, 26), (280, 26), (288, 78)], INK, 0)
        q.poly([(266, 26), (272, 12), (278, 26)], INK, 0)
        for yy_ in (36, 48, 60, 72):
            q.line([(260, yy_), (284, yy_ - 8)], (250, 150, 80), 0.8)
        q.poly([(232, 78), (232, 66), (250, 70), (262, 78)], INK, 0); q.poly([(284, 78), (296, 64), (312, 68), (312, 78)], INK, 0)
        q.ell(272, 22, 2.2, 2.2, (120, 255, 240), 0)
    c.clip(fr, tower)
    c.frame(fr)
    return c.out()


def intro1_tall():
    """Hohes Bild (236 Zeilen) fuer die Kamerafahrt: oben Sternenhimmel mit Mond und Station, unten die Szene von intro1"""
    top = Cv(320, 86)
    top.vgrad(0, 86, [(0, (2, 2, 14)), (1, (6, 6, 30))])
    rng = np.random.default_rng(11)
    for _ in range(110):
        x, y = rng.uniform(0, 320), rng.uniform(0, 86); r = rng.choice([0.4, 0.6, 1.0, 1.5], p=[0.55, 0.3, 0.12, 0.03])
        top.ell(x, y, r, r, (230, 236, 255), 0)
    top.ell(250, 30, 15, 15, (200, 206, 236), 1.6)
    top.clip_ell(250, 30, 15, 15, lambda q: q.ell(258, 36, 17, 17, (96, 100, 150), 0))
    top.line([(20, 60), (70, 52), (120, 50)], INK, 3.4); top.line([(20, 60), (70, 52), (120, 50)], (150, 160, 200), 1.4)
    for x_, y_ in ((40, 56), (96, 50)):
        top.poly([(x_ - 6, y_ - 4), (x_ + 6, y_ - 5), (x_ + 6, y_ + 3), (x_ - 6, y_ + 4)], (200, 208, 236), 1.2)
    top.poly([(150, 20), (190, 14), (192, 15), (150, 22)], (255, 240, 200), 0)          # Sternschnuppe
    return np.vstack([top.out(), intro1()])


def intro2(alt=False):
    """NEXUS erwacht: das rote Auge, Tempolinien, davor die Maschinenarmee ueber der brennenden Kolonie."""
    W, H = 320, 150
    c = Cv(W, H)
    c.vgrad(0, H, [(0, (26, 4, 20)), (0.6, (120, 14, 30)), (1, (255, 140, 40))])
    ex, ey = 196, 58
    k = 20 if alt else 0                       # alt: zweites Bild der Animation (Linien zucken, Auge weitet sich, Flammen)
    c.speed(ex, ey, 90, 44, 400, (20, 4, 16), seed=2 + k, wmax=3.2)
    c.speed(ex, ey, 40, 52, 400, (255, 90, 50), seed=6 + k, wmax=1.0)
    c.speed(ex, ey, 20 if not alt else 34, 60, 400, (255, 220, 150), seed=7 + k, wmax=0.5 if not alt else 0.8)
    nexus_eye(c, ex, ey, 43 if alt else 40)
    skyline(c, 150, (70, 10, 26), 5, 16, 44)
    for i, x in enumerate(range(6, 320, 26)):                                   # Flammen
        h = 14 + ((i + (3 if alt else 0)) * 7) % 16 + (5 if alt and i % 2 else 0)
        c.poly([(x, 150), (x + 3, 150 - h), (x + 7, 150 - h * 0.5), (x + 11, 150 - h * 1.2), (x + 15, 150 - h * 0.4), (x + 19, 150)], (255, 200, 80), 0)
    skyline(c, 150, (16, 4, 14), 11, 6, 22)
    for i, (x, s_) in enumerate(((30, 1.5), (84, 1.1), (126, 0.8), (262, 1.0), (300, 1.4), (228, 0.7), (160, 0.6))):
        machine_sil(c, x, 150, s_, i)
    c.frame([(1.5, 1.5), (318.5, 1.5), (318.5, 148.5), (1.5, 148.5)], 1.6)
    return c.out()


def pod_scene(c, x0, x1, visor_on, frost=True):
    """Rettungskapsel von innen gesehen: rundes Fenster, dahinter der Held"""
    cx, cy = (x0 + x1) / 2, 74
    c.vgrad(0, 150, [(0, (30, 36, 60)), (1, (12, 14, 30))], x0, x1)
    for yy_ in range(6, 150, 22):                                               # Wandplatten
        c.line([(x0, yy_), (x1, yy_)], INK, 1.0)
    win = [(cx + math.cos(a) * 62, cy + math.sin(a) * 58) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False) + 0.2]
    c.poly([(cx + (x - cx) * 1.2, cy + (y - cy) * 1.2) for x, y in win], ST_D, 2.2)
    c.clip([(cx + (x - cx) * 1.2, cy + (y - cy) * 1.2) for x, y in win],
           lambda q: q.poly([(cx - 90, cy - 80), (cx - 20, cy - 80), (cx - 50, cy + 80), (cx - 90, cy + 80)], ST_M, 0))
    for a in np.linspace(0, 2 * math.pi, 16, endpoint=False):
        c.ell(cx + math.cos(a) * 68, cy + math.sin(a) * 64, 1.8, 1.8, INK, 0)
    def inside(q):
        q.vgrad(0, 150, [(0, (20, 70, 110)), (1, (8, 24, 54))] if not visor_on else [(0, (40, 130, 150)), (1, (10, 40, 70))], x0, x1)
        hero_bust(q, cx + 6, cy + 4, 0.62, visor_on=visor_on, rifle=False, rim=(120, 220, 240))
        if frost:
            q.poly([(cx - 70, cy - 70), (cx - 20, cy - 70), (cx - 70, cy + 10)], (200, 236, 250), 0)
            q.poly([(cx + 70, cy + 70), (cx + 10, cy + 70), (cx + 70, cy)], (160, 210, 236), 0)
            q.line([(cx - 40, cy - 60), (cx - 62, cy - 10)], (255, 255, 255), 1.2)
    c.clip(win, inside)
    if frost:
        c.tone(win, (220, 244, 255), 4.0, lambda x, y: max(0.0, (math.hypot(x - cx, y - cy) - 44) / 26))
    c.line(win + [win[0]], INK, 2.0)
    c.poly([(cx - 56, cy - 34), (cx - 44, cy - 46), (cx - 30, cy - 52), (cx - 40, cy - 40), (cx - 50, cy - 26)], (240, 250, 255), 0)   # Spiegelung
    c.ell(x0 + 12, 138, 3, 3, (90, 255, 140) if visor_on else (255, 80, 80), 1.0)
    c.ell(x0 + 24, 138, 3, 3, (40, 60, 50), 1.0)


def intro3():
    """soleil0815 (der Held, 0.65 umbenannt) im Kaelteschlaf: Kapselfenster mit Eisblumen, Visier dunkel; rechts ein Bildfeld mit der Hoehle."""
    W, H = 320, 150
    c = Cv(W, H)
    pod_scene(c, 0, 200, False)
    fr = [(206, 4), (316, 4), (316, 146), (196, 146)]
    def cave(q):
        q.vgrad(0, 150, [(0, (10, 30, 60)), (1, (50, 30, 100))], 190, 320)
        for i, x in enumerate(range(196, 320, 14)):                             # Tropfsteine
            h = 20 + (i * 13) % 40
            q.poly([(x, 0), (x + 7, h), (x + 14, 0)], (14, 10, 34), 0)
            q.poly([(x - 2, 150), (x + 5, 150 - h * 0.6), (x + 12, 150)], (14, 10, 34), 0)
        cap = [(226, 112), (240, 96), (286, 92), (300, 104), (296, 122), (238, 126)]    # die Kapsel von aussen, halb im Eis
        q.poly(cap, ST_M, 1.6)
        q.clip(cap, lambda r: (r.poly([(226, 112), (300, 108), (300, 130), (226, 130)], ST_D, 0), r.poly([(244, 96), (262, 94), (258, 100), (242, 102)], ST_L, 0)))
        q.poly([(252, 100), (276, 98), (278, 110), (254, 112)], CY_M, 1.2)
        q.poly([(214, 128), (232, 108), (244, 124), (262, 114), (280, 126), (304, 112), (316, 130), (316, 150), (206, 150)], (200, 236, 250), 1.4)
        q.speed(264, 104, 16, 30, 200, (120, 220, 240), seed=3, wmax=0.8, a0=math.pi * 1.1, a1=math.pi * 1.9)
    c.clip(fr, cave)
    c.frame(fr)
    return c.out()


def intro4(alt=False):
    """Die Kapsel oeffnet sich: links leuchtet das Visier auf (Nahaufnahme), rechts tritt der Held ins Licht."""
    W, H = 320, 150
    c = Cv(W, H)
    left = [(0, 0), (150, 0), (118, 150), (0, 150)]
    def close(q):
        q.vgrad(0, 150, [(0, (10, 40, 70)), (1, (6, 12, 34))], 0, 160)
        q.speed(58, 62, 40, 30, 300, (120, 240, 250), seed=4 + (20 if alt else 0), wmax=1.6)
        q.speed(58, 62, 24 if not alt else 40, 40, 300, (255, 255, 255), seed=8 + (20 if alt else 0), wmax=0.6 if not alt else 0.9)
        hero_bust(q, 70, 70, 1.5, rifle=False, rim=(120, 220, 240))
    c.clip(left, close)
    right = [(158, 0), (320, 0), (320, 150), (126, 150)]
    def walk(q):
        q.vgrad(0, 150, [(0, (255, 236, 170)), (0.6, (250, 150, 90)), (1, (150, 50, 90))], 120, 320)
        q.speed(236, 84, 40, 30, 300, (255, 250, 220), seed=6 + (20 if alt else 0), wmax=2.0)
        q.ell(236, 78, 34, 34, (255, 255, 236), 0)
        skyline(q, 118, (190, 90, 90), 4, 8, 30, 120, 320)
        cave = [(120, 0), (320, 0), (320, 150), (120, 150), (120, 0), (170, 20), (158, 70), (176, 128), (300, 132), (312, 76), (296, 24), (236, 6), (170, 20)]
        q.poly(cave, (16, 8, 30), 0)
        q.poly([(170, 128), (236, 120), (300, 132), (320, 150), (150, 150)], (16, 8, 30), 0)
        q.poly([(206, 128), (236, 122), (266, 128), (300, 150), (176, 150)], (70, 30, 60), 0)        # Schatten der Figur am Boden
        hero_sil(q, 236, 128, 0.92, rim=(255, 220, 150))
    c.clip(right, walk)
    c.frame(left); c.frame(right)
    return c.out()


def outro1():
    """Der Kern erlischt: das Auge ist dunkel und gesprungen, Funken, die Maschinen kippen."""
    W, H = 320, 150
    c = Cv(W, H)
    c.vgrad(0, H, [(0, (8, 8, 30)), (1, (40, 30, 80))])
    c.speed(160, 60, 50, 60, 400, (20, 16, 50), seed=3, wmax=2.6)
    nexus_eye(c, 160, 60, 42, on=False)
    rng = np.random.default_rng(5)
    for _ in range(40):
        a = rng.uniform(0, 6.28); r = rng.uniform(40, 120)
        x, y = 160 + math.cos(a) * r, 60 + math.sin(a) * r * 0.7
        c.line([(x, y), (x + math.cos(a) * 5, y + math.sin(a) * 5)], (255, 220, 120), 0.9)
    skyline(c, 150, (14, 10, 34), 9, 6, 20)
    for i, (x, s_) in enumerate(((40, 1.3), (96, 0.9), (250, 1.0), (296, 1.3))):
        machine_sil(c, x, 150, s_, i, eye=(40, 40, 60))
    c.frame([(1.5, 1.5), (318.5, 1.5), (318.5, 148.5), (1.5, 148.5)], 1.6)
    return c.out()


def outro2():
    """Sonnenaufgang ueber der freien Welt: der Held auf der Klippe, Strahlen, Voegel."""
    W, H = 320, 150
    c = Cv(W, H)
    c.vgrad(0, H, [(0, (60, 60, 140)), (0.5, (250, 150, 110)), (0.8, (255, 230, 150)), (1, (255, 250, 220))])
    c.speed(200, 120, 36, 40, 400, (255, 220, 150), seed=2, wmax=2.4, a0=math.pi, a1=2 * math.pi)
    c.ell(200, 122, 44, 44, (255, 250, 226), 0)
    c.tone([(120, 60), (290, 60), (290, 150), (120, 150)], (255, 190, 120), 4.4, lambda x, y: max(0.0, 0.8 - abs(math.hypot(x - 200, y - 122) - 58) / 22))
    skyline(c, 150, (200, 110, 110), 6, 8, 30)
    skyline(c, 150, (120, 60, 100), 12, 4, 16)
    c.poly([(0, 150), (0, 96), (40, 92), (84, 98), (112, 110), (124, 150)], (20, 12, 40), 0)
    hero_sil(c, 62, 95, 0.78, col=(20, 12, 40), rim=(255, 230, 170), visor=CY_M, flip=False)
    for x, y in ((250, 30), (268, 40), (236, 44), (284, 26)):
        c.line([(x - 5, y - 2), (x, y), (x + 5, y - 3)], (40, 20, 60), 1.0)
    c.frame([(1.5, 1.5), (318.5, 1.5), (318.5, 148.5), (1.5, 148.5)], 1.6)
    return c.out()


if __name__ == "__main__":
    ims = [title(), intro1(), intro2(), intro3(), intro4(), outro1(), outro2()]
    S = np.zeros((236 + 150 * 3 + 12, 644, 3))
    S[:236, :320] = ims[0]
    pos = [(324, 0), (324, 154), (0, 240), (324, 308), (0, 394), (324, 462)]
    S = np.zeros((620, 644, 3))
    for im, (x, y) in zip(ims[1:], pos):
        S[y:y + 150, x:x + 320] = im
    Image.fromarray((np.clip(S, 0, 1) * 255).astype(np.uint8)).resize((1288, 1240), Image.NEAREST).save("/tmp/m_all.png")
    Image.fromarray((np.clip(ims[0], 0, 1) * 255).astype(np.uint8)).resize((960, 708), Image.NEAREST).save("/tmp/m_title.png")
