"""OVERFLOW: mixdown + mastering."""
import numpy as np, os, json, sys, time
import pyloudnorm as pyln
import soundfile as sf
from scipy.signal import oaconvolve, butter, sosfilt, resample_poly
from dsp import pingpong, compressor, limiter, biquad, onepole_lp, svf, SR
from score import *

D = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(D, 'out')
ST = os.path.join(OUT, 'stems')
rng = np.random.default_rng(5)
meter = pyln.Meter(SR)

# name: (target LU vs kick, measure window bars, sidechain depth, room send, hall send, delay send, hp Hz)
CFG = {
    'kick':  (0.0,   (80, 112), 0.0, 0.04, 0.00, 0.00, 0),
    'bass':  (-3.0,  (80, 112), 0.45, 0.0, 0.00, 0.00, 0),
    'clap':  (-8.5,  (80, 112), 0.0, 0.30, 0.10, 0.00, 180),
    'hats':  (-12.0, (80, 112), 0.1, 0.10, 0.03, 0.00, 300),
    'perc':  (-12.0, (88, 112), 0.2, 0.22, 0.06, 0.10, 70),
    'arp':   (-6.5,  (80, 112), 0.4, 0.00, 0.16, 0.24, 150),
    'pad':   (-10.0, (80, 112), 0.6, 0.00, 0.30, 0.00, 120),
    'lead':  (-4.0,  (80, 112), 0.25, 0.0, 0.26, 0.28, 140),
    'bell':  (-10.0, (96, 112), 0.15, 0.0, 0.45, 0.32, 200),
    'choir': (-7.5,  (112, 144), 0.4, 0.0, 0.55, 0.00, 160),
    'glass': (-6.0,  (112, 136), 0.0, 0.0, 0.45, 0.25, 150),
    'heart': (-8.0,  (0, 12), 0.0, 0.0, 0.12, 0.00, 0),
    'atmos': (-17.0, (0, 16), 0.0, 0.0, 0.20, 0.00, 0),
    'fx':    (-7.0,  (72, 80), 0.0, 0.0, 0.35, 0.00, 60),
    'roll':  (-9.0,  (72, 80), 0.0, 0.25, 0.20, 0.00, 150),
}


def S(t):
    return int(round(t * SR))


def load(name):
    return np.load(os.path.join(ST, name + '.npy')).astype(np.float64)


def lufs_win(x, b0, b1):
    seg = x[:, S(T(b0)):S(T(b1))].T
    try:
        return meter.integrated_loudness(seg)
    except Exception:
        return -70.0


def make_ir(rt, length, pre, seed):
    r = np.random.default_rng(seed)
    n = int(length * SR); t = np.arange(n) / SR
    out = []
    bands = [(40, 250, 1.25), (250, 800, 1.1), (800, 2500, 1.0), (2500, 6000, 0.8), (6000, 12000, 0.55), (12000, 20000, 0.35)]
    for ch in range(2):
        ir = np.zeros(n)
        for lo, hi, k in bands:
            sos = butter(2, [lo, min(hi, 20500)], btype='band', fs=SR, output='sos')
            ir += sosfilt(sos, r.standard_normal(n)) * np.exp(-6.91 * t / (rt * k))
        ir *= np.minimum(1, t / 0.035) ** 1.5
        ir = np.concatenate([np.zeros(int(pre * SR)), ir])
        out.append(ir)
    m = np.sqrt((out[0] ** 2).sum())
    return [o / m for o in out]


def sidechain(depth_curve_kicks):
    imp = np.zeros(NTOT)
    for t, w in depth_curve_kicks:
        imp[S(t)] += w
    kt = np.arange(int(0.45 * SR)) / SR
    ker = (1 - np.exp(-kt / 0.004)) * np.exp(-kt / 0.11)
    ker /= ker.max()
    env = oaconvolve(imp, ker)[:NTOT]
    return np.clip(env, 0, 1)


def hp(x, fc):
    if fc <= 0:
        return x
    return np.vstack([biquad(x[0], 'hp', fc, 0.7), biquad(x[1], 'hp', fc, 0.7)])


def run(final=True, target_lufs=-9.8):
    t0 = time.time()
    kick = load('kick')
    Lk = lufs_win(kick, *CFG['kick'][1])
    del kick
    kt = [(t, 1.0 if not m else 0.35) for t, _, m in kick_times()]
    scenv = sidechain(kt)
    mixb = np.zeros((2, NTOT)); room = np.zeros((2, NTOT)); hall = np.zeros((2, NTOT)); dly = np.zeros(NTOT)
    report = {}
    for name, (tgt, win, scd, rs, hs, ds, hpf) in CFG.items():
        x = load(name)
        L = lufs_win(x, *win)
        g = 10 ** ((tgt + Lk - L) / 20) if L > -60 else 1.0
        x *= g
        x = hp(x, hpf)
        if name == 'choir':
            x = np.vstack([biquad(biquad(c, 'peak', 900, 1.0, -3.5), 'hs', 3500, 0.7, 2.5) for c in x])
        if scd > 0:
            x *= (1 - scd * scenv)
        mixb += x
        if rs: room += x * rs
        if hs: hall += x * hs
        if ds: dly += (x[0] + x[1]) * 0.5 * ds
        report[name] = round(20 * np.log10(g), 1)
        print(f'  {name:6s} meas {L:6.1f}  gain {20*np.log10(g):+6.1f} dB', flush=True)
        del x
    print(f'  stems summed [{time.time()-t0:.0f}s]', flush=True)

    # delay: dotted eighth ping-pong, darkened
    dly = biquad(dly, 'hp', 280, 0.7)
    dl, dr = pingpong(dly, int(0.75 * BEAT * SR), 0.42, 0.33)
    dret = np.vstack([dl, dr])
    hall += dret * 0.35
    mixb += dret * 0.9 * (1 - 0.25 * scenv)
    del dly, dl, dr, dret

    # reverbs
    ir_h = make_ir(4.8, 6.0, 0.022, 11)
    ir_r = make_ir(1.1, 1.6, 0.008, 12)
    hall = hp(hall, 170)
    room = hp(room, 200)
    for ch in range(2):
        mixb[ch] += oaconvolve(hall[ch], ir_h[ch])[:NTOT] * 0.9 * (1 - 0.3 * scenv)
        mixb[ch] += oaconvolve(room[ch], ir_r[ch])[:NTOT] * 0.8
    del hall, room
    print(f'  reverbs [{time.time()-t0:.0f}s]', flush=True)

    # master: subsonic HP, mono lows, tone
    m = hp(mixb, 26)
    mid = (m[0] + m[1]) / 2; side = (m[0] - m[1]) / 2
    side = biquad(biquad(side, 'hp', 140, 0.7), 'hp', 140, 0.7)
    mid = biquad(mid, 'peak', 320, 0.9, -1.2)
    side = biquad(side, 'hs', 6000, 0.7, 1.5)
    m = np.vstack([mid + side, mid - side])
    m = np.vstack([biquad(c, 'hs', 10500, 0.7, 0.8) for c in m])
    # pre-normalize to drop-1 loudness of -14 LUFS so the glue comp sees a known level
    Ld = lufs_win(m, 80, 112)
    m *= 10 ** ((-14 - Ld) / 20)
    g = compressor(m[0], m[1], -11.0, 2.0, 0.015, 0.22, 6.0)
    m *= g
    print(f'  glue comp: min gain {20*np.log10(g.min()):.1f} dB, drop avg {20*np.log10(g[S(T(80)):S(T(112))].mean()):.1f} dB')
    # warmth
    m = 0.82 * m + 0.18 * np.tanh(1.6 * m) / 1.6 * 1.25
    # macro dynamics: the arc of the song, before the limiter
    macro = lane([(0, -4.2), (15.5, -3.8), (16, -2.6), (31.9, -2.4), (32, -1.6), (63.9, -1.5), (64, -1.6), (79.9, -0.4),
                  (80, 0.0), (111.9, 0.0), (112, -1.6), (123.9, -1.2), (124, -0.6), (127.9, -0.5), (128, -2.6),
                  (143.75, -1.6), (144, 0.4), (175.9, 0.4), (176, -0.6), (183.9, -0.8), (184, -1.8), (200, -2.5), (210, -2.5)])
    tt = np.arange(NTOT) / SR
    m *= 10 ** (macro(tt) / 20)
    del tt
    lim_c = 10 ** (-1.3 / 20)

    def tp_env(c):
        return np.abs(resample_poly(c, 4, 1)).reshape(-1, 4).max(axis=1)[:len(c)]

    def softclip(x, c):
        th = 0.62 * c
        a = np.abs(x)
        y = np.where(a > th, np.sign(x) * (th + (c - th) * np.tanh((a - th) / (c - th))), x)
        return y

    gain_db = 0.0
    for it in range(4):
        gg = 10 ** (gain_db / 20)
        cl = softclip(m[0] * gg, lim_c * 1.26); cr = softclip(m[1] * gg, lim_c * 1.26)
        pk = np.maximum(tp_env(cl), tp_env(cr))
        from scipy.ndimage import minimum_filter1d
        from dsp import smooth_gain
        gt = np.minimum(1.0, lim_c / np.maximum(pk, 1e-9))
        Lw = int(0.005 * SR)
        gmin = minimum_filter1d(gt, size=2 * Lw + 1)
        gmin = np.concatenate([gmin[Lw:], np.ones(Lw)])
        g2 = smooth_gain(gmin, 0.0012, 0.09)
        out = np.vstack([cl * g2, cr * g2])
        I = meter.integrated_loudness(out.T)
        print(f'  pass {it}: gain {gain_db:+.2f} dB -> {I:.2f} LUFS, limiter max GR {-20*np.log10(g2.min()):.1f} dB', flush=True)
        if abs(I - target_lufs) < 0.12:
            break
        gain_db += (target_lufs - I)
    # fades
    n = out.shape[1]
    out[:, :int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))
    fe = int(3.0 * SR)
    out[:, n - fe:] *= np.linspace(1, 0, fe) ** 2
    # true peak check
    tp = max(np.abs(resample_poly(out[c, :: 1], 4, 1)).max() for c in range(2))
    print(f'  true peak {20*np.log10(tp):.2f} dBTP, sample peak {20*np.log10(np.abs(out).max()):.2f}')
    if tp > 10 ** (-1.0 / 20):
        out *= 10 ** (-1.0 / 20) / tp
    np.save(os.path.join(OUT, 'master.npy'), out.astype(np.float32))
    sf.write(os.path.join(OUT, 'overflow_master.wav'), out.T.astype(np.float32), SR, subtype='FLOAT')
    json.dump(report, open(os.path.join(OUT, 'gains.json'), 'w'))
    print(f'  done [{time.time()-t0:.0f}s]')
    return out


if __name__ == '__main__':
    run()
