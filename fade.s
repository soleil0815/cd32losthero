;=============================================================================
; THE LOST HERO - weiche Blenden an jedem Level (0.87)
; soleil0815: "wie bei einer Videoschnittsoftware": Bild und Musik gehen gemeinsam weich aus,
; das neue Level blendet wieder ein. Geblendet werden alle 256 Farbregister (Palette des Levels)
; und die Farbbefehle der Copperliste (Himmelsverlauf, HUD).
;=============================================================================
NFADE	equ	640

; Farbbefehle der geladenen Copperliste merken (nach dem Laden des Levels)
fade_save:
	movem.l	d0-d2/a0-a2,-(sp)
	lea	copper,a0
	lea	fadetab,a1
	moveq	#0,d2
.l:	move.w	(a0),d0
	cmp.w	#$ffff,d0
	beq.s	.e
	btst	#0,d0			; WAIT/SKIP
	bne.s	.n
	cmp.w	#$180,d0
	blo.s	.n
	cmp.w	#$1be,d0
	bhi.s	.n
	cmp.w	#NFADE,d2
	bhs.s	.n
	move.l	a0,d1
	sub.l	#copper,d1
	move.w	d1,(a1)+		; Versatz
	move.w	2(a0),(a1)+		; Farbe
	addq.w	#1,d2
.n:	addq.l	#4,a0
	bra.s	.l
.e:	move.w	d2,fadecnt
	movem.l	(sp)+,d0-d2/a0-a2
	rts

; Farbwert d1 (12 Bit) mit Helligkeit d0 (0..16) -> d1. Zerstoert d2-d3.
fade_col:
	move.w	d1,d2
	and.w	#$f,d2
	mulu.w	d0,d2
	lsr.w	#4,d2
	move.w	d1,d3
	lsr.w	#4,d3
	and.w	#$f,d3
	mulu.w	d0,d3
	and.w	#$f0,d3
	or.w	d3,d2
	lsr.w	#8,d1
	and.w	#$f,d1
	mulu.w	d0,d1
	lsl.w	#4,d1
	and.w	#$f00,d1
	or.w	d2,d1
	rts

; Helligkeit d0 (0..16) vorberechnen: Palette nach fadepal, Copperfarben direkt in die Liste.
; Die Farbregister schreibt erst fade_write - schnell, im Austastbereich, wenn die Copperliste
; nicht mehr zwischen den Farbbaenken umschaltet. Zerstoert d0-d7/a0-a2.
fade_calc:
	ifd	NOFADE
	rts
	endif
	move.l	lv_pal,a0
	lea	fadepal,a2
	move.w	#255,d6
.p:	move.w	(a0)+,d1
	bsr	fade_col
	move.w	d1,(a2)+
	move.w	(a0)+,d1
	bsr	fade_col
	move.w	d1,(a2)+
	dbf	d6,.p
	lea	fadetab,a0
	lea	copper,a2
	move.w	fadecnt,d6
	bra.s	.ce
.cl:	move.w	(a0)+,d4
	move.w	(a0)+,d1
	bsr	fade_col
	move.w	d1,2(a2,d4.w)
.ce:	dbf	d6,.cl
	rts

; vorberechnete Palette in die Farbregister. Zerstoert d0/d6-d7/a0-a2.
fade_write:
	ifd	NOFADE
	rts
	endif
	lea	CUSTOM,a6
	lea	fadepal,a0
	moveq	#0,d7
.bank:	move.w	d7,d0
	ror.w	#3,d0
	or.w	#$1020,d0
	move.w	d0,BPLCON3(a6)
	move.l	a0,a1
	lea	COLOR00(a6),a2
	moveq	#31,d6
.hi:	move.w	(a1),(a2)+
	addq.l	#4,a1
	dbf	d6,.hi
	or.w	#$0200,d0
	move.w	d0,BPLCON3(a6)
	move.l	a0,a1
	lea	COLOR00(a6),a2
	moveq	#31,d6
.lo:	move.w	2(a1),(a2)+
	addq.l	#4,a1
	dbf	d6,.lo
	lea	32*4(a0),a0
	addq.w	#1,d7
	cmp.w	#8,d7
	bne.s	.bank
	move.w	#$1020,BPLCON3(a6)
	rts

fade_apply:
	bsr	fade_calc
	bra	fade_write

; Ende eines Levels: Bild und Musik in ~0,6 s gemeinsam ausblenden
level_fadeout:
	movem.l	d0-d7/a0-a6,-(sp)
	moveq	#15,d5
.l:	move.w	d5,d0
	bsr	fade_calc
	bsr	waitvbl
	bsr	fade_write
	ifd	CD32
	bsr	cd_poll
	endif
	move.w	d5,d0
	lsl.w	#2,d0
	move.w	d0,musfade
	bsr	sound_tick
	bsr	waitvbl
	bsr	sound_tick
	dbf	d5,.l
	moveq	#0,d0
	bsr	fade_calc
	bsr	waitvbl
	bsr	fade_write
	ifd	CD32			; 0.164l: Musik erst bei schwarzem Bild ausblenden (der CD-Befehl braucht das System -
	bsr	cd_fadeout		; im laufenden Bild flackerte es), dann ausblenden lassen und erst danach laden
	bsr	cd_fadewait
	endif
	clr.w	musfade
	movem.l	(sp)+,d0-d7/a0-a6
	rts

; im Spiel: nach dem Levelstart einblenden (aus der Hauptschleife, gleich nach waitvbl).
; Schreibt zuerst die im Bild davor berechneten Farben, dann die naechste Stufe vorberechnen.
fade_vbl:
	move.w	lvfadein,d0
	cmp.w	#33,d0
	bhs.s	.x
	movem.l	d0-d7/a0-a2,-(sp)
	tst.w	d0
	beq.s	.c
	bsr	fade_write
.c:	move.w	lvfadein,d0
	addq.w	#1,lvfadein
	cmp.w	#32,d0
	bhs.s	.e
	lsr.w	#1,d0
	addq.w	#1,d0			; 1..16
	move.w	d0,d1
	lsl.w	#2,d1
	move.w	d1,musfade
	bsr	fade_calc
.e:	movem.l	(sp)+,d0-d7/a0-a2
	lea	CUSTOM,a6
.x:	rts

	section	fadevars,bss
fadecnt:	ds.w	1
lvfadein:	ds.w	1
fadetab:	ds.l	NFADE
fadepal:	ds.l	256
	section	code,code
