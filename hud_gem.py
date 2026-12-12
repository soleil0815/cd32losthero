"""0.69: HUD 320x20 aus soleil0815s Gemini-Blaettern (Ziffern, Symbole, Rahmenstil)."""
import numpy as np
from PIL import Image
from scipy import ndimage

G = "/home/claude/lh/gfxsrc/"
def ld(f): return np.asarray(Image.open(G + f).convert("RGB")).astype(int)
def mag(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (r > 170) & (b > 170) & (g < 120)

def objects(a, minarea=200):
    m = ndimage.binary_opening(~mag(a), np.ones((3, 3)))
    lab, n = ndimage.label(ndimage.binary_dilation(m, np.ones((5, 5))))
    out = []
    for sl in ndimage.find_objects(lab):
        if (m[sl]).sum() >= minarea: out.append((sl[1].start, sl[0].start, sl[1].stop, sl[0].stop))
    out.sort(key=lambda b: (b[1] // 120, b[0]))
    return m, out

def shrink(a, m, box, W, H):
    x0, y0, x1, y1 = box; c = a[y0:y1, x0:x1]; mm = m[y0:y1, x0:x1]
    idx = ndimage.distance_transform_edt(~mm, return_distances=False, return_indices=True); c = c[idx[0], idx[1]]
    rgb = np.asarray(Image.fromarray(c.astype(np.uint8)).resize((W, H), Image.LANCZOS)).astype(float)
    al = np.asarray(Image.fromarray((mm * 255).astype(np.uint8)).resize((W, H), Image.BOX)) > 110
    return rgb, al

# Rahmenfarben aus hud_rahmen.jpg (Stahl mit Fase)
HI, MID, LO, DK, IN, RIV = (196, 200, 214), (122, 124, 138), (70, 68, 82), (30, 28, 38), (22, 12, 22), (150, 150, 165)

def panel(img, x, y, w, h):
    img[y:y + h, x:x + w] = MID
    img[y, x:x + w] = HI; img[y:y + h, x] = HI
    img[y + h - 1, x:x + w] = LO; img[y:y + h, x + w - 1] = LO
    img[y + 2:y + h - 2, x + 2:x + w - 2] = DK
    img[y + 3:y + h - 3, x + 3:x + w - 3] = IN

def build(lives=4, score=3650, energy=10, beam=7, bombs=3, weapon=0):
    img = np.zeros((20, 320, 3)); img[:] = LO
    img[0, :] = HI; img[1, :] = MID; img[19, :] = DK
    for x in range(4, 320, 40): img[9, x] = RIV; img[10, x + 1] = DK   # Nieten
    za = ld("hud_ziffern.jpg"); zm, zb = objects(za)
    digs = [shrink(za, zm, b, 8, 12) for b in sorted(zb)[:10]]
    sa = ld("hud_symbole.jpg"); sm, sb = objects(sa, 100)
    def put(p, x, y):
        rgb, al = p; ys, xs = np.where(al); img[y + ys, x + xs] = rgb[ys, xs]
        ring = ndimage.binary_dilation(al) & ~al; ys, xs = np.where(ring)
        ok = (y + ys < 20) & (x + xs < 320); img[(y + ys)[ok], (x + xs)[ok]] = np.maximum(0, img[(y + ys)[ok], (x + xs)[ok]] * 0.0 + 8)
    top = [b for b in sb if b[1] < 260]; low = [b for b in sb if b[1] >= 260]
    helm, bomb, wpn = top[0], top[1], top[2:7]
    seg_on, seg_off, beam_on, beam_off, cry = low[:5]
    x = 3
    panel(img, x, 1, 20, 18); put(shrink(sa, sm, helm, 14, 14), x + 3, 3); x += 21
    panel(img, x, 1, 22, 18); [put(digs[int(c)], x + 3 + i * 8, 4) for i, c in enumerate(f"{lives:02d}")]; x += 23
    panel(img, x, 1, 62, 18); [put(digs[int(c)], x + 3 + i * 8, 4) for i, c in enumerate(f"{score:07d}")]; x += 63
    panel(img, x, 1, 18, 18); put(shrink(sa, sm, wpn[weapon], 12, 12), x + 3, 3); x += 19
    panel(img, x, 1, 56, 18)
    for i in range(12): put(shrink(sa, sm, beam_on if i < beam else beam_off, 4, 10), x + 4 + i * 4, 5)
    x += 57
    panel(img, x, 1, 34, 18)
    for i in range(3): put(shrink(sa, sm, bomb, 9, 9), x + 3 + i * 10, 5) if i < bombs else None
    x += 35
    panel(img, x, 1, 320 - x - 3, 18)
    for i in range(12): put(shrink(sa, sm, seg_on if i < energy else seg_off, 5, 12), x + 3 + i * 6, 3)
    return img.astype(np.uint8)

if __name__ == "__main__":
    h = build()
    Image.fromarray(h).resize((320 * 4, 80), Image.NEAREST).save("/tmp/p/hud.png")
    sc = np.asarray(Image.open("/tmp/p/mock_l1_gem.png").resize((320, 200), Image.NEAREST))
    full = np.concatenate([sc, h], 0)
    Image.fromarray(full).resize((960, 660), Image.NEAREST).save("/tmp/p/mock_l1_hud.png")


# ============================================================================ Einbau ins Spiel (0.69)
# Felder (alle byte-genau): [Helm+Leben 0-44][Punkte 44-108][Kristalle 108-148][Meldung 148-228][Bomben 228-260][Energie 260-316]
import enemies as _E
_E.LIVES_X, _E.SCORE_X, _E.CRY_X = 24, 48, 112    # 0.97: Punkte 6-stellig, Kristallfeld 8 weiter links
_E.MSG_X, _E.MSG_W = 160, 64          # 0.91: links davor Kettenblitz (144-152) und 0.97 Schutz (152-160)
_E.G_ARC, _E.NGLYPH = 26, 38          # 0.91: Kettenblitz laden 0-3, bereit (4), leer (5); 0.97 Schutz ab 32 (ebenso)
_E.G_SHD = 32
ARC_X = 144
SHD_X = 152
_E.BOMB_X, _E.EN_X = 232, 264
_E.DIGY, _E.DIGH = 3, 14
_E.SMY, _E.SMH = 3, 14
_E.MSGY = 6
_E.CELL = _E.DIGH * 8
PANELS = [(0, 44), (44, 100), (100, 140), (140, 228), (228, 260), (260, 316)]
INF = np.array(IN) / 255.0


def _glyph(src, box, W, H, sym=False):
    a = ld(src); m = ~mag(a)
    rgb, al = shrink(a, ndimage.binary_opening(m, np.ones((3, 3))), box, W, H)
    return rgb / 255.0, al


def build_hud(quantize):
    W, H = 320, 20
    D, Hh = _E.DIGY, _E.DIGH
    f = lambda c: np.array(c) / 255.0
    hud = np.zeros((H, W, 3)); hud[:] = f(LO)
    hud[0] = f(HI); hud[1] = f(MID); hud[19] = f(DK)
    for x0, x1 in PANELS:                         # gerahmte Stahlfelder mit Fase (Licht oben links)
        hud[1:19, x0:x1] = f(MID)
        hud[1, x0:x1] = f(HI); hud[1:19, x0] = f(HI)
        hud[18, x0:x1] = f(DK); hud[1:19, x1 - 1] = f(DK)
        hud[2:18, x0 + 1:x1 - 1] = f(LO)
        hud[D:D + Hh, x0 + 2:x1 - 2] = INF
        for (rx, ry) in ((x0 + 1, 2), (x1 - 2, 2), (x0 + 1, 17), (x1 - 2, 17)):
            hud[ry, rx] = f(RIV)
    if True:
        hud[D:D + Hh, 312:316] = f(LO)
    # Symbole aus soleil0815s Blatt (hud_symbole2.jpg)
    sa = ld("hud_symbole2.jpg"); sm, sb = objects(sa, 100)
    helm, bomb = sb[0], sb[1]
    gem = [b for b in sb if b[1] > 400 and b[0] > 1000][0]
    segon = [b for b in sb if b[1] > 300 and b[0] > 600 and b[0] < 700][0] if any(b[1] > 300 and 600 < b[0] < 700 for b in sb) else None

    def paste(arr, rgb, al, x, y):
        ys, xs = np.where(al); arr[y + ys, x + xs] = rgb[ys, xs] / 255.0
        ring = ndimage.binary_dilation(al) & ~al; ys, xs = np.where(ring)
        ok = (y + ys < arr.shape[0]) & (x + xs < arr.shape[1]) & (y + ys >= 0) & (x + xs >= 0)
        arr[(y + ys)[ok], (x + xs)[ok]] = (0.03, 0.03, 0.05)
    paste(hud, *shrink(sa, sm, helm, 16, 15), 4, 2)
    paste(hud, *shrink(sa, sm, gem, 7, 9), 103, 6)
    # 0.89b (soleil0815: "Bombe groesser, daneben die Zahl"): grosse Granate + kleines x fest, dahinter eine Ziffer (bis 9)
    br0, ba0 = shrink(sa, sm, bomb, 12, 14)
    bb0 = np.clip(br0 * 1.9 + 40, 0, 255)
    ys0, xs0 = np.where(ba0)
    if len(ys0):
        bb0[ys0.min() + 3, xs0.min() + 3:xs0.min() + 5] = (255, 255, 255)
    paste(hud, bb0, ba0, 232, D)
    for k in range(4):                            # x
        hud[D + 7 + k, 244 + k] = (1.0, 0.9, 0.6); hud[D + 7 + k, 247 - k] = (1.0, 0.9, 0.6)

    def cellbg():
        c = np.zeros((H, 8, 3)); c[:] = INF; return c
    # Ziffern (hud_ziffern2.jpg)
    za = ld("hud_ziffern2.jpg"); zm, zb = objects(za)
    x0_ = min(b[0] for b in zb); x1_ = max(b[2] for b in zb); y0_ = min(b[1] for b in zb); y1_ = max(b[3] for b in zb)
    zb = []
    for k in range(10):                               # Ziffern stehen gleichmaessig: Spalten teilen (2 und 3 beruehren sich)
        a_ = int(x0_ + (x1_ - x0_) * k / 10); b_ = int(x0_ + (x1_ - x0_) * (k + 1) / 10)
        cols = np.where(zm[y0_:y1_, a_:b_].any(0))[0]
        zb.append((a_ + cols.min(), y0_, a_ + cols.max() + 1, y1_))
    digs = [shrink(za, zm, b, 7, 14) for b in zb]
    cells = []
    for r_, a_ in digs:
        c = cellbg(); paste(c, r_, a_, 0, D); cells.append(c)
    # Energie: 6 Zellen, je voll und halb; Farbe von rot nach gelb
    tint = [(1.0, 0.25, 0.15), (1.0, 0.45, 0.15), (1.0, 0.6, 0.15), (1.0, 0.72, 0.2), (1.0, 0.82, 0.3), (1.0, 0.92, 0.4)]
    for k in range(6):
        t = np.array(tint[k])
        for half in (False, True):
            c = cellbg()
            c[D + 1:D + Hh - 1, 1:7] = (0.06, 0.03, 0.05)
            top_ = D + 2 + (6 if half else 0)
            for y in range(top_, D + Hh - 2):
                g = 1.0 - 0.45 * (y - D) / Hh
                c[y, 2:6] = np.clip(t * g, 0, 1)
            c[top_, 2:6] = np.clip(t * 0.5 + 0.5, 0, 1)
            c[D + 1:D + Hh - 1, 1] = (0.02, 0.02, 0.03); c[D + 1:D + Hh - 1, 6] = (0.02, 0.02, 0.03)
            cells.append(c)
    c = cellbg(); c[D + 1:D + Hh - 1, 1:7] = (0.06, 0.03, 0.05); c[D + 2:D + Hh - 2, 2:6] = (0.16, 0.10, 0.14); cells.append(c)  # leer
    br, ba = shrink(sa, sm, bomb, 8, 9)
    bb = np.clip(br * 1.9 + 40, 0, 255)                        # 0.69: heller (vorher kaum zu sehen)
    ys_, xs_ = np.where(ba)
    if len(ys_):
        bb[ys_.min() + 2, xs_.min() + 2:xs_.min() + 4] = (255, 255, 255)   # Glanzpunkt
    c = cellbg(); paste(c, bb, ba, 0, D + 3); cells.append(c)
    c = cellbg(); paste(c, br * 0.45, ba, 0, D + 3); cells.append(c)
    c = cellbg(); cells.append(c)                                   # G_X (nicht mehr benutzt)
    # 0.91 (soleil0815: "man soll sehen, dass der Kettenblitz aufgeladen ist"): Blitz, fuellt sich von unten, bereit = hell
    # 0.92: Symbol aus soleil0815s Gemini-Bild; die Ladestufen fuellen seine Form von unten blau
    import gemini_arc
    irgb_, imk_ = gemini_arc.hud_icons()
    for k in range(6):
        c = cellbg()
        if k < 5:
            for r in range(Hh):
                y = D + r
                frac = (Hh - r) / Hh
                for x in range(8):
                    if not imk_[r, x]:
                        continue
                    if k == 4:
                        c[y, x] = irgb_[r, x]
                    elif frac <= (k + 1) / 5.0:
                        lum = irgb_[r, x].max()
                        c[y, x] = (0.18 + 0.10 * lum, 0.38 + 0.15 * lum, 0.70 + 0.15 * lum)
                    else:
                        c[y, x] = (0.10, 0.12, 0.22)
        cells.append(c)
    # 0.97 (soleil0815: "man soll wissen, dass der Schutz bereit ist"): Schild-Symbol, fuellt sich beim Laden von
    # unten (Cyan), bereit = voll, aktiv = hell leuchtend, leer = noch nicht gefunden
    yy_, xx_ = np.mgrid[0:Hh, 0:8]
    shm = (xx_ >= 1) & (xx_ <= 6) & (yy_ >= 1) & (yy_ <= Hh - 2)
    shm &= ~((yy_ > Hh - 6) & (np.abs(xx_ - 3.5) > (Hh - 1 - yy_) * 0.9))     # unten spitz
    shm &= ~((yy_ == 1) & ((xx_ == 1) | (xx_ == 6)))
    rim = shm & ~ndimage.binary_erosion(shm)
    for k in range(6):
        c = cellbg()
        if k < 5:
            for r in range(Hh):
                for x in range(8):
                    if not shm[r, x]:
                        continue
                    frac = (Hh - r) / Hh
                    if k == 4:
                        c[D + r, x] = (0.75, 1.0, 1.0) if not rim[r, x] else (0.35, 0.85, 1.0)
                    elif rim[r, x]:
                        c[D + r, x] = (0.30, 0.55, 0.75)
                    elif frac <= (k + 1) / 5.0:
                        c[D + r, x] = (0.10, 0.62, 0.78)
                    else:
                        c[D + r, x] = (0.08, 0.12, 0.20)
        cells.append(c)
    assert len(cells) == _E.NGLYPH
    # Kristallzahl: dieselben Ziffern, kuehl eingefaerbt
    small = []
    for r_, a_ in digs:
        g_ = r_.mean(-1, keepdims=True) / 255.0
        cy = np.clip(np.concatenate([g_ * 0.5, g_ * 1.05, g_ * 1.25], -1), 0, 1) * 255
        c = cellbg(); paste(c, cy, a_, 0, D); small.append(c)

    import pixfont
    MW = _E.MSG_W; MY = _E.MSGY

    def msgimg(v):
        a = np.zeros((H, MW, 3)); a[:] = INF
        if v in ("\x01", "\x02"):                   # 0.97: Boss-Lebensbalken, voll (rot-gelb) und leer
            y0, y1 = MY, MY + 7
            a[y0:y1, 1:MW - 1] = (0.02, 0.02, 0.04)
            if v == "\x01":
                for y in range(y0 + 1, y1 - 1):
                    k = (y - y0 - 1) / 4.0
                    a[y, 2:MW - 2] = (1.0, 0.75 - 0.45 * k, 0.15)
            else:
                a[y0 + 1:y1 - 1, 2:MW - 2] = (0.20, 0.06, 0.08)
            return a
        if v and v[0] in "\x03\x04":           # 0.104: Bilanz - Name links, Ziffern in Zelle 5 und 7 (setzt das Spiel ein)
            m = np.zeros((H, MW), bool)
            if v[0] == "\x03":
                for i_, ch_ in enumerate(v[1:]):
                    m[MY:MY + 7, 1 + i_ * 6:6 + i_ * 6] |= pixfont.glyph(ch_)
                sl_ = np.zeros((7, 5), bool)            # Schraegstrich (die Schrift hat keinen)
                for yy_ in range(7):
                    sl_[yy_, 4 - (yy_ * 5) // 7] = True
                m[MY:MY + 7, 6 * 8 + 1:6 * 8 + 6] |= sl_
            else:                                  # Ziffern 0-7, je eine 8-Pixel-Zelle
                for i_ in range(8):
                    m[MY:MY + 7, i_ * 8 + 1:i_ * 8 + 6] |= pixfont.glyph(str(i_))
            sh = np.zeros_like(m); sh[1:, 1:] = m[:-1, :-1]
            a[sh & ~m] = (0.02, 0.02, 0.04)
            ys = np.mgrid[0:H, 0:MW][0]; k = np.clip(ys[m] - MY, 0, 6)
            a[m] = np.array([(1.0, 1.0, 0.85), (1.0, 0.95, 0.6), (1.0, 0.86, 0.4), (1.0, 0.74, 0.25), (1.0, 0.6, 0.15),
                             (0.95, 0.46, 0.1), (0.85, 0.34, 0.08)])[k]
            return a
        if v:
            # 0.97: das Meldungsfeld fasst 10 Zeichen - laengere Meldungen wurden vorne/hinten abgeschnitten
            SHORT = {"STAGE CLEAR!": "CLEARED!", "SECRET ROOM!": "SECRET!", "SHOOT CORE!": "HIT CORE!",
                     "POD UPGRADE": "POD UP!", "ROCK STORM!": "ROCKFALL!", "NEED DISK 1": "NEED DISK1",
                     "NEED DISK 2": "NEED DISK2", "NEED DISK 3": "NEED DISK3", "SUPER JUMP!": "HIGH JUMP!",
                     "POD ONLINE!": "POD READY!", "BREAK FREE!": "BREAK OUT!", "FULL ENERGY": "ENERGY MAX"}
            v = SHORT.get(v, v)
            if len(v) * 6 - 1 > MW and v.endswith("!"):
                v = v[:-1]
            assert len(v) * 6 - 1 <= MW, v
            m = np.zeros((H, MW), bool); m[MY:MY + 8] = pixfont.text_mask(v, MW)
            sh = np.zeros_like(m); sh[1:, 1:] = m[:-1, :-1]
            a[sh & ~m] = (0.02, 0.02, 0.04)
            ys = np.mgrid[0:H, 0:MW][0]; k = np.clip(ys[m] - MY, 0, 6)
            a[m] = np.array([(1.0, 1.0, 0.85), (1.0, 0.95, 0.6), (1.0, 0.86, 0.4), (1.0, 0.74, 0.25), (1.0, 0.6, 0.15),
                             (0.95, 0.46, 0.1), (0.85, 0.34, 0.08)])[k]
        return a
    VAR = _E._HUD_VAR
    msgsrc = [msgimg(v) for v in VAR]
    blocks = [hud] + cells + small + msgsrc
    C = np.concatenate([b_.reshape(-1, 3) for b_ in blocks])[:, None, :]
    idx, pal = quantize(C, np.ones(C.shape[:2], bool), 63)
    idx = (idx[:, 0].astype(int) - 1 + 64).astype(np.uint8)
    pos = 0; out = []
    for b_ in blocks:
        n_ = b_.shape[0] * b_.shape[1]; out.append(idx[pos:pos + n_].reshape(b_.shape[:2])); pos += n_
    main = out[0]; ci = out[1:1 + _E.NGLYPH]; si = out[1 + _E.NGLYPH:1 + _E.NGLYPH + 10]; mi = out[1 + _E.NGLYPH + 10:]

    def gbytes(block):
        o = bytearray()
        for y in range(block.shape[0]):
            for p in range(8):
                o += np.packbits((block[y] >> p) & 1).tobytes()
        return bytes(o)
    DY = slice(D, D + Hh)
    for i in range(6):
        main[DY, _E.SCORE_X + 8 * i:_E.SCORE_X + 8 * i + 8] = ci[0][DY]
    main[DY, _E.LIVES_X:_E.LIVES_X + 8] = ci[0][DY]; main[DY, _E.LIVES_X + 8:_E.LIVES_X + 16] = ci[3][DY]
    main[DY, _E.BOMB_X + 16:_E.BOMB_X + 24] = ci[3][DY]        # Start: 3 Bomben
    main[DY, ARC_X:ARC_X + 8] = ci[_E.G_ARC + 5][DY]           # Kettenblitz (noch nicht gefunden)
    main[DY, SHD_X:SHD_X + 8] = ci[_E.G_SHD + 5][DY]           # Schutz (noch nicht gefunden)
    for i in range(6):
        main[DY, _E.EN_X + 8 * i:_E.EN_X + 8 * i + 8] = ci[_E.G_ENON + 2 * i][DY]
    for i in range(3):
        main[DY, _E.CRY_X + 8 * i:_E.CRY_X + 8 * i + 8] = si[0][DY]
    glyphs = b"".join(gbytes(c[DY]) for c in ci) + b"".join(gbytes(c[DY]) for c in si)
    msgs = b"".join(gbytes(m_[MY:MY + 8]) for m_ in mi)
    return main, pal, glyphs, msgs
