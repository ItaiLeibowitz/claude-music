# T10 FULL ON (F# minor, 139-141 BPM). Full-on psytrance: rolling bass that moves F#-D-E, theme 4 on a squelching
# lead an octave up, twisted FM sweeps, and in the breakdown a Goa-style melody that comes back over the drop.
import numpy as np
from core import hz
from kit import *
from parts import *
from mixes import mix

R = 54
ROOTS16 = [30] * 4 + [30] * 4 + [26] * 2 + [28] * 2 + [30] * 2 + [26, 28]        # 16-bar root plan
GOA = [  # (bar, step, len16, midi)
    (0, 0, 4, 73), (0, 4, 4, 78), (0, 8, 2, 76), (0, 10, 2, 74), (0, 12, 4, 73),
    (1, 0, 4, 69), (1, 4, 2, 71), (1, 6, 2, 73), (1, 8, 8, 66),
    (2, 0, 2, 69), (2, 2, 2, 74), (2, 4, 4, 78), (2, 8, 4, 76), (2, 12, 4, 74),
    (3, 0, 6, 76), (3, 6, 2, 80), (3, 8, 4, 83), (3, 12, 4, 80),
    (4, 0, 4, 85), (4, 4, 4, 81), (4, 8, 8, 78),
    (5, 0, 2, 76), (5, 2, 2, 78), (5, 4, 4, 80), (5, 8, 4, 81), (5, 12, 4, 80),
    (6, 0, 8, 78), (6, 8, 8, 81),
    (7, 0, 8, 80), (7, 8, 4, 76), (7, 12, 4, 73)]
GPROG = {0: 'F#m', 1: 'F#m', 2: 'D', 3: 'E', 4: 'F#m', 5: 'F#m', 6: 'D', 7: 'E'}
PADV = {'F#m': [54, 57, 61, 66], 'D': [50, 54, 57, 62], 'E': [52, 56, 59, 64]}
GROOT = {'F#m': 30, 'D': 26, 'E': 28}

def goa(tr, a, gain=0.6, octave=0, saw=True):
    notes = [(a + bb + st / 16, a + bb + (st + ln) / 16 - 0.005, m + 12 * octave, 0.85, False, False) for bb, st, ln, m in GOA]
    place_line(tr, 'lead', notes, wave='saw', det=0.007, cutoff=2600 if saw else 1400, res=0.6, env_oct=1.0, env_dec=0.2,
               amp=(0.004, 0.3, 0.8, 0.12), glide_t=0.03, vib=0.006, gain=gain)
    log_notes(tr, notes, 'lead', 'goa')

def build(tr):
    N = tr.bars; K = hz(30)
    tr.section('intro', 0, 32); tr.section('riff', 32, 64); tr.section('lift', 64, 96); tr.section('breakdown', 96, 128)
    tr.section('drop', 128, 160); tr.section('tension', 160, 176); tr.section('outro', 176, N)
    for b in range(N):
        if 96 <= b < 120: continue
        if 120 <= b < 128:
            kicks(tr, b, b + 1, 'psy', K, 0.8, pattern='4' if b >= 124 else '1-3'); continue
        skip = (b + 0.75,) if (b % 16 == 15) else ()
        kicks(tr, b, b + 1, 'psy', K, 0.95, skip=skip)
    hats(tr, 0, 96, 'psy', open_gain=0.45, closed_gain=0.3); hats(tr, 124, N, 'psy', open_gain=0.5, closed_gain=0.32)
    hats(tr, 64, 96, 'off', open_gain=0, closed_gain=0, ride=0.2); hats(tr, 128, 160, 'off', open_gain=0, closed_gain=0, ride=0.22)
    claps(tr, 16, 96, (1, 3), 0.5, kind='snare', tone=215); claps(tr, 128, N, (1, 3), 0.55, kind='snare', tone=215)
    # ---------------- bass roll (moves F# - D - E)
    cutc = tr.curve([(16, 150), (32, 260), (64, 300), (96, 300), (120, 150), (128, 320), (160, 300), (168, 180), (176, 300), (200, 150)])
    nr = psy_bass(tr, 16, 96, lambda b: ROOTS16[b % 16], cut=cutc) + psy_bass(tr, 124, 200, lambda b: ROOTS16[b % 16], cut=cutc)
    log_notes(tr, nr[::3], 'bass', 'roll')
    # ---------------- theme 4, squelching, an octave up
    cut = tr.curve([(24, 400), (32, 900), (64, 1400), (96, 800), (128, 1800), (160, 900), (176, 1500), (196, 400)])
    nl = []
    for b in list(range(24, 96)) + list(range(128, 196)):
        if 160 <= b < 168 and b % 2: continue
        rr = R + 12 + (ROOTS16[b % 16] - 30)
        for st, iv, ac in PSY_RIFF[b % 2]:
            p = b + st / 16; nl.append((p, p + 0.65 / 16, rr + iv, 0.9 if ac else 0.6, bool(ac), False))
    place_line(tr, 'acid', nl, wave='saw', cutoff=1.0, res=3.2, env_oct=2.8, env_dec=0.09, acc_oct=1.4, drive=2.6, amp=(0.001, 0.12, 0.65, 0.006),
               cut_curve=cut)
    log_notes(tr, [n for n in nl if n[4]], 'acid', 'psyriff')
    # twisted FM sweeps every 4 bars in the lift and the drop
    for b in list(range(64, 96, 4)) + list(range(132, 160, 4)):
        notes = [(b + 2, b + 2.9, 78, 0.9, False, False), (b + 2.5, b + 3.0, 66, 0.9, False, True)]
        place_line(tr, 'lead2', notes, wave='saw', fm=3.0, fm_ratio=1.5, fm_dec=0.4, cutoff=3000, res=1.5, env_oct=1.0, env_dec=0.4,
                   amp=(0.005, 0.5, 0.8, 0.1), glide_t=0.25, gain=0.35, pan=0.4 * (1 if b % 8 else -1))
        log_notes(tr, notes[:1], 'twist')
    # ---------------- breakdown: pads and the Goa melody, then it rides the drop
    for b in range(96, 128):
        ch = GPROG[b % 8]
        tr.add('pad', pad(PADV[ch], tr.dur(b, 1), cutoff=1500, att=0.3, rel=1.0), b, 0.6); tr.log(b, 1, 'pad', PADV[ch][0], 0.6)
    tr.add('bass', np.zeros(1), 96)
    subn = [(b, b + 0.98, GROOT[GPROG[b % 8]], 0.8, False, False) for b in range(104, 120)]
    place_line(tr, 'bass', subn, wave='saw', cutoff=140, res=0.4, env_oct=0.5, env_dec=0.5, amp=(0.05, 0.4, 0.8, 0.2), sub=1.0, drive=1.0)
    goa(tr, 104, 0.55, saw=False); goa(tr, 112, 0.6)
    goa(tr, 144, 0.5, octave=0); goa(tr, 152, 0.5, octave=0)
    for b in range(104, 120, 2):
        for st in range(0, 16):
            ch = GPROG[b % 8]; ns = PADV[ch]
            p = b + st / 16
            m = ns[(st * 2) % 4] + 12
            tr.add('arp', pluck(m, tr.dur(p, 1 / 16), 0.6, cutoff=1600, dec=0.05, res=1.5), p, 0.3, pan=0.3 * np.sin(st))
    zaps(tr, 32, 96, 4, 0.22); zaps(tr, 128, 176, 2, 0.25)
    down_fx(tr, 96, 2, 0.4)
    build_fx(tr, 112, 128, 42, 0.5); snare_roll(tr, 120, 128, 0.45, 4, 32); drop_fx(tr, 128, hz(30), 0.85)
    for b in (32, 48, 64, 80, 144, 160, 176): crash(tr, b, 0.2)

MIX = mix(kick=dict(eq=[(47, 1.5, 1.2), (280, -4, 1.0), (4000, 1.5, 0.8)]), bass=dict(duck=0.6, duck_rel=0.12),
          acid=dict(hp=200, dist=8, comp=(-20, 3, 3, 60), duck=0.3, delay=(0.75, 0.35, 0.25), verb=('plate', 0.12), gain=-3),
          lead=dict(gain=-2, verb=('hall', 0.35), delay=(0.75, 0.4, 0.32)), lead2=dict(gain=-5, delay=(0.75, 0.45, 0.4)),
          snare=dict(verb=('plate', 0.3), gain=-2), arp=dict(gain=-7), _targets=dict(music=-15.0))
