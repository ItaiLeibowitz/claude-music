#!/bin/bash
# Long Context film: set up and render on the Mac's GPU.
#   ./run_mac.sh setup                      one-time: venv + moderngl, numpy, pillow, imageio-ffmpeg
#   ./run_mac.sh bench                      ms/frame for every world at 1080p
#   ./run_mac.sh render                     the whole film as 60 s segments in ./seg (resumable), in the background
#   ./run_mac.sh join /path/to/long_context.mp3 "/path/to/output.mp4"
set -e
cd "$(dirname "$0")"
PY=.venv/bin/python
ff() { command -v ffmpeg || $PY -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"; }
case "$1" in
  setup)
    python3 -m venv .venv
    .venv/bin/pip install -q --upgrade pip
    .venv/bin/pip install -q moderngl numpy pillow imageio-ffmpeg
    $PY -c "import moderngl; c = moderngl.create_standalone_context(require=330); print(c.info['GL_RENDERER'], c.info['GL_VERSION'])"
    echo "ffmpeg: $(ff)"; "$(ff)" -hide_banner -encoders 2>/dev/null | grep -E "videotoolbox|libx264" || true ;;
  bench)
    for t in 70 1150 1750 2040 2290 2700 2990 3260 3500 3780 3910 4060 4100 4400 4660 4930 5040; do
      echo -n "t=$t  "; $PY render.py bench $t --n 20 --w 1920 --h 1080 2>/dev/null | tail -1
    done ;;
  render)
    # 4K for YouTube:  W=3840 H=2160 ENC=hevc BR=20M SEG=seg4k ./run_mac.sh render
    ENC=${ENC:-x264}; BR=${BR:-12M}; CRF=${CRF:-18}; PRESET=${PRESET:-faster}; SEG=${SEG:-seg}
    nohup caffeinate -i $PY render.py segments $SEG --w ${W:-1920} --h ${H:-1080} --enc $ENC --br $BR --crf $CRF --preset $PRESET --ffmpeg "$(ff)" > render_$SEG.log 2>&1 &
    echo "rendering in the background, pid $!  (tail -f render_$SEG.log)" ;;
  join)
    # SEG=seg4k TAG=hvc1 ./run_mac.sh join music.mp3 out.mp4   (TAG=hvc1 for HEVC so QuickTime plays it)
    FF="$(ff)"; SEG=${SEG:-seg}; ls $SEG/seg[0-9][0-9][0-9].mp4 | sort | sed "s/^/file '$(pwd | sed 's/[\/&]/\\&/g')\//; s/$/'/" > $SEG/list.txt
    "$FF" -y -loglevel error -f concat -safe 0 -i $SEG/list.txt -i "$2" -map 0:v -map 1:a -c:v copy ${TAG:+-tag:v $TAG} -c:a aac -b:a 256k -shortest -movflags +faststart "$3"
    echo "wrote $3" ;;
  shrink)
    # a smaller copy for watching/sharing: ./run_mac.sh shrink in.mp4 out.mp4 [6M]
    "$(ff)" -y -loglevel error -i "$2" -c:v hevc_videotoolbox -b:v ${4:-6M} -profile:v main -tag:v hvc1 -c:a copy -movflags +faststart "$3"
    echo "wrote $3" ;;
esac
