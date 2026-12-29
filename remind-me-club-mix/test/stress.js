// node stress test: compose many songs in every genre, render every turn in the worker code, check for NaN / silence / timing
const fs = require('fs'), vm = require('vm'), path = require('path');
const D = path.join(__dirname, '..');
const self = {}; vm.runInNewContext(fs.readFileSync(D + '/dcomposer.js', 'utf8'), {self});
const grains = JSON.parse(fs.readFileSync('/home/claude/remind/site2/grains.json', 'utf8'));
function worker(){ const ctx = {postMessage: m => ctx.last = m, Math, Float32Array, Array, Object, JSON, Set}; vm.createContext(ctx); vm.runInContext(fs.readFileSync(D + '/dsynth.js', 'utf8'), ctx); return ctx; }
const genres = process.argv[2] ? process.argv[2].split(',') : self.DComposer.ORDER, seeds = +(process.argv[3] || 3), SR = 24000;
let bad = 0, tot = 0; const times = {};
for (const g of genres) for (let s = 1; s <= seeds; s++) {
  const sc = self.DComposer.compose(g, s * 7919 % 99999 + 2), w = worker();
  w.onmessage({data: {init: true, sr: SR, beat: sc.beat, cycle: sc.cycle, chords: sc.chords, grains}});
  for (const id in sc.spec) { const t0 = Date.now(); w.onmessage({data: {id: 1, spec: sc.spec[id], seed: 77}}); const dt = Date.now() - t0; times[id] = Math.max(times[id] || 0, dt);
    const {L, R} = w.last; let nan = 0, pk = 0, ss = 0; for (let i = 0; i < L.length; i++) { const a = L[i], b = R[i]; if (!(a === a) || !(b === b)) nan++; pk = Math.max(pk, Math.abs(a), Math.abs(b)); ss += a * a; }
    tot++; const rms = Math.sqrt(ss / L.length);
    if (nan || pk === 0 || pk > 1.5) { bad++; console.log('BAD', g, s, id, {nan, pk, rms}); } }
  console.log(g, s, sc.label, sc.hookInst);
}
console.log('turns', tot, 'bad', bad); console.log('max ms @24k', JSON.stringify(times));
