"""0.87: Hintergrundgeraeusche je Level fuer atmo.s (laufen nur bei Musik aus).

blob(n) -> Bytes: Kopf (64 Bytes) + Samples. Kanal 2 spielt die Schleife, Kanal 3 die Einzelgeraeusche.
Leise und sparsam (soleil0815: "die sollten nicht nerven, nie alles ueberlagern").
"""
import struct
import numpy as np
from scipy.signal import resample_poly
import geraeusch as mp            # 0.144: Geraeusch-Bausteine (musicpack.py ist raus)
import sfxgem

PAL = 3546895
SR = mp.SR


def to8(x, period, gain=1.0):
    rate = PAL / period
    y = resample_poly(x, int(round(rate)), SR)
    y = y / (np.abs(y).max() + 1e-9) * gain
    q = np.clip(np.round(y * 120), -128, 127).astype(np.int8)
    if len(q) % 2:
        q = np.append(q, np.int8(0))
    return q.tobytes()


def loop(x, fade):
    """nahtlose Schleife: Ende in den Anfang ueberblenden"""
    n = len(x) - fade
    y = x[:n].copy()
    w = np.linspace(0, 1, fade)
    y[:fade] = x[:fade] * w + x[n:] * (1 - w)
    return y


def from_gem(name, idx):
    x, sr = sfxgem.load(name)
    a, b = sfxgem.segments(x, sr)[idx]
    return resample_poly(x[a:b], SR, sr)


def gem_drop():
    """0.95: ein Tropfen aus soleil0815s tropfen_hoehle.wav (0,10-0,58 s), 8287 Hz - mit Periode 500 tiefer gespielt"""
    import soundfile as sf
    x, sr = sf.read("/home/claude/lh/assets/gemini/sfx/tropfen_hoehle.wav")
    if x.ndim > 1:
        x = x.mean(1)
    y = x[int(sr * 0.10):int(sr * 0.58)].copy()
    f = int(sr * 0.12)
    y[-f:] *= np.linspace(1, 0, f)
    y = resample_poly(y, 8287, sr)
    y = y / (np.abs(y).max() + 1e-9)
    q = np.clip(np.round(y * 120), -128, 127).astype(np.int8)
    if len(q) % 2:
        q = np.append(q, np.int8(0))
    return q.tobytes()


# ---------------------------------------------------------------- 0.97: dichtere Kulisse mit eingebackenem Hall
def verb(x, kind):
    """Hall je Ort (SR): cave = lang und dunkel, foundry = kurzer Metallhall, lab = eng und trocken"""
    from scipy.signal import lfilter, butter
    rng = np.random.default_rng(3)
    T, pre, lp, mix = {"cave": (1.4, 0.06, 1800, 0.55), "foundry": (0.6, 0.02, 4500, 0.45),
                       "lab": (0.28, 0.01, 6000, 0.3)}[kind]
    n = int(SR * T)
    t = np.arange(n) / SR
    ir = rng.uniform(-1, 1, n) * np.exp(-t * 6.9 / T)
    ir[:int(SR * pre)] = 0
    b, a = butter(2, lp / (SR / 2))
    ir = lfilter(b, a, ir)
    if kind == "foundry":                                  # metallisch: Kammfilter-Resonanz
        d = int(SR * 0.0071)
        ir[d:] += ir[:-d] * 0.6
    wet = np.convolve(x, ir)[:len(x) + n]
    wet = np.pad(wet, (0, len(x) + n - len(wet)))
    wet /= np.abs(wet).max() + 1e-9
    y = np.concatenate([x, np.zeros(n)]) + wet * mix * np.abs(x).max()
    return y


def lowloop(sec, kind):
    """leise Grundkulisse als Schleife: Hoehle Wind, Giesserei Maschinenbrummen, Labor Netzbrummen"""
    from scipy.signal import lfilter, butter
    rng = np.random.default_rng(11)
    n = int(SR * sec)
    t = np.arange(n) / SR
    if kind == "cave":
        b, a = butter(2, [120 / (SR / 2), 700 / (SR / 2)], "band")
        x = lfilter(b, a, rng.uniform(-1, 1, n)) * (0.6 + 0.4 * np.sin(2 * np.pi * t / sec))
    elif kind == "foundry":
        x = sum(np.sin(2 * np.pi * f * t) * g for f, g in ((55, 1.0), (110, 0.5), (165, 0.25)))
        b, a = butter(2, 400 / (SR / 2))
        x = x * 0.6 + lfilter(b, a, rng.uniform(-1, 1, n)) * 2.0
        x *= 0.8 + 0.2 * np.sin(2 * np.pi * 2 * t / sec)
    else:
        x = sum(np.sin(2 * np.pi * f * t) * g for f, g in ((100, 1.0), (200, 0.4), (300, 0.2), (3000, 0.05)))
    return loop(x, int(SR * 0.25))


def growl(sec=0.9):
    """fernes Tier in der Tiefe: tiefes, rauhes Knurren"""
    from scipy.signal import lfilter, butter
    n = int(SR * sec); t = np.arange(n) / SR
    f = 70 + 25 * np.sin(2 * np.pi * 3 * t) * np.exp(-t)
    ph = np.cumsum(f) / SR
    saw = 2 * (ph % 1) - 1
    rng = np.random.default_rng(2)
    x = saw * (1 + 0.5 * rng.uniform(-1, 1, n))
    b, a = butter(2, [200 / (SR / 2), 900 / (SR / 2)], "band")
    x = lfilter(b, a, x) * np.sin(np.pi * t / sec) ** 0.7
    return x


def trickle(sec=0.7):
    """rieselnde Steinchen"""
    rng = np.random.default_rng(4)
    n = int(SR * sec); x = np.zeros(n)
    for k in range(14):
        p = int(rng.uniform(0, n - 400)); L = int(rng.uniform(80, 300))
        x[p:p + L] += rng.uniform(-1, 1, L) * np.exp(-np.arange(L) / (L / 4)) * rng.uniform(0.3, 1)
    return x


def clang(f0=180.0, sec=0.8):
    """Hammerschlag auf Stahl: unharmonische Teiltoene"""
    n = int(SR * sec); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f0 * r * t) * np.exp(-t * d) * g
            for r, d, g in ((1, 5, 1.0), (2.76, 7, 0.6), (5.4, 11, 0.4), (8.9, 16, 0.25), (13.3, 22, 0.15)))
    x[:int(SR * 0.004)] += np.random.default_rng(1).uniform(-1, 1, int(SR * 0.004)) * 1.5
    return x


def bleep():
    """Labor: kurze Rechner-Pieptoene"""
    rng = np.random.default_rng(8)
    out = []
    for k in range(4):
        f = rng.choice([880, 1175, 1320, 1760]); L = int(SR * 0.05)
        t = np.arange(L) / SR
        out += [np.sign(np.sin(2 * np.pi * f * t)) * 0.35 * np.exp(-t * 20), np.zeros(int(SR * 0.04))]
    return np.concatenate(out)


# ---------------------------------------------------------------- 0.125: Labor-Kulisse (soleil0815: "Stimmung erzeugen,
# aber nicht nerven" - selten, zufaellig, keine Endlosschleife): Maschine, Tank, Lueftung, Funken, Grollen, Tuer
def _env(n, att, rel):
    e = np.ones(n)
    a_, r_ = int(n * att), int(n * rel)
    if a_:
        e[:a_] = np.linspace(0, 1, a_)
    if r_:
        e[-r_:] = np.linspace(1, 0, r_)
    return e


def lab_hum(sec=1.6):
    """Maschine laeuft kurz an und wieder aus: tiefes Brummen, das anschwillt und abebbt"""
    n = int(SR * sec); t = np.arange(n) / SR
    f = 50 + 8 * np.sin(np.pi * t / sec)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph) + 0.12 * np.sign(np.sin(6 * ph))
    return x * np.sin(np.pi * t / sec) ** 1.5


def lab_bubble(sec=0.9):
    """Blubbern im Tank: ein paar aufsteigende Blasen"""
    rng = np.random.default_rng(21)
    n = int(SR * sec); x = np.zeros(n)
    for k in range(7):
        p = int(rng.uniform(0, n - SR * 0.08)); L = int(SR * rng.uniform(0.03, 0.07))
        t = np.arange(L) / SR
        f = rng.uniform(260, 420) * (1 + 3 * t / t[-1])
        x[p:p + L] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 40) * rng.uniform(0.5, 1)
    return x


def lab_hiss(sec=0.8):
    """Lueftung zischt kurz: gefiltertes Rauschen, weich ein und aus"""
    from scipy.signal import lfilter, butter
    rng = np.random.default_rng(22)
    n = int(SR * sec)
    b, a = butter(2, [900 / (SR / 2), 3500 / (SR / 2)], "band")
    return lfilter(b, a, rng.uniform(-1, 1, n)) * _env(n, 0.15, 0.6)


def lab_sparks(sec=0.45):
    """Funken an einem Kabel: kurzes Knistern"""
    rng = np.random.default_rng(23)
    n = int(SR * sec); x = np.zeros(n)
    for k in range(18):
        p = int(rng.uniform(0, n - 200)); L = int(rng.uniform(20, 120))
        x[p:p + L] += rng.uniform(-1, 1, L) * np.exp(-np.arange(L) / (L / 3)) * rng.uniform(0.3, 1)
    return x


def lab_door(sec=1.1):
    """ferne schwere Metalltuer: Gleiten, dann dumpfer Anschlag"""
    from scipy.signal import lfilter, butter
    rng = np.random.default_rng(24)
    n = int(SR * sec)
    b, a = butter(2, [150 / (SR / 2), 600 / (SR / 2)], "band")
    slide = lfilter(b, a, rng.uniform(-1, 1, n)) * _env(n, 0.2, 0.5) * 0.6
    slide[int(n * 0.55):] = 0
    hit = clang(68, sec * 0.45)
    b2, a2 = butter(2, 900 / (SR / 2))
    hit = lfilter(b2, a2, hit)
    x = slide
    p = int(n * 0.5)
    x[p:p + len(hit)] += hit[:n - p] * 1.4
    return x


def blob(n):
    mp._rng = np.random.default_rng(7 + n)
    # 0.88: nur vereinzelte leise Geraeusche. 0.97 (soleil0815: "ohne Musik ist das Spiel sehr leise - mehr
    # Atmosphaere, ruhig mit Hall"): leise Grundkulisse als Schleife + dichtere Einzelgeraeusche mit Hall.
    if n == 1:                                   # Hoehle: Wind, Tropfen (soleil0815s "plups"), Grollen, Knurren, Riesel
        lp_ = to8(lowloop(1.2, "cave"), 800)
        lp_per, lp_vol = 800, 7
        d = gem_drop()
        dv = np.frombuffer(d, np.int8).astype(float) / 128
        dv = resample_poly(dv, SR, 8287)
        shots = [(to8(verb(dv, "cave")[:int(SR * 0.85)], 500), 500, 40, 180, 360),
                 (to8(verb(mp.rumble(int(SR * 0.7)), "cave")[:int(SR * 1.0)], 800), 800, 22, 600, 900),
                 (to8(verb(growl(0.7), "cave")[:int(SR * 0.95)], 700), 700, 20, 800, 1000)]   # 0.98: Rieseln raus
    elif n == 3:                                 # Giesserei: Maschinenbrummen, Hammer, Dampf, Ketten, ferne Schlaege
        lp_ = to8(lowloop(1.2, "foundry"), 800)
        lp_per, lp_vol = 800, 8
        shots = [(to8(verb(clang(170), "foundry")[:int(SR * 1.0)], 500), 500, 26, 160, 260),
                 (to8(verb(from_gem("sfx_lava_dampf", 4)[:int(SR * 0.4)], "foundry")[:int(SR * 0.7)], 400), 400, 18, 300, 400),
                 (to8(verb(mp.chains(int(SR * 0.45)), "foundry")[:int(SR * 0.8)], 400), 400, 16, 400, 500),
                 (to8(verb(clang(95, 1.0), "foundry")[:int(SR * 1.2)], 600), 600, 22, 400, 600)]
    elif n == 4:                                 # 0.125 Labor: Maschine, Tank, Lueftung, Funken, fernes Grollen, ferne Tuer
        lp_ = to8(lowloop(1.0, "lab"), 600)      # (selten: im Mittel alle 12 s eins, nie zwei zugleich)
        lp_per, lp_vol = 600, 5
        shots = [(to8(verb(lab_hum(1.2), "lab")[:int(SR * 1.3)], 1400), 1400, 22, 320, 560),
                 (to8(verb(lab_bubble(0.7), "lab")[:int(SR * 0.8)], 600), 600, 16, 320, 560),
                 (to8(verb(lab_hiss(0.6), "lab")[:int(SR * 0.7)], 500), 500, 12, 320, 560),
                 (to8(verb(lab_sparks(), "lab")[:int(SR * 0.6)], 400), 400, 13, 320, 560),
                 (to8(verb(mp.rumble(int(SR * 0.9)), "cave")[:int(SR * 1.3)], 1200), 1200, 18, 320, 560),
                 (to8(verb(lab_door(), "foundry")[:int(SR * 1.2)], 900), 900, 20, 320, 560)]
    else:
        return bytes(64)
    # 0.98 (soleil0815: "das Rauschen ist zu haeufig"): keine Endlosschleife mehr - eine gut 1 s lange Schleife
    # hoert man sich wiederholen. Nur noch einzelne Geraeusche, seltener.
    lp_ = bytes(64)
    lp_vol = 0
    if n == 3:
        shots = [(s, per, vol, int(mind * 1.5), int(rng * 1.5)) for s, per, vol, mind, rng in shots]
    hdr = struct.pack(">HHHH", len(lp_) // 2, lp_per, lp_vol, len(shots))
    data = lp_
    for s, per, vol, mind, rng in shots:
        hdr += struct.pack(">HHHHHH", len(data) // 2, len(s) // 2, per, vol, mind, rng)
        data += s
    assert len(hdr) <= 96, len(hdr)               # 0.125: Kopf 96 Bytes (sechs Geraeusche im Labor)
    return hdr + bytes(96 - len(hdr)) + data


if __name__ == "__main__":
    for n in (1, 3):
        print(n, len(blob(n)))
