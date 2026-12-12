#!/bin/sh
# Baut The Lost Hero: Daten, Programm, ADF (+ Testfassungen)
set -e
cd "$(dirname "$0")"
[ "$1" = "nogen" ] || [ "$1" = "test" ] || { rm -f build/data/L*.dat build/data2/L*.dat build/data3/L*.dat build/data4/L*.dat build/data5/L*.dat; python3 -W ignore gen.py; python3 icons.py >/dev/null; }   # 0.102: alte Leveldateien weg (Abschnitte wandern zwischen Disketten)
# 0.144: alle Musikstuecke sind gespielte Songs (tracker/songs.py) und entstehen in gen.py
rm -f build/data2/M0.dat build/data2/M3.dat build/data2/M5.dat build/data/M4.dat   # 0.97: Lauf-Level ohne Musik

VASM="tools/vasmm68k_mot -Fhunkexe -kick1hunks -nosym -quiet -m68020 -opt-allbra"
printf 'LostHero\n' > build/startup-sequence
# 0.109: Starter (schliesst die Workbench, raeumt Speicher frei, laedt LostHero.bin, meldet zu wenig Speicher)
$VASM -o build/launch launch.s
mk() {   # mk <name> <adf> [Schalter...]
	# Spieldiskette 1: Programm, Icons, data/ (Titel, Intro, erste Level).
	# Testdisketten fuer Fluglevel und Outro bekommen zusaetzlich data2/ (ohne die Intro-Bilder, sonst zu voll).
	n=$1; adf=$2; shift 2
	test_=0
	# Testdisketten: ohne Musikdateien (passen nicht mit allem anderen auf eine Diskette)
	if [ $# -gt 0 ]; then test_=1; set -- "$@" -DNOSAMPLES=1; fi
	$VASM "$@" -o "build/$n" main.s
	rm -f "build/$adf"
	xdftool "build/$adf" create + format "LostHero" ffs + makedir s + write build/launch LostHero + write "build/$n" LostHero.bin + boot install >/dev/null
	xdftool "build/$adf" write build/startup-sequence s/startup-sequence
	xdftool "build/$adf" makedir data >/dev/null
	if [ $test_ = 0 ]; then
		for f in build/data/*.dat; do xdftool "build/$adf" write "$f" "data/$(basename "$f")" >/dev/null; done
	else
		# 0.102: Testdisketten: Grafik + nur die Leveldatei des Start-Abschnitts und (wenn Platz) des naechsten
		# (Reihenfolge in build/levelfiles.txt aus gen.py; STARTLEVEL zaehlt Abschnitte: 0 = 1-1, 1 = 1-2, ...)
		sl=$(printf '%s\n' "$@" | sed -n 's/^-DSTARTLEVEL=//p')
		sl=${sl:-0}
		case "$*" in *STARTLEVEL=*|*BOSSTEST*|*QUICKBOSS*) ;; *)
			for f in build/data/title.dat build/data/presents.dat build/data/logocard.dat; do
				xdftool "build/$adf" write "$f" "data/$(basename "$f")" >/dev/null
			done
			# 0.119: das Intro liegt jetzt in data2/ (Diskette 1 war voll)
			xdftool "build/$adf" makedir data2 >/dev/null 2>&1 || true
			for f in build/data2/intro*.dat; do
				xdftool "build/$adf" write "$f" "data2/$(basename "$f")" >/dev/null
			done ;;
		esac
		xdftool "build/$adf" write build/data/gfx.dat data/gfx.dat >/dev/null
		i=0
		for lf in $(cat build/levelfiles.txt); do
			if [ $i = "$sl" ] || [ $i = $((sl + 1)) ]; then
				d=$(dirname "$lf")
				xdftool "build/$adf" makedir "$d" >/dev/null 2>&1 || true
				xdftool "build/$adf" write "build/$lf" "$lf" >/dev/null 2>&1 || [ $i != "$sl" ] || exit 1
			fi
			i=$((i + 1))
		done
	fi
	# Workbench: Icons, Festplatten-Installation, Anleitung (0.104: nur auf der Spieldiskette - Testdisketten sind voll)
	if [ $test_ = 0 ]; then
		for f in Disk.info LostHero.info Install-HD.info; do	# 0.101: Drawer.info, 0.115: ReadMe auf Diskette 2 (Platz)
			xdftool "build/$adf" write "build/icons/$f" "$f" >/dev/null
		done
		xdftool "build/$adf" write amiga/Install-HD Install-HD >/dev/null
	fi
}

mk2() {  # Spieldiskette 2: weitere Level, Outro, Abspann
	rm -f build/TheLostHero-Disk2.adf
	xdftool build/TheLostHero-Disk2.adf create + format "LostHero2" ffs >/dev/null
	xdftool build/TheLostHero-Disk2.adf makedir data2 >/dev/null
	for f in build/data2/*.dat; do xdftool build/TheLostHero-Disk2.adf write "$f" "data2/$(basename "$f")" >/dev/null; done
	xdftool build/TheLostHero-Disk2.adf write build/icons/Disk2.info Disk.info >/dev/null
	xdftool build/TheLostHero-Disk2.adf write build/icons/Drawer.info Drawer.info >/dev/null	# 0.101: fuer Install-HD
	xdftool build/TheLostHero-Disk2.adf write amiga/ReadMe ReadMe >/dev/null	# 0.115: Anleitung auf Diskette 2 (Diskette 1 voll)
	xdftool build/TheLostHero-Disk2.adf write build/icons/ReadMe.info ReadMe.info >/dev/null
}
mk3() {  # Spieldiskette 3 (seit 0.59): Stage 5 und ihre Musik
	rm -f build/TheLostHero-Disk3.adf
	xdftool build/TheLostHero-Disk3.adf create + format "LostHero3" ffs >/dev/null
	xdftool build/TheLostHero-Disk3.adf makedir data3 >/dev/null
	for f in build/data3/*.dat; do xdftool build/TheLostHero-Disk3.adf write "$f" "data3/$(basename "$f")" >/dev/null; done
	xdftool build/TheLostHero-Disk3.adf write build/icons/Disk3.info Disk.info >/dev/null
}
# 0.102: einzelne Testdiskette: sh build.sh test NAME ADF [Schalter...]
if [ "$1" = "test" ]; then shift; mk "$@"; exit 0; fi
mk4() {  # 0.102: Spieldiskette 4: die zweiten Abschnitte (1-2, 2-2, 3-2)
	rm -f build/TheLostHero-Disk4.adf
	xdftool build/TheLostHero-Disk4.adf create + format "LostHero4" ffs >/dev/null
	xdftool build/TheLostHero-Disk4.adf makedir data4 >/dev/null
	for f in build/data4/*.dat; do xdftool build/TheLostHero-Disk4.adf write "$f" "data4/$(basename "$f")" >/dev/null; done
	xdftool build/TheLostHero-Disk4.adf write build/icons/Disk4.info Disk.info >/dev/null
}
mk5() {  # 0.131: Spieldiskette 5: 7-1 The Spire, 7-2 Nexus Core (Endboss), Uebergangsbild, Outro, Abspann, Outro-Musik
	rm -f build/TheLostHero-Disk5.adf
	xdftool build/TheLostHero-Disk5.adf create + format "LostHero5" ffs >/dev/null
	xdftool build/TheLostHero-Disk5.adf makedir data5 >/dev/null
	for f in build/data5/*.dat; do xdftool build/TheLostHero-Disk5.adf write "$f" "data5/$(basename "$f")" >/dev/null; done
	xdftool build/TheLostHero-Disk5.adf write build/icons/Disk5.info Disk.info >/dev/null
}
mk lostero TheLostHero.adf
python3 tools/memcheck.py build/lostero
mk2
mk3
mk4
mk5
ls -la build/lostero build/TheLostHero.adf build/TheLostHero-Disk2.adf build/TheLostHero-Disk3.adf build/TheLostHero-Disk4.adf build/TheLostHero-Disk5.adf
# Festplatten-Fassung: fertige Schublade TheLostHero (+ .info) als LHA- und ZIP-Archiv
rm -rf build/hd && mkdir -p build/hd/TheLostHero/data
cp build/launch build/hd/TheLostHero/LostHero
cp build/lostero build/hd/TheLostHero/LostHero.bin
cp build/icons/LostHero.info build/icons/ReadMe.info amiga/ReadMe build/hd/TheLostHero/
cp build/icons/Drawer.info build/hd/TheLostHero.info
cp build/data/*.dat build/hd/TheLostHero/data/
mkdir -p build/hd/TheLostHero/data2 && cp build/data2/*.dat build/hd/TheLostHero/data2/
mkdir -p build/hd/TheLostHero/data3 && cp build/data3/*.dat build/hd/TheLostHero/data3/
mkdir -p build/hd/TheLostHero/data4 && cp build/data4/*.dat build/hd/TheLostHero/data4/
mkdir -p build/hd/TheLostHero/data5 && cp build/data5/*.dat build/hd/TheLostHero/data5/
rm -f build/TheLostHero-HD.lha build/TheLostHero-HD.zip
(cd build/hd && zip -qr ../TheLostHero-HD.zip TheLostHero TheLostHero.info)
# LHA nur, wenn ein Packer da ist (lhasa kann nur entpacken)
if lha --help 2>&1 | grep -q -- '-a'; then (cd build/hd && lha -aq ../TheLostHero-HD.lha TheLostHero TheLostHero.info); else echo "Hinweis: kein LHA-Packer, nur ZIP erzeugt"; fi
# 0.160: CD32-Fassung - eigenes Programm (Musik von der CD, Pad-Texte), Spielordner fuer tools/cd32/mkcd.sh
$VASM -DCD32=1 -o build/lostero_cd32 main.s
python3 tools/memcheck.py build/lostero_cd32
rm -rf build/cd32/TheLostHero && mkdir -p build/cd32/TheLostHero
cp -R build/hd/TheLostHero/. build/cd32/TheLostHero/
rm -f build/cd32/TheLostHero/ReadMe build/cd32/TheLostHero/ReadMe.info
cp build/lostero_cd32 build/cd32/TheLostHero/LostHero.bin
cp build/cd32/credits.dat build/cd32/TheLostHero/data5/credits.dat
mk lostero_demo demo.adf -DDEMO=1
mk lostero_boss boss.adf -DDEMO=1 -DBOSSTEST=1 -DSTARTLEVEL=1
mk lostero_demo2 demo2.adf -DDEMO=1 -DSTARTLEVEL=6
mk lostero_boss2 boss2.adf -DDEMO=1 -DBOSSTEST=1 -DSTARTLEVEL=6
mk lostero_tour tour.adf -DTOUR=1
mk lostero_death death.adf -DDEMO=1 -DDEATHTEST=1
mk lostero_wave wave.adf -DDEMO=1 -DTESTWAVE=1
mk lostero_las las.adf -DDEMO=1 -DTESTLASER=1
mk lostero_bnc bnc.adf -DDEMO=1 -DTESTBNC=1
mk lostero_p1 perf1.adf -DDEMO=1 -DPERF=1
mk lostero_p2 perf2.adf -DDEMO=1 -DPERF=1 -DSTARTLEVEL=6
mk lostero_demo3 demo3.adf -DDEMO=1 -DSTARTLEVEL=2
mk lostero_boss3 boss3.adf -DDEMO=1 -DBOSSTEST=1 -DSTARTLEVEL=3
mk lostero_p3 perf3.adf -DDEMO=1 -DPERF=1 -DSTARTLEVEL=2
mk lostero_p5 perf5.adf -DDEMO=1 -DPERF=1 -DSTARTLEVEL=7 -DGOD=1
mk lostero_q1 prof1.adf -DDEMO=1 -DPERF=1 -DPROF2=1
mk lostero_q2 prof2.adf -DDEMO=1 -DPERF=1 -DPROF2=1 -DSTARTLEVEL=6 -DGOD=1
mk lostero_q3 prof3.adf -DDEMO=1 -DPERF=1 -DPROF2=1 -DPROF3=1
mk lostero_q4 prof4.adf -DDEMO=1 -DPERF=1 -DPROF2=1 -DPROF3=1 -DSTARTLEVEL=6 -DGOD=1
mk lostero_q5 prof5.adf -DDEMO=1 -DPERF=1 -DPROF2=1 -DPROF3=1 -DPROF4=1
mk lostero_q6 prof6.adf -DDEMO=1 -DPERF=1 -DPROF2=1 -DPROF3=1 -DPROF4=1 -DSTARTLEVEL=6 -DGOD=1
mk lostero_go gameover.adf -DDEATHTEST=1
mk lostero_outro outro.adf -DBOSSTEST=1 -DQUICKBOSS=1 -DNOFRONT=1 -DSTARTLEVEL=7
mk lostero_bomb bomb.adf -DDEMO=1 -DTESTBOMB=1
mk lostero_demo4 demo4.adf -DDEMO=1 -DSTARTLEVEL=4
mk lostero_boss4 boss4.adf -DDEMO=1 -DBOSSTEST=1 -DSTARTLEVEL=5
mk lostero_demo5 demo5.adf -DDEMO=1 -DSTARTLEVEL=7
mk lostero_boss5 boss5.adf -DDEMO=1 -DBOSSTEST=1 -DSTARTLEVEL=7
mk lostero_god2 god2.adf -DDEMO=1 -DGOD=1 -DSTARTLEVEL=6
mk lostero_god5 god5.adf -DDEMO=1 -DGOD=1 -DSTARTLEVEL=7
mk lostero_mis mis.adf -DDEMO=1 -DGOD=1 -DTESTMIS=1
mk lostero_mis2 mis2.adf -DDEMO=1 -DGOD=1 -DTESTMIS=1 -DSTARTLEVEL=6
echo "Bau fertig"
