#!/bin/bash
# frames -> H.264 (fade out last 20 frames) + audio mux.  Usage: assemble.sh preview|final [audio.wav]
Q=${1:-preview}; A=${2:-/home/user/kikorich/audio/mix/kikorich_mix_48k24.wav}
IN=/home/user/kikorich/render/$Q; OUT=/home/user/kikorich/render/kikorich_$Q.mp4
ffmpeg -v error -y -framerate 30 -i $IN/f_%04d.png -i "$A" \
  -vf "fade=t=out:st=59.33:d=0.67,format=yuv420p" -c:v libx264 -crf 18 -preset medium \
  -c:a aac -b:a 256k -af "afade=t=out:st=58.3:d=1.7" -t 62.5 -shortest $OUT && echo "$OUT"
