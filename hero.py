"""The Lost Hero - Held (neu): schlanker, detaillierter, eigene Zeichnung.

build_hero() liefert dasselbe wie gen.build_hero():
    (bytes Sprite-Daten, Palette [15 x (r,g,b)], Anzahl Frames (26), Vorschau float(48, 13*48, 3))
Frames: 0-9 Laufen, 10 Sprung, 11 Stehen, 12 Ducken; 13-25 dasselbe gespiegelt (Blick links).
Gezeichnet wird 4-fach vergroessert mit fester Palette, dann per Mehrheit je Pixel verkleinert.
"""
import os, struct
import numpy as np
from math import sin, cos, pi

SPR_H = 48
SPR_W = 48
S = 4                      # Ueberabtastung
DUCK_DY = 7
MUZZLE_Y = 21              # Zeile der Kanonenmitte (Spiel-Engine)
MUZZLE_X = 42              # letzte Spalte der Kanone

# feste Palette (identisch zur bisherigen: 13-15 werden auch vom Schuss benutzt)
PAL = [(8, 9, 16), (24, 30, 48), (46, 58, 84), (80, 96, 124), (128, 146, 172), (222, 232, 244),
       (54, 28, 14), (112, 62, 28), (170, 108, 50), (226, 180, 116), (150, 120, 100), (32, 34, 46),
       (70, 150, 255), (160, 225, 255), (250, 255, 255)]
OUTL = 1
STEEL = [2, 3, 4, 5, 6]          # dunkel -> hell
STEEL_D = [2, 2, 3, 4, 5]        # abgewandte Glieder
COPPER = [7, 8, 9, 10]
COPPER_D = [7, 7, 8, 9]
GUN = [12, 3, 4, 5, 6]
DARKM = [12, 12, 2, 3]
LIGHT = np.array([-0.50, -0.62, 0.60])

N = SPR_W * S
YY, XX = np.mgrid[0:N, 0:N]
_BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
BT = _BAY[(YY // S) % 4, (XX // S) % 4]        # Rasterschwelle je Zielpixel (alle Teilpixel gleich)
PX = (XX + 0.5) / S
PY = (YY + 0.5) / S


class Canvas:
    """4-fach vergroesserte Zeichenflaeche: Farbindex + Gruppen-Nummer (fuer Innenkonturen)"""

    def __init__(self):
        self.a = np.zeros((N, N), np.uint8)
        self.g = np.zeros((N, N), np.uint8)
        self.grp = 1

    def _put(self, m, col):
        self.a[m] = col[m] if isinstance(col, np.ndarray) else col
        self.g[m] = self.grp

    def _bands(self, m, it, ramp):
        """Schattierung in Stufen mit geordnetem Raster zwischen Nachbarstufen (Metallglanz)"""
        n = len(ramp)
        kf = (np.clip(it, -0.35, 0.90) + 0.35) / 1.25 * n
        k = np.clip(np.floor(kf + (BT - 0.5) * 0.8).astype(int), 0, n - 1)
        col = np.array(ramp, np.uint8)[k]
        if n >= 3 and ramp[-1] == 5:
            col[it > 0.93] = 6              # kleines hartes Glanzlicht
        self._put(m, col)

    def cap(self, ax, ay, bx, by, r, ramp, r2=None, bias=0.0):
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        t = np.zeros_like(PX) if L2 < 1e-9 else np.clip(((PX - ax) * dx + (PY - ay) * dy) / L2, 0, 1)
        ox, oy = PX - (ax + t * dx), PY - (ay + t * dy)
        d = np.sqrt(ox * ox + oy * oy)
        rr = r if r2 is None else r + (r2 - r) * t
        m = d <= rr
        nx, ny = ox / np.maximum(rr, 1e-6), oy / np.maximum(rr, 1e-6)
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        self._bands(m, nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2] + bias, ramp)

    def ell(self, cx, cy, rx, ry, ramp, bias=0.0):
        nx, ny = (PX - cx) / rx, (PY - cy) / ry
        d2 = nx * nx + ny * ny
        nz = np.sqrt(np.clip(1 - d2, 0, 1))
        self._bands(d2 <= 1, nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2] + bias, ramp)

    def _polymask(self, pts):
        m = np.ones((N, N), bool)
        n = len(pts)
        ar = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
        sgn = 1 if ar > 0 else -1
        for i in range(n):
            x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
            m &= ((x1 - x0) * (PY - y0) - (y1 - y0) * (PX - x0)) * sgn >= 0
        return m

    def poly(self, pts, col):
        self._put(self._polymask(pts), col)

    def polyshade(self, pts, ramp, bias=0.0):
        """konvexes Polygon, quer wie ein Zylinder schattiert"""
        m = self._polymask(pts)
        xs = np.where(m, XX, N).min(1)
        xe = np.where(m, XX, -1).max(1)
        mid = (xs + xe) / 2.0
        half = np.maximum((xe - xs) / 2.0 + 0.5, 1)
        nx = (XX - mid[:, None]) / half[:, None]
        nz = np.sqrt(np.clip(1 - nx * nx, 0, 1))
        self._bands(m, nx * LIGHT[0] - 0.15 * LIGHT[1] + nz * LIGHT[2] + bias, ramp)

    def rect(self, x0, y0, x1, y1, col):
        self._put((PX >= x0) & (PX < x1) & (PY >= y0) & (PY < y1), col)

    def down(self):
        def mode(buf, keep0):
            b = buf.reshape(SPR_H, S, SPR_W, S).transpose(0, 2, 1, 3).reshape(SPR_H, SPR_W, S * S)
            out = np.zeros((SPR_H, SPR_W), np.uint8)
            for y in range(SPR_H):
                for x in range(SPR_W):
                    c = np.bincount(b[y, x], minlength=32)
                    if (S * S - c[0]) * 2 < S * S:
                        continue
                    c[0] = 0
                    out[y, x] = int(c.argmax())
            return out
        return mode(self.a, True), mode(self.g, True)


_UP = {2: 3, 3: 4, 4: 5, 7: 8, 8: 9, 12: 2}


def finish(f, g):
    """Kanten ohne Comic-Kontur: Schatten nur rechts/unten, auf der Lichtseite helle Materialkante"""
    o = f.copy()
    op0 = f > 0
    # Innen: Schatten des vorderen Teils faellt nach rechts/unten auf das hintere
    for dy, dx in ((0, -1), (-1, 0)):
        gn = np.roll(g, (-dy, -dx), (0, 1))
        m = (g > 0) & (gn > g)
        if dy == -1: m[0] = False
        if dx == -1: m[:, 0] = False
        o[m] = OUTL
    # Lichtkante: oben/links frei -> eine Stufe heller
    up = np.zeros_like(op0); lf = np.zeros_like(op0)
    up[1:] = ~op0[:-1]; up[0] = True
    lf[:, 1:] = ~op0[:, :-1]; lf[:, 0] = True
    lit = op0 & (up | lf) & (o != OUTL)
    lut = np.arange(16, dtype=np.uint8)
    for k, v in _UP.items():
        lut[k] = v
    o[lit] = lut[o[lit]]
    # Schattenkante: freies Pixel rechts von oder unter der Figur
    sh = np.zeros_like(op0)
    sh[:, 1:] |= op0[:, :-1]
    sh[1:] |= op0[:-1]
    o[sh & ~op0] = OUTL
    return o


def leg_pts(hx, hy, a, bend, L1=9.4, L2=9.2):
    kx, ky = hx + L1 * sin(a), hy + L1 * cos(a)
    s = a - bend
    return (kx, ky), (kx + L2 * sin(s), ky + L2 * cos(s)), s


ST = [2, 3, 4, 5]        # Stahl: dunkel -> hell (6 = Glanz)
ST_D = [12, 2, 3, 4]     # abgewandt
CO = [7, 8, 9]           # gedecktes Kupfer, nur Akzente
CO_D = [7, 7, 8]
DK = [1, 12, 2]          # dunkles Metall / Gelenke
STAND_HIP = None


def draw(c, hipy, ps):
    """Held, Blick nach rechts. Kanone fest auf MUZZLE_Y (+DUCK_DY beim Ducken)."""
    aF, aB, bF, bB = ps["aF"], ps["aB"], ps["bF"], ps["bB"]
    crouch = ps.get("crouch", False)
    HX = 21.0
    dy = int(round(hipy - STAND_HIP))      # Oberkoerper nur in ganzen Pixeln versetzen
    lx = int(ps.get("lean", 0))
    gy = MUZZLE_Y + (DUCK_DY if crouch else 0) + int(ps.get("gbob", 0))
    an = int(ps.get("ant", 0))
    hip = STAND_HIP + dy

    def T(x, y):
        return x + lx, y + dy

    def R(x0, y0, x1, y1, col):
        c.rect(x0 + lx, y0 + dy, x1 + lx, y1 + dy, col)

    kF, fF, sF = leg_pts(HX + 1.5, hip, aF, bF)
    kB, fB, sB = leg_pts(HX - 1.5, hip, aB, bB)

    def leg(h, k, f, s, st, co, dk, front):
        c.ell(h[0], h[1] - 0.3, 2.9, 2.6, dk)                             # Hueftgelenk
        c.cap(h[0], h[1], k[0], k[1], 3.0, st, r2=2.5)                    # Oberschenkel
        if front:                                                         # Oberschenkelplatte
            ux, uy = (k[0] - h[0]) / 9.4, (k[1] - h[1]) / 9.4
            c.cap(h[0] + ux * 2.5 + uy * 1.2, h[1] + uy * 2.5 - ux * 1.2, h[0] + ux * 6.0 + uy * 1.2, h[1] + uy * 6.0 - ux * 1.2, 1.2, [5])
        c.cap(k[0], k[1], f[0], f[1] - 0.5, 2.9, st, r2=2.7)              # kraeftiger Unterschenkel
        # Stiefel mit heller Kappe
        tilt = max(-0.45, min(0.45, s * 0.6))
        tx, ty = f[0] + 4.4 * cos(tilt), f[1] + 0.6 - 3.4 * sin(tilt)
        c.cap(f[0] - 0.8, f[1] + 0.6, tx, ty, 2.35, dk)
        c.cap(tx - 0.6, ty - 0.5, tx + 0.3, ty - 0.4, 1.3, [5] if front else [4])
        mx, my = k[0] + (f[0] - k[0]) * 0.70, k[1] + (f[1] - k[1]) * 0.70
        c.cap(mx - 2.2, my, mx + 2.2, my, 0.7, [dk[1]])                   # Manschette (dunkel)
        c.ell(k[0], k[1], 2.5, 2.5, dk)                                   # Kniegelenk
        c.poly([(k[0] - 0.4, k[1] - 2.6), (k[0] + 2.8, k[1] - 1.4), (k[0] + 2.9, k[1] + 1.6),
                (k[0] + 0.2, k[1] + 2.6)], co[1] if front else co[0])    # kantiger Knieschutz
        c.rect(k[0] + 0.6, k[1] - 1.6, k[0] + 1.8, k[1] - 0.6, co[2] if front else co[1])

    sw = ps.get("armsw")
    # ---- 1: hinterer Arm ----
    c.grp = 1
    sx, sy = T(18.5, 16.0)
    if sw is None:                         # stuetzt die Kanone von unten
        ex, ey = sx + 3.5, sy + 6.0
        c.cap(sx, sy, ex, ey, 2.2, ST_D)
        c.cap(ex, ey, 31.0, gy + 5.2, 2.0, ST_D)
        c.ell(31.5, gy + 5.0, 2.0, 1.8, DK)
    else:                                  # schwingt gegenlaeufig zum vorderen Bein
        ex, ey = sx - 4.2 * sin(sw), sy + 4.8
        hx2, hy2 = ex + 4.6 * sin(0.9 - sw * 0.9), ey + 4.6 * cos(0.9 - sw * 0.9)
        c.cap(sx, sy, ex, ey, 2.2, ST_D)
        c.cap(ex, ey, hx2, hy2, 2.0, ST_D)
        c.ell(hx2, hy2, 2.1, 2.1, DK)

    # ---- 2: Tornister mit 2 Duesen ----
    c.grp = 2
    if ps.get("flame"):
        c.poly([T(11.0, 25.0), T(16.0, 25.0), T(13.0, 31.0)], 9)
        c.poly([T(12.0, 25.0), T(15.0, 25.0), T(13.4, 28.5)], 10)
    R(11, 22, 13, 25, 12); R(14, 22, 16, 25, 12)
    R(11, 24, 13, 25, 2); R(14, 24, 16, 25, 2)
    c.polyshade([T(10.0, 13.0), T(17.0, 13.0), T(17.0, 23.0), T(10.0, 23.0)], ST_D)
    R(10, 13, 17, 14, 5)
    R(11, 16, 14, 17, 9); R(11, 19, 14, 20, 2)
    ax_, ay_ = T(11.5 + an, 8.5)
    c.cap(*T(11.5, 13.0), ax_, ay_, 0.5, [12])                            # Antenne (schwingt nach)
    R(11 + an, 7, 12 + an, 8, 9)

    # ---- 3: hinteres Bein ----
    c.grp = 3
    leg((HX - 1.5, hip), kB, fB, sB, ST_D, CO_D, [12, 12, 2], False)

    # ---- 4: vorderes Bein ----
    c.grp = 4
    leg((HX + 1.5, hip), kF, fF, sF, ST, CO, DK, True)

    # ---- 5: Becken + Oberkoerper ----
    c.grp = 5
    c.polyshade([T(17.0, 24.0), T(26.0, 24.0), T(25.0, 28.5), T(18.0, 28.5)], ST_D)
    c.polyshade([T(15.0, 13.0), T(28.0, 13.0), T(28.0, 18.0), T(25.5, 24.0), T(17.5, 24.0), T(15.0, 18.0)], ST)
    # Brustplatte: helle Oberkante, dunkle Unterkante
    c.polyshade([T(17.0, 14.0), T(28.0, 14.0), T(28.0, 18.0), T(26.0, 20.0), T(18.0, 20.0)], [3, 4, 4, 5])
    R(16, 13, 28, 14, 5); R(17, 13, 20, 14, 6)
    c.poly([T(18.0, 19.0), T(26.6, 19.0), T(26.0, 20.0), T(18.0, 20.0)], 2)
    R(18, 15, 20, 17, 14); R(18, 15, 19, 16, 15)                          # Energiezelle
    R(19, 21, 25, 22, 3)                                                  # Bauchsegment
    # Guertel mit Schnalle
    R(17, 23, 26, 25, 12); R(17, 23, 26, 24, 3)
    R(21, 23, 23, 25, 8); R(21, 23, 22, 24, 9)
    R(22, 16, 26, 17, 2); R(22, 18, 25, 19, 2)                            # Luftschlitze in der Brustplatte

    # ---- 6: Helm: schmal, mit Stirnwulst und schmalem Visierband ----
    c.grp = 6
    hx_, hy_ = T(22.0, 7.5)
    c.rect(hx_ - 2.0, hy_ + 4.0, hx_ + 1.5, hy_ + 6.0, 12)                # Hals
    c.ell(hx_ - 0.3, hy_, 4.2, 4.7, ST, bias=-0.05)
    c.poly([(hx_ - 5.6, hy_ - 3.2), (hx_ - 3.6, hy_ - 3.4), (hx_ - 3.8, hy_ + 0.8)], 3)   # Finne
    c.poly([(hx_ - 0.5, hy_ + 1.5), (hx_ + 4.0, hy_ + 1.5), (hx_ + 2.6, hy_ + 5.0), (hx_ - 0.5, hy_ + 5.0)], 2)  # Kinnpartie
    c.rect(hx_ + 0.5, hy_ + 2.5, hx_ + 2.5, hy_ + 3.5, 12)               # Atemgitter
    c.rect(hx_ - 1.0, hy_ - 1.5, hx_ + 4.6, hy_ - 0.5, 12)               # Stirnwulst wirft Schatten
    c.rect(hx_ - 0.5, hy_ - 0.5, hx_ + 4.6, hy_ + 0.5, 13)               # schmales Visierband
    c.rect(hx_ + 1.5, hy_ - 0.5, hx_ + 3.5, hy_ + 0.5, 14)
    c.rect(hx_ + 2.5, hy_ - 0.5, hx_ + 3.5, hy_ + 0.5, 15)
    c.rect(hx_ - 3.0, hy_ + 0.5, hx_ - 1.0, hy_ + 2.5, 2)                 # Ohrmodul
    c.rect(hx_ - 3.0, hy_ + 0.5, hx_ - 2.0, hy_ + 1.5, 8)

    # ---- 7: Armkanone (ersetzt den Unterarm) ----
    c.grp = 7
    shx, shy = T(23.0, 15.5)
    gy = gy + 0.5                       # Pixelmitte: Kanonenmitte genau auf Zeile MUZZLE_Y
    c.cap(shx, shy, 28.5, gy - 1.0, 2.4, ST)                              # Oberarm schraeg nach vorn-unten
    # Gehaeuse am Ellbogen: Zeilen gy-3 .. gy+3
    for (y0, y1, col) in ((-3.5, -2.5, 5), (-2.5, -1.5, 4), (-1.5, 0.5, 3), (0.5, 2.5, 2), (2.5, 3.5, 12)):
        c.rect(28.0, gy + y0, 33.0, gy + y1, col)
    c.rect(28.0, gy - 3.5, 29.0, gy - 2.5, 6)                             # Glanzpunkt
    c.rect(30.0, gy - 2.5, 31.0, gy + 3.5, 12)                            # Kuehlrippen
    c.rect(32.0, gy - 2.5, 33.0, gy + 3.5, 12)
    c.rect(29.0, gy - 1.5, 30.0, gy - 0.5, 14)                            # cyan Leuchtpunkt
    c.rect(29.0, gy + 3.5, 32.0, gy + 4.5, 2)                             # Magazin unten
    # Lauf im gelochten Mantel: Zeilen gy-1 .. gy+1
    c.rect(33.0, gy - 1.5, 39.0, gy - 0.5, 4)
    c.rect(33.0, gy - 0.5, 39.0, gy + 0.5, 3)
    c.rect(33.0, gy + 0.5, 39.0, gy + 1.5, 12)
    for hx3 in (34.0, 36.0, 38.0):
        c.rect(hx3, gy - 0.5, hx3 + 1.0, gy + 0.5, OUTL)
    c.rect(33.0, gy - 1.5, 34.0, gy - 0.5, 5)
    # Muendungsbremse: Spalten 39..41 (Kante auf 42), Kupfer nur als Ring oben/unten
    c.rect(39.0, gy - 2.5, MUZZLE_X, gy - 1.5, 9)
    c.rect(39.0, gy - 1.5, MUZZLE_X, gy + 1.5, 3)
    c.rect(39.0, gy - 1.5, 40.0, gy + 1.5, 4)
    c.rect(40.0, gy - 1.5, 41.0, gy + 1.5, 12)
    c.rect(39.0, gy + 1.5, MUZZLE_X, gy + 2.5, 7)
    c.rect(MUZZLE_X - 1.0, gy - 0.5, MUZZLE_X, gy + 0.5, OUTL)

    # ---- 8: kantiger Schulterpanzer, Kupfer nur als Unterkante ----
    c.grp = 8
    c.polyshade([(shx - 4.6, shy - 3.4), (shx + 2.4, shy - 4.6), (shx + 4.0, shy - 0.8),
                 (shx + 2.2, shy + 2.6), (shx - 4.2, shy + 2.0)], ST, bias=-0.12)
    c.poly([(shx - 4.2, shy + 1.0), (shx + 2.6, shy + 1.6), (shx + 2.2, shy + 2.6), (shx - 4.2, shy + 2.0)], 8)
    c.rect(shx - 3.5, shy - 3.0, shx - 2.5, shy - 2.0, 6)
    c.rect(shx + 0.5, shy - 0.5, shx + 1.5, shy + 0.5, 12)                # Niete


# Rennzyklus eines Beins ueber 10 Bilder: (Oberschenkelwinkel, Kniebeugung)
#  0 Aufsetzen  1 Tief (Abfedern)  2 Stand unter der Huefte  3 Abdruck  4 Abheben
#  5 Rueckschwung (Ferse hoch)  6 Durchschwung  7 Knie hoch  8 Ausholen  9 Strecken
# In den Standbildern 0-4 wandert der Fuss je Bild rund 4 px nach hinten (kein Rutschen).
RUN = [(0.55, 0.15), (0.75, 0.95), (0.22, 0.44), (-0.10, 0.25), (-0.35, 0.20),
       (-0.25, 1.30), (0.35, 1.90), (0.90, 1.70), (1.00, 1.00), (0.80, 0.45)]
GBOB = [0, 1, 0, -1, 0, 0, 1, 0, -1, 0]        # Kanone wippt +-1, im Mittel 0
ANT = [0, -1, -1, 0, 1, 0, -1, -1, 0, 1]       # Antenne schwingt nach


def poses():
    out = []
    for i in range(10):
        j = (i + 5) % 10
        out.append(dict(aF=RUN[i][0], bF=RUN[i][1], aB=RUN[j][0], bB=RUN[j][1],
                        lean=1, armsw=0.95 * cos(2 * pi * (j - 9) / 10), gbob=GBOB[i], ant=ANT[i]))
    out.append(dict(aF=1.35, aB=-0.40, bF=1.90, bB=0.55, lean=1, flame=True))            # 10 Sprung
    out.append(dict(aF=0.34, aB=-0.30, bF=0.20, bB=0.06, lean=0))                         # 11 Stehen
    out.append(dict(aF=1.30, aB=-0.12, bF=1.42, bB=1.32, lean=1, crouch=True))            # 12 Ducken
    return out


def hip_for(ps, ground=47.0):
    """Huefthoehe so, dass die Sohle des tieferen Fusses auf dem Boden steht"""
    _, fF, _ = leg_pts(0, 0, ps["aF"], ps["bF"])
    _, fB, _ = leg_pts(0, 0, ps["aB"], ps["bB"])
    return ground - (max(fF[1], fB[1]) + 3.0)


def render_frames():
    global STAND_HIP
    frames = []
    ps_all = poses()
    STAND_HIP = hip_for(ps_all[11])
    for ps in ps_all:
        hip = hip_for(ps)
        if ps.get("crouch"):
            hip = STAND_HIP + DUCK_DY
        c = Canvas()
        draw(c, hip, ps)
        frames.append(finish(*c.down()))
    return frames


def build_hero():
    try:
        import gen
        gen.DUCK_DY = DUCK_DY            # gen.main() schreibt DUCK_DY nach consts.i
    except Exception:
        pass
    frames = render_frames()
    frames += [f[:, ::-1] for f in frames]          # Blick nach links
    data = bytearray()
    for f in frames:
        for s in range(3):
            part = f[:, s * 16:(s + 1) * 16]
            for spr in range(2):            # gerades Sprite: Bits 0,1 ; ungerades (attached): Bits 2,3
                data += struct.pack(">HH", 0, 0)
                for y in range(SPR_H):
                    row = part[y]
                    a = b = 0
                    for x in range(16):
                        v = int(row[x])
                        if spr == 0:
                            a |= (v & 1) << (15 - x); b |= ((v >> 1) & 1) << (15 - x)
                        else:
                            a |= ((v >> 2) & 1) << (15 - x); b |= ((v >> 3) & 1) << (15 - x)
                    data += struct.pack(">HH", a, b)
                data += struct.pack(">HH", 0, 0)
    pal = [tuple(c) for c in PAL]
    parr = np.array(pal, float) / 255
    prev = np.concatenate([np.where((f > 0)[..., None], parr[np.maximum(f.astype(int) - 1, 0)], 0.1) for f in frames[:13]], axis=1)
    return bytes(data), pal, len(frames), prev


if __name__ == "__main__":
    from PIL import Image
    data, pal, n, prev = build_hero()
    bdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build")
    Image.fromarray((np.clip(prev, 0, 1) * 255).astype(np.uint8)).save(os.path.join(bdir, "preview_hero_neu.png"))
    fr = render_frames()
    parr = np.array([(26, 26, 26)] + [tuple(c) for c in PAL], np.uint8)
    gif = [Image.fromarray(parr[f.astype(int)]).resize((288, 288), Image.NEAREST) for f in fr[:10]]
    gif[0].save(os.path.join(bdir, "hero_run.gif"), save_all=True, append_images=gif[1:], duration=60, loop=0)
    print("Frames", n, "Bytes", len(data), "je Frame", len(data) // n)
    for i, f in enumerate(fr):
        ys, xs = np.where(f > 0)
        gun = np.where(f[:, 41] > 0)[0]
        print(i, "x", xs.min(), xs.max(), "y", ys.min(), ys.max(), "Farben", len(set(f.ravel())) - 1,
              "Muendung", (gun.min() + gun.max()) / 2 if len(gun) else None)
