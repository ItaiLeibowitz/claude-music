import numpy as np, soundfile as sf
m = np.load('out/master.npy', mmap_mode='r'); g = 10 ** (-0.1 / 20)
# trim trailing silence after the last bell (keep 3 s after it falls below -70 dBFS)
a = np.abs(np.asarray(m[-20 * 44100:])).max(1); idx = np.where(a > 10 ** (-70 / 20))[0]
end = len(m) - 20 * 44100 + (idx[-1] if len(idx) else 0) + 3 * 44100; end = min(end, len(m))
with sf.SoundFile('out/long_context_master.wav', 'w', 44100, 2, 'PCM_24') as f:
    for i in range(0, end, 44100 * 30):
        x = np.asarray(m[i:min(end, i + 44100 * 30)]) * g
        n = min(len(x), end - i); fo = np.ones(n)
        if end - i < 44100 * 30: fo[-44100 * 2:] = np.linspace(1, 0, 44100 * 2)
        f.write(x[:n] * fo[:, None])
print('seconds', end / 44100)
