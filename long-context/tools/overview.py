import json, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
info = json.load(open('out/set_events.json')); ms = np.load('out/master_ms.npy'); F = np.load('out/features.npz')
st = np.array([-0.691 + 10 * np.log10(ms[i:i + 30].mean() + 1e-12) for i in range(0, len(ms) - 30, 10)])  # 3 s windows every 1 s
fig, ax = plt.subplots(2, 1, figsize=(22, 9), sharex=True)
ax[0].plot(np.arange(len(st)) / 60, st, lw=0.6); ax[0].set_ylim(-30, -5); ax[0].set_ylabel('short-term LUFS (3 s)')
for t in info['tracks']:
    for a in ax: a.axvline(t['start'] / 60, color='r', lw=0.5)
    ax[0].text(t['start'] / 60 + 0.1, -6.5, f"{t['id']}", fontsize=9)
fps = int(F['fps'])
for g in ('kick', 'low', 'drums', 'music', 'fx'):
    v = F[g]; k = fps * 2; v = np.convolve(v ** 2, np.ones(k) / k, 'same') ** 0.5
    ax[1].plot(np.arange(len(v)) / fps / 60, 20 * np.log10(v + 1e-6), lw=0.6, label=g)
ax[1].set_ylim(-45, -5); ax[1].legend(); ax[1].set_xlabel('minutes')
plt.tight_layout(); plt.savefig('out/overview.png', dpi=70)
print('min ST in body', st[60:-60].min(), 'at', np.argmin(st[60:-60]) / 60 + 1)
