"""The Lost Hero - Zeichen-Grundlage (wiederhergestellt aus mockup2/3): Rauschen, Materialrampen, Primitive mit Volumen."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, HUD = 320, 256, 20
rng = np.random.default_rng(11)
YY, XX = np.mgrid[0:H, 0:W].astype(float)
BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
B = BAY[YY.astype(int) % 4, XX.astype(int) % 4]
C = np.zeros((H, W, 3))


# ---------------- Hilfsfunktionen ----------------
def sm(t):
    return t * t * (3 - 2 * t)


def vnoise(h, w, sx, sy, seed):
    r = np.random.default_rng(seed)
    g = r.random((int(h / sy) + 3, int(w / sx) + 3))
    y = np.arange(h) / sy
    x = np.arange(w) / sx
    y0 = np.floor(y).astype(int)
    x0 = np.floor(x).astype(int)
    fy = sm(y - y0)[:, None]
    fx = sm(x - x0)[None, :]
    a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(h, w, sx, sy, seed, octv=5):
    s, amp, tot = 0, 1.0, 0
    for o in range(octv):
        s = s + amp * vnoise(h, w, max(1, sx / 2 ** o), max(1, sy / 2 ** o), seed + o * 7)
        tot += amp
        amp *= 0.5
    return s / tot


def fbm1(sx, seed, octv=5):
    return fbm(1, W, sx, 1, seed, octv)[0]


def R(*cols):
    return np.array(cols, float) / 255.0


def ramp(mat, t, b, dith=0.35):
    n = len(mat)
    idx = np.clip(np.round(t * (n - 1) + (b - 0.5) * dith), 0, n - 1).astype(int)
    return mat[idx]


def lerp(a, b, t):
    return a + (b - a) * t


def glow(cx, cy, rad, col, s=1.0):
    r = int(rad * 3) + 1
    y0, y1 = max(0, int(cy) - r), min(H, int(cy) + r)
    x0, x1 = max(0, int(cx) - r), min(W, int(cx) + r)
    d = np.hypot(XX[y0:y1, x0:x1] + .5 - cx, YY[y0:y1, x0:x1] + .5 - cy)
    C[y0:y1, x0:x1] += (s * np.exp(-(d / rad) ** 2))[..., None] * np.array(col)


# Licht: Hauptlicht von links oben, Sonnen-Kante von rechts
LV = np.array([-0.55, -0.7, 0.45]); LV /= np.linalg.norm(LV)
RV = np.array([0.95, -0.15, 0.2]); RV /= np.linalg.norm(RV)
SUN = np.array([1.0, 0.55, 0.28])

# Materialrampen (hue-shifted, dunkel -> hell)
ARMOR = R((6, 8, 36), (26, 34, 100), (64, 84, 165), (130, 150, 215), (200, 212, 245), (255, 255, 255))
REDA = R((50, 0, 12), (140, 10, 24), (215, 36, 40), (255, 110, 90), (255, 210, 190))
DARK = R((8, 8, 16), (20, 20, 34), (38, 38, 58), (66, 66, 92), (110, 110, 140))
METAL = R((14, 14, 26), (40, 44, 62), (78, 86, 110), (130, 140, 165), (190, 200, 220), (245, 248, 255))
VISOR = R((140, 40, 10), (230, 100, 20), (255, 170, 50), (255, 235, 150), (255, 255, 230))
SCARF = R((50, 6, 22), (110, 14, 30), (180, 30, 36), (235, 80, 50), (255, 160, 100))
CHITIN = R((8, 8, 16), (32, 32, 48), (70, 70, 92), (120, 120, 145), (185, 185, 205), (250, 250, 255))
CRYST = R((10, 40, 90), (20, 90, 170), (40, 160, 230), (120, 225, 255), (230, 255, 255))
RED = R((90, 0, 10), (200, 20, 20), (255, 90, 60), (255, 220, 180))
MAG = R((90, 10, 80), (190, 30, 170), (255, 90, 230), (255, 200, 255))
GREEN = R((10, 70, 20), (40, 170, 60), (140, 255, 120), (230, 255, 220))
MUSH = R((20, 10, 40), (50, 24, 80), (90, 50, 120), (140, 90, 160), (200, 150, 200))


# ---------------- Sprite-Renderer (Primitive mit Volumen) ----------------
class Spr:
    def __init__(s):
        s.col = np.zeros((H, W, 3)); s.a = np.zeros((H, W), bool)


cur = None


def begin():
    global cur
    cur = Spr()


def erode(m):
    p = np.pad(m, 1)
    return m & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]


def dilate(m):
    p = np.pad(m, 1)
    return m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def shade(nx, ny, nz, mat, b, emis=False, amb=0.1, rim=0.9, bias=0.0):
    if emis:
        t = np.clip(0.35 + nz * 0.65 + bias, 0, 1)
        return ramp(mat, t, b)
    diff = np.clip(nx * LV[0] + ny * LV[1] + nz * LV[2], 0, 1)
    t = np.clip(amb + (1 - amb) * diff + bias, 0, 1)
    col = ramp(mat, t, b)
    r = np.clip(nx * RV[0] + ny * RV[1] + nz * RV[2], 0, 1) ** 2 * (1 - nz) ** 1.2
    return col + (r * rim)[..., None] * SUN * 0.85


def put(m, col, y0, x0, edge, mat):
    if edge:
        e = m & ~erode(m)
        col = col.copy(); col[e] = mat[0]
    sl = (slice(y0, y0 + m.shape[0]), slice(x0, x0 + m.shape[1]))
    cur.col[sl][m] = col[m]
    cur.a[sl][m] = True


def box(cx, cy, r):
    x0, x1 = max(0, int(cx - r) - 1), min(W, int(cx + r) + 2)
    y0, y1 = max(0, int(cy - r) - 1), min(H, int(cy + r) + 2)
    return y0, y1, x0, x1


def ell(cx, cy, rx, ry, mat, edge=False, emis=False, seams=0, bias=0.0, rim=0.9):
    y0, y1, x0, x1 = box(cx, cy, max(rx, ry))
    X = XX[y0:y1, x0:x1] + .5; Y = YY[y0:y1, x0:x1] + .5
    u = (X - cx) / rx; v = (Y - cy) / ry
    q = u * u + v * v
    m = q <= 1
    nz = np.sqrt(np.clip(1 - q, 0, 1))
    col = shade(u, v, nz, mat, B[y0:y1, x0:x1], emis, bias=bias, rim=rim)
    if seams:
        sm_ = m & (np.abs(((X - cx) % seams) - seams / 2) > seams / 2 - 0.8) & (v < 0.6)
        col[sm_] = col[sm_] * 0.45
    put(m, col, y0, x0, edge, mat)


def cap(ax, ay, bx, by, r, mat, edge=False, emis=False, rings=0, bias=0.0):
    y0, y1, x0, x1 = box((ax + bx) / 2, (ay + by) / 2, max(abs(ax - bx), abs(ay - by)) / 2 + r)
    X = XX[y0:y1, x0:x1] + .5; Y = YY[y0:y1, x0:x1] + .5
    abx, aby = bx - ax, by - ay
    L2 = abx * abx + aby * aby + 1e-9
    t = np.clip(((X - ax) * abx + (Y - ay) * aby) / L2, 0, 1)
    dx = X - (ax + t * abx); dy = Y - (ay + t * aby)
    d = np.hypot(dx, dy)
    m = d <= r
    nz = np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))
    col = shade(dx / r, dy / r, nz, mat, B[y0:y1, x0:x1], emis, bias=bias)
    if rings:
        rg = m & (np.abs((t * np.sqrt(L2)) % rings - rings / 2) < 0.6) & (t > 0.08) & (t < 0.92)
        col[rg] = col[rg] * 0.4
    put(m, col, y0, x0, edge, mat)


def poly(pts, mat, tfun, edge=True):
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).polygon([(float(x), float(y)) for x, y in pts], fill=255)
    m = np.array(im) > 0
    col = np.zeros((H, W, 3))
    t = np.clip(tfun(XX, YY), 0, 1)
    col[m] = ramp(mat, t[m], B[m])
    put(m, col, 0, 0, edge, mat)


def end(outline=(0.03, 0.015, 0.06)):
    a = cur.a
    ol = dilate(a) & ~a
    C[a] = cur.col[a]
    C[ol] = outline


# ================= HINTERGRUND =================
