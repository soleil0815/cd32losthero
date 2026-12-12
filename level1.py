"""Level 1-1 'Ruinenplanet' - Entwurf als Logik-Karte, Export als Tiled-Datei (TMX).

Logik-Kacheln:  0 leer, 1 Fels, 2 Einweg-Plattform, 3 zerstoerbare Wand (Geheimgang), 4 Metallblock
Objekte: start, beetle, goblin, drone, crystal, heart, oneup, boss
Masse: 480 x 64 Kacheln a 16 Pixel = 7680 x 1024 Pixel (24 x 4,3 Bildschirme)
"""
import os
import numpy as np

TW, TH = 480, 64
from tiles2 import *


def build():
    m = np.full((TH, TW), ROCK, np.uint8)
    obj = []
    m[30:, :152] = CAVE                     # tief unten: Hoehlenfels
    m[:, 151:] = METAL                      # rechts: Maschinenkern
    m[:, 222:342] = CAVE                    # Akt 4: organische Tiefe

    def carve(x0, y0, x1, y1, v=EMPTY):     # inklusive
        m[y0:y1 + 1, x0:x1 + 1] = v

    def plat(x0, x1, row):
        m[row, x0:x1 + 1] = PLAT

    def o(kind, tx, ty):
        obj.append((kind, tx, ty))

    def trail(x0, row, n=3, step=1):        # Kristallspur als Wegweiser
        for i in range(n):
            o("crystal", x0 + i * step, row)

    # ================= AKT 1: Ruinen an der Oberflaeche (x 0..73) =================
    surf = {}
    for x in range(0, 74):
        if 14 <= x <= 19: r = 20
        elif 40 <= x <= 41 or 46 <= x <= 47: r = 20
        elif 42 <= x <= 45: r = 18
        else: r = 22
        surf[x] = r
        m[:r, x] = EMPTY
    carve(24, 22, 26, 23); carve(24, 23, 26, 23, SPIKE)          # Stachelgrube 1 (2 tief)
    carve(59, 22, 62, 24); carve(59, 24, 62, 24, SPIKE)          # Stachelgrube 2 (3 tief)
    plat(7, 10, 18); trail(8, 18, 2)
    plat(29, 34, 18); trail(30, 18, 4)
    plat(36, 38, 15); o("heart", 37, 15)
    plat(50, 54, 18); trail(51, 18, 3)
    plat(60, 61, 20)
    trail(15, 19, 3); trail(43, 17, 2); trail(59, 18, 4)
    for px, hgt in ((11, 4), (21, 3), (32, 5), (35, 3), (49, 4), (56, 5), (64, 3)):
        r = surf[px]
        carve(px, r - hgt, px, r - 1, PILLAR)
    m[21, 5] = SIGN_R; m[21, 65] = SIGN_D
    # ---- Himmelsweg: Plattformkette hoch ueber den Ruinen, fuehrt zurueck auf den Boden ----
    for (x0, x1, r) in [(22, 24, 15), (26, 28, 12), (40, 43, 11), (45, 48, 8), (51, 54, 6), (57, 60, 9), (62, 64, 13)]:
        plat(x0, x1, r)
    trail(26, 11, 3); trail(40, 10, 4); trail(45, 7, 4); trail(57, 8, 4); trail(62, 12, 3)
    o("oneup", 52, 6); o("heart", 54, 6)
    for (x, r) in [(31, 8), (32, 8), (33, 8), (36, 11), (37, 11), (50, 2), (51, 2), (52, 2)]:   # schwebende Bonusbloecke
        m[r, x] = CRATE
    # ---- Ruinenkeller unter dem Boden: rein durch den Schacht bei x 30, raus bei x 38 ----
    carve(28, 25, 40, 30)
    carve(30, 22, 31, 24); carve(38, 22, 39, 24)
    m[30:31, 35] = ROCK; m[29:31, 36] = ROCK; m[28:31, 37] = ROCK   # Treppe zum Ausgang - klar erkennbar
    plat(38, 39, 26); plat(38, 39, 24); plat(38, 39, 22)        # Ausgang: Plattform buendig im Boden, kein Loch im Hauptweg
    trail(32, 30, 4); o("weapon", 31, 28); o("heart", 29, 30)
    for (x, r) in [(30, 27), (31, 26), (32, 27)]:
        m[r, x] = CRATE
    # ======================================================================
    # 0.52: Die Hoehle als Erkundungslevel. Drei Ebenen ueber die ganze Laenge:
    #   OBEN  (Boden Zeile 20, im Freien 8/10)  MITTE (Boden 38)  TIEF (Boden 58)
    # verbunden durch Schaechte, Loecher und Hallen. Alle Wege fuehren zur Arena.
    # ======================================================================
    U, MF, LF = 20, 38, 58

    def shaft(x0, x1, y0, y1, ptop=None):
        """Schacht x0..x1, offen y0..y1-1, Boden y1. Plattformen alle 3 Zeilen, versetzt."""
        carve(x0, y0, x1, y1 - 1)
        w = x1 - x0 + 1
        ptop = y0 + 3 if ptop is None else ptop
        k = 0
        r = y1 - 3
        while r >= ptop:
            if w <= 8:
                if k % 2 == 0: a_, b_ = x0, x0 + 2
                else: a_, b_ = x1 - 2, x1
            else:
                mid = (x0 + x1) // 2
                a_, b_ = ((x0, x0 + 4), (mid - 2, mid + 3), (x1 - 4, x1), (mid - 2, mid + 3))[k % 4]
            plat(a_, b_, r)
            if k % 2 == 0:
                o("crystal", (a_ + b_) // 2, r)
            k += 1; r -= 3

    def steps(x0, x1, rows, alt=None):
        """Plattform-Treppe: abwechselnd bei x0.. und alt.."""
        for i, r in enumerate(rows):
            if alt is not None and i % 2:
                plat(alt, alt + (x1 - x0), r)
            else:
                plat(x0, x1, r)

    def pit(x0, x1, floor):
        carve(x0, floor, x1, floor + 1); m[floor + 1, x0:x1 + 1] = SPIKE

    # ---------------- SEKTOR A: unter den Ruinen ----------------
    m[:8, 74:151] = EMPTY                                       # Bergruecken im Freien (Boden Zeile 8)
    m[:10, 151:205] = EMPTY                                     # Dach des Maschinenkerns (Boden Zeile 10)
    plat(64, 66, 7); plat(69, 71, 9); o("crystal", 65, 7)       # Himmelsweg fuehrt jetzt auf den Berg
    # Wurzelgang: vom Ruinenkeller nach rechts zum grossen Schacht
    carve(41, 28, 44, 30); carve(45, 28, 66, 37)
    steps(45, 47, (35, 32))
    m[36:38, 52:56] = ROCK; m[28:31, 57:60] = ROCK
    trail(48, 37, 3, 2); o("heart", 54, 35)
    # Geheimkammer hinter Kristallwand am Schacht
    carve(58, 42, 65, 46); carve(66, 44, 66, 46, 23)      # 0.163 (soleil0815): rissige Felswand statt blauer Kristallwand
    o("oneup", 60, 46); o("heart", 62, 46); trail(63, 46, 2)
    # Wurzelgrotte tief unter dem Start
    carve(6, 49, 66, 57)
    m[55:58, 20:26] = CAVE; m[53:58, 26:31] = CAVE; m[55:58, 31:35] = CAVE      # Felsbuckel
    m[49:52, 38:44] = CAVE                                                      # tiefe Decke
    pit(46, 50, 58)
    plat(12, 15, 54); plat(17, 19, 51); trail(12, 53, 3)
    m[53:58, 2:7] = m[52, 4]; carve(3, 55, 5, 57, FAKE); carve(6, 55, 6, 57, HIDDEN)   # 0.86: geheimer Raum hinter Felswand (Schatz erscheint beim Betreten)
    trail(36, 57, 4, 2); trail(54, 57, 4, 2); o("heart", 28, 52)
    # grosser Schacht: Oberflaeche -> Mitte -> Tiefe
    shaft(67, 73, 0, LF, ptop=22)

    # ---------------- SEKTOR B: Kristallberg ----------------
    # Bergruecken (oben, im Freien)
    m[6:8, 84:92] = ROCK; m[4:8, 96:104] = ROCK; m[6:8, 108:114] = ROCK; m[5:8, 140:146] = ROCK
    trail(86, 5, 3, 2); trail(98, 3, 3, 2); trail(116, 7, 4, 2); o("heart", 142, 4)
    # Mitte: Eingangsstollen, Kristallsee, Stollen, grosse Halle, Stollen
    carve(74, 30, 90, 37)
    carve(91, 24, 112, 45); m[45, 91:113] = SPIKE
    plat(91, 93, 38); plat(96, 99, 36); plat(102, 105, 38); plat(108, 112, 38)
    plat(93, 95, 41); plat(100, 102, 42); plat(106, 108, 41)                    # Rettung aus dem See
    plat(91, 93, 34); plat(96, 103, 30); plat(106, 109, 33)
    trail(97, 29, 4, 2); o("heart", 101, 29); trail(96, 35, 3); trail(103, 37, 2)
    carve(113, 30, 120, 37)
    carve(121, 22, 135, 37)
    plat(122, 125, 34); plat(130, 134, 31); plat(123, 126, 28); plat(130, 134, 25)
    trail(122, 33, 3); trail(131, 30, 3); trail(123, 27, 3)
    carve(136, 22, 141, 26); o("oneup", 139, 26); trail(137, 26, 2)             # Nische oben rechts
    carve(136, 30, 150, 37)
    # Kamin: Halle <-> Bergruecken
    carve(127, 8, 132, 21)
    plat(127, 129, 22); plat(130, 132, 19); plat(127, 129, 16); plat(130, 132, 13); plat(127, 129, 10)
    o("crystal", 131, 18); o("crystal", 128, 15)
    # Tiefe: Kristallgrotte
    carve(74, 50, 150, 57)
    m[55:58, 82:90] = CAVE; m[50:53, 100:110] = CAVE; m[54:58, 122:128] = CAVE; m[50:52, 130:138] = CAVE
    pit(94, 98, 58); pit(112, 115, 58)
    plat(92, 94, 54); plat(99, 101, 54)
    trail(84, 54, 3); trail(104, 57, 4, 2); trail(123, 53, 3); o("weapon", 119, 57); o("heart", 136, 57)
    carve(116, 38, 117, 49)                                                     # Loch Mitte -> Tiefe
    carve(143, 39, 147, 49)                                                     # Aufstieg Tiefe -> Mitte
    plat(143, 147, 38); steps(143, 145, (55, 52, 49, 46, 43, 41), alt=145)
    m[37, 76] = SIGN_R; m[37, 114] = SIGN_D; m[57, 141] = SIGN_U

    # ---------------- SEKTOR C: Maschinenkern ----------------
    carve(151, 30, 170, 37); carve(187, 30, 221, 37)                            # Mitte
    carve(151, 50, 170, 57); carve(187, 50, 221, 57)                            # Tiefe: Kuehlkanal
    m[50:53, 194:204] = METAL; m[55:58, 208:214] = METAL
    carve(187, 14, 204, 19)                                                     # oberer Gang
    carve(198, 38, 212, 49)                                                     # Pumpenhalle: Mitte und Tiefe verschmelzen
    plat(198, 200, 38); plat(204, 206, 38); plat(210, 212, 38)
    steps(203, 205, (55, 52, 49, 46, 43, 41), alt=206)
    o("heart", 205, 45)
    m[:20, 205:222] = EMPTY                                                     # Dachbruecke im Freien
    shaft(171, 186, 11, LF, ptop=13)                                            # Reaktorschacht ueber alle Ebenen
    plat(176, 181, 10); m[10, 184:186] = EMPTY                                  # Dachluke + Einstiegsloch
    carve(153, 22, 170, 26); plat(171, 173, 27)                                 # Wartungsraum
    trail(156, 26, 5, 2); o("heart", 154, 26); o("oneup", 153, 24)
    for (x, r) in [(160, 26), (161, 26), (161, 25), (165, 26)]:
        m[r, x] = CRATE
    trail(192, 19, 4, 2); trail(208, 19, 4, 3); trail(156, 9, 4, 3); trail(190, 9, 4, 3)
    trail(154, 37, 4, 3); trail(192, 37, 5, 3); trail(154, 57, 4, 3); trail(206, 54, 3)
    o("heart", 199, 57)
    m[37, 168] = SIGN_U; m[19, 189] = SIGN_R

    # ---------------- SEKTOR D: die grosse Kaverne ----------------
    carve(222, 8, 236, 19); carve(222, 30, 236, 37); carve(222, 50, 236, 57)
    shaft(237, 243, 8, LF, ptop=11)
    for (a_, b_) in ((12, 19), (30, 37), (50, 57)):
        carve(244, a_, 246, b_)
    carve(247, 10, 312, 57)                                                     # eine einzige riesige Halle
    for (x0, x1, r0, r1) in [(247, 261, 20, 22), (270, 284, 20, 21), (292, 312, 20, 22),     # obere Simse
                             (247, 257, 38, 40), (264, 276, 38, 41), (283, 295, 38, 40), (302, 312, 38, 40),  # Terrassen
                             (266, 269, 10, 15), (288, 290, 10, 14), (300, 303, 10, 13),     # Wucherungen von der Decke
                             (268, 272, 54, 57), (296, 300, 55, 57)]:                        # Buckel am Grund
        m[r0:r1 + 1, x0:x1 + 1] = CAVE
    m[38, 258:264] = CAVE                                                       # morsche Bruecke (stuerzt ein, Ereignis)
    plat(264, 267, 18); plat(286, 289, 18)                                      # Bruecken oben
    plat(259, 261, 36); plat(278, 280, 36); plat(297, 300, 36)                  # Bruecken Mitte
    steps(259, 261, (55, 52, 49, 46, 43, 41), alt=262)                          # Grund <-> Terrassen
    steps(304, 306, (55, 52, 49, 46, 43, 41), alt=307)
    steps(277, 279, (33, 30, 27, 24, 22), alt=280)                              # Terrassen <-> Simse
    steps(296, 298, (33, 30, 27, 24), alt=299); plat(297, 299, 22)
    pit(250, 254, 58); pit(276, 280, 58); pit(288, 291, 58)
    for px in (263, 281, 301):
        carve(px, 42, px, 57, PILLAR)
    trail(249, 19, 4, 2); trail(272, 19, 5, 2); trail(294, 19, 6, 2)
    trail(249, 37, 4, 2); trail(266, 37, 5, 2); trail(285, 37, 5, 2)
    trail(256, 57, 2, 2); trail(283, 57, 2); trail(308, 57, 2)
    o("heart", 270, 53); o("weapon", 279, 21); o("oneup", 298, 54); o("heart", 310, 19)
    # Ausgaenge nach rechts auf drei Hoehen
    carve(313, 12, 341, 19); carve(313, 30, 341, 37); carve(313, 50, 341, 57)
    carve(318, 42, 330, 47); carve(314, 42, 317, 49); steps(314, 315, (54, 51, 48, 45), alt=316)          # Kammer ueber dem tiefen Gang
    o("oneup", 328, 47); o("heart", 326, 47); trail(320, 47, 3)
    m[19, 225] = SIGN_R; m[57, 334] = SIGN_R

    # ---------------- SEKTOR E: die Fabrik ----------------
    carve(342, 12, 428, 19); carve(342, 30, 428, 37); carve(342, 50, 428, 57)
    # Presshalle: Mitte und Tiefe verschmelzen
    carve(350, 38, 372, 49)
    plat(350, 353, 38); m[38, 356:360] = METAL; plat(363, 366, 38); plat(369, 372, 38)
    steps(350, 352, (55, 52, 49, 47, 44, 41))
    steps(370, 372, (55, 52, 49, 46, 43, 41))
    plat(359, 363, 46); o("heart", 361, 46)
    carve(343, 41, 348, 46); carve(349, 44, 349, 46, 23)                        # Tresor hinter rissiger Felswand (0.163, vorher Kristallwand)
    o("weapon", 345, 46); o("oneup", 344, 46)
    # Reaktor 2 ueber alle Ebenen
    shaft(381, 396, 12, LF, ptop=15)
    # Turbinenhalle: Oben und Mitte verschmelzen
    carve(402, 20, 424, 29)
    plat(402, 405, 20); plat(409, 412, 20); plat(416, 419, 20); plat(422, 424, 20)
    steps(413, 415, (34, 31, 28, 25, 22), alt=418)
    o("heart", 414, 21)
    # Endschacht: alles laeuft zusammen, oben geht es hinaus
    shaft(429, 440, 12, LF, ptop=15)
    m[:24, 441:462] = EMPTY                                                     # hinaus ins Freie, Boden Zeile 24
    m[19, 400] = SIGN_R; m[37, 425] = SIGN_U; m[57, 425] = SIGN_U
    trail(346, 19, 6, 3); trail(346, 37, 1); trail(400, 37, 1); trail(344, 57, 2, 3); trail(374, 57, 2, 3)
    trail(400, 57, 6, 3); trail(445, 23, 4, 3); trail(398, 19, 1)

    # ================= Boss-Arena =================
    m[:24, 462:] = EMPTY
    m[24:, 462:] = METAL
    m[:, 478:] = METAL
    # 0.66: flache Arena ohne Podest - der Skorpion schickt Bodenwellen (springen) und schlaegt mit dem Fangarm

    # ================= Bonuskisten (aufschiessen!) =================
    for (x, r) in [(13, 21), (20, 17), (21, 17), (27, 21), (48, 21),
                   (50, 37), (62, 37), (63, 37), (63, 36), (16, 57), (40, 57), (41, 57), (41, 56), (60, 57),
                   (80, 37), (81, 37), (81, 36), (118, 37), (146, 37), (78, 57), (79, 57), (108, 57), (132, 57), (133, 57), (133, 56),
                   (90, 7), (120, 7), (121, 7), (136, 7),
                   (160, 37), (161, 37), (196, 37), (197, 37), (197, 36), (216, 37), (162, 57), (190, 57), (218, 57), (219, 57),
                   (164, 9), (165, 9), (198, 9), (190, 19), (191, 19), (206, 19),
                   (228, 19), (229, 19), (229, 18), (230, 37), (228, 57), (229, 57),
                   (254, 19), (306, 19), (307, 19), (272, 37), (290, 37), (308, 37), (258, 57), (285, 57), (310, 57),
                   (320, 19), (334, 19), (335, 19), (324, 37), (336, 37), (322, 57), (338, 57),
                   (356, 19), (357, 19), (357, 18), (372, 19), (346, 37), (376, 37), (346, 57), (376, 57), (377, 57),
                   (400, 19), (426, 19), (410, 37), (411, 37), (420, 37), (404, 57), (405, 57), (405, 56), (422, 57)]:
        if m[r, x] == EMPTY and m[r + 1, x] != EMPTY:
            m[r, x] = CRATE

    # ================= Deko =================
    def hsh(x, y, k):
        return (x * 73856093 ^ y * 19349663 ^ k * 83492791) & 0xffff
    for y in range(1, TH - 1):
        for x in range(1, TW - 1):
            if m[y, x] != EMPTY:
                continue
            below, above = m[y + 1, x], m[y - 1, x]
            if below == ROCK and hsh(x, y, 1) % 100 < 40:
                m[y, x] = GRASS
            elif below == CAVE and hsh(x, y, 2) % 100 < 18:
                m[y, x] = CRYS
            elif above in (CAVE, ROCK) and y > 24 and hsh(x, y, 3) % 100 < 30:
                m[y, x] = STAL
            elif above == METAL and (151 <= x <= 221 or 342 <= x <= 440):
                m[y, x] = PIPE
    for y in range(2, TH - 1):
        for x in list(range(151, 222)) + list(range(342, 441)):
            if m[y, x] == EMPTY and m[y - 1, x] == PIPE and x % 6 == 3:
                m[y, x] = LAMP
    for gx, y0_, y1_ in ((173, 12, 58), (184, 12, 58), (383, 13, 58), (394, 13, 58), (431, 13, 58), (438, 13, 58)):
        for y in range(y0_, y1_):
            if m[y, gx] == EMPTY:
                m[y, gx] = GIRDER

    # ================= Gegner =================
    for (k, x, r) in [
        # Akt 1: Ruinen
        ("hopper", 33, 30), ("beetle", 36, 30), ("drone", 46, 5), ("drone", 58, 6),
        ("beetle", 12, 21), ("goblin", 17, 19), ("beetle", 22, 21), ("drone", 26, 15),
        ("goblin", 30, 21), ("turret", 38, 21), ("beetle", 36, 21), ("hopper", 44, 17),
        ("drone", 46, 12), ("goblin", 50, 21), ("beetle", 53, 21), ("turret", 57, 21),
        ("drone", 61, 14), ("goblin", 64, 21),
    ]:
        o(k, x, r)

    def pop(x0, x1, floor, kinds, every=5, air=0):
        """Bodengegner in festem Abstand, dazwischen ab und zu ein Flieger"""
        i = 0
        for x in range(x0, x1 + 1, every):
            k = kinds[(i + hsh(x, floor, 7) % 2) % len(kinds)]
            xx = x + hsh(x, floor, 8) % 2
            if m[floor - 1, xx] in (EMPTY, GRASS, CRYS, STAL, PIPE, LAMP, GIRDER) and m[floor, xx] in (ROCK, METAL, CAVE):
                o(k, xx, floor - 1)
            if air and i % air == air - 1:
                o("drone", x + 2, floor - 5)
            i += 1

    G1 = ("beetle", "hopper", "goblin"); G2 = ("goblin", "turret", "beetle", "hopper"); G3 = ("turret", "goblin", "turret", "beetle")
    # Sektor A unten
    pop(50, 64, 38, G1, 6); pop(10, 62, 58, G1, 7, air=3); o("drone", 70, 34); o("drone", 70, 48)
    # Sektor B
    pop(84, 148, 8, ("turret", "hopper", "goblin"), 9, air=2)                       # Bergruecken
    pop(77, 88, 38, G1, 5); pop(114, 120, 38, G1, 4); pop(122, 134, 38, G2, 5, air=2); pop(137, 141, 38, G2, 4)
    o("drone", 95, 33); o("drone", 104, 31); o("drone", 99, 26); o("turret", 132, 30); o("drone", 129, 14)
    pop(77, 140, 58, G1, 6, air=3)
    # Sektor C
    pop(156, 202, 10, G3, 9, air=2)                                                 # Dach
    pop(154, 168, 38, G3, 5); pop(189, 219, 38, G2, 5, air=3)
    pop(154, 168, 58, G3, 5); pop(189, 219, 58, G2, 6, air=3)
    pop(192, 202, 20, G2, 5); pop(208, 218, 20, G2, 5, air=2)
    for (x, r) in ((178, 50), (176, 41), (180, 32), (178, 23), (181, 15)):
        o("drone", x, r)
    o("turret", 177, 51); o("turret", 183, 36); o("turret", 174, 27); o("goblin", 158, 26); o("turret", 163, 26)
    # Sektor D
    pop(224, 234, 20, G2, 5); pop(224, 234, 38, G1, 5); pop(224, 234, 58, G1, 5)
    o("drone", 240, 16); o("drone", 240, 34); o("drone", 240, 52)
    pop(249, 259, 20, G2, 5); pop(272, 282, 20, G2, 5); pop(294, 310, 20, G2, 5)
    pop(249, 255, 38, G1, 4); pop(266, 274, 38, G2, 4); pop(285, 293, 38, G1, 4); pop(304, 310, 38, G2, 4)
    pop(256, 310, 58, G1, 7)
    for (x, r) in ((258, 14), (275, 13), (294, 14), (262, 28), (286, 30), (300, 28), (272, 47), (292, 46), (308, 47)):
        o("drone", x, r)
    pop(316, 338, 20, G2, 6, air=2); pop(316, 338, 38, G1, 6, air=2); pop(320, 338, 58, G1, 6)
    # Sektor E
    pop(346, 378, 20, G3, 6, air=3); pop(343, 348, 38, G3, 5); pop(374, 378, 38, G3, 4); pop(344, 378, 58, G2, 6)
    o("drone", 358, 44); o("drone", 366, 42); o("drone", 361, 33); o("turret", 361, 45)
    for (x, r) in ((388, 50), (386, 41), (390, 32), (388, 23), (391, 16)):
        o("drone", x, r)
    o("turret", 387, 51); o("turret", 393, 36); o("turret", 384, 27)
    pop(398, 400, 20, G3, 2); pop(398, 426, 38, G3, 6); pop(398, 426, 58, G2, 6, air=3)
    o("drone", 408, 25); o("drone", 420, 27); o("turret", 410, 19); o("turret", 417, 19); o("goblin", 426, 19)
    for (x, r) in ((434, 50), (435, 38), (434, 26), (435, 17)):
        o("drone", x, r)
    o("drone", 446, 15); o("drone", 452, 12); o("goblin", 450, 23); o("hopper", 456, 23)
    o("start", 3, 21)
    o("boss", 470, 23)
    # 0.89b (soleil0815: "Klasse statt Masse", "jedes Level eigene Gegner"): die Hoehle gehoert den Kreaturen -
    # Kaefer, Springer, Bio-Drohnen und Schwaerme (dazu wenige Wandgeschuetze). Die Wachroboter kommen erst in der
    # Giesserei. Und weniger Bodengegner: jeder dritte faellt weg - dafuer zaehlt jeder einzelne.
    _out, _n, _cnt = [], 0, {}
    for e_ in obj:
        k_ = e_[0]
        if k_ == "goblin":
            k_ = "hopper" if e_[1] % 2 else "beetle"
            e_ = (k_,) + tuple(e_[1:])
        if k_ in ("beetle", "hopper"):
            _n += 1
            if _n % 3 == 0:
                continue
        if k_ in ("drone", "turret"):
            _cnt[k_] = _cnt.get(k_, 0) + 1
            if _cnt[k_] % (3 if k_ == "drone" else 2) == 0:
                continue
        _out.append(e_)
    obj[:] = _out
    return m, obj


def export_tmx(m, obj, path):
    rows = [",".join(str(int(v) + 1) for v in row) for row in m]
    data = ",\n".join(rows)
    objs = []
    for i, (k, tx, ty) in enumerate(obj):
        objs.append(f'  <object id="{i + 1}" name="{k}" type="{k}" x="{tx * 16}" y="{ty * 16}"><point/></object>')
    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<map version="1.10" tiledversion="1.10.2" orientation="orthogonal" renderorder="right-down" width="{TW}" height="{TH}" tilewidth="16" tileheight="16" infinite="0" nextlayerid="3" nextobjectid="{len(obj) + 1}">
 <tileset firstgid="1" name="logik" tilewidth="16" tileheight="16" tilecount="18" columns="18">
  <image source="logik.png" width="288" height="16"/>
 </tileset>
 <layer id="1" name="terrain" width="{TW}" height="{TH}">
  <data encoding="csv">
{data}
</data>
 </layer>
 <objectgroup id="2" name="objekte">
{chr(10).join(objs)}
 </objectgroup>
</map>
'''
    open(path, "w").write(xml)


def read_tmx(path):
    import xml.etree.ElementTree as ET
    root = ET.parse(path).getroot()
    w, h = int(root.get("width")), int(root.get("height"))
    data = root.find("layer/data").text
    vals = [int(v) - 1 for v in data.replace("\n", "").split(",") if v.strip()]
    m = np.array(vals, np.uint8).reshape(h, w)
    obj = []
    for o in root.iter("object"):
        obj.append((o.get("type") or o.get("name"), int(float(o.get("x"))) // 16, int(float(o.get("y"))) // 16))
    return m, obj


if __name__ == "__main__":
    from PIL import Image
    here = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(f"{here}/levels", exist_ok=True)
    m, obj = build()
    export_tmx(m, obj, f"{here}/levels/level1.tmx")
    pal = np.array([(40, 30, 60), (130, 80, 60), (230, 200, 60), (90, 220, 240), (150, 150, 170), (70, 80, 120),
                    (255, 60, 60), (200, 170, 130), (60, 160, 80), (120, 230, 255), (255, 150, 40), (255, 150, 40),
                    (255, 150, 40), (110, 120, 150), (255, 230, 120), (90, 100, 130), (120, 130, 160), (255, 200, 0)], np.uint8)
    Image.fromarray(np.repeat(np.repeat(pal[None], 16, 0), 16, 1)).save(f"{here}/levels/logik.png")
    img = pal[m]
    im = Image.fromarray(img).resize((TW * 6, TH * 6), Image.NEAREST)
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    col = {"beetle": (255, 120, 0), "goblin": (60, 255, 60), "drone": (255, 60, 60), "crystal": (120, 220, 255),
           "heart": (255, 90, 140), "oneup": (255, 255, 255), "start": (255, 255, 0), "boss": (255, 0, 255),
           "turret": (255, 255, 120), "hopper": (0, 200, 120)}
    for k, tx, ty in obj:
        d.rectangle([tx * 6, ty * 6, tx * 6 + 5, ty * 6 + 5], fill=col.get(k, (255, 255, 255)))
    im.save(f"{here}/build/preview_map.png")
    print(len(obj), "Objekte")
