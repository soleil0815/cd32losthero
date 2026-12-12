"""0.86: soleil0815s Gemini-Geraeusche (sfxgem/*.wav, 22050 Hz, je Klang mehrfach mit Pausen dazwischen).

segments(): die einzelnen Treffer finden. take(): einen Treffer als 8-Bit-Sample fuer Paula aufbereiten.
"""
import os, wave
import numpy as np
from scipy.signal import resample_poly

HERE = os.path.dirname(os.path.abspath(__file__))
PAL = 3546895


def load(name):
    w = wave.open(os.path.join(HERE, "sfxgem", name + ".wav"))
    sr, ch, sw, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
    x = np.frombuffer(w.readframes(n), {1: np.uint8, 2: np.int16}[sw]).astype(float)
    if sw == 1:
        x -= 128
    x = x.reshape(-1, ch).mean(1)
    return x / (np.abs(x).max() + 1e-9), sr


def segments(x, sr, thr=0.05, gap=0.3):
    hop = int(sr * 0.01)
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x) - hop, hop)])
    on = e > thr
    g = int(gap / 0.01)
    segs = []
    i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j:j + g].any():
                j += 1
            segs.append((max(0, i * hop - int(sr * 0.004)), min(len(x), j * hop + int(sr * 0.02))))
            i = j
        else:
            i += 1
    return segs


def take(name, idx, period=322, maxlen=None, gain=1.0, punch=1.3):
    """Treffer idx aus Datei name -> int8-Bytes (gerade Laenge) fuer Periode period"""
    x, sr = load(name)
    a, b = segments(x, sr)[idx]
    y = x[a:b]
    rate = PAL / period
    y = resample_poly(y, int(round(rate)), sr)
    if maxlen:
        y = y[:maxlen]
    y = y / (np.abs(y).max() + 1e-9)
    y = np.tanh(y * punch * gain) / np.tanh(punch)                # knackig verdichten
    f = min(len(y) // 4, int(rate * 0.012))
    y[-f:] *= np.linspace(1, 0, f)
    q = np.clip(np.round(y * 124), -128, 127).astype(np.int8)
    if len(q) % 2:
        q = np.append(q, np.int8(0))
    return q.tobytes()


BOSSFILE = {1: "sfx_boss1", 3: "sfx_boss2", 4: "sfx_boss3", 2: "sfx_boss4", 5: "sfx_boss5"}   # Level-Datei -> Boss


def boss_blob(n, full=True):
    """Auftritt, Angriff, Tod des Bosses von Level-Datei n, 11 kHz. Kopf: 3 Laengen in Worten, 0.
    0.104: full=False (Abschnitt ohne Boss, Diskette 1 ist voll): nur der Auftritt (das Gebruell bei der Verfolgung),
    Angriff und Tod als ein Wort Stille - nie Laenge 0 (Paula spielte sonst 128 KB)."""
    nm = BOSSFILE.get(n, "sfx_boss1")          # 0.125: Tal (kein Boss) - nur das kurze Gebruell
    a = take(nm, 0, maxlen=int(PAL / 322 * 1.0))
    if not full:
        import struct
        return struct.pack(">HHHH", len(a) // 2, 1, 1, 0) + a + bytes(4)
    s = take(nm, 3, maxlen=int(PAL / 322 * 0.45))
    d = take(nm, 6, maxlen=int(PAL / 322 * 1.1))
    import struct
    return struct.pack(">HHHH", len(a) // 2, len(s) // 2, len(d) // 2, 0) + a + s + d
