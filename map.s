;=============================================================================
; 0.95: Minikarte (Metroidvania light) - Taste M (CD32: Play) in den Lauf-Leveln
;
; Das Spiel haelt an, oben erscheint die Karte des Levels aus den 5 Hardware-Sprites, die das Spiel hat
; (160 x bis 48 Zeilen): ein Punkt = 3 x 3 Kacheln, 2 Zeilen hoch. Gezeigt wird nur, was schon im Bild
; war; der Held blinkt, nicht aufgenommene Faehigkeits-Kapseln leuchten. M, Feuer oder Springen schliesst.
; Speicher: in den Lauf-Leveln ist der Musikpuffer B frei (keine Musik) - dort liegen Sprites und
; das Gesehen-Feld. Sprite-Farben 33-43 (sonst Held/Schuesse) werden waehrend der Karte ueberschrieben.
; 0.125 (soleil0815: "die Minikarte hat ueberhaupt keinen Wert - bauen wir aus"): Karte, Taste M und das
; Gesehen-Feld sind entfernt. Hier bleiben: Hinweispfeil (hint_tick), Pause, Sprite-Farben und Puffer fuer das
; Pausenfeld (panel.s). Der Hinweis kommt, wenn man lange nicht weiter nach vorn kommt (weitester Punkt).
; 0.129 (soleil0815: "die Karte koennte man zurueckholen, aber dann sinnvoll - nur, wo man schon war, und wo man ist,
; sonst verraet es zu viel"): die Karte erscheint im Pausenbild (Lauf-Level): nur Gesehenes, der Held blinkt -
; keine Kapseln, keine Hinweise. Pause, Feuer oder Springen geht weiter.
; 0.149 (soleil0815: "die Map brauchen wir nicht, spart auch Speicher"): Karte im Pausenbild, Gesehen-Feld und
; Zeichenroutinen sind entfernt. Pause (P) haelt das Spiel nur noch an.
;=============================================================================
	section	code,code
MAPNS		equ	5		; Sprites 0-4 fuer das Pausenfeld (panel.s)
MAPCOLS		equ	160		; Hinweistabelle: Zellen je Zeile (480 Kacheln / 3)
MAPROWS		equ	22		; hoechstens (64 Kacheln / 3)
MAPCELL		equ	48		; Pixel je Zelle
MAPX		equ	80		; Pausenfeld: Bildschirm-x (5 Sprites zu 32 Pixeln)
MAPLINES	equ	MAPROWS*2+4+12	; Pausenfeld: Zeilen je Sprite
MAPSPB		equ	8+MAPLINES*8+8	; Pausenfeld: Bytes je Sprite (Kopf, Zeilen, Ende)

; Anfang im Musikpuffer B (64-Bit-Grenze) -> a0 (Pausenfeld)
map_base:
	move.l	#musbufB+7,d0
	and.w	#$fff8,d0
	move.l	d0,a0
	rts

; Levelstart
map_clear:
	clr.w	hintidle
	clr.w	navt
	clr.w	hintfar
	rts

; jedes Bild: Hinweis zaehlen; jedes 8. Bild: weiter nach vorn gekommen? (weitester Punkt in 48er-Zellen)
map_tick:
	tst.w	lmode
	bne.s	.x
	bsr	hint_tick		; 0.98: Hinweispfeil
	move.w	frame,d0
	and.w	#7,d0
	bne.s	.x
	move.l	hx,d0
	asr.l	#4,d0
	ext.l	d0
	divu.w	#MAPCELL,d0
	cmp.w	hintfar,d0
	bls.s	.x
	move.w	d0,hintfar
	clr.w	hintidle		; etwas Neues erreicht
.x:	rts

; 0.98 (soleil0815): wer gut 40 s nichts Neues entdeckt, bekommt im HUD die Richtung zum Ziel (ab Level 2 -
; Level 1 hat feste Schilder). Danach alle 10 s wieder, bis er weiterkommt. Tabelle aus hints.py (gen.py).
HINTT	equ	2000
hint_tick:
	move.w	level,d0
	beq	.x
	tst.w	gstate
	bne	.x
	cmp.w	#2,lv_boss		; Giesserei 2-1: nach 3 s "NAV DOWN!" - ab hier keine Schilder mehr
	bne.s	.nn
	tst.w	lv_noboss
	beq.s	.nn
	cmp.w	#150,navt
	bhi.s	.nn
	addq.w	#1,navt
	cmp.w	#150,navt
	bne.s	.nn
	moveq	#60,d1
	bsr	flash_msg
	move.w	#250,msgtime		; gut 5 s stehen lassen
	; 0.107: kein Doppelton mehr (soleil0815: "Tuedue klingt scheisse") - der Warnton gehoert nur dem Boss
	move.w	level,d0
.nn:
	addq.w	#1,hintidle
	cmp.w	#HINTT+500,hintidle
	blo.s	.c
	move.w	#HINTT,hintidle
.c:	cmp.w	#HINTT,hintidle
	bne	.x
	lea	hinttab,a0
	move.l	(a0,d0.w*4),d1
	beq.s	.x
	move.l	d1,a0
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#16,d0			; Heldenmitte
	ext.l	d0
	divu.w	#MAPCELL,d0
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#FEET+8,d1		; Boden unter den Fuessen (dort liegen die Standplaetze der Tabelle)
	ext.l	d1
	divu.w	#MAPCELL,d1
	cmp.w	#MAPROWS,d1
	bhs.s	.x
	cmp.w	#MAPCOLS,d0
	bhs.s	.x
	mulu.w	#MAPCOLS,d1
	add.w	d0,d1
	moveq	#0,d0
	move.w	d1,d2
	lsr.w	#1,d1			; 0.99: zwei Zellen je Byte (gerade Zelle oben)
	move.b	(a0,d1.w),d0
	btst	#0,d2
	bne.s	.lo
	lsr.b	#4,d0
.lo:	and.w	#15,d0
	beq.s	.x
	add.w	#61,d0			; 62-65: rechts, links, hoch, runter
	move.w	d0,d1
	bsr	flash_msg
	move.w	#160,msgtime
	move.w	#1,sndpick
.x:	rts

;-----------------------------------------------------------------------------
; 0.98 (soleil0815): Pause - P oder Play kurz. Bild steht, Ton aus, "PAUSED" im HUD; P, Play oder Feuer weiter.
pause_check:
	move.w	rawinp,d0
	and.w	#$1000,d0
	move.w	pauselast,d1
	move.w	d0,pauselast
	tst.w	d0
	beq.s	.x
	tst.w	d1
	bne.s	.x
	tst.w	gstate
	bne.s	.x
	movem.l	d0-d7/a0-a6,-(sp)
	lea	CUSTOM,a6
	move.w	msgidx,-(sp)
	move.w	msgtime,-(sp)
	move.w	#59,msgidx
	move.w	#2,msgtime		; (nicht 0: im Bosskampf sonst Lebensbalken statt PAUSED)
	ifd	CD32
	clr.w	pmtim
	move.w	#3,pmlast		; gehaltene Richtung zaehlt nicht
	endif
	move.w	#1,huddirty
	bsr	hud_update
	moveq	#-1,d5			; 0.149 (soleil0815: "die Map brauchen wir nicht"): Pause ohne Karte, erst alle Tasten loslassen
.lp:	bsr	waitvbl
	clr.w	$a8(a6)			; alle vier Kanaele stumm
	clr.w	$b8(a6)
	clr.w	$c8(a6)
	clr.w	$d8(a6)
	bsr	read_input
	ifd	CD32			; 0.160 (soleil0815: "im Pausenmenue Musik an/aus"): links/rechts schaltet die CD-Musik,
	bsr	pause_music		; das Meldungsfeld wechselt zwischen PAUSED und MUSIC <ON>/<OFF>
	endif
	move.w	rawinp,d0
	and.w	#$1010,d0		; Pause oder Feuer
	tst.w	d5
	beq.s	.ed
	tst.w	d0
	bne.s	.lp
	moveq	#0,d5
	bra.s	.lp
.ed:	tst.w	d0
	beq.s	.lp
	move.w	(sp)+,msgtime
	move.w	(sp)+,msgidx
	move.w	#1,huddirty
	move.w	#$1000,pauselast	; gehaltene Taste nicht gleich wieder
	bsr	mus_vol			; Musik wieder laut (Effekte setzen ihre Lautstaerke selbst)
	movem.l	(sp)+,d0-d7/a0-a6
.x:	rts

	ifd	CD32
; 0.160: Pause auf dem CD32 - Musik an/aus (links/rechts), Anzeige im Wechsel. Aendert keine Register.
pause_music:
	tst.w	cdok			; ohne CD-Musik nur PAUSED
	bne.s	.go
	rts
.go:	movem.l	d0-d7/a0-a6,-(sp)
	move.w	rawinp,d0
	and.w	#3,d0			; links/rechts
	move.w	pmlast,d1
	move.w	d0,pmlast
	not.w	d1
	and.w	d1,d0
	beq.s	.nt
	bsr	cd_toggle
	move.w	#3,sndclink		; leises Klicken
	bsr	sound_tick
	move.w	#PMT,pmtim		; gleich den neuen Stand zeigen
.nt:	bsr	cd_poll			; Spiel steht - der kurze Systemaufruf stoert hier nicht
	addq.w	#1,pmtim
	cmp.w	#2*PMT,pmtim
	blo.s	.t
	clr.w	pmtim
.t:	moveq	#59,d1			; PAUSED
	cmp.w	#PMT,pmtim
	blo.s	.s
	moveq	#94,d1			; MUSIC <ON> / MUSIC<OFF>
	add.w	cdmute,d1
.s:	cmp.w	msgidx,d1
	beq.s	.x
	move.w	d1,msgidx
	move.w	#2,msgtime
	move.w	#1,huddirty
	bsr	hud_update
.x:	movem.l	(sp)+,d0-d7/a0-a6
	lea	CUSTOM,a6
	rts
PMT	equ	75			; 1,5 s je Anzeige
	endif

;-----------------------------------------------------------------------------
; 0.127 (soleil0815: "ESC - fragt, ob ich das Spiel beenden will, und ich lande auf dem Startbildschirm"): das Spiel
; steht, im Meldungsfeld "QUIT?<NO>" (vorgewaehlt). Links/rechts waehlt, Feuer bestaetigt, ESC bricht ab (NO).
; YES -> quitreq (update_world blendet aus und geht zum Titel).
MSG_QNO	equ	84
esc_check:
	move.w	escdown,d0
	move.w	esclast,d1
	move.w	d0,esclast
	tst.w	d0
	beq	.x
	tst.w	d1
	bne	.x
	tst.w	gstate
	bne	.x
	tst.w	exitseq
	bne	.x
	cmp.w	#33,lvfadein		; 0.161: nicht waehrend das Spielbild nach dem Laden einblendet - die Abfrage hielt
	blo	.x			; das Einblenden an, das Bild zeigte Muell, bis man Esc noch einmal drueckte
	movem.l	d0-d7/a0-a6,-(sp)
	lea	CUSTOM,a6
	move.w	msgidx,-(sp)
	move.w	msgtime,-(sp)
	moveq	#0,d4			; Wahl: 0 = NO
	bsr.s	.show
	moveq	#-1,d5			; erst alle Tasten loslassen
.lp:	bsr	waitvbl
	clr.w	$a8(a6)			; alle vier Kanaele stumm
	clr.w	$b8(a6)
	clr.w	$c8(a6)
	clr.w	$d8(a6)
	bsr	read_input
	move.w	rawinp,d0
	and.w	#$0013,d0		; links, rechts, Feuer
	move.w	escdown,d1
	or.w	d1,d0
	tst.w	d5
	beq.s	.ed
	tst.w	d0
	bne.s	.lp
	moveq	#0,d5
	bra.s	.lp
.ed:	tst.w	d0
	beq.s	.lp
	moveq	#-1,d5			; jede Taste nur einmal
	tst.w	escdown			; ESC: abbrechen
	bne.s	.no
	btst	#4,d0			; Feuer: bestaetigen
	bne.s	.ok
	eor.w	#1,d4			; links/rechts: umschalten
	move.w	#3,sndclink		; leises Klicken
	movem.l	d4-d5,-(sp)
	bsr	sound_tick
	movem.l	(sp)+,d4-d5
	bsr.s	.show
	bra	.lp
.ok:	tst.w	d4
	beq.s	.no
	move.w	#1,quitreq
.no:	move.w	(sp)+,msgtime
	move.w	(sp)+,msgidx
	move.w	#1,huddirty
	move.w	#1,esclast		; gehaltene Taste nicht gleich wieder
	move.w	#$1010,pauselast
	bsr	mus_vol
	movem.l	(sp)+,d0-d7/a0-a6
.x:	rts
.show:	movem.l	d4-d5,-(sp)
	move.w	#MSG_QNO,d0
	add.w	d4,d0
	move.w	d0,msgidx
	move.w	#2,msgtime
	move.w	#1,huddirty
	bsr	hud_update
	movem.l	(sp)+,d4-d5
	rts

; Farben setzen: a0 = 3 Farben (hi,lo) -> in die drei Sprite-Gruppen (Bank 1: Farben 33-43)
map_colors:
	moveq	#1,d7
map_colors2:				; d7 = 0: a0 zeigt auf lv_pal ab Farbe 33 (je 4 Bytes)
	lea	COLOR00+1*2(a6),a1
	moveq	#2,d4			; drei Gruppen (Sprites 0/1, 2/3, 4)
.g:	moveq	#2,d3
	move.l	a0,a2
.c:	move.w	#$3020,BPLCON3(a6)
	move.w	(a2),(a1)
	move.w	#$3220,BPLCON3(a6)
	move.w	2(a2),(a1)+
	addq.l	#4,a2
	dbf	d3,.c
	addq.l	#2,a1			; Farbe 36, 40 auslassen
	tst.w	d7
	bne.s	.n
	lea	16(a0),a0		; lv_pal: naechste Gruppe (4 Farben weiter)
.n:	dbf	d4,.g
	move.w	#$1020,BPLCON3(a6)
	rts

	section	mapbss,bss
hintidle:	ds.w	1		; 0.98
navt:		ds.w	1
pausedown:	ds.w	1
pauselast:	ds.w	1
padplay:	ds.w	1
padseen:	ds.w	1
padraw:		ds.w	1		; 0.157: nur Testfassung DBGPAD
hintfar:	ds.w	1
pmtim:		ds.w	1		; 0.160: CD32-Pause (Anzeigewechsel)
pmlast:		ds.w	1		; 0.125: weitester Punkt (Zelle) - ersetzt das Gesehen-Feld der Karte
