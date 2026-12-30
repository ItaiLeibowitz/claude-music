# T14 BREATH (A minor, 144 -> 148 BPM). Everything stops. The bell from the first minute rings once. Then, for the
# first time tonight, the whole anthem: a single voice over soft keys, then again with a choir. A hush on the dominant.
# Then a long build, and at the end a snare roll that speeds up until it fuses into a tone: E5, the anthem's first
# note, which is where the next track's drop begins (a nod to Pulsar, where rhythm becomes pitch).
import numpy as np
from core import hz
from kit import *
from parts import *
from themes import ANTHEM, PROG16
from mixes import mix

V = {('A', 'm'): [57, 60, 64, 67], ('F', 'M'): [53, 57, 60, 64], ('C', 'M'): [55, 60, 64, 69], ('G', 'M'): [55, 59, 62, 69],
     ('E', 'M'): [52, 56, 59, 62]}
BR = {'A': 33, 'F': 29, 'C': 36, 'G': 31, 'E': 28}

def anthem_voice(tr, a, gain=0.6, harmony=False, octave=0):
    for bar, st, ln, m in ANTHEM:
        p = a + bar + st / 16; L = ln / 16
        vw = 'a' if ln >= 6 else ('o' if st in (0, 3, 6) else 'oa')
        tr.add('vox', voice(m + 12 * octave, tr.dur(p, L), vw, 0.9, vib=0.016 if ln >= 6 else 0.006, scoop=0.6 if ln >= 6 else 0.2,
                            att=0.02, rel=0.25, seed=bar * 16 + st), p, gain, pan=0.05)
        tr.log(p, L, 'vox', m, 0.9, 'anthem')
        if harmony and ln >= 6:
            r, q = PROG16[bar]
            tones = sorted({x for v in V[(r, q)] for x in (v + 12, v + 24)})
            below = max([x for x in tones if x < m - 2] or [m - 4])
            tr.add('vox', voice(below, tr.dur(p, L), 'a', 0.7, vib=0.012, scoop=0.3, att=0.06, rel=0.3, seed=bar + 99), p, gain * 0.55, pan=-0.3)

def build(tr):
    N = tr.bars
    tr.section('breath in', 0, 16); tr.section('the anthem, alone', 16, 32); tr.section('the anthem, together', 32, 48)
    tr.section('hush', 48, 56); tr.section('build', 56, 104); tr.section('rhythm becomes pitch', 104, 120)
    # ---------------- breath in: wind, a low A, the first bell
    n = int(tr.dur(0, 20) * SR); t = np.arange(n) / SR
    wind = np.stack([svf(np.random.default_rng(1).standard_normal(n), 500 + 380 * np.sin(2 * np.pi * 0.05 * t), 1.5, 1),
                     svf(np.random.default_rng(2).standard_normal(n), 520 + 360 * np.sin(2 * np.pi * 0.06 * t + 1), 1.5, 1)])
    wind *= (np.clip(t / 6, 0, 1) * np.clip((t[-1] - t) / 8, 0, 1))[None, :] * 0.25
    tr.add('fx', wind, 0)
    tr.add('pad', pad([33, 45, 52], tr.dur(4, 14), cutoff=500, att=5.0, rel=3.0), 4, 0.6)
    for st, m, ln in ((0, 76, 2), (3, 76, 2), (6, 76, 2), (8, 81, 8)):
        p = 8 + st / 16
        tr.add('bell', fm_bell(m, tr.dur(p, ln / 16), 0.8, decay=2.6, ratio=4.0, index=1.6), p, 0.5); tr.log(p, ln / 16, 'bell', m, 0.8, 'call')
    # ---------------- the reveal: keys + pad + voice, then choir
    for a in (16, 32):
        for bar in range(16):
            r, q = PROG16[bar]; p = a + bar
            if bar % 2 == 0:
                ch = V[(r, q)]
                for k, m in enumerate(ch):
                    tr.add('keys', keys(m, tr.dur(p, 2), 0.55 + 0.1 * (a == 32)), p + k * 0.012, 0.55); tr.log(p, 2, 'keys', m, 0.6, 'prog')
                tr.add('pad', pad(ch, tr.dur(p, 2), cutoff=900 if a == 16 else 1500, att=0.8, rel=1.5), p, 0.45 if a == 16 else 0.6)
                tr.add('bass', np.sin(2 * np.pi * hz(BR[r] + 12) * np.arange(int(tr.dur(p, 2) * SR)) / SR) *
                       np.clip(np.arange(int(tr.dur(p, 2) * SR)) / SR / 0.3, 0, 1) * np.clip((tr.dur(p, 2) - np.arange(int(tr.dur(p, 2) * SR)) / SR) / 0.3, 0, 1),
                       p, 0.25 if a == 16 else 0.35)
        anthem_voice(tr, a, 0.55 if a == 16 else 0.6, harmony=(a == 32))
        if a == 32:
            for bar in range(0, 16, 2):
                r, q = PROG16[bar]
                tr.add('vox', choir([m + 12 for m in V[(r, q)][:3]], tr.dur(a + bar, 2), 'o', 0.7, att=0.6, rel=1.2, seed=bar), a + bar, 0.3)
    # heartbeat under the second pass
    for b in range(32, 56):
        tr.add('kick', kick('mt', hz(33)), b, 0.3); tr.add('kick', kick('mt', hz(33)), b + 0.19, 0.18)
    # ---------------- hush on the dominant
    tr.add('pad', pad([52, 56, 59, 62, 64], tr.dur(48, 8), cutoff=1200, att=0.5, rel=2.5), 48, 0.7); tr.log(48, 8, 'pad', 52, 0.7)
    tr.add('vox', choir([68, 71, 76], tr.dur(48, 8), 'a', 0.8, att=1.0, rel=2.0, seed=5), 48, 0.4)
    drop_fx(tr, 48, 41.2, 0.5, 0.25)
    # ---------------- the build
    K = hz(33)
    for b in range(56, 104):
        if b < 72: kick_at(tr, b, 'big', K, 0.8); kick_at(tr, b + 0.5, 'big', K, 0.6)
        elif b < 88: kicks(tr, b, b + 1, 'big', K, 0.85)
        else: kicks(tr, b, b + 1, 'big', K, 0.92)
    claps(tr, 56, 72, (2,), 0.55); claps(tr, 72, 104, (1, 3), 0.55)
    hats(tr, 72, 88, 'off', open_gain=0.4, closed_gain=0); hats(tr, 88, 104, 'psy', open_gain=0.45, closed_gain=0.3)
    for b in range(56, 104, 2):
        r, q = PROG16[(b - 56) % 16]
        tr.add('pad', pad(V[(r, q)], tr.dur(b, 2), cutoff=700 + 25 * (b - 56), att=0.3, rel=1.0), b, 0.55)
    # bass: long notes, then off-beats, then rolling
    nb = []
    for b in range(56, 104):
        r = BR[PROG16[(b - 56) % 16][0]]
        if b < 72: nb.append((b, b + 0.9, r, 0.8, False, False))
        elif b < 88: nb += [(b + q / 4 + 0.125, b + q / 4 + 0.22, r, 0.9, False, False) for q in range(4)]
        else: nb += [(b + q / 4 + s / 16, b + q / 4 + s / 16 + 0.045, r, 0.85, False, False) for q in range(4) for s in (1, 2, 3)]
    place_line(tr, 'bass', nb, wave='saw', cutoff=1.0, res=1.2, env_oct=2.2, env_dec=0.06, amp=(0.002, 0.1, 0.65, 0.02), sub=0.8, drive=1.6,
               cut_curve=tr.curve([(56, 120), (72, 180), (88, 230), (104, 260)]))
    log_notes(tr, nb[::2], 'bass')
    # the call, growing: pluck -> supersaw
    for b in range(56, 104, 2):
        for st, m, ln in ((0, 76, 2), (3, 76, 2), (6, 76, 2), (8, 81, 8)):
            p = b + st / 16
            if b < 72: sig = pluck(m, tr.dur(p, ln / 16), 0.8, cutoff=900 + 40 * (b - 56), dec=0.12)
            else: sig = supersaw(m, tr.dur(p, ln / 16), 0.8, cutoff=1500 + 60 * (b - 72), bend_from=76 if m == 81 else None)
            tr.add('lead', sig, p, 0.45 if b < 72 else 0.4); tr.log(p, ln / 16, 'lead', m, 0.8, 'call')
    snare_roll(tr, 96, 104, 0.4, 4, 16)
    build_fx(tr, 88, 104, 45, 0.4)
    # ---------------- rhythm becomes pitch
    spin_roll(tr, 104, 120, hz(76), gain=0.55, bus='spin')
    tr.add('fx', riser(tr.dur(104, 16), start=200, end=12000, m0=None, noise=1.0, curve=2.5), 104, 0.45)
    for b in range(104, 112): kicks(tr, b, b + 1, 'big', K, 0.9)
    for b in range(112, 116): kicks(tr, b, b + 1, 'big', K, 0.9, pattern=(0, 1, 2, 3))
    for b in range(104, 116, 2):
        tr.add('pad', pad(V[('E', 'M')] if b >= 112 else V[('A', 'm')], tr.dur(b, 2), cutoff=1500 + 200 * (b - 104), att=0.2, rel=0.5), b, 0.5)

MIX = mix(spin=dict(group='music', hp=60, verb=('plate', 0.15), gain=-1), keys=dict(group='music', hp=120, verb=('hall', 0.35), width=0.5, gain=-2),
          vox=dict(gain=0, verb=('hall', 0.5), delay=(0.75, 0.25, 0.15)), bell=dict(gain=0), bass=dict(duck=0.7, duck_rel=0.2),
          kick=dict(eq=[(56, 1.5, 1.2), (280, -4, 1.0), (4000, 1.5, 0.8)]), _targets=dict(music=-15.0))
