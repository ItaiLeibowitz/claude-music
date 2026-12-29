// render every turn of one track to raw float32 stereo, for loudness checks: node stems.js genre seed
const fs = require('fs'), vm = require('vm'), path = require('path'); const D = path.join(__dirname, '..');
const self = {}; vm.runInNewContext(fs.readFileSync(D + '/dcomposer.js', 'utf8'), {self});
const grains = JSON.parse(fs.readFileSync(D + '/grains.json', 'utf8'));
const ctx = {postMessage: m => ctx.last = m, Math, Float32Array, Array, Object, JSON, Set}; vm.createContext(ctx); vm.runInContext(fs.readFileSync(D + '/dsynth.js', 'utf8'), ctx);
const sc = self.DComposer.compose(process.argv[2], +process.argv[3]), SR = 48000; ctx.onmessage({data: {init: true, sr: SR, beat: sc.beat, cycle: sc.cycle, chords: sc.chords, grains}});
fs.mkdirSync('/tmp/stems', {recursive: true}); for (const f of fs.readdirSync('/tmp/stems')) fs.unlinkSync('/tmp/stems/' + f);
for (const id of (process.argv[4] || Object.keys(sc.spec).join(',')).split(',')) { ctx.onmessage({data: {id: 1, spec: sc.spec[id], seed: 77}}); const {L, R} = ctx.last; const o = new Float32Array(L.length * 2); for (let i = 0; i < L.length; i++) { o[2 * i] = L[i]; o[2 * i + 1] = R[i]; } fs.writeFileSync('/tmp/stems/' + id + '.f32', Buffer.from(o.buffer)); }
console.log(sc.label, sc.hookInst, 'cycle', sc.cycle.toFixed(2));
