"""0.164: Cover fuer die Soundtrack-CD - Vorderseite (120 x 120 mm), Rueckseite mit Ruecken (151 x 118 mm),
CD-Aufdruck (118 mm). 300 dpi, dazu eine PDF zum Ausdrucken (A4, Originalgroesse, Schnittmarken).
Aufruf: python cover.py LAENGEN.TXT ZIELORDNER"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
DPI = 300
mm = lambda v: int(round(v / 25.4 * DPI))
FONT = os.path.join(ROOT, "gfxsrc", "Poppins-Bold.ttf")
FONT2 = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
FONT3 = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf"
ORANGE, GOLD, DARK = (255, 150, 40), (255, 214, 120), (8, 6, 14)

tracks = [l.rstrip("\n").split("|") for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
out = sys.argv[2]
os.makedirs(out, exist_ok=True)

# Titelbild (Spielgrafik 320 x 236) ohne Menue
tb = os.path.join(out, "_titel.png")
os.system(f'/home/claude/venv/bin/python "{os.path.join(HERE, "titelbild.py")}" "{tb}"')
art = Image.open(tb).convert("RGB")
os.remove(tb)


def logo(width):
    """soleil0815s Chrom-Logo (Magenta ausgestanzt)"""
    a = np.asarray(Image.open(os.path.join(ROOT, "gfxsrc", "titel_logo.jpg")).convert("RGB")).astype(int)
    a = a[20:500, 40:2030]
    key = (a[..., 0] > 170) & (a[..., 2] > 170) & (a[..., 1] < 110)
    al = np.where(key, 0, 255).astype(np.uint8)
    im = Image.fromarray(np.dstack([a.astype(np.uint8), al]), "RGBA")
    im = im.crop(im.getbbox())
    h = int(im.height * width / im.width)
    im = im.resize((width, h), Image.LANCZOS)
    # Ausgestanzter Rand: Alpha leicht schrumpfen (kein Magentasaum)
    r, g, b, aa = im.split()
    aa = aa.filter(ImageFilter.MinFilter(3))
    im.putalpha(aa)
    return im


def text(d, xy, s, size, fill, font=FONT, anchor="la", stroke=0, sfill=(0, 0, 0)):
    f = ImageFont.truetype(font, size)
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)
    return f


def gradtext(img, xy, s, size, anchor="mm", font=FONT):
    """Schrift mit Metallverlauf wie im Spiel (gelb -> orange -> rot)"""
    f = ImageFont.truetype(font, size)
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).text(xy, s, font=f, fill=255, anchor=anchor)
    bb = m.getbbox()
    g = Image.new("RGB", img.size)
    gd = ImageDraw.Draw(g)
    for y in range(bb[1], bb[3] + 1):
        t = (y - bb[1]) / max(1, bb[3] - bb[1])
        c = tuple(int(a + (b - a) * t) for a, b in zip((255, 240, 170), (255, 70, 30)))
        gd.line([(0, y), (img.width, y)], fill=c)
    sh = Image.new("L", img.size, 0)
    ImageDraw.Draw(sh).text((xy[0] + size // 18, xy[1] + size // 18), s, font=f, fill=200, anchor=anchor)
    img.paste((0, 0, 0), mask=sh)
    img.paste(g, mask=m)


# ---------------- Vorderseite 120 x 120 mm ----------------
S = mm(120)
sc = S / art.height
big = art.resize((int(art.width * sc) + 1, S), Image.NEAREST)          # Pixelgrafik bleibt scharf
x0 = min(big.width - S, max(0, int(226 * sc - S * 0.56)))              # Held etwas rechts der Mitte
front = big.crop((x0, 0, x0 + S, S))
# oben und unten abdunkeln (Platz fuer Logo und Unterzeile)
a = np.asarray(front).astype(float)
yy = np.linspace(0, 1, S)[:, None]
shade = np.clip(1 - np.maximum(0, 0.30 - yy) * 2.2 - np.maximum(0, yy - 0.74) * 2.6, 0.25, 1)
front = Image.fromarray((a * shade[..., None]).astype(np.uint8))
lg = logo(int(S * 0.88))
front.paste(lg, ((S - lg.width) // 2, int(S * 0.035)), lg)
gradtext(front, (S // 2, int(S * 0.875)), "ORIGINAL SOUNDTRACK", int(S * 0.062))
d = ImageDraw.Draw(front)
text(d, (S // 2, int(S * 0.945)), "AMIGA CD32  ·  AMIGA 1200 CD", int(S * 0.026), (220, 220, 235), FONT2, "mm")
front.save(os.path.join(out, "Cover-Vorderseite.png"), dpi=(DPI, DPI))

# ---------------- Rueckseite 151 x 118 mm (Ruecken je 6,5 mm) ----------------
BW, BH, SP = mm(151), mm(118), mm(6.5)
bg = art.resize((BW, int(art.height * BW / art.width)), Image.BILINEAR).crop((0, 0, BW, BH))
bg = bg.filter(ImageFilter.GaussianBlur(18))
back = Image.blend(Image.new("RGB", (BW, BH), DARK), bg, 0.22)
d = ImageDraw.Draw(back)
for x in (SP, BW - SP):
    d.line([(x, 0), (x, BH)], fill=(70, 60, 80), width=2)
# Ruecken: Titel senkrecht
for x0_, rot in ((0, 90), (BW - SP, 270)):
    sp = Image.new("RGB", (BH, SP), DARK)
    sd = ImageDraw.Draw(sp)
    text(sd, (BH // 2, SP // 2), "THE LOST HERO  ·  ORIGINAL SOUNDTRACK", int(SP * 0.52), GOLD, FONT2, "mm")
    back.paste(sp.rotate(rot, expand=True), (x0_, 0))
L, R = SP + mm(7), BW - SP - mm(7)
gradtext(back, ((L + R) // 2, mm(9)), "THE LOST HERO", mm(7.2))
text(d, ((L + R) // 2, mm(15.5)), "ORIGINAL SOUNDTRACK", mm(3.2), (225, 225, 235), FONT2, "mm")
# Titelliste in zwei Spalten, Abschnitt klein darunter
fT = ImageFont.truetype(FONT2, mm(2.55))
fS = ImageFont.truetype(FONT3, mm(1.95))
colw = (R - L - mm(6)) // 2
y0, lh = mm(21), mm(6.3)
half = (len(tracks) + 1) // 2
for i, (nn, t, s, ln) in enumerate(tracks):
    c, r = divmod(i, half)
    x, y = L + c * (colw + mm(6)), y0 + r * lh
    d.text((x, y), nn, font=fT, fill=ORANGE)
    d.text((x + mm(6), y), t, font=fT, fill=(240, 240, 245))
    d.text((x + colw, y), ln, font=fT, fill=(200, 200, 210), anchor="ra")
    d.text((x + mm(6), y + mm(3.0)), s.upper(), font=fS, fill=(150, 140, 170))
tot = sum(int(l.split(":")[0]) * 60 + int(l.split(":")[1]) for *_, l in tracks)
yb = BH - mm(14)
d.line([(L, yb - mm(2)), (R, yb - mm(2))], fill=(90, 70, 60), width=2)
text(d, (L, yb), f"Total {tot // 60}:{tot % 60:02d}", mm(2.4), GOLD, FONT2)
text(d, (L, yb + mm(4)), "Music: Soleil0815 (made with Google Gemini)  ·  Game design: Soleil0815  ·  "
     "Artwork: Soleil0815 with Google Gemini  ·  Code: Claude", mm(1.9), (200, 200, 210), FONT3)
text(d, (L, yb + mm(7.5)), "The Lost Hero for Amiga CD32 and Amiga 1200 with CD-ROM  ·  helfi.space  ·  (C) 2026 Soleil0815",
     mm(1.9), (160, 155, 175), FONT3)
back.save(os.path.join(out, "Cover-Rueckseite.png"), dpi=(DPI, DPI))

# ---------------- CD-Aufdruck 118 mm (Loch 15 mm) ----------------
D = mm(118)
disc = Image.new("RGB", (D, D), (255, 255, 255))
sc2 = D / art.height
big2 = art.resize((int(art.width * sc2) + 1, D), Image.NEAREST)
xx = min(big2.width - D, max(0, int(226 * sc2 - D * 0.55)))
disc.paste(big2.crop((xx, 0, xx + D, D)), (0, 0))
a = np.asarray(disc).astype(float)
yy, xg = np.mgrid[0:D, 0:D]
rr = np.hypot(xg - D / 2, yy - D / 2)
dim = np.clip(1 - np.maximum(0, rr - D * 0.30) / (D * 0.2) * 0.45, 0.5, 1)
disc = Image.fromarray((a * dim[..., None]).astype(np.uint8))
lg2 = logo(int(D * 0.62))
disc.paste(lg2, ((D - lg2.width) // 2, int(D * 0.13)), lg2)
gradtext(disc, (D // 2, int(D * 0.80)), "ORIGINAL SOUNDTRACK", int(D * 0.045))
mask = Image.new("L", (D, D), 0)
md = ImageDraw.Draw(mask)
md.ellipse((0, 0, D - 1, D - 1), fill=255)
h = mm(15) // 2
md.ellipse((D // 2 - h, D // 2 - h, D // 2 + h, D // 2 + h), fill=0)
label = Image.new("RGB", (D, D), (255, 255, 255))
label.paste(disc, mask=mask)
ImageDraw.Draw(label).ellipse((D // 2 - mm(20) // 2, D // 2 - mm(20) // 2, D // 2 + mm(20) // 2, D // 2 + mm(20) // 2),
                               outline=(200, 200, 200), width=2)
label.save(os.path.join(out, "CD-Aufdruck.png"), dpi=(DPI, DPI))

# ---------------- PDF: A4, Originalgroesse, Schnittmarken ----------------
A4 = (mm(210), mm(297))


def page(im, title):
    p = Image.new("RGB", A4, (255, 255, 255))
    x, y = (A4[0] - im.width) // 2, mm(30)
    p.paste(im, (x, y))
    pd = ImageDraw.Draw(p)
    k = mm(5)
    for cx, cy in ((x, y), (x + im.width, y), (x, y + im.height), (x + im.width, y + im.height)):
        pd.line([(cx - k - mm(1) if cx == x else cx + mm(1), cy), (cx - mm(1) if cx == x else cx + k + mm(1), cy)], fill=0, width=2)
        pd.line([(cx, cy - k - mm(1) if cy == y else cy + mm(1)), (cx, cy - mm(1) if cy == y else cy + k + mm(1))], fill=0, width=2)
    text(pd, (A4[0] // 2, mm(15)), title, mm(5), (0, 0, 0), FONT2, "mm")
    text(pd, (A4[0] // 2, A4[1] - mm(15)), "Print at 100 % (actual size), cut along the marks.", mm(3), (90, 90, 90), FONT3, "mm")
    return p


pages = [page(front, "THE LOST HERO - Original Soundtrack - Front (120 x 120 mm)"),
         page(back, "Back inlay with spines (151 x 118 mm, fold at the thin lines)"),
         page(label, "Disc label (118 mm)")]
pages[0].save(os.path.join(out, "TheLostHero-Soundtrack-Cover.pdf"), save_all=True, append_images=pages[1:], resolution=DPI)
print("Cover fertig:", out)
