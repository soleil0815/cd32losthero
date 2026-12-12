;=============================================================================
; THE LOST HERO - Kachel-Engine: 8-Wege-Scrolling mit gleitendem Spaltenpuffer
;
; Puffer: 24 Woerter breit (384 px), volle Levelhoehe, 4 Planes interleaved.
; Pixel (x,y) liegt bei  basis + y*STRIDE + 2*(x>>4)  -  der Zeiger "gleitet"
; beim Scrollen nach rechts weiter, neue Kachelspalten werden am Rand gezeichnet.
;=============================================================================

BLTSIZV	equ	$05c
BLTSIZH	equ	$05e
F_SOLID	equ	1
F_ONEWAY equ	2
F_BREAK	equ	4
WINCOLS	equ	24
NPEND	equ	128		; 0.126: Raetsel (Strahl, Tore) setzen viele Kacheln auf einmal

;-----------------------------------------------------------------------------
; Vordergrund-Spalte zeichnen: a1 = Pufferbasis, d0 = Kachelspalte
draw_fg_column:
	movem.l	d0-d7/a0-a3,-(sp)
	move.w	d0,d5
	ext.l	d5
	add.l	d5,d5
	add.l	a1,d5			; d5 = Ziel Zeile 0
	tst.w	d0
	bmi.s	.clearall
	cmp.w	v_tw,d0
	bge.s	.clearall
	lea	colbank,a0		; 0.118: Kachelbank der Spalte (bis 4 x 256 Kacheln, Adressen in tiletab)
	moveq	#0,d1
	move.b	(a0,d0.w),d1
	lsl.w	#8,d1
	lsl.w	#2,d1
	lea	tiletab,a0
	add.w	d1,a0
	lea	fgmap,a2
	add.w	d0,a2			; Spalte in der Karte
	move.w	drow0,d7		; erste Zeile
	move.w	d7,d2
	mulu.w	v_tw,d2
	add.l	d2,a2
	moveq	#0,d6			; Laenge leerer Lauf
.row:	moveq	#0,d1
	move.b	(a2),d1
	bne.s	.tile
	addq.w	#1,d6			; leer: Lauf verlaengern
	bra.s	.nxt
.tile:	bsr	.flush
	; Kachel kopieren
	bsr	waitblit
	move.l	#$09f00000,BLTCON0(a6)
	move.l	#-1,BLTAFWM(a6)
	clr.w	BLTAMOD(a6)
	move.w	#RBW-2,BLTDMOD(a6)
	lsl.w	#2,d1
	move.l	(a0,d1.w),BLTAPT(a6)	; 0.118: Adresse aus der Banktabelle
	move.w	d7,d2
	mulu.w	#16*STRIDE,d2
	add.l	d5,d2
	move.l	d2,BLTDPT(a6)
	move.w	#64,BLTSIZV(a6)
	move.w	#1,BLTSIZH(a6)
.nxt:	add.w	v_tw,a2		; naechste Kartenzeile (Breite je Level)
	addq.w	#1,d7
	cmp.w	drow1,d7
	ble.s	.row
	bsr.s	.flush
	movem.l	(sp)+,d0-d7/a0-a3
	rts
; leeren Lauf (d6 Kacheln, endend vor Zeile d7) loeschen
.flush:	tst.w	d6
	beq.s	.f0
	bsr	waitblit
	move.l	#$01000000,BLTCON0(a6)
	move.w	#RBW-2,BLTDMOD(a6)
	move.w	d7,d2
	sub.w	d6,d2
	mulu.w	#16*STRIDE,d2
	add.l	d5,d2
	move.l	d2,BLTDPT(a6)
	move.w	d6,d2
	lsl.w	#6,d2			; Kacheln * 64 Zeilen
	move.w	d2,BLTSIZV(a6)
	move.w	#1,BLTSIZH(a6)
	moveq	#0,d6
.f0:	rts
.clearall:
	bsr	waitblit
	move.l	#$01000000,BLTCON0(a6)
	move.w	#RBW-2,BLTDMOD(a6)
	move.w	drow0,d2
	mulu.w	#16*STRIDE,d2
	add.l	d5,d2
	move.l	d2,BLTDPT(a6)
	move.w	drow1,d2
	sub.w	drow0,d2
	addq.w	#1,d2
	lsl.w	#6,d2
	move.w	d2,BLTSIZV(a6)
	move.w	#1,BLTSIZH(a6)
	movem.l	(sp)+,d0-d7/a0-a3
	rts

;-----------------------------------------------------------------------------
; Hintergrund-Spalte zeichnen: d0 = Kachelspalte
draw_bg_column:
	movem.l	d0-d7/a0-a3,-(sp)
	move.w	d0,d5
	ext.l	d5
	add.l	d5,d5
	add.l	#pf2buf+512,d5
	tst.w	d0
	bmi.s	.clearall
	cmp.w	v_bgwt,d0
	bge.s	.clearall
	lea	bgmap,a2
	add.w	d0,a2
	add.w	d0,a2
	move.w	drow0,d7
	move.w	d7,d2
	mulu.w	v_bgw2,d2
	add.l	d2,a2
	moveq	#0,d6
.row:	moveq	#0,d1
	move.w	(a2),d1
	bne.s	.tile
	addq.w	#1,d6
	bra.s	.nxt
.tile:	bsr	.flush
	bsr	waitblit
	move.l	#$09f00000,BLTCON0(a6)
	move.l	#-1,BLTAFWM(a6)
	clr.w	BLTAMOD(a6)
	move.w	#RBW-2,BLTDMOD(a6)
	lsl.l	#7,d1
	add.l	#bgtiles,d1
	move.l	d1,BLTAPT(a6)
	move.w	d7,d2
	mulu.w	#16*STRIDE,d2
	add.l	d5,d2
	move.l	d2,BLTDPT(a6)
	move.w	#64,BLTSIZV(a6)
	move.w	#1,BLTSIZH(a6)
.nxt:	add.w	v_bgw2,a2
	addq.w	#1,d7
	cmp.w	drow1,d7
	ble.s	.row
	bsr.s	.flush
	movem.l	(sp)+,d0-d7/a0-a3
	rts
.flush:	tst.w	d6
	beq.s	.f0
	bsr	waitblit
	move.l	#$01000000,BLTCON0(a6)
	move.w	#RBW-2,BLTDMOD(a6)
	move.w	d7,d2
	sub.w	d6,d2
	mulu.w	#16*STRIDE,d2
	add.l	d5,d2
	move.l	d2,BLTDPT(a6)
	move.w	d6,d2
	lsl.w	#6,d2
	move.w	d2,BLTSIZV(a6)
	move.w	#1,BLTSIZH(a6)
	moveq	#0,d6
.f0:	rts
.clearall:
	bsr	waitblit
	move.l	#$01000000,BLTCON0(a6)
	move.w	#RBW-2,BLTDMOD(a6)
	move.w	drow0,d2
	mulu.w	#16*STRIDE,d2
	add.l	d5,d2
	move.l	d2,BLTDPT(a6)
	move.w	drow1,d2
	sub.w	drow0,d2
	addq.w	#1,d2
	lsl.w	#6,d2
	move.w	d2,BLTSIZV(a6)
	move.w	#1,BLTSIZH(a6)
	movem.l	(sp)+,d0-d7/a0-a3
	rts

;-----------------------------------------------------------------------------
; Fenster aktualisieren. a1 = Puffer, a2 = Zeiger auf Fensteranfang (Wort),
; d0 = benoetigter linker Rand, a3 = Zeichenroutine
sync_window:
	move.w	(a2),d1			; bisheriger linker Rand
	move.w	d0,d2
	sub.w	d1,d2			; Verschiebung in Spalten
	beq.s	.done
	cmp.w	#4,d2
	bgt.s	.full
	cmp.w	#-4,d2
	blt.s	.full
	tst.w	d2
	bmi.s	.left
	; nach rechts: neue Spalten am rechten Rand
	move.w	d1,d3
	add.w	#WINCOLS,d3		; erste neue Spalte
	subq.w	#1,d2
.r:	move.w	d3,d0
	jsr	(a3)
	addq.w	#1,d3
	dbf	d2,.r
	move.w	d3,d1
	sub.w	#WINCOLS,d1
	move.w	d1,(a2)
	rts
.left:	neg.w	d2			; nach links: neue Spalten links
	move.w	d1,d3
	subq.w	#1,d3
	subq.w	#1,d2
.l:	move.w	d3,d0
	jsr	(a3)
	subq.w	#1,d3
	dbf	d2,.l
	addq.w	#1,d3
	move.w	d3,(a2)
	rts
.full:
	ifd	PROF3
	ifnd	PROF4
	add.w	#142,profmx+6
	endif
	endif
	move.w	d0,(a2)			; alles neu zeichnen
	move.w	d0,d3
	moveq	#WINCOLS-1,d2
.a:	move.w	d3,d0
	jsr	(a3)
	addq.w	#1,d3
	dbf	d2,.a
.done:	rts

; Bereich nachfuehren: a1 = Puffer, a2 = Zeiger Fensteranfang, a3 = Zeichenroutine,
; a4 = Zeiger auf gueltige Zeilen (von, bis), d0 = linker Rand, d4/d5 = benoetigte Zeilen, d6 = letzte Zeile
; Gezeichnet werden nur die Kachelzeilen rund um den Bildausschnitt - spart den Grossteil der Blitterzeit.
sync_area:
	tst.w	d4
	bpl.s	.t1
	moveq	#0,d4
.t1:	cmp.w	d6,d5
	ble.s	.t2
	move.w	d6,d5
.t2:	move.w	(a4),d1
	move.w	2(a4),d2
	cmp.w	d2,d4
	bgt.s	.reset
	cmp.w	d1,d5
	blt.s	.reset
	move.w	d1,d3
	sub.w	d4,d3
	cmp.w	#4,d3
	bgt.s	.reset
	move.w	d5,d3
	sub.w	d2,d3
	cmp.w	#4,d3
	ble.s	.horiz
.reset:
	addq.w	#1,syncrst		; 0.164u: gestempelter Laserzaun in diesem Puffer ist weg (lz_stamp)
	ifd	PROF3
	ifnd	PROF4
	add.w	#142,profmx+6
	endif
	endif
	move.w	d4,(a4)			; weit gesprungen: Ausschnitt neu aufbauen
	move.w	d5,2(a4)
	move.w	#-999,(a2)
.horiz:	move.w	(a4),drow0
	move.w	2(a4),drow1
	movem.l	d4-d5,-(sp)
	bsr	sync_window
	movem.l	(sp)+,d4-d5
.up:	move.w	(a4),d1			; nach oben erweitern
	cmp.w	d4,d1
	ble.s	.dn
	subq.w	#1,d1
	move.w	d1,(a4)
	bsr.s	.rowdraw
	bra.s	.up
.dn:	move.w	2(a4),d1		; nach unten erweitern
	cmp.w	d5,d1
	bge.s	.shr
	addq.w	#1,d1
	move.w	d1,2(a4)
	bsr.s	.rowdraw
	bra.s	.dn
.shr:	move.w	d4,d1			; weit Entferntes vergessen
	subq.w	#3,d1
	cmp.w	(a4),d1
	ble.s	.s1
	move.w	d1,(a4)
.s1:	move.w	d5,d1
	addq.w	#3,d1
	cmp.w	2(a4),d1
	bge.s	.s2
	move.w	d1,2(a4)
.s2:	rts
.rowdraw:				; Zeile d1 in allen Fensterspalten zeichnen
	move.w	d1,drow0
	move.w	d1,drow1
	move.w	(a2),d3
	moveq	#WINCOLS-1,d2
.rd:	move.w	d3,d0
	jsr	(a3)
	addq.w	#1,d3
	dbf	d2,.rd
	rts

; benoetigter Vordergrund-Ausschnitt -> d0, d4, d5, d6
fgneed:	move.w	camx,d0
	asr.w	#4,d0
	subq.w	#1,d0
	move.w	camy,d4
	asr.w	#4,d4
	subq.w	#2,d4
	move.w	camy,d5
	add.w	#GH+15,d5
	asr.w	#4,d5
	addq.w	#2,d5
	move.w	v_th,d6
	subq.w	#1,d6
	rts

; Vordergrund (unsichtbarer Puffer) und Hintergrund nachfuehren
sync_tiles:
	bsr.s	fgneed
	move.l	backbuf,a1
	move.w	bufidx,d1
	lea	fgwin,a2
	lea	fgrows,a4
	add.w	d1,d1
	add.w	d1,a2
	add.w	d1,d1
	add.w	d1,a4
	lea	draw_fg_column(pc),a3
	bsr	sync_area
	; grosser Kamerasprung (Wiederbeleben, Neustart): sichtbaren Puffer
	; ebenfalls sofort nachziehen, seine BOB-Sicherungen verwerfen
	bsr.s	fgneed
	lea	fgwin,a2
	lea	fgrows,a4
	move.w	bufidx,d1
	eor.w	#1,d1
	add.w	d1,d1
	add.w	d1,a2
	move.w	(a2),d2
	sub.w	d0,d2
	bpl.s	.fp
	neg.w	d2
.fp:	cmp.w	#1,d2
	ble.s	.fok
	ifd	PROF3
	ifnd	PROF4
	add.w	#142,profmx+8
	endif
	endif
	lea	nrests,a1
	clr.w	(a1,d1.w)		; Sicherungen des sichtbaren Puffers ungueltig
	add.w	d1,d1
	add.w	d1,a4
	move.l	frontbuf,a1
	lea	draw_fg_column(pc),a3
	bsr	sync_area
.fok:
	; ausstehende zerstoerte Kacheln in diesem Puffer loeschen
	lea	pending,a2
	moveq	#NPEND-1,d7
	moveq	#1,d6
	move.w	bufidx,d1
	lsl.w	d1,d6			; Bit fuer diesen Puffer
.p:	move.w	(a2),d2			; Bits
	and.w	d6,d2
	beq.s	.pn
	eor.w	d2,(a2)
	move.w	2(a2),d0		; Spalte
	move.w	4(a2),d1		; Zeile
	lea	fgwin,a1		; 0.126: nur Spalten im Fenster dieses Puffers (der Rest kommt beim Scrollen aus der Karte)
	move.w	bufidx,d2
	add.w	d2,d2
	move.w	(a1,d2.w),d2
	cmp.w	d2,d0
	blt.s	.pn
	add.w	#WINCOLS,d2
	cmp.w	d2,d0
	bge.s	.pn
	move.l	backbuf,a1
	bsr	redraw_tile		; 0.126: Kachel aus der Karte neu zeichnen (leer = loeschen)
.pn:	addq.l	#6,a2
	dbf	d7,.p
	; Hintergrund
	move.w	camx,d0
	asr.w	#5,d0			; halbe Geschwindigkeit, /16
	subq.w	#1,d0
	move.w	camy,d4
	asr.w	#5,d4
	subq.w	#1,d4
	move.w	camy,d5
	asr.w	#1,d5
	add.w	#GH+15,d5
	asr.w	#4,d5
	addq.w	#1,d5
	move.w	v_bght,d6
	subq.w	#1,d6
	lea	pf2buf+512,a1
	lea	bgwin,a2
	lea	bgrows,a4
	lea	draw_bg_column(pc),a3
	bra	sync_area

; eine Kachel loeschen: a1 = Puffer, d0 = Spalte, d1 = Zeile
; 0.126: Kachel d0/d1 aus der Karte in Puffer a1 zeichnen (Wert 0: loeschen)
redraw_tile:
	movem.l	d0-d3/a0,-(sp)
	move.w	d1,d2
	mulu.w	v_tw,d2
	moveq	#0,d3
	move.w	d0,d3
	add.l	d3,d2
	lea	fgmap,a0
	moveq	#0,d3
	move.b	(a0,d2.l),d3
	bne.s	.t
	movem.l	(sp)+,d0-d3/a0
	bra.s	clear_tile
.t:	lea	colbank,a0
	moveq	#0,d2
	move.b	(a0,d0.w),d2
	lsl.w	#8,d2
	lsl.w	#2,d2
	lea	tiletab,a0
	add.w	d2,a0
	lsl.w	#2,d3
	bsr	waitblit
	move.l	#$09f00000,BLTCON0(a6)
	move.l	#-1,BLTAFWM(a6)
	clr.w	BLTAMOD(a6)
	move.w	#RBW-2,BLTDMOD(a6)
	move.l	(a0,d3.w),BLTAPT(a6)
	ext.l	d0
	add.l	d0,d0
	mulu.w	#16*STRIDE,d1
	add.l	d1,d0
	add.l	a1,d0
	move.l	d0,BLTDPT(a6)
	move.w	#64,BLTSIZV(a6)
	move.w	#1,BLTSIZH(a6)
	movem.l	(sp)+,d0-d3/a0
	rts

clear_tile:
	bsr	waitblit
	ext.l	d0
	add.l	d0,d0
	mulu.w	#16*STRIDE,d1
	add.l	d1,d0
	add.l	a1,d0
	move.l	#$01000000,BLTCON0(a6)
	move.w	#RBW-2,BLTDMOD(a6)
	move.l	d0,BLTDPT(a6)
	move.w	#64,BLTSIZV(a6)
	move.w	#1,BLTSIZH(a6)
	rts

;-----------------------------------------------------------------------------
; Level-Karte zuruecksetzen und komplettes Neuzeichnen erzwingen
reset_tiles:
	lea	fgmap_orig,a0
	lea	fgmap,a1
	move.w	#MAXTW*MAXTH/4-1,d0
.c:	move.l	(a0)+,(a1)+
	dbf	d0,.c
	move.w	#-999,fgwin
	move.w	#-999,fgwin+2
	move.w	#-999,bgwin
	move.l	#$ff00ff00,fgrows	; gueltige Zeilen: keine
	move.l	#$ff00ff00,fgrows+4
	move.l	#$ff00ff00,bgrows
	lea	pending,a0
	move.w	#NPEND*3-1,d0
.p:	clr.w	(a0)+
	dbf	d0,.p
	rts

;-----------------------------------------------------------------------------
; Kachel-Flags: d0 = x, d1 = y (Pixel) -> d3 = Flags (0 ausserhalb oben/unten,
; F_SOLID links/rechts ausserhalb)
tileflags:
	moveq	#0,d3
	tst.w	d1
	bmi.s	.out
	cmp.w	v_lh,d1
	bge.s	.out
	moveq	#F_SOLID,d3
	tst.w	d0
	bmi.s	.out
	cmp.w	v_lw,d0
	bge.s	.out
	move.w	d1,d2
	lsr.w	#4,d2
	mulu.w	v_tw,d2
	move.w	d0,d3
	lsr.w	#4,d3
	add.w	d3,d2
	lea	colbank,a0		; 0.118: Flags je Bank (fgflags = 4 x 256); d2 bleibt der Kartenindex
	move.b	(a0,d3.w),d3
	lsl.w	#8,d3
	lea	fgmap,a0
	move.b	(a0,d2.w),d3
	lea	fgflags,a0
	move.b	(a0,d3.w),d3
.out:	rts

; fest? (Wand/Decke) -> Z=0 wenn fest
solid:
	bsr.s	tileflags
	and.b	#F_SOLID,d3
	rts

; begehbar? (fest oder Einweg-Plattform) -> Z=0 wenn ja, d3 = Flags
landable:
	bsr.s	tileflags
	move.b	d3,d2
	and.b	#F_SOLID|F_ONEWAY,d2
	rts

;-----------------------------------------------------------------------------
; Schuss trifft Kachel: d0 = x, d1 = y -> Z=0 wenn Schuss endet
bullet_tile:
	bsr.s	tileflags
	btst	#2,d3			; F_BREAK
	beq.s	.s
	tst.w	skyfly			; 0.115 Sky Raid: soleil0815s Sperre bricht in Stufen (heil, Risse, zerbrochen)
	beq.s	.nsb
	bsr	sky_bar
	beq.s	.nsb
	moveq	#1,d3			; Schuss endet, Sperre haelt noch
	rts
.nsb:
	btst	#6,d3			; 0.100: rissige Geheimwand - broeckelt, bricht beim 4. Treffer
	beq.s	.nc
	movem.l	d0-d3/a0,-(sp)
	cmp.w	#10,level		; 0.149 (soleil0815: "Geheimwaende in 7-x im Technik-Stil"): Metallsplitter und
	blt.s	.cr0			; Panzer-Klonk statt Steinchen und Steinschlag
	move.b	#1,debkind
	bsr	spawn_debris
	clr.b	debkind
	move.w	#1,sndclink
	bra.s	.cr1
.cr0:	bsr	spawn_debris		; Steinchen fliegen
	move.w	#1,sndstone		; 0.123: Steinschlag statt Metall-Pling
.cr1:	lsr.w	#4,d0
	move.w	d0,d2			; 0.164f (soleil0815: "Waende zerschiessen nur noch direkt davor"): eine dicke Wand ist
	sub.w	crackx,d2		; 2 Spalten breit - Treffer in der Nachbarspalte zaehlen mit (vorher fing der Zaehler
	bpl.s	.cra			; dann von vorn an; aus der Ferne trafen Pod, Satelliten und Wellenschuss mal die
	neg.w	d2			; eine, mal die andere Spalte - die Wand brach nie)
.cra:	cmp.w	#1,d2
	bls.s	.c1
	move.w	d0,crackx
	clr.w	crackn
.c1:	addq.w	#1,crackn
	cmp.w	#4,crackn
	blt.s	.c2
	addq.w	#1,d0			; 0.101: Wand faellt - der Geheimraum dahinter oeffnet sich sofort
	move.w	d0,secbrk		; (Spalte + 1, update_events)
	move.w	#1,brkrock		; 0.107: bricht als Felsbrocken (keine Feuer-Explosion je Kachel)
	move.w	#1,crkpair		; 0.149: dicke Wand (2 breit) faellt als Ganzes
	movem.l	(sp)+,d0-d3/a0
	bra.s	.np
.c2:	movem.l	(sp)+,d0-d3/a0
	moveq	#1,d3			; Schuss endet, Wand haelt noch
	rts
.nc:	btst	#4,d3			; 0.87: Kiste - helles, leises "Pling"
	beq.s	.np
	move.w	#1,sndping
.np:	movem.l	d0-d7/a0-a3,-(sp)
	lsr.w	#4,d0
	lsr.w	#4,d1
	bsr	break_tile
	tst.w	crkpair			; 0.149 (soleil0815: "Geheimwaende dicker"): Nachbarspalten derselben rissigen Wand
	beq.s	.np2			; brechen mit (sonst blieb die zweite Spalte stehen und versperrte den Raum)
	clr.w	crkpair
	movem.l	(sp),d0-d1
	lsr.w	#4,d0
	lsr.w	#4,d1
	subq.w	#1,d0
	bsr.s	crk_col
	addq.w	#2,d0
	bsr.s	crk_col
.np2:	movem.l	(sp)+,d0-d7/a0-a3
	moveq	#1,d3
	rts
.s:	and.b	#F_SOLID,d3
	rts

; 0.149: Spalte d0 (Zeile d1) ist rissige Wand? -> ganze Spalte brechen (wie Felsbruch). Erhaelt d0/d1.
crk_col:
	tst.w	d0
	bmi.s	.x
	movem.l	d0-d7/a0-a3,-(sp)
	movem.w	d0-d1,-(sp)
	lsl.w	#4,d0
	addq.w	#8,d0
	lsl.w	#4,d1
	addq.w	#8,d1
	bsr	tileflags		; Merkmale nach Kachelbank der Spalte
	movem.w	(sp)+,d0-d1
	btst	#6,d3
	beq.s	.n
	move.w	#1,brkrock
	bsr	break_tile
.n:	movem.l	(sp)+,d0-d7/a0-a3
.x:	rts

; wie bullet_tile, trifft aber auch Kisten/Kristall knapp unter der Flugbahn (Kisten am Boden)
bullet_tile2:
	bsr	solidbox_hit		; 0.141: Stampfer sind fest (Schuss prallt ab)
	bne.s	.x
	movem.w	d0-d1,-(sp)
	bsr	bullet_tile
	movem.w	(sp)+,d0-d1		; movem laesst die Flags stehen
	bne.s	.x
	add.w	#12,d1
	movem.w	d0-d1,-(sp)
	bsr	tileflags
	movem.w	(sp)+,d0-d1
	btst	#2,d3			; F_BREAK darunter?
	beq.s	.n
	bra	bullet_tile
.n:	moveq	#0,d3
.x:	rts

; ist Kachel (d0 Spalte, d1 Zeile) eine Kristallwand? -> Z=0 wenn ja
isbreak:
	move.w	d1,d2
	mulu.w	v_tw,d2
	add.w	d0,d2
	lea	colbank,a0		; 0.149: Merkmale je Kachelbank der Spalte (wie tileflags) - vorher Bank 0 fuer alle,
	moveq	#0,d3			; eine Wand auf Bank 1-3 brach dadurch nicht ganz
	move.b	(a0,d0.w),d3
	lsl.w	#8,d3
	lea	fgmap,a0
	move.b	(a0,d2.w),d3
	lea	fgflags,a0
	move.b	(a0,d3.w),d3
	and.b	#F_BREAK,d3
	rts

; ganze Kristallwand (senkrechte Reihe) zerstoeren: d0 = Spalte, d1 = Zeile
break_tile:
	clr.w	brkcnt			; 0.98: stand hinter "bra .up" und lief nie - jede zweite Kiste ging ohne
	move.w	d1,d5			; Explosion weg (soleil0815: "manche Kisten explodieren nicht")
.up:	tst.w	d5			; nach oben bis zum Anfang der Wand
	beq.s	.dn
	move.w	d5,d1
	subq.w	#1,d1
	bsr.s	isbreak
	beq.s	.dn
	subq.w	#1,d5
	bra.s	.up
.dn:	cmp.w	v_th,d5			; nach unten alle Teile entfernen
	bge.s	.done
	move.w	d5,d1
	bsr.s	isbreak
	beq.s	.done
	move.w	d5,d1
	bsr	break_one
	addq.w	#1,brkcnt
	tst.w	brkrock			; 0.107 (soleil0815: "zerbroeselt in viereckige Kloetzchen"): Felswand bricht
	beq.s	.nrk			; auf einen Schlag - je Kachel unregelmaessige Brocken und Staub, kurzes Beben
	movem.w	d0/d5,-(sp)
	cmp.w	#10,level		; 0.149: 7-x Technikwand - Metallsplitter und Funken
	blt.s	.rk0
	move.b	#1,debkind
.rk0:	lsl.w	#4,d0
	addq.w	#4,d0
	move.w	d5,d1
	lsl.w	#4,d1
	addq.w	#4,d1
	bsr	spawn_debris
	addq.w	#6,d1
	bsr	spawn_debris
	subq.w	#8,d0
	bsr	spawn_debris
	tst.b	debkind
	beq.s	.rk1
	bsr	spawn_sexpl		; Funkenschlag
	clr.b	debkind
.rk1:	movem.w	(sp)+,d0/d5
	bra.s	.nex
.nrk:	btst	#0,brkcnt+1		; nur jede zweite Kachel explodiert (Blitterzeit)
	beq.s	.nex
	movem.w	d0/d5,-(sp)
	move.w	d0,d1
	lsl.w	#4,d0
	sub.w	#8,d0
	move.w	d5,d1
	lsl.w	#4,d1
	sub.w	#8,d1
	bsr	spawn_expl
	movem.w	(sp)+,d0/d5
.nex:	addq.w	#1,d5
	bra.s	.dn
.done:	tst.w	brkrock
	beq.s	.dn2
	clr.w	brkrock
	move.w	#6,shake
	move.w	#2,sndstone		; 0.123: Fels zerspringt (statt Panzer-Klonk)
.dn2:	moveq	#50,d0
	bra	add_score
; 0.115: Sperre in Sky Raid (Kacheln 1-4 heil, 5-8 Risse, 9-12 zerbrochen - feste Nummern aus tiles2.py).
; d0/d1 = Treffer in Pixeln. Je Stufe 5 Treffer (bei Dauerfeuer gut eine halbe Sekunde), dann werden alle Sperrkacheln in dieser und den Nachbarspalten
; eine Stufe weitergeschaltet. Stufe 2 bricht beim naechsten Treffer wie bisher (bullet_tile). Z=0: Treffer verbraucht.
SBHITS	equ	5
sky_bar:
	movem.l	d0-d7/a0,-(sp)
	lsr.w	#4,d0
	lsr.w	#4,d1
	move.w	d1,d2
	mulu.w	v_tw,d2
	add.w	d0,d2
	lea	fgmap,a0
	moveq	#0,d3
	move.b	(a0,d2.w),d3
	subq.w	#1,d3
	cmp.w	#7,d3			; nur Stufe 0 und 1 (Kachel 1..8)
	bhi	.no
	movem.w	d0-d1,-(sp)
	lsl.w	#4,d0
	addq.w	#4,d0
	lsl.w	#4,d1
	addq.w	#6,d1
	bsr	spawn_debris		; Splitter bei jedem Treffer
	movem.w	(sp)+,d0-d1
	move.w	#1,sndping
	move.w	d0,d4
	lsr.w	#1,d4
	cmp.w	sbcol,d4		; neue Sperre: Zaehler von vorn
	beq.s	.same
	move.w	d4,sbcol
	clr.w	sbhit
.same:	addq.w	#1,sbhit
	cmp.w	#SBHITS,sbhit
	blt	.yes
	clr.w	sbhit
	move.w	d0,d6			; Spalten d0-1 .. d0+1
	subq.w	#1,d6
	moveq	#2,d7
.col:	move.w	d1,d5			; nach oben bis zum Anfang der Sperre
.up:	tst.w	d5
	beq.s	.dn0
	move.w	d5,d2
	subq.w	#1,d2
	bsr.s	.isb
	bne.s	.dn0
	subq.w	#1,d5
	bra.s	.up
.dn0:	move.w	d5,d2			; nach unten weiterschalten
	bsr.s	.isb
	bne.s	.ncol
	addq.b	#4,(a0,d3.w)
	move.l	a0,-(sp)		; fuer beide Puffer vormerken
	lea	pending,a0
	moveq	#NPEND-1,d2
.pf:	tst.w	(a0)
	beq.s	.pok
	addq.l	#6,a0
	dbf	d2,.pf
	bra.s	.pnx
.pok:	move.w	#3,(a0)
	move.w	d6,2(a0)
	move.w	d5,4(a0)
.pnx:	move.l	(sp)+,a0
	addq.w	#1,d5
	cmp.w	v_th,d5
	blt.s	.dn0
.ncol:	addq.w	#1,d6
	dbf	d7,.col
	move.w	#2,sndclink		; tiefer Schlag: die Sperre gibt nach
	move.w	#3,shake
	moveq	#20,d0
	bsr	add_score
.yes:	movem.l	(sp)+,d0-d7/a0
	andi.b	#$fb,ccr		; Z=0 (movem laesst die Flags stehen)
	rts
.no:	movem.l	(sp)+,d0-d7/a0
	ori.b	#4,ccr			; Z=1, d3 = Kachelflags unveraendert
	rts
; Kachel Spalte d6, Zeile d2 eine Sperrkachel der Stufe 0/1? -> Z=1 ja, d3 = Index in fgmap, a0 = fgmap
.isb:	tst.w	d6
	bmi.s	.inb
	cmp.w	v_tw,d6
	bge.s	.inb
	move.w	d2,d3
	mulu.w	v_tw,d3
	add.w	d6,d3
	lea	fgmap,a0
	moveq	#0,d4
	move.b	(a0,d3.w),d4
	subq.w	#1,d4
	cmp.w	#7,d4
	bhi.s	.inb
	moveq	#0,d4			; Z=1
	rts
.inb:	moveq	#1,d4			; Z=0
	rts

; Kachel (d0 Spalte, d1 Zeile) entfernen, ohne Bonus
remove_tile:
	move.w	d1,d2
	mulu.w	v_tw,d2
	add.w	d0,d2
	lea	fgmap,a0
	clr.b	(a0,d2.w)
	lea	pending,a0
	moveq	#NPEND-1,d2
.f:	tst.w	(a0)
	beq.s	.ok
	addq.l	#6,a0
	dbf	d2,.f
	rts
.ok:	move.w	#3,(a0)
	move.w	d0,2(a0)
	move.w	d1,4(a0)
	rts
break_one:
; eine Kachel leeren und fuer beide Puffer vormerken
.one:	move.w	d1,d2
	mulu.w	v_tw,d2
	add.w	d0,d2
	lea	fgmap,a0
	moveq	#0,d3
	move.b	(a0,d2.w),d3
	lea	fgflags,a1
	btst	#4,(a1,d3.w)		; Bonuskiste? (0.72: jede gibt ein Extra)
	beq.s	.nbo
	bsr	drop_bonus
.nbo:	clr.b	(a0,d2.w)
	lea	pending,a0
	moveq	#NPEND-1,d2
.f:	tst.w	(a0)
	beq.s	.ok
	addq.l	#6,a0
	dbf	d2,.f
	rts
.ok:	move.w	#3,(a0)
	move.w	d0,2(a0)
	move.w	d1,4(a0)
	rts

	section	tilevars,bss
fgwin:		ds.w	2
bgwin:		ds.w	1
pending:	ds.w	NPEND*3
brkcnt:		ds.w	1
brkrock:	ds.w	1		; 0.107: gerade bricht eine rissige Felswand
sbcol:		ds.w	1		; 0.115: Sperre in Sky Raid - zuletzt getroffene Spaltengruppe
sbhit:		ds.w	1		; 0.115: Treffer auf der aktuellen Stufe
crackx:		ds.w	1		; 0.100: zuletzt getroffene Geheimwand (Spalte)
crkpair:	ds.w	1		; 0.149: Bruch einer Technikwand - Nachbarspalten mitnehmen
crackn:		ds.w	1
secbrk:		ds.w	1		; 0.101: gerade gefallene Geheimwand (Spalte + 1)
fgmap:		ds.b	MAXTW*MAXTH
fgrows:		ds.w	4
bgrows:		ds.w	2
drow0:		ds.w	1
drow1:		ds.w	1

	section	tiledata,bss
fgmap_orig:	ds.b	MAXTW*MAXTH
fgflags:	ds.b	1024		; 0.118: 4 Banken
colbank:	ds.b	MAXTW		; 0.118: Bank je Kartenspalte
tiletab:	ds.l	1024		; 0.118: Kacheladressen je Bank (beim Laden umgerechnet: Bereich im oberen Byte)
bgmap:		ds.b	MAXBGW*MAXBGH*2

	; 0.109 (Workbench ohne Zusatz-RAM): je Puffer ein eigener Block - das System muss keine 700 KB am Stueck finden
	section	tilechipbss,bss_c
fgtiles:	ds.b	32768
bgtiles:	ds.b	BGTILES_SIZE
	section	pf1achip,bss_c
pf1a:		ds.b	PF1SIZE
	section	pf1bchip,bss_c
pf1b:		ds.b	PF1SIZE
	section	pf2chip,bss_c
pf2buf:		ds.b	PF2SIZE

	section	code,code
