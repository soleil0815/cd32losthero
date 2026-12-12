#!/usr/bin/env python3
"""Sprachsamples fuer Extras (Turrican-artig: tiefe, metallische Roboterstimme).

Erzeugt build/speech.bin (8-Bit signed, ~9 kHz) und build/speech.i
(Tabelle: Offset.l, Laenge in Woertern.w, Dauer in Bildern.w je Satz).
Benoetigt espeak-ng; ohne espeak-ng bricht der Bau ab (0.158).
"""
import os, shutil, subprocess, tempfile, wave
import numpy as np

RATE = 7400                            # 0.101: 7,4 kHz (vier neue Ansagen - Chip-RAM-Grenze), vorher 8287
PERIOD = round(3546895 / RATE)          # PAL-Takt
PHRASES = ["power up", "laser", "wave gun", "rebound", "energy",
           "extra life", "satellite", "warning", "game over", "continue?",
           "stage clear",            # 0.102: "the lost hero" (nur Soundtest) entfernt - Speicher
          
           "missiles", "shield", "force pod", "bomb"]      # 0.101 (soleil0815): eigene Ansage je Extra


def say(text):
    with tempfile.TemporaryDirectory() as d:
        fn = os.path.join(d, "s.wav")
        subprocess.run(["espeak-ng", "-v", "en-us+m3", "-s", "165", "-p", "42", "-g", "0", "-k", "20",
                        "-a", "200", "-w", fn, text.upper() + "!"], check=True)       # 0.47: zackig, befehlend
        with wave.open(fn) as w:
            sr = w.getframerate()
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    # Tonhoehe unveraendert lassen (Faktor 1.0), nur leicht straffen
    t = np.arange(0, len(x) - 1, 1.03)          # 0.45: etwas dunkler, dafuer klarer (kaum noch Metall-Effekt)          # seit 0.43 deutlich hoeher: helle Frauenstimme, noch verstaendlich
    x = np.interp(t, np.arange(len(x)), x)
    # metallischer Klang: Ringmodulation leicht beimischen + kurzer Kammfilter
    n = np.arange(len(x)) / sr
    x = 0.96 * x + 0.04 * x * np.sin(2 * np.pi * 80 * n)   # nur ein Hauch Metall: verstaendlich bleiben
    d = int(sr * 0.006)
    y = x.copy()
    y[d:] += 0.10 * x[:-d]
    # Stille abschneiden
    a = np.abs(y)
    idx = np.where(a > 0.02 * a.max())[0]
    y = y[max(idx[0] - 40, 0):idx[-1] + 200]
    # auf 9 kHz bringen
    m = int(len(y) * RATE / sr)
    y = np.interp(np.linspace(0, len(y) - 1, m), np.arange(len(y)), y)
    # Hoehen anheben: Konsonanten bleiben bei 8 Bit verstaendlich
    y = np.append(y[:1], y[1:] - 0.55 * y[:-1])
    # sanft komprimieren und normalisieren (knackig wie Paula-Samples)
    y = np.tanh(2.6 * y / np.abs(y).max())            # kraeftig verdichten: klingt bestimmter
    y = y / np.abs(y).max() * 0.97
    s = np.clip(np.round(y * 127), -127, 127).astype(np.int8)
    if len(s) & 1:
        s = np.append(s, np.int8(0))
    return s.tobytes()


def build(outdir="build"):
    data = b""
    tab = []
    # 0.158: ohne espeak-ng NICHT still weiterbauen - 0.157 wurde so ohne Sprachausgabe ausgeliefert.
    if not shutil.which("espeak-ng"):
        raise SystemExit("FEHLER: espeak-ng fehlt - ohne entsteht ein Spiel ohne Sprachausgabe (apt-get install espeak-ng)")
    if True:
        for p in PHRASES:
            s = say(p)
            tab.append((len(data), len(s) // 2, len(s) * 50 // RATE + 2))
            data += s
    if not data:
        data = b"\0\0"
    with open(os.path.join(outdir, "speech.bin"), "wb") as f:
        f.write(data)
    with open(os.path.join(outdir, "speech.i"), "w") as f:
        f.write(f"SPEECH_PER\tequ\t{PERIOD}\nNSPEECH\tequ\t{len(tab)}\n")
        f.write("speechtab:\n")
        for o, l, fr in tab:
            f.write(f"\tdc.l\t{o}\n\tdc.w\t{l},{fr}\n")
        f.write("\tdc.l\t0\n\tdc.w\t0,0\n")
    return len(data)


if __name__ == "__main__":
    print("speech bytes", build())
