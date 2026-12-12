"""0.144: Bausteine fuer die Hintergrundgeraeusche (atmo.py) - Grollen im Fels, Kettenrasseln.

Frueher Teil von musicpack.py (gesampelte Musik). Seit 0.144 sind alle Stuecke gespielt (tracker/songs.py),
die gesampelte Musik ist komplett raus - geblieben sind nur diese Geraeusch-Bausteine.
"""
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
_rng = np.random.default_rng(77)     # atmo.py setzt den Zufall je Level neu


def lp(x, fc, order=2):
    return sosfilt(butter(order, min(fc, SR * 0.45), fs=SR, output="sos"), x)


def noise(n):
    return _rng.uniform(-1, 1, n)


def rumble(n=int(SR * 2.2)):
    """fernes Grollen im Fels"""
    t = np.arange(n) / SR
    return lp(noise(n), 90) * 6 * np.sin(np.pi * t / t[-1]) ** 2


def chains(n=int(SR * 0.6)):
    """Kettenrasseln: viele kleine Metallklicks"""
    x = np.zeros(n)
    for _ in range(14):
        p = int(_rng.uniform(0, n - 400))
        f = _rng.uniform(2500, 4200); m = 400; t = np.arange(m) / SR
        x[p:p + m] += np.sin(2 * np.pi * f * t) * np.exp(-t / 0.006) * _rng.uniform(0.4, 1)
    return x
