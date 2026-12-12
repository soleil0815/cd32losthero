#!/bin/sh
# run.sh <adf> <seconds> <out.png> [kickstart]
ADF=$1; SEC=$2; OUT=$3; KICK=$4
export DISPLAY=:77
Xvfb :77 -screen 0 1024x768x24 >/dev/null 2>&1 &
XP=$!
sleep 1
KOPT=""
[ -n "$KICK" ] && KOPT="--kickstart_file=$KICK"
HOME=/tmp/fsuaehome fs-uae --amiga_model=A1200 --floppy_drive_0="$ADF" $KOPT \
  --fullscreen=0 --window_width=960 --window_height=768 --video_sync=0 --audio_driver=null \
  --initial_input_grab=0 --automatic_input_grab=0 --zoom=full --stretch=0 >/tmp/fsuae.log 2>&1 &
FP=$!
sleep "$SEC"
import -window root "$OUT" 2>/dev/null
kill $FP 2>/dev/null; sleep 0.5; kill -9 $FP 2>/dev/null
kill $XP 2>/dev/null
