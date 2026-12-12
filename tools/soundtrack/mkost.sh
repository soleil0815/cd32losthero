#!/bin/sh
# 0.164 (soleil0815: "eine Soundtrack-CD zum Spiel, mit den Titeln, in normaler Lautstaerke, als Bonus - mit Cover"):
# Audio-CD (CUE + BIN, eine Datei je Titel, mit CD-Text) und MP3-Album aus soleil0815s Stuecken in Spielreihenfolge.
# Lautstaerke wie bei normalen Alben (-14 LUFS, Spitzen hoechstens -1 dBTP) - die Spiel-CD bleibt leiser (-24),
# damit man die Effekte hoert. Jedes Stueck blendet kurz ein und die letzten 6 s weich aus (abrupte Enden).
# Aufruf: mkost.sh MP3ORDNER ZIEL
set -e
M=$1; Z=$2
[ -d "$M" ] || { echo "Aufruf: mkost.sh MP3ORDNER ZIEL"; exit 1; }
mkdir -p "$Z/cd" "$Z/mp3"
L=$(dirname "$0")/titel.txt
CUE="$Z/cd/TheLostHero-Soundtrack.cue"
{
	echo 'PERFORMER "Soleil0815"'
	echo 'TITLE "The Lost Hero - Original Soundtrack"'
} > "$CUE"
: > "$Z/laengen.txt"
n=1
while IFS='|' read -r f t s; do
	[ -n "$f" ] || continue
	nn=$(printf '%02d' $n)
	du=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$M/$f.mp3")
	fo=$(awk -v d="$du" 'BEGIN { s = d - 6; if (s < 0) s = 0; printf "%.2f", s }')
	af="loudnorm=I=-14:TP=-1:LRA=11,afade=t=in:st=0:d=0.5:curve=qsin,afade=t=out:st=$fo:d=6:curve=qsin"
	b="$Z/cd/TheLostHero-Soundtrack-$nn.bin"
	ffmpeg -nostdin -v error -y -i "$M/$f.mp3" -af "$af" -ar 44100 -ac 2 -f s16le "$b"
	sz=$(wc -c < "$b"); pad=$(( (2352 - sz % 2352) % 2352 ))
	head -c $pad /dev/zero >> "$b"
	{
		echo "FILE \"$(basename "$b")\" BINARY"
		echo "  TRACK $nn AUDIO"
		echo "    TITLE \"$t\""
		echo '    PERFORMER "Soleil0815"'
		[ $n -gt 1 ] && echo '    PREGAP 00:02:00'
		echo '    INDEX 01 00:00:00'
	} >> "$CUE"
	ffmpeg -nostdin -v error -y -f s16le -ar 44100 -ac 2 -i "$b" -c:a libmp3lame -b:a 320k \
		-metadata title="$t" -metadata artist="Soleil0815" -metadata album="The Lost Hero - Original Soundtrack" \
		-metadata track="$n/26" -metadata comment="$s" -metadata date="2026" \
		"$Z/mp3/$nn $(printf '%s' "$t" | tr -d '/:?*"<>|' ).mp3"
	sec=$(( $(wc -c < "$b") / 176400 ))
	printf '%s|%s|%s|%d:%02d\n' "$nn" "$t" "$s" $((sec / 60)) $((sec % 60)) >> "$Z/laengen.txt"
	n=$((n + 1))
done < "$L"
tot=0; for b in "$Z"/cd/*.bin; do tot=$((tot + $(wc -c < "$b") / 2352)); done
tot=$((tot + (n - 2) * 150))
echo "Laenge: $((tot / 4500)) min $(( (tot % 4500) / 75 )) s"
[ $tot -le 360000 ] || echo "WARNUNG: laenger als 80 Minuten"
