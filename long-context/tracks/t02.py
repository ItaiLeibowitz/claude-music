# T2 PULSE (A minor, 126 BPM). Theme 2: the arp whose accents spell the call (E E E A over Am, C C C F over F ...).
# Melodic techno: the arp is the hook; a long falling counter-line foreshadows the anthem's peak (C6 B5 A5 G5).
import numpy as np
from core import hz
from kit import *
from parts import *
from themes import arp_notes
from mixes import mix

PROG = [('A', 'm'), ('A', 'm'), ('F', 'M'), ('F', 'M'), ('C', 'M'), ('C', 'M'), ('G', 'M'), ('G', 'M')]
PADV = {'A': [57, 60, 64, 67], 'F': [53, 57, 60, 64], 'C': [55, 60, 64, 71], 'G': [55, 59, 62, 69]}
BASS = {'A': 33, 'F': 29, 'C': 36, 'G': 31}
ARPR = {'A': 57, 'F': 53, 'C': 60, 'G': 55}
IDX_B = [3, 2, 1, 3, 2, 1, 3, 2, 4, 3, 2, 1, 0, 1, 2, 3]     # second arp shape (inverted, still accents on 0 3 6 8)
GATE332 = [0, 3, 6, 8, 11, 14]                              # trance gate for the supersaw chords
def chord(b): return PROG[b % 8]

def build(tr):
    N = tr.bars; K = hz(33)
    tr.section('intro', 0, 32); tr.section('pulse', 32, 80); tr.section('breakdown', 80, 104); tr.section('drop', 104, 144)
    tr.section('second break', 144, 160); tr.section('last drop', 160, 176); tr.section('outro', 176, N)
    # ---------------- drums
    for b in range(N):
        if 80 <= b < 96: continue
        if 96 <= b < 104:
            if b < 100: kick_at(tr, b, 'mt', K, 0.7)
            else: kicks(tr, b, b + 1, 'mt', K, 0.8)
            continue
        if 144 <= b < 152 and b % 2: kicks(tr, b, b + 1, 'mt', K, 0.9, pattern='1-3'); continue
        skip = (b + 0.75,) if b % 8 == 7 and b not in (103, 159) else ()
        kicks(tr, b, b + 1, 'mt', K, 0.92, skip=skip)
    hats(tr, 0, 8, 'sparse', closed_gain=0.25, open_gain=0)
    hats(tr, 8, 80, 'mt', open_gain=0.4, closed_gain=0.27, swing=0.05)
    hats(tr, 104, 144, 'mt', open_gain=0.45, closed_gain=0.3, swing=0.05)
    hats(tr, 152, N, 'mt', open_gain=0.4, closed_gain=0.27, swing=0.05)
    hats(tr, 48, 80, 'off', 0.9, open_gain=0, closed_gain=0, ride=0.22)
    hats(tr, 120, 144, 'off', 1.0, open_gain=0, closed_gain=0, ride=0.25, shaker_g=0.2, swing=0.05)
    hats(tr, 160, 176, 'off', 1.0, open_gain=0, closed_gain=0, ride=0.25, shaker_g=0.2, swing=0.05)
    claps(tr, 16, 80, (1, 3), 0.5); claps(tr, 104, 144, (1, 3), 0.55); claps(tr, 152, 192, (1, 3), 0.5)
    PERC = [(2, 'conga', (hz(62), 'mute'), 0.4, 0.4), (5, 'conga', (hz(57), 'open'), 0.45, 0.45), (7, 'rim', (950.0,), 0.3, -0.3),
            (10, 'conga', (hz(62), 'slap'), 0.4, 0.4), (13, 'conga', (hz(55), 'open'), 0.4, 0.5), (15, 'rim', (950.0,), 0.2, -0.3)]
    perc_loop(tr, 0, 32, PERC, 0.7, swing=0.05); perc_loop(tr, 64, 80, PERC, 0.8, swing=0.05)
    perc_loop(tr, 120, 144, PERC, 0.8, swing=0.05); perc_loop(tr, 176, N, PERC, 0.7, swing=0.05)
    for b in (31, 63, 79, 119, 135, 175):
        for i, st in enumerate((10, 12, 13, 14, 15)):
            tr.add('perc', tom(hz(50 - 3 * i), 0.2), b + st / 16, 0.5, pan=0.4 - 0.2 * i)
    # ---------------- bass: rolling, then the same with a melodic octave turn in the drop
    def br(b): return BASS[chord(b)[0]]
    nb = bass_pattern(16, 80, br, 'kbbb', gate=0.7) + bass_pattern(104, 144, br, 'kbbb', gate=0.7, octave_hits={(1, 14), (3, 6), (3, 14)}) \
        + bass_pattern(152, 192, br, 'kbbb', gate=0.7, octave_hits={(3, 14)})
    place_line(tr, 'bass', nb, wave='saw', cutoff=160, res=1.1, env_oct=2.6, env_dec=0.05, amp=(0.001, 0.08, 0.5, 0.012), sub=0.75,
               drive=1.7, cut_curve=tr.curve([(16, 0.5), (32, 1.0), (104, 1.15), (144, 1.0), (160, 1.2), (192, 0.6)]))
    log_notes(tr, nb[::3], 'bass')
    # ---------------- the pulse
    cut = tr.curve([(0, 380), (16, 450), (32, 900), (64, 1400), (80, 1600), (88, 700), (96, 500), (104, 2200), (144, 1800),
                    (152, 600), (160, 2400), (176, 1500), (N, 500)])
    res = tr.curve([(0, 2.0), (80, 2.2), (96, 3.2), (104, 1.8), (152, 3.0), (160, 1.8)])
    for b in range(0, N - 8):
        if 144 <= b < 152 and b % 2 == 1: continue
        r, q = chord(b)
        idx = IDX_B if (64 <= b < 80 or 120 <= b < 136) else None
        ns = arp_notes(ARPR[r], q, idx) if idx else arp_notes(ARPR[r], q)
        for st in range(16):
            p = b + st / 16; acc = st in (0, 3, 6, 8)
            i = tr.s(p); c = float(cut[min(i, tr.n - 1)]); k = float(res[min(i, tr.n - 1)])
            v = 0.85 if acc else 0.55
            if b >= 176: v *= max(0.0, 1 - (b - 176) / 24)
            if v <= 0.01: continue
            tr.add('arp', pluck(ns[st], tr.dur(p, 1.4 / 16), v, cutoff=c, env_oct=2.2, dec=0.06, res=k), p, 0.55, pan=0.22 if st % 2 else -0.22)
            if acc: tr.log(p, 1 / 16, 'arp', ns[st], v, 'pulse')
    # ---------------- pads
    for b in range(24, 176, 2):
        r, _ = chord(b)
        if 80 <= b < 104: c, g = 1300, 0.9
        elif 104 <= b < 144 or b >= 160: c, g = 1800, 0.6
        else: c, g = 1100, 0.55
        tr.add('pad', pad(PADV[r], tr.dur(b, 2), cutoff=c, att=0.3, rel=1.0), b, g); tr.log(b, 2, 'pad', PADV[r][0], g, 'prog')
    # ---------------- trance-gated supersaw chords in the drops (3-3-2 gate)
    for a, z in ((104, 144), (160, 176)):
        for b in range(a, z):
            r, _ = chord(b); v = [m + 12 for m in PADV[r][1:]]
            for st in GATE332:
                p = b + st / 16; ln = 2 / 16
                for m in v: tr.add('lead2', supersaw(m, tr.dur(p, ln), 0.6, voices=5, cutoff=2200, env_oct=1.0, rel=0.06, octave_sub=0), p, 0.2)
                tr.log(p, ln, 'gate', v[-1], 0.6)
    # ---------------- the falling counter-line (anthem peak, foreshadowed): long notes on a soft square lead
    line = [(0, 84, .5), (.5, 83, .5), (1, 81, 1), (2, 84, .5), (2.5, 81, .5), (3, 77, 1), (4, 76, .5), (4.5, 79, .5), (5, 84, 1),
            (6, 83, .5), (6.5, 81, .5), (7, 79, .75), (7.75, 74, .25)]
    for a in (48, 56, 128, 136, 160, 168):
        notes = [(a + o, a + o + ln - 0.02, m, 0.85, False, i > 0) for i, (o, m, ln) in enumerate(line)]
        place_line(tr, 'lead', notes, wave='sq', pw=0.42, cutoff=1400, res=0.6, env_oct=1.2, env_dec=0.3, amp=(0.02, 0.5, 0.8, 0.25),
                   glide_t=0.06, vib=0.006, det=0.004, gain=0.75)
        log_notes(tr, notes, 'lead', 'sigh')
    # breakdown: choir carries the counter-line, the arp alone underneath
    for b, ns in zip(range(80, 104, 2), [[64, 69, 72], [64, 69, 71], [65, 69, 72], [64, 69, 72], [64, 67, 72], [64, 67, 71],
                                          [62, 67, 71], [62, 67, 74], [64, 69, 76], [64, 69, 72], [65, 69, 72], [64, 67, 72]]):
        tr.add('vox', choir(ns, tr.dur(b, 2), 'a' if b % 4 == 0 else 'o', 0.8, att=0.5, rel=1.2, seed=b), b, 0.5)
        tr.log(b, 2, 'vox', ns[-1], 0.8)
    for a in (88, 96):
        for o, m, ln in line:
            p = a + o
            tr.add('vox', voice(m, tr.dur(p, ln), 'a' if ln >= 1 else 'o', 0.8, vib=0.014, scoop=0.5), p, 0.45, pan=0.1)
            tr.log(p, ln, 'vox', m, 0.8, 'sigh')
    # ---------------- transitions
    build_fx(tr, 28, 32, 45, 0.3); drop_fx(tr, 32, 55.0, 0.45, 0.3)
    down_fx(tr, 80, 2, 0.3)
    build_fx(tr, 96, 104, 45, 0.5); snare_roll(tr, 100, 104, 0.45, 4, 32)
    drop_fx(tr, 104, 55.0, 0.8)
    build_fx(tr, 154, 160, 45, 0.45); snare_roll(tr, 156, 160, 0.4, 8, 32); drop_fx(tr, 160, 55.0, 0.7)
    for b in (48, 64, 120, 136, 176): crash(tr, b, 0.22)

MIX = mix(lead=dict(gain=-4, delay=(0.75, 0.35, 0.3)), lead2=dict(gain=-6, hp=300, width=0.8))
