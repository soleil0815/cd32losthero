"""Stage 4 'Tiefenlabor' - seit 0.53 ein Labyrinth aus Versuchskammern.

17 x 5 Kammern (je 22 x 10 Kacheln) auf fuenf Stockwerken. Die mittlere Etage ist der
durchgehende Hauptgang; alle anderen Kammern haengen ueber Tueren, Luken und Glaswaende
(Kristallwand, zerschiessbar) daran. Sackgassen enthalten immer eine Belohnung.
Rechts sammelt ein Schacht alle Etagen und fuehrt hinauf zur Arena.
"""
import numpy as np
from tiles2 import *
from level1 import export_tmx, read_tmx  # noqa: F401
from levelkit import Kit, hsh, TW, TH

NC, NS = 17, 5
FL = (14, 26, 38, 50, 62)
SPINE = 2


def build():
    K = Kit(ROCK)
    m = K.m
    carve, plat, o, trail, steps, shaft, crate = K.carve, K.plat, K.o, K.trail, K.steps, K.shaft, K.crate
    m[40:, :] = CAVE
    rng = np.random.default_rng(11)
    X0 = lambda c: 8 + 24 * c

    # ---- Labyrinth: Hauptgang + Spannbaum + ein paar Rundwege ----
    link = set()                     # ((c, s), (c2, s2))
    for c in range(NC - 1):
        link.add(((c, SPINE), (c + 1, SPINE)))
    done = {(c, SPINE) for c in range(NC)}
    cells = [(c, s) for c in range(NC) for s in range(NS)]

    def nb(c, s):
        return [(c + dc, s + ds) for dc, ds in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= c + dc < NC and 0 <= s + ds < NS]
    while len(done) < len(cells):
        cand = [(a, b) for a in sorted(done) for b in nb(*a) if b not in done]
        a, b = cand[int(rng.integers(len(cand)))]
        link.add((min(a, b), max(a, b))); done.add(b)
    glass = set()
    extra = [(a, b) for a in cells for b in nb(*a) if a < b and (a, b) not in link]
    rng.shuffle(extra)
    for (a, b) in extra[:22]:
        link.add((a, b))
        if a[1] == b[1] and len(glass) < 9:
            glass.add((a, b))
    # 0.164n (soleil0815: "der zweite Laborabschnitt ist zu geradlinig, der Abstecher nach unten mit den zwei
    # Schiesswaenden ergibt keinen Sinn"): in 3-2 (Kammerspalten ab 12) ist der Hauptgang unterbrochen - der Weg
    # fuehrt ueber Luken durch die anderen Stockwerke. Glaswaende gibt es dort nur noch vor Kammern mit Belohnung.
    B0 = 12
    def conn(lk):
        g = {cell: [] for cell in cells}
        for (a, b) in lk:
            g[a].append(b); g[b].append(a)
        seen, st = {(0, SPINE)}, [(0, SPINE)]
        while st:
            for q in g[st.pop()]:
                if q not in seen:
                    seen.add(q); st.append(q)
        return len(seen) == len(cells)
    for c in (13, 15):
        e = ((c, SPINE), (c + 1, SPINE))
        if e in link and conn(link - {e}):
            link.discard(e); glass.discard(e)
    deg = {cell: 0 for cell in cells}
    for (a, b) in link:
        deg[a] += 1; deg[b] += 1
    for (a, b) in list(glass):
        if a[0] >= B0:
            glass.discard((a, b))
    for (a, b) in link:
        if a[0] >= B0 and a[1] == b[1] and (deg[a] == 1 or deg[b] == 1) and SPINE not in (a[1],):
            glass.add((a, b))

    # ---- Kammern ----
    for (c, s) in cells:
        x0, F = X0(c), FL[s]
        carve(x0, F - 10, x0 + 21, F - 1)
    for (c, s) in ((3, 0), (8, 3), (12, 1), (14, 3)):           # vier grosse Hallen: je 2 x 2 Kammern verschmolzen
        x0, F, F2 = X0(c), FL[s], FL[s + 1]
        carve(x0, F - 10, x0 + 45, F2 - 1)
        plat(x0, x0 + 8, F); plat(x0 + 15, x0 + 30, F); plat(x0 + 37, x0 + 45, F)
        steps(x0 + 10, x0 + 11, (F2 - 3, F2 - 6, F2 - 9), alt=x0 + 12)
        steps(x0 + 32, x0 + 33, (F2 - 3, F2 - 6, F2 - 9), alt=x0 + 34)
        plat(x0 + 19, x0 + 26, F - 5); o("heart", x0 + 22, F - 5)
    side = {}
    for (a, b) in sorted(link):
        (c, s), (c2, s2) = a, b
        if s == s2:                                             # Tuer nach rechts
            x0, F = X0(c), FL[s]
            carve(x0 + 22, F - 4, x0 + 23, F - 1, BREAK if (a, b) in glass else EMPTY)
        else:                                                   # Luke nach unten
            x0, F, F2 = X0(c), FL[s], FL[s2]
            sd = 3 if hsh(c, s, 5) % 2 else 15
            side[(c, s)] = sd
            hx = x0 + sd
            carve(hx, F, hx + 3, F + 1)
            steps(hx, hx + 1, (F2 - 3, F2 - 6, F2 - 9), alt=hx + 2)
    # ---- Einrichtung ----
    G = (("goblin", "beetle"), ("turret", "hopper"), ("goblin", "turret"), ("beetle", "hopper"), ("turret", "goblin"))
    rew = ("heart", "weapon", "oneup", "heart")
    nrew = 0
    for (c, s) in cells:
        x0, F = X0(c), FL[s]
        t = hsh(c, s, 1) % 6
        mx = x0 + 9
        if t == 1:
            m[F - 3:F, mx:mx + 4] = m[F, mx]                    # Sockel
            trail(mx + 1, F - 3, 2)
        elif t == 2:
            plat(mx, mx + 3, F - 4); trail(mx, F - 4, 4)
        elif t == 3:
            plat(mx - 1, mx + 1, F - 3); plat(mx + 2, mx + 4, F - 6); trail(mx + 2, F - 6, 3)
        elif t == 4:
            m[F - 10:F - 6, mx - 1:mx + 5] = m[F, mx]           # haengender Block
            trail(mx, F - 1, 4)
        elif t == 5:
            m[F - 1, mx:mx + 4] = SPIKE                         # Saeurerinne
            plat(mx, mx + 3, F - 5); trail(mx, F - 5, 4)
        else:
            crate(mx, F, 2); crate(mx + 1, F - 1 if False else F, 1)
        dead = deg[(c, s)] == 1 and s != SPINE
        if dead:
            o(rew[nrew % 4], x0 + (19 if side.get((c, s - 1), 3) == 3 else 2), F - 1); nrew += 1
        if hsh(c, s, 2) % 3 == 0:
            crate(x0 + (20 if hsh(c, s, 3) % 2 else 1), F)
        if c == 0 and s == SPINE:
            continue
        g = G[s]
        o(g[hsh(c, s, 4) % 2], x0 + (17 if hsh(c, s, 6) % 2 else 5), F - 1)
        if hsh(c, s, 7) % 2:
            o("drone", x0 + 11, F - 7)
        if dead or hsh(c, s, 8) % 4 == 0:
            o(g[1 - hsh(c, s, 4) % 2], x0 + 13, F - 1)

    # ---- Startkammer links, Sammelschacht rechts ----
    carve(1, 30, 7, 37)
    for s in range(NS):
        carve(414, FL[s] - 4, 428, FL[s] - 1)
    shaft(429, 440, 4, 62, ptop=7)
    K.arena("bridge")
    K.pipes(9, 26, 6, 2)
    K.girders(((431, 5, 62), (438, 5, 62)))
    for (x, r) in ((434, 54), (435, 42), (434, 30), (435, 15)):
        o("drone", x, r)
    o("drone", 446, 15); o("drone", 452, 12); o("goblin", 450, 23); o("hopper", 456, 23)
    o("start", 3, 37)
    return m, K.obj


if __name__ == "__main__":
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    m, obj = build()
    export_tmx(m, obj, f"{here}/levels/level4.tmx")
    print(len(obj), "Objekte", sum(1 for k in obj if k[0] in ("goblin", "beetle", "turret", "hopper", "drone")), "Gegner")
