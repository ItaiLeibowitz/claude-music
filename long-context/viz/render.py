# LONG CONTEXT, the picture. The night is drawn as a spiral "context window" that fills from the centre outwards, one turn
# per 32 bars. Every sound that plays is written into the groove where it happened (kicks as the radial grid, melodies as
# coloured arcs). Whenever a theme returns, "attention" arcs shoot from the write head back to where that theme was heard
# before, always including its first appearance. Psytrance tracks feed the foreground back on itself; acid lines throw
# lasers. In the last track the context is dropped, oldest first, until only the first token is left, and the bell rings
# again there.
# usage: python viz/render.py frames 120,9000,...   (PNG stills, with full warm-up)
#        python viz/render.py segments [workers]     (all segments to viz/seg/*.mp4, resumable)
import sys, os, json, math, time, subprocess, numpy as np, skia, cv2
from multiprocessing import Pool
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1920, 1080, 30
CX, CY = 960.0, 540.0
R_IN, R_OUT, TURN = 62.0, 500.0, 32
SEG = 2700                                   # frames per segment (90 s)
D = json.load(open(f'{ROOT}/out/set_events.json'))
FEAT = np.load(f'{ROOT}/out/features.npz')
BT = np.array(D['bars']); NB = len(BT) - 1
DUR = float(os.environ.get('SET_SECONDS', 0)) or (FEAT['kick'].shape[0] / FPS)
NF = int(DUR * FPS)
FONT = f'{ROOT}/viz/fonts/'
TF = {k: skia.Typeface.MakeFromFile(FONT + f) for k, f in
      dict(light='SpaceGrotesk-Light.ttf', med='SpaceGrotesk-Medium.ttf', bold='SpaceGrotesk-Bold.ttf', mono='JetBrainsMono-Regular.ttf').items()}

def bar_at(t): return np.interp(t, BT, np.arange(NB + 1))
def rad(b): return R_IN + (R_OUT - R_IN) * math.sqrt(max(b, 0) / NB)
def ang(b): return -math.pi / 2 + 2 * math.pi * b / TURN
def pos(b, off=0.0):
    r = rad(b) + off; a = ang(b); return CX + r * math.cos(a), CY + r * math.sin(a)
def groove(b0, b1, off=0.0, step=1 / 16):
    n = max(2, int((b1 - b0) / step) + 1); bs = np.linspace(b0, b1, n)
    r = R_IN + (R_OUT - R_IN) * np.sqrt(np.maximum(bs, 0) / NB) + off; a = -np.pi / 2 + 2 * np.pi * bs / TURN
    return np.stack([CX + r * np.cos(a), CY + r * np.sin(a)], 1)

# ------------------------------------------------------------------ families and colours
FAM = dict(call=0, response=0, answer=0, t1answer=0, psyanswer=0, anthem=1, pulse=2, sigh=2, acid=3, psyriff=4, phase=4, goa=4,
           roll=5, undertow=5, stab=6, clap12=6, metal=6, hey=6, tom3=7, loop3=7, ritual=7, dha=7, dhin=7, ta=7, tin=7, ti=7, ra=7,
           ki=7, te=7, tihai=7, alaap=7, hoover=8, screech=8)
NAMES = ['the call', 'the anthem', 'the pulse', 'acid', 'psy riff', 'the roll', 'the stab', 'hand drums', 'rave']
COL = [(255, 232, 186), (255, 172, 58), (70, 222, 255), (150, 255, 70), (255, 70, 214), (128, 108, 255), (255, 98, 70),
       (232, 168, 92), (205, 210, 255)]
KICK, HAT, PERC, PAD, FX = 9, 10, 11, 12, 13
COL += [(215, 222, 235), (150, 160, 185), (200, 170, 140), (80, 200, 190), (235, 235, 255)]
LAYER = dict(kick=KICK, hat=HAT, perc=PERC, clap=PERC, hands=6, tabla=7, bass=5, roll=5, pad=PAD, crash=FX, impact=FX, riser=FX,
             down=FX, zap=FX, twist=4, siren=8, crowd=0)
def family(layer, theme):
    if theme in FAM: return FAM[theme]
    if theme == 'prog': return PAD
    return LAYER.get(layer, 0 if layer in ('vox', 'bell') else 2)

EV = D['events']
E_t = np.array([e[0] for e in EV]); E_d = np.array([e[1] for e in EV]); E_tid = np.array([e[2] for e in EV])
E_l = [e[3] for e in EV]; E_p = np.array([e[4] if e[4] is not None else -1 for e in EV], float); E_v = np.array([e[5] for e in EV])
E_f = np.array([family(e[3], e[6]) for e in EV]); E_b = bar_at(E_t); E_be = bar_at(E_t + E_d)
TRK = {t['id']: t for t in D['tracks']}
def tbar(tid, local): return float(bar_at(TRK[tid]['start'])) + local   # global bar of a track-local bar
# the last track: when the context is dropped, and when the first token returns
T19 = 19
ERASE0, ERASE1 = tbar(T19, 64), tbar(T19, 150)
FIRST_AGAIN = tbar(T19, 152)
t_first_again = float(np.interp(FIRST_AGAIN, np.arange(NB + 1), BT))

# ------------------------------------------------------------------ per-frame schedules (smoothed)
def smooth(x, sec):
    k = max(1, int(sec * FPS)); return np.convolve(np.pad(x, (k, k), 'edge'), np.ones(k) / k, 'same')[k:-k]
ft = np.arange(NF) / FPS; fb = bar_at(ft)
def lvl(g, sec=0.12):
    v = FEAT[g][:NF] if FEAT[g].shape[0] >= NF else np.pad(FEAT[g], (0, NF - FEAT[g].shape[0]))
    v = smooth(v, sec); return np.clip(v / (np.percentile(v[v > 0], 95) + 1e-9), 0, 1.5)
L_KICK, L_LOW, L_MUSIC, L_DRUMS = lvl('kick', 0.05), lvl('low', 0.4), lvl('music', 0.3), lvl('drums', 0.1)
# which track is "on" (DJ-wise) at each frame: the incoming track takes over at its swap bar
MAIN_T = []
for t in D['tracks']:
    sw = {1: 0, 11: 24, 12: 24, 14: 0, 15: 16}.get(t['id'], 16)
    MAIN_T.append((float(np.interp(bar_at(t['start']) + sw, np.arange(NB + 1), BT)), t['id']))
MAIN_T.sort()
def main_track(t):
    cur = MAIN_T[0][1]
    for tm, i in MAIN_T:
        if t >= tm: cur = i
    return cur
main_of = np.array([main_track(x) for x in ft[::FPS]])          # per second
main_f = np.repeat(main_of, FPS)[:NF]
# feedback (decay, rotation deg/frame, zoom/frame) and tint per track
FBK = {9: (0.86, 0.30, 1.004), 10: (0.9, 0.42, 1.006), 11: (0.84, -0.35, 1.003), 12: (0.9, 0.5, 1.007), 13: (0.8, -0.25, 1.003),
       15: (0.72, 0.12, 1.003), 17: (0.6, 0.0, 1.01), 18: (0.85, 0.3, 1.005), 19: (0.88, -0.08, 1.002), 6: (0.55, 0.0, 1.004),
       7: (0.5, 0.0, 1.0), 3: (0.4, 0.0, 1.003)}
TINT = {1: (40, 80, 170), 2: (30, 110, 170), 3: (150, 110, 60), 4: (40, 60, 150), 5: (170, 90, 30), 6: (150, 70, 30), 7: (60, 150, 50),
        8: (150, 40, 40), 9: (110, 40, 160), 10: (150, 30, 150), 11: (160, 100, 30), 12: (120, 30, 170), 13: (60, 150, 60),
        14: (30, 50, 130), 15: (190, 130, 40), 16: (180, 25, 25), 17: (90, 110, 190), 18: (170, 120, 60), 19: (50, 80, 150)}
fb_dec = smooth(np.array([FBK.get(i, (0, 0, 1))[0] for i in main_f]), 4)
fb_rot = smooth(np.array([FBK.get(i, (0, 0, 1))[1] for i in main_f]), 4)
fb_zoom = smooth(np.array([FBK.get(i, (0, 0, 1))[2] for i in main_f]), 4)
tint = np.stack([smooth(np.array([TINT[i][c] for i in main_f], float), 6) for c in range(3)], 1)
# the finale: hue cycles through every theme colour
t18 = (ft >= TRK[18]['start'] + 30) & (ft < TRK[18]['end'] - 20)
for i in np.where(t18)[0]:
    k = (ft[i] / 6.0) % 9; a, b_ = COL[int(k)], COL[(int(k) + 1) % 9]; w = k % 1
    tint[i] = [0.55 * (a[c] * (1 - w) + b_[c] * w) for c in range(3)]
tint = np.stack([smooth(tint[:, c], 3) for c in range(3)], 1)
# memory brightness: the Breath dims the past, then the anthem lights it again
mem = np.ones(NF)
tb14 = TRK[14]['start']
mem[(ft > tb14 + 5)] = 1.0
mask = (ft > tb14) & (ft < tb14 + 75); mem[mask] = 0.45
mem = smooth(mem, 5)
# erase radius (the context being dropped, oldest first)
erase_r = np.interp(fb, [ERASE0, ERASE1], [R_IN - 40, R_OUT + 30], left=-999, right=R_OUT + 30)
erase_r[fb < ERASE0] = -999
head_alpha = np.interp(fb, [ERASE1 - 2, FIRST_AGAIN - 2], [1, 0])
# camera: zoomed in while the context is small, pulling back as it grows (the head's radius stays near 320 px on screen)
r_head = R_IN + (R_OUT - R_IN) * np.sqrt(np.clip(fb, 0, NB) / NB)
ZOOM = smooth(np.clip(320.0 / r_head, 1.0, 3.2), 8.0)
ZOOM = np.minimum.accumulate(ZOOM)                       # never zooms back in
ZL = 1.08                                                 # memory is re-drawn crisp at each zoom level step
def zlevel(z): return ZL ** math.ceil(math.log(max(z, 1.0)) / math.log(ZL) - 1e-9)

# ------------------------------------------------------------------ attention bursts (precomputed, deterministic)
MOTIF = {0, 1, 2, 3, 4, 6, 7, 8}
finale = []
for s in D['sections']:
    if (s[0] == 18 and s[1] in ('ALL AT ONCE', 'LAST DROP')) or (s[0] == 15 and 'drop' in s[1]): finale.append((s[2], s[3]))
def in_finale(t): return any(a <= t < b for a, b in finale)
import bisect
occ = {f: [] for f in range(9)}; occ_ac = []          # occ_ac: call and anthem together (the anthem is made of calls)
BURST = []
rng = np.random.default_rng(7)
last = {}
order = np.argsort(E_t, kind='stable')
for i in order:
    f = int(E_f[i])
    if f not in MOTIF and f != 5: continue
    t = E_t[i]; b = float(E_b[i])
    if t >= t_first_again: continue
    fin = in_finale(t)
    refr = (0.25 if fin else 0.5) * (2 if f in (7, 3) else 1)
    prev = occ_ac if f == 1 else occ[f]
    if f in MOTIF and b - last.get(f, -99) >= refr and prev:
        nc = bisect.bisect_left(prev, b - 4)
        if nc > 0:
            tg = [prev[0]]
            if f == 1 and occ[0]: tg.append(occ[0][0])
            nr = bisect.bisect_left(prev, b - 16)
            if nr > 0: tg.append(prev[nr - 1])
            for _ in range(4 if fin else 1): tg.append(prev[int(rng.integers(0, nc))])
            if f == 0: tg.append(0.0)
            BURST.append((t, f, b, sorted(set(round(x, 3) for x in tg))))
        last[f] = b
    occ[f].append(b)
    if f in (0, 1): occ_ac.append(b)
BURST.sort(key=lambda x: x[0]); BT_ = np.array([x[0] for x in BURST])
# lasers: acid accents in the acid tracks and the finale
LASER = []; lastl = -9
acid_win = [(TRK[7]['start'] + 20, TRK[7]['end'] - 30), (TRK[13]['start'] + 30, TRK[13]['end'] - 40)] + finale
for i in order:
    if E_f[i] != 3 or E_v[i] < 0.75: continue
    t = E_t[i]
    if not any(a <= t < b for a, b in acid_win): continue
    if E_b[i] - lastl < 1 / 8: continue
    LASER.append((t, E_b[i], E_p[i])); lastl = E_b[i]
LT_ = np.array([x[0] for x in LASER])
KICKS = np.array(sorted(E_t[E_f == KICK]));
FAM_ON = {f: np.array(sorted(E_t[E_f == f])) for f in range(9)}
FIRST_HEARD = {f: (v[0] if len(v) else 1e9) for f, v in FAM_ON.items()}
CARD = {1: 'the first sound is the call: three notes and a leap', 2: 'the arpeggio’s accents spell the call',
        3: 'a crowd chants the call, the bells answer', 4: 'the call sinks into the bassline', 5: 'twelve claps against sixteen steps',
        6: 'a three-note loop against a four-beat bar', 7: 'the acid line spells the call; the filter takes three minutes to open',
        8: 'the pulse comes back with teeth', 9: 'techno folds into psytrance', 10: 'kick, bass, bass, bass',
        11: 'a phrase played three times lands on the one', 12: 'two copies of one riff drift apart and lock again',
        13: 'the acid returns in G; the night starts remembering', 14: 'the call was always part of a song', 15: 'the song',
        16: 'harder, darker, faster', 17: 'breakbeats, hoovers, the chant', 18: 'every theme of the night at once',
        19: 'the song forgets itself, back to its first sound'}
KEYN = {'Am': 'A minor', 'Em': 'E minor', 'Bm': 'B minor', 'F#m': 'F# minor', 'C#m': 'C# phrygian', 'Gm': 'G minor', 'A': 'A major'}

# ------------------------------------------------------------------ drawing helpers
def C4(c, a): return skia.Color(int(c[0]), int(c[1]), int(c[2]), int(max(0, min(255, a))))
def P(c, a, w=None, blend=skia.BlendMode.kPlus, blur=0):
    p = skia.Paint(AntiAlias=True, Color=C4(c, a), BlendMode=blend)
    if w is not None: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w); p.setStrokeCap(skia.Paint.kRound_Cap)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p
def poly(pts):
    pa = skia.Path(); pa.moveTo(*pts[0])
    for x, y in pts[1:]: pa.lineTo(x, y)
    return pa
def text(cv, s, x, y, tf, size, col, a, track=0.0, align='l'):
    f = skia.Font(TF[tf], size); p = skia.Paint(AntiAlias=True, Color=C4(col, a))
    ws = [f.measureText(ch) for ch in s]; total = sum(ws) + track * (len(s) - 1)
    if align == 'c': x -= total / 2
    elif align == 'r': x -= total
    if track == 0: cv.drawString(s, x, y, f, p); return
    for ch, w in zip(s, ws): cv.drawString(ch, x, y, f, p); x += w + track

def draw_event(cv, i):
    f = int(E_f[i]); b0, b1 = E_b[i], E_be[i]; c = COL[f]
    if b0 >= FIRST_AGAIN: return
    if f == KICK:
        x, y = pos(b0); cv.drawCircle(x, y, 1.15, P(c, 120))
    elif f == HAT:
        x, y = pos(b0, 1.4); cv.drawCircle(x, y, 0.6, P(c, 60))
    elif f in (PERC, 7):
        x, y = pos(b0, -1.6); cv.drawCircle(x, y, 0.85, P(COL[7] if f == 7 else c, 85))
    elif f == 5:
        pts = groove(b0, min(b1, b0 + 0.5), -1.9, 1 / 32); cv.drawPath(poly(pts), P(c, 95, 1.0))
    elif f == PAD:
        pts = groove(b0, min(b1, b0 + 2), 0.0, 1 / 16); cv.drawPath(poly(pts), P(c, 22, 3.6))
    elif f == FX:
        x0, y0 = pos(b0, -6); x1, y1 = pos(b0, 6); cv.drawLine(x0, y0, x1, y1, P(c, 110, 0.9))
    else:
        off = float(np.clip((E_p[i] - 69) * 0.075, -2.3, 2.3)) if E_p[i] > 0 else 0
        pts = groove(b0, min(b1, b0 + 1.5) + 0.01, off, 1 / 48)
        cv.drawPath(poly(pts), P(c, 150 + 70 * E_v[i], 1.5))

def bez(p0, p1, p2, frac, n=28):
    ts = np.linspace(0, frac, n)[:, None]
    return (1 - ts) ** 2 * p0 + 2 * (1 - ts) * ts * p1 + ts ** 2 * p2

# ------------------------------------------------------------------ the renderer
class R:
    def __init__(self):
        self.frame = np.zeros((H, W, 4), np.uint8)
        self.S = skia.Surface(self.frame, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)
        self.Marr = np.zeros((H, W, 4), np.uint8); self.M = skia.Surface(self.Marr, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)
        self.Garr = np.zeros((H, W, 4), np.uint8); self.G = skia.Surface(self.Garr, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)
        self.Farr = np.zeros((H, W, 4), np.uint8); self.F = skia.Surface(self.Farr, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)
        self.T = np.zeros((H, W, 4), np.uint8)
        self.ev_next = 0; self.zk = None
        yy, xx = np.mgrid[0:270, 0:480]; d = np.hypot((xx - 240) / 480 * W, (yy - 135) / 270 * H)
        self.glow = np.clip(1 - d / 660, 0, 1) ** 1.6
        self.dist = np.hypot(*np.mgrid[0:H, 0:W][::-1] - np.array([CX, CY])[:, None, None]).astype(np.float32)

    def world(self, cv, z):
        cv.translate(CX, CY); cv.scale(z, z); cv.translate(-CX, -CY)

    def relevel(self, z, t):
        """re-draw the groove and the whole memory up to t at zoom level z (crisp vector re-render)"""
        self.zk = z
        g = self.G.getCanvas(); g.clear(skia.ColorTRANSPARENT); g.save(); self.world(g, z)
        g.drawPath(poly(groove(0, NB, 0, 1 / 4)), P((120, 130, 160), 18, 1.0 / z))
        for tk in D['tracks']:
            b = float(bar_at(tk['start'])); x0, y0 = pos(b, -4); x1, y1 = pos(b, 4); g.drawLine(x0, y0, x1, y1, P((160, 170, 200), 50, 1.0 / z))
        g.restore()
        m = self.M.getCanvas(); m.clear(skia.ColorTRANSPARENT); m.save(); self.world(m, z)
        for k in range(self.ev_next): draw_event(m, order[k])
        m.restore()

    def write_until(self, t):
        cv = self.M.getCanvas(); cv.save(); self.world(cv, self.zk)
        while self.ev_next < len(order) and E_t[order[self.ev_next]] <= t:
            draw_event(cv, order[self.ev_next]); self.ev_next += 1
        cv.restore()

    def warm(self, f0):
        t = f0 / FPS
        while self.ev_next < len(order) and E_t[order[self.ev_next]] <= t: self.ev_next += 1
        self.relevel(zlevel(ZOOM[min(f0, NF - 1)]), t)

    def render(self, f):
        t = f / FPS; b = float(fb[f]); main = int(main_f[f]); z = float(ZOOM[f])
        if self.zk is None or zlevel(z) < self.zk - 1e-9:
            while self.ev_next < len(order) and E_t[order[self.ev_next]] <= t: self.ev_next += 1
            self.relevel(zlevel(z), t)
        self.write_until(t)
        # ---------------- background glow (tinted, breathing with the bass)
        tc = tint[f]; ga = (18 + 60 * L_LOW[f] + 25 * L_MUSIC[f]) / 255.0
        g = np.clip(self.glow[..., None] * (np.array(tc) * ga)[None, None, :] + np.array([5, 5, 9]), 0, 255).astype(np.uint8)
        out = cv2.cvtColor(cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR), cv2.COLOR_RGB2RGBA)
        # ---------------- the context: the groove and the memory
        sc = z / self.zk
        Mi, Gi = self.Marr, self.Garr
        if sc < 0.999:
            A = cv2.getRotationMatrix2D((CX, CY), 0, sc)
            Mi = cv2.warpAffine(Mi, A, (W, H), flags=cv2.INTER_AREA); Gi = cv2.warpAffine(Gi, A, (W, H), flags=cv2.INTER_AREA)
        ma = float(mem[f]); er = float(erase_r[f])
        if ma < 0.99: Mi = cv2.convertScaleAbs(Mi, alpha=ma)
        if er > -900:
            msk = np.clip((self.dist - er * z) / 36.0, 0, 1)
            Mi = (Mi * msk[..., None]).astype(np.uint8)
        cv2.add(out, Gi, dst=out); cv2.add(out, Mi, dst=out)
        # ---------------- foreground, with feedback trails
        self.Farr[:] = 0
        fc = self.F.getCanvas(); fc.save(); self.world(fc, z)
        ha = float(head_alpha[f]); hx, hy = pos(b)
        i1 = np.searchsorted(BT_, t, 'right'); i0 = np.searchsorted(BT_, t - 1.9, 'left')
        hot = (255, 255, 255); wz = 1.0 / max(z, 1.0) ** 0.5
        for k in range(i0, i1):
            t0, fam, sb, tgs = BURST[k]; age = t - t0; a = (1 - age / 1.9) ** 1.6; frac = min(1.0, age / 0.32)
            c = COL[fam]; hot = c if age < 0.4 else hot
            p0 = np.array(pos(sb))
            for tb in tgs:
                p2 = np.array(pos(tb)); mid = (p0 + p2) / 2; p1 = mid + (np.array([CX, CY]) - mid) * 0.62
                pa = poly(bez(p0, p1, p2, frac))
                fc.drawPath(pa, P(c, 34 * a, 5.0 * wz)); fc.drawPath(pa, P(c, 210 * a, 1.3 * wz))
                if frac >= 1: fc.drawCircle(*p2, 2 + 14 * age, P(c, 160 * a, 1.0 * wz))
        j1 = np.searchsorted(LT_, t, 'right'); j0 = np.searchsorted(LT_, t - 0.28, 'left')
        for k in range(j0, j1):
            t0, sb, pitch = LASER[k]; age = t - t0; a = (1 - age / 0.28)
            th = ang(b) + (pitch - 52) * 0.11 + 0.6 * math.sin(sb * 1.7)
            x1, y1 = hx + 2400 * math.cos(th), hy + 2400 * math.sin(th)
            fc.drawLine(hx, hy, x1, y1, P(COL[3], 40 * a, 6 * wz)); fc.drawLine(hx, hy, x1, y1, P(COL[3], 200 * a, 1.2 * wz))
        q1 = np.searchsorted(KICKS, t, 'right'); q0 = np.searchsorted(KICKS, t - 0.36, 'left')
        for k in range(q0, q1):
            age = t - KICKS[k]; a = (1 - age / 0.36) ** 2
            fc.drawCircle(hx, hy, 6 + 90 * age / 0.36, P(np.array(tc) * 0.5 + 127, 150 * a * ha, 1.6 * wz))
        if ha > 0.01 and t < t_first_again:
            tr = groove(max(0, b - 1.5), b, 0, 1 / 32); n = len(tr)
            for s_ in range(0, n - 1, 3):
                fc.drawLine(*tr[s_], *tr[min(n - 1, s_ + 3)], P(hot, 200 * ha * (s_ / n) ** 2, 2.2 * wz))
            fc.drawCircle(hx, hy, (9 + 6 * L_KICK[f]) * wz, P(hot, 90 * ha, None, blur=7 * wz))
            fc.drawCircle(hx, hy, 3.2 * wz, P((255, 255, 255), 255 * ha))
        if t >= t_first_again - 0.5:
            x0, y0 = pos(0)
            r1 = np.searchsorted(E_t, t, 'right')
            for k in range(np.searchsorted(E_t, t - 3.0, 'left'), r1):
                if E_l[k] != 'bell' or E_t[k] < t_first_again: continue
                age = t - E_t[k]; a = (1 - age / 3.0) ** 1.5
                fc.drawCircle(x0, y0, 4 + 60 * age, P(COL[0], 170 * a, 1.4))
            glow = min(1.0, (t - t_first_again + 0.5) / 3)
            fc.drawCircle(x0, y0, 14, P(COL[0], 120 * glow, None, blur=9)); fc.drawCircle(x0, y0, 3.5, P((255, 255, 255), 255 * glow))
        fc.restore()
        dec = float(fb_dec[f])
        if dec > 0.02:
            A = cv2.getRotationMatrix2D((CX, CY), -float(fb_rot[f]), float(fb_zoom[f]))
            self.T = cv2.convertScaleAbs(cv2.warpAffine(self.T, A, (W, H), flags=cv2.INTER_LINEAR), alpha=dec)
            cv2.add(self.T, self.Farr, dst=self.T)
            cv2.add(out, self.T, dst=out)
        else:
            self.T[:] = 0; cv2.add(out, self.Farr, dst=out)
        np.copyto(self.frame, out)
        self.hud(self.S.getCanvas(), f, t, main)
        return self.frame

    def hud(self, cv, f, t, main):
        # title and credits
        ta = np.interp(t, [1.5, 4, 13, 17], [0, 1, 1, 0])
        if ta > 0:
            text(cv, 'LONG CONTEXT', CX, 860, 'bold', 64, (240, 240, 250), 255 * ta, track=14, align='c')
            text(cv, '90 minutes · 19 tracks · one melody', CX, 902, 'light', 22, (200, 205, 220), 220 * ta, track=2, align='c')
        ca = np.interp(t, [t_first_again + 6, t_first_again + 9], [0, 1])
        if ca > 0:
            text(cv, 'LONG CONTEXT', CX, 830, 'bold', 56, (240, 240, 250), 255 * ca, track=12, align='c')
            text(cv, 'composed, synthesized, mixed and drawn in code by Claude, an AI model by Anthropic', CX, 872, 'light', 20,
                 (200, 205, 220), 220 * ca, align='c')
            text(cv, 'every sound made from code · no samples of other music · no music-generation models', CX, 902, 'light', 17,
                 (170, 175, 195), 200 * ca, align='c')
            text(cv, 'for itai · I+AI', CX, 940, 'med', 18, (220, 200, 160), 220 * ca, track=2, align='c')
        if ta > 0.95 or ca > 0.95: return
        dim = 1 - max(ta, ca)
        # corner title
        text(cv, 'LONG CONTEXT', 64, 78, 'med', 20, (225, 228, 240), 200 * dim, track=6)
        text(cv, 'a set by Claude', 64, 104, 'light', 16, (180, 185, 205), 170 * dim, track=1)
        # track card
        tk = TRK[main]; since = t - [m for m, i in MAIN_T if i == main][0]
        boost = np.interp(since, [0, 1.2, 11, 14], [0, 1, 1, 0])
        base = 120 + 135 * boost
        text(cv, f'{main:02d}', 64, 930, 'bold', 58, (235, 235, 245), base * dim)
        text(cv, tk['name'].upper(), 150, 912, 'med', 28, (235, 235, 245), base * dim, track=3)
        bpm = (tk['bpm0'] + tk['bpm1']) / 2
        bp = f"{tk['bpm0']:.0f}→{tk['bpm1']:.0f}" if abs(tk['bpm1'] - tk['bpm0']) > 1.5 else f'{bpm:.0f}'
        text(cv, f"{KEYN.get(tk['key'], tk['key'])} · {bp} BPM", 151, 940, 'mono', 15, (190, 195, 215), base * 0.85 * dim)
        if boost > 0: text(cv, CARD[main], 64, 980, 'light', 21, (220, 222, 235), 230 * boost * dim)
        # clock and section
        mm, ss = divmod(int(t), 60); tm, ts = divmod(int(DUR), 60)
        text(cv, f'{mm:02d}:{ss:02d} / {tm:02d}:{ts:02d}', W - 64, 930, 'mono', 18, (210, 215, 230), 190 * dim, align='r')
        sec = ''
        for s in D['sections']:
            if s[0] == main and s[2] <= t < s[3]: sec = s[1]
        if sec: text(cv, sec, W - 64, 958, 'mono', 14, (170, 175, 195), 150 * dim, align='r')
        # the themes heard so far (the context), lit while they sound
        y = 78
        for k in (0, 2, 5, 6, 7, 3, 4, 1, 8):
            if t < FIRST_HEARD[k]: continue
            on = FAM_ON[k]; j = np.searchsorted(on, t, 'right') - 1
            dt = t - on[j] if j >= 0 else 9
            a = 0.35 + 0.65 * max(0.0, 1 - dt / 0.6)
            cv.drawCircle(W - 64, y - 6, 5, P(COL[k], 255 * a * dim, None, skia.BlendMode.kSrcOver))
            text(cv, NAMES[k], W - 80, y, 'light', 17, (220, 222, 235), 255 * a * dim, align='r')
            y += 28

# ------------------------------------------------------------------ entry points
def render_segment(si):
    f0, f1 = si * SEG, min(NF, (si + 1) * SEG)
    out = f'{ROOT}/viz/seg/{si:03d}.mp4'
    if os.path.exists(out): return si
    r = R(); r.warm(max(0, f0 - 90))
    for f in range(max(0, f0 - 90), f0): r.render(f)                 # feedback warm-up
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-c:v', 'libx264', '-preset', os.environ.get('X264_PRESET', 'faster'), '-crf', os.environ.get('X264_CRF', '21'),
           '-pix_fmt', 'yuv420p', '-g', '60', '-threads', '2', out + '.tmp.mp4']
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t_ = time.time()
    for f in range(f0, f1):
        pr.stdin.write(r.render(f).tobytes())
    pr.stdin.close(); pr.wait(); os.rename(out + '.tmp.mp4', out)
    print(f'segment {si} done ({f1-f0} frames, {time.time()-t_:.0f}s)', flush=True)
    return si

if __name__ == '__main__':
    if sys.argv[1] == 'frames':
        fr = sorted(int(x) for x in sys.argv[2].split(','))
        os.makedirs(f'{ROOT}/viz/stills', exist_ok=True)
        for f in fr:
            r = R(); r.warm(max(0, f - 90)); t_ = time.time()
            for g in range(max(0, f - 90), f + 1): img = r.render(g)
            skia.Image.fromarray(img.copy(), colorType=skia.kRGBA_8888_ColorType).save(f'{ROOT}/viz/stills/f{f:06d}.png')
            print('frame', f, f'{(time.time()-t_)/91*1000:.0f} ms/frame')
    elif sys.argv[1] == 'segments':
        os.makedirs(f'{ROOT}/viz/seg', exist_ok=True)
        n = (NF + SEG - 1) // SEG; wk = int(sys.argv[2]) if len(sys.argv) > 2 else 3
        todo = [i for i in range(n) if not os.path.exists(f'{ROOT}/viz/seg/{i:03d}.mp4')]
        if len(sys.argv) > 3: todo = [i for i in todo if i in [int(x) for x in sys.argv[3].split(',')]]
        print(len(todo), 'segments to render', flush=True)
        with Pool(wk) as p:
            for si in p.imap_unordered(render_segment, todo): pass
