# compare short-term loudness spread per track before (stage A) and after the limiter (master)
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from master import ms_blocks, chunks, short_term, integrated
info = json.load(open('out/set_events.json')); bars = np.array(info['bars'])
res = {}
for nm in ('stageA', 'master'):
    ms = np.load('out/master_ms.npy') if nm == 'master' else ms_blocks(chunks(np.load(f'out/{nm}.npy', mmap_mode='r')))
    res[nm] = ms
for t in info['tracks']:
    row = []
    for nm in ('stageA', 'master'):
        st = [short_term(res[nm], t0, t0 + 16 * 1.7) for t0 in np.arange(t['start'], t['end'] - 20, 10)]
        st = np.array([v for v in st if v > -60]); row.append((st.max(), np.median(st), np.percentile(st, 10)))
    a, m = row
    print(f"T{t['id']:02d} {t['name']:18s} A: top {a[0]:6.1f} p10 {a[2]:6.1f} spread {a[0]-a[2]:4.1f} | M: top {m[0]:6.1f} p10 {m[2]:6.1f} spread {m[0]-m[2]:4.1f} | limiter on top {a[0]-m[0]+(integrated(res['master'])-integrated(res['stageA'])):4.1f}")
