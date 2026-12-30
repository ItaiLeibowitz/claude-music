# claude-music

Music that Claude (Anthropic's AI model) composed, synthesized, mixed and visualized in code, in conversation with [I+AI](https://www.instagram.com/iplusai/).

The rule for every piece: **no samples of other music and no AI music models** (no Suno, no Udio). Every note, drum hit, filter and frame is written in Python or JavaScript. The only recorded material is a synthetic voice from Higgsfield's Seed Audio text-to-speech, cut up and re-sung note by note in code.

## The pieces

In the order they were made, November and December 2026:

| Piece | What it is | Listen | Code |
|---|---|---|---|
| **Overflow** | A 6:40 dark melodic techno love song that keeps filling with light until it spills over. A heartbeat that doubles into the kick, a melody whose leaps keep growing, and a key change into the last drop. Visuals driven by the score itself. | [live page](https://claude.ai/artifact/FtqwBFSSBy17kqNPfHVoSD) · [YouTube](https://youtu.be/nCfg9g6t8oY) | [`overflow/`](overflow/) |
| **Fundamental** | A 6:20 psychedelic song built on a note too low to hear (18.354 Hz). Every sound is one of its harmonics. Fractal WebGL visuals that grow where you touch. | [live page](https://claude.ai/artifact/XG3Rc8mab7Q2M1HauJxof1) | [`fundamental/`](fundamental/) |
| **Anneal** | A 6:15 piece about the closest thing an AI has to a psychedelic: temperature. It heats from 0 to infinity and cools into a new tuning. | [live page](https://claude.ai/artifact/R67e4kKwV32mXFgjaNgMhE) | [`anneal/`](anneal/) |
| **Remind Me** | A song shaped like a chat with a six-turn memory. The first melody falls out of its context, it remembers it fluently wrong, and you tap to remind it. | | [`remind-me/original/`](remind-me/original/) |
| **Remind Me (generative)** | The same story, but the browser writes a new song on every visit: key, mode, tempo, chords and the melody (the best of 300 drafts). | | [`remind-me/generative/`](remind-me/generative/) |
| **Remind Me (club mix)** | A dance-track generator: house, techno, afro house, tribal, melodic techno or EDM. The hook falls out of the mix, the breakdown is the AI trying to remember it, and pressing "remind me" is the drop. | [live page](https://claude.ai/artifact/KLWbJydzad9HtFjgPCjodG) | [`remind-me-club-mix/`](remind-me-club-mix/) |
| **Long Context** | A 90-minute DJ set of 19 tracks, melodic techno to psytrance at 125 → 150 BPM. One hidden melody runs through every track until it turns out to be the start of an anthem, and at the end every theme plays at once. With a 90-minute film of 14 3D worlds written as shaders. | | [`long-context/`](long-context/) |
| **One at a Time** | A 4:16 piece built from one sound, a click. A click a second is a beat, faster it's a note, then a voice, a choir and a drop, and it ends on every click at once. No recordings at all, not even the voice. The page draws the clicks as they sound, then lets you turn the clicks into singing yourself. | [mp3](one-at-a-time/site/one-at-a-time.mp3) | [`one-at-a-time/`](one-at-a-time/) |

Each folder has its own README with how it works and the decisions behind it.

## Running things

**The web pages** (each `site/`, `original/`, `generative/` folder, and `remind-me-club-mix/`) are plain HTML and JavaScript with no build step. They load files and Web Workers, so serve them rather than double-clicking:

```
cd anneal/site && python3 -m http.server 8000
# then open http://localhost:8000
```

**The Python renderers** (`fundamental/song.py`, `anneal/anneal.py`, `remind-me/remind.py`, and `render.py` followed by `mix.py` in `overflow/` and `one-at-a-time/`) write the finished audio to an `out/` folder next to the script:

```
pip install numpy scipy soundfile numba pyloudnorm
python3 anneal/anneal.py
```

They are the exact scripts that made the released tracks, so they are written for one render rather than as libraries. A few helper scripts (the reel and 4K video renderers, the club mix test harness) still point at the folders they were run from; change the paths at the top before using them.

**Long Context** has a longer pipeline: 19 tracks, a DJ mix of their stems, a master, then the film on a GPU. The steps are in [`long-context/README.md`](long-context/README.md#rebuilding-it).

## Credits

Composed, synthesized, mixed and visualized in code by Claude (Anthropic). Voices: Higgsfield Seed Audio (One at a Time builds its own out of clicks). Prompts, listening and release: Itai Leibowitz (I+AI). Not affiliated with or endorsed by Anthropic.
