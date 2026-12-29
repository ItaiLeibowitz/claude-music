/* Remind Me: the composer. Every seed is a different song with the same story:
   a first melody, a short memory, a wrong recollection, a reminder. */
(function (G) {
function mulberry32(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const MODES = {major:[0,2,4,5,7,9,11], minor:[0,2,3,5,7,8,10], dorian:[0,2,3,5,7,9,10], mixolydian:[0,2,4,5,7,9,10], lydian:[0,2,4,6,7,9,11]};
const PROGS = {
  major: [[0,4,5,3],[5,3,0,4],[0,5,3,4],[3,0,4,5],[0,2,3,4],[0,3,5,4],[3,4,2,5],[0,3,1,4]],
  minor: [[0,5,2,6],[0,3,5,4],[0,6,5,6],[0,5,3,4],[5,6,0,0],[0,2,6,5]],
  dorian: [[0,3,0,3],[0,6,3,0],[0,3,6,4]],
  mixolydian: [[0,6,3,0],[0,6,4,3],[3,6,0,0]],
  lydian: [[0,1,0,1],[0,1,2,1],[0,4,1,0]]};
const NOTE = ['C','D♭','D','E♭','E','F','F♯','G','A♭','A','B♭','B'];
const ORIG = {
  U1: [[0,1.5,66,.9],[1.5,.5,69,.85],[2,2,71,.95],[4,1,74,1],[5,.5,73,.9],[5.5,.5,71,.85],[6,2,69,.9],[8,1.5,66,.9],[9.5,.5,64,.8],[10,1,66,.85],[11,1,69,.9],[12,3.2,64,.9]],
  A1: [[2.5,.5,74,.7],[3,.5,76,.7],[3.5,.75,78,.8],[6.5,.5,81,.7],[7,1,78,.7],[11.5,.5,76,.6],[13,.5,73,.6],[13.5,.5,74,.6],[14,2,76,.7]],
  U4: [[.5,3.5,69,.8],[4.5,1.5,74,.85],[6,2,78,.9],[8.5,3.5,76,.85],[12.5,1.5,73,.8],[14,2,69,.75]],
  U7: [[0,1,69,.8],[1,1,71,.8],[2,1,74,.85],[3,1,76,.9],[4,3.5,78,.9]],
  A11: [[0,2,74,.7],[2,2,76,.7],[4,4,78,.8],[8,3,76,.7],[11,1,74,.6],[12,4,73,.6]],
  chords: [{b:0,d:4,v:[59,62,66,69,73],root:35},{b:4,d:4,v:[59,62,66,69,74],root:31},{b:8,d:4,v:[57,62,64,66,69],root:30},{b:12,d:2,v:[57,62,64,69,71],root:33},{b:14,d:2,v:[57,61,64,69,71],root:33}]
};
const SCRIPT = ['U1','A1','U2','A2','U3','A3','U4','A4','U5','A5','U6','A6','U7','A7','U8','A8','U1','A9','U10','A10','U11','A11'];

function compose(seed) {
  const R = mulberry32((seed * 2654435761) >>> 0);
  const pick = a => a[Math.floor(R() * a.length)], chance = p => R() < p;
  const wpick = (items, ws) => { let s = 0; for (const w of ws) s += w; let r = R() * s; for (let i = 0; i < items.length; i++) { r -= ws[i]; if (r <= 0) return items[i]; } return items[items.length - 1]; };
  const orig = seed === 1;
  // ---------------------------------------------------------------- key, mode, tempo, harmony
  const mode = orig ? 'major' : wpick(['major','minor','dorian','mixolydian','lydian'], [.33,.25,.15,.12,.15]);
  const tonic = orig ? 2 : Math.floor(R() * 12);
  const bpm = orig ? 88 : Math.round(80 + R() * 16);
  const beat = 60 / bpm;
  const sc = MODES[mode];
  const stepMidi = s => 12 * Math.floor(s / 7) + sc[((s % 7) + 7) % 7];
  const pcsOf = st => st.map(s => (tonic + stepMidi(s)) % 12);
  let chords;
  if (orig) chords = ORIG.chords.map(c => ({...c, pcs: [...new Set(c.v.map(m => m % 12))]}));
  else {
    const prog = pick(PROGS[mode]); const lush = chance(.6); let prev = null;
    chords = prog.map((d, i) => {
      const st = [d, d + 2, d + 4, d + 6].concat(lush ? [d + 8] : []);
      const pcs = pcsOf(st);
      let v = pcs.map(pc => { let m = 48 + pc; while (m < 55) m += 12; while (m > 74) m -= 12; return m; });
      v = [...new Set(v)].sort((a, b) => a - b);
      let root = 24 + pcs[0]; while (root < 33) root += 12; while (root > 44) root -= 12;
      prev = v; return {b: i * 4, d: 4, v, root, pcs, triad: pcs.slice(0, 3)};
    });
  }
  chords.forEach(c => { if (!c.triad) c.triad = [c.root % 12, ...c.pcs.filter(p => p !== c.root % 12).slice(0, 2)]; });
  const chordAt = b => { b = ((b % 16) + 16) % 16; for (const c of chords) if (b >= c.b && b < c.b + c.d) return c; return chords[0]; };
  const isCT = (m, b) => chordAt(b).pcs.includes(((m % 12) + 12) % 12);
  const isTriad = (m, b) => chordAt(b).triad.includes(((m % 12) + 12) % 12);
  const scaleIn = (lo, hi) => { const out = []; for (let m = lo; m <= hi; m++) if (sc.includes(((m - tonic) % 12 + 12) % 12)) out.push(m); return out; };

  // ---------------------------------------------------------------- the first melody: write 300, keep the most singable
  const voice = orig ? 'ooh' : wpick(['ooh','aah','flute'], [.55,.27,.18]);
  const RANGE = {ooh: [64, 79], aah: [58, 74], flute: [67, 84]}[voice];
  const SC_ = scaleIn(RANGE[0], RANGE[1]);
  const MOT = [[1.5,.5,2],[1,1,2],[1,.5,.5,2],[.5,.5,1,2],[1.5,.5,1,1],[1,1,1,1],[2,1,1],[.75,.25,1,2],[1,.5,.5,1,1],[.5,1,.5,2],[1.5,1.5,1]];
  const END = [[3],[1,2],[.5,.5,2],[2,1],[1.5,1.5]];
  function genMelody() {
    const m1 = pick(MOT), m2 = pick(MOT), m3 = chance(.7) ? m1 : pick(MOT), m4 = pick(END);
    const rh = []; [m1, m2, m3, m4].forEach((m, bar) => { let b = bar * 4; for (const d of m) { rh.push([b, d]); b += d; } });
    const notes = []; let cur;
    const mid = Math.floor(SC_.length / 2);
    const starts = SC_.map((m, i) => i).filter(i => isTriad(SC_[i], 0) && Math.abs(i - mid) <= 4);
    cur = starts.length ? pick(starts) : mid; let lastLeap = 0;
    for (let k = 0; k < rh.length; k++) {
      const [b, d] = rh[k];
      if (k > 0) {
        const ws = [], cs = [];
        for (let j = cur - 4; j <= cur + 4; j++) {
          if (j < 0 || j >= SC_.length) continue;
          const dist = Math.abs(j - cur); let w = [.22, 1, .55, .3, .14][dist];
          const strong = b % 2 === 0;
          if (strong) w *= isCT(SC_[j], b) ? (isTriad(SC_[j], b) ? 3 : 2) : .45;
          if (Math.abs(lastLeap) >= 2 && Math.sign(j - cur) === Math.sign(lastLeap)) w *= .35;
          if (Math.abs(lastLeap) >= 2 && Math.sign(j - cur) === -Math.sign(lastLeap) && dist === 1) w *= 1.7;
          if (notes.length >= 2 && notes[notes.length - 1][2] === notes[notes.length - 2][2] && j === cur) w *= .2;
          ws.push(w); cs.push(j);
        }
        const nj = wpick(cs, ws); lastLeap = nj - cur; cur = nj;
      }
      notes.push([b, d, SC_[cur], .85 + .15 * (b % 4 === 0 ? 1 : 0)]);
    }
    if (chance(.45)) {   // bar 3 echoes bar 1, shifted: a sequence
      const sh = pick([-2, -1, 1]); const b1 = notes.filter(n => n[0] < 4), b3 = notes.filter(n => n[0] >= 8 && n[0] < 12);
      if (b1.length === b3.length) b3.forEach((n, i) => { let j = SC_.indexOf(b1[i][2]) + sh; j = Math.max(0, Math.min(SC_.length - 1, j)); n[2] = SC_[j];
        if (n[0] % 2 === 0 && !isCT(n[2], n[0])) { const up = SC_[Math.min(SC_.length - 1, j + 1)], dn = SC_[Math.max(0, j - 1)]; n[2] = isCT(up, n[0]) ? up : (isCT(dn, n[0]) ? dn : n[2]); } });
    }
    const last = notes[notes.length - 1]; last[1] = Math.min(last[1] + .2, 16 - last[0] - .3);
    return notes;
  }
  function score(n) {
    let s = 0, strong = 0, sct = 0, steps = 0, leaps = 0, trip = 0;
    for (let i = 0; i < n.length; i++) {
      if (n[i][0] % 2 === 0) { strong++; if (isCT(n[i][2], n[i][0])) sct++; }
      if (i) { const iv = Math.abs(n[i][2] - n[i - 1][2]); if (iv <= 2 && iv > 0) steps++; if (iv > 7) leaps++; }
      if (i > 1 && n[i][2] === n[i - 1][2] && n[i][2] === n[i - 2][2]) trip++;
    }
    const ps = n.map(x => x[2]), hi = Math.max(...ps), lo = Math.min(...ps);
    s += 2.2 * sct / Math.max(1, strong) + 1.6 * steps / Math.max(1, n.length - 1) - 1.4 * leaps - .18 * Math.max(0, hi - lo - 10) - .6 * trip;
    const hiAt = n.filter(x => x[2] === hi); if (hiAt.length === 1 && hiAt[0][0] >= 3 && hiAt[0][0] < 12) s += 1;
    const L = n[n.length - 1]; if (isCT(L[2], L[0])) s += (L[2] % 12 === chordAt(L[0]).root % 12) ? .4 : 1;
    if (Math.abs(n[0][2] - L[2]) <= 4) s += .5;
    if (hi - lo < 5) s -= 1;
    return s;
  }
  let U1;
  if (orig) U1 = ORIG.U1.map(x => x.slice());
  else { let best = null, bs = -1e9; for (let k = 0; k < 300; k++) { const m = genMelody(), s = score(m); if (s > bs) { bs = s; best = m; } } U1 = best; }

  // ---------------------------------------------------------------- everything else grows from it
  const SCwide = scaleIn(40, 96);
  const nearestScale = (m) => SCwide.reduce((a, b) => Math.abs(b - m) < Math.abs(a - m) ? b : a);
  const stepFrom = (m, k) => { const i = SCwide.indexOf(nearestScale(m)); return SCwide[Math.max(0, Math.min(SCwide.length - 1, i + k))]; };
  const ctNear = (m, b, dir = 0) => { const pcs = chordAt(b).pcs; let best = m, bd = 99; for (let x = m - 7; x <= m + 7; x++) if (pcs.includes(((x % 12) + 12) % 12)) { const dd = Math.abs(x - m) + (dir && Math.sign(x - m) !== dir ? 3 : 0); if (dd < bd && x !== m) { bd = dd; best = x; } } return best; };
  const up = (m, lo, hi) => { while (m < lo) m += 12; while (m > hi) m -= 12; return m; };
  // A1: an answer in bells, in the long notes' shadows
  let A1 = [];
  if (orig) A1 = ORIG.A1.map(x => x.slice());
  else for (const n of U1) if (n[1] >= 1.5) {
    const s0 = n[0] + Math.ceil(n[1] / 2 * 2) / 2, k = Math.min(3, Math.floor((n[0] + n[1] - s0) / .5)); let m = up(n[2] + 12, 70, 86); const dir = chance(.5) ? 1 : -1;
    for (let i = 0; i < k; i++) { A1.push([s0 + i * .5, i === k - 1 ? .9 : .5, m, .7]); m = stepFrom(m, dir * (chance(.6) ? 1 : 2)); }
  }
  // U2: comping
  const COMP = [[[0,1.2,.85],[1.5,1,.7],[3,.8,.65]],[[0,2,.8],[2,2,.7]],[[0,.6,.8],[.75,.6,.6],[2,.6,.75],[2.75,1.1,.6]],[[0,3.5,.75]],[[.5,1,.75],[2.5,1.4,.7]]];
  const cpat = orig ? COMP[0] : pick(COMP); const U2 = [];
  for (let bar = 0; bar < 4; bar++) for (const [bt, du, v] of cpat) { const c = chordAt(bar * 4 + bt); for (const m of c.v) U2.push([bar * 4 + bt, du, m, v]); }
  // A2: bass + soft kick
  const BPAT = [[[0,1.5,0],[1.5,.5,12],[2,1.75,0]],[[0,1,0],[1,1,0],[2,1,7],[3,1,0]],[[0,3.5,0]],[[0,.75,0],[.75,.75,0],[1.5,2.4,0]],[[0,1.5,0],[2,1.5,0],[3.5,.5,12]]];
  const bpat = orig ? BPAT[0] : pick(BPAT); const BASS = [];
  for (let bar = 0; bar < 4; bar++) for (const [bt, du, iv] of bpat) { const c = chordAt(bar * 4 + bt); BASS.push([bar * 4 + bt, du, c.root + iv, .85]); }
  const KICK_SOFT = [0, 2, 4, 6, 8, 10, 12, 14];
  // U3: groove
  const swing = orig ? .03 : pick([0, .02, .04]);
  const half = !orig && chance(.3);
  const U3 = {hats: [], snares: [], shakers: []};
  for (let st = 0; st < 64; st++) { const b = st / 4 + (st % 2 ? swing : 0);
    U3.hats.push([b, st % 4 === 2 ? .35 : (st % 2 === 0 ? .21 : .14)]);
    if (half ? st % 16 === 8 : st % 8 === 4) U3.snares.push([b, .45]);
    if (st % 4 === 2) U3.shakers.push([b, .25]); }
  // A3: arpeggio
  const ARP = [[0,1,2,3,4,3,2,1],[0,2,1,3,2,4,3,1],[0,1,2,3,0,1,2,3],[3,2,1,0,1,2,3,4]];
  const apat = orig ? ARP[0] : pick(ARP); const A3 = [];
  for (let st = 0; st < 64; st++) { const b = st / 4, c = chordAt(b); A3.push([b, .3, c.v[apat[st % 8] % c.v.length] + 12, st % 4 === 0 ? 1 : .6]); }
  // U4: counter-melody, high and slow
  let U4 = [];
  if (orig) U4 = ORIG.U4.map(x => x.slice());
  else { let prev = up(U1[0][2] + 3, 69, 84);
    for (let bar = 0; bar < 4; bar++) { const segs = chance(.5) ? [[.5, 3.5]] : [[.5, 1.5], [2, 2]];
      for (const [o, d] of segs) { const b = bar * 4 + o; let m = ctNear(prev, b); m = up(m, 69, 84);
        const mel = U1.find(n => b >= n[0] && b < n[0] + n[1]); if (mel && (mel[2] % 12) === (m % 12)) m = up(ctNear(m, b, 1), 69, 84);
        U4.push([b, d, m, .8]); prev = m; } } }
  // U5: tabla, tuned to the key
  const TAB = [['dha','.','tin','na','na','.','ge','na','.','tin','na','.','ge','.','tin','na'],['dha','.','na','.','tin','na','ge','.','dha','.','na','tin','na','.','ge','na'],['na','tin','na','.','ge','.','na','tin','.','na','ge','.','tin','na','ge','.']];
  const tpat = orig ? TAB[0] : pick(TAB); const U5 = {hits: [], pitch: 60 + tonic > 71 ? 48 + tonic : 60 + tonic};
  for (let st = 0; st < 64; st++) { const bol = tpat[st % 16]; if (bol !== '.') U5.hits.push([st / 4 + (st % 2 ? .02 : 0), bol, st % 4 === 0 ? .5 : .35]); }
  // A5: 808 + kit
  const A5 = {sub: [], kicks: [], claps: [], ohats: []};
  const sp = orig ? [[0,2.5,0],[2.75,1.25,3]] : pick([[[0,2.5,0],[2.75,1.25,12]],[[0,3.5,0]],[[0,1.5,0],[1.5,1,0],[2.5,1.5,12]]]);
  for (let bar = 0; bar < 4; bar++) { for (const [bt, du, iv] of sp) A5.sub.push([bar * 4 + bt, du, chordAt(bar * 4).root + iv, .9]);
    for (const bt of (orig ? [0,.75,2.5] : pick([[0,.75,2.5],[0,1.5,2.5],[0,2],[0,.75,1.5,2.5]]))) A5.kicks.push(bar * 4 + bt);
    for (const bt of [1, 3]) A5.claps.push(bar * 4 + bt); for (const bt of [.5,1.5,2.5,3.5]) A5.ohats.push(bar * 4 + bt); }
  // U6: vocal chops on chord tones
  const CH = [[[.5,.25,-1],[1.25,.25,-2],[2,.5,-1],[3,.25,-3],[3.5,.25,-2]],[[0,.5,-1],[1,.25,-2],[1.5,.5,-3],[2.5,.25,-1],[3,.5,-2]],[[.75,.25,-1],[1.5,.25,-2],[2.25,.25,-1],[3,.75,-3]]];
  const chp = orig ? CH[0] : pick(CH); const U6 = [];
  for (let bar = 0; bar < 4; bar++) { const c = chordAt(bar * 4 + 1); const hi = c.v.map(m => up(m + 12, 66, 81)).sort((a, b) => a - b);
    for (const [bt, du, k] of chp) U6.push([bar * 4 + bt, du, hi[((k % hi.length) + hi.length) % hi.length], .8]); }
  // A6: cascades
  const A6 = [];
  for (let bar = 0; bar < 4; bar++) { const c = chordAt(bar * 4); const top = [...new Set(c.v.flatMap(m => [m + 12, m + 24]))].filter(m => m <= 98).sort((a, b) => b - a);
    top.slice(0, 8).forEach((m, i) => A6.push([bar * 4 + 2 + i * .125, .4, m, .7 - i * .05])); A6.push([bar * 4, 1.5, top[0], .6]); }
  // U7: a question that doesn't resolve
  let U7;
  if (orig) U7 = ORIG.U7.map(x => x.slice());
  else { let m = SC_[Math.floor(SC_.length / 2) - 2] || SC_[0]; U7 = []; for (let i = 0; i < 4; i++) { U7.push([i, 1, m, .8 + i * .03]); m = stepFrom(m, 1); }
    let hold = stepFrom(m, 0); if (isTriad(hold, 4)) hold = stepFrom(hold, 1); U7.push([4, 3.5, hold, .9]); }
  const U7chords = [[0, 3.5], [4, 3.5]].flatMap(([b, d]) => chordAt(b).v.map(m => [b, d, m, .5]));
  // A7, A8: trying to remember. fluent, in key, wrong
  const mutate = (n, i) => { const alts = []; for (let k = -3; k <= 3; k++) { if (!k) continue; const m = stepFrom(n[2], k); if (m !== n[2]) alts.push(m); }
    const good = alts.filter(m => n[0] % 2 ? true : isCT(m, n[0])); return (good.length ? pick(good) : pick(alts)); };
  const A7 = U1.map(n => n.slice(0, 4).concat([0])), k0 = Math.ceil(U1.length * .42);
  if (orig) { [[4,71],[5,69],[6,67],[8,62],[9,64],[10,66],[11,62]].forEach(([i, m]) => { A7[i][2] = m; A7[i][4] = 1; }); }
  else { for (let i = k0; i < A7.length; i++) { if (i === A7.length - 1) { const t = up(tonic + 60, 60, 79); A7[i][2] = nearestScale(t + (Math.abs(t - A7[i - 1][2]) > 7 ? (t > A7[i - 1][2] ? -12 : 12) : 0)); } else A7[i][2] = mutate(A7[i], i); A7[i][4] = A7[i][2] !== U1[i][2] ? 1 : 0; } }
  const A8 = U1.map(n => n.slice(0, 4).concat([0]));
  if (orig) { [[9,62],[10,64],[11,69]].forEach(([i, m]) => { A8[i][2] = m; A8[i][4] = 1; }); }
  else { for (let i = A8.length - 3; i < A8.length; i++) { if (chance(.8) || i === A8.length - 1) { A8[i][2] = mutate(A8[i], i); A8[i][4] = A8[i][2] !== U1[i][2] ? 1 : 0; } } }
  // A9: harmony under the melody, with the bass coming home
  const A9 = U1.map(n => { let h = stepFrom(n[2], -2); if (n[0] % 2 === 0 && !isCT(h, n[0])) { const s6 = stepFrom(n[2], -5); if (isCT(s6, n[0])) h = s6; } return [n[0], n[1], h, n[3] * .9]; });
  // A11: the last word, resolving home
  let A11;
  if (orig) A11 = ORIG.A11.map(x => x.slice());
  else { A11 = []; let m = up(chordAt(0).v[chordAt(0).v.length - 1] + 12, 72, 84);
    for (let bar = 0; bar < 3; bar++) { for (const [o, d] of [[0, 2], [2, 2]]) { const b = bar * 4 + o; m = up(ctNear(m, b, -1), 69, 84); A11.push([b, d, m, .7]); } }
    A11.push([12, 4, up(tonic + 72, 69, 84), .65]); }
  const SYS_END = {v: (orig ? [50,57,62,66,69,76] : [tonic + 36, tonic + 43, ...[0,2,4,6].map(s => up(tonic + 60 + stepMidi(s), 57, 78))])};
  const U11 = U1.filter(n => n[0] < 4).map(n => n.slice());

  // ---------------------------------------------------------------- how each turn sounds
  const vlayer = notes => voice === 'flute' ? {t: 'flute', notes} : {t: 'vocal', src: voice, notes};
  const SPEC = {
    SYS: {layers: [{t: 'pad', cut: 650, low: true, att: 1.2}], target: .022, wet: .4},
    SYS_END: {layers: [{t: 'hold', v: SYS_END.v, dur: 9}], target: .03, wet: .5, len: 11},
    U1: {layers: [vlayer(U1)], target: .07, wet: .45},
    A1: {layers: [{t: 'bells', notes: A1, dur: 2.6, bright: 1}], target: .045, wet: .5},
    U2: {layers: [{t: 'rhodes', notes: U2}], target: .05, wet: .3},
    A2: {layers: [{t: 'bass', notes: BASS}, {t: 'kick', beats: KICK_SOFT, g: .7}], target: .07, wet: .08},
    U3: {layers: [{t: 'drums', ...U3}], target: .045, wet: .15},
    A3: {layers: [{t: 'harp', notes: A3}], target: .04, wet: .35},
    U4: {layers: [{t: 'flute', notes: U4, pan: .25}], target: .045, wet: .4},
    A4: {layers: [{t: 'pad', cut: 2400, bright: true, att: 3.5, swell: true}], target: .045, wet: .5},
    U5: {layers: [{t: 'tabla', ...U5}], target: .045, wet: .2},
    A5: {layers: [{t: 'sub', notes: A5.sub}, {t: 'kick', beats: A5.kicks, g: .75}, {t: 'clap', beats: A5.claps, g: .4}, {t: 'ohat', beats: A5.ohats, g: .12}], target: .07, wet: .12},
    U6: {layers: [{t: 'chops', src: 'aah', notes: U6}], target: .045, wet: .35},
    A6: {layers: [{t: 'bells', notes: A6, dur: 1.6, bright: .7}], target: .035, wet: .55},
    U7: {layers: [{t: 'rhodes', notes: U7}, {t: 'rhodes', notes: U7chords, g: .6}], target: .05, wet: .45},
    A7: {layers: [{t: 'lead', notes: A7, pan: -.2}], target: .05, wet: .45},
    A8: {layers: [{t: 'lead', notes: A8, pan: -.2}], target: .05, wet: .45},
    A9: {layers: [{t: 'bells', notes: A9, dur: 2.4, bright: .8, g: .8}, {t: 'pad', cut: 1800, att: 2, g: .25}, {t: 'bass', notes: BASS, g: .9}, {t: 'kick', beats: KICK_SOFT, g: .6}], target: .06, wet: .3},
    U10: {layers: [{t: 'drums', ...U3, g: .6}, {t: 'tabla', ...U5, g: .5}], target: .055, wet: .15},
    A10: {layers: [{t: 'harp', notes: A3, g: .5}, {t: 'sub', notes: A5.sub, g: .7}, {t: 'kick', beats: A5.kicks, g: .55}, {t: 'clap', beats: A5.claps, g: .3}, {t: 'pad', cut: 2400, bright: true, att: 3, g: .45}], target: .065, wet: .25},
    U11: {layers: [vlayer(U11)], target: .06, wet: .55},
    A11: {layers: [{t: 'bells', notes: A11, dur: 3.2, bright: .8}], target: .05, wet: .6},
  };
  const NOTES = {U1, U11, A1, U2, A2: BASS, U3: U3.hats.filter((h, i) => i % 2 === 0).map(h => [h[0] - (h[0] % .5 ? swing : 0), .1, 84 + (h[1] > .3 ? 6 : 0), .5]),
    A3, U4, A4: chords.flatMap(c => c.v.slice(0, 3).map(m => [c.b, c.d, m + 12, .6])), U5: U5.hits.map(h => [h[0], .1, h[1] === 'ge' || h[1] === 'dha' ? 72 : 79, .6]),
    A5: A5.sub, U6, A6, U7: U7.concat(U7chords), A7, A8, A9, U10: U3.hats.filter((h, i) => i % 2 === 0).map(h => [h[0], .1, 84, .5]), A10: A3, A11, U8: []};
  const role = {}; for (const k in NOTES) role[k] = k[0] === 'U' ? 'user' : 'assistant';
  return {seed, mode, tonic, bpm, beat, cycle: 16 * beat, window: 6, weights: [1, .92, .82, .7, .55, .38], script: SCRIPT, chords, notes: NOTES, spec: SPEC, role, voice,
    label: NOTE[tonic] + ' ' + mode + ' · ' + bpm + ' bpm'};
}
G.Composer = {compose};
})(self);
