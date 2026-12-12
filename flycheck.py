"""Fluglevel: kann der Gleiter jedes Extra einsammeln, ohne eine Wand zu beruehren (mit Sicherheitsabstand)?"""
import sys
import level1, tiles2

PICK = [(12, 16), (26, 14), (38, 21), (26, 28), (12, 26)]
SOLIDP = [(42, 21), (31, 16), (31, 26), (17, 17), (17, 25), (12, 21)]
SOL = {tiles2.ROCK, tiles2.METAL, tiles2.CAVE, tiles2.BREAK}


def bad_items(m, obj, margin=6):
    TH, TW = m.shape
    def solid(x, y):
        tx, ty = x >> 4, y >> 4
        return not (0 <= tx < TW and 0 <= ty < TH) or m[ty, tx] in SOL
    out = []
    for k, tx, ty in obj:
        if k not in ("crystal", "heart", "oneup", "weapon", "sat"):
            continue
        r = ty - 1
        ok = False
        for py in range(r * 16 - 40, r * 16 + 16, 2):
            for px in range(tx * 16 - 44, tx * 16 + 16, 2):
                if not any(px + a >> 4 == tx and py + b >> 4 == r for a, b in PICK):
                    continue
                if all(not solid(px + a + dx, py + b + dy) for a, b in SOLIDP
                       for dx in (-margin, 0, margin) for dy in (-margin, 0, margin)):
                    ok = True
                    break
            if ok:
                break
        if not ok:
            out.append((k, tx, ty))
    return out


if __name__ == "__main__":
    m, obj = level1.read_tmx(sys.argv[1] if len(sys.argv) > 1 else "levels/level2.tmx")
    b = bad_items(m, obj)
    print("Extras zu nah an der Wand:", b)
    sys.exit(1 if b else 0)
