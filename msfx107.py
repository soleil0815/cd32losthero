"""0.108: soleil0815s eigene Klaenge (MP3 vom 27.11.): Landen, Laserschuss, Rebound, normaler Schuss.
Mono, auf die Abspielrate des Spiels umgerechnet, Stille vorn/hinten weg, auf volle Lautstaerke gebracht (leicht
verdichtet), weich ausgeblendet. Laenge begrenzt (Speicher ist knapp)."""
import os
import subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sfx", "michael107")
SPEC = {"land": (16574, 0.09), "laser": (11025, 0.25), "rebound": (11025, 0.28), "shot": (11025, 0.06)}


def load(name):
    rate, maxlen = SPEC[name]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(SRC, name + ".mp3"), "-ac", "1", "-ar",
                          str(rate), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(float)
    a = np.abs(x); pk = a.max()
    i0 = int(np.argmax(a > pk * 0.04)); i1 = len(a) - int(np.argmax(a[::-1] > pk * 0.02))
    x = x[i0:i1][:int(rate * maxlen)]
    x = x / (np.abs(x).max() + 1e-9)
    x = np.tanh(x * 1.6) / np.tanh(1.6)              # etwas dichter - setzt sich gegen Explosionen durch
    f = min(len(x) // 3, int(rate * 0.015))
    x[-f:] *= np.linspace(1, 0, f)
    b = np.clip(np.round(x * 124), -127, 127).astype(np.int8).tobytes()
    return b + b"\0" * (len(b) % 2)


if __name__ == "__main__":
    for k in SPEC:
        print(k, len(load(k)))


# ---------------------------------------------------------------- 0.109
def bounce_rev():
    """0.109 (soleil0815: "das Rebound-Sample rueckwaerts"): Abprall an der Wand = Anfang des Rebound-Klangs
    rueckwaerts (schnellt in den Aufprall hinein), so gekuerzt, dass der Aufprall sofort zu hoeren ist."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(SRC, "rebound.mp3"), "-ac", "1", "-ar",
                          "11025", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(float)
    a = np.abs(x); i0 = int(np.argmax(a > a.max() * 0.04))
    seg = x[i0:i0 + int(11025 * 0.11)][::-1].copy()        # 0,11 s: rueckwaerts schwillt es in den Aufprall
    seg = seg / (np.abs(seg).max() + 1e-9)
    seg = np.tanh(seg * 1.4) / np.tanh(1.4)
    n = len(seg); f = int(11025 * 0.004)
    seg[:f] *= np.linspace(0.35, 1, f)                      # kein Knacks, aber auch kein leiser Anlauf
    seg[-f:] *= np.linspace(1, 0, f)
    b = np.clip(np.round(seg * 118), -127, 127).astype(np.int8).tobytes()
    return b + b"\0" * (len(b) % 2)


def wave_hum():
    """0.109 (soleil0815: "Welle klingt nicht nach Welle", "nie schrill, nie nervig"): weiches, tiefes Summen, das im
    Zickzack auf und ab schwingt (wie der Schuss) - 0,22 s, nur Grundton + zwei leise Obertoene, unter 1,5 kHz."""
    sr = 11025
    t = np.arange(int(sr * 0.22)) / sr
    f = 120 * (1 + 0.22 * np.sin(2 * np.pi * 11 * t)) * (1 - 0.25 * t)   # schwingt auf und ab, sinkt leicht
    ph = 2 * np.pi * np.cumsum(f) / sr
    x = np.sin(ph) + 0.35 * np.sin(2 * ph + 0.4) + 0.12 * np.sin(3 * ph + 1.1)
    trem = 0.75 + 0.25 * np.sin(2 * np.pi * 11 * t + 1.2)
    env = np.minimum(1, t / 0.012) * np.exp(-t * 9)
    x = x * trem * env
    x = np.tanh(x * 1.3) / np.tanh(1.3)
    x[-int(sr * 0.01):] *= np.linspace(1, 0, int(sr * 0.01))
    b = np.clip(np.round(x / np.abs(x).max() * 112), -127, 127).astype(np.int8).tobytes()
    return b + b"\0" * (len(b) % 2)


def scream():
    """0.109 (soleil0815: Sterbeschrei, eigene Aufnahme "Neue Aufnahme 8"): 0,78 s ab dem Einsatz, wie durch den Helm -
    enger Mittenbereich, kurze Reflexionen im Visier, ganz leichte Verdichtung, leises Funkknistern. 8287 Hz
    (Periode 428), 1 dB Luft - nicht uebersteuert (soleil0815: "kratzt")."""
    from scipy import signal
    sr = 22050
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(HERE, "sfx", "michael108", "schrei.m4a"),
                          "-ss", "0.82", "-t", "0.78", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(float); x /= np.abs(x).max()
    b, a = signal.butter(4, [450 / (sr / 2), 2200 / (sr / 2)], "band"); y = signal.lfilter(b, a, x)
    b, a = signal.iirpeak(950 / (sr / 2), 4); y += signal.lfilter(b, a, y)
    out = y.copy()
    for d, g in ((0.0021, 0.5), (0.0037, 0.4), (0.0058, 0.3), (0.0083, 0.2)):
        k = int(sr * d); out[k:] += g * y[:-k]
    out /= np.abs(out).max()
    out = np.tanh(out * 2.0) / np.tanh(2.0)            # 0.110 (soleil0815: "ein bisschen zu leise"): dichter = lauter
    rng = np.random.default_rng(3)
    cr = (rng.random(len(out)) < 0.0025) * rng.uniform(-1, 1, len(out))
    b, a = signal.butter(2, [1200 / (sr / 2), 3500 / (sr / 2)], "band"); cr = signal.lfilter(b, a, cr)
    out = out + cr * 0.08 / (np.abs(cr).max() + 1e-9)
    f = int(sr * 0.18); out[-f:] *= np.linspace(1, 0, f)
    b, a = signal.butter(6, 3600 / (sr / 2)); out = signal.filtfilt(b, a, out)
    y8 = signal.resample_poly(out, 8287, sr)
    y8 *= 0.89 / np.abs(y8).max()
    bb = np.clip(np.round(y8 * 127), -127, 127).astype(np.int8).tobytes()
    return bb + b"\0" * (len(bb) % 2)
