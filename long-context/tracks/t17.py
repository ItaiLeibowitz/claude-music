# T17 RAVE SIGNAL (A minor, 150 BPM). The left turn. Four-on-the-floor, then a hard cut into a breakbeat rave:
# chopped breaks, a swooping hoover, rave piano, the chant (theme 6) shouted in A (E E E A). Then 4/4 hard trance
# returns with off-beat bass and gated saws, and the track opens the door for the finale.
import numpy as np
from core import hz
from kit import *
from parts import *
from mixes import mix

BREAK = [  # (step 0..31, kind, vel)
    (0, 'k', 1.0), (4, 's', 1.0), (7, 'g', 0.4), (9, 'g', 0.45), (10, 'k', 0.9), (12, 's', 1.0), (15, 'g', 0.4),
    (16, 'k', 1.0), (18, 'k', 0.8), (20, 's', 1.0), (23, 'g', 0.4), (26, 'k', 0.9), (28, 's', 0.9), (30, 'g', 0.5), (31, 's', 0.6)]
HOOVER = [(0, 8, 57), (8, 4, 60), (12, 4, 59), (16, 12, 55), (28, 4, 52)]     # 2 bars: A C B G E (with swoops)
PIANO = {'Am': [57, 60, 64, 67, 71], 'F': [53, 57, 60, 64, 67], 'G': [55, 59, 62, 66, 69], 'Em': [52, 55, 59, 62, 66]}
PPROG = ['Am', 'Am', 'F', 'G']

def hoover(tr, b, gain=0.45, octave=0):
    notes = []
    for st, ln, m in HOOVER:
        p = b + st / 16; m = m + 12 * octave
        notes.append((p, p + 0.03, m + 12, 0.9, False, False))                  # swoop from an octave up
        notes.append((p + 0.03, p + ln / 16 - 0.01, m, 0.9, False, True))
    place_line(tr, 'hoover', notes, wave='mix', det=0.012, pw=0.3, cutoff=2200, res=0.5, env_oct=0.6, env_dec=0.3, amp=(0.004, 0.3, 0.85, 0.08),
               glide_t=0.05, gain=gain)
    log_notes(tr, notes[1::2], 'hoover', 'hoover')

def chant(tr, b, gain=0.5):
    for st, m, ln, v in ((0, 76, 2, 'o'), (3, 76, 2, 'o'), (6, 76, 2, 'o'), (8, 81, 7, 'oa')):
        p = b + st / 16
        for k, oc in enumerate((0, -12)):
            tr.add('vox', voice(m + oc, tr.dur(p, ln / 16), v, 0.95, vib=0.01, scoop=0.6, onset_h=(st == 8), seed=st + k), p, gain * (1, 0.5)[k],
                   pan=(0.15, -0.15)[k])
        tr.log(p, ln / 16, 'vox', m, 0.95, 'call')

def build(tr):
    N = tr.bars; K = hz(33)
    tr.section('four', 0, 32); tr.section('RAVE', 32, 80); tr.section('piano', 80, 96); tr.section('build', 96, 112)
    tr.section('hard trance', 112, 144); tr.section('outro', 144, N)
    for b in range(N):
        if 32 <= b < 96:
            if b >= 80: continue
            for st, kind, v in BREAK:
                if st // 16 != (b - 32) % 2: continue
                p = b + (st % 16) / 16
                if kind == 'k': kick_at(tr, p, 'tk', K, 0.85 * v)
                elif kind == 's': tr.add('snare', snare(int(p * 16) % 3, 215), p + H(tr, 0.001), 0.75 * v); tr.log(p, 1 / 16, 'clap', None, v)
                else: tr.add('snare', snare(int(p * 16) % 3, 240, 0.6), p + H(tr, 0.002), 0.3 * v)
            continue
        if 96 <= b < 104: kicks(tr, b, b + 1, 'big', K, 0.85, pattern='1-3'); continue
        kicks(tr, b, b + 1, 'big', K, 0.95, skip=(b + 0.75,) if b % 16 == 15 else ())
    hats(tr, 0, 32, 'tk', open_gain=0.5, closed_gain=0.3)
    hats(tr, 32, 80, 'ar', open_gain=0.0, closed_gain=0.4, ride=0.25, swing=0.04)
    hats(tr, 104, N, 'psy', open_gain=0.55, closed_gain=0.32)
    hats(tr, 112, 144, 'off', open_gain=0, closed_gain=0, ride=0.3)
    claps(tr, 0, 32, (1, 3), 0.55); claps(tr, 104, N, (1, 3), 0.6)
    # ---------------- bass
    roots = lambda b: {'Am': 33, 'F': 29, 'G': 31, 'Em': 28}[PPROG[b % 4]]
    rave_b = []
    for b in range(32, 80):
        for st, ln in ((0, 3), (3, 3), (6, 2), (10, 3), (14, 2)):
            p = b + st / 16; rave_b.append((p, p + ln / 16, roots(b) + (12 if st == 14 else 0), 0.9, st == 0, False))
    place_line(tr, 'bass', rave_b, wave='saw', cutoff=300, res=1.0, env_oct=2.0, env_dec=0.1, amp=(0.002, 0.2, 0.8, 0.03), sub=0.9, drive=2.0)
    off = bass_pattern(104, 168, roots, 'off8', gate=1.8) + bass_pattern(16, 32, roots, 'off8', gate=1.8)
    place_line(tr, 'bass', off, wave='saw', det=0.01, cutoff=1.0, res=1.0, env_oct=2.6, env_dec=0.06, amp=(0.001, 0.08, 0.6, 0.02), sub=0.9,
               drive=2.2, cut_curve=tr.curve([(16, 200), (32, 260), (104, 200), (112, 380), (144, 330), (168, 160)]))
    log_notes(tr, rave_b[::2] + off[::2], 'bass')
    # ---------------- the rave
    for b in range(32, 80, 2):
        if 48 <= b or b % 4 == 0: hoover(tr, b, 0.42)
    for b in range(40, 80, 2): chant(tr, b, 0.48 if b < 64 else 0.55)
    for b in range(32, 96):                  # rave piano stabs on the off-beats
        chd = PIANO[PPROG[b % 4]]
        for st in ((2, 6, 10, 14) if b >= 48 else (2, 10)):
            p = b + st / 16
            for m in chd: tr.add('keys', keys(m + 12, tr.dur(p, 1.5 / 16), 0.9), p, 0.28)
            tr.log(p, 1.5 / 16, 'keys', chd[-1] + 12, 0.9)
    for b in range(80, 96, 2):
        chd = PIANO[PPROG[b % 4]]
        tr.add('vox', choir([m + 12 for m in chd[1:4]], tr.dur(b, 2), 'a', 0.8, att=0.4, rel=1.0, seed=b), b, 0.4)
    # ---------------- hard trance
    for b in range(112, 144):
        chd = [m + 12 for m in PIANO[PPROG[b % 4]][:4]]
        for st in (0, 3, 6, 8, 11, 14):
            p = b + st / 16
            for m in chd[1:]: tr.add('gate', supersaw(m, tr.dur(p, 2 / 16), 0.6, voices=5, cutoff=2600, rel=0.05, octave_sub=0), p, 0.17)
            tr.log(p, 2 / 16, 'gate', chd[-1], 0.6)
    for b in range(112, 144, 2): hoover(tr, b, 0.3, octave=1)
    for b in range(120, 144, 4): chant(tr, b, 0.45)
    drop_fx(tr, 32, 55.0, 0.9, 0.4)
    down_fx(tr, 80, 2, 0.4)
    build_fx(tr, 96, 112, 45, 0.55); snare_roll(tr, 104, 112, 0.5, 4, 32); drop_fx(tr, 112, 55.0, 0.95)
    for b in (48, 64, 128, 144): crash(tr, b, 0.22)

MIX = mix(kick=dict(eq=[(56, 1.5, 1.2), (280, -4, 1.0), (4000, 1.5, 0.8)]), bass=dict(duck=0.7, duck_rel=0.16),
          snare=dict(hp=120, verb=('room', 0.25), comp=(-16, 3, 2, 60), gain=0),
          hoover=dict(group='music', hp=150, duck=0.3, width=1.2, verb=('hall', 0.2), gain=-3),
          keys=dict(group='music', hp=200, verb=('plate', 0.2), gain=-4), gate=dict(group='music', hp=300, duck=0.5, width=0.8, gain=-7),
          vox=dict(gain=0, verb=('plate', 0.25), delay=(0.75, 0.3, 0.2)), _targets=dict(music=-15.0))
