"""Gemini-Blaetter (Magenta-Hintergrund) in Einzelbilder zerlegen."""
import numpy as np
from PIL import Image
from scipy import ndimage

def load(n):
    return np.asarray(Image.open(f"/home/claude/lh/gfxsrc/input_file_{n}.png").convert("RGB")).astype(int)

def fgmask(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mag = (r > 150) & (b > 150) & (g < 110) & (abs(r - b) < 90)
    # Rasterlinien (dunkles Lila auf Magenta) ebenfalls Hintergrund
    grid = (r > g + 30) & (b > g + 30) & (r < 160) & (g < 60) & (abs(r - b) < 60)
    m = ~(mag | grid)
    m = ndimage.binary_opening(m, np.ones((3, 3)))
    return m

def parts(a, minarea=400, gap=6):
    m = fgmask(a)
    big = ndimage.binary_dilation(m, np.ones((gap, gap)))
    lab, n = ndimage.label(big)
    out = []
    for sl in ndimage.find_objects(lab):
        if sl is None: continue
        sub = m[sl] & (lab[sl] > 0)
        if sub.sum() < minarea: continue
        out.append((sl[1].start, sl[0].start, sl[1].stop, sl[0].stop))
    out.sort(key=lambda b: (round(b[1] / 150), b[0]))
    return m, out
