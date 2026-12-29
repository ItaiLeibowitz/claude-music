# RMS per group in 8-bar blocks over each track's first and last 32 bars (what each track brings to a transition)
import sys, os, json, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setlist import TRACKS, TM
SR = 44100
ids = [int(a) for a in sys.argv[1:]] or [t[0] for t in TRACKS]
for tid, mod, nm, s, L, k in TRACKS:
    if tid not in ids or not os.path.exists(f'stems/{mod}/music.wav'): continue
    t0 = TM.time(s); row = {}
    for g in ('kick', 'low', 'drums', 'music', 'fx'):
        x, _ = sf.read(f'stems/{mod}/{g}.wav', dtype='float32')
        def blk(a, z):
            i, j = int((TM.time(s + a) - t0) * SR), int((TM.time(s + z) - t0) * SR)
            y = x[i:j]; return 20 * np.log10(np.sqrt((y.astype(np.float64) ** 2).mean()) + 1e-9)
        row[g] = [blk(a, a + 8) for a in (0, 8, 16, 24)] + [blk(a, a + 8) for a in (L - 32, L - 24, L - 16, L - 8)]
    print(f'T{tid:02d} {nm} ({k})')
    for g, v in row.items(): print(f'   {g:6s} in: ' + ' '.join(f'{a:6.1f}' for a in v[:4]) + '   out: ' + ' '.join(f'{a:6.1f}' for a in v[4:]))
