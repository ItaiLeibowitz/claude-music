#!/usr/bin/env python3
# REMIND ME  (Claude)
# A song with a short memory. It is a conversation of musical turns, and it can only hold its last six.
# Each turn is a phrase; older turns get quieter as they age; the seventh-oldest falls out of context.
# The first melody you hear is the first thing to be forgotten. Later the song tries to recall it and gets it
# fluently, plausibly wrong (in key, wrong notes). Then you remind it.
import numpy as np, soundfile as sf, json, os, time, subprocess
from numba import njit
from scipy.signal import oaconvolve, butter, sosfilt

T00 = time.time()
def log(*a): print(f'[{time.time()-T00:6.1f}s]', *a, flush=True)
ROOT = os.path.dirname(os.path.abspath(__file__)); OUT = ROOT + '/out'; ST = ROOT + '/stems'
SR = 48000; BPM = 88.0; BEAT = 60 / BPM; BAR = 4 * BEAT; CYC = 4 * BAR; TAIL = 4.0
WIN = 6; WEIGHTS = [1.0, 0.92, 0.82, 0.70, 0.55, 0.38]
R = np.random.default_rng(88)
def S(t): return int(round(t * SR))
def tv(n): return np.arange(n) / SR
def mf(m): return 440.0 * 2 ** ((m - 69) / 12)
def sos(k, f, o=2): return butter(o, f, k, fs=SR, output='sos')
def lp(x, f, o=2): return sosfilt(sos('low', f, o), x)
def hp(x, f, o=2): return sosfilt(sos('high', f, o), x)
def bp(x, lo, hi, o=2): return sosfilt(sos('band', [lo, hi], o), x)
def rms(x): return float(np.sqrt(np.mean(np.asarray(x) ** 2)) + 1e-12)
def fade(x, a=0.002, r=0.02):
    n = x.shape[-1]; e = np.ones(n); na = min(n, S(a)); nr = min(n, S(r))
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[n - nr:] *= np.linspace(1, 0, nr)
    return x * e
def panst(x, p):
    a = (np.clip(p, -1, 1) + 1) * np.pi / 4; return np.vstack([x * np.cos(a), x * np.sin(a)]) * 1.41421356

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
        dt = freq[i] / 48000.0; out[i] = 2.0 * ph - 1.0 - _blep(ph, dt); ph += dt
        if ph >= 1.0: ph -= 1.0
    return out
@njit(cache=True, fastmath=True)
def svf(x, fc, q, mode):
    n = x.shape[0]; y = np.empty(n); ic1 = 0.0; ic2 = 0.0; k = 1.0 / q
    for i in range(n):
        f = min(max(fc[i], 20.0), 20000.0); g = np.tan(np.pi * f / 48000.0)
        a1 = 1.0 / (1.0 + g * (g + k)); a2 = g * a1; a3 = g * a2
        v3 = x[i] - ic2; v1 = a1 * ic1 + a2 * v3; v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2.0 * v1 - ic1; ic2 = 2.0 * v2 - ic2
        y[i] = v2 if mode == 0 else (v1 if mode == 1 else x[i] - k * v1 - v2)
    return y
@njit(cache=True)
def karplus(f, n, bright, decay_s, seed):
    np.random.seed(seed); c = 0.5 * (1.0 - bright) + 0.04; D = 48000.0 / f - c; M = int(D) + 4
    buf = np.zeros(M); prev = 0.0
    for i in range(M):
        r = np.random.uniform(-1.0, 1.0); prev = prev + (0.25 + 0.7 * bright) * (r - prev); buf[i] = prev
    g = 10.0 ** (-3.0 / (f * decay_s)); out = np.zeros(n); w = 0; sprev = 0.0
    for i in range(n):
        rp = w - D
        if rp < 0: rp += M
        i0 = int(rp); fr = rp - i0; i1 = i0 + 1
        if i1 >= M: i1 -= M
        s = buf[i0] + (buf[i1] - buf[i0]) * fr; buf[w] = g * ((1.0 - c) * s + c * sprev); sprev = s; out[i] = s
        w += 1
        if w >= M: w = 0
    return out
@njit(cache=True)
def sliding_min(x, L):
    n = x.shape[0]; out = np.empty(n); dq = np.empty(n, np.int64); h = 0; t = 0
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
    L = int(SR * look_ms / 1000); p = np.maximum(np.abs(x[0]), np.abs(x[1])).astype(np.float64)
    req = np.where(p > ceil, ceil / np.maximum(p, 1e-9), 1.0); m = sliding_min(req, L); c = np.cumsum(np.concatenate([[0.0], m]))
    idx = np.arange(len(m)); lo = np.clip(idx - L, 0, len(m)); hi = np.clip(idx + L + 1, 0, len(m))
    g = release_smooth((c[hi] - c[lo]) / (hi - lo), np.exp(-1.0 / (SR * rel_ms / 1000))); return x * g

def make_ir(rt60, length, predelay=0.02, seed=1, bright=1.0):
    n = S(length); t = tv(n); r = np.random.default_rng(seed); ir = np.zeros((2, n))
    for ch in range(2):
        tot = np.zeros(n)
        for lo_, hi_, mul in [(25, 250, 1.15), (250, 1000, 1.0), (1000, 4000, 0.8), (4000, 11000, 0.55 * bright), (11000, 22000, 0.35 * bright)]:
            tot += sosfilt(sos('band', [lo_, hi_], 3), r.standard_normal(n)) * np.exp(-6.91 * t / (rt60 * mul))
        ir[ch] = np.concatenate([np.zeros(S(predelay)), tot])[:n]
    return ir / np.sqrt(np.sum(ir ** 2) / 2)
IR = make_ir(3.2, 4.0, 0.03, 5)

# ------------------------------------------------------------------ harmony: Bm9 | Gmaj9 | Dadd9/F# | Asus4 -> A
VOIC = [[59, 62, 66, 69, 73], [59, 62, 66, 69, 74], [57, 62, 64, 66, 69], [57, 62, 64, 69, 71]]
VOIC4B = [57, 61, 64, 69, 71]
ROOTS = [35, 31, 30, 33]
def chord_at(beat):
    b = int(beat // 4) % 4
    if b == 3 and beat % 4 >= 2: return VOIC4B
    return VOIC[b]

# ------------------------------------------------------------------ the words of the conversation, as notes (beat, dur, midi, vel[, wrong])
U1 = [(0, 1.5, 66, .9), (1.5, .5, 69, .85), (2, 2, 71, .95), (4, 1, 74, 1.0), (5, .5, 73, .9), (5.5, .5, 71, .85), (6, 2, 69, .9),
      (8, 1.5, 66, .9), (9.5, .5, 64, .8), (10, 1, 66, .85), (11, 1, 69, .9), (12, 3.2, 64, .9)]
A1 = [(2.5, .5, 74, .7), (3, .5, 76, .7), (3.5, .75, 78, .8), (6.5, .5, 81, .7), (7, 1, 78, .7), (11.5, .5, 76, .6), (13, .5, 73, .6), (13.5, .5, 74, .6), (14, 2, 76, .7)]
REC1 = [(0, 1.5, 66, .9), (1.5, .5, 69, .85), (2, 2, 71, .95), (4, 1, 74, 1.0), (5, .5, 71, .9, 1), (5.5, .5, 69, .85, 1), (6, 2, 67, .9, 1),
        (8, 1.5, 66, .9), (9.5, .5, 62, .8, 1), (10, 1, 64, .85, 1), (11, 1, 66, .9, 1), (12, 3.2, 62, .9, 1)]
REC2 = [(0, 1.5, 66, .9), (1.5, .5, 69, .85), (2, 2, 71, .95), (4, 1, 74, 1.0), (5, .5, 73, .9), (5.5, .5, 71, .85), (6, 2, 69, .9),
        (8, 1.5, 66, .9), (9.5, .5, 64, .8), (10, 1, 62, .85, 1), (11, 1, 64, .9, 1), (12, 3.2, 69, .9, 1)]
HARM = [(0, 1.5, 57, .8), (1.5, .5, 61, .75), (2, 2, 62, .85), (4, 1, 66, .9), (5, .5, 64, .8), (5.5, .5, 62, .75), (6, 2, 61, .8),
        (8, 1.5, 62, .8), (9.5, .5, 61, .7), (10, 1, 62, .75), (11, 1, 66, .8), (12, 3.2, 61, .8)]
U4 = [(0.5, 3.5, 69, .8), (4.5, 1.5, 74, .85), (6, 2, 78, .9), (8.5, 3.5, 76, .85), (12.5, 1.5, 73, .8), (14, 2, 69, .75)]
U7 = [(0, 1, 69, .8), (1, 1, 71, .8), (2, 1, 74, .85), (3, 1, 76, .9), (4, 3.5, 78, .9)]
FIN = [(0, 2, 74, .7), (2, 2, 76, .7), (4, 4, 78, .8), (8, 3, 76, .7), (11, 1, 74, .6), (12, 4, 73, .6)]
BASSN = [(0, 1.5, 35, .9), (1.5, .5, 47, .7), (2, 1.75, 35, .8), (4, 1.5, 31, .9), (5.5, .5, 43, .7), (6, 1.75, 31, .8),
         (8, 1.5, 30, .9), (9.5, .5, 42, .7), (10, 1.75, 30, .8), (12, 1.5, 33, .9), (13.5, .5, 45, .7), (14, 1.75, 33, .8)]
def arp_notes():
    out = []
    pat = [0, 1, 2, 3, 4, 3, 2, 1]
    for st in range(64):
        beat = st / 4; ch = chord_at(beat); m = ch[pat[st % 8] % len(ch)] + 12
        out.append((beat, .3, m, .55 + .45 * (1.0 if st % 4 == 0 else .6)))
    return out
def comp_notes():
    out = []
    for b in range(4):
        for (bt, du, v) in [(0, 1.2, .85), (1.5, 1.0, .7), (3, .8, .65)]:
            for m in chord_at(b * 4 + bt): out.append((b * 4 + bt, du, m, v))
    return out
def chop_notes():
    out = []
    for b in range(4):
        ch = chord_at(b * 4 + 1); hi = [m + 12 for m in ch if m + 12 <= 81] or [ch[-1]]
        for (bt, du, k) in [(0.5, .25, -1), (1.25, .25, -2), (2, .5, -1), (3, .25, -3), (3.5, .25, -2)]:
            out.append((b * 4 + bt, du, hi[k % len(hi)], .8))
    return out
def cascade_notes():
    out = []
    for b in range(4):
        ch = chord_at(b * 4); top = sorted({m + 24 for m in ch} | {m + 12 for m in ch}, reverse=True)
        for i, m in enumerate(top[:8]): out.append((b * 4 + 2 + i * 0.125, .4, m, .7 - i * .05))
        out.append((b * 4, 1.5, ch[-1] + 24, .6))
    return out

# ------------------------------------------------------------------ instruments
OOH, _ = sf.read(f'{ROOT}/vox/ooh.wav'); AAH, _ = sf.read(f'{ROOT}/vox/aah.wav')
def f0_lag(seg, fmin, fmax):
    seg = seg - seg.mean(); F_ = np.fft.rfft(seg, 2 * len(seg)); ac = np.fft.irfft(np.abs(F_) ** 2)[:len(seg)]
    lo = int(SR / fmax); hi = int(SR / fmin); return lo + int(np.argmax(ac[lo:hi]))
def grains(x, c, win, fmin, fmax):
    seg = hp(x, 90)[S(c - win / 2):S(c + win / 2)]; lag = f0_lag(seg, fmin, fmax)
    m = lag + int(np.argmax(seg[lag:2 * lag])); marks = [m]
    while marks[-1] + int(1.25 * lag) < len(seg) - lag - 1:
        a = marks[-1] + int(0.8 * lag); b = marks[-1] + int(1.2 * lag); marks.append(a + int(np.argmax(seg[a:b])))
    w = np.hanning(2 * lag); return [seg[k - lag:k + lag] * w for k in marks if k - lag >= 0 and k + lag <= len(seg)], lag
G_OOH = grains(OOH, 1.38, 0.16, 300, 700); G_AAH = grains(AAH, 1.13, 0.16, 200, 500)
log(f'ooh {SR/G_OOH[1]:.0f} Hz {len(G_OOH[0])} grains, aah {SR/G_AAH[1]:.0f} Hz {len(G_AAH[0])} grains')
def sing(G, fc, ac, seed):
    gr, lag = G; n = len(fc); out = np.zeros(n + 2 * lag + 4); r = np.random.default_rng(seed); t = float(lag); k = int(r.integers(len(gr))); d = 1
    while t < n:
        it = int(t); P = SR / fc[it]; i = it - lag
        if i >= 0 and ac[it] > 1e-5: out[i:i + 2 * lag] += gr[k] * (P / lag) * ac[it]
        t += P * (1 + r.normal(0, 0.003)); k += d
        if k >= len(gr) - 1 or k <= 0: d = -d
        k = min(max(k, 0), len(gr) - 1)
    return out[:n]
def curves(notes, n, glide=.09, vib=.007, att=.12, rel=.4, seed=0, legato_gap=.06):
    CR = 1000; tc = np.arange(0, n / SR + .01, 1 / CR); F = np.zeros_like(tc); A = np.zeros_like(tc); on = np.zeros_like(tc)
    r = np.random.default_rng(seed); prev_f = None; prev_end = -9
    for j, nt in enumerate(notes):
        b, du, m, v = nt[:4]; a = b * BEAT; e = a + du * BEAT; f = mf(m)
        m_ = (tc >= a) & (tc < e)
        if prev_f is not None and a - prev_end < legato_gap:
            gl = np.clip((tc[m_] - a) / glide, 0, 1); F[m_] = prev_f + (f - prev_f) * (gl * gl * (3 - 2 * gl))
            A[m_] = v
        else:
            F[m_] = f * (0.985 + 0.015 * np.clip((tc[m_] - a) / .07, 0, 1)); A[m_] = v * np.clip((tc[m_] - a) / att, 0, 1)
        on[m_] = np.clip((tc[m_] - a - .25) / .6, 0, 1)
        nxt = notes[j + 1][0] * BEAT if j + 1 < len(notes) else 1e9
        if nxt - e >= legato_gap:
            m2 = (tc >= e) & (tc < min(nxt, e + 3 * rel)); F[m2] = f; A[m2] = v * np.exp(-(tc[m2] - e) / (rel / 3))
        prev_f = f; prev_end = e
    first = notes[0][0] * BEAT; F[tc < first] = mf(notes[0][2])
    last = np.where(F > 0)[0]; F[F <= 0] = F[last[-1]] if len(last) else 440
    F = F * (1 + vib * on * np.sin(2 * np.pi * np.cumsum(np.full_like(tc, 5.3)) / CR + r.uniform(0, 6)))
    ts = tv(n); return np.interp(ts, tc, F), np.interp(ts, tc, A)
def vocalise(notes, G, seed, n):
    st = np.zeros((2, n))
    for vi, (det, pan, g) in enumerate([(0, 0.0, 1.0), (-6, -0.35, .55), (6, 0.35, .55)]):
        F, A = curves(notes, n, seed=seed + vi); st += panst(sing(G, F * 2 ** (det / 1200), A, seed + 7 * vi) * g, pan)
    return lp(st, 9500)
def bell(f, dur=2.4, bright=1.0, seed=0):
    r = np.random.default_rng(seed); n = S(dur); t = tv(n)
    idx = (1.2 * bright) * np.exp(-t / 0.5)
    s = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * 2 * f * t + r.uniform(0, 6))) * np.exp(-t / (dur / 3.2))
    s += 0.25 * np.sin(2 * np.pi * 4.007 * f * t) * np.exp(-t / 0.3)
    return fade(s * np.minimum(1, t / 0.002), 0, 0.1)
def rhodes(f, dur, v, seed=0):
    n = S(dur + 1.2); t = tv(n); r = np.random.default_rng(seed)
    idx = (0.9 + 1.6 * v) * np.exp(-t / 0.25)
    s = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t + r.uniform(0, 1)))
    s += 0.25 * np.sin(2 * np.pi * 14.0 * f * t) * np.exp(-t / 0.02) * v
    env = np.exp(-t / 2.2) * np.where(t < dur, 1.0, np.exp(-(t - dur) / 0.15)) * np.minimum(1, t / 0.003)
    trem = 1 + 0.12 * np.sin(2 * np.pi * 4.5 * t)
    return fade(s * env * trem * v, 0, 0.05)
def harp(f, v, seed):
    dec = float(np.clip(2.4 * (440 / f) ** .5, .8, 4)); n = S(min(dec * 1.3, 5)); s = karplus(f, n, .72, dec, seed)
    t = tv(n); s += .3 * np.sin(2 * np.pi * f * t) * np.exp(-t / (dec * .3)); return fade(s / (np.max(np.abs(s)) + 1e-9) * v, .0005, .05)
def flute(notes, n, seed=0):
    F, A = curves(notes, n, glide=.07, vib=.006, att=.09, rel=.3, seed=seed)
    ph = 2 * np.pi * np.cumsum(F) / SR; s = sum(a * np.sin((k + 1) * ph) for k, a in enumerate([1, .3, .12, .05, .02]))
    nz = R.standard_normal(n); br = svf(nz, F * 2.2, 0.9, 1) * .5 + bp(nz, 1800, 6000) * .25
    return lp(s * A + br * .38 * A ** 1.4, 7000)
def synth_lead(notes, n, seed=0):   # the assistant trying to recall: glassy, a little unsure
    F, A = curves(notes, n, glide=.05, vib=.004, att=.03, rel=.5, seed=seed)
    ph = 2 * np.pi * np.cumsum(F) / SR
    s = np.sin(ph + 1.4 * A * np.sin(2 * ph)) + .3 * np.sin(3 * ph)
    return lp(s * A, 6000)
def pad_sw(n, gain=1.0, cut=900, detune=(-9, -3, 3, 9), bright=False, att=1.2):
    L = np.zeros(n); Rr = np.zeros(n)
    for b in range(4):
        for half in (0, 1):
            if b < 3 and half == 1: continue
            beat0 = b * 4 + (2 if half else 0); beats = 4 if b < 3 else 2
            ch = chord_at(beat0); a = S(beat0 * BEAT); m = S((beat0 + beats) * BEAT + .4)
            for nn in ch:
                for k, d in enumerate(detune):
                    s = saw(np.full(m - a, mf(nn + (12 if bright else 0)) * 2 ** (d / 1200)), R.uniform())
                    if k % 2: Rr[a:m] += s
                    else: L[a:m] += s
    t = tv(n); env = np.clip(t / att, 0, 1)
    L = svf(L, np.full(n, cut), .7, 0) * env; Rr = svf(Rr, np.full(n, cut * 1.04), .7, 0) * env
    return np.vstack([L, Rr]) * gain
def kick(L=0.45, fe=48, fs=140, ft=0.03, at=0.22, dr=1.4):
    t = tv(S(L)); f = fe + (fs - fe) * np.exp(-t / ft)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / at) * np.minimum(1, t / 0.0008); return fade(np.tanh(s * dr) / np.tanh(dr), 0, .03)
def hat(L=.06, op=False):
    n = S(.3 if op else L); t = tv(n); return fade(hp(R.standard_normal(n), 7500, 4) * np.exp(-t / (.12 if op else .016)), 0, .005)
def snare(L=.3):
    n = S(L); t = tv(n); s = np.sin(2 * np.pi * 200 * t) * np.exp(-t / .05) + .7 * bp(R.standard_normal(n), 1500, 8000) * np.exp(-t / .08)
    return fade(np.tanh(1.3 * s), 0, .03)
def clap():
    n = S(.4); t = tv(n); nz = R.standard_normal(n); s = np.zeros(n)
    for d in (0, .011, .022):
        i = S(d); e = np.zeros(n); e[i:] = np.exp(-t[:n - i] / .006); s += nz * e
    s += nz * np.exp(-np.maximum(t - .022, 0) / .1) * .4 * (t > .022); return fade(bp(s, 900, 3500), 0, .04)
def tabla(bol, p=mf(62)):
    n = S(1.0); t = tv(n); s = np.zeros(n)
    if bol in ('na', 'dha'):
        for k, a, d in [(1, 1, .45), (2, .55, .3), (3, .4, .22), (4, .25, .15)]: s += a * np.sin(2 * np.pi * k * p * t + R.uniform(0, 6)) * np.exp(-t / d)
    if bol == 'tin':
        for k, a, d in [(2, .7, .08), (3, .5, .06)]: s += a * np.sin(2 * np.pi * k * p * t) * np.exp(-t / d)
    if bol in ('ge', 'dha'):
        f = mf(38) * (1 + 0.28 * (1 - np.exp(-t / 0.12))); s += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .42)
    s += bp(R.standard_normal(n), 2000, 7000) * np.exp(-t / .004) * .35
    return fade(s * np.minimum(1, t / .0006), 0, .05)
def bass_note(f, dur, v, sub808=False):
    n = S(dur + .1); t = tv(n)
    if sub808:
        fr = f * (1 + .5 * np.exp(-t / .03)); s = np.sin(2 * np.pi * np.cumsum(fr) / SR); env = np.exp(-t / 1.2) * (t < dur) + (t >= dur) * np.exp(-dur / 1.2) * np.exp(-(t - dur) / .02)
        return fade(np.tanh(1.8 * s * env) * v, .001, .02)
    s = np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t) + .15 * svf(saw(np.full(n, f), 0.0), 200 + 900 * np.exp(-t / .06), 1.0, 0)
    env = np.minimum(1, t / .005) * np.exp(-t / .5) * np.where(t < dur, 1, np.exp(-(t - dur) / .03))
    return fade(np.tanh(1.3 * s * env) * v, .001, .02)

# ------------------------------------------------------------------ each turn, rendered as one cycle + its tail
N = S(CYC + TAIL)
def put(buf, sig, beat, g=1.0, pan=0.0):
    st = panst(sig, pan) if sig.ndim == 1 else sig; i = S(beat * BEAT); m = min(st.shape[1], buf.shape[1] - i)
    if m > 0: buf[:, i:i + m] += st[:, :m] * g
def finish(dry, wet, target, pan=0.0, width=1.0):
    dry = np.asarray(dry, float)
    if dry.ndim == 1: dry = panst(dry, pan)
    rv = np.vstack([oaconvolve(dry[c] * wet, IR[c])[:N] for c in range(2)])
    st = dry + rv
    m = (st[0] + st[1]) / 2; s = (st[0] - st[1]) / 2 * width; st = np.vstack([m + s, m - s])
    act = st[:, :S(CYC)]; return st * (target / rms(act[:, np.abs(act).max(0) > 1e-4]))
def notes_to(buf, notes, fn, pan_fn=lambda m: 0.0, g=1.0):
    for k, nt in enumerate(notes):
        b, du, m, v = nt[:4]; put(buf, fn(mf(m), du * BEAT, v, k), b, g, pan_fn(m))

P = {}
log('rendering turns')
# system prompt: the one thing that never leaves the context
b = pad_sw(N, cut=650, detune=(-7, 0, 7)); P['SYS'] = finish(b, .4, .022)
P['SYS_END'] = finish(np.vstack([sum(saw(np.full(N, mf(m) * 2 ** (d / 1200)), R.uniform()) for m in [50, 57, 62, 66, 69, 76] for d in (-6, 6))] * 2)
                      * np.clip(tv(N) / 2, 0, 1) * np.exp(-tv(N) / 6), .5, .03)
P['SYS_END'] = np.vstack([svf(P['SYS_END'][c], np.full(N, 1200.), .7, 0) for c in range(2)]); P['SYS_END'] *= .03 / rms(P['SYS_END'][:, :S(8)])
# U1: the first thing you said (her voice, re-sung)
P['U1'] = finish(vocalise(U1, G_OOH, 11, N), .45, .07)
P['U11'] = finish(vocalise(U1[:3], G_OOH, 13, N), .55, .06)
# A1: an answer in bells
b = np.zeros((2, N)); notes_to(b, A1, lambda f, d, v, k: bell(f, 2.6, 1.0, k) * v, lambda m: (m - 76) / 10); P['A1'] = finish(b, .5, .045)
# U2: Rhodes comping
b = np.zeros((2, N)); notes_to(b, comp_notes(), lambda f, d, v, k: rhodes(f, d, v, k), lambda m: (m - 64) / 14); P['U2'] = finish(b, .3, .05)
# A2: bass and a soft kick
b = np.zeros((2, N)); notes_to(b, BASSN, lambda f, d, v, k: bass_note(f, d, v))
K = kick()
for beat in range(0, 16, 2): put(b, K, beat, .7)
P['A2'] = finish(b, .08, .07, width=.3)
# U3: the groove
b = np.zeros((2, N)); HT = [hat() for _ in range(6)]; SN = snare()
for st in range(64):
    beat = st / 4; sw = .03 if st % 2 else 0
    put(b, HT[st % 6], beat + sw, .35 * (1.0 if st % 4 == 2 else (.6 if st % 2 == 0 else .4)), .3)
    if st % 8 == 4: put(b, SN, beat, .45, -.05)
    if st % 4 == 2: put(b, bp(R.standard_normal(S(.08)), 4500, 10000) * np.exp(-tv(S(.08)) / .025), beat, .25, -.4)
P['U3'] = finish(b, .15, .045)
# A3: harp arpeggio
b = np.zeros((2, N)); notes_to(b, arp_notes(), lambda f, d, v, k: harp(f, v, 300 + k), lambda m: (m - 76) / 12); P['A3'] = finish(b, .35, .04)
# U4: flute counter-melody (your instrument)
P['U4'] = finish(flute(U4, N, 4), .4, .045, pan=.25)
# A4: strings
s4 = pad_sw(N, cut=2400, bright=True, att=3.5) * np.clip(tv(N) / CYC * 1.5, .3, 1); P['A4'] = finish(s4, .5, .045)
# U5: tabla
TB = {k: tabla(k) for k in ['na', 'tin', 'ge', 'dha']}
b = np.zeros((2, N))
for st, bol in enumerate((['dha', '.', 'tin', 'na', 'na', '.', 'ge', 'na', '.', 'tin', 'na', '.', 'ge', '.', 'tin', 'na'] * 4)):
    if bol != '.': put(b, TB[bol], st / 4 + (.02 if st % 2 else 0), .5 * (1 if st % 4 == 0 else .7), .25)
P['U5'] = finish(b, .2, .045)
# A5: 808 and a fuller kit
b = np.zeros((2, N)); CL = clap(); OH = hat(op=True)
for bt, du, m in [(0, 2.5, 35), (2.75, 1.25, 38), (4, 3, 31), (7, 1, 43), (8, 3, 30), (11, 1, 33), (12, 2, 33), (14, 2, 45)]:
    put(b, bass_note(mf(m), du * BEAT, .9, True), bt)
for bar in range(4):
    for bt in (0, .75, 2.5): put(b, K, bar * 4 + bt, .75)
    for bt in (1, 3): put(b, CL, bar * 4 + bt, .4)
    for bt in (.5, 1.5, 2.5, 3.5): put(b, OH, bar * 4 + bt, .12, .3)
P['A5'] = finish(b, .12, .07, width=.4)
# U6: vocal chops from her "aah"
b = np.zeros((2, N))
for k, (bt, du, m, v) in enumerate(chop_notes()):
    n = S(du * BEAT + .15); F = np.full(n, mf(m)); A = np.clip(tv(n) / .01, 0, 1) * np.clip((du * BEAT + .05 - tv(n)) / .05, 0, 1) * v
    put(b, sing(G_AAH, F, A, 50 + k), bt, 1.0, (k % 3 - 1) * .5)
P['U6'] = finish(b, .35, .045)
# A6: high bells cascading
b = np.zeros((2, N)); notes_to(b, cascade_notes(), lambda f, d, v, k: bell(f, 1.6, .7, 900 + k) * v, lambda m: np.sin(m) * .7); P['A6'] = finish(b, .55, .035)
# U7: "do you remember?" a question that does not resolve
b = np.zeros((2, N)); notes_to(b, U7, lambda f, d, v, k: rhodes(f, d, v, k), lambda m: .2)
for m in VOIC[0]: put(b, rhodes(mf(m), 3.5 * BEAT, .5), 0, .6)
for m in VOIC[1]: put(b, rhodes(mf(m), 3.5 * BEAT, .5), 4, .6)
P['U7'] = finish(b, .45, .05)
# A7, A8: trying to remember. fluent, in key, wrong
P['A7'] = finish(synth_lead(REC1, N, 7), .45, .05, pan=-.2)
P['A8'] = finish(synth_lead(REC2, N, 8), .45, .05, pan=-.2)
# A9: the answer, in harmony under your melody, with the bass coming home
b = np.zeros((2, N)); notes_to(b, HARM, lambda f, d, v, k: bell(f, 2.4, .8, 400 + k) * v * .8, lambda m: -.3)
b += pad_sw(N, cut=1800, bright=False, att=2.0) * .25
notes_to(b, BASSN, lambda f, d, v, k: bass_note(f, d, v) * .9)
for beat in range(0, 16, 2): put(b, K, beat, .6)
P['A9'] = finish(b, .3, .06)
# U10: the groove comes back, with tabla
P['U10'] = finish(P['U3'][:, :] * 0 + (P['U3'] / .045 * .6 + P['U5'] / .045 * .5), 0.0, .055)
# A10: everything I have
P['A10'] = finish(P['A3'] / .04 * .5 + P['A5'] / .07 * .7 + P['A4'] / .045 * .45, 0.0, .065)
# A11: the last word
b = np.zeros((2, N)); notes_to(b, FIN, lambda f, d, v, k: bell(f, 3.2, .8, 700 + k) * v, lambda m: -.15); P['A11'] = finish(b, .6, .05)
P['U8'] = np.zeros((2, N))   # you don't say anything
log('turns rendered')

# ------------------------------------------------------------------ the conversation
SCRIPT = ['U1', 'A1', 'U2', 'A2', 'U3', 'A3', 'U4', 'A4', 'U5', 'A5', 'U6', 'A6', 'U7', 'A7', 'U8', 'A8', 'U1', 'A9', 'U10', 'A10', 'U11', 'A11']
ROLE = {k: ('user' if k[0] == 'U' else 'assistant') for k in P}; ROLE['SYS'] = ROLE['SYS_END'] = 'system'
ncyc = 1 + len(SCRIPT) + 1
total = S(ncyc * CYC + 8.0)
mix = np.zeros((2, total))
def at(c): return S(c * CYC)
convo = []
for c in range(ncyc):
    if c == ncyc - 1:
        mix[:, at(c):at(c) + N] += P['SYS_END'][:, :total - at(c)]; break
    mix[:, at(c):at(c) + N] += P['SYS'] * 0.8
    if 1 <= c <= len(SCRIPT): convo.append(SCRIPT[c - 1])
    win = convo[-WIN:]
    for age, k in enumerate(reversed(win)):
        mix[:, at(c):at(c) + N] += P[k] * WEIGHTS[age] * (1.25 if (k == 'U1' and c == 17) else 1.0)
log('mixed')
import pyloudnorm as pyln
meter = pyln.Meter(SR); L0 = meter.integrated_loudness(mix.T); G = 10 ** ((-14.0 - L0) / 20)
mix = limiter(mix * G, 0.89)
log(f'LUFS {L0:.1f} -> {meter.integrated_loudness(mix.T):.1f}')
end = len(mix[0]); tail = np.where(np.abs(mix).max(0) > 1e-4)[0][-1] + S(.5); mix = mix[:, :min(end, tail)]
mix[:, -S(.5):] *= np.linspace(1, 0, S(.5))
sf.write(f'{OUT}/Remind Me.wav', mix.T.astype(np.float32), SR, subtype='PCM_24')
# stems for the live page, at the same loudness as the mix
os.makedirs(ST, exist_ok=True)
for k, v in P.items():
    if k == 'U8': continue
    sf.write(f'{ST}/{k}.wav', np.clip(v * G, -1, 1).T.astype(np.float32), SR)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{ST}/{k}.wav', '-codec:a', 'libmp3lame', '-b:a', '160k', f'{ROOT}/site/{k}.mp3'], check=True)
def notes_json(nl): return [[round(n[0], 3), round(n[1], 3), int(n[2]), round(float(n[3]), 2), int(n[4]) if len(n) > 4 else 0] for n in nl]
NOTES = {'U1': U1, 'U11': U1[:3], 'A1': A1, 'U2': comp_notes(), 'A2': BASSN, 'U3': [(s / 4, .1, 90 if s % 8 == 4 else 84, .5) for s in range(0, 64, 2)],
         'A3': arp_notes(), 'U4': U4, 'A4': [(b * 4, 4, m + 12, .6) for b in range(4) for m in VOIC[b][:3]], 'U5': [(s / 4, .1, 74 if s % 4 == 0 else 79, .6) for s in range(0, 64) if s % 16 in (0, 2, 3, 4, 6, 7, 9, 10, 12, 14, 15)],
         'A5': [(0, 2.5, 35, .9), (2.75, 1.25, 38, .8), (4, 3, 31, .9), (7, 1, 43, .8), (8, 3, 30, .9), (11, 1, 33, .8), (12, 2, 33, .9), (14, 2, 45, .8)],
         'U6': chop_notes(), 'A6': cascade_notes(), 'U7': U7, 'A7': REC1, 'A8': REC2, 'A9': HARM, 'U10': [(s / 4, .1, 84 if s % 8 != 4 else 90, .5) for s in range(0, 64, 2)],
         'A10': arp_notes(), 'A11': FIN, 'U8': []}
json.dump(dict(bpm=BPM, beat=BEAT, cycle=CYC, tail=TAIL, window=WIN, weights=WEIGHTS, script=SCRIPT, duration=round(len(mix[0]) / SR, 3),
               notes={k: notes_json(v) for k, v in NOTES.items()}, role={k: ROLE[k] for k in NOTES}),
          open(f'{ROOT}/site/score.json', 'w'), separators=(',', ':'))
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{OUT}/Remind Me.wav', '-codec:a', 'libmp3lame', '-b:a', '320k', f'{OUT}/Remind Me.mp3'], check=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{OUT}/Remind Me.wav', '-codec:a', 'libmp3lame', '-b:a', '192k', f'{ROOT}/site/remind.mp3'], check=True)
log('done', round(len(mix[0]) / SR, 1), 's')
