#!/bin/sh
# menu.sh <adf> <kick> <outprefix> : bootet die normale Fassung, bedient das Startmenue per Tastatur
ADF=$1; KICK=$2; OUT=$3
export DISPLAY=:79
Xvfb :79 -screen 0 1024x768x24 >/dev/null 2>&1 &
XP=$!
sleep 1
HOME=/tmp/fsuaehome79 fs-uae --amiga_model=A1200 --floppy_drive_0="$ADF" --kickstart_file="$KICK" \
  --fullscreen=0 --window_width=960 --window_height=768 --audio_driver=null \
  --joystick_port_1=keyboard --initial_input_grab=0 --automatic_input_grab=0 \
  --zoom=full >/tmp/fsuae79.log 2>&1 &
FP=$!
sleep 44
WID=$(xdotool search --name "FS-UAE" | head -1)
xdotool windowactivate --sync "$WID" 2>/dev/null; xdotool windowfocus "$WID" 2>/dev/null
import -window root "${OUT}_0.png"
sleep 1.5; import -window root "${OUT}_1.png"
xdotool keydown Right; sleep 0.2; xdotool keyup Right; sleep 0.4; import -window root "${OUT}_2.png"
xdotool keydown Left; sleep 0.2; xdotool keyup Left; sleep 0.3
xdotool keydown Left; sleep 0.2; xdotool keyup Left; sleep 0.4; import -window root "${OUT}_3.png"
xdotool keydown Control_R; sleep 0.2; xdotool keyup Control_R; sleep 0.5; import -window root "${OUT}_4.png"
xdotool keydown Right; sleep 1.5; xdotool keydown Control_R; sleep 1.0; import -window root "${OUT}_5.png"
xdotool keyup Control_R; xdotool keyup Right
kill $FP; sleep 0.5; kill -9 $FP 2>/dev/null; kill $XP
