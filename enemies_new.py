"""Neue Gegner im Zielstil (klobig, klare Farbflaechen, dunkle Kontur), Palette mock.FG Index 1..15:
1 Kontur, 2-6 Rost/Orange/Hellgold, 7-8 Tuerkis, 9-12 Stahl bis Weiss, 13 Rot, 14 Gelb, 15 Cyan.

tank(f)    32x24, 4 Bilder: Kettenpanzer mit Kuppelturm und Kanone, blickt nach LINKS (ersetzt den Kaefer)
spider(f)  32x24, 2 Bilder: Spinnenroboter, 0 = geduckt am Boden, 1 = gestreckt im Sprung (ersetzt den Huepfer)
"""
import numpy as np

W, H = 32, 24


def _line(a, x0, y0, x1, y1, c, r=1):
    n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t
        for dy in range(-r + 1, r):
            for dx in range(-r + 1, r):
                xx, yy = int(round(x)) + dx, int(round(y)) + dy
                if 0 <= xx < W and 0 <= yy < H:
                    a[yy, xx] = c


def _fill(a, fn, ramp, light=(-0.5, -0.8)):
    """fn(x, y) -> True innerhalb der Form; Schattierung von oben links, harte Stufen"""
    ys, xs = np.mgrid[0:H, 0:W]
    m = np.vectorize(fn)(xs + 0.5, ys + 0.5)
    if not m.any():
        return m
    yy = ys[m]; xx = xs[m]
    y0, y1, x0, x1 = yy.min(), yy.max(), xx.min(), xx.max()
    t = ((ys - y0) / max(1, y1 - y0)) * 0.75 + ((xs - x0) / max(1, x1 - x0)) * 0.25
    k = np.clip((t * len(ramp)).astype(int), 0, len(ramp) - 1)
    a[m] = np.array(ramp)[::-1][len(ramp) - 1 - k][m] if False else np.array(ramp)[k][m]
    return m


def _outline(a):
    o = a.copy()
    f = a > 0
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nb = np.roll(np.roll(f, dy, 0), dx, 1)
        if dy == 1: nb[0, :] = False
        if dy == -1: nb[-1, :] = False
        if dx == 1: nb[:, 0] = False
        if dx == -1: nb[:, -1] = False
        o[(~f) & nb] = 1
    return o


def tank(f=0):
    a = np.zeros((H, W), np.uint8)
    # Kanone (Stahl), Muendung links
    a[6:9, 2:14] = 10; a[6, 2:14] = 11; a[8, 2:14] = 9
    a[5:10, 1:4] = 10; a[5, 1:4] = 12; a[9, 1:4] = 9; a[6:9, 0] = 1
    a[6:9, 8:10] = 9
    # Turmkuppel (Rost bis Hellgold)
    _fill(a, lambda x, y: ((x - 17.5) / 7.2) ** 2 + ((y - 9.5) / 6.4) ** 2 <= 1 and y < 10.5, (6, 5, 4, 3))
    a[4, 14:19] = 6; a[5, 12:14] = 6                      # Glanzkante
    a[7:9, 11:16] = 1; a[7, 12:15] = 13; a[7, 13] = 14    # Sehschlitz mit rotem Auge
    a[2:4, 22] = 9; a[1, 22] = 13 if f % 2 else 14         # Antenne mit Blinklicht
    a[5:8, 21:23] = 3
    # Wanne
    for y in range(10, 16):
        k = y - 10
        x0, x1 = 5 - min(k, 2), 28 + min(k, 1)
        a[y, x0:x1] = (5, 4, 4, 3, 3, 2)[k]
    a[10, 5:28] = 6
    for x in (7, 13, 19, 25):                              # Nieten
        a[12, x] = 2
    for x in range(4, 29):                                 # Warnstreifen an der Schuerze
        a[14, x] = 14 if ((x + f) // 2) % 2 == 0 else 1
    a[15, 3:29] = 2
    # Kette: Stahlband mit drei Laufrollen, Glieder wandern
    for y in range(16, 23):
        k = y - 16
        inset = (2, 1, 0, 0, 0, 1, 2)[k]
        a[y, 2 + inset:30 - inset] = 9
    a[16, 4:28] = 10
    for cx in (7, 16, 25):
        for y in range(17, 22):
            for x in range(cx - 2, cx + 3):
                d = abs(x - cx) + abs(y - 19)
                if d <= 2:
                    a[y, x] = 11 if d == 2 else 10 if d == 1 else 1
        a[18, cx - 1] = 12
    for x in range(3, 29):
        if (x + f) % 4 == 0:
            a[16, x] = 1; a[22, x] = 1
    a[22, 4:28] = np.where(a[22, 4:28] == 9, 1, a[22, 4:28])
    for x in range(4, 28):
        if (x + f) % 4 == 2:
            a[22, x] = 10
    return _outline(a)


def spider(f=0):
    a = np.zeros((H, W), np.uint8)
    jump = f % 2 == 1
    by = 8 if not jump else 6                              # Rumpfmitte
    # Beine: Huefte -> Knie -> Fuss (hinten zuerst, damit der Rumpf darueber liegt)
    if not jump:
        legs = [((11, by + 1), (4, 3), (2, 22)), ((13, by + 2), (8, 6), (8, 22)),
                ((19, by + 2), (24, 6), (24, 22)), ((21, by + 1), (28, 3), (30, 22))]
    else:
        legs = [((11, by + 2), (5, 10), (4, 22)), ((13, by + 3), (10, 13), (11, 23)),
                ((19, by + 3), (22, 13), (21, 23)), ((21, by + 2), (27, 10), (28, 22))]
    for (h_, k_, ft) in legs:
        _line(a, h_[0], h_[1], k_[0], k_[1], 10, 2)
        _line(a, k_[0], k_[1], ft[0], ft[1], 9, 2)
        _line(a, k_[0], k_[1] , ft[0], ft[1] - 3, 10, 1)
        a[k_[1]:k_[1] + 2, k_[0]:k_[0] + 2] = 8; a[k_[1], k_[0]] = 15        # Gelenk
        a[ft[1] - 1:ft[1] + 1, max(0, ft[0] - 1):ft[0] + 2] = 11             # Fuss
    # Rumpf: gepanzerte Linse
    _fill(a, lambda x, y: ((x - 16) / 8.4) ** 2 + ((y - by - 0.5) / 5.6) ** 2 <= 1, (12, 11, 10, 10, 9))
    a[by - 4, 12:19] = 12
    a[by - 3:by, 19:23] = 8; a[by - 3, 19:22] = 15                           # tuerkise Rueckenplatte
    a[by + 3, 10:23] = 9
    # grosses Auge vorn links
    for y in range(by - 2, by + 3):
        for x in range(8, 14):
            d = ((x - 10.5) / 2.8) ** 2 + ((y - by) / 2.4) ** 2
            if d <= 1.0:
                a[y, x] = 1 if d > 0.72 else 13
    a[by - 1, 10] = 14; a[by, 10] = 14; a[by - 1, 9] = 12
    a[by + 4, 12:15] = 1; a[by + 5, 12] = 9; a[by + 5, 14] = 9               # Kieferzangen
    a[by - 5, 16] = 9; a[by - 6, 17] = 13 if jump else 14                    # Sensor
    return _outline(a)


if __name__ == "__main__":
    from PIL import Image
    import mock
    pal = np.array([(70, 60, 100)] + [tuple(c) for c in mock.FG], np.uint8)
    S = np.zeros((H, 34 * 6), np.uint8)
    for i in range(4):
        S[:, i * 34:i * 34 + 32] = tank(i)
    for i in range(2):
        S[:, (4 + i) * 34:(4 + i) * 34 + 32] = spider(i)
    Image.fromarray(pal[S]).resize((34 * 6 * 8, H * 8), Image.NEAREST).save("/tmp/en_new.png")


# ---------------------------------------------------------------------------- 0.49: Flieger und Geschuetz im selben Stil
def _flame(a, x, y, f, ln=5):
    """Triebwerksflamme nach rechts ab (x, y), flackert"""
    n = ln + (f % 2) * 2
    for i in range(n):
        if x + i < W:
            a[y, x + i] = 12 if i < 2 else 14 if i < n - 2 else 5
            if i < n - 3:
                a[y - 1, x + i] = 14 if i < 2 else 5
                a[y + 1, x + i] = 14 if i < 2 else 5


def drone(f=0):
    """Kampfdrohne 32x24, blickt nach links: Stahlrumpf, orange Tragflaeche, rotes Sensorauge, Bordkanone"""
    a = np.zeros((H, W), np.uint8)
    bob = (0, 1, 0, -1)[f % 4]
    cy = 11 + bob
    _flame(a, 25, cy, f)
    _fill(a, lambda x, y: ((x - 14) / 11.5) ** 2 + ((y - cy) / 5.2) ** 2 <= 1, (12, 11, 10, 10, 9))      # Rumpf
    for y in range(cy - 9, cy - 3):                                                                    # Heckflosse
        a[y, 18 + (y - (cy - 9)) // 2:24] = 4 if y > cy - 8 else 5
    a[cy - 9, 20:24] = 6
    for i in range(7):                                                                                 # Tragflaeche
        a[cy + 2 + i // 2, 9 + i:22 - i // 2] = 5 if i < 2 else 4 if i < 5 else 3
    a[cy - 1:cy + 2, 3:8] = 1; a[cy - 1:cy + 1, 4:7] = 13; a[cy - 1, 4] = 14                            # Auge
    a[cy + 4:cy + 6, 1:10] = 9; a[cy + 4, 1:10] = 10; a[cy + 4:cy + 6, 0] = 12                          # Kanone
    a[cy - 4, 9:17] = 12
    a[cy, 20:24] = 8; a[cy, 21] = 15                                                                   # Duesenring
    return _outline(a)


def swarm(f=0):
    """Schwarmjaeger 32x24: tuerkise Panzerkapsel mit gelbem Auge, zwei Stahlschwingen schlagen"""
    a = np.zeros((H, W), np.uint8)
    up = (0, 1, 2, 1)[f % 4]
    for i in range(9):                                                                                 # Schwingen
        yy = 11 - 2 - up * 2 - (i * (up + 1)) // 3
        a[max(0, yy):max(0, yy) + 2, 16 + i] = 11 if i < 6 else 12
        yb = 12 + 2 + up * 2 + (i * (up + 1)) // 3
        a[min(H - 2, yb):min(H - 2, yb) + 2, 16 + i] = 10 if i < 6 else 11
    _fill(a, lambda x, y: ((x - 13) / 8.5) ** 2 + ((y - 11.5) / 6.5) ** 2 <= 1, (15, 8, 8, 7, 7))
    a[6, 10:16] = 15; a[7, 8:10] = 15
    a[11:13, 14:21] = 1                                                                                # Panzerfuge
    for y in range(9, 15):
        for x in range(5, 11):
            d = ((x - 7.5) / 2.6) ** 2 + ((y - 11.5) / 2.6) ** 2
            if d <= 1:
                a[y, x] = 1 if d > 0.7 else 14
    a[11, 7] = 12
    a[16:18, 9:12] = 9; a[18, 9] = 13                                                                  # Stachel
    return _outline(a)


def dart(f=0):
    """Pfeiljaeger 32x24: rostoranger Deltafluegel mit weisser Spitze, schnell und schmal"""
    a = np.zeros((H, W), np.uint8)
    _flame(a, 24, 11, f, 6)
    for x in range(1, 25):
        half = 1 + (x - 1) * 7 // 23
        for y in range(11 - half, 12 + half):
            t = (y - (11 - half)) / max(1, 2 * half)
            a[y, x] = 6 if t < 0.2 else 5 if t < 0.45 else 4 if t < 0.75 else 3
    a[10:13, 0:4] = 12; a[11, 0:6] = 12
    a[11, 4:22] = 1; a[10, 8:14] = 15; a[10, 9:12] = 12                                                 # Mittelgrat, Kanzel
    for x in (14, 18):
        a[5 + (x - 14) // 2:8, x] = 2
        a[15:18 - (x - 14) // 2, x] = 2
    a[9:14, 23:25] = 9; a[10:13, 24] = 8
    return _outline(a)


def turret(f=0):
    """Geschuetz 32x24, Rohr nach links: Stahlsockel mit Warnstreifen, Rostkuppel, dickes Rohr, Blinklicht"""
    a = np.zeros((H, W), np.uint8)
    for y in range(17, 24):                                                                            # Sockel
        k = y - 17
        a[y, 4 - min(k, 2):28 + min(k, 2)] = (11, 10, 10, 9, 9, 9, 1)[k]
    for x in range(3, 29):
        a[20, x] = 14 if (x // 2) % 2 == 0 else 1
    a[17, 5:27] = 12
    _fill(a, lambda x, y: ((x - 17) / 8.5) ** 2 + ((y - 16) / 9.0) ** 2 <= 1 and y < 17, (6, 5, 4, 4, 3))  # Kuppel
    a[8, 14:20] = 6
    a[10:14, 2:14] = 10; a[10, 2:14] = 12; a[13, 2:14] = 9                                              # Rohr
    a[9:15, 0:3] = 10; a[9, 0:3] = 12; a[14, 0:3] = 9; a[11:13, 0] = 1
    a[10:14, 7:9] = 9
    a[12:14, 16:21] = 1; a[12, 17:20] = 13 if f % 2 == 0 else 14                                        # Sehschlitz
    a[5:7, 23] = 9; a[4, 23] = 14 if f % 2 else 13
    return _outline(a)


def trooper(f=0):
    """Kampfandroid 32x32, blickt nach LINKS, 4 Laufbilder: Stahlruestung, Rostschulter, roter Sehschlitz, Gewehr"""
    HH = 32
    a = np.zeros((HH, W), np.uint8)
    ph = f % 4
    bob = (0, 1, 0, 1)[ph]
    # Beine: vorderes und hinteres wechseln
    lx = ((12, 19), (14, 17), (19, 12), (17, 14))[ph]
    for k, x0 in enumerate(lx):
        col = (9, 10)[k]
        knee = 22 + bob
        for y in range(19 + bob, 30):
            sx = x0 + ((y - knee) // 3 if y > knee else 0) * (1 if k == 0 else -1) * (1 if ph in (0, 2) else 0)
            a[y, sx:sx + 4] = col
            a[y, sx] = col + 1 if col < 11 else col
        a[knee - 1:knee + 1, x0:x0 + 4] = 8                                    # Kniegelenk
        fx = x0 + ((29 - knee) // 3) * (1 if k == 0 else -1) * (1 if ph in (0, 2) else 0)
        a[29:31, fx - 2:fx + 4] = 1; a[29, fx - 1:fx + 3] = 11                 # Stiefel
    # Rumpf
    for y in range(9 + bob, 20 + bob):
        k = y - (9 + bob)
        x0 = 11 - (1 if 2 < k < 8 else 0)
        a[y, x0:22] = (12, 11, 11, 10, 10, 10, 10, 9, 9, 9, 9)[k]
    a[13 + bob:16 + bob, 12:17] = 1; a[14 + bob, 13:16] = 15                    # Brustlicht
    a[18 + bob, 11:22] = 3
    # Schulter
    a[8 + bob:13 + bob, 17:24] = 4; a[8 + bob, 18:23] = 6; a[12 + bob, 17:24] = 2; a[9 + bob:12 + bob, 23] = 3
    # Kopf
    for y in range(2 + bob, 9 + bob):
        k = y - (2 + bob)
        a[y, 12 - (1 if 1 < k < 6 else 0):20] = (12, 11, 11, 10, 10, 9, 9)[k]
    a[4 + bob:6 + bob, 11:17] = 1; a[4 + bob, 11:16] = 13; a[4 + bob, 12] = 14   # Sehschlitz
    a[1 + bob, 17] = 9; a[0 + bob, 17] = 13
    # Gewehr und Arm
    a[14 + bob:17 + bob, 2:14] = 9; a[14 + bob, 2:14] = 11; a[15 + bob, 0:3] = 12; a[13 + bob, 8:12] = 10
    a[13 + bob:18 + bob, 13:17] = 10; a[13 + bob, 13:17] = 11
    a[17 + bob:19 + bob, 9:12] = 9
    o = a.copy()
    fm = a > 0
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nb = np.roll(np.roll(fm, dy, 0), dx, 1)
        o[(~fm) & nb] = 1
    o[-1, :] = a[-1, :]; o[:, 0] = a[:, 0]; o[:, -1] = a[:, -1]
    return o


def siren(f=0):
    """0.65 Alarmsirene 32x24 (Gegnerart 10): Stahlsockel mit Kabel, Glaskuppel mit rotem Drehspiegel.
    Bild 0: Lichtstrahl nach links, Bild 1: Spiegel von hinten, Kuppel glimmt. Zerschiessen beendet den Alarm."""
    a = np.zeros((H, W), np.uint8)
    for y in range(18, 24):                                              # Sockel mit Fase und Nieten
        k = y - 18
        a[y, 7 - min(k, 2):25 + min(k, 2)] = (12, 11, 10, 10, 9, 1)[k]
    a[20, 8] = 12; a[20, 23] = 12; a[21, 9] = 1; a[21, 24] = 1
    a[15:18, 10:22] = 10; a[15, 10:22] = 11; a[17, 10:22] = 9           # Hals
    for x in range(11, 21, 3):
        a[16, x] = 14
    on = f % 2 == 0
    _fill(a, lambda x, y: ((x - 15.5) / 7.5) ** 2 + ((y - 14) / 9.0) ** 2 <= 1 and y < 15,
          (13, 13, 14, 13, 13) if on else (3, 13, 13, 13, 3))             # Kuppel
    a[7:9, 12:15] = 12 if on else 13                                     # Glanz
    a[9, 11] = 12 if on else 5
    if on:                                                               # Spiegel vorn, Strahlen
        a[10:14, 15:18] = 6
        for k, x in enumerate(range(0, 7)):
            a[9 - k // 3, x] = 14 if k % 2 else 13
            a[12, x] = 13
    else:
        a[10:14, 15:18] = 1
        for k, x in enumerate(range(31, 24, -1)):
            a[9 - k // 3, x] = 14 if k % 2 else 13
            a[12, x] = 13
    return _outline(a)
