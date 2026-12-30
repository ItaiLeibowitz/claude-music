"""
score.py: One at a Time.

The rule: one sound, a click. One click a second is the note C, eight octaves below middle C
(middle C = 256 clicks a second, the old "scientific" tuning). So 120 BPM is C too, and the
opening tick, the beat, the bass and the choir are the same note at different speeds.
"""
import os
import numpy as np
from scipy.interpolate import PchipInterpolator


def here(*p):
    """a path next to this file, so the scripts run from any folder"""
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), *p)


BAR = 2.0                    # seconds. 120 BPM
C4 = 256.0
T_LAND, T_FALL, T_GROOVE, T_BREAK, T_CANON, T_DROP, T_LAST = 28., 62., 68., 116., 140., 172., 206.
T_SLOW = 210.
T_END = 240.0                # the last click
DUR = 256.0

RATIO = {'C': 1, 'Db': 16 / 15, 'D': 9 / 8, 'd': 10 / 9, 'Eb': 6 / 5, 'E': 5 / 4, 'F': 4 / 3, 'G': 3 / 2,
         'Ab': 8 / 5, 'A': 5 / 3, 'Bb': 9 / 5, 'B': 15 / 8}


def hz(n):
    """'Eb4' -> Hz, whole-number ratios to C"""
    return C4 * RATIO[n[:-1]] * 2.0 ** (int(n[-1]) - 4)


def bar(b, beat=0.0):
    return b * BAR + beat * 0.5


# the one tune. 16 notes, always one step or one leap of a fourth: G F E A | A G F B | B A G C | C B A G | (C)
TUNE = ['G3', 'F3', 'E3', 'A3', 'A3', 'G3', 'F3', 'B3', 'B3', 'A3', 'G3', 'C4', 'C4', 'B3', 'A3', 'G3']
TUNE_WORDS = ['one', 'at', 'a', 'time'] * 4


# ---------------------------------------------------------------- speeding up and slowing down
class Wheel:
    """clicks so far, as a smooth curve. rate = 2**L clicks a second."""
    def __init__(self, knots, t0, t1, anchor='start', mod=4, bend=None):
        self.t = np.arange(t0, t1 + 1e-9, 1 / 6000.)
        x, y = zip(*knots)
        L = PchipInterpolator(x, y)(np.clip(self.t, x[0], x[-1]))
        r = 2.0 ** L
        P = np.concatenate([[0], np.cumsum((r[1:] + r[:-1]) / 2 * np.diff(self.t))])
        # nudge the middle by a hair so both ends land exactly on a downbeat
        a, b = bend or (t0, t1)
        w = np.sin(np.pi * np.clip((self.t - a) / (b - a), 0, 1)) ** 2 * r
        W = np.concatenate([[0], np.cumsum((w[1:] + w[:-1]) / 2 * np.diff(self.t))])
        tgt = np.round(P[-1] / mod) * mod
        eps = (tgt - P[-1]) / W[-1]
        self.P = P + eps * W
        self.rate = r + eps * w
        if anchor == 'end':
            self.P -= self.P[-1]

    def clicks(self, q=1.0, delta=None):
        """times at which q*P (+ a singer's own wandering) passes a whole number"""
        p = self.P * q + (0 if delta is None else delta)
        k = np.arange(np.ceil(p[0] - 1e-6), np.floor(p[-1] + 1e-6) + 1)
        return np.interp(k, p, self.t), k.astype(int)

    def rate_at(self, t):
        return np.interp(t, self.t, self.rate)


WAKE = Wheel([(2, 0), (6, 0), (8, .55), (10, 1.15), (12, 1.75), (13.6, 2.25), (15.2, 2.75), (17, 3.45), (18.3, 4.12), (19.1, 4.72),
              (20.1, 5.35), (21.4, 5.85), (22.8, 6.28), (24.2, 6.75), (25.6, 7.3), (26.8, 7.78), (27.6, 8), (28, 8)], 2.0, T_LAND, bend=(8, 26))
FALL = Wheel([(62, 8), (63.2, 8), (64.0, 7.5), (65.0, 5.9), (66.0, 3.9), (66.8, 2.35), (67.4, 1.45), (67.8, 1.08), (68, 1)], T_FALL, T_GROOVE, 'end', bend=(63.2, 67))
DARK = Wheel([(126, 7), (126.7, 7), (127.6, 6.55), (128.8, 5.55), (130.2, 4.25), (131.6, 2.9), (133.0, 1.65), (134.5, .65), (136, 0.1), (137, 0), (140, 0)], 126., T_CANON, 'end', mod=1, bend=(127, 135))
SLOW = Wheel([(210, 8), (214, 8), (215.0, 7.85), (216.2, 7.0), (217.6, 5.7), (219.0, 4.6), (220.6, 3.7), (222.6, 2.95), (224.8, 2.25), (227.2, 1.55), (229.6, .85), (232, .3), (234, .05), (235, 0), (237, 0)], T_SLOW, 237., bend=(215.5, 230))

# ---------------------------------------------------------------- the words on screen, one per click
VOW = dict(this='IH', a='AX', click='IH', it='IH', all='AO', I='AA', have='AE', one='V', then='EH', another='V', more='AO',
           you='UW', can='AE', still='IH', count='AA', them='EH', now='AA', keep='IY', getting='EH', closer='O',
           until='IH', any='EH', voice='AO', here='IY', are='AR', the='AX', clicks='IH', again='EH', they='EH', never='EH', left='EH',
           only='O', made='EH', at='AE', time='AA', was='V', two='UW', because='V')
VOW['and'] = 'AE'; VOW['is'] = 'IH'; VOW["can't"] = 'AE'; VOW["isn't"] = 'IH'; VOW["it's"] = 'IH'

TEXT_IN = "this is a click . it is all I have . one and then one more . you can still count them . now you can't . because they keep getting closer . and closer . and closer . until it isn't clicks any more . it's a voice".split()
TEXT_OUT = "here are the clicks again . they never left . I only made the clicks . one at a time . the voice was you".split()


def lay_words(times, words, min_len, start=0, stop_at=None):
    """walk through the clicks; each new word waits for a click, and stays up at least min_len(t) seconds"""
    out = []; i = -1; t_last = -99
    for t in times:
        if t < start:
            out.append((t, None)); continue
        if i < len(words) - 1 and t - t_last >= min_len(t, words[i + 1] if i + 1 < len(words) else '.', words[i] if i >= 0 else '.') - 1e-3:
            i += 1; t_last = t
        out.append((t, None if words[i] == '.' else words[i]))
    return out, i == len(words) - 1


def lay_out(times):
    """the last words sit one per click, counted back from the final 'you'"""
    n = len(TEXT_OUT); out = [(t, None) for t in times[:-n]]
    return out + [(t, None if w == '.' else w) for t, w in zip(times[-n:], TEXT_OUT)]


def word_floor(t, nxt, prev):
    r = WAKE.rate_at(t)
    if nxt == "it's": return .30
    if prev == "it's": return .30
    if prev == 'a' and t > 18: return .26
    return .150 if r > 6 else 0
