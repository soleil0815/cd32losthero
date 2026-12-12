;=============================================================================
; 0.94: Stimmungs-Deko in den Lauf-Leveln (soleil0815s Gemini-Bilder, liegen im Musikpuffer A)
; Tabelle je Level (lv_deco), je Eintrag 5 Worte: Art, x, y, p, q (Pixel)
;   1 Tropfen   (y = Deckenunterkante, p = Boden, q = Fallbilder)
;   2 Sporen    (schweben)                 3 Dampf (y = Bodenoberkante, Rohr 2 Kacheln breit)
;   4 Funken    (unter der Decke)          5 Glut-Tiegel (wie Tropfen; der Tropfen verbrennt: 2 Schaden)
;   6 (frei, 0.129)                          7 Fledermaus (einmal: fliegt ab und zu durchs Bild)
; Die Deko wird als letztes gezeichnet - ueber dem Blitter-Budget faellt sie zuerst weg.
;=============================================================================
	section	code,code
DECOREC	equ	10

deco_world:
	tst.w	lmode
	bne	.x0
	move.l	lv_deco,d0
	beq	.x0
	move.l	d0,a3
	tst.w	(a3)
	beq	.x0
	movem.l	d0-d7/a0-a4,-(sp)
.l:	move.w	(a3),d0
	beq	.end
	cmp.w	#7,d0
	beq	.bat
	move.w	2(a3),d1		; grob ausserhalb des Bildes? (eine Bildschirmbreite Rand)
	move.w	camx,d2
	sub.w	#64,d2
	cmp.w	d2,d1
	blt	.nx
	add.w	#320+96,d2
	cmp.w	d2,d1
	bgt	.nx
	move.w	frame,d7		; eigener Takt je Stelle
	move.w	2(a3),d2
	lsr.w	#3,d2
	add.w	d2,d7
	cmp.w	#1,d0
	beq	.drip
	cmp.w	#2,d0
	bne.s	.nsp
	tst.w	bossdraw		; 1.0 (soleil0815: "gruene Stueckchen links" im Skorpionkampf): keine Sporen in der
	bne	.nx			; Bossarena - am Rand sahen sie wie ein Grafikfehler aus
	bra	.spore
.nsp:
	cmp.w	#3,d0
	beq	.steam
	cmp.w	#4,d0
	beq	.spark
	cmp.w	#5,d0
	beq	.glut
	cmp.w	#8,d0
	beq	.lever
	cmp.w	#9,d0
	beq	.lift
	cmp.w	#10,d0
	beq	.hsign
	cmp.w	#11,d0
	beq	.cable
	cmp.w	#12,d0
	beq	.alamp
	bra	.nx			; 0.129: Art 6 (Warnlicht an Sperren) gibt es nicht mehr
	; ---- 12 Warnleuchte am Hinterhalt (0.112): steht still, dreht sich schnell, solange der Hinterhalt hier laeuft ----
.alamp:	moveq	#0,d7
	tst.w	ambwarn
	bne.s	.al1
	tst.w	ambn
	beq.s	.al2
.al1:	move.w	2(a3),d0
	sub.w	ambhx,d0
	bpl.s	.al3
	neg.w	d0
.al3:	cmp.w	#320,d0
	bgt.s	.al2
	move.w	frame,d7
	lsr.w	#1,d7
	and.w	#3,d7
.al2:	mulu.w	#DC_WARN_1_D-DC_WARN_0_D,d7
	lea	musbufA+DC_WARN_0_D,a0
	lea	musbufA+DC_WARN_0_M,a1
	add.l	d7,a0
	add.l	d7,a1
	move.w	2(a3),d0
	move.w	4(a3),d1
	moveq	#DC_WARN_WW,d2
	moveq	#DC_WARN_H,d3
	bsr	mvbob
	bra	.nx
	; ---- 9 Aufzug (0.102, soleil0815s Bild): Ausgang am Ende der ersten Abschnitte - geht auf, wenn der Held kommt ----
.lift:	move.w	2(a3),liftx		; 0.103: fuer den Abgang (exit_tick)
	move.w	4(a3),lifty
	moveq	#0,d6
	cmp.w	#2,exitseq		; Held ist drin: Tuer zu
	beq.s	.lf2
	tst.w	gstate
	bne.s	.lf1
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#22,d0
	sub.w	2(a3),d0
	add.w	#96,d0
	bmi.s	.lf2
.lf1:	moveq	#1,d6
.lf2:	mulu.w	#DC_LIFT_1_D-DC_LIFT_0_D,d6
	lea	musbufA+DC_LIFT_0_D,a0
	lea	musbufA+DC_LIFT_0_M,a1
	add.l	d6,a0
	add.l	d6,a1
	move.w	2(a3),d0
	move.w	4(a3),d1
	moveq	#DC_LIFT_WW,d2
	moveq	#DC_LIFT_H,d3
	bsr	mvbob
	bra	.nx
	; ---- 11 Stromkasten links am Becken, Kabel ins Wasser (0.111), Blitze ueber die Oberflaeche ----
.cable:	moveq	#2,d6			; 0.112: Kasten zerschossen -> Bild 2 (Lampe aus, verrusst, keine Funken)
	tst.w	6(a3)
	bmi.s	.cbd
	move.w	d7,d6
	lsr.w	#2,d6
	and.w	#1,d6			; Bild 0/1: Lampe blinkt, Funken wechseln
.cbd:
	mulu.w	#RB_CABLE_STEP,d6
	lea	musbufB+RB_OFS+RB_CABLE,a0
	add.l	d6,a0
	lea	RB_CABLE_MOFS(a0),a1
	move.w	2(a3),d0
	move.w	4(a3),d1
	moveq	#RB_CABLE_WW,d2
	moveq	#RB_CABLE_H,d3
	bsr	mvbob
	tst.w	6(a3)			; 0.112: Strom aus - keine Blitze mehr
	bmi	.nx
	btst	#3,d7			; Blitze ueber das Becken: an, aus (flackert)
	beq	.nx
	moveq	#1,d5
.cb1:	move.w	d7,d6
	add.w	d5,d6
	and.w	#3,d6
	mulu.w	#BOLT_1_D-BOLT_0_D,d6
	lea	bobgfx+BOLT_0_D,a0
	lea	bobgfx+BOLT_0_M,a1
	add.l	d6,a0
	add.l	d6,a1
	move.w	2(a3),d0
	add.w	#16,d0			; 0.111: Becken beginnt 16 Pixel rechts vom Kasten
	tst.w	d5
	bne.s	.cb2
	move.w	8(a3),d6		; 0.112: zweiter Blitz am rechten Ende (q = Beckenbreite)
	sub.w	#32,d6
	add.w	d6,d0
.cb2:	move.w	4(a3),d1
	add.w	#30,d1
	moveq	#BOLT_WW,d2
	moveq	#BOLT_H,d3
	movem.l	d5/d7,-(sp)
	bsr	mvbob
	movem.l	(sp)+,d5/d7
	dbf	d5,.cb1
	bra	.nx
	; ---- 10 Warnschild (0.102): Saeure / Flut, Licht blinkt ----
.hsign:	moveq	#0,d6
	btst	#4,frame+1
	beq.s	.hs1
	moveq	#1,d6
.hs1:	mulu.w	#DC_HSIGN_1_D-DC_HSIGN_0_D,d6
	lea	musbufA+DC_HSIGN_0_D,a0
	lea	musbufA+DC_HSIGN_0_M,a1
	add.l	d6,a0
	add.l	d6,a1
	move.w	2(a3),d0
	move.w	4(a3),d1
	moveq	#DC_HSIGN_WW,d2
	moveq	#DC_HSIGN_H,d3
	bsr	mvbob
	bra	.nx
	; ---- 8 Hebel (0.98b; 0.101 soleil0815: "Falle, wenn man zu langsam ist"): Held laeuft dagegen -> die Brenner
	;      zwischen p und q gehen fuer immer aus (Merker in levoff, bis zum naechsten Level) ----
.lever:	moveq	#1,d6			; Bild 1 = unten (Feuer aus)
	move.w	6(a3),d0
	lea	levoff,a0
	moveq	#NLEVOFF-1,d5
.lvf:	cmp.w	(a0),d0
	beq.s	.lv2			; schon umgelegt
	addq.l	#4,a0
	dbf	d5,.lvf
	moveq	#0,d6			; Bild 0 = oben (Feuer an)
	move.l	hx,d0			; beruehrt der Held den Hebel?
	asr.l	#4,d0
	add.w	#16,d0
	sub.w	2(a3),d0
	bmi.s	.lv2
	cmp.w	#32,d0
	bge.s	.lv2
	move.l	hy,d0
	asr.l	#4,d0
	add.w	#24,d0
	sub.w	4(a3),d0
	bmi.s	.lv2
	cmp.w	#48,d0
	bge.s	.lv2
	lea	levoff,a0		; freien Platz suchen
	moveq	#NLEVOFF-1,d5
.lve:	tst.w	(a0)
	beq.s	.lvs
	addq.l	#4,a0
	dbf	d5,.lve
	bra.s	.lv2
.lvs:	move.w	6(a3),(a0)+
	move.w	8(a3),(a0)
	move.w	#1,sndclink
	move.w	#1,sndflame		; Brenner verpufft
	move.w	#40,levtick		; 0.109: Flamme erlischt sichtbar (Rauch), danach nur die Duese
	move.w	#8,shake
	movem.l	d0-d7/a0-a3,-(sp)
	moveq	#MSG_FIRE,d1		; "FIRE OFF!"
	bsr	flash_msg
	movem.l	(sp)+,d0-d7/a0-a3
	moveq	#1,d6
.lv2:	mulu.w	#DC_LEVER_1_D-DC_LEVER_0_D,d6
	lea	musbufA+DC_LEVER_0_D,a0
	lea	musbufA+DC_LEVER_0_M,a1
	add.l	d6,a0
	add.l	d6,a1
	move.w	2(a3),d0
	move.w	4(a3),d1
	moveq	#DC_LEVER_WW,d2
	moveq	#DC_LEVER_H,d3
	bsr	mvbob
	bra	.nx
	; ---- 1 Tropfen: haengt, faellt, spritzt ----
.drip:	and.l	#$ffff,d7
	divu.w	#170,d7
	swap	d7			; 0..169
	cmp.w	#60,d7
	bge.s	.df
	moveq	#0,d6			; bildet sich an der Decke
	move.w	4(a3),d1
	bra.s	.dd
.df:	sub.w	#60,d7
	cmp.w	8(a3),d7
	bge.s	.ds
	moveq	#1,d6			; faellt
	move.w	d7,d1
	mulu.w	d7,d1
	lsr.w	#3,d1
	add.w	4(a3),d1
	addq.w	#8,d1
	bra.s	.dd
.ds:	sub.w	8(a3),d7		; Spritzer (3 Bilder je 5)
	cmp.w	#15,d7
	bge	.nx
	ext.l	d7
	divu.w	#5,d7
	moveq	#2,d6
	add.w	d7,d6
	move.w	6(a3),d1
	sub.w	#16,d1
.dd:	mulu.w	#DC_DRIP_1_D-DC_DRIP_0_D,d6
	lea	musbufA+DC_DRIP_0_D,a0
	lea	musbufA+DC_DRIP_0_M,a1
	add.l	d6,a0
	add.l	d6,a1
	move.w	2(a3),d0
	moveq	#DC_DRIP_WW,d2
	moveq	#DC_DRIP_H,d3
	bsr	mvbob
	bra	.nx
	; ---- 2 Sporen: schweben langsam, glimmen ----
.spore:	move.w	d7,d6
	lsr.w	#4,d6
	and.w	#3,d6
	mulu.w	#DC_SPORE_1_D-DC_SPORE_0_D,d6
	lea	musbufA+DC_SPORE_0_D,a0
	lea	musbufA+DC_SPORE_0_M,a1
	add.l	d6,a0
	add.l	d6,a1
	move.w	d7,d4			; Dreieckswelle fuer x und y
	lsr.w	#2,d4
	and.w	#63,d4
	cmp.w	#32,d4
	blt.s	.sp1
	neg.w	d4
	add.w	#64,d4
.sp1:	move.w	2(a3),d0
	add.w	d4,d0
	sub.w	#16,d0
	move.w	d7,d4
	lsr.w	#3,d4
	and.w	#15,d4
	cmp.w	#8,d4
	blt.s	.sp2
	neg.w	d4
	add.w	#16,d4
.sp2:	move.w	4(a3),d1
	add.w	d4,d1
	moveq	#DC_SPORE_WW,d2
	moveq	#DC_SPORE_H,d3
	bsr	mvbob
	bra	.nx
	; ---- 3 Dampf: stoesst ab und zu hoch ----
.steam:	and.l	#$ffff,d7
	divu.w	#180,d7
	swap	d7
	moveq	#5,d6			; Ruhe: nur Rohr mit letzten Schwaden
	cmp.w	#36,d7
	bge.s	.st1
	ext.l	d7
	divu.w	#6,d7
	move.w	d7,d6
.st1:	mulu.w	#DC_STEAM_1_D-DC_STEAM_0_D,d6
	lea	musbufA+DC_STEAM_0_D,a0
	lea	musbufA+DC_STEAM_0_M,a1
	add.l	d6,a0
	add.l	d6,a1
	move.w	2(a3),d0
	move.w	4(a3),d1
	sub.w	#DC_STEAM_H,d1
	moveq	#DC_STEAM_WW,d2
	moveq	#DC_STEAM_H,d3
	bsr	mvbob
	bra	.nx
	; ---- 4 Funken: regnen in Schueben ----
.spark:	and.l	#$ffff,d7
	divu.w	#140,d7
	swap	d7
	cmp.w	#56,d7
	bge	.nx
	lsr.w	#2,d7
	and.w	#3,d7
	mulu.w	#DC_SPARK_1_D-DC_SPARK_0_D,d7
	lea	musbufA+DC_SPARK_0_D,a0
	lea	musbufA+DC_SPARK_0_M,a1
	add.l	d7,a0
	add.l	d7,a1
	move.w	2(a3),d0
	sub.w	#8,d0
	move.w	4(a3),d1
	moveq	#DC_SPARK_WW,d2
	moveq	#DC_SPARK_H,d3
	bsr	mvbob
	bra	.nx
	; ---- 5 Glut-Tiegel: Tropfen bildet sich, faellt (brennt), spritzt ----
.glut:	and.l	#$ffff,d7
	divu.w	#210,d7
	swap	d7			; 0..209
	moveq	#2,d6			; Tiegel leer
	cmp.w	#70,d7
	bge.s	.g1
	moveq	#0,d6			; voll, Tropfen bildet sich (Warnung)
	cmp.w	#55,d7
	blt.s	.g1
	moveq	#1,d6
.g1:	movem.w	d6-d7,-(sp)
	mulu.w	#DC_GLUTC_1_D-DC_GLUTC_0_D,d6
	lea	musbufA+DC_GLUTC_0_D,a0
	lea	musbufA+DC_GLUTC_0_M,a1
	add.l	d6,a0
	add.l	d6,a1
	move.w	2(a3),d0
	sub.w	#8,d0
	move.w	4(a3),d1
	moveq	#DC_GLUTC_WW,d2
	moveq	#DC_GLUTC_H,d3
	bsr	mvbob
	movem.w	(sp)+,d6-d7
	sub.w	#70,d7
	bmi	.nx
	cmp.w	8(a3),d7
	bge.s	.gs
	move.w	d7,d1			; faellt
	mulu.w	d7,d1
	lsr.w	#3,d1
	add.w	4(a3),d1
	add.w	#20,d1
	move.w	2(a3),d0
	lea	musbufA+DC_GLUTD_0_D,a0
	lea	musbufA+DC_GLUTD_0_M,a1
	moveq	#DC_GLUTD_WW,d2
	moveq	#DC_GLUTD_H,d3
	bsr	mvbob
	move.w	d0,d2			; trifft den Helden?
	addq.w	#4,d0
	add.w	#11,d2
	move.w	d1,d3
	addq.w	#4,d1
	add.w	#14,d3
	movem.w	mvbox,d4-d7
	bsr	overlap
	beq	.nx
	ifnd	GOD
	movem.l	a3,-(sp)
	moveq	#2,d0
	bsr	hurt
	movem.l	(sp)+,a3
	endif
	bra	.nx
.gs:	sub.w	8(a3),d7		; Spritzer
	cmp.w	#10,d7
	bge	.nx
	move.w	2(a3),d0
	move.w	6(a3),d1
	sub.w	#16,d1
	lea	musbufA+DC_GLUTS_0_D,a0
	lea	musbufA+DC_GLUTS_0_M,a1
	moveq	#DC_GLUTS_WW,d2
	moveq	#DC_GLUTS_H,d3
	bsr	mvbob
	bra	.nx
	; ---- 7 Fledermaus: alle ~16 s quer durchs Bild (von rechts nach links) ----
	; 0.98 (soleil0815: "fliegt durch Felsen"): startet nur in freier Luft und weicht Fels aus (hoch/runter),
	; kommt sie nicht vorbei, kehrt sie um und fliegt zurueck.
.bat:	tst.w	batx
	bne.s	.bf
	addq.w	#1,batt
	cmp.w	#800,batt
	blt	.nx
	move.w	camx,d0
	add.w	#330,d0
	move.w	rnd,d1
	and.w	#127,d1
	add.w	camy,d1
	add.w	#24,d1
	bsr	.batfree
	bne	.nx			; Fels - naechstes Bild neu wuerfeln
	clr.w	batt
	move.w	d0,batx
	move.w	d1,baty
	move.w	#-2,batvx
.bf:	move.w	batx,d0
	add.w	batvx,d0
	move.w	baty,d1
	bsr	.batfree
	beq.s	.bgo
	move.w	baty,d1			; vorn Fels: erst hoch, dann runter versuchen
	subq.w	#3,d1
	bsr	.batfree
	beq.s	.bup
	move.w	baty,d1
	addq.w	#3,d1
	bsr	.batfree
	beq.s	.bup
	neg.w	batvx			; kein Durchkommen: umkehren
	bra.s	.bchk
.bup:	move.w	d1,baty
	bra.s	.bchk
.bgo:	move.w	d0,batx
.bchk:	move.w	camx,d0
	sub.w	#40,d0
	cmp.w	batx,d0
	bge.s	.bgone
	add.w	#400,d0
	cmp.w	batx,d0
	bgt.s	.bd
.bgone:	clr.w	batx
	bra	.nx
.bd:	move.w	frame,d6
	lsr.w	#2,d6
	and.w	#3,d6
	mulu.w	#DC_BAT_1_D-DC_BAT_0_D,d6
	lea	musbufA+DC_BAT_0_D,a0
	lea	musbufA+DC_BAT_0_M,a1
	add.l	d6,a0
	add.l	d6,a1
	move.w	frame,d4		; auf und ab (schwach - die Bahn selbst ist frei)
	lsr.w	#3,d4
	and.w	#7,d4
	cmp.w	#4,d4
	blt.s	.b1
	neg.w	d4
	addq.w	#8,d4
.b1:	move.w	batx,d0
	move.w	baty,d1
	add.w	d4,d1
	moveq	#DC_BAT_WW,d2
	moveq	#DC_BAT_H,d3
	bsr	mvbob
.nx:	add.w	#DECOREC,a3
	bra	.l
.end:	movem.l	(sp)+,d0-d7/a0-a4
.x0:	rts

; Platz fuer die Fledermaus (32 x 16) bei d0/d1 frei? -> Z=1 frei. Erhaelt d0/d1.
.batfree:
	movem.l	d0-d3/a0,-(sp)
	addq.w	#2,d0
	addq.w	#2,d1
	bsr	solid
	bne.s	.bfn
	add.w	#28,d0
	bsr	solid
	bne.s	.bfn
	movem.l	(sp),d0-d1
	addq.w	#2,d0
	add.w	#18,d1
	bsr	solid
	bne.s	.bfn
	add.w	#28,d0
	bsr	solid
.bfn:	movem.l	(sp)+,d0-d3/a0
	rts

;-----------------------------------------------------------------------------
; 0.112 (soleil0815: "Schaltkasten zerschiessen, dann ist das Wasser sicher"): Stromkaesten des Levels merken.
; Zustand im Deko-Eintrag (p): 0 an, 1..CABHP-1 getroffen, -1 zerschossen (Strom aus). q = Beckenbreite.
NCAB	equ	6
CABHP	equ	4
cab_init:
	movem.l	d0-d1/a0-a1,-(sp)
	moveq	#0,d1
	move.l	lv_deco,d0
	beq.s	.x
	move.l	d0,a0
	lea	cabtab,a1
.l:	move.w	(a0),d0
	beq.s	.x
	cmp.w	#11,d0
	bne.s	.n
	cmp.w	#NCAB,d1
	bge.s	.n
	clr.w	6(a0)
	move.l	a0,(a1)+
	addq.w	#1,d1
.n:	lea	DECOREC(a0),a0
	bra.s	.l
.x:	move.w	d1,cabn
	movem.l	(sp)+,d0-d1/a0-a1
	rts

; 0.164v (7-x: Welle + Stampfer + Drohne ruckelte): steht ein heiler Stromkasten im Bild? -> cabvis. Einmal je Bild
; (update_bullets); die Schuesse fragen nur noch cabvis statt fuer jeden Schuss alle Kaesten des Levels zu pruefen.
cab_vis:
	movem.l	d0-d3/a0-a1,-(sp)
	clr.w	cabvis
	move.w	cabn,d2
	beq.s	.r
	subq.w	#1,d2
	lea	cabtab,a1
.l:	move.l	(a1)+,a0
	tst.w	6(a0)
	bmi.s	.n
	move.w	2(a0),d0
	sub.w	camx,d0
	cmp.w	#-48,d0
	blt.s	.n
	cmp.w	#360,d0
	bgt.s	.n
	move.w	4(a0),d0
	sub.w	camy,d0
	cmp.w	#-64,d0
	blt.s	.n
	cmp.w	#GH+32,d0
	bgt.s	.n
	move.w	#1,cabvis
	bra.s	.r
.n:	dbf	d2,.l
.r:	movem.l	(sp)+,d0-d3/a0-a1
	rts

; Schuss bei d0/d1 (Pixel) trifft einen Stromkasten? -> Z=0 (Schuss verbraucht). Sichert alle Register.
cab_hit:
	movem.l	d0-d4/a0-a1,-(sp)
	moveq	#0,d4
	move.w	cabn,d2
	beq.s	.r
	subq.w	#1,d2
	lea	cabtab,a1
.l:	move.l	(a1)+,a0
	tst.w	6(a0)
	bmi.s	.n
	move.w	d0,d3
	sub.w	2(a0),d3
	cmp.w	#-2,d3
	blt.s	.n
	cmp.w	#18,d3
	bgt.s	.n
	move.w	d1,d3
	sub.w	4(a0),d3
	cmp.w	#-6,d3			; Kasten mit Lampe (Bildzeilen 7-32), etwas Spiel nach oben
	blt.s	.n
	cmp.w	#34,d3
	ble.s	.hit
.n:	dbf	d2,.l
	bra.s	.r
.hit:	move.w	cabn,d3			; Nummer des Kastens (0 = erstes Becken) - vor spawn_spark (veraendert d2)
	subq.w	#1,d3
	sub.w	d2,d3
	move.w	d3,-(sp)
	addq.w	#1,6(a0)
	move.w	#1,sndping		; Metall-Pling
	move.l	a0,-(sp)
	subq.w	#8,d0
	subq.w	#6,d1
	bsr	spawn_spark
	move.l	(sp)+,a0
	cmp.w	#CABHP,6(a0)
	blt.s	.h1
	move.w	#-1,6(a0)		; zerschossen: Strom aus
	move.l	a0,-(sp)
	move.w	2(a0),d0
	subq.w	#8,d0
	move.w	4(a0),d1
	addq.w	#4,d1
	bsr	spawn_sexpl
	move.l	(sp)+,a0
	move.w	8(a0),d0		; Belohnung unten im Becken: Spalte der Mitte, Zeile unter der Oberflaeche
	lsr.w	#1,d0
	add.w	2(a0),d0
	add.w	#16,d0
	lsr.w	#4,d0
	move.w	4(a0),d1
	add.w	#48,d1
	lsr.w	#4,d1
	moveq	#3,d2			; erstes Becken: Extraleben
	tst.w	(sp)
	beq.s	.g1
	moveq	#1,d2			; sonst drei Kristalle
	subq.w	#1,d0
	bsr	spawn_pick
	addq.w	#2,d0
	bsr	spawn_pick
	subq.w	#1,d0
.g1:	bsr	spawn_pick
	moveq	#68,d1			; "POWER OFF!"
	bsr	flash_msg
	move.w	#6,shake
.h1:	addq.l	#2,sp			; Kastennummer
	moveq	#1,d4
	bra.s	.r
.r:	tst.w	d4
	movem.l	(sp)+,d0-d4/a0-a1
	rts

; steht der Held (Mitte) in einem Becken ohne Strom? -> Z=0. Sichert alle Register.
pool_safe:
	movem.l	d0-d3/a0-a1,-(sp)
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#22,d0
	bra.s	pool_sx
; 0.144: dasselbe fuer die Stelle d0 (x, Gegner)
pool_safe_x:
	movem.l	d0-d3/a0-a1,-(sp)
pool_sx:
	moveq	#0,d3
	move.w	cabn,d2
	beq.s	.r
	subq.w	#1,d2
	lea	cabtab,a1
.l:	move.l	(a1)+,a0
	tst.w	6(a0)
	bpl.s	.n
	move.w	d0,d1
	sub.w	2(a0),d1
	sub.w	#16-8,d1		; Becken ab x+16, 8 Pixel Spiel
	blt.s	.n
	sub.w	8(a0),d1
	cmp.w	#16,d1
	bgt.s	.n
	moveq	#1,d3
	bra.s	.r
.n:	dbf	d2,.l
.r:	tst.w	d3
	movem.l	(sp)+,d0-d3/a0-a1
	rts

	section	decobss,bss
cabn:	ds.w	1			; 0.112: Stromkaesten im Level
cabvis:	ds.w	1			; 0.164v: ein heiler Kasten im Bild (cab_vis)
cabtab:	ds.l	NCAB
batvx:	ds.w	1
levoff:		ds.l	NLEVOFF		; 0.101: umgelegte Hebel - Brenner von p bis q fuer immer aus (je p.w, q.w)
batx:	ds.w	1
baty:	ds.w	1
batt:	ds.w	1
	section	code,code
