import numpy as np, pyloudnorm as pyln, glob, os, sys
sr = 48000; M = pyln.Meter(sr, block_size=.4); cyc = float(sys.argv[1]) if len(sys.argv) > 1 else 7.7
rows = []
for f in sorted(glob.glob('/tmp/stems/*.f32')):
    x = np.fromfile(f, np.float32).reshape(-1, 2).astype(np.float64); seg = x[:int(cyc * sr)]
    try: l = M.integrated_loudness(np.tile(seg, (2, 1)))
    except Exception: l = -99
    rows.append((os.path.basename(f)[:-4], l, np.abs(x).max()))
for n, l, p in sorted(rows, key=lambda r: -r[1]): print('%-11s %6.1f LUFS  peak %.2f' % (n, l, p))
