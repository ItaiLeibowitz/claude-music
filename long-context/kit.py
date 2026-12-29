# LONG CONTEXT instrument kit. Every sound is computed: oscillators, noise, filters, physical/modal models.
import numpy as np
from numba import njit
from functools import lru_cache
from dsp import saw, pulse, ladder, svf, onepole, lp, hp, bp, const, string, glide, time_since, modal
from core import SR, hz

R = np.random.default_rng(77)
def secs(n): return np.arange(n) / SR
def fade(x, a=0.001, r=0.005):
    n = len(x); t = secs(n)
    return x * np.clip(t / max(a, 1e-6), 0, 1) * np.clip((n / SR - t) / max(r, 1e-6), 0, 1)
def sat(x, d=1.5): return np.tanh(d * x) / np.tanh(d)

# ================================================================== KICKS
@lru_cache(maxsize=64)
def kick(kind='mt', root=55.0, var=0):
    """kinds: mt (melodic techno: round, warm), tk (techno: punchy, short, for the rumble), psy (tight, clicky, gone before the
    first bass 16th), big (festival: long, clicky), hard (distorted hard-techno), gab (gabber-ish: pitched distorted tail)"""
    r = np.random.default_rng(100 + var)
    P = dict(mt=(0.55, 210, 0.030, 0.26, 1.6, 0.8), tk=(0.45, 260, 0.022, 0.17, 2.2, 1.0), psy=(0.20, 420, 0.016, 0.085, 2.6, 1.3),
             big=(0.6, 300, 0.026, 0.30, 2.0, 1.2), hard=(0.42, 330, 0.020, 0.16, 6.0, 1.1), gab=(0.5, 380, 0.03, 0.30, 9.0, 1.0))[kind]
    L, f0, swp, dec, drive, clk = P
    n = int(L * SR); t = secs(n)
    f = root + (f0 - root) * np.exp(-t / swp) + 90 * np.exp(-t / 0.0035)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR + 0.15)
    amp = np.clip(t / 0.0007, 0, 1) * (0.7 * np.exp(-t / dec) + 0.3 * np.exp(-t / (dec * 0.25)))
    if kind == 'psy': amp *= np.clip((0.15 - t) / 0.025, 0, 1)
    dr = 1.0 + drive * np.exp(-t / 0.02) if kind not in ('hard', 'gab') else drive * np.ones(n)
    body = np.tanh(dr * body * amp) / np.tanh(dr if np.isscalar(dr) else dr.max())
    if kind in ('hard', 'gab'):
        body = lp(body, 3200 if kind == 'hard' else 2400, 2) * 1.3
        body = body * np.clip(amp / amp.max() * 1.6, 0, 1)
    click = bp(r.standard_normal(n), 1500, 9000) * np.exp(-t / 0.0028) * 0.32 * clk
    knock = np.sin(2 * np.pi * (2600 + 300 * var) * t) * np.exp(-t / 0.0035) * 0.10 * clk
    out = body + click + knock
    out = out * np.clip((L - t) / 0.02, 0, 1)
    return (out / np.abs(out).max() * 0.95).astype(np.float64)

def rumble(kick_samples, n, root, bpm, amount=1.0, dark=160.0, seed=3):
    """techno rumble: the kick through a long dark room, driven hard, low-passed, ducked so each kick punches through.
    kick_samples: local sample indices of kicks."""
    r = np.random.default_rng(seed)
    imp = np.zeros(n); ks = [k for k in kick_samples if 0 <= k < n]; imp[ks] = 1.0
    k = kick('tk', root)
    from scipy.signal import fftconvolve
    L = int(1.6 * SR); t = secs(L)
    ir = lp(r.standard_normal(L), 400, 2) * np.exp(-t / 0.35) * np.clip(t / 0.02, 0, 1)
    ir += 0.5 * np.sin(2 * np.pi * root * t) * np.exp(-t / 0.4) * np.clip(t / 0.03, 0, 1)      # tuned body
    ir /= np.sqrt((ir ** 2).sum())
    wet = fftconvolve(fftconvolve(imp, k)[:n], ir)[:n]
    wet = wet / (np.abs(wet).max() + 1e-9)
    wet = np.tanh(4.0 * wet)
    wet = lp(hp(wet, 32, 2), dark, 4)
    # duck: silent at each kick, swells back over ~ an eighth note
    beat = 60.0 / bpm; ts = time_since(imp)
    duck = np.clip(ts / (beat * 0.42), 0, 1) ** 1.6 * np.clip((beat - ts) / (beat * 0.08), 0, 1)
    return wet * duck * amount

# ================================================================== SNARES / CLAPS
@lru_cache(maxsize=16)
def clap(var=0, tight=1.0, room=0.13):
    r = np.random.default_rng(200 + var)
    n = int(0.5 * SR); out = np.zeros(n)
    taps = ((0, 0.006), (0.009 * tight, 0.006), (0.018 * tight, 0.007), (0.027 * tight, room))
    for k, (d, dec) in enumerate(taps):
        i = int(d * SR); m = n - i; t = secs(m)
        out[i:] += bp(r.standard_normal(m), 1000, 7000) * np.exp(-t / dec) * (1.0 if k < 3 else 0.85)
    t = secs(n); out += 0.2 * np.sin(2 * np.pi * 1200 * t) * np.exp(-t / 0.018)
    return out / np.abs(out).max() * 0.9

@lru_cache(maxsize=16)
def snare(var=0, tone=190.0, snap=1.0, dec=0.16):
    r = np.random.default_rng(300 + var)
    n = int(0.45 * SR); t = secs(n)
    f = tone * (1 + 0.6 * np.exp(-t / 0.012))
    body = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.45 * np.sin(2 * np.pi * np.cumsum(f * 1.62) / SR)) * np.exp(-t / 0.06)
    wires = bp(r.standard_normal(n), 1800, 9500) * np.exp(-t / dec) * snap
    out = body * 0.8 + wires * 0.9 + hp(r.standard_normal(n), 3000) * np.exp(-t / 0.004) * 0.5
    return fade(out / np.abs(out).max() * 0.9, 0.0003, 0.02)

@lru_cache(maxsize=8)
def rim(f0=1000.0, var=0):
    r = np.random.default_rng(400 + var)
    n = int(0.12 * SR); t = secs(n)
    out = modal([f0, f0 * 2.76, f0 * 5.4], [1, 0.45, 0.18], [0.03, 0.016, 0.008], n)
    out += hp(r.standard_normal(n), 2500) * np.exp(-t / 0.0018) * 0.5
    return out / np.abs(out).max() * 0.8

# ================================================================== METALS
HATF = (205.3, 304.4, 369.6, 522.7, 540.0, 800.0)
@lru_cache(maxsize=64)
def hat(kind='c', var=0):
    """c closed, o open, p pedal-ish short, ride, crash, tamb"""
    r = np.random.default_rng(500 + var)
    if kind in ('c', 'o', 'p'):
        dec, L, br = dict(c=(0.03, 0.14, 1.0), o=(0.22, 0.6, 1.1), p=(0.014, 0.08, 0.8))[kind]
        n = int(L * SR); t = secs(n)
        m = sum(np.sign(np.sin(2 * np.pi * f * 1.73 * t + r.uniform(0, 6.28))) for f in HATF)
        m = hp(bp(m, 7000, 15500, 2), 6500) * 0.25 + hp(r.standard_normal(n), 8000) * 0.45 * br
        env = np.exp(-t / dec) * np.clip(t / 0.0005, 0, 1)
        if kind == 'o': env = np.clip(t / 0.002, 0, 1) * (0.6 * np.exp(-t / 0.03) + 0.4 * np.exp(-t / dec))
        out = m * env
    elif kind == 'ride':
        n = int(1.6 * SR); t = secs(n)
        fs = [372.0, 528.0, 789.0, 1203.0, 1490.0, 2131.0, 3105.0, 4410.0, 5520.0, 6870.0]
        out = sum(np.sin(2 * np.pi * f * (1 + 0.002 * r.standard_normal()) * t + r.uniform(0, 6)) * np.exp(-t / (0.9 - 0.06 * i))
                  * (0.5 if i < 4 else 1.0) for i, f in enumerate(fs))
        out = hp(out, 2500) * 0.12 + hp(bp(r.standard_normal(n), 5000, 14000), 4500) * np.exp(-t / 0.35) * 0.35
        out += hp(r.standard_normal(n), 6000) * np.exp(-t / 0.006) * 0.4
        out *= np.clip(t / 0.0008, 0, 1)
    elif kind == 'crash':
        n = int(3.2 * SR); t = secs(n)
        out = hp(bp(r.standard_normal(n), 3000, 16000), 2500) * (0.65 * np.exp(-t / 1.1) + 0.35 * np.exp(-t / 0.15))
        out += sum(np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t / 0.9) for f in (431, 677, 1093, 1735, 2614, 3790)) * 0.015
        out *= np.clip(t / 0.002, 0, 1)
    elif kind == 'tamb':
        n = int(0.25 * SR); t = secs(n); out = np.zeros(n)
        for k in range(5):
            i = int(r.uniform(0, 0.012) * SR); m = n - i
            out[i:] += bp(r.standard_normal(m), 6000, 14000) * np.exp(-secs(m) / 0.05)
        out *= np.clip(t / 0.001, 0, 1)
    out = fade(out, 0.0003, 0.01)
    return out / np.abs(out).max() * 0.85

@lru_cache(maxsize=16)
def shaker(var=0, L=0.11):
    r = np.random.default_rng(600 + var)
    n = int(L * SR); t = secs(n)
    env = np.clip(t / 0.01, 0, 1) ** 2 * np.exp(-np.maximum(t - 0.01, 0) / 0.03)
    out = bp(r.standard_normal(n), 4000, 12500) * env
    return out / np.abs(out).max() * 0.7

@lru_cache(maxsize=8)
def cowbell(var=0):
    n = int(0.35 * SR); t = secs(n)
    out = (pulse(const(540.0, n), const(0.5, n), 0.0) + pulse(const(800.0, n), const(0.5, n), 0.3))
    out = bp(out, 500, 3500) * (0.7 * np.exp(-t / 0.02) + 0.3 * np.exp(-t / 0.12))
    return fade(out / np.abs(out).max() * 0.7)

# ================================================================== SKINS
MEMB = [(1.0, 1.0, 1.0), (1.52, 0.45, 0.55), (1.98, 0.32, 0.45), (2.44, 0.22, 0.35), (2.87, 0.15, 0.28), (3.32, 0.1, 0.22)]
@lru_cache(maxsize=64)
def conga(f0, kind='open', var=0):
    r = np.random.default_rng(700 + var)
    n = int(0.5 * SR); t = secs(n)
    dec = {'open': 0.2, 'slap': 0.06, 'mute': 0.03, 'bass': 0.15}[kind]
    bend = 1 + 0.04 * np.exp(-t / 0.014)
    out = np.zeros(n)
    for rr, a, d in MEMB:
        amp = a * (1.8 if kind == 'slap' and rr > 1.5 else 1.0)
        out += amp * np.sin(2 * np.pi * np.cumsum(f0 * rr * bend) / SR) * np.exp(-t / (dec * d))
    if kind == 'slap': out += bp(r.standard_normal(n), 1800, 7000) * np.exp(-t / 0.01) * 1.3
    else: out += bp(r.standard_normal(n), 900, 4000) * np.exp(-t / 0.0035) * 0.5
    if kind == 'bass': out = lp(out, 900)
    out = out * np.clip(t / 0.0006, 0, 1)
    return out / np.abs(out).max() * 0.8

@lru_cache(maxsize=32)
def tom(f0, dec=0.3, var=0):
    r = np.random.default_rng(800 + var)
    n = int(1.0 * SR); t = secs(n)
    f = f0 * (1 + 0.5 * np.exp(-t / 0.05))
    out = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / dec)
    out += 0.3 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR) * np.exp(-t / (dec * 0.4))
    out += bp(r.standard_normal(n), 400, 3000) * np.exp(-t / 0.006) * 0.35
    out = np.tanh(1.5 * out * np.clip(t / 0.0007, 0, 1))
    return fade(out / np.abs(out).max() * 0.85, 0.0005, 0.05)

# ================================================================== MONO SYNTH (bass, acid, psy, leads)
@njit(cache=True)
def _glide_var(tgt, g):
    n = tgt.shape[0]; out = np.empty(n); acc = tgt[0]
    for k in range(n):
        acc = tgt[k] + (acc - tgt[k]) * g[k]; out[k] = acc
    return out

def mono_line(tr, notes, wave='saw', cutoff=600.0, res=2.0, env_oct=3.0, env_dec=0.12, acc_oct=1.5, drive=1.5,
              amp=(0.002, 0.2, 0.7, 0.02), glide_t=0.045, sub=0.0, det=0.0, pw=0.5, cut_curve=None, res_curve=None,
              vib=0.0, octave=0, span=None, fm=0.0, fm_ratio=1.0, fm_dec=0.05, tail=0.4, hp_hz=0.0, keytrack=0.0):
    """notes: list of (pos_on, pos_off, midi, vel, accent, slide). Positions are local bars. Returns (signal, start_sample).
    slide=True means this note glides in from the previous one and the envelopes don't retrigger (303 style).
    cut_curve: optional per-track automation (array over the whole track) multiplying the cutoff."""
    if not notes: return np.zeros(1), 0
    notes = sorted(notes, key=lambda x: x[0])
    i0 = max(0, tr.s(notes[0][0]) - 64); i1 = min(tr.n, tr.s(notes[-1][1]) + int(tail * SR))
    n = i1 - i0
    if n <= 0: return np.zeros(1), 0
    tgt = np.zeros(n); gate = np.zeros(n); onset = np.zeros(n); acc = np.zeros(n); vel = np.zeros(n); g = np.zeros(n)
    gk = np.exp(-1.0 / (glide_t * SR))
    prev_end = -1
    for k, (a, z, m, v, ac, sl) in enumerate(notes):
        ia = tr.s(a) - i0; iz = min(n, tr.s(z) - i0)
        if ia >= n: break
        tgt[ia:] = np.log2(hz(m + 12 * octave)); vel[ia:] = v; acc[ia:] = 1.0 if ac else 0.0
        gate[ia:iz] = 1.0
        if sl and k > 0:
            gate[max(0, prev_end):ia] = 1.0              # legato: previous gate held into this note
            g[ia:min(n, ia + int(glide_t * SR * 5))] = gk
        else:
            onset[ia] = 1.0
        prev_end = iz
    lf = _glide_var(tgt, g)
    f = 2 ** lf
    ts = time_since(onset)
    if vib: f = f * (1 + vib * np.sin(2 * np.pi * 5.2 * secs(n)) * np.clip((ts - 0.25) / 0.4, 0, 1))
    # oscillator
    if fm > 0:
        I = fm * (0.3 + np.exp(-ts / fm_dec) * (1 + acc))
        x = np.sin(2 * np.pi * np.cumsum(f) / SR + I * np.sin(2 * np.pi * np.cumsum(f * fm_ratio) / SR))
        x = x + 0.4 * saw(f, 0.1)
    elif wave == 'saw':
        x = saw(f, R.random())
        if det: x = 0.6 * x + 0.6 * saw(f * (1 + det), R.random())
    elif wave == 'sq':
        x = pulse(f, const(pw, n), R.random())
        if det: x = 0.6 * x + 0.6 * pulse(f * (1 + det), const(pw, n), R.random())
    else:   # 'mix'
        x = 0.7 * saw(f, R.random()) + 0.5 * pulse(f * (1 + det), const(pw, n), R.random())
    # filter
    a_t, d_t, s_l, r_t = amp
    fenv = np.exp(-ts / (env_dec * (1 - 0.45 * acc)))
    oct_ = env_oct * fenv * (0.6 + 0.4 * vel) + acc_oct * acc * fenv
    base = cutoff * (1 if cut_curve is None else cut_curve[i0:i1])
    fc = base * 2 ** oct_ * (f / 110.0) ** keytrack
    k = res if res_curve is None else res_curve[i0:i1]
    kk = np.full(n, float(k)) if np.isscalar(k) else k
    y = _ladder_k(x, np.minimum(fc, 18000.0), kk, drive)
    # amp
    gs = onepole(gate, const(1.0 / (2 * np.pi * max(a_t, 0.0005)), n))
    rel = onepole(gate, const(1.0 / (2 * np.pi * max(r_t, 0.001)), n))
    env = np.where(gate > 0, gs, rel) * (s_l + (1 - s_l) * np.exp(-ts / max(d_t, 1e-3)))
    out = y * env * (0.55 + 0.45 * vel) * (1 + 0.35 * acc)
    if sub: out = out + sub * np.sin(2 * np.pi * np.cumsum(f / 2 if sub < 0 else f) / SR) * env * np.sign(sub) ** 2
    if hp_hz: out = hp(out, hp_hz)
    return out, i0

@njit(cache=True)
def _ladder_k(x, fc, kk, drive):
    n = x.shape[0]; y = np.empty(n)
    s1 = 0.0; s2 = 0.0; s3 = 0.0; s4 = 0.0
    for i in range(n):
        f = fc[i]
        if f > 0.45 * SR: f = 0.45 * SR
        if f < 10.0: f = 10.0
        k = kk[i]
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

def place_line(tr, bus, notes, pan=0.0, gain=1.0, **kw):
    sig, i0 = mono_line(tr, notes, **kw)
    tr.add(bus, sig, 0, gain=gain, pan=pan, at_sample=i0)

# ================================================================== POLY VOICES
def supersaw(m, dur, vel=1.0, voices=7, spread=0.012, cutoff=5200.0, att=0.004, rel=0.25, dec=0.6, sus=0.75, env_oct=1.2,
             res=0.5, octave_sub=0.35, bend_from=None, scoop=0.0, vib=0.0):
    """stereo supersaw note -> (2, n)"""
    f = hz(m); n = int((dur + rel + 0.05) * SR); t = secs(n)
    fr = np.full(n, f)
    if bend_from is not None: fr = f * 2 ** ((bend_from - m) / 12 * np.exp(-t / 0.035))
    elif scoop: fr = f * 2 ** (-scoop / 12 * np.exp(-t / 0.04))
    if vib: fr = fr * (1 + vib * np.sin(2 * np.pi * 5.4 * t) * np.clip((t - 0.3) / 0.5, 0, 1))
    dets = np.linspace(-spread, spread, voices)
    Lc = np.zeros(n); Rc = np.zeros(n)
    for i, d in enumerate(dets):
        v = saw(fr * (1 + d), R.random())
        w = 1.0 - 0.35 * abs(d) / spread
        if i % 2 == 0: Lc += v * w; Rc += v * w * 0.55
        else: Rc += v * w; Lc += v * w * 0.55
    if octave_sub:
        s = saw(fr * 0.5, 0.2) * octave_sub; Lc += s; Rc += s
    env = np.where(t < dur, np.clip(t / att, 0, 1) * (sus + (1 - sus) * np.exp(-t / dec)), 0.0)
    endl = (sus + (1 - sus) * np.exp(-dur / dec)) if dur > 0 else 0
    env = np.where(t >= dur, endl * np.exp(-(t - dur) / max(rel / 3, 1e-3)), env)
    fc = cutoff * 2 ** (env_oct * np.exp(-t / 0.15)) * (0.7 + 0.3 * vel)
    out = np.stack([svf(Lc, np.minimum(fc, 18000), 0.7 + res, 0), svf(Rc, np.minimum(fc, 18000), 0.7 + res, 0)])
    return out * env * vel / voices * 1.6

def pluck(m, dur, vel=1.0, cutoff=1800.0, env_oct=2.5, dec=0.18, res=1.6, wave='saw', tail=0.15):
    f = hz(m); n = int((dur + tail) * SR); t = secs(n)
    x = saw(const(f * 1.003, n), R.random()) + 0.7 * saw(const(f * 0.997, n), R.random()) if wave == 'saw' else \
        pulse(const(f, n), const(0.32, n), R.random()) + 0.5 * saw(const(f * 1.004, n), R.random())
    fc = cutoff * 2 ** (env_oct * np.exp(-t / dec) * (0.5 + 0.5 * vel))
    y = ladder(x, np.minimum(fc, 18000), res, 1.3)
    env = np.clip(t / 0.0015, 0, 1) * np.exp(-t / (dec * 2.2)) * np.clip((dur + tail - t) / 0.03, 0, 1)
    return y * env * vel * 0.4

def stab(notes, dur, vel=1.0, cutoff=900.0, env_oct=2.8, dec=0.09, res=1.2, det=0.007, tail=0.12):
    """chord stab (dub-techno / rave)"""
    n = int((dur + tail) * SR); t = secs(n); x = np.zeros(n)
    for m in notes:
        f = hz(m)
        x += saw(const(f * (1 + det), n), R.random()) + saw(const(f * (1 - det), n), R.random())
    x /= len(notes)
    fc = cutoff * 2 ** (env_oct * np.exp(-t / dec) * (0.5 + 0.5 * vel))
    y = ladder(x, np.minimum(fc, 18000), res, 1.6)
    env = np.clip(t / 0.002, 0, 1) * np.exp(-t / (dec * 3)) * np.clip((dur + tail - t) / 0.03, 0, 1)
    return y * env * vel * 0.55

def fm_bell(m, dur, vel=0.8, decay=2.0, ratio=3.5, index=2.2, bright=1.0):
    f = hz(m); n = int((dur + decay * 1.6) * SR); t = secs(n)
    I = index * bright * np.exp(-t / (decay * 0.25)) + 0.15
    out = np.sin(2 * np.pi * f * t + I * np.sin(2 * np.pi * f * ratio * t))
    out += 0.25 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t / (decay * 0.4))
    env = np.clip(t / 0.0015, 0, 1) * np.exp(-t / decay)
    return out * env * vel * 0.3

def keys(m, dur, vel=0.7):
    """soft FM e-piano"""
    f = hz(m); n = int((dur + 1.2) * SR); t = secs(n)
    I = (0.5 + 1.4 * vel) * np.exp(-t / 0.45) + 0.2
    body = np.sin(2 * np.pi * f * t + I * np.sin(2 * np.pi * f * t))
    tine = np.sin(2 * np.pi * min(f * 14, 0.4 * SR) * t) * np.exp(-t / 0.025) * 0.1 * vel
    env = np.clip(t / 0.002, 0, 1) * np.exp(-t / 1.6) * np.where(t < dur, 1.0, np.exp(-(t - dur) / 0.3))
    return (body + tine) * env * 0.25

def pad(notes, dur, cutoff=1400.0, att=0.8, rel=1.5, det=0.007, res=0.4, bright_lfo=0.0, voices=3):
    """warm stereo saw pad, (2, n)"""
    n = int((dur + rel) * SR); t = secs(n); Lc = np.zeros(n); Rc = np.zeros(n)
    for m in notes:
        for j, d in enumerate(np.linspace(-det, det, voices)):
            v = saw(const(hz(m) * (1 + d), n), R.random())
            if j % 2 == 0: Lc += v
            else: Rc += v
            if voices % 2 == 1 and j == voices // 2: Lc += 0.5 * v; Rc += 0.5 * v
    fc = cutoff * (1 + bright_lfo * np.sin(2 * np.pi * 0.1 * t)) * np.ones(n)
    env = np.where(t < dur, 1 - np.exp(-t / (att / 3)), 0.0)
    endl = 1 - np.exp(-dur / (att / 3))
    env = np.where(t >= dur, endl * np.exp(-(t - dur) / (rel / 4)), env)
    y = np.stack([ladder(Lc, fc, res, 1.0), ladder(Rc, fc, res, 1.0)])
    return y * env / (len(notes) * voices) * 1.4

# ================================================================== VOICE (formant synthesis)
VOW = {  # F1, F2, F3, F4 (Hz) and bandwidths, roughly a female/alto voice
    'a': ((800, 1150, 2800, 3500), (80, 90, 120, 130), (1.0, 0.5, 0.25, 0.1)),
    'o': ((450, 800, 2830, 3500), (70, 80, 100, 130), (1.0, 0.35, 0.1, 0.05)),
    'u': ((325, 700, 2700, 3800), (50, 60, 170, 180), (1.0, 0.15, 0.03, 0.02)),
    'e': ((400, 1900, 2600, 3500), (60, 80, 120, 150), (1.0, 0.25, 0.3, 0.1)),
    'i': ((290, 2300, 3000, 3700), (40, 90, 100, 120), (1.0, 0.18, 0.3, 0.15)),
    'ae': ((660, 1700, 2400, 3500), (80, 90, 120, 130), (1.0, 0.45, 0.25, 0.1)),
}
def voice(m, dur, vowels='a', vel=1.0, vib=0.012, breath=0.06, att=0.03, rel=0.18, scoop=0.6, formant_shift=1.0,
          onset_h=False, seed=0):
    """sung vowel(s); `vowels` like 'a', 'oa', 'ei'; formants glide through them over the note. Returns mono."""
    r = np.random.default_rng(900 + seed)
    f0 = hz(m); n = int((dur + rel + 0.05) * SR); t = secs(n)
    jit = 1 + 0.003 * lp(r.standard_normal(n), 6, 1) * 20
    fr = f0 * 2 ** (-scoop / 12 * np.exp(-t / 0.05)) * (1 + vib * np.sin(2 * np.pi * 5.3 * t + r.uniform(0, 6)) * np.clip((t - 0.15) / 0.3, 0, 1)) * jit
    src = saw(fr, r.random())
    src = lp(src, 2500, 1) + 0.25 * hp(src, 2500, 1)        # glottal tilt
    src += breath * bp(r.standard_normal(n), 1500, 6000)
    # formant trajectory
    vs = list(vowels) if vowels not in VOW else [vowels]
    pts = np.linspace(0, 1, len(vs)) * min(dur, 0.6 * dur + 0.12)
    out = np.zeros(n)
    for j in range(4):
        F = np.interp(t, pts, [VOW[v][0][j] for v in vs]) * formant_shift
        B = np.interp(t, pts, [VOW[v][1][j] for v in vs])
        A = np.interp(t, pts, [VOW[v][2][j] for v in vs])
        q = F / B
        out += svf(src, F, float(np.median(q)), 1) * A
    env = np.where(t < dur, np.clip(t / att, 0, 1), 0.0)
    env = np.where(t >= dur, np.exp(-(t - dur) / max(rel / 3, 1e-3)), env)
    if onset_h:
        hn = int(0.06 * SR); h = bp(r.standard_normal(hn), 1200, 5000) * np.linspace(0, 1, hn) ** 2 * 0.3
        out = np.concatenate([h, out])
        env = np.concatenate([np.ones(hn), env])
    y = out * env * vel
    return y / (np.abs(y).max() + 1e-9) * 0.7 * vel

def choir(notes, dur, vowels='a', vel=1.0, voices=3, att=0.4, rel=1.0, seed=0):
    """stereo choir pad from several detuned voices per note"""
    n = int((dur + rel + 0.05) * SR) + int(0.06 * SR); out = np.zeros((2, n))
    for i, m in enumerate(notes):
        for j in range(voices):
            v = voice(m + (0.08 * (j - (voices - 1) / 2)), dur, vowels, vel, vib=0.01 + 0.004 * j, breath=0.08, att=att, rel=rel,
                      scoop=0.0, seed=seed * 31 + i * 7 + j)
            p = -0.7 + 1.4 * ((i * voices + j) % 5) / 4
            out[0, :len(v)] += v * np.cos((p + 1) * np.pi / 4); out[1, :len(v)] += v * np.sin((p + 1) * np.pi / 4)
    return out / (len(notes) * voices) ** 0.6

# ================================================================== FX
def riser(dur, start=300.0, end=9000.0, pitch=True, m0=None, octaves=3.0, noise=1.0, curve=2.0):
    """noise sweep up (+ optional pitched saw sweep). Stereo."""
    n = int(dur * SR); t = secs(n); u = t / dur
    fc = start * (end / start) ** (u ** curve)
    x = R.standard_normal((2, n))
    y = np.stack([svf(x[0], fc, 2.5, 1), svf(x[1], fc * 1.03, 2.5, 1)]) * noise * 0.5
    if pitch and m0 is not None:
        f = hz(m0) * 2 ** (octaves * u ** curve)
        s = saw(f, 0.0) + saw(f * 1.006, 0.5)
        s = svf(s, np.minimum(f * 6, 16000), 1.0, 0) * 0.25
        y += np.stack([s, s])
    return y * (u ** 1.5)[None, :]

def downlifter(dur, start=8000.0, end=150.0):
    n = int(dur * SR); t = secs(n); u = t / dur
    fc = start * (end / start) ** (u ** 0.6)
    x = R.standard_normal((2, n))
    y = np.stack([svf(x[0], fc, 2.0, 1), svf(x[1], fc * 0.97, 2.0, 1)]) * 0.5
    return y * np.exp(-u * 3)[None, :] * np.clip(t / 0.005, 0, 1)

def impact(root=55.0, dur=3.0, noise=0.25):
    n = int(dur * SR); t = secs(n)
    sub = np.sin(2 * np.pi * np.cumsum(root * (1 + 1.8 * np.exp(-t / 0.07))) / SR) * np.exp(-t / 0.7)
    nz = lp(hp(R.standard_normal(n), 300), 9000) * np.exp(-t / 0.45) * noise
    return fade(sub + nz, 0.0008, 0.2)

def zap(f_from=4000.0, f_to=80.0, dur=0.25):
    n = int(dur * SR); t = secs(n)
    f = f_to + (f_from - f_to) * np.exp(-t / (dur / 5))
    return fade(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (dur / 2)), 0.0005, 0.02) * 0.5

def reverse_crash(dur=2.0):
    c = hat('crash', 1)
    n = int(dur * SR); x = c[:n][::-1] if len(c) >= n else np.concatenate([np.zeros(n - len(c)), c[::-1]])
    return x * np.linspace(0, 1, n) ** 0.5
