# T5 HANDS (B minor, 129.5-131 BPM). Hard groove. The hands are the instrument: a 12-step clapping figure
# (x x x . x x . x . x x .) runs against the 16-step bar, so it lines up again only every 3 bars. Theme 7, the stab, is
# the hook: a syncopated Bm9 chord with dub delays. Shuffled hats, ride, congas.
import numpy as np
from core import hz
from kit import *
from parts import *
from mixes import mix

CLAP12 = [1, 1, 1, 0, 1, 1, 0, 1, 0, 1, 1, 0]
STAB = [(2, 1.5, 1.0), (5, 1.5, 0.8), (8, 1.0, 0.9), (10, 2.0, 1.0), (13, 2.0, 0.8)]       # (step, len16, vel)
CH = {'Bm': [47, 50, 54, 57, 61], 'G': [43, 47, 50, 54, 57], 'A': [45, 49, 52, 57, 59], 'Em': [40, 47, 50, 55, 59]}
PROG = ['Bm', 'Bm', 'Bm', 'G', 'Bm', 'Bm', 'Em', 'A']
BR = {'Bm': 35, 'G': 31, 'A': 33, 'Em': 28}

def clap12(tr, a, z, gain=0.4, offset=0, bus='perc', pan=0.35):
    i = 0
    for b in range(a, z):
        for st in range(16):
            k = (((b - a) * 16 + st) + offset) % 12
            if CLAP12[k]:
                p = b + st / 16
                tr.add(bus, clap((b + st) % 3, tight=0.7, room=0.06), p + H(tr, 0.0015), gain * (1.0 if k == 0 else 0.75), pan=pan)
                tr.log(p, 1 / 16, 'hands', None, gain, 'clap12')

def build(tr):
    N = tr.bars; K = hz(35 + 12) / 2      # B1 ~ 61.7 Hz -> use 61.7/1? keep at B1
    K = hz(35)
    tr.section('intro', 0, 32); tr.section('hands', 32, 64); tr.section('stab', 64, 96); tr.section('clap break', 96, 112)
    tr.section('drop', 112, 144); tr.section('groove', 144, 160); tr.section('outro', 160, N)
    for b in range(N):
        if 96 <= b < 108: continue
        kicks(tr, b, b + 1, 'tk', K, 0.92, skip=(b + 0.75,) if b % 8 == 7 else ())
    rk = [k for k in tr.kicks if tr.s(32) <= k < tr.s(96) or tr.s(112) <= k < tr.s(176)]
    tr.add('rumble', rumble(rk, tr.n, hz(35), tr.bpm(100), 1.0), 0, 0.4, at_sample=0)
    hats(tr, 0, 96, 'tk', open_gain=0.45, closed_gain=0.3, swing=0.11)
    hats(tr, 104, N, 'tk', open_gain=0.48, closed_gain=0.32, swing=0.11)
    hats(tr, 32, 96, 'off', open_gain=0, closed_gain=0, ride=0.24); hats(tr, 112, 176, 'off', open_gain=0, closed_gain=0, ride=0.27)
    claps(tr, 0, 96, (1, 3), 0.5); claps(tr, 108, N, (1, 3), 0.55)
    clap12(tr, 16, 96, 0.32); clap12(tr, 96, 112, 0.5); clap12(tr, 112, 160, 0.32); clap12(tr, 104, 112, 0.35, offset=6, pan=-0.35)
    CG = [(3, 'conga', (hz(57), 'open'), 0.4, 0.5), (6, 'conga', (hz(62), 'slap'), 0.4, 0.5), (11, 'conga', (hz(57), 'mute'), 0.35, 0.5),
          (14, 'conga', (hz(50), 'open'), 0.45, 0.4), (7, 'cow', (), 0.12, -0.5)]
    perc_loop(tr, 48, 96, CG, 0.85, swing=0.11); perc_loop(tr, 112, 176, CG, 0.85, swing=0.11)
    for b in range(96, 112):                 # the clap break: hands only + a stomping half-time tom
        if b % 2 == 0: tr.add('perc', tom(hz(38), 0.35), b, 0.7)
        tr.add('perc', tom(hz(38), 0.35), b + 0.5, 0.55)
    # ---------------- bass: off-beat 8ths with 16th pickups, very short
    BP = [(2, 0, 1.0), (6, 0, 0.9), (7, 12, 0.6), (10, 0, 1.0), (14, 0, 0.9), (15, 7, 0.6)]
    nb = bass_pattern(16, 96, lambda b: BR[PROG[b % 8]], BP, gate=0.9) + bass_pattern(108, 176, lambda b: BR[PROG[b % 8]], BP, gate=0.9)
    place_line(tr, 'bass', nb, wave='saw', cutoff=210, res=1.4, env_oct=2.6, env_dec=0.05, amp=(0.001, 0.07, 0.5, 0.01), sub=0.8, drive=2.0,
               cut_curve=tr.curve([(16, 0.6), (32, 1.0), (112, 1.25), (160, 1.0), (176, 0.6)]))
    log_notes(tr, nb[::2], 'bass')
    # ---------------- the stab (theme 7)
    cut = tr.curve([(24, 300), (48, 700), (64, 1100), (96, 900), (112, 1500), (144, 1200), (160, 900), (176, 400)])
    for b in range(24, 176):
        if 96 <= b < 104: continue
        if b < 48 and b % 2: continue
        ch = CH[PROG[b % 8]]
        for st, ln, v in STAB:
            if b < 64 and st not in (2, 10): continue
            p = b + st / 16; c = float(cut[tr.s(p)])
            tr.add('stab', stab(ch, tr.dur(p, ln / 16), v * 0.85, cutoff=c, env_oct=2.4, dec=0.08, res=1.4), p, 0.42)
            tr.log(p, ln / 16, 'stab', ch[-1], v, 'stab')
    # high pluck counter in the drop: the call inside the stab's chord (F# F# F# B)
    for b in range(128, 160, 2):
        for st, m, ln in ((0, 78, 2), (3, 78, 2), (6, 78, 2), (8, 83, 6)):
            p = b + st / 16
            tr.add('pluck', pluck(m, tr.dur(p, ln / 16), 0.8, cutoff=2500, env_oct=1.8, dec=0.1), p, 0.4, pan=-0.3)
            tr.log(p, ln / 16, 'pluck', m, 0.8, 'call')
    # vocal: "hey" shouts on the clap pattern's downbeat every 3 bars in the drop
    for b in range(112, 160, 3):
        tr.add('vox', voice(71, tr.dur(b + 0.5, 0.12), 'ea', 0.9, vib=0, scoop=1.2, att=0.004, rel=0.12, onset_h=True), b + 0.5, 0.45)
        tr.log(b + 0.5, 0.12, 'vox', 71, 0.9, 'hey')
    for b in range(24, 176, 4):
        tr.add('pad', pad([m + 12 for m in CH[PROG[b % 8]][1:4]], tr.dur(b, 4), cutoff=700, att=1.0, rel=1.5), b, 0.3)
    build_fx(tr, 104, 112, 47, 0.45); snare_roll(tr, 108, 112, 0.4, 8, 32, kind='clap'); drop_fx(tr, 112, hz(35), 0.8)
    for b in (32, 48, 64, 80, 128, 144): crash(tr, b, 0.2)

MIX = mix(kick=dict(eq=[(62, 1.5, 1.2), (280, -4, 1.0), (4000, 1.0, 0.8)]), rumble=dict(gain=-4), perc=dict(gain=-1),
          stab=dict(delay=(0.75, 0.48, 0.42), verb=('plate', 0.3), gain=-2), pad=dict(gain=-8), _targets=dict(drums=-18.5))
