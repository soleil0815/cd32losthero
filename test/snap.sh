#!/bin/sh
# snap.sh <adf> <outprefix> <startdelay> <n> <interval> [display] : bootet, macht n Bilder (Spielbereich, 1:1-Ausschnitt)
ADF=$1; OUT=$2; SD=$3; N=$4; IV=$5; D=${6:-81}
KICK=${KICK:-/home/claude/kick.rom}
export DISPLAY=:$D
Xvfb :$D -screen 0 1024x768x24 >/dev/null 2>&1 &
XP=$!
sleep 1
HOME=/tmp/fsuaehome$D fs-uae --amiga_model=A1200 --chip_memory=2048 --fast_memory=0 --floppy_drive_0="$ADF" --kickstart_file="$KICK" \
  --floppy_drive_speed=0 --fullscreen=0 --window_width=960 --window_height=768 --audio_driver=null \
  --joystick_port_1=keyboard --initial_input_grab=0 --automatic_input_grab=0 --zoom=full >/tmp/fsuae$D.log 2>&1 &
FP=$!
sleep "$SD"
i=0
while [ $i -lt "$N" ]; do
  import -window root "${OUT}_$i.png"
  i=$((i+1)); sleep "$IV"
done
kill $FP; sleep 0.5; kill -9 $FP 2>/dev/null; kill $XP
