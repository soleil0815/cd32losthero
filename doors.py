"""0.95: Abkuerzungstueren (Metroidvania light) - sucht in einem Lauf-Level die Stellen fuer Schott-Tueren.

Eine Tuer sperrt einen 3 Kacheln hohen Gang (2 Kacheln breit). Von links ist sie zu; erst wer auf dem Umweg
nach rechts gekommen ist, oeffnet sie von dort - danach ist sie die Abkuerzung zurueck (bleibt offen).
Bedingungen: mit geschlossener Tuer bleiben Arena und beide Seiten erreichbar, und der Umweg ist lang.
Ergebnis wird zwischengespeichert (build/doors_cache.json), die Suche dauert sonst lange.
"""
import hashlib
import json
import os
from collections import deque

import numpy as np

import reach

ROCK, METAL = 1, 4
CACHE = "/home/claude/lh/build/doors_cache.json"


SOLID = (1, 4, 5, 17, 23, 24)         # wie im Spiel (Kristallwand 3 laesst sich wegschiessen)


HAZARD = (6,)                          # 0.125: Stacheln/Lava - Schaden (die steigende Flut 27/28 ist beweglich: nicht hier)


def _norm(m, haz=False):
    """Spielkarte -> reach-Karte (0 frei, 1 fest, 2 Plattform, 3 Kristallwand; haz=True: 5 = Schaden)"""
    r = np.zeros_like(m)
    r[np.isin(m, SOLID)] = ROCK
    r[m == 2] = 2
    r[m == 29] = 2                      # 0.131: broeckelnde Plattform (Turm) traegt wie eine Plattform
    r[m == 3] = 3
    if haz:
        r[np.isin(m, HAZARD)] = 5
    return r


def _dist(m, start, goal_x):
    seen, goal, traps, stand = reach.analyse(_norm(m), start, goal_x)
    edges, s0 = reach.analyse.edges, reach.analyse.s0
    d = {s0: 0}
    q = deque([s0])
    while q:
        c = q.popleft()
        for nb in edges.get(c, []):
            if nb not in d:
                d[nb] = d[c] + 1
                q.append(nb)
    return d, bool(goal)


def _near(d, x0, x1, y):
    best = None
    for (x, yy), v in d.items():
        if x0 <= x <= x1 and abs(yy - y) <= 1:
            if best is None or v < best:
                best = v
    return best


def find(m, start, goal_x, avoid, n_max=2, min_gain=12):
    """-> [(Spalte, obere Zeile, Sturz)] ; avoid: Spalten (Sperren, Ereignisse), die frei bleiben"""
    key = hashlib.sha1(m.tobytes() + repr((m.shape, start, goal_x, sorted(avoid), n_max, min_gain)).encode()).hexdigest()
    cache = {}
    if os.path.exists(CACHE):
        try:
            cache = json.load(open(CACHE))
        except ValueError:
            cache = {}
    if key in cache:
        return [tuple(t) for t in cache[key]]
    TH, TW = m.shape
    sol = lambda y, x: 0 <= y < TH and 0 <= x < TW and m[y, x] in SOLID
    emp = lambda y, x: 0 <= y < TH and 0 <= x < TW and m[y, x] not in SOLID and m[y, x] not in (2, 3)
    d0, ok0 = _dist(m, start, goal_x)
    cand = []
    for c in range(start[0] + 24, goal_x - 20):
        if any(abs(c - a) < 10 for a in avoid):
            continue
        for y in range(5, TH):
            if not (sol(y, c) and sol(y, c + 1)):
                continue
            if not all(emp(y - k, c) and emp(y - k, c + 1) for k in (1, 2, 3)):
                continue
            lint = None                 # Gang bis 8 hoch: ueber der Tuer wird mit Stahl bis zur Decke geschlossen
            for k in range(0, 6):
                if sol(y - 4 - k, c) and sol(y - 4 - k, c + 1):
                    lint = k
                    break
                if not (emp(y - 4 - k, c) and emp(y - 4 - k, c + 1)):
                    break
            if lint is None:
                continue
            # links und rechts muss man stehen koennen (Gang, keine Kante)
            if not (sol(y, c - 1) and sol(y, c + 2) and emp(y - 1, c - 1) and emp(y - 1, c + 2)):
                continue
            r = _near(d0, c + 2, c + 4, y)
            lft = _near(d0, c - 3, c - 1, y)
            if r is None or lft is None:
                continue
            cand.append((c, y, lint, r))
            break
    print(f"  Tuer-Suche: {len(d0)} Standplaetze, {len(cand)} Kandidaten")
    # hoechstens 40 Kandidaten pruefen, gleichmaessig verteilt
    if len(cand) > 40:
        cand = [cand[i * len(cand) // 40] for i in range(40)]
    scored = []
    for (c, y, lint, r_open) in cand:
        m2 = m.copy()
        m2[y - 3:y, c:c + 2] = METAL
        if lint:
            m2[y - 3 - lint:y - 3, c:c + 2] = METAL
        d2, ok2 = _dist(m2, start, goal_x)
        if ok0 and not ok2:
            continue
        r2 = _near(d2, c + 2, c + 4, y)
        l2 = _near(d2, c - 3, c - 1, y)
        if r2 is None or l2 is None:
            continue
        gain = r2 - l2              # so weit ist der Umweg von links nach rechts (Abkuerzung zurueck)
        if gain >= min_gain:
            scored.append((gain, c, y - 3, lint))
    scored.sort(reverse=True)
    out = []
    for gain, c, top, lint in scored:
        if all(abs(c - o[0]) >= 60 for o in out):
            out.append((c, top, lint))
        if len(out) >= n_max:
            break
    out.sort()
    cache[key] = out
    json.dump(cache, open(CACHE, "w"))
    return out
