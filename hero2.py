"""Held im neuen Stil (forge): 26 Bilder 48 x 48 wie bisher (0-9 Lauf, 10 Sprung, 11 Stand, 12 Hocke, dann gespiegelt)."""
import numpy as np
import mock

PAL = [tuple(c) for c in mock.HERO]
DUCK_DY = 7


def frames():
    fr = [mock.hero(i / 10.0) for i in range(10)]
    fr += [mock.hero(None, "jump"), mock.hero(None), mock.hero(None, "duck")]
    return fr


def rim_light(f):
    """1-Pixel-Lichtkante: Licht von oben links. Direkt innerhalb der dunklen Kontur wird die Ruestung
    eine Stufe heller (Gunmetal -> helles Stahlgrau), damit der Held sich auch vor dunklen Waenden abhebt."""
    f = np.array(f, np.uint8)
    op = f > 0
    edge = op & ~(np.roll(op, 1, 0) & np.roll(op, -1, 0) & np.roll(op, 1, 1) & np.roll(op, -1, 1))
    up = np.roll(edge, 1, 0); left = np.roll(edge, 1, 1)
    up[0, :] = False; left[:, 0] = False
    cand = op & ~edge & (up | left)
    step = {2: 4, 3: 5, 12: 4, 4: 5}           # dunkle Ruestungstoene -> hellere
    out = f.copy()
    for a, b in step.items():
        out[cand & (f == a)] = b
    return out


def build_hero():
    import gen
    fr = [rim_light(f) for f in frames()]
    fr = fr + [f[:, ::-1] for f in fr]
    parr = np.array(PAL, float) / 255
    prev = np.concatenate([np.where((f > 0)[..., None], parr[np.maximum(f.astype(int) - 1, 0)], 0.1) for f in fr[:13]], axis=1)
    return gen.encode_hero_frames(fr), PAL, len(fr), prev
