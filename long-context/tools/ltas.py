# octave-band balance of a time window vs a reference club-master curve; also per-group shares
import sys, numpy as np, soundfile as sf
SR = 44100
REF = {31: -3, 63: 0, 125: -2.5, 250: -6.5, 500: -9.5, 1000: -11.5, 2000: -13.5, 4000: -15.5, 8000: -18.5, 16000: -26}
def octbands(m):
    F = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2; f = np.fft.rfftfreq(len(m), 1 / SR)
    return {c: 10 * np.log10(F[(f >= c / 1.414) & (f < c * 1.414)].sum() + 1e-20) for c in REF}
def win(path, t0, t1):
    x, _ = sf.read(path, start=int(t0 * SR), stop=int(t1 * SR), always_2d=True); return x.mean(1)
if __name__ == '__main__':
    path, t0, t1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    b = octbands(win(path, t0, t1)); r = b[63]
    print('band   mix   ref   diff')
    for c in REF: print(f'{c:6d} {b[c]-r:6.1f} {REF[c]:5.1f} {b[c]-r-REF[c]:+6.1f}')
    if len(sys.argv) > 4:
        d = sys.argv[4]
        G = {g: octbands(win(f'{d}/{g}.wav', t0, t1)) for g in ('kick', 'low', 'drums', 'music', 'fx')}
        print('share of each band (%):')
        print('band  ' + ' '.join(f'{g:>6s}' for g in G))
        for c in REF:
            tot = sum(10 ** (G[g][c] / 10) for g in G)
            print(f'{c:6d} ' + ' '.join(f'{100 * 10 ** (G[g][c] / 10) / tot:6.0f}' for g in G))
