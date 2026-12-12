"""0.106: eigene Klaenge (8287 Hz, 8 Bit, wie deco_gfx.synth_sfx).
Faehigkeiten (soleil0815: "mach du die Sounds"): dash, hook, claw, ball, aegis.
Gegner Giesserei: hiss (Schweissbrenner der Funkendrohne), raise (Hammer holt aus), slam (Bodenschlag), spit (Glutklumpen).
Gegner Labor: growl (Tankmutant duckt sich)."""
import numpy as np
from scipy import signal

SR = 8287
_rng = np.random.default_rng(1060)


def _t(sec):
    return np.arange(int(SR * sec)) / SR


def _bp(x, lo, hi, order=2):
    b, a = signal.butter(order, [lo / (SR / 2), min(0.97, hi / (SR / 2))], "band")
    return signal.lfilter(b, a, x)


def _lp(x, f, order=2):
    b, a = signal.butter(order, f / (SR / 2))
    return signal.lfilter(b, a, x)


def _sweep(t, f0, f1, curve=1.0):
    f = f0 + (f1 - f0) * (t / t[-1]) ** curve
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def _att(t, a):
    return np.minimum(1, t / a)


def make(k):
    nz = _rng.uniform(-1, 1, 40000)
    if k == "dash":        # Duesenstoss: Rauschen gleitet hoch, tiefer Schub darunter, kurzer Ausklang
        t = _t(0.30)
        n = nz[:len(t)]
        lo = np.concatenate([_bp(n[i:i + 128], 300 + 2600 * i / len(t), 900 + 3200 * i / len(t)) for i in range(0, len(t), 128)])[:len(t)]
        y = lo * _att(t, 0.02) * np.exp(-t * 7) + 0.5 * _sweep(t, 90, 160) * np.exp(-t * 10)
    elif k == "hook":      # Abschuss: metallisches "Tschunk" + Seil surrt
        t = _t(0.26)
        y = (np.sin(2 * np.pi * 880 * t) * 0.6 + np.sin(2 * np.pi * 1310 * t) * 0.4) * np.exp(-t * 30)
        y += _bp(nz[:len(t)], 1500, 3600) * 0.7 * np.exp(-t * 9) * (0.6 + 0.4 * np.sin(2 * np.pi * 55 * t))
    elif k == "claw":      # greift: kurzes, helles Einrasten
        t = _t(0.13)
        y = _bp(nz[:len(t)], 1800, 3900) * np.exp(-t * 45) + 0.8 * np.sin(2 * np.pi * 1650 * t) * np.exp(-t * 38)
        y[int(SR * 0.05):] += 0.6 * np.sin(2 * np.pi * 2200 * t[:len(t) - int(SR * 0.05)]) * np.exp(-t[:len(t) - int(SR * 0.05)] * 50)
    elif k == "ball":      # zur Kugel einrollen: Servo surrt nach unten, dumpfes Klacken
        t = _t(0.24)
        y = 0.7 * np.sign(_sweep(t, 620, 240)) * np.exp(-t * 6) * 0.5
        y = _lp(y, 1800)
        y[-int(SR * 0.06):] += np.sin(2 * np.pi * 180 * t[:int(SR * 0.06)]) * np.exp(-t[:int(SR * 0.06)] * 40)
    elif k == "aegis":     # Schutzschild: weicher Akkord schwillt an, Schimmer
        t = _t(0.30)
        y = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((392, 0.5), (587, 0.4), (784, 0.3), (1176, 0.2)))
        y = y * (1 + 0.35 * np.sin(2 * np.pi * 9 * t)) * _att(t, 0.06) * np.exp(-t * 6)
        y += _bp(nz[:len(t)], 2500, 3900) * 0.15 * np.exp(-t * 6)
    elif k == "hiss":      # Schweissbrenner zuendet: Ploppen, dann scharfes Zischen
        t = _t(0.30)
        y = _bp(nz[:len(t)], 2200, 3950, 3) * _att(t, 0.03) * np.minimum(1, (t[-1] - t) / 0.08)
        y += 0.8 * np.sin(2 * np.pi * np.cumsum(220 * np.exp(-t * 25) + 60) / SR) * np.exp(-t * 30)
    elif k == "raise":     # Hammer holt aus: Servo knarzt hoch
        t = _t(0.20)
        y = _lp(np.sign(_sweep(t, 110, 260)), 1200) * 0.6 * _att(t, 0.02) * np.minimum(1, (t[-1] - t) / 0.05)
        y += _bp(nz[:len(t)], 600, 1400) * 0.25
    elif k == "slam":      # Bodenschlag: tiefer Wumms + Metallklirren + Funkenprasseln
        t = _t(0.34)
        y = np.sin(2 * np.pi * np.cumsum(120 * np.exp(-t * 9) + 38) / SR) * np.exp(-t * 9) * 1.2
        y += (np.sin(2 * np.pi * 1230 * t) + np.sin(2 * np.pi * 1870 * t)) * 0.25 * np.exp(-t * 22)
        y += (_rng.random(len(t)) < 0.03) * _rng.uniform(-1, 1, len(t)) * np.exp(-t * 6) * 1.2
    elif k == "spit":      # Glutklumpen: nasses Spucken
        t = _t(0.18)
        y = _bp(nz[:len(t)], 500, 2200) * np.exp(-t * 20) + 0.7 * _sweep(t, 300, 90) * np.exp(-t * 18)
    elif k == "growl":     # Tankmutant duckt sich: kehliges Knurren
        t = _t(0.26)
        car = np.sign(np.sin(2 * np.pi * np.cumsum(70 + 15 * np.sin(2 * np.pi * 7 * t)) / SR))
        y = _lp(car * (0.6 + 0.4 * _rng.uniform(0, 1, len(t))), 900) * _att(t, 0.04) * np.minimum(1, (t[-1] - t) / 0.06)
    else:
        raise KeyError(k)
    y = y / (np.abs(y).max() + 1e-9) * 0.95
    b = np.clip(np.round(y * 127), -128, 127).astype(np.int8).tobytes()
    return b"\0\0" + b + b"\0" * (len(b) % 2)


ABIL = ("dash", "hook", "claw", "ball", "aegis")
ENEMY = {"hiss": 3, "raise": 3, "slam": 3, "spit": 3, "growl": 4}    # 0.149 (soleil0815): Scanner-Piepton "Duedued" beim Erfassen raus    # nur dort gebraucht (sonst Nullen)


def preview(path):
    import soundfile as sf
    parts = []
    for k in ABIL + tuple(ENEMY):
        y = np.frombuffer(make(k), np.int8).astype(float) / 128
        parts += [y, np.zeros(int(SR * 0.25))]
    sf.write(path, np.concatenate(parts), SR)
