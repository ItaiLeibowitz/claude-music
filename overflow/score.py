"""OVERFLOW: the score. Every note, pattern and automation lane lives here."""
import numpy as np

BPM = 122
BEAT = 60.0 / BPM
BAR = 4 * BEAT
SR = 44100
NBARS = 200
TAIL = 7.0
DUR = NBARS * BAR + TAIL
NTOT = int(DUR * SR)


def T(bar, beat=0.0):
    return (bar * 4 + beat) * BEAT


def m2f(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


# ---------------------------------------------------------------- sections
SECTIONS = [
    (0, 'Heartbeat'), (16, 'Pulse'), (32, 'Gravity'), (64, 'Rise'),
    (80, 'Falling'), (112, 'Divine'), (144, 'Overflow'), (176, 'Oneness'),
]

# ---------------------------------------------------------------- harmony
# name: (bass midi, pad voicing, arp root, arp uppers)
MIN = [7, 12, 14, 15, 19]
MAJ = [7, 12, 14, 16, 19]
MAJ7 = [7, 11, 14, 16, 19]
SUS = [7, 12, 14, 17, 19]
CHORDS = {
    'Gm':    (31, [55, 58, 62, 65, 69], 55, MIN),
    'Eb':    (39, [51, 55, 58, 62, 65], 51, MAJ7),
    'Bb':    (34, [53, 58, 60, 62, 65], 58, MAJ),
    'F':     (29, [53, 57, 60, 65, 67], 53, MAJ),
    'Fmaj7': (29, [53, 57, 60, 64, 67], 53, MAJ7),
    'C':     (36, [55, 60, 62, 64, 67], 60, MAJ),
    'Esus4': (40, [52, 59, 64, 69, 71], 52, SUS),
    'E':     (40, [52, 59, 64, 68, 71], 52, MAJ),
    'Am':    (33, [57, 60, 64, 67, 71], 57, MIN),
    'F_a':   (29, [53, 57, 60, 64, 67], 53, MAJ7),
    'C_a':   (36, [55, 60, 62, 64, 67], 60, MAJ),
    'G_a':   (31, [55, 59, 62, 67, 69], 55, MAJ),
    'D':     (38, [54, 57, 62, 66, 69], 50, MAJ),
    'Fend':  (29, [53, 57, 60, 64, 69], 53, MAJ7),
    'Amaj':  (33, [57, 61, 64, 71, 76], 57, MAJ),
}
CHORD_LABEL = {'Gm': 'G minor', 'Eb': 'E♭ major 7', 'Bb': 'B♭ major', 'F': 'F major', 'Fmaj7': 'F major 7',
               'C': 'C major', 'Esus4': 'E sus4', 'E': 'E major', 'Am': 'A minor', 'F_a': 'F major 7',
               'C_a': 'C major', 'G_a': 'G major', 'D': 'D major', 'Fend': 'F major 7', 'Amaj': 'A major'}

PROG = []


def _add(bar, names, each):
    for i, n in enumerate(names):
        PROG.append((bar + i * each, each, n))


_add(0, ['Gm'], 8); _add(8, ['Gm', 'Eb'], 4)
_add(16, ['Gm', 'Eb', 'Gm', 'Eb'], 4)
_add(32, ['Gm', 'Eb', 'Bb', 'F'] * 2, 4)
_add(64, ['Gm', 'Eb', 'Bb', 'F'] * 2, 2)
_add(80, ['Gm', 'Eb', 'Bb', 'F'] * 4, 2)
_add(112, ['Eb', 'Fmaj7', 'Gm', 'Gm', 'Eb', 'Fmaj7', 'C', 'C'], 2)
_add(128, ['Eb', 'Fmaj7', 'Gm', 'C', 'Eb', 'Fmaj7', 'Esus4', 'E'], 2)
_add(144, ['Am', 'F_a', 'C_a', 'G_a'] * 3 + ['Am', 'F_a', 'C_a', 'D'], 2)
_add(176, ['Am', 'F_a', 'C_a', 'G_a'] * 2, 2)
_add(192, ['Fend'], 2); _add(194, ['Amaj'], 6)


def chord_at(bar_f):
    for b, l, n in PROG:
        if b <= bar_f < b + l:
            return n
    return PROG[-1][2]


def merged_prog(b0, b1):
    out = []
    for b, l, n in PROG:
        if b + l <= b0 or b >= b1:
            continue
        s, e = max(b, b0), min(b + l, b1)
        if out and out[-1][2] == n and abs(out[-1][0] + out[-1][1] - s) < 1e-9:
            out[-1] = (out[-1][0], out[-1][1] + (e - s), n)
        else:
            out.append((s, e - s, n))
    return out


def inr(bar, ranges):
    return any(a <= bar < b for a, b in ranges)


# ---------------------------------------------------------------- melodies (beat, dur, midi) per 2-bar phrase
PH_A = [(0, .75, 67), (.75, 2.25, 74), (3, .5, 72), (3.5, .5, 70), (4, 3, 69), (7.5, .5, 62)]
PH_B = [(0, .75, 67), (.75, 2.25, 75), (3, .5, 74), (3.5, .5, 70), (4, 3, 67), (7.5, .5, 65)]
PH_C = [(0, .75, 65), (.75, 2.25, 77), (3, .5, 75), (3.5, .5, 74), (4, 1.5, 72), (5.5, .5, 74), (6, 2, 70)]
PH_D = [(0, .75, 69), (.75, 1.25, 72), (2, 1, 70), (3, 1, 69), (4, 1.5, 65), (5.5, .5, 67), (6, 1.5, 69), (7.5, .5, 62)]
PH_D_LIGHT = [(0, .75, 78), (.75, 1.25, 81), (2, 1, 79), (3, 1, 78), (4, 1.5, 74), (5.5, .5, 76), (6, 2, 78)]  # over D major, already in A: F#5 A5 (highest note of the song)
ANS = [  # bell answers (call and response), beats 4.5..7.5
    [(4.5, .5, 86), (5, .5, 84), (5.5, .5, 82), (6, 1.5, 81)],
    [(4.5, .5, 87), (5, .5, 86), (5.5, .5, 82), (6, 1.5, 79)],
    [(4.5, .5, 89), (5, .5, 87), (5.5, .5, 86), (6, 1.5, 84)],
    [(4.5, .5, 84), (5, .5, 81), (5.5, .5, 79), (6, 1.5, 77)],
]
THEME = [PH_A, PH_B, PH_C, PH_D]


def phrase_notes(ph, bar, tr=0, vel=1.0):
    return [(T(bar, b), d * BEAT, m + tr, vel) for b, d, m in ph]


LEAD, GHOST, BELL, GLASS = [], [], [], []
# Rise: ghost of the theme, filtered, far away
for c in range(2):
    for i, ph in enumerate(THEME):
        GHOST += phrase_notes(ph, 64 + c * 8 + i * 2)
# Drop 1
for c in range(4):
    for i, ph in enumerate(THEME):
        LEAD += phrase_notes(ph, 80 + c * 8 + i * 2)
        if c >= 2:
            BELL += phrase_notes(ANS[i], 80 + c * 8 + i * 2, vel=0.8)
# Drop 2 (lifted a whole step into A minor)
for c in range(4):
    for i, ph in enumerate(THEME):
        bar = 144 + c * 8 + i * 2
        if c == 3 and i == 3:
            notes = phrase_notes(PH_D_LIGHT, bar)
        else:
            notes = phrase_notes(ph, bar, 2)
        LEAD += notes
        if c < 3:
            BELL += phrase_notes(ANS[i], bar, 2, vel=0.8)
        else:  # oneness: the bell sings the lead's line, an octave up
            BELL += [(t, d, m + 12, 0.75) for t, d, m, v in notes]

# Intro foreshadow on bells
BELL += phrase_notes(PH_A, 8, vel=0.75) + phrase_notes(PH_B, 12, vel=0.75)


def _g(bar, items, vel=1.0):
    return [(T(bar, b), d * BEAT, m, vel) for b, d, m in items]


GLASS += _g(112, [(0, 1, 67), (1, 3, 75), (4, 4, 74)])
GLASS += _g(114, [(0, 1, 72), (1, 3, 77), (4, 4, 76)])
GLASS += _g(116, [(0, 1, 74), (1, 3, 79), (4, 2, 77), (6, 2, 74), (8, 4, 72), (12, 4, 70)])
GLASS += _g(120, [(0, 1, 67), (1, 3, 75), (4, 2, 74), (6, 2, 70)])
GLASS += _g(122, [(0, 1, 69), (1, 3, 77), (4, 4, 76)])
GLASS += _g(124, [(0, 1, 76), (1, 5, 84), (6, 2, 79), (8, 8, 76)])
GLASS += _g(128, [(0, 1, 67), (1, 3, 75), (4, 4, 74)], 0.8)
GLASS += _g(130, [(0, 1, 72), (1, 3, 77), (4, 4, 76)], 0.8)
GLASS += _g(132, [(0, 1, 74), (1, 3, 79), (4, 4, 77)], 0.8)
GLASS += _g(134, [(0, 1, 76), (1, 7, 84)], 0.8)

# build: the opening leap, climbing
BELL += _g(136, [(0, .75, 67), (.75, 3, 75)], .7) + _g(138, [(0, .75, 69), (.75, 3, 77)], .75)
BELL += _g(140, [(0, .75, 71), (.75, 3, 76)], .8) + _g(142, [(0, .75, 71), (.75, 2.5, 80)], .85)
# outro memory + the last word
BELL += phrase_notes(PH_A, 184, 2, .7) + phrase_notes(PH_B, 186, 2, .65)
BELL += _g(192, [(0, 1, 72), (1, 3, 81), (4, 4, 79)], .75)
BELL += _g(194, [(0, 1, 76), (1, 11, 85)], .85)
BELL += _g(196, [(0, 1, 69), (.5, 1, 73), (1, 1, 76), (1.5, 1, 83), (2, 6, 88)], .45)

# ---------------------------------------------------------------- rhythm
KICK_R = [(16, 78), (80, 112), (144, 184)]
KICK_SKIP = {(31, 3), (47, 3), (63, 3), (95, 3), (127, 3), (159, 3), (175, 3)}
KICK_MUFFLED_R = [(132, 142)]


def kick_times():
    out = []
    for bar in range(NBARS):
        for b in range(4):
            if (bar, b) in KICK_SKIP:
                continue
            if inr(bar, KICK_R):
                out.append((T(bar, b), 55.0 if bar >= 144 else 49.0, 0))
            elif inr(bar, KICK_MUFFLED_R):
                out.append((T(bar, b), 49.0, 1))
    return out


def heart_times():
    out = [T(0, 2 * k) for k in range(24)]
    m = 11
    r = 0.5 ** (1 / (m - 1))
    per = np.array([2 * r ** i for i in range(m)])
    per *= 16 / per.sum()
    t = T(12)
    for p in per[:-1]:
        out.append(t)
        t += p * BEAT
    out.append(t)
    out += [T(112, 2 * k) for k in range(24)]
    out += [T(184, 2 * k) for k in range(30)]
    return [x for x in out if x < T(16) - 0.05 or x >= T(100)]


BASS_R = [(24, 79), (80, 112), (136, 142), (144, 184)]
ARP_R = [(24, 78), (80, 112), (128, 143), (144, 192)]
ARP2_R = [(160, 176)]
CLAP_R = [(32, 78), (80, 112), (144, 184)]
HAT8_R = [(16, 32)]
HAT16_R = [(32, 78), (80, 112), (144, 188)]
OHAT_R = [(32, 78), (80, 112), (144, 184)]
SHAK_R = [(40, 78), (80, 112), (140, 143), (144, 184)]
PERC_R = [(48, 78), (88, 112), (144, 180)]
RIDE_R = [(96, 112), (152, 176)]
PADS_R = [(4, 200)]
CHOIR_R = [(112, 144), (160, 176), (192, 200)]

PERC_A = [(3, 'mid', .7), (6, 'low', .9), (10, 'mid', .6), (11, 'hi', .5), (14, 'low', .8)]
PERC_B = [(3, 'mid', .7), (6, 'low', .9), (9, 'hi', .5), (10, 'mid', .6), (13, 'hi', .55), (14, 'low', .8), (15, 'hi', .4)]

ROLLS = [(72, 80, 0), (136, 143.75, 1)]
RISERS = [(72, 80), (136, 143.75)]
IMPACTS = [80, 112, 144]
SWELLS = [32, 64, 96, 128, 160]
BREATH_R = [(0, 16), (112, 120), (184, 200)]


# ---------------------------------------------------------------- automation
def lane(points, log=False):
    xs = np.array([T(b) for b, v in points])
    ys = np.array([v for b, v in points], dtype=float)
    if log:
        ys = np.log(ys)

    def f(t):
        v = np.interp(t, xs, ys)
        return np.exp(v) if log else v
    return f


PAD_CUT = lane([(0, 200), (4, 250), (15, 650), (16, 500), (31, 900), (32, 700), (63, 1400), (64, 1200),
                (79, 3200), (80, 2200), (111, 2800), (112, 1100), (123, 2600), (124, 4200), (127, 5200),
                (128, 1400), (143, 6500), (144, 2600), (175, 3600), (176, 2200), (191, 900), (192, 1400),
                (199, 2600), (210, 2600)], log=True)
PAD_GAIN = lane([(0, 0), (4, 0), (8, .8), (16, .8), (32, .65), (64, .7), (79, .95), (80, .8), (111, .85),
                 (112, 1.15), (143, 1.25), (144, .9), (175, 1.0), (176, .9), (194, 1.1), (199, 1.1), (210, 0)])
ARP_CUT = lane([(0, 150), (24, 170), (31, 380), (32, 320), (63, 1300), (64, 1000), (79, 4200), (80, 1900),
                (95, 2300), (96, 1900), (111, 2800), (112, 300), (128, 260), (143, 3600), (144, 2100),
                (175, 3200), (176, 2100), (183, 1100), (191, 300), (210, 300)], log=True)
ARP_DEC = lane([(0, .04), (24, .035), (63, .11), (64, .1), (79, .22), (80, .09), (111, .13), (128, .05),
                (143, .2), (144, .1), (175, .15), (176, .1), (191, .04)], log=True)
ARP_GAIN = lane([(0, .4), (24, .45), (32, .8), (79, 1), (80, .9), (128, .5), (143, 1), (144, .9),
                 (183, .9), (191, .25)])
BASS_CUT = lane([(0, 140), (24, 140), (31, 300), (32, 330), (63, 720), (79, 950), (80, 680), (111, 760),
                 (136, 220), (142, 800), (144, 720), (183, 620), (210, 600)], log=True)
LEAD_CUT = lane([(0, 400), (64, 380), (79, 2400), (80, 3400), (111, 3800), (144, 3800), (176, 3800)], log=True)
LEAD_GAIN = lane([(0, .5), (64, .45), (79, .8), (80, 1), (112, 1), (144, 1), (176, 1)])
VOWEL = lane([(0, 0), (112, 0), (120, 1), (127, 1), (128, .4), (142, 1), (160, .7), (175, 1), (192, .2), (199, 1)])
MUFF_CUT = lane([(0, 150), (132, 150), (142, 1400)], log=True)
