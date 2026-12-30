# T16 HARD RESET (A minor, 148-150 BPM). After the euphoria, a dark, savage reset: hard techno. Distorted kicks over a
# rumble, metal percussion, theme 7 (the stab from track 5) comes back driven hard, a screeching lead, and a left turn:
# eight bars of gabber kicks and shouted "hey"s before slamming back.
import numpy as np
from core import hz
from kit import *
from parts import *
from mixes import mix

STAB = [(2, 1.5, 1.0), (5, 1.5, 0.8), (8, 1.0, 0.9), (10, 2.0, 1.0), (13, 2.0, 0.8)]
CH = [45, 48, 52, 55, 59]           # Am9 (A2 C3 E3 G3 B3)
CH2 = [41, 45, 48, 52, 55]          # Fmaj7(9)

def metal(f0=420.0, var=0):
    r = np.random.default_rng(3000 + var)
    n = int(0.25 * SR); t = np.arange(n) / SR
    out = modal([f0, f0 * 2.31, f0 * 3.89, f0 * 5.43], [1, 0.6, 0.4, 0.25], [0.12, 0.08, 0.05, 0.03], n, r.uniform(0, 6, 4))
    out += hp(r.standard_normal(n), 3000) * np.exp(-t / 0.003) * 0.5
    return np.tanh(2 * out) * 0.6

def build(tr):
    N = tr.bars; K = hz(33)
    tr.section('intro', 0, 32); tr.section('hard groove', 32, 64); tr.section('screech', 64, 72); tr.section('gabber', 72, 80)
    tr.section('break', 80, 96); tr.section('drop', 96, 128); tr.section('strip', 128, 144); tr.section('outro', 144, N)
    for b in range(N):
        if 72 <= b < 80:                               # gabber: long distorted kicks, galloping
            for q in range(4):
                kick_at(tr, b + q / 4, 'gab', K, 0.85)
                if q % 2 == 1: kick_at(tr, b + q / 4 + 0.125, 'gab', K, 0.6)
            continue
        if 80 <= b < 92: continue
        kicks(tr, b, b + 1, 'hard', K, 0.95, skip=(b + 0.75,) if b % 8 == 7 else ())
    rk = [k for k in tr.kicks if tr.s(16) <= k < tr.s(72) or tr.s(96) <= k < tr.s(160)]
    tr.add('rumble', rumble(rk, tr.n, hz(33), tr.bpm(100), 1.0, dark=230), 0, 0.6, at_sample=0)
    hats(tr, 0, 72, 'tk', open_gain=0.5, closed_gain=0.32); hats(tr, 92, N, 'tk', open_gain=0.55, closed_gain=0.34)
    hats(tr, 32, 72, 'off', open_gain=0, closed_gain=0, ride=0.3); hats(tr, 96, 144, 'off', open_gain=0, closed_gain=0, ride=0.32)
    claps(tr, 8, 72, (1, 3), 0.55); claps(tr, 96, N, (1, 3), 0.6)
    for b in list(range(32, 72)) + list(range(96, 160)):
        for st, f, g in ((3, 420, 0.3), (7, 560, 0.2), (11, 420, 0.25), (14, 700, 0.3)):
            if b % 2 and st == 7: continue
            p = b + st / 16
            tr.add('perc', metal(f, (b + st) % 5), p + H(tr, 0.001), g, pan=0.5 if st % 2 else -0.5); tr.log(p, 1 / 16, 'perc', None, g, 'metal')
    # ---------------- bass: off-beat "hard groove" bass with a growl
    roots = lambda b: 33 if b % 8 < 6 else (29 if b % 8 == 6 else 31)
    nb = bass_pattern(24, 72, roots, [(2, 0, 1.0), (6, 0, 0.9), (10, 0, 1.0), (14, 0, 0.9), (15, 12, 0.6)], gate=1.5) + \
         bass_pattern(92, 168, roots, [(2, 0, 1.0), (6, 0, 0.9), (10, 0, 1.0), (13, 12, 0.7), (14, 0, 0.9)], gate=1.5)
    place_line(tr, 'bass', nb, wave='sq', pw=0.45, cutoff=1.0, res=1.8, env_oct=2.6, env_dec=0.07, amp=(0.001, 0.1, 0.6, 0.012), sub=0.7,
               drive=3.0, cut_curve=tr.curve([(24, 160), (40, 260), (96, 320), (144, 280), (168, 150)]))
    log_notes(tr, nb[::2], 'bass')
    # ---------------- theme 7, the stab, now driven hard
    for b in list(range(32, 72)) + list(range(88, 160)):
        chd = CH if b % 8 < 6 else CH2
        for st, ln, v in STAB:
            if b < 48 and st not in (2, 10): continue
            p = b + st / 16
            tr.add('stab', stab([m + 12 for m in chd], tr.dur(p, ln / 16), v * 0.9, cutoff=1200 if b < 96 else 1700, env_oct=2.6, dec=0.07, res=1.6),
                   p, 0.4)
            tr.log(p, ln / 16, 'stab', chd[-1] + 12, v, 'stab')
    # ---------------- screech
    for b in list(range(64, 72, 2)) + list(range(104, 128, 2)) + list(range(144, 152, 2)):
        notes = [(b + 0.5, b + 0.95, 88, 0.9, True, False), (b + 1.0, b + 1.2, 87, 0.8, False, True), (b + 1.25, b + 1.45, 84, 0.8, False, True),
                 (b + 1.5, b + 1.95, 81, 0.9, True, True)]
        place_line(tr, 'lead', notes, wave='sq', pw=0.25, cutoff=1500, res=3.4, env_oct=1.5, env_dec=0.2, acc_oct=1.0, drive=3.0,
                   amp=(0.003, 0.3, 0.8, 0.05), glide_t=0.06, gain=0.32, pan=0.3 * (1 if b % 4 else -1))
        log_notes(tr, notes, 'lead', 'screech')
    # ---------------- shouts
    for b in range(72, 80):
        for q in (0, 2):
            tr.add('vox', voice(69, tr.dur(b + q / 4, 0.15), 'ea', 1.0, vib=0, scoop=1.5, att=0.003, rel=0.1, onset_h=True, seed=q), b + q / 4, 0.55)
            tr.log(b + q / 4, 0.15, 'vox', 69, 1.0, 'hey')
    for b in range(96, 128, 4):
        tr.add('vox', voice(69, tr.dur(b + 0.75, 0.15), 'ea', 1.0, vib=0, scoop=1.5, att=0.003, rel=0.1, onset_h=True), b + 0.75, 0.45)
        tr.log(b + 0.75, 0.15, 'vox', 69, 1.0, 'hey')
    # break: the stab alone in a big room, a dark pad, noise
    for b in range(80, 96, 4):
        tr.add('pad', pad([45, 52, 55, 60], tr.dur(b, 4), cutoff=700, att=1.5, rel=2.0, res=1.2), b, 0.7); tr.log(b, 4, 'pad', 45, 0.7)
    drop_fx(tr, 72, 55.0, 0.6, 0.3); down_fx(tr, 80, 2, 0.45)
    build_fx(tr, 88, 96, 45, 0.55); snare_roll(tr, 92, 96, 0.5, 8, 32); drop_fx(tr, 96, 55.0, 0.95)
    for b in (32, 48, 64, 112, 128, 144): crash(tr, b, 0.22)

MIX = mix(kick=dict(eq=[(56, 1.0, 1.2), (280, -3, 1.0), (3500, 2.0, 0.8)]), rumble=dict(gain=-2, lp=240),
          bass=dict(duck=0.85, duck_rel=0.22, dist=6), perc=dict(gain=-1, verb=('room', 0.3)),
          stab=dict(dist=12, comp=(-20, 3, 3, 60), delay=(0.75, 0.4, 0.3), verb=('plate', 0.25), gain=-2),
          lead=dict(dist=6, gain=-6, verb=('hall', 0.3)), vox=dict(gain=0, verb=('plate', 0.3)), _targets=dict(drums=-18.5))
