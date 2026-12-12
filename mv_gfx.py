"""0.93: Metroidvania-Faehigkeiten aus soleil0815s Gemini-Blaettern (assets/gemini/mv/)."""
import numpy as np
from PIL import Image
from scipy import ndimage
import sheetcut, hero_gem

D = "/home/claude/lh/assets/gemini/mv/"
HERO = ("haken", "dash", "kugel")              # 0.125: Salto-Blatt (doppel) entfernt
SHEETS = dict(haken_teile="8954c0bd", schild="0a92a6e0", kapseln="c0893d9e", haken="952699b6",
              dash="66aaf033", spur="2bf8af36", kugel="d1e0772b")


def load(k):
    return np.asarray(Image.open(D + SHEETS[k] + "-image.jpg").convert("RGB")).astype(int)


def cut(k, minarea=400, gap=10):
    a = load(k); m, p = sheetcut.parts(a, minarea, gap)
    p.sort(key=lambda b: b[0])
    out = []
    for (x0, y0, x1, y1) in p:
        mm = m[y0:y1, x0:x1].copy()
        if k in HERO and k != "kugel":                              # Duesenflamme (hellblau/weiss) weg - die Spur kommt als eigenes Bob
            c = a[y0:y1, x0:x1]
            r_, g_, b_ = c[..., 0], c[..., 1], c[..., 2]
            mm &= ~((b_ > r_ + 35) & (b_ > 150)) & ~((r_ > 200) & (g_ > 200) & (b_ > 200))
        lab, n = ndimage.label(mm)
        if n > 1:
            s = ndimage.sum(mm, lab, range(1, n + 1))
            mm = np.isin(lab, [i + 1 for i, v in enumerate(s) if v > s.max() * 0.05])
        out.append((a[y0:y1, x0:x1], mm))
    return out


def hero_frames(k, ref, refh=44, anchor="center", bottom=47):
    """Teile eines Blatts auf Heldengroesse: Teil ref bekommt die Hoehe refh, alle im gleichen Massstab."""
    ps = cut(k)
    s = refh / ps[ref][1].shape[0]
    res = []
    for a, m in ps:
        H = max(1, round(m.shape[0] * s))
        rgb, mm = hero_gem.shrink(a, m, H)
        W = mm.shape[1]
        if anchor == "center":
            dx = (48 - W) // 2
        else:
            dx = anchor
        res.append(hero_gem.place(rgb, mm, anchor=dx, bottom=bottom if H <= 48 else H - 1))
    return res


def all_frames():
    fr0, pal = hero_gem.get()
    new = {}
    new["dash"] = hero_frames("dash", 2, 44)
    kg = hero_frames("kugel", 0, 44)
    kb = hero_frames("kugel", 3, 19)          # 0.96 (soleil0815: "zu gross"): rollende Kugel so hoch wie ihre Trefferbox
                                              # 0.140 (soleil0815: "Kugel kleiner"): 19 statt 26 Pixel
    new["kugel"] = kg[1:3] + kb[3:7]
    new["haken"] = hero_frames("haken", 2, 46)
    idx = {k: hero_gem.index(v, pal) for k, v in new.items()}
    return idx, pal, fr0


def hero_set():
    idx, pal, fr0 = all_frames()
    da, k, h = idx["dash"], idx["kugel"], idx["haken"]       # 0.125: ohne Salto-Bild (soleil0815: "kann raus")
    R = [da[1], k[1]] + k[2:6] + [h[0], h[2], h[3]]
    L = [f[:, ::-1].copy() for f in (R[0], R[1], R[6], R[7], R[8])]
    return R + L


if __name__ == "__main__":
    idx, pal, fr0 = all_frames()
    P = np.array([(40, 40, 52)] + pal, np.uint8)
    pad = lambda im: np.pad(im, ((3, 3), (3, 3), (0, 0)), constant_values=12)
    rows = [np.concatenate([pad(P[f]) for f in [fr0[11], fr0[10], fr0[0]]], 1)]
    for k in ("dash", "kugel", "haken"):
        rows.append(np.concatenate([pad(P[f]) for f in idx[k]], 1))
    w = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 0), (0, w - r.shape[1]), (0, 0)), constant_values=12) for r in rows]
    im = np.concatenate(rows, 0)
    Image.fromarray(im).resize((im.shape[1] * 5, im.shape[0] * 5), Image.NEAREST).save("/tmp/v/mv_held.png")
    for k in SHEETS:
        print(k, [m.shape for a, m in cut(k)])


# ---------------------------------------------------------------- Bobs (Spielpalette FGPAL, Wert = Index+1)
def _pal():
    import sprites2
    return np.array(sprites2.FGPAL, float)


def toidx(rgb, mask, allowed=None):
    P = _pal()
    al = np.arange(1, 16) if allowed is None else np.array(allowed)
    d = ((rgb[:, :, None, :] - P[al - 1][None, None]) ** 2).sum(3)
    ix = al[d.argmin(2)].astype(np.uint8)
    ix[~mask] = 0
    return ix


def fitpart(a, m, w, h, keep_aspect=True):
    """Teil (RGB, Maske) flaechig in w x h einpassen, mittig"""
    ys, xs = np.where(m)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
    a = a[idx[0], idx[1]]
    H0, W0 = m.shape
    s = min(w / W0, h / H0) if keep_aspect else None
    W2, H2 = (max(1, round(W0 * s)), max(1, round(H0 * s))) if keep_aspect else (w, h)
    rgb = np.asarray(Image.fromarray(a.astype(np.uint8)).resize((W2, H2), Image.BOX)).astype(float)
    mm = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W2, H2), Image.BOX)) > 110
    R = np.zeros((h, w, 3)); M = np.zeros((h, w), bool)
    oy, ox = (h - H2) // 2, (w - W2) // 2
    R[oy:oy + H2, ox:ox + W2] = rgb; M[oy:oy + H2, ox:ox + W2] = mm
    return R, M


def _outline(ix):
    ring = ndimage.binary_dilation(ix > 0) & (ix == 0)
    ix = ix.copy(); ix[ring] = 1
    return ix


_cc = {}


def _parts(k):
    if k not in _cc:
        _cc[k] = cut(k, minarea=200)
    return _cc[k]


def caps(f):
    """Faehigkeits-Kapseln 32x32: 0 Supersprung (gruen), 1 Dash, 2 Kugel, 3 Haken, 4 Schutz, 5 Kettenblitz"""
    p = _parts("kapseln")
    if f < 5:
        rgb, m = fitpart(*p[f], 30, 30)
    else:                                     # Kettenblitz: Rahmen der Dash-Kapsel, Kugel tiefblau, Blitz aus soleil0815s Symbol
        import gemini_arc
        rgb, m = fitpart(*p[1], 30, 30)
        yy, xx = np.mgrid[0:30, 0:30]
        orb = (yy - 15) ** 2 + (xx - 15) ** 2 < 9 ** 2
        rgb[orb] = (30, 40, 90)
        ic, im = gemini_arc.hud_icons()
        ic = np.asarray(Image.fromarray((ic * 255).astype(np.uint8)).resize((10, 16), Image.NEAREST)).astype(float)
        im = np.asarray(Image.fromarray((im * 255).astype(np.uint8)).resize((10, 16), Image.NEAREST)) > 0
        sub = rgb[7:23, 10:20]; sub[im] = ic[im]
    out = np.zeros((32, 32), np.uint8)
    out[1:31, 1:31] = toidx(rgb, m, None if f == 0 else [1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 15])
    return out


def spur(f):
    """Dash-Spur 48x16 (zeigt nach links = hinter dem nach rechts laufenden Helden ist das helle Ende rechts)"""
    rgb, m = fitpart(*_parts("spur")[f], 48, 14)
    ix = np.zeros((16, 48), np.uint8); ix[1:15] = toidx(rgb, m, [9, 10, 11, 12, 15])
    return ix[:, ::-1].copy()


def aura(f):
    """Schutzaura 32x48 (liegt als Bob hinter dem Helden-Sprite: nur der Rand ist zu sehen)"""
    rgb, m = fitpart(*_parts("schild")[f * 2], 30, 48)
    lum = rgb.max(2)
    m &= lum > 90                           # nur die leuchtende Kontur
    ix = np.zeros((48, 32), np.uint8); ix[:, 1:31] = toidx(rgb, m, [5, 6, 12, 14])
    return ix


def claw(f):
    """Greifhaken 16x16: 0 offen, 1 geschlossen; schraeg nach oben rechts gedreht"""
    a, m = _parts("haken_teile")[f]
    rgb, mm = fitpart(a, m, 40, 40)
    im = Image.fromarray(rgb.astype(np.uint8)).rotate(40, resample=Image.NEAREST)
    mk = Image.fromarray((mm * 255).astype(np.uint8)).rotate(40, resample=Image.NEAREST)
    rgb2 = np.asarray(im.resize((16, 16), Image.BOX)).astype(float)
    mm2 = np.asarray(mk.resize((16, 16), Image.BOX)) > 100
    return _outline(toidx(np.clip(rgb2 * 1.5 + 20, 0, 255), mm2, [9, 10, 11, 12]))


def chain(f=0):
    """Kettenglied 16x8 (wird entlang des Seils aneinandergereiht)"""
    a, m = _parts("haken_teile")[2]
    rgb, mm = fitpart(a, m, 24, 8, keep_aspect=False)
    ix = toidx(np.clip(rgb * 1.6 + 20, 0, 255), mm, [9, 10, 11, 12])
    return ix[:, 4:20].copy()


def ring(f=0):
    """Ankerring 16x16 an der Decke"""
    ix = np.zeros((16, 16), np.uint8)
    ix[0:3, 4:12] = 10; ix[0, 4:12] = 11; ix[3:6, 7:9] = 9
    yy, xx = np.mgrid[0:16, 0:16]
    r = np.hypot(yy - 10.5, xx - 7.5)
    ix[(r >= 3.2) & (r <= 5.4)] = 11
    ix[(r >= 3.2) & (r <= 4.0) & (yy < 10)] = 12
    ix[(r > 5.4) & (r <= 6.3)] = 1
    ix[(yy == 10) & (xx > 14)] = 0
    return ix


def preview_bobs(path):
    P = np.vstack([[40, 44, 60], _pal()]).astype(np.uint8)
    items = [caps(i) for i in range(6)] + [spur(0), spur(1), aura(0), aura(1), claw(0), claw(1), chain(), ring()]
    pad = lambda ix: np.pad(P[ix], ((4, 4), (4, 4), (0, 0)), constant_values=16)
    H = max(i.shape[0] for i in items) + 8
    cols = [np.pad(pad(i), ((0, H - i.shape[0] - 8), (0, 0), (0, 0)), constant_values=16) for i in items]
    im = np.concatenate(cols, 1)
    Image.fromarray(im).resize((im.shape[1] * 4, im.shape[0] * 4), Image.NEAREST).save(path)
