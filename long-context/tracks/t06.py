# T6 RITUAL (B minor, 131-132.5 BPM). Tribal peak techno: a drum circle. Toms in dotted eighths (3 against 4),
# congas and bongos interlocking, a low chant of many voices, and a three-note synth loop that cycles against the bar.
import numpy as np
from core import hz
from kit import *
from parts import *
from mixes import mix

LOOP3 = [66, 71, 74]           # F#4 B4 D5, one note per 16th, so it turns against the bar
LOOP3B = [66, 71, 76]
PADV = {'Bm': [47, 54, 57, 62], 'G': [43, 50, 54, 59], 'A': [45, 52, 57, 61]}

def chant(tr, b, gain=0.4, high=False):
    # "HO - ya - HO - ye" in low voices (two octaves), a 2-bar figure
    fig = [(0, 47, 3, 'o'), (6, 50, 2, 'a'), (8, 47, 3, 'o'), (14, 52, 2, 'e'), (16, 47, 3, 'o'), (22, 50, 2, 'a'), (24, 54, 6, 'oa')]
    for st, m, ln, v in fig:
        p = b + st / 16
        for oc, g, fs in ((0, 1.0, 0.82), (-12, 0.6, 0.75)) + (((12, 0.4, 1.0),) if high else ()):
            tr.add('vox', voice(m + oc, tr.dur(p, ln / 16), v, 0.9, vib=0.008, scoop=0.8, formant_shift=fs, seed=st + oc), p, gain * g,
                   pan=-0.25 if oc < 0 else 0.25)
        tr.log(p, ln / 16, 'vox', m, 0.9, 'ritual')

def build(tr):
    N = tr.bars; K = hz(35)
    tr.section('intro', 0, 32); tr.section('circle', 32, 64); tr.section('chant', 64, 96); tr.section('drum circle', 96, 112)
    tr.section('drop', 112, 144); tr.section('loop', 144, 160); tr.section('outro', 160, N)
    for b in range(N):
        if 96 <= b < 104: continue
        if 104 <= b < 112: kicks(tr, b, b + 1, 'tk', K, 0.8 + 0.02 * (b - 104)); continue
        kicks(tr, b, b + 1, 'tk', K, 0.93, skip=(b + 0.75,) if b % 16 == 15 else ())
    rk = [k for k in tr.kicks if tr.s(24) <= k < tr.s(96) or tr.s(112) <= k < tr.s(176)]
    tr.add('rumble', rumble(rk, tr.n, hz(35), tr.bpm(100), 1.0, dark=180), 0, 0.5, at_sample=0)
    hats(tr, 0, 96, 'tk', open_gain=0.45, closed_gain=0.28, swing=0.06)
    hats(tr, 112, N, 'tk', open_gain=0.5, closed_gain=0.3, swing=0.06)
    hats(tr, 64, 96, 'off', open_gain=0, closed_gain=0, ride=0.25); hats(tr, 112, 160, 'off', open_gain=0, closed_gain=0, ride=0.28)
    claps(tr, 16, 96, (1, 3), 0.45); claps(tr, 112, N, (1, 3), 0.5)
    # dotted-eighth toms: 3 against 4
    for b in range(32, 176):
        if 96 <= b < 104: continue
        for k in range(6):
            st = k * 3
            if st >= 16: break
            p = b + st / 16; f = (40, 45, 47, 40, 52, 45)[k]
            tr.add('perc', tom(hz(f), 0.25), p + H(tr, 0.002), 0.4 if k else 0.55, pan=(-0.4, 0.3, -0.2, 0.4, -0.3, 0.2)[k])
            tr.log(p, 1 / 16, 'perc', f, 0.5, 'tom3')
    CIRCLE = [(0, 'conga', (hz(55), 'bass'), 0.5, 0.3), (2, 'conga', (hz(62), 'mute'), 0.35, 0.45), (4, 'conga', (hz(62), 'slap'), 0.5, 0.45),
              (6, 'conga', (hz(57), 'open'), 0.45, 0.5), (7, 'conga', (hz(57), 'open'), 0.35, 0.5), (9, 'conga', (hz(74), 'slap'), 0.4, -0.5),
              (10, 'conga', (hz(69), 'open'), 0.4, -0.45), (12, 'conga', (hz(62), 'slap'), 0.5, 0.45), (14, 'conga', (hz(57), 'open'), 0.45, 0.5),
              (15, 'conga', (hz(74), 'mute'), 0.3, -0.5)]
    perc_loop(tr, 0, 176, CIRCLE, 0.75, swing=0.06)
    SH = [(s, 'shaker', (s % 8,), (0.7, 0.35, 0.55, 0.35)[s % 4], -0.4) for s in range(16)]
    perc_loop(tr, 32, 176, SH, 0.45, swing=0.06)
    for b in range(96, 112):                 # drum circle break: toms roll faster every 4 bars
        div = (4, 8, 12, 16)[(b - 96) // 4]
        for k in range(div):
            p = b + k / div
            tr.add('perc', tom(hz((40, 45, 47, 52)[k % 4]), 0.22), p, 0.35 + 0.025 * (b - 96), pan=(-0.4, 0.4)[k % 2])
            tr.log(p, 1 / div, 'perc', 45, 0.5)
    # ---------------- bass: low B drone-pulse, 16ths with the kick ducking it
    nb = bass_pattern(16, 96, lambda b: 35 if b % 8 < 6 else (31 if b % 8 == 6 else 33), 'roll', gate=0.6) + \
         bass_pattern(108, 176, lambda b: 35 if b % 8 < 6 else (31 if b % 8 == 6 else 33), 'roll', gate=0.6)
    place_line(tr, 'bass', nb, wave='saw', cutoff=170, res=1.2, env_oct=2.4, env_dec=0.045, amp=(0.001, 0.06, 0.5, 0.01), sub=0.75, drive=1.8,
               cut_curve=tr.curve([(16, 0.7), (40, 1.0), (112, 1.2), (160, 1.0), (176, 0.6)]))
    log_notes(tr, nb[::3], 'bass')
    # ---------------- the three-note loop
    cut = tr.curve([(32, 500), (64, 1100), (96, 1500), (104, 400), (112, 2200), (144, 3000), (160, 1200), (176, 400)])
    k3 = 0
    for b in range(32, 176):
        if 96 <= b < 104: k3 += 16; continue
        for st in range(16):
            lp_ = LOOP3B if b >= 144 else LOOP3
            m = lp_[k3 % 3]; k3 += 1
            p = b + st / 16
            tr.add('arp', pluck(m, tr.dur(p, 1.2 / 16), 0.9 if (k3 - 1) % 3 == 0 else 0.6, cutoff=float(cut[tr.s(p)]), env_oct=2.0, dec=0.05, res=2.4),
                   p, 0.5, pan=0.3 * np.sin(k3 * 0.7))
            if (k3 - 1) % 3 == 0: tr.log(p, 1 / 16, 'arp', m, 0.8, 'loop3')
    # ---------------- chant
    for b in range(64, 96, 2): chant(tr, b, 0.42)
    for b in range(112, 160, 2): chant(tr, b, 0.45, high=b >= 128)
    for b in range(64, 176, 4):
        ch = 'Bm' if (b // 4) % 4 != 3 else ('G' if b % 32 < 16 else 'A')
        tr.add('pad', pad(PADV[ch], tr.dur(b, 4), cutoff=900, att=1.2, rel=1.5), b, 0.4); tr.log(b, 4, 'pad', PADV[ch][0], 0.4)
    build_fx(tr, 104, 112, 47, 0.5); snare_roll(tr, 108, 112, 0.4, 8, 32); drop_fx(tr, 112, hz(35), 0.85)
    for b in (32, 64, 80, 128, 144, 160): crash(tr, b, 0.2)

MIX = mix(kick=dict(eq=[(62, 1.5, 1.2), (280, -4, 1.0), (4000, 1.0, 0.8)]), rumble=dict(gain=-3), perc=dict(gain=0, verb=('room', 0.3)),
          vox=dict(hp=90, gain=-1, verb=('hall', 0.3)), arp=dict(gain=-4), pad=dict(gain=-6), _targets=dict(drums=-18.0))
