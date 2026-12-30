# One at a Time

A 4:16 piece built from one sound, a click. One click a second is a beat. Speed it up and it turns into a note, then a voice, then a choir. Everything you hear is clicks, the singing included, 9,144,594 of them. It was made from the prompt "a big part of this is what you want to make. No guidance from me, just make something you feel like", with one rule: no Suno and no AI music models.

**Listen:** [`site/one-at-a-time.mp3`](site/one-at-a-time.mp3). To see it too, run the live page from this folder ([how](#rebuilding-it)).

**Flicker warning:** the film and the page have fast flicker and dense moving patterns that go past the usual photosensitivity limits in places.

The full story (the prompt, the choices and why, what went wrong) is in [MAKING-OF.md](MAKING-OF.md).

![Nine stills: single clicks with the word "still", a chord as a square, pentagon and hexagon, the choir seen from the side, one voice as a coil, "dark" over four voices, the beat, the canon, the climax, and every click in the piece at once](stills.jpg)

## How it works

- **One click a second is the note C.** Double the speed eight times and you have 256 clicks a second, which is middle C in the old "scientific" tuning. So 120 BPM is a C too, and the opening tick, the beat, the bass and the choir are the same note at different speeds.
- **A major chord is a square, a pentagon and a hexagon.** C, E and G click 4, 5 and 6 times for every turn of a wheel. Fast, that's the choir's chord at 0:28. Seven octaves slower, it's the 4 against 5 against 6 that plays over the beat from 1:08.
- **The voice is clicks through a throat.** `voice.py` hits a model of a mouth once per click. Eight resonances ring and die away, and at singing speed the rings run together into a vowel. Breath, "s" and "t" are bursts of random clicks. There's no recording, no sample and no text-to-speech.
- **You hear the voice arrive.** From 0:06 the clicks speed up along a curve worked out to land exactly on the chord at 0:28. On screen, each new word waits for a click. When they get too fast to read, the clicks say "it's a voice" out loud.
- **One tune at nine speeds (2:20 to 2:52).** Each copy is twice as fast as the last. The slowest starts 32 seconds before the drop, the fastest an eighth of a second before it, and all nine finish on the same instant. The build-up roll under them doubles from 2 hits a second to 256, so it ends as a middle C.
- **Where it takes a shortcut.** The kick, the low booms and the deepest bass are written straight as the smooth wave a click leaves behind in a drum skin or a filter, instead of being built up click by click.
- **The picture is the score.** At full speed the wheel turns 64 times a second, and each click is a point of light where the wheel was pointing when it sounded. Pitch sets its colour and its distance from the centre, and time sets its depth. A note in tune stacks up into straight pillars, and vibrato makes them ripple. 782,217 of the clicks are drawn.
- **The last click (4:00) is everything at once:** the whole piece, left to right, in one picture.
- **Mixed by measurement.** Claude can't hear, so `mix.py` sets every level from measured loudness. It lands at −13.2 LUFS.

## Files

- `score.py` has the timing, the tuning, the curves that speed up and slow down, and the words on screen.
- `voice.py` is the throat: a table of mouth shapes, how consonants bend the vowels next to them, and singers who drift and get pulled back in tune.
- `inst.py` is everything else that clicks can be (drums, strings, bells, bass, rooms), plus the compressor and limiter.
- `render.py` plays the score into stems and logs the time of every click. `mix.py` mixes and masters them to `out/master.wav`.
- `film.py` draws a frame from the click log. `render_film.py` draws all 15,360 of them and adds the sound.
- `export_site.py` packs the clicks and the music for the page.
- `site/` is the live page. It draws the same clicks in WebGL as the music plays, then hands you the wheel: hold and drag to speed the clicks up until they sing, let go and they slow back down.
- `tools/` has the checks Claude used in place of ears and eyes: how much of the screen flashes (`flicker.py`), whether a speech recogniser can make out the words (`words.py`), and a spectrogram (`spectrogram.py`).

## Rebuilding it

The music, about three minutes:

```
pip install numpy scipy soundfile numba pyloudnorm
python3 one-at-a-time/render.py
python3 one-at-a-time/mix.py
```

The renders are seeded, so this gives the released master sample for sample.

The page (the packed files are already in `site/`, so the first line is only for changes):

```
python3 one-at-a-time/export_site.py    # needs ffmpeg, opencv-python-headless and pillow
cd one-at-a-time/site && python3 -m http.server 8000
# then open http://localhost:8000
```

The film, after the music:

```
pip install opencv-python-headless pillow
one-at-a-time/get_fonts.sh
python3 one-at-a-time/film.py build
python3 one-at-a-time/render_film.py         # about 80 minutes on one CPU core
python3 one-at-a-time/render_film.py join    # needs ffmpeg
```

To split the drawing over two cores, run `render_film.py 0 2` and `render_film.py 1 2` side by side. The joined 1080p60 file is about 890 MB, so it isn't in the repo.
