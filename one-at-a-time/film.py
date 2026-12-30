"""
film.py: the picture is the score.

A wheel turns 64 times a second (once every four clicks of middle C). Each click is a point of
light placed where the wheel is pointing at that instant, at a radius set by pitch, and left behind
in time. C, E and G click 4, 5 and 6 times a turn, so a major chord is a square, a pentagon and a
hexagon. In tune = straight pillars. Vibrato = pillars that ripple. A beat = the same shapes, slowly.
"""
import numpy as np, pickle, sys, os
import cv2
from numba import njit
from scipy.interpolate import PchipInterpolator
from PIL import Image, ImageDraw, ImageFont
from score import *
cv2.setNumThreads(1)

W, H = 1920, 1080
FPS = 60
CACHE = here('out/film.npz')
GOLD = np.log2((1 + 5 ** .5) / 2)                     # one octave up = one golden ratio smaller


def radius(hz_): return (256.0 / np.asarray(hz_, float)) ** GOLD


# ------------------------------------------------------------------ time -> depth
_vk = [(0, .42), (17, .42), (22, .9), (27.5, 2.2), (28.5, 3.4), (62, 3.4), (66, 1.6), (68, 3.2), (116, 3.6), (120, 2.6), (126, 2.6), (133, 1.0), (140, 1.0), (146, 2.6), (170, 3.4), (172, 4.6),
       (206, 4.6), (214, 3.0), (220, 1.3), (226, .5), (237, .42), (DUR, .42)]
_t = np.arange(0, DUR + .01, .01); _v = PchipInterpolator(*zip(*_vk))(_t)
_Z = np.concatenate([[0], np.cumsum((_v[1:] + _v[:-1]) * .005)])
def Zt(t): return np.interp(t, _t, _Z)


# ------------------------------------------------------------------ colour: one octave of sound = one octave of light
def oklch(L, C, h):
    a, b = C * np.cos(h), C * np.sin(h)
    l = (L + .3963377774 * a + .2158037573 * b) ** 3; m = (L - .1055613458 * a - .0638541728 * b) ** 3; s = (L - .0894841775 * a - 1.2914855480 * b) ** 3
    return np.stack([4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l - .7034186147 * m + 1.7076147010 * s], -1)

def hue_rgb(hz_, sat=1.0):
    """pitch class -> colour. C is amber, G is azure, E is violet; together they add up to white."""
    pc = np.log2(np.asarray(hz_, float) / 256.0) % 1.0
    h = np.radians(66 - 360 * pc)
    c = np.maximum(oklch(.74, .17, h), 0)
    c = c / c.max(-1, keepdims=True)
    w = np.array([1.0, .93, .84])
    return w + (c - w) * np.asarray(sat)[..., None]


# ------------------------------------------------------------------ clicks -> geometry
def build():
    """turns the click log into points, lines and dust (saved to CACHE) and returns the voices one by one"""
    d = pickle.load(open(here('out/log.pkl'), 'rb'))
    V = []; E = []; TH = []; RG = []; DU = []; PL = []; voices = []
    wheel_in = lambda t: np.interp(t, WAKE.t, WAKE.P) / 4
    wheel_fall = lambda t: np.interp(t, FALL.t, FALL.P) / 4
    wheel_out = lambda t: np.interp(t, SLOW.t, SLOW.P) / 4
    wheel_dark = lambda t: np.where(t < 126, 64.0 * (t - 126), np.interp(t, DARK.t, DARK.P - DARK.P[0]) / 2)
    vis_gain = dict(S=1., A=1., T=1., B=1.1, U=1.1, S2=.6, pad=.45, long=1.25, long2=.8, stab=.8, arp=.55, bass=.85, poly4=.5, poly5=.5, poly6=.5,
                    copy0=1.5, copy1=1.35, copy2=1.2, copy3=1.1, copy4=1.0, copy5=.9, copy6=.8, copy7=.7, copy8=.6)
    r5 = {'trio4': 256., 'trio5': 320., 'trio6': 384.}
    vid = 0
    for l in d['log']:
        t, lev, hz_, k, g = l['t'], l['lev'], l['hz'], l['kind'], l['group']
        if k in ('voice', 'solo', 'trio'):
            vid += 1; who = l['who']; tag = who[0] if isinstance(who, tuple) else None; j = who[1] if isinstance(who, tuple) else who
            if k == 'trio':
                pit = np.full(len(t), r5[g]); wh = {'in': wheel_in, 'fall': wheel_fall, 'out': wheel_out}.get(tag, lambda t: np.zeros(len(t)))(t)
                rr = radius(pit) * (1 + (.012 * (j - 1) if tag in ('in', 'fall', 'out') and j else 0) * np.clip((np.log2(np.maximum(hz_, 1)) - 5) / 2, 0, 1)); gain = np.where(hz_ > 30, 1.0 / (1 + .5 * (j > 0)), 1.0)
            elif k == 'solo':
                pit = np.maximum(hz_, 128.); wh = wheel_dark(t); rr = radius(pit) * .8; gain = 1.6
            else:
                pit = hz_; wh = 64.0 * t; rr = radius(pit) * (1 + .010 * (j if np.isscalar(j) else 0)); gain = vis_gain.get(g, 1.)
            if k == 'voice' and len(t) > 2:
                lat = np.round(hz_ * t) / hz_; dl = np.abs(np.gradient(np.log(hz_), t)); sc_ = np.clip(.45 + dl * 1.5, 0, 1)
                wh = 64.0 * lat + sc_ * 64.0 * (t - lat)
            elif tag in ('in', 'fall', 'out') and j:
                n_ = {'trio4': 4, 'trio5': 5, 'trio6': 6}[g]; lat = np.round(wh * n_) / n_; wh = lat + .5 * (wh - lat)
            sat = np.clip((np.log2(np.maximum(hz_, 1)) - 4.1) / 1.5, 0, 1)
            col = hue_rgb(pit, sat)
            th = np.pi / 2 - 2 * np.pi * wh
            x, y = rr * np.cos(th), rr * np.sin(th)
            lv = np.clip(lev, 0, 2.5) * gain
            kindv = {'trio': 0, 'solo': 1}.get(k, 2)
            V.append(np.column_stack([t, x, y, lv, hz_, col, np.full(len(t), kindv)]))
            turn = {'trio4': 4, 'trio5': 5, 'trio6': 6}.get(g) if k == 'trio' else None      # clicks per turn of the wheel
            voices.append((t, x, y, lv, hz_, sat, pit, kindv, 0 if tag in ('roll', 'echo', 'end') else turn or (2 if k == 'solo' else 1)))
            if len(t) > 1:
                dt = np.diff(t); ok = dt < 1.9 / np.maximum(hz_[1:], .4)
                if k == 'trio' and tag not in ('in', 'fall', 'out'): ok[:] = False
                a = np.nonzero(ok)[0]
                E.append(np.column_stack([t[a + 1], x[a], y[a], t[a], x[a + 1], y[a + 1], np.minimum(lv[a], lv[a + 1]), hz_[a + 1], col[a + 1], np.full(len(a), kindv)]))
                # threads: each click tied to the one a full turn of the wheel later
                if tag not in ('roll', 'echo', 'end'):
                    m_ = np.full(len(t), turn) if turn else (np.full(len(t), 2) if k == 'solo' else np.maximum(1, np.round(hz_ / 64)).astype(int))
                    i0 = np.arange(len(t)); i1 = i0 + m_; q = i1 < len(t); i0, i1 = i0[q], i1[q]
                    q = (t[i1] - t[i0]) < 1.5 * m_[i0] / np.maximum(hz_[i1], .4); i0, i1 = i0[q], i1[q]
                    TH.append(np.column_stack([t[i1], x[i0], y[i0], t[i0], x[i1], y[i1], np.minimum(lv[i0], lv[i1]), hz_[i1], col[i1], np.full(len(i0), kindv)]))
        elif k == 'ring':
            RG.append((t[0], {'boom': 3.0, 'kick': 2.45, 'roll': 1.25}[g], float(lev[0]), {'boom': 0, 'kick': 1, 'roll': 2}[g]))
        elif k == 'poly':
            n = int(g[-1]); PL.append((t[0], n, float(lev[0]), float(hz_[0])))
        elif k == 'dust':
            DU.append((t[0], g, float(lev[0]), float(hz_[0])))
    V = np.concatenate(V); V = V[np.argsort(V[:, 0], kind='stable')].astype(np.float64)
    E = np.concatenate(E); E = E[np.argsort(E[:, 0], kind='stable')]
    TH = np.concatenate(TH); TH = TH[np.argsort(TH[:, 0], kind='stable')]
    # dust: every burst of random clicks is a ring of scattered points
    rs = np.random.default_rng(4); D = []
    for t, g, lv, hz_ in DU:
        spec = {'clap': (120, 2.05, .30, .045, (1, .86, .74)), 'hat': (60, 2.55, .22, .03, (.80, .90, 1)), 'tick': (12, 2.5, .3, .01, (.80, .90, 1)), 'crash': (2600, 1.8, 1.5, .9, (1, .95, .88)),
                'mouth': (1, 1.9, .0, 0, (1, .93, .82)), 'rain': (1, 1.3, .9, 0, (.92, .95, 1))}[g]
        n, r0, sp, dur, c = spec
        if g == 'mouth':
            a = np.pi / 2 - 2 * np.pi * (t / BAR % 1); rr = np.array([1.9]); a = np.array([a]); tt_ = np.array([t])
        elif g == 'rain':
            a = rs.random(1) * 6.283; rr = .35 + 2.2 * np.sqrt(rs.random(1)); tt_ = np.array([t])
        else:
            a = rs.random(n) * 6.283; rr = r0 + sp * rs.standard_normal(n) * (.5 if g != 'crash' else .45); tt_ = t + dur * rs.exponential(.35, n)
        lv_ = lv * (1 if n == 1 else (.35 + rs.random(n) * .9))
        D.append(np.column_stack([tt_, rr * np.cos(a), rr * np.sin(a), np.broadcast_to(lv_, (len(a),)), np.repeat(np.array(c)[None], len(a), 0), np.full(len(a), {'mouth': 1, 'rain': 2}.get(g, 0))]))
    D = np.concatenate(D); D = D[np.argsort(D[:, 0])]
    RG = np.array(sorted(RG)); PL = np.array(sorted(PL))
    np.savez(CACHE, V=V, E=E, T=TH, D=D, R=RG, P=PL)
    print('points', len(V), 'edges', len(E), 'dust', len(D), 'rings', len(RG), 'beats', len(PL))
    return voices


# ------------------------------------------------------------------ light
@njit(cache=True, fastmath=True)
def splat(b0, b1, b2, b3, sx, sy, sg, cr, cg, cb):
    """additive soft dots; the big ones go into smaller buffers"""
    for i in range(len(sx)):
        s = sg[i]
        if s <= 0: continue
        if s < 2.2: buf = b0; q = 1.0
        elif s < 5: buf = b1; q = .5
        elif s < 12: buf = b2; q = .25
        else: buf = b3; q = .125
        x = sx[i] * q; y = sy[i] * q; s = min(s * q, 12.0)
        h, w = buf.shape[0], buf.shape[1]
        r = int(s * 2.6) + 1
        x0 = int(np.floor(x)) - r; x1 = x0 + 2 * r + 1; y0 = int(np.floor(y)) - r; y1 = y0 + 2 * r + 1
        if x1 < 0 or y1 < 0 or x0 >= w or y0 >= h: continue
        k = -.5 / (s * s)
        for yy in range(max(0, y0), min(h, y1 + 1)):
            dy = yy + .5 - y; ey = dy * dy
            for xx in range(max(0, x0), min(w, x1 + 1)):
                dx = xx + .5 - x; v = np.exp((dx * dx + ey) * k)
                buf[yy, xx, 0] += v * cr[i]; buf[yy, xx, 1] += v * cg[i]; buf[yy, xx, 2] += v * cb[i]


@njit(cache=True, fastmath=True)
def wires(buf, X0, Y0, Z0, X1, Y1, Z1, f, cx, cy, cr, cg, cb, near, fogk):
    """additive hairlines in perspective, thinner than a pixel when they are far"""
    h, w = buf.shape[0], buf.shape[1]
    for i in range(len(X0)):
        a0, b0, c0, a1, b1, c1 = X0[i], Y0[i], Z0[i], X1[i], Y1[i], Z1[i]
        if c0 < near and c1 < near: continue
        if c0 < near:
            u = (near - c0) / (c1 - c0); a0 += (a1 - a0) * u; b0 += (b1 - b0) * u; c0 = near
        elif c1 < near:
            u = (near - c1) / (c0 - c1); a1 += (a0 - a1) * u; b1 += (b0 - b1) * u; c1 = near
        x0 = cx + f * a0 / c0; y0 = cy - f * b0 / c0; x1 = cx + f * a1 / c1; y1 = cy - f * b1 / c1
        dx = x1 - x0; dy = y1 - y0; L = max(abs(dx), abs(dy))
        if L < .5: L = .5
        # clip to the screen
        t0 = 0.0; t1 = 1.0; ok = True
        for p, q in ((-dx, x0), (dx, w - 1 - x0), (-dy, y0), (dy, h - 1 - y0)):
            if p == 0:
                if q < 0: ok = False
            else:
                r = q / p
                if p < 0: t0 = max(t0, r)
                else: t1 = min(t1, r)
        if not ok or t0 >= t1: continue
        n = int((t1 - t0) * L) + 1
        if n > 4000: continue
        ln = np.sqrt(dx * dx + dy * dy); g = ln / L
        for k in range(n):
            u = t0 + (t1 - t0) * (k + .5) / n
            x = x0 + dx * u; y = y0 + dy * u
            iz = (1 - u) / c0 + u / c1
            amp = g * min(1.0, iz * fogk)
            xi = int(np.floor(x - .5)); yi = int(np.floor(y - .5)); fx = x - .5 - xi; fy = y - .5 - yi
            for ox in (0, 1):
                for oy in (0, 1):
                    xx = xi + ox; yy = yi + oy
                    if 0 <= xx < w and 0 <= yy < h:
                        v = amp * (fx if ox else 1 - fx) * (fy if oy else 1 - fy)
                        buf[yy, xx, 0] += v * cr[i]; buf[yy, xx, 1] += v * cg[i]; buf[yy, xx, 2] += v * cb[i]


@njit(cache=True, fastmath=True)
def grade(hdr, out, expo, seed, vig):
    """film curve, a little vignette, dither so the dark doesn't band"""
    h, w = hdr.shape[0], hdr.shape[1]
    s = np.uint32(seed * 7919 + 13)
    for y in range(h):
        vy = ((y + .5) / h - .5) ** 2
        for x in range(w):
            r2 = vy + ((x + .5) / w - .5) ** 2 * 1.1
            g = expo * (1 - vig * r2 * 1.6)
            a = hdr[y, x, 0] * g; b = hdr[y, x, 1] * g; c = hdr[y, x, 2] * g
            m = max(a, max(b, c))
            if m > .8:                                   # hot cores go white instead of clipping one channel
                q = (m - .8) / (m + 2.4); a += (m - a) * q; b += (m - b) * q; c += (m - c) * q
            for k in range(3):
                v = a if k == 0 else (b if k == 1 else c)
                v = v * (2.51 * v + .03) / (v * (2.43 * v + .59) + .14)
                v = min(1.0, max(0.0, v)) ** (1 / 2.2)
                s ^= np.uint32(s << np.uint32(13)); s ^= np.uint32(s >> np.uint32(17)); s ^= np.uint32(s << np.uint32(5))
                n1 = (s & np.uint32(0xffff)) / 65536.0
                out[y, x, k] = np.uint8(min(255.0, max(0.0, v * 255.0 + .5 + (n1 - .5) * .9)))


# ------------------------------------------------------------------ words
_fonts = {}
def word_img(w, size, wght=300):
    key = (w, size, wght)
    if key not in _fonts:
        f = ImageFont.truetype(here('fonts/Jost.ttf'), size); f.set_variation_by_axes([wght])
        l, t, r, b = f.getbbox(w, anchor='ls'); pad = 6
        im = Image.new('L', (r - l + 2 * pad, int(size * 1.5)), 0)
        ImageDraw.Draw(im).text((pad - l, int(size * 1.02)), w, font=f, fill=255, anchor='ls')
        _fonts[key] = np.asarray(im, np.float32) / 255
    return _fonts[key]


def draw_word(buf, w, cx, cy, size, amp, col=(1, .95, .88), wght=300, shade=0.):
    size = int(round(size))
    if size < 6 or amp < .003: return
    im = word_img(w, size, wght); h, wd = im.shape
    x = int(round(cx - wd / 2)); y = int(round(cy - size * .78))
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(buf.shape[1], x + wd), min(buf.shape[0], y + h)
    if x1 <= x0 or y1 <= y0: return
    if shade > 0:
        X0, X1 = max(0, int(cx - wd * .95)), min(buf.shape[1], int(cx + wd * .95)); Y0, Y1 = max(0, int(cy - size * 1.0)), min(buf.shape[0], int(cy + size * 1.0))
        gx = np.exp(-(((np.arange(X0, X1) - cx) / (wd * .46)) ** 4)); gy = np.exp(-(((np.arange(Y0, Y1) - cy) / (size * .55)) ** 4))
        buf[Y0:Y1, X0:X1] *= (1 - shade * np.outer(gy, gx))[..., None].astype(np.float32)
    a = im[y0 - y:y1 - y, x0 - x:x1 - x, None] * amp
    buf[y0:y1, x0:x1] += a * np.array(col, np.float32)


# ------------------------------------------------------------------ camera: (t, yaw, pitch, distance, look-along, fov, roll, ox, oy)
CAM = np.array([
    #  t     yaw  pit  dist   lz   fov  roll   ox    oy
    (0.0,     0,   0,  3.60,  0.0,  46,   0,  0,    0),
    (14.0,    0,   0,  3.15,  0.0,  46,   0,  0,    0),
    (20.0,    0,   0,  2.90,  0.0,  46,   0,  0,    0),
    (26.5,    0,   0,  2.45,  0.0,  47,   3,  0,    0),
    (28.0,    0,   0,  2.25,  0.0,  50,   5,  0,    0),
    (29.6,   -3,   1,  1.70, -0.2,  66,   9,  0,    0),
    (31.0,  -46,   9,  5.80, -3.8,  58,   6,  0,    0),
    (32.9, -156,  11, 16.00,-20.0,  47,   0,  0,  -.6),
    (33.8, -163,  10, 15.50,-22.6,  45,   0,  0,  -.8),
    (35.0, -112,   9,  8.00, -9.5,  47,   0,  0,  -.2),
    (36.4,  -36,   7,  3.60, -1.0,  46,  -1,  0,    0),
    (41.0,  -27,   6,  3.10, -0.9,  46,  -1,  0,    0),
    (47.0,  -20,   5,  2.90, -0.8,  50,  -1,  0,    0),
    (50.0,   -8,   3,  2.20, -0.9,  62,   0,  0,    0),
    (54.0,    7,  -4,  1.85, -1.0,  68,   6,  0,    0),
    (58.0,   -7,  -5,  1.65, -1.0,  72,  12,  0,    0),
    (62.0,   -3,   0,  1.95, -0.5,  66,  12,  0,    0),
    (65.5,    0,   0,  2.75,  0.0,  52,   5,  0,    0),
    (68.0,    0,   0,  3.60,  0.0,  52,   0,  0,    0),
    (70.5,   -3,   2,  4.55,  0.0,  56,   0,  0,    0),
    (76.0,  -18,   7,  4.90, -1.0,  58,   6,  0,    0),
    (83.0,  -26,  11,  5.20, -2.2,  58,  14,  0,    0),
    (85.0,  -16,   6,  4.20, -2.0,  60,  17,  0,    0),
    (92.0,   20,  12,  4.90, -2.6,  60,  28,  0,    0),
    (99.2,    4,   3,  3.60, -1.0,  62,  38,  0,    0),
    (101.0,  -5,  -3,  2.30, -1.0,  74,  42,  0,    0),
    (108.0, -10,  -6,  2.00, -1.0,  78,  54,  0,    0),
    (114.0,   0,   0,  2.40,  0.0,  70,  60,  0,    0),
    (119.6, -14,   4,  3.00, -0.4,  46,   0,  0,    0),
    (125.4, -17,   4,  2.80, -0.4,  46,   0,  0,    0),
    (128.6, -62,   7,  3.30, -1.4,  46,   0,  0,    0),
    (133.0, -72,   6,  3.60, -1.5,  46,   0,  0,    0),
    (138.0, -40,   8,  4.60, -1.0,  48,  -2,  0,    0),
    (143.0,  -30,  12,  5.40, -1.8,  50,  -3,  0,    0),
    (150.0,  -46,  15,  7.00, -3.3,  50,  -2,  0,    0),
    (157.0,  -52,  14,  7.40, -3.8,  50,   2,  0,    0),
    (163.0,  -34,  10,  5.60, -2.4,  52,   9,  0,    0),
    (167.0,  -14,   5,  3.90, -1.0,  54,  18,  0,    0),
    (170.5,   -2,   1,  2.70,  0.0,  58,  26,  0,    0),
    (172.0,   0,   0,  2.20,  0.0,  66,  30,  0,    0),
    (174.0,   0,   0,  2.90,  0.0,  74,  40,  0,    0),
    (181.0, -13,   7,  2.90, -1.5,  76,  76,  0,    0),
    (189.0,  14,  -6,  2.15, -1.0,  80, 118,  0,    0),
    (197.0, -10,   8,  2.70, -1.5,  78, 160,  0,    0),
    (203.5,   0,   0,  2.35, -0.5,  80, 196,  0,    0),
    (206.0,   0,   0,  2.70,  0.0,  72, 210,  0,    0),
    (208.6, -27,  13,  5.70, -3.0,  56, 226,  0,    0),
    (212.0, -22,  10,  5.20, -2.0,  52, 248,  0,    0),
    (215.0,  -6,   3,  3.80, -0.4,  48, 300,  0,    0),
    (219.0,   0,   0,  3.15,  0.0,  46, 354,  0,    0),
    (222.0,   0,   0,  3.15,  0.0,  46, 360,  0,    0),
    (254.0,   0,   0,  3.60,  0.0,  46, 360,  0,    0)], float)
_ct = np.arange(0, DUR + 1 / 60, 1 / 60); _cc = PchipInterpolator(CAM[:, 0], CAM[:, 1:])(np.clip(_ct, 0, DUR))
_g = np.exp(-.5 * (np.arange(-90, 91) / 24.0) ** 2); _g /= _g.sum()          # a heavy camera: no corners in its path
_cc = np.stack([np.convolve(np.pad(_cc[:, i], 90, mode='edge'), _g, 'valid') for i in range(_cc.shape[1])], 1)
def _cam(t): return np.array([np.interp(t, _ct, _cc[:, i]) for i in range(_cc.shape[1])])


def camera(t):
    yaw, pit, dist, lz, fov, roll, ox, oy = _cam(np.clip(t, 0, DUR))
    R = data()['R']                                                # the beat nudges the camera, the big hits shake it
    i = np.searchsorted(R[:, 0], t + 1e-6)
    for rt, r0, lv, kd in R[max(0, i - 6):i]:
        age = t - rt
        if kd == 1: dist *= 1 - .030 * lv * np.exp(-age / .11)
        if kd == 0:
            q = .035 * lv * np.exp(-age / .28); ox += q * np.sin(age * 71); oy += q * np.sin(age * 83 + 1); dist *= 1 - .05 * lv * np.exp(-age / .3)
    yaw, pit, roll = np.radians([yaw, pit, roll])
    tgt = np.array([ox, oy, lz])                                    # relative to the "now" plane
    pos = tgt + dist * np.array([np.sin(yaw) * np.cos(pit), np.sin(pit), np.cos(yaw) * np.cos(pit)])
    f = (tgt - pos) / dist
    r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    r, u = r * np.cos(roll) + u * np.sin(roll), u * np.cos(roll) - r * np.sin(roll)
    return pos, np.stack([r, u, f]), fov


DATA = None
def data():
    global DATA
    if DATA is None:
        z = np.load(CACHE); DATA = {k: z[k] for k in z.files}
        DATA['Vz'] = Zt(DATA['V'][:, 0]); DATA['Ez'] = Zt(DATA['E'][:, 0]); DATA['Ez0'] = Zt(DATA['E'][:, 3]); DATA['Dz'] = Zt(DATA['D'][:, 0]); DATA['Tz'] = Zt(DATA['T'][:, 0]); DATA['Tz0'] = Zt(DATA['T'][:, 3])
        DATA['win'] = pickle.load(open(here('out/words_in.pkl'), 'rb')); DATA['wout'] = pickle.load(open(here('out/words_out.pkl'), 'rb'))
    return DATA


def kf(t, pts):
    x, y = zip(*pts); return float(np.interp(t, x, y))


def slow_r(n, t):
    base = radius(np.array([256., 320., 384.]))[(np.asarray(n) - 4).astype(int)]
    big = 2.16 - .22 * (np.asarray(n) - 4)
    u = np.clip((np.asarray(t) - 67.9) / 2.2, 0, 1); u = u * u * (3 - 2 * u)
    return base + (big - base) * u


def squeeze(t):
    """the canon pulls everything in toward the axis, and the drop lets go"""
    if t < 150: return 1.0
    if t < 172: return 1.0 - .72 * ((t - 150) / 22) ** 2.2
    return 1.0 - .72 * np.exp(-(t - 172) / .16)


def frame(t, w=W, h=H, bufs=None):
    d = data(); s = h / 1080.
    if bufs is None: bufs = new_bufs(w, h)
    if t >= T_END - 1e-6: return finale(t, w, h, bufs)
    for b in bufs[0]: b[:] = 0
    b0, b1, b2, b3 = bufs[0]
    pos, M, fov = camera(t); f = .5 * h / np.tan(np.radians(fov) / 2); cx, cy = w / 2, h / 2
    Zn = Zt(t); sq = squeeze(t)
    win = kf(t, [(0, 6), (20, 9), (28, 27), (29.9, 28), (30, 34), (35.5, 34), (37, 14), (48, 14), (62, 12), (68, 12), (116, 12), (126, 16), (140, 16), (160, 14), (172, 9), (206, 10), (214, 14), (220, 9), (240, 6)])
    fog = kf(t, [(0, 3.2), (17, 3.2), (24, 2.8), (28, 5.0), (30, 5.0), (32, 40), (34.6, 40), (36.2, 4.5), (47, 4.2), (68, 3.4), (116, 4), (126, 5), (140, 5), (172, 2.6), (206, 3.6), (214, 4), (222, 3), (DUR, 3)])
    def proj(x, y, z):
        X = x * sq - pos[0]; Y = y * sq - pos[1]; Q = z - Zn - pos[2]
        return M[0, 0] * X + M[0, 1] * Y + M[0, 2] * Q, M[1, 0] * X + M[1, 1] * Y + M[1, 2] * Q, M[2, 0] * X + M[2, 1] * Y + M[2, 2] * Q
    V, E, D = d['V'], d['E'], d['D']
    # ---- edges: from each click to the next
    a, b = np.searchsorted(E[:, 0], [t - win, t + 1e-6])
    if b > a:
        e = E[a:b]; age = t - e[:, 0]; hz_ = e[:, 7]; kind = e[:, 11]
        fast = np.clip((np.log2(np.maximum(hz_, 1)) - 3.5) / 3, 0, 1)
        g = e[:, 6] * (np.exp(-age / .16) * (1 - fast) * 1.1 + np.exp(-age / .07) * fast * 14. / np.maximum(hz_, 16) * 3.0 + np.exp(-age / fog) * fast * 1.5 / np.maximum(hz_, 60) ** .75)
        g = g * kf(t, [(0, .30), (18, .30), (28, .8), (31, .22), (47, .25), (50, .5), (68, .5), (116, 1.0), (140, .5), (172, .5), (206, .5), (220, .35), (DUR, .35)])
        x0, y0, z0 = proj(e[:, 1], e[:, 2], d['Ez0'][a:b]); x1, y1, z1 = proj(e[:, 4], e[:, 5], d['Ez'][a:b])
        m = (g > 1.2e-3) & ((z0 > .05) | (z1 > .05))
        c = e[:, 8:11] * g[:, None]
        wires(b0, x0[m], y0[m], z0[m], x1[m], y1[m], z1[m], f, cx, cy, c[m, 0], c[m, 1], c[m, 2], .05, 2.6)
    # ---- threads: the same corner, turn after turn, becomes a pillar
    T = d['T']; a, b = np.searchsorted(T[:, 0], [t - win, t + 1e-6])
    if b > a:
        e = T[a:b]; age = t - e[:, 0]; hz_ = e[:, 7]
        fast = np.clip((np.log2(np.maximum(hz_, 1)) - 4.0) / 2.5, 0, 1)
        g = e[:, 6] * fast * (np.exp(-age / fog) * .20 + np.exp(-age / .25) * .30) * (4 / np.maximum(hz_ / 64, 4)) ** .5 * kf(t, [(0, 1), (28, 1.0), (30, 1.5), (47, 1.5), (50, 1.1), (68, 1.0), (DUR, 1.0)])
        x0, y0, z0 = proj(e[:, 1], e[:, 2], d['Tz0'][a:b]); x1, y1, z1 = proj(e[:, 4], e[:, 5], d['Tz'][a:b])
        m = (g > 2e-3) & ((z0 > .08) | (z1 > .08)); c = e[:, 8:11] * g[:, None]
        wires(b0, x0[m], y0[m], z0[m], x1[m], y1[m], z1[m], f, cx, cy, c[m, 0], c[m, 1], c[m, 2], .08, 4.5)
    # ---- points: the clicks themselves
    a, b = np.searchsorted(V[:, 0], [t - win, t + 1e-6])
    if b > a:
        v = V[a:b]; age = t - v[:, 0]; hz_ = v[:, 4]; kind = v[:, 8]
        x, y, z = proj(v[:, 1], v[:, 2], d['Vz'][a:b])
        fast = np.clip((np.log2(np.maximum(hz_, 1)) - 3.5) / 3, 0, 1)
        fl = np.exp(-age / (.11 + .10 * (1 - fast))); mid = np.clip((np.log2(np.maximum(hz_, 1)) - 2.6) / 1.4, 0, 1) * (1 - np.clip((np.log2(np.maximum(hz_, 1)) - 5) / 1.5, 0, 1)) * (kind == 0)
        solo = kind == 1
        e_fl = fl * (2.6 * (1 - fast) + fast * 34. / np.maximum(hz_, 16)) * (1 - .55 * mid) + mid * .55 * np.exp(-age / .45) * 1.5
        tail = np.exp(-age / fog)
        mem = kf(t, [(30.5, 1), (32.2, 7), (34.4, 7), (35.6, 1)])
        e_tl = tail * ((1 - fast) * .20 * mem + fast * 30. / np.maximum(hz_, 40) * .55)
        amp = v[:, 3] * (e_fl + e_tl)
        amp = np.where(solo, amp * 1.8, amp)
        size = (.0052 + .012 * fl * (1 - fast) + .0035 * fl * fast + .0035 * (mem - 1) / 6 * (1 - fast)) * np.where(solo, 1.5, 1.0) * np.where(kind == 0, 1.25, 1.0)
        sg = size * f / np.maximum(z, .05); smin = .62 * s
        k = np.minimum(1, (sg / smin)) ** 1.35; sg = np.maximum(sg, smin)
        nearf = np.clip((z - .10) / .35, 0, 1)
        amp = amp * k * nearf
        m = (z > .10) & (amp > 2e-3)
        c = v[:, 5:8] * amp[:, None]
        splat(b0, b1, b2, b3, cx + f * x[m] / z[m], cy - f * y[m] / z[m], sg[m], c[m, 0], c[m, 1], c[m, 2])
        # a halo on clicks you can still count
        hal = m & (hz_ < 30) & (fl > .02)
        if hal.any():
            q = fl[hal] * v[hal, 3] * np.clip(4.5 / hz_[hal], 0, 1) ** 1.4          # the glow calms down as the clicks speed up
            splat(b0, b1, b2, b3, cx + f * x[hal] / z[hal], cy - f * y[hal] / z[hal], np.full(hal.sum(), .09) * f / z[hal], *(v[hal, 5 + i] * q * .20 for i in range(3)))
    # ---- dust: clicks with no pattern
    a, b = np.searchsorted(D[:, 0], [t - min(win, 7), t + 1e-6])
    if b > a:
        v = D[a:b]; age = t - v[:, 0]; x, y, z = proj(v[:, 1], v[:, 2], d['Dz'][a:b]); kd = v[:, 7]
        fl = np.exp(-age / np.where(kd == 0, .09, .16)); amp = v[:, 3] * (fl * np.where(kd == 0, .9, 2.2) + .16 * np.exp(-age / 1.6))
        sg = np.where(kd == 0, .0042, .010 + .01 * fl) * f / np.maximum(z, .05); smin = .6 * s; k = np.minimum(1, sg / smin) ** 1.3; sg = np.maximum(sg, smin)
        amp = amp * k * np.clip((z - .15) / .4, 0, 1); m = (z > .15) & (amp > 2e-3); c = v[:, 4:7] * amp[:, None]
        splat(b0, b1, b2, b3, cx + f * x[m] / z[m], cy - f * y[m] / z[m], sg[m], c[m, 0], c[m, 1], c[m, 2])
        r = kd == 2                                                                         # rain leaves rings
        for i in np.nonzero(r & (age < 1.6))[0]:
            rr = .02 + .34 * (1 - np.exp(-age[i] / .5)); th = np.linspace(0, 2 * np.pi, 49)
            X, Y, Q = proj(v[i, 1] + rr * np.cos(th), v[i, 2] + rr * np.sin(th), np.full(49, d['Dz'][a + i]))
            g = np.full(48, v[i, 3] * .30 * np.exp(-age[i] / .45)); wires(b0, X[:-1], Y[:-1], Q[:-1], X[1:], Y[1:], Q[1:], f, cx, cy, g, g, g, .1, 3.)
    # ---- rings: the kick is one click too, and it hits everything at once
    R = d['R']; a, b = np.searchsorted(R[:, 0], [t - 6, t + 1e-6])
    th = np.linspace(0, 2 * np.pi, 181); ct, st = np.cos(th), np.sin(th)
    for rt, r0, lv, kd in R[a:b]:
        age = t - rt; q = {0: 1.6, 1: .5, 2: .6}[int(kd)]
        rr = r0 * (1 + (.55 * (1 - np.exp(-age / .5)) if kd == 0 else .05 * (1 - np.exp(-age / .1))))
        g = lv * (np.exp(-age / (.5 if kd == 0 else .12)) * q + .085 * np.exp(-age / 1.7) * (kd > 0))
        if g < .003: continue
        X, Y, Q = proj(rr * ct, rr * st, np.full(181, Zt(rt))); gg = np.full(180, g)
        wires(b0, X[:-1], Y[:-1], Q[:-1], X[1:], Y[1:], Q[1:], f, cx, cy, gg, gg * .93, gg * .84, .1, 3.)
    # ---- the slow wheel: the same square, pentagon and hexagon, one corner at a time
    P = d['P']; a, b = np.searchsorted(P[:, 0], [t - 4.0, t + 1e-6])
    if b > a:
        p = P[a:b]; age = t - p[:, 0]; n = p[:, 1]; rr = slow_r(n, p[:, 0])
        ang = np.pi / 2 - 2 * np.pi * (p[:, 0] / BAR % 1); x, y, z = proj(rr * np.cos(ang), rr * np.sin(ang), Zt(p[:, 0]))
        col = hue_rgb(np.array([256., 320., 384.])[(n - 4).astype(int)], np.full(len(p), .9)); fl = np.exp(-age / .20)
        amp = p[:, 2] * (2.4 * fl + .22 * np.exp(-age / 1.4)); m = (z > .12); sg = np.maximum((.016 + .016 * fl) * f / np.maximum(z, .05), .7 * s)
        c = col * amp[:, None]; splat(b0, b1, b2, b3, cx + f * x[m] / z[m], cy - f * y[m] / z[m], sg[m], c[m, 0], c[m, 1], c[m, 2])
        c = col * (p[:, 2] * fl * .22)[:, None]; splat(b0, b1, b2, b3, cx + f * x[m] / z[m], cy - f * y[m] / z[m], .10 * f / z[m], c[m, 0], c[m, 1], c[m, 2])
        ang0 = ang + 2 * np.pi / n; z0t = p[:, 0] - BAR / n; first = z0t < 68 - .3
        rr0 = slow_r(n, z0t); X0, Y0, Q0 = proj(rr0 * np.cos(ang0), rr0 * np.sin(ang0), Zt(z0t)); g = p[:, 2] * (.62 * np.exp(-age / .34) + kf(t, [(68, .40), (75, .40), (78, .16), (DUR, .16)]) * np.exp(-(age / 1.9) ** 2)) * (~first); c = col * g[:, None]
        wires(b0, X0, Y0, Q0, x, y, z, f, cx, cy, c[:, 0], c[:, 1], c[:, 2], .1, 3.)
    # ---- words
    words(b0, t, s, cx, cy, f, proj, d)
    # ---- glow
    b2 += cv2.resize(b3, (b2.shape[1], b2.shape[0]), interpolation=cv2.INTER_LINEAR)
    b1 += cv2.resize(b2, (b1.shape[1], b1.shape[0]), interpolation=cv2.INTER_LINEAR)
    b0 += cv2.resize(b1, (w, h), interpolation=cv2.INTER_LINEAR)
    d1 = cv2.resize(b0, (w // 2, h // 2), interpolation=cv2.INTER_AREA); d2 = cv2.resize(d1, (w // 4, h // 4), interpolation=cv2.INTER_AREA); d3 = cv2.resize(d2, (w // 8, h // 8), interpolation=cv2.INTER_AREA); d4 = cv2.resize(d3, (w // 16, h // 16), interpolation=cv2.INTER_AREA)
    g2 = cv2.GaussianBlur(d2, (0, 0), 1.6 * 1.6); g3 = cv2.GaussianBlur(d3, (0, 0), 2.4 * 1.5); g4 = cv2.GaussianBlur(d4, (0, 0), 5.0)
    gl = g4 * .34; gl = cv2.resize(gl, (w // 8, h // 8), interpolation=cv2.INTER_LINEAR) + g3 * .30; gl = cv2.resize(gl, (w // 4, h // 4), interpolation=cv2.INTER_LINEAR) + g2 * .26
    b0 += cv2.resize(gl, (w, h), interpolation=cv2.INTER_LINEAR)
    grade(b0, bufs[1], kf(t, [(0, 1.08), (28, 1.0), (30, 1.05), (32, 1.5), (35.5, 1.5), (37, 1.2), (48, 1.05), (66, 1.0), (69, 1.35), (75.5, 1.35), (77, 1.08), (116, 1.08), (120, 1.0), (171.9, 1.0), (172, 1.25), (205, 1.25), (208, 1.05), (DUR, 1.05)]), 1, .55)
    return bufs[1]


# ------------------------------------------------------------------ the last click: everything, at the same time
def squash(r): return r ** .72


def whole(bufs, t, w, h, turn, spread=1.0):
    d = data(); V, E, D = d['V'], d['E'], d['D']; s = h / 1080.
    b0, b1, b2, b3 = bufs[0]
    if 'fx' not in d:
        for k, A, cols in (('f', V, (1, 2)), ('fa', E, (1, 2)), ('fb', E, (4, 5)), ('fd', D, (1, 2))):
            x, y = A[:, cols[0]], A[:, cols[1]]; r = np.hypot(x, y); q = squash(np.maximum(r, 1e-6)) / np.maximum(r, 1e-6); d[k + 'x'], d[k + 'y'] = x * q, y * q
        d['vm'] = V[:, 0] < 239; d['em'] = (E[:, 0] < 239) & (np.arange(len(E)) % 2 == 0)
    c_, s_ = np.cos(turn), np.sin(turn); x0, x1 = .05 * w, .95 * w; cx = w / 2; cy = h * .452; R = h * .178 * spread
    X = lambda q: cx + (x0 + (x1 - x0) * q / 239.0 - cx) * spread
    Y = lambda k, m=slice(None): cy - (d[k + 'y'][m] * c_ + d[k + 'x'][m] * s_) * R
    v = V[d['vm']]; hz_ = v[:, 4]
    loud_ = np.interp(v[:, 0], [0, 28, 34, 160, 171, 173, 206, 210, 240], [1, .85, 1, 1, .8, .55, .55, .8, 1])
    amp = v[:, 3] * np.minimum(1, 18 / np.maximum(hz_, 1) ** .72) * .47 * loud_; c = v[:, 5:8] * amp[:, None]
    splat(b0, b1, b2, b3, X(v[:, 0]), Y('f', d['vm']), np.where(hz_ < 30, 1.5, .62) * s, c[:, 0], c[:, 1], c[:, 2])
    e = E[d['em']]; g = e[:, 6] * np.minimum(1, 3.0 / np.maximum(e[:, 7], 1) ** .95) * .095; c = e[:, 8:11] * g[:, None]; one = np.ones(len(e))
    wires(b0, X(e[:, 3]), -Y('fa', d['em']), one, X(e[:, 0]), -Y('fb', d['em']), one, 1.0, 0.0, 0.0, c[:, 0], c[:, 1], c[:, 2], .01, 9.)
    c = D[:, 4:7] * (D[:, 3] * .075)[:, None]
    splat(b0, b1, b2, b3, X(D[:, 0]), Y('fd'), np.full(len(D), .62 * s), c[:, 0], c[:, 1], c[:, 2])
    for rt, r0, lv, kd in d['R']:
        if kd == 0 or rt > 239: continue
        q = squash(r0) * R; g = np.array([lv * .024]); wires(b0, np.array([X(rt)]), np.array([-(cy - q)]), np.ones(1), np.array([X(rt)]), np.array([-(cy + q)]), np.ones(1), 1., 0., 0., g, g * .93, g * .84, .01, 9.)


def finale(t, w, h, bufs):
    s = h / 1080.; age = t - T_END; b0, b1, b2, b3 = bufs[0]
    for b in bufs[0]: b[:] = 0
    up = np.exp(-age / .16); fade = np.interp(t, [240, 247.2, 250.6], [1, 1, 0]) ** 1.6
    if fade > 0:
        whole(bufs, t, w, h, np.radians(-5.2 * age), 1.0 + .012 * age)
        b0 += cv2.resize(b1, (w, h), interpolation=cv2.INTER_LINEAR)
        d1 = cv2.resize(b0, (w // 4, h // 4), interpolation=cv2.INTER_AREA); g1 = cv2.GaussianBlur(d1, (0, 0), 2.5); d2 = cv2.resize(d1, (w // 16, h // 16), interpolation=cv2.INTER_AREA); g2 = cv2.GaussianBlur(d2, (0, 0), 4.5)
        b0 += cv2.resize(g1, (w, h), interpolation=cv2.INTER_LINEAR) * (.34 + .8 * up) + cv2.resize(g2, (w, h), interpolation=cv2.INTER_CUBIC) * (.34 + 1.6 * up)
        b0 *= (1.0 + 1.5 * up) * fade
        a = np.interp(t, [240, 247.6, 250.2], [1, 1, 0])
        draw_word(b0, 'all at once', w / 2, h * .938, 60 * s, a * (1.0 + 1.0 * np.exp(-age / .3)))
    c = np.interp(t, [251.0, 252.0, 254.6, 255.7], [0, 1, 1, 0])
    if c > 0:
        n = sum(pickle.load(open(here('out/log.pkl'), 'rb'))['count'].values()) if 'n' not in DATA else DATA['n']; DATA['n'] = n
        draw_word(b0, 'one at a time', w / 2, h * .49, 66 * s, c * .95); draw_word(b0, f'{n:,} clicks', w / 2, h * .565, 27 * s, c * .50, wght=350); draw_word(b0, 'Claude, December 2026', w / 2, h * .61, 27 * s, c * .50, wght=350)
    grade(b0, bufs[1], 1.0, 1, .25)
    return bufs[1]


def new_bufs(w, h):
    return ([np.zeros((h, w, 3), np.float32), np.zeros((h // 2, w // 2, 3), np.float32), np.zeros((h // 4, w // 4, 3), np.float32), np.zeros((h // 8, w // 8, 3), np.float32)], np.zeros((h, w, 3), np.uint8))


# sung words, one at a time, hung in the air where they were sung
SUNG = []
def _sung():
    q = [(bar(18), ['one'], [2.3]), (bar(20), ['one', 'at'], [1., 1.5]), (bar(22), ['one', 'at', 'a'], [1, .5, 1.3])]
    P4 = [1., .5, .5, 1.86]
    q += [(bar(24), ['one', 'at', 'a', 'time'], P4), (bar(26), ['out', 'of', 'the', 'dark'], P4), (bar(28), ['into', None, 'a', 'line'], P4), (bar(30), ['into', None, 'a', 'song'], [1., .5, .5, 3.2])]
    q += [(120., ['one', 'at', 'a', 'time'], [1., .5, .5, 1.75]), (124., ['back', 'to', 'the', 'dark'], [1., .5, .5, 4.5])]
    for t, ws, ds in q:
        for w, dd in zip(ws, ds):
            if w: SUNG.append((t, w, dd))
            t += dd
_sung()


def words(buf, t, s, cx, cy, f, proj, d):
    # spoken in clicks
    for lst, lo, hi in ((d['win'], 0, 26), (d['wout'], 215, 240)):
        if lo <= t < hi:
            i = np.searchsorted([x[0] for x in lst], t + 1e-6) - 1
            if i >= 0 and lst[i][1]:
                w = lst[i][1]; age = t - lst[i][0]
                amp = .34 + 1.0 * np.exp(-age / .16)
                amp *= np.exp(-max(0, age - .75) / .22)
                if lo == 0: amp *= np.interp(t, [0, 21.0, 22.4], [1, 1, 0])
                draw_word(buf, w, cx, cy + 4 * s, 92 * s, amp * .95)
    # the canon: always the words of the newest, fastest copy
    if 140 <= t < 172:
        k = int(np.floor(np.log2(32 / max(172 - t, .02)) + 1e-9)); dd = 2.0 / 2 ** k; i = int((t - 140) / dd + 1e-6); w = ('one', 'at', 'a', 'time')[i % 4]; age = t - 140 - i * dd
        X, Y, Q = proj(np.array([0.]), np.array([0.]), np.array([Zt(t)])); env = min(1, age / .05 + .4) * (.55 + .55 * np.exp(-age / .3)) * np.exp(-max(0, age - dd * .85) / .12)
        draw_word(buf, w, cx + f * X[0] / Q[0], cy - f * Y[0] / Q[0], np.clip(.26 * f / Q[0], 60 * s, 120 * s), env * 1.1, shade=.78)
    for t0, w, dd in SUNG:
        age = t - t0
        if 0 <= age < dd + 1.6:
            X, Y, Q = proj(np.array([0.]), np.array([0.]), np.array([Zt(max(t0, min(t, t0 + dd * .72)))]))
            if Q[0] < .2: continue
            env = min(1, age / .07) * (np.exp(-max(0, age - dd * .9) / .30)) * (.62 + .5 * np.exp(-age / .3))
            draw_word(buf, w, cx + f * X[0] / Q[0], cy - f * Y[0] / Q[0], np.clip(.24 * f / Q[0], 0, 128 * s), env * 1.15, shade=.72 * min(1, env))


if __name__ == '__main__':
    # python3 film.py build            the click log -> out/film.npz
    # python3 film.py still 42.3,243   single frames -> out/stills/
    if sys.argv[1] == 'build': build()
    else:
        os.makedirs(here('out/stills'), exist_ok=True)
        for x in sys.argv[2].split(','):
            cv2.imwrite(here(f'out/stills/{float(x):07.2f}.png'), frame(float(x))[:, :, ::-1]); print(x)
