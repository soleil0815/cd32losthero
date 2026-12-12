#!/bin/sh
# 0.100 Leistungs-Budget (soleil0815: "das muss sauber laufen"): spielt die schlimmsten Stellen im zyklusgenauen
# Emulator unter Last (STRESS) und liest die verlorenen Bilder je 10 s aus dem HUD (PERF). Das erste Fenster
# (Laden des Levels) zaehlt nicht. Ausgabe je Stelle; Rueckgabewert 1, wenn irgendwo ein Bild verloren geht.
# Aufruf: sh tools/perfcheck.sh   (nach sh build.sh); nur einzelne Stellen: ONLY="name name" sh tools/perfcheck.sh
cd "$(dirname "$0")/.." || exit 1
fail=0
n=0
run() {
	name=$1; base=$2; shift 2
	case " ${ONLY:-$name} " in *" $name "*) ;; *) return 0 ;; esac
	sh build.sh test "lostero_pc_$name" "pc_$name.adf" -DDEMO=1 -DGOD=1 -DPERF=1 -DSTRESS=1 "$@" >/dev/null 2>&1
	n=$((n + 1))
	rm -f /tmp/v/pc_"$name"_*.png
	DSP=$((${DSPBASE:-70} + n)) sh tools/dtest.sh "build/pc_$name.adf" "/tmp/v/pc_$name" 4 10 46 >/dev/null 2>&1
	worst=0
	for p in /tmp/v/pc_"$name"_[123].png; do	# 0.101: erstes Fenster = Levelstart (Sprung der Kamera)
		v=$(python3 tools/hudnum.py "$p" | awk '{print substr($2,1,2)+0}')
		[ "$v" -gt "$worst" ] && worst=$v
	done
	echo "$name${MAC:+ (Mac)}: $worst verlorene Bilder je 10 s (schlimmstes Fenster)"
	[ "$worst" -gt 0 ] && fail=1
}
# 0.102: STARTLEVEL zaehlt Abschnitte (0 = 1-1, 1 = 1-2, 2 = 2-1, 3 = 2-2, 4 = 3-1, 5 = 3-2, 6 = 4, 7 = 5)
run hoehle_hinterhalt x -DTESTSEQ=1 -DTESTIDLE=1 -DSTARTLEVEL=0 -DWARPX=1290 -DWARPY=520
run hoehle_saeure x -DTESTSEQ=1 -DTESTWALK=1 -DSTARTLEVEL=1 -DWARPX=1900 -DWARPY=272	# 0.103: Becken statt Flut
run giesserei_feuerwand x -DTESTSEQ=1 -DTESTIDLE=1 -DTESTWALL=1 -DSTARTLEVEL=3 -DWARPX=2400 -DWARPY=860
run hoehle_feuerwand x -DTESTSEQ=1 -DTESTIDLE=1 -DTESTWALL=1 -DSTARTLEVEL=1 -DWARPX=1800 -DWARPY=860
run giesserei_lava x -DTESTSEQ=1 -DTESTWALK=1 -DSTARTLEVEL=3 -DWARPX=1490 -DWARPY=752
run labor_stromausfall x -DTESTSEQ=1 -DTESTWALK=1 -DSTARTLEVEL=4 -DWARPX=3500 -DWARPY=150
run labor_drohnen1 x -DTESTSEQ=1 -DTESTARC2=1 -DSTARTLEVEL=4 -DWARPX=2150 -DWARPY=560
run labor_drohnen2 x -DTESTSEQ=1 -DTESTIDLE=1 -DSTARTLEVEL=4 -DWARPX=4440 -DWARPY=560
run labor_wasser x -DTESTSEQ=1 -DTESTWALK=1 -DSTARTLEVEL=5 -DWARPX=850 -DWARPY=400
# 0.103 (soleil0815: "Einbrueche, wo mehrere Gegner auftauchen"): jeder Hinterhalt jedes Abschnitts
run giesserei_hinterhalt1 x -DTESTSEQ=1 -DTESTIDLE=1 -DSTARTLEVEL=2 -DWARPX=2050 -DWARPY=784
run giesserei_hinterhalt2 x -DTESTSEQ=1 -DTESTIDLE=1 -DSTARTLEVEL=3 -DWARPX=1090 -DWARPY=848
run labor_hinterhalt1 x -DTESTSEQ=1 -DTESTIDLE=1 -DSTARTLEVEL=4 -DWARPX=1630 -DWARPY=944
run labor_hinterhalt2 x -DTESTSEQ=1 -DTESTIDLE=1 -DSTARTLEVEL=4 -DWARPX=3390 -DWARPY=176
run labor_hinterhalt3 x -DTESTSEQ=1 -DTESTIDLE=1 -DSTARTLEVEL=5 -DWARPX=1380 -DWARPY=176
run labor_hinterhalt4 x -DTESTSEQ=1 -DTESTIDLE=1 -DSTARTLEVEL=5 -DWARPX=2720 -DWARPY=336
run hoehle_halle x -DTESTSEQ=1 -DTESTWALK=1 -DSTARTLEVEL=1 -DWARPX=700 -DWARPY=560
run boss_skorpion x -DBOSSTEST=1 -DSTARTLEVEL=1
# 0.106 (soleil0815: "Ruckler auch in Level 3"): zusaetzlich jede volle Stelle, die der Bau selbst findet
# (build/perf_n<Level>.txt: dichteste Bildschirme und jeder Hinterhalt) - Abschnitt nach STARTLEVEL
for f in build/perf_n*.txt; do
	[ -f "$f" ] || continue
	lv=$(basename "$f" .txt | sed 's/perf_n//')
	case $lv in 1) sl=0 ;; 6) sl=1 ;; 3) sl=2 ;; 7) sl=3 ;; 4) sl=4 ;; 8) sl=5 ;; *) continue ;; esac
	while read -r nm wx wy cnt; do
		[ -n "$nm" ] || continue
		# 0.108: Hinterhalt auch im Laufen (cnt -2), Laserzaun (cnt -3) laufend hinein
		case $cnt in -2|-3) md=-DTESTWALK=1 ;; *) md=-DTESTIDLE=1 ;; esac
		run "$nm" x -DTESTSEQ=1 $md -DSTARTLEVEL=$sl -DWARPX=$wx -DWARPY=$wy
	done < "$f"
done
exit $fail
