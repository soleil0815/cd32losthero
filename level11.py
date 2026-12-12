"""0.136 7-1 REACTOR - zum dritten Mal neu (soleil0815: "viel zu kurz, viel zu geradlinig, keine Herausforderung -
die ersten Abschnitte sind gross und weitlaeufig, da ist viel zu tun, zu erkunden. Ich will ein Highlight,
Abwechslung, eine gute Mischung aus Raetsel und Action"). Verschachtelt wie das Tal, nur groesser:

  A Eingang (unten links): Kisten, Kriecher - dann der Reaktorschacht.
  B Reaktorschacht (Mitte, die ganze Hoehe): das Geblaese traegt bis unters Dach, Stege fuehren in drei Fluegel.
     Unten rechts geht es in die Stampferhalle bis zum grossen Panzertor - das oeffnen erst DREI Energieknoten.
  C Kuehlpumpen (West, oben): Knoten 1 liegt hinter dem giftigen Becken. Die Kiste oben auf dem Sims hinunter-
     schubsen und auf die Druckplatte schieben - das Becken laeuft ab, dann als Kugel durch den Rollgang zum Knoten.
     Der Hebel stellt die Kiste zurueck.
  E Rollwerk (Ost, Mitte): Stampfer, Rollgang unter dem Fels, Barriere (Dash), Stachelgrube mit Hakenringen,
     Hinterhalt - am Ende Knoten 2. Dahinter eine Scheinwand: Geheimraum mit Extraleben.
  F Hakenbruecke (oben): Hakenringe ueber der Stachelgrube, broeckelnde Platten ueber dem Kuehlmittel, Scanner-
     drohnen, ein Geblaese hinauf zu Knoten 3. Danach faellt man durch den Schacht hinunter zum Panzertor.
  D Stampferhalle (unten): Stampfer, Panzerschott im Takt, broeckelnde Bruecke - am Ende das grosse Panzertor.
  G Kuehlwerk (hinter dem Tor): Waechter, das Becken - von links zu (0.166a: Kiste raus), von rechts per Hebel ab.
  H Vorraum (Geblaese, Barriere) und Arena: der Vorboss NEXUS HEART.
Raetsel (PUZ) wie im Tal: (Art, Spalte, Zeile, Gruppe, a, b). Loesung: Tal-Loesung.txt.
"""
import numpy as np
from tiles2 import *
from levelkit import Kit

W = 440            # 0.149 (soleil0815: "7-1 eindeutig zu klein und leer"): 308 -> 440, neu J, I und M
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

    def shutter(col, top, n, phase):
        m[top:top + n, col] = 26
        MECH.append(("shutter", col, top, n, phase))

    # ---- A Eingang: Spalten 1-30, Zeilen 44-55, Boden 56
    c(1, 44, 30, 55)
    o("start", 3, 55)
    K.plat(8, 12, 52)
    K.plat(16, 20, 49)
    trail(9, 51, 3)
    trail(17, 48, 3)
    K.crate(14, 56)
    K.crate(24, 56)
    o("beetle", 12, 55)
    o("beetle", 26, 55)
    # ---- B Reaktorschacht: Spalten 32-70, Zeilen 8-55, Boden 56 (Wand 31, Tuer zum Eingang unten)
    c(31, 44, 31, 55)
    c(32, 8, 70, 55)
    fan(60, 10, 55)                          # Geblaese 60-62 bis unters Dach
    m[22, 32:41] = ROCK                      # Steg West (Tuer zu C in Spalte 31, Zeilen 18-21)
    K.plat(41, 59, 22)
    K.plat(63, 70, 38)                       # Steg Ost Mitte (zu E)
    K.plat(63, 70, 14)                       # Steg oben (zu F)
    K.plat(36, 40, 52)                       # Stufen im Schacht (man kommt auch ohne Geblaese ein Stueck hinauf)
    K.plat(44, 48, 49)
    K.plat(37, 41, 46)
    K.plat(45, 49, 43)
    K.plat(50, 54, 33)
    K.plat(42, 46, 30)
    trail(45, 48, 3)
    trail(46, 42, 3)
    trail(51, 32, 3)
    o("drone", 50, 40)
    o("drone", 40, 18)
    o("beetle", 52, 55)
    o("heart", 44, 21)
    # ---- C Kuehlpumpen (West oben): Spalten 6-30, Zeilen 6-21, Boden 22
    c(31, 18, 31, 21)
    c(6, 6, 30, 21)
    c(8, 22, 20, 24)                         # Becken (Boden 25), laeuft ab, solange die Platte gedrueckt ist
    PUZ.append(("water", 8, 23, 1, 13, 2))
    c(5, 23, 7, 24)                          # Rollgang (2 hoch) unter der Wand zur Knotenkammer
    c(1, 21, 4, 24)                          # Knotenkammer
    PUZ.append(("node", 2, 23, 0, 0, 0))
    m[14, 6:21] = ROCK                       # Sims mit der Kiste (links an der Wand - nach links faellt sie nicht ins Becken)
    PUZ.append(("block", 15, 13, -1, 0, 0))
    K.plat(22, 24, 16)                       # hinauf zum Sims
    K.plat(26, 28, 19)
    PUZ.append(("plate", 21, 22, 1, 0, 0))   # 0.137: genau unter der Absturzstelle (vorher musste man aus der Saeure schieben)
    PUZ.append(("reset", 29, 21, -1, 6, 30))
    o("drone", 18, 9)
    o("goblin", 27, 21)
    EVENTS.append(("ambush", 12, 16, 22, 3))
    # ---- E Rollwerk (Ost Mitte): Spalten 71-150, Zeilen 26-37, Boden 38
    c(71, 26, 150, 37)
    crusher(78, 24, 0, 38)
    m[26:36, 86:94] = ROCK                   # Fels mit Rollgang (Zeilen 36-37)
    GL.append(("lid", 86, 93, 35))
    crusher(89, 33, 18, 38)                  # Stampfer im Rollgang
    m[26:34, 99:102] = ROCK                  # Barriere (Spalte 100, Zeilen 34-37) - Decke 3 breit
    GATES.append(("memb", 100, 34, 4))
    c(106, 38, 123, 38)                      # Stachelgrube, Hakenringe darueber
    GL.append(("pit", 106, 38))
    for x in (109, 114, 119):
        GATES.append(("anchor", x, 30))
    o("drone", 116, 29)
    o("beetle", 130, 37)
    o("goblin", 138, 37)
    EVENTS.append(("ambush", 128, 132, 38, 4))
    PUZ.append(("node", 146, 36, 0, 0, 0))
    trail(126, 37, 4)
    o("heart", 142, 37)
    # 0.149 (soleil0815: "Geheimwaende in 7-x verschwinden beim ersten Treffer, dahinter ein leerer Kasten"): rissige
    # Technikwand 2 x 4 (broeckelt je Treffer, bricht beim 4.), dahinter Scheinfels - beim Betreten liegt der Schatz da
    m[34:38, 151:153] = HIDDEN
    m[34:38, 153:159] = FAKE
    EVENTS.append(("secret", 153, 158, 34, 37))
    # ---- F Hakenbruecke (oben): Spalten 71-170, Zeilen 4-13, Boden 14
    c(71, 4, 170, 13)
    GL.append(("pit", 80, 14))               # Stachelgrube 80-97
    c(80, 14, 97, 14)
    for x in (83, 88, 93):
        GATES.append(("anchor", x, 7))
    c(102, 14, 121, 16)                      # Kuehlmittel unter broeckelnden Platten
    PUZ.append(("water", 102, 15, -1, 20, 2))
    for x0 in (102, 106, 110, 114, 118):
        crumble(x0, 14, 3)
    o("drone", 108, 8)
    o("drone", 128, 8)
    m[8, 134:146] = ROCK                     # hoher Sims mit Knoten 3 (Geblaese 130-132)
    fan(130, 5, 13)
    PUZ.append(("node", 140, 6, 0, 0, 0))
    trail(135, 7, 3)
    o("beetle", 155, 13)
    c(162, 14, 164, 45)                      # Schacht hinunter in die Stampferhalle (beim Panzertor)
    trail(73, 13, 3)
    # ---- D Stampferhalle (unten): Spalten 71-176, Zeilen 46-55, Boden 56
    c(71, 46, 176, 55)
    crusher(82, 44, 0, 56)
    crusher(94, 44, 20, 56)
    shutter(106, 52, 4, 0)
    m[46:52, 106] = ROCK
    c(116, 56, 130, 58)                      # broeckelnde Bruecke ueber Kuehlmittel
    PUZ.append(("water", 116, 57, -1, 15, 2))
    for x0 in (116, 119, 122, 125, 128):
        crumble(x0, 56, 3)
    crusher(140, 44, 10, 56)
    o("beetle", 100, 55)
    o("goblin", 150, 55)
    # 0.154 (soleil0815: "die Drohne ist viel zu tief und fliegt durch den Stampfer - sinnlos"): die Halle ist nur
    # 10 Kacheln hoch, fuer eine Wachdrohne ist neben dem Stampfer kein sinnvoller Platz - entfernt
    trail(86, 55, 3)
    trail(112, 55, 3)
    o("heart", 168, 55)
    m[46:52, 177:179] = ROCK                 # grosses Panzertor (Gruppe 0: alle drei Knoten)
    c(177, 52, 178, 55)
    PUZ.append(("gate", 177, 52, 0, 2, 4))
    PUZ.append(("lever", 181, 55, 0, 0, 0))  # 0.153 (soleil0815: "hinter der Saeure links ist die Tuer zu"): wer ueber den
                                             # Dachgang (M) ins Kuehlwerk kam, oeffnet das Tor von dieser Seite
    # ---- G Kuehlwerk: Spalten 179-262, Zeilen 36-55, Boden 56
    c(179, 36, 262, 55)
    EVENTS.append(("guard", 184, 188, 56, 200, 2))
    fan(206, 36, 55)                         # Geblaese 206-208: hinauf zum Sims
    m[42, 210:221] = ROCK                    # Sims mit der Kiste
    # 0.166a (soleil0815: "die Kiste kann raus - ich komme ueber den Umweg zum Hebel, es darf keine Sackgasse sein"):
    # Kiste, Druckplatte und Ruecksetzer entfernt. Von links ist das Becken jetzt zu; der Weg fuehrt ueber den
    # Dachgang (M) -> Spulenhalle (I) -> Sicherungsgang (J) zur Ostseite, dort laesst der Hebel (256) es ab.
    m[36:52, 230:244] = ROCK                 # niedrige Decke ueber dem Becken (kein Sprung hinueber)
    c(230, 56, 243, 58)                      # 0.139 (soleil0815: "die Saeure schwebt ohne Umrandung in der Luft"):
    PUZ.append(("water", 230, 56, 2, 14, 3)) # nur noch im Becken, nicht mehr als Block bis unter die Decke
    PUZ.append(("lever", 256, 55, 2, 0, 0))  # 0.151 (soleil0815: "von der anderen Seite komme ich nicht zurueck - nur mit
                                             # Schild"): Hebel rechts vom Becken laesst es fuer immer ab (Rueckweg)
    o("drone", 236, 38)
    o("goblin", 250, 55)
    o("beetle", 196, 55)
    o("heart", 215, 41)                      # 1.0 (soleil0815: "wo die Kiste lag, ein Extraleben oder sowas"): Belohnung
                                             # auf dem Sims (ein Extraleben gibt es in 7-1 schon im Geheimraum)
    trail(246, 55, 3)
    EVENTS.append(("ambush", 248, 252, 56, 3))
    # ---- J Sicherungsgang (0.149): Spalten 263-354, unten Zeilen 44-55 (Boden 56), oben Zeilen 24-35 (Boden 36).
    # Unten: Stampfer, broeckelnde Bruecke, Dash-Barriere, Stachelgrube mit Hakenringen - dann traegt ein Geblaese
    # (329-331) hinauf. Oben nach Westen in die Spulenhalle I zum vierten Energieknoten; zurueck durch das Loch (335)
    # hinunter, Zeit-Schott, und das Sicherungstor (343, Gruppe 3) ist offen.
    c(263, 44, 394, 55)
    crusher(270, 42, 0, 56)
    crusher(277, 42, 12, 56)
    c(284, 56, 298, 58)                      # Kuehlmittel unter broeckelnden Platten
    PUZ.append(("water", 284, 57, -1, 15, 2))
    for x0 in (284, 289, 294):
        crumble(x0, 56, 5)
    m[44:52, 304:307] = ROCK                 # Dash-Barriere (Spalte 305, Zeilen 52-55)
    GATES.append(("memb", 305, 52, 4))
    c(311, 56, 326, 56)                      # Stachelgrube mit Hakenringen
    GL.append(("pit", 311, 56))
    for x in (314, 319, 324):
        GATES.append(("anchor", x, 48))
    c(329, 36, 331, 43)
    fan(329, 24, 55)                         # hinauf in den oberen Gang
    c(335, 36, 336, 43)                      # Loch von oben (nur hinunter)
    shutter(338, 52, 4, 6)
    m[44:52, 338] = ROCK
    m[44:52, 343:345] = ROCK                 # Sicherungstor: Gruppe 3 (Knoten 4 in der Spulenhalle)
    c(343, 52, 344, 55)
    PUZ.append(("gate", 343, 52, 3, 2, 4))
    o("beetle", 266, 55)
    o("goblin", 300, 55)
    o("drone", 292, 47)
    o("beetle", 333, 55)
    trail(272, 55, 3)
    trail(286, 53, 3)
    trail(316, 47, 3)
    # Endspurt hinter dem Tor: zwei Stampfer im Wechsel, broeckelnde Bruecke, Hinterhalt
    crusher(352, 42, 4, 56)
    crusher(358, 42, 16, 56)
    c(366, 56, 380, 58)
    PUZ.append(("water", 366, 57, -1, 15, 2))
    for x0 in (366, 371, 376):
        crumble(x0, 56, 5)
    o("beetle", 384, 55)
    o("goblin", 362, 55)
    trail(367, 54, 4)
    o("heart", 389, 55)
    EVENTS.append(("ambush", 300, 304, 56, 3))
    EVENTS.append(("ambush", 382, 386, 56, 3))
    # oben: Zeilen 24-35, Spalten 263-340 (Boden 36)
    c(263, 24, 340, 35)
    crusher(320, 22, 6, 36)
    c(298, 36, 309, 36)                      # Stachelgrube mit Hakenringen
    # 0.153 (soleil0815: "Haken ohne Funktion sollen in 7-1 raus"): flache Mulde ohne Stacheln - Ringe 301/306 entfernt
    c(278, 36, 292, 38)                      # Kuehlmittel unter broeckelnden Platten
    PUZ.append(("water", 278, 37, -1, 15, 2))
    for x0 in (278, 283, 288):
        crumble(x0, 36, 5)
    K.plat(266, 270, 31)
    o("beetle", 316, 35)
    o("goblin", 268, 35)
    o("drone", 300, 26)
    trail(279, 34, 4)
    trail(302, 28, 3)
    EVENTS.append(("ambush", 324, 328, 36, 3))
    # ---- I Spulenhalle (0.149) ueber dem Kuehlwerk: Spalten 186-262, Zeilen 16-33, Boden 34 (offen zu J oben)
    c(186, 16, 262, 33)                      # Decke Zeile 15 (darueber Fels, dann der Dachgang)
    crusher(236, 14, 14, 34)
    K.plat(242, 246, 30)
    K.plat(248, 252, 27)
    K.plat(255, 260, 30)
    K.plat(229, 233, 29)
    c(206, 34, 223, 34)                      # Stachelgrube mit Hakenringen
    GL.append(("pit", 206, 34))
    m[26, 207:222] = ROCK                    # 0.151 (soleil0815: "Haken duerfen nie in der Luft haengen"): Traeger ueber
    m[16:26, 207] = ROCK                     # der Grube, an zwei Streben von der Decke - die Ringe haengen darunter
    m[16:26, 221] = ROCK
    for x in (209, 214, 219):
        GATES.append(("anchor", x, 27))
    fan(200, 16, 33)                         # Geblaese hinauf zum hohen Sims
    m[20, 186:199] = ROCK                    # hoher Sims mit Knoten 4 - 0.153 (soleil0815: "da oben komme ich nicht rein"):
    PUZ.append(("node", 190, 18, 3, 0, 0))   # zwei Zeilen tiefer, unter der Decke (Zeile 15) sind jetzt 4 Zeilen frei
    trail(193, 19, 3)
    o("beetle", 192, 33)
    o("goblin", 250, 33)
    o("drone", 215, 20)
    o("turret", 258, 33)
    trail(243, 29, 3)
    trail(249, 26, 3)
    EVENTS.append(("ambush", 188, 192, 34, 3))
    # ---- M Dachgang (0.149): Spalten 171-262, Zeilen 4-11 (Boden 12) - Querverbindung von der Hakenbruecke (F) in
    # die Spulenhalle (Loch 248-249 hinunter). Broeckelnde Platten ueber Stacheln, Geschuetze, Drohnen
    c(171, 4, 262, 11)
    c(248, 12, 249, 15)
    c(180, 12, 194, 14)                      # Kuehlmittel unter broeckelnden Platten (keine Stacheln darunter)
    PUZ.append(("water", 180, 13, -1, 15, 2))
    for x0 in (180, 185, 190):
        crumble(x0, 12, 5)
    crusher(204, 2, 10, 12)
    c(212, 12, 222, 12)
    GL.append(("pit", 212, 12))
    for x in (215, 220):
        GATES.append(("anchor", x, 6))
    o("turret", 236, 11)
    o("drone", 200, 6)
    o("beetle", 240, 11)
    o("goblin", 256, 11)
    trail(181, 10, 4)
    trail(230, 10, 3)
    o("heart", 260, 11)
    EVENTS.append(("ambush", 232, 236, 12, 3))
    # Geheimraum am Westende der Spulenhalle (rissige Technikwand 2 x 4)
    m[30:34, 184:186] = HIDDEN
    m[30:34, 176:184] = FAKE
    EVENTS.append(("secret", 176, 183, 30, 33))
    # ---- H Vorraum (Geblaese bis Zeile 17, Sims auf Zeile 24, Barriere) und Arena: die letzten 44 Spalten, Boden 24
    X = W - 44
    c(X - 6, 17, X - 2, 21)
    c(X - 5, 22, X - 2, 43)                  # Geblaeseschacht vom Sicherungsgang hinauf (0.149: bis Zeile 43)
    fan(X - 4, 17, 55)
    c(X - 1, 16, X + 5, 23)
    m[16:20, X + 2:X + 6] = ROCK
    GATES.append(("memb", X + 3, 20, 4))
    c(X + 6, 8, W - 1, 23)
    m[24:, X - 1:] = METAL
    m[:, W:] = METAL
    o("heart", X - 8, 55)
    o("boss", W - 12, 23)
    import enemyfill                          # 0.140 (soleil0815: "wirkt leer"): deutlich mehr Gegner und Hinterhalte
    enemyfill.fill(m[:H, :W], K.obj, PUZ, GATES, MECH, EVENTS, 42, 711,     # 0.149: nur Gegner aus den Blaettern
                   ground=("beetle", "goblin", "beetle", "turret"), air=())     # 7-1: keine weiteren Scanner
    return m[:H, :W + 2].copy(), K.obj
