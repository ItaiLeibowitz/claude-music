# T7 ACID RAIN (E minor, 132.5-134 BPM). Theme 3: a 303 riff whose accents spell the call (E E E, slide up to A).
# Acid techno: the filter opens across three minutes; in the breakdown the resonance screams on its own; a second,
# higher 303 answers in the drop; the filter then wobbles in dotted eighths against the bar.
import numpy as np
from core import hz
from kit import *
from parts import *
from themes import ACID
from mixes import mix

ACID_B = [(0, 0, 1, 0), (1, 12, 0, 1), (2, 0, 0, 0), (3, 0, 1, 0), (4, 15, 0, 1), (5, 12, 0, 1), (6, 0, 1, 0), (7, 7, 0, 0),
          (8, 5, 1, 1), (9, 17, 0, 1), (10, 15, 0, 1), (11, 12, 0, 0), (12, 10, 1, 0), (13, 22, 0, 1), (14, 19, 0, 1), (15, 12, 0, 0)]
ROOTS = [40, 40, 40, 40, 40, 40, 36, 38]        # E2 ... C2 D2 at the end of each 8

def acid_notes(a, z, octave=0, alt_every=4, rests=()):
    out = []
    for b in range(a, z):
        pat = ACID_B if (b % alt_every == alt_every - 1) else ACID
        r = ROOTS[b % 8] + 12 * octave
        for st, iv, ac, sl in pat:
            if st in rests: continue
            p = b + st / 16
            out.append((p, p + (1.0 if sl else 0.55) / 16, r + iv, 0.9, bool(ac), bool(sl)))
    return out

def build(tr):
    N = tr.bars; K = hz(28)
    tr.section('intro', 0, 32); tr.section('acid', 32, 96); tr.section('scream', 96, 112); tr.section('drop', 112, 144)
    tr.section('wobble', 144, 160); tr.section('last drop', 160, 176); tr.section('outro', 176, N)
    for b in range(N):
        if 96 <= b < 108: continue
        kicks(tr, b, b + 1, 'tk', K, 0.93, skip=(b + 0.75,) if b % 16 == 15 else ())
    rk = [k for k in tr.kicks if tr.s(32) <= k < tr.s(96) or tr.s(112) <= k < tr.s(192)]
    tr.add('rumble', rumble(rk, tr.n, hz(28), tr.bpm(100), 1.0), 0, 0.5, at_sample=0)
    hats(tr, 0, 96, 'tk', open_gain=0.45, closed_gain=0.28, swing=0.03)
    hats(tr, 108, N, 'tk', open_gain=0.5, closed_gain=0.3, swing=0.03)
    hats(tr, 48, 96, 'off', open_gain=0, closed_gain=0, ride=0.25); hats(tr, 112, 176, 'off', open_gain=0, closed_gain=0, ride=0.28)
    claps(tr, 16, 96, (1, 3), 0.5); claps(tr, 112, N, (1, 3), 0.55)
    PERC = [(3, 'rim', (880.0,), 0.3, 0.4), (7, 'rim', (880.0,), 0.2, 0.4), (10, 'rim', (660.0,), 0.3, -0.4), (14, 'tamb', (1,), 0.25, -0.3)]
    perc_loop(tr, 64, 96, PERC, 0.9); perc_loop(tr, 112, 176, PERC, 0.9)
    # ---------------- bass: a plain sub on the off-beats so the 303 owns the mids
    nb = bass_pattern(32, 96, lambda b: ROOTS[b % 8] - 12, 'off8', gate=1.6) + bass_pattern(112, 192, lambda b: ROOTS[b % 8] - 12, 'off8', gate=1.6)
    place_line(tr, 'bass', nb, wave='saw', cutoff=120, res=0.5, env_oct=1.0, env_dec=0.08, amp=(0.002, 0.1, 0.7, 0.03), sub=1.0, drive=1.2)
    log_notes(tr, nb[::2], 'bass')
    # ---------------- the 303
    cut = tr.curve([(16, 140), (32, 220), (64, 420), (96, 700), (98, 450), (111.5, 3400), (112, 1100), (144, 1400), (160, 1700),
                    (176, 900), (200, 200)])
    res = tr.curve([(16, 2.8), (64, 3.3), (96, 3.5), (111, 3.9), (112, 3.4), (176, 3.2)])
    # dotted-eighth filter wobble in the wobble section
    t = np.arange(tr.n) / SR; wob = np.ones(tr.n)
    i0, i1 = tr.s(144), tr.s(160); per = 0.75 * tr.beat(150)
    wob[i0:i1] = 0.55 + 0.9 * (0.5 + 0.5 * np.cos(2 * np.pi * (t[i0:i1] - t[i0]) / per))
    na = acid_notes(16, 96) + acid_notes(96, 112, rests=(1, 4, 7, 10, 13)) + acid_notes(112, 192)
    place_line(tr, 'acid', na, wave='saw', cutoff=1.0, res=3.3, env_oct=3.0, env_dec=0.17, acc_oct=1.6, drive=2.6,
               amp=(0.002, 0.25, 0.85, 0.01), glide_t=0.04, cut_curve=cut * wob, res_curve=res)
    log_notes(tr, na, 'acid', 'acid')
    # second 303 an octave up, square, answering in the second half of each 2 bars
    nb2 = [n for n in acid_notes(128, 176, octave=1) if (n[0] % 2) >= 1.0]
    place_line(tr, 'acid2', nb2, wave='sq', pw=0.5, cutoff=1.0, res=3.0, env_oct=2.6, env_dec=0.12, acc_oct=1.2, drive=2.2,
               amp=(0.002, 0.2, 0.8, 0.01), glide_t=0.035, cut_curve=cut * 0.9, pan=0.35)
    log_notes(tr, nb2, 'acid2', 'acid')
    # breakdown: a cold pad and a long sung E
    for b in range(96, 112, 4):
        tr.add('pad', pad([52, 55, 59, 64], tr.dur(b, 4), cutoff=900, att=1.5, rel=2.0), b, 0.6); tr.log(b, 4, 'pad', 52, 0.6)
    tr.add('vox', choir([64, 71, 76], tr.dur(100, 12), 'a', 0.8, att=3.0, rel=2.0), 100, 0.35); tr.log(100, 12, 'vox', 76, 0.8)
    build_fx(tr, 104, 112, 40, 0.5); snare_roll(tr, 108, 112, 0.42, 4, 32); drop_fx(tr, 112, hz(28), 0.85)
    build_fx(tr, 156, 160, 40, 0.35); drop_fx(tr, 160, hz(28), 0.6)
    for b in (32, 48, 64, 80, 128, 144, 176): crash(tr, b, 0.2)

MIX = mix(kick=dict(eq=[(45, 1.5, 1.2), (280, -4, 1.0), (4000, 1.0, 0.8)]), rumble=dict(gain=-3),
          acid=dict(hp=90, dist=10, comp=(-20, 3, 3, 80), duck=0.45, delay=(0.75, 0.32, 0.2), verb=('plate', 0.12), gain=-1),
          acid2=dict(group='music', hp=200, dist=8, duck=0.35, delay=(0.5, 0.35, 0.25), verb=('plate', 0.15), gain=-6),
          pad=dict(gain=-5), _targets=dict(music=-15.0))
