# T3 CALL AND RESPONSE (E minor, 127-128 BPM). Theme 6: the chant. A voice sings the call ("oh oh oh AH": B B B E),
# a marimba-like pluck answers. Tribal toms and congas; a half-time breakdown where the call is sung slowly.
import numpy as np
from core import hz
from kit import *
from parts import *
from mixes import mix

PROG = ['E', 'E', 'C', 'D']                       # one bar each
PADV = {'E': [52, 55, 59, 62, 66], 'C': [48, 52, 55, 59, 64], 'D': [50, 54, 57, 59, 64]}
BASS = {'E': 28, 'C': 36, 'D': 26}
CALL = {'E': (71, 76), 'C': (67, 72), 'D': (69, 74)}     # repeated note, leap target
RESP = {1: [(0, 74, 2), (2, 71, 2), (4, 69, 2), (6, 71, 2), (8, 67, 3), (11, 64, 3), (14, 67, 2)],
        3: [(0, 78, 2), (2, 76, 2), (4, 74, 2), (6, 69, 2), (8, 71, 4), (12, 74, 2), (14, 71, 2)]}
def ch(b): return PROG[b % 4]

def sing(tr, b, gain=0.55, slow=False, hey=False, vel=0.9):
    r = ch(b); m0, m1 = CALL[r]
    if slow:
        for st, m, ln, v in ((0, m0, 4, 'o'), (4, m0, 4, 'o'), (8, m0, 4, 'o'), (12, m1, 20, 'oa')):
            p = b + st / 16
            tr.add('vox', voice(m, tr.dur(p, ln / 16), v, vel, vib=0.015, scoop=0.7, seed=st), p, gain); tr.log(p, ln / 16, 'vox', m, vel, 'call')
        return
    for st, m, ln, v in ((0, m0, 2, 'o'), (3, m0, 2, 'o'), (6, m0, 2, 'o'), (8, m1, 7, 'oa')):
        p = b + st / 16
        tr.add('vox', voice(m, tr.dur(p, ln / 16), v, vel, vib=0.012, scoop=0.5, onset_h=(hey and st == 8), seed=st + b % 3), p, gain)
        tr.log(p, ln / 16, 'vox', m, vel, 'call')

def answer(tr, b, gain=0.6, cut=2200.0, octave=0):
    for st, m, ln in RESP[b % 4]:
        p = b + st / 16; m = m + 12 * octave
        a1 = pluck(m, tr.dur(p, ln / 16), 0.85, cutoff=cut, env_oct=2.0, dec=0.09, res=0.8, wave='sq')
        a2 = 0.5 * fm_bell(m, tr.dur(p, ln / 16), 0.6, 0.5, 3.0, 1.2)
        sig = np.zeros(max(len(a1), len(a2))); sig[:len(a1)] += a1; sig[:len(a2)] += a2
        tr.add('pluck', sig, p, gain, pan=0.3 if st % 4 else -0.1); tr.log(p, ln / 16, 'pluck', m, 0.85, 'response')

def build(tr):
    N = tr.bars; K = hz(28 + 12)      # E2 41.2 Hz kick tune -> use E1*? kick root 41.2 Hz
    K = hz(28)
    tr.section('intro', 0, 32); tr.section('call', 32, 64); tr.section('strip', 64, 80); tr.section('half-time', 80, 96)
    tr.section('build', 96, 104); tr.section('drop', 104, 136); tr.section('break', 136, 144); tr.section('drop 2', 144, 176)
    tr.section('outro', 176, N)
    # ---------------- drums
    for b in range(N):
        if 80 <= b < 96: kick_at(tr, b, 'mt', K, 0.85); continue          # half-time: one kick per bar
        if 136 <= b < 144: continue
        if 96 <= b < 100: kicks(tr, b, b + 1, 'mt', K, 0.85, pattern='1-3'); continue
        kicks(tr, b, b + 1, 'mt', K, 0.92, skip=(b + 0.75,) if b % 16 == 15 else ())
    hats(tr, 0, 80, 'mt', open_gain=0.4, closed_gain=0.26, swing=0.07)
    hats(tr, 100, 136, 'mt', open_gain=0.45, closed_gain=0.3, swing=0.07)
    hats(tr, 144, N, 'mt', open_gain=0.42, closed_gain=0.28, swing=0.07)
    hats(tr, 112, 136, 'off', open_gain=0, closed_gain=0, ride=0.24); hats(tr, 152, 176, 'off', open_gain=0, closed_gain=0, ride=0.24)
    claps(tr, 8, 80, (1, 3), 0.5); claps(tr, 104, 136, (1, 3), 0.55); claps(tr, 144, 200, (1, 3), 0.5)
    claps(tr, 80, 96, (2,), 0.6, kind='snare')                          # half-time backbeat on beat 3
    # tribal toms: a 2-bar interlocking pattern (low, mid, high + congas)
    T = [(0, 'tom', (hz(40), 0.3), 0.0, 0), (3, 'tom', (hz(45), 0.28), 0.55, -0.35), (6, 'tom', (hz(40), 0.3), 0.6, 0.35),
         (10, 'tom', (hz(47), 0.25), 0.45, -0.35), (12, 'conga', (hz(59), 'slap'), 0.35, 0.5), (14, 'tom', (hz(45), 0.28), 0.5, 0.35),
         (19, 'tom', (hz(45), 0.28), 0.5, -0.35), (22, 'tom', (hz(40), 0.3), 0.55, 0.35), (25, 'conga', (hz(59), 'open'), 0.4, 0.5),
         (27, 'tom', (hz(47), 0.25), 0.5, -0.35), (29, 'tom', (hz(52), 0.2), 0.45, 0.2), (30, 'conga', (hz(64), 'slap'), 0.4, 0.5)]
    perc_loop(tr, 0, 64, T, 0.85, swing=0.06); perc_loop(tr, 72, 96, T, 1.0, swing=0.06)
    perc_loop(tr, 120, 136, T, 0.85, swing=0.06); perc_loop(tr, 136, 176, T, 0.9, swing=0.06); perc_loop(tr, 184, N, T, 0.8, swing=0.06)
    SH = [(s, 'shaker', (s % 8,), (0.7, 0.35, 0.55, 0.35)[s % 4], 0.4) for s in range(16)]
    perc_loop(tr, 32, 64, SH, 0.5, swing=0.07); perc_loop(tr, 104, 176, SH, 0.5, swing=0.07)
    # ---------------- bass: syncopated, with a pickup into each bar
    BP = [(2, 0, 0.9), (3, 0, 0.6), (6, 12, 0.8), (7, 0, 0.7), (10, 0, 0.9), (11, 0, 0.6), (13, 7, 0.75), (14, 12, 0.85), (15, 10, 0.7)]
    def br(b): return BASS[ch(b)]
    nb = bass_pattern(16, 80, br, BP, gate=0.8) + bass_pattern(96, 136, br, BP, gate=0.8) + bass_pattern(144, 192, br, BP, gate=0.8)
    nb_h = [(b + 0.0, b + 0.45, BASS[ch(b)] + 12, 0.9, False, False) for b in range(80, 96)]       # half-time: long notes
    place_line(tr, 'bass', nb, wave='sq', pw=0.45, cutoff=190, res=1.3, env_oct=2.3, env_dec=0.07, amp=(0.001, 0.1, 0.6, 0.015), sub=0.8,
               drive=1.6, cut_curve=tr.curve([(16, 0.6), (32, 1.0), (104, 1.2), (176, 1.0), (192, 0.6)]))
    place_line(tr, 'bass', nb_h, wave='saw', cutoff=220, res=0.8, env_oct=1.5, env_dec=0.2, amp=(0.01, 0.3, 0.7, 0.2), sub=0.9, drive=1.3)
    log_notes(tr, nb[::2], 'bass'); log_notes(tr, nb_h, 'bass')
    # ---------------- pads
    for b in range(24, 184):
        r = ch(b)
        c, g = (1600, 0.8) if 80 <= b < 104 else (1300, 0.5)
        tr.add('pad', pad(PADV[r], tr.dur(b, 1), cutoff=c, att=0.15, rel=0.6), b, g); tr.log(b, 1, 'pad', PADV[r][0], g, 'prog')
    # ---------------- the chant and its answer
    for b in range(32, 64):
        if b % 2 == 0: sing(tr, b, 0.55, hey=(b >= 48 and b % 8 == 6))
        elif b >= 40: answer(tr, b, 0.5, 1600 + 40 * (b - 40))
    for b in range(64, 80, 2): sing(tr, b, 0.5)                      # strip: the voice over drums and bass only
    for b in range(80, 96, 2): sing(tr, b, 0.55, slow=True)
    for b in range(81, 96, 2): answer(tr, b, 0.35, 1200, octave=0)
    for b in range(104, 136):
        if b % 2 == 0: sing(tr, b, 0.6, hey=(b % 8 == 6))
        else: answer(tr, b, 0.55, 2600)
    for b in range(136, 144):                                         # break: the call chopped into stutters
        r = ch(b); m0, m1 = CALL[r]
        for st in range(0, 16, 2 if b < 140 else 1):
            m = m0 if st < 8 else m1
            p = b + st / 16
            tr.add('vox', voice(m, tr.dur(p, 0.9 / 16), 'o' if st < 8 else 'a', 0.8, vib=0, scoop=0.2, att=0.005, rel=0.05), p, 0.45)
            tr.log(p, 1 / 16, 'vox', m, 0.8, 'call')
    for b in range(144, 176):
        if b % 2 == 0: sing(tr, b, 0.6, hey=(b % 8 == 6))
        else: answer(tr, b, 0.55, 3000, octave=1 if b >= 160 else 0)
    # drop 2: the answer also as a stab chord on the off-beats
    for b in range(144, 176):
        r = ch(b); v = [m + 12 for m in PADV[r][1:4]]
        for st in (2, 6, 10, 14):
            p = b + st / 16
            tr.add('stab', stab(v, tr.dur(p, 1.5 / 16), 0.7, cutoff=900, dec=0.07), p, 0.4); tr.log(p, 1 / 16, 'stab', v[-1], 0.7)
    # choir under the half-time section
    for b in range(80, 96, 2):
        r = ch(b); ns = [m + 12 for m in PADV[r][1:4]]
        tr.add('vox', choir(ns, tr.dur(b, 2), 'a', 0.7, att=0.6, rel=1.2, seed=b), b, 0.35)
    # ---------------- transitions
    build_fx(tr, 28, 32, 40, 0.3); drop_fx(tr, 32, 41.2, 0.4, 0.25)
    down_fx(tr, 80, 2, 0.35); drop_fx(tr, 80, 41.2, 0.5, 0.2)
    build_fx(tr, 96, 104, 40, 0.5); snare_roll(tr, 98, 104, 0.45, 4, 32); drop_fx(tr, 104, 41.2, 0.8)
    build_fx(tr, 140, 144, 40, 0.4); snare_roll(tr, 142, 144, 0.4, 8, 32); drop_fx(tr, 144, 41.2, 0.7)
    for b in (48, 64, 120, 160, 176): crash(tr, b, 0.22)

MIX = mix(kick=dict(eq=[(45, 1.5, 1.2), (280, -4, 1.0), (4000, 1.0, 0.8)]), pluck=dict(gain=-3), vox=dict(gain=0, verb=('hall', 0.35)))
