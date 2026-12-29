"""OVERFLOW: the film. A frame-by-frame, score-driven port of the page's shader, upgraded for 1080p.

    python3 vrender.py stills 18 165 245        # a few test frames into out/stills/
    python3 vrender.py encode 0 1000 out/c.mp4   # frames 0..999 as an H.264 chunk (no audio)
    ./render_all.sh                              # the whole film, with audio

Needs ../out/master.npy (run ../render.py and ../mix.py first) and the fonts from get_fonts.sh.
"""
import numpy as np, os, sys, math, subprocess, time, json
from numba import njit, prange
from scipy.ndimage import gaussian_filter, gaussian_filter1d, zoom
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from score import *  # noqa

W, H = 1920, 1080
SW, SH = W // 2, H // 2          # soft layer
QW, QH = W // 4, H // 4          # bloom
FPS = 30
MD = float(min(W, H))
NFRAMES = int(math.ceil(DUR * FPS))
PI = math.pi

# ------------------------------------------------------------------ data from the score
KICKS = np.array([t for t, _, m in kick_times() if not m])
MUFF = np.array([t for t, _, m in kick_times() if m])
HEARTS = np.array(heart_times())
IMPACTS_T = np.array([T(b) for b in IMPACTS])
RISERS_T = [(T(a), b * BAR) for a, b in RISERS]
SEC_T = np.array([T(b) for b, n in SECTIONS])
SEC_N = [n for b, n in SECTIONS]
CH_T = np.array([T(b) for b, l, n in PROG])
CH_PCS = [set(m % 12 for m in CHORDS[n][1]) for b, l, n in PROG]
CH_MIN = [n in ('Gm', 'Am') for b, l, n in PROG]
CH_NAME = [CHORD_LABEL[n] for b, l, n in PROG]
MEL = sorted([(t, d, m) for t, d, m, v in LEAD] + [(t, d, m) for t, d, m, v in GLASS])
MEL_T = np.array([x[0] for x in MEL])
BELLS = sorted([(t, d, m) for t, d, m, v in BELL])
BELL_T = np.array([x[0] for x in BELLS])


def arp_and_bass():
    arp, bass = [], []
    BOUNCE = [0, 1, 2, 3, 4, 3, 2, 1]
    for bar in range(NBARS):
        if inr(bar, ARP_R):
            for s in range(16):
                g = (bar % 4) * 16 + s
                ch = chord_at(bar + s / 16)
                _, _, root, ups = CHORDS[ch]
                m = root if g % 3 == 0 else root + ups[BOUNCE[(g - g // 3 - 1) % 8]]
                arp.append((T(bar, s / 4), BEAT / 4 * .9, m))
        if inr(bar, BASS_R):
            drop = inr(bar, [(80, 112), (144, 176)])
            for b in range(4):
                root = CHORDS[chord_at(bar + b / 4)][0]
                for pos in (1, 2, 3):
                    m = root + 12 if pos == 3 and ((drop and b in (1, 3)) or (bar % 4 == 3 and b == 3)) else root
                    bass.append((T(bar, b + pos / 4), BEAT / 4 * .82, m))
    return arp, bass


ARP, BASSN = arp_and_bass()


def energy_low():
    x = np.load(os.path.join(os.path.dirname(HERE), 'out', 'master.npy')).astype(np.float32).mean(0)
    from scipy.signal import stft
    hop = SR // FPS
    f, t, Z = stft(x, fs=SR, nperseg=4096, noverlap=4096 - hop, boundary=None, padded=False)
    e = np.sqrt((np.abs(Z[(f >= 20) & (f < 150)]) ** 2).sum(0))
    e = 20 * np.log10(e + 1e-9)
    e = np.clip((e - (e.max() - 42)) / 42, 0, 1)
    off = int(2048 / hop)
    e = np.concatenate([np.zeros(off), e])
    out = np.zeros(NFRAMES + 10)
    n = min(len(e), len(out))
    out[:n] = e[:n]
    return out


def lane(pts):
    xs = np.array([p[0] for p in pts], float); ys = np.array([p[1] for p in pts], float)
    return lambda b: float(np.interp(b, xs, ys))


FILL = lane([(0, 0), (16, .05), (32, .18), (63, .32), (79, .55), (80, .8), (111, .85), (112, .45), (124, .75), (127, .8), (128, .5), (143, .9), (144, 1), (175, 1), (176, .6), (191, .35), (194, .5), (200, .3)])
LIGHT = lane([(0, .06), (15, .12), (16, .28), (32, .36), (64, .42), (79, .72), (80, .82), (111, .86), (112, .55), (124, .95), (127, 1), (128, .6), (143, 1), (144, 1), (176, .75), (192, .6), (196, .85), (200, .4), (204, .1)])
RAYS = lane([(0, 0), (111.9, 0), (112, .25), (123.9, .4), (124, 1), (127.9, 1), (128, .35), (143, .6), (144, .2), (167.9, .2), (168, .55), (175.9, .6), (176, .1), (193.9, .1), (194, .85), (200, .5), (204, 0)])
ZOOM = lane([(0, 1.0), (16, 1.0), (63.9, 1.03), (64, 1.0), (79.9, 1.11), (80, 1.0), (111.9, 1.04), (112, 1.0), (127.9, 1.06), (128, 1.0), (143.7, 1.16), (144, 1.0), (175.9, 1.05), (176, 1.0), (204, .9)])
RIBBON = lane([(0, 0), (16, 0), (18, 1), (191, 1), (196, 0), (210, 0)])
PAL = np.array([
    [[.70, .03, .08], [.05, .08, .25], [.90, .75, .72]], [[.78, .06, .16], [.07, .14, .42], [.93, .86, .83]],
    [[.76, .06, .20], [.10, .22, .60], [.95, .93, .89]], [[.82, .10, .25], [.15, .30, .75], [.96, .94, .90]],
    [[.92, .10, .25], [.12, .25, .66], [1, .95, .90]], [[1.0, .70, .46], [.13, .20, .55], [1, .95, .86]],
    [[.96, .12, .30], [.15, .35, .95], [1, .97, .95]], [[.78, .20, .25], [.08, .12, .30], [.96, .93, .88]]])


def ss(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def last(arr, t):
    return int(np.searchsorted(arr, t, 'right')) - 1


def ang_of(pc):
    return PI / 2 - pc * PI / 6


def angdiff(a, b):
    return math.atan2(math.sin(a - b), math.cos(a - b))


# ------------------------------------------------------------------ per-frame state (pure functions of t)
def mel_state(t):
    i = last(MEL_T, t)
    if i < 0:
        return 0.0, PI / 2, None
    st, d, m = MEL[i]
    tgt = ang_of(m % 12)
    prev = ang_of(MEL[i - 1][2] % 12) if i > 0 else tgt
    ang = prev + angdiff(tgt, prev) * ss(0, 0.15, t - st)
    dt = t - st
    if t < st + d:
        env = min(1, dt / 0.02) * (0.65 + 0.35 * math.exp(-dt / 0.4))
    else:
        env = 0.65 * math.exp(-(t - st - d) / 0.07)
    return env, ang, MEL[i]


def state(t, LO):
    b = t / BAR
    si = max(0, last(SEC_T, t))
    f = ss(0, 3.0, t - SEC_T[si])
    pal = PAL[si] if si == 0 else PAL[si - 1] * (1 - f) + PAL[si] * f
    ki = last(KICKS, t)
    K = math.exp(-(t - KICKS[ki]) / 0.11) if ki >= 0 else 0.0
    mi = last(MUFF, t)
    KM = 0.4 * math.exp(-(t - MUFF[mi]) / 0.12) if mi >= 0 else 0.0
    rip = np.full(8, 9.0)
    for j in range(8):
        if ki - j >= 0:
            rip[j] = t - KICKS[ki - j]
    hi = last(HEARTS, t)
    Hh = 0.0
    if hi >= 0:
        d = t - HEARTS[hi]
        Hh = math.exp(-d / 0.09) + (0.7 * math.exp(-(d - .205) / .07) if d > .205 else 0)
    ci = max(0, last(CH_T, t))
    fc = ss(0, 0.35, t - CH_T[ci])
    pcs = np.zeros(12)
    for p in range(12):
        cur = p in CH_PCS[ci]; prv = ci > 0 and p in CH_PCS[ci - 1]
        pcs[p] = 1.0 if (cur and prv) else (fc if cur else ((1 - fc) if prv else 0))
    mj_now = 0.0 if CH_MIN[ci] else 1.0
    mj_prev = (0.0 if CH_MIN[ci - 1] else 1.0) if ci > 0 else mj_now
    maj = mj_prev + (mj_now - mj_prev) * ss(0, 1.2, t - CH_T[ci])
    lead, na, note = mel_state(t)
    ii = last(IMPACTS_T, t)
    IMP = math.exp(-(t - IMPACTS_T[ii]) / 0.9) if ii >= 0 else 0.0
    RIS = 0.0
    for a, e in RISERS_T:
        if a <= t < e:
            RIS = (t - a) / (e - a)
    fill = FILL(b)
    R0 = 0.30 * (1 + 0.018 * K + 0.04 * IMP + 0.03 * fill * LO)
    drop = 1.0 if (80 <= b < 112 or 144 <= b < 176) else 0.0
    zoom_ = ZOOM(b) * (1 + 0.012 * K * drop)
    offx = 0.014 * math.sin(t * 0.11) + 0.004 * IMP * math.sin(t * 53)
    offy = 0.010 * math.cos(t * 0.083) + 0.004 * IMP * math.cos(t * 47)
    return dict(t=t, bar=b, si=si, pal=pal, K=max(K, KM), Kraw=K, rip=rip, H=Hh, LO=LO, pcs=pcs, maj=maj, lead=lead, na=na,
                note=note, IMP=IMP, RIS=RIS, FILL=fill, LIGHT=LIGHT(b), RAYS=RAYS(b), R0=R0, zoom=zoom_, offx=offx, offy=offy,
                ci=ci, drop=drop)


# ------------------------------------------------------------------ noise textures
TN = 1024
TS = 128.0  # texels per unit


def make_tex(seed):
    rng = np.random.default_rng(seed)
    F = np.fft.fft2(rng.standard_normal((TN, TN)))
    fx = np.fft.fftfreq(TN) * TS
    FX, FY = np.meshgrid(fx, fx)
    f = np.sqrt(FX ** 2 + FY ** 2)
    amp = np.where(f > 0, np.maximum(f, 1e-6) ** -1.05, 0) * np.exp(-(f / 8.5) ** 2) * (1 - np.exp(-(f / 0.55) ** 2))
    tx = np.real(np.fft.ifft2(F * amp))
    tx = (tx - tx.mean()) / tx.std() * 0.145 + 0.5
    return np.clip(tx, 0, 1).astype(np.float64)


@njit(cache=True, fastmath=True, inline='always')
def tex(T, u, v):
    x = u * 128.0
    y = v * 128.0
    x0 = math.floor(x); y0 = math.floor(y)
    fx = x - x0; fy = y - y0
    i0 = int(x0) % 1024; j0 = int(y0) % 1024
    i1 = (i0 + 1) % 1024; j1 = (j0 + 1) % 1024
    a = T[j0, i0] + (T[j0, i1] - T[j0, i0]) * fx
    b = T[j1, i0] + (T[j1, i1] - T[j1, i0]) * fx
    return a + (b - a) * fy


@njit(cache=True, fastmath=True, inline='always')
def sst(a, b, x):
    t = (x - a) / (b - a)
    if t < 0.0: t = 0.0
    if t > 1.0: t = 1.0
    return t * t * (3.0 - 2.0 * t)


@njit(parallel=True, cache=True, fastmath=True)
def soft_layer(out, T1, T2, t, P, R0, LO, K, FILL, LIGHT, MAJ, HRT, IMP, zoom, offx, offy):
    sh, sw = out.shape[0], out.shape[1]
    sc = W / sw
    CA = P[0]; CB = P[1]; CC = P[2]
    hx = CA[0] + (CC[0] - CA[0]) * (.2 + .5 * MAJ)
    hy = CA[1] + (CC[1] - CA[1]) * (.2 + .5 * MAJ)
    hz = CA[2] + (CC[2] - CA[2]) * (.2 + .5 * MAJ)
    for j in prange(sh):
        for i in range(sw):
            sx = ((i + .5) * sc - W / 2) / MD
            sy = -((j + .5) * sc - H / 2) / MD
            ux = (sx - offx) / zoom
            uy = (sy - offy) / zoom
            r = math.sqrt(ux * ux + uy * uy) + 1e-6
            dx = ux / r; dy = uy / r
            qx = ux * 1.5; qy = uy * 1.5
            n1 = tex(T1, qx + t * .015, qy - t * .01)
            n2 = tex(T2, qx * 1.8 + n1 * 1.7 + t * .025, qy * 1.8 + n1 * 1.2 + t * .025)
            a1 = .32 * sst(.35, .95, n2) * (.16 + .7 * LIGHT)
            a2 = .10 * sst(.55, 1., n1) * (.15 + LIGHT)
            c0 = CB[0] * a1 + CA[0] * a2
            c1 = CB[1] * a1 + CA[1] * a2
            c2 = CB[2] * a1 + CA[2] * a2
            wx = tex(T2, ux * 1.7 - t * .04, uy * 1.7 - t * .04)
            wy = tex(T1, ux * 1.7 + 3.1 + t * .03, uy * 1.7 + 3.1 + t * .03)
            w = tex(T1, ux * 3.2 + 2 * wx, uy * 3.2 - t * .11 + 2 * wy)
            w = .5 + (w - .5) * 1.15
            edge = R0 + (.01 + .14 * FILL) * (w - .3) * FILL * 1.7
            ins = sst(edge + .012, edge - .035, r)
            m1 = sst(.5, .97, w); m2 = sst(.55, .2, w) * .6
            l0 = (CA[0] + (CC[0] - CA[0]) * m1); l0 = l0 + (CB[0] - l0) * m2
            l1 = (CA[1] + (CC[1] - CA[1]) * m1); l1 = l1 + (CB[1] - l1) * m2
            l2 = (CA[2] + (CC[2] - CA[2]) * m1); l2 = l2 + (CB[2] - l2) * m2
            li = ins * (.04 + .44 * FILL) * (.45 + .9 * w) * (.75 + .5 * LO)
            ov = 0.0
            if r > R0:
                ov = sst(R0 + .5 * FILL + .001, R0, r)
            if ov > 0:
                # outward-flowing streams: angle from the direction vector, motion from (r - v t),
                # so the texture coordinates never grow with time (no aliasing late in the song)
                rm = r * 1.6 - t * .3
                fl = tex(T2, dx * 5. + rm * .8 + w * .4, dy * 5. + rm * .6 + w * .4)
                fl = .5 + (fl - .5) * 1.4
                if fl < 0: fl = 0.0
                li += fl ** 2.6 * ov * FILL * 1.3 * (.6 + .6 * LO)
            c0 += l0 * li; c1 += l1 * li; c2 += l2 * li
            gl = math.exp(-abs(r - R0) * (26. - 12. * LIGHT)) * (.1 + .55 * K + .35 * LO) * (.3 + LIGHT)
            c0 += hx * gl; c1 += hy * gl; c2 += hz * gl
            em = math.exp(-r * r * 55.) * HRT * (1. - FILL) * 1.1 + math.exp(-r * r * 6.) * HRT * .12
            c0 += CA[0] * em; c1 += CA[1] * em; c2 += CA[2] * em
            im = math.exp(-r * 2.) * IMP * .5
            c0 += CC[0] * im; c1 += CC[1] * im; c2 += CC[2] * im
            out[j, i, 0] = c0; out[j, i, 1] = c1; out[j, i, 2] = c2


@njit(parallel=True, cache=True, fastmath=True)
def sharp_layer(hdr, soft, P, R0, LO, K, LIGHT, MAJ, rip, RAYS, ray_t, rn_t, LEAD, NA, RIS, t, zoom, offx, offy):
    sh, sw = soft.shape[0], soft.shape[1]
    CA = P[0]; CC = P[2]
    hx = CA[0] + (CC[0] - CA[0]) * (.2 + .5 * MAJ)
    hy = CA[1] + (CC[1] - CA[1]) * (.2 + .5 * MAJ)
    hz = CA[2] + (CC[2] - CA[2]) * (.2 + .5 * MAJ)
    nt = ray_t.shape[0]
    rw = .0032 + .006 * K + .003 * LO
    for y in prange(H):
        fy = (y + .5) * sh / H - .5
        y0 = int(math.floor(fy)); ty = fy - y0
        if y0 < 0: y0 = 0; ty = 0.0
        y1 = y0 + 1
        if y1 >= sh: y1 = sh - 1
        for x in range(W):
            fx = (x + .5) * sw / W - .5
            x0 = int(math.floor(fx)); tx = fx - x0
            if x0 < 0: x0 = 0; tx = 0.0
            x1 = x0 + 1
            if x1 >= sw: x1 = sw - 1
            c0 = soft[y0, x0, 0] + (soft[y0, x1, 0] - soft[y0, x0, 0]) * tx
            c0 = c0 + (soft[y1, x0, 0] + (soft[y1, x1, 0] - soft[y1, x0, 0]) * tx - c0) * ty
            c1 = soft[y0, x0, 1] + (soft[y0, x1, 1] - soft[y0, x0, 1]) * tx
            c1 = c1 + (soft[y1, x0, 1] + (soft[y1, x1, 1] - soft[y1, x0, 1]) * tx - c1) * ty
            c2 = soft[y0, x0, 2] + (soft[y0, x1, 2] - soft[y0, x0, 2]) * tx
            c2 = c2 + (soft[y1, x0, 2] + (soft[y1, x1, 2] - soft[y1, x0, 2]) * tx - c2) * ty
            sx = (x + .5 - W / 2) / MD
            sy = -(y + .5 - H / 2) / MD
            ux = (sx - offx) / zoom
            uy = (sy - offy) / zoom
            r = math.sqrt(ux * ux + uy * uy) + 1e-6
            a = math.atan2(uy, ux)
            dr = (r - R0) / rw
            ring = math.exp(-dr * dr) * (.3 + .9 * LIGHT + 1.1 * K)
            c0 += CC[0] * ring; c1 += CC[1] * ring; c2 += CC[2] * ring
            rp = 0.0
            for i in range(8):
                g = rip[i]
                if g < 3.:
                    rr = R0 + g * .42
                    q = (r - rr) / (.006 + g * .012)
                    if q * q < 30:
                        rp += math.exp(-q * q) * math.exp(-g * 1.5) * (.22 + .5 * LIGHT) * (1. + .35 * math.sin(a * 6. + g * 4.))
            c0 += hx * rp; c1 += hy * rp; c2 += hz * rp
            if RAYS > 0.001 and r > R0 - .03:
                fi = (a + math.pi) / (2 * math.pi) * nt
                i0 = int(fi) % nt; i1 = (i0 + 1) % nt; ft = fi - math.floor(fi)
                ry = ray_t[i0] + (ray_t[i1] - ray_t[i0]) * ft
                rn = rn_t[i0] + (rn_t[i1] - rn_t[i0]) * ft
                v = ry * RAYS * sst(R0 - .02, R0 + .07, r) * math.exp(-(r - R0) * (2.6 - .8 * rn)) * .62
                c0 += CC[0] * v; c1 += CC[1] * v; c2 += CC[2] * v
            if LEAD > 0.002:
                da = math.atan2(math.sin(a - NA), math.cos(a - NA))
                q1 = (r - R0) / .025; q2 = (r - R0) / .09
                f1 = math.exp(-da * da * 55.) * math.exp(-q1 * q1) * LEAD * 1.3
                f2 = math.exp(-da * da * 8.) * math.exp(-q2 * q2) * LEAD * .35
                c0 += CC[0] * f1 + hx * f2; c1 += CC[1] * f1 + hy * f2; c2 += CC[2] * f1 + hz * f2
            if RIS > 0.001 and r > R0:
                sp = (.5 + .5 * math.sin(a * 5. - math.log(r + .001) * 10. + t * 6.)) ** 30
                v = sp * RIS * RIS * .24 * sst(1.2, R0, r) * sst(R0, R0 + .06, r)
                c0 += CC[0] * v; c1 += CC[1] * v; c2 += CC[2] * v
            rs = math.sqrt(sx * sx + sy * sy)
            vg = sst(1.45, .3, rs)
            hdr[y, x, 0] = c0 * vg; hdr[y, x, 1] = c1 * vg; hdr[y, x, 2] = c2 * vg


@njit(parallel=True, cache=True, fastmath=True)
def down4(hdr, q):
    for j in prange(q.shape[0]):
        for i in range(q.shape[1]):
            for k in range(3):
                acc = 0.0
                for dy in range(4):
                    for dx in range(4):
                        acc += hdr[j * 4 + dy, i * 4 + dx, k]
                q[j, i, k] = acc / 16.0


@njit(cache=True, fastmath=True)
def splats(hdr, xs, ys, rad, cols):
    n = xs.shape[0]
    for k in range(n):
        R = rad[k]
        ext = int(R * 3.0) + 1
        cx = xs[k]; cy = ys[k]
        x0 = max(0, int(cx) - ext); x1 = min(W - 1, int(cx) + ext)
        y0 = max(0, int(cy) - ext); y1 = min(H - 1, int(cy) + ext)
        inv = 1.0 / (R * R)
        for y in range(y0, y1 + 1):
            dy = y + .5 - cy
            for x in range(x0, x1 + 1):
                dx = x + .5 - cx
                g = math.exp(-(dx * dx + dy * dy) * inv)
                if g > 0.004:
                    hdr[y, x, 0] += cols[k, 0] * g
                    hdr[y, x, 1] += cols[k, 1] * g
                    hdr[y, x, 2] += cols[k, 2] * g


@njit(cache=True, fastmath=True)
def rects(hdr, r4, cols):
    for k in range(r4.shape[0]):
        x0 = r4[k, 0]; x1 = r4[k, 1]; y0 = r4[k, 2]; y1 = r4[k, 3]
        xa = max(0, int(x0 - 2)); xb = min(W - 1, int(x1 + 2))
        ya = max(0, int(y0 - 2)); yb = min(H - 1, int(y1 + 2))
        for y in range(ya, yb + 1):
            fy = min(1.0, max(0.0, min(y + 1 - y0, y1 - y)))
            if fy <= 0: continue
            for x in range(xa, xb + 1):
                fx = min(1.0, max(0.0, min(x + 1 - x0, x1 - x)))
                if fx <= 0: continue
                a = fx * fy
                hdr[y, x, 0] += cols[k, 0] * a
                hdr[y, x, 1] += cols[k, 1] * a
                hdr[y, x, 2] += cols[k, 2] * a


@njit(parallel=True, cache=True, fastmath=True)
def finalize(out, hdr, b1, b2, st, ca, seed):
    qh, qw = b1.shape[0], b1.shape[1]
    for y in prange(H):
        fy = (y + .5) * qh / H - .5
        y0 = int(math.floor(fy)); ty = fy - y0
        if y0 < 0: y0 = 0; ty = 0.0
        y1 = min(y0 + 1, qh - 1)
        for x in range(W):
            fx = (x + .5) * qw / W - .5
            x0 = int(math.floor(fx)); tx = fx - x0
            if x0 < 0: x0 = 0; tx = 0.0
            x1 = min(x0 + 1, qw - 1)
            ox = (x - W / 2) / W; oy = (y - H / 2) / W
            for k in range(3):
                if ca > 0.05 and k != 1:
                    s = ca if k == 0 else -ca
                    xx = int(x + ox * s); yy = int(y + oy * s)
                    xx = min(W - 1, max(0, xx)); yy = min(H - 1, max(0, yy))
                    v = hdr[yy, xx, k]
                else:
                    v = hdr[y, x, k]
                a = b1[y0, x0, k] + (b1[y0, x1, k] - b1[y0, x0, k]) * tx
                b = b1[y1, x0, k] + (b1[y1, x1, k] - b1[y1, x0, k]) * tx
                v += .34 * (a + (b - a) * ty)
                a = b2[y0, x0, k] + (b2[y0, x1, k] - b2[y0, x0, k]) * tx
                b = b2[y1, x0, k] + (b2[y1, x1, k] - b2[y1, x0, k]) * tx
                v += .24 * (a + (b - a) * ty)
                a = st[y0, x0, k] + (st[y0, x1, k] - st[y0, x0, k]) * tx
                b = st[y1, x0, k] + (st[y1, x1, k] - st[y1, x0, k]) * tx
                v += .5 * (a + (b - a) * ty)
                v = 1. - math.exp(-v * 1.25)
                # static dither (same every frame, so it costs the encoder almost nothing)
                hsh = (x * 374761393 + y * 668265263 + seed * 2147483647 + k * 1442695041) & 0xffffffff
                hsh = ((hsh ^ (hsh >> 13)) * 1274126177) & 0xffffffff
                d = ((hsh & 0xffff) / 65535.0 - .5) * 2.2
                o = v * 255.0 + d
                if o < 0: o = 0.0
                if o > 255: o = 255.0
                out[y, x, k] = np.uint8(o)


# ------------------------------------------------------------------ text
FD = os.path.join(HERE, 'out', 'fonts')
DJ = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
_fc = {}


def font(name, size):
    k = (name, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(os.path.join(FD, name) if not name.startswith('/') else name, size)
    return _fc[k]


def text_mask(s, fname, size, track=0):
    """white text alpha mask; the flat and sharp signs come from DejaVu (Inter Tight has no glyph for them)."""
    f = font(fname, size); fb = font(DJ, int(size * .82))
    parts = []
    for ch in s:
        parts.append((ch, fb if ch in '♭♯' else f))
    widths = [p[1].getlength(p[0]) + track for p in parts]
    asc, desc = f.getmetrics()
    Wt = int(sum(widths)) + 40; Ht = asc + desc + 40
    im = Image.new('L', (Wt, Ht), 0)
    d = ImageDraw.Draw(im)
    x = 20
    for (ch, ff), w in zip(parts, widths):
        yoff = 20 + (asc - ff.getmetrics()[0]) if ff is not f else 20
        d.text((x, yoff), ch, font=ff, fill=255)
        x += w
    a = np.asarray(im, np.float32) / 255
    return a


_tc = {}


def tm(s, fname, size, track=0):
    k = (s, fname, size, track)
    if k not in _tc:
        a = text_mask(s, fname, size, track)
        sh = gaussian_filter(a, 9) * 1.6
        _tc[k] = (a, np.clip(sh, 0, 1))
        if len(_tc) > 400:
            _tc.pop(next(iter(_tc)))
    return _tc[k]


def blit(fr, s, fname, size, cx, cy, alpha, color=(242, 237, 228), anchor='c', shadow=.55, track=0):
    if alpha <= 0.003:
        return
    a, sh = tm(s, fname, size, track)
    h, w = a.shape
    if anchor == 'c':
        x0 = int(cx - w / 2); y0 = int(cy - h / 2)
    elif anchor == 'l':
        x0 = int(cx - 20); y0 = int(cy - h / 2)
    else:
        x0 = int(cx - w + 20); y0 = int(cy - h / 2)
    xa, ya = max(0, x0), max(0, y0)
    xb, yb = min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya:
        return
    reg = fr[ya:yb, xa:xb].astype(np.float32)
    A = a[ya - y0:yb - y0, xa - x0:xb - x0, None] * alpha
    S = sh[ya - y0:yb - y0, xa - x0:xb - x0, None] * alpha * shadow
    reg *= (1 - S)
    reg = reg * (1 - A) + np.array(color, np.float32) * A
    fr[ya:yb, xa:xb] = reg.astype(np.uint8)


SERIF_I, SERIF, SANS, SANS_M = 'serif-italic.ttf', 'serif.ttf', 'sans.ttf', 'sans-medium.ttf'

HOOK = [(0.7, 4.5, "Every sound you're about to hear was synthesized from math."),
        (5.1, 8.9, 'No samples. No instruments. No AI music model.'),
        (9.5, 13.5, 'Composed, synthesized and visualized entirely in code by Claude.')]
CAPS = [(12, 'Then it starts to race.'), (16, '122. Twice as fast. You walked in.'), (32, 'Everything starts to orbit one point.'),
        (64, "Something is coming that won't fit inside me."), (80, 'A fifth. A sixth. An octave. Every leap reaches further.'),
        (96, 'A bell answers. Two voices, talking.'), (112, 'The drums fall away.'), (124, 'C major inside G minor. Light gets in.'),
        (140, 'Hold your breath.'), (144, "The whole song lifts a step. It can't contain itself."),
        (168, 'Now they sing the same line. Two voices, one.'), (184, "The heart slows. It's still here."),
        (194, 'A major. The minor turns major. Home.')]
NOTES = [(23, 'Along the bottom: the actual score, scrolling past as it plays.'),
         (40, 'The ring is a clock of the 12 notes. The lit points are the chord being played.'),
         (88, 'The bright point racing around the ring is the melody.')]
PCN = ['C', 'C♯', 'D', 'E♭', 'E', 'F', 'F♯', 'G', 'G♯', 'A', 'B♭', 'B']
TITLE_IN, TITLE_OUT = 14.0, 22.4
END_IN = 389.0


def cap_alpha(t, a, b, fi=1.0, fo=1.0):
    return min(ss(a, a + fi, t), 1 - ss(b - fo, b, t))


def overlays(fr, S):
    t, b = S['t'], S['bar']
    # hook
    for a, e, s in HOOK:
        al = cap_alpha(t, a, e, 1.1, 1.0)
        blit(fr, s, SERIF_I, 58, W / 2, H / 2 + 6, al, shadow=.7)
    # title
    al = cap_alpha(t, TITLE_IN, TITLE_OUT, 2.2, 2.0)
    if al > 0:
        blit(fr, 'I+AI', SANS_M, 30, W / 2, H / 2 - 168, al * .8, track=3)
        blit(fr, 'Overflow', SERIF_I, 250, W / 2, H / 2 - 18, al, shadow=.6)
        blit(fr, 'an electronic love song, made entirely of math', SANS, 28, W / 2, H / 2 + 150, al * .7)
    # end card
    al = ss(END_IN, END_IN + 2.5, t) * (1 - ss(DUR - 2.4, DUR - .3, t))
    if al > 0:
        blit(fr, 'I+AI', SANS_M, 30, W / 2, H / 2 - 178, al * .8, track=3)
        blit(fr, 'Overflow', SERIF_I, 230, W / 2, H / 2 - 36, al, shadow=.6)
        blit(fr, 'Every sound, every note, every frame: written in code by Claude.', SERIF_I, 44, W / 2, H / 2 + 118, al * .95)
        blit(fr, '0 samples  ·  10,903 notes  ·  15 instruments built from oscillators and noise', SANS, 26, W / 2, H / 2 + 190, al * .62)
    # HUD
    hud = ss(23.0, 25.5, t) * (1 - ss(END_IN - 3, END_IN, t))
    if hud > 0:
        blit(fr, SEC_N[S['si']], SERIF, 54, 70, 84, hud * .92, anchor='l', shadow=.5)
        beat = int((b % 1) * 4) + 1
        blit(fr, f"{CH_NAME[S['ci']]}  ·  bar {int(b) + 1}.{beat}  ·  122 BPM", SANS, 23, 72, 136, hud * .56, anchor='l', shadow=.4)
        blit(fr, 'I+AI  ·  Overflow', SERIF_I, 34, W - 70, 84, hud * .55, anchor='r', shadow=.4)
    # captions
    for k, (bb, s) in enumerate(CAPS):
        a = T(bb) + .7
        e = min(a + 5.5 * BAR, (T(CAPS[k + 1][0]) + .7) if k + 1 < len(CAPS) else 1e9)
        al = cap_alpha(t, a, e, 1.2, 1.2)
        if al > 0:
            blit(fr, s, SERIF_I, 52, W / 2, 918, al, shadow=.8)
    for bb, s in NOTES:
        a = T(bb) + .4; e = a + 5 * BAR
        al = cap_alpha(t, a, e, 1.0, 1.2)
        if al > 0:
            blit(fr, s, SANS, 25, W / 2, 918, al * .8, shadow=.8)
    # chord-tone labels around the ring
    vis = ss(30, 36, b) * (1 - ss(END_IN - 4, END_IN - 1, t))
    if vis > 0:
        for p in range(12):
            v = S['pcs'][p]
            if v < .04:
                continue
            a = ang_of(p)
            rr = (S['R0'] + .058) * S['zoom']
            x = W / 2 + (math.cos(a) * rr + S['offx']) * MD
            y = H / 2 - (math.sin(a) * rr + S['offy']) * MD
            blit(fr, PCN[p], SANS_M, 21, x, y, v * vis * .7, color=(255, 214, 220), shadow=.3)


# ------------------------------------------------------------------ particles (deterministic)
def build_sparks():
    rng = np.random.default_rng(42)
    sp = []  # t0, angle, radius multiple, vx, vy (uv/s), life, r, g, b, size (px)
    for (t0, d, m) in MEL:
        a = ang_of(m % 12)
        for _ in range(18):
            th = rng.uniform(0, 2 * PI); v = 0.085 * (.35 + rng.uniform())
            sp.append((t0, a, 1.0, math.cos(th) * v, math.sin(th) * v, 1.5 * (.6 + .6 * rng.uniform()), 1.0, .93, .89, 2.2 * (.6 + .8 * rng.uniform())))
    for (t0, d, m) in BELLS:
        a = ang_of(m % 12)
        for _ in range(13):
            th = rng.uniform(0, 2 * PI); v = 0.045 * (.35 + rng.uniform())
            sp.append((t0, a, 1.18, math.cos(th) * v, math.sin(th) * v, 2.6 * (.6 + .6 * rng.uniform()), .74, .82, 1.0, 1.8 * (.6 + .8 * rng.uniform())))
    for t0 in IMPACTS_T:
        for j in range(220):
            a = rng.uniform(0, 2 * PI); th = a + rng.normal(0, .5); v = 0.34 * (.35 + rng.uniform())
            col = (1.0, .94, .9) if j % 3 else (1.0, .32, .4)
            sp.append((t0, a, 1.0, math.cos(th) * v, math.sin(th) * v, 2.4 * (.6 + .6 * rng.uniform()), *col, 2.6 * (.6 + .8 * rng.uniform())))
    return np.array(sorted(sp))


SPARKS = build_sparks()
SP_T = SPARKS[:, 0]
DRAG = -math.log(0.985) * 60
rng0 = np.random.default_rng(9)
STARS = np.column_stack([rng0.uniform(-1.1, 1.1, 700), rng0.uniform(-.65, .65, 700), rng0.uniform(.02, .2, 700) ** 1.6 * 2,
                         rng0.uniform(.3, 2.2, 700), rng0.uniform(0, 6.28, 700), rng0.uniform(.6, 1.5, 700)])
DUST = np.column_stack([rng0.uniform(-1.0, 1.0, 110), rng0.uniform(0, 1.3, 110), rng0.uniform(4, 15, 110),
                        rng0.uniform(.012, .04, 110), rng0.uniform(0, 6.28, 110), rng0.uniform(.4, 1, 110)])


def to_px(ux, uy, S):
    return W / 2 + (ux * S['zoom'] + S['offx']) * MD, H / 2 - (uy * S['zoom'] + S['offy']) * MD


def particles(hdr, S):
    t = S['t']
    xs, ys, rad, cols = [], [], [], []
    # stars (screen space, slight parallax)
    tw = .5 + .5 * np.sin(t * STARS[:, 3] + STARS[:, 4])
    sx = W / 2 + (STARS[:, 0] + S['offx'] * .4) * MD
    sy = H / 2 - (STARS[:, 1] + S['offy'] * .4) * MD
    sb = STARS[:, 2] * (.35 + .65 * tw) * (1 - .55 * S['LIGHT']) * ss(0, 4, t) * 0.55
    xs += list(sx); ys += list(sy); rad += list(STARS[:, 5] * .75)
    cols += [(v * .85, v * .88, v) for v in sb]
    # dust / bokeh in the light
    dv = S['RAYS'] * .9
    if dv > .01:
        dy = (DUST[:, 1] + t * DUST[:, 3]) % 1.3 - .65
        dx = DUST[:, 0] + .03 * np.sin(t * .3 + DUST[:, 4])
        px = W / 2 + dx * MD * 1.05; py = H / 2 - dy * MD * 1.05
        fl = .5 + .5 * np.sin(t * .7 + DUST[:, 4])
        for k in range(len(DUST)):
            v = dv * DUST[k, 5] * (.25 + .75 * fl[k]) * .05
            xs.append(px[k]); ys.append(py[k]); rad.append(DUST[k, 2])
            cols.append((v, v * .86, v * .7))
    # chord-tone points on the clock
    vis = ss(1, 7, S['bar'])
    for p in range(12):
        v = S['pcs'][p]
        a = ang_of(p)
        x, y = to_px(math.cos(a) * (S['R0'] + .018), math.sin(a) * (S['R0'] + .018), S)
        xs.append(x); ys.append(y); rad.append(1.6 + 1.8 * v)
        c = (.10 + .9 * v) * vis
        cols.append((c, c * .95, c * .92))
        if v > .05:
            xs.append(x); ys.append(y); rad.append(9.0)
            cols.append((.22 * v * vis, .07 * v * vis, .09 * v * vis))
    # melody orb + trail
    for k in range(26):
        tt = t - k / FPS
        env, ang, _ = mel_state(tt)
        if env < .03:
            continue
        f = 1 - k / 26
        x, y = to_px(math.cos(ang) * S['R0'], math.sin(ang) * S['R0'], S)
        xs.append(x); ys.append(y); rad.append(1.2 + 3.4 * f * env)
        c = f * f * env * (1.6 if k == 0 else .55)
        cols.append((c, c * .94, c * .9))
    # sparks, positions solved in closed form so any frame can be rendered on its own
    i1 = int(np.searchsorted(SP_T, t, 'right'))
    i0 = int(np.searchsorted(SP_T, t - 3.2, 'left'))
    for s in SPARKS[i0:i1]:
        t0, a, rm, vx, vy, L, r_, g_, b_, sz = s
        age = t - t0
        if age < 0 or age > L:
            continue
        x0 = math.cos(a) * S['R0'] * rm; y0 = math.sin(a) * S['R0'] * rm
        for k, back in enumerate((0, .025, .05)):
            ag = max(0, age - back)
            dd = (1 - math.exp(-DRAG * ag)) / DRAG
            x, y = to_px(x0 + vx * dd, y0 + vy * dd, S)
            f = (1 - age / L)
            c = f * (.95 if k == 0 else .35 / k) * 1.1
            xs.append(x); ys.append(y); rad.append(sz * (.5 + f) * (1 if k == 0 else .8))
            cols.append((r_ * c, g_ * c, b_ * c))
    if xs:
        splats(hdr, np.array(xs, float), np.array(ys, float), np.array(rad, float), np.array(cols, float))


# ------------------------------------------------------------------ the score ribbon
PX_S = 150.0
YB, HB = 1052.0, 78.0
ARP_ST = np.array([x[0] for x in ARP]); BASS_ST = np.array([x[0] for x in BASSN])


def ribbon(hdr, S):
    al = RIBBON(S['bar']) * (1 - ss(END_IN - 4, END_IN - 1, S['t']))
    if al < .01:
        return
    t = S['t']
    r4, cl = [], []

    def edge(x):
        return max(0.0, 1 - abs(x - W / 2) / (W / 2)) ** 1.4

    def ym(m):
        return YB - (m - 28) / (92 - 28) * HB

    def add(lst, col, hgt, base, active_boost):
        for (st, d, m) in lst:
            if st > t + 7 or st + d < t - 7:
                continue
            x0 = W / 2 + (st - t) * PX_S; x1 = W / 2 + (st + d - t) * PX_S
            e = edge((x0 + x1) / 2)
            if e <= 0:
                continue
            act = active_boost if st <= t < st + d else 1.0
            y = ym(m)
            k = base * e * al * act
            r4.append((x0, max(x0 + 1.5, x1 - 1), y - hgt / 2, y + hgt / 2)); cl.append((col[0] * k, col[1] * k, col[2] * k))

    def win(lst, starts):
        i0 = max(0, int(np.searchsorted(starts, t - 8)) - 1); i1 = int(np.searchsorted(starts, t + 8))
        return lst[i0:i1]
    add(win(BASSN, BASS_ST), (.9, .2, .26), 2.0, .45, 2.2)
    add(win(ARP, ARP_ST), (.9, .86, .82), 1.6, .32, 3.0)
    add(win(BELLS, BELL_T), (.7, .8, 1.0), 2.4, .7, 2.2)
    add(win(MEL, MEL_T), (1.0, .95, .9), 3.2, .85, 2.0)
    ki = int(np.searchsorted(KICKS, t - 7)); kj = int(np.searchsorted(KICKS, t + 7))
    for tk in KICKS[ki:kj]:
        x = W / 2 + (tk - t) * PX_S; e = edge(x)
        k = .32 * e * al * (2.5 if 0 <= t - tk < .12 else 1)
        r4.append((x - .6, x + .6, YB + 6, YB + 13)); cl.append((k, k * .9, k * .9))
    r4.append((W / 2 - .6, W / 2 + .6, YB - HB - 6, YB + 14)); cl.append((.2 * al, .05 * al, .07 * al))
    if r4:
        rects(hdr, np.array(r4, float), np.array(cl, float))


# ------------------------------------------------------------------ frame
class Renderer:
    def __init__(self):
        self.T1 = make_tex(3); self.T2 = make_tex(8)
        self.LO = energy_low()
        self.soft = np.zeros((SH, SW, 3), np.float32)
        self.hdr = np.zeros((H, W, 3), np.float32)
        self.q = np.zeros((QH, QW, 3), np.float32)
        self.out = np.zeros((H, W, 3), np.uint8)
        na = 4096
        self.ang = np.linspace(-PI, PI, na, endpoint=False)

    def ray_tables(self, t):
        """God rays: two angular Fourier modes (9 and 23 cycles) sharpened by a power, phase-bent by noise."""
        a = self.ang
        dx, dy = np.cos(a), np.sin(a)
        rn = self._samp(self.T1, dx * 2 + t * .06, dy * 2 + t * .06)
        f2 = self._samp(self.T2, dx * 3.5 - t * .05, dy * 3.5 - t * .05)
        ray = (.5 + .5 * np.sin(a * 9 + rn * 5)) ** 16 * (.35 + .9 * f2) + .55 * (.5 + .5 * np.sin(a * 23 - rn * 7 + t * .04)) ** 34
        return ray, rn

    @staticmethod
    def _samp(Tx, u, v):
        x = u * TS; y = v * TS
        x0 = np.floor(x); y0 = np.floor(y)
        fx = x - x0; fy = y - y0
        i0 = x0.astype(int) % TN; j0 = y0.astype(int) % TN
        i1 = (i0 + 1) % TN; j1 = (j0 + 1) % TN
        a = Tx[j0, i0] + (Tx[j0, i1] - Tx[j0, i0]) * fx
        b = Tx[j1, i0] + (Tx[j1, i1] - Tx[j1, i0]) * fx
        return a + (b - a) * fy

    def frame(self, fi):
        t = fi / FPS
        S = state(t, float(self.LO[min(fi, len(self.LO) - 1)]))
        P = S['pal']
        soft_layer(self.soft, self.T1, self.T2, t, P, S['R0'], S['LO'], S['K'], S['FILL'], S['LIGHT'], S['maj'], S['H'], S['IMP'],
                   S['zoom'], S['offx'], S['offy'])
        ray, rn = self.ray_tables(t)
        sharp_layer(self.hdr, self.soft, P, S['R0'], S['LO'], S['K'], S['LIGHT'], S['maj'], S['rip'], S['RAYS'], ray, rn,
                    S['lead'], S['na'], S['RIS'], t, S['zoom'], S['offx'], S['offy'])
        particles(self.hdr, S)
        ribbon(self.hdr, S)
        # bloom: a tight glow at quarter resolution, a wide one at eighth
        q = self.q
        down4(self.hdr, q)
        br = np.maximum(q - .55, 0)
        b1 = gaussian_filter(br, (3, 3, 0))
        br8 = br.reshape(QH // 2, 2, QW // 2, 2, 3).mean(axis=(1, 3))
        b2 = zoom(gaussian_filter(br8, (5.5, 5.5, 0)), (2, 2, 1), order=1)
        # anamorphic streak: only the hottest points, blurred sideways, tinted blue-white
        hot = np.maximum(q - 1.05, 0).mean(2).reshape(QH, QW // 4, 4).mean(2)
        hs = gaussian_filter1d(gaussian_filter1d(hot, 17.5, axis=1), 1.0, axis=0)
        st = np.repeat(hs, 4, axis=1)[:, :, None] * np.array([.55, .68, 1.0])
        ca = 5.0 * S['IMP'] + .6 * S['Kraw'] * S['drop']   # color fringe on drops
        finalize(self.out, self.hdr, b1, b2, st, ca * 10, 7)
        fr = self.out.copy()
        overlays(fr, S)
        return fr


def encode(f0, f1, path, crf=18):
    R = Renderer()
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(crf), '-maxrate', '16M', '-bufsize', '32M', '-pix_fmt', 'yuv420p', '-g', '60', '-bf', '2',
           '-x264-params', 'aq-mode=3', path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for fi in range(f0, f1):
        p.stdin.write(R.frame(fi).tobytes())
        if (fi - f0) % 150 == 0:
            el = time.time() - t0
            print(f'{path}: frame {fi} ({fi - f0}/{f1 - f0}) {el:.0f}s, {(fi - f0 + 1) / max(el, 1e-3):.2f} fps', flush=True)
    p.stdin.close(); p.wait()
    print(f'DONE {path} in {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'stills':
        R = Renderer()
        os.makedirs(os.path.join(HERE, 'out', 'stills'), exist_ok=True)
        for s in sys.argv[2:]:
            t = float(s)
            t0 = time.time()
            fr = R.frame(int(t * FPS))
            print(f'{t}s rendered in {time.time() - t0:.2f}s', flush=True)
            Image.fromarray(fr).save(os.path.join(HERE, 'out', 'stills', f'{t:06.1f}.png'))
    elif sys.argv[1] == 'nframes':
        print(NFRAMES)
    elif sys.argv[1] == 'encode':
        encode(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
