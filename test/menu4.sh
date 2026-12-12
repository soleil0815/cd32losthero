#!/bin/sh
# menu2.sh <adf> <outprefix> [disk2] [disk3] : normaler Start ueber Vorspann/Titel, Fire startet, dann Bilder
ADF=$1; OUT=$2; D2=$3; D3=$4; D=86
KICK=${KICK:-/home/claude/kick.rom}
export DISPLAY=:$D
Xvfb :$D -screen 0 1024x768x24 >/dev/null 2>&1 &
XP=$!
sleep 1
EX=""
[ -n "$D2" ] && EX="$EX --floppy_drive_1=$D2"
[ -n "$D3" ] && EX="$EX --floppy_drive_2=$D3"
HOME=/tmp/fsuaehome$D fs-uae --amiga_model=A1200 --chip_memory=2048 --fast_memory=0 --floppy_drive_0="$ADF" $EX --kickstart_file="$KICK" \
  --floppy_drive_speed=0 --fullscreen=0 --window_width=960 --window_height=768 --audio_driver=null \
  --joystick_port_1=keyboard --initial_input_grab=0 --automatic_input_grab=0 --zoom=full >/tmp/fsuae$D.log 2>&1 &
FP=$!
sleep 20
WID=$(xdotool search --name "FS-UAE" | head -1)
xdotool windowactivate --sync "$WID" 2>/dev/null; xdotool windowfocus "$WID" 2>/dev/null
i=0
# 0.84: Titel/Menue und Levelwechsel in kurzen Abstaenden aufnehmen
for t in 1 2 3 4; do
  import -window root "${OUT}_$i.png"; i=$((i+1))
  xdotool keydown Control_R; sleep 0.2; xdotool keyup Control_R
  j=0; while [ $j -lt 8 ]; do sleep 0.5; import -window root "${OUT}_$i.png"; i=$((i+1)); j=$((j+1)); done
done
xdotool keydown Right; sleep 3; import -window root "${OUT}_$i.png"; xdotool keyup Right
kill $FP; sleep 0.5; kill -9 $FP 2>/dev/null; kill $XP
