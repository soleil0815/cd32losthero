"""0.66 Titelheld mit Volumen: jede Ruestungsplatte wird als Hoehenfeld (Abstand zum Rand) gerendert,
daraus Normalen, Schlaglicht von oben links, Glanzpunkt und orangefarbenes Gegenlicht der Explosion an den
Kanten. Ergebnis RGBA in Bildgroesse. Frontal, breitbeinig, Gewehr in den Himmel gereckt."""
import math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

SS = 3
KEY = np.array([-0.45, -0.75, 0.55]); KEY /= np.linalg.norm(KEY)
HV = KEY + np.array([0, 0, 1.0]); HV /= np.linalg.norm(HV)
RIM = np.array([1.0, 0.55, 0.18])
AMB = np.array([0.20, 0.16, 0.30])

STEEL = np.array([0.46, 0.52, 0.68])
STEELD = np.array([0.22, 0.24, 0.34])
JOINT = np.array([0.12, 0.12, 0.18])
ORNG = np.array([0.98, 0.52, 0.14])
CYAN = np.array([0.45, 1.0, 1.0])


class Body:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.rgb = np.zeros((H * SS, W * SS, 3))
        self.a = np.zeros((H * SS, W * SS))

    def part(self, shape, base, bevel=6.0, spec=0.55, rim=1.0, emissive=False, round_=False):
        """shape: Liste von Punkten (Polygon) oder ('ell', cx, cy, rx, ry). Koordinaten in Bildpixeln."""
        m = Image.new("L", (self.W * SS, self.H * SS), 0)
        d = ImageDraw.Draw(m)
        if shape[0] == "ell":
            _, cx, cy, rx, ry = shape
            d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], fill=255)
        else:
            d.polygon([(x * SS, y * SS) for x, y in shape], fill=255)
        mask = np.asarray(m) > 127
        if not mask.any():
            return
        ys, xs = np.where(mask)
        y0, y1, x0, x1 = max(0, ys.min() - 2), ys.max() + 3, max(0, xs.min() - 2), xs.max() + 3
        mk = mask[y0:y1, x0:x1]
        dist = ndimage.distance_transform_edt(mk)
        b = bevel * SS
        if round_:
            h = np.sqrt(np.clip(dist / b, 0, 1) * (2 - np.clip(dist / b, 0, 1)))
        else:
            h = np.clip(dist / b, 0, 1)
            h = np.sin(h * math.pi / 2)
        gy, gx = np.gradient(h * b * 0.9)
        n = np.dstack([-gx, -gy, np.ones_like(h)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        dif = np.clip(n @ KEY, 0, 1)
        sp = np.clip(n @ HV, 0, 1) ** 24 * spec
        edge = (1 - n[..., 2]) ** 1.5
        # Gegenlicht kommt von hinten-rechts: rechte und obere Kanten gluehen
        rimw = np.clip(n[..., 0] * 0.9 + 0.35 - n[..., 1] * 0.3, 0, 1) * edge * rim * 1.5
        if emissive:
            col = np.clip(base * (0.75 + 0.5 * h[..., None]), 0, 1)
        else:
            col = base * (AMB + 0.95 * dif[..., None]) + sp[..., None] + RIM * rimw[..., None] * 0.85
        # Fuge am Plattenrand
        seam = dist < 1.2 * SS
        col[seam] = col[seam] * 0.25
        sl = (slice(y0, y1), slice(x0, x1))
        self.rgb[sl][mk] = col[mk]
        self.a[sl][mk] = 1

    def out(self):
        im = Image.fromarray((np.clip(self.rgb, 0, 1) * 255).astype(np.uint8))
        al = Image.fromarray((self.a * 255).astype(np.uint8))
        rgb = np.asarray(im.resize((self.W, self.H), Image.LANCZOS), float) / 255
        a = np.asarray(al.resize((self.W, self.H), Image.LANCZOS), float) / 255
        # dunkler Umriss um die ganze Figur
        hard = a > 0.5
        ring = ndimage.binary_dilation(hard, iterations=1) & ~hard
        out = np.dstack([rgb, a])
        out[ring] = [0.03, 0.02, 0.06, 1.0]
        return out


def hero(W, H, ox, oy, s):
    """Nullpunkt (ox, oy) = Boden zwischen den Fuessen; s = Pixel je Einheit (Figur ~ 235 Einheiten ohne Gewehr)"""
    B = Body(W, H)
    T = lambda pts: [(ox + x * s, oy + y * s) for x, y in pts]
    E = lambda cx, cy, rx, ry: ("ell", ox + cx * s, oy + cy * s, rx * s, ry * s)
    bv = 7 * s
    # --- Gewehr (hinter allem): senkrecht ueber der erhobenen Faust
    B.part(T([(52, -300), (66, -300), (68, -392), (62, -414), (56, -414), (50, -392)]), STEELD, bevel=3 * s)
    B.part(T([(48, -372), (70, -372), (70, -356), (48, -356)]), ORNG, bevel=2 * s)
    B.part(T([(55, -414), (63, -414), (62, -428), (56, -428)]), JOINT, bevel=2 * s)
    B.part(T([(46, -338), (72, -338), (74, -306), (44, -306)]), STEEL, bevel=4 * s)            # Gehaeuse
    B.part(T([(55, -332), (63, -332), (63, -314), (55, -314)]), CYAN, emissive=True)
    # --- Beine: breitbeinig, Knie nach aussen
    for sx in (-1, 1):
        f = lambda pts: T([(x * sx, y) for x, y in pts])
        e = lambda cx, cy, rx, ry: E(cx * sx, cy, rx, ry)
        B.part(f([(10, -126), (38, -126), (52, -80), (30, -76)]), JOINT, bevel=3 * s)
        B.part(f([(6, -130), (40, -128), (48, -104), (54, -82), (34, -76), (18, -100)]), STEEL, bevel=bv)   # Oberschenkel
        B.part(f([(32, -82), (56, -84), (66, -40), (64, -16), (46, -16), (38, -40)]), STEEL, bevel=bv)      # Schienbein
        B.part(e(45, -80, 13, 12), ORNG, bevel=6 * s, round_=True)                                          # Knie
        B.part(f([(40, -20), (70, -20), (82, -4), (82, 0), (34, 0), (36, -8)]), STEELD, bevel=4 * s)        # Stiefel
        B.part(f([(42, -18), (66, -18), (66, -12), (42, -12)]), ORNG, bevel=2 * s)
    # --- Becken, Guertel
    B.part(T([(-40, -142), (40, -142), (44, -120), (22, -108), (-22, -108), (-44, -120)]), STEELD, bevel=5 * s)
    B.part(T([(-42, -148), (42, -148), (42, -138), (-42, -138)]), JOINT, bevel=2 * s)
    B.part(T([(-9, -150), (9, -150), (9, -134), (-9, -134)]), ORNG, bevel=3 * s)
    # --- Rumpf: V-Form, Bauchplatten, zwei Brustplatten
    B.part(T([(-32, -200), (32, -200), (22, -146), (-22, -146)]), JOINT, bevel=3 * s)
    for i, y in enumerate((-174, -162, -150)):
        B.part(T([(-20 + i, y), (-2, y), (-2, y + 10), (-19 + i, y + 10)]), STEEL, bevel=3 * s)
        B.part(T([(2, y), (20 - i, y), (19 - i, y + 10), (2, y + 10)]), STEEL, bevel=3 * s)
    B.part(T([(-56, -228), (-4, -232), (-2, -194), (-14, -180), (-42, -186), (-60, -206)]), STEEL, bevel=10 * s, spec=0.8)
    B.part(T([(4, -232), (56, -228), (60, -206), (42, -186), (14, -180), (2, -194)]), STEEL, bevel=10 * s, spec=0.8)
    B.part(E(0, -206, 7, 7), CYAN, emissive=True)                                                          # Kernlicht
    # --- linker Arm haengt, Faust geballt
    B.part(T([(-62, -214), (-44, -212), (-46, -166), (-64, -162)]), JOINT, bevel=3 * s)
    B.part(T([(-66, -208), (-46, -206), (-46, -172), (-66, -170)]), STEELD, bevel=5 * s)                   # Oberarm
    B.part(T([(-66, -170), (-46, -170), (-46, -128), (-68, -124)]), STEEL, bevel=6 * s)                    # Unterarm-Schiene
    B.part(T([(-70, -132), (-44, -132), (-44, -116), (-70, -116)]), ORNG, bevel=3 * s)
    B.part(E(-57, -104, 13, 13), STEELD, bevel=6 * s, round_=True)                                         # Faust
    # --- rechter Arm: Oberarm schraeg nach aussen oben, Unterarm senkrecht zur Faust mit dem Gewehr
    B.part(T([(44, -214), (66, -228), (84, -262), (66, -272)]), JOINT, bevel=4 * s)
    B.part(E(76, -264, 11, 11), STEELD, bevel=5 * s, round_=True)                                          # Ellbogen
    B.part(T([(66, -270), (86, -268), (72, -304), (52, -300)]), STEEL, bevel=6 * s)                        # Unterarm-Schiene
    B.part(T([(62, -284), (82, -282), (79, -274), (60, -276)]), ORNG, bevel=2 * s)
    B.part(E(60, -306, 13, 12), STEELD, bevel=6 * s, round_=True)                                          # Faust ums Gewehr
    # --- Schulterpanzer (zweilagig)
    for sx in (-1, 1):
        B.part(E(54 * sx, -222, 27, 21), STEEL, bevel=12 * s, round_=True, spec=0.9)
        B.part(T([(36 * sx, -212), (80 * sx, -214), (78 * sx, -204), (36 * sx, -202)][::sx]), ORNG, bevel=3 * s)
    # --- Hals und Helm
    B.part(T([(-11, -244), (11, -244), (13, -226), (-13, -226)]), JOINT, bevel=3 * s)
    B.part(E(0, -262, 21, 23), STEEL, bevel=14 * s, round_=True, spec=0.95)                                # Helmkuppel
    B.part(T([(-19, -256), (19, -256), (15, -238), (6, -232), (-6, -232), (-15, -238)]), STEELD, bevel=4 * s)  # Kinnschutz
    B.part(T([(-4, -292), (4, -292), (5, -272), (-5, -272)]), ORNG, bevel=2 * s)                            # Kamm
    B.part(T([(-18, -266), (18, -266), (16, -259), (3, -259), (2, -246), (-2, -246), (-3, -259), (-16, -259)]),
           CYAN, emissive=True)                                                                            # T-Visier
    return B.out()


def wreck(W, H, seed=8, cx=222):
    """Wrackberg aus toten Maschinen mit Volumen und Gegenlicht"""
    rng = np.random.default_rng(seed)
    B = Body(W, H)
    darks = [np.array([0.20, 0.20, 0.30]), np.array([0.26, 0.24, 0.34]), np.array([0.16, 0.15, 0.22])]
    items = []
    for i in range(80):
        x = rng.uniform(-20, W + 20)
        hmax = 50 * max(0.25, 1.2 - abs(x - cx) / 230)
        y = H - rng.uniform(-4, hmax)
        items.append((y, x))
    items.sort()
    for y, x in items:
        k = rng.integers(0, 4)
        r = rng.uniform(7, 17)
        col = darks[rng.integers(0, 3)]
        if k == 0:
            a = rng.uniform(0, math.pi)
            pts = [(x + math.cos(a + j * math.pi / 2) * r * (1.5 if j % 2 else 0.7),
                    y + math.sin(a + j * math.pi / 2) * r * (1.5 if j % 2 else 0.7)) for j in range(4)]
            B.part(pts, col, bevel=4)
        elif k == 1:
            a = rng.uniform(-0.5, 0.5); L = r * 2.2; w = r * 0.35
            dx, dy = math.cos(a), math.sin(a)
            pts = [(x - dx * L - dy * w, y - dy * L + dx * w), (x + dx * L - dy * w, y + dy * L + dx * w),
                   (x + dx * L + dy * w, y + dy * L - dx * w), (x - dx * L + dy * w, y - dy * L - dx * w)]
            B.part(pts, col, bevel=w, round_=True)
        elif k == 2:
            B.part(("ell", x, y, r, r * 0.85), col, bevel=r * 0.8, round_=True)
            for ex in (-0.38, 0.38):
                B.part(("ell", x + ex * r, y - r * 0.1, r * 0.22, r * 0.2), np.array([0.02, 0.02, 0.04]), bevel=1)
                if rng.random() < 0.35:
                    B.part(("ell", x + ex * r, y - r * 0.1, r * 0.1, r * 0.1), np.array([1.0, 0.25, 0.15]), emissive=True)
        else:
            n = 9
            pts = []
            for j in range(n * 2):
                a = j * math.pi / n
                rr = r if j % 2 == 0 else r * 0.8
                pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
            B.part(pts, col, bevel=r * 0.4)
            B.part(("ell", x, y, r * 0.25, r * 0.25), np.array([0.03, 0.03, 0.05]), bevel=1)
    return B.out()
