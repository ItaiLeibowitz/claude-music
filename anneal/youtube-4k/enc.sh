#!/bin/bash
# enc.sh START COUNT OUT : encode a run of frames to 4K H.264 (video only)
nice -n 10 ffmpeg -y -loglevel error -stats -framerate 30 -start_number $1 -i frames/f%05d.jpg -frames:v $2 \
  -vf "scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p" \
  -c:v libx264 -preset veryfast -crf 18 -maxrate 40M -bufsize 80M -g 30 -bf 2 -profile:v high -level 5.2 \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -an $3
