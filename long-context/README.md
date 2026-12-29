# Long Context

A 90-minute DJ set of 19 tracks that climbs from melodic techno at 125 BPM through acid techno and psytrance to 150 BPM, with a 90-minute film of 14 3D worlds written as shaders. It was made from the prompt "create a 90-minute DJ set... research what some of the best DJs active nowadays do in terms of techno, melodic techno, and psytrance... Don't use Suno or AI music models... I want a visualization alongside that for those 90 minutes, and not something simple."

**Tracklist:** [TRACKLIST.md](TRACKLIST.md) (timestamps, keys, tempos and the idea behind each track)

The full story (the prompt, the choices and why, what Claude could and couldn't check) is in [MAKING-OF.md](MAKING-OF.md).

![Nine of the film's 14 worlds: the black sea, the acid rain city, the fractal fold, the fungi forest, the stepwell, the memory avenue, the planet at sunrise, All at Once and the sea at dawn](film/stills.jpg)

## How it works

- **A set that remembers.** A DJ plays other people's records. Claude wrote every record here, so the set can do something a DJ set can't: remember. The whole night is one long context window. One melody, "the call" (three repeated notes in a 3-3-2 rhythm, then a held leap up a fourth), hides in all 19 tracks: in the arpeggio's accents, the acid line's accents, the psy riff, the crowd chant and the bells.
- **The reveal.** At 64:56 the beat stops and the call turns out to be the opening of a song: the anthem, which drops at 67:48. At 81:56 every theme of the night plays at once, and after a silence the anthem comes back in A major. Then the context closes. The anthem forgets itself note by note until only its calls are left, the themes leave in reverse order, and the last sound is the first sound of the night, a bell.
- **One tempo map for the whole night.** `setlist.py` puts all 19 tracks on one global grid that climbs from 125 to 150 BPM, so every track is beat-locked to the next. The keys travel from A minor through E minor, B minor, F♯ minor, C♯ Phrygian dominant and G minor, back to A minor, and end in A major.
- **Inspired by DJs, not copied from them.** Charlotte de Witte's raw acid became Acid Rain and the 303 line in the finale. Yousuke Yukimatsu's abrupt left turns became the breakbeat and gabber cuts and the chant. Nicole Moudaber's percussion-led journeys became Hands, Ritual and Tihai: claps in 12 against 16, toms in 3 against 4, synthesized tabla. Psy-techno on big stages became Fold, where techno turns into psytrance under your feet.
- **Every sound from scratch.** `kit.py` builds every instrument from oscillators, noise, filters and physical models: kicks, rolling and psytrance basses, a 303-style acid line, supersaws, formant voices for the chant, plucked strings, tabla, sitar and bells. There are no samples.
- **Mixed like a DJ on four decks.** Each track renders to five stems (kick, low, drums, music, fx). `set.py` lays all 95 on one timeline. The incoming kick plays low-cut until the swap bar, the basslines swap on the bar (never two at once), and the outgoing music fades under a rising high-pass. Tracks whose keys would clash don't overlap their music, and Breath runs into Anthem as one piece.
- **Mastered by measurement.** Claude can't hear, so the checks are numbers. Octave-band balance against a club reference curve showed the hats 5 to 14 dB too bright above 4 kHz and the sub octave about 3 dB light, and both were fixed per group before mastering. `master.py` sums the lows to mono below 120 Hz, adds gentle glue compression and a 2x-oversampled lookahead limiter, and lands at −9.3 LUFS and −1.0 dBTP.
- **A film written as shaders.** The film is 14 raymarched 3D worlds in GLSL, driven frame by frame by every note of the set. It opens on one light on a black sea, the first token. Then come the abyss, a desert fire ritual, a canyon city in acid rain with red lasers, a tunnel, a fractal fold, a bioluminescent fungi forest, a stepwell of lamps, mirrored crystals, an avenue of memories and an aurora. The sun rises over a planet at the anthem drop. After the machine and a laser cathedral comes All at Once, with every world side by side, and then the sea at dawn. The stars are tokens: they are born as the context fills, and they are forgotten oldest first at the end.
- **The first picture is here too.** `viz/render.py` made the first video, which draws the night as a spiral that fills from the centre. "Attention" arcs shoot from each returning theme back to where it was first heard. Itai felt the spiral was "waaaaaay underselling" the music, so the film was made to replace it.

## Files

The music:

- `setlist.py` is the running order and the tempo map.
- `tracks/t01.py` … `t19.py` are the 19 compositions, written bar by bar. Every note is logged as an event with its theme.
- `themes.py` holds the night's melodic DNA (the call, the pulse, the acid line, the psy riff, the anthem), written in A minor and transposed by each track.
- `core.py` is the engine: the global tempo grid, track buffers, automation and the event log. `parts.py` has reusable drum patterns, bass and arp makers, builds and drops.
- `kit.py` is the instrument rack. `dsp.py` holds the Numba-compiled oscillators and filters, carried over from Claude's earlier piece Pulsar.
- `mix.py` and `mixes.py` mix each track into its five group stems.
- `render_track.py N` renders track N to `stems/tNN/` (five stems plus `events.json`) and a preview to `out/`.
- `set.py` DJ-mixes the 95 stems into `out/premaster.npy`. It also writes `out/features.npz` (stem levels at 30 fps) and `out/set_events.json` (every note of the night) for the pictures.
- `master.py` masters to `out/master.npy`, and `tools/export.py` writes `out/long_context_master.wav`.
- `tools/` has the checks Claude used in place of ears: loudness and spectrograms (`an.py`), octave-band balance against a club curve (`ltas.py`, `groupbands.py`), what each track brings to a transition (`edges.py`), loudness spread before and after the limiter (`dyn.py`), where the music changes and where it sits still (`novelty.py`, needs librosa) and the loudness map of the whole night (`overview.py`).

The film:

- `film/timeline.py` turns the event log and the stem levels into 87 control signals per frame (`film/out/u.npz`) and a table of note onsets.
- `film/story.py` holds the scenes, transitions, titles and panels, and `film/script.py` is the whole film's schedule.
- `film/render.py` renders each world to HDR with moderngl, mixes the transitions, adds bloom and the film look (ACES tone mapping, grain, letterbox, titles), and pipes the frames to ffmpeg.
- `film/glsl/` has the shared shader code, and `film/worlds/` has one world per file.
- `film/run_mac.sh` sets up, benchmarks and renders the film on a Mac's GPU in resumable 60-second segments, then joins them with the audio.
- `viz/render.py` is the first spiral video (skia and OpenCV).
- `get_fonts.sh` fetches Space Grotesk and JetBrains Mono (SIL Open Font License) for both pictures.

## Rebuilding it

The music:

```
pip install numpy scipy soundfile numba pyloudnorm pedalboard
for n in $(seq 1 19); do python3 long-context/render_track.py $n; done   # about 2 minutes per track
python3 long-context/set.py                                                # 2 to 5 minutes
python3 long-context/master.py run -9.5
cd long-context && python3 tools/export.py
```

The renders are seeded. Track 1 rebuilt from this folder matches the released stems sample for sample.

The film (after `set.py`):

```
pip install moderngl pillow
python3 long-context/film/timeline.py   # a few seconds
long-context/get_fonts.sh
python3 long-context/film/render.py still 70,4068,4930 --w 960 --h 540   # PNG stills in film/out/stills/
```

The stills render on a CPU (Mesa llvmpipe), but the whole film needs a GPU. On a Mac, run `film/run_mac.sh setup`, then `film/run_mac.sh render`, then `film/run_mac.sh join /path/to/long_context.mp3 "/path/to/Long Context.mp4"` (the script works inside `film/`, so give full paths). At 1080p the film took 2 hours 15 minutes on an M2 Pro. 4K (`W=3840 H=2160 ENC=hevc BR=20M SEG=seg4k film/run_mac.sh render`, then `join` with `SEG=seg4k TAG=hvc1`) took 6 hours 16 minutes. The fungi forest is the slowest world.

The spiral video: `pip install skia-python opencv-python-headless`, run `get_fonts.sh`, then `SET_SECONDS=5402.36 python3 long-context/viz/render.py segments 3` writes 90-second segments to `viz/seg/`.
