#!/bin/sh
# run2.sh <adf> <outprefix> <n> <interval> [display] : rechts + Feuer halten, alle 0.7 s springen, n Bilder
ADF=$1; OUT=$2; N=$3; IV=$4; D=${5:-89}
export DISPLAY=:$D
Xvfb :$D -screen 0 1024x768x24 >/dev/null 2>&1 &
XP=$!; sleep 1
HOME=/tmp/fsuaehome$D fs-uae --amiga_model=A1200 --chip_memory=2048 --fast_memory=0 --floppy_drive_0="$ADF" --kickstart_file=/home/claude/kick.rom \
  --floppy_drive_speed=0 --fullscreen=0 --window_width=960 --window_height=768 --audio_driver=null \
  --joystick_port_1=keyboard --initial_input_grab=0 --automatic_input_grab=0 --zoom=full $EXTRA >/tmp/fsuae$D.log 2>&1 &
FP=$!; sleep 18
WID=$(xdotool search --name "FS-UAE" | head -1)
xdotool windowactivate --sync "$WID" 2>/dev/null; xdotool windowfocus "$WID" 2>/dev/null
xdotool keydown Right keydown Control_R
(
 while :; do xdotool keydown Up; sleep 0.35; xdotool keyup Up; sleep 0.45; done
) &
JP=$!
i=0; while [ $i -lt "$N" ]; do sleep "$IV"; import -window root "${OUT}_$i.png"; i=$((i+1)); done
kill $JP; xdotool keyup Right keyup Control_R
kill $FP; sleep 0.5; kill -9 $FP 2>/dev/null; kill $XP
