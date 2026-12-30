# LONG CONTEXT engine core: global tempo map, track buffers, placement, automation, event log.
import numpy as np, json, os
SR = 44100
A4 = 440.0
def hz(m): return A4 * 2 ** ((np.asarray(m, dtype=float) - 69) / 12)
def db(v): return 10 ** (np.asarray(v) / 20)

NOTE = {n: i for i, n in enumerate(['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'])}
NOTE.update({'Db': 1, 'Eb': 3, 'Gb': 6, 'Ab': 8, 'Bb': 10})
def midi(name):
    """'A4' -> 69, 'F#2' -> 42"""
    p, o = (name[:2], name[2:]) if len(name) > 2 and name[1] in '#b' else (name[:1], name[1:])
    return NOTE[p] + 12 * (int(o) + 1)

MINOR = [0, 2, 3, 5, 7, 8, 10]
def chord_tones(root, kind='m'):
    iv = {'m': [0, 3, 7], 'M': [0, 4, 7], 'm7': [0, 3, 7, 10], 'M7': [0, 4, 7, 11], '7': [0, 4, 7, 10], 'sus2': [0, 2, 7],
          'sus4': [0, 5, 7], 'add9': [0, 4, 7, 14], 'm9': [0, 3, 7, 10, 14], '5': [0, 7]}[kind]
    return [root + i for i in iv]


class TempoMap:
    """piecewise-linear BPM over global bars; time(bar) integrates exactly on a 1/64-bar grid"""
    RES = 64
    def __init__(self, keys, total_bars):
        self.keys = keys; self.total = total_bars
        g = np.arange(0, total_bars * self.RES + 2) / self.RES
        bpm = np.interp(g, [k[0] for k in keys], [k[1] for k in keys])
        dt = 4 * 60 / bpm / self.RES                      # seconds per grid cell (4 beats per bar)
        mid = (dt[:-1] + dt[1:]) / 2
        self.tg = np.concatenate([[0.0], np.cumsum(mid)])
        self.grid = g
    def time(self, bar): return np.interp(np.asarray(bar, dtype=float) * self.RES, np.arange(len(self.tg)), self.tg)
    def bpm(self, bar): return np.interp(bar, [k[0] for k in self.keys], [k[1] for k in self.keys])
    def bar_at(self, t): return np.interp(t, self.tg, self.grid)


class Track:
    """A track lives on the global grid at start_bar. Positions inside it are local bars (floats: bar + step/16)."""
    def __init__(self, tm, tid, name, start_bar, bars, key, tail=6.0, seed=0):
        self.tm, self.id, self.name, self.b0, self.bars, self.key = tm, tid, name, start_bar, bars, key
        self.t0 = float(tm.time(start_bar)); self.t_end = float(tm.time(start_bar + bars))
        self.n = int((self.t_end - self.t0 + tail) * SR)
        self.bus = {}
        self.events = []
        self.kicks = []          # local sample index of every kick (for sidechain)
        self.rng = np.random.default_rng(seed + 1000 * tid)
        self.sections = []
    # ---------------- time
    def t(self, pos): return self.tm.time(self.b0 + np.asarray(pos, dtype=float)) - self.t0
    def s(self, pos): return int(round(float(self.t(pos)) * SR))
    def bpm(self, pos=0): return float(self.tm.bpm(self.b0 + pos))
    def beat(self, pos=0): return 60.0 / self.bpm(pos)
    def dur(self, pos, length): return float(self.t(pos + length) - self.t(pos))     # seconds of `length` bars from pos
    def section(self, name, a, z): self.sections.append((name, a, z))
    # ---------------- buffers
    def B(self, name, stereo=True):
        if name not in self.bus: self.bus[name] = np.zeros((2, self.n) if stereo else self.n, dtype=np.float32)
        return self.bus[name]
    def add(self, bus, sig, pos, gain=1.0, pan=0.0, at_sample=None):
        """place signal (mono or (2,n)) at local bar position"""
        i = self.s(pos) if at_sample is None else at_sample
        if i >= self.n or gain == 0: return
        sig = np.asarray(sig)
        L = sig.shape[-1]; j = min(self.n, i + L)
        if i < 0: sig = sig[..., -i:]; L = sig.shape[-1]; i = 0; j = min(self.n, L)
        buf = self.B(bus, stereo=True)
        if sig.ndim == 1:
            gl, gr = np.cos((pan + 1) * np.pi / 4) * 1.4142, np.sin((pan + 1) * np.pi / 4) * 1.4142
            buf[0, i:j] += (sig[:j - i] * gain * gl).astype(np.float32)
            buf[1, i:j] += (sig[:j - i] * gain * gr).astype(np.float32)
        else:
            buf[:, i:j] += (sig[:, :j - i] * gain).astype(np.float32)
    def log(self, pos, length, layer, pitch=None, vel=1.0, theme=None, extra=None):
        e = [round(float(self.t(pos)) + self.t0, 4), round(self.dur(pos, length), 4), self.id, layer,
             None if pitch is None else (round(float(pitch), 2)), round(float(vel), 3), theme]
        if extra is not None: e.append(extra)
        self.events.append(e)
    # ---------------- automation: breakpoints in local bars -> per-sample curve
    def curve(self, points, n=None, default=None, shape=None):
        """points: [(pos, value), ...] linear between; held outside"""
        n = self.n if n is None else n
        if not points: return np.full(n, default if default is not None else 0.0)
        xs = np.array([self.s(p) for p, _ in points], dtype=float); ys = np.array([v for _, v in points], dtype=float)
        return np.interp(np.arange(n), xs, ys)
    def save_events(self, path):
        json.dump({'id': self.id, 'name': self.name, 'b0': self.b0, 'bars': self.bars, 't0': self.t0, 't_end': self.t_end,
                   'key': self.key, 'sections': [(nm, float(self.t(a)) + self.t0, float(self.t(z)) + self.t0, a, z) for nm, a, z in self.sections],
                   'events': self.events}, open(path, 'w'))


def euclid(k, n, rot=0):
    """Bjorklund pattern as list of 0/1"""
    pat = [1 if (i * k) % n < k else 0 for i in range(n)]
    return pat[-rot:] + pat[:-rot] if rot else pat
