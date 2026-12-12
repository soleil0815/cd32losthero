"""The Lost Hero - Flug-Gegner, Geschosse, Explosionen und der Gleiter des Helden (neuer Stil, forge).

Gegner blicken nach links und benutzen die Vordergrund-Palette mock.FG,
der Gleiter blickt nach rechts und benutzt die Helden-Palette mock.HERO.
Alle Funktionen liefern ein Indexbild (uint8, 0 = durchsichtig) in fester Groesse.
"""
import numpy as np
from math import sin, cos, pi
from forge import Sheet, Mat, BAY, from_ascii

D = 0.2
# ---- Materialien Vordergrund ----
ST = lambda: Mat([9, 10, 11, 12], dith=D)                 # Chromstahl
STD = lambda: Mat([1, 9, 9, 10, 11], dith=D)              # dunkler Stahl
GUN = lambda: Mat([1, 1, 9, 10], dith=D)                  # Waffenstahl
CU = lambda: Mat([2, 3, 4, 5, 6], dith=D)                 # Kupfer
RD = lambda: Mat([2, 13, 13, 5, 12], dith=D)              # roter Lack
YL = lambda: Mat([4, 14, 14, 12], dith=D)
GLS = lambda: Mat([1, 9, 15, 15, 12], dith=D)             # Kanzelglas
RG = lambda: Mat([13, 14, 12], "glow", dith=D)
CG = lambda: Mat([9, 15, 12], "glow", dith=D)
FLM = lambda: Mat([13, 5, 14, 12], "glow", dith=0.35)     # Triebwerksflamme
BLK = lambda: Mat([1])
WHT = lambda: Mat([12])


def _fit(a, w, h):
    out = np.zeros((h, w), np.uint8)
    hh, ww = min(h, a.shape[0]), min(w, a.shape[1])
    out[:hh, :ww] = a[:hh, :ww]
    return out


def _clean(a):
    """einzelne verirrte Pixel entfernen (ohne Nachbarn im 4er-Kreuz)"""
    m = a > 0
    p = np.pad(m, 1)
    nb = p[:-2, 1:-1].astype(int) + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]
    a = a.copy()
    a[m & (nb == 0)] = 0
    return a


def _flame(sh, x, y, ln, hw, left=False, mat=FLM, base=60):
    """Triebwerksflamme: Spitze zeigt nach rechts (oder links)"""
    s = -1 if left else 1
    sh.flat(sh.poly([(x, y - hw), (x, y + hw), (x + s * ln, y)]), mat(), 0.35, base)
    sh.flat(sh.poly([(x, y - hw * 0.6), (x, y + hw * 0.6), (x + s * ln * 0.65, y)]), mat(), 0.7, base + 1)
    sh.flat(sh.poly([(x, y - hw * 0.3), (x, y + hw * 0.3), (x + s * ln * 0.35, y)]), mat(), 1.0, base + 2)


# ============================================================ Kanonen-Drohne 32 x 24
BAR = lambda: Mat([9, 9, 10, 11], dith=D)                 # Rohre: bleiben auch auf Dunkel lesbar


def drone(f=0):
    """schwebende Geschuetzkapsel: Panzerhaube, rotes Auge, schweres Rohr nach links, zwei Schubduesen nach unten"""
    sh = Sheet(32, 24)
    jet = (3.0, 4.6, 3.8, 2.4)[f % 4]
    bob = 0.0
    # Schubduesen unter dem Rumpf
    for gx in (13.0, 24.0):
        sh.part(sh.poly([(gx - 2.2, 14.5), (gx + 2.2, 14.5), (gx + 2.8, 18.0), (gx - 2.8, 18.0)]), STD(), 3, 1.4, 1.8)
        sh.part(sh.box(gx - 3.0, 17.4, gx + 3.0, 18.8, 0.4), CU(), 6, 0.7, 0.7)
        sh.flat(sh.poly([(gx - 2.2, 19.0), (gx + 2.2, 19.0), (gx, 19.0 + jet + 1.6)]), FLM(), 0.3, 61)
        sh.flat(sh.poly([(gx - 1.1, 19.0), (gx + 1.1, 19.0), (gx, 19.0 + jet)]), FLM(), 1.0, 62)
    # Heckflosse (rot) und Seitenstummel
    sh.part(sh.poly([(22, 6.0), (27.0, 1.6), (30.0, 1.6), (28.4, 8.6)]), RD(), 2, 0.9, 1.2)
    sh.part(sh.poly([(25, 10.0), (30.6, 9.0), (30.6, 12.6), (25.4, 13.4)]), STD(), 2, 0.9, 1.2)
    # Bauchwanne (dunkel) und Panzerhaube (Chrom)
    sh.part(sh.poly([(8.6, 11.6), (27.0, 11.6), (25.4, 15.6), (11.0, 15.8)]), STD(), 5, 1.6, 2.2)
    sh.part(sh.poly([(7.0, 11.4), (8.6, 7.0), (13.0, 3.6), (20.6, 3.0), (25.4, 5.4), (27.6, 11.4)]), ST(), 8, 3.4, 4.6)
    sh.part(sh.box(6.6, 10.6, 28.0, 12.2, 0.6), CU(), 11, 0.8, 0.8)                                  # Guertel
    sh.groove(sh.line(16.6, 3.4, 15.6, 10.4, 0.3), 0.45); sh.groove(sh.line(22.4, 4.2, 23.0, 10.4, 0.3), 0.45)
    # Auge: schwarzer Rahmen, rote Glut, heller Kern
    sh.flat(sh.poly([(8.0, 6.8), (17.6, 5.4), (18.0, 8.6), (7.6, 9.6)]), BLK(), 0, 63)
    sh.flat(sh.poly([(8.8, 7.6), (17.0, 6.4), (17.2, 7.6), (8.6, 8.8)]), RG(), 0.0, 64)
    ex = 9.6 + (0, 2.0, 4.0, 2.0)[f % 4]                                                           # Abtaststrahl wandert
    sh.flat(sh.poly([(ex, 7.5), (ex + 2.6, 7.1), (ex + 2.7, 8.1), (ex + 0.1, 8.5)]), RG(), 1.0, 65)
    # schweres Rohr mit Mantel, Muendungsring und Zufuehrung
    sh.part(sh.ell(12.6, 15.4, 2.6, 2.4), CU(), 13, 1.6, 2.2)                                        # Kugelgelenk
    sh.part(sh.cap(11.6, 15.6, 2.6, 16.4, 1.3), ST(), 12, 1.2, 1.3)
    sh.part(sh.box(6.4, 14.4, 9.0, 17.8, 0.5), STD(), 14, 0.8, 0.8)                                  # Mantel
    sh.part(sh.box(0.8, 14.7, 2.6, 18.3, 0.4), CU(), 15, 0.7, 0.7)                                   # Muendungsring
    # Warnstreifen, Positionslichter, Antenne
    sh.flat(sh.box(18.0, 12.8, 23.0, 14.0), YL(), 0.6, 66)
    for x in (19.0, 21.2):
        sh.flat(sh.poly([(x, 12.8), (x + 1.1, 12.8), (x + 0.3, 14.0), (x - 0.8, 14.0)]), BLK(), 0, 67)
    sh.flat(sh.ell(19.4, 5.6, 0.9, 0.8), CG(), 1.0, 66)
    sh.part(sh.cap(14.6, 3.4, 13.4, 1.2, 0.45), BAR(), 4, 0.4, 0.4)
    sh.flat(sh.ell(13.2, 1.2, 0.8, 0.8), YL() if f % 2 else RG(), 1.0, 68)
    return _fit(_clean(sh.render(outline=1, outline_hi=9)), 32, 24)


# ============================================================ Schwarmjaeger 32 x 24
def swarm(f=0):
    sh = Sheet(32, 24)
    roll = (1.0, 0.72, 0.42, 0.72)[f % 4]              # Fluegel klappen beim Rollen scheinbar ein
    fl = (4.6, 3.0, 5.4, 3.6)[f % 4]
    cy = 12.0
    up, dn = cy - 8.6 * roll, cy + 8.6 * roll
    # hinterer (oberer) Sichelfluegel
    sh.part(sh.poly([(12, cy - 1.6), (20, cy - 1.8), (27.5, up + 0.6), (24.4, up - 0.6), (15, cy - 4.2 * roll - 1.0)]), STD(), 2, 1.2, 1.8)
    sh.part(sh.poly([(23.2, up + 1.6), (27.5, up + 0.6), (24.4, up - 0.6), (21.6, up + 0.4)]), RD(), 5, 0.7, 1.0)
    # Triebwerk
    sh.part(sh.cap(19, cy, 25.4, cy, 2.7), GUN(), 4, 2.2, 2.6)
    sh.part(sh.box(24.6, cy - 3.1, 26.4, cy + 3.1, 0.5), CU(), 8, 0.9, 0.9)
    _flame(sh, 26.6, cy, fl, 2.0)
    # Rumpf: Tropfen mit Schnabel
    sh.part(sh.poly([(2.0, cy + 0.4), (8, cy - 2.6), (15, cy - 3.6), (22, cy - 2.8), (23, cy + 2.6), (15, cy + 3.4), (8, cy + 2.6)]), ST(), 8, 2.8, 3.4)
    sh.part(sh.poly([(1.4, cy + 0.4), (6.4, cy - 1.0), (6.4, cy + 1.6)]), CU(), 12, 0.8, 1.0)                # Bugspitze
    sh.groove(sh.line(9.6, cy - 2.8, 9.2, cy + 2.6, 0.3), 0.45); sh.groove(sh.line(18.4, cy - 3.0, 18.6, cy + 2.8, 0.3), 0.45)
    # Kanzel
    sh.part(sh.ell(12.6, cy - 1.7, 3.6, 1.9), GLS(), 13, 1.2, 1.8)
    sh.flat(sh.box(10.8, cy - 2.6, 12.6, cy - 2.0), WHT(), 1, 70)
    # vorderer (unterer) Sichelfluegel
    sh.part(sh.poly([(11, cy + 1.6), (20.4, cy + 1.8), (28.6, dn - 0.4), (25.2, dn + 0.8), (14.6, cy + 4.6 * roll + 1.2)]), ST(), 14, 1.4, 2.0)
    sh.part(sh.poly([(24.0, dn - 1.6), (28.6, dn - 0.4), (25.2, dn + 0.8), (22.4, dn - 0.2)]), RD(), 17, 0.7, 1.0)
    sh.groove(sh.line(15, cy + 2.6 * roll + 1.6, 23.6, dn - 1.8, 0.3), 0.4)
    # Bordkanone, Lichter
    sh.part(sh.cap(13.6, cy + 3.4, 5.6, cy + 3.8, 0.75), GUN(), 16, 0.7, 0.7)
    sh.flat(sh.ell(16.6, cy + 0.6, 0.8, 0.7), YL(), 1.0, 71)
    sh.flat(sh.ell(20.6, cy + 0.4, 0.8, 0.7), RG(), 1.0, 71)
    return _fit(_clean(sh.render(outline=1, outline_hi=9)), 32, 24)


# ============================================================ Abfangjaeger 32 x 24
def dart(f=0):
    sh = Sheet(32, 24)
    fl = (5.2, 3.4, 6.0, 4.2)[f % 4]
    cy = 12.0
    # Heckflossen (hinten, dunkel) und Nachbrenner
    sh.part(sh.poly([(18, cy - 2), (24.6, cy - 2.2), (27.6, cy - 8.6), (24.6, cy - 8.2)]), RD(), 2, 0.9, 1.3)
    sh.part(sh.poly([(18, cy + 2), (24.6, cy + 2.2), (27.6, cy + 8.6), (24.6, cy + 8.2)]), RD(), 2, 0.9, 1.3, bias=-0.15)
    for dy in (-1.9, 1.9):
        sh.part(sh.cap(20.6, cy + dy, 25.2, cy + dy, 1.7), GUN(), 3, 1.4, 1.6)
        sh.part(sh.box(24.6, cy + dy - 1.9, 26.0, cy + dy + 1.9, 0.4), CU(), 6, 0.7, 0.7)
        _flame(sh, 26.2, cy + dy, fl - abs(dy) * 0.3, 1.3)
    # Nadelrumpf
    sh.part(sh.poly([(0.6, cy + 0.2), (9, cy - 1.9), (21, cy - 2.9), (24, cy - 2.2), (24, cy + 2.4), (21, cy + 3.1), (9, cy + 2.1)]), ST(), 8, 2.4, 3.0)
    sh.part(sh.poly([(0.4, cy + 0.2), (5.4, cy - 0.9), (5.4, cy + 1.3)]), YL(), 12, 0.6, 0.8)                 # Bugdorn
    for x in (7.6, 14.8, 19.6):
        sh.groove(sh.line(x, cy - 2.6, x - 0.2, cy + 2.8, 0.28), 0.45)
    # Ruecken: Kanzelschlitz und Rueckenwulst
    sh.part(sh.poly([(8.4, cy - 2.0), (15.4, cy - 3.3), (17.4, cy - 2.4), (9.4, cy - 0.9)]), GLS(), 13, 0.8, 1.3)
    sh.flat(sh.box(10.2, cy - 2.2, 12.2, cy - 1.7), WHT(), 1, 70)
    sh.part(sh.cap(16.4, cy - 3.2, 23, cy - 3.4, 0.9), STD(), 11, 0.8, 0.9)
    # Stummelfluegel mit Raketen
    sh.part(sh.poly([(11.6, cy + 1.6), (18.6, cy + 1.8), (21.4, cy + 6.4), (16.6, cy + 6.0)]), ST(), 14, 1.1, 1.6)
    sh.part(sh.cap(11.4, cy + 6.4, 19.4, cy + 6.6, 0.95), GUN(), 16, 0.9, 0.9)
    sh.part(sh.poly([(9.4, cy + 6.4), (11.6, cy + 5.6), (11.6, cy + 7.3)]), RD(), 17, 0.5, 0.6)
    sh.part(sh.poly([(13.6, cy - 2.6), (18.4, cy - 2.8), (20.2, cy - 6.0), (17.2, cy - 5.6)]), STD(), 5, 0.9, 1.3)   # ferner Fluegel
    # Bordkanone unter dem Bug, Lufteinlauf, Warnstreifen, Lichter
    sh.part(sh.cap(10.6, cy + 2.6, 3.6, cy + 2.4, 0.6), GUN(), 12, 0.6, 0.6)
    sh.part(sh.poly([(15.2, cy + 1.2), (19.2, cy + 1.2), (19.8, cy + 2.8), (15.6, cy + 2.6)]), GUN(), 12.5, 0.4, 0.6, bias=-0.3)
    sh.part(sh.box(20.2, cy - 2.4, 21.8, cy + 2.6), YL(), 13, 0.4, 0.5)
    sh.flat(sh.box(20.2, cy - 0.6, 21.8, cy + 0.6), BLK(), 0, 71)
    sh.flat(sh.ell(6.8, cy + 0.1, 0.8, 0.7), RG(), 1.0, 72)
    sh.flat(sh.ell(26.0, cy - 8.0, 0.8, 0.8), CG() if f % 2 else RG(), 1.0, 72)
    return _fit(_clean(sh.render(outline=1, outline_hi=9)), 32, 24)


# ============================================================ Geschoss 16 x 10 (handgesetzt)
_FK = {"r": 13, "o": 5, "y": 14, "w": 12, "d": 2}
_FIRE = [[
    "................",
    "....drrrd.......",
    "..droooordd.....",
    ".droyyyyoorrd...",
    ".roywwwyyoorrdd.",
    ".roywwwyyooorrrd",
    ".droyyyyoorrd...",
    "..droooordd.....",
    "....drrrd.......",
    "................"], [
    "................",
    "....drrd....r...",
    "..drooooordd....",
    ".droyywyyoord.d.",
    ".roywwwwyoorrd..",
    ".roywwwwyyoorrdd",
    ".droyywyyoordd..",
    "..drooooord..r..",
    "....drrd........",
    "................"]]


def fireball(f=0):
    return _fit(from_ascii(_FIRE[f % 2], _FK), 16, 10)


# ============================================================ Explosion 32 x 32
def _pn(N, cells, seed):
    g = np.random.default_rng(seed).random((cells + 2, cells + 2))
    y = np.arange(N) * cells / N
    y0 = np.floor(y).astype(int); fr = y - y0; fr = fr * fr * (3 - 2 * fr)
    fy, fx = fr[:, None], fr[None, :]
    a = g[y0][:, y0]; b = g[y0][:, y0 + 1]; c = g[y0 + 1][:, y0]; d = g[y0 + 1][:, y0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def _ball(out, cx, cy, r, heat, seed, gain=1.0):
    """ein Feuerball: heat 1 = weissgluehend, 0 = nur noch Rauch"""
    N = out.shape[0]
    yy, xx = np.mgrid[0:N, 0:N]
    nz = _pn(N, 6, seed)
    d = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy) + (nz - 0.5) * r * 0.5
    m = d <= r
    d2 = np.hypot(xx + 0.5 - (cx - r * 0.22), yy + 0.5 - (cy - r * 0.26))
    t = np.clip(1 - d2 / (r * 1.0), 0, 1) ** 1.1
    tone = np.clip((0.22 + 0.9 * t) * (0.25 + 0.75 * heat) + 0.12 * (1 - heat) * (nz - 0.3), 0, 1)
    tone = np.clip(tone * gain, 0, 1)
    ramp = np.array([2, 3, 13, 4, 5, 14, 6, 12])
    b = BAY[yy % 4, xx % 4]
    idx = np.clip(np.floor(tone * (len(ramp) - 1) + (b - 0.5) * 0.6 + 0.5), 0, len(ramp) - 1).astype(int)
    col = ramp[idx]
    out[m] = col[m]


def _rim(out):
    """dunkler Rauchrand nur um die gesamte Wolke, nicht um jeden Ball"""
    m = out > 0
    p = np.pad(m, 1)
    inner = p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    edge = m & ~inner
    out[edge & np.isin(out, (13, 4, 5, 14, 6, 12))] = 3
    out[edge & (out == 3) & (np.roll(m, -1, 0) & np.roll(m, -1, 1))] = 2      # unten/rechts dunkler
    return out


def explosion(f=0):
    N = 32
    out = np.zeros((N, N), np.uint8)
    rng = np.random.default_rng(40 + f)
    if f == 0:
        _ball(out, 17.5, 17.5, 5.0, 1.0, 1, 1.25); _ball(out, 14.5, 15.5, 5.4, 1.0, 2, 1.6)
        sparks, rs = 6, (8, 11)
    elif f == 1:
        _ball(out, 20, 20, 7.5, 0.8, 3); _ball(out, 11, 19, 6.5, 0.9, 4); _ball(out, 17, 11, 8.0, 1.0, 5)
        _ball(out, 14, 15, 4.5, 1.0, 6)
        sparks, rs = 10, (10, 14)
    elif f == 2:
        _ball(out, 22, 21, 8.0, 0.45, 7); _ball(out, 9.5, 21, 7.0, 0.5, 8); _ball(out, 20.5, 9.5, 7.5, 0.55, 9)
        _ball(out, 10, 10, 6.5, 0.6, 10); _ball(out, 16, 16, 7.0, 0.95, 11)
        sparks, rs = 12, (12, 15.5)
    else:
        _ball(out, 23.5, 22.5, 6.0, 0.0, 12, 0.7); _ball(out, 8.5, 22.5, 5.5, 0.0, 13, 0.8); _ball(out, 22, 8, 5.5, 0.0, 14, 0.8)
        _ball(out, 8.5, 8.5, 5.0, 0.05, 15, 0.9); _ball(out, 16, 16, 4.4, 0.3, 16)
        _ball(out, 15, 24.5, 3.2, 0.0, 17); _ball(out, 25, 15, 3.0, 0.0, 18); _ball(out, 15.5, 7, 2.8, 0.05, 19)
        sparks, rs = 9, (11, 15.5)
    _rim(out)
    if f == 0:
        for i in range(-8, 9):                                    # Blitzkreuz
            for (y, x) in ((15, 15 + i), (15 + i, 15)):
                if abs(i) > 3 and out[y, x] == 0:
                    out[y, x] = 14 if abs(i) < 7 else 5
    for _ in range(sparks):                                       # Funken
        a = rng.uniform(0, 2 * pi); rr = rng.uniform(*rs)
        y, x = int(16 + sin(a) * rr), int(16 + cos(a) * rr)
        if 1 <= y < N - 1 and 1 <= x < N - 1:
            out[y, x] = 14 if rng.random() > 0.4 else 12
            if rng.random() > 0.5:
                out[y, x - 1 if cos(a) > 0 else x + 1] = 5
    return out


# ============================================================ Gleiter des Helden 48 x 48 (Helden-Palette)
HD = 0.18
H_ST = lambda: Mat([2, 3, 4, 5, 6], dith=HD)
H_STD = lambda: Mat([1, 2, 3, 4], dith=HD)
H_RD = lambda: Mat([7, 8, 8, 9, 6], dith=HD)
H_GD = lambda: Mat([10, 10, 11, 6], dith=HD)
H_GN = lambda: Mat([1, 12, 12, 3, 4], dith=HD)
H_GL = lambda: Mat([1, 2, 13, 14, 15], dith=HD)
H_VS = lambda: Mat([13, 14, 15], "glow", dith=0.2)
H_FL = lambda: Mat([8, 9, 11, 15], "glow", dith=0.35)
H_BK = lambda: Mat([1])
H_WH = lambda: Mat([15])


def glider(f=0):
    """f 0/1 geradeaus (Flamme flackert), 2 Neigung nach oben, 3 Neigung nach unten. Bug bei (42, 21)."""
    sh = Sheet(48, 48)
    bank = {2: -1, 3: 1}.get(f, 0)
    fl = (4.4, 6.4, 5.4, 5.4)[f % 4]
    cy = 21.0
    fw = 3.4 - 2.2 * bank                       # ferner Fluegel (oberhalb): Neigung nach oben zeigt mehr Oberseite
    nw = 5.6 + 2.4 * bank                       # naher Fluegel (unterhalb)
    # ---- ferner Fluegel ----
    sh.part(sh.poly([(15, cy - 3.0), (25, cy - 3.2), (17.4, cy - 3.2 - fw), (11.6, cy - 3.0 - fw)]), H_STD(), 1, 0.9, 1.3)
    # ---- Seitenleitwerk mit roter Spitze ----
    sh.part(sh.poly([(8.4, cy - 2.6), (16.0, cy - 3.2), (11.4, cy - 10.0), (6.6, cy - 10.0)]), H_ST(), 3, 1.1, 1.6)
    sh.flat(sh.poly([(6.6, cy - 10.0), (11.4, cy - 10.0), (10.4, cy - 8.4), (6.9, cy - 8.4)]), H_RD(), 0.55, 40)
    sh.groove(sh.line(8.0, cy - 6.0, 13.0, cy - 6.0, 0.28), 0.4)
    # ---- Triebwerk: Duesenring, dunkler Spalt, Flamme ----
    sh.part(sh.box(5.4, cy - 3.2, 8.0, cy + 3.4, 0.5), H_GD(), 6, 1.0, 1.0)
    sh.flat(sh.poly([(5.4, cy - 2.6), (5.4, cy + 2.8), (5.4 - fl - 1.8, cy + 0.1)]), H_FL(), 0.25, 60)
    sh.flat(sh.poly([(5.4, cy - 1.7), (5.4, cy + 1.9), (5.4 - fl, cy + 0.1)]), H_FL(), 0.7, 61)
    sh.flat(sh.poly([(5.4, cy - 0.8), (5.4, cy + 1.0), (5.4 - fl * 0.5, cy + 0.1)]), H_FL(), 1.0, 62)
    # ---- Rumpf: schlanker Keil bis zum Bug bei (42, 21) ----
    hull = [(8.0, cy - 3.0), (16, cy - 3.8), (26, cy - 3.4), (34, cy - 2.0), (40, cy - 0.7), (42.4, cy + 0.1),
            (40, cy + 0.9), (33, cy + 2.3), (22, cy + 3.3), (12, cy + 3.6), (8.0, cy + 3.2)]
    sh.part(sh.poly(hull), H_ST(), 8, 3.4, 4.4)
    sh.shade(sh.poly([(9, cy + 1.6), (33, cy + 1.5), (39, cy + 0.9), (33, cy + 2.6), (22, cy + 3.6), (9, cy + 3.9)]), -0.38)   # Bauch im Schatten
    sh.flat(sh.box(8.0, cy - 3.2, 9.3, cy + 3.4), H_BK(), 0, 41)                                   # Spalt vor der Duese
    for x in (14.6, 20.6, 33.0):
        sh.groove(sh.line(x, cy - 3.6, x - 0.2, cy + 3.2, 0.42), 0.5)
    # untere Triebwerksgondel mit eigener Duese
    sh.part(sh.cap(9.6, cy + 4.6, 17.6, cy + 4.2, 1.7), H_GN(), 10, 1.4, 1.7)
    sh.part(sh.box(7.2, cy + 2.9, 9.0, cy + 6.4, 0.4), H_GD(), 13, 0.7, 0.7)
    sh.flat(sh.poly([(7.2, cy + 3.5), (7.2, cy + 5.9), (7.2 - fl * 0.75, cy + 4.7)]), H_FL(), 0.3, 60)
    sh.flat(sh.poly([(7.2, cy + 4.1), (7.2, cy + 5.3), (7.2 - fl * 0.45, cy + 4.7)]), H_FL(), 1.0, 61)
    # Bugkanone
    sh.part(sh.cap(31.0, cy + 2.9, 38.4, cy + 2.2, 0.55), H_GN(), 7, 0.5, 0.5)
    # Zierstreifen rot, Bugspitze gold
    sh.flat(sh.poly([(11, cy + 0.3), (32, cy + 0.2), (36.4, cy + 0.6), (32, cy + 1.2), (11, cy + 1.3)]), H_RD(), 0.6, 42)
    sh.part(sh.poly([(38.6, cy - 1.1), (42.4, cy + 0.1), (38.6, cy + 1.3)]), H_GD(), 12, 0.8, 1.0)
    # ---- Kanzel: Glasblase ueber der Rumpflinie, Spiegelung, Rahmen ----
    sh.part(sh.poly([(21.6, cy - 3.2), (24.6, cy - 6.3), (29.6, cy - 6.1), (35.4, cy - 1.8), (30, cy - 2.4)]), H_GL(), 14, 1.8, 2.4)
    sh.flat(sh.poly([(24.8, cy - 5.6), (28.2, cy - 5.5), (27.8, cy - 4.8), (24.4, cy - 4.8)]), H_WH(), 1, 70)
    sh.groove(sh.line(29.4, cy - 6.0, 30.4, cy - 2.6, 0.26), 0.55)
    # ---- naher Fluegel mit Kanonengondel ----
    sh.part(sh.poly([(17.0, cy + 1.8), (29.0, cy + 2.0), (19.6, cy + 2.0 + nw), (11.4, cy + 1.6 + nw)]), H_ST(), 17, 1.2, 1.8)
    sh.flat(sh.poly([(11.4, cy + 1.6 + nw), (19.6, cy + 2.0 + nw), (21.0, cy + 0.8 + nw), (12.2, cy + 0.4 + nw)]), H_RD(), 0.6, 43)
    sh.groove(sh.line(18.6, cy + 2.4, 14.6, cy + 0.6 + nw, 0.26), 0.4)
    gy = cy + 2.6 + nw
    sh.part(sh.cap(13.6, gy, 22.6, gy, 1.1), H_GN(), 22, 0.9, 1.0)
    sh.part(sh.box(22.0, gy - 1.2, 23.4, gy + 1.2, 0.4), H_GD(), 24, 0.6, 0.6)
    sh.part(sh.cap(23.4, gy, 27.6, gy, 0.5), H_GN(), 21, 0.5, 0.5)
    # ---- Lufteinlauf, Lichter ----
    sh.flat(sh.poly([(29.4, cy + 2.0), (33.4, cy + 1.8), (32.2, cy + 2.9), (29.0, cy + 3.2)]), H_BK(), 0, 44)
    sh.flat(sh.ell(12.4, cy - 1.4, 0.8, 0.7), H_VS(), 1.0, 71)
    sh.flat(sh.ell(8.6, cy - 9.2, 0.7, 0.7), H_VS(), 1.0, 72)
    return _fit(_clean(sh.render(outline=1, outline_hi=2)), 48, 48)


# ============================================================ Vorschau
def sheet(path="/tmp/air_all.png", scale=6):
    from PIL import Image
    import mock
    fgp = np.array([(0, 0, 0)] + list(mock.FG), np.uint8)
    hp = np.array([(0, 0, 0)] + list(mock.HERO), np.uint8)
    rows = [
        ([drone(i) for i in range(4)], fgp),
        ([swarm(i) for i in range(4)], fgp),
        ([dart(i) for i in range(4)], fgp),
        ([explosion(i) for i in range(4)] + [fireball(0), fireball(1)], fgp),
        ([glider(i) for i in range(4)], hp),
    ]
    W = max(sum(a.shape[1] + 4 for a in r) for r, _ in rows) + 4
    H = sum(max(a.shape[0] for a in r) + 4 for r, _ in rows) + 4
    out = []
    for bg in ((10, 8, 28), (112, 116, 128)):
        img = np.zeros((H, W, 3), np.uint8); img[:] = bg
        y = 4
        for r, pal in rows:
            x = 4
            for a in r:
                m = a > 0
                img[y:y + a.shape[0], x:x + a.shape[1]][m] = pal[a[m]]
                x += a.shape[1] + 4
            y += max(a.shape[0] for a in r) + 4
        out.append(img)
    img = np.concatenate(out, 1)
    Image.fromarray(img).resize((img.shape[1] * scale, img.shape[0] * scale), Image.NEAREST).save(path)
    return path


if __name__ == "__main__":
    print(sheet())
    for n, fn, sz, k in (("drone", drone, (24, 32), 4), ("swarm", swarm, (24, 32), 4), ("dart", dart, (24, 32), 4),
                         ("fireball", fireball, (10, 16), 2), ("explosion", explosion, (32, 32), 4), ("glider", glider, (48, 48), 4)):
        for i in range(k):
            a = fn(i)
            assert a.shape == sz and a.dtype == np.uint8, (n, a.shape)
    print("Groessen ok")
