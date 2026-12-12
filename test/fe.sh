#!/bin/sh
# fe.sh <adf> <kick> <out.mp4> <seconds> <display> <script> : wie rec.sh, spielt dabei Tasten (xdotool)
# Skript: Zeilen "warte_s taste dauer_s" (taste z.B. Control_R, Right, space)
ADF=$1; KICK=$2; OUT=$3; SEC=$4; D=$5; SCR=$6
export DISPLAY=:$D
Xvfb :$D -screen 0 1024x768x24 >/dev/null 2>&1 &
XP=$!
sleep 1
HOME=/tmp/fsuaehome$D fs-uae --amiga_model=A1200 --floppy_drive_0="$ADF" --kickstart_file="$KICK" \
  --fullscreen=0 --window_width=960 --window_height=768 --audio_driver=null \
  --joystick_port_1=keyboard --initial_input_grab=0 --automatic_input_grab=0 --zoom=full >/tmp/fsuae$D.log 2>&1 &
FP=$!
sleep 8
ffmpeg -loglevel error -y -f x11grab -framerate 25 -video_size 1024x768 -i :$D -t "$SEC" \
  -vf "crop=818:654:126:64" -c:v libx264 -preset veryfast -crf 22 -pix_fmt yuv420p "$OUT" &
FF=$!
WID=$(xdotool search --name "FS-UAE" | head -1)
xdotool windowactivate --sync "$WID" 2>/dev/null; xdotool windowfocus "$WID" 2>/dev/null
while read -r w k d; do
	sleep "$w"
	[ "$k" = "-" ] && continue
	xdotool keydown "$k"; sleep "$d"; xdotool keyup "$k"
done < "$SCR"
wait $FF
kill $FP; sleep 0.5; kill -9 $FP 2>/dev/null; kill $XP
