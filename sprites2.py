"""The Lost Hero - Gegner, Boss und Objekte, Fassung 3 (0.10): ernster Stil.

Gezeichnet wird 4-fach vergroessert mit schattierten Grundformen, dann auf die feste
15-Farben-Palette heruntergerechnet: Zwischentoene werden gerastert (Bayer), die Kontur
liegt nur auf der Schattenseite (unten/rechts).
"""
import numpy as np
from math import sin, cos, pi

S = 4

# Feste Vordergrund-Palette (Farbe 1..15). 2-8 gehoeren der Landschaft, 9-15 Technik/Effekten.
FGPAL = [
    (8, 9, 16), (40, 22, 22), (78, 40, 30), (128, 70, 42), (186, 112, 52), (232, 170, 86),
    (12, 48, 56), (32, 116, 120), (30, 36, 50), (62, 74, 96), (120, 136, 160), (226, 232, 240),
    (230, 50, 90), (255, 170, 40), (40, 210, 220),
]
P = [None] + [np.array(c, float) / 255 for c in FGPAL]
BAY4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32


def ramp_of(cols, sub=3):
    """Farbrampe mit Zwischentoenen (werden beim Herunterrechnen gerastert)"""
    out = []
    for a, b in zip(cols, cols[1:]):
        for k in range(sub):
            out.append(a + (b - a) * k / sub)
    out.append(cols[-1])
    return np.array(out)


def M(*ids):
    return ramp_of([P[i] for i in ids])


STEEL = M(1, 9, 10, 11, 12)
DSTEEL = M(1, 9, 9, 10)
LSTEEL = M(9, 10, 11, 12)
REDM = M(2, 13, 14, 6)
ORNG = M(3, 14, 6, 12)
GRN = M(1, 7, 8, 6)
BRWN = M(2, 3, 4, 5, 6)
TAN = M(3, 4, 5, 6)
CYN = M(9, 15, 12)
FIREM = M(13, 14, 6, 12)
BLK = M(1, 1)
EYE = M(13, 14, 12)

DPAIRS = np.zeros((15, 15), bool)
for _a, _b in ((1, 9), (9, 10), (10, 11), (11, 12), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (1, 7), (7, 8), (8, 6),
               (2, 13), (1, 13), (13, 14), (14, 6), (3, 14), (9, 15), (15, 12), (2, 9)):
    DPAIRS[_a - 1, _b - 1] = DPAIRS[_b - 1, _a - 1] = True

_ns = {}


def _g(w, h):
    import gen
    k = (w, h)
    if k not in _ns:
        g = gen.ns_for(w * S, h * S)
        g["SUN"] = np.zeros(3)
        _ns[k] = g
    return _ns[k]


class Pen:
    """Zeichenhelfer in 1x-Koordinaten auf der 4x-Flaeche (k = Massstab, ox/oy = Versatz)"""

    def __init__(s, g, k=1.0, ox=0.0, oy=0.0, blk=None):
        s.g = g; s.k = k; s.ox = ox; s.oy = oy
        s.blk = BLK if blk is None else blk

    def sub(s, k=1.0, ox=0.0, oy=0.0):
        return Pen(s.g, s.k * k, s.ox + ox * s.k, s.oy + oy * s.k, s.blk)

    def X(s, x): return (x * s.k + s.ox) * S
    def Y(s, y): return (y * s.k + s.oy) * S
    def L(s, r): return r * s.k * S

    def ell(s, cx, cy, rx, ry, mat, ol=0.0, **kw):
        if ol:
            s.g["ell"](s.X(cx), s.Y(cy), s.L(rx) + ol * S, s.L(ry) + ol * S, s.blk, emis=True)
        if "seams" in kw:
            kw["seams"] = s.L(kw["seams"])
        s.g["ell"](s.X(cx), s.Y(cy), s.L(rx), s.L(ry), mat, **kw)

    def cap(s, ax, ay, bx, by, r, mat, ol=0.0, **kw):
        if ol:
            s.g["cap"](s.X(ax), s.Y(ay), s.X(bx), s.Y(by), s.L(r) + ol * S, s.blk, emis=True)
        if "rings" in kw:
            kw["rings"] = s.L(kw["rings"])
        s.g["cap"](s.X(ax), s.Y(ay), s.X(bx), s.Y(by), s.L(r), mat, **kw)

    def poly(s, pts, mat, t=0.5, ol=0.0):
        P2 = [(s.X(x), s.Y(y)) for x, y in pts]
        if ol:
            cx = sum(p[0] for p in P2) / len(P2); cy = sum(p[1] for p in P2) / len(P2)
            big = []
            for x, y in P2:
                d = max(1e-6, np.hypot(x - cx, y - cy))
                big.append((x + (x - cx) / d * ol * 1.4 * S, y + (y - cy) / d * ol * 1.4 * S))
            s.g["poly"](big, s.blk, lambda A, B: 0 * A, edge=False)
        s.g["poly"](P2, mat, lambda A, B: t + 0 * A, edge=False)

    def rect(s, x0, y0, x1, y1, mat, t=0.5, ol=0.0):
        s.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], mat, t, ol)

    def grad(s, pts, mat, t0, t1, ol=0.0):
        """Polygon mit senkrechtem Verlauf (oben t0, unten t1)"""
        ys = [s.Y(p[1]) for p in pts]; ya, yb = min(ys), max(ys)
        if ol:
            s.poly(pts, s.blk, 0, ol=ol)
        s.g["poly"]([(s.X(x), s.Y(y)) for x, y in pts], mat,
                    lambda A, B: t0 + (t1 - t0) * (B - ya) / max(1.0, yb - ya), edge=False)

    def line(s, ax, ay, bx, by, mat=None, r=0.32):
        s.g["cap"](s.X(ax), s.Y(ay), s.X(bx), s.Y(by), max(r * S, s.L(r)), s.blk if mat is None else mat, emis=True)

    def dot(s, x, y, mat, r=0.55, t=1.0):
        s.g["ell"](s.X(x), s.Y(y), s.L(r), s.L(r), mat, emis=True, bias=t - 0.5)


def render_idx(w, h, fn, pal, blk=None, dither=True, full_outline=False):
    """zeichnet und rechnet auf die Palette 'pal' (Liste rgb 0..1, Farbe 1 = dunkelste) herunter"""
    g = _g(w, h)
    g["begin"]()
    fn(Pen(g, blk=blk))
    col = g["cur"].col[:h * S, :w * S]; a = g["cur"].a[:h * S, :w * S]
    af = a.reshape(h, S, w, S).astype(float)
    cov = af.mean((1, 3))
    cs = (col.reshape(h, S, w, S, 3) * af[..., None]).sum((1, 3)) / np.maximum(af.sum((1, 3)), 1)[..., None]
    mask = cov >= 0.5
    pal = np.array(pal)
    d = ((cs[:, :, None, :] - pal[None, None]) ** 2).sum(3)
    i1 = d.argmin(2)
    idx = i1 + 1
    if dither:
        # Zwischenton zwischen zwei Palettenfarben? Dann rastern (nur wenn er wirklich auf der Strecke liegt)
        c1 = pal[i1]                                  # (h, w, 3)
        v = cs - c1
        seg = pal[None, None, :, :] - c1[:, :, None, :]            # (h, w, n, 3)
        L2 = (seg ** 2).sum(3) + 1e-9
        t = (v[:, :, None, :] * seg).sum(3) / L2
        res = ((v[:, :, None, :] - t[..., None] * seg) ** 2).sum(3)
        res[(t <= 0.02) | (t > 0.55)] = 9.0
        if len(pal) == 15 and DPAIRS is not None:      # nur Toene derselben Farbfamilie mischen
            res[~DPAIRS[i1]] = 9.0
        else:
            res[L2 > 0.20] = 9.0
        i2 = res.argmin(2)
        r2 = np.take_along_axis(res, i2[..., None], 2)[..., 0]
        t2 = np.take_along_axis(t, i2[..., None], 2)[..., 0]
        yy, xx = np.mgrid[0:h, 0:w]
        use = (r2 < 0.0012) & (t2 > BAY4[yy % 4, xx % 4])
        idx = np.where(use, i2 + 1, idx)
    idx[~mask] = 0
    pm = np.pad(mask, 1)
    if full_outline:
        ol = (pm[:-2, 1:-1] | pm[2:, 1:-1] | pm[1:-1, :-2] | pm[1:-1, 2:]) & ~mask
    else:
        ol = (pm[:-2, 1:-1] | pm[1:-1, :-2]) & ~mask          # nur unten und rechts: Schattenkante
    idx[ol] = 1
    return idx


def render(w, h, fn):
    pal = np.array(P[1:])
    idx = render_idx(w, h, fn, pal)
    mask = idx > 0
    rgb = np.zeros((h, w, 3))
    rgb[mask] = pal[idx[mask] - 1]
    return rgb, mask


# =============================================================================
def slit(p, x0, y0, x1, y1, mat=None):
    """schmaler Sensorschlitz: dunkle Fassung, gluehender Kern"""
    p.rect(x0, y0, x1, y1, BLK, 0)
    p.rect(x0 + 0.4, y0 + 0.25, x1 - 0.4, y1 - 0.25, REDM if mat is None else mat, 0.5)


def crawler(ph):
    """Kriech-Mech 32x24, Blick nach links"""
    def d(p):
        for i, lx in enumerate((11, 18, 25)):
            a = sin(ph * pi + i * 2.1) * 2.0
            p.cap(lx, 15, lx + 3 + a, 18.5, 0.9, DSTEEL)
            p.cap(lx + 3 + a, 18.5, lx + 2 + a, 22.0, 0.8, DSTEEL)
        p.grad([(4, 17), (28, 17), (30, 13), (26, 9.5), (8, 9.5), (2.5, 14)], STEEL, 0.9, 0.25, ol=0.35)
        p.grad([(9, 9.5), (25, 9.5), (22.5, 5.5), (12, 5.5)], LSTEEL, 0.95, 0.35, ol=0.3)
        p.line(14, 5.8, 13, 9.4, DSTEEL, r=0.28); p.line(19, 5.8, 20, 9.4, DSTEEL, r=0.28)
        p.line(6, 13.2, 28.5, 13.2, DSTEEL, r=0.28)
        for x in (11, 16, 21, 26):
            p.dot(x, 15.2, LSTEEL, r=0.5)
        slit(p, 3.6, 13.7, 8.8, 15.2)
        p.cap(13, 4.3, 6, 3.3, 0.9, DSTEEL, ol=0.3)
        p.rect(14.5, 2.8, 19, 5.6, STEEL, 0.65, ol=0.3)
        p.rect(27.5, 10.5, 30, 12.5, DSTEEL, 0.3); p.dot(29.6, 11.5, ORNG, r=0.6)
        for i, lx in enumerate((8, 15, 22)):
            a = sin(ph * pi + i * 2.1 + 1.2) * 2.2
            p.cap(lx, 16.5, lx - 2.5 + a, 19.2, 1.1, STEEL, ol=0.3)
            p.cap(lx - 2.5 + a, 19.2, lx - 1.5 + a, 22.2, 0.85, LSTEEL)
            p.dot(lx, 16.5, DSTEEL, r=0.8)
    return d


def trooper(ph):
    """Kampfandroid 32x32, Blick nach links"""
    def d(p):
        s = sin(ph * pi)
        p.cap(17, 20.5, 19.5 + 2.5 * s, 25.2, 1.5, DSTEEL)
        p.cap(19.5 + 2.5 * s, 25.2, 20.5 + 3 * s, 29.0, 1.3, DSTEEL)
        p.rect(18 + 3 * s, 29.0, 22.5 + 3 * s, 30.6, DSTEEL, 0.4)
        p.rect(19.5, 10.5, 23.2, 17.5, DSTEEL, 0.7, ol=0.3); p.dot(21.4, 12.2, ORNG, r=0.6)
        p.grad([(12.5, 10), (19.5, 10), (20, 17.5), (13.5, 18.5)], GRN, 0.9, 0.3, ol=0.35)
        p.line(13.2, 13.6, 19.6, 13.2, M(1, 7), r=0.28)
        p.rect(13.5, 18, 19.8, 20, DSTEEL, 0.6); p.dot(15, 19, LSTEEL, r=0.5)
        p.cap(15.5, 20.5, 13 - 2.5 * s, 25.2, 1.7, GRN, ol=0.3)
        p.cap(13 - 2.5 * s, 25.2, 12 - 3 * s, 29.0, 1.4, STEEL, ol=0.3)
        p.rect(9 - 3 * s, 29.0, 14 - 3 * s, 30.7, LSTEEL, 0.45, ol=0.3)
        p.dot(13 - 2.5 * s, 25.2, DSTEEL, r=1.0)
        p.rect(13, 9.0, 17, 10.4, DSTEEL, 0.5)
        p.ell(14.5, 6.2, 3.7, 3.7, STEEL, ol=0.35)
        slit(p, 10.8, 5.9, 14.6, 7.3)
        p.line(17.5, 3.8, 19, 1.6, DSTEEL, r=0.3)
        p.ell(17.2, 11.5, 2.6, 2.3, STEEL, ol=0.3)
        p.rect(3, 14.2, 14, 15.9, DSTEEL, 0.6, ol=0.3); p.rect(3, 14.2, 14, 14.7, LSTEEL, 0.75)
        p.rect(9, 15.9, 11, 18, DSTEEL, 0.5); p.rect(1.4, 14.6, 3, 15.4, STEEL, 0.9)
        p.cap(17, 12.5, 13.5 + s, 16.4, 1.4, GRN, ol=0.3)
        p.cap(13.5 + s, 16.4, 10.5 + s, 16.2, 1.2, STEEL)
    return d


def drone(ph):
    """Kanonen-Gondel 32x24"""
    def d(p):
        fl = 3.0 if ph else 1.4
        for y in (7.5, 16.5):
            p.cap(18, y, 27, y, 2.1, DSTEEL, ol=0.3, rings=3)
            p.poly([(27.5, y - 1.3), (27.5, y + 1.3), (28.3 + fl, y)], FIREM, 0.5)
        p.poly([(16, 7.2), (22, 7), (23.5, 3.2)], DSTEEL, 0.6, ol=0.3)
        p.grad([(4, 12), (9, 7.5), (24, 7), (27, 12), (24, 17), (9, 16.5)], STEEL, 0.9, 0.25, ol=0.4)
        p.grad([(9, 7.8), (23.5, 7.4), (22, 10), (8, 10.4)], LSTEEL, 0.95, 0.55)
        p.line(6, 13.4, 25, 13.4, DSTEEL, r=0.28)
        slit(p, 5.4, 11, 11.6, 12.5)
        p.rect(13, 16.4, 18, 19, STEEL, 0.5, ol=0.3)
        p.cap(14, 18, 7, 20.6, 1.0, DSTEEL, ol=0.3)
        p.dot(6.6, 20.8, ORNG, r=0.6)
        p.dot(20, 11.2, LSTEEL, r=0.5); p.dot(22.5, 14.8, ORNG, r=0.5)
    return d


def turret(ph):
    """flaches Geschuetz mit Panzerkuppel 32x24, Rohre nach links"""
    def d(p):
        p.grad([(5, 23), (27, 23), (25, 19), (7, 19)], DSTEEL, 0.8, 0.3, ol=0.35)
        for x in (8, 13, 18, 23):
            p.poly([(x, 22.6), (x + 2, 22.6), (x + 3, 20.8), (x + 1, 20.8)], ORNG, 0.3)
        for y in (13.4, 16.4):
            p.cap(13, y, 3.4, y - 1.2, 1.0, DSTEEL, ol=0.3)
            p.cap(4.2, y - 1.1, 2.6, y - 1.3, 1.35, LSTEEL)
        p.grad([(8, 19), (24.5, 19), (22.5, 13), (17, 11), (11, 12.5)], STEEL, 0.95, 0.3, ol=0.4)
        p.line(10, 16.2, 23.5, 16.2, DSTEEL, r=0.28); p.line(16, 11.6, 15.6, 19, DSTEEL, r=0.28)
        slit(p, 18.2, 13.5, 21.8, 14.9, REDM if ph == 0 else ORNG)
        p.dot(12, 17.7, LSTEEL, r=0.5); p.dot(21.5, 17.7, LSTEEL, r=0.5)
    return d


def hopper(ph):
    """zweibeiniger Sprung-Walker 32x24, Blick nach links; ph 0 = am Boden, 1 = im Sprung"""
    def d(p):
        up = ph
        by = 11.5 - 3.5 * up

        def leg(hx, hy, m1, m2):
            if up:
                kn, an, ft = (hx + 3, hy + 4), (hx + 1, hy + 7.5), (hx - 2, hy + 10.2)
            else:
                kn, an, ft = (hx + 5, hy + 1.5), (hx + 1.5, hy + 4.5), (hx - 2, hy + 6.8)
            p.cap(hx, hy, kn[0], kn[1], 1.5, m1, ol=0.3)
            p.cap(kn[0], kn[1], an[0], an[1], 1.2, m2, ol=0.3)
            p.cap(an[0], an[1], ft[0], ft[1], 1.0, m2)
            p.rect(ft[0] - 3, ft[1], ft[0] + 2.5, ft[1] + 1.4, m1, 0.6, ol=0.3)
            p.dot(kn[0], kn[1], DSTEEL, r=0.8)
        leg(20.5, by + 3.5, DSTEEL, DSTEEL)
        p.poly([(20, by - 4.3), (24, by - 4.5), (25.5, by - 7.3)], DSTEEL, 0.6, ol=0.3)
        p.grad([(6, by + 1), (10, by - 4), (22, by - 4.5), (25, by), (22, by + 4), (9, by + 4)], STEEL, 0.9, 0.25, ol=0.4)
        p.grad([(10.5, by - 3.6), (21.5, by - 4), (20, by - 1.6), (9.5, by - 1.2)], LSTEEL, 0.95, 0.55)
        slit(p, 6.8, by - 0.2, 12.2, by + 1.3)
        p.cap(10, by + 4.6, 4.2, by + 6, 0.9, DSTEEL, ol=0.3)
        p.dot(22.5, by + 1.6, ORNG, r=0.55)
        leg(15.5, by + 3.8, STEEL, LSTEEL)
    return d


def boss(open_):
    """Stahlskorpion (Grundform 80x64), Blick nach links"""
    def d(p):
        for lx, fx in ((40, 34), (50, 50), (60, 66)):
            p.cap(lx, 46, fx - 4, 51, 2.4, DSTEEL)
            p.cap(fx - 4, 51, fx - 8, 62, 1.8, DSTEEL)
        seg = [(64, 46, 8.5), (71, 38, 7.8), (75, 29, 7.2), (74, 20, 6.6), (69, 12, 6.0), (61, 7.5, 5.4), (53, 6.5, 4.8)]
        for i, (x_, y_, r_) in enumerate(seg):
            p.ell(x_, y_, r_, r_ * 0.92, STEEL, ol=0.5, bias=-0.12 + 0.03 * i)
            p.ell(x_ - 0.4, y_ + 0.2, r_ * 0.5, r_ * 0.46, DSTEEL, bias=-0.15)
            p.dot(x_ - 0.4, y_ + 0.2, ORNG if i % 2 == 0 else CYN, r=0.9)
        p.poly([(49.5, 3.4), (39, 9.5), (49, 9.6)], LSTEEL, 0.8, ol=0.45)
        p.poly([(49.5, 5.2), (44, 8.6), (49, 8.6)], CYN, 0.7)
        p.ell(47, 42, 18, 11.5, STEEL, ol=0.5)
        for x in (38, 45, 52, 59):
            p.line(x, 32.5, x + 1.5, 50.5, DSTEEL, r=0.45)
        p.cap(34, 35.5, 60, 34.5, 0.8, ORNG, emis=True)
        p.ell(47, 50, 15, 3.6, DSTEEL)
        p.ell(25, 38, 11.5, 10, STEEL, ol=0.5, bias=0.02)
        p.grad([(15, 41), (34, 41), (31, 47), (18, 47)], DSTEEL, 0.7, 0.2)
        for x in (18.5, 22, 25.5, 29):
            p.poly([(x, 46), (x + 2.2, 46), (x + 1.1, 49.4)], M(11, 12), 0.7)
        p.poly([(14, 32.2), (22.5, 29.2), (23, 31.6), (14.8, 34.8)], BLK, 0)
        p.poly([(15.2, 32.6), (22, 30.2), (22.2, 31.3), (15.6, 34.0)], REDM, 0.55)
        p.line(13.5, 29, 9, 19, DSTEEL, r=0.55); p.line(16, 27.5, 15, 16.5, DSTEEL, r=0.55)
        p.dot(9, 18.6, ORNG, r=0.9); p.dot(15, 16.2, ORNG, r=0.9)
        for cy in (27, 47):
            p.cap(26, 40, 15, cy, 3.4, STEEL, ol=0.5, rings=5)
            o = 6 if open_ else 1.6
            p.poly([(15, cy - 3.5), (1.5, cy - 3.2 - o), (5.5, cy + 0.8), (12, cy)], LSTEEL, 0.8, ol=0.45)
            p.poly([(15, cy + 3.5), (1.5, cy + 3.2 + o), (5.5, cy - 0.8), (12, cy)], STEEL, 0.45, ol=0.45)
            p.ell(15, cy, 4.6, 4.6, STEEL, ol=0.5)
            p.ell(15, cy, 2.0, 2.0, DSTEEL, bias=-0.2); p.dot(15, cy, ORNG, r=0.8)
        for lx, fx in ((36, 26), (46, 44), (56, 60)):
            p.cap(lx, 50, fx - 3, 54, 2.8, STEEL, ol=0.45)
            p.cap(fx - 3, 54, fx - 6, 62.2, 2.1, LSTEEL, ol=0.45)
            p.ell(fx - 3, 54, 2.0, 2.0, DSTEEL, bias=-0.2)
        if open_:
            p.ell(6, 37, 3.2, 3.2, FIREM, emis=True)
            p.ell(6, 37, 1.6, 1.6, M(12, 12), emis=True)
    return d


def boss_big(open_):
    """Boss 1 'Stahlskorpion' in gross: 128x96, mit Rueckenkanonen und Panzerkamm"""
    base = boss(open_)

    def d(p):
        q = p.sub(1.5, 4, 0)
        for i, x in enumerate((52, 62, 72, 82, 92)):
            p.poly([(x - 4, 50), (x + 5, 50), (x + 3 + i, 34 - (i % 2) * 4)], DSTEEL, 0.6, ol=0.45)
            p.poly([(x - 1, 49), (x + 3, 49), (x + 2.5 + i, 39 - (i % 2) * 4)], STEEL, 0.75)
        base(q)
        for cx, cy in ((66, 46), (84, 47)):
            p.cap(cx, cy, cx - 13, cy - 9, 2.6, DSTEEL, ol=0.45, rings=4)
            p.cap(cx - 13, cy - 9, cx - 15, cy - 10.4, 3.2, LSTEEL, ol=0.45)
            p.ell(cx, cy, 5.2, 4.6, STEEL, ol=0.45)
            p.dot(cx + 1, cy - 0.5, CYN, r=1.3)
        for x in (58, 70, 82):
            p.grad([(x, 54), (x + 10, 53), (x + 11, 70), (x + 1, 71)], LSTEEL, 0.85, 0.3, ol=0.35)
            p.line(x + 1.5, 62, x + 10, 61.4, DSTEEL, r=0.35)
            p.dot(x + 2.5, 56.5, M(12, 12), r=0.7); p.dot(x + 9, 67.5, M(9, 9), r=0.7)
            slit(p, x + 3, 64, x + 8, 65.6)
        p.poly([(30, 44), (20, 30), (36, 41)], LSTEEL, 0.8, ol=0.45)
        p.poly([(44, 40), (42, 24), (50, 39)], STEEL, 0.65, ol=0.45)
        p.cap(26, 72, 16, 78, 2.2, LSTEEL, ol=0.45); p.cap(34, 74, 28, 82, 2.0, STEEL, ol=0.45)
        for (x_, y_) in ((112, 62), (116, 46), (114, 30)):
            p.cap(x_ - 3, y_ + 3, x_ + 3, y_ - 3, 1.2, DSTEEL)
    return d


def boss2(ph):
    """Boss 2 'Leviathan': biomechanischer Schiffsbug 128x112, Blick nach links. ph 1 = Maul offen"""
    def d(p):
        # Rumpf mit Rippenboegen
        p.grad([(58, 4), (126, 2), (126, 110), (62, 108)], DSTEEL, 0.8, 0.2, ol=0.5)
        for y in range(10, 104, 12):
            p.grad([(64, y), (126, y - 1.5), (126, y + 5), (66, y + 6.5)], STEEL, 0.8, 0.3)
            p.line(64, y + 7.3, 126, y + 5.7, BLK, r=0.4)
            p.dot(119, y + 2.4, LSTEEL, r=0.9)
        for x, c in ((76, ORNG), (104, ORNG), (90, CYN)):
            for y in (24.5, 60.5, 96.5):
                p.dot(x, y, c, r=1.0)
        for i in range(5):
            p.poly([(70 + i * 11, 5), (78 + i * 11, 5), (81 + i * 11, 0.8 + (i % 2) * 2)], STEEL, 0.75, ol=0.35)
            p.poly([(70 + i * 11, 107), (78 + i * 11, 107), (81 + i * 11, 111.2 - (i % 2) * 2)], DSTEEL, 0.5, ol=0.35)
        # Schlaeuche
        for k in range(3):
            p.cap(86 + k * 11, 58, 91 + k * 11, 102, 2.5, DSTEEL, ol=0.4, rings=3)
        # Schaedel
        p.ell(60, 38, 40, 32, STEEL, ol=0.55)
        p.ell(50, 26, 24, 13, LSTEEL, bias=-0.15)
        for x in (30, 44, 58, 72, 86):
            p.line(x, 10 + abs(x - 58) * 0.3, x + 5, 60, DSTEEL, r=0.42)
        p.line(24, 24, 97, 20, DSTEEL, r=0.42)
        for (x, y) in ((36, 17), (51, 13), (66, 13), (80, 17), (92, 26)):
            p.dot(x, y, LSTEEL, r=0.8)
        # Hornklingen aus Metall
        p.poly([(38, 13), (20, 2), (50, 9)], LSTEEL, 0.85, ol=0.5)
        p.poly([(62, 7), (56, 0.8), (74, 7)], STEEL, 0.7, ol=0.5)
        p.poly([(84, 9), (90, 1.5), (96, 12)], DSTEEL, 0.65, ol=0.5)
        # tiefe Augenhoehle mit kleinem gluehendem Sensor
        p.ell(38, 40, 13.5, 10.5, BLK, emis=True)
        p.ell(38.5, 40.5, 11, 8, M(1, 9), bias=-0.25)
        p.cap(30, 44, 46, 37, 0.5, DSTEEL)
        p.ell(36.5, 40.5, 3.3, 2.9, REDM, emis=True, bias=0.2)
        p.dot(35.9, 39.9, M(14, 6), r=1.0)
        p.poly([(20, 29), (56, 25), (55, 31.5), (23, 34)], DSTEEL, 0.75, ol=0.45)
        p.line(24, 48, 54, 50, DSTEEL, r=0.45)
        # Kiefergelenk-Zylinder hinten
        # Oberkiefer
        p.grad([(4, 52), (70, 50), (78, 66), (10, 64)], STEEL, 0.9, 0.3, ol=0.55)
        p.line(8, 56.6, 70, 54.9, DSTEEL, r=0.45)
        for x in (12, 24, 36, 48, 60):
            p.dot(x + 4, 53.5, LSTEEL, r=0.8)
        o = 9 if ph else 2
        p.rect(14, 65, 72, 75 + o, M(1, 2), 0.25)
        for i, x in enumerate((8, 17, 26, 35, 44, 53, 62)):
            p.poly([(x, 63.5), (x + 6.5, 63.5), (x + 3.2, 71.5 + (i % 2) * 2)], M(10, 11, 12), 0.75, ol=0.35)
        if ph:
            p.ell(22, 74, 9, 6.2, FIREM, emis=True)
            p.ell(21, 74, 5, 3.4, M(6, 12), emis=True, bias=0.3)
        yk = 72 + o
        p.grad([(8, yk + 2), (74, yk), (82, yk + 18), (26, yk + 22)], STEEL, 0.75, 0.2, ol=0.55)
        for i, x in enumerate((12, 21, 30, 39, 48, 57)):
            p.poly([(x, yk + 3), (x + 6, yk + 2.6), (x + 3, yk - 5 - (i % 2) * 2)], M(10, 11, 12), 0.75, ol=0.35)
        p.line(30, yk + 12, 76, yk + 9, DSTEEL, r=0.45)
        for x in (36, 48, 60):
            p.dot(x, yk + 15.5 - (x - 36) * 0.06, DSTEEL, r=0.9)
        p.ell(74, yk + 2, 7.5, 7.5, STEEL, ol=0.5)
        p.ell(74, yk + 2, 3.6, 3.6, DSTEEL, bias=-0.2); p.dot(74, yk + 2, ORNG, r=1.2)
        # Kanonen oben und unten
        for cy in (20, 100):
            dy = 2 if cy < 50 else -2
            p.cap(70, cy, 46, cy + dy, 3.0, DSTEEL, ol=0.45, rings=5)
            p.cap(46, cy + dy, 43, cy + dy * 1.1, 3.8, LSTEEL, ol=0.45)
            p.ell(72, cy, 6.5, 6.0, STEEL, ol=0.45)
            p.dot(73, cy, CYN, r=1.6)
    return d


def dart(ph):
    """Abfangjaeger 32x24, Blick nach links"""
    def d(p):
        fl = 3.5 if ph else 1.5
        p.poly([(25.5, 11), (25.5, 13.2), (26.5 + fl, 12.1)], FIREM, 0.5)
        p.poly([(14, 10.5), (26, 4), (27.5, 5), (23, 11)], DSTEEL, 0.65, ol=0.3)
        p.grad([(2, 12.2), (10, 9), (25, 9.4), (26, 14.4), (10, 15)], STEEL, 0.9, 0.25, ol=0.4)
        p.grad([(4, 11.6), (10, 9.4), (23, 9.8), (20, 11.4)], LSTEEL, 0.95, 0.6)
        slit(p, 8, 10.5, 14, 11.7)
        p.poly([(13, 14), (25, 20.5), (26.5, 19.5), (22, 13.5)], STEEL, 0.55, ol=0.3)
        p.line(15, 13.5, 24, 13.9, DSTEEL, r=0.28)
        p.rect(23, 10, 26, 14.2, DSTEEL, 0.4)
        p.cap(10, 15.6, 5, 16, 0.6, DSTEEL)
    return d


def ship_frames():
    """Gleiter des Helden: 4 Bilder 48x48 als Indexbild in der Helden-Palette"""
    import hero2 as hero
    hp = [np.array(c, float) / 255 for c in hero.PAL]

    def HM(*ids):
        return np.array([hp[i - 1] for i in ids])
    ST, LS, DS = HM(3, 3, 4, 5, 6), HM(3, 4, 5, 5, 6), HM(1, 2, 2, 3, 4)
    CO, CY, FL, WH = HM(7, 8, 9, 10), HM(2, 13, 14, 15), HM(8, 9, 10, 15), HM(15, 15)
    blk = HM(1, 1)

    def mk(flame, bank):
        def d(p):
            fl = 6 if flame else 3
            # Triebwerksflammen
            for y in (17.5, 25.5):
                p.poly([(8, y - 2), (8, y + 2), (8 - fl - 2, y)], FL, 0.35)
                p.poly([(8, y - 1), (8, y + 1), (8 - fl, y)], WH, 1)
            # hinterer Fluegel
            wy = 6 if bank <= 0 else 9
            p.poly([(12, 19), (26, 19), (16, wy), (10, wy + 1)], DS, 0.6, ol=0.5)
            # Triebwerke
            p.cap(9, 17.5, 20, 17.5, 2.6, DS, ol=0.5, rings=3)
            p.cap(9, 25.5, 20, 25.5, 2.6, DS, ol=0.5, rings=3)
            # Rumpf
            p.poly([(10, 16.5), (30, 15.5), (42, 20.5), (42, 21.5), (30, 26.5), (10, 26.5)], ST, 0.55, ol=0.6)
            p.poly([(10, 16.5), (30, 15.5), (42, 20.5), (28, 20), (10, 20.5)], LS, 0.85)
            p.line(11, 22, 38, 21.6, DS, r=0.4)
            # Kanzel
            p.ell(27, 17.6, 5.6, 3.0, CY, ol=0.5, emis=True, bias=0.1)
            p.dot(29, 16.6, WH, r=0.9)
            # Kupferstreifen und Nase
            p.rect(15, 23, 24, 24.6, CO, 0.6)
            p.poly([(36, 18.6), (42, 20.4), (42, 21.6), (36, 23.4)], CO, 0.75, ol=0.4)
            p.dot(13, 18.5, CY, r=0.8)
            # vorderer Fluegel
            wy2 = 37 if bank >= 0 else 33
            p.poly([(14, 24), (30, 24.5), (20, wy2), (12, wy2 - 1)], ST, 0.7, ol=0.5)
            p.poly([(15, 25), (27, 25.2), (20, wy2 - 3)], LS, 0.9)
            p.rect(14, wy2 - 3.2, 19, wy2 - 1.8, CO, 0.7)
            # Bordkanone unter dem Rumpf
            p.cap(24, 27.5, 34, 27.5, 1.2, DS, ol=0.4)
        return d
    out = []
    for flame, bank in ((0, 0), (1, 0), (0, -1), (0, 1)):
        out.append(render_idx(48, 48, mk(flame, bank), hp, blk=blk, dither=False, full_outline=True).astype(np.uint8))
    return out


def satellite(p):
    """Kampfkugel mit Sensorlinse"""
    p.ell(8, 8, 6.3, 6.3, STEEL)
    p.line(2.2, 8, 13.8, 8, DSTEEL, r=0.3)
    p.ell(6.6, 7.4, 2.9, 2.9, BLK, emis=True)
    p.ell(6.6, 7.4, 2.0, 2.0, CYN, emis=True, bias=0.2)
    p.dot(6.0, 6.8, M(12, 12), r=0.6)
    p.dot(11.6, 4.6, ORNG, r=0.6); p.dot(11.6, 11.4, ORNG, r=0.6)


def fireball(p):
    p.ell(8, 5, 4.4, 4.0, M(13, 13), emis=True)
    p.ell(8, 5, 3.3, 3.0, M(14, 14), emis=True)
    p.ell(7.6, 4.7, 2.1, 1.9, M(6, 6), emis=True)
    p.ell(7.3, 4.4, 1.0, 0.9, M(12, 12), emis=True)


def crystal(p):
    """kantiger Energiekristall"""
    p.poly([(8, 1), (4, 5.5), (8, 15)], M(15, 12), 0.75)
    p.poly([(8, 1), (12, 5.5), (8, 15)], M(9, 15), 0.7)
    p.poly([(4, 5.5), (8, 7), (8, 15)], M(15, 15), 0.5)
    p.poly([(12, 5.5), (8, 7), (8, 15)], M(9, 9, 15), 0.35)
    p.line(5.2, 5.2, 7.4, 2.4, M(12, 12), r=0.28)


def heart(p):
    """Energiezelle: Kapsel mit rotem Leuchtkern"""
    p.rect(4.5, 1.8, 11.5, 4.4, STEEL, 0.8, ol=0.3)
    p.rect(4.5, 11.6, 11.5, 14.2, DSTEEL, 0.6, ol=0.3)
    p.rect(5.2, 4.4, 10.8, 11.6, M(1, 13), 0.35)
    p.rect(6.2, 5.0, 9.8, 11.0, REDM, 0.5)
    p.rect(6.8, 5.4, 7.9, 10.4, M(14, 6), 0.7)
    p.dot(8, 1.4, LSTEEL, r=0.6)


def oneup(p):
    """Helm des Helden"""
    p.ell(8, 7.4, 6.2, 6.0, STEEL)
    p.rect(3.2, 9.6, 12.8, 13.4, DSTEEL, 0.55, ol=0.3)
    slit(p, 2.6, 6.4, 10.4, 8.6, CYN)
    p.line(10.6, 2.6, 13, 1.2, LSTEEL, r=0.35)
    p.rect(6, 11, 10, 12, ORNG, 0.35)


def weapon(p):
    """Waffenkapsel: Metallhuelse mit Bernsteinkern"""
    p.cap(3.6, 8, 12.4, 8, 5.0, STEEL)
    p.cap(5.2, 8, 10.8, 8, 3.2, BLK, emis=True)
    p.cap(5.6, 8, 10.4, 8, 2.4, M(3, 14, 14, 6), emis=True, bias=-0.2)
    p.dot(6.4, 7.2, M(12, 12), r=0.6)
    p.line(8, 3.2, 8, 12.8, DSTEEL, r=0.25)


def build_objects(g_old):
    """liefert Frames (name, w, h, rgb, maske) - Namen wie in der Engine erwartet"""
    import enemies
    objs = {
        "BEETLE": (32, 24, [crawler(0), crawler(1)], True),
        "GOBLIN": (32, 32, [trooper(0), trooper(1)], True),
        "DRONE": (32, 24, [drone(0), drone(1)], False),
        "TURRET": (32, 24, [turret(0), turret(1)], True),
        "HOPPER": (32, 24, [hopper(0), hopper(1)], True),
        # Bosse mit leerem Rand in Bewegungsrichtung: sie werden ohne Sichern/Wiederherstellen kopiert
        "BOSS": (144, 96, [lambda p: boss_big(False)(p.sub(1, 8, 0)), lambda p: boss_big(True)(p.sub(1, 8, 0))], False),
        "BOSSB": (128, 128, [lambda p: boss2(0)(p.sub(1, 0, 8)), lambda p: boss2(1)(p.sub(1, 0, 8))], False),
        "DART": (32, 24, [dart(0), dart(1)], False),
        "FIRE": (16, 10, [fireball], False),
        "SAT": (16, 16, [satellite], False),
        "CRYSTAL": (16, 16, [crystal], False),
        "HEART": (16, 16, [heart], False),
        "ONEUP": (16, 16, [oneup], False),
        "WEAPON": (16, 16, [weapon], False),
    }
    frames = []
    for name, (w, h, fns, mirror) in objs.items():
        rend = [render(w, h, fn) for fn in fns]
        if mirror:
            for i, (c, m) in enumerate(rend):
                frames.append((f"{name}_L{i}", w, h, c, m))
            for i, (c, m) in enumerate(rend):
                frames.append((f"{name}_R{i}", w, h, c[:, ::-1], m[:, ::-1]))
        else:
            for i, (c, m) in enumerate(rend):
                frames.append((f"{name}_{i}", w, h, c, m))
    # Boss-Raender garantiert leer (die Engine kopiert die Bosse ohne Maske)
    for (n, w, h, c, m) in frames:
        if n.startswith("BOSS_"):
            m[:, :8] = False; m[:, 136:] = False; c[~m] = 0
        elif n.startswith("BOSSB_"):
            m[:8] = False; m[120:] = False; c[~m] = 0
    # Explosionen aus dem alten Renderer (Rauschen), Farben werden auf die Palette gelegt
    for f in enemies.build_objects(g_old):
        if f[0].startswith("EXPL"):
            frames.append(f)
    c, m = [(f[3], f[4]) for f in frames if f[0] == "BOSS_0"][0]
    frames.append(("BOSS_2", 144, 96, np.where(m[..., None], P[12], 0), m))
    c, m = [(f[3], f[4]) for f in frames if f[0] == "BOSSB_0"][0]
    frames.append(("BOSSB_2", 128, 128, np.where(m[..., None], P[12], 0), m))
    return frames


if __name__ == "__main__":
    import gen, hero
    from PIL import Image
    fr = build_objects(gen.ns_for(160, 120))
    rows = [[f for f in fr if f[2] <= 32 and not f[0].endswith(("R0", "R1"))],
            [f for f in fr if f[2] > 32]]
    Wd = max(sum(f[1] + 4 for f in r) for r in rows) + 4 * 52 + 4
    img = np.zeros((34 + 132, Wd, 3)); img[:] = (0.20, 0.13, 0.22); img[:, Wd // 2:] = (0.05, 0.04, 0.10)
    y = 2
    for r in rows:
        x = 2
        for n, w, h, c, m in r:
            img[y:y + h, x:x + w][m] = c[m]; x += w + 4
        if r is rows[0]:
            hp = np.array(hero.PAL, float) / 255
            for f in ship_frames():
                m = f > 0
                img[y:y + 34, x:x + 48][m[7:41]] = hp[f[7:41][m[7:41]] - 1]; x += 52
        y += 36
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    im.resize((im.width * 3, im.height * 3), Image.NEAREST).save("/tmp/sprites_all.png")
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save("/tmp/big.png")
    print(im.size, [(f[0], f[1], f[2]) for f in fr if f[0].startswith("BOSS")])
