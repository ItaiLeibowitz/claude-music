import sys, time
from playwright.sync_api import sync_playwright
g, s = sys.argv[1], sys.argv[2]; times = [float(x) for x in sys.argv[3].split(',')]
vw, vh = (int(v) for v in sys.argv[4].split('x')) if len(sys.argv) > 4 else (430, 900); press = sys.argv[5] if len(sys.argv) > 5 else 'undefined'
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': vw, 'height': vh}); logs = []
    pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}')); pg.on('pageerror', lambda e: logs.append(f'PAGEERROR: {e}'))
    pg.goto(f'http://localhost:8770/index.html#{g}-{s}'); time.sleep(2.5)
    pg.screenshot(path=f'/home/claude/remind/club/shots/intro_{g}_{vw}.png')
    upto = sys.argv[6] if len(sys.argv) > 6 else "99"; print(pg.evaluate(f"window.__rm.sim({press}, {upto})"))
    cyc = pg.evaluate("window.__rm.sc().cycle")
    for t in times:
        tt = t * cyc
        for k in range(10): pg.evaluate(f"window.__fixT={tt - 1.2 + k * 0.12}"); time.sleep(0.05)
        time.sleep(0.5); pg.screenshot(path=f'/home/claude/remind/club/shots/{g}_c{t:04.1f}_{vw}.png')
    print('\n'.join(logs[:15])); b.close()
