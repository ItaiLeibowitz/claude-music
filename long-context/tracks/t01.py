# T1 FIRST TOKEN (A minor, 125 BPM). The first sound of the night is the call on a bell: E5 E5 E5 A5.
# Cinematic opening, the pad progression that will one day carry the anthem (Am F C G), a rolling bass and toms.
import numpy as np
from core import hz
from kit import *
from parts import *
from themes import arp_notes

PROG = [('A', 'm'), ('A', 'm'), ('F', 'M'), ('F', 'M'), ('C', 'M'), ('C', 'M'), ('G', 'M'), ('G', 'M')]
PADV = {'A': [57, 60, 64, 67], 'F': [53, 57, 60, 64], 'C': [55, 60, 64, 71], 'G': [55, 59, 62, 69]}
BASS = {'A': 33, 'F': 29, 'C': 36, 'G': 31}
ARPR = {'A': 57, 'F': 53, 'C': 60, 'G': 55}
KROOT = hz(33)            # kick tuned to A1

def chord(b): return PROG[b % 8]

def bell_call(tr, b, octave=0, gain=0.55, answer=False):
    for st, m, ln in ((0, 76, 2), (3, 76, 2), (6, 76, 2), (8, 81, 8)):
        p = b + st / 16; m = m + 12 * octave
        tr.add('bell', fm_bell(m, tr.dur(p, ln / 16), 0.8, decay=2.4, ratio=4.0, index=1.6), p, gain, pan=-0.15 + 0.1 * (st == 8))
        tr.log(p, ln / 16, 'bell', m, 0.8, 'call')
    if answer:   # T1's own answer: a falling pluck figure G F E D C B ... E
        for st, m in ((0, 79), (2, 77), (4, 76), (6, 74), (8, 72), (10, 71), (12, 72), (14, 76)):
            p = b + 1 + st / 16
            tr.add('pluck', pluck(m, tr.dur(p, 2 / 16), 0.8, cutoff=1500, env_oct=2.2, dec=0.12), p, 0.55, pan=0.25)
            tr.log(p, 2 / 16, 'pluck', m, 0.8, 't1answer')

def build(tr):
    N = tr.bars
    tr.section('first token', 0, 8); tr.section('arrival', 8, 32); tr.section('drop 1', 32, 64); tr.section('breakdown', 64, 80)
    tr.section('drop 2', 80, 120); tr.section('build', 120, 128); tr.section('drop 3', 128, 144); tr.section('outro', 144, N)
    # ---------------- the first token: bell alone, then the room appears
    bell_call(tr, 0, 0, 0.6)
    bell_call(tr, 2, -1, 0.45)
    bell_call(tr, 4, 0, 0.5); bell_call(tr, 6, 0, 0.55)
    tr.add('pad', pad([45, 52, 57, 59, 64], tr.dur(1, 7), cutoff=700, att=3.0, rel=2.0), 1, 0.7)       # Am(add9) swell
    tr.log(1, 7, 'pad', 45, 0.7)
    tr.add('vox', choir([64, 69, 72], tr.dur(4, 4), 'a', 0.8, att=1.2, rel=2.0), 4, 0.45)
    tr.add('fx', riser(tr.dur(5, 3), start=200, end=7000, m0=45, octaves=2), 5, 0.35)
    tr.add('fx', impact(55.0, 4.0), 8, 0.5); crash(tr, 8, 0.25)
    # ---------------- pads all the way (they breathe with the sections)
    for b in range(8, 152, 2):
        r, q = chord(b)
        if 64 <= b < 80: cut, g = 1100, 0.9
        elif b < 32: cut, g = 650 + 20 * (b - 8), 0.75
        elif b >= 144: cut, g = 700, 0.5
        else: cut, g = 1500, 0.55
        tr.add('pad', pad(PADV[r], tr.dur(b, 2), cutoff=cut, att=0.25, rel=1.0), b, g)
        tr.log(b, 2, 'pad', PADV[r][0], g, 'prog')
    # ---------------- kick
    kick_kind = 'mt'
    muffled = [(8, 16)]
    for b in range(8, N):
        if 64 <= b < 72: continue                       # breakdown: no kick
        if 72 <= b < 80 and b % 2 == 1: continue         # half-time pulse in the build
        if b in (63, 127): kick_at(tr, b, kick_kind, KROOT, 0.9); continue
        skip = (b + 0.75,) if b % 16 == 15 else ()
        kicks(tr, b, b + 1, kick_kind, KROOT, 0.92 if b >= 16 else 0.55, skip=skip)
    # muffled intro kick: handled in the mix with a low-pass automation (bus 'kick' gets a filter curve below)
    # ---------------- hats / claps / perc
    hats(tr, 16, 24, 'sparse', closed_gain=0.25, open_gain=0.0)
    hats(tr, 24, 64, 'mt', open_gain=0.38, closed_gain=0.26, swing=0.06)
    hats(tr, 80, 144, 'mt', open_gain=0.42, closed_gain=0.28, swing=0.06, shaker_g=0.0)
    hats(tr, 144, N, 'mt', open_gain=0.36, closed_gain=0.24, swing=0.06)
    hats(tr, 96, 120, 'off', open_gain=0, closed_gain=0, ride=0.2)
    hats(tr, 128, 144, 'off', open_gain=0, closed_gain=0, ride=0.24)
    claps(tr, 16, 64, (1, 3), 0.5); claps(tr, 80, 120, (1, 3), 0.55); claps(tr, 128, N, (1, 3), 0.5)
    TOMS = [(3, 'tom', (hz(45), 0.25), 0.5, -0.4), (6, 'tom', (hz(40), 0.3), 0.55, 0.3), (10, 'tom', (hz(45), 0.25), 0.45, -0.4),
            (14, 'conga', (hz(57), 'open'), 0.35, 0.5), (11, 'rim', (1100.0,), 0.25, 0.2)]
    perc_loop(tr, 48, 64, TOMS, 0.8, swing=0.05); perc_loop(tr, 88, 120, TOMS, 0.85, swing=0.05)
    perc_loop(tr, 128, 160, TOMS, 0.75, swing=0.05)
    hats(tr, 48, 64, 'off', closed_gain=0, open_gain=0, shaker_g=0.22, swing=0.06)
    hats(tr, 104, 120, 'off', closed_gain=0, open_gain=0, shaker_g=0.25, swing=0.06)
    # tom fills into phrases
    for b in (31, 55, 79, 103, 119, 143):
        for i, st in enumerate((8, 10, 12, 13, 14, 15)):
            p = b + st / 16
            tr.add('perc', tom(hz(52 - 3 * i), 0.22), p, 0.45 + 0.05 * i, pan=0.5 - 0.2 * i); tr.log(p, 1 / 16, 'perc', 52 - 3 * i, 0.5)
    # ---------------- bass: rolling 16ths, dark and round; an octave lift in the last bar of each 4
    def broot(b): return BASS[chord(b)[0]]
    nb = []
    for a, z in ((16, 64), (80, 120), (128, 168)):
        nb += bass_pattern(a, z, broot, 'kbbb', gate=0.75, octave_hits={(3, 14)})
    place_line(tr, 'bass', nb, wave='saw', cutoff=150, res=1.0, env_oct=2.4, env_dec=0.055, amp=(0.001, 0.08, 0.55, 0.012),
               sub=0.75, drive=1.6, cut_curve=tr.curve([(16, 0.55), (32, 1.0), (120, 1.0), (128, 1.2), (144, 1.2), (168, 0.7)]))
    log_notes(tr, nb[::3], 'bass')
    # breakdown sub swell
    tr.add('bass', np.sin(2 * np.pi * hz(33) * np.arange(int(tr.dur(64, 8) * SR)) / SR) * np.linspace(0, 1, int(tr.dur(64, 8) * SR)) ** 2 * 0.35, 72)
    # ---------------- arp ("the pulse" in seed form): only the call accents first, then the whole arp
    def arp_bar(b, full, cut, vel=0.8):
        r, q = chord(b); ns = arp_notes(ARPR[r], q)
        for st in range(16):
            if not full and st not in (0, 3, 6, 8): continue
            p = b + st / 16; acc = st in (0, 3, 6, 8)
            tr.add('arp', pluck(ns[st], tr.dur(p, 1.5 / 16), vel * (1.0 if acc else 0.6), cutoff=cut, env_oct=2.0, dec=0.07, res=1.8),
                   p, 0.5, pan=0.2 if st % 2 else -0.2)
            if acc: tr.log(p, 1 / 16, 'arp', ns[st], vel, 'pulse')
    for b in range(8, 24): arp_bar(b, False, 500 + 30 * (b - 8))
    for b in range(24, 32): arp_bar(b, True, 700 + 60 * (b - 24))
    for b in range(40, 64): arp_bar(b, True, 1100)
    for b in range(72, 80): arp_bar(b, True, 500 + 150 * (b - 72))
    for b in range(88, 120): arp_bar(b, True, 1500 if b < 104 else 1100)
    for b in range(128, 152): arp_bar(b, True, 1600 if b < 144 else 900, 0.8 if b < 144 else 0.5)
    # ---------------- the call and T1's answer
    for b in range(32, 64, 4): bell_call(tr, b, 0, 0.5, answer=(b % 8 == 4))
    for b in range(64, 80, 4): bell_call(tr, b, 0, 0.55, answer=True)
    # drop 2: the call on a big saw, answered by the pluck
    for b in range(80, 120, 4):
        for st, m, ln in ((0, 76, 2), (3, 76, 2), (6, 76, 2), (8, 81, 8)):
            p = b + st / 16
            tr.add('lead', supersaw(m, tr.dur(p, ln / 16), 0.85, cutoff=2600, bend_from=76 if m == 81 else None), p, 0.42)
            tr.log(p, ln / 16, 'lead', m, 0.85, 'call')
        if b >= 96:
            for st, m in ((0, 79), (2, 77), (4, 76), (6, 74), (8, 72), (10, 71), (12, 72), (14, 76)):
                p = b + 1 + st / 16
                tr.add('pluck', pluck(m, tr.dur(p, 2 / 16), 0.8, cutoff=1800, env_oct=2.2, dec=0.12), p, 0.5, pan=0.25)
                tr.log(p, 2 / 16, 'pluck', m, 0.8, 't1answer')
    for b in range(128, 144, 4):
        bell_call(tr, b, 1, 0.35)
        for st, m, ln in ((0, 76, 2), (3, 76, 2), (6, 76, 2), (8, 81, 8)):
            p = b + st / 16
            tr.add('lead', supersaw(m, tr.dur(p, ln / 16), 0.9, cutoff=3200, bend_from=76 if m == 81 else None), p, 0.45)
            tr.add('lead', supersaw(m - 5 if m == 81 else m - 4, tr.dur(p, ln / 16), 0.6, cutoff=2400), p, 0.25)
            tr.log(p, ln / 16, 'lead', m, 0.9, 'call')
    # choir in the breakdown
    for b, (ns, v) in zip(range(64, 80, 2), [([64, 69, 72], 'a'), ([64, 69, 72], 'o'), ([65, 69, 72], 'a'), ([64, 69, 72], 'o'),
                                              ([64, 67, 72], 'a'), ([64, 67, 71], 'o'), ([62, 67, 71], 'a'), ([62, 67, 74], 'e')]):
        tr.add('vox', choir(ns, tr.dur(b, 2), v, 0.8, att=0.5, rel=1.2, seed=b), b, 0.55); tr.log(b, 2, 'vox', ns[-1], 0.8)
    # ---------------- builds and drops
    build_fx(tr, 28, 32, 45, 0.35); snare_roll(tr, 30, 32, 0.35, 4, 16)
    drop_fx(tr, 32, 55.0, 0.6)
    down_fx(tr, 64, 2, 0.3)
    build_fx(tr, 74, 80, 45, 0.45); snare_roll(tr, 76, 80, 0.45, 4, 32)
    drop_fx(tr, 80, 55.0, 0.75)
    build_fx(tr, 122, 128, 45, 0.45); snare_roll(tr, 124, 128, 0.45, 8, 32)
    drop_fx(tr, 128, 55.0, 0.75)
    for b in (48, 56, 88, 96, 104, 112, 136, 144): crash(tr, b, 0.22)

MIX = {
    'kick': dict(group='kick', hp=28, eq=[(56, 1.5, 1.2), (280, -4, 1.0), (4000, 1.0, 0.8)], lpc=[(8, 300), (15.9, 900), (16, 20000)]),
    'bass': dict(group='low', hp=30, duck=0.9, duck_rel=0.24, eq=[(120, 1.0, 1.0), (350, -3, 1.0)], gain=-1),
    'clap': dict(group='drums', hp=220, verb=('plate', 0.3), shelf=[('hi', 7000, -2)], gain=-3),
    'hats': dict(group='drums', hp=5500, shelf=[('hi', 11000, -3)], gain=-4),
    'ride': dict(group='drums', hp=3000, gain=-6),
    'perc': dict(group='drums', hp=70, verb=('room', 0.25), comp=(-18, 2.5, 5, 80), gain=-2),
    'drums_fx': dict(group='fx', hp=180, verb=('plate', 0.25), gain=-3),
    'pad': dict(group='music', hp=160, duck=0.45, width=0.9, eq=[(400, -2, 0.9)], verb=('hall', 0.25), gain=-4),
    'arp': dict(group='music', hp=250, duck=0.35, delay=(0.75, 0.38, 0.3), verb=('plate', 0.18), gain=-5),
    'bell': dict(group='music', hp=300, verb=('hall', 0.45), delay=(0.75, 0.35, 0.25), gain=-2),
    'pluck': dict(group='music', hp=250, delay=(0.75, 0.35, 0.3), verb=('hall', 0.25), gain=-4),
    'lead': dict(group='music', hp=180, duck=0.35, verb=('hall', 0.3), delay=(0.75, 0.3, 0.2), eq=[(350, -2.5, 1.0)], gain=-3),
    'vox': dict(group='music', hp=200, verb=('hall', 0.5), width=0.5, gain=-1),
    'fx': dict(group='fx', hp=40, verb=('hall', 0.2), gain=-5),
}
