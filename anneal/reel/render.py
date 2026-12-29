import sys, time, json, os
from playwright.sync_api import sync_playwright
# segments: (name, src_start, dur, warm) warm = 'fb' (1 s of frames) or ('rd', from_t)
SEG = json.load(open('/home/claude/reel/segments.json'))
which = sys.argv[1].split(',')
FPS = 30
os.makedirs('/home/claude/reel/frames', exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    pg = b.new_page(viewport={'width': 720, 'height': 1280}, device_scale_factor=1.5)
    logs = []; pg.on('pageerror', lambda e: logs.append(str(e)))
    pg.goto('http://localhost:8767/index.html'); time.sleep(3)
    pg.wait_for_function('window.__frame && document.fonts.status=="loaded"')
    for s in SEG:
        if s['name'] not in which: continue
        t0 = time.time()
        if s.get('rd_from') is not None:
            pg.evaluate('window.__rdBoost=8')
            t = s['rd_from']
            while t < s['src'] - 1.0:
                pg.evaluate(f'window.__frame({t})'); t += 0.25
            pg.evaluate('window.__rdBoost=1')
        for k in range(30):   # 1 s of real-rate frames so the feedback has a past
            pg.evaluate(f'window.__frame({s["src"] - 1.0 + k / FPS})')
        n = int(round(s['dur'] * FPS))
        for k in range(n):
            pg.evaluate(f'window.__frame({s["src"] + k / FPS})')
            pg.screenshot(path=f'/home/claude/reel/frames/{s["name"]}_{k:04d}.jpg', type='jpeg', quality=92)
        print(s['name'], n, 'frames', round(time.time() - t0, 1), 's', flush=True)
    print(logs[:5]); b.close()
