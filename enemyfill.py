"""0.140 (soleil0815: "7-1 und 7-2 wirken leer - deutlich mehr Gegner, auch aus frueheren Leveln, mehr Hinterhalte,
belebt wie 1-1; darf fordernder werden"): zusaetzliche Gegner auf freien Bodenstuecken und in offenen Raeumen der
handgebauten Karten. Nie an Raetselteilen, Sperren, Mechaniken, am Start oder in der Boss-Arena - und mit Abstand
zueinander (Leistung: nie mehr als ein paar auf einem Bildschirm)."""
import numpy as np

GROUND = ("beetle", "goblin", "hopper", "beetle", "turret", "goblin")   # Kaefer, Wachroboter, Springer, Geschuetz
AIR = ("drone", "drone", "swarm")


def fill(m, objs, puz, gates, mech, events, want, seed, arena_w=46, min_gap=7, ground=GROUND, air=AIR):
    """m: Logikkarte (0 = leer), objs: Liste (Art, x, y) - wird ergaenzt. want: Anzahl neuer Gegner.
    Gibt die neuen Objekte zurueck; haengt zwei bis drei neue Hinterhalte an events an."""
    H, W = m.shape
    rng = np.random.default_rng(seed)
    st = [(x, y) for k, x, y in objs if k == "start"][0]
    block = set()
    for p in list(puz) + list(gates) + list(mech):
        try:
            x, y = int(p[1]), int(p[2])
        except Exception:
            continue
        for dx in range(-4, 5):
            for dy in range(-5, 6):
                block.add((x + dx, y + dy))
    for e in events:
        for x in range(int(e[1]) - 3, int(e[2]) + 4):
            block.add((x, "ev"))
    used = [(x, y) for k, x, y in objs if k not in ("crystal", "heart", "oneup", "start")]
    solid = lambda y, x: 0 <= y < H and 0 <= x < W and m[y, x] in (1, 4, 5)
    empty = lambda y, x: 0 <= y < H and 0 <= x < W and m[y, x] == 0
    cand_g, cand_a = [], []
    for x in range(6, W - arena_w):
        if abs(x - st[0]) < 16 or (x, "ev") in block:
            continue
        for y in range(4, H - 1):
            if (x, y) in block:
                continue
            # Boden: 3 breit fest, darueber 3 hoch frei (Platz fuer 32 x 32)
            if all(solid(y + 1, x + d) and all(empty(y - k, x + d) for k in range(0, 3)) for d in (-1, 0, 1)):
                cand_g.append((x, y))
            # Luft: 5 x 4 frei
            if all(empty(y - k, x + d) for k in range(0, 4) for d in (-2, -1, 0, 1, 2)) and not solid(y + 1, x):
                cand_a.append((x, y))
    rng.shuffle(cand_g); rng.shuffle(cand_a)
    new = []

    def ok(x, y):
        return all(abs(x - ux) >= min_gap or abs(y - uy) >= 8 for ux, uy in used)
    ng = int(want * 0.65)
    for (x, y) in cand_g:
        if len(new) >= ng:
            break
        if ok(x, y):
            k = ground[len(new) % len(ground)]
            new.append((k, x, y)); used.append((x, y))
    for (x, y) in (cand_a if air else []):
        if len(new) >= want:
            break
        if ok(x, y - 2):
            k = air[len(new) % len(air)]
            new.append((k, x, y - 2)); used.append((x, y - 2))
    objs.extend(new)
    # neue Hinterhalte: auf Bodenstuecken ohne Ereignis, verteilt ueber die Karte
    amb = []
    for frac in (0.3, 0.55, 0.8):
        want_x = int((W - arena_w) * frac)
        best = None
        for (x, y) in cand_g:
            if any(abs(x - int(e[1])) < 18 for e in list(events) + amb):
                continue
            if not all(empty(y - k, x + d) for k in range(0, 6) for d in range(-3, 4)):
                continue
            sc = abs(x - want_x)
            if sc < 40 and (best is None or sc < best[0]):
                best = (sc, x, y)
        if best:
            _, x, y = best
            amb.append(("ambush", x - 2, x + 2, y + 1, 3))
    events.extend(amb)
    return new, amb
