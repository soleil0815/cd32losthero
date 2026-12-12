"""0.66 Titelbild und Vorspann-Karten im Stil der grossen Heimcomputer-Klassiker (soleil0815: "AAA-maessig, fett,
nicht billig - so sieht ein wahrer Held aus"). Eigene Komposition, nichts kopiert:
riesige Feuerexplosion, der Held frontal auf einem Wrackberg aus Maschinen, das Gewehr in den Himmel gereckt,
Energiebogen knistern; darueber ein zackiges Chrom-Logo mit Blitzen.
Alles RGB 0..1, 320 x 236; to_planes reduziert spaeter auf 29 Farben."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 320, 236
SS = 4
ARCHIVO = "/usr/share/fonts/truetype/google-fonts/ofl/archivoblack/ArchivoBlack-Regular.ttf"
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        import glob
        name = path.rsplit("/", 1)[-1]
        hits = glob.glob(f"/usr/share/fonts/**/{name}", recursive=True)
        return ImageFont.truetype(hits[0], size)


def fbm(h, w, seed, octs=(48, 24, 12, 6, 3)):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w))
    amp = 1.0
    tot = 0
    for o in octs:
        g = rng.random((h // o + 3, w // o + 3))
        im = Image.fromarray((g * 255).astype(np.uint8)).resize(((w // o + 3) * o, (h // o + 3) * o), Image.BICUBIC)
        out += np.asarray(im, float)[:h, :w] / 255 * amp
        tot += amp
        amp *= 0.55
    return out / tot


def ramp(stops, t):
    t = np.clip(t, 0, 1)
    xs = [s[0] for s in stops]
    out = np.zeros(t.shape + (3,))
    for c in range(3):
        out[..., c] = np.interp(t, xs, [s[1][c] / 255 for s in stops])
    return out


FIRE = [(0.0, (8, 2, 14)), (0.22, (60, 6, 20)), (0.40, (150, 24, 14)), (0.58, (226, 78, 18)), (0.74, (255, 156, 40)),
        (0.88, (255, 224, 120)), (1.0, (255, 255, 235))]


def explosion(cx, cy, r, seed=3):
    """Gewaltiger Feuerball: Turbulenz, Ballen am Rand, heller Kern, Glutfunken"""
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    n1 = fbm(H, W, seed)
    n2 = fbm(H, W, seed + 7, (20, 10, 5, 3))
    ang = np.arctan2(yy - cy, xx - cx)
    d = np.hypot((xx - cx) * 0.95, (yy - cy) * 1.05)
    lobes = 0.16 * np.sin(ang * 7 + n1 * 6) + 0.10 * np.sin(ang * 13 - n2 * 5)
    rr = r * (1 + lobes + (n1 - 0.5) * 0.45)
    t = 1 - d / rr
    heat = np.clip(t * 1.15 + (n2 - 0.5) * 0.55 + 0.05, 0, 1)
    heat = np.where(t > 0, heat * 0.75 + 0.25 * np.clip(t * 2.2, 0, 1), np.clip(t + 0.18, 0, 1) * 0.6 * n1)
    img = ramp(FIRE, heat)
    # Rauchsaeume: dunkle Ballen ausserhalb
    smoke = np.clip((1 - d / (r * 1.45)) * 1.3, 0, 1) * (n2 > 0.52)
    img = img * (1 - 0.35 * smoke[..., None])
    return img, heat


def chrome_logo(text, size, width, shear=0.22, spikes=True, font=ARCHIVO, seed=5):
    """Zackiges Chrom-Logo: kaltes Blau oben, harte Horizontlinie, Violett unten; dicker Rand, Extrusion,
    Glanzkante, Zacken an Ober- und Unterkante. Rueckgabe RGBA (0..1)."""
    f = _font(font, size * SS)
    tmp = Image.new("L", (width * SS * 2, size * SS * 2), 0)
    d = ImageDraw.Draw(tmp)
    d.text((size * SS // 2, size * SS // 4), text, font=f, fill=255)
    m = np.asarray(tmp) > 127
    ys, xs = np.where(m)
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h0, w0 = m.shape
    # Kursiv scheren
    pad = int(h0 * shear) + 2
    sh = np.zeros((h0, w0 + pad), bool)
    for y in range(h0):
        o = int((h0 - y) * shear)
        sh[y, o:o + w0] = m[y]
    m = sh
    # auf Zielbreite bringen
    th = max(8, int(m.shape[0] * width * SS / m.shape[1]))
    im = Image.fromarray(m.astype(np.uint8) * 255).resize((width * SS, th), Image.LANCZOS)
    m = np.asarray(im) > 127
    h1, w1 = m.shape
    if spikes:                                   # Zacken: Kerben aus Ober- und Unterkante, Spitzen nach aussen
        rng = np.random.default_rng(seed)
        top = np.argmax(m, 0)
        bot = h1 - 1 - np.argmax(m[::-1], 0)
        has = m.any(0)
        for x0 in range(0, w1, int(7 * SS)):
            if rng.random() < 0.55:
                ln = int(rng.uniform(2.5, 5.5) * SS)
                for k in range(ln):
                    x = x0 + k
                    if x < w1 and has[x]:
                        depth = int((1 - abs(k - ln / 2) / (ln / 2)) * 2.2 * SS)
                        m[top[x]:top[x] + depth, x] = False if rng.random() < 0.5 else m[top[x]:top[x] + depth, x]
                        if top[x] - depth >= 0 and k % 2 == 0:
                            m[max(0, top[x] - depth):top[x], x] = True
    # Masken auf Zielgroesse
    big = Image.fromarray(m.astype(np.uint8) * 255)
    Wt, Ht = w1 // SS, h1 // SS
    core = np.asarray(big.resize((Wt, Ht), Image.LANCZOS), float) / 255
    fill = core > 0.5
    P = 4
    canvas = np.zeros((Ht + 2 * P + 4, Wt + 2 * P + 4, 4))
    oy, ox = P, P
    # Extrusion nach rechts unten (dunkles Violett -> Schwarz)
    for k in range(5, 0, -1):
        c = np.array([0.10, 0.04, 0.22]) * (1 - k / 7)
        sl = canvas[oy + k:oy + k + Ht, ox + k:ox + k + Wt]
        sl[fill] = [c[0], c[1], c[2], 1]
    # dicker schwarzer Rand
    ring = np.zeros_like(fill)
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            if abs(dx) + abs(dy) <= 3:
                ring |= np.roll(np.roll(fill, dy, 0), dx, 1)
    sl = canvas[oy:oy + Ht, ox:ox + Wt]
    sl[ring] = [0.02, 0.01, 0.06, 1]
    # Chromfuellung
    yy, xx = np.mgrid[0:Ht, 0:Wt].astype(float)
    ys_ = np.where(fill.any(1))[0]
    y0f, y1f = ys_.min(), ys_.max()
    t = (yy - y0f) / max(1, y1f - y0f)
    CH = [(0.0, (250, 252, 255)), (0.18, (190, 220, 255)), (0.40, (70, 120, 230)), (0.50, (24, 40, 120)),
          (0.53, (255, 255, 255)), (0.60, (200, 170, 255)), (0.78, (120, 70, 200)), (1.0, (230, 200, 255))]
    col = ramp(CH, t + 0.04 * np.sin(xx / 6.0))
    sl[fill, :3] = col[fill]
    sl[fill, 3] = 1
    # Glanzkante oben links, Schattenkante unten rechts
    up = fill & ~np.roll(fill, 1, 0)
    lf = fill & ~np.roll(fill, 1, 1)
    dn = fill & ~np.roll(fill, -1, 0)
    sl[up | lf, :3] = [1, 1, 1]
    sl[dn, :3] = [0.20, 0.08, 0.40]
    return canvas


def lightning(img, x0, y0, x1, y1, seed, col=(0.85, 0.95, 1.0), glowcol=(0.45, 0.55, 1.0), width=1, branches=3):
    rng = np.random.default_rng(seed)
    pts = [(x0, y0)]
    n = 14
    for i in range(1, n):
        t = i / n
        pts.append((x0 + (x1 - x0) * t + rng.normal(0, 4.5), y0 + (y1 - y0) * t + rng.normal(0, 4.5)))
    pts.append((x1, y1))
    hi = Image.new("L", (W * SS, H * SS), 0)
    d = ImageDraw.Draw(hi)
    d.line([(x * SS, y * SS) for x, y in pts], fill=255, width=width * SS + 2)
    for b in range(branches):
        k = rng.integers(2, n - 2)
        bx, by = pts[k]
        q = [(bx, by)]
        for j in range(5):
            bx += rng.normal(0, 5) + (x1 - x0) * 0.04
            by += rng.normal(5, 4)
            q.append((bx, by))
        d.line([(x * SS, y * SS) for x, y in q], fill=255, width=SS + 1)
    core = np.asarray(hi.resize((W, H), Image.LANCZOS), float) / 255
    glow = np.asarray(hi.filter(ImageFilter.GaussianBlur(6 * SS)).resize((W, H), Image.LANCZOS), float) / 255
    img += np.array(glowcol) * (glow * 1.8)[..., None]
    img[:] = img * (1 - core[..., None]) + np.array(col) * core[..., None]


class Pen:
    """Vektorzeichnung mit 4-fachem Ueberabtasten und Alpha, fuer den Helden und die Wracks"""

    def __init__(self):
        self.im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def poly(self, pts, fill, ink=(6, 4, 14), w=1.2):
        p = [(x * SS, y * SS) for x, y in pts]
        self.d.polygon(p, fill=tuple(fill) + (255,))
        if ink:
            self.d.line(p + [p[0]], fill=tuple(ink) + (255,), width=max(1, int(w * SS)), joint="curve")

    def line(self, pts, col, w=1.0):
        self.d.line([(x * SS, y * SS) for x, y in pts], fill=tuple(col) + (255,), width=max(1, int(w * SS)), joint="curve")

    def ell(self, cx, cy, rx, ry, fill, ink=(6, 4, 14), w=1.0):
        self.d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], fill=tuple(fill) + (255,),
                       outline=tuple(ink) + (255,) if ink else None, width=max(1, int(w * SS)) if ink else 0)

    def out(self):
        a = np.asarray(self.im.resize((W, H), Image.LANCZOS), float) / 255
        return a


def plate(pen, pts, base, light=(-0.5, -1.0), hl=1.45, sh=0.55, rim=None, inset=0.22):
    """Panzerplatte: Grundfarbe, aufgehellte Lichtseite (innen versetzt), dunkle Schattenfase, Gegenlichtkante"""
    base = np.array(base, float)
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    pen.poly(pts, tuple(int(v) for v in np.clip(base * sh, 0, 255)))
    inner = [(cx + (x - cx) * (1 - inset) + light[0] * 0.6, cy + (y - cy) * (1 - inset) + light[1] * 0.6) for x, y in pts]
    pen.poly(inner, tuple(int(v) for v in base), ink=None)
    hi = [(cx + (x - cx) * (1 - inset * 2.2) + light[0] * 1.4, cy + (y - cy) * (1 - inset * 2.2) + light[1] * 1.4) for x, y in pts]
    pen.poly(hi, tuple(int(v) for v in np.clip(base * hl, 0, 255)), ink=None)
    if rim:
        # Kante auf der vom Licht abgewandten Seite: Gegenlicht der Explosion
        n = len(pts)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            nx, ny = (b[1] - a[1]), -(b[0] - a[0])
            if nx * 1.0 + ny * 0.2 > 0:          # rechte Kanten
                pen.line([a, b], rim, 0.9)


STEEL = (92, 104, 140)
STEEL_D = (52, 58, 86)
ORANGE = (236, 120, 36)
CYAN = (70, 230, 250)
RIMC = (255, 170, 70)


def hero_front(pen, ox, oy, s):
    """Held frontal, breitbeinig, rechte Hand reckt das Gewehr senkrecht in den Himmel, linke Faust geballt.
    Nullpunkt = zwischen den Fuessen am Boden, Hoehe etwa 200 Einheiten."""
    T = lambda pts: [(ox + x * s, oy + y * s) for x, y in pts]
    P = lambda pts, col, **k: plate(pen, T(pts), col, rim=RIMC, **k)
    # Gewehr (hinter dem Arm): senkrecht nach oben aus der rechten Faust
    P([(30, -150), (44, -150), (46, -238), (40, -262), (34, -262), (28, -238)], STEEL_D)
    P([(26, -200), (48, -200), (48, -186), (26, -186)], ORANGE)
    P([(33, -262), (41, -262), (40, -276), (34, -276)], (40, 44, 60))
    # Beine
    P([(-34, -96), (-8, -96), (-10, -56), (-30, -54)], STEEL)                     # Oberschenkel links
    P([(8, -96), (34, -96), (30, -54), (10, -56)], STEEL)
    P([(-33, -58), (-11, -60), (-12, -44), (-32, -42)], ORANGE, hl=1.25)           # Knieschoner
    P([(11, -60), (33, -58), (32, -42), (12, -44)], ORANGE, hl=1.25)
    P([(-34, -44), (-12, -44), (-16, -12), (-36, -12)], STEEL)                    # Schienbein
    P([(12, -44), (34, -44), (36, -12), (16, -12)], STEEL)
    P([(-44, -14), (-12, -14), (-10, 0), (-50, 0)], STEEL_D)                      # Stiefel
    P([(12, -14), (44, -14), (50, 0), (10, 0)], STEEL_D)
    # Huefte, Guertel
    P([(-36, -112), (36, -112), (38, -94), (-38, -94)], STEEL_D)
    P([(-8, -112), (8, -112), (6, -96), (-6, -96)], ORANGE)
    # Rumpf: Brustpanzer mit Mittelgrat, Bauchplatten
    P([(-34, -170), (34, -170), (30, -138), (0, -128), (-30, -138)], STEEL, hl=1.55)
    P([(-24, -136), (24, -136), (22, -114), (-22, -114)], STEEL_D)
    pen.line(T([(0, -168), (0, -130)]), (20, 22, 40), 1.0)
    P([(-6, -160), (6, -160), (6, -148), (-6, -148)], CYAN, hl=1.2)               # Kernlicht in der Brust
    # Schulterpanzer
    P([(-62, -176), (-34, -182), (-28, -156), (-60, -150)], STEEL, hl=1.6)
    P([(34, -182), (62, -176), (60, -150), (28, -156)], STEEL, hl=1.6)
    P([(-60, -158), (-34, -162), (-34, -156), (-60, -152)], ORANGE, hl=1.2)
    P([(34, -162), (60, -158), (60, -152), (34, -156)], ORANGE, hl=1.2)
    # linker Arm: haengt, Faust geballt
    P([(-62, -150), (-44, -150), (-46, -116), (-62, -114)], STEEL_D)
    P([(-64, -116), (-46, -116), (-48, -84), (-64, -82)], STEEL)
    P([(-66, -84), (-46, -84), (-46, -68), (-66, -68)], STEEL_D)                   # Faust
    # rechter Arm: nach oben, haelt das Gewehr
    P([(44, -150), (62, -150), (58, -186), (42, -186)], STEEL_D)
    P([(40, -186), (58, -186), (52, -214), (36, -214)], STEEL)
    P([(28, -222), (50, -222), (50, -204), (28, -204)], STEEL_D)                   # Faust ums Gewehr
    # Hals, Helm
    P([(-10, -182), (10, -182), (10, -170), (-10, -170)], STEEL_D)
    P([(-20, -214), (20, -214), (22, -192), (12, -180), (-12, -180), (-22, -192)], STEEL, hl=1.6)
    P([(-6, -226), (6, -226), (8, -212), (-8, -212)], ORANGE, hl=1.3)              # Kammflosse
    # Visier: leuchtendes T
    pen.poly(T([(-17, -202), (17, -202), (15, -196), (3, -196), (2, -186), (-2, -186), (-3, -196), (-15, -196)]), CYAN)
    pen.poly(T([(-14, -201), (-4, -201), (-5, -199), (-13, -199)]), (230, 255, 255), ink=None)


def wreck(pen, seed=8):
    """Berg aus zerstoerten Maschinen am Bildfuss: Rohre, Panzerplatten, tote Roboterkoepfe, Zahnraeder"""
    rng = np.random.default_rng(seed)
    dark = [(26, 24, 40), (36, 32, 52), (46, 40, 60), (30, 26, 34)]
    for i in range(70):
        x = rng.uniform(-10, 330)
        y = 236 - rng.uniform(0, 46) * (1.25 - abs(x - 228) / 260)
        k = rng.integers(0, 4)
        r = rng.uniform(6, 16)
        col = dark[rng.integers(0, len(dark))]
        if k == 0:                                     # Platte
            a = rng.uniform(0, math.pi)
            pts = [(x + math.cos(a + j * math.pi / 2 + rng.normal(0, 0.2)) * r * (1.4 if j % 2 else 0.8),
                    y + math.sin(a + j * math.pi / 2) * r * (1.4 if j % 2 else 0.8)) for j in range(4)]
            plate(pen, pts, col, rim=RIMC, hl=1.5)
        elif k == 1:                                   # Rohr
            a = rng.uniform(-0.6, 0.6)
            L = r * 2.4
            pen.line([(x - math.cos(a) * L, y - math.sin(a) * L), (x + math.cos(a) * L, y + math.sin(a) * L)], (10, 8, 18), r * 0.7)
            pen.line([(x - math.cos(a) * L, y - math.sin(a) * L - 1), (x + math.cos(a) * L, y + math.sin(a) * L - 1)], col, r * 0.45)
            pen.line([(x - math.cos(a) * L, y - math.sin(a) * L - r * 0.25), (x + math.cos(a) * L, y + math.sin(a) * L - r * 0.25)], RIMC, 0.6)
        elif k == 2:                                   # toter Roboterkopf mit Augenhoehlen
            pen.ell(x, y, r, r * 0.8, col)
            pen.ell(x - r * 0.35, y - r * 0.1, r * 0.22, r * 0.18, (8, 6, 14), ink=None)
            pen.ell(x + r * 0.35, y - r * 0.1, r * 0.22, r * 0.18, (8, 6, 14), ink=None)
            if rng.random() < 0.3:
                pen.ell(x - r * 0.35, y - r * 0.1, r * 0.1, r * 0.1, (255, 60, 40), ink=None)
            pen.line([(x - r * 0.8, y - r * 0.5), (x - r * 0.2, y - r * 0.8)], RIMC, 0.7)
        else:                                          # Zahnrad
            n = 8
            pts = []
            for j in range(n * 2):
                a = j * math.pi / n
                rr = r if j % 2 == 0 else r * 0.78
                pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
            plate(pen, pts, col, rim=RIMC, hl=1.4)
            pen.ell(x, y, r * 0.25, r * 0.25, (8, 6, 14), ink=None)


def compose_alpha(img, rgba):
    a = rgba[..., 3:4]
    return img * (1 - a) + rgba[..., :3] * a


def paste_rgba(img, rgba, x, y):
    h, w = rgba.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return img
    sub = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
    a = sub[..., 3:4]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + sub[..., :3] * a
    return img


def gem_rgba(fname, box, w, h=None):
    """0.84: Ausschnitt aus soleil0815s Gemini-Bild als RGBA (0..1), Magenta durchsichtig."""
    from scipy import ndimage
    a = np.asarray(Image.open("/home/claude/lh/gfxsrc/" + fname).convert("RGB")).astype(float)
    x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1]
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    m = ~((r > 170) & (b > 170) & (g < 130))
    m = ndimage.binary_opening(m, np.ones((3, 3)))
    idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
    c = c[idx[0], idx[1]]
    if h is None:
        h = round(w * (y1 - y0) / (x1 - x0))
    rgb = np.asarray(Image.fromarray(c.astype(np.uint8)).resize((w, h), Image.LANCZOS)).astype(float) / 255
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS)).astype(float) / 255
    al = np.clip((al - 0.35) / 0.3, 0, 1)
    return np.dstack([rgb, al])


def gem_logo(w):
    return gem_rgba("titel_logo.jpg", (40, 20, 2030, 500), w)


def gem_panel(w, h):
    return gem_rgba("titel_menue.jpg", (28, 22, 798, 340), w, h)


def title():
    hx, hy = 224, 232                                 # Fusspunkt des Helden
    img, heat = explosion(hx - 26, 118, 150)
    # Lichtstrahlen aus der Explosion
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    ang = np.arctan2(yy - 118, xx - hx + 26)
    rays = np.clip(np.sin(ang * 23) * np.sin(ang * 7 + 1.3), 0, 1) ** 3 * np.clip(1 - np.hypot(xx - hx, yy - 112) / 260, 0, 1)
    img += np.array([0.5, 0.18, 0.05]) * rays[..., None] * 0.6
    # Energiestrahl aus dem Gewehr in den Himmel, Blitze
    s = 0.60
    mx, my = hx + 59 * s, hy - 428 * s
    beam = np.clip(1 - np.abs(xx - mx) / 5, 0, 1) * (yy < my)
    img = img * (1 - beam[..., None] * 0.9) + np.array([0.85, 0.97, 1.0]) * beam[..., None] * 0.9
    glow = np.exp(-((xx - mx) / 14) ** 2) * (yy < my + 8)
    img += np.array([0.25, 0.45, 0.9]) * glow[..., None] * 0.7
    lightning(img, mx, my + 6, hx - 70, 150, seed=4)
    lightning(img, mx, my + 6, hx + 80, 126, seed=9, branches=2)
    lightning(img, mx + 2, 64, 300, 20, seed=11, branches=1)
    # Wrackberg und Held (Volumen-Renderer)
    import hero3d
    img = compose_alpha(img, hero3d.wreck(W, H, cx=hx))
    # 0.72: soleil0815s Gemini-Held (zielt nach oben) statt des gerenderten Helden
    import gemintro
    hr = gemintro.hero_title(200)
    hh_, hw_ = hr.shape[:2]
    full = np.zeros((H, W, 4))
    ox_, oy_ = hx - hw_ // 2, hy - hh_
    ys_, xs_ = slice(max(0, oy_), min(H, oy_ + hh_)), slice(max(0, ox_), min(W, ox_ + hw_))
    full[ys_, xs_] = hr[ys_.start - oy_:ys_.stop - oy_, xs_.start - ox_:xs_.stop - ox_]
    img = compose_alpha(img, full)
    # Funken
    rng = np.random.default_rng(21)
    for _ in range(140):
        x, y = int(rng.uniform(80, 320)), int(rng.uniform(40, 220))
        if heat[y, x] > 0.25:
            img[y, x] = (1, 0.9, 0.5) if rng.random() < 0.5 else (1, 0.6, 0.2)
    # ruhige dunkle Ecke links unten fuer das Menue
    dark = np.clip((yy - 150) / 30, 0, 1) * np.clip((210 - xx) / 50, 0, 1)
    img *= (1 - 0.80 * dark)[..., None]
    # 0.84: soleil0815s Gemini-Logo und Stahltafel fuer das Menue
    logo = gem_logo(312)
    img = paste_rgba(img, logo, (W - logo.shape[1]) // 2, 2)
    img = paste_rgba(img, gem_panel(178, 78), 0, 147)
    # Glanzsterne auf dem Logo
    for (gx, gy, L) in ():
        for k in range(-L, L + 1):
            a = 1 - abs(k) / (L + 1)
            if 0 <= gx + k < W:
                img[gy, gx + k] = img[gy, gx + k] * (1 - a) + a
            if 0 <= gy + k < H:
                img[gy + k, gx] = img[gy + k, gx] * (1 - a) + a
    return finish(img)


# 0.66: feste Titelpalette (29 Farben), damit Chrom-Blau, Visier-Cyan und das Feuer nicht um Plaetze kaempfen
TPAL = [(2, 1, 8), (22, 6, 22), (60, 6, 20), (110, 16, 16), (160, 30, 14), (212, 70, 18), (245, 126, 32), (255, 178, 60),
        (255, 222, 120), (255, 250, 220),                                   # Feuer
        (14, 14, 26), (40, 42, 64), (76, 84, 116), (124, 136, 176), (196, 206, 232),   # Stahl
        (255, 255, 255), (200, 228, 255), (110, 160, 245), (46, 70, 180), (18, 22, 80),  # Chrom oben
        (210, 180, 255), (140, 90, 220), (70, 30, 120),                        # Chrom unten
        (90, 240, 255), (200, 255, 255), (36, 140, 190),                       # Cyan
        (150, 40, 20), (90, 30, 60), (240, 90, 60)]


def finish(img):
    import world
    pal = [tuple(c / 255 for c in p) for p in TPAL]
    return world.palettize(np.clip(img, 0, 1), pal, 0.05)


def presents():
    """Vorspann-Karte: 'HELFI.SPACE PRESENTS' auf schwarzem All mit anamorphem Lichtstreif (Kino-Look)"""
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    img = np.zeros((H, W, 3))
    rng = np.random.default_rng(2)
    for _ in range(160):
        x, y = rng.integers(0, W), rng.integers(0, H)
        img[y, x] = rng.uniform(0.2, 0.7)
    cy = 150                                           # 0.109: Schrift tiefer, darueber soleil0815s Avatar
    halo = np.exp(-(((xx - 160) / 90) ** 2 + ((yy - cy) / 26) ** 2))
    img += np.array([0.06, 0.10, 0.22]) * halo[..., None]
    # 0.107 (soleil0815): "HELFI.SPACE PRESENTS" in derselben gelben Metallschrift wie die Levelwechsel ("LEVEL 2-1 /
    # THE FOUNDRY") - damit hebt es sich vom grossen Chrom-Schriftzug THE LOST HERO ab. Text bleibt wie bisher.
    import clearfont                                   # 0.123: dieselbe klare Schrift wie der Levelwechsel
    stops = [(0, (255, 255, 240)), (0.35, (255, 238, 150)), (0.7, (255, 196, 80)), (1.0, (255, 146, 44))]   # 0.111 (soleil0815: "schlecht lesbar"): hell bis unten, kein dunkles Rot mehr

    def grad(t):
        for (ta, ca), (tb, cb) in zip(stops, stops[1:]):
            if ta <= t <= tb:
                u = (t - ta) / (tb - ta)
                return np.array([ca[i] + (cb[i] - ca[i]) * u for i in range(3)]) / 255
        return np.array(stops[-1][1]) / 255

    def put(text, h, y0):
        _, mk = clearfont.render(text, h)
        w = mk.shape[1]
        x0 = (W - w) // 2
        # 0.111 (soleil0815: "schlecht lesbar"): dunkler Rand und ein Pixel Schatten nach rechts unten
        pad = np.zeros((h + 3, w + 3), bool); pad[1:h + 1, 1:w + 1] = mk
        ring = pad.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                ring |= np.roll(np.roll(pad, dy, 0), dx, 1)
        sh = np.roll(np.roll(ring, 1, 0), 1, 1)
        reg = img[y0 - 1:y0 + h + 2, x0 - 1:x0 + w + 2]
        reg[sh] = (0.02, 0.01, 0.0)
        reg[ring] = (0.16, 0.06, 0.01)
        for y in range(h):
            c = grad(y / max(1, h - 1))
            row = mk[y]
            img[y0 + y, x0:x0 + w][row] = c
    put("HELFI.SPACE", 18, cy - 18)
    put("PRESENTS", 15, cy + 8)            # 0.111: 15 statt 13 hoch (lesbarer)
    return avatar_seal(finish(img), 160, cy - 64, 48)


def avatar_seal(img, cx, cy, r):
    """0.109 (soleil0815): sein Helfi.Space-Avatar im Kreis (mit dem gruenblauen Hintergrund) ueber dem Schriftzug -
    rund ausgeschnitten, auf Amiga-Groesse verkleinert, mit duennem hellem Rand. Die Farben waehlt screens.py
    (Median-Schnitt ueber das ganze Bild) - das Siegel wird deshalb erst nach der Feuer-Palette eingesetzt."""
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sfx", "michael108", "avatar.jpg")
    src = Image.open(path).convert("RGB")
    sx, sy, sr = 341, 386, 316                         # Kreis im Originalbild
    crop = src.crop((sx - sr, sy - sr, sx + sr, sy + sr)).resize((2 * r, 2 * r), Image.LANCZOS)
    a = np.asarray(crop).astype(float) / 255
    a = np.clip((a - 0.5) * 1.12 + 0.5, 0, 1)          # etwas mehr Kontrast (8 Bit, wenige Farben)
    yy, xx = np.mgrid[0:2 * r, 0:2 * r]
    d = np.hypot(xx - r + 0.5, yy - r + 0.5)
    out = img.copy()
    y0, x0 = cy - r, cx - r
    inner = d <= r - 2
    rim = (d > r - 2) & (d <= r)
    reg = out[y0:y0 + 2 * r, x0:x0 + 2 * r]
    reg[inner] = a[inner]
    reg[rim] = (0.86, 0.92, 1.0)
    return out


def logocard():
    """Kino-Titelkarte nach dem Vorspann: das Logo allein im All, gewaltiger Lichtstreif, Funkeln"""
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    img = np.zeros((H, W, 3))
    rng = np.random.default_rng(5)
    for _ in range(200):
        x, y = rng.integers(0, W), rng.integers(0, H)
        img[y, x] = rng.uniform(0.15, 0.6)
    cy = 104
    neb = fbm(H, W, 13) * np.exp(-((yy - cy) / 70) ** 2)
    img += np.array([0.25, 0.08, 0.35]) * neb[..., None] * 0.8
    streak = np.exp(-((yy - cy - 18) / 1.4) ** 2) * np.exp(-((xx - 160) / 170) ** 2)
    img += np.array([0.6, 0.8, 1.0]) * streak[..., None] * 1.8
    flare = np.exp(-((xx - 236) ** 2 + (yy - cy + 14) ** 2) / 60)
    img += np.array([1.0, 0.95, 0.85]) * flare[..., None] * 1.5
    logo = gem_logo(304)                              # 0.84: soleil0815s Gemini-Logo
    img = paste_rgba(img, logo, (W - logo.shape[1]) // 2, cy - logo.shape[0] // 2)
    for (gx, gy, L) in ((236, cy - 14, 12), (60, cy + 22, 7)):
        for k in range(-L, L + 1):
            a = 1 - abs(k) / (L + 1)
            if 0 <= gx + k < W:
                img[gy, gx + k] = img[gy, gx + k] * (1 - a) + a
            if 0 <= gy + k < H:
                img[gy + k, gx] = img[gy + k, gx] * (1 - a) + a
    return finish(img)


if __name__ == "__main__":
    for name, fn in (("title", title), ("presents", presents)):
        a = (fn() * 255).astype(np.uint8)
        Image.fromarray(a).resize((960, 708), Image.NEAREST).save(f"/tmp/s/{name}2.png")
