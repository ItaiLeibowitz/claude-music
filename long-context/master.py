# Master the 90-minute premaster in streamed chunks.
#   pass A (stateful stream): 25 Hz high-pass, mono below 120 Hz, corrective EQ toward a club reference (capped), gentle glue
#   pass B (chunks with 1 s of context): drive, soft saturation, 2x-oversampled lookahead limiter, -1 dBTP
#   then: integrated loudness (BS.1770, own streamed meter), per-track and per-section loudness, true peak
# usage: python master.py analyse | python master.py run [target_lufs]
import sys, os, json, time, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfilt_zi, resample_poly
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from pedalboard import Pedalboard, Compressor, PeakFilter, LowShelfFilter, HighShelfFilter
os.chdir(os.path.dirname(os.path.abspath(__file__)))
SR = 44100; CH = 30 * SR
REF = {31: -3, 63: 0, 125: -2.5, 250: -6.5, 500: -9.5, 1000: -11.5, 2000: -13.5, 4000: -15.5, 8000: -18.5, 16000: -26}
def db(v): return 10 ** (v / 20)

# ---------------------------------------------------------------- K-weighted loudness (BS.1770-4), streamed
def kfilt():
    # pre-filter (high shelf) and RLB high-pass coefficients for 44.1 kHz, as in pyloudnorm
    import pyloudnorm as pyln
    m = pyln.Meter(SR); f = m._filters
    return [np.concatenate([f['high_shelf'].b, f['high_shelf'].a]), np.concatenate([f['high_pass'].b, f['high_pass'].a])]
def ms_blocks(x_iter):
    """mean square per 100 ms hop of the K-weighted signal (sum over channels)"""
    sos = np.array(kfilt()); zi = None; out = []; carry = np.zeros((0, 2))
    for x in x_iter:
        x = x.astype(np.float64)
        if zi is None: zi = np.zeros((sos.shape[0], 2, 2))
        y = np.empty_like(x)
        for c in range(2):
            y[:, c], zi[:, :, c] = sosfilt(sos, x[:, c], zi=zi[:, :, c])
        y = np.concatenate([carry, y]); hop = SR // 10; n = len(y) // hop
        out.append((y[:n * hop] ** 2).reshape(n, hop, 2).mean(1).sum(1)); carry = y[n * hop:]
    return np.concatenate(out)
def integrated(ms):
    blk = np.convolve(ms, np.ones(4) / 4, 'valid')            # 400 ms blocks, 75 % overlap
    L = -0.691 + 10 * np.log10(blk + 1e-12)
    g = blk[L > -70]; Lr = -0.691 + 10 * np.log10(g.mean()) - 10
    g2 = blk[(L > -70) & (L > Lr)]
    return -0.691 + 10 * np.log10(g2.mean())
def short_term(ms, t0, t1):
    a, b = int(t0 * 10), int(t1 * 10); return integrated(ms[a:b]) if b - a > 8 else -99

def chunks(arr, size=CH):
    for i in range(0, len(arr), size): yield np.asarray(arr[i:i + size])

# ---------------------------------------------------------------- spectrum (octave bands) of the loud parts
def ltas(arr, info, step=4):
    from scipy.signal import welch
    acc = None; cnt = 0
    for k in range(0, len(arr), CH * step):
        x = np.asarray(arr[k:k + CH]).mean(1)
        if np.sqrt((x ** 2).mean()) < 0.05: continue           # skip breakdowns
        f, p = welch(x, SR, nperseg=8192); acc = p if acc is None else acc + p; cnt += 1
    p = acc / cnt; out = {}
    for c in REF:
        m = (f >= c / 1.414) & (f < c * 1.414); out[c] = 10 * np.log10(p[m].sum() + 1e-20)
    k0 = out[63]; return {c: out[c] - k0 for c in out}

def correction(bands, cap=3.5, amount=0.7):
    d = {c: REF[c] - bands[c] for c in REF}
    mid = np.mean([d[c] for c in (125, 250, 500, 1000, 2000, 4000)])   # only tilt/shape, not overall level
    return {c: float(np.clip((d[c] - mid) * amount, -cap, cap)) for c in REF if 40 < c < 16000}

# ---------------------------------------------------------------- limiter
def limiter(x, ceiling_db=-1.2, look_ms=4.0, hold_ms=60.0, sr=SR):
    c = db(ceiling_db); a = np.abs(x).max(1)
    r = np.maximum(0.0, 20 * np.log10(np.maximum(a, 1e-9) / c))
    W = int(look_ms * sr / 1000); H = int(hold_ms * sr / 1000)
    r1 = maximum_filter1d(r, size=4 * W + 1 + H, origin=(H // 2) - 1)
    r2 = uniform_filter1d(uniform_filter1d(r1, size=2 * W + 1), size=W + 1)
    return x * (10 ** (-np.maximum(r2, r) / 20))[:, None]
def sat(x, d=1.12): return np.tanh(d * x) / np.tanh(d)

def pass_a(src, dst, eq):
    hp = butter(4, 25 / (SR / 2), 'high', output='sos'); side_hp = butter(4, 120 / (SR / 2), 'high', output='sos')
    zh = np.zeros((hp.shape[0], 2, 2)); zs = np.zeros((side_hp.shape[0], 2))
    fl = [PeakFilter(c, g, 0.9) for c, g in eq.items() if c not in (63, 8000) and abs(g) > 0.2]
    if 63 in eq: fl.append(LowShelfFilter(90, eq[63], 0.7))
    if 8000 in eq: fl.append(HighShelfFilter(7000, eq[8000], 0.7))
    board = Pedalboard(fl + [Compressor(-13.0, 1.6, 30, 250)])
    i = 0
    for x in chunks(src):
        x = x.astype(np.float64); y = np.empty_like(x)
        for c in range(2): y[:, c], zh[:, :, c] = sosfilt(hp, x[:, c], zi=zh[:, :, c])
        m, s = (y[:, 0] + y[:, 1]) / 2, (y[:, 0] - y[:, 1]) / 2
        s, zs = sosfilt(side_hp, s, zi=zs)
        y = np.stack([m + s, m - s], 1).astype(np.float32)
        y = board(y.T, SR, reset=False).T
        dst[i:i + len(y)] = y; i += len(y)

def pass_b(src, dst, gain_db, pad=SR):
    n = len(src); tp = 0.0
    for i in range(0, n, CH):
        a, b = max(0, i - pad), min(n, i + CH + pad)
        x = np.asarray(src[a:b]).astype(np.float64) * db(gain_db)
        x = sat(x)
        u = resample_poly(x, 2, 1, axis=0); u = limiter(u, sr=2 * SR); y = resample_poly(u, 1, 2, axis=0)
        y = y[i - a: i - a + min(CH, n - i)]
        tp = max(tp, np.abs(resample_poly(y, 4, 1, axis=0)).max())
        dst[i:i + len(y)] = y.astype(np.float32)
    return 20 * np.log10(tp)

if __name__ == '__main__':
    pm = np.load('out/premaster.npy', mmap_mode='r')
    info = json.load(open('out/set_events.json'))
    if sys.argv[1] == 'analyse':
        b = ltas(pm, info); print('bands rel 63 Hz:', {c: round(v, 1) for c, v in b.items()})
        print('reference      :', REF); print('correction     :', {c: round(v, 1) for c, v in correction(b).items()})
        ms = ms_blocks(chunks(pm)); print('premaster integrated', round(integrated(ms), 2), 'peak', 20 * np.log10(np.abs(pm).max()))
        sys.exit()
    target = float(sys.argv[2]) if len(sys.argv) > 2 else -9.5
    t_ = time.time()
    b = ltas(pm, info); eq = correction(b); print('eq', {c: round(v, 1) for c, v in eq.items()}, flush=True)
    A = np.lib.format.open_memmap('out/stageA.npy', mode='w+', dtype=np.float32, shape=pm.shape)
    pass_a(pm, A, eq); A.flush(); print('pass A', f'{time.time()-t_:.0f}s', flush=True)
    msA = ms_blocks(chunks(A)); LA = integrated(msA); print('stage A integrated', round(LA, 2), flush=True)
    out = np.lib.format.open_memmap('out/master.npy', mode='w+', dtype=np.float32, shape=pm.shape)
    g = target - LA + 1.5                               # first guess: the limiter takes ~1.5 dB
    for it in range(3):
        tp = pass_b(A, out, g); ms = ms_blocks(chunks(out)); L = integrated(ms)
        print(f'iter {it}: drive {g:+.2f} dB -> {L:.2f} LUFS, true peak {tp:.2f} dBTP ({time.time()-t_:.0f}s)', flush=True)
        if abs(L - target) < 0.15: break
        g += (target - L) * 1.15
    out.flush()
    np.save('out/master_ms.npy', ms)
    # report per track (loudest 16 bars and quietest 16 bars) and the whole night
    bars = np.array(info['bars'])
    for t in info['tracks']:
        st = [short_term(ms, t0, t0 + 16 * (bars[1] - bars[0])) for t0 in np.arange(t['start'], t['end'] - 20, 10)]
        st = [v for v in st if v > -60]
        print(f"T{t['id']:02d} {t['name']:18s} loudest {max(st):6.1f}  median {np.median(st):6.1f}  quietest {min(st):6.1f}")
    json.dump(dict(eq=eq, drive=g, lufs=L, true_peak=tp), open('out/master.json', 'w'))
