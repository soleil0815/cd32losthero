"""0.136 7-2 NEXUS CORE - neu und verschachtelt (soleil0815: "zu duenn, zu geradlinig, keine Herausforderung, die
Saeule kann man nicht hochgehen, der Stein hing halb in der Luft"). Das Maschinenherz: eine grosse Kernkammer in der
Mitte, drei Fluegel, drei Panzertore hintereinander vor dem Endboss - jeder Fluegel oeffnet eines.

  A Absturz: vom Sims hinunter in den Schacht (broeckelnde Stufen, Irrlichter) - unten die Kernkammer.
  B Kernkammer (Mitte): Waechter-Roboter, Hinterhalte. Rechts unten die drei Panzertore (I, II, III). Ein Geblaese
     traegt hinauf in die Strahlhalle, ein Loch im Boden fuehrt hinunter in den Plattensaal, oben rechts geht es
     in den Ueberlast-Gang.
  W1 Strahlhalle (oben): die Energiequelle ist dunkel - selbst der Schalter (Feuer daneben). Vier Umlenker (Feuer
     daneben = drehen, alle stehen anfangs falsch) fuehren den Strahl hinauf, nach rechts, hinunter und ins Schloss:
     Tor I.
  W2 Plattensaal (unten): zwei Kisten auf zwei Druckplatten - Tor II. Kiste 1 steht am Boden, Kiste 2 oben auf dem
     Sims (ueber die Stufen rechts hinauf, nach links hinunterschubsen). Der Hebel stellt die Kisten zurueck. Hinter
     einer Scheinwand ganz links: Geheimraum mit Extraleben. Zurueck hinauf mit dem Geblaese.
  W3 Ueberlast (Ost): hinter der Tuer bricht eine Feuerwand los - RUN! Stampfer, broeckelnde Bruecke ueber
     Kuehlmittel, Rollgang unter dem Stampfer, Stachelgrube mit Hakenringen. Am Ende der Knoten: Tor III. Die Wand
     erlischt dort, zurueck geht es in Ruhe.
  Dahinter: Vorraum (Geblaese, Barriere) und Arena - der Endboss, der Riesenroboter aus dem Intro.
Raetsel (PUZ) wie im Tal. Loesung: Tal-Loesung.txt.
"""
import numpy as np
from tiles2 import *
from levelkit import Kit

W = 240
H = 64
CRUMB = 29
PUZ = []
GATES = []
GL = []
GLDYN = True
EVENTS = []
MECH = []


def build():
    K = Kit(ROCK)
    m = K.m
    o, trail = K.o, K.trail
    m[:, :] = ROCK
    c = lambda x0, y0, x1, y1: K.carve(x0, y0, x1, y1)
    MECH.clear(); PUZ.clear(); GL.clear(); GATES.clear(); EVENTS.clear()

    def crumble(x0, row, n=3):
        m[row, x0:x0 + n] = CRUMB
        MECH.append(("crumble", x0, row, n))

    def fan(x0, top, bottom):
        MECH.append(("updraft", x0, top, bottom - top + 1))
        GL.append(("rungs", x0, x0 + 2, top + 1, bottom))

    def crusher(col, top, phase, floor):
        c(col, top + 1, col + 1, floor - 1)
        MECH.append(("crusher", col, top, phase))

    def shutter(col, top, n, phase):            # 0.149: Zeit-Schott wie in 7-1
        m[top:top + n, col] = 26
        MECH.append(("shutter", col, top, n, phase))

    # ---- A Sims (Spalten 1-24, Zeilen 8-13, Boden 14) und Schacht (25-36, Zeilen 8-45)
    c(1, 8, 24, 13)
    o("start", 3, 13)
    o("beetle", 15, 13)
    trail(8, 13, 3)
    c(25, 8, 36, 45)
    for i, row in enumerate(range(17, 42, 4)):
        crumble(26 if i % 2 == 0 else 32, row, 3)
    o("drone", 30, 22)
    o("drone", 33, 34)
    trail(27, 16, 2)
    # ---- B Kernkammer: Spalten 37-100, Zeilen 30-45, Boden 46
    c(37, 30, 100, 45)
    K.plat(46, 52, 42)
    K.plat(56, 61, 39)
    K.plat(76, 82, 41)
    K.plat(86, 100, 38)                      # Steg zur Tuer in den Ueberlast-Gang
    EVENTS.append(("ambush", 84, 88, 46, 3))
    o("beetle", 60, 45)
    o("beetle", 95, 45)
    trail(57, 38, 3)
    trail(87, 37, 4)
    o("heart", 98, 45)
    # Tore I, II, III (Zeilen 42-45, Boden 46). 0.149 (soleil0815: "7-2 zu klein, Action-Hahn auf"): hinter Tor III
    # endet der Gang - durch das Loch (120) hinunter in den Kuehlschacht K, am Ende traegt ein Geblaese zum Vorraum
    c(101, 42, 123, 45)
    for i, col in enumerate((104, 110, 116)):
        PUZ.append(("gate", col, 42, (2, 4, 5)[i], 2, 4))
    c(120, 46, 121, 48)
    c(191, 42, 199, 45)
    # ---- K Kuehlschacht (0.149): Spalten 104-196, Zeilen 49-60, Boden 61 - Stampfer, broeckelnde Bruecke ueber
    # Kuehlmittel, Zeit-Schott, Stachelgrube mit Hakenringen, der Kernwaechter, Geblaese hinauf (193-195)
    c(104, 49, 196, 60)
    trail(106, 60, 4)
    o("heart", 110, 60)
    crusher(126, 47, 0, 61)
    c(132, 61, 146, 63)
    PUZ.append(("water", 132, 62, -1, 15, 2))
    for x0 in (132, 135, 138, 141, 144):
        crumble(x0, 61, 3)
    shutter(152, 57, 4, 8)
    m[49:57, 152] = ROCK
    c(156, 61, 171, 61)
    GL.append(("pit", 156, 61))
    for x in (159, 164, 169):
        GATES.append(("anchor", x, 53))
    # Kernwaechter (Zwischenboss) nach der Stachelgrube - weit genug vor dem Geblaese, damit dessen Luftsaeule waehrend
    # des Kampfs nicht im Bild ist (Leistung)
    EVENTS.append(("guard", 172, 175, 61, 180, 2))
    c(193, 46, 195, 48)
    fan(193, 42, 60)
    o("beetle", 124, 60)
    o("drone", 140, 53)
    o("beetle", 148, 60)
    o("drone", 162, 52)
    trail(133, 59, 3)
    trail(160, 55, 3)
    EVENTS.append(("ambush", 112, 116, 61, 3))
    EVENTS.append(("ambush", 146, 150, 61, 3))
    # ---- L Hochhalle (0.149, frei zu erkunden): Spalten 102-180, Zeilen 10-25, Boden 26 - Eingang aus der
    # Strahlhalle (Spalte 101, Zeilen 20-27). Sprungpassagen, Stampfer, Hakengrube, am Ostende ein Geheimraum
    c(101, 20, 101, 27)                      # Eingang auf Hoehe des Strahlhallen-Bodens (28)
    c(102, 10, 180, 25)
    K.plat(106, 110, 22)
    K.plat(113, 117, 19)
    crusher(122, 8, 4, 26)
    c(127, 26, 142, 26)
    GL.append(("pit", 127, 26))
    m[18, 128:143] = ROCK                    # 0.151 (soleil0815: "Haken duerfen nie in der Luft haengen"): Traeger ueber
    m[10:18, 128] = ROCK                     # der Grube, an zwei Streben von der Decke - die Ringe haengen darunter
    m[10:18, 142] = ROCK
    for x in (130, 135, 140):
        GATES.append(("anchor", x, 19))
    for x0 in (146, 150, 154):
        crumble(x0, 22, 3)
    K.plat(158, 162, 19)
    crusher(166, 8, 16, 26)
    o("beetle", 108, 25)
    o("drone", 134, 13)
    o("beetle", 172, 25)
    o("drone", 160, 13)
    trail(147, 21, 3)
    trail(114, 18, 3)
    o("heart", 176, 25)
    EVENTS.append(("ambush", 150, 154, 26, 3))
    m[22:26, 179:181] = HIDDEN                # rissige Technikwand 2 x 4
    m[22:26, 181:188] = FAKE
    EVENTS.append(("secret", 181, 187, 22, 25))
    # ---- W1 Strahlhalle (oben): Spalten 38-100, Zeilen 10-27, Boden 28. Geblaese aus der Kernkammer (40-42)
    c(38, 10, 100, 27)
    c(39, 28, 43, 29)                        # Loch neben dem Geblaese: hinunter faellt man einfach
    fan(40, 16, 45)
    PUZ.append(("emit", 44, 25, -1, 0, 1))   # Quelle = Schalter (dunkel), strahlt nach rechts (Zeile 25)
    PUZ.append(("mirror", 62, 25, -1, 1, 0))  # U1: braucht "/" (hinauf)
    K.plat(52, 55, 25)
    K.plat(56, 58, 22)
    K.plat(52, 55, 19)
    K.plat(58, 61, 16)
    PUZ.append(("mirror", 62, 14, -1, 1, 0))  # U2: braucht "/" (nach rechts)
    K.plat(66, 69, 19)
    K.plat(72, 75, 18)
    K.plat(78, 81, 17)
    K.plat(83, 89, 16)
    # 0.141 (soleil0815: "ein Haken an der Decke - voellig sinnlos, man kann sich dranhaengen, aber es bringt nichts"):
    # der einzelne Hakenring ueber den Stufen (Spalte 76) ist raus - die Stufen erreicht man springend
    PUZ.append(("mirror", 86, 14, -1, 0, 0))  # U3: braucht "\\" (hinunter)
    PUZ.append(("mirror", 86, 25, -1, 0, 0))  # U4: braucht "\\" (nach rechts)
    m[26, 95:100] = ROCK                     # Sockel unter dem Schloss
    PUZ.append(("lock", 98, 25, 2, 0, 0))
    o("drone", 70, 13)
    o("beetle", 75, 27)
    o("beetle", 92, 27)
    trail(66, 18, 3)
    trail(84, 15, 3)
    EVENTS.append(("ambush", 70, 74, 28, 3))
    # ---- W2 Plattensaal (unten): Spalten 37-100, Zeilen 48-58, Boden 59. Loch hinunter (90-91), Geblaese zurueck (68)
    c(37, 48, 100, 58)
    c(90, 46, 91, 47)
    c(68, 46, 70, 47)
    fan(68, 38, 58)
    PUZ.append(("reset", 39, 58, -1, 37, 100))   # bleibt (0.151): ohne ihn waere eine falsch geschobene Kiste das Ende
    PUZ.append(("plate", 46, 59, 4, 0, 0))
    PUZ.append(("plate", 73, 59, 4, 0, 0))   # 0.137: genau unter der Absturzstelle von Kiste 2 (Kisten nie nebeneinander)
    PUZ.append(("block", 58, 58, -1, 0, 0))  # Kiste 1 am Boden: nach links auf Platte 2
    m[58, 63] = ROCK                         # 0.137: Kante - Kiste 1 laesst sich nicht nach rechts auf Platte 2 schieben
    m[52, 74:101] = ROCK                     # Sims mit Kiste 2 (nach links hinunter, faellt in Spalte 73) - 0.151
                                             # (soleil0815: "der Kasten haengt in der Luft"): Sims reicht bis an die Wand
    PUZ.append(("block", 80, 51, -1, 0, 0))
    K.plat(86, 88, 55)
    o("beetle", 64, 58)
    o("beetle", 95, 58)
    o("drone", 55, 51)
    EVENTS.append(("ambush", 55, 59, 59, 3))
    m[55:59, 35:37] = HIDDEN                  # 0.149: rissige Technikwand 2 x 4 - Geheimraum (Schatz beim Betreten)
    m[55:59, 29:35] = FAKE
    EVENTS.append(("secret", 29, 34, 55, 58))
    # ---- W3 Ueberlast (Ost): Spalten 101-190, Zeilen 30-37, Boden 38 (Tuer oben rechts aus der Kernkammer)
    c(101, 30, 190, 37)
    EVENTS.append(("chase", 103, 105, 38, 1560, 2300))   # 0.138: erlischt vor dem Rollgang (Durchspiel-Test: dort holte sie jeden ein)
    crusher(118, 28, 0, 38)
    c(126, 38, 134, 40)
    PUZ.append(("water", 126, 40, -1, 9, 1))
    for x0 in (126, 129, 132):
        crumble(x0, 38, 3)
    crusher(140, 28, 24, 38)
    m[30:36, 146:154] = ROCK                 # Rollgang (Zeilen 36-37) mit Stampfer
    GL.append(("lid", 146, 149, 35))
    GL.append(("lid", 152, 153, 35))
    crusher(150, 33, 20, 38)
    c(156, 38, 173, 38)                      # Stachelgrube mit Hakenringen
    GL.append(("pit", 156, 38))
    for x in (160, 165, 170):
        GATES.append(("anchor", x, 31))
    PUZ.append(("node", 187, 36, 5, 0, 0))
    trail(106, 37, 3)
    trail(122, 37, 3)
    o("heart", 180, 37)
    # ---- Vorraum (Geblaese bis Zeile 17, Sims, Barriere) und Arena: Spalten 208-239, Boden 24
    X = W - 34
    fan(X - 8, 17, 45)
    c(X - 10, 17, X - 6, 21)
    c(X - 8, 22, X - 6, 45)
    c(X - 5, 16, X + 1, 23)
    m[16:20, X - 2:X + 2] = ROCK
    GATES.append(("memb", X - 1, 20, 4))
    c(X + 2, 8, W - 1, 23)
    m[24:, X - 5:] = METAL
    m[:, W:] = METAL
    o("boss", W - 12, 23)
    import enemyfill                          # 0.140 (soleil0815: "wirkt leer"): deutlich mehr Gegner und Hinterhalte
    enemyfill.fill(m[:H, :W], K.obj, PUZ, GATES, MECH, EVENTS, 40, 712,     # 0.149: nur Gegner aus den Blaettern
                   ground=("beetle", "beetle", "turret"), air=("drone",))
    return m[:H, :W + 2].copy(), K.obj
