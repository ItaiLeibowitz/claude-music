import numpy as np, os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import stft
from score import *

D = os.path.dirname(os.path.abspath(__file__))
x = np.load(os.path.join(D, 'out', 'master.npy')).astype(np.float64)
mono = x.mean(0)
dec = 4
f, t, Z = stft(mono[::dec], fs=SR / dec, nperseg=2048, noverlap=1024)
P = 20 * np.log10(np.abs(Z) + 1e-7)
fig, ax = plt.subplots(3, 1, figsize=(18, 11), gridspec_kw={'height_ratios': [1, 2.2, 1]})
hop = SR // 20
env = np.array([np.abs(mono[i:i + hop]).max() for i in range(0, len(mono), hop)])
tt = np.arange(len(env)) * hop / SR
ax[0].fill_between(tt, -env, env, color='k', lw=0)
ax[1].pcolormesh(t, f, P, vmin=P.max() - 90, vmax=P.max(), shading='auto', cmap='magma')
ax[1].set_yscale('symlog', linthresh=200); ax[1].set_ylim(30, 5500)
# short-term loudness (3 s) approx via RMS of K-weight-ish signal
w = int(3 * SR); step = SR // 2
rms = [20 * np.log10(np.sqrt(np.mean(mono[i:i + w] ** 2)) + 1e-9) for i in range(0, len(mono) - w, step)]
ax[2].plot(np.arange(len(rms)) * 0.5 + 1.5, rms, color='crimson')
ax[2].set_ylim(-40, -3)
for a in ax:
    for b, n in SECTIONS:
        a.axvline(T(b), color='cyan', lw=0.8)
        a.text(T(b) + 1, a.get_ylim()[1] * (0.9 if a is not ax[1] else 0.6), n, color='C0', fontsize=9)
    a.set_xlim(0, DUR)
plt.tight_layout()
plt.savefig(os.path.join(D, 'out', 'analysis.png'), dpi=60)
# band balance in sections
def band(seg, lo, hi):
    F = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
    fr = np.fft.rfftfreq(len(seg), 1 / SR)
    return 10 * np.log10((F[(fr >= lo) & (fr < hi)] ** 2).sum() + 1e-12)
bands = [(30, 60), (60, 120), (120, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 16000)]
for b0, name in [(8, 'intro'), (40, 'groove'), (88, 'drop1'), (116, 'break'), (152, 'drop2')]:
    s0 = int(T(b0) * SR)
    seg = mono[s0: s0 + 2 ** 18]
    vals = [band(seg, lo, hi) for lo, hi in bands]
    ref = max(vals)
    print(f'{name:7s}', ' '.join(f'{v - ref:6.1f}' for v in vals))
print('bands:', bands)
