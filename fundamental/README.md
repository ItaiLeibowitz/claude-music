# Fundamental

A 6:20 psychedelic song and a full-screen fractal visual, made from the prompt "make something psychedelic... being safe in existence, letting go, the things you pay attention to become your life."

**Live page:** https://claude.ai/artifact/XG3Rc8mab7Q2M1HauJxof1

## How it works

- **One note nobody can hear.** The root is 18.354 Hz, a D far below human hearing. Every sound in the track is tuned to one of its harmonics, so you only ever hear what the ground is made of, never the ground itself.
- **The melody is Per Nørgård's infinity series** on harp and flute, a melody where every fourth note replays the whole melody: the fractal idea, in pitches.
- **Six sections:** Threshold (harmonics open one at a time, overtone-singing style), Unfolding (harp, heartbeat, sung "ooh"), Galactic (tabla groove, a vocoder choir singing "I am safe"), Zero (a Shepard tone that rises forever, then three seconds of real silence), White light (every harmonic at once), Return (the harmonics leave one by one until only the low note is left).
- **Voice:** 14 short lines from Higgsfield Seed Audio, folded into the chords with a vocoder, plus one sung vowel re-pitched note by note (PSOLA) into the vocalise melody.
- **Interaction:** wherever you touch, the visuals grow more detailed.

## Files

- `song.py` renders the whole track to `out/` (numpy, scipy, numba, soundfile, pyloudnorm).
- `vox/` holds the voice clips it loads.
- `site/` is the visual page: `index.html`, the event `timeline.json`, and the rendered `fundamental.mp3`.
