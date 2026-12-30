# T11 TIHAI (C# Phrygian dominant / Bhairav colour, 141-142 BPM). Psytrance's Goa roots meet Indian rhythm:
# synthesized tabla in teental, a sitar-like plucked lead with slides, a sung alaap in the breakdown, density doubling
# (layakari) in the build, and a tihai (one phrase three times) that lands exactly on the drop.
import numpy as np
from core import hz, SR
from kit import *
from parts import *
from dsp import string, saw, svf, glide
from mixes import mix

SC = [61, 62, 65, 66, 68, 69, 72]          # C# D E# F# G# A B#
R = 61

# ---------------- tabla
def dayan(kind, f0=hz(61), var=0):
    r = np.random.default_rng(1000 + var)
    n = int(0.7 * SR); t = np.arange(n) / SR
    if kind in ('na', 'ta'):
        parts = [(1, 1.0, 0.25), (2, 0.6, 0.18), (3, 0.45, 0.12), (4, 0.3, 0.08), (5, 0.2, 0.06)]
        att = 0.6
    elif kind in ('tin', 'dhin'):
        parts = [(1, 1.0, 0.5), (2, 0.35, 0.3), (3, 0.25, 0.2), (4, 0.15, 0.12)]
        att = 0.3
    else:  # ti, ra, ki, te: short closed strokes
        parts = [(1, 0.5, 0.03), (2.4, 0.4, 0.02), (3.7, 0.3, 0.015)]
        att = 1.0
    out = sum(a * np.sin(2 * np.pi * f0 * k * t + r.uniform(0, 6)) * np.exp(-t / d) for k, a, d in parts)
    out += bp(r.standard_normal(n), 1500, 7000) * np.exp(-t / 0.004) * att
    return fade(out / np.abs(out).max() * 0.8, 0.0003, 0.02)

def bayan(kind='ge', f0=hz(37), bend=1.25, var=0):
    r = np.random.default_rng(2000 + var)
    n = int(0.8 * SR); t = np.arange(n) / SR
    if kind == 'ke':
        out = bp(r.standard_normal(n), 200, 1500) * np.exp(-t / 0.02) + np.sin(2 * np.pi * f0 * 1.5 * t) * np.exp(-t / 0.03)
    else:
        f = f0 * (1 + (bend - 1) * (1 - np.exp(-t / 0.12)))       # the gliding "gheee"
        out = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.35) + 0.3 * np.sin(2 * np.pi * np.cumsum(2 * f) / SR) * np.exp(-t / 0.15)
        out += bp(r.standard_normal(n), 300, 2000) * np.exp(-t / 0.005) * 0.4
    return fade(out / np.abs(out).max() * 0.8, 0.0005, 0.03)

BOLS = {'dha': [('d', 'na'), ('b', 'ge')], 'dhin': [('d', 'tin'), ('b', 'ge')], 'tin': [('d', 'tin')], 'ta': [('d', 'na')],
        'na': [('d', 'na')], 'ti': [('d', 'ti')], 'ra': [('d', 'ra')], 'ki': [('d', 'ki')], 'te': [('d', 'te')], 'ge': [('b', 'ge')],
        'ke': [('b', 'ke')]}
def bol(tr, p, name, g=0.5, var=0):
    for drum, k in BOLS[name]:
        if drum == 'd': tr.add('tabla', dayan(k, var=var % 4), p + H(tr, 0.002), g * (1.0 if k in ('na', 'tin', 'ta') else 0.6), pan=0.25)
        else: tr.add('tabla', bayan(k, var=var % 4), p + H(tr, 0.002), g * 0.9, pan=-0.2)
    tr.log(p, 1 / 16, 'tabla', None, g, name)

TEENTAL = ['dha', 'dhin', 'dhin', 'dha', 'dha', 'dhin', 'dhin', 'dha', 'dha', 'tin', 'tin', 'ta', 'ta', 'dhin', 'dhin', 'dha']
def theka(tr, a, z, g=0.45, density=1):
    """teental: 16 matras on 8th notes over 2 bars; density 2 fills the gaps with ti-ra-ki-te"""
    for b in range(a, z, 2):
        for i, nm in enumerate(TEENTAL):
            p = b + i / 8
            if p >= z: break
            bol(tr, p, nm, g, i)
            if density >= 2: bol(tr, p + 1 / 16, ('ti', 'ra', 'ki', 'te')[i % 4], g * 0.6, i)

# ---------------- sitar-like lead: pluck with slides (meend) and a buzzing bridge (jawari)
def sitar(tr, notes, gain=0.5, bus='sitar'):
    """notes: (pos, len_bars, midi, slide_from or None)"""
    if not notes: return
    p0 = notes[0][0]; p1 = notes[-1][0] + notes[-1][1] + 1.0
    i0 = tr.s(p0); n = tr.s(p1) - i0
    tgt = np.zeros(n); onset = np.zeros(n); g = np.zeros(n)
    for p, ln, m, sl in notes:
        i = tr.s(p) - i0
        tgt[i:] = np.log2(hz(m))
        if sl is None: onset[i] = 1
        else: g[i:i + int(0.25 * SR)] = np.exp(-1 / (0.06 * SR))
    from kit import _glide_var
    f = 2 ** _glide_var(tgt, g)
    ts = time_since(onset)
    x = saw(f, 0.3)
    env = np.exp(-ts / 0.9) * np.clip(ts / 0.002, 0, 1) * 0.8 + 0.2 * np.exp(-ts / 3.0)
    body = svf(x, np.minimum(f * 5 + 1800 * np.exp(-ts / 0.15), 15000), 0.9, 0) * env
    buzz = svf(x, 2300 + 600 * np.exp(-ts / 0.4), 5.0, 1) * (np.exp(-ts / 1.6)) * 0.55      # jawari ringing decays slower
    y = body + buzz
    tr.add(bus, y * gain, 0, at_sample=i0)
    for p, ln, m, sl in notes: tr.log(p, ln, 'sitar', m, 0.8, 'tihai' if sl is None else None)

RIFF = [(0, 4, 61, None), (4, 2, 62, None), (6, 2, 65, None), (8, 4, 66, None), (12, 4, 68, None),       # bar 1
        (16, 6, 69, None), (22, 2, 68, 69), (24, 4, 66, None), (28, 4, 65, 66)]                              # bar 2 (slides down)
RIFF2 = [(0, 4, 68, None), (4, 2, 69, None), (6, 2, 72, None), (8, 6, 73, None), (14, 2, 72, 73),
         (16, 4, 69, None), (20, 4, 68, None), (24, 3, 66, None), (27, 5, 62, 66)]
def riff(tr, b, which=RIFF, octave=0, gain=0.5):
    sitar(tr, [(b + st / 16, ln / 16, m + 12 * octave, sl if sl is None else sl + 12 * octave) for st, ln, m, sl in which], gain)

def tihai(tr, sam, phrase=(0, 2, 4, 6, 7, 8, 10), gap=3, notes=(73, 72, 69, 68, 66, 65, 61), gain=0.6, with_kick=True):
    L = phrase[-1] + 1
    last = 2 * (L + gap) + phrase[-1]
    start = sam - last / 16
    for k in range(3):
        for j, st in enumerate(phrase):
            p = start + (k * (L + gap) + st) / 16
            bol(tr, p, 'dha' if j in (0, len(phrase) - 1) else ('ti', 'ra', 'ki', 'ta', 'te')[j % 5], gain, j)
            m = notes[j] - (0 if k == 0 else 0)
            sitar(tr, [(p, 0.1, m, None)], 0.45)
            if with_kick and j in (0, len(phrase) - 1): kick_at(tr, p, 'psy', hz(37) * 0.75, 0.85)
    return start

def build(tr):
    N = tr.bars; K = hz(37)        # C#2 69 Hz is high: use C#1*2? psy kick at C#2 -> too high; use 'psy' tuned to 46.2*? keep C#1 = 34.6 Hz too low
    K = hz(37) * 0.75             # ~52 Hz
    tr.section('intro', 0, 32); tr.section('riff', 32, 64); tr.section('call', 64, 80); tr.section('layakari', 80, 96)
    tr.section('alaap', 96, 112); tr.section('tihai', 112, 128); tr.section('drop', 128, 160); tr.section('second tihai', 160, 176)
    tr.section('outro', 176, N)
    s1 = 128 - 38 / 16; s2 = 176 - 38 / 16
    for b in range(N):
        if 96 <= b < 116: continue
        if 116 <= b < 128 or 160 <= b < 176:
            hi = 128 if b < 128 else 176
            lo = s1 if b < 128 else s2
            for q in range(4):
                p = b + q / 4
                if p < lo - 1e-6: kick_at(tr, p, 'psy', K, 0.9)
            continue
        kicks(tr, b, b + 1, 'psy', K, 0.95, skip=(b + 0.75,) if b % 16 == 15 else ())
    hats(tr, 0, 96, 'psy', open_gain=0.42, closed_gain=0.26); hats(tr, 116, 125, 'psy', open_gain=0.45, closed_gain=0.28)
    hats(tr, 128, 158, 'psy', open_gain=0.48, closed_gain=0.3); hats(tr, 176, N, 'psy', open_gain=0.45, closed_gain=0.28)
    claps(tr, 32, 96, (1, 3), 0.45, kind='snare', tone=220); claps(tr, 128, 158, (1, 3), 0.5, kind='snare', tone=220)
    # tabla
    theka(tr, 0, 64, 0.42); theka(tr, 64, 80, 0.45)
    theka(tr, 80, 88, 0.45, density=2)
    for b in range(88, 96):                                  # layakari: triplet 16ths
        for k in range(12):
            bol(tr, b + k / 12, ('dha', 'ti', 'ra', 'ki', 'ta', 'te')[k % 6], 0.35 + 0.15 * (k % 3 == 0), k)
    for b in range(116, 124):
        div = 8 if b < 120 else 16
        for k in range(div):
            bol(tr, b + k / div, ('dha', 'ti', 'ra', 'ki')[k % 4] if div == 16 else TEENTAL[k], 0.4 + 0.03 * (b - 116), k)
    theka(tr, 128, 158, 0.42, density=2); theka(tr, 176, N, 0.4)
    # ---------------- bass: rolling C# pedal with a b2 lean (D) every 4th bar
    roots = lambda b: 37 if b % 4 != 3 else (38 if b % 8 == 3 else 37)
    cutc = tr.curve([(24, 160), (32, 270), (80, 300), (96, 260), (128, 320), (176, 280), (192, 150)])
    nr = psy_bass(tr, 24, 96, roots, cut=cutc) + psy_bass(tr, 128, 158, roots, cut=cutc) + psy_bass(tr, 176, 192, roots, cut=cutc)
    log_notes(tr, nr[::3], 'bass', 'roll')
    # ---------------- drone (tanpura-ish): C#3 G#3 C#4 plucked strings that never stop in the breakdown
    for b in range(96, 116, 2):
        for k, m in enumerate((49, 56, 61, 61)):
            p = b + k * 0.5
            L = int(0.0025 * SR); h = np.hanning(2 * L)[:L]; exc = np.concatenate([h, -0.3 * h])
            s = string(lp(exc, 3000), hz(m), 5.0, 0.6, 0.0, int(tr.dur(p, 2.5) * SR))
            tr.add('drone', s, p, 0.25, pan=(-0.4, 0.4, -0.1, 0.1)[k])
    # ---------------- sitar riff + the call as a cadence
    for b in range(32, 64, 2): riff(tr, b, RIFF if (b // 2) % 4 != 3 else RIFF2, 0, 0.5)
    for b in range(64, 80, 2):
        riff(tr, b, RIFF, 0, 0.45)
        if b % 4 == 2:     # the call: C# C# C# then up a fourth to F#
            sitar(tr, [(b + 1 + st / 16, 2 / 16, m, None) for st, m in ((0, 73), (3, 73), (6, 73), (8, 78))], 0.5)
    for b in range(128, 160, 2):
        riff(tr, b, RIFF if (b // 2) % 2 == 0 else RIFF2, 0, 0.5)
        if b >= 144:
            nt = [(b + st / 16, b + (st + ln) / 16 - 0.01, m + 12, 0.85, False, sl is not None) for st, ln, m, sl in (RIFF if (b // 2) % 2 == 0 else RIFF2)]
            place_line(tr, 'lead', nt, wave='saw', det=0.007, cutoff=2200, res=0.6, env_oct=1.0, env_dec=0.2, amp=(0.004, 0.3, 0.75, 0.1),
                       glide_t=0.05, vib=0.006, gain=0.45)
            log_notes(tr, nt, 'lead', 'tihai')
    for b in range(176, 184, 2): riff(tr, b, RIFF, 0, 0.35)
    # alaap: a slow sung line with gamakas over the drone
    AL = [(96, 4, 61), (100, 2, 62), (102, 2, 61), (104, 3, 65), (107, 1, 66), (108, 2, 68), (110, 2, 66), (112, 2, 69), (114, 2, 68)]
    for p, ln, m in AL:
        tr.add('vox', voice(m, tr.dur(p, ln), 'a', 0.85, vib=0.022, scoop=1.0, att=0.15, rel=0.6, seed=p), p, 0.5)
        tr.log(p, ln, 'vox', m, 0.85, 'alaap')
    # ---------------- the tihais
    tihai(tr, 128, gain=0.6); drop_fx(tr, 128, hz(37) / 2, 0.85)
    tihai(tr, 176, notes=(78, 77, 73, 72, 69, 68, 66), gain=0.55); drop_fx(tr, 176, hz(37) / 2, 0.6, 0.3)
    build_fx(tr, 116, 125, 49, 0.45)
    zaps(tr, 32, 96, 4, 0.2); zaps(tr, 128, 158, 4, 0.22)
    for b in (32, 64, 80, 144): crash(tr, b, 0.2)

MIX = mix(kick=dict(eq=[(52, 1.5, 1.2), (280, -4, 1.0), (4000, 1.5, 0.8)]), bass=dict(duck=0.6, duck_rel=0.12),
          tabla=dict(group='drums', hp=60, verb=('room', 0.3), comp=(-18, 2.5, 3, 60), gain=0),
          sitar=dict(group='music', hp=150, verb=('plate', 0.25), delay=(0.75, 0.3, 0.2), gain=-1),
          drone=dict(group='music', hp=90, verb=('hall', 0.4), width=0.6, gain=-4),
          lead=dict(gain=-5, delay=(0.75, 0.35, 0.25)), vox=dict(gain=0, verb=('hall', 0.5)),
          snare=dict(verb=('plate', 0.3), gain=-3), _targets=dict(drums=-19.0, music=-15.5))
