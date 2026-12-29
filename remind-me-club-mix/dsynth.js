/* Remind Me (club mix): the instruments. A worker that turns one turn's spec into stereo samples, sidechain pump baked in. */
let SR = 48000, BEAT = .48, CYC = 7.7, GR = {}, ONE = null, CHORDS = [], KICKS = {};
function rng(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const TAU = Math.PI * 2, mtof = m => 440 * Math.pow(2, (m - 69) / 12), clampf = f => Math.max(20, Math.min(f, SR * .45));
function put(out, s, at, g, pan){ const a = (Math.max(-1, Math.min(1, pan)) + 1) * Math.PI / 4, gl = Math.cos(a) * 1.414 * g, gr = Math.sin(a) * 1.414 * g;
  const i0 = Math.round(at * SR), L = out[0], R = out[1], n = s.length;
  for (let i = 0; i < n; i++) { const j = i0 + i; if (j < 0) continue; if (j >= L.length) break; L[j] += s[i] * gl; R[j] += s[i] * gr; } }
function put2(out, l, r, at, g){ const i0 = Math.round(at * SR); for (let i = 0; i < l.length; i++) { const j = i0 + i; if (j < 0) continue; if (j >= out[0].length) break; out[0][j] += l[i] * g; out[1][j] += r[i] * g; } }
function fade(s, a, r){ const na = Math.min(s.length, Math.round(a * SR)), nr = Math.min(s.length, Math.round(r * SR)); for (let i = 0; i < na; i++) s[i] *= i / na; for (let i = 0; i < nr; i++) s[s.length - 1 - i] *= i / nr; return s; }
function biq(x, type, fc, q){ const w = TAU * clampf(fc) / SR, al = Math.sin(w) / (2 * q), c = Math.cos(w), a0 = 1 + al; let b0, b1, b2;
  if (type === 'lp') { b0 = (1 - c) / 2; b1 = 1 - c; b2 = b0; } else if (type === 'hp') { b0 = (1 + c) / 2; b1 = -(1 + c); b2 = b0; } else { b0 = al; b1 = 0; b2 = -al; }
  b0 /= a0; b1 /= a0; b2 /= a0; const a1 = -2 * c / a0, a2 = (1 - al) / a0; let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  for (let i = 0; i < x.length; i++) { const y = b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = x[i]; y2 = y1; y1 = y; x[i] = y; } return x; }
function shelf(x, fc, db){ const A = Math.pow(10, db / 40), w = TAU * fc / SR, c = Math.cos(w), al = Math.sin(w) / 2 * Math.SQRT2, sA = 2 * Math.sqrt(A) * al;
  const a0 = (A + 1) - (A - 1) * c + sA, b0 = A * ((A + 1) + (A - 1) * c + sA) / a0, b1 = -2 * A * ((A - 1) + (A + 1) * c) / a0, b2 = A * ((A + 1) + (A - 1) * c - sA) / a0, a1 = 2 * ((A - 1) - (A + 1) * c) / a0, a2 = ((A + 1) - (A - 1) * c - sA) / a0;
  let x1 = 0, x2 = 0, y1 = 0, y2 = 0; for (let i = 0; i < x.length; i++) { const y = b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = x[i]; y2 = y1; y1 = y; x[i] = y; } return x; }
const lowpass = (x, f, q = .707) => biq(x, 'lp', f, q), highpass = (x, f, q = .707) => biq(x, 'hp', f, q), bandpass = (x, f, q) => biq(x, 'bp', f, q);
function noise(n, r){ const s = new Float32Array(n); for (let i = 0; i < n; i++) s[i] = r() * 2 - 1; return s; }
function blep(t, dt){ if (t < dt) { t /= dt; return t + t - t * t - 1; } if (t > 1 - dt) { t = (t - 1) / dt; return t * t + t + t + 1; } return 0; }
/* a state-variable lowpass whose cutoff moves every sample: the acid and pluck filters */
const ftan = x => x < .9 ? x * (1 + x * x * (.3333333 + x * x * (.1333333 + x * x * .0539683))) : Math.tan(x);
function svf(){ let a = 0, b = 0; return (x, fc, res) => { const g = ftan(Math.PI * clampf(fc) / SR), k = 2 - 2 * Math.min(.97, res), a1 = 1 / (1 + g * (g + k)), a2 = g * a1, a3 = g * a2;
  const v3 = x - b, v1 = a1 * a + a2 * v3, v2 = b + a2 * a + a3 * v3; a = 2 * v1 - a; b = 2 * v2 - b; return v2; }; }
function sawOsc(f, r){ let ph = r(); const dt = f / SR; return () => { const v = 2 * ph - 1 - blep(ph, dt); ph += dt; if (ph >= 1) ph -= 1; return v; }; }
const env = (t, a, dur, rel) => (t < a ? t / a : 1) * (t < dur ? 1 : Math.exp(-(t - dur) / rel));

/* ------------------------------------------------ drums */
function makeKick(type){
  const P = {house: [128, 50, .045, .28, .45, 1.8], techno: [170, 46, .032, .42, .35, 3], afro: [108, 54, .05, .27, .22, 1.35], tribal: [95, 45, .06, .4, .16, 1.6], edm: [180, 53, .028, .3, .85, 2.3]}[type] || [128, 50, .045, .34, .45, 1.8];
  const [f0, f1, pt, dec, ck, dr] = P, n = Math.round((dec * 3.4 + .05) * SR), s = new Float32Array(n), cl = highpass(noise(Math.round(.012 * SR), rng(3)), 1800);
  let ph = 0, ph2 = 0;
  for (let i = 0; i < n; i++) { const t = i / SR; ph += TAU * (f1 + (f0 - f1) * Math.exp(-t / pt)) / SR;
    let x = Math.sin(ph) * Math.exp(-t / dec) * Math.min(1, t / .0006); if (i < cl.length) x += cl[i] * ck * Math.exp(-t / .0035);
    if (type === 'techno') { ph2 += TAU * f1 * .97 / SR; x += .22 * Math.sin(ph2) * Math.min(1, t / .06) * Math.exp(-t / (dec * 1.4)); }   // a little rumble under the techno kick
    s[i] = Math.tanh(dr * x) / Math.tanh(dr); }
  return fade(s, 0, .02); }
function metal(n, r, base, hp){ const s = new Float32Array(n), R = [2, 3, 4.16, 5.43, 6.79, 8.21];
  for (const k of R) { let ph = r(); const dt = base * k / SR; for (let i = 0; i < n; i++) { s[i] += ph < .5 ? 1 : -1; ph += dt; if (ph >= 1) ph -= 1; } }
  return highpass(highpass(s, hp), hp); }
function oneShots(){ const r = rng(7), o = {};
  const hat = (L, tau, base) => { const n = Math.round(L * SR), m = metal(n, r, base, 7000), z = highpass(highpass(noise(n, r), 8000), 8000), s = new Float32Array(n);
    for (let i = 0; i < n; i++) s[i] = (.09 * m[i] + .7 * z[i]) * Math.exp(-i / SR / tau) * Math.min(1, i / SR / .0008); return fade(s, 0, .005); };
  o.hat = hat(.08, .018, 400); o.ohat = hat(.4, .11, 400);
  o.ride = (() => { const n = Math.round(1.2 * SR), m = metal(n, r, 520, 4500), z = bandpass(noise(n, r), 8500, .6), s = new Float32Array(n);
    for (let i = 0; i < n; i++) { const t = i / SR; s[i] = .07 * m[i] * Math.exp(-t / .5) + .5 * z[i] * Math.exp(-t / .35) + .25 * Math.sin(TAU * 3150 * t) * Math.exp(-t / .25); } return fade(s, .0005, .05); })();
  o.shaker = (() => { const n = Math.round(.09 * SR), s = bandpass(noise(n, r), 6500, .9); for (let i = 0; i < n; i++) { const t = i / SR; s[i] *= Math.min(1, t / .007) * Math.exp(-t / .03); } return s; })();
  o.tamb = (() => { const n = Math.round(.22 * SR), z = highpass(noise(n, r), 5500), m = metal(n, r, 1400, 6000), s = new Float32Array(n);
    for (let i = 0; i < n; i++) { const t = i / SR; let e = Math.exp(-t / .06); if (t > .014) e += .6 * Math.exp(-(t - .014) / .05); s[i] = (.6 * z[i] + .08 * m[i]) * e; } return fade(s, 0, .02); })();
  o.clap = (() => { const n = Math.round(.45 * SR), nz = noise(n, r), s = new Float32Array(n);
    for (let i = 0; i < n; i++) { const t = i / SR; let e = 0; for (const d of [0, .009, .019, .027]) if (t >= d) e += Math.exp(-(t - d) / .005); e += t > .027 ? .55 * Math.exp(-(t - .027) / .12) : 0; s[i] = nz[i] * e; }
    bandpass(s, 1500, .8); highpass(s, 600); for (let i = 0; i < n; i++) s[i] = Math.tanh(2 * s[i]); return fade(s, 0, .04); })();
  o.snare = (() => { const n = Math.round(.22 * SR), nz = bandpass(noise(n, r), 4200, .5), s = new Float32Array(n);
    for (let i = 0; i < n; i++) { const t = i / SR; s[i] = Math.tanh(1.4 * (.8 * Math.sin(TAU * (190 + 60 * Math.exp(-t / .01)) * t) * Math.exp(-t / .04) + 1.4 * nz[i] * Math.exp(-t / .07))); } return fade(s, 0, .03); })();
  o.rim = (() => { const n = Math.round(.06 * SR), s = new Float32Array(n); for (let i = 0; i < n; i++) { const t = i / SR; s[i] = Math.tanh(2.5 * (.6 * Math.sin(TAU * 455 * t) + Math.sin(TAU * 1667 * t)) * Math.exp(-t / .011)); } return highpass(s, 300); })();
  const drum = (f0, drop, tau, dr, slap) => { const n = Math.round(Math.min(1, tau * 4) * SR), s = new Float32Array(n), z = bandpass(noise(Math.round(.02 * SR), r), 2200, .7); let ph = 0;
    for (let i = 0; i < n; i++) { const t = i / SR; ph += TAU * f0 * (1 + drop * Math.exp(-t / .035)) / SR; let x = Math.sin(ph) * Math.exp(-t / tau) * Math.min(1, t / .0008) + .25 * Math.sin(2.1 * ph) * Math.exp(-t / (tau * .4));
      if (i < z.length) x += slap * z[i] * Math.exp(-t / .006); s[i] = Math.tanh(dr * x) / Math.tanh(dr); } return fade(s, 0, .02); };
  o.congaHi = drum(380, .06, .13, 1.3, 1.2); o.congaLo = drum(262, .06, .2, 1.3, .9);
  o.tomHi = drum(185, .5, .26, 1.5, .4); o.tomLo = drum(118, .55, .34, 1.6, .3);
  return o; }

/* ------------------------------------------------ bass */
function pluckBass(f, dur, v, r){ const n = Math.round((dur + .12) * SR), s = new Float32Array(n), osc = sawOsc(f, r), flt = svf();
  for (let i = 0; i < n; i++) { const t = i / SR; const lp = flt(osc(), 320 + 2000 * Math.exp(-t / .06), .45); s[i] = Math.tanh(1.5 * (.55 * lp + .75 * Math.sin(TAU * f * t))) * env(t, .002, dur, .03) * Math.exp(-t / .7) * v; }
  return fade(s, 0, .01); }
function acidBass(f, dur, v, acc, r){ const n = Math.round((dur + .1) * SR), s = new Float32Array(n), osc = sawOsc(f, r), flt = svf();
  for (let i = 0; i < n; i++) { const t = i / SR; const fc = 230 + (650 + 2400 * acc) * Math.exp(-t / (.08 + .09 * acc)); s[i] = Math.tanh(2.1 * flt(osc(), fc, .8 + .12 * acc)) * env(t, .003, dur, .02) * v * (1 + .35 * acc); }
  return fade(s, 0, .008); }
function sineBass(f, dur, v){ const n = Math.round((dur + .1) * SR), s = new Float32Array(n); let ph = 0;
  for (let i = 0; i < n; i++) { const t = i / SR; ph += TAU * f * (1 + .06 * Math.exp(-t / .015)) / SR; s[i] = Math.tanh(1.6 * (Math.sin(ph) + .22 * Math.sin(2 * ph))) * env(t, .004, dur, .04) * Math.exp(-t / 1.6) * v; }
  return fade(s, 0, .01); }
function logDrum(f, dur, v, r){ const n = Math.round(Math.min(dur + .35, 1) * SR), s = new Float32Array(n), z = bandpass(noise(Math.round(.01 * SR), r), 900, .8); let ph = 0;
  for (let i = 0; i < n; i++) { const t = i / SR; ph += TAU * f * (1 + .9 * Math.exp(-t / .012)) / SR; let x = Math.sin(ph) + .35 * Math.sin(2 * ph) * Math.exp(-t / .05); if (i < z.length) x += .5 * z[i] * Math.exp(-t / .004);
    s[i] = Math.tanh(2.4 * x) * Math.exp(-t / .3) * Math.min(1, t / .001) * v; }
  return fade(s, 0, .03); }

/* ------------------------------------------------ keys, pads, leads (one note each; mono, or [L, R]) */
function organ(f, dur, v, r){ const n = Math.round((dur + .08) * SR), s = new Float32Array(n), H = [[1, 1], [2, .75], [3, .5], [4, .28], [6, .2], [8, .12]], p = H.map(() => r() * TAU), z = noise(Math.round(.004 * SR), r);
  for (let i = 0; i < n; i++) { const t = i / SR; let x = 0; for (let k = 0; k < H.length; k++) if (f * H[k][0] < SR * .45) x += H[k][1] * Math.sin(TAU * f * H[k][0] * t + p[k]);
    if (i < z.length) x += .4 * z[i]; s[i] = x * env(t, .003, dur, .04) * (.5 + .5 * Math.exp(-t / .09)) * v * .45; }
  return fade(s, 0, .01); }
function piano(f, dur, v, r){ const n = Math.round((dur + .6) * SR), s = new Float32Array(n), z = bandpass(noise(Math.round(.02 * SR), r), 2600, .6), P = [];
  for (let k = 1; k <= 8; k++) { const fk = f * k * Math.sqrt(1 + .00035 * k * k); if (fk > SR * .45) break; P.push({w: TAU * fk / SR, ph: r() * TAU, a: Math.pow(k, -1.15), d: Math.exp(-(.7 + .55 * k) * (1 + .3 * v) / SR)}); }
  // each partial as a damped rotation: no sin or exp per sample
  const st = P.map(p => ({c: Math.cos(p.w), s: Math.sin(p.w), x: Math.cos(p.ph) * p.a, y: Math.sin(p.ph) * p.a, d: p.d}));
  const rel = Math.exp(-1 / (.12 * SR)), nd = Math.round(dur * SR); let g = 1;
  for (let i = 0; i < n; i++) { let x = 0; for (const q of st) { const nx = (q.x * q.c - q.y * q.s) * q.d, ny = (q.x * q.s + q.y * q.c) * q.d; q.x = nx; q.y = ny; x += ny; }
    if (i < z.length) x += .3 * z[i] * Math.exp(-i / SR / .006); if (i >= nd) g *= rel; s[i] = x * Math.min(1, i / SR / .002) * g * v * .6; }
  return fade(s, 0, .02); }
function stab(f, dur, v, r){ const n = Math.round((dur + .3) * SR), L = new Float32Array(n), R = new Float32Array(n), o = [sawOsc(f * .9931, r), sawOsc(f, r), sawOsc(f * 1.0069, r), sawOsc(f * .5, r)], fl = svf(), fr = svf();
  for (let i = 0; i < n; i++) { const t = i / SR, a = o[0](), b = o[1](), c = o[2](), d = o[3](), fc = 500 + 4200 * Math.exp(-t / .07), e = Math.min(1, t / .002) * Math.exp(-t / .2) * (t < dur ? 1 : Math.exp(-(t - dur) / .05)) * v * .55;
    L[i] = fl(a + .7 * b + .5 * d, fc, .3) * e; R[i] = fr(c + .7 * b + .5 * d, fc, .3) * e; }
  return [fade(L, 0, .02), fade(R, 0, .02)]; }
function padNote(f, dur, v, r, cut){ const n = Math.round((dur + .5) * SR), L = new Float32Array(n), R = new Float32Array(n), o = [-17, -7, 7, 17].map(c => sawOsc(f * Math.pow(2, c / 1200), r));
  for (let i = 0; i < n; i++) { const t = i / SR, e = Math.min(1, t / .35) * (t < dur ? 1 : Math.exp(-(t - dur) / .25)) * v * .35; L[i] = (o[0]() + o[2]()) * e; R[i] = (o[1]() + o[3]()) * e; }
  lowpass(L, cut || 1700); lowpass(R, (cut || 1700) * 1.05); return [fade(L, 0, .05), fade(R, 0, .05)]; }
function supersaw(f, dur, v, r){ const n = Math.round((dur + .35) * SR), L = new Float32Array(n), R = new Float32Array(n), o = [-29, -18, -9, 0, 9, 18, 29].map(c => sawOsc(f * Math.pow(2, c / 1200), r));
  for (let i = 0; i < n; i++) { const t = i / SR, e = Math.min(1, t / .012) * (t < dur ? 1 : Math.exp(-(t - dur) / .2)) * v * .22; let l = 0, rr = 0; for (let k = 0; k < 7; k++) { const x = o[k](); if (k % 2) l += x; else rr += x; if (k === 3) l += x; } L[i] = l * e; R[i] = rr * e; }
  lowpass(L, 6500); lowpass(R, 6500); highpass(L, 150); highpass(R, 150); return [fade(L, 0, .05), fade(R, 0, .05)]; }
function droneNote(f, dur, v, r){ const [L, R] = padNote(f, dur, v, r, 800); for (let i = 0; i < L.length; i++) { const t = i / SR, w = .25 * Math.sin(TAU * f * .5 * t) * Math.min(1, t / .5) * (t < dur ? 1 : Math.exp(-(t - dur) / .25)) * v; L[i] += w; R[i] += w; } return [L, R]; }
function marimba(f, dur, v, r){ const n = Math.round(Math.min(1.2, .25 + 140 / f) * SR), s = new Float32Array(n), z = bandpass(noise(Math.round(.006 * SR), r), 3000, .7);
  for (let i = 0; i < n; i++) { const t = i / SR; let x = Math.sin(TAU * f * t) * Math.exp(-t / .45) + .22 * Math.sin(TAU * 3.93 * f * t) * Math.exp(-t / .07) + .06 * Math.sin(TAU * 9.8 * f * t) * Math.exp(-t / .02);
    if (i < z.length) x += .3 * z[i]; s[i] = x * Math.min(1, t / .0008) * v * .8; }
  return fade(s, 0, .04); }
function kalimba(f, dur, v, r){ const n = Math.round(1.1 * SR), s = new Float32Array(n), p = r() * TAU;
  for (let i = 0; i < n; i++) { const t = i / SR; const x = Math.sin(TAU * f * t + .3 * Math.sin(TAU * f * t) * Math.exp(-t / .05)) * Math.exp(-t / .55) + .3 * Math.sin(TAU * 6.12 * f * t + p) * Math.exp(-t / .06); s[i] = x * Math.min(1, t / .0015) * v * .8; }
  return fade(s, 0, .06); }
function sawLead(f, dur, v, r){ const n = Math.round((dur + .2) * SR), L = new Float32Array(n), R = new Float32Array(n), o = [sawOsc(f * .9948, r), sawOsc(f, r), sawOsc(f * 1.0052, r)], fl = svf(), fr = svf(); let sq = r();
  for (let i = 0; i < n; i++) { const t = i / SR, fc = 1200 + 4200 * (.35 + .65 * Math.exp(-t / .2)), e = env(t, .005, dur, .08) * v * .5; sq += f * .5 / SR; if (sq >= 1) sq -= 1; const sub = (sq < .5 ? 1 : -1) * .25, b = o[1]();
    L[i] = fl(o[0]() + .6 * b + sub, fc, .2) * e; R[i] = fr(o[2]() + .6 * b + sub, fc, .2) * e; }
  return [fade(L, 0, .02), fade(R, 0, .02)]; }
function pluckSynth(f, dur, v, r){ const n = Math.round((dur + .45) * SR), L = new Float32Array(n), R = new Float32Array(n), a = sawOsc(f * .997, r), b = sawOsc(f * 1.003, r), fl = svf(), fr = svf();
  for (let i = 0; i < n; i++) { const t = i / SR, fc = 350 + 5200 * Math.exp(-t / .06), e = Math.min(1, t / .002) * Math.exp(-t / .3) * (t < dur ? 1 : Math.exp(-(t - dur) / .12)) * v * .6; L[i] = fl(a(), fc, .3) * e; R[i] = fr(b(), fc, .3) * e; }
  return [fade(L, 0, .02), fade(R, 0, .02)]; }
function acidLead(f, dur, v, acc, r){ return acidBass(f, dur, v * .8, acc, r); }
function voice(inst, m, dur, v, acc, r){
  const f = mtof(m);
  switch (inst) {
    case 'organ': return organ(f, dur, v, r);
    case 'piano': return piano(f, dur, v, r);
    case 'stab': return stab(f, dur, v, r);
    case 'pad': return padNote(f, dur, v, r, 1700);
    case 'supersaw': return supersaw(f, dur, v, r);
    case 'drone': return droneNote(f, dur, v, r);
    case 'marimba': return marimba(f, dur, v, r);
    case 'kalimba': return kalimba(f, dur, v, r);
    case 'saw': return sawLead(f, dur, v, r);
    case 'acid': return acidLead(f, dur, v, acc, r);
    default: return pluckSynth(f, dur, v, r);
  }
}

/* ------------------------------------------------ vocal: the same Higgsfield vowel grains as the original, re-sung note by note */
function sing(G, F, A, r){ const n = F.length, out = new Float32Array(n + 2 * G.lag + 4), gr = G.g, lag = G.lag; let t = lag, k = Math.floor(r() * gr.length), d = 1;
  while (t < n) { const it = Math.floor(t), P = SR / F[it], i = it - lag;
    if (i >= 0 && A[it] > 1e-5) { const g = gr[k], s = P / lag * A[it]; for (let q = 0; q < g.length; q++) out[i + q] += g[q] * s; }
    t += P * (1 + (r() - .5) * .006); k += d; if (k >= gr.length - 1 || k <= 0) d = -d; k = Math.max(0, Math.min(gr.length - 1, k)); }
  return out.subarray(0, n); }
function chop(src, m, dur, v, r){ const len = dur * BEAT, M = Math.round((len + .12) * SR), F = new Float32Array(M), A = new Float32Array(M), f = mtof(m);
  for (let i = 0; i < M; i++) { const t = i / SR; F[i] = f * (1 + .012 * Math.exp(-t / .03)); A[i] = Math.min(1, t / .008) * Math.max(0, Math.min(1, (len + .04 - t) / .05)) * v; }
  return lowpass(sing(GR[src], F, A, r), 9000); }

/* ------------------------------------------------ the wider gestures */
function padLayer(n, o, r){ const L = new Float32Array(n), R = new Float32Array(n);
  for (const c of CHORDS) for (const m of c.v) { const [l, rr] = padNote(mtof(m), c.d * BEAT, .8, r, o.cut); put2([L, R], l, rr, c.b * BEAT, 1); }
  const att = o.att || .5; for (let i = 0; i < n; i++) { const e = Math.min(1, i / SR / att); L[i] *= e; R[i] *= e; } return [L, R]; }
function riser(n, from, to, total, r){ const L = noise(n, r), R = noise(n, r), fl = svf(), fr = svf(), saw = [0, .5], span = (to - from) * BEAT;
  for (let i = 0; i < n; i++) { const t = i / SR, u = Math.min(1, (from + Math.min(t, span) / BEAT) / total), fc = 250 * Math.pow(2, u * 5.2), g = Math.pow(.12 + .88 * u, 2.2) * (t < span ? 1 : Math.exp(-(t - span) / .04));
    const f = 90 * Math.pow(2, u * 4.3); saw[0] += f / SR; if (saw[0] >= 1) saw[0] -= 1; saw[1] += f * 1.01 / SR; if (saw[1] >= 1) saw[1] -= 1; const sw = (saw[0] + saw[1] - 1) * Math.pow(u, 3) * .5;
    L[i] = (fl(L[i], fc, .55) * .8 + sw) * g; R[i] = (fr(R[i], fc * 1.03, .55) * .8 + sw) * g; }
  return [L, R]; }
function roll(out, from, to, total){ let p = from; while (p < to - 1e-6) { const u = p / total, iv = u < .4 ? 1 : (u < .65 ? .5 : (u < .85 ? .25 : .125)); put(out, ONE.snare, (p - from) * BEAT, .25 + .75 * Math.pow(u, 1.4), ((p * 4) % 2 ? .15 : -.15)); p += iv; } }
function impact(n, r){ const s = new Float32Array(n), z = highpass(noise(n, r), 2500); let ph = 0;
  for (let i = 0; i < n; i++) { const t = i / SR; ph += TAU * (36 + 40 * Math.exp(-t / .12)) / SR; s[i] = Math.tanh(2 * Math.sin(ph) * Math.exp(-t / 1.1)) * .9 + z[i] * .35 * Math.exp(-t / 1.4) * Math.min(1, t / .002); }
  return fade(s, .001, .3); }

/* ------------------------------------------------ one turn */
function renderTurn(spec, seed){
  const r = rng(seed), n = Math.round((CYC * (spec.lenC || 1) + (spec.tail == null ? 1.8 : spec.tail)) * SR), out = [new Float32Array(n), new Float32Array(n)];
  for (const Ly of spec.layers) {
    const g = Ly.g == null ? 1 : Ly.g, tmp = [new Float32Array(n), new Float32Array(n)], cache = {};
    const at = b => b * BEAT;
    switch (Ly.t) {
      case 'kick': { const k = KICKS[Ly.type] || (KICKS[Ly.type] = makeKick(Ly.type)); for (const b of Ly.beats) put(tmp, k, at(b), b % 1 ? .55 : 1, 0); break; }
      case 'hits': for (const [b, nm, v] of Ly.hits) { const s = ONE[nm]; if (s) put(tmp, s, at(b), v, {hat: .25, ohat: .3, shaker: -.35, tamb: .4, ride: .3, rim: -.2, congaHi: .35, congaLo: -.3, tomHi: .25, tomLo: -.2}[nm] || 0); } break;
      case 'bass': for (const nt of Ly.notes) { const key = nt[2] + '|' + nt[1] + '|' + nt[3]; const f = mtof(nt[2]), d = nt[1] * BEAT;
        const s = cache[key] || (cache[key] = Ly.timbre === 'acidbass' ? acidBass(f, d, nt[3], nt[5] || 0, r) : Ly.timbre === 'sinebass' ? sineBass(f, d, nt[3]) : Ly.timbre === 'logdrum' ? logDrum(f, d, nt[3], r) : pluckBass(f, d, nt[3], r));
        put(tmp, s, at(nt[0]), 1, 0); } break;
      case 'chords': case 'synth': for (const nt of Ly.notes) { const acc = nt[5] || 0, key = nt[2] + '|' + nt[1] + '|' + nt[3] + '|' + acc;
        const s = cache[key] || (cache[key] = voice(Ly.inst, nt[2], nt[1] * BEAT, nt[3], acc, r));
        if (Array.isArray(s)) put2(tmp, s[0], s[1], at(nt[0]), 1); else put(tmp, s, at(nt[0]), 1, Math.max(-.6, Math.min(.6, (nt[2] - 66) / 22))); } break;
      case 'chops': { let k = 0; for (const nt of Ly.notes) { const key = nt[2] + '|' + nt[1]; const s = cache[key] || (cache[key] = chop(Ly.src, nt[2], nt[1], 1, r)); put(tmp, s, at(nt[0]), nt[3], [-.35, .35, 0][k++ % 3]); } break; }
      case 'pad': { const p = padLayer(n, Ly, r); put2(tmp, p[0], p[1], 0, 1); break; }
      case 'riser': { const p = riser(n, Ly.from, Ly.to, Ly.total, r); put2(tmp, p[0], p[1], 0, 1); break; }
      case 'roll': roll(tmp, Ly.from, Ly.to, Ly.total); break;
      case 'impact': put(tmp, impact(Math.min(n, Math.round(3 * SR)), r), 0, 1, 0); break;
    }
    if (Ly.filt) { lowpass(tmp[0], Ly.filt); lowpass(tmp[1], Ly.filt); }
    const hpf = Ly.hpf != null ? Ly.hpf : (Ly.t === 'chords' || Ly.t === 'pad' ? 190 : 0); if (hpf) { highpass(tmp[0], hpf); highpass(tmp[1], hpf); }
    if (Ly.sc) { const sc = Ly.sc; for (let i = 0; i < n; i++) { const ph = (i / SR / BEAT) % 1, x = Math.min(1, ph / .5), k = 1 - sc * (1 - x * x * (3 - 2 * x)); tmp[0][i] *= k; tmp[1][i] *= k; } }
    for (let c = 0; c < 2; c++) { const o = out[c], t = tmp[c]; for (let i = 0; i < n; i++) { const v = t[i]; if (v === v && v < 1e4 && v > -1e4) o[i] += v * g; } }
  }
  // loudness: K-weighted and gated like a loudness meter, so a kick and a pad land where the mix wants them whatever the genre
  const m = Math.min(n, Math.round(CYC * (spec.lenC || 1) * SR)), kl = Float32Array.from(out[0].subarray(0, m)), kr = Float32Array.from(out[1].subarray(0, m));
  for (const ch of [kl, kr]) { highpass(ch, 38, .5); shelf(ch, 1500, 4); }
  const B = Math.round(.4 * SR), blocks = []; for (let i = 0; i + B <= m; i += Math.round(B / 4)) { let e = 0; for (let j = i; j < i + B; j++) e += kl[j] * kl[j] + kr[j] * kr[j]; blocks.push(e / B); }
  const lu = e => -.691 + 10 * Math.log10(e + 1e-20); let g1 = blocks.filter(e => lu(e) > -70); let k = 0;
  if (g1.length) { const rel = lu(g1.reduce((a, b) => a + b, 0) / g1.length) - 10; const g2 = g1.filter(e => lu(e) > rel); const L = lu(g2.reduce((a, b) => a + b, 0) / g2.length); k = Math.pow(10, (spec.target - L) / 20); }
  if (!(k < 1e4)) k = 0;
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
