"""0.104 (soleil0815: "mach die Waffen anstaendig vom Sound - es soll so klingen, wofuer es steht"):
eigene Waffenklaenge, alle 11025 Hz (Paula-Periode 322), 8 Bit. Massstab ist die Bombe: satt, mit Bass,
nicht schrill, nicht zerhackt. Jeder Klang hat einen kurzen Anschlag (Transient), einen Koerper und einen
weichen Ausklang; gesaettigt mit tanh, damit er auf 8 Bit laut und voll bleibt."""
import numpy as np

SR = 11025
_rng = np.random.default_rng(104)


def _t(sec):
    n = int(sec * SR)
    return np.arange(n) / SR


def _lp(x, a):
    """einfacher Tiefpass (a 0..1, klein = dunkel); a darf ein Array sein (wandernder Filter)"""
    y = np.zeros_like(x); s = 0.0
    a = np.broadcast_to(np.asarray(a, float), x.shape)
    for i in range(len(x)):
        s += a[i] * (x[i] - s)
        y[i] = s
    return y


def _noise(n):
    return _rng.uniform(-1, 1, n)


def _sweep(f0, f1, t, k):
    """Tonhoehe faellt exponentiell von f0 nach f1 (Phase integriert)"""
    f = f1 + (f0 - f1) * np.exp(-t * k)
    return 2 * np.pi * np.cumsum(f) / SR


def _out(x, drive=1.6, fade=0.004):
    x = np.tanh(x * drive)
    n = len(x); k = max(1, int(fade * SR))
    x[-k:] *= np.linspace(1, 0, k)
    x = x / max(1e-9, np.abs(x).max())
    b = (x * 124).astype(np.int8).tobytes()
    return b + b"\0" * (len(b) % 2)


def missile():
    """Rakete: Zuend-Plopp, dann fauchender Antrieb, der wegzieht (0,3 s)"""
    t = _t(0.3)
    pop = np.sin(_sweep(220, 70, t, 50)) * np.exp(-t * 40)
    a = np.clip(0.06 + 0.5 * t, 0.06, 0.4)
    hiss = _lp(_noise(len(t)), a) - _lp(_lp(_noise(len(t)), 0.03), 0.03) * 0.5
    hiss *= np.minimum(1, t * 60) * np.exp(-t * 6)
    rumble = np.sin(_sweep(90, 60, t, 4)) * np.exp(-t * 7) * 0.5
    return _out(pop * 1.2 + hiss * 1.6 + rumble, 1.8)


def chain():
    """Kettenblitz: schweres elektrisches Krachen - Entladung, die springt (drei Schlaege), Brummen (0,5 s)"""
    t = _t(0.5)
    n = len(t)
    x = np.zeros(n)
    for k, (t0, amp) in enumerate(((0.0, 1.0), (0.13, 0.8), (0.27, 0.65))):
        i0 = int(t0 * SR)
        tt = t[: n - i0]
        crack = _noise(len(tt)) * np.exp(-tt * 22) * (0.5 + 0.5 * (_rng.random(len(tt)) < 0.35))
        crack = crack - _lp(crack, 0.05)                  # Knistern: Hochpass
        boom = np.sin(_sweep(120, 45, tt, 20)) * np.exp(-tt * 16)
        x[i0:] += amp * (crack * 0.9 + boom * 0.9)
    buzz = np.sign(np.sin(2 * np.pi * 50 * t)) * 0.15 * np.exp(-t * 4)
    x += _lp(buzz, 0.2)
    return _out(x, 1.7)
