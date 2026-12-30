# T15 ANTHEM (A minor, 148 BPM). The drop the whole night has been hiding: theme 1 in full on a wide supersaw, over a
# rolling bass and trance-gated chords. A sing-along breakdown where many voices sing the call. A second drop with the
# melody in thirds and the pulse arp from track 2 underneath.
import numpy as np
from core import hz
from kit import *
from parts import *
from themes import ANTHEM, PROG16, arp_notes
from mixes import mix

V = {('A', 'm'): [57, 60, 64, 67], ('F', 'M'): [53, 57, 60, 64], ('C', 'M'): [55, 60, 64, 69], ('G', 'M'): [55, 59, 62, 69],
     ('E', 'M'): [52, 56, 59, 62]}
BR = {'A': 33, 'F': 29, 'C': 36, 'G': 31, 'E': 28}
AR = {'A': 57, 'F': 53, 'C': 60, 'G': 55, 'E': 52}
GATE = [0, 3, 6, 8, 11, 14]

def ch(b, a0=16): return PROG16[(b - a0) % 16]

def anthem_lead(tr, a, gain=0.5, octave=0, thirds=False, bus='lead', cut=4200):
    for bar, st, ln, m in ANTHEM:
        p = a + bar + st / 16; L = ln / 16
        mm = m + 12 * octave
        sig = supersaw(mm, tr.dur(p, L), 0.95, voices=7, spread=0.014, cutoff=cut, env_oct=1.0, rel=0.3,
                       bend_from=(mm - 5 if (st == 8 and ln >= 6) else None), vib=0.004 if ln >= 6 else 0)
        tr.add(bus, sig, p, gain); tr.log(p, L, bus, mm, 0.95, 'anthem')
        if thirds and ln >= 2:
            r, q = PROG16[bar]
            tones = sorted({x for v in V[(r, q)] for x in (v + 12, v + 24)})
            below = max([x for x in tones if x < mm - 2] or [mm - 4])
            tr.add('lead2', supersaw(below, tr.dur(p, L), 0.8, voices=5, cutoff=cut * 0.8, rel=0.3), p, gain * 0.5)

def build(tr):
    N = tr.bars; K = hz(33)
    tr.section('the spin', 0, 16); tr.section('ANTHEM', 16, 48); tr.section('groove', 48, 64); tr.section('sing-along', 64, 80)
    tr.section('build', 80, 96); tr.section('anthem in thirds', 96, 128); tr.section('tension', 128, 144); tr.section('last time', 144, 160)
    tr.section('outro', 160, N)
    tr.add('fx', reverse_crash(tr.dur(14, 2)), 14, 0.35)
    for b in range(16, N):
        if 64 <= b < 76: continue
        if 76 <= b < 80: kicks(tr, b, b + 1, 'big', K, 0.8, pattern='1-3'); continue
        if 128 <= b < 144 and b % 4 == 3: kicks(tr, b, b + 1, 'big', K, 0.9, pattern='1-3'); continue
        kicks(tr, b, b + 1, 'big', K, 0.95, skip=(b + 0.75,) if b % 16 == 15 else ())
    hats(tr, 16, 64, 'psy', open_gain=0.5, closed_gain=0.3); hats(tr, 80, N, 'psy', open_gain=0.5, closed_gain=0.3)
    hats(tr, 16, 48, 'off', open_gain=0, closed_gain=0, ride=0.26); hats(tr, 96, 128, 'off', open_gain=0, closed_gain=0, ride=0.28)
    hats(tr, 144, 160, 'off', open_gain=0, closed_gain=0, ride=0.28)
    claps(tr, 16, 64, (1, 3), 0.6); claps(tr, 80, N, (1, 3), 0.6)
    # ---------------- bass: rolling, following the anthem's chords
    def br(b): return BR[ch(b)[0]]
    cutc = tr.curve([(16, 300), (48, 280), (64, 200), (80, 220), (96, 320), (128, 260), (144, 320), (176, 260), (200, 150)])
    nr = psy_bass(tr, 16, 64, br, cut=cutc, drop_last_beat_every=16, oct_moves=False) + psy_bass(tr, 80, 200, br, cut=cutc, drop_last_beat_every=16,
                                                                                               oct_moves=False)
    log_notes(tr, nr[::3], 'bass', 'roll')
    # ---------------- harmony: pads + trance-gated chords
    for b in range(16, 176, 2):
        r, q = ch(b)
        c, g = (1100, 0.9) if 64 <= b < 80 else (2000, 0.5)
        tr.add('pad', pad(V[(r, q)], tr.dur(b, 2), cutoff=c, att=0.25, rel=1.0), b, g); tr.log(b, 2, 'pad', V[(r, q)][0], g, 'prog')
    for a, z in ((16, 48), (96, 128), (144, 160)):
        for b in range(a, z):
            r, q = ch(b); v = [m + 12 for m in V[(r, q)][1:]]
            for st in GATE:
                p = b + st / 16
                for m in v: tr.add('gate', supersaw(m, tr.dur(p, 2 / 16), 0.55, voices=5, cutoff=2400, env_oct=1.0, rel=0.05, octave_sub=0), p, 0.16)
                tr.log(p, 2 / 16, 'gate', v[-1], 0.5)
    # ---------------- the anthem
    anthem_lead(tr, 16, 0.5); anthem_lead(tr, 32, 0.52)
    anthem_lead(tr, 96, 0.5, thirds=True); anthem_lead(tr, 112, 0.5, octave=0, thirds=True)
    anthem_lead(tr, 112, 0.22, octave=1, bus='lead2')
    for bar, st, ln, m in ANTHEM:                      # last time: the answer half only, an octave up
        if bar < 8: continue
        p = 144 + bar - 8 + st / 16
        tr.add('lead', supersaw(m + 12, tr.dur(p, ln / 16), 0.9, cutoff=4800), p, 0.42); tr.log(p, ln / 16, 'lead', m + 12, 0.9, 'anthem')
    # the pulse arp under drop 2
    for b in range(96, 128):
        r, q = ch(b); ns = arp_notes(AR[r], q)
        for s in range(16):
            p = b + s / 16
            tr.add('arp', pluck(ns[s], tr.dur(p, 1.2 / 16), 0.8 if s in (0, 3, 6, 8) else 0.5, cutoff=1800, dec=0.05, res=1.8), p, 0.4,
                   pan=0.25 if s % 2 else -0.25)
    # ---------------- groove: the call as a chant
    for b in range(48, 64, 2):
        r, q = ch(b); hi = V[(r, q)][2] + 12
        for st, m, ln, v in ((0, 76, 2, 'o'), (3, 76, 2, 'o'), (6, 76, 2, 'o'), (8, 81, 7, 'oa')):
            p = b + st / 16
            tr.add('vox', voice(m, tr.dur(p, ln / 16), v, 0.9, scoop=0.5, seed=st), p, 0.5); tr.log(p, ln / 16, 'vox', m, 0.9, 'call')
    # ---------------- sing-along: keys play the anthem, many voices sing the call
    for bar, st, ln, m in ANTHEM:
        p = 64 + bar + st / 16
        tr.add('keys', keys(m, tr.dur(p, ln / 16), 0.75), p, 0.55); tr.log(p, ln / 16, 'keys', m, 0.75, 'anthem')
    for b in range(64, 80, 2):
        for st, m, ln, v in ((0, 76, 2, 'o'), (3, 76, 2, 'o'), (6, 76, 2, 'o'), (8, 81, 8, 'oa')):
            p = b + st / 16
            tr.add('crowd', choir([m - 12, m, m - 5 if m == 81 else m - 4], tr.dur(p, ln / 16), v, 0.9, voices=4, att=0.02, rel=0.3, seed=st + b),
                   p, 0.45)
            tr.log(p, ln / 16, 'crowd', m, 0.9, 'call')
    # ---------------- builds and drops
    build_fx(tr, 72, 80, 45, 0.5); snare_roll(tr, 76, 80, 0.5, 8, 32); drop_fx(tr, 80, 55.0, 0.6, 0.3)
    build_fx(tr, 88, 96, 45, 0.55); snare_roll(tr, 92, 96, 0.5, 4, 32); drop_fx(tr, 96, 55.0, 0.9)
    build_fx(tr, 140, 144, 45, 0.45); drop_fx(tr, 144, 55.0, 0.8)
    drop_fx(tr, 16, 55.0, 1.0, 0.5)
    down_fx(tr, 64, 2, 0.4)
    for b in (32, 48, 112, 128, 160, 176): crash(tr, b, 0.22)

MIX = mix(kick=dict(eq=[(56, 1.5, 1.2), (280, -4, 1.0), (4000, 1.5, 0.8)]), bass=dict(duck=0.6, duck_rel=0.12),
          lead=dict(hp=200, duck=0.3, verb=('hall', 0.3), delay=(0.75, 0.3, 0.18), width=0.6, gain=-1),
          lead2=dict(hp=250, duck=0.3, verb=('hall', 0.35), width=0.8, gain=-5), gate=dict(group='music', hp=300, duck=0.5, width=0.8, gain=-7),
          keys=dict(group='music', hp=120, verb=('hall', 0.35), width=0.5, gain=-1), crowd=dict(group='music', hp=150, verb=('hall', 0.45), width=0.7, gain=-1),
          arp=dict(gain=-8), _targets=dict(music=-14.5))
