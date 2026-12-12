"""The Lost Hero - neue Zeichenmethode (Stiltest 0.11).

Jedes Objekt entsteht aus Platten mit Hoehenprofil (gewoelbt / abgekantet). Metall spiegelt einen
Himmel-Horizont-Boden-Verlauf (der typische Chromglanz), Fels wird matt und hart von links oben
beleuchtet. Gerechnet wird 4-fach vergroessert, dann je Pixel auf feste Farbrampen gelegt und mit
einem geordneten Raster gemischt. Kontur aussen, dunkle Trennkanten zwischen den Teilen.
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

S = 4
BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32
LIGHT = np.array([-0.52, -0.62, 0.58]); LIGHT /= np.linalg.norm(LIGHT)
HALF = LIGHT + np.array([0, 0, 1.0]); HALF /= np.linalg.norm(HALF)


class Mat:
    """Material: ramp = Palettenindizes dunkel -> hell, kind = 'chrome' | 'matte' | 'glow'"""

    def __init__(s, ramp, kind="chrome", dith=0.5):
        s.ramp = list(ramp); s.kind = kind; s.dith = dith


class Sheet:
    def __init__(s, w, h, k=1.0, ox=0.0, oy=0.0):
        s.w, s.h = w, h
        s.k, s.ox, s.oy = k, ox, oy          # Massstab und Versatz fuer alle Formen
        s.W, s.H = w * S, h * S
        s.z = np.full((s.H, s.W), -1e9)
        s.pid = np.zeros((s.H, s.W), np.int32)
        s.tone = np.zeros((s.H, s.W))
        s.mats = [None]
        yy, xx = np.mgrid[0:s.H, 0:s.W]
        s.X = (xx + 0.5) / S; s.Y = (yy + 0.5) / S

    # ---------- Masken (in 1x-Koordinaten) ----------
    def poly(s, pts):
        im = Image.new("L", (s.W, s.H), 0)
        ImageDraw.Draw(im).polygon([((x * s.k + s.ox) * S, (y * s.k + s.oy) * S) for x, y in pts], fill=255)
        return np.array(im) > 0

    def ell(s, cx, cy, rx, ry):
        cx, cy, rx, ry = cx * s.k + s.ox, cy * s.k + s.oy, rx * s.k, ry * s.k
        return ((s.X - cx) / rx) ** 2 + ((s.Y - cy) / ry) ** 2 <= 1

    def cap(s, ax, ay, bx, by, r, r2=None):
        r2 = r if r2 is None else r2
        ax, ay, bx, by, r, r2 = ax * s.k + s.ox, ay * s.k + s.oy, bx * s.k + s.ox, by * s.k + s.oy, r * s.k, r2 * s.k
        abx, aby = bx - ax, by - ay
        L2 = abx * abx + aby * aby + 1e-9
        t = np.clip(((s.X - ax) * abx + (s.Y - ay) * aby) / L2, 0, 1)
        d = np.hypot(s.X - (ax + t * abx), s.Y - (ay + t * aby))
        return d <= r + (r2 - r) * t

    def box(s, x0, y0, x1, y1, rad=0.0):
        x0, y0, x1, y1 = x0 * s.k + s.ox, y0 * s.k + s.oy, x1 * s.k + s.ox, y1 * s.k + s.oy
        m = (s.X >= x0) & (s.X <= x1) & (s.Y >= y0) & (s.Y <= y1)
        if rad:
            m = ndi.binary_opening(m, iterations=1) if rad < 0.5 else s._round(m, rad)
        return m

    def _round(s, m, rad):
        d = ndi.distance_transform_edt(m) / S
        core = d >= rad
        return ndi.distance_transform_edt(~core) / S <= rad

    # ---------- Teile ----------
    def part(s, mask, mat, base=0.0, hmax=2.0, bevel=2.0, profile="dome", tilt=(0, 0), bias=0.0):
        """mask: bool-Feld; liefert die Teilnummer"""
        if not mask.any():
            return 0
        d = ndi.distance_transform_edt(mask) / S
        k = np.clip(d / max(bevel, 1e-6), 0, 1)
        if profile == "dome":
            hgt = hmax * np.sqrt(np.clip(1 - (1 - k) ** 2, 0, 1))
        elif profile == "bevel":
            hgt = hmax * k
        else:
            hgt = np.zeros_like(k)
        hgt = hgt + tilt[0] * (s.X - s.X[mask].mean()) + tilt[1] * (s.Y - s.Y[mask].mean())
        gy, gx = np.gradient(hgt, 1.0 / S)
        nz = 1.0 / np.sqrt(gx * gx + gy * gy + 1)
        nx, ny = -gx * nz, -gy * nz
        if mat.kind == "chrome":
            u = 2 * nz * ny                        # y der Spiegelrichtung (negativ = nach oben)
            sky = 0.56 + 0.44 * (1 - np.clip(-u, 0, 1)) ** 1.6
            gnd = 0.06 + 0.34 * np.clip(u, 0, 1) ** 0.8
            tone = np.where(u < 0, sky, gnd)
            slope = np.clip((1 - nz) / 0.05, 0, 1)
            side = 0.62 + 0.25 * np.clip(-nx, -1, 1)
            tone = tone * slope + (0.60 + 0.0 * tone) * (1 - slope)
            tone = tone * 0.8 + side * 0.2
            spec = np.clip(nx * HALF[0] + ny * HALF[1] + nz * HALF[2], 0, 1) ** 22
            tone = tone + spec * 0.85
        elif mat.kind == "matte":
            diff = np.clip(nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2], 0, 1)
            tone = 0.08 + 0.98 * diff ** 0.9
            spec = np.clip(nx * HALF[0] + ny * HALF[1] + nz * HALF[2], 0, 1) ** 16
            tone = tone + spec * 0.25
        else:                                      # glow: hell in der Mitte
            tone = 0.35 + 0.65 * k
        tone = np.clip(tone + bias, 0, 1)
        zz = base + hgt
        upd = mask & (zz >= s.z)
        s.mats.append(mat)
        p = len(s.mats) - 1
        s.z[upd] = zz[upd]; s.pid[upd] = p; s.tone[upd] = tone[upd]
        return p

    def groove(s, mask, amount=0.45):
        """eingravierte Linie: oben dunkel, darunter heller Rand"""
        m = mask & (s.pid > 0)
        s.tone[m] = np.clip(s.tone[m] - amount, 0, 1)
        lit = np.roll(m, S, axis=0) & ~m & (s.pid > 0)
        s.tone[lit] = np.clip(s.tone[lit] + amount * 0.5, 0, 1)

    def line(s, ax, ay, bx, by, r=0.3):
        return s.cap(ax, ay, bx, by, r)

    def shade(s, mask, d):
        m = mask & (s.pid > 0)
        s.tone[m] = np.clip(s.tone[m] + d, 0, 1)

    def flat(s, mask, mat, tone=1.0, base=50.0):
        """flaches Detail (Licht, Markierung) ganz oben"""
        s.mats.append(mat)
        p = len(s.mats) - 1
        s.z[mask] = base; s.pid[mask] = p; s.tone[mask] = tone
        return p

    # ---------- Ausgabe ----------
    def render(s, outline=1, inner=True, ox=0, oy=0, outline_hi=0):
        """-> Indexbild (0 = durchsichtig)"""
        h, w = s.h, s.w
        pid = s.pid.reshape(h, S, w, S).transpose(0, 2, 1, 3).reshape(h, w, S * S)
        tone = s.tone.reshape(h, S, w, S).transpose(0, 2, 1, 3).reshape(h, w, S * S)
        zz = s.z.reshape(h, S, w, S).transpose(0, 2, 1, 3).reshape(h, w, S * S)
        cov = (pid > 0).mean(2)
        out = np.zeros((h, w), np.uint8)
        P = np.zeros((h, w), np.int32); T = np.zeros((h, w)); Z = np.full((h, w), -1e9)
        for y in range(h):
            for x in range(w):
                if cov[y, x] < 0.5:
                    continue
                ids = pid[y, x]
                vals, cnt = np.unique(ids[ids > 0], return_counts=True)
                p = vals[cnt.argmax()]
                sel = ids == p
                P[y, x] = p; T[y, x] = tone[y, x][sel].mean(); Z[y, x] = zz[y, x][sel].mean()
        mask = P > 0
        # Kontaktschatten: neben einem deutlich hoeheren Teil (oben/links davon liegt Licht)
        for dy, dx in ((-1, 0), (0, -1)):
            nb = np.roll(np.roll(Z, -dy, 0), -dx, 1)      # Nachbar oben / links
            pn = np.roll(np.roll(P, -dy, 0), -dx, 1)
            sh = mask & (pn > 0) & (pn != P) & (nb > Z + 0.8)
            T[sh] -= 0.22
        T = np.clip(T, 0, 1)
        yy, xx = np.mgrid[0:h, 0:w]
        b = BAY[(yy + oy) % 4, (xx + ox) % 4]
        for p in np.unique(P[mask]):
            m = P == p
            mat = s.mats[p]
            n = len(mat.ramp)
            lvl = T[m] * (n - 1)
            idx = np.clip(np.floor(lvl + (b[m] - 0.5) * mat.dith + 0.5), 0, n - 1).astype(int)
            out[m] = np.array(mat.ramp)[idx]
        if inner:                                          # Trennkante: unteres/rechtes Teil bekommt seine dunkelste Stufe
            for dy, dx in ((-1, 0), (0, -1)):
                nb = np.roll(np.roll(Z, -dy, 0), -dx, 1)
                pn = np.roll(np.roll(P, -dy, 0), -dx, 1)
                e = mask & (pn > 0) & (pn != P) & (nb > Z + 1.5)
                for p in np.unique(P[e]):
                    mm = e & (P == p)
                    out[mm] = s.mats[p].ramp[0]
        if outline:
            pm = np.pad(mask, 1)
            ol = (pm[:-2, 1:-1] | pm[2:, 1:-1] | pm[1:-1, :-2] | pm[1:-1, 2:]) & ~mask
            out[ol] = outline
            if outline_hi:                                 # Lichtseite (oben/links) mit hellerer Kontur
                lit = ol & (pm[2:, 1:-1] | pm[1:-1, 2:]) & ~(pm[:-2, 1:-1] | pm[1:-1, :-2])
                out[lit] = outline_hi
        return out


def from_ascii(rows, key):
    """Handgesetzte Pixel: Zeichen -> Palettenindex ('.' = durchsichtig)"""
    h = len(rows); w = max(len(r) for r in rows)
    a = np.zeros((h, w), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != "." and ch != " ":
                a[y, x] = key[ch]
    return a


def to_rgb(idx, pal, bg=None):
    pal = np.array([(0, 0, 0)] + list(pal), np.uint8)
    img = pal[idx]
    if bg is not None:
        img = np.where((idx > 0)[..., None], img, bg)
    return img
