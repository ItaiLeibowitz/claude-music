# Assemble the 19 tracks into one continuous set, the way a DJ would on a 4-deck mixer: every track's five group stems
# (kick, low, drums, music, fx) go on one timeline, and each overlap gets a transition: the incoming kick plays low-cut
# until the swap bar, the basslines swap on the bar (never two basslines at once), outgoing drums and music fade after the
# swap with a rising high-pass, incoming music fades in under a falling high-pass. Tracks a key apart that would clash
# get a "cut" (music does not overlap); designed joins (Breath -> Anthem) play at unity.
# Writes out/premaster.f32 (raw float32 stereo interleaved), out/features.npz (30 fps per-group levels), out/set_events.json
import sys, os, json, time, numpy as np, soundfile as sf, pyloudnorm as pyln
from pedalboard import Pedalboard, HighShelfFilter, LowShelfFilter, Gain
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from numba import njit
from setlist import TRACKS, TM, TOTAL_BARS
SR = 44100; FPS = 30
GROUPS = ('kick', 'low', 'drums', 'music', 'fx')
# loudness arc for the drops (dB relative): the night gets a little louder as it goes, the closer settles
ARC = {1: -1.5, 2: -1.3, 3: -1.1, 4: -1.0, 5: -0.8, 6: -0.8, 7: -0.6, 8: -0.6, 9: -0.4, 10: -0.3, 11: -0.4, 12: -0.2, 13: -0.2,
       14: -0.6, 15: 0.0, 16: 0.0, 17: 0.0, 18: 0.2, 19: -0.8}
# transitions, keyed by the incoming track: sw = swap bar (in the incoming track), mode blend | cut | join
# whole-set tonal balance at the group level (tools/groupbands.py: the drums group owned 79-99 % of 4-16 kHz, which sat
# 5-14 dB above a club reference; the sub octave was ~3 dB light)
GROUP_EQ = {'drums': Pedalboard([HighShelfFilter(6500, -4.0, 0.7), HighShelfFilter(13000, -2.0, 0.7)]),
            'low': Pedalboard([LowShelfFilter(70, 2.0, 0.7)]), 'fx': Pedalboard([HighShelfFilter(9000, -3.0, 0.7)])}
TRANS = {11: dict(sw=24), 12: dict(sw=24), 13: dict(mode='cut'), 14: dict(mode='join'), 15: dict(mode='join')}

@njit(cache=True)
def svf_hp(x, fc, q):
    n = x.shape[0]; y = np.empty(n, dtype=np.float32); ic1 = 0.0; ic2 = 0.0; kk = 1.0 / q
    for i in range(n):
        f = fc[i]
        if f < 10.0: f = 10.0
        g = np.tan(np.pi * f / SR)
        a1 = 1.0 / (1.0 + g * (g + kk)); a2 = g * a1; a3 = g * a2
        v0 = x[i]; v3 = v0 - ic2
        v1 = a1 * ic1 + a2 * v3; v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2.0 * v1 - ic1; ic2 = 2.0 * v2 - ic2
        y[i] = v0 - kk * v1 - v2
    return y

def hp24(x, fc):
    """x (n, 2), fc per-sample: two cascaded 12 dB stages = 24 dB/oct DJ-style cut"""
    out = np.empty_like(x)
    for c in range(2): out[:, c] = svf_hp(svf_hp(np.ascontiguousarray(x[:, c]), fc, 0.707), fc, 0.707)
    return out

def S(bar): return int(round(TM.time(bar) * SR))
def ramp(n, a, b, shape='cos'):
    t = np.linspace(0, 1, max(n, 1))
    if shape == 'cos': t = 0.5 - 0.5 * np.cos(np.pi * t)
    return (a + (b - a) * t).astype(np.float32)

def env_segments(n0, n1, pts):
    """piecewise-linear (cos-eased) envelope over global samples [n0, n1) from [(sample, value), ...]"""
    e = np.ones(n1 - n0, dtype=np.float32)
    for (sa, va), (sb, vb) in zip(pts[:-1], pts[1:]):
        i, j = max(sa - n0, 0), min(sb - n0, n1 - n0)
        if j > i: e[i:j] = ramp(sb - sa, va, vb)[i - (sa - n0): j - (sa - n0)]
    last_s, last_v = pts[-1]
    if last_s - n0 < n1 - n0: e[max(last_s - n0, 0):] = last_v
    first_s, first_v = pts[0]
    if first_s > n0: e[:first_s - n0] = first_v
    return e

def track_loudness(G, t):
    """loudest 16-bar window (LUFS) of a track's own sum"""
    x = sum(G.values()); meter = pyln.Meter(SR); best = -99
    s, L = t[3], t[4]; t0 = TM.time(s)
    for a in range(0, L - 15, 8):
        i, j = int((TM.time(s + a) - t0) * SR), int((TM.time(s + a + 16) - t0) * SR)
        best = max(best, meter.integrated_loudness(x[i:j]))
    return best

def main():
    t_ = time.time()
    N = S(TOTAL_BARS) + 12 * SR
    mix = np.lib.format.open_memmap('out/premaster.npy', mode='w+', dtype=np.float32, shape=(N, 2))
    nf = N // (SR // FPS) + 1; hop = SR // FPS
    feat = {g: np.zeros(nf, dtype=np.float64) for g in GROUPS}
    events = []; sections = []; info = []
    REF = None
    for k, t in enumerate(TRACKS):
        tid, mod, nm, s, L, key = t
        G = {g: sf.read(f'stems/{mod}/{g}.wav', dtype='float32')[0] for g in GROUPS}
        for g, fx in GROUP_EQ.items(): G[g] = np.ascontiguousarray(fx(G[g].T, SR).T)
        n = len(G['kick']); a0 = S(s)
        lufs = track_loudness(G, t)
        if REF is None: REF = lufs - ARC[tid]
        gain = 10 ** ((REF + ARC[tid] - lufs) / 20)
        # ---- incoming side (this track vs the previous one)
        if k > 0:
            prev = TRACKS[k - 1]; ov = prev[3] + prev[4] - s
            cfg = TRANS.get(tid, {}); mode = cfg.get('mode', 'blend'); sw = cfg.get('sw', ov // 2)
            if mode != 'join':
                g0, gs, g1 = S(s), S(s + sw), S(s + ov); hb = S(s + sw + 0.5) - gs
                m = g1 - g0 + hb
                w = env_segments(g0, g0 + m, [(gs - hb // 2, 0.0), (gs + hb // 2, 1.0)])          # 0 before the swap, 1 after
                seg = slice(0, m)
                kk = G['kick'][seg]; hpk = hp24(kk, np.full(m, 180.0, np.float32))
                lift = env_segments(g0, g0 + m, [(g0, 0.55), (gs, 0.8)])
                G['kick'][seg] = kk * w[:, None] + hpk * ((1 - w) * lift)[:, None]
                G['low'][seg] *= w[:, None]
                G['drums'][seg] *= env_segments(g0, g0 + m, [(g0, 0.5), (gs, 1.0)])[:, None]
                if mode == 'blend':
                    e = env_segments(g0, g0 + m, [(g0, 0.0), (gs, 1.0)])
                    fc = env_segments(g0, g0 + m, [(g0, 500.0), (gs, 15.0)])
                else:
                    e = env_segments(g0, g0 + m, [(gs, 0.0), (S(s + sw + 2), 1.0)]); fc = np.full(m, 15.0, np.float32)
                G['music'][seg] = hp24(G['music'][seg], fc) * e[:, None]
        # ---- outgoing side (this track vs the next one)
        if k + 1 < len(TRACKS):
            nxt = TRACKS[k + 1]; ov = s + L - nxt[3]
            cfg = TRANS.get(nxt[0], {}); mode = cfg.get('mode', 'blend'); sw = cfg.get('sw', ov // 2)
            if mode != 'join':
                b0 = nxt[3]
                g0, gs, g1 = S(b0), S(b0 + sw), S(b0 + ov); hb = S(b0 + sw + 0.5) - gs
                i0 = g0 - a0; m = n - i0
                w = env_segments(g0, g0 + m, [(gs - hb // 2, 1.0), (gs + hb // 2, 0.0)])          # 1 before the swap, 0 after
                fade = env_segments(g0, g0 + m, [(gs, 1.0), (g1, 0.0)])
                seg = slice(i0, n)
                kk = G['kick'][seg]; hpk = hp24(kk, np.full(m, 180.0, np.float32))
                G['kick'][seg] = kk * w[:, None] + hpk * ((1 - w) * fade * 0.8)[:, None]
                G['low'][seg] *= w[:, None]
                G['drums'][seg] *= fade[:, None]
                if mode == 'blend':
                    fc = env_segments(g0, g0 + m, [(gs, 15.0), (g1, 450.0)])
                    G['music'][seg] = hp24(G['music'][seg], fc) * env_segments(g0, g0 + m, [(gs, 1.0), (g1, 0.0)])[:, None]
                else:
                    G['music'][seg] *= env_segments(g0, g0 + m, [(S(b0 + sw - 4), 1.0), (S(b0 + sw + 2), 0.0)])[:, None]
        # ---- place
        j = min(N, a0 + n)
        for g in GROUPS:
            y = G[g][:j - a0] * gain
            mix[a0:j] += y
            # per-frame energy for the visuals
            e = np.concatenate([np.zeros(a0 % hop), (y.astype(np.float64) ** 2).mean(axis=1)])
            nfr = len(e) // hop; f0 = a0 // hop
            feat[g][f0:f0 + nfr] += e[:nfr * hop].reshape(nfr, hop).mean(axis=1)
        ev = json.load(open(f'stems/{mod}/events.json'))
        for e_ in ev['events']: events.append(e_)
        for sec in ev['sections']: sections.append([tid] + list(sec))
        info.append(dict(id=tid, name=nm, key=key, start=TM.time(s), end=TM.time(s + L), bars=L, bpm0=float(TM.bpm(s)),
                         bpm1=float(TM.bpm(s + L - 1)), gain_db=float(20 * np.log10(gain)), lufs16=float(lufs)))
        print(f'T{tid:02d} {nm:18s} placed at {TM.time(s)/60:6.2f} min, loudest16 {lufs:6.1f} LUFS, gain {20*np.log10(gain):+5.1f} dB  ({time.time()-t_:.0f}s)', flush=True)
        del G
    mix.flush()
    np.savez('out/features.npz', fps=FPS, **{g: np.sqrt(v).astype(np.float32) for g, v in feat.items()})
    events.sort(key=lambda e: e[0])
    json.dump(dict(tracks=info, sections=sections, events=events, total=TM.time(TOTAL_BARS),
                   bars=[float(TM.time(b)) for b in range(TOTAL_BARS + 1)]), open('out/set_events.json', 'w'))
    print('done', N / SR / 60, 'min', f'{time.time()-t_:.0f}s')

if __name__ == '__main__':
    main()
