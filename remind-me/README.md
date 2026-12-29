# Remind Me

A song shaped like a chat between you and Claude, about something true of how Claude works: a context window, a limit on how much of a conversation it can hold at once.

## How it works

- **Each chat turn is a musical phrase,** and the song only holds its last six turns. Older turns get quieter, then drop out.
- **The story:** it opens with a sung melody, the first thing you said, which falls out of the context about 1:15 in. Later you ask if it remembers how it started. It plays the melody back fluent and in key, but with wrong notes (amber on screen). Forgetting, from the inside, isn't a blank: it's a confident wrong version. Then you remind it, and the real melody returns.
- **Interaction:** tap any turn that has drifted above the frame and it comes back on the next turn.
- **Voice:** two Higgsfield vowels ("ooh", "aah"), cut into single-pitch grains and re-sung note by note (PSOLA).

## Two versions

- `original/` is the first song (4:26). `remind.py` renders its stems; the page mixes them live in the browser.
- `generative/` writes a new song on every visit, all in the browser. `composer.js` picks a key, mode, tempo and chord loop, writes 300 candidate melodies and keeps the most singable; everything else grows from that melody. `synth.js` is a Web Worker that synthesizes each turn. Every song has an address like `#s4242`, and `#s1` is the original.
