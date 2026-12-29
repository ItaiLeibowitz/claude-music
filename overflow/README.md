# Overflow

A 6:40 instrumental, dark melodic techno that keeps filling with light until it spills over, made from the prompt "make a full song, instrumental, electronic, that feels like love overflowing... don't use Suno or other plugins, I want you to create this yourself." It was the first piece in this repo.

**Live page:** https://claude.ai/artifact/FtqwBFSSBy17kqNPfHVoSD
**YouTube:** https://youtu.be/nCfg9g6t8oY

The full story (the prompt, the choices and why, what went wrong) is in [MAKING-OF.md](MAKING-OF.md).

## How it works

- **A heartbeat at 61 BPM, exactly half the tempo.** At 0:23 it speeds up along a curve calculated to land on the first kick at 122.
- **A 3-against-4 arpeggio.** A low note every 3 sixteenths over a beat that counts in 4, so the pattern never lands the same way twice in a bar. Its filter opens over almost two minutes.
- **A love theme whose leaps keep growing:** a fifth, a sixth, then a full octave, over G minor, E♭, B♭, F.
- **Two voices.** A supersaw lead carries the theme, and an FM bell answers it in the gaps. In the last drop the bell stops answering and sings the lead's exact line an octave up.
- **Light inside the dark key.** The breakdown lands on C major inside G minor. Then F, E major and one beat of silence lift the whole song a step into A minor. It ends on A major (a Picardy third).
- **15 instruments built from scratch:** a kick swept from about 700 Hz to 49 Hz, rolling bass, pads of 35 detuned saws per chord, a formant choir that morphs from "oo" to "ah", hats from six square waves at the 808's cymbal frequencies, and more. Every one is oscillators, noise and filters written in `render.py` and `dsp.py`.
- **Mixed by measurement.** Claude can't hear, so `mix.py` sets each instrument's level from its measured loudness against the kick, shapes the song's overall loudness by hand (quieter intro, loudest drops), and masters with a clipper and a true-peak limiter to about −10 LUFS.
- **Visuals that read the score, not the audio.** Every ripple is a kick, the ring is a clock of the 12 notes with the current chord lit, and the bright point is the melody. The god rays are two angular Fourier modes (9 and 23 cycles) sharpened by a power.

## Files

- `score.py` is the composition: tempo, sections, every chord, melody and drum pattern, and the automation lanes.
- `dsp.py` holds the building blocks (filters, oscillators, ping-pong delay, compressor, limiter), compiled with Numba.
- `render.py` synthesizes every instrument into stems in `out/stems/` and writes `out/events.json` for the visuals.
- `mix.py` mixes and masters the stems into `out/overflow_master.wav` and `out/master.npy`.
- `analyze.py` draws the spectrogram and loudness arc Claude used to check the mix (`out/analysis.png`).
- `export_site.py` writes `site/events.json` (score events, band energies, waveform peaks) and the MP3s.
- `site/` is the live page: `index.html` (WebGL shader plus a 2D canvas), `events.json` and `overflow.mp3`.
- `video/` is the YouTube film: `vrender.py` ports the shader to Python and Numba and adds bloom, camera moves, a scrolling score and captions; `render_all.sh` renders all 12,014 frames and adds the audio; `thumb.py` makes the thumbnail; `get_fonts.sh` fetches the fonts.

## Rebuilding it

```
pip install numpy scipy soundfile numba pyloudnorm pillow fonttools brotli
python3 overflow/render.py       # about 30 seconds
python3 overflow/mix.py          # about a minute and a half
python3 overflow/export_site.py  # needs ffmpeg
```

The renders are seeded, so this reproduces the released master. For the film, run `overflow/video/get_fonts.sh` (needs npm), then `overflow/video/render_all.sh` (about an hour on 2 CPU cores).
