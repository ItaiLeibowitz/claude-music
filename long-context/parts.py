# Reusable musical parts: drum patterns with fills, bass/arp/acid pattern makers, builds and drops.
import numpy as np
from core import SR, hz, Track, euclid
from kit import *

def H(tr, x=0.002):
    """small human timing jitter in bars (x seconds)"""
    return tr.rng.normal(0, x) / (4 * tr.beat())

# ------------------------------------------------------------------ drums
def kicks(tr, a, z, kind='mt', root=55.0, gain=0.9, skip=(), pattern='4', var=0, layer='kick'):
    """four on the floor from bar a to z. skip: set of local beat positions (float bars) to leave out.
    pattern '4' = every beat; '1-3' = beats 1 and 3; 'off' handled elsewhere."""
    beats = {'4': (0, 1, 2, 3), '1-3': (0, 2), '1': (0,)}[pattern] if isinstance(pattern, str) else pattern
    for b in range(a, z):
        for q in beats:
            p = b + q / 4
            if any(abs(p - s) < 1e-6 for s in skip): continue
            tr.add('kick', kick(kind, root, var), p, gain); tr.kicks.append(tr.s(p))
            tr.log(p, 0.0625, layer, None, gain)

def kick_at(tr, p, kind='mt', root=55.0, gain=0.9, var=0):
    tr.add('kick', kick(kind, root, var), p, gain); tr.kicks.append(tr.s(p)); tr.log(p, 0.0625, 'kick', None, gain)

def claps(tr, a, z, beats=(1, 3), gain=0.6, kind='clap', var=None, skip=(), layer='clap', bus='clap', tone=190.0, step_off=0.0):
    for b in range(a, z):
        for q in beats:
            p = b + q / 4 + step_off / 16
            if any(abs(p - s) < 1e-6 for s in skip): continue
            v = (b + q) % 3 if var is None else var
            smp = clap(v) if kind == 'clap' else snare(v, tone) if kind == 'snare' else rim(1000.0, v)
            tr.add(bus, smp, p + H(tr, 0.001), gain); tr.log(p, 0.0625, layer, None, gain)

def hats(tr, a, z, style='mt', gain=1.0, swing=0.0, open_gain=0.5, closed_gain=0.3, ride=0.0, shaker_g=0.0, bus='hats',
         density=1.0, pan=-0.15):
    """styles: mt (16ths, accented), tk (offbeat open + 16ths), psy (straight 16ths, open offbeats), off (only open offbeats),
    8 (eighths), sparse"""
    acc = dict(mt=(0.45, 0.25, 1.0, 0.35), tk=(0.35, 0.22, 0.9, 0.3), psy=(0.55, 0.4, 0.95, 0.45), off=(0, 0, 0, 0),
               sparse=(0, 0, 0.6, 0), ar=(0.5, 0.3, 0.8, 0.4), **{'8': (0.6, 0, 0.5, 0)})
    a_ = acc.get(style, acc['mt'])
    for b in range(a, z):
        for q in range(4):
            for s in range(4):
                v = a_[s] * closed_gain * gain
                if v <= 0 or (density < 1 and tr.rng.random() > density): continue
                sw = swing if s % 2 == 1 else 0.0
                p = b + q / 4 + (s + sw) / 16
                tr.add(bus, hat('c', (b * 7 + q * 3 + s) % 6) * (0.85 + 0.3 * tr.rng.random()), p + H(tr, 0.0015), v, pan=pan + 0.1 * (s % 2))
            if open_gain and style in ('mt', 'tk', 'psy', 'off', 'ar'):
                p = b + q / 4 + 2 / 16
                tr.add(bus, hat('o', (b + q) % 3), p + H(tr, 0.001), open_gain * gain, pan=0.12)
                tr.log(p, 0.0625, 'hat', None, open_gain * gain)
            if ride:
                p = b + q / 4 + 2 / 16
                tr.add('ride', hat('ride', (b + q) % 4), p, ride * gain * (1.0 if q % 2 else 0.85), pan=0.3)
                if q == 0: tr.add('ride', hat('ride', 5), b + q / 4, ride * gain * 0.55, pan=0.3)
            if shaker_g:
                for s in range(4):
                    p = b + q / 4 + (s + (swing if s % 2 else 0)) / 16
                    tr.add('perc', shaker((b + q + s) % 8), p + H(tr, 0.002), shaker_g * gain * (1.0, 0.5, 0.8, 0.55)[s], pan=0.35)

def crash(tr, p, gain=0.45, pan=0.0):
    tr.add('fx', hat('crash', int(p) % 3), p, gain, pan=pan); tr.log(p, 1.0, 'crash', None, gain)

def perc_loop(tr, a, z, pattern, gain=1.0, swing=0.0, bus='perc'):
    """pattern: list of (step16, sound, args, vel, pan) over one bar (or 2 bars if step >= 16)"""
    span = 2 if any(st >= 16 for st, *_ in pattern) else 1
    for b in range(a, z, span):
        for st, snd, args, vel, pn in pattern:
            p = b + (st + (swing if st % 2 else 0)) / 16
            if p >= z: continue
            smp = {'conga': lambda: conga(*args), 'tom': lambda: tom(*args), 'rim': lambda: rim(*args), 'cow': lambda: cowbell(),
                   'tamb': lambda: hat('tamb', args[0] if args else 0), 'shaker': lambda: shaker(args[0] if args else 0),
                   'clap': lambda: clap(args[0] if args else 0), 'snare': lambda: snare(*args)}[snd]()
            tr.add(bus, smp, p + H(tr, 0.002), vel * gain * (0.9 + 0.2 * tr.rng.random()), pan=pn)
            tr.log(p, 0.0625, 'perc', None, vel * gain, extra=snd)

def snare_roll(tr, a, z, gain=0.55, start_div=4, end_div=32, rise=True, kind='snare', tone=200.0, pitch_up=0.0, bus='drums_fx'):
    """classic build roll: divisions per bar go from start_div to end_div; velocity rises"""
    p = float(a); L = z - a
    while p < z - 1e-6:
        u = (p - a) / L
        div = start_div * (end_div / start_div) ** u
        div = 2 ** np.round(np.log2(div))
        v = gain * (0.35 + 0.65 * u if rise else 1.0)
        smp = snare(int(p * 16) % 3, tone * (1 + pitch_up * u)) if kind == 'snare' else clap(int(p * 16) % 3)
        tr.add(bus, smp, p, v, pan=0.0); tr.log(p, 1 / div, 'roll', None, v)
        p += 1.0 / div

def spin_roll(tr, a, z, f_end, gain=0.5, bus='drums_fx', tone=210.0, curve=2.6):
    """Pulsar nod: a snare roll whose rate climbs from 16ths until the hits fuse into a tone at f_end (Hz) at bar z.
    Each hit is a short snare 'pulsaret' whose length shrinks with the rate, so rhythm becomes pitch."""
    t0 = float(tr.t(a)); t1 = float(tr.t(z)); n = int((t1 - t0) * SR); t = np.arange(n) / SR; u = t / (t1 - t0)
    r0 = 4.0 / (4 * tr.beat(a) / 4) / 4 * 4    # 16ths per second
    r0 = 1.0 / (tr.beat(a) / 4)
    octs = np.log2(f_end / r0)
    rate = r0 * 2 ** (octs * u ** curve)
    ph = np.cumsum(rate) / SR; frac = ph % 1.0
    # pulsaret: noise+tone burst whose duty shrinks as rate rises
    r_ = np.random.default_rng(5)
    nz = bp(r_.standard_normal(n), 1500, 8000)
    tone_ = np.sin(2 * np.pi * np.cumsum(tone * (1 + 0.0 * u)) / SR)
    dec = np.maximum(0.05 / (1 + rate / 12), 0.25 / rate)
    tsince = frac / rate
    env = np.exp(-tsince / dec)
    fuse = np.clip((rate - 25) / 120, 0, 1)
    sig = (nz * 0.8 + tone_ * 0.5) * env * (1 - fuse) + np.sin(2 * np.pi * ph) * fuse * 0.9
    sig *= (0.3 + 0.7 * u) * gain
    tr.add(bus, sig, a)
    idx = np.nonzero(np.diff(np.floor(ph)) > 0)[0][::4]
    for i in idx[:400]: tr.log(float(tr.tm.bar_at(t0 + tr.t0 + i / SR)) - tr.b0, 0.01, 'roll', None, gain)

def build_fx(tr, a, z, root_m=45, gain=0.5, pitch=True):
    tr.add('fx', riser(tr.dur(a, z - a), m0=root_m if pitch else None, octaves=3), a, gain)
    tr.log(a, z - a, 'riser', root_m, gain)

def drop_fx(tr, p, root_hz=55.0, gain=0.7, crash_g=0.45):
    tr.add('fx', impact(root_hz), p, gain); crash(tr, p, crash_g); tr.log(p, 2.0, 'impact', None, gain)

def down_fx(tr, p, bars=2, gain=0.35):
    tr.add('fx', downlifter(tr.dur(p, bars)), p, gain); tr.log(p, bars, 'down', None, gain)

# ------------------------------------------------------------------ bass / line patterns
def bass_pattern(a, z, roots, pat='kbbb', gate=0.7, vel=(1.0, 0.75, 0.85), octave_hits=(), skip_bars=(), ghost=None,
                 slide_steps=()):
    """roots: function(bar)->midi or list cycled per bar. pat: kbbb (16ths 2-4 of each beat), off8 (offbeat 8ths),
    roll (all 16ths except the kick), gallop (16ths 3,4), custom list of (step, interval, vel)."""
    out = []
    steps = {'kbbb': [(q * 4 + s, 0, vel[s - 1]) for q in range(4) for s in (1, 2, 3)],
             'off8': [(q * 4 + 2, 0, 1.0) for q in range(4)],
             'gallop': [(q * 4 + s, 0, (0.8, 1.0)[s - 2]) for q in range(4) for s in (2, 3)],
             'roll': [(q * 4 + s, 0, (0.7, 1.0, 0.8)[s - 1]) for q in range(4) for s in (1, 2, 3)]}.get(pat, pat) if isinstance(pat, str) else pat
    for b in range(a, z):
        if b in skip_bars: continue
        r = roots(b) if callable(roots) else roots[(b - a) % len(roots)]
        for st, iv, v in steps:
            p = b + st / 16
            m = r + iv + (12 if (b % 4, st) in octave_hits else 0)
            out.append((p, p + gate / 16, m, v, False, st in slide_steps))
    return out

def seq(a, z, bar_fn):
    """bar_fn(b) -> list of (step, len16, midi, vel, acc, slide) ; returns mono_line notes"""
    out = []
    for b in range(a, z):
        for st, ln, m, v, ac, sl in bar_fn(b):
            p = b + st / 16; out.append((p, p + ln / 16, m, v, ac, sl))
    return out

def log_notes(tr, notes, layer, theme=None):
    for a, z, m, v, ac, sl in notes: tr.log(a, z - a, layer, m, v, theme)

# ------------------------------------------------------------------ poly placement helpers
def play(tr, bus, fn, notes, layer, theme=None, pan=0.0, gain=1.0):
    """notes: list of (pos, len_bars, midi, vel); fn(m, dur_s, vel) -> signal"""
    for p, ln, m, v in notes:
        sig = fn(m, tr.dur(p, ln), v)
        tr.add(bus, sig, p, gain, pan=pan); tr.log(p, ln, layer, m, v, theme)

def chords(tr, bus, fn, items, layer, theme=None, gain=1.0):
    """items: list of (pos, len_bars, [midis], vel); fn(notes, dur_s, vel) -> signal"""
    for p, ln, ms, v in items:
        sig = fn(ms, tr.dur(p, ln), v)
        tr.add(bus, sig, p, gain)
        for m in ms: tr.log(p, ln, layer, m, v, theme)

# ------------------------------------------------------------------ psytrance helpers
PSY_RIFF = [  # theme 4 (2 bars), in semitones from the root (F#3 = 0 in F# minor); accents 0 3 6 8 spell the call
    [(0, 12, 1), (1, 0, 0), (2, 1, 0), (3, 12, 1), (4, 0, 0), (5, 3, 0), (6, 12, 1), (7, 0, 0), (8, 17, 1), (9, 15, 0), (10, 0, 0),
     (11, 1, 0), (12, 7, 0), (13, 0, 0), (14, 3, 0), (15, 1, 0)],
    [(0, 12, 1), (1, 0, 0), (2, 1, 0), (3, 12, 1), (4, 0, 0), (5, 3, 0), (6, 12, 1), (7, 0, 0), (8, 10, 1), (9, 8, 0), (10, 7, 0),
     (11, 5, 0), (12, 3, 0), (13, 1, 0), (14, 3, 0), (15, 7, 0)]]

def psy_bass(tr, a, z, root_fn, gain=1.0, pattern=(1, 2, 3), drop_last_beat_every=16, oct_moves=True, cut=1.0, bus='bass', **kw):
    """kick-bass-bass-bass. root_fn(b) -> midi. The last beat of every N bars is left empty (classic psy fill)."""
    notes = []
    for b in range(a, z):
        r = root_fn(b)
        for q in range(4):
            if drop_last_beat_every and (b - a) % drop_last_beat_every == drop_last_beat_every - 1 and q == 3: continue
            for s in pattern:
                m = r
                if oct_moves and b % 4 == 3 and q == 3 and s == 3: m = r + 12
                if oct_moves and b % 8 == 7 and q == 2 and s == 3: m = r + 1
                p = b + q / 4 + s / 16
                notes.append((p, p + 0.75 / 16, m, (0.85, 0.75, 0.95)[s - 1] if len(pattern) == 3 else 0.9, False, False))
    p = dict(wave='saw', cutoff=1.0, res=1.6, env_oct=2.7, env_dec=0.038, amp=(0.0008, 0.05, 0.6, 0.008), sub=0.65, drive=2.2)
    p.update(kw)
    cc = cut if not np.isscalar(cut) else None
    place_line(tr, bus, notes, cut_curve=(cc if cc is not None else np.full(tr.n, 260.0 * cut)), gain=gain, **p)
    return notes

def zaps(tr, a, z, every=2, gain=0.3, bus='fx'):
    for b in range(a, z, every):
        p = b + 14 / 16
        tr.add(bus, zap(3000 + 500 * (b % 3), 120, 0.3), p, gain, pan=0.5 * np.sin(b)); tr.log(p, 0.1, 'zap', None, gain)
