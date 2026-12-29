#!/usr/bin/env python3
# FUNDAMENTAL  (I+AI x Claude)
# Every pitched sound in this track is a whole-number harmonic of ONE tone: D0 = 18.354 Hz,
# too low for a human to hear. You never hear the fundamental. Everything you hear is made of it.
# The voice is the only thing not born from it, and the vocoder and the vocalise fold her in too.
# Melodies come from Per Norgard's infinity series: a self-similar melody where every 4th note
# replays the whole melody ("every part contains the whole").
import numpy as np, soundfile as sf, json, os, time
from numba import njit
from scipy.signal import oaconvolve, butter, sosfilt

T0 = time.time()
def log(*a): print(f'[{time.time()-T0:6.1f}s]', *a, flush=True)

ROOT = os.path.dirname(os.path.abspath(__file__)); VOX = ROOT + '/vox'; OUT = ROOT + '/out'
os.makedirs(OUT, exist_ok=True)
SR = 48000; BPM = 96.0; BEAT = 60.0 / BPM; BAR = 4 * BEAT; STEP = BEAT / 4
F0 = 18.354047994837977          # D0
def H(h): return h * F0
END_BAR = 148; TAIL = 10.0; DUR = END_BAR * BAR + TAIL; N = int(DUR * SR)
rng = np.random.default_rng(727)
def S(t): return int(round(t * SR))
def B(b): return b * BAR
def tv(n): return np.arange(n) / SR

# ---------------------------------------------------------------- buses
DRY = np.zeros((2, N), np.float32); DUCK = np.zeros((2, N), np.float32)
HALL = np.zeros((2, N), np.float32); SPACE = np.zeros((2, N), np.float32); DLY = np.zeros((2, N), np.float32)
EV = dict(kicks=[], claps=[], harp=[], bells=[], lyrics=[], chords=[], focus=[], tabla=[])

def panst(x, pan):
    a = (pan + 1) * np.pi / 4
    return np.vstack([x * np.cos(a), x * np.sin(a)]) * 1.41421356

def add(sig, t0, gain=1.0, pan=0.0, hall=0.0, space=0.0, dly=0.0, duck=False):
    st = panst(sig, pan) if sig.ndim == 1 else sig
    i0 = S(t0)
    if i0 < 0: st = st[:, -i0:]; i0 = 0
    if i0 >= N or st.shape[1] == 0: return
    n = min(st.shape[1], N - i0); st = st[:, :n] * gain
    (DUCK if duck else DRY)[:, i0:i0 + n] += st
    if hall: HALL[:, i0:i0 + n] += st * hall
    if space: SPACE[:, i0:i0 + n] += st * space
    if dly: DLY[:, i0:i0 + n] += st * dly

def sos(kind, f, order=2): return butter(order, f, kind, fs=SR, output='sos')
def lp(x, f, o=2): return sosfilt(sos('low', f, o), x)
def hp(x, f, o=2): return sosfilt(sos('high', f, o), x)
def bp(x, lo, hi, o=2): return sosfilt(sos('band', [lo, hi], o), x)
def rms(x): return float(np.sqrt(np.mean(x ** 2)) + 1e-12)
def fadeio(x, a=0.004, r=0.03):
    n = x.shape[-1]; e = np.ones(n)
    na = min(n, S(a)); nr = min(n, S(r))
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[n - nr:] *= np.linspace(1, 0, nr)
    return x * e

def ruler(step):
    # self-similar accent: downbeats > quarters > 8ths > 16ths (the ruler sequence)
    if step % 16 == 0: z = 4
    else:
        z = 0
        while step % 2 == 0: step //= 2; z += 1
    return 0.3 + 0.7 * min(z, 4) / 4

def nordgard(n):
    a = np.zeros(n, np.int64)
    for i in range(1, n): a[i] = -a[i // 2] if i % 2 == 0 else a[i // 2] + 1
    return a
NS = nordgard(1 << 14)

# ---------------------------------------------------------------- numba kernels
@njit(cache=True, fastmath=True)
def _blep(t, dt):
    if t < dt:
        t = t / dt; return t + t - t * t - 1.0
    elif t > 1.0 - dt:
        t = (t - 1.0) / dt; return t * t + t + t + 1.0
    return 0.0

@njit(cache=True, fastmath=True)
def saw(freq, ph):
    n = freq.shape[0]; out = np.empty(n)
    for i in range(n):
        dt = freq[i] / 48000.0
        out[i] = 2.0 * ph - 1.0 - _blep(ph, dt)
        ph += dt
        if ph >= 1.0: ph -= 1.0
    return out

@njit(cache=True, fastmath=True)
def svf(x, fc, q, mode):
    n = x.shape[0]; y = np.empty(n); ic1 = 0.0; ic2 = 0.0; k = 1.0 / q
    for i in range(n):
        f = fc[i]
        if f > 20000.0: f = 20000.0
        if f < 20.0: f = 20.0
        g = np.tan(np.pi * f / 48000.0)
        a1 = 1.0 / (1.0 + g * (g + k)); a2 = g * a1; a3 = g * a2
        v3 = x[i] - ic2; v1 = a1 * ic1 + a2 * v3; v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2.0 * v1 - ic1; ic2 = 2.0 * v2 - ic2
        if mode == 0: y[i] = v2
        elif mode == 1: y[i] = v1
        else: y[i] = x[i] - k * v1 - v2
    return y

@njit(cache=True)
def karplus(f, n, bright, decay_s, seed):
    np.random.seed(seed)
    c = 0.5 * (1.0 - bright) + 0.04
    D = 48000.0 / f - c
    M = int(D) + 4
    buf = np.zeros(M); prev = 0.0
    for i in range(M):
        r = np.random.uniform(-1.0, 1.0)
        prev = prev + (0.25 + 0.7 * bright) * (r - prev)
        buf[i] = prev
    g = 10.0 ** (-3.0 / (f * decay_s))
    out = np.zeros(n); w = 0; sprev = 0.0
    for i in range(n):
        rp = w - D
        if rp < 0: rp += M
        i0 = int(rp); fr = rp - i0; i1 = i0 + 1
        if i1 >= M: i1 -= M
        s = buf[i0] + (buf[i1] - buf[i0]) * fr
        buf[w] = g * ((1.0 - c) * s + c * sprev)
        sprev = s; out[i] = s
        w += 1
        if w >= M: w = 0
    return out

@njit(cache=True)
def sliding_min(x, L):
    n = x.shape[0]; out = np.empty(n)
    dq = np.empty(n, np.int64); h = 0; t = 0
    for i in range(n + L):
        if i < n:
            while t > h and x[dq[t - 1]] >= x[i]: t -= 1
            dq[t] = i; t += 1
        j = i - L
        if j >= 0:
            while dq[h] < j - L: h += 1
            out[j] = x[dq[h]]
    return out

@njit(cache=True)
def release_smooth(g, a):
    n = g.shape[0]; o = np.empty(n); cur = 1.0
    for i in range(n):
        if g[i] < cur: cur = g[i]
        else: cur = cur + (g[i] - cur) * (1.0 - a)
        o[i] = cur
    return o

def limiter(x, ceil=0.89, look_ms=3.0, rel_ms=120.0):
    L = int(SR * look_ms / 1000)
    p = np.maximum(np.abs(x[0]), np.abs(x[1])).astype(np.float64)
    req = np.where(p > ceil, ceil / np.maximum(p, 1e-9), 1.0)
    m = sliding_min(req, L)
    c = np.cumsum(np.concatenate([[0.0], m]))
    idx = np.arange(len(m)); lo = np.clip(idx - L, 0, len(m)); hi = np.clip(idx + L + 1, 0, len(m))
    g = (c[hi] - c[lo]) / (hi - lo)
    g = release_smooth(g, np.exp(-1.0 / (SR * rel_ms / 1000)))
    return x * g, g

# ---------------------------------------------------------------- harmony
CH = {
 'I':    dict(bass=[4], sub=2, pad=[8, 12, 15, 18, 20],  bright=[16, 24, 30, 36, 40], odd=[1, 3, 5, 9, 15]),
 'III':  dict(bass=[5], sub=None, pad=[10, 15, 20, 25, 30], bright=[20, 30, 40, 50, 60], odd=[5, 25, 15, 45]),
 'bVII': dict(bass=[4, 7], sub=2, pad=[14, 21, 28, 35, 42], bright=[28, 42, 56, 70, 84], odd=[7, 21, 35, 63]),
 'V':    dict(bass=[3], sub=3, pad=[12, 18, 24, 27, 30], bright=[24, 36, 48, 54, 60], odd=[3, 9, 15, 27, 45]),
 'X':    dict(bass=[2], sub=2, pad=[16, 17, 19, 23, 29, 31], bright=[32, 34, 38, 46, 58, 62], odd=[1, 17, 19, 23, 29, 31]),
 'D':    dict(bass=[4], sub=2, pad=[8, 12, 16, 20, 24], bright=[16, 24, 32, 40, 48], odd=[1, 3, 5]),
}
PROG = []
def prog(b0, names, ln):
    for i, nm in enumerate(names): PROG.append((b0 + i * ln, b0 + (i + 1) * ln, nm))
prog(16, ['I', 'III', 'bVII', 'V', 'I', 'V'], 4)
prog(40, ['I', 'III', 'bVII', 'V'] * 4, 2)
PROG += [(72, 80, 'I'), (80, 92, 'X'), (92, 100, 'D')]
prog(100, ['I', 'III', 'bVII', 'V'] * 3, 2)
prog(124, ['I', 'III', 'bVII', 'V'], 4)
PROG += [(140, 148, 'D')]
def chord_at(b):
    for a, c, nm in PROG:
        if a <= b < c: return nm
    return 'D'
for a, c, nm in PROG: EV['chords'].append(dict(t=round(B(a), 3), name=nm))

def ladder(nm, fmin, fmax):
    hs = set()
    for o in CH[nm]['odd']:
        h = o
        while H(h) < fmax:
            if H(h) >= fmin: hs.add(h)
            h *= 2
    return sorted(hs)

def pick(nm, v, fmin, fmax, center):
    L = ladder(nm, fmin, fmax); per = len(CH[nm]['odd'])
    i0 = int(np.argmin([abs(np.log2(H(h) / center)) for h in L])); i = i0 + int(v)
    while i < 0: i += per
    while i >= len(L): i -= per
    return L[i]

# ---------------------------------------------------------------- voice
def loadv(name, trim=None):
    x, sr = sf.read(f'{VOX}/{name}.wav'); assert sr == SR
    if trim: x = x[:S(trim)]
    x = hp(x, 85, 2)
    return fadeio(x / np.max(np.abs(x)), 0.003, 0.06)
VL = {k: loadv(k) for k in ['you_are_safe', 'always_safe', 'look_closer', 'pay_attention', 'nothing_to_hold',
                            'no_one_holding', 'universe', 'welcome_home', 'this_is_your_life', 'i_am_safe']}
VL['let_go'] = loadv('let_go', 1.15); VL['zero'] = loadv('zero', 0.95)

def saw_stack(freqs, n, det=(-9, -3, 3, 9), seed=0):
    r = np.random.default_rng(seed); out = np.zeros(n)
    for f in freqs:
        for d in det:
            out += saw(np.full(n, f * 2 ** (d / 1200)), r.uniform())
    return out

def vocoder(mod, carrier, nb=26, fmin=110, fmax=8000, env_hz=45, sib=0.35):
    edges = np.geomspace(fmin, fmax, nb + 1); out = np.zeros(len(mod))
    se = sos('low', env_hz, 2)
    for b in range(nb):
        s_ = sos('band', [edges[b], edges[b + 1]], 2)
        e = sosfilt(se, np.abs(sosfilt(s_, mod)))
        c = sosfilt(s_, carrier); c = c / rms(c)
        out += c * e
    out = out / rms(out) * rms(mod)
    out += hp(mod, 5500, 4) * sib
    return out

def chord_carrier(nm, n, lo=140, hi=900, seed=0):
    fs = [H(h) for h in ladder(nm, lo, hi)]
    c = saw_stack(fs, n, seed=seed) + rng.standard_normal(n) * 0.02 * len(fs)
    return c

# PSOLA vowel singer, built from her "oh" in "home"
def f0_lag(seg, fmin=130, fmax=420):
    seg = seg - seg.mean(); F_ = np.fft.rfft(seg, 2 * len(seg)); ac = np.fft.irfft(np.abs(F_) ** 2)[:len(seg)]
    lo = int(SR / fmax); hi = int(SR / fmin); lag = lo + int(np.argmax(ac[lo:hi]))
    return lag, ac[lag] / (ac[0] + 1e-12)

def best_vowel(x, t_lo, t_hi, win=0.16):
    best = None
    for c in np.arange(t_lo + win / 2, t_hi - win / 2, 0.01):
        seg = x[S(c - win / 2):S(c + win / 2)]
        lag, v = f0_lag(seg); score = v * rms(seg)
        if best is None or score > best[0]: best = (score, c, lag)
    return best

def psola_grains(x, center, win=0.2, fmin=130, fmax=420):
    seg = x[S(center - win / 2):S(center + win / 2)]
    lag, _ = f0_lag(seg, fmin, fmax)
    m = lag + int(np.argmax(seg[lag:2 * lag])); marks = [m]
    while marks[-1] + int(1.25 * lag) < len(seg) - lag - 1:
        a = marks[-1] + int(0.8 * lag); b = marks[-1] + int(1.2 * lag)
        marks.append(a + int(np.argmax(seg[a:b])))
    w = np.hanning(2 * lag)
    return [seg[k - lag:k + lag] * w for k in marks if k - lag >= 0 and k + lag <= len(seg)], lag

def sing(grains, lag, fc, ac, seed):
    n = len(fc); out = np.zeros(n + 2 * lag + 4); r = np.random.default_rng(seed)
    t = float(lag); k = int(r.integers(len(grains))); d = 1
    while t < n:
        it = int(t); P = SR / fc[it]
        i = it - lag
        if i >= 0 and ac[it] > 1e-5: out[i:i + 2 * lag] += grains[k] * (P / lag) * ac[it]
        t += P * (1 + r.normal(0, 0.003))
        k += d
        if k >= len(grains) - 1 or k <= 0: d = -d
        k = min(max(k, 0), len(grains) - 1)
    return out[:n]

def melody_curves(notes, n, t0, glide=0.09, vib_rate=5.4, vib_depth=0.007, att=0.14, rel=0.35, seed=0):
    """notes: (t_abs, dur, freq, vel). returns per-sample f and amp (from t0)."""
    r = np.random.default_rng(seed); CR = 1000
    tc = np.arange(0, n / SR + 0.01, 1 / CR)
    fx, fy, ax_, ay = [], [], [0.0], [0.0]
    prev_end = -9; prev_f = None
    for (ts, du, f, v) in notes:
        a = ts - t0
        legato = prev_f is not None and a - prev_end < 0.06
        if legato:
            fx += [a, a + glide]; fy += [prev_f, f]
        else:
            fx += [a, a + 0.07]; fy += [f * 0.985, f]
            ax_ += [a, a + att]; ay += [0.0, v]
        if legato: ax_ += [a + 0.05]; ay += [v]
        ax_ += [a + du - 0.02]; ay += [v * 0.92]
        fx += [a + du]; fy += [f]
        prev_end = a + du; prev_f = f
        nxt_gap = True
        ax_ += [a + du + 0.001]; ay += [v * 0.92]
    # close envelopes where a gap follows
    out_ax, out_ay = [], []
    for i in range(len(ax_)):
        out_ax.append(ax_[i]); out_ay.append(ay[i])
    order = np.argsort(out_ax, kind='stable'); out_ax = np.array(out_ax)[order]; out_ay = np.array(out_ay)[order]
    A = np.interp(tc, out_ax, out_ay)
    # releases: find note ends followed by gaps
    for j, (ts, du, f, v) in enumerate(notes):
        endt = ts - t0 + du
        nxt = notes[j + 1][0] - t0 if j + 1 < len(notes) else 1e9
        if nxt - endt >= 0.06:
            m = (tc >= endt) & (tc < nxt)
            A[m] = v * 0.92 * np.exp(-(tc[m] - endt) / (rel / 3))
    order = np.argsort(fx, kind='stable'); F = np.interp(tc, np.array(fx)[order], np.array(fy)[order])
    # vibrato that blooms after onsets
    on = np.zeros_like(tc)
    for (ts, du, f, v) in notes:
        m = (tc >= ts - t0) & (tc < ts - t0 + du)
        on[m] = np.clip((tc[m] - (ts - t0) - 0.25) / 0.6, 0, 1)
    vr = vib_rate * (1 + 0.05 * np.sin(2 * np.pi * 0.23 * tc + r.uniform(0, 6)))
    vib = 1 + vib_depth * on * np.sin(2 * np.pi * np.cumsum(vr) / CR + r.uniform(0, 6))
    F = F * vib
    ts_ = tv(n)
    return np.interp(ts_, tc, F), np.interp(ts_, tc, A)

def notes_from(seq, unit_bars=1.0):
    """seq: list of (bar, dur_bars, harmonic, vel)"""
    return [(B(b), B(d) * unit_bars, H(h), v) for (b, d, h, v) in seq]

log('setup done')

# ================================================================ DRONE  (the harmonic series, heard one partial at a time)
CR = 200
def keys_glide(keys, tc, glide):
    xs, ys = [], []
    for i, (t, v) in enumerate(keys):
        if i > 0: xs.append(t); ys.append(keys[i - 1][1])
        xs.append(t + glide); ys.append(v)
    return np.interp(tc, xs, ys)

def auto(pts, t): return np.interp(t, [B(p[0]) for p in pts], [p[1] for p in pts])

focus_keys = [(B(0.5 + (h - 2)), h) for h in range(2, 17)]
focus_keys += [(B(72), 16), (B(76), 17), (B(78), 19), (B(80), 23), (B(82), 29), (B(84), 31), (B(86), 37), (B(88), 41)]
focus_keys += [(B(126), 16)] + [(B(128 + (16 - h) * 0.95), h) for h in range(15, 1, -1)]
for (t, h) in focus_keys:
    if t < B(17) or t > B(125): EV['focus'].append(dict(t=round(t, 3), h=h))
G_pts = [(0, 0), (0.5, 6), (16, 6), (20, 2.5), (40, 1.0), (72, 1.0), (76, 4), (88, 4), (90, 0), (125, 0), (128, 5.5), (144, 5.5), (148, 2)]
LV_pts = [(0, 0), (0.15, 0), (1.5, 0.9), (16, 1), (18, 0.78), (40, 0.5), (42, 0.22), (72, 0.3), (76, 0.75), (88, 0.7),
          (89.6, 0.12), (90.2, 0), (91.95, 0), (92, 0.1), (124, 0.1), (126, 0.6), (140, 0.85), (146, 0.75), (149.6, 0)]
PRIMES = {17, 19, 23, 29, 31, 37, 41, 43, 47}

def render_additive(hs, amp_fn, pan_fn, t0, t1, phases, chunk=8.0):
    n = S(t1) - S(t0); out = np.zeros((2, n), np.float32)
    tc = t0 + np.arange(0, n / SR + 2 / CR, 1 / CR)
    for j, h in enumerate(hs):
        A = amp_fn(j, h, tc)
        if A.max() < 1e-6: continue
        P = pan_fn(j, h, tc); ang = (P + 1) * np.pi / 4
        gl, gr = A * np.cos(ang) * 1.414, A * np.sin(ang) * 1.414
        f = H(h)
        for c0 in range(0, n, int(chunk * SR)):
            c1 = min(n, c0 + int(chunk * SR)); ts = t0 + np.arange(c0, c1) / SR
            s = np.sin(2 * np.pi * f * ts + phases[j])
            out[0, c0:c1] += np.interp(ts, tc, gl) * s; out[1, c0:c1] += np.interp(ts, tc, gr) * s
    return out

DH = list(range(2, 49))
d_r1 = rng.uniform(0.03, 0.12, len(DH)); d_r2 = rng.uniform(0.011, 0.05, len(DH)); d_rp = rng.uniform(0.01, 0.05, len(DH))
d_ph = rng.uniform(0, 2 * np.pi, (4, len(DH)))
def drone_amp(j, h, tc):
    c = keys_glide(focus_keys, tc, 0.45); G = auto(G_pts, tc); lv = auto(LV_pts, tc)
    base = h ** -0.9 * (1.0 if h <= 24 else np.exp(-(h - 24) / 9))
    am = 0.7 + 0.3 * np.sin(2 * np.pi * d_r1[j] * tc + d_ph[0, j]) * (0.6 + 0.4 * np.sin(2 * np.pi * d_r2[j] * tc + d_ph[1, j]))
    emph = 1 + G * np.exp(-0.5 * ((h - c) / 0.42) ** 2)
    w = np.clip((tc - B(76)) / B(8), 0, 1) * (tc < B(92))
    mask = 1 + 3.0 * w if h in PRIMES else 1 - 0.8 * w
    endf = 1.0 if h <= 8 else np.clip((B(147) - tc) / B(5), 0, 1) * (tc > B(120)) + (tc <= B(120))
    return lv * base * am * emph * mask * endf
def drone_pan(j, h, tc):
    return np.clip(min(1, h / 8) * (0.55 * np.sin(2 * np.pi * d_rp[j] * tc + d_ph[2, j]) + 0.25 * (-1) ** h), -1, 1)
drone = render_additive(DH, drone_amp, drone_pan, 0.0, DUR - 0.5, d_ph[3])
drone *= 0.06 / rms(drone[:, S(B(4)):S(B(16))])
add(drone, 0.0, 1.0, hall=0.22, space=0.3)
log('drone')

# ================================================================ LIGHT  (the white-light chord: a D major cathedral across 8 octaves + sheen)
LH = sorted({o * 2 ** k for o in [1, 3, 5, 9, 15] for k in range(0, 10) if 2 <= o * 2 ** k <= 330}) + \
     [h for h in range(110, 260) if h % 2 == 1]
l_r = rng.uniform(0.04, 0.35, len(LH)); l_tw = rng.uniform(0.6, 3.0, len(LH)); l_ph = rng.uniform(0, 2 * np.pi, (3, len(LH)))
L_t0, L_t1 = B(91.6), B(127)
def light_lv(tc):
    sw = np.clip((tc - B(91.6)) / (B(92) - B(91.6)), 0, 1) ** 3
    return sw * auto([(92, 1.0), (99, 1.0), (102, 0.32), (122, 0.34), (124, 0.2), (126.8, 0)], tc)
def light_amp(j, h, tc):
    sheen = h >= 110 and h % 2 == 1 and h not in [o * 2 ** k for o in [1, 3, 5, 9, 15] for k in range(10)]
    base = (0.05 * (h / 110) ** -1.2) if sheen else (h ** -0.55 if h < 64 else 64 ** -0.55 * (64 / h) ** 1.0)
    tw = 0.55 + 0.45 * np.sin(2 * np.pi * l_r[j] * tc + l_ph[0, j])
    if h > 60: tw = tw * (0.6 + 0.4 * np.sin(2 * np.pi * l_tw[j] * tc + l_ph[1, j]))
    return light_lv(tc) * base * tw
def light_pan(j, h, tc): return np.clip(min(1, h / 12) * 0.8 * np.sin(2 * np.pi * l_r[j] * 0.37 * tc + l_ph[2, j]), -1, 1)
light = render_additive(LH, light_amp, light_pan, L_t0, L_t1, l_ph[2])
light *= 0.085 / rms(light[:, S(B(92) - L_t0):S(B(99) - L_t0)])
add(light, L_t0, 1.0, space=0.35, hall=0.15, duck=True)
log('light')

# ================================================================ PADS
def pad_render(b0, b1, nm, bright, cut_pts, gain, rel=2.2, att=1.4, seed=0):
    hs = CH[nm]['bright' if bright else 'pad']
    t0 = B(b0); t1 = B(b1) + rel; n = S(t1 - t0); t = tv(n)
    r = np.random.default_rng(seed); L = np.zeros(n); R = np.zeros(n)
    for h in hs:
        for k, d in enumerate([-12, -6, -1, 5, 11]):
            s = saw(np.full(n, H(h) * 2 ** (d / 1200)), r.uniform())
            if k % 2 == 0: L += s
            else: R += s
            if k == 2: L += 0.5 * s; R += 0.5 * s
    env = np.clip(t / att, 0, 1) ** 1.5 * np.clip((t1 - t0 - t) / rel, 0, 1) ** 1.2
    fc = np.interp(t0 + t, [B(p[0]) for p in cut_pts], [p[1] for p in cut_pts])
    L = svf(L, fc, 0.8, 0) * env; R = svf(R, fc * 1.03, 0.8, 0) * env
    st = np.vstack([L, R]); st *= gain / (rms(st[:, S(att):S(max(att + 0.1, b1 - b0) * BAR)]) + 1e-9)
    return st, t0

PAD_SETS = []
for (a, c, nm) in PROG:
    if a < 40: PAD_SETS.append((a, c, nm, False, [(16, 450), (28, 1000), (40, 1700)], 0.045))
    elif a < 72: PAD_SETS.append((a, c, nm, False, [(40, 1500), (56, 2600), (72, 3200)], 0.045))
    elif a < 92: PAD_SETS.append((a, c, nm, nm == 'X', [(72, 2600), (80, 1400), (90, 500)], 0.045 if nm == 'I' else 0.04))
    elif a < 100: PAD_SETS.append((a, c, nm, True, [(92, 6000), (100, 4500)], 0.035))
    elif a < 124: PAD_SETS.append((a, c, nm, True, [(100, 3500), (116, 6000), (124, 5000)], 0.05))
    else: PAD_SETS.append((a, c, nm, False, [(124, 2600), (140, 1200), (148, 400)], 0.042 if a < 140 else 0.035))
for i, (a, c, nm, br, cp, g) in enumerate(PAD_SETS):
    st, t0 = pad_render(a, c, nm, br, cp, g, seed=100 + i)
    if a == 140: st[:, :] *= np.clip((B(149) - (t0 + tv(st.shape[1]))) / B(5), 0, 1)
    add(st, t0, 1.0, hall=0.3, space=0.25, duck=True)
log('pads')

# ================================================================ HARP  (infinity series, 16ths; every 4th note replays the melody)
def harp_note(f, vel, seed, bright=0.75):
    dec = float(np.clip(2.6 * (440 / f) ** 0.5, 0.9, 4.5)); n = S(min(dec * 1.3, 5.0))
    s = karplus(f, n, bright, dec, seed)
    t = tv(n); s += 0.35 * np.sin(2 * np.pi * f * t) * np.exp(-t / (dec * 0.35))
    s = fadeio(s, 0.0005, 0.05)
    return s / (np.max(np.abs(s)) + 1e-9) * vel

def harp_run(b0, b1, every, level_pts, center, octave=False, idx0=0, lo=220, hi=1500, bright=0.72):
    k = 0
    for b in range(b0, b1):
        for st in range(16):
            if st % every: continue
            gi = (b - b0) * 16 + st + idx0
            v = NS[gi]; nm = chord_at(b + st / 16)
            h = pick(nm, v, lo, hi, center); t = B(b) + st * STEP
            lvl = float(np.interp(b + st / 16, [p[0] for p in level_pts], [p[1] for p in level_pts]))
            vel = lvl * ruler(st) * (0.9 + 0.2 * rng.uniform())
            pan = float(np.clip(np.log2(H(h) / center) * 0.6, -0.8, 0.8))
            add(harp_note(H(h), vel, 1000 + gi, bright), t + rng.normal(0, 0.003), 1.0, pan, hall=0.3, dly=0.12, space=0.08)
            if octave and st % 4 == 2:
                add(harp_note(H(h * 2), vel * 0.5, 7000 + gi, 0.85), t, 1.0, -pan, hall=0.35, dly=0.2)
            EV['harp'].append([round(t, 3), round(H(h), 1), round(vel, 2)])
            k += 1
harp_run(18, 40, 2, [(18, 0.075), (24, 0.095), (40, 0.12)], 440)
harp_run(40, 72, 1, [(40, 0.09), (56, 0.12), (70, 0.13), (72, 0.08)], 480, idx0=352)
# time dilation: the harp slows down as the self dissolves
tt = B(72); k = 0; gap = STEP
while tt < B(82):
    gi = 864 + k; h = pick(chord_at(tt / BAR), NS[gi], 220, 1500, 480)
    vel = 0.11 * max(0.15, 1 - (tt - B(72)) / B(10))
    add(harp_note(H(h), vel, 3000 + k), tt, 1.0, float(rng.uniform(-0.7, 0.7)), hall=0.4, space=0.3, dly=0.2)
    EV['harp'].append([round(tt, 3), round(H(h), 1), round(vel, 2)])
    tt += gap; gap *= 1.085; k += 1
harp_run(100, 124, 1, [(100, 0.09), (116, 0.13), (124, 0.12)], 560, octave=True, idx0=1024, lo=260, hi=2000, bright=0.8)
harp_run(124, 138, 2, [(124, 0.1), (132, 0.07), (138, 0.03)], 440, idx0=1408)
log('harp')

# ================================================================ FLUTE / NEY  (Itai's instrument)
def flute(notes, breath=0.4, seed=0, ney=False):
    t0 = notes[0][0]; t1 = notes[-1][0] + notes[-1][1] + 0.6; n = S(t1 - t0)
    F, A = melody_curves(notes, n, t0, glide=0.07, vib_rate=5.1, vib_depth=0.006, att=0.09, rel=0.3, seed=seed)
    ph = 2 * np.pi * np.cumsum(F) / SR
    harms = [1, 0.18, 0.07, 0.03] if ney else [1, 0.3, 0.12, 0.05, 0.02]
    s = sum(a * np.sin((k + 1) * ph) for k, a in enumerate(harms))
    nz = rng.standard_normal(n)
    br = svf(nz, F * 2.2, 0.9, 1) * 0.5 + bp(nz, 1800, 6000) * 0.25
    s = s * A + br * breath * A ** 1.4
    # chiff on attacks
    for (ts, du, f, v) in notes:
        i = S(ts - t0); m = min(n - i, S(0.04))
        s[i:i + m] += bp(rng.standard_normal(m), 2500, 7000) * np.exp(-np.arange(m) / (SR * 0.008)) * v * 0.25
    return lp(s, 7000), t0

ph1 = notes_from([(12.0, 0.75, 16, 0.8), (12.75, 0.25, 18, 0.7), (13.0, 1.0, 20, 0.85), (14.0, 0.5, 22, 0.9),
                  (14.5, 0.5, 24, 1.0), (15.0, 0.5, 22, 0.85), (15.5, 1.1, 16, 0.75)])
s, t0 = flute(ph1, 0.55, 1, ney=True); add(s / rms(s) * 0.05, t0, 1.0, 0.15, hall=0.35, space=0.4, dly=0.1)

def series_phrase(b0, b1, unit_steps, idx0, center, rests_every=None, lo=280, hi=1300, vel=0.85):
    out = []; n_units = int((b1 - b0) * 16 / unit_steps)
    for u in range(n_units):
        b = b0 + u * unit_steps / 16
        if rests_every and int((b - b0)) % rests_every == rests_every - 1: continue
        h = pick(chord_at(b), NS[idx0 + u], lo, hi, center)
        d = unit_steps / 16 * 0.97
        if out and out[-1][2] == h and abs(out[-1][0] + out[-1][1] - b) < 0.05:
            out[-1] = (out[-1][0], out[-1][1] + unit_steps / 16, h, out[-1][3])
        else: out.append((b, d, h, vel * (0.85 + 0.15 * ruler(int(round((b % 1) * 16))))))
    return out
for seg in [(24, 28), (28, 32), (32, 36), (36, 40)]:
    ph = series_phrase(seg[0], seg[1], 8, (seg[0] - 24) * 2, 620, rests_every=4)
    if ph:
        s, t0 = flute(notes_from(ph), 0.45, seg[0], ney=True); add(s / rms(s) * 0.045, t0, 1.0, 0.2, hall=0.35, space=0.3, dly=0.12)
for seg in [(56, 60), (60, 64)]:
    ph = series_phrase(seg[0], seg[1], 4, 4096 + (seg[0] - 56) * 4, 760, rests_every=None, lo=330, hi=1500)
    s, t0 = flute(notes_from(ph), 0.35, seg[0]); add(s / rms(s) * 0.05, t0, 1.0, 0.25, hall=0.3, space=0.2, dly=0.18)
log('flute')

# ================================================================ VOCALISE  (her "oh", re-sung on the harmonic series)
wh = VL['welcome_home']
sc, vc, vlag = best_vowel(wh, 1.95, 2.75)
GR_LO = psola_grains(wh, vc, 0.2)
ooh, _ = sf.read(f'{VOX}/ooh.wav'); ooh = hp(ooh, 90)
sc2, vc2, _ = best_vowel(ooh, 1.22, 1.62, 0.14)
GR_HI = psola_grains(ooh, vc2, 0.16, 300, 700)
log(f'vowels: home {SR/GR_LO[1]:.0f} Hz ({len(GR_LO[0])} grains), ooh {SR/GR_HI[1]:.0f} Hz ({len(GR_HI[0])} grains) at {vc2:.2f}s')

def vocalise(seq, level, seed, pan_spread=0.35, space=0.35, src='hi'):
    GR, GLAG = GR_HI if src == 'hi' else GR_LO
    notes = notes_from(seq)
    t0 = notes[0][0]; t1 = notes[-1][0] + notes[-1][1] + 0.8; n = S(t1 - t0)
    st = np.zeros((2, n))
    for vi, (det, pan) in enumerate([(0, 0.0), (-7, -pan_spread), (7, pan_spread)]):
        F, A = melody_curves(notes, n, t0, glide=0.11, vib_rate=5.3 + 0.2 * vi, vib_depth=0.008, att=0.18, rel=0.5, seed=seed + vi)
        v = sing(GR, GLAG, F * 2 ** (det / 1200), A, seed + 10 * vi)
        st += panst(v * (1.0 if vi == 0 else 0.6), pan)
    st = lp(st, 9000)
    st *= level / rms(st)
    add(st, t0, 1.0, hall=0.35, space=space, dly=0.1, duck=False)

vocalise([(32, 2, 16, .8), (34, 2, 18, .85), (36, 2, 15, .8), (38, 2, 12, .7)], 0.025, 11, space=0.6, src='lo')
vocalise([(64, 1.5, 20, .8), (65.5, 0.5, 18, .7), (66, 1, 20, .8), (67, 1, 25, .85), (68, 1, 21, .8), (69, 1, 28, .9),
          (70, 1, 27, .85), (71, 1, 24, .8)], 0.042, 21)
vocalise([(100, 1, 24, .8), (101, .5, 20, .7), (101.5, .5, 24, .8), (102, 1.5, 25, .85), (103.5, .5, 30, .85),
          (104, 1, 28, .85), (105, 1, 35, .9), (106, 1.5, 36, .9), (107.5, .5, 30, .8),
          (108, 1, 32, .85), (109, .5, 36, .9), (109.5, .5, 40, .9), (110, 1.5, 40, .95), (111.5, .5, 45, .9),
          (112, 1, 42, .9), (113, 1, 35, .85), (114, 1, 45, .95), (115, 1, 48, 1.0),
          (116, 1.5, 48, 1.0), (117.5, .5, 40, .9), (118, 1, 50, 1.0), (119, 1, 40, .9),
          (120, 1, 42, .95), (121, 1, 35, .9), (122, 1, 36, .9), (123, .5, 30, .85), (123.5, 2.5, 32, .9)], 0.06, 31)
vocalise([(128, 2, 30, .8), (130, 2, 25, .75), (132, 2, 28, .75), (134, 2, 21, .7), (136, 2, 18, .7), (138, 2, 15, .65),
          (140, 4, 16, .6)], 0.035, 41, space=0.5)
log('vocalise')

# ================================================================ SPOKEN LINES + harmonic halo
VOXWIN = []
def place_line(name, bar, gain=0.55, halo=0.22, hall=0.22, space=0.3, dly=0.0, dly_tail=False, text=None, duck=True):
    x = VL[name]; t = B(bar); n = len(x)
    nm = chord_at(bar + 0.5)
    if halo:
        car = chord_carrier(nm if bar >= 16 else 'D', n, seed=int(bar * 10))
        hv = vocoder(x, car); hv = hv / rms(hv) * rms(x) * halo
        add(hv, t, gain, -0.25, hall=0.4, space=0.4); add(hv, t + 0.011, gain, 0.25, hall=0.4, space=0.4)
    add(x, t, gain, 0.0, hall=hall, space=space, dly=0.0)
    if dly:
        tail = x.copy()
        if dly_tail: tail[:int(len(x) * 0.55)] *= np.linspace(0, 1, int(len(x) * 0.55)) ** 3
        add(tail, t, gain, 0.0, dly=dly)
    if duck: VOXWIN.append((t, t + n / SR))
    EV['lyrics'].append(dict(t=round(t, 3), d=round(n / SR, 3), text=text or name.replace('_', ' ')))

place_line('you_are_safe', 6.0, text='you are safe')
place_line('always_safe', 10.0, text='you were always safe')
place_line('let_go', 20.0, dly=0.55, dly_tail=True, text='let go')
place_line('look_closer', 28.0, text='look closer. every part contains the whole')
place_line('pay_attention', 44.0, 0.58, dly=0.3, dly_tail=True, text='what you pay attention to becomes your life')
place_line('pay_attention', 60.0, 0.58, halo=0.5, dly=0.35, dly_tail=True, text='what you pay attention to becomes your life')
place_line('nothing_to_hold', 76.0, halo=0.15, space=0.55, text='there is nothing to hold')
place_line('no_one_holding', 80.0, halo=0.15, space=0.6, text='and no one holding')
place_line('zero', 88.0, 0.62, halo=0.0, hall=0.1, space=0.95, text='zero')
place_line('universe', 96.0, 0.6, halo=0.3, text='you are the universe paying attention to itself')
place_line('welcome_home', 112.0, 0.6, halo=0.3, dly=0.35, dly_tail=True, text='breathe it in. welcome home')
place_line('this_is_your_life', 132.0, halo=0.25, text='this is your life. pay attention')
place_line('you_are_safe', 144.0, 0.5, halo=0.35, space=0.5, text='you are safe')

# freeze the last breath of "holding": a frozen vowel cloud
x = VL['no_one_holding']; src = x[max(0, len(x) - S(0.45)):len(x) - S(0.08)]
n = S(7.0); fr = np.zeros((2, n)); gl = S(0.11); w = np.hanning(gl); t = 0
while t < n - gl:
    p = int(rng.integers(0, max(1, len(src) - gl))); g = src[p:p + gl] * w
    if rng.uniform() < 0.3: g = g[::-1]
    fr[:, t:t + gl] += panst(g, float(rng.uniform(-0.8, 0.8)))
    t += int(gl / 6 * rng.uniform(0.7, 1.3))
fr *= np.clip(tv(n) / 0.8, 0, 1) * np.exp(-tv(n) / 2.4)
add(fr / rms(fr) * 0.03, B(80) + len(x) / SR - 0.2, 1.0, space=0.8)

# choir: vocoded "I am safe" sung on the chords
def choir(bar, level, wide=1.0):
    x = VL['i_am_safe']; n = len(x); nm = chord_at(bar + 0.5)
    L = vocoder(x, chord_carrier(nm, n, 130, 1000, seed=int(bar)))
    R = vocoder(x, chord_carrier(nm, n, 130, 1000, seed=int(bar) + 99))
    st = np.vstack([L + 0.3 * R, R + 0.3 * L]); st *= level / rms(st)
    add(st, B(bar), 1.0, hall=0.4, space=0.45, dly=0.08)
    EV['lyrics'].append(dict(t=round(B(bar), 3), d=round(n / SR, 3), text='i am safe', choir=True))
for b, lv in [(48, 0.05), (52, 0.055), (104, 0.04), (108, 0.045), (116, 0.06), (120, 0.065), (136, 0.03)]:
    choir(b, lv)
log('voices')

# ================================================================ DRUMS
def kick(kind='main'):
    if kind == 'heart': L, fe, fs, ft, at, cl, dr = 0.5, H(3), 95, 0.03, 0.15, 0.0, 1.3
    elif kind == 'boom': L, fe, fs, ft, at, cl, dr = 4.5, H(2), 150, 0.09, 1.5, 0.5, 2.2
    else: L, fe, fs, ft, at, cl, dr = 0.6, H(3), 175, 0.032, 0.29, 0.6, 1.8
    t = tv(S(L)); f = fe + (fs - fe) * np.exp(-t / ft)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / at) * np.minimum(1, t / 0.0008)
    s = np.tanh(s * dr) / np.tanh(dr)
    if cl: s += cl * 0.4 * hp(rng.standard_normal(len(t)) * np.exp(-t / 0.0018), 1800)
    if kind == 'heart': s = lp(s, 200)
    return fadeio(s, 0.0003, 0.05)
KICK = kick(); HEART = kick('heart')

def clap():
    n = S(0.45); t = tv(n); nz = rng.standard_normal(n); s = np.zeros(n)
    for d in [0.0, 0.012, 0.024]:
        i = S(d); e = np.zeros(n); e[i:] = np.exp(-t[:n - i] / 0.006); s += nz * e
    s += nz * np.exp(-np.maximum(t - 0.024, 0) / 0.11) * 0.45 * (t > 0.024)
    return fadeio(bp(s, 850, 3200), 0.0005, 0.04)
CLAPS = [clap() for _ in range(4)]
def hat(op=False):
    n = S(0.35 if op else 0.08); t = tv(n)
    s = hp(rng.standard_normal(n), 7500, 4) * np.exp(-t / (0.16 if op else 0.022))
    return fadeio(s, 0.0003, 0.01)
HATS = [hat() for _ in range(6)]; OHATS = [hat(True) for _ in range(4)]
def shaker():
    n = S(0.09); t = tv(n)
    return fadeio(bp(rng.standard_normal(n), 4500, 10000) * np.minimum(1, t / 0.006) * np.exp(-t / 0.03), 0, 0.01)
SHAKES = [shaker() for _ in range(8)]

def tabla(bol, p=H(16)):
    n = S(1.0); t = tv(n); s = np.zeros(n)
    if bol in ('na', 'dha'):
        for k, a, d in [(1, 1, .45), (2, .55, .3), (3, .4, .22), (4, .25, .15), (5, .15, .1)]:
            s += a * np.sin(2 * np.pi * k * p * t + rng.uniform(0, 6)) * np.exp(-t / d)
    if bol == 'tin':
        for k, a, d in [(2, .7, .08), (3, .5, .06), (4, .3, .045)]:
            s += a * np.sin(2 * np.pi * k * p * t) * np.exp(-t / d)
    if bol in ('ge', 'dha'):
        f = H(4) * (1 + 0.28 * (1 - np.exp(-t / 0.12)))
        s += 1.1 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.42)
    if bol == 'ka':
        s += bp(rng.standard_normal(n), 400, 2200) * np.exp(-t / 0.012) * 1.2
    s += bp(rng.standard_normal(n), 2000, 7000) * np.exp(-t / 0.004) * 0.4
    return fadeio(s * np.minimum(1, t / 0.0006), 0, 0.05)
TB = {b: [tabla(b) for _ in range(3)] for b in ['na', 'tin', 'ge', 'dha', 'ka']}
def tb(b): return TB[b][int(rng.integers(3))]

KT = []
def put_kick(t, kind='main', g=0.55):
    add(KICK if kind == 'main' else HEART, t, g, 0.0, hall=0.04)
    KT.append((t, 1.0 if kind == 'main' else 0.45)); EV['kicks'].append([round(t, 3), 1 if kind == 'main' else 0])

def heartbeat(b0, b1, g=0.42):
    for b in range(b0, b1):
        for beat in (0, 2):
            t = B(b) + beat * BEAT; put_kick(t, 'heart', g); put_kick(t + 0.26 * BEAT, 'heart', g * 0.6)
heartbeat(24, 40, 0.38)

TAB_S3 = ['dha', '.', 'tin', 'na', 'na', '.', 'ge', 'na', '.', 'tin', 'na', 'ka', 'ge', '.', 'tin', 'na']
TIHAI = ['na', 'tin', 'na', 'ge', '.'] * 3   # 15 steps, lands on the next downbeat
def groove_s3(b0, b1):
    for b in range(b0, b1):
        rel = b - 40; full = b >= 48
        for st in range(16):
            t = B(b) + st * STEP; sw = 0.012 if st % 2 else 0.0
            if st == 0 or st == 10 or (st == 14 and b % 4 == 3): put_kick(t, 'main', 0.55 if st == 0 else 0.45)
            if st == 8 and full:
                add(CLAPS[b % 4], t, 0.2, 0.0, hall=0.3, space=0.05); EV['claps'].append(round(t, 3))
            if st % 4 == 2: add(HATS[st % 6], t + sw, 0.07, 0.3, hall=0.05)
            add(SHAKES[(b * 16 + st) % 8], t + sw, 0.045 * ruler(st), -0.35)
            if b >= 44:
                if (b - 40) % 8 == 7 and st >= 1:
                    bol = TIHAI[st - 1] if st - 1 < len(TIHAI) else '.'
                else: bol = TAB_S3[st]
                if bol != '.':
                    add(tb(bol), t + sw, 0.16 * ruler(st) ** 0.5, 0.2, hall=0.18); EV['tabla'].append(round(t, 3))
groove_s3(40, 70)

def groove_s5(b0, b1):
    for b in range(b0, b1):
        for st in range(16):
            t = B(b) + st * STEP; sw = 0.01 if st % 2 else 0.0
            if st % 4 == 0: put_kick(t, 'main', 0.58)
            if st in (4, 12): add(CLAPS[(b + st) % 4], t, 0.22, 0.0, hall=0.3, space=0.06); EV['claps'].append(round(t, 3))
            if st % 4 == 2: add(OHATS[(b + st) % 4], t, 0.06, 0.25, hall=0.08)
            add(HATS[(b * 16 + st) % 6], t + sw, 0.05 * ruler(st), -0.3)
            if b % 8 == 7 and st >= 1 and st - 1 < len(TIHAI) and TIHAI[st - 1] != '.':
                add(tb(TIHAI[st - 1]), t, 0.17, 0.25, hall=0.2)
            elif st in (3, 7, 11, 14):
                add(tb('na' if st != 14 else 'tin'), t + sw, 0.09, 0.25, hall=0.15)
groove_s5(100, 122)
for b in (122, 123):   # build: kick on quarters, then 8ths, into the return
    for st in range(0, 16, 4 if b == 122 else 2): put_kick(B(b) + st * STEP, 'main', 0.45 + 0.1 * st / 16)
heartbeat(96, 100, 0.4)

def groove_s6(b0, b1):
    for b in range(b0, b1):
        for st in range(16):
            t = B(b) + st * STEP
            if st in (0, 8): put_kick(t, 'main', 0.42)
            if st % 4 == 2: add(HATS[st % 6], t, 0.045, 0.3)
            add(SHAKES[st % 8], t, 0.03 * ruler(st), -0.3)
groove_s6(124, 132)
heartbeat(132, 140, 0.32)
# slowing heartbeat in the dissolution: time stretching out
t = B(80); gap = BEAT * 2
while t < B(88.5):
    put_kick(t, 'heart', 0.36); put_kick(t + 0.16, 'heart', 0.22); t += gap; gap *= 1.12
log('drums')

# ================================================================ BASS
def bass_note(f, dur, vel, gallop=False):
    n = S(dur + 0.05); t = tv(n)
    tau = 0.09 if gallop else 0.16
    a = np.minimum(1, t / 0.003) * np.exp(-t / tau) * (t < dur) + np.minimum(1, t / 0.003) * np.exp(-dur / tau) * np.exp(-(t - dur) / 0.01) * (t >= dur)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t)
    sw = saw(np.full(n, f), 0.0); fc = 180 + 1400 * np.exp(-t / 0.05) * vel
    s += 0.35 * svf(sw, fc, 1.1, 0)
    return fadeio(np.tanh(1.6 * s * a) * vel, 0.0005, 0.01)

BASS_S3 = [(0, 1, 1.0), (3, 1, 0.75), (6, 2, 0.85), (8, 1, 0.8), (11, 1, 0.75), (14, 2, 0.85)]
for b in range(40, 70):
    nm = chord_at(b); roots = CH[nm]['bass']
    for (st, oct_, v) in BASS_S3:
        r = roots[1] if (len(roots) > 1 and st in (6, 14)) else roots[0]
        f = H(r) * (2 if (oct_ == 2 and len(roots) == 1) else 1)
        add(bass_note(f, STEP * 1.8, v * 0.36), B(b) + st * STEP, 1.0, duck=True)
for b in range(100, 122):
    nm = chord_at(b); r = CH[nm]['bass'][0]
    for st in range(16):
        if st % 4 == 0: continue
        v = 0.85 if st % 4 == 2 else 0.7
        add(bass_note(H(r) * (2 if st % 4 == 3 and b % 2 else 1), STEP * 0.9, v * 0.33, True), B(b) + st * STEP, 1.0, duck=True)

def sub_swell(b0, b1, level):
    for (a, c, nm) in PROG:
        if c <= b0 or a >= b1: continue
        a2, c2 = max(a, b0), min(c, b1); n = S(B(c2 - a2) + 0.6); t = tv(n)
        f = H(CH[nm]['bass'][0])
        env = np.clip(t / 1.2, 0, 1) * np.clip((B(c2 - a2) + 0.6 - t) / 0.8, 0, 1)
        s = (np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)) * env
        add(s * level, B(a2), 1.0, duck=True)
sub_swell(32, 40, 0.18); sub_swell(72, 80, 0.16); sub_swell(124, 140, 0.17); sub_swell(92, 100, 0.12)
log('bass')

# ================================================================ BELLS, BREATH, SHEPARD, GRAINS, FX
def bell(h, dur=4.0, bright=0.8):
    n = S(dur); t = tv(n); s = np.zeros(n)
    for k, (m, a) in enumerate(zip([1, 2, 3, 5, 8, 13], [1, .5, .33, .22, .14, .09])):
        f = H(h * m)
        if f > 15000: break
        s += a * bright ** k * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / (dur / 4 * 0.7 ** k))
    return fadeio(s * np.minimum(1, t / 0.0015), 0, 0.2)
def put_bell(h, t, g, dur=4.0, pan=0.0, space=0.5):
    add(bell(h, dur), t, g, pan, hall=0.3, space=space, dly=0.1); EV['bells'].append([round(t, 3), h])
put_bell(8, 0.25, 0.15, 11, 0, 0.8); put_bell(16, B(8), 0.1, 7, -0.3); put_bell(16, B(16), 0.12, 8, 0.2)
put_bell(32, B(40), 0.08, 6, -0.2); put_bell(4 * 8, B(124), 0.1, 8, 0.0); put_bell(8, B(140), 0.18, 12, 0, 0.8)
for b in range(92, 124):
    for st in range(0, 16, 2 if b < 100 else 1):
        if rng.uniform() < (0.35 if b < 100 else 0.12):
            h = int(rng.choice([48, 64, 72, 80, 90, 96, 120, 128, 144, 160]))
            put_bell(h, B(b) + st * STEP, 0.05 * rng.uniform(0.5, 1.0), float(rng.uniform(1.2, 2.8)), float(rng.uniform(-0.9, 0.9)), 0.3)

def breath(b0, b1, level):
    t0 = B(b0); n = S(B(b1 - b0)); t = tv(n)
    nz = lp(rng.standard_normal(n), 3000) + 0.5 * lp(rng.standard_normal(n), 600)
    ph = (t % 10.0) / 10.0
    env = np.where(ph < 0.45, np.sin(ph / 0.45 * np.pi / 2) ** 2, np.cos((ph - 0.45) / 0.55 * np.pi / 2) ** 2)
    s = svf(nz, 350 + 1500 * env, 0.7, 1) * (0.15 + env) * np.clip(t / 3, 0, 1) * np.clip((B(b1 - b0) - t) / 4, 0, 1)
    s = np.vstack([s, svf(np.roll(nz, 1234), 380 + 1500 * env, 0.7, 1) * (0.15 + env)])
    add(s / rms(s) * level, t0, 1.0, hall=0.3, space=0.2)
breath(2, 16, 0.012); breath(132, 148, 0.012)

def shepard(t0, t1, rate, level_pts, center=520, sigma=1.25, n_oct=9, fb=H(2)):
    n = S(t1 - t0); t = tv(n); st = np.zeros((2, n))
    for k in range(n_oct):
        pos = (k + rate * t) % n_oct; f = fb * 2 ** pos
        a = np.exp(-0.5 * (np.log2(f / center) / sigma) ** 2)
        ph = 2 * np.pi * np.cumsum(f) / SR
        s = a * (np.sin(ph) + 0.18 * np.sin(3 * ph))
        st += panst(s, 0.6 * np.sin(2 * np.pi * 0.05 * t + k))
    lv = np.interp(t0 + t, [B(p[0]) for p in level_pts], [p[1] for p in level_pts])
    return st * lv
sh = shepard(B(68), B(90), 1 / 9.0, [(68, 0), (72, 0.6), (80, 1.0), (88, 1.0), (89.6, 0)])
add(sh / rms(sh[:, S(B(8)):S(B(18))]) * 0.045, B(68), 1.0, hall=0.2, space=0.5)

def riser(b0, b1, level, lo=250, hi=7000):
    n = S(B(b1 - b0)); t = tv(n); x = t / t[-1]
    s = svf(rng.standard_normal(n), lo * (hi / lo) ** (x ** 2), 2.0, 1) * x ** 2
    add(np.vstack([s, np.roll(s, 333)]) * level / rms(s), B(b0), 1.0, hall=0.3, space=0.3)
riser(38, 40, 0.02); riser(68, 72, 0.03); riser(122, 124, 0.025)

# granular cloud of all her words, thickening as the self dissolves
allv = np.concatenate([VL[k] for k in VL])
t = B(76)
while t < B(88.2):
    dens = 2 + 22 * ((t - B(76)) / B(12)) ** 1.5
    gl = S(rng.uniform(0.06, 0.26)); p = int(rng.integers(0, len(allv) - gl * 3))
    ratio = float(rng.choice([0.5, 0.75, 1.0, 1.0, 1.25, 1.5, 2.0]))
    src = allv[p:p + int(gl * ratio) + 2]
    g = np.interp(np.arange(gl) * ratio, np.arange(len(src)), src) * np.hanning(gl)
    if rng.uniform() < 0.4: g = g[::-1]
    add(g * 0.05, t, 1.0, float(rng.uniform(-1, 1)), space=0.7, hall=0.2)
    t += rng.exponential(1 / dens)

# the impact at the white light
add(kick('boom'), B(92), 0.6, 0.0, space=0.3)
n = S(5); tt_ = tv(n); crash = hp(rng.standard_normal(n), 2500) * np.exp(-tt_ / 1.4)
add(np.vstack([crash, np.roll(crash, 777)]) * 0.07, B(92), 1.0, space=0.6, hall=0.3)
rv = crash[:S(1.2)][::-1] * np.linspace(0, 1, S(1.2)) ** 2
add(np.vstack([rv, rv]) * 0.05, B(92) - 1.2, 1.0, space=0.3)
log('fx')

# ================================================================ SPACE: delay, reverbs
def make_ir(rt60, length, predelay=0.02, seed=1, bright=1.0, swell=0.0):
    n = S(length); t = tv(n); r = np.random.default_rng(seed); ir = np.zeros((2, n))
    bands = [(25, 250, 1.15), (250, 1000, 1.0), (1000, 4000, 0.8), (4000, 11000, 0.55 * bright), (11000, 22000, 0.35 * bright)]
    for ch in range(2):
        tot = np.zeros(n)
        for lo_, hi_, mul in bands:
            tot += sosfilt(sos('band', [lo_, hi_], 3), r.standard_normal(n)) * np.exp(-6.91 * t / (rt60 * mul))
        if swell > 0: tot *= 1 - np.exp(-t / swell)
        pd = S(predelay); ir[ch] = np.concatenate([np.zeros(pd), tot])[:n]
    return ir / np.sqrt(np.sum(ir ** 2) / 2)

dmono = (DLY[0].astype(np.float64) + DLY[1]) * 0.5
dout = np.zeros((2, N)); d = S(0.75 * BEAT)
for k in range(1, 11):
    sh_ = d * k
    if sh_ >= N: break
    dout[k % 2, sh_:] += dmono[:N - sh_] * (0.52 ** k)
dout = hp(lp(dout, 3800), 280); del dmono
HALL += (dout * 0.35).astype(np.float32)
log('delay')

def conv(bus, ir):
    out = np.zeros((2, N), np.float32)
    for ch in range(2): out[ch] = oaconvolve(bus[ch].astype(np.float64), ir[ch])[:N]
    return out
hall_wet = conv(HALL, make_ir(3.6, 6.0, 0.025, 11)); log('hall')
space_wet = conv(SPACE, make_ir(13.0, 16.0, 0.06, 22, bright=1.2, swell=0.25)); log('space')

# ================================================================ MIX + MASTER
def sc_env(times, depth=0.55, rel=0.2):
    env = np.ones(N, np.float32); n = S(rel * 5); x = tv(n)
    shape = (1 - depth * np.minimum(1, x / 0.004) * np.exp(-x / rel)).astype(np.float32)
    for (t, w) in times:
        i = S(t); m = min(n, N - i)
        if m <= 0: continue
        seg = 1 - (1 - shape[:m]) * w
        env[i:i + m] = np.minimum(env[i:i + m], seg)
    return env
def vox_env(wins, depth=0.33):
    e = np.zeros(N, np.float32)
    for (a, b) in wins: e[S(a):S(b + 0.3)] = 1
    k = S(0.25); c_ = np.cumsum(np.concatenate([[0.0], e])); e = (c_[k:] - c_[:-k]) / k; e = np.concatenate([e, np.zeros(N - len(e))])
    return (1 - depth * e).astype(np.float32)
ENV = sc_env(KT) * vox_env(VOXWIN)
mix = DRY.astype(np.float64) + DUCK * ENV + hall_wet + space_wet + dout
del DRY, DUCK, hall_wet, space_wet, dout, HALL, SPACE, DLY

# psychological zero: true silence before the light
gate = np.interp(tv(N), [0, B(89.9), B(90.5), B(91.6), B(91.62), DUR], [1, 1, 0, 0, 1, 1])
mix *= gate
fade = np.clip((DUR - tv(N)) / 3.0, 0, 1); mix *= fade

import pyloudnorm as pyln
meter = pyln.Meter(SR)
lufs0 = meter.integrated_loudness(mix.T)
target = -14.5
mix *= 10 ** ((target - lufs0) / 20)
KN = 0.6; ax_ = np.abs(mix)
mix = np.where(ax_ > KN, np.sign(mix) * (KN + (1 - KN) * np.tanh((ax_ - KN) / (1 - KN))), mix); del ax_   # soft knee above -4.4 dBFS
mix, g = limiter(mix, 0.89)
lufs1 = meter.integrated_loudness(mix.T)
log(f'LUFS {lufs0:.1f} -> {lufs1:.1f}, peak {np.max(np.abs(mix)):.3f}, max GR {20*np.log10(g.min()):.1f} dB')

sf.write(f'{OUT}/Fundamental.wav', mix.T.astype(np.float32), SR, subtype='PCM_24')
EV['meta'] = dict(title='Fundamental', bpm=BPM, bar=BAR, f0=F0, duration=round(DUR, 3),
    sections=[dict(id='threshold', t0=0, t1=B(16)), dict(id='unfolding', t0=B(16), t1=B(40)),
              dict(id='galactic', t0=B(40), t1=B(72)), dict(id='zero', t0=B(72), t1=B(92)),
              dict(id='light', t0=B(92), t1=B(124)), dict(id='return', t0=B(124), t1=B(148))],
    silence=[B(90.5), B(91.62)])
EV['harp'] = sorted(EV['harp']); EV['kicks'] = sorted(EV['kicks']); EV['lyrics'] = sorted(EV['lyrics'], key=lambda d: d['t'])
json.dump(EV, open(f'{OUT}/timeline.json', 'w'), separators=(',', ':'))
log('done')
