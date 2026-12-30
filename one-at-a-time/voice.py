"""
voice.py: a throat that is only ever hit by clicks.

One click in, the ringing of a vocal tract out. Repeat the click f0 times a second
and the ringing overlaps into a sung vowel. Everything that sings in the piece goes
through `render_pulses`, and every pulse time is kept, because the picture is drawn
from the same list.
"""
import os
import numpy as np
from numba import njit

SR = 48000
CR = 400                     # control rate for pitch, loudness, throat shape
NF = 8                       # resonances that actually ring
NP = 12                      # resonances used to work out how loud each one rings

# ---------------------------------------------------------------- phonemes
# F1..F5 Hz, voicing dB, high-end dB, breath, frication level, centre, width, body dB
PH = {
    #        F1    F2    F3    F4    F5   voi   hf  brth fric   fc    fw   low
    'V':  (635, 1160, 2480, 3300, 4200,   0,   0, .020,  0,    0,    0,  -7),   # wOn
    'AE': (690, 1650, 2450, 3400, 4300,   0,   0, .020,  0,    0,    0,  -8),   # At
    'AX': (590, 1340, 2480, 3350, 4250,  -2,  -1, .022,  0,    0,    0,  -7),   # A, thE
    'AA': (715, 1220, 2520, 3300, 4200,   0,   0, .020,  0,    0,    0,  -8),   # tIme, first half
    'AR': (655, 1060, 2450, 3250, 4100,   0,   0, .020,  0,    0,    0,  -8),   # dArk
    'IH': (420, 1950, 2580, 3450, 4300,  -2,   0, .020,  0,    0,    0,  -5),   # tIme, last part; In
    'IY': (300, 2200, 2950, 3500, 4300,  -3,   0, .020,  0,    0,    0,  -3),
    'EH': (560, 1780, 2500, 3450, 4300,   0,   0, .020,  0,    0,    0,  -7),
    'AO': (580,  890, 2480, 3300, 4100,   0,  -1, .020,  0,    0,    0,  -6),   # All, sOng
    'UW': (330,  800, 2300, 3250, 4100,  -2,  -4, .030,  0,    0,    0,  -2),
    'UX': (360, 1150, 2300, 3300, 4100,  -2,  -2, .025,  0,    0,    0,  -3),   # tO
    'UH': (450, 1020, 2300, 3300, 4100,  -1,  -3, .022,  0,    0,    0,  -4),
    'A':  (635, 1070, 2560, 3150, 3900,   0,   0, .022,  0,    0,    0,  -7),   # the open "ah"
    'O':  (470,  820, 2500, 3150, 3900,  -1,  -2, .022,  0,    0,    0,  -4),
    'W':  (300,  640, 2200, 3300, 4200,  -7,  -8, .010,  0,    0,    0,  -6),
    'N':  (270, 1250, 2350, 3300, 4300,  -9, -13, .004,  0,    0,    0,  -9),
    'NG': (270, 1050, 2350, 3300, 4300, -10, -14, .004,  0,    0,    0,  -9),
    'M':  (250, 1020, 2200, 3200, 4200, -10, -16, .003,  0,    0,    0,  -9),
    'L':  (380,  900, 2650, 3300, 4200,  -5,  -6, .010,  0,    0,    0,  -7),
    'R':  (400, 1230, 1720, 3200, 4200,  -4,  -4, .010,  0,    0,    0,  -8),
    'T0': (380, 1750, 2650, 3500, 4400, -80,   0, .000,  0,    0,    0, -80),   # t, mouth shut
    'T1': (420, 1780, 2650, 3600, 4500, -80,   0, .000, .55, 4600, 2600, -80),  # t, burst
    'H':  (560, 1500, 2550, 3500, 4400, -60,   0, .190,  0,    0,    0, -60),   # breath after t, k
    'K0': (320, 1700, 2300, 3500, 4400, -80,   0, .000,  0,    0,    0, -80),
    'K1': (400, 1500, 2300, 3500, 4400, -80,   0, .000, .50, 1750,  900, -80),
    'D0': (220, 1700, 2600, 3500, 4400, -20, -26, .000,  0,    0,    0, -14),
    'D1': (400, 1700, 2650, 3500, 4400, -14,  -6, .000, .28, 4200, 2600, -14),
    'B0': (200,  900, 2200, 3400, 4300, -20, -26, .000,  0,    0,    0, -14),
    'B1': (380, 1000, 2300, 3400, 4300, -12,  -6, .000, .18, 1200, 1500, -12),
    'S':  (330, 1700, 2600, 3500, 4500, -80,   0, .000, .20, 7000, 2600, -80),
    'Z':  (290, 1650, 2550, 3500, 4500, -13, -10, .010, .09, 6600, 2600, -12),
    'DH': (300, 1350, 2550, 3400, 4300, -11, -12, .015, .02, 6000, 3000, -10),
    'VV': (300, 1030, 2280, 3300, 4200, -12, -12, .016, .035, 4800, 3700, -11),
    '_':  (560, 1400, 2500, 3400, 4300, -90,   0, .000,  0,    0,    0, -90),
}
PNAMES = list(PH)
PTAB = np.array([PH[k] for k in PNAMES], float)
PIDX = {k: i for i, k in enumerate(PNAMES)}
VOWELS = ['V', 'AE', 'AX', 'AA', 'AR', 'IH', 'IY', 'EH', 'AO', 'UW', 'UX', 'UH', 'A', 'O']

# words: consonants before the beat | vowel (held) | what closes it;  (phoneme, seconds)
_T = [('T0', .042), ('T1', .010), ('H', .016)]
WORDS = {
    'one':  dict(on=[('W', .085)], nuc=[('V', 1.0)], off=[('N', .10)]),
    'at':   dict(on=[], nuc=[('AE', 1.0)], off=[]),
    'att':  dict(on=[], nuc=[('AE', 1.0)], off=[('T0', .055), ('T1', .012)]),
    'a':    dict(on=_T, nuc=[('AX', 1.0)], off=[]),
    'uh':   dict(on=[], nuc=[('AX', 1.0)], off=[]),
    'time': dict(on=[('T0', .050), ('T1', .014), ('H', .042)], nuc=[('AA', .78), ('IH', .22)], off=[('M', .13)]),
    'all':  dict(on=[], nuc=[('AO', .80), ('L', .20)], off=[]),
    'once': dict(on=[('W', .085)], nuc=[('V', 1.0)], off=[('N', .075), ('T0', .02), ('S', .16)]),
    'out':  dict(on=[], nuc=[('AA', .55), ('UH', .45)], off=[('T0', .035), ('T1', .008)]),
    'of':   dict(on=[], nuc=[('V', 1.0)], off=[('VV', .055)]),
    'the':  dict(on=[('DH', .045)], nuc=[('AX', 1.0)], off=[]),
    'dark': dict(on=[('D0', .055), ('D1', .008)], nuc=[('AR', .80), ('R', .20)], off=[('K0', .06), ('K1', .018), ('H', .03)]),
    'in':   dict(on=[], nuc=[('IH', 1.0)], off=[('N', .055)]),
    'to':   dict(on=[('T0', .045), ('T1', .012), ('H', .030)], nuc=[('UX', 1.0)], off=[]),
    'line': dict(on=[('L', .080)], nuc=[('AA', .76), ('IH', .24)], off=[('N', .13)]),
    'song': dict(on=[('S', .150)], nuc=[('AO', 1.0)], off=[('NG', .16)]),
    'back': dict(on=[('B0', .055), ('B1', .006)], nuc=[('AE', 1.0)], off=[('K0', .05), ('K1', .014)]),
    'hh':   dict(on=[], nuc=[('H', 1.0)], off=[]),
    'ah':   dict(on=[], nuc=[('A', 1.0)], off=[]),
    'oh':   dict(on=[], nuc=[('O', 1.0)], off=[]),
    'oo':   dict(on=[], nuc=[('UW', 1.0)], off=[]),
    'mm':   dict(on=[], nuc=[('M', 1.0)], off=[]),
    'now':  dict(on=[('N', .08)], nuc=[('AA', .6), ('UH', .4)], off=[]),
    'its':  dict(on=[], nuc=[('IH', 1.0)], off=[('T0', .03), ('S', .09)]),
    'voice': dict(on=[('VV', .11)], nuc=[('AO', .60), ('IH', .40)], off=[('S', .20)]),
}


# ---------------------------------------------------------------- the click through the throat
@njit(cache=True, fastmath=True)
def ring_levels(F, BW, f0, tilt_hz, hf_db, amp_out):
    """How loud each resonance rings when the throat is hit once: residues of an all-pole
    tract (the upper poles evenly spaced), times the slope of the click after the vocal folds."""
    allF = np.empty(NP); allB = np.empty(NP)
    for i in range(NP):
        if i < 5:
            allF[i] = F[i]; allB[i] = BW[i]
        else:
            allF[i] = F[4] + (i - 4) * 1020.0
            allB[i] = 220.0 + 60.0 * (i - 5)
    fg = max(f0 * 1.15, 90.0)
    for i in range(NF):
        pr = -np.pi * allB[i]; pi_ = 2 * np.pi * allF[i]
        re, im = (pr * pr + pi_ * pi_) / (2 * pi_), 0.0
        for k in range(NP):
            if k == i:
                continue
            kr = -np.pi * allB[k]; ki = 2 * np.pi * allF[k]
            m2 = kr * kr + ki * ki
            ar = pr - kr; ai = pi_ - ki
            br = pr - kr; bi = pi_ + ki
            dr = ar * br - ai * bi; di = ar * bi + ai * br
            d2 = dr * dr + di * di
            qr = m2 * dr / d2; qi = -m2 * di / d2
            re, im = re * qr - im * qi, re * qi + im * qr
        f = allF[i]
        src = (f / fg) / (1 + (f / fg) ** 2) / np.sqrt(1 + (f / tilt_hz) ** 2)
        a = 2 * np.sqrt(re * re + im * im) * src
        if i > 0:
            a *= 10 ** (hf_db / 20.0 * min(1.0, i / 2.0 + .5))
        amp_out[i, 0] = a
        amp_out[i, 1] = np.arctan2(im, re)


@njit(cache=True, fastmath=True)
def add_ring(out, t0, amp, f, bw, ph, ta):
    """one damped ring starting at t0 seconds (sub-sample exact), with a soft start of ta seconds"""
    al = np.pi * bw
    n = int(min(6.2 / al, 0.060) * SR)
    x0 = t0 * SR
    i0 = int(np.ceil(x0))
    fr = (i0 - x0) / SR
    if i0 < 0 or i0 + n >= out.shape[0]:
        return
    w = 2 * np.pi * f
    er = np.exp(-al * fr) * amp
    cr = er * np.sin(w * fr + ph); ci = er * np.cos(w * fr + ph)
    zr = np.exp(-al / SR) * np.cos(w / SR); zi = np.exp(-al / SR) * np.sin(w / SR)
    na = int(ta * SR)
    for j in range(n):
        s = cr
        if j < na:
            s *= 0.5 - 0.5 * np.cos(np.pi * (j + fr * SR) / na)
        out[i0 + j] += s
        c2 = cr * zr + ci * zi
        ci = ci * zr - cr * zi
        cr = c2


# control frame columns
F0, FM, VO, HF, LO, BR, FR, FC, FW, TI = 0, 1, 6, 7, 8, 9, 10, 11, 12, 13
NCTL = 14


@njit(cache=True, fastmath=True)
def render_pulses(out, pt, pa, ctl, ct0, scale, seed, attack):
    """returns how many extra random clicks (breath, s, t, k) it used"""
    np.random.seed(seed); extra = 0
    nfr = ctl.shape[0]
    lv = np.zeros((NF, 2)); BW = np.zeros(5); F = np.zeros(5)
    for k in range(pt.shape[0]):
        t = pt[k]
        x = (t - ct0) * CR
        i = int(x)
        if i < 0 or i >= nfr - 1:
            continue
        u = x - i
        c = ctl[i] * (1 - u) + ctl[i + 1] * u
        f0 = c[0]
        for q in range(5):
            F[q] = c[1 + q] * scale
        F[0] = max(F[0], f0 * 1.06)          # singers open up so the first resonance never sits below the note
        F[1] = max(F[1], F[0] * 1.25)
        BW[0] = 62 + 0.060 * F[0]; BW[1] = 66 + 0.030 * F[1]; BW[2] = 85 + .024 * F[2]
        BW[3] = 120 + .02 * F[3]; BW[4] = 150 + .02 * F[4]
        if c[6] > 1e-5:
            ring_levels(F, BW, f0, c[13], c[7], lv)
            g = c[6] * pa[k] / 900.0
            for q in range(NF):
                ff = F[q] if q < 5 else F[4] + 1020.0 * (q - 4)
                bb = BW[q] if q < 5 else 220.0 + 60.0 * (q - 5)
                if ff < 12000:
                    add_ring(out, t, g * lv[q, 0], ff, bb, lv[q, 1], attack)
        if c[8] > 1e-5:                       # the body of the note: the slow push of air under the click
            fg = max(f0 * 1.04, 95.0)
            add_ring(out, t, c[8] * pa[k] * 3.3, fg, max(f0 * .75, 80.0), -2.1, 0.0022)
        per = 1.0 / max(f0, 60.0)
        if c[9] > 1e-5:                       # breath: small random clicks through the same throat
            extra += 5
            for _ in range(5):
                tt = t + np.random.random() * per
                s = (np.random.random() * 2 - 1) * c[9] * pa[k] * 0.62 / np.sqrt(f0 / 200.0 + .05)
                for q in range(1, NF):
                    ff = F[q] if q < 5 else F[4] + 1020.0 * (q - 4)
                    bb = (BW[q] if q < 5 else 220.0) * 2.4
                    add_ring(out, tt, s * (1.0 if q == 1 else 1.25), ff, bb, np.random.random() * 6.28, 0.0002)
        if c[10] > 1e-4:                      # s, t, k: thousands of random clicks, up high
            extra += int(per * 9000) + 1
            for _ in range(int(per * 9000) + 1):
                tt = t + np.random.random() * per
                s = (np.random.random() * 2 - 1) * c[10] * pa[k] * 1.05
                add_ring(out, tt, s, c[11] * (0.86 + 0.28 * np.random.random()), c[12] * .55, np.random.random() * 6.28, 0.00008)
    return extra


EXTRA = [0]


# ---------------------------------------------------------------- from notes and words to control frames
def smooth(x, n):
    if n < 2:
        return x
    w = np.hanning(n + 2)[1:-1]; w /= w.sum()
    y = np.pad(x, ((n, n),) + ((0, 0),) * (x.ndim - 1), mode='edge')
    if y.ndim == 1:
        return np.convolve(y, w, 'same')[n:-n]
    return np.stack([np.convolve(y[:, i], w, 'same')[n:-n] for i in range(y.shape[1])], 1)


# where each consonant drags the resonances of its neighbours, and how long that takes on the vowel side
LOCUS = {
    'W': ((310, 700, 2200), .075), 'L': ((420, 950, 2620), .060), 'R': ((420, 1250, 1800), .085),
    'N': ((430, 1620, 2580), .045), 'M': ((420, 1050, 2250), .050), 'NG': ((430, 1150, 2350), .060),
    'T0': ((400, 1800, 2700), .042), 'T1': ((400, 1800, 2700), .042), 'H': ((520, 1700, 2650), .040),
    'K0': ((380, 1700, 2150), .050), 'K1': ((380, 1700, 2150), .050),
    'D0': ((330, 1700, 2700), .045), 'D1': ((330, 1700, 2700), .045),
    'B0': ((330, 1050, 2250), .040), 'B1': ((330, 1050, 2250), .040),
    'S': ((400, 1700, 2600), .042), 'Z': ((380, 1700, 2600), .042),
    'DH': ((360, 1450, 2550), .040), 'VV': ((360, 1100, 2300), .045),
}
STOPLIKE = {'N', 'M', 'NG', 'T0', 'T1', 'H', 'K0', 'K1', 'D0', 'D1', 'B0', 'B1', 'S', 'Z', 'DH', 'VV'}


def segments(notes):
    """(start, end, hz, word, dB) -> gapless list of (t0, t1, phoneme, hz, dB)"""
    segs = []
    for k, (a, b, hz, word, db) in enumerate(notes):
        w = WORDS[word]
        off = sum(d for _, d in w['off'])
        on = sum(d for _, d in w['on'])
        lim = b
        if k + 1 < len(notes):
            nx = notes[k + 1]
            lim = min(b, nx[0] - sum(d for _, d in WORDS[nx[3]]['on']))
        dur = max(lim - a, .03)
        sc = min(1.0, .45 * dur / off) if off > 0 else 1.0
        ve = lim - off * sc
        x = a - on
        for ph, d in w['on']:
            segs.append((x, x + d, ph, hz, db)); x += d
        nuc = w['nuc']
        if len(nuc) == 2:
            L = ve - a
            tail = min(.26, nuc[1][1] * 1.35 * L) if L > .45 else nuc[1][1] * L
            segs.append((a, ve - tail, nuc[0][0], hz, db)); segs.append((ve - tail, ve, nuc[1][0], hz, db))
        else:
            segs.append((a, ve, nuc[0][0], hz, db))
        x = ve
        for ph, d in w['off']:
            segs.append((x, x + d * sc, ph, hz, db)); x += d * sc
    segs.sort(key=lambda q: q[0])
    out = []
    for sg in segs:
        if out and sg[0] < out[-1][1]:
            p = out[-1]; out[-1] = (p[0], sg[0], p[2], p[3], p[4])
        if out and sg[0] > out[-1][1] + 1e-4:
            out.append((out[-1][1], sg[0], '_', out[-1][3], -60))
        out.append(sg)
    return [q for q in out if q[1] > q[0] + 1e-5]


# loudness of each vowel at each pitch, measured once, so the choir can be balanced on purpose
CAL_F = np.geomspace(50, 1400, 56)
_CAL = None


def cal_table():
    global _CAL
    if _CAL is not None:
        return _CAL
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'cal.npy')
    if os.path.exists(p):
        _CAL = np.load(p)
        if _CAL.shape == (len(PNAMES), len(CAL_F)):
            return _CAL
    T = np.zeros((len(PNAMES), len(CAL_F)))
    for i, nm in enumerate(PNAMES):
        src = nm if nm in VOWELS else 'AX'
        for j, f in enumerate(CAL_F):
            r = []
            for d in (-.4, 0, .4):
                ff = f * 2 ** (d / 12)
                n = int(.8 * SR); o = np.zeros(n + 4000)
                pt = np.arange(.01, .8, 1 / ff); c = np.zeros((int(.9 * CR), NCTL))
                c[:, 0] = ff; c[:, 1:6] = PTAB[PIDX[src]][:5]; c[:, 6] = 1; c[:, 13] = 2600; c[:, 7] = PTAB[PIDX[src]][6]
                render_pulses(o, pt, np.ones(len(pt)), c, 0.0, 1.0, 1, .0009)
                r.append((o[int(.2 * SR):int(.7 * SR)] ** 2).mean())
            T[i, j] = 10 * np.log10(np.mean(r))
    T = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 1, mode='edge'), [.25, .5, .25], 'valid'), 1, T)
    os.makedirs(os.path.dirname(p), exist_ok=True); np.save(p, T); _CAL = T
    return T


def throat_track(notes, t0, t1, tilt=2600.0, scale=1.0, breath=1.0, low_db=0.0, cons=1.0, swell=1.0):
    """Control frames for one singer: resonances bend toward each consonant and away again."""
    T = cal_table()
    n = int((t1 - t0) * CR) + 2
    tt = t0 + np.arange(n) / CR
    segs = segments(notes)
    segs = [(t0 - 1, segs[0][0], '_', segs[0][3], -60)] + segs + [(segs[-1][1], t1 + 1, '_', segs[-1][3], -60)]
    P = np.zeros((n, 12)); f = np.zeros(n); loud = np.zeros(n); cal = np.zeros(n)
    lastcal = None
    for i, (a, b, ph, hz, db) in enumerate(segs):
        m = (tt >= a) & (tt < b)
        if ph in VOWELS or lastcal is None:
            src = ph if ph in VOWELS else next((s[2] for s in segs[i:] if s[2] in VOWELS), 'AX')
            lastcal = np.interp(np.log(hz / scale), np.log(CAL_F), T[PIDX[src]])
        elif ph in LOCUS:                                        # onset consonants borrow the level of the vowel they lead to
            nx = next((s for s in segs[i:i + 4] if s[2] in VOWELS), None)
            if nx is not None:
                lastcal = np.interp(np.log(nx[3] / scale), np.log(CAL_F), T[PIDX[nx[2]]])
        if not m.any():
            continue
        cal[m] = lastcal
        P[m] = PTAB[PIDX[ph]]
        f[m] = hz; loud[m] = db
        x = tt[m]; L = b - a
        F = np.repeat(PTAB[PIDX[ph]][None, :5], m.sum(), 0)
        for side in (0, 1):
            j = i - 1 if side == 0 else i + 1
            if j < 0 or j >= len(segs):
                continue
            q = segs[j][2]
            if ph == '_' or q == '_':
                if ph == '_' and q != '_' and (side == 1 or i == len(segs) - 1):
                    F[:] = PTAB[PIDX[q]][:5]
                continue
            d = (x - a) if side == 0 else (b - x)
            tq = PTAB[PIDX[q]][:5].copy(); tp = PTAB[PIDX[ph]][:5].copy()
            if q in STOPLIKE and ph not in STOPLIKE:
                loc, D = LOCUS[q]
                B = tp.copy(); B[:3] = loc; B[3] = (tp[3] + tq[3]) / 2
                D = min(D, L * .45)
            elif ph in STOPLIKE and q in STOPLIKE:
                B = (tp + tq) / 2; D = .012
            elif ph in STOPLIKE:
                B = tp * .7 + np.r_[LOCUS[ph][0], tp[3:]] * .3; D = .008
            else:
                D = LOCUS[q][1] if q in LOCUS else (LOCUS[ph][1] if ph in LOCUS else .085)
                D = min(D, L * .5)
                B = (tp + tq) / 2
            u = np.clip(d / max(D, 1e-3), 0, 1); u = u * u * (3 - 2 * u)
            F += (B - tp)[None, :] * (1 - u)[:, None]
        P[m, :5] = F
    lastf = next(v for v in f if v > 0)
    fc, fw = 6000., 2600.
    for i in range(n):
        if f[i] <= 0: f[i] = lastf
        else: lastf = f[i]
        if P[i, 9] == 0: P[i, 9], P[i, 10] = fc, fw
        else: fc, fw = P[i, 9], P[i, 10]
    if swell:
        for a, b, hz, w, db in notes:
            L = b - a
            if L > .7:
                m = (tt >= a) & (tt < b); u = (tt[m] - a) / L
                loud[m] += swell * min(1.0, (L - .7) / 1.0 + .35) * (np.interp(u, [0, .12, .5, .8, 1], [-2.2, -.8, 1.3, 0, -3.2]))
    lo = smooth(np.maximum(loud, -60), int(.030 * CR))
    g = 10 ** (np.minimum(lo, 9) / 20)
    ctl = np.zeros((n, NCTL))
    ctl[:, FM:FM + 5] = smooth(P[:, 0:5], 5)
    ctl[:, VO] = 10 ** ((smooth(np.maximum(P[:, 5], -70), 5) - smooth(cal, 8)) / 20) * g
    ctl[:, VO][smooth(P[:, 5], 3) < -58] = 0
    ctl[:, HF] = smooth(P[:, 6], 5)
    ctl[:, LO] = 10 ** ((smooth(np.maximum(P[:, 11], -70), 6) + low_db) / 20) * g
    ctl[:, LO][smooth(P[:, 11], 3) < -58] = 0
    asp = P[:, 7] > .1
    ctl[:, BR] = smooth(np.where(asp, P[:, 7] * cons, P[:, 7] * breath), 5) * g
    ctl[:, FR] = smooth(P[:, 8], 3) * g * cons
    ctl[:, FC] = P[:, 9]; ctl[:, FW] = P[:, 10]
    ctl[:, TI] = tilt * 10 ** (np.clip(lo, -14, 6) / 40)          # louder is brighter
    return tt, ctl, f


@njit(cache=True)
def sing_pulses(tt, f_tgt, f_nom, vib_hz, vib_ct, drift, lock, jitter, shimmer, seed, origin):
    """Walk along the pitch curve and drop a click every time a whole cycle has passed.
    `lock` gently pulls the singer onto the shared lattice, which is what being in tune is."""
    np.random.seed(seed)
    n = tt.shape[0]
    out_t = np.empty(int((tt[-1] - tt[0]) * f_tgt.max() * 1.2) + 16)
    out_a = np.empty_like(out_t)
    m = 0
    ph = (tt[0] - origin) * f_nom[0]
    ph -= np.floor(ph)
    vp = np.random.random() * 6.28
    sub = 8
    dt = (tt[1] - tt[0]) / sub
    for i in range(n - 1):
        for s in range(sub):
            u = s / sub
            ft = f_tgt[i] * (1 - u) + f_tgt[i + 1] * u
            t = tt[i] + s * dt
            vp += 2 * np.pi * vib_hz * (1 + .04 * np.sin(0.7 * t + vp * .01)) * dt
            f = ft * 2 ** ((vib_ct[i] * np.sin(vp) + drift[i]) / 1200)
            if lock > 0:
                e = ph - (t - origin) * f_nom[i]
                e -= np.floor(e + .5)
                f -= lock * e
            p2 = ph + f * dt
            if np.floor(p2) > np.floor(ph) and m < out_t.shape[0]:
                fr = (np.floor(p2) - ph) / (p2 - ph)
                out_t[m] = t + fr * dt + np.random.randn() * jitter / f
                out_a[m] = 1 + np.random.randn() * shimmer
                m += 1
            ph = p2
    return out_t[:m], out_a[:m]


def glide(f, t_port=.075):
    return np.exp(smooth(np.log(f), max(2, int(t_port * CR))))


def singer(notes, t0, t1, rng, scale=1.0, vib=(5.4, 22), vib_delay=.30, drift_ct=7., lock=1.7, cons=1.0, swell=1.0,
           tilt=2600., attack=.0009, breath=1.0, low_db=0.0, scoop=50., jitter=.004, shimmer=.035,
           origin=0.0, late=0.0, port=.075, f_curve=None):
    """One person. Returns mono audio (starting at t0), click times, click loudness."""
    notes = [(a + late, b + late, hz, w, db) for a, b, hz, w, db in notes]
    tt, ctl, f = throat_track(notes, t0, t1, tilt, scale, breath, low_db, cons, swell)
    n = len(tt)
    ft = glide(f, port)
    if f_curve is not None:                       # a pitch curve imposed from outside (the falls and rises)
        ft = f_curve(tt); f = ft; lock = 0
    vc = np.zeros(n); sc = np.zeros(n); prev_end = -9
    for (a, b, hz, w, db) in notes:
        m = (tt >= a) & (tt < b); x = tt[m] - a
        vc[m] = np.clip((x - vib_delay) / .45, 0, 1) * vib[1] * (0.85 + .3 * rng.random())
        if a - prev_end > .12:
            sc[m] += -scoop * (0.6 + .8 * rng.random()) * np.exp(-x / .055)
        prev_end = b
    vc = smooth(vc, 40)
    wn = rng.standard_normal(n // 80 + 6)
    dr = smooth(np.interp(np.arange(n) / 80., np.arange(len(wn)), wn) * drift_ct, 60) * 1.3 + sc
    # the mouth is never perfectly still
    for q in range(3):
        wn = rng.standard_normal(n // 60 + 6)
        ctl[:, FM + q] *= 1 + .012 * smooth(np.interp(np.arange(n) / 60., np.arange(len(wn)), wn), 40)
    pt, pa = sing_pulses(tt, ft, f, vib[0], vc, dr, lock, jitter, shimmer, int(rng.integers(1 << 30)), origin)
    ctl[:, 0] = ft
    out = np.zeros(int((t1 - t0) * SR) + SR // 4)
    EXTRA[0] += render_pulses(out, pt - t0, pa, ctl, 0.0, scale, int(rng.integers(1 << 30)), attack)
    lev = np.interp(pt, tt, np.maximum(ctl[:, LO] * 2.0, 0))
    keep = lev > .02
    return out, pt[keep], np.minimum(lev[keep], 1.5), np.interp(pt[keep], tt, ft)
