# LONG CONTEXT, the film's script. Times come from the set itself (track starts, swap bars, sections).
from story import scene, TITLES, tb, bar_at, TRK, SCENES
def ov(tid): return int(round(bar_at(TRK[tid - 1]['end']) - bar_at(TRK[tid]['start'])))
SWB = {11: 24, 12: 24}
def swap(tid): return tb(tid, SWB.get(tid, ov(tid) // 2))
def sec(tid, local): return tb(tid, local)          # time of a track-local bar
def sub(name, world, t0, base, keys=()):
    return dict(name=name, world=world, t0=t0, t1=t0 + 9999, start=t0, trans=(0, 0), base=base, keys=list(keys))

# ---------------------------------------------------------------- Act I: the black sea (First Token, Pulse, Call and Response)
OCEAN = dict(P0=-1.0, P1=0.0, P2=0.0, P3=0.7, P4=2.6, P5=1.0, P6=0.0, P7=0.0, lb=1.0, bloom=0.1, exp=1.0)
s4 = swap(4)
scene('ocean1', 'ocean', 0.0, base=OCEAN, keys=[
    (0.0, dict(P1=0.0, fade=1.0)), (0.5, dict(P1=1.0, fade=0.0)),
    (15.4, dict(P4=2.6, P3=0.7)), (61.0, dict(lb=1.0)), (62.5, dict(lb=0.0)),
    (122.7, dict(P4=3.5)), (153.3, dict(P4=2.2)), (336.3, dict(P4=2.4, P3=0.8)),
    (560.0, dict(P4=14.0, P6=0.6)), (swap(3), dict(P4=9.0, P2=0.0, P7=0.0)), (swap(3) + 20, dict(P2=1.0, P7=0.5)),
    (sec(3, 32), dict(P7=1.0, P4=5.0, P6=1.1)), (sec(3, 96), dict(P4=3.0)),
    (s4 - 10.0, dict(P4=2.0, P3=0.8)), (s4 + 1.0, dict(P4=0.3))])
# ---------------------------------------------------------------- under the surface (Undertow)
scene('abyss', 'abyss', s4 - 1.0, trans=(3.0, 0), base=dict(P0=2.0, P1=1.0, P2=3.0, P3=1.0, P4=2.0, P5=1.0, bloom=0.12),
      keys=[(s4 + 30.0, dict(P0=14.0)), (sec(4, 64), dict(P0=16.0, P2=5.0)), (sec(4, 96), dict(P0=12.0, P2=2.0)),
            (sec(4, 112), dict(P2=7.0, P4=3.0))])
# ---------------------------------------------------------------- Act II: the desert (Hands, Ritual)
s5, s6 = swap(5), swap(6)
scene('dusk', 'desert', s5, trans=(3.0, 1), base=dict(P0=1.0, P1=0.0, P2=0.0, P3=1.0, P4=1.0, P5=1.0, P6=9.0, P7=330.0, bloom=0.1),
      keys=[(sec(5, 64), dict(P6=4.0)), (s6, dict(P6=12.0, P0=0.6))])
scene('ritual', 'desert', s6, trans=(8.0, 0), base=dict(P0=0.25, P1=0.4, P2=1.0, P3=0.9, P4=1.0, P5=0.6, P6=9.0, P7=95.0, bloom=0.12),
      keys=[(sec(6, 32), dict(P0=0.0, P1=0.8, P7=85.0)), (sec(6, 96), dict(P6=4.0, P7=70.0)), (sec(6, 112), dict(P1=1.0, P6=14.0, P7=90.0))])
# ---------------------------------------------------------------- the city (Acid Rain)
s7 = swap(7)
scene('rain', 'rain', s7, trans=(3.0, 2), base=dict(P0=0.3, P1=1.0, P2=0.0, P3=6.0, P4=1.0, P5=3.0, P6=0.009, bloom=0.12),
      keys=[(sec(7, 32), dict(P0=1.0)), (sec(7, 112), dict(P2=1.0, P3=9.0)), (sec(7, 144), dict(P2=0.4)), (sec(7, 160), dict(P2=1.0))])
# ---------------------------------------------------------------- the tunnel (Overdrive)
s8 = swap(8)
scene('tunnel', 'tunnel', s8, trans=(0.6, 4), base=dict(P0=38.0, P1=0.0, P2=0.6, P3=1.0, P4=6.0, P5=0.0, P6=0.0, bloom=0.14),
      keys=[(sec(8, 64), dict(P1=0.0, P0=46.0)), (sec(8, 68), dict(P1=0.7)), (sec(8, 96), dict(P3=2.0)), (sec(8, 104), dict(P3=1.0, P1=0.3)),
            (sec(8, 120), dict(P0=60.0, P2=1.0, P1=0.75)), (sec(8, 152), dict(P0=40.0, P1=0.2))])
# ---------------------------------------------------------------- Act III: the fold and the bloom (Fold, Full On)
s9, s10 = swap(9), swap(10)
scene('fold', 'fold', s9, trans=(2.0, 0), base=dict(P0=1.2, P1=0.0, P2=0.0, P3=1.0, P4=1.0, P5=1.0, bloom=0.14),
      keys=[(sec(9, 48), dict(P1=0.0)), (sec(9, 80), dict(P1=0.8, P2=0.25)), (sec(9, 88), dict(P2=1.0)),
            (sec(9, 112), dict(P0=0.6)), (sec(9, 128), dict(P0=1.6))])
scene('bloom', 'bloom', s10, trans=(3.0, 2), base=dict(P0=3.0, P1=1.0, P2=0.55, P3=1.0, P4=3.0, P5=0.035, bloom=0.16),
      keys=[(sec(10, 96), dict(P0=1.5, P2=0.62)), (sec(10, 128), dict(P0=4.0, P2=0.5)), (sec(10, 176), dict(P2=0.7))])
# ---------------------------------------------------------------- the stepwell (Tihai), the mirror (Phase)
s11, s12 = swap(11), swap(12)
scene('mandala', 'mandala', s11, trans=(3.0, 1), base=dict(P0=58.0, P1=70.0, P2=1.0, P3=1.0, P4=0.7, P5=0.01, bloom=0.14),
      keys=[(sec(11, 112), dict(P0=40.0, P1=55.0)), (sec(11, 128), dict(P0=30.0, P1=48.0, P5=0.02)), (sec(11, 176), dict(P0=46.0))])
lock = sec(12, 112)
scene('phase', 'phase', s12, trans=(4.0, 0), base=dict(P0=0.0, P1=0.0, P2=1.0, P3=24.0, P4=4.0, P5=0.0, bloom=0.14),
      keys=[(sec(12, 32), dict(P0=0.05, P1=0.05)), (sec(12, 64), dict(P0=0.3, P1=0.2)), (sec(12, 80), dict(P0=0.45, P1=0.35)),
            (sec(12, 96), dict(P0=0.5, P1=0.45)), (lock - 2.0, dict(P0=0.8, P1=0.6, P5=0.0)), (lock, dict(P0=0.0, P1=0.0, P5=1.0)),
            (lock + 4.0, dict(P5=0.0)), (sec(12, 152), dict(P0=0.1))])
# ---------------------------------------------------------------- memory (Callback)
s13 = swap(13)
scene('memory', 'memory', s13, trans=(0.6, 4), base=dict(P0=3.0, P1=1.0, P2=4.0, P3=0.7, bloom=0.14),
      keys=[(sec(13, 112), dict(P0=4.5)), (sec(13, 144), dict(P0=2.0, P1=0.7))])
# ---------------------------------------------------------------- Act IV: breath, the anthem, the sun
t14, anthem = TRK[14]['start'], sec(15, 16)
scene('breath', 'sky', t14, trans=(8.0, 0), base=dict(P0=0.6, P1=6.0, P2=0.25, P3=0.0, P4=0.6, P5=4.0, P6=0.0, bloom=0.12, lb=1.0),
      keys=[(sec(14, 16), dict(P0=1.0)), (sec(14, 48), dict(P0=1.2)), (sec(14, 56), dict(P0=0.5)),
            (sec(14, 104), dict(P1=16.0, P3=0.35, P2=0.3)), (anthem - 0.5, dict(P1=40.0, P2=0.45, P3=1.0, P6=0.35, P0=0.2))])
scene('orbit', 'orbit', anthem, trans=(1.4, 1), base=dict(P0=-0.15, P1=1.22, P2=0.0, P3=0.0, P4=1.0, P5=1.0, P6=0.0, bloom=0.12, lb=0.0),
      keys=[(anthem + 6.0, dict(P0=0.3)), (sec(15, 48), dict(P0=0.6)), (sec(15, 64), dict(P2=0.3)),
            (sec(15, 96), dict(P6=0.0, P3=0.0, P1=1.25)), (sec(15, 104), dict(P6=0.75, P3=0.55, P1=1.5)),
            (sec(15, 128), dict(P6=0.4)), (sec(15, 144), dict(P6=0.1, P3=0.2, P1=1.3)), (sec(15, 160), dict(P0=0.7)),
            (sec(15, 200), dict(P0=-0.6))])
# ---------------------------------------------------------------- the machine (Hard Reset), the cathedral (Rave Signal)
s16, s17 = swap(16), swap(17)
scene('machine', 'machine', s16, trans=(2.5, 2), base=dict(P0=0.6, P1=0.6, P2=0.0, P3=14.0, P4=5.0, P5=1.0, bloom=0.12),
      keys=[(sec(16, 32), dict(P0=1.0, P1=1.0)), (sec(16, 64), dict(P1=2.0)), (sec(16, 72), dict(P2=0.0)), (sec(16, 72) + 0.1, dict(P2=1.0, P4=10.0)),
            (sec(16, 80), dict(P2=1.0)), (sec(16, 80) + 0.1, dict(P2=0.0, P0=0.4, P4=4.0)), (sec(16, 96), dict(P0=1.0, P1=1.0, P4=7.0)),
            (sec(16, 128), dict(P0=0.5))])
scene('cathedral', 'cathedral', s17, trans=(0.6, 4), base=dict(P0=0.7, P1=0.0, P2=0.0, P3=0.0, P4=2.0, P5=0.02, bloom=0.14),
      keys=[(sec(17, 32), dict(P0=0.7, P1=0.0)), (sec(17, 32) + 0.1, dict(P0=1.0, P1=1.0, P4=3.0)), (sec(17, 80), dict(P1=1.0)),
            (sec(17, 80) + 0.1, dict(P1=0.0, P2=1.0, P0=0.5, P4=1.0)), (sec(17, 96), dict(P2=0.0, P0=0.8)), (sec(17, 112), dict(P3=1.0, P0=1.0, P1=0.0)),
            (sec(17, 112) + 0.1, dict(P1=1.0))])
# ---------------------------------------------------------------- Act V: all at once, then the sea in daylight
s18 = swap(18)
PAN = [
    sub('p_cath', 'cathedral', s17, dict(P0=1.0, P1=1.0, P2=0.0, P3=0.5, P4=3.0, P5=0.02)),
    sub('p_rain', 'rain', s7, dict(P0=1.0, P1=1.0, P2=1.0, P3=8.0, P4=1.0, P5=3.0, P6=0.009)),
    sub('p_dusk', 'desert', s5, dict(P0=1.0, P1=0.0, P2=0.0, P3=1.0, P4=1.0, P5=1.0, P6=9.0, P7=330.0)),
    sub('p_ocean', 'ocean', 0.0, dict(P0=-1.0, P1=1.0, P2=1.0, P3=0.8, P4=8.0, P5=1.0, P6=0.4, P7=1.0)),
    sub('p_ritual', 'desert', s6, dict(P0=0.0, P1=1.0, P2=1.0, P3=0.9, P4=1.0, P5=0.6, P6=9.0, P7=85.0)),
    sub('p_fold', 'fold', s9, dict(P0=1.2, P1=0.8, P2=1.0, P3=1.0, P4=1.0, P5=1.0)),
    sub('p_first', 'ocean', 0.0, dict(P0=-1.0, P1=1.0, P2=0.0, P3=0.6, P4=2.4, P5=1.0, P6=0.0, P7=0.0)),
]
GRID = [PAN[6], sub('g_abyss', 'abyss', s4, dict(P0=14.0, P1=1.0, P2=4.0, P3=1.0, P4=2.0, P5=1.0)), PAN[2], PAN[4],
        PAN[1], sub('g_tunnel', 'tunnel', s8, dict(P0=55.0, P1=0.7, P2=1.0, P3=1.0, P4=6.0, P5=0.0, P6=0.0)), PAN[5],
        sub('g_bloom', 'bloom', s10, dict(P0=3.0, P1=1.0, P2=0.55, P3=1.0, P4=3.0, P5=0.035)),
        sub('g_mandala', 'mandala', s11, dict(P0=40.0, P1=55.0, P2=1.0, P3=1.0, P4=0.7, P5=0.02)),
        sub('g_phase', 'phase', s12, dict(P0=0.0, P1=0.0, P2=1.0, P3=24.0, P4=4.0, P5=0.0)),
        sub('g_orbit', 'orbit', anthem, dict(P0=0.5, P1=1.25, P2=0.3, P3=0.0, P4=1.0, P5=1.0, P6=0.0)),
        PAN[0]]
apps = [s18 - 1.0, sec(18, 32), sec(18, 40), sec(18, 48), sec(18, 56), sec(18, 64), sec(18, 72)]
for p, a in zip(PAN, apps): p['appear'] = a
allat, silence, amaj = sec(18, 80), sec(18, 96), sec(18, 104)
scene('allatonce', 'panels', s18, trans=(0.6, 4), base=dict(P0=0.0, bloom=0.14, flash=0.0),
      keys=[(allat - 0.05, dict(P0=0.0)), (allat, dict(P0=1.0)), (silence - 1.5, dict(flash=0.0)), (silence + 0.3, dict(flash=3.0))])
SCENES[-1]['panels'] = PAN; SCENES[-1]['grid_panels'] = GRID; SCENES[-1]['grid'] = (4, 3)
last = sec(18, 128)
scene('dawn', 'ocean', silence + 0.4, trans=(0.8, 0), base=dict(P0=-0.1, P1=0.0, P2=0.0, P3=0.6, P4=3.0, P5=0.0, P6=2.2, P7=0.0, bloom=0.12, flash=3.0, lb=0.0, sat=1.2, con=1.06),
      keys=[(amaj - 0.5, dict(flash=3.0, P0=-0.1)), (amaj + 3.0, dict(flash=0.0)), (sec(18, 120), dict(P0=-0.02, P4=4.0)),
            (last, dict(P0=0.12, P4=6.0, P3=0.9)), (last + 30.0, dict(P0=0.35, P4=7.0)), (sec(18, 176), dict(P0=0.55, P4=5.0)),
            (sec(19, 64), dict(P0=0.5)), (sec(19, 96), dict(P0=0.05, P4=3.5)), (sec(19, 112), dict(P0=-0.2)),
            (sec(19, 112) + 1, dict(P5=0.0)), (sec(19, 128), dict(P0=-0.55, P3=0.5, P1=1.0, P5=1.0)), (sec(19, 144), dict(P0=-1.0, P3=0.3, lb=0.0)),
            (sec(19, 152), dict(lb=1.0, P4=2.4)), (5395.0, dict(P3=0.15, fade=0.0)), (5402.0, dict(fade=1.0))])

# ---------------------------------------------------------------- titles
TITLES.append((4.0, 13.0, ('center', ('LONG CONTEXT', 54, 0.95, False), ('a 90-minute set, written in code', 18, 0.55, True))))
SUB = {1: 'the first token', 2: 'a pulse', 3: 'the call, answered', 4: 'undertow', 5: 'hands', 6: 'the circle', 7: 'acid rain',
       8: 'overdrive', 9: 'space folds', 10: 'full on', 11: 'tihai', 12: 'out of phase', 13: 'callback', 14: 'breath',
       15: 'the anthem', 16: 'hard reset', 17: 'rave signal', 18: 'all at once', 19: 'the context closes'}
TT = {1: 15.0, 2: swap(2), 3: swap(3), 4: s4 + 3, 5: s5 + 3, 6: s6 + 6, 7: s7 + 3, 8: s8 + 1, 9: s9 + 2, 10: s10 + 3, 11: s11 + 3,
      12: s12 + 4, 13: s13 + 1, 14: t14 + 8, 15: anthem + 10, 16: s16 + 3, 17: s17 + 1, 18: s18 + 1, 19: sec(19, 32)}
for tid, t in TT.items():
    tr = TRK[tid]; bpm = round(tr['bpm0'])
    TITLES.append((t, t + 7.0, ('track', f'{tid:02d}', tr['name'], f"{tr['key']} · {bpm} BPM")))
TITLES.append((5384.0, 5401.0, ('center', ('LONG CONTEXT', 54, 0.95, False), ('music and film written in code by Claude', 18, 0.55, True))))
TITLES.sort()
