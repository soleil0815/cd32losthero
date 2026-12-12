"""Baukasten fuer Erkundungslevel (seit 0.53): gleiche Werkzeuge fuer alle Run-and-Gun-Level."""
import numpy as np
from tiles2 import *

TW, TH = 480, 64


def hsh(x, y, k):
    return (x * 73856093 ^ y * 19349663 ^ k * 83492791) & 0xffff


class Kit:
    def __init__(self, fill=ROCK):
        self.m = np.full((TH, TW), fill, np.uint8)
        self.obj = []

    def carve(self, x0, y0, x1, y1, v=EMPTY):
        self.m[y0:y1 + 1, x0:x1 + 1] = v

    def plat(self, x0, x1, row):
        self.m[row, x0:x1 + 1] = PLAT

    def o(self, kind, tx, ty):
        self.obj.append((kind, tx, ty))

    def trail(self, x0, row, n=3, step=1):
        for i in range(n):
            self.o("crystal", x0 + i * step, row)

    def pit(self, x0, x1, floor):
        self.carve(x0, floor, x1, floor + 1); self.m[floor + 1, x0:x1 + 1] = SPIKE

    def steps(self, x0, x1, rows, alt=None):
        for i, r in enumerate(rows):
            if alt is not None and i % 2:
                self.plat(alt, alt + (x1 - x0), r)
            else:
                self.plat(x0, x1, r)

    def shaft(self, x0, x1, y0, y1, ptop=None):
        self.carve(x0, y0, x1, y1 - 1)
        w = x1 - x0 + 1
        ptop = y0 + 3 if ptop is None else ptop
        k = 0; r = y1 - 3
        while r >= ptop:
            if w <= 8:
                a, b = (x0, x0 + 2) if k % 2 == 0 else (x1 - 2, x1)
            else:
                mid = (x0 + x1) // 2
                a, b = ((x0, x0 + 4), (mid - 2, mid + 3), (x1 - 4, x1), (mid - 2, mid + 3))[k % 4]
            self.plat(a, b, r)
            if k % 2 == 0:
                self.o("crystal", (a + b) // 2, r)
            k += 1; r -= 3

    def crate(self, x, floor, n=1):
        for i in range(n):
            if self.m[floor - 1, x + i] == EMPTY and self.m[floor, x + i] in SOLIDS:
                self.m[floor - 1, x + i] = CRATE

    def pop(self, x0, x1, floor, kinds, every=5, air=0):
        i = 0
        for x in range(x0, x1 + 1, every):
            k = kinds[(i + hsh(x, floor, 7) % 2) % len(kinds)]
            xx = x + hsh(x, floor, 8) % 2
            if self.m[floor - 1, xx] == EMPTY and self.m[floor, xx] in SOLIDS:
                self.o(k, xx, floor - 1)
            if air and i % air == air - 1:
                self.o("drone", x + 2, floor - 5)
            i += 1

    def arena(self, style="stairs"):
        """0.66: jede Arena hat ihre eigene Form (soleil0815: "das Podest wiederholt sich").
        stairs: Giesserei - zwei Stufen gegen die rollende Schmelze am Boden.
        bridge: Labor - seit 0.111 flach (kein Steg: vom Steg aus trafen die Aal-Schuesse nie)."""
        m = self.m
        m[:24, 441:462] = EMPTY
        m[:24, 462:] = EMPTY
        m[24:, 462:] = METAL
        m[:, 478:] = METAL
        if style == "stairs":                      # 0.87: links vom Boss (der 144 Pixel breite Schmelzkoloss
            m[21, 461:463] = PLAT                   # verdeckte das obere Podest - soleil0815: "eins ist verschwunden")
            m[18, 463:465] = PLAT                   # 0.104 (soleil0815: "der zweite ist weg und unsichtbar"): der Koloss
                                                    # wird ohne Maske gezeichnet und loescht, was in seinem Rechteck liegt
                                                    # (ab 80 Pixel im Arenabild = Spalte 465) - beide Podeste links davon
        # bridge (Labor): 0.111 (soleil0815: "vom Podest aus konnte ich den Aal ohne Schaden besiegen") - kein Steg mehr,
        # man muss seinen Stromschuessen ausweichen
        self.o("boss", 470, 23)

    def pipes(self, k, pct, lampmod, lampoff):
        m = self.m
        for y in range(1, TH - 1):
            for x in range(1, TW - 1):
                if m[y, x] == EMPTY and m[y - 1, x] in (ROCK, CAVE) and hsh(x, y, k) % 100 < pct:
                    m[y, x] = PIPE
        for y in range(2, TH - 1):
            for x in range(1, TW - 1):
                if m[y, x] == EMPTY and m[y - 1, x] == PIPE and x % lampmod == lampoff:
                    m[y, x] = LAMP

    def girders(self, cols):
        for gx, y0, y1 in cols:
            for y in range(y0, y1):
                if self.m[y, gx] == EMPTY:
                    self.m[y, gx] = GIRDER
