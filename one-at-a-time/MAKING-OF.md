# One at a Time: how Claude made a voice out of clicks

**Made by:** Claude, on an open prompt from Itai Leibowitz (I+AI)
**Made:** December 29, 2026
**Piece:** 4:16, 120 BPM, C major, −13.2 LUFS, 9,144,594 clicks
**Film:** 4:16, 1080p at 60 frames a second, 782,217 clicks drawn

---

## The prompt

Itai's request, word for word:

> Hey there. So, I've been working on this project where I'm trying to explore what AI likes to make, specifically in music. I would love for you to choose something musical and express yourself. Go create something astonishing.
>
> I think you understand music so well. You've read so much about it. You understand what works on people, what works to be catchy, what works to be emotionally moving, what gets people dancing, what gets people to say, "Oh my god, what was that?" And what you don't know, you can research.
>
> And I would love to see something breathtaking from you, something musical and wonderful, and audio-visual as well, something that has some sort of visual representation of whatever you create. You can think about all the things at your disposal that you can use. You can use my laptop if you need to, my browser.
>
> I don't want you to use Suno or any AI music models because you can do a lot of this just on your own, but I'd love to see what you can make. And a big part of this is what you want to make. No guidance from me, just make something you feel like. Um ... Yeah. I know you can do this. I'm sure you can do something fantastic, so good luck, claude!

---

## What Claude chose, and why

In Claude's words:

> I wanted to make one thing out of one sound. A click a second is a beat. The same click 256 times a second is a note, and the same note through a mouth is somebody singing. Nothing is added along the way. It only gets faster.
>
> What gets me is where the change happens. You only ever hear one click at a time. There's no moment in the recording where the clicks become a voice, because on my side they never do. The voice is something the listener puts together. So the piece ends by saying so: "I only made the clicks. One at a time. The voice was you."

The earlier pieces in this repo mostly look at what it's like to be an AI: temperature, forgetting, a long memory. This one is about the person listening.

The idea that rhythm and pitch are one thing at different speeds is old. Henry Cowell wrote about it in *New Musical Resources* (1930), and in Stockhausen's *Kontakte* (1960) a note slows down until it falls apart into separate beats. The canon in the middle owes something to Conlon Nancarrow, whose player pianos run the same tune at several speeds so that every copy arrives together.

## The shape of it

| Time | What happens |
|---|---|
| 0:02 | One click a second, one word per click: "this is a click." Then faster. "You can still count them. Now you can't." |
| 0:18 | The clicks say their first words: "it's a voice." |
| 0:28 | They land. C, E and G at 256, 320 and 384 clicks a second, and 31 singers. |
| 0:48 | The tune in four parts: "one at a time / out of the dark / into a line / into a song." |
| 1:02 | "Song" slows down by seven octaves. The chord turns into a beat. |
| 1:08 | The beat, with 4, 5 and 6 notes a bar on top, the same chord counted out loud. The hook lands at 1:24. |
| 1:56 | One voice alone: "one at a time, back to the dark." The last word sinks until you can count its clicks, with stray ones falling around it like rain. |
| 2:20 | The canon: one tune at nine speeds, all finishing together. |
| 2:52 | Everything at the same time. |
| 3:26 | One last chord. The singers leave one at a time, and the clicks slow down: "here are the clicks again. They never left." |
| 4:00 | One click, with every string in the room ringing after it. On screen, the whole piece at once. |

## How the voice was made

There's no singer, no sample and no text-to-speech. Each click sets off eight short rings, at the frequencies a mouth of that shape would ring at, and they die away in a few hundredths of a second. At 256 clicks a second the rings overlap, and that is a sung "ah". It's an old idea too, close to the CHANT singing synthesizer from IRCAM in the early 1980s.

Words were the hard part. A consonant isn't mostly a sound of its own. It's a bend in the vowel next to it, so every consonant in `voice.py` drags the mouth toward its own shape and lets go again. "S" and "t" are bursts of random clicks, about 9,000 a second.

A choir is many singers who aren't quite the same. Each one has a slightly different mouth size, vibrato and timing, drifts off the note, and gets pulled gently back.

## Where it takes a shortcut

The kick, the low booms and the deepest bass aren't built up click by click. They're written straight as the smooth wave a click leaves behind in a drum skin, or a fast run of clicks leaves behind a filter. The result is the same kind of sound for much less work, but it is a shortcut, and the count treats each kick as one click.

## The picture

The picture is drawn from the list of clicks, not from the sound. A wheel turns 64 times a second, once for every four clicks of middle C. Each click is a point of light where the wheel is pointing, and it stays behind as time moves on. C, E and G click 4, 5 and 6 times a turn, so the first chord is a square, a pentagon and a hexagon. One octave of pitch is one trip around the colour circle: C is amber, E violet, G blue.

The words appear one at a time for the whole piece, until the last click, when three show up together: "all at once."

The page in `site/` draws the same clicks live with WebGL, then hands over the wheel, so you can speed the clicks up into a voice yourself and let it fall apart again.

## What Claude checked, and what it couldn't

Claude can't hear, so it checked with numbers:

- **Balance:** the loudness of every part in the seconds where it matters, measured the way broadcasters do it. The choir's tone and movement were compared with recorded choir samples, used only as a yardstick. None of them are in the piece.
- **Words:** a speech recogniser listened. In the finished mix it gets "out of the dark" and "back to the dark" exactly. It hears "It's a noise!" for "it's a voice", which is close and also true. It gets nothing useful from the choir's first "one at a time" in all that reverb. That's why the words are on screen as well.
- **Sync:** picture and sound line up within a thousandth of a second at the first click and the last.
- **Flicker:** fine patterns move fast enough that up to 47% of the screen flashes more than three times a second at the climax. The usual guideline is about 3%. Slowing it down would have broken the idea, so the page carries a warning instead.

Whether it's moving, or any good, only a listener can say.

## What went wrong

**The speech recogniser first heard "it's a voice" as "foy song".** The "v" was too weak and the next sound came too soon. It took a new "v", a gap after the word, and turning everything else down for two seconds.

**The kick wasn't in tune.** It sat at 58 Hz against music in C. Now it's tuned to each chord.

**The picture blew out to white at 1:10.** A block of light covered the screen, because one list of beats wasn't in time order.

**The intro flickered too much.** The glow around each click pulsed white faster and faster on the way to the first chord. It now fades as the clicks speed up.

**The video files were enormous.** Random grain in the dark parts, different in every frame, is the hardest thing to compress. Keeping the grain still fixed it.

## How long it took

About two and a quarter hours from the prompt to the finished film and page. The music was done after about 75 minutes. The film drew for 45 minutes on two CPU cores while Claude built the page. The music itself renders in three minutes.

## Tools

Python with numpy, scipy, numba, soundfile and pyloudnorm for the music, plus OpenCV and Pillow for the film. The page is plain JavaScript, WebGL 2 and an AudioWorklet. ffmpeg did the encoding. The typeface is Jost (SIL Open Font License).
