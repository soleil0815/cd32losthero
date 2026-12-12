"""Stage 3 'Giesserei' - seit 0.53 als Sprung- und Kletterlevel ueber Schmelze.

Vier Abschnitte mit eigenem Charakter:
  1 Giesshalle (x 0..104): eine hohe Halle, unten Schmelzbecken, darueber Laufstege und Kranbahn
  2 Ofenhalle (x 110..236): drei Hochoefen in einem Schmelzsee - unten durch die Ofensockel,
    in der Mitte ueber die Ofendaecher, ganz oben ueber die Kranbahn
  3 Aufzugsschacht (x 238..249) ueber die ganze Hoehe
  4 Walzwerk (x 251..440): eine grosse schraege Treppenhalle, darunter der Schlackekanal
Schmelze verwendet die Stachel-Logik (Schaden + Abprall), ist also nie toedlich-unfair.
"""
import numpy as np
from tiles2 import *
from level1 import export_tmx, read_tmx  # noqa: F401
from levelkit import Kit, hsh, TW, TH


def build():
    K = Kit(ROCK)
    m = K.m
    carve, plat, o, trail, pit, steps, shaft, pop, crate = K.carve, K.plat, K.o, K.trail, K.pit, K.steps, K.shaft, K.pop, K.crate
    m[:, 110:237] = CAVE

    # ---------------- 1: Giesshalle ----------------
    carve(0, 8, 104, 51)
    m[30:52, 0:14] = ROCK                                        # Startbalkon (Boden 30)
    m[8:14, 40:58] = ROCK; m[8:12, 78:90] = ROCK                 # Deckenbloecke
    pit(22, 30, 52); plat(25, 27, 50)
    pit(40, 50, 52); plat(44, 46, 50)
    pit(62, 72, 52); plat(66, 68, 49)
    pit(84, 92, 52); plat(87, 89, 50)
    for (a, b) in ((18, 30), (36, 48), (54, 66), (72, 84), (90, 104)):      # Laufstege
        plat(a, b, 30)
    m[30, 54:67] = ROCK                                          # dieser Steg ist massiv - und bricht ein
    steps(32, 34, (49, 46, 43, 40, 37, 34, 31), alt=35)
    steps(76, 78, (49, 46, 43, 40, 37, 34, 31), alt=79)
    for (a, b) in ((22, 36), (60, 74), (92, 104)):                          # Kranbahn
        plat(a, b, 18)
    plat(40, 46, 19)
    steps(50, 52, (27, 24, 21, 18), alt=53); steps(86, 88, (27, 24, 21), alt=89)
    trail(20, 29, 4, 2); trail(38, 29, 4, 2); trail(56, 29, 4, 2); trail(24, 17, 5, 2); trail(62, 17, 5, 2)
    trail(16, 51, 2, 2); trail(34, 51, 2, 2); trail(54, 51, 3, 2); trail(96, 51, 3, 2)
    o("heart", 45, 49); o("weapon", 67, 48); o("oneup", 100, 17); o("heart", 30, 17)
    for (x, f) in ((16, 52), (36, 52), (56, 52), (57, 52), (78, 52), (98, 52), (99, 52), (8, 30)):
        crate(x, f)
    carve(105, 14, 109, 19); carve(105, 26, 109, 29); carve(105, 46, 109, 51)   # drei Durchgaenge

    # ---------------- 2: Ofenhalle ----------------
    carve(110, 6, 236, 56); m[57, 110:237] = SPIKE                              # der ganze Boden ist Schmelze
    m[52:57, 110:118] = CAVE; m[30:33, 110:116] = CAVE; m[20:23, 110:114] = CAVE   # Simse am Eingang
    for (a, b, top) in ((122, 138, 26), (158, 174, 20), (194, 210, 26)):        # die drei Hochoefen
        m[top:57, a:b + 1] = CAVE
        carve(a, 46, b, 51)                                                     # Gang durch den Sockel
        trail(a + 3, 51, 4, 3)
    for (a, b, r) in ((142, 144, 52), (148, 150, 51), (154, 156, 52), (178, 180, 52), (184, 186, 50), (190, 192, 52),
                      (214, 216, 52), (220, 222, 51), (226, 228, 52), (232, 237, 52)):   # Tritte ueber der Schmelze
        plat(a, b, r)
    for (a, b, r) in ((117, 119, 28), (142, 144, 24), (149, 151, 22), (154, 156, 21), (177, 179, 22), (184, 186, 24),
                      (190, 192, 26), (213, 215, 26), (220, 222, 25), (227, 229, 26), (233, 237, 26)):   # Mitte: von Dach zu Dach
        plat(a, b, r)
    for (a, b, r) in ((116, 120, 17), (124, 136, 15), (141, 153, 13), (176, 190, 13), (196, 208, 15), (213, 225, 13), (229, 237, 15)):
        plat(a, b, r)                                                           # Kranbahn hoch oben
    for a in (119, 139, 145, 151, 175, 181, 187, 211, 217, 223, 229):           # Rettungstritte knapp ueber der Schmelze
        plat(a, a + 2, 55)
    steps(128, 130, (23, 20, 18), alt=131); steps(164, 166, (17, 14), alt=167); steps(200, 202, (23, 20, 18), alt=203)
    carve(160, 40, 165, 43, FAKE); carve(158, 41, 159, 43, HIDDEN)              # 0.86: geheime Kammer im mittleren Ofen
    plat(150, 152, 48); plat(154, 157, 44)
    trail(126, 14, 5, 2); trail(143, 12, 5, 2); trail(178, 12, 6, 2); trail(198, 14, 5, 2); trail(215, 12, 5, 2)
    trail(124, 25, 6, 2); trail(160, 19, 6, 2); trail(196, 25, 6, 2)
    o("heart", 147, 12); o("heart", 219, 12); o("heart", 185, 49)
    for (x, f) in ((126, 26), (127, 26), (134, 26), (162, 20), (170, 20), (171, 20), (198, 26), (206, 26), (130, 52), (166, 52), (202, 52)):
        crate(x, f)

    # ---------------- 3: Aufzugsschacht ----------------
    shaft(238, 249, 6, 58, ptop=9)
    carve(237, 6, 237, 56); m[57, 237] = SPIKE
    carve(250, 8, 250, 13); carve(250, 50, 250, 55)

    # ---------------- 4: Walzwerk ----------------
    carve(251, 6, 440, 57)
    for x in range(251, 429):
        s = 56 - ((x - 251) // 14) * 3
        m[s:58, x] = ROCK
    m[20:58, 419:429] = ROCK
    for (a, b) in ((251, 262), (268, 280), (286, 298), (304, 316), (322, 334), (340, 352), (358, 370), (376, 388)):
        plat(a, b, 14)                                                          # Laufsteg unter der Decke
    for i, x in enumerate(range(270, 400, 28)):                                 # schwebende Bloecke ueber der Treppe
        s = 56 - ((x - 251) // 14) * 3
        m[s - 9:s - 7, x:x + 5] = ROCK
        trail(x + 1, s - 10, 3)
        o("turret", x + 2, s - 10)
    # Schlackekanal unter der Treppe
    carve(300, 52, 428, 57); carve(296, 47, 299, 53); steps(296, 297, (55, 52, 50), alt=298)
    for x0 in (312, 334, 356, 378, 400):
        pit(x0, x0 + 9, 58); plat(x0 + 3, x0 + 6, 56)
    trail(304, 57, 3, 2); trail(326, 57, 3, 2); trail(348, 57, 3, 2); trail(370, 57, 3, 2); trail(392, 57, 3, 2)
    o("weapon", 330, 57); o("oneup", 416, 57); o("heart", 372, 57); o("heart", 352, 57)
    carve(410, 44, 418, 48); carve(414, 49, 417, 51); steps(414, 415, (54, 51), alt=416)   # Kammer ueber dem Kanal
    o("heart", 411, 48); trail(412, 48, 2)
    trail(254, 13, 4, 2); trail(288, 13, 5, 2); trail(324, 13, 5, 2); trail(360, 13, 5, 2); o("oneup", 386, 13)
    for (x, f) in ((258, 56), (274, 53), (302, 47), (303, 47), (330, 41), (358, 35), (359, 35), (386, 29), (412, 23), (322, 58), (366, 58), (422, 58), (424, 20)):
        crate(x, f)
    shaft(429, 440, 8, 58, ptop=11)
    K.arena("stairs")

    K.pipes(4, 22, 7, 3)
    K.girders(((240, 7, 58), (247, 7, 58), (431, 9, 58), (438, 9, 58)))

    # ---------------- Gegner ----------------
    A = ("goblin", "beetle", "hopper"); B = ("turret", "goblin", "beetle", "hopper"); C = ("turret", "goblin", "turret", "beetle")
    pop(16, 100, 52, A, 6)
    for x in (22, 42, 60, 78, 96):
        o("goblin" if x % 4 else "turret", x, 29)
    for x in (28, 66, 98):
        o("turret", x, 17)
    for (x, r) in ((26, 40), (46, 38), (58, 42), (70, 24), (84, 40), (96, 24), (40, 22), (14, 20)):
        o("drone", x, r)
    pop(124, 136, 26, B, 4); pop(160, 172, 20, C, 4); pop(196, 208, 26, B, 4)
    pop(124, 136, 52, A, 5); pop(160, 172, 52, B, 5); pop(196, 208, 52, A, 5)
    for (x, r) in ((118, 40), (146, 44), (150, 30), (146, 18), (182, 44), (186, 30), (182, 18), (218, 44), (222, 32), (218, 18),
                   (130, 10), (166, 10), (202, 10), (230, 20), (112, 12)):
        o("drone", x, r)
    for x in (130, 147, 183, 202, 219):
        o("turret", x, 12)
    for (x, r) in ((243, 50), (244, 38), (243, 26), (244, 14)):
        o("drone", x, r)
    for i, x in enumerate(range(256, 416, 7)):
        s = 56 - ((x - 251) // 14) * 3
        o(("beetle", "goblin", "hopper", "goblin", "turret")[i % 5], x, s - 1)
    for (x, r) in ((266, 40), (290, 36), (310, 30), (336, 26), (362, 20), (384, 16), (404, 12), (274, 10), (318, 9), (350, 9)):
        o("drone", x, r)
    for x in (270, 306, 342, 378):
        o("turret", x, 13)
    pop(304, 426, 58, B, 7, air=3)
    for (x, r) in ((434, 50), (435, 38), (434, 26), (435, 15)):
        o("drone", x, r)
    o("drone", 446, 15); o("drone", 452, 12); o("goblin", 450, 23); o("hopper", 456, 23)
    o("start", 3, 29)
    # 0.89b: die Giesserei gehoert den Maschinen - Wachroboter, Geschuetze, Springer am Boden, in der Luft
    # keine Flieger (0.111). Weniger Bodengegner (jeder dritte faellt weg): Klasse statt Masse.
    _out, _n, _cnt = [], 0, {}
    for e_ in K.obj:
        k_ = e_[0]
        if k_ == "beetle":
            e_ = ("goblin",) + tuple(e_[1:]); k_ = "goblin"
        elif k_ == "drone":
            continue                # 0.111 (soleil0815: "das Raketenflugzeug brauchen wir dort nicht"): keine Pfeil-Jaeger
        # 0.129 (soleil0815: "der erste Abschnitt hat mehr Gegner als der zweite und dritte"): die Giesserei hatte
        # nur ein Drittel der Gegnerdichte von 1-1 (17 Gegner in 2-1) - jeder Bodengegner bleibt jetzt
        if k_ == "turret":
            _cnt[k_] = _cnt.get(k_, 0) + 1
            if _cnt[k_] % 4 == 0:
                continue
        _out.append(e_)
    K.obj[:] = _out
    return m, K.obj


if __name__ == "__main__":
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    m, obj = build()
    export_tmx(m, obj, f"{here}/levels/level3.tmx")
    print(len(obj), "Objekte")
