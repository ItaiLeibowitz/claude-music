import sys, numpy as np, soundfile as sf, pyloudnorm as pyln
fn, bpm = sys.argv[1], float(sys.argv[2]); x, sr = sf.read(fn); m = x.mean(1); cyc = 16 * 60 / bpm
print('dur %.1fs  peak %.3f  LUFS %.1f' % (len(m) / sr, np.abs(x).max(), pyln.Meter(sr).integrated_loudness(x)))
def band(sig, lo, hi):
    F = np.fft.rfft(sig * np.hanning(len(sig))); f = np.fft.rfftfreq(len(sig), 1 / sr); e = (np.abs(F[(f >= lo) & (f < hi)]) ** 2).sum(); return 10 * np.log10(e / len(sig) + 1e-12)
print(' c   rms   sub<90  low90-250  mid250-2k  pres2-6k  air6k+')
for c in range(int(len(m) / sr / cyc) + 1):
    seg = m[int(c * cyc * sr):int((c + 1) * cyc * sr)]
    if len(seg) < sr: break
    r = 20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-9)
    print('%2d %6.1f  %6.1f %8.1f %9.1f %9.1f %8.1f' % (c, r, band(seg, 20, 90), band(seg, 90, 250), band(seg, 250, 2000), band(seg, 2000, 6000), band(seg, 6000, 12000)))
