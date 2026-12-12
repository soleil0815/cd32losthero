;=============================================================================
; 0.96: Erklaer-Tafel (soleil0815: "was macht das, welche Taste?") - beim Aufnehmen einer Faehigkeit und beim
; ersten verriegelten Schott. Das Spiel haelt an, die Tafel steht aus den 5 Sprites oben in der Mitte
; (160 x 72 Zeilen, Schrift aus font8). Feuer oder Springen (nach einer halben Sekunde) schliesst sie.
; Speicher: Musikpuffer B (in den Lauf-Leveln frei), hinter Karte und Gesehen-Feld.
;=============================================================================
	section	code,code
PNLINES		equ	72
PNSPB		equ	8+PNLINES*8+8
PNY		equ	40

; Sprite-Puffer der Tafel -> a4
pn_base:
	bsr	map_base
	lea	MAPNS*MAPSPB+512(a0),a4
	rts

; nach jedem Doppelbild: Tafel angefordert?
panel_check:
	move.w	panelreq,d0
	beq.s	.x
	clr.w	panelreq
	tst.w	lmode
	bne.s	.x
	tst.w	gstate
	bne.s	.x
	cmp.w	#GURUPNL,d0		; 0.135: Guru Meditation (Endboss) - 0.140: eigene Nummer (8 war die erste
	beq	guru_show		; Datentafel in 1-1: dort kam die Absturz-Tafel statt des Texts)
	bra	panel_show
.x:	rts

;-----------------------------------------------------------------------------
; 0.135 (soleil0815: "die Guru Meditation, kurz vor der Explosion vom Endboss - als Gag"): das Spiel steht, oben
; die rote Absturz-Tafel des Amiga mit blinkendem Rahmen, nach drei Sekunden geht es weiter (nur ein Bild -
; der Rechner stuerzt nicht ab). Gleiche Sprite-Tafel wie die Erklaer-Tafel, schwarz mit rotem Rand und Text.
GUY		equ	6
GURUPNL		equ	99		; 0.140: Tafelnummer des Gags (Datentafeln 8 + Abschnitt*3 + n reichen bis 43)
guru_show:
	move.w	#-1,gurudone		; 1.0: wirklich gezeigt
	movem.l	d0-d7/a0-a6,-(sp)
	lea	CUSTOM,a6
	move.w	sndbdie,-(sp)		; still wie ein echter Absturz - der Todesschrei kommt erst mit der Explosion
	clr.w	sndbdie
	move.w	#PNSPB,pnstr
	bsr	pn_base
	move.l	a4,a1
	move.w	#SPRX0+MAPX,d0
	moveq	#MAPNS-1,d7
.hd:	movem.l	d0/d7/a1,-(sp)
	move.w	#SPRY0+GUY,d1
	move.w	d1,d2
	add.w	#PNLINES,d2
	bsr	mkctl
	move.w	d3,4(a1)
	clr.w	2(a1)
	clr.w	6(a1)
	swap	d3
	move.w	d3,(a1)
	lea	8(a1),a2
	move.w	#PNLINES-1,d5
.bg:	move.l	#-1,(a2)+		; A = 1 (schwarzer Grund)
	clr.l	(a2)+
	dbf	d5,.bg
	clr.l	(a2)+
	clr.l	(a2)
	movem.l	(sp)+,d0/d7/a1
	add.w	#32,d0
	lea	PNSPB(a1),a1
	dbf	d7,.hd
	moveq	#3,d4			; Rahmen 4 Pixel breit (Farbe 2, blinkt)
.rh:	move.w	d4,d6
	bsr	pn_hline
	move.w	#PNLINES-1,d6
	sub.w	d4,d6
	bsr	pn_hline
	dbf	d4,.rh
	move.l	a4,a1
	move.w	#PNLINES-1,d5
	lea	8(a1),a2
	lea	(MAPNS-1)*PNSPB+8(a1),a3
.sd:	and.b	#$0f,(a2)
	or.b	#$f0,4(a2)
	and.b	#$f0,3(a3)
	or.b	#$0f,7(a3)
	addq.l	#8,a2
	addq.l	#8,a3
	dbf	d5,.sd
	lea	.txt(pc),a5		; Text in Rot (Farbe 3)
	moveq	#9,d6
	moveq	#3,d5
.tl:	tst.b	(a5)
	beq.s	.td
	move.l	a5,a0
	bsr	pn_text
.sk:	tst.b	(a5)+
	bne.s	.sk
	add.w	#10,d6
	cmp.w	#39,d6			; Abstand vor den Guru-Zeilen
	bne.s	.tl
	addq.w	#4,d6
	bra.s	.tl
.td:	bsr	waitvbl
	lea	.pal1(pc),a0
	bsr	map_colors
	move.l	a4,a0
	lea	copper+COP_SPR,a1
	moveq	#MAPNS-1,d7
.sp:	move.l	a0,d0
	swap	d0
	move.w	d0,2(a1)
	swap	d0
	move.w	d0,6(a1)
	addq.l	#8,a1
	lea	PNSPB(a0),a0
	dbf	d7,.sp
	move.w	#150,d6			; drei Sekunden
.lp:	bsr	waitvbl
	bsr	sound_tick
	bsr	read_input
	move.w	d6,d0			; Rahmen blinkt im Takt des echten Gurus (knapp eine Sekunde)
	and.w	#63,d0
	cmp.w	#32,d0
	bne.s	.b1
	lea	.pal0(pc),a0
	bsr	map_colors
.b1:	tst.w	d0
	bne.s	.b2
	lea	.pal1(pc),a0
	bsr	map_colors
.b2:	dbf	d6,.lp
	bsr	waitvbl
	lea	copper+COP_SPR,a1
	move.l	#nullspr,d0
	moveq	#MAPNS-1,d7
.ns:	swap	d0
	move.w	d0,2(a1)
	swap	d0
	move.w	d0,6(a1)
	addq.l	#8,a1
	dbf	d7,.ns
	move.l	lv_pal,a0
	lea	33*4(a0),a0
	moveq	#0,d7
	bsr	map_colors2
	move.w	(sp)+,sndbdie
	movem.l	(sp)+,d0-d7/a0-a6
	rts
.pal1:	dc.w	$0000,$0000,$0f00,$0000,$0f00,$0000	; hi,lo: Grund schwarz, Rahmen rot, Schrift rot
.pal0:	dc.w	$0000,$0000,$0000,$0000,$0f00,$0000	; Rahmen aus
.txt:	dc.b	"SOFTWARE FAILURE.",0,"PRESS LEFT MOUSE",0,"BUTTON TO CONTINUE",0
	dc.b	"GURU MEDITATION",0,"8000000B.0000AAC0",0,0
	even

; d0 = 1..6 Faehigkeit+1, 7 Schott-Tuer
panel_show:
	movem.l	d0-d7/a0-a6,-(sp)
	lea	CUSTOM,a6
	subq.w	#1,d0
	lsl.w	#2,d0
	lea	pntexts(pc),a0
	move.l	(a0,d0.w),a5		; Texte (Titel, Zeilen, 0)
	move.l	a5,d1			; 0.125: keine Tafel unter dieser Nummer - nichts zeigen
	bne.s	.has
	movem.l	(sp)+,d0-d7/a0-a6
	rts
.has:
	move.w	#PNSPB,pnstr
	bsr	pn_base
	; Koepfe, Hintergrund (Grundfarbe), Ende
	move.l	a4,a1
	move.w	#SPRX0+MAPX,d0
	moveq	#MAPNS-1,d7
.hd:	movem.l	d0/d7/a1,-(sp)
	move.w	#SPRY0+PNY,d1
	move.w	d1,d2
	add.w	#PNLINES,d2
	bsr	mkctl
	move.w	d3,4(a1)
	clr.w	2(a1)
	clr.w	6(a1)
	swap	d3
	move.w	d3,(a1)
	lea	8(a1),a2
	move.w	#PNLINES-1,d5
.bg:	move.l	#-1,(a2)+		; A = 1 (Grund)
	clr.l	(a2)+			; B = 0
	dbf	d5,.bg
	clr.l	(a2)+
	clr.l	(a2)
	movem.l	(sp)+,d0/d7/a1
	add.w	#32,d0
	lea	PNSPB(a1),a1
	dbf	d7,.hd
	; Rahmen: oberste/unterste Zeile und Seiten in Weg-Farbe (A 0, B 1)
	moveq	#0,d6
	bsr	pn_hline
	move.w	#PNLINES-1,d6
	bsr	pn_hline
	move.l	a4,a1
	move.w	#PNLINES-1,d5
	lea	8(a1),a2
	lea	(MAPNS-1)*PNSPB+8(a1),a3
.sd:	bclr	#7,(a2)
	bset	#7,4(a2)
	bclr	#0,3(a3)
	bset	#0,7(a3)
	addq.l	#8,a2
	addq.l	#8,a3
	dbf	d5,.sd
	; Text: erste Zeile Titel (cyan), dann Zeilen (gelb)
	moveq	#4,d6			; Zeile
	moveq	#2,d5			; Farbe 2 = cyan
.tl:	tst.b	(a5)
	beq.s	.td
	move.l	a5,a0
	bsr	pn_text
.sk:	tst.b	(a5)+
	bne.s	.sk
	add.w	#10,d6
	moveq	#3,d5
	cmp.w	#PNLINES-9,d6
	blt.s	.tl
.td:	; zeigen
	bsr	waitvbl
	lea	.pal(pc),a0
	bsr	map_colors
	move.l	a4,a0
	lea	copper+COP_SPR,a1
	moveq	#MAPNS-1,d7
.sp:	move.l	a0,d0
	swap	d0
	move.w	d0,2(a1)
	swap	d0
	move.w	d0,6(a1)
	addq.l	#8,a1
	lea	PNSPB(a0),a0
	dbf	d7,.sp
	moveq	#25,d6			; erst nach einer halben Sekunde schliessbar
	moveq	#-1,d5
.lp:	bsr	waitvbl
	bsr	sound_tick
	bsr	read_input
	ifd	TESTPANEL
	addq.w	#1,d6
	cmp.w	#150,d6
	blt.s	.lp
	bra.s	.zu
	endif
	tst.w	d6
	beq.s	.r
	subq.w	#1,d6
	bra.s	.lp
.r:	move.w	rawinp,d0
	and.w	#$0030,d0		; Feuer oder Springen
	tst.w	d5
	beq.s	.ed
	tst.w	d0
	bne.s	.lp
	moveq	#0,d5
	bra.s	.lp
.ed:	tst.w	d0
	beq.s	.lp
.zu:	bsr	waitvbl
	lea	copper+COP_SPR,a1
	move.l	#nullspr,d0
	moveq	#MAPNS-1,d7
.ns:	swap	d0
	move.w	d0,2(a1)
	swap	d0
	move.w	d0,6(a1)
	addq.l	#8,a1
	dbf	d7,.ns
	move.l	lv_pal,a0
	lea	33*4(a0),a0
	moveq	#0,d7
	bsr	map_colors2
	movem.l	(sp)+,d0-d7/a0-a6
	rts
.pal:	dc.w	$0123,$0306,$04bd,$06e6,$0fe6,$0f6a		; 0.111: Gelb heller (besser lesbar)

; Zeile d6 aller 5 Sprites in Weg-Farbe (A 0, B -1)
pn_hline:
	move.l	a4,a1
	move.w	d6,d0
	lsl.w	#3,d0
	lea	8(a1,d0.w),a1
	moveq	#MAPNS-1,d0
.h:	clr.l	(a1)
	move.l	#-1,4(a1)
	lea	PNSPB(a1),a1
	dbf	d0,.h
	rts

; Text a0 (0-Ende, hoechstens 19 Zeichen) mittig in Zeile d6 (8 Zeilen hoch), Farbe d5 (2 cyan, 3 gelb)
pn_text:
	movem.l	d0-d7/a0-a3,-(sp)
	move.l	a0,a1
	moveq	#0,d0
.len:	tst.b	(a1)+
	beq.s	.l2
	addq.w	#1,d0
	bra.s	.len
.l2:	moveq	#20,d4
	sub.w	d0,d4
	lsr.w	#1,d4			; erste Spalte (8 Pixel)
pn_text_go:
.ch:	moveq	#0,d3
	move.b	(a0)+,d3
	beq.s	.x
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
	move.w	d4,d1			; Sprite = Spalte / 4, Byte = Spalte & 3
	lsr.w	#2,d1
	mulu.w	pnstr,d1
	move.l	a4,a3
	add.l	d1,a3
	move.w	d4,d1
	and.w	#3,d1
	add.w	d1,a3
	move.w	d6,d1
	lsl.w	#3,d1
	lea	8(a3,d1.w),a3
	moveq	#7,d7
.row:	move.b	(a2)+,d1
	cmp.w	#2,d5
	bne.s	.y
	not.b	d1			; cyan: A = 0 unter der Schrift
	and.b	d1,(a3)
	not.b	d1
.y:	or.b	d1,4(a3)		; B = 1 unter der Schrift
	addq.l	#8,a3
	dbf	d7,.row
	addq.w	#1,d4
	bra.s	.ch
.x:	movem.l	(sp)+,d0-d7/a0-a3
	rts

;-----------------------------------------------------------------------------
; 0.106 (soleil0815: "die Bilanz groesser in der Mitte"): am Abschnittsende steht die Bilanz gross in der Bildmitte,
; waehrend der Aufzug hinabfaehrt (bzw. nach dem Boss) - das Spiel laeuft weiter. Gleiche Tafel wie oben
; (5 Sprites, 160 x 72), Ziffern doppelt so gross. d0/d1 = Geheimraeume gefunden/gesamt, d2/d3 = Kapseln.
PNYS		equ	(GH-PNLINES)/2
stat_show:
	movem.l	d0-d7/a0-a6,-(sp)
	lea	CUSTOM,a6
	lea	statn2,a0
	movem.w	d0-d3,(a0)
	move.w	#PNSPB,pnstr
	bsr	pn_base
	move.l	a4,a1
	move.w	#SPRX0+MAPX,d0
	moveq	#MAPNS-1,d7
.hd:	movem.l	d0/d7/a1,-(sp)
	move.w	#SPRY0+PNYS,d1
	move.w	d1,d2
	add.w	#PNLINES,d2
	bsr	mkctl
	move.w	d3,4(a1)
	clr.w	2(a1)
	clr.w	6(a1)
	swap	d3
	move.w	d3,(a1)
	lea	8(a1),a2
	move.w	#PNLINES-1,d5
.bg:	move.l	#-1,(a2)+
	clr.l	(a2)+
	dbf	d5,.bg
	clr.l	(a2)+
	clr.l	(a2)
	movem.l	(sp)+,d0/d7/a1
	add.w	#32,d0
	lea	PNSPB(a1),a1
	dbf	d7,.hd
	moveq	#0,d6
	bsr	pn_hline
	move.w	#PNLINES-1,d6
	bsr	pn_hline
	move.l	a4,a1
	move.w	#PNLINES-1,d5
	lea	8(a1),a2
	lea	(MAPNS-1)*PNSPB+8(a1),a3
.sd:	bclr	#7,(a2)
	bset	#7,4(a2)
	bclr	#0,3(a3)
	bset	#0,7(a3)
	addq.l	#8,a2
	addq.l	#8,a3
	dbf	d5,.sd
	lea	.ti(pc),a0		; Titel
	moveq	#5,d6
	moveq	#2,d5
	bsr	pn_text
	lea	statn2,a6		; links Geheimraeume, rechts Kapseln (fehlt eine Art: mittig)
	moveq	#0,d7			; Spalte der Haelfte: 0 / 10
	tst.w	2(a6)
	beq.s	.it
	tst.w	6(a6)
	bne.s	.two
	moveq	#5,d7
.two:	lea	.ls(pc),a0
	move.w	(a6),d0
	move.w	2(a6),d1
	bsr	.one
	moveq	#10,d7
.it:	tst.w	6(a6)
	beq.s	.on
	tst.w	2(a6)
	bne.s	.i2
	moveq	#5,d7
.i2:	lea	.li(pc),a0
	move.w	4(a6),d0
	move.w	6(a6),d1
	bsr	.one
.on:	move.l	lv_pal,a0		; Farben in die Level-Palette legen (Paletten-Blitze lesen sie neu)
	lea	33*4(a0),a0
	lea	statpal,a1
	moveq	#11,d0
.sv:	move.l	(a0)+,(a1)+
	dbf	d0,.sv
	move.l	lv_pal,a1
	lea	33*4(a1),a1
	moveq	#2,d2			; drei Sprite-Gruppen
.pg:	lea	.pal(pc),a0
	moveq	#2,d1
.pc:	move.l	(a0)+,(a1)+
	dbf	d1,.pc
	addq.l	#4,a1
	dbf	d2,.pg
	lea	CUSTOM,a6
	bsr	waitvbl
	move.l	lv_pal,a0
	lea	33*4(a0),a0
	moveq	#0,d7
	bsr	map_colors2
	move.l	a4,a0
	lea	copper+COP_SPR,a1
	moveq	#MAPNS-1,d7
.sp:	move.l	a0,d0
	swap	d0
	move.w	d0,2(a1)
	swap	d0
	move.w	d0,6(a1)
	addq.l	#8,a1
	lea	PNSPB(a0),a0
	dbf	d7,.sp
	move.w	#1,statshow
	movem.l	(sp)+,d0-d7/a0-a6
	rts
; eine Haelfte ab Spalte d7: Bezeichnung a0 (Zeile 22), darunter "x/y" doppelt gross (Zeile 38), alles gefunden: cyan
.one:	movem.l	d0-d1,-(sp)
	moveq	#22,d6
	moveq	#3,d5
	move.w	d7,d4
	bsr	pn_textat
	movem.l	(sp)+,d0-d1
	lea	statxt,a0
	add.b	#"0",d0
	move.b	d0,(a0)
	move.b	#"/",1(a0)
	add.b	#"0",d1
	move.b	d1,2(a0)
	clr.b	3(a0)
	moveq	#3,d5
	sub.b	#"0",d0
	sub.b	#"0",d1
	cmp.b	d1,d0
	bne.s	.o1
	moveq	#2,d5
.o1:	moveq	#38,d6
	move.w	d7,d4
	addq.w	#2,d4			; 3 Zeichen zu 16 Pixeln mittig in 10 Spalten
	bra	pn_big
.ti:	dc.b	"SECTION CLEAR",0
.ls:	dc.b	"SECRETS",0
.li:	dc.b	"ITEMS",0
	even
.pal:	dc.w	$0123,$0306,$04bd,$06e6,$0fe6,$0f6a		; 0.111: Gelb heller (besser lesbar)

; 0.107 (soleil0815: "die Bilanz blendet zu schnell weg"): Zeile "PRESS FIRE" (d0 = 1) zeigen bzw. loeschen (d0 = 0)
stat_blink:
	movem.l	d0-d7/a0-a4,-(sp)
	move.w	d0,d7
	bsr	pn_base
	moveq	#57,d6
.cl:	move.l	a4,a1
	move.w	d6,d0
	lsl.w	#3,d0
	lea	8(a1,d0.w),a1
	bclr	#7,(a1)			; linker Rahmen
	moveq	#MAPNS-1,d0
.c2:	move.l	#-1,(a1)
	clr.l	4(a1)
	tst.w	d0
	bne.s	.c3
	bclr	#0,3(a1)		; rechter Rahmen
	bset	#0,7(a1)
.c3:	lea	PNSPB(a1),a1
	dbf	d0,.c2
	move.l	a4,a1			; linker Rahmen (erste Spalte)
	move.w	d6,d0
	lsl.w	#3,d0
	lea	8(a1,d0.w),a1
	bclr	#7,(a1)
	bset	#7,4(a1)
	addq.w	#1,d6
	cmp.w	#67,d6
	blt.s	.cl
	tst.w	d7
	beq.s	.x
	lea	.t(pc),a0
	moveq	#58,d6
	moveq	#2,d5
	bsr	pn_text
.x:	movem.l	(sp)+,d0-d7/a0-a4
	rts
.t:	dc.b	"PRESS FIRE",0
	even

stat_hide:
	tst.w	statshow
	beq.s	.x
	movem.l	d0-d7/a0-a1/a6,-(sp)
	lea	CUSTOM,a6
	clr.w	statshow
	bsr	waitvbl
	lea	copper+COP_SPR,a1
	move.l	#nullspr,d0
	moveq	#MAPNS-1,d7
.ns:	swap	d0
	move.w	d0,2(a1)
	swap	d0
	move.w	d0,6(a1)
	addq.l	#8,a1
	dbf	d7,.ns
	move.l	lv_pal,a0		; Level-Palette zurueck
	lea	33*4(a0),a0
	lea	statpal,a1
	moveq	#11,d0
.rs:	move.l	(a1)+,(a0)+
	dbf	d0,.rs
	move.l	lv_pal,a0
	lea	33*4(a0),a0
	moveq	#0,d7
	bsr	map_colors2
	movem.l	(sp)+,d0-d7/a0-a1/a6
.x:	rts

; Text a0 ab Spalte d4 (in der Haelfte mittig: d4 + (10 - Laenge) / 2), Zeile d6, Farbe d5
pn_textat:
	movem.l	d0-d7/a0-a3,-(sp)
	move.l	a0,a1
	moveq	#0,d0
.len:	tst.b	(a1)+
	beq.s	.l2
	addq.w	#1,d0
	bra.s	.len
.l2:	moveq	#10,d1
	sub.w	d0,d1
	lsr.w	#1,d1
	add.w	d1,d4
	bra	pn_text_go

; Text a0 doppelt gross (16 x 16 je Zeichen) ab Spalte d4, Zeile d6, Farbe d5
pn_big:
	movem.l	d0-d7/a0-a3,-(sp)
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
	moveq	#0,d7			; Zeichenzeile
.row:	move.b	(a2)+,d1
	moveq	#0,d2			; Bits verdoppeln
	moveq	#7,d3
.e:	add.w	d2,d2
	add.w	d2,d2
	btst	d3,d1
	beq.s	.e0
	or.w	#3,d2
.e0:	dbf	d3,.e
	move.w	d7,d0
	add.w	d0,d0
	add.w	d6,d0			; Bildschirmzeile
	bsr.s	.put
	addq.w	#1,d0
	bsr.s	.put
	addq.w	#1,d7
	cmp.w	#8,d7
	blt.s	.row
	addq.w	#2,d4
	bra.s	.ch
.x:	movem.l	(sp)+,d0-d7/a0-a3
	rts
.put:	movem.l	d0-d4,-(sp)		; Wort d2 in Zeile d0 ab Spalte d4 (zwei Bytes, ggf. zwei Sprites)
	move.w	d2,d1
	lsr.w	#8,d1
	bsr.s	.pb
	addq.w	#1,d4
	move.b	d2,d1
	bsr.s	.pb
	movem.l	(sp)+,d0-d4
	rts
.pb:	move.w	d4,d3			; Byte d1 an Spalte d4, Zeile d0
	lsr.w	#2,d3
	mulu.w	pnstr,d3
	move.l	a4,a3
	add.l	d3,a3
	move.w	d4,d3
	and.w	#3,d3
	add.w	d3,a3
	move.w	d0,d3
	lsl.w	#3,d3
	lea	8(a3,d3.w),a3
	cmp.w	#2,d5
	bne.s	.py
	not.b	d1
	and.b	d1,(a3)
	not.b	d1
.py:	or.b	d1,4(a3)
	rts

; Texte (Englisch, wie im Spiel). Je Tafel: Titel, Zeilen, 0
pntexts:	dc.l	.t0,.t1,.t2,.t3,.t4,.t5,.t6
	dc.l	.d0,.d1,.d2,.d3,.d4,0,.d6,.d7,.d8,.d9,.d10,.d11,.d12,.d13,.d14,.d15,.d16,.d17
	dc.l	0,0,0,0,0,0,.e0,.e1,.e2,.e3,.e4,.e5	; 0.125: Fluglevel ohne, Tal 1 und 2 (Waffenkiste)
	dc.l	.r0				; 0.164i: 7-1 Reactor - eine Tafel am Anfang
.t0:	dc.b	"SUPER JUMP",0,"JUMP AGAIN IN THE",0,"AIR - HIGHER THAN",0,"BEFORE.",0,"",0,"FIRE: GO ON",0,0
.t1:	dc.b	"AIR DASH",0,"DASH FORWARD, EVEN",0,"IN THE AIR. BREAKS",0,"GLOWING MEMBRANES.",0,"PAD BUTTON R",0,"FIRE: GO ON",0,0
.t2:	dc.b	"ROLL BALL",0,"CURL UP AND ROLL",0,"THROUGH LOW GAPS.",0,"TAP DOWN TWICE",0,"UP OR JUMP: STAND",0,"FIRE: GO ON",0,0
.t3:	dc.b	"GRAPPLING HOOK",0,"LATCH ON TO STEEL",0,"RINGS, SWING UP.",0,"PAD BUTTON L",0,"JUMP: LET GO",0,"FIRE: GO ON",0,0
.t4:	dc.b	"AEGIS SKIN",0,"3 SECONDS SAFE -",0,"WALK THROUGH LASER",0,"FENCES.",0,"PAD BLUE (XBOX B)",0,"FIRE: GO ON",0,0
.t5:	dc.b	"CHAIN BOLT",0,"HITS UP TO 3 FOES",0,"NEAR - OR FLASHES",0,"FORWARD. 20 S LOAD",0,"PAD GREEN",0,"FIRE: GO ON",0,0
.t6:	dc.b	"BULKHEAD DOOR",0,"SEALED THIS SIDE.",0,"FIND THE WAY ROUND",0,"AND OPEN IT FROM",0,"BEHIND: SHORTCUT!",0,"FIRE: GO ON",0,0
; 0.125 (soleil0815: "Datentafeln mit Story, die auch den Weg zeigen"): je Lauf-Abschnitt bis zu drei (8 + Abschnitt*3 + i)
.d0:	dc.b	"LOG 01 - SURVEYOR",0,"THE CAVES WOKE UP",0,"WHEN NEXUS DID.",0,"THE GROWTH SPREADS",0,"EAST - FOLLOW IT",0,"TO THE LIFT.",0,0
.d1:	dc.b	"LOG 02 - MEDIC",0,"CRYSTALS KEEP US",0,"GOING DOWN HERE.",0,"FIND 100 OF THEM",0,"AND YOU GET",0,"ANOTHER LIFE.",0,0
.d2:	dc.b	"LOG 03 - MINER",0,"SOME WALLS ARE",0,"FAKE. SHOOT THE",0,"ODD ONES - WE HID",0,"OUR BEST GEAR",0,"BEHIND THEM.",0,0
.d3:	dc.b	"LOG 04 - SURVEYOR",0,"THE SHAFT DROPS,",0,"THEN CLIMBS BACK",0,"UP. KEEP RIGHT AND",0,"STAY OUT OF THE",0,"GREEN POOLS.",0,0
.d4:	dc.b	"LOG 05 - UNKNOWN",0,"SOMETHING BIG",0,"NESTS AT THE END.",0,"IT OPENS UP ONLY",0,"TO ATTACK - HIT",0,"THE CORE THEN.",0,0
.d6:	dc.b	"LOG 06 - FOREMAN",0,"THE SMELTERS RUN",0,"ON THEIR OWN NOW.",0,"NOBODY ORDERED",0,"IT. KEEP MOVING",0,"RIGHT.",0,0
.d7:	dc.b	"LOG 07 - FOREMAN",0,"LEVERS OPEN THE",0,"GATES AHEAD. IF A",0,"DOOR WON'T MOVE,",0,"LOOK FOR THE",0,"SWITCH NEARBY.",0,0
.d8:	dc.b	"LOG 08 - WELDER",0,"LAVA ONLY SITS",0,"IN THE BASINS.",0,"JUMP THE PITS,",0,"NEVER WADE",0,"THROUGH.",0,0
.d9:	dc.b	"LOG 09 - WELDER",0,"THE LOW TUNNELS",0,"ARE TOO TIGHT",0,"TO WALK. CURL UP",0,"AND ROLL ON",0,"THROUGH.",0,0
.d10:	dc.b	"LOG 10 - FOREMAN",0,"THE COLOSSUS WAS",0,"BUILT TO CARRY",0,"ORE. NOW IT GUARDS",0,"THE CORE. WATCH",0,"IT, THEN DODGE.",0,0
.d11:	dc.b	"WELDER'S NOTE",0,"HUH? WHAT IS THIS",0,"HOOK DOING HERE?",0,"WHAT COULD IT BE",0,"GOOD FOR...?",0,"",0,0	; 0.164n (soleil0815: "Was macht dieser Haken hier? Fuer was koennte der wohl gut sein?")
.d12:	dc.b	"LOG 11 - DR. VALE",0,"NEXUS WAS MEANT",0,"TO HEAL THIS",0,"WORLD. WE GAVE IT",0,"TOO MUCH CONTROL.",0,"THE LIFT IS EAST.",0,0
.d13:	dc.b	"SECURITY NOTE",0,"SCANNERS IGNORE",0,"SMALL OBJECTS -",0,"ROLL THROUGH.",0,"TAP DOWN TWICE",0,"TO CURL UP.",0,0
.d14:	dc.b	"LOG 12 - DR. VALE",0,"THE DRONES SWEEP",0,"BACK AND FORTH.",0,"WAIT FOR A GAP",0,"IN THE BEAM - OR",0,"ROLL UNDER IT.",0,0
.d15:	dc.b	"LOG 13 - DR. VALE",0,"THE VAULT FLOODED",0,"WHEN THE PUMPS",0,"FAILED. STAY ON",0,"THE WALKWAYS AND",0,"HEAD EAST.",0,0
.d16:	dc.b	"LOG 14 - DR. VALE",0,"OUR ROBO-EEL",0,"GUARDS NEXUS. IT",0,"DIVES AND RISES",0,"UNDER YOU - MOVE",0,"WHEN IT SPARKS.",0,0
.d17:	dc.b	"LOG 15 - LAST",0,"IF YOU READ THIS,",0,"NEXUS STILL RUNS",0,"BELOW. SHUT IT",0,"DOWN. FINISH WHAT",0,"WE STARTED.",0,0
.e0:	dc.b	"LOG 16 - MICHAEL",0,"THE CRASH TOOK MY",0,"WEAPONS. ONLY THE",0,"EMERGENCY SHIELD",0,"WORKS. FIRE NOW",0,"USES NODES.",0,0	; 0.140
.e1:	dc.b	"RUNE GATE",0,"THREE SOCKETS -",0,"EACH WANTS A RUNE.",0,"SEARCH THE WALLS",0,"FOR THE ORDER.",0,"THEN IT OPENS.",0,0	; 0.164i (soleil0815)
.e2:	dc.b	"MAINTENANCE",0,"THE FLOOR HATCH",0,"RUNS ON NODE",0,"POWER. LIGHT ALL",0,"THREE NODES.",0,"SOME WALLS LIE.",0,0
.e3:	dc.b	"LOG 17 - MICHAEL",0,"WALK INTO A BLOCK",0,"TO PUSH IT ONTO",0,"A PLATE. BLOCKS",0,"ONLY MOVE RIGHT.",0,"STUCK? PULL LEVER.",0,0	; 0.164i (soleil0815: "dass es wirklich jeder kapiert")
.e4:	dc.b	"LOG 18 - MICHAEL",0,"THREE SOCKETS -",0,"EACH WANTS A RUNE.",0,"SEARCH THE WALLS",0,"FOR THE ORDER.",0,"THEN IT OPENS.",0,0	; 0.164i (soleil0815)
	even
.r0:	dc.b	"REACTOR CONTROL",0,"SHUT GATES OPEN",0,"WITH SWITCHES AND",0,"PLATES. PUSH THE",0,"CRATES ONTO THEM,",0,"LIGHT EVERY NODE.",0,0
	even
.e5:	dc.b	"WEAPON CRATE",0,"YOUR GEAR IS IN",0,"THIS CRATE. OPEN",0,"THE RUNE GATE,",0,"THEN TOUCH IT.",0,0
	even

	section	panelbss,bss
panelreq:	ds.w	1
pnstr:		ds.w	1
doorhelp:	ds.w	1
statshow:	ds.w	1		; 0.106: Bilanz-Tafel steht
statn2:		ds.w	4
statxt:		ds.b	8
statpal:	ds.l	12
