"""Begleit-Pod 'Aegis-Kern': gepanzerte Kugelschale mit zwei Greifzinken nach vorn,
dazwischen ein leuchtender Energiekern; ein Ring dreht sich (4 Bilder). 32x24, Vordergrund-Palette.
Mitte bei (14, 12); die Zinken zeigen nach rechts."""
import math
import numpy as np
from forge import Sheet
from enemies_air import ST, STD, CU, RD, CG, BLK, WHT, _fit, _clean


def pod(f=0):
    sh = Sheet(32, 24)
    cx, cy = 13.0, 12.0
    # Greifzinken (hinter der Schale)
    for s in (-1, 1):
        sh.part(sh.poly([(cx + 4, cy + s * 4.6), (cx + 13.5, cy + s * 6.8), (cx + 17.6, cy + s * 4.2),
                         (cx + 14.0, cy + s * 3.0), (cx + 6, cy + s * 2.0)]), STD(), 1 + (s > 0), 1.2, 1.4)
        sh.part(sh.poly([(cx + 15.4, cy + s * 5.6), (cx + 18.4, cy + s * 4.0), (cx + 15.6, cy + s * 3.2)]), CU(), 3 + (s > 0), 0.8, 0.8)
    # Energiekern zwischen den Zinken
    sh.flat(sh.ell(cx + 9.0, cy, 4.2, 2.6), CG(), 0.55, 40)
    sh.flat(sh.ell(cx + 9.6, cy, 2.4, 1.5), CG(), 0.95, 41)
    sh.flat(sh.ell(cx + 10.2, cy - 0.3, 1.0, 0.6), WHT(), 1.0, 42)
    # Kugelschale
    sh.part(sh.ell(cx, cy, 9.6, 9.6), ST(), 5, 3.4, 3.2)
    sh.shade(sh.ell(cx + 2.4, cy + 3.0, 8.6, 7.4), -0.35)
    # Schalenfugen und Panzerringe
    sh.groove(sh.line(cx - 9.2, cy, cx - 3.2, cy, 0.3), 0.55)
    sh.groove(sh.line(cx, cy - 9.2, cx, cy - 4.0, 0.3), 0.5)
    sh.groove(sh.line(cx, cy + 4.0, cx, cy + 9.2, 0.3), 0.5)
    # drehender Ring: vier Segmente, Winkel je Bild
    for k in range(4):
        a = (k * 90 + f * 22.5) * math.pi / 180
        x, y = cx + 7.6 * math.cos(a), cy + 7.6 * math.sin(a)
        sh.part(sh.ell(x, y, 1.6, 1.6), RD() if k % 2 else CU(), 10 + k, 0.9, 0.9)
    # Auge: dunkle Linse mit cyan Glimmen
    sh.part(sh.ell(cx + 1.4, cy, 3.8, 3.8), STD(), 20, 1.0, 1.2)
    sh.flat(sh.ell(cx + 2.0, cy, 2.3, 2.3), BLK(), 1, 43)
    sh.flat(sh.ell(cx + 2.4, cy - 0.2, 1.4 + 0.25 * (f % 2), 1.4 + 0.25 * (f % 2)), CG(), 0.9, 44)
    sh.flat(sh.ell(cx + 2.8, cy - 0.7, 0.5, 0.5), WHT(), 1, 45)
    return _fit(_clean(sh.render(outline=1, outline_hi=9)), 32, 24)


if __name__ == "__main__":
    from PIL import Image
    import mock
    pal = np.array([(20, 16, 40)] + [tuple(c) for c in mock.FG], np.uint8)
    S = np.zeros((24, 4 * 34), np.uint8)
    for f in range(4):
        S[:, f * 34:f * 34 + 32] = pod(f)
    Image.fromarray(pal[S]).resize((136 * 8, 24 * 8), Image.NEAREST).save("/tmp/pod.png")
