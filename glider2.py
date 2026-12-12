"""Gleiter (seit 0.62 R-Type-Silhouette, siehe glider()); frueher 'Lanze': schwerer Abfangjaeger mit gespaltenem Bug (Energie-Emitter zwischen den Zinken),
grossem Doppeltriebwerk hinten, langer flacher Kanzel. 48x48, Helden-Palette, Bug/Muendung bei (42, 21).
f 0/1 Geradeausflug (Flamme flackert), 2 Neigung nach oben, 3 Neigung nach unten."""
import numpy as np
from forge import Sheet
from forge import Mat
from enemies_air import H_RD, H_GD, H_GN, H_VS, H_FL, H_BK, H_WH, _fit, _clean

# Goldener Rumpf, Bernstein-Kanzel, Triebwerk in Geschuetzmetall (Heldenpalette:
# 1 Kontur, 2-6 Geschuetzmetall, 7-9 Orange, 10-11 Gold, 12 Waffenstahl, 13-14 Tuerkis, 15 Warmweiss)
H_ST = lambda: Mat([7, 10, 11, 11, 15], dith=0.2)       # Gold
H_STD = lambda: Mat([1, 7, 10, 11], dith=0.2)           # dunkles Gold
H_GL = lambda: Mat([7, 8, 9, 9, 15], dith=0.2)          # Bernsteinglas
GM = lambda: Mat([1, 2, 3, 4, 5], dith=0.2)             # Geschuetzmetall


class XSheet(Sheet):
    """Wie Sheet, aber alle x-Werte werden zum Bug hin gestaucht: Platz fuer die Triebwerksflammen hinten."""
    K, X0 = 0.97, 45.6           # seit 0.40 fast volle Laenge: die Flamme ist ein eigenes Objekt (podfx.thruster)

    def mx(s, x):
        return s.X0 - (s.X0 - x) * s.K

    def poly(s, pts):
        return super().poly([(s.mx(x), y) for x, y in pts])

    def ell(s, cx, cy, rx, ry):
        return super().ell(s.mx(cx), cy, rx * s.K, ry)

    def cap(s, ax, ay, bx, by, r, r2=None):
        return super().cap(s.mx(ax), ay, s.mx(bx), by, r, r2)

    def box(s, x0, y0, x1, y1, rad=0.0):
        return super().box(s.mx(x0), y0, s.mx(x1), y1, rad)

    def line(s, ax, ay, bx, by, r=0.3):
        return super().line(s.mx(ax), ay, s.mx(bx), by, r)


def glider(f=0):
    """0.62: neuer Gleiter im Geist der R-Type-Jaeger: lange Nadelnase, Kanzel vorn oben, gepfeilte
    Tragflaeche, hohes Leitwerk, grosser Triebwerksblock. Gold mit weissem Stahl, tuerkise Kanzel (wie das Visier
    des Helden), roter Zierstreifen. Muendung weiter bei (42, 21), Trefferpunkte wie bisher."""
    sh = XSheet(48, 48)
    cy = 21.0
    b = {2: -1, 3: 1}.get(f, 0)
    up = 1.0 - 0.35 * b
    dn = 1.0 + 0.35 * b
    WS = lambda: Mat([3, 4, 5, 6, 15], dith=0.2)          # weisser Stahl
    GLS = lambda: Mat([2, 13, 14, 14, 15], dith=0.2)      # tuerkises Glas
    # ---- Leitwerk (hinten oben, hinter dem Rumpf) ----
    sh.part(sh.poly([(5.0, cy - 4.6), (16.0, cy - 4.8), (7.4, cy - 4.8 - 8.6 * up), (3.6, cy - 4.6 - 8.6 * up)]), H_ST(), 1, 1.2, 1.4)
    sh.shade(sh.poly([(5.0, cy - 4.6), (9.0, cy - 4.7), (5.6, cy - 4.6 - 8.6 * up), (3.6, cy - 4.6 - 8.6 * up)]), -0.35)
    sh.flat(sh.poly([(3.6, cy - 4.6 - 8.6 * up), (7.4, cy - 4.8 - 8.6 * up), (7.0, cy - 3.6 - 8.6 * up), (3.8, cy - 3.4 - 8.6 * up)]), H_RD(), 0.7, 30)
    # ---- gepfeilte Tragflaeche (unter dem Rumpf, nach hinten gezogen) ----
    sh.part(sh.poly([(13.0, cy + 2.6), (30.0, cy + 2.6), (17.0, cy + 2.6 + 7.0 * dn), (9.6, cy + 2.6 + 7.4 * dn)]), H_STD(), 2, 1.2, 1.6)
    sh.part(sh.poly([(15.0, cy + 3.0), (27.0, cy + 3.0), (17.2, cy + 2.6 + 5.2 * dn), (12.4, cy + 2.6 + 5.6 * dn)]), WS(), 3, 0.8, 1.2)
    sh.flat(sh.poly([(9.6, cy + 2.6 + 7.4 * dn), (17.0, cy + 2.6 + 7.0 * dn), (16.4, cy + 1.6 + 7.0 * dn), (10.2, cy + 1.6 + 7.4 * dn)]), H_RD(), 0.7, 31)
    # ---- Triebwerksblock mit grosser Duese ----
    sh.part(sh.box(2.6, cy - 5.2, 15.0, cy + 4.6, 1.6), GM(), 5, 2.6, 2.2)
    sh.part(sh.box(4.4, cy - 4.8, 14.0, cy - 1.6, 0.8), H_STD(), 6, 1.2, 1.2)
    for x in (7.2, 10.4):
        sh.groove(sh.line(x, cy - 4.6, x, cy + 4.2, 0.3), 0.55)
    sh.part(sh.ell(2.4, cy - 0.2, 2.2, 4.0), H_GN(), 8, 1.2, 1.2)
    sh.flat(sh.ell(1.6, cy - 0.2, 1.1, 2.6), H_BK(), 0, 40)
    sh.flat(sh.ell(1.2, cy - 0.2, 0.7, 1.7), H_WH(), 1, 60)
    # ---- Rumpf: lang, flach, laeuft in die Nadelnase aus ----
    hull = [(12.0, cy - 4.4), (21.0, cy - 4.0), (30.0, cy - 2.9), (38.0, cy - 1.5), (38.0, cy + 1.9), (30.0, cy + 2.9),
            (21.0, cy + 3.5), (12.0, cy + 3.8)]
    sh.part(sh.poly(hull), H_ST(), 9, 3.0, 3.4)
    sh.shade(sh.poly([(12, cy + 1.6), (38, cy + 0.9), (38, cy + 2.0), (21, cy + 3.7), (12, cy + 4.0)]), -0.4)
    sh.flat(sh.poly([(13.0, cy + 0.2), (37.0, cy - 0.2), (37.0, cy + 0.6), (13.0, cy + 1.2)]), H_RD(), 0.65, 41)   # Zierstreifen
    for x in (19.0, 26.0):
        sh.groove(sh.line(x, cy - 3.9, x - 0.3, cy + 3.4, 0.35), 0.5)
    sh.flat(sh.box(17.0, cy + 1.8, 22.6, cy + 2.8), H_BK(), 0, 42)                  # Lufteinlass
    sh.flat(sh.box(17.0, cy + 1.6, 22.6, cy + 1.9), H_WH(), 0.6, 43)
    # ---- Nadelnase in weissem Stahl mit goldener Spitze ----
    sh.part(sh.poly([(36.0, cy - 1.8), (42.0, cy - 0.7), (46.8, cy + 0.2), (42.0, cy + 1.2), (36.0, cy + 2.1)]), WS(), 12, 1.4, 1.6)
    sh.part(sh.poly([(44.2, cy - 0.3), (47.0, cy + 0.2), (44.2, cy + 0.8)]), H_GD(), 14, 0.6, 0.8)
    sh.groove(sh.line(38.6, cy - 1.2, 38.6, cy + 1.6, 0.25), 0.5)
    # ---- Kanzel: Glasblase vorn oben ----
    sh.part(sh.poly([(24.0, cy - 3.6), (27.0, cy - 6.6 * up), (32.4, cy - 6.4 * up), (37.0, cy - 2.2), (30.0, cy - 2.9)]), GLS(), 15, 1.8, 2.2)
    sh.flat(sh.poly([(27.4, cy - 5.9 * up), (30.6, cy - 5.8 * up), (30.0, cy - 5.2 * up), (27.2, cy - 5.2 * up)]), H_WH(), 1, 73)
    sh.groove(sh.line(31.0, cy - 6.2 * up, 32.4, cy - 2.8, 0.25), 0.55)
    # ---- kleine Waffengondel unter der Nase ----
    sh.part(sh.cap(28.0, cy + 3.6, 36.4, cy + 3.6, 0.9), H_GN(), 17, 0.8, 0.8)
    # ---- Positionslichter ----
    sh.flat(sh.ell(5.4, cy - 4.6 - 8.0 * up, 0.6, 0.6), H_RD(), 1.0, 74)
    sh.flat(sh.ell(11.0, cy + 2.6 + 7.2 * dn, 0.6, 0.6), H_VS(), 1.0, 75)
    return _fit(_clean(sh.render(outline=1, outline_hi=2)), 48, 48)


if __name__ == "__main__":
    from PIL import Image
    import mock
    pal = np.array([(14, 10, 30)] + [tuple(c) for c in mock.HERO], np.uint8)
    S = np.zeros((48, 4 * 50), np.uint8)
    for f in range(4):
        S[:, f * 50:f * 50 + 48] = glider(f)
    Image.fromarray(pal[S]).resize((200 * 6, 48 * 6), Image.NEAREST).save("/tmp/glider.png")
