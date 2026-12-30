#!/bin/bash
# Fetches Space Grotesk and JetBrains Mono (SIL Open Font License) from their GitHub repositories
# into film/fonts/ (the film's titles) and viz/fonts/ (the spiral video). Needs curl.
set -e
cd "$(dirname "$0")"
SG=https://raw.githubusercontent.com/floriankarsten/space-grotesk/master/fonts/ttf/static
JB=https://raw.githubusercontent.com/JetBrains/JetBrainsMono/master/fonts/ttf
for d in film/fonts viz/fonts; do
  mkdir -p $d
  for w in Light Medium Bold; do curl -fsSL -o $d/SpaceGrotesk-$w.ttf $SG/SpaceGrotesk-$w.ttf; done
  curl -fsSL -o $d/JetBrainsMono-Regular.ttf $JB/JetBrainsMono-Regular.ttf
done
ls film/fonts
