"""0.116 (soleil0815: "so tolle Grafiken, nicht so langweilige Umgebung - fuer alle Level"): Huelle der Lauf-Abschnitte
aus soleil0815s grossen Umgebungsbildern (gfxsrc/huelle_<abschnitt>.jpg), wie der Biotunnel in Sky Raid.

Jedes Bild zeigt einen Gang, rundum vom selben Material eingerahmt. Daraus entstehen:
  fill    Fuellung 128 x 64, nahtlos (Materialband der Decke zweimal, um eine halbe Breite versetzt)
  top     Oberkante 128 x 16 (begehbare Kante: Moos, Gitter-Laufsteg ...), Ueberstand nach oben durchsichtig
  bot     Unterkante 128 x 16 (Deckenkante: Tropfsteine, Rohrenden ...), Ueberstand nach unten durchsichtig
Seitenkanten: nur Kontur und Lichtkante, innen bleibt die Fuellung sichtbar.
Umgerechnet mit der angezeigten Levelpalette (nach vivid), damit es im Spiel so aussieht wie auf dem Blatt.
Alles andere (Saeulen, Plattformen, Deko, Hintergrund) liefert weiter das Grafikmodul des Levels.
"""
import numpy as np
from PIL import Image
from scipy import ndimage
import pixconv
from gemworld import _img, _mag, periodic_x

S = 0.30                                   # Massstab Bild -> Spiel (Gang ~ 415 Bildpunkte -> ~125 Pixel)

# Ausschnitte je Abschnitt (Bilder 1584 x 672)
CLEAN = [(440, 2, 595, 80), (640, 2, 905, 80)]               # Deckenband ohne Russflecken (zwei Stuecke)
PLATEROW = (200, 0, 1370, 77)                                 # 0.118: eine Plattenreihe der Decke (Giesserei/Labor)
CAVE = dict(fill=[(470, 15, 940, 125)], top=(230, 536, 1080, 598), bot=(220, 88, 940, 150))
STEEL = dict(fill=CLEAN,                   # sauberes Stueck ohne Russflecken (wiederholt sich sonst)
              top=(200, 548, 770, 604), bot=(200, 82, 1370, 150))
SHEETS = {
    ("cave", "A"): ("huelle_1-1_biowork.jpg", CAVE),
    ("cave", "B"): ("huelle_1-2_depths.jpg", CAVE),
    ("foundry", "A"): ("huelle_2-1_foundry.jpg", STEEL),
    ("foundry", "B"): ("huelle_2-2_smelter.jpg", STEEL),
    ("lab", "A"): ("huelle_3-1_deeplab.jpg", STEEL),
    ("lab", "B"): ("huelle_3-2_vault.jpg", dict(fill=CLEAN,
                                               top=(200, 486, 780, 540), bot=(200, 82, 1370, 150))),
}
ALLOWED = tuple(range(1, 16))
BRICK = ("huelle_2-2_smelter.jpg", CLEAN)                     # Ofenmauer (Giesserei, Kartenwert 5)
STEELF = ("huelle_2-1_foundry.jpg", CLEAN)                    # Stahlplatten (Giesserei, Kartenwert 1)


SCALE = {}                                # 0.118 versucht: Hoehle 0.40 - gab Naehte zwischen den Baendern, zurueck


def _band(f, box, H, fill_mag=None):
    """Ausschnitt auf Hoehe H (Seitenverhaeltnis bleibt) -> RGB, Deckmaske."""
    a = _img(f); x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1].astype(float)
    m = ~_mag(c)
    m &= ~((c[..., 0] > c[..., 1] + 40) & (c[..., 2] > c[..., 1] + 40))      # rosa Saum
    m = ndimage.binary_opening(m, np.ones((3, 3)))
    if (~m).any() and m.any():
        ii = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
        c = c[ii[0], ii[1]]
    W = max(16, round((x1 - x0) * H / (y1 - y0)))
    rgb = pixconv.shrink(c, W, H)
    al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BOX)) > 128
    return rgb, al


def _per(rgb, W, blend=10):
    while rgb.shape[1] < W + blend + 4:
        rgb = np.concatenate([rgb, rgb[:, ::-1]], 1)
    return periodic_x(rgb, W, blend)


# ---- 0.118: Fels-Synthese (soleil0815: "Baukasten - die Felsen auf dem Bild sehen viel besser aus") -------------
# Statt ein Band zu wiederholen: aus ALLEN Felsflaechen des Bildes (Decke, Boden, Saeulen) wird eine grosse,
# nahtlose Felsflaeche zusammengesetzt - Flicken 32 x 32 mit 8 Pixel Ueberlappung, Naht entlang der Fugen
# (kleinster Unterschied, "Image Quilting"), danach waagrecht und senkrecht nahtlos gemacht.
# 0.122: Fels-Synthese (quilt, seit 0.118) und Maschinen-Flicken (0.119) ersetzt durch gemclean (ganze Steine / Platten)


def tune_palette(key, pal):
    """0.118: Farben 2-11 des Levels an soleil0815s Umgebungsbild anpassen (wie Sky Raid 0.115): gedaempfter Lloyd-
    Schritt, jede Farbe behaelt ihre Rolle (Rampen bleiben hell/dunkel geordnet). 1, 12-15 bleiben."""
    f, box = SHEETS[key]
    a = _img(f).astype(float)
    m = ndimage.binary_erosion(~_mag(a), np.ones((5, 5)))
    px = a[::3, ::3][m[::3, ::3]].reshape(-1, 3)
    px = px[~((px[:, 0] > px[:, 1] + 18) & (px[:, 2] > px[:, 1] + 18))]
    pal = np.array(pal, float).copy()
    w = np.array([0.3, 0.45, 0.25])
    tune = [2, 3, 4, 5, 6]                    # nur die Felsrampe; 7/8 (Laser, Lichter) und 9-11 (Stahl) bleiben
    for _ in range(8):
        d = (((px[:, None, :] - pal[None]) * w) ** 2).sum(-1)
        near = d.argmin(1) + 1
        for k in tune:
            sel = px[near == k]
            if len(sel) > 300:
                pal[k - 1] = 0.35 * pal[k - 1] + 0.65 * sel.mean(0)
    for grp in ((2, 3, 4, 5, 6),):
        cols = sorted([pal[k - 1] for k in grp], key=lambda c: c @ w)
        for k, c in zip(grp, cols):
            pal[k - 1] = c
    return [tuple(int(round(v)) for v in c) for c in pal]


class Huelle:
    """Wie ein Grafikmodul (tiles2.GW): rock_tile/metal_tile/overhang_tile neu, alles andere vom Levelmodul."""

    def __init__(self, base, key, pal):
        self.base = base
        self.key = key
        self.f, self.box = SHEETS[key]
        self.pal = np.array(pal, float)
        self._c = {}
        self.__name__ = "gemhuelle"

    def __getattr__(self, name):
        return getattr(self.base, name)

    def _q(self, rgb, m=None):
        ix = pixconv.to_idx_clean(np.clip(rgb, 0, 255), ALLOWED, self.pal, passes=1)   # 0.124: ohne Raster, keine Kruemel
        if m is not None:
            ix[~m] = 0
        return ix.astype(int)

    def _Hb(self, which):
        """Hoehe der Kantenleiste: Kastenhoehe im Massstab des Abschnitts (mindestens 16)."""
        y0, y1 = self.box[which][1], self.box[which][3]
        return max(16, round((y1 - y0) * SCALE.get(self.key[0], 16 / (y1 - y0))))

    def _H(self, h):
        return max(8, round(h * SCALE.get(self.key[0], S) / S)) if self.key[0] in SCALE else h

    def fill(self, mat=0):
        """mat 0: Hauptmaterial des Abschnitts; mat 5: Ofenmauer der Giesserei (Ziegel aus soleil0815s 2-2-Bild) -
        die Giesserei hatte bis 0.115 zwei Materialien (Stahl und Ziegel), das bleibt so."""
        k = ("fill", mat)
        if k not in self._c and mat == 0:
            # 0.122 (soleil0815: "sieht so schmutzig aus, koennte glatter sein" - Vorher/nachher-Bild abgenommen):
            # Hoehle aus ganzen Steinen seines Bildes neu verlegt, Giesserei/Labor genietete Platten + Gittertraeger
            import gemclean
            if self.key[0] == "cave":
                self._c[k] = gemclean.cobble(self.f, self.pal, cool=self.key[1] == "B", r=16, W=128)   # 0.123: kleinere Steine (wie 0.121)
            else:
                self._c[k] = gemclean.plates(self.f, self.pal, self._acc())
        if k not in self._c and mat in (1, 5):
            # 0.123 (soleil0815: "viel weniger schmutzig, leicht rostig, aber poliert"): 2-2-Stahl und Ofenmauer ebenfalls
            # sauber neu (bis 0.122 noch soleil0815s Band mit Russflecken und Rostnasen)
            import gemclean
            self._c[k] = (gemclean.bricks(BRICK[0], self.pal) if mat == 5
                          else gemclean.plates(STEELF[0], self.pal, (255, 150, 40)))
        if k not in self._c and self.key[0] in ("foundry", "lab"):
            # 0.118: Platten/Ziegel - vier Plattenreihen aus verschiedenen Stellen des ganzen Deckenbandes (Nieten und
            # Fugen bleiben ganz, Russflecken wiederholen sich erst nach 256 Pixeln und nie in derselben Reihe)
            f = BRICK[0] if mat == 5 else (STEELF[0] if mat == 1 else self.f)
            band, _ = _band(f, PLATEROW, 32)
            rows = []
            for r in range(2):                 # zwei Reihen zu 32 (Plattengroesse wie bisher), 256 breit
                o = (r * 131) % max(1, band.shape[1] - 280)
                rows.append(_per(band[:, o:o + 280], 256))
            self._c[k] = self._q(np.concatenate(rows, 0))
        if k not in self._c:
            f, box = BRICK if mat == 5 else (STEELF if mat == 1 else (self.f, self.box["fill"]))
            hb = self._H(32)
            p0 = _per(np.concatenate([_band(f, b, hb)[0] for b in box], 1), 128)   # Materialband zweimal, versetzt
            t = np.concatenate([p0, np.roll(p0, 64, 1)], 0)
            t = np.swapaxes(periodic_x(np.concatenate([np.swapaxes(t, 0, 1)] * 2, 1), 64, 6), 0, 1)
            self._c[k] = self._q(t)
        return self._c[k]

    def top(self):
        if "top" not in self._c and self.key[0] != "cave":
            import gemclean                              # 0.123: saubere Laufsteg-Kante statt gesprenkeltem Band
            self._c["top"] = gemclean.walk(self._wf(), self.pal, self._acc(), True)
        if "top" not in self._c:
            rgb, al = _band(self.f, self.box["top"], self._Hb("top"))
            rgb, al = rgb[:16], al[:16]                                  # Oberflaeche und der Fels darunter
            rgb = _per(rgb, 128); al = _per(al[..., None].astype(float), 128)[..., 0] > 0.5
            ix = self._q(rgb, al)
            ix[8:][ix[8:] == 0] = self.fill()[8:16, :128][ix[8:] == 0]      # unten nie Loecher
            self._c["top"] = ix
        return self._c["top"]

    def _wf(self):
        return STEELF[0] if self.key[0] == "foundry" else self.f     # Giesserei: Stege immer aus Stahl (auch 2-2)

    def _acc(self):
        return (255, 150, 40) if self.key[0] == "foundry" else (60, 230, 240)

    def bot(self):
        if "bot" not in self._c and self.key[0] != "cave":
            import gemclean                              # 0.123: saubere Unterkante (Traeger, Rohrstutzen)
            self._c["bot"] = gemclean.walk(self._wf(), self.pal, self._acc(), False)
        if "bot" not in self._c:
            rgb, al = _band(self.f, self.box["bot"], self._Hb("bot"))
            rgb, al = rgb[-16:], al[-16:]                                # Unterseite mit Tropfsteinen
            rgb = _per(rgb, 128); al = _per(al[..., None].astype(float), 128)[..., 0] > 0.5
            ix = self._q(rgb, al)
            ix[:8][ix[:8] == 0] = self.fill()[:8, :128][ix[:8] == 0]       # oben nie Loecher
            self._c["bot"] = ix
        return self._c["bot"]

    def side(self, left):
        k = ("side", left)
        if k not in self._c:
            lum = (self.pal * np.array([0.3, 0.59, 0.11])).sum(1)
            fl = self.fill()
            used = np.unique(fl[fl > 0])
            light = int(used[np.argmax(lum[used - 1])])
            ix = np.zeros((64, 16), int)
            ix[:, 0 if left else 15] = 1
            ix[:, 1 if left else 14] = light if left else 1
            self._c[k] = ix
        return self._c[k]

    def _edge_path(self, sx, right):
        """0.117: je Zeile (64, periodisch), wie viele Pixel am Seitenrand wegfallen - entlang der dunklen Fugen
        zwischen den Felsbrocken (wie gemworld 0.75: runde Steine statt gerader Kante)."""
        k = ("epath", sx, right)
        if k not in self._c:
            import gemworld
            col = self.fill()[:, sx * 16:sx * 16 + 16]
            lum = np.r_[0, (self.pal * np.array([0.3, 0.59, 0.11])).sum(1)][col]
            if right:
                lum = lum[:, ::-1]
            err = lum[:, 1:8] + 18 * np.abs(np.arange(7) - 2)[None, :]
            Hh = err.shape[0]
            self._c[k] = gemworld._seam_cols(np.concatenate([err] * 3, 0))[Hh:2 * Hh] + 1
        return self._c[k]

    def _round(self, at, tx, ty, solids, sx, ix, sy=None):
        """0.117 (soleil0815: "nicht wieder so kantig wie bei den allerersten Versuchen"): Hoehlenfels wie bis 0.115 -
        Seitenkanten folgen den Fugen der Brocken, Ecken rund (gemworld.round_edges, Radius 9)."""
        import gemworld
        sol = lambda x, y: at(x, y) in solids
        up0, dn0 = not sol(tx, ty - 1), not sol(tx, ty + 1)
        lf, rt = not sol(tx - 1, ty), not sol(tx + 1, ty)
        py = (ty % 4) * 16
        if not (lf or rt):
            return ix
        if up0 or dn0:
            return gemworld.round_edges(ix, lf, rt, up0 and not dn0, dn0 and not up0, py, up0 and dn0)
        fy = (sy if sy is not None else ty % 4) * 16
        base = self.fill()[fy:fy + 16, sx * 16:sx * 16 + 16]
        out = base
        if lf:
            out = gemworld._contour_left(out, self._edge_path(sx, False)[fy:fy + 16])
        if rt:
            out = gemworld._contour_left(out[:, ::-1], self._edge_path(sx, True)[fy:fy + 16])[:, ::-1]
        return out

    def rock_tile(self, at, tx, ty, v, solids):
        import gemlab
        mat = 0
        if self.key[0] == "foundry":
            if v == 5:                          # Ofenmauer: Ofenfenster in grossen Flaechen wie bis 0.115
                wx, wy = (tx - 5) % 24, (ty - 3) % 14
                if wx < 2 and wy < 3:
                    x0, y0 = tx - wx, ty - wy
                    if all(at(x0 + i, y0 + j) == 5 for i in range(-1, 3) for j in range(-1, 4)):
                        t = self.base.window()[wy * 16:wy * 16 + 16, wx * 16:wx * 16 + 16]
                        return ("fwin", wx, wy), t, t > 0
                mat = 5
            elif self.key[1] == "B":            # 2-2: Stahl aus dem 2-1-Bild (im 2-2-Bild ist alles Ziegel)
                mat = 1
        if self.key[0] == "lab":                # Monitore in grossen Wandflaechen wie bis 0.115 (gemlab 0.99)
            wx, wy = (tx - 7) % 22, (ty - 4) % 12
            if wx < 2 and wy < 2:
                x0, y0 = tx - wx, ty - wy
                if all(at(x0 + i, y0 + j) in solids and at(x0 + i, y0 + j) in (1, 4, 5)
                       for i in range(-1, 3) for j in range(-1, 3)):
                    mon = self.base.monitor()
                    t = np.zeros((32, 32), int); t[3:29] = mon
                    sx = (tx + 3 * (ty // 4)) % 8
                    base = self.fill()[(ty % 4) * 16:(ty % 4) * 16 + 16, sx * 16:sx * 16 + 16].copy()
                    part = t[wy * 16:wy * 16 + 16, wx * 16:wx * 16 + 16]
                    base[part > 0] = part[part > 0]
                    return ("hmon", self.key, wx, wy, sx, ty % 4), base, base > 0
        f = self.fill(mat)
        FH, FW = f.shape[0] // 16, f.shape[1] // 16   # 0.118: Hoehle 16 x 8 (Fels-Synthese), sonst 8 x 4
        sy = ty % FH
        sx = (tx + (0 if self.key[0] == "cave" else 3 * (ty // FH))) % FW   # versetzt (Hoehle: Synthese ist nahtlos - Versatz gaebe Naehte)
        ix = f[sy * 16:sy * 16 + 16, sx * 16:sx * 16 + 16]
        flags, ix = gemlab._edge_mix(ix, at, tx, ty, solids, self.top(), self.bot(), self.side(True), self.side(False))
        txc = tx % 8
        if self.key[0] == "cave":
            # 0.123 (soleil0815: "die Seiten und Ecken passen nicht"): Seitenkanten/Ecken nicht mehr aus einer festen Spalte
            # (0.118) - mit ganzen Steinen sah man dort halbe Steine neben falschen Nachbarn. Jetzt der Fels genau
            # dieser Stelle, die Kante folgt seinen Fugen (es ist genug Kachelplatz da)
            if flags[0]:                        # Oberkante mit Hoeckern (ohne gerade Seitenlinie), dann rund schneiden
                ix = self.top_hump(txc, flags[2], flags[3], sx, sy)
            elif flags[1]:
                ix = self._edge_comp(False, sy)[:, sx * 16:sx * 16 + 16].copy()
            ix = self._round(at, tx, ty, solids, sx, ix, sy)
        if flags[0] and self.key[0] == "cave":
            k = ("hu", self.key, "t2", sx, sy) + flags      # 0.120: Kante auf dem Fels ihrer Stelle
        elif flags[1] and self.key[0] == "cave":
            k = ("hu", self.key, "b2", sx, sy) + flags
        elif flags[0]:
            k = ("hu", self.key, "t", txc) + flags          # Kanten laufen durch (ohne Versatz)
        elif flags[1]:
            k = ("hu", self.key, "b", txc) + flags
        else:
            k = ("hu", self.key, mat, sx, sy) + flags
        return k, ix, ix > 0

    def metal_tile(self, at, tx, ty, solids):
        if self.key[0] == "cave":           # 0.117: Stahl-Bunker in der Hoehle bleibt Stahl (eigenes Material wie bis 0.115)
            return self.base.metal_tile(at, tx, ty, solids)
        k, ix, mk = self.rock_tile(at, tx, ty, 1, solids)
        return k, ix

    # ---- 0.117: Felshoecker ueber der Oberkante (Hoehle) - wie bis 0.115: die Oberflaeche woelbt sich ueber jedem
    # Brocken bis 4 Pixel nach oben (HUMP_SCALE-Regel 0.81: Fuesse stecken nicht im Fels), zu offenen Enden hin flach
    BOULD = (18, 13, 19, 14, 16, 17, 15, 16)          # Brockenbreiten, Summe 128 (Periode der Oberkante)
    HMAX = 4

    def hprof(self):
        if "hprof" not in self._c:
            h = np.zeros(128, int); x0 = 0
            for w in self.BOULD:
                for x in range(w):
                    t = (x + 0.5 - w / 2) / (w / 2)
                    h[x0 + x] = int(round(self.HMAX * np.sqrt(max(0.0, 1 - t * t)) - 0.4))
                x0 += w
            self._c["hprof"] = np.clip(h, 0, self.HMAX)
        return self._c["hprof"]

    def _hcols(self, tx, lf, rt):
        h = self.hprof()[(tx % 8) * 16:(tx % 8) * 16 + 16].copy()
        R = 9                                            # zum offenen Ende hin auslaufen (runde Ecke darunter)
        for x in range(16):
            if lf:
                h[x] = min(h[x], max(0, x - R + 4))
            if rt:
                h[x] = min(h[x], max(0, 15 - x - R + 4))
        return h

    def _top_ext(self):
        if "text" not in self._c:
            self._c["text"] = np.concatenate([self.top(), self.fill()[0:16, :128]], 0)
        return self._c["text"]

    def top_hump(self, tx, lf, rt, sx=None, sy=None):
        """Oberkanten-Kachel, um die Hoecker nach oben verschoben (Spalte x beginnt h(x) Zeilen tiefer im Kantenbild).
        0.120: mit sx/sy liegt die Kante auf genau dem Fels, der an dieser Stelle waere (keine Naht darunter)."""
        h = self._hcols(tx, lf, rt)
        if sx is None:
            ext = self._top_ext(); X = (tx % 8) * 16
        else:
            ext = self._edge_comp(True, sy); X = sx * 16
        out = np.zeros((16, 16), int)
        for x in range(16):
            out[:, x] = ext[h[x]:h[x] + 16, X + x]
        return out

    def _edge_comp(self, top, sy):
        """0.120 (soleil0815: "die Teile passen nicht richtig zusammen"): Ober-/Unterkante ueber die Fels-Synthese
        legen - unter der Oberflaeche (Gras, Kante aus soleil0815s Bild) geht es nicht mit einem anderen Fels weiter,
        sondern mit genau dem Fels der Zeile; der Uebergang folgt den Fugen (kleinster Unterschied), ueber die ganze
        Breite in einem Zug, damit Nachbarkacheln zusammenpassen. Oben: 32 Zeilen (Kante + Zeile darunter)."""
        k = ("ecomp", top, sy)
        if k not in self._c:
            import gemworld
            f = self.fill(); FH = f.shape[0]; FWp = f.shape[1]
            lumt = np.r_[0, (self.pal * np.array([0.3, 0.59, 0.11])).sum(1)]
            band = self.top() if top else self.bot()
            band = np.tile(band, (1, FWp // band.shape[1]))
            rows = 32 if top else 16
            base = f[[(sy * 16 + r) % FH for r in range(rows)]].copy()
            r0, r1 = (6, 16) if top else (0, 10)
            bl, fl = lumt[band[r0:r1]], lumt[base[r0:r1]]
            err = (bl - fl) ** 2 + np.where(band[r0:r1] == 0, 1e6, 0)
            if top:
                err[-1] += 0                           # unterste Bandzeile erlaubt (dann ganz Band)
            cut = gemworld._seam_cols(err.T) + r0      # je Spalte: erste Zeile aus dem Fels (oben) / letzte (unten)
            out = base
            for x in range(FWp):
                if top:
                    out[:cut[x], x] = band[:cut[x], x]
                else:
                    out[cut[x] + 1:16, x] = band[cut[x] + 1:16, x]
            self._c[k] = out
        return self._c[k]

    def overhang_tile(self, at, tx, ty, solids):
        if self.key[0] != "cave":
            return None                     # Stahl bleibt gerade (Kanten bringen Rohrenden/Gitter mit)
        b = at(tx, ty + 1)
        if b in solids and b in (1, 5):
            lf = at(tx - 1, ty + 1) not in solids; rt = at(tx + 1, ty + 1) not in solids
            tc = tx % 8                                           # wie die Kante darunter (0.123: keine feste Spalte mehr)
            h = self._hcols(tc, lf, rt); X = tc * 16; t = self.top()
            ix = np.zeros((16, 16), int)
            for x in range(16):
                if h[x]:
                    ix[16 - h[x]:, x] = t[0:h[x], X + x]       # gleiche Spalte wie top_hump - lueckenlos
            if (ix > 0).any():
                return ("huh", self.key, tc, lf, rt), ix
        return None
