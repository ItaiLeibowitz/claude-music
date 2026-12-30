"""
flicker.py: how much of the picture flashes?

Counts the area that swings by 10% or more in brightness, back and forth, more than 3 times in any one second.
The usual photosensitivity guideline (WCAG 2.3.1) allows about 2.8% of a 1024 x 768 screen.

    python3 tools/flicker.py 11-23 100-104 188-192      seconds of the film, after film.py build
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np, cv2
from film import frame, new_bufs


def worst(a, b, w=480, h=272):
    bufs = new_bufs(w, h); L = []
    for t in np.arange(a, b, 1 / 60):
        light = (frame(t, w, h, bufs).astype(np.float32) / 255) ** 2.2 @ np.array([.2126, .7152, .0722], np.float32)
        L.append(cv2.resize(light, (160, 90), interpolation=cv2.INTER_AREA))
    L = np.array(L); ext = L[0].copy(); going = np.zeros(ext.shape, int); swing = np.zeros(L.shape, bool)
    for i in range(1, len(L)):                       # ext: the last extreme each patch turned round at
        dark = np.minimum(L[i], ext) < .8; up = (L[i] - ext >= .1) & dark; dn = (L[i] - ext <= -.1) & dark
        swing[i] = (up & (going != 1)) | (dn & (going != -1)); going[up] = 1; going[dn] = -1
        ext = np.where(up | dn, L[i], np.where(going == 1, np.maximum(ext, L[i]), np.where(going == -1, np.minimum(ext, L[i]), ext)))
    c = np.cumsum(swing, 0); area = [(((c[i] - c[i - 60]) / 2 > 3).mean(), a + i / 60) for i in range(60, len(L), 3)]
    return max(area)


for part in sys.argv[1:]:
    a, b = map(float, part.split('-')); area, at = worst(a, b)
    print(f'{a:5.1f} to {b:5.1f} s: at worst {100 * area:.1f}% of the screen flashes more than 3 times a second (around {at:.1f} s)')
