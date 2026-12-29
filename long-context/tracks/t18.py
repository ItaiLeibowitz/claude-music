# T18 ALL AT ONCE (A minor -> A major, 150 BPM). Every theme of the night returns in A, one per phrase, until the whole
# context is sounding: the rolling bass, the acid riff (t7), the stab (t5), the pulse arp (t2), the chant (t3), the psy
# riff (t9), the first bell (t1), and on top the anthem (t15). Then silence, the anthem in A MAJOR, and the last drop.
import numpy as np
from core import hz
from kit import *
from parts import *
from themes import ANTHEM, PROG16, ACID, arp_notes
from mixes import mix

V = {('A', 'm'): [57, 60, 64, 67], ('F', 'M'): [53, 57, 60, 64], ('C', 'M'): [55, 60, 64, 69], ('G', 'M'): [55, 59, 62, 69],
     ('E', 'M'): [52, 56, 59, 62], ('A', 'M'): [57, 61, 64, 68], ('F#', 'm'): [54, 57, 61, 64], ('C#', 'm'): [56, 61, 64, 68],
     ('A/C#', 'M'): [49, 57, 61, 64, 68]}
BR = {'A': 33, 'F': 29, 'C': 36, 'G': 31, 'E': 28, 'F#': 30, 'C#': 37, 'A/C#': 37}
AR = {'A': 57, 'F': 53, 'C': 60, 'G': 55, 'E': 52, 'F#': 54, 'C#': 61, 'A/C#': 57}
MAJ = [('A', 'M'), ('A', 'M'), ('F#', 'm'), ('F#', 'm'), ('C#', 'm'), ('C#', 'm'), ('E', 'M'), ('E', 'M'),
       ('A', 'M'), ('A', 'M'), ('F#', 'm'), ('F#', 'm'), ('A/C#', 'M'), ('A/C#', 'M'), ('E', 'M'), ('E', 'M')]
TO_MAJ = {72: 73, 77: 78, 79: 80, 84: 85, 60: 61, 65: 66, 67: 68}          # C->C#, F->F#, G->G#
STAB = [(2, 1.5, 1.0), (5, 1.5, 0.8), (8, 1.0, 0.9), (10, 2.0, 1.0), (13, 2.0, 0.8)]
CALLS = {'A': (76, 81), 'F': (72, 77), 'C': (67, 72), 'G': (74, 79), 'E': (71, 76), 'F#': (73, 78), 'C#': (68, 73), 'A/C#': (76, 81)}

def ch(b, major=False):
    return (MAJ if major else PROG16)[(b - 16) % 16]

def anthem(tr, a, gain=0.5, major=False, octave=0, bus='lead', cut=4500, half=None):
    for bar, st, ln, m in ANTHEM:
        if half == 'answer' and bar < 8: continue
        mm = (TO_MAJ.get(m, m) if major else m) + 12 * octave
        p = a + (bar - (8 if half == 'answer' else 0)) + st / 16; L = ln / 16
        sig = supersaw(mm, tr.dur(p, L), 0.95, voices=7, spread=0.014, cutoff=cut, env_oct=1.0, rel=0.3,
                       bend_from=(mm - 5 if (st == 8 and ln >= 6) else None), vib=0.004 if ln >= 6 else 0)
        tr.add(bus, sig, p, gain); tr.log(p, L, bus, mm, 0.95, 'anthem')

def build(tr):
    N = tr.bars; K = hz(33)
    tr.section('roll', 0, 32); tr.section('acid', 32, 40); tr.section('stab', 40, 48); tr.section('pulse', 48, 56)
    tr.section('chant', 56, 64); tr.section('psy riff', 64, 72); tr.section('first token', 72, 80); tr.section('ALL AT ONCE', 80, 96)
    tr.section('silence', 96, 104); tr.section('A major', 104, 120); tr.section('build', 120, 128); tr.section('LAST DROP', 128, 176)
    tr.section('outro', 176, N)
    for b in range(N):
        if 96 <= b < 120: continue
        if 120 <= b < 124: kicks(tr, b, b + 1, 'big', K, 0.85, pattern='1-3'); continue
        if b >= 236: continue
        kicks(tr, b, b + 1, 'big', K, 0.96, skip=(b + 0.75,) if (b % 16 == 15 and b != 79) else ())
    hats(tr, 16, 96, 'psy', open_gain=0.5, closed_gain=0.3); hats(tr, 124, 232, 'psy', open_gain=0.52, closed_gain=0.32)
    hats(tr, 48, 96, 'off', open_gain=0, closed_gain=0, ride=0.27); hats(tr, 128, 176, 'off', open_gain=0, closed_gain=0, ride=0.3)
    claps(tr, 24, 96, (1, 3), 0.6); claps(tr, 124, 208, (1, 3), 0.6)
    # ---------------- theme 5: the roll (minor, then major)
    cutc = tr.curve([(0, 120), (16, 220), (32, 300), (80, 330), (96, 200), (124, 250), (128, 340), (176, 300), (224, 150)])
    nr = psy_bass(tr, 0, 96, lambda b: BR[ch(b)[0]], cut=cutc, oct_moves=False) + \
         psy_bass(tr, 124, 128, lambda b: BR['A'], cut=cutc, oct_moves=False, drop_last_beat_every=4) + \
         psy_bass(tr, 128, 224, lambda b: BR[ch(b, True)[0]] if b < 176 else BR['A'], cut=cutc, oct_moves=False)
    log_notes(tr, nr[::3], 'bass', 'roll')
    # ---------------- theme 3: acid (A pedal; E on the E bars)
    acut = tr.curve([(32, 300), (40, 700), (64, 1200), (80, 1500), (96, 600)])
    na = []
    for b in range(32, 96):
        r = 40 if ch(b)[0] == 'E' else 45
        for st, iv, ac, sl in ACID:
            p = b + st / 16; na.append((p, p + (1.0 if sl else 0.55) / 16, r + iv, 0.9, bool(ac), bool(sl)))
    place_line(tr, 'acid', na, wave='saw', cutoff=1.0, res=3.3, env_oct=3.0, env_dec=0.15, acc_oct=1.5, drive=2.6, amp=(0.002, 0.22, 0.8, 0.01),
               glide_t=0.04, cut_curve=acut, gain=1.0)
    log_notes(tr, [n for n in na if n[4]], 'acid', 'acid')
    # ---------------- theme 7: the stab
    def stabs(a, z, major=False, g=0.32):
        for b in range(a, z):
            r, q = ch(b, major); chd = [m + 12 for m in V[(r, q)][-4:]]
            for st, ln, v in STAB:
                p = b + st / 16
                tr.add('stab', stab(chd, tr.dur(p, ln / 16), v * 0.85, cutoff=1300, env_oct=2.4, dec=0.07, res=1.4), p, g)
                tr.log(p, ln / 16, 'stab', chd[-1], v, 'stab')
    stabs(40, 96); stabs(128, 176, True, 0.26)
    # ---------------- theme 2: the pulse
    def pulse(a, z, major=False, g=0.4, cut=1800):
        for b in range(a, z):
            r, q = ch(b, major); ns = arp_notes(AR[r], 'm' if q == 'm' else 'M')
            for s in range(16):
                p = b + s / 16; acc = s in (0, 3, 6, 8)
                tr.add('arp', pluck(ns[s], tr.dur(p, 1.2 / 16), 0.85 if acc else 0.5, cutoff=cut, dec=0.05, res=1.8), p, g, pan=0.25 if s % 2 else -0.25)
                if acc: tr.log(p, 1 / 16, 'arp', ns[s], 0.8, 'pulse')
    pulse(48, 96); pulse(128, 208, True, 0.36, 2200)
    # ---------------- theme 6: the chant (the call on every other bar, following the chords)
    def chant(a, z, major=False, g=0.48):
        for b in range(a, z, 2):
            r, q = ch(b, major); m0, m1 = CALLS[r]
            for st, m, ln, v in ((0, m0, 2, 'o'), (3, m0, 2, 'o'), (6, m0, 2, 'o'), (8, m1, 7, 'oa')):
                p = b + st / 16
                tr.add('vox', voice(m, tr.dur(p, ln / 16), v, 0.95, vib=0.01, scoop=0.5, seed=st), p, g); tr.log(p, ln / 16, 'vox', m, 0.95, 'call')
    chant(56, 96); chant(128, 176, True, 0.42)
    # clap-12 (t5) and dotted toms (t6) as percussion callbacks
    for b in range(56, 96):
        for st in range(16):
            k = ((b - 56) * 16 + st) % 12
            if [1, 1, 1, 0, 1, 1, 0, 1, 0, 1, 1, 0][k]:
                tr.add('perc', clap((b + st) % 3, tight=0.7, room=0.06), b + st / 16, 0.22, pan=0.4)
    for b in range(64, 96):
        for k in range(6):
            st = k * 3
            if st >= 16: break
            tr.add('perc', tom(hz((40, 45, 47, 40, 52, 45)[k]), 0.25), b + st / 16, 0.3, pan=(-0.4, 0.3, -0.2, 0.4, -0.3, 0.2)[k])
    # ---------------- theme 4: psy riff (natural minor, A pedal)
    pcut = tr.curve([(64, 600), (72, 1200), (80, 1500), (96, 700)])
    npr = []
    for b in range(64, 96):
        r = 52 if ch(b)[0] == 'E' else 57
        for st, iv, ac in PSY_RIFF[b % 2]:
            iv = {1: 2, 8: 8, 13: 14}.get(iv, iv)
            p = b + st / 16; npr.append((p, p + 0.65 / 16, r + iv, 0.9 if ac else 0.6, bool(ac), False))
    place_line(tr, 'acid2', npr, wave='saw', cutoff=1.0, res=3.0, env_oct=2.6, env_dec=0.09, acc_oct=1.3, drive=2.4, amp=(0.001, 0.12, 0.65, 0.006),
               cut_curve=pcut, pan=0.3)
    log_notes(tr, [n for n in npr if n[4]], 'acid2', 'psyriff')
    # ---------------- theme 0: the first bell
    def bell_call(b, octave=0, g=0.5, major=False):
        r, q = ch(b, major); m0, m1 = CALLS[r]
        for st, m, ln in ((0, m0, 2), (3, m0, 2), (6, m0, 2), (8, m1, 8)):
            p = b + st / 16
            tr.add('bell', fm_bell(m + 12 * octave, tr.dur(p, ln / 16), 0.8, decay=2.4, ratio=4.0, index=1.6), p, g); tr.log(p, ln / 16, 'bell', m, 0.8, 'call')
    for b in range(72, 96, 2): bell_call(b, 1, 0.4)
    for b in range(128, 176, 4): bell_call(b, 1, 0.35, True)
    # ---------------- theme 1 on top: everything at once
    anthem(tr, 80, 0.55)
    for b in range(16, 96, 2):
        r, q = ch(b); tr.add('pad', pad(V[(r, q)], tr.dur(b, 2), cutoff=1500, att=0.3, rel=1.0), b, 0.4); tr.log(b, 2, 'pad', V[(r, q)][0], 0.4, 'prog')
    snare_roll(tr, 76, 80, 0.5, 8, 32); build_fx(tr, 72, 80, 45, 0.5); drop_fx(tr, 80, 55.0, 1.0, 0.5)
    # ---------------- silence, then A major
    tr.add('pad', pad(V[('E', 'M')] + [64], tr.dur(96, 8), cutoff=1400, att=0.1, rel=3.0), 96, 0.75); tr.log(96, 8, 'pad', 52, 0.75)
    tr.add('vox', choir([68, 71, 76], tr.dur(96, 8), 'a', 0.85, att=0.2, rel=2.5, seed=3), 96, 0.4)
    for bar, st, ln, m in ANTHEM:
        p = 104 + bar + st / 16; mm = TO_MAJ.get(m, m)
        tr.add('vox', voice(mm, tr.dur(p, ln / 16), 'a' if ln >= 6 else 'o', 0.9, vib=0.015 if ln >= 6 else 0.005, scoop=0.5, att=0.02, rel=0.25,
                            seed=bar * 16 + st), p, 0.55)
        tr.add('keys', keys(mm - 12, tr.dur(p, ln / 16), 0.6), p, 0.35); tr.log(p, ln / 16, 'vox', mm, 0.9, 'anthem')
    for b in range(104, 128, 2):
        r, q = ch(b, True)
        tr.add('pad', pad(V[(r, q)], tr.dur(b, 2), cutoff=1200 + 60 * (b - 104), att=0.4, rel=1.2), b, 0.6); tr.log(b, 2, 'pad', V[(r, q)][0], 0.6, 'prog')
        tr.add('vox', choir([m + 12 for m in V[(r, q)][-3:]], tr.dur(b, 2), 'o', 0.7, att=0.5, rel=1.0, seed=b), b, 0.3)
        if b >= 124: continue
        nb = [(b, b + 1.9, BR[r] + 12, 0.8, False, False)]
        place_line(tr, 'bass', nb, wave='saw', cutoff=150, res=0.4, env_oct=0.4, env_dec=0.5, amp=(0.05, 0.4, 0.8, 0.2), sub=1.0, drive=1.0, gain=0.6)
    for b in range(120, 128):
        for st, m, ln in ((0, 76, 2), (3, 76, 2), (6, 76, 2), (8, 81, 8)):
            p = b + st / 16
            tr.add('lead', supersaw(m, tr.dur(p, ln / 16), 0.8, cutoff=1500 + 300 * (b - 120), bend_from=76 if m == 81 else None), p, 0.4)
            tr.log(p, ln / 16, 'lead', m, 0.8, 'call')
    snare_roll(tr, 120, 128, 0.5, 4, 32); build_fx(tr, 120, 128, 45, 0.55)
    # ---------------- the last drop, in A major
    drop_fx(tr, 128, 55.0, 1.0, 0.55)
    anthem(tr, 128, 0.55, major=True); anthem(tr, 144, 0.52, major=True); anthem(tr, 144, 0.2, major=True, octave=1, bus='lead2')
    anthem(tr, 160, 0.5, major=True, octave=1, half='answer', cut=5200)
    for b in range(128, 176, 2):
        r, q = ch(b, True); ns = V[(r, q)]
        tr.add('pad', pad(ns, tr.dur(b, 2), cutoff=2200, att=0.2, rel=1.0), b, 0.45)
        tr.add('vox', choir([m + 12 for m in ns[-3:]], tr.dur(b, 2), 'a', 0.75, att=0.3, rel=1.0, seed=b), b, 0.25)
        for s in (0, 3, 6, 8, 11, 14):
            p = b + s / 16
            for m in ns[-3:]: tr.add('gate', supersaw(m + 12, tr.dur(p, 2 / 16), 0.55, voices=5, cutoff=2600, rel=0.05, octave_sub=0), p, 0.15)
            p = b + 1 + s / 16
            for m in ns[-3:]: tr.add('gate', supersaw(m + 12, tr.dur(p, 2 / 16), 0.55, voices=5, cutoff=2600, rel=0.05, octave_sub=0), p, 0.15)
    # outro: drums and roll, pads in A major, the call fading on the bell
    for b in range(176, 216, 2):
        tr.add('pad', pad(V[('A', 'M')], tr.dur(b, 2), cutoff=1400 - 15 * (b - 176), att=0.4, rel=1.2), b, 0.45)
    for b in range(176, 208, 4): bell_call(b, 1, 0.35 - 0.007 * (b - 176), True)
    for b in (48, 64, 96, 144, 160, 176): crash(tr, b, 0.24)

MIX = mix(kick=dict(eq=[(56, 1.5, 1.2), (280, -4, 1.0), (4000, 1.5, 0.8)]), bass=dict(duck=0.6, duck_rel=0.12),
          acid=dict(hp=150, dist=9, comp=(-20, 3, 3, 80), duck=0.4, delay=(0.75, 0.3, 0.15), verb=('plate', 0.1), gain=-7),
          acid2=dict(group='music', hp=250, dist=8, duck=0.35, delay=(0.75, 0.3, 0.15), gain=-9),
          stab=dict(gain=-8, delay=(0.75, 0.4, 0.25)), arp=dict(gain=-9), vox=dict(gain=-3, verb=('hall', 0.35)), bell=dict(gain=-4),
          perc=dict(gain=-4), lead=dict(hp=200, duck=0.3, verb=('hall', 0.3), delay=(0.75, 0.3, 0.18), width=0.6, gain=0),
          lead2=dict(hp=250, duck=0.3, verb=('hall', 0.35), width=0.8, gain=-5), gate=dict(group='music', hp=300, duck=0.5, width=0.8, gain=-8),
          keys=dict(group='music', hp=120, verb=('hall', 0.35), width=0.5, gain=-3), pad=dict(gain=-5), _targets=dict(music=-14.0))
