"""0.127 "Das Tal", Abschnitt 1 (6-1 THE VALLEY) - neu (soleil0815: "grosse quadratische Karte zum Erkunden",
"Runensteine einsammeln und in der richtigen Folge einsetzen", "der Ausgang in der Mitte", "Knoten weiter
auseinander", "die Luke darf nicht aufgehen, solange die Knoten fehlen"). Ohne Waffenenergie, ohne Doppelsprung
(Stufen hoechstens 3, Luecken hoechstens 4).

  Absturzstelle (oben links, draussen): Wrack, darin die Kugel. Durch die Ruinenmauer nur als Kugel.
  Grosse Halle (Mitte): der Tempel mit dem Runentor, davor drei leere Sockel und die Tafel. Im Tempel der Ausgang.
  Westhoehle (hinter einem Kugelgang): Knoten auf dem hohen Sims, unten in einer Kugelnische der cyan Runenstein.
  Ostturm: oben der zweite Knoten, auf halber Hoehe eine Scheinwand - dahinter der orange Runenstein.
  Untere Osthoehle: der dritte Knoten; daneben eine Scheinwand zum Geheimraum (Wandbild mit der Reihenfolge,
     Extraleben).
  Hebel in der Halle: erst wenn alle drei Knoten leuchten, oeffnet er die Bodenluke ("NEED NODES").
  Suedhoehle (unter der Luke): Haken, Stachelgrube mit Ringen, dahinter der gruene Runenstein, ein Schacht mit
     Plattformen fuehrt durch ein Gitter zurueck in die Halle.
  Nach jedem Runenstein kommen Flieger (gen.py: Hinterhalt am Stein). Loesung: Tal-Loesung.txt.
Raetsel (PUZ): (Art, Spalte, Zeile, Gruppe, a, b) - siehe gen.py / tal.s.
"""
import numpy as np
from tiles2 import *
from levelkit import Kit

W = 112
H = 52
PUZ = []
GATES = [("caps", 14, 13, 2), ("caps", 69, 48, 3),
         ("anchor", 51, 38), ("anchor", 56, 38), ("anchor", 61, 38)]
GL = [("pit", 48, 48), ("neck", 29, 10, 13), ("neck", 29, 30, 33)]   # Kugelhaelse: Gangdecke 1 tiefer
EVENTS = [("secret", 78, 82, 42, 44)]          # Geheimraum (Scheinfels) hinter der Scheinwand in Spalte 83
TABS = [(7, 13), (37, 33), (66, 33)]           # Tafeln: Absturz, Runentor, Hebel (Spalte, Bodenzeile)
EXIT = (61, 32)
HUB = (45, 33)                                 # Hallenboden: von ueberall muss man hierher zurueck


def build():
    K = Kit(ROCK)
    m = K.m
    o, trail = K.o, K.trail
    m[:, :] = ROCK
    c = lambda x0, y0, x1, y1: K.carve(x0, y0, x1, y1)
    PUZ.clear()
    # ---- Absturzstelle (draussen): Boden Zeile 13
    c(0, 0, 25, 12)
    c(26, 10, 33, 12)                       # Gang durch die Ruinenmauer, Hals 2 hoch (GL): nur als Kugel
    # ---- Grosse Halle: Spalten 34-79, Zeilen 10-32, Boden 33
    c(34, 10, 79, 32)
    m[13:15, 34:40] = ROCK                  # Balkon am Ende des Kugelgangs
    # Tempel mit dem Runentor (Mitte der Karte)
    m[24:33, 52:66] = ROCK
    c(54, 27, 63, 32)                       # Allerheiligstes mit dem Ausgang
    c(52, 30, 53, 32)
    PUZ.append(("gate", 52, 30, 2, 2, 3))
    for col, gly in ((40, 2), (44, 3), (48, 0)):     # 0.128: Sockel ohne Zeichen; richtig: Auge, Sonne, Welle
        PUZ.append(("rune", col, 32, 2, 0, gly))
    for (a, b, r) in ((48, 50, 30), (49, 51, 27), (67, 69, 30), (66, 68, 27)):   # aufs Tempeldach
        K.plat(a, b, r)
    for (a, b, r) in ((45, 47, 24), (41, 43, 21), (44, 46, 18), (40, 42, 15)):   # Rueckweg zum Balkon
        K.plat(a, b, r)
    # Hebel und Bodenluke (Gruppe 1) - der Hebel braucht die Knoten (Gruppe 0)
    PUZ.append(("lever", 70, 32, 1, 1, 0))
    c(72, 33, 73, 37)
    PUZ.append(("gate", 72, 33, 1, 2, 1))
    # ---- Westhoehle hinter dem Kugelgang: Spalten 2-23, Zeilen 18-32, Boden 33
    c(24, 30, 33, 32)                       # Kugelgang zur Westhoehle (GL)
    c(2, 18, 23, 32)
    m[24:31, 2:10] = ROCK                   # Sims (oben Knoten), darunter die Kugelnische (2 hoch)
    K.plat(16, 19, 30)
    K.plat(11, 14, 27)
    PUZ.append(("node", 4, 22, 0, 0, 0))
    PUZ.append(("stone", 3, 32, -1, 3, 0))     # Sonne
    # ---- Ostturm: Spalten 84-104, Zeilen 14-32, Boden 33
    c(80, 30, 83, 32)
    c(84, 14, 104, 32)
    m[17:19, 97:105] = ROCK                 # oberer Sims (Knoten)
    for (a, b, r) in ((86, 89, 30), (91, 94, 27), (86, 89, 24), (91, 93, 21), (93, 95, 18), (95, 97, 26)):
        K.plat(a, b, r)
    m[24:27, 99:105] = ROCK                 # Sims vor der Scheinwand (Sackgasse - scheinbar)
    PUZ.append(("node", 102, 15, 0, 0, 0))
    c(105, 21, 109, 23)
    PUZ.append(("fake", 105, 21, -1, 1, 3))
    PUZ.append(("stone", 108, 23, -1, 0, 0))   # Welle
    # ---- Untere Osthoehle: Schacht im Turmboden, Spalten 84-108, Zeilen 37-44, Boden 45
    c(100, 33, 103, 36)
    c(84, 37, 108, 44)
    for (a, b, r) in ((100, 101, 36), (102, 104, 39), (98, 100, 42)):
        K.plat(a, b, r)
    PUZ.append(("node", 86, 43, 0, 0, 0))
    m[42:45, 78:83] = 24                    # Geheimraum (Scheinfels), Eingang durch die Scheinwand
    c(83, 42, 83, 44)
    PUZ.append(("fake", 83, 42, -1, 1, 3))
    for i, gly in enumerate((2, 3, 0)):      # Wandbild: Auge, Sonne, Welle (= Sockel von links nach rechts)
        PUZ.append(("hint", 79 + i, 41, -1, 0, gly))
    # ---- Suedhoehle unter der Luke: Spalten 34-74, Zeilen 38-47, Boden 48 (Grube 48-65: GL)
    c(34, 38, 74, 47)
    c(34, 34, 36, 37)                       # Schacht zurueck in die Halle, oben ein Gitter
    m[33, 34:37] = PLAT
    for (a, b, r) in ((34, 36, 45), (34, 36, 42), (34, 36, 39), (34, 36, 36)):
        K.plat(a, b, r)
    PUZ.append(("stone", 43, 47, -1, 2, 0))    # Auge
    # Gegner (nur Kaefer; Flieger kommen nach jedem Stein)
    o("beetle", 94, 44)
    o("beetle", 92, 32)
    o("beetle", 45, 47)
    trail(14, 32, 3)
    trail(57, 23, 3)
    trail(88, 29, 3)
    trail(92, 44, 3)
    trail(75, 32, 3)
    o("heart", 106, 44)
    o("start", 3, 12)
    o("boss", EXIT[0], EXIT[1])
    return m[:H, :W + 2].copy(), K.obj
