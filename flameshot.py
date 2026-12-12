"""Laser im Stil des breiten Feuerstosses: runder, weiss-gelber Kopf an der Muendung,
nach vorn orange und rot, die Spitze zerfasert gerastert. Farbindizes mock.FG:
12 weiss, 14 gelb, 6 hellgold, 5 orange, 4 rotorange, 13 rot, 3 dunkelrot, 2 weinrot."""
import numpy as np

W = 64
RAMP = [12, 12, 14, 14, 6, 5, 5, 4, 13, 3, 2]
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def blob(h, seed=1):
    rng = np.random.default_rng(seed + h)
    a = np.zeros((h, W), np.uint8)
    r = (h - 1) / 2.0
    cx = r + 1                       # Mitte des runden Kopfes
    for y in range(h):
        dy = abs(y - r) / max(r, 1)
        for x in range(W):
            if x < cx:                                  # runder Kopf
                dx = (cx - x) / (r + 0.5)
                if dx * dx + dy * dy > 1.0:
                    continue
            t = x / (W - 1)                             # 0 = Kopf, 1 = Spitze
            half = 1.0 - 0.25 * t ** 1.5                # wird nach vorn leicht schmaler
            if dy > half:
                continue
            # Ausfransen: vorn und am Rand immer mehr Loecher (geordnet + etwas Zufall)
            fray = max(0.0, (t - 0.45) / 0.55) ** 1.3 * 1.15 + max(0.0, dy - 0.75) * 1.6
            if fray > 0.03 and fray > BAYER[y % 4, x % 4] + rng.uniform(-0.12, 0.12):
                continue
            heat = 0.62 * t + 0.55 * dy ** 1.6 + 0.08 * max(0.0, (cx - x) / cx)
            k = int(np.clip(heat, 0, 0.999) * len(RAMP) + (BAYER[y % 4, x % 4] - 0.5) * 1.2)
            a[y, x] = RAMP[int(np.clip(k, 0, len(RAMP) - 1))]
    return a


def asm():
    """Bitplane-Daten fuer bob_add: 4 Woerter breit (Platz fuer die Verschiebung), Daten und Maske,
    je Hoehe nach rechts (lasR) und nach links (lasL)."""
    out = "; Laser: breiter Feuerstoss 64 x 20/28/36 (aus flameshot.py)\n"
    for h in (20, 28, 36):
        b = blob(h)
        for tag, arr in (("R", b), ("L", b[:, ::-1])):
            d = ""; m = ""
            for row in arr:
                full = np.zeros(80, np.uint8); full[:W] = row
                for p in range(4):
                    bits = ((full >> p) & 1)
                    ws = [int("".join(map(str, bits[i * 16:(i + 1) * 16])), 2) for i in range(5)]
                    d += "\tdc.w\t" + ",".join(f"${v:04x}" for v in ws) + "\n"
                mk = (full > 0).astype(np.uint8)
                ws = [int("".join(map(str, mk[i * 16:(i + 1) * 16])), 2) for i in range(5)]
                m += ("\tdc.w\t" + ",".join(f"${v:04x}" for v in ws) + "\n") * 4
            out += f"las{tag}g{h}:\n{d}las{tag}m{h}:\n{m}"
    return out


if __name__ == "__main__":
    from PIL import Image
    import mock
    pal = np.array([(0, 0, 0)] + [tuple(c) for c in mock.FG], np.uint8)
    rows = [blob(h) for h in (20, 28, 36)]
    S = np.zeros((92, W + 4), np.uint8); y = 2
    for r in rows:
        S[y:y + r.shape[0], 2:2 + W] = r; y += r.shape[0] + 2
    Image.fromarray(pal[S]).resize(((W + 4) * 10, 700), Image.NEAREST).save("/tmp/flame.png")
