# The set: where each track sits on the global grid, and the tempo map.
from core import TempoMap
# (id, module, name, length_bars, overlap_with_previous_bars, key)
PLAN = [
    (1, 't01', 'First Token', 176, 0, 'Am'),
    (2, 't02', 'Pulse', 208, 32, 'Am'),
    (3, 't03', 'Call and Response', 208, 32, 'Em'),
    (4, 't04', 'Undertow', 192, 32, 'Em'),
    (5, 't05', 'Hands', 192, 32, 'Bm'),
    (6, 't06', 'Ritual', 192, 32, 'Bm'),
    (7, 't07', 'Acid Rain', 208, 32, 'Em'),
    (8, 't08', 'Overdrive', 192, 32, 'Bm'),
    (9, 't09', 'Fold', 208, 32, 'F#m'),
    (10, 't10', 'Full On', 208, 32, 'F#m'),
    (11, 't11', 'Tihai', 192, 32, 'C#m'),
    (12, 't12', 'Phase', 208, 32, 'F#m'),
    (13, 't13', 'Callback', 192, 32, 'Gm'),
    (14, 't14', 'Breath', 120, 32, 'Am'),
    (15, 't15', 'Anthem', 208, 16, 'Am'),
    (16, 't16', 'Hard Reset', 176, 32, 'Am'),
    (17, 't17', 'Rave Signal', 176, 32, 'Am'),
    (18, 't18', 'All at Once', 240, 32, 'Am'),
    (19, 't19', 'Context Closes', 176, 32, 'A'),
]
TRACKS = []; s = 0
for tid, mod, nm, L, ov, k in PLAN:
    s = s - ov; TRACKS.append((tid, mod, nm, s, L, k)); s = s + L
START = {t[0]: t[3] for t in TRACKS}
def S(i): return START[i]
TEMPO = [(0, 125), (S(2), 126), (S(3), 127), (S(4), 128), (S(5), 129.5), (S(6), 131), (S(7), 132.5), (S(8), 134),
         (S(9) - 16, 135.5), (S(9) + 16, 137), (S(10), 139), (S(10) + 32, 140), (S(11), 141), (S(12), 142), (S(13), 143),
         (S(14) + 56, 144), (S(14) + 104, 148), (S(16), 148), (S(16) + 32, 150), (S(19) + 176, 150)]
TOTAL_BARS = TRACKS[-1][3] + TRACKS[-1][4]
TM = TempoMap(TEMPO, TOTAL_BARS + 8)
if __name__ == '__main__':
    for tid, mod, nm, s, b, k in TRACKS:
        print(f'{tid:2d} {nm:20s} {k:4s} bars {s:5d}-{s+b:5d}  {TM.time(s)/60:6.2f} -> {TM.time(s+b)/60:6.2f} min  bpm {TM.bpm(s):.1f}-{TM.bpm(s+b):.1f}')
    print('total', TOTAL_BARS, 'bars', TM.time(TOTAL_BARS) / 60, 'min')
