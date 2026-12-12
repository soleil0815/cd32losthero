"""0.132: Outtakes fuer den Abspann (soleil0815, 24.11.: "Outtakes aus der Entwicklung - die ueblen fruehen Grafiken
und Sounds, meine Flueche, deine Antworten"; 04.12.: "die Idee mit den kleinen Trickfilmen ist auch schoen").

Jede Szene: oben ein Filmbild 320 x 150 (Klappe mit Nummer und Version, bis zu 4 Bilder Trickfilm), unten der
Wortwechsel (4 Zeilen, im Spiel eingetippt). Grafik aus dem Projektarchiv (gfxsrc/outtakes, frueheste Figuren aus
mock.py) - so, wie sie damals wirklich aussahen.
"""
import os
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OT = os.path.join(HERE, "gfxsrc", "outtakes")
W, H = 320, 138                 # dazu oben 12 Zeilen schwarz (die Rasterzeilen unter dem Bild lesen dort weiter)
BOX = (8, 26, 312, 134)          # Bildfenster im Filmstreifen


def _load(name):
    return Image.open(os.path.join(OT, name)).convert("RGB")


def _key(img):
    """Hintergrundfarbe (Ecke links oben) durchsichtig machen."""
    a = np.asarray(img.convert("RGB")).astype(int)
    bgc = a[0, 0]
    m = (np.abs(a - bgc).sum(-1) > 24)
    return Image.fromarray(np.dstack([a.astype(np.uint8), (m * 255).astype(np.uint8)]), "RGBA")


def frame_bg(no, ver):
    """Filmstreifen: dunkel, oben Lochreihe und die Klappe 'OUTTAKE n  V0.xx'."""
    im = Image.new("RGB", (W, H), (10, 10, 14))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W - 1, 21), fill=(24, 22, 28))
    for x in range(6, W, 16):
        d.rectangle((x, 4, x + 7, 9), fill=(70, 66, 74))
    import gemfont
    _, a = gemfont.render(f"OUTTAKE {no}", 10, gap=0.12, space=0.5)
    a = a[:14]
    col = np.array([255, 196, 60], np.uint8)
    arr = np.asarray(im).copy()
    arr[12 - 6 + 4:12 - 6 + 4 + a.shape[0], 10:10 + a.shape[1]][a[:, :min(a.shape[1], 150)]] = col
    _, b = gemfont.render(ver, 10, gap=0.12, space=0.5)
    b = b[:14]
    arr[10:10 + b.shape[0], W - 10 - b.shape[1]:W - 10][b] = np.array([170, 170, 190], np.uint8)
    im = Image.fromarray(arr)
    d = ImageDraw.Draw(im)
    d.rectangle((BOX[0] - 2, BOX[1] - 2, BOX[2] + 1, BOX[3] + 1), outline=(60, 56, 64))
    return im


def put(bg, img, fit=True, pos=None):
    bw, bh = BOX[2] - BOX[0], BOX[3] - BOX[1]
    if fit:
        s = min(bw / img.width, bh / img.height)
        img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)
    x = BOX[0] + (bw - img.width) // 2 if pos is None else BOX[0] + pos[0]
    y = BOX[1] + (bh - img.height) // 2 if pos is None else BOX[1] + pos[1]
    bg = bg.copy()
    bg.paste(img, (x, y))
    return bg


def _rgba_idx(idx, pal, scale=2):
    idx = np.asarray(idx)
    p = np.array([(0, 0, 0)] + [tuple(c) for c in pal], np.uint8)
    rgb = p[idx]
    a = ((idx > 0) * 255).astype(np.uint8)
    im = Image.fromarray(np.dstack([rgb, a]), "RGBA")
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


def scene1():
    """V0.1: der allererste Platzhalter-Held und der erste Gleiter (aus mock.py / glider2.py)."""
    import mock, glider2
    hero = _rgba_idx(mock.hero(None), mock.HERO, 2)
    gl = _rgba_idx(glider2.glider(0), mock.HERO, 2)
    bg = frame_bg(1, "V0.1")
    out = []
    for k in range(2):
        f = bg.copy()
        f.paste(hero, (40, BOX[1] + 14 + k * 2), hero)
        f.paste(gl, (150, BOX[1] + 30 - k * 3), gl)
        out.append(f)
    return out


def scene2():
    """V0.43: die Sprachausgabe - zu hoch ("Mickey Mouse")."""
    import mock
    hero = _rgba_idx(mock.hero(None), mock.HERO, 2)
    bg = frame_bg(2, "V0.43")
    b = hero
    out = []
    for k in range(2):
        f = bg.copy()
        f.paste(hero, (BOX[0] + 50, BOX[1] + 4 + k), hero)
        d = ImageDraw.Draw(f)
        x0 = 172
        d.ellipse((x0, 32 + k * 3, x0 + 132 - k * 4, 88 + k * 3), fill=(240, 240, 250), outline=(20, 20, 30))
        d.polygon([(x0 + 10, 78 + k * 3), (x0 - 14, 94), (x0 + 30, 84 + k * 3)], fill=(240, 240, 250))
        import gemfont
        _, a = gemfont.render("HELLO!" if k == 0 else "HELLOOO!", 14, gap=0.12, space=0.5)
        arr = np.asarray(f).copy()
        ty, tx = 50 + k * 3, x0 + 66 - k * 2 - a.shape[1] // 2
        arr[ty:ty + a.shape[0], tx:tx + a.shape[1]][a] = np.array([200, 40, 60], np.uint8)
        out.append(Image.fromarray(arr))
    return out


def scene3():
    """V0.72: der "hinkende" Held - der Laufzyklus von damals (soleil0815s Rueckmeldung zu 0.72)."""
    sheet = _load("held_lauf_072.png")
    bg = frame_bg(3, "V0.72")
    out = []
    for k, i in enumerate((0, 2, 4, 6)):
        fr = _key(sheet.crop((i * 192, 0, i * 192 + 192, 192)).resize((104, 104), Image.NEAREST))
        f = bg.copy()
        f.paste(fr, (BOX[0] + 30 + k * 34, BOX[1]), fr)
        out.append(f)
    return out


def scene4():
    """V0.75: Hoehle "braun in braun" - zusammengesteckt wie ein Baukasten."""
    return [put(frame_bg(4, "V0.75"), _load("spiel_075.png"))]


def scene5():
    """V0.90: Bosstruemmer "wie Lego-Steine" - ein Boss zerfaellt in Quadrate."""
    import gemcore
    ix = np.asarray(gemcore.heart(0))                     # das Nexus Heart (zerfiel in 0.90 noch wie Lego)
    pal = np.array([(0, 0, 0)] + [tuple(c) for c in gemcore.PAL], np.uint8)
    rgb = pal[ix]
    ys, xs = np.nonzero(ix)
    rgb = rgb[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; ixc = ix[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    bg = frame_bg(5, "V0.90")
    bw, bh = 128, 96
    b = Image.fromarray(rgb).resize((bw, bh), Image.NEAREST)
    mag = np.asarray(Image.fromarray(((ixc == 0) * 255).astype(np.uint8)).resize((bw, bh), Image.NEAREST)) > 0
    out = []
    rng = np.random.default_rng(90)
    blocks = [(x, y, rng.uniform(-3, 3), rng.uniform(-4, 1)) for y in range(0, bh, 16) for x in range(0, bw, 16)]
    for k in range(4):
        f = bg.copy()
        cx, cy = BOX[0] + 88, BOX[1] + 6
        for (x, y, vx, vy) in blocks:
            tile = b.crop((x, y, x + 16, y + 16))
            m = Image.fromarray(((~mag[y:y + 16, x:x + 16]) * 255).astype(np.uint8))
            if k == 0:
                f.paste(tile, (cx + x, cy + y), m)
            else:
                t = k * 6
                px, py = int(cx + x + vx * t * 1.6), int(cy + y + vy * t + 0.5 * t * t * 0.4)
                if BOX[1] <= py < BOX[3] - 16 and BOX[0] <= px < BOX[2] - 16:
                    f.paste(tile, (px, py), m)
        out.append(f)
    return out


def scene6():
    """V0.94: der Kettenblitz loest von allein aus."""
    sheet = _load("held_lauf_072.png")
    hero = _key(sheet.crop((0, 0, 192, 192)).resize((104, 104), Image.NEAREST))
    kb = Image.open(os.path.join(HERE, "gfxsrc", "kettenblitz.jpg")).convert("RGB")
    bg = frame_bg(6, "V0.94")
    out = []
    rng = np.random.default_rng(94)
    for k in range(3):
        f = bg.copy()
        f.paste(hero, (BOX[0] + 20, BOX[1] + 6), hero)
        d = ImageDraw.Draw(f)
        for _ in range(2 + k):
            x, y = BOX[0] + 110, BOX[1] + 50 + int(rng.integers(-20, 20))
            pts = [(x, y)]
            for j in range(9):
                x += int(rng.integers(12, 22)); y += int(rng.integers(-14, 14))
                y = max(BOX[1] + 4, min(BOX[3] - 4, y))
                pts.append((min(x, BOX[2] - 2), y))
            d.line(pts, fill=(120, 200, 255), width=3)
            d.line(pts, fill=(240, 250, 255), width=1)
        out.append(f)
    return out


def scene7():
    """V0.131: der Leviathan schiebt ein Stueck Wand mit (Bilder aus dem Test vor der Korrektur)."""
    bg = frame_bg(7, "V0.131")
    return [put(bg, _load(f"leviathan_131_{i}.png").crop((50, 20, 430, 330))) for i in range(3)]


def scene8():
    """V0.131: Turm aus blauem Stein und der Aufwind - "lieblos dahingerotzt"."""
    bg = frame_bg(8, "V0.131")
    return [put(bg, _load("spire_131.png")), put(bg, _load("aufwind_131.png"))]


# Wortwechsel (Spieltexte englisch): soleil0815s Worte aus dem Chat, darunter die Antwort
SCENES = [
    ("ot1", scene1, ['MICHAEL: "ALL OF IT STILL LOOKS', 'SO AMATEURISH!"', 'CLAUDE: "NOTED. BACK TO THE', 'DRAWING BOARD."']),
    ("ot2", scene2, ['MICHAEL: "NOW THE VOICE SOUNDS', 'LIKE MICKEY MOUSE!"', 'CLAUDE: "TOO HIGH. THEN TOO LOW.', 'WE MET HALFWAY."']),
    ("ot3", scene3, ['MICHAEL: "WHY DOES MY HERO', 'WALK LIKE HE IS LIMPING?"', 'CLAUDE: "ONE LEG IN FRONT OF THE', 'OTHER. TOOK US EIGHT VERSIONS."']),
    ("ot4", scene4, ['MICHAEL: "BROWN IN BROWN. LOOKS', 'LIKE A CHEAP CONSTRUCTION KIT!"', 'CLAUDE: "BACK TO YOUR OWN ART.', 'BY HAND THIS TIME."']),
    ("ot5", scene5, ['MICHAEL: "THE BOSS FALLS APART', 'LIKE LEGO BRICKS!"', 'CLAUDE: "NOW HE IS TORN TO', 'PROPER PIECES."']),
    ("ot6", scene6, ['MICHAEL: "THE CHAIN BOLT FIRES', 'ALL BY ITSELF!"', 'CLAUDE: "IT WAS VERY MOTIVATED.', 'FIXED."']),
    ("ot7", scene7, ['MICHAEL: "THE BOSS PUSHES A PIECE', 'OF THE WALL AROUND!"', 'CLAUDE: "24 PIXELS TO THE LEFT.', 'THE WALL STAYS."']),
    ("ot8", scene8, ['MICHAEL: "SLAPPED TOGETHER WITHOUT', 'LOVE. THE UPDRAFT LOOKS LIKE S***!"', 'CLAUDE: "REBUILT BOTH SECTIONS.', 'THE UPDRAFT IS A FAN NOW."']),
]
for _n, _f, _t in SCENES:
    for _s in _t:
        assert len(_s) <= 38, _s


def frames(fn):
    """Bilder der Szene als RGB 0..1 (H x W x 3), hoechstens 4."""
    fr = fn()
    assert 1 <= len(fr) <= 4
    return [np.vstack([np.zeros((12, W, 3)), np.asarray(f.convert("RGB")).astype(float) / 255.0]) for f in fr]
