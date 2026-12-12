"""0.92: Kettenblitz-Grafik von soleil0815s Gemini-Bild (assets/gemini/kettenblitz.jpg).

Das Bild ist ein grosses Spritesheet (ein Gemini-"Pixel" sind ~9-13 Bildpunkte). Je Teil wird ein Kasten um die
Bildmitte ausgeschnitten, flaechig auf die Zielgroesse verkleinert und auf die Spielpalette (FGPAL) gelegt:
  BOLT  32x16, 4 Bilder   Blitzstueck (wird zur Kette aneinandergereiht)
  ZAPH  24x24, 4 Bilder   Einschlag am Gegner
  ZAPG  16x16, 2 Bilder   knisternde Kugel an der Waffe
  hud_icons()             Statusleisten-Symbol 8x14 leer / geladen (RGB 0..1 fuer hud_gem)
"""
import os
import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "gemini", "kettenblitz.jpg")
_img = None

# Bildbereiche im Gemini-Bild: (x0, x1, y0, y1) je Bild (aus den Leuchtpunkten ermittelt)
GUN_BOX = [(53, 128, 461, 531), (358, 480, 443, 549)]
ICON_BOX = [(41, 116, 615, 749), (198, 283, 612, 750)]


def _src():
    global _img
    if _img is None:
        _img = Image.open(SRC).convert("RGB")
    return _img


def _cut(box, w, h, scale):
    """Kasten w*scale x h*scale um die Mitte von box, flaechig auf w x h verkleinert -> RGB float 0..255"""
    x0, x1, y0, y1 = box
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    bw, bh = w * scale, h * scale
    L, T = int(cx - bw / 2), int(cy - bh / 2)
    a = np.asarray(_src()).astype(float)
    big = np.zeros((int(bh), int(bw), 3))
    m = 6                                               # nur der Kasten des Teils (keine Beschriftung daneben)
    for yy in range(max(T, y0 - m), min(T + int(bh), y1 + m + 1)):
        xs0, xs1 = max(L, x0 - m), min(L + int(bw), x1 + m + 1)
        if 0 <= yy < a.shape[0]:
            big[yy - T, xs0 - L:xs1 - L] = a[yy, xs0:xs1]
    im = Image.fromarray(big.clip(0, 255).astype(np.uint8))
    return np.asarray(im.resize((w, h), Image.BOX)).astype(float)


def _toidx(rgb, thr=46):
    """auf FGPAL legen (Wert = Index+1), dunkle Punkte durchsichtig"""
    import sprites2
    # nur Farben, die in jedem Level gleich bleiben (7/8 sind in Level 1 gruen umgefaerbt)
    allowed = np.array([1, 9, 10, 11, 12, 14, 15])
    pal = np.array(sprites2.FGPAL, float)[allowed - 1]
    lum = rgb.max(2)
    d = ((rgb[:, :, None, :] - pal[None, None]) ** 2).sum(3)
    idx = allowed[d.argmin(2)]
    idx[lum < thr] = 0
    return idx.astype(np.uint8)


def gun(f=0):
    return _toidx(_cut(GUN_BOX[f % 2], 16, 16, 8.0))


def hud_icons():
    """geladenes Symbol (RGB 0..1, 14 x 8) und seine Maske. Das leere Symbol von Gemini ist so dunkel, dass es
    verkleinert verschwindet - die Lade-Stufen entstehen deshalb aus der Form des geladenen Symbols."""
    rgb = _cut(ICON_BOX[1], 8, 14, 9.9)
    m = rgb.max(2) >= 60
    return rgb / 255.0, m


if __name__ == "__main__":
    import sprites2
    pal = np.vstack([[0, 0, 0], sprites2.FGPAL]).astype(np.uint8)
    rows = []
    for fn, n in ((bolt, 4), (hit, 4), (gun, 2)):
        ims = [pal[fn(i)] for i in range(n)]
        h = max(i.shape[0] for i in ims)
        row = np.zeros((h, sum(i.shape[1] + 4 for i in ims), 3), np.uint8)
        x = 0
        for i in ims:
            row[:i.shape[0], x:x + i.shape[1]] = i
            x += i.shape[1] + 4
        rows.append(row)
    rgb, m = hud_icons()
    row = np.zeros((14, 12, 3), np.uint8)
    row[:, :8][m] = (rgb[m] * 255).astype(np.uint8)
    rows.append(row)
    W = max(r.shape[1] for r in rows)
    sheet = np.vstack([np.pad(r, ((0, 4), (0, W - r.shape[1]), (0, 0))) for r in rows])
    Image.fromarray(sheet).resize((sheet.shape[1] * 8, sheet.shape[0] * 8), Image.NEAREST).save("/tmp/gemini_arc.png")
