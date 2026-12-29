# Render every frame of Anneal at 3840x2160, 30 fps, from the piece itself. Resumable: picks up after the last saved frame.
import time, os, glob
from playwright.sync_api import sync_playwright
FPS, DUR = 30, 374.576; N = int(DUR * FPS) + 1; OUT = '/home/claude/yt/frames'
os.makedirs(OUT, exist_ok=True)
have = sorted(glob.glob(f'{OUT}/f*.jpg')); start = 0
if have: start = max(0, int(os.path.basename(have[-1])[1:6]) - 1)   # redo the last one in case it was half-written
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    pg = b.new_page(viewport={'width': 1920, 'height': 1080}, device_scale_factor=2)
    pg.goto('http://localhost:8768/index.html'); pg.evaluate('window.__dpr=2'); time.sleep(3)
    pg.wait_for_function('window.__frame && document.fonts.status=="loaded"')
    T = start / FPS
    if 252 < T < 365:   # grow the crystals to where they would be
        pg.evaluate('window.__rdBoost=8'); t = 246
        while t < T - 1: pg.evaluate(f'window.__frame({t})'); t += .25
        pg.evaluate('window.__rdBoost=1')
    for k in range(30):   # one second of real-rate frames so the feedback has a past
        if T - 1 + k / FPS >= 0: pg.evaluate(f'window.__frame({T - 1 + k / FPS})')
    t0 = time.time()
    for i in range(start, N):
        pg.evaluate(f'window.__frame({i / FPS})')
        pg.screenshot(path=f'{OUT}/f{i:05d}.jpg', type='jpeg', quality=93)
        if i % 150 == 0: print(f'{i}/{N}  t={i / FPS:.1f}s  {(time.time() - t0) / max(1, i - start + 1):.2f}s/frame', flush=True)
    print('done', flush=True); b.close()
