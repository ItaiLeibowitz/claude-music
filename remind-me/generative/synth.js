/* Remind Me: the instruments. Runs in a worker; turns a turn's spec into stereo samples. */
let SR = 48000, BEAT = .68, CYC = 10.9, GR = {}, ONE = {}, CHORDS = [];
function rng(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const TAU = Math.PI * 2, mtof = m => 440 * Math.pow(2, (m - 69) / 12);
function chordAt(b){ b = ((b % 16) + 16) % 16; for (const c of CHORDS) if (b >= c.b && b < c.b + c.d) return c; return CHORDS[0]; }
function put(out, s, at, g, pan){ const a = (Math.max(-1, Math.min(1, pan)) + 1) * Math.PI / 4, gl = Math.cos(a) * 1.414 * g, gr = Math.sin(a) * 1.414 * g;
  const i0 = Math.round(at * SR), L = out[0], R = out[1], n = s.length;
  for (let i = 0; i < n; i++) { const j = i0 + i; if (j < 0) continue; if (j >= L.length) break; L[j] += s[i] * gl; R[j] += s[i] * gr; } }
function put2(out, l, r, at, g){ const i0 = Math.round(at * SR); for (let i = 0; i < l.length; i++) { const j = i0 + i; if (j < 0 || j >= out[0].length) continue; out[0][j] += l[i] * g; out[1][j] += r[i] * g; } }
function fade(s, a, r){ const na = Math.min(s.length, Math.round(a * SR)), nr = Math.min(s.length, Math.round(r * SR)); for (let i = 0; i < na; i++) s[i] *= i / na; for (let i = 0; i < nr; i++) s[s.length - 1 - i] *= i / nr; return s; }
function lowpass(x, fc, q){ const w = TAU * Math.min(fc, SR * .45) / SR, al = Math.sin(w) / (2 * q), c = Math.cos(w), a0 = 1 + al;
  const b0 = (1 - c) / 2 / a0, b1 = (1 - c) / a0, b2 = b0, a1 = -2 * c / a0, a2 = (1 - al) / a0; let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  for (let i = 0; i < x.length; i++) { const y = b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = x[i]; y2 = y1; y1 = y; x[i] = y; } return x; }
function bandpass(x, f, q){ const w = TAU * f / SR, al = Math.sin(w) / (2 * q), c = Math.cos(w), a0 = 1 + al;
  const b0 = al / a0, b2 = -al / a0, a1 = -2 * c / a0, a2 = (1 - al) / a0; let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  for (let i = 0; i < x.length; i++) { const y = b0 * x[i] + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = x[i]; y2 = y1; y1 = y; x[i] = y; } return x; }
function highpass(x, fc){ const a = Math.exp(-TAU * fc / SR); let y = 0, px = 0; for (let i = 0; i < x.length; i++) { y = a * (y + x[i] - px); px = x[i]; x[i] = y; } return x; }
function noise(n, r){ const s = new Float32Array(n); for (let i = 0; i < n; i++) s[i] = r() * 2 - 1; return s; }
function blep(t, dt){ if (t < dt) { t /= dt; return t + t - t * t - 1; } if (t > 1 - dt) { t = (t - 1) / dt; return t * t + t + t + 1; } return 0; }

/* ---------- tones */
function bell(f, dur, bright, r){ const n = Math.round(dur * SR), s = new Float32Array(n), p0 = r() * 6.28, w = TAU * f / SR, k = 3.2 / dur;
  for (let i = 0; i < n; i++) { const t = i / SR; const idx = 1.2 * bright * Math.exp(-t / .5);
    s[i] = (Math.sin(w * i + idx * Math.sin(2 * w * i + p0)) * Math.exp(-t * k) + .25 * Math.sin(4.007 * w * i) * Math.exp(-t / .3)) * Math.min(1, t / .002); }
  return fade(s, 0, .1); }
function rhodes(f, dur, v, r){ const n = Math.round((dur + 1.2) * SR), s = new Float32Array(n), w = TAU * f / SR, p0 = r();
  for (let i = 0; i < n; i++) { const t = i / SR, idx = (.9 + 1.6 * v) * Math.exp(-t / .25);
    let x = Math.sin(w * i + idx * Math.sin(w * i + p0)) + .25 * Math.sin(14 * w * i) * Math.exp(-t / .02) * v;
    const env = Math.exp(-t / 2.2) * (t < dur ? 1 : Math.exp(-(t - dur) / .15)) * Math.min(1, t / .003);
    s[i] = x * env * (1 + .12 * Math.sin(TAU * 4.5 * t)) * v; }
  return fade(s, 0, .05); }
function harp(f, v, r){ const dec = Math.max(.8, Math.min(4, 2.4 * Math.sqrt(440 / f))), n = Math.round(Math.min(dec * 1.3, 5) * SR);
  const c = .5 * (1 - .72) + .04, D = SR / f - c, M = Math.floor(D) + 4, buf = new Float32Array(M); let prev = 0;
  for (let i = 0; i < M; i++) { prev += (.25 + .7 * .72) * ((r() * 2 - 1) - prev); buf[i] = prev; }
  const g = Math.pow(10, -3 / (f * dec)), s = new Float32Array(n); let w = 0, sp = 0, pk = 1e-9;
  for (let i = 0; i < n; i++) { let rp = w - D; if (rp < 0) rp += M; const i0 = Math.floor(rp), fr = rp - i0; let i1 = i0 + 1; if (i1 >= M) i1 -= M;
    const x = buf[i0] + (buf[i1] - buf[i0]) * fr; buf[w] = g * ((1 - c) * x + c * sp); sp = x; s[i] = x + .3 * Math.sin(TAU * f * i / SR) * Math.exp(-i / SR / (dec * .3)); if (++w >= M) w = 0; }
  for (let i = 0; i < n; i++) pk = Math.max(pk, Math.abs(s[i])); for (let i = 0; i < n; i++) s[i] = s[i] / pk * v; return fade(s, .0005, .05); }
/* continuous lines: per-sample frequency and amplitude with glides and late vibrato */
function curves(notes, n, o, r){
  const F = new Float32Array(n), A = new Float32Array(n), V = new Float32Array(n);
  let prevF = 0, prevEnd = -9;
  notes.forEach((nt, j) => { const a = nt[0] * BEAT, e = a + nt[1] * BEAT, f = mtof(nt[2]), v = nt[3];
    const legato = prevF && a - prevEnd < .06; const nxt = j + 1 < notes.length ? notes[j + 1][0] * BEAT : 1e9;
    const i0 = Math.max(0, Math.round(a * SR)), i1 = Math.min(n, Math.round(e * SR));
    for (let i = i0; i < i1; i++) { const t = Math.max(0, i / SR - a);
      if (legato) { const g = Math.min(1, t / o.glide), gg = g * g * (3 - 2 * g); F[i] = prevF + (f - prevF) * gg; A[i] = v; }
      else { F[i] = f * (.985 + .015 * Math.min(1, t / .07)); A[i] = v * Math.min(1, t / o.att); }
      V[i] = Math.max(0, Math.min(1, (t - .25) / .6)); }
    if (nxt - e >= .06) { const r1 = Math.min(n, Math.round(Math.min(nxt, e + 3 * o.rel) * SR)); for (let i = i1; i < r1; i++) { F[i] = f; A[i] = v * Math.exp(-(i / SR - e) / (o.rel / 3)); } }
    prevF = f; prevEnd = e; });
  let first = 0; while (first < n && !F[first]) first++; const f0 = first < n ? F[first] : 440; for (let i = 0; i < first; i++) F[i] = f0;
  let lastF = f0; for (let i = 0; i < n; i++) { if (F[i]) lastF = F[i]; else F[i] = lastF; }
  const ph = r() * 6, rate = 5.3 + r() * .4; for (let i = 0; i < n; i++) F[i] *= 1 + o.vib * V[i] * Math.sin(TAU * rate * i / SR + ph);
  return [F, A]; }
function sing(G, F, A, r){ const n = F.length, out = new Float32Array(n + 2 * G.lag + 4), gr = G.g, lag = G.lag; let t = lag, k = Math.floor(r() * gr.length), d = 1;
  while (t < n) { const it = Math.floor(t), P = SR / F[it], i = it - lag;
    if (i >= 0 && A[it] > 1e-5) { const g = gr[k], sc = P / lag * A[it]; for (let q = 0; q < g.length; q++) out[i + q] += g[q] * sc; }
    t += P * (1 + (r() - .5) * .006); k += d; if (k >= gr.length - 1 || k <= 0) d = -d; k = Math.max(0, Math.min(gr.length - 1, k)); }
  return out.subarray(0, n); }
function vocal(notes, src, n, r){ const G = GR[src], out = [new Float32Array(n), new Float32Array(n)];
  [[0, 0, 1], [-6, -.35, .55], [6, .35, .55]].forEach(([det, pan, g]) => { const [F, A] = curves(notes, n, {glide: .09, att: .12, rel: .4, vib: .007}, r);
    const m = Math.pow(2, det / 1200); for (let i = 0; i < n; i++) F[i] *= m; put(out, sing(G, F, A, r), 0, g, pan); });
  lowpass(out[0], 9500, .7); lowpass(out[1], 9500, .7); return out; }
function flute(notes, n, r){ const [F, A] = curves(notes, n, {glide: .07, att: .09, rel: .3, vib: .006}, r), s = new Float32Array(n), br = noise(n, r);
  bandpass(br, 2600, .7); let ph = 0;
  for (let i = 0; i < n; i++) { ph += TAU * F[i] / SR; const a = A[i]; s[i] = a * (Math.sin(ph) + .3 * Math.sin(2 * ph) + .12 * Math.sin(3 * ph) + .05 * Math.sin(4 * ph)) + br[i] * .5 * Math.pow(Math.max(0, a), 1.4); }
  return lowpass(s, 7000, .7); }
function lead(notes, n, r){ const [F, A] = curves(notes, n, {glide: .05, att: .03, rel: .5, vib: .004}, r), s = new Float32Array(n); let ph = 0;
  for (let i = 0; i < n; i++) { ph += TAU * F[i] / SR; s[i] = (Math.sin(ph + 1.4 * A[i] * Math.sin(2 * ph)) + .3 * Math.sin(3 * ph)) * A[i]; } return lowpass(s, 6000, .7); }
function pad(n, o, r){ const L = new Float32Array(n), Rr = new Float32Array(n), det = o.low ? [-7, 0, 7] : [-9, -3, 3, 9];
  for (const c of CHORDS) { const a = Math.round(c.b * BEAT * SR), m = Math.min(n, Math.round(((c.b + c.d) * BEAT + .4) * SR));
    for (const nn of c.v) det.forEach((d, k) => { const f = mtof(nn + (o.bright ? 12 : 0)) * Math.pow(2, d / 1200), dt = f / SR; let ph = r(); const tgt = k % 2 ? Rr : L;
      for (let i = a; i < m; i++) { tgt[i] += 2 * ph - 1 - blep(ph, dt); ph += dt; if (ph >= 1) ph -= 1; } }); }
  lowpass(L, o.cut, .7); lowpass(Rr, o.cut * 1.04, .7);
  for (let i = 0; i < n; i++) { const t = i / SR; let e = Math.min(1, t / o.att); if (o.swell) e *= Math.max(.3, Math.min(1, t / CYC * 1.5)); L[i] *= e; Rr[i] *= e; }
  return [L, Rr]; }
function hold(v, dur, n, r){ const L = new Float32Array(n), Rr = new Float32Array(n);
  for (const nn of v) for (const d of [-6, 6]) { const f = mtof(nn) * Math.pow(2, d / 1200), dt = f / SR; let ph = r(); const tgt = d < 0 ? L : Rr;
    for (let i = 0; i < n; i++) { tgt[i] += 2 * ph - 1 - blep(ph, dt); ph += dt; if (ph >= 1) ph -= 1; } }
  lowpass(L, 1200, .7); lowpass(Rr, 1250, .7); for (let i = 0; i < n; i++) { const t = i / SR, e = Math.min(1, t / 2) * Math.exp(-t / 6); L[i] *= e; Rr[i] *= e; } return [L, Rr]; }
function bassNote(f, dur, v){ const n = Math.round((dur + .1) * SR), s = new Float32Array(n); let ph = 0, sp = 0, lp = 0;
  for (let i = 0; i < n; i++) { const t = i / SR; ph += f / SR; if (ph >= 1) ph -= 1; const sw = 2 * ph - 1; const fc = 200 + 900 * Math.exp(-t / .06), a = Math.exp(-TAU * fc / SR); lp = lp * a + sw * (1 - a);
    const x = Math.sin(TAU * f * t) + .3 * Math.sin(2 * TAU * f * t) + .15 * lp;
    const env = Math.min(1, t / .005) * Math.exp(-t / .5) * (t < dur ? 1 : Math.exp(-(t - dur) / .03)); s[i] = Math.tanh(1.3 * x * env) * v; }
  return fade(s, .001, .02); }
function sub808(f, dur, v){ const n = Math.round((dur + .1) * SR), s = new Float32Array(n); let ph = 0;
  for (let i = 0; i < n; i++) { const t = i / SR; ph += TAU * f * (1 + .5 * Math.exp(-t / .03)) / SR; const env = t < dur ? Math.exp(-t / 1.2) : Math.exp(-dur / 1.2) * Math.exp(-(t - dur) / .02); s[i] = Math.tanh(1.8 * Math.sin(ph) * env) * v; }
  return fade(s, .001, .02); }
/* ---------- drums (made once per worker) */
function oneShots(){ const r = rng(7);
  const kick = (() => { const n = Math.round(.45 * SR), s = new Float32Array(n); let ph = 0; for (let i = 0; i < n; i++) { const t = i / SR; ph += TAU * (48 + 92 * Math.exp(-t / .03)) / SR; s[i] = Math.tanh(1.4 * Math.sin(ph) * Math.exp(-t / .22) * Math.min(1, t / .0008)) / Math.tanh(1.4); } return fade(s, 0, .03); })();
  const hat = (L, tau) => { const n = Math.round(L * SR), s = highpass(highpass(noise(n, r), 7500), 7500); for (let i = 0; i < n; i++) s[i] *= Math.exp(-i / SR / tau); return fade(s, 0, .005); };
  const snare = (() => { const n = Math.round(.3 * SR), nz = noise(n, r); bandpass(nz, 3500, .6); const s = new Float32Array(n); for (let i = 0; i < n; i++) { const t = i / SR; s[i] = Math.tanh(1.3 * (Math.sin(TAU * 200 * t) * Math.exp(-t / .05) + 1.4 * nz[i] * Math.exp(-t / .08))); } return fade(s, 0, .03); })();
  const clap = (() => { const n = Math.round(.4 * SR), nz = noise(n, r), s = new Float32Array(n); for (let i = 0; i < n; i++) { const t = i / SR; let e = 0; for (const d of [0, .011, .022]) if (t >= d) e += Math.exp(-(t - d) / .006); e += t > .022 ? .4 * Math.exp(-(t - .022) / .1) : 0; s[i] = nz[i] * e; } bandpass(s, 1800, .7); return fade(s, 0, .04); })();
  const shaker = (() => { const n = Math.round(.08 * SR), s = noise(n, r); bandpass(s, 7000, .8); for (let i = 0; i < n; i++) s[i] *= Math.exp(-i / SR / .025); return s; })();
  return {kick, hat: hat(.06, .016), ohat: hat(.3, .12), snare, clap, shaker}; }
function tabla(bol, p, r){ const n = Math.round(SR), s = new Float32Array(n), f = mtof(p), fb = mtof(p - 24);
  let bph = 0; for (let i = 0; i < n; i++) { const t = i / SR; let x = 0;
    if (bol === 'na' || bol === 'dha') { x += Math.sin(TAU * f * t) * Math.exp(-t / .45) + .55 * Math.sin(2 * TAU * f * t + 1) * Math.exp(-t / .3) + .4 * Math.sin(3 * TAU * f * t + 2) * Math.exp(-t / .22) + .25 * Math.sin(4 * TAU * f * t) * Math.exp(-t / .15); }
    if (bol === 'tin') x += .7 * Math.sin(2 * TAU * f * t) * Math.exp(-t / .08) + .5 * Math.sin(3 * TAU * f * t) * Math.exp(-t / .06);
    if (bol === 'ge' || bol === 'dha') { bph += TAU * fb * (1 + .28 * (1 - Math.exp(-t / .12))) / SR; x += Math.sin(bph) * Math.exp(-t / .42); }
    s[i] = x * Math.min(1, t / .0006); }
  const cl = noise(Math.round(.02 * SR), r); bandpass(cl, 4500, .8); for (let i = 0; i < cl.length; i++) s[i] += cl[i] * .35 * Math.exp(-i / SR / .004);
  return fade(s, 0, .05); }

/* ---------- a turn */
function renderTurn(spec, seed){
  const r = rng(seed), len = spec.len || (CYC + 4), n = Math.round(len * SR), out = [new Float32Array(n), new Float32Array(n)];
  for (const L of spec.layers) {
    const g = L.g == null ? 1 : L.g, pan = L.pan || 0;
    const tmp = [new Float32Array(n), new Float32Array(n)];
    switch (L.t) {
      case 'vocal': { const v = vocal(L.notes, L.src, n, r); put2(tmp, v[0], v[1], 0, 1); break; }
      case 'flute': put(tmp, flute(L.notes, n, r), 0, 1, pan); break;
      case 'lead': put(tmp, lead(L.notes, n, r), 0, 1, pan); break;
      case 'bells': L.notes.forEach(nt => put(tmp, bell(mtof(nt[2]), L.dur, L.bright, r), nt[0] * BEAT, nt[3], (nt[2] - 76) / 12)); break;
      case 'rhodes': L.notes.forEach(nt => put(tmp, rhodes(mtof(nt[2]), nt[1] * BEAT, nt[3], r), nt[0] * BEAT, 1, (nt[2] - 64) / 14)); break;
      case 'harp': L.notes.forEach(nt => put(tmp, harp(mtof(nt[2]), nt[3], r), nt[0] * BEAT, 1, (nt[2] - 76) / 12)); break;
      case 'bass': L.notes.forEach(nt => put(tmp, bassNote(mtof(nt[2]), nt[1] * BEAT, nt[3]), nt[0] * BEAT, 1, 0)); break;
      case 'sub': L.notes.forEach(nt => put(tmp, sub808(mtof(nt[2]), nt[1] * BEAT, nt[3]), nt[0] * BEAT, 1, 0)); break;
      case 'kick': L.beats.forEach(b => put(tmp, ONE.kick, b * BEAT, 1, 0)); break;
      case 'clap': L.beats.forEach(b => put(tmp, ONE.clap, b * BEAT, 1, 0)); break;
      case 'ohat': L.beats.forEach(b => put(tmp, ONE.ohat, b * BEAT, 1, .3)); break;
      case 'drums': L.hats.forEach(([b, v]) => put(tmp, ONE.hat, b * BEAT, v, .3)); L.snares.forEach(([b, v]) => put(tmp, ONE.snare, b * BEAT, v, -.05)); L.shakers.forEach(([b, v]) => put(tmp, ONE.shaker, b * BEAT, v, -.4)); break;
      case 'tabla': { const cache = {}; L.hits.forEach(([b, bol, v]) => { if (!cache[bol]) cache[bol] = tabla(bol, L.pitch, r); put(tmp, cache[bol], b * BEAT, v, .25); }); break; }
      case 'chops': L.notes.forEach(nt => { const m = Math.round((nt[1] * BEAT + .15) * SR), F = new Float32Array(m).fill(mtof(nt[2])), A = new Float32Array(m);
        for (let i = 0; i < m; i++) { const t = i / SR; A[i] = Math.min(1, t / .01) * Math.max(0, Math.min(1, (nt[1] * BEAT + .05 - t) / .05)) * nt[3]; }
        put(tmp, sing(GR[L.src], F, A, r), nt[0] * BEAT, 1, ((nt[0] * 4) % 3 - 1) * .5); }); break;
      case 'pad': { const p = pad(n, L, r); put2(tmp, p[0], p[1], 0, 1); break; }
      case 'hold': { const p = hold(L.v, L.dur, n, r); put2(tmp, p[0], p[1], 0, 1); break; }
    }
    for (let c = 0; c < 2; c++) { const o = out[c], t = tmp[c]; for (let i = 0; i < n; i++) { const v = t[i]; if (v === v && v < 1e4 && v > -1e4) o[i] += v * g; } }
  }
  // loudness: match the turn's target, measured where it actually sounds
  let ss = 0, cnt = 0; const m = Math.min(n, Math.round(CYC * SR));
  for (let i = 0; i < m; i += 4) { const a = Math.abs(out[0][i]) + Math.abs(out[1][i]); if (a > 2e-4) { ss += out[0][i] * out[0][i] + out[1][i] * out[1][i]; cnt += 2; } }
  const k = cnt ? spec.target / Math.sqrt(ss / cnt) : 0;
  for (let c = 0; c < 2; c++) for (let i = 0; i < n; i++) out[c][i] *= k;
  return out;
}
onmessage = e => {
  const d = e.data;
  if (d.init) {
    SR = d.sr; BEAT = d.beat; CYC = d.cycle; CHORDS = d.chords;
    for (const k in d.grains) { const G = d.grains[k], ratio = SR / G.sr, lag = Math.round(G.lag * ratio);
      GR[k] = {lag, g: G.g.map(q => { const o = new Float32Array(2 * lag); for (let i = 0; i < o.length; i++) { const x = i / ratio, i0 = Math.floor(x), f = x - i0; o[i] = (q[i0] || 0) + ((q[i0 + 1] || 0) - (q[i0] || 0)) * f; } return o; })}; }
    ONE = oneShots(); postMessage({ready: true}); return;
  }
  const out = renderTurn(d.spec, d.seed);
  postMessage({id: d.id, L: out[0], R: out[1]}, [out[0].buffer, out[1].buffer]);
};
