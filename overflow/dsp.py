import numpy as np
from numba import njit

SR = 44100


@njit(cache=True, fastmath=True)
def svf(x, cutoff, res, mode):
    """TPT state variable filter. cutoff: array (len 1 or len x) in Hz. mode 0 LP,1 BP,2 HP,3 BP(unity peak)."""
    n = x.shape[0]
    y = np.empty(n)
    ic1 = 0.0
    ic2 = 0.0
    k = 2.0 - 2.0 * res
    single = cutoff.shape[0] == 1
    for i in range(n):
        fc = cutoff[0] if single else cutoff[i]
        if fc < 10.0:
            fc = 10.0
        if fc > 19000.0:
            fc = 19000.0
        g = np.tan(np.pi * fc / SR)
        a1 = 1.0 / (1.0 + g * (g + k))
        a2 = g * a1
        a3 = g * a2
        v3 = x[i] - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2.0 * v1 - ic1
        ic2 = 2.0 * v2 - ic2
        if mode == 0:
            y[i] = v2
        elif mode == 1:
            y[i] = v1
        elif mode == 2:
            y[i] = x[i] - k * v1 - v2
        else:
            y[i] = k * v1
    return y


@njit(cache=True, fastmath=True)
def saw(freq, phase0):
    n = freq.shape[0]
    y = np.empty(n)
    p = phase0
    for i in range(n):
        dt = freq[i] / SR
        p += dt
        if p >= 1.0:
            p -= 1.0
        v = 2.0 * p - 1.0
        if p < dt:
            t = p / dt
            v -= t + t - t * t - 1.0
        elif p > 1.0 - dt:
            t = (p - 1.0) / dt
            v -= t * t + t + t + 1.0
        y[i] = v
    return y


def pulse(freq, phase0, pw=0.5):
    return 0.5 * (saw(freq, phase0) - saw(freq, (phase0 + pw) % 1.0))


def sine(freq, phase0=0.0):
    ph = 2 * np.pi * (np.cumsum(freq) / SR) + phase0
    return np.sin(ph)


@njit(cache=True, fastmath=True)
def pingpong(x, d, fb, lpc):
    n = x.shape[0]
    yl = np.zeros(n)
    yr = np.zeros(n)
    bl = np.zeros(d)
    br = np.zeros(d)
    idx = 0
    sl = 0.0
    sr = 0.0
    for i in range(n):
        dl = bl[idx]
        dr = br[idx]
        yl[i] = dl
        yr[i] = dr
        sl += lpc * (dr - sl)
        sr += lpc * (dl - sr)
        bl[idx] = x[i] + fb * sl
        br[idx] = fb * sr
        idx += 1
        if idx >= d:
            idx = 0
    return yl, yr


@njit(cache=True, fastmath=True)
def compressor(l, r, thresh_db, ratio, att, rel, knee_db):
    n = l.shape[0]
    g = np.empty(n)
    env = 0.0
    ac = np.exp(-1.0 / (att * SR))
    rc = np.exp(-1.0 / (rel * SR))
    for i in range(n):
        lv = max(abs(l[i]), abs(r[i]))
        if lv > env:
            env = ac * env + (1 - ac) * lv
        else:
            env = rc * env + (1 - rc) * lv
        ldb = 20.0 * np.log10(env + 1e-9)
        over = ldb - thresh_db
        if over <= -knee_db / 2:
            gr = 0.0
        elif over >= knee_db / 2:
            gr = over * (1.0 - 1.0 / ratio)
        else:
            xk = over + knee_db / 2
            gr = (1.0 - 1.0 / ratio) * xk * xk / (2 * knee_db)
        g[i] = 10.0 ** (-gr / 20.0)
    return g


@njit(cache=True, fastmath=True)
def smooth_gain(gt, att, rel):
    n = gt.shape[0]
    y = np.empty(n)
    ac = np.exp(-1.0 / (att * SR))
    rc = np.exp(-1.0 / (rel * SR))
    s = 1.0
    for i in range(n):
        v = gt[i]
        if v < s:
            s = ac * s + (1 - ac) * v
        else:
            s = rc * s + (1 - rc) * v
        y[i] = s
    return y


def limiter(l, r, ceiling=0.89, look=0.005, rel=0.09):
    from scipy.ndimage import minimum_filter1d
    peak = np.maximum(np.abs(l), np.abs(r))
    gt = np.minimum(1.0, ceiling / np.maximum(peak, 1e-9))
    L = int(look * SR)
    gmin = minimum_filter1d(gt, size=2 * L + 1, origin=0)
    # forward-looking: shift so window covers [n, n+2L]
    gmin = np.concatenate([gmin[L:], np.ones(L)])
    g = smooth_gain(gmin, 0.0012, rel)
    return l * g, r * g


def onepole_lp(x, fc):
    from scipy.signal import lfilter
    a = np.exp(-2 * np.pi * fc / SR)
    return lfilter([1 - a], [1, -a], x)


def biquad(x, kind, fc, q=0.707, gain_db=0.0):
    from scipy.signal import lfilter
    A = 10 ** (gain_db / 40)
    w0 = 2 * np.pi * fc / SR
    c, s = np.cos(w0), np.sin(w0)
    al = s / (2 * q)
    if kind == 'lp':
        b = [(1 - c) / 2, 1 - c, (1 - c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == 'hp':
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == 'peak':
        b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
    elif kind == 'hs':
        sa = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) + (A - 1) * c + sa), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - sa)]
        a = [(A + 1) - (A - 1) * c + sa, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - sa]
    elif kind == 'ls':
        sa = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) - (A - 1) * c + sa), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - sa)]
        a = [(A + 1) + (A - 1) * c + sa, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - sa]
    b = np.array(b) / a[0]; a = np.array(a) / a[0]
    return lfilter(b, a, x)


def pan_gains(p):
    """p in [-1,1] -> constant power L,R"""
    a = (p + 1) * np.pi / 4
    return np.cos(a), np.sin(a)
