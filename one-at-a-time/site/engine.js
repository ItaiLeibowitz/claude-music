// engine.js: a wheel that clicks, and a throat for the clicks to go through.
// The same model as the film: C, E and G click 4, 5 and 6 times per turn of the wheel.
// Nothing here is a recording. Slow = clicks. Fast = a voice.
class Engine {
  constructor(sr, sound = true) {
    this.sr = sr; this.sound = sound;
    this.P = 0.999;                 // clicks so far
    this.L = 0;                     // speed, in doublings of one click a second
    this.target = 0; this.held = false; this.vowel = 2; this.vowelNow = 2;
    this.on = [1, 0, 0]; this.gain = [1, 0, 0];
    this.t = 0;
    this.q = [1, 1.25, 1.5];
    this.J = 4;
    this.lo = [1.0, 1.22, 1.42]; this.hi = [1.03, 1.11, 1.16];
    this.pan0 = [0, -.34, .34];
    this.S = [];
    const rnd = (s => () => (s = (s * 16807) % 2147483647) / 2147483647)(4242);
    this.rnd = rnd;
    for (let v = 0; v < 3; v++) for (let j = 0; j < this.J; j++)
      this.S.push({ v, j, k: null, det: j ? 1 + .03 * (rnd() * 2 - 1) * 1.6 : 1, vib: 5.2 + .5 * rnd(), ph: rnd() * 6.28, w: [rnd() * 6.28, rnd() * 6.28, rnd() * 6.28],
        pan: this.pan0[v] + (j ? .5 * (j / (this.J - 1) - .5) : 0), tab: new Float32Array(1), key: '' });
    this.grains = []; this.lows = [];
    this.tocks = this.q.map((_, v) => this.tock(v));
    this.events = [];
  }
  static cal(v, f) {                 // how loud each mouth shape is at each pitch, measured from the film's voice
    const F = Engine.CF, c = i => { const T = Engine.CAL[i]; if (f <= F[0]) return T[0]; for (let k = 1; k < F.length; k++) if (f < F[k]) { const u = Math.log(f / F[k - 1]) / Math.log(F[k] / F[k - 1]); return T[k - 1] * (1 - u) + T[k] * u; } return T[T.length - 1]; };
    const i = Math.min(3, Math.floor(v)), u = v - i; return c(i) * (1 - u) + c(i + 1) * u;
  }
  static shape(v) { const i = Math.min(3, Math.floor(v)), u = v - i; return Engine.FM[i].map((a, k) => a * (1 - u) + Engine.FM[i + 1][k] * u); }

  tock(v) {                          // the bare click, through a small wooden mouth
    const sr = this.sr, n = Math.floor(.11 * sr), o = new Float32Array(n), s = this.lo[v], b = 172 * [1, 1.25, 1.5][v];
    for (const [f, bw, a, ta] of [[690 * s, 95, 1, .00012], [1120 * s, 120, .62, .00012], [2560, 160, .3, .00012], [3300, 210, .2, .00012], [4300, 300, .12, .00012], [6900, 900, .1, .00012], [b, 34, .55, .0008], [b * 2.02, 60, .3, .0006]])
      for (let i = 0; i < n; i++) { const t = i / sr; o[i] += a * (t < ta ? .5 - .5 * Math.cos(Math.PI * t / ta) : 1) * Math.exp(-Math.PI * bw * t) * Math.sin(2 * Math.PI * f * t); }
    return o;
  }
  table(s, f0, shape, scale, attack) {   // one click, through the whole throat
    const NP = 12, NF = 7, F = [], B = [];
    for (let i = 0; i < 5; i++) F[i] = shape[i] * scale;
    F[0] = Math.max(F[0], f0 * 1.06); F[1] = Math.max(F[1], F[0] * 1.25);
    B[0] = 62 + .06 * F[0]; B[1] = 66 + .03 * F[1]; B[2] = 85 + .024 * F[2]; B[3] = 120 + .02 * F[3]; B[4] = 150 + .02 * F[4];
    for (let i = 5; i < NP; i++) { F[i] = F[4] + (i - 4) * 1020; B[i] = 220 + 60 * (i - 5); }
    const sr = this.sr, n = Math.floor(.034 * sr), o = s.tab.length === n ? s.tab.fill(0) : new Float32Array(n), fg = Math.max(f0 * 1.15, 90);
    for (let i = 0; i < NF; i++) {
      const pr = -Math.PI * B[i], pi = 2 * Math.PI * F[i]; let re = (pr * pr + pi * pi) / (2 * pi), im = 0;
      for (let k = 0; k < NP; k++) if (k !== i) {
        const kr = -Math.PI * B[k], ki = 2 * Math.PI * F[k], m2 = kr * kr + ki * ki, ar = pr - kr, ai = pi - ki, bi = pi + ki;
        const dr = ar * ar - ai * bi, di = ar * bi + ai * ar, d2 = dr * dr + di * di, qr = m2 * dr / d2, qi = -m2 * di / d2;
        [re, im] = [re * qr - im * qi, re * qi + im * qr];
      }
      const f = F[i]; if (f > sr * .45) continue;
      const a = 2 * Math.hypot(re, im) * (f / fg) / (1 + (f / fg) ** 2) / Math.sqrt(1 + (f / 2600) ** 2) / 900, ph = Math.atan2(im, re);
      const w = 2 * Math.PI * f / sr, e = Math.exp(pr / sr), zr = e * Math.cos(w), zi = e * Math.sin(w); let c = a * Math.sin(ph), d = a * Math.cos(ph);
      for (let j = 0; j < n; j++) { o[j] += c; const c2 = c * zr + d * zi; d = d * zr - c * zi; c = c2; }
    }
    const na = Math.floor(attack * sr); for (let j = 0; j < na; j++) o[j] *= .5 - .5 * Math.cos(Math.PI * j / na);
    const nf = Math.floor(.006 * sr); for (let j = 0; j < nf; j++) o[n - 1 - j] *= j / nf;
    s.tab = o;
  }
  level(L) { const X = [0, 3, 4.3, 5.5, 6.5, 8.6], Y = [-3, -4.5, -5.5, -3, -4, -2.5]; if (L <= 0) return Y[0]; for (let i = 1; i < 6; i++) if (L < X[i]) return Y[i - 1] + (Y[i] - Y[i - 1]) * (L - X[i - 1]) / (X[i] - X[i - 1]); return Y[5]; }

  process(outL, outR, n) {
    const sr = this.sr, dt = n / sr, L0 = this.L;
    // hold: chase the hand. let go: a heavy wheel with a little friction
    if (this.held) this.L += (this.target - this.L) * (1 - Math.exp(-dt / .16));
    else this.L = Math.max(0, this.L - dt * (.35 + .95 * Math.min(1, this.L / 4)));
    this.vowelNow += (this.vowel - this.vowelNow) * (1 - Math.exp(-dt / .09));
    for (let v = 0; v < 3; v++) this.gain[v] += (this.on[v] - this.gain[v]) * (1 - Math.exp(-dt / .08));
    const r0 = 2 ** L0, r1 = 2 ** this.L, clamp = x => Math.max(0, Math.min(1, x)), sm = x => { x = clamp(x); return x * x * (3 - 2 * x); };
    const blend = sm((this.L - 5.6) / 1.9), wander = clamp((this.L - 4.6) / 2.4), vibA = clamp((this.L - 7) / .8);
    const dP = (r0 + r1) / 2 * dt, P0 = this.P, P1 = P0 + dP, t0 = this.t;
    const shape = Engine.shape(this.vowelNow);
    const del = (s, t) => s.j ? .16 * wander * (Math.sin(t * .9 + s.w[0]) + .7 * Math.sin(t * 1.7 + s.w[1]) + .5 * Math.sin(t * 2.9 + s.w[2])) + .11 * vibA * Math.sin(6.283 * s.vib * t + s.ph) : 0;
    for (const s of this.S) {
      const q = this.q[s.v], f = r1 * q, Lr = Math.log2(f);
      const a = P0 * q + del(s, t0), b = P1 * q + del(s, t0 + dt);
      if (s.k === null) s.k = Math.floor(a);
      const fade = (s.j ? clamp(Lr - 5.2 - .35 * s.j) : 1) * this.gain[s.v];
      const kEnd = Math.floor(b);
      if (kEnd > s.k && fade > .004) {
        const scale = (this.lo[s.v] * (1 - blend) + this.hi[s.v] * blend) * (1 + (s.det - 1) * blend);
        const lv = this.level(Lr), fe = Math.max(f / scale, 50), un = 1 / Math.sqrt(1 + (this.J - 1) * blend);
        if (this.sound) {
          const key = (this.vowelNow.toFixed(2)) + '|' + (Math.round(Lr * 12)) + '|' + scale.toFixed(2);
          if (key !== s.key) { this.table(s, f, shape, scale, .0003 + .0006 * clamp((f - 20) / 80)); s.key = key; }
        }
        const gv = 10 ** ((lv - Engine.cal(this.vowelNow, fe)) / 20) * fade * un;
        const lowA = 10 ** ((lv - 7 - 2 * s.v) / 20) * 3.3 * fade * clamp((Lr - 4) / 1.5) * un, tk = clamp((26 - f) / 18) * 10 ** (lv / 20) * 1.15 * fade;
        for (let k = s.k + 1; k <= kEnd; k++) {
          const u = Math.max(0, Math.min(1, (k - a) / (b - a || 1))), at = u * n, sh = 1 + .05 * (this.rnd() * 2 - 1);
          this.events.push(t0 + u * dt, (P0 + dP * u) / 4, s.v, s.j, f, fade * (s.j ? .67 : 1));
          if (!this.sound) continue;
          this.grains.push({ tab: s.tab, at, i: 0, g: gv * sh, l: Math.cos((s.pan + 1) * Math.PI / 4) * 1.19, r: Math.sin((s.pan + 1) * Math.PI / 4) * 1.19 });
          if (s.j === 0 && tk > .001) this.grains.push({ tab: this.tocks[s.v], at, i: 0, g: tk, l: Math.cos((s.pan * 1.2 + 1) * Math.PI / 4) * 1.19, r: Math.sin((s.pan * 1.2 + 1) * Math.PI / 4) * 1.19 });
          if (lowA > .001) {
            const fg = Math.max(f * 1.04, 95), bw = Math.max(f * .75, 80), w = 2 * Math.PI * fg / sr, e = Math.exp(-Math.PI * bw / sr);
            this.lows.push({ at, i: 0, n: Math.floor(6.2 / (Math.PI * bw) * sr), c: Math.sin(-2.1) * lowA * sh, d: Math.cos(-2.1) * lowA * sh, zr: e * Math.cos(w), zi: e * Math.sin(w), l: Math.cos((s.pan + 1) * Math.PI / 4), r: Math.sin((s.pan + 1) * Math.PI / 4) });
          }
        }
      }
      s.k = kEnd;
    }
    this.P = P1; this.t = t0 + dt;
    if (!this.sound) return;
    outL.fill(0); outR.fill(0);
    const keep = [];
    for (const g of this.grains) {
      const T = g.tab, N = T.length; let s = g.i ? 0 : Math.ceil(g.at), pos = g.i ? g.i : s - g.at; const fr = pos - Math.floor(pos); let p = Math.floor(pos);
      const l = g.g * g.l, r = g.g * g.r;
      for (; s < n && p < N - 1; s++, p++) { const y = T[p] * (1 - fr) + T[p + 1] * fr; outL[s] += y * l; outR[s] += y * r; }
      if (p < N - 1) { g.i = p + fr; if (g.i === 0) g.i = 1e-6; keep.push(g); }
    }
    this.grains = keep;
    const keepL = [], na = Math.floor(.0022 * sr);
    for (const g of this.lows) {
      let s = g.i ? 0 : Math.ceil(g.at);
      for (; s < n && g.i < g.n; s++, g.i++) { const y = g.i < na ? g.c * (.5 - .5 * Math.cos(Math.PI * g.i / na)) : g.c; outL[s] += y * g.l * 1.19; outR[s] += y * g.r * 1.19; const c2 = g.c * g.zr + g.d * g.zi; g.d = g.d * g.zr - g.c * g.zi; g.c = c2; }
      if (g.i < g.n) keepL.push(g);
    }
    this.lows = keepL;
  }
}
Engine.CF = [50, 60, 71.9, 86.3, 103.4, 124.1, 148.8, 178.5, 214, 256.7, 307.8, 369.2, 442.8, 531.1, 636.9, 763.9, 916.1, 1098.7, 1317.7];
Engine.CAL = [[-16.2, -15.5, -14.7, -13.1, -10.9, -9.7, -7.2, -5, -6.8, -4.6, .4, 4.4, 7.8, 12.2, 17.2, 20.2, 23.4, 27.3, 31.7], [-13.9, -13.2, -12.4, -10.9, -8.8, -6.4, -4, -3.4, -.3, 2, -1, 1.9, 7.6, 11.9, 17, 20.1, 23.3, 27.1, 32.7], [-12.9, -12.2, -11.4, -9.8, -7.5, -5.1, -3, -1.5, 2.2, 1.9, 6.3, 6, 3.6, 10.4, 13.8, 19, 23.3, 27.1, 34], [-17, -16.3, -15.5, -13.9, -11.7, -9.7, -7.4, -4.6, -4.5, -.9, .6, -1.2, 1.9, 7.1, 11.6, 14.8, 22.2, 24.2, 31.6], [-17.8, -17, -16.2, -15.1, -12.4, -11.7, -7.9, -8.8, -8.6, -4.7, -.5, 2.2, 5.3, 8.8, 11.8, 17.8, 21.5, 29.2, 30.3]];
Engine.FM = [[330, 800, 2300, 3250, 4100], [470, 820, 2500, 3150, 3900], [635, 1070, 2560, 3150, 3900], [560, 1780, 2500, 3450, 4300], [300, 2200, 2950, 3500, 4300]];   // oo oh ah eh ee
globalThis.Engine = Engine;
if (typeof AudioWorkletProcessor !== 'undefined') registerProcessor('wheel', class extends AudioWorkletProcessor {
  constructor() { super(); this.e = new Engine(sampleRate); this.n = 0; this.port.onmessage = m => { Object.assign(this.e, m.data); if ('P' in m.data) for (const s of this.e.S) s.k = null; }; }
  process(_, out) {
    const o = out[0]; this.e.process(o[0], o[1] || o[0], o[0].length);
    if (++this.n % 6 === 0) { const ev = new Float32Array(this.e.events); this.e.events.length = 0; this.port.postMessage({ ev, t: this.e.t, L: this.e.L, P: this.e.P, now: currentTime }); }
    return true;
  }
});
if (typeof module !== 'undefined') module.exports = Engine;
