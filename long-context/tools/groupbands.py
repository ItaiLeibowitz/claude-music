# octave-band power per group, summed over all tracks (loud windows only), relative to the total's 63 Hz band
import sys, os, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scipy.signal import welch
from setlist import TRACKS
SR = 44100; G = ('kick', 'low', 'drums', 'music', 'fx'); C = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
P = {g: 0 for g in G}
for tid, mod, *_ in TRACKS:
    X = {g: sf.read(f'stems/{mod}/{g}.wav', dtype='float32')[0].mean(1) for g in G}
    tot = sum(X.values()); W = 20 * SR
    for i in range(0, len(tot) - W, W * 2):
        if np.sqrt((tot[i:i + W] ** 2).mean()) < 0.1: continue
        for g in G:
            f, p = welch(X[g][i:i + W], SR, nperseg=8192); P[g] = P[g] + p
def bands(p): return np.array([p[(f >= c / 1.414) & (f < c * 1.414)].sum() for c in C])
B = {g: bands(P[g]) for g in G}; T = sum(B.values()); k0 = T[1]
print('band   ' + ' '.join(f'{c:>7d}' for c in C))
print('total  ' + ' '.join(f'{10*np.log10(v/k0):7.1f}' for v in T))
for g in G: print(f'{g:6s} ' + ' '.join(f'{100*v/t:6.0f}%' for v, t in zip(B[g], T)))
