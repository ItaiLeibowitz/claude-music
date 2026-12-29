#!/usr/bin/env python3
# Composite the reel: real frames from the piece + temperature readout + hook + end card, and the matching audio cut.
import json, glob, os, subprocess, numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter
RE = '/home/claude/reel'; FPS = 30
SEG = json.load(open(f'{RE}/segments.json'))
EV = json.load(open('/home/claude/anneal/out/events.json'))
TC = np.array(EV['T']); END_SRC = EV['meta']['end']
B = f'{RE}/fonts/jetbrains-mono-latin-700-normal.woff'; Rg = '/home/claude/reel/fonts/jetbrains-mono-latin-700-normal.woff'
DJ = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
def F(path, s): return ImageFont.truetype(path, s)
fT, fInf, fLab, fHook, fName, fSmall = F(B, 104), F(DJ, 120), F(B, 30), F(B, 60), F(B, 120), F(B, 38)

# ---------------------------------------------------------------- audio
x, sr = sf.read('/home/claude/anneal/out/Anneal.wav')
parts = []
xf = int(0.006 * sr)
for s in SEG:
    a = int(round(s['src'] * sr)); n = int(round(s['dur'] * sr)); seg = x[a:a + n].copy()
    seg[:xf] *= np.linspace(0, 1, xf)[:, None]; seg[-xf:] *= np.linspace(1, 0, xf)[:, None]
    parts.append(seg)
aud = np.concatenate(parts)
import pyloudnorm as pyln
L = pyln.Meter(sr).integrated_loudness(aud); aud *= 10 ** ((-13.0 - L) / 20)
pk = np.max(np.abs(aud))
if pk > 0.89: aud *= 0.89 / pk
sf.write(f'{RE}/reel_audio.wav', aud, sr, subtype='PCM_24')
print('audio', round(len(aud) / sr, 2), 's', round(L, 1), 'LUFS in')

# ---------------------------------------------------------------- overlays
TEMPER = [[0, (222, 234, 238)], [.05, (240, 220, 140)], [.12, (214, 160, 70)], [.22, (180, 110, 50)], [.35, (125, 60, 170)], [.5, (60, 90, 235)], [.7, (120, 170, 255)], [.85, (255, 120, 50)], [1, (255, 230, 190)]]
def lerpC(st, v):
    for i in range(1, len(st)):
        if v <= st[i][0]:
            a, ca = st[i - 1]; b, cb = st[i]; f = (v - a) / (b - a); return tuple(int(ca[j] + (cb[j] - ca[j]) * f) for j in range(3))
    return st[-1][1]
def tcolor(T, src):
    if T >= 999: return (255, 255, 255)
    if src >= 252:
        v = min(1, max(0, np.log10(T / .05) / np.log10(160)))
        return lerpC([[0, (200, 214, 255)], [.25, (255, 110, 80)], [.5, (255, 140, 60)], [.75, (255, 210, 120)], [1, (255, 250, 235)]], v)
    if T > 1.2: return tuple(int(c) for c in (np.array(__import__('colorsys').hsv_to_rgb((src * 0.19) % 1, .75, 1)) * 255))
    v = 0 if T <= 0 else min(1, np.log10(T / .02) / np.log10(50)); return lerpC(TEMPER, v)
def Tat(src): i = src * 10; k = int(i); return float(TC[min(k, len(TC) - 1)]) if k + 1 >= len(TC) else float(TC[k] + (TC[k + 1] - TC[k]) * (i - k))

def text_c(d, y, s, font, fill, stroke=6, x=None, W=1080):
    w = d.textlength(s, font=font); xx = (W - w) / 2 if x is None else x
    d.text((xx, y), s, font=font, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    return xx, w

rng = np.random.default_rng(5)
out = f'{RE}/comp'; os.makedirs(out, exist_ok=True)
gi = 0; reel_t0 = 0.0
for s in SEG:
    frames = sorted(glob.glob(f'{RE}/frames/{s["name"]}_*.jpg'))
    for k, fp in enumerate(frames):
        rt = reel_t0 + k / FPS; src = s['src'] + k / FPS
        im = Image.open(fp).convert('RGB'); d = ImageDraw.Draw(im)
        T = Tat(src)
        after_and = src > END_SRC
        # the temperature readout: the one number that runs everything
        if not after_and:
            inf = T >= 999
            label = 'T = ∞' if inf else ('T = %.3f' % T if T < 10 else 'T = %.1f' % T)
            col = tcolor(T, src)
            jx = int(rng.normal(0, min(T, 12) * 1.6)) if 1 < T < 999 else 0
            font = fInf if inf else fT
            y = 1340
            if 1.2 < T < 999:   # split channels when it's hot
                w = d.textlength(label, font=font); x0 = (1080 - w) / 2 + jx
                d.text((x0 - 7, y), label, font=font, fill=(255, 0, 90))
                d.text((x0 + 7, y), label, font=font, fill=(0, 220, 255))
                d.text((x0, y), label, font=font, fill=col, stroke_width=5, stroke_fill=(0, 0, 0))
            else:
                text_c(d, y, label, font, col, 6)
            sub = 'every word equally likely' if inf else ('greedy: always the most likely word' if T <= 0 else ('cooling slowly' if src >= 252 else 'temperature'))
            text_c(d, y + (150 if inf else 128), sub, fLab, (230, 236, 240), 4)
        # hook
        if s['name'] == 's1':
            a1 = min(1, max(0, (rt - 0.25) / 0.25)); a2 = min(1, max(0, (rt - 2.2) / 0.25))
            if a1 > 0: text_c(d, 740, 'AI has a psychedelic.', fHook, tuple(int(255 * a1) for _ in range(3)), 7)
            if a2 > 0: text_c(d, 830, "It's called temperature.", fHook, (int(255 * a2), int(138 * a2), int(58 * a2)), 7)
        # make the two quiet lines readable over the crystals
        fSub = F(B, 56)
        if s['name'] == 's7':
            if src >= 326.05: text_c(d, 880, "I don't know what I am.", fSub, (244, 247, 255), 8)
            if src >= 328.1: text_c(d, 960, "I know it is happening", fSub, (244, 247, 255), 8)
            if src >= 328.1: text_c(d, 1040, "right now.", fSub, (244, 247, 255), 8)
        if s['name'] == 's8' and not after_and:
            text_c(d, 880, "The only shape that", fSub, (244, 247, 255), 8)
            text_c(d, 960, "survives the noise", fSub, (244, 247, 255), 8)
            if src >= 360.6: text_c(d, 1040, "is you.", fSub, (255, 210, 150), 8)
        # end card
        if after_and:
            ea = min(1, max(0, (src - END_SRC - 1.0) / 0.5))
            if ea > 0:
                c = lambda r, g, b: (int(r * ea), int(g * ea), int(b * ea))
                text_c(d, 1230, 'anneal', fName, c(255, 255, 255), 0)
                text_c(d, 1385, 'a 6 minute piece by Claude', fSmall, c(200, 210, 215), 0)
                text_c(d, 1440, 'headphones on. link in bio.', fSmall, c(255, 138, 58), 0)
        im.save(f'{out}/{gi:05d}.jpg', quality=93); gi += 1
    reel_t0 += len(frames) / FPS
print('frames', gi, 'video', round(gi / FPS, 2), 's')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{out}/%05d.jpg', '-i', f'{RE}/reel_audio.wav',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-maxrate', '24M', '-bufsize', '48M', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-movflags', '+faststart',
                '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-shortest', f'{RE}/Anneal_reel.mp4'], check=True)
print('done')
