# real-time playback in headless chromium: click begin, let it run, optionally press the drop
import sys, time
from playwright.sync_api import sync_playwright
g, s, secs = sys.argv[1], sys.argv[2], float(sys.argv[3]); press_at = float(sys.argv[4]) if len(sys.argv) > 4 else None
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required']); pg = b.new_page(viewport={'width': 430, 'height': 900}); logs = []
    pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}')); pg.on('pageerror', lambda e: logs.append(f'PAGEERROR: {e}'))
    pg.goto(f'http://localhost:8770/index.html#{g}-{s}'); pg.wait_for_function("document.querySelector('#go').textContent==='begin'")
    t0 = time.time(); pg.click('#go')
    pressed = False
    while time.time() - t0 < secs:
        time.sleep(2); st = pg.evaluate("window.__rm.state()")
        print('%5.1f wall  t=%6.1f  nextC=%2d  %s  bufs=%d live=%d' % (time.time() - t0, st['t'], st['nextC'], st['phase'], len(st['bufs']), st['live']))
        if press_at and not pressed and st['t'] > press_at: pg.evaluate("window.__rm.drop()"); pressed = True; print('   pressed drop'); pg.screenshot(path='/home/claude/remind/club/shots/live_press.png')
    pg.screenshot(path='/home/claude/remind/club/shots/live_end.png'); print('\n'.join(logs[:20])); b.close()
