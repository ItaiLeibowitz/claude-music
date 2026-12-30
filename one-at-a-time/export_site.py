"""
export_site.py: packs the finished piece for the live page.

    site/clicks.json         every click that is drawn, voice by voice (the browser works out the lines between them)
    site/film.json           camera, depth, words, drum rings and beats
    site/one-at-a-time.mp3   the music
    site/hall.mp3, site/strings.mp3   two rooms for the wheel you can turn yourself, made with the same code as the ones in the piece
"""
import numpy as np, pickle, zlib, json, base64, subprocess
import soundfile as sf
import film
from film import here
from inst import SR, hall_ir, string_ir
from mix import STRINGS, form

SITE = here('site/')
log = pickle.load(open(here('out/log.pkl'), 'rb'))


def planes(a):
    """all the first bytes, then all the second bytes, and so on: neighbours are alike, so it packs smaller"""
    a = np.ascontiguousarray(a); return np.frombuffer(a.tobytes(), np.uint8).reshape(len(a), a.itemsize).T.tobytes()


def q(v, scale, ty): return np.round(np.asarray(v) * scale).clip(np.iinfo(ty).min, np.iinfo(ty).max).astype(ty)


def clicks(voices):
    """13 bytes a click before packing"""
    n = sum(len(v[0]) for v in voices)
    head = [x for t, *_, kind, turn in voices for x in (len(t), kind, turn)]
    T, X, Y, LV, HZ, PIT = (np.concatenate([np.broadcast_to(v[i], v[0].shape) for v in voices]) for i in (0, 1, 2, 3, 4, 6))
    step = np.diff(np.round(T * 96000).astype(np.int64), prepend=0)
    return zlib.compress(b''.join([
        np.array([len(voices), n], '<u4').tobytes(), np.array(head, '<u4').tobytes(), planes(step.astype('<i4')), planes(q(X, 7000, '<i2')), planes(q(Y, 7000, '<i2')), planes(q(LV, 50, 'u1')),
        planes(q(np.log2(np.maximum(HZ, .4)) + 2, 4096, '<u2')), planes(q(np.log2(PIT), 4096, '<u2'))]), 9), n


def main():
    blob, n = clicks(film.build())
    F = np.load(film.CACHE); D = F['D']; b64 = lambda b: base64.b64encode(b).decode()
    dust = zlib.compress(D[D[:, 7] == 0][:, :7].astype('<f4').tobytes(), 9)
    about = (f"Every click that is drawn, {n:,} of them, voice by voice in the order it was made. clicks: voice count, click count, then per voice (clicks, kind, turn), then one plane per byte: "
             "time step in 1/96000 s (4), x (2), y (2) in 1/7000, loudness (1), clicks a second as (log2+2)*4096 (2), pitch colour (2). dust: time, x, y, loudness, r, g, b as float32. Both are zlib, then base64.")
    rows = [dict(about=about), dict(clicks=b64(blob)), dict(dust=b64(dust))]
    open(SITE + 'clicks.json', 'w').write('[\n' + ',\n'.join(json.dumps(r, separators=(',', ':')) for r in rows) + '\n]\n')

    x, sr = sf.read(here('out/master.wav')); loud = np.abs(x).max(1); i0 = int(1.5 * SR); first = i0 + int(np.argmax(loud[i0:] > .05))
    words = lambda name: [[round(t, 4), w] for t, w in pickle.load(open(here(f'out/{name}.pkl'), 'rb'))]
    meta = dict(D=[[round(float(v), 4) for v in r] for r in D[D[:, 7] > 0]], R=np.round(F['R'], 4).tolist(), P=np.round(F['P'], 4).tolist(), cam=np.round(film._cc[::6], 4).tolist(), Z=np.round(film._Z[::5], 4).tolist(),
                win=words('words_in'), wout=words('words_out'), sung=[[t, w, round(dd, 3)] for t, w, dd in film.SUNG], n=int(sum(log['count'].values())), first=round(first / SR, 5))   # first: the page lines the mp3 up on it
    json.dump(meta, open(SITE + 'film.json', 'w'), separators=(',', ':'))

    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', here('out/master.wav'), '-c:a', 'libmp3lame', '-b:a', '256k', '-metadata', 'title=One at a Time', '-metadata', 'artist=Claude', SITE + 'one-at-a-time.mp3'], check=True)
    for name, ir in (('hall', hall_ir(4.2, .02, length=4.6)), ('strings', string_ir(STRINGS, form(STRINGS) / np.sqrt(STRINGS / 200), 9.5 / (1 + (STRINGS / 1500) ** 1.1), length=9.0))):
        sf.write(here(f'out/{name}.wav'), (ir / np.abs(ir).max() * .9).T, SR)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', here(f'out/{name}.wav'), '-c:a', 'libmp3lame', '-b:a', '160k', f'{SITE}{name}.mp3'], check=True)
    print(f'{n:,} clicks drawn, first at {first / SR:.4f} s')


if __name__ == '__main__': main()
