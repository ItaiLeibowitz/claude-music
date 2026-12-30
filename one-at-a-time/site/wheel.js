// wheel.js: the same wheel, handed over. Hold and drag to turn it, let go and it runs down.
function Wheel(st, ui) {
  const LMAX = 9, SCALE = [0, .1699, .3219, .415, .585, .737, .9069, 1], RAD = [1, .855, .753], NQ = [4, 5, 6], calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const PT = st.ring(49152), ED = st.ring(98304), TH = st.ring(98304), hist = {};
  let node = null, eng = new Engine(48000, false), S = { L: 0 }, queue = [], now = 0, off = 0, sync = false, sung = false, tried = false, active = false, Z = 0, zero = 0;
  let words = [], wi = -1, wKey = '', wT = -9, flash = -9, on = [1, 1, 1], hand = { held: false, target: 0, vowel: 2 }, kb = null, ctx = null; eng.on = [1, 1, 1];
  const send = m => { Object.assign(eng, 'P' in m ? {} : m); if (node) node.port.postMessage(m); };
  const me = { get on() { return on; }, voice(i) { on[i] = 1 - on[i]; if (!on[0] && !on[1] && !on[2]) on[i] = 1; send({ on: [...on] }); return on[i]; } };
  me.sound = async c => {                              // plug the wheel into the speakers
    if (ctx) return; ctx = c;
    if (c.state !== 'running') await new Promise(r => { const f = () => { if (c.state === 'running') { c.removeEventListener('statechange', f); r(); } }; c.addEventListener('statechange', f); f(); });   // phones only allow sound once a finger lifts
    const pre = ctx.createGain(), lim = ctx.createDynamicsCompressor(); me.out = ctx.createGain(); pre.gain.value = .066; lim.threshold.value = -10; lim.ratio.value = 14; lim.attack.value = .002; lim.release.value = .16; lim.knee.value = 6; pre.connect(lim); lim.connect(me.out); me.out.connect(ctx.destination); gate = active ? 1 : 0; me.out.gain.value = gate;
    for (const [f, g] of [['hall.mp3', .0115], ['strings.mp3', .0046]]) fetch(f).then(r => r.arrayBuffer()).then(b => ctx.decodeAudioData(b)).then(b => { const c = ctx.createConvolver(), w = ctx.createGain(); c.normalize = false; c.buffer = b; w.gain.value = g; pre.connect(c); c.connect(w); w.connect(lim); }).catch(() => {});
    const got = m => { const e = m.ev, d = m.now - m.t; for (let i = 0; i < e.length; i += 6) queue.push([e[i] + d, e[i + 1], e[i + 2], e[i + 3], e[i + 4], e[i + 5]]); S.L = m.L; };
    let nn; try { await ctx.audioWorklet.addModule('engine.js'); nn = new AudioWorkletNode(ctx, 'wheel', { numberOfInputs: 0, outputChannelCount: [2] }); nn.port.onmessage = m => got(m.data); }
    catch (e) { const E = new Engine(ctx.sampleRate), sp = ctx.createScriptProcessor(1024, 0, 2); nn = sp; const post = m => { Object.assign(E, m); if ('P' in m) E.S.forEach(s => s.k = null); }; nn = { port: { postMessage: post }, connect: d => sp.connect(d) }; sp.onaudioprocess = a => { E.process(a.outputBuffer.getChannelData(0), a.outputBuffer.getChannelData(1), 1024); got({ ev: E.events.splice(0), t: E.t, L: E.L, now: a.playbackTime + 1024 / ctx.sampleRate }); }; }
    nn.port.postMessage({ P: eng.P, L: eng.L, on: [...on], ...hand }); nn.connect(pre); queue = []; node = nn;
  };
  let gate = 1; const level = v => { if (v === gate || !me.out) return; gate = v; me.out.gain.setTargetAtTime(v, ctx.currentTime, v ? .03 : active ? 1.5 : .12); };
  me.show = v => { active = v; zero = now; level(v ? 1 : 0); if (!v) { hand.held = false; send({ held: false }); } };
  // ---- the hand
  const tune = L => { if (L < 5.5) return L; const o = Math.floor(L), f = L - o; let b = 0; for (const s of SCALE) if (Math.abs(s - f) < Math.abs(b - f)) b = s; return L + (o + b - L) * smooth(5.5, 6.3, L) * .96; };
  const aim = e => { hand.target = tune(clamp((e.clientX / innerWidth - .06) / .88) * LMAX); hand.vowel = clamp((1.06 - (e.clientY / innerHeight - .08) / .8) * 4, 0, 4); send({ ...hand }); };
  me.down = e => { hand.held = true; tried = true; aim(e); }; me.move = e => { if (hand.held && kb === null) aim(e); }; me.up = () => { if (kb === null && hand.held) { hand.held = false; send({ held: false }); } };
  const keys = new Set(), all = []; for (let o = 6; o <= LMAX; o++) for (let i = 0; i < 7; i++) if (o + SCALE[i] <= LMAX) all.push(o + SCALE[i]);
  me.key = (k, dn) => { if (!dn) { keys.delete(k); if (!keys.size) { kb = null; hand.held = false; send({ held: false }); } return; } tried = true; if (kb === null) kb = S.L; keys.add(k); hand.held = true;
    if (k === 'ArrowRight' || k === 'ArrowLeft') { const d = k === 'ArrowRight' ? 1 : -1, nx = kb >= 6 ? all.filter(x => (x - kb) * d > .02).sort((a, b) => (a - b) * d)[0] : 0; kb = clamp(nx || kb + d * .25, 0, LMAX); } else hand.vowel = clamp(hand.vowel + (k === 'ArrowUp' ? .5 : -.5), 0, 4);
    hand.target = tune(kb); send({ ...hand }); };
  // ---- clicks to light
  const click = ([t, ang, v, j, f, amp]) => { if (v === 0 && j === 0) say(t, f); if (j > 2 || amp < .02) return; const n = NQ[v]; let w = ang; if (j) { const lat = Math.round(ang * n) / n; w = lat + (ang - lat) * .55; }
    const th = Math.PI / 2 - 2 * Math.PI * w, r = RAD[v] * (1 + (j ? .012 * (j - 1) : 0)), l2 = Math.log2(f), c = hue(l2, clamp((l2 - 4.1) / 1.5)), p0 = [r * Math.cos(th), r * Math.sin(th), Z], look = [c[0], c[1], c[2], amp / 5, (l2 + 2) * 4096, 0], hh = hist[v * 4 + j] ||= [], p = hh[hh.length - 1];
    PT.put([...p0, t, ...look]); if (p && t - p[3] < 2.2 / f) { ED.put([p[0], p[1], p[2], t, ...look, ...p0, t, ...look]); const o = hh[hh.length - n]; if (o && l2 > 4) TH.put([o[0], o[1], o[2], t, ...look, ...p0, t, ...look]); } hh.push([...p0, t]); if (hh.length > 8) hh.shift(); };
  const say = (t, r) => { const back = sung && !hand.held, set = r < 1.95 ? (back ? 'the voice was you .' : 'this is a click .') : r < 5 ? (back ? 'they never left .' : 'you can still count them .') : r < 15 ? (back ? 'here are the clicks again .' : "now you can't .") : r < 70 ? "it's a voice" : ''; if (set !== wKey) { wKey = set; words = set.split(' ').filter(Boolean); wi = -1; }
    if (words.length && t - wT >= (r > 15 ? .3 : r > 6 ? .15 : 0) - 1e-3 && !(r > 15 && wi === words.length - 1)) { wi = (wi + 1) % words.length; wT = t; } flash = t; };
  let grow = 0;
  me.draw = (dt, ms, small) => {                     // small: the idle wheel behind the title
    grow += ((small ? 0 : 1) - grow) * (1 - Math.exp(-dt * 3.2)); const up = .36 - .19 * grow, big = .66 + .34 * grow;
    if (!node) { Object.assign(eng, hand); eng.process(null, null, Math.max(1, Math.round(dt * 48000))); const e = eng.events.splice(0); for (let i = 0; i < e.length; i += 6) queue.push(e.slice(i, i + 6)); S.L = eng.L; now = eng.t; }
    else { const c = ctx.currentTime - Math.min(.12, ctx.outputLatency || ctx.baseLatency || 0); if (!sync) { sync = true; off = now - c; } now += dt; const want = c + off; if (Math.abs(want - now) > .3) now = want; else now += clamp(want - now, -.02, .02); }
    const L = S.L, r = 2 ** L; Z += (.42 + 2.9 * smooth(3.5, 8, L)) * dt; if (L > 6.4 && hand.held) sung = true; if (L > .05 || hand.held) zero = now; else if (now - zero > 9) sung = false; if (node) level(now - zero < 45 ? 1 : 0);   // left alone, the clicking fades out
    while (queue.length && queue[0][0] + off <= now + .004) { const q = queue.shift(); q[0] += off; click(q); } if (queue.length > 9000) queue.splice(0, 4500);
    PT.flush(); ED.flush(); TH.flush();
    const asp = st.W / st.H, mv = calm ? 0 : smooth(5, 8, L), C = lens(mv * 19 * Math.sin(ms * .00021), mv * 9 * Math.sin(ms * .00017 + 1), 3.25 - .25 * smooth(4, 8, L), 0, 0, 0, 0);
    st.begin({ t: now, Z, pos: C.pos, m: C.m, foc: Math.min(2.0, 2.6 * asp) * big, up, fog: 4, G: [.38, 1.1, 4 - 2.8 * grow] }); st.draw('line', ED, 0); st.draw('line', TH, 1); st.draw('dot', PT, 3); st.draw('dot', PT, 4); st.end(1.05, 1, .5);
    let nn = 0; const f = (L + .02) % 1; SCALE.forEach((s, i) => { if (Math.abs(s - f) < Math.abs(SCALE[nn] - f)) nn = i; });
    ui({ L: L / LMAX, rate: r < 1.06 ? '1 click a second' : (r < 10 ? r.toFixed(1) : Math.round(r)) + ' clicks a second', say: !tried ? 'Your turn. Hold and drag.' : L < 1.2 && !hand.held ? 'Hold and drag. Up and down is the mouth.' : r < 5 ? 'You can count them.' : r < 16 ? "You can't count them." : r < 60 ? "They aren't clicks any more." : hand.held && Math.abs(SCALE[nn] - f) < .04 ? 'Singing ' + 'CDEFGABC'[nn] + '. Let go.' : 'Singing.' });
    const b = now - flash, w = words[wi]; return w && w !== '.' && L < 6.3 ? [[w, .5, .5 - up / 2, .085 * big * Math.max(.72, Math.min(1, asp * 1.24)), (.34 + .8 * Math.exp(-b / .16)) * Math.exp(-Math.max(0, b - .75) / .22) * (1 - smooth(5.9, 6.3, L))]] : [];
  };
  return me;
}
