"""0.127 "Das Tal", Abschnitt 2 (6-2 VALLEY GATE) - neu, schwerer als 6-1 (soleil0815: "da fehlt ja ein dritter
Stein", "mehr suchen", "Gegenstaende, die man an anderer Stelle braucht", "keine Sackgassen").

  Vorhalle: Kapsel Dash, die leuchtende Membran (nur mit dem Dash).
  Plattenraum: drei Bloecke, drei Druckplatten. Platte A hebt die Steinsaeule (hinauf zum Sims mit dem zweiten
     Block). Der dritte Block steht hinter einer Scheinwand im Pfeiler neben dem Sims. Platten B und C zusammen lassen
     das Wasser im Becken ablaufen - darunter der Gang zur Pinkhoehle (pinker Runenstein, Geheimraum mit dem
     Wandbild und dem Extraleben); ein Gitter fuehrt zurueck in den Plattenraum. Ein Hebel stellt die Bloecke zurueck.
  Grosse Halle (Mitte): das Heiligtum mit Kiste und Ausgang, davor drei Sockel und die Tafel. Oben in der Decke
     ein Schacht zur Turmkammer (cyan Runenstein).
  Spiegelkammer (Osten): die Strahlquelle ist dunkel - erst mit dem cyan Stein leuchtet sie. Drei Spiegel (mit Feuer
     drehen) lenken den Strahl ins Schloss an der Decke. Dahinter Kettenblitz und der gruene Runenstein, ein Loch
     fuehrt hinunter in den Gang zurueck zur Halle.
  Loesung: Tal-Loesung.txt.
"""
import numpy as np
from tiles2 import *
from levelkit import Kit

W = 140
H = 40
PUZ = []
GATES = [("caps", 12, 24, 1), ("memb", 23, 21, 3), ("caps", 133, 26, 5)]
GL = [("col", 23, 21, 24), ("memb", 23, 21, 3)]
EVENTS = [("secret", 22, 26, 30, 32)]          # Geheimraum (Scheinfels) hinter der Scheinwand in Spalte 27
TABS = [(26, 24), (87, 34)]                    # Tafeln: Plattenraum (0.128: im Eingang - bei 44 hielt sie Block 1 auf), Sockel
CRATE = (79, 34)
EXIT = (76, 33)
HUB = (90, 34)


def build():
    K = Kit(ROCK)
    m = K.m
    o, trail = K.o, K.trail
    m[:, :] = ROCK
    c = lambda x0, y0, x1, y1: K.carve(x0, y0, x1, y1)
    PUZ.clear()
    # ---- Vorhalle: Spalten 0-21, Zeilen 14-23, Boden 24; Membran in Spalte 23 (Zeilen 21-23)
    c(0, 14, 21, 23)
    c(22, 21, 26, 23)
    # ---- Plattenraum: Spalten 27-58, Zeilen 8-23, Boden 24 (0.128 neu - soleil0815: "die Saeule versperrt den Weg",
    # "die Laterne haelt den Block auf", "ich komme nicht an den dritten Stein"). Keine Saeule mehr. Alles wird von
    # links nach rechts geschoben, die drei Platten liegen nebeneinander am Becken (zuerst bis ganz nach rechts).
    c(27, 8, 58, 23)
    PUZ.append(("reset", 29, 23, -1, 27, 58))
    PUZ.append(("block", 32, 23, -1, 0, 0))  # Block 1: am Boden
    K.plat(31, 33, 21)                       # hinauf zum Sims
    m[18:20, 35:46] = ROCK                   # Sims
    PUZ.append(("block", 43, 17, -1, 0, 0))  # Block 2: nach rechts vom Sims schubsen (faellt in Spalte 46)
    K.plat(37, 39, 15)                       # versteckte Stufen zur Kammer oben
    K.plat(41, 43, 13)
    m[8:14, 44:51] = ROCK                    # Fels mit der Kammer (Zeilen 10-12), rechts offen
    c(45, 10, 50, 12)
    PUZ.append(("fake", 44, 10, -1, 1, 3))   # Eingang: Scheinwand
    PUZ.append(("block", 46, 12, -1, 0, 0))  # Block 3: hinausschieben, faellt in Spalte 51
    for col in (53, 54, 55):                 # Platten A, B, C -> Wasser. 0.128 (Test): Bloecke einfach schieben, bis
        PUZ.append(("plate", col, 24, 1, 0, 0))   # sie anstossen - der Beckenrand (56) haelt sie auf der rechten Platte
    c(56, 24, 58, 29)                        # Becken
    m[23, 56] = ROCK                         # Beckenrand: kein Block faellt mehr ins Wasser
    PUZ.append(("water", 56, 24, 1, 3, 6))
    # ---- unter dem Becken: Gang nach Westen, Pinkhoehle, Gitter zurueck in den Plattenraum
    c(46, 27, 55, 29)
    c(28, 26, 45, 32)
    c(40, 25, 42, 25)
    m[24, 40:43] = PLAT
    for (a, b, r) in ((40, 42, 30), (40, 42, 27)):
        K.plat(a, b, r)
    PUZ.append(("stone", 30, 32, -1, 1, 0))    # Blitz
    m[30:33, 22:27] = 24                     # Geheimraum (Scheinfels)
    c(27, 30, 27, 32)
    PUZ.append(("fake", 27, 30, -1, 1, 3))
    for i, gly in enumerate((3, 1, 0)):      # Wandbild: Sonne, Blitz, Welle (= Sockel von links nach rechts)
        PUZ.append(("hint", 23 + i, 29, -1, 0, gly))
    # ---- Grosse Halle: Spalten 61-99, Zeilen 12-33, Boden 34
    c(59, 20, 60, 23)                        # Tuer vom Plattenraum (ueber das Becken springen; 0.128: 4 hoch - auch vom Block aus)
    c(61, 12, 99, 33)
    m[25:27, 61:66] = ROCK                   # Sims an der Tuer
    for (a, b, r) in ((67, 69, 31), (68, 70, 28)):
        K.plat(a, b, r)
    m[26:34, 72:86] = ROCK                   # Heiligtum
    c(73, 28, 82, 33)
    c(83, 31, 85, 33)
    PUZ.append(("gate", 84, 31, 4, 2, 3))
    for col, gly in ((90, 3), (93, 1), (96, 0)):     # 0.128: Sockel ohne Zeichen; richtig: Sonne, Blitz, Welle
        PUZ.append(("rune", col, 33, 4, 0, gly))
    for (a, b, r) in ((87, 89, 31), (86, 88, 28)):
        K.plat(a, b, r)
    # hinauf zur Turmkammer (Schacht links oben, Stufen versetzt - man faellt auch wieder hinunter)
    for (a, b, r) in ((66, 68, 22), (62, 64, 19), (62, 63, 16), (63, 64, 13), (62, 63, 10)):
        K.plat(a, b, r)
    c(62, 4, 64, 11)
    c(65, 4, 82, 9)
    PUZ.append(("stone", 80, 9, -1, 0, 0))     # Welle
    # ---- Spiegelkammer: Spalten 102-125, Zeilen 14-25, Boden 26
    for (a, b, r) in ((97, 99, 31), (98, 99, 28)):
        K.plat(a, b, r)
    c(100, 23, 101, 25)
    c(102, 14, 125, 25)
    PUZ.append(("emit", 101, 19, -1, 0, 1))  # Quelle (dunkel, braucht die Welle), strahlt nach rechts
    K.plat(104, 107, 23)
    K.plat(102, 103, 21)
    K.plat(110, 112, 20)
    PUZ.append(("mirror", 111, 19, -1, 0, 0))  # 0 = "/", 1 = "\" (Start falsch)
    PUZ.append(("mirror", 111, 25, -1, 0, 0))
    PUZ.append(("mirror", 121, 25, -1, 1, 0))
    PUZ.append(("lock", 121, 13, 3, 0, 0))
    c(126, 23, 127, 25)
    PUZ.append(("gate", 126, 23, 3, 2, 3))
    # ---- Kettenblitz und gruener Stein: Spalten 128-138, Boden 26; Loch hinunter in den Gang zur Halle
    c(128, 18, 138, 25)
    PUZ.append(("stone", 137, 25, -1, 3, 0))   # Sonne
    c(129, 26, 130, 30)
    c(100, 31, 130, 33)
    # Gegner (nur Kaefer; Flieger kommen nach jedem Stein)
    o("beetle", 74, 9)
    o("beetle", 66, 33)
    o("beetle", 116, 25)
    o("beetle", 36, 32)
    o("beetle", 112, 33)
    trail(8, 23, 3)
    trail(78, 25, 3)
    trail(105, 33, 4)
    trail(68, 9, 3)
    o("heart", 120, 33)
    o("start", 3, 23)
    o("boss", EXIT[0], EXIT[1])
    return m[:H, :W + 2].copy(), K.obj


def CHECK_PLATES(L, st, seen, log):
    """0.128: echte Schiebe-Simulation fuer den Plattenraum (talcheck). Bloecke sind fest fuer den Helden; Schub nach
    links oder rechts, wenn der Held daneben auf derselben Hoehe steht und das Ziel frei ist; der Block faellt, bis er
    aufliegt. Gesucht: alle drei Platten belegt. Ausserdem: aus JEDEM erreichbaren Zustand muss das Ziel noch gehen
    (sonst Rueckstell-Hebel erreichbar?)."""
    import talcheck as T
    import reach
    from collections import deque
    if 1 in st["grp"] or not T.touch(seen, 30, 23):
        return False
    blocks0 = tuple(sorted((p[1], p[2]) for p in PUZ if p[0] == "block"))
    plates = {(p[1], p[2] - 1) for p in PUZ if p[0] == "plate" and p[3] == 1}
    lever = [(p[1], p[2]) for p in PUZ if p[0] == "reset"][0]
    st2 = dict(st); st2["blocks"] = []
    base = L.grid(st2)

    def grid(bl):
        g = base.copy()
        for (c, r) in bl:
            g[r, c] = 1
        return g

    memo = {}

    def moves(bl):
        if bl in memo:
            return memo[bl]
        g = grid(bl)
        sn, _, _, _ = reach.analyse(g, [(x_, 24) for x_ in range(27, 31)], 10 ** 6)
        out = []
        for k, (c, r) in enumerate(bl):
            for d in (1, -1):
                if (c - d, r + 1) not in sn:
                    continue
                t = c + d
                if g[r, t] != 0 or (t, r + 1) in TABS:     # 0.128: Tafeln sind fuer Bloecke fest (isfree: Kachel 0)
                    continue
                rr = r
                while rr + 1 < g.shape[0] and g[rr + 1, t] == 0:
                    rr += 1
                nb = tuple(sorted(bl[:k] + ((t, rr),) + bl[k + 1:]))
                out.append(nb)
        lev = any(abs(x - lever[0]) <= 1 and y == lever[1] + 1 for (x, y) in sn)
        memo[bl] = (out, lev)
        return memo[bl]

    import heapq
    pc = sorted(plates)

    def cost(bl):                                  # Abstand der Bloecke (der Reihe nach) zu den Platten
        return sum(abs(c - pc[k][0]) + 3 * abs(r - pc[k][1]) for k, (c, r) in enumerate(sorted(bl)))
    seen_s = {blocks0}
    q = [(cost(blocks0), blocks0)]
    goal = None
    while q and len(seen_s) < 3000:
        _, bl = heapq.heappop(q)
        if set(bl) == plates:
            goal = bl
            break
        for nb in moves(bl)[0]:
            if nb not in seen_s:
                seen_s.add(nb)
                heapq.heappush(q, (cost(nb), nb))
    if goal is None:
        log.append(f"PLATTENRAUM NICHT LOESBAR ({len(seen_s)} Zustaende)")
        return False
    stuck = [bl for bl in memo if set(bl) != plates and not memo[bl][1]]
    log.append(f"Plattenraum: loesbar ({len(memo)} Zustaende geprueft), Rueckstell-Hebel unerreichbar in: {len(stuck)}")
    st["grp"].add(1)
    st["blocks"] = list(goal)
    return True


CHECK_STEPS = (CHECK_PLATES,)
