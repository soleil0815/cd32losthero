;=============================================================================
; THE LOST HERO - Musikverwaltung
; 0.144: alle Stuecke sind gespielte Songs (Noten + Instrumente, trk.s) - die gesampelten Takte (seit 0.44)
; sind komplett raus. Hier: Stueck waehlen, Datei laden, Musik an/aus (S), Blende, Geraeusche bei Musik aus.
; Puffer A: Stueck des Levels bzw. Outros, Puffer B: Bossmusik (bleibt geladen).
;=============================================================================
MUS_NSONGS equ	10
MUSVOL	equ	34		; 0.87: Musik einen Tick zurueck, Effekte klar davor (Effekte 48-64)
MUSSEG	equ	32768
MUSA_SIZE equ	5*MUSSEG
MUSB_SIZE equ	4*MUSSEG

; Zerstoert d0-d1/a0.
mus_init_i:
	move.w	#64,musfade
	bset	#1,$bfe001		; Tiefpassfilter des Amiga aus (Netzleuchte dunkel): sonst klingt alles dumpf
	move.w	#-1,mussong
	rts

; Song waehlen: d0.w = 0 Hoehle, 1 Sky Raid, 2 Boss, 3 Giesserei, 4 Titel, 5 Tiefenlabor, 6 Erzguertel.
; Laeuft er schon, passiert nichts. Liegt er noch nicht im Speicher, wird er geladen
; Zerstoert d0-d1/a0-a1.
mus_setsong_i:
	ifd	NOSAMPLES		; Testdisketten ohne Musikdateien
	rts
	endif
	cmp.w	#MUS_NSONGS,d0
	bhs	.x
	cmp.w	mussong,d0
	beq	.x
	movem.l	d2-d7/a2-a6,-(sp)
	move.w	d0,d7
	bsr	mus_quiet
	lea	musbufA,a3		; 0.164: keine gespielte Musik mehr - nur die Geraeusche des Abschnitts
	move.w	d7,mussong
	bsr	mus_go
	movem.l	(sp)+,d2-d7/a2-a6
.x:	rts
; 0.87: Stueck von vorn starten - oder bei Musik aus die Geraeusche des Levels.
; Zerstoert d0-d1/a0-a2/a6.
mus_go:	lea	CUSTOM,a6		; 0.164: immer wie "Musik aus" - Geraeusche + volle Effekte (Musik kommt von der CD)
	move.w	#1,musq
	move.w	#$000c,DMACON(a6)
	bra	atmo_start

; Lautstaerke setzen (S-Taste / Menue schaltet die Musik stumm, sie laeuft dabei weiter)
mus_vol_i:
	moveq	#MUSVOL,d0
	mulu.w	musfade,d0		; 0.87: Blende (0..64) bei Titel, Spielstart und Levelwechsel
	lsr.w	#6,d0
	tst.w	musoff
	beq.s	.v
	moveq	#0,d0
.v:	move.w	d0,$c8(a6)
	move.w	d0,$d8(a6)
	rts

; Musik anhalten. Zerstoert d0/a0.
mus_quiet_i:
	clr.w	musfdq
	bsr	atmo_stop
	move.w	#-1,mussong
	move.w	#$000c,$dff096		; DMACON: Kanaele 2 und 3 aus
	clr.w	$dff0c8
	clr.w	$dff0d8
	rts

; 0.89: Musik in ~0,6 s weich ausblenden, dann anhalten (laeuft in mus_tick). Aendert keine Register.
mus_fadeq_i:
	tst.w	mussong
	bmi.s	.x
	tst.w	musq			; 0.95: zu Fuss gibt es nichts auszublenden - sofort still,
	bne	mus_quiet		; sonst schneidet das spaete Anhalten soleil0815s Alarm ab
	move.w	#1,musfdq
.x:	rts

; zwei Rasterzeilen warten (Paula-DMA-Neustart)
wait2lines:
	move.b	6(a6),d0
.a:	cmp.b	6(a6),d0
	beq.s	.a
	move.b	6(a6),d0
.b:	cmp.b	6(a6),d0
	beq.s	.b
	rts

; 0.87: Musik an/aus (S-Taste, Menue): Musik an = Musik + Effekte, Musik aus = Hintergrundgeraeusche + Effekte.
; Wirkt sofort. Zerstoert d0-d1/a0-a2.
mus_toggle_i:
	eor.w	#1,musoff
	tst.w	mussong
	bmi.s	.x
	move.l	a6,-(sp)
	bsr	mus_go
	move.l	(sp)+,a6
.x:	rts

; einmal je Bild (aus sound_tick und, solange das Betriebssystem laedt, aus dem Interrupt)
mus_tick_i:
	tst.w	musfdq			; 0.89: Musik weich ausblenden (Boss naht)
	beq.s	.nq
	subq.w	#2,musfade
	bgt.s	.nq
	clr.w	musfade
	bsr	mus_quiet
.nq:	bra	atmo_tick		; 0.164: nur noch Geraeusche (die Musik kommt von der CD)


	section	musvars,bss
mussong:	ds.w	1
musfdq:		ds.w	1		; 0.89: <>0 Musik blendet aus
musfade:	ds.w	1		; 0.87: 0..64 Lautstaerke-Blende der Musik
musoff:		ds.w	1		; <>0: Musik stumm (Soundeffekte laufen weiter)
musq:		ds.w	1		; 0.94: <>0 gerade keine Musik (stumm oder Lauf-Level) - volle Effekte
sfxbusy:	ds.w	1
sfxbusy2:	ds.w	1

	section	muschipbss,bss_c
musbufA:	ds.b	MUSA_SIZE
musbufB:	ds.b	MUSB_SIZE

	section	code,code

	section	code,code
;-----------------------------------------------------------------------------
; 0.144 (soleil0815: "die Musik stockt und knackt, wenn sich das Bild bewegt"): im Spiel spielt der Bildwechsel-
; Interrupt die Musik (vbl_irq -> mus_tick), unabhaengig davon, wie lange ein Spielschritt dauert - wie bei den
; Klassikern. Damit er nicht mitten in eine Aenderung der Musik faellt, sperren die Aufrufe von aussen (unten)
; die Musik kurz (muslock); faellt der Interrupt in die Sperre, holt das Entsperren den Schritt nach.
atmo_stop:
	addq.w	#1,muslock
	bsr	atmo_stop_i
	bra	mus_unlock
mus_fadeq:
	addq.w	#1,muslock
	bsr	mus_fadeq_i
	bra	mus_unlock
mus_init:
	addq.w	#1,muslock
	bsr	mus_init_i
	bra	mus_unlock
mus_quiet:
	addq.w	#1,muslock
	bsr	mus_quiet_i
	bra	mus_unlock
mus_setsong:
	addq.w	#1,muslock
	bsr	mus_setsong_i
	bra	mus_unlock
mus_toggle:
	addq.w	#1,muslock
	bsr	mus_toggle_i
	bra	mus_unlock
mus_vol:
	addq.w	#1,muslock
	bsr	mus_vol_i
	bra	mus_unlock
mus_unlock:
	move.w	ccr,-(sp)
	subq.w	#1,muslock
	bne.s	.x
	tst.w	muspend
	beq.s	.x
	movem.l	d0-d7/a0-a6,-(sp)
	lea	CUSTOM,a6
	move.w	muspend,d7
	clr.w	muspend
	cmp.w	#2,d7			; nicht mehr als 2 Schritte nachholen
	bls.s	.l0
	moveq	#2,d7
.l0:	addq.w	#1,muslock
.l:	bsr	mus_tick_i
	subq.w	#1,d7
	bne.s	.l
	subq.w	#1,muslock
	movem.l	(sp)+,d0-d7/a0-a6
.x:	move.w	(sp)+,ccr
	rts
; Ein Musikschritt (Interrupt, Hauptschleife ohne Interrupt, Laden). Gesperrt -> nachholen beim Entsperren.
mus_tick:
	tst.w	muslock
	beq.s	.go
	addq.w	#1,muspend
	rts
.go:	addq.w	#1,muslock
	ifd	DBGSER			; Testfassung (0.159): je Musikschritt ein Byte auf die serielle Schnittstelle -
	movem.l	d0-d1,-(sp)		; Bits 7-5 = CIA-A-Uhr (Bildzaehler) & 7, Bits 4-0 = Rasterzeile / 16
	move.w	#30,$dff032		; SERPER: schnell
	moveq	#0,d0
	move.b	$bfe801,d0
	lsl.w	#5,d0
	move.l	$dff004,d1
	lsr.l	#8,d1
	and.w	#$1ff,d1
	lsr.w	#5,d1			; Bits 3-0 = Rasterzeile / 32, Bit 4 = 1: der Interrupt spielt (musirq)
	tst.w	musirq
	beq.s	.dsq
	or.w	#16,d1
.dsq:	or.b	d1,d0
	and.w	#$ff,d0
	or.w	#$100,d0
	move.w	d0,$dff030
	movem.l	(sp)+,d0-d1
	endif
	bsr	mus_tick_i
	subq.w	#1,muslock
	rts

	section	musvars2,bss
muslock:	ds.w	1		; 0.144: >0 = Musik wird gerade geaendert (Interrupt wartet)
muspend:	ds.w	1		; 0.144: so viele Schritte nachholen
musirq:		ds.w	1		; 0.144: 1 = der Bildwechsel-Interrupt spielt die Musik
	section	code,code
