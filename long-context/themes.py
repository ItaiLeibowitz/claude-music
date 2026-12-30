# The night's melodic DNA. Everything is written in A minor here and transposed by each track.
# "The call": three repeated notes on 16ths 0, 3, 6 (a 3-3-2 rhythm), then a held leap up (usually a fourth) on step 8.
A = 69  # A4

# Finale progression (2 bars per chord), 16 bars: Am Am F F C C G G | Am Am F F C C E E
PROG16 = [('A', 'm'), ('A', 'm'), ('F', 'M'), ('F', 'M'), ('C', 'M'), ('C', 'M'), ('G', 'M'), ('G', 'M'),
          ('A', 'm'), ('A', 'm'), ('F', 'M'), ('F', 'M'), ('C', 'M'), ('C', 'M'), ('E', 'M'), ('E', 'M')]
ROOT = {'A': 57, 'F': 53, 'C': 48, 'G': 55, 'E': 52, 'D': 50, 'B': 59}   # roots around A3

# Anthem (theme 1): (bar 0..15, step, len16, midi)
E5, F5, G5, Gs5, A5, B5, C6 = 76, 77, 79, 80, 81, 83, 84
A4, B4, C5, D5 = 69, 71, 72, 74
ANTHEM = [
    # question
    (0, 0, 2, E5), (0, 3, 2, E5), (0, 6, 2, E5), (0, 8, 8, A5),
    (1, 0, 3, G5), (1, 3, 3, E5), (1, 6, 2, D5), (1, 8, 6, E5),
    (2, 0, 2, C5), (2, 3, 2, C5), (2, 6, 2, C5), (2, 8, 8, F5),
    (3, 0, 3, E5), (3, 3, 3, C5), (3, 6, 2, A4), (3, 8, 6, C5),
    (4, 0, 2, E5), (4, 3, 2, E5), (4, 6, 2, E5), (4, 8, 8, G5),
    (5, 0, 3, A5), (5, 3, 3, G5), (5, 6, 2, E5), (5, 8, 6, G5),
    (6, 0, 2, D5), (6, 3, 2, D5), (6, 6, 2, D5), (6, 8, 8, G5),
    (7, 0, 3, A5), (7, 3, 3, G5), (7, 6, 2, D5), (7, 8, 8, B4),
    # answer
    (8, 0, 2, E5), (8, 3, 2, E5), (8, 6, 2, E5), (8, 8, 8, A5),
    (9, 0, 3, C6), (9, 3, 3, B5), (9, 6, 2, A5), (9, 8, 6, E5),
    (10, 0, 2, C5), (10, 3, 2, C5), (10, 6, 2, C5), (10, 8, 8, A5),
    (11, 0, 3, G5), (11, 3, 3, F5), (11, 6, 2, E5), (11, 8, 6, F5),
    (12, 0, 2, E5), (12, 2, 2, G5), (12, 4, 12, C6),
    (13, 0, 4, B5), (13, 4, 4, A5), (13, 8, 8, G5),
    (14, 0, 4, A5), (14, 4, 12, Gs5),
    (15, 0, 4, B5), (15, 4, 4, Gs5), (15, 8, 8, E5),
]

def chord_pcs(r, q):
    base = {'m': (0, 3, 7), 'M': (0, 4, 7)}[q]
    return {(ROOT[r] + i) % 12 for i in base}

def check(melody=ANTHEM, prog=PROG16):
    """strong-position notes should be chord tones (or a deliberate colour we list)"""
    issues = []
    for bar, st, ln, m in melody:
        r, q = prog[bar % len(prog)]
        pcs = chord_pcs(r, q)
        strong = st in (0, 8) or ln >= 6
        if strong and m % 12 not in pcs:
            issues.append((bar, st, m, f'{r}{q}'))
    return issues

def transpose(mel, semis): return [(b, s, l, m + semis) for b, s, l, m in mel]

def call(bar, root5, leap=5, steps=(0, 3, 6), hold=8):
    """the call: three hits of root5 then a held leap"""
    return [(bar, s, 2, root5) for s in steps] + [(bar, 8, hold, root5 + leap)]

# Arp ("the pulse", theme 2): chord-tone ladder index per 16th; accents on 0, 3, 6 (the 5th) and 8 (root up) = the call
ARP_IDX = [2, 0, 1, 2, 0, 1, 2, 1, 3, 2, 1, 0, 1, 2, 3, 4]
ARP_ACC = {0, 3, 6, 8}
def arp_notes(root, quality, idx=ARP_IDX):
    iv = (0, 3, 7) if quality == 'm' else (0, 4, 7)
    ladder = [root + iv[i % 3] + 12 * (i // 3) for i in range(9)]
    return [ladder[i] for i in idx]

# Acid riff (theme 3) in semitones from the root (root in octave 2): (step, interval, accent, slide)
ACID = [(0, 0, 1, 0), (1, 0, 0, 0), (2, 12, 0, 1), (3, 0, 1, 0), (4, 3, 0, 0), (5, 12, 0, 1), (6, 0, 1, 0), (7, 10, 0, 0),
        (8, 5, 1, 1), (9, 17, 0, 1), (10, 3, 0, 0), (11, 0, 0, 0), (12, 7, 1, 0), (13, 12, 0, 1), (14, 10, 0, 0), (15, 0, 0, 0)]

if __name__ == '__main__':
    print('anthem issues:', check())
