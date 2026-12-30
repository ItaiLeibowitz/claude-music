# T9 FOLD (F# minor, 136-140 BPM). Psytechno: the night folds from techno into psytrance inside one track.
# It starts as rumbling techno with an off-beat bass; at the fold the rumble drains away, the bass starts rolling
# kick-bass-bass-bass, and theme 4 (the psy riff) changes from a techno stab into a squelching lead.
import numpy as np
from core import hz
from kit import *
from parts import *
from mixes import mix

R = 54          # F#3
ROOTS = [30, 30, 30, 30, 30, 30, 26, 28]       # F#1 .. D1 E1

def riff_notes(a, z, base, sel=None):
    out = []
    for b in range(a, z):
        for st, iv, ac in PSY_RIFF[(b % 2) if sel is None else sel]:
            p = b + st / 16; out.append((p, p + 0.7 / 16, base + iv, 0.9 if ac else 0.65, bool(ac), iv in (17, 10) and st == 8))
    return out

def build(tr):
    N = tr.bars
    tr.section('techno', 0, 48); tr.section('the fold', 48, 80); tr.section('psy', 80, 112); tr.section('break', 112, 128)
    tr.section('drop', 128, 168); tr.section('outro', 168, N)
    KT, KP = hz(30 + 12) / 2, hz(30)       # both F#1
    for b in range(N):
        if 112 <= b < 124: continue
        kind = 'tk' if b < 72 else 'psy'
        kicks(tr, b, b + 1, kind, KP, 0.93 if kind == 'tk' else 0.95, skip=(b + 0.75,) if b % 16 == 15 else ())
    rk = [k for k in tr.kicks if k < tr.s(72)]
    rum = rumble(rk, tr.n, hz(30), tr.bpm(40), 1.0)
    rum *= np.clip((tr.s(72) - np.arange(tr.n)) / (tr.s(72) - tr.s(56)), 0, 1)        # the rumble drains away
    tr.add('rumble', rum, 0, 0.5, at_sample=0)
    hats(tr, 0, 72, 'tk', open_gain=0.48, closed_gain=0.28, swing=0.02)
    hats(tr, 72, 112, 'psy', open_gain=0.45, closed_gain=0.3)
    hats(tr, 124, N, 'psy', open_gain=0.48, closed_gain=0.32)
    hats(tr, 32, 72, 'off', open_gain=0, closed_gain=0, ride=0.25); hats(tr, 136, 168, 'off', open_gain=0, closed_gain=0, ride=0.22)
    claps(tr, 8, 112, (1, 3), 0.5); claps(tr, 128, N, (1, 3), 0.55, kind='snare', tone=215)
    PERC = [(3, 'rim', (900.0,), 0.3, 0.45), (6, 'conga', (hz(61), 'slap'), 0.3, -0.4), (11, 'rim', (700.0,), 0.25, 0.45)]
    perc_loop(tr, 16, 72, PERC, 0.8)
    # ---------------- bass: techno off-beats, then the roll
    nb = bass_pattern(16, 64, lambda b: ROOTS[b % 8], [(2, 0, 1.0), (6, 0, 0.9), (10, 0, 1.0), (14, 0, 0.9), (15, 12, 0.6)], gate=1.3)
    place_line(tr, 'bass', nb, wave='saw', cutoff=1.0, res=1.2, env_oct=2.4, env_dec=0.06, amp=(0.001, 0.08, 0.6, 0.012), sub=0.8, drive=1.8,
               cut_curve=tr.curve([(16, 140), (32, 200), (56, 220), (64, 180)]))
    log_notes(tr, nb[::2], 'bass')
    roll_cut = tr.curve([(64, 120), (72, 220), (80, 270), (112, 270), (124, 200), (128, 300), (168, 280), (192, 150)])
    nr = psy_bass(tr, 64, 112, lambda b: ROOTS[b % 8], cut=roll_cut) + psy_bass(tr, 124, 192, lambda b: ROOTS[b % 8], cut=roll_cut)
    log_notes(tr, nr[::3], 'bass', 'roll')
    # ---------------- theme 4: first a techno stab (chordal, filtered), then a squelching lead
    for b in range(24, 72):
        for st, iv, ac in PSY_RIFF[b % 2]:
            if not ac and b < 40: continue
            p = b + st / 16; m = R + iv
            tr.add('stab', stab([m, m + 7, m + 12], tr.dur(p, 0.8 / 16), 0.8 if ac else 0.5, cutoff=500 + 12 * (b - 24), dec=0.05), p, 0.32,
                   pan=0.15 * (1 if st % 2 else -1))
            if ac: tr.log(p, 1 / 16, 'stab', m, 0.8, 'psyriff')
    cut = tr.curve([(72, 350), (80, 700), (104, 1300), (112, 900), (123.9, 2800), (128, 1500), (152, 2200), (168, 1200), (184, 400)])
    nl = riff_notes(72, 112, R) + riff_notes(116, 184, R)
    place_line(tr, 'acid', nl, wave='saw', cutoff=1.0, res=3.0, env_oct=2.6, env_dec=0.1, acc_oct=1.3, drive=2.4, amp=(0.001, 0.15, 0.7, 0.008),
               glide_t=0.03, cut_curve=cut)
    log_notes(tr, [n for n in nl if n[4]], 'acid', 'psyriff')
    # answer lead (FM, an octave up) in the drop: long tones that bend
    for b in range(136, 168, 4):
        notes = [(b, b + 0.95, 78, 0.9, False, False), (b + 1, b + 1.45, 81, 0.9, False, True), (b + 1.5, b + 1.95, 79, 0.85, False, True),
                 (b + 2, b + 2.95, 78, 0.9, False, False), (b + 3, b + 3.9, 73, 0.85, False, True)]
        place_line(tr, 'lead', notes, wave='saw', fm=1.4, fm_ratio=2.0, fm_dec=0.2, cutoff=2400, res=0.5, env_oct=0.8, env_dec=0.3,
                   amp=(0.01, 0.4, 0.8, 0.15), glide_t=0.07, vib=0.007, gain=0.6)
        log_notes(tr, notes, 'lead', 'psyanswer')
    # ---------------- break
    for b in range(112, 128, 4):
        tr.add('pad', pad([54, 57, 61, 66], tr.dur(b, 4), cutoff=1100, att=1.5, rel=2.0), b, 0.7); tr.log(b, 4, 'pad', 54, 0.7)
    zaps(tr, 80, 112, 4, 0.22); zaps(tr, 128, 168, 2, 0.25)
    build_fx(tr, 60, 64, 42, 0.3); down_fx(tr, 72, 2, 0.35); drop_fx(tr, 72, hz(30), 0.6, 0.3)
    build_fx(tr, 120, 128, 42, 0.5); snare_roll(tr, 124, 128, 0.42, 8, 32); drop_fx(tr, 128, hz(30), 0.85)
    for b in (32, 48, 96, 144, 160, 168): crash(tr, b, 0.2)

MIX = mix(kick=dict(eq=[(47, 1.5, 1.2), (280, -4, 1.0), (4000, 1.5, 0.8)]), rumble=dict(gain=-3), bass=dict(duck=0.6, duck_rel=0.12),
          stab=dict(gain=-4, delay=(0.75, 0.35, 0.3)),
          acid=dict(hp=150, dist=8, comp=(-20, 3, 3, 60), duck=0.3, delay=(0.75, 0.35, 0.25), verb=('plate', 0.12), gain=-3),
          lead=dict(gain=-4, verb=('hall', 0.35), delay=(0.75, 0.35, 0.3)), snare=dict(verb=('plate', 0.3), gain=-2),
          _targets=dict(music=-15.5))
