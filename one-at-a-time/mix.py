"""mix.py: balance by measurement. I can't hear it, so every level is set from K-weighted loudness."""
import numpy as np, pickle, time
import scipy.signal as ss, soundfile as sf, pyloudnorm as pyln
from inst import *
from score import *
N = int(DUR * SR); t0_ = time.time()
P = here('out/stems/')
meta = pickle.load(open(here('out/log.pkl'), 'rb')); KICKS = meta['kicks']
def load(n): return np.load(P + n + '.npy').astype(np.float32)

_kb = pyln.Meter(SR)._filters
def kwt(x):
    y = x
    for f in _kb.values(): y = ss.lfilter(f.b, f.a, y, axis=-1)
    return y
def loud(x, a, b):
    y = kwt(x[:, int(a * SR):int(b * SR)]); return -0.691 + 10 * np.log10((y ** 2).mean(1).sum() + 1e-20)

tt = np.arange(N) / SR
def auto(pts):
    x, y = zip(*pts); return 10 ** (np.interp(tt, x, y) / 20).astype(np.float32)

def duck(depth_db, rel=.26, hold=.03):
    g = np.zeros(N, np.float32); L = int((rel + hold + .05) * SR); x = np.arange(L) / SR
    sh = np.where(x < hold, 1, .5 + .5 * np.cos(np.pi * np.clip((x - hold) / rel, 0, 1))).astype(np.float32)
    pre = int(.004 * SR); sh = np.concatenate([np.linspace(0, 1, pre, dtype=np.float32), sh])
    for t, v in KICKS:
        i = int(t * SR) - pre
        if i < 0 or i >= N: continue
        n = min(len(sh), N - i); g[i:i + n] = np.maximum(g[i:i + n], sh[:n] * min(1, v))
    return 10 ** (-depth_db * g / 20)

# target loudness (LUFS) of each stem inside a window where it is doing its job
TARGET = {
    'trio0':  ((26.0, 27.9), -20.5), 'trio': ((26.0, 27.9), -18.5), 'choir': ((50, 62), -17.5), 'solo': ((36, 46), -22.0), 'mouth': ((86, 100), -27.0), 'sub': ((28, 31), -19.0), 'fx': ((24, 28), -26.0),
    'kick':   ((86, 114), -15.0), 'bass': ((86, 114), -17.5), 'lead': ((86, 114), -17.0), 'pad': ((84, 114), -25.0), 'poly': ((86, 100), -25.5),
    'perc':   ((86, 100), -21.5), 'strings': ((100, 114), -25.5), 'stab': ((92, 114), -28.0), 'long': ((182, 204), -18.0),
    'bells':  ((170, 172), -24.0), 'roll': ((164, 172), -23.0), 'rain': ((126, 140), -38.0), 'last': ((240, 243), -31.5),
}
EQ = {
    'choir': lambda x: shelf(peak(peak(peak(hp(x, 70), 480, 2.0, .8), 1120, -4.5, 1.0), 3200, 1.5, .8), 6500, 6.0), 'lead': lambda x: shelf(peak(peak(peak(hp(x, 110), 280, -2.0, .8), 1120, -4.0, 1.0), 3000, 3.0, .8), 7000, 5.0),
    'pad': lambda x: shelf(peak(peak(hp(x, 170), 330, -2.5, .7), 1100, -3.5, 1.0), 6000, 3), 'long': lambda x: shelf(peak(peak(hp(x, 220), 1150, -3.0, 1.0), 3000, 2.0, 1.0), 7000, 4.0), 'solo': lambda x: shelf(peak(hp(x, 80), 300, -1, .8), 8000, 5.0),
    'stab': lambda x: hp(x, 250), 'kick': lambda x: peak(x, 260, -3, .9), 'bass': lambda x: peak(hp(x, 28), 230, -2, .8), 'strings': lambda x: hp(x, 220), 'poly': lambda x: hp(x, 160),
    'trio': lambda x: hp(x, 55), 'trio0': lambda x: hp(x, 55), 'mouth': lambda x: hp(x, 180), 'roll': lambda x: hp(x, 90), 'fx': lambda x: hp(x, 60),
}
#            dry   hall  plate  tuned strings
SEND = {
    'trio0': (0, -9, -30, -8), 'trio': (0, -9, -30, -8), 'mouth': (0, -16, -10, -40), 'choir': (0, -7.0, -14, -40), 'solo': (0, -8.0, -14, -40), 'sub': (0, -24, -60, -60), 'fx': (0, -10, -20, -60),
    'kick': (0, -34, -26, -60), 'bass': (0, -60, -34, -60), 'lead': (0, -14, -8.5, -60), 'pad': (0, -13, -9, -60), 'poly': (0, -15, -9, -40),
    'perc': (0, -24, -14, -60), 'strings': (0, -14, -9, -60), 'stab': (0, -11, -6, -60), 'long': (0, -9, -8, -60),
    'bells': (0, -8, -9, -40), 'roll': (0, -14, -12, -26), 'rain': (0, -3, -8, -12), 'last': (0, -3, -60, -60),
}
DUCK = {'pad': 10, 'bass': 8, 'lead': 2.2, 'strings': 4, 'stab': 3, 'long': 2.5, 'poly': 1.5, 'choir': 0, 'sub': 0}
AUTO = {
    'choir': [(0, 0), (139.9, 0), (140, -4), (160, -4), (171.9, -2.5), (172, 0), (205.9, 0), (206, -.5), (DUR, -.5)],
    'solo': [(0, 0), (115, 0), (116, -2.0), (DUR, -2.0)],
    'pad': [(0, 0), (171, 0), (172, 1.5), (DUR, 1.5)],
    'lead': [(0, 0), (171, 0), (172, .5), (DUR, .5)],
    'trio': [(0, -2.0), (17.6, -2.0), (18.3, -15.0), (20.4, -15.0), (22, -3), (25, 0), (DUR, 0)],
    'trio0': [(0, 0), (17.8, 0), (18.4, 5.0), (20.4, 5.0), (22, 1.5), (25, 0), (DUR, 0)],
    'last': [(0, 0), (DUR, 0)],
    'poly': [(0, 2.5), (83, 2.5), (84, 0), (DUR, 0)],
    'sub': [(0, 0), (205.9, 0), (206, -2.5), (DUR, -2.5)],
}

# the room of strings: every one a whole-number multiple of 64 Hz, so whatever hits it comes back as one C chord. `form` gives it a mouth, roughly "ah"
STRINGS = 64 * np.array([1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 16, 20, 24, 30, 32, 40, 48.])
def form(f): return 1 / (1 + ((f - 720) / 380) ** 2) + .55 / (1 + ((f - 1180) / 300) ** 2) + .20 / (1 + ((f - 2700) / 500) ** 2) + .16


def main(save=True):
    bus = np.zeros((2, N), np.float32); hall = np.zeros_like(bus); plate = np.zeros_like(bus); tuned = np.zeros_like(bus)
    rep = {}
    for n, ((a, b), tgt) in TARGET.items():
        x = load(n)
        if n in EQ: x = EQ[n](x).astype(np.float32)
        g = tgt - loud(x, a, b); rep[n] = g
        x = x * 10 ** (g / 20)
        if n in AUTO: x = x * auto(AUTO[n])
        if DUCK.get(n): x = x * duck(DUCK[n])
        d, h, p, s = SEND[n]
        bus += x * 10 ** (d / 20)
        if n == 'trio0': hx = x * auto([(0, 0), (18.0, 0), (18.4, -9), (20.3, -9), (21.0, 0), (DUR, 0)])
        elif n == 'choir': hx = x * auto([(0, 1), (35, 1), (46, -2.5), (61, -2.5), (63, 0), (139, 0), (140, -2), (168, -1), (172, 0), (205, 0), (206, 1.5), (DUR, 1.5)])
        else: hx = x
        if h > -50: hall += hx * 10 ** (h / 20)
        if p > -50: plate += x * 10 ** (p / 20)
        if s > -50: tuned += x * 10 ** (s / 20)
    print('gains', {k: round(v, 1) for k, v in rep.items()})
    f = STRINGS
    sir = string_ir(f, form(f) / np.sqrt(f / 200), 12.5 / (1 + (f / 1500) ** 1.1), length=14.0)
    H = conv(hp(hall, 120), hall_ir(5.4, .038)); Pl = conv(hp(plate, 180), hall_ir(1.9, .012, 21, 2.6, 1.35, .012)); Tn = conv(hp(tuned, 150), sir)
    # the last click gets the whole room of strings to itself, and it rings longer than anything before it
    big = string_ir(f, form(f) / np.sqrt(f / 200), 24.0 / (1 + (f / 1300) ** 1.0), length=15.5, seed=19, onset=.020)
    x = load('last') * 10 ** (rep['last'] / 20); x[:, :int(239.9 * SR)] = 0; Tn += conv(hp(x, 120), big) * 10 ** (4.5 / 20)
    # wet levels are fixed by measurement too: rooms are normalised to unit energy, so this is just dB
    dk = duck(4.0, .30)
    wet = H * .72 * dk + Pl * .62 * dk + Tn * .30
    wet = shelf(peak(wet, 300, -2.0, .7), 5000, 1.5)
    x = bus + wet.astype(np.float32)
    np.save(here('out/premaster.npy'), x)
    # ---- master
    ride = auto([(0, 0), (27.9, 0), (28, .5), (36, 1.5), (47, 0), (68, 0), (139, 0), (172, .4), (206, 0), (222, 0), (DUR, 0)])
    x = x * ride
    # low end in the middle
    lo = lp(x, 120, 2); mono = lo.mean(0, keepdims=True); x = x - lo + mono * .9 + lo * .1
    x = compress(x, -17, 1.8, .03, .25)
    pre = loud(x, 174, 204)
    g = -10.3 - pre; x = x * 10 ** (g / 20)
    c = 10 ** (-1.6 / 20); x = np.where(np.abs(x) < c * .7, x, np.sign(x) * (c * .7 + c * .3 * np.tanh((np.abs(x) - c * .7) / (c * .3))))   # soft shoulder
    x, gr = limiter(x, -1.0, 4.0, .10)
    fade = np.interp(tt, [0, .02, DUR - 5.0, DUR - .5], [0, 1, 1, 0]); x = x * fade
    x = x.astype(np.float32); np.save(here('out/master.npy'), x)
    if save: sf.write(here('out/master.wav'), x.T, SR, subtype='PCM_24')
    return x, gr

if __name__ == '__main__':
    x, gr = main()
    m = pyln.Meter(SR)
    print('integrated %.1f LUFS' % m.integrated_loudness(x.T), 'peak %.2f dBFS' % (20 * np.log10(np.abs(x).max())), 'max limiting %.1f dB' % (20 * np.log10(gr.min())), f'{time.time()-t0_:.0f}s')
    secs = [('one', 2, 18), ('voice wakes', 18, 24), ('rise', 24, 28), ('landing', 28, 36), ('additive', 36, 48), ('tune', 48, 63), ('fall', 63, 68), ('beat', 68, 76), ('bass in', 76, 84), ('hook', 84, 100), ('hook 2', 100, 114), ('alone', 118, 128), ('rain', 130, 140), ('canon a', 140, 156), ('canon b', 156, 168), ('canon c', 168, 172), ('all', 172, 190), ('all 2', 190, 206), ('last', 206, 214), ('slow', 214, 226), ('words', 226, 237.5), ('end', 240, 246)]
    for n, a, b in secs:
        seg = x[:, int(a * SR):int(b * SR)]
        f, p = ss.welch(seg.mean(0), SR, nperseg=8192)
        bd = [(20, 60), (60, 120), (120, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 16000)]
        e = [10 * np.log10(p[(f >= lo) & (f < hi)].sum() + 1e-20) for lo, hi in bd]; mm = max(e)
        cor = np.corrcoef(seg)[0, 1]
        print(f'{n:12s} {loud(x, a, b):6.1f} LUFS  pk {20*np.log10(np.abs(seg).max()+1e-9):5.1f}  corr {cor:4.2f} | ' + ' '.join(f'{v - mm:5.0f}' for v in e))
