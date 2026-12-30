# render one track: python render_track.py 1 [--preview]
import sys, os, time, importlib, json, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__))); os.makedirs('out', exist_ok=True)
from core import Track, SR
from setlist import TRACKS, TM
from mix import mixdown
tid = int(sys.argv[1])
_, mod, name, start, bars, key = [t for t in TRACKS if t[0] == tid][0]
t_ = time.time()
M = importlib.import_module('tracks.' + mod)
tr = Track(TM, tid, name, start, bars, key, tail=getattr(M, 'TAIL', 6.0), seed=tid)
M.build(tr)
G = mixdown(tr, M.MIX)
d = f'stems/{mod}'; os.makedirs(d, exist_ok=True)
for g, x in G.items(): sf.write(f'{d}/{g}.wav', x.T, SR, subtype='FLOAT')
tr.save_events(f'{d}/events.json')
pre = sum(G.values()).astype(np.float64)
pk = np.abs(pre).max(); pre = pre / pk * 0.89
sf.write(f'out/{mod}_preview.wav', pre.T.astype(np.float32), SR, subtype='PCM_16')
lv = {g: round(20 * np.log10(np.sqrt((x.astype(float) ** 2).mean()) + 1e-12), 1) for g, x in G.items()}
print(f'{mod} {name}: {tr.n/SR/60:.2f} min, peak {20*np.log10(pk):.1f} dB, groups {lv}, {len(tr.events)} events, {time.time()-t_:.0f}s')
