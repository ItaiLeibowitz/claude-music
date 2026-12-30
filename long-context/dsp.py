# Small DSP kit for Pulsar: band-limited oscillators, zero-delay-feedback filters, a waveguide string,
# FM and modal helpers. numba keeps the per-sample loops fast.
import numpy as np
from numba import njit
from scipy.signal import butter, sosfilt

SR = 44100

# ------------------------------------------------------------ oscillators
@njit(cache=True)
def _blep(t, dt):
    if t < dt:
        t = t / dt; return t + t - t * t - 1.0
    elif t > 1.0 - dt:
        t = (t - 1.0) / dt; return t * t + t + t + 1.0
    return 0.0

@njit(cache=True)
def saw(freq, phase0=0.0):
    """band-limited sawtooth (PolyBLEP); freq is an array in Hz (per sample)"""
    n = freq.shape[0]; out = np.empty(n); ph = phase0
    for i in range(n):
        dt = freq[i] / SR
        out[i] = 2.0 * ph - 1.0 - _blep(ph, dt)
        ph += dt
        if ph >= 1.0: ph -= 1.0
    return out

@njit(cache=True)
def pulse(freq, width, phase0=0.0):
    n = freq.shape[0]; out = np.empty(n); ph = phase0
    for i in range(n):
        dt = freq[i] / SR
        w = width[i]
        v = 1.0 if ph < w else -1.0
        v += _blep(ph, dt)
        p2 = ph - w
        if p2 < 0.0: p2 += 1.0
        v -= _blep(p2, dt)
        out[i] = v
        ph += dt
        if ph >= 1.0: ph -= 1.0
    return out

def sine(freq, phase0=0.0):
    return np.sin(2 * np.pi * (np.cumsum(freq) / SR + phase0))

def phase_of(freq):
    return np.cumsum(freq) / SR

# ------------------------------------------------------------ filters
@njit(cache=True)
def ladder(x, fc, k, drive=1.0):
    """4-pole ZDF ladder lowpass with input saturation. fc: per-sample cutoff (Hz), k: resonance 0..4"""
    n = x.shape[0]; y = np.empty(n)
    s1 = 0.0; s2 = 0.0; s3 = 0.0; s4 = 0.0
    for i in range(n):
        f = fc[i]
        if f > 0.45 * SR: f = 0.45 * SR
        if f < 10.0: f = 10.0
        g = np.tan(np.pi * f / SR); G = g / (1.0 + g); H = 1.0 - G
        S = G * G * G * H * s1 + G * G * H * s2 + G * H * s3 + H * s4
        u = (x[i] * (1.0 + 0.5 * k) - k * S) / (1.0 + k * G * G * G * G)
        u = np.tanh(drive * u) / drive
        v = (u - s1) * G; a = v + s1; s1 = a + v
        v = (a - s2) * G; b = v + s2; s2 = b + v
        v = (b - s3) * G; c = v + s3; s3 = c + v
        v = (c - s4) * G; d = v + s4; s4 = d + v
        y[i] = d
    return y

@njit(cache=True)
def svf(x, fc, q, mode):
    """TPT state-variable filter. mode 0 low, 1 band, 2 high, 3 notch, 4 peak. fc per-sample"""
    n = x.shape[0]; y = np.empty(n); ic1 = 0.0; ic2 = 0.0; kk = 1.0 / q
    for i in range(n):
        f = fc[i]
        if f > 0.45 * SR: f = 0.45 * SR
        if f < 10.0: f = 10.0
        g = np.tan(np.pi * f / SR)
        a1 = 1.0 / (1.0 + g * (g + kk)); a2 = g * a1; a3 = g * a2
        v0 = x[i]; v3 = v0 - ic2
        v1 = a1 * ic1 + a2 * v3; v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2.0 * v1 - ic1; ic2 = 2.0 * v2 - ic2
        if mode == 0: y[i] = v2
        elif mode == 1: y[i] = v1
        elif mode == 2: y[i] = v0 - kk * v1 - v2
        elif mode == 3: y[i] = v0 - kk * v1
        else: y[i] = v0 - kk * v1 - 2.0 * v2
    return y

@njit(cache=True)
def onepole(x, fc):
    n = x.shape[0]; y = np.empty(n); s = 0.0
    for i in range(n):
        g = np.tan(np.pi * min(fc[i], 0.45 * SR) / SR); G = g / (1.0 + g)
        v = (x[i] - s) * G; y[i] = v + s; s = y[i] + v
    return y

def lp(x, f, o=2): return sosfilt(butter(o, min(f, 20000) / (SR / 2), output='sos'), x, axis=-1)
def hp(x, f, o=2): return sosfilt(butter(o, f / (SR / 2), 'high', output='sos'), x, axis=-1)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo / (SR / 2), min(hi, 20000) / (SR / 2)], 'band', output='sos'), x, axis=-1)
def const(v, n): return np.full(n, float(v))

# ------------------------------------------------------------ waveguide string (struck / plucked)
@njit(cache=True)
def string(exc, f0, t60, bright, disp, n_out):
    """Karplus-Strong / digital waveguide string.
    exc: excitation signal; f0: pitch Hz; t60: decay time (s) at low freq;
    bright 0..1 (loss-filter brightness); disp: allpass stiffness coefficient (0 = none, ~0.3 metallic)."""
    # loss filter: y = g*((1-s)*x + s*x1)  (s=0.5 -> darkest; phase delay ~ s samples)
    s = 0.5 * (1.0 - bright) + 0.02
    nd = 3 if disp != 0.0 else 0
    # dispersion allpass delay approx (1-a)/(1+a) per stage at low f
    dd = 0.0
    if nd > 0: dd = nd * (1.0 - disp) / (1.0 + disp)
    P = SR / f0 - s - dd
    N = int(np.floor(P - 0.5)); frac = P - N
    if N < 2: N = 2
    a_frac = (1.0 - frac) / (1.0 + frac)
    g = 10.0 ** (-3.0 / (t60 * f0))         # per-period loop gain for t60
    buf = np.zeros(N + 2); w = 0
    out = np.zeros(n_out)
    x1 = 0.0; ap_x1 = 0.0; ap_y1 = 0.0
    dx1 = np.zeros(3); dy1 = np.zeros(3)
    ne = exc.shape[0]
    for i in range(n_out):
        r = w - N
        if r < 0: r += N + 2
        v = buf[r]
        # loss filter
        lf = g * ((1.0 - s) * v + s * x1); x1 = v
        # dispersion allpasses
        for k in range(nd):
            yk = -disp * lf + dx1[k] + disp * dy1[k]
            dx1[k] = lf; dy1[k] = yk; lf = yk
        # fractional delay allpass
        ya = a_frac * lf + ap_x1 - a_frac * ap_y1
        ap_x1 = lf; ap_y1 = ya
        e = exc[i] if i < ne else 0.0
        nv = ya + e
        buf[w] = nv
        w += 1
        if w >= N + 2: w = 0
        out[i] = nv
    return out

# ------------------------------------------------------------ envelopes
def adsr(n, a, d, s, r, gate_len):
    """sample-domain ADSR; times in seconds, gate_len in seconds"""
    t = np.arange(n) / SR
    env = np.where(t < a, t / max(a, 1e-5), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-5)))
    rel = t >= gate_len
    if rel.any():
        lvl = env[min(int(gate_len * SR), n - 1)]
        env[rel] = lvl * np.exp(-(t[rel] - gate_len) / max(r, 1e-5))
    return env

def expdec(n, tau): return np.exp(-np.arange(n) / SR / tau)

# ------------------------------------------------------------ modal
def modal(freqs, amps, decays, n, phases=None):
    t = np.arange(n) / SR; out = np.zeros(n)
    for i, (f, a, d) in enumerate(zip(freqs, amps, decays)):
        if f >= SR * 0.45: continue
        ph = 0.0 if phases is None else phases[i]
        out += a * np.sin(2 * np.pi * f * t + ph) * np.exp(-t / d)
    return out

@njit(cache=True)
def glide(tgt, g):
    n = tgt.shape[0]; out = np.empty(n); acc = tgt[0]
    for k in range(n):
        acc = tgt[k] + (acc - tgt[k]) * g; out[k] = acc
    return out

@njit(cache=True)
def time_since(onset):
    n = onset.shape[0]; out = np.empty(n); c = 0.0
    for k in range(n):
        if onset[k] > 0.5: c = 0.0
        else: c += 1.0 / SR
        out[k] = c
    return out
