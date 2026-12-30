# Per-frame control data for the film: every uniform a world shader can read, sampled at the frame rate.
# Built from the set's own event list (every note of every track, with theme tags) and the group-stem loudness features.
import json, math, os, shutil, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 30
DUR = 5402.359115646259                      # the mastered audio
NF = int(math.ceil(DUR * FPS))
D = json.load(open(f'{ROOT}/out/set_events.json'))
FEAT = np.load(f'{ROOT}/out/features.npz')
BT = np.array(D['bars']); NB = len(BT) - 1
T = np.arange(NF) / FPS
EV = D['events']
TRK = {t['id']: t for t in D['tracks']}

def bar_at(t): return np.interp(t, BT, np.arange(NB + 1))
def t_at_bar(b): return np.interp(b, np.arange(NB + 1), BT)
def track_bar0(tid): return int(round(float(bar_at(TRK[tid]['start']))))
def tb(tid, local): return float(t_at_bar(track_bar0(tid) + local))     # time of a track-local bar

def onsets(pred):
    e = [x for x in EV if pred(x)]
    e.sort(key=lambda x: x[0])
    return np.array([x[0] for x in e]), np.array([x[1] for x in e]), np.array([x[5] for x in e]), \
           np.array([x[4] if x[4] is not None else -1 for x in e], float)

def env_decay(t0, vel, tau, attack=0.008):
    """max over notes of vel*exp(-(t-t0)/tau), with a short linear attack. Exact at every frame time."""
    out = np.zeros(NF, np.float32)
    if len(t0) == 0: return out
    idx = np.searchsorted(t0, T, side='right') - 1           # last onset at or before each frame
    # consider the last 6 onsets (fast notes overlap); take the max
    for k in range(6):
        j = idx - k
        ok = j >= 0
        jj = np.clip(j, 0, None)
        dt = T - t0[jj]
        v = vel[jj] * np.exp(-np.maximum(dt - attack, 0) / tau) * np.clip(dt / attack, 0, 1)
        out = np.maximum(out, np.where(ok, v, 0).astype(np.float32))
    # the next onset may start within one frame: include notes starting within (t, t+attack) not needed at 30 fps
    return out

def env_hold(t0, dur, vel, rel=0.25):
    out = np.zeros(NF, np.float32)
    for a, d, v in zip(t0, dur, vel):
        i0 = int(a * FPS); i1 = min(NF, int((a + d + rel * 5) * FPS) + 1)
        if i0 >= NF: continue
        tt = T[i0:i1]
        e = np.where(tt < a + d, 1.0, np.exp(-(tt - a - d) / rel)) * v * (tt >= a)
        out[i0:i1] = np.maximum(out[i0:i1], e)
    return out

def last_pitch(t0, pitch, default=60.0):
    idx = np.searchsorted(t0, T, side='right') - 1
    p = np.where(idx >= 0, pitch[np.clip(idx, 0, None)] if len(pitch) else default, default)
    return p.astype(np.float32)

def count_before(t0):
    return np.searchsorted(t0, T, side='right').astype(np.float32)

def smooth(x, sec):
    n = max(1, int(sec * FPS)); k = np.ones(n) / n
    return np.convolve(np.pad(x, (n, n), mode='edge'), k, mode='same')[n:-n].astype(np.float32)

def follow(x, att, rel):
    """one-pole envelope follower with separate attack/release (seconds)"""
    a = math.exp(-1 / (att * FPS)); r = math.exp(-1 / (rel * FPS))
    y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x):
        c = a if v > s else r
        s = c * s + (1 - c) * v; y[i] = s
    return y.astype(np.float32)

U = {}
U['uTime'] = T.astype(np.float32)
bar = bar_at(T); U['uBar'] = bar.astype(np.float32)
U['uBeat'] = (bar * 4).astype(np.float32)
bpm = 240.0 / np.diff(BT); U['uBpm'] = np.interp(bar, np.arange(NB) + 0.5, bpm).astype(np.float32)

# loudness features (dB-ish RMS per group) -> 0..1
for k, name in [('kick', 'uKickRms'), ('low', 'uLow'), ('drums', 'uDrums'), ('music', 'uMusic'), ('fx', 'uFx')]:
    x = FEAT[k][:NF].astype(np.float64)
    if len(x) < NF: x = np.pad(x, (0, NF - len(x)), mode='edge')
    db = 20 * np.log10(np.maximum(x, 1e-6)) if x.max() < 10 else x
    lo, hi = np.percentile(db, 5), np.percentile(db, 99.5)
    U[name] = np.clip((db - lo) / (hi - lo), 0, 1).astype(np.float32)

lay = lambda L: (lambda e: e[3] in L)
thm = lambda L: (lambda e: e[6] in L)
t0, d0, v0, p0 = onsets(lay(('kick',)))
U['uKick'] = env_decay(t0, np.ones_like(v0), 0.16)
U['uKickS'] = env_decay(t0, np.ones_like(v0), 0.45)
U['uKickN'] = count_before(t0)
t0, d0, v0, p0 = onsets(lay(('clap',)));  U['uClap'] = env_decay(t0, v0 / max(v0.max(), 1e-6), 0.12)
t0, d0, v0, p0 = onsets(lay(('hat',)));   U['uHat'] = env_decay(t0, v0 / max(v0.max(), 1e-6), 0.05)
t0, d0, v0, p0 = onsets(lay(('perc', 'hands', 'tabla'))); U['uPerc'] = env_decay(t0, v0 / max(v0.max(), 1e-6), 0.08)
t0, d0, v0, p0 = onsets(lay(('bass',)));  U['uBass'] = env_decay(t0, np.ones_like(v0), 0.12); U['uBassPitch'] = last_pitch(t0, p0, 40)
t0, d0, v0, p0 = onsets(lay(('crash', 'impact'))); U['uImpact'] = env_decay(t0, np.ones_like(v0), 1.2)
t0, d0, v0, p0 = onsets(lay(('riser',))); U['uRiser'] = env_hold(t0, d0, np.ones_like(v0), 0.3)
t0, d0, v0, p0 = onsets(lay(('pad', 'keys'))); U['uPad'] = env_hold(t0, d0, np.ones_like(v0), 1.0)
t0, d0, v0, p0 = onsets(lay(('hoover', 'siren', 'zap'))); U['uHoover'] = env_hold(t0, d0, np.ones_like(v0), 0.2)
t0, d0, v0, p0 = onsets(lay(('gate',))); U['uGate'] = env_decay(t0, np.ones_like(v0), 0.07)

THEMES = dict(Call=('call', 'response', 'answer', 't1answer', 'psyanswer'), Anthem=('anthem',), Acid=('acid',),
              Pulse=('pulse', 'sigh'), Psy=('psyriff', 'goa'), Stab=('stab', 'clap12', 'metal', 'hey'),
              Roll=('roll', 'undertow'), Drum=('tom3', 'loop3', 'ritual', 'dha', 'dhin', 'ta', 'tin', 'ti', 'ra', 'ki', 'te'),
              Tihai=('tihai',), Phase=('phase',), Alaap=('alaap',), Rave=('hoover', 'screech'), Prog=('prog',))
for name, th in THEMES.items():
    t0, d0, v0, p0 = onsets(thm(th))
    vn = v0 / max(v0.max(), 1e-6) if len(v0) else v0
    U['u' + name] = env_decay(t0, vn, 0.22)
    U['u' + name + 'H'] = env_hold(t0, d0, vn, 0.25)
    U['u' + name + 'P'] = last_pitch(t0, p0, 60)
    U['u' + name + 'N'] = count_before(t0)
# the call alone (not the answers): who is calling
t0, d0, v0, p0 = onsets(thm(('call',))); U['uCallOnly'] = env_decay(t0, np.ones_like(v0), 0.3)
t0, d0, v0, p0 = onsets(thm(('response', 'answer', 't1answer', 'psyanswer'))); U['uAnswer'] = env_decay(t0, np.ones_like(v0), 0.3)
# lead melodic voices
t0, d0, v0, p0 = onsets(lay(('lead', 'lead2', 'vox', 'pluck', 'arp', 'sitar', 'bell')))
U['uMel'] = env_decay(t0, v0 / max(v0.max(), 1e-6), 0.18); U['uMelP'] = last_pitch(t0, p0, 64)
t0, d0, v0, p0 = onsets(lay(('bell',))); U['uBell'] = env_decay(t0, np.ones_like(v0), 2.5)

# the context: every note is a token. filled fraction, and (at the end) forgotten fraction
allt = np.sort(np.array([e[0] for e in EV]))
U['uCtx'] = (count_before(allt) / len(allt)).astype(np.float32)
f0, f1 = tb(19, 64), tb(19, 150)
U['uForget'] = np.clip((T - f0) / (f1 - f0), 0, 1).astype(np.float32) ** 1.3

# energy: smoothed drum+kick+low loudness, 0..1
eng = 0.45 * U['uKickRms'] + 0.3 * U['uDrums'] + 0.25 * U['uLow']
eng = follow(eng, 0.5, 2.5)
lo, hi = np.percentile(eng, 3), np.percentile(eng, 98)
U['uEnergy'] = np.clip((eng - lo) / (hi - lo), 0, 1).astype(np.float32)
U['uMusicS'] = follow(U['uMusic'], 0.3, 1.5)

# sections: progress, builds, drops (a drop = section start where energy jumps)
secs = D['sections']
sec_e = []
for s in secs:
    i0, i1 = int(s[2] * FPS), min(NF, int(s[3] * FPS))
    sec_e.append(float(np.mean(0.5 * U['uKickRms'][i0:i1] + 0.5 * U['uDrums'][i0:i1])) if i1 > i0 else 0)
BUILD = ('build', 'tension', 'lift', 'the spin', 'rhythm becomes pitch', 'scream', 'layakari', 'hush')
U['uBuild'] = np.zeros(NF, np.float32); U['uDrop'] = np.zeros(NF, np.float32); U['uSecProg'] = np.zeros(NF, np.float32)
drops = []
prev_e = {}
for k, s in enumerate(secs):
    tid, name, a, b = s[0], s[1], s[2], s[3]
    i0, i1 = int(a * FPS), min(NF, int(b * FPS))
    if i1 <= i0: continue
    U['uSecProg'][i0:i1] = np.linspace(0, 1, i1 - i0)
    if any(w in name for w in BUILD): U['uBuild'][i0:i1] = np.maximum(U['uBuild'][i0:i1], np.linspace(0, 1, i1 - i0) ** 1.5)
    pe = prev_e.get(tid)
    if pe is not None and sec_e[k] - pe > 0.12 and sec_e[k] > 0.45: drops.append((a, tid, name))
    prev_e[tid] = sec_e[k]
for a, tid, name in drops:
    i0 = int(a * FPS); n = int(12 * FPS)
    i1 = min(NF, i0 + n); x = np.arange(i1 - i0) / FPS
    U['uDrop'][i0:i1] = np.maximum(U['uDrop'][i0:i1], np.exp(-x / 2.5))

# track id + progress (by track "ownership": the swap point of each transition)
starts = [TRK[i]['start'] for i in range(1, 20)]
U['uTrackProg'] = np.zeros(NF, np.float32)

if __name__ == '__main__':
    os.makedirs(f'{ROOT}/film/out', exist_ok=True)
    shutil.copy(f'{ROOT}/out/set_events.json', f'{ROOT}/film/out/set_events.json')   # the film folder travels alone
    np.savez_compressed(f'{ROOT}/film/out/u.npz', **U)
    print(len(U), 'uniforms', NF, 'frames')
    for a, tid, name in drops: print(f'drop {int(a//60)}:{a%60:04.1f} t{tid} {name}')
    for k in ['uEnergy', 'uKick', 'uCall', 'uAnthem', 'uCtx', 'uMusic', 'uLow']:
        print(k, float(U[k].min()), float(U[k].mean()), float(U[k].max()))

def onset_table(pred, pitch=False):
    t0, d0, v0, p0 = onsets(pred)
    return t0.astype(np.float64), p0.astype(np.float32)
ON = {}
ON['on_kick'], _ = onset_table(lay(('kick',)))
ON['on_call'], ON['on_call_p'] = onset_table(thm(('call',)))
ON['on_ans'], ON['on_ans_p'] = onset_table(thm(('response', 'answer', 't1answer', 'psyanswer')))
ON['on_acid'], ON['on_acid_p'] = onset_table(thm(('acid',)))
ON['on_anthem'], ON['on_anthem_p'] = onset_table(thm(('anthem',)))
if __name__ == '__main__':
    np.savez_compressed(f'{ROOT}/film/out/onsets.npz', **ON)
    print({k: len(v) for k, v in ON.items()})
