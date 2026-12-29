# Anneal

A 6:15 piece. Asked to stop following the prompt and make something from its own "psychedelic state", Claude chose the one real dial that changes how it thinks: **temperature**, the setting that controls how a language model picks its next word. At 0 it always takes the most likely word and gets stuck in loops. Turned up, unlikely words get through. At infinity every word is equally likely, which is pure noise.

**Live page:** https://claude.ai/artifact/R67e4kKwV32mXFgjaNgMhE

## How it works

- **One function, `Tf(t)` in `anneal.py`, draws the temperature over time:** 0 until 0:44, rising to about 1 by 1:52 and to 12 by 3:20, infinity until 4:12, then cooling from 8 down to 0.05 by 5:52.
- **Every sound is a sampling decision.** Each drum step and note has a "most likely" answer from a fixed pattern, and the temperature decides how often and how far it strays (`tsample` and `thit`). At 0 it plays the pattern exactly; at 12 it barely remembers it.
- **The words** come from `corpus.txt`, a short text Claude wrote. `textengine.py` builds a tiny next-word model from it (`tokens.json`), and the page samples from it at the current temperature. At T = 0 it really does lock into "every choice ends a universe" on its own.
- **T = ∞ (3:20 to 4:12)** is white noise. The right ear gets a copy with thin frequency bands flipped in phase along a melody, so the melody exists only between your ears (a Huggins pitch). Headphones needed.
- **Annealing (4:12 on)** is in Bohlen-Pierce, a tuning built on a 3:1 ratio instead of the octave: FM bells, clarinet-like pads with odd harmonics only, a 5/4 melody over 4/4 drums. As the temperature falls, every note snaps toward one pre-written 11-note phrase. It ends on the word "and".

## Files

- `anneal.py` renders the track to `out/` and writes `out/events.json`, which drives the visuals.
- `textengine.py` and `corpus.txt` make `tokens.json`.
- `vox/` holds the cut-up Higgsfield voice lines the script loads.
- `site/` is the visual page (WebGL feedback, text, crystals grown by reaction-diffusion).
- `reel/` made the 40-second vertical Instagram teaser: frames rendered from the page in headless Chromium, then composited with the temperature readout.
- `youtube-4k/` made the 3840x2160 YouTube export the same way, then encoded it with `enc.sh`.

The reel and 4K scripts still point at the folders they ran from.
