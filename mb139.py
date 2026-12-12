"""0.139: Zwischenbosse der letzten Abschnitte aus soleil0815s Gemini-Blaettern (soleil0815: "keine Zwischenbosse, in dem
Level ist nichts los").

  7-1 COOLANT WARDEN (g139_kuehlwaechter.jpg): schwerer Waechter mit Kuehlmitteltanks - 4 Laufbilder, Zielen, Spruehen
      (der Spruehkegel ist Teil des Bildes, 80 breit). 48 x 48, Blick rechts; links = gespiegelt.
  7-2 CORE SENTINEL (g139_kernwaechter.jpg): schwebende Panzerkugel - 3 Schwebebilder (Duesen flackern), Aufklappen,
      offener Kern. 48 x 40, oben buendig.

Die Bilder liegen im Deko-Bereich des Musikpuffers A (in 7-1/7-2 gibt es dort keine Deko) - gen.py legt sie hinein
und schreibt die Versaetze (MB_...) in consts.i. Farben: Gegnerpalette, 7/8 leuchten (7-1 gruen, 7-2 rot).
"""
import numpy as np
from PIL import Image
from scipy import ndimage
import pixconv
import gemsprites as G
from enem131 import _mask

WARD = "g139_kuehlwaechter.jpg"
WALK = [(29, 140, 195, 375), (218, 140, 370, 375), (397, 140, 537, 375), (572, 140, 705, 375)]
AIM = (756, 432, 947, 697)
SPRAY = (979, 140, 1339, 375)
SENT = "g139_kernwaechter.jpg"
HOVER = [(47, 110, 179, 278), (247, 110, 380, 278), (450, 110, 582, 278)]
OPEN = (836, 110, 963, 244)
CORE = (1022, 110, 1165, 244)
GLOWA = (1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 15, 7, 8)


def _cut(f, box, s, allowed, gain=1.05, pink_off=False):
    a = G.load(f)
    x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1].copy()
    m = _mask(c, pink_off)
    ys, xs = np.nonzero(m)
    c = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
    c = c[idx[0], idx[1]]
    h0, w0 = m.shape
    w2, h2 = max(1, round(w0 * s)), max(1, round(h0 * s))
    rgb = pixconv.resize(Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)), (w2, h2)).astype(float)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w2, h2), Image.BOX)) > 110
    return rgb, al


def _idx(rgb, al, pal, allowed, gain=1.05, outline=True):
    ix = G.to_idx(np.clip(rgb * gain, 0, 255), allowed, pal).astype(np.uint8); ix[~al] = 0
    if outline:
        edge = al & ~ndimage.binary_erosion(al, np.ones((3, 3)), border_value=0)
        ix[edge] = 1
    return ix


def _place(ix, W, H, x=0, bottom=True):
    t = np.zeros((H, W), np.uint8)
    h, w = ix.shape
    w = min(w, W - x); h = min(h, H)
    oy = H - h if bottom else 0
    t[oy:oy + h, x:x + w] = ix[-h:, :w] if bottom else ix[:h, :w]
    return t


def warden(pal):
    """-> (Koerperbilder rechts [4 Laufen, Zielen] 48 x 48, Spruehbild rechts 80 x 48)"""
    s = 47.0 / (WALK[0][3] - WALK[0][1])
    body = []
    for i, b in enumerate(WALK + [AIM]):
        rgb, al = _cut(WARD, b, min(s, 47.0 / (b[3] - b[1])), GLOWA)
        x = 3
        if i < len(WALK):
            # 0.141 (soleil0815: "der Zwischenboss humpelt"): die Bilder waren links buendig - der Oberkoerper
            # wanderte je Bild um bis zu 2 Pixel und sprang beim Wiederholen zurueck. Jetzt steht die Mitte von
            # Kopf und Rumpf in jedem Laufbild an derselben Stelle (Spalte 17).
            ys, xs = np.nonzero(al[:al.shape[0] // 2])
            x = max(0, int(round(17 - xs.mean())))
        body.append(_place(_idx(rgb, al, pal, GLOWA), 48, 48, x))
    rgb, al = _cut(WARD, SPRAY, s, GLOWA)
    ix = _idx(rgb, al, pal, GLOWA)
    spray = _place(ix, 80, 48, 3)
    return body, spray


def sentinel(pal):
    """-> Bilder 48 x 40 (oben buendig, mittig): 0-2 schweben, 3 klappt auf, 4 Kern offen (Blick rechts)"""
    s = 39.0 / (HOVER[0][3] - HOVER[0][1])
    out = []
    for b in HOVER + [OPEN, CORE]:
        rgb, al = _cut(SENT, b, s, GLOWA)
        ix = _idx(rgb, al, pal, GLOWA, 1.1)
        out.append(_place(ix, 48, 40, (48 - ix.shape[1]) // 2, bottom=False))
    return out


def blob(pal, bob_bytes, nb):
    """Bytes fuer den Deko-Bereich und Konstanten. nb 11 = 7-1 (Waechter), 12 = 7-2 (Kugel)."""
    data = bytearray(); cst = {}

    def put(tag, lst, w, h):
        cst[f"MB_{tag}"] = len(data)
        for ix in lst:
            d, mm, ww = bob_bytes(ix, ix > 0, w, h)
            data.extend(d); data.extend(mm)
        cst[f"MB_{tag}_STEP"] = len(d) + len(mm); cst[f"MB_{tag}_MOFS"] = len(d)
        cst[f"MB_{tag}_WW"] = ww; cst[f"MB_{tag}_H"] = h
    if nb == 11:
        body, spray = warden(pal)
        put("WB", body + [f[:, ::-1].copy() for f in body], 48, 48)      # 0-4 rechts, 5-9 links
        put("WS", [spray, spray[:, ::-1].copy()], 80, 48)                 # 0 rechts, 1 links
    elif nb == 12:
        fr = sentinel(pal)
        put("SN", fr + [f[:, ::-1].copy() for f in fr[3:]], 48, 40)      # 0-4 rechts, 5/6 links (auf / Kern)
    while len(data) % 8:
        data += b"\0"
    return bytes(data), cst


def preview(path="/tmp/mb139.png", theme="reactor"):
    import gemreactor
    gemreactor.THEME = theme
    pal = gemreactor._lpal()
    body, spray = warden(pal)
    sn = sentinel(pal)
    P = np.vstack([[255, 0, 255], pal]).astype(np.uint8)
    row1 = np.hstack([np.pad(f, 2) for f in body] + [np.pad(spray, 2)])
    row2 = np.hstack([np.pad(f, 2) for f in sn])
    W = max(row1.shape[1], row2.shape[1])
    im = np.zeros((row1.shape[0] + row2.shape[0], W), np.uint8)
    im[:row1.shape[0], :row1.shape[1]] = row1; im[row1.shape[0]:, :row2.shape[1]] = row2
    Image.fromarray(P[im]).resize((W * 4, im.shape[0] * 4), Image.NEAREST).save(path)


if __name__ == "__main__":
    preview()
    preview("/tmp/mb139c.png", "core")
