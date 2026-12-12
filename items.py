"""Extras (16x16) - jedes mit eigener Form, Farbe und Buchstabe, damit man sofort sieht, was es ist.
Farbindizes der Vordergrund-Palette (mock.FG): 1 Kontur, 4-6 Orange/Gold, 7-8 Gruen, 9-12 Stahl..Weiss, 13 Rot, 14 Gelb, 15 Cyan."""
import numpy as np

GLYPH = {
    "P": ["####.", "##.##", "##.##", "####.", "##...", "##...", "##..."],
    "L": ["##...", "##...", "##...", "##...", "##...", "#####", "#####"],
    "S": [".####", "#####", "##...", "####.", "..###", "#####", "####."],
    "W": ["#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", "#####", ".#.#."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "O": [".###.", "##.##", "#...#", "#.#.#", "#...#", "##.##", ".###."],
    "H": ["#####", "#####", "##.##", "##.##", "##.##", ".###.", "..#.."],
    "1": [".##", "###", ".##", ".##", ".##", ".##", "###"],
    "U": ["#.#", "#.#", "#.#", "#.#", "###"],
    "p": ["###", "#.#", "###", "#..", "#.."],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
}


def _put(a, g, x, y, col, shadow=1):
    for j, row in enumerate(g):
        for i, ch in enumerate(row):
            if ch == "#":
                if shadow and y + j + 1 < 16 and x + i + 1 < 16 and a[y + j + 1, x + i + 1] != col:
                    a[y + j + 1, x + i + 1] = shadow
    for j, row in enumerate(g):
        for i, ch in enumerate(row):
            if ch == "#":
                a[y + j, x + i] = col


def capsule(letter, light, fill, dark, ink=12):
    a = np.zeros((16, 16), np.uint8)
    for y in range(16):
        for x in range(16):
            dx = max(3 - x, x - 12, 0); dy = max(3 - y, y - 12, 0)
            d = dx * dx + dy * dy
            if d <= 9:
                a[y, x] = 1                      # Kontur
            if d <= 4 and 1 <= x <= 14 and 1 <= y <= 14:
                a[y, x] = fill
    for x in range(3, 13):
        a[1, x] = light; a[14, x] = dark
    for y in range(3, 13):
        a[y, 1] = light; a[y, 14] = dark
    a[2, 2] = light; a[13, 13] = dark; a[2, 3] = 12; a[2, 4] = 12       # Glanzpunkt
    for y in range(11, 14):
        for x in range(2, 14):
            if a[y, x] == fill and (x + y) % 2 == 0 and y >= 12:
                a[y, x] = dark
    g = GLYPH[letter]
    _put(a, g, 8 - len(g[0]) // 2 - (len(g[0]) % 2), 4, ink)
    return a


def plasma():
    return capsule("P", 14, 5, 3)


def laser():
    return capsule("L", 12, 15, 9, ink=12)


def satellite():
    return capsule("S", 12, 10, 9, ink=14)


def wave():
    return capsule("W", 14, 13, 3)


def podcap():
    return capsule("O", 14, 9, 1, ink=15)


def shieldcap():
    return capsule("H", 12, 8, 7, ink=12)


def bounce():
    return capsule("R", 15, 7, 1, ink=12)


def missile():
    """0.62: Lenkraketen - rote Kapsel mit M"""
    return capsule("M", 14, 13, 2, ink=12)


def heart():
    rows = ["................",
            "..ooo....ooo....",
            ".orrro..orrro...",
            "orwwrroorrrrro..",
            "orwrrrrrrrrrro..",
            "orrrrrrrrrrrro..",
            "orrrrrrrrrrrdo..",
            ".orrrrrrrrrdo...",
            "..orrrrrrrdo....",
            "...orrrrrdo.....",
            "....orrrdo......",
            ".....ordo.......",
            "......oo........",
            "................",
            "................",
            "................"]
    m = {".": 0, "o": 1, "r": 13, "w": 12, "d": 3}
    a = np.array([[m[c] for c in r] for r in rows], np.uint8)
    return np.roll(np.roll(a, 1, 1), 1, 0)


def oneup():
    a = np.zeros((16, 16), np.uint8)
    for y in range(3, 14):
        for x in range(0, 16):
            edge = (y in (3, 13)) or (x in (0, 15))
            corner = (y in (3, 13)) and (x in (0, 15))
            if corner:
                continue
            a[y, x] = 1 if edge else 7
    a[4, 1:15] = 8; a[12, 1:15] = 8
    _put(a, GLYPH["1"], 2, 5, 12)
    _put(a, GLYPH["U"], 6, 7, 14)
    _put(a, GLYPH["p"], 10, 7, 14)
    return a


if __name__ == "__main__":
    from PIL import Image
    import mock
    pal = np.array([(70, 60, 110)] + [tuple(c) for c in mock.FG], np.uint8)
    ims = [mock.GEM[0], heart(), oneup(), plasma(), laser(), wave(), satellite()]
    W = np.zeros((16, 18 * len(ims)), np.uint8)
    for i, im in enumerate(ims):
        W[:, i * 18 + 1:i * 18 + 17] = im
    Image.fromarray(pal[W]).resize((W.shape[1] * 8, 128), Image.NEAREST).save("/tmp/items.png")
