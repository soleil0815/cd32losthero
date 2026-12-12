"""0.164: Titelbild ohne Menue-Tafel und ohne dunkle Ecke (fuer das Soundtrack-Cover). Ausgabe: PNG 320 x 236."""
import sys, inspect, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import numpy as np
import title2
src = inspect.getsource(title2.title)
src = src.replace("    img *= (1 - 0.80 * dark)[..., None]\n", "")
src = src.replace("    img = paste_rgba(img, gem_panel(178, 78), 0, 147)\n", "")
src = src.replace("    logo = gem_logo(312)\n    img = paste_rgba(img, logo, (W - logo.shape[1]) // 2, 2)\n", "")
ns = dict(vars(title2))
exec(src.replace("def title():", "def title_clean():"), ns)
img = ns["title_clean"]()
from PIL import Image
a = np.asarray(img)
if a.dtype != np.uint8:
    a = (np.clip(a, 0, 1) * 255).astype(np.uint8)
Image.fromarray(a[..., :3]).save(sys.argv[1])
