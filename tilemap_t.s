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
NPEND	equ	16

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
	cmp.w	#TW,d0
	bge.s	.clearall
	lea	fgmap,a2
	add.w	d0,a2			; Spalte in der Karte
	moveq	#0,d7			; Zeile
	moveq	#0,d6			; Laenge leerer Lauf
.row:	moveq	#0,d1
	move.b	(a2),d1
.tile:
	; Kachel kopieren
	bsr	waitblit
	move.l	#$09f00000,BLTCON0(a6)
	move.l	#-1,BLTAFWM(a6)
	clr.w	BLTAMOD(a6)
	move.w	#RBW-2,BLTDMOD(a6)
	lsl.l	#7,d1
	add.l	#fgtiles,d1
	move.l	d1,BLTAPT(a6)
	move.w	d7,d2
	mulu.w	#16*STRIDE,d2
	add.l	d5,d2
	move.l	d2,BLTDPT(a6)
	move.w	#(64<<6)|1,BLTSIZE(a6)
.nxt:	lea	TW(a2),a2
	addq.w	#1,d7
	cmp.w	#TH,d7
	blt.s	.row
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
	move.l	d5,BLTDPT(a6)
	move.w	#1,BLTSIZE(a6)		; 1024 Zeilen
	bsr	waitblit
	move.w	#1,BLTSIZE(a6)
	bsr	waitblit
	move.w	#1,BLTSIZE(a6)
	bsr	waitblit
	move.w	#1,BLTSIZE(a6)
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
	cmp.w	#BGW_T,d0
	bge.s	.clearall
	lea	bgmap,a2
	add.w	d0,a2
	add.w	d0,a2
	moveq	#0,d7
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
	move.w	#(64<<6)|1,BLTSIZE(a6)
.nxt:	lea	BGW_T*2(a2),a2
	addq.w	#1,d7
	cmp.w	#BGH_T,d7
	blt.s	.row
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
	move.l	d5,BLTDPT(a6)
	move.w	#BGH_T*16*4,BLTSIZV(a6)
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
.full:	move.w	d0,(a2)			; alles neu zeichnen
	move.w	d0,d3
	moveq	#WINCOLS-1,d2
.a:	move.w	d3,d0
	jsr	(a3)
	addq.w	#1,d3
	dbf	d2,.a
.done:	rts

; Vordergrund (unsichtbarer Puffer) und Hintergrund nachfuehren
sync_tiles:
	move.w	camx,d0
	asr.w	#4,d0
	subq.w	#1,d0
	move.l	backbuf,a1
	lea	fgwin,a2
	move.w	bufidx,d1
	add.w	d1,d1
	add.w	d1,a2
	lea	draw_fg_column(pc),a3
	bsr	sync_window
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
	move.l	backbuf,a1
	bsr	clear_tile
.pn:	addq.l	#6,a2
	dbf	d7,.p
	; Hintergrund
	move.w	camx,d0
	asr.w	#5,d0			; halbe Geschwindigkeit, /16
	subq.w	#1,d0
	lea	pf2buf+512,a1
	lea	bgwin,a2
	rts

; eine Kachel loeschen: a1 = Puffer, d0 = Spalte, d1 = Zeile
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
	move.w	#(64<<6)|1,BLTSIZE(a6)
	rts

;-----------------------------------------------------------------------------
; Level-Karte zuruecksetzen und komplettes Neuzeichnen erzwingen
reset_tiles:
	lea	fgmap_orig,a0
	lea	fgmap,a1
	move.w	#TW*TH/4-1,d0
.c:	move.l	(a0)+,(a1)+
	dbf	d0,.c
	move.w	#-999,fgwin
	move.w	#-999,fgwin+2
	move.w	#-999,bgwin
	lea	pending,a0
	moveq	#NPEND*3-1,d0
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
	cmp.w	#LH,d1
	bge.s	.out
	moveq	#F_SOLID,d3
	tst.w	d0
	bmi.s	.out
	cmp.w	#LW,d0
	bge.s	.out
	move.w	d1,d2
	lsr.w	#4,d2
	mulu.w	#TW,d2
	move.w	d0,d3
	lsr.w	#4,d3
	add.w	d3,d2
	lea	fgmap,a0
	moveq	#0,d3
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
	movem.l	d0-d7/a0-a3,-(sp)
	lsr.w	#4,d0
	lsr.w	#4,d1
	bsr	break_tile
	movem.l	(sp)+,d0-d7/a0-a3
	moveq	#1,d3
	rts
.s:	and.b	#F_SOLID,d3
	rts

; Kachel zerstoeren: d0 = Spalte, d1 = Zeile
break_tile:
	move.w	d1,d2
	mulu.w	#TW,d2
	add.w	d0,d2
	lea	fgmap,a0
	clr.b	(a0,d2.w)
	; in beiden Puffern nachtragen
	lea	pending,a0
	moveq	#NPEND-1,d2
.f:	tst.w	(a0)
	beq.s	.ok
	addq.l	#6,a0
	dbf	d2,.f
	bra.s	.fx
.ok:	move.w	#3,(a0)
	move.w	d0,2(a0)
	move.w	d1,4(a0)
.fx:	lsl.w	#4,d0
	lsl.w	#4,d1
	sub.w	#8,d0
	sub.w	#8,d1
	bsr	spawn_expl
	moveq	#50,d0
	bra	add_score

	section	tilevars,bss
fgwin:		ds.w	2
bgwin:		ds.w	1
pending:	ds.w	NPEND*3
fgmap:		ds.b	TW*TH

	section	tiledata,data
fgmap_orig:	incbin	"build/fgmap.bin"
	even
fgflags:	incbin	"build/fgflags.bin"
	even
bgmap:		incbin	"build/bgmap.bin"

	section	tilechip,data_c
fgtiles:	incbin	"build/fgtiles.bin"
bgtiles:	incbin	"build/bgtiles.bin"

	section	tilechipbss,bss_c
pf1a:		ds.b	PF1SIZE
pf1b:		ds.b	PF1SIZE
pf2buf:		ds.b	PF2SIZE

	section	code,code
