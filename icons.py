#!/usr/bin/env python3
"""Workbench-Icons (.info) fuer The Lost Hero: klassisches DiskObject-Format (OS 2.x/3.x), 4 Farben,
mit Normal- und Auswahlbild. Laeuft auf jeder Workbench ab 2.04 (auch 3.0/3.1 auf dem A1200).

Erzeugt in build/icons/:
  Disk.info        Diskettensymbol
  LostHero.info    Programm (Doppelklick startet das Spiel)
  Drawer.info      Schubladen-Symbol fuer die Festplatten-Installation (wird dort zu TheLostHero.info)
  Install-HD.info  Projekt: startet das Installationsskript ueber C:IconX
  ReadMe.info      Projekt: Text mit SYS:Utilities/MultiView
"""
import os, struct
import numpy as np

NO_POS = 0x80000000
WBDISK, WBDRAWER, WBTOOL, WBPROJECT = 1, 2, 3, 4
# Workbench-3-Standardfarben: 0 grau, 1 schwarz, 2 weiss, 3 blau
WBPAL = np.array([(149, 149, 149), (0, 0, 0), (255, 255, 255), (59, 103, 162)], float)


# ---------------------------------------------------------------------------- Bilder
def to_wb4(rgb, alpha):
    """RGB (0..255) auf die 4 Workbench-Farben, Hintergrund (alpha 0) = Farbe 0, mit Fehlerstreuung"""
    h, w, _ = rgb.shape
    img = rgb.astype(float).copy()
    out = np.zeros((h, w), np.uint8)
    for y in range(h):
        for x in range(w):
            if not alpha[y, x]:
                continue
            c = img[y, x]
            d = ((WBPAL - c) ** 2).sum(1)
            k = int(np.argmin(d[1:]) + 1)        # Grau (0) bleibt Hintergrund
            out[y, x] = k
            err = (c - WBPAL[k]) * 0.6
            for dx, dy, f in ((1, 0, 7 / 16), (-1, 1, 3 / 16), (0, 1, 5 / 16), (1, 1, 1 / 16)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and alpha[yy, xx]:
                    img[yy, xx] += err * f
    return out


def sprite_rgb(idx, pal):
    idx = np.asarray(idx)
    pal = np.array([(0, 0, 0)] + [tuple(c) for c in pal], float)
    return pal[idx], idx > 0


def _wide(rgb, a):
    """Workbench (640 x 256) hat doppelt hohe Pixel: Bild in der Breite verdoppeln, dann stimmt das Seitenverhaeltnis"""
    return np.repeat(rgb, 2, 1), np.repeat(a, 2, 1)


def hero_rgba():
    """0.132 (soleil0815: "die Icons sind noch die alten von damals"): der heutige Held aus dem Spiel (soleil0815s
    Gemini-Figur, Standbild), 96 x 48 auf der Workbench"""
    import hero_gem
    rgb, m = hero_gem.frames_rgb()[0]
    rgb = np.asarray(rgb, float); m = np.asarray(m) > 0
    ys, xs = np.nonzero(m)
    rgb, m = rgb[ys.min():ys.max() + 1, xs.min():xs.max() + 1], m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return _wide(rgb, m)


def glider_rgba():
    """0.132: der heutige Gleiter "Aether Wing" (gemsky)"""
    import gemsky
    ix = np.asarray(gemsky.glider(0))
    pal = np.array([(0, 0, 0)] + [tuple(c) for c in gemsky.FLYPAL], float)
    rgb, m = pal[ix], ix > 0
    ys, xs = np.nonzero(m)
    rgb, m = rgb[ys.min():ys.max() + 1, xs.min():xs.max() + 1], m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return _wide(rgb, m)


def hero_icon():
    rgb, a = hero_rgba()
    img = to_wb4(rgb, a)
    sel = img.copy()
    sel[(sel == 0) & (np.roll(a, 2, 1) | np.roll(a, -2, 1))] = 3          # Auswahl: blauer Schein
    return img, sel


def frame(img, col=1):
    img[0, :] = col; img[-1, :] = col; img[:, 0] = col; img[:, -1] = col


def drawer_icon():
    """Schublade mit dem heutigen Gleiter darauf"""
    rgb, a = glider_rgba()
    g = to_wb4(rgb, a)
    gh, gw = g.shape
    W, H = max(64, gw + 4), gh + 22
    img = np.zeros((H, W), np.uint8)
    y0 = gh - 6
    img[y0:H - 1, 2:W - 2] = 2                       # Korpus hell
    img[y0:H - 1, W - 4:W - 2] = 1
    img[H - 2, 2:W - 2] = 1
    img[y0, 2:W - 2] = 1
    img[y0 + 2:H - 3, 4:W - 6] = 3                   # Front blau
    c = W // 2
    img[y0 + 10:y0 + 13, c - 8:c + 8] = 1            # Griff
    img[y0 + 10, c - 8:c + 8] = 2
    gx = (W - gw) // 2
    m = g > 0
    img[0:gh, gx:gx + gw][m] = g[m]
    sel = img.copy()
    sel[y0 + 2:H - 3, 4:W - 6][sel[y0 + 2:H - 3, 4:W - 6] == 3] = 1   # offen: Front dunkel
    return img, sel


def disk_icon(num=1):
    W, H = 40, 28
    img = np.zeros((H, W), np.uint8)
    img[1:27, 3:37] = 1
    img[2:26, 4:36] = 3
    img[2:10, 10:30] = 2                             # Verschluss
    img[3:9, 22:26] = 1
    img[14:26, 8:32] = 2                             # Etikett
    if num == 1:
        rows, y0, x0 = ["#  # #", "#  ###", "## # #"], 17, 14
    else:                            # 0.132: richtige Ziffern (3 x 5) fuer die Disketten 2 bis 5
        rows = {2: ["###", "  #", "###", "#  ", "###"], 3: ["###", "  #", " ##", "  #", "###"],
                4: ["# #", "# #", "###", "  #", "  #"], 5: ["###", "#  ", "###", "  #", "###"]}[num]
        y0, x0 = 15, 17
    for i, row in enumerate(rows):   # "LH" bzw. die Nummer
        for j, ch in enumerate(row):
            if ch == "#":
                img[y0 + i * 2:y0 + 2 + i * 2, x0 + j * 2:x0 + 2 + j * 2] = 1
    sel = img.copy()
    sel[sel == 3] = 1
    return img, sel


def install_icon():
    W, H = 40, 28
    img = np.zeros((H, W), np.uint8)
    img[12:27, 4:36] = 1                             # Festplatte
    img[13:26, 5:35] = 2
    img[19:22, 8:30] = 3
    img[23, 28:32] = 1
    for i in range(10):                              # Pfeil nach unten
        w = 1 if i < 6 else 13 - 2 * (i - 6) * 2 // 2
        c = 20
        img[i, c - (3 if i < 6 else 9 - i) : c + (3 if i < 6 else 9 - i) + 1] = 3 if i < 6 else 1
    sel = img.copy()
    sel[sel == 2] = 3
    return img, sel


def readme_icon():
    W, H = 32, 26
    img = np.zeros((H, W), np.uint8)
    img[1:25, 4:28] = 1
    img[2:24, 5:27] = 2
    for y in range(5, 22, 3):
        img[y, 8:24 if y % 2 else 20] = 1
    img[2:7, 22:27] = 3
    sel = img.copy()
    sel[sel == 2] = 3
    return img, sel


# ---------------------------------------------------------------------------- DiskObject
def image_bytes(img, depth=2):
    h, w = img.shape
    ww = (w + 15) // 16 * 16
    full = np.zeros((h, ww), np.uint8)
    full[:, :w] = img
    out = b"".join(np.packbits((full >> p) & 1, axis=1).tobytes() for p in range(depth))
    hdr = struct.pack(">hhhhhIBBI", 0, 0, w, h, depth, 1, (1 << depth) - 1, 0, 0)
    return hdr + out


def drawer_data(x=40, y=30, w=400, h=180):
    nw = struct.pack(">hhhhBBIIIIIIIhhHHH", x, y, w, h, 255, 255, 0, 0, 0, 0, 0, 0, 0, 90, 40, 65535, 65535, 1)
    return nw + struct.pack(">ii", 0, 0)


def astr(s):
    b = s.encode("latin-1") + b"\0"
    return struct.pack(">I", len(b)) + b


def diskobject(kind, img, sel, default_tool=None, tooltypes=None, stack=0, drawer=None):
    h, w = img.shape
    gadget = struct.pack(">IhhhhHHHIIIiIHI",
                         0, 0, 0, w, h + 1,
                         4 | 2,                     # GFLG_GADGIMAGE | GFLG_GADGHIMAGE
                         3, 1,                      # RELVERIFY|GADGIMMEDIATE, BOOLGADGET
                         1, 1, 0, 0, 0, 0,
                         1)                         # UserData: Revision 1 (OS 2.x-Format)
    head = struct.pack(">HH", 0xE310, 1) + gadget + struct.pack(">BBIIIIIII",
        kind, 0,
        1 if default_tool else 0,
        1 if tooltypes else 0,
        NO_POS, NO_POS,
        1 if drawer else 0,
        0,
        stack)
    assert len(head) == 78, len(head)
    out = head
    if drawer:
        out += drawer
    out += image_bytes(img) + image_bytes(sel)
    if default_tool:
        out += astr(default_tool)
    if tooltypes:
        out += struct.pack(">I", (len(tooltypes) + 1) * 4)
        for t in tooltypes:
            out += astr(t)
    if drawer:
        out += struct.pack(">IH", 0, 0)            # DrawerData2: Flags, ViewModes (Standard)
    return out


def parse(data):
    """Kontrolle: liest ein .info wieder ein (Format-Selbsttest)"""
    magic, ver = struct.unpack(">HH", data[:4])
    assert magic == 0xE310 and ver == 1
    w, h = struct.unpack(">hh", data[12:16])
    kind = data[48]
    deft, ttp, cx, cy, dd, tw, stack = struct.unpack(">IIIIIII", data[50:78])
    p = 78
    if dd:
        p += 56
    imgs = []
    for _ in range(2):
        le, te, iw, ih, dep, idata, pp, poo, nxt = struct.unpack(">hhhhhIBBI", data[p:p + 20])
        p += 20 + dep * ih * ((iw + 15) // 16 * 2)
        imgs.append((iw, ih, dep))
    tool = None
    if deft:
        n = struct.unpack(">I", data[p:p + 4])[0]; tool = data[p + 4:p + 4 + n - 1].decode(); p += 4 + n
    tts = []
    if ttp:
        cnt = struct.unpack(">I", data[p:p + 4])[0] // 4 - 1; p += 4
        for _ in range(cnt):
            n = struct.unpack(">I", data[p:p + 4])[0]; tts.append(data[p + 4:p + 4 + n - 1].decode()); p += 4 + n
    if dd:
        p += 6
    assert p == len(data) or data[p:p + 4] == b"FORM", (p, len(data))
    return dict(kind=kind, size=(w, h), images=imgs, tool=tool, tooltypes=tts, stack=stack)


# ---------------------------------------------------------------------------- GlowIcons (OS 3.5+)
def _chunk(cid, data):
    if len(data) % 2:
        data += b"\0"
    return cid + struct.pack(">I", len(data)) + data


def glow_form(img_rgba, sel_rgba):
    """IFF FORM ICON mit FACE + 2 x IMAG (unkomprimiert, eigene Palette). Wird an das klassische Icon angehaengt;
    Workbench ab 3.5 zeigt dann die Farbversion, aeltere Workbenches das klassische Bild."""
    h, w, _ = img_rgba.shape
    from PIL import Image as _I              # 0.132: Farbbilder mit vielen Farben (Held) erst auf 200 Farben bringen
    both = np.vstack([img_rgba, sel_rgba])
    if len({tuple(v) for v in both[..., :3][both[..., 3] > 127].reshape(-1, 3)}) > 250:
        q = _I.fromarray(np.ascontiguousarray(both[..., :3])).quantize(colors=200, method=_I.Quantize.MEDIANCUT, dither=_I.Dither.NONE)
        qp = np.array(q.getpalette()[:600], np.uint8).reshape(-1, 3)
        both = np.dstack([qp[np.asarray(q)], both[..., 3]])
        img_rgba, sel_rgba = both[:h], both[h:]
    cols = [(0, 0, 0)]
    def index(im):
        out = np.zeros((h, w), np.uint8)
        for y in range(h):
            for x in range(w):
                r, g, b, a = (int(v) for v in im[y, x])
                if a < 128:
                    continue
                c = (r, g, b)
                if c not in cols:
                    cols.append(c)
                out[y, x] = cols.index(c)
        return out
    i1, i2 = index(img_rgba), index(sel_rgba)
    assert len(cols) <= 256, len(cols)
    pal = b"".join(bytes(c) for c in cols)
    face = struct.pack(">BBBBH", w - 1, h - 1, 0, 0x11, len(pal) - 1)
    def imag(ix, with_pal):
        data = ix.tobytes()
        hdr = struct.pack(">BBBBBBHH", 0, len(cols) - 1, 1 | (2 if with_pal else 0), 0, 0, 8,
                          len(data) - 1, (len(pal) - 1) if with_pal else 0)
        return _chunk(b"IMAG", hdr + data + (pal if with_pal else b""))
    body = b"ICON" + _chunk(b"FACE", face) + imag(i1, True) + imag(i2, False)
    return b"FORM" + struct.pack(">I", len(body)) + body


def rgba_from_idx(idx, pal, scale_y=1):
    idx = np.asarray(idx)
    pal = np.array([(0, 0, 0)] + [tuple(c) for c in pal], np.uint8)
    rgb = pal[idx]
    a = (idx > 0).astype(np.uint8) * 255
    out = np.dstack([rgb, a])
    return out[::scale_y] if scale_y > 1 else out


def brighten(rgba, k=1.25, tint=(40, 60, 90)):
    out = rgba.copy().astype(float)
    m = out[..., 3] > 0
    out[..., :3][m] = np.clip(out[..., :3][m] * k + np.array(tint), 0, 255)
    return out.astype(np.uint8)


def wb4_rgba(img):
    pal = np.vstack([[0, 0, 0], WBPAL[1:]]).astype(np.uint8)
    return np.dstack([pal[img], ((img > 0) * 255).astype(np.uint8)])


def glow_images():
    """Farbbilder (Workbench ab 3.5): Held und Gleiter in Originalfarben, die anderen als aufgefrischte
    4-Farben-Bilder, jede Diskette in eigener Farbe"""
    rgb, a = hero_rgba()
    hero = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), (a * 255).astype(np.uint8)])
    grgb, ga = glider_rgba()
    gl = np.dstack([np.clip(grgb, 0, 255).astype(np.uint8), (ga * 255).astype(np.uint8)])
    drawer = wb4_rgba(drawer_icon()[0])
    dh, dw = drawer.shape[:2]
    canvas = drawer.copy()
    gh, gw = gl.shape[:2]
    gx = (dw - gw) // 2
    gm = gl[..., 3] > 0
    canvas[0:gh, gx:gx + gw][gm] = gl[gm]
    out = {"LostHero.info": (hero, brighten(hero)), "Drawer.info": (canvas, brighten(canvas))}
    tints = {"Disk.info": (40, 170, 190), "Disk2.info": (60, 200, 120), "Disk3.info": (200, 90, 210),
             "Disk4.info": (230, 190, 50), "Disk5.info": (230, 60, 50), "Install-HD.info": (255, 160, 40),
             "ReadMe.info": (230, 70, 100)}
    for n, fn in (("Disk.info", lambda: disk_icon(1)), ("Disk2.info", lambda: disk_icon(2)), ("Disk3.info", lambda: disk_icon(3)),
                  ("Disk4.info", lambda: disk_icon(4)), ("Disk5.info", lambda: disk_icon(5)),
                  ("Install-HD.info", install_icon), ("ReadMe.info", readme_icon)):
        a_, b_ = fn()
        ra, rb = wb4_rgba(a_), wb4_rgba(b_)
        for r_ in (ra, rb):                     # Blau der 4-Farben-Fassung wird zur Iconfarbe
            m_ = (r_[..., 0] == 59) & (r_[..., 1] == 103) & (r_[..., 2] == 162)
            r_[m_, :3] = tints[n]
        out[n] = (ra, rb)
    return out


def build(outdir="build/icons"):
    os.makedirs(outdir, exist_ok=True)
    files = {
        "Disk.info": diskobject(WBDISK, *disk_icon(), default_tool="SYS:System/DiskCopy", drawer=drawer_data()),
        "Disk2.info": diskobject(WBDISK, *disk_icon(2), default_tool="SYS:System/DiskCopy", drawer=drawer_data()),
        "Disk3.info": diskobject(WBDISK, *disk_icon(3), default_tool="SYS:System/DiskCopy", drawer=drawer_data()),
        "Disk4.info": diskobject(WBDISK, *disk_icon(4), default_tool="SYS:System/DiskCopy", drawer=drawer_data()),
        "Disk5.info": diskobject(WBDISK, *disk_icon(5), default_tool="SYS:System/DiskCopy", drawer=drawer_data()),
        "LostHero.info": diskobject(WBTOOL, *hero_icon(), stack=16384),
        "Drawer.info": diskobject(WBDRAWER, *drawer_icon(), drawer=drawer_data(60, 40, 320, 120)),
        "Install-HD.info": diskobject(WBPROJECT, *install_icon(), default_tool="C:IconX",
                                      tooltypes=["WINDOW=CON:40/40/500/120/The Lost Hero Installation/AUTO/CLOSE",
                                                 "DELAY=0"], stack=8192),
        "ReadMe.info": diskobject(WBPROJECT, *readme_icon(), default_tool="SYS:Utilities/MultiView", stack=8192),
    }
    glows = glow_images()
    for n, d in files.items():
        parse(d)
        if n in glows:
            d = d + glow_form(*glows[n])
        files[n] = d
        open(os.path.join(outdir, n), "wb").write(d)
    return files


def preview(path="/tmp/icons.png"):
    from PIL import Image
    ims = [hero_icon(), drawer_icon(), disk_icon(), disk_icon(4), disk_icon(5), install_icon(), readme_icon()]
    H = max(i[0].shape[0] for i in ims)
    W = sum(i[0].shape[1] * 2 + 12 for i in ims)
    sheet = np.zeros((H, W, 3), np.uint8); sheet[:] = WBPAL[0]
    x = 0
    for a, b in ims:
        for im in (a, b):
            h, w = im.shape
            sheet[:h, x:x + w] = WBPAL[im]
            x += w + 6
    Image.fromarray(sheet).resize((W * 4, H * 8), Image.NEAREST).save(path)


if __name__ == "__main__":
    for n, d in build().items():
        print(n, len(d), parse(d))
    preview()
