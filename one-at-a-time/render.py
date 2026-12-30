"""render.py: plays the score. Every sound is written to a stem, every click to a list the picture is drawn from."""
import numpy as np, time, pickle, os
from voice import *
from inst import *
from score import *

N = int(DUR * SR)
OUT = here('out/stems/')
os.makedirs(OUT, exist_ok=True)
stems = {}
LOG = []            # picture data: dict(kind, group, t, lev, hz, who)
COUNT = dict(voice=0, noise=0, struck=0, bass=0)
R = np.random.default_rng(77)
T00 = time.time()


def S(name):
    if name not in stems:
        stems[name] = np.zeros((2, N), np.float32)
    return stems[name]


def log(kind, group, t, lev, hz, who=0):
    LOG.append(dict(kind=kind, group=group, t=np.asarray(t, float), lev=np.broadcast_to(np.asarray(lev, np.float32), np.shape(t)).copy(),
                    hz=np.broadcast_to(np.asarray(hz, np.float32), np.shape(t)).copy(), who=who))


VOICE = dict(S=(1.17, 0., (5.7, 33)), A=(1.11, -1., (5.5, 28)), T=(1.01, -4., (5.4, 27)), B=(.93, -6., (5.1, 20)), U=(.88, -7., (4.8, 12)))
SEAT = dict(S=-.45, A=.42, T=.28, B=-.22, U=0.)


def choir(stem, part, notes, n=4, gain=0., pan=None, spread=.38, group=None, vis=2, late=.011, kind='voice', **kw):
    """n singers on the same notes; no two alike"""
    sc, low, vib = VOICE[part]
    vib = kw.pop('vib', vib); vdel = kw.pop('vib_delay', None); ladd = kw.pop('low_add', 0.)
    pan = SEAT[part] if pan is None else pan
    t0 = max(0, min(a for a, *_ in notes) - .35); t1 = max(b for _, b, *_ in notes) + .35
    g = db(gain) / np.sqrt(n)
    for i in range(n):
        x, pt, lev, hzs = singer(notes, t0, t1, R, scale=sc * (1 + .028 * np.clip(R.standard_normal(), -2, 2)),
                                 vib=(vib[0] + .32 * R.standard_normal(), max(0, vib[1] * (1 + .25 * R.standard_normal()))),
                                 vib_delay=(.28 if vdel is None else vdel) + .2 * R.random(), late=late * R.standard_normal() if n > 1 else 0.,
                                 low_db=low + ladd, **kw)
        p = np.clip(pan + (spread * (2 * (i + .5) / n - 1) if n > 1 else 0) + .05 * R.standard_normal(), -.95, .95)
        put(S(stem), x, t0, g, p)
        COUNT['voice'] += len(pt)
        if i < vis:
            log(kind, group or part, pt, lev * db(gain * .5), hzs, i)


def line(start, names, words, durs, dbs=0., gate=0.):
    """names of notes + words + lengths (s) -> note list"""
    out = []; t = start
    if np.isscalar(dbs): dbs = [dbs] * len(names)
    for nm, w, d, v in zip(names, words, durs, dbs):
        if nm is not None: out.append((t, t + d - gate, hz(nm), w, v))
        t += d
    return out


# =====================================================================================================
# 0:00  ONE. a click a second, then faster, until it is a chord
def trio(wheel, t0, t1, words, stem, who, level, join, leave, unison=5, rising=True, scale_lo=(1.0, 1.22, 1.42), scale_hi=(1.03, 1.11, 1.16), speak=None, vowel_tail=None):
    """three voices clicking 4 : 5 : 6 times per turn of the wheel"""
    n = int((t1 - t0) * CR) + 2; tt = t0 + np.arange(n) / CR
    T = cal_table()
    # throat shape follows the word on screen
    F = np.zeros((n, 5)); cur = 'IH' if rising else 'A'
    ev = [(t, VOW.get(w, 'IH')) for t, w in words if w]
    F[:] = PTAB[PIDX[cur]][:5]
    for t, vname in ev:
        F[tt >= t - .004] = PTAB[PIDX[vname]][:5]
    extra = None
    if speak is not None:                                    # the moment it says its first word
        a = speak[0][0] - .10; b = speak[-1][1] + .12
        ts, cs, _ = throat_track(speak, t0, t1, 2600., 1.0, 1.0, -2., 1.5, 0)
        m = (tt >= a) & (tt < b); extra = (m, cs[:n])
        F[m] = cs[:n][m][:, FM:FM + 5]
    if vowel_tail is not None:
        for (ta, pa_), (tb, pb_) in zip(vowel_tail[:-1], vowel_tail[1:]):
            m = (tt >= ta) & (tt < tb); u = ((tt[m] - ta) / (tb - ta))[:, None]; u = u * u * (3 - 2 * u)
            F[m] = PTAB[PIDX[pa_]][:5] * (1 - u) + PTAB[PIDX[pb_]][:5] * u
        F[tt >= vowel_tail[-1][0]] = PTAB[PIDX[vowel_tail[-1][1]]][:5]
    for v, q in enumerate((1.0, 1.25, 1.5)):
        rate = wheel.rate_at(tt) * q; Lr = np.log2(np.maximum(rate, .5))
        for j in range(unison):
            blend = np.clip((Lr - 5.6) / 1.9, 0, 1); blend = blend * blend * (3 - 2 * blend)
            sc = scale_lo[v] * (1 - blend) + scale_hi[v] * blend
            sc = sc * (1 + (.03 * R.standard_normal() if j else 0) * blend)
            if j == 0:
                d = None
            else:
                w = R.standard_normal(int((t1 - t0) * 3) + 6)
                dn = np.interp(wheel.t, t0 + np.arange(len(w)) / 3., w)
                Lw = np.log2(np.maximum(wheel.rate * q, .5))
                d = .30 * smooth(dn, 900) * np.clip((Lw - 4.6) / 2.4, 0, 1) + .11 * np.sin(2 * np.pi * (5.4 + .3 * j) * wheel.t + j) * np.clip((Lw - 7.2) / .8, 0, 1)
            ck, kk = wheel.clicks(q, d)
            on = np.ones(len(ck), bool)
            on &= ck >= join[v]; on &= ck <= leave[v]
            on &= (ck >= t0) & (ck <= t1 + 1e-6)
            ck = ck[on]
            c = np.zeros((n, NCTL)); c[:, F0] = rate
            c[:, FM:FM + 5] = F
            f_eff = np.maximum(rate / sc, 50.)
            cal = np.interp(np.log(f_eff), np.log(CAL_F), T[PIDX['A']])
            lv = level(tt, Lr)
            fade = 1.0 if j == 0 else np.clip((Lr - 5.2 - .35 * j) / 1.0, 0, 1)
            c[:, VO] = 10 ** ((lv - cal) / 20) * fade / np.sqrt(1 + (unison - 1) * blend)
            if speak is not None:                               # it stops after its first word, then opens its mouth
                e_ = speak[-1][1] + .10; c[:, VO] *= np.interp(tt, [e_ - .02, e_, e_ + .14, e_ + .5], [1, .12, .12, 1])
            c[:, HF] = 0; c[:, TI] = 2400
            c[:, LO] = 10 ** ((lv - 7 - 2 * v) / 20) * fade * np.clip((Lr - 4.0) / 1.5, 0, 1) / np.sqrt(1 + (unison - 1) * blend)
            c[:, BR] = .022 * 10 ** (lv / 20) * np.clip((Lr - 4.5) / 1.5, 0, 1) * fade
            if extra is not None and v == 0:
                m, cs = extra
                if j == 0:
                    c[m, VO] = 10 ** (lv[m] / 20) * cs[m, VO] * 10 ** ((np.interp(np.log(60.), np.log(CAL_F), T[PIDX['AO']]) - cal[m]) / 20) * 1.0
                    for q_ in (BR, FR, FC, FW, HF): c[m, q_] = cs[m, q_] * (10 ** (lv[m] / 20) if q_ in (BR, FR) else 1)
            jit = R.standard_normal(len(ck)) * (.0035 / np.maximum(np.interp(ck, tt, rate), 1)) * np.clip((np.interp(ck, tt, Lr) - 5) / 1.5, 0, 1)
            sh = 1 + .05 * R.standard_normal(len(ck))
            x = np.zeros(int((t1 - t0) * SR) + SR // 4)
            # the throat is per click here because its size changes with speed
            c_hiss = c.copy(); c_hiss[:, VO] = 0; c_hiss[:, LO] = 0; c_hiss[:, F0] = 120.
            if extra is not None and v == 0 and j == 0:             # hiss (s, v) does not wait for the clicks
                pk = np.arange(speak[0][0] - .12, speak[-1][1] + .25, 1 / 120.); EXTRA[0] += render_pulses(x, pk - t0, np.ones(len(pk)), c_hiss, 0.0, 1.0, 3, .0005)
                c[m, FR] = 0
            EXTRA[0] += render_trio(x, ck - t0 + jit, sh, c, sc if np.ndim(sc) else np.full(n, sc), int(R.integers(1 << 30)))
            pan = [0, -.34, .34][v] * np.clip((np.mean(Lr) + 3) / 6, 0, 1) + (.5 * (j / (unison - 1) - .5) if j else 0)
            put(S(stem + ('0' if v == 0 else '')), x, t0, 1.0, pan)
            COUNT['voice'] += len(ck)
            if j < 3:
                fk = np.ones(len(ck)) if j == 0 else np.interp(ck, tt, fade)
                k2 = fk > .05
                log('trio', 'trio' + '456'[v], ck[k2], (fk * np.interp(ck, tt, 10 ** (np.minimum(level(tt, Lr), 0) / 40)))[k2], np.interp(ck, tt, rate)[k2], (who, j))
        # while you can still count them, each click is a small wooden knock as well
        ck, kk = wheel.clicks(q); ck = ck[(ck >= join[v]) & (ck <= leave[v])]
        for t in ck:
            r = wheel.rate_at(t) * q; a = np.clip((26 - r) / 18, 0, 1)
            if a > 0:
                i = min(n - 1, max(0, int((t - t0) * CR) + 1)); s_ = scale_lo[v]
                k = tock(F[i, 0] * s_, F[i, 1] * s_, 1.0, 172 * [1, 1.25, 1.5][v], a)
                put(S(stem + ('0' if v == 0 else '')), k, t - .001, db(level(np.array([t]), np.array([np.log2(max(r, .5))]))[0]) * 1.15, [0, -.42, .42][v])


@njit(cache=True, fastmath=True)
def render_trio(out, pt, pa, ctl, sc, seed):
    extra = 0
    for k in range(pt.shape[0]):
        i = min(int(pt[k] * CR), ctl.shape[0] - 2)
        a = np.array([pt[k]]); b = np.array([pa[k]])
        f0 = ctl[i, 0]
        att = .0003 + .0006 * min(1.0, max(0.0, (f0 - 20) / 80))
        extra += render_pulses(out, a, b, ctl, 0.0, sc[i], seed + k, att)
    return extra


def section_one():
    ck, _ = WAKE.clicks()
    words, ok = lay_words(ck, TEXT_IN, word_floor)
    assert ok
    t_more = next(t for t, w in words if w == 'more'); t_now = next(t for t, w in words if w == 'now')
    t_its = next(t for t, w in words if w == "it's"); t_a = next(t for t, w in words if w == 'a' and t > 10); t_voice = next(t for t, w in words if w == 'voice')
    speak = [(t_its + .02, t_a, 60., 'its', 0), (t_a, t_voice - .08, 60., 'uh', 0), (t_voice + .04, t_voice + 1.25, 60., 'voice', 0)]
    words = [(t, (w if not (w == 'voice' and t > t_voice + 2.6) else None)) for t, w in words]

    def level(t, L):
        slow = np.interp(L, [0, 3, 4.3, 5.5, 6.5, 8.6], [-3.0, -4.5, -5.5, -3, -5, -1.0])
        return slow + np.interp(t, [2, 21, 24, 27.5, 28], [0, 0, 0, 3.0, 3.5])
    trio(WAKE, 1.9, T_LAND, words, 'trio', 'in', level, (0, t_more - 1e-4, t_now - 1e-4), (99, 99, 99), speak=speak,
         vowel_tail=[(t_voice + 1.55, 'UW'), (24.4, 'O'), (27.2, 'A')])
    pickle.dump(words, open(here('out/words_in.pkl'), 'wb'))
    print('words: it\'s %.2f a %.2f voice %.2f' % (t_its, t_a, t_voice))
    # air gathering under the rise
    n = int(8.0 * SR); t = np.arange(n) / SR
    c = np.stack([cloud(n, 20 * 900 ** (t / 8.0), 5 + s)[0] for s in (0, 1)]); COUNT['noise'] += int(np.abs(c).sum())
    c = bp(c, 500, 9000); fc = 500 * 18 ** (t / 8.0)
    c = np.stack([svf_lp(c[s], fc, .8, 1) for s in (0, 1)]); c *= (t / 8.0) ** 2.2
    put(S('fx'), c, T_LAND - 8.0, .16)


# =====================================================================================================
def boom(t, f=32., gain=1.0, length=3.2, stem='sub'):
    n = int(length * SR); x = np.arange(n) / SR
    fr = f + 70 * np.exp(-x / .045); ph = 2 * np.pi * np.cumsum(fr) / SR
    y = np.sin(ph) * np.exp(-x / (length * .26)) * (1 - np.exp(-x / .002)); y = np.tanh(1.5 * y)
    y *= np.minimum(1, (length - x) / .3)
    put(S(stem), y, t, gain)
    for s, p in ((1, -.7), (2, .7)):
        m = int(2.4 * SR); xx = np.arange(m) / SR; e = np.exp(-xx / .38)
        c, k = cloud(m, 22000 * e + 1, 90 + s); COUNT['noise'] += k; c = lp(hp(c * np.sqrt(e), 90), 2600); c /= np.abs(c).max()
        put(S('fx'), c, t, .30 * gain, p)
    log('ring', 'boom', [t], 2.0 * gain, f)


def ah(names_parts, t0, t1, level, swell=None, word='ah', stem='choir', vis=2, group=None, **kw):
    for part, nm, n, g in names_parts:
        choir(stem, part, [(t0, t1, hz(nm), word, level)], n=n, gain=g, vis=vis, group=group, **kw)


# =====================================================================================================
# 0:28  VOICE. no instruments, only throats and a room
def section_voice():
    boom(T_LAND, 32., 1.0, 4.5)
    # landing: the three notes become a choir
    full = [('U', 'C2', 2, -5), ('B', 'C3', 4, -2), ('B', 'G3', 3, -5), ('T', 'C4', 4, -2), ('T', 'E4', 3, -3), ('A', 'E4', 3, -4), ('A', 'G4', 4, -2), ('S', 'C5', 4, -5), ('S', 'E5', 2, -11), ('S', 'G5', 2, -15)]
    for part, nm, n, g in full:
        # one long breath: loud, then opening out and away
        notes = [(T_LAND, T_LAND + 2.2, hz(nm), 'ah', 3.0), (T_LAND + 2.2, T_LAND + 4.2, hz(nm), 'ah', -1.5), (T_LAND + 4.2, T_LAND + 7.5, hz(nm), 'oh', -8.0)]
        choir('choir', part, notes, n=n, gain=g, vis=2, scoop=0, late=.004, lock=3.0, drift_ct=5.)
    # one / one at / one at a: a singer joins each time, and the click answers with the count
    hum = [('B', 'C3', 3, -9), ('T', 'G3', 3, -11), ('T', 'C4', 2, -14)]
    for part, nm, n, g in hum:
        choir('choir', part, [(bar(18), bar(24) - .15, hz(nm), 'mm', 0)], n=n, gain=g, vis=1, tilt=1400., scoop=20)
    choir('solo', 'A', line(bar(18), ['G4'], ['one'], [2.3]), n=1, gain=0, pan=.0, vis=1, breath=1.6)
    choir('solo', 'A', line(bar(20), ['G4', 'F4'], ['one', 'att'], [1.0, 1.5]), n=2, gain=0.5, pan=-.02, spread=.22, vis=2, breath=1.5)
    choir('solo', 'A', line(bar(22), ['G4', 'F4', 'E4'], ['one', 'at', 'a'], [1.0, .5, 1.3]), n=4, gain=1, pan=0, spread=.4, vis=3, breath=1.3)
    for b, k in ((19, 1), (21, 2), (23, 3)):
        for i in range(k):
            t = bar(b, 2) + i * .5 / 1.0
            put(S('trio0'), tock(700, 1130, 1.0, 172), t, .85, 0); log('trio', 'trio4', [t], 1.0, 2.0, ('echo', 0)); COUNT['struck'] += 1
    for t, n_, g in ((bar(18), 1, -9), (bar(20), 2, -9), (bar(22), 4, -8), (bar(24), 9, -6), (bar(26), 9, -7), (bar(28), 9, -7), (bar(30), 9, -7)):
        choir('solo' if n_ < 5 else 'choir', 'A', [(t - .52, t - .13, 230., 'hh', 0)], n=n_, gain=g, vis=0, spread=.7, late=.03, swell=0)
    # the tune, whole
    P = [1.0, .5, .5, 1.86]
    W = [('one', 'at', 'a', 'time'), ('out', 'of', 'the', 'dark'), ('in', 'to', 'uh', 'line'), ('in', 'to', 'uh', 'song')]
    Sx = [['G4', 'F4', 'E4', 'A4'], ['A4', 'G4', 'F4', 'B4'], ['B4', 'A4', 'G4', 'C5'], ['C5', 'B4', 'A4', 'G4']]
    Ax = [['E4', 'D4', 'C4', 'F4'], ['F4', 'E4', 'C4', 'G4'], ['G4', 'F4', 'D4', 'A4'], ['A4', 'G4', 'E4', 'E4']]
    Tx = [['G3', 'G3', 'G3', 'C4'], ['C4', 'C4', 'A3', 'D4'], ['D4', 'D4', 'B3', 'E4'], ['E4', 'E4', 'C4', 'C4']]
    Bx = [['C3', 'C3', 'C3', 'F2'], ['F2', 'F2', 'F2', 'G2'], ['G2', 'G2', 'G2', 'A2'], ['A2', 'A2', 'A2', 'C3']]
    dyn = [[-3, -4, -4, 1], [0, -1, -1, 2.5], [1, 0, 0, 3.5], [1.5, 0, -1.5, 0]]
    high = ['C5', 'D5', 'E5', None]
    for i in range(4):
        t = bar(24 + 2 * i)
        d = list(P)
        if i == 3: d[3] = 1.5
        s_notes = line(t, Sx[i], W[i], d, dyn[i])
        if i == 1:   # "dark" leans on the note above before it gives in
            a, b, f, w, v = s_notes[3]; s_notes[3:] = [(a, a + .55, hz('C5'), 'dark', v), ]
            s_notes = s_notes[:3]
            choir('choir', 'S', s_notes + [(a, b, hz('B4'), 'dark', v)], n=5, gain=0, vis=2, cons=1.7)
        else:
            choir('choir', 'S', s_notes, n=5, gain=0, vis=2, cons=1.7)
        choir('choir', 'A', line(t, Ax[i], W[i], d, dyn[i]), n=5, gain=-2.5, vis=2, cons=1.7)
        choir('choir', 'T', line(t, Tx[i], W[i], d, dyn[i]), n=5, gain=-1.5, vis=2, cons=1.7)
        choir('choir', 'B', line(t, Bx[i], W[i], d, dyn[i]), n=5, gain=0, vis=2, cons=1.7)
        if high[i]:
            choir('choir', 'S', [(t + 2.0, t + 3.8, hz(high[i]), 'oo', dyn[i][3] - 1)], n=3, gain=-8.5, pan=.3, vis=1, group='S2', scoop=15)
        rn = ['F1', 'G1', 'A1', 'C2'][i]
        n = int(2.1 * SR); x = np.arange(n) / SR
        put(S('sub'), np.sin(2 * np.pi * hz(rn) * x) * np.sin(np.pi * np.clip(x / 2.05, 0, 1)) ** .7, t + 2.0, .16)
    # "song" stretches, falls, and comes apart into the beat
    def level(t, L):
        return np.interp(t, [62, 63.2, 64.5, 66, 67, 68], [-3.5, -1.5, 0.5, -.5, -3.5, -5]) + 0 * L
    trio(FALL, T_FALL, T_GROOVE - .01, [(62.0, 'closer'), (66.5, 'have')], 'trio', 'fall', level, (0, 0, 0), (67.99, 67.99, 67.99), rising=False,
         vowel_tail=[(62.0, 'AO'), (64.6, 'AO'), (65.8, 'A')])


# =====================================================================================================
CH = {  # chord -> bass root, three struck notes (4, 5, 6 a bar), pad, string ladder
    'C':  ('C2', ['C4', 'E4', 'G4'], [('B', 'C3'), ('T', 'G3'), ('T', 'C4'), ('A', 'E4'), ('S', 'G4')], ['C3', 'G3', 'C4', 'E4', 'G4', 'C5', 'E5']),
    'CE': ('E1', ['C4', 'E4', 'G4'], [('B', 'E3'), ('T', 'G3'), ('T', 'C4'), ('A', 'E4'), ('S', 'G4')], ['E3', 'G3', 'C4', 'E4', 'G4', 'C5', 'E5']),
    'F':  ('F1', ['C4', 'F4', 'A4'], [('B', 'F3'), ('T', 'A3'), ('T', 'C4'), ('A', 'F4'), ('S', 'A4')], ['F3', 'A3', 'C4', 'F4', 'A4', 'C5', 'F5']),
    'G':  ('G1', ['D4', 'G4', 'B4'], [('B', 'G3'), ('T', 'B3'), ('T', 'D4'), ('A', 'G4'), ('S', 'B4')], ['G3', 'B3', 'D4', 'G4', 'B4', 'D5', 'G5']),
    'Am': ('A1', ['C4', 'E4', 'A4'], [('B', 'A3'), ('T', 'C4'), ('T', 'E4'), ('A', 'A4'), ('S', 'C5')], ['A3', 'C4', 'E4', 'A4', 'C5', 'E5', 'A5']),
    'Ab': ('Ab1', ['C4', 'Eb4', 'Ab4'], [('B', 'Ab3'), ('T', 'C4'), ('T', 'Eb4'), ('A', 'Ab4'), ('S', 'C5')], ['Ab3', 'C4', 'Eb4', 'Ab4', 'C5', 'Eb5', 'Ab5']),
    'Bb': ('Bb1', ['D4', 'F4', 'Bb4'], [('B', 'Bb3'), ('T', 'D4'), ('T', 'F4'), ('A', 'Bb4'), ('S', 'D5')], ['Bb3', 'D4', 'F4', 'Bb4', 'D5', 'F5', 'Bb5']),
}
KICKS = []


def drums(b, kickon=True, clapon=False, hats=0, shak=0, poly=1.0, chord='C', kf=None, kv=1.0, kbeats=(0, 1, 2, 3)):
    root = hz(CH[chord][0])
    kf = kf or {'C': 48., 'CE': 48.}.get(chord, root)
    if kickon:
        for q in kbeats:
            t = bar(b, q); put(S('kick'), kick(kf), t, kv); KICKS.append((t, kv)); COUNT['struck'] += 1
            log('ring', 'kick', [t], kv, 2.0)
    if clapon:
        for q in (1, 3):
            x, m = clap(b * 4 + q); put(S('perc'), x, bar(b, q) - .004, .62); COUNT['noise'] += m; log('dust', 'clap', [bar(b, q)], 1.0, 1.0)
    if hats:
        for i in range(16):
            sw = .011 if i % 2 else 0
            if i % 4 == 2 and hats >= 1:
                x, m = hat(.075, b * 16 + i, 6200); put(S('perc'), x, bar(b) + i * .125, .34, .25); COUNT['noise'] += m; log('dust', 'hat', [bar(b) + i * .125], .8, 2.0)
            elif hats >= 2:
                x, m = hat(.020, b * 16 + i, 7600); put(S('perc'), x, bar(b) + i * .125 + sw, .11 * (1.5 if i % 4 == 0 else 1) * (.85 + .3 * R.random()), -.3); COUNT['noise'] += m
                log('dust', 'tick', [bar(b) + i * .125 + sw], .25, 3.0)
    if shak:
        for i in range(16):
            x, m = shaker(.085, b * 16 + i); put(S('perc'), x, bar(b) + i * .125 - .018 + (.012 if i % 2 else 0), .15 * shak * (1.0 if i % 4 == 2 else .55 if i % 2 == 0 else .38), -.45 if i % 2 else .45); COUNT['noise'] += m
    if poly:
        for r, (nm, k) in enumerate(zip(CH[chord][1], (4, 5, 6))):
            for i in range(k):
                t = bar(b) + 2.0 * i / k; f = hz(nm)
                v = poly * (1.0 if i == 0 else .8) * [.62, .9, .8][r]
                put(S('poly'), marimba(f, 1.0, .5, .5), t, v, [0, -.55, .55][r]); COUNT['struck'] += 1
                log('poly', 'poly' + '456'[r], [t], v, f)
                nring = int(.42 * f); log('voice', 'poly' + '456'[r], t + np.arange(nring) / f, v * .8 * np.exp(-np.arange(nring) / f / .13), f, 0)


def bass_bar(b, chord, nxt, style=1, v=1.0):
    r = hz(CH[chord][0])
    pat = [(0, 2.4, 1, 1.0), (3, 2.3, 1, .82), (6, 1.6, 1, .72), (8, 2.2, 1, .92), (11, 2.2, 1, .8), (14, 1.7, 2 if style > 1 else 1, .74)]
    return [(bar(b) + s * .125 + .004, l * .125, r * m, v * a) for s, l, m, a in pat]


def pad_bar(b, chord, gain=-6., word='oo', bars=1, level=0., n=2, stem='pad'):
    for part, nm in CH[chord][2]:
        choir(stem, part, [(bar(b) - .02, bar(b + bars) - .03, hz(nm), word, level)], n=n, gain=gain, vis=1, scoop=10, tilt=1500. if word == 'oo' else 2300., group='pad')


HOOK_R = [.375, .375, .25, .92]
VERSE = [('one', 'at', 'a', 'time'), ('out', 'of', 'the', 'dark'), ('in', 'to', 'uh', 'line'), ('in', 'to', 'uh', 'song')]


def hook(b_land, names, parts, words=('one', 'at', 'a', 'time'), lv=0., stem='lead', side=0., hold=None):
    """pickup across the back half of the bar before, landing on bar b_land"""
    d = list(HOOK_R)
    if hold: d[3] = hold
    t = bar(b_land) - 1.0
    for part, n, g, vis in parts:
        choir(stem, part, line(t, names, words, d, [lv, lv - 2, lv - 2, lv + 1.5]), n=n, gain=g, pan=np.clip(side + SEAT[part] * .5, -.8, .8), spread=.25, vis=vis, late=.006, vib_delay=.35, cons=1.8, swell=.5)


def arp_bar(b, chord, gain=1.0, oct_=1, pat=(0, 2, 4, 5, 3, 4, 6, 4, 1, 3, 5, 4, 6, 5, 3, 2), stem='strings', bright=.9):
    lad = CH[chord][3]
    for i, k in enumerate(pat):
        if k is None: continue
        f = hz(lad[k]) * oct_; t = bar(b) + i * .125 + (.009 if i % 2 else 0)
        v = gain * (1.0 if i % 4 == 0 else .72 if i % 2 == 0 else .6) * (.9 + .2 * R.random())
        put(S(stem), string(f, 1.0, 1.5, bright), t, v, -.6 + 1.2 * k / 6); COUNT['struck'] += 1
        nr = int(.28 * f); log('voice', 'arp', t + np.arange(nr) / f, v * .5 * np.exp(-np.arange(nr) / f / .09), f, 0)


def mouth(b, gain=1.0, busy=1):
    riff = [(0, 'A', 1.0), (3, 'O', .7), (6, 'IH', .85), (8, 'A', .55), (10, 'UW', .6), (11, 'EH', .8), (14, 'O', .9)] + ([(5, 'IH', .3), (13, 'IY', .35), (15, 'A', .4)] if busy > 1 else [])
    for i, vw, v in riff:
        F = PTAB[PIDX[vw]][:5]; t = bar(b) + i * .125 + (.009 if i % 2 else 0)
        put(S('mouth'), tock(F[0], F[1], 1.1, 150 + F[0] * .12), t, gain * v, -.55 if i % 4 == 3 else .5 if i % 4 == 2 else 0.)
        COUNT['struck'] += 1; log('dust', 'mouth', [t], .5 * v, F[1] / 1000.)


T_NAMES = {'F': ['G4', 'F4', 'E4', 'A4'], 'G': ['A4', 'G4', 'F4', 'B4'], 'Am': ['B4', 'A4', 'G4', 'C5'], 'C': ['C5', 'B4', 'A4', 'G4'],
           'Ab': ['B4', 'A4', 'G4', 'C5'], 'Bb': ['C5', 'Bb4', 'Ab4', 'D5'], 'C!': ['D5', 'C5', 'Bb4', 'E5']}
T_LOWER = {'F': ['E4', 'D4', 'C4', 'F4'], 'G': ['F4', 'E4', 'C4', 'G4'], 'Am': ['G4', 'F4', 'D4', 'A4'], 'C': ['A4', 'G4', 'E4', 'E4'],
           'Ab': ['G4', 'F4', 'D4', 'Ab4'], 'Bb': ['Ab4', 'G4', 'Eb4', 'Bb4'], 'C!': ['Bb4', 'Ab4', 'F4', 'C5']}
def down(ns, o=1): return [nm[:-1] + str(int(nm[-1]) - o) for nm in ns]


# 1:08  BODY. the same chord, seven octaves slower, is a beat
def section_body():
    prog = {}
    for b in range(34, 38): prog[b] = 'C'
    for i, b in enumerate(range(38, 58)): prog[b] = ['F', 'G', 'Am', 'C'][i % 4]
    notes = []
    for b in range(34, 58):
        ch = prog[b]; last = b == 57
        g2 = b >= 50
        drums(b, kickon=True, clapon=b >= 42 and not last, hats=(0 if b < 36 else 1 if b < 42 else 2) if not last else 0, shak=(.0 if b < 46 else 1.0) if not last else 0,
              poly=(1.0 if b < 42 else .75) if not last else .5, chord=ch, kbeats=(0,) if last else (0, 1) if b in (41, 49) else (0, 1, 2, 3), kv=np.interp(b, [34, 38], [.86, 1.0]))
        if b >= 36 and not last: mouth(b, 1.0, 2 if b >= 46 else 1)
        if b >= 38 and not last: notes += bass_bar(b, ch, prog.get(b + 1), style=2 if g2 else 1)
        if last: notes.append((bar(57), 1.6, hz('C2'), .9))
        if 38 <= b < 57: pad_bar(b, ch, gain=-7. if b < 50 else -5.5, word='oo' if b < 46 else 'oh')
        if b >= 50 and not last: arp_bar(b, ch, .8)
        if 46 <= b < 57:                             # answers in the gap after "time"
            for s, up in ((3, 0), (6, 0)):
                nm = CH[ch][3][5 if s == 3 else 4]
                choir('stab', 'S', [(bar(b) + s * .125, bar(b) + s * .125 + .15, hz(nm), 'ah', 0)], n=3, gain=-2, pan=-.6 if s == 3 else .6, spread=.2, vis=1, scoop=0, vib=(5.5, 0), group='stab')
    for b in (41, 49):                                  # the click stumbles, doubles, doubles again
        for i, t in enumerate(np.concatenate([np.arange(0, .5, 1 / 8), np.arange(.5, .75, 1 / 16), np.arange(.75, 1, 1 / 32)])):
            put(S('mouth'), tock(520 + 420 * t, 1000 + 1100 * t, 1.2, 170), bar(b, 2) + t, .5 + .9 * t, .5 * np.sin(i * 1.7)); COUNT['struck'] += 1
            log('dust', 'mouth', [bar(b, 2) + t], .7, 1.0 + t)
    # drone under the first bars, so the C stays in the floor
    n = int(8 * SR); x = np.arange(n) / SR
    put(S('sub'), np.sin(2 * np.pi * 64 * x) * np.interp(x, [0, 1.5, 7, 8], [0, 1, 1, 0]), 68., .10)
    put(S('bass'), bassline([(a - 76., d, f, v) for a, d, f, v in notes], 41., cut=(140, 820)), 76., 1.0)
    for a, d, f, v in notes:
        k = int(d * f); log('voice', 'bass', a + np.arange(k) / f, v, f, 0); COUNT['bass'] += k
    # hook
    for b in range(42, 58):
        ch = prog[b]; nm = T_NAMES[ch]; lo = T_LOWER[ch]
        side = -.35 if b % 2 == 0 else .35
        wd = VERSE[(b - 50) % 4] if b >= 50 else VERSE[0]
        if b < 50:
            hook(b, nm, [('A', 4, 0, 2)], side=side)
            hook(b, down(nm), [('T', 4, -1.5, 2)], side=side)
        else:
            hook(b, nm, [('S', 3, -1.5, 1), ('A', 3, -1.5, 1)], wd, side=side, lv=.5)
            hook(b, lo, [('A', 3, -4, 1)], wd, side=-side, lv=.5)
            hook(b, down(nm), [('T', 4, -2, 1)], wd, side=side * .5, lv=.5)
            hook(b, down(lo), [('B', 3, -5, 1)], wd, side=-side * .5)
    # wind-up into the hook and into the second half
    for t_, L in ((bar(42), 2.0), (bar(50), 2.0)):
        n = int(L * SR); x = np.arange(n) / SR
        c = np.stack([cloud(n, 200 * 120 ** (x / L), 31 + s)[0] for s in (0, 1)]); COUNT['noise'] += int(np.abs(c).sum()); c = bp(c, 900, 12000) * (x / L) ** 2; put(S('fx'), c, t_ - L, .11)
        c = np.stack([cloud(int(1.8 * SR), 20000 * np.exp(-np.arange(int(1.8 * SR)) / SR / .32) + 1, 41 + s)[0] for s in (0, 1)]); COUNT['noise'] += int(np.abs(c).sum()); c = hp(c, 3800) * np.exp(-np.arange(int(1.8 * SR)) / SR / .5); put(S('fx'), c / np.abs(c).max(), t_, .22)
        log('dust', 'crash', [t_], 2.0, 1.0)


# =====================================================================================================
# 1:56  ALONE. one voice, and then not even that
def section_alone():
    boom(bar(58), 32., .5, 3.5)
    sd = [(120.0, 121.0, hz('G3'), 'one', 0), (121.0, 121.5, hz('F3'), 'at', -1), (121.5, 122.0, hz('E3'), 'a', -1.5), (122.0, 123.75, hz('A3'), 'time', .5),
          (124.0, 125.0, hz('A3'), 'back', 0), (125.0, 125.5, hz('G3'), 'to', -1), (125.5, 125.95, hz('F3'), 'the', -1.5)]
    choir('solo', 'T', sd, n=1, gain=1.0, pan=0, vis=1, breath=2.2, group='solo', kind='solo', vib=(5.3, 24), low_add=1.0)
    for t in (120., 124.): choir('solo', 'T', [(t - .55, t - .12, 180., 'hh', 0)], n=1, gain=-7, pan=0, vis=0, swell=0)
    # "dark", sung on C, sinks until you can count it
    tt0 = 125.7
    # keep its clicks on the wheel exactly
    ck, _ = DARK.clicks(); ck = ck[ck < 139.9]
    ttc, ctl, _ = throat_track([(126.0, 139.95, 128., 'dark', 0)], tt0, 140.1, 2600., 1.01, 1.6, -3.)
    r = DARK.rate_at(np.clip(ttc, 126, 140)); ctl[:, F0] = r
    ctl[:, BR] *= np.clip((np.log2(r) - 4.2) / 1.5, 0, 1); ctl[:, LO] *= np.clip((np.log2(r) - 4.0) / 1.5, 0, 1)
    vb = .10 * np.sin(2 * np.pi * 5.2 * (ck - 126)) / np.maximum(DARK.rate_at(ck), 1) * np.clip((ck - 126.2) / .5, 0, 1) * np.clip((np.log2(DARK.rate_at(ck)) - 5) / 1.5, 0, 1)
    y = np.zeros(int((140.4 - tt0) * SR)); EXTRA[0] += render_pulses(y, ck + vb - tt0, 1 + .03 * R.standard_normal(len(ck)), ctl, 0.0, 1.01, 9, .0008)
    put(S('solo'), y, tt0, db(1.0)); COUNT['voice'] += len(ck)
    log('solo', 'solo', ck, 1.0, DARK.rate_at(ck), 0)
    for t in ck:
        a = np.clip((26 - DARK.rate_at(t)) / 18, 0, 1)
        if a > 0: put(S('solo'), tock(700, 1080, 1.0, 172, a), t - .001, .95)
    # rain: clicks nobody is counting
    r = np.random.default_rng(12); ts = []
    dens = lambda u: np.interp(u, [0, 3, 10, 15, 20, 24], [0, 1.5, 4, 9, 7, 3])
    t = 1.0
    while t < 24:
        t += r.exponential(1 / dens(t)); ts.append(t)
    for t in ts:
        f = 500 * 2 ** (r.random() * 2.2); k = tock(f, f * (1.5 + r.random()), .7, f * .4, 1.0)
        put(S('rain'), k, 118 + t, .05 + .13 * r.random() ** 2, r.uniform(-.95, .95)); COUNT['struck'] += 1
        log('dust', 'rain', [118 + t], .3 + .5 * r.random(), r.random())


# =====================================================================================================
# 2:20  CANON. one tune at nine speeds; every copy starts later and all of them arrive together
def section_canon():
    E = T_DROP
    ch = [['G3', 'C4', 'E4'], ['A3', 'C4', 'F4'], ['G3', 'C4', 'E4'], ['A3', 'C4', 'E4'], ['A3', 'C4', 'F4'], ['G3', 'C4', 'E4'], ['A3', 'd4', 'F4'], ['G3', 'D4', 'G4'],
          ['G3', 'E4', 'G4'], ['A3', 'E4', 'A4'], ['G3', 'E4', 'G4'], ['A3', 'F4', 'A4'], ['A3', 'F4', 'C5'], ['G3', 'D4', 'G4'], ['A3', 'E4', 'C5'], ['G3', 'D4', 'G4']]
    for i, c in enumerate(ch):
        lv = np.interp(i, [0, 6, 12, 15], [-9, -5, 0, 2.5])
        for nm, part in zip(c, ('T', 'T', 'A')):
            choir('choir', part, [(bar(70 + i) + .02, bar(71 + i) - .02, hz(nm), 'oo' if i < 8 else 'oh' if i < 13 else 'ah', lv)], n=3, gain=-7, vis=1, scoop=8, group='pad', tilt=1500. if i < 8 else 2300.)
    for k, (part, n, g) in enumerate([('B', 6, 2.0), ('T', 5, 0.5), ('A', 5, 0.), ('S', 4, -2.)]):
        d = 2.0 / 2 ** k; t0 = E - 16 * d; o = k - 1            # each copy is the same tune, twice as fast, an octave up
        nt = []
        for i, (nm, w) in enumerate(zip(TUNE, TUNE_WORDS)):
            f = hz(nm) * 2.0 ** o; t = t0 + i * d
            lv = np.interp(t, [140, 150, 160, 168, 172], [-6, -3.5, -1, 1, 3])
            nt.append((t, t + d * .985, f, w if d > .3 else ('ah' if i % 2 else 'oh'), lv))
        choir('choir', part, nt, n=n, gain=g, vis=3, group='copy%d' % k, port=min(.075, d * .22), vib_delay=.25, late=.011 if d > .3 else .004)
        if k == 0:
            put(S('bass'), bassline([(a - t0, b - a, f, .85 * db(v * .6)) for a, b, f, _, v in nt], 32.2, cut=(90, 300), env_t=.5, drive=1.1) * np.interp(np.arange(int(32.2 * SR)) / SR, [0, 14, 28, 31.5, 32], [.22, .4, .8, .5, 0]), t0, .75)
            for a, b, f, _, v in nt:
                m = int((b - a) * f); log('voice', 'bass', a + np.arange(m) / f, .7, f, 0); COUNT['bass'] += m
    for k in (4, 5, 6, 7, 8):
        d = 2.0 / 2 ** k; t0 = E - 16 * d; o = min(k - 1, 5)
        for i, nm in enumerate(TUNE):
            f = hz(nm) * 2.0 ** o; t = t0 + i * d
            x = glass(f, 1.0, .9) if k == 4 else string(f, 1.0, .5, 1.1)
            put(S('bells'), x, t, [.75, .7, .5, .4, .3][k - 4], (-.7 + 1.4 * i / 15) * (1 if k % 2 else -1)); COUNT['struck'] += 1
            nr = int(min(.3, .3) * min(f, 2048)); f_ = min(f, 2048.); log('voice', 'copy%d' % k, t + np.arange(nr) / f_, .8 * np.exp(-np.arange(nr) / f_ / .08), f_, 0)
    # the roll: every build-up you ever danced to is a slow note. this one is a C.
    t = 140.0; steps = [(140, 156, 2), (156, 164, 4), (164, 168, 8), (168, 170, 16), (170, 171, 32), (171, 171.5, 64), (171.5, 171.75, 128), (171.75, 172, 256)]
    rk = []
    for a, b, r in steps:
        for t in np.arange(a, b - 1e-9, 1 / r):
            u = (t - 140) / 32; g = .10 + .62 * u ** 1.3
            g *= np.interp(np.log2(r), [1, 3, 5, 6, 8], [1.0, .9, .55, .42, .26])
            k = tock(760 + 700 * u ** 3, 1400 + 1500 * u ** 3, 1.0, 172 if r < 40 else 256., 1.0)
            put(S('roll'), k, t, g, .25 * np.sin(t * 7)); rk.append(t); COUNT['struck'] += 1
            if r <= 16:
                m = int(.09 * SR); xx = np.arange(m) / SR; c, q = cloud(m, 18000 * np.exp(-xx / .02) + 1, int(t * 100)); COUNT['noise'] += q
                c = bp(c * np.exp(-xx / .03), 1100, 6500); put(S('roll'), c / np.abs(c).max(), t, g * .5 * min(1, max(0, (t - 150) / 10)), -.2)
            if r == 2:
                put(S('kick'), kick(48., .55, .30, .3), t, .22 + .35 * u * 2); KICKS.append((t, .3))
            log('ring' if r <= 8 else 'trio', 'roll' if r <= 8 else 'trio4', [t], .3 + .7 * u, 2.0 if r <= 8 else float(r), ('roll', 0))
    n = int(8 * SR); x = np.arange(n) / SR / 8.0
    c = np.stack([cloud(n, 60 * 400 ** x, 61 + s)[0] for s in (0, 1)]); COUNT['noise'] += int(np.abs(c).sum())
    c = bp(c, 600, 14000); c = np.stack([svf_lp(c[s], 700 * 20 ** x, .7, 1) for s in (0, 1)]) * x ** 2.4; put(S('fx'), c, E - 8.0, .20)


# =====================================================================================================
# 2:52  ALL AT ONCE
def section_all():
    prog = dict(zip(range(86, 103), ['C', 'F', 'G', 'Am', 'CE', 'F', 'G', 'Am', 'CE', 'F', 'G', 'Am', 'CE', 'F', 'G', 'Ab', 'Bb']))
    boom(T_DROP, 32., .9, 3.0)
    notes = []
    for b, ch in prog.items():
        drums(b, True, True, 2, 1.1, .8, ch); mouth(b, .9, 2)
        notes += bass_bar(b, ch, None, style=2)
        pad_bar(b, ch, gain=-3.5, word='ah', level=1.0, n=3)
        arp_bar(b, ch, .95, 1); arp_bar(b, ch, .34, 2, pat=(6, None, 4, None, 5, None, 3, None, 6, None, 4, None, 5, None, 2, None), stem='bells')
        if b < 101:
            for s in (3, 6):
                nm = CH[ch][3][6 if s == 3 else 5]
                choir('stab', 'S', [(bar(b) + s * .125, bar(b) + s * .125 + .15, hz(nm), 'ah', 0)], n=3, gain=-2.5, pan=-.65 if s == 3 else .65, spread=.2, vis=1, scoop=0, vib=(5.5, 0), group='stab')
    put(S('bass'), bassline([(a - 172., d, f, v) for a, d, f, v in notes], 35., cut=(150, 1050)), 172., 1.0)
    for a, d, f, v in notes:
        k = int(d * f); log('voice', 'bass', a + np.arange(k) / f, v, f, 0); COUNT['bass'] += k
    # the tune, landing a step higher every time it can
    for b in range(87, 104):
        ch = prog.get(b, 'C!'); key = 'C' if ch == 'CE' else ch
        nm = T_NAMES[key]; lo = T_LOWER[key]; side = -.3 if b % 2 else .3
        if b == 103:
            for part, ns, n_, g in (('S', nm, 3, -2), ('A', nm, 4, -1), ('A', lo, 3, -4), ('T', down(nm), 5, -1), ('B', down(lo), 3, -4)):
                choir('lead', part, line(bar(103) - 1.0, ns[:3], ('one', 'at', 'a'), [.375, .375, .22], [1., 0, 1.]), n=n_, gain=g, vis=1, late=.006, cons=1.8, swell=0)
            continue
        wd = VERSE[(b - 87) % 4] if b < 99 else VERSE[0]
        hook(b, nm, [('S', 3, -2, 1), ('A', 4, -1, 1)], wd, side=side, lv=1.)
        hook(b, lo, [('A', 3, -4, 1)], wd, side=-side, lv=1.)
        hook(b, down(nm), [('T', 5, -1, 1)], wd, side=side * .5, lv=1.)
        hook(b, down(lo), [('B', 3, -4, 1)], wd, side=-side * .5, lv=1.)
    # over it, the other half of the sentence
    long_ = []
    def L(b0, seq): return [(bar(b0 + i), bar(b0 + i + ln) - .06, hz(nm), w, 1.) for i, ln, nm, w in seq]
    long_ += L(87, [(0, 1, 'C5', 'ah'), (1, 1, 'D5', 'ah'), (2, 2, 'E5', 'ah')])
    long_ += L(91, [(0, 1, 'C5', 'all'), (1, 1, 'D5', 'att'), (2, 2, 'E5', 'once')])
    long_ += L(95, [(0, 1, 'C5', 'all'), (1, 1, 'D5', 'att'), (2, 2, 'E5', 'once')])
    choir('long', 'S', long_, n=5, gain=1.0, pan=-.1, spread=.6, vis=3, group='long')
    up = L(95, [(0, 1, 'A5', 'all'), (1, 1, 'B5', 'att'), (2, 1, 'C6', 'once'), (3, 1, 'G5', 'ah')])
    choir('long', 'S', up, n=4, gain=-6.0, pan=.1, spread=.7, vis=2, group='long2')
    fin = L(99, [(0, 1, 'C5', 'all'), (1, 1, 'D5', 'ah'), (2, 1, 'Eb5', 'att'), (3, 1, 'F5', 'ah')])
    choir('long', 'S', fin, n=6, gain=2.0, pan=0, spread=.7, vis=3, group='long')
    n = int(4 * SR); x = np.arange(n) / SR / 4
    c = np.stack([cloud(n, 100 * 250 ** x, 71 + s)[0] for s in (0, 1)]); COUNT['noise'] += int(np.abs(c).sum()); c = bp(c, 800, 14000) * x ** 2.2; put(S('fx'), c, T_LAST - 4, .16)
    for t_, g in ((T_DROP, .34), (bar(95), .24), (T_LAST, .40)):
        m = int(3.2 * SR); xx = np.arange(m) / SR
        c = np.stack([cloud(m, 22000 * np.exp(-xx / .5) + 1, int(t_) + s)[0] for s in (0, 1)]); COUNT['noise'] += int(np.abs(c).sum())
        c = hp(c, 3000) * np.exp(-xx / .85); put(S('fx'), c / np.abs(c).max(), t_, g); log('dust', 'crash', [t_], 3.0, 1.0)


# =====================================================================================================
# 3:26  "once". everyone, on one chord; then they leave one at a time
def section_last():
    boom(T_LAST, 32., 1.1, 5.0); put(S('kick'), kick(48.), T_LAST, 1.0); KICKS.append((T_LAST, 1.0))
    full = [('S', 'G5', 4, -1, 209.4, 'once'), ('S', 'E5', 3, -3, 209.4, 'once'), ('S', 'C6', 2, -9, 209.0, 'ah'), ('A', 'C5', 4, -2, 210.2, 'ah'), ('A', 'E5', 2, -5, 209.8, 'ah'),
            ('A', 'G4', 3, -2, 211.6, 'ah'), ('T', 'G4', 3, -2, 211.0, 'ah'), ('T', 'E4', 4, -2, 212.4, 'ah'), ('T', 'C4', 4, -2, 213.2, 'ah'), ('B', 'G3', 4, -2, 212.0, 'ah'), ('B', 'C3', 5, 0, 212.8, 'ah'), ('U', 'C2', 3, -1, 213.6, 'ah'), ('U', 'G2', 2, -4, 210.6, 'ah')]
    for part, nm, n, g, end, w in full:
        for i in range(n):
            e = end - .9 * R.random() * (1 if w == 'ah' else .0)
            nt = [(T_LAST, T_LAST + 2.0, hz(nm), w if w == 'ah' else 'ah', 3.5), (T_LAST + 2.0, e, hz(nm), 'ah', 0.)] if w == 'ah' else [(T_LAST, e, hz(nm), 'once', 3.5)]
            choir('choir', part, nt, n=1, gain=g - 10 * np.log10(n), pan=np.clip(SEAT[part] + .8 * (i + .5) / n - .4, -.9, .9), vis=1, scoop=0, lock=4.0, drift_ct=4., vib_delay=2.2)
    for i, k in enumerate((1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32)):
        put(S('bells'), glass(64. * k * 2 if k < 4 else 64. * k, 1.0, 4.5), T_LAST + .0, .32 / (1 + .06 * k), -.8 + 1.6 * (i % 5) / 4); COUNT['struck'] += 1


# 3:34  the wheel runs down
def section_clicks_again():
    ck, _ = SLOW.clicks(); words = lay_out(ck)
    pickle.dump(words, open(here('out/words_out.pkl'), 'wb'))

    def level(t, L):
        return np.interp(L, [0, 3, 4.3, 5.5, 6.5, 8.6], [-3.0, -4.5, -5.5, -3.5, -4, -2.5]) + np.interp(t, [210, 211, 213.2, 214, 218, 237], [-30, -14, -1.0, 1.0, 0, 0])
    t5 = ck[np.searchsorted(-SLOW.rate_at(ck), -5.0)]; t3 = ck[np.searchsorted(-SLOW.rate_at(ck), -3.4)]
    trio(SLOW, T_SLOW, 237.05, words, 'trio', 'out', level, (0, 0, 0), (999, t3 + .001, t5 + .001), rising=False)


# 4:00  the last click: every voice, every note, once
def section_end():
    x = tock(700, 1130, 1.0, 172); put(S('last'), x, T_END, 1.2)
    names = ['C2', 'G2', 'C3', 'G3', 'C4', 'E4', 'G4', 'C5', 'E5', 'G5', 'C6']
    for i, nm in enumerate(names):
        f = hz(nm)
        for part in 'STAB':
            sc = VOICE[part][0]
            k = tock(700 * sc, 1130 * sc, 1.0, 110 * sc, 1.0); put(S('last'), k, T_END + .0004 * i, .10, np.clip(SEAT[part] * 1.5, -.9, .9))
        put(S('last'), string(f, 1.0, 6.0, .8, .23) if f < 1000 else glass(f, .6, 5.0), T_END, .30 / (1 + .12 * i), -.7 + 1.4 * (i % 4) / 3)
    boom(T_END, 32., .85, 5.5, 'last'); COUNT['struck'] += 56
    log('trio', 'trio4', [T_END], 3.0, 1.0, ('end', 0))


if __name__ == '__main__':
    for fn in (section_one, section_voice, section_body, section_alone, section_canon, section_all, section_last, section_clicks_again, section_end):
        t = time.time(); fn(); print(f'{fn.__name__:22s} {time.time() - t:6.1f}s', flush=True)
    for k, v in stems.items():
        np.save(OUT + k + '.npy', v)
        i = np.abs(v).max(0); a = np.nonzero(i > 1e-3)[0]
        print(f'{k:8s} peak {20 * np.log10(i.max()):6.1f} dB  from {a[0] / SR:6.1f} to {a[-1] / SR:6.1f}s')
    COUNT['breath'] = EXTRA[0]
    pickle.dump(dict(log=LOG, kicks=KICKS, count=COUNT), open(here('out/log.pkl'), 'wb'))
    print(COUNT, 'total', sum(COUNT.values()), 'log entries', len(LOG), 'logged clicks', sum(len(l['t']) for l in LOG), f'{time.time() - T00:.0f}s')
