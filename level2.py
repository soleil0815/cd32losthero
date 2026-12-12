"""Stage 2 'Sky Raid' - Fluglevel (seitlich, automatisches Scrollen).

Sichtbar sind die Zeilen 12..25 (Kamera fest auf y=184). Alles ausserhalb ist Fels/Leere.
Objekte: start, swarm, dart, drone, turret, crystal, heart, boss; "art@name" = Formation (0.121)
"""
import numpy as np
from tiles2 import *

TW, TH = 480, 64
TOP, BOT = 12, 25          # sichtbare Zeilen


def build():
    m = np.zeros((TH, TW), np.uint8)
    obj = []
    rng = np.random.default_rng(7)

    def o(kind, tx, ty):
        obj.append((kind, tx, ty))

    def band(x0, x1, cfun, ffun, mat):
        for x in range(x0, x1 + 1):
            c, f = int(round(cfun(x))), int(round(ffun(x)))
            m[:c, x] = mat
            m[f:, x] = mat

    def swarm(x, row, n=4):
        for i in range(n):
            o("swarm", x + i * 2, row)

    def trail(x, row, n=4, step=2, dy=0):
        for i in range(n):
            o("crystal", x + i * step, row + i * dy)

    # 0.121 (soleil0815: "zu viele Zwischenwaende, zu durcheinander - wie R-Type: freie Flaechen, dann kommen
    # Gegnerwellen in schoenen Formationen, wer eine Welle ganz abschiesst, bekommt das Extra; dann mal ein
    # groesserer Gegner"): Rhythmus Ruhe - Formationen - Hindernis-Abschnitt - Formationen - Waechter ...
    # Formationen tragen einen Namen ("dart@v1"): nur wer alle abschiesst, bekommt die Kapsel. Extras liegen
    # nicht mehr frei herum - sie kommen aus Formationen, Kapseltraegern und Waechtern (Kristalle bleiben).
    def snake(x, row, n, g):                 # Schlangenwelle: alle auf derselben Kurve hintereinander
        for i in range(n):
            o(f"wave@{g}", x + i * 3, row)

    def vee(x, row, g, n=5):                 # Pfeil-Keil: Spitze vorn, Fluegel versetzt dahinter
        o(f"dart@{g}", x, row)
        for i in range(1, (n + 1) // 2):
            o(f"dart@{g}", x + 2 * i, row - 2 * i)
            o(f"dart@{g}", x + 2 * i, row + 2 * i)

    def line(x, row, n, g):                  # Schwarm in einer Reihe
        for i in range(n):
            o(f"swarm@{g}", x + i * 2, row)

    def column(x, row, n, g):                # Pfeile uebereinander - eine Wand, die man aufschiessen muss
        for i in range(n):
            o(f"dart@{g}", x, row + i * 2)

    # ---- 0..45: freier Himmel - ruhiger Start, nur Kristalle ----
    trail(14, 18, 5, 3); trail(30, 16, 4, 3, 1)
    # 0.129 (soleil0815: "an den Formationen arbeiten, fordernder - das ist so ein Durchgefliege, belanglos"; "wie
    # R-Type, nichts dazuerfinden"): wie dort gleich vom Start weg kleine Gruppen, spaeter Zangen (oben und unten
    # zugleich) und Saeulen, die man aufschiessen muss; die zusaetzlichen Gruppen ohne Kapsel (Druck, kein Geschenk)
    for i in range(4):
        o("swarm", 24 + i * 2, 15)
    for i in range(5):
        o("wave", 38 + i * 3, 21)

    # ---- 46..95: erste Wellen ueber der brennenden Stadt ----
    snake(48, 17, 6, "w1")
    vee(68, 19, "v1")
    line(80, 15, 4, "s1"); line(84, 22, 4, "s2")
    o("drone", 92, 18)                       # Kapseltraeger
    trail(58, 21, 4, 2); trail(74, 15, 3, 2)

    # ---- 96..159: DAS SCHLACHTSCHIFF - Bug, Hangar quer durchs Schiff, Heck ----
    m[24:, 96:160] = ROCK                                   # Raffineriegelaende
    for x in range(104, 112):                               # Bug: Keil wird nach hinten tiefer
        m[:13 + (x - 104) // 2, x] = METAL
    m[:16, 112:124] = METAL                                 # Vorschiff
    m[16, 112:124] = PIPE
    for x in (114, 118, 122):                               # Ausleger mit Lampen am Kiel
        m[16:18, x] = METAL; m[18, x] = LAMP
    m[:, 124:146] = METAL
    m[16:23, 124:127] = EMPTY
    m[17:22, 127:143] = EMPTY
    m[16:23, 143:146] = EMPTY
    for x in range(128, 143, 3):
        m[17, x] = LAMP
    m[21, 131] = SIGN_R; m[21, 139] = SIGN_R
    m[:16, 146:160] = METAL                                 # Achterschiff
    m[16:18, 154:160] = METAL                               # Triebwerksgondel
    for x in range(146, 154):
        if m[16, x] == EMPTY:
            m[16, x] = PIPE
    for x in (100, 150, 156):                               # Fackeln auf Schornsteinen der Raffinerie
        m[22:24, x] = PILLAR; o("fire", x, 22)
    for x in (108, 118, 152):
        o("turret", x, 23)
    o("turret", 135, 21)                                    # im Hangar
    vee(97, 19, "v2", 3)
    trail(128, 19, 5, 3)

    # ---- 160..240: offener Himmel - Wellen, dann der Bio-Kreuzer (Waechter bei 228) ----
    snake(164, 21, 6, "w2")
    column(184, 15, 5, "c1")
    line(194, 18, 5, "s3")
    trail(170, 15, 4, 2); trail(188, 22, 3, 2)
    o("heart", 216, 18)
    for i in range(2):                       # 0.129: Zange vor dem Bio-Kreuzer (0.141: 4 statt 6 - soleil0815: "unfair")
        o("dart", 204, 15 + i * 2); o("dart", 206, 20 + i * 2)

    # ---- 241..262: Biomech-Nest (kurz): Gewebe, Drohnen brechen aus den Waenden (0.122: Kristall-Eier weg - soleil0815: "braucht man nicht") ----
    cfn = lambda x: 14 + 1.0 * np.sin(x * 0.33) + 0.6 * np.sin(x * 0.12 + 2)
    ffn = lambda x: 23.8 + 0.9 * np.sin(x * 0.29 + 1) + 0.5 * np.sin(x * 0.15)
    band(241, 262, cfn, ffn, CAVE)
    trail(244, 18, 3); trail(252, 21, 3)

    # ---- 263..300: Wellen ----
    vee(270, 18, "v3")
    snake(280, 18, 6, "w3")
    o("drone", 296, 20)                      # Kapseltraeger
    for i in range(3):                       # 0.129: Zange (oben Schwarm, unten Pfeile) (0.141: je 3 statt 4)
        o("swarm", 288 + i * 2, 15); o("dart", 292 + i * 2, 22)

    # ---- 301..328: Raffinerie-Stollen (kurz): vier Rohrsaeulen, Geschuetze ----
    band(301, 328, lambda x: 14, lambda x: 24, METAL)
    m[:13, 301:329] = METAL
    for x in range(301, 329):
        if m[14, x] == EMPTY:
            m[14, x] = PIPE
    for i, x in enumerate(range(306, 328, 6)):
        if i % 2 == 0:
            m[:18, x:x + 2] = METAL                      # Saeule von oben, frei ab Zeile 18
        else:
            m[20:, x:x + 2] = METAL                      # Saeule von unten, frei bis Zeile 19
    for x in (304, 316, 324):
        o("turret", x, 23)
    trail(309, 19, 3, 1); trail(321, 18, 3, 1)

    # ---- 329..380: offener Himmel - Kanonenboot (Waechter bei 356), danach Wellen ----
    line(332, 16, 4, "s4"); line(332, 21, 4, "s5")
    snake(366, 19, 6, "w4")
    for i in range(3):                       # 0.129: Saeule hinter der Schlange
        o("dart", 377, 16 + i * 2)
    o("heart", 352, 18)

    # ---- 381..408: Wellenkorridor: die Schlucht windet sich (nur Kristalle - Ruhe vor der Festung) ----
    cfw = lambda x: 15 + 2.0 * np.sin(x * 0.14)
    band(381, 408, cfw, lambda x: cfw(x) + 8, ROCK)
    for x in range(384, 408, 5):
        o("crystal", x, int(round(cfw(x))) + 4)

    # ---- 409..440: Festungsmauer: zwei Sperrwaende mit Luecken, Geschuetze (0.122: keine zerschiessbaren Waende mehr) ----
    band(409, 440, lambda x: 14, lambda x: 24, METAL)
    m[:13, 409:441] = METAL
    for (x, g0, g1) in [(418, 15, 19), (432, 18, 22)]:
        m[14:24, x:x + 2] = METAL
        m[g0:g1 + 1, x:x + 2] = EMPTY
    for x in (414, 428, 436):
        o("turret", x, 23)
    trail(419, 17, 3, 1); trail(433, 20, 3, 1)

    # ---- 441..479: letzte Welle, dann der Leviathan ----
    vee(446, 18, "v4")
    for i in range(3):                       # 0.129: zwei Saeulen bis zum Leviathan (0.141: je 3 statt 4)
        o("dart", 456, 15 + i * 2); o("dart", 464, 17 + i * 2)
    m[:, 478:] = METAL

    # ---- Deko: Stalaktiten / Kristalle ----
    def hsh(x, y, k):
        return (x * 73856093 ^ y * 19349663 ^ k * 83492791) & 0xffff
    for y in range(TOP, BOT + 1):
        for x in range(1, TW - 1):
            if m[y, x] != EMPTY:
                continue
            if m[y - 1, x] in (ROCK, CAVE) and hsh(x, y, 3) % 100 < 35:
                m[y, x] = STAL
            elif m[y + 1, x] == CAVE and hsh(x, y, 2) % 100 < 30:
                m[y, x] = CRYS
            elif m[y + 1, x] == ROCK and hsh(x, y, 1) % 100 < 30:
                m[y, x] = GRASS
    # 0.115 (soleil0815, wie R-Type): Kapseltraeger regelmaessig durchs ganze Level - nach einem Absturz kommt bald
    # einer, der zurueckbringt, was fehlt (Pod, Satelliten, Waffe). Nur an freien Stellen (unten geprueft).
    # Kapseltraeger nur noch vereinzelt (oben schon zwei) - Extras kommen vor allem aus ganzen Formationen
    for (x_, y_) in [(176, 18), (360, 21), (456, 20)]:
        free_ = all(m[yy, xx] not in (ROCK, METAL, CAVE, BREAK) for yy in range(y_ - 2, y_ + 2) for xx in range(x_ - 1, x_ + 2))
        assert free_, f"Kapseltraeger bei {x_},{y_} steckt im Fels"
        o("drone", x_, y_)
    for (k_, x_, y_) in obj:                 # 0.121: Formationen nur in freiem Raum
        if "@" in k_:
            assert all(m[yy, xx] not in (ROCK, METAL, CAVE, BREAK) for yy in range(y_ - 3, y_ + 2)
                       for xx in range(x_ - 1, x_ + 3)), (k_, x_, y_)
    o("start", 3, 18)
    o("boss", 470, 24)
    return m, obj


def check(m):
    """jede Spalte braucht eine Luecke von mind. 4 Kacheln, die an die Nachbarspalte anschliesst"""
    free = lambda v: v not in (ROCK, METAL, CAVE, BREAK)      # Kristallwaende zaehlen als zu: es muss auch ohne gehen
    prev = set(range(TOP, BOT + 1))
    bad = []
    for x in range(TW - 2):
        rows = [y for y in range(TOP, BOT + 1) if free(m[y, x])]
        ok = set()
        for y in rows:
            if all((y + k) in rows for k in range(4)):
                ok |= {y + k for k in range(4)}
        cur = {y for y in ok if y in prev or (y - 1) in prev or (y + 1) in prev}
        runs = [y for y in cur if all((y + k) in cur for k in range(4))]
        if not runs:
            bad.append(x)
            cur = ok or set(rows)
        prev = cur
    return bad


if __name__ == "__main__":
    m, obj = build()
    print(len(obj), "Objekte, enge Stellen:", check(m))
