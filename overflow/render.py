"""OVERFLOW: synthesizers. Every sound below is computed from oscillators, noise and filters. No samples."""
import numpy as np, os, sys, json, time
from dsp import svf, saw, pulse, sine, pan_gains, onepole_lp, SR
from score import *

rng = np.random.default_rng(1122)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'stems')
os.makedirs(OUT, exist_ok=True)  # out/ is git-ignored
NOTECOUNT = {}


def new():
    return np.zeros((2, NTOT))


def S(t):
    return int(round(t * SR))


def tarr(n):
    return np.arange(n) / SR


def place(buf, t, sig, gain=1.0, pan=0.0):
    i = S(t)
    if i >= NTOT:
        return
    if i < 0:
        sig = sig[..., -i:]
        i = 0
    if sig.ndim == 1:
        gl, gr = pan_gains(pan)
        n = min(len(sig), NTOT - i)
        buf[0, i:i + n] += sig[:n] * gain * gl
        buf[1, i:i + n] += sig[:n] * gain * gr
    else:
        n = min(sig.shape[1], NTOT - i)
        buf[:, i:i + n] += sig[:, :n] * gain


def A(x):
    return np.atleast_1d(np.asarray(x, dtype=float))


def save(name, buf):
    np.save(os.path.join(OUT, name + '.npy'), buf.astype(np.float32))
    pk = np.abs(buf).max()
    print(f'  {name:8s} peak {pk:.3f}', flush=True)


def count(name, k=1):
    NOTECOUNT[name] = NOTECOUNT.get(name, 0) + k


# ================================================================ DRUMS
def kick_sound(end_f, muffled=None):
    L = 0.62
    n = int(L * SR); t = tarr(n)
    f = end_f + 150 * np.exp(-t / 0.03) + 520 * np.exp(-t / 0.0022)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR)
    amp = np.minimum(1, t / 0.0006) * (0.5 * np.exp(-t / 0.08) + 0.5 * np.exp(-t / 0.36)) * np.clip((L - t) / 0.09, 0, 1)
    body = np.tanh(2.2 * body * amp) / np.tanh(2.2)
    click = svf(rng.standard_normal(n) * np.exp(-t / 0.0011), A(3200), 0.2, 2) * 0.3
    k = body + click
    if muffled is not None:
        k = svf(k, A(muffled), 0.15, 0) * 1.25
    return k


def heart_sound():
    n = int(0.6 * SR); t = tarr(n)

    def thump(t0, f0, f1, dec, a):
        tt = t - t0; m = tt >= 0
        f = np.where(m, f1 + (f0 - f1) * np.exp(-np.maximum(tt, 0) / 0.035), 0)
        ph = 2 * np.pi * np.cumsum(f) / SR
        return np.where(m, np.sin(ph) * np.exp(-np.maximum(tt, 0) / dec) * np.minimum(1, np.maximum(tt, 0) / 0.006), 0) * a
    y = thump(0, 78, 41, 0.10, 1.0) + thump(0.205, 88, 47, 0.075, 0.72)
    nz = svf(rng.standard_normal(n), A(160), 0.1, 0)
    env = np.exp(-t / 0.05) + 0.7 * np.exp(-np.maximum(t - 0.205, 0) / 0.04) * (t > 0.205)
    y = y + nz * env * 0.6
    return np.tanh(1.4 * svf(y, A(240), 0.05, 0))


METAL = np.array([205.3, 304.4, 369.6, 522.7, 540.0, 800.0])


def metal(n, scale=1.0):
    t = tarr(n)
    s = np.zeros(n)
    for f in METAL * scale:
        s += np.sign(np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)))
    return s / 6


def hat(decay, L, hp=7200, scale=1.0, noise=0.55):
    n = int(L * SR); t = tarr(n)
    s = 0.7 * metal(n, scale) + noise * rng.standard_normal(n)
    s = svf(s, A(hp), 0.25, 2)
    s = svf(s, A(15500), 0.0, 0)
    env = np.minimum(1, t / 0.0004) * np.exp(-t / decay)
    return s * env


def ride():
    n = int(1.6 * SR); t = tarr(n)
    s = hat(0.55, 1.6, hp=4200, scale=1.73, noise=0.25)
    bell = (np.sin(2 * np.pi * 3127 * t) + 0.6 * np.sin(2 * np.pi * 4690 * t)) * np.exp(-t / 0.35) * 0.18
    return s + bell


def shaker():
    n = int(0.12 * SR); t = tarr(n)
    s = svf(rng.standard_normal(n), A(7600), 0.45, 3)
    env = np.minimum(1, t / 0.006) * np.exp(-t / 0.032)
    return s * env


def clap():
    n = int(0.6 * SR); t = tarr(n)
    nz = rng.standard_normal(n)
    env = np.zeros(n)
    for i, ti in enumerate([0, 0.0105, 0.0215, 0.033]):
        tt = t - ti
        env += np.where(tt >= 0, np.exp(-np.maximum(tt, 0) / 0.0045), 0) * (0.8 if i < 3 else 1.0)
    tt = t - 0.033
    env += np.where(tt >= 0, 0.55 * np.exp(-np.maximum(tt, 0) / 0.13), 0)
    s = svf(nz, A(1250), 0.4, 3) * env + svf(nz, A(2600), 0.2, 2) * env * 0.35
    return s


def snare(body_f, bright):
    n = int(0.32 * SR); t = tarr(n)
    body = (np.sin(2 * np.pi * body_f * t) * np.exp(-t / 0.045) + 0.5 * np.sin(2 * np.pi * body_f * 1.62 * t) * np.exp(-t / 0.028))
    nz = svf(rng.standard_normal(n), A(3200 + 2500 * bright), 0.25, 1)
    nz = svf(nz, A(900), 0.1, 2)
    return body * 0.55 + nz * np.exp(-t / 0.11) * 0.9


def tom(f, dec):
    n = int((dec * 4) * SR); t = tarr(n)
    fc = f * (1 + 0.55 * np.exp(-t / 0.014))
    s = np.sin(2 * np.pi * np.cumsum(fc) / SR) * np.exp(-t / dec) * np.minimum(1, t / 0.0015)
    click = svf(rng.standard_normal(n), A(2.2 * f + 900), 0.3, 3) * np.exp(-t / 0.006) * 0.35
    return np.tanh(1.3 * (s + click))


def render_drums():
    print('drums', flush=True)
    # kick + heart
    kb = new()
    kc = {}
    for t, ef, muff in kick_times():
        if muff:
            k = kick_sound(ef, muffled=MUFF_CUT(np.array([t]))[0])
        else:
            if ef not in kc:
                kc[ef] = kick_sound(ef)
            k = kc[ef]
        place(kb, t, k, 1.0)
        count('kick')
    save('kick', kb); del kb

    hb = new()
    h = heart_sound()
    for t in heart_times():
        v = 1.0
        b = t / BAR
        if b >= 184:
            v = max(0.0, 1 - (b - 184) / 18) * 0.9
        if 112 <= b < 124:
            v = 0.75
        place(hb, t, h, v)
        count('heartbeat')
    save('heart', hb); del hb

    # hats, shaker, ride
    hb = new()
    closed = [hat(0.034, 0.25) for _ in range(6)]
    opens = [hat(0.2, 0.9, hp=6800) for _ in range(4)]
    rides = [ride() for _ in range(3)]
    shk = [shaker() for _ in range(6)]
    sixteenth = BEAT / 4
    for bar in range(NBARS):
        for s in range(16):
            beat = s / 4
            t = T(bar, beat)
            jit = rng.normal(0, 0.0015)
            if inr(bar, HAT8_R) and s % 4 == 2:
                fade = min(1, (bar - 16) / 4 + 0.3)
                place(hb, t + jit, closed[rng.integers(6)], 0.8 * fade, 0.15); count('hat')
            if inr(bar, HAT16_R):
                v = [0.38, 0.55, 0.0, 0.6][s % 4]
                if bar >= 184:
                    v *= max(0, 1 - (bar - 184) / 4)
                if v > 0:
                    place(hb, t + jit, closed[rng.integers(6)], v * rng.uniform(.88, 1.05), 0.2); count('hat')
            if inr(bar, OHAT_R) and s % 4 == 2:
                place(hb, t + jit, opens[rng.integers(4)], 0.62 * rng.uniform(.9, 1.05), -0.1); count('hat')
            if inr(bar, SHAK_R):
                sw = sixteenth * 0.14 if s % 2 == 1 else 0
                v = [0.45, 0.8, 0.55, 0.9][s % 4]
                place(hb, t + sw + jit, shk[rng.integers(6)], v * 0.55, -0.45 if s % 2 else 0.45); count('shaker')
            if inr(bar, RIDE_R) and s % 2 == 0:
                v = 0.45 if s % 4 == 0 else 0.3
                place(hb, t + jit, rides[rng.integers(3)], v, 0.3); count('ride')
    save('hats', hb); del hb

    cb = new()
    claps = [clap() for _ in range(4)]
    for bar in range(NBARS):
        if inr(bar, CLAP_R):
            for b in (1, 3):
                place(cb, T(bar, b) + 0.004, claps[rng.integers(4)], rng.uniform(.92, 1.0)); count('clap')
    save('clap', cb); del cb

    pb = new()
    toms = {'low': [tom(98, 0.21) for _ in range(3)], 'mid': [tom(147, 0.16) for _ in range(3)], 'hi': [tom(220, 0.09) for _ in range(3)]}
    pans = {'low': -0.25, 'mid': 0.45, 'hi': -0.55}
    for bar in range(NBARS):
        if inr(bar, PERC_R):
            pat = PERC_A if bar % 2 == 0 else PERC_B
            for s, kind, v in pat:
                place(pb, T(bar, s / 4) + rng.normal(0, 0.002), toms[kind][rng.integers(3)], v * rng.uniform(.9, 1.05), pans[kind]); count('perc')
            if bar % 8 == 7:  # fill
                for s in (12, 13, 14, 15):
                    place(pb, T(bar, s / 4), toms['hi' if s % 2 else 'mid'][rng.integers(3)], 0.5 + 0.1 * (s - 12), 0.6 if s % 2 else -0.6); count('perc')
    save('perc', pb); del pb

    rb = new()
    for b0, b1, kind in ROLLS:
        t = T(b0)
        tend = T(0) + b1 * BAR
        while t < tend - 1e-6:
            u = (t - T(b0)) / (tend - T(b0))
            step = BEAT / 2 if u < 0.5 else (BEAT / 4 if u < 0.75 else BEAT / 8)
            sn = snare(170 + 160 * u, u)
            place(rb, t, sn, (0.15 + 0.85 * u ** 1.6), rng.uniform(-0.2, 0.2))
            count('snare')
            t += step
    save('roll', rb); del rb


# ================================================================ BASS
def bass_note(f, dur, vel, cut):
    n = int((dur + 0.03) * SR); t = tarr(n)
    gate = np.clip(1 - (t - dur) / 0.012, 0, 1) * np.minimum(1, t / 0.0025)
    sub = np.sin(2 * np.pi * f * t)
    s = saw(np.full(n, f * 0.997), rng.uniform()) + saw(np.full(n, f * 1.003), rng.uniform())
    co = cut * (1 + 2.6 * np.exp(-t / 0.045))
    mid = svf(s * 0.5, co, 0.32, 0)
    y = (0.9 * sub + 0.62 * mid) * gate * vel
    return np.tanh(1.6 * y) / np.tanh(1.6)


def render_bass():
    print('bass', flush=True)
    bb = new()
    s16 = BEAT / 4
    for bar in range(NBARS):
        if not inr(bar, BASS_R):
            continue
        drop = inr(bar, [(80, 112), (144, 176)])
        for b in range(4):
            ch = chord_at(bar + b / 4)
            root = CHORDS[ch][0]
            for pos, v in ((1, 0.95), (2, 0.72), (3, 0.86)):
                t = T(bar, b + pos / 4)
                m = root
                if pos == 3 and ((drop and b in (1, 3)) or (bar % 4 == 3 and b == 3)):
                    m = root + 12
                cut = BASS_CUT(np.array([t]))[0]
                place(bb, t, bass_note(m2f(m), s16 * 0.82, v, cut), 1.0)
                count('bass')
    save('bass', bb); del bb


# ================================================================ ARP
def pluck(f, dur, vel, cut, dec, res=0.42, bright=1.0):
    L = dur + 0.4
    n = int(L * SR); t = tarr(n)
    osc = 0.55 * saw(np.full(n, f * 0.9985), rng.uniform()) + 0.45 * saw(np.full(n, f * 1.0015), rng.uniform()) \
        + 0.22 * pulse(np.full(n, f * 2.0), rng.uniform(), 0.3)
    co = cut * (1 + bright * 5.5 * np.exp(-t / dec))
    y = svf(osc, co, res, 0)
    amp = np.minimum(1, t / 0.0015) * np.exp(-t / (dec * 3.2 + 0.06)) * np.where(t > dur, np.exp(-(t - dur) / 0.05), 1)
    return y * amp * vel


BOUNCE = [0, 1, 2, 3, 4, 3, 2, 1]


def render_arp():
    print('arp', flush=True)
    ab = new()
    s16 = BEAT / 4
    for bar in range(NBARS):
        on1 = inr(bar, ARP_R)
        on2 = inr(bar, ARP2_R)
        if not (on1 or on2):
            continue
        for s in range(16):
            g = (bar % 4) * 16 + s
            t = T(bar, s / 4)
            ch = chord_at(bar + s / 16)
            _, _, root, ups = CHORDS[ch]
            if g % 3 == 0:
                m = root; br = 0.55
            else:
                k = g - g // 3 - 1
                m = root + ups[BOUNCE[k % 8]]; br = 1.0
            vel = (1.0 if s % 4 == 0 else 0.82) * rng.uniform(.93, 1.0)
            cut = ARP_CUT(np.array([t]))[0]
            dec = ARP_DEC(np.array([t]))[0]
            gn = ARP_GAIN(np.array([t]))[0]
            if s % 4 == 0:
                br *= 1.25
            pan = 0.35 * np.sin(2 * np.pi * g / 12)
            if on1:
                place(ab, t, pluck(m2f(m), s16 * 0.9, vel, cut, dec, bright=br), gn, pan); count('arp')
            if on2 and s % 2 == 1:
                place(ab, t, pluck(m2f(m + 12), s16 * 0.9, vel * 0.7, cut * 1.3, dec * 1.2, res=0.3, bright=br), gn * 0.55, -pan * 1.6); count('arp')
    save('arp', ab); del ab


# ================================================================ PADS / CHOIR / DRONE
DET = [-0.12, -0.07, -0.025, 0.0, 0.025, 0.07, 0.12]
PANS = [-0.9, -0.6, -0.3, 0.0, 0.3, 0.6, 0.9]


def pad_chord(notes, t0, dur):
    rel = 2.6
    n = int((dur + rel) * SR); t = tarr(n)
    L = np.zeros(n); R = np.zeros(n)
    for m in notes:
        for d, p in zip(DET, PANS):
            f = m2f(m) * 2 ** (d / 12)
            fr = f * (1 + 0.0018 * np.sin(2 * np.pi * rng.uniform(0.08, 0.2) * t + rng.uniform(0, 6.28)))
            s = saw(fr, rng.uniform())
            gl, gr = pan_gains(p * 0.85)
            L += s * gl; R += s * gr
    cut = PAD_CUT(t0 + t) * (1 + 0.18 * np.sin(2 * np.pi * 0.06 * (t0 + t)))
    L = svf(L, cut, 0.18, 0); R = svf(R, cut, 0.18, 0)
    env = np.minimum(1, t / 1.1) ** 1.5 * np.where(t > dur, np.exp(-(t - dur) / (rel / 4.5)), 1)
    g = PAD_GAIN(t0 + t) * env / (len(notes) * 2.6)
    return np.vstack([L * g, R * g])


FORM_OO = [(320, 1.0), (800, 0.32), (2400, 0.10)]
FORM_AH = [(830, 1.0), (1250, 0.75), (2900, 0.28)]


def choir_voice(m, t0, dur, seed_shift):
    rel = 2.0
    n = int((dur + rel) * SR); t = tarr(n)
    vib = 1 + 0.0065 * np.sin(2 * np.pi * (5.0 + seed_shift) * t + rng.uniform(0, 6.28)) * np.clip((t - 0.3) / 0.9, 0, 1)
    f = m2f(m) * vib
    src = saw(f * 1.0035, rng.uniform()) + saw(f * 0.9965, rng.uniform()) + 0.6 * saw(f * 1.0, rng.uniform()) \
        + 0.25 * rng.standard_normal(n)
    v = VOWEL(t0 + t)
    out = np.zeros(n)
    for (fo, go), (fa, ga) in zip(FORM_OO, FORM_AH):
        fc = fo + (fa - fo) * v
        gg = go + (ga - go) * v
        out += svf(src, fc, 0.86, 3) * gg
    env = np.minimum(1, t / 0.7) ** 2 * np.where(t > dur, np.exp(-(t - dur) / (rel / 4.5)), 1)
    return out * env


def render_pads():
    print('pads', flush=True)
    pb = new()
    for b, l, ch in merged_prog(4, 200):
        notes = CHORDS[ch][1]
        t0 = T(b)
        place(pb, t0, pad_chord(notes, t0, l * BAR), 1.0)
        count('pad', len(notes))
    save('pad', pb); del pb

    print('choir', flush=True)
    cb = new()
    for r0, r1 in CHOIR_R:
        for b, l, ch in merged_prog(r0, r1):
            notes = CHORDS[ch][1][1:]
            if ch in ('C', 'E', 'Amaj', 'C_a'):
                notes = notes + [notes[-1] + 12]
            t0 = T(b)
            for m in notes:
                for side, sh in ((-0.7, 0.0), (0.7, 0.31)):
                    place(cb, t0, choir_voice(m, t0, l * BAR, sh), 1.0 / len(notes), side)
                count('choir')
    save('choir', cb); del cb


def drone(m, t0, dur, att=2.0, rel=3.0):
    n = int((dur + rel) * SR); t = tarr(n)
    f = m2f(m)
    s = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2 * f * t) + 0.15 * np.sin(2 * np.pi * 3 * f * t + 0.5)
    sw = svf(saw(np.full(n, f * 2.0), 0.0) + saw(np.full(n, f * 2.004), 0.5), A(260), 0.1, 0) * 0.25
    env = np.minimum(1, t / att) * np.where(t > dur, np.exp(-(t - dur) / (rel / 4.5)), 1)
    return (s + sw) * env


# ================================================================ LEAD / GLASS / BELL
def mono_line(notes, cut_lane, gain_lane, voices=5, det=0.14, attack=0.006, rel=0.09, glide=0.03, vib=0.011,
              subm=0.25, octm=0.1, env_cut=2.4, env_dec=0.35, res=0.22, width=0.85, sinem=0.0):
    notes = sorted(notes)
    segs = [[notes[0]]]
    for nt in notes[1:]:
        p = segs[-1][-1]
        if nt[0] - (p[0] + p[1]) > 2 * BAR:
            segs.append([nt])
        else:
            segs[-1].append(nt)
    out = []
    for seg in segs:
        ts = seg[0][0] - 0.02
        te = seg[-1][0] + seg[-1][1] + 1.2
        n = int((te - ts) * SR); t = ts + tarr(n)
        st = np.array([x[0] for x in seg]); du = np.array([x[1] for x in seg])
        mm = np.array([x[2] for x in seg], dtype=float); vv = np.array([x[3] for x in seg])
        en = st + du
        idx = np.clip(np.searchsorted(st, t, 'right') - 1, 0, len(seg) - 1)
        legato = np.zeros(len(seg), bool)
        legato[1:] = (st[1:] - en[:-1]) < 0.012
        tn = t - st[idx]
        lf = onepole_lp(mm[idx] - mm[0], 1 / (2 * np.pi * glide)) + mm[0]
        vdep = vib * np.clip((tn - 0.22) / 0.5, 0, 1)
        f = m2f(lf) * (1 + vdep * np.sin(2 * np.pi * 5.3 * (t - ts)))
        att = np.where(legato[idx], 1.0, np.minimum(1, np.maximum(tn, 0) / attack))
        gate = np.where(t < en[idx], att, np.exp(-np.maximum(t - en[idx], 0) / rel))
        gate = np.where(t < st[0], 0, gate)
        gate = onepole_lp(gate, 400)
        L = np.zeros(n); R = np.zeros(n)
        spread = np.linspace(-det, det, voices) if voices > 1 else np.array([0.0])
        for i, d in enumerate(spread):
            s = saw(f * 2 ** (d / 12), rng.uniform())
            p = (i / max(1, voices - 1) * 2 - 1) * width
            gl, gr = pan_gains(p)
            L += s * gl; R += s * gr
        L /= voices ** 0.5; R /= voices ** 0.5
        extra = subm * np.sin(2 * np.pi * np.cumsum(f / 2) / SR) + octm * pulse(f * 2, 0.0, 0.35)
        if sinem:
            extra += sinem * (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(2 * np.pi * np.cumsum(f * 2) / SR))
        L += extra * 0.7; R += extra * 0.7
        fenv = np.exp(-np.maximum(tn, 0) / env_dec) * vv[idx]
        fenv = np.where(legato[idx], fenv * 0.5, fenv)
        cut = cut_lane(t) * (1 + env_cut * fenv)
        L = svf(L, cut, res, 0); R = svf(R, cut, res, 0)
        g = gate * vv[idx] * gain_lane(t)
        out.append((ts, np.vstack([L * g, R * g])))
    return out


def bell(f, vel, L=4.5):
    n = int(L * SR); t = tarr(n)
    I = 2.6 * np.exp(-t / 0.5) + 0.35
    mod = I * np.sin(2 * np.pi * f * 3.5 * t)
    car = np.sin(2 * np.pi * f * t + mod)
    sh = 0.28 * np.sin(2 * np.pi * f * 2.0 * t + 1.4 * np.exp(-t / 0.25) * np.sin(2 * np.pi * f * 5.0 * t)) * np.exp(-t / 0.7)
    amp = np.minimum(1, t / 0.0018) * (0.65 * np.exp(-t / 1.6) + 0.35 * np.exp(-t / 0.25))
    return (car + sh) * amp * vel


def render_melodic():
    print('lead', flush=True)
    lb = new()
    for ts, sig in mono_line(LEAD, LEAD_CUT, LEAD_GAIN):
        place(lb, ts, sig)
    for ts, sig in mono_line(GHOST, LEAD_CUT, LEAD_GAIN, voices=3, env_cut=1.2):
        place(lb, ts, sig, 0.7)
    count('lead', len(LEAD) + len(GHOST))
    save('lead', lb); del lb

    print('glass', flush=True)
    gb = new()
    const = lambda c: (lambda t: np.full(np.shape(t), c))
    for ts, sig in mono_line(GLASS, const(1700), const(1.0), voices=3, det=0.07, attack=0.07, rel=0.5, glide=0.06,
                             vib=0.013, subm=0.0, octm=0.0, env_cut=1.0, env_dec=0.8, res=0.15, width=0.6, sinem=0.9):
        place(gb, ts, sig)
    count('glass', len(GLASS))
    save('glass', gb); del gb

    print('bell', flush=True)
    bb = new()
    for i, (t, d, m, v) in enumerate(sorted(BELL)):
        place(bb, t, bell(m2f(m), v), 1.0, 0.35 if i % 2 else -0.35)
        count('bell')
    save('bell', bb); del bb


# ================================================================ FX / ATMOS
def riser(t0, t1):
    D = t1 - t0
    n = int(D * SR); t = tarr(n); u = t / D
    center = 280 * (9500 / 280) ** (u ** 1.4)
    amp = u ** 2.3
    L = svf(rng.standard_normal(n), center, 0.62, 3) * amp
    R = svf(rng.standard_normal(n), center * 1.05, 0.62, 3) * amp
    f = 98 * 2 ** (3 * u ** 1.7)
    sw = svf(saw(f, 0.0) + saw(f * 1.006, 0.3), A(3500), 0.2, 0) * 0.16 * u ** 2
    fade = np.clip((D - t) / 0.01, 0, 1)
    return np.vstack([(L + sw) * fade, (R + sw) * fade])


def impact():
    n = int(4.0 * SR); t = tarr(n)
    f = 28 + 40 * np.exp(-t / 0.15)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 1.1) * np.minimum(1, t / 0.002)
    nzL = svf(rng.standard_normal(n), A(500), 0.1, 2) * np.exp(-t / 0.9) * 0.5
    nzR = svf(rng.standard_normal(n), A(500), 0.1, 2) * np.exp(-t / 0.9) * 0.5
    return np.vstack([boom + nzL, boom + nzR])


def downlifter():
    D = 3.5
    n = int(D * SR); t = tarr(n); u = t / D
    c = 7000 * (220 / 7000) ** u
    amp = (1 - u) ** 1.5
    return np.vstack([svf(rng.standard_normal(n), c, 0.5, 3) * amp, svf(rng.standard_normal(n), c * 0.95, 0.5, 3) * amp])


def swell(D):
    n = int(D * SR); t = tarr(n); u = t / D
    amp = u ** 3 * np.clip((D - t) / 0.005, 0, 1)
    c = 1500 * (7000 / 1500) ** u
    return np.vstack([svf(rng.standard_normal(n), c, 0.2, 2) * amp, svf(rng.standard_normal(n), c, 0.2, 2) * amp])


def breath(t0, t1):
    D = t1 - t0
    n = int(D * SR); t = tarr(n)
    cyc = 4 * BAR
    u = ((t0 + t) % cyc) / cyc
    inh = np.where(u < 0.46, np.sin(np.pi * u / 0.46) ** 2, 0)
    exh = np.where((u > 0.5) & (u < 0.96), 0.8 * np.sin(np.pi * (u - 0.5) / 0.46) ** 2, 0)
    c = 700 + 900 * inh + 250 * exh
    nz = onepole_lp(rng.standard_normal(n), 2500)
    nz2 = onepole_lp(rng.standard_normal(n), 2500)
    amp = (inh + exh) * np.clip(t / 2, 0, 1) * np.clip((D - t) / 2, 0, 1)
    return np.vstack([svf(nz, c, 0.3, 3) * amp, svf(nz2, c * 1.04, 0.3, 3) * amp])


def crackle(t0, t1):
    D = t1 - t0
    n = int(D * SR)
    imp = np.zeros(n)
    k = int(D * 9)
    pos = rng.integers(0, n, k)
    imp[pos] = rng.uniform(-1, 1, k) ** 3
    c = svf(imp, A(3800), 0.3, 3) * 2.2
    rum = svf(rng.standard_normal(n), A(110), 0.1, 0) * 0.08
    t = tarr(n)
    env = np.clip(t / 2, 0, 1) * np.clip((D - t) / 3, 0, 1)
    return np.vstack([(c + rum) * env, (np.roll(c, 37) + rum) * env])


def render_fx():
    print('fx', flush=True)
    fb = new()
    for a, b in RISERS:
        place(fb, T(a), riser(T(a), T(0) + b * BAR), 1.0)
    for b in IMPACTS:
        place(fb, T(b), impact(), 1.0)
        place(fb, T(b) + 0.05, downlifter(), 0.5)
    for b in SWELLS:
        place(fb, T(b) - 2 * BAR, swell(2 * BAR), 0.5)
    save('fx', fb); del fb

    print('atmos', flush=True)
    ab = new()
    for a, b in BREATH_R:
        place(ab, T(a), breath(T(a), T(b)), 1.0)
    place(ab, T(0), crackle(T(0), T(17)), 1.0)
    place(ab, T(184), crackle(T(184), T(200) + 4), 1.0)
    place(ab, T(0), drone(31, T(0), 15.5 * BAR, att=6), 1.0)
    for b, l, ch in merged_prog(112, 128):
        r = CHORDS[ch][0]
        r = r + 12 if r < 33 else r
        place(ab, T(b), drone(r, T(b), l * BAR, att=1.5, rel=2.5), 0.8)
    place(ab, T(192), drone(41, T(192), 2 * BAR, att=1.5, rel=2), 0.8)
    place(ab, T(194), drone(33, T(194), 6 * BAR + 2, att=1.5, rel=5), 0.9)
    save('atmos', ab); del ab


# ================================================================ EVENTS for the visuals
def export_events(path):
    ev = {
        'bpm': BPM, 'beat': BEAT, 'bar': BAR, 'duration': DUR,
        'sections': [{'name': n, 'start': T(b), 'bar': b} for b, n in SECTIONS],
        'kicks': [round(t, 4) for t, _, m in kick_times() if not m],
        'muffled': [round(t, 4) for t, _, m in kick_times() if m],
        'claps': [round(T(bar, b), 4) for bar in range(NBARS) if inr(bar, CLAP_R) for b in (1, 3)],
        'hearts': [round(t, 4) for t in heart_times()],
        'chords': [{'t': round(T(b), 4), 'name': CHORD_LABEL[n], 'pc': CHORDS[n][2] % 12,
                    'minor': n in ('Gm', 'Am')} for b, l, n in PROG],
        'lead': [[round(t, 4), round(d, 4), m] for t, d, m, v in LEAD],
        'bell': [[round(t, 4), round(d, 4), m] for t, d, m, v in sorted(BELL)],
        'glass': [[round(t, 4), round(d, 4), m] for t, d, m, v in GLASS],
        'impacts': [round(T(b), 4) for b in IMPACTS],
        'risers': [[round(T(a), 4), round(b * BAR, 4)] for a, b in RISERS],
    }
    json.dump(ev, open(path, 'w'))


if __name__ == '__main__':
    which = sys.argv[1:] or ['drums', 'bass', 'arp', 'pads', 'melodic', 'fx']
    t0 = time.time()
    for w in which:
        globals()['render_' + w]()
        print(f'  [{time.time() - t0:.0f}s]', flush=True)
    export_events(os.path.join(os.path.dirname(OUT), 'events.json'))
    json.dump(NOTECOUNT, open(os.path.join(OUT, 'count_' + '_'.join(which) + '.json'), 'w'))
    print(NOTECOUNT)
