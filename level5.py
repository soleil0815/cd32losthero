"""Stage 5 'Shattered Belt' - Fluglevel im Asteroidenguertel um VESPERA (seit 0.59).

Erstes hohes Level: Karte 448 x 56 Kacheln (28 x 3,8 Bildschirme). Das Bild scrollt von selbst nach rechts,
folgt dem Gleiter aber auch nach oben und unten (flyfree). Dadurch gibt es mehrere Flugbahnen
uebereinander, Abzweige und versteckte Taschen.

Abschnitte:
    0..29    Aufbruch: freier Raum, erste Brocken
   30..99    Der Guertel: grosse Asteroiden, drei lose Bahnen uebereinander
  100..159   Bergbaustation: zwei Stahltuerme mit Durchlaessen oben/unten bzw. in der Mitte, Geschuetze
  160..214   Kristallasteroid: Tunnel quer durch einen riesigen Kristallbrocken, aussen herum geht es auch,
             hinter einer Kristallwand liegt eine Tasche mit Extraleben
  215..244   Atempause: Kristallspur, treibende Brocken
  245..329   Truemmersturm: dichtes Feld kleiner Brocken, treibende Felsen greifen an
  330..399   Der Schlund: eine S-foermige Schlucht zwingt den Gleiter von oben nach unten und zurueck
  400..447   Anflug und Arena des Bosses

Objekte: start, swarm, dart, drone, turret, rock, crystal, heart, oneup, weapon, sat, boss
"""
import numpy as np
from tiles2 import *

TW, TH = 448, 56
SOL = (ROCK, METAL, CAVE, BREAK)
BAD = []


def build():
    m = np.zeros((TH, TW), np.uint8)
    obj = []
    yy, xx = np.mgrid[0:TH, 0:TW]

    def o(kind, tx, ty):
        obj.append((kind, tx, ty))

    def blob(cx, cy, rx, ry, mat=ROCK, seed=0, rough=0.18):
        """unregelmaessiger Asteroid (Ellipse mit gezacktem Rand)"""
        r_ = np.random.default_rng(seed)
        ph = r_.uniform(0, 6.28, 3)
        ang = np.arctan2((yy - cy) / max(ry, 0.5), (xx - cx) / max(rx, 0.5))
        k = 1 + rough * (np.sin(3 * ang + ph[0]) * 0.6 + np.sin(5 * ang + ph[1]) * 0.3 + np.sin(8 * ang + ph[2]) * 0.2)
        d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        msk = d <= k * k
        m[msk & (m == EMPTY)] = mat
        return msk

    def crust(x0, x1, top, bot, seed):
        """Rand des Guertels oben und unten (rahmt das Spielfeld)"""
        r_ = np.random.default_rng(seed)
        p = r_.uniform(0, 6.28, 4)
        for x in range(x0, x1):
            t = int(round(top + 1.2 * np.sin(x * 0.21 + p[0]) + 0.8 * np.sin(x * 0.07 + p[1])))
            b = int(round(bot + 1.2 * np.sin(x * 0.19 + p[2]) + 0.8 * np.sin(x * 0.05 + p[3])))
            m[:max(t, 0), x] = ROCK
            m[min(b, TH):, x] = ROCK

    def swarm(x, row, n=4):
        for i in range(n):
            o("swarm", x + i * 2, row)

    def snake(x, row, n, g):                 # 0.121: Formationen mit Namen - ganz abgeschossen = Extra
        for i in range(n):
            o(f"wave@{g}", x + i * 3, row)

    def vee(x, row, g, n=5):
        o(f"dart@{g}", x, row)
        for i in range(1, (n + 1) // 2):
            o(f"dart@{g}", x + 2 * i, row - 2 * i)
            o(f"dart@{g}", x + 2 * i, row + 2 * i)

    def line(x, row, n, g):
        for i in range(n):
            o(f"swarm@{g}", x + i * 2, row)

    def column(x, row, n, g):
        for i in range(n):
            o(f"dart@{g}", x, row + i * 2)

    def trail(x, row, n=4, step=2, dy=0):
        for i in range(n):
            o("crystal", x + i * step, row + int(round(i * dy)))

    # ---------------- Rahmen: Guertelkruste oben/unten ----------------
    crust(0, TW, 2, 53, 5)

    # ---- 0..29: Aufbruch ----
    blob(14, 10, 3, 2, seed=1); blob(22, 44, 4, 3, seed=2); blob(27, 30, 1.6, 1.4, seed=3)
    trail(7, 27, 4); trail(20, 24, 4, 3)

    # ---- 30..99: Der Guertel - drei Bahnen (oben ~9..16, Mitte ~22..32, unten ~38..48) ----
    # 0.121 (soleil0815: freie Flaechen fuer Formationen, weniger Hindernisse): weniger, groessere Brocken am Rand
    big = [(55, 8, 4, 3, 13), (70, 45, 6, 3.4, 15), (88, 33, 7, 3.2, 17), (94, 10, 3.5, 3, 18), (50, 49, 3.5, 2.2, 20)]
    for (cx, cy, rx, ry, sd) in big:
        blob(cx, cy, rx, ry, seed=sd)
    snake(40, 26, 6, "w1")
    vee(62, 26, "v1")
    line(74, 18, 4, "s1"); line(72, 37, 4, "s2")
    trail(33, 25, 3); trail(63, 12, 3); trail(79, 41, 3, 2, -0.5)

    # ---- 100..159: Bergbaustation ----
    # Turm A (x 106..111): Durchlaesse oben (Zeilen 8..14) und unten (40..46)
    m[3:53, 106:112] = METAL
    m[8:15, 106:112] = EMPTY
    m[40:47, 106:112] = EMPTY
    # Traeger und Ausleger
    for r in (20, 33):
        m[r, 96:106] = PLAT; m[r, 112:124] = PLAT
    m[26:28, 112:118] = METAL                       # Ausleger mit Geschuetz
    # Turm B (x 138..143): Durchlass in der Mitte (24..31)
    m[3:53, 138:144] = METAL
    m[24:32, 138:144] = EMPTY
    for r in (12, 44):
        m[r, 126:138] = PLAT; m[r, 144:156] = PLAT
    m[17:19, 132:138] = METAL; m[37:39, 132:138] = METAL
    # Erzbrocken zwischen den Tuermen
    blob(124, 29, 3, 2.4, seed=31); blob(130, 6, 2.5, 1.6, seed=32); blob(129, 50, 3, 1.6, seed=33)
    for (x, r) in [(104, 8), (104, 46), (114, 29), (136, 23), (136, 32), (146, 23)]:
        o("turret", x, r)
    line(116, 10, 3, "s3"); line(116, 42, 3, "s4"); column(131, 22, 3, "c1")
    trail(107, 11, 3, 2); trail(107, 43, 3, 2); trail(139, 27, 3, 2); o("heart", 132, 27)

    # ---- 160..214: Kristallasteroid mit Tunneln ----
    blob(187, 28, 28, 19.5, mat=CAVE, seed=41, rough=0.06)      # Zeilen ~9..47, oben und unten bleibt ein schmaler Aussenweg

    def tube(x0, x1, top0, top1, h):
        """Roehre von x0 bis x1, Oberkante wandert linear von top0 nach top1, Hoehe h Zeilen"""
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, x1 - x0)
            top = int(round(top0 + (top1 - top0) * t))
            m[top:top + h, x] = EMPTY
    # Eingang (Mitte) -> obere Roehre (Zeilen 19..23) und untere Roehre (33..37) -> Ausgang (Mitte)
    tube(155, 168, 26, 26, 5)
    tube(168, 175, 26, 19, 5); tube(168, 175, 26, 33, 5)
    tube(175, 199, 19, 19, 5); tube(175, 199, 33, 33, 5)
    tube(199, 206, 19, 26, 5); tube(199, 206, 33, 26, 5)
    tube(206, 218, 26, 26, 5)
    # Geheimgang (Zeilen 11..16, 0.164) ueber der oberen Roehre: Rampe hoch bei x 171..180,
    # am Ende (x 196..205) wieder hinunter in die Roehre - keine Sackgasse
    # 0.164 (soleil0815: "das Extraleben in der Zwischenschicht - der Spalt ist so eng, dass ich rein und raus meistens
    # kleben bleibe und das Leben gleich wieder verliere"): Gang eine Zeile hoeher (11..16) und die Rampen doppelt
    # so lang (vorher 7 Zeilen auf 4 Spalten - eine Treppe, an der der Gleiter haengen blieb)
    tube(171, 180, 19, 11, 6)
    tube(180, 196, 11, 11, 6)
    tube(196, 205, 11, 19, 6)
    o("oneup", 190, 15); o("crystal", 186, 15); o("crystal", 194, 15)
    trail(160, 29, 3, 3); trail(181, 22, 5, 4); trail(181, 36, 5, 4)
    line(164, 6, 3, "s5"); line(164, 48, 3, "s6")

    # ---- 215..244: Atempause ----
    for (cx, cy, sd) in [(222, 12, 51), (230, 44, 52), (238, 20, 53), (226, 34, 54)]:
        blob(cx, cy, 2, 1.5, seed=sd)
    trail(217, 28, 8, 3, -0.6)
    vee(224, 26, "v2")
    o("rock", 236, 10); o("rock", 242, 40)

    # ---- 245..329: Truemmersturm ----
    rng = np.random.default_rng(61)
    placed = []
    for _ in range(70):                       # 0.121: halb so dicht - Platz fuer die Wellen
        x = int(rng.integers(247, 328)); y = int(rng.integers(5, 51))
        if any(abs(x - a) < 6 and abs(y - b) < 6 for a, b in placed):
            continue
        placed.append((x, y))
        blob(x, y, rng.uniform(0.9, 2.2), rng.uniform(0.7, 1.6), seed=int(x * 7 + y))
    for x in range(250, 328, 7):
        o("rock", x, 8 + (x * 13) % 40)
    trail(262, 30, 3); trail(290, 40, 3); o("heart", 310, 22)

    # ---- 330..399: Der Schlund (S-Kurve: oben -> unten -> oben) ----
    def ctr(x):
        t = (x - 330) / 70.0
        return 27 + 17 * np.sin(t * 2 * np.pi - 1.5) * min(1, (x - 330) / 10, (400 - x) / 10)
    for x in range(330, 400):
        c = ctr(x)
        top, bot = int(round(c - 4.5)), int(round(c + 4.5))
        m[:max(top, 0), x] = ROCK
        m[min(bot, TH):, x] = ROCK
    for x in range(334, 398, 6):
        o("crystal", x, int(round(ctr(x))))

    # ---- 400..447: Anflug und Arena ----
    for (cx, cy, sd) in [(404, 12, 71), (408, 44, 72), (414, 20, 73), (418, 36, 74)]:
        blob(cx, cy, 1.8, 1.3, seed=sd)
    vee(404, 28, "v3"); o("heart", 416, 28)
    m[:, 446:] = ROCK

    # ---- Deko an den Raendern ----
    def hsh(x, y, k):
        return (x * 73856093 ^ y * 19349663 ^ k * 83492791) & 0xffff
    for y in range(1, TH - 1):
        for x in range(1, TW - 1):
            if m[y, x] != EMPTY:
                continue
            if m[y + 1, x] == CAVE and hsh(x, y, 2) % 100 < 22:
                m[y, x] = CRYS
    snake(231, 8, 5, "w2"); snake(281, 28, 5, "w3"); snake(420, 26, 5, "w4")
    # Formationen nur in freiem Raum (jedes Mitglied mit 2 Kacheln Abstand zum Fels)
    for (k_, x_, y_) in obj:
        if "@" in k_:
            if not all(m[yy, xx] not in SOL for yy in range(y_ - 3, y_ + 2) for xx in range(x_ - 1, x_ + 3)):
                BAD.append((k_, x_, y_))
    assert not BAD, BAD
    # 0.132 (soleil0815: "Ore Belt ist leer - mehr Extras, mehr Satelliten, beim Boss eine Chance"): Erzfrachter mit
    # Kapsel regelmaessig durchs ganze Level (jeder bringt zuerst, was fehlt: Pod, zwei Satelliten, dann der Reihe nach),
    # dazu weitere Formationen; jeder Frachter nur in freiem Raum (die naechste freie Zeile in der Naehe)
    def freeat(x_, y_):
        return all(0 <= yy < TH and m[yy, xx] not in SOL for yy in range(y_ - 3, y_ + 3) for xx in range(x_ - 1, x_ + 3))
    def carrier(x_, y_):
        for dy_ in sorted(range(-22, 23), key=abs):
            if freeat(x_, y_ + dy_):
                o("drone", x_, y_ + dy_)
                return
        raise AssertionError(f"kein Platz fuer Frachter bei {x_}")
    for (x_, y_) in [(34, 20), (84, 24), (100, 27), (150, 28), (224, 27), (246, 26), (300, 26), (338, 18), (372, 25), (426, 22)]:
        carrier(x_, y_)
    for (k_, f_) in [("w5", lambda: snake(122, 27, 4, "w5")), ("v4", lambda: vee(240, 28, "v4")),
                     ("s7", lambda: line(296, 14, 4, "s7")), ("v5", lambda: vee(352, 26, "v5")),
                     # 0.141 (soleil0815: "im naechsten Fluglevel viel zu wenig Gegner - da ist gar nichts los"): mehr
                     # Formationen, aber nur im freien Raum (nie in Engstellen oder im Parcours)
                     ("w6", lambda: snake(146, 42, 5, "w6")), ("s8", lambda: line(146, 14, 4, "s8")),
                     ("v6", lambda: vee(226, 20, "v6", 3)), ("w7", lambda: snake(248, 44, 5, "w7")),
                     ("s9", lambda: line(272, 43, 4, "s9")), ("s10", lambda: line(278, 15, 4, "s10")),
                     ("w8", lambda: snake(410, 13, 4, "w8"))]:
        n0 = len(obj); f_()
        if not all(freeat(x_, y_) for (kk, x_, y_) in obj[n0:]):
            del obj[n0:]                  # Formation nur, wo sie ganz frei fliegt
    o("start", 3, 27)
    o("drone", 412, 21)                   # 0.127 (soleil0815): Erzfrachter mit Kapsel kurz vor dem Erzfresser
    o("boss", 438, 28)
    return m, obj


def check(m, gap=4, vstep=1):
    """Kommt der Gleiter durch? Jede Spalte braucht eine Luecke von mindestens 'gap' Kacheln,
    die an eine erreichbare Luecke der Vorspalte anschliesst (Gleiter wechselt hoechstens vstep Zeilen je Spalte).
    Rueckgabe: Liste der Spalten, an denen es nicht weitergeht."""
    free = lambda v: v not in SOL
    TH_, TW_ = m.shape
    reach = set(range(23, 31))                    # Startbereich
    bad = []
    for x in range(1, TW_ - 2):
        col = [free(m[y, x]) for y in range(TH_)]
        ok = set()
        for y in range(TH_ - gap + 1):
            if all(col[y + k] for k in range(gap)):
                ok |= set(range(y, y + gap))
        # erreichbar: Zeile ist frei-mit-Luecke und liegt hoechstens vstep neben einer erreichbaren Zeile der Vorspalte
        nxt = {y for y in ok if any((y + d) in reach for d in range(-vstep, vstep + 1))}
        # innerhalb einer zusammenhaengenden Luecke kann der Gleiter frei hoch und runter
        grown = set(nxt)
        changed = True
        while changed:
            changed = False
            for y in list(grown):
                for d in (-1, 1):
                    if (y + d) in ok and (y + d) not in grown:
                        grown.add(y + d); changed = True
        if not grown:
            bad.append(x)
            grown = ok
        reach = grown
    return bad


if __name__ == "__main__":
    m, obj = build()
    print(len(obj), "Objekte, Sackgassen/enge Stellen:", check(m))
