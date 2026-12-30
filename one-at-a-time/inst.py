"""
inst.py: everything that is not a throat, still made from the same click.
 regular clicks -> a note;  random clicks -> noise;  a click into something that rings -> a string, a bar, a room.
"""
import numpy as np
from numba import njit
import scipy.signal as ss
from voice import SR, add_ring


def db(x): return 10 ** (x / 20)


# ------------------------------------------------------------------ helpers
def put(buf, x, t, gain=1.0, pan=0.0):
    """add mono or stereo x into stereo buf (2,n) at time t seconds. pan -1..1, equal power"""
    i = int(round(t * SR))
    if i < 0:
        x = x[..., -i:]; i = 0
    n = min(x.shape[-1], buf.shape[1] - i)
    if n <= 0:
        return
    if x.ndim == 1:
        a = (pan + 1) * np.pi / 4
        buf[0, i:i + n] += (x[:n] * gain * np.cos(a) * 1.19).astype(buf.dtype)
        buf[1, i:i + n] += (x[:n] * gain * np.sin(a) * 1.19).astype(buf.dtype)
    else:
        buf[:, i:i + n] += (x[:, :n] * gain).astype(buf.dtype)


@njit(cache=True, fastmath=True)
def svf_lp(x, fc, res, stages):
    """zero-delay state variable low-pass, cutoff per sample"""
    y = x.copy()
    for _ in range(stages):
        a = 0.0; b = 0.0
        for i in range(len(y)):
            g = np.tan(np.pi * min(fc[i], SR * .45) / SR); k = res
            v3 = y[i] - b
            a1 = 1 / (1 + g * (g + k))
            v1 = a1 * a + g * a1 * v3
            v2 = b + g * v1
            a = 2 * v1 - a; b = 2 * v2 - b
            y[i] = v2
    return y


@njit(cache=True, fastmath=True)
def ringbank(n, f, a, d, ph):
    """one click into a set of resonances: f Hz, a level, d seconds to -60 dB"""
    out = np.zeros(n)
    for m in range(len(f)):
        if f[m] > SR * .45:
            continue
        al = 6.91 / d[m]
        er = a[m]; w = 2 * np.pi * f[m] / SR
        cr = er * np.sin(ph[m]); ci = er * np.cos(ph[m])
        zr = np.exp(-al / SR) * np.cos(w); zi = np.exp(-al / SR) * np.sin(w)
        L = min(n, int(d[m] * SR * 1.1))
        for j in range(L):
            out[j] += cr
            c2 = cr * zr + ci * zi
            ci = ci * zr - cr * zi
            cr = c2
    return out


@njit(cache=True)
def cloud(n, dens, seed):
    """random clicks. dens = clicks per second at each sample. Returns the signal and how many clicks it took."""
    np.random.seed(seed)
    out = np.zeros(n); m = 0
    for i in range(n):
        lam = dens[i] / SR
        k = 0
        if lam < .2:
            if np.random.random() < lam: k = 1
        else:
            k = np.random.poisson(lam)
        for _ in range(k):
            out[i] += 1.0 if np.random.random() < .5 else -1.0
        m += k
    return out, m


def bp(x, lo, hi, order=2):
    sos = ss.butter(order, [lo, min(hi, SR * .47)], 'bandpass', fs=SR, output='sos'); return ss.sosfilt(sos, x, axis=-1)
def hp(x, f, order=2):
    return ss.sosfilt(ss.butter(order, f, 'highpass', fs=SR, output='sos'), x, axis=-1)
def lp(x, f, order=2):
    return ss.sosfilt(ss.butter(order, f, 'lowpass', fs=SR, output='sos'), x, axis=-1)


def shelf(x, f, gain_db, kind='high'):
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f / SR; c, s = np.cos(w), np.sin(w); al = s / 2 * np.sqrt(2); r = 2 * np.sqrt(A) * al
    if kind == 'high':
        b = [A * ((A + 1) + (A - 1) * c + r), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - r)]
        a = [(A + 1) - (A - 1) * c + r, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - r]
    else:
        b = [A * ((A + 1) - (A - 1) * c + r), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - r)]
        a = [(A + 1) + (A - 1) * c + r, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - r]
    return ss.lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=-1)


def peak(x, f, gain_db, q=1.0):
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f / SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
    return ss.lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=-1)


# ------------------------------------------------------------------ the bare click ("tock"), through a small wooden mouth
def tock(f1=700, f2=1130, bright=1.0, body=190., amp=1.0):
    n = int(.11 * SR); o = np.zeros(n + 4000)
    for f, bw, a in [(f1, 95, 1.0), (f2, 120, .62), (2560, 160, .30 * bright), (3300, 210, .20 * bright), (4300, 300, .12 * bright), (6900, 900, .10 * bright)]:
        add_ring(o, .001, a, f, bw, 0.0, .00012)
    add_ring(o, .001, .55, body, 34, 0.0, .0008)
    add_ring(o, .001, .30, body * 2.02, 60, 0.0, .0006)
    return o[:n] * amp


# ------------------------------------------------------------------ drums
def kick(f_end=48., punch=1.0, length=.34, tick=1.0):
    n = int((length + .12) * SR); t = np.arange(n) / SR
    f = f_end + (170 - f_end) * np.exp(-t / .021) * punch + 1100 * np.exp(-t / .0026) * punch
    ph = 2 * np.pi * np.cumsum(f) / SR
    hold = .055
    env = np.where(t < hold, 1, np.exp(-(t - hold) / (length * .30))) * (1 - np.exp(-t / .0006))
    x = np.tanh(1.75 * np.sin(ph) * env) / .94
    k = tock(900, 1700, 1.4, 160) * .22 * tick
    x[:len(k)] += k
    fade = np.minimum(1, (n - np.arange(n)) / (.02 * SR))
    return x * fade


def clap(seed=1):
    n = int(.42 * SR); t = np.arange(n) / SR
    d = np.zeros(n)
    for a, w in [(0, .0045), (.0105, .0045), (.0215, .005), (.034, .007)]:
        d += np.where(t >= a, np.exp(-(t - a) / w), 0) * 1.0
    d += np.where(t >= .036, np.exp(-(t - .036) / .052), 0) * .28
    out = []
    cnt = 0
    for s in (0, 1):
        c, m = cloud(n, 26000 * np.minimum(d, 1.0) + 1, seed * 7 + s); cnt += m
        c *= np.sqrt(np.minimum(d, 1.2))
        out.append(bp(c, 850, 5200) + .35 * bp(c, 1100, 1900))
    x = np.stack(out); x = .75 * x + .25 * x.mean(0, keepdims=True)
    return x / np.abs(x).max(), cnt


def hat(decay=.035, seed=1, lo=6500, metal=.6):
    n = int((decay * 7 + .02) * SR); t = np.arange(n) / SR
    env = np.exp(-t / decay) * (1 - np.exp(-t / .0004))
    c, m = cloud(n, 24000 * env ** .5 + 1, seed); c *= np.sqrt(env) * env ** .25
    x = hp(c, lo, 3)
    x /= np.abs(x).max()
    r = np.random.default_rng(5)
    fm = np.array([5230, 6121, 7433, 8309, 9577, 11200.]); g = ringbank(n, fm, np.ones(6), np.full(6, decay * 5.5), r.random(6) * 6.28)
    g = hp(g, lo * .8); g /= np.abs(g).max()
    x = x + metal * g * env ** .3
    return x / np.abs(x).max(), m


def shaker(dur=.10, seed=1, lo=4200, hi=11000):
    n = int(dur * 1.6 * SR); t = np.arange(n) / SR
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2 * np.exp(-t / (dur * .7))
    c, m = cloud(n, 16000 * env + 1, seed)
    x = bp(c, lo, hi, 2); return x / np.abs(x).max(), m


def marimba(f, amp=1.0, dec=.45, tick=.35):
    n = int((dec * 1.3 + .05) * SR)
    x = ringbank(n, np.array([f, f * 3.93, f * 9.4, f * 2.0]), np.array([1, .22, .06, .05]) * amp, np.array([dec, dec * .28, .06, dec * .5]), np.zeros(4))
    k = tock(1000, 1900, 1.2, 240) * tick * amp
    x[:len(k)] += k[:len(x)]
    return x


def string(f, amp=1.0, dec=2.2, bright=1.0, pos=.18, nmax=26):
    """a plucked string: one click, and the string answers at every whole-number multiple"""
    N = int(min(nmax, SR * .42 / f)); k = np.arange(1, N + 1)
    B = 1.2e-4
    fr = f * k * np.sqrt(1 + B * k * k)
    a = np.sin(np.pi * k * pos) / k ** (1.35 - .35 * bright) * np.exp(-((k - 1) / (9.0 * bright)) ** 1.0)
    d = dec / (1 + .10 * (k - 1) + .010 * (k - 1) ** 2) * (220 / max(f, 60)) ** .35
    x = ringbank(int(max(d) * SR * 1.05), fr, a * amp, d, np.zeros(N))
    na = int(.0012 * SR); x[:na] *= np.linspace(0, 1, na)
    return x


def glass(f, amp=1.0, dec=2.4):
    r = np.array([1, 2.0, 2.76, 5.40, 8.93]); a = np.array([1, .10, .32, .16, .05]); d = np.array([1, .7, .55, .25, .12]) * dec
    x = ringbank(int(dec * 1.05 * SR), f * r, a * amp, d, np.zeros(5))
    na = int(.0015 * SR); x[:na] *= np.linspace(0, 1, na)
    return x


# ------------------------------------------------------------------ bass: 40 to 60 clicks a second, softened
@njit(cache=True, fastmath=True)
def blsaw(ph):
    """the running total of a click train is a sawtooth (band-limited with a two-sample patch)"""
    out = np.zeros(len(ph))
    for i in range(1, len(ph)):
        p = ph[i] - np.floor(ph[i]); dt = ph[i] - ph[i - 1]
        if dt <= 0: dt = 1e-6
        v = 2 * p - 1
        if p < dt:
            u = p / dt; v -= u + u - u * u - 1
        elif p > 1 - dt:
            u = (p - 1) / dt; v -= u * u + u + u + 1
        out[i] = v
    return out


def bassline(notes, T, port=.02, cut=(150, 900), env_t=.16, res=.75, sub=.9, drive=1.5):
    """notes: (t, dur, hz, vel). one mono line of length T seconds"""
    n = int(T * SR); f = np.zeros(n); amp = np.zeros(n); fc = np.full(n, cut[0], float)
    notes = sorted(notes)
    last = notes[0][2]; f[:] = last
    for t, d, hz, v in notes:
        i = int(t * SR); j = min(n, int((t + d) * SR)); f[i:] = hz
        L = j - i
        if L <= 0: continue
        x = np.arange(n - i)[:L + int(.06 * SR)] / SR
        e = (1 - np.exp(-x / .004)) * np.where(x < d, 1, np.exp(-(x - d) / .018))
        amp[i:i + len(e)] = np.maximum(amp[i:i + len(e)] * np.exp(-x / .01), e * v)
        c = cut[0] + (cut[1] - cut[0]) * v * np.exp(-x / env_t)
        fc[i:i + len(c)] = c
    a = np.exp(-1 / (port * SR)); lf = ss.lfilter([1 - a], [1, -a], np.log(f), zi=[a * np.log(f[0])])[0]
    ph = np.cumsum(np.exp(lf)) / SR
    saw = .6 * blsaw(ph) + .4 * blsaw(ph * 1.0035 + .3)
    y = svf_lp(saw, fc, res, 2)
    y = np.tanh(drive * (y * 1.1 + sub * np.sin(2 * np.pi * ph)) * amp) / np.tanh(drive)
    return y


# ------------------------------------------------------------------ rooms: one click, and what comes back
def hall_ir(T60=5.2, pre=.022, seed=3, length=7.0, bright=1.0, onset=.045):
    n = int(length * SR); r = np.random.default_rng(seed); t = np.arange(n) / SR
    bands = [(30, 125, 1.15), (125, 250, 1.12), (250, 500, 1.05), (500, 1000, 1.0), (1000, 2000, .86), (2000, 4000, .64 * bright), (4000, 8000, .40 * bright), (8000, 16000, .24 * bright)]
    out = np.zeros((2, n))
    common = r.standard_normal(n)
    for lo, hi, m in bands:
        for c in (0, 1):
            w = r.standard_normal(n)
            if hi <= 250: w = .75 * common + .66 * w          # low end stays centred
            b = ss.sosfiltfilt(ss.butter(2, [lo, hi], 'bandpass', fs=SR, output='sos'), w)
            out[c] += b * 10 ** (-3 * t / (T60 * m))
    env = 1 - np.exp(-t / onset)
    out *= env
    for c in (0, 1):                                                 # first walls
        for k in range(16):
            d = .008 + .085 * r.random() ** 1.3
            i = int(d * SR); out[c, i:i + 3] += r.choice([-1, 1]) * .9 * np.exp(-d / .06)
    out = np.concatenate([np.zeros((2, int(pre * SR))), out], 1)
    out /= np.sqrt((out ** 2).sum(1).mean())
    return out


def string_ir(freqs, amps, T60, length=11.0, seed=8, onset=.012, spread=.35):
    """a room full of strings all tuned to one chord: any click makes it answer in that chord"""
    r = np.random.default_rng(seed); n = int(length * SR); out = np.zeros((2, n))
    for f, a, d in zip(freqs, amps, T60):
        for det in (-1, 1):
            f1 = f + det * spread * r.random(); a1 = a * (.6 + .8 * r.random()); p1 = r.random() * 6.28; w = min(1.0, max(0.0, (f - 150) / 500))
            for c in (0, 1):
                out[c] += ringbank(n, np.array([f1 + w * .2 * (r.random() - .5)]), np.array([a1 * (1 + w * .5 * (r.random() - .5))]), np.array([d]), np.array([p1 + w * 2.6 * (r.random() - .5)]))
    t = np.arange(n) / SR; out *= 1 - np.exp(-t / onset)
    out *= np.minimum(1, (length - t) / 1.0)
    out /= np.sqrt((out ** 2).sum(1).mean())
    return out


def conv(x, ir):
    y = np.stack([ss.oaconvolve(x[c if x.shape[0] == 2 else 0].astype(np.float32), ir[c].astype(np.float32))[:x.shape[1]] for c in (0, 1)])
    return y


@njit(cache=True, fastmath=True)
def comp_env(level_db, thr, ratio, atk, rel):
    g = np.zeros(len(level_db)); s = 0.0
    a = np.exp(-1 / (atk * SR)); r = np.exp(-1 / (rel * SR))
    for i in range(len(level_db)):
        over = max(0.0, level_db[i] - thr); tgt = -over * (1 - 1 / ratio)
        k = a if tgt < s else r
        s = k * s + (1 - k) * tgt
        g[i] = s
    return g


def compress(x, thr=-18, ratio=2.0, atk=.02, rel=.2, makeup=0.0, key=None):
    k = x if key is None else key
    e = np.sqrt(ss.lfilter([.0006], [1, -.9994], (k ** 2).mean(0)) + 1e-12)
    g = comp_env(20 * np.log10(e), thr, ratio, atk, rel)
    return x * 10 ** ((g + makeup) / 20)


@njit(cache=True, fastmath=True)
def lim_gain(pk, ceil, look, rel):
    n = len(pk); g = np.ones(n); r = np.exp(-1 / (rel * SR)); s = 1.0
    need = np.minimum(1.0, ceil / np.maximum(pk, 1e-9))
    # sliding minimum over the look-ahead
    dq = np.zeros(n, np.int64); h = 0; t = 0
    m = np.ones(n)
    for i in range(n + look):
        if i < n:
            while t > h and need[dq[t - 1]] >= need[i]: t -= 1
            dq[t] = i; t += 1
        j = i - look
        if j >= 0:
            while dq[h] < j: h += 1
            m[j] = need[dq[h]]
    for i in range(n):
        s = min(m[i], 1 - (1 - s) * r) if m[i] >= s else m[i]
        g[i] = s
    return g


def limiter(x, ceil_db=-1.0, look_ms=3.0, rel=.09):
    """true-peak limiter: peaks are read at 4x"""
    look = int(look_ms * .001 * SR)
    up = np.stack([np.abs(ss.resample_poly(x[c], 4, 1)).reshape(-1, 4).max(1) for c in (0, 1)]).max(0)[:x.shape[1]]
    g = lim_gain(up, 10 ** (ceil_db / 20), look, rel)
    w = np.hanning(look + 2)[1:-1]; w /= w.sum()
    g = np.minimum(np.convolve(np.pad(g, (look, 0), mode='edge'), w, 'valid')[:len(g)], 1)
    return x * g, g
