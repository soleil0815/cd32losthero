"""0.72: Intro und Titel im Stil der Gemini-Grafik (soleil0815s Bilder aus gfxsrc/). Bilder RGB 0..1, 320 breit."""
import numpy as np
from PIL import Image, ImageEnhance

G = "/home/claude/lh/gfxsrc/"


def _crop(f, box, H, W=320):
    from PIL import ImageFilter
    im = Image.open(G + f).convert("RGB").crop(box).resize((W, H), Image.LANCZOS)
    im = im.filter(ImageFilter.ModeFilter(3))        # ruhigere Flaechen: packt deutlich besser (Diskette 1 ist voll)
    im = ImageEnhance.Contrast(im).enhance(1.12)
    return np.asarray(im).astype(float) / 255.0


def _vignette(a, k=0.45):
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
    return a * (1 - k * np.clip(d - 0.55, 0, 1))[..., None]


def intro1_tall():
    # Bergbauwelt VESPERA: Blick aus der Station auf den Gasriesen (rechte Haelfte von soleil0815s Szene, ohne Anzeige)
    return _vignette(_crop("input_file_4.png", (600, 0, 1304, 520), 236))


def _replace_magenta_bg(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    bg = (r > 0.30) & (b > 0.30) & (g < 0.22) & (np.abs(r - b) < 0.3)
    h, w = a.shape[:2]
    yy = np.mgrid[0:h, 0:w][0] / h
    sky = np.stack([0.10 + 0.25 * yy, 0.02 + 0.03 * yy, 0.04 + 0.02 * yy], -1)   # dunkles Glutrot nach unten
    out = a.copy(); out[bg] = sky[bg]
    return out


def intro2(alt=False):
    # NEXUS erwacht: die Maschine mit dem leuchtenden Kern
    a = _replace_magenta_bg(_crop("input_file_3.png", (0, 40, 1376, 685), 150))
    if alt:                                               # Kern pulsiert
        cy = (a[..., 1] > 0.6) & (a[..., 2] > 0.6) & (a[..., 0] < 0.6)
        a[cy] = np.clip(a[cy] * 1.35 + 0.1, 0, 1)
    return _vignette(a, 0.3)


def intro3():
    # nur einer ueberlebt - die Hoehlen unter der Kolonie
    a = _crop("input_file_9.png", (0, 30, 1376, 675), 150)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    hole = (r > 0.30) & (b > 0.25) & (g < 0.6 * np.minimum(r, b)) & (np.abs(r - b) < 0.35)
    from scipy import ndimage
    hole = ndimage.binary_dilation(ndimage.binary_closing(hole, iterations=2), iterations=2) & (g < 0.45)
    cave = _crop("welt1_hintergrund2.jpg", (200, 120, 1176, 577), 150) * 0.55     # Blick in die dunkle Hoehle
    a[hole] = cave[hole]
    return _vignette(a)


def intro4(alt=False):
    # Jahre spaeter: der Held stellt sich der Maschinenarmee
    a = _crop("input_file_5.png", (0, 0, 1376, 645), 150)
    if alt:
        hot = (a[..., 0] > 0.75) & (a[..., 1] > 0.45)
        a[hot] = np.clip(a[hot] * 1.25 + 0.08, 0, 1)
    return _vignette(a, 0.3)


def hero_title(H=200):
    """Held zielt nach oben (Blatt 16, Bild 0) als RGBA fuer den Titel."""
    import sys; sys.path.insert(0, "/home/claude/lh")
    import sheetcut
    from scipy import ndimage
    a = sheetcut.load(16); m, p = sheetcut.parts(a)
    x0, y0, x1, y1 = sorted(p)[0]
    c = a[y0:y1, x0:x1]; mm = m[y0:y1, x0:x1]
    lab, n = ndimage.label(mm)
    if n > 1:
        s = ndimage.sum(mm, lab, range(1, n + 1)); mm = lab == (1 + int(np.argmax(s)))
    idx = ndimage.distance_transform_edt(~mm, return_distances=False, return_indices=True)
    c = c[idx[0], idx[1]]
    W = round((x1 - x0) * H / (y1 - y0))
    rgb = np.asarray(Image.fromarray(c.astype(np.uint8)).resize((W, H), Image.LANCZOS)).astype(float) / 255
    al = np.asarray(Image.fromarray((mm * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)).astype(float) / 255
    rgb = np.clip(rgb * 1.25 + 0.03, 0, 1)
    return np.concatenate([rgb, al[..., None]], -1)


def szene(f, ycen):
    """0.98: Zwischensequenz aus soleil0815s Gemini-Bild (1152 x 928): Band 320 x 150 um die Hoehe ycen (0..1)."""
    im = Image.open(G + f)
    W, H = im.size
    h = int(W * 150 / 320)
    y0 = max(0, min(H - h, int(H * ycen - h / 2)))
    return _vignette(_crop(f, (0, y0, W, y0 + h), 150), 0.3)


def outro1():
    """0.85: Der Kern erlischt - soleil0815s NEXUS-Maschine (Intro-Bild 2), Kern dunkel und gesprungen, Funken."""
    from scipy import ndimage
    a = intro2()
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    glow = (b > 0.45) & (g > 0.35) & (b > r * 1.3)                 # cyan Kern und Leuchtlinien
    eyes = (r > 0.55) & (g < 0.3) & (b < 0.3) & (np.mgrid[0:150, 0:320][0] < 60)
    lum = a.mean(-1, keepdims=True)
    dead = np.concatenate([lum * 0.35, lum * 0.38, lum * 0.45], -1)
    a[glow] = dead[glow]; a[eyes] = dead[eyes]
    a = a * 0.62 + np.array([0.0, 0.0, 0.03])                       # Maschine verliert ihr Licht
    rng = np.random.default_rng(4)
    cy, cx = 77, 160                                                # Risse im Kern
    for k in range(7):
        ang = rng.uniform(0, 2 * np.pi); L = rng.uniform(10, 22)
        x, y = cx, cy
        for st in range(int(L)):
            ang += rng.uniform(-0.4, 0.4)
            x += np.cos(ang); y += np.sin(ang)
            if 0 <= int(y) < 150 and 0 <= int(x) < 320:
                a[int(y), int(x)] = (0.95, 0.95, 1.0) if st < 4 else (0.6, 0.7, 0.85)
    for _ in range(70):                                             # Funkenregen
        x, y = int(rng.uniform(40, 280)), int(rng.uniform(5, 145))
        L = int(rng.integers(1, 4))
        for k in range(L):
            if y + k < 150:
                a[y + k, x] = (1, 0.85, 0.4) if k == 0 else (1, 0.5, 0.15)
    return _vignette(np.clip(a, 0, 1), 0.5)


def outro2():
    """0.85: Sonnenaufgang ueber einer freien Welt - soleil0815s Gemini-Held auf dem Fels, Gegenlicht."""
    H, W = 150, 320
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    t = yy / H
    sky = np.stack([0.20 + 0.80 * t ** 0.8, 0.12 + 0.55 * t ** 1.3, 0.38 - 0.10 * t], -1)
    sx, sy = 228, 112
    d = np.hypot(xx - sx, (yy - sy) * 1.2)
    sky += np.array([1.0, 0.75, 0.35])[None, None] * np.exp(-d / 38)[..., None] * 0.7
    sun = d < 22
    sky[sun] = (1.0, 0.96, 0.82)
    ang = np.arctan2(yy - sy, xx - sx)
    rays = np.clip(np.sin(ang * 18) * 0.5 + 0.5, 0, 1) ** 6 * np.exp(-d / 140) * (yy < sy)
    sky += np.array([1.0, 0.8, 0.5]) * rays[..., None] * 0.35
    a = np.clip(sky, 0, 1)
    # ferne Industrie-Silhouetten (aus soleil0815s Giesserei-Hintergrund), im Gegenlicht violett
    bg = _crop("giesserei_hintergrund.jpg", (0, 150, 1376, 560), 56)
    lumb = bg.mean(-1)
    sil = lumb < np.percentile(lumb, 45)
    sil[:12] &= False
    from scipy import ndimage as _nd
    sil = _nd.binary_opening(_nd.binary_closing(sil, np.ones((3, 3)), iterations=2), np.ones((2, 2)))
    sil = _nd.binary_fill_holes(sil | (np.arange(56)[:, None] > 40))
    band = np.zeros((H, W), bool); band[H - 56:, :] = sil
    a[band] = a[band] * 0.25 + np.array([0.20, 0.09, 0.20]) * 0.75
    # Felsklippe links (flaches Plateau, dann steil abfallend)
    xs_ = np.arange(W).astype(float)
    top = np.where(xs_ < 120, 104 + 3 * np.sin(xs_ / 9), 104 + (xs_ - 120) * 1.4) + 2 * np.sin(xs_ / 4)
    cliff = yy > top[None, :]
    a[cliff] = (0.09, 0.04, 0.07)
    rim = cliff & ~np.roll(cliff, 1, 0)
    a[rim] = (0.95, 0.55, 0.25)
    # Held im Gegenlicht (zielt nach oben: Sieg)
    hr = hero_title(92)
    h_, w_ = hr.shape[:2]
    ox = 50; oy = int(top[ox + w_ // 2]) - h_ + 3
    lum = hr[..., :3].mean(-1, keepdims=True)
    hero = hr[..., :3] * 0.30 + np.array([0.05, 0.03, 0.08]) + lum * np.array([0.10, 0.05, 0.08])
    al = hr[..., 3:4]
    from scipy import ndimage
    m_ = hr[..., 3] > 0.5
    edge_r = m_ & ~np.roll(m_, -2, 1)                                # Lichtkante rechts (zur Sonne)
    hero[edge_r] = (1.0, 0.75, 0.4)
    sub = a[oy:oy + h_, ox:ox + w_]
    a[oy:oy + h_, ox:ox + w_] = sub * (1 - al) + hero * al
    rng = np.random.default_rng(3)                                  # Voegel
    for _ in range(5):
        x, y = int(rng.uniform(150, 300)), int(rng.uniform(15, 55))
        for dx, dy in ((-2, 0), (-1, -1), (0, 0), (1, -1), (2, 0)):
            a[y + dy, x + dx] = (0.25, 0.12, 0.22)
    return _vignette(np.clip(a, 0, 1), 0.25)
