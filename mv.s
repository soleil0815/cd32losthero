;=============================================================================
; 0.93: Metroidvania - Faehigkeiten, Kapseln und Sperren
;
; abil (Bits): 0 Supersprung  1 Dash  2 Kugel  3 Greifhaken  4 Schutz  5 Kettenblitz
; Eingabe (inp): Bit 8 Dash (C, rechte Alt-Taste, CD32 R), Bit 9 Haken (V, Ctrl, CD32 L),
;                Bit 10 Schutz (Z; oder runter + Kettenblitz-Taste)
; Doppeltipp links/rechts = Dash, Doppeltipp runter (am Boden) = Kugel, hoch/Springen = aufrollen.
;
; Sperren je Level (lv_gate, 4 Woerter): Art, Spalte, Zeile, Laenge/Faehigkeit
;   1 Kapsel (Zeile = Boden darunter)  2 Energiemembran (feste Kacheln, bricht beim Dash)
;   3 Ankerring (Haken)                4 Laserzaun (wirft zurueck, ausser mit Schutz)
;=============================================================================
	section	code,code
DASHT		equ	12		; Bilder
DOORT		equ	60		; 0.103: Schott-Tuer (soleil0815s Blatt) - 5 Stufen zu je 12 Bildern bis ganz offen
RB_OFS		equ	8192		; 0.103: Sperren-Grafik in musbufB (davor die Karte)
MEMBT		equ	72		; 0.103: Membran-Durchbruch: 5 Bilder Riss + Fetzen
DASHV		equ	88		; 1/16 Pixel je Bild (MAXV 38)
DASHCD		equ	34
SHIELDAB	equ	150		; Schutz 3 s
SHIELDCD	equ	650		; 0.115: Ladestand nach dem Einsatz (drei Energiezellen fuellen ihn wieder)
HOOKR		equ	208		; Reichweite in Pixeln (0.100: 208 statt 176 - Nischen liegen hoeher)
HOOKHANG	equ	64*16		; 0.101 (soleil0815: "soll richtig am Haken haengen und schwingen"): von selbst nur
HOOKMAX		equ	136*16		; bis 64 Pixel einziehen; runter gedrueckt: Seil nachlassen bis 136 Pixel
HGX		equ	24		; Griff (Hand) im Heldenbild
HGY		equ	6
MSG_AB0		equ	48		; "SUPER JUMP!" ... "CHAIN BOLT!"
MSG_SEAL	equ	54		; 0.95: "SEALED!", "SHORTCUT!"
NLEVOFF		equ	8		; 0.101: Hebel je Level
MSG_FIRE	equ	69		; 0.101: "FIRE OFF!"
MSG_CARD	equ	66		; 0.99: "NEED CARD!", "KEY CARD!", "POWER OFF!"

;-----------------------------------------------------------------------------
; Levelstart: Zustand der Sperren und Bewegungen
mv_level:
	bsr	map_clear		; 0.95: Minikarte - noch nichts gesehen
	ifd	STARTLEVEL		; 0.104: nur Testfassungen bekommen die Faehigkeiten der Abschnitte davor geschenkt -
	move.w	level,d0		; im Spiel liegt fuer Verpasstes eine Ersatz-Kapsel im naechsten Abschnitt
	lea	prevabil,a0
	move.b	(a0,d0.w),d0
	or.b	d0,abil+1
	endif
	ifd	NOARC			; 0.149 Test: ohne Kettenblitz (Ersatz-Kapsel in 2-1)
	bclr	#5,abil+1
	endif
	ifd	NOHOOK			; 0.164n Test: ohne Haken (Kapsel am Schacht in 2-2)
	bclr	#3,abil+1
	endif
	ifd	TESTAEGIS		; 0.115 Test: Aegis da, aber leer - Energiezellen muessen ihn fuellen
	bset	#4,abil+1
	move.w	#SHIELDCD,shcd
	endif
	clr.w	tearcol			; 0.98
	bsr	cab_init		; 0.112: Stromkaesten wieder an
	lea	levoff,a0		; 0.101: alle Hebel wieder oben
	moveq	#NLEVOFF-1,d0
.clv:	clr.l	(a0)+
	dbf	d0,.clv
	clr.w	havecard		; 0.99: Schluesselkarte
	clr.w	batx			; 0.94: Deko-Fledermaus
	clr.w	batt
	lea	gdone,a0
	moveq	#15,d0			; 0.149: 64 Eintraege (7-1/7-2 groesser - viele broeckelnde Platten)
.c:	clr.l	(a0)+
	dbf	d0,.c
mv_reset:				; auch nach einem Leben verloren
	lea	mstate,a0		; 0.131: Mechaniken (broeckelnde Plattformen heil - die Karte ist frisch)
	moveq	#31,d0
.cm:	clr.l	(a0)+
	dbf	d0,.cm
	clr.w	updr
	clr.w	dasht
	clr.w	ball
	clr.w	balltr
	clr.w	hookst
	clr.w	taptim
	move.w	#$ffff,mvmask
	move.w	#$ffff,mvprev
	rts

; nach reset_tiles: schon geoeffnete Membranen bleiben offen
mv_reopen:
	move.l	lv_gate,d0
	beq.s	.x
	move.l	d0,a3
	lea	gdone,a2
.l:	move.w	(a3),d0
	beq.s	.x
	cmp.w	#5,d0			; 0.95: Tuer, die schon aufging, bleibt offen
	bne.s	.nd
	tst.b	(a2)
	beq.s	.n
	st	(a2)
	movem.l	a2-a3,-(sp)
	bsr	door_clear
	movem.l	(sp)+,a2-a3
	bra.s	.n
.nd:	cmp.w	#6,d0			; 0.99: Labortuer, die schon aufging, bleibt offen
	bne.s	.nm
	tst.b	(a2)
	beq.s	.n
	st	(a2)
	bra.s	.nr
.nm:	cmp.w	#2,d0
	bne.s	.n
	tst.b	(a2)
	beq.s	.n
.nr:	move.w	4(a3),d1		; Zeile
	move.w	6(a3),d4
	subq.w	#1,d4
.r:	move.w	d1,d2
	mulu.w	v_tw,d2
	add.w	2(a3),d2
	lea	fgmap,a0
	clr.b	(a0,d2.w)
	addq.w	#1,d1
	dbf	d4,.r
.n:	addq.l	#8,a3
	addq.l	#1,a2
	bra.s	.l
.x:	bsr	mv_reset
	rts

;-----------------------------------------------------------------------------
; vor der Heldenbewegung: Ausloeser und Sonderbewegungen. d0 != 0: Bewegung erledigt
mv_pre:
	tst.w	gstate
	beq.s	.go
	moveq	#0,d0
	rts
.go:	movem.l	d1-d7/a0-a3,-(sp)
	tst.w	dashcd
	beq.s	.t1
	subq.w	#1,dashcd
.t1:	tst.w	shcd			; 0.140: im Tal (ohne Waffen) laedt sich der Notschild mit der Zeit wieder auf
	beq.s	.t1b			; (13 s) - es gibt dort keine Gegner, die Energiezellen fallen lassen
	bsr	tal_noweap
	beq.s	.t1b
	subq.w	#1,shcd
	move.w	shcd,d0
	and.w	#63,d0
	bne.s	.t1b
	move.w	#1,huddirty		; Anzeige fuellt sich sichtbar
.t1b:					; 0.115 (soleil0815: "da kann man durchcheaten"): Aegis laedt sich nicht mehr von selbst -
.t2:					; nur Energiezellen fuellen sie (game.s pick_effect, Typ 13)
.t3:	tst.w	taptim
	beq.s	.t4
	subq.w	#1,taptim
.t4:	tst.w	balltr
	beq.s	.t5
	subq.w	#1,balltr
.t5:	move.w	inp,d7
	move.w	mvprev,d6
	not.w	d6
	and.w	d7,d6			; d6 = neu gedrueckt
	move.w	d7,mvprev
	tst.w	onground
	beq.s	.air
	move.w	#1,airdash
.air:
	; ---- Schutz: Z oder runter + Kettenblitz-Taste ----
	btst	#4,abil+1
	beq.s	.nsh
	btst	#10,d6
	bne.s	.sh
	btst	#7,d6
	beq.s	.nsh
	btst	#3,d7
	beq.s	.nsh
	move.w	#1,arclatch		; kein Kettenblitz dazu
.sh:	tst.w	shcd
	bne.s	.nsh
	move.w	#SHIELDAB,shieldt
	move.w	#SHIELDAB,aegist
	move.w	#SHIELDCD,shcd
	move.w	#1,sndaegis		; 0.106: eigener Schild-Klang (vorher Aufladeton)
	move.w	#1,huddirty
.nsh:
	tst.w	hookst
	bne	mv_hook
	tst.w	dasht
	bne	mv_dash
	; ---- Kugel ----
	tst.w	ball
	beq.s	.nb
	move.w	d7,d0			; aufrollen: hoch oder Springen
	and.w	#%100100,d0
	beq	.free
	bsr	headroom
	bne	.free
	clr.w	ball
	move.w	#4,balltr
	move.w	#$ffff,mvmask
	move.w	#1,jumplatch		; nicht gleich springen
	bra	.free
.nb:	btst	#2,abil+1
	beq.s	.nball
	btst	#3,d6			; Doppeltipp runter am Boden
	beq.s	.nball
	tst.w	onground
	beq.s	.nball
	cmp.w	#3,tapdir
	bne.s	.tapd
	tst.w	taptim
	beq.s	.tapd
	move.w	#1,ball
	move.w	#6,balltr
	move.w	#~%101100,mvmask	; kein Springen, kein Ducken
	clr.w	taptim
	move.w	#1,sndball		; 0.106: eigener Klang beim Einrollen
	bra	.free
.tapd:	move.w	#3,tapdir
	move.w	#12,taptim
.nball:
	tst.w	ball
	bne	.free
	; ---- Dash: Taste oder Doppeltipp links/rechts ----
	move.w	d7,d0			; 0.97: wie lange links/rechts losgelassen (Doppeltipp nur mit echter Pause)
	and.w	#3,d0
	bne.s	.rl1
	cmp.w	#50,tprel
	bge.s	.rl1
	addq.w	#1,tprel
.rl1:	btst	#1,abil+1
	beq	.ndash
	btst	#8,d6
	bne	.dgo
	tst.w	padseen			; 0.97 (soleil0815: "Dash von allein"): mit Pad nur per Knopf (R / RB) -
	bne	.ndash			; das Steuerkreuz zuckt beim Laufen und galt sonst als Doppeltipp
	moveq	#0,d1			; Doppeltipp
	btst	#0,d6
	bne.s	.tp
	moveq	#1,d1
	btst	#1,d6
	beq	.ndash
.tp:	move.w	tprel,d0
	clr.w	tprel
	cmp.w	tapdir,d1
	bne.s	.tps
	tst.w	taptim
	beq.s	.tps
	cmp.w	#3,d0			; Pause zwischen den Tipps mindestens 3 Bilder
	blt.s	.tps
	clr.w	taptim
	bra.s	.dgo
.tps:	move.w	d1,tapdir
	move.w	#12,taptim
	bra.s	.ndash
.dgo:	tst.w	dashcd
	bne.s	.ndash
	tst.w	onground
	bne.s	.dok
	tst.w	airdash			; in der Luft nur einmal
	beq.s	.ndash
	clr.w	airdash
.dok:	move.w	#DASHT,dasht
	move.w	#DASHCD,dashcd
	move.w	#1,snddash		; 0.96: soleil0815s Duesenschub
	clr.w	vy
	bra	mv_dash
.ndash:
	; ---- Greifhaken ----
	btst	#3,abil+1
	beq.s	.free
	btst	#9,d6
	beq.s	.free
	bsr	hook_start
.free:	moveq	#0,d0
	movem.l	(sp)+,d1-d7/a0-a3
	rts

; Platz zum Aufrollen? -> Z=1 frei
headroom:
	move.l	hx,d5
	asr.l	#4,d5
	move.l	hy,d6
	asr.l	#4,d6
	moveq	#3,d4
.h:	move.w	d5,d0
	add.w	#HB_L+1,d0
	btst	#0,d4
	beq.s	.h1
	move.w	d5,d0
	add.w	#HB_R-1,d0
.h1:	move.w	d6,d1
	add.w	#FEET-40,d1
	btst	#1,d4
	beq.s	.h2
	add.w	#14,d1
.h2:	bsr	solid
	bne.s	.no
	dbf	d4,.h
	moveq	#0,d0
	rts
.no:	moveq	#1,d0
	rts

;-----------------------------------------------------------------------------
; Dash: waagrecht, ohne Schwerkraft. Membranen brechen auf.
mv_dash:
	subq.w	#1,dasht
	move.w	#DASHV,d0
	tst.w	facing
	beq.s	.r
	neg.w	d0
.r:	move.l	hx,d4
	ext.l	d0
	add.l	d0,d4
	move.l	d4,d5
	asr.l	#4,d5
	add.w	#HB_R,d5
	tst.w	facing
	beq.s	.r2
	sub.w	#HB_R-HB_L,d5
.r2:	move.l	hy,d6
	asr.l	#4,d6
	add.w	#FEET-2,d6
	moveq	#3,d3
.p:	move.w	d5,d0
	move.w	d6,d1
	move.w	d3,d2
	mulu.w	#12,d2
	sub.w	d2,d1
	movem.l	d3-d6,-(sp)
	bsr	solid
	movem.l	(sp)+,d3-d6
	bne.s	.hit
	dbf	d3,.p
	tst.w	camlock
	beq.s	.ok
	move.l	d4,d0
	asr.l	#4,d0
	sub.w	v_ax,d0
	cmp.w	#-10,d0
	blt.s	.stop
.ok:	move.l	d4,hx
	bra.s	.on
.hit:	move.w	d5,d0
	move.w	d6,d1
	bsr	memb_hit
.stop:	clr.w	dasht
.on:	clr.w	vy
	move.w	#MAXV,d0		; nach dem Dash mit vollem Lauftempo weiter
	tst.w	facing
	beq.s	.v
	neg.w	d0
.v:	tst.w	dasht
	bne.s	.v2
	move.w	d0,vx
.v2:	moveq	#1,d0
	movem.l	(sp)+,d1-d7/a0-a3
	rts

; 0.97: Held als Roentgenbild (Sprite-Farben 33-47, Bank 1) bzw. zurueck aus lv_pal.
; Nur direkt nach waitvbl aufrufen (wie flash_vbl) - mitten im Bild kollidiert die Farbbank mit der Copperliste.
xray_vbl:
	cmp.w	#33,lvfadein		; waehrend des Einblendens schreibt fade_write alle Farben
	blo.s	.f
	moveq	#0,d1
	tst.w	xrayt
	beq.s	.o
	moveq	#1,d1
.o:	cmp.w	xraycur,d1
	beq.s	.x
	move.w	d1,xraycur
	lea	xraypal,a0
	tst.w	d1
	bne.s	.s
	move.l	lv_pal,a0
	lea	33*4(a0),a0
.s:	lea	CUSTOM+COLOR00+2,a1
	moveq	#14,d0
.c:	move.w	#$3020,CUSTOM+BPLCON3
	move.w	(a0),(a1)
	move.w	#$3220,CUSTOM+BPLCON3
	move.w	2(a0),(a1)+
	addq.l	#4,a0
	dbf	d0,.c
	move.w	#$1020,CUSTOM+BPLCON3
.x:	rts
.f:	clr.w	xraycur
	rts

; 0.95: Tuer a3 oeffnen - 2 x 3 Kacheln entfernen (mit Bildschirm) bzw. nur in der Karte (nach Neustart)
door_open:
	moveq	#2,d5
	move.w	4(a3),d4
.r:	moveq	#1,d6
.c:	move.w	2(a3),d0
	add.w	d6,d0
	move.w	d4,d1
	movem.l	d4-d6/a3,-(sp)
	bsr	remove_tile
	movem.l	(sp)+,d4-d6/a3
	dbf	d6,.c
	addq.w	#1,d4
	dbf	d5,.r
	rts
door_clear:
	moveq	#2,d5
	move.w	4(a3),d1
	lea	fgmap,a0
.r:	move.w	d1,d2
	mulu.w	v_tw,d2
	add.w	2(a3),d2
	clr.b	(a0,d2.w)
	clr.b	1(a0,d2.w)
	addq.w	#1,d1
	dbf	d5,.r
	rts

; d0 = x, d1 = y (Fusszeile) am Dash-Rand: Membran dort? -> aufbrechen
memb_hit:
	move.l	lv_gate,d2
	beq	.x
	move.l	d2,a3
	lea	gdone,a2
.l:	tst.w	(a3)
	beq	.x
	cmp.w	#2,(a3)
	bne.s	.n
	tst.b	(a2)
	bne.s	.n
	move.w	2(a3),d2		; Spalte -> Pixel
	lsl.w	#4,d2
	subq.w	#4,d2
	cmp.w	d2,d0
	blt.s	.n
	add.w	#24,d2
	cmp.w	d2,d0
	bgt.s	.n
	move.w	4(a3),d2		; Zeilen
	lsl.w	#4,d2
	cmp.w	d2,d1
	blt.s	.n
	move.w	6(a3),d3
	lsl.w	#4,d3
	add.w	d3,d2
	add.w	#40,d2
	cmp.w	d2,d1
	bgt.s	.n
	st	(a2)			; auf!
	; 0.103 (soleil0815: "die Quadrate sind ein Fail"): soleil0815s Blatt - alle Kacheln sofort weg, dann spielt die
	; Membran ihren Riss (Blatt-Bilder 2-6) mit Blitz und Beben ab, vier Fetzen fliegen davon (tear_tick)
	move.w	2(a3),tearcol
	move.w	4(a3),d4
	move.w	d4,tearmin
	add.w	6(a3),d4
	subq.w	#1,d4
	move.w	d4,tearmax
	clr.w	teart
	move.w	tearmin,d4
.rm:	move.w	tearcol,d0
	move.w	d4,d1
	movem.l	d4/a2-a3,-(sp)
	bsr	remove_tile
	movem.l	(sp)+,d4/a2-a3
	addq.w	#1,d4
	cmp.w	tearmax,d4
	ble.s	.rm
	move.w	#1,sndrip
	move.w	#1,sndclaw
	move.w	#16,shake
	move.w	#6,flashcnt
	cmp.w	#9,level		; 0.132: die Energiebarriere zerplatzt hoerbar (Knall dazu)
	ble.s	.nbm
	move.w	#2,boomstate
.nbm:	rts
.n:	addq.l	#8,a3
	addq.l	#1,a2
	bra	.l
.x:	rts

; 0.103: Durchbruch-Animation der Membran (tearcol = Spalte, teart = Zeit 0..MEMBT)
tear_tick:
	tst.w	tearcol
	beq.s	.x
	cmp.w	#9,level		; 0.132 (soleil0815: "Barrieren zerplatzen wie die Membranen - Fetzen, Funken"): in den
	ble.s	.nsp			; letzten Abschnitten spruehen 0,5 s lang Funken aus der aufgerissenen Barriere
	cmp.w	#26,teart
	bhs.s	.nsp
	move.w	teart,d0
	and.w	#1,d0
	bne.s	.nsp
	movem.l	d0-d3/a0-a1,-(sp)
	move.w	tearmax,d1
	sub.w	tearmin,d1
	addq.w	#1,d1
	lsl.w	#4,d1
	move.w	rnd,d2
	mulu.w	d2,d1
	swap	d1
	move.w	tearmin,d2
	lsl.w	#4,d2
	add.w	d2,d1
	move.w	tearcol,d0
	lsl.w	#4,d0
	move.w	rnd,d2
	and.w	#15,d2
	add.w	d2,d0
	subq.w	#8,d0
	bsr	spawn_spark
	movem.l	(sp)+,d0-d3/a0-a1
.nsp:	addq.w	#1,teart
	cmp.w	#MEMBT,teart
	blo.s	.x
	clr.w	tearcol
.x:	rts

;-----------------------------------------------------------------------------
; Greifhaken: naechsten Ankerring ueber dem Helden suchen
hook_start:
	move.l	hx,d5
	asr.l	#4,d5
	add.w	#HGX,d5
	move.l	hy,d6
	asr.l	#4,d6
	add.w	#HGY,d6
	move.l	#$7fffffff,d7		; bester Abstand
	sub.l	a1,a1
	move.l	lv_gate,d0
	beq	.miss
	move.l	d0,a3
.l:	tst.w	(a3)
	beq.s	.e
	cmp.w	#3,(a3)
	bne.s	.n
	move.w	2(a3),d0
	lsl.w	#4,d0
	addq.w	#8,d0			; Ring-Mitte
	move.w	4(a3),d1
	lsl.w	#4,d1
	add.w	#11,d1
	cmp.w	d6,d1			; muss ueber der Hand liegen
	bge.s	.n
	move.w	d0,d2
	sub.w	d5,d2
	bpl.s	.a1
	neg.w	d2
.a1:	cmp.w	#HOOKR,d2
	bgt.s	.n
	move.w	d6,d3
	sub.w	d1,d3
	cmp.w	#HOOKR,d3
	bgt.s	.n
	ifnd	NOLOS
	bsr	hook_los		; 1.0 (soleil0815, Reaktor: "mit dem Haken direkt durch die Decke"): freie Sicht
	bne.s	.n			; zum Ring - feste Kacheln dazwischen sperren ihn
	endif
	muls.w	d2,d2
	muls.w	d3,d3
	add.l	d3,d2
	cmp.l	d7,d2
	bge.s	.n
	move.l	d2,d7
	move.l	a3,a1
.n:	addq.l	#8,a3
	bra.s	.l
.e:	cmp.w	#0,a1
	beq.s	.miss
	move.w	2(a1),d0
	lsl.w	#4,d0
	addq.w	#8,d0
	move.w	d0,hookax
	move.w	4(a1),d1
	lsl.w	#4,d1
	add.w	#11,d1
	move.w	d1,hookay
	move.w	#1,hookst		; Haken fliegt
	clr.w	hookt
	move.w	#1,sndhook		; 0.96: Abschuss + Seil
	rts
.miss:	move.w	#3,hookst		; ins Leere: kurz schraeg nach oben und zurueck
	clr.w	hookt
	move.w	d5,d0
	add.w	#72,d0
	tst.w	facing
	beq.s	.m1
	sub.w	#144,d0
.m1:	move.w	d0,hookax
	move.w	d6,d1
	sub.w	#72,d1
	move.w	d1,hookay
	move.w	#1,sndhook
	rts

; 1.0: Sichtlinie Hand (d5,d6) -> Ring (d0,d1) frei? 15 Proben auf der Strecke. Z=1 frei, Z=0 Wand dazwischen.
hook_los:
	movem.l	d0-d7/a0,-(sp)
	move.w	d0,d2
	sub.w	d5,d2			; dx
	move.w	d1,d4
	sub.w	d6,d4			; dy
	moveq	#1,d7
.l:	move.w	d2,d0
	muls.w	d7,d0
	asr.l	#4,d0
	add.w	d5,d0
	move.w	d4,d1
	muls.w	d7,d1
	asr.l	#4,d1
	add.w	d6,d1
	movem.l	d2/d4,-(sp)
	bsr	solid
	movem.l	(sp)+,d2/d4
	bne.s	.x			; Z=0: fest
	addq.w	#1,d7
	cmp.w	#16,d7
	blt.s	.l
	moveq	#0,d0			; Z=1: frei
.x:	movem.l	(sp)+,d0-d7/a0
	rts

; Haken aktiv (aus mv_pre, Register dort gesichert; d6 = neu gedrueckt, d7 = inp)
mv_hook:
	addq.w	#1,hookt
	cmp.w	#2,hookst
	beq	.att
	; fliegt (1) oder ins Leere (3): normale Bewegung weiter
	cmp.w	#8,hookt
	blt.s	.fly
	cmp.w	#3,hookst
	beq.s	.end
	; angekommen: einhaengen. Griff und Seil aus der aktuellen Lage
	move.w	#2,hookst
	move.w	#1,sndclaw		; 0.96: Kralle rastet ein
	move.l	hx,d0
	add.l	#HGX<<4,d0
	move.l	d0,hgx
	move.l	hy,d0
	add.l	#HGY<<4,d0
	move.l	d0,hgy
	move.w	vx,hpvx
	move.w	vy,hpvy
	bsr	rope_len
	move.w	d0,hlen
	bra	.pos
.end:	clr.w	hookst
.fly:	moveq	#0,d0
	movem.l	(sp)+,d1-d7/a0-a3
	rts
	; ---- eingehaengt: Pendel ----
.att:	move.w	d6,d0			; loslassen: Springen (mit Schwung) oder Haken-Taste
	and.w	#%100100,d0
	bne.s	.jmp
	btst	#9,d6
	bne.s	.drop
	tst.w	invuln			; getroffen: abfallen
	beq.s	.sw
	cmp.w	#88,invuln
	blt.s	.sw
.drop:	clr.w	hookst
	move.w	hpvx,vx
	move.w	hpvy,vy
	bra	.done
.jmp:	clr.w	hookst
	move.w	hpvx,d0
	cmp.w	#60,d0
	ble.s	.j1
	moveq	#60,d0
.j1:	cmp.w	#-60,d0
	bge.s	.j2
	moveq	#-60,d0
.j2:	move.w	d0,vx
	move.w	hpvy,d0			; Schwung nach oben hilft mit
	bpl.s	.j3
	asr.w	#1,d0
	add.w	#JUMPV,d0
	bra.s	.j4
.j3:	move.w	#JUMPV,d0
.j4:	cmp.w	#-120,d0
	bge.s	.j5
	move.w	#-120,d0
.j5:	move.w	d0,vy
	move.w	#1,jumplatch
	move.w	#1,dbljump		; danach noch ein Doppelsprung
	move.w	#1,sndjump
	clr.w	onground
	bra	.done
.sw:	move.w	hpvy,d0			; Schwerkraft und Lenken
	add.w	#GRAV,d0
	move.w	d0,hpvy
	btst	#0,d7
	beq.s	.s1
	subq.w	#2,hpvx
	move.w	#1,facing
.s1:	btst	#1,d7
	beq.s	.s2
	addq.w	#2,hpvx
	clr.w	facing
.s2:	move.w	#HOOKHANG,d0		; Seil einziehen bis zur Haengelaenge (hoch/Springen = abspringen)
	btst	#3,d7			; runter: nachlassen (tiefer schwingen)
	beq.s	.s2b
	cmp.w	#HOOKMAX,hlen
	bge.s	.s3
	move.w	hookax,d0		; 0.129 (soleil0815: "sobald du lockerer lassen willst, kommst du zu weit runter und
	sub.w	#HGX-22,d0		; bleibst in den Stacheln haengen"): nur nachlassen, solange unter dem tiefsten
	move.w	hlen,d1			; Punkt des Pendels (senkrecht unter dem Ring) noch eine Kachel Luft ueber Stacheln
	lsr.w	#4,d1			; oder Boden ist
	add.w	hookay,d1
	add.w	#FEET-HGY+20,d1
	bsr	tileflags
	and.w	#F_SOLID|8,d3
	bne.s	.s3
	add.w	#24,hlen
	bra.s	.s3
.s2b:	cmp.w	hlen,d0
	bge.s	.s3
	sub.w	#40,hlen
	cmp.w	hlen,d0
	ble.s	.s3
	move.w	d0,hlen
.s3:	move.w	hookax,d0		; 0.151 (soleil0815: "am Haken schwinge ich jedes Mal so tief aus, dass ich in die
	sub.w	#HGX-22,d0		; Stacheln komme - ueberall"): das Seil ist nie so lang, dass die Fuesse am tiefsten
	move.w	hlen,d1			; Punkt des Pendels (senkrecht unter dem Ring) Stacheln oder Boden beruehren - es
	lsr.w	#4,d1			; wird sofort eingezogen (auch gleich nach dem Greifen, wenn das Seil noch lang ist)
	add.w	hookay,d1
	add.w	#FEET-HGY+6,d1
	bsr	tileflags
	and.w	#F_SOLID|8,d3
	beq.s	.s3x
	cmp.w	#40*16,hlen
	ble.s	.s3x
	sub.w	#48,hlen
.s3x:	move.l	hgx,d4			; neue Lage, dann auf den Kreis um den Ring ziehen
	move.w	hpvx,d0
	ext.l	d0
	add.l	d0,d4
	move.l	hgy,d5
	move.w	hpvy,d0
	ext.l	d0
	add.l	d0,d5
	move.w	hookax,d0
	ext.l	d0
	lsl.l	#4,d0
	sub.l	d0,d4			; d4/d5: Abstand zum Ring (1/16 Pixel)
	move.w	hookay,d0
	ext.l	d0
	lsl.l	#4,d0
	sub.l	d0,d5
	move.l	d4,d0
	muls.w	d0,d0
	move.l	d5,d1
	muls.w	d1,d1
	add.l	d1,d0
	bsr	isqrt			; d0 = Laenge
	tst.w	d0
	beq	.coll
	move.w	hlen,d1
	muls.w	d1,d4
	divs.w	d0,d4
	muls.w	d1,d5
	divs.w	d0,d5
	ext.l	d4
	ext.l	d5
	move.w	hookax,d0
	ext.l	d0
	lsl.l	#4,d0
	add.l	d0,d4
	move.w	hookay,d0
	ext.l	d0
	lsl.l	#4,d0
	add.l	d0,d5
	; Kollision an der neuen Stelle (Kopf, Mitte, Fuesse)
	move.l	d4,d2
	asr.l	#4,d2
	sub.w	#HGX-22,d2		; Koerpermitte
	move.l	d5,d3
	asr.l	#4,d3
	sub.w	#HGY,d3
	movem.l	d2-d5,-(sp)
	move.w	d2,d0
	move.w	d3,d1
	add.w	#14,d1
	bsr	solid
	bne.s	.cp
	movem.l	(sp),d2-d5
	move.w	d2,d0
	move.w	d3,d1
	add.w	#30,d1
	bsr	solid
	bne.s	.cp
	movem.l	(sp),d2-d5
	move.w	d2,d0
	move.w	d3,d1
	add.w	#FEET-2,d1
	bsr	solid
.cp:	movem.l	(sp)+,d2-d5
	bne.s	.coll
	move.l	d4,d0			; Geschwindigkeit = tatsaechliche Bewegung (leicht gedaempft)
	sub.l	hgx,d0
	move.w	d0,d1
	asr.w	#7,d1			; 0.101: kaum gedaempft - der Held pendelt lange aus
	sub.w	d1,d0
	move.w	d0,hpvx
	move.l	d5,d0
	sub.l	hgy,d0
	move.w	d0,hpvy
	move.l	d4,hgx
	move.l	d5,hgy
	bra.s	.pos
.coll:	clr.w	hpvx			; an der Wand: stehen bleiben
	clr.w	hpvy
.pos:	move.l	hgx,d0
	sub.l	#HGX<<4,d0
	move.l	d0,hx
	move.l	hgy,d0
	sub.l	#HGY<<4,d0
	move.l	d0,hy
	clr.w	vx
	clr.w	vy
	clr.w	onground
	move.w	#1,dbljump
	moveq	#1,d0
	movem.l	(sp)+,d1-d7/a0-a3
	rts
.done:	moveq	#1,d0
	movem.l	(sp)+,d1-d7/a0-a3
	rts

; Seillaenge (1/16 Pixel) vom Ring zum Griff -> d0.w
rope_len:
	move.w	hookax,d0
	ext.l	d0
	lsl.l	#4,d0
	move.l	hgx,d4
	sub.l	d0,d4
	move.w	hookay,d0
	ext.l	d0
	lsl.l	#4,d0
	move.l	hgy,d5
	sub.l	d0,d5
	move.l	d4,d0
	muls.w	d0,d0
	move.l	d5,d1
	muls.w	d1,d1
	add.l	d1,d0
	bra	isqrt

; d0.l -> d0.w = ganzzahlige Wurzel (bis 2^30)
isqrt:
	movem.l	d1-d3,-(sp)
	moveq	#0,d1			; Ergebnis
	move.l	#$40000000,d2		; Bit
.b:	cmp.l	d0,d2
	bls.s	.l
	lsr.l	#2,d2
	bne.s	.b
	bra.s	.x
.l:	move.l	d1,d3
	add.l	d2,d3
	cmp.l	d3,d0
	blo.s	.s
	sub.l	d3,d0
	lsr.l	#1,d1
	add.l	d2,d1
	bra.s	.nx
.s:	lsr.l	#1,d1
.nx:	lsr.l	#2,d2
	bne.s	.l
.x:	move.l	d1,d0
	movem.l	(sp)+,d1-d3
	rts

;-----------------------------------------------------------------------------
; Heldenbild ueberschreiben (nach der normalen Animation). Bilder 30.. siehe gen.py
mv_anim:
	move.w	facing,d1
	tst.w	ball
	bne.s	.ball
	tst.w	balltr
	bne.s	.curl
	tst.w	hookst
	bne.s	.hook
	tst.w	dasht
	bne.s	.dash
	bra.s	.x			; 0.125 (soleil0815): kein Salto mehr beim Doppelsprung - Bild und Code entfernt
.dash:	moveq	#30,d0
	tst.w	d1
	beq.s	.set
	moveq	#39,d0
	bra.s	.set
.curl:	moveq	#31,d0
	tst.w	d1
	beq.s	.set
	moveq	#40,d0
	bra.s	.set
.ball:	tst.w	balltr
	bne.s	.curl
	move.w	vx,d0			; Rollen nach Weg
	bpl.s	.b1
	neg.w	d0
.b1:	add.w	d0,rollacc
	move.w	rollacc,d0
	lsr.w	#6,d0
	and.w	#3,d0
	tst.w	d1
	beq.s	.b2
	neg.w	d0			; links rueckwaerts
	addq.w	#3,d0
.b2:	add.w	#32,d0
	bra.s	.set
.hook:	cmp.w	#2,hookst
	beq.s	.hang
	moveq	#36,d0			; werfen
	tst.w	d1
	beq.s	.set
	moveq	#41,d0
	bra.s	.set
.hang:	moveq	#37,d0
	move.w	hpvx,d2
	bpl.s	.h1
	neg.w	d2
.h1:	cmp.w	#14,d2
	blt.s	.h2
	moveq	#38,d0			; schwingt
.h2:	tst.w	d1
	beq.s	.set
	add.w	#42-37,d0
.set:	move.w	d0,heroframe
.x:	rts

;-----------------------------------------------------------------------------
; Welt (zweimal je Doppelbild): Kapseln, Sperren, Laser; Bobs fuer Haken, Spur, Aura
mv_world:
	tst.w	lmode
	bne	.x0
	movem.l	d0-d7/a0-a4,-(sp)
	ifd	XRAYTEST
	move.w	#4,xrayt
	endif
	bsr	tear_tick		; 0.98: Membran reisst weiter
	tst.w	xrayt			; 0.97: Roentgenbild endet kurz nach dem Laser
	beq.s	.nxr
	subq.w	#1,xrayt
.nxr:
	bsr	herobox			; d4-d7
	movem.w	d4-d7,mvbox
	move.l	lv_gate,d0
	beq	.end
	move.l	d0,a3
	lea	gdone,a2
	clr.w	updr			; 0.131: Aufwind gilt nur fuer dieses Bild
	clr.w	nsolid			; 0.141: feste Kaesten (Stampfer) werden in diesem Durchgang neu eingetragen
	move.w	#$7fff,sbxmin		; 0.164v: waagerechte Ausdehnung aller festen Kaesten (Schuesse pruefen erst diese)
	move.w	#-$8000,sbxmax
.l:	move.w	(a3),d0
	beq	.end
	cmp.w	#8,d0			; 0.131: Mechaniken der letzten Abschnitte (eigene Sichtpruefung)
	blo.s	.l8
	bsr	mech_gate
	bra	.nx
.l8:	move.w	2(a3),d1		; 0.103 (soleil0815: Einbrueche): Sperren ausserhalb des Bildes gar nicht erst
	lsl.w	#4,d1			; anfassen (die Membran besteht aus bis zu 18 Bobs)
	sub.w	camx,d1
	cmp.w	#-64,d1
	blt	.nx
	cmp.w	#320+32,d1
	bgt	.nx
	move.w	4(a3),d1
	lsl.w	#4,d1
	sub.w	camy,d1
	cmp.w	#GH+16,d1
	bgt	.nx
	move.w	6(a3),d2
	bne.s	.cy0
	moveq	#3,d2			; Tuer, Ring, Karte: ohne Hoehe - 3 Kacheln
.cy0:	cmp.w	#1,d0			; Kapsel: Zeile = Boden, Hoehe zaehlt nicht
	bne.s	.cy
	moveq	#2,d2
.cy:	lsl.w	#4,d2
	add.w	d2,d1
	cmp.w	#-16,d1
	blt	.nx
	cmp.w	#5,d0			; 0.95: Schott-Tuer (Abkuerzung) - auch offen noch zu sehen
	beq	.door
	cmp.w	#6,d0			; 0.99: Labortuer mit Kartenleser
	beq	.kdoor
	tst.b	(a2)
	beq.s	.nd0
	cmp.w	#2,d0			; 0.99: reissende Membran - die Reste bleiben sichtbar, bis der Riss durch ist
	bne	.nx
	move.w	2(a3),d1
	cmp.w	tearcol,d1
	beq	.mtear
	cmp.w	#10,level		; 0.139 (soleil0815: "welche Barrieren sind entleert?"): in 7-x bleiben die leeren
	blt	.nx			; Sender oben und unten sichtbar (Bild 6 = AUS)
	moveq	#6,d5
	bsr	.msl
	bra	.nx
.nd0:
	cmp.w	#1,d0
	beq	.caps
	cmp.w	#2,d0
	beq	.memb
	cmp.w	#3,d0
	beq	.anc
	cmp.w	#7,d0
	beq	.card
	; ---- Laserzaun (0.103: soleil0815s Blatt - 4 flackernde Bilder, Sender oben/unten, 6 Scheiben) ----
	move.w	frame,d5
	lsr.w	#3,d5			; 0.164u (soleil0815: "1 machen"): halb so schnell flackern - jeder Puffer behaelt sein Bild
	and.w	#3,d5			; zwei Durchgaenge lang, gezeichnet wird nur noch beim Wechsel (lz_stamp)
	bsr	lz_want			; ganz im Bild, ueber leerer Luft? -> als Hintergrund stempeln statt als BOBs
	beq	.lz9
	moveq	#0,d7
.lz:	cmp.w	6(a3),d7
	bge.s	.lz9
	moveq	#0,d4
	tst.w	d7
	beq.s	.lz2
	moveq	#5,d4
	move.w	6(a3),d0
	subq.w	#1,d0
	cmp.w	d0,d7
	beq.s	.lz2
	move.w	d7,d4
	subq.w	#1,d4
	and.w	#3,d4
	addq.w	#1,d4
.lz2:	move.w	d5,d0
	mulu.w	#6,d0
	add.w	d0,d4
	mulu.w	#RB_LASZ_STEP,d4
	lea	musbufB+RB_OFS+RB_LASZ,a0
	add.l	d4,a0
	lea	RB_LASZ_MOFS(a0),a1
	move.w	2(a3),d0
	lsl.w	#4,d0
	subq.w	#8,d0
	move.w	4(a3),d1
	add.w	d7,d1
	lsl.w	#4,d1
	moveq	#RB_LASZ_WW,d2
	moveq	#RB_LASZ_H,d3
	movem.l	d5/d7/a2-a3,-(sp)
	move.w	#1,bobprio		; 0.164k (soleil0815, WinUAE: "Barrieren kaputt"): der Strahl ist eine Gefahr - immer
	move.w	#1,lzpiece		; ganz zeichnen (vorher fielen Teile ueber dem Blitter-Budget weg)
	bsr	mvbob
	clr.w	lzpiece
	clr.w	bobprio
	movem.l	(sp)+,d5/d7/a2-a3
	addq.w	#1,d7
	bra.s	.lz
.lz9:
	; Held im Strahl?
	movem.w	mvbox,d4-d7
	move.w	2(a3),d0
	lsl.w	#4,d0
	addq.w	#4,d0
	move.w	d0,d2
	addq.w	#8,d2
	move.w	4(a3),d1
	lsl.w	#4,d1
	add.w	#16,d1
	move.w	6(a3),d3
	subq.w	#2,d3
	lsl.w	#4,d3
	add.w	d1,d3
	bsr	overlap
	beq	.nx
	tst.w	aegist			; Schutz: einfach hindurch - 0.97 mit Roentgenbild und Funken. 0.164l (soleil0815: "der Schild
					; aus der Kapsel kurz davor darf nicht durch die Barriere lassen"): nur der Aegis-Schutz
	beq.s	.lzh
	tst.w	xrayt
	bne.s	.lzx
	move.w	#1,sndarc		; Knistern (Farben setzt xray_vbl direkt nach dem Bildwechsel)
.lzx:	move.w	#4,xrayt
	move.w	frame,d0
	and.w	#3,d0
	bne	.nx
	move.w	2(a3),d0		; Funken an der Beruehrstelle
	lsl.w	#4,d0
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#16,d1
	move.w	frame,d2
	and.w	#24,d2
	add.w	d2,d1
	movem.l	a2-a3,-(sp)
	bsr	spawn_sexpl
	movem.l	(sp)+,a2-a3
	bra	.nx
.lzh:
	ifd	GOD
	bra.s	.lzp
	endif
	movem.l	a2-a3,-(sp)
	moveq	#3,d0
	bsr	hurt
	movem.l	(sp)+,a2-a3
.lzp:	move.w	2(a3),d0		; zurueckwerfen (zur Seite, von der er kam)
	lsl.w	#4,d0
	addq.w	#8,d0
	move.l	hx,d1
	asr.l	#4,d1
	add.w	#22,d1
	cmp.w	d0,d1
	bge.s	.lzr
	sub.w	#HB_R+6,d0
	move.w	#-48,vx
	bra.s	.lzs
.lzr:	sub.w	#HB_L-6,d0
	move.w	#48,vx
.lzs:	ext.l	d0
	lsl.l	#4,d0
	move.l	d0,hx
	move.w	#-30,vy
	clr.w	dasht
	clr.w	hookst
	move.w	#1,sndhit
	bra	.nx
	; ---- Kapsel ----
.caps:	move.w	6(a3),d0
	btst	d0,abil+1		; schon da (z. B. Neustart)?
	bne	.cdone
	move.w	frame,d1		; schwebt auf und ab
	lsr.w	#3,d1
	and.w	#7,d1
	cmp.w	#4,d1
	blt.s	.c1
	neg.w	d1
	addq.w	#8,d1
.c1:	move.w	4(a3),d3
	lsl.w	#4,d3
	sub.w	#34,d3
	sub.w	d1,d3
	move.w	d3,d1
	move.w	2(a3),d0
	lsl.w	#4,d0
	move.w	6(a3),d2
	mulu.w	#CAPS_1_D-CAPS_0_D,d2
	lea	bobgfx+CAPS_0_D,a0
	lea	bobgfx+CAPS_0_M,a1
	add.l	d2,a0
	add.l	d2,a1
	movem.w	d0-d1,-(sp)
	moveq	#CAPS_WW,d2
	moveq	#CAPS_H,d3
	bsr	mvbob
	movem.w	(sp)+,d0-d1
	move.w	d0,d2
	add.w	#32,d2
	move.w	d1,d3
	add.w	#32,d3
	movem.w	mvbox,d4-d7
	bsr	overlap
	beq	.nx
	move.w	6(a3),d0		; aufgenommen!
	bset	d0,abil+1
	cmp.w	#5,d0			; 0.106: Kettenblitz-Kapsel - sofort voll geladen
	bne.s	.nac
	clr.w	arccool
.nac:	move.w	d0,panelreq		; 0.96: Tafel erklaert die Faehigkeit (Spiel haelt an)
	addq.w	#1,panelreq
	moveq	#MSG_AB0,d1
	add.w	d0,d1
	bsr	flash_msg
	move.w	#1,sndfund		; 0.95: soleil0815s Fundklang
	move.w	#1,huddirty		; 0.96 (soleil0815): keine Explosion mehr beim Aufnehmen
.cdone:	st	(a2)
	bra	.nx
	; ---- Energiemembran (0.103: soleil0815s Blatt, Bild 1 pulsierend; 6 Scheiben je 16 Zeilen) ----
.memb:	move.w	frame,d5
	lsr.w	#3,d5
	and.w	#1,d5			; Bild 0/1: pulsiert
	bsr	.msl
	bra	.nx
	; ---- Durchbruch: Blatt-Bilder 2-6, dann Fetzen ----
.mtear:	move.w	teart,d5
	ext.l	d5
	divu.w	#10,d5
	cmp.w	#4,d5
	bls.s	.mtf
	moveq	#4,d5
.mtf:	addq.w	#2,d5
	bsr	.msl
	; vier Fetzen: fliegen schraeg nach oben/aussen weg und fallen (Bahn aus der Zeit)
	moveq	#3,d6
.sh:	move.w	teart,d4
	move.w	d6,d0
	add.w	d0,d0
	lea	.shv(pc),a0
	move.w	(a0,d0.w),d0		; Geschwindigkeit x (1/4 Pixel je Bild)
	muls.w	d4,d0
	asr.l	#2,d0
	move.w	2(a3),d2
	lsl.w	#4,d2
	add.w	d2,d0
	move.w	4(a3),d1
	add.w	6(a3),d1
	lsl.w	#3,d1			; Mitte der Membran (Hoehe)
	move.w	4(a3),d2
	lsl.w	#3,d2
	add.w	d2,d1
	move.w	d6,d2
	add.w	d2,d2
	lea	.shw(pc),a0
	move.w	(a0,d2.w),d2		; Startgeschwindigkeit y (nach oben)
	muls.w	d4,d2
	asr.l	#2,d2
	sub.w	d2,d1
	mulu.w	d4,d4			; Schwerkraft
	lsr.w	#5,d4
	add.w	d4,d1
	sub.w	#8,d1
	lea	musbufB+RB_OFS+RB_SHRED,a0
	move.w	d6,d2
	mulu.w	#RB_SHRED_STEP,d2
	add.l	d2,a0
	lea	RB_SHRED_MOFS(a0),a1
	moveq	#RB_SHRED_WW,d2
	moveq	#RB_SHRED_H,d3
	movem.l	d6/a2-a3,-(sp)
	move.w	#1,bobprio		; 0.164k: Gefahr - immer ganz zeichnen
	bsr	mvbob
	clr.w	bobprio
	movem.l	(sp)+,d6/a2-a3
	dbf	d6,.sh
	bra	.nx
.shv:	dc.w	-7,-4,4,7
.shw:	dc.w	10,16,15,9
	; Membran als Scheiben zeichnen: d5 = Bild (0..6). Oberste Zeile Scheibe 0, unterste 5, dazwischen 1-4 reihum
.msl:	moveq	#0,d7			; Zeile in der Membran
.ms1:	cmp.w	6(a3),d7
	bge.s	.ms9
	cmp.w	#10,level		; 0.164m (soleil0815: "die Membran aus der Hoehle ist unten farblich abgesetzt"): bis 6-2
	blt.s	.msm			; ist die ganze Membran aus Mittelstuecken - oben und unten kein abgesetztes Stueck
	moveq	#0,d4
	tst.w	d7
	beq.s	.ms2
	moveq	#5,d4
	move.w	6(a3),d0
	subq.w	#1,d0
	cmp.w	d0,d7
	beq.s	.ms2
	cmp.w	#6,d5			; 0.139: AUS - nur die Sender, die leeren Mittelstuecke nicht zeichnen
	beq.s	.ms8
.msm:	move.w	d7,d4
	subq.w	#1,d4
	and.w	#3,d4
	addq.w	#1,d4
.ms2:	move.w	d5,d0
	mulu.w	#6,d0
	add.w	d0,d4
	mulu.w	#RB_MEMB_STEP,d4
	lea	musbufB+RB_OFS+RB_MEMB,a0
	add.l	d4,a0
	lea	RB_MEMB_MOFS(a0),a1
	move.w	2(a3),d0
	lsl.w	#4,d0
	subq.w	#8,d0
	move.w	4(a3),d1
	add.w	d7,d1
	lsl.w	#4,d1
	moveq	#RB_MEMB_WW,d2
	moveq	#RB_MEMB_H,d3
	movem.l	d5/d7/a2-a3,-(sp)
	move.w	#1,bobprio		; 0.164k (soleil0815: "die Barrieren sind kaputt"): 0.164g liess die Mittelstuecke
	bsr	mvbob			; unter Last weg - die Membran sah zerbrochen aus. Eine Sperre muss immer ganz da sein.
	clr.w	bobprio
	movem.l	(sp)+,d5/d7/a2-a3
.ms8:	addq.w	#1,d7
	bra.s	.ms1
.ms9:	rts
	; ---- 0.99 Schluesselkarte (soleil0815s Blatt): schwebt und blinkt, Aufnehmen oeffnet die Labortueren ----
.card:	move.w	frame,d1
	lsr.w	#3,d1
	and.w	#7,d1
	cmp.w	#4,d1
	blt.s	.cr1
	neg.w	d1
	addq.w	#8,d1
.cr1:	move.w	4(a3),d3
	lsl.w	#4,d3
	sub.w	#22,d3
	sub.w	d1,d3
	move.w	d3,d1
	move.w	2(a3),d0
	lsl.w	#4,d0
	move.w	frame,d2
	lsr.w	#3,d2
	and.w	#1,d2
	mulu.w	#DC_CARD_1_D-DC_CARD_0_D,d2
	lea	musbufA+DC_CARD_0_D,a0
	lea	musbufA+DC_CARD_0_M,a1
	add.l	d2,a0
	add.l	d2,a1
	movem.w	d0-d1,-(sp)
	moveq	#DC_CARD_WW,d2
	moveq	#DC_CARD_H,d3
	bsr	mvbob
	movem.w	(sp)+,d0-d1
	move.w	d0,d2
	add.w	#16,d2
	move.w	d1,d3
	add.w	#16,d3
	movem.w	mvbox,d4-d7
	bsr	overlap
	beq	.nx
	move.w	#1,havecard
	st	(a2)
	moveq	#MSG_CARD+1,d1		; "KEY CARD!"
	bsr	flash_msg
	move.w	#1,sndfund
	bra	.nx
	; ---- 0.99 Labortuer: zu (rot), bis man mit der Karte davor steht - dann faehrt sie hoch (gruen) ----
.kdoor:	move.b	(a2),d1
	moveq	#0,d2
	tst.b	d1
	beq.s	.kz
	moveq	#3,d2
	cmp.b	#$ff,d1
	beq	.kd
	addq.b	#1,(a2)
	moveq	#1,d2
	cmp.b	#8,d1
	blt	.kd
	moveq	#2,d2
	cmp.b	#DOORT,d1
	blt	.kd
	st	(a2)			; ganz auf: Kacheln weg
	moveq	#3,d2
	movem.l	d2/a2-a3,-(sp)
	move.w	4(a3),d4
	moveq	#2,d5
.kr:	move.w	2(a3),d0
	move.w	d4,d1
	movem.l	d4-d5/a3,-(sp)
	bsr	remove_tile
	movem.l	(sp)+,d4-d5/a3
	addq.w	#1,d4
	dbf	d5,.kr
	movem.l	(sp)+,d2/a2-a3
	bra.s	.kd
.kz:	movem.w	mvbox,d4-d7		; Held steht davor (links oder rechts)?
	move.w	2(a3),d0
	lsl.w	#4,d0
	sub.w	#10,d0
	move.w	d0,d2
	add.w	#36,d2
	move.w	4(a3),d1
	lsl.w	#4,d1
	move.w	d1,d3
	add.w	#47,d3
	bsr	overlap
	moveq	#0,d2
	tst.w	d0
	beq.s	.kd
	tst.w	havecard
	bne.s	.kop
	cmp.w	#MSG_CARD,msgidx	; "NEED CARD!"
	beq.s	.kd
	movem.l	d2/a2-a3,-(sp)
	moveq	#MSG_CARD,d1
	bsr	flash_msg
	; 0.107: kein Warnton (soleil0815: "Tuedue")
	movem.l	(sp)+,d2/a2-a3
	bra.s	.kd
.kop:	move.b	#1,(a2)
	move.w	#1,sndcore		; Riegel
	move.w	#3,shake
.kd:	mulu.w	#DC_LDOOR_1_D-DC_LDOOR_0_D,d2
	lea	musbufA+DC_LDOOR_0_D,a0
	lea	musbufA+DC_LDOOR_0_M,a1
	add.l	d2,a0
	add.l	d2,a1
	move.w	2(a3),d0
	lsl.w	#4,d0
	subq.w	#8,d0
	move.w	4(a3),d1
	lsl.w	#4,d1
	moveq	#DC_LDOOR_WW,d2
	moveq	#DC_LDOOR_H,d3
	bsr	mvbob
	bra	.nx
	; ---- Schott-Tuer (0.95): von links zu, von rechts geht sie auf und bleibt offen ----
.door:	moveq	#0,d2			; Bild 0 = zu
	move.b	(a2),d1
	beq.s	.dz
	moveq	#5,d2			; offen
	cmp.b	#$ff,d1
	beq.s	.dd
	addq.b	#1,(a2)			; geht auf (0.103: entriegelt gruen, Dampf, hebt sich, faehrt ein)
	moveq	#0,d2
	move.b	d1,d2
	divu.w	#DOORT/5,d2
	addq.w	#1,d2
	cmp.b	#DOORT,d1
	blt.s	.dd
	st	(a2)			; ganz auf: Kacheln weg
	moveq	#5,d2
	movem.l	d2/a2-a3,-(sp)
	bsr	door_open
	movem.l	(sp)+,d2/a2-a3
	bra.s	.dd
.dz:	movem.w	mvbox,d4-d7		; Held steht rechts an der Tuer?
	move.w	2(a3),d0
	lsl.w	#4,d0
	add.w	#32,d0
	move.w	d0,d2
	addq.w	#8,d2
	move.w	4(a3),d1
	lsl.w	#4,d1
	move.w	d1,d3
	add.w	#47,d3
	bsr	overlap
	tst.w	d0
	bne.s	.dop
	move.w	2(a3),d0		; links davor: verriegelt (Hinweis)
	lsl.w	#4,d0
	move.w	d0,d2
	subq.w	#8,d0
	move.w	4(a3),d1
	lsl.w	#4,d1
	move.w	d1,d3
	add.w	#47,d3
	bsr	overlap
	moveq	#0,d2
	tst.w	d0
	beq.s	.dd
	cmp.w	#MSG_SEAL,msgidx
	beq.s	.dd
	movem.l	d2/a2-a3,-(sp)
	moveq	#MSG_SEAL,d1
	bsr	flash_msg
	movem.l	(sp)+,d2/a2-a3
	tst.w	doorhelp		; 0.96: beim ersten Mal erklaert eine Tafel die Abkuerzung
	bne.s	.dd
	move.w	#1,doorhelp
	move.w	#7,panelreq
	bra.s	.dd
.dop:	move.b	#1,(a2)
	move.w	#1,sndcore		; schwerer Riegel
	move.w	#4,shake
	movem.l	a2-a3,-(sp)
	moveq	#MSG_SEAL+1,d1		; "SHORTCUT!"
	bsr	flash_msg
	movem.l	(sp)+,a2-a3
	moveq	#0,d2
.dd:	move.w	d2,-(sp)		; 0.103: soleil0815s Schott (alle Themen), 6 Bilder
	mulu.w	#RB_SCHOTT_STEP,d2
	lea	musbufB+RB_OFS+RB_SCHOTT,a0
	add.l	d2,a0
	lea	RB_SCHOTT_MOFS(a0),a1
	move.w	2(a3),d0
	lsl.w	#4,d0
	move.w	4(a3),d1
	lsl.w	#4,d1
	moveq	#RB_SCHOTT_WW,d2
	moveq	#RB_SCHOTT_H,d3
	movem.l	a2-a3,-(sp)
	bsr	mvbob
	movem.l	(sp)+,a2-a3
	move.w	(sp)+,d2
	cmp.w	#2,d2			; Dampf beim Oeffnen (Bilder 2-4): links und rechts am Fuss
	blt	.nx
	cmp.w	#4,d2
	bgt	.nx
	moveq	#0,d4
	move.b	(a2),d4
	lsr.w	#2,d4
	and.w	#3,d4
	mulu.w	#RB_STEAM_STEP,d4
	moveq	#1,d6
.dst:	lea	musbufB+RB_OFS+RB_STEAM,a0
	add.l	d4,a0
	lea	RB_STEAM_MOFS(a0),a1
	move.w	2(a3),d0
	lsl.w	#4,d0
	sub.w	#20,d0
	tst.w	d6
	bne.s	.ds1
	add.w	#40,d0
.ds1:	move.w	4(a3),d1
	lsl.w	#4,d1
	add.w	#26,d1
	moveq	#RB_STEAM_WW,d2
	moveq	#RB_STEAM_H,d3
	movem.l	d4/d6/a2-a3,-(sp)
	bsr	mvbob
	movem.l	(sp)+,d4/d6/a2-a3
	dbf	d6,.dst
	bra	.nx
	; ---- Ankerring ----
.anc:	move.w	2(a3),d0
	lsl.w	#4,d0
	move.w	4(a3),d1
	lsl.w	#4,d1
	lea	bobgfx+RING_0_D,a0
	lea	bobgfx+RING_0_M,a1
	moveq	#RING_WW,d2
	moveq	#RING_H,d3
	bsr	mvbob
.nx:	addq.l	#8,a3
	addq.l	#1,a2
	bra	.l
.end:	bsr	mv_fx
	ifnd	NODECO
	bsr	deco_world		; 0.94: Stimmungs-Deko
	endif
	movem.l	(sp)+,d0-d7/a0-a4
.x0:	rts

;=============================================================================
; 0.131 (soleil0815: "die Faehigkeiten vom Helden staerker nutzen - Rolle, Dash, Haken"): Mechaniken in 7-1 The Spire
; und 7-2 Nexus Core. a3 = Eintrag (Art, Spalte, Zeile, Wert), a2 = gdone-Byte; a2/a3 bleiben, d0-d7/a0/a1/a4 frei.
;   8 broeckelnde Plattform: betreten -> 0,6 s Riss (wackelt), dann zerfaellt sie; nach 4 s ist sie wieder da
;   9 Aufwind (3 Spalten breit, Wert = Hoehe): traegt den Helden nach oben, Teilchen steigen auf
;  10 Deckenstampfer (Wert = Phase | Fallhoehe << 8): ruht, zittert (Licht), schlaegt auf den Boden, hebt sich
;  11 Zeit-Schott (Wert = Hoehe | Phase << 8): offen, flackert, zu (feste Kacheln), wieder offen
CRT		equ	30		; Bilder bis zum Zerfall
CRBACK		equ	200		; Bilder, bis die Plattform zurueckkehrt
UPACC		equ	10		; Aufwind: Beschleunigung nach oben (1/16 Pixel je Bild)
UPMAX		equ	56
mech_gate:
	move.l	a2,d7
	sub.l	#gdone,d7
	add.w	d7,d7
	lea	mstate,a4
	add.w	d7,a4			; a4 = Zustand dieses Eintrags
	move.w	(a3),d0
	cmp.w	#9,d0
	beq	mg_updr
	cmp.w	#10,d0
	beq	mg_crush
	cmp.w	#11,d0
	beq	mg_shut
	; ---------------- broeckelnde Plattform ----------------
	move.w	(a4),d0
	bmi	.back
	bne	.crack
	tst.w	onground		; steht der Held darauf?
	beq	.x
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#FEET+1,d1
	move.w	4(a3),d2
	lsl.w	#4,d2
	sub.w	d2,d1
	bmi	.x
	cmp.w	#4,d1
	bge	.x
	bsr	mg_xover
	beq	.x
	move.w	#1,(a4)
	move.w	#1,sndstone
	bra	.x
.crack:	addq.w	#1,(a4)
	cmp.w	#CRT,(a4)
	bge.s	.fall
	move.w	2(a3),d0		; Riss zeigen, wackelt
	lsl.w	#4,d0
	move.w	frame,d1
	btst	#1,d1
	beq.s	.c1
	addq.w	#1,d0
.c1:	move.w	4(a3),d1
	lsl.w	#4,d1
	lea	musbufB+RB_OFS+RB_CRACK,a0
	lea	RB_CRACK_MOFS(a0),a1
	moveq	#RB_CRACK_WW,d2
	moveq	#RB_CRACK_H,d3
	bra	mvbob
.fall:	move.w	#-CRBACK,(a4)		; zerfaellt: Kacheln weg, Brocken fallen
	move.w	#2,sndstone
	move.w	2(a3),d0
	move.w	4(a3),d1
	move.w	6(a3),d4
	subq.w	#1,d4
.f1:	movem.w	d0-d1/d4,-(sp)
	bsr	mg_clr
	movem.w	(sp),d0-d1/d4
	lsl.w	#4,d0
	lsl.w	#4,d1
	subq.w	#4,d1
	clr.b	debkind
	bsr	spawn_debris
	movem.w	(sp)+,d0-d1/d4
	addq.w	#1,d0
	dbf	d4,.f1
	bra.s	.x
.back:	addq.w	#1,(a4)
	bne.s	.x
	bsr	mg_xover		; 0.138 (Durchspiel-Test): steckt der Held darunter (im Becken), kommt die Platte
	beq.s	.bk1			; noch nicht zurueck - sie wuerde ihn einsperren
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#FEET,d1
	move.w	4(a3),d2
	lsl.w	#4,d2
	cmp.w	d2,d1
	ble.s	.bk1
	move.w	#-1,(a4)
	bra.s	.x
.bk1:	move.w	2(a3),d0		; zurueck: Kacheln aus der Originalkarte
	move.w	4(a3),d1
	move.w	6(a3),d4
	subq.w	#1,d4
.b1:	bsr	mg_put
	addq.w	#1,d0
	dbf	d4,.b1
.x:	rts

; Held waagerecht ueber Spalten 2(a3) .. +6(a3)? -> Z=0 ja
mg_xover:
	movem.w	mvbox,d4-d7
	move.w	2(a3),d0
	lsl.w	#4,d0
	move.w	6(a3),d2
	lsl.w	#4,d2
	add.w	d0,d2
	subq.w	#1,d2
	cmp.w	d6,d0
	bgt.s	.no
	cmp.w	d4,d2
	blt.s	.no
	moveq	#1,d0
	rts
.no:	moveq	#0,d0
	rts

; Kachel d0/d1 leeren bzw. aus der Originalkarte holen (fuer beide Puffer vormerken); d0/d1 bleiben
mg_clr:	movem.l	d0-d3/a0,-(sp)
	moveq	#0,d3
	bra.s	mg_set
mg_put:	movem.l	d0-d3/a0,-(sp)
	move.w	d1,d2
	mulu.w	v_tw,d2
	add.w	d0,d2
	lea	fgmap_orig,a0
	move.b	(a0,d2.w),d3
mg_set:	move.w	d1,d2
	mulu.w	v_tw,d2
	add.w	d0,d2
	lea	fgmap,a0
	cmp.b	(a0,d2.w),d3
	beq.s	.x
	move.b	d3,(a0,d2.w)
	lea	pending,a0
	moveq	#NPEND-1,d2
.f:	tst.w	(a0)
	beq.s	.ok
	addq.l	#6,a0
	dbf	d2,.f
	bra.s	.x
.ok:	move.w	#3,(a0)
	move.w	d0,2(a0)
	move.w	d1,4(a0)
.x:	movem.l	(sp)+,d0-d3/a0
	rts

; ---------------- Aufwind ----------------
mg_updr:
	move.w	2(a3),d0		; Rechteck: x0 .. x0+47, y0 .. y0+Hoehe*16-1
	lsl.w	#4,d0
	move.w	4(a3),d1
	lsl.w	#4,d1
	move.w	d0,d2
	add.w	#47,d2
	move.w	6(a3),d3
	lsl.w	#4,d3
	add.w	d1,d3
	move.w	d3,d5			; Unterkante merken
	subq.w	#1,d3
	movem.w	d0-d3,-(sp)
	movem.w	mvbox,d4-d7
	bsr	overlap
	movem.w	(sp)+,d0-d3
	beq.s	.part
	tst.w	hookst			; am Haken oder im Dash nicht
	bne.s	.part
	move.w	#1,updr
	move.w	vy,d4
	cmp.w	#-UPMAX,d4		; 0.151: schneller als der Aufwind (Absprung im Luftstrahl) - nicht bremsen
	blt.s	.u2
	sub.w	#UPACC,d4
	cmp.w	#-UPMAX,d4
	bge.s	.u1
	move.w	#-UPMAX,d4
.u1:	move.w	d4,vy
.u2:	clr.w	onground
.part:	; Teilchen: nur, wenn das Rechteck im Bild ist
	move.w	d3,d5			; 0.133 (soleil0815: "der Luefter geht mit hoch"): Unterkante neu - d5 kam oben aus mvbox
	addq.w	#1,d5			; (der Held), deshalb fuhr das Geblaese mit ihm nach oben
	move.w	d0,d4
	sub.w	camx,d4
	cmp.w	#-48,d4
	blt.s	.x
	cmp.w	#320,d4
	bgt.s	.x
	move.w	d3,d4
	sub.w	camy,d4
	bmi.s	.x
	move.w	d1,d4
	sub.w	camy,d4
	cmp.w	#GH,d4
	bgt.s	.x
	; 0.132 (soleil0815: "der Aufwind sah scheisse aus"): Bodengeblaese unten (drehende Fluegel), darueber die sichtbare
	; Luftsaeule (Schlieren steigen auf, 32 Pixel je Stueck, nahtlos uebereinander), dazu mitgerissene Teilchen
	ifd	NOUPDR
	rts
	endif
	tst.w	bobskip			; 0.164n: im reinen Logikbild (Bild A) wuerden die Stuecke ohnehin verworfen -
	bne	.x			; gar nicht erst berechnen
	movem.l	d0-d3/d5,-(sp)
	move.w	d5,d1
	sub.w	#8,d1
	move.w	frame,d4
	lsr.w	#1,d4
	and.w	#3,d4
	mulu.w	#RB_FAN_STEP,d4
	lea	musbufB+RB_OFS+RB_FAN,a0
	add.l	d4,a0
	lea	RB_FAN_MOFS(a0),a1
	moveq	#RB_FAN_WW,d2
	moveq	#RB_FAN_H,d3
	bsr	mvbob
	movem.l	(sp)+,d0-d3/d5
	move.w	frame,d6		; Saeule: Versatz steigt 3 Pixel je Bild
	mulu.w	#3,d6
	and.l	#$ffff,d6
	divu.w	#32,d6
	swap	d6			; 0..31
	move.w	d5,d7
	sub.w	#56,d7
	add.w	d6,d7			; unterstes Stueck (oben = d7) - reicht hoechstens bis ins Geblaese
	movem.l	d0-d3,-(sp)		; 0.164n: einmal fuer die ganze sichtbare Saeule pruefen (statt je Stueck)
	addq.w	#8,d0
	move.w	camy,d2			; von max(Oberkante, Bildoben) ...
	cmp.w	d1,d2
	bge.s	.ao1
	move.w	d1,d2
.ao1:	move.w	d7,d3			; ... bis min(unterstes Stueck + 32, Bildunten)
	add.w	#32,d3
	move.w	camy,d4
	add.w	#GH,d4
	cmp.w	d4,d3
	ble.s	.ao2
	move.w	d4,d3
.ao2:	sub.w	d2,d3
	move.w	d2,d1
	moveq	#RB_AIR_WW,d2
	clr.w	airok
	tst.w	d3
	ble.s	.ao3
	bsr	airprep
.ao3:	movem.l	(sp)+,d0-d3
.a1:	cmp.w	d1,d7			; ueber der Oberkante: fertig
	blt.s	.a9
	move.w	d7,d4
	sub.w	camy,d4
	cmp.w	#-32,d4
	blt.s	.a9
	cmp.w	#GH,d4
	bge.s	.a8
	movem.l	d0-d3/d5-d7,-(sp)
	addq.w	#8,d0
	move.w	d7,d1
	move.w	d7,d4
	lsr.w	#4,d4
	add.w	frame,d4
	lsr.w	#2,d4
	and.w	#3,d4
	mulu.w	#RB_AIR_STEP,d4
	lea	musbufB+RB_OFS+RB_AIR,a0
	add.l	d4,a0
	lea	RB_AIR_MOFS(a0),a1
	moveq	#RB_AIR_WW,d2
	moveq	#RB_AIR_H,d3
	; 0.164n (Messung 7-1: eine Saeule ueber die ganze Bildhoehe kostete zu viel Blitter): Stuecke am oberen und
	; unteren Bildrand nur so weit zeichnen, wie sie zu sehen sind - das Bild bleibt gleich, die Arbeit sinkt
	move.w	d1,d4
	sub.w	camy,d4			; Bildzeile des Stuecks
	bpl.s	.ac1
	neg.w	d4			; oben abgeschnitten: d4 Zeilen weglassen
	sub.w	d4,d3
	add.w	d4,d1
	mulu.w	#RB_AIR_WW*8,d4
	add.l	d4,a0
	add.l	d4,a1
	bra.s	.ac2
.ac1:	add.w	d3,d4
	sub.w	#GH,d4			; unten ueber den Rand?
	ble.s	.ac2
	sub.w	d4,d3
.ac2:	tst.w	d3
	ble.s	.ac3
	bsr	airpiece		; 0.164n (soleil0815, Weg 1): ueber leerer Luft ohne Sichern - schnell zeichnen
	bne.s	.anf
	addq.l	#1,a1			; Merker: Maskenzeiger ungerade
.anf:	move.w	#-1,bobprio		; Effekt: weicht zuerst
	bsr	mvbob
	clr.w	bobprio
.ac3:	movem.l	(sp)+,d0-d3/d5-d7
.a8:	sub.w	#32,d7
	bra.s	.a1
.a9:	moveq	#0,d6			; drei Teilchen
.p:	move.w	frame,d4
	add.w	d4,d4
	add.w	d4,d4			; 4 Pixel je Bild
	move.w	d6,d7
	mulu.w	#53,d7
	add.w	d7,d4
	move.w	6(a3),d7
	lsl.w	#4,d7
	and.l	#$ffff,d4
	divu.w	d7,d4
	swap	d4			; 0 .. Hoehe-1
	movem.l	d0-d3/d5-d6,-(sp)
	move.w	d5,d1
	sub.w	d4,d1
	sub.w	#16,d1
	move.w	d6,d7
	lsl.w	#4,d7
	add.w	d7,d0
	move.w	frame,d4
	lsr.w	#3,d4
	add.w	d6,d4
	and.w	#3,d4
	mulu.w	#RB_UPDR_STEP,d4
	lea	musbufB+RB_OFS+RB_UPDR,a0
	add.l	d4,a0
	lea	RB_UPDR_MOFS(a0),a1
	moveq	#RB_UPDR_WW,d2
	moveq	#RB_UPDR_H,d3
	move.w	#-1,bobprio		; Effekt: weicht zuerst
	bsr	mvbob
	clr.w	bobprio
	movem.l	(sp)+,d0-d3/d5-d6
	addq.w	#1,d6
	cmp.w	#3,d6
	blt.s	.p
.x:	rts

; ---------------- Deckenstampfer ----------------
mg_crush:
	move.w	2(a3),d0
	lsl.w	#4,d0
	move.w	d0,d4
	sub.w	camx,d4
	cmp.w	#-48,d4
	blt	.x
	cmp.w	#336,d4
	bgt	.x
	moveq	#0,d5
	move.b	7(a3),d5		; Phase
	add.w	d5,d5
	add.w	frame,d5
	and.w	#127,d5			; d5 = Zeit im Takt
	moveq	#0,d6
	move.b	6(a3),d6		; Fallhoehe in Kacheln
	subq.w	#3,d6
	bpl.s	.d0
	moveq	#0,d6
.d0:	lsl.w	#4,d6			; d6 = Weg in Pixeln
	moveq	#0,d7			; d7 = aktueller Weg
	cmp.w	#76,d5
	blt.s	.pos
	cmp.w	#80,d5
	bge.s	.dn
	move.w	d5,d7			; Schlag: 4 Bilder
	sub.w	#75,d7
	mulu.w	d6,d7
	lsr.w	#2,d7
	bra.s	.pos
.dn:	cmp.w	#96,d5
	bge.s	.up
	move.w	d6,d7
	cmp.w	#80,d5
	bne.s	.pos
	move.w	#2,sndclink		; aufgeschlagen
	move.w	#3,shake
	bra.s	.pos
.up:	move.w	#128,d7			; hebt sich in 32 Bildern
	sub.w	d5,d7
	mulu.w	d6,d7
	lsr.w	#5,d7
.pos:	move.w	4(a3),d1		; Kopf oben = (Zeile+1)*16 + Weg
	addq.w	#1,d1
	lsl.w	#4,d1
	move.w	d1,d4			; Oberkante Kolbenschacht
	add.w	d7,d1
	; Treffer: im Schlag und unten
	cmp.w	#76,d5
	blt.s	.nh
	cmp.w	#96,d5
	bge.s	.nh
	movem.w	d0-d1/d4-d7,-(sp)
	move.w	d0,d2
	addq.w	#2,d0
	add.w	#29,d2
	move.w	d1,d3
	addq.w	#4,d1
	add.w	#31,d3
	movem.w	mvbox,d4-d7
	bsr	overlap
	beq.s	.nh0
	ifnd	GOD
	movem.l	a2-a4,-(sp)
	moveq	#3,d0
	bsr	hurt
	movem.l	(sp)+,a2-a4
	endif
.nh0:	movem.w	(sp)+,d0-d1/d4-d7
.nh:	; 0.164y (soleil0815: "wenn der Stampfer unten ist, kann ich mit dem richtigen Timing an der Stange durchspringen -
	; das waere wie Cheaten"): Kolben und Kopf sind fuer den Helden eine Wand - wer hineinlaeuft oder -springt, wird
	; zur naeheren Seite hinausgeschoben (auch im Dash). Der Kasten reicht vom Schachtanfang bis unter den Kopf.
	movem.l	d0-d7,-(sp)
	move.w	d0,d2			; Kasten: links d0+2, rechts d0+29, oben d4, unten d1+31
	add.w	#29,d2
	addq.w	#2,d0
	move.w	d1,d3
	add.w	#31,d3
	move.w	d4,d1
	movem.w	mvbox,d4-d7		; Held: links, oben, rechts, unten
	cmp.w	d2,d4
	bge.s	.pw0
	cmp.w	d0,d6
	ble.s	.pw0
	cmp.w	d3,d5
	bge.s	.pw0
	cmp.w	d1,d7
	ble.s	.pw0
	move.w	d4,d1			; Heldenmitte gegen Kastenmitte
	add.w	d6,d1
	asr.w	#1,d1
	move.w	d0,d3
	add.w	d2,d3
	asr.w	#1,d3
	cmp.w	d3,d1
	bge.s	.pwr
	sub.w	d0,d6			; links hinaus: um (Heldenrechts - Kastenlinks) zurueck
	addq.w	#1,d6
	ext.l	d6
	lsl.l	#4,d6
	sub.l	d6,hx
	bra.s	.pw1
.pwr:	sub.w	d4,d2			; rechts hinaus: um (Kastenrechts - Heldenlinks) vor
	addq.w	#1,d2
	ext.l	d2
	lsl.l	#4,d2
	add.l	d2,hx
.pw1:	bsr	herobox			; Kasten des Helden fuer die folgenden Mechaniken nachfuehren
	movem.w	d4-d7,mvbox
.pw0:	movem.l	(sp)+,d0-d7
	; 0.141 (soleil0815: "durch die Stampfer kann man durchschiessen - macht keinen Sinn"): Kolben und Kopf sind fest -
	; Schuesse (Held und Gegner) prallen daran ab, in jeder Phase
	move.w	nsolid,d2
	cmp.w	#NSOLID,d2
	bge.s	.ns
	lsl.w	#3,d2
	lea	solidbx,a0
	add.w	d2,a0
	move.w	d0,(a0)			; links, oben, rechts, unten (Weltpixel)
	addq.w	#2,(a0)
	move.w	d4,2(a0)
	move.w	d0,4(a0)
	add.w	#29,4(a0)
	move.w	d1,6(a0)
	add.w	#31,6(a0)
	addq.w	#1,nsolid
	move.w	(a0),d2			; 0.164v: Ausdehnung nachfuehren (links, rechts)
	cmp.w	sbxmin,d2
	bge.s	.sb1
	move.w	d2,sbxmin
.sb1:	move.w	4(a0),d2
	cmp.w	sbxmax,d2
	ble.s	.ns
	move.w	d2,sbxmax
.ns:	; Kolben (Stuecke von oben bis zum Kopf)
	tst.w	bobskip			; 0.164o: im reinen Logikbild (Bild A) wuerden Kolben und Kopf ohnehin verworfen -
	bne	.x			; gar nicht erst berechnen (Treffer und feste Kaesten oben gelten weiter)
	move.w	d1,d3
	sub.w	d4,d3			; sichtbare Kolbenlaenge
	ble.s	.hd
	movem.l	d0-d3,-(sp)		; 0.164o (soleil0815: "Stampfer und Schild - alles muss sauber sein"): Kolbenstuecke ueber
	move.w	d4,d1			; leerer Luft wie bei den Luftsaeulen ohne Sichern zeichnen (sieht genau gleich aus)
	add.w	#RB_CRROD_H,d3
	moveq	#RB_CRROD_WW-1,d2	; 0.164u: Kolben auf der Kachelkante - ohne das Leerwort (bobpad) nur 2 Spalten
	bsr	airprep
	movem.l	(sp)+,d0-d3
	tst.w	airok			; 0.164u (7-2, lange Kolben): den Schacht einmal ganz pruefen (Kacheln leer?) statt
	beq.s	.nt9			; jedes Stueck einzeln - spart Rechenzeit im vollen Bild B
	movem.l	d0-d4/a1,-(sp)		; d3 (Kolbenlaenge) mitsichern - die Maske rechnet in d3
	move.w	d4,d0
	asr.w	#4,d0			; oberste Zeile
	move.w	d1,d2
	add.w	#15,d2
	asr.w	#4,d2			; unterste Zeile (das letzte Stueck ragt bis zu 15 Pixel in den Kopf)
	cmp.w	v_th,d2
	bhs.s	.nt8
.ntl:	move.w	d0,d4
	mulu.w	v_tw,d4
	lea	fgmap,a1
	add.l	d4,a1
	add.w	aircl,a1
	tst.b	(a1)+
	bne.s	.nt8
	tst.b	(a1)
	bne.s	.nt8
	addq.w	#1,d0
	cmp.w	d2,d0
	ble.s	.ntl
	move.w	#1,airnt
	; welche Stuecke liegen neben einem frueheren BOB (halber Weg)? einmal fuer alle Stuecke als Bitmaske
	clr.l	rodmask
	move.w	18(sp),d4		; Schacht oben (gesichert)
	lea	airlist,a1
	move.w	airn,d0
	bra.s	.nmn
.nml:	move.w	(a1)+,d1		; BOB oben, relativ zum Schacht
	sub.w	d4,d1
	move.w	(a1)+,d2		; BOB unten (exklusiv)
	sub.w	d4,d2
	subq.w	#1,d2
	bmi.s	.nmn
	tst.w	d1
	bpl.s	.nm1
	moveq	#0,d1
.nm1:	asr.w	#4,d1
	asr.w	#4,d2
	cmp.w	#31,d2
	ble.s	.nm2
	moveq	#31,d2
.nm2:	cmp.w	d2,d1
	bgt.s	.nmn
	move.l	rodmask,d3
.nm3:	bset	d1,d3
	addq.w	#1,d1
	cmp.w	d2,d1
	ble.s	.nm3
	move.l	d3,rodmask
.nmn:	dbf	d0,.nml
.nt8:	movem.l	(sp)+,d0-d4/a1
.nt9:
.rd:	movem.w	d0-d1/d3-d5,-(sp)
	move.w	d4,d1
	lea	musbufB+RB_OFS+RB_CRROD,a0
	lea	RB_CRROD_MOFS(a0),a1
	moveq	#RB_CRROD_WW,d2
	moveq	#RB_CRROD_H,d3
	tst.w	airnt			; 0.164u: Schacht frei - nur noch die Maske abfragen (0 = schnell, 1 = halb)
	beq.s	.rdp
	move.l	rodmask,d2
	lsr.l	#1,d2
	move.l	d2,rodmask
	bcc.s	.rdf
	addq.l	#1,a0
	bra.s	.rdn
.rdp:	bsr	airpiece
	bne.s	.rdn
.rdf:	addq.l	#1,a1			; Merker: Maskenzeiger ungerade (schneller Weg in bob_draw_n)
.rdn:	moveq	#RB_CRROD_WW,d2
	move.w	#1,bobprio		; 0.164 (soleil0815, Foto 7-2: "beim Stampfer, wenn der runterkommt, komische Clipfehler"):
	move.w	#1,bobpad		; 0.164u: Kolben steht immer auf der Kachelkante - Leerwort weglassen
	bsr	mvbob			; mit Wellenwaffe und Luefter war die BOB-Liste voll und Kolbenstuecke fielen weg -
	clr.w	bobpad
	clr.w	bobprio			; Kopf UND Kolben haben jetzt Vorrang (der Stampfer ist gefaehrlich, er muss ganz da sein)
	movem.w	(sp)+,d0-d1/d3-d5
	add.w	#16,d4
	sub.w	#16,d3
	bgt.s	.rd
.hd:	lea	musbufB+RB_OFS+RB_CRHEAD,a0
	cmp.w	#60,d5			; zittert vor dem Schlag (rotes Licht)
	blt.s	.h1
	cmp.w	#76,d5
	bge.s	.h1
	lea	RB_CRHEAD_STEP(a0),a0
	btst	#1,d5
	beq.s	.h1
	addq.w	#1,d0
.h1:	lea	RB_CRHEAD_MOFS(a0),a1
	moveq	#RB_CRHEAD_WW,d2
	moveq	#RB_CRHEAD_H,d3
	move.w	#1,bobprio		; 0.154 (soleil0815: "in 7-1 haengt ein Stampfer ohne Kopf"): bei langen Kolben war die
	move.w	#1,bobpad		; 0.164u: in Ruhe auf der Kachelkante (beim Zittern nicht)
	bsr	mvbob			; BOB-Liste von den Stangen-Stuecken voll und der Kopf fiel weg - er hat jetzt Vorrang
	clr.w	bobpad
	clr.w	bobprio
.x:	rts

; 0.141: liegt der Punkt d0/d1 (Weltpixel) in einem festen Kasten (Stampfer)? -> d3 = 1, Z=0; sonst d3 = 0, Z=1
; (alle anderen Register bleiben)
NSOLID		equ	8
solidbox_hit:
	move.w	nsolid,d3
	beq.s	.x
	movem.l	d2/a0,-(sp)
	lea	solidbx,a0
	subq.w	#1,d3
.l:	cmp.w	(a0),d0
	blt.s	.n
	cmp.w	4(a0),d0
	bgt.s	.n
	cmp.w	2(a0),d1
	blt.s	.n
	cmp.w	6(a0),d1
	bgt.s	.n
	movem.l	(sp)+,d2/a0
	moveq	#1,d3
	rts
.n:	addq.l	#8,a0
	dbf	d3,.l
	movem.l	(sp)+,d2/a0
	moveq	#0,d3
.x:	rts

; 0.164o (soleil0815: "die Viecher laufen unter den Stampfern durch - die muessten platt gemacht werden"): liegt x = d0
; in der Spalte eines Stampfers (ganze Hoehe von der Decke bis zum Kopf und darunter)? -> d3 = 1, Z=0. Laeufer drehen
; dort um wie an einer Wand. Alle anderen Register bleiben.
stamp_col:
	move.w	nsolid,d3
	beq.s	.x
	movem.l	d2/a0,-(sp)
	lea	solidbx,a0
	subq.w	#1,d3
.l:	move.w	(a0),d2
	subq.w	#4,d2
	cmp.w	d2,d0
	blt.s	.n
	move.w	4(a0),d2
	addq.w	#4,d2
	cmp.w	d2,d0
	bgt.s	.n
	cmp.w	2(a0),d1		; Stampfer kommt von oben: nur, wenn er ueber dem Laeufer haengt
	blt.s	.n
	movem.l	(sp)+,d2/a0
	moveq	#1,d3
	rts
.n:	addq.l	#8,a0
	dbf	d3,.l
	movem.l	(sp)+,d2/a0
	moveq	#0,d3
.x:	rts

; ---------------- Zeit-Schott ----------------
mg_shut:
	moveq	#0,d5
	move.b	6(a3),d5		; Phase
	add.w	d5,d5
	add.w	frame,d5
	and.w	#127,d5
	moveq	#0,d6			; d6 = 1: soll zu sein
	cmp.w	#64,d5
	blt.s	.s1
	cmp.w	#120,d5
	bge.s	.s1
	moveq	#1,d6
.s1:	; Kacheln dem Zustand anpassen (heilt sich auch nach reset_tiles selbst)
	move.w	2(a3),d0
	move.w	4(a3),d1
	move.w	d1,d2
	mulu.w	v_tw,d2
	add.w	d0,d2
	lea	fgmap,a0
	tst.b	(a0,d2.w)
	sne	d3
	and.w	#1,d3
	cmp.w	d6,d3
	beq.s	.draw
	moveq	#0,d4
	move.b	7(a3),d4		; Hoehe
	subq.w	#1,d4
	tst.w	d6
	beq.s	.open
	; schliesst: Held in der Tuer? -> zur naeheren Seite hinaus
	move.w	d0,d2
	lsl.w	#4,d2
	movem.w	d0-d2/d4,-(sp)
	move.w	d1,d3
	lsl.w	#4,d1
	add.b	7(a3),d3
	lsl.w	#4,d3
	subq.w	#1,d3
	move.w	d2,d0
	add.w	#15,d2
	movem.w	mvbox,d4-d7
	bsr	overlap
	movem.w	(sp)+,d0-d2/d4
	beq.s	.cl
	move.l	hx,d3
	asr.l	#4,d3
	add.w	#22,d3			; Heldenmitte
	add.w	#8,d2
	cmp.w	d2,d3
	bge.s	.pr
	sub.w	#8+HB_R+2,d2		; links hinaus
	bra.s	.ps
.pr:	add.w	#8-HB_L+2,d2		; rechts hinaus
.ps:	ext.l	d2
	lsl.l	#4,d2
	move.l	d2,hx
	clr.w	vx
	clr.w	dasht
.cl:	move.w	#1,sndclink
	move.w	#4,shake		; 0.132: das Panzertor schlaegt hoerbar und spuerbar zu
.c2:	bsr	mg_put
	addq.w	#1,d1
	dbf	d4,.c2
	bra.s	.draw
.open:	bsr	mg_clr
	addq.w	#1,d1
	dbf	d4,.open
.draw:	move.w	2(a3),d0
	lsl.w	#4,d0
	subq.w	#8,d0
	move.w	4(a3),d1
	lsl.w	#4,d1
	lea	musbufB+RB_OFS+RB_SHUTB,a0
	moveq	#RB_SHUTB_H,d3
	move.l	#RB_SHUTB_STEP,d4
	cmp.b	#3,7(a3)
	bge.s	.big
	lea	musbufB+RB_OFS+RB_SHUTS,a0
	moveq	#RB_SHUTS_H,d3
	move.l	#RB_SHUTS_STEP,d4
.big:	moveq	#0,d7			; 0.132 (soleil0815: "Schotts nicht deutlich genug"): Panzertor - 0 offen (Lampe gruen),
	cmp.w	#48,d5			; 1 Lampe rot (blinkt 0,3 s vor dem Schliessen), 2 halb, 3 schlaegt zu (Funken),
	blt.s	.fk			; 4 zu, beim Oeffnen kurz halb
	cmp.w	#64,d5
	bge.s	.f2
	btst	#2,d5
	beq.s	.fk
	moveq	#1,d7
	bra.s	.fk
.f2:	moveq	#2,d7
	cmp.w	#68,d5
	blt.s	.fk
	moveq	#3,d7
	cmp.w	#76,d5
	blt.s	.fk
	moveq	#4,d7
	cmp.w	#116,d5
	blt.s	.fk
	moveq	#2,d7
	cmp.w	#120,d5
	blt.s	.fk
	moveq	#0,d7
.fk:	mulu.w	d7,d4
	add.l	d4,a0
.fz:	cmp.b	#3,7(a3)
	bge.s	.mb
	lea	RB_SHUTS_MOFS(a0),a1
	moveq	#RB_SHUTS_WW,d2
	bra	mvbob
.mb:	lea	RB_SHUTB_MOFS(a0),a1
	moveq	#RB_SHUTB_WW,d2
	bra	mvbob

; Bob mit gesicherten Registern
; 0.164n (soleil0815, Weg 1): darf die Luftsaeule (d0 x, d1 y oben, d2 Worte, d3 Zeilen sichtbar) einfach hineingezeichnet
; werden? airprep prueft einmal je Saeule: alle Kacheln unter dem Blit leer (sonst airok = 0) und merkt sich die
; Hoehenbereiche schon eingereihter BOBs, die die Saeule seitlich ueberdecken (airlist). airpiece (d1 y, d3 Zeilen)
; sagt dann je Stueck: Z = 1, wenn es schnell gezeichnet werden darf. Spaeter eingereihte BOBs kommen ohnehin darueber.
AIRMAX		equ	12
; 0.164u (soleil0815: "1 und 2 machen" - Laserzaun halb so schnell, damit er seltener gezeichnet wird): wie die Profis
; damals ein grosses, stehendes, langsam wechselndes Teil nicht jedes Bild als BOB (Sichern/Wiederherstellen/Zeichnen),
; sondern als Hintergrund in den Puffer stempeln - nur wenn sich sein Bild aendert (alle 8 Bilder, je Puffer jedes
; zweite Mal). Andere BOBs, die ueber ihn ziehen, sichern ihn mit (nie der schnelle Luftweg dort - lz_hit).
; Nur ein Zaun gleichzeitig, nur ganz im Puffer-Ausschnitt (mit Rand); sonst wie bisher als BOBs. Kacheln unter ihm
; (Deckenleitungen) zeichnet lz_stamp vor dem Stempeln mit.
; lz_want: a3 = Sperre, d5 = Flackerbild (0..3). Z gesetzt = gestempelt (nichts weiter zeichnen).
lz_want:
	tst.w	bobskip			; Bild A: es wird nichts eingereiht - Wunsch aus Bild B gilt
	beq.s	.go
	tst.w	lzq_on
	beq.s	.n
	move.w	2(a3),d0
	lsl.w	#4,d0
	subq.w	#8,d0
	cmp.w	lzq_x,d0		; derselbe Zaun ist gewuenscht -> nichts weiter
	rts
.n:	moveq	#1,d0			; Z loeschen
	rts
.go:	tst.w	lzq_on			; schon ein Zaun in diesem Durchgang
	bne.s	.n
	movem.l	d1-d7/a0-a1,-(sp)
	move.w	2(a3),d0
	lsl.w	#4,d0
	subq.w	#8,d0			; x links (Bild 48 breit)
	move.w	4(a3),d1
	lsl.w	#4,d1			; y oben
	move.w	6(a3),d3
	lsl.w	#4,d3			; Hoehe
	; im Puffer-Ausschnitt (fgneed: Spalten camx/16-1 .. +23, Zeilen camy/16-2 .. (camy+GH+15)/16+2) mit einer
	; Spalte/Zeile Rand - so liegt ein alter Stempel beim naechsten Zeichnen dieses Puffers noch sicher darin
	move.w	d0,d2
	asr.w	#4,d2			; linke Blit-Spalte
	move.w	camx,d4
	asr.w	#4,d4
	cmp.w	d4,d2
	blt	.no
	addq.w	#3,d2
	add.w	#WINCOLS-3,d4
	cmp.w	d4,d2
	bgt	.no
	move.w	4(a3),d2		; obere Zeile
	move.w	camy,d4
	asr.w	#4,d4
	subq.w	#1,d4
	cmp.w	d4,d2
	blt	.no
	add.w	6(a3),d2
	subq.w	#1,d2			; untere Zeile
	move.w	camy,d4
	add.w	#GH+15,d4
	asr.w	#4,d4
	addq.w	#1,d4
	cmp.w	d4,d2
	bgt	.no
	; Wunsch eintragen: Bildzeiger je Zeile wie unten bei den BOBs
	move.w	d0,lzq_x
	move.w	d1,lzq_y
	move.w	6(a3),lzq_n
	moveq	#0,d6			; Schluessel = Summe der Bildzeiger
	lea	lzq_ptr,a1
	moveq	#0,d7
.lz:	cmp.w	6(a3),d7
	bge.s	.lzx
	cmp.w	#LZMAX,d7
	bge	.no
	moveq	#0,d4
	tst.w	d7
	beq.s	.lz2
	moveq	#5,d4
	move.w	6(a3),d0
	subq.w	#1,d0
	cmp.w	d0,d7
	beq.s	.lz2
	move.w	d7,d4
	subq.w	#1,d4
	and.w	#3,d4
	addq.w	#1,d4
.lz2:	move.w	d5,d0
	mulu.w	#6,d0
	add.w	d0,d4
	mulu.w	#RB_LASZ_STEP,d4
	lea	musbufB+RB_OFS+RB_LASZ,a0
	add.l	d4,a0
	move.l	a0,(a1)+
	add.l	a0,d6
	addq.w	#1,d7
	bra.s	.lz
.lzx:	move.l	d6,lzq_key
	move.w	lzq_x,lzz_x		; Zone fuer lz_hit
	move.w	lzq_y,lzz_y
	move.w	lzq_n,lzz_n
	move.w	#1,lzq_on
	movem.l	(sp)+,d1-d7/a0-a1
	moveq	#0,d0			; Z setzen
	rts
.no:	movem.l	(sp)+,d1-d7/a0-a1
	moveq	#1,d0
	rts

; Ueberschneidet das Blit-Rechteck (d0 = x, d1 = y, d2 = Worte, d3 = Hoehe) einen gestempelten Zaun? Z geloescht = ja.
; Aendert keine Register.
lz_hit:
	movem.l	d0-d5/a0,-(sp)
	tst.w	lzpiece			; die Zaun-Stuecke selbst (BOB-Weg): dort wird der alte Stempel vorher geloescht
	bne.s	.n
	move.w	lzq_on,d4		; Wunsch dieses oder des letzten Durchgangs, oder der Puffer, in den diese BOBs
	or.w	lzz_on,d4		; kommen (nach dem Tausch der andere), traegt noch einen Stempel
	move.w	bufidx,d5
	eor.w	#1,d5
	add.w	d5,d5
	lea	lzs_ok,a0
	or.w	(a0,d5.w),d4
	beq.s	.n
	and.w	#$fff0,d0
	move.w	lzz_x,d4
	and.w	#$fff0,d4
	add.w	#64,d4			; rechts (4 Worte breit gestempelt geloescht)
	cmp.w	d4,d0
	bge.s	.n
	lsl.w	#4,d2
	add.w	d0,d2			; unser rechts
	move.w	lzz_x,d4
	and.w	#$fff0,d4
	cmp.w	d4,d2
	ble.s	.n
	move.w	lzz_n,d4
	lsl.w	#4,d4
	add.w	lzz_y,d4		; unten
	cmp.w	d4,d1
	bge.s	.n
	add.w	d1,d3
	cmp.w	lzz_y,d3
	ble.s	.n
	movem.l	(sp)+,d0-d5/a0
	andi.b	#$fb,ccr		; Z loeschen
	rts
.n:	movem.l	(sp)+,d0-d5/a0
	ori.b	#4,ccr			; Z setzen
	rts

airprep:
	movem.l	d0-d7/a0-a1,-(sp)
	clr.w	airnt
	clr.w	airok
	clr.w	airn
	move.w	d0,d4
	and.w	#$fff0,d4		; Blit links
	move.w	d2,d5
	lsl.w	#4,d5
	add.w	d4,d5			; Blit rechts
	; 0.164o (Messung 7-1: Saeule ueber dem Geblaese im Bodenspalt - eine Kachel unter dem Rechteck, und die
	; ganze Saeule lief den langen Weg): die Kacheln prueft jetzt airpiece je Stueck, hier nur die Spalten merken
	move.w	d4,d0
	asr.w	#4,d0
	bmi	.x
	move.w	d0,aircl
	move.w	d5,d0
	asr.w	#4,d0
	subq.w	#1,d0
	cmp.w	v_tw,d0
	bhs	.x
	move.w	d0,aircr
	movem.l	(sp),d0-d3		; 0.164u: ueber einem gestempelten Laserzaun nie der Luftweg
	bsr	lz_hit
	bne	.x
	move.w	#1,airok
	lea	bobq,a0			; schon eingereihte BOBs, die seitlich in die Saeule ragen
	lea	airlist,a1
	move.w	nbobq,d7
	bra.s	.qn
.q:	move.w	8(a0),d0
	and.w	#$fff0,d0
	cmp.w	d5,d0
	bge.s	.qs
	move.w	12(a0),d1
	lsl.w	#4,d1
	add.w	d1,d0
	cmp.w	d4,d0
	ble.s	.qs
	cmp.w	#AIRMAX,airn
	bhs.s	.full
	move.w	10(a0),(a1)+		; oben
	move.w	10(a0),d0
	add.w	14(a0),d0
	move.w	d0,(a1)+		; unten
	addq.w	#1,airn
.qs:	lea	16(a0),a0
.qn:	dbf	d7,.q
.x:	movem.l	(sp)+,d0-d7/a0-a1
	rts
.full:	clr.w	airok			; zu viele - dann lieber wie bisher
	bra.s	.x

; 0.164u (7-2, Messung: die Rechenzeit je Stueck - Aufruf, Sichern, Kachelschleife im Chip-RAM neben dem Blitter -
; kostete im vollen Bild B mehr als das Zeichnen): alle Stuecke einer Saeule auf einmal pruefen. d1 = oben des ersten
; Stuecks, d3 = Hoehe, d2 = Anzahl (Abstand 16). airfm Bit k = Stueck k schnell, airsm Bit k = halb, sonst normal.
airmask:
	movem.l	d0-d7/a0-a1,-(sp)
	moveq	#0,d5
	moveq	#0,d6
	tst.w	airok
	beq	.st
	cmp.w	#32,d2
	ble.s	.c
	moveq	#32,d2
.c:	move.w	d2,airmn
	moveq	#0,d7
.p:	cmp.w	airmn,d7
	bge	.st
	move.w	d1,d4
	bmi	.nx
	asr.w	#4,d4
	move.w	d1,d0
	add.w	d3,d0
	subq.w	#1,d0
	asr.w	#4,d0
	cmp.w	v_th,d0
	bhs	.nx
.ty:	move.w	d4,d2
	mulu.w	v_tw,d2
	lea	fgmap,a0
	add.l	d2,a0
	move.w	aircl,d2
.tx:	tst.b	(a0,d2.w)
	bne.s	.nx
	addq.w	#1,d2
	cmp.w	aircr,d2
	ble.s	.tx
	addq.w	#1,d4
	cmp.w	d0,d4
	ble.s	.ty
	move.w	d1,d0
	add.w	d3,d0			; Stueck unten
	lea	airlist,a0
	move.w	airn,d2
	bra.s	.an
.al:	cmp.w	(a0),d0
	ble.s	.as
	cmp.w	2(a0),d1
	bge.s	.as
	bset	d7,d5			; ueber einem frueheren BOB: halb
	bra.s	.nx
.as:	addq.l	#4,a0
.an:	dbf	d2,.al
	bset	d7,d6			; schnell
.nx:	add.w	#16,d1
	addq.w	#1,d7
	bra	.p
.st:	move.l	d5,airsm
	move.l	d6,airfm
	movem.l	(sp)+,d0-d7/a0-a1
	rts

airpiece:
	tst.w	airok
	beq.s	.no
	movem.l	d0-d2/a0,-(sp)
	move.w	d1,d2
	add.w	d3,d2			; Stueck unten
	lea	airlist,a0
	move.w	airn,d0
	bra.s	.n
.l:	cmp.w	(a0),d2			; Stueck unten <= BOB oben: frei
	ble.s	.s
	cmp.w	2(a0),d1		; Stueck oben >= BOB unten: frei
	blt.s	.nof
.s:	addq.l	#4,a0
.n:	dbf	d0,.l
	move.w	d1,d0			; Kacheln unter diesem Stueck leer? (Zeilen y/16 .. (y+h-1)/16)
	bmi.s	.nof
	asr.w	#4,d0
	move.w	d1,d2
	add.w	d3,d2
	subq.w	#1,d2
	asr.w	#4,d2
	cmp.w	v_th,d2
	bhs.s	.nof
	movem.l	d3-d4/a1,-(sp)
.ty:	move.w	d0,d4
	mulu.w	v_tw,d4
	lea	fgmap,a1
	add.l	d4,a1
	move.w	aircl,d4
.tx:	tst.b	(a1,d4.w)
	bne.s	.tf
	addq.w	#1,d4
	cmp.w	aircr,d4
	ble.s	.tx
	addq.w	#1,d0
	cmp.w	d2,d0
	ble.s	.ty
	movem.l	(sp)+,d3-d4/a1
	movem.l	(sp)+,d0-d2/a0
	move.w	#4,ccr			; Z = 1: schnell
	rts
.tf:	movem.l	(sp)+,d3-d4/a1
.nof:	movem.l	(sp)+,d0-d2/a0
.no:	move.w	#0,ccr
	rts

mvbob:
	tst.w	bobskip			; 0.164o: Logikbild - bob_add verwirft ohnehin
	bne.s	.x
	ifd	MVWHO
	move.w	d0,-(sp)
	sub.w	camx,d0
	cmp.w	#50,d0
	bgt.s	.w1
	move.l	2(sp),d0
	sub.l	#bob_add,d0
	move.l	d0,score
	move.w	#1,scoredirty
.w1:	move.w	(sp)+,d0
	endif
	movem.l	d0-d7/a0-a4,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d0-d7/a0-a4
.x:	rts

; Haken + Seil, Dash-Spur, Schutzaura
mv_fx:
	move.l	hx,d6
	asr.l	#4,d6
	move.l	hy,d7
	asr.l	#4,d7
	; 0.95 (soleil0815): keine Aura mehr hinter dem Helden - das Glitzern des Schilds reicht
	; ---- Dash-Spur ----
	tst.w	dasht
	beq.s	.nd
	move.w	d6,d0
	move.w	d7,d1
	add.w	#20,d1
	tst.w	facing
	bne.s	.dl
	sub.w	#28,d0
	lea	bobgfx+DSPUR_L0_D,a0
	lea	bobgfx+DSPUR_L0_M,a1
	bra.s	.dd
.dl:	add.w	#28,d0
	lea	bobgfx+DSPUR_R0_D,a0
	lea	bobgfx+DSPUR_R0_M,a1
.dd:	moveq	#DSPUR_WW,d2
	moveq	#DSPUR_H,d3
	bsr	mvbob
.nd:
	; ---- Greifhaken ----
	tst.w	hookst
	beq	.nh
	add.w	#HGX,d6			; Hand
	add.w	#HGY,d7
	move.w	hookax,d4		; Ziel (fliegend: Stueck des Weges)
	move.w	hookay,d5
	cmp.w	#2,hookst
	beq.s	.hk1
	move.w	hookt,d0
	cmp.w	#8,d0
	ble.s	.hk0
	moveq	#8,d0
.hk0:	cmp.w	#3,hookst		; ins Leere: hin und zurueck
	bne.s	.hk2
	cmp.w	#4,d0
	ble.s	.hk2
	neg.w	d0
	addq.w	#8,d0
.hk2:	sub.w	d6,d4
	muls.w	d0,d4
	asr.l	#3,d4
	add.w	d6,d4
	sub.w	d7,d5
	muls.w	d0,d5
	asr.l	#3,d5
	add.w	d7,d5
.hk1:	moveq	#1,d3			; Kette: Glieder von der Hand zum Haken
.ch:	move.w	d4,d0
	sub.w	d6,d0
	muls.w	d3,d0
	divs.w	#7,d0
	add.w	d6,d0
	subq.w	#8,d0
	move.w	d5,d1
	sub.w	d7,d1
	muls.w	d3,d1
	divs.w	#7,d1
	add.w	d7,d1
	subq.w	#4,d1
	lea	bobgfx+CHAIN_0_D,a0
	lea	bobgfx+CHAIN_0_M,a1
	movem.w	d3-d7,-(sp)
	moveq	#CHAIN_WW,d2
	moveq	#CHAIN_H,d3
	bsr	mvbob
	movem.w	(sp)+,d3-d7
	addq.w	#1,d3
	cmp.w	#7,d3
	blt.s	.ch
	move.w	d4,d0			; Kralle (offen im Flug, zu im Ring); Richtung nach der Seite
	subq.w	#8,d0
	move.w	d5,d1
	subq.w	#8,d1
	cmp.w	d6,d4
	blt.s	.cl
	lea	bobgfx+CLAW_L0_D,a0
	lea	bobgfx+CLAW_L0_M,a1
	cmp.w	#2,hookst
	bne.s	.cd
	lea	bobgfx+CLAW_L1_D,a0
	lea	bobgfx+CLAW_L1_M,a1
	bra.s	.cd
.cl:	lea	bobgfx+CLAW_R0_D,a0
	lea	bobgfx+CLAW_R0_M,a1
	cmp.w	#2,hookst
	bne.s	.cd
	lea	bobgfx+CLAW_R1_D,a0
	lea	bobgfx+CLAW_R1_M,a1
.cd:	moveq	#CLAW_WW,d2
	moveq	#CLAW_H,d3
	bsr	mvbob
.nh:	rts

;-----------------------------------------------------------------------------
	section	mvbss,bss
abil:		ds.w	1
tprel:		ds.w	1		; 0.97: Bilder ohne links/rechts
tearcol:	ds.w	1		; 0.98: Riss in der Membran
havecard:	ds.w	1		; 0.99: Schluesselkarte des Labors
tearmin:	ds.w	1
tearmax:	ds.w	1
teart:		ds.w	1
xraycur:	ds.w	1
xrayt:		ds.w	1		; 0.97: Roentgenbild im Laserzaun
mvprev:		ds.w	1
mvmask:		ds.w	1
taptim:		ds.w	1
tapdir:		ds.w	1
dasht:		ds.w	1
dashcd:		ds.w	1
airdash:	ds.w	1
ball:		ds.w	1
balltr:		ds.w	1
rollacc:	ds.w	1
shcd:		ds.w	1
hookst:		ds.w	1
hookt:		ds.w	1
hookax:		ds.w	1
hookay:		ds.w	1
hpvx:		ds.w	1
hpvy:		ds.w	1
hlen:		ds.w	1
hgx:		ds.l	1
hgy:		ds.l	1
lv_gate:	ds.l	1
lv_deco:	ds.l	1
airnt:		ds.w	1
rodmask:	ds.l	1
sbxmin:		ds.w	1
sbxmax:		ds.w	1
airfm:		ds.l	1
airsm:		ds.l	1
airmn:		ds.w	1
aircl:		ds.w	1	; 0.164o: Kachelspalten der Saeule (airpiece prueft je Stueck)
aircr:		ds.w	1
airok:		ds.w	1	; 0.164n: sichtbare Luftsaeule liegt ganz in leerer Luft
airn:		ds.w	1
airlist:	ds.w	2*AIRMAX
mvbox:		ds.w	4
gdone:		ds.b	64		; 0.149: 64 statt 32 Sperren/Mechaniken je Abschnitt
mstate:		ds.w	64		; 0.131: Zustand der Mechaniken (je Eintrag)
nsolid:		ds.w	1		; 0.141: feste Kaesten in diesem Bild (solidbox_hit)
solidbx:	ds.w	4*NSOLID
updr:		ds.w	1		; 0.131: Held im Aufwind (kein kurzer Sprung)
	even
