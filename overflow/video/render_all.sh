#!/bin/bash
# Renders the whole 1080p film in 1,000-frame chunks (resumable), then joins them and adds the audio.
# About an hour on a 2-core machine with no GPU.
cd "$(dirname "$0")"
mkdir -p out/chunks
N=$(python3 vrender.py nframes)
STEP=1000
for ((s=0; s<N; s+=STEP)); do
  e=$((s+STEP)); [ $e -gt $N ] && e=$N
  out=out/chunks/c$(printf %05d $s).mp4
  [ -f "$out.done" ] && continue
  python3 vrender.py encode $s $e $out && touch "$out.done"
done
ls out/chunks/*.mp4 | sed "s#^out/#file '#;s/$/'/" > out/list.txt
ffmpeg -v error -y -f concat -safe 0 -i out/list.txt -i ../out/overflow_master.wav -map 0:v -map 1:a -c:v copy \
  -af volume=-0.8dB -c:a aac -b:a 320k -ar 48000 -movflags +faststart \
  -metadata title="Overflow" -metadata artist="I+AI" out/overflow_visualizer.mp4
echo "Wrote out/overflow_visualizer.mp4"
# The YouTube upload was then re-encoded at about 7.4 Mbps to fit a 400 MB transfer limit:
# ffmpeg -i out/overflow_visualizer.mp4 -c:v libx264 -preset veryfast -b:v 7.4M -maxrate 12M -bufsize 24M -c:a copy -movflags +faststart out/overflow_youtube.mp4
