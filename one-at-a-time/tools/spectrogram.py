"""
spectrogram.py: a picture of the sound, one octave the same height as the next.

    python3 tools/spectrogram.py 16 30                          seconds of the master -> out/spectrogram.png
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np, scipy.signal as ss, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from score import here

a, b = map(float, sys.argv[1:3]); SR = 48000; LO, HI = 30, 16000
x = np.load(here('out/master.npy')).mean(0)[int(a * SR):int(b * SR)]
f, t, Z = ss.stft(x, SR, nperseg=8192, noverlap=8192 - max(256, len(x) // 2400), boundary=None, padded=False)
rows = np.clip(np.searchsorted(f, np.geomspace(LO, HI, 420)), 0, len(f) - 1); S = 20 * np.log10(np.abs(Z) + 1e-9)[rows]; top = np.percentile(S, 99.95)
fig, ax = plt.subplots(figsize=(16, 7)); ax.imshow(S, origin='lower', aspect='auto', extent=[a, b, 0, 1], vmin=top - 75, vmax=top, cmap='magma')
C = 32 * 2 ** np.arange(9); ax.set_yticks(np.log(C / LO) / np.log(HI / LO)); ax.set_yticklabels(C); ax.set_xlabel('seconds'); ax.set_ylabel('Hz (every line is a C)')
plt.tight_layout(); plt.savefig(here('out/spectrogram.png'), dpi=80)
