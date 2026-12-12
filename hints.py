"""0.98 (soleil0815): Hinweispfeil - wer lange nichts Neues entdeckt, bekommt im HUD die Richtung zum Ziel.

Je Kartenpunkt (3 x 3 Kacheln, wie die Minikarte: 160 x 22) ein Byte: 0 nichts, 1 rechts, 2 links, 3 hoch, 4 runter.
Weg aus reach.py (Standplaetze + Kanten), rueckwaerts vom Ziel; Richtung = wohin der Weg ~8 Schritte weiter fuehrt."""
from collections import deque

import doors
import reach

COLS, ROWS, CELL = 160, 22, 3


def table(m, start, goal_x):
    reach.analyse(doors._norm(m), start, goal_x)
    edges = reach.analyse.edges
    rev = {}
    for a, nbs in edges.items():
        for b in nbs:
            rev.setdefault(b, []).append(a)
    nodes = set(edges) | set(rev)
    goal = [n for n in nodes if n[0] >= goal_x]
    dist = {n: 0 for n in goal}
    nxt = {}
    q = deque(goal)
    while q:
        c = q.popleft()
        for p in rev.get(c, []):
            if p not in dist:
                dist[p] = dist[c] + 1
                nxt[p] = c
                q.append(p)
    best = {}
    for n, d in dist.items():
        k = (n[1] // CELL, n[0] // CELL)
        if k not in best or d < best[k][0]:
            best[k] = (d, n)
    out = bytearray(COLS * ROWS)
    for (r, c), (d, n) in best.items():
        if r >= ROWS or c >= COLS or d == 0:
            continue
        t = n
        for _ in range(8):
            if t in nxt:
                t = nxt[t]
        dx, dy = t[0] - n[0], t[1] - n[1]
        if abs(dy) > abs(dx) + 1:
            v = 3 if dy < 0 else 4
        else:
            v = 1 if dx >= 0 else 2
        out[r * COLS + c] = v
    for _ in range(2):                                  # Luecken um den Weg herum mit der Nachbarrichtung fuellen
        src = bytes(out)
        for r in range(ROWS):
            for c in range(COLS):
                if src[r * COLS + c]:
                    continue
                for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    rr, cc = r + dr, c + dc
                    if 0 <= rr < ROWS and 0 <= cc < COLS and src[rr * COLS + cc]:
                        out[r * COLS + c] = src[rr * COLS + cc]
                        break
    return bytes(out)
