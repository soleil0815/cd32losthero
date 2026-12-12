"""0.96: Metroidvania - Sperren automatisch in die Lauf-Level setzen (soleil0815: "das Spiel soll sich aufbauen").

Jede Faehigkeit bekommt eine Kapsel kurz vor der Stelle, an der man sie zum ersten Mal braucht, und danach
weitere Pflicht-Sperren; die letzte steht vor der Boss-Arena. Ohne die Faehigkeiten des Levels kommt man
nicht zum Boss.

Arten (wie im Spiel, mv.s):
  memb   Energiemembran (eine Spalte fester Kacheln, bricht beim Dash)
  laser  Laserzaun (wirft zurueck, nur mit dem Schutz durch)
  tunnel niedriger Gang (2 Kacheln hoch, 4 breit) - nur als Kugel
  wall   Wand (9 Kacheln hoch), darueber auf beiden Seiten ein Ankerring - nur mit dem Greifhaken

"Pflicht" wird mit reach.py geprueft (vorsichtige Sprungwerte): ist die Sperre zu, ist die Arena nicht mehr
erreichbar, die Seite davor aber schon. Ergebnis wird zwischengespeichert (build/gates_cache.json).
"""
import hashlib
import json
import os

import numpy as np

import doors

SOLID = doors.SOLID
METAL = 4
CACHE = "/home/claude/lh/build/gates_cache.json"
AB = {"jump": 0, "dash": 1, "ball": 2, "hook": 3, "shield": 4, "arc": 5}
WALLH = 9                       # hoeher als Sprung + Doppelsprung (gut 7 Kacheln)
PITW = 18                       # Stachelgrube: weiter als Anlauf + Doppelsprung + Dash (gut 15 Kacheln)
SPIKE = 6


def _sol(m, y, x):
    H, W = m.shape
    return 0 <= y < H and 0 <= x < W and int(m[y, x]) in SOLID


def _emp(m, y, x):
    H, W = m.shape
    return 0 <= y < H and 0 <= x < W and int(m[y, x]) not in SOLID and int(m[y, x]) not in (2, 3)


def _span(m, c, y):
    """Luft ueber dem Boden y in Spalte c -> obere Luftzeile (oder None, wenn keine Decke bis 16 hoch)"""
    t = y - 1
    while t >= 0 and _emp(m, t, c):
        t -= 1
    if t < 0 or not _sol(m, t, c) or y - 1 - t > 16:
        return None
    return t + 1


def _floor_ok(m, y, c0, c1):
    return all(_sol(m, y, c) and _emp(m, y - 1, c) and _emp(m, y - 2, c) and _emp(m, y - 3, c) for c in range(c0, c1 + 1))


def runs(m, c):
    """Luftlaeufe in Spalte c (Plattform/Kristallwand/Stacheln zaehlen als Luft) -> [(oben, unten)] (unten exkl.)"""
    H = m.shape[0]
    air = [int(m[y, c]) not in SOLID for y in range(H)]
    out, y = [], 0
    while y < H:
        if air[y]:
            s0 = y
            while y < H and air[y]:
                y += 1
            out.append((s0, y))
        else:
            y += 1
    return out


def line_ok(m, c, kind):
    """Sperrlinie in Spalte c moeglich? Jeder Lauf oben und unten begrenzt, hoechstens 10 hoch -> Laeufe"""
    H = m.shape[0]
    rs = runs(m, c)
    if not rs or len(rs) > 3:
        return None
    for (t, b) in rs:
        if t == 0 or b >= H or b - t > 10:
            return None
        if kind == "tunnel":
            if runs(m, c + 1) != rs or b - t < 2:
                return None
            if b - t >= 3 and not all(_sol(m, b, cc) for cc in (c - 1, c, c + 1, c + 2)):
                return None
    if not any(b - t >= 3 for t, b in rs):
        return None
    return rs


def candidates(m, kind, x0, x1):
    """-> Liste (c, y, info) fuer eine Sperre der Art kind zwischen Spalte x0 und x1"""
    H, W = m.shape
    out = []
    for c in range(max(4, x0), min(W - 8, x1)):
        if kind in ("memb", "laser", "tunnel"):          # 0.96: ein Durchgang bleibt, der Rest der Spalte wird Fels
            wid = 2 if kind == "tunnel" else 1
            for (t, b) in runs(m, c):
                if t == 0 or b >= H or not (3 <= b - t <= 10):
                    continue
                if any(runs(m, cc) and (t, b) not in runs(m, cc) for cc in range(c, c + wid)):
                    continue
                if not all(_sol(m, b, cc) for cc in range(c - 1, c + wid + 1)):
                    continue
                if not (_emp(m, b - 1, c - 1) and _emp(m, b - 1, c + wid)):
                    continue                                 # davor und dahinter Gang (kein Abgrund)
                if kind in ("memb", "laser") and not (all(_sol(m, b, cc) for cc in range(c - 3, c + 4))
                                                      and all(_emp(m, b - 1, cc) for cc in (c - 2, c + 2))):
                    continue                                 # 0.98 (soleil0815): nicht an einer Kante - Boden beidseits
                if kind in ("memb", "laser") and not (all(_sol(m, t - 1, cc) for cc in range(c - 2, c + 3))
                                                      and all(_emp(m, r, cc) for r in range(t, b) for cc in (c - 1, c + 1))):
                    continue                                 # 0.104 (soleil0815: "sieht reingeklebt aus"): gerade Decke
                                                             # ueber der Sperre und frei daneben (Bob 32 breit)
                out.append((c, b, (t, b)))
            continue
        for y in range(5, H):
            if kind == "pit":                            # Haken: Stachelgrube, 18 breit, Ringe an der Decke
                if not _floor_ok(m, y, c - 1, c + PITW):
                    continue
                tops = [_span(m, cc, y) for cc in range(c, c + PITW)]
                if any(t is None or not (6 <= y - t <= 12) for t in tops):     # 0.99: Hakenreichweite 11 Kacheln
                    continue
                if not all(_sol(m, y + 1, cc) for cc in range(c, c + PITW)):
                    continue
                out.append((c, y, tops))
                break
            if kind in ("memb_old", "laser_old"):
                if not _floor_ok(m, y, c - 2, c + 2):
                    continue
                top = _span(m, c, y)
                if top is None or not (3 <= y - top <= 9):
                    continue
                if any(_span(m, cc, y) is None for cc in (c - 1, c + 1)):
                    continue
                out.append((c, y, top))
                break
            if kind == "tunnel":
                if not _floor_ok(m, y, c - 3, c + 6):
                    continue
                tops = [_span(m, cc, y) for cc in range(c, c + 4)]
                if any(t is None or not (3 <= y - t <= 8) for t in tops):
                    continue
                out.append((c, y, tops))
                break
            if kind == "wall":
                if not _floor_ok(m, y, c - 6, c + 8):
                    continue
                tops = [_span(m, cc, y) for cc in range(c - 4, c + 7)]
                if any(t is None or y - t < WALLH + 6 for t in tops):
                    continue
                out.append((c, y, None))
                break
    return out


def close(m, kind, c, y, info, game=False, passage=False):
    """Sperre einbauen. info = (oben, unten) des Durchgangs. Alles andere in der Spalte wird Fels.
    game=True: wie im Spiel (Membran = Stahl, Laser offen, Tunnel 2 hoch); passage=True: Durchgang offen
    (Spieler hat die Faehigkeit); sonst Durchgang zu (Pruefung "Pflicht")."""
    m2 = m.copy()
    H = m.shape[0]
    if kind == "chasm":
        # 0.100 (soleil0815: "brauche ich die Grube zwingend?"): Schlucht durch ALLE Stockwerke - von der Decke bis
        # unten, unten Stacheln, links eine Leiter aus Plattformen zurueck nach oben (keine Falle). Hinueber nur
        # oben mit dem Haken an den Ringen.
        if game or not passage:
            top_ = 1
            while top_ < H and all(_sol(m, top_, cc) for cc in range(c, c + PITW)):
                top_ += 1
            m2[top_:H - 2, c:c + PITW] = 0
            for r_ in range(y + 1, H - 2):          # rechts unterhalb des oberen Bodens zu: nur oben hinueber
                if not _sol(m2, r_, c + PITW):
                    m2[r_, c + PITW] = 1
            if game:
                m2[H - 3, c + 2:c + PITW] = SPIKE
                for r_ in range(H - 5, y + 1, -3):
                    m2[r_, c:c + 2] = 2
        return m2
    if kind == "pit":
        if game:                                     # 0.99: echte Grube - 2 tief, unten Stacheln (federn heraus)
            d = 2 if all(_sol(m, y + k, cc) for k in (1, 2, 3) for cc in range(c, c + PITW)) else 0
            m2[y:y + d, c:c + PITW] = 0
            m2[y + d, c:c + PITW] = SPIKE
        elif not passage:                            # Pruefung ohne Haken: Abgrund
            m2[y:, c:c + PITW] = 0
        return m2                                    # mit Haken: ueberquerbar
    t, b = info
    wid = 2 if kind == "tunnel" else 1
    for cc in range(c, c + wid):
        code = 1
        for r in range(H):
            if int(m[r, cc]) in (1, 4, 5):
                code = int(m[r, cc])
                break
        for r in range(H):
            if t <= r < b:
                continue
            if int(m2[r, cc]) not in (1, 4, 5):      # auch Kisten, Kristall- und Geheimwaende: sonst Loch in der Sperre
                m2[r, cc] = code
        if kind == "tunnel":
            ccode = int(m[t - 1, cc]) if int(m[t - 1, cc]) in (1, 4, 5) else code
            m2[t:b - 2, cc] = ccode                  # niedriger Gang: 2 hoch
        elif kind == "memb" and game:
            m2[t:b, cc] = METAL
        if kind in ("memb", "laser") and game:       # 0.104: Fassung - oben und unten Stahlplatten
            for cc2 in range(cc - 1, cc + 2):
                for r2 in (t - 1, b):
                    if 0 <= r2 < H and int(m2[r2, cc2]) in (1, 5):
                        m2[r2, cc2] = METAL
        elif not passage and not game:
            m2[t:b, cc] = METAL                      # Laser/Membran zu (Pruefung)
    return m2


def place(m, start, goal_x, plan, avoid, rng_seed=0):
    """plan: Liste (Faehigkeit, Art, x0, x1, Kapsel?) in Reihenfolge. Rueckgabe: (m neu, gates, log)
    gates wie in gen.py: ("caps", Spalte, Bodenzeile, Faehigkeit), ("memb", c, top, len), ("laser", ...),
    ("anchor", c, Zeile); m enthaelt die festen Umbauten (Tunneldecke, Wand, Membran-Kacheln)."""
    key = hashlib.sha1(m.tobytes() + repr((m.shape, start, goal_x, plan, sorted(avoid), "v0.125b")).encode()).hexdigest()   # Code-Stand im Schluessel
    cache = {}
    if os.path.exists(CACHE):
        try:
            cache = json.load(open(CACHE))
        except ValueError:
            cache = {}
    if key in cache:
        gates, log = cache[key]
        gates = [tuple(g) for g in gates]
        return apply(m, gates), gates, log
    work = m.copy()                     # bisherige Sperren eingebaut, aber passierbar (Membran/Laser/Tunnel offen)
    gates, log = [], []
    for ab, kind, x0, x1, want_caps in plan:
        if kind == "caps":                       # nur Kapsel (z. B. Haken fuer Nischen): auf dem Weg, mittig im Bereich
            d0, ok0 = doors._dist(work, start, goal_x)
            best = None
            for (sx, sy), v in d0.items():
                if x0 <= sx <= x1 and _floor_ok(work, sy, sx, sx + 1):
                    sc = abs(sx - (x0 + x1) // 2)
                    if best is None or sc < best[0]:
                        best = (sc, sx, sy)
            if best:
                gates.append(("caps", best[1], best[2], AB[ab]))
                log.append(f"Kapsel {ab} bei Spalte {best[1]}, Boden {best[2]}")
            else:
                log.append(f"Kapsel {ab}: kein Platz")
            continue
        kind_ = kind
        kind = "memb" if kind_ == "kdoor" else kind_       # 0.99: Labortuer mit Schluesselkarte - Sperrlinie wie Membran
        cands = [cd for cd in candidates(work, kind, x0, x1) if all(abs(cd[0] - a) > 6 for a in avoid)
                 and all(abs(cd[0] - g[1]) > 10 for g in gates)]
        mid = (x0 + x1) / 2
        cands.sort(key=lambda cd: abs(cd[0] - mid))
        if len(cands) > 120:                          # gleichmaessig ueber den Bereich verteilt pruefen
            cands = [cands[i * len(cands) // 120] for i in range(120)]
        done, best_lost, best_okc, work = _try(work, kind, cands, start, goal_x, want_caps, x0, x1, avoid, gates)
        if done is None:
            log.append(f"{ab}/{kind} {x0}-{x1}: kein Platz")
            continue
        c, y, info, capsx = done[:4]
        if len(done) > 4:                       # 0.123: Durchgang fuer die Sperre ausgeformt
            gates.append(done[4])
            log.append(f"  Gang fuer {kind} bei Spalte {c} ausgeformt (Zeile {done[4][2]}-{done[4][3] - 1})")
        if capsx and kind_ == "kdoor":
            gates.append(("card", capsx[0], capsx[1]))
            log.append(f"Schluesselkarte bei Spalte {capsx[0]}, Boden {capsx[1]}")
        elif capsx:
            gates.append(("caps", capsx[0], capsx[1], AB[ab]))
            log.append(f"Kapsel {ab} bei Spalte {capsx[0]}, Boden {capsx[1]}")
        if kind == "pit" and best_okc:           # 0.100: Umweg moeglich -> Schlucht durch alle Stockwerke
            top_ = 1
            while all(_sol(work, top_, cc) for cc in range(c, c + PITW)):
                top_ += 1
            ytop_ = top_                            # oberster Boden unter der Decke
            while ytop_ < work.shape[0] and not all(_sol(work, ytop_, cc) for cc in (c - 1, c + PITW)):
                ytop_ += 1
            gates.append(("chasm", c, ytop_))
            for k_ in (3, 8, 13):
                gates.append(("anchor", c + k_, top_))
            log.append(f"Schlucht (hook) bei Spalte {c}, Decke {top_}, oberer Boden {ytop_} - Pflicht")
            continue
        if kind == "pit":                        # 0.99 (soleil0815: Labor - "Haken ueber Abgruende"): Ringe an der Decke
            gates.append(("pit", c, y))
            for k_ in (3, 8, 13):
                gates.append(("anchor", c + k_, info[k_]))
            log.append(f"Grube (hook) bei Spalte {c}, Boden {y}, verloren {best_lost}, "
                       f"{'Umweg moeglich' if best_okc else 'Pflicht'}")
            continue
        t, b = info
        if kind_ == "kdoor":                    # Tuer 3 Kacheln hoch am Boden, darueber Wand
            gates.append(("col", c, t, b))
            gates.append(("kdoor", c, b - 3, 3))
        elif kind in ("memb", "laser"):
            gates.append(("col", c, t, b))
            gates.append((kind, c, t, b - t))
        elif kind == "tunnel":
            gates.append(("tunnel", c, t, b))
        work = close(work, kind, c, y, info, passage=True)       # fuer die weitere Planung: Durchgang offen
        if kind == "tunnel":
            work[info[0]:info[1] - 2, c:c + 2] = 0
        log.append(f"{kind} ({ab}) bei Spalte {c}, Gang Zeile {t}-{b - 1}, verloren {best_lost}")
    # Kapsel fehlt noch (keine Sperrlinie gefunden)? Dann kurz vor die feste Sperre am Ziel
    for ab, kind, x0, x1, want_caps in plan:
        if want_caps and kind != "kdoor" and not any(g[0] == "caps" and g[3] == AB[ab] for g in gates):
            d0, ok0 = doors._dist(work, start, goal_x)
            best = None
            for (sx, sy), v in d0.items():
                if goal_x - 18 <= sx <= goal_x - 4 and _floor_ok(work, sy, sx, sx + 1):
                    sc = abs(sx - (goal_x - 8))
                    if best is None or sc < best[0]:
                        best = (sc, sx, sy)
            if best:
                gates.append(("caps", best[1], best[2], AB[ab]))
                log.append(f"Kapsel {ab} (Ersatz) bei Spalte {best[1]}, Boden {best[2]}")
    cache[key] = [gates, log]
    json.dump(cache, open(CACHE, "w"))
    return apply(m, gates), gates, log


def carve(m, c, t, b):
    """0.123: Gang fuer eine Sperre ausformen - 5 Spalten breit (c-2..c+2), Durchgang Zeile t..b-1 frei,
    darueber eine gerade Decke (Zeile t-1). Der Rest der Spalte c wird beim Schliessen ohnehin Fels."""
    m2 = m.copy()
    code = int(m[b, c]) if int(m[b, c]) in (1, 4, 5) else 1
    for cc in range(c - 2, c + 3):
        m2[t:b, cc] = 0
        if int(m2[t - 1, cc]) not in (1, 4, 5):
            m2[t - 1, cc] = code
    return m2


def forced(m, x0, x1, avoid, gates):
    """0.123 (soleil0815: "man rennt einfach durch"): findet sich keine fertige Engstelle, dann Stellen mit ebenem Boden
    (7 breit), Luft darueber mindestens 3 hoch - dort wird der Gang auf 5 Hoehe ausgeformt."""
    H, W = m.shape
    out = []
    for c in range(max(6, x0), min(W - 8, x1)):
        if any(abs(c - a) <= 6 for a in avoid) or any(abs(c - g[1]) <= 10 for g in gates):
            continue
        for (t, b) in runs(m, c):
            if b >= H - 1 or b - t < 3 or b - 6 < 1:
                continue
            if not all(_sol(m, b, cc) for cc in range(c - 3, c + 4)):
                continue
            if not all(_emp(m, b - 1, cc) and _emp(m, b - 2, cc) and _emp(m, b - 3, cc) for cc in range(c - 2, c + 3)):
                continue
            out.append((c, b, (b - 5, b)))
    return out


def _try(work, kind, cands, start, goal_x, want_caps, x0, x1, avoid, gates):
    """Kandidaten pruefen (Pflicht, wenig verlorene Felder, Kapselplatz). Ohne Treffer (Membran/Laser): ausgeformte
    Stellen (0.123). Rueckgabe: (done, verloren, Umweg?, work) - done = (c, y, info, capsx[, carve-Eintrag])."""
    r = _eval(work, kind, cands, start, goal_x, want_caps)
    if r[0] is not None or kind not in ("memb", "laser"):
        return r + (work,)
    fc = forced(work, x0, x1, avoid, gates)
    mid = (x0 + x1) / 2
    fc.sort(key=lambda cd: abs(cd[0] - mid))
    if len(fc) > 40:
        fc = [fc[i * len(fc) // 40] for i in range(40)]
    for (c, y, info) in fc:
        w2 = carve(work, c, info[0], info[1])
        r = _eval(w2, kind, [(c, y, info)], start, goal_x, want_caps)
        if r[0] is not None:
            return (r[0] + (("carve", c, info[0], info[1]),), r[1], r[2], w2)
    return (None, None, False, work)


def traps(m, start, goal_x):
    """0.124 (soleil0815: Sackgasse in 1-1 oben): Standplaetze, in die man mit dem Doppelsprung kommt, aus denen man mit
    einem sicheren Sprung aber nicht mehr zum Ziel findet."""
    import reach
    r = doors._norm(m, haz=True)                 # 0.125: Lava/Stacheln sind kein Weg
    out = set()
    for bl in (False, True):                     # 0.125: ohne und mit Kugel (hinein als Kugel, heraus nicht ...)
        se, _, _, _ = reach.analyse(r, start, goal_x, jump_up=6, jump_x=7, ball=bl)
        if not se:
            continue
        _, _, tr, _ = reach.analyse(r, list(se), goal_x, jump_up=4, jump_x=6, ball=bl)
        out |= {(x, y, bl) for (x, y) in set(se) & tr}
    return out


def _eval(work, kind, cands, start, goal_x, want_caps):
    dbase, okb = doors._dist(work, start, goal_x)
    tbase = None
    done, best_lost, best_sc, best_okc = None, None, None, False
    tried = 0
    for (c, y, info) in cands:
        if tried >= 120:
            break
        tried += 1
        mo = close(work, kind, c, y, info, passage=True)          # Spieler mit Faehigkeit
        if kind == "tunnel":
            mo = close(work, kind, c, y, info, passage=True)
            mo[info[0]:info[1] - 2, c:c + 2] = 0                    # Kugel passt - fuer die Pruefung offen
        do, oko = doors._dist(mo, start, goal_x)
        if not oko:
            continue
        lost = sum(1 for nd in dbase if nd not in do and not (c - 1 <= nd[0] <= c + 2))
        if lost > 60:
            continue
        mc = close(work, kind, c, y, info)                        # ohne Faehigkeit
        dc, okc = doors._dist(mc, start, goal_x)
        if okc and kind != "pit":              # 0.99: eine Hakengrube darf auch einen Umweg haben
            continue
        left = doors._near(dc, c - 6, c - 1, y)
        if left is None:
            continue
        capsx = None
        if want_caps:
            bestc = None
            for (sx, sy), v in dc.items():
                if c - 24 <= sx <= c - 5 and abs(sy - y) <= 4 and _floor_ok(work, sy, sx, sx + 1):
                    sc = abs(sx - (c - 9)) + 3 * abs(sy - y)
                    if bestc is None or sc < bestc[0]:
                        bestc = (sc, sx, sy)
            if bestc is None:
                continue
            capsx = bestc[1:]
        sc_ = lost + (200 if okc else 0)        # 0.100: Pflicht-Grube bevorzugt (soleil0815: "zwingend?")
        if best_lost is not None and sc_ >= best_sc:
            continue
        if tbase is None:
            tbase = len(traps(work, start, goal_x))
        if len(traps(mo, start, goal_x)) > tbase:
            continue                             # 0.124: diese Sperre wuerde eine Sackgasse bauen
        if best_lost is None or sc_ < best_sc:
            done, best_lost, best_sc, best_okc = (c, y, info, capsx), lost, sc_, okc
            if sc_ <= 8:
                break
    return done, best_lost, best_okc


def apply(m, gates, reach=False):
    """feste Umbauten in die Karte (Spalte zu bis auf den Durchgang; Membran = Stahl; Tunnel 2 hoch).
    reach=True: Durchgaenge offen (fuer die Wegpruefung - der Spieler hat die Faehigkeiten)"""
    m2 = m.copy()
    for g in gates:
        if g[0] == "carve":
            m2 = carve(m2, g[1], g[2], g[3])
    for g in gates:
        if g[0] == "col":
            kind = "memb" if any(h[0] in ("memb", "kdoor") and h[1] == g[1] for h in gates) else "laser"
            m2 = close(m2, kind, g[1], g[3], (g[2], g[3]), game=not reach, passage=reach)
        elif g[0] == "pit":
            m2 = close(m2, "pit", g[1], g[2], None, game=not reach, passage=reach)
        elif g[0] == "chasm":
            m2 = close(m2, "chasm", g[1], g[2], None, game=not reach, passage=reach)
        elif g[0] == "tunnel":
            m2 = close(m2, "tunnel", g[1], g[3], (g[2], g[3]), game=True)
            if reach:
                m2[g[2]:g[3] - 2, g[1]:g[1] + 2] = 0
        elif g[0] == "lid":                       # 0.131 Kern: Decke ueber einem Rollschacht (Spalten g1..g2, Zeile g3) -
            m2[g[3], g[1]:g[2] + 1] = 0 if reach else 1   # im Spiel Fels, fuer die Wegpruefung offen (Kugel)
        elif g[0] == "rungs" and reach:           # 0.132: Geblaese (Aufwind) - fuer die Wegpruefung Sprossen alle 3 Zeilen
            import tiles2 as _t2                  # in der Luftsaeule (g1..g2, Zeilen g3..g4); im Spiel traegt die Luft
            for r_ in range(g[4] - 2, g[3] - 1, -3):
                sl_ = m2[r_, g[1]:g[2] + 1]
                sl_[sl_ == 0] = _t2.PLAT
        elif g[0] == "neck":                      # 0.127 Tal: Kugelhals von Hand - nur die Gangdecke, Spalte bleibt sonst frei
            m2[g[2]:g[3] - 2, g[1]:g[1] + 2] = 0 if reach else 1
    return m2


def niches(m, x0, x1, num, avoid):
    """0.96: Haken-Nischen in der Decke (freiwillig, mit Extras): Gang 6-9 hoch, Plattform 10+ Reihen hoch,
    darueber mind. 5 Reihen Fels. Nische 5 breit, 4 hoch, Ring oben; Plattform nur links (rechts offen: man faellt
    wieder hinaus - keine Sackgasse). Rueckgabe: (m neu, gates, extras)."""
    H, W = m.shape
    m2 = m.copy()
    out_g, out_x, used = [], [], []
    for c in range(max(4, x0), min(W - 10, x1)):
        if any(abs(c - a) < 8 for a in avoid) or any(abs(c - u) < 24 for u in used):
            continue
        for y in range(10, H):
            if not _floor_ok(m2, y, c - 1, c + 5):
                continue
            tops = [_span(m2, cc, y) for cc in range(c, c + 5)]
            if any(t is None for t in tops) or len(set(tops)) != 1:
                continue
            t = tops[0]
            if not (6 <= y - t <= 9) or t < 9:
                continue
            # 0.100 (soleil0815: "komme ohne Haken rein"): Plattform mind. 10 Reihen ueber dem hoechsten Standplatz
            # in der Naehe (Boden, Stufe, Steg) - der Doppelsprung schafft 9; Ring 2 ueber der Plattform
            # (Hakenreichweite 13 Reihen). Ist der naechste Standplatz hoeher, wird die Nische tiefer in den Fels gehauen.
            st_ = [r for r in range(t, min(H, t + 14)) for cc in range(c - 9, c + 14)
                   if (_sol(m2, r, cc) or (0 <= cc < W and int(m2[r, cc]) == 2)) and _emp(m2, r - 1, cc)]
            if not st_:
                continue
            p = min(t - 4, min(st_) - 10)
            if p < t - 8 or y - (p - 2) > 15 or \
                    not all(_sol(m2, r, cc) for r in range(p - 3, t) for cc in range(c - 1, c + 6)):
                continue
            m2[p - 2:t, c:c + 5] = 0
            m2[p, c:c + 3] = 2
            out_g.append(("anchor", c + 2, p - 2))
            out_x += [("oneup", c, p), ("crystal", c + 1, p), ("crystal", c + 2, p)]
            used.append(c)
            break
        if len(used) >= num:
            break
    return m2, out_g, out_x
