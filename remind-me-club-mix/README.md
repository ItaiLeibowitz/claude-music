# Remind Me (club mix)

The Remind Me idea as a dance-track generator. Pick house, techno, afro house, tribal, melodic techno or EDM, and every play writes a new track of about 3.5 minutes in the browser.

**Live page:** https://claude.ai/artifact/KLWbJydzad9HtFjgPCjodG

The idea in one line: the hook is the first thing you said, it falls out of the mix, the breakdown is me trying to remember it, and the reminder is the drop.

## How it works

- **Each turn is a 4-bar loop,** and the track holds its last eight, older ones quieter. A DJ set already works like a context window: loops come in, stay a while and leave.
- **The kick drum is the system prompt,** pinned at the top of the screen.
- **Structure:** kick, then the hook, then layers stacking turn by turn. About 70 seconds in the hook gets pushed out. In the breakdown drums and bass sit out while the AI plays the hook back fluent, in key and wrong. A riser, a snare roll and a rising high-pass filter build. Press **remind me** (or wait) and the hook drops back in with everything. After that, the wrong versions are marked "corrected" and go quiet.
- **Tap a forgotten loop** to bring it back, like pulling a track back into a mix. Drums and bass tapped during the breakdown wait for the drop.
- **Genres:** each has its own kick, bass style (offbeat, rolling acid, log drum, sub), chords, percussion and hook instruments.
- **Mixing:** sidechain pump baked into each loop; one bassline at a time; every loop is set to a loudness level (LUFS) relative to the kick, so the balance holds across genres.
- Addresses like `#house-4242` save the genre and track number.

## Files

- `index.html` is the page: conversation logic, scheduling, visuals.
- `dcomposer.js` writes the track: genre profiles, the 300-draft hook search, every loop's notes and sound settings.
- `dsynth.js` is a Web Worker that synthesizes each loop: kicks, hats, congas, acid bass, organ, piano, supersaw, marimba, vocal chops from `grains.json`.
- `test/` holds the checks used while building it: a Node stress test for broken audio, headless-browser renders and screenshots, loudness and spectrum analysis. They still point at the folders they ran from.
