"""0.84: soleil0815s Gemini-Schrift (gfxsrc/titel_schrift.jpg) - Metallbuchstaben gelb -> orange -> rot.

glyph(ch)          -> (RGB 0..255, Maske) in Originalgroesse
render(text, h)    -> (RGB, Maske) einer Zeile in Hoehe h (Pixel), Abstand passend
mask8(ch)          -> 8x8-Bitmuster (Zeilen-Bytes) fuer die Bildschirmschrift font8.bin
"""
import numpy as np
from PIL import Image
from scipy import ndimage

SRC = "/home/claude/lh/gfxsrc/titel_schrift.jpg"
_c = {}


def _sheet():
    if "a" not in _c:
        a = np.asarray(Image.open(SRC).convert("RGB")).astype(float)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        mag = (r > 170) & (b > 170) & (g < 120)
        m = ndimage.binary_opening(~mag, np.ones((3, 3)))
        lab, n = ndimage.label(m)
        bx = [(o[1].start, o[0].start, o[1].stop, o[0].stop) for o in ndimage.find_objects(lab)
              if (o[0].stop - o[0].start) * (o[1].stop - o[1].start) > 40]
        rows = {}
        for x0, y0, x1, y1 in bx:
            cy = (y0 + y1) / 2
            k = 0 if cy < 130 else 1 if cy < 260 else 2 if cy < 640 else 3
            rows.setdefault(k, []).append((x0, y0, x1, y1))
        for k in rows:
            rows[k].sort()
        G = {}
        for ch, b_ in zip("ABCDEFGHIJKLM", rows[0]):
            G[ch] = b_
        for ch, b_ in zip("NOPQRSTUVWXYZ", rows[1]):
            G[ch] = b_
        d = rows[2]                                   # Gemini hat die 7 doppelt gezeichnet
        for ch, b_ in zip("01234567", d[:8]):
            G[ch] = b_
        G["8"], G["9"] = d[9], d[10]
        p = rows[3]
        G["."] = p[0]; G[","] = p[2]; G["!"] = p[3]; G["?"] = p[4]; G["-"] = p[5]
        G[":"] = (p[6][0], p[6][1], p[7][2], p[7][3])
        G["/"] = p[8]; G["("] = p[9]; G[")"] = p[10]; G["+"] = p[12]
        _c["a"], _c["m"], _c["G"] = a, m, G
    return _c["a"], _c["m"], _c["G"]


CAP_TOP, CAP_BOT = 1, 127            # Buchstabenhoehe im Blatt (fuer Grundlinie)
DIG_TOP, DIG_BOT = 518, 638


def glyph(ch):
    a, m, G = _sheet()
    x0, y0, x1, y1 = G[ch]
    return a[y0:y1, x0:x1], m[y0:y1, x0:x1], (y0, y1)


def _line_box(ch):
    """Senkrechter Bereich der Zeile, zu der das Zeichen gehoert (damit . und - richtig sitzen)."""
    a, m, G = _sheet()
    y0, y1 = G[ch][1], G[ch][3]
    if ch.isalpha():
        return (1, 127) if y0 < 130 else (131, 257)
    return (DIG_TOP, DIG_BOT) if ch.isdigit() else (647, 767)


def render(text, h, gap=0.12, space=0.45):
    """Textzeile in Hoehe h (Grossbuchstaben fuellen h). Gibt (RGB, Maske)."""
    s = h / 125.0
    parts = []
    for ch in text.upper():
        if ch == " " or (ch not in _sheet()[2] and ch not in F57):
            w = max(2, round(125 * space * s))
            parts.append((np.zeros((h, w, 3)), np.zeros((h, w), bool)))
            continue
        if ch not in _sheet()[2]:                         # Zeichen fehlt im Blatt: kantiges Raster vergroessern
            b = np.array([[c == "1" for c in r] for r in F57[ch]])
            mm = np.asarray(Image.fromarray((b * 255).astype(np.uint8)).resize((max(2, round(h * 5 / 7)), h), Image.NEAREST)) > 0
            parts.append((np.zeros(mm.shape + (3,)), mm))
            g = max(1, round(125 * gap * s))
            parts.append((np.zeros((h, g, 3)), np.zeros((h, g), bool)))
            continue
        a, m, G = _sheet()
        x0, y0, x1, y1 = G[ch]
        ly0, ly1 = _line_box(ch)
        c = a[ly0:ly1, x0:x1]; mk = m[ly0:ly1, x0:x1].copy()
        mk[:max(0, y0 - ly0)] = False; mk[y1 - ly0:] = False
        W = max(1, round((x1 - x0) * s))
        rgb = np.asarray(Image.fromarray(c.astype(np.uint8)).resize((W, h), Image.LANCZOS)).astype(float)
        mm = np.asarray(Image.fromarray((mk * 255).astype(np.uint8)).resize((W, h), Image.BOX)) > 110
        parts.append((rgb, mm))
        g = max(1, round(125 * gap * s))
        parts.append((np.zeros((h, g, 3)), np.zeros((h, g), bool)))
    rgb = np.concatenate([p[0] for p in parts], 1)
    mk = np.concatenate([p[1] for p in parts], 1)
    return rgb, mk


def mask8(ch):
    """8x8-Bitmuster: Buchstabe 7 hoch (Zeile 0..6), bis 7 breit, mittig; Zeile 7 frei (Abstand)."""
    if ch == " ":
        return [0] * 8
    if ch == ">":                                     # Auswahlpfeil (wie soleil0815s Menue-Pfeil)
        rows = ["1100000", "1111000", "1111110", "1111111", "1111110", "1111000", "1100000"]
        return [int(r + "0", 2) for r in rows] + [0]
    if ch not in _sheet()[2]:
        return [0] * 8
    a, m, G = _sheet()
    x0, y0, x1, y1 = G[ch]
    ly0, ly1 = _line_box(ch)
    lum = a[ly0:ly1, x0:x1].mean(-1)
    inner = m[ly0:ly1, x0:x1] & (lum > 70)           # nur die helle Fuellung, nicht die schwarze Kontur
    inner[:max(0, y0 - ly0)] = False; inner[y1 - ly0:] = False
    W = 7 if (x1 - x0) > 120 else 6 if (x1 - x0) > 70 else max(2, round((x1 - x0) / 125 * 7))
    sm = np.asarray(Image.fromarray((inner * 255).astype(np.uint8)).resize((W, 7), Image.BOX)).astype(float)
    b = sm > 95
    out = []
    xo = (8 - W) // 2
    for y in range(7):
        v = 0
        for x in range(W):
            if b[y, x]:
                v |= 0x80 >> (xo + x)
        out.append(v)
    return out + [0]


# 0.84: 8x8 aus dem Blatt wird zu klumpig - fuer die kleine Bildschirmschrift ein kantiges 5x7-Raster im Stil von
# soleil0815s Schrift (eckig, fett), waagrecht auf 2 Pixel Strichstaerke verbreitert; Farbe kommt zeilenweise
# (gelb -> orange -> rot) aus dem Programm.
F57 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10011", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00001", "00001", "00001", "00001", "10001", "10001", "01110"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    ".": ["00000", "00000", "00000", "00000", "00000", "00100", "00100"],
    ",": ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "?": ["01110", "10001", "00001", "00010", "00100", "00000", "00100"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "(": ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ")": ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "*": ["00000", "10101", "01110", "11111", "01110", "10101", "00000"],
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
    "=": ["00000", "00000", "11111", "00000", "11111", "00000", "00000"],
    "#": ["01010", "11111", "01010", "01010", "01010", "11111", "01010"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    '"': ["01010", "01010", "00000", "00000", "00000", "00000", "00000"],
    "%": ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    ";": ["00000", "00100", "00100", "00000", "00100", "00100", "01000"],
}


def mask8b(ch):
    """8x8 fett: 5x7-Raster, jede Spalte nach rechts verdoppelt (6 breit), Zeile 7 frei."""
    if ch == ">":
        return mask8(">")
    if ch == " " or ch.upper() not in F57:
        return [0] * 8
    out = []
    for r in F57[ch.upper()]:
        v = int(r, 2) << 2                       # Bits 6..2
        v = v | (v >> 1)                         # verbreitern -> Bits 6..1
        out.append(v & 0xFE)
    return out + [0]
