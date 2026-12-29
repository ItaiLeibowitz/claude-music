# T8 OVERDRIVE (B minor, 134-137 BPM). Peak-time techno. The Pulse arp from track 2 comes back in B minor through a
# driven filter (a callback: its accents still spell the call, F# F# F# B). A left turn: eight bars of half-time
# breakbeat, then a breakdown where a lone lead plays the anthem's answer phrase for the first time.
import numpy as np
from core import hz
from kit import *
from parts import *
from themes import arp_notes
from mixes import mix

PROG = [('B', 'm'), ('B', 'm'), ('G', 'M'), ('G', 'M'), ('D', 'M'), ('D', 'M'), ('A', 'M'), ('A', 'M')]
ROOT3 = {'B': 59, 'G': 55, 'D': 62, 'A': 57}
BR = {'B': 35, 'G': 31, 'D': 38, 'A': 33}
PADV = {'B': [59, 62, 66, 69], 'G': [55, 59, 62, 66], 'D': [57, 62, 66, 69], 'A': [57, 61, 64, 71]}
# anthem answer phrase (bars 9-12 of the anthem, in B minor: +2 semitones), a lone lead
ANS = [(0, 0, 2, 78), (0, 3, 2, 78), (0, 6, 2, 78), (0, 8, 8, 83), (1, 0, 3, 86), (1, 3, 3, 85), (1, 6, 2, 83), (1, 8, 6, 78),
       (2, 0, 2, 74), (2, 3, 2, 74), (2, 6, 2, 74), (2, 8, 8, 83), (3, 0, 3, 81), (3, 3, 3, 79), (3, 6, 2, 78), (3, 8, 6, 79)]
def ch(b): return PROG[b % 8]

def build(tr):
    N = tr.bars; K = hz(35)
    tr.section('intro', 0, 32); tr.section('drive', 32, 64); tr.section('overdrive', 64, 96); tr.section('left turn', 96, 104)
    tr.section('answer', 104, 120); tr.section('drop', 120, 152); tr.section('outro', 152, N)
    for b in range(N):
        if 96 <= b < 104:                        # half-time breakbeat: kick on 1 and the "and" of 2, snare on 3
            for q in (0, 1.5, 2.75):
                kick_at(tr, b + q / 4, 'tk', K, 0.9 if q == 0 else 0.75)
            continue
        if 104 <= b < 116: continue
        if 116 <= b < 120: kicks(tr, b, b + 1, 'tk', K, 0.85); continue
        kicks(tr, b, b + 1, 'hard' if 120 <= b < 152 else 'tk', K, 0.93, skip=(b + 0.75,) if b % 8 == 7 else ())
    rk = [k for k in tr.kicks if tr.s(16) <= k < tr.s(96) or tr.s(120) <= k < tr.s(184)]
    tr.add('rumble', rumble(rk, tr.n, hz(35), tr.bpm(100), 1.0, dark=190), 0, 0.55, at_sample=0)
    hats(tr, 0, 96, 'tk', open_gain=0.48, closed_gain=0.3, swing=0.02)
    hats(tr, 116, N, 'tk', open_gain=0.5, closed_gain=0.32, swing=0.02)
    hats(tr, 64, 96, 'off', open_gain=0, closed_gain=0, ride=0.28); hats(tr, 120, 168, 'off', open_gain=0, closed_gain=0, ride=0.3)
    claps(tr, 8, 96, (1, 3), 0.5); claps(tr, 120, N, (1, 3), 0.55)
    claps(tr, 96, 104, (2,), 0.75, kind='snare', tone=210)
    for b in range(96, 104):                      # breakbeat ghost notes
        for st in (3, 7, 10, 13, 15):
            tr.add('snare', snare(st % 3, 230), b + st / 16 + H(tr, 0.002), 0.22, pan=0.1); tr.log(b + st / 16, 1 / 16, 'clap', None, 0.2)
        hats(tr, b, b + 1, '8', closed_gain=0.5, open_gain=0)
    PERC = [(2, 'rim', (800.0,), 0.3, 0.4), (5, 'conga', (hz(59), 'slap'), 0.35, -0.4), (11, 'rim', (800.0,), 0.25, 0.4),
            (13, 'conga', (hz(54), 'open'), 0.35, -0.4)]
    perc_loop(tr, 32, 96, PERC, 0.85); perc_loop(tr, 120, 176, PERC, 0.85)
    # ---------------- bass
    nb = bass_pattern(16, 96, lambda b: BR[ch(b)[0]], 'kbbb', gate=0.65) + bass_pattern(120, 184, lambda b: BR[ch(b)[0]], 'kbbb', gate=0.65,
                                                                                          octave_hits={(3, 14), (1, 14)})
    place_line(tr, 'bass', nb, wave='saw', cutoff=170, res=1.4, env_oct=2.8, env_dec=0.045, amp=(0.001, 0.06, 0.45, 0.01), sub=0.75, drive=2.2,
               cut_curve=tr.curve([(16, 0.6), (32, 1.0), (120, 1.25), (152, 1.1), (184, 0.6)]))
    log_notes(tr, nb[::3], 'bass')
    # ---------------- the pulse, overdriven (callback of theme 2)
    cut = tr.curve([(8, 300), (32, 600), (64, 1000), (96, 700), (104, 500), (119.9, 2600), (120, 1800), (152, 2200), (176, 600)])
    for b in range(8, 184):
        if 104 <= b < 112: continue
        r, q = ch(b); ns = arp_notes(ROOT3[r] - 12, q)
        for st in range(16):
            p = b + st / 16; acc = st in (0, 3, 6, 8)
            c = float(cut[tr.s(p)])
            tr.add('arp', pluck(ns[st], tr.dur(p, 1.3 / 16), 0.9 if acc else 0.55, cutoff=c, env_oct=2.4, dec=0.05, res=2.6), p, 0.55,
                   pan=0.18 if st % 2 else -0.18)
            if acc: tr.log(p, 1 / 16, 'arp', ns[st], 0.8, 'pulse')
    # stabs on the 3-3-2 in the overdrive section and drop
    for a, z in ((64, 96), (120, 152)):
        for b in range(a, z):
            v = [m + 12 for m in PADV[ch(b)[0]]]
            for st in (0, 3, 6):
                if b % 2 and st == 0: continue
                p = b + st / 16 + (0.5 if b % 2 else 0)
                tr.add('stab', stab(v, tr.dur(p, 1.5 / 16), 0.7, cutoff=1000, dec=0.07), p, 0.3); tr.log(p, 1 / 16, 'stab', v[-1], 0.7)
    # ---------------- the answer (anthem foreshadow): a lone lead over pads
    for b in range(104, 120, 2):
        r, _ = ch(b)
        tr.add('pad', pad(PADV[r], tr.dur(b, 2), cutoff=1200, att=0.8, rel=1.5), b, 0.8); tr.log(b, 2, 'pad', PADV[r][0], 0.8)
    for a in (104, 108, 112):
        notes = [(a + bb + st / 16, a + bb + (st + ln) / 16 - 0.01, m, 0.85, False, False) for bb, st, ln, m in ANS]
        place_line(tr, 'lead', notes, wave='saw', det=0.005, cutoff=1600, res=0.7, env_oct=1.0, env_dec=0.25, amp=(0.01, 0.4, 0.8, 0.2),
                   glide_t=0.04, vib=0.006, gain=0.8 if a < 112 else 0.6)
        log_notes(tr, notes, 'lead', 'answer')
    for a in (136, 144):
        notes = [(a + bb + st / 16, a + bb + (st + ln) / 16 - 0.01, m + 12 if a == 144 else m, 0.85, False, False) for bb, st, ln, m in ANS]
        place_line(tr, 'lead', notes, wave='saw', det=0.006, cutoff=2200, res=0.6, env_oct=1.0, env_dec=0.25, amp=(0.01, 0.4, 0.8, 0.2),
                   glide_t=0.04, vib=0.006, gain=0.55)
        log_notes(tr, notes, 'lead', 'answer')
    down_fx(tr, 96, 1, 0.4); drop_fx(tr, 96, hz(35), 0.5, 0.3)
    down_fx(tr, 104, 2, 0.3)
    build_fx(tr, 112, 120, 47, 0.55); snare_roll(tr, 114, 120, 0.45, 4, 32); drop_fx(tr, 120, hz(35), 0.9)
    for b in (32, 64, 80, 136, 152, 168): crash(tr, b, 0.22)

MIX = mix(kick=dict(eq=[(62, 1.5, 1.2), (280, -4, 1.0), (4000, 1.5, 0.8)]), rumble=dict(gain=-2),
          arp=dict(hp=200, dist=9, comp=(-20, 3, 3, 60), gain=-3, delay=(0.75, 0.35, 0.22)), stab=dict(gain=-5),
          lead=dict(gain=-2, verb=('hall', 0.4), delay=(0.75, 0.4, 0.3)), _targets=dict(music=-15.0))
