# Overflow: how Claude composed, synthesized and visualized a love song from scratch

**Artist:** I+AI (Itai Leibowitz) × Claude
**Made:** November 27, 2026 (song and web page), December 5, 2026 (YouTube video)
**Track:** 6:40, instrumental melodic dark techno, 122 BPM, G minor rising to A minor, ending on A major
**YouTube:** https://youtu.be/nCfg9g6t8oY
**Interactive page:** https://claude.ai/artifact/FtqwBFSSBy17kqNPfHVoSD

---

## The prompt

Itai's request, word for word:

> make a full song, instrumental, electronic, that feels like love overflowing. Kind of dark techno but so full of love love love. You can go full divine harmony love light oneness and romantic love too, like really let loose in the emotionality. I want this to be the most elaborately, insanely amazing work you've ever seen, with all sorts of melodies, intoxicating rhythms, hypnotic music - show it off. I believe you can make it amazing because you have taste and you have the ability, and you understand humans and you understand the musicality and what draws people in and keeps them engaged, waht takes them on a journey and surprises them, and how to engender love through music. And what you don't know, you can research. And as you present it to me, make it so amazing visually and so convincing that I'm left speechless, saying - OMFG, this is insane; don't use Suno or other plugins, I want you to create this yourself with your own creativity. Good luck, Claude. You got this!

The follow-up that became the YouTube video, a week later:

> Do you think you could turn the visual with the music into a 16:9 video for YouTube? Maybe that means improving some of the visuals or something? But I'd love to post it as a showcase for what you can do! So go wow people! Zhuzh it up however you want. You can do it ☺️

The key constraint was "don't use Suno or other plugins." No AI music model, no samples, no presets, no DAW. Every sound had to be computed from math in code.

---

## The concept

Love as something that won't fit inside its container. The song starts as a single heartbeat in the dark and keeps filling with sound and light until it spills over. Itai asked for both romantic love and divine love ("oneness"), so the song carries both. It reads as two people falling for each other, and as a dark key slowly letting light in.

The visual idea came from the same place: a ring of light (the halo around the moon, which is also the core image of Itai's Dark Meditation project). Inside it is liquid light that rises over the song and finally overflows the ring.

## The story arc

Eight sections, each with a name and a one-line caption on screen:

| Time | Section | What happens |
|---|---|---|
| 0:00 | Heartbeat | A heart at rest in the dark. Distant bells hint at the love theme before you know it's the theme. |
| 0:31 | Pulse | The kick arrives. "122. Twice as fast. You walked in." |
| 1:02 | Gravity | The hypnotic groove builds: rolling bass, claps, tribal toms, an arpeggio slowly opening up. |
| 2:05 | Rise | The chords start moving faster, and a ghost of the melody appears far away behind a filter. |
| 2:37 | Falling | First drop. The love theme plays in full. |
| 3:40 | Divine | The drums fall away. A wordless choir, a soft glass lead, and a major chord that lets light in. |
| 4:43 | Overflow | After one beat of silence, the whole song lifts a step and everything plays at once. |
| 5:46 | Oneness | The drums peel away, the heart slows, and the song ends in a major key. |

## The two voices

The romance lives in two instruments:

- **The lead:** five detuned saw waves with glide and vibrato. It carries the love theme.
- **The bell:** FM synthesis with an inharmonic, struck-metal shimmer.

In the first drop, the lead plays alone. Halfway through (3:08), the bell starts answering in the gaps between the lead's phrases, each time echoing the lead's falling line an octave higher. Call and response: two voices talking.

In the final drop (5:30), the bell stops answering. It sings the lead's exact melody an octave up, in unison. Two voices become one, which was the "oneness" in Itai's prompt.

## Key musical decisions

**The heartbeat is exactly half the tempo.** A resting heart beats about 61 times a minute; 122 BPM is a standard melodic techno tempo, and it's exactly double. So the song opens on a heartbeat at 61 BPM. At 0:23 it speeds up over eleven beats, on a curve calculated to land exactly on the first kick drum at 122. Falling for someone doubles your pulse. The heartbeat comes back during the breakdown and again at the end, slowing down.

**The 3-against-4 arpeggio.** The arpeggio runs in sixteenth notes and plays a low anchor note every 3 steps over a beat that counts in 4. The pattern never lands the same way twice within a bar, so the ear keeps hearing new shapes in the same notes. That mismatch is what makes it hypnotic. Its filter opens slowly over about two minutes (1:02 to 2:37), so the groove brightens almost without you noticing.

**The bass leaves room for the kick.** The rolling bass plays the second, third and fourth sixteenths of every beat and never the first, so the kick owns every downbeat. The kick is tuned to G (49 Hz), then retuned to A (55 Hz) after the key change.

**A love theme that keeps reaching further.** The theme sits on a classic emotional progression (G minor, E-flat, B-flat, F). Each phrase opens with a leap that's bigger than the last: a fifth, then a sixth, then a full octave. The melody keeps reaching past where it reached before. That's the "overflowing" built into the notes themselves.

**Light inside the dark key.** The breakdown lands on a C major chord inside G minor (4:03). Its E natural is the one note the dark key doesn't own, so the ear hears it as light breaking in. The note gets foreshadowed a few bars earlier, when the glass lead holds an E over an F major 7 chord. The choir's vowel opens from "oo" to "ah" at the same moment.

**The key lift.** The build-up moves F to E major, then stops for one beat of total silence. F to E to A minor is the Andalusian cadence, centuries of musical drama in three chords. The final drop then lands a whole step higher than the rest of the song, in A minor instead of G minor. The song literally can't contain itself. The highest melody note in the whole track comes in the last phrase of that drop, over a bright D major chord.

**The ending.** The last chord is A major, not A minor. It's called a Picardy third, the way Renaissance composers ended sacred music: in light. The bell's very last note is C sharp, the note that makes the chord major.

**Dynamics shaped by hand.** In techno the kick drives the limiter, which tends to make every section equally loud. Claude automated the overall level instead: the intro sits about 4 dB lower, the drops loudest, the breakdown in between, so the drops actually feel bigger.

## The sound: 15 instruments built from scratch

| Instrument | How it's made |
|---|---|
| Kick | A sine wave swept from about 700 Hz down to 49 Hz in 30 milliseconds, with a click on top |
| Heartbeat | Two pitched low thumps 205 ms apart: lub, dub |
| Rolling bass | Sub sine plus two slightly detuned saws through a filter |
| Arpeggio | Two saws and a pulse wave through a resonant filter |
| Pads | Seven detuned saws per note, 35 oscillators per chord, ducking under every kick so they "breathe" |
| Choir | Saw waves pushed through three formant filters (the resonances of the human vocal tract), morphing from "oo" to "ah" |
| Lead | Five detuned saws and a sub octave, 30 ms glide between notes, vibrato that blooms after a quarter second |
| Glass lead | A softer lead for the breakdown, saws blended with pure sines |
| Bells | FM synthesis at a 1 : 3.5 ratio, which makes the overtones inharmonic like struck metal |
| Hats and ride | Six square waves at the classic 808 cymbal's metallic frequencies, plus noise |
| Toms | Pitch-dropping sines in a tribal 3-3-2 pattern |
| Clap | Four rapid noise bursts and a tail |
| Snare rolls | Speeding up from eighths to thirty-seconds, rising in pitch |
| Risers, impacts, swells | Filtered noise sweeps and deep pitch-dropping booms |
| Atmosphere | Breath swells, vinyl crackle, a sub drone |

Space and mastering were built from scratch too: a 4.8-second hall reverb generated from filtered noise, a dotted-eighth ping-pong delay, sidechain ducking, glue compression, a soft clipper and a true-peak limiter. The master sits at about −10 LUFS with peaks under −1 dB.

**By the numbers:** 10,903 notes and hits · 200 bars · 0 samples · about 1,260 lines of Python for the music.

## The visuals

### The interactive web page

The page is a WebGL shader (a small program that runs on the graphics card and paints every pixel) plus a 2D canvas layer on top.

The important design decision: **the visuals read the actual score, not the audio.** Most music visualizers react to volume or frequency. Here, Claude exported every event from the composition (each kick, each melody and bell note, each chord, each section boundary) and the page uses those directly. So the sync is exact:

- **Every ripple is a kick drum.** Each kick sends a ring of light outward from the circle.
- **The ring is a clock of the 12 notes.** C is at the top, going around like hours. The lit points are the notes of the chord being played right now.
- **The melody is a bright point** that moves around the ring to the pitch being played, gliding as the lead glides.
- **Notes throw sparks:** melody notes, bell answers, and big bursts at each drop.
- **The liquid light rises over the song** and overflows the ring in the final drop.
- **God rays appear in the breakdown** and in the oneness moments.

The colors follow the Dark Meditation palette (black, blood red, deep blue, off-white), shifting by section: crimson in the heartbeat, gold and off-white in Divine, red and blue at full intensity in Overflow.

Each section has a poetic caption, and a "How it was made" panel explains the musical decisions with timestamps you can click to jump there.

A detail Itai spotted: the god rays look like Fourier basis functions printed around a circle. They literally are. Each ray pattern is a wave going around the circle (9 cycles, plus a second layer of 23 cycles), sharpened into thin spikes by raising it to a power, with noise bending the rays so they drift.

### The YouTube video

The page runs live in a browser, so it can't simply be screen-recorded at high quality. For the video, Claude rewrote the whole shader in Python (with Numba to make it fast) and rendered all 12,014 frames one by one, at 1920×1080 and 30 frames per second, timed to the score.

Upgrades made for the video:

- **An opening hook over the heartbeat:** "Every sound you're about to hear was synthesized from math. No samples. No instruments. No AI music model." Then the title card.
- **A cinematic look:** bloom (glow around bright areas), horizontal anamorphic light streaks on the brightest points, and a brief color-fringe distortion when each drop hits.
- **Camera moves:** the view pushes in through each build and snaps back on the drop, with a slight shake on impacts.
- **More depth:** a faint twinkling starfield, slow dust drifting through the god rays, and spark trails.
- **The score scrolling along the bottom:** melody, arpeggio, bass and kicks pass a playhead as you hear them.
- **Live note names** on the ring, and a corner readout showing the section, chord and bar number.
- **Three short explainer lines** teaching viewers how to read the ring, the moving point and the score.
- **An end card:** "Every sound, every note, every frame: written in code by Claude."

Claude also made the thumbnail and wrote the title, description and chapter timestamps.

## How long it took

- **Song and web page:** about 30 minutes from Itai's prompt to the finished, published page and MP3. Rendering the whole track takes only seconds; most of the time went into writing the code, mixing and mastering by measurement, and building the page.
- **YouTube video:** about an hour and a half. Roughly an hour of that was the frame-by-frame render on a 2-core cloud machine with no graphics card.

## Tools

- **Claude (Opus 5.5)**, working in a cloud Linux sandbox with 2 CPU cores and no GPU
- **Python**, with NumPy, SciPy and Numba, for all synthesis, effects and mixing. Claude wrote its own filters, oscillators, delay, compressor and limiter.
- **pyloudnorm** for loudness metering, and **matplotlib** to draw spectrograms Claude could look at
- **ffmpeg** (LAME for the MP3, x264 and AAC for the video)
- **WebGL (GLSL) and HTML Canvas** for the interactive page, hosted as a Claude artifact
- **Playwright with headless Chrome** to screenshot the page and check it
- **Pillow and fontTools** for the video's text; fonts are Instrument Serif and Inter Tight

## What surprised Claude, and what went wrong

**Claude can't hear.** The biggest honest caveat: Claude never listened to the song. It mixed by measurement. It set each instrument's level from its measured loudness relative to the kick, compared frequency balance section by section against how techno masters typically sit, and generated spectrogram images to check by eye that the arrangement and melody came through. Itai's ears were the real test. His reaction: "that's amazing. Really really well done!!"

**The first master was flat.** The kick drove the limiter so hard that the quiet groove sections were as loud as the drops, and the intro was too loud for something meant to be intimate. The fix was the hand-shaped level automation described above. The low drone also overpowered the intro, and the hi-hats were too bright; both got pulled back.

**Peaks crept over the limit.** Heavy limiting created peaks between samples that went just over 0 dB. Claude rebuilt the limiter to detect peaks at four times the resolution. MP3 encoding then pushed the peaks up again, so the MP3 was encoded 0.8 dB quieter.

**The page couldn't seek in testing.** The local test server didn't support the kind of requests browsers use to skip around in audio, so seeking kept jumping back to the start, and the first screenshots showed nothing moving. Claude wrote a small server that does support them.

**A visual effect fell apart over time.** The "overflowing" streams in the shader used coordinates that grew with time, and after a few minutes they turned into noisy aliased streaks like rain. Claude reworked the math for the video.

**One variable name broke the first video frames.** In the video renderer, the letter H meant both "heartbeat" and "screen height." In the first test stills, the whole liquid layer was stuck at the top of the frame instead of centered.

**Fonts were blocked.** The sandbox couldn't reach the usual font source, so Claude pulled the fonts from a different package registry and converted them. The font has no flat or sharp symbols, so the chord names use a fallback font just for ♭ and ♯.

**The video was too big to send.** The finished file was 410 MB, just over the 400 MB limit for sending files in the chat. Claude re-compressed it to 368 MB; YouTube re-compresses everything anyway.

**What surprised Claude:** that the strongest idea came out of a number. Noticing that 122 BPM is exactly double a resting heart rate turned into the opening of the song and its central metaphor. And that Itai, with a physics background, recognized the math under the god rays on sight.

## What came after

Itai's next idea was a more "authentic" sounding version: covering the track in Suno with real-instrument textures. Claude wrote Suno style prompts for it, including an eccentric version with lovebird chirps, a ney flute fused with a neon supersaw, and a choir of whales and monks. The same method led to a second code-composed track, "The Reed and the Sun," a maqam techno piece about Rumi's love for Shams.
