"""The YouTube thumbnail: a clean frame (no HUD, captions or score ribbon) with the title on top.

    python3 thumb.py 331        # writes out/thumbs/thumb_331.0.png at 1280x720
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vrender as V
from PIL import Image

V.overlays = lambda fr, S: None
V.RIBBON = lambda b: 0.0
R = V.Renderer()
out = os.path.join(V.HERE, 'out', 'thumbs')
os.makedirs(out, exist_ok=True)
for t in map(float, sys.argv[1:]):
    fr = R.frame(int(t * V.FPS))
    V.blit(fr, 'Overflow', V.SERIF_I, 300, V.W / 2, V.H / 2 - 10, 1.0, shadow=.85)
    V.blit(fr, 'a love song made entirely of math', V.SANS_M, 46, V.W / 2, V.H / 2 + 175, .92, shadow=.9)
    V.blit(fr, 'I+AI  ×  Claude', V.SANS_M, 36, V.W / 2, V.H / 2 - 205, .85, shadow=.8, track=2)
    Image.fromarray(fr).resize((1280, 720), Image.LANCZOS).save(os.path.join(out, f'thumb_{t:05.1f}.png'))
    print('ok', t, flush=True)
