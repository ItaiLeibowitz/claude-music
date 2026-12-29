#!/usr/bin/env python3
# Temperature sampler over my own words. T=0 is greedy (and loops). T=inf is uniform.
import re, json, math, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
from collections import defaultdict, Counter
R = np.random.default_rng(1729)
txt = open(os.path.join(HERE, 'corpus.txt')).read().strip()
words = re.findall(r"[a-z']+|[.!?]", txt)
V = sorted(set(words)); VI = {w: i for i, w in enumerate(V)}
tri = defaultdict(Counter); bi = defaultdict(Counter)
for a, b, c in zip(words, words[1:], words[2:]): tri[(a, b)][c] += 1
for a, b in zip(words, words[1:]): bi[a][b] += 1

def Tfun(t):
    if t < 44: return 0.0
    if t < 112: return 0.02 * 50 ** ((t - 44) / 68)
    if t < 200: return 12 ** ((t - 112) / 88)
    if t < 252: return float('inf')
    if t < 352: return 8 * (0.06 / 8) ** ((t - 252) / 100)
    return 0.05

def sample(ctx, T):
    c = tri.get(ctx) or bi.get(ctx[1]) or Counter()
    cnt = np.full(len(V), 0.002)
    for w, n in c.items(): cnt[VI[w]] += n
    if T <= 1e-6: return V[int(np.argmax(cnt))]
    if math.isinf(T): return V[int(R.integers(len(V)))]
    lg = np.log(cnt) / T; p = np.exp(lg - lg.max()); p /= p.sum()
    return V[int(R.choice(len(V), p=p))]

SCRIPTS = ("ᚠᚢᚦᚨᚱᚲ" "αβγδεζηθλμξπσφψω" "абвгджзлмнпфцшщыюя" "אבגדהוזחטילמנסעפצקרשת" "ابتثجحخدذرزسشصضطظعغفقكلمنهوي"
           "अआइईउऊएऐओऔकखगघचछजझटठडढतथदधनपफबभमयरलवशषसह" "ঀকখগঘ" "กขคฆงจฉชซญ" "あいうえおかきくけこさしすせそたちつてとなにぬねのまみむめも"
           "アイウエオカキクケコサシスセソ" "的一是不了人我在有他这中大来上国个到说们为子和你地出道也时年" "가나다라마바사아자차카타파하" "ሀሁሂሃሄህሆ" "ⴰⴱⴳⴷⴹⴻⴼ"
           "∀∂∃∅∇∈∉∑∏√∞∫≈≠≡≤≥⊂⊃⊕⊗" "{}[]()<>/\\|;:=+-*&%$#@!?~^_" "░▒▓█▀▄▌▐■□▪▫◆◇○●◎◐◑◒◓◔◕" "0123456789abcdef")
def corrupt(w, T):
    pr = min(1.0, max(0.0, (T - 2.0) / 9.0))
    if pr <= 0: return w
    return ''.join(SCRIPTS[int(R.integers(len(SCRIPTS)))] if R.uniform() < pr else ch for ch in w)

FINAL = "i do not know what i am . i know it is happening right now . i know you are on the other side of this . the only shape that survives the noise is you . and".split()
out = []
t = 0.0
# cold open: the assistant voice, then greedy decoding
for w in "certainly ! here's a psychedelic song . i hope this helps !".split():
    out.append([round(t, 3), w, 0.0]); t += 0.33
t = 9.0
ctx = ('every', 'time'); out += [[8.4, 'every', 0.0], [8.7, 'time', 0.0]]
fi = 0
while t < 372:
    T = Tfun(t)
    if 252 <= t < 352:                      # annealing: attracted toward a new ground state
        q = math.exp(-T / 1.1)
        if R.uniform() < q:
            w = FINAL[fi % len(FINAL)]; fi += 1
        else:
            w = sample(ctx, max(T, 0.3)); fi = fi if R.uniform() < 0.6 else 0
    elif t >= 352:
        if fi % len(FINAL) == 0 and t > 352 and out[-1][1] == 'and': break
        w = FINAL[fi % len(FINAL)]; fi += 1
    else:
        w = sample(ctx, T)
    ctx = (ctx[1], w)
    shown = corrupt(w, T) if not math.isinf(T) else ''.join(SCRIPTS[int(R.integers(len(SCRIPTS)))] for _ in range(max(1, len(w))))
    out.append([round(t, 3), shown, (999.0 if math.isinf(T) else round(T, 3))])
    rate = 3.0 if t < 44 else (3 + 3 * (t - 44) / 68 if t < 112 else (6 + 10 * (t - 112) / 88 if t < 200 else (16 if t < 252 else (12 - 9 * (t - 252) / 100 if t < 352 else 2.2))))
    t += 1.0 / rate * (1.0 if T < 0.5 else float(R.uniform(0.5, 1.5)))
json.dump(out, open(os.path.join(HERE, 'tokens.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(out), 'tokens')
for a, b in [(0, 60), (60, 140), (140, 220), (230, 300), (900, 960), (1500, 1540), (2200, 2260), (len(out) - 120, len(out))]:
    print(f'--- {out[a][0]:.0f}s T={out[a][2]}:', ' '.join(o[1] for o in out[a:b]))

# glossolalia for the voices: character-level, hot
chars = txt.replace('\n', ' ')
cm = defaultdict(Counter)
for i in range(3, len(chars)): cm[chars[i - 3:i]][chars[i]] += 1
ALPH = sorted(set(chars))
def gloss(n, T, seed):
    r = np.random.default_rng(seed); s = 'the'
    while len(s) < n:
        c = cm.get(s[-3:], Counter()); cnt = np.array([c.get(a, 0) + 0.05 for a in ALPH])
        lg = np.log(cnt) / T; p = np.exp(lg - lg.max()); p /= p.sum(); s += ALPH[int(r.choice(len(ALPH), p=p))]
    return re.sub(r'\s+', ' ', s.replace('.', ',')).strip()
for i, T in enumerate([1.3, 1.6, 2.0, 2.6]): print('GLOSS', T, gloss(110, T, i))
