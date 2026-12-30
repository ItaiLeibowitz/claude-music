// film.js: plays the piece. Nothing here is video: every point is one click from the score, drawn when it sounds.
const curve = pts => t => { if (t <= pts[0][0]) return pts[0][1]; for (let i = 1; i < pts.length; i++) if (t < pts[i][0]) { const [a, x] = pts[i - 1], [b, y] = pts[i]; return x + (y - x) * (t - a) / (b - a); } return pts[pts.length - 1][1]; };
async function loadFilm(st, onBytes) {
  const grab = async (u, w) => { const r = await fetch(u); if (!r.ok) throw Error(u); if (!r.body) { const b = await r.arrayBuffer(); onBytes(w); return b; } const rd = r.body.getReader(), parts = []; let n = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; onBytes(value.length); } const o = new Uint8Array(n); let k = 0; for (const p of parts) { o.set(p, k); k += p.length; } return o.buffer; };
  const inflate = async b => new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer());
  const bytes = s => { const b = atob(s), o = new Uint8Array(b.length); for (let i = 0; i < o.length; i++) o[i] = b.charCodeAt(i); return o; };
  const [jb, kb, ab] = await Promise.all([grab('film.json'), grab('clicks.json'), grab('one-at-a-time.mp3')]);
  const J = JSON.parse(new TextDecoder().decode(jb)), K = Object.assign({}, ...JSON.parse(new TextDecoder().decode(kb))), raw = await inflate(bytes(K.clicks)), du = new Float32Array((await inflate(bytes(K.dust))).buffer);
  const Zt = t => { const x = clamp(t * 20, 0, J.Z.length - 1.001), i = x | 0; return J.Z[i] + (J.Z[i + 1] - J.Z[i]) * (x - i); };
  // ---- unpack: each voice's clicks in the order it made them
  const dv = new DataView(raw.buffer), nv = dv.getUint32(0, true), n = dv.getUint32(4, true); let o = 8; const head = []; for (let i = 0; i < nv * 3; i++, o += 4) head.push(dv.getUint32(o, true));
  const plane = w => { const p = []; for (let i = 0; i < w; i++) { p.push(raw.subarray(o, o + n)); o += n; } return p; };
  const pt = plane(4), px = plane(2), py = plane(2), [lv] = plane(1), ph = plane(2), pp = plane(2);
  const tick = new Int32Array(n), X = new Int16Array(n), Y = new Int16Array(n), hz = new Uint16Array(n), pit = new Uint16Array(n); let acc = 0;
  for (let i = 0; i < n; i++) { acc += pt[0][i] | pt[1][i] << 8 | pt[2][i] << 16 | pt[3][i] << 24; tick[i] = acc; X[i] = px[0][i] | px[1][i] << 8; Y[i] = py[0][i] | py[1][i] << 8; hz[i] = ph[0][i] | ph[1][i] << 8; pit[i] = pp[0][i] | pp[1][i] << 8; }
  const col = new Uint8Array(n * 3), kind = new Uint8Array(n), eprev = new Uint8Array(n), back = new Uint8Array(n), Z = new Float32Array(n), HZ = f => 2 ** (f / 4096 - 2);
  let s = 0; for (let v = 0; v < nv; v++) { const m = head[v * 3], k = head[v * 3 + 1], turn = head[v * 3 + 2];
    for (let i = s; i < s + m; i++) { const l2 = hz[i] / 4096 - 2, f = 2 ** l2, c = hue(pit[i] / 4096, clamp((l2 - 4.1) / 1.5)); col[i * 3] = c[0] * 255; col[i * 3 + 1] = c[1] * 255; col[i * 3 + 2] = c[2] * 255; kind[i] = k; Z[i] = Zt(tick[i] / 96000);
      if (turn && i > s && (tick[i] - tick[i - 1]) / 96000 < 1.9 / Math.max(f, .4)) eprev[i] = 1;
      const b = turn > 1 ? turn : Math.max(1, Math.round(f / 64)); if (turn && b < 256 && i - b >= s && (tick[i] - tick[i - b]) / 96000 < 1.5 * b / Math.max(f, .4)) back[i] = b; }
    s += m; }
  // ---- put everything in time order
  let idx = new Uint32Array(n), tmp = new Uint32Array(n); for (let i = 0; i < n; i++) idx[i] = i;
  for (const sh of [0, 13]) { const c = new Uint32Array(8193); for (let i = 0; i < n; i++) c[(tick[i] >> sh & 8191) + 1]++; for (let i = 0; i < 8192; i++) c[i + 1] += c[i]; for (let i = 0; i < n; i++) { const j = idx[i]; tmp[c[tick[j] >> sh & 8191]++] = j; } [idx, tmp] = [tmp, idx]; }
  const pack = cnt => { const b = new ArrayBuffer(cnt * 20); return { b, i16: new Int16Array(b), f32: new Float32Array(b), u8: new Uint8Array(b), u16: new Uint16Array(b), k: 0, T: [] }; };
  const put = (P, i, zz, t, c, l, h, kd, own) => { const k = P.k++; P.i16[k * 10] = X[i]; P.i16[k * 10 + 1] = Y[i]; P.f32[k * 5 + 1] = zz; P.f32[k * 5 + 2] = t; P.u8[k * 20 + 12] = col[c * 3]; P.u8[k * 20 + 13] = col[c * 3 + 1]; P.u8[k * 20 + 14] = col[c * 3 + 2]; P.u8[k * 20 + 15] = l; P.u16[k * 10 + 8] = h; P.u16[k * 10 + 9] = kd * 16384 + Math.min(16383, own * 8192); };
  let ne = 0, nt = 0; for (let i = 0; i < n; i++) { ne += eprev[i]; nt += back[i] ? 1 : 0; }
  const A = pack(n), B = pack(ne * 2), C = pack(nt * 2), tA = new Float32Array(n), tB = new Float32Array(ne), tC = new Float32Array(nt); let ib = 0, ic = 0;
  for (let q = 0; q < n; q++) { const i = idx[q], t = tick[i] / 96000; tA[q] = t; put(A, i, Z[i], t, i, lv[i], hz[i], kind[i], 0);
    for (const [ok, P, T, b] of [[eprev[i], B, tB, 1], [back[i], C, tC, back[i]]]) if (ok) { const p = i - b, l = Math.min(lv[p], lv[i]); T[P === B ? ib++ : ic++] = t; put(P, p, Z[p], t, i, l, hz[i], kind[i], t - tick[p] / 96000); put(P, i, Z[i], t, i, l, hz[i], kind[i], 0); } }
  const pts = st.still(A.b), edg = st.still(B.b), thr = st.still(C.b);
  // dust, knocks and rain
  const dd = []; for (let i = 0; i < du.length; i += 7) dd.push([...du.subarray(i, i + 7), 0]); for (const r of J.D) dd.push(r); dd.sort((a, b) => a[0] - b[0]);
  const Dp = pack(dd.length), tD = new Float32Array(dd.length); dd.forEach((r, k) => { tD[k] = r[0]; const sc = v => clamp(Math.round(v * 7000), -32767, 32767); Dp.i16[k * 10] = sc(r[1]); Dp.i16[k * 10 + 1] = sc(r[2]); Dp.f32[k * 5 + 1] = Zt(r[0]); Dp.f32[k * 5 + 2] = r[0]; for (let j = 0; j < 3; j++) Dp.u8[k * 20 + 12 + j] = r[4 + j] * 255; Dp.u8[k * 20 + 15] = clamp(r[3] / 5) * 255; Dp.u16[k * 10 + 8] = 16384; Dp.u16[k * 10 + 9] = r[7] * 16384; });
  const dust = st.still(Dp.b), rain = J.D.filter(r => r[7] === 2), bars = st.live(); { const q = []; for (const [t, r, l, k] of J.R) if (k && t < 239) for (const y of [-r, r]) q.push(0, y, 0, t, 1, .93, .84, l * .1, 8192, 0); bars.set(q); }
  const find = (T, x) => { let a = 0, b = T.length; while (a < b) { const m = a + b >> 1; T[m] < x ? a = m + 1 : b = m; } return a; };
  const tR = J.R.map(r => r[0]), tP = J.P.map(r => r[0]), GOLD = Math.log2((1 + 5 ** .5) / 2), rad = f => (256 / f) ** GOLD;

  // ---- how the picture breathes over the piece (the same curves as the rendered film)
  const win = curve([[0, 6], [20, 9], [28, 27], [29.9, 28], [30, 34], [35.5, 34], [37, 14], [48, 14], [62, 12], [116, 12], [126, 16], [140, 16], [160, 14], [172, 9], [206, 10], [214, 14], [220, 9], [240, 6]]);
  const fog = curve([[0, 3.2], [17, 3.2], [24, 2.8], [28, 5], [30, 5], [32, 40], [34.6, 40], [36.2, 4.5], [47, 4.2], [68, 3.4], [116, 4], [126, 5], [140, 5], [172, 2.6], [206, 3.6], [214, 4], [222, 3], [256, 3]]);
  const eg = curve([[0, .3], [18, .3], [28, .8], [31, .22], [47, .25], [50, .5], [68, .5], [116, 1], [140, .5], [206, .5], [220, .35], [256, .35]]), tg = curve([[0, 1], [28, 1], [30, 1.5], [47, 1.5], [50, 1.1], [68, 1], [256, 1]]), mem = curve([[30.5, 1], [32.2, 7], [34.4, 7], [35.6, 1]]);
  const expo = curve([[0, 1.08], [28, 1], [30, 1.05], [32, 1.5], [35.5, 1.5], [37, 1.2], [48, 1.05], [66, 1], [69, 1.35], [75.5, 1.35], [77, 1.08], [116, 1.08], [120, 1], [171.9, 1], [172, 1.25], [205, 1.25], [208, 1.05], [256, 1.05]]);
  const hold = curve([[68, .4], [75, .4], [78, .16], [256, .16]]), squeeze = t => t < 150 ? 1 : t < 172 ? 1 - .72 * ((t - 150) / 22) ** 2.2 : 1 - .72 * Math.exp(-(t - 172) / .16);
  const slowR = (n, t) => { const b = rad([256, 320, 384][n - 4]), g = 2.16 - .22 * (n - 4), u = smooth(67.9, 70.1, t); return b + (g - b) * u; };
  const cam = t => { const x = clamp(t * 10, 0, J.cam.length - 1.001), i = x | 0, u = x - i; let [yaw, pit, dist, lz, fov, roll, ox, oy] = J.cam[i].map((a, k) => a + (J.cam[i + 1][k] - a) * u);
    const q = find(tR, t + 1e-6); for (let k = Math.max(0, q - 6); k < q; k++) { const [rt, , l, kd] = J.R[k], age = t - rt; if (kd === 1) dist *= 1 - .03 * l * Math.exp(-age / .11); if (kd === 0) { const e = .035 * l * Math.exp(-age / .28); ox += e * Math.sin(age * 71); oy += e * Math.sin(age * 83 + 1); dist *= 1 - .05 * l * Math.exp(-age / .3); } }
    return { ...lens(yaw, pit, dist, lz, roll, ox, oy), fov }; };
  const extraL = st.live(), extraP = st.live(), HK = 32768, szk = s => (Math.log2(s * 1000) + 2) * 4096;

  function draw(t) {
    const asp = st.W / st.H, fit = Math.min(1, asp * 1.24);
    if (t >= 240) { const age = t - 240, up = Math.exp(-age / .16), fade = curve([[240, 1], [247.2, 1], [250.6, 0]])(t) ** 1.6; st.begin({ t: 0, Z: 0, pos: [0, 0, 3], m: new Float32Array(9), foc: 2, fog: 3, G: [1, 1, 1], turn: [-5.2 * age * Math.PI / 180, 1 + .012 * age] }); if (fade > 0) { st.draw('line', edg, 9); st.draw('line', bars, 9); st.draw('dot', pts, 9); st.draw('dot', dust, 8); } st.end((1 + 1.5 * up) * fade, 1 + 2.4 * up, .25); return []; }
    const C = cam(t), foc = fit / Math.tan(C.fov * Math.PI / 360), Zn = Zt(t), sq = squeeze(t), w = win(t);
    st.begin({ t, Z: Zn, pos: C.pos, m: C.m, foc, sq, fog: fog(t), G: [eg(t), tg(t), mem(t)] });
    const seg = (T, b, M, per, kindOf) => { const a = find(T, t - w), z = find(T, t + 1e-4); st.draw(kindOf, b, M, a * per, (z - a) * per); };
    seg(tB, edg, 0, 2, 'line'); seg(tC, thr, 1, 2, 'line'); seg(tA, pts, 3, 1, 'dot'); { const a = find(tA, t - 1.2), z = find(tA, t + 1e-4); st.draw('dot', pts, 4, a, z - a); }
    { const a = find(tD, t - Math.min(w, 7)), z = find(tD, t + 1e-4); st.draw('dot', dust, 5, a, z - a); }
    // rings, rain, and the slow wheel: few enough to draw by hand
    const L = [], P = [], ln = (x0, y0, z0, x1, y1, z1, c, g) => { const a = g / 5; L.push(x0, y0, z0, t, c[0], c[1], c[2], a, HK, 0, x1, y1, z1, t, c[0], c[1], c[2], a, HK, 0); };
    for (let k = find(tR, t - 6); k < J.R.length && tR[k] <= t; k++) { const [rt, r0, l, kd] = J.R[k], age = t - rt, r = r0 * (1 + (kd === 0 ? .55 * (1 - Math.exp(-age / .5)) : .05 * (1 - Math.exp(-age / .1)))), g = l * (Math.exp(-age / (kd === 0 ? .5 : .12)) * [1.6, .5, .6][kd] + (kd > 0 ? .085 * Math.exp(-age / 1.7) : 0)); if (g < .003) continue; const z = Zt(rt); for (let i = 0; i < 120; i++) { const a = i / 120 * 6.28319, b = (i + 1) / 120 * 6.28319; ln(r * Math.cos(a), r * Math.sin(a), z, r * Math.cos(b), r * Math.sin(b), z, [1, .93, .84], g); } }
    for (const [rt, x, y, l] of rain) { const age = t - rt; if (age < 0 || age > 1.6) continue; const r = .02 + .34 * (1 - Math.exp(-age / .5)), z = Zt(rt), g = l * .3 * Math.exp(-age / .45); for (let i = 0; i < 40; i++) { const a = i / 40 * 6.28319, b = (i + 1) / 40 * 6.28319; ln(x + r * Math.cos(a), y + r * Math.sin(a), z, x + r * Math.cos(b), y + r * Math.sin(b), z, [1, 1, 1], g); } }
    for (let k = find(tP, t - 4); k < J.P.length && tP[k] <= t; k++) { const [pt, n, l] = J.P[k], age = t - pt, r = slowR(n, pt), a = Math.PI / 2 - Math.PI * (pt % 2), x = r * Math.cos(a), y = r * Math.sin(a), z = Zt(pt), c = hue(Math.log2([256, 320, 384][n - 4]), .9), f = Math.exp(-age / .2);
      for (const [s, g] of [[.016 + .016 * f, l * (2.4 * f + .22 * Math.exp(-age / 1.4))], [.1, l * f * .22]]) P.push(x, y, z, t, c[0], c[1], c[2], g / 5, szk(s), 0);
      const t0 = pt - 2 / n; if (t0 > 67.7) { const r0 = slowR(n, t0), a0 = a + 2 * Math.PI / n; ln(r0 * Math.cos(a0), r0 * Math.sin(a0), Zt(t0), x, y, z, c, l * (.62 * Math.exp(-age / .34) + hold(t) * Math.exp(-((age / 1.9) ** 2)))); } }
    extraL.set(L); extraP.set(P); st.draw('line', extraL, 2); st.draw('dot', extraP, 6); st.end(expo(t), 1, .55);
    // ---- the words, one at a time
    const out = [], at = (Zw, w, size, a) => { const q = [-C.pos[0], -C.pos[1], Zw - Zn - C.pos[2]], v = [0, 1, 2].map(i => C.m[i * 3] * q[0] + C.m[i * 3 + 1] * q[1] + C.m[i * 3 + 2] * q[2]); if (v[2] > .2) out.push([w, .5 + v[0] * foc / v[2] / asp / 2, .5 - v[1] * foc / v[2] / 2, size(foc / 2 / v[2]), a]); };
    for (const [W, lo, hi] of [[J.win, 0, 26], [J.wout, 215, 240]]) if (t >= lo && t < hi) { let i = -1; while (i + 1 < W.length && W[i + 1][0] <= t + 1e-6) i++; if (i >= 0 && W[i][1]) { const age = t - W[i][0]; out.push([W[i][1], .5, .5, .085 * Math.max(.72, fit), (.34 + Math.exp(-age / .16)) * Math.exp(-Math.max(0, age - .75) / .22) * (lo ? 1 : 1 - smooth(21, 22.4, t))]); } }
    if (t >= 140 && t < 172) { const k = Math.floor(Math.log2(32 / Math.max(172 - t, .02)) + 1e-9), d = 2 / 2 ** k, i = Math.floor((t - 140) / d + 1e-6), age = t - 140 - i * d; at(Zn, ['one', 'at', 'a', 'time'][i % 4], s => clamp(.26 * s, .055, .11), Math.min(1, age / .05 + .4) * (.55 + .55 * Math.exp(-age / .3)) * Math.exp(-Math.max(0, age - d * .85) / .12)); }
    for (const [t0, w, d] of J.sung) { const age = t - t0; if (age >= 0 && age < d + 1.6) at(Zt(clamp(t, t0, t0 + d * .72)), w, s => Math.min(.24 * s, .118), Math.min(1, age / .07) * Math.exp(-Math.max(0, age - d * .9) / .3) * (.62 + .5 * Math.exp(-age / .3)) * 1.1); }
    return out;
  }
  return { draw, audio: ab, first: J.first, count: J.n, length: 256 };
}
