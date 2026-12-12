#!/bin/sh
set -e
VASM="tools/vasmm68k_mot -Fhunkexe -kick1hunks -nosym -quiet -m68020 -opt-allbra"
mk() {   # mk <name> <adf> [Schalter...]
	# Spieldiskette 1: Programm, Icons, data/ (Titel, Intro, erste Level).
	# Testdisketten fuer Fluglevel und Outro bekommen zusaetzlich data2/ (ohne die Intro-Bilder, sonst zu voll).
	n=$1; adf=$2; shift 2
	test_=0
	# Testdisketten: ohne Musikdateien (passen nicht mit allem anderen auf eine Diskette)
	if [ $# -gt 0 ]; then test_=1; set -- "$@" -DNOSAMPLES=1; fi
	$VASM "$@" -o "build/$n" main.s
	rm -f "build/$adf"
	xdftool "build/$adf" create + format "LostHero" ffs + makedir s + write "build/$n" LostHero + boot install >/dev/null
	xdftool "build/$adf" write build/startup-sequence s/startup-sequence
	xdftool "build/$adf" makedir data >/dev/null
	need2=0
	case "$*" in *STARTLEVEL=*|*QUICKBOSS*|*BOSSTEST*) need2=1 ;; esac
	for f in build/data/*.dat; do
		b=$(basename "$f")
		if [ $need2 = 1 ]; then case "$b" in intro*|title*|presents*|logocard*) continue ;; esac; fi
		if [ $test_ = 1 ]; then case "$b" in M*) continue ;; esac; fi
		# 0.69: Testdisketten fuer spaetere Level brauchen Level 1 nicht (L1.dat ist mit der Gemini-Grafik gross)
		case "$*" in *STARTLEVEL=[1-9]*) case "$b" in L1.dat) continue ;; esac ;; esac
		xdftool "build/$adf" write "$f" "data/$b" >/dev/null
	done
	need3=0
	case "$*" in *STARTLEVEL=*|*QUICKBOSS*) need3=1 ;; esac
	if [ $need3 = 1 ]; then
		for d in data2 data3; do
			xdftool "build/$adf" makedir $d >/dev/null
			for f in build/$d/*.dat; do
				case "$(basename "$f")" in M*) continue ;; esac
				xdftool "build/$adf" write "$f" "$d/$(basename "$f")" >/dev/null
			done
		done
	fi
	# Workbench: Icons, Festplatten-Installation, Anleitung
	for f in Disk.info LostHero.info Drawer.info Install-HD.info ReadMe.info; do
		xdftool "build/$adf" write "build/icons/$f" "$f" >/dev/null
	done
	xdftool "build/$adf" write amiga/Install-HD Install-HD >/dev/null
	xdftool "build/$adf" write amiga/ReadMe ReadMe >/dev/null
}
mk lostero_qb qb.adf -DBOSSTEST=1 -DQUICKBOSS=1 -DGOD=1 -DNOFRONT=1
