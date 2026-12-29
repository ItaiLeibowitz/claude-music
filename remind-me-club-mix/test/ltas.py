import sys, numpy as np, soundfile as sf
fn, bpm = sys.argv[1], float(sys.argv[2]); x, sr = sf.read(fn); m = x.mean(1); cyc = 16 * 60 / bpm
centers = [40, 63, 100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300, 10000]
def ltas(seg):
    F = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2; f = np.fft.rfftfreq(len(seg), 1 / sr); out = []
    for c in centers: lo, hi = c / 2 ** (1 / 6), c * 2 ** (1 / 6); out.append(10 * np.log10(F[(f >= lo) & (f < hi)].sum() + 1e-9))
    return np.array(out)
print('cycles   ' + ' '.join('%6d' % c for c in centers))
for a, b in [(0, 1), (1, 2), (5, 9), (10, 14), (15, 17), (19, 23), (23, 26)]:
    seg = m[int(a * cyc * sr):int(b * cyc * sr)]; L = ltas(seg); L -= L[1]
    print('%2d-%2d    ' % (a, b) + ' '.join('%6.1f' % v for v in L))
print('ref pop  ' + ' '.join('%6.1f' % v for v in [ -1, 0, -1, -3, -5, -7, -9, -11, -13, -15, -18, -21, -25]))
