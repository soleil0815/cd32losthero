#!/bin/sh
# 0.160 CD32-Fassung: CD-Abbild (CUE + BIN) aus dem Festplattenordner und soleil0815s Musik.
# mkcd.sh SPIELORDNER MP3ORDNER ZIEL
#   SPIELORDNER: Inhalt wie build/hd/TheLostHero (LostHero, LostHero.bin, data*)
#   MP3ORDNER:   Gemini-Stuecke (Namen siehe TRACKS unten)
#   ZIEL:        Ausgabeordner - TheLostHero.cue + TheLostHero-01.iso + TheLostHero-NN.bin (Audio)
set -e
G=$1; M=$2; Z=$3
[ -d "$G" ] && [ -d "$M" ] || { echo "Aufruf: mkcd.sh SPIELORDNER MP3ORDNER ZIEL"; exit 1; }
T=$(mktemp -d)
mkdir -p "$Z" "$T/cd/S"
cp -R "$G"/. "$T/cd/"
rm -f "$T/cd/ReadMe" "$T/cd/ReadMe.info"
# Ordnernamen in Grossbuchstaben: das CD32-Dateisystem findet Ordner nur so (data/... -> DATA; AmigaDOS
# unterscheidet beim Oeffnen nicht, Dateinamen bleiben wie sie sind)
for d in "$T"/cd/data*; do mv "$d" "$d.x"; mv "$d.x" "$(dirname "$d")/$(basename "$d" | tr a-z A-Z)"; done	# Symbol LostHero.info bleibt: Start am A1200 von der Workbench
printf 'LostHero\n' > "$T/cd/S/Startup-Sequence"	# (das CD32-Dateisystem findet S: nur in Grossbuchstaben; keine Ausgabe - sonst oeffnet sich ein Fenster und der Chip-RAM reicht nicht)
# Markendatei (2048 Bytes, von einer CD32-Scheibe; nicht Teil des Quellcodes): CD32TM=Pfad
# Ohne sie startet das CD32 die Scheibe nicht - am A1200 mit CD-Laufwerk (Start ueber das Symbol) laeuft sie trotzdem.
if [ -n "$CD32TM" ] && [ -f "$CD32TM" ]; then
	cp "$CD32TM" "$T/cd/CD32.TM"
else
	echo "WARNUNG: ohne CD32TM - die CD startet NICHT auf dem CD32 (nur A1200 mit CD-Laufwerk)"
fi
genisoimage -quiet -sysid CDTV -V THELOSTHERO -A "THE LOST HERO" -iso-level 2 -N -d -relaxed-filenames -allow-lowercase \
	-allow-multidot -no-iso-translate -o "$Z/TheLostHero-01.iso" "$T/cd"
[ -f "$T/cd/CD32.TM" ] && python3 "$(dirname "$0")/tmpatch.py" "$Z/TheLostHero-01.iso"
# (CD32-Start: Systemkennung CDTV im ISO-Kopf - so prueft es cdfs im Erweiterungs-ROM)
# Reihenfolge der Audiospuren = Spurnummer 2, 3, ... (muss zu cdtracks in cd32.s passen)
TRACKS="Ein_ferner_Lichtblick
Beneath_the_Iron_Shell
Descending_the_Iron_Halls Descent_into_the_Moonbase
Hydraulic_Overload
Titanium_Piston
Locked_Inside_Sector_Nine Beyond_The_Iron_Vault
The_Sunken_Hull Below_the_Pressure_Hull
Beyond_the_Known_Sector High_Gravity_Run
Crossing_the_Belt Gravity_Well_Breach Orbiting_Colony_Prime
Morning_Light_on_Ruined_Steel Crown_of_Morning_Stars
Sunrise_Over_Sector_Seven
March_on_the_Iron_Bastion Titan_s_Wake
Approaching_the_Last_Gate Orion_s_Final_Approach
Steel_Colossus Stahl_gegen_Maschine Against_The_Burning_Horizon
Beneath_The_Midnight_Water"
# 0.160b (soleil0815: "Intro etwas ruhiger, als Abspann den Track, den ich fuers Intro wollte - der geht richtig
# vorwaerts"): Vorspann/Titel = Ein ferner Lichtblick (ruhigstes Stueck), Abspann = Against The Burning Horizon.
# 0.161 (soleil0815: "mehr Tracks pro Abschnitt", "thematisch passend"): je Zeile ein Abschnitt (1-1 ... 7-2), die
# Zuordnung steht in cdltab (cd32.s) - Spur 2 Titel, 3-25 Abschnitte (24/25 = Steel Colossus/Stahl gegen Maschine in 2-1/2-2), 26 Abspann, 27 Beneath The Midnight Water (6-2, hinten angehaengt - die anderen Nummern bleiben).
{
	echo 'FILE "TheLostHero-01.iso" BINARY'
	echo '  TRACK 01 MODE1/2048'
	echo '    INDEX 01 00:00:00'
} > "$Z/TheLostHero.cue"
n=2
for t in $TRACKS; do
	f="$Z/TheLostHero-$(printf '%02d' $n).bin"
	# 0.161 (soleil0815: "Musik zu laut, die Effekte gehen unter" - fest so leise, dass man die Effekte gut hoert):
	# gemessen in FS-UAE (CD32, 1-1, Dauerfeuer) war die Musik 9 dB lauter als die Effekte -> 10 dB leiser (-26 LUFS); 0.162b (soleil0815: "ein bisschen lauter") -22 LUFS, dann ("ein bisschen leiser") -24 LUFS
	# 0.164 (soleil0815: "manchmal hoeren die Lieder so abrupt auf - ausfaden und der naechste leicht einfaden, bei allen
	# Titeln"): jedes Stueck 2 s weich ein, die letzten 6 s weich aus (fest im Abbild - gilt auf CD32 und A1200)
	du=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$M/$t.mp3")
	fo=$(awk -v d="$du" 'BEGIN { s = d - 6; if (s < 0) s = 0; printf "%.2f", s }')
	# 0.164e (soleil0815: "da blendet nichts ein"): gemessen fehlte beim Abspielen die erste gute Sekunde - die 2 s
	# Einblenden waren damit kaum zu hoeren. Jetzt 1,5 s Stille vorn, dann 4 s gleichmaessig ein; aus 8 s.
	fo=$(awk -v d="$du" 'BEGIN { s = d + 1.5 - 8; if (s < 0) s = 0; printf "%.2f", s }')
	ffmpeg -v error -nostdin -y -i "$M/$t.mp3" -af "loudnorm=I=-24:TP=-9:LRA=11,adelay=1500|1500,afade=t=in:st=1.5:d=4:curve=tri,afade=t=out:st=$fo:d=8:curve=tri" -ar 44100 -ac 2 -f s16le "$T/a.raw"
	sz=$(wc -c < "$T/a.raw"); pad=$(( (2352 - sz % 2352) % 2352 ))
	head -c $pad /dev/zero >> "$T/a.raw"
	mv "$T/a.raw" "$f"
	{
		echo "FILE \"$(basename "$f")\" BINARY"
		echo "  TRACK $(printf '%02d' $n) AUDIO"
		echo '    PREGAP 00:02:00'
		echo '    INDEX 01 00:00:00'
	} >> "$Z/TheLostHero.cue"
	n=$((n + 1))
done
rm -rf "$T"
# 0.161: passt alles auf einen Rohling? (80 min = 360000 Sektoren; 74 min = 333000)
sec=0
for f in "$Z"/TheLostHero-*.bin; do sec=$((sec + $(wc -c < "$f") / 2352)); done
sec=$((sec + ($(wc -c < "$Z/TheLostHero-01.iso") + 2047) / 2048))
sec=$((sec + (n - 2) * 150))
echo "CD-Laenge: $((sec / 4500)) min $(( (sec % 4500) / 75 )) s ($sec Sektoren)"
[ $sec -le 360000 ] || echo "WARNUNG: laenger als 80 Minuten - passt auf keinen Rohling"
echo "CD: $Z/TheLostHero.cue ($((n - 2)) Musikstuecke)"
