;=============================================================================
; The Lost Hero - Bildschirme ausserhalb des Spiels
;   Intro (Geschichte), Titel mit Menue, Game Over mit Continue,
;   Outro mit Abspann. Eigene Copperliste (4 Bitplanes, 16 Farben, FMODE 0),
;   Bilder kommen gepackt von Diskette (data/*.dat, Format siehe screens.py).
;=============================================================================
	include	"build/screens.i"

SCR_BAND	equ	$2c+SCR_H		; Rasterzeile unter dem Bild (dort ist der Bildschirm aus)
NCONT		equ	3			; Continues je Spiel

	section	code,code

;-----------------------------------------------------------------------------
; Bildschirm-Copperliste vorbereiten: Sprites aus, Zeiger auf die Planes
scr_init:
	lea	scrcop_spr,a0
	move.l	#nullspr,d0
	moveq	#7,d1
.s:	swap	d0
	move.w	d0,2(a0)
	swap	d0
	move.w	d0,6(a0)
	addq.l	#8,a0
	dbf	d1,.s
	move.l	#scrbuf,d0
	bsr	scr_top
	lea	scrcop_pt2,a0
	move.l	#scrbuf+SCR_SPLIT*SCR_ROWB,d0
	bra.s	scr_ptrs

SCR_SPLIT equ	152
CAMT	equ	126		; 0.100: Dauer der Kamerafahrt im Intro (Bilder)
; oberes Bildfenster auf die Adresse d0 (Plane 0) setzen
scr_top:
	lea	scrcop_pt,a0
scr_ptrs:
	moveq	#4,d1
.p:	swap	d0
	move.w	d0,2(a0)
	swap	d0
	move.w	d0,6(a0)
	add.l	#SCR_PLANE,d0
	addq.l	#8,a0
	dbf	d1,.p
	rts

; zweites Bild laden (gleiche Palette): a0 = Dateiname
scr_load2:
	moveq	#0,d0
	bsr	scr_fade
	bsr	pc_find			; 0.91: schon im Vorrat?
	lea	.parts(pc),a3
	tst.l	memsrc			; 0.92: aus dem Vorrat ohne Betriebssystem entpacken (kein Umschalten, kein Haken)
	beq.s	.disk
	move.l	memsrc,a0
	bsr	mem_load
	clr.l	memsrc
	lea	CUSTOM,a6
	rts
.disk:	lea	scrcop,a1
	move.w	#1,bgmusic
	bsr	file_read
	clr.l	memsrc
	clr.w	bgmusic
	lea	CUSTOM,a6
	rts
.parts:	dc.l	scrbuf2,scrpal,0

; 0.91 (soleil0815: "Intro hat beim Bildwechsel einen Haenger"): die Bilder von Vorspann und Titel werden gleich
; zu Beginn (waehrend das erste Bild steht) gepackt in freie Spielpuffer geladen - die Bildwechsel brauchen dann
; keine Diskette mehr. Der Vorrat gilt nur bis zum naechsten Levelladen (front_end leert ihn).
; pc_find: a0 = Dateiname -> memsrc = Daten im Vorrat oder 0 (a0 bleibt)
pc_find:
	movem.l	d0/a1,-(sp)
	clr.l	memsrc
	lea	pc_tab,a1
	move.w	pc_n,d0
	bra.s	.n
.l:	cmp.l	(a1),a0
	bne.s	.nx
	move.l	4(a1),memsrc
	bra.s	.x
.nx:	lea	8(a1),a1
.n:	dbf	d0,.l
.x:	movem.l	(sp)+,d0/a1
	rts
pc_clear:
	clr.w	pc_n
	clr.w	pc_try
	rts
; alle Vorspann-Dateien in den Vorrat laden (0.149: vor dem ersten Bild und vor der Musik, Bild schwarz)
pc_load:
	move.l	#pcf_intro,pc_list
pc_loadl:				; 0.151: pc_list = Dateiliste (auch fuer den Abspann)
	tst.w	pc_try			; nur einmal je Vorspann
	bne.s	.x
	move.w	#1,pc_try
	movem.l	d0-d7/a0-a6,-(sp)
	move.l	#pf2buf,pc_area		; Bereich 1: zweiter Spielfeldpuffer, Bereich 2: Hintergrundkacheln
	move.l	#pf2buf+PF2SIZE,pc_area+4
	move.l	#bgtiles,pc_area+8
	move.l	#bgtiles+BGTILES_SIZE,pc_area+12
	move.l	#pf1b+3*SCRBUF,pc_area+16	; 0.157 (soleil0815: "Musik stolpert im Abspann"): im Abspann passte Outtake 8
	move.l	#pf1b+3*SCRBUF,pc_area+20	; nicht mehr in den Vorrat und kam mitten in der Musik von der Diskette -
	cmp.l	#pcf_outro,pc_list	; Bereich 3 = Rest von pf1b hinter den Outtake-Bildern (nur im Abspann frei)
	bne.s	.a3
	move.l	#pf1b+PF1SIZE,pc_area+20
.a3:
	move.w	#1,hssaveok		; 0.149: Bestenliste (0.164, vorher Erfolge) hier speichern - das Titelbild kommt seit 0.91 aus dem Vorrat, dessen
	move.l	pc_list,a4		; Laden (file_read) war die einzige Stelle, an der gespeichert werden durfte - nie erreicht
.f:	cmp.w	#PCMAX,pc_n		; 0.151: Tabelle voll - der Rest kommt von der Diskette
	bge.s	.d
	move.l	(a4)+,d0
	beq.s	.d
	move.l	d0,a0
	move.l	a4,-(sp)
	move.l	a0,-(sp)
	lea	pc_area,a3
	lea	scrcop,a1
	move.w	#1,bgmusic
	move.w	#1,rawload
	bsr	file_read
	clr.w	rawload
	clr.w	bgmusic
	move.l	(sp)+,a0
	move.l	(sp)+,a4
	tst.l	rawlen			; passte nicht: bleibt auf der Diskette
	beq.s	.f
	move.w	pc_n,d0
	lsl.w	#3,d0
	lea	pc_tab,a1
	move.l	a0,(a1,d0.w)
	move.l	rawptr,4(a1,d0.w)
	addq.w	#1,pc_n
	bra.s	.f
.d:	clr.w	hssaveok
	lea	CUSTOM,a6
	bsr	scr_on			; die Copperliste wieder einsetzen (das Betriebssystem hatte seine eigene)
	movem.l	(sp)+,d0-d7/a0-a6
.x:	rts
pcf_intro:	dc.l	fn_presents,fn_intro1,fn_intro2,fn_intro3,fn_intro4,fn_logocard,fn_title,0
; 0.151 (soleil0815: "im Abspann haengt die Musik - was einmal geloest ist, muss ueberall gelten"): Abspann wie Vorspann -
; alle Bilder vorab in den Vorrat, dann wechseln sie ohne Betriebssystem (die Musik laeuft ohne Loch)
pcf_outro:	dc.l	fn_outro1,fn_outro2,fn_credits,fn_ot1,fn_ot2,fn_ot3,fn_ot4,fn_ot5,fn_ot6,fn_ot7,fn_ot8,0
PCMAX		equ	12

; a0 = Dateiname, a3 = Teileliste: aus dem Vorrat (ohne Betriebssystem) oder von der Diskette (Musik laeuft weiter)
pc_read:
	bsr	pc_find
	tst.l	memsrc
	beq.s	.disk
	move.l	memsrc,a0
	bsr	mem_load
	clr.l	memsrc
	lea	CUSTOM,a6
	rts
.disk:	lea	scrcop,a1
	move.w	#1,bgmusic
	bsr	file_read
	clr.l	memsrc
	clr.w	bgmusic
	lea	CUSTOM,a6
	rts

; auf den Bildschirm umschalten (Bild schwarz: Farben bleiben, wie scr_fade sie setzt)
; 1.0: Band unter dem Bild mit Copyright und Version fuellen und einschalten (eine Ebene, Zeilen 6-13)
ver_band:
	movem.l	d0-d3/a0-a2,-(sp)
	lea	verbuf,a0
	move.w	#SCR_ROWB*20/4-1,d0
.c:	clr.l	(a0)+
	dbf	d0,.c
	lea	.txt(pc),a1
	lea	verbuf+6*SCR_ROWB+2,a0
	moveq	#0,d1			; Spalte
.ch:	moveq	#0,d3
	move.b	(a1)+,d3
	beq.s	.done
	sub.w	#32,d3
	lsl.w	#3,d3
	lea	font8,a2
	add.w	d3,a2
	moveq	#7,d2
	move.l	a0,-(sp)
	add.w	d1,a0
.r:	move.b	(a2)+,(a0)
	add.w	#SCR_ROWB,a0
	dbf	d2,.r
	move.l	(sp)+,a0
	addq.w	#1,d1
	bra.s	.ch
.done:	move.l	#verbuf,d0
	move.w	d0,scrcop_band+6
	swap	d0
	move.w	d0,scrcop_band+2
	move.w	#$1201,scrcop_band-2
	movem.l	(sp)+,d0-d3/a0-a2
	rts
.txt:	dc.b	"   (C) 2026 SOLEIL0815   VERSION 1.0",0
	even

scr_on:
	lea	CUSTOM,a6
	move.w	#$0201,scrcop_band-2	; 1.0: Band unter dem Bild aus (nur der Titel schaltet es ein)
	bsr	waitvbl
	bsr	scr_apply
	move.w	#$0020,DMACON(a6)	; keine Sprites
	move.l	#scrcop,COP1LC(a6)
	move.l	#scrcop,curcop		; 0.160: aktive Copperliste (CD32: cd_poll zeigt sie dem System)
	move.w	d0,COPJMP1(a6)
	move.w	#$8380,DMACON(a6)
	rts

; ganzen Puffer loeschen
scr_cls:
	clr.w	scrtrans
	lea	scrbuf,a0
	move.w	#SCR_PLANE*5/16-1,d0
	moveq	#0,d1
.c:	move.l	d1,(a0)+
	move.l	d1,(a0)+
	move.l	d1,(a0)+
	move.l	d1,(a0)+
	dbf	d0,.c
	rts

; Bild laden: a0 = Dateiname. Zeigt solange schwarz.
scr_load:
	clr.w	scrtrans
	moveq	#0,d0
	bsr	scr_fade
	bsr	pc_find			; 0.91: schon im Vorrat? Dann ohne Diskette (kein Warten beim Bildwechsel)
	lea	.parts(pc),a3
	tst.l	memsrc			; 0.92: aus dem Vorrat ohne Betriebssystem entpacken
	beq.s	.disk
	move.l	memsrc,a0
	bsr	mem_load
	clr.l	memsrc
	lea	CUSTOM,a6
	rts
.disk:	lea	scrcop,a1
	move.w	#1,bgmusic		; Musik laeuft beim Laden weiter
	bsr	file_read
	clr.l	memsrc
	clr.w	bgmusic
	lea	CUSTOM,a6
	rts
.parts:	dc.l	scrbuf,scrpal,0

; Text-Palette fuer reine Textbildschirme (Game Over)
scr_textpal:
	lea	scrpal,a0
	lea	.pal(pc),a1
	moveq	#32*3-1,d0
.c:	move.b	(a1)+,(a0)+
	dbf	d0,.c
	rts
.pal:	dc.b	0,0,0, 40,10,30, 70,20,60, 110,40,90, 0,0,0, 0,0,0, 0,0,0, 0,0,0
	dcb.b	3*20,0
	dc.b	255,60,80, 200,52,20, 255,150,36, 255,240,170	; 0.84: 29-31 Metallverlauf

; Helligkeit d0 = 0..16 in die Copperliste schreiben (24-Bit-Farben aus scrpal)
scr_fade:
	movem.l	d0-d7/a0-a1,-(sp)
	lsl.w	#2,d0			; 0.97: intern in 1/64 (feineres Pulsieren)
	bra.s	scr_fc
scr_fade64:
	movem.l	d0-d7/a0-a1,-(sp)
scr_fc:	lea	scrpal,a0
	lea	scrshd,a1		; 0.99 (soleil0815: "beim Bildwechsel zuckt es"): erst in den Schatten rechnen,
	move.w	#1,scrshdf		; scr_apply schreibt alles auf einmal direkt nach dem Bildwechsel
	moveq	#31,d7
.c:	moveq	#0,d1			; R
	move.b	(a0)+,d1
	mulu.w	d0,d1
	lsr.w	#6,d1
	cmp.w	#255,d1
	ble.s	.kd1
	move.w	#255,d1
.kd1:
	moveq	#0,d2
	move.b	(a0)+,d2
	mulu.w	d0,d2
	lsr.w	#6,d2
	cmp.w	#255,d2
	ble.s	.kd2
	move.w	#255,d2
.kd2:
	moveq	#0,d3
	move.b	(a0)+,d3
	mulu.w	d0,d3
	lsr.w	#6,d3
	cmp.w	#255,d3
	ble.s	.kd3
	move.w	#255,d3
.kd3:
	move.w	d1,d4			; obere Nibbles
	and.w	#$f0,d4
	lsl.w	#4,d4
	move.w	d2,d5
	and.w	#$f0,d5
	or.w	d5,d4
	move.w	d3,d5
	lsr.w	#4,d5
	or.w	d5,d4
	move.w	d4,(a1)
	and.w	#15,d1			; untere Nibbles
	lsl.w	#8,d1
	and.w	#15,d2
	lsl.w	#4,d2
	and.w	#15,d3
	or.w	d2,d1
	or.w	d3,d1
	move.w	d1,64(a1)
	addq.l	#2,a1
	dbf	d7,.c
	movem.l	(sp)+,d0-d7/a0-a1
	rts

; 0.99: Schattenfarben in die Copperliste (nur direkt nach waitvbl aufrufen, dauert ein paar Zeilen)
scr_apply:
	tst.w	scrshdf
	beq.s	.x
	clr.w	scrshdf
	movem.l	d0/a0-a1,-(sp)
	lea	scrshd,a0
	lea	scrcop_hi+2,a1
	moveq	#31,d0
.c:	move.w	64(a0),32*4+4(a1)
	move.w	(a0)+,(a1)
	addq.l	#4,a1
	dbf	d0,.c
	movem.l	(sp)+,d0/a0-a1
.x:	rts

; ein Bild warten: Musik, Eingabe. d0 = neu gedrueckte Tasten (Bit 4 Feuer ...)
scr_frame:
	movem.l	d1-d7/a0-a6,-(sp)
	lea	CUSTOM,a6
	bsr	waitvbl
	ifd	CD32
	bsr	cd_poll			; 0.160: CD-Musik (Vorspann, Titel, Abspann)
	lea	CUSTOM,a6
	endif
	bsr	scr_apply
	bsr	scr_effects
	tst.w	mfout			; 0.98: Musik ausblenden (Spielstart)
	beq.s	.nmf
	subq.w	#2,musfade
	bpl.s	.nmf
	clr.w	musfade
.nmf:
	ifd	PERF			; Testfassung: jedes verlorene Bild faerbt den Rand etwas roter
	bsr	rdtimer
	move.w	lasttod,d0
	move.w	d1,lasttod
	sub.w	d1,d0
	bpl.s	.pw
	add.w	#TIMEWRAP,d0
.pw:	cmp.w	#470,d0
	bcs.s	.pf
	cmp.w	#15,scrslow
	bhs.s	.pf
	addq.w	#1,scrslow
.pf:	move.w	scrslow,d0
	lsl.w	#8,d0
	move.w	d0,scrshd		; 0.99: ueber den Schatten
	move.w	#1,scrshdf
	endif
	bsr	sound_tick
	bsr	read_input
	addq.w	#1,scrtime
	move.w	rawinp,d0
	move.w	scrlast,d1
	move.w	d0,scrlast
	not.w	d1
	and.w	d1,d0
	movem.l	(sp)+,d1-d7/a0-a6
	rts

; Bewegung in den Standbildern (seit 0.45), gesteuert ueber scrfx:
; Bit 0 Pulsieren (Helligkeit atmet), Bit 1 Beben (das Bild zittert die ersten 1,5 Sekunden)
scr_effects:
	bsr	ot_anim			; 0.132: Outtakes-Trickfilm
	tst.w	scrfx
	beq.s	.x
	addq.w	#1,scrfxt
	btst	#1,scrfx+1
	beq.s	.ns
	moveq	#0,d0
	cmp.w	#75,scrfxt
	bgt.s	.sv
	move.w	scrfxt,d0
	mulu.w	#7,d0
	lsr.w	#1,d0
	and.w	#3,d0
	move.w	d0,d1
	lsl.w	#4,d1
	or.w	d1,d0
.sv:	move.w	d0,scrcop_scroll+2
.ns:	btst	#2,scrfx+1		; Kamerafahrt: Fenster wandert im hohen Bild nach unten
	beq.s	.np
	moveq	#0,d0			; 0.97 (soleil0815: Intro ruckelt): 1 Zeile je Bild statt alle 3 Bilder einen
	move.w	scrfxt,d0		; Sprung - nach einer Sekunde Stand gleitet die Kamera
	sub.w	#50,d0
	bpl.s	.pz
	moveq	#0,d0
.pz:	cmp.w	#CAMT,d0		; 0.100 (soleil0815: "zuckt noch"): weich anfahren und abbremsen (Smoothstep
	ble.s	.pq			; ueber CAMT Bilder, hoechstens 1 Zeile je Bild) statt ruckartig los und stopp
	move.w	#CAMT,d0
.pq:	move.l	d0,d1			; s = u*u*(3T-2u)/T^2, Zeile = L*s/T
	mulu.l	d0,d1
	move.l	#3*CAMT,d2
	sub.l	d0,d2
	sub.l	d0,d2
	mulu.l	d2,d1
	divu.l	#CAMT*CAMT,d1
	mulu.l	#SCR_H-SCR_SPLIT,d1
	divu.l	#CAMT,d1
	move.l	d1,d0
.pr:	mulu.w	#SCR_ROWB,d0
	add.l	#scrbuf2,d0
	bsr	scr_top
.np:	btst	#4,scrfx+1		; Animation: zwei Bilder im Wechsel
	beq.s	.nf
	move.l	#scrbuf,d0
	btst	#3,scrfxt+1
	beq.s	.f0
	move.l	#scrbuf2,d0
.f0:	bsr	scr_top
.nf:	btst	#0,scrfx+1
	beq.s	.x
	move.w	scrfxt,d0		; 0.97: Pulsieren in 64 feinen Stufen statt 16 groben (ruckelte sichtbar)
	and.w	#63,d0
	move.b	.pulse(pc,d0.w),d0
	and.w	#$ff,d0
	bsr	scr_fade64
.x:	rts
.pulse:	dc.b	64,65,66,67,68,69,70,70,71,72,72,73,73,74,74,74,74,74,74,74,73,73,72,72,71,70,70,69,68,67,66,65
	dc.b	64,63,62,61,60,59,58,58,57,56,56,55,55,54,54,54,54,54,54,54,55,55,56,56,57,58,58,59,60,61,62,63

; aus dem Weiss heraus einblenden (Blitz), dazu ein Schlag
scr_flashin:
	move.w	#1,boomstate
	moveq	#44,d6
.l:	move.w	d6,d0
	bsr	scr_fade
	bsr	scr_frame
	subq.w	#2,d6
	cmp.w	#16,d6
	bge.s	.l
	rts

; d0 = Bilder warten (Feuer bricht ab: d0 = Taste), Rueckgabe d0 <> 0 wenn Feuer
scr_wait:
	move.w	d0,d7
	subq.w	#1,d7
.w:	bsr	scr_frame
	btst	#4,d0
	bne.s	.f
	dbf	d7,.w
	moveq	#0,d0
	rts
.f:	moveq	#1,d0
	rts

; einblenden / ausblenden (16 Schritte, je 2 Bilder)
scr_fadein:
	moveq	#0,d6
.l:	move.w	d6,d0
	bsr	scr_fade
	bsr	scr_frame
	bsr	scr_frame
	addq.w	#1,d6
	cmp.w	#17,d6
	blt.s	.l
	rts
scr_fadeout:
	moveq	#16,d6
.l:	move.w	d6,d0
	bsr	scr_fade
	bsr	scr_frame
	bsr	scr_frame
	subq.w	#1,d6
	bpl.s	.l
	rts

;-----------------------------------------------------------------------------
; Text: a0 = Zeichenkette (0-Ende), d0 = Spalte 0..39, d1 = Zeile (Pixel), d2 = Farbe 0..15
; Zeichen erscheinen mit schwarzem Hintergrund (ganze Zelle wird geschrieben).
scr_print:
	movem.l	d0-d7/a0-a3,-(sp)
	mulu.w	#SCR_ROWB,d1
	add.w	d0,d1
	addq.w	#2,d1			; die ersten 16 Pixel liegen ausserhalb
	lea	scrbuf,a1
	add.l	d1,a1
.ch:	moveq	#0,d3
	move.b	(a0)+,d3
	beq.s	.x
	bsr.s	scr_glyph
	addq.l	#1,a1
	bra.s	.ch
.x:	movem.l	(sp)+,d0-d7/a0-a3
	rts
; ein Zeichen d3 an a1 (Farbe d2)
scr_glyph:
	cmp.b	#"a",d3
	blo.s	.u
	sub.b	#32,d3
.u:	sub.w	#32,d3
	bmi.s	.sp
	cmp.w	#63,d3
	bls.s	.ok
.sp:	moveq	#0,d3
.ok:	lsl.w	#3,d3
	lea	font8,a2
	add.w	d3,a2
	moveq	#7,d4
	move.l	a1,a3
.row:	move.b	(a2)+,d5
	move.w	d2,d7			; 0.84: Farben 29-31 = Metallverlauf je Zeile (gelb -> orange -> rot)
	cmp.w	#29,d2
	blt.s	.sol
	moveq	#7,d7
	sub.w	d4,d7
	move.b	scr_gradtab(pc,d7.w),d7
	ext.w	d7
.sol:	moveq	#0,d6			; Plane
	move.l	a3,-(sp)
	tst.w	scrtrans
	bne.s	.tr
.pl:	btst	d6,d7
	beq.s	.clr
	move.b	d5,(a3)
	bra.s	.np
.clr:	clr.b	(a3)
.np:	add.l	#SCR_PLANE,a3
	addq.w	#1,d6
	cmp.w	#5,d6
	blt.s	.pl
.trd:	move.l	(sp)+,a3
	add.w	#SCR_ROWB,a3
	dbf	d4,.row
	rts

.tr:	move.l	a4,-(sp)		; durchsichtig: Hintergrund aus der Sicherung, Zeichen darueber
	move.l	a3,a4
	sub.l	#scrbuf,a4
	add.l	#SCRBK,a4
	move.b	d5,d1
	not.b	d1
.tp:	move.b	(a4),d0
	and.b	d1,d0
	btst	d6,d7
	beq.s	.tc
	or.b	d5,d0
.tc:	move.b	d0,(a3)
	add.l	#SCR_PLANE,a3
	add.l	#SCR_PLANE,a4
	addq.w	#1,d6
	cmp.w	#5,d6
	blt.s	.tp
	move.l	(sp)+,a4
	bra.s	.trd

scr_gradtab:	dc.b	31,31,31,30,30,29,29,29
	even

; zentriert: a0 = Text, d1 = Zeile, d2 = Farbe
scr_center:
	move.l	a0,a1
	moveq	#0,d0
.l:	tst.b	(a1)+
	beq.s	.e
	addq.w	#1,d0
	bra.s	.l
.e:	neg.w	d0
	add.w	#40,d0
	asr.w	#1,d0
	bra	scr_print

; doppelt gross (16x16), zentriert: a0 = Text, d1 = Zeile, d2 = Farbe
scr_big:
	movem.l	d0-d7/a0-a4,-(sp)
	move.l	a0,a1
	moveq	#0,d0
.l:	tst.b	(a1)+
	beq.s	.e
	addq.w	#2,d0
	bra.s	.l
.e:	neg.w	d0
	add.w	#40,d0
	asr.w	#1,d0
	mulu.w	#SCR_ROWB,d1
	add.w	d0,d1
	addq.w	#2,d1
	lea	scrbuf,a1
	add.l	d1,a1
.ch:	moveq	#0,d3
	move.b	(a0)+,d3
	beq.s	.x
	sub.w	#32,d3
	bmi.s	.sp
	cmp.w	#63,d3
	bls.s	.ok
.sp:	moveq	#0,d3
.ok:	lsl.w	#3,d3
	lea	font8,a2
	add.w	d3,a2
	move.l	a1,a3
	moveq	#7,d4
.row:	moveq	#0,d5			; Byte -> Wort (jedes Bit doppelt)
	move.b	(a2)+,d5
	move.w	d2,-(sp)		; 0.84: Metallverlauf auch in grosser Schrift
	cmp.w	#29,d2
	blt.s	.bs
	moveq	#7,d2
	sub.w	d4,d2
	move.b	scr_gradtab(pc,d2.w),d2
	ext.w	d2
.bs:
	moveq	#7,d6
	moveq	#0,d7
.bit:	add.w	d7,d7
	add.w	d7,d7
	btst	d6,d5
	beq.s	.b0
	or.w	#3,d7
.b0:	dbf	d6,.bit
	moveq	#1,d6			; zwei Zeilen
.two:	move.l	a3,a4
	moveq	#0,d1
.pl:	btst	d1,d2
	beq.s	.c0
	move.b	d7,1(a4)
	ror.w	#8,d7
	move.b	d7,(a4)
	ror.w	#8,d7
	bra.s	.c1
.c0:	clr.b	(a4)
	clr.b	1(a4)
.c1:	add.l	#SCR_PLANE,a4
	addq.w	#1,d1
	cmp.w	#5,d1
	blt.s	.pl
	add.w	#SCR_ROWB,a3
	dbf	d6,.two
	move.w	(sp)+,d2
	dbf	d4,.row
	addq.l	#2,a1
	bra.s	.ch
.x:	movem.l	(sp)+,d0-d7/a0-a4
	rts

; Schreibmaschine: a0 = Zeilen (0-getrennt, -1 = Ende) ab Zeile d1, Farbe 15.
; Rueckgabe d0 = 1, wenn Feuer gedrueckt wurde
scr_type:
	move.w	d1,d5
.line:	cmp.b	#-1,(a0)
	beq.s	.done
	move.l	a0,a1			; Startspalte fuer zentrierten Text
	moveq	#0,d4
.ln:	tst.b	(a1)+
	beq.s	.le
	addq.w	#1,d4
	bra.s	.ln
.le:	neg.w	d4
	add.w	#40,d4
	asr.w	#1,d4
.ch:	moveq	#0,d3
	move.b	(a0)+,d3
	beq.s	.eol
	move.w	d3,d7			; Zeichen merken (scr_glyph veraendert d3)
	move.w	d5,d1
	mulu.w	#SCR_ROWB,d1
	add.w	d4,d1
	addq.w	#2,d1
	lea	scrbuf,a1
	add.l	d1,a1
	moveq	#31,d2
	movem.l	d4-d5/a0,-(sp)
	bsr	scr_glyph
	movem.l	(sp)+,d4-d5/a0
	addq.w	#1,d4
	cmp.b	#" ",d7
	beq.s	.ch
	bsr	scr_frame
	btst	#4,d0
	bne.s	.fire
	bsr	scr_frame
	btst	#4,d0
	bne.s	.fire
	bra.s	.ch
.eol:	add.w	#12,d5
	bra.s	.line
.done:	moveq	#0,d0
	rts
.fire:	moveq	#1,d0
	rts

;-----------------------------------------------------------------------------
; Vorspann + Titel. Kehrt zurueck, wenn ein Spiel startet (diff ist gesetzt).
front_end:
	bsr	pc_clear		; 0.91: Vorrat ungueltig (ein Level kann die Puffer belegt haben)
	bsr	scr_init
	bsr	pc_load			; 0.149 (soleil0815: "das Intro hakt bei den Bildwechseln, die Musik haengt"): alle Bilder
					; von Vorspann und Titel ZUERST in den Vorrat laden (Bild schwarz, noch keine Musik) - das
					; Laden mit dem Betriebssystem liess die Musik aussetzen; danach kein Diskettenzugriff mehr
	move.w	#64,musfade		; 0.87: Musik wieder voll (nach der Levelblende)
	clr.w	atmook			; 0.87: keine Levelgeraeusche im Titel/Abspann
	ifd	CD32			; 0.160: Vorspann und Titel: soleil0815s "Against The Burning Horizon" von der CD
	moveq	#CDT_TITLE,d0
	bsr	cd_set
	tst.w	cdok			; ohne CD-Laufwerk: Titelsong wie bisher
	bne.s	.cdt
	endif
.cdt:
	ifd	TTITLE			; Test (0.141): gleich ins Titelmenue
	bra.s	.title
	endif
	tst.w	fetitle			; 0.127: ESC -> YES: gleich der Titel (ohne Vorspann)
	beq.s	.intro
	clr.w	fetitle
	bra.s	.title
.intro:	bsr	run_intro
.title:	bsr	run_title
	tst.w	d0
	bne.s	.intro
	rts				; 0.164: Spielstart (die CD-Musik blendet in run_title aus)

; Geschichte in 4 Bildern. Feuer ueberspringt alles.
run_intro:
	lea	.pages(pc),a5
.pg:	move.l	(a5),d0
	beq	.x
	move.l	a5,-(sp)
	move.l	8(a5),d7		; Effekte dieser Seite
	move.l	d0,a0
	btst	#2,d7
	beq.s	.l1
	move.l	a0,-(sp)		; Kamerafahrt: das hohe Bild kommt in den zweiten Puffer, der erste haelt nur den Text
	bsr	scr_cls
	move.l	(sp)+,a0
	bsr	scr_load2
	move.l	#scrbuf2,d0
	bsr	scr_top
	bra.s	.l3
.l1:	bsr	scr_load
	move.l	(sp),a5
	move.l	12(a5),d0		; zweites Bild fuer die Animation?
	beq.s	.l3
	move.l	d0,a0
	bsr	scr_load2
.l3:
	bsr	scr_on
	move.l	(sp),a5
	move.l	8(a5),d7
	btst	#3,d7
	beq.s	.fi
	bsr	scr_flashin
	bra.s	.fx
.fi:	bsr	scr_fadein
.fx:	clr.w	scrfxt
	move.w	d7,scrfx
	move.l	(sp),a5
	move.l	4(a5),a0
	move.w	#164,d1
	bsr	scr_type
	tst.w	d0
	bne.s	.skip
	move.w	#170,d0
	bsr	scr_wait
	tst.w	d0
	bne.s	.skip
	bsr.s	.off
	bsr	scr_fadeout
	bsr.s	.rst
	move.l	(sp)+,a5
	lea	16(a5),a5
	bra	.pg
.skip:	addq.l	#4,sp
	bsr.s	.off
	bsr	scr_fadeout
	bsr.s	.rst
.x:	rts
.off:	clr.w	scrfx
	clr.w	scrcop_scroll+2
	rts
.rst:	move.l	#scrbuf,d0		; danach wieder das normale Bildfenster
	bra	scr_top
; je Seite: Bild, Text, Effekte, zweites Bild (oder 0)
; Effekte: 1 pulsieren, 2 beben, 4 Kamerafahrt, 8 aus dem Blitz einblenden, 16 Animation aus zwei Bildern
.pages:	dc.l	fn_presents,txt_presents,0,0	; 0.66: Kino-Vorspann
	dc.l	fn_intro1,txt_intro1,4,0
	; 0.89b (soleil0815: "beim Bildwechsel zuckt es"): kein Blitz und kein Beben mehr - die Bilder blenden weich
	; ein und pulsieren nur leicht, ruhig wie im Kino
	dc.l	fn_intro2,txt_intro2,1,0	; 0.72: Gemini-Bild, ohne Zweitbild (Diskette 1 voll)
	dc.l	fn_intro3,txt_intro3,1,0
	dc.l	fn_intro4,txt_intro4,1,0
	dc.l	fn_logocard,txt_logocard,0,0	; 0.66: Titelkarte
	dc.l	0
	even

; Titelbild mit Menue. d0 = 0: Spiel starten, 1: zu lange nichts gedrueckt (Intro zeigen)
run_title:
	ifd	HSTEST			; 0.164 Testfassung: gleich die Bestenliste zeigen
	tst.w	hstst
	bne.s	.nat
	move.w	#1,hstst
	bsr	show_hs
.nat:
	endif
	move.w	#1,hssaveok		; 0.126: Bestenliste nur beim Laden des Titelbilds speichern (nie beim Levelwechsel)
	lea	fn_title,a0
	bsr	scr_load
	clr.w	hssaveok
	lea	scrbuf,a0		; 0.164k (soleil0815: "warum sind die Menuezeilen nicht transparent - schwarze Balken"):
	lea	SCRBK,a1		; Titelbild sichern - die Menuetexte werden durchsichtig darauf gezeichnet, jedes
	move.w	#SCR_PLANE*5/4-1,d0	; Zeichen stellt zuerst den Bildhintergrund seiner Zelle wieder her
.bk:	move.l	(a0)+,(a1)+
	dbf	d0,.bk
	move.w	#1,scrtrans		; 0.164n (soleil0815): keine Laufschrift mehr im Titel - sie verriet zu viel
	bsr	scr_on
	bsr	ver_band		; 1.0 (soleil0815): Copyright und Version im Band unter dem Bild, wo frueher die
					; Laufschrift lief - nicht mehr aufs Titelbild gedruckt
	; 0.66: keine Sprachansage mehr auf dem Titelbild (soleil0815: "klingt unmoeglich")
	clr.w	scrtime
	bsr	menu_draw
	bsr	scr_fadein
.loop:	bsr	scr_frame
	move.w	d0,d7
	ifd	CD32			; 0.160: S schaltet die CD-Musik auch hier
	tst.w	musreq
	beq.s	.nms
	clr.w	musreq
	bsr	cd_toggle
	movem.l	d0-d7/a0-a6,-(sp)
	bsr	menu_draw
	movem.l	(sp)+,d0-d7/a0-a6
.nms:
	move.w	escdown,d0		; 0.160d: A1200 mit CD-Laufwerk - Esc fragt "QUIT?" (die Zeile heisst sonst MUSIC)
	move.w	tesclast,d1
	move.w	d0,tesclast
	tst.w	d0
	beq.s	.nesc
	tst.w	d1
	bne.s	.nesc
	cmp.w	#2,cdmode		; CD32: kein Zurueck (keine Workbench)
	bne.s	.nesc
	clr.w	scrtime
	move.w	#MENUN-1,menusel
	move.w	#1,quitask		; "QUIT ? >NO   YES" - links/rechts, Feuer wie bisher
	movem.l	d0-d7/a0-a6,-(sp)
	bsr	menu_draw
	movem.l	(sp)+,d0-d7/a0-a6
.nesc:
	endif
	tst.w	d7
	beq	.idle
	clr.w	scrtime
	btst	#2,d7			; hoch
	beq.s	.n1
	clr.w	quitask			; 0.140: hoch/runter bricht die QUIT-Abfrage ab
	subq.w	#1,menusel
	bpl.s	.d
	move.w	#MENUN-1,menusel
	bra.s	.d
.n1:	btst	#3,d7			; runter
	beq.s	.n2
	clr.w	quitask
	addq.w	#1,menusel
	cmp.w	#MENUN,menusel
	blt.s	.d
	clr.w	menusel
	bra.s	.d
.n2:	moveq	#0,d6			; links/rechts: -1 / +1
	btst	#0,d7
	beq.s	.n3
	moveq	#-1,d6
.n3:	btst	#1,d7
	beq.s	.n4
	moveq	#1,d6
.n4:	btst	#4,d7
	bne.s	.fire
	tst.w	d6
	beq	.loop
	bsr	menu_change
.d:	bsr	menu_draw
	bra	.loop
.fire:	tst.w	menusel
	beq	.start
	cmp.w	#MENUN-1,menusel	; 0.140 (soleil0815: "Spiel verlassen"): QUIT mit Abfrage
	bne.s	.fq
	ifd	CD32			; 0.160: mit CD-Musik - statt QUIT: MUSIC ON/OFF (Esc-Abfrage laeuft wie QUIT)
	tst.w	cdok
	beq.s	.fq0
	tst.w	quitask
	bne.s	.fq0
	bsr	cd_toggle
	bra	.d
.fq0:
	endif
	tst.w	floppyboot		; von Diskette gebootet: kein Zurueck - Hinweis auf Neustart
	beq.s	.fq1
	move.w	#3,quitask
	bra	.d
.fq1:	cmp.w	#2,quitask		; zweites Feuer auf YES: beenden
	beq.s	.qt
	tst.w	quitask
	bne.s	.fq2
	move.w	#1,quitask		; erstes Feuer: "QUIT? NO" (links/rechts waehlt)
	bra	.d
.fq2:	clr.w	quitask			; Feuer auf NO: zurueck
	bra	.d
.qt:	move.w	#1,mfout		; Musik und Bild blenden weich aus, dann zurueck zur Workbench / zum CLI
	bsr	scr_fadeout
	clr.w	mfout
	bra	quit_title
.fq:	cmp.w	#MENUN-2,menusel	; 0.96: Steuerung erklaeren, dann wieder Titel
	bne.s	.f0
	bsr	show_controls
	bra	run_title
.f0:	cmp.w	#MENUN-3,menusel	; 0.164: Bestenliste (vorher Erfolge)
	bne.s	.f1
	bsr	show_hs
	bra	run_title
.f1:	moveq	#1,d6
	bsr	menu_change
	bra.s	.d
.idle:	cmp.w	#1500,scrtime		; 30 s nichts: Vorspann
	blt.s	.loop
	bsr	scr_fadeout
	moveq	#1,d0
	rts
.start:
	ifnd	TESTSEQ			; 0.164i (soleil0815: "ein CD32-Titel, der den Controller voll ausnutzt - mit dem
	tst.w	padseen			; Joystick spielen kann raus"): ohne erkanntes CD32-Pad startet das Spiel nicht -
	bne.s	.pdok			; im Menue steht dann NEED CD32 PAD
	move.w	#1,padneed
	bra	.d
.pdok:
	endif
	ifd	CD32
	bsr	cd_fadeout		; 0.164: Spielstart - Titelmusik blendet mit dem Bild aus (vorher hart aus)
	endif
	bsr	scr_fadeout
	ifd	CD32
	bsr	cd_fadewait		; 0.164e: Titelmusik zu Ende ausblenden, erst dann laden
	endif
	clr.w	mfout
	moveq	#0,d0
	rts

; Menuepunkt aendern: d6 = -1 / +1
menu_change:
	move.w	menusel,d0
	cmp.w	#1,d0
	bne.s	.m2
	eor.w	#3,diff			; 0.149 (soleil0815): nur NORMAL (1) und HARD (2) - EASY raus
	rts
.m2:
	cmp.w	#MENUN-1,d0		; 0.140: QUIT? NO/YES
	bne.s	.x
	ifd	CD32			; 0.160: MUSIC ON/OFF (nicht waehrend der Esc-Abfrage)
	tst.w	cdok
	beq.s	.mc0
	tst.w	quitask
	beq	cd_toggle
.mc0:
	endif
	tst.w	quitask
	beq.s	.x
	cmp.w	#3,quitask
	beq.s	.x
	eor.w	#3,quitask		; 1 <-> 2
.x:	rts

MENU_Y	equ	166+MENUOY			; 0.84: Menue in soleil0815s Stahltafel (0.125: 2 hoeher - sechs Zeilen)
MENUN	equ	5			; 0.125: ACHIEVEMENTS (0.164: HIGH SCORES), 0.140: QUIT, 0.141: SOUND TEST raus (soleil0815)
MENUDY	equ	8
MENUOY	equ	4			; 0.141: eine Zeile weniger - halbe Zeile tiefer, damit das Menue mittig in der Tafel steht
menu_draw:
	moveq	#0,d6
	lea	.items(pc),a4
.it:	move.l	(a4)+,d0
	beq.s	.val
	move.l	d0,a0
	ifd	CD32			; 0.160: mit CD-Musik heisst die letzte Zeile MUSIC (0.160d: auch am A1200 mit
	cmp.w	#MENUN-1,d6		; CD-Laufwerk - soleil0815: "also kein QUIT"; dort beendet Esc mit Rueckfrage)
	bne.s	.tq
	tst.w	cdok
	beq.s	.tq
	lea	.t6q(pc),a0		; Rueckfrage nach Esc: QUIT
	tst.w	quitask
	bne.s	.tq
	lea	.t6m(pc),a0
.tq:
	endif
	tst.w	d6			; 0.164i: Start ohne Pad versucht
	bne.s	.tq2
	tst.w	padneed
	beq.s	.tq2
	lea	.tpad(pc),a0
	tst.w	padseen			; Pad inzwischen da: wieder START GAME
	beq.s	.tq2
	clr.w	padneed
	lea	.t0(pc),a0
.tq2:
	moveq	#31,d2
	move.w	d6,d1
	mulu.w	#MENUDY,d1
	add.w	#MENU_Y,d1
	moveq	#3,d0
	bsr	scr_print
	lea	.nop(pc),a0		; 0.84: Auswahlpfeil statt Farbwechsel (soleil0815s Menue-Pfeil)
	cmp.w	menusel,d6
	bne.s	.c
	lea	.ptr(pc),a0
.c:	moveq	#2,d0
	bsr	scr_print
	addq.w	#1,d6
	bra.s	.it
.val:	move.w	diff,d0			; Werte rechts
	subq.w	#1,d0
	mulu.w	#7,d0
	lea	.dtxt(pc),a0
	add.w	d0,a0
	moveq	#14,d0
	move.w	#MENU_Y+MENUDY,d1
	moveq	#29,d2
	bsr	scr_print
	ifd	CD32			; 0.160: MUSIC ON/OFF (Spalte wie NORMAL/HARD)
	tst.w	cdok
	beq.s	.mq
	tst.w	quitask
	bne.s	.mq
	lea	.qtxt(pc),a0		; Rest einer QUIT-Abfrage loeschen
	moveq	#8,d0
	move.w	#MENU_Y+MENUDY*(MENUN-1),d1
	moveq	#29,d2
	bsr	scr_print
	lea	.mtxt(pc),a0
	tst.w	cdmute
	beq.s	.mon
	addq.l	#4,a0
.mon:	moveq	#14,d0
	bra.s	.mpr
.mq:
	endif
	move.w	quitask,d0		; 0.140: QUIT-Zeile - Abfrage bzw. Hinweis rechts daneben (0: leer)
	lsl.w	#4,d0
	lea	.qtxt(pc),a0
	add.w	d0,a0
	moveq	#8,d0			; 0.141: QUIT-Abfrage ab Spalte 8 - hoechstens 13 Zeichen, bleibt in der Tafel
.mpr:	move.w	#MENU_Y+MENUDY*(MENUN-1),d1
	moveq	#29,d2
	bsr	scr_print
	rts				; 1.0 (soleil0815: "nicht aufs Titelbild klatschen"): Zeile steht im Band darunter
.items:	dc.l	.t0,.t1,.t5,.t4,.t6,0
.t0:	dc.b	"START GAME   ",0	; 0.164i: Leerzeichen ueberschreiben NEED CD32 PAD
.t1:	dc.b	"DIFFICULTY",0
.t2:	dc.b	"SECTION",0
.stxt:	dc.b	"1-1     ",0,0,"1-2     ",0,0,"2-1     ",0,0,"2-2     ",0,0,"3-1     ",0,0,"3-2     ",0,0
	dc.b	"SKY RAID",0,0,"ORE BELT",0,0
	dc.b	"VALLEY 1",0,0,"VALLEY 2",0,0	; 0.125: das Tal
	dc.b	"REACTOR ",0,0,"CORE    ",0,0	; 0.131: die letzten Abschnitte (0.132: 7-1 Reaktor)
.t4:	dc.b	"CONTROLS",0
.t5:	dc.b	"HIGH SCORES",0		; 0.164 (vorher ACHIEVEMENTS)
.t6:	dc.b	"QUIT",0		; 0.140
	ifd	CD32
.t6m:	dc.b	"MUSIC",0		; 0.160: Musik an/aus (CD32: kein Zurueck zur Workbench)
.tpad:	dc.b	"NEED CD32 PAD",0	; 0.164i
.t6q:	dc.b	"QUIT ",0		; 0.160d: A1200 mit CD: nach Esc (ueberschreibt MUSIC ganz)
.mtxt:	dc.b	"ON ",0,"OFF",0
	endif
.qtxt:	dc.b	"             ",0,0,0	; 0: keine Abfrage (0.141: 13 Zeichen - Spalte 8..20 liegt in der Tafel)
	dc.b	"? >NO   YES  ",0,0,0	; 1: NO gewaehlt
	dc.b	"?  NO  >YES  ",0,0,0	; 2: YES gewaehlt (Feuer beendet)
	dc.b	"RESET AMIGA  ",0,0,0	; 3: Bootdiskette - kein Zurueck
.dtxt:	dc.b	"NORMAL",0,"HARD  ",0
.ptr:	dc.b	">",0
.nop:	dc.b	" ",0
	even

; 0.96 (soleil0815: "eine sinnvolle Steuerung, die man kennt"): drei Seiten - CD32-Pad, Tastatur, einfacher
; Joystick. Links/rechts blaettert, Feuer weiter, nach der letzten Seite zurueck zum Titel.
show_controls:
	bsr	scr_fadeout
	bsr	scr_textpal
	moveq	#0,d5			; Seite
.pg:	bsr	scr_cls
	move.w	d5,d0
	lsl.w	#2,d0
	lea	.pages(pc),a3
	move.l	(a3,d0.w),a3
	moveq	#24,d1			; Zeile (Pixel)
	moveq	#31,d2			; Titel: Metallverlauf
.ln:	tst.b	(a3)
	beq.s	.shown
	move.l	a3,a0
	moveq	#2,d0
	cmp.b	#"*",(a3)		; * = Ueberschrift (gross, mittig)
	bne.s	.pl
	addq.l	#1,a0
	movem.l	d1-d2/d5/a3,-(sp)
	moveq	#30,d2
	bsr	scr_big
	movem.l	(sp)+,d1-d2/d5/a3
	add.w	#14,d1
	bra.s	.nx
.pl:	movem.l	d1-d2/d5/a3,-(sp)
	moveq	#29,d2
	bsr	scr_print
	movem.l	(sp)+,d1-d2/d5/a3
.nx:	add.w	#14,d1
.sk:	tst.b	(a3)+
	bne.s	.sk
	bra.s	.ln
.shown:	bsr	scr_fadein
.wt:	bsr	scr_frame
	btst	#0,d0			; links: Seite zurueck
	beq.s	.w1
	tst.w	d5
	beq.s	.wt
	subq.w	#1,d5
	bra.s	.flip
.w1:	and.w	#$0012,d0		; rechts oder Feuer: weiter
	beq.s	.wt
	addq.w	#1,d5
	cmp.w	#2,d5			; 0.164i: zwei Seiten (Pad, Tastatur)
	bge.s	.end
.flip:	bsr	scr_fadeout
	bra	.pg
.end:	bsr	scr_fadeout
	rts
.pages:	dc.l	.p0,.p1
.p0:	dc.b	"*CD32 PAD",0
	dc.b	"RED        FIRE (HOLD: RAPID FIRE)",0
	dc.b	"UP         JUMP, AGAIN: DOUBLE JUMP",0
	dc.b	"YELLOW     SMART BOMB",0
	dc.b	"GREEN      CHAIN BOLT",0
	dc.b	"R          AIR DASH",0
	dc.b	"L          GRAPPLING HOOK",0
	dc.b	"PLAY       PAUSE",0
	dc.b	"DOWN 2X    ROLL BALL",0
	dc.b	"BLUE       AEGIS SKIN (SHIELD)",0
	dc.b	"MAC/XBOX: A FIRE  B SHIELD Y BOMB",0
	dc.b	"X BOLT  RB DASH  LB HOOK",0
	dc.b	"               RIGHT: NEXT PAGE",0,0
.p1:	dc.b	"*KEYBOARD",0			; 0.164i (soleil0815): nur noch das CD32-Pad - die Tastatur fuer Pause/Musik
	dc.b	"P          PAUSE",0
	dc.b	"ESC        QUIT TO TITLE",0
	dc.b	"S          MUSIC ON / OFF",0
	dc.b	"",0
	dc.b	"THE GAME NEEDS A CD32 PAD",0
	dc.b	"(OR A PAD SET UP AS ONE)",0
	dc.b	"               FIRE: BACK TO TITLE",0,0
	even

;-----------------------------------------------------------------------------
; Game Over: "Continue?" mit Countdown. d0 = 1: weiter im selben Level, 0: zurueck zum Titel
run_continue:
	bsr	scr_init
	moveq	#0,d0
	bsr	scr_fade
	bsr	scr_on
	bsr	scr_cls
	bsr	scr_textpal
	move.w	#9,sndvoice		; "Game over"
	lea	.go(pc),a0
	moveq	#56,d1
	moveq	#28,d2
	bsr	scr_big
	bsr	scr_fadein
	tst.w	conts
	beq	.no
	moveq	#50,d0
	bsr	scr_wait
	move.w	#10,sndvoice		; "Continue?"
	lea	.ct(pc),a0
	moveq	#100,d1
	moveq	#31,d2
	bsr	scr_center
	lea	scrnum,a0		; verbleibende Continues
	move.w	conts,d0
	add.b	#"0",d0
	move.b	d0,(a0)
	clr.b	1(a0)
	lea	.cl(pc),a0
	move.w	#190,d1
	moveq	#29,d2
	bsr	scr_center
	lea	scrnum,a0
	moveq	#27,d0
	move.w	#190,d1
	bsr	scr_print
	moveq	#1,d6			; Auswahl: 1 = ja
	moveq	#9,d5			; Countdown
.cnt:	bsr	.draw
	moveq	#49,d4
.fr:	bsr	scr_frame
	move.w	d0,d3			; 0.100 (soleil0815: "Ja/Nein laesst sich nicht waehlen"): .draw veraendert d0 -
	btst	#0,d3			; danach galt jede Ziffer als Feuer und die Auswahl war sofort bestaetigt
	beq.s	.r
	moveq	#1,d6
	bsr	.draw
.r:	btst	#1,d3
	beq.s	.f
	moveq	#0,d6
	bsr	.draw
.f:	btst	#4,d3
	bne.s	.sel
	dbf	d4,.fr
	subq.w	#1,d5
	bpl.s	.cnt
	bra.s	.no
.sel:	tst.w	d6
	beq.s	.no
	subq.w	#1,conts
	bsr	scr_fadeout
	moveq	#1,d0
	rts
.no:	moveq	#100,d0
	bsr	scr_wait
	bsr	scr_fadeout
	moveq	#0,d0
	rts
.draw:	lea	.yes(pc),a0		; 0.100: gewaehlt mit Pfeil und hell, sonst ohne Pfeil und dunkel
	moveq	#31,d2
	tst.w	d6
	bne.s	.d1
	lea	.yes0(pc),a0
	moveq	#29,d2
.d1:	moveq	#13,d0
	moveq	#124,d1
	bsr	scr_print
	lea	.nn(pc),a0
	moveq	#31,d2
	tst.w	d6
	beq.s	.d2
	lea	.nn0(pc),a0
	moveq	#29,d2
.d2:	moveq	#22,d0
	moveq	#124,d1
	bsr	scr_print
	lea	scrnum,a0
	move.b	d5,d0
	add.b	#"0",d0
	move.b	d0,(a0)
	clr.b	1(a0)
	move.w	#148,d1
	moveq	#29,d2
	bra	scr_big
.go:	dc.b	"GAME OVER",0
.ct:	dc.b	"CONTINUE?",0
.yes:	dc.b	"> YES",0
.yes0:	dc.b	"  YES",0
.nn:	dc.b	"> NO ",0
.nn0:	dc.b	"  NO ",0
.cl:	dc.b	"CONTINUES LEFT:  ",0
	even

;-----------------------------------------------------------------------------
; Outro: zwei Bilder mit Text, dann Abspann (senkrechte Rolle)
run_outro:
	bsr	scr_init
	moveq	#0,d0			; 0.151: Bild schwarz, alle Abspann-Bilder vorab laden (vor der Musik)
	bsr	scr_fade
	bsr	pc_clear
	move.l	#pcf_outro,pc_list
	bsr	pc_loadl
	move.w	#64,musfade		; 0.87: Musik wieder voll (nach der Levelblende)
	clr.w	atmook			; 0.87: keine Levelgeraeusche im Titel/Abspann
	moveq	#9,d0			; 0.86: eigenes Outro-Stueck
	bsr	mus_setsong
	ifd	CD32
	lea	cdoutro,a0		; 0.160b: "Against The Burning Horizon" von der CD, 0.164t danach "Ein ferner Lichtblick"
	bsr	cd_list
	endif
	lea	.pages(pc),a5
.pg:	move.l	(a5)+,d0
	beq.s	.cred
	move.l	d0,a0
	move.l	a5,-(sp)
	bsr	scr_load
	bsr	scr_on
	bsr	scr_fadein
	move.l	(sp),a5
	move.l	(a5),a0
	move.w	#164,d1
	bsr	scr_type
	move.w	#200,d0
	bsr	scr_wait
	bsr	scr_fadeout
	move.l	(sp)+,a5
	addq.l	#4,a5
	bra.s	.pg
.cred:	lea	fn_credits,a0		; Abspann: 1 Plane, Zeiger wandert nach unten
	lea	.cparts(pc),a3
	bsr	pc_read
	bsr	scr_textpal
	lea	scrpal+3,a0		; Farbe 1: hell
	move.b	#236,(a0)+
	move.b	#240,(a0)+
	move.b	#255,(a0)+
	move.w	#$1201,scrcop_bpl+2	; nur eine Plane
	bsr	scr_on
	moveq	#16,d0
	bsr	scr_fade
	moveq	#0,d5
.roll:	move.l	d5,d0
	mulu.w	#SCR_ROWB,d0
	add.l	#pf1a,d0
	move.w	d0,scrcop_pt+6
	swap	d0
	move.w	d0,scrcop_pt+2
	swap	d0
	add.l	#SCR_SPLIT*SCR_ROWB,d0	; der Textbereich laeuft nahtlos mit
	move.w	d0,scrcop_pt2+6
	swap	d0
	move.w	d0,scrcop_pt2+2
	bsr	scr_frame
	btst	#4,d0			; 0.132 (soleil0815: "den Abspann mit Escape abbrechen"): Feuer oder ESC beendet die Rolle
	bne.s	.rx
	bsr	scr_frame
	btst	#4,d0
	bne.s	.rx
	tst.w	escdown
	bne.s	.rx
	addq.w	#1,d5
	cmp.w	#CRED_H-SCR_H,d5
	blt.s	.roll
	move.w	#150,d0
	bsr	scr_wait
.rx:	bsr	scr_fadeout
	move.w	#$5201,scrcop_bpl+2
	tst.w	escdown			; ESC: auch keine Outtakes
	bne.s	.re
.rw:	bsr	scr_frame		; Feuer erst loslassen, sonst ueberspraenge es gleich die erste Szene
	btst	#4,d0
	bne.s	.rw
	bsr	run_outtakes		; 0.132: Outtakes aus der Entwicklung
.re:	clr.w	escdown
	rts
.pages:	dc.l	fn_outro1,txt_outro1,fn_outro2,txt_outro2,0
.cparts:	dc.l	pf1a,0			; 0.62: Spielfeldpuffer ist nach dem letzten Level frei

;-----------------------------------------------------------------------------
; 0.132 (soleil0815: "Outtakes aus der Entwicklung - meine Flueche, deine Antworten, die alten Grafiken"): nach dem
; Abspann kleine Szenen - oben ein Trickfilm (bis zu 4 Bilder, wechseln alle 8 Bilder in scr_effects), unten der
; eingetippte Wortwechsel. Feuer: naechste Szene, ESC: Schluss. Bild 0 liegt in scrbuf (dort steht auch der Text),
; die weiteren im freien Spielfeldpuffer pf1b.
run_outtakes:
	bsr	scr_init		; Zeiger stehen noch auf der Abspann-Rolle - zurueck auf scrbuf (oben und Textbereich)
	lea	otpages,a5
.pg:	move.l	(a5)+,d0
	beq	.x
	move.l	d0,a0
	move.w	(a5)+,d4
	move.l	(a5)+,a4
	movem.l	d4/a4-a5,-(sp)
	moveq	#0,d0
	bsr	scr_fade
	lea	.parts(pc),a1		; 0.151: Teileliste genau so lang wie die Datei (Bild 0 + Palette + weitere Bilder) -
	lea	otparts,a3		; beim Entpacken aus dem Vorrat gibt es kein Dateiende, das den Rest abschneidet
	move.l	(a1)+,(a3)+
	move.l	(a1)+,(a3)+
	move.w	d4,d1
	subq.w	#2,d1
	bmi.s	.p0
.p1:	move.l	(a1)+,(a3)+
	dbf	d1,.p1
.p0:	clr.l	(a3)
	lea	otparts,a3
	bsr	pc_read			; 0.151: aus dem Vorrat
	movem.l	(sp)+,d4/a4-a5
	clr.w	otk
	clr.w	otc
	move.w	d4,otn
	movem.l	a4-a5,-(sp)
	bsr	scr_on
	bsr	scr_fadein
	move.l	(sp),a0
	move.w	#164,d1
	bsr	scr_type		; Feuer beim Tippen: gleich die naechste Szene
	tst.w	d0
	bne.s	.fo
	move.w	#230,d7			; stehen lassen (Feuer: weiter, ESC: Schluss)
.w:	bsr	scr_frame
	btst	#4,d0
	bne.s	.fo
	tst.w	escdown
	bne.s	.fo
	dbf	d7,.w
.fo:	bsr	scr_fadeout
	movem.l	(sp)+,a4-a5
	clr.w	otn
	move.l	#scrbuf,d0
	bsr	scr_top
	tst.w	escdown
	bne.s	.x
.rl:	bsr	scr_frame		; Feuer loslassen
	btst	#4,d0
	bne.s	.rl
	bra	.pg
.x:	clr.w	otn
	rts
.parts:	dc.l	scrbuf,scrpal,pf1b,pf1b+SCRBUF,pf1b+2*SCRBUF,0

; Trickfilm der Outtakes weiterschalten (aus scr_effects, jedes Bild)
ot_anim:
	tst.w	otn
	beq.s	.x
	addq.w	#1,otc
	cmp.w	#8,otc
	blo.s	.x
	clr.w	otc
	movem.l	d0-d1/a0,-(sp)
	move.w	otk,d0
	addq.w	#1,d0
	cmp.w	otn,d0
	blo.s	.k
	moveq	#0,d0
.k:	move.w	d0,otk
	move.l	#scrbuf,d1
	tst.w	d0
	beq.s	.t
	subq.w	#1,d0
	mulu.w	#SCRBUF&$ffff,d0
	add.l	#pf1b,d0
	move.l	d0,d1
.t:	move.l	d1,d0
	bsr	scr_top
	movem.l	(sp)+,d0-d1/a0
.x:	rts

; 0.98 (soleil0815): Zwischensequenz nach einem Boss - Bild + eingetippter Text wie im Intro. d0 = 0..2
run_cutscene:
	ifd	DEMO
	rts
	endif
	movem.l	d0-d7/a0-a6,-(sp)
	lsl.w	#3,d0
	lea	.cs(pc),a5
	add.w	d0,a5
	bsr	mus_quiet
	clr.w	atmook
	bsr	scr_init
	move.l	(a5),a0
	move.l	a5,-(sp)
	bsr	scr_load
	bsr	scr_on
	bsr	scr_fadein
	move.l	(sp)+,a5
	move.l	4(a5),a0
	move.w	#164,d1
	bsr	scr_type
	tst.w	d0
	bne.s	.sk
	move.w	#250,d0
	bsr	scr_wait
.sk:	bsr	scr_fadeout
	movem.l	(sp)+,d0-d7/a0-a6
	rts
.cs:	dc.l	fn_szene1,txt_szene1,fn_szene2,txt_szene2,fn_szene3,txt_szene3,fn_szene4,txt_szene4	; 0.125: Absturz
	dc.l	fn_szene5,txt_szene5	; 0.131: Uebergang Tal -> Turm

;=============================================================================
	section	scrdata,data
	include	"build/screens_txt.i"
scrnum:	dc.b	0,0,0,0
	even

	section	scrchip,data_c
font8:	incbin	"build/font8.bin"
	cnop	0,8
	cnop	0,8
; Copperliste: 4 Planes lores, DDF $30 (ein Wort links mehr fuer das weiche Scrollen der Laufschrift)
scrcop:
	dc.w	$01fc,0,$0106,$0020,$010c,$0011
	dc.w	$008e,$2c81,$0090,$2cc1,$01e4,$2100
	dc.w	$0092,$0030,$0094,$00d0,$0104,$0024
scrcop_scroll:
	dc.w	$0102,0,$0108,0,$010a,0
scrcop_bpl:
	dc.w	$0100,$5201
scrcop_spr:
	dc.w	$0120,0,$0122,0,$0124,0,$0126,0,$0128,0,$012a,0,$012c,0,$012e,0
	dc.w	$0130,0,$0132,0,$0134,0,$0136,0,$0138,0,$013a,0,$013c,0,$013e,0
scrcop_pt:
	dc.w	$00e0,0,$00e2,0,$00e4,0,$00e6,0,$00e8,0,$00ea,0,$00ec,0,$00ee,0,$00f0,0,$00f2,0
	ifd	PERF
	dc.w	$0106,$0000		; Testfassung: Rand sichtbar (zeigt verlorene Bilder)
	else
	dc.w	$0106,$0020
	endif
scrcop_hi:
N	set	0
	rept	32
	dc.w	$0180+N*2,0
N	set	N+1
	endr
	dc.w	$0106,$0220
N	set	0
	rept	32
	dc.w	$0180+N*2,0
N	set	N+1
	endr
	dc.w	$0106,$0020
	; ab Bildzeile 152 immer der Textbereich aus scrbuf - oben kann so ein zweites Bild laufen (Kamerafahrt, Animation)
	dc.w	(($2c+SCR_SPLIT)<<8)|$07,$fffe
scrcop_pt2:
	dc.w	$00e0,0,$00e2,0,$00e4,0,$00e6,0,$00e8,0,$00ea,0,$00ec,0,$00ee,0,$00f0,0,$00f2,0
	; unterhalb des Bildes: im Titel eine Zeile mit Copyright und Version (1.0, wo frueher die Laufschrift lief)
	dc.w	$ffdf,$fffe
	dc.w	((SCR_BAND&$ff)<<8)|$07,$fffe
	dc.w	$0100,$0201
scrcop_band:
	dc.w	$00e0,0,$00e2,0,$0102,0,$0108,0
	dc.w	$0180,0
	dc.w	(((SCR_BAND+6)&$ff)<<8)|$07,$fffe,$0182,$0ffc
	dc.w	(((SCR_BAND+7)&$ff)<<8)|$07,$fffe,$0182,$0fd8
	dc.w	(((SCR_BAND+8)&$ff)<<8)|$07,$fffe,$0182,$0fc6
	dc.w	(((SCR_BAND+9)&$ff)<<8)|$07,$fffe,$0182,$0fa3
	dc.w	(((SCR_BAND+10)&$ff)<<8)|$07,$fffe,$0182,$0f92
	dc.w	(((SCR_BAND+11)&$ff)<<8)|$07,$fffe,$0182,$0f82
	dc.w	(((SCR_BAND+12)&$ff)<<8)|$07,$fffe,$0182,$0d61
	dc.w	(((SCR_BAND+13)&$ff)<<8)|$07,$fffe,$0182,$0c41
	dc.w	(((SCR_BAND+16)&$ff)<<8)|$07,$fffe
	dc.w	$0100,$0201
	dc.w	$ffff,$fffe

	section	verchip,bss_c
verbuf:		ds.b	SCR_ROWB*20	; 1.0: Band unter dem Titelbild (Copyright, Version)

	section	scrbss,bss
fetitle:	ds.w	1
otn:		ds.w	1		; 0.132: Outtakes - Bilder im Trickfilm (0 = keiner)
otk:		ds.w	1
otc:		ds.w	1		; 0.127: Titel ohne Vorspann (ESC -> YES)
scrpal:		ds.b	32*3
scrtime:	ds.w	1
scrlast:	ds.w	1
scrshd:		ds.w	64		; 0.99: Farben fuer scr_apply (32 hi, 32 lo)
scrshdf:	ds.w	1
menusel:	ds.w	1
scrtrans:	ds.w	1		; 0.164k: Titelmenue - Texte durchsichtig (Hintergrund aus SCRBK)
quitask:	ds.w	1		; 0.140: QUIT-Abfrage (0 aus, 1 NO, 2 YES, 3 Neustart-Hinweis)
hstst:		ds.w	1		; 0.164 Testfassung HSTEST
conts:		ds.w	1

; 0.89b Speicher: die Bildschirme von Vorspann, Titel, Continue und Abspann liegen im Vordergrundpuffer pf1a -
; der wird nur im Spiel gebraucht, und nach jedem dieser Bildschirme wird das Level ohnehin neu geladen (99 KB frei)
scrbuf	equ	pf1a
scrbuf2	equ	pf1a+SCRBUF
SCRBK	equ	musbufB+8192		; 0.164k: Sicherung des Titelbilds (Platz der Sperren-Grafik, im Titel frei)
	if	2*SCRBUF>PF1SIZE
	fail	"Bildschirmpuffer passen nicht in pf1a"
	endif
	section	scrchipbss,bss_c
scrfx:		ds.w	1
pc_n:		ds.w	1
pc_try:		ds.w	1
scrslow:	ds.w	1
mfout:		ds.w	1
padneed:	ds.w	1		; 0.164i: Start ohne CD32-Pad versucht
pc_tab:		ds.l	2*PCMAX
pc_list:	ds.l	1
otparts:	ds.l	6
pc_area:	ds.l	6		; 0.157: drei Bereiche (Anfang, Ende)
scrfxt:		ds.w	1
