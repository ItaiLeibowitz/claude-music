"""OVERFLOW: package the master for the web page.

Reads out/master.npy and out/events.json (written by render.py and mix.py), adds chord pitch classes,
30 fps band energies and waveform peaks for the visuals, and writes site/events.json and site/overflow.mp3.
"""
import numpy as np, json, base64, os, sys, subprocess
from scipy.signal import stft
from score import *

D = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(D, 'out')
SITE = os.path.join(D, 'site')

ev = json.load(open(os.path.join(OUT, 'events.json')))
for c, (b, l, n) in zip(ev['chords'], PROG):
    c['pcs'] = sorted(set(m % 12 for m in CHORDS[n][1]))

x = np.load(os.path.join(OUT, 'master.npy')).astype(np.float64)
mono = x.mean(0)
hop = SR // 30
f, t, Z = stft(mono, fs=SR, nperseg=4096, noverlap=4096 - hop, boundary=None, padded=False)
P = np.abs(Z) ** 2


def band(lo, hi):
    e = np.sqrt(P[(f >= lo) & (f < hi)].sum(0))
    e = 20 * np.log10(e + 1e-9)
    return np.clip((e - (e.max() - 42)) / 42, 0, 1)


B = [band(20, 150), band(150, 2000), band(2000, 16000)]
off = int((4096 / 2) / hop)
frames = [np.concatenate([np.zeros(off), b])[: int(DUR * 30)] for b in B]
enc = [base64.b64encode((fr * 255).astype(np.uint8).tobytes()).decode() for fr in frames]
ev['energy'] = {'fps': 30, 'low': enc[0], 'mid': enc[1], 'high': enc[2]}

NP = 1400
seg = len(mono) // NP
pk = np.array([np.abs(mono[i * seg:(i + 1) * seg]).max() for i in range(NP)])
ev['peaks'] = base64.b64encode((pk / pk.max() * 255).astype(np.uint8).tobytes()).decode()

cnt = {}
for fn in os.listdir(os.path.join(OUT, 'stems')):
    if fn.startswith('count_') and fn.endswith('.json'):
        cnt.update(json.load(open(os.path.join(OUT, 'stems', fn))))
ev['counts'] = cnt
ev['total_events'] = sum(cnt.values())
os.makedirs(SITE, exist_ok=True)
json.dump(ev, open(os.path.join(SITE, 'events.json'), 'w'), separators=(',', ':'))
print('events.json written,', ev['total_events'], 'notes and hits')

# MP3s: 0.8 dB of extra headroom so the encoder's overshoot stays under -1 dBTP
wav = os.path.join(OUT, 'overflow_master.wav')
meta = ['-metadata', 'title=Overflow', '-metadata', 'artist=I+AI', '-metadata', 'date=2026']
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-af', 'volume=-0.8dB', '-c:a', 'libmp3lame', '-b:a', '256k',
                *meta, os.path.join(SITE, 'overflow.mp3')], check=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-af', 'volume=-0.8dB', '-c:a', 'libmp3lame', '-b:a', '320k',
                *meta, os.path.join(OUT, 'I+AI - Overflow.mp3')], check=True)
print('site/overflow.mp3 and out/I+AI - Overflow.mp3 written')
