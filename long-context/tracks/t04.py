# T4 UNDERTOW (E minor, 128-129.5 BPM). Deeper and darker: the bassline is the hook (a low square riff with slides),
# a siren that bends a minor sixth, the first rumble of the night. It pulls Act I down before Act II drives.
import numpy as np
from core import hz
from kit import *
from parts import *
from mixes import mix

# bass hook (1 bar) in semitones from E1, (step, interval, vel, accent, slide)
HOOK = [(2, 0, 0.9, 1, 0), (3, 0, 0.6, 0, 0), (5, 12, 0.8, 0, 1), (6, 10, 0.8, 0, 1), (8, 0, 0.9, 1, 0), (10, 3, 0.7, 0, 0),
        (11, 0, 0.6, 0, 0), (13, 7, 0.8, 1, 0), (14, 12, 0.85, 0, 1), (15, 10, 0.7, 0, 1)]
HOOK_B = [(2, 0, 0.9, 1, 0), (3, 0, 0.6, 0, 0), (5, 12, 0.8, 0, 1), (6, 15, 0.9, 1, 1), (7, 12, 0.7, 0, 1), (8, 0, 0.9, 1, 0),
          (10, 5, 0.8, 0, 0), (11, 3, 0.7, 0, 1), (13, 0, 0.8, 1, 0), (14, 12, 0.85, 0, 1), (15, 7, 0.7, 0, 1)]
ROOTS = [28, 28, 28, 26, 28, 28, 24, 26]     # E E E D E E C D (bar roots, 8-bar cycle)
PADV = {28: [52, 55, 59, 62], 26: [50, 54, 57, 62], 24: [48, 52, 55, 59]}

def build(tr):
    N = tr.bars; K = hz(28)
    tr.section('intro', 0, 32); tr.section('undertow', 32, 64); tr.section('siren', 64, 96); tr.section('deep break', 96, 112)
    tr.section('drop', 112, 144); tr.section('rumble', 144, 160); tr.section('outro', 160, N)
    for b in range(N):
        if 96 <= b < 108: continue
        if 108 <= b < 112: kicks(tr, b, b + 1, 'tk', K, 0.85); continue
        kicks(tr, b, b + 1, 'tk' if b >= 64 else 'mt', K, 0.92, skip=(b + 0.75,) if b % 16 == 15 else ())
    # rumble under the second half (the techno engine starts here)
    rk = [k for k in tr.kicks if tr.s(64) <= k < tr.s(96) or tr.s(112) <= k < tr.s(176)]
    tr.add('rumble', rumble(rk, tr.n, hz(28), tr.bpm(100), 1.0), 0, 0.45, at_sample=0)
    hats(tr, 0, 96, 'tk', open_gain=0.42, closed_gain=0.25, swing=0.04)
    hats(tr, 108, N, 'tk', open_gain=0.45, closed_gain=0.27, swing=0.04)
    hats(tr, 48, 96, 'off', open_gain=0, closed_gain=0, ride=0.2); hats(tr, 128, 160, 'off', open_gain=0, closed_gain=0, ride=0.25)
    claps(tr, 16, 96, (1, 3), 0.45); claps(tr, 112, N, (1, 3), 0.5)
    claps(tr, 32, 96, (3,), 0.3, kind='rim', step_off=2, bus='perc')
    PERC = [(1, 'rim', (720.0,), 0.3, -0.5), (6, 'conga', (hz(52), 'mute'), 0.35, 0.4), (9, 'rim', (720.0,), 0.25, -0.5),
            (11, 'conga', (hz(47), 'open'), 0.4, 0.4), (14, 'conga', (hz(52), 'slap'), 0.3, 0.5)]
    perc_loop(tr, 0, 96, PERC, 0.8, swing=0.04); perc_loop(tr, 112, N, PERC, 0.85, swing=0.04)
    # ---------------- the bass hook
    def hook_bar(b):
        pat = HOOK_B if (b % 8 in (3, 7) or 128 <= b < 144) else HOOK
        r = ROOTS[b % 8]
        return [(st, 1.1 if not sl else 1.0, r + iv, v, bool(ac), bool(sl)) for st, iv, v, ac, sl in pat]
    nb = seq(16, 96, hook_bar) + seq(112, 176, hook_bar)
    cut = tr.curve([(16, 110), (32, 180), (64, 240), (96, 300), (112, 260), (144, 330), (160, 200), (176, 120)])
    place_line(tr, 'bass', nb, wave='sq', pw=0.5, cutoff=1, res=2.2, env_oct=2.8, env_dec=0.09, acc_oct=1.0, amp=(0.001, 0.15, 0.7, 0.012),
               sub=0.8, drive=2.0, glide_t=0.035, cut_curve=cut)
    log_notes(tr, nb, 'bass', 'undertow')
    # ---------------- dark pads, the siren, the vocal stutter
    for b in range(24, 168, 2):
        r = ROOTS[b % 8]
        c, g = (900, 0.9) if 96 <= b < 112 else (800, 0.45)
        tr.add('pad', pad(PADV[r], tr.dur(b, 2), cutoff=c, att=0.6, rel=1.2, res=0.8), b, g); tr.log(b, 2, 'pad', PADV[r][0], g)
    def siren(a, m_from, m_to, bars, gain=0.4):
        notes = [(a, a + bars * 0.5 - 0.05, m_from, 0.9, False, False), (a + bars * 0.5, a + bars - 0.05, m_to, 0.9, False, True)]
        place_line(tr, 'lead', notes, wave='saw', det=0.006, cutoff=900, res=1.0, env_oct=0.5, env_dec=0.5, amp=(0.2, 1.0, 1.0, 0.4),
                   glide_t=0.9, vib=0.004, gain=gain)
        log_notes(tr, notes, 'siren')
    for a in range(64, 96, 8): siren(a, 64, 72, 4); siren(a + 4, 72, 71, 4, 0.35)
    for a in range(128, 160, 8): siren(a, 76, 84, 4, 0.35); siren(a + 4, 84, 83, 4, 0.3)
    for b in range(96, 112):                                  # deep break: a single sung note, chopped by a 3-3-2 gate
        m = 71 if b < 104 else (72 if b % 4 < 2 else 74)
        for st in (0, 3, 6, 8, 11, 14):
            p = b + st / 16
            tr.add('vox', voice(m, tr.dur(p, 1.6 / 16), 'a', 0.75, vib=0, scoop=0.3, att=0.006, rel=0.08), p, 0.4, pan=0.2 * ((st % 2) * 2 - 1))
            tr.log(p, 1.6 / 16, 'vox', m, 0.75)
    for b in range(144, 160, 2):
        for st in (0, 3, 6):
            p = b + st / 16
            tr.add('vox', voice(71, tr.dur(p, 1.6 / 16), 'o', 0.75, vib=0, scoop=0.3, att=0.006, rel=0.08), p, 0.35); tr.log(p, 0.1, 'vox', 71, 0.75)
        tr.add('vox', voice(76, tr.dur(b + 0.5, 0.4), 'oa', 0.8, scoop=0.6), b + 0.5, 0.4); tr.log(b + 0.5, 0.4, 'vox', 76, 0.8, 'call')
    # stabs (dub techno) in the drop
    for b in range(112, 144):
        r = ROOTS[b % 8]; v = [m + 12 for m in PADV[r]]
        for st in (3, 10):
            p = b + st / 16
            tr.add('stab', stab(v, tr.dur(p, 1 / 16), 0.7, cutoff=600, env_oct=2.5, dec=0.08), p, 0.35); tr.log(p, 1 / 16, 'stab', v[-1], 0.7)
    # transitions
    build_fx(tr, 60, 64, 40, 0.3); drop_fx(tr, 64, 41.2, 0.5, 0.3)
    down_fx(tr, 96, 2, 0.35)
    build_fx(tr, 104, 112, 40, 0.45); snare_roll(tr, 108, 112, 0.4, 8, 32); drop_fx(tr, 112, 41.2, 0.8)
    for b in (32, 48, 80, 128, 144, 160): crash(tr, b, 0.2)

MIX = mix(kick=dict(eq=[(45, 1.5, 1.2), (280, -4, 1.0), (4000, 1.0, 0.8)]), bass=dict(duck=0.85, duck_rel=0.22),
          rumble=dict(group='low', hp=30, lp=200, gain=-4), lead=dict(gain=-6, verb=('hall', 0.4)), pad=dict(gain=-3),
          _targets=dict(low=-17.0, music=-16.5))
