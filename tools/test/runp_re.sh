#!/bin/sh
# run.sh NAME LEVEL COL STANDROW "SEQ" "SHOT-WARTEZEITEN" [DEFINES]
T=$(cd "$(dirname "$0")" && pwd)
# deterministischer Lauf: Eingaben aus SEQ (Bilder ab Levelstart), Bildschirmfotos nach den Wartezeiten (s)
n=$1; lv=$2; c=$3; r=$4; sq=$5; sh_=$6; shift 6
cd /home/claude/lh
D=/tmp/v/rb/$n; rm -rf $D; mkdir -p $D
cp /tmp/v/rb/skyg/tseq.i $D/tseq.i
W=""
if [ "$c" != "0" ]; then W="-DWARPX=$((c*16-16)) -DWARPY=$(((r+1)*16-48))"; fi
tools/vasmm68k_mot -Fhunkexe -kick1hunks -nosym -quiet -m68020 -opt-allbra -I$D -DSTARTLEVEL=$lv -DALLABIL=1 -DTESTSEQ=1 -DTSEQF=1 $W "$@" -o $D/bin main.s || exit 1
cp build/TheLostHero.adf $D/d1.adf
xdftool $D/d1.adf delete LostHero.bin + write $D/bin LostHero.bin >/dev/null
q="wait ${PRE:-15}\ntap Return\n"; i=0
for t in $sh_; do q="${q}wait $t\nshot $(printf '%02d' $i)\n"; i=$((i+1)); done
printf "$q" > $D/seq
NP=${NP:-34} DSP=${DSP:-94} timeout 900 sh $T/seq5.sh $D/d1.adf $D/s $D/seq >/dev/null 2>&1
cd $D; python3 $T/sheet.py $D/sheet.png $(ls s_*.png | sort)
