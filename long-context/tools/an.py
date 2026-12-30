# analysis helpers: loudness, bands, spectrogram picture
import sys, numpy as np, soundfile as sf, pyloudnorm as pyln
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.signal import stft
SR = 44100
def bands(x):
    m = x.mean(0) if x.ndim == 2 else x
    F = np.abs(np.fft.rfft(m[:min(len(m), SR * 60)])) ** 2; f = np.fft.rfftfreq(min(len(m), SR * 60), 1 / SR)
    edges = [20, 60, 120, 250, 500, 1000, 2000, 4000, 8000, 16000]
    tot = F.sum()
    return {f'{a}-{b}': round(10 * np.log10(F[(f >= a) & (f < b)].sum() / tot + 1e-12), 1) for a, b in zip(edges[:-1], edges[1:])}
def report(path, title=None, png=None, t0=0, t1=None, fmax=12000):
    x, sr = sf.read(path, always_2d=True); x = x.T
    if t1: x = x[:, int(t0 * SR):int(t1 * SR)]
    m = pyln.Meter(SR)
    L = m.integrated_loudness(x.T) if x.shape[1] > SR * 0.5 else float('nan')
    pk = 20 * np.log10(np.abs(x).max() + 1e-12)
    print(f'{path}: {x.shape[1]/SR:.1f}s  LUFS {L:.1f}  peak {pk:.1f} dBFS  bands {bands(x)}')
    if png:
        f, t, Z = stft(x.mean(0), SR, nperseg=4096, noverlap=3072)
        fig, ax = plt.subplots(figsize=(16, 6))
        ax.pcolormesh(t + t0, f, 20 * np.log10(np.abs(Z) + 1e-7), vmin=-110, vmax=-20, shading='auto', cmap='magma')
        ax.set_yscale('symlog', linthresh=200); ax.set_ylim(30, fmax); ax.set_title(title or path)
        fig.tight_layout(); fig.savefig(png, dpi=70); plt.close(fig)
if __name__ == '__main__':
    report(sys.argv[1], png=sys.argv[2] if len(sys.argv) > 2 else None,
           t0=float(sys.argv[3]) if len(sys.argv) > 3 else 0, t1=float(sys.argv[4]) if len(sys.argv) > 4 else None)
