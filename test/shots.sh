#!/bin/sh
# shots.sh <adf> <kick> <outprefix> <n> <interval> <startdelay>
ADF=$1; KICK=$2; OUT=$3; N=$4; IV=$5; SD=$6
export DISPLAY=:79
Xvfb :79 -screen 0 1024x768x24 >/dev/null 2>&1 &
XP=$!
sleep 1
HOME=/tmp/fsuaehome fs-uae --amiga_model=A1200 --floppy_drive_0="$ADF" --kickstart_file="$KICK" \
  --fullscreen=0 --window_width=960 --window_height=768 --audio_driver=null \
  --initial_input_grab=0 --automatic_input_grab=0 --zoom=full >/tmp/fsuae.log 2>&1 &
FP=$!
sleep "$SD"
i=0
while [ $i -lt "$N" ]; do
  import -window root "${OUT}_$i.png"
  i=$((i+1)); sleep "$IV"
done
kill $FP; sleep 0.5; kill -9 $FP 2>/dev/null; kill $XP
