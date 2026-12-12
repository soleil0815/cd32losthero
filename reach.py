"""Erreichbarkeits-Pruefung fuer Level (Kachel-Ebene, vorsichtige Sprungwerte).

Held: ~1 Kachel breit, 3 Kacheln hoch. Sprung sicher: 3 Kacheln hoch, 4 weit.
Prueft: Was ist vom Start aus erreichbar? Von wo kommt man nicht mehr zur Arena (Falle)?
"""
import sys
import numpy as np
from collections import deque

EMPTY, ROCK, PLAT, BREAK, METAL, HAZ = 0, 1, 2, 3, 4, 5
JUMP_UP, JUMP_X, FALL_X = 3, 4, 3


def analyse(m, start, goal_x, jump_up=JUMP_UP, jump_x=JUMP_X, ball=False):
    """jump_up/jump_x: 0.124 - die Fallenpruefung rechnet auch mit dem Doppelsprung (so weit kommt der Spieler wirklich)
    ball: 0.125 - die Kugel (2 hoch) rollt durch niedrige Gaenge und faellt, springt aber nicht; der Held (3 hoch)
    kommt in 2 hohe Stellen nur als Kugel. HAZ (5) = Lava/Saeure/Stacheln: dort steht und geht man nicht (ohne Schaden)."""
    TH, TW = m.shape
    solid = np.isin(m, (ROCK, METAL))             # Kristallwand: wegschiessbar -> passierbar
    haz = m == HAZ
    land = solid | (m == PLAT)

    def free(x, y):                    # Held passt mit Kopf in Zeile y (Kachel nicht fest)
        if x < 0 or x >= TW:
            return False
        if y < 0:
            return True
        return not solid[y, x] and not haz[y, x]

    def stand(x, y):                   # steht auf Zeile y, Koerper in y-1..y-3
        if x < 0 or x >= TW or y <= 0 or y >= TH:
            return False
        return land[y, x] and free(x, y - 1) and free(x, y - 2) and free(x, y - 3)

    def fall_from(x, y0):              # Koerper bei y0-1..y0-3 in Spalte x, faellt bis Boden
        y = y0
        while y < TH:
            if not (free(x, y - 1) and free(x, y - 2) and free(x, y - 3)):
                return None
            if y < TH and land[y, x] and stand(x, y):
                return (x, y)
            y += 1
        return None

    def stand2(x, y):                  # nur fuer die Kugel: 2 hoch frei
        if not ball or x < 0 or x >= TW or y <= 0 or y >= TH:
            return False
        return land[y, x] and free(x, y - 1) and free(x, y - 2)

    def fall2(x, y0):                  # Kugel faellt bis Boden
        y = y0
        while y < TH:
            if not (free(x, y - 1) and free(x, y - 2)):
                return None
            if land[y, x]:
                return (x, y)
            y += 1
        return None

    def neighbours(x, y):
        out = []
        for dx in (-1, 1):
            nx = x + dx
            if stand(nx, y) or stand2(nx, y):
                out.append((nx, y))
            elif free(nx, y - 1) and free(nx, y - 2) and free(nx, y - 3):
                f = fall_from(nx, y)
                if f:
                    out.append(f)
            elif ball and free(nx, y - 1) and free(nx, y - 2):
                f = fall2(nx, y)
                if f:
                    out.append(f)
        if not stand(x, y):            # als Kugel in einer niedrigen Stelle: kein Sprung
            return out
        # Durch Einweg-Plattform nach unten? (nicht moeglich im Spiel) -> nein
        # Spruenge
        for dy in range(0, jump_up + 1):
            top = y - dy - 3           # hoechste Kopfzeile beim Sprung
            # senkrecht hochkommen: Spalte x frei bis top
            ok = all(free(x, yy) for yy in range(top, y))
            if not ok:
                continue
            for dx in range(-jump_x, jump_x + 1):
                if dx == 0:
                    continue
                nx = x + dx
                step = 1 if dx > 0 else -1
                path = True
                for cx in range(x + step, nx + step, step):
                    if not all(free(cx, yy) for yy in range(top, top + 3)):
                        path = False
                        break
                if not path:
                    continue
                ty = y - dy
                if stand(nx, ty):
                    out.append((nx, ty))
                else:
                    f = fall_from(nx, ty)
                    if f:
                        out.append(f)
        return out

    if isinstance(start, (list, set)):         # 0.124: mehrere Startpunkte (Fallenpruefung)
        seeds = [c for c in start if stand(*c) or stand2(*c)]
        s = seeds[0] if seeds else None
    else:
        sx, sy = start
        s = (sx, sy)
        if not stand(*s):
            f = fall_from(sx, sy)
            s = f
        seeds = [s]
    seen = set(seeds); q = deque(seeds); edges = {}
    while q:
        c = q.popleft()
        nb = neighbours(*c)
        edges[c] = nb
        for n in nb:
            if n not in seen:
                seen.add(n); q.append(n)
    goal = {c for c in seen if c[0] >= goal_x}
    # Rueckwaerts: wer erreicht das Ziel?
    rev = {}
    for c, nb in edges.items():
        for n in nb:
            rev.setdefault(n, []).append(c)
    good = set(goal); q = deque(goal)
    while q:
        c = q.popleft()
        for p in rev.get(c, []):
            if p not in good:
                good.add(p); q.append(p)
    traps = seen - good
    analyse.edges = edges              # 0.95: fuer doors.py (Abkuerzungstueren)
    analyse.s0 = s
    return seen, goal, traps, stand


if __name__ == "__main__":
    import level1
    from PIL import Image, ImageDraw
    m, obj = level1.build() if len(sys.argv) < 2 else level1.read_tmx(sys.argv[1])
    start = [(tx, ty) for k, tx, ty in obj if k == "start"][0]
    seen, goal, traps, stand = analyse(m, start, 223)
    print("erreichbare Standplaetze:", len(seen), " Arena erreicht:", bool(goal), " Fallen:", len(traps))
    TH, TW = m.shape
    pal = np.array([(40, 30, 60), (130, 80, 60), (90, 200, 220), (230, 200, 60), (150, 150, 170)], np.uint8)
    img = pal[m].copy()
    for (x, y) in seen:
        img[y - 1, x] = (60, 220, 90)
    for (x, y) in traps:
        img[y - 1, x] = (255, 40, 40)
    # nicht erreichbare Objekte markieren
    unreach = []
    for k, tx, ty in obj:
        if k in ("start", "drone", "beetle", "goblin"):
            continue
        ok = any(abs(x - tx) <= 1 and 0 <= y - ty <= 3 for (x, y) in seen)
        if not ok:
            unreach.append((k, tx, ty))
    print("nicht erreichbare Objekte:", unreach)
    im = Image.fromarray(img).resize((TW * 4, TH * 4), Image.NEAREST)
    d = ImageDraw.Draw(im)
    for k, tx, ty in unreach:
        d.rectangle([tx * 4 - 3, ty * 4 - 9, tx * 4 + 6, ty * 4], outline=(255, 0, 255))
    im.save("build/reach.png")
    # Fallen-Gruppen ausgeben
    if traps:
        xs = sorted(traps)
        print("Fallen (Beispiele):", xs[:10], "...", xs[-5:])
