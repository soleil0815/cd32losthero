#!/bin/sh
# rec.sh <adf> <kick> <out.mp4> <seconds> [display]
ADF=$1; KICK=$2; OUT=$3; SEC=$4; D=${5:-82}
export DISPLAY=:$D
Xvfb :$D -screen 0 1024x768x24 >/dev/null 2>&1 &
XP=$!
sleep 1
HOME=/tmp/fsuaehome$D fs-uae --amiga_model=A1200 --floppy_drive_0="$ADF" --kickstart_file="$KICK" \
  --fullscreen=0 --window_width=960 --window_height=768 --audio_driver=null \
  --initial_input_grab=0 --automatic_input_grab=0 --zoom=full >/tmp/fsuae$D.log 2>&1 &
FP=$!
sleep ${WAIT:-40}
ffmpeg -loglevel error -y -f x11grab -framerate 50 -video_size 1024x768 -i :$D -t "$SEC" \
  -vf "crop=818:654:126:64" -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p "$OUT"
kill $FP; sleep 0.5; kill -9 $FP 2>/dev/null; kill $XP
