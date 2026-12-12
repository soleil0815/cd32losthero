;=============================================================================
; THE LOST HERO - Hintergrundgeraeusche (0.87)
; soleil0815: "Musik an = Musik + Effekte, Musik aus = Hintergrundgeraeusche + Effekte - nie alles zusammen."
; Laeuft nur bei Musik aus, auf den Musikkanaelen: Kanal 2 = leise Schleife (Wind, Ofenbrummen),
; Kanal 3 = einzelne Geraeusche in zufaelligen Abstaenden (Tropfen, Grollen, Amboss, Dampf, Ketten).
; Die Klaenge kommen mit dem Level (atmobuf, gen.py/atmo.py). Kopf (Worte):
;   Schleifenlaenge, Periode, Lautstaerke, Anzahl n, dann je Geraeusch: Versatz, Laenge, Periode,
;   Lautstaerke, Mindestabstand, Zufallsspanne (Bilder) - Versatz/Laengen in Worten ab ATMO_DATA.
;=============================================================================
ATMO_DATA	equ	96		; 0.125: Samples beginnen 96 Bytes nach dem Kopf-Anfang

; Geraeusche starten (wenn das Level welche hat). Zerstoert d0-d1/a0.
atmo_start:
	clr.w	alecht			; 0.98b (soleil0815: "Alarm vom ersten Boss in Level 2"): nichts aus dem vorigen
	clr.w	alarmr3			; Level nachklingen lassen
	clr.w	sndalarm
	clr.w	alarmrel
	tst.w	atmook
	beq.s	.x
	ifd	CD32			; 0.161: CD-Musik laeuft - keine Geraeusche (nie alles zusammen)
	tst.w	cdok
	beq.s	.cdn
	tst.w	cdmute
	beq.s	.x
.cdn:
	endif
	tst.w	lmode			; 0.121: Fluglevel haben keine Geraeusche - in musbufA liegt dort die Musik
	bne.s	.x
	lea	atmobuf,a0
	tst.w	(a0)
	beq.s	.x
	lea	CUSTOM,a6
	move.w	#$000c,DMACON(a6)
	lea	ATMO_DATA(a0),a1
	move.l	a1,$c0(a6)		; Kanal 2: Schleife
	move.w	(a0),$c4(a6)
	move.w	2(a0),$c6(a6)
	move.w	4(a0),$c8(a6)
	move.l	#atmonull,$d0(a6)	; Kanal 3: still, bis das erste Geraeusch kommt
	move.w	#1,$d4(a6)
	move.w	#300,$d6(a6)
	clr.w	$d8(a6)
	bsr	wait2lines
	move.w	#$800c,DMACON(a6)
	move.w	#1,atmoon
	move.w	#60,atmot
	clr.w	atmorel
.x:	rts

; Geraeusche aus. Zerstoert nichts ausser den Kanaelen.
atmo_stop_i:
	tst.w	atmoon
	beq.s	.x
	clr.w	atmoon
	move.w	#$000c,$dff096
	clr.w	$dff0c8
	clr.w	$dff0d8
.x:	rts

; einmal je Bild (aus mus_tick): naechstes Einzelgeraeusch. Zerstoert d0-d1/a0-a1.
atmo_tick:
	tst.w	alarmrel		; 0.95: nach dem Alarm Kanal 2+3 auf Stille
	beq.s	.a0
	clr.w	alarmrel
	move.l	#atmonull,$dff0c0
	move.l	#atmonull,$dff0d0
	move.w	#1,$dff0c4
	move.w	#1,$dff0d4
.a0:	tst.w	alarmr3			; 0.97: verzoegertes Echo auf Kanal 3 nach einem Bild auf Stille
	beq.s	.a2
	clr.w	alarmr3
	move.l	#atmonull,$dff0d0
	move.w	#1,$dff0d4
.a2:	tst.w	alecht			; 0.97: Echo des Alarms (Hoehle: hallend) - Kanal 3 startet spaeter
	beq.s	.a3
	subq.w	#1,alecht
	bne.s	.a3
	move.w	#$0008,$dff096
	move.l	#musbufA+DC_ALARM,$dff0d0
	move.w	#DC_ALARMLEN,$dff0d4
	move.w	musbufA+DC_ALPER,$dff0d6
	move.w	alvole,$dff0d8		; 0.112: Echo (Boss 26, Hinterhalt 13)
	move.l	a6,-(sp)
	lea	CUSTOM,a6
	bsr	wait2lines
	move.l	(sp)+,a6
	move.w	#$8008,$dff096
	move.w	#1,alarmr3
.a3:	tst.w	sndalarm		; 0.95: soleil0815s Alarm vor dem Boss - Kanal 2+3 (mittig), auch ohne Geraeusche
	beq.s	.a1
	tst.w	lmode			; 0.121 (soleil0815: "im Fluglevel setzt die Musik aus, kommt halb wieder"): der
	beq.s	.a3g			; Hinterhalt-Alarm spielte im Flug Musikdaten auf den Musikkanaelen und schaltete
	clr.w	sndalarm		; sie danach stumm - im Flug gibt es keinen Alarm (das Alarm-Sample liegt nur in
	bra.s	.a1			; den Lauf-Leveln im Musikpuffer A)
.a3g:
	move.w	#60,alvol
	move.w	#26,alvole
	cmp.w	#2,sndalarm		; 0.112: 2 = Hinterhalt kuendigt sich an - leiser als vor dem Boss
	bne.s	.a3v
	move.w	#30,alvol
	move.w	#13,alvole
.a3v:	clr.w	sndalarm
	move.w	#$000c,$dff096
	move.l	#musbufA+DC_ALARM,$dff0c0
	move.l	#musbufA+DC_ALARM,$dff0d0
	move.w	#DC_ALARMLEN,$dff0c4
	move.w	#DC_ALARMLEN,$dff0d4
	move.w	musbufA+DC_ALPER,$dff0c6	; 0.97: Tonhoehe je Level (Giesserei tiefer, Labor hoeher)
	move.w	musbufA+DC_ALPER,$dff0d6
	move.w	alvol,$dff0c8
	move.w	alvol,$dff0d8
	move.w	#$000c,d0
	move.w	musbufA+DC_ALECHO,alecht
	beq.s	.a4
	clr.w	$dff0d8			; mit Echo: Kanal 3 erst spaeter
	move.w	#$0004,d0
.a4:	move.l	a6,-(sp)
	lea	CUSTOM,a6
	bsr	wait2lines
	move.l	(sp)+,a6
	or.w	#$8000,d0
	move.w	d0,$dff096
	move.w	#1,alarmrel
	move.w	#250,atmot
	rts
.a1:	tst.w	atmoon
	beq	.x
	tst.w	atmorel			; im Bild davor gestartet: Wiederholung auf Stille stellen
	beq.s	.t
	clr.w	atmorel
	move.l	#atmonull,$dff0d0
	move.w	#1,$dff0d4
	tst.w	atmorel2		; 0.94: Kanal 2 nach einem Stueck wieder auf die (stille) Schleife
	beq.s	.t0
	clr.w	atmorel2
	move.l	#atmobuf+ATMO_DATA,$dff0c0
	move.w	atmobuf,$dff0c4
.t0:
.t:	subq.w	#1,atmot
	bgt	.x
	lea	atmobuf,a0
	move.w	rnd,d0			; Zufall: naechstes Geraeusch
	mulu.w	#25173,d0
	add.w	#13849,d0
	move.w	d0,rnd
	moveq	#0,d1
	move.w	d0,d1
	lsr.w	#8,d1
	tst.w	6(a0)			; 0.126: Puffer wird gerade neu geladen (Anzahl 0) - nichts spielen, nie durch 0 teilen
	beq.s	.z
	divu.w	6(a0),d1
	swap	d1			; d1 = Nummer 0..n-1
	mulu.w	#12,d1
	lea	8(a0,d1.w),a1		; Eintrag
	move.w	#$0008,$dff096		; Kanal 3 neu starten
	moveq	#0,d1
	move.w	(a1),d1
	add.l	d1,d1
	lea	ATMO_DATA(a0,d1.l),a0
	move.l	a0,$dff0d0
	move.w	2(a1),$dff0d4
	move.w	4(a1),d1		; Tonhoehe leicht schwanken lassen
	and.w	#15,d0
	subq.w	#8,d0
	add.w	d0,d1
	move.w	d1,$dff0d6
	move.w	6(a1),$dff0d8
	move.w	8(a1),d0		; naechster Abstand
	move.w	rnd,d1
	and.l	#$7fff,d1
	tst.w	10(a1)
	beq.s	.z2
	divu.w	10(a1),d1
	swap	d1
	add.w	d1,d0
.z2:
	move.w	d0,atmot
	move.l	a6,-(sp)
	lea	CUSTOM,a6
	bsr	wait2lines
	move.l	(sp)+,a6
	move.w	#$8008,$dff096
	move.w	#1,atmorel
.x:	rts
.z:	move.w	#50,atmot
	rts

	section	atmovars,bss
atmoon:		ds.w	1
atmook:		ds.w	1		; im Level (nicht Titel/Abspann)
atmot:		ds.w	1
atmorel:	ds.w	1
atmorel2:	ds.w	1
alarmrel:	ds.w	1
alarmr3:	ds.w	1
alecht:		ds.w	1
alvol:		ds.w	1		; 0.112: Lautstaerke des Alarms
alvole:		ds.w	1
	section	atmochip,bss_c
atmonull:	ds.w	2
atmobuf	equ	musbufA+DC_ATMO	; 0.97: Geraeusche liegen im Musikpuffer A hinter der Deko (spart Chip-RAM)
	ifgt	DC_ATMO+ATMOBUF-MUSA_SIZE	; 0.97: Klaenge muessen hinter die Deko in Musikpuffer A passen
	fail	"Atmosphaere passt nicht in musbufA"
	endif
	section	code,code
