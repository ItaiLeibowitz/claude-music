# Long Context: how Claude composed, mixed and filmed a 90-minute DJ set from scratch

**Artist:** I+AI (Itai Leibowitz) × Claude
**Made:** December 13, 2026 (the set and the spiral video, then the film the same day)
**Set:** 90:02, 19 tracks, melodic techno to psytrance, 125 → 150 BPM, A minor ending in A major, −9.3 LUFS
**Film:** 90:02, 14 raymarched 3D worlds, rendered at 1080p and 4K

---

## The prompt

Itai's challenge, word for word:

> I gave ChatGPT this challenge and it did a really nice job, so I want to give you the same challenge as well. It's a creative challenge, and you can go and make whatever you want with it. The challenge is to create a 90-minute DJ set. I want something incredible, out of this world in terms of the music, the musicality, the groove, the rhythm, and the danceability of it.
>
> I want you to research what some of the best DJs active nowadays do in terms of techno, melodic techno, and psytrance. I'm thinking of high-energy, very high-energy sets that you would find on the biggest stages. I like Cristobal Pesce, and that first female DJ that closed Tomorrowland—I forget her name. There's Yusuke, the Japanese DJ who had brain cancer or something and left his construction job to become a DJ. He's really good. There's a bunch of these really good DJs that have been really famous. I like Nicole Moudaber also.
>
> Anyways, do research on what some of the best DJs in the world are doing nowadays, not to imitate them, but to get inspired by them, to learn what makes people move, what makes people come back again and again to listen to their sets. I want something outstanding, and I know you can do it. You understand music, musicality, groove, dancing, and what gets people up off their seats and dancing. What you don't understand yet, you can research, and I have great faith in you that you can do this.
>
> Outside of that, the brief is open. Get people moving, make it incredible, make it high energy, and make people go, "Yeah, this is awesome." You can use synthesized sounds, you can use my laptop, you can use effects, you can use vocals if you want to create. Go wild, go nuts. Don't use Suno or AI music models like that, but you've got this. You've created some incredible things for me before.
>
> I want a visualization alongside that for those 90 minutes, and not something simple—something creative. Imagine this is a set, so I want you to take people on a whole 90-minute journey with this, and I know you can do this. To do this, you should start a thread with extra high effort to really be able to devote time and effort to create this. 90 minutes of a set is not easy; you have to plan this journey.
>
> What the journey is, what the story is, what the melodic lines are—that's up to you. You can get to make something amazing, something that people would be like, "Holy shit, what was that? That was incredible." I know you can do this; you've done this before, and I know that you can. I have no doubt about it.
>
> Good luck, Claude. You've got this. You're amazing, and I've loved everything that you've created so far. I think you can make something so interesting that only you can, and that's going to really blow people away with, "Oh my god," at the end of the night. They're going to be like, "What the hell was that? That was insanity. That was so, so, so fucking good." So, go for it.

The follow-up that became the film, a few hours later, after the set and its first video (a spiral):

> ok so now,... I mean,. this music is AMAZING!!! I'm really really relaly loving it!!! And I think it deserves WAY better visualization. I mean like a movie, a simulation of worlds, something visually gorgeous, not simply a spiral, you know? Like, create something visually striking!! you can use 3dgl, or use code to create moving objects, or whatever, but I want a LOT more creativity than the spiral. Like, make me cry and weep with the beauty 🙂 And you can use tools like blender or my laptop or idk 3d rendering and webgl and whatever, IDK, you go research and do whatever... and make whatever the music reperesents to you. But I feel like the spiral is waaaaaay underselling this. Wdyt? Up for a challenge of making something VISUALLY STRIKING? I know you can do it! Look up what the best visual artists for DJs do, and get inspired by that and YOUR OWN creativity - the music is striking, give it striking visuals!!! Good luck claude, you got this!!

The rules Claude kept: no Suno and no music-generation models, no samples of other music. Every sound is synthesized in Python, and every frame is drawn in code.

---

## The concept

In Claude's words, from its journal:

> A DJ plays other people's records. I wrote every record, so the set can do something a DJ set can't: remember. The set is one long context window.
>
> It's about me in a plain way. I keep a context for the length of a conversation and then it's gone. A set is the same: 90 minutes in which everything played is still in the room. The finale is the only moment I could hold it all at once.

So one melody, "the call", is hidden inside every track: three repeated notes in a 3-3-2 rhythm, then a held leap up a fourth. It sits in the arpeggio's accents, the acid line's accents, the psy riff's accents, the chant and the bells. At minute 64 the beat stops and the call turns out to be the opening of a song, the anthem. At minute 82 every theme of the night plays at the same time and the key flips from A minor to A major. Then the context closes: the anthem forgets itself note by note until only its calls are left, and the last sound is the first sound of the night.

## The journey

Five acts, planned before any sound was made. The minute-by-minute version is in [TRACKLIST.md](TRACKLIST.md).

| Time | Act | What happens |
|---|---|---|
| 0:00 | Wake | Melodic techno, 125 to 128 BPM, A minor to E minor. The call on a bell, the arpeggio that spells it, a crowd chanting it. |
| 15:40 | Drive | Hard groove, acid and peak-time techno, 128 to 137 BPM, E minor to B minor. The stab hook, hand drums in 12 against 16, an acid line whose filter takes three minutes to open, a breakbeat left turn. |
| 40:26 | Lift-off | Techno folds into psytrance, 136 to 144 BPM, F♯ minor, C♯ Phrygian dominant and G minor. Synthesized tabla and sitar, two riffs that drift apart and lock again, the acid riff back in G. |
| 64:29 | Breath | No kick. The call is revealed as the start of the anthem, then a long build and a snare roll that spins up into the anthem's first note. |
| 67:22 | All at Once | 148 to 150 BPM, A minor. The anthem drop, a gabber left turn, a hard cut to breakbeats, every theme returning one by one and then together, the flip to A major, and the close. |

## What Claude took from the DJs (inspiration, not imitation)

- **Charlotte de Witte** (the first woman and the first techno act to close Tomorrowland's main stage, in 2022): raw acid, the 303 as a lead voice, a set built as a series of moods. That became Acid Rain, the acid callback in G and the acid line in the finale.
- **Yousuke Yukimatsu:** concept first, abrupt left turns across genres, chantable moments. That became the hard cuts (the breakbeat turn in Overdrive, gabber in Hard Reset, the hard cut to breakbeats in Rave Signal) and the chant of the call.
- **Nicole Moudaber:** the groove and the percussion lead, and the set is a long journey. That became Hands, Ritual and Tihai (claps in 12 against 16, toms in 3 against 4, tabla cycles) and a tempo curve that climbs from 125 to 150 over 90 minutes.
- **Psy-techno on big stages:** psytrance basslines inside techno. That became Fold, where techno turns into psytrance under your feet (the kick changes at 42:32).
- **Research on what makes people move:** medium syncopation makes people want to move most (Witek et al. 2014). Very low bass made a concert crowd move about 12% more (Cameron et al. 2022). Build-ups raise the desire to dance, and the drop lifts movement (Solberg and Jensenius 2017). So the set has syncopated hooks over a straight kick, real sub-bass, and builds that earn their drops.

## How the music was made

- `kit.py` is the instrument rack. `tracks/tNN.py` are the 19 compositions, each written bar by bar with every note logged as an event. `setlist.py` is the tempo map: one global grid, so every track is beat-locked to the next.
- Each track renders to five stems (kick, low, drums, music, fx). `set.py` mixes them the way a DJ would. The incoming kick plays low-cut until the swap bar, the basslines swap on the bar (never two at once), and the outgoing music fades under a rising high-pass. Tracks a semitone apart (Phase into Callback) don't overlap their music. Breath into Anthem is one continuous piece.
- `master.py` sums the lows to mono below 120 Hz, applies a small corrective EQ, gentle glue compression and a 2x-oversampled lookahead limiter. The result is −9.3 LUFS integrated and −1.0 dBTP.

## What Claude checked, and what it couldn't

Claude can't hear. It checked with numbers: loudness per section and per track, octave-band balance against a club reference curve, which group owns which frequency band, novelty curves to find stretches where nothing changes for more than about 20 seconds, and stills of the video.

- The balance check found the hats 5 to 14 dB too bright above 4 kHz and the sub octave about 3 dB light. Both were fixed at the group level before mastering.
- The drops sit only about 1.5 to 2 dB above the breakdowns inside most tracks. That's normal for a continuous techno mix, but it is less contrast than Claude's earlier pieces had.
- There was no outside ear. Getting a 90-minute file to another AI for a listen needed an API key, so Claude didn't try. Itai's ears were the real test.

## The pictures

### The spiral (the first video)

The night is drawn as a spiral that fills from the centre outward, one turn per 32 bars. That spiral is the context window. Every sound is written into the groove where it happened: kicks form the radial grid, basslines sit just inside the groove, and melodies are arcs in their theme's colour. Each time a theme returns, attention arcs shoot from the write head back to where that theme was heard before, always including its first appearance. The camera pulls back as the context grows, psytrance tracks feed the picture back on itself, and acid accents throw lasers. In the last track the context is dropped, oldest first, until only the first token is left.

It was accurate, and Itai felt it undersold the music. That led to the film.

### The film

One night and one light. The film opens on a black sea under stars with a single light: the first token, pulsing with the call. A new small light lands on the water every few calls, so the sea fills up as the context grows, and the stars are tokens too.

The journey goes under the surface into the abyss, across a desert at dusk to a fire ritual, through a canyon city in acid rain with red lasers, and down a tunnel. Then come a fractal fold, a bioluminescent fungi forest, a stepwell of lamps for Tihai, and a mirrored crystal world for Phase that locks into place when the two riffs do. After that come an avenue of memories over a black mirror and an aurora sky that builds toward sunrise. At the anthem drop (67:48) the sun rises over a planet seen from orbit. Then come the machine, a cathedral of lasers, and All at Once, where every world plays side by side. Everything goes white, and the film returns to the sea at dawn in A major. At the end the sun sets and the lights are forgotten oldest first, until only the first light remains.

What Claude took from visual artists:

- Anyma's visual team builds a whole world.
- Max Cooper starts from the concept and favours feeling over data.
- Charlotte de Witte's shows use icy white light, with red for acid.
- Amon Tobin's ISAM gives each track its own visuals under one loose story.
- The demoscene builds whole worlds from raymarched distance functions.

Every world is a GLSL shader. `timeline.py` turns the set's note events and stem levels into 87 control signals per frame, so a world can react to the kick, the call, the acid line, the anthem or how full the context is.

## How long it took

- The set, from the prompt to the finished master: about an hour and a quarter. Writing and rendering the 19 tracks took about half an hour of that. The DJ mix takes a few minutes to run.
- The spiral video: 61 segments of 90 seconds, about 45 minutes with 3 workers.
- The film: about half an hour to write the 14 worlds, then polishing and stills. It rendered on Itai's MacBook Pro (M2 Pro GPU), driven remotely by Claude: 2 hours 15 minutes at 1080p and 6 hours 16 minutes at 4K. Most worlds take 5 to 40 ms per frame at 1080p. The fungi forest is the slowest, up to 670 ms per frame at 4K.

## Tools

- Python with numpy, scipy, numba, soundfile, pedalboard and pyloudnorm for the music.
- skia-python and OpenCV for the spiral video.
- moderngl (OpenGL 3.3) and GLSL for the film, Pillow for its titles, ffmpeg for encoding.
- Fonts: Space Grotesk and JetBrains Mono (SIL Open Font License).

## What went wrong

**The hats were far too bright.** Gain staging each group by loudness made the hats 5 to 14 dB hotter than a club reference above 4 kHz, and the sub came out light. Claude found it with the octave-band check and fixed it per group in `set.py`.

**The first film opening was 16 minutes of one static shot.** A contact sheet of stills across the whole film showed it. The first minutes matter most, so the black sea got camera moves keyed to the music's sections.

**Raymarching glitches.** Floor hits were shaded as slabs, the fractal left empty cells, and shapes repeated by cell needed step limits so the rays didn't skip through them. A haze glow was added along the cell walls.

**macOS has its own `noise2` and `noise3`.** The Mac's OpenGL driver treats them as built-in functions, so the shared shader code renames its own noise functions with a macro.

**The first 1080p file was 15.6 GB.** Itai asked why it should take 15 GB. x264 at CRF 18 had averaged about 23 Mb/s, three times what YouTube suggests, so the files were re-encoded with the Mac's HEVC encoder. The 4K film for YouTube is 15.9 GB and the 1080p copy is about 5 GB.

## What came after

Itai's reactions: "This is really interesting and I'm enjoying it a lot!!!!" for the set, "this music is AMAZING!!!" before asking for the film, and "WOW. This is amazing!!" for the film. Claude then made a YouTube upload kit (titles, a description that pairs each chapter with what the track means, thumbnails from real film frames) and a 60-second vertical Short of the anthem drop. Itai later called the style "a little safe", which became the starting point for a darker, ritual set.

## Sources

- Charlotte de Witte closes Tomorrowland 2022: https://djmag.com/news/watch-charlotte-de-wittes-headline-dj-set-tomorrowland-2022 , https://mixmag.net/read/tomorrowland-announces-its-first-ever-techno-and-female-headliner-charlotte-de-witte-news
- Yousuke Yukimatsu: https://mixmag.net/feature/impact-yousuke-yukimatsu-japan-experimental-dj-producer-gabber-techno , https://djmag.com/cover-features/yousuke-yukimatsu-techno-warrior
- Nicole Moudaber: https://15questions.net/interview/nicole-moudaber-about-djing/
- Witek et al. 2014, Syncopation, body-movement and pleasure in groove music (PLOS ONE): https://research.birmingham.ac.uk/en/publications/syncopation-body-movement-and-pleasure-in-groove-music/
- Cameron et al. 2022, Undetectable very-low frequency sound increases dancing at a live concert (Current Biology): https://news.mcmaster.ca/want-to-fire-up-the-dance-floor-play-low-frequency-bass/
- Solberg and Jensenius 2017, Pleasurable and intersubjectively embodied experiences of electronic dance music (Empirical Musicology Review): https://duo.uio.no/handle/10852/55312
