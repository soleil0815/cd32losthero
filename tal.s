;=============================================================================
; THE LOST HERO - 0.126 Raetsel im Tal (soleil0815: "dort geht's nur mit Logikraetseln weiter", "Alle"):
;   Energieknoten (alle einer Gruppe -> Tor auf), Runenschalter (Reihenfolge an der Wand), Runenbloecke schieben
;   auf Druckplatten (Saeule hebt sich / Wasser laeuft ab - solange die Platten gedrueckt sind), Spiegel drehen
;   (Strahl von der Quelle ins Schloss), Hebel (Abkuerzung), Rueckstell-Hebel (Bloecke zurueck).
; Alles sind Kacheln: settile schreibt die Karte und laesst die Kachel in beiden Puffern neu zeichnen (pending).
; Feuer = benutzen (im Tal hat der Held keine Waffe). Daten aus gen.py (level.i): puztab je Abschnitt -> Teile
; (Art, Spalte, Zeile, Gruppe, a, b) und die Kachelnummern der Raetselbilder (fuer alle Banken gleich).
;=============================================================================
	section	code,code
NPUZ	equ	40
PZ_SIZE	equ	16		; Art, Spalte, Zeile, Gruppe, a, b, Zustand, Zeit
NBEAM	equ	160		; 0.135 (soleil0815: "der Strahl kommt nicht bis zum Schloss"): in 7-2 ist er 85 Kacheln lang
; Kachel-Namen (Reihenfolge wie gemtal2.P_IDS)
P_BLOCK	equ	0
P_PLUP	equ	1
P_PLDN	equ	2
P_N1T	equ	5
P_N1B	equ	6
P_RUNE0	equ	7
P_RUNE1	equ	11
P_MIRA	equ	15
P_MIRB	equ	16
P_BEAMH	equ	17
P_BEAMV	equ	18
P_LOCK0	equ	19
P_LOCK1	equ	20
P_RISE	equ	21
P_WATER	equ	22
P_LEV0	equ	23
P_LEV1	equ	24
P_EMIT	equ	25
P_HINT0	equ	26		; 0.129: Wandbild-Zeichen 0-3
P_FAKE	equ	39
P_NUM	equ	40
MSG_NODES equ	79		; "NEED NODES"
MSG_RUNE equ	80		; "NEED RUNE!"
MSG_RN	equ	80		; + Anzahl: "RUNES 1/3" .. "RUNES 3/3"
MSG_WRONG equ	86		; 0.128: "WRONG RUNE"
MSG_ND	equ	88		; 0.138: + Anzahl: "NODES 1/3" .. "NODES 3/3"
MSG_SEALD equ	92		; 0.138: "SEALED"

;-----------------------------------------------------------------------------
; nach dem Laden eines Abschnitts: Zeiger auf seine Raetsel, Kachelnummern
tal_load:
	movem.l	d0-d1/a0-a2,-(sp)
	clr.l	puzsrc
	clr.w	npuz
	move.w	level,d0
	lsl.w	#3,d0
	lea	puztab,a0
	move.l	(a0,d0.w),puzsrc
	beq.s	.x
	move.l	4(a0,d0.w),a1
	lea	ptl,a2
	moveq	#P_NUM-1,d1
.c:	move.b	(a1)+,(a2)+
	dbf	d1,.c
.x:	movem.l	(sp)+,d0-d1/a0-a2
	rts

;-----------------------------------------------------------------------------
; Anfangszustand (Levelstart, Continue - die Karte wurde eben aus fgmap_orig zurueckgesetzt)
tal_reset:
	movem.l	d0-d2/a0-a2,-(sp)
	clr.w	npuz
	clr.w	grpdone
	clr.w	grpshown		; 0.164o
	clr.w	grpact
	tst.w	nstones		; Neustart: wieder der Abschnittsname statt "RUNES n/3"
	beq.s	.nsm
	move.w	#77,lv_msg		; Tal: "THE VALLEY"
	cmp.w	#10,level		; 0.164 (soleil0815, Foto aus 7-2: Anzeige "THE VALLEY" im Core): 7-1/7-2 zaehlen
	blo.s	.nsm			; Knoten statt Runen - dort nach einem Neustart wieder REACTOR / NEXUS CORE
	move.w	level,lv_msg
	add.w	#77,lv_msg		; 10 -> 87 REACTOR, 11 -> 88 NEXUS CORE
.nsm:	clr.w	stones
	clr.w	nstones
	clr.w	pushcnt
	clr.w	sldt			; 0.144
	clr.w	nbeam
	lea	grpcnt,a0
	moveq	#16*3/4-1,d0		; grpcnt, grplit, grpprs (je 16 Bytes)
.g:	clr.l	(a0)+
	dbf	d0,.g
	move.l	puzsrc,d0
	beq.s	.x
	move.l	d0,a0
	lea	puzobj,a1
.l:	move.w	(a0),d0
	beq.s	.e
	move.w	(a0)+,(a1)		; Art
	move.w	(a0)+,2(a1)		; Spalte
	move.w	(a0)+,4(a1)		; Zeile
	move.w	(a0)+,d1
	move.w	d1,6(a1)		; Gruppe
	move.w	(a0)+,8(a1)		; a
	move.w	(a0)+,10(a1)		; b
	clr.l	12(a1)
	cmp.w	#7,d0			; Spiegel: Zustand = Anfangsstellung
	bne.s	.nm
	move.w	8(a1),12(a1)
.nm:	cmp.w	#1,d0			; Knoten, Runen, Platten je Gruppe zaehlen
	beq.s	.cnt
	cmp.w	#3,d0
	beq.s	.cnt
	cmp.w	#4,d0
	bne.s	.nc
.cnt:	lea	grpcnt,a2
	addq.b	#1,(a2,d1.w)
.nc:
.ns:	lea	PZ_SIZE(a1),a1
	addq.w	#1,npuz
	cmp.w	#NPUZ,npuz
	blt.s	.l
.e:	move.w	#1,beamdirty
	bsr	rune_shuffle
	ifd	TESTGRP			; Testfassung (0.136): diese Gruppen gleich erfuellt (Tore auf, Becken ab)
	move.w	#TESTGRP,grpdone
	endif
	ifd	TESTLIT			; Testfassung (0.139): Gruppe 0 hat schon TESTLIT Knoten an (Lampen am Tor)
	move.b	#TESTLIT,grplit
	endif
	ifd	TESTMIRR		; Testfassung (0.135): alle Umlenker einmal gedreht, Quelle an (Strahlweg 7-2 pruefen)
	movem.l	d0-d7/a0-a3,-(sp)
	lea	puzobj,a1
	move.w	npuz,d4
	subq.w	#1,d4
	bmi.s	.tm9
.tm:	cmp.w	#7,(a1)
	bne.s	.tm1
	eor.w	#1,12(a1)
	moveq	#P_MIRA,d2
	add.w	12(a1),d2
	bra.s	.tm2
.tm1:	cmp.w	#8,(a1)
	bne.s	.tm3
	move.w	#1,12(a1)
	moveq	#P_EMIT,d2
.tm2:	move.w	2(a1),d0
	move.w	4(a1),d1
	movem.l	d4/a1,-(sp)
	bsr	pset
	movem.l	(sp)+,d4/a1
.tm3:	lea	PZ_SIZE(a1),a1
	dbf	d4,.tm
.tm9:	movem.l	(sp)+,d0-d7/a0-a3
	endif
	ifd	TALTEST			; Testfassung (0.127): alle Runensteine in der Tasche, die Bloecke auf A, B, C (Tal 2)
	move.w	#$f,stones
	move.w	#3,nstones
	cmp.w	#9,level		; Tal 2: Spiegelschloss gleich erfuellt
	bne.s	.tt0
	or.w	#8,grpdone
.tt0:
	lea	puzobj,a1
	lea	.ttp(pc),a0
	move.w	npuz,d1
	subq.w	#1,d1
.tt:	cmp.w	#12,(a1)
	bne.s	.tn
	movem.l	d0-d2,-(sp)
	move.w	2(a1),d0
	move.w	4(a1),d1
	bsr	pclr
	move.w	(a0)+,d0
	moveq	#23,d1
	move.w	d0,2(a1)
	move.w	d1,4(a1)
	moveq	#P_BLOCK,d2
	bsr	pset
	movem.l	(sp)+,d0-d2
.tn:	lea	PZ_SIZE(a1),a1
	dbf	d1,.tt
	bra.s	.x
.ttp:	dc.w	53,54,55
	endif
.x:	movem.l	(sp)+,d0-d2/a0-a2
	rts

;-----------------------------------------------------------------------------
; 0.129 (soleil0815: "so ein Random einbauen, dass beim naechsten Spiel die Anordnung anders ist"): die richtige
; Reihenfolge der Zeichen an den Sockeln wird je Spiel einmal gewuerfelt (bleibt nach Tod/Continue gleich), das
; Wandbild zeigt immer genau diese Reihenfolge. Sockel (Art 3) und Wandbild (Art 15) stehen in der Teileliste von
; links nach rechts; beide bekommen dieselbe Vertauschung ihrer Zeichen (b).
rune_shuffle:
	movem.l	d0-d4/a0-a3,-(sp)
	move.w	level,d0
	sub.w	#8,d0
	bmi	.x
	cmp.w	#1,d0
	bgt	.x
	add.w	d0,d0
	lea	talperm,a2
	add.w	d0,a2
	move.w	(a2),d0
	bne.s	.have
	move.w	$dff006,d0		; Strahlposition + Zufall: je Spiel anders
	move.w	rnd,d1
	eor.w	d1,d0
	add.w	frame,d0
	add.w	vbtot,d0		; wie lange am Titel gewartet wurde
	and.l	#$ffff,d0
	divu.w	#6,d0
	swap	d0
	addq.w	#1,d0
	move.w	d0,(a2)
.have:	subq.w	#1,d0
	mulu.w	#3,d0
	lea	.perm(pc),a3
	add.w	d0,a3			; a3 -> 3 Indizes
	moveq	#3,d4			; erst die Sockel, dann das Wandbild
.kind:	lea	.tmp(pc),a0		; alte Zeichen dieser Art sammeln (hoechstens 3)
	lea	puzobj,a1
	move.w	npuz,d1
	subq.w	#1,d1
	bmi	.x
	moveq	#0,d2
.c1:	cmp.w	(a1),d4
	bne.s	.c2
	cmp.w	#3,d2
	bge.s	.c2
	move.w	10(a1),(a0)+
	addq.w	#1,d2
.c2:	lea	PZ_SIZE(a1),a1
	dbf	d1,.c1
	cmp.w	#3,d2			; nur bei genau drei Sockeln / Zeichen
	bne.s	.nk
	lea	puzobj,a1
	move.w	npuz,d1
	subq.w	#1,d1
	moveq	#0,d2
.s1:	cmp.w	(a1),d4
	bne.s	.s2
	cmp.w	#3,d2
	bge.s	.s2
	moveq	#0,d3
	move.b	(a3,d2.w),d3
	add.w	d3,d3
	lea	.tmp(pc),a0
	move.w	(a0,d3.w),10(a1)
	addq.w	#1,d2
	cmp.w	#15,d4			; Wandbild-Kachel neu
	bne.s	.s2
	movem.l	d0-d2,-(sp)
	move.w	2(a1),d0
	move.w	4(a1),d1
	moveq	#P_HINT0,d2
	add.w	10(a1),d2
	bsr	pset
	movem.l	(sp)+,d0-d2
.s2:	lea	PZ_SIZE(a1),a1
	dbf	d1,.s1
.nk:	cmp.w	#15,d4
	beq.s	.x
	moveq	#15,d4
	bra	.kind
.x:	movem.l	(sp)+,d0-d4/a0-a3
	rts
.perm:	dc.b	0,1,2, 0,2,1, 1,0,2, 1,2,0, 2,0,1, 2,1,0
.tmp:	dc.w	0,0,0
	even

;-----------------------------------------------------------------------------
; 0.127: alle Tore des Abschnitts offen (oder offen im Aufgehen)? -> Z=1 ja
tal_allopen:
	movem.l	d0/a0,-(sp)
	lea	puzobj,a0
	move.w	npuz,d0
	subq.w	#1,d0
	bmi.s	.y
.l:	cmp.w	#2,(a0)
	bne.s	.n
	tst.w	12(a0)
	beq.s	.no
.n:	lea	PZ_SIZE(a0),a0
	dbf	d0,.l
.y:	moveq	#0,d0
	bra.s	.x
.no:
	ifd	CRATETEST		; Testfassung (0.129): alle Tore gelten als offen
	bra.s	.y
	endif
	moveq	#1,d0
.x:	movem.l	(sp)+,d0/a0
	rts

;-----------------------------------------------------------------------------
; Kachel d2 (Wert) bei Spalte d0, Zeile d1 setzen und fuer beide Puffer neu zeichnen lassen. Zerstoert nichts.
settile:
	movem.l	d0-d3/a0,-(sp)
	move.w	d1,d3
	mulu.w	v_tw,d3
	ext.l	d0
	add.l	d0,d3
	lea	fgmap,a0
	move.b	d2,(a0,d3.l)
	lea	pending,a0
	moveq	#NPEND-1,d3
.f:	tst.w	(a0)
	beq.s	.ok
	addq.l	#6,a0
	dbf	d3,.f
	lea	pending,a0		; 0.157: Liste voll - gibt es diese Kachel schon? Dann dort beide Puffer neu
	moveq	#NPEND-1,d3
.g:	cmp.w	2(a0),d0
	bne.s	.g1
	cmp.w	4(a0),d1
	beq.s	.ok
.g1:	addq.l	#6,a0
	dbf	d3,.g
	addq.w	#1,pendlost		; ging trotzdem verloren (Testfassung DBGPL zeigt die Zahl)
	bra.s	.x
.ok:	move.w	#3,(a0)
	move.w	d0,2(a0)
	move.w	d1,4(a0)
.x:	movem.l	(sp)+,d0-d3/a0
	rts
; Raetselbild d2 (P_...) setzen
pset:	movem.l	d2/a0,-(sp)
	lea	ptl,a0
	move.b	(a0,d2.w),d2
	and.w	#$ff,d2
	bsr.s	settile
	movem.l	(sp)+,d2/a0
	rts
pclr:	move.l	d2,-(sp)
	moveq	#0,d2
	bsr.s	settile
	move.l	(sp)+,d2
	rts
; Kachelwert bei Spalte d0, Zeile d1 -> d2 (ausserhalb: 255). Zerstoert nichts sonst.
gett:	movem.l	d3/a0,-(sp)
	moveq	#-1,d2
	tst.w	d0
	bmi.s	.x
	tst.w	d1
	bmi.s	.x
	cmp.w	v_tw,d0
	bge.s	.x
	cmp.w	v_th,d1
	bge.s	.x
	move.w	d1,d3
	mulu.w	v_tw,d3
	add.w	d0,d3
	lea	fgmap,a0
	moveq	#0,d2
	move.b	(a0,d3.l),d2
.x:	and.w	#$ff,d2
	movem.l	(sp)+,d3/a0
	rts
; frei fuer Block/Saeule: leer oder Lichtstrahl -> Z=1 (eq) wenn frei
isfree:	tst.b	d2
	beq.s	.y
	cmp.b	ptl+P_BEAMH,d2
	beq.s	.y
	cmp.b	ptl+P_BEAMV,d2
.y:	rts
; steht der Held in Zelle d0/d1? -> Z=0 (ne) wenn ja. Zerstoert nichts.
inhero:	movem.l	d0-d1/d4-d6,-(sp)
	movem.w	talbox,d4-d6
	lsl.w	#4,d0
	cmp.w	d0,d5
	blt.s	.n
	add.w	#15,d0
	cmp.w	d0,d4
	bgt.s	.n
	lsl.w	#4,d1
	cmp.w	d1,d6			; 0.140 (soleil0815: "Kiste haengt in der Luft"): steht der Held AUF der Zellenoberkante
	ble.s	.n			; (Fuesse = Oberkante, z. B. am Sims daneben), ist er nicht in der Zelle - vorher blieb
	sub.w	#40,d6			; die Kiste ueber ihm haengen, solange er an der Kante stand
	add.w	#15,d1
	cmp.w	d1,d6
	bgt.s	.n
	moveq	#1,d0
	bra.s	.x
.n:	moveq	#0,d0
.x:	movem.l	(sp)+,d0-d1/d4-d6
	rts
; Held nah am Teil a3 (d2 Kacheln hoch)? -> Z=0 (ne) wenn ja
near:	movem.l	d0-d2/d4-d6,-(sp)
	movem.w	talbox,d4-d6
	move.w	2(a3),d0
	lsl.w	#4,d0
	move.w	d0,d1
	add.w	#16+6,d1
	sub.w	#6,d0
	cmp.w	d1,d4
	bgt.s	.no
	cmp.w	d0,d5
	blt.s	.no
	move.w	4(a3),d0
	lsl.w	#4,d0
	lsl.w	#4,d2
	move.w	d0,d1
	add.w	d2,d1
	addq.w	#4,d1
	subq.w	#4,d0
	cmp.w	d0,d6
	blt.s	.no
	sub.w	#40,d6
	cmp.w	d1,d6
	bgt.s	.no
	moveq	#1,d0
	bra.s	.x
.no:	moveq	#0,d0
.x:	movem.l	(sp)+,d0-d2/d4-d6
	rts
; 0.141 (soleil0815: "wenn ich einen Schalter druecke, dass der dabei schiesst - gefaellt mir nicht"): Feuer an einem
; benutzbaren Teil (Knoten, Sockel, Spiegel, Quelle, Hebel, Rueckstell-Hebel) benutzt nur - kein Schuss. Wird vom
; Schiessen des Helden (main.s) VOR tal_tick gefragt. Z=0 (d0=1): nicht schiessen. Gilt fuer den ganzen Druck: erst
; nach dem Loslassen wird wieder geschossen. Wer Feuer schon haelt und vorbeilaeuft, schiesst weiter.
tal_wantuse:
	moveq	#0,d0
	tst.w	npuz
	beq.s	.x
	tst.w	lmode
	bne.s	.x
	btst	#4,inp+1
	bne.s	.f
	clr.w	twhold
	clr.w	twprev
	bra.s	.x
.f:	tst.w	twhold
	bne.s	.y
	tst.w	twprev			; schon vorher gehalten: Dauerfeuer laeuft weiter
	bne.s	.x
	move.w	#1,twprev
	movem.l	d1-d4/a1/a3,-(sp)
	lea	puzobj,a3
	move.w	npuz,d4
	subq.w	#1,d4
.l:	move.w	(a3),d0
	moveq	#2,d2
	cmp.w	#1,d0			; Knoten (noch dunkel)
	bne.s	.l1
	tst.w	12(a3)
	beq.s	.tst
	bra.s	.n
.l1:	moveq	#1,d2
	cmp.w	#3,d0			; Sockel (Gruppe noch offen)
	bne.s	.l2
	move.w	6(a3),d1
	move.w	grpdone,d3
	btst	d1,d3
	beq.s	.tst
	bra.s	.n
.l2:	cmp.w	#7,d0			; Spiegel (nicht mehr, wenn der Strahl im Schloss sitzt)
	bne.s	.l2b
	bsr	beam_fixed
	beq.s	.tst
	bra.s	.n
.l2b:
	cmp.w	#11,d0			; Rueckstell-Hebel
	beq.s	.tst
	cmp.w	#10,d0			; Hebel (einmal)
	bne.s	.l3
	tst.w	12(a3)
	beq.s	.tst
	bra.s	.n
.l3:	cmp.w	#8,d0			; Strahlquelle (noch aus)
	bne.s	.n
	tst.w	12(a3)
	bne.s	.n
	tst.w	10(a3)
	beq.s	.n
.tst:	bsr	near
	bne.s	.hit
.n:	lea	PZ_SIZE(a3),a3
	dbf	d4,.l
	movem.l	(sp)+,d1-d4/a1/a3
	moveq	#0,d0
	bra.s	.x
.hit:	movem.l	(sp)+,d1-d4/a1/a3
	move.w	#1,twhold
.y:	moveq	#1,d0
.x:	tst.w	d0
	rts

; 0.141: leuchtet ein Schloss schon (Strahl hat es getroffen)? -> Z=0. Zerstoert keine Register.
beam_fixed:
	movem.l	d0/a1,-(sp)
	clr.w	bfres
	lea	puzobj,a1
	move.w	npuz,d0
	subq.w	#1,d0
	bmi.s	.x
.l:	cmp.w	#9,(a1)
	bne.s	.n
	tst.w	12(a1)
	beq.s	.n
	move.w	#1,bfres
	bra.s	.x
.n:	lea	PZ_SIZE(a1),a1
	dbf	d0,.l
.x:	movem.l	(sp)+,d0/a1
	tst.w	bfres
	rts

; Gruppe d0 erfuellt (bleibt): Fanfare, Beben
; 0.128: d1 = Maske der eingesetzten Zeichen (alle Sockel). Zerstoert nur d1 (d3 ist der Zaehler in tal_tick!).
runeplaced:
	movem.l	d0/d4/a1,-(sp)
	moveq	#0,d1
	lea	puzobj,a1
	move.w	npuz,d4
	subq.w	#1,d4
	bmi.s	.x
.l:	cmp.w	#3,(a1)
	bne.s	.n
	move.w	12(a1),d0
	beq.s	.n
	subq.w	#1,d0
	bset	d0,d1
.n:	lea	PZ_SIZE(a1),a1
	dbf	d4,.l
.x:	movem.l	(sp)+,d0/d4/a1
	rts

; 0.128: falsch eingesetzt - die Waechter (Flieger) kommen, mit Ankuendigung wie ein Hinterhalt
tal_wake:
	move.w	#3,ambn
	clr.w	ambi
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#22,d0
	move.w	d0,ambhx
	move.w	#AMBWT,ambt
	move.w	#AMBWT,ambwarn
	move.w	#2,sndalarm
	rts

;-----------------------------------------------------------------------------
; 0.139: Lampen am Tor (a3 = Torobjekt, d0 = Gruppe): an = erfuellte Teile x 3 / alle Teile (Knoten, Platten)
gate_lamps:
	movem.l	d0-d3/a0,-(sp)
	lea	grpcnt,a0
	moveq	#0,d2
	move.b	(a0,d0.w),d2		; Teile der Gruppe
	moveq	#0,d1
	tst.w	d2
	beq.s	.k
	lea	grplit,a0
	move.b	(a0,d0.w),d1
	lea	grpprs,a0
	moveq	#0,d3
	move.b	(a0,d0.w),d3
	add.w	d3,d1
	cmp.w	d2,d1
	bls.s	.k1
	move.w	d2,d1
.k1:	mulu.w	#3,d1
	divu.w	d2,d1
.k:	bsr.s	gate_lamp_set
	movem.l	(sp)+,d0-d3/a0
	rts
; d1 = Zahl der Lampen (0..3): Kopfzeile des Tors setzen (nur wenn sie dort noch steht)
gate_lamp_set:
	movem.l	d0-d3/a0,-(sp)
	move.w	d1,d3
	add.w	#P_RUNE0,d3
	move.w	2(a3),d0
	move.w	4(a3),d1
	bsr	gett			; steht schon so da? (kein unnoetiges Neuzeichnen)
	lea	ptl,a0
	moveq	#0,d1
	move.b	(a0,d3.w),d1
	cmp.w	d1,d2
	beq.s	.x
	move.w	d3,d2
	move.w	4(a3),d1
	bsr	pset
	add.w	#P_RUNE1-P_RUNE0,d2
	addq.w	#1,d0
	bsr	pset
.x:	movem.l	(sp)+,d0-d3/a0
	rts

grpset:	movem.l	d1,-(sp)
	move.w	grpdone,d1
	btst	d0,d1
	bne.s	.x
	bset	d0,d1
	move.w	d1,grpdone
	move.w	#1,sndsecret
	move.w	#6,shake
	bsr	tal_show		; 0.128: liegt das Tor ausserhalb des Bildes, schwenkt die Kamera hin
.x:	movem.l	(sp)+,d1
	rts

; 0.128: Tor (oder Saeule/Wasser) der Gruppe d0 ausserhalb des Bildes? -> Kamerafahrt (main.s cam_look)
tal_show:
	movem.l	d0-d4/a1,-(sp)
	lea	puzobj,a1
	move.w	npuz,d4
	subq.w	#1,d4
	bmi.s	.x
.l:	move.w	(a1),d1
	cmp.w	#10,d1			; 0.164n (soleil0815, Tal: "wenn man die Dinger schaltet, dass er dann hinzeigt, wo man
	bne.s	.nlv			; hin muss - erst wenn der Hebel zu bedienen geht"): Hebel, der auf diese Gruppe wartet
	tst.w	12(a1)			; (a = Gruppe + 1) - schon umgelegt: nicht
	bne.s	.n
	move.w	8(a1),d1
	subq.w	#1,d1
	cmp.w	d0,d1
	bne.s	.n
	move.w	2(a1),d2		; Hebel: Mitte der Kachel, auf Heldenhoehe
	lsl.w	#4,d2
	addq.w	#8,d2
	move.w	4(a1),d3
	addq.w	#1,d3
	lsl.w	#4,d3
	sub.w	#24,d3
	bra.s	.chk
.nlv:	cmp.w	#2,d1			; Tor
	beq.s	.t
	cmp.w	#6,d1			; Wasser
	beq.s	.t
	cmp.w	#5,d1			; Saeule
	bne.s	.n
.t:	cmp.w	6(a1),d0
	bne.s	.n
	move.w	2(a1),d2		; 0.141 (soleil0815: "der zeigt irgendwo hoch - zeig dorthin, wo es weitergeht"): Ziel ist
	lsl.w	#4,d2			; die Mitte des Durchgangs auf Heldenhoehe (vorher die obere linke Kachel)
	move.w	8(a1),d1		; a = Breite in Kacheln
	bne.s	.w1
	moveq	#1,d1
.w1:	lsl.w	#3,d1
	add.w	d1,d2
	move.w	4(a1),d3		; b = Hoehe: unten im Durchgang, 2 Kacheln ueber dem Boden
	move.w	10(a1),d1
	bne.s	.h1
	moveq	#1,d1
.h1:	add.w	d1,d3
	lsl.w	#4,d3
	sub.w	#24,d3
.chk:	move.w	d2,d1			; im Bild? (mit Rand)
	sub.w	camx,d1
	cmp.w	#16,d1
	blt.s	.go
	cmp.w	#304,d1
	bgt.s	.go
	move.w	d3,d1
	sub.w	camy,d1
	cmp.w	#16,d1
	blt.s	.go
	cmp.w	#GH-16,d1
	bgt.s	.go
	bra.s	.x			; sichtbar: keine Fahrt
.go:	move.w	d2,lookx
	move.w	d3,looky
	move.w	#LOOKBACK+80,looktm	; 0.141: Haltezeit am Ziel (zaehlt erst nach der Ankunft - main.s cam_look)
	clr.w	lookarr
	move.w	#2,sndstone		; Rumpeln dort
	bra.s	.x
.n:	lea	PZ_SIZE(a1),a1
	dbf	d4,.l
.x:	movem.l	(sp)+,d0-d4/a1
	rts

;-----------------------------------------------------------------------------
; einmal je Spielschritt (nach update_hero)
tal_tick:
	tst.w	npuz
	beq	.x0
	tst.w	lmode
	bne	.x0
	movem.l	d0-d7/a0-a6,-(sp)
	addq.w	#1,taltim
	ifd	DBGPL			; Testfassung (0.157): verlorene Neuzeichnen-Eintraege in der Kristallanzeige
	move.w	pendlost,crystals
	move.w	#1,huddirty
	endif
	ifd	DBGPOS			; Testfassung (0.138): Punktestand = Spalte*100 + Zeile unter den Fuessen
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#24,d0
	asr.w	#4,d0
	mulu.w	#100,d0
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#FEET+1,d1
	asr.w	#4,d1
	ext.l	d1
	add.l	d1,d0
	move.l	d0,score
	move.w	#1,scoredirty
	endif
	ifd	DBGPRS			; Testfassung (0.139): Gruppe DBGPRS - gedrueckt*100 + Teile*10 + aktiv
	moveq	#0,d0
	lea	grpprs,a1
	move.b	DBGPRS(a1),d0
	mulu.w	#100,d0
	move.w	grpdone,d1
	btst	#DBGPRS,d1
	beq.s	.dpd
	add.w	#10,d0
.dpd:	move.w	grpact,d1
	btst	#DBGPRS,d1
	beq.s	.dp0
	addq.w	#1,d0
.dp0:	move.w	d0,crystals
	move.w	#1,huddirty
	endif
	ifd	DBGBLK			; Testfassung (0.137): Spalte*100+Zeile der ersten Kiste im Kristallzaehler
	lea	puzobj,a1
	moveq	#DBGBLK-1,d5
	move.w	npuz,d4
	subq.w	#1,d4
.db0:	cmp.w	#12,(a1)
	bne.s	.db3
	subq.w	#1,d5
	bmi.s	.db1
.db3:
	lea	PZ_SIZE(a1),a1
	dbf	d4,.db0
	bra.s	.db2
.db1:	move.w	2(a1),d0
	mulu.w	#100,d0
	add.w	4(a1),d0
	move.w	d0,crystals
	move.w	#1,huddirty
.db2:
	endif
	ifd	TESTWAKE		; Testfassung (0.134): Waechter nach 3 s rufen (wie bei einer falsch eingesetzten Rune)
	cmp.w	#75,taltim
	bne.s	.tw0
	bsr	tal_wake
.tw0:
	endif
	ifd	LOOKTEST		; Testfassung (0.128): Kamerafahrt, sobald der Held Spalte 34 erreicht (zu Spalte 56)
	tst.w	ltdone
	bne.s	.lt0
	move.l	hx,d0
	asr.l	#4,d0
	cmp.w	#34*16,d0
	blt.s	.lt0
	move.w	#1,ltdone
	move.w	#56*16+8,lookx
	move.w	#24*16+8,looky
	move.w	#LOOKBACK+80,looktm	; 0.141: Haltezeit am Ziel (zaehlt erst nach der Ankunft - main.s cam_look)
	clr.w	lookarr
	move.w	#2,sndstone
.lt0:	move.w	looktm,crystals		; Test: Restzeit der Fahrt im Kristallzaehler
	move.w	#1,huddirty
	endif
	moveq	#0,d7			; d7 = Feuer eben gedrueckt
	tst.w	gstate
	bne.s	.nf
	btst	#4,inp+1
	beq.s	.nf
	tst.w	usel
	bne.s	.nf2
	move.w	#1,usel
	moveq	#1,d7
	bra.s	.nf2
.nf:	clr.w	usel
.nf2:	move.l	hx,d0			; Heldenkasten: links, rechts, Fusszeile (Pixel)
	asr.l	#4,d0
	move.w	d0,d4
	add.w	#HB_L,d4
	add.w	#HB_R,d0
	move.w	d0,d5
	move.l	hy,d0
	asr.l	#4,d0
	add.w	#FEET,d0
	movem.w	d4-d5,talbox
	move.w	d0,talbox+4
	clr.w	usedone
	lea	grpprs,a0
	clr.l	(a0)+
	clr.l	(a0)+
	clr.l	(a0)+
	clr.l	(a0)+
	lea	puzobj,a3
	move.w	npuz,d3
	subq.w	#1,d3
.loop:	move.w	(a3),d0
	cmp.w	#14,d0
	bhi.s	.nx
	add.w	d0,d0
	move.w	.jt(pc,d0.w),d0
	jsr	.jt(pc,d0.w)
.nx:	lea	PZ_SIZE(a3),a3
	dbf	d3,.loop
	bra	.after
.jt:	dc.w	.none-.jt,.node-.jt,.gate-.jt,.rune-.jt,.plate-.jt,.rise-.jt,.water-.jt
	dc.w	.mirror-.jt,.emit-.jt,.none-.jt,.lever-.jt,.reset-.jt,.block-.jt,.stone-.jt,.fake-.jt
.none:	rts

; ---- Energieknoten: Feuer daran -> leuchtet; alle der Gruppe -> Gruppe erfuellt
.node:	tst.w	12(a3)
	bne	.r
	tst.w	d7
	beq	.r
	moveq	#2,d2
	bsr	near
	beq	.r
	move.w	#1,12(a3)
	move.w	#1,usedone
	move.w	2(a3),d0
	move.w	4(a3),d1
	moveq	#P_N1T,d2
	bsr	pset
	addq.w	#1,d1
	moveq	#P_N1B,d2
	bsr	pset
	move.w	#1,sndping
	move.w	6(a3),d0
	lea	grplit,a0
	addq.b	#1,(a0,d0.w)
	move.b	(a0,d0.w),d1
	lea	grpcnt,a0
	cmp.w	#10,level		; 0.138 (soleil0815: "zwei Schalter gedrueckt, aber die Tuer war zu"): in 7-x zeigt
	blt.s	.nd1			; ein Knoten, wie viele von dreien an sind
	cmp.b	#3,(a0,d0.w)
	bne.s	.nd1
	movem.l	d0-d1,-(sp)
	ext.w	d1
	add.w	#MSG_ND,d1
	bsr	flash_msg
	movem.l	(sp)+,d0-d1
	lea	grpcnt,a0
.nd1:	cmp.b	(a0,d0.w),d1
	blo	.r
	bra	grpset

; ---- Runenschalter: in der richtigen Reihenfolge (a = Platz); falsch -> alle der Gruppe aus
.rune:	tst.w	d7			; 0.128 (soleil0815: "so ist es kein Raetsel"): Sockel ohne Farbe. Feuer setzt den
	beq	.r			; naechsten mitgebrachten Stein ein, nochmal Feuer tauscht ihn. Sind alle Sockel
	move.w	6(a3),d0		; der Gruppe belegt, wird geprueft (b = Zeichen, das hierher gehoert): richtig ->
	move.w	grpdone,d1		; Tor auf, falsch -> die Steine springen heraus, die Waechter kommen
	btst	d0,d1
	bne	.r
	moveq	#1,d2
	bsr	near
	beq	.r
	move.w	#1,usedone
	bsr	runeplaced		; d1 = eingesetzte Zeichen (alle Sockel)
	move.w	stones,d4
	not.w	d1
	and.w	d1,d4			; d4 = mitgebracht und frei
	move.w	12(a3),d5		; eingesetzt + 1 (0 = leer)
	subq.w	#1,d5
	bmi.s	.rn0
	bset	d5,d4			; der eigene Stein zaehlt als frei
.rn0:	tst.w	d4
	bne.s	.rn1
	moveq	#MSG_RUNE,d1		; nichts zum Einsetzen
	bsr	flash_msg
	move.w	#3,sndclink
	rts
.rn1:	moveq	#3,d6			; naechstes freies Zeichen nach dem jetzigen (reihum)
.rn2:	addq.w	#1,d5
	and.w	#3,d5
	btst	d5,d4
	bne.s	.rn3
	dbf	d6,.rn2
	rts
.rn3:	move.w	d5,d2
	addq.w	#1,d2
	cmp.w	12(a3),d2
	beq	.r			; nur dieser eine Stein: bleibt
	move.w	d2,12(a3)
	move.w	d5,d2
	add.w	#P_RUNE1,d2
	move.w	2(a3),d0
	move.w	4(a3),d1
	bsr	pset
	move.w	#1,sndping
	move.w	6(a3),d5		; alle Sockel der Gruppe belegt?
	lea	puzobj,a1
	move.w	npuz,d4
	subq.w	#1,d4
	moveq	#0,d6			; d6 = falsch
.ck:	cmp.w	#3,(a1)
	bne.s	.ckn
	cmp.w	6(a1),d5
	bne.s	.ckn
	move.w	12(a1),d0
	beq	.r			; noch ein Sockel leer
	subq.w	#1,d0
	cmp.w	10(a1),d0
	beq.s	.ckn
	moveq	#1,d6
.ckn:	lea	PZ_SIZE(a1),a1
	dbf	d4,.ck
	move.w	d5,d0
	tst.w	d6
	beq	grpset			; richtig: Tor auf
	lea	puzobj,a1		; falsch: Steine springen heraus
	move.w	npuz,d4
	subq.w	#1,d4
.wl:	cmp.w	#3,(a1)
	bne.s	.wn
	cmp.w	6(a1),d5
	bne.s	.wn
	clr.w	12(a1)
	moveq	#P_RUNE0,d2
	move.w	2(a1),d0
	move.w	4(a1),d1
	bsr	pset
	move.w	2(a1),d0		; Funken am Sockel
	lsl.w	#4,d0
	addq.w	#4,d0
	move.w	4(a1),d1
	lsl.w	#4,d1
	movem.l	d4-d5/a1,-(sp)
	bsr	spawn_spark
	movem.l	(sp)+,d4-d5/a1
.wn:	lea	PZ_SIZE(a1),a1
	dbf	d4,.wl
	move.w	#2,sndstone
	move.w	#8,shake
	moveq	#MSG_WRONG,d1
	bsr	flash_msg
	bra	tal_wake

; ---- Druckplatte: Block darauf oder der Held steht darauf
.plate:	move.w	2(a3),d0
	move.w	4(a3),d1
	subq.w	#1,d1
	bsr	gett
	cmp.b	ptl+P_BLOCK,d2
	beq.s	.pr
	tst.w	onground
	beq.s	.np
	movem.w	talbox,d4-d6
	move.w	4(a3),d1
	lsl.w	#4,d1
	sub.w	d6,d1
	subq.w	#1,d1
	cmp.w	#2,d1
	bhi.s	.np
	move.w	2(a3),d0
	lsl.w	#4,d0
	cmp.w	d0,d5
	blt.s	.np
	add.w	#15,d0
	cmp.w	d0,d4
	bgt.s	.np
.pr:	move.w	6(a3),d0
	lea	grpprs,a0
	addq.b	#1,(a0,d0.w)
	tst.w	12(a3)
	bne	.r
	move.w	#1,12(a3)
	moveq	#P_PLDN,d2
	bra.s	.ps
.np:	tst.w	12(a3)
	beq	.r
	clr.w	12(a3)
	moveq	#P_PLUP,d2
.ps:	move.w	2(a3),d0
	move.w	4(a3),d1
	bsr	pset
	move.w	#1,sndclink
	rts

; ---- Saeule: waechst (Gruppe aktiv) bis a Kacheln hoch, sonst sinkt sie
.rise:	move.w	taltim,d0
	and.w	#7,d0
	bne	.r
	move.w	6(a3),d0
	move.w	grpact,d1
	or.w	grpdone,d1
	btst	d0,d1
	beq.s	.rdn
	move.w	12(a3),d0
	cmp.w	8(a3),d0
	bge	.r
	move.w	4(a3),d1
	sub.w	d0,d1
	move.w	2(a3),d0
	bsr	gett
	bsr	isfree
	bne	.r
	bsr	inhero
	bne	.r
	moveq	#P_RISE,d2
	bsr	pset
	addq.w	#1,12(a3)
	move.w	#1,sndclink
	move.w	#1,beamdirty
	rts
.rdn:	move.w	12(a3),d0
	beq	.r
	subq.w	#1,d0
	move.w	d0,12(a3)
	move.w	4(a3),d1
	sub.w	d0,d1
	move.w	2(a3),d0
	bsr	pclr
	move.w	#1,beamdirty
	rts

; ---- Wasser: laeuft ab (Gruppe aktiv), Zeile fuer Zeile von oben; sonst laeuft es wieder voll
.water:	move.w	taltim,d0
	and.w	#7,d0
	bne	.r
	move.w	6(a3),d0
	move.w	grpact,d1
	or.w	grpdone,d1
	btst	d0,d1
	beq.s	.wup
	move.w	12(a3),d0
	cmp.w	10(a3),d0
	bge	.r
	move.w	4(a3),d1
	add.w	d0,d1
	addq.w	#1,12(a3)
	move.w	8(a3),d4
	subq.w	#1,d4
	move.w	2(a3),d0
.wd:	bsr	gett
	cmp.b	ptl+P_WATER,d2
	bne.s	.wd1
	bsr	pclr
.wd1:	addq.w	#1,d0
	dbf	d4,.wd
	move.w	#1,sndhiss
	rts
.wup:	move.w	12(a3),d0
	beq	.r
	subq.w	#1,d0
	move.w	d0,12(a3)
	move.w	4(a3),d1
	add.w	d0,d1
	move.w	8(a3),d4
	subq.w	#1,d4
	move.w	2(a3),d0
.wu:	bsr	gett
	tst.b	d2
	bne.s	.wu1
	moveq	#P_WATER,d2
	bsr	pset
.wu1:	addq.w	#1,d0
	dbf	d4,.wu
	rts

; ---- Spiegel: Feuer daran -> dreht sich ("/" <-> "\")
.mirror:
	tst.w	d7
	beq	.r
	bsr	beam_fixed		; 0.141 (soleil0815: "Tuer offen, aber der Strahl geht ganz woanders hin"): sitzt der
	bne	.r			; Strahl im Schloss, bleiben die Spiegel stehen (sonst dreht man sie beim Weiterlaufen weg)
	moveq	#1,d2
	bsr	near
	beq	.r
	move.w	#1,usedone
	eor.w	#1,12(a3)
	moveq	#P_MIRA,d2
	add.w	12(a3),d2
	move.w	2(a3),d0
	move.w	4(a3),d1
	bsr	pset
	move.w	#1,sndclink
	move.w	#1,beamdirty
	rts

; ---- Hebel (einmal): Gruppe erfuellt (Abkuerzung)
.lever:	tst.w	12(a3)
	bne	.r
	tst.w	d7
	beq	.r
	moveq	#1,d2
	bsr	near
	beq	.r
	move.w	#1,usedone
	move.w	8(a3),d0		; 0.127 (soleil0815: "die Luke darf nicht aufgehen, solange die Knoten fehlen"):
	beq.s	.lv1			; a = Gruppe + 1, die erst erfuellt sein muss - sonst Meldung
	subq.w	#1,d0
	move.w	grpdone,d1
	btst	d0,d1
	bne.s	.lv1
	moveq	#MSG_NODES,d1
	bsr	flash_msg
	move.w	#3,sndclink
	rts
.lv1:	move.w	#1,12(a3)
	move.w	2(a3),d0
	move.w	4(a3),d1
	moveq	#P_LEV1,d2
	bsr	pset
	move.w	#1,sndclink
	move.w	6(a3),d0
	bra	grpset

; 0.144: gehoert der Block (Anfangsplatz a2) zum Hebel in Spalte rslcol? Z = ja (hoechstens 48 Spalten entfernt)
.rsnear:
	move.w	d0,-(sp)
	move.w	2(a2),d0
	sub.w	rslcol,d0
	bpl.s	.rsn1
	neg.w	d0
.rsn1:	cmp.w	#48,d0
	shi	d0			; d0.b = $ff, wenn zu weit weg
	tst.b	d0
	movem.w	(sp)+,d0		; (movem aendert die Flags nicht)
	rts

; ---- Rueckstell-Hebel: alle Bloecke an ihren Anfangsplatz (soleil0815: "falsche Reihenfolge nie endgueltig")
.reset:	tst.w	d7
	beq	.r
	moveq	#1,d2
	bsr	near
	beq	.r
	move.w	#1,usedone
	clr.w	sldt			; 0.144: gleitet gerade eine Kiste - abbrechen (sie kommt an den Anfangsplatz)
	eor.w	#1,12(a3)
	moveq	#P_LEV0,d2
	add.w	12(a3),d2
	move.w	2(a3),d0
	move.w	4(a3),d1
	bsr	pset
	; 0.144 (soleil0815, 7-1: "der Hebel rechts unten zeigt auf eine Kiste ganz links oben - voelliger Quatsch"):
	; ein Hebel stellt nur die Bloecke seines Raetsels zurueck - die, deren Anfangsplatz hoechstens 48 Spalten
	; von ihm entfernt ist (vorher alle Bloecke des Abschnitts, samt Kamerafahrt quer durch die Karte).
	move.w	2(a3),rslcol		; Spalte des Hebels
	lea	puzobj,a1		; erst die Bloecke weg ...
	move.l	puzsrc,a2
	move.w	npuz,d4
	subq.w	#1,d4
.rs1:	cmp.w	#12,(a1)
	bne.s	.rs2
	bsr	.rsnear
	bne.s	.rs2
	bsr	.rsplt			; 0.164k (soleil0815, 7-1: "Raetsel geloest, Hebel holt die Saeure zurueck - Unsinn"):
	bne.s	.rs2			; ein Block, der auf seiner Druckplatte liegt, bleibt dort
	move.w	2(a1),d0
	move.w	4(a1),d1
	bsr	gett
	cmp.b	ptl+P_BLOCK,d2
	bne.s	.rs2
	bsr	pclr
.rs2:	lea	PZ_SIZE(a1),a1
	lea	12(a2),a2
	dbf	d4,.rs1
	lea	puzobj,a1		; ... dann an den Anfangsplatz (aus der Leveltabelle)
	move.l	puzsrc,a2
	move.w	npuz,d4
	subq.w	#1,d4
.rs3:	cmp.w	#12,(a1)
	bne.s	.rs4
	bsr	.rsnear
	bne.s	.rs4
	bsr	.rsplt
	bne	.rs4
	move.w	2(a2),d0
	move.w	4(a2),d1
	moveq	#0,d5			; d5 = Block war woanders (d3 ist der Zaehler in tal_tick)
	cmp.w	2(a1),d0
	sne	d5
	cmp.w	4(a1),d1
	beq.s	.rs7
	moveq	#1,d5
.rs7:	move.w	d0,2(a1)
	move.w	d1,4(a1)
	moveq	#P_BLOCK,d2
	bsr	pset
	tst.w	12(a1)			; 0.144 (soleil0815, 7-2: "die Kamera schwenkt auf eine Kiste, die schon dasteht"):
	beq.s	.rs4			; Kamerafahrt nur zu Kisten, die der Held wirklich verschoben hatte
	clr.w	12(a1)
	tst.b	d5
	beq.s	.rs4
	lsl.w	#4,d0			; 0.128 (soleil0815: "der Hebel - was macht der?"): liegt der Anfangsplatz
	addq.w	#8,d0			; ausserhalb des Bildes, faehrt die Kamera hin (der letzte solche Block)
	lsl.w	#4,d1
	addq.w	#8,d1
	move.w	d0,d2
	sub.w	camx,d2
	cmp.w	#16,d2
	blt.s	.rs5
	cmp.w	#304,d2
	bgt.s	.rs5
	move.w	d1,d2
	sub.w	camy,d2
	cmp.w	#16,d2
	blt.s	.rs5
	cmp.w	#GH-16,d2
	ble.s	.rs4
.rs5:	move.w	d0,lookx
	move.w	d1,looky
	move.w	#LOOKBACK+80,looktm	; 0.141: Haltezeit am Ziel (zaehlt erst nach der Ankunft - main.s cam_look)
	clr.w	lookarr
.rs4:	lea	PZ_SIZE(a1),a1
	lea	12(a2),a2
	dbf	d4,.rs3
	move.w	#1,sndstone
	tst.w	looktm
	beq.s	.rs6
	move.w	#2,sndstone		; Rumpeln dort
.rs6:	move.w	#1,beamdirty
	rts
; Block (a1) liegt auf einer gedrueckten Platte? -> Z geloescht (ne). Aendert nur die Flags.
.rsplt:	movem.l	d0-d2,-(sp)
	move.w	2(a1),d0
	move.w	4(a1),d1
	bsr	gett
	cmp.b	ptl+P_BLOCK,d2		; steht der Block noch dort?
	bne.s	.rp0
	move.w	2(a1),d0
	move.w	4(a1),d1
	addq.w	#1,d1
	bsr	gett
	cmp.b	ptl+P_PLDN,d2
	bne.s	.rp0
	movem.l	(sp)+,d0-d2
	move	#0,ccr			; ne
	rts
.rp0:	movem.l	(sp)+,d0-d2
	move	#4,ccr			; eq
	rts

; ---- Block: faellt, wenn darunter frei ist (alle 4 Schritte eine Kachel)
.block:	move.w	taltim,d0
	and.w	#3,d0
	bne	.r
	move.w	2(a3),d0
	move.w	4(a3),d1
	bsr	gett
	cmp.b	ptl+P_BLOCK,d2
	bne	.r
	addq.w	#1,d1
	bsr	gett
	bsr	isfree
	bne	.r
	bsr	inhero
	bne	.r
	subq.w	#1,d1
	bsr	pclr
	addq.w	#1,d1
	moveq	#P_BLOCK,d2
	bsr	pset
	move.w	d1,4(a3)
	move.w	#1,beamdirty
	rts

; ---- Tor: Gruppe erfuellt -> Zeile fuer Zeile von unten verschwinden (hebt sich)
.gate:	move.w	12(a3),d0
	cmp.w	#99,d0
	beq	.r
	tst.w	d0
	bne	.go
	move.w	6(a3),d0
	move.w	grpdone,d1
	cmp.w	#10,level		; 0.139 (soleil0815: "alle Kisten auf den Schaltflaechen, aber die letzte Tuer geht nicht
	blt.s	.gt0			; auf"): Druckplatten setzen nur "aktiv" - in 7-x oeffnet das Tor auch dann (und bleibt offen)
	or.w	grpact,d1
.gt0:	btst	d0,d1
	bne	.gop
	cmp.w	#10,level		; 0.138: in 7-x sagt das geschlossene Tor, was fehlt (Knoten: "NODES n/3")
	blt	.r
	move.w	taltim,d1		; 0.139: drei Lampen ueber dem Tor zeigen, wie viel schon erfuellt ist
	and.w	#15,d1
	bne.s	.gnl
	bsr	gate_lamps
.gnl:
	move.w	taltim,d1
	and.w	#63,d1
	bne	.r
	moveq	#4,d2
	bsr	near
	beq	.r
	lea	grpcnt,a0
	moveq	#MSG_SEALD,d1
	cmp.b	#3,(a0,d0.w)
	bne.s	.gm
	lea	grplit,a0
	moveq	#0,d1
	move.b	(a0,d0.w),d1
	add.w	#MSG_ND,d1
	cmp.w	#MSG_ND,d1
	bne.s	.gm
	moveq	#MSG_NODES,d1
.gm:	bra	flash_msg
.gop:	cmp.w	#10,level		; 0.139: erfuellt merken (Platten koennen spaeter zurueckgestellt werden), alle Lampen an
	blt.s	.gop1
	bsr	grpset
	moveq	#3,d1
	bsr	gate_lamp_set
.gop1:	move.w	#1,12(a3)
	clr.w	14(a3)
	move.w	#2,sndstone
	move.w	#10,shake
	rts
.go:	addq.w	#1,14(a3)
	cmp.w	#8,14(a3)
	blt	.r
	clr.w	14(a3)
	move.w	4(a3),d1		; Zeile: unten zuerst
	add.w	10(a3),d1
	sub.w	d0,d1
	move.w	8(a3),d4
	subq.w	#1,d4
	move.w	2(a3),d0
.gr:	bsr	pclr
	addq.w	#1,d0
	dbf	d4,.gr
	move.w	#1,sndclink
	move.w	12(a3),d0
	addq.w	#1,d0
	cmp.w	10(a3),d0
	blo.s	.g2
	cmp.w	#4,10(a3)		; 0.141 (soleil0815: "hast du die Tuer weggebaut? Mach, dass die Tuer offen steht"):
	bhs.s	.g3			; hohe Panzertore (4 Kacheln) fahren hoch und bleiben oben sichtbar - die oberste
	cmp.w	10(a3),d0		; Reihe bleibt als hochgezogenes Schott stehen; niedrige Tore verschwinden wie bisher
	bls.s	.g2
.g3:	moveq	#99,d0
	move.w	#1,beamdirty
.g2:	move.w	d0,12(a3)
.r:	rts

; ---- Strahlquelle ohne Runenstein (b = Farbe + 1): Feuer daran mit dem Stein -> sie leuchtet, der Strahl geht los
.emit:	tst.w	12(a3)
	bne	.r
	tst.w	10(a3)
	beq	.r
	tst.w	d7
	beq	.r
	moveq	#1,d2
	bsr	near
	beq	.r
	move.w	#1,usedone
	cmp.w	#10,level		; 0.133 (soleil0815: "den Lichtschalter nicht gefunden"): in 7-1/7-2 gibt es keine Runen -
	bge.s	.em1			; die Energiequelle ist selbst der Schalter (Feuer daneben schaltet sie ein)
	move.w	10(a3),d0
	subq.w	#1,d0
	move.w	stones,d1
	btst	d0,d1
	bne.s	.em1
	moveq	#MSG_RUNE,d1
	bsr	flash_msg
	move.w	#3,sndclink
	rts
.em1:	move.w	#1,12(a3)
	move.w	2(a3),d0
	move.w	4(a3),d1
	moveq	#P_EMIT,d2
	bsr	pset
	move.w	#1,sndping
	move.w	#1,beamdirty
	rts

; ---- Runenstein (a = Farbe): beruehren -> aufgehoben; Anzeige "RUNES n/3" bleibt im Meldungsfeld
.stone:	tst.w	12(a3)
	bne	.r
	moveq	#1,d2
	bsr	near
	beq	.r
	move.w	#1,12(a3)
	move.w	2(a3),d0
	move.w	4(a3),d1
	bsr	pclr
	move.w	8(a3),d0
	move.w	stones,d1
	bset	d0,d1
	move.w	d1,stones
	addq.w	#1,nstones
	moveq	#MSG_RN,d1
	add.w	nstones,d1
	move.w	d1,lv_msg
	bsr	flash_msg
	move.w	d1,msgback		; nach dem Aufblinken bleibt die Anzeige stehen
	move.w	#1,sndfund
	move.w	#4,shake
	rts

; ---- Scheinwand (a x b Kacheln): der Held geht hinein -> sie zerfaellt
.fake:	tst.w	12(a3)
	bne	.r
	movem.w	talbox,d4-d6
	move.w	2(a3),d0
	lsl.w	#4,d0
	cmp.w	d0,d5
	blt	.r
	move.w	8(a3),d1
	lsl.w	#4,d1
	add.w	d1,d0
	cmp.w	d0,d4
	bgt	.r
	move.w	4(a3),d0
	lsl.w	#4,d0
	cmp.w	d0,d6
	blt	.r
	move.w	10(a3),d1
	lsl.w	#4,d1
	add.w	d1,d0
	sub.w	#40,d6
	cmp.w	d0,d6
	bgt	.r
	move.w	#1,12(a3)
	move.w	4(a3),d1
	move.w	10(a3),d5
	subq.w	#1,d5
.fk1:	move.w	2(a3),d0
	move.w	8(a3),d4
	subq.w	#1,d4
.fk2:	bsr	gett
	cmp.b	ptl+P_FAKE,d2
	bne.s	.fk3
	bsr	pclr
.fk3:	addq.w	#1,d0
	dbf	d4,.fk2
	addq.w	#1,d1
	dbf	d5,.fk1
	move.w	#2,sndstone
	move.w	#4,shake
	rts

; ---- nach allen Teilen: Plattengruppen, Schieben, Strahl
.after:	tst.w	d7			; 0.127: Feuer, aber nichts zum Benutzen: das Gewehr hat keine Energie -
	beq.s	.nclk			; trockenes Klicken und ein Funke an der Muendung
	tst.w	usedone
	bne.s	.nclk
	bsr	tal_noweap		; 0.133 (soleil0815: "die Waffe hat Ladehemmung - vom Vorgaengerabschnitt uebernommen"):
	beq.s	.nclk			; nur ohne Waffe (Tal) - mit Waffe (Tal nach der Kiste, 7-1, 7-2) kein Klicken
	move.w	#3,sndclink
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#40,d0
	tst.w	facing
	beq.s	.cr
	sub.w	#36,d0
.cr:	move.l	hy,d1
	asr.l	#4,d1
	add.w	#20,d1
	bsr	spawn_spark
.nclk:	lea	grpprs,a0
	lea	grpcnt,a1
	moveq	#0,d1
	moveq	#15,d0
.ga:	move.b	(a0,d0.w),d2
	beq.s	.gn
	cmp.b	(a1,d0.w),d2
	blo.s	.gn
	bset	d0,d1
.gn:	dbf	d0,.ga
	move.w	grpact,d2		; 0.164o (soleil0815: "ich weiss nicht, wofuer die Druckplatte ist"): wird eine Gruppe durch
	move.w	d1,grpact		; Platten neu aktiv, faehrt die Kamera wie beim Hebel dorthin, wo sich etwas tut (Tor,
	not.w	d2			; Wasser, Saeule) - wenn es nicht ohnehin im Bild ist; je Gruppe nur einmal
	and.w	d1,d2
	move.w	grpshown,d0
	not.w	d0
	and.w	d0,d2
	beq.s	.gnn
	or.w	d2,grpshown
	moveq	#15,d0
.gs:	btst	d0,d2
	beq.s	.gs1
	bsr	tal_show
.gs1:	dbf	d0,.gs
.gnn:
	bsr	sld_tick		; 0.144: Kiste gleitet Pixel fuer Pixel (Held schiebt mit)
	tst.w	sldt
	bne	.npush
	; ---- Schieben: am Boden gegen einen Block laufen (12 Schritte) -> eine Kachel weiter
	tst.w	gstate
	bne	.npush
	tst.w	onground
	beq	.npush0
	tst.w	ball
	bne	.npush0
	move.w	inp,d0
	moveq	#1,d6
	btst	#1,d0
	bne.s	.pd
	moveq	#-1,d6
	btst	#0,d0
	beq	.npush0
.pd:	movem.w	talbox,d0-d2		; d0 links, d1 rechts, d2 Fuss
	tst.w	d6
	bmi.s	.pl
	move.w	d1,d0
	addq.w	#2,d0
	bra.s	.pp
.pl:	subq.w	#3,d0
.pp:	asr.w	#4,d0
	move.w	d2,d1
	subq.w	#8,d1
	asr.w	#4,d1
	bsr	gett
	cmp.b	ptl+P_BLOCK,d2
	bne	.npush0
	cmp.w	pushdir,d6
	beq.s	.pc
	clr.w	pushcnt
	move.w	d6,pushdir
.pc:
	moveq	#9,d2			; 0.141 (soleil0815: "das Schieben sieht ... aus"): tiefe Schiebe-Haltung aus seinem
	tst.w	d6			; Gemini-Blatt (Heldenbild 9, links 22), solange er gegen den Block drueckt
	bpl.s	.pf
	moveq	#22,d2
.pf:	move.w	d2,heroframe
	addq.w	#1,pushcnt
	cmp.w	#12,pushcnt
	blt	.npush
	clr.w	pushcnt
	cmp.w	#10,level		; 0.137 (soleil0815: "der Stein faellt so, dass ich ihn nur aus der Saeure schieben kann"):
	blt.s	.pnl			; in 7-1/7-2 bleibt eine Kiste auf ihrer Druckplatte liegen - man schiebt sie nicht
	movem.l	d0-d1,-(sp)		; mehr versehentlich hinunter (ins Becken). Der Hebel stellt sie zurueck.
	addq.w	#1,d1
	bsr	gett
	movem.l	(sp)+,d0-d1
	cmp.b	ptl+P_PLDN,d2
	beq	.npush
	cmp.b	ptl+P_PLUP,d2
	beq	.npush
.pnl:	move.w	d0,d4			; Block bei d4/d1 -> Ziel d0+d6
	add.w	d6,d0
	bsr	gett
	bsr	isfree
	bne	.npush
	; 0.144 (soleil0815: "Kiste schieben sieht unbeholfen aus - sie springt 16 Pixel"): die Kiste gleitet jetzt
	; in 16 Bildern Pixel fuer Pixel ins Nachbarfeld (als BOB, die Kachel erst am Ziel); der Held geht mit.
	move.w	d0,sldtc		; Zielspalte
	move.w	d4,sldsc		; Startspalte
	move.w	d1,sldr
	move.w	d6,slddir
	move.w	d4,d2
	lsl.w	#4,d2
	move.w	d2,sldx
	move.w	#16,sldt
	bsr	sld_mkbob		; Bild der Kiste aus ihrer Kachel (Bank der Startspalte)
	move.w	d4,d0
	bsr	pclr			; Startfeld leer - die Kiste ist jetzt der BOB
	move.w	#1,sndstone		; Schleifen/Rumpeln beim Anschieben
	bra.s	.npush
.npush0:
	clr.w	pushcnt
.npush:
	; ---- Lichtstrahl neu verfolgen
	tst.w	beamdirty
	beq	.xx
	clr.w	beamdirty
	bsr	beam_trace
.xx:	movem.l	(sp)+,d0-d7/a0-a6
.x0:	rts

;-----------------------------------------------------------------------------
; Strahl: alte Strahlkacheln weg, von der Quelle (Art 8, a = Richtung 0 rechts, 1 links, 2 hoch, 3 runter)
; durch leere Zellen und Einweg-Plattformen; "/" und "\" lenken um; das Schloss (Art 9) wird erfuellt.
beam_trace:
	; 0.157 (soleil0815: Kistenbild blieb in 7-2 in der Luft stehen): der Strahl in 7-2 ist 85 Kacheln lang - bisher wurde
	; er jedes Mal ganz geloescht und neu gesetzt (170 Neuzeichnen-Eintraege, die Liste fasst 128). Dann gingen andere
	; Eintraege verloren, z. B. "Feld leer" der fallenden Kiste. Jetzt: neuen Weg in die zweite Liste verfolgen (alte
	; Strahlkacheln gelten als frei), nur geaenderte Kacheln setzen, danach nur alte Kacheln abseits des neuen Wegs loeschen.
	move.l	beamcur,beamoldp
	move.w	nbeam,beamoldn
	lea	beamcells,a0
	cmp.l	beamcur,a0
	bne.s	.b1
	lea	beamcells2,a0
.b1:	move.l	a0,beamcur
	clr.w	nbeam
	bsr.s	beam_path
	move.w	beamoldn,d4		; gemeinsamer Anfang bleibt unberuehrt
	move.w	nbeam,d5
	move.l	beamoldp,a2
	move.l	beamcur,a3
.pf:	tst.w	d4
	beq.s	.done
	tst.w	d5
	beq.s	.rest
	cmpm.l	(a2)+,(a3)+
	bne.s	.pd
	subq.w	#1,d4
	subq.w	#1,d5
	bra.s	.pf
.pd:	subq.l	#4,a2
	subq.l	#4,a3
.rest:	subq.w	#1,d4			; restliche alte Kacheln: liegen sie nicht auf dem neuen Weg -> loeschen
.c0:	move.w	(a2)+,d0
	move.w	(a2)+,d1
	move.l	a3,a1
	move.w	d5,d6
	bra.s	.k1
.k0:	cmp.w	(a1)+,d0
	bne.s	.k2
	cmp.w	(a1),d1
	beq.s	.c1
.k2:	addq.l	#2,a1
.k1:	dbf	d6,.k0
	bsr	gett
	cmp.b	ptl+P_BEAMH,d2
	beq.s	.cl
	cmp.b	ptl+P_BEAMV,d2
	bne.s	.c1
.cl:	bsr	pclr
.c1:	dbf	d4,.c0
.done:	rts

beam_path:
	lea	puzobj,a3		; Quelle suchen
	move.w	npuz,d4
	subq.w	#1,d4
.fe:	cmp.w	#8,(a3)
	beq.s	.fq
	lea	PZ_SIZE(a3),a3
	dbf	d4,.fe
	rts
.fq:	tst.w	10(a3)		; 0.127: Quelle braucht einen Runenstein und hat noch keinen
	beq.s	.fq1
	tst.w	12(a3)
	bne.s	.fq1
	rts
.fq1:	move.w	2(a3),d0
	move.w	4(a3),d1
	moveq	#1,d4			; d4/d5 = Richtung x/y
	moveq	#0,d5
	move.w	8(a3),d2
	beq.s	.go
	moveq	#-1,d4
	cmp.w	#1,d2
	beq.s	.go
	moveq	#0,d4
	moveq	#-1,d5
	cmp.w	#2,d2
	beq.s	.go
	moveq	#1,d5
.go:	move.l	beamcur,a2
	move.w	#NBEAM-1,d6		; 0.138: moveq reicht fuer 160 nicht (war -97!)
.st:	add.w	d4,d0
	add.w	d5,d1
	bsr	gett
	bsr	isfree
	beq.s	.draw
	cmp.b	ptl+P_MIRA,d2		; "/": (dx,dy) -> (-dy,-dx)
	bne.s	.m2
	move.w	d4,d2
	move.w	d5,d4
	neg.w	d4
	move.w	d2,d5
	neg.w	d5
	bra.s	.nx
.m2:	cmp.b	ptl+P_MIRB,d2		; "\": (dx,dy) -> (dy,dx)
	bne.s	.m3
	exg	d4,d5
	bra.s	.nx
.m3:	cmp.b	ptl+P_LOCK0,d2
	beq.s	.lock
	movem.l	d0-d3/a0,-(sp)		; Einweg-Plattform? (Flags dieser Kachel)
	lsl.w	#4,d0
	lsl.w	#4,d1
	bsr	tileflags
	move.w	d3,d7
	movem.l	(sp)+,d0-d3/a0
	cmp.b	#2,d7
	beq.s	.nx
	rts				; Wand: Ende
.draw:	move.b	d2,d3			; 0.157: Kachel jetzt (gett oben)
	moveq	#P_BEAMH,d2
	tst.w	d4
	bne.s	.dh
	moveq	#P_BEAMV,d2
.dh:	lea	ptl,a0			; liegt dort schon derselbe Strahl -> nichts neu zeichnen
	cmp.b	(a0,d2.w),d3
	beq.s	.ds
	bsr	pset
.ds:
	move.w	d0,(a2)+
	move.w	d1,(a2)+
	addq.w	#1,nbeam
.nx:	dbf	d6,.st
	rts
.lock:	lea	puzobj,a1
	move.w	npuz,d6
	subq.w	#1,d6
.fl:	cmp.w	#9,(a1)
	bne.s	.fl1
	cmp.w	2(a1),d0
	bne.s	.fl1
	cmp.w	4(a1),d1
	bne.s	.fl1
	tst.w	12(a1)
	bne.s	.fl1
	move.w	#1,12(a1)
	moveq	#P_LOCK1,d2
	bsr	pset
	move.w	6(a1),d0
	bra	grpset
.fl1:	lea	PZ_SIZE(a1),a1
	dbf	d6,.fl
	rts

;-----------------------------------------------------------------------------
; 0.144: gleitende Kiste. sld_tick einmal je Bild (aus tal_tick): Kiste 1 Pixel weiter, Held bleibt dahinter
; (er schiebt mit, in Schiebe-Haltung), BOB im Bild B einreihen; nach 16 Bildern Kachel ans Ziel, Raetsel weiter.
sld_tick:
	tst.w	sldt
	beq	.x0
	movem.l	d0-d7/a0-a6,-(sp)
	subq.w	#1,sldt
	move.w	slddir,d0
	add.w	d0,sldx
	; Held darf nicht in die Kiste: Vorderkante hinter der Kiste halten. Drueckt er weiter in Schieberichtung
	; (am Boden, hoechstens 8 Pixel hinter der Kiste), geht er mit - in Schiebe-Haltung, ohne Luecke.
	movem.w	talbox,d4-d5		; d4 links, d5 rechts
	moveq	#0,d3			; 1 = Held drueckt mit
	tst.w	onground
	beq.s	.nh
	move.w	inp,d0
	tst.w	slddir
	bmi.s	.il
	btst	#1,d0
	bra.s	.ic
.il:	btst	#0,d0
.ic:	beq.s	.nh
	moveq	#1,d3
.nh:	tst.w	slddir
	bmi.s	.hl
	move.w	sldx,d2
	subq.w	#1,d2			; rechts schieben: rechte Kante = Kiste links - 1
	sub.w	d5,d2			; d2 = Verschiebung (negativ: steckt drin)
	bra.s	.hc
.hl:	move.w	sldx,d2
	add.w	#16,d2			; links schieben: linke Kante = Kiste rechts + 1
	sub.w	d4,d2
	neg.w	d2			; d2 > 0: Luecke, < 0: steckt drin (in Schieberichtung gezaehlt)
	bsr.s	.hc0
	neg.w	d2
	bra.s	.hmv
.hc:	bsr.s	.hc0
	bra.s	.hmv
.hc0:	tst.w	d2			; in Schieberichtung gezaehlt: <0 drin -> immer zurueck, >0 Luecke -> nur nachziehen,
	bmi.s	.hc2			; wenn er mitdrueckt und nah genug ist
	tst.w	d3
	beq.s	.hc1
	cmp.w	#8,d2
	ble.s	.hc2
.hc1:	moveq	#0,d2
	moveq	#0,d3
.hc2:	rts
.hmv:	tst.w	d2
	beq.s	.hp
	add.w	d2,talbox
	add.w	d2,talbox+2
	ext.l	d2
	lsl.l	#4,d2
	add.l	d2,hx
	moveq	#1,d3
.hp:	tst.w	d3
	beq.s	.hok
	moveq	#9,d2			; Held drueckt gegen die Kiste: Schiebe-Haltung
	tst.w	slddir
	bpl.s	.hf
	moveq	#22,d2
.hf:	move.w	d2,heroframe
.hok:	tst.w	sldt
	beq.s	.end
	tst.w	phase			; BOBs nur im Bild B einreihen (dort wird die Liste gebaut)
	beq.s	.x
	move.w	sldx,d0
	move.w	sldr,d1
	lsl.w	#4,d1
	lea	sldbob,a0
	lea	sldbob+256,a1
	moveq	#2,d2
	moveq	#16,d3
	bsr	bob_add
	bra.s	.x
.end:	move.w	sldtc,d0		; angekommen: Kachel ans Ziel
	move.w	sldr,d1
	moveq	#P_BLOCK,d2
	bsr	pset
	lea	puzobj,a1		; welcher Block?
	move.w	npuz,d2
	subq.w	#1,d2
.fb:	cmp.w	#12,(a1)
	bne.s	.fb1
	move.w	sldsc,d3
	cmp.w	2(a1),d3
	bne.s	.fb1
	cmp.w	4(a1),d1
	bne.s	.fb1
	move.w	d0,2(a1)
	move.w	#1,12(a1)		; 0.144: vom Helden verschoben (nur dann zeigt der Rueckstell-Hebel sie)
	bra.s	.fb2
.fb1:	lea	PZ_SIZE(a1),a1
	dbf	d2,.fb
.fb2:	move.w	#1,beamdirty
.x:	movem.l	(sp)+,d0-d7/a0-a6
.x0:	rts

; Bild der Kiste: Kachel ptl+P_BLOCK (Bank der Spalte sldsc) -> BOB 32 x 16 (4 Ebenen verschachtelt, Leerwort
; rechts fuer die Verschiebung) und Maske (alle gesetzten Punkte). Zerstoert nichts.
sld_mkbob:
	movem.l	d0-d3/a0-a2,-(sp)
	lea	colbank,a0
	moveq	#0,d2
	move.w	sldsc,d0
	move.b	(a0,d0.w),d2
	lsl.w	#8,d2
	lsl.w	#2,d2
	lea	tiletab,a0
	add.w	d2,a0
	moveq	#0,d3
	move.b	ptl+P_BLOCK,d3
	lsl.w	#2,d3
	move.l	(a0,d3.w),a0		; Kacheldaten: 16 Zeilen x 4 Ebenen, je ein Wort
	lea	sldbob,a1
	lea	sldbob+256,a2
	moveq	#15,d1
.r:	moveq	#0,d2			; Maske dieser Zeile
	moveq	#3,d3
.p:	move.w	(a0)+,d0
	or.w	d0,d2
	move.w	d0,(a1)+
	clr.w	(a1)+
	dbf	d3,.p
	moveq	#3,d3
.m:	move.w	d2,(a2)+
	clr.w	(a2)+
	dbf	d3,.m
	dbf	d1,.r
	movem.l	(sp)+,d0-d3/a0-a2
	rts

	section	talchip,bss_c
sldbob:		ds.b	512		; 0.144: gleitende Kiste (256 Daten + 256 Maske)
	section	code,code

	section	talvars,bss
sldt:		ds.w	1		; 0.144: Kiste gleitet noch so viele Bilder
rslcol:		ds.w	1		; 0.144: Spalte des benutzten Rueckstell-Hebels
sldx:		ds.w	1		; linke Kante (Pixel)
sldr:		ds.w	1		; Zeile
sldsc:		ds.w	1		; Startspalte
sldtc:		ds.w	1		; Zielspalte
slddir:		ds.w	1		; +1 / -1
puzsrc:		ds.l	1
npuz:		ds.w	1
grpdone:	ds.w	1
grpshown:	ds.w	1		; 0.164o: Gruppen, zu denen die Kamera schon einmal fuhr (Platten)
grpact:		ds.w	1
taltim:		ds.w	1
talperm:	ds.w	2		; 0.129: gewuerfelte Runen-Reihenfolge je Tal-Abschnitt (0 = noch nicht)
	ifd	LOOKTEST
ltdone:		ds.w	1
	endif
usel:		ds.w	1
pushcnt:	ds.w	1
pushdir:	ds.w	1
beamdirty:	ds.w	1
nbeam:		ds.w	1
usedone:	ds.w	1
bfres:		ds.w	1		; 0.141: Ergebnis von beam_fixed
twhold:		ds.w	1		; 0.141: Feuer benutzt gerade ein Teil - kein Schuss bis zum Loslassen
twprev:		ds.w	1		; 0.141: Feuer war schon gedrueckt
looktm:		ds.w	1		; 0.128: Kamerafahrt (Bilder)
lookarr:	ds.w	1		; 0.141: Kamera ist am Ziel angekommen (Haltezeit laeuft)
lookx:		ds.w	1
looky:		ds.w	1
stones:		ds.w	1		; 0.127: aufgehobene Runensteine (Bit = Farbe)
nstones:	ds.w	1
talbox:	ds.w	3
grpcnt:		ds.b	16
grplit:		ds.b	16
grpprs:		ds.b	16
ptl:		ds.b	P_NUM
	even
puzobj:		ds.b	NPUZ*PZ_SIZE
beamcells:	ds.w	NBEAM*2
beamcells2:	ds.w	NBEAM*2	; 0.157: zweite Liste (neuer Weg)
beamcur:	ds.l	1		; gueltige Liste
beamoldp:	ds.l	1
beamoldn:	ds.w	1
pendlost:	ds.w	1		; 0.157: ein Neuzeichnen-Eintrag ging verloren
	section	code,code
