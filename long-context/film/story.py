# The film's script: which world plays when, its parameters over time, transitions and titles.
import os, json, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, 'out', 'set_events.json')))
BT = np.array(D['bars']); NB = len(BT) - 1
TRK = {t['id']: t for t in D['tracks']}
def bar_at(t): return float(np.interp(t, BT, np.arange(NB + 1)))
def t_at_bar(b): return float(np.interp(b, np.arange(NB + 1), BT))
def tb(tid, local): return t_at_bar(int(round(bar_at(TRK[tid]['start']))) + local)
def mmss(s): m, x = s.split(':'); return int(m) * 60 + float(x)

SCENES = []
def scene(name, world, start, trans=(4.0, 0), base=None, keys=()):
    SCENES.append(dict(name=name, world=world, start=start, trans=trans, base=base or {}, keys=sorted(keys, key=lambda k: k[0])))

def ss(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def params(sc, t):
    P = dict(sc['base'])
    names = set(P) | {k for _, d in sc['keys'] for k in d}
    for n in names:
        ks = [(kt, d[n]) for kt, d in sc['keys'] if n in d]
        if not ks: continue
        if n in sc['base']: ks = [(sc['t0'] - 1e-3, sc['base'][n])] + ks if ks[0][0] > sc['t0'] else ks
        if t <= ks[0][0]: v = ks[0][1]
        elif t >= ks[-1][0]: v = ks[-1][1]
        else:
            for (a, va), (b, vb) in zip(ks, ks[1:]):
                if a <= t <= b:
                    m = ss((t - a) / max(b - a, 1e-6))
                    v = tuple(x + (y - x) * m for x, y in zip(va, vb)) if isinstance(va, tuple) else va + (vb - va) * m
                    break
        P[n] = v
    return P

def finalize():
    SCENES.sort(key=lambda s: s['start'])
    for k, s in enumerate(SCENES):
        s['t0'] = s['start']
        s['t1'] = SCENES[k + 1]['start'] + SCENES[k + 1]['trans'][0] if k + 1 < len(SCENES) else 1e9

def state(t):
    for k in range(len(SCENES) - 1, -1, -1):
        s = SCENES[k]
        if t >= s['start']:
            dur, mode = s['trans']
            if k > 0 and t < s['start'] + dur:
                return dict(a=SCENES[k - 1], b=s, mix=(t - s['start']) / dur, mode=mode)
            return dict(a=s, b=None, mix=0.0, mode=0)
    return dict(a=SCENES[0], b=None, mix=0.0, mode=0)

TITLES = []    # (t0, t1, lines)
def text(t):
    for a, b, lines in TITLES:
        if a <= t < b:
            fa = min(1.0, (t - a) / 1.5, (b - t) / 1.5); return (lines, max(0.0, fa))
    return None
_TCACHE = {}
def text_image(lines, W, H):
    """titles drawn with PIL (premultiplied RGBA, top row first)"""
    key = (lines, W, H)
    if key in _TCACHE: return _TCACHE[key]
    from PIL import Image, ImageDraw, ImageFont
    F = os.path.join(HERE, 'fonts')
    s = H / 1080.0
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    def font(name, size): return ImageFont.truetype(os.path.join(F, name), max(6, int(size * s)))
    kind = lines[0]
    if kind == 'track':
        _, num, name, sub = lines
        d.text((96 * s, H - 222 * s), num, font=font('JetBrainsMono-Regular.ttf', 20), fill=(255, 255, 255, 140))
        d.text((96 * s, H - 198 * s), name, font=font('SpaceGrotesk-Light.ttf', 44), fill=(255, 255, 255, 235))
        d.text((96 * s, H - 140 * s), sub, font=font('JetBrainsMono-Regular.ttf', 17), fill=(255, 255, 255, 128))
    elif kind == 'center':
        n = len(lines) - 1
        for j, (txt, size, alpha, mono) in enumerate(lines[1:]):
            f = font('JetBrainsMono-Regular.ttf' if mono else 'SpaceGrotesk-Light.ttf', size)
            w = d.textlength(txt, font=f)
            y = H / 2 + (j - (n - 1) / 2) * 1.9 * size * s - size * s * 0.6
            d.text(((W - w) / 2, y), txt, font=f, fill=(255, 255, 255, int(255 * alpha)))
    a = np.asarray(img).astype(np.float32)
    a[..., :3] *= a[..., 3:4] / 255.0                   # premultiply
    out = a.astype(np.uint8)[::-1].tobytes()            # GL textures start at the bottom row
    _TCACHE[key] = out
    return out

def panel_rects(sc, t, W, H, gap=3):
    # panels arrive one by one as vertical strips (each slides in over one bar); with P0 -> 1 they rearrange into a grid
    subs = sc['panels']
    vis = [(p, min(1.0, max(0.0, (t - p['appear']) / 1.6))) for p in subs if t >= p['appear']]
    out = []
    grid = params(sc, t).get('P0', 0.0)
    if grid < 0.5:
        tot = sum(ss(a) for _, a in vis) or 1.0
        x = 0.0
        for p, a in vis:
            w = W * ss(a) / tot
            out.append(((int(x) + gap, gap, max(0, int(w) - 2 * gap), H - 2 * gap), p)); x += w
    else:
        cols, rows = sc.get('grid', (4, 3)); allp = sc['grid_panels']
        cw, ch = W / cols, H / rows
        for k, p in enumerate(allp[:cols * rows]):
            cx, cy = k % cols, rows - 1 - k // cols
            out.append(((int(cx * cw) + gap, int(cy * ch) + gap, int(cw) - 2 * gap, int(ch) - 2 * gap), p))
    return out

import script   # noqa: E402  (fills SCENES and TITLES)
finalize()
