/* Remind Me (club mix): the composer. Same story as the original, told on a dance floor:
   the hook is the first thing you said, it falls out of the mix, the breakdown is me trying to remember it,
   and the reminder is the drop. */
(function (G) {
function mulberry32(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const MODES = {minor:[0,2,3,5,7,8,10], dorian:[0,2,3,5,7,9,10], phrygian:[0,1,3,5,7,8,10], major:[0,2,4,5,7,9,11]};
const NOTE = ['C','D♭','D','E♭','E','F','F♯','G','A♭','A','B♭','B'];
const GENRES = {
  house:   {label:'house', bpm:[122,126], swing:.02, modes:{minor:[[0,5,2,6],[0,3,6,5],[0,6,5,6]], dorian:[[0,3],[0,3,0,6]]}, kick:'house', hook:['aah','ooh','organ'], chords:'organ', drop:'piano', bass:'offbeat', bassB:'octave', arp:'piano', lead2:'stab', answer:'piano', me:'piano', percA:'shaker', percB:'conga', percC:'tamb', hats:'house', col:[255,184,92]},
  techno:  {label:'techno', bpm:[128,133], swing:0, modes:{minor:[[0],[0,0,6,0],[0,5,0,5]], phrygian:[[0],[0,1,0,1]]}, kick:'techno', hook:['acid','stab','aah'], chords:'stab', drop:'stab', bass:'rolling', bassB:'rolling2', arp:'acid', lead2:'stab', answer:'pluck', me:'pluck', percA:'rim', percB:'ride', percC:'tom', hats:'techno', col:[255,90,90]},
  afro:    {label:'afro house', bpm:[120,124], swing:.03, modes:{minor:[[0,3],[0,6,5,6],[0,3,6,5]], dorian:[[0,3],[0,1,0,3]]}, kick:'afro', hook:['marimba','ooh','aah'], chords:'pad', drop:'pad', bass:'round', bassB:'logdrum', arp:'kalimba', lead2:'marimba', answer:'kalimba', me:'kalimba', percA:'shaker', percB:'conga', percC:'tom', hats:'afro', col:[255,160,70]},
  tribal:  {label:'tribal', bpm:[124,128], swing:.012, modes:{phrygian:[[0],[0,1]], minor:[[0],[0,6]]}, kick:'tribal', hook:['aah','ooh'], chords:'drone', drop:'drone', bass:'sub', bassB:'logdrum', arp:'chant', lead2:'marimba', answer:'kalimba', me:'marimba', percA:'tom', percB:'conga', percC:'shaker', hats:'tribal', col:[236,124,64]},
  edm:     {label:'EDM', bpm:[126,128], swing:0, modes:{major:[[5,3,0,4],[0,4,5,3],[3,4,5,5]], minor:[[0,5,2,6],[0,6,5,4]]}, kick:'edm', hook:['saw','ooh'], chords:'supersaw', drop:'supersaw', bass:'pluck', bassB:'offbeat', arp:'pluck', lead2:'saw', answer:'pluck', me:'pluck', percA:'clap', percB:'shaker', percC:'tamb', hats:'edm', col:[255,96,206]},
  melodic: {label:'melodic techno', bpm:[122,125], swing:0, modes:{minor:[[0,5,2,6],[0,3,5,4],[0,5,3,6]]}, kick:'techno', hook:['saw','ooh'], chords:'pad', drop:'supersaw', bass:'offbeat16', bassB:'rolling', arp:'pluck', lead2:'saw', answer:'pluck', me:'pluck', percA:'rim', percB:'shaker', percC:'tom', hats:'techno', col:[176,140,255]},
};
const ORDER = ['house', 'techno', 'afro', 'tribal', 'melodic', 'edm'];
const SCRIPT = ['HOOK','HATS','BASS','GROOVE','CHORDS','PERCB','ANSWER','ARP','BASSB','DRUMSB','VOX','LEAD2','CHORDSB','PERCC',
                'QUESTION','RECALL1','SILENCE','RECALL2','HOOK','DROP','DRUMSF','HARM','PERCV','ALL','FRAG','OUTRO'];
const WHO = {HOOK:'user',HATS:'assistant',BASS:'user',GROOVE:'assistant',CHORDS:'user',PERCB:'assistant',ANSWER:'user',ARP:'assistant',BASSB:'user',DRUMSB:'assistant',
  VOX:'user',LEAD2:'assistant',CHORDSB:'user',PERCC:'assistant',QUESTION:'user',RECALL1:'assistant',SILENCE:'user',RECALL2:'assistant',DROP:'assistant',DRUMSF:'user',
  HARM:'assistant',PERCV:'user',ALL:'assistant',FRAG:'user',OUTRO:'assistant'};
// what each turn is, for the mix: drums and bass sit out the breakdown; wrong recalls go quiet once you've corrected me
const KIND = {HOOK:'mel',HATS:'drums',BASS:'bass',GROOVE:'drums',CHORDS:'harm',PERCB:'drums',ANSWER:'mel',ARP:'mel',BASSB:'bass',DRUMSB:'drums',VOX:'mel',LEAD2:'mel',
  CHORDSB:'harm',PERCC:'drums',QUESTION:'break',RECALL1:'recall',SILENCE:'none',RECALL2:'recall',DROP:'drop',DRUMSF:'drums',HARM:'mel',PERCV:'drums',ALL:'harm',FRAG:'mel',OUTRO:'harm'};

function compose(genre, seed) {
  if (!GENRES[genre]) genre = 'house';
  const GN = GENRES[genre];
  const R = mulberry32(((seed * 2654435761) ^ (ORDER.indexOf(genre) * 40503 + 977)) >>> 0);
  const pick = a => a[Math.floor(R() * a.length)], chance = p => R() < p;
  const modeName = pick(Object.keys(GN.modes)), sc = MODES[modeName];
  const tonic = Math.floor(R() * 12);
  const bpm = Math.round(GN.bpm[0] + R() * (GN.bpm[1] - GN.bpm[0]));
  const beat = 60 / bpm, swing = GN.swing;
  const stepMidi = s => 12 * Math.floor(s / 7) + sc[((s % 7) + 7) % 7];
  const prog = pick(GN.modes[modeName]);
  const span = 16 / prog.length;
  const chords = prog.map((d, i) => {
    const st = [d, d + 2, d + 4, d + 6].concat(chance(.5) ? [d + 8] : []);
    const pcs = st.map(s => (tonic + stepMidi(s)) % 12);
    const v = [...new Set(pcs.map(pc => { let m = 48 + pc; while (m < 55) m += 12; while (m > 70) m -= 12; return m; }))].sort((a, b) => a - b);
    let root = 24 + pcs[0]; while (root < 33) root += 12; while (root > 44) root -= 12;
    return {b: i * span, d: span, v, root, pcs, triad: pcs.slice(0, 3)};
  });
  const chordAt = b => { b = ((b % 16) + 16) % 16; for (const c of chords) if (b >= c.b && b < c.b + c.d) return c; return chords[0]; };
  const isCT = (m, b) => chordAt(b).pcs.includes(((m % 12) + 12) % 12);
  const inScale = m => sc.includes(((m - tonic) % 12 + 12) % 12);
  const scaleIn = (lo, hi) => { const o = []; for (let m = lo; m <= hi; m++) if (inScale(m)) o.push(m); return o; };
  const up = (m, lo, hi) => { while (m < lo) m += 12; while (m > hi) m -= 12; return m; };
  const SCw = scaleIn(24, 100), stepFrom = (m, k) => { let i = SCw.indexOf(m); if (i < 0) i = SCw.findIndex(x => x >= m); return SCw[Math.max(0, Math.min(SCw.length - 1, i + k))]; };

  // ------------------------------------------------ the hook: a one-bar riff said four times, the fourth time different
  const hookInst = pick(GN.hook);
  const RANGE = {aah: [58, 74], ooh: [64, 79], organ: [60, 79], acid: [36, 55], stab: [55, 72], marimba: [62, 84], saw: [62, 81]}[hookInst] || [60, 79];
  const SCh = scaleIn(RANGE[0], RANGE[1]);
  const RH = [[0,3,6,10,12],[2,5,8,11,14],[0,3,7,10,13],[3,6,9,12],[0,6,8,14],[1,4,7,10,13],[0,2,6,8,11,14],[0,3,6,8,11],[2,6,10,14],[0,4,7,10,14],[0,3,6,9,12,14]];
  const pent = SCh.filter(m => { const d = ((m - tonic) % 12 + 12) % 12; return [0, 2, 3, 5, 7, 10].includes(d) || isCT(m, 0); });
  const pool = pent.length > 4 ? pent : SCh;
  const vox = hookInst === 'aah' || hookInst === 'ooh';
  function genHook() {
    const r1 = pick(RH), r4 = chance(.6) ? pick(RH) : r1, stacc = vox ? .92 : (hookInst === 'acid' ? (chance(.5) ? .5 : .95) : (chance(.5) ? .45 : .9));
    let cur = Math.floor(pool.length / 2); const shape = [];
    for (let k = 0; k < Math.max(r1.length, r4.length); k++) { const strong = (r1[k] || 0) % 4 === 0; const ws = [], cs = [];
      for (let j = cur - 3; j <= cur + 3; j++) { if (j < 0 || j >= pool.length) continue; let w = [.35, 1, .6, .3][Math.abs(j - cur)]; if (strong && isCT(pool[j], (r1[k] || 0) / 4)) w *= 2.2; ws.push(w); cs.push(j); }
      let s = 0; for (const w of ws) s += w; let x = R() * s, nj = cs[0]; for (let i = 0; i < ws.length; i++) { x -= ws[i]; if (x <= 0) { nj = cs[i]; break; } } cur = nj; shape.push(pool[cur]); }
    const notes = [];
    for (let bar = 0; bar < 4; bar++) { const rh = bar === 3 ? r4 : r1;
      rh.forEach((st, k) => { const nxt = k + 1 < rh.length ? rh[k + 1] : 16; const b = bar * 4 + st / 4; let m = shape[k % shape.length];
        if (bar === 3 && k >= rh.length - 2) m = stepFrom(m, k === rh.length - 1 ? -1 : 1);
        if (st % 4 === 0 && !isCT(m, b)) { const u = stepFrom(m, 1), d = stepFrom(m, -1); m = isCT(u, b) ? u : (isCT(d, b) ? d : m); }
        notes.push([b + (st % 2 ? swing : 0), Math.max(.2, (nxt - st) / 4 * stacc), m, st % 4 === 0 ? 1 : .85]); }); }
    return notes;
  }
  function score(n) {
    let s = 0, acc = 0, ct = 0; const ps = n.map(x => x[2]); const hi = Math.max(...ps), lo = Math.min(...ps), uniq = new Set(ps).size;
    for (let i = 0; i < n.length; i++) { const q = Math.round(n[i][0] * 4) % 4; if (q === 0) { acc++; if (isCT(n[i][2], n[i][0])) ct++; } if (i && Math.abs(n[i][2] - n[i - 1][2]) > 7) s -= .8; }
    s += 2 * ct / Math.max(1, acc); s += uniq >= 3 && uniq <= 6 ? 1 : -.6; s -= .15 * Math.max(0, hi - lo - 9); if (hi - lo < 3) s -= 1;
    const off = n.filter(x => Math.round(x[0] * 4) % 2 === 1).length / n.length; s += off > .2 && off < .65 ? .8 : 0;   // some syncopation, not all
    return s + R() * .3;
  }
  let HOOK = null, bs = -1e9; for (let k = 0; k < 300; k++) { const h = genHook(), s = score(h); if (s > bs) { bs = s; HOOK = h; } }

  // ------------------------------------------------ everything else grows from the hook and the chords
  const steps = fn => { const o = []; for (let abs = 0; abs < 64; abs++) { const r = fn(abs % 16, Math.floor(abs / 16)); if (r) o.push(r); } return o; };
  const sw = st => (st % 2 ? swing : 0);
  const HATP = {house: st => st % 4 === 2 ? ['ohat', .55] : (st % 2 ? ['hat', .25] : ['hat', .35]), techno: st => st % 4 === 2 ? ['hat', .6] : (st % 2 ? ['hat', .22] : null),
    afro: st => [0,3,6,8,11,14].includes(st) ? ['hat', .4] : (st % 4 === 2 ? ['ohat', .35] : null), tribal: st => st % 4 === 2 ? ['hat', .55] : (st % 2 ? ['hat', .25] : ['hat', .14]),
    edm: st => st % 4 === 2 ? ['ohat', .6] : (st % 2 ? ['hat', .18] : ['hat', .28])}[GN.hats];
  const HATS = steps((st, bar) => { const h = HATP(st); return h ? [bar * 4 + st / 4 + sw(st), h[0], h[1]] : null; });
  const percMap = {
    shaker: st => [st / 4 + sw(st), 'shaker', st % 4 === 2 ? .55 : .3],
    conga: st => [0, 3, 7, 10, 12, 14].includes(st) ? [st / 4 + sw(st), st === 7 || st === 14 ? 'congaLo' : 'congaHi', st % 4 === 0 ? .7 : .55] : null,
    tamb: st => st % 4 === 2 ? [st / 4, 'tamb', .5] : null,
    rim: st => [3, 6, 11, 14].includes(st) ? [st / 4, 'rim', .5] : null,
    ride: st => st % 4 === 2 ? [st / 4, 'ride', .5] : (st % 2 === 0 ? [st / 4, 'ride', .22] : null),
    tom: st => [0, 3, 6, 10, 13].includes(st) ? [st / 4 + sw(st), st < 8 ? 'tomLo' : 'tomHi', st % 4 === 0 ? .7 : .55] : null,
    clap: st => [7, 15].includes(st) ? [st / 4, 'clap', .3] : null,
  };
  const percLayer = name => steps((st, bar) => { const r = percMap[name](st); return r ? [bar * 4 + r[0], r[1], r[2]] : null; });
  const CLAPS = steps((st, bar) => st === 4 || st === 12 ? [bar * 4 + st / 4, 'clap', .6] : null);
  const SNARES = GN.hats === 'tribal' ? steps((st, bar) => st === 8 || (bar % 2 && st === 14) ? [bar * 4 + st / 4, 'tomHi', .6] : null).concat(CLAPS.filter(h => h[0] % 8 === 4)) : CLAPS;
  const root = b => chordAt(b).root, fifth = b => up(chordAt(b).root + (inScale(chordAt(b).root + 7) ? 7 : 5), 33, 50);
  const BASSP = {
    offbeat: steps((st, bar) => st % 4 === 2 ? [bar * 4 + st / 4, .24, root(bar * 4 + st / 4), .9] : null),
    octave: steps((st, bar) => st % 4 === 2 ? [bar * 4 + st / 4, .22, root(bar * 4 + st / 4) + (st === 14 ? 12 : 0), .9] : (st === 7 ? [bar * 4 + st / 4, .12, root(bar * 4) + 12, .6] : null)),
    rolling: steps((st, bar) => st % 4 !== 0 ? [bar * 4 + st / 4, .18, root(bar * 4 + st / 4), st % 4 === 2 ? .9 : .7] : null),
    rolling2: steps((st, bar) => st % 4 !== 0 ? [bar * 4 + st / 4, .18, st % 4 === 3 ? fifth(bar * 4) : root(bar * 4 + st / 4), .8] : null),
    round: steps((st, bar) => [0, 3, 6, 10].includes(st) ? [bar * 4 + st / 4 + sw(st), st === 6 ? .9 : .6, root(bar * 4 + st / 4) + (st === 10 ? 12 : 0), .85] : null),
    logdrum: steps((st, bar) => [3, 6, 11, 14].includes(st) || (bar === 3 && st === 15) ? [bar * 4 + st / 4 + sw(st), .5, root(bar * 4 + st / 4) + (st === 11 ? (inScale(root(bar * 4) + 7) ? 7 : 5) : 0), .9] : null),
    sub: chords.map(c => [c.b, c.d - .15, c.root, .9]),
    pluck: steps((st, bar) => st % 4 === 2 ? [bar * 4 + st / 4, .22, root(bar * 4 + st / 4) + 12, .9] : null),
    offbeat16: steps((st, bar) => st % 4 !== 0 ? [bar * 4 + st / 4, .16, root(bar * 4 + st / 4) + (st % 4 === 2 ? 12 : 0), .8] : null),
  };
  const BASST = {offbeat: 'pluckbass', octave: 'pluckbass', rolling: 'acidbass', rolling2: 'acidbass', round: 'sinebass', logdrum: 'logdrum', sub: 'sinebass', pluck: 'pluckbass', offbeat16: 'pluckbass'};
  const CHP = {organ: [[.5,.3],[1.5,.3],[2.75,.45]], stab: [[0,.18],[1.75,.18]], pad: [[0,4]], supersaw: [[0,4]], drone: [[0,4]], piano: [[0,.5],[.75,.5],[2,.5],[2.75,.9]]};
  const chordNotes = (inst, pat) => { const o = []; for (let bar = 0; bar < 4; bar++) for (const [bt, du] of pat) { const c = chordAt(bar * 4 + bt); const vv = inst === 'drone' ? [c.root + 24, up(c.root + 31, 50, 70)] : c.v; for (const m of vv) o.push([bar * 4 + bt, Math.min(du, 4 - bt), m, .8]); } return o; };
  const CHORDS = chordNotes(GN.chords, CHP[GN.chords]);
  const keysInst = GN.chords === 'organ' ? 'organ' : 'piano';
  const CHORDSB = chordNotes(keysInst, GN.chords === 'organ' ? [[0,.3],[.75,.3],[2.5,.5]] : CHP.piano);
  // my answer: the hook's echo, in the gaps, a step or a third away
  const ANSWER = HOOK.filter((n, i) => i % 2 === 0).map(n => [n[0] + .5, Math.min(.5, n[1]), up(stepFrom(n[2], chance(.5) ? 2 : -2) + 12, 64, 86), n[3] * .75]).filter(n => n[0] < 16);
  // arpeggio (index 5 is the acid accent)
  const ARPN = steps((st, bar) => { const c = chordAt(bar * 4 + st / 4); const pat = [0, 2, 1, 3, 2, 4, 3, 1];
    if (GN.arp === 'acid') { if (![0, 2, 3, 6, 8, 10, 11, 14].includes(st)) return null; return [bar * 4 + st / 4, .2, c.root + 12 + [0, 12, 0, 7, 12, 0, 10, 12][st % 8] - (inScale(c.root + 19) || st % 8 !== 3 ? 0 : 2), .85, 0, (st % 8 === 3 || st % 8 === 6) ? 1 : 0]; }
    if (GN.arp === 'chant' && st % 2) return null;
    return [bar * 4 + st / 4 + sw(st), .22, up(c.v[pat[st % 8] % c.v.length] + 12, 62, 86), st % 4 === 0 ? 1 : .7, 0, 0]; });
  const VOX = steps((st, bar) => [2, 7, 10].includes(st) || (bar % 2 === 1 && st === 14) ? [bar * 4 + st / 4, st === 10 ? .5 : .25, up(chordAt(bar * 4).v[st % chordAt(bar * 4).v.length], 62, 74), .8] : null);
  const LEAD2 = steps((st, bar) => [0, 3, 6].includes(st) && bar % 2 === 0 ? [bar * 4 + st / 4, .3, up(chordAt(bar * 4).v[(st / 3) % chordAt(bar * 4).v.length] + 12, 62, 84), .85] : null);
  // breakdown: you ask, rising, unresolved
  let q = up(chordAt(0).v[1], 64, 76); const QUEST = []; for (let i = 0; i < 4; i++) { QUEST.push([i * 2, 1.8, q, .75]); q = stepFrom(q, 1); } QUEST.push([8, 7.5, stepFrom(q, 1), .85]);
  const mutate = (m, b) => { const alts = []; for (let k = -3; k <= 3; k++) if (k) { const x = stepFrom(m, k); if (x !== m) alts.push(x); } const g = alts.filter(x => isCT(x, b)); return pick(g.length ? g : alts); };
  const REC1 = HOOK.map(n => { const o = n.slice(0, 4).concat([0]); if (n[0] >= 4 && chance(.75)) { o[2] = mutate(n[2], n[0]); o[4] = o[2] !== n[2] ? 1 : 0; } return o; });
  const REC2 = HOOK.map(n => { const o = n.slice(0, 4).concat([0]); if (n[0] >= 12) { o[2] = mutate(n[2], n[0]); o[4] = o[2] !== n[2] ? 1 : 0; } return o; });
  const HARM = HOOK.map(n => { let h = stepFrom(n[2], -2); if (!isCT(h, n[0])) { const s6 = stepFrom(n[2], -5); if (isCT(s6, n[0])) h = s6; } return [n[0], n[1], h, n[3] * .8]; });
  const FRAG = HOOK.filter(n => n[0] < 8).map(n => n.slice());
  let kickPat = []; for (let b = 0; b < 16; b++) kickPat.push(b);
  if (GN.kick === 'afro') kickPat = kickPat.concat([2.75, 10.75, 14.5]); if (GN.kick === 'tribal') kickPat = kickPat.concat([3.5, 7.5, 11.5, 15.25, 15.5]);
  kickPat.sort((a, b) => a - b);

  // ------------------------------------------------ how each turn sounds
  const hookLayer = (notes, extra = {}) => vox ? {t: 'chops', src: hookInst, notes, ...extra} : {t: 'synth', inst: hookInst, notes, ...extra};
  const drums = (hits, g = 1) => ({t: 'hits', hits, g});
  const bassL = (pat, g = 1) => ({t: 'bass', timbre: BASST[pat], notes: BASSP[pat], sc: .6, g});
  const padNotes = chordNotes('pad', CHP.pad);
  const SPEC = {
    SYS:        {layers: [{t: 'kick', type: GN.kick, beats: kickPat}], target: -20, wet: .02},
    SYS_BREAK:  {layers: [{t: 'pad', cut: 700, att: 3}], target: -32, wet: .7},
    SYS_BUILD1: {layers: [{t: 'riser', from: 0, to: 16, total: 32}, {t: 'roll', from: 0, to: 16, total: 32}, {t: 'pad', cut: 900, att: .2, g: .5}], target: -30, wet: .35},
    SYS_BUILD2: {layers: [{t: 'riser', from: 16, to: 32, total: 32}, {t: 'roll', from: 16, to: 32, total: 32}, {t: 'pad', cut: 1500, att: .05, g: .5}], target: -24, wet: .3},
    FILL:       {layers: [{t: 'riser', from: 0, to: 20, total: 20}, {t: 'roll', from: 0, to: 20, total: 20}], target: -24, wet: .3, lenC: 1.25, tail: .05},
    IMPACT:     {layers: [{t: 'impact'}], target: -23, wet: .6, lenC: .4, tail: 2.5},
    SYS_END:    {layers: [{t: 'kick', type: GN.kick, beats: kickPat.filter(b => b < 8)}, {t: 'impact', g: .5}], target: -22, wet: .35},
    HOOK:     {layers: [hookLayer(HOOK)], target: -23, wet: .28},
    HATS:     {layers: [drums(HATS)], target: -29, wet: .08},
    BASS:     {layers: [bassL(GN.bass)], target: -23, wet: 0},
    GROOVE:   {layers: [drums(SNARES), drums(percLayer(GN.percA), .7)], target: -25, wet: .12},
    CHORDS:   {layers: [{t: 'chords', inst: GN.chords, notes: CHORDS, sc: .6}], target: -27, wet: .3},
    PERCB:    {layers: [drums(percLayer(GN.percB))], target: -29, wet: .12},
    ANSWER:   {layers: [{t: 'synth', inst: GN.answer, notes: ANSWER}], target: -27, wet: .4},
    ARP:      {layers: [GN.arp === 'chant' ? {t: 'chops', src: 'ooh', notes: ARPN} : {t: 'synth', inst: GN.arp, notes: ARPN, sc: .3}], target: -27, wet: .32},
    BASSB:    {layers: [bassL(GN.bassB)], target: -23, wet: 0},
    DRUMSB:   {layers: [drums(percLayer(GN.percB === 'ride' ? 'shaker' : 'ride'), .8), drums(HATS, .5)], target: -29, wet: .12},
    VOX:      {layers: [{t: 'chops', src: 'aah', notes: VOX}], target: -27, wet: .45},
    LEAD2:    {layers: [{t: 'synth', inst: GN.lead2, notes: LEAD2, sc: .3}], target: -28, wet: .35},
    CHORDSB:  {layers: [{t: 'chords', inst: keysInst, notes: CHORDSB, sc: .45}], target: -28, wet: .3},
    PERCC:    {layers: [drums(percLayer(GN.percC))], target: -29, wet: .12},
    QUESTION: {layers: [{t: 'pad', cut: 1300, att: 2.5, g: .7}, {t: 'synth', inst: 'piano', notes: QUEST}], target: -26, wet: .6},
    RECALL1:  {layers: [{t: 'synth', inst: GN.me, notes: REC1, filt: 2200}], target: -24, wet: .55},
    RECALL2:  {layers: [{t: 'synth', inst: GN.me, notes: REC2, filt: 4000}], target: -23, wet: .5},
    DROP:     {layers: [{t: 'chords', inst: GN.drop, notes: GN.drop === 'stab' ? chordNotes('stab', CHP.stab) : (GN.drop === 'piano' ? chordNotes('piano', CHP.piano) : chordNotes(GN.drop, CHP.pad)), sc: .7},
                        bassL(GN.bass, .9), drums(SNARES, .8), drums(HATS, .8), drums(percLayer(GN.percA), .5)], target: -21, wet: .2},
    DRUMSF:   {layers: [drums(HATS), drums(SNARES, .8), drums(percLayer(GN.percA), .6), drums(percLayer(GN.percB), .6), drums(percLayer(GN.percC), .5)], target: -26, wet: .1},
    HARM:     {layers: [{t: 'synth', inst: GN.me, notes: HARM}, GN.arp === 'chant' ? {t: 'chops', src: 'ooh', notes: ARPN, g: .6} : {t: 'synth', inst: GN.arp, notes: ARPN, g: .6, sc: .3}], target: -26, wet: .32},
    PERCV:    {layers: [drums(percLayer(GN.percC === 'tom' ? 'conga' : 'tom')), {t: 'chops', src: 'aah', notes: VOX, g: .8}], target: -27, wet: .3},
    ALL:      {layers: [{t: 'chords', inst: GN.chords, notes: CHORDS, sc: .6}, drums(HATS, .7), drums(percLayer(GN.percB), .6)], target: -25, wet: .22},
    FRAG:     {layers: [hookLayer(FRAG)], target: -25, wet: .5},
    OUTRO:    {layers: [{t: 'pad', cut: 1100, att: 1}, drums(HATS, .5)], target: -28, wet: .45},
  };
  const rows = (hits, base) => hits.map(h => [h[0], .12, base + ({hat: 10, ohat: 12, shaker: 9, tamb: 8, ride: 11, rim: 6, clap: 4, congaHi: 3, congaLo: 1, tomHi: 2, tomLo: 0}[h[1]] || 5), h[2]]);
  const NOTES = {HOOK, HATS: rows(HATS, 60), BASS: BASSP[GN.bass], GROOVE: rows(SNARES.concat(percLayer(GN.percA)), 60), CHORDS, PERCB: rows(percLayer(GN.percB), 60), ANSWER, ARP: ARPN,
    BASSB: BASSP[GN.bassB], DRUMSB: rows(percLayer(GN.percB === 'ride' ? 'shaker' : 'ride').concat(HATS), 60), VOX, LEAD2, CHORDSB, PERCC: rows(percLayer(GN.percC), 60),
    QUESTION: QUEST, RECALL1: REC1, SILENCE: [], RECALL2: REC2, DROP: GN.drop === 'stab' ? chordNotes('stab', CHP.stab) : padNotes, DRUMSF: rows(percLayer(GN.percA).concat(percLayer(GN.percB), percLayer(GN.percC)), 60),
    HARM, PERCV: VOX, ALL: CHORDS, FRAG, OUTRO: padNotes};
  const LABEL = {HOOK: 'hook', HATS: 'hats', BASS: 'bassline', GROOVE: GN.hats === 'tribal' ? 'toms + clap' : (GN.percA === 'clap' ? 'claps' : 'clap + ' + GN.percA), CHORDS: GN.chords === 'organ' ? 'organ' : (GN.chords === 'stab' ? 'chord stabs' : 'chords'),
    PERCB: GN.percB === 'ride' ? 'ride' : GN.percB + 's', ANSWER: 'answer', ARP: GN.arp === 'acid' ? 'acid line' : (GN.arp === 'chant' ? 'chant' : 'arp'), BASSB: BASST[GN.bassB] === 'logdrum' ? 'log drum' : 'bassline 2',
    DRUMSB: 'top loop', VOX: 'vocal chops', LEAD2: {stab: 'stabs', saw: 'lead', marimba: 'marimba'}[GN.lead2], CHORDSB: keysInst === 'organ' ? 'organ 2' : 'keys', PERCC: GN.percC === 'tom' ? 'toms' : (GN.percC === 'tamb' ? 'tambourine' : GN.percC),
    QUESTION: 'remember how it started?', RECALL1: 'remembering', SILENCE: '', RECALL2: 'remembering', DROP: 'the drop', DRUMSF: 'all the percussion', HARM: 'harmony', PERCV: 'chant', ALL: 'everything', FRAG: 'half the hook', OUTRO: 'outro'};
  return {genre, gname: GN.label, seed, mode: modeName, tonic, bpm, beat, cycle: 16 * beat, window: 8, weights: [1, .95, .9, .84, .76, .66, .54, .42],
    script: SCRIPT, chords, notes: NOTES, spec: SPEC, role: WHO, kind: KIND, labels: LABEL, hookInst, col: GN.col,
    label: GN.label + ' · ' + NOTE[tonic] + ' ' + modeName + ' · ' + bpm + ' bpm'};
}
G.DComposer = {compose, GENRES, ORDER};
})(self);
