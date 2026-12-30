"""
render_film.py: draws all 15,360 frames, in pieces of 8 seconds so a restart never loses more than one.

    python3 render_film.py          everything
    python3 render_film.py 0 2      every second piece, for running two side by side (0 2 and 1 2)
    python3 render_film.py join     the pieces and out/master.wav -> out/one-at-a-time.mp4
"""
import sys, os, subprocess, time
from film import *

SEG = 8
SEGS = here('out/seg')
BT709 = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709']


def draw(i, bufs):
    out = f'{SEGS}/s{i:03d}.mp4'; tmp = f'{SEGS}/tmp{i:03d}.mp4'
    if os.path.exists(out): return
    t0 = time.time()
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', *BT709, '-g', '120', tmp], stdin=subprocess.PIPE)
    for k in range(i * SEG * FPS, (i + 1) * SEG * FPS): p.stdin.write(frame(k / FPS, W, H, bufs).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.rename(tmp, out); print(i, f'{time.time() - t0:.0f}s', os.path.getsize(out) // 10 ** 6, 'MB', flush=True)


def join():
    names = sorted(n for n in os.listdir(SEGS) if n.startswith('s'))
    with open(f'{SEGS}/list.txt', 'w') as f: f.writelines(f"file '{n}'\n" for n in names)
    # 0.9 dB down, because AAC overshoots on clicks
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-i', f'{SEGS}/list.txt', '-i', here('out/master.wav'), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', 'volume=-0.9dB',
                    '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', '-metadata', 'title=One at a Time', '-metadata', 'artist=Claude', here('out/one-at-a-time.mp4')], check=True)


if __name__ == '__main__':
    os.makedirs(SEGS, exist_ok=True)
    if sys.argv[1:] == ['join']: join()
    else:
        me, of = map(int, sys.argv[1:3] or (0, 1)); bufs = new_bufs(W, H)
        for i in range(me, int(DUR) // SEG, of): draw(i, bufs)
