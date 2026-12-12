"""0.123 (soleil0815: "Schrift beim Levelwechsel schlecht lesbar - eine Schrift, auch im HELFI.SPACE-Vorspann"):
klare fette Schrift fuer Levelwechsel und Vorspann. Poppins Bold (SIL Open Font License, gfxsrc/Poppins-Bold.ttf),
achtfach gross gezeichnet und auf Pixel gemittelt - harte, gleichmaessige Kanten statt verkleinertem Bild."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TTF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gfxsrc", "Poppins-Bold.ttf")
_F = {}


def _font(h, S):
    if (h, S) not in _F:
        for size in range(8, 600):
            f = ImageFont.truetype(TTF, size)
            b = f.getbbox("H")
            if b[3] - b[1] >= h * S:
                break
        _F[(h, S)] = f
    return _F[(h, S)]


def render(text, h, gap=0.08, space=0.45):
    """Textzeile, Grossbuchstaben genau h Pixel hoch. Gibt (None, Maske) wie gemfont.render."""
    S = 8
    f = _font(h, S)
    top = f.getbbox("H")[1]
    text = text.upper()
    boxes = [None if c == " " else f.getbbox(c) for c in text]
    sp, tr = int(h * S * space), int(h * S * gap)
    W = sum(sp if b is None else b[2] - b[0] + tr for b in boxes) + S
    im = Image.new("L", (W, h * S), 0)
    d = ImageDraw.Draw(im)
    x = 0
    for c, b in zip(text, boxes):
        if b is None:
            x += sp
            continue
        d.text((x - b[0], -top), c, font=f, fill=255)
        x += b[2] - b[0] + tr
    x -= tr
    x = (x + S - 1) // S * S
    a = np.asarray(im, float)[:, :x] / 255
    return None, a.reshape(h, S, -1, S).mean((1, 3)) > 0.45
