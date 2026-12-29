# offline browser render of one track: python3 render.py genre seed [secs] [pressAt] [sr]
import sys, time, base64, wave, subprocess, os
from playwright.sync_api import sync_playwright
g, s = sys.argv[1], sys.argv[2]; secs = float(sys.argv[3]) if len(sys.argv) > 3 else 230
press = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != '-' else 'undefined'; sr = int(sys.argv[5]) if len(sys.argv) > 5 else 24000
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); logs = []
    pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}')); pg.on('pageerror', lambda e: logs.append(f'PAGEERROR: {e}'))
    pg.goto(f'http://localhost:8770/index.html#{g}-{s}'); pg.wait_for_function("document.querySelector('#go').textContent==='begin'", timeout=20000)
    label = pg.evaluate("window.__rm.sc().label")
    t0 = time.time(); b64 = pg.evaluate(f"window.__rm.offline({secs}, {press}, {sr})", ); dt = time.time() - t0
    raw = base64.b64decode(b64); fn = f'/home/claude/remind/club/out/{g}-{s}{"-p"+press if press!="undefined" else ""}.wav'
    with wave.open(fn, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(raw)
    print(label, f'rendered in {dt:.1f}s ->', fn); print('\n'.join(logs[:10])); b.close()
