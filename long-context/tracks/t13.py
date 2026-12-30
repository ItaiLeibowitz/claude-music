# T13 CALLBACK (G minor, 143-144 BPM). The night starts remembering. Theme 3 (the acid riff from track 7) returns
# in G over a rolling psy bass; the techno rumble comes back under it; in the break the chant from track 3 is sung
# again in G (D D D, up to G). Then the drums thin out and echo away into the breath.
import numpy as np
from core import hz
from kit import *
from parts import *
from themes import ACID
from mixes import mix

ROOTS = [43, 43, 43, 43, 43, 43, 39, 41]       # G2 .. Eb2 F2
BR = lambda b: ROOTS[b % 8] - 12

def acid(a, z, octave=0):
    out = []
    for b in range(a, z):
        r = ROOTS[b % 8] + 12 * octave
        for st, iv, ac, sl in ACID:
            p = b + st / 16; out.append((p, p + (1.0 if sl else 0.55) / 16, r + iv, 0.9, bool(ac), bool(sl)))
    return out

def build(tr):
    N = tr.bars; K = hz(31)
    tr.section('intro', 0, 32); tr.section('acid returns', 32, 72); tr.section('rumble', 72, 96); tr.section('the chant again', 96, 112)
    tr.section('drop', 112, 144); tr.section('echo out', 144, N)
    for b in range(N):
        if 96 <= b < 108: continue
        if b >= 160: continue
        if b >= 152 and b % 2: continue
        kicks(tr, b, b + 1, 'psy' if b < 72 or b >= 112 else 'tk', K, 0.95 if b < 152 else 0.7, skip=(b + 0.75,) if b % 16 == 15 else ())
    rk = [k for k in tr.kicks if tr.s(72) <= k < tr.s(96)]
    tr.add('rumble', rumble(rk, tr.n, hz(31), tr.bpm(80), 1.0), 0, 0.5, at_sample=0)
    hats(tr, 0, 96, 'psy', open_gain=0.45, closed_gain=0.3); hats(tr, 108, 152, 'psy', open_gain=0.5, closed_gain=0.32)
    hats(tr, 152, 168, 'off', open_gain=0.35, closed_gain=0)
    hats(tr, 72, 96, 'off', open_gain=0, closed_gain=0, ride=0.25); hats(tr, 112, 144, 'off', open_gain=0, closed_gain=0, ride=0.25)
    claps(tr, 8, 96, (1, 3), 0.5, kind='snare', tone=200); claps(tr, 112, 160, (1, 3), 0.55, kind='snare', tone=200)
    # ---------------- bass: psy roll, then techno off-beats under the rumble, then the roll again
    cutc = tr.curve([(16, 150), (32, 270), (72, 270), (112, 320), (144, 280), (160, 120)])
    nr = psy_bass(tr, 16, 72, BR, cut=cutc) + psy_bass(tr, 112, 160, BR, cut=cutc)
    nb = bass_pattern(72, 96, BR, [(2, 0, 1.0), (6, 0, 0.9), (10, 0, 1.0), (14, 0, 0.9)], gate=1.3)
    place_line(tr, 'bass', nb, wave='saw', cutoff=200, res=1.2, env_oct=2.4, env_dec=0.06, amp=(0.001, 0.08, 0.6, 0.012), sub=0.8, drive=1.8)
    log_notes(tr, nr[::3] + nb[::2], 'bass')
    # ---------------- the acid riff, back
    cut = tr.curve([(24, 250), (32, 500), (72, 1200), (96, 700), (108, 2800), (112, 1500), (144, 1800), (160, 500)])
    res = tr.curve([(24, 3.0), (96, 3.6), (108, 3.9), (112, 3.4)])
    na = acid(24, 96) + acid(100, 160)
    place_line(tr, 'acid', na, wave='saw', cutoff=1.0, res=3.3, env_oct=3.0, env_dec=0.16, acc_oct=1.6, drive=2.6, amp=(0.002, 0.25, 0.85, 0.01),
               glide_t=0.04, cut_curve=cut, res_curve=res)
    log_notes(tr, na, 'acid', 'acid')
    nb2 = [n for n in acid(120, 152, octave=1) if (n[0] % 2) >= 1.0]
    place_line(tr, 'acid2', nb2, wave='sq', pw=0.5, cutoff=1.0, res=3.0, env_oct=2.6, env_dec=0.12, acc_oct=1.2, drive=2.2,
               amp=(0.002, 0.2, 0.8, 0.01), glide_t=0.035, cut_curve=cut * 0.9, pan=0.35)
    log_notes(tr, nb2, 'acid2', 'acid')
    # ---------------- the chant again (theme 6 in G: D D D G), with a choir
    for b in range(96, 112, 2):
        r = (74, 79) if b % 8 < 4 else ((70, 75) if b % 8 == 4 else (72, 77))
        for st, m, ln, v in ((0, r[0], 2, 'o'), (3, r[0], 2, 'o'), (6, r[0], 2, 'o'), (8, r[1], 7, 'oa')):
            p = b + st / 16
            tr.add('vox', voice(m, tr.dur(p, ln / 16), v, 0.9, vib=0.012, scoop=0.5, seed=st), p, 0.55); tr.log(p, ln / 16, 'vox', m, 0.9, 'call')
        tr.add('vox', choir([67, 70, 74], tr.dur(b, 2), 'a', 0.7, att=0.5, rel=1.0, seed=b), b, 0.3)
    for b in range(128, 144, 4):
        for st, m, ln, v in ((0, 74, 2, 'o'), (3, 74, 2, 'o'), (6, 74, 2, 'o'), (8, 79, 7, 'oa')):
            p = b + st / 16
            tr.add('vox', voice(m, tr.dur(p, ln / 16), v, 0.9, vib=0.012, scoop=0.5, seed=st), p, 0.45); tr.log(p, ln / 16, 'vox', m, 0.9, 'call')
    for b in range(96, 112, 4):
        tr.add('pad', pad([55, 58, 62, 67], tr.dur(b, 4), cutoff=1100, att=1.0, rel=2.0), b, 0.6); tr.log(b, 4, 'pad', 55, 0.6)
    # echo out: the last kicks and snares sent into long delays
    for b in range(160, 168):
        tr.add('echo', snare(b % 3, 200), b + 0.25, 0.4); tr.add('echo', kick('psy', K), b, 0.5)
    zaps(tr, 32, 96, 4, 0.2); zaps(tr, 112, 152, 2, 0.22)
    down_fx(tr, 96, 2, 0.4)
    build_fx(tr, 104, 112, 43, 0.55); snare_roll(tr, 108, 112, 0.45, 8, 32); drop_fx(tr, 112, hz(31), 0.9)
    down_fx(tr, 152, 8, 0.35)
    for b in (32, 48, 72, 88, 128, 144): crash(tr, b, 0.2)

MIX = mix(kick=dict(eq=[(49, 1.5, 1.2), (280, -4, 1.0), (4000, 1.5, 0.8)]), bass=dict(duck=0.65, duck_rel=0.14), rumble=dict(gain=-3),
          acid=dict(hp=100, dist=10, comp=(-20, 3, 3, 80), duck=0.4, delay=(0.75, 0.32, 0.2), verb=('plate', 0.12), gain=-2),
          acid2=dict(group='music', hp=200, dist=8, duck=0.35, delay=(0.5, 0.35, 0.25), verb=('plate', 0.15), gain=-6),
          snare=dict(verb=('plate', 0.3), gain=-2), echo=dict(group='fx', hp=200, delay=(0.75, 0.6, 1.0), verb=('hall', 0.6), gain=-4),
          _targets=dict(music=-15.0))
