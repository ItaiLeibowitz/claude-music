# T12 PHASE (F# minor, 142-143 BPM). Twisted psytrance. The build-up is a phase process: two copies of theme 4 start
# in unison and one slips a sixteenth later every bar; they drift through every interlocking pattern and, after
# sixteen bars, lock back into unison exactly on the drop. The process is the riser.
import numpy as np
from core import hz
from kit import *
from parts import *
from mixes import mix

R = 54
ROOTS = [30, 30, 30, 30, 30, 30, 31, 30]          # F# with a b2 (G) lean
RIFF = PSY_RIFF[0]

def riff_bar(b, shift=0, octave=0, base=R, vel=1.0):
    out = []
    for st, iv, ac in RIFF:
        s2 = (st + shift) % 16
        p = b + s2 / 16
        out.append((p, p + 0.7 / 16, base + iv + 12 * octave, (0.9 if ac else 0.6) * vel, bool(ac), False))
    return out

def build(tr):
    N = tr.bars; K = hz(30)
    tr.section('intro', 0, 32); tr.section('twist', 32, 64); tr.section('counterpoint', 64, 80); tr.section('break', 80, 96)
    tr.section('phase', 96, 112); tr.section('lock', 112, 152); tr.section('last', 152, 176); tr.section('outro', 176, N)
    for b in range(N):
        if 80 <= b < 96: continue
        if 96 <= b < 104: kicks(tr, b, b + 1, 'psy', K, 0.85, pattern='1-3'); continue
        kicks(tr, b, b + 1, 'psy', K, 0.95, skip=(b + 0.75,) if b % 16 == 15 else ())
    hats(tr, 0, 80, 'psy', open_gain=0.45, closed_gain=0.3); hats(tr, 104, N, 'psy', open_gain=0.5, closed_gain=0.32)
    hats(tr, 48, 80, 'off', open_gain=0, closed_gain=0, ride=0.2); hats(tr, 112, 152, 'off', open_gain=0, closed_gain=0, ride=0.22)
    claps(tr, 8, 80, (1, 3), 0.5, kind='snare', tone=205); claps(tr, 104, N, (1, 3), 0.55, kind='snare', tone=205)
    PERC = [(3, 'rim', (1200.0,), 0.25, 0.5), (9, 'rim', (950.0,), 0.2, -0.5), (14, 'conga', (hz(66), 'slap'), 0.25, 0.4)]
    perc_loop(tr, 32, 80, PERC, 0.8); perc_loop(tr, 112, 176, PERC, 0.85)
    cutc = tr.curve([(16, 150), (32, 270), (80, 270), (104, 200), (112, 320), (176, 280), (200, 150)])
    nr = psy_bass(tr, 16, 80, lambda b: ROOTS[b % 8], cut=cutc) + psy_bass(tr, 104, 200, lambda b: ROOTS[b % 8], cut=cutc)
    log_notes(tr, nr[::3], 'bass', 'roll')
    # ---------------- copy A (left) and copy B (right)
    cutA = tr.curve([(24, 500), (32, 1000), (64, 1500), (80, 800), (96, 900), (111.9, 2600), (112, 1800), (152, 1200), (160, 2000), (190, 400)])
    A, B = [], []
    for b in range(24, 190):
        if 80 <= b < 88: continue
        A += riff_bar(b)
        if 64 <= b < 80: B += riff_bar(b, shift=8, octave=1, vel=0.8)          # fixed counterpoint: half a bar apart
        elif 96 <= b < 112: B += riff_bar(b, shift=b - 96, octave=0)            # the phase: one 16th later every bar
        elif 112 <= b < 152: B += riff_bar(b, shift=0, octave=1)                 # locked: unison an octave up
        elif 160 <= b < 176: B += riff_bar(b, shift=3, octave=1, vel=0.85)       # a new lock, three 16ths late
    kw = dict(wave='saw', cutoff=1.0, res=3.1, env_oct=2.6, env_dec=0.085, acc_oct=1.3, drive=2.6, amp=(0.001, 0.12, 0.65, 0.006))
    place_line(tr, 'acid', A, pan=-0.35, cut_curve=cutA, fm=0.0, **kw)
    place_line(tr, 'acid2', B, pan=0.35, cut_curve=cutA * 1.1, **kw)
    log_notes(tr, [n for n in A if n[4]], 'acid', 'psyriff'); log_notes(tr, [n for n in B if n[4]], 'acid2', 'phase')
    # break: riff alone, dry and close, with a dark pad
    for b in range(80, 96, 4):
        tr.add('pad', pad([54, 57, 61, 64], tr.dur(b, 4), cutoff=800, att=1.5, rel=2.0, res=1.0), b, 0.7); tr.log(b, 4, 'pad', 54, 0.7)
    for b in range(88, 96):
        for st, iv, ac in RIFF:
            if not ac: continue
            p = b + st / 16
            tr.add('arp', fm_bell(R + 12 + iv, tr.dur(p, 2 / 16), 0.7, 0.8, 3.5, 1.5), p, 0.5, pan=0.3 * (st % 2 * 2 - 1))
    # twisted FM lead in the lock
    for b in range(120, 152, 8):
        notes = [(b + 4, b + 5.9, 78, 0.9, False, False), (b + 6, b + 6.45, 79, 0.9, False, True), (b + 6.5, b + 7.9, 78, 0.85, False, True)]
        place_line(tr, 'lead', notes, wave='saw', fm=2.2, fm_ratio=2.0, fm_dec=0.3, cutoff=2600, res=0.8, env_oct=0.8, env_dec=0.3,
                   amp=(0.01, 0.4, 0.8, 0.15), glide_t=0.08, vib=0.008, gain=0.5)
        log_notes(tr, notes, 'lead')
    zaps(tr, 32, 80, 4, 0.2); zaps(tr, 112, 176, 2, 0.22)
    down_fx(tr, 80, 2, 0.4)
    build_fx(tr, 96, 112, 42, 0.55); snare_roll(tr, 104, 112, 0.45, 4, 32); drop_fx(tr, 112, hz(30), 0.9)
    for b in (32, 48, 64, 128, 144, 160, 176): crash(tr, b, 0.2)

MIX = mix(kick=dict(eq=[(47, 1.5, 1.2), (280, -4, 1.0), (4000, 1.5, 0.8)]), bass=dict(duck=0.6, duck_rel=0.12),
          acid=dict(hp=180, dist=8, comp=(-20, 3, 3, 60), duck=0.3, delay=(0.75, 0.3, 0.18), verb=('plate', 0.12), gain=-3),
          acid2=dict(group='music', hp=180, dist=8, comp=(-20, 3, 3, 60), duck=0.3, delay=(0.75, 0.3, 0.18), verb=('plate', 0.12), gain=-4),
          lead=dict(gain=-3, verb=('hall', 0.35), delay=(0.75, 0.4, 0.3)), snare=dict(verb=('plate', 0.3), gain=-2), arp=dict(gain=-3),
          _targets=dict(music=-15.0))
