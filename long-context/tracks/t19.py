# T19 CONTEXT CLOSES (A major, 150 BPM). The window closes. The anthem keeps playing but forgets itself: first the
# ornaments go, then it shrinks back to the calls it was built from, then to one call, then to the first sound of the
# night: the bell, E5 E5 E5 A5. The other themes leave one by one, the last learned first.
import numpy as np
from core import hz
from kit import *
from parts import *
from themes import ANTHEM, ACID, arp_notes
from mixes import mix

MAJ = [('A', 'M'), ('A', 'M'), ('F#', 'm'), ('F#', 'm'), ('C#', 'm'), ('C#', 'm'), ('E', 'M'), ('E', 'M'),
       ('A', 'M'), ('A', 'M'), ('F#', 'm'), ('F#', 'm'), ('A/C#', 'M'), ('A/C#', 'M'), ('E', 'M'), ('E', 'M')]
END = [('A', 'M'), ('A', 'M'), ('F#', 'm'), ('F#', 'm'), ('D', 'M'), ('D', 'M'), ('E', 'M'), ('E', 'M')]
V = {('A', 'M'): [57, 61, 64, 71], ('F#', 'm'): [54, 57, 61, 69], ('C#', 'm'): [56, 61, 64, 68], ('E', 'M'): [56, 59, 64, 71],
     ('A/C#', 'M'): [49, 57, 61, 64, 68], ('D', 'M'): [54, 57, 62, 69]}
BR = {'A': 33, 'F#': 30, 'C#': 37, 'E': 28, 'A/C#': 37, 'D': 26}
AR = {'A': 57, 'F#': 54, 'C#': 61, 'E': 52, 'A/C#': 57, 'D': 50}
TO_MAJ = {72: 73, 77: 78, 79: 80, 84: 85, 60: 61, 65: 66, 67: 68}
STAB = [(2, 1.5, 1.0), (5, 1.5, 0.8), (8, 1.0, 0.9), (10, 2.0, 1.0), (13, 2.0, 0.8)]

def ch(b):
    if b < 32 or b >= 144: return ('A', 'M')
    if b < 112: return MAJ[(b - 32) % 16]
    return END[(b - 112) % 8]

def anthem_notes(level):
    """level 0 = whole anthem; 1 = only the call skeleton of every bar (steps 0 3 6 8); 2 = the calls of every other bar;
    3 = the calls of bars 0 and 8; 4 = bar 0 only"""
    out = []
    for bar, st, ln, m in ANTHEM:
        m = TO_MAJ.get(m, m)
        if level >= 1:
            if st not in (0, 3, 6, 8): continue
            ln = 8 if st == 8 else 2
        if level == 2 and bar % 2: continue
        if level == 3 and bar not in (0, 8): continue
        if level == 4 and bar != 0: continue
        out.append((bar, st, ln, m))
    return out

def build(tr):
    N = tr.bars; K = hz(33)
    for nm, a, z in (('handover', 0, 32), ('remember', 32, 64), ('the first themes leave', 64, 80), ('the last song', 80, 96),
                     ('only the calls', 96, 112), ('two calls', 112, 128), ('one call', 128, 144), ('the drums leave', 144, 160),
                     ('first token', 160, N)):
        tr.section(nm, a, z)
    # ---------------- drums
    for b in range(0, 144):
        if 80 <= b < 96: continue
        if 76 <= b < 80: kicks(tr, b, b + 1, 'big', K, 0.85, pattern='1-3' if b < 79 else '1'); continue
        kicks(tr, b, b + 1, 'big', K, 0.95 - 0.004 * max(0, b - 112), skip=(b + 0.75,) if b % 16 == 15 else ())
    hats(tr, 0, 80, 'mt', open_gain=0.5, closed_gain=0.3, ride=0.22)
    hats(tr, 96, 128, 'mt', open_gain=0.5, closed_gain=0.28, ride=0.22)
    hats(tr, 128, 152, 'off', open_gain=0.4, closed_gain=0.0)
    claps(tr, 0, 76, (1, 3), 0.55); claps(tr, 96, 136, (1, 3), 0.5)
    # ---------------- bass (theme 5 becomes a warm off-beat roll, and leaves at 128)
    nb = bass_pattern(16, 76, lambda b: BR[ch(b)[0]], 'kbbb', gate=0.75) + bass_pattern(96, 128, lambda b: BR[ch(b)[0]], 'kbbb', gate=0.75)
    place_line(tr, 'bass', nb, wave='saw', det=0.008, cutoff=1.0, res=1.2, env_oct=2.4, env_dec=0.05, amp=(0.001, 0.07, 0.6, 0.012),
               sub=0.8, drive=1.8, cut_curve=tr.curve([(16, 140), (32, 260), (76, 300), (96, 220), (112, 260), (128, 140)]))
    log_notes(tr, nb[::3], 'bass', 'roll')
    # ---------------- the pad that holds it all (A major add9 while drums mix in)
    for b in range(0, N - 8, 2):
        r, q = ch(b); ns = V[(r, q)]
        g = 0.42 if b < 32 else 0.48 if b < 144 else 0.55 - 0.015 * (b - 144)
        if g <= 0.05: break
        tr.add('pad', pad(ns, tr.dur(b, 2), cutoff=1200 + (500 if 80 <= b < 96 else 0), att=0.6, rel=1.4), b, g); tr.log(b, 2, 'pad', ns[0], g, 'prog')
    # ---------------- theme 2: the pulse (stays longest of the riffs; filter closes from 96, gone at 112)
    pc = tr.curve([(0, 700), (32, 1600), (64, 2000), (80, 1100), (96, 1800), (104, 1100), (112, 500)])
    for b in range(0, 112):
        if 80 <= b < 88: continue
        r, q = ch(b); ns = arp_notes(AR[r], 'm' if q == 'm' else 'M')
        for s in range(16):
            p = b + s / 16; acc = s in (0, 3, 6, 8); c = float(pc[min(tr.s(p), tr.n - 1)])
            tr.add('arp', pluck(ns[s], tr.dur(p, 1.2 / 16), 0.85 if acc else 0.5, cutoff=c, dec=0.05, res=1.6), p, 0.38, pan=0.3 if s % 2 else -0.3)
            if acc: tr.log(p, 1 / 16, 'arp', ns[s], 0.8, 'pulse')
    # ---------------- theme 7: the stab, the last theme learned, leaves first (48)
    for b in range(32, 48):
        r, q = ch(b); chd = [m + 12 for m in V[(r, q)][-4:]]
        for st, ln, v in STAB:
            p = b + st / 16
            tr.add('stab', stab(chd, tr.dur(p, ln / 16), v * 0.8, cutoff=1100, env_oct=2.2, dec=0.07, res=1.2), p, 0.28)
            tr.log(p, ln / 16, 'stab', chd[-1], v, 'stab')
    # ---------------- theme 3: acid, soft and far away, leaves at 64 (major third instead of minor; b7 kept)
    na = []
    for b in range(16, 64):
        r = 45 if ch(b)[0] != 'E' else 40
        for st, iv, ac, sl in ACID:
            iv = {3: 4, 15: 16}.get(iv, iv)
            p = b + st / 16; na.append((p, p + (1.0 if sl else 0.55) / 16, r + iv, 0.8, bool(ac), bool(sl)))
    place_line(tr, 'acid', na, wave='saw', cutoff=1.0, res=2.4, env_oct=2.2, env_dec=0.12, acc_oct=1.0, drive=1.8,
               amp=(0.002, 0.2, 0.7, 0.01), glide_t=0.04, cut_curve=tr.curve([(16, 250), (40, 600), (56, 500), (64, 250)]), gain=0.7, pan=-0.2)
    log_notes(tr, [n for n in na if n[4]], 'acid', 'acid')
    # ---------------- theme 6: the chant, as a far choir answering the anthem, leaves at 80
    for b in list(range(36, 80, 4)):
        r, q = ch(b)
        m0 = {'A': 76, 'F#': 73, 'C#': 68, 'E': 71, 'A/C#': 76}[r]; m1 = m0 + 5
        for st, m, ln in ((0, m0, 2), (3, m0, 2), (6, m0, 2), (8, m1, 7)):
            p = b + st / 16
            tr.add('vox', choir([m, m - 12], tr.dur(p, ln / 16), 'o' if st < 8 else 'oa', 0.6, voices=3, att=0.03, rel=0.6, seed=b + st), p, 0.3,)
            tr.log(p, ln / 16, 'vox', m, 0.6, 'call')
    # ---------------- theme 1: the anthem forgetting itself
    def anthem(a, level, bus='pluck', g=0.5, sung=False, echo=False):
        for bar, st, ln, m in anthem_notes(level):
            p = a + bar + st / 16; L = ln / 16
            if sung:
                tr.add('vox', voice(m, tr.dur(p, L), 'a' if ln >= 6 else 'o', 0.9, vib=0.015 if ln >= 6 else 0.004, scoop=0.5,
                                    att=0.02, rel=0.3, seed=bar * 16 + st), p, g)
                tr.add('keys', keys(m - 12, tr.dur(p, L), 0.55), p, g * 0.55)
            else:
                tr.add(bus, pluck(m, tr.dur(p, L), 0.85, cutoff=2400, dec=0.12 + 0.02 * (ln >= 6), res=1.2), p, g, pan=-0.1)
                tr.add('bell', fm_bell(m, tr.dur(p, L), 0.5, decay=1.6, ratio=4.0, index=1.2), p, g * 0.45, pan=0.15)
            tr.log(p, L, 'lead' if not sung else 'vox', m, 0.9, 'anthem')
    anthem(32, 0); anthem(48, 0)
    anthem(64, 1, 'pluck_echo', 0.5)
    anthem(80, 0, sung=True, g=0.5)
    anthem(96, 2, 'pluck_echo', 0.5)
    anthem(112, 3, 'pluck_echo', 0.5)
    anthem(128, 4, 'pluck_echo', 0.5)
    # breakdown 80-96: the last time the anthem is sung; choir holds the chords
    for b in range(80, 96, 2):
        r, q = ch(b)
        tr.add('vox', choir([m + 12 for m in V[(r, q)][-3:]], tr.dur(b, 2), 'a', 0.6, att=0.5, rel=1.2, seed=b), b, 0.22)
    snare_roll(tr, 92, 96, 0.4, 4, 16); build_fx(tr, 88, 96, 45, 0.35)
    drop_fx(tr, 96, 55.0, 0.6, 0.35)
    for b in (32, 64, 128): crash(tr, b, 0.24)
    down_fx(tr, 80, 2, 0.3); down_fx(tr, 144, 4, 0.25)
    # ---------------- the end is the beginning: the bell call, as in the first minute of the night
    def bell_call(b, octave=0, g=0.55, decay=2.4):
        for st, m, ln in ((0, 76, 2), (3, 76, 2), (6, 76, 2), (8, 81, 8)):
            p = b + st / 16; m = m + 12 * octave
            tr.add('bell', fm_bell(m, tr.dur(p, ln / 16), 0.8, decay=decay if st == 8 else 2.4, ratio=4.0, index=1.6), p, g,
                   pan=-0.15 + 0.1 * (st == 8))
            tr.log(p, ln / 16, 'bell', m, 0.8, 'call')
    bell_call(152, 0, 0.35); bell_call(156, -1, 0.3)
    bell_call(160, 0, 0.6); bell_call(162, -1, 0.45); bell_call(164, 0, 0.5); bell_call(166, 0, 0.55, decay=5.0)
    # a breath of the crowd's choir under the last bells, then nothing
    tr.add('vox', choir([69, 76, 81], tr.dur(160, 10), 'u', 0.5, att=2.0, rel=4.0, seed=7), 160, 0.16)

MIX = mix(kick=dict(eq=[(56, 1.5, 1.2), (280, -4, 1.0), (4000, 1.0, 0.8)]), bass=dict(duck=0.7, duck_rel=0.14),
          acid=dict(hp=150, dist=5, duck=0.45, delay=(0.75, 0.4, 0.3), verb=('hall', 0.2), gain=-9),
          stab=dict(gain=-8), arp=dict(gain=-8, delay=(0.75, 0.4, 0.3)), vox=dict(gain=-3, verb=('hall', 0.45)),
          bell=dict(gain=-3, verb=('hall', 0.5), delay=(0.75, 0.4, 0.3)),
          pluck=dict(hp=220, delay=(0.75, 0.38, 0.32), verb=('hall', 0.3), gain=-2),
          pluck_echo=dict(group='music', hp=250, delay=(0.75, 0.62, 0.55), verb=('hall', 0.45), gain=-1),
          keys=dict(group='music', hp=120, verb=('hall', 0.35), width=0.5, gain=-3), pad=dict(gain=-4),
          _targets=dict(music=-14.5))
