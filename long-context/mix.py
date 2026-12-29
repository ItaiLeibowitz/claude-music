# Track-level mixing: bus processing -> five group stems (kick, low, drums, music, fx) that the DJ assembler blends.
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from pedalboard import Pedalboard, Compressor, PeakFilter, HighShelfFilter, LowShelfFilter, Distortion
from core import SR, db
from dsp import time_since, svf

def lp(x, f, o=2): return sosfilt(butter(o, min(f, 20000) / (SR / 2), output='sos'), x, axis=-1)
def hp(x, f, o=2): return sosfilt(butter(o, f / (SR / 2), 'high', output='sos'), x, axis=-1)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo / (SR / 2), min(hi, 20000) / (SR / 2)], 'band', output='sos'), x, axis=-1)
def pb(x, *plugins):
    return Pedalboard(list(plugins))(np.ascontiguousarray(x, dtype=np.float32), SR)

_rng = np.random.default_rng(11)
def make_ir(t60, pre, L, er=(), seed=0):
    r = np.random.default_rng(seed)
    n = int(L * SR); t = np.arange(n) / SR; ir = np.zeros((2, n))
    for c in range(2):
        for (lo, hi), T in zip([(30, 250), (250, 2000), (2000, 7000), (7000, 16000)], t60):
            ir[c] += bp(r.standard_normal(n), lo, hi, 2) * np.exp(-6.9 * t / T)
        ir[c] *= np.clip(t / 0.012, 0, 1)
        for d, g in er: ir[c, int((d + 0.003 * c) * SR)] += g * (1 if c == 0 else -1) ** int(d * 1000)
    ir /= np.sqrt((ir ** 2).sum(1, keepdims=True))
    return np.concatenate([np.zeros((2, int(pre * SR))), ir], 1).astype(np.float32)
IRS = {}
def ir(name):
    if name not in IRS:
        IRS[name] = dict(
            plate=lambda: make_ir((1.3, 1.5, 1.1, 0.6), 0.015, 2.2, seed=1),
            hall=lambda: make_ir((4.2, 3.8, 2.6, 1.3), 0.035, 6.0, er=((0.011, 0.5), (0.019, 0.35), (0.027, 0.3), (0.041, 0.2)), seed=2),
            room=lambda: make_ir((0.7, 0.6, 0.45, 0.3), 0.006, 1.0, er=((0.004, 0.5), (0.009, 0.3)), seed=3),
            space=lambda: make_ir((8.0, 7.5, 5.0, 2.5), 0.06, 11.0, seed=4))[name]()
    return IRS[name]

def conv(x, name):
    h = ir(name); m = x.mean(0) if x.ndim == 2 else x
    n = m.shape[-1]
    return np.stack([fftconvolve(m, h[0])[:n], fftconvolve(m, h[1])[:n]]).astype(np.float32)

def pingpong(x, delay_s, fb=0.4, taps=6, lo=250, hi=5500):
    m = x.mean(0) if x.ndim == 2 else x; n = m.shape[-1]
    d = int(delay_s * SR); out = np.zeros((2, n), np.float32); src = lp(hp(m, lo), hi)
    for k in range(1, taps + 1):
        if d * k >= n: break
        out[k % 2, d * k:] += (src[:n - d * k] * fb ** k).astype(np.float32)
    return out

def widen(x, amt, base_ms=9.0, depth_ms=2.0, rates=(0.29, 0.41)):
    m = x.mean(0) if x.ndim == 2 else x; n = m.shape[-1]
    idx = np.arange(n, dtype=np.float64); t = idx / SR; outs = []
    for r, ph in zip(rates, (0.0, 1.9)):
        d = (base_ms + depth_ms * np.sin(2 * np.pi * r * t + ph)) * SR / 1000
        outs.append(np.interp(idx - d, idx, m, left=0.0))
    side = hp((outs[0] - outs[1]) / 2, 200)
    if x.ndim == 2:
        mid = x.mean(0); s0 = (x[0] - x[1]) / 2
        return np.stack([mid + s0 + amt * side, mid - s0 - amt * side]).astype(np.float32)
    return np.stack([m + amt * side, m - amt * side]).astype(np.float32)

def sc_env(tr, depth=0.7, rel_beats=0.45, curve=1.8):
    """sidechain gain curve from the track's kick hits: 1 - depth at each kick, back to 1 over rel_beats"""
    imp = np.zeros(tr.n); k = [i for i in tr.kicks if 0 <= i < tr.n]; imp[k] = 1
    ts = time_since(imp)
    first = min(k) if k else tr.n
    ts[:first] = 99.0
    rel = rel_beats * tr.beat(tr.bars / 2)
    g = 1 - depth * (1 - np.clip(ts / rel, 0, 1)) ** curve
    att = np.clip(ts / 0.003, 0, 1)            # 3 ms fade into the duck (no click)
    return (1 - (1 - g) * att).astype(np.float32)

TARGETS = dict(kick=-15.0, low=-17.5, drums=-19.5, music=-15.5, fx=-23.0)
def mixdown(tr, spec, verb_ducks=0.35):
    """spec: {bus: dict(group, gain, hp, lp, eq=[(f,g,q)], shelf=[('hi'|'lo', f, g)], comp=(thr,ratio,att,rel), dist=drive_db,
    duck=depth, duck_rel=beats, verb=(name, send), delay=(beats, fb, send), width=amt)}. Returns {group: (2,n) float32}"""
    G = {g: np.zeros((2, tr.n), np.float32) for g in ('kick', 'low', 'drums', 'music', 'fx')}
    sends = {}
    delays = []
    duck_cache = {}
    for name, x in tr.bus.items():
        s = spec.get(name, {})
        y = x.astype(np.float32)
        if s.get('hp'): y = hp(y, s['hp'], s.get('hp_order', 2)).astype(np.float32)
        if s.get('lp'): y = lp(y, s['lp'], 2).astype(np.float32)
        for key, mode in (('lpc', 0), ('hpc', 2)):
            if s.get(key):
                fc = tr.curve(s[key]); q = s.get(key + '_q', 0.75)
                y = np.stack([svf(y[c].astype(np.float64), fc, q, mode) for c in range(2)]).astype(np.float32)
        plugs = [PeakFilter(f, g, q) for f, g, q in s.get('eq', [])]
        for kind, f, g in s.get('shelf', []):
            plugs.append(HighShelfFilter(f, g, 0.7) if kind == 'hi' else LowShelfFilter(f, g, 0.7))
        if s.get('dist'): plugs.append(Distortion(s['dist']))
        if s.get('comp'): plugs.append(Compressor(*s['comp']))
        if plugs:
            pre = np.sqrt((y.astype(np.float64) ** 2).mean()) + 1e-12
            y = pb(y, *plugs)
            if s.get('dist') or s.get('comp'):
                post = np.sqrt((y.astype(np.float64) ** 2).mean()) + 1e-12
                y = (y * (pre / post)).astype(np.float32)
        if s.get('duck'):
            key = (s['duck'], s.get('duck_rel', 0.45))
            if key not in duck_cache: duck_cache[key] = sc_env(tr, s['duck'], s.get('duck_rel', 0.45))
            y = y * duck_cache[key]
        if s.get('width'): y = widen(y, s['width'])
        y = y * np.float32(db(s.get('gain', 0.0)))
        if s.get('verb'):
            nm, amt = s['verb']; sends[nm] = sends.get(nm, 0) + y * np.float32(amt)
        if s.get('delay'):
            beats, fb, amt = s['delay']; delays.append((y * np.float32(amt), beats, fb, s.get('group', 'music')))
        G[s.get('group', 'music')] += y
    duck = sc_env(tr, verb_ducks, 0.6) if tr.kicks else 1.0
    for nm, x in sends.items():
        w = conv(x, nm)
        w = lp(hp(w, 220 if nm != 'room' else 300), 9000).astype(np.float32)
        G['music'] += w * duck
    for x, beats, fb, grp in delays:
        G['music'] += pingpong(x, beats * tr.beat(tr.bars / 2), fb) * duck
    # gain staging: each group's loudest 8-bar window is set to a target RMS (track dynamics inside are kept)
    T = dict(TARGETS); T.update(spec.get('_targets', {}))
    for g, x in G.items():
        if g not in T: continue
        e = (x.astype(np.float64) ** 2).mean(0)
        best = 0.0
        for b in range(0, max(1, tr.bars - 7), 2):
            i, j = tr.s(b), tr.s(b + 8)
            if j > i: best = max(best, e[i:j].mean())
        if best > 1e-12: G[g] = (x * np.float32(db(T[g]) / np.sqrt(best))).astype(np.float32)
    # low group stays mono below 150 Hz
    for g in ('kick', 'low'):
        m = G[g].mean(0); s = hp((G[g][0] - G[g][1]) / 2, 150)
        G[g] = np.stack([m + s, m - s]).astype(np.float32)
    return G
