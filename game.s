;=============================================================================
; THE LOST HERO - Welt-Logik: BOBs, Gegner, Boss, Effekte, HUD, Spielzustand
;=============================================================================

BLTCON0	equ	$040
BLTCON1	equ	$042
BLTAFWM	equ	$044
BLTCPT	equ	$048
BLTBPT	equ	$04c
BLTAPT	equ	$050
BLTDPT	equ	$054
BLTSIZE	equ	$058
BLTCMOD	equ	$060
BLTBMOD	equ	$062
BLTAMOD	equ	$064
BLTDMOD	equ	$066

MAXBOB	equ	36
	ifnd	BOBBUDGET
BOBBUDGET	equ	1600
BOBFIX		equ	16		; 0.132: feste Kosten je Objekt (in Flaecheneinheiten Worte x Zeilen)
	endif
	ifnd	BOBBUDLO
BOBBUDLO	equ	1100		; 0.131 (soleil0815: "Flackern als Notbremse"): nach einem verlorenen Bild eine Sekunde lang
	endif
SAVESIZE equ	29984		; 1.0: 16 Bytes weniger fuer die PAL-Umschaltung (Speichergrenze CD32)
; vorher 30000		; 0.109 (Speicher): Budget 1,5 x 1600 Wortzeilen = 19200 Bytes + Platz fuer Boss-Bruchstuecke; ein Bob, der nicht mehr passt, wird ausgelassen (Pruefung in bob_draw_n)
NENEMY	equ	230
ESIZE	equ	26		; 0.92: +E_ARMOR
NEXPL	equ	36			; 0.73: Superwaffe mit acht Feuerspuren braucht mehr Plaetze
NFIRE	equ	24
AMBCAP	equ	5		; 0.106: Hinterhalt wartet, solange so viele Gegner im Bild sind
ENEMCAP	equ	6		; 0.106: hoechstens so viele Gegner gleichzeitig aktiv
ENEMCAPLO	equ	3		; 0.164: nach einem verlorenen Bild (ovlt) eine Sekunde lang weniger
FIRECAP		equ	8		; 0.164: Gegnerschuesse zugleich (ausserhalb der Boss-Arena)
FIRECAPLO	equ	4
WAKEGAP		equ	8		; 0.164h: Bilder zwischen zwei erwachenden Gegnern (zu Fuss)
ENEMGRD		equ	2		; 0.164g: Gegner (ausser dem Zwischenboss), solange ein Zwischenboss lebt
ARMHP	equ	20		; 0.107: Treffer, die eine Panzerplatte von vorn aushaelt
MAXSAT	equ	4
NPICK	equ	96
MAXLIVES	equ	99		; 0.131 (soleil0815: "es sollen mehr als neun Leben moeglich sein") - die Anzeige hat 2 Stellen
BOSS_HP	equ	220
; 0.98: Boss-Phasen relativ zur Anfangsenergie (Schwierigkeit) - setzt die Flags wie cmp.w #Schwelle,bhp
BHPCMP	macro
	movem.l	d6-d7,-(sp)
	move.w	bhpmax,d7
	mulu.w	#\1,d7
	divu.w	#100,d7
	move.w	bhp,d6
	cmp.w	d7,d6
	movem.l	(sp)+,d6-d7
	endm
MAXEN	equ	12
MAXEN2	equ	18		; 0.125: hoechstens 18 (drei Geheimraeume)
; 0.89b Schadensmodell (soleil0815: "Klasse statt Masse, Taktik"): Energie 12. Schwer +1 (in hurt).
DMG_SHOT	equ	2		; Gegnerschuss
DMG_FIRE	equ	4		; Feuer: fluessiges Metall/Glut; Feuerduese +2
DMG_GUARD	equ	9		; Zusammenstoss mit dem Zwischenboss
DMG_BOSS	equ	6		; in den Boss gelaufen
DMG_WALL	equ	12		; Feuerwand (0.113: nur noch die sichtbare Saeule brennt - dafuer toedlich)
AMBWT		equ	38		; 0.112: Ankuendigung des Hinterhalts (1,5 s Weltlogik)
WALLHT		equ	88		; 0.113: so hoch trifft die Feuerwand (Fuesse ueber dem Boden) = 4 Flammen
WALLTR		equ	40		; 0.113: Breite der Saeule hinter der Front

; Gegner-Struktur
E_TYPE	equ	0
E_X	equ	2		; 1/8 Pixel
E_Y	equ	4
E_VX	equ	6
E_HP	equ	8
E_ANIM	equ	10
E_BASEY	equ	12
E_ALIVE	equ	14
E_FLASH	equ	16
E_TIMER	equ	18
E_VY	equ	20
E_GROUP	equ	22		; Formation (Fluglevel), 0 = keine
E_ARMOR	equ	24		; 0.92: Panzerkaefer - Schuesse von vorn prallen ab

;-----------------------------------------------------------------------------
waitblit:
	tst.b	DMACONR(a6)		; A1000-Agnus-Fehler umgehen
	btst	#6,DMACONR(a6)
	beq.s	.chk
	; 0.148 (soleil0815: "Leistung wie die Profis"): die CPU wartet ohnehin - solange gibt sie dem Blitter den ganzen
	; Speicherbus (BLTPRI, "Blitter-Nasty"). Ohne das nahm jede Abfrage von DMACONR dem Blitter jeden vierten Takt.
	move.w	#$8400,DMACON(a6)
.w:	btst	#6,DMACONR(a6)
	bne.s	.w
	move.w	#$0400,DMACON(a6)
.chk:	tst.b	DMACONR(a6)		; nochmal pruefen (Blitter-Start verzoegert)
	btst	#6,DMACONR(a6)
	bne.s	waitblit
	rts

;-----------------------------------------------------------------------------
; BOB in die Warteschlange: a0 = Daten, a1 = Maske, d0 = x, d1 = y, d2 = Wortbreite, d3 = Hoehe
bob_add:
	ifd	NOBOBS
	rts
	endif
	ifd	BOBWHO			; Test: Ruecksprungadresse des BOBs ganz links im Bild -> Punkte
	tst.w	bobskip
	bne.s	.bw0
	tst.w	bobprio
	bmi.s	.bw0
	move.w	d0,-(sp)
	sub.w	camx,d0
	cmp.w	#50,d0
	bgt.s	.bw1
	move.l	2(sp),d0
	sub.l	#bob_add,d0
	move.l	d0,score
	move.w	#1,scoredirty
.bw1:	move.w	(sp)+,d0
.bw0:
	endif
	tst.w	bobskip
	bne.s	.skip
	tst.w	d0
	bmi.s	.skip
	tst.w	d1
	bmi.s	.skip
	move.w	d1,d4
	add.w	d3,d4
	cmp.w	v_lh,d4
	bgt.s	.skip
	cmp.w	camy,d4			; ganz oberhalb?
	ble.s	.skip
	move.w	camy,d4
	add.w	#GH,d4
	cmp.w	d4,d1			; ganz unterhalb?
	bge.s	.skip
	move.w	camx,d5
	asr.w	#4,d5
	subq.w	#1,d5			; linke Fensterspalte
	move.w	d0,d4
	asr.w	#4,d4
	cmp.w	d5,d4
	blt.s	.skip
	add.w	d2,d4
	subq.w	#1,d4
	add.w	#WINCOLS-1,d5
	cmp.w	d5,d4
	bgt.s	.skip
	move.w	d2,d4			; Blitter-Budget: zu viel Flaeche in einem Durchgang kostet Bilder.
	mulu.w	d3,d4			; Ueber dem Budget wird nur noch jedes zweite Objekt gezeichnet
	add.w	#BOBFIX,d4		; 0.132: jedes Objekt kostet auch fest (zwei Blits einrichten, Sicherung) - viele kleine
	add.w	bobarea,d4		; (abwechselnd - kurzes Flimmern statt Ruckeln), ganz oben ist Schluss.
	tst.w	bobprio			; 0.91: Boss-Bruchstuecke immer zeichnen (zaehlen aber mit)
	bgt.s	.fits
	beq.s	.pn
	cmp.w	bobbud+2,d4		; 0.100 (wie Turrican: unwichtige Effekte weichen zuerst): Splitter und Glut
	bhi.s	.skip			; nur, solange noch ein Viertel Budget frei ist - Gegner flimmern dann nicht
	bra.s	.fits
.pn:	cmp.w	bobbud,d4
	bls.s	.fits
	cmp.w	bobbud+4,d4
	bhi.s	.skip
	move.w	frame,d5
	lsr.w	#1,d5
	add.w	nbobq,d5
	btst	#0,d5
	bne.s	.skip
.fits:	move.w	d4,bobarea
	move.w	nbobq,d4
	cmp.w	#MAXBOB,d4
	bge.s	.skip
	addq.w	#1,nbobq
	lea	bobsm,a2		; 0.164u (7-2: lange Stampferkolben): Mechanik-Stuecke auf einer Kachelkante brauchen das
	add.w	d4,a2			; Leerwort fuer die Verschiebung nicht - eine Wortspalte weniger blitten (ein Drittel
	add.w	d4,a2			; weniger Arbeit, das Bild ist dasselbe); die Quelle springt dann 2 Bytes je Zeile
	clr.w	(a2)
	tst.w	bobpad
	beq.s	.np
	move.w	d0,d5
	and.w	#15,d5
	bne.s	.np
	subq.w	#1,d2
	move.w	#2,(a2)
	addq.w	#1,bobpadn
.np:	lsl.w	#4,d4
	lea	bobq,a2
	add.w	d4,a2
	move.l	a0,(a2)+
	move.l	a1,(a2)+
	move.w	d0,(a2)+
	move.w	d1,(a2)+
	move.w	d2,(a2)+
	move.w	d3,(a2)+
	bsr	bob_air			; 0.164t: ueber leerer Luft? -> schneller Weg (Maskenzeiger ungerade)
.skip:	rts

; 0.164t (soleil0815: "Ruckler, wenn viel los ist - wie die Amiga-Programmierer damals"): jeder BOB, der ganz ueber
; leerer Luft steht (alle Kacheln unter seinem Blit-Rechteck leer) und kein vorher eingereihtes BOB beruehrt,
; wird wie die Luftsaeulen-Stuecke (0.164n) ohne Sichern und ohne Ausschneiden gezeichnet: D = Maske UND Bild
; (3 statt 6 Takte je Wort), beim Wiederherstellen nur geloescht (1 statt 2 Takte) - die Haelfte der Blitter-Arbeit.
; Dort ist der Spielfeld-Hintergrund 0, das Bild ist genau dasselbe. Spaeter eingereihte BOBs zeichnen normal
; darueber (sie sichern den schnellen mit). Nicht, solange ein Boss im Spielfeld-Puffer steht (Koerper, Arme).
; a2 = hinter dem Eintrag, d0-d3 = x, y, Worte, Hoehe. Aendert nur den Eintrag.
bob_air:
	ifd	NOAIRBOB
	rts
	endif
	btst	#0,-9(a2)		; schon als Luftsaeulen-Stueck markiert
	bne	.x
	btst	#0,-13(a2)		; 0.164u: schon als halb markiert (airpiece)
	bne	.x
	tst.w	bossdraw
	bne	.x
	tst.l	bosslast+4
	bne	.x
	tst.l	bosslast+12
	bne	.x
	bsr	lz_hit			; 0.164u: gestempelter Laserzaun darunter - normal (sichern)
	bne	.x
	movem.l	d0-d7/a0-a1,-(sp)
	move.w	d0,d4
	asr.w	#4,d4			; linke Spalte
	bmi	.no
	move.w	d4,d5
	add.w	d2,d5
	subq.w	#1,d5			; rechte Spalte
	cmp.w	v_tw,d5
	bhs	.no
	move.w	d1,d6
	asr.w	#4,d6			; obere Zeile
	bmi	.no
	move.w	d1,d7
	add.w	d3,d7
	subq.w	#1,d7
	asr.w	#4,d7			; untere Zeile
	cmp.w	v_th,d7
	bhs	.no
	; Kacheln unter dem Rechteck alle leer?
	move.w	d6,d0
	mulu.w	v_tw,d0
	lea	fgmap,a0
	add.l	d0,a0
	add.w	d4,a0
	move.w	d5,d0
	sub.w	d4,d0			; Spalten - 1
.ty:	move.w	d0,d1
	move.l	a0,a1
.tx:	tst.b	(a1)+
	bne	.no
	dbf	d1,.tx
	add.w	v_tw,a0
	addq.w	#1,d6
	cmp.w	d7,d6
	ble.s	.ty
	; vorher eingereihte BOBs (Rechtecke in Pixeln: links = x & $fff0, rechts = links + 16 x Worte)
	movem.l	(sp),d0-d3
	and.w	#$fff0,d0
	move.w	d2,d4
	lsl.w	#4,d4
	add.w	d0,d4			; rechts
	move.w	d1,d5
	add.w	d3,d5			; unten
	lea	bobq,a0
	move.w	nbobq,d7
	subq.w	#2,d7			; ohne den eigenen
	bmi.s	.yes
.ql:	move.w	8(a0),d2
	and.w	#$fff0,d2
	cmp.w	d4,d2			; links >= unser rechts: frei
	bge.s	.qn
	move.w	12(a0),d3
	lsl.w	#4,d3
	add.w	d2,d3
	cmp.w	d0,d3			; rechts <= unser links: frei
	ble.s	.qn
	move.w	10(a0),d2
	cmp.w	d5,d2			; oben >= unser unten: frei
	bge.s	.qn
	add.w	14(a0),d2
	cmp.w	d1,d2			; unten <= unser oben: frei
	bgt.s	.semi
.qn:	lea	16(a0),a0
	dbf	d7,.ql
.yes:	addq.l	#1,-12(a2)		; Maskenzeiger ungerade = schnell (bob_draw_n)
.no:	movem.l	(sp)+,d0-d7/a0-a1
.x:	rts
.semi:	addq.l	#1,-16(a2)		; beruehrt ein frueheres BOB: normal ausschneiden (es bleibt sichtbar), aber nicht
	bra.s	.no			; sichern - Wiederherstellen = Loeschen (Datenzeiger ungerade, 4+1 statt 2+4+2 Takte)

;-----------------------------------------------------------------------------
; alte BOBs entfernen, neue zeichnen (direkt nach dem Bildaufbau)
; Bild A: alte BOBs entfernen, Kacheln und Boss, erste Haelfte der BOBs
; Bild B: zweite Haelfte der BOBs  (Weltlogik und BOB-Aufbau laufen nur jedes zweite Bild,
; Held, Schuesse und Scrolling jedes Bild - so bleibt die Bewegung fluessig)
bob_render_a:
	QB
	move.w	bufidx,d0
	add.w	d0,d0
	lea	nrests,a5
	add.w	d0,a5			; a5 -> nrest dieses Puffers
	move.l	a5,nrestptr
	move.w	bufidx,d0
	mulu.w	#MAXBOB*12,d0
	lea	restlists,a2
	add.l	d0,a2
	move.l	a2,restbase
	clr.l	restcost
	move.w	(a5),d7
	beq.s	.norest
	move.w	d7,d0
	mulu.w	#12,d0
	add.l	d0,a2
	subq.w	#1,d7
.r:	lea	-12(a2),a2
	bsr	waitblit
	move.l	#$09f00000,BLTCON0(a6)
	tst.l	4(a2)			; 0.164n: Luftsaeulen-Stueck - nur loeschen
	bne.s	.rcp
	move.l	#$01000000,BLTCON0(a6)
.rcp:	move.l	#-1,BLTAFWM(a6)
	move.w	8(a2),d1		; Wortbreite
	move.w	#RBW,d0
	sub.w	d1,d0
	sub.w	d1,d0
	clr.w	BLTAMOD(a6)
	move.w	d0,BLTDMOD(a6)
	move.l	4(a2),BLTAPT(a6)
	move.l	(a2),BLTDPT(a6)
	move.w	10(a2),d0		; Hoehe
	move.w	d0,d2			; 0.148: Aufwand merken (Worte x Zeilen, 2 Takte je Wort)
	mulu.w	d1,d2
	add.l	d2,restcost
	lsl.w	#2+6,d0
	or.w	d1,d0
	move.w	d0,BLTSIZE(a6)
	dbf	d7,.r
	move.l	nrestptr,a5
	clr.w	(a5)
.norest:
	QE	0
	QB
	bsr	sync_tiles		; neue Kachelspalten (nach dem Entfernen alter BOBs)
	QE	1
	QB
	bsr	boss_blit
	bsr	lz_need			; 0.164u: Laserzaun als Hintergrund (vor den BOBs); seine Blitter-Arbeit zaehlt bob_split
	bsr	lz_stamp		; bei Bild A mit (lzcost) - Bild A zeichnet dann entsprechend weniger BOBs
	lea	bobq,a3
	move.w	bufidx,d0
	mulu.w	#SAVESIZE,d0
	lea	savebufs,a4
	add.l	d0,a4
	move.l	a4,saveend
	add.l	#SAVESIZE,saveend
	move.l	restbase,a5
	; 0.148 (soleil0815: "Leistung wie die Profis"): Bild A zeichnet nicht mehr starr ein Viertel der BOBs, sondern nur
	; so viele, dass die Blitter-Arbeit beider Bilder gleich gross wird. Bild A hat schon das Wiederherstellen aller
	; BOBs (2 Takte je Wort) und die Boss-Kopie (2 Takte, Loeschen 1 Takt); jeder BOB kostet Sichern + Zeichnen
	; (2 + 4 Takte). Gemessen am Endboss: verlorene Bilder fast nur in Bild A, wenn der Boss neu kopiert wurde.
	bsr	bob_split		; hoechstens ein Viertel wie bisher (Bild A traegt auch mehr CPU-Arbeit), weniger,
	move.w	nbobq,d0		; wenn Boss-Kopie und Wiederherstellen Bild A schon fuellen
	sub.w	d7,d0
	move.w	d0,rq_n			; Rest fuer Bild B
	bsr.s	bob_draw_n
	movem.l	a3-a5,rq_regs
	QE	2
	rts
; 0.164u: Laserzaun in den unsichtbaren Puffer stempeln (nach dem Wiederherstellen und den neuen Kachelspalten, vor
; den BOBs). Je Puffer gemerkt, was dort steht; neu nur, wenn sich das Bild aendert. Faellt der Wunsch weg (Zaun aus
; dem Bild, Kamerasprung), wird der alte Stempel geloescht, solange er noch im Puffer-Ausschnitt liegt.
; 0.164u: lz_need prueft, ob etwas zu tun ist (lzpend); lz_stamp setzt dann lzcost (Blitter-Takte), damit bob_split
; Bild A entsprechend weniger BOBs gibt (gemessen: ohne das ballte sich die Arbeit in Bild A; alles in Bild B war
; schlechter).
lz_need:
	clr.w	lzpend
	clr.l	lzcost
	movem.l	d0/d7/a0/a2,-(sp)
	move.w	bufidx,d7
	add.w	d7,d7
	lea	lzs_ok,a2
	move.w	syncrst,d0
	lea	lzs_rst,a0
	cmp.w	(a0,d7.w),d0
	beq.s	.r0
	move.w	d0,(a0,d7.w)
	clr.w	(a2,d7.w)
.r0:	tst.w	(a2,d7.w)
	bne.s	.y			; gestempelt: lz_stamp prueft genau (Wechsel, Ende) - billig genug
	tst.w	lzq_on
	beq.s	.x
.y:	tst.w	(a2,d7.w)
	beq.s	.p
	tst.w	lzq_on
	beq.s	.p
	lea	lzs_key,a0
	move.l	lzq_key,d0
	cmp.l	(a0,d7.w*2),d0
	bne.s	.p
	lea	lzs_x,a0
	move.w	lzq_x,d0
	cmp.w	(a0,d7.w),d0
	bne.s	.p
	lea	lzs_y,a0
	move.w	lzq_y,d0
	cmp.w	(a0,d7.w),d0
	beq.s	.x			; gleiches Bild an gleicher Stelle - nichts zu tun
.p:	move.w	#1,lzpend
.x:	movem.l	(sp)+,d0/d7/a0/a2
	rts

lz_stamp:
	tst.w	lzpend
	bne.s	.go
	rts
.go:	movem.l	d0-d7/a0-a2,-(sp)
	move.w	bufidx,d7
	add.w	d7,d7			; Wort-Index
	lea	lzs_ok,a2
	move.w	syncrst,d0		; Puffer neu aufgebaut -> Stempel ist weg
	lea	lzs_rst,a0
	cmp.w	(a0,d7.w),d0
	beq.s	.r0
	move.w	d0,(a0,d7.w)
	clr.w	(a2,d7.w)
.r0:	tst.w	(a2,d7.w)
	beq.s	.new
	tst.w	lzq_on
	beq.s	.clr
	lea	lzs_x,a0
	move.w	lzq_x,d0
	cmp.w	(a0,d7.w),d0
	bne.s	.clr
	lea	lzs_y,a0
	move.w	lzq_y,d0
	cmp.w	(a0,d7.w),d0
	bne.s	.clr
	lea	lzs_n,a0
	move.w	lzq_n,d0
	cmp.w	(a0,d7.w),d0
	beq.s	.new
.clr:	lea	lzs_x,a0		; alten Stempel loeschen
	move.w	(a0,d7.w),d0
	lea	lzs_y,a0
	move.w	(a0,d7.w),d1
	lea	lzs_n,a0
	move.w	(a0,d7.w),d3
	bsr	.inside
	bne.s	.c1
	bsr	.bg
.c1:	clr.w	(a2,d7.w)
.new:	tst.w	lzq_on
	beq	.x
	tst.w	(a2,d7.w)
	beq.s	.st
	lea	lzs_key,a0
	move.l	lzq_key,d0
	cmp.l	(a0,d7.w*2),d0
	beq	.x			; gleiches Bild steht schon - nichts zu tun
.st:	move.w	lzq_x,d0
	move.w	lzq_y,d1
	move.w	lzq_n,d3
	bsr	.inside
	bne	.x			; (nur nach einem Kamerasprung moeglich - dann zeichnet der naechste Durchgang)
	bsr	.bg
	; Stuecke zeichnen: ausschneiden ueber dem Hintergrund (Kacheln oder 0)
	move.w	lzq_y,d1
	mulu.w	#STRIDE,d1
	move.w	lzq_x,d0
	move.w	d0,d2
	lsr.w	#4,d2
	add.w	d2,d2
	ext.l	d2
	add.l	d2,d1
	add.l	backbuf,d1		; Ziel oben
	and.w	#15,d0
	ror.w	#4,d0			; Verschiebung
	move.w	d0,d4
	or.w	#$0fca,d4
	lea	lzq_ptr,a0
	move.w	lzq_n,d6
	subq.w	#1,d6
.dp:	move.l	(a0)+,d2
	bsr	waitblit
	move.w	d4,BLTCON0(a6)
	move.w	d0,BLTCON1(a6)
	move.l	#-1,BLTAFWM(a6)
	clr.w	BLTAMOD(a6)
	clr.w	BLTBMOD(a6)
	move.w	#RBW-2*RB_LASZ_WW,BLTCMOD(a6)
	move.w	#RBW-2*RB_LASZ_WW,BLTDMOD(a6)
	move.l	d2,BLTBPT(a6)
	add.l	#RB_LASZ_MOFS,d2
	move.l	d2,BLTAPT(a6)
	move.l	d1,BLTCPT(a6)
	move.l	d1,BLTDPT(a6)
	move.w	#(RB_LASZ_H*4)<<6|RB_LASZ_WW,BLTSIZE(a6)
	add.l	#16*STRIDE,d1
	dbf	d6,.dp
	moveq	#0,d0			; Takte: Loeschen 1 + Ausschneiden 4 je Wort (3 Worte x 64 Linien je Zeile)
	move.w	lzq_n,d0
	mulu.w	#3*64*5,d0
	move.l	d0,lzcost
	move.w	#1,(a2,d7.w)
	lea	lzs_x,a0
	move.w	lzq_x,(a0,d7.w)
	lea	lzs_y,a0
	move.w	lzq_y,(a0,d7.w)
	lea	lzs_n,a0
	move.w	lzq_n,(a0,d7.w)
	lea	lzs_key,a0
	move.l	lzq_key,(a0,d7.w*2)
.x:	movem.l	(sp)+,d0-d7/a0-a2
	rts
; Rechteck x d0, y d1, d3 Zeilen ganz im Puffer-Ausschnitt dieses Puffers? Z gesetzt = ja. Zerstoert d2, d5, a1.
.inside:
	lea	fgwin,a1
	move.w	(a1,d7.w),d5		; erste Spalte im Puffer
	move.w	d0,d2
	asr.w	#4,d2
	cmp.w	d5,d2
	blt.s	.no
	addq.w	#3,d2			; rechte Spalte (mit Rand)
	add.w	#WINCOLS,d5
	cmp.w	d5,d2
	bge.s	.no
	lea	fgrows,a1
	move.w	(a1,d7.w*2),d5		; gueltige Zeilen oben
	move.w	d1,d2
	asr.w	#4,d2
	cmp.w	d5,d2
	blt.s	.no
	add.w	d3,d2
	subq.w	#1,d2
	move.w	2(a1,d7.w*2),d5		; unten
	cmp.w	d5,d2
	bgt.s	.no
	cmp.w	d2,d2			; Z setzen
	rts
.no:	moveq	#1,d2			; Z loeschen
	rts
; Hintergrund unter dem Rechteck wiederherstellen: loeschen, dann die Kacheln darin neu (redraw_tile). d0 x, d1 y,
; d3 Zeilen. Zerstoert d2, d5.
.bg:	bsr.s	.clear
	movem.l	d0-d1/d3-d4/d6/a1,-(sp)
	move.l	backbuf,a1
	move.w	d0,d4
	asr.w	#4,d4			; erste Spalte
	asr.w	#4,d1			; erste Zeile
	subq.w	#1,d3
.br:	move.w	d1,d2
	mulu.w	v_tw,d2
	lea	fgmap,a0
	add.l	d2,a0
	add.w	d4,a0
	moveq	#2,d6			; drei Spalten
	move.w	d4,d0
.bc:	tst.b	(a0)+
	beq.s	.bn
	bsr	redraw_tile
.bn:	addq.w	#1,d0
	dbf	d6,.bc
	addq.w	#1,d1
	dbf	d3,.br
	movem.l	(sp)+,d0-d1/d3-d4/d6/a1
	rts
; Rechteck loeschen (3 Worte breit, d3 Zeilen zu 16 Pixeln) - d0 x, d1 y. Zerstoert d2, d5.
.clear:
	move.w	d1,d5
	mulu.w	#STRIDE,d5
	move.w	d0,d2
	lsr.w	#4,d2
	add.w	d2,d2
	ext.l	d2
	add.l	d2,d5
	add.l	backbuf,d5
	bsr	waitblit
	move.l	#$01000000,BLTCON0(a6)
	move.l	#-1,BLTAFWM(a6)
	move.w	#RBW-2*RB_LASZ_WW,BLTDMOD(a6)
	move.l	d5,BLTDPT(a6)
	move.w	d3,d2
	lsl.w	#6,d2			; Zeilen*16 Linien *4 Ebenen (<<6 fuer BLTSIZE)
	lsl.w	#6,d2
	or.w	#RB_LASZ_WW,d2
	move.w	d2,BLTSIZE(a6)
	rts

bob_render_b:
	bsr	rb_armdraw		; 0.164o: feste Roboterarme erst hier (Bild A hat dann den Koerper und keine Bobs)
	ifd	PERF
	move.w	bobarea,d0
	cmp.w	perfmaxa,d0
	bls.s	.pm
	move.w	d0,perfmaxa
.pm:
	endif
	movem.l	rq_regs,a3-a5
	move.w	rq_n,d7
	bsr	bob_draw_n
	clr.w	nbobq
	clr.w	bobpadn
	clr.w	bobarea
	clr.w	rq_n
	move.w	lzq_on,lzz_on		; 0.164u: Wunsch des letzten Durchgangs gilt fuer lz_hit weiter (bis mv_world ihn neu stellt)
	clr.w	lzq_on			; neuer Zaun-Wunsch kommt aus der Welt dieses Bildes
	rts
; 0.148: Anzahl BOBs fuer Bild A -> d7, hoechstens ein Viertel der Liste. Aufwand in Worte x Zeilen: die BOB-Flaeche
; zaehlt bob_add schon mit (bobarea, je BOB + BOBFIX); Wiederherstellen restcost (2 Takte je Wort), Boss bbcost (Takte).
; Ein BOB kostet Sichern + Zeichnen = 6 Takte je Wort. Bild A darf so viel BOB-Flaeche zeichnen, dass beide Bilder
; gleich viel Blitter-Arbeit haben: (6 x Flaeche + fest) / 2 - fest = Flaeche/2 - fest/12 (in Worte x Zeilen).
bob_split:
	movem.l	d0-d6/a0,-(sp)
	moveq	#0,d7
	tst.w	rbnew			; 0.164o: Koerper neu, Arme folgen in Bild B - dann alle Bobs in Bild B (nach den Armen)
	bne	.x
	move.w	nbobq,d4
	lsr.w	#1,d4			; 0.164u: Obergrenze die Haelfte (0.164n ein Drittel; gemessen: verlorene Bilder fast nur
					; noch nach Bild B - 2-1 von 35 auf 12); die Flaechenrechnung gleicht weiter aus
	tst.w	d4
	beq.s	.x
	moveq	#0,d5
	move.w	bobarea,d5
	move.w	nbobq,d0
	lsl.w	#4,d0			; BOBFIX je BOB abziehen
	sub.l	d0,d5
	bmi.s	.x
	lsr.l	#1,d5			; Flaeche/2
	move.l	restcost,d6		; feste Arbeit in Takten
	add.l	d6,d6
	add.l	bbcost,d6
	add.l	lzcost,d6		; 0.164u: gestempelter Laserzaun (Takte)
	divu.w	#12,d6
	and.l	#$ffff,d6
	sub.l	d6,d5			; so viel BOB-Flaeche darf noch in Bild A
	ble.s	.x
	lea	bobq+12,a0
	subq.w	#1,d4
.c:	move.w	(a0),d0			; Wortbreite x Hoehe
	mulu.w	2(a0),d0
	sub.l	d0,d5
	bmi.s	.x
	addq.w	#1,d7
	lea	16(a0),a0
	dbf	d4,.c
.x:	movem.l	(sp)+,d0-d6/a0
	rts

; d7 = Anzahl, a3 = Warteschlange, a4 = Sicherungspuffer, a5 = Liste zum Wiederherstellen
bob_draw_n:
	clr.w	bsmod
	subq.w	#1,d7
	bmi	.done
.d:	tst.w	bobpadn			; 0.164u: Quell-Modulo dieses Eintrags (2 = Leerwort ausgelassen, bob_add/bobpad) -
	beq.s	.d0			; nur nachsehen, wenn es solche Eintraege gibt
	move.l	a3,d4
	sub.l	#bobq,d4
	lsr.w	#3,d4
	lea	bobsm,a0
	move.w	(a0,d4.w),bsmod
.d0:
	move.w	8(a3),d0		; x
	move.w	10(a3),d1		; y
	move.w	12(a3),d2		; Wortbreite
	move.w	14(a3),d3		; Hoehe
	btst	#0,7(a3)		; 0.164n: Maskenzeiger ungerade = Luftsaeulen-Stueck ueber leerer Luft (mv.s airfast)
	bne	.fast
	btst	#0,3(a3)		; 0.164t: Datenzeiger ungerade = ueber Luft, aber auf einem anderen BOB
	bne	.semi
	; Groesse des Sicherungsbereichs pruefen
	move.w	d2,d4
	mulu.w	d3,d4
	lsl.l	#3,d4			; *2 Bytes *4 Planes
	move.l	a4,d5
	add.l	d4,d5
	cmp.l	saveend,d5
	bhi	.next
	; Ziel
	move.w	d1,d5
	mulu.w	#STRIDE,d5
	move.w	d0,d6
	lsr.w	#4,d6
	add.w	d6,d6
	ext.l	d6
	add.l	d6,d5
	add.l	backbuf,d5		; d5 = Zieladresse (unsichtbarer Puffer)
	move.w	#RBW,d6
	sub.w	d2,d6
	sub.w	d2,d6			; d6 = Modulo
	move.w	d3,d1
	lsl.w	#2+6,d1
	or.w	d2,d1			; d1 = BLTSIZE
	; sichern
	bsr	waitblit
	move.l	#$09f00000,BLTCON0(a6)
	move.l	#-1,BLTAFWM(a6)
	move.w	d6,BLTAMOD(a6)
	clr.w	BLTDMOD(a6)
	move.l	d5,BLTAPT(a6)
	move.l	a4,BLTDPT(a6)
	move.w	d1,BLTSIZE(a6)
	move.l	d5,(a5)+
	move.l	a4,(a5)+
	move.w	d2,(a5)+
	move.w	d3,(a5)+
	move.l	nrestptr,a0
	addq.w	#1,(a0)
	add.l	d4,a4
	; zeichnen (Cookie-Cut)
	and.w	#15,d0
	ror.w	#4,d0			; Verschiebung -> Bits 12-15
	move.w	d0,d4
	or.w	#$0fca,d4
	bsr	waitblit
	move.w	d4,BLTCON0(a6)
	move.w	d0,BLTCON0+2(a6)
	move.l	#-1,BLTAFWM(a6)
	move.w	bsmod,BLTAMOD(a6)
	move.w	bsmod,BLTBMOD(a6)
	move.w	d6,BLTCMOD(a6)
	move.w	d6,BLTDMOD(a6)
	move.l	4(a3),BLTAPT(a6)
	move.l	(a3),BLTBPT(a6)
	move.l	d5,BLTCPT(a6)
	move.l	d5,BLTDPT(a6)
	move.w	d1,BLTSIZE(a6)
.next:	lea	16(a3),a3
	dbf	d7,.d
	bra	.done
	; 0.164t: ueber leerer Luft, aber ueber einem frueheren BOB - ausschneiden wie sonst (C = was dort steht), nur
	; ohne Sichern; beim Wiederherstellen loeschen (die frueheren BOBs stellen ihren Hintergrund danach selbst her)
.semi:	move.w	d1,d5
	mulu.w	#STRIDE,d5
	move.w	d0,d6
	lsr.w	#4,d6
	add.w	d6,d6
	ext.l	d6
	add.l	d6,d5
	add.l	backbuf,d5
	move.w	#RBW,d6
	sub.w	d2,d6
	sub.w	d2,d6
	move.w	d3,d1
	lsl.w	#2+6,d1
	or.w	d2,d1
	move.l	d5,(a5)+		; Wiederherstellen: Sicherung 0 = loeschen
	clr.l	(a5)+
	move.w	d2,(a5)+
	move.w	d3,(a5)+
	move.l	nrestptr,a0
	addq.w	#1,(a0)
	and.w	#15,d0
	ror.w	#4,d0
	move.w	d0,d4
	or.w	#$0fca,d4
	move.l	(a3),d2
	subq.l	#1,d2			; Bild (Merker weg)
	bsr	waitblit
	move.w	d4,BLTCON0(a6)
	move.w	d0,BLTCON0+2(a6)
	move.l	#-1,BLTAFWM(a6)
	move.w	bsmod,BLTAMOD(a6)
	move.w	bsmod,BLTBMOD(a6)
	move.w	d6,BLTCMOD(a6)
	move.w	d6,BLTDMOD(a6)
	move.l	4(a3),BLTAPT(a6)
	move.l	d2,BLTBPT(a6)
	move.l	d5,BLTCPT(a6)
	move.l	d5,BLTDPT(a6)
	move.w	d1,BLTSIZE(a6)
	bra	.next
	; 0.164n (soleil0815, Weg 1): Luftsaeulen-Stueck ueber leerer Luft - der Spielfeld-Hintergrund dort ist 0, also nicht
	; sichern und nicht ausschneiden: Bild einfach hineinkopieren (B -> D, 2 Takte je Wort statt 6) und beim
	; Wiederherstellen nur loeschen (1 statt 2 Takte). D = Maske UND Bild (A, B -> D, 3 statt 6 Takte je Wort) -
	; ausserhalb der Maske bleibt 0, also durchsichtig wie vorher. Sieht genau gleich aus.
.fast:	move.w	d1,d5
	mulu.w	#STRIDE,d5
	move.w	d0,d6
	lsr.w	#4,d6
	add.w	d6,d6
	ext.l	d6
	add.l	d6,d5
	add.l	backbuf,d5
	move.w	#RBW,d6
	sub.w	d2,d6
	sub.w	d2,d6
	move.w	d3,d1
	lsl.w	#2+6,d1
	or.w	d2,d1
	move.l	d5,(a5)+		; Wiederherstellen: Sicherung 0 = loeschen
	clr.l	(a5)+
	move.w	d2,(a5)+
	move.w	d3,(a5)+
	move.l	nrestptr,a0
	addq.w	#1,(a0)
	and.w	#15,d0
	ror.w	#4,d0
	move.w	d0,d4
	or.w	#$0dc0,d4		; A, B, D: D = A UND B
	move.l	4(a3),d2
	subq.l	#1,d2			; Maske (Merker weg)
	bsr	waitblit
	move.w	d4,BLTCON0(a6)
	move.w	d0,BLTCON1(a6)
	move.l	#-1,BLTAFWM(a6)
	move.w	bsmod,BLTAMOD(a6)
	move.w	bsmod,BLTBMOD(a6)
	move.w	d6,BLTDMOD(a6)
	move.l	d2,BLTAPT(a6)
	move.l	(a3),BLTBPT(a6)
	move.l	d5,BLTDPT(a6)
	move.w	d1,BLTSIZE(a6)
	bra	.next
.done:	rts

;-----------------------------------------------------------------------------
; Vordergrund doppelt puffern
init_buffers:
	move.l	#pf1a+512,frontbuf
	move.l	#pf1b+512,backbuf
	move.w	#1,bufidx
	clr.l	nrests
	clr.w	lzq_on			; 0.164u: kein gestempelter Laserzaun
	clr.w	lzz_on
	clr.l	lzs_ok
	rts

swap_buffers:
	bsr	waitblit
	move.l	frontbuf,d0
	move.l	backbuf,frontbuf
	move.l	d0,backbuf
	eor.w	#1,bufidx
	rts

;-----------------------------------------------------------------------------
; Welt neu aufbauen (Levelstart / Neustart)
init_world:
	bsr	reset_tiles
	bsr	tal_reset		; 0.126: Raetsel zurueck in den Anfangszustand (wie die Karte)
	bsr	enem_theme		; 0.104: Gegnergrafik je Thema
	clr.w	exitseq			; 0.103: Abgang in den Aufzug
	clr.w	exithide
	bsr	mv_reopen		; 0.93: aufgebrochene Membranen bleiben offen
	clr.l	nrests
	clr.w	ambn			; 0.98b
	clr.w	ambwarn			; 0.112
	lea	evdone,a0
	moveq	#15,d0
.evc:	clr.l	(a0)+
	dbf	d0,.evc
	clr.w	chaseend
	clr.l	chaseev
	clr.w	evalon
	move.w	#-1000,wavemaxx		; 0.89b: Schwaerme nur beim Vordringen
	clr.l	guardp
	lea	enemies,a0
	move.w	#NENEMY*ESIZE/2-1,d0
.c1:	clr.w	(a0)+
	dbf	d0,.c1
	move.l	lv_spawn,a1
	lea	enemies,a0
.sp:	move.w	(a1)+,d0
	beq.s	.spd
	move.w	d0,d1
	lsr.w	#8,d1
	move.w	d1,E_GROUP(a0)
	and.w	#$ff,d0
	move.w	#1,E_ALIVE(a0)
	bclr	#7,d0			; 0.149: Bit 7 = zweite Grafik (7-1 Krabbler, 7-2 Fledermaus) - oberes Byte von E_ALIVE
	beq.s	.nsk
	move.w	#$101,E_ALIVE(a0)
.nsk:	move.w	d0,E_TYPE(a0)
	move.w	(a1)+,d1
	lsl.w	#2,d1
	move.w	d1,E_X(a0)
	move.w	(a1)+,d1
	move.w	d1,E_Y(a0)
	move.w	d1,E_BASEY(a0)
	move.w	-4(a1),E_ANIM(a0)	; Phase nach Ort
	move.w	#-3,E_VX(a0)
	clr.w	nearcnt			; 0.98: Nah-Liste neu bauen
	move.l	a1,-(sp)
	lea	hptab,a1
	moveq	#0,d1
	move.b	(a1,d0.w),d1
	move.l	(sp)+,a1
	bsr	hpscale
	move.w	d1,E_HP(a0)
	tst.w	lmode			; 0.92 (soleil0815: "mehr Taktik"): jeder dritte Kaefer ist gepanzert -
	bne.s	.na			; von vorn prallen Schuesse ab; drueberspringen, Kettenblitz, Bombe
	cmp.w	#10,level		; 0.149 (soleil0815: "keine Panzerkaefer in 7-x"): Steinwaechter/Krabbler ohne Platte
	bge.s	.na
	cmp.w	#1,d0			; oder der Laser helfen
	bne.s	.na
	addq.w	#1,armcnt
	cmp.w	#3,armcnt
	ifd	TESTARM
	bra.s	.ta
	endif
	blt.s	.na
.ta:
	clr.w	armcnt
	move.w	#ARMHP,E_ARMOR(a0)	; 0.107 (soleil0815: "vertragen weniger als vorher"): Platte haelt ARMHP Treffer
	addq.w	#3,E_HP(a0)		; von vorn (kein Energieverlust), der Koerper selbst haelt auch mehr aus
.na:	lea	ESIZE(a0),a0
	bra	.sp
.spd:
	ifd	TESTEN			; 0.106 Testfassung: Kriecher, Waechter, Drohne neben dem Helden (WARPX/WARPY)
	lea	.ten(pc),a1
.te:	move.w	(a1)+,d0
	beq.s	.ted
	move.w	d0,E_TYPE(a0)
	move.w	(a1)+,d1
	add.w	#WARPX,d1
	lsl.w	#2,d1
	move.w	d1,E_X(a0)
	move.w	(a1)+,d1
	add.w	#WARPY,d1
	move.w	d1,E_Y(a0)
	move.w	d1,E_BASEY(a0)
	move.w	#-3,E_VX(a0)
	move.w	#60,E_HP(a0)
	move.w	#1,E_ALIVE(a0)
	move.w	(a1)+,E_ARMOR(a0)
	lea	ESIZE(a0),a0
	bra.s	.te
.ten:	dc.w	1,TESTEN,31,TESTARM2, 2,-110,23,0, 3,40,-50,0, 0
.ted:	clr.w	nearcnt
	endif
	lea	picks,a0		; 0.125: stand seit langem hinter "endif" (wurde nie ausgefuehrt - a0 war zufaellig)
	move.w	#NPICK*4-1,d0
.pc:	clr.w	(a0)+
	dbf	d0,.pc
	lea	picks,a0
	move.l	lv_pick,a1
	moveq	#NPICK-1,d0
.pk:	move.w	(a1)+,d1
	beq.s	.pkd
.pk1:					; 0.129 (soleil0815): gelesene Datentafeln bleiben liegen - nochmal lesen
	move.w	d1,(a0)+
	move.w	(a1)+,(a0)+
	move.w	(a1)+,(a0)+
	move.w	#1,(a0)+
	dbf	d0,.pk
.pkd:
	lea	expls,a0
	move.w	#NEXPL*4-1,d0
.ce:	clr.w	(a0)+
	dbf	d0,.ce
	lea	fires,a0
	moveq	#NFIRE*5-1,d0
.cf:	clr.w	(a0)+
	dbf	d0,.cf
	clr.w	bstate
	clr.w	bwarn
	move.w	#16,dimlvl		; 0.98
	clr.w	bentry
	bsr	aal_reset		; 0.114
	clr.w	flashred
	clr.w	pullt
	move.w	v_ax,bx
	add.w	#(A_XMIN+A_XMAX)/2,bx
	move.w	#-1,bvx
	move.w	#BOSS_HP,bhp
	clr.w	btimer
	clr.w	gurudone		; 0.135
	clr.w	addsup			; 1.0
	clr.w	bflash
	clr.w	camlock
	clr.w	gstate
	clr.w	gtimer
	move.w	maxen,energy
	clr.w	invuln
	move.w	lv_msg,msgidx
	clr.w	msgtime
	move.w	#1,huddirty
	move.w	bossy0,by
	clr.w	bossdraw
	clr.w	bossclr
	clr.l	bosslast
	clr.l	bosslast+8
	clr.l	bosslast+16		; 0.140: zuletzt gezeichnetes Bild je Puffer
	clr.l	bosslast+24
	clr.l	bosslh			; 0.164o
	clr.w	rbbake			; 0.164o
	clr.w	rbnew
	clr.l	rbarml
	clr.l	rbarml+4
	clr.l	rbarml+8
	clr.l	rbarml+12
	rts

; Spielstart: Punkte und Leben zuruecksetzen
new_game:
	clr.l	score
	move.w	#MAXEN,maxen		; 0.125: Grundenergie (jeder Geheimraum +2, hoechstens MAXEN2)
	clr.w	abil			; 0.93: Faehigkeiten werden im Spiel gefunden
	clr.w	doorhelp		; 0.96: Tuer-Tafel einmal je Spiel
	clr.l	talperm			; 0.129: Runen-Reihenfolge je Spiel neu
	clr.w	flysaved		; 0.129: Laufwaffe vor dem Flug noch nicht gemerkt
	ifd	STARTLEVEL
	move.w	#$3f,abil		; Testfassungen ab spaeterem Level: alles schon gefunden
	endif
	ifd	ALLABIL
	move.w	#$3f,abil
	endif
	ifd	NOSHIELD
	bclr	#4,abil+1
	endif
	ifd	NOSJ
	bclr	#0,abil+1
	endif
	clr.w	crystot
	clr.w	nsat
	ifd	SATTEST			; 0.121 Test: mit vier Satelliten starten
	move.w	#4,nsat
	endif
	clr.w	podlvl
	clr.w	capcnt
	move.w	diff,d0			; Schwierigkeit: Leben, Feuerpausen der Gegner (0.149: nur Normal 1 / Schwer 2)
	add.w	d0,d0
	lea	difftab-2,a0
	move.w	(a0,d0.w),lives
	ifd	TLIVES			; 0.131 Test: mit TLIVES Leben starten
	move.w	#TLIVES,lives
	endif
	move.w	4(a0,d0.w),d_turret
	move.w	8(a0,d0.w),d_drone

	move.w	#1,weaplvl
	clr.w	wtype
	ifd	TESTLASER
	move.w	#1,wtype
	move.w	#2,weaplvl
	endif
	ifd	TESTWAVE
	move.w	#2,wtype
	move.w	#3,weaplvl
	endif
	ifd	TESTBNC
	move.w	#3,wtype
	move.w	#3,weaplvl
	endif
	ifd	TESTMIS
	move.w	#4,wtype
	move.w	#3,weaplvl
	endif
	move.w	#1,bombs		; 0.103 (soleil0815): am Anfang hoechstens eine Bombe, mehr gibt es spaeter
	rts

;-----------------------------------------------------------------------------
; Schaden: d0 = Energieverlust
hurt:
	ifd	HURTCNT			; Testfassung (0.164): jeder Treffer-Versuch zaehlt in die Punkte (sichere Stellen finden)
	addq.l	#1,score
	move.w	#1,scoredirty
	endif
	ifd	GOD			; Testfassung: unverwundbar (Sichtpruefung der Level)
	rts
	endif
	ifd	TSEQF			; Durchspiel-Test: unverwundbar nur, bis der Ablauf startet (Warten an der Startstelle)
	cmp.w	#2,tseqon
	bne.s	.no
	endif
	tst.w	gstate
	bne.s	.no
	tst.w	invuln
	bne.s	.no
	tst.w	shieldt			; Schutzschild haelt alles ab
	bne.s	.no
	tst.w	dasht			; 0.97 (soleil0815): im Dash unverwundbar - man kann durch Bosse und Schuesse
	bne.s	.no			; hindurchsausen (Seitenwechsel im Bosskampf)
	move.w	d0,hurtd		; 0.131 (soleil0815: "im Tal ohne Waffe waere das unfair"): wer sich nicht wehren kann,
	bsr	tal_noweap		; bekommt den alten Schaden (Normal +0, Schwer +1) und die alte Schonzeit
	sne	hurtsoft
	move.w	hurtd,d0
	add.w	diff,d0			; 0.130 (soleil0815: "auf hart merke ich ueberhaupt keinen Unterschied"): Normal +1,
	tst.b	hurtsoft		; Schwer +2 je Treffer (vorher Normal +0, Schwer +1)
	beq.s	.dn
	subq.w	#1,d0
	bra.s	.dn2
.dn:	cmp.w	#4,hurtd		; 0.164n (soleil0815: "schwerer wuerde man es machen, wenn man mehr Schaden bekommt"):
	bhi.s	.dn2			; gewoehnliche Treffer (Schuss, Zusammenstoss, Glut, Stacheln) noch +1 - Bosse, Feuerwand
	addq.w	#1,d0			; und Zwischenbosse bleiben, wie sie sind (dort fehlte Lesbarkeit, nicht Haerte)
.dn2:	sub.w	d0,energy
	move.w	d1,-(sp)		; 0.130: unverwundbar danach - Normal 1 s, Schwer 0,8 s
	move.w	diff,d1			; (0.99: 75 Bilder fuer alle)
	add.w	d1,d1
	move.w	.ivt-2(pc,d1.w),invuln
	tst.b	hurtsoft
	beq.s	.ivs
	move.w	#75,invuln		; Tal ohne Waffe: alte Schonzeit
.ivs:	move.w	(sp)+,d1
	bra.s	.ivd
.ivt:	dc.w	50,40
.ivd:
	cmp.w	#3,d0			; harter Treffer: man spuert ihn
	blt.s	.dw
	cmp.w	#5,shake
	bge.s	.dw
	move.w	#5,shake
.dw:
	move.w	#1,sndhurt
	move.w	#-40,vy
	clr.w	onground
	move.w	#1,endirty		; 0.164n: nur der Energiebalken neu (vorher die ganze Leiste je Treffer)
	tst.w	energy
	bgt.s	.no
	move.w	#1,huddirty
	bra	lose_life
.no:	rts

lose_life:
	ifd	GOD			; Testfassung: unverwundbar (Sichtpruefung der Level)
	rts
	endif
	ifd	TSEQF
	cmp.w	#2,tseqon
	beq.s	.tq
	rts
.tq:
	endif
	cmp.w	#4,gstate		; 0.164: schon in der Sterbe-Sequenz - nie zweimal ein Leben abziehen
	beq.s	.dbl
	clr.w	energy
	clr.w	shieldt
	tst.w	podlvl			; ein Leben weg: der Pod verliert eine Ausbaustufe
	beq.s	.np
	subq.w	#1,podlvl
.np:
	tst.w	nsat
	beq.s	.ns
	subq.w	#1,nsat
.ns:					; 0.69: kein Pflicht-Satellit mehr im Flug (R-Type: erst erkaempfen)
.ns2:					; 0.81 (soleil0815): Tod fuellt die Bomben NICHT mehr auf (sonst Boss zu leicht)
	cmp.w	#1,weaplvl
	ble.s	.wl
	tst.w	camlock			; 0.111: in der Boss-Arena nie unter Stufe 2
	beq.s	.wsb
	cmp.w	#2,weaplvl
	ble.s	.wl
.wsb:	subq.w	#1,weaplvl
.wl:
	move.w	#1,huddirty
	subq.w	#1,lives
	; ---- Sterbe-Sequenz: Held zerplatzt in einer Explosionskette, dann erst geht es weiter ----
	move.w	msgidx,deathmsg
	tst.w	msgtime
	beq.s	.dm
	move.w	msgback,deathmsg
.dm:	move.w	#9,msgidx
	clr.w	msgtime
	move.l	hx,d0
	asr.l	#4,d0
	move.w	d0,deathx
	move.l	hy,d0
	asr.l	#4,d0
	move.w	d0,deathy
	move.w	#4,gstate
	clr.w	gtimer
	tst.w	lmode			; 0.109 (soleil0815: "coolere Sterbeanimation, mit Schrei"): zu Fuss erst taumeln,
	bne.s	.dfl			; Funken, zusammensacken - dann zerplatzt die Ruestung (death_seq)
	move.w	#1,sndscream
	move.w	#6,shake
	rts
.dfl:	move.w	#28,shake
	bra	death_burst
.dbl:	rts

; 0.109: Sterbe-Ablauf zu Fuss (gtimer, 25 je Sekunde): 0-23 Held flackert, Funken spruehen aus dem Anzug, ab 10 sackt
; er in die Hocke; bei 24 zerplatzt die Ruestung (Explosion, gezackte Metallsplitter, Beben), danach Nachexplosionen
death_seq:
	move.w	gtimer,d0
	cmp.w	#24,d0
	beq.s	.shat
	bgt.s	.late
	cmp.w	#10,d0
	bne.s	.ns
	moveq	#12,d1			; Hocke
	tst.w	facing
	beq.s	.nf
	add.w	#13,d1
.nf:	move.w	d1,heroframe
.ns:	and.w	#3,d0
	bne.s	.x
	move.w	rnd,d2
	move.w	d2,d0
	and.w	#15,d0
	add.w	deathx,d0
	addq.w	#8,d0
	lsr.w	#4,d2
	and.w	#15,d2
	move.w	deathy,d1
	add.w	d2,d1
	addq.w	#6,d1
	move.w	#2,shake
	bra	spawn_spark
.x:	rts
.shat:	move.w	deathx,d0
	addq.w	#8,d0
	move.w	deathy,d1
	addq.w	#8,d1
	bsr	spawn_expl
	move.w	deathx,d0
	add.w	#16,d0
	move.w	deathy,d1
	add.w	#12,d1
	move.b	#1,debkind
	moveq	#5,d3
.sh:	movem.w	d0-d1/d3,-(sp)
	bsr	spawn_debris
	movem.w	(sp)+,d0-d1/d3
	addq.w	#3,d0
	subq.w	#3,d1
	dbf	d3,.sh
	clr.b	debkind
	move.w	#16,shake
	move.w	#1,boomstate
	rts
.late:	cmp.w	#56,d0
	bgt.s	.x
	and.w	#15,d0
	bne.s	.x
	bra	death_burst

respawn:
	tst.w	chaseend		; 0.109 (soleil0815: "nach dem Tod muss die Feuerwand weg sein"): Bild und Schaden aus,
	beq.s	.nch			; das Ereignis wird wieder scharf - sie kommt erst, wenn man den Ausloeser
	clr.w	chaseend		; erneut erreicht
	move.l	chaseev,d0
	beq.s	.nch
	move.l	d0,a0
	clr.b	(a0)
	clr.l	chaseev
.nch:	tst.w	camlock			; 0.111: in der Boss-Arena (auch nach Continue) mindestens Stufe 2
	beq.s	.nca
	cmp.w	#2,weaplvl
	bge.s	.nca
	move.w	#2,weaplvl
	move.w	#1,huddirty
.nca:	move.l	safex,hx
	move.l	safey,hy
	tst.w	camlock
	beq.s	.s2
	moveq	#0,d0
	move.w	v_ax,d0
	addq.w	#8,d0
	lsl.l	#4,d0
	move.l	d0,hx
	move.l	#(24*16-FEET-8)<<4,hy
.s2:	tst.w	lmode
	beq.s	.s3
	bsr	fly_spawn		; Fluglevel: freien Platz suchen statt im Fels zu erscheinen
	move.w	#110,crtime		; 0.127 (soleil0815: "nach dem Tod Satelliten weg"): bald kommt ein Kapseltraeger
.s3:
	clr.w	vx
	clr.w	vy
	move.w	maxen,energy
	move.w	#150,invuln
	move.w	#1,huddirty
	rts

death_burst:
	move.w	gtimer,d2
	lsr.w	#1,d2
	and.w	#$1c,d2
	lea	dbtab(pc),a1
	move.w	deathx,d0
	addq.w	#8,d0
	add.w	(a1,d2.w),d0
	move.w	deathy,d1
	addq.w	#8,d1
	add.w	2(a1,d2.w),d1
	bra	spawn_expl
dbtab:	dc.w	0,0,-14,-10,12,6,-8,12,14,-12,0,-4,-10,2,8,-8

; Kurzmeldung in der Statusleiste: d1 = Nummer
flash_msg:
	tst.w	msgtime
	bne.s	.k
	move.w	msgidx,msgback
.k:	move.w	d1,msgidx
	move.w	#110,msgtime
	move.w	#1,huddirty
	rts

;-----------------------------------------------------------------------------
; Punkte: d0.l addieren
add_score:
	ifd	PERF
	rts
	endif
	ifd	WINLOG
	rts
	endif
	add.l	d0,score
	move.w	#1,scoredirty
	rts

;-----------------------------------------------------------------------------
; Explosion: d0 = x, d1 = y (Pixel)
spawn_expl:
	lea	expls,a0
	moveq	#NEXPL-1,d2
.f:	tst.w	6(a0)
	beq.s	.ok
	addq.l	#8,a0
	dbf	d2,.f
	rts
.ok:	move.w	d0,(a0)
	move.w	d1,2(a0)
	clr.w	4(a0)
	move.w	#1,6(a0)
	move.w	#1,boomstate
	cmp.w	#4,shake		; 0.89: nur ein kurzes, leichtes Beben
	bge.s	.sk
	move.w	#4,shake
.sk:	rts

;-----------------------------------------------------------------------------
; 0.62: Kettenexplosion - d0/d1 Mitte, zuendet nacheinander an mehreren Stellen (Art 3 = wartet noch)
; d4 = Anzahl Nachexplosionen (1..5). Zerstoert d0-d3/a0.
spawn_chain:
	movem.l	d4-d6,-(sp)
	subq.w	#1,d4
	lea	.ofs(pc),a1
	moveq	#5,d6			; Startverzoegerung
.l:	lea	expls,a0
	moveq	#NEXPL-1,d2
.f:	tst.w	6(a0)
	beq.s	.ok
	addq.l	#8,a0
	dbf	d2,.f
	bra.s	.x
.ok:	move.w	d0,d5
	add.w	(a1)+,d5
	move.w	d5,(a0)
	move.w	d1,d5
	add.w	(a1)+,d5
	move.w	d5,2(a0)
	move.w	d6,d5
	neg.w	d5
	move.w	d5,4(a0)
	move.w	#3,6(a0)
	addq.w	#5,d6
	dbf	d4,.l
.x:	movem.l	(sp)+,d4-d6
	cmp.w	#14,shake
	bge.s	.sk
	move.w	#14,shake
.sk:	rts
.ofs:	dc.w	-16,-12, 14,6, -6,14, 18,-14, -20,8

; 0.73 kleine Explosion (Art 4): kleine Gegner und Superwaffe - halbe Groesse, kurzer Knall, kaum Beben
spawn_sexpl:
	lea	expls,a0
	moveq	#NEXPL-1,d2
.f:	tst.w	6(a0)
	beq.s	.ok
	addq.l	#8,a0
	dbf	d2,.f
	rts
.ok:	move.w	d0,(a0)
	move.w	d1,2(a0)
	clr.w	4(a0)
	move.w	#4,6(a0)
	tst.w	boomstate		; 0.87: kleiner Gegner - kurzer, leichter Knall (grosser Knall hat Vorrang)
	bne.s	.sk
	move.w	#2,boomstate
.sk:	rts				; 0.89: kein Beben mehr bei kleinen Gegnern (soleil0815: "da faengt es an zu zittern")

; Funken (klein, ohne Knall und Beben): nutzen die Explosions-Plaetze mit Art 2,
; hoechstens die Haelfte der Plaetze
spawn_spark:
	lea	expls,a0
	moveq	#NEXPL/2-1,d2
.f:	tst.w	6(a0)
	beq.s	.ok
	addq.l	#8,a0
	dbf	d2,.f
	rts
.ok:	move.w	d0,(a0)
	move.w	d1,2(a0)
	clr.w	4(a0)
	move.w	#2,6(a0)
	rts

;-----------------------------------------------------------------------------
; Gegnerschuss: d0 = x, d1 = y (Pixel), d2 = dx, d3 = dy (1/4 Pixel je Bild)
spawn_fire:
	; 0.164 (soleil0815: "bei hohem Gegneraufkommen bricht die Framerate ein - wenn du Gegner rausnehmen musst, damit
	; die Leistung stabil bleibt, dann mach es"): ausserhalb der Boss-Arena hoechstens FIRECAP Gegnerschuesse
	; zugleich, nach einem verlorenen Bild (ovlt, 1 s) nur FIRECAPLO - neue Schuesse fallen dann einfach weg
	tst.w	camlock
	bne.s	.all
	movem.l	d5-d6,-(sp)
	lea	fires,a0
	moveq	#NFIRE-1,d4
	moveq	#0,d5
.cnt:	tst.w	8(a0)
	beq.s	.c0
	addq.w	#1,d5
.c0:	lea	10(a0),a0
	dbf	d4,.cnt
	moveq	#FIRECAP,d6
	tst.w	ovlt
	beq.s	.c1
	moveq	#FIRECAPLO,d6
.c1:	cmp.w	d6,d5
	movem.l	(sp)+,d5-d6
	blo.s	.all
	clr.w	firetype
	rts
.all:	lea	fires,a0
	moveq	#NFIRE-1,d4
.f:	tst.w	8(a0)
	beq.s	.ok
	lea	10(a0),a0
	dbf	d4,.f
	rts
.ok:	lsl.w	#2,d0
	move.w	d0,(a0)
	lsl.w	#2,d1
	move.w	d1,2(a0)
	move.w	d2,4(a0)
	move.w	d3,6(a0)
	move.w	firetype,d4		; Schussform 1..5 (0 = Feuerball)
	bne.s	.t
	moveq	#1,d4
.t:	move.w	d4,8(a0)
	clr.w	firetype
	lsr.w	#2,d0			; 0.86: Schussgeraeusch nur, wenn der Schuetze im Bild ist
	sub.w	camx,d0
	cmp.w	#-16,d0
	blt.s	.q
	cmp.w	#336,d0
	bge.s	.q
	lsr.w	#2,d1
	sub.w	camy,d1
	cmp.w	#-16,d1
	blt.s	.q
	cmp.w	#GH+16,d1
	bge.s	.q
	move.w	#1,sndefire
.q:	rts

;-----------------------------------------------------------------------------
; 0.144: Gegner a2 in Gefahr? (zu Fuss) Steckt er in einer Gefahrenkachel (Saeure/Lava/Stacheln - wie beim Helden;
; ein Becken ohne Strom ist sicher) oder in der laufenden Feuerwand, stirbt er (Explosion, Punkte wie beim Abschuss).
; Zwischenboss und Alarmsirene ausgenommen. Alle 4 Bilder, je Gegner versetzt. Aendert keine Register.
enemy_hazard:
	tst.w	lmode
	bne	.x0
	cmp.l	guardp,a2
	beq	.x0
	cmp.w	#10,E_TYPE(a2)
	beq	.x0
	movem.l	d0-d7/a0-a1,-(sp)
	move.w	E_X(a2),d4
	asr.w	#2,d4
	addq.w	#8,d4			; Mitte
	move.w	E_Y(a2),d5
	add.w	#12,d5			; unterer Teil des Koerpers
	tst.w	chaseend		; Feuerwand: dieselbe Saeule, die auch den Helden trifft
	beq.s	.nw
	move.w	chasex,d0
	lsr.w	#1,d0
	sub.w	d4,d0
	cmp.w	#-20,d0
	blt.s	.nw
	cmp.w	#WALLTR,d0
	bgt.s	.nw
	move.w	d5,d0
	sub.w	chasey,d0
	cmp.w	#-WALLHT,d0
	blt.s	.nw
	cmp.w	#40,d0
	ble.s	.die
.nw:	move.w	frame,d0		; Kacheln nur alle 4 Bilder (je Gegner versetzt)
	move.l	a2,d1
	lsr.w	#5,d1
	add.w	d1,d0
	and.w	#3,d0
	bne.s	.x
	move.w	d4,d0
	move.w	d5,d1
	bsr	tileflags
	btst	#3,d3
	beq.s	.x
	btst	#7,d3			; Wasser/Saeure: im Becken ohne Strom sicher
	beq.s	.die
	move.w	d4,d0
	bsr	pool_safe_x
	bne.s	.x
.die:	move.w	#1,hazkill
	bsr	enemy_killed
	clr.w	hazkill
.x:	movem.l	(sp)+,d0-d7/a0-a1
.x0:	rts

;-----------------------------------------------------------------------------
; Gegner besiegt (a2): Explosion, Punkte, ab und zu Waffen-Kapsel
enemy_killed:
	movem.l	d0-d7/a0-a1,-(sp)
	clr.w	E_ALIVE(a2)
	cmp.w	#10,E_TYPE(a2)		; 0.65: Sirene zerschossen -> ihre Alarmzone ist still
	bne.s	.nsir
	move.w	E_GROUP(a2),d0
	beq.s	.nsir
	clr.w	E_GROUP(a2)		; (keine Formation im Fluglevel)
	lea	evdone,a0
	st	-1(a0,d0.w)
	moveq	#43,d1
	bsr	flash_msg
	move.w	#10,shake
.nsir:
	bsr	esize
	move.w	E_X(a2),d0
	asr.w	#2,d0
	move.w	E_Y(a2),d1
	add.w	d5,d1
	sub.w	#32,d1
	; 0.72 (soleil0815): normale Gegner zerfallen nur in Teile - kein Feuer. Nur der Waechter explodiert (alte Explosion).
	cmp.l	guardp,a2
	bne.s	.small
	bsr	spawn_expl
	movem.w	d0-d1,-(sp)
	moveq	#5,d4
	move.w	#8,flashcnt
	bsr	spawn_chain
	movem.w	(sp)+,d0-d1
.small:	cmp.l	guardp,a2		; 0.73 (soleil0815): kleine Gegner - kleine Explosion statt Splitter
	beq.s	.nosm
	tst.w	lmode			; 0.108 (soleil0815: "zerfallen in viereckige Bloecke"): Kriecher und Waechter im
	bne.s	.sm1			; Lauflevel explodieren richtig - Feuerball, dazu Metallsplitter (keine Rechtecke)
	cmp.w	#2,E_TYPE(a2)
	bhi.s	.sm1
	movem.w	d0-d1,-(sp)
	bsr	spawn_expl
	movem.w	(sp)+,d0-d1
	movem.w	d0-d1,-(sp)
	add.w	#10,d0
	addq.w	#4,d1			; Oberkoerper (nicht im Boden - dort verschwinden Splitter sofort)
	move.b	#1,debkind
	bsr	spawn_debris
	addq.w	#8,d0
	bsr	spawn_debris
	subq.w	#6,d1
	bsr	spawn_debris
	clr.b	debkind
	move.w	#2,shake
	movem.w	(sp)+,d0-d1
	bra.s	.nosm
.sm1:
	add.w	#8,d0
	add.w	#12,d1
	bsr	spawn_sexpl
.nosm:
	move.w	E_TYPE(a2),d0
	mulu.w	#50,d0
	add.w	#50,d0
	ext.l	d0
	bsr	add_score
	cmp.l	guardp,a2		; 0.130 (soleil0815: "eine Belohnung fuer so einen Extra-Boss, aber der muss knackig sein"):
	bne.s	.ngr			; der Zwischenboss zu Fuss laesst ein Extraleben fallen
	tst.w	lmode
	bne.s	.ngr
	lea	picks,a0
	moveq	#NPICK-1,d2
.gf:	tst.w	6(a0)
	beq.s	.gok
	addq.l	#8,a0
	dbf	d2,.gf
	bra	.nd
.gok:	moveq	#3,d0
	bra	.kt
.ngr:	tst.w	lmode		; Fluglevel: Extras nur fuer ganze Formationen
	beq.s	.run
	tst.w	skyfly			; 0.114: Sky Raid - der Kapseltraeger laesst seine Kapsel fallen
	bne.s	.kcr
	cmp.w	#4,lv_boss		; 0.127: Ore Belt - der Erzfrachter auch
	bne.s	.ncr
.kcr:
	cmp.w	#3,E_TYPE(a2)		; 0.121 (soleil0815: "ein groesserer Gegner, dafuer gibt es ein Extra"): auch die
	beq.s	.fpk			; Waechter (Bio-Kreuzer, Kanonenboot) lassen eine Kapsel fallen
.ncr:	tst.w	E_GROUP(a2)
	beq	.nd
	ifnd	TFORM			; Test: jeder Abschuss aus einer Formation zaehlt als ganze Formation
	bsr	group_alive
	bne	.nd
	endif
	move.l	#2000,d0
	bsr	add_score
	moveq	#18,d1
	bsr	flash_msg
	cmp.w	#4,lv_boss		; 0.131 (soleil0815: "im zweiten Flugabschnitt zwei, drei Leben einsammeln"): im Ore
	bne.s	.fpk			; Belt bringt jede vierte ganz abgeschossene Formation ein Extraleben (14 Formationen -
	addq.w	#1,orefc		; wer gut fliegt, holt bis zu drei Leben zurueck)
	move.w	orefc,d0
	ifnd	TOREALL			; Test: jede Formation
	and.w	#3,d0
	bne.s	.fpk
	endif
	move.w	#1,ore1up
.fpk:	lea	picks,a0
	moveq	#NPICK-1,d2
.ff:	tst.w	6(a0)
	beq.s	.fok
	addq.l	#8,a0
	dbf	d2,.ff
	bra	.nd
.fok:	tst.w	ore1up			; 0.131: Extraleben aus der Formation
	beq.s	.fo1
	clr.w	ore1up
	moveq	#3,d0
	bra	.kt
.fo1:	moveq	#7,d0			; 0.115 (soleil0815): nach einem Absturz zuerst das zurueck, was fehlt -
	tst.w	podlvl			; erst der Pod, dann zwei Satelliten, sonst der Reihe nach
	beq	.kt
	moveq	#5,d0
	cmp.w	#2,nsat
	blt	.kt
	move.w	formcnt,d0		; der Reihe nach: Satellit, Plasma, Satellit, Laser, Energie, Welle
	addq.w	#1,formcnt
	and.l	#$ffff,d0
	divu.w	#8,d0
	swap	d0
	lea	.ftab(pc),a1
	move.b	(a1,d0.w),d0
	ext.w	d0
	cmp.w	#7,d0
	bne.s	.np7
	cmp.w	#3,podlvl		; Pod voll ausgebaut: stattdessen ein Satellit
	blt.s	.kt
	moveq	#5,d0
.np7:	cmp.w	#5,d0
	bne.s	.kt
	cmp.w	#MAXSAT,nsat
	blt.s	.kt
	moveq	#4,d0
	bra.s	.kt
.ftab:	dc.b	7,5,4,7,12,9,7,6	; erst der Pod, dann Satelliten und Waffen im Wechsel, Lenkraketen, einmal ein Schild
.run:	tst.w	hazkill			; 0.164k (soleil0815: "Rebound schwimmt im Wasser, Wavegun-Munition in der Saeure"):
	bne	.nd			; wer in Saeure, Lava oder Strom stirbt, laesst nichts fallen (es schwebte darin)
	movem.l	d0-d3/a0-a1,-(sp)	; ... auch wer im Wasser/Saeure-Becken steht, wenn er getroffen wird
	move.w	E_X(a2),d0
	asr.w	#2,d0
	addq.w	#8,d0
	move.w	E_Y(a2),d1
	add.w	#12,d1
	bsr	tileflags
	btst	#3,d3
	movem.l	(sp)+,d0-d3/a0-a1
	bne	.nd
	btst	#4,abil+1		; 0.115 (soleil0815): Aegis laedt sich nicht mehr von selbst - jeder 4. besiegte
	beq.s	.nce			; Gegner laesst eine Energiezelle fallen, solange der Schutz nicht voll ist
	tst.w	shcd
	beq.s	.nce
	addq.w	#1,cellk
	cmp.w	#4,cellk
	blt.s	.nce
	clr.w	cellk
	lea	picks,a0
	moveq	#NPICK-1,d2
.cf:	tst.w	6(a0)
	beq.s	.cok
	addq.l	#8,a0
	dbf	d2,.cf
	bra.s	.nce
.cok:	move.w	#13,(a0)
	move.w	E_X(a2),d0
	asr.w	#2,d0
	addq.w	#8,d0
	move.w	d0,2(a0)
	move.w	E_Y(a2),4(a0)
	move.w	#1,6(a0)
	bra	.nd
.nce:	addq.w	#1,killcnt
	moveq	#11,d2			; 0.130 (soleil0815: "weniger Geschenke"): Waffenkapsel jeder 11. besiegte Gegner -
					; 0.164w (soleil0815: "Hard muss anders hart werden", Items bleiben): auch auf Schwer
	cmp.w	killcnt,d2
	bgt	.nd
	clr.w	killcnt
	bsr	tal_noweap		; 0.149 (soleil0815: "im Tal bekomme ich eine Laserwaffe - Quark"): ohne Waffe keine Kapsel
	bne	.nd
	lea	picks,a0		; Waffen-Kapsel fallen lassen
	moveq	#NPICK-1,d2
.f:	tst.w	6(a0)
	beq.s	.ok
	addq.l	#8,a0
	dbf	d2,.f
	bra.s	.nd
.ok:	moveq	#4,d0			; Plasma- oder Laser-Kapsel, bei voller Waffe ein Satellit
	btst	#2,rnd+1
	beq.s	.k0
	moveq	#6,d0
.k0:	btst	#4,rnd+1
	beq.s	.k1
	moveq	#10,d0			; Abprall
	btst	#1,rnd+1
	beq.s	.k1
	moveq	#8,d0			; Wellenwerfer
.k1:	tst.w	lmode			; 0.130 (soleil0815: "ein Schild, wo man es gar nicht braucht"): zu Fuss faellt kein
	beq.s	.kt			; Schild mehr aus Gegnern - es liegt vor Hinterhalt und Boss (gen.py)
	addq.w	#1,capcnt		; im Flug: jede dritte Kapsel ist ein Schutzschild
	cmp.w	#3,capcnt
	blt.s	.k2
	clr.w	capcnt
	moveq	#9,d0
	bra.s	.kt
.k2:
	beq.s	.kt
	cmp.w	#3,weaplvl
	blt.s	.kt
	cmp.w	#MAXSAT,nsat
	bge.s	.kt
	moveq	#5,d0
.kt:	move.w	d0,(a0)
	move.w	E_X(a2),d0
	asr.w	#2,d0
	addq.w	#8,d0
	move.w	d0,2(a0)
	move.w	E_Y(a2),d0
	move.w	d0,4(a0)
	move.w	#1,6(a0)
.nd:	movem.l	(sp)+,d0-d7/a0-a1
	rts

; Lebt noch ein Mitglied der Formation von a2? -> Z=0 wenn ja
group_alive:
	movem.l	d1-d2/a0,-(sp)
	move.w	E_GROUP(a2),d1
	lea	enemies,a0
	move.w	#NENEMY-1,d2
.l:	tst.w	E_ALIVE(a0)
	beq.s	.n
	cmp.w	E_GROUP(a0),d1
	beq.s	.yes
.n:	lea	ESIZE(a0),a0
	dbf	d2,.l
	moveq	#0,d1
	bra.s	.x
.yes:	moveq	#1,d1
.x:	movem.l	(sp)+,d1-d2/a0
	tst.w	d1
	rts

; Ein Mitglied ist entkommen: Formation gilt nicht mehr
group_break:
	movem.l	d1-d2/a0,-(sp)
	move.w	E_GROUP(a2),d1
	beq.s	.x
	lea	enemies,a0
	move.w	#NENEMY-1,d2
.l:	cmp.w	E_GROUP(a0),d1
	bne.s	.n
	clr.w	E_GROUP(a0)
.n:	lea	ESIZE(a0),a0
	dbf	d2,.l
.x:	movem.l	(sp)+,d1-d2/a0
	rts

; Flieger an der Wand zerschellt (ohne Punkte und Extras)
crash_enemy:
	movem.l	d0-d7/a0-a1,-(sp)
	clr.w	E_ALIVE(a2)
	bsr	group_break
	move.w	E_X(a2),d0
	asr.w	#2,d0
	move.w	E_Y(a2),d1
	subq.w	#6,d1
	bsr	spawn_expl
	movem.l	(sp)+,d0-d7/a0-a1
	rts

;-----------------------------------------------------------------------------
; Treffer eines Schusses pruefen: d0 = x, d1 = y (Pixel) -> Z=0 wenn Treffer
bullet_hit:
	movem.l	d2-d7/a1-a3,-(sp)
	tst.w	hbfr			; 0.131 (soleil0815: "Performance, gleich richtig"): Trefferboxen der aktiven Gegner
	bpl.s	.hok			; nur einmal je Bild berechnen (vorher fuer jeden Schuss und jeden Gegner neu -
	bsr	hb_build		; im Flug mit Pod und Satelliten bis zu 60 % eines Bildes)
.hok:	move.w	d1,d2			; 0.131: nur die Gegner im eigenen Band (32 Pixel hoch) pruefen
	sub.w	hbyb,d2
	bmi	.boss
	lsr.w	#5,d2
	cmp.w	#HBN,d2
	bhs	.boss
	lea	hbcnt,a1
	moveq	#0,d7
	move.b	(a1,d2.w),d7
	beq	.boss
	subq.w	#1,d7
	mulu.w	#HBL,d2
	lea	hblist,a3
	add.w	d2,a3
.e:	moveq	#0,d2
	move.b	(a3)+,d2		; Nummer der Box -> * 12
	move.w	d2,d3
	add.w	d2,d2
	add.w	d3,d2
	lsl.w	#2,d2
	lea	hbox,a1
	add.w	d2,a1
	cmp.w	(a1),d0
	blt.s	.n
	cmp.w	2(a1),d0
	bgt.s	.n
	cmp.w	4(a1),d1
	blt.s	.n
	cmp.w	6(a1),d1
	bgt.s	.n
	move.l	8(a1),a2
	tst.w	E_ALIVE(a2)
	beq.s	.n
	; Treffer
	tst.w	E_ARMOR(a2)		; 0.92: Panzer vorn? (Kaefer laeuft auf den Helden zu)
	ble.s	.nar
	move.l	hx,d4
	asr.l	#4,d4
	add.w	#16,d4
	move.w	E_X(a2),d5
	asr.w	#2,d5
	add.w	#16,d5
	sub.w	d5,d4			; d4 < 0: Held links vom Kaefer
	move.w	E_VX(a2),d5
	eor.w	d4,d5			; gleiches Vorzeichen = Kaefer schaut zum Helden
	bmi.s	.nar
	move.w	#1,sndping		; Pling - abgeprallt
	movem.l	d0-d1/a1-a2,-(sp)
	subq.w	#8,d0			; 0.106: Funken statt Explosion
	subq.w	#6,d1
	bsr	spawn_spark
	movem.l	(sp)+,d0-d1/a1-a2
	subq.w	#1,E_ARMOR(a2)		; der Panzer bricht nach ARMHP Treffern - die Platte fliegt in Stuecken weg,
	bgt	.hit			; der Gegner rast rot gluehend los
	move.w	#-1,E_ARMOR(a2)
	move.w	#1,sndclink
	move.w	#4,E_FLASH(a2)
	movem.l	d0-d1/a1-a2,-(sp)
	move.b	#1,debkind		; 0.108: Metallsplitter der Platte
	subq.w	#8,d1
	bsr	spawn_debris
	subq.w	#6,d0
	bsr	spawn_debris
	add.w	#12,d0
	bsr	spawn_debris
	addq.w	#6,d1
	bsr	spawn_debris
	clr.b	debkind
	movem.l	(sp)+,d0-d1/a1-a2
	move.w	E_VX(a2),d4
	asl.w	#1,d4
	move.w	d4,E_VX(a2)
	bra	.hit
.nar:	move.w	#6,E_FLASH(a2)
	move.w	#1,sndhit
	cmp.l	guardp,a2		; 0.140: Flug-Waechter - Schadensblitz an der Einschlagstelle, Balken neu
	bne.s	.nsg
	tst.w	skyfly
	beq.s	.nsg
	move.w	#1,huddirty
	movem.l	d0-d1/a1-a2,-(sp)
	subq.w	#8,d0
	subq.w	#6,d1
	bsr	spawn_spark
	movem.l	(sp)+,d0-d1/a1-a2
.nsg:	bsr	bul_dmg			; 0.125: Schaden je Waffe (Abprall und Raketen 2)
	sub.w	d4,E_HP(a2)
	bgt	.hit
	bsr	enemy_killed
	bra.s	.hit
.n:	dbf	d7,.e
	; Boss
.boss:	cmp.w	#1,bstate
	bne.s	.miss
	tst.w	bentry
	bne.s	.miss
	tst.w	bhide			; 0.114: abgetaucht
	bne.s	.miss
	move.w	bx,d2
	add.w	#8,d2
	cmp.w	d2,d0
	blt.s	.miss
	add.w	bw,d2
	cmp.w	d2,d0
	bgt.s	.miss
	move.w	by,d2
	addq.w	#8,d2
	cmp.w	d2,d1
	blt.s	.miss
	add.w	bh,d2
	sub.w	#10,d2
	cmp.w	d2,d1
	bgt.s	.miss
	tst.w	addsup			; 1.0 (soleil0815: "erst die Helfer weg, solange kein Schaden am Boss"): waehrend
	bne.s	.bcl			; das Drehbuch auf die Helfer wartet, prallt alles ab
	tst.w	bopen		; geschlossen: Panzer - nur jeder vierte Treffer zaehlt, kein Aufblitzen
	bne.s	.bdam
.bcl:	move.w	frame,d2		; Abpraller: Funke + "Klonk" (hoechstens alle 4 Bilder)
	and.w	#3,d2
	bne.s	.nsp
	movem.l	d0-d1,-(sp)
	subq.w	#8,d0
	subq.w	#6,d1
	bsr	spawn_spark
	movem.l	(sp)+,d0-d1
	move.w	#2,sndclink		; 0.108: tiefer Panzerschlag (Boss)
.nsp:	tst.w	barmsg			; 0.97: einmal je geschlossener Phase sagen, dass gerade nur Panzer getroffen wird
	bne.s	.nsq
	move.w	#1,barmsg
	movem.l	d0-d1,-(sp)
	moveq	#58,d1
	bsr	flash_msg
	movem.l	(sp)+,d0-d1
.nsq:	bra	.hit			; 0.106 (soleil0815: "lernbare Bosse"): geschlossen zaehlt kein Treffer
.bdam:	move.w	bwinhit,d2		; 0.164x (soleil0815: "er schliesst nach genug Treffern - wirkt willkuerlich"): das
	cmp.w	bwincap,d2		; Fenster bleibt seine feste Zeit offen; ist sein Anteil erreicht, bruellt der Boss
	blt.s	.bw1			; einmal, weitere Treffer prallen ab (Funke + Klonk) - kein Schaden mehr
	move.w	frame,d2
	and.w	#3,d2
	bne	.hit
	movem.l	d0-d1,-(sp)
	subq.w	#8,d0
	subq.w	#6,d1
	bsr	spawn_spark
	movem.l	(sp)+,d0-d1
	move.w	#2,sndclink
	bra	.hit
.bw1:	move.w	#4,bflash
	move.w	#1,sndcore
	moveq	#10,d0
	bsr	add_score
	tst.w	lmode			; 0.97 (soleil0815: "wie bei Doom - Treffer lassen etwas fallen"): je 24 Treffer
	bne.s	.bd2			; am offenen Schwachpunkt faellt eine Bombe (wenn keine mehr) oder ein Herz
	addq.w	#1,bloot
	moveq	#60,d2			; 0.98: seltener (soleil0815: "immer wieder und immer wieder") - 0.130: alle 60
					; Treffer (0.164w: auf Schwer ebenso - vorher 80)
	cmp.w	bloot,d2
	bgt.s	.bd2
	clr.w	bloot
	moveq	#11,d2
	tst.w	bombs
	beq.s	.bl1
	moveq	#2,d2
	cmp.w	#8,energy
	bgt.s	.bd2
.bl1:	movem.l	d0-d1,-(sp)
	move.l	hx,d0			; vor dem Helden auf den Arenaboden
	asr.l	#4,d0
	add.w	#16,d0
	lsr.w	#4,d0
	moveq	#23,d1
	bsr	spawn_pick
	movem.l	(sp)+,d0-d1
	move.w	#1,huddirty		; 0.97: Lebensbalken des Bosses (0.131: nur zu Fuss - im Flug gibt es keinen,
.bd2:					; dort zeichnete jeder Treffer das ganze HUD neu)
	bsr	bul_dmg
	bsr	boss_weak		; 0.150: Lieblingswaffe des Bosses - doppelter Schaden
	move.w	bwinhit,d2		; 0.164x (soleil0815: "der Boss war relativ schnell tot"): der Anteil je Fenster zaehlt
	add.w	d4,d2			; jetzt den SCHADEN, nicht die Treffer - mit starker Waffe nahm ein Fenster sonst ein
	move.w	d2,bwinhit		; Vielfaches seines Anteils (ein Zwoelftel der Energie je Fenster)
	cmp.w	bwincap,d2
	blt.s	.bw3
	move.w	#1,sndroar		; Anteil erreicht: er bruellt einmal, weitere Treffer prallen ab
	ifd	WINLOG
	move.w	bspos,d2
	sub.w	wlopen,d2
	move.w	d2,wlt
	endif
.bw3:
	sub.w	d4,bhp			; 0.98: erst HUD merken, DANN abziehen - in 0.97 stand der Vergleich hinter dem
	bgt.s	.hit			; move, der Boss starb nie (soleil0815: "der will nicht sterben")
	move.w	#2,bstate		; Boss stirbt
	move.w	#1,sndbdie
	clr.w	btimer
.hit:	moveq	#1,d0			; Z=0
	movem.l	(sp)+,d2-d7/a1-a3
	rts
.miss:	moveq	#0,d0			; Z=1
	movem.l	(sp)+,d2-d7/a1-a3
	rts

; 0.131: Trefferboxen (links, rechts, oben, unten, Zeiger) aller aktiven Gegner - gilt, bis die Liste neu entsteht
hb_build:
	movem.l	d0-d2/d4-d7/a0-a2,-(sp)
	clr.w	hbfr
	lea	actlist,a0
	lea	hbox,a1
	moveq	#0,d6
	move.w	nact,d7
	beq.s	.x
	subq.w	#1,d7
.l:	move.l	(a0)+,a2
	tst.w	E_ALIVE(a2)
	beq.s	.nx
	move.w	E_X(a2),d0
	asr.w	#2,d0
	move.w	E_Y(a2),d1
	bsr	esize
	move.w	d0,(a1)+
	add.w	d4,d0
	move.w	d0,(a1)+
	move.w	d1,(a1)+
	add.w	d5,d1
	move.w	d1,(a1)+
	move.l	a2,(a1)+
	addq.w	#1,d6
.nx:	dbf	d7,.l
.x:	move.w	d6,nhb
	; Baender (je 32 Pixel, ab 32 ueber dem Bild): Index (Byte-Abstand in hbox) jeder Box in jedes beruehrte Band
	lea	hbcnt,a0
	lea	hbx0,a1			; 0.164v: je Band auch die waagerechte Ausdehnung der Boxen (links, rechts)
	lea	hbx1,a2
	moveq	#HBN-1,d0
.bc:	clr.b	(a0)+
	move.w	#$7fff,(a1)+
	move.w	#-$8000,(a2)+
	dbf	d0,.bc
	move.w	camy,d2
	sub.w	#32,d2
	move.w	d2,hbyb
	lea	hbox,a1
	moveq	#0,d5			; Nummer der Box
	subq.w	#1,d6
	bmi.s	.bx
.bl:	move.w	4(a1),d0
	sub.w	d2,d0
	bpl.s	.b1
	moveq	#0,d0
.b1:	lsr.w	#5,d0
	move.w	6(a1),d1
	sub.w	d2,d1
	bmi.s	.bn			; ganz oberhalb
	lsr.w	#5,d1
	cmp.w	#HBN,d0
	bhs.s	.bn			; ganz unterhalb
	cmp.w	#HBN-1,d1
	bls.s	.b2
	moveq	#HBN-1,d1
.b2:	lea	hbcnt,a0
	moveq	#0,d4
	move.b	(a0,d0.w),d4
	addq.b	#1,(a0,d0.w)
	move.w	d0,d7
	mulu.w	#HBL,d7
	add.w	d7,d4
	lea	hblist,a0
	move.b	d5,(a0,d4.w)
	move.w	d0,d7			; 0.164v: Band-Ausdehnung links/rechts nachfuehren
	add.w	d7,d7
	lea	hbx0,a0
	move.w	(a1),d4
	cmp.w	(a0,d7.w),d4
	bge.s	.m1
	move.w	d4,(a0,d7.w)
.m1:	lea	hbx1,a0
	move.w	2(a1),d4
	cmp.w	(a0,d7.w),d4
	ble.s	.m2
	move.w	d4,(a0,d7.w)
.m2:	addq.w	#1,d0
	cmp.w	d1,d0
	bls.s	.b2
.bn:	lea	12(a1),a1
	addq.w	#1,d5
	dbf	d6,.bl
.bx:	movem.l	(sp)+,d0-d2/d4-d7/a0-a2
	rts

; 0.125 (soleil0815: "ein Extra macht dich nie schwaecher"): Schaden eines Schusses -> d4. Grundwaffe 1,
; Abprall und Lenkraketen 2 (weniger Schuesse, langsamer - sonst schwaecher als der Plasma-Faecher).
; 0.130 (soleil0815: "Schwer wirklich anders"): Continues - 0.164w (soleil0815: "durch Wegnahme von Mitteln wird es
; nur frustrierend"): Normal und Schwer beide 3
set_conts:
	move.w	#NCONT,conts
	rts

; 0.130 (soleil0815: "die Mobs zerplatzen alle wie Seifenblasen"): Treffer je Gegner nach Schwierigkeit -
; Normal 1,5-fach, Schwer doppelt (aufgerundet). d1 = Grundwert -> d1
hpscale:
	move.w	d0,-(sp)
	move.w	diff,d0
	addq.w	#2,d0
	mulu.w	d0,d1
	addq.w	#1,d1
	lsr.w	#1,d1
	move.w	(sp)+,d0
	rts

; 0.150 (soleil0815: "mit der richtigen Waffe ist ein Boss viel schneller platt - und wenn man sie nicht hat, droppt
; er sie ab einem bestimmten Prozentsatz"): jeder Boss hat eine Lieblingswaffe (wtype 1 Laser, 2 Welle, 3 Abprall,
; 4 Lenkraketen; -1 = keine, der Leviathan nimmt den Superstrahl doppelt). Skorpion Abprall, Koloss Welle, Aal Laser,
; Erzfresser Laser, Nexus Heart Lenkraketen, Riesenroboter Laser.
bossfav:	dc.b	3,-1,2,1,1,4,1
	even
; d4 = Schaden -> verdoppelt, wenn die aktuelle Waffe die Lieblingswaffe ist
boss_weak:
	movem.l	d0/a0,-(sp)
	move.w	lv_boss,d0
	cmp.w	#6,d0
	bhi.s	.x
	lea	bossfav(pc),a0
	move.b	(a0,d0.w),d0
	ext.w	d0
	cmp.w	wtype,d0
	bne.s	.x
	add.w	d4,d4
.x:	movem.l	(sp)+,d0/a0
	rts
; beim Phasenwechsel (60 %): ohne Lieblingswaffe faellt ihre Kapsel vor dem Helden (Kapsel 4 + 2 x Waffe)
boss_dropfav:
					; 0.164x (soleil0815: "Bosskaempfe wie auf Normal, nur hart"): auch auf HARD
	move.w	lv_boss,d0
	cmp.w	#6,d0
	bhi.s	.x
	lea	bossfav(pc),a0
	move.b	(a0,d0.w),d2
	bmi.s	.x
	ext.w	d2
	cmp.w	wtype,d2
	beq.s	.x
	add.w	d2,d2
	addq.w	#4,d2
	move.l	hx,d0
	asr.l	#4,d0
	tst.w	lmode
	beq.s	.ft
	add.w	#40,d0			; im Flug: vor dem Gleiter auf seiner Hoehe
	lsr.w	#4,d0
	move.l	hy,d1
	asr.l	#4,d1
	lsr.w	#4,d1
	bra	spawn_pick
.ft:	add.w	#16,d0			; zu Fuss: Mitte des Helden; die Kapsel faellt 40 Pixel auf der dem Boss
	move.w	d0,d3			; abgewandten Seite, damit man sie sieht und holt (nie in den Boss oder
	move.w	bx,d1			; aus der Arena)
	move.w	bw,d4
	lsr.w	#1,d4
	add.w	d4,d1
	cmp.w	d1,d0
	bge.s	.rt
	sub.w	#48,d0
	bra.s	.cl
.rt:	add.w	#32,d0
.cl:	move.w	v_ax,d1
	addq.w	#8,d1
	cmp.w	d1,d0
	bge.s	.c1
	move.w	d1,d0
.c1:	add.w	#256,d1
	cmp.w	d1,d0
	ble.s	.c2
	move.w	d1,d0
.c2:	move.w	bx,d1			; laege sie im Boss: dann direkt unter den Helden
	sub.w	#16,d1
	cmp.w	d1,d0
	ble.s	.ok
	add.w	#16,d1
	add.w	bw,d1
	cmp.w	d1,d0
	bge.s	.ok
	move.w	d3,d0
	subq.w	#8,d0
.ok:	lsr.w	#4,d0
	moveq	#23,d1
	bra	spawn_pick
.x:	rts

bul_dmg:
	moveq	#1,d4
	cmp.w	#3,wtype
	blt.s	.x
	moveq	#2,d4
.x:	rts

; Groesse nach Typ: a2 = Gegner -> d4 = Breite, d5 = Hoehe
esize:	moveq	#32,d4
	moveq	#24,d5
	cmp.l	guardp,a2		; 0.69: Kampflaeufer 64 x 48 - Treffer am ganzen Koerper
	bne.s	.ng
	tst.w	skyfly			; 0.114: Kanonenboot 60 x 32 (Rumpf ohne Rand)
	beq.s	.ngs
	moveq	#60,d4
	moveq	#32,d5
	cmp.w	#1,gnum			; 0.115: Bio-Kreuzer 90 x 24 (Lage: 16 Pixel links der Gegnerposition)
	bne.s	.ngk
	moveq	#74,d4
	moveq	#24,d5
.ngk:	rts
.ngs:	cmp.w	#5,E_TYPE(a2)
	bne.s	.ng
	moveq	#64,d4
	moveq	#48,d5
	rts
.ng:	cmp.w	#2,E_TYPE(a2)
	beq.s	.h32
	cmp.w	#8,E_TYPE(a2)		; Erzbrocken (Stage 5)
	bne.s	.x
.h32:	moveq	#32,d5
.x:	rts

;-----------------------------------------------------------------------------
; Heldenbox: d4 = links, d5 = oben, d6 = rechts, d7 = unten
herobox:
	move.l	hx,d4
	asr.l	#4,d4
	move.w	d4,d6
	add.w	#HB_L+2,d4		; Trefferzone etwa 20 % kleiner als die Grafik (fair)
	add.w	#HB_R-2,d6
	move.l	hy,d5
	asr.l	#4,d5
	move.w	d5,d7
	add.w	#13,d5
	add.w	#FEET-4,d7
	tst.w	ball			; 0.93: Kugel - nur unten (0.140: 19 Pixel hoch, Treffer 16 Pixel - bleibt verwundbar)
	beq.s	.nb
	move.w	d7,d5
	sub.w	#16,d5
	rts
.nb:	tst.w	ducking
	beq.s	.st
	addq.w	#DUCK_DY,d5		; in der Hocke kleiner
.st:	rts

; Ueberlappung Held mit Box d0..d2 (x), d1..d3 (y) -> Z=0 wenn ja
overlap:
	cmp.w	d6,d0
	bgt.s	.no
	cmp.w	d4,d2
	blt.s	.no
	cmp.w	d7,d1
	bgt.s	.no
	cmp.w	d5,d3
	blt.s	.no
	moveq	#1,d0
	rts
.no:	moveq	#0,d0
	rts

;-----------------------------------------------------------------------------
update_world:
	addq.w	#1,rnd
	tst.w	musreq			; 0.118 (soleil0815): S schaltet die Musik im Fluglevel an und aus
	beq.s	.nmr
	clr.w	musreq
	ifd	CD32			; 0.160: CD-Musik an/aus - in jedem Abschnitt, kurz im Meldungsfeld
	tst.w	cdok
	beq.s	.nocdm
	bsr	cd_toggle
	movem.l	d0-d1,-(sp)
	moveq	#94,d1
	add.w	cdmute,d1
	bsr	flash_msg
	move.w	#100,msgtime
	movem.l	(sp)+,d0-d1
	bra.s	.nmr
.nocdm:
	endif
	tst.w	lmode
	beq.s	.nmr
	movem.l	d0-d7/a0-a6,-(sp)
	bsr	mus_toggle
	movem.l	(sp)+,d0-d7/a0-a6
.nmr:	tst.w	quitreq			; 0.127: ESC -> YES: ausblenden, zurueck zum Titel
	beq.s	.nqr
	clr.w	quitreq
	ifnd	DEMO
	bsr	level_fadeout
	move.w	level,d1		; 0.164: auch wer aufgibt, kommt mit seinen Punkten in die Bestenliste
	bsr	hs_enter
	move.w	#1,fetitle
	bra	.title
	endif
.nqr:
	; ---- Spielzustand ----
	tst.w	gstate
	beq	.play
	addq.w	#1,gtimer
	cmp.w	#4,gstate
	bne.s	.nm1
	tst.w	lmode			; 0.109: zu Fuss eigener Ablauf
	bne.s	.dyf
	bsr	death_seq
	bra.s	.dy1
.dyf:	move.w	gtimer,d0
	cmp.w	#48,d0
	bgt.s	.dy1
	and.w	#7,d0
	bne.s	.dy1
	bsr	death_burst
.dy1:	cmp.w	#95,gtimer
	blt	.play
	move.w	#1,huddirty
	tst.w	lives
	bgt.s	.dy2
	move.w	#2,gstate		; Game Over
	clr.w	gtimer
	move.w	#2,msgidx
	clr.w	msgtime
	bra	.play
.dy2:	clr.w	gstate
	move.w	deathmsg,msgidx
	clr.w	msgtime
	bsr	respawn
	bra	.play
.nm1:	cmp.w	#1,gstate
	bne	.go
	bsr	exit_tick		; 0.103
	cmp.w	#90,gtimer		; Kristalle abrechnen: je 100 Punkte, mit Zaehlgeraeusch
	blt	.play
	tst.w	crystals
	beq.s	.tl2
	move.w	gtimer,d0
	btst	#0,d0
	bne	.play
	cmp.w	#21,msgidx
	beq.s	.tl1
	move.w	#21,msgidx
	clr.w	msgtime
.tl1:	subq.w	#1,crystals
	move.w	#1,huddirty
	move.w	#1,sndpick
	moveq	#100,d0
	bsr	add_score
	move.w	#200,gtimer		; Wartezeit erst nach dem Zaehlen
	bra	.play
.tl2:	tst.w	tallydone
	bne.s	.tl3
	move.w	#1,tallydone
	move.w	crysgot,d0		; mindestens drei Viertel gefunden: Extraleben
	beq.s	.tl3
	mulu.w	#4,d0
	move.w	lv_ncrys,d1
	mulu.w	#3,d1
	cmp.w	d1,d0
	blt.s	.tl3
	cmp.w	#MAXLIVES,lives
	bge.s	.tl3
	addq.w	#1,lives
	move.w	#1,huddirty
	move.w	#6,sndvoice		; "Extra life"
	move.w	#71,msgidx		; 0.109: "3/4 FOUND!" (vorher "PERFECT!")
	clr.w	msgtime
	move.w	crysgot,d0		; 0.98 (soleil0815): ALLE Kristalle - noch ein Extraleben
	cmp.w	lv_ncrys,d0
	blt.s	.tl3
	cmp.w	#MAXLIVES,lives
	bge.s	.tl3
	addq.w	#1,lives
	move.w	#61,msgidx		; "ALL FOUND!"
.tl3:	cmp.w	#150,gtimer		; 0.104 (soleil0815: "wie bei Doom - dass der Spieler weiss, was er verpasst hat"):
	blt.s	.tl4			; Geheimraeume und Kapseln dieses Abschnitts - 0.106 gross in der Bildmitte
	bsr	stat_big
.tl4:	tst.w	statshow		; 0.107 (soleil0815: "blendet zu schnell weg"): die Tafel bleibt, bis man Feuer
	beq.s	.tl7			; drueckt (die ersten 1,5 s nicht - kein versehentliches Wegklicken; der Knopf muss
	addq.w	#1,stattm		; dazwischen einmal los sein); "PRESS FIRE" blinkt, dann weich ausblenden
	cmp.w	#299,gtimer
	ble.s	.tl8
	move.w	#299,gtimer
.tl8:	cmp.w	#75,stattm		; (50 Bilder je Sekunde)
	blt	.play
	move.w	stattm,d0		; blinken (alle 32 Bilder)
	and.w	#31,d0
	bne.s	.tl9
	move.w	stattm,d0
	lsr.w	#5,d0
	and.w	#1,d0
	bsr	stat_blink
.tl9:
	ifd	DEMO			; Testfassungen (Testspieler feuert dauernd): nach 4 s weiter
	cmp.w	#300,stattm
	bge.s	.tlg
	endif
	btst	#4,rawinp+1
	bne.s	.tlf
	move.w	#1,statrel		; Knopf ist los
	bra	.play
.tlf:	tst.w	statrel
	beq	.play
.tlg:	bsr	level_fadeout		; Tafel blendet mit dem Bild weich aus
	bsr	stat_hide
	bra.s	.tl10
.tl7:	cmp.w	#300,gtimer
	blt	.play
	bsr	level_fadeout		; 0.87: Bild und Musik weich ausblenden
.tl10:
	addq.w	#1,level		; naechste Stage
	cmp.w	#NLEVELS,level		; 0.126: nach dem letzten Abschnitt keine Zwischensequenz aus der Tabelle lesen
	bge.s	.ncs			; (lvcut[10] lag schon hinter der Tabelle - das Spiel hing nach der Waffenkiste)
	move.w	level,d0		; 0.102: Zwischensequenz nach jedem Boss eines Lauf-Levels (Tabelle aus gen.py)
	lea	lvcut,a0
	move.b	(a0,d0.w),d0
	bmi.s	.ncs
	ext.w	d0
	bsr	run_cutscene
.ncs:
	cmp.w	#NLEVELS,level
	blt.s	.lv
	clr.w	level
	ifnd	DEMO
	bsr	run_outro		; alles geschafft: Outro, Abspann, zurueck zum Titel
	moveq	#HS_CLEAR,d1		; 0.164: Bestenliste - geschafft
	bsr	hs_enter
	bra.s	.title
	endif
.lv:	bsr	load_level
	bsr	init_game_keep
	rts
.go:	cmp.w	#130,gtimer
	blt	.play
	ifnd	DEMO
	move.w	camlock,-(sp)		; 0.97: im Bosskampf gestorben? Dann nach Continue direkt vor der Arena
	bsr	run_continue
	move.w	(sp)+,d1
	tst.w	d0
	bne.s	.cont
	move.w	level,d1		; 0.164: kein Weiter - Bestenliste
	bsr	hs_enter
	bra.s	.title
.cont:
	move.w	d1,-(sp)
	move.l	score,-(sp)		; weiter im selben Level: Leben wie zu Spielbeginn, Punkte bleiben
	move.w	maxen,-(sp)		; 0.125: mehr Energie aus Geheimraeumen bleibt
	move.w	abil,-(sp)		; 0.110 (soleil0815: "nach dem Continue war alles weg"): Faehigkeiten, Waffe (eine
	move.w	wtype,-(sp)		; Stufe weniger), Kristallzaehler und Hilfetafeln bleiben - nie geht etwas verloren
	move.w	weaplvl,-(sp)
	move.w	crystot,-(sp)
	move.w	doorhelp,-(sp)
	bsr	new_game
	move.w	(sp)+,doorhelp
	move.w	(sp)+,crystot
	move.w	(sp)+,d0
	subq.w	#1,d0
	bgt.s	.wl1
	moveq	#1,d0
.wl1:	move.w	d0,weaplvl
	move.w	(sp)+,wtype
	move.w	(sp)+,abil
	move.w	(sp)+,maxen
	move.w	maxen,energy
	move.l	(sp)+,score
	bsr	load_level
	move.w	(sp)+,d1
	tst.w	d1
	beq.s	.cg
	tst.w	lmode
	bne.s	.cg
	move.w	v_ax,d0
	sub.w	#72,d0
	move.w	d0,lv_startx
	move.w	#24*16-FEET-8,lv_starty
.cg:	bsr	init_game_keep
	rts
.title:	clr.w	talsaved		; 0.126: neues Spiel
	bsr	front_end
	bsr	set_conts		; 0.130: Continues je Schwierigkeit
	endif
	clr.w	level
	bsr	new_game
	bsr	load_level
	bsr	init_game_keep
	rts
.play:
	tst.w	msgtime
	beq.s	.nmt
	subq.w	#1,msgtime
	bne.s	.nmt
	move.w	msgback,msgidx
	move.w	#1,huddirty
.nmt:
	ifd	TESTBOMB
	move.w	frame,d0
	and.w	#255,d0
	cmp.w	#200,d0
	bne.s	.ntb
	bsr	smart_bomb
.ntb:
	endif
	ifd	DEATHBOSS		; Testfassung: im Bosskampf alle 5 s ein Leben weg (Continue vor der Arena)
	addq.w	#1,dtcnt
	cmp.w	#250,dtcnt
	blo.s	.ndb
	clr.w	dtcnt
	tst.w	camlock
	beq.s	.ndb
	tst.w	gstate
	bne.s	.ndb
	bsr	lose_life
.ndb:
	endif
	ifd	DEATHTEST
	addq.w	#1,dtcnt
	cmp.w	#450,dtcnt
	bne.s	.ndt
	ifd	TESTGO			; 0.100: gleich Game Over (Continue-Auswahl pruefen)
	move.w	#1,lives
	endif
	bsr	lose_life
.ndt:
	endif
	ifd	DEMO
	move.w	maxen,energy
	endif
	tst.w	invuln
	beq.s	.ni
	subq.w	#1,invuln
.ni:
	; ---- Stacheln: Schaden und hochfedern ----
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#22,d0
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#FEET-3,d1
	bsr	tileflags
	btst	#3,d3
	beq.s	.nh
	btst	#7,d3			; 0.112: Wasser/Saeure - im Becken ohne Strom (Kasten zerschossen) sicher
	beq.s	.nhs
	bsr	pool_safe
	bne.s	.nh
.nhs:	moveq	#DMG_FIRE,d0		; 0.89b: Stacheln/Gefahrenkacheln tun weh
	bsr	hurt
	move.w	#-78,vy
	clr.w	onground
.nh:
	; ---- Bombe ----
	btst	#6,inp+1
	beq.s	.nbm0
	tst.w	bomblatch
	bne.s	.nbm
	move.w	#1,bomblatch
	tst.w	lmode			; Superwaffe nur zu Fuss
	bne.s	.nbm
	bsr	tal_noweap		; 0.125: im Tal keine Waffen (bis die Kiste offen ist)
	bne.s	.nbm
	tst.w	bombs
	beq.s	.nbm
	subq.w	#1,bombs
	move.w	#1,huddirty
	bsr	smart_bomb
	bra.s	.nbm
.nbm0:	clr.w	bomblatch
.nbm:
	; ---- Bosskampf ausloesen ----
	; 0.74 (soleil0815): der Boss kommt nicht mehr aus dem Nichts - erst 2 Sekunden Warnung (Sirene, Blitze,
	; Beben, WARNING! im HUD), dann Blitz, Musik und der Boss erscheint.
	tst.w	bstate
	beq.s	.nba
	tst.w	lmode			; 0.96 (soleil0815): zu Fuss kommt sein Alarm im Bosskampf ab und zu wieder
	bne	.nb
	tst.w	bhp
	ble	.nb
	move.w	frame,d0		; 0.97: Anweisung/Lebensbalken umschalten
	and.w	#127,d0
	bne.s	.bh0
	move.w	#1,huddirty
.bh0:	addq.w	#1,balarmt
	cmp.w	#560,balarmt		; etwa alle 11 Sekunden
	blt	.nb
	clr.w	balarmt
	move.w	#1,sndalarm
	bra	.nb
.nba:	clr.w	balarmt
	tst.w	bwarn
	bne.s	.bwr
	tst.w	lmode
	beq.s	.trun
	move.w	camx,d0			; Flug: Warnung, wenn das Bild steht
	cmp.w	v_ax,d0
	blt	.nb
	bra.s	.bws
.trun:	move.l	hx,d0
	asr.l	#4,d0
	tst.l	puzsrc			; 0.127 Tal (soleil0815: "Ausgang nicht immer rechts"): der Aufzug steht irgendwo -
	beq.s	.tp5			; erreicht, wenn der Held davor steht (gleiche Hoehe)
	tst.w	lv_noboss		; 0.132: Raetsel auch in 7-1/7-2 - dort am Ende ein Boss (Arena wie sonst)
	bne.s	.trany
	bra.s	.trr
.tp5:	cmp.w	#5,lv_boss		; 0.131: im Turm ebenso (das Turmtor liegt am linken Ende der oberen Galerie)
	bne.s	.trr
	tst.w	lv_noboss
	beq.s	.trr
.trany:
	tst.w	liftx
	beq	.nb
	add.w	#22,d0
	move.w	liftx,d1
	sub.w	d1,d0
	cmp.w	#-6,d0
	blt	.nb
	cmp.w	#40,d0
	bgt	.nb
	move.l	hy,d0
	asr.l	#4,d0
	add.w	#47,d0
	sub.w	lifty,d0
	cmp.w	#64,d0
	blt	.nb
	cmp.w	#96,d0
	bgt	.nb
	bra.s	.trt
.trr:	sub.w	v_ax,d0
	cmp.w	#A_TRIG,d0
	blt	.nb
.trt:
	ifd	TOURLOAD		; Lasttest-Tour: auch den Ausgang nicht ausloesen
	bra	.nb
	endif
	tst.w	lv_noboss		; 0.102: Abschnitt ohne Boss - der Ausgang ist erreicht
	beq.s	.tbo
	tst.w	gstate
	bne	.nb
	tst.w	tcrate			; 0.125: Tal 2 - erst die Waffenkiste aufsprengen
	bne	.nb
	move.w	#1,gstate		; 0.103 (soleil0815: "zu abrupt"): keine Stimme, keine Meldung - der Held geht von
	clr.w	gtimer			; selbst in den Aufzug, die Tuer schlaegt zu, der Aufzug faehrt hinab (exit_tick)
	move.w	#1,exitseq
	clr.w	exitt
	; 0.164l (soleil0815: "kurzes Flackern vor dem Fahrstuhl, die Musik endet trotzdem sofort"): die Musik
	; laeuft weiter - ausgeblendet wird erst, wenn das Bild schwarz ist (level_fadeout). Der CD-Befehl schaltet
	; kurz das System an, das war das Flackern mitten im Spiel.
	move.l	#5000,d0
	bsr	add_score
	bra	.nb
.tbo:
	ifd	TOURLOAD		; Lasttest-Tour: Boss nicht ausloesen (die Kamera faehrt weiter - Bosse misst bmx.sh)
	bra	.nb
	endif
	move.w	#1,camlock
	move.w	#1,huddirty		; 0.130: Energie vor dem Boss nicht aufgefuellt (0.149: auch das Leicht-Auffuellen raus)
	cmp.w	#2,weaplvl		; 0.111 (soleil0815: "Einzelschuss beim Boss ist unfair"): in der Boss-Arena immer
	bge.s	.tbw			; mindestens Stufe 2 (Dreifachschuss) - auch nach einem Tod dort (respawn)
	move.w	#2,weaplvl
	move.w	#1,huddirty
.tbw:
.bws:	move.w	#BWARNT,bwarn		; Warnung beginnt
	moveq	#44,d1
	bsr	flash_msg
	movem.l	d0-d7/a0-a6,-(sp)	; 0.89: Musik blendet aus, dann Stille ...
	bsr	mus_fadeq
					; 0.161 CD32 (soleil0815: "fuer die Bosse brauchen wir keine extra Musik - die Musik
					; gilt fuer den ganzen Level"): die CD-Musik des Abschnitts laeuft weiter
	movem.l	(sp)+,d0-d7/a0-a6	; 0.125: auch Sky Raid (0.118 lief dort die Levelmusik weiter - soleil0815: "keine
					; eigene Bossmusik")
	; 0.89 (soleil0815: "wenn der Boss kommt, erwarte ich was Archaisches"): erst Stille, dann grollt es aus der
	; Tiefe, die Erde bebt immer staerker, zweimal; dann Blitz, Gebruell, Bossmusik.
.bwr:	subq.w	#1,bwarn
	beq	.bgo
	tst.w	lmode			; 0.138 (Durchspiel-Test): waehrend der Warnung bleibt der Held in der linken
	bne.s	.bwc			; Arenahaelfte - sonst erscheint der Boss genau auf ihm (sofort tot)
	moveq	#0,d1
	move.w	v_ax,d1
	add.w	#A_TRIG,d1
	lsl.l	#4,d1
	cmp.l	hx,d1
	bge.s	.bwc
	move.l	d1,hx
.bwc:
	tst.w	lmode			; 0.98 (soleil0815): jeder Boss bekommt seinen Auftritt
	bne.s	.bwx
	bsr	boss_intro_fx
.bwx:	move.w	bwarn,d0
	cmp.w	#BWARNT-30,d0		; nach einer halben Sekunde Stille: erstes Grollen
	beq.s	.bw1
	cmp.w	#BWARNT-110,d0		; zweites, naeheres Grollen
	bne.s	.bw2
	move.w	#2,flashcnt
.bw1:	move.w	#1,snddoom
	tst.w	lmode			; 0.95: zu Fuss soleil0815s Alarm (statt Bossmusik)
	bne.s	.bwa
	move.w	#1,sndalarm
.bwa:	moveq	#44,d1
	bsr	flash_msg
.bw2:	cmp.w	#BWARNT-30,d0		; Beben schwillt an
	bgt	.nb
	move.w	#BWARNT-30,d1
	sub.w	d0,d1			; 0 .. BWARNT-30
	lsr.w	#5,d1
	addq.w	#1,d1
	cmp.w	shake,d1
	ble	.nb
	move.w	d1,shake
	bra	.nb
.bgo:	tst.w	lmode			; 0.98: Licht wieder an, Boss erscheint als weisse Silhouette, eine Sekunde ohne
	bne.s	.bg1			; Angriffe (bentry)
	movem.l	d0-d7/a0-a2,-(sp)
	move.w	#-1,dimlvl		; 0.131 (soleil0815: "der Boss ist fehlerbehaftet"): Licht sicher ganz an - im Labor
	moveq	#16,d0			; blieb es nach dem Auftritt dunkel (Robo-Aal, Boden und Wand fast schwarz)
	bsr	dim_set
	move.w	#-1,zonep		; Farbzone neu schreiben
	movem.l	(sp)+,d0-d7/a0-a2
	move.w	#48,bentry
	move.w	#48,bwhite
.bg1:	moveq	#2,d0			; jetzt: Blitz, Bossmusik, Boss (0.125, soleil0815: auch in Sky Raid wieder)
	bsr	mus_setsong
	movem.l	d0-d7/a0-a6,-(sp)	; 0.89: die Bossmusik setzt nach dem Gebruell kraftvoll ein (nicht leise)
	move.w	#64,musfade
	movem.l	(sp)+,d0-d7/a0-a6
	bsr	boss_begin
	tst.w	lmode			; 0.106 (soleil0815: "ein Angriff nach dem anderen"): im Lauflevel verschwinden die
	bne.s	.bg2			; uebrigen Gegner, wenn der Boss erscheint - nur sein Muster zaehlt
	movem.l	d0/a0,-(sp)
	lea	enemies,a0
	move.w	#NENEMY-1,d0
.bk:	clr.w	E_ALIVE(a0)
	lea	ESIZE(a0),a0
	dbf	d0,.bk
	clr.w	ambn
	tst.w	ambwarn			; 0.112: laufende Hinterhalt-Ankuendigung: Lichter aus
	beq.s	.naw
	clr.w	ambwarn
	move.l	lv_cyc0,lv_cyc
.naw:	clr.w	nearcnt
	movem.l	(sp)+,d0/a0
.bg2:	move.w	#8,sndvoice
	move.w	#1,bstate
	move.w	#8,flashcnt
	move.w	#16,shake
	move.w	#1,sndroar
	move.w	#20,msgidx
	clr.w	msgtime
	moveq	#3,d1
	bsr	flash_msg
	move.w	#1,huddirty
.nb:
	ifd	STRESS			; 0.89 Leistungsprobe: laufend Explosionen im Bild (wie beim Abraeumen einer Welle)
	move.w	frame,d0
	and.w	#3,d0
	bne.s	.nst
	move.w	frame,d0
	mulu.w	#2617,d0
	lsr.w	#3,d0
	and.w	#255,d0
	add.w	camx,d0
	add.w	#24,d0
	move.w	frame,d1
	mulu.w	#1031,d1
	lsr.w	#4,d1
	and.w	#127,d1
	add.w	camy,d1
	add.w	#32,d1
	move.w	frame,d2
	and.w	#15,d2
	bne.s	.st1
	bsr	spawn_expl
	bra.s	.nst
.st1:	bsr	spawn_sexpl
.nst:
	endif
	WB
	bsr	pick_tiles
	bsr	draw_beam
	bsr	update_sats
	bsr	update_pod
	bsr	wave_spawner
	WE	0
	WB
	bsr	update_enemies
	bsr	update_picks
	WE	1
	WB
	bsr	update_boss
	ifd	PROF5			; 0.164t Messung: Boss zu den Feuern, Platz 2 = Effekte am Schluss
	WE	4
	else
	WE	2
	endif
	WB
	bsr	update_fires
	bsr	bomb_wave
	bsr	color_cycle
	WE	4
	WB
	bsr	update_bchunks		; 0.91: Bruchstuecke des Bosses (vor den Explosionen: sie gehen beim Blitter-Budget vor)
	bsr	update_expls
	bsr	update_debris
	bsr	update_arc		; 0.89b: Kettenblitz (2. Knopf)
	ifd	PROFMV
	WE	2
	WB
	endif
	bsr	mv_world		; 0.93: Kapseln, Sperren, Haken, Spur, Aura
	WE	3
	WB
	bsr	draw_muzzle
	bsr	draw_warns
	bsr	draw_bossbeam
	bsr	boss_arm
	bsr	boss_orbs
	bsr	boss_pull
	bsr	update_torches
	bsr	update_events
	bsr	guard_draw
	bsr	sky_extra		; 0.115: Gleiter-Explosion, Drehgeschuetz des Leviathan
	bsr	update_embers
	ifd	PROF5
	WE	2
	else
	WE	0
	endif
	rts

; 0.164i: Sichtlinie Held (d5,d6) -> Ziel (d0,d1) an 8 Punkten pruefen. Z gesetzt = frei, Z geloescht = Wand
; dazwischen. Aendert keine Register.
arc_los:
	movem.l	d0-d7/a0-a3,-(sp)
	move.w	d0,d3			; Ziel
	move.w	d1,d4
	moveq	#1,d7
.l:	move.w	d3,d0			; Punkt i/9 der Strecke
	sub.w	d5,d0
	muls.w	d7,d0
	divs.w	#9,d0
	add.w	d5,d0
	move.w	d4,d1
	sub.w	d6,d1
	muls.w	d7,d1
	divs.w	#9,d1
	add.w	d6,d1
	movem.l	d3-d7,-(sp)
	bsr	solid
	movem.l	(sp)+,d3-d7
	bne.s	.w
	addq.w	#1,d7
	cmp.w	#9,d7
	blt.s	.l
	movem.l	(sp)+,d0-d7/a0-a3
	or.b	#%00000100,ccr		; Z gesetzt = frei
	rts
.w:	movem.l	(sp)+,d0-d7/a0-a3
	and.b	#%11111011,ccr		; Z geloescht = Wand
	rts

; 0.89b Spezialwaffe auf dem 2. Knopf (soleil0815: "noch eine andere Waffe, nicht nachbauen"): KETTENBLITZ.
; Der Anzug entlaedt sich: ein Blitz springt auf bis zu 4 Gegner in der Naehe (Schwaerme!) und trifft hart.
; Danach muss er sich aufladen (0.101: Normal 5 s, Schwer 6 s) - einsetzen will also ueberlegt sein.
NARC	equ	3		; 0.103: springt auf hoechstens 3 Gegner
ARCDMG	equ	5
ARCCOOL	equ	1000		; 0.103: 20 s (Schwierigkeit mittel)
update_arc:
	tst.w	lmode
	bne	.x
	tst.w	gstate
	bne	.x
	tst.w	arccool
	beq.s	.rd
	subq.w	#1,arccool
	move.w	arccool,d0		; 0.91: Anzeige im HUD weiterschalten (alle 32 Bilder und bei bereit)
	and.w	#31,d0
	cmp.w	#31,d0
	bne.s	.rc
	move.w	#1,arcdirty		; 0.164n: nur das Blitzfeld neu (vorher die ganze Leiste alle 32 Bilder)
.rc:	tst.w	arccool
	bne.s	.rd
	move.w	#1,arcdirty		; 0.96 (soleil0815): kein Bereit-Signal mehr
.rd:	btst	#5,abil+1		; 0.93: erst nach der Kapsel
	beq	.dr
	btst	#7,inp+1			; Kettenblitz: CD32-Pad gruen (Xbox X) oder linke Umschalttaste
	bne.s	.pr
	clr.w	arclatch
	bra	.dr
.pr:	tst.w	arclatch
	bne	.dr
	move.w	#1,arclatch
	tst.w	arccool
	bne	.dr
	move.l	hx,d5			; Heldenmitte
	asr.l	#4,d5
	add.w	#22,d5
	move.l	hy,d6
	asr.l	#4,d6
	add.w	#24,d6
	clr.w	arcn
	lea	arcpos,a3
	lea	enemies,a2
	move.w	#NENEMY-1,d7
.e:	tst.w	E_ALIVE(a2)
	beq.s	.en
	cmp.w	#10,E_TYPE(a2)		; Sirenen nicht (die sind Ziel einer Aufgabe)
	beq.s	.en
	move.w	E_X(a2),d0
	asr.w	#2,d0
	add.w	#16,d0
	move.w	E_Y(a2),d1
	add.w	#12,d1
	move.w	d0,d2
	sub.w	d5,d2
	bpl.s	.a1
	neg.w	d2
.a1:	cmp.w	#170,d2			; 0.91: etwas weiter
	bgt.s	.en
	move.w	d1,d2
	sub.w	d6,d2
	bpl.s	.a2
	neg.w	d2
.a2:	cmp.w	#100,d2
	bgt.s	.en
	bsr	arc_los			; 0.164i (soleil0815: "mit dem Kettenblitz durch Waende schiessen"): freie Sicht?
	bne.s	.en
	move.w	d0,(a3)+		; Ziel merken und treffen
	move.w	d1,(a3)+
	move.w	#6,E_FLASH(a2)
	moveq	#ARCDMG,d2
	tst.w	E_ARMOR(a2)		; 0.103: gepanzerte Gegner nur halb
	ble.s	.ad
	moveq	#ARCDMG/2,d2
.ad:	sub.w	d2,E_HP(a2)
	bgt.s	.al
	bsr	enemy_killed
.al:	addq.w	#1,arcn
	cmp.w	#NARC,arcn
	bge.s	.ed
.en:	lea	ESIZE(a2),a2
	dbf	d7,.e
.ed:	move.w	diff,d0			; aufladen
	add.w	d0,d0
	move.w	.cool-2(pc,d0.w),arccool
	move.w	#1,huddirty
	tst.w	arcn
	bne.s	.hit
	; 0.106 (soleil0815: "Der sollte schon schiessen, egal ob 'n Vieh in der Naehe ist oder nicht"): kein Ziel -
	; der Blitz zuckt nach vorn ins Leere und laedt danach die vollen 20 s auf
	move.w	#150,d0
	tst.w	facing
	beq.s	.af
	neg.w	d0
.af:	add.w	d5,d0
	move.w	d0,arcpos
	move.w	d6,arcpos+2
	move.w	#1,arcn
	bra.s	.hit
.cool:	dc.w	ARCCOOL,ARCCOOL+100	; 0.103 (soleil0815: "fast ein Cheat"): 20 / 22 s aufladen
.hit:	move.w	#12,arct
	ifd	TESTARC
	move.w	#60,arct
	endif
	move.w	#1,sndarc		; 0.92: Knistern (vorher Aufladeton)
	move.w	#4,flashcnt
.dr:	tst.w	arct			; ---- zeichnen (0.92: Grafik nach soleil0815s Gemini-Bild) ----
	beq	.x
	tst.w	bobskip
	bne	.x
	subq.w	#1,arct
	move.l	hx,d5
	asr.l	#4,d5
	add.w	#22,d5
	move.l	hy,d6
	asr.l	#4,d6
	add.w	#20,d6
	move.w	d5,d0			; knisternde Kugel an der Waffe
	subq.w	#8,d0
	move.w	d6,d1
	subq.w	#8,d1
	lea	bobgfx+ZAPG_0_D,a0
	lea	bobgfx+ZAPG_0_M,a1
	btst	#1,arct+1
	beq.s	.g0
	lea	bobgfx+ZAPG_1_D,a0
	lea	bobgfx+ZAPG_1_M,a1
.g0:	moveq	#ZAPG_WW,d2
	moveq	#ZAPG_H,d3
	movem.l	d5-d6,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d5-d6
	lea	arcpos,a3
	move.w	arcn,d7
	subq.w	#1,d7
.t:	moveq	#1,d4			; Blitzstuecke bei 1/5 .. 4/5 der Strecke (32 breit, aneinandergereiht)
.s:	move.w	(a3),d0
	sub.w	d5,d0
	muls.w	d4,d0
	divs.w	#5,d0
	add.w	d5,d0
	move.w	2(a3),d1
	sub.w	d6,d1
	muls.w	d4,d1
	divs.w	#5,d1
	add.w	d6,d1
	move.w	rnd,d2			; leichtes Zucken
	mulu.w	#25173,d2
	add.w	#13849,d2
	move.w	d2,rnd
	move.w	d2,d3
	and.w	#3,d2
	subq.w	#2,d2
	add.w	d2,d0
	lsr.w	#8,d3
	and.w	#7,d3
	subq.w	#4,d3
	add.w	d3,d1
	sub.w	#16,d0
	subq.w	#8,d1
	move.w	arct,d2			; eines von 4 Bildern, je Stueck versetzt
	add.w	d4,d2
	add.w	d7,d2
	and.w	#3,d2
	lea	.bf(pc),a0
	lsl.w	#3,d2
	move.l	(a0,d2.w),a1
	move.l	4(a0,d2.w),a0
	exg	a0,a1
	moveq	#BOLT_WW,d2
	moveq	#BOLT_H,d3
	movem.l	d4-d7/a3,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d4-d7/a3
	addq.w	#1,d4
	cmp.w	#5,d4
	blt	.s
	move.w	arct,d2			; Einschlag am Ziel: 3 Bilder, dann vorbei
	cmp.w	#10,d2
	bge.s	.h0
	cmp.w	#5,d2
	bge.s	.h1
	lea	bobgfx+ZAPH_2_D,a0
	lea	bobgfx+ZAPH_2_M,a1
	bra.s	.hd
.h1:	lea	bobgfx+ZAPH_1_D,a0
	lea	bobgfx+ZAPH_1_M,a1
	bra.s	.hd
.h0:	lea	bobgfx+ZAPH_0_D,a0
	lea	bobgfx+ZAPH_0_M,a1
.hd:	move.w	(a3),d0
	sub.w	#16,d0			; 0.97: Einschlag 32 breit
	move.w	2(a3),d1
	sub.w	#12,d1
	moveq	#ZAPH_WW,d2
	moveq	#ZAPH_H,d3
	movem.l	d4-d7/a3,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d4-d7/a3
	addq.l	#4,a3
	dbf	d7,.t
	bra.s	.x
.bf:	dc.l	bobgfx+BOLT_0_D,bobgfx+BOLT_0_M,bobgfx+BOLT_1_D,bobgfx+BOLT_1_M
	dc.l	bobgfx+BOLT_2_D,bobgfx+BOLT_2_M,bobgfx+BOLT_3_D,bobgfx+BOLT_3_M
.x:	rts

; Druckwelle der Superwaffe: Explosionen laufen spiralfoermig vom Helden nach aussen
; 0.91: Boss-Bruchstuecke. bchtab: je Stueck Datenzeiger.l, Wortbreite, Hoehe, dx, dy (aus bosschunks)
; bco: je Stueck x*4, y*4, vx, vy (1/4 Pixel je Bild), Lebenszeit, frei
spawn_bchunks:
	movem.l	d0-d7/a0-a2,-(sp)
	lea	bchtab,a0
	lea	bco,a1
	move.w	bchn,d7
	subq.w	#1,d7
	bmi	.x
	move.w	bossww,d6		; Mitte des Bosses (fuer die Flugrichtung)
	lsl.w	#3,d6
.c:	move.w	8(a0),d0		; dx
	tst.w	bface
	beq.s	.l
	move.w	bossww,d0		; gespiegelt: Bossbreite - dx - Stueckbreite
	sub.w	4(a0),d0
	lsl.w	#4,d0
	sub.w	8(a0),d0
.l:	move.w	d0,d4			; Mitte des Stuecks relativ zum Boss
	move.w	4(a0),d1
	lsl.w	#3,d1
	add.w	d1,d4
	sub.w	d6,d4			; < 0 links, > 0 rechts
	add.w	bossdx,d0
	lsl.w	#2,d0
	move.w	d0,(a1)
	move.w	10(a0),d1
	move.w	d1,d5
	add.w	bossdy,d1
	lsl.w	#2,d1
	move.w	d1,2(a1)
	asr.w	#3,d4			; seitlich: weiter aussen = schneller
	move.w	rnd,d2
	mulu.w	#25173,d2
	add.w	#13849,d2
	move.w	d2,rnd
	move.w	d2,d3
	and.w	#7,d2
	subq.w	#3,d2
	add.w	d2,d4
	move.w	d4,4(a1)
	lsr.w	#8,d3			; nach oben: 3 bis 6 Pixel je Bild, obere Stuecke hoeher
	and.w	#11,d3
	add.w	#13,d3
	lsr.w	#4,d5
	sub.w	d5,d3
	neg.w	d3
	move.w	d3,6(a1)
	move.w	#150,8(a1)
	clr.w	10(a1)
	lea	12(a0),a0
	lea	16(a1),a1
	dbf	d7,.c
.x:	movem.l	(sp)+,d0-d7/a0-a2
	rts

update_bchunks:
	lea	bco,a2
	lea	bchtab,a3
	moveq	#NBCH-1,d7
.c:	tst.w	8(a2)
	beq	.n
	subq.w	#1,8(a2)
	move.w	4(a2),d0
	add.w	d0,(a2)
	addq.w	#1,6(a2)		; Schwerkraft
	move.w	6(a2),d0
	add.w	d0,2(a2)
	move.w	(a2),d0
	asr.w	#2,d0
	move.w	2(a2),d1
	asr.w	#2,d1
	move.w	camy,d2			; unten aus dem Bild: weg
	add.w	#GH,d2
	cmp.w	d2,d1
	blt.s	.fl
	clr.w	8(a2)
	bra	.n
.fl:	tst.w	6(a2)			; faellt es: Boden unter der Mitte? Dann aufprallen
	ble.s	.v
	movem.l	d0-d1/d7/a2-a3,-(sp)
	move.w	4(a3),d2
	lsl.w	#3,d2
	add.w	d2,d0
	add.w	6(a3),d1
	bsr	solid
	movem.l	(sp)+,d0-d1/d7/a2-a3
	beq.s	.v
	addq.w	#1,10(a2)
	cmp.w	#2,10(a2)		; zweiter Aufprall: zerplatzt
	bge.s	.pop
	move.w	6(a2),d2		; abprallen: halbe Wucht nach oben, seitlich gebremst
	asr.w	#1,d2
	neg.w	d2
	move.w	d2,6(a2)
	move.w	4(a2),d2
	asr.w	#1,d2
	move.w	d2,4(a2)
	move.w	6(a2),d2		; wieder ueber den Boden setzen
	add.w	d2,2(a2)
	movem.l	d0-d1/d7/a2-a3,-(sp)
	move.w	4(a3),d2
	lsl.w	#3,d2
	add.w	d2,d0
	add.w	6(a3),d1
	subq.w	#8,d1
	bsr	spawn_sexpl
	move.w	#4,shake
	movem.l	(sp)+,d0-d1/d7/a2-a3
	bra.s	.v
.pop:	clr.w	8(a2)
	movem.l	d0-d1/d7/a2-a3,-(sp)
	move.w	4(a3),d2
	lsl.w	#3,d2
	add.w	d2,d0
	move.w	6(a3),d2
	lsr.w	#1,d2
	add.w	d2,d1
	bsr	spawn_expl
	movem.l	(sp)+,d0-d1/d7/a2-a3
	bra	.n
.v:	move.w	8(a2),d2		; anfangs ziehen die Stuecke Rauch und Funken hinter sich her
	cmp.w	#110,d2
	blt.s	.dr
	and.w	#7,d2
	bne.s	.dr
	movem.l	d0-d1/d7/a2-a3,-(sp)
	move.w	4(a3),d2
	lsl.w	#3,d2
	add.w	d2,d0
	move.w	6(a3),d2
	lsr.w	#1,d2
	add.w	d2,d1
	bsr	spawn_sexpl
	movem.l	(sp)+,d0-d1/d7/a2-a3
.dr:	move.l	(a3),a0
	move.w	4(a3),d2
	move.w	6(a3),d3
	move.w	d2,d4			; Maske liegt hinter den Daten: Wortbreite*2*Hoehe*4 Bytes
	mulu.w	d3,d4
	lsl.l	#3,d4
	lea	(a0,d4.l),a1
	movem.l	d7/a2-a3,-(sp)
	move.w	#1,bobprio
	bsr	bob_add
	clr.w	bobprio
	movem.l	(sp)+,d7/a2-a3
.n:	lea	16(a2),a2
	lea	12(a3),a3
	dbf	d7,.c
	rts

; Metallsplitter: d0/d1 = Pixel. Zufaellige Richtung nach oben, fallen mit Schwerkraft.
NDEB	equ	18			; 0.72: Gegner zerfallen in mehr Teile (statt Feuer)
spawn_debris:
	movem.l	d0-d3/a0,-(sp)
	lea	debris,a0
	moveq	#NDEB-1,d2
.f:	tst.b	9(a0)
	beq.s	.ok
	lea	10(a0),a0
	dbf	d2,.f
	bra.s	.x
.ok:	lsl.w	#2,d0
	lsl.w	#2,d1
	move.w	d0,(a0)
	move.w	d1,2(a0)
	move.w	rnd,d2
	mulu.w	#25173,d2
	add.w	#13849,d2
	move.w	d2,rnd
	move.w	d2,d3
	lsr.w	#8,d3
	and.w	#31,d3
	sub.w	#16,d3			; -16..15 (1/4 Pixel)
	move.w	d3,4(a0)
	and.w	#15,d2
	add.w	#14,d2
	neg.w	d2			; -14..-29 nach oben
	tst.b	debdn			; 0.112: aus der Decke - nach unten
	beq.s	.up
	neg.w	d2
	lsr.w	#2,d2			; 3..7 nach unten
	cmp.b	#2,debdn		; 0.159: Broesel vor dem Beben fallen senkrecht (sie zeigen die Spalte)
	bne.s	.up
	clr.w	4(a0)
.up:	move.w	d2,6(a0)
	move.b	debkind,8(a0)		; 0.108: Art (Felsbrocken / Metallsplitter)
	cmp.b	#2,debdn		; 0.159: ... und sind eine Ansage - sie weichen nicht dem Blitter-Budget (Bit 7)
	bne.s	.lf
	bset	#7,8(a0)
.lf:
	move.b	#34,9(a0)		; Lebensdauer
.x:	movem.l	(sp)+,d0-d3/a0
	rts

update_debris:
	lea	debris,a2
	moveq	#NDEB-1,d7
.d:	tst.b	9(a2)			; 0.108: Byte 9 Lebensdauer, Byte 8 Art (0 Felsbrocken, 1 Metallsplitter)
	beq.s	.n
	subq.b	#1,9(a2)
	move.w	4(a2),d0
	add.w	d0,(a2)
	addq.w	#2,6(a2)		; Schwerkraft
	move.w	6(a2),d0
	add.w	d0,2(a2)
	move.w	(a2),d0
	asr.w	#2,d0
	move.w	2(a2),d1
	asr.w	#2,d1
	bmi.s	.n
	movem.w	d0-d1,-(sp)
	addq.w	#4,d0
	addq.w	#4,d1
	bsr	solid			; auf dem Boden liegen geblieben? verschwinden
	movem.w	(sp)+,d0-d1
	beq.s	.dr
	clr.w	8(a2)
	bra.s	.n
.dr:	lea	bobgfx+DEBRIS_0_D,a0
	lea	bobgfx+DEBRIS_0_M,a1
	btst	#0,8(a2)
	beq.s	.f0
	lea	bobgfx+DEBRIS_1_D,a0
	lea	bobgfx+DEBRIS_1_M,a1
.f0:	moveq	#DEBRIS_WW,d2
	moveq	#DEBRIS_H,d3
	movem.l	d7/a2,-(sp)
	tst.b	8(a2)			; 0.159: Bit 7 = Ansage (Broesel vor dem Beben) - wird immer gezeichnet
	bmi.s	.f1
	move.w	#-1,bobprio		; 0.100: unwichtig - weicht zuerst
.f1:	bsr	bob_add
	clr.w	bobprio
	movem.l	(sp)+,d7/a2
.n:	lea	10(a2),a2
	dbf	d7,.d
	rts

; Einschlag-Warnungen der Bosse zeichnen (blinken)
draw_warns:
	lea	warns,a2
	moveq	#NWARN-1,d7
.w:	tst.w	4(a2)
	beq.s	.n
	subq.w	#1,4(a2)
	cmp.w	#1,bstate		; Boss besiegt: Warnungen weg
	beq.s	.go
	clr.w	4(a2)
	bra.s	.n
.go:	move.w	4(a2),d0
	tst.w	lmode			; 0.164i (soleil0815: "keine Pfeile - Schatten und Licht"): zu Fuss bei jedem Boss der
	bne.s	.ar			; gluehende Riss im Boden (vorher nur beim Koloss, sonst ein roter Pfeil)
	lea	bobgfx+CRACK_0_D,a0
	lea	bobgfx+CRACK_0_M,a1
	btst	#2,d0
	beq.s	.c0
	lea	bobgfx+CRACK_1_D,a0
	lea	bobgfx+CRACK_1_M,a1
.c0:	move.w	(a2),d0
	subq.w	#8,d0
	move.w	2(a2),d1
	add.w	#14,d1			; liegt auf dem Boden
	moveq	#CRACK_WW,d2
	moveq	#CRACK_H,d3
	bra.s	.f1
.ar:	and.w	#7,d0			; im Flug: kein Pfeil mehr - alle 8 Bilder ein Funke an der Einschlagstelle
	bne.s	.n
	movem.l	d7/a2,-(sp)
	move.w	(a2),d0
	move.w	2(a2),d1
	bsr	spawn_spark
	movem.l	(sp)+,d7/a2
	bra.s	.n
.f1:
	movem.l	d7/a2,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d7/a2
.n:	addq.l	#6,a2
	dbf	d7,.w
	rts

; Schwebeteilchen (seit 0.49): acht Funken bzw. Leuchtsporen steigen langsam durchs Bild - Giesserei Glut,
; Hoehle und Labor cyanfarbene Sporen. Reine Stimmung, keine Wirkung aufs Spiel. Nur in den Lauf-Levels.
NEMBER	equ	8
update_embers:
	tst.w	lmode
	bne	.x
	lea	embers,a2
	moveq	#NEMBER-1,d7
.l:	move.w	2(a2),d1
	subq.w	#1,d1
	btst	#0,d7			; jedes zweite steigt schneller
	beq.s	.s1
	btst	#0,frame+1
	beq.s	.s1
	subq.w	#1,d1
.s1:	tst.w	d1
	bpl.s	.ok
	move.w	rnd,d0			; unten neu einsetzen
	mulu.w	#25173,d0
	add.w	#13849,d0
	move.w	d0,rnd
	move.w	d0,d1
	and.w	#255,d0
	add.w	#24,d0
	move.w	d0,(a2)
	lsr.w	#8,d1
	and.w	#63,d1
	add.w	#200,d1
.ok:	move.w	d1,2(a2)
	move.w	d1,d2
	lsr.w	#2,d2
	add.w	d7,d2
	add.w	d7,d2
	add.w	d7,d2
	and.w	#31,d2
	lea	sintab,a0
	move.b	(a0,d2.w),d0
	ext.w	d0
	asr.w	#1,d0
	add.w	(a2),d0
	add.w	camx,d0
	add.w	camy,d1
	moveq	#0,d2			; Bildpaar nach Level: Giesserei -> Glut, sonst Sporen (0.102: Thema)
	cmp.w	#2,lv_boss
	beq.s	.g
	moveq	#2,d2
.g:	btst	#3,frame+1
	beq.s	.f
	addq.w	#1,d2
.f:	lea	embtab,a0
	move.l	4(a0,d2.w*8),a1
	move.l	(a0,d2.w*8),a0
	moveq	#EMBER_WW,d2
	moveq	#EMBER_H,d3
	movem.l	d7/a2,-(sp)
	move.w	#-1,bobprio		; 0.100: unwichtig - weicht zuerst
	bsr	bob_add
	clr.w	bobprio
	movem.l	(sp)+,d7/a2
	addq.l	#4,a2
	dbf	d7,.l
.x:	rts
embtab:	dc.l	bobgfx+EMBER_0_D,bobgfx+EMBER_0_M,bobgfx+EMBER_1_D,bobgfx+EMBER_1_M
	dc.l	bobgfx+EMBER_2_D,bobgfx+EMBER_2_M,bobgfx+EMBER_3_D,bobgfx+EMBER_3_M

; Fangarm (seit 0.48): jeder Boss traegt einen beweglichen Arm aus 6 Kugelgliedern und einer Stachelkeule.
; Der Arm pendelt in einer Wellenbewegung. Alle 5 Sekunden holt er aus (Warnton) und schlaegt nach vorn-unten;
; in der Wutphase pendelt er weiter aus. Beruehrung kostet Energie. Winkel in 1/256 Kreis, y nach unten.
ARM_N	equ	6
boss_arm:
	tst.w	lv_boss			; nur der Skorpion traegt den Fangarm (jeder Boss hat seine eigene Mechanik)
	bne	.x
	cmp.w	#1,bstate
	bne	.x
	addq.w	#1,armt
	move.w	lv_boss,d0
	lsl.w	#3,d0
	lea	.tab(pc),a1
	add.w	d0,a1			; a1 -> Ankerpunkt x, y, Grundwinkel, Schlagwinkel
	lea	sin256,a0
	moveq	#0,d1			; 0.106: Schlag nur, wenn das Drehbuch ihn ausloest (B_ARM) - 32 Bilder ausholen,
	move.w	armph,d1		; 24 Bilder Schlag; sonst wiegt der Arm
	beq.s	.ap
	add.w	#199,d1
	addq.w	#1,armph
	cmp.w	#57,armph
	blt.s	.ap
	clr.w	armph
.ap:	move.w	4(a1),d2
	cmp.w	#200,d1
	blt.s	.sway
	bne.s	.n1
	move.w	#1,sndwarn
.n1:	cmp.w	#232,d1
	bge.s	.hit
	add.w	#26,d2			; ausholen: nach hinten oben
	bra.s	.set
.hit:	move.w	6(a1),d2		; Schlag
	bra.s	.set
.sway:	move.w	armt,d3
	add.w	d3,d3
	and.w	#255,d3
	move.b	(a0,d3.w),d3
	ext.w	d3
	asr.w	#3,d3			; +-8
	add.w	d3,d2
.set:	sub.w	armcur,d2		; weich nachfuehren (Schlag: schneller)
	move.w	d2,d3
	asr.w	#2,d3
	bne.s	.mv
	move.w	d2,d3
.mv:	add.w	d3,armcur
	moveq	#0,d0
	move.w	bx,d0
	add.w	(a1),d0
	lsl.l	#6,d0
	move.l	d0,armx
	moveq	#0,d0
	move.w	by,d0
	add.w	2(a1),d0
	lsl.l	#6,d0
	move.l	d0,army
	clr.w	armi
.seg:	lea	sin256,a0
	move.w	armt,d0
	mulu.w	#3,d0
	move.w	armi,d1
	mulu.w	#22,d1
	sub.w	d1,d0
	and.w	#255,d0
	move.b	(a0,d0.w),d0
	ext.w	d0
	moveq	#12,d1			; Wellenausschlag, in der Wutphase groesser
	BHPCMP	60
	bgt.s	.w1
	moveq	#20,d1
.w1:	muls.w	d1,d0
	asr.w	#6,d0
	add.w	armcur,d0
	and.w	#255,d0
	move.b	(a0,d0.w),d1		; sin
	ext.w	d1
	add.w	#64,d0
	and.w	#255,d0
	move.b	(a0,d0.w),d0		; cos
	ext.w	d0
	muls.w	#12,d0			; 12 Pixel je Glied
	muls.w	#12,d1
	add.l	d0,armx
	add.l	d1,army
	move.l	armx,d0
	asr.l	#6,d0
	move.l	army,d1
	asr.l	#6,d1
	move.l	hx,d2			; Beruehrung?
	asr.l	#4,d2
	add.w	#24,d2
	sub.w	d0,d2
	cmp.w	#-26,d2
	blt.s	.nh
	cmp.w	#26,d2
	bgt.s	.nh
	move.l	hy,d2
	asr.l	#4,d2
	add.w	#27,d2
	sub.w	d1,d2
	cmp.w	#-25,d2
	blt.s	.nh
	cmp.w	#25,d2
	bgt.s	.nh
	movem.l	d0-d1,-(sp)
	moveq	#DMG_FIRE,d0		; 0.89b: Boss-Strahl brennt
	bsr	hurt
	movem.l	(sp)+,d0-d1
.nh:	cmp.w	#ARM_N,armi
	beq.s	.claw
	lea	bobgfx+BSEG_0_D,a0
	lea	bobgfx+BSEG_0_M,a1
	move.w	armi,d2
	add.w	frame,d2
	btst	#3,d2
	beq.s	.s0
	lea	bobgfx+BSEG_1_D,a0
	lea	bobgfx+BSEG_1_M,a1
.s0:	subq.w	#8,d0
	subq.w	#8,d1
	moveq	#BSEG_WW,d2
	moveq	#BSEG_H,d3
	bsr	bob_add
	addq.w	#1,armi
	bra	.seg
.claw:	lea	bobgfx+BCLAW_0_D,a0
	lea	bobgfx+BCLAW_0_M,a1
	btst	#3,frame+1
	beq.s	.c0
	lea	bobgfx+BCLAW_1_D,a0
	lea	bobgfx+BCLAW_1_M,a1
.c0:	sub.w	#16,d0
	sub.w	#12,d1
	moveq	#BCLAW_WW,d2
	moveq	#BCLAW_H,d3
	bra	bob_add
.x:	rts
; je Boss: Anker x, y (im Bossbild), Grundwinkel, Schlagwinkel
.tab:	dc.w	84,14,164,108		; Skorpion: vom Ruecken nach links oben, schlaegt nach links unten
	dc.w	30,84,104,150		; Leviathan (Flug): unter dem Kiefer, schlaegt nach links oben
	dc.w	70,10,164,108		; Schmelzkoloss
	dc.w	76,12,164,108		; Robo-Aal

; Waechterkugeln (0.46, seit 0.48 vom Fangarm abgeloest): zwei gepanzerte Kugeln kreisen um jeden Boss (in der Wutphase schneller).
; Beruehrung kostet Energie - man muss die Luecke abpassen, um an die Schwachstelle zu kommen.
boss_orbs:
	cmp.w	#3,lv_boss		; nur der Robo-Aal: Kugelblitze kreisen um ihn
	bne	.x
	cmp.w	#1,bstate
	bne	.x
	move.w	btimer,d6		; 0.106: Tempo bleibt (lernbar)
	lsr.w	#2,d6
	moveq	#1,d7
.o:	move.w	d6,d0
	and.w	#31,d0
	lea	sintab,a0
	move.b	(a0,d0.w),d1
	ext.w	d1
	addq.w	#8,d0
	and.w	#31,d0
	move.b	(a0,d0.w),d0
	ext.w	d0
	muls.w	#6,d0			; Bahn: 72 Pixel breit, 42 hoch (halbe Achsen)
	muls.w	#7,d1
	asr.w	#1,d1
	add.w	bx,d0
	add.w	by,d1
	move.w	bw,d2
	lsr.w	#1,d2
	add.w	d2,d0
	move.w	bh,d2
	lsr.w	#1,d2
	add.w	d2,d1
	sub.w	#16,d0
	sub.w	#12,d1
	move.l	hx,d2			; Beruehrung mit Held oder Gleiter?
	asr.l	#4,d2
	sub.w	d0,d2
	cmp.w	#-34,d2
	blt.s	.nh
	cmp.w	#22,d2
	bgt.s	.nh
	move.l	hy,d2
	asr.l	#4,d2
	sub.w	d1,d2
	cmp.w	#-40,d2
	blt.s	.nh
	cmp.w	#18,d2
	bgt.s	.nh
	movem.l	d0-d1/d6-d7,-(sp)
	moveq	#DMG_FIRE,d0
	bsr	hurt
	movem.l	(sp)+,d0-d1/d6-d7
.nh:	move.w	frame,d2
	lsr.w	#2,d2
	and.w	#3,d2
	mulu.w	#DC_ZAP_1_D-DC_ZAP_0_D,d2	; 0.99: soleil0815s Kugelblitze (Labor-Deko)
	lea	musbufA+DC_ZAP_0_D,a0
	lea	musbufA+DC_ZAP_0_M,a1
	add.l	d2,a0
	add.l	d2,a1
	moveq	#DC_ZAP_WW,d2
	moveq	#DC_ZAP_H,d3
	movem.l	d6-d7,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d6-d7
	add.w	#16,d6			; zweite Kugel gegenueber
	dbf	d7,.o
.x:	rts

; Boss-Strahl: 45 Bilder Warnlinie (blinkt, Warnton), dann 30 Bilder aktiv
draw_bossbeam:
	tst.w	bbeamt
	beq	.x
	cmp.w	#1,bstate
	beq.s	.on
	clr.w	bbeamt
	rts
.on:	subq.w	#1,bbeamt
	tst.w	lmode			; 0.121: im Flug haengt der Strahl am Boss (er bewegt sich weiter)
	beq.s	.on2
	move.w	by,d0
	add.w	bbeamo,d0
	move.w	d0,bbeamy
.on2:	move.w	bbeamt,d0
	cmp.w	#30,d0
	bge	.warnph
	cmp.w	#29,d0
	bne.s	.a1
	move.w	#1,sndefire
	move.w	#8,shake
.a1:	and.w	#1,d0
	bsr.s	.draw
	tst.w	skyfly			; 0.118: Muendungsfeuer am Kern (soleil0815s Waffenblatt)
	beq.s	.nbb
	move.w	bx,d0
	addq.w	#4,d0
	move.w	bbeamy,d1
	sub.w	#12,d1
	lea	bossbuf+SKBB,a0
	lea	bossbuf+SKBBM,a1
	moveq	#3,d2
	moveq	#24,d3
	bsr	bob_add
.nbb:
	move.l	hx,d0			; Treffer: Held links vom Boss und auf Strahlhoehe
	asr.l	#4,d0
	cmp.w	bx,d0
	bgt.s	.x
	move.l	hy,d1
	asr.l	#4,d1
	move.w	bbeamy,d2
	add.w	#46,d1			; Fuesse ueber dem Strahl: uebersprungen
	move.w	d2,d3
	subq.w	#5,d3
	cmp.w	d3,d1
	blt.s	.x
	sub.w	#38,d1			; Kopf unter dem Strahl: darunter weggetaucht (Flug)
	addq.w	#5,d2
	cmp.w	d2,d1
	bgt.s	.x
	moveq	#3,d0
	bra	hurt
.warnph:	btst	#2,d0
	beq.s	.x
	moveq	#2,d0
.draw:	lea	rbtab,a0
	move.l	(a0,d0.w*8),bbgfx
	move.l	4(a0,d0.w*8),bbgfx+4
	move.w	bx,d0
	add.w	#16,d0
	move.w	d0,bbi
.dl:	sub.w	#64,bbi
	move.w	bbi,d0
	add.w	#64,d0
	cmp.w	camx,d0
	ble.s	.x
	move.w	bbi,d0
	move.w	bbeamy,d1
	subq.w	#8,d1
	move.l	bbgfx,a0
	move.l	bbgfx+4,a1
	moveq	#RBEAM_WW,d2
	moveq	#RBEAM_H,d3
	bsr	bob_add
	bra.s	.dl
.x:	rts
rbtab:	dc.l	bobgfx+RBEAM_0_D,bobgfx+RBEAM_0_M,bobgfx+RBEAM_1_D,bobgfx+RBEAM_1_M,bobgfx+RBEAM_2_D,bobgfx+RBEAM_2_M

; Muendungsfeuer: kurzer Blitz am Lauf (nur zu Fuss; der Laser hat seine eigene Flamme)
draw_muzzle:
	tst.w	muzzle
	beq.s	.x
	subq.w	#1,muzzle
	tst.w	lmode
	bne.s	.x
	cmp.w	#1,wtype
	beq.s	.x
	move.l	hx,d0
	asr.l	#4,d0
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#MUZZLE_Y-8,d1
	tst.w	ducking
	beq.s	.nd
	addq.w	#DUCK_DY,d1
.nd:	lea	muztab,a2
	tst.w	muzzle			; erst gross, dann klein
	bne.s	.big
	addq.l	#8,a2
.big:	tst.w	facing
	bne.s	.l
	add.w	#41,d0
	addq.l	#8,a2
	addq.l	#8,a2
	bra.s	.d
.l:	sub.w	#27,d0
.d:	move.l	(a2)+,a0
	move.l	(a2),a1
	moveq	#MUZ_WW,d2
	moveq	#MUZ_H,d3
	bra	bob_add
.x:	rts
muztab:	dc.l	bobgfx+MUZ_L0_D,bobgfx+MUZ_L0_M,bobgfx+MUZ_L1_D,bobgfx+MUZ_L1_M
	dc.l	bobgfx+MUZ_R0_D,bobgfx+MUZ_R0_M,bobgfx+MUZ_R1_D,bobgfx+MUZ_R1_M

;-----------------------------------------------------------------------------
; Gleiter-Beiwerk: Triebwerksflamme, Pod (vorn Rammschild / hinten Rueckendeckung), Ladeglimmen, Doppelstrahl
update_pod:
	bsr	draw_shield
	tst.w	lmode
	beq	.out
	cmp.w	#4,gstate		; 0.115: Gleiter zerplatzt - keine Flamme, kein Pod, kein Glimmen in der Luft
	beq	.out
	; ---- Triebwerksflamme hinter dem Gleiter ----
	move.w	frame,d0
	lsr.w	#1,d0
	and.w	#3,d0
	lea	thrtab,a2
	move.l	(a2,d0.w*8),a0
	move.l	4(a2,d0.w*8),a1
	move.l	hx,d0
	asr.l	#4,d0
	sub.w	#29,d0
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#13,d1
	moveq	#THR_WW,d2
	moveq	#THR_H,d3
	bsr	bob_add
	tst.w	podlvl
	beq	.nopod
	; ---- Pod gleitet weich an seinen Platz ----
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#43,d0
	tst.w	podside
	beq.s	.fr
	sub.w	#43+29,d0
.fr:	lea	podx,a0
	bsr	.ease
	move.l	hy,d0
	asr.l	#4,d0
	add.w	#9,d0
	lea	pody,a0
	bsr	.ease
	; ---- gegnerische Schuesse abfangen ----
	move.w	podx,d0
	add.w	#14,d0
	move.w	pody,d3
	add.w	#12,d3
	lea	fires,a0
	moveq	#NFIRE-1,d4
.f:	tst.w	8(a0)
	beq.s	.fn
	move.w	(a0),d1
	asr.w	#2,d1
	sub.w	d0,d1
	cmp.w	#-22,d1
	blt.s	.fn
	cmp.w	#10,d1
	bgt.s	.fn
	move.w	2(a0),d1
	asr.w	#2,d1
	sub.w	d3,d1
	cmp.w	#-16,d1
	blt.s	.fn
	cmp.w	#10,d1
	bgt.s	.fn
	clr.w	8(a0)
	movem.l	d0/d3-d4/a0,-(sp)
	move.w	d3,d1
	bsr	spawn_spark
	movem.l	(sp)+,d0/d3-d4/a0
.fn:	lea	10(a0),a0
	dbf	d4,.f
	move.w	frame,d1		; Rammschaden alle 8 Bilder
	and.w	#7,d1
	bne.s	.nd
	move.w	d3,d1
	bsr	bullet_hit
.nd:	; ---- Pod zeichnen ----
	move.w	frame,d0
	lsr.w	#2,d0
	and.w	#3,d0
	tst.w	podside
	beq.s	.pf
	addq.w	#4,d0
.pf:	lea	podtab,a2
	move.l	(a2,d0.w*8),a0
	move.l	4(a2,d0.w*8),a1
	move.w	podx,d0
	move.w	pody,d1
	moveq	#POD_WW,d2
	moveq	#POD_H,d3
	bsr	bob_add
.nopod:	; ---- Ladeglimmen ----
	move.w	charge,d0		; 0.128 (soleil0815: "die Farbe passt ueberhaupt nicht"): an der Nase waechst soleil0815s
	cmp.w	#10,d0			; Wirbelkugel - voll geladen pulsiert sie
	blt.s	.ng
	lea	pbstab,a2
	cmp.w	#CHARGE_MIN,d0
	blt.s	.g
	btst	#1,frame+1
	beq.s	.g
	addq.l	#8,a2
.g:	move.l	(a2)+,a0
	move.l	(a2),a1
	bsr	.nose
	subq.w	#4,d0
	subq.w	#8,d1
	moveq	#PBS_WW,d2
	moveq	#PBS_H,d3
	bsr	bob_add
.ng:	bsr	pball_draw		; 0.127: fliegende Plasmakugel (der alte Doppelstrahl ist weg)
.out:	rts
; Punkt, an dem der Strahl entsteht: vor dem Pod, wenn er vorn sitzt, sonst am Bug -> d0/d1
.nose:	tst.w	podlvl
	beq.s	.bug
	tst.w	podside
	bne.s	.bug
	move.w	podx,d0
	add.w	#30,d0
	move.w	pody,d1
	add.w	#12,d1
	rts
.bug:	tst.w	lmode			; 0.122: im Flug sitzt die Ladekugel vor der Nase des Gleiters
	beq.s	.bgw
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#48,d0
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#21,d1
	rts
.bgw:	move.l	hx,d0
	asr.l	#4,d0
	add.w	#46,d0
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#MUZZLE_Y,d1
	rts
; d0 = Ziel, a0 = Zeiger auf die Koordinate: ein Viertel des Wegs je Bild, weite Spruenge sofort
.ease:	sub.w	(a0),d0
	beq.s	.e0
	cmp.w	#120,d0
	bgt.s	.snap
	cmp.w	#-120,d0
	blt.s	.snap
	move.w	d0,d2
	asr.w	#2,d2
	bne.s	.e1
	moveq	#1,d2
	tst.w	d0
	bpl.s	.e1
	moveq	#-1,d2
.e1:	add.w	d2,(a0)
.e0:	rts
.snap:	add.w	d0,(a0)
	rts
thrtab:	dc.l	bobgfx+THR_0_D,bobgfx+THR_0_M,bobgfx+THR_1_D,bobgfx+THR_1_M
	dc.l	bobgfx+THR_2_D,bobgfx+THR_2_M,bobgfx+THR_1_D,bobgfx+THR_1_M
podtab:	dc.l	bobgfx+POD_L0_D,bobgfx+POD_L0_M,bobgfx+POD_L1_D,bobgfx+POD_L1_M
	dc.l	bobgfx+POD_L2_D,bobgfx+POD_L2_M,bobgfx+POD_L3_D,bobgfx+POD_L3_M
	dc.l	bobgfx+POD_R0_D,bobgfx+POD_R0_M,bobgfx+POD_R1_D,bobgfx+POD_R1_M
	dc.l	bobgfx+POD_R2_D,bobgfx+POD_R2_M,bobgfx+POD_R3_D,bobgfx+POD_R3_M

; Schutzschild (0.65): vier Funkelsterne kreisen um Held oder Gleiter und blitzen auf - glitzert statt
; der grossen Blase und kostet den Blitter nur 4 kleine BOBs. Blinkt in den letzten 2 Sekunden.
draw_shield:
	tst.w	aegist			; 0.164l: Laufzeit des Aegis-Schutzes (nur er laesst durch den Laserzaun)
	beq.s	.ag
	tst.w	gstate
	bne.s	.ag
	subq.w	#1,aegist
.ag:	tst.w	shieldt
	beq	.x
	tst.w	gstate
	bne	.x
	subq.w	#1,shieldt
	bne.s	.on
	move.w	#1,huddirty		; 0.97: Schutz-Anzeige
	rts
.on:	cmp.w	#100,shieldt
	bgt.s	.d
	btst	#2,shieldt+1
	beq	.x
.d:	movem.l	d6-d7,-(sp)
	move.l	hx,d0			; 0.164o (soleil0815: "Schild + ... muss sauber laufen"): ueber leerer Luft zeichnen die
	asr.l	#4,d0			; Sterne ohne Sichern (wie die Luftsaeulen) - Ring-Rechteck einmal pruefen
	sub.w	#32,d0
	move.l	hy,d1
	asr.l	#4,d1
	sub.w	#40,d1
	moveq	#8,d2
	move.w	#112,d3
	bsr	airprep
	moveq	#5,d7			; 0.73 (soleil0815): Sterne auf zwei Ringen, gegenlaeufig - 0.164u (soleil0815: "1 und 2
.g:	move.w	frame,d6		; machen", gegen die Ruckler): sechs statt acht, je Ring drei um 120 Grad versetzt
	add.w	d6,d6
	btst	#0,d7
	beq.s	.ge
	neg.w	d6			; innerer Ring dreht andersherum
	addq.w	#5,d6			; innerer Ring versetzt
.ge:	move.w	d7,d0
	lsr.w	#1,d0			; Stern im Ring 0..2
	mulu.w	#11,d0			; 11 von 32 Schritten = 124 Grad
	add.w	d0,d6
	and.w	#31,d6
	lea	sintab,a0
	move.b	(a0,d6.w),d0		; x = sin * 2
	ext.w	d0
	add.w	d0,d0
	move.w	d6,d1
	addq.w	#8,d1
	and.w	#31,d1
	move.b	(a0,d1.w),d1		; y = cos * 2,5
	ext.w	d1
	move.w	d1,d2
	asr.w	#1,d2
	add.w	d2,d1
	add.w	d1,d1
	btst	#0,d7			; innerer Ring: drei Viertel des Radius
	beq.s	.gr
	move.w	d0,d2
	asr.w	#2,d2
	sub.w	d2,d0
	move.w	d1,d2
	asr.w	#2,d2
	sub.w	d2,d1
.gr:	move.l	hx,d2
	asr.l	#4,d2
	add.w	d2,d0
	add.w	#8,d0
	move.l	hy,d2
	asr.l	#4,d2
	add.w	d2,d1
	add.w	#14,d1
	tst.w	lmode
	beq.s	.nf
	add.w	#6,d0
	subq.w	#6,d1
.nf:	move.w	frame,d2		; Funkeln: jedes Bild 0..3 versetzt
	lsr.w	#2,d2
	add.w	d7,d2
	and.w	#3,d2
	lea	.gl(pc),a0
	tst.w	aegist			; 0.164l (soleil0815: "der Schutz zum Zuenden soll nie aussehen wie der normale
	beq.s	.gn			; Schild"): Aegis funkelt golden
	lea	.agt(pc),a0
.gn:	move.l	4(a0,d2.w*8),a1
	move.l	(a0,d2.w*8),a0
	moveq	#GLINT_WW,d2
	moveq	#GLINT_H,d3
	bsr	airpiece
	bne.s	.gs
	addq.l	#1,a1			; Merker: schneller Weg in bob_draw_n
.gs:	bsr	bob_add
	dbf	d7,.g
	movem.l	(sp)+,d6-d7
.x:	rts
.gl:	dc.l	bobgfx+GLINT_0_D,bobgfx+GLINT_0_M,bobgfx+GLINT_1_D,bobgfx+GLINT_1_M
	dc.l	bobgfx+GLINT_2_D,bobgfx+GLINT_2_M,bobgfx+GLINT_3_D,bobgfx+GLINT_3_M
.agt:	dc.l	bobgfx+AGLINT_0_D,bobgfx+AGLINT_0_M,bobgfx+AGLINT_1_D,bobgfx+AGLINT_1_M
	dc.l	bobgfx+AGLINT_2_D,bobgfx+AGLINT_2_M,bobgfx+AGLINT_3_D,bobgfx+AGLINT_3_M

; Aufgeladener Doppelstrahl: trifft sofort alles auf seiner Linie bis zur naechsten Wand
fire_charge:				; 0.127 (soleil0815: Ladeschuss wie R-Type): eine Plasmakugel fliegt los, je laenger
	bra	pball_fire		; geladen, desto groesser - sie durchschlaegt mehrere Gegner (nur im Flug)

;-----------------------------------------------------------------------------
; 0.127 Plasmakugel (Flug). d0 = Ladung beim Loslassen (>= PB_MIN). Groesse 1..3: Schaden, Reichweite durch
; Gegner (2, 4, 8 Treffer), Radius; schwerer Klang, tiefer je groesser.
PB_MIN	equ	20
PB_MAXH	equ	8
pball_fire:
	movem.l	d0-d2,-(sp)
	moveq	#1,d2
	cmp.w	#35,d0
	blt.s	.s
	moveq	#2,d2
	cmp.w	#CHARGE_MIN,d0
	blt.s	.s
	moveq	#3,d2
.s:	tst.w	pbs			; noch eine unterwegs: die neue ersetzt sie
	beq.s	.n
	bsr	pball_end
.n:	move.w	d2,pbs
	clr.w	pbn
	clr.w	pbboss
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#48,d0
	move.w	d0,pbx
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#21,d1
	move.w	d1,pby
	move.w	d2,sndchg		; Klang je Groesse (main.s: 2..4)
	addq.w	#1,sndchg
	add.w	d2,d2
	addq.w	#2,d2
	cmp.w	shake,d2
	ble.s	.k
	move.w	d2,shake
.k:	movem.l	(sp)+,d0-d2
	rts

; Kugel endet: Explosion, aus
pball_end:
	movem.l	d0-d1,-(sp)
	move.w	pbx,d0
	subq.w	#8,d0
	move.w	pby,d1
	subq.w	#8,d1
	bsr	spawn_expl
	clr.w	pbs
	movem.l	(sp)+,d0-d1
	rts

; jedes Bild (update_bullets): fliegen, Wand, Gegner (jeder nur einmal), Boss (einmal)
pball_tick:
	tst.w	pbs
	beq	.x
	movem.l	d0-d7/a0-a2,-(sp)
	addq.w	#7,pbx
	move.w	pbx,d0
	sub.w	camx,d0
	cmp.w	#340,d0
	ble.s	.on
	clr.w	pbs			; aus dem Bild
	bra	.out
.on:	move.w	pbx,d0
	addq.w	#4,d0
	move.w	pby,d1
	bsr	solid
	beq.s	.nw
	bsr	pball_end		; Fels
	bra	.out
.nw:	move.w	pbs,d4
	move.b	.rad-1(pc,d4.w),d4	; Radius
	ext.w	d4
	lea	actlist,a1
	move.w	nact,d7
	beq	.boss
	subq.w	#1,d7
.e:	move.l	(a1)+,a2
	tst.w	E_ALIVE(a2)
	beq	.n
	lea	pbhit,a0
	move.w	pbn,d6
	bra.s	.hc
.hl:	cmp.l	(a0)+,a2
	beq	.n
.hc:	dbf	d6,.hl
	move.w	E_X(a2),d2		; Gegner: x .. x+32, y .. y+30
	asr.w	#2,d2
	move.w	pbx,d3
	add.w	d4,d3
	cmp.w	d2,d3
	blt	.n
	add.w	#32,d2
	move.w	pbx,d3
	sub.w	d4,d3
	cmp.w	d2,d3
	bgt	.n
	move.w	E_Y(a2),d2
	move.w	pby,d3
	add.w	d4,d3
	cmp.w	d2,d3
	blt	.n
	add.w	#30,d2
	move.w	pby,d3
	sub.w	d4,d3
	cmp.w	d2,d3
	bgt	.n
	move.w	pbn,d0			; Treffer merken
	lsl.w	#2,d0
	lea	pbhit,a0
	move.l	a2,(a0,d0.w)
	addq.w	#1,pbn
	move.w	#6,E_FLASH(a2)
	move.w	#1,sndhit
	move.w	pbs,d0
	move.b	.dmg-1(pc,d0.w),d0
	ext.w	d0
	sub.w	d0,E_HP(a2)
	bgt.s	.alive
	bsr	enemy_killed
.alive:	move.w	pbs,d0
	move.b	.maxh-1(pc,d0.w),d0
	ext.w	d0
	cmp.w	pbn,d0
	bgt.s	.n
	bsr	pball_end		; verbraucht
	bra	.out
.n:	dbf	d7,.e
.boss:	tst.w	pbboss
	bne	.out
	cmp.w	#1,bstate
	bne	.out
	move.w	bx,d2
	addq.w	#8,d2
	move.w	pbx,d3
	add.w	d4,d3
	cmp.w	d2,d3
	blt	.out
	add.w	bw,d2
	move.w	pbx,d3
	sub.w	d4,d3
	cmp.w	d2,d3
	bgt	.out
	move.w	by,d2
	addq.w	#8,d2
	move.w	pby,d3
	add.w	d4,d3
	cmp.w	d2,d3
	blt	.out
	add.w	bh,d2
	move.w	pby,d3
	sub.w	d4,d3
	cmp.w	d2,d3
	bgt	.out
	move.w	#1,pbboss
	move.w	pbs,d0			; Panzer 2/4/8, offenes Maul das Dreifache
	moveq	#1,d1
	lsl.w	d0,d1
	tst.w	bopen
	beq.s	.bp
	mulu.w	#3,d1
.bp:	cmp.w	#1,lv_boss		; 0.150: der Leviathan ist gegen den Superstrahl empfindlich - doppelt
	bne.s	.bp2
	add.w	d1,d1
.bp2:	tst.w	addsup			; 1.0: solange die Helfer leben, kein Schaden am Boss
	beq.s	.bp3
	moveq	#0,d1
.bp3:	move.w	#4,bflash
	sub.w	d1,bhp
	bgt.s	.bk
	move.w	#2,bstate
	move.w	#1,sndbdie
	clr.w	btimer
.bk:	bsr	pball_end		; am Boss zerplatzt sie
.out:	movem.l	(sp)+,d0-d7/a0-a2
.x:	rts
.rad:	dc.b	8,12,17
.dmg:	dc.b	6,12,24
.maxh:	dc.b	2,4,PB_MAXH
	even

; 0.128 zeichnen (soleil0815s Blatt): Groesse 1 Wirbelkugel, 2 kurzer Wirbelstrahl, 3 langer Wirbelstrahl (3 Bilder)
pball_draw:
	tst.w	pbs
	beq	.x
	movem.l	d0-d5/a0-a2,-(sp)
	move.w	frame,d4
	lsr.w	#1,d4
	move.w	pby,d1
	subq.w	#8,d1
	move.w	pbx,d0
	cmp.w	#2,pbs
	bgt.s	.big
	beq.s	.mid
	lea	pbstab,a2
	and.w	#1,d4
	subq.w	#8,d0
	moveq	#PBS_WW,d2
	bra.s	.d
.mid:	lea	pbmtab,a2
	and.w	#1,d4
	sub.w	#24,d0
	moveq	#PBM_WW,d2
	bra.s	.d
.big:	lea	pbltab,a2
	and.l	#$ffff,d4
	divu.w	#3,d4
	swap	d4
	sub.w	#56,d0
	moveq	#PBL_WW,d2
.d:	lsl.w	#3,d4
	move.l	4(a2,d4.w),a1
	move.l	(a2,d4.w),a0
	moveq	#16,d3
	bsr	bob_add
	movem.l	(sp)+,d0-d5/a0-a2
.x:	rts
pbstab:	dc.l	bobgfx+PBS_0_D,bobgfx+PBS_0_M,bobgfx+PBS_1_D,bobgfx+PBS_1_M
pbmtab:	dc.l	bobgfx+PBM_0_D,bobgfx+PBM_0_M,bobgfx+PBM_1_D,bobgfx+PBM_1_M
pbltab:	dc.l	bobgfx+PBL_0_D,bobgfx+PBL_0_M,bobgfx+PBL_1_D,bobgfx+PBL_1_M,bobgfx+PBL_2_D,bobgfx+PBL_2_M

; 0.98: Bild abdunkeln (Helligkeit d0 0..16) - rechnet jetzt, schreibt im naechsten Austastbereich (dim_vbl)
dim_set:
	cmp.w	dimlvl,d0
	beq.s	.x
	move.w	d0,dimlvl
	bsr	fade_calc
	move.w	#1,dimw
.x:	rts
dim_vbl:
	tst.w	dimw
	beq.s	.x
	clr.w	dimw
	movem.l	d0/d6-d7/a0-a2,-(sp)
	bsr	fade_write
	movem.l	(sp)+,d0/d6-d7/a0-a2
	lea	CUSTOM,a6
.x:	rts

; 0.98 (soleil0815: "der Boss steht einfach so da"): Auftritt je Boss, waehrend der Warnung (bwarn zaehlt
; BWARNT..1). Alle: das Licht geht langsam aus. Skorpion: rotes Stroboskop, WARNING-Schriftzug, Steinschlag.
; Koloss: tiefer dunkel, Glut flackert. Aal (Labor): das Licht flackert wie bei einem Kurzschluss.
boss_intro_fx:
	movem.l	d0-d7/a0-a4,-(sp)
	move.w	#BWARNT,d0
	sub.w	bwarn,d0		; d0 = vergangene Bilder
	move.w	d0,d5
	move.w	lv_boss,d4
	; Helligkeit: 16 -> 7 (Koloss 5)
	moveq	#7,d2
	cmp.w	#2,d4
	bne.s	.h1
	moveq	#5,d2
.h1:	lsr.w	#3,d0
	moveq	#16,d1
	sub.w	d0,d1
	cmp.w	d2,d1
	bge.s	.h2
	move.w	d2,d1
.h2:	cmp.w	#3,d4			; Aal: Flackern
	bne.s	.h3
	cmp.w	#40,d5
	blt.s	.h3
	move.w	rnd,d0
	and.w	#7,d0
	bne.s	.h3
	move.w	rnd,d1
	and.w	#7,d1
	addq.w	#3,d1
	move.w	#1,sndarc		; Knistern (0.108: elektrisches Knistern statt Heldenlaser)
.h3:	move.w	d5,d0
	and.w	#3,d0
	bne.s	.h4
	move.w	d1,d0
	bsr	dim_set
.h4:	tst.w	d4			; ---- Skorpion ----
	beq.s	.h5
	cmp.w	#6,d4			; 0.141 (soleil0815: "beim letzten Boss das Warning wie beim allerersten - fand ich
	bne	.x			; ziemlich cool"): Riesenroboter bekommt Stroboskop, Steinschlag und WARNING
.h5:
	cmp.w	#60,d5
	blt	.x
	move.w	d5,d0			; Stroboskop: alle 12 Bilder ein roter Blitz
	divu.w	#12,d0
	swap	d0
	tst.w	d0
	bne.s	.s1
	move.w	#1,flashred
	move.w	#2,flashcnt
.s1:	move.w	d5,d0			; Steinschlag aus der Decke
	and.w	#7,d0
	bne.s	.s2
	move.w	rnd,d0
	and.w	#255,d0
	add.w	#32,d0
	add.w	camx,d0
	move.w	camy,d1
	add.w	#24,d1
	move.w	rnd,d2
	and.w	#63,d2
	add.w	d2,d1
	bsr	spawn_spark
.s2:	btst	#4,d5			; WARNING blinkt mitten im Bild
	beq.s	.x
	move.w	camx,d0
	add.w	#80,d0
	move.w	camy,d1
	add.w	#56,d1
	moveq	#DC_WARNB_WW,d2
	moveq	#DC_WARNB_H,d3
	lea	musbufA+DC_WARNB_0_D,a0
	lea	musbufA+DC_WARNB_0_M,a1
	bsr	mvbob
.x:	movem.l	(sp)+,d0-d7/a0-a4
	rts

; Paletten-Blitz der Superwaffe: Hintergrundfarben (16-31) kurz weiss, danach genau diese 16 wieder
; herstellen. Wird direkt nach waitvbl aufgerufen (Zeile 300, Copperliste ist fertig) - mitten im Bild
; wuerde das Umschalten der Farbbank mit der Copperliste kollidieren (falsche Farben, Fehler in 0.32-0.38).
flash_vbl:
	tst.w	flashcnt
	beq.s	.x
	subq.w	#1,flashcnt
	beq.s	.rest
	move.w	#$1020,BPLCON3(a6)
	lea	COLOR00+16*2(a6),a0
	moveq	#15,d0
	move.w	#$fff,d1
	tst.w	flashred		; 0.98: rotes Stroboskop vor dem Skorpion
	beq.s	.c
	move.w	#$c10,d1
.c:	move.w	d1,(a0)+
	dbf	d0,.c
	rts
.rest:	clr.w	flashred
	move.l	lv_pal,a1
	cmp.w	#16,dimlvl		; abgedunkelt: die gedimmten Farben zurueck
	bhs.s	.r16
	lea	fadepal,a1
.r16:
	lea	16*4(a1),a1
	move.l	a1,a2
	move.w	#$1020,BPLCON3(a6)
	lea	COLOR00+16*2(a6),a0
	moveq	#15,d0
.h:	move.w	(a1),(a0)+
	addq.l	#4,a1
	dbf	d0,.h
	move.w	#$1220,BPLCON3(a6)
	lea	COLOR00+16*2(a6),a0
	moveq	#15,d0
.l:	move.w	2(a2),(a0)+
	addq.l	#4,a2
	dbf	d0,.l
	move.w	#$1020,BPLCON3(a6)
.x:	rts

; Ereignisse im Level (0.56): Tabelle je Level, 8 Worte je Eintrag:
;   Art, x0, y0, x1, y1 (Kasten fuer Heldenmitte x / Heldenkopf y), p1, p2, p3.   Ende: 0.
;   1 Einsturz (Kacheln p1..p2 in Zeile p3)   2 Hinterhalt (p1 Drohnen auf Hoehe p3)
;   3 Alarmzone (solange man drin ist)        5 Verfolgung (Feuerwand von p1 bis p2, Boden p3)
;   6 Waechter (Gegnerart p2 bei x p1, y p3, 30 Treffer)
; Jedes Ereignis loest einmal aus (ausser Alarm); nach einem Heldentod gilt alles wieder.
EVSIZE	equ	16
; 0.99 (soleil0815: "die Rebound-Kugeln sollen wie Metallkugeln aussehen"): die drei Schussfarben (Sprite 4,
; Palette 41-43, vom Helden nicht benutzt) werden bei der Kugelwaffe stahlgrau, sonst wieder die Glut des Blatts.
; Geschrieben wird im Bildwechsel (dimw -> dim_vbl -> fade_write), in Fluglevel nie (das Schiff nutzt die Farben).
ball_pal:				; 0.112: auch Lenkrakete (blau-tuerkis, .mt) - sonst Glut (balorig)
	tst.w	lmode
	bne	.x
	tst.w	statshow		; 0.106: Bilanz-Tafel nutzt die Sprite-Farben
	bne	.x
	cmp.w	#33,lvfadein		; waehrend des Einblendens nicht (das Einblenden liest lv_pal ohnehin neu)
	blt	.x
	move.l	lv_pal,a0		; Zustand steht in der Palette selbst (auch nach Neuladen richtig)
	lea	41*4(a0),a0
	lea	balorig,a1
	move.l	(a0),d1
	lea	.st(pc),a2
	cmp.w	#3,wtype
	beq.s	.t
	lea	.mt(pc),a2
	cmp.w	#4,wtype
	beq.s	.t
	cmp.l	.st(pc),d1		; Glut gewuenscht: nur zurueck, wenn gerade Stahl oder Tuerkis
	beq.s	.r
	cmp.l	.mt(pc),d1
	bne.s	.x
.r:	move.l	(a1)+,(a0)+
	move.l	(a1)+,(a0)+
	move.l	(a1)+,(a0)+
	bra.s	.d
.t:	cmp.l	(a2),d1
	beq.s	.x			; schon richtig
	cmp.l	.st(pc),d1		; von Glut kommend: Glut sichern
	beq.s	.cp
	cmp.l	.mt(pc),d1
	beq.s	.cp
	move.l	(a0),(a1)
	move.l	4(a0),4(a1)
	move.l	8(a0),8(a1)
.cp:	move.l	(a2)+,(a0)+
	move.l	(a2)+,(a0)+
	move.l	(a2)+,(a0)+
.d:	movem.l	d1-d7/a0-a6,-(sp)
	move.w	dimlvl,d0
	bsr	fade_calc
	movem.l	(sp)+,d1-d7/a0-a6
	move.w	#1,dimw
.x:	rts
; 0.112 Heldenrakete: dunkelblau, tuerkis, helles Cyan (AGA-Paare hi, lo)
.mt:	dc.w	$0137,$0040,$03bd,$005a,$0dff,$0aff
; 0.101 soleil0815s Rebound-Kugel: Stahl dunkel, gluehender Rand, Glanzlicht als AGA-Paare hi, lo
.st:	dc.w	$0345,$0c20,$0e52,$0aa4,$0eef,$0dfb
; 0.98b: naechste Drohne des laufenden Hinterhalts (links und rechts ueber dem Helden: -100, -44, 12, 68, 124)
; 0.103: Abgang in den Aufzug. 1: der Held laeuft von selbst nach rechts bis in die Kabine; 2: er ist drin
; (unsichtbar), die Tuer schlaegt mit schwerem Riegel und kurzem Beben zu, dann grollt der Aufzug hinab.
; 0.104: Kriecher/Waechter/Drohne zeigen in Giesserei und Labor eigene Grafik (enemrb), sonst die bisherige
enem_theme:
	movem.l	d0/a0-a1,-(sp)
	lea	enemstd,a0		; Sicherung der Standard-Eintraege einmal anlegen
	tst.l	(a0)
	bne.s	.h
	lea	enemgfx,a1
	moveq	#47,d0
.c0:	move.l	(a1)+,(a0)+
	dbf	d0,.c0
.h:	lea	enemstd,a0
	clr.w	ethm
	clr.l	scanact			; 0.107
	tst.w	lmode
	bne.s	.cp
	cmp.w	#2,lv_boss		; Giesserei
	beq.s	.rb
	cmp.w	#6,lv_boss		; 0.132: Kern mit dem Roboter - wie Labor
	beq.s	.lb
	cmp.w	#5,lv_boss		; 0.131: Turm (wie Giesserei: Waechter spucken, Fledermaeuse lassen Funken regnen),
	bne.s	.n5			; Kern (wie Labor: Krabbler springen, Irrlichter mit Scanstrahl und Blitz)
	tst.w	lv_noboss
	bne.s	.rb
	bra.s	.lb
.n5:	cmp.w	#3,lv_boss		; Labor
	bne.s	.cp
.lb:	move.w	#1,ethm			; 0.106: 2 = Labor, 1 = Giesserei - eigenes Verhalten (enem106.s)
.rb:	addq.w	#1,ethm
	lea	enemrb,a0
.cp:	lea	enemgfx,a1
	moveq	#47,d0
.c1:	move.l	(a0)+,(a1)+
	dbf	d0,.c1
	; 0.114: Sky Raid (Flug, Leviathan) - Drohne, Schwarm, Geschuetz, Pfeil, Welle aus soleil0815s Blaettern
	lea	enemhstd,a0		; Sicherung der Eintrage 32..143 einmal anlegen
	tst.l	(a0)
	bne.s	.h2
	lea	enemgfx+32*4,a1
	moveq	#111,d0
.c2:	move.l	(a1)+,(a0)+
	dbf	d0,.c2
.h2:	clr.w	skyfly
	tst.w	lmode
	beq.s	.c3
	cmp.w	#1,lv_boss
	bne.s	.c3
	move.w	#1,skyfly
	lea	enemfly,a0
	lea	enemgfx+32*4,a1
	moveq	#111,d0
	bra.s	.c4
.c3o:	lea	enemore,a0		; 0.125: Ore Belt - eigene Gegner aus soleil0815s Blatt
	lea	enemgfx+32*4,a1
	moveq	#111,d0
	bra.s	.c4
.c3:	tst.w	lmode
	beq.s	.c3s
	cmp.w	#4,lv_boss
	beq.s	.c3o
.c3s:	lea	enemhstd+16*4,a0	; 0.121 (soleil0815: "im Labor keine Scannerdrohnen mehr"): seit 0.114 kamen hier auch
	lea	enemgfx+48*4,a1		; die Drohnen (Eintraege 32-47) aus der Standardtabelle zurueck und ueberschrieben
	moveq	#95,d0			; die eigenen Drohnen von Giesserei und Labor - jetzt erst ab Eintrag 48
.c4:	move.l	(a0)+,(a1)+
	dbf	d0,.c4
	; 0.115: Sky Raid - Gegnerschuesse (Glutkugel, Fleischkapsel, Panzerkugel, Bio-Rakete) und Einschlaege
	lea	firehstd,a0		; aus soleil0815s Blaettern; Sicherung der Standardtabelle einmal anlegen
	tst.l	(a0)
	bne.s	.h3
	lea	firegfx,a1
	moveq	#63+6,d0
.c5:	move.l	(a1)+,(a0)+
	dbf	d0,.c5
.h3:	lea	firehstd,a0
	tst.w	skyfly
	beq.s	.c6
	lea	firefly,a0
.c6:	lea	firegfx,a1
	moveq	#63+6,d0
.c7:	move.l	(a0)+,(a1)+
	dbf	d0,.c7
	movem.l	(sp)+,d0/a0-a1
	rts

; 0.106: beide Zahlen zusammen gross in der Bildmitte (panel.s stat_show)
stat_big:
	tst.w	statshow
	bne	.x
	clr.w	stattm
	clr.w	statrel
	movem.l	d0-d5/a0-a1,-(sp)
	moveq	#0,d2			; Geheimraeume gefunden / gesamt
	moveq	#0,d3
	move.l	lv_event,d0
	beq.s	.sh
	move.l	d0,a0
	lea	evdone,a1
.se:	tst.w	(a0)
	beq.s	.sh
	cmp.w	#7,(a0)
	bne.s	.sn
	addq.w	#1,d3
	tst.b	(a1)
	beq.s	.sn
	addq.w	#1,d2
.sn:	lea	EVSIZE(a0),a0
	addq.l	#1,a1
	bra.s	.se
.sh:	moveq	#0,d4			; Kapseln (jede Faehigkeit einmal)
	moveq	#0,d5
	move.l	lv_gate,d0
	beq.s	.ih
	move.l	d0,a0
	moveq	#0,d1
.ie:	tst.w	(a0)
	beq.s	.ih
	cmp.w	#1,(a0)
	bne.s	.in
	move.w	6(a0),d0
	btst	d0,d1
	bne.s	.in
	bset	d0,d1
	addq.w	#1,d5
	btst	d0,abil+1
	beq.s	.in
	addq.w	#1,d4
.in:	addq.l	#8,a0
	bra.s	.ie
.ih:	move.w	d3,d0
	or.w	d5,d0
	beq.s	.q
	move.w	d2,d0
	move.w	d3,d1
	move.w	d4,d2
	move.w	d5,d3
	bsr	stat_show
.q:	movem.l	(sp)+,d0-d5/a0-a1
.x:	rts

exit_tick:
	move.w	exitseq,d0
	beq.s	.x
	addq.w	#1,exitt
	cmp.w	#1,d0
	bne.s	.in
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#22,d0			; Mitte des Helden
	move.w	liftx,d1
	add.w	#24,d1			; Mitte der Kabine
	cmp.w	d1,d0
	bge.s	.cl
	cmp.w	#150,exitt		; haengt er fest (Gegner, Kante): trotzdem einsteigen
	blt.s	.x
.cl:	move.w	#2,exitseq
	move.w	#1,exithide
	clr.w	exitt
	move.w	#1,sndcore		; schwerer Riegel
	move.w	#10,shake
	move.w	#60,gtimer		; ab hier wie nach dem Boss: Kristalle abrechnen, ausblenden
.x:	rts
.in:	cmp.w	#14,exitt		; kurz danach: der Aufzug faehrt hinab
	bne.s	.x
	move.w	#1,snddoom
	move.w	#30,shake
	rts

amb_tick:
	tst.w	ambwarn			; 0.112: Ankuendigung (Alarmlichter, danach Lichter aus)
	beq.s	.nw
	subq.w	#1,ambwarn
	tst.w	ambwarn
	bne.s	.nw
	tst.w	evalon			; laeuft ein Alarm, behaelt er seine Lichter
	bne.s	.nw
	move.l	lv_cyc0,lv_cyc
.nw:	tst.w	ambn
	beq	.x
	subq.w	#1,ambt
	bne.s	.x
	move.w	#6,ambt
	move.l	guardp,d0		; 0.164 (soleil0815: "wenn gleichzeitig ein Hinterhalt kommt und ein Zwischenboss, bricht
	beq.s	.ng			; die Framerate ein"): solange ein Zwischenboss lebt, warten die Hinterhalt-Gegner
	move.l	a0,-(sp)
	move.l	d0,a0
	tst.w	E_ALIVE(a0)
	move.l	(sp)+,a0
	bne	.x
.ng:	move.w	#AMBCAP,d0		; 0.106: Hinterhalt kommt in Wellen - erst wenn wenige Gegner im Bild sind
	cmp.w	#2,ethm			; 0.107: im Labor hoechstens 2 Scannerdrohnen zugleich
	bne.s	.ac
	moveq	#2,d0
.ac:	movem.l	d1-d3/a0,-(sp)		; 0.108 (soleil0815: Einbrueche bei vielen Drohnen): alle lebenden Drohnen zaehlen,
	lea	enemies,a0		; nicht nur die sichtbaren (nact) - sonst kommen immer neue nach
	move.w	#NENEMY-1,d2
	moveq	#0,d1
.acl:	tst.w	E_ALIVE(a0)
	beq.s	.acn
	cmp.w	#3,E_TYPE(a0)
	bne.s	.acn
	move.w	E_X(a0),d3		; nur in der Naehe (Bild + 96 Pixel ringsum)
	asr.w	#2,d3
	sub.w	camx,d3
	cmp.w	#-96,d3
	blt.s	.acn
	cmp.w	#416,d3
	bgt.s	.acn
	move.w	E_Y(a0),d3
	sub.w	camy,d3
	cmp.w	#-96,d3
	blt.s	.acn
	cmp.w	#GH+96,d3
	bgt.s	.acn
	addq.w	#1,d1
.acn:	lea	ESIZE(a0),a0
	dbf	d2,.acl
	cmp.w	nact,d1
	bge.s	.acm
	move.w	nact,d1
.acm:	cmp.w	d1,d0
	movem.l	(sp)+,d1-d3/a0
	bgt.s	.go
	move.w	#12,ambt
	rts
.go:	subq.w	#1,ambn
	movem.l	d0-d6/a0,-(sp)
	bsr	ev_slot
	beq.s	.d
	move.w	ambi,d4
	mulu.w	#28,d4
	addq.w	#1,ambi
	move.w	#3,E_TYPE(a0)
	move.w	d4,d0
	add.w	d0,d0
	add.w	ambhx,d0
	sub.w	#100,d0
	cmp.w	#8,level		; 0.134 (soleil0815: "so unfair platziert, dass ich keine Chance habe auszuweichen"): im Tal
	blt.s	.atn			; (noch ohne Waffe) kommen die Waechter nie ueber dem Helden heraus, sondern
	cmp.w	#9,level		; abwechselnd links und rechts gut 9-14 Kacheln entfernt
	bgt.s	.atn
	move.w	ambi,d0			; (schon um 1 erhoeht: 1, 2, 3)
	add.w	d0,d0
	move.w	.atab-2(pc,d0.w),d0
	add.w	ambhx,d0
	bra.s	.atn
.atab:	dc.w	-170,150,-230,210,-170,150
.atn:	tst.w	addsup			; 1.0 (soleil0815: "erst die Helfer weg"): im Bosskampf in Sprung-Schusshoehe
	bne.s	.abs			; ueber dem Helden statt unter der hohen Arenadecke - sonst nur mit Bomben
	cmp.w	#1,bstate		; erreichbar
	bne.s	.anb
.abs:	move.l	hy,d1
	asr.l	#4,d1
	sub.w	#40,d1
	move.w	#-1,ambcy
	bra.s	.ach
.anb:	bsr	amb_ceil		; 0.112: Decke ueber der Stelle suchen - die Drohne bricht dort heraus
	bne.s	.ach
	move.w	d4,d1			; keine Decke im Bild: wie bisher oben im Bild
	and.w	#63,d1
	lsr.w	#1,d1
	add.w	camy,d1
	add.w	#30,d1
.ach:	moveq	#13,d5			; 0.108 (soleil0815: "Scannerdrohnen stecken in der Decke"): steckt die Stelle im Fels,
.afr:	bsr	amb_free		; so weit absinken, bis die Drohne ganz frei ist (sie halten danach ihre Hoehe) -
	beq.s	.afo			; findet sich nichts, kommt diese Drohne gar nicht
	addq.w	#8,d1
	dbf	d5,.afr
	bra.s	.d
.afo:	move.w	d0,d2
	lsl.w	#2,d2
	move.w	d2,E_X(a0)
	move.w	d1,E_Y(a0)
	move.w	d1,E_BASEY(a0)
	move.w	d4,E_ANIM(a0)
	move.w	#-3,E_VX(a0)
	move.w	#2,E_HP(a0)
	move.w	#1,E_ALIVE(a0)
	clr.w	nearcnt
	bsr	spawn_sexpl		; sie brechen aus der Decke (0.99: kleine Explosion - die grosse kostete ein Bild)
	tst.w	ambcy			; 0.112: aus der Decke: Truemmer fallen herab
	bmi.s	.d
	move.b	#1,debdn
	move.b	#0,debkind
	tst.w	ethm
	beq.s	.dk
	move.b	#1,debkind		; Giesserei/Labor: Metallsplitter
.dk:	move.w	E_X(a0),d0
	asr.w	#2,d0
	add.w	#10,d0
	move.w	ambcy,d1
	bsr	spawn_debris
	add.w	#12,d0
	bsr	spawn_debris
	clr.b	debdn
	clr.b	debkind
.d:	movem.l	(sp)+,d0-d6/a0
.x:	rts

; 0.112: Decke ueber der Spawnstelle d0 (Pixel, linke Kante) suchen: vom Helden aus aufwaerts bis zum Bildrand.
; Gefunden: d1 = erste freie Zeile unter der Decke, ambcy = Deckenunterkante, Z=0. Sonst ambcy = -1, Z=1.
amb_ceil:
	movem.l	d0/d2-d5/a0,-(sp)
	move.w	#-1,ambcy
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#8,d1
	add.w	#16,d0			; Mitte der Drohne
	move.w	d0,d4
	moveq	#13,d5
.cl:	sub.w	#16,d1
	move.w	camy,d2
	sub.w	#8,d2
	cmp.w	d2,d1
	blt.s	.no
	move.w	d4,d0
	bsr	solid			; (veraendert d2, d3, a0)
	bne.s	.hit
	dbf	d5,.cl
.no:	moveq	#0,d1			; Z=1 (movem laesst die Flags stehen)
	movem.l	(sp)+,d0/d2-d5/a0
	rts
.hit:	and.w	#$fff0,d1
	add.w	#16,d1
	move.w	d1,ambcy
	addq.w	#2,d1			; Z=0
	movem.l	(sp)+,d0/d2-d5/a0
	rts

; 0.108: Drohne (32 x 24 ab d0/d1, Pixel) frei von Fels? -> Z=1 wenn frei (sichert alle Register)
amb_free:
	movem.l	d0-d4/a0,-(sp)
	move.w	d0,d4
	addq.w	#4,d0
	addq.w	#2,d1
	bsr	solid
	bne.s	.af
	add.w	#24,d0
	bsr	solid
	bne.s	.af
	add.w	#20,d1
	bsr	solid
	bne.s	.af
	move.w	d4,d0
	addq.w	#4,d0
	bsr	solid
	bne.s	.af
	add.w	#12,d0
	sub.w	#10,d1
	bsr	solid
.af:	movem.l	(sp)+,d0-d4/a0
	rts

; 0.166a (soleil0815: "beim Ore-Belt-Boss kamen kleine Asteroiden durchs Bild, denen man zusaetzlich ausweichen musste -
; fand ich nicht schlecht"): waehrend des Kampfs gegen den Erzfresser zieht etwa alle 1,3 s ein kleiner Brocken von
; rechts oben schraeg nach links unten durchs Bild (Starthoehe aus einer festen Folge) - ausweichen.
; Aendert keine Register.
ore_rain:
	cmp.w	#4,lv_boss
	bne.s	.x
	tst.w	gstate
	bne.s	.x
	tst.w	bhp
	ble.s	.x
	move.w	btimer,d0
	and.w	#63,d0
	bne.s	.x
	movem.l	d0-d4,-(sp)
	move.w	btimer,d4
	lsr.w	#6,d4
	and.w	#7,d4
	move.b	.oy(pc,d4.w),d1
	ext.w	d1
	add.w	camy,d1
	move.w	camx,d0
	add.w	#312,d0
	moveq	#-10,d2			; schraeg von rechts oben nach links unten (2,5 Pixel links, 1,25 Pixel runter)
	moveq	#5,d3
	move.w	#5,firetype
	bsr	spawn_fire
	movem.l	(sp)+,d0-d4
.x:	rts
.oy:	dc.b	-10,40,10,60,0,30,70,20
	even

; 0.127 (soleil0815, Ore Belt: "Warnlicht oder herabrieselnde Brocken"): vor einer Engstelle rieseln Brocken aus
; der oberen Felskante und springen von der unteren - knapp 2 Sekunden lang
rub_tick:
	tst.w	trkt
	beq.s	.x
	subq.w	#1,trkt
	move.w	trkt,d0
	and.w	#1,d0
	bne.s	.x
	movem.l	d0-d3/a0,-(sp)
	move.w	trkt,d0			; dazwischen Staubfunken an der Kante (gut sichtbar vor dem Sternenhimmel)
	and.w	#6,d0
	bne.s	.ns
	move.w	rnd,d0
	lsr.w	#3,d0
	and.w	#63,d0
	add.w	trkx,d0
	move.w	trky0,d1
	btst	#3,trkt+1
	beq.s	.sp0
	move.w	trky1,d1
	subq.w	#8,d1
.sp0:	bsr	spawn_spark
.ns:
	move.w	rnd,d0
	and.w	#63,d0
	add.w	trkx,d0
	btst	#2,trkt+1
	beq.s	.up
	move.w	trky0,d1		; oben: faellt herab
	move.b	#1,debdn
	bra.s	.sp
.up:	move.w	trky1,d1		; unten: springt auf
	subq.w	#4,d1
	clr.b	debdn
.sp:	clr.b	debkind
	bsr	spawn_debris
	clr.b	debdn
	movem.l	(sp)+,d0-d3/a0
.x:	rts

; 0.141: Kapseltraeger im Flug (a2): mindestens 40 Pixel Luft ueber sich und 44 unter sich - sonst langsam weg von
; Decke/Boden, damit man seine Kapsel holen kann, ohne an die Wand zu stossen
fly_clear:
	movem.l	d0-d3,-(sp)
	move.w	E_X(a2),d0
	asr.w	#2,d0
	add.w	#16,d0
	move.w	E_BASEY(a2),d1
	sub.w	#40,d1
	movem.w	d0,-(sp)
	bsr	solid
	movem.w	(sp)+,d0
	beq.s	.lo
	addq.w	#1,E_BASEY(a2)
	bra.s	.x
.lo:	move.w	E_BASEY(a2),d1
	add.w	#24+44,d1
	bsr	solid
	beq.s	.x
	subq.w	#1,E_BASEY(a2)
.x:	movem.l	(sp)+,d0-d3
	rts

; 0.127: Kapseltraeger nach dem Neustart im Flug - kommt von rechts in freiem Luftraum (Drohne = Kapseltraeger)
carr_tick:
	tst.w	crtime
	beq.s	.x
	tst.w	gstate
	bne.s	.x
	subq.w	#1,crtime
	bne.s	.x
	movem.l	d0-d6/a0-a1,-(sp)
	bsr	ev_slot
	beq.s	.no
	move.w	camx,d0
	add.w	#300,d0
	lea	.ys(pc),a1
	moveq	#5,d5
.f:	move.w	camy,d1
	add.w	(a1)+,d1
	bsr	amb_free
	beq.s	.ok
	dbf	d5,.f
.no:	move.w	#12,crtime		; kein Platz: gleich noch einmal
	bra.s	.d
.ok:	move.w	#3,E_TYPE(a0)
	lsl.w	#2,d0
	move.w	d0,E_X(a0)
	move.w	d1,E_Y(a0)
	move.w	d1,E_BASEY(a0)
	move.w	#-3,E_VX(a0)
	moveq	#0,d1
	move.b	hptab+3,d1
	bsr	hpscale
	move.w	d1,E_HP(a0)
	move.w	#1,E_ALIVE(a0)
	clr.w	nearcnt
.d:	movem.l	(sp)+,d0-d6/a0-a1
.x:	rts
.ys:	dc.w	70,90,50,110,40,124	; 0.141: zuerst die Mitte - nie mehr dicht unter der Decke

update_events:				; seit 0.60 auch in Flugleveln (Hinterhalt, Alarm, Waechter)
	bsr	carr_tick
	bsr	rub_tick
	tst.w	gstate
	bne	.x0
	bsr	amb_tick
	bsr	ball_pal
	ifd	TESTWALL		; 0.100 Leistungsprobe: Feuerwand nach 10,4 s ueber den Helden hinweg
	addq.w	#1,twc
	cmp.w	#260,twc		; (Weltlogik laeuft mit 25 Hz) - 0.102: alle 10,4 s von vorn (Messfenster)
	bne.s	.ntw
	clr.w	twc
	move.l	hx,d0
	asr.l	#4,d0
	sub.w	#200,d0
	add.w	d0,d0
	move.w	d0,chasex
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#2000,d0
	move.w	d0,chaseend
	move.l	hy,d0
	asr.l	#4,d0
	add.w	#FEET+4,d0
	ifd	TWDY			; 0.112: Boden der Feuerwand tiefer als der Held (Held steht oben im Schacht)
	add.w	#TWDY,d0
	endif
	move.w	d0,chasey
.ntw:
	endif
	tst.w	pwroff			; 0.99: "POWER OFF!" (aus zone_vbl)
	beq.s	.npw
	clr.w	pwroff
	moveq	#68,d1
	bsr	flash_msg
	; 0.107: kein Warnton (soleil0815: "Tuedue")
	move.w	#6,shake
.npw:
	movem.l	d6-d7/a2-a3,-(sp)
	move.l	hx,d6
	asr.l	#4,d6
	add.w	#22,d6
	move.l	hy,d7
	asr.l	#4,d7
	clr.w	evalarm
	move.l	lv_event,d0
	beq	.chase
	move.l	d0,a3
	lea	evdone,a2
.l:	move.w	(a3),d0
	beq	.end
	cmp.w	#7,d0			; 0.101: Geheimraum oeffnet sich, sobald seine Wand faellt
	bne.s	.pos
	move.w	secbrk,d1
	beq.s	.pos
	subq.w	#1,d1
	move.w	10(a3),d2
	subq.w	#2,d2
	cmp.w	d2,d1
	blt.s	.pos
	move.w	12(a3),d2
	addq.w	#2,d2
	cmp.w	d2,d1
	ble	.once
.pos:
	ifd	DBGGRD			; Testfassung (0.139): Spalte des Zwischenbosses (999 = keiner, 998 = tot)
	move.w	#999,d1
	move.l	guardp,d2
	beq.s	.dg1
	move.l	d2,a0
	move.w	#998,d1
	tst.w	E_ALIVE(a0)
	beq.s	.dg1
	move.w	E_X(a0),d1
	lsr.w	#6,d1
.dg1:	move.w	d1,crystals
	move.w	#1,huddirty
	endif
	ifd	DBGEV			; Testfassung (0.139): Ereignis Nr. DBGEV - Art*100 + x passt*10 + y passt
	move.l	a3,d1
	sub.l	lv_event,d1
	divu.w	#EVSIZE,d1
	cmp.w	#DBGEV,d1
	bne.s	.dbe
	move.w	d0,d1
	mulu.w	#100,d1
	cmp.w	2(a3),d6
	blt.s	.dbe1
	cmp.w	6(a3),d6
	bgt.s	.dbe1
	add.w	#10,d1
.dbe1:	cmp.w	4(a3),d7
	blt.s	.dbe2
	cmp.w	8(a3),d7
	bgt.s	.dbe2
	addq.w	#1,d1
.dbe2:	move.w	d1,crystals
	move.w	#1,huddirty
.dbe:
	endif
	ifd	GRDTEST			; Test: Waechter sofort ausloesen (ersten Gegnerplatz dafuer frei machen)
	cmp.w	#6,d0
	bne.s	.gt0
	clr.w	enemies+E_ALIVE
	bra	.once
.gt0:
	endif
	cmp.w	2(a3),d6
	blt	.nx
	cmp.w	6(a3),d6
	bgt	.nx
	cmp.w	4(a3),d7
	blt	.nx
	cmp.w	8(a3),d7
	bgt	.nx
	cmp.w	#3,d0
	bne.s	.once
	tst.b	(a2)			; 0.65: Sirene dieser Alarmzone zerschossen -> Ruhe
	bne	.nx
	move.w	#1,evalarm
	bra	.nx
.once:	tst.b	(a2)
	bne	.nx
	st	(a2)
	cmp.w	#1,d0
	beq	.coll
	cmp.w	#2,d0
	beq	.amb
	cmp.w	#5,d0
	beq	.cha
	cmp.w	#7,d0
	beq	.sec
	cmp.w	#9,d0
	beq.s	.trk
	bra	.grd
.trk:	move.w	10(a3),trkx		; 0.127: Engstelle (Ore Belt) - Brocken rieseln aus der Kante
	move.w	12(a3),trky0
	move.w	14(a3),trky1
	move.w	#100,trkt
	move.w	#1,sndstone
.nx:	lea	EVSIZE(a3),a3
	addq.l	#1,a2
	bra	.l

.coll:	move.w	10(a3),d4		; 0.92: mit der Bruecke verschwinden auch ihre Zierkacheln darueber und darunter
.cl:	move.w	d4,d0			; (Felskanten, Tropfsteine) - sonst blieb ein eckiges Loch im Fels stehen
	move.w	14(a3),d1
	move.w	d4,-(sp)
	bsr	remove_tile
	move.w	(sp)+,d4
	moveq	#-1,d3			; Zeilen r-1, r+1, r+2: nur wenn dort nichts Festes ist
.cz:	move.w	14(a3),d1
	add.w	d3,d1
	movem.w	d3-d4,-(sp)
	move.w	d4,d0
	lsl.w	#4,d0
	addq.w	#8,d0
	move.w	d1,-(sp)
	lsl.w	#4,d1
	addq.w	#8,d1
	bsr	solid
	move.w	(sp)+,d1
	bne.s	.cz1
	move.w	d4,d0
	bsr	remove_tile
.cz1:	movem.w	(sp)+,d3-d4
	addq.w	#1,d3
	beq.s	.cz2			; Zeile r selbst ist schon weg
	cmp.w	#2,d3
	ble.s	.cz
	bra.s	.cz3
.cz2:	addq.w	#1,d3
	bra.s	.cz
.cz3:	move.w	d4,d0			; Staub und Funken je Spalte
	lsl.w	#4,d0
	move.w	14(a3),d1
	lsl.w	#4,d1
	movem.l	d4/a2-a3,-(sp)
	bsr	spawn_sexpl
	movem.l	(sp)+,d4/a2-a3
	addq.w	#1,d4
	cmp.w	12(a3),d4
	ble	.cl
	move.w	10(a3),d0
	add.w	12(a3),d0
	lsl.w	#3,d0
	move.w	14(a3),d1
	lsl.w	#4,d1
	bsr	spawn_expl
	move.w	#16,shake
	moveq	#37,d1
	bsr	flash_msg
	bra	.nx

.sec:	move.w	14(a3),d5		; 0.86: geheimer Raum gefunden - Scheinfels weg, Schatz erscheint
	move.w	d5,d4
	lsr.w	#8,d4			; d4 = erste Zeile, d5 = letzte Zeile
	and.w	#$3f,d4			; 0.140: Bits 14/15 = Form der Kammer
	and.w	#$ff,d5
.sr:	move.w	10(a3),d3
.sc:	movem.w	d3-d5,-(sp)
	tst.w	14(a3)			; 0.140: gewoelbte Kammer - oberste Reihe nur die Mitte, darunter die hintere Ecke
	bpl.s	.sk0			; (Fels, keine Kiste) auslassen
	move.w	14(a3),d0
	lsr.w	#8,d0
	and.w	#$3f,d0
	cmp.w	d0,d4
	bne.s	.sk1
	cmp.w	10(a3),d3		; Gewoelbe: Randspalten bleiben Fels
	beq.s	.skp
	cmp.w	12(a3),d3
	beq.s	.skp
	bra.s	.sk0
.sk1:	addq.w	#1,d0
	cmp.w	d0,d4
	bne.s	.sk0
	move.w	12(a3),d0		; hintere Ecke: rechts (Bit 14 = links)
	btst	#6,14(a3)
	beq.s	.sk2
	move.w	10(a3),d0
.sk2:	cmp.w	d0,d3
	beq.s	.skp
.sk0:	move.w	d3,d0
	move.w	d4,d1
	bsr	remove_tile
.skp:	movem.w	(sp)+,d3-d5
	addq.w	#1,d3
	cmp.w	12(a3),d3
	ble.s	.sc
	addq.w	#1,d4
	cmp.w	d5,d4
	ble.s	.sr
	move.w	10(a3),d0		; auf dem Boden des Raums: Extraleben, Schild, Bombe (oder Herz)
	addq.w	#1,d0
	move.w	d5,d1
	moveq	#3,d2			; 0.125 (soleil0815: "Geheimnisse muessen sich lohnen"): jeder Geheimraum gibt ein
	bsr	spawn_pick
	cmp.w	#MAXEN2,maxen
	bge.s	.su
	addq.w	#2,maxen
.su:	move.w	maxen,energy
	move.w	#1,huddirty
	addq.w	#1,d0
	moveq	#9,d2
	bsr	spawn_pick
	addq.w	#1,d0
	moveq	#11,d2
	cmp.w	#MAXBOMB,bombs		; 0.89: Bombe, solange noch Platz ist (0.89b: hoechstens 9) - sonst ein Herz
	bge.s	.sb0
	move.w	d0,-(sp)		; 0.149: im Tal ohne Waffe keine Bombe - ein Herz
	bsr	tal_noweap
	movem.w	(sp)+,d0
	beq.s	.sb
.sb0:	moveq	#2,d2
.sb:	bsr	spawn_pick
	moveq	#74,d1			; 0.125: "ENERGY UP!" (vorher "SECRET!")
	bsr	flash_msg
	move.w	#1,sndsecret
	move.w	#6,flashcnt
	move.l	#5000,d0
	bsr	add_score
	bra	.nx

.amb:	move.w	10(a3),ambn		; 0.98b (soleil0815: "ruckelt, wenn der Hinterhalt kommt"): nicht alle Drohnen und
	clr.w	ambi			; Explosionen in einem Bild - eine alle 6 Bilder (amb_tick)
	move.w	d6,ambhx
	; 0.112 (soleil0815: "die Scannerdrohnen kommen aus dem Nichts"): der Hinterhalt kuendigt sich an - 1,5 s lang
	; blinken die roten Alarmlichter und die Warnleuchte am Ort dreht sich, der Alarm heult (leise), dann brechen
	; die Drohnen nacheinander aus der Decke (Truemmer) - ohne Decke im Bild wie bisher oben im Bild
	move.w	#AMBWT,ambt
	move.w	#AMBWT,ambwarn
	tst.w	evalon
	bne.s	.ad
	move.l	#alarmcyc,lv_cyc
.ad:	move.w	#2,sndalarm		; soleil0815s Alarm, leiser als vor dem Boss
	moveq	#33,d1
	bsr	flash_msg
	bra	.nx

.grd:	bsr	ev_slot
	bne.s	.grs
	sf	(a2)			; 0.122: alle Gegnerplaetze belegt - Waechter im naechsten Bild noch einmal versuchen
	bra	.nx			; (vorher fiel er dann ganz aus)
.grs:
	move.w	12(a3),E_TYPE(a0)
	move.w	10(a3),d0
	lsl.w	#2,d0
	move.w	d0,E_X(a0)
	move.w	14(a3),E_Y(a0)
	move.w	14(a3),E_BASEY(a0)
	move.w	#-3,E_VX(a0)
	moveq	#30,d1
	cmp.w	#5,E_TYPE(a0)		; 0.69: Kampflaeufer steht 48 hoch, Lage = linke obere Ecke
	bne.s	.grn
	sub.w	#24,E_Y(a0)
	sub.w	#24,E_BASEY(a0)
	sub.w	#16*4,E_X(a0)
	moveq	#45,d1			; groesser, mehr aushalten
	ifd	GRDTEST			; Test: Kampflaeufer direkt vor den Helden setzen (sonst hinter der Membran)
	move.l	hx,d0
	asr.l	#2,d0
	add.w	#100*4,d0
	move.w	d0,E_X(a0)
	move.l	hy,d0
	asr.l	#4,d0
	move.w	d0,E_Y(a0)
	move.w	d0,E_BASEY(a0)
	moveq	#45,d1			; 0.130: Test mit echter Staerke
	endif
.grn:	addq.w	#1,gnum			; 0.115: Sky Raid - erster Waechter Bio-Kreuzer, zweiter Kanonenboot
	cmp.w	#1,gnum
	bne.s	.grn2
	tst.w	skyfly
	beq.s	.grn2
	moveq	#18,d1			; 0.164: 18 statt 14 (weniger Begleiter, dafuer kraeftiger) - der Kreuzer haelt mehr aus (0.140: ein Drittel - "zu lang", Ziel 20-30 s auf Normal)
	bra.s	.grn5
.grn2:	tst.w	skyfly
	beq.s	.grn4
	moveq	#13,d1			; 0.164: 13 statt 10 (soleil0815: "weniger Zusatzgegner, der Boss kraeftiger"); 0.140: ein Drittel
	bra.s	.grn5
.grn4:	cmp.w	#10,level		; 0.139: Zwischenbosse 7-1/7-2 halten mehr aus (Kuehlwaechter, Kernwaechter)
	blt.s	.grn5
	moveq	#60,d1
.grn5:	move.w	diff,d0			; 0.130 (soleil0815: "Extra-Bosse mit drei Schuessen weg - die muessen knackig sein"):
	add.w	d0,d0			; Zwischenbosse halten auf Normal 3-mal, auf Schwer 5-mal so viel aus
	mulu.w	.gmul-2(pc,d0.w),d1
	move.w	d1,E_HP(a0)
	move.w	d1,ghpmax		; 0.140: Lebensbalken der Flug-Waechter
	move.w	#1,huddirty
	bra.s	.grn3
.gmul:	dc.w	3,5
.grn3:	move.l	a0,guardp
	bsr	mbfx_set		; 0.140: eigene Geschosse des Zwischenbosses
	move.w	#1,E_ALIVE(a0)
	clr.w	nearcnt			; 0.98: Nah-Liste neu bauen
	move.w	#1,sndroar
	move.w	#10,shake
	moveq	#36,d1
	bsr	flash_msg
	bra	.nx

.cha:
	ifd	TNOCH
	bra	.nx
	endif
	move.w	10(a3),d0
	add.w	d0,d0
	move.w	d0,chasex
	move.l	a2,chaseev		; 0.109: Merker des Ereignisses (nach dem Tod wieder scharf)
	move.w	12(a3),chaseend
	move.w	14(a3),chasey
	move.w	#1,sndroar
	move.w	#12,shake
	moveq	#35,d1
	bsr	flash_msg
	bra	.nx

.end:	clr.w	secbrk
	tst.w	evalarm
	beq.s	.noal
	tst.w	evalon
	bne.s	.alon
	move.w	#1,evalon		; 0.104 (soleil0815): kein Alarmhorn mehr bei vielen Gegnern
	move.l	#alarmcyc,lv_cyc
	moveq	#34,d1
	bsr	flash_msg
.alon:	move.w	frame,d0		; 0.65: solange der Alarm laeuft, ruecken laufend Drohnen an (abwechselnd rechts/links)
	and.w	#127,d0
	cmp.w	#40,d0
	bne	.chase
	bsr	ev_slot
	beq	.chase
	move.w	#3,E_TYPE(a0)
	move.w	camx,d0
	add.w	#324,d0
	move.w	#-3,E_VX(a0)
	btst	#7,frame+1
	beq.s	.alx
	sub.w	#360,d0
	move.w	#3,E_VX(a0)
.alx:	lsl.w	#2,d0
	move.w	d0,E_X(a0)
	move.w	camy,d1
	add.w	#24,d1
	move.w	frame,d0
	and.w	#$300,d0
	lsr.w	#4,d0
	add.w	d0,d1
	move.w	d1,E_Y(a0)
	move.w	d1,E_BASEY(a0)
	clr.w	E_ANIM(a0)
	clr.w	E_GROUP(a0)
	move.w	#2,E_HP(a0)
	move.w	#1,E_ALIVE(a0)
	clr.w	nearcnt			; 0.98: Nah-Liste neu bauen
	bra.s	.chase
.noal:	tst.w	evalon
	beq.s	.chase
	clr.w	evalon
	move.l	lv_cyc0,lv_cyc

.chase:
	tst.w	chaseend
	beq	.x
	addq.w	#3,chasex
	move.w	chasex,d5
	lsr.w	#1,d5
	cmp.w	chaseend,d5
	bge.s	.cend
	cmp.w	chaseend,d6		; 0.151 (soleil0815: "zweimal darf die Feuerwand nicht kommen"): ist der Held schon
	blt.s	.cgo			; hinter ihrem Ende (entkommen), erlischt sie sofort - wer danach zurueckgeht
.cend:	clr.w	chaseend		; (Schalter, Tuer), laeuft ihr nicht mehr entgegen
	move.w	d5,d0
	move.w	chasey,d1
	sub.w	#40,d1
	bsr	spawn_expl
	bra	.x
.cgo:	; 0.113 (soleil0815: "die soll schon wieder gerade sein"): wieder eine senkrechte Flammensaeule - aber der Schaden
	; passt jetzt genau zu den sichtbaren Flammen: 4 Flammen hoch (WALLHT), nur die Saeule selbst brennt (keine
	; unsichtbare Flaeche dahinter). Wer am Haken haengt oder oben im Schacht steht, laesst sie unter sich durch.
	move.w	d5,d0
	sub.w	d6,d0			; d0 = Front - Heldenmitte
	cmp.w	#-20,d0
	blt.s	.cdr			; vor der Saeule
	cmp.w	#WALLTR,d0
	bgt.s	.cdr			; Saeule schon vorbei
	move.w	d7,d0
	add.w	#46,d0			; Fuesse
	sub.w	chasey,d0
	cmp.w	#-WALLHT,d0
	blt.s	.cdr			; hoeher als die Flammen (Haken, Schacht)
	cmp.w	#40,d0
	bgt.s	.cdr			; weit darunter (anderer Gang)
	move.w	d5,-(sp)
	moveq	#DMG_WALL,d0		; die Saeule ist toedlich - wer nicht rennt oder hochkommt, verliert ein Leben
	bsr	hurt
	move.w	(sp)+,d5
.cdr:	moveq	#3,d4			; Saeule aus 4 Flammen (0.100: Zacken durch Versatz)
.cf:	move.w	d5,d0
	sub.w	#14,d0
	btst	#0,d4
	beq.s	.c1
	addq.w	#5,d0
.c1:	move.w	d4,d1
	mulu.w	#22,d1
	neg.w	d1
	add.w	chasey,d1
	sub.w	#24,d1
	move.w	frame,d2
	lsr.w	#2,d2
	add.w	d4,d2
	and.w	#3,d2
	lea	wallftab,a0
	move.l	4(a0,d2.w*8),a1
	move.l	(a0,d2.w*8),a0
	moveq	#WALLF_WW,d2
	moveq	#WALLF_H,d3
	movem.w	d4-d5,-(sp)
	bsr	bob_add
	movem.w	(sp)+,d4-d5
	dbf	d4,.cf
.x:	movem.l	(sp)+,d6-d7/a2-a3
.x0:	rts

; 0.115 Sky Raid: Gleiter zerplatzt in soleil0815s Explosion (4 Bilder), Drehgeschuetz oben auf dem Leviathan
; (zielt schraeg nach oben, wenn der Gleiter hoeher fliegt; Muendungsfeuer beim Schuss)
sky_extra:
	tst.w	skyfly
	beq	.x
	cmp.w	#4,gstate
	bne.s	.ng
	move.w	gtimer,d0
	cmp.w	#40,d0
	bge.s	.ng
	divu.w	#10,d0
	lea	gboomgfx,a0
	move.l	4(a0,d0.w*8),a1
	move.l	(a0,d0.w*8),a0
	move.w	deathx,d0
	subq.w	#2,d0
	move.w	deathy,d1
	addq.w	#6,d1
	moveq	#4,d2
	moveq	#32,d3
	bsr	bob_add
.ng:	cmp.w	#1,bstate		; 0.122 (soleil0815: "das Geschuetz oben drauf sieht aufgesetzt aus"): kein eigenes
	bne.s	.x			; Drehgeschuetz mehr - der Leviathan schiesst aus der Luke im Rumpf, nur das
	tst.w	turfire			; Muendungsfeuer blitzt dort auf
	beq.s	.x
	subq.w	#1,turfire
	moveq	#0,d0
	btst	#1,turfire+1
	beq.s	.t1
	moveq	#1,d0
.t1:	lea	skigfx,a0
	move.l	4(a0,d0.w*8),a1
	move.l	(a0,d0.w*8),a0
	move.w	bx,d0
	add.w	#BOSS2_GUN_TOP_X-8,d0
	move.w	by,d1
	add.w	#BOSS2_GUN_TOP_Y-6,d1
	moveq	#2,d2
	moveq	#12,d3
	bsr	bob_add
.x:	rts
skigfx:		dc.l	bossbuf+SKI0,bossbuf+SKI0M,bossbuf+SKI1,bossbuf+SKI1M
gboomgfx:	dc.l	bossbuf+SKB0,bossbuf+SKB0M,bossbuf+SKB1,bossbuf+SKB1M,bossbuf+SKB2,bossbuf+SKB2M,bossbuf+SKB3,bossbuf+SKB3M
ringgfx:	dc.l	bossbuf+SKR0,bossbuf+SKR0M,bossbuf+SKR1,bossbuf+SKR1M,bossbuf+SKR2,bossbuf+SKR2M

; 0.140 (soleil0815: "jeder Boss eigene Waffen statt gleicher Kugeln"): Schussarten A/B des Bosses (bfxtab aus gen.py)
; zeichnen mit seinen Geschossen aus dem Levelpuffer. Zwischenbosse: Schussart in Slot 1 (mbfx_set).
bfx_set:
	movem.l	d0-d2/a0-a1,-(sp)
	move.w	lv_boss,d0
	mulu.w	#68,d0
	lea	bfxtab,a0
	add.w	d0,a0
	move.w	(a0)+,d1		; Art A
	move.w	(a0)+,d2		; Art B
	lea	ovrbuf0,a1
	subq.w	#1,d1
	move.w	d1,ovrt0
	bsr.s	.cp
	lea	ovrbuf1,a1
	subq.w	#1,d2
	move.w	d2,ovrt1
	bsr.s	.cp
	movem.l	(sp)+,d0-d2/a0-a1
	rts
.cp:	moveq	#7,d0
.c:	move.l	(a0)+,d1
	add.l	#bossbuf,d1
	move.l	d1,(a1)+
	dbf	d0,.c
	rts
; Zwischenboss a0: Kuehlwaechter (7-1) Kuehlmittel, Kernwaechter (7-2) Laserbolzen, Kampflaeufer Raketen
mbfx_set:
	movem.l	d0-d1/a0-a2,-(sp)
	lea	mbfx_spray(pc),a1
	moveq	#0,d1			; Schussart 1
	cmp.w	#10,level
	beq.s	.go
	lea	mbfx_laser(pc),a1
	moveq	#5,d1			; Schussart 6
	cmp.w	#11,level
	beq.s	.go
	cmp.w	#5,E_TYPE(a0)		; Kampflaeufer (Lauflevel)
	bne.s	.x
	tst.w	lmode
	bne.s	.x
	lea	mbfx_rocket(pc),a1
	moveq	#0,d1
.go:	move.w	d1,ovrt1
	lea	ovrbuf1,a2
	moveq	#7,d0
.c:	move.l	(a1)+,(a2)+
	dbf	d0,.c
.x:	movem.l	(sp)+,d0-d1/a0-a2
	rts
mbfx_spray:	dc.l	bobgfx+MBSPR_0_D,bobgfx+MBSPR_0_M,bobgfx+MBSPR_0_D,bobgfx+MBSPR_0_M
	dc.l	bobgfx+MBSPR_1_D,bobgfx+MBSPR_1_M,bobgfx+MBSPR_1_D,bobgfx+MBSPR_1_M
mbfx_laser:	dc.l	bobgfx+MBLASR_0_D,bobgfx+MBLASR_0_M,bobgfx+MBLASL_0_D,bobgfx+MBLASL_0_M
	dc.l	bobgfx+MBLASR_0_D,bobgfx+MBLASR_0_M,bobgfx+MBLASL_0_D,bobgfx+MBLASL_0_M
mbfx_rocket:	dc.l	bobgfx+MBROCR_0_D,bobgfx+MBROCR_0_M,bobgfx+MBROCL_0_D,bobgfx+MBROCL_0_M
	dc.l	bobgfx+MBROCR_0_D,bobgfx+MBROCR_0_M,bobgfx+MBROCL_0_D,bobgfx+MBROCL_0_M

; 0.140 (soleil0815: "der Schild bekommt in jedem Bosskampf einen Sinn"): zu Fuss holt der Boss alle 14 s zu einem
; grossen Angriff aus: Ansage, Warnton, 1,5 s spaeter rollt eine Feuerwalze auf den Helden zu. Mit dem Schild
; nimmt man keinen Schaden; ohne springt bzw. rollt man durch. Nicht im Tal (kein Boss), nicht im Flug.
SSTK_W	equ	38			; Warnzeit 1,5 s (25 Bilder je Sekunde; bis 0.158 standen hier 75 = 3 s)
; 0.140 (soleil0815: "Angriffe, unter denen man durchrollen muss"): abwechselnd zwei Walzen - (A) am Boden und hoch
; oben (springen, nicht doppelt) und (B) in Brusthoehe (als Kugel darunter durchrollen oder hoch springen). Die
; Rollwalze kommt erst, wenn der Held die Kugel hat; die Ansage ist SHIELD! mit Schild, sonst JUMP! bzw. ROLL BALL!
shield_strike:
	tst.w	lmode
	bne	.x
	cmp.w	#1,bstate
	bne	.x
	btst	#2,abil+1		; ohne Kugel (vor 1-2) kein grosser Angriff
	beq	.x
	tst.w	sstkt			; 0.159: kein eigener Takt mehr (alle 14 s, quer zum Drehbuch - die Walze kam mitten
	beq	.x			; in andere Angriffe und ueberschrieb deren Ansage): das Drehbuch loest aus (B_STRIKE)
	movem.l	d0-d7/a0-a2,-(sp)
	addq.w	#1,sstkt
	move.w	sstkt,d0
	cmp.w	#SSTK_W+1,d0
	bne	.xx
	clr.w	sstkt
	move.w	#10,shake
	move.w	#2,boomstate
	move.w	bx,d0			; Walze startet am Boss und rollt zum Helden
	add.w	#40,d0
	moveq	#-16,d2
	move.l	hx,d1
	asr.l	#4,d1
	add.w	#22,d1
	cmp.w	d0,d1
	blt.s	.l
	moveq	#16,d2
.l:	moveq	#2,d5			; drei Flammen dicht hintereinander je Hoehe
.f:	tst.w	sstkk
	bne.s	.fb
	move.w	#24*16-14,d1		; A: am Boden (Arenaboden Zeile 24) ...
	bsr.s	.one
	move.w	#24*16-110,d1		; ... und oben: ein normaler Sprung passt darunter durch, ein Doppelsprung nicht
	bsr.s	.one
	bra.s	.fc
.fb:	move.w	#24*16-40,d1		; B: Brusthoehe - die Kugel (16 Pixel) rollt darunter durch
	bsr.s	.one
.fc:	tst.w	d2
	bmi.s	.fl
	add.w	#12,d0
	bra.s	.fn
.fl:	sub.w	#12,d0
.fn:	dbf	d5,.f
	move.w	#1,sndflame
	eor.w	#1,sstkk		; naechstes Mal die andere Walze
.xx:	movem.l	(sp)+,d0-d7/a0-a2
.x:	rts
.one:	moveq	#0,d3
	move.w	#5,firetype
	movem.l	d0/d2/d5,-(sp)
	bsr	spawn_fire
	movem.l	(sp)+,d0/d2/d5
	rts

; 0.140 Sky-Raid-Waechter (a2): wechselt alle gut 2 s die Hoehe (oben, unten, Mitte, ...), feuert gezielt wie
; bisher und zusaetzlich in jeder zweiten Phase einen Faecher aus drei Schuessen. Erhaelt d7/a2.
sky_guard:
	movem.l	d0-d4/a0,-(sp)
	move.w	E_ANIM(a2),d2		; Phase (je 64 Schritte)
	lsr.w	#6,d2
	and.w	#3,d2
	move.b	.hy(pc,d2.w),d3
	ext.w	d3
	add.w	camy,d3			; Zielhoehe im Bild
	bsr	sky_gfree		; 0.144 (soleil0815: "der laengliche Zwischenboss fliegt durch die Wand"): naechste
	moveq	#1,d4			; freie Hoehe zum Ziel - der Rumpf darf nie in Fels/Metall stecken
	moveq	#2,d4			; Normal und Schwer: schneller (0.149: Leicht raus)
	move.w	E_BASEY(a2),d1
	move.w	d1,d0			; steckt er gerade drin (Wand kommt von rechts)? dann schnell heraus
	bsr	sky_ghit
	beq.s	.v2
	moveq	#4,d4
.v2:	move.w	E_BASEY(a2),d1
	sub.w	d3,d1
	beq.s	.at
	bmi.s	.dn
	sub.w	d4,E_BASEY(a2)
	bra.s	.at
.dn:	add.w	d4,E_BASEY(a2)
.at:	btst	#0,d2			; zweiter Angriff in den Phasen 1 und 3 (unten/oben angekommen)
	beq.s	.x
	move.w	E_ANIM(a2),d0
	and.w	#63,d0
	cmp.w	#40,d0			; einmal je Phase, wenn er steht
	bne.s	.x
	move.w	E_X(a2),d0
	asr.w	#2,d0
	sub.w	#8,d0
	move.w	E_Y(a2),d1
	addq.w	#8,d1
	moveq	#-12,d2
	moveq	#-5,d3
	move.w	#2,firetype
	bsr	spawn_fire
	moveq	#-12,d2
	moveq	#0,d3
	move.w	#2,firetype
	bsr	spawn_fire
	moveq	#-12,d2
	moveq	#5,d3
	move.w	#2,firetype
	bsr	spawn_fire
.x:	movem.l	(sp)+,d0-d4/a0
	rts
.hy:	dc.b	36,124,70,20		; Bildhoehen der Phasen (Mitte, unten, Mitte, oben)
	even

; 0.144: Rumpf des Sky-Raid-Waechters (a2) mit Oberkante d0 in fester Kachel? Z = frei, sonst Z = 0.
; Rumpf wie seine Trefferbox: Bio-Kreuzer 90 x 24 (16 Pixel links der Lage), Kanonenboot 60 x 32; 4 Pixel Luft.
sky_ghit:
	movem.l	d0-d7/a0,-(sp)
	move.w	E_X(a2),d6
	asr.w	#2,d6
	moveq	#60,d4
	moveq	#32,d5
	cmp.w	#1,gnum
	bne.s	.k
	sub.w	#16,d6
	moveq	#90,d4
	moveq	#24,d5
.k:	move.w	d0,d7
	subq.w	#4,d7			; oben mit 4 Pixel Luft
	add.w	#8,d5			; Hoehe + 2 x 4 Luft
	moveq	#0,d2			; Treffer?
	moveq	#2,d3			; 3 Zeilen: oben, Mitte, unten
.r:	move.w	d6,d0
	moveq	#4,d1			; 5 Spalten ueber die Breite
.c:	movem.w	d0-d3,-(sp)
	move.w	d7,d1
	bsr	solid
	movem.w	(sp)+,d0-d3
	beq.s	.n
	moveq	#1,d2
	bra.s	.x
.n:	move.w	d4,-(sp)
	lsr.w	#2,d4
	add.w	d4,d0
	move.w	(sp)+,d4
	dbf	d1,.c
	move.w	d5,d0
	lsr.w	#1,d0
	add.w	d0,d7
	dbf	d3,.r
.x:	tst.w	d2
	movem.l	(sp)+,d0-d7/a0
	rts
; 0.144: d3 = Zielhoehe -> naechste freie Hoehe (in 8er-Schritten bis 96 Pixel nach oben/unten); nichts frei: d3 bleibt
sky_gfree:
	movem.l	d0-d2,-(sp)
	move.w	d3,d0
	bsr.s	sky_ghit
	beq.s	.x
	moveq	#8,d2
.l:	move.w	d3,d0
	sub.w	d2,d0
	bsr.s	sky_ghit
	beq.s	.f
	move.w	d3,d0
	add.w	d2,d0
	bsr.s	sky_ghit
	beq.s	.f
	addq.w	#8,d2
	cmp.w	#96,d2
	ble.s	.l
	bra.s	.x
.f:	move.w	d0,d3
.x:	movem.l	(sp)+,d0-d2
	rts

; Waechter (0.57): der Zwischenboss traegt bewegliche Teile - das Geschuetz einen peitschenden
; Greifarm, alle anderen einen kreisenden Panzerring. Verschwindet mit dem Waechter.
guard_draw:
	move.l	guardp,d0
	beq	.x
	move.l	d0,a0
	tst.w	E_ALIVE(a0)
	bne.s	.go
	clr.l	guardp
	tst.w	bstate			; 0.140: Zwischenboss weg - seine Geschossgrafik auch (der Boss hat Slot 1 selbst)
	bne.s	.gx
	move.w	#-1,ovrt1
.gx:	rts
.go:	cmp.w	#5,E_TYPE(a0)		; 0.69: Kampflaeufer braucht keinen Schweif
	beq	.x
	tst.w	skyfly			; 0.114: Kanonenboot ist selbst gepanzert - kein Ring
	bne	.x
	cmp.w	#6,E_TYPE(a0)		; 0.129: der Springer traegt seinen Chromring ueberall (soleil0815: "der ist geil")
	beq.s	.rg
	tst.w	ethm			; 0.121 (soleil0815: "Grafikfehler beim Zwischenboss"): Giesserei/Labor ohne Chromring -
	bne	.x			; der Waechter traegt seine Panzerung selbst
.rg:
	movem.l	d6-d7/a3,-(sp)
	move.l	a0,a3
	addq.w	#4,tailt
	moveq	#5,d7
.l:	move.w	E_X(a3),d0
	asr.w	#2,d0
	addq.w	#8,d0
	move.w	E_Y(a3),d1
	lea	sin256,a0
	cmp.w	#5,E_TYPE(a3)
	bne.s	.ring
	move.w	d7,d2
	mulu.w	#22,d2
	add.w	tailt,d2
	and.w	#255,d2
	move.b	(a0,d2.w),d2
	ext.w	d2
	move.w	d7,d3
	addq.w	#1,d3
	muls.w	d3,d2
	asr.w	#4,d2
	add.w	d2,d0
	move.w	d7,d2
	mulu.w	#12,d2
	sub.w	d2,d1
	sub.w	#14,d1
	bra.s	.dr
.ring:	move.w	d7,d2
	mulu.w	#43,d2
	add.w	tailt,d2
	and.w	#255,d2
	move.b	(a0,d2.w),d3
	ext.w	d3
	asr.w	#2,d3
	add.w	d3,d0
	add.w	#64,d2
	and.w	#255,d2
	move.b	(a0,d2.w),d3
	ext.w	d3
	asr.w	#2,d3
	add.w	d3,d1
	addq.w	#4,d1
.dr:	lea	bobgfx+BSEG_0_D,a0
	lea	bobgfx+BSEG_0_M,a1
	btst	#0,d7
	beq.s	.s0
	lea	bobgfx+BSEG_1_D,a0
	lea	bobgfx+BSEG_1_M,a1
.s0:	moveq	#BSEG_WW,d2
	moveq	#BSEG_H,d3
	bsr	bob_add
	dbf	d7,.l
	movem.l	(sp)+,d6-d7/a3
.x:	rts

ev_slot:	lea	enemies,a0
	move.w	#NENEMY-1,d0
.f:	tst.w	E_ALIVE(a0)
	beq.s	.ok
	lea	ESIZE(a0),a0
	dbf	d0,.f
	moveq	#0,d0
	rts
.ok:	clr.w	E_FLASH(a0)
	clr.w	E_TIMER(a0)
	clr.w	E_GROUP(a0)
	clr.w	E_ANIM(a0)
	clr.w	E_VY(a0)
	clr.w	E_ARMOR(a0)		; 0.106
	moveq	#1,d0
	rts

; Flammen (0.55): feste Orte je Level (nach x sortiert), 4 Bilder, jede Flamme versetzt.
update_torches:
	movem.l	d6-d7/a2-a3,-(sp)
	tst.w	levtick			; 0.109: Rauch nach dem Hebel laeuft ab
	beq.s	.nlt
	subq.w	#1,levtick
.nlt:
	; 0.89b (soleil0815: "klingt doof, brauchen wir nicht"): kein Warnton mehr bei wenig Energie
	move.l	lv_fire,d0
	beq	.x
	move.l	d0,a3
	moveq	#0,d7
.l:	move.w	(a3)+,d0
	bmi	.x
	clr.w	jetlev			; 0.100: Bit 13 = Brenner gehoert zu einem Hebel
	bclr	#13,d0
	beq.s	.l0
	move.w	#1,jetlev
.l0:	move.w	(a3)+,d1
	addq.w	#1,d7
	move.w	d0,d2
	sub.w	camx,d2
	cmp.w	#-16,d2
	blt.s	.l
	cmp.w	#320,d2
	bge	.x
	move.w	d1,d2			; 0.86: auch senkrecht nur, was im Bild ist (kein Fauchen von oben/unten)
	and.w	#$03ff,d2
	sub.w	camy,d2
	cmp.w	#-64,d2
	blt.s	.l
	cmp.w	#GH,d2
	bge.s	.l
	tst.w	d1			; 0.68: Bit 15 = Feuerduese im Boden
	bmi.s	.jet
	move.w	frame,d2
	lsr.w	#2,d2
	add.w	d7,d2
	and.w	#3,d2
	lea	torchtab,a0
	move.l	4(a0,d2.w*8),a1
	move.l	(a0,d2.w*8),a0
	moveq	#TORCH_WW,d2
	moveq	#TORCH_H,d3
	bsr	bob_add
	bra	.l
.jet:	move.w	d1,d5			; 0.86: Bit 14 = haengender Brenner (Flamme nach unten, Giesserei),
	and.w	#$03ff,d1		; Bit 10-13 = Laenge des Rohrs darueber in Kacheln
	move.w	frame,d2		; Takt 160 Bilder, je Duese versetzt
	move.w	d0,d3
	lsr.w	#3,d3
	add.w	d3,d2
	and.l	#$ffff,d2
	divu.w	#160,d2
	swap	d2			; d2 = Phase 0..159
	tst.w	jetlev			; 0.100 (soleil0815: "das Feuer geht doch sowieso an und aus"): Brenner mit Hebel
	beq.s	.jnl			; brennen dauerhaft - nur der Hebel schaltet sie fuer ein paar Sekunden ab
	move.w	#120,d2
	lea	levoff,a0		; 0.101: Hebel umgelegt -> aus, fuer immer
	moveq	#NLEVOFF-1,d3
.jlo:	tst.w	(a0)
	beq.s	.jnl
	cmp.w	(a0),d0
	blt.s	.jln
	cmp.w	2(a0),d0
	bgt.s	.jln
	moveq	#5,d3			; 0.109 (soleil0815: "Flamme flackert nach dem Hebel weiter"): erst Rauch (Ausklingen),
	tst.w	levtick			; dann nur noch die kalte Duese - keine Zuendflamme mehr
	bne	.jd
	moveq	#-1,d3
	bra	.jd
.jln:	addq.l	#4,a0
	dbf	d3,.jlo
.jnl:
	moveq	#0,d3			; Bild 0: Zuendflamme
	cmp.w	#96,d2			; 0.92: Saeule steht laenger (1 s), Pause 2 s - im Takt durchlaufen
	blt.s	.jd
	moveq	#1,d3			; aufsteigend
	cmp.w	#104,d2
	blt.s	.jd
	moveq	#4,d3			; 0.82: sinkend
	cmp.w	#152,d2
	blt.s	.jfull
	cmp.w	#156,d2
	blt.s	.jd
	moveq	#5,d3			; 0.82: Ausklingen mit Rauch
	bra.s	.jd
.jfull:	move.w	frame,d3		; volle Saeule, flackert
	lsr.w	#2,d3
	and.w	#1,d3
	addq.w	#2,d3
	cmp.w	#104,d2			; Fauchen beim Ausbruch (0.81: eigener Feuerklang)
	bne.s	.jd
	move.w	#1,sndflame
.jd:	lea	jettab,a0
	btst	#14,d5
	beq.s	.jup
	movem.w	d0-d1/d3/d5,-(sp)	; Rohr von der Decke bis zum Brenner
	lsr.w	#8,d5
	lsr.w	#2,d5
	and.w	#15,d5
	add.w	#16,d1			; ein Rohrstueck mehr: der Brenner sitzt 12 Pixel tiefer (Flamme bis zum Boden)
	moveq	#1,d5			; 0.98b: das Rohr darueber ist jetzt feste Wand aus Kacheln (soleil0815: nicht drueber
	bra.s	.pe			; hinweg springen) - nur das unterste Stueck ueber der Duese ist noch ein Bob
.pl:	sub.w	#16,d1
	movem.w	d0-d1/d5,-(sp)
	lea	bobgfx+PIPEV_0_D,a0
	lea	bobgfx+PIPEV_0_M,a1
	moveq	#PIPEV_WW,d2
	moveq	#PIPEV_H,d3
	bsr	bob_add
	movem.w	(sp)+,d0-d1/d5
.pe:	dbf	d5,.pl
	movem.w	(sp)+,d0-d1/d3/d5
	add.w	#12,d1
	lea	jetdtab,a0
.jup:	tst.w	d3			; 0.109: aus = nur die Duese (12 Zeilen von Bild 0, kein Feuer)
	bpl.s	.jon
	move.l	4(a0),a1
	move.l	(a0),a0
	subq.w	#8,d0
	moveq	#JET_WW,d2
	moveq	#12,d3
	btst	#14,d5
	bne.s	.jcd			; haengend: die Duese sind die oberen 12 Zeilen
	add.w	#JET_H-12,d1		; im Boden: die unteren 12 Zeilen
	add.l	#(JET_H-12)*JET_WW*8,a0
	add.l	#(JET_H-12)*JET_WW*8,a1
.jcd:	bsr	bob_add
	bra	.l
.jon:	move.l	4(a0,d3.w*8),a1
	move.l	(a0,d3.w*8),a0
	subq.w	#8,d0			; 0.82: Duese 32 breit, mittig ueber der Kachel
	movem.w	d0-d1/d3/d5,-(sp)
	moveq	#JET_WW,d2		; (JETD gleich gross - 0.102: liegt im Deko-Speicher musbufA)
	moveq	#JET_H,d3
	bsr	bob_add
	movem.w	(sp)+,d0-d1/d3/d5
	cmp.w	#2,d3			; volle Saeule?
	blt	.l
	cmp.w	#3,d3
	bgt	.l
	bsr	jet_column		; 0.95: eine Flamme, sperrt den ganzen Gang
	bra	.l
.x:	movem.l	(sp)+,d6-d7/a2-a3
	rts
; 0.95 (soleil0815: "eine Flamme, nicht doppelt - aber man darf nicht an der Saeule vorbei, man muss warten"):
; gezeichnet wird nur die eine Flamme. Solange sie voll brennt, ist der ganze Gang gesperrt: Duese im Boden
; vom Boden bis an die Decke (sie stehen nur unter niedriger Decke), haengender Brenner von der Decke (Rohr)
; bis zum Boden. d0 = Bob-x, d1 = Bob-y, d5 Bit 14 = haengend, Bit 10-13 = Rohrlaenge.
jet_column:
	movem.l	d0-d7/a0-a3,-(sp)
	move.w	d0,d6			; d6 = Bob-x
	btst	#14,d5
	bne.s	.dn
	move.w	d1,d4			; d4 = Unterkante (Duese)
	add.w	#64,d4
	move.w	d1,d7			; nach oben bis zur Decke suchen (ohne zu zeichnen)
	moveq	#7,d5
.u:	move.w	d7,d1
	subq.w	#1,d1
	move.w	d6,d0
	add.w	#16,d0
	movem.w	d4-d7,-(sp)
	bsr	solid
	movem.w	(sp)+,d4-d7
	bne.s	.ue
	sub.w	#16,d7
	dbf	d5,.u
.ue:	move.w	d7,d3			; d3 = Oberkante
	bra.s	.hit
.dn:	lsr.w	#8,d5			; haengend: Oberkante = oberes Rohrende
	lsr.w	#2,d5
	and.w	#15,d5
	lsl.w	#4,d5
	move.w	d1,d3
	sub.w	#12,d3			; Bob-y liegt 12 unter dem untersten Rohrstueck
	sub.w	d5,d3
	move.w	d3,-(sp)
	move.w	d1,d7			; Flammenende (Bob-y + 64) und weiter bis zum Boden
	add.w	#64,d7
	moveq	#7,d5
.d:	move.w	d7,d1
	move.w	d6,d0
	add.w	#16,d0
	movem.w	d5-d7,-(sp)
	bsr	solid
	movem.w	(sp)+,d5-d7
	bne.s	.de
	add.w	#16,d7
	dbf	d5,.d
.de:	move.w	d7,d4			; d4 = Unterkante
	move.w	(sp)+,d3
.hit:	bsr	jet_kill		; 0.144: Gegner im brennenden Strahl sterben auch
	move.l	hx,d0			; Held im Gang? waagerecht +-14 um die Mitte, senkrecht ueberlappend
	asr.l	#4,d0
	add.w	#16,d0			; Heldenmitte
	move.w	d6,d1
	add.w	#16,d1
	sub.w	d1,d0
	bpl.s	.ha
	neg.w	d0
.ha:	moveq	#14,d1
	tst.w	jetlev			; 0.106: Hebel-Brenner sind eine Wand - der Held bleibt sichtbar davor stehen
	beq.s	.hb
	moveq	#20,d1
.hb:	cmp.w	d1,d0
	bge.s	.x
	move.l	hy,d0
	asr.l	#4,d0
	cmp.w	d4,d0			; Heldenoberkante unter dem Gang?
	bge.s	.x
	add.w	#44,d0
	cmp.w	d3,d0			; Heldenunterkante ueber dem Gang?
	ble.s	.x
	clr.w	dasht			; 0.98b (soleil0815): durch brennendes Feuer kommt auch der Dash nicht
	tst.w	jetlev			; 0.106 (soleil0815: "die Hebel haben keinen Sinn"): Brenner mit Hebel sind eine
	beq.s	.hu			; Wand - man kommt nicht hindurch, nur der Hebel macht den Weg frei
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#16,d0
	move.w	d6,d1
	add.w	#16,d1
	cmp.w	d1,d0
	bge.s	.pr
	sub.w	#20+16,d1		; links davon stehen bleiben
	bra.s	.pp
.pr:	add.w	#20-16,d1		; rechts davon
.pp:	ext.l	d1
	asl.l	#4,d1
	move.l	d1,hx
.hu:	moveq	#DMG_FIRE+2,d0
	bsr	hurt
.x:	movem.l	(sp)+,d0-d7/a0-a3
	rts
; 0.144 (soleil0815: "die Mobs ueberleben das Feuer - hohl"): aktive Gegner im Feuerstrahl (Mitte d6+16 +-14,
; senkrecht d3..d4) sterben. Zwischenboss und Sirene ausgenommen. Aendert keine Register.
jet_kill:
	tst.w	lmode
	bne.s	.x0
	movem.l	d0-d7/a0-a2,-(sp)
	lea	actlist,a1
	move.w	nact,d7
	subq.w	#1,d7
	bmi.s	.x
.l:	move.l	(a1)+,a2
	tst.w	E_ALIVE(a2)
	beq.s	.n
	cmp.l	guardp,a2
	beq.s	.n
	cmp.w	#10,E_TYPE(a2)
	beq.s	.n
	move.w	E_X(a2),d0
	asr.w	#2,d0
	addq.w	#8,d0
	move.w	d6,d1
	add.w	#16,d1
	sub.w	d1,d0
	bpl.s	.a
	neg.w	d0
.a:	cmp.w	#14,d0
	bge.s	.n
	move.w	E_Y(a2),d0
	cmp.w	d4,d0
	bge.s	.n
	add.w	#16,d0
	cmp.w	d3,d0
	ble.s	.n
	bsr	enemy_killed
.n:	dbf	d7,.l
.x:	movem.l	(sp)+,d0-d7/a0-a2
.x0:	rts

jettab:		dc.l	bobgfx+JET_0_D,bobgfx+JET_0_M,bobgfx+JET_1_D,bobgfx+JET_1_M
		dc.l	bobgfx+JET_2_D,bobgfx+JET_2_M,bobgfx+JET_3_D,bobgfx+JET_3_M
		dc.l	bobgfx+JET_1_D,bobgfx+JET_1_M,bobgfx+JET_4_D,bobgfx+JET_4_M	; 0.93: sinkend = aufsteigend (Speicher)
jetdtab:	dc.l	musbufA+DC_JETD_0_D,musbufA+DC_JETD_0_M,musbufA+DC_JETD_1_D,musbufA+DC_JETD_1_M
		dc.l	musbufA+DC_JETD_2_D,musbufA+DC_JETD_2_M,musbufA+DC_JETD_3_D,musbufA+DC_JETD_3_M
		dc.l	musbufA+DC_JETD_1_D,musbufA+DC_JETD_1_M,musbufA+DC_JETD_4_D,musbufA+DC_JETD_4_M
torchtab:	dc.l	bobgfx+TORCH_0_D,bobgfx+TORCH_0_M,bobgfx+TORCH_1_D,bobgfx+TORCH_1_M
	dc.l	bobgfx+TORCH_2_D,bobgfx+TORCH_2_M,bobgfx+TORCH_3_D,bobgfx+TORCH_3_M

;-----------------------------------------------------------------------------
; Traktorstrahl des Erzfressers (0.59): zieht den Gleiter nach rechts zum Mahlschlund und auf dessen Hoehe.
; Gegenhalten (nach links steuern) bremst nur - wer nichts tut, wird in die Zaehne gezogen. Funken zeigen den Sog.
boss_pull:
	tst.w	pullt
	beq	.x
	subq.w	#1,pullt
	cmp.w	#1,bstate
	bne	.off
	tst.w	gstate
	bne	.off
	moveq	#24,d0			; 1,5 Pixel je Bild (Gleiter fliegt 2,5)
	BHPCMP	25
	bgt.s	.p1
	moveq	#32,d0			; Wutphase: 2 Pixel
.p1:	add.l	d0,hx
	move.w	by,d1			; senkrecht: zur Schlundmitte (0.124: by+58) - Gleitermitte liegt bei hy+21
	add.w	#37,d1
	move.l	hy,d2
	asr.l	#4,d2
	cmp.w	d1,d2
	beq.s	.vis
	blt.s	.pd
	subq.l	#8,hy
	bra.s	.vis
.pd:	addq.l	#8,hy
.vis:	movem.l	d6-d7/a2-a3,-(sp)
	moveq	#3,d7
.l:	move.w	frame,d6		; Funke k wandert vom Gleiter zum Schlund: p = 0..63
	add.w	d6,d6
	move.w	d7,d5
	lsl.w	#4,d5
	add.w	d5,d6
	and.w	#63,d6
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#28,d0			; Gleitermitte
	move.w	bx,d2
	add.w	#24,d2			; Schlundmitte (0.124: soleil0815s Erzfresser)
	sub.w	d0,d2
	muls.w	d6,d2
	asr.l	#6,d2
	add.w	d2,d0
	subq.w	#8,d0
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#21,d1
	move.w	by,d2
	add.w	#58,d2
	sub.w	d1,d2
	muls.w	d6,d2
	asr.l	#6,d2
	add.w	d2,d1
	subq.w	#8,d1
	move.w	frame,d2		; 0.130 (soleil0815: "die neuen Strahlen raus"): statt Strahlstuecken wandern wieder
	add.w	d7,d2			; Funken vom Gleiter in den Schlund - der Sog bleibt
	and.w	#1,d2
	lsl.w	#3,d2
	lea	sparkgfx,a0
	move.l	4(a0,d2.w),a1
	move.l	(a0,d2.w),a0
	moveq	#SPARK_WW,d2
	moveq	#SPARK_H,d3
	bsr	bob_add
	dbf	d7,.l
	movem.l	(sp)+,d6-d7/a2-a3
.x:	rts
.off:	clr.w	pullt
	rts

; Farbzonen (0.54): je nach Ort im Level wandern die Farben 1..31 weich zur Palette der Zone.
; Tabelle: Anzahl Grenzen, Grenzen (x in Pixel), dann je Grenze 8 Zwischenstufen + Endpalette (31 x hi,lo).
; Nur im Austastbereich schreiben (wie flash_vbl) - sonst kollidiert es mit dem Copper (Farbfehler aus 0.38).
zone_vbl:
	move.l	lv_zone,d0
	beq	.x
	tst.w	flashcnt
	bne	.x
	move.l	d0,a0
	move.w	camx,d1
	add.w	#160,d1
	move.w	(a0)+,d2
	subq.w	#1,d2
	moveq	#0,d3
	moveq	#0,d5
.l:	move.w	(a0)+,d4
	cmp.w	d4,d1
	blt.s	.s
	addq.w	#8,d3
	move.w	d4,d5
.s:	dbf	d2,.l
	moveq	#0,d4
	move.w	d5,d0			; 0.99: Stromausfall im Labor - beim Betreten der dunklen Zone melden
	and.w	#1,d0
	cmp.w	zdark,d0
	beq.s	.zd
	move.w	d0,zdark
	beq.s	.zd
	cmp.w	#3,lv_boss		; 0.102: Labor (Thema statt Levelnummer)
	bne.s	.zd
	move.w	#1,pwroff
.zd:	btst	#0,d5			; dunkle Zone?
	beq.s	.nl
	btst	#4,inp+1		; das Muendungsfeuer ist die Lampe
	beq.s	.nl
	subq.w	#5,d3
	moveq	#1,d4
.nl:	move.w	zonep,d0
	cmp.w	d3,d0
	beq	.x
	tst.w	d4
	beq.s	.slow
	move.w	d3,d0
	bra.s	.set
.slow:	move.w	frame,d4
	and.w	#3,d4
	bne	.x
	cmp.w	d3,d0
	blt.s	.up
	subq.w	#2,d0
.up:	addq.w	#1,d0
.set:	move.w	d0,zonep
	mulu.w	#124,d0
	add.l	d0,a0
	move.l	lv_pal,a1
	addq.l	#4,a1
	move.l	a1,a2
	moveq	#30,d0
.c:	move.l	(a0)+,(a1)+
	dbf	d0,.c
	move.l	a2,a1
	move.w	#$1020,BPLCON3(a6)
	lea	COLOR00+2(a6),a0
	moveq	#30,d0
.h:	move.w	(a1),(a0)+
	addq.l	#4,a1
	dbf	d0,.h
	move.w	#$1220,BPLCON3(a6)
	lea	COLOR00+2(a6),a0
	moveq	#30,d0
.o:	move.w	2(a2),(a0)+
	addq.l	#4,a2
	dbf	d0,.o
	move.w	#$1020,BPLCON3(a6)
.x:	rts

; Boss Phase 3 (Overdrive) ab 25 % Energie: Alarmrot statt der Leuchtfarben, Warnung, schnellere Musik.
; (0.159: kein Dauerbeschuss - alle Zusatzangriffe stehen fest im Drehbuch, Aktion + RAGE = ab 60 % Energie.)
; a3 = Bossdaten. Veraendert d0-d5/a0-a1 nicht fuer den Aufrufer (gesichert).
boss_overdrive:
	movem.l	d0-d6/a0-a2,-(sp)
	BHPCMP	60	; Phase 2 ab 60 %: kurzer Phasenwechsel (Beben, Blinken, Schwachpunkt zu)
	bgt.s	.p1
	tst.w	bphase2
	bne.s	.p1
	move.w	#1,bphase2
	move.w	#1,sndroar
	move.w	#14,shake
	move.w	#18,bwhite
	bsr	boss_dropfav		; 0.150 (soleil0815): fehlt die Lieblingswaffe, faellt sie jetzt vor dem Helden
	cmp.w	#5,lv_boss		; 0.131: Nexus Heart - erste Risse
	bne.s	.p6
	move.l	#bossbuf+HRTDM1,bossdef
	move.l	#bossbuf+HRTDM1M,bossdef+4
.p6:	cmp.w	#6,lv_boss		; 0.132: Roboter - Funken, Risse (soleil0815s Bild DAMAGED)
	bne.s	.p1
	move.l	#bossbuf+RBTDM1,bossdef
	move.l	#bossbuf+RBTDM1,bossdef+4
.p1:	BHPCMP	25
	bgt.s	.x
	tst.w	overdrv
	bne.s	.on
	move.w	#1,overdrv
	cmp.w	#3,lv_boss		; 0.100: Robo-Aal - ab jetzt mit beschaedigtem Kopf (soleil0815s Bild)
	bne.s	.nd0
	move.l	#bossbuf+DMGOFF,bossdef
	move.l	#bossbuf+DMGOFF+DMGLEN,bossdef+4
.nd0:	cmp.w	#5,lv_boss		; 0.131: Nexus Heart - schwere Risse, Funken (soleil0815s Schadensbild)
	bne.s	.nd5
	move.l	#bossbuf+HRTDM2,bossdef
	move.l	#bossbuf+HRTDM2M,bossdef+4
.nd5:	cmp.w	#6,lv_boss		; 0.132: Roboter - schwer beschaedigt (Rauch), der linke Arm zerstoert
	bne.s	.nd6
	move.l	#bossbuf+RBTDM1,bossdef	; 0.157: RBTDM2 raus (Platz fuer den zweiten Arm) - der zerstoerte
	move.l	#bossbuf+RBTDM1,bossdef+4	; linke Arm zeigt die schwere Phase
.nd6:	cmp.w	#1,lv_boss		; 0.114: Leviathan - Risse, aufgebrochene Platten (soleil0815s Schadensbild)
	bne.s	.nd
	move.l	#bossbuf+DMGOFFL,bossdef
	move.l	#bossbuf+DMGOFFL+DMGLENL,bossdef+4
.nd:	move.l	#alarmcyc,lv_cyc
	move.w	#8,sndvoice		; "Warning"
	move.w	#30,shake
.on:
.x:	movem.l	(sp)+,d0-d6/a0-a2
	rts
; Alarmrot fuer Farbe 7/8 (16 Stufen: hi7, hi8, lo7, lo8)
alarmcyc:
	dc.w	$800,$c22,0,0, $900,$d33,0,0, $a00,$e44,0,0, $c11,$f55,0,0
	dc.w	$d22,$f77,0,0, $e33,$f99,0,0, $f44,$fbb,0,0, $f55,$fcc,0,0
	dc.w	$f44,$fbb,0,0, $e33,$f99,0,0, $d22,$f77,0,0, $c11,$f55,0,0
	dc.w	$a00,$e44,0,0, $900,$d33,0,0, $800,$c22,0,0, $700,$b11,0,0

; Leuchtfarben 7 und 8 pulsieren (Schmelze, Lampen, Ranken): 16 Stufen, alle 3 Bilder eine weiter
color_cycle:
	move.l	lv_cyc,d0
	beq.s	.x
	move.l	d0,a0
	move.w	frame,d0
	and.l	#$ffff,d0
	divu.w	#3,d0
	and.w	#15,d0
	lsl.w	#3,d0
	add.w	d0,a0
	lea	copper+COP_CYC,a1
	move.w	(a0)+,6(a1)		; hi 7
	move.w	(a0)+,10(a1)		; hi 8
	move.w	(a0)+,18(a1)		; lo 7
	move.w	(a0)+,22(a1)		; lo 8
.x:	rts

bomb_wave:
	tst.w	bombwave
	beq	.x
	subq.w	#1,bombwave
	; 0.73 (soleil0815): acht Feuerbaelle rasen vom Helden in alle Himmelsrichtungen und ziehen kleine Explosionen
	; hinter sich her (statt eines grossen Feuerballs). Alle 2 Bilder ein Schritt, Radius waechst um 18 Pixel.
	move.w	bombwave,d0
	btst	#0,d0
	bne	.nx
	movem.l	d0-d7/a0-a2,-(sp)
	moveq	#18,d5
	sub.w	bombwave,d5		; 0..18
	mulu.w	#9,d5			; Radius 0..162
	lea	.dir(pc),a1
	moveq	#7,d7
.ra:	move.w	(a1)+,d0		; Richtung x (in 1/16)
	move.w	(a1)+,d1		; Richtung y
	muls.w	d5,d0
	asr.l	#4,d0
	muls.w	d5,d1
	asr.l	#4,d1
	add.w	bombx,d0
	add.w	bomby,d1
	subq.w	#8,d0
	subq.w	#8,d1
	bmi.s	.rn
	tst.w	d0
	bmi.s	.rn
	movem.l	d5/d7/a1,-(sp)
	bsr	spawn_sexpl
	movem.l	(sp)+,d5/d7/a1
.rn:	dbf	d7,.ra
	movem.l	(sp)+,d0-d7/a0-a2
.nx:	move.w	bombwave,d0		; Nachdonner: zwei weitere Schlaege, jeder tiefer
	cmp.w	#12,d0
	bne.s	.d1
	move.w	#360,boomper
	move.w	#1,boomstate
.d1:	cmp.w	#5,d0
	bne.s	.d2
	move.w	#430,boomper
	move.w	#1,boomstate
.d2:	cmp.w	#10,shake
	bge.s	.x
	move.w	#10,shake
.x:	rts
.dir:	dc.w	16,0, 11,6, 0,9, -11,6, -16,0, -11,-6, 0,-9, 11,-6	; acht Richtungen (y flacher)

;-----------------------------------------------------------------------------
; 0.98 (Leistung): nicht mehr jedes Mal alle 230 Gegner durchgehen - alle 4 Schritte (oder nach einem neuen
; Gegner) eine Liste der Gegner in weitem Umkreis bauen, dazwischen nur diese bearbeiten.
NNEAR	equ	64
near_build:
	lea	enemies,a2
	lea	nearlist,a0
	moveq	#0,d6
	move.w	camx,d2
	sub.w	#200,d2			; x-Fenster (Pixel)
	move.w	d2,d3
	add.w	#320+400,d3
	move.w	camy,d4
	sub.w	#260,d4
	move.w	d4,d5
	add.w	#GH+600,d5
	move.w	#NENEMY-1,d7
.l:	tst.w	E_ALIVE(a2)
	beq.s	.n
	move.w	E_X(a2),d0
	asr.w	#2,d0
	cmp.w	d2,d0
	blt.s	.n
	cmp.w	d3,d0
	bgt.s	.n
	move.w	E_Y(a2),d1
	cmp.w	d4,d1
	blt.s	.n
	cmp.w	d5,d1
	bgt.s	.n
	move.l	a2,(a0)+
	addq.w	#1,d6
	cmp.w	#NNEAR,d6
	beq.s	.f
.n:	lea	ESIZE(a2),a2
	dbf	d7,.l
.f:	move.w	d6,nnear
	rts

update_enemies:
	tst.w	wakeblk
	beq.s	.wb0
	subq.w	#1,wakeblk
.wb0:	clr.w	nact
	move.w	#-1,hbfr		; 0.131: Trefferboxen neu berechnen
	clr.w	ecnt
	subq.w	#1,nearcnt
	bpl.s	.nb
	move.w	#3,nearcnt
	bsr	near_build
.nb:	move.w	nnear,d7
	subq.w	#1,d7
	bmi	.done
	move.l	#nearlist,nearptr
.e0:	move.l	nearptr,a0
	move.l	(a0)+,a2
	move.l	a0,nearptr
	bra.s	.e
.capw:	tst.w	lmode			; 0.164k (soleil0815, Sky Raid: "die Gegner kommen aus dem Nichts"): im Flug wartet ein
	beq	.next			; Gegner ueber der Obergrenze nur, solange er noch rechts ausserhalb des Bildes ist -
	move.w	E_X(a2),d0		; ist er schon im Bild, faellt er ganz weg (sonst erschien er spaeter mitten im Bild)
	asr.w	#2,d0
	sub.w	camx,d0
	cmp.w	#320,d0
	bge	.next
	cmp.l	guardp,a2		; der Zwischenboss nie
	beq	.next
	clr.w	E_ALIVE(a2)
	bra	.next
.e:	tst.w	E_ALIVE(a2)
	beq	.next
	move.w	E_X(a2),d0
	asr.w	#2,d0
	move.w	camx,d1
	sub.w	#64,d1
	cmp.w	d1,d0
	blt	.next
	add.w	#320+96,d1
	cmp.w	d1,d0
	bgt	.next
	move.w	E_Y(a2),d1
	move.w	camy,d2
	sub.w	#160,d2
	cmp.w	d2,d1
	blt	.next
	add.w	#GH+320,d2
	cmp.w	d2,d1
	bgt	.next
	; 0.164h (soleil0815: "die Gegner sollen nacheinander reinploppen, nicht alle auf einmal"): zu Fuss wird ein
	; Gegner erst wach, wenn seit dem letzten mindestens WAKEGAP Bilder vergangen sind - kommen viele zugleich in
	; Reichweite (grosser Raum, Hinterhalt), erscheinen sie nacheinander statt in einem Schlag. Zwischenboss sofort.
	tst.w	lmode
	bne.s	.nag
	btst	#6,E_ALIVE+1(a2)
	bne.s	.nag
	cmp.l	guardp,a2
	beq.s	.wke
	tst.w	wakeblk
	bne	.next
.wke:	bset	#6,E_ALIVE+1(a2)
	move.w	#WAKEGAP,wakeblk
.nag:					; 0.106: Panzer ist jetzt als Platte sichtbar (kein Aufblitzen mehr)
	addq.w	#1,ecnt			; 0.106: feste Obergrenze - mehr als ENEMCAP Gegner auf einmal werden nicht
	cmp.w	#ENEMCAP,ecnt		; bewegt und nicht gezeichnet (Blitter-Budget), sie warten, bis Platz ist
	bgt	.capw
	tst.l	guardp			; 0.164g (soleil0815: "kurz vorm Zwischenboss in 1-2 ruckelt es"): solange ein
	beq.s	.ngc			; Zwischenboss lebt, hoechstens ENEMGRD Gegner neben ihm - die anderen warten
	cmp.l	guardp,a2
	beq.s	.ngc
	cmp.w	#ENEMGRD,ecnt
	bgt	.capw
.ngc:
	move.w	nact,d1			; in die Liste der aktiven Gegner (fuer Schusstreffer)
	cmp.w	#32,d1
	bge.s	.na
	lsl.w	#2,d1
	lea	actlist,a0
	move.l	a2,(a0,d1.w)
	addq.w	#1,nact
	move.w	#-1,hbfr
.na:	tst.w	ovlt			; 0.164: gerade ein Bild verloren - eine Sekunde lang denken nur ENEMCAPLO Gegner,
	beq.s	.nlo			; die uebrigen stehen kurz still (sichtbar und treffbar, schiessen nicht)
	tst.w	lmode			; 0.164i (soleil0815, Sky Raid: "die Gegner legen eine Denkpause mitten im Bild ein"):
	bne.s	.nlo			; im Flug nie anhalten
	cmp.w	#1,bstate		; 1.0 (soleil0815: "ein Schwarm-Helfer blieb beim Skorpion stehen"): im Bosskampf
	beq.s	.nlo			; halten die Helfer nie an
	cmp.w	#ENEMCAPLO,ecnt
	ble.s	.nlo
	cmp.l	guardp,a2
	bne	.draw
.nlo:
	bsr	enemy_hazard
	tst.w	E_ALIVE(a2)		; Feuerwand - voellig hohl"): Saeure, Lava, Stacheln und die Feuerwand toeten auch Gegner
	beq	.next
	addq.w	#1,E_ANIM(a2)
	tst.w	E_FLASH(a2)
	beq.s	.nf
	subq.w	#1,E_FLASH(a2)
.nf:	move.w	E_TYPE(a2),d1
	cmp.w	#10,d1		; 0.65: Alarmsirene steht nur da und blinkt
	beq	.draw
	cmp.w	#3,d1			; 0.106: Kriecher/Waechter/Drohne mit eigenem Verhalten (Giesserei, Labor)
	bhi.s	.nth
	cmp.l	guardp,a2
	bne.s	.ng7
	cmp.w	#10,level		; 0.139: Zwischenboss 7-x greift an wie die Laborwaechter (zielen, Salve - enem106.s)
	blt.s	.nth
	bra.s	.nrg
.ng7:	cmp.w	#1,d1			; Raserei (Panzer abgeschossen): schneller und hinter dem Helden her
	bne.s	.nrg
	tst.w	E_ARMOR(a2)
	bpl.s	.nrg
	tst.w	E_GROUP(a2)
	bne.s	.nrg
	move.l	hx,d2
	asr.l	#4,d2
	add.w	#6,d2
	sub.w	d0,d2
	moveq	#8,d3			; 0.107: Raserei deutlich schneller (2,7 x) und jagt aus 220 Pixeln
	tst.w	d2
	bpl.s	.rg1
	neg.w	d2
	neg.w	d3
.rg1:	cmp.w	#220,d2
	bgt.s	.nrg
	move.w	d3,E_VX(a2)
.nrg:	tst.w	ethm
	beq.s	.nth
	bsr	thm_enemy
	tst.w	d2
	bne	.touch
	move.w	E_TYPE(a2),d1
.nth:
	cmp.w	#9,d1
	beq	.wave
	cmp.w	#8,d1
	beq	.rock
	cmp.w	#7,d1
	beq	.dart
	cmp.w	#5,d1
	beq	.turret
	cmp.w	#6,d1
	beq	.hopper
	cmp.w	#4,d1
	beq	.swarm
	cmp.w	#3,d1
	beq	.drone
	; ---- Laeufer (Kaefer / Goblin) ----
	cmp.w	#2,d1
	beq.s	.gob
					; 0.129 (soleil0815: "die Viecher sollen den Spieler wirklich fordern"): auf Normal und
					; Schwer dreht der Kaefer um, sobald der Held hinter ihm auf gleicher Hoehe ist (bis
	move.l	hy,d2			; 120 Pixel) - er laeuft nicht mehr stur weiter
	asr.l	#4,d2
	add.w	#24,d2
	sub.w	E_Y(a2),d2
	sub.w	#12,d2
	bpl.s	.kb1
	neg.w	d2
.kb1:	cmp.w	#40,d2
	bgt.s	.walk
	move.l	hx,d2
	asr.l	#4,d2
	add.w	#8,d2
	sub.w	d0,d2
	move.w	d2,d3
	bpl.s	.kb2
	neg.w	d3
.kb2:	move.w	diff,d1			; 0.130 (soleil0815: "die muessen mich verfolgen"): Normal 170, Schwer 220 Pixel
	mulu.w	#50,d1
	add.w	#120,d1
	cmp.w	d1,d3
	bgt.s	.walk
	move.w	E_VX(a2),d3
	eor.w	d2,d3			; Vorzeichen verschieden: der Held ist hinter ihm
	bpl.s	.walk
	neg.w	E_VX(a2)
	bra.s	.walk
.gob:
	move.l	hx,d2			; Goblin: auf den Helden zu
	asr.l	#4,d2
	add.w	#8,d2
	sub.w	d0,d2
	move.w	d2,d3
	bpl.s	.ab
	neg.w	d3
.ab:	move.w	diff,d1			; 0.130: jagt auf Normal aus 200, auf Schwer aus 250 Pixeln - und schneller
	mulu.w	#50,d1
	add.w	#150,d1
	cmp.w	d1,d3
	bgt.s	.walk
	moveq	#5,d3
	add.w	diff,d3
	tst.w	d2
	bpl.s	.gr
	neg.w	d3
.gr:	move.w	d3,E_VX(a2)
.walk:	bsr	esize			; d5 = Hoehe
	; 0.163 (soleil0815: "die Steinwaechter haengen in der Luft"): verschwindet der Boden unter einem Laeufer
	; (broeckelnde Plattform, Schott, zerschossene Kachel), faellt er - vorher blieb er stehen, wo er war
	movem.l	d0-d1/d4-d5,-(sp)
	move.w	E_X(a2),d0
	asr.w	#2,d0
	addq.w	#6,d0
	move.w	E_Y(a2),d1
	add.w	d5,d1
	addq.w	#1,d1
	bsr	landable
	bne.s	.wgr
	movem.l	(sp),d0-d1/d4-d5
	move.w	E_X(a2),d0
	asr.w	#2,d0
	add.w	#26,d0
	move.w	E_Y(a2),d1
	add.w	d5,d1
	addq.w	#1,d1
	bsr	landable
	bne.s	.wgr
	movem.l	(sp)+,d0-d1/d4-d5
	addq.w	#4,E_Y(a2)		; frei: fallen (4 Pixel je Schritt)
	move.w	E_Y(a2),d1
	cmp.w	v_lh,d1
	blt	.touch
	clr.w	E_ALIVE(a2)		; aus der Welt gefallen
	clr.w	nearcnt
	bra	.touch
.wgr:	movem.l	(sp)+,d0-d1/d4-d5
	move.w	E_X(a2),d4
	add.w	E_VX(a2),d4		; neues x (1/8)
	move.w	d4,d0
	asr.w	#2,d0
	tst.w	E_VX(a2)
	bmi.s	.fl
	add.w	#28,d0
	bra.s	.fc
.fl:	addq.w	#4,d0
.fc:	move.w	E_Y(a2),d1
	add.w	d5,d1
	movem.l	d0-d1/d4,-(sp)
	subq.w	#6,d1
	bsr	solid			; Wand?
	bne.s	.wst
	bsr	stamp_col		; 0.164o: vor einem Stampfer umdrehen wie vor einer Wand
.wst:	movem.l	(sp)+,d0-d1/d4
	bne.s	.turn
	movem.l	d0-d1/d4,-(sp)
	addq.w	#2,d1
	bsr	landable		; Boden voraus?
	movem.l	(sp)+,d0-d1/d4
	beq.s	.turn
	move.w	d4,E_X(a2)
	bra.s	.touch
.turn:	cmp.w	#2,E_TYPE(a2)		; Kampfandroid jagt den Helden: am Hindernis stehen und schiessen
	bne.s	.turn2
	tst.w	ethm			; 0.106: Hammer-/Laborwaechter schiessen nur ueber ihren Angriff (enem106.s)
	bne.s	.turn2
	move.l	hx,d2
	asr.l	#4,d2
	move.w	E_X(a2),d3
	asr.w	#2,d3
	sub.w	d3,d2
	bpl.s	.ta
	neg.w	d2
.ta:	cmp.w	#150,d2
	bgt.s	.turn2
	addq.w	#1,E_TIMER(a2)
	move.w	d_turret,d2
	cmp.w	E_TIMER(a2),d2
	bgt.s	.touch
	clr.w	E_TIMER(a2)
	bsr	aim_shot
	bra.s	.touch
.turn2:	neg.w	E_VX(a2)
	bra.s	.touch
	; ---- Drohne ----
.drone:	tst.w	lmode			; 0.60: Waechter im Fluglevel - gleitet von rechts herein, haelt sich
	beq.s	.drn			; rechts im Bild, folgt dem Gleiter langsam in der Hoehe und feuert doppelt so oft
	cmp.l	guardp,a2
	bne.s	.drn
	move.w	camx,d2
	add.w	#236,d2
	lsl.w	#2,d2
	move.w	E_X(a2),d3
	cmp.w	d2,d3
	ble.s	.gf1
	subq.w	#8,d3
	move.w	d3,E_X(a2)
	bra.s	.gf2
.gf1:	move.w	d2,E_X(a2)
.gf2:	tst.w	skyfly			; 0.140 (soleil0815: "Zwischenbosse zu lang"): Sky Raid - feste Hoehenwechsel statt
	beq.s	.gf2o			; Nachfuehren, dazu ein zweiter Angriff (Faecher aus drei Schuessen)
	bsr	sky_guard
	bra.s	.gf4
.gf2o:	move.w	frame,d2
	btst	#0,d2
	bne.s	.gf4
	move.l	hy,d2
	asr.l	#4,d2
	addq.w	#8,d2
	move.w	E_BASEY(a2),d3
	cmp.w	d2,d3
	beq.s	.gf4
	blt.s	.gf3
	subq.w	#1,E_BASEY(a2)
	bra.s	.gf4
.gf3:	addq.w	#1,E_BASEY(a2)
.gf4:	addq.w	#1,E_TIMER(a2)
	bra	.dy
.drn:	movem.l	d0-d1,-(sp)		; 0.65: steckt die Drohne im Fels (Hinterhalt aus der Decke)? Dann
	move.w	E_X(a2),d0		; nach unten herausschieben statt dort haengen zu bleiben
	asr.w	#2,d0
	add.w	#16,d0
	move.w	E_Y(a2),d1
	add.w	#12,d1
	bsr	solid
	movem.l	(sp)+,d0-d1
	beq.s	.drok
	addq.w	#3,E_BASEY(a2)
	addq.w	#3,E_Y(a2)
	bra	.dyn
.drok:	tst.w	lmode			; 0.98 (soleil0815: "Fluggegner verstecken sich oben im Fels"): zu Fuss die
	beq.s	.drw			; Schwebehoehe langsam auf Kopfhoehe des Helden ziehen, solange dort Luft ist
	bsr	fly_clear		; 0.141 (soleil0815: "die Containerschiffe fliegen so weit oben, dass ich beim Holen
	bra	.dh9			; jedes Mal anstosse"): Traeger halten Abstand zu Decke und Boden
.drw:	move.l	hy,d2			; 0.141 (soleil0815: "manche Scanner-Drohnen haengen so weit oben, die erreiche ich
	asr.l	#4,d2			; auch mit Springen nie"): weit ueber dem Helden sinkt die Drohne jedes Bild 2 Pixel
	sub.w	#48,d2
	cmp.w	E_BASEY(a2),d2
	ble.s	.drs
	movem.l	d0-d1,-(sp)
	moveq	#2,d3
	bra.s	.dh7
.drs:	move.w	frame,d2
	and.w	#3,d2
	bne.s	.dh9
	movem.l	d0-d1,-(sp)
	move.l	hy,d2
	asr.l	#4,d2
	sub.w	#8,d2			; Ziel: etwas ueber dem Kopf
	move.l	hx,d3			; 0.101 (soleil0815: "klugere Gegner"): blickt der Held zur Drohne, weicht sie aus
	asr.l	#4,d3			; der Schusslinie nach oben aus - man muss springen oder sich drehen
	add.w	#22,d3
	move.w	E_X(a2),d1
	asr.w	#2,d1
	add.w	#16,d1
	cmp.w	d3,d1
	blt.s	.dl
	tst.w	facing
	bne.s	.dnf
	bra.s	.dfc
.dl:	tst.w	facing
	beq.s	.dnf
.dfc:	sub.w	#22,d2
.dnf:	moveq	#1,d3
	cmp.w	E_BASEY(a2),d2
	beq.s	.dh8
	bgt.s	.dh7
	moveq	#-1,d3
.dh7:	move.w	E_X(a2),d0
	asr.w	#2,d0
	add.w	#16,d0
	move.w	E_BASEY(a2),d1
	add.w	d3,d1
	add.w	#12,d1
	tst.w	d3
	bmi.s	.dh6
	add.w	#12,d1
	bra.s	.dh5
.dh6:	sub.w	#12,d1
.dh5:	movem.l	d3,-(sp)
	bsr	solid
	movem.l	(sp)+,d3
	bne.s	.dh8
	add.w	d3,E_BASEY(a2)
.dh8:	movem.l	(sp)+,d0-d1
.dh9:	move.l	hx,d2
	asr.l	#4,d2
	add.w	#40,d2
	tst.w	lmode			; 0.130 (soleil0815: "Absprachen - von zwei Seiten"): zu Fuss nehmen Drohnen den Helden
	bne	.dfl			; auf Normal und Schwer in die Zange - jede zweite links, jede zweite rechts von ihm
	move.l	a2,d3
	btst	#1,d3
	beq.s	.dfr
	sub.w	#128,d2
.dfr:	add.w	#48,d2
.dfk:	moveq	#2,d3
	cmp.w	d0,d2
	beq.s	.dy
	bgt.s	.dq
	moveq	#-2,d3
	bra.s	.dq
.dfl:	move.w	E_X(a2),d3		; 0.141 (soleil0815: "die Lastenschiffe kommen immer noch teilweise von hinten"): ein
	asr.w	#2,d3			; Traeger links ausserhalb des Bildes (nach Neustart oder Fenster) fliegt nicht von hinten
	move.w	camx,d0			; nach, sondern kommt rechts von vorn herein
	sub.w	#8,d0
	cmp.w	d0,d3
	bge.s	.dfv
	move.w	camx,d3
	add.w	#330,d3
	move.w	d3,d0
	lsl.w	#2,d3
	move.w	d3,E_X(a2)
	bra.s	.dfw
.dfv:	move.w	d3,d0
.dfw:	add.w	#16,d2			; 0.132 (soleil0815: "die Traeger kommen von hinten, da kommt man nicht ran"): im Flug
	move.w	camx,d3			; bleibt die Drohne VOR dem Gleiter - mindestens 56 Pixel vor ihm, sonst bei 200 im
	add.w	#200,d3			; Bild; sie haelt mit dem Bildlauf Schritt (1 Pixel je Bild), statt zurueckzufallen
	cmp.w	d3,d2
	bge.s	.dl1
	move.w	d3,d2
.dl1:	add.w	#88,d3
	cmp.w	d3,d2
	ble.s	.dl2
	move.w	d3,d2
.dl2:	moveq	#4,d3
	sub.w	d0,d2
	cmp.w	#3,d2
	ble.s	.dl3
	moveq	#8,d3			; dahinter: aufholen
	bra.s	.dq
.dl3:	cmp.w	#-3,d2
	bge.s	.dq
	moveq	#0,d3			; davor: mit dem Bildlauf zuruecktreiben
.dq:	move.w	d3,E_VX(a2)
	move.w	d0,d2			; Wand voraus? dann stehen bleiben
	add.w	#16,d2
	tst.w	d3
	bmi.s	.dq1
	add.w	#14,d2
	bra.s	.dq2
.dq1:	sub.w	#14,d2
.dq2:	move.w	d2,d0
	move.w	E_Y(a2),d1
	add.w	#12,d1
	movem.l	d0/d3,-(sp)
	bsr	solid
	bne.s	.dqs
	move.l	(sp),d0			; 0.161 (soleil0815: "da klebt eine Fledermaus in der Wand"): auch oben und unten am
	move.w	E_Y(a2),d1		; Koerper pruefen - eine duenne Saeule mit Luecke auf halber Hoehe liess sie hinein
	addq.w	#3,d1
	bsr	solid
	bne.s	.dqs
	move.l	(sp),d0
	move.w	E_Y(a2),d1
	add.w	#21,d1
	bsr	solid
.dqs:	movem.l	(sp)+,d0/d3
	bne.s	.dy
	add.w	d3,E_X(a2)
.dy:	move.w	E_ANIM(a2),d2
	lsr.w	#1,d2
	and.w	#31,d2
	lea	sintab,a0
	move.b	(a0,d2.w),d2
	ext.w	d2
	add.w	E_BASEY(a2),d2
	movem.l	d2,-(sp)		; schwebt nicht in Decke oder Boden
	move.w	E_X(a2),d0
	asr.w	#2,d0
	add.w	#16,d0
	move.w	d2,d1
	addq.w	#2,d1
	bsr	solid
	bne.s	.dyb
	move.l	(sp),d2
	move.w	E_X(a2),d0
	asr.w	#2,d0
	add.w	#16,d0
	move.w	d2,d1
	add.w	#22,d1
	bsr	solid
.dyb:	movem.l	(sp)+,d2
	bne.s	.dyn
	move.w	d2,E_Y(a2)
.dyn:
	addq.w	#1,E_TIMER(a2)
	move.w	d_drone,d2
	cmp.w	E_TIMER(a2),d2
	bgt	.touch
	clr.w	E_TIMER(a2)
	bsr	aim_shot
	bra	.touch
	; ---- Pfeil-Jaeger: schnell geradeaus nach links ----
.dart:	sub.w	#10,E_X(a2)		; 0.141 (soleil0815: "die Raketenflieger sind so schnell, die kann man gar nicht alle
					; wegschiessen"): 2,5 statt 3,5 Pixel je Schritt - gut 2 s im Bild
	move.w	E_X(a2),d0
	asr.w	#2,d0
	movem.l	d0,-(sp)
	addq.w	#4,d0
	move.w	E_Y(a2),d1
	add.w	#12,d1
	bsr	solid
	movem.l	(sp)+,d0
	beq.s	.dok
	bsr	crash_enemy
	bra	.next
.dok:
	move.w	camx,d1
	sub.w	#40,d1
	cmp.w	d1,d0
	bge	.touch
	clr.w	E_ALIVE(a2)
	bra	.next
	; ---- Schlangenwelle (0.61): Schwarmjaeger fliegen eine Sinusbahn, die Hoehe haengt am Ort -
	; dadurch folgt jeder dem Vordermann auf derselben Kurve. Ganze Formation abschiessen = Extra. ----
.wave:	sub.w	#10,E_X(a2)
	move.w	E_X(a2),d0
	asr.w	#2,d0
	move.w	d0,d2
	lsr.w	#3,d2
	and.w	#31,d2
	lea	sintab,a0
	move.b	(a0,d2.w),d2
	ext.w	d2
	add.w	d2,d2
	add.w	E_BASEY(a2),d2
	move.w	d2,E_Y(a2)
	movem.l	d0,-(sp)
	addq.w	#4,d0
	move.w	d2,d1
	add.w	#12,d1
	bsr	solid
	movem.l	(sp)+,d0
	beq.s	.wok2
	bsr	crash_enemy
	bra	.next
.wok2:	move.w	camx,d1
	sub.w	#40,d1
	cmp.w	d1,d0
	bge	.touch
	bsr	group_break		; entkommen: die Formation bringt kein Extra mehr
	clr.w	E_ALIVE(a2)
	bra	.next
	; ---- Erzbrocken (Stage 5, 0.59): treibt langsam nach links und taumelt, zerschellt am Fels ----
.rock:	subq.w	#5,E_X(a2)
	move.w	E_ANIM(a2),d2
	lsr.w	#2,d2
	and.w	#31,d2
	lea	sintab,a0
	move.b	(a0,d2.w),d2
	ext.w	d2
	asr.w	#1,d2
	add.w	E_BASEY(a2),d2
	move.w	d2,E_Y(a2)
	move.w	E_X(a2),d0
	asr.w	#2,d0
	movem.l	d0,-(sp)
	addq.w	#3,d0
	move.w	E_Y(a2),d1
	add.w	#16,d1
	bsr	solid
	movem.l	(sp)+,d0
	beq.s	.rok
	bsr	crash_enemy
	bra	.next
.rok:	move.w	camx,d1
	sub.w	#40,d1
	cmp.w	d1,d0
	bge	.touch
	clr.w	E_ALIVE(a2)
	bra	.next
	; ---- Geschuetz: dreht sich zum Helden und feuert gezielt ----
.turret:
	move.l	hx,d2
	asr.l	#4,d2
	add.w	#8,d2
	sub.w	d0,d2
	moveq	#-1,d3
	tst.w	d2
	bmi.s	.tu1
	moveq	#1,d3
.tu1:	move.w	d3,E_VX(a2)
	addq.w	#1,E_TIMER(a2)
	move.w	d_turret,d2
	cmp.w	E_TIMER(a2),d2
	bgt	.tpl0
	clr.w	E_TIMER(a2)
	bsr	aim_shot
.tpl0:	cmp.l	guardp,a2		; 0.69: Kampflaeufer geht auf den Helden zu
	bne	.tplat
	move.l	hx,d2
	asr.l	#4,d2
	move.w	E_X(a2),d0
	asr.w	#2,d0
	add.w	#24,d0			; Koerpermitte
	sub.w	d0,d2			; Abstand Held - Laeufer
	bpl.s	.wa
	neg.w	d2
.wa:	cmp.w	#56,d2			; nah genug: stehen bleiben und feuern
	blt	.touch
	cmp.w	#260,d2			; ausser Sicht: warten
	bgt	.touch
	move.w	E_VX(a2),d3		; +1/-1 -> Schritt 3/4 Pixel je Bild
	muls.w	#3,d3
	move.w	E_X(a2),d4
	add.w	d3,d4
	move.w	d4,d0
	asr.w	#2,d0
	tst.w	d3
	bmi.s	.wl1
	add.w	#58,d0
	bra.s	.wl2
.wl1:	addq.w	#6,d0
.wl2:	move.w	E_Y(a2),d1
	add.w	#48,d1
	movem.l	d0-d1/d4,-(sp)
	subq.w	#6,d1
	bsr	solid			; Wand voraus?
	movem.l	(sp)+,d0-d1/d4
	bne	.touch
	movem.l	d0-d1/d4,-(sp)
	addq.w	#2,d1
	bsr	landable		; Boden voraus?
	movem.l	(sp)+,d0-d1/d4
	beq	.touch
	move.w	d4,E_X(a2)
	addq.w	#1,E_ANIM(a2)
	bra	.touch
.tplat:	tst.w	vy			; Geschuetz ist gepanzert: man kann darauf stehen
	bmi	.touch
	move.l	hx,d2
	asr.l	#4,d2
	move.w	E_X(a2),d3
	asr.w	#2,d3
	move.w	d2,d1
	add.w	#HB_R,d1
	cmp.w	d3,d1			; Held rechts vom linken Rand?
	blt	.touch
	add.w	#HB_L,d2
	add.w	#32,d3
	cmp.w	d3,d2			; Held links vom rechten Rand?
	bgt	.touch
	move.l	hy,d2
	asr.l	#4,d2
	add.w	#FEET,d2
	move.w	E_Y(a2),d3
	sub.w	d3,d2			; Fuesse relativ zur Oberkante
	cmp.w	#-2,d2
	blt	.touch
	cmp.w	#10,d2
	bgt	.touch
	sub.w	#FEET,d3
	ext.l	d3
	asl.l	#4,d3
	move.l	d3,hy
	clr.w	vy
	move.w	#1,onground
	move.w	#1,dbljump
	bra	.draw
	; ---- Sprungkroete ----
.hopper:
	tst.w	E_BASEY(a2)
	bne.s	.hair
	addq.w	#1,E_TIMER(a2)
	move.w	diff,d2			; 0.130 (soleil0815: "die muessen mich verfolgen"): Pause vor dem Sprung
	mulu.w	#10,d2			; Normal 30, Schwer 20 Bilder
	neg.w	d2
	add.w	#40,d2
	cmp.w	E_TIMER(a2),d2
	bgt	.touch
	clr.w	E_TIMER(a2)
	move.l	hx,d2
	asr.l	#4,d2
	add.w	#8,d2
	sub.w	d0,d2
	moveq	#8,d3
	tst.w	d2
	bpl.s	.hp1
	neg.w	d3
.hp1:					; 0.130: auf Normal und Schwer springt er dorthin, wo der Held steht (Weite nach
					; Abstand, Flugzeit rund 32 Bilder: vx = dx/8 Viertelpixel, hoechstens 12)
	move.w	d2,d3
	asr.w	#3,d3
	cmp.w	#12,d3
	ble.s	.hp2
	moveq	#12,d3
.hp2:	cmp.w	#-12,d3
	bge.s	.hp3
	moveq	#-12,d3
.hp3:	move.w	d3,E_VX(a2)
	move.w	#-4,E_VY(a2)
	move.w	#1,E_BASEY(a2)
	bra	.touch
.hair:	move.w	E_X(a2),d4
	add.w	E_VX(a2),d4
	move.w	d4,d0
	asr.w	#2,d0
	tst.w	E_VX(a2)
	bmi.s	.hl
	add.w	#26,d0
	bra.s	.hc
.hl:	addq.w	#5,d0
.hc:	move.w	E_Y(a2),d1
	add.w	#12,d1
	movem.l	d4,-(sp)
	bsr	solid
	movem.l	(sp)+,d4
	bne.s	.hwall
	move.w	d4,E_X(a2)
	bra.s	.hv
.hwall:	neg.w	E_VX(a2)
.hv:	move.w	E_VY(a2),d2
	add.w	d2,E_Y(a2)
	addq.w	#1,E_TIMER(a2)
	cmp.w	#3,E_TIMER(a2)
	blt.s	.hg
	clr.w	E_TIMER(a2)
	cmp.w	#5,E_VY(a2)
	bge.s	.hg
	addq.w	#1,E_VY(a2)
.hg:	tst.w	E_VY(a2)
	ble	.touch
	move.w	E_X(a2),d0
	asr.w	#2,d0
	add.w	#16,d0
	move.w	E_Y(a2),d1
	add.w	#24,d1
	bsr	landable
	beq	.touch
	move.w	E_Y(a2),d1
	add.w	#24,d1
	and.w	#$fff0,d1
	sub.w	#24,d1
	move.w	d1,E_Y(a2)
	clr.w	E_BASEY(a2)
	clr.w	E_VY(a2)
	clr.w	E_TIMER(a2)
	bra	.touch
	; ---- Schwarm-Drohne: fliegt in Wellen nach links ----
.swarm:	subq.w	#6,E_X(a2)
	move.w	E_X(a2),d0
	asr.w	#2,d0
	move.w	camx,d1
	sub.w	#40,d1
	cmp.w	d1,d0
	bge.s	.sw1
	clr.w	E_ALIVE(a2)		; links raus
	bsr	group_break
	bra	.next
.sw1:					; 0.130 (soleil0815: "die muessen mich verfolgen"): auf Normal (jedes 4. Bild) und
					; Schwer (jedes 2.) zieht der Schwarm seine Bahn zur Hoehe des Helden, solange er
	move.w	frame,d2		; noch vor ihm ist
	moveq	#3,d3
	cmp.w	#2,diff
	bne.s	.sw6
	moveq	#1,d3
.sw6:	and.w	d3,d2
	bne.s	.sw5
	move.l	hx,d2
	asr.l	#4,d2
	cmp.w	d2,d0
	blt.s	.sw5
	move.l	hy,d2
	asr.l	#4,d2
	add.w	#12,d2
	cmp.w	E_BASEY(a2),d2
	beq.s	.sw5
	blt.s	.sw4
	addq.w	#1,E_BASEY(a2)
	bra.s	.sw5
.sw4:	subq.w	#1,E_BASEY(a2)
.sw5:	move.w	E_ANIM(a2),d2
	and.w	#63,d2
	lsr.w	#1,d2
	lea	sintab,a0
	move.b	(a0,d2.w),d2
	ext.w	d2
	add.w	d2,d2
	add.w	E_BASEY(a2),d2
	bpl.s	.sw2
	moveq	#0,d2
.sw2:	move.w	d2,E_Y(a2)
	move.w	E_X(a2),d0
	asr.w	#2,d0
	add.w	#16,d0
	move.w	d2,d1
	add.w	#12,d1
	bsr	solid
	beq.s	.sw3
	bsr	crash_enemy
	bra	.next
.sw3:
	; ---- Beruehrung mit dem Helden ----
.touch:	movem.l	d7,-(sp)
	bsr	herobox
	move.w	E_X(a2),d0
	asr.w	#2,d0
	move.w	E_Y(a2),d1
	movem.l	d4-d7,-(sp)
	bsr	esize
	move.w	d4,d2
	move.w	d5,d3
	movem.l	(sp)+,d4-d7
	add.w	d0,d2
	add.w	d1,d3
	addq.w	#5,d0
	subq.w	#5,d2
	addq.w	#5,d1
	subq.w	#2,d3
	bsr	overlap
	movem.l	(sp)+,d7
	beq.s	.draw
	; von oben drauf gesprungen?
	tst.w	vy			; 0.129 (soleil0815: "ich springe drauf und bekomme trotzdem Schaden - vor allem im Tal,
	ble.s	.ouch			; wo das meine einzige Abwehr ist"): wer faellt und mit den Fuessen in der oberen
	move.l	hy,d0			; Haelfte des Gegners ist, trifft von oben - auch seitlich am Rand
	asr.l	#4,d0
	add.w	#FEET,d0
	movem.l	d0/d4-d5,-(sp)
	bsr	esize
	move.w	d5,d1
	lsr.w	#1,d1
	addq.w	#4,d1
	movem.l	(sp)+,d0/d4-d5
	cmp.l	guardp,a2		; 0.164g (soleil0815: "Zwischenbosse darf man nicht durch Draufspringen toeten"):
	beq.s	.ouch			; ein Zwischenboss laesst sich nicht zertreten - Beruehrung tut weh wie beim Boss
	add.w	E_Y(a2),d1
	cmp.w	d1,d0
	bgt.s	.ouch
	move.w	#-70,vy			; abfedern
	clr.w	onground
	bsr	enemy_killed
	bra	.next
.ouch:	move.w	E_TYPE(a2),d0		; 0.99 (soleil0815: "mehr Schmackes, Gegnerklassen"): Schaden je Gegnerart
	and.w	#15,d0
	move.b	.dmt(pc,d0.w),d0
	ext.w	d0
	bra.s	.ou0
; Zusammenstoss: Schwarm streift nur, Drohne/Pfeil 2, Kaefer/Androide/Springer/Erz 3, Kampflaeufer 4
.dmt:	dc.b	2,3,3,2,1,4,3,2,3,2,2,3,3,3,3,3
.ou0:	cmp.l	guardp,a2
	bne.s	.ou1
	moveq	#DMG_GUARD,d0
.ou1:	bsr	hurt
	; ---- zeichnen ----
.draw:	move.w	E_FLASH(a2),d0
	btst	#1,d0
	bne	.next
	cmp.w	#3,E_TYPE(a2)		; 0.106: Kriecher/Waechter/Drohne - eigene Bilder, Panzer, Raserei, Effekte
	bhi.s	.dno
	cmp.l	guardp,a2
	bne.s	.dth
	tst.w	ethm			; 0.121: Zwischenboss in Giesserei/Labor = soleil0815s Waechter (eigene Bilder)
	beq.s	.dno
.dth:	movem.l	d7/a2,-(sp)
	bsr	thm_draw
	movem.l	(sp)+,d7/a2
	bra	.next
.dno:	cmp.l	guardp,a2		; 0.69: Waechter-Geschuetz erscheint als Kampflaeufer (64 x 48)
	bne	.dnorm
	tst.w	skyfly			; 0.114: Sky Raid - Waechter ist soleil0815s Kanonenboot (64 x 48)
	beq	.dng
	cmp.w	#1,gnum			; 0.115: der erste Waechter ist soleil0815s Bio-Kreuzer (96 x 32)
	bne.s	.dgb
	lea	bossbuf+SKK0,a0
	lea	bossbuf+SKK0M,a1
	moveq	#7,d2
	moveq	#32,d3
	move.w	E_X(a2),d0
	asr.w	#2,d0
	sub.w	#16,d0
	move.w	E_Y(a2),d1
	subq.w	#4,d1
	movem.l	d7/a2,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d7/a2
	bra	.next
.dgb:	moveq	#0,d1
	move.w	E_ANIM(a2),d1
	lsr.w	#2,d1
	and.w	#1,d1			; Ruhe / Glut flackert
	cmp.w	#8,E_TIMER(a2)
	bge.s	.gs1
	moveq	#2,d1			; kurz nach dem Schuss: Muendungsfeuer
.gs1:	cmp.w	#12,E_HP(a2)		; angeschlagen: Risse gluehen
	bgt.s	.gs2
	moveq	#3,d1
.gs2:	lsl.w	#3,d1
	lea	gungfx,a0
	move.l	4(a0,d1.w),a1
	move.l	(a0,d1.w),a0
	moveq	#5,d2			; 64 breit (+1 Wort Schieberand)
	moveq	#36,d3
	move.w	E_X(a2),d0
	asr.w	#2,d0
	move.w	E_Y(a2),d1
	sub.w	#12,d1
	movem.l	d7/a2,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d7/a2
	bra	.next
.dng:
	cmp.w	#5,E_TYPE(a2)
	bne.s	.dnorm
	moveq	#0,d1			; 0.80: 6 Laufbilder (soleil0815s 3. Lauf-Blatt), alle 5 Bilder weiter
	move.w	E_ANIM(a2),d1		; Laufbild (zaehlt nur beim Gehen)
	divu	#30,d1
	clr.w	d1
	swap	d1			; Rest 0..29
	divu	#5,d1			; 0..5
	cmp.w	#10,E_TIMER(a2)		; kurz nach dem Schuss: Feuerbild
	bge.s	.wk
	moveq	#6,d1
	movem.l	d1/d7/a2,-(sp)		; 0.128 (soleil0815: "der Schuss vom Zwischenboss ist vorn abgeschnitten"): das ganze
	lea	muztab,a0		; Muendungsfeuer vor dem Rohr (im Laeuferbild war es am Rand abgeschnitten)
	cmp.w	#5,E_TIMER(a2)
	blt.s	.wm
	addq.l	#8,a0
.wm:	move.l	4(a0),a1
	move.l	(a0),a0
	move.w	E_X(a2),d0
	asr.w	#2,d0
	sub.w	#25,d0
	move.w	E_Y(a2),d1
	addq.w	#8,d1
	moveq	#MUZ_WW,d2
	moveq	#MUZ_H,d3
	bsr	bob_add
	movem.l	(sp)+,d1/d7/a2
.wk:	move.w	d1,d0
	lsl.w	#3,d0
	lea	walkgfx,a0
	move.l	4(a0,d0.w),a1
	move.l	(a0,d0.w),a0
	moveq	#WALKER_WW,d2
	moveq	#WALKER_H,d3
	move.w	E_X(a2),d0
	asr.w	#2,d0
	move.w	E_Y(a2),d1
	movem.l	d7/a2,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d7/a2
	bra	.next
.dnorm:	move.w	E_TYPE(a2),d0
	move.w	E_ANIM(a2),d1
	lsr.w	#2,d1
	and.w	#3,d1			; Bild 0..3
	cmp.w	#6,d0
	bne.s	.dr0
	moveq	#0,d1			; Springer: Bild nach Zustand
	tst.w	E_BASEY(a2)
	beq.s	.dr1
	moveq	#1,d1
	bra.s	.dr1
.dr0:	cmp.w	#5,d0
	bne.s	.dr1
	moveq	#0,d1			; Geschuetz: Rueckstoss-Bild kurz nach dem Schuss
	cmp.w	#10,E_TIMER(a2)
	bge.s	.dr1
	moveq	#1,d1
.dr1:	subq.w	#1,d0
	lsl.w	#3,d0			; Typ*8
	tst.w	E_VX(a2)
	bmi.s	.wl
	addq.w	#4,d0
.wl:	add.w	d1,d0
	lsl.w	#3,d0
	lea	enemgfx,a0
	move.l	4(a0,d0.w),a1
	move.l	(a0,d0.w),a0
	bsr	esize
	moveq	#3,d2
	move.w	d5,d3
.put:	move.w	E_X(a2),d0
	asr.w	#2,d0
	move.w	E_Y(a2),d1
	movem.l	d7/a2,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d7/a2
.next:	dbf	d7,.e0
.done:	rts

	include	"enem106.s"		; 0.106: Gegnerverhalten Giesserei/Labor, Panzer, Raserei

;-----------------------------------------------------------------------------
; Gegner a2 schiesst auf den Helden (nur wenn sichtbar)
aim_shot:
	movem.l	d0-d7/a0-a1,-(sp)
	move.w	E_X(a2),d0
	asr.w	#2,d0
	add.w	#12,d0
	move.w	d0,d4
	sub.w	camx,d4
	bmi.s	.no
	cmp.w	#310,d4
	bgt.s	.no
	move.w	E_Y(a2),d1
	add.w	#12,d1
	move.w	E_TYPE(a2),d2		; jede Gegnerart hat ihre eigene Schussform
	and.w	#7,d2
	move.b	.ft(pc,d2.w),d2
	ext.w	d2
	move.w	d2,firetype
	bsr	aim_from
	cmp.w	#2,E_TYPE(a2)		; Androide: kleine Dreier-Salve (0.57)
	bne.s	.no
	subq.w	#7,d1
	move.w	d2,firetype
	bsr	aim_from
	add.w	#14,d1
	move.w	d2,firetype
	bsr	aim_from
.no:	movem.l	(sp)+,d0-d7/a0-a1
	rts
.ft:	dc.b	1,1,1,2,3,1,1,2		; -, Kaefer, Androide (Nadel), Drohne (Plasma), Schwarm, Geschuetz, Springer, Pfeil
; gezielter Schuss von d0/d1 (Pixel) auf den Helden
aim_from:
	movem.l	d0-d7/a0-a1,-(sp)
	move.l	hx,d2
	asr.l	#4,d2
	add.w	#22,d2
	sub.w	d0,d2			; dx Pixel
	move.l	hy,d3
	asr.l	#4,d3
	add.w	#24,d3
	sub.w	d1,d3			; dy Pixel
	move.w	d2,d4
	bpl.s	.a1
	neg.w	d4
.a1:	move.w	d3,d5
	bpl.s	.a2
	neg.w	d5
.a2:	cmp.w	d5,d4
	bge.s	.a3
	move.w	d5,d4
.a3:	cmp.w	#280,d4			; zu weit weg
	bgt.s	.no
	tst.w	d4
	beq.s	.no
	move.w	firetype,d5		; Tempo je Schussform
	and.w	#7,d5
	move.b	.sp(pc,d5.w),d5
	ext.w	d5
	add.w	diff,d5			; 0.130 (soleil0815: "gezielter schiessen"): Normal +1, Schwer +2 schneller
	tst.w	lmode			; (im Flug zielen sie wie bei R-Type auf die Stelle des Gleiters)
	bne.s	.nl
					; 0.129 (soleil0815: "die Intelligenz der Viecher - der Spieler soll wirklich gefordert
					; sein"): auf Normal halten die Schuetzen halb, auf Schwer ganz dorthin vor, wo der Held
	move.w	vx,d6			; hinlaeuft (Vorhalt = vx * Flugzeit; Flugzeit = Abstand * 8 / Tempo Bilder)
	muls.w	d4,d6
	move.w	d5,d7			; 0.130: Normal und Schwer halten voll vor (0.129: Normal halb)
	add.w	d7,d7
	divs.w	d7,d6
	cmp.w	#96,d6			; hoechstens 96 Pixel
	ble.s	.l1
	moveq	#96,d6
.l1:	cmp.w	#-96,d6
	bge.s	.l2
	moveq	#-96,d6
.l2:	add.w	d6,d2
	move.w	d2,d4			; Laenge neu (groesster Anteil)
	bpl.s	.l3
	neg.w	d4
.l3:	move.w	d3,d6
	bpl.s	.l4
	neg.w	d6
.l4:	cmp.w	d6,d4
	bge.s	.l5
	move.w	d6,d4
.l5:	tst.w	d4
	beq.s	.no
.nl:	muls.w	d5,d2
	divs.w	d4,d2
	muls.w	d5,d3
	divs.w	d4,d3
	subq.w	#8,d0
	subq.w	#8,d1
	bsr	spawn_fire
	bra.s	.no
.sp:	dc.b	6,6,7,9,5,5,6,6
.no:	movem.l	(sp)+,d0-d7/a0-a1
	rts

; alle paar Sekunden fliegt eine Welle von rechts herein
wave_spawner:
	tst.w	bstate
	bne	.no
	tst.w	lv_boss			; 0.89b/0.106: Schwaerme (Fledermaeuse) gibt es nur in der Hoehle - nicht in
	bne	.no			; Giesserei und Labor (soleil0815: "Fledermaeuse in der Giesserei")
	tst.w	lmode
	bne	.no
	ifd	STRESS2			; Leistungsprobe: alle 0,8 s ein Schwarm, ueberall
	addq.w	#1,wavet
	cmp.w	#40,wavet
	blt	.no
	clr.w	wavet
	bra.s	.go
	endif
	move.l	hy,d0
	asr.l	#4,d0
	cmp.w	#24*16,d0
	bgt	.no
	move.l	hx,d0
	asr.l	#4,d0
	cmp.w	#66*16,d0
	blt.s	.wok
	cmp.w	#204*16,d0
	blt	.no
.wok:
	addq.w	#1,wavet
	cmp.w	#230,wavet
	blt	.no
	; 0.89b (soleil0815: "bei Turrican sind Gegner tot, wenn sie tot sind"): ein Schwarm nur, wenn der Held
	; weiter vorgedrungen ist als beim letzten Schwarm - wer zuruecklaeuft oder stehen bleibt, bekommt keinen neuen
	move.l	hx,d0
	asr.l	#4,d0
	move.w	wavemaxx,d1
	add.w	#240,d1
	cmp.w	d1,d0
	blt	.no
	move.w	d0,wavemaxx
	clr.w	wavet
.go:
	move.w	rnd,d5
	mulu.w	#25173,d5
	add.w	#13849,d5
	move.w	d5,rnd
	lsr.w	#8,d5
	lsr.w	#1,d5
	and.w	#63,d5
	add.w	camy,d5
	add.w	#30,d5			; Flughoehe
	move.w	v_lh,d0
	sub.w	#40,d0
	cmp.w	d0,d5
	ble.s	.y
	move.w	d0,d5
.y:	moveq	#3,d6			; vier Drohnen
	moveq	#0,d7
.n:	lea	enemies,a0
	move.w	#NENEMY-1,d0
.f:	tst.w	E_ALIVE(a0)
	beq.s	.ok
	lea	ESIZE(a0),a0
	dbf	d0,.f
.no:	rts
.ok:	move.w	#4,E_TYPE(a0)
	move.w	camx,d0
	add.w	#330,d0
	add.w	d7,d0
	lsl.w	#2,d0
	move.w	d0,E_X(a0)
	move.w	d5,E_Y(a0)
	move.w	d5,E_BASEY(a0)
	move.w	d7,E_ANIM(a0)
	move.w	#-6,E_VX(a0)
	move.w	#1,E_HP(a0)
	move.w	#1,E_ALIVE(a0)
	clr.w	nearcnt			; 0.98: Nah-Liste neu bauen
	clr.w	E_FLASH(a0)
	clr.w	E_TIMER(a0)
	clr.w	E_ARMOR(a0)		; 0.106: alter Platz eines Panzerkriechers
	clr.w	E_GROUP(a0)
	add.w	#26,d7
	dbf	d6,.n
	rts

;-----------------------------------------------------------------------------
; Extras, die als Kacheln in der Landschaft liegen, einsammeln
pick_tiles:
	move.l	hx,d5
	asr.l	#4,d5
	move.l	hy,d6
	asr.l	#4,d6
	lea	pickpts,a3
	tst.w	lmode
	beq.s	.l
	lea	pickptf,a3
.l:	move.w	(a3)+,d0
	bmi.s	.out
	move.w	(a3)+,d1
	add.w	d5,d0
	add.w	d6,d1
	bsr	tileflags
	btst	#5,d3
	beq.s	.l
	lsr.w	#4,d0
	lsr.w	#4,d1
	move.w	d1,d2
	mulu.w	v_tw,d2
	add.w	d0,d2
	lea	fgmap,a0
	moveq	#0,d4
	move.b	(a0,d2.w),d4
	bsr	remove_tile
	lea	lv_picktiles,a0
	moveq	#1,d0
.f:	cmp.b	(a0)+,d4
	beq.s	.got
	addq.w	#1,d0
	cmp.w	#6,d0
	blt.s	.f
	bra.s	.l
.got:	bsr.s	pick_effect
	bra.s	.l
.out:	rts
pickpts:	dc.w	11,8,32,8,22,26,11,44,32,44,6,26,37,26,-1	; Sammelzone grosszuegiger als der Held
pickptf:	dc.w	10,14,26,11,41,21,26,31,9,26,-1	; etwas grosszuegiger
; Wirkung eines Extras: d0 = 1 Kristall, 2 Energie, 3 Leben, 4 Plasma, 5 Satellit, 6 Laser
pick_effect:
	cmp.w	#18,d0			; 0.164s (soleil0815: "aufladen an einer Station, weil man sich sonst aussperrt"):
	bne.s	.nst			; Aegis-Ladestation - fuellt Aegis ganz, wenn er nicht voll ist
	btst	#4,abil+1
	beq.s	.stx
	tst.w	shcd
	beq.s	.stx
	clr.w	shcd
	move.w	#50,stchg		; 1 s Aufladebild
	move.w	#1,huddirty
	move.w	#1,sndaegis
	moveq	#75,d1			; "AEGIS FULL!"
	bra	flash_msg
.stx:	rts
.nst:	cmp.w	#14,d0			; 0.125: Datentafel (14-16) - Text lesen (Tafel, Spiel haelt an)
	blt.s	.ntab
	sub.w	#14,d0
	move.w	level,d1
	mulu.w	#3,d1
	add.w	d1,d0
	add.w	#8,d0
	move.w	d0,panelreq
	move.w	#3,sndpick		; 0.149: eigener Ton (vorher wie ein Kristall)
	rts
.ntab:	move.w	#2,sndpick
	moveq	#0,d1			; Sprachausgabe je Extra
	move.b	.voice(pc,d0.w),d1
	move.w	d1,sndvoice
	cmp.w	#1,d0
	bne.s	.n1
	move.w	#1,sndpick
	addq.w	#1,crystals		; Kristalle zaehlen: Bonus am Levelende
	addq.w	#1,crysgot
	addq.w	#1,crystot		; 0.112 (soleil0815): alle 100 Kristalle (vorher 50) sofort ein Extraleben
	cmp.w	#100,crystot
	blt.s	.c50
	clr.w	crystot
	cmp.w	#MAXLIVES,lives
	bge.s	.c50
	addq.w	#1,lives
	move.w	#6,sndvoice		; "Extra life"
	moveq	#70,d1			; 0.112: "100 GEMS!" (0.109: 50) - man sieht, wofuer es das Leben gibt
	bsr	flash_msg
	move.w	#1,huddirty		; Leben geaendert: ganze Leiste
.c50:
	move.w	#1,crydirty		; 0.164n (soleil0815: "im letzten Abschnitt zuckt es"): ein Kristall zeichnete die ganze
					; Leiste neu - eine Kristallreihe kostete so Bild um Bild; jetzt nur die drei Ziffern
	moveq	#50,d0
	bra	add_score
.voice:	dc.b	0,0,5,6,1,7,2,14,3,13,4,15,12,0	; 0.101: Pod, Schild, Bombe, Raketen mit eigener Ansage (13 Zelle: nur Klang)
	even
.n1:	cmp.w	#13,d0			; 0.115: Aegis-Energiezelle - ein Drittel der Ladung
	bne.s	.n13
	sub.w	#SHIELDCD/3+1,shcd
	bpl.s	.c13
	clr.w	shcd
.c13:	move.w	#1,huddirty
	move.w	#1,sndaegis
	moveq	#72,d1			; "AEGIS CELL!"
	bra	flash_msg
.n13:	cmp.w	#2,d0
	bne.s	.n2
					; 0.130 (soleil0815: "weniger Geschenke"): Herz fuellt die Haelfte auf
	move.w	maxen,d2		; (0.164w: auf Schwer ebenso - vorher ein Drittel)
	lsr.w	#1,d2
	add.w	energy,d2
	cmp.w	maxen,d2
	ble.s	.hs2
	move.w	maxen,d2
.hs2:	move.w	d2,energy
	moveq	#10,d1
	bra	flash_msg
.n2:	cmp.w	#3,d0
	bne.s	.n3
	cmp.w	#MAXLIVES,lives
	bge.s	.lfull
	addq.w	#1,lives
	moveq	#11,d1
	bra	flash_msg
.lfull:	move.l	#5000,d0		; 0.131: alle Leben voll - es verschwindet nicht einfach, es gibt Punkte
	bra	add_score
.x:	rts
.n3:	cmp.w	#7,d0			; Pod-Kapsel: 1 = Pod da (Schild, Rammen), 2 = schiesst mit, 3 = Doppelschuss
	bne.s	.n3b
	cmp.w	#3,podlvl
	bge	.sc
	addq.w	#1,podlvl
	moveq	#30,d1
	cmp.w	#1,podlvl
	beq.s	.pm
	moveq	#31,d1
.pm:	bsr	flash_msg
	bra	.sc
.n3b:	cmp.w	#9,d0			; Schutzschild: 10 Sekunden immun gegen Gegner und Schuesse
	bne.s	.n3c
	move.w	#SHIELD_TIME,shieldt
	moveq	#32,d1
	bsr	flash_msg
	bra	.sc
.n3c:	cmp.w	#5,d0
	bne.s	.n4
	cmp.w	#MAXSAT,nsat
	bge.s	.sc
	addq.w	#1,nsat
	moveq	#12,d1
	bsr	flash_msg
	bra.s	.sc
.n4:	cmp.w	#11,d0			; B-Kasten = eine Bombe (0.89b: hoechstens 9)
	bne.s	.n4w
	cmp.w	#MAXBOMB,bombs
	bge.s	.bmx
	addq.w	#1,bombs
	move.w	#1,huddirty
.bmx:	moveq	#45,d1			; "BOMB +1"
	bsr	flash_msg
	bra	.sc
.n4w:	subq.w	#4,d0			; 0 Plasma, 1 Laser, 2 Welle, 3 Abprall, 4 Lenkraketen (0.62)
	lsr.w	#1,d0
	moveq	#13,d1
	add.w	d0,d1
	cmp.w	#4,d0
	bne.s	.nm4
	moveq	#42,d1			; "MISSILES!"
.nm4:
	move.w	d0,-(sp)
	bsr	flash_msg
	move.w	(sp)+,d0
	cmp.w	wtype,d0
	beq.s	.up
	tst.w	d0			; 0.125 (soleil0815: "von Rebound auf die miese Grundwaffe - das ist Beschiss"): die
	beq.s	.up			; P-Kapsel (Grundwaffe) verstaerkt die Waffe, die man hat, statt sie zu tauschen
	move.w	d0,wtype		; andere Waffe: umschalten (die Stufe bleibt)
	bra.s	.sc
.up:	cmp.w	#3,weaplvl		; gleiche Waffe: verstaerken
	bge.s	.sc
	addq.w	#1,weaplvl
.sc:	move.l	#500,d0
	bra	add_score

;-----------------------------------------------------------------------------
; Laser: Strahl sofort bis zur naechsten Wand, trifft alles auf seiner Linie
fire_laser:
	movem.l	d0-d7/a0-a2,-(sp)
	move.l	hx,d4
	asr.l	#4,d4
	move.l	hy,d5
	asr.l	#4,d5
	add.w	#MUZZLE_Y,d5
	tst.w	ducking
	beq.s	.nd
	addq.w	#DUCK_DY,d5
.nd:	moveq	#16,d6
	tst.w	facing
	beq.s	.r
	neg.w	d6
	subq.w	#6,d4
	bra.s	.go
.r:	add.w	#42,d4
.go:	moveq	#0,d7			; Laenge in Kacheln
	move.w	d4,d0			; 0.164l (soleil0815: "direkt vor der rissigen Wand passiert nichts, weiter weg geht es"):
	move.w	d5,d1			; erst an der Muendung selbst pruefen - vorher begann der Strahl 16 Pixel davor zu
	bsr	bullet_tile2		; pruefen, eine Wand direkt vor dem Helden lag in der Luecke und blieb heil
	bne.s	.end
.st:	addq.w	#1,d7
	move.w	d7,d0
	muls.w	d6,d0
	add.w	d4,d0
	move.w	d5,d1
	movem.w	d0-d1,-(sp)
	bsr	bullet_tile2		; Wand? (Kisten und Kristallwaende brechen dabei)
	movem.w	(sp)+,d0-d1
	bne.s	.end
	sub.w	camx,d0
	bmi.s	.end
	cmp.w	#318,d0
	bgt.s	.end
	cmp.w	#20,d7
	blt.s	.st
.end:	move.w	d7,d0
	lsl.w	#4,d0			; Laenge in Pixeln
	move.w	d4,d1
	tst.w	facing
	beq.s	.x0
	sub.w	d0,d1
.x0:	move.w	d1,beamx
	add.w	d0,d1
	move.w	d1,beamx2
	move.w	weaplvl,d0		; Dicke 3, 5, 7
	add.w	d0,d0
	addq.w	#1,d0
	move.w	d0,beamh
	lsr.w	#1,d0
	move.w	d5,d1
	sub.w	d0,d1
	move.w	d1,beamy
	addq.w	#1,d7
	move.w	#8,beamt
	move.w	facing,beamdir
	lea	actlist,a1		; Schaden an allen Gegnern auf der Linie
	move.w	nact,d7
	beq.s	.boss
	subq.w	#1,d7
.e:	move.l	(a1)+,a2
	tst.w	E_ALIVE(a2)
	beq.s	.n
	move.w	E_X(a2),d2
	asr.w	#2,d2
	cmp.w	beamx2,d2
	bgt.s	.n
	add.w	#32,d2
	cmp.w	beamx,d2
	blt.s	.n
	move.w	weaplvl,d6		; Trefferband so breit wie der Feuerstoss
	lsl.w	#2,d6
	addq.w	#6,d6
	move.w	E_Y(a2),d3
	sub.w	d6,d3
	cmp.w	d5,d3
	bgt.s	.n
	add.w	#30,d3
	add.w	d6,d3
	add.w	d6,d3
	cmp.w	d5,d3
	blt.s	.n
	move.w	#6,E_FLASH(a2)
	move.w	#1,sndhit
	move.w	weaplvl,d0		; 0.125: doppelt (Stufe 1..3 -> 4, 6, 8) - der Laser schiesst seltener
	addq.w	#1,d0
	add.w	d0,d0
	sub.w	d0,E_HP(a2)
	bgt.s	.n
	bsr	enemy_killed
.n:	dbf	d7,.e
.boss:	cmp.w	#1,bstate
	bne.s	.out
	move.w	bx,d2
	addq.w	#8,d2
	cmp.w	beamx2,d2
	bgt.s	.out
	add.w	bw,d2
	cmp.w	beamx,d2
	blt.s	.out
	move.w	by,d2
	addq.w	#8,d2
	cmp.w	d2,d5
	blt.s	.out
	add.w	bh,d2
	cmp.w	d2,d5
	bgt.s	.out
	moveq	#1,d0		; Laser: am Panzer 1, ins offene Maul 2 x (Stufe+1) (0.125, vorher 3)
	tst.w	bopen
	beq.s	.lb
	move.w	weaplvl,d0
	addq.w	#1,d0
	add.w	d0,d0
	move.w	#4,bflash
	exg	d0,d4			; 0.150: Laser ist die Schwaeche von Aal, Erzfresser und Riesenroboter
	bsr	boss_weak
	exg	d0,d4
.lb:	tst.w	addsup			; 1.0: solange die Helfer leben, kein Schaden am Boss
	beq.s	.lb1
	moveq	#0,d0
.lb1:	sub.w	d0,bhp
	bgt.s	.out
	move.w	#2,bstate
	move.w	#1,sndbdie
	clr.w	btimer
.out:	movem.l	(sp)+,d0-d7/a0-a2
	rts

; Strahl zeichnen, solange er nachleuchtet
draw_beam:
	tst.w	beamt
	beq	.out
	subq.w	#1,beamt
	; Der Treffer wirkt sofort; gezeichnet wird ein breiter Feuerstoss, der von der Muendung zum Ziel jagt.
	move.w	beamx2,d4
	sub.w	beamx,d4
	sub.w	#64,d4			; Flugstrecke
	bpl.s	.tr
	moveq	#0,d4
.tr:	moveq	#8,d0
	sub.w	beamt,d0		; 1..8
	mulu.w	d4,d0
	lsr.l	#3,d0
	moveq	#20,d3
	lea	lasRg20,a0
	lea	lasRm20,a1
	cmp.w	#5,beamh
	blt.s	.h
	moveq	#28,d3
	lea	lasRg28,a0
	lea	lasRm28,a1
	cmp.w	#7,beamh
	blt.s	.h
	moveq	#36,d3
	lea	lasRg36,a0
	lea	lasRm36,a1
.h:	tst.w	beamdir
	bne.s	.left
	add.w	beamx,d0
	bra.s	.px
.left:	move.w	d3,d1			; gespiegelte Grafik liegt direkt dahinter
	mulu.w	#5*2*4,d1
	add.l	d1,a0
	add.l	d1,a0
	add.l	d1,a1
	add.l	d1,a1
	neg.w	d0
	add.w	beamx2,d0
	sub.w	#64,d0
.px:	move.w	beamh,d1		; Mitte des Stosses auf die Mitte des Treffers
	lsr.w	#1,d1
	add.w	beamy,d1
	move.w	d3,d2
	lsr.w	#1,d2
	sub.w	d2,d1
	moveq	#5,d2
	bsr	bob_add
.out:	rts

; Boss in den unsichtbaren Puffer kopieren. Seine Grafik hat einen leeren Rand in
; Bewegungsrichtung und ueberschreibt so ihr altes Bild selbst - das spart zwei von drei Blits.
; 0.164o: feste (ruhende) Roboterarme dieses Puffers loeschen (Rechteck 4 Worte x 92 Zeilen; Hintergrund ist 0)
rb_armclr:
	movem.l	d0-d2/a0,-(sp)
	lea	rbarml,a0
	tst.w	bufidx
	beq.s	.b0
	addq.l	#8,a0
.b0:	moveq	#1,d2
.l:	move.l	(a0),d1
	beq.s	.n
	clr.l	(a0)
	bsr	waitblit
	move.l	#$01000000,BLTCON0(a6)
	move.w	#RBW-RBARMWW*2,BLTDMOD(a6)
	move.l	d1,BLTDPT(a6)
	move.w	#(92*4)<<6!RBARMWW,BLTSIZE(a6)
	add.l	#92*RBARMWW,bbcost
	bsr	.tiles			; 0.164w (soleil0815: "beim Endboss fehlt rechts ein Stueck Wand"): der Arm stand vor der
.n:	addq.l	#4,a0			; Arenawand - das Loeschen nahm die Wandkacheln mit. Kacheln darunter neu zeichnen.
	dbf	d2,.l
	movem.l	(sp)+,d0-d2/a0
	rts
; Kacheln unter dem Armrechteck (a0 -> Eintrag in rbarml, Lage in rbarmxy) aus der Karte neu zeichnen
.tiles:	movem.l	d0-d6/a0-a1,-(sp)
	move.l	a0,d0
	sub.l	#rbarml,d0
	lea	rbarmxy,a1
	add.l	d0,a1
	move.w	(a1),d4			; x
	move.w	2(a1),d5		; y
	asr.w	#4,d4			; erste Spalte
	move.w	d5,d6
	add.w	#91,d6
	asr.w	#4,d5			; erste Zeile
	asr.w	#4,d6			; letzte Zeile
	move.l	backbuf,a1
.tr:	move.w	d5,d1
	bmi.s	.tn
	cmp.w	v_th,d1
	bhs.s	.tn
	moveq	#RBARMWW-1,d3
	move.w	d4,d0
.tc:	tst.w	d0
	bmi.s	.tx
	cmp.w	v_tw,d0
	bhs.s	.tx
	move.w	d1,d2
	mulu.w	v_tw,d2
	lea	fgmap,a0
	add.l	d2,a0
	tst.b	(a0,d0.w)
	beq.s	.tx
	bsr	redraw_tile
.tx:	addq.w	#1,d0
	dbf	d3,.tc
.tn:	addq.w	#1,d5
	cmp.w	d6,d5
	ble.s	.tr
	movem.l	(sp)+,d0-d6/a0-a1
	rts
; 0.164o: nach dem Koerper die festen Arme hineinzeichnen (Cookie-Cut wie ein Bob - nur, wenn boss_blit neu zeichnete)
rb_armdraw:
	tst.w	rbnew
	beq	.x
	clr.w	rbnew
	movem.l	d0-d7/a0-a2,-(sp)
	lea	rbarml,a2
	tst.w	bufidx
	beq.s	.b0
	addq.l	#8,a2
.b0:	move.w	rbbake,d7
	btst	#0,d7			; links
	beq.s	.nl
	move.w	bx,d0
	sub.w	#26,d0
	lea	bossbuf+RBARM0,a0
	lea	bossbuf+RBARM0M,a1
	btst	#2,d7
	beq.s	.l0
	lea	bossbuf+RBARM3,a0
	lea	bossbuf+RBARM3M,a1
.l0:	bsr.s	.one
.nl:	addq.l	#4,a2
	btst	#1,d7			; rechts
	beq.s	.nr
	move.w	bx,d0
	add.w	#74,d0
	lea	bossbuf+RBARM4,a0
	lea	bossbuf+RBARM4M,a1
	bsr.s	.one
.nr:	movem.l	(sp)+,d0-d7/a0-a2
.x:	rts
.one:	move.w	by,d1
	add.w	#22,d1
	move.l	a1,-(sp)		; 0.164w: Lage merken (rb_armclr zeichnet die Kacheln darunter neu)
	move.l	a2,d2
	sub.l	#rbarml,d2
	lea	rbarmxy,a1
	add.l	d2,a1
	move.w	d0,(a1)
	move.w	d1,2(a1)
	move.l	(sp)+,a1
	mulu.w	#STRIDE,d1
	move.w	d0,d2
	lsr.w	#4,d2
	add.w	d2,d2
	ext.l	d2
	add.l	d2,d1
	add.l	backbuf,d1
	move.l	d1,(a2)
	and.w	#15,d0
	ror.w	#4,d0
	move.w	d0,d2
	or.w	#$0fca,d2
	bsr	waitblit
	move.w	d2,BLTCON0(a6)
	move.w	d0,BLTCON1(a6)
	move.l	#-1,BLTAFWM(a6)
	clr.w	BLTAMOD(a6)
	clr.w	BLTBMOD(a6)
	move.w	#RBW-RBARMWW*2,BLTCMOD(a6)
	move.w	#RBW-RBARMWW*2,BLTDMOD(a6)
	move.l	a1,BLTAPT(a6)
	move.l	a0,BLTBPT(a6)
	move.l	d1,BLTCPT(a6)
	move.l	d1,BLTDPT(a6)
	move.w	#(92*4)<<6!RBARMWW,BLTSIZE(a6)
	add.l	#92*RBARMWW*6,bbcost
	rts

boss_blit:
	ifd	PLOST
	clr.w	bbdone
	endif
	clr.l	bbcost			; 0.148: Blitter-Arbeit dieses Bildes in Takten (fuer bob_split)
	tst.w	bjclr			; 0.125: Bosssprung - die ganze Sprungsaeule im Puffer leeren (beide Puffer)
	beq.s	.njc
	subq.w	#1,bjclr
	clr.l	bosslast+16		; 1.0 (soleil0815: "der erste Boss verschwindet, wenn er hochspringt"): Saeule
	clr.l	bosslast+24		; geleert - danach wieder zeichnen (seit jeder Puffer sein altes Bild wiederfindet,
					; hielt er den Boss sonst fuer schon gezeichnet)
	move.w	bossy0,d1
	sub.w	#BJUMPH+8,d1
	mulu.w	#STRIDE,d1
	move.w	bossdx,d0
	asr.w	#4,d0
	add.w	d0,d0
	ext.l	d0
	add.l	d0,d1
	add.l	backbuf,d1
	bsr	waitblit
	move.l	#$01000000,BLTCON0(a6)
	move.l	d1,BLTDPT(a6)
	move.w	bossww,d2
	move.w	#RBW,d0
	sub.w	d2,d0
	sub.w	d2,d0
	move.w	d0,BLTDMOD(a6)
	move.w	bossh,d0
	add.w	#BJUMPH+8,d0
	move.w	d0,d3			; 0.148: Loeschen 1 Takt je Wort
	mulu.w	d2,d3
	add.l	d3,bbcost
	lsl.w	#2+6,d0
	or.w	d2,d0
	move.w	d0,BLTSIZE(a6)
.njc:	tst.w	bossclr
	beq.s	.nc
	subq.w	#1,bossclr
	; 0.149 (soleil0815: "nach dem Sieg bleiben Reste stehen und flackern", NEXUS HEART gruener Streifen, Aal): jeder
	; Puffer loescht genau dort, wo ER den Boss zuletzt gezeichnet hat - bewegte sich der Boss, stand das Bild in
	; den beiden Puffern versetzt, und das Loeschen an der aktuellen Stelle liess einen Rand nur in einem Puffer.
	lea	bosslast,a0
	move.l	backbuf,d0
	cmp.l	(a0),d0
	beq.s	.cs
	addq.l	#8,a0
	cmp.l	(a0),d0
	bne.s	.cn
.cs:	move.l	4(a0),d1
	beq.s	.cn
	bsr	.oldh			; 0.164o: mit der Hoehe, die DORT gezeichnet wurde (Aal: sonst bis in den Boden)
	bsr	waitblit
	move.l	#$01000000,BLTCON0(a6)
	move.l	d1,BLTDPT(a6)
	bsr	.osize
.cn:	cmp.w	#6,lv_boss		; 0.164o: feste Arme mit weg
	bne.s	.cn6
	bsr	rb_armclr
.cn6:	clr.l	bosslast+16		; 0.140: geloescht - danach wieder zeichnen
	clr.l	bosslast+24
	bsr	.addr			; und die aktuelle Stelle
	bsr	waitblit
	move.l	#$01000000,BLTCON0(a6)
	bra	.go
.nc:	tst.w	bforce			; 0.114: Aal schnellt/sinkt/taucht auf - ganzen Arenastreifen loeschen
	beq.s	.nbf
	cmp.w	#3,lv_boss		; 0.164o: der Aal loescht jetzt genau sein altes Bild (Merker unten) - der Streifen
	beq.s	.nbf			; ueber die ganze Arena kostete jedes Mal bis zu 6 Bilder unter Volllast
	clr.l	bosslast+16		; 0.140: Streifen geloescht - neu zeichnen
	clr.l	bosslast+24
	bsr	.band
.nbf:	tst.w	bossdraw
	beq	.out
	bsr	.addr			; d1 = Ziel im unsichtbaren Puffer
	lea	bosslast,a0		; je Puffer: wo stand der Boss zuletzt?
	move.l	backbuf,d0
	cmp.l	(a0),d0
	beq.s	.slot
	addq.l	#8,a0
	cmp.l	(a0),d0
	beq.s	.slot
					; 0.164o: beim Roboter und Aal in einen FREIEN Platz (vorher landete jeder neue Puffer im
					; zweiten Platz, die Puffer verdraengten sich, der Koerper wurde jedes Bild neu kopiert).
					; 1.0 (soleil0815: Reste von Skorpion und Leviathan): fuer ALLE Bosse - sonst fand kein
					; Puffer sein altes Bild wieder, und alles ausserhalb des leeren Randes blieb stehen
.frs:
	lea	bosslast,a0		; Nur beim Roboter: die anderen Bosse verlassen sich darauf (der Aal sinkt in den Boden -
	tst.l	(a0)			; mit Merker loeschte das Wegwischen des alten Bildes den Boden, soleil0815s Foto)
	beq.s	.fre
	addq.l	#8,a0
.fre:	move.l	d0,(a0)			; neuer Puffer: nichts zu loeschen
	ifd	ROWDBG
	add.l	#10000,score
	endif
	move.l	d1,4(a0)
	moveq	#0,d2
	bra.s	.newg
.slot:	move.l	4(a0),d2		; Abstand zum alten Bild
	move.l	d1,4(a0)
	sub.l	d1,d2
	bne.s	.newg
	; 0.140 (soleil0815: "der Endboss ruckelt stark"): steht der Boss an derselben Stelle mit demselben Bild, liegt
	; er schon im Puffer (die Bobs darueber stellen ihren Hintergrund samt Boss wieder her) - nicht neu blitten.
	; Der Riesenroboter (112 x 144, ohne Maske) stand fast immer still und kostete jedes Doppelbild einen vollen Blit.
	move.l	bossgfx,d3
	cmp.l	16(a0),d3
	bne.s	.newg
	move.w	bossdx,d3
	and.w	#15,d3
	cmp.w	22(a0),d3
	bne.s	.newg
	move.w	rbbake,d3		; 0.164o: feste Arme des Roboters gleich?
	cmp.w	20(a0),d3
	beq	.out
.newg:	move.l	bossgfx,16(a0)		; 0.140: was jetzt in diesem Puffer steht
	move.w	bossdx,d3
	and.w	#15,d3
	move.w	d3,22(a0)
	bsr	.oldh			; 0.164o: alte Hoehe dieses Puffers (fuer .clr), dann die neue merken
	move.w	bossh,(a1)
	move.w	rbbake,20(a0)
	cmp.w	#6,lv_boss		; 0.164o: alte feste Arme dieses Puffers loeschen, danach Koerper und Arme neu
	bne.s	.nrb
	bsr	rb_armclr
	move.w	#1,rbnew
.nrb:
	tst.l	d2
	beq.s	.draw
	move.l	d2,d3			; waagerecht um ein Wort: der leere Rand reicht
	bpl.s	.p
	neg.l	d3
.p:	cmp.w	#3,lv_boss		; 0.149 (soleil0815: "Aal - Clipping bei Bewegungen"): gespiegelt liegt sein leerer
	beq.s	.clr			; Rand auf der anderen Seite - bei jeder Bewegung erst das alte Bild loeschen
	cmp.w	#5,lv_boss		; 0.144: das fliegende Herz hat links keinen leeren Rand - bei jedem Wortwechsel
	bne.s	.p5			; erst das alte Bild loeschen
	cmp.l	#2,d3
	ble.s	.clr
.p5:	cmp.l	#2,d3
	bgt.s	.p6
	ifnd	NOCOL
	bsr	.col
	endif			; 1.0 (soleil0815: "ein Stueck vom Boss bleibt im Bild haengen"): beim Schritt um ein
	bra	.draw			; Wort deckte das neue Bild die alte Randspalte nicht - sie blieb in diesem Puffer stehen
.p6:
	divs.w	#STRIDE,d3		; senkrecht bis 8 Zeilen: der Rand reicht auch
	swap	d3
	tst.w	d3
	bne.s	.clr
	swap	d3
	cmp.w	#8,d3
	bgt.s	.clr
	bsr	.row			; 1.0 (soleil0815, Leviathan: Streifen ueber und unter dem Boss): der leere Rand reichte
	bra	.draw			; nicht immer - den freigewordenen Streifen des alten Bildes immer loeschen
.clr:	add.l	d1,d2			; Kamera hat sich bewegt: altes Bild erst loeschen
	ifd	ROWDBG
	add.l	#100,score
	endif
	bsr	waitblit
	move.l	#$01000000,BLTCON0(a6)
	move.l	d2,BLTDPT(a6)
	bsr	.osize
	move.w	bossww,d3		; 0.148: Loeschen 1 Takt je Wort
	mulu.w	bossh,d3
	add.l	d3,bbcost
.draw:	bsr	waitblit
	ifd	PLOST
	move.w	#1,bbdone
	endif
	move.w	bossdx,d0
	and.w	#15,d0
	ror.w	#4,d0
	or.w	#$09f0,d0
	move.w	d0,BLTCON0(a6)
	clr.w	BLTCON1(a6)
	move.l	#-1,BLTAFWM(a6)
	clr.w	BLTAMOD(a6)
	cmp.w	#5,lv_boss		; 0.144: Herz/Roboter - letztes Wort ohne Quelle (leer), Quelle ein Wort zurueck je Zeile
	blo.s	.dra
	clr.w	BLTAFWM+2(a6)		; BLTALWM
	move.w	#-2,BLTAMOD(a6)
.dra:	move.l	bossgfx,BLTAPT(a6)
	move.w	bossww,d3		; 0.148: Kopieren 2 Takte je Wort
	mulu.w	bossh,d3
	add.l	d3,d3
	add.l	d3,bbcost
.go:	move.l	d1,BLTDPT(a6)
	bsr.s	.size
	; 0.164w (soleil0815: "beim Boss fehlt rechts ein Stueck Wand - bei jedem Boss"): der Boss wird ohne Maske kopiert,
	; sein leerer Rand (und das Loeschen des alten Bildes) nahm Wand- und Bodenkacheln mit. Danach alle Kacheln im
	; Rechteck (ein Rand von einer Kachel mehr) aus der Karte neu zeichnen - Wand und Boden stehen wieder da.
	movem.l	d4-d7,-(sp)
	move.w	bossdx,d4
	asr.w	#4,d4
	move.w	d4,d5
	add.w	bossww,d5
	subq.w	#1,d4
	move.w	bossdy,d6
	asr.w	#4,d6
	subq.w	#1,d6
	move.w	bossh,d7
	cmp.w	bossoh,d7
	bge.s	.gh
	move.w	bossoh,d7
.gh:	add.w	bossdy,d7
	asr.w	#4,d7
	addq.w	#1,d7
	bsr	btile_fix
	movem.l	(sp)+,d4-d7
	rts
.band:	move.w	bossy0,d2		; 0.114: Streifen Arenabreite x Bosshoehe (Aal-Vorstoss, Abtauchen)
	subq.w	#8,d2
	mulu.w	#STRIDE,d2
	move.w	v_ax,d0
	sub.w	#16,d0
	asr.w	#4,d0
	add.w	d0,d0
	ext.l	d0
	add.l	d0,d2
	add.l	backbuf,d2
	bsr	waitblit
	move.l	#$01000000,BLTCON0(a6)
	move.l	d2,BLTDPT(a6)
	move.w	#RBW-44,BLTDMOD(a6)
	move.w	#(104*4)<<6!22,BLTSIZE(a6)
	add.l	#22*104,bbcost		; 0.148
	movem.l	d4-d7,-(sp)		; 0.164w: Wand und Boden im Streifen wieder herstellen
	move.w	v_ax,d4
	sub.w	#16,d4
	asr.w	#4,d4
	move.w	d4,d5
	add.w	#21,d5
	move.w	bossy0,d6
	subq.w	#8,d6
	move.w	d6,d7
	add.w	#103,d7
	asr.w	#4,d6
	asr.w	#4,d7
	bsr	btile_fix
	movem.l	(sp)+,d4-d7
	rts
.addr:	move.w	bossdy,d1
	mulu.w	#STRIDE,d1
	move.w	bossdx,d0
	asr.w	#4,d0
	add.w	d0,d0
	ext.l	d0
	add.l	d0,d1
	add.l	backbuf,d1
	rts
.size:	move.w	bossww,d2
	move.w	#RBW,d0
	sub.w	d2,d0
	sub.w	d2,d0
	move.w	d0,BLTDMOD(a6)
	move.w	bossh,d0
	lsl.w	#2+6,d0
	or.w	d2,d0
	move.w	d0,BLTSIZE(a6)
.out:	rts
; 1.0: Boss um ein Wort versetzt (d1 = neue Stelle, d2 = alt - neu = +-2): die Wortspalte des alten Bildes loeschen,
; die das neue nicht mehr ueberdeckt (nach links gerueckt: alte rechte Spalte, nach rechts: alte linke)
.col:	movem.l	d0-d3,-(sp)
	add.l	d1,d2			; alte Stelle
	cmp.l	d1,d2
	blt.s	.cl1
	move.w	bossww,d0
	subq.w	#1,d0
	add.w	d0,d0
	ext.l	d0
	add.l	d0,d2
.cl1:	bsr	waitblit	; bossoh = alte Hoehe (schon von .oldh)
	move.l	#$01000000,BLTCON0(a6)
	move.l	#-1,BLTAFWM(a6)
	move.l	d2,BLTDPT(a6)
	move.w	#RBW-2,BLTDMOD(a6)
	move.w	bossoh,d0
	move.w	d0,d3
	ext.l	d3
	add.l	d3,bbcost
	lsl.w	#2+6,d0
	or.w	#1,d0
	move.w	d0,BLTSIZE(a6)
	movem.l	(sp)+,d0-d3
	rts
; 1.0: Boss senkrecht versetzt (d1 = neue Stelle, d2 = alt - neu = Zeilen * STRIDE): die Zeilen des alten Bildes
; loeschen, die das neue nicht ueberdeckt (nach unten gerueckt: oben, nach oben: unten bis zum alten Bildende)
.row:	movem.l	d0-d4,-(sp)
	move.l	d2,d0
	divs.w	#STRIDE,d0		; Zeilen (+ = alt tiefer)
	bmi.s	.rw1
	move.w	bossh,d4		; nach oben: ab neuem Bildende
	move.w	d4,d3
	mulu.w	#STRIDE,d3
	add.l	d1,d3			; Ziel
	add.w	bossoh,d0
	sub.w	d4,d0			; Zeilen = Versatz + alte Hoehe - neue Hoehe
	bra.s	.rw2
.rw1:	neg.w	d0			; nach unten: oben an der alten Stelle, so viele Zeilen wie versetzt
	move.l	d1,d3
	add.l	d2,d3
.rw2:	ifd	ROWDBG
	addq.l	#1,score
	move.w	#1,scoredirty
	endif
	tst.w	d0
	ble.s	.rw3
	bsr	waitblit
	move.l	#$01000000,BLTCON0(a6)
	move.l	#-1,BLTAFWM(a6)
	move.l	d3,BLTDPT(a6)
	move.w	bossww,d4
	move.w	#RBW,d2
	sub.w	d4,d2
	sub.w	d4,d2
	move.w	d2,BLTDMOD(a6)
	move.w	d0,d2
	mulu.w	d4,d2
	ext.l	d2
	add.l	d2,bbcost
	lsl.w	#2+6,d0
	or.w	d4,d0
	move.w	d0,BLTSIZE(a6)
.rw3:	movem.l	(sp)+,d0-d4
	rts
; 0.164o: a0 = Platz in bosslast -> a1 = seine gemerkte Hoehe, bossoh = deren Wert (0: noch keine -> bossh)
.oldh:	move.l	a0,d3
	sub.l	#bosslast,d3
	lsr.w	#2,d3			; Platz 0 -> 0, Platz 1 (8) -> 2
	lea	bosslh,a1
	add.w	d3,a1
	move.w	(a1),d3
	bne.s	.oh1
	move.w	bossh,d3
.oh1:	move.w	d3,bossoh
	rts
.osize:	move.w	bossww,d2		; wie .size, aber mit der alten Hoehe
	move.w	#RBW,d0
	sub.w	d2,d0
	sub.w	d2,d0
	move.w	d0,BLTDMOD(a6)
	move.w	bossoh,d0
	lsl.w	#2+6,d0
	or.w	d2,d0
	move.w	d0,BLTSIZE(a6)
	rts

; 0.164w: Kacheln (Spalten d4..d5, Zeilen d6..d7) aus der Karte in den unsichtbaren Puffer neu zeichnen, soweit
; sie nicht leer sind - nur im sichtbaren Bild (der Puffer haelt nur das Fenster). Aendert keine Register.
btile_fix:
	movem.l	d0-d7/a0-a1,-(sp)
	move.w	camx,d0
	asr.w	#4,d0
	cmp.w	d0,d4
	bge.s	.c0
	move.w	d0,d4
.c0:	add.w	#20,d0
	cmp.w	d0,d5
	ble.s	.c1
	move.w	d0,d5
.c1:	move.w	camy,d0
	asr.w	#4,d0
	cmp.w	d0,d6
	bge.s	.r0
	move.w	d0,d6
.r0:	move.w	camy,d0
	add.w	#GH-1,d0
	asr.w	#4,d0
	cmp.w	d0,d7
	ble.s	.r1
	move.w	d0,d7
.r1:	tst.w	d4
	bpl.s	.r2
	moveq	#0,d4
.r2:	cmp.w	v_tw,d5
	blt.s	.r3
	move.w	v_tw,d5
	subq.w	#1,d5
.r3:	tst.w	d6
	bpl.s	.r4
	moveq	#0,d6
.r4:	cmp.w	v_th,d7
	blt.s	.r5
	move.w	v_th,d7
	subq.w	#1,d7
.r5:	move.l	backbuf,a1
	move.w	d6,d1
.ly:	cmp.w	d7,d1
	bgt.s	.x
	move.w	d1,d2
	mulu.w	v_tw,d2
	lea	fgmap,a0
	add.l	d2,a0
	move.w	d4,d0
.lx:	cmp.w	d5,d0
	bgt.s	.ny
	tst.b	(a0,d0.w)
	beq.s	.nx
	bsr	redraw_tile
.nx:	addq.w	#1,d0
	bra.s	.lx
.ny:	addq.w	#1,d1
	bra.s	.ly
.x:	movem.l	(sp)+,d0-d7/a0-a1
	rts

;-----------------------------------------------------------------------------
; Bosskampf beginnt: Energie nach Schwierigkeit
boss_begin:
	clr.w	bjph			; 0.125: Bosssprung zuruecksetzen
	clr.w	sstkt			; 0.140: erster grosser Schild-Angriff nach 14 s
	clr.w	sstkk
	bsr	bfx_set			; 0.140: eigene Geschosse des Bosses
	clr.w	bjoff
	clr.w	bcorner
	move.w	#400,bjcool
	bsr	aal_reset		; 0.114
	bsr	boss_turninit		; 0.89: Blickrichtung zuruecksetzen, Spiegeltabelle
	clr.w	pullt
	clr.w	armt
	move.w	#160,armcur
	move.w	#1,sndroar		; Auftritt: tiefes Gebruell
	move.w	#20,shake
	clr.w	btimer
	clr.w	bwhite
	clr.w	bphase2
	lea	warns,a0
	moveq	#3*NWARN-1,d0
.cw:	clr.w	(a0)+
	dbf	d0,.cw
	clr.w	overdrv
	clr.w	bopen
	clr.w	qn			; 0.159: Beben-Luecken von vorn (jeder Kampf gleich)
	clr.w	bmsghold
	clr.w	qdustt
	move.w	#2,qgap
	move.l	lv_cyc0,lv_cyc
	move.w	#-1,bvx
	tst.w	lmode
	beq.s	.bb
	move.w	v_ay,by
	add.w	#GH+8,by
.bb:	cmp.w	#6,lv_boss		; 0.132: Roboter gleich an seinem Platz (ohne Maske gezeichnet)
	bne.s	.bb6
	move.w	v_ax,bx
	add.w	#176,bx
	move.w	bossy0,by
	subq.w	#2,by
	move.w	bx,rbax
	sub.w	#26,rbax
	clr.w	rbarmt
	move.w	bx,rbbx			; 0.157: rechter Arm
	add.w	#74,rbbx
	clr.w	rbside
	bra.s	.bb5
.bb6:	cmp.w	#5,lv_boss		; 0.131: Nexus Heart gleich an seinem Platz an der Wand (ohne Maske gezeichnet -
	bne.s	.bb5			; ein Sprung liesse das alte Bild stehen)
	move.w	v_ax,bx
	add.w	#288-128,bx		; 0.140: gleiche Stelle wie in update_boss (sonst blieb ein Rest des ersten Bilds stehen)
	move.w	bossy0,by
	sub.w	#22,by
.bb5:
	move.w	diff,d0
	add.w	d0,d0
	lea	difftab+12-2,a0
	move.w	(a0,d0.w),bhp
	cmp.w	#4,lv_boss		; 0.164i (soleil0815: "der Erzfresser ist der einfachste Boss - ein paar Mal ins Maul
	bne.s	.bh5			; schiessen und er ist tot, der Leviathan davor braucht deutlich laenger"): statt
	move.w	bhp,d0			; drei Viertel jetzt die doppelte Energie - der Laser trifft ihn doppelt, mit dem
	add.w	d0,bhp			; Laser dauert er also so lange wie der Leviathan ohne Schwachstellen-Waffe
	bra.s	.bh4
.bh5:	cmp.w	#5,lv_boss		; Nexus Heart (Vorboss am Ende von 7-1) haelt ein Viertel weniger aus
	bne.s	.bh4
.bh3:
	move.w	bhp,d0
	lsr.w	#2,d0
	sub.w	d0,bhp
.bh4:
	ifd	QUICKBOSS
	move.w	#6,bhp
	endif
	ifd	ODTEST
	move.w	#40,bhp
	endif
	ifd	BOSSLOW			; Testfassung (0.135): Boss mit 2 Treffern besiegt (Guru-Tafel pruefen)
	move.w	#2,bhp
	endif
	move.w	bhp,bhpmax
	ifd	PH2TEST			; Testfassung (0.157): Boss gleich in Phase 2 (55 %)
	move.w	bhp,d0
	mulu.w	#55,d0
	divu.w	#100,d0
	move.w	d0,bhp
	endif
	moveq	#0,d0			; 0.106: je offenem Fenster hoechstens ein Neuntel - 3 Durchgaenge des Musters
	move.w	bhp,d0			; 0.130 (soleil0815: "Bosse in Ratzefatze weg"): Normal ein Zwoelftel (4 Durchgaenge),
	move.w	diff,d1			; Schwer ein Fuenfzehntel (5 Durchgaenge) - der Kampf dauert wirklich laenger
	add.w	d1,d1
	move.w	.wdv-2(pc,d1.w),d1
	add.w	d1,d0
	subq.w	#1,d0
	divu.w	d1,d0
	move.w	d0,bwincap
	bra.s	.wdd
.wdv:	dc.w	8,10			; 1.0.1: Anteil je Fenster wie vorher (Energie zwei Drittel), also ein Drittel weniger Fenster
.wdd:
	clr.w	bwinhit
	clr.w	armph
	clr.w	bback			; 0.164x
	clr.w	bhopreq
	clr.w	bwalkt
	clr.w	qn
	move.w	#-1,bslast
	move.w	#-1,bspos
	clr.w	bbusy
	clr.w	bflyt
	clr.w	bwaitamb
	rts

;-----------------------------------------------------------------------------
; Satelliten: kreisen um den Helden, fangen Schuesse ab, beschaedigen Gegner
update_sats:
	tst.w	lmode			; Satelliten gibt es nur im Fluglevel
	beq	.out
	cmp.w	#4,gstate		; 0.115: waehrend der Gleiter zerplatzt nicht in der Luft haengen lassen
	beq	.out
	move.w	nsat,d7
	beq	.out
	subq.w	#1,d7		; 0.115 (soleil0815, wie R-Type): Satelliten kreisen nicht mehr, sie sitzen fest ueber
	lea	satpos,a3		; und unter dem Gleiter (3. und 4. weiter vorn) und wippen nur leicht
	moveq	#0,d6
.s:	move.l	hx,d0
	asr.l	#4,d0
	add.w	.sxy(pc,d6.w),d0
	move.l	hy,d3
	asr.l	#4,d3
	add.w	.sxy+2(pc,d6.w),d3
	move.w	frame,d1		; wippen: 1 Pixel, jeder Satellit versetzt
	add.w	d6,d1
	add.w	d6,d1
	btst	#4,d1
	beq.s	.sw
	addq.w	#1,d3
.sw:	movem.l	d0-d2/d6/a0,-(sp)	; 0.132 (soleil0815: "in engen Stellen unfair"): steckt der Satellit im Fels, rueckt er
	moveq	#5,d6			; in 4-Pixel-Schritten an den Gleiter heran (nie in der Wand, nie halb verdeckt)
.tk:	move.w	2(sp),d0
	addq.w	#8,d0
	move.w	d3,d1
	addq.w	#8,d1
	movem.l	d3,-(sp)
	bsr	solid
	movem.l	(sp)+,d3
	beq.s	.tk2
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#14,d1
	cmp.w	d1,d3
	blt.s	.tkd
	subq.w	#4,d3
	bra.s	.tk1
.tkd:	addq.w	#4,d3
.tk1:	dbf	d6,.tk
.tk2:	movem.l	(sp)+,d0-d2/d6/a0
	bra.s	.sp
.sxy:	dc.w	16,-12, 16,40, 16,-27, 16,55	; 0.121 (soleil0815: "drangeklatscht"): sauber uebereinander mit Abstand zum Rumpf (y 12-28), wie die Bits bei R-Type
.sp:	move.w	camy,d1			; 0.121: weiter aussen - am Bildrand im Bild halten (nie halb ueber den Rand)
	cmp.w	d1,d3
	bge.s	.sp1
	move.w	d1,d3
.sp1:	add.w	#GH-16,d1
	cmp.w	d1,d3
	ble.s	.sp2
	move.w	d1,d3
.sp2:	move.w	d0,(a3)+
	move.w	d3,(a3)+
	movem.l	d6-d7/a3,-(sp)
	lea	fires,a0		; gegnerische Schuesse abfangen
	moveq	#NFIRE-1,d4
.f:	tst.w	8(a0)
	beq.s	.fn
	move.w	(a0),d1
	asr.w	#2,d1
	sub.w	d0,d1
	cmp.w	#-14,d1			; 0.132: Schild etwas breiter (R-Type: die Bits fangen viel ab)
	blt.s	.fn
	cmp.w	#14,d1
	bgt.s	.fn
	move.w	2(a0),d1
	asr.w	#2,d1
	sub.w	d3,d1
	cmp.w	#-14,d1
	blt.s	.fn
	cmp.w	#14,d1
	bgt.s	.fn
	clr.w	8(a0)
.fn:	lea	10(a0),a0
	dbf	d4,.f
	move.w	rnd,d1			; Gegner beschaedigen (0.132: alle 4 Bilder - Rammschild statt Dauerfeuer)
	and.w	#3,d1
	bne.s	.nd
	movem.l	d0/d3,-(sp)
	move.w	d3,d1
	addq.w	#8,d0
	addq.w	#8,d1
	bsr	bullet_hit
	movem.l	(sp)+,d0/d3
.nd:	move.w	d3,d1
	lea	bobgfx+SAT_0_D,a0
	lea	bobgfx+SAT_0_M,a1
	move.w	frame,d2		; 0.121: das Auge pulsiert (jeder Satellit versetzt)
	add.w	d6,d2
	add.w	d6,d2
	btst	#3,d2
	beq.s	.nf
	lea	bobgfx+SAT_1_D,a0
	lea	bobgfx+SAT_1_M,a1
.nf:
	moveq	#SAT_WW,d2
	moveq	#SAT_H,d3
	bsr	bob_add
	movem.l	(sp)+,d6-d7/a3
	addq.w	#4,d6
	dbf	d7,.s
.out:	rts

;-----------------------------------------------------------------------------
; Level 'level' laden: Karten, Kacheln, Palette, Copperliste, Tabellen
load_level:
	bsr	atmo_stop		; 0.126: keine Levelgeraeusche, waehrend ihr Puffer neu geladen wird
	clr.w	atmook
	clr.w	tcrate			; 0.125: Tal - nach dem Absturz ist die Ausruestung weg (sie liegt in der Kiste)
	cmp.w	#6,level		; 0.129 (soleil0815: "wir muessen das so machen wie bei R-Type - der faengt mit einem
	bne.s	.nf6			; kleinen Schuss an"): der Gleiter startet mit dem Grundschuss; die Laufwaffe wird
	tst.w	flysaved		; einmal gemerkt (sie liegt spaeter im Tal in der Waffenkiste)
	bne.s	.nf5
	move.w	#1,flysaved
	move.w	wtype,runwt
	move.w	weaplvl,runwl
.nf5:	clr.w	wtype
	move.w	#1,weaplvl
	ifd	FLYWT			; 0.131 Leistungsprobe: Flugwaffe FLYWT auf voller Stufe
	move.w	#FLYWT,wtype
	move.w	#3,weaplvl
	endif
.nf6:	cmp.w	#8,level
	bne.s	.nt8
	tst.w	talsaved		; 0.126: nur beim ersten Betreten (nach Continue im Tal nicht: dort waere schon
	bne.s	.nt8			; die Tal-Ausruestung "die alte" - und die Kugel ginge verloren)
	move.w	#1,talsaved
	move.w	abil,talabil
	move.w	wtype,talwt
	move.w	weaplvl,talwl
	tst.w	flysaved		; 0.129: in die Kiste kommt die Laufwaffe (nicht die Flugwaffe)
	beq.s	.nt7
	move.w	runwt,talwt
	move.w	runwl,talwl
.nt7:
	move.w	#$10,abil		; 0.140 (soleil0815): der Absturz zerstoert alles - nur der Notschild des Anzugs bleibt
	clr.w	shcd			; (laedt sich im Tal mit der Zeit wieder auf, mv.s)
.nt8:	cmp.w	#9,level
	bne.s	.nt9
	move.w	#1,tcrate
.nt9:
	movem.l	d0-d7/a0-a4,-(sp)
	bsr	waitvbl
	move.w	#$01a0,DMACON(a6)	; Bild aus, solange umgeladen wird
	lea	leveltab,a0
	move.w	level,d0
	lsl.w	#2,d0
	move.l	(a0,d0.w),a4
	move.w	(a4)+,lmode
	move.w	#1,huddirty		; 0.91: HUD neu (die Kettenblitz-Anzeige haengt von lmode ab)
	clr.w	xrayt			; 0.97: Roentgenbild aus, Farben kommen frisch aus der Levelpalette
	clr.w	xraycur
	move.w	(a4)+,lv_startx
	move.w	(a4)+,lv_starty
	move.w	(a4)+,lv_camy
	move.w	(a4)+,lv_msg
	move.w	(a4)+,lv_song
	move.w	(a4)+,d0		; 0 Skorpion, 1 Leviathan, 2 Schmelzkoloss, 3 Aal, 4 Erzfresser
	move.w	d0,lv_noboss		; 0.102: Bit 8 = Abschnitt ohne Boss (am Ende ein Ausgang)
	clr.w	liftx			; 0.127: Aufzug erst, wenn er im Bild war (deco.s)
	and.w	#$100,lv_noboss
	and.w	#$ff,d0
	move.w	d0,lv_boss
	move.w	(a4)+,lv_ncrys		; Kristalle im Level (fuer den Perfekt-Bonus)
	move.w	(a4)+,d0		; 0.59: Kartengroesse dieses Levels
	move.w	d0,v_tw
	lsl.w	#4,d0
	move.w	d0,v_lw
	sub.w	#320,d0
	move.w	d0,v_lwm
	move.w	d0,v_ax
	move.w	(a4)+,d0
	move.w	d0,v_th
	lsl.w	#4,d0
	move.w	d0,v_lh
	sub.w	#GH,d0
	move.w	d0,v_lhm
	move.w	(a4)+,d0
	move.w	d0,v_bgwt
	add.w	d0,d0
	move.w	d0,v_bgw2
	move.w	(a4)+,v_bght
	move.w	(a4)+,v_ay
	move.w	(a4)+,v_flyfree
	clr.w	crystals
	clr.w	crysgot
	clr.w	tallydone
	ifd	TALLYTEST
	move.w	#30,crystals
	move.w	#30,crysgot
	move.w	#30,lv_ncrys
	endif
	lea	lv_picktiles,a0
	move.l	(a4)+,(a0)+
	move.w	(a4)+,(a0)+
	move.l	(a4)+,lv_spawn
	move.l	(a4)+,lv_pick
	move.l	(a4)+,lv_cyc
	move.l	lv_cyc,lv_cyc0
	move.l	(a4)+,lv_zone
	move.l	(a4)+,lv_fire
	move.l	(a4)+,lv_event
	move.l	(a4)+,lv_gate		; 0.93: Kapseln und Sperren
	move.l	(a4)+,lv_deco		; 0.94: Stimmungs-Deko
	bsr	mv_level
	clr.w	zonep
	clr.w	pbs			; 0.127
	clr.w	looktm			; 0.128
	move.w	#-1,ovrt0		; 0.140: Geschosse wieder wie gewohnt (Boss/Zwischenboss setzen sie)
	move.w	#-1,ovrt1
	clr.w	crtime
	clr.w	trkt
	clr.w	charge
	clr.w	podside
	clr.w	shieldt
	clr.w	aegist
	clr.w	arccool			; 0.91: Kettenblitz bereit (vorher zufaelliger Wert moeglich - Anzeige blieb dunkel)
	clr.w	arct
	clr.w	arcn
	move.w	#1,arclatch		; gedrueckt gehaltene Taste loest nicht gleich aus
	ifd	PODTEST
	move.w	#3,podlvl
	move.w	#SHIELD_TIME,shieldt
	endif
	ifd	TESTSHLD		; 0.164o Volllast-Test: Pod voll ausgebaut, Schild die ganze Zeit an
	move.w	#3,podlvl
	move.w	#30000,shieldt
	endif
	lea	debris,a0		; alte Splitter weg
	moveq	#NDEB*10/2-1,d0
.dcl:	clr.w	(a0)+
	dbf	d0,.dcl
	lea	bco,a0			; 0.91: fliegende Boss-Bruchstuecke weg
	moveq	#NBCH*16/2-1,d0
.bcl:	clr.w	(a0)+
	dbf	d0,.bcl
	bsr	mus_quiet
	move.l	a4,a0			; Dateiname
	bsr	level_read		; Karte, Kacheln, Copperliste, Palette, Bossgrafik von Diskette/Festplatte
	DBGSTOP	1
	move.w	#1,atmook		; 0.87: Geraeusche dieses Levels sind geladen
	clr.w	bface			; 0.89: Bossgrafik frisch geladen - schaut nach links
	lea	bossdefs,a0		; Bossdaten fuer dieses Level: Zeiger in den geladenen Puffer
	move.w	lv_boss,d0
	mulu.w	#36,d0
	add.l	d0,a0
	lea	bossdef,a1
	moveq	#5,d1
.bp:	move.l	(a0)+,d0
	add.l	#bossbuf,d0
	move.l	d0,(a1)+
	dbf	d1,.bp
	moveq	#5,d1
.bw:	move.w	(a0)+,(a1)+
	dbf	d1,.bw
	movem.l	a0-a1,-(sp)		; 0.91: Bruchstuecke dieses Bosses (liegen hinter seiner Grafik im Puffer)
	lea	bosschunks,a0
	move.w	lv_boss,d0
	mulu.w	#2+NBCH*12,d0
	add.l	d0,a0
	move.w	(a0)+,bchn
	clr.w	bchmir
	lea	bchtab,a1
	moveq	#NBCH-1,d1
.bct:	move.l	(a0)+,d0
	add.l	#bossbuf,d0
	move.l	d0,(a1)+
	move.l	(a0)+,(a1)+
	move.l	(a0)+,(a1)+
	dbf	d1,.bct
	movem.l	(sp)+,a0-a1
	move.w	#24*16,d0		; 0.89: Fuesse jedes Bosses auf dem Arenaboden (Zeile 24) - der Schmelzkoloss
	sub.w	bossdef+26,d0		; ist 16 Pixel hoeher als der Skorpion und stand sonst eine Stufe zu tief
	move.w	d0,bossy0
	lea	bscripts,a0
	move.w	lv_boss,d0
	mulu.w	#6,d0
	add.l	d0,a0
	move.w	(a0)+,(a1)+
	move.l	(a0)+,(a1)+
	lea	CUSTOM,a6
	move.l	#palbuf,lv_pal
	bsr	load_palette
	DBGSTOP	2
	bsr	patch_static
	bsr	fade_save		; 0.87: weich einblenden (Palette + Copperfarben)
	moveq	#0,d0
	bsr	fade_apply
	clr.w	lvfadein
	clr.w	zdark			; 0.99
	clr.w	musfade
	bsr	init_buffers
	DBGSTOP	3
	DBGSTOP	4
	move.w	lv_song,d0
	bsr	mus_setsong
	ifd	CD32
	bsr	cd_level		; 0.160: Stueck des Abschnitts von der CD
	endif
	DBGSTOP	5
	cmp.w	#MAXBOMB,bombs		; 0.81: je Stage eine Bombe dazu (0.89b: hoechstens 9)
	bge.s	.bfull
	addq.w	#1,bombs
.bfull:
	clr.w	formcnt			; Formations-Belohnungen beginnen mit einem Satelliten
	clr.w	orefc			; 0.131: Ore Belt - Formationen fuer Extraleben
	clr.w	ore1up
	clr.w	gnum			; 0.115
	; 0.69: Fluglevel beginnen ohne Satellit - Pod und Satellit kommen aus den Belohnungen
.nsat:
	move.w	#1,huddirty
	move.l	#copper,COP1LC(a6)
	move.l	#copper,curcop		; 0.160: aktive Copperliste (CD32: cd_poll zeigt sie dem System)
	move.w	d0,COPJMP1(a6)
	move.w	#$81a0,DMACON(a6)
	bsr	tal_load		; 0.126: Raetsel des Tals
	movem.l	(sp)+,d0-d7/a0-a4
	rts

;-----------------------------------------------------------------------------
; Bombe: alles Sichtbare zerstoeren
smart_bomb:
	tst.w	bombwave		; laeuft noch?
	bne.s	.busy
	move.l	hx,d0			; Mittelpunkt: der Held - die Welle geht nach allen Seiten
	asr.l	#4,d0
	add.w	#8,d0
	move.w	d0,bombx
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#8,d1
	move.w	d1,bomby
	movem.l	d0-d7/a0-a3,-(sp)	; Kisten und Kristallwaende im Umkreis brechen auf
	moveq	#-5,d6
.bx:	moveq	#-4,d5
.by:	move.w	bombx,d0
	add.w	#8,d0
	move.w	d6,d2
	lsl.w	#4,d2
	add.w	d2,d0
	move.w	bomby,d1
	add.w	#16,d1
	move.w	d5,d2
	lsl.w	#4,d2
	add.w	d2,d1
	tst.w	d0
	bmi.s	.nb
	tst.w	d1
	bmi.s	.nb
	movem.w	d5-d6,-(sp)
	bsr	tileflags
	btst	#2,d3
	beq.s	.nb2
	movem.w	(sp),d5-d6
	move.w	bombx,d0
	add.w	#8,d0
	move.w	d6,d2
	lsl.w	#4,d2
	add.w	d2,d0
	move.w	bomby,d1
	add.w	#16,d1
	move.w	d5,d2
	lsl.w	#4,d2
	add.w	d2,d1
	bsr	bullet_tile
.nb2:	movem.w	(sp)+,d5-d6
.nb:	addq.w	#1,d5
	cmp.w	#4,d5
	ble.s	.by
	addq.w	#1,d6
	cmp.w	#5,d6
	ble.s	.bx
	movem.l	(sp)+,d0-d7/a0-a3
	bra.s	bomb_detonate
.busy:	rts

; Superwaffe: alle Gegner im Bild vernichten, Schuesse loeschen, Boss treffen; Welle um bombx/bomby
bomb_detonate:
	move.w	#18,bombwave
	move.w	#8,flashcnt		; Paletten-Blitz
	move.w	#1,sndchg		; dazu der Strahlschlag auf der zweiten Stimme
	movem.l	d0-d7/a0-a2,-(sp)
	lea	enemies,a2
	move.w	#NENEMY-1,d7
.e:	tst.w	E_ALIVE(a2)
	beq.s	.n
	move.w	E_X(a2),d0
	asr.w	#2,d0
	sub.w	camx,d0
	cmp.w	#-24,d0
	blt.s	.n
	cmp.w	#320,d0
	bgt.s	.n
	move.w	E_Y(a2),d1
	sub.w	camy,d1
	cmp.w	#-32,d1
	blt.s	.n
	cmp.w	#GH,d1
	bgt.s	.n
	move.w	E_X(a2),d4		; 0.125 (soleil0815: "Gegner hinter einer Wand explodieren - unrealistisch, zu
	asr.w	#2,d4			; einfach"): nur wer frei in Sicht ist, wird getroffen
	add.w	#12,d4
	move.w	E_Y(a2),d5
	add.w	#12,d5
	bsr	bomb_los
	bne.s	.n
	bsr	enemy_killed
.n:	lea	ESIZE(a2),a2
	dbf	d7,.e
	lea	fires,a0
	moveq	#NFIRE-1,d0
.f:	clr.w	8(a0)
	lea	10(a0),a0
	dbf	d0,.f
	cmp.w	#1,bstate
	bne.s	.nb
	tst.w	addsup			; 1.0: die Bombe raeumt die Helfer ab - der Boss selbst bleibt diesmal heil
	bne.s	.nb
	move.w	#8,bflash
	move.w	bhpmax,d0		; 0.81 (soleil0815): Bombe nimmt dem Boss hoechstens ein Zehntel
	ext.l	d0
	divu	#10,d0
	sub.w	d0,bhp
	bgt.s	.nb
	move.w	#1,bhp
.nb:	move.w	#34,shake
	move.w	#300,boomper		; tiefer, schwerer Schlag
	move.w	#1,boomstate
	cmp.w	#40,invuln
	bge.s	.x
	move.w	#40,invuln
.x:	movem.l	(sp)+,d0-d7/a0-a2
	rts

; 0.125: Sichtlinie von der Bombe (Heldenmitte) zum Punkt d4/d5 (Pixel) - Z=1 frei, Z=0 Wand dazwischen.
; 32 Schritte, je Schritt tileflags (feste Kachel = Wand). Erhaelt alle Register ausser d6.
bomb_los:
	movem.l	d0-d3/d7/a0,-(sp)
	moveq	#1,d7
.l:	move.w	d4,d0
	sub.w	bombx,d0
	sub.w	#16,d0
	muls.w	d7,d0
	asr.l	#5,d0
	add.w	bombx,d0
	add.w	#16,d0
	move.w	d5,d1
	sub.w	bomby,d1
	sub.w	#20,d1
	muls.w	d7,d1
	asr.l	#5,d1
	add.w	bomby,d1
	add.w	#20,d1
	bsr	tileflags
	btst	#0,d3
	bne.s	.blk
	addq.w	#1,d7
	cmp.w	#32,d7
	blt.s	.l
	moveq	#0,d6
	bra.s	.x
.blk:	moveq	#1,d6
.x:	movem.l	(sp)+,d0-d3/d7/a0
	tst.w	d6
	rts

; 0.86: Extra d2 an Spalte d0, Zeile d1 erscheinen lassen (geheimer Raum). Erhaelt d0-d2.
spawn_pick:
	movem.l	d0-d3/a0,-(sp)
	lea	picks,a0
	moveq	#NPICK-1,d3
.f:	tst.w	6(a0)
	beq.s	.ok
	addq.l	#8,a0
	dbf	d3,.f
	bra.s	.x
.ok:	move.w	d2,(a0)
	lsl.w	#4,d0
	move.w	d0,2(a0)
	lsl.w	#4,d1
	move.w	d1,4(a0)
	move.w	#1,6(a0)
.x:	movem.l	(sp)+,d0-d3/a0
	rts

; Bonuskiste zerstoert: d0 = Spalte, d1 = Zeile -> Extra erscheint
drop_bonus:
	movem.l	d0-d3/a0,-(sp)
	lea	picks,a0
	moveq	#NPICK-1,d2
.f:	tst.w	6(a0)
	beq.s	.ok
	addq.l	#8,a0
	dbf	d2,.f
	bra.s	.x
.ok:	moveq	#11,d2			; 0.81: Kiste kurz vor der Boss-Arena gibt immer eine Bombe
	move.w	v_tw,d3			; 0.104: am Ende des Abschnitts (die Abschnitte sind kuerzer als 410 Spalten)
	sub.w	#50,d3
	tst.w	lv_noboss
	bne.s	.ok2			; Abschnitt ohne Boss: keine Bombe
	cmp.w	d3,d0
	bge.s	.t
.ok2:
	move.w	rnd,d3			; 0.72 (soleil0815): jede Kiste enthaelt etwas Brauchbares (kein Kristall)
	mulu.w	#25173,d3
	add.w	#13849,d3
	move.w	d3,rnd
	lsr.w	#8,d3
	and.w	#7,d3
	move.b	.btab(pc,d3.w),d2
	ext.w	d2
	bra.s	.t
.btab:	dc.b	4,10,8,6,12,1,9,1		; P(ower), R(ebound), W(elle), L(aser), M(Raketen), Kristall, Schild, Kristall
					; 0.104 (soleil0815: knapper): keine Herzen und Bomben mehr aus Kisten (Bombe nur vor der Arena)
.t:	cmp.w	#12,d2			; 0.103 Fortschritt (soleil0815): nur Waffen, die der Abschnitt schon kennt -
	bhi.s	.t0			; sonst Waffenkraft (P)
	move.b	.wmin(pc,d2.w),d3
	ext.w	d3
	cmp.w	level,d3
	ble.s	.t0
	moveq	#4,d2
	bra.s	.t0
.wmin:	dc.b	0,0,0,0,0,0,2,0,5,0,1,0,4,0	; Typ 6 Laser ab 2-1, 8 Welle ab 3-2, 10 Rebound ab 1-2, 12 Raketen ab 3-1
	even
.t0:	cmp.w	#11,d2			; 0.89 (soleil0815: "wir finden welche, damit wir beim Boss gut ausgeruestet sind"):
	bne.s	.t1			; Bombe, solange nicht alle 3 Plaetze voll sind - sonst ein Herz
	cmp.w	#MAXBOMB,bombs
	blt.s	.t2
	moveq	#2,d2
.t1:	cmp.w	#2,d2			; 0.97 (soleil0815): kein Herz bei voller Energie - dann lieber eine Bombe
	bne.s	.t2			; (oder, wenn die Plaetze voll sind, Waffenkraft)
	move.w	maxen,d3		; 0.125: Hoechstenergie veraenderlich
	cmp.w	energy,d3
	bgt.s	.t2
	moveq	#11,d2
	cmp.w	#MAXBOMB,bombs
	blt.s	.t2
	moveq	#4,d2
.t2:	btst	#4,abil+1		; 0.115: Aegis nicht voll - jede zweite Kiste enthaelt eine Energiezelle
	beq.s	.t3
	tst.w	shcd
	beq.s	.t3
	btst	#0,rnd+1
	beq.s	.t3
	moveq	#13,d2
.t3:	cmp.w	#1,d2			; 0.149: im Tal ohne Waffe weder Waffen (4/6/8/10/12) noch Bomben (11) - dann ein Kristall
	beq.s	.t4
	cmp.w	#2,d2
	beq.s	.t4
	cmp.w	#9,d2
	beq.s	.t4
	cmp.w	#13,d2
	beq.s	.t4
	move.w	d0,-(sp)
	bsr	tal_noweap
	movem.w	(sp)+,d0		; movem laesst die Flags stehen
	beq.s	.t4
	moveq	#1,d2
.t4:	move.w	d2,(a0)
	lsl.w	#4,d0
	move.w	d0,2(a0)
	lsl.w	#4,d1
	move.w	d1,4(a0)
	move.w	#1,6(a0)
.x:	movem.l	(sp)+,d0-d3/a0
	rts

;-----------------------------------------------------------------------------
update_picks:
	tst.w	stchg
	beq.s	.sc0
	subq.w	#1,stchg
.sc0:	lea	picks,a2
	moveq	#NPICK-1,d7
.p:	tst.w	6(a2)
	beq	.n
	move.w	2(a2),d0		; ausserhalb des Bildes: nichts tun
	sub.w	camx,d0
	cmp.w	#-16,d0
	blt	.n
	cmp.w	#320,d0
	bgt	.n
	cmp.w	#17,(a2)		; 0.125: Waffenkiste - nicht aufsammeln, eigenes Bild
	beq	.crate
	movem.l	d7,-(sp)
	bsr	herobox
	move.w	2(a2),d0
	move.w	4(a2),d1
	move.w	d0,d2
	add.w	#15,d2
	move.w	d1,d3
	add.w	#15,d3
	cmp.w	#18,(a2)		; 0.164s: Ladestation 32 x 32 - ganze Flaeche beruehrt
	bne.s	.ob
	add.w	#16,d2
	add.w	#16,d3
.ob:	bsr	overlap
	movem.l	(sp)+,d7
	beq.s	.nov
	cmp.w	#18,(a2)		; 0.164s: Aegis-Ladestation bleibt stehen wie die Tafeln
	beq.s	.stn
	cmp.w	#14,(a2)		; 0.129 (soleil0815: "Tafeln bleiben, damit man nochmal gucken kann"): Datentafel
	blt.s	.ntb			; bleibt liegen - neu lesen erst, wenn man sie verlassen und wieder beruehrt hat
	cmp.w	#16,(a2)
	bgt.s	.ntb
.stn:	cmp.w	#2,6(a2)
	beq.s	.draw
	move.w	#2,6(a2)
	bra.s	.tbe
.nov:	cmp.w	#2,6(a2)
	bne.s	.draw
	move.w	#1,6(a2)
	bra.s	.draw
.ntb:	clr.w	6(a2)
.tbe:	move.w	(a2),d0
	movem.l	d7/a2,-(sp)
	bsr	pick_effect
	movem.l	(sp)+,d7/a2
	cmp.w	#1,(a2)			; 0.104: Kristall aus einer Kiste zaehlt nicht zu "gefunden" (Extraleben)
	bne.s	.n
	subq.w	#1,crysgot
	bra.s	.n
.draw:	cmp.w	#18,(a2)		; 0.164s: Ladestation (32 x 32, steht, schwebt nicht, kein Funkeln)
	beq	.stat
	move.w	(a2),d0
	subq.w	#1,d0
	lsl.w	#3,d0
	lea	pickgfx,a0
	move.l	4(a0,d0.w),a1
	move.l	(a0,d0.w),a0
	cmp.w	#13,(a2)		; 0.115: Energiezelle pulsiert (Kern hell / ruhig)
	bne.s	.dc0
	btst	#3,frame+1
	beq.s	.dc0
	lea	bobgfx+ACELL_1_D,a0
	lea	bobgfx+ACELL_1_M,a1
.dc0:	cmp.w	#14,(a2)		; 0.125: Datentafel - Bildschirm flackert
	blt.s	.dc1
	cmp.w	#16,(a2)
	bgt.s	.dc1
	btst	#4,frame+1
	beq.s	.dc1
	lea	bobgfx+TABLET_1_D,a0
	lea	bobgfx+TABLET_1_M,a1
.dc1:
	move.w	2(a2),d0
	move.w	4(a2),d1
	move.w	rnd,d2			; leichtes Schweben
	lsr.w	#3,d2
	and.w	#3,d2
	cmp.w	#2,d2
	ble.s	.c2
	moveq	#1,d2
.c2:	sub.w	d2,d1
	moveq	#CRYSTAL_WW,d2
	moveq	#CRYSTAL_H,d3
	movem.l	d1/d7/a2,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d1/d7/a2
	; 0.73: Extras funkeln - ein Stern blitzt an der Ecke auf (jedes Extra zu einer anderen Zeit)
	move.w	frame,d2
	move.w	d7,d3
	mulu.w	#11,d3
	add.w	d3,d2
	and.w	#63,d2
	cmp.w	#16,d2
	bge.s	.n
	lsr.w	#2,d2			; Bild 0..3
	lea	.gl(pc),a0
	move.l	4(a0,d2.w*8),a1
	move.l	(a0,d2.w*8),a0
	move.w	2(a2),d0
	add.w	#7,d0
	subq.w	#7,d1
	moveq	#GLINT_WW,d2
	moveq	#GLINT_H,d3
	movem.l	d7/a2,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d7/a2
.n:	addq.l	#8,a2
	dbf	d7,.p
	rts
.crate:	cmp.w	#1,tcrate		; erstes Mal nah (220 Pixel): Tafel "CHAIN LIGHTNING - BLAST OPEN YOUR WEAPON CRATE"
	bne.s	.cr1
	move.l	hx,d0
	asr.l	#4,d0
	sub.w	2(a2),d0
	bpl.s	.cr0
	neg.w	d0
.cr0:	cmp.w	#220,d0
	bgt.s	.cr1
	move.w	#2,tcrate
	move.w	#8+9*3+2,panelreq
.cr1:	bsr	tal_allopen		; 0.129 (soleil0815: "die Kiste geht auf, sobald die Runen richtig sitzen - dann einfach
	bne.s	.cr3			; anfassen"; vorher brauchte sie den Kettenblitz, den man schon verbraucht haben konnte)
	movem.l	d7,-(sp)
	bsr	herobox
	move.w	2(a2),d0
	move.w	4(a2),d1
	move.w	d0,d2
	add.w	#31,d2
	move.w	d1,d3
	add.w	#31,d3
	bsr	overlap
	movem.l	(sp)+,d7
	beq.s	.cr3
	clr.w	6(a2)			; Kiste springt auf
	move.w	2(a2),d0
	move.w	4(a2),d1
	subq.w	#4,d1
	movem.l	d7/a2,-(sp)
	bsr	spawn_expl
	bsr	crate_open
	movem.l	(sp)+,d7/a2
	bra	.n
.cr3:	lea	bobgfx+WCRATE_0_D,a0	; blinkt (gut sichtbar)
	lea	bobgfx+WCRATE_0_M,a1
	btst	#3,frame+1
	beq.s	.cr2
	lea	bobgfx+WCRATE_1_D,a0
	lea	bobgfx+WCRATE_1_M,a1
.cr2:	move.w	2(a2),d0
	move.w	4(a2),d1
	moveq	#WCRATE_WW,d2
	moveq	#WCRATE_H,d3
	movem.l	d7/a2,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d7/a2
	bra.s	.n
.stat:	move.w	frame,d0		; Kern pulsiert 0-1-2-3-2-1 (je 6 Bilder); beim Aufladen Bild 4/5 im Wechsel
	and.l	#$ffff,d0
	divu.w	#36,d0
	swap	d0
	and.l	#$ffff,d0
	divu.w	#6,d0
	move.b	.stp(pc,d0.w),d0
	ext.w	d0
	tst.w	stchg
	beq.s	.st1
	moveq	#4,d0
	btst	#2,frame+1
	beq.s	.st1
	moveq	#5,d0
.st1:	lea	.stg(pc),a0
	move.l	4(a0,d0.w*8),a1
	move.l	(a0,d0.w*8),a0
	move.w	2(a2),d0
	move.w	4(a2),d1
	moveq	#ASTAT_WW,d2
	moveq	#ASTAT_H,d3
	movem.l	d7/a2,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d7/a2
	bra	.n
.stp:	dc.b	0,1,2,3,2,1
.stg:	dc.l	bobgfx+ASTAT_0_D,bobgfx+ASTAT_0_M,bobgfx+ASTAT_1_D,bobgfx+ASTAT_1_M
	dc.l	bobgfx+ASTAT_2_D,bobgfx+ASTAT_2_M,bobgfx+ASTAT_3_D,bobgfx+ASTAT_3_M
	dc.l	bobgfx+ASTAT_4_D,bobgfx+ASTAT_4_M,bobgfx+ASTAT_5_D,bobgfx+ASTAT_5_M
.gl:	dc.l	bobgfx+GLINT_0_D,bobgfx+GLINT_0_M,bobgfx+GLINT_1_D,bobgfx+GLINT_1_M
	dc.l	bobgfx+GLINT_2_D,bobgfx+GLINT_2_M,bobgfx+GLINT_3_D,bobgfx+GLINT_3_M
pickgfx:
	dc.l	bobgfx+CRYSTAL_0_D,bobgfx+CRYSTAL_0_M,bobgfx+HEART_0_D,bobgfx+HEART_0_M
	dc.l	bobgfx+ONEUP_0_D,bobgfx+ONEUP_0_M,bobgfx+WEAPON_0_D,bobgfx+WEAPON_0_M
	dc.l	bobgfx+SATCAP_0_D,bobgfx+SATCAP_0_M,bobgfx+LASCAP_0_D,bobgfx+LASCAP_0_M
	dc.l	bobgfx+PODCAP_0_D,bobgfx+PODCAP_0_M,bobgfx+WAVECAP_0_D,bobgfx+WAVECAP_0_M
	dc.l	bobgfx+SHCAP_0_D,bobgfx+SHCAP_0_M,bobgfx+BNCCAP_0_D,bobgfx+BNCCAP_0_M
	dc.l	bobgfx+BOMBCAP_0_D,bobgfx+BOMBCAP_0_M,bobgfx+MISCAP_0_D,bobgfx+MISCAP_0_M	; 11 Bombe (0.81), 12 Lenkraketen
	dc.l	bobgfx+ACELL_0_D,bobgfx+ACELL_0_M	; 13 Aegis-Energiezelle (0.115)
	dc.l	bobgfx+TABLET_0_D,bobgfx+TABLET_0_M,bobgfx+TABLET_0_D,bobgfx+TABLET_0_M	; 14-16 Datentafeln (0.125)
	dc.l	bobgfx+TABLET_0_D,bobgfx+TABLET_0_M
	dc.l	bobgfx+WCRATE_0_D,bobgfx+WCRATE_0_M	; 17 Waffenkiste im Tal (0.125, eigener Zeichenweg)
	dc.l	bobgfx+ASTAT_0_D,bobgfx+ASTAT_0_M	; 18 Aegis-Ladestation vor dem Laserzaun (0.164s, eigener Zeichenweg)

;-----------------------------------------------------------------------------
;-----------------------------------------------------------------------------
; 0.132: Arme des Riesenroboters (Bobs 48 x 92, soleil0815s Blatt). Ein Arm schlaegt: ruht - holt aus (B_MARK: 60 Bilder,
; faehrt ueber den Zielpunkt) - Faust schlaegt auf den Boden (Beben, Treffer unter der Faust) - kehrt zurueck.
; 0.157 (soleil0815): steht der Held rechts von der Robotermitte (nach einem Dash durch ihn hindurch), schlaegt der
; rechte Arm (gespiegelte Bilder 5/6), sonst der linke. Der andere Arm ruht. Ab 20 % ist der linke Arm zerstoert.
robot_arms:
	cmp.w	#6,lv_boss
	bne	.x
	cmp.w	#1,bstate
	beq.s	.on
	clr.w	rbbake			; 0.164o: stirbt der Boss, verschwinden die ruhenden Arme wie bisher
	bra	.x
.on:	movem.l	d0-d7/a0-a2,-(sp)
	clr.w	rbbaken
	move.w	rbarmt,d5		; d5: Schlag-Zaehler dieses Bildes (beide Arme lesen denselben Wert)
	beq.s	.t0
	subq.w	#1,rbarmt
.t0:	; ---- rechter Arm
	move.w	bx,d4			; Ruheplatz
	add.w	#74,d4
	move.w	by,d1
	add.w	#22,d1
	lea	bossbuf+RBARM4,a0
	lea	bossbuf+RBARM4M,a1
	moveq	#92,d3
	tst.w	rbside
	beq.s	.rrest
	tst.w	d5
	beq.s	.rrest
	cmp.w	#24,d5
	ble.s	.rslam
	move.w	rainx,d4		; ausholen: ueber den Zielpunkt fahren (hoechstens bis an die rechte Wand)
	sub.w	#24,d4
	move.w	v_ax,d6
	add.w	#240,d6
	cmp.w	d6,d4
	ble.s	.r1
	move.w	d6,d4
.r1:	move.w	bx,d6
	add.w	#74,d6
	cmp.w	d6,d4
	bge.s	.r2
	move.w	d6,d4
.r2:	lea	rbbx,a2
	bsr	.ease
	sub.w	#20,d1
	lea	bossbuf+RBARM5,a0
	lea	bossbuf+RBARM5M,a1
	moveq	#RBARM5H,d3
	bra.s	.rdr
.rslam:	move.w	#24*16-92,d1
	move.w	rbbx,d4
	lea	bossbuf+RBARM6,a0
	lea	bossbuf+RBARM6M,a1
	bsr	.hit
	bra.s	.rdr
.rrest:	move.w	btimer,d2		; ruht: wiegt leicht
	lsr.w	#4,d2
	and.w	#1,d2
	add.w	d2,d1
	lea	rbbx,a2
	bsr	.ease
	; 0.164o (soleil0815: "der zweite Arm gehoert zum Koerper"): ein Arm in Ruhe steht fest - boss_blit zeichnet ihn mit
	; dem Koerper (nur, wenn sich dort etwas aendert) statt jedes Doppelbild als grosses Bob
	cmp.w	rbbx,d4
	bne.s	.rsw
	bset	#1,rbbaken+1
	bra.s	.lft
.rsw:
.rdr:	move.w	rbbx,d0
	bsr	.put
.lft:	; ---- linker Arm
	move.w	bx,d4			; Ruheplatz
	sub.w	#26,d4
	move.w	by,d1
	add.w	#22,d1
	moveq	#92,d3
	lea	bossbuf+RBARM0,a0
	lea	bossbuf+RBARM0M,a1
	tst.w	overdrv
	beq.s	.a0
	lea	bossbuf+RBARM3,a0
	lea	bossbuf+RBARM3M,a1
.a0:	tst.w	rbside
	bne.s	.home
	tst.w	d5
	beq.s	.home
	cmp.w	#24,d5
	ble.s	.slam
	move.w	rainx,d4		; ausholen: ueber den Zielpunkt fahren, hochgezogen
	sub.w	#24,d4
	move.w	v_ax,d6
	addq.w	#8,d6
	cmp.w	d6,d4
	bge.s	.a1
	move.w	d6,d4
.a1:	move.w	bx,d6
	sub.w	#26,d6
	cmp.w	d6,d4
	ble.s	.a2
	move.w	d6,d4
.a2:	lea	rbax,a2
	bsr.s	.ease
	sub.w	#20,d1
	lea	bossbuf+RBARM1,a0
	lea	bossbuf+RBARM1M,a1
	moveq	#RBARM5H,d3		; Ausholen: 57 Zeilen (0.157)
	bra.s	.dl
.slam:	move.w	#24*16-92,d1		; Faust auf dem Boden
	move.w	rbax,d4
	lea	bossbuf+RBARM2,a0
	lea	bossbuf+RBARM2M,a1
	bsr.s	.hit
	bra.s	.dl
.home:	lea	rbax,a2			; zurueck an den Platz
	bsr.s	.ease
	cmp.w	rbax,d4			; 0.164o: in Ruhe - gehoert zum Koerper (boss_blit)
	bne.s	.hsw
	bset	#0,rbbaken+1
	tst.w	overdrv
	beq.s	.ldone
	bset	#2,rbbaken+1
	bra.s	.ldone
.hsw:
.dl:	move.w	rbax,d0
	bsr.s	.put
.ldone:	move.w	rbbaken,rbbake
	movem.l	(sp)+,d0-d7/a0-a2
.x:	rts
.hit:	cmp.w	#24,d5			; Faust bei d4: Aufschlag (Beben), 10 Bilder lang trifft sie
	bne.s	.s1
	move.w	#14,shake
	move.w	#2,boomstate
.s1:	cmp.w	#14,d5
	blt.s	.h9
	move.l	hx,d6
	asr.l	#4,d6
	add.w	#22,d6
	sub.w	d4,d6
	sub.w	#24,d6
	bpl.s	.s2
	neg.w	d6
.s2:	cmp.w	#26,d6
	bgt.s	.h9
	move.l	hy,d6
	asr.l	#4,d6
	add.w	#FEET,d6
	cmp.w	#24*16-40,d6
	blt.s	.h9
	movem.l	d0-d5/a0-a2,-(sp)
	moveq	#2,d0
	bsr	hurt
	movem.l	(sp)+,d0-d5/a0-a2
.h9:	rts
.ease:	move.w	(a2),d6			; Armposition (a2) 4 Pixel je Bild Richtung d4
	sub.w	d4,d6
	beq.s	.e9
	bmi.s	.e1
	cmp.w	#4,d6
	ble.s	.e8
	subq.w	#4,(a2)
	rts
.e1:	cmp.w	#-4,d6
	bge.s	.e8
	addq.w	#4,(a2)
	rts
.e8:	move.w	d4,(a2)
.e9:	rts
.put:	movem.l	d0-d7/a0-a2,-(sp)	; d3 = Hoehe (0.157)
	moveq	#RBARMWW,d2
	move.w	#1,bobprio
	bsr	bob_add
	clr.w	bobprio
	movem.l	(sp)+,d0-d7/a0-a2
	rts

;-----------------------------------------------------------------------------
update_boss:
	move.w	bstate,d0
	beq	.out
	cmp.w	#3,d0
	beq	.out
	lea	bossdef,a3
.bd:	move.w	#112,bw			; Trefferbereich (ohne den leeren Rand der Grafik)
	move.w	#96,bh
.bd2:				; 0.114: Leviathan jetzt 128 x 96 wie die anderen
	clr.w	bossdraw
	tst.w	bentry			; 0.98: Auftritt - noch nicht angreifen, nicht verwundbar
	beq.s	.be0
	subq.w	#1,bentry
	bra	.draw
.be0:	addq.w	#1,btimer
	ifd	DUMPE			; Testfassung: Punkte = Typ*100000 + Bild-x*100 + Anzahl lebender Gegner im Bild
	movem.l	d0-d3/a0,-(sp)
	moveq	#0,d3
	moveq	#0,d1
	lea	enemies,a0
	move.w	#NENEMY-1,d2
.dl:	tst.w	E_ALIVE(a0)
	beq.s	.dn
	move.w	E_X(a0),d0
	asr.w	#2,d0
	sub.w	camx,d0
	cmp.w	#-40,d0
	blt.s	.dn
	cmp.w	#330,d0
	bgt.s	.dn
	addq.w	#1,d3
	move.w	E_TYPE(a0),d1
	mulu.w	#1000,d1
	ifd	DUMPY
	move.w	E_Y(a0),d0
	sub.w	camy,d0
	endif
	ext.l	d0
	add.l	d0,d1
.dn:	lea	ESIZE(a0),a0
	dbf	d2,.dl
	mulu.w	#100,d1
	add.l	d3,d1
	move.l	d1,score
	move.w	#1,scoredirty
	movem.l	(sp)+,d0-d3/a0
	endif
	ifd	KILLT			; Testfassung: Boss nach KILLT Schritten toeten (Reste nach dem Tod pruefen)
	cmp.w	#KILLT,btimer
	bne.s	.kt
	move.w	#2,bstate
	clr.w	bhp
	clr.w	btimer
	bra	.dying
.kt:
	endif
	ifnd	DUMPE
	ifnd	BOBWHO
	ifnd	MVWHO
	ifnd	ROWDBG
	ifd	DBGBT			; Testfassung (0.159): Punkte = Bild im Drehbuch (Fotos sind dann eindeutig)
	moveq	#0,d0
	move.w	bspos,d0		; 0.164x: Stelle im Drehbuch
	move.l	d0,score
	move.w	#1,scoredirty
	endif
	endif
	endif
	endif
	endif
	bsr	shield_strike		; 0.140: grosser Angriff - Schild an oder ausweichen
	bsr	ore_rain		; 0.166a Ore Belt: kleine Asteroiden ziehen durchs Bild
	tst.w	bflash
	beq.s	.nf
	subq.w	#1,bflash
.nf:	cmp.w	#2,bstate
	beq	.dying
	; ---- Bewegung (nur bei geschlossenem Schwachpunkt) ----
	cmp.w	#4,lv_boss
	beq	.mdev
	tst.w	lmode
	bne.s	.mfly0
	cmp.w	#1,lv_boss		; 0.89: Skorpion (0) und Koloss (2) zu Fuss: umdrehen und verfolgen
	beq.s	.mfly0
	cmp.w	#5,lv_boss		; 0.131: Nexus Heart schwebt an der rechten Wand
	beq.s	.mhrt
	cmp.w	#6,lv_boss		; 0.132: Riesenroboter steht rechts in der Arena
	beq	.mrob
	cmp.w	#3,lv_boss
	bge.s	.mkol
	bsr	boss_follow
	bra	.moved
.mhrt:	; 0.144 (soleil0815: "Bosse sollen sich bewegen, fliegen, die Seite wechseln"): Phase 1 schwebt das Herz an der
	; rechten Wand (+-6 Pixel). Ab Phase 2 (60 %) fliegt es alle gut 10 s eine Runde: steigt, gleitet hoch ueber
	; der Arena nach links (ueber den Kopf des Helden hinweg - er weicht nach rechts aus), schwebt dort, kommt
	; zurueck und sinkt an die Wand. Ist der Schwachpunkt offen, kehrt es sofort an die Wand zurueck (dort trifft man).
	; Schritt hoechstens 1 Pixel je Bild waagerecht/aufwaerts (unterer Bildrand des Herzens nur 3 Pixel leer).
	move.w	v_ax,d2
	add.w	#288-128,d2		; Ziel x: an der Wand
	move.w	btimer,d0		; sanftes Schweben (+-6 Pixel, gut 2,5 s je Schwung)
	lsr.w	#1,d0
	and.w	#63,d0
	lea	sin256,a0
	move.b	(a0,d0.w*4),d0
	ext.w	d0
	asr.w	#3,d0
	add.w	bossy0,d0
	sub.w	#22,d0
	move.w	d0,d3			; Ziel y
	tst.w	bflyt			; 0.164x (soleil0815: "nicht mehrere Sachen gleichzeitig"): der Rundflug steht jetzt im
	beq.s	.hmv			; Drehbuch (B_FLY, Phase 2, am Rundenende) - waehrend des Flugs greift es nicht an
	subq.w	#1,bflyt
	tst.w	bopen
	bne.s	.hmv
	sub.w	#44,d3			; hoch oben
	cmp.w	#130,bflyt		; die letzten 130 Schritte: zurueck an die Wand
	blo.s	.hmv
	move.w	v_ax,d2			; sonst nach links, dort schweben
	add.w	#40,d2
.hmv:	move.w	bx,d0			; waagerecht 1 Pixel je Bild
	cmp.w	d2,d0
	beq.s	.hy
	blt.s	.hr
	subq.w	#1,d0
	bra.s	.hx
.hr:	addq.w	#1,d0
.hx:	move.w	d0,bx
.hy:	move.w	by,d0			; hoch 1, runter 2 Pixel je Bild
	cmp.w	d3,d0
	beq	.moved
	blt.s	.hd
	subq.w	#1,d0
	bra.s	.hy2
.hd:	addq.w	#1,d0
	cmp.w	d3,d0
	bge.s	.hy2
	addq.w	#1,d0
.hy2:	move.w	d0,by
	bra	.moved
.mrob:	; 0.144 (soleil0815: "Bosse sollen sich bewegen"): ab Phase 2 stapft der Riesenroboter alle 8 s auf den Helden zu
	; (56 Pixel, in der letzten Phase 88 und doppelt so schnell), bleibt 2 s stehen und geht zurueck an die Wand.
	; Waehrend der Arm ausholt/zuschlaegt, steht er. Ein Schritt je 2 Bilder (der leere Rand im Bild reicht).
	move.w	v_ax,d2
	add.w	#176,d2			; Platz an der Wand
	tst.w	bphase2
	beq.s	.rw
	tst.w	rbarmt
	bne.s	.rs
	tst.w	bbusy			; 0.164x: stapft nur in den Ruhepausen, nie waehrend eines Angriffs
	bne.s	.rs
	move.w	btimer,d0
	and.w	#511,d0
	cmp.w	#192,d0			; 0-191 an der Wand, 192-399 vorn, danach zurueck
	blt.s	.rw
	cmp.w	#400,d0
	bge.s	.rw
	sub.w	#56,d2
	tst.w	overdrv
	beq.s	.rw
	sub.w	#32,d2
.rw:	move.w	btimer,d0		; 0.164k (soleil0815: "der Endboss ruckelt"): er stapft in schweren Schritten - 8 Pixel
	and.w	#15,d0			; alle 16 Bilder (letzte Phase alle 8) statt 1 Pixel je 2 Bilder. Jeder Schritt kostet eine
	tst.w	overdrv			; Kopie des ganzen Bosses je Puffer - so nur noch ein Achtel davon
	beq.s	.rw0
	and.w	#7,d0
.rw0:	tst.w	d0
	bne.s	.rs
	move.w	bx,d0
	sub.w	d2,d0			; Abstand zum Ziel
	beq.s	.rs
	bmi.s	.rr
	cmp.w	#8,d0
	ble.s	.rx0
	moveq	#8,d0
.rx0:	sub.w	d0,bx
	bra.s	.rx
.rr:	neg.w	d0
	cmp.w	#8,d0
	ble.s	.rr0
	moveq	#8,d0
.rr0:	add.w	d0,bx
.rx:	move.w	#4,shake		; jeder Schritt ein dumpfes Stampfen
.rs:
	move.w	btimer,d0		; atmet: hebt und senkt sich 2 Pixel (ohne Maske: der leere Rand reicht)
	lsr.w	#4,d0
	and.w	#3,d0
	cmp.w	#2,d0
	ble.s	.mr1
	moveq	#1,d0
.mr1:	neg.w	d0
	add.w	bossy0,d0
	subq.w	#2,d0
	move.w	d0,by
	bra	.moved
.mfly0:	cmp.w	#2,lv_boss
	bge	.mkol
	tst.w	lmode
	bne.s	.mfly
	move.w	bossy0,by		; Skorpion: geht auf und ab
	tst.w	bopen
	bne	.moved
	move.w	btimer,d0
	btst	#0,d0
	bne	.moved
	move.w	bx,d0
	add.w	bvx,d0
	move.w	d0,d1
	sub.w	v_ax,d1			; Laufbereich relativ zur Arena
	cmp.w	#A_XMIN,d1
	bge.s	.b1
	move.w	#1,bvx
.b1:	cmp.w	#A_XMAX,d1
	ble.s	.b2
	move.w	#-1,bvx
.b2:	move.w	d0,bx
	bra.s	.moved
.mfly:	move.w	v_ax,bx			; 0.132 (soleil0815: "beim Hoch- und Runterfahren bleibt ein Rest der Wand"): 24 Pixel weiter
	add.w	#136,bx			; links wie der Erzfresser - der Bildrand des Leviathan loeschte die Wand rechts
	move.w	by,d0
	move.w	d0,d1
	sub.w	v_ay,d1			; Hoehe relativ zum Arenabild
	cmp.w	#112,d1	; Auftritt: steigt von unten ins Bild
	ble.s	.mf1
	subq.w	#2,d0
	bra.s	.mf3
.mf1:	add.w	bvx,d0			; danach gleichmaessig auf und ab - 0.166a (soleil0815: "der koennte sich schneller von
	tst.w	bphase2			; oben nach unten bewegen, zu langweilig"); 1.0 (soleil0815: "jetzt etwas zu hektisch"):
	bne.s	.mf4			; 1,5 Pixel je Schritt (vorher 2), unter 60 % 2 (vorher 3)
	btst	#0,btimer+1		; (jeder zweite Weltschritt - die Welt laeuft mit 50 Schritten)
	bne.s	.mf0
.mf4:	add.w	bvx,d0
.mf0:
	move.w	d0,d1
	sub.w	v_ay,d1
	cmp.w	#12,d1
	bgt.s	.mf2
	move.w	#1,bvx
.mf2:	cmp.w	#110,d1
	blt.s	.mf3
	move.w	#-1,bvx
.mf3:	move.w	d0,by
	bra.s	.moved
	; Erzfresser (0.59): steigt von unten herein, dann folgt er dem Gleiter langsam in der Hoehe -
	; er laesst sich nicht abschuetteln. Waehrend der Traktorstrahl zieht, haelt er still.
.mdev:	move.w	v_ax,bx
	add.w	#136,bx			; 0.125: 32 Pixel weiter links - sonst loeschte sein Bildrand die Felswand rechts (soleil0815)
	move.w	by,d0
	move.w	d0,d1
	sub.w	v_ay,d1
	cmp.w	#112,d1			; Auftritt
	ble.s	.md1
	subq.w	#2,d0
	move.w	d0,by
	bra	.moved
.md1:	tst.w	pullt
	bne	.moved
	move.w	btimer,d1
	btst	#0,d1
	bne	.moved
	move.l	hy,d1			; Ziel: Schlundmitte (by+50) auf Hoehe der Gleitermitte (hy+21)
	asr.l	#4,d1
	sub.w	#29,d1
	cmp.w	d1,d0
	beq.s	.md3
	blt.s	.md2
	subq.w	#1,d0
	bra.s	.md3
.md2:	addq.w	#1,d0
.md3:	move.w	v_ay,d1			; im Bild bleiben
	addq.w	#2,d1
	cmp.w	d1,d0
	bge.s	.md4
	move.w	d1,d0
.md4:	add.w	#GH-100,d1
	cmp.w	d1,d0
	ble.s	.md5
	move.w	d1,d0
.md5:	move.w	d0,by
	bra	.moved
.mkol:	move.w	bossy0,by		; Koloss: stapft langsam auf den Helden zu, haelt Abstand
	tst.w	lungeph			; 0.114 Aal: waehrend Vorstoss/Abtauchen nicht laufen
	bne	.moved
	tst.w	diveph
	bne	.moved
	cmp.w	#3,lv_boss		; 0.149 (soleil0815: "der Aal dreht sich zu spaet"): zum Helden drehen - auch mit
	bne.s	.mk0			; offenem Schwachpunkt (der ist beim Aal oft offen)
	bsr	aal_turn
	bne	.moved			; dreht gerade - nicht laufen
.mk0:	tst.w	bopen
	bne	.moved
	move.w	btimer,d0
	and.w	#3,d0
	bne.s	.moved
	move.l	hx,d1
	asr.l	#4,d1
	add.w	#24,d1
	tst.w	bface			; 0.125: Aal schaut nach rechts - dorthin gehen (bis an die Arenawand)
	beq.s	.mkl
	move.w	bx,d0
	add.w	#144+70,d0
	cmp.w	d1,d0
	bgt.s	.moved
	move.w	v_ax,d0
	add.w	#176,d0
	cmp.w	bx,d0
	ble.s	.moved
	addq.w	#1,bx
	bra.s	.moved
.mkl:	move.w	bx,d0
	sub.w	#70,d0
	cmp.w	d1,d0
	blt.s	.moved
	move.w	bx,d0
	sub.w	v_ax,d0
	cmp.w	#A_XMIN,d0
	ble.s	.moved
	subq.w	#1,bx
.moved:
	bsr	robot_arms		; 0.132: Arme des Riesenroboters
	bsr	boss_hop		; 0.125: Skorpion/Koloss springen hoch - drunter durchlaufen (Z=0: springt gerade)
	bne.s	.nal
	; ---- Angriffe nach Drehbuch ----
	bsr	boss_overdrive		; Phase 3 ab 20 % Energie (Alarm, Musik)
	bsr	boss_script		; 0.106: immer im selben Takt (Overdrive nur Alarm und Musik) - lernbar
					; 0.164x (soleil0815: "Podeste muessen einen Sinn haben"): keine gezielten Raketen mehr
					; auf die Simse (kol_ledge) - die Risse unter den Podesten treiben einen dort heraus
	bsr	quake_dust		; 0.159: Broesel aus der Decke vor dem Beben
	cmp.w	#3,lv_boss		; 0.114: Aal - Stromstoss, Vorstoss, Abtauchen
	bne.s	.nal
	bsr	aal_tick
.nal:
	; ---- Beruehrung ----
.contact:
	tst.w	bhide			; 0.114: abgetaucht - keine Beruehrung
	bne	.out
	bsr	herobox
	move.w	bx,d0
	add.w	#16,d0
	move.w	d0,d2
	add.w	bw,d2
	sub.w	#16,d2
	move.w	by,d1
	add.w	#14,d1
	add.w	aalrise,d1		; 0.114: nur der sichtbare Teil
	move.w	by,d3
	add.w	bh,d3
	subq.w	#1,d3
	bsr	overlap
	beq	.draw
	moveq	#DMG_BOSS,d0		; 0.89b: in den Boss laufen tut richtig weh
	bsr	hurt
	bra	.draw
	; ---- Boss explodiert ----
.dying:	cmp.w	#6,lv_boss		; 0.135 (soleil0815: "Guru Meditation vor der Explosion vom Endboss"): der
	bne.s	.dyg			; Riesenroboter "bringt den Amiga zum Absturz" - erst die Tafel, dann die Kette
	tst.w	gurudone		; 1.0 (soleil0815: "beim Endboss fehlte die Guru Meditation"): die Anforderung ging
	bmi.s	.dyg			; verloren, wenn die Tafel in dem Moment nicht durfte (Pause, Treffer) - jetzt wird
	cmp.w	#150,gurudone		; sie wiederholt, bis guru_show sie wirklich zeigt (gurudone = -1), hoechstens 3 s
	bge.s	.dyg
	addq.w	#1,gurudone
	move.w	#GURUPNL,panelreq	; 0.140: eigene Nummer
	bra	.draw
.dyg:	cmp.w	#5,lv_boss		; 0.131: stirbt das Nexus Heart, erloeschen seine Irrlichter mit ihm
	blt.s	.dy0
	clr.w	ambn
	lea	enemies,a0
	move.w	#NENEMY-1,d0
.dyk:	tst.w	E_ALIVE(a0)
	beq.s	.dyn
	clr.w	E_ALIVE(a0)
	movem.l	d0/a0,-(sp)
	move.w	E_X(a0),d0
	asr.w	#2,d0
	move.w	E_Y(a0),d1
	bsr	spawn_sexpl
	movem.l	(sp)+,d0/a0
.dyn:	lea	ESIZE(a0),a0
	dbf	d0,.dyk
	clr.w	nearcnt
.dy0:	move.w	btimer,d0
	and.w	#1,d0			; 0.62: doppelt so dichte Explosionskette
	bne.s	.d2
	move.w	btimer,d0
	and.w	#31,d0			; alle gut 0,6 s ein Paletten-Blitz
	bne.s	.dfl
	move.w	#6,flashcnt
	move.w	#18,shake
.dfl:
	move.w	rnd,d0
	mulu.w	#25173,d0
	add.w	#13849,d0
	move.w	d0,rnd
	move.w	d0,d1
	and.w	#127,d0
	sub.w	#12,d0
	add.w	bx,d0
	lsr.w	#8,d1
	and.w	#63,d1
	add.w	by,d1
	addq.w	#8,d1
	bsr	spawn_expl
.d2:	tst.w	bface			; 0.91: schaut der Boss nach rechts, die Bruchstuecke nach und nach mitspiegeln
	beq.s	.d2m
	move.w	bchmir,d0
	cmp.w	bchn,d0
	bge.s	.d2m
	addq.w	#1,bchmir
	mulu.w	#12,d0
	lea	bchtab,a0
	add.w	d0,a0
	move.w	4(a0),d2		; Wortbreite
	add.w	d2,d2			; Bytes je Zeile
	move.w	6(a0),d1		; Hoehe
	lsl.w	#3,d1			; 4 Ebenen Daten + 4 Ebenen Maske
	move.l	(a0),a0
	moveq	#0,d0
	bsr	boss_mirror_lines
.d2m:	cmp.w	#160,btimer
	blt	.draw
	; 0.89b (soleil0815: "der zerbroeselt in alle Einzelteile"): zum Schluss zerbricht der Boss - Truemmer fliegen
	; nach allen Seiten, eine letzte Kettenexplosion, Blitz und Beben
	bsr	spawn_bchunks		; 0.91: grosse, gezackte Bruchstuecke aus der Bossgrafik fliegen auseinander
	move.w	bx,d0
	add.w	#64,d0
	move.w	by,d1
	add.w	#40,d1
	moveq	#5,d4
	bsr	spawn_chain
	move.w	#10,flashcnt
	move.w	#24,shake
	move.w	#1,boomstate
	move.w	#3,bstate
	clr.w	bossdraw
	move.w	#2,bossclr
	; 0.92 (soleil0815): kein EXIT mehr - nach dem Boss gleich Fanfare und das naechste Level
	; 0.164l (soleil0815: "kurzes Flackern vor dem Fahrstuhl, die Musik endet trotzdem sofort"): die Musik
	; laeuft weiter - ausgeblendet wird erst, wenn das Bild schwarz ist (level_fadeout). Der CD-Befehl schaltet
	; kurz das System an, das war das Flackern mitten im Spiel.
	move.w	#1,gstate		; geschafft
	clr.w	gtimer
.fmsg:	move.w	#11,sndvoice		; "Stage clear"
	move.w	#MSG_EXIT,msgidx	; 0.89b: "EXIT >>>" wie das Ausgangsschild bei Turrican
	move.w	#MSG_EXIT,msgback
	clr.w	msgtime
	move.w	#1,huddirty
	move.l	#10000,d0
	bsr	add_score
	rts
.draw:	move.l	(a3),a0
	move.l	4(a3),a1
	tst.w	bopen
	beq.s	.d3
	move.l	8(a3),a0
	move.l	12(a3),a1
.d3:	cmp.w	#2,bstate
	bne.s	.d4
	move.w	btimer,d0
	and.w	#4,d0
	beq.s	.d5
	bra.s	.white
.d4:	tst.w	bturnw			; 0.89: beim Umdrehen leuchtet er auf
	bne	.white
	tst.w	bwhite			; Ankuendigung eines Spezialangriffs: schnelles Blinken
	beq.s	.d4b
	subq.w	#1,bwhite
	cmp.w	#3,lv_boss		; 0.127 (soleil0815: "beim dritten Boss ein Flackern, wenn er abtaucht"): der Aal
	beq.s	.d4b			; blinkt nicht weiss - Ansage, Klang und Blasen zeigen den Angriff
	move.w	bwhite,d0
	btst	#1,d0
	bne	.white
.d4b:
.wn:	cmp.w	#3,bflash
	bne.s	.d5
.white:	move.l	16(a3),a0
	move.l	20(a3),a1
.d5:	tst.w	bhide			; 0.114: Aal abgetaucht - nicht zeichnen
	bne	.out
	move.l	a0,bossgfx		; wird in bob_render ohne Maske kopiert
	move.w	bx,d0
	move.w	by,d1
	tst.w	lmode
	bne.s	.dv
	subq.w	#8,d0
	bra.s	.dw
.dv:	subq.w	#8,d1
.dw:	move.w	d0,bossdx
	add.w	aalrise,d1		; 0.114 Aal taucht ab/auf: nur der obere Teil, tiefer gezeichnet
	move.w	d1,bossdy
	move.w	24(a3),bossww
	cmp.w	#5,lv_boss		; 0.144: Herz und Roboter bewegen sich - ein Wort breiter (rechts leer, s. boss_blit)
	blo.s	.dww
	addq.w	#1,bossww
.dww:	move.w	26(a3),bossh
	move.w	aalrise,d0
	sub.w	d0,bossh
	move.w	#1,bossdraw
	tst.w	bopen			; offener Schwachpunkt pulsiert (weiss - gelb - orange)
	beq.s	.out
	cmp.w	#1,bstate
	bne.s	.out
	move.w	btimer,d0
	lsr.w	#2,d0
	and.w	#3,d0
	cmp.w	#3,d0
	bne.s	.cf
	moveq	#1,d0
.cf:	lsl.w	#3,d0
	lea	coretab(pc),a0
	move.l	4(a0,d0.w),a1
	move.l	(a0,d0.w),a0
	move.w	lv_boss,d2
	add.w	d2,d2
	move.w	coreadj(pc,d2.w),d0
	add.w	bx,d0
	add.w	bmx,d0			; 0.89: Maulposition (gespiegelt, wenn er nach rechts schaut)
	subq.w	#8,d0
	move.w	by,d1
	add.w	30(a3),d1
	subq.w	#8,d1
	moveq	#CORE_WW,d2
	moveq	#CORE_H,d3
	bra	bob_add
.out:	rts
coretab:	dc.l	bobgfx+CORE_0_D,bobgfx+CORE_0_M,bobgfx+CORE_1_D,bobgfx+CORE_1_M,bobgfx+CORE_2_D,bobgfx+CORE_2_M
coreadj:	dc.w	6,4,14,14,14,8,8	; Mitte des Schwachpunkts relativ zur Muendung (Skorpion, Leviathan, Koloss, Aal, Erzfresser, Herz, Roboter)
;-----------------------------------------------------------------------------
; 0.89 (soleil0815: "Bosse sollen sich wie ein echter Bossfight anfuehlen - umdrehen, wenn man drueberspringt,
; hinterhergehen"): Skorpion und Schmelzkoloss verfolgen den Helden mit etwas Abstand; ist er hinter ihnen,
; drehen sie sich um. Die Grafik wird dazu im Speicher gespiegelt - ein paar Zeilen je Bild, damit nichts
; ruckelt; waehrenddessen leuchtet der Boss weiss auf. Danach schiessen Feuer, Faecher und Reihe zur anderen Seite.
BT_LINES equ	160			; gespiegelte Zeilen je Bild
boss_follow:
	move.w	bossy0,by
	move.l	hx,d0			; Laufgeschwindigkeit des Helden (fuer den Koloss)
	sub.l	hprevx,d0
	move.l	hx,hprevx
	move.w	d0,hvel
	tst.w	bback			; 0.164x Skorpion: zieht sich vor dem Steinschlag an seine Wand zurueck (3 Pixel je
	beq.s	.nbk			; Bild, ohne Umdrehen) und bleibt dort, bis der Kern aufgeht
	move.w	bbtx,d0
	sub.w	bx,d0
	beq.s	.bkx
	cmp.w	#3,d0
	ble.s	.bk1
	moveq	#3,d0
.bk1:	cmp.w	#-3,d0
	bge.s	.bk2
	moveq	#-3,d0
.bk2:	add.w	d0,bx
.bkx:	rts
.nbk:	tst.w	bturn
	bne	boss_turn_tick
	tst.w	btcool
	beq.s	.ck
	subq.w	#1,btcool
	bra.s	.mv
.ck:	move.l	hx,d0			; Held hinter dem Boss? -> umdrehen
	asr.l	#4,d0
	add.w	#24,d0
	move.w	bx,d1
	add.w	#72,d1
	tst.w	bface
	bne.s	.fr
	add.w	#24,d1
	cmp.w	d1,d0
	ble.s	.mv
	bra.s	.st
.fr:	sub.w	#24,d1
	cmp.w	d1,d0
	bge.s	.mv
.st:	move.w	#1,bturn
	clr.w	btblk
	clr.w	btline
	move.w	#1,sndwarn		; dumpfes Brummen: er hat dich bemerkt
	rts
.mv:	tst.w	bjph			; 0.125: im Sprung kein Seitwaerts-Schritt
	bne.s	.x
	tst.w	bopen			; offener Schwachpunkt: steht still
	bne.s	.x
	cmp.w	#2,lv_boss		; 0.164x Koloss: laeuft nur in den Ruhepausen (B_WALK im Drehbuch), nie waehrend
	bne.s	.mw			; eines Angriffs
	tst.w	bwalkt
	beq.s	.x
	subq.w	#1,bwalkt
.mw:
	moveq	#0,d0			; Tempo (Skorpion 2, Koloss 3 Bilder je Pixel) - 0.164x (soleil0815: "die Bosse sollen
	cmp.w	#2,lv_boss		; sich genauso verhalten wie auf Normal, nur hart"): auf Schwer gleich schnell
	bne.s	.s0
	addq.w	#2,d0
.s0:	moveq	#0,d1
	move.b	.spd(pc,d0.w),d1
	moveq	#0,d0
	move.w	btimer,d0
	divu.w	d1,d0
	swap	d0
	tst.w	d0
	bne.s	.x
	move.l	hx,d0			; Ziel: mit etwas Abstand vor dem Helden
	asr.l	#4,d0
	add.w	#24,d0
	tst.w	bface
	bne.s	.tr
	add.w	#24,d0
	bra.s	.tc
.tr:	sub.w	#168,d0
.tc:	move.w	v_ax,d1			; in der Arena bleiben
	addq.w	#8,d1
	cmp.w	#2,lv_boss		; 0.107 (soleil0815: "das Podest wird wieder unsichtbar"): Koloss und Aal werden
	blo.s	.c0			; ohne Maske gezeichnet - sie bleiben rechts der Podeste/des Stegs (bis 112 Pixel
	cmp.w	#3,lv_boss		; im Arenabild), sonst loeschen sie deren Bild
	bhi.s	.c0
	add.w	#104,d1
.c0:	cmp.w	d1,d0
	bge.s	.c1
	move.w	d1,d0
.c1:	move.w	v_ax,d1
	add.w	#152,d1
	cmp.w	d1,d0
	ble.s	.c2
	move.w	d1,d0
.c2:	cmp.w	bx,d0
	beq.s	.x
	blt.s	.lf
	addq.w	#1,bx
	bra.s	.x
.lf:	subq.w	#1,bx
.x:	rts
.spd:	dc.b	2,1,3,2
	even

; ein Stueck weiter spiegeln (Reihenfolge: weiss, weiss-Maske, dann - schon weiss gezeigt - die anderen)
boss_turn_tick:
	lea	bossdef,a3
	move.w	24(a3),d2
	add.w	d2,d2			; Bytes je Zeile
	move.l	4(a3),d4
	sub.l	(a3),d4
	divu.w	d2,d4			; Zeilen je Block
	move.w	#BT_LINES,d5
.lp:	move.w	btblk,d0
	cmp.w	#6,d0
	bge.s	.fin
	cmp.w	#2,d0
	blt.s	.nw
	move.w	#1,bturnw
.nw:	move.b	.ord(pc,d0.w),d0
	ext.w	d0
	lsl.w	#2,d0
	move.l	(a3,d0.w),a0
	move.w	d4,d1
	sub.w	btline,d1
	cmp.w	d5,d1
	ble.s	.all
	move.w	d5,d1
.all:	move.w	btline,d0
	bsr	boss_mirror_lines
	add.w	d1,btline
	sub.w	d1,d5
	cmp.w	btline,d4
	bgt.s	.rt
	clr.w	btline
	addq.w	#1,btblk
	tst.w	d5
	bgt.s	.lp
.rt:	rts
.fin:	clr.w	bturn
	clr.w	bturnw
	eor.w	#1,bface
	move.w	#50,btcool
	cmp.w	#3,lv_boss		; 0.149: Aal reagiert schneller
	bne.s	.f1
	move.w	#12,btcool
.f1:	bra	boss_setmx
.ord:	dc.b	4,5,0,1,2,3
	even

; a0 = Block, d0 = erste Zeile, d1 = Anzahl, d2 = Bytes je Zeile: jede Zeile spiegeln. Aendert keine Register.
boss_mirror_lines:
	movem.l	d0-d5/a0-a2,-(sp)
	tst.w	d1
	beq.s	.x
	mulu.w	d2,d0
	add.l	d0,a0
	lea	bitrevt,a2
	subq.w	#1,d1
.ln:	lea	(a0,d2.w),a1
	move.w	d2,d3
	lsr.w	#1,d3
	subq.w	#1,d3
.by:	moveq	#0,d4
	move.b	(a0),d4
	moveq	#0,d5
	move.b	-(a1),d5
	move.b	(a2,d5.w),(a0)+
	move.b	(a2,d4.w),(a1)
	dbf	d3,.by
	move.w	d2,d3
	lsr.w	#1,d3
	add.w	d3,a0
	dbf	d1,.ln
.x:	movem.l	(sp)+,d0-d5/a0-a2
	rts

; Maulposition je nach Blickrichtung
boss_setmx:
	lea	bossdef,a3
	move.w	28(a3),d0
	tst.w	bface
	beq.s	.l
	move.w	24(a3),d1		; gespiegelt: Breite - 16 - 2*Korrektur - x
	lsl.w	#4,d1
	sub.w	#16,d1
	move.w	lv_boss,d2
	add.w	d2,d2
	lea	coreadj,a0
	move.w	(a0,d2.w),d2
	add.w	d2,d2
	sub.w	d2,d1
	sub.w	d0,d1
	move.w	d1,d0
.l:	move.w	d0,bmx
	rts

; zu Kampfbeginn: Spiegeltabelle anlegen, Grafik ggf. zurueckdrehen (nach einem Tod mitten im Kampf)
boss_turninit:
	movem.l	d0-d5/a0-a3,-(sp)
	lea	bitrevt,a0
	moveq	#0,d0
.b:	move.w	d0,d1
	moveq	#0,d2
	moveq	#7,d3
.bb:	lsr.b	#1,d1
	addx.b	d2,d2
	dbf	d3,.bb
	move.b	d2,(a0)+
	addq.w	#1,d0
	cmp.w	#256,d0
	blt.s	.b
	clr.w	bturn
	clr.w	bturnw
	move.w	#60,btcool
	move.l	hx,hprevx
	clr.w	hvel
	tst.w	bface
	beq.s	.ok
	lea	bossdef,a3		; alles auf einmal zurueckspiegeln (beim Blitz des Auftritts)
	move.w	24(a3),d2
	add.w	d2,d2
	move.l	4(a3),d4
	sub.l	(a3),d4
	divu.w	d2,d4
	moveq	#5,d5
	lea	bossdef,a3
.bl:	move.l	(a3)+,a0
	moveq	#0,d0
	move.w	d4,d1
	bsr	boss_mirror_lines
	dbf	d5,.bl
	clr.w	bface
.ok:	bsr	boss_setmx
	movem.l	(sp)+,d0-d5/a0-a3
	rts

;-----------------------------------------------------------------------------
; Boss-Drehbuch: jeder Boss hat einen festen, angesagten Ablauf. Eintraege: Bild, Aktion, Wert.
; Aktion + $100 = nur ab halber Energie. Die Statusleiste sagt, was zu tun ist.
;   1. MOVE AWAY!  Geschosse fallen dorthin, wo der Held beim Blinken stand -> weggehen
;   2. JUMP!       Feuer rollt am Boden entlang -> springen   (Flug: FIND GAP! Wand mit Luecke)
;   3. SHOOT CORE! Schwachpunkt offen, der Boss schiesst nicht -> draufhalten
B_MSG	equ	0
B_BLINK	equ	1
B_OPEN	equ	2
B_CLOSE	equ	3
B_FLOOR	equ	4
B_MARK	equ	5
B_DROP	equ	6
B_FAN	equ	7
B_WALL	equ	8
B_ROW	equ	9
B_QUAKE	equ	10
B_WARN	equ	11
B_BEAM	equ	12			; grosser Strahl quer durch die Arena (erst Warnlinie, dann aktiv)
B_PULL	equ	13			; 0.59 Erzfresser: Traktorstrahl zieht den Gleiter zum Schlund (Wert = Dauer in Bildern)
B_ROCKS	equ	14			; 0.59 Erzfresser: spuckt einen Erzbrocken aus (Wert = Hoehenversatz)
B_ERUPT	equ	15			; 0.89 Koloss: Metall schiesst am gemerkten Riss (+Wert) aus dem Boden
B_ARM	equ	16			; 0.106 Skorpion: Fangarm-Schlag (sonst wiegt der Arm nur)
B_ZAP	equ	17			; 0.114 Aal: Stromstoss ueber den ganzen Boden (springen)
B_LUNGE	equ	18			; 0.114 Aal: Vorstoss quer durch die Arena (Doppelsprung drueber), taucht danach ab
B_DIVE	equ	19			; 0.114 Aal: taucht ab und bricht dort hervor, wo du standest (weggehen)
B_SPARK	equ	20			; 0.114 Aal: Funken am Maul (laedt auf)
B_MISS	equ	21			; 0.115 Leviathan: Drehgeschuetz feuert eine Bio-Rakete (lenkt nach - ausweichen, abschiessen)
B_ORB	equ	22			; 0.115 Leviathan: Panzerkugel aus dem Kern, platzt in der Bildmitte in 6 Fleischkapseln
B_RING	equ	23			; 0.115 Leviathan: Energiewelle auf deiner Hoehe (hoch oder runter weg)
B_DRONE	equ	24			; 0.131 Nexus Heart: ruft Wert Funkenirrlichter herbei (wie ein Hinterhalt)
B_STRIKE	equ	26			; 0.159: grosser Angriff (Feuerwalze) - Ansage sofort, 1,5 s spaeter rollt sie los
B_DUST	equ	25			; 0.159: Beben kuendigt sich an - Wert Bilder lang rieselt es, nur nicht ueber der Luecke
B_BACK	equ	27			; 0.164x Skorpion: zieht sich an seine Wand zurueck (weg vom Helden), steht bis B_OPEN
B_HOP	equ	28			; 0.164x: angesagter Sprung (GO UNDER!) - drunter durchlaufen
B_WALK	equ	29			; 0.164x Koloss: Wert Bilder lang darf er laufen (Ruhepause)
B_FLY	equ	30			; 0.164x Herz: Rundflug ueber den Helden (Wert Schritte)
B_CALM	equ	31			; 0.164x Herz/Roboter: uebrige Irrlichter erloeschen (nicht mehr benutzt)
B_WAIT	equ	32			; 0.164x Herz/Roboter: Drehbuch wartet, bis die Drohnen abgeschossen sind
B_ADDS	equ	33			; 0.164z: Helfer aus dem Level (Wert = Typ * 256 + Anzahl)
NWARN	equ	8
RAGE	equ	$100
;-----------------------------------------------------------------------------
; 0.114 (soleil0815: "der dritte Boss macht mir eindeutig zu wenig"): Robo-Aal
;  Stromstoss: der ganze Boden blitzt AZAPT Weltbilder lang - wer steht, bekommt einen Schlag (springen)
;  Vorstoss:   holt aus, schnellt nach links bis an die Wand (Doppelsprung drueber), taucht dort ab, kommt heim
;  Abtauchen:  sinkt in den Boden, Blasen zeigen, wo er hervorbricht (dort, wo du standest) - weggehen
AZAPT	equ	15
aal_reset:
	clr.w	zapt
	clr.w	lungeph
	clr.w	diveph
	clr.w	aalrise
	clr.w	bhide
	clr.w	bforce
	rts
aal_tick:
	tst.w	bforce			; Streifen-Loeschen laeuft ein paar Bilder nach
	beq.s	.nbf
	subq.w	#1,bforce
.nbf:	tst.w	zapt
	beq	.nz
	subq.w	#1,zapt
	moveq	#9,d4			; 10 Blitze ueber die Arenabreite
.zb:	move.w	d4,d0
	mulu.w	#32,d0
	add.w	v_ax,d0
	move.w	#BOSS_Y+96-15,d1
	move.w	frame,d2
	lsr.w	#1,d2
	add.w	d4,d2
	and.w	#3,d2
	lea	.bolt(pc),a0
	move.l	4(a0,d2.w*8),a1
	move.l	(a0,d2.w*8),a0
	moveq	#BOLT_WW,d2
	moveq	#BOLT_H,d3
	move.w	d4,-(sp)
	bsr	bob_add
	move.w	(sp)+,d4
	dbf	d4,.zb
	tst.w	onground		; am Boden? -> Schlag
	beq.s	.nz
	move.l	hy,d0
	asr.l	#4,d0
	add.w	#46,d0
	cmp.w	#BOSS_Y+96-8,d0
	blt.s	.nz
	moveq	#DMG_FIRE,d0
	bsr	hurt
.nz:	move.w	lungeph,d0
	beq	.nl
	addq.w	#1,lunget
	cmp.w	#1,d0
	bne.s	.l2
	move.w	#6,bforce		; schnelle Bewegung: altes Bild immer loeschen
	addq.w	#2,bx			; holt aus (0.125: gegen die Blickrichtung)
	tst.w	bface
	beq.s	.l1l
	subq.w	#4,bx
.l1l:
	cmp.w	#8,lunget
	blt	.nl
	subq.w	#2,bx			; 0.164x (soleil0815: "zu schnell"): nach dem Ausholen 1,5 s sichtbar halten
	tst.w	bface
	beq.s	.l1m
	addq.w	#4,bx
.l1m:	cmp.w	#75,lunget
	blt	.nl
	move.w	#2,lungeph
	move.w	#1,sndroar
	bra	.nl
.l2:	cmp.w	#2,d0
	bne.s	.l3
	move.w	#6,bforce
	tst.w	bface			; 0.125: schnellt in Blickrichtung
	bne.s	.l2r
	sub.w	#10,bx			; schnellt nach links (0.125: bis 40 Pixel vor die Wand - dort ist man sicher)
	move.w	v_ax,d1
	add.w	#40,d1
	cmp.w	bx,d1
	blt	.nl
	move.w	d1,bx
	bra.s	.l2w
.l2r:	add.w	#10,bx			; schnellt nach rechts
	move.w	v_ax,d1
	add.w	#176-40,d1
	cmp.w	bx,d1
	bgt	.nl
	move.w	d1,bx
.l2w:
	move.w	#3,lungeph		; an der Wand: abtauchen
	move.w	#1,boomstate
	bra	.nl
.l3:	cmp.w	#3,d0
	bne.s	.l4
	bsr	.sink
	bne	.nl
	move.w	#4,lungeph
	clr.w	lunget
	bra	.nl
.l4:	cmp.w	#4,d0
	bne.s	.l5
	cmp.w	#1,lunget		; 0.149 (soleil0815: "taucht ab und kommt ohne Vorwarnung irgendwo hoch"): Warnton
	bne.s	.l4a			; und Blasen an der Stelle, an der er daheim wieder auftaucht
	move.w	#1,sndwarn
.l4a:	move.w	bhome,d0
	bsr	.bub
	cmp.w	#75,lunget		; 0.164o (soleil0815: "taucht ab und kommt so schnell wieder"): die Welt laeuft mit
	blt	.nl			; 50 Schritten je Sekunde - 1,5 s Blasen und Warnung statt 0,6 s
	move.w	bhome,bx		; wieder daheim auftauchen
	move.w	#5,lungeph
	bsr	aal_face		; 0.125: zum Helden gedreht
	bsr	.show
	bra	.nl
.l5:	bsr	.rise
	bne.s	.nl
	clr.w	lungeph
.nl:	move.w	diveph,d0
	beq	.x
	addq.w	#1,divet
	cmp.w	#1,d0
	bne.s	.d2
	bsr	.sink
	bne	.x
	move.w	#2,diveph
	clr.w	divet
	move.w	bdivex,d0		; Ziel: da, wo der Held bei der Ansage stand (0.164x)
					; 0.125 (soleil0815: "guckt immer nur in eine Richtung"): er bricht neben dem Helden
	sub.w	#50,d0			; hervor und schaut ihn an - Held in der rechten Arenahaelfte: Aal links von ihm
	move.w	d0,d1
	sub.w	v_ax,d1
	cmp.w	#160-24,d1
	blt.s	.tl
	sub.w	#40,d0
	bra.s	.tm
.tl:	add.w	#40,d0
.tm:	move.w	v_ax,d1
	cmp.w	d1,d0
	bge.s	.t1
	move.w	d1,d0
.t1:	add.w	#176,d1
	cmp.w	d1,d0
	ble.s	.t2
	move.w	d1,d0
.t2:	move.w	d0,bhome2
	move.w	#1,sndwarn
	bra	.x
.d2:	cmp.w	#2,d0
	bne.s	.d3
	move.w	bhome2,d0		; Blasen/Funken am Boden zeigen die Stelle
	bsr	.bub
	cmp.w	#100,divet		; 0.164o: wirklich 2 s Blasen (0.164n zaehlte falsch - die Welt laeuft mit 50 Schritten)
	blt.s	.x
	move.w	bhome2,bx
	move.w	#3,diveph
	bsr	aal_face
	bsr	.show
	move.w	#1,sndroar
	bra.s	.x
.d3:	bsr	.rise			; bricht schnell hervor
	bsr	.rise
	bne.s	.x
	clr.w	diveph
.x:	rts
; 0.149: Blasen ueber der Auftauchstelle d0 (bx), jedes 2. Weltbild, ueber die Koerperbreite (Mitte 72, +-40)
.bub:	move.w	frame,d1
	and.w	#2,d1
	bne.s	.bb
	move.w	d0,-(sp)
	move.w	rnd,d0
	mulu.w	#25173,d0
	add.w	#13849,d0
	move.w	d0,rnd
	and.w	#79,d0
	add.w	(sp)+,d0
	add.w	#32,d0
	move.w	#BOSS_Y+96-14,d1
	bsr	spawn_spark
.bb:	rts
; sinken: aalrise += 8, bei 88 verschwinden (Z=1 fertig)
.sink:	move.w	#6,bforce
	add.w	#8,aalrise
	cmp.w	#88,aalrise
	blt.s	.sk1
	move.w	#88,aalrise
	move.w	#1,bhide
	move.w	#2,bossclr		; letzten Rest in beiden Puffern loeschen
	moveq	#0,d0
	rts
.sk1:	moveq	#1,d0
	rts
.show:	clr.w	bhide
	move.w	#88,aalrise
	rts
; auftauchen: aalrise -= 8 (Z=1 fertig)
.rise:	move.w	#6,bforce
	sub.w	#8,aalrise
	bgt.s	.r1
	clr.w	aalrise
	moveq	#0,d0
	rts
.r1:	moveq	#1,d0
	rts
.bolt:	dc.l	bobgfx+BOLT_0_D,bobgfx+BOLT_0_M,bobgfx+BOLT_1_D,bobgfx+BOLT_1_M
	dc.l	bobgfx+BOLT_2_D,bobgfx+BOLT_2_M,bobgfx+BOLT_3_D,bobgfx+BOLT_3_M

; 0.125 Tal: Z=0 (ne) = keine Waffen (Abschnitt 8, Abschnitt 9 bis die Kiste offen ist). Zerstoert d0.
tal_noweap:
	cmp.w	#8,level
	blt.s	.ok
	bne.s	.t9
	moveq	#1,d0
	rts
.t9:	cmp.w	#9,level
	bne.s	.ok
	tst.w	tcrate
	rts
.ok:	moveq	#0,d0
	rts

crate_open:
	movem.l	d0-d1/a0-a1,-(sp)
	clr.w	tcrate
	clr.w	talsaved		; 0.126
	move.w	talabil,d0		; die Ausruestung aus der Kiste: alte Faehigkeiten dazu, die alte Waffe
	or.w	d0,abil
	bset	#4,abil+1		; 0.140: danach der volle Schild (fehlte bisher in 7-1/7-2), gleich geladen
	clr.w	shcd
	move.w	talwt,wtype
	move.w	talwl,d0
	cmp.w	#1,d0
	bge.s	.w
	moveq	#1,d0
.w:	move.w	d0,weaplvl
	move.w	#1,huddirty
	move.w	#16,shake
	move.w	#1,boomstate
	moveq	#78,d1			; "WEAPONS!"
	bsr	flash_msg
	move.w	#1,sndsecret
	move.w	#1,gstate		; Abschnitt geschafft - danach das naechste Level
	clr.w	gtimer
	move.w	#11,sndvoice		; "Stage clear"
	movem.l	(sp)+,d0-d1/a0-a1
	rts

; 0.125 (soleil0815: "man kommt nicht ueber den Boss, er drueckt einen in die Ecke, Bosse stehen nur rum - sie sollen
; springen"): Skorpion und Schmelzkoloss springen hoch und bleiben gut 1,5 s oben - man laeuft unter ihnen auf
; die andere Seite. Angekuendigt (Blinken, Brummen, "GO UNDER!"), danach dumpfer Aufprall. Ausgeloest, wenn der
; Held 1 s lang an einer Arenawand steht (in der Ecke), sonst etwa alle 10 s. Waehrend des Sprungs steht das
; Drehbuch still (btimer laeuft nicht) - kein Angriff faellt weg, kein Fenster bleibt offen.
BJUMPH	equ	72			; Sprunghoehe (Held 48 hoch - darunter ist Platz)
boss_hop:
	tst.w	lmode
	bne	.no
	tst.w	lv_boss
	beq.s	.ok
	cmp.w	#2,lv_boss
	bne	.no
.ok:	tst.w	bjph
	bne.s	.run
	tst.w	bhopreq			; 0.164x: Sprung steht im Drehbuch (B_HOP) - kommt sofort, angesagt
	beq.s	.nrq
	clr.w	bhopreq
	bra	.st
.nrq:	cmp.w	#2,lv_boss		; 0.164x Koloss: springt nicht mehr von sich aus (er bleibt rechts der Podeste)
	beq	.no
	tst.w	bopen			; nur bei geschlossenem Schwachpunkt
	bne	.no
	tst.w	bturn
	bne	.no
	tst.w	bback			; 0.164x (soleil0815: "gefangen, wenn er nah vor mir steht und es von oben kommt"):
	bne	.no			; waehrend er sich zurueckzieht und es von oben kommt, springt er nie
	tst.w	qdustt
	bne	.no
	move.l	hx,d0			; in der Ecke? (Heldenmitte naeher als 64 Pixel an einer Arenawand)
	asr.l	#4,d0
	add.w	#24,d0
	sub.w	v_ax,d0
	cmp.w	#64,d0
	blt.s	.cr
	cmp.w	#320-64,d0
	bgt.s	.cr
	clr.w	bcorner
	bra.s	.pc
.cr:	add.w	v_ax,d0			; nur wenn der Boss wirklich nah ist (Heldenmitte zur Bossmitte unter 170 Pixel)
	move.w	bx,d1			; und der letzte Sprung mindestens 4 s her ist
	add.w	#72,d1
	sub.w	d1,d0
	bpl.s	.cr1
	neg.w	d0
.cr1:	cmp.w	#170,d0
	bge.s	.pc
	cmp.w	#300,bjcool
	bgt.s	.pc
	addq.w	#1,bcorner
	cmp.w	#50,bcorner
	bge.s	.st
.pc:	tst.w	bjcool			; 0.164x (soleil0815: "feste Routine"): kein Sprung mehr nach Zeit (vorher etwa alle
	ble	.no			; 10 s) - nur aus der Ecke heraus und im Drehbuch; bjcool zaehlt nur die Sperre ab
	subq.w	#1,bjcool
	bra	.no
.st:	move.w	#1,bjph
	clr.w	bjt
	clr.w	bcorner
	move.w	#1,sndwarn
	move.w	#76,msgidx		; "GO UNDER!"
	clr.w	msgtime
.run:	addq.w	#1,bjt
	subq.w	#1,btimer		; Drehbuch steht still
	move.w	bjph,d0
	cmp.w	#1,d0
	bne.s	.r2
	move.w	bjt,d1			; Ankuendigung 30 Bilder: blinkt
	btst	#2,d1
	beq.s	.r1
	move.w	#2,bflash
.r1:	cmp.w	#30,d1
	blt.s	.set
	move.w	#2,bjph
	move.w	#1,sndroar
	bra.s	.set
.r2:	cmp.w	#2,d0			; hoch: 12 Pixel je Bild (mehr als 8 - der alte Boss wird geloescht)
	bne.s	.r3
	sub.w	#12,bjoff
	cmp.w	#-BJUMPH,bjoff
	bgt.s	.set
	move.w	#-BJUMPH,bjoff
	move.w	#3,bjph
	clr.w	bjt
	bra.s	.set
.r3:	cmp.w	#3,d0			; oben: 80 Bilder (1,6 s) - Zeit, um drunter durchzulaufen
	bne.s	.r4
	cmp.w	#80,bjt
	blt.s	.set
	move.w	#4,bjph
	move.w	#1,sndwarn
	bra.s	.set
.r4:	add.w	#12,bjoff		; runter
	blt.s	.set
	clr.w	bjoff
	clr.w	bjph
	move.w	#500,bjcool
	move.w	#16,shake
	move.w	#1,boomstate
	cmp.w	#2,lv_boss		; 0.129 (soleil0815: "der zweite Boss macht fast das Gleiche wie der erste - wenn der
	bne.s	.set			; springt, dass noch was von der Decke fliegt, dem man ausweicht"): der Schmelzkoloss
	move.w	#300,bjcool		; springt oefter, und bei der Landung fallen Brocken aus der Decke - vier, je 64 Pixel
	movem.l	d0-d5,-(sp)		; auseinander; wo der Held steht, bleibt eine Luecke
	move.w	rnd,d4
	mulu.w	#25173,d4
	add.w	#13849,d4
	move.w	d4,rnd
	lsr.w	#8,d4
	and.w	#63,d4			; Versatz 0..63
	add.w	camx,d4
	add.w	#8,d4
	moveq	#4,d5
.bj1:	move.l	hx,d0			; Luecke: nicht ueber dem Helden (40 Pixel)
	asr.l	#4,d0
	add.w	#16,d0
	sub.w	d4,d0
	bpl.s	.bj2
	neg.w	d0
.bj2:	cmp.w	#40,d0
	blt.s	.bj3
	move.w	d4,d0
	move.w	camy,d1
	addq.w	#6,d1
	moveq	#0,d2
	moveq	#14,d3
	move.w	#5,firetype
	movem.l	d4-d5,-(sp)
	bsr	spawn_fire
	movem.l	(sp)+,d4-d5
.bj3:	add.w	#64,d4
	subq.w	#1,d5
	bne.s	.bj1
	movem.l	(sp)+,d0-d5
.set:	move.w	#3,bjclr		; Saeule leeren (auch noch zwei Bilder nach der Landung)
	move.w	bossy0,d0
	add.w	bjoff,d0
	move.w	d0,by
	moveq	#1,d0			; Z=0: springt
	rts
.no:	moveq	#0,d0
	rts

; 0.125: Aal (abgetaucht, unsichtbar) sofort zum Helden drehen - Grafik ganz spiegeln, Maul neu setzen
; 0.149: Aal dreht im Laufen zum Helden - wie Skorpion/Koloss (langsam spiegeln, leuchtet dabei auf), aber nach
; 0,5 s Pause statt 2 s und schon ab 8 Pixel hinter seiner Mitte. Z=0: dreht nicht.
aal_turn:
	tst.w	bturn
	beq.s	.nt
	bsr	boss_turn_tick
	moveq	#1,d0
	rts
.nt:	tst.w	btcool
	beq.s	.ck
	subq.w	#1,btcool
	bra.s	.no
.ck:	move.l	hx,d0
	asr.l	#4,d0
	add.w	#24,d0
	move.w	bx,d1
	add.w	#72,d1
	tst.w	bface
	bne.s	.fr
	addq.w	#8,d1
	cmp.w	d1,d0
	ble.s	.no
	bra.s	.st
.fr:	subq.w	#8,d1
	cmp.w	d1,d0
	bge.s	.no
.st:	move.w	#1,bturn
	clr.w	btblk
	clr.w	btline
	moveq	#1,d0
	rts
.no:	moveq	#0,d0
	rts

aal_face:
	tst.w	bturn			; dreht sich gerade langsam: nicht dazwischen
	bne.s	.x
	movem.l	d0-d5/a0-a3,-(sp)
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#24,d0
	move.w	bx,d1
	add.w	#72,d1
	moveq	#0,d3			; gewuenscht: 0 links, 1 rechts
	cmp.w	d1,d0
	ble.s	.l
	moveq	#1,d3
.l:	cmp.w	bface,d3
	beq.s	.ok
	lea	bossdef,a3
	move.w	24(a3),d2
	add.w	d2,d2
	move.l	4(a3),d4
	sub.l	(a3),d4
	divu.w	d2,d4
	moveq	#5,d5
.bl:	move.l	(a3)+,a0
	moveq	#0,d0
	move.w	d4,d1
	bsr	boss_mirror_lines
	dbf	d5,.bl
	eor.w	#1,bface
	move.w	#50,btcool
	bsr	boss_setmx
.ok:	movem.l	(sp)+,d0-d5/a0-a3
.x:	rts

; 0.159: solange qdustt laeuft, faellt jedes zweite Bild ein Broesel aus der Decke - der Reihe nach in jeder der
; Spalten, in die gleich ein Brocken faellt, nie ueber der Luecke (qgap, qgap+1). Dazu zaehlt hier die Haltezeit
; der Ansage herunter (bmsghold). Zerstoert d0-d2.
quake_dust:
	tst.w	bmsghold
	beq.s	.nh
	subq.w	#1,bmsghold
	bne.s	.nh
	move.w	#1,bardirty		; Ansage abgelaufen: wieder im Wechsel mit dem Lebensbalken
.nh:	tst.w	qdustt
	beq.s	.x
	subq.w	#1,qdustt
	btst	#0,qdustt+1
	bne.s	.x
.nc:	addq.w	#1,qcol
	and.w	#7,qcol
	move.w	qcol,d0
	move.w	d0,d2
	sub.w	qgap,d2
	cmp.w	#1,d2
	bls.s	.nc
	mulu.w	#40,d0
	add.w	camx,d0
	add.w	#16,d0
	move.w	rnd,d1
	mulu.w	#25173,d1
	add.w	#13849,d1
	move.w	d1,rnd
	lsr.w	#8,d1
	and.w	#7,d1
	add.w	d1,d0
	move.w	camy,d1
	addq.w	#8,d1
	move.b	#2,debdn
	clr.b	debkind
	tst.w	ethm			; Giesserei/Labor/Kern: Metallsplitter
	beq.s	.dk
	move.b	#1,debkind
.dk:	bsr	spawn_debris
	clr.b	debdn
	clr.b	debkind
.x:	rts

; 0.164x (soleil0815: "zu schnell, man kann als Mensch nicht reagieren"): die Welt laeuft mit 50 Schritten je
; Sekunde, die Drehbuecher waren aber in 25 Bildern je Sekunde gedacht (Ansagen 0,5 s statt 1 s, Fenster 1,5 statt
; 3 s). Jetzt zaehlt das Drehbuch in halben Schritten: 25 Drehbuch-Bilder = 1 s. Jedes Bild nur einmal ausfuehren
; (steht der Zaehler, etwa beim Sprung, wiederholt sich nichts).
; 0.164x: leben noch Drohnen des Bosses (Hinterhalt laeuft noch oder Drohne im Bild +-96 Pixel)? Z=0 wenn ja
boss_drones:
	movem.l	d0-d3/a0,-(sp)
	moveq	#1,d1
	tst.w	ambn
	bne.s	.x
	lea	enemies,a0
	move.w	#NENEMY-1,d2
.l:	tst.w	E_ALIVE(a0)
	beq.s	.n
	move.w	E_TYPE(a0),d3		; 0.164z: Drohnen und Helfer (Kriecher, Waechter, Drohne, Schwarm)
	beq.s	.n
	cmp.w	#4,d3
	bhi.s	.n
	move.w	E_X(a0),d3
	asr.w	#2,d3
	sub.w	camx,d3
	cmp.w	#-96,d3
	blt.s	.n
	cmp.w	#416,d3
	bgt.s	.n
	move.w	E_Y(a0),d3
	sub.w	camy,d3
	cmp.w	#-96,d3
	blt.s	.n
	cmp.w	#GH+96,d3
	bgt.s	.n
	bra.s	.x
.n:	lea	ESIZE(a0),a0
	dbf	d2,.l
	moveq	#0,d1
.x:	tst.w	d1
	movem.l	(sp)+,d0-d3/a0
	rts

boss_script:
	moveq	#0,d0			; 0.164y (soleil0815: "zackiger, dass man was zu tun hat - die Mechaniken bleiben"):
	move.w	btimer,d0		; das Drehbuch laeuft mit 37,5 Bildern je Sekunde (3/4 der Weltschritte) statt 25 -
	mulu.w	#3,d0			; alle Ablaeufe ein Drittel schneller, Reihenfolge und Abstaende im Verhaeltnis gleich
	lsr.l	#2,d0
	cmp.w	bslast,d0
	beq.s	.x0
	move.w	d0,bslast
	tst.w	lungeph			; 0.164y: Vorstoss/Abtauchen des Aals laufen nach eigener Uhr - bis sie fertig sind,
	bne.s	.x0			; wartet das Drehbuch (sonst ginge der Kern mitten darin auf)
	tst.w	diveph
	bne.s	.x0
	tst.w	addsup			; 1.0: Helfer weg? Dann darf der Boss wieder Schaden nehmen
	beq.s	.nau
	bsr	boss_drones
	bne.s	.nau
	clr.w	addsup
.nau:	tst.w	bwaitamb		; 0.164x (soleil0815: "die Drohnen sollen nicht verschwinden - ich muss sie abschiessen"):
	beq.s	.nwa			; B_WAIT haelt das Drehbuch an, bis die Drohnen weg sind (hoechstens 25 s)
	subq.w	#1,bwaitamb
	beq.s	.nwa
	bsr	boss_drones
	bne.s	.x0
	clr.w	bwaitamb
.nwa:	move.w	bspos,d6		; 0.164x: eigener Zaehler - in Phase 2 darf eine Runde laenger sein (angehaengte
	addq.w	#1,d6			; Angriffe), ohne dass die Stelle im Ablauf springt
	move.w	36(a3),d0
	tst.w	bphase2
	beq.s	.ln
	move.w	lv_boss,d1
	add.w	d1,d1
	move.w	.len2(pc,d1.w),d1
	beq.s	.ln
	move.w	d1,d0
.ln:	cmp.w	d0,d6
	blo.s	.ln2
	moveq	#0,d6
.ln2:	move.w	d6,bspos			; d6 = Bild im Ablauf
	move.l	38(a3),a2
.l:	move.w	(a2)+,d0
	bmi.s	.x
	move.w	(a2)+,d1
	move.w	(a2)+,d2
	cmp.w	d6,d0
	bne.s	.l
	btst	#8,d1
	beq.s	.go
	BHPCMP	60
	bgt.s	.l
.go:	and.w	#$ff,d1
	add.w	d1,d1
	movem.l	d6/a2-a3,-(sp)
	move.w	.tab(pc,d1.w),d1
	jsr	.tab(pc,d1.w)
	movem.l	(sp)+,d6/a2-a3
	bra.s	.l
.x:
.x0:	rts
; 0.164x: Rundenlaenge in Phase 2 (0 = wie Phase 1) - Skorpion, Leviathan, Koloss, Aal, Erzfresser, Herz, Roboter
.len2:	dc.w	0,0,0,0,0,883,0
.tab:	dc.w	.msg-.tab,.blink-.tab,.open-.tab,.close-.tab,.floor-.tab,.mark-.tab
	dc.w	.drop-.tab,.fan-.tab,.wall-.tab,.row-.tab,.quake-.tab,.warn-.tab,.beam-.tab
	dc.w	.pull-.tab,.rocks-.tab,.erupt-.tab,.arm-.tab,.zap-.tab,.lunge-.tab,.dive-.tab,.spark-.tab
	dc.w	.miss-.tab,.orb-.tab,.ring-.tab,.drone-.tab,.dust-.tab,.strike-.tab,.back-.tab,.hop-.tab,.walk-.tab
	dc.w	.fly-.tab,.calm-.tab,.wait-.tab,.adds-.tab
; 0.164z (soleil0815: "bei den Bossen am Boden Helfer aus den Levels - dann hat man einen Grund, Bomben zu zuenden"):
; Wert = Typ * 256 + Anzahl. Schwarm (4) fliegt von rechts auf Heldenhoehe herein, Kriecher (1) und Waechter (2)
; treten vor dem Boss aus (Labor: Tankmutanten, die springen; Giesserei: Hammerwaechter). Danach wartet das
; Drehbuch (B_WAIT), bis sie weg sind - der Boss greift solange nicht an.
.adds:
	ifd	NOHELP			; Testfassung (1.0.1): ohne Helfer (Kampflaenge und Tod pruefen)
	rts
	endif
	move.w	d2,d6
	lsr.w	#8,d6			; d6 = Typ
	and.w	#$ff,d2
	subq.w	#1,d2
	bmi	.adx
	moveq	#0,d7			; d7 = laufender Versatz
.adl:	movem.l	d2/d6-d7,-(sp)
	bsr	ev_slot
	beq	.adz
	move.w	d6,E_TYPE(a0)
	cmp.w	#4,d6
	bne.s	.adg
	move.w	camx,d0			; Schwarm: rechts im Bild, je 26 Pixel versetzt (200..278 - weiter rechts, im Boss
	add.w	#200,d0			; oder an der Wand, vergingen sie sofort und einer blieb stehen)
	add.w	d7,d0
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#14,d1
	move.l	hx,d2			; steht der Held in der rechten Bildhaelfte, kommt der Schwarm hoch ueber ihm -
	asr.l	#4,d2			; sonst traefe er ihn nach Sekundenbruchteilen im Ruecken
	sub.w	camx,d2
	cmp.w	#160,d2
	blt.s	.adq
	sub.w	#48,d1
.adq:
	move.w	#-6,E_VX(a0)
	moveq	#1,d3
	bra.s	.ads
.adg:	move.l	hx,d0			; am Boden: auf der dem Helden abgewandten Arenaseite (0.165a, soleil0815: "beim Aal
	asr.l	#4,d0			; kamen keine" - sie traten vor dem Boss aus, und der stand ueber dem Helden),
	add.w	#24,d0			; je 30 Pixel versetzt zur Mitte hin
	sub.w	v_ax,d0
	cmp.w	#144,d0
	blt.s	.adr
	move.w	v_ax,d0			; Held rechts: links herein
	add.w	#24,d0
	add.w	d7,d0
	bra.s	.adf
.adr:	move.w	v_ax,d0			; Held links: rechts herein
	add.w	#232,d0
	sub.w	d7,d0
.adf:
	move.w	#BOSS_Y+96-24,d1
	cmp.w	#2,d6
	bne.s	.adh
	sub.w	#8,d1			; Waechter ist 32 hoch
.adh:	move.w	#-3,E_VX(a0)
	lea	hptab,a1
	moveq	#0,d3
	move.b	(a1,d6.w),d3
	exg	d1,d3
	bsr	hpscale
	exg	d1,d3
.ads:	lsl.w	#2,d0
	move.w	d0,E_X(a0)
	move.w	d1,E_Y(a0)
	move.w	d1,E_BASEY(a0)
	move.w	d7,E_ANIM(a0)
	move.w	d3,E_HP(a0)
	move.w	#1,E_ALIVE(a0)
	clr.w	nearcnt
	cmp.w	#4,d6
	bne.s	.ado
	bset	#6,E_ALIVE+1(a0)	; Schwarm sofort wach (sonst einzeln nachgereicht)
	bra.s	.adn
.ado:
	movem.l	d0-d1,-(sp)		; Auftritt: kleine Explosion an der Stelle
	asr.w	#2,d0
	add.w	#8,d0
	bsr	spawn_sexpl
	movem.l	(sp)+,d0-d1
.adn:	movem.l	(sp)+,d2/d6-d7
	add.w	#30,d7
	cmp.w	#4,d6
	bne.s	.adm
	subq.w	#4,d7			; Schwarm dichter
.adm:	dbf	d2,.adl
.adx:	move.w	#1,sndwarn
	rts
.adz:	movem.l	(sp)+,d2/d6-d7
	rts
.wait:	move.w	#940,bwaitamb		; 0.164x: auf die Drohnen warten (25 s * 37,5 Drehbuch-Bilder)
	move.w	#1,addsup		; 1.0: und bis sie weg sind, nimmt der Boss keinen Schaden (auch nach den 25 s)
	rts
; 0.164x (soleil0815: "nicht tausend Sachen gleichzeitig"): die Irrlichter erloeschen, bevor der naechste Angriff kommt
.calm:	clr.w	ambn
	lea	enemies,a0
	move.w	#NENEMY-1,d0
.ck0:	tst.w	E_ALIVE(a0)
	beq.s	.ck1
	clr.w	E_ALIVE(a0)
	movem.l	d0/a0,-(sp)
	move.w	E_X(a0),d0
	asr.w	#2,d0
	move.w	E_Y(a0),d1
	bsr	spawn_sexpl
	movem.l	(sp)+,d0/a0
.ck1:	lea	ESIZE(a0),a0
	dbf	d0,.ck0
	clr.w	nearcnt
	rts
.fly:	move.w	d2,bflyt		; 0.164x Herz: Rundflug (Wert Schritte)
	move.w	#1,sndwarn
	rts
.walk:	move.w	d2,bwalkt		; 0.164x Koloss: Wert Bilder lang darf er auf den Helden zugehen
	rts
; 0.164x Skorpion: Rueckzug an die Wand auf seiner Seite (weg vom Helden) - die Luecke im Steinschlag liegt dann
; auf der Seite des Helden (B_DUST waehlt sie aus einer festen Folge je Seite)
.back:	move.w	#1,bback
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#24,d0
	move.w	bx,d1
	add.w	#72,d1
	move.w	v_ax,d2
	cmp.w	d1,d0
	bgt.s	.bq1x
	add.w	#152,d2			; Held links vom Boss: an die rechte Wand
	clr.w	bbside
	bra.s	.bq2x
.bq1x:	addq.w	#8,d2			; Held rechts: an die linke Wand
	move.w	#1,bbside
.bq2x:	move.w	d2,bbtx
	move.w	#1,sndwarn
	rts
.hop:	move.w	#1,bhopreq		; 0.164x: angesagter Sprung (GO UNDER!) - drunter durch auf die andere Seite
	rts
; 0.159 (soleil0815: "Bosse lesbar - echte, wiederkehrende Ablaeufe"): das Beben kuendigt sich an. B_DUST waehlt die Luecke
; aus einer festen Folge (qseq - bei jedem Kampf gleich, lernbar) und laesst Wert Bilder lang Broesel aus der Decke
; rieseln - ueberall, wo gleich Brocken fallen, nur nicht ueber der Luecke. B_QUAKE laesst die Brocken dann dort fallen.
; 0.159: der grosse Angriff (Feuerwalze, shield_strike) steht jetzt fest im Ablauf - immer an derselben Stelle,
; waehrend der Kern offen ist: mit dem Schild schiesst man weiter, ohne springt man (bzw. rollt als Kugel durch).
.strike:	btst	#2,abil+1		; ohne Kugel (vor 1-2) kein grosser Angriff
	beq.s	.stx
	tst.w	sstkt
	bne.s	.stx
	move.w	#1,sstkt
	moveq	#26,d1			; "JUMP!"
	tst.w	sstkk
	beq.s	.st1
	moveq	#50,d1			; "ROLL BALL!"
.st1:	btst	#4,abil+1
	beq.s	.st2
	moveq	#MSG_SHLD,d1		; mit Schild: "SHIELD!"
.st2:	move.w	d1,msgidx
	clr.w	msgtime
	move.w	#1,huddirty
	move.w	#50,bmsghold
	move.w	#1,sndwarn
	move.w	#20,bwhite
.stx:	rts
.dust:	move.w	d2,qdustt
	cmp.w	#2,lv_boss		; 0.164x Koloss: keine Luecke - Deckung gibt es nur unter den Podesten
	bne.s	.dkk
	move.w	#-10,qgap
	bra	.du1
.dkk:	tst.w	lv_boss			; 0.164x Skorpion: Luecke auf der Seite des Helden, feste Folge je Seite
	bne.s	.du0
	move.w	qn,d0
	moveq	#0,d1
	cmp.w	#3,d0
	blo.s	.du2
	clr.w	qn
	moveq	#0,d0
.du2:	tst.w	bbside
	beq.s	.du3
	addq.w	#3,d0
.du3:	move.b	.sseq(pc,d0.w),d0
	ext.w	d0
	move.w	d0,qgap
	addq.w	#1,qn
	bra.s	.du1
.du0:	move.w	qn,d0
	move.b	.qseq(pc,d0.w),d0
	ext.w	d0
	move.w	d0,qgap
	addq.w	#1,qn
	cmp.w	#6,qn
	blt.s	.du1
	clr.w	qn
.du1:	move.w	#8,shake
	move.w	#1,sndwarn
	rts
.qseq:	dc.b	2,5,0,4,1,3		; Luecke: Spalten n und n+1 von 8 (je 40 Pixel)
.sseq:	dc.b	0,2,1,5,4,5		; 0.164x Skorpion: Boss rechts -> Luecke links (0,2,1), Boss links -> rechts (5,4,5)
.drone:
	ifd	NOHELP
	rts
	endif
	move.w	d2,ambn			; 0.131 Nexus Heart: Irrlichter brechen aus der Arenadecke (Hinterhalt-Ablauf)
	move.w	#6,ambt
	clr.w	ambi			; 0.164y (soleil0815: "die Drohnen muessten dort auftauchen, wo der Held steht - dann
	move.l	hx,d0			; koennte ich eine Bombe zuenden"): ueber dem Helden aus der Decke, je 28 Pixel links
	asr.l	#4,d0			; und rechts von seiner Mitte (vorher rechts oben beim Boss)
	add.w	#24+72,d0
	move.w	d0,ambhx
	move.w	#1,sndwarn
	rts
.miss:	move.w	bx,d0			; 0.122: aus der Luke oben im Rumpf (kein aufgesetztes Geschuetz mehr)
	add.w	#BOSS2_GUN_TOP_X-8,d0
	move.w	by,d1
	add.w	#BOSS2_GUN_TOP_Y-4,d1
	moveq	#-9,d2
	moveq	#-4,d3
	move.w	#7,firetype
	move.w	#12,turfire
	move.w	#1,sndefire
	bra	spawn_fire
.orb:	move.w	bx,d0
	add.w	bmx,d0
	move.w	by,d1
	add.w	30(a3),d1
	subq.w	#5,d1
	moveq	#-6,d2
	moveq	#0,d3
	move.w	#6,firetype
	move.w	#1,boomstate
	bra	spawn_fire
.ring:	move.w	bx,d0
	add.w	bmx,d0
	sub.w	#16,d0
	move.l	hy,d1			; auf Hoehe des Gleiters
	asr.l	#4,d1
	add.w	#14,d1
	moveq	#-10,d2
	moveq	#0,d3
	move.w	#5,firetype
	move.w	#1,sndwarn
	bra	spawn_fire
.arm:	move.w	#1,armph		; 0.106 Skorpion: Fangarm holt aus (Warnung) und schlaegt zu - eigener Angriff
	rts
.zap:	move.w	#AZAPT,zapt		; 0.114 Aal: Stromstoss - der Boden steht unter Strom
	move.w	#1,sndarc		; (kein Beben: der Boss wird ohne Maske kopiert, Beben liesse Reste stehen)
	rts
.lunge:	move.w	#1,lungeph		; 0.114 Aal: Vorstoss (holt aus, schnellt nach links, taucht ab, kommt heim)
	clr.w	lunget
	move.w	bx,bhome
	rts
.dive:	move.w	#1,diveph		; 0.114 Aal: abtauchen, unter dem Helden hervorbrechen
	clr.w	divet
	move.l	hx,d0			; 0.164x: Ziel ist, wo du bei der Ansage standest (nicht nachgefuehrt)
	asr.l	#4,d0
	move.w	d0,bdivex
	rts
.spark:	move.w	rnd,d0			; 0.114 Aal laedt auf: Funken am Maul
	mulu.w	#25173,d0
	add.w	#13849,d0
	move.w	d0,rnd
	move.w	d0,d1
	and.w	#31,d0
	add.w	bx,d0
	add.w	#6,d0
	lsr.w	#8,d1
	and.w	#15,d1
	add.w	by,d1
	add.w	#58,d1
	bsr	spawn_spark
	move.w	#1,sndhiss
	rts
.erupt:	move.w	rainx,d0		; 0.89 Koloss: fluessiges Metall schiesst aus dem Bodenriss hoch
	add.w	d2,d0
	subq.w	#8,d0
	move.w	#BOSS_Y+96-26,d1
	moveq	#0,d2
	moveq	#-26,d3
	move.w	#5,firetype
	movem.l	d0-d1,-(sp)
	bsr	spawn_fire
	movem.l	(sp)+,d0-d1
	add.w	#14,d1			; zweiter Tropfen dicht dahinter: eine Saeule
	moveq	#0,d2
	moveq	#-26,d3
	move.w	#5,firetype
	bsr	spawn_fire
	move.w	#1,sndflame
	rts
.pull:	move.w	d2,pullt
	move.w	#1,sndwarn
	rts
.rocks:	lea	enemies,a0		; freien Platz in der Gegnerliste suchen
	move.w	#NENEMY-1,d0
.rf:	tst.w	E_ALIVE(a0)
	beq.s	.rk
	lea	ESIZE(a0),a0
	dbf	d0,.rf
	rts
.rk:	move.w	#8,E_TYPE(a0)
	move.w	bx,d0
	addq.w	#6,d0
	lsl.w	#2,d0
	move.w	d0,E_X(a0)
	move.w	by,d0
	add.w	#42,d0			; aus dem Schlund (0.124: Mitte by+58), Brocken 32 hoch
	add.w	d2,d0
	move.w	d0,E_Y(a0)
	move.w	d0,E_BASEY(a0)
	move.w	btimer,E_ANIM(a0)
	move.w	#-3,E_VX(a0)
	move.w	#4,E_HP(a0)
	move.w	#1,E_ALIVE(a0)
	clr.w	nearcnt			; 0.98: Nah-Liste neu bauen
	clr.w	E_FLASH(a0)
	clr.w	E_TIMER(a0)
	clr.w	E_GROUP(a0)
	move.w	#1,boomstate		; dumpfer Auswurf
	rts
.beam:	move.w	#1,sndwarn
	move.w	#75,bbeamt
	move.w	#BOSS_Y+96-12,d0	; zu Fuss: knapp ueber dem Boden - ueberspringen
	tst.w	lmode
	beq.s	.bm1
	move.w	#56,d0			; im Flug: auf Hoehe des Schlunds (0.124) - nach oben oder unten weg
	tst.w	skyfly			; 0.121 (soleil0815: "der Strahl kommt nicht aus dem Leviathan, sondern drueber"):
	beq.s	.bm2			; Leviathan - immer genau auf Hoehe des gruenen Kerns
	move.w	#43,d0
	bra.s	.bm0
.bm2:	add.w	d2,d0
.bm0:	move.w	d0,bbeamo		; Abstand zur Bossoberkante - der Strahl wandert mit dem Boss
	add.w	by,d0
.bm1:	move.w	d0,bbeamy
	rts
.warn:	move.w	#1,sndwarn
	lea	warns,a0		; Einschlagstelle anzeigen: am Boden unter rainx+Wert (Flug: auf Hoehe rainy+Wert)
	moveq	#NWARN-1,d0
.wf:	tst.w	4(a0)
	beq.s	.wok
	addq.l	#6,a0
	dbf	d0,.wf
	rts
.wok:	move.w	rainx,d0
	subq.w	#8,d0
	move.w	#BOSS_Y+96-18,d1
	tst.w	lmode
	bne.s	.wfl
	add.w	d2,d0
	bra.s	.wst
.wfl:	move.w	rainy,d1
	add.w	d2,d1
	subq.w	#8,d1
.wst:	move.w	d0,(a0)
	move.w	d1,2(a0)
	move.w	#58,4(a0)
	rts
.msg:	move.w	d2,msgidx
	clr.w	msgtime
	move.w	#1,huddirty
	cmp.w	#27,d2			; 0.164x: jede Ansage ausser HIT CORE! beginnt einen Angriff - der Boss steht still
	beq.s	.msg1			; (Roboter stapft nicht, Herz fliegt nicht los), bis der Kern aufgeht
	move.w	#1,bbusy
.msg1:	move.w	#50,bmsghold		; 0.159: die Ansage steht jetzt 2 s fest im Meldungsfeld (vorher konnte gerade der
	rts				; Lebensbalken dran sein - die Antwort war dann bis zu 2,5 s nicht zu lesen)
.blink:	move.w	d2,bwhite
	moveq	#2,d0			; 0.108: tiefer Schlag statt Heldenlaser (ernster Bossklang)
	cmp.w	#26,msgidx		; 0.159: jede Antwort hat ihren Ton - JUMP! hoeher, FIND GAP! tiefer, AMBUSH! hell
	bne.s	.bk1
	moveq	#4,d0
.bk1:	cmp.w	#28,msgidx
	bne.s	.bk2
	moveq	#5,d0
.bk2:	cmp.w	#33,msgidx
	bne.s	.bk3
	moveq	#6,d0
.bk3:	move.w	d0,sndclink
	rts
.open:	move.w	#1,bopen
	clr.w	bback			; 0.164x: Rueckzug vorbei
	clr.w	bbusy
	clr.w	barmsg
	clr.w	bwinhit			; 0.106
	ifd	WINLOG
	move.w	bspos,wlopen
	move.w	#99,wlt
	endif
	rts
.close:	clr.w	bopen
	ifd	WINLOG			; Testfassung (1.0.1): Punkte = Schaden der letzten drei Fenster (je zwei Stellen)
	movem.l	d0-d1,-(sp)
	move.l	score,d0
	divu.w	#10000,d0
	clr.w	d0
	swap	d0
	mulu.w	#100,d0
	move.w	wlt,d1
	cmp.w	#99,d1
	bls.s	.wl1
	moveq	#99,d1
.wl1:	add.l	d1,d0
	move.l	d0,score
	move.w	#1,scoredirty
	movem.l	(sp)+,d0-d1
	endif
	rts
.floor:	cmp.w	#6,lv_boss		; 0.164x Roboter (soleil0815: "der trifft mich mit seiner Hand immer"): die Druckwelle
	bne.s	.fl9			; rollt erst nach dem Schlag von der Faust weg nach beiden Seiten - langsam
	move.w	rainx,d0
	sub.w	#16,d0
	move.w	#BOSS_Y+96-12,d1
	moveq	#-8,d2
	moveq	#0,d3
	move.w	#1,firetype
	movem.l	d0-d1,-(sp)
	bsr	spawn_fire
	movem.l	(sp)+,d0-d1
	add.w	#16,d0
	moveq	#8,d2
	moveq	#0,d3
	move.w	#1,firetype
	bsr	spawn_fire
	move.w	#1,boomstate
	rts
.fl9:	move.w	bx,d0			; Feuer rollt am Boden entlang
	addq.w	#8,d0
	move.w	#BOSS_Y+96-12,d1
	moveq	#-8,d2			; 0.164x (soleil0815: "zu schnell"): 2 Pixel je Schritt statt 3
	moveq	#0,d3
	tst.w	bface			; 0.89: nach rechts gedreht - Feuer rollt nach rechts
	beq.s	.fl0
	move.w	24(a3),d0
	lsl.w	#4,d0
	add.w	bx,d0
	sub.w	#40,d0
	moveq	#8,d2
.fl0:
	move.w	#1,firetype
	cmp.w	#2,lv_boss
	bne.s	.fl1
	move.w	#5,firetype
.fl1:	bsr	spawn_fire
	move.w	#1,boomstate
	rts
.mark:	move.w	#1,sndwarn
	cmp.w	#6,lv_boss		; 0.132 Roboter: der linke Arm holt aus und schlaegt in 60 Bildern auf den Zielpunkt
	bne.s	.mk6
	move.w	#84,rbarmt
	clr.w	rbside			; 0.157: Held rechts von der Robotermitte -> der rechte Arm schlaegt
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#24,d0
	move.w	bx,d1
	add.w	#56,d1
	cmp.w	d1,d0
	ble.s	.mk6
	move.w	#1,rbside
.mk6:
	ifd	DBGRB			; Testfassung (0.157): Kristalle = Seite, Punkte = Held - Robotermitte + 500
	move.w	rbside,crystals
	move.l	hx,d0
	asr.l	#4,d0
	add.w	#24+500,d0
	sub.w	bx,d0
	sub.w	#56,d0
	ext.l	d0
	move.l	d0,score
	move.w	#1,huddirty
	move.w	#1,scoredirty
	endif
	move.l	hx,d0			; Zielpunkt merken (dort schlaegt es gleich ein)
	asr.l	#4,d0
	add.w	#24,d0
	cmp.w	#2,lv_boss		; 0.164x Koloss: die Risse gluehen immer unter den Podesten (feste Stelle, Variante A)
	bne.s	.mk1
	move.w	v_ax,d0
	add.w	#64,d0			; Saeulen bei 40-88: genau unter dem oberen Podest - raus nach rechts oder aufs Podest
	bra.s	.mk1
	move.w	hvel,d1
	muls.w	#3,d1
	asr.w	#1,d1
	cmp.w	#80,d1
	ble.s	.mk2
	moveq	#80,d1
.mk2:	cmp.w	#-80,d1
	bge.s	.mk3
	moveq	#-80,d1
.mk3:	add.w	d1,d0
	move.w	v_ax,d1			; in der Arena bleiben
	add.w	#56,d1
	cmp.w	d1,d0
	bge.s	.mk4
	move.w	d1,d0
.mk4:	add.w	#208,d1
	cmp.w	d1,d0
	ble.s	.mk1
	move.w	d1,d0
.mk1:	move.w	d0,rainx
	move.l	hy,d0
	asr.l	#4,d0
	add.w	#20,d0
	move.w	d0,rainy
	rts
.drop:	move.w	rainx,d0		; faellt von oben auf den Zielpunkt (+ Versatz)
	add.w	d2,d0
	subq.w	#8,d0
	move.w	camy,d1
	addq.w	#6,d1
	moveq	#0,d2
	moveq	#22,d3
	move.w	#1,firetype
	cmp.w	#2,lv_boss
	bne.s	.dr1
	move.w	#5,firetype
.dr1:	bra	spawn_fire
.fan:	move.w	d2,d5			; Faecher aus dem Schwachpunkt (d2 Schuesse)
	subq.w	#1,d5
	move.w	d5,d4
	mulu.w	#-4&$ffff,d4		; Start: -(n-1)*4 (0.164n: Faecher weiter auf - in jeder Luecke hat der Held Platz)
.fn1:	move.w	bx,d0
	add.w	bmx,d0
	move.w	by,d1
	add.w	30(a3),d1
	moveq	#-10,d2
	tst.w	bface			; 0.89: nach rechts gedreht
	beq.s	.fn3
	moveq	#10,d2
.fn3:
	move.w	d4,d3
	move.l	a0,-(sp)		; 0.101 (soleil0815): Skorpion Plasma-Orb, Schmelzkoloss Raketen, Robo-Aal Rotorblaetter
	move.w	lv_boss,firetype
	lea	.bft(pc),a0
	add.w	firetype,a0
	move.b	(a0),firetype+1
	clr.b	firetype
	move.l	(sp)+,a0
	bra.s	.fn2
.bft:	dc.b	6,2,7,8,5,6,6,5		; lv_boss: 0 Skorpion, 1 Leviathan, 2 Koloss, 3 Aal, 4 Erzfresser, 5 Nexus Heart (Feuerkugel), 6 Roboter (Plasmakugel)
.fn2:	movem.l	d4-d5,-(sp)
	bsr	spawn_fire
	movem.l	(sp)+,d4-d5
	addq.w	#8,d4			; 0.164n: Abstand 8 statt 6
	dbf	d5,.fn1
	move.w	#1,boomstate
	rts
.wall:	move.w	rnd,d0			; Plasmawand mit Luecke
	mulu.w	#25173,d0
	add.w	#13849,d0
	move.w	d0,rnd
	lsr.w	#8,d0
	and.l	#$ff,d0
	divu.w	#9,d0
	swap	d0
	move.w	d0,d4			; Luecke: Platz d4..d4+3
	moveq	#0,d5
.pwl:	move.w	d5,d0
	sub.w	d4,d0
	cmp.w	#3,d0
	bls.s	.pwn
	move.w	bx,d0
	addq.w	#8,d0
	move.w	d5,d1
	mulu.w	#18,d1
	add.w	camy,d1
	add.w	#6,d1
	moveq	#-8,d2
	moveq	#0,d3
	move.w	#4,firetype		; 0.130 (soleil0815: "die neuen Strahlen raus"): wieder Leviathan-Kapseln wie bis 0.127
	movem.l	d4-d5,-(sp)
	bsr	spawn_fire
	movem.l	(sp)+,d4-d5
.pwn:	addq.w	#1,d5
	cmp.w	#13,d5
	blt.s	.pwl
	move.w	#1,boomstate
	rts
.row:	move.w	bx,d0			; Schuss auf der gemerkten Hoehe (+ Versatz)
	addq.w	#8,d0
	move.w	rainy,d1
	add.w	d2,d1
	subq.w	#5,d1
	moveq	#-11,d2
	cmp.w	#3,lv_boss		; 0.164x Aal (soleil0815: "die Kugeln zu schnell"): zwei Drittel des Tempos
	bne.s	.ro9
	moveq	#-7,d2
.ro9:	moveq	#0,d3
	tst.w	bface
	beq.s	.ro0
	move.w	24(a3),d0
	lsl.w	#4,d0
	add.w	bx,d0
	sub.w	#40,d0
	neg.w	d2
.ro0:
	move.l	a0,-(sp)		; 0.101: Schussform je Boss (Orb, Rakete, Rotorblatt)
	move.w	lv_boss,firetype
	lea	.bft(pc),a0
	add.w	firetype,a0
	move.b	(a0),firetype+1
	clr.b	firetype
	move.l	(sp)+,a0
	bra	spawn_fire
.quake:	move.w	#30,shake		; Stampfer: ueberall fallen Brocken, nur eine Luecke bleibt
	move.w	#1,boomstate
	clr.w	qdustt
	move.w	qgap,d4			; 0.159: die Luecke, die der Staub gezeigt hat (feste Folge statt Zufall)
	cmp.w	#2,lv_boss		; 0.166a Koloss (soleil0815: "oben auf dem Podest bekomme ich auch nichts ab - physikalischer
	bne.s	.qk9			; Bloedsinn"): Brocken dicht an dicht alle 20 Pixel - zwischen zwei Brocken passt
	moveq	#0,d5			; kein Held mehr; sicher ist nur, was unter einem Podest liegt
.qk:	move.w	d5,d0
	mulu.w	#20,d0
	add.w	camx,d0
	addq.w	#2,d0
	move.w	camy,d1
	addq.w	#6,d1
	moveq	#0,d2
	moveq	#16,d3
	move.w	#5,firetype
	move.w	d5,-(sp)
	bsr	spawn_fire
	move.w	(sp)+,d5
	addq.w	#1,d5
	cmp.w	#15,d5
	blt.s	.qk
	rts
.qk9:	moveq	#0,d5
.ql:	move.w	d5,d0
	sub.w	d4,d0
	cmp.w	#1,d0
	bls.s	.qn
	move.w	d5,d0
	mulu.w	#40,d0
	add.w	camx,d0
	add.w	#12,d0
	move.w	camy,d1
	addq.w	#6,d1
	moveq	#0,d2
	moveq	#16,d3
	move.w	#5,firetype
	movem.l	d4-d5,-(sp)
	bsr	spawn_fire
	movem.l	(sp)+,d4-d5
.qn:	addq.w	#1,d5
	cmp.w	#8,d5
	blt.s	.ql
	rts

; 0.164 (soleil0815: "beim zweiten Boss kann man sich an eine Stelle stellen, wo man immer absolut safe ist"): auf den
; Simsen links in der Koloss-Arena (2-2) traf nichts - Feuer rollt am Boden, Metall bricht aus dem Boden. Steht der
; Held dort laenger als knapp 2 s (45 Weltschritte), schiesst der Koloss eine gezielte Rakete hin - runterspringen
; oder ausweichen. Aendert keine Register.
kol_ledge:
	cmp.w	#2,lv_boss
	bne.s	.x
	tst.w	gstate
	bne.s	.x
	tst.w	bhide
	bne.s	.x
	move.l	d1,-(sp)
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#47,d1			; Fuesse
	cmp.w	#BOSS_Y+96-24,d1
	blt.s	.up
	clr.w	kolledge
	move.l	(sp)+,d1
.x:	rts
.up:	move.l	(sp)+,d1
	addq.w	#1,kolledge
	cmp.w	#45,kolledge
	blo.s	.x
	clr.w	kolledge
	movem.l	d0-d7/a0-a3,-(sp)
	move.l	hx,d4			; Ziel: Heldenmitte
	asr.l	#4,d4
	add.w	#24,d4
	move.l	hy,d5
	asr.l	#4,d5
	add.w	#22,d5
	move.w	bx,d0			; aus dem oberen Geschuetz
	add.w	#24,d0
	tst.w	bface
	beq.s	.l
	add.w	#80,d0
.l:	move.w	by,d1
	add.w	#36,d1
	move.w	d4,d2
	sub.w	d0,d2
	move.w	d5,d3
	sub.w	d1,d3
	move.w	d2,d6			; groesserer Betrag -> Tempo 12 (3 Pixel je Bild)
	bpl.s	.a1
	neg.w	d6
.a1:	move.w	d3,d7
	bpl.s	.a2
	neg.w	d7
.a2:	cmp.w	d7,d6
	bhs.s	.a3
	move.w	d7,d6
.a3:	tst.w	d6
	beq.s	.n
	muls.w	#12,d2
	divs.w	d6,d2
	muls.w	#12,d3
	divs.w	d6,d3
	move.w	#7,firetype
	bsr	spawn_fire
	move.w	#1,sndwarn
.n:	movem.l	(sp)+,d0-d7/a0-a3
	rts

; 0.106 (soleil0815: "Bosse lesbar wie bei Dark Souls"): ein Angriff nach dem anderen in fester Reihenfolge, jeder mit
; eigener Ankuendigung (Meldung, Blinken/Pose, Klang) und genau einer Antwort; danach steht der Boss 3 s still, der
; Schwachpunkt glueht - nur dann zaehlen Treffer (je Fenster hoechstens ein Neuntel der Energie). 3 Durchgaenge.
; SKORPION (465 Bilder = 18,6 s): Feuerwellen -> springen; Fangarm holt aus -> Abstand; Einschlaege -> weggehen
; (0.159: nichts auf Bild 0 - der Zaehler beginnt bei 1, im ersten Durchgang fiel die erste Ansage sonst aus)
; 0.164x (soleil0815: "gefangen, wenn er nah vor mir steht und es von oben kommt"): vor dem Steinschlag zieht er sich
; an seine Wand zurueck (weg von dir, 2 Pixel je Schritt), es rieselt 1 s, dann fallen die Brocken - die Luecke liegt immer auf deiner
; Seite (feste Folge). Waehrenddessen bewegt er sich nicht. Unter 60 % am Ende der Runde ein angesagter Sprung.
bscript1:
	dc.w	1,B_MSG,26, 1,B_BLINK,16, 26,B_FLOOR,0, 54,B_FLOOR,0, 82,B_FLOOR,0
	dc.w	110,B_MSG,27, 110,B_OPEN,0, 166,B_CLOSE,0
	dc.w	171,B_MSG,25, 171,B_BLINK,12, 171,B_ARM,0
	dc.w	231,B_MSG,27, 231,B_OPEN,0, 287,B_CLOSE,0
	dc.w	292,B_MSG,28, 292,B_BLINK,12, 292,B_BACK,0, 328,B_DUST,50, 353,B_QUAKE,0
	dc.w	372,B_MSG,27, 372,B_OPEN,0, 382,B_STRIKE,0, 438,B_CLOSE,0
	dc.w	441,B_HOP+RAGE,0
	dc.w	453,B_MSG,33, 453,B_BLINK,16, 473,B_ADDS,$0404, 479,B_WAIT,0, -1
; 0.159 (soleil0815: "Bosse lesbar"): Regeln fuer alle Drehbuecher - 25 Bilder = 1 s (0.164x: stimmt jetzt wirklich,
; vorher liefen die Drehbuecher doppelt so schnell).
; 0.164n (soleil0815: "Abstaende von oben so schmal, dass ich nicht dazwischen passe"): Einschlaege von oben
;  mindestens 30 Pixel auseinander (Skorpion +-30, Nexus +-60, Roboter +-24), Faecher weiter gespreizt.
;  1. Jeder Angriff wird mindestens 1 s (25 Bilder) vorher angesagt (Meldung + Blinken + eigener Ton).
;  2. Die Meldung nennt die Antwort: JUMP! / MOVE AWAY! / FIND GAP! / AMBUSH! (Irrlichter abschiessen) / HIT CORE!
;  3. Zusatzangriffe unter 60 % Energie (RAGE) stehen fest im Ablauf und haben ihre eigene Ansage.
;  4. Kein Zufall: Beben-Luecken in fester Folge (B_DUST zeigt sie vorher).
bscript2:
; LEVIATHAN (Flug, 0.115; 0.164x: ein Angriff nach dem anderen, 525 Bilder): Fleischkapsel-Waende mit Luecke,
; zwei Bio-Raketen (lenken nach), Kern offen; gruener Plasmastrahl (erst Warnlinie) - in Phase 2 ein zweiter
; DANACH; Panzerkugel platzt in Fleischkapseln, erst wenn die durch sind, zwei Energiewellen; Kern offen.
	dc.w	2,B_MSG,28, 2,B_BLINK,24, 30,B_WALL,0, 80,B_WALL,0, 130,B_WALL+RAGE,0
	dc.w	150,B_MSG,25, 150,B_BLINK,12, 176,B_MISS,0, 200,B_MISS,0
	dc.w	230,B_MSG,27, 230,B_OPEN,0, 282,B_CLOSE,0
	dc.w	288,B_MSG,25, 288,B_BLINK,12, 288,B_BEAM,0, 332,B_BEAM+RAGE,-34
	dc.w	374,B_MSG,25, 374,B_BLINK,12, 377,B_ORB,0
	dc.w	447,B_MSG,26, 447,B_BLINK,12, 452,B_RING,0, 472,B_RING,0
	dc.w	497,B_MSG,27, 497,B_OPEN,0, 549,B_CLOSE,0, -1
bscript5:
; ERZFRESSER (0.59; 0.164x, 400 Bilder): spuckt Erzbrocken (zwei feste Bahnen ueber/unter dem Schlund), dann
; ein Faecher; der Traktorstrahl zieht 3,6 s zum Mahlschlund, der Schlund steht dabei offen: gegenhalten und in den
; Kern schiessen - waehrend des Zugs kommt nichts anderes. Phase 2: danach ein angesagter Faecher.
	dc.w	2,B_MSG,41, 2,B_BLINK,16, 30,B_ROCKS,-44, 30,B_ROCKS,44, 56,B_OPEN,0, 64,B_ROCKS,0
	dc.w	102,B_MSG,28, 102,B_BLINK,12
	dc.w	108,B_CLOSE,0, 126,B_FAN,5, 150,B_FAN+RAGE,3
	dc.w	173,B_MSG,40, 173,B_BLINK,20, 198,B_PULL,180, 198,B_OPEN,0, 223,B_MSG,27, 290,B_CLOSE,0
	dc.w	298,B_MSG+RAGE,28, 298,B_BLINK+RAGE,12, 324,B_FAN+RAGE,3
	dc.w	348,B_MSG,41, 348,B_BLINK,12, 374,B_ROCKS,-20, 374,B_ROCKS+RAGE,30, -1
;-----------------------------------------------------------------------------
; 0.132 RIESENROBOTER (Endboss; soleil0815: "der Roboter aus dem Intro"). 0.164x (soleil0815: "der trifft mich mit seiner
; Hand immer"), 760 Bilder: Plasmakugel-Faecher (FIND GAP!); der Arm holt aus (MOVE AWAY!, Marke am Boden) und schlaegt
; genau auf die Marke - keine Truemmer daneben; danach rollt die Druckwelle langsam von der Faust weg nach beiden
; Seiten (JUMP!); Kernstrahl knapp ueber dem Boden (JUMP!); Beben mit Luecke (FIND GAP!); unter 60 % Irrlichter
; (AMBUSH!), die vor dem naechsten Faecher erloeschen. Er stapft nur in den Ruhepausen. Nach jeder Runde Kern offen.
bscript7:
	dc.w	1,B_MSG,28, 1,B_BLINK,16, 26,B_FAN,5, 48,B_FAN,4
	dc.w	70,B_MSG,25, 70,B_MARK,0, 80,B_WARN,0, 112,B_MSG,26, 130,B_FLOOR,0
	dc.w	160,B_MSG,27, 160,B_OPEN,0, 170,B_STRIKE,0, 226,B_CLOSE,0
	dc.w	232,B_MSG,26, 232,B_BLINK,20, 258,B_BEAM,0
	dc.w	300,B_MSG+RAGE,28, 300,B_BLINK+RAGE,12, 326,B_FAN+RAGE,6
	dc.w	350,B_MSG,25, 350,B_MARK,0, 360,B_WARN,0, 392,B_MSG,26, 410,B_FLOOR,0
	dc.w	440,B_MSG,27, 440,B_OPEN,0, 450,B_STRIKE,0, 506,B_CLOSE,0
	dc.w	512,B_MSG,28, 512,B_BLINK,20, 512,B_DUST,50, 537,B_QUAKE,0
	dc.w	575,B_MSG+RAGE,33, 575,B_BLINK+RAGE,12, 583,B_DRONE+RAGE,2
	dc.w	590,B_WAIT+RAGE,0, 620,B_MSG,28, 620,B_BLINK,12, 646,B_FAN,6
	dc.w	675,B_MSG,27, 675,B_OPEN,0, 727,B_CLOSE,0, -1
;-----------------------------------------------------------------------------
; 0.131 NEXUS HEART (0.164x, 800 Bilder, Phase 2: 975): Feuerkugel-Faecher (FIND GAP!); Kanonenschuesse auf deiner
; Hoehe (JUMP!); Funkenregen an drei markierten Stellen, 64 Pixel auseinander (MOVE AWAY!); Irrlichter (AMBUSH!) -
; sie erloeschen, wenn der Kern aufgeht; Kanonen (JUMP!). Phase 2: Zusatz-Faecher mit eigener Ansage und am Rundenende
; der Rundflug ueber dich hinweg (GO UNDER!) - waehrend des Flugs greift es nicht an.
bscript6:
	dc.w	1,B_MSG,28, 1,B_BLINK,20, 26,B_FAN,5, 48,B_FAN,4
	dc.w	72,B_MSG,27, 72,B_OPEN,0, 124,B_CLOSE,0
	dc.w	130,B_MSG,26, 130,B_BLINK,20, 134,B_MARK,0, 156,B_ROW,0, 170,B_ROW,-26, 184,B_ROW,0
	dc.w	206,B_MSG,27, 206,B_OPEN,0, 216,B_STRIKE,0, 272,B_CLOSE,0
	dc.w	278,B_MSG,25, 278,B_BLINK,24, 282,B_MARK,0, 282,B_WARN,-64, 282,B_WARN,0, 282,B_WARN,64
	dc.w	314,B_DROP,-64, 314,B_DROP,0, 314,B_DROP,64
	dc.w	344,B_MSG,27, 344,B_OPEN,0, 396,B_CLOSE,0
	dc.w	402,B_MSG,33, 402,B_BLINK,20, 412,B_DRONE,2
	dc.w	420,B_WAIT,0, 460,B_MSG,27, 460,B_OPEN,0, 512,B_CLOSE,0
	dc.w	518,B_MSG,26, 518,B_BLINK,16, 522,B_MARK,0, 544,B_ROW,0, 554,B_ROW,-30, 564,B_ROW,0
	dc.w	588,B_MSG+RAGE,28, 588,B_BLINK+RAGE,12, 614,B_FAN+RAGE,5
	dc.w	637,B_MSG,27, 637,B_OPEN,0, 647,B_STRIKE,0, 703,B_CLOSE,0
	dc.w	708,B_MSG+RAGE,76, 708,B_FLY+RAGE,360, -1

bscript4:
; ROBO-AAL (0.114; 0.164x, 990 Bilder - soleil0815: "zu schnell"): sechs Angriffe, jeder angesagt, danach 2,4 s offen:
; zwei Stromstoesse auf deiner Hoehe, langsamer, 1,2 s Abstand (JUMP!); Boden unter Strom (Funken am Maul) ->
; springen; ein Klingenfaecher (FIND GAP!); Vorstoss - holt 1,5 s sichtbar aus - Doppelsprung drueber (JUMP!);
; Abtauchen - Blasen, wo du bei der Ansage standest (MOVE AWAY!); Doppelwelle am Boden, 1,1 s Abstand (JUMP!) -
; danach keine Feuerwalze mehr. Phase 2: am Rundenende noch ein Klingenfaecher mit eigener Ansage.
	dc.w	1,B_MSG,26, 1,B_BLINK,20, 20,B_MARK,0, 46,B_ROW,0, 76,B_ROW,0
	dc.w	106,B_MSG,27, 106,B_OPEN,0, 158,B_CLOSE,0
	dc.w	164,B_MSG,26, 164,B_BLINK,26, 166,B_SPARK,0, 170,B_SPARK,0, 174,B_SPARK,0, 178,B_SPARK,0, 182,B_SPARK,0, 186,B_SPARK,0, 192,B_ZAP,0
	dc.w	214,B_MSG,27, 214,B_OPEN,0, 266,B_CLOSE,0
	dc.w	272,B_MSG,28, 272,B_BLINK,22, 298,B_FAN,3
	dc.w	328,B_MSG,27, 328,B_OPEN,0, 338,B_STRIKE,0, 394,B_CLOSE,0
	dc.w	400,B_MSG,26, 400,B_BLINK,24, 426,B_LUNGE,0
	dc.w	450,B_MSG,27, 450,B_OPEN,0, 502,B_CLOSE,0	; 0.164y: Vorstoss/Abtauchen halten das Drehbuch an, bis sie fertig sind
	dc.w	508,B_MSG,25, 508,B_BLINK,16, 526,B_DIVE,0
	dc.w	550,B_MSG,27, 550,B_OPEN,0, 602,B_CLOSE,0
	dc.w	608,B_MSG,26, 608,B_BLINK,16, 634,B_FLOOR,0, 662,B_FLOOR,0
	dc.w	692,B_MSG,27, 692,B_OPEN,0, 744,B_CLOSE,0
	dc.w	749,B_MSG+RAGE,28, 749,B_BLINK+RAGE,22, 775,B_FAN+RAGE,3, -1	; 0.165a (soleil0815): beim Aal keine Helfer
bscript3:
; SCHMELZKOLOSS (0.164x, soleil0815: "Podeste muessen einen Sinn haben" - Variante A, 650 Bilder):
;  1. Schmelze rollt zweimal am Boden -> aufs Podest springen oder drueber (JUMP ON!)
;  2. Beben: es rieselt ueberall, dann fallen Brocken ueberall - nur unter dem oberen Podest ist Deckung (TAKE COVER!)
;     (die Brocken bleiben an den Podesten haengen, nichts geht hindurch)
;  3. Risse gluehen unter den Podesten, Metall schiesst hoch -> dort weg, nach rechts oder aufs Podest (MOVE AWAY!)
;  Nach jedem Angriff 3 s offen; laufen nur in den Ruhepausen danach (B_WALK). Unter 60 % am Rundenende noch
;  einmal die Schmelze (eigene Ansage).
	dc.w	1,B_MSG,97, 1,B_BLINK,22, 27,B_FLOOR,0, 55,B_FLOOR,0
	dc.w	85,B_MSG,27, 85,B_OPEN,0, 141,B_CLOSE,0, 143,B_WALK,40
	dc.w	171,B_MSG,96, 171,B_BLINK,20, 171,B_DUST,50, 196,B_QUAKE,0
	dc.w	236,B_MSG,27, 236,B_OPEN,0, 292,B_CLOSE,0, 294,B_WALK,40
	dc.w	322,B_MSG,25, 322,B_BLINK,20, 322,B_MARK,0, 322,B_WARN,-16, 322,B_WARN,0, 322,B_WARN,16
	dc.w	352,B_ERUPT,-16, 352,B_ERUPT,0, 352,B_ERUPT,16
	dc.w	392,B_MSG,27, 392,B_OPEN,0, 402,B_STRIKE,0, 458,B_CLOSE,0, 460,B_WALK,40
	dc.w	488,B_MSG+RAGE,97, 488,B_BLINK+RAGE,22, 514,B_FLOOR+RAGE,0
	dc.w	543,B_MSG,33, 543,B_BLINK,16, 563,B_DRONE,2, 569,B_WAIT,0, -1	; 0.165a (soleil0815): Funkendrohnen statt Hammerwaechter

;-----------------------------------------------------------------------------
update_fires:				; 0.127 (soleil0815: "der Schuss der Zwischenbosse ist nur halb zu sehen"): ueber dem
	move.w	#1,bobprio		; Blitter-Budget wurde jeder zweite Gegnerschuss weggelassen (flimmerte) - Schuesse
	bsr.s	.go			; sind gefaehrlich, sie werden jetzt immer gezeichnet (zaehlen aber mit)
	clr.w	bobprio
	rts
.go:	lea	fires,a2
	moveq	#NFIRE-1,d7
.f:	tst.w	8(a2)
	beq	.n
	btst	#3,9(a2)		; 0.106: Schussform +8 = faellt im Bogen (Glutklumpen, Schweissfunken)
	beq.s	.ng
	cmp.w	#24,6(a2)
	bge.s	.ng
	addq.w	#1,6(a2)
.ng:	tst.w	skyfly			; 0.115 Sky Raid: Bio-Rakete lenkt nach, Panzerkugel platzt in Fleischkapseln
	beq	.nsk
	cmp.w	#7,8(a2)
	bne.s	.nsk7
	move.l	hy,d1			; Hoehe der Gleitermitte (in 1/4 Pixel) - lenkt traege nach
	asr.l	#4,d1
	add.w	#18,d1
	asl.w	#2,d1
	move.w	2(a2),d2
	add.w	#20,d2
	cmp.w	d2,d1
	blt.s	.hup
	cmp.w	#7,6(a2)
	bge.s	.nsk
	addq.w	#1,6(a2)
	bra.s	.nsk
.hup:	cmp.w	#-7,6(a2)
	ble.s	.nsk
	subq.w	#1,6(a2)
	bra.s	.nsk
.nsk7:	cmp.w	#6,8(a2)
	bne.s	.nsk
	move.w	(a2),d0
	asr.w	#2,d0
	sub.w	camx,d0
	cmp.w	#150,d0			; Bildmitte erreicht: platzt
	bgt.s	.nsk
	movem.l	d7/a2,-(sp)
	move.w	#1,boomstate
	moveq	#5,d5
.obr:	move.w	(a2),d0
	asr.w	#2,d0
	move.w	2(a2),d1
	asr.w	#2,d1
	moveq	#-9,d2
	move.w	.oby(pc,d5.w*2),d3
	move.w	#4,firetype
	movem.l	d5/a2,-(sp)
	bsr	spawn_fire
	movem.l	(sp)+,d5/a2
	dbf	d5,.obr
	movem.l	(sp)+,d7/a2
	clr.w	8(a2)
	bra	.n
.oby:	dc.w	-12,-7,-3,3,7,12
.nsk:
	move.w	4(a2),d0		; 0.140 (soleil0815: "Geschosse bleiben in der Luft stehen"): ein Schuss ohne Tempo
	or.w	6(a2),d0		; (Schwerkraft-Schuesse ausgenommen) kann nie verschwinden - sofort weg
	bne.s	.nsv
	btst	#3,9(a2)
	beq	.kill
.nsv:	move.w	4(a2),d0
	add.w	d0,(a2)
	move.w	6(a2),d0
	add.w	d0,2(a2)
	move.w	(a2),d0
	asr.w	#2,d0
	cmp.w	camx,d0
	blt.s	.kill
	move.w	camx,d1
	add.w	#320,d1
	cmp.w	d1,d0
	bgt.s	.kill
	move.w	2(a2),d1
	asr.w	#2,d1
	cmp.w	#4,d1
	blt.s	.kill
	sub.w	v_lh,d1
	cmp.w	#-18,d1
	bgt.s	.kill
	add.w	v_lh,d1
	movem.l	d7,-(sp)
	addq.w	#8,d0
	addq.w	#8,d1
	bsr	solidbox_hit		; 0.141: Gegnerschuesse prallen auch an den Stampfern ab
	bne.s	.sbk
	tst.w	4(a2)			; 0.164x (soleil0815: "was von oben kommt, darf nicht durchs Podest gehen"): senkrecht
	bne.s	.sbs			; fallende/steigende Schuesse (Brocken, Metallsaeulen) enden auch an Einweg-Plattformen
	bsr	landable
	bra.s	.sbk
.sbs:	bsr	solid
.sbk:	movem.l	(sp)+,d7
	bne.s	.kill
	movem.l	d7,-(sp)
	bsr	herobox
	move.w	(a2),d0
	asr.w	#2,d0
	move.w	2(a2),d1
	asr.w	#2,d1
	move.w	d0,d2
	add.w	#12,d2
	move.w	d1,d3
	add.w	#12,d3
	addq.w	#4,d0
	addq.w	#4,d1
	tst.w	skyfly			; 0.115: Energiewelle des Leviathan ist 32 x 16
	beq.s	.nrb
	cmp.w	#5,8(a2)
	bne.s	.nrb
	add.w	#18,d2
	addq.w	#2,d3
.nrb:	bsr	overlap
	movem.l	(sp)+,d7
	beq.s	.draw
	move.w	8(a2),d0		; 0.99: Schaden je Schussform - Nadel 2, Plasma 3, Schwarm 2, Ring 3,
	and.w	#7,d0			; fluessiges Metall/Glut 4 (0.89b: ein Schuss kratzt, Feuer brennt)
	move.b	.dms(pc,d0.w),d0
	ext.w	d0
	bra.s	.hs
.dms:	dc.b	3,DMG_SHOT,3,DMG_SHOT,3,DMG_FIRE,3,DMG_FIRE	; 0.101: 6 Orb 3, 7 Rakete 4, 8 (=0) Rotorblatt 3
.hs:	bsr	hurt
.kill:	clr.w	8(a2)
	bra.s	.n
.draw:	tst.w	skyfly			; 0.115: Energiewelle - waechst mit dem Weg vom Leviathan
	beq.s	.drn
	cmp.w	#5,8(a2)
	bne.s	.drn
	move.w	bx,d0
	move.w	(a2),d1
	asr.w	#2,d1
	sub.w	d1,d0
	bpl.s	.dr1
	moveq	#0,d0
.dr1:	divu.w	#70,d0
	cmp.w	#2,d0
	ble.s	.dr2
	moveq	#2,d0
.dr2:	lea	ringgfx,a0
	move.l	4(a0,d0.w*8),a1
	move.l	(a0,d0.w*8),a0
	move.w	(a2),d0
	asr.w	#2,d0
	move.w	2(a2),d1
	asr.w	#2,d1
	moveq	#3,d2
	moveq	#16,d3
	movem.l	d7/a2,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d7/a2
	bra	.n
.drn:	move.w	8(a2),d0		; Grafik nach Schussform, Bild, Flugrichtung
	subq.w	#1,d0
	and.w	#7,d0
	btst	#3,9(a2)		; 1.0.1 (soleil0815: "die Flieger beim zweiten Boss schiessen andere Geschosse als im
	bne.s	.nov			; Spiel"): Funken/Glut im Bogen (+8) kommen nur von Gegnern, nie vom Boss - immer die
					; gewohnte Grafik (die Funken der Drohnen sahen beim Koloss aus wie seine Bodenflammen)
	lea	ovrbuf0,a0		; 0.140: eigene Geschosse des Bosses / Zwischenbosses fuer diese Schussart?
	cmp.w	ovrt0,d0
	beq.s	.ovr
	lea	ovrbuf1,a0
	cmp.w	ovrt1,d0
	bne.s	.nov
.ovr:	moveq	#0,d0
	btst	#2,rnd+1
	beq.s	.ov1
	addq.w	#2,d0
.ov1:	tst.w	4(a2)
	bpl.s	.ov2
	addq.w	#1,d0
.ov2:	lsl.w	#3,d0
	move.l	4(a0,d0.w),a1
	move.l	(a0,d0.w),a0
	bra.s	.df
.nov:	lsl.w	#2,d0
	btst	#2,rnd+1
	beq.s	.f0
	addq.w	#2,d0
.f0:	tst.w	4(a2)
	bpl.s	.f1
	addq.w	#1,d0
.f1:	lsl.w	#3,d0
	lea	firegfx,a0
	move.l	4(a0,d0.w),a1
	move.l	(a0,d0.w),a0
.df:
	move.w	(a2),d0
	asr.w	#2,d0
	move.w	2(a2),d1
	asr.w	#2,d1
	addq.w	#3,d1
	moveq	#FIRE_WW,d2
	moveq	#FIRE_H,d3
	movem.l	d7/a2,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d7/a2
.n:	lea	10(a2),a2
	dbf	d7,.f
	rts

;-----------------------------------------------------------------------------
update_expls:
	tst.w	ovlt			; 0.164 (Leistung): gerade ein Bild verloren - Explosionen weichen eine Sekunde lang
	beq.s	.ue			; zuerst, wenn das Blitter-Budget knapp wird (wie Funken und Glut)
	tst.w	bobprio
	bne.s	.ue
	move.w	#-1,bobprio
	bsr.s	.ue
	clr.w	bobprio
	rts
.ue:	lea	expls,a2
	moveq	#NEXPL-1,d7
.x:	tst.w	6(a2)
	beq.s	.n
	addq.w	#1,4(a2)
	move.w	4(a2),d0
	bmi.s	.n			; 0.62: verzoegerte Explosion (Kettenreaktion) - noch nicht sichtbar
	bne.s	.go
	cmp.w	#3,6(a2)		; jetzt zuendet sie: Knall
	bne.s	.go
	move.w	#1,6(a2)
	move.w	#1,boomstate
.go:
	cmp.w	#2,6(a2)		; Funke: 9 Bilder, 3 Stufen
	beq.s	.spk
	cmp.w	#4,6(a2)		; 0.73: kleine Explosion, 16 Bilder
	beq	.sml
	cmp.w	#24,d0
	blt.s	.ok
	clr.w	6(a2)
	bra.s	.n
.ok:	and.l	#$ffff,d0
	lsr.w	#1,d0
	divu.w	#3,d0			; Bild 0..3
	and.l	#3,d0
	lsl.w	#3,d0
	lea	explgfx,a0
	move.l	4(a0,d0.w),a1
	move.l	(a0,d0.w),a0
	move.w	(a2),d0
	move.w	2(a2),d1
	bpl.s	.y
	moveq	#0,d1
.y:	moveq	#EXPL_WW,d2
	moveq	#EXPL_H,d3
	movem.l	d7/a2,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d7/a2
.n:	addq.l	#8,a2
	dbf	d7,.x
	rts
.spk:	cmp.w	#9,d0
	blt.s	.s1
	clr.w	6(a2)
	bra.s	.n
.s1:	and.l	#$ffff,d0
	divu.w	#3,d0
	lsl.w	#3,d0
	lea	sparkgfx,a0
	move.l	4(a0,d0.w),a1
	move.l	(a0,d0.w),a0
	move.w	(a2),d0
	move.w	2(a2),d1
	bmi.s	.n
	moveq	#SPARK_WW,d2
	moveq	#SPARK_H,d3
	movem.l	d7/a2,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d7/a2
	bra.s	.n
.sml:	cmp.w	#16,d0
	blt.s	.sm1
	clr.w	6(a2)
	bra	.n
.sm1:	and.w	#$ffff,d0
	lsr.w	#2,d0			; Bild 0..3
	lsl.w	#3,d0
	lea	explsgfx,a0
	move.l	4(a0,d0.w),a1
	move.l	(a0,d0.w),a0
	move.w	(a2),d0
	move.w	2(a2),d1
	bmi	.n
	moveq	#EXPLS_WW,d2
	moveq	#EXPLS_H,d3
	movem.l	d7/a2,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d7/a2
	bra	.n
explsgfx:	dc.l	bobgfx+EXPLS_0_D,bobgfx+EXPLS_0_M,bobgfx+EXPLS_1_D,bobgfx+EXPLS_1_M
	dc.l	bobgfx+EXPLS_2_D,bobgfx+EXPLS_2_M,bobgfx+EXPLS_3_D,bobgfx+EXPLS_3_M

;-----------------------------------------------------------------------------
; HUD: Zelle (8x8, alle 8 Planes) kopieren: a0 = Glyphe, d0 = x (Vielfaches von 8)
hud_cell0:				; 0.63: kleine Zelle in der Beschriftungszeile (Kristalle), SMH Zeilen
	lea	hudgfx+SMY*8*RBH+4,a1
	moveq	#SMH-1,d1
	bra.s	hud_cellx
hud_cell:				; hohe Zelle (Ziffern, Energie, Bomben), DIGH Zeilen
	lea	hudgfx+DIGY*8*RBH+4,a1
	moveq	#DIGH-1,d1
hud_cellx:
	lsr.w	#3,d0
	add.w	d0,a1
.r:	moveq	#7,d2
	move.l	a1,a3
.p:	move.b	(a0)+,(a3)
	lea	RBH(a3),a3
	dbf	d2,.p
	lea	8*RBH(a1),a1
	dbf	d1,.r
	rts

; 0.63: HUD unten im Stil der Arcade-Klassiker - grosse Ziffern, Helm x Leben, Bombensymbole, Energiebalken
hud_update:
	ifd	TESTENG			; 0.164n Test: Energie fest auf TESTENG (Blinken des Balkens pruefen)
	cmp.w	#TESTENG,energy
	beq.s	.teg
	move.w	#TESTENG,energy
	move.w	#1,huddirty
.teg:
	endif
	bsr	bar_watch		; 0.141: Lebensbalken neu, sobald sich die Energie von Boss/Zwischenboss aendert
	tst.w	huddirty
	bne.s	.sc0
	tst.w	crydirty		; 0.164n: nur die Kristall-Ziffern
	beq.s	.ncy
	clr.w	crydirty
	bsr	.crys
.ncy:
	cmp.w	#3,energy		; 0.164n: knappe Energie blinkt - alle 8 Bilder nur den Balken neu (vorher zeichnete
	bgt.s	.nbl			; jedes zweite Achtel die ganze Leiste in JEDEM Bild neu, gerade im dichtesten Kampf)
	tst.w	energy
	ble.s	.nbl
	move.w	frame,d0
	and.w	#7,d0
	bne.s	.nbl
	move.w	#1,endirty
.nbl:	tst.w	endirty
	beq.s	.nen
	clr.w	endirty
	bsr	.ener
.nen:	tst.w	arcdirty
	beq.s	.nac
	clr.w	arcdirty
	bsr	.arc
.nac:
	tst.w	scoredirty
	beq.s	.nsd
	move.w	frame,d0		; 0.164 (Leistung): nur Punkte geaendert (Dauerfeuer trifft fast jedes Bild) -
	and.w	#3,d0			; hoechstens jedes 4. Bild neu zeichnen (6 Ziffern x 8 Ebenen, Division je Ziffer)
	beq.s	.sc0
.nsd:	tst.w	bardirty		; 0.148: nur der Lebensbalken? Dann nur das Meldungsfeld
	beq	.out
	clr.w	bardirty
	bra	.msgp
.sc0:	clr.w	scoredirty
	; Punkte (0.97: 6 Stellen - Platz fuer die Schutz-Anzeige)
	move.l	score,d0
	moveq	#5,d7
.sc:	divul.l	#10,d2:d0
	move.l	d0,-(sp)
	move.w	d2,d1
	mulu.w	#CELL,d1
	lea	glyphs,a0
	add.w	d1,a0
	move.w	d7,d0
	lsl.w	#3,d0
	add.w	#SCORE_X,d0
	bsr	hud_cell
	move.l	(sp)+,d0
	dbf	d7,.sc
	tst.w	huddirty		; nur Punkte geaendert? dann fertig
	bne.s	.hd1
	tst.w	bardirty		; 0.148: ... oder Punkte und Lebensbalken (Treffer am Boss)
	beq	.out
	clr.w	bardirty
	bra	.msgp
.hd1:	clr.w	huddirty
	clr.w	bardirty
	clr.w	crydirty
	bsr	.crys			; Kristalle (3 kleine Ziffern)
	; Leben (2 Stellen)
	moveq	#0,d0
	move.w	lives,d0
	bpl.s	.l
	moveq	#0,d0
.l:	divu.w	#10,d0
	move.l	d0,-(sp)
	mulu.w	#CELL,d0
	lea	glyphs,a0
	add.w	d0,a0
	move.w	#LIVES_X,d0
	bsr	hud_cell
	move.l	(sp)+,d0
	swap	d0
	mulu.w	#CELL,d0
	lea	glyphs,a0
	add.w	d0,a0
	move.w	#LIVES_X+8,d0
	bsr	hud_cell
	; 0.89b: Bomben als grosse Granate + "x" (fest im HUD) und eine hohe Ziffer 0-9
	bsr	tal_noweap		; 0.129 (soleil0815: "da denkt der Spieler, er koennte eine Bombe zuenden"): im Tal
	sne	d1			; ohne Waffe zeigt die Anzeige 0 (die Bomben sind mit der Waffe in der Kiste)
	move.w	bombs,d0
	tst.b	d1
	beq.s	.bmw
	moveq	#0,d0
.bmw:	mulu.w	#CELL,d0
	lea	glyphs,a0
	add.w	d0,a0
	move.w	#BOMB_X+16,d0
	bsr	hud_cell
	bsr	.arc
	; 0.97: Schutz-Anzeige - fuellt sich beim Laden, voll = bereit, hell = aktiv (zu Fuss)
	moveq	#G_SHD+5,d0
	tst.w	lmode
	bne.s	.shd
	btst	#4,abil+1
	beq.s	.shd
	moveq	#G_SHD+4,d0
	tst.w	shieldt
	bne.s	.shd
	moveq	#G_SHD+3,d0
	move.w	shcd,d1
	beq.s	.shd
	mulu.w	#4,d1
	divu.w	#SHIELDCD+1,d1		; 0..3 (3 = gerade erst benutzt)
	moveq	#G_SHD+3,d0
	sub.w	d1,d0
	cmp.w	#G_SHD,d0
	bge.s	.shd
	moveq	#G_SHD,d0
.shd:	mulu.w	#CELL,d0
	lea	glyphs,a0
	add.w	d0,a0
	move.w	#SHD_X,d0
	bsr	hud_cell
	clr.w	endirty
	clr.w	arcdirty
	bsr	.ener
.msgp:	; Meldung - 0.97: im Bosskampf (keine Meldung aktiv) der Lebensbalken des Bosses
	; 0.141 (soleil0815: "bei den Flugbossen zeigt er nicht an, wie viel Leben der noch hat"): Balken fuer jeden
	; Boss und jeden Zwischenboss, zu Fuss und im Flug (vorher im Flug nur die Sky-Raid-Waechter)
	tst.w	msgtime
	bne.s	.nbb
	move.l	guardp,d0		; Zwischenboss lebt: sein Balken
	beq.s	.nfg
	move.l	d0,a0
	tst.w	E_ALIVE(a0)
	beq.s	.nfg
	moveq	#0,d4
	move.w	E_HP(a0),d4
	move.w	ghpmax,d0
	bra	boss_barv
.nfg:
	cmp.w	#1,bstate
	bne.s	.nbb
	tst.w	bmsghold		; 0.159: frische Ansage - sie hat Vorrang vor dem Lebensbalken
	bne.s	.nbb
	btst	#7,frame+1		; abwechselnd gut 2 s Anweisung, 2 s Lebensbalken
	beq.s	.nbb
	bra	boss_bar
.nbb:	move.w	msgidx,d0		; 0.131: Meldungen gepackt (Speicher) - je Zeile Schrift- und Randmaske (2 x 8 Bytes),
	ext.l	d0			; hier auf die 8 Ebenen verteilt: Schrift in der Zeilenfarbe, Rand, sonst Grund
	lsl.l	#7,d0
	lea	msgs,a0
	add.l	d0,a0
	lea	hudgfx+MSGY*8*RBH+4+MSG_X/8,a1
	lea	msgrc,a4
	move.w	#7,-(sp)
.mr:	movem.l	(a0)+,d2-d5		; d2/d3 Schrift, d4/d5 Rand
	move.l	a1,a3
	moveq	#0,d6
.mp:	moveq	#0,d0
	moveq	#0,d7
	btst	d6,(a4)
	beq.s	.m1
	move.l	d2,d0
	move.l	d3,d7
.m1:	btst	d6,#MSGOL
	beq.s	.m2
	or.l	d4,d0
	or.l	d5,d7
.m2:	btst	d6,#MSGBG
	beq.s	.m3
	move.l	d2,d1
	or.l	d4,d1
	not.l	d1
	or.l	d1,d0
	move.l	d3,d1
	or.l	d5,d1
	not.l	d1
	or.l	d1,d7
.m3:	move.l	d0,(a3)
	move.l	d7,4(a3)
	lea	RBH(a3),a3
	addq.w	#1,d6
	cmp.w	#8,d6
	blt.s	.mp
	addq.l	#1,a4
	lea	8*RBH(a1),a1
	subq.w	#1,(sp)
	bpl.s	.mr
	addq.l	#2,sp
.out:	rts
.arc:
	; 0.91: Kettenblitz-Anzeige - Blitz fuellt sich beim Aufladen von unten, bereit = hell (im Flug leer)
	moveq	#G_ARC+5,d0
	tst.w	lmode
	beq.s	.arcw
	move.w	charge,d1		; 0.122: im Flug zeigt das Blitzfeld die Ladung (3 Stufen, voll = bereit)
	ext.l	d1
	divu.w	#CHARGE_MIN/3,d1
	cmp.w	#3,d1
	ble.s	.arcf
	moveq	#3,d1
.arcf:	moveq	#G_ARC,d0
	add.w	d1,d0
	bra.s	.arcd
.arcw:	btst	#5,abil+1		; 0.93: Kettenblitz noch nicht gefunden - Feld leer
	beq.s	.arcd
	moveq	#G_ARC+3,d0		; 0.96 (soleil0815): bereit = einfach voll, kein helles Aufleuchten mehr
	move.w	arccool,d1
	beq.s	.arcd
	ext.l	d1			; 0.103: Aufladen gut 20 s - drei gleiche Stufen
	divu.w	#ARCCOOL/3+1,d1
	addq.w	#1,d1
	cmp.w	#3,d1
	ble.s	.arc1
	moveq	#3,d1
.arc1:	moveq	#G_ARC+3,d0
	sub.w	d1,d0
.arcd:	mulu.w	#CELL,d0
	lea	glyphs,a0
	add.w	d0,a0
	move.w	#ARC_X,d0
	bsr	hud_cell
	rts
.ener:
	; Energie (0.69): 6 Zellen zu je 2 Einheiten - voll, halb oder leer; Farbe von rot nach gelb
	moveq	#0,d7
.en:	move.w	energy,d1		; 0.125: Anzeige im Verhaeltnis zur Hoechstenergie (12 Teile) - mit mehr
	mulu.w	#MAXEN,d1		; Energie aus Geheimraeumen haelt jede Zelle laenger
	add.w	maxen,d1
	subq.w	#1,d1
	divu.w	maxen,d1
	move.w	d7,d0
	add.w	d0,d0
	sub.w	d0,d1			; d1 = Energie(12 Teile) - 2*Zelle
	lea	glyphs+G_ENOFF*CELL,a0
	tst.w	d1
	ble.s	.e2
	add.w	#G_ENON,d0		; d0 = 2*Zelle + G_ENON (voll)
	cmp.w	#1,d1
	bne.s	.ef
	addq.w	#1,d0			; halb
.ef:	mulu.w	#CELL,d0
	lea	glyphs,a0
	add.w	d0,a0
	cmp.w	#3,energy		; knapp: der Balken blinkt
	bgt.s	.e2
	move.w	frame,d0
	btst	#3,d0
	beq.s	.e2
	lea	glyphs+G_ENOFF*CELL,a0
.e2:	move.w	d7,d0
	lsl.w	#3,d0
	add.w	#EN_X,d0
	bsr	hud_cell
	addq.w	#1,d7
	cmp.w	#MAXEN/2,d7
	blt.s	.en
	rts
.crys:
	moveq	#0,d0
	move.w	crystals,d0
	moveq	#2,d7
.cr:	divu.w	#10,d0
	swap	d0
	move.w	d0,d1
	mulu.w	#SMH*8,d1
	lea	glyphs+NGLYPH*CELL,a0
	add.w	d1,a0
	clr.w	d0
	swap	d0
	move.l	d0,-(sp)
	move.w	d7,d0
	lsl.w	#3,d0
	add.w	#CRY_X,d0
	bsr	hud_cell0
	move.l	(sp)+,d0
	dbf	d7,.cr
	rts

; 0.141: Energie des Bosses/Zwischenbosses beobachten - aendert sie sich (Treffer, Bombe, Tod), HUD neu zeichnen,
; damit der Balken immer die echte Energie zeigt (voll beim Start, leer beim Tod)
bar_watch:
	moveq	#-1,d0
	move.l	guardp,d1
	beq.s	.b
	move.l	d1,a0
	tst.w	E_ALIVE(a0)
	beq.s	.b
	move.w	E_HP(a0),d0
	bra.s	.c
.b:	cmp.w	#1,bstate
	bne.s	.c
	move.w	bhp,d0
	add.w	#$4000,d0		; Boss und Waechter getrennt zaehlen
.c:	cmp.w	barlast,d0
	beq.s	.t
	move.w	d0,barlast
	move.w	#1,barpend
.t:	tst.w	barcool			; 0.164 (Leistung): Pod, Satelliten und Dauerfeuer treffen fast jedes Bild - der
	beq.s	.r			; Balken wird hoechstens alle 8 Bilder neu gezeichnet
	subq.w	#1,barcool
	rts
.r:	tst.w	barpend
	beq.s	.x
	clr.w	barpend
	move.w	#8,barcool
	move.w	#1,bardirty		; 0.148: nur das Meldungsfeld neu (vorher bei jedem Treffer das ganze HUD)
.x:	rts

; 0.97: Lebensbalken des Bosses im Meldungsfeld - 64 Pixel, Spalte fuer Spalte aus "voll" und "leer" gemischt
msgrc:	dc.b	MSGRC0,MSGRC1,MSGRC2,MSGRC3,MSGRC4,MSGRC5,MSGRC6,MSGRC7	; 0.131: Schriftfarbe je Zeile
	even
boss_bar:
	moveq	#0,d4
	move.w	bhp,d4			; Pixel = bhp * 60 / bhpmax (+2 Rand)
	move.w	bhpmax,d0
boss_barv:				; 0.140: d4 = Energie, d0 = Hoechstwert (Flug-Waechter)
	movem.l	a4-a5,-(sp)		; 0.164
	tst.w	d4
	bpl.s	.p
	moveq	#0,d4
.p:	mulu.w	#60,d4
	tst.w	d0
	bne.s	.d
	moveq	#1,d0
.d:	divu.w	d0,d4
	addq.w	#2,d4			; d4 = Grenze in Pixeln
	; 0.164 (Leistung, Sky-Raid-Waechter): die Maske je Byte einmal vorab statt fuer jede der 8 x 8 Zeilen/Ebenen
	; neu - der Balken kostete bei jedem Treffer gut ein Viertel eines Bildes
	lea	barmask,a3
	moveq	#0,d3
.m:	move.w	d4,d5
	move.w	d3,d6
	lsl.w	#3,d6
	sub.w	d6,d5			; gefuellte Pixel in diesem Byte
	bgt.s	.m1
	moveq	#0,d5
.m1:	cmp.w	#8,d5
	ble.s	.m2
	moveq	#8,d5
.m2:	move.w	#$ff00,d6
	lsr.w	d5,d6			; obere d5 Bits = voll
	move.b	d6,(a3)+
	addq.w	#1,d3
	cmp.w	#MSG_W/8,d3
	blt.s	.m
	lea	msgs+MSGPKN*128,a0			; voll (0.131: hinter den gepackten Meldungen, ungepackt)
	lea	8*8*(MSG_W/8)(a0),a2			; leer
	lea	hudgfx+MSGY*8*RBH+4+MSG_X/8,a1
	moveq	#7,d1			; Zeilen
.r:	moveq	#7,d2			; Ebenen
	move.l	a1,a3
.pl:	lea	barmask,a4
	moveq	#MSG_W/8-1,d3
	move.l	a3,a5
.b:	move.b	(a4)+,d6		; Maske voll
	move.b	(a0)+,d7
	and.b	d6,d7
	not.b	d6
	move.b	(a2)+,d0
	and.b	d6,d0
	or.b	d0,d7
	move.b	d7,(a5)+
	dbf	d3,.b
	lea	RBH(a3),a3
	dbf	d2,.pl
	lea	8*RBH(a1),a1
	dbf	d1,.r
	movem.l	(sp)+,a4-a5
	rts

;=============================================================================
	section	worlddata,data
	include	"build/level.i"
	include	"build/sin256.i"
sintab:	dc.b	0,2,5,7,8,10,11,12,12,12,11,10,8,7,5,2
	dc.b	0,-2,-5,-7,-8,-10,-11,-12,-12,-12,-11,-10,-8,-7,-5,-2
	even
wallftab:	dc.l	bobgfx+WALLF_0_D,bobgfx+WALLF_0_M,bobgfx+WALLF_1_D,bobgfx+WALLF_1_M
	dc.l	bobgfx+WALLF_1_D,bobgfx+WALLF_1_M,bobgfx+WALLF_0_D,bobgfx+WALLF_0_M
; 0.69 Kampflaeufer (Waechter): links 0-4, rechts 0-4 (Daten, Maske)
gungfx:	dc.l	bossbuf+SKG0,bossbuf+SKG0M,bossbuf+SKG0,bossbuf+SKG0M,bossbuf+SKG2,bossbuf+SKG2M,bossbuf+SKG0,bossbuf+SKG0M	; 0.114: Kanonenboot (Ruhe, Ruhe, Feuer, Ruhe - angeschlagen blinkt er)
; 0.122 (soleil0815: "der Zwischenboss im ersten Abschnitt hat Streifen"): seit 0.114 stand gungfx zwischen dem Etikett
; walkgfx und den Laufbildern - der Kampflaeufer las die Kanonenboot-Adressen (bossbuf, im Lauf-Level Kacheln/Boss)
walkgfx:				; 0.80: 6 Laufbilder, 6 = Feuern - nur Blick links
	dc.l	bobgfx+WALKER_0_D,bobgfx+WALKER_0_M
	dc.l	bobgfx+WALKER_1_D,bobgfx+WALKER_1_M
	dc.l	bobgfx+WALKER_2_D,bobgfx+WALKER_2_M
	dc.l	bobgfx+WALKER_3_D,bobgfx+WALKER_3_M
	dc.l	bobgfx+WALKER_4_D,bobgfx+WALKER_4_M
	dc.l	bobgfx+WALKER_5_D,bobgfx+WALKER_5_M
	dc.l	bobgfx+WALKER_6_D,bobgfx+WALKER_6_M
; 0.104: Giesserei/Labor - eigene Kriecher, Waechter, Drohnen (Bilder im Musikpuffer B, je Abschnitt geladen)
enemrb:		; 0.106: Kriecher 5 Bilder je Richtung, Waechter 6 (48 x 36, eigener Zeichenweg)
	dc.l	musbufB+RB_OFS+RB_ECRAWL+0*RB_ECRAWL_STEP,musbufB+RB_OFS+RB_ECRAWL+0*RB_ECRAWL_STEP+RB_ECRAWL_MOFS,musbufB+RB_OFS+RB_ECRAWL+1*RB_ECRAWL_STEP,musbufB+RB_OFS+RB_ECRAWL+1*RB_ECRAWL_STEP+RB_ECRAWL_MOFS,musbufB+RB_OFS+RB_ECRAWL+2*RB_ECRAWL_STEP,musbufB+RB_OFS+RB_ECRAWL+2*RB_ECRAWL_STEP+RB_ECRAWL_MOFS,musbufB+RB_OFS+RB_ECRAWL+3*RB_ECRAWL_STEP,musbufB+RB_OFS+RB_ECRAWL+3*RB_ECRAWL_STEP+RB_ECRAWL_MOFS
	dc.l	musbufB+RB_OFS+RB_ECRAWL+5*RB_ECRAWL_STEP,musbufB+RB_OFS+RB_ECRAWL+5*RB_ECRAWL_STEP+RB_ECRAWL_MOFS,musbufB+RB_OFS+RB_ECRAWL+6*RB_ECRAWL_STEP,musbufB+RB_OFS+RB_ECRAWL+6*RB_ECRAWL_STEP+RB_ECRAWL_MOFS,musbufB+RB_OFS+RB_ECRAWL+7*RB_ECRAWL_STEP,musbufB+RB_OFS+RB_ECRAWL+7*RB_ECRAWL_STEP+RB_ECRAWL_MOFS,musbufB+RB_OFS+RB_ECRAWL+8*RB_ECRAWL_STEP,musbufB+RB_OFS+RB_ECRAWL+8*RB_ECRAWL_STEP+RB_ECRAWL_MOFS
	dc.l	musbufB+RB_OFS+RB_ETROOP+0*RB_ETROOP_STEP,musbufB+RB_OFS+RB_ETROOP+0*RB_ETROOP_STEP+RB_ETROOP_MOFS,musbufB+RB_OFS+RB_ETROOP+1*RB_ETROOP_STEP,musbufB+RB_OFS+RB_ETROOP+1*RB_ETROOP_STEP+RB_ETROOP_MOFS,musbufB+RB_OFS+RB_ETROOP+2*RB_ETROOP_STEP,musbufB+RB_OFS+RB_ETROOP+2*RB_ETROOP_STEP+RB_ETROOP_MOFS,musbufB+RB_OFS+RB_ETROOP+3*RB_ETROOP_STEP,musbufB+RB_OFS+RB_ETROOP+3*RB_ETROOP_STEP+RB_ETROOP_MOFS
	dc.l	musbufB+RB_OFS+RB_ETROOP+6*RB_ETROOP_STEP,musbufB+RB_OFS+RB_ETROOP+6*RB_ETROOP_STEP+RB_ETROOP_MOFS,musbufB+RB_OFS+RB_ETROOP+7*RB_ETROOP_STEP,musbufB+RB_OFS+RB_ETROOP+7*RB_ETROOP_STEP+RB_ETROOP_MOFS,musbufB+RB_OFS+RB_ETROOP+8*RB_ETROOP_STEP,musbufB+RB_OFS+RB_ETROOP+8*RB_ETROOP_STEP+RB_ETROOP_MOFS,musbufB+RB_OFS+RB_ETROOP+9*RB_ETROOP_STEP,musbufB+RB_OFS+RB_ETROOP+9*RB_ETROOP_STEP+RB_ETROOP_MOFS
	dc.l	musbufB+RB_OFS+RB_EDRONE+0*RB_EDRONE_STEP,musbufB+RB_OFS+RB_EDRONE+0*RB_EDRONE_STEP+RB_EDRONE_MOFS,musbufB+RB_OFS+RB_EDRONE+1*RB_EDRONE_STEP,musbufB+RB_OFS+RB_EDRONE+1*RB_EDRONE_STEP+RB_EDRONE_MOFS,musbufB+RB_OFS+RB_EDRONE+2*RB_EDRONE_STEP,musbufB+RB_OFS+RB_EDRONE+2*RB_EDRONE_STEP+RB_EDRONE_MOFS,musbufB+RB_OFS+RB_EDRONE+3*RB_EDRONE_STEP,musbufB+RB_OFS+RB_EDRONE+3*RB_EDRONE_STEP+RB_EDRONE_MOFS
	dc.l	musbufB+RB_OFS+RB_EDRONE+0*RB_EDRONE_STEP,musbufB+RB_OFS+RB_EDRONE+0*RB_EDRONE_STEP+RB_EDRONE_MOFS,musbufB+RB_OFS+RB_EDRONE+1*RB_EDRONE_STEP,musbufB+RB_OFS+RB_EDRONE+1*RB_EDRONE_STEP+RB_EDRONE_MOFS,musbufB+RB_OFS+RB_EDRONE+2*RB_EDRONE_STEP,musbufB+RB_OFS+RB_EDRONE+2*RB_EDRONE_STEP+RB_EDRONE_MOFS,musbufB+RB_OFS+RB_EDRONE+3*RB_EDRONE_STEP,musbufB+RB_OFS+RB_EDRONE+3*RB_EDRONE_STEP+RB_EDRONE_MOFS
enemstd:	ds.l	48		; die ersten 48 Eintraege von enemgfx (Hoehle, Fluglevel)
; Gegner-Bilder: je Typ 8 Eintraege (links 0-3, rechts 0-3) als Daten, Maske
enemgfx:
	dc.l	bobgfx+BEETLE_L0_D,bobgfx+BEETLE_L0_M,bobgfx+BEETLE_L1_D,bobgfx+BEETLE_L1_M,bobgfx+BEETLE_L2_D,bobgfx+BEETLE_L2_M,bobgfx+BEETLE_L3_D,bobgfx+BEETLE_L3_M
	dc.l	bobgfx+BEETLE_R0_D,bobgfx+BEETLE_R0_M,bobgfx+BEETLE_R1_D,bobgfx+BEETLE_R1_M,bobgfx+BEETLE_R2_D,bobgfx+BEETLE_R2_M,bobgfx+BEETLE_R3_D,bobgfx+BEETLE_R3_M
	dc.l	bobgfx+GOBLIN_L0_D,bobgfx+GOBLIN_L0_M,bobgfx+GOBLIN_L1_D,bobgfx+GOBLIN_L1_M,bobgfx+GOBLIN_L2_D,bobgfx+GOBLIN_L2_M,bobgfx+GOBLIN_L3_D,bobgfx+GOBLIN_L3_M
	dc.l	bobgfx+GOBLIN_R0_D,bobgfx+GOBLIN_R0_M,bobgfx+GOBLIN_R1_D,bobgfx+GOBLIN_R1_M,bobgfx+GOBLIN_R2_D,bobgfx+GOBLIN_R2_M,bobgfx+GOBLIN_R3_D,bobgfx+GOBLIN_R3_M
	dc.l	bobgfx+DRONE_0_D,bobgfx+DRONE_0_M,bobgfx+DRONE_1_D,bobgfx+DRONE_1_M,bobgfx+DRONE_2_D,bobgfx+DRONE_2_M,bobgfx+DRONE_3_D,bobgfx+DRONE_3_M
	dc.l	bobgfx+DRONE_0_D,bobgfx+DRONE_0_M,bobgfx+DRONE_1_D,bobgfx+DRONE_1_M,bobgfx+DRONE_2_D,bobgfx+DRONE_2_M,bobgfx+DRONE_3_D,bobgfx+DRONE_3_M
	dc.l	bobgfx+SWARM_0_D,bobgfx+SWARM_0_M,bobgfx+SWARM_1_D,bobgfx+SWARM_1_M,bobgfx+SWARM_2_D,bobgfx+SWARM_2_M,bobgfx+SWARM_3_D,bobgfx+SWARM_3_M
	dc.l	bobgfx+SWARM_0_D,bobgfx+SWARM_0_M,bobgfx+SWARM_1_D,bobgfx+SWARM_1_M,bobgfx+SWARM_2_D,bobgfx+SWARM_2_M,bobgfx+SWARM_3_D,bobgfx+SWARM_3_M
	dc.l	bobgfx+TURRET_L0_D,bobgfx+TURRET_L0_M,bobgfx+TURRET_L1_D,bobgfx+TURRET_L1_M,bobgfx+TURRET_L0_D,bobgfx+TURRET_L0_M,bobgfx+TURRET_L1_D,bobgfx+TURRET_L1_M
	dc.l	bobgfx+TURRET_R0_D,bobgfx+TURRET_R0_M,bobgfx+TURRET_R1_D,bobgfx+TURRET_R1_M,bobgfx+TURRET_R0_D,bobgfx+TURRET_R0_M,bobgfx+TURRET_R1_D,bobgfx+TURRET_R1_M
	dc.l	bobgfx+HOPPER_L0_D,bobgfx+HOPPER_L0_M,bobgfx+HOPPER_L1_D,bobgfx+HOPPER_L1_M,bobgfx+HOPPER_L0_D,bobgfx+HOPPER_L0_M,bobgfx+HOPPER_L1_D,bobgfx+HOPPER_L1_M
	dc.l	bobgfx+HOPPER_R0_D,bobgfx+HOPPER_R0_M,bobgfx+HOPPER_R1_D,bobgfx+HOPPER_R1_M,bobgfx+HOPPER_R0_D,bobgfx+HOPPER_R0_M,bobgfx+HOPPER_R1_D,bobgfx+HOPPER_R1_M
	dc.l	bobgfx+DART_0_D,bobgfx+DART_0_M,bobgfx+DART_1_D,bobgfx+DART_1_M,bobgfx+DART_2_D,bobgfx+DART_2_M,bobgfx+DART_3_D,bobgfx+DART_3_M
	dc.l	bobgfx+DART_0_D,bobgfx+DART_0_M,bobgfx+DART_1_D,bobgfx+DART_1_M,bobgfx+DART_2_D,bobgfx+DART_2_M,bobgfx+DART_3_D,bobgfx+DART_3_M
	; Erzbrocken: Bilder liegen hinter der Bossgrafik im Levelpuffer (nur Stage 5 hat sie geladen)
	dc.l	bossbuf+ROCKOFF,bossbuf+ROCKOFF+768,bossbuf+ROCKOFF+1536,bossbuf+ROCKOFF+2304,bossbuf+ROCKOFF+3072,bossbuf+ROCKOFF+3840,bossbuf+ROCKOFF+4608,bossbuf+ROCKOFF+5376
	dc.l	bossbuf+ROCKOFF,bossbuf+ROCKOFF+768,bossbuf+ROCKOFF+1536,bossbuf+ROCKOFF+2304,bossbuf+ROCKOFF+3072,bossbuf+ROCKOFF+3840,bossbuf+ROCKOFF+4608,bossbuf+ROCKOFF+5376
	; Schlangenwelle: Bilder des Schwarmjaegers
	dc.l	bobgfx+SWARM_0_D,bobgfx+SWARM_0_M,bobgfx+SWARM_1_D,bobgfx+SWARM_1_M,bobgfx+SWARM_2_D,bobgfx+SWARM_2_M,bobgfx+SWARM_3_D,bobgfx+SWARM_3_M
	dc.l	bobgfx+SWARM_0_D,bobgfx+SWARM_0_M,bobgfx+SWARM_1_D,bobgfx+SWARM_1_M,bobgfx+SWARM_2_D,bobgfx+SWARM_2_M,bobgfx+SWARM_3_D,bobgfx+SWARM_3_M
	; 0.65 Alarmsirene: zwei Bilder im Wechsel
	; 0.70: Sirene (wird nicht mehr platziert) ohne eigene Bilder - spart Chip-RAM
	dc.l	bobgfx+TURRET_L0_D,bobgfx+TURRET_L0_M,bobgfx+TURRET_L1_D,bobgfx+TURRET_L1_M,bobgfx+TURRET_L0_D,bobgfx+TURRET_L0_M,bobgfx+TURRET_L1_D,bobgfx+TURRET_L1_M
	dc.l	bobgfx+TURRET_L0_D,bobgfx+TURRET_L0_M,bobgfx+TURRET_L1_D,bobgfx+TURRET_L1_M,bobgfx+TURRET_L0_D,bobgfx+TURRET_L0_M,bobgfx+TURRET_L1_D,bobgfx+TURRET_L1_M
enemore:		; 0.125 (soleil0815: "keine Fliegen im Weltall"): Eintraege 32..143 fuer Ore Belt - Frachter, Stachelmine,
		; Erzkrabbler, Springer, Pfeil, Erzbrocken, Bergbaudrohne (Bilder im Levelpuffer hinter dem Erzfresser)
	dc.l	bossbuf+OBH0,bossbuf+OBH0M,bossbuf+OBH1,bossbuf+OBH1M,bossbuf+OBH0,bossbuf+OBH0M,bossbuf+OBH1,bossbuf+OBH1M
	dc.l	bossbuf+OBH0,bossbuf+OBH0M,bossbuf+OBH1,bossbuf+OBH1M,bossbuf+OBH0,bossbuf+OBH0M,bossbuf+OBH1,bossbuf+OBH1M
	dc.l	bossbuf+OBM0,bossbuf+OBM0M,bossbuf+OBM1,bossbuf+OBM1M,bossbuf+OBM2,bossbuf+OBM2M,bossbuf+OBM3,bossbuf+OBM3M
	dc.l	bossbuf+OBM0,bossbuf+OBM0M,bossbuf+OBM1,bossbuf+OBM1M,bossbuf+OBM2,bossbuf+OBM2M,bossbuf+OBM3,bossbuf+OBM3M
	dc.l	bossbuf+OBCL0,bossbuf+OBCL0M,bossbuf+OBCL1,bossbuf+OBCL1M,bossbuf+OBCL2,bossbuf+OBCL2M,bossbuf+OBCL3,bossbuf+OBCL3M
	dc.l	bossbuf+OBCR0,bossbuf+OBCR0M,bossbuf+OBCR1,bossbuf+OBCR1M,bossbuf+OBCR2,bossbuf+OBCR2M,bossbuf+OBCR3,bossbuf+OBCR3M
	dc.l	bobgfx+HOPPER_L0_D,bobgfx+HOPPER_L0_M,bobgfx+HOPPER_L1_D,bobgfx+HOPPER_L1_M,bobgfx+HOPPER_L0_D,bobgfx+HOPPER_L0_M,bobgfx+HOPPER_L1_D,bobgfx+HOPPER_L1_M
	dc.l	bobgfx+HOPPER_R0_D,bobgfx+HOPPER_R0_M,bobgfx+HOPPER_R1_D,bobgfx+HOPPER_R1_M,bobgfx+HOPPER_R0_D,bobgfx+HOPPER_R0_M,bobgfx+HOPPER_R1_D,bobgfx+HOPPER_R1_M
	dc.l	bobgfx+DART_0_D,bobgfx+DART_0_M,bobgfx+DART_1_D,bobgfx+DART_1_M,bobgfx+DART_2_D,bobgfx+DART_2_M,bobgfx+DART_3_D,bobgfx+DART_3_M
	dc.l	bobgfx+DART_0_D,bobgfx+DART_0_M,bobgfx+DART_1_D,bobgfx+DART_1_M,bobgfx+DART_2_D,bobgfx+DART_2_M,bobgfx+DART_3_D,bobgfx+DART_3_M
	dc.l	bossbuf+ROCKOFF,bossbuf+ROCKOFF+768,bossbuf+ROCKOFF+1536,bossbuf+ROCKOFF+2304,bossbuf+ROCKOFF+3072,bossbuf+ROCKOFF+3840,bossbuf+ROCKOFF+4608,bossbuf+ROCKOFF+5376
	dc.l	bossbuf+ROCKOFF,bossbuf+ROCKOFF+768,bossbuf+ROCKOFF+1536,bossbuf+ROCKOFF+2304,bossbuf+ROCKOFF+3072,bossbuf+ROCKOFF+3840,bossbuf+ROCKOFF+4608,bossbuf+ROCKOFF+5376
	dc.l	bossbuf+OBD0,bossbuf+OBD0M,bossbuf+OBD1,bossbuf+OBD1M,bossbuf+OBD2,bossbuf+OBD2M,bossbuf+OBD3,bossbuf+OBD3M
	dc.l	bossbuf+OBD0,bossbuf+OBD0M,bossbuf+OBD1,bossbuf+OBD1M,bossbuf+OBD2,bossbuf+OBD2M,bossbuf+OBD3,bossbuf+OBD3M
enemfly:		; 0.114: Eintraege 32..143 fuer Sky Raid (Drohne = Kapseltraeger, Schwarm = kleine Bio-Schiffe (0.115), Welle = Wellenflieger, Geschuetz) - Bilder im Levelpuffer
	dc.l	bossbuf+SKC0,bossbuf+SKC0M,bossbuf+SKC1,bossbuf+SKC1M,bossbuf+SKC2,bossbuf+SKC2M,bossbuf+SKC1,bossbuf+SKC1M
	dc.l	bossbuf+SKC0,bossbuf+SKC0M,bossbuf+SKC1,bossbuf+SKC1M,bossbuf+SKC2,bossbuf+SKC2M,bossbuf+SKC1,bossbuf+SKC1M
	dc.l	bossbuf+SKS0,bossbuf+SKS0M,bossbuf+SKS1,bossbuf+SKS1M,bossbuf+SKS0,bossbuf+SKS0M,bossbuf+SKS1,bossbuf+SKS1M
	dc.l	bossbuf+SKS0,bossbuf+SKS0M,bossbuf+SKS1,bossbuf+SKS1M,bossbuf+SKS0,bossbuf+SKS0M,bossbuf+SKS1,bossbuf+SKS1M
	dc.l	bossbuf+SKTL0,bossbuf+SKTL0M,bossbuf+SKTL1,bossbuf+SKTL1M,bossbuf+SKTL0,bossbuf+SKTL0M,bossbuf+SKTL1,bossbuf+SKTL1M
	dc.l	bossbuf+SKTR0,bossbuf+SKTR0M,bossbuf+SKTR1,bossbuf+SKTR1M,bossbuf+SKTR0,bossbuf+SKTR0M,bossbuf+SKTR1,bossbuf+SKTR1M
	dc.l	bobgfx+HOPPER_L0_D,bobgfx+HOPPER_L0_M,bobgfx+HOPPER_L1_D,bobgfx+HOPPER_L1_M,bobgfx+HOPPER_L0_D,bobgfx+HOPPER_L0_M,bobgfx+HOPPER_L1_D,bobgfx+HOPPER_L1_M
	dc.l	bobgfx+HOPPER_R0_D,bobgfx+HOPPER_R0_M,bobgfx+HOPPER_R1_D,bobgfx+HOPPER_R1_M,bobgfx+HOPPER_R0_D,bobgfx+HOPPER_R0_M,bobgfx+HOPPER_R1_D,bobgfx+HOPPER_R1_M
	dc.l	bobgfx+DART_0_D,bobgfx+DART_0_M,bobgfx+DART_1_D,bobgfx+DART_1_M,bobgfx+DART_2_D,bobgfx+DART_2_M,bobgfx+DART_3_D,bobgfx+DART_3_M
	dc.l	bobgfx+DART_0_D,bobgfx+DART_0_M,bobgfx+DART_1_D,bobgfx+DART_1_M,bobgfx+DART_2_D,bobgfx+DART_2_M,bobgfx+DART_3_D,bobgfx+DART_3_M
	dc.l	bossbuf+ROCKOFF,bossbuf+ROCKOFF+768,bossbuf+ROCKOFF+1536,bossbuf+ROCKOFF+2304,bossbuf+ROCKOFF+3072,bossbuf+ROCKOFF+3840,bossbuf+ROCKOFF+4608,bossbuf+ROCKOFF+5376
	dc.l	bossbuf+ROCKOFF,bossbuf+ROCKOFF+768,bossbuf+ROCKOFF+1536,bossbuf+ROCKOFF+2304,bossbuf+ROCKOFF+3072,bossbuf+ROCKOFF+3840,bossbuf+ROCKOFF+4608,bossbuf+ROCKOFF+5376
	dc.l	bossbuf+SKW0,bossbuf+SKW0M,bossbuf+SKW1,bossbuf+SKW1M,bossbuf+SKW2,bossbuf+SKW2M,bossbuf+SKW1,bossbuf+SKW1M
	dc.l	bossbuf+SKW0,bossbuf+SKW0M,bossbuf+SKW1,bossbuf+SKW1M,bossbuf+SKW2,bossbuf+SKW2M,bossbuf+SKW1,bossbuf+SKW1M
hptab:	dc.b	0,3,4,2,1,6,3,2,4,1,6
	even
; Schwierigkeit (normal, schwer - 0.149 soleil0815: "easy ist einfach durchrennen, fast wie Cheaten" - raus):
; Leben, Pause Geschuetz, Pause Drohne, Boss-Energie
difftab:
	dc.w	3,3			; 0.164w (soleil0815: "auf Hard die Leben zu kuerzen ist unfair - Hard muss anders hart
					; werden"): Normal und Schwer beide 3 Leben (vorher Schwer 2)
	dc.w	44,32			; 0.97/0.101/0.129/0.130: Normal und Schwer schiessen oefter (0.129: 52/40)
	dc.w	56,42			; 0.130 (0.129: 68/52)
	dc.w	167,227			; 1.0.1 (soleil0815: "Bosskaempfe zu langatmig - wie bei Turrican kuerzer"): zwei Drittel
					; (0.130: 250/340, soleil0815: "schwerer geworden ist es nicht"): Normal und Schwer halten noch mehr
					; aus (0.129: 190/260, 0.98: 110/150/200)
; Boss je Levelart: 3 Bilder (Daten, Maske), Breite in Worten, Hoehe, Maul x/y, Zweitwaffe x/y
	include	"build/bossdefs.i"
; Ablauflaenge und Drehbuch je Boss
bscripts:
	dc.w	513			; 0.164z: mit Helfern (Schwarm)
	dc.l	bscript1
	dc.w	554			; 0.164x Leviathan
	dc.l	bscript2
	dc.w	603			; 0.165a Koloss mit Funkendrohnen
	dc.l	bscript3
	dc.w	806			; 0.165a Aal ohne Helfer
	dc.l	bscript4
	dc.w	398			; 0.164x Erzfresser
	dc.l	bscript5
	dc.w	708			; 0.164x Nexus Heart (Phase 2: 975 mit Rundflug)
	dc.l	bscript6
	dc.w	730			; 0.164x Riesenroboter (1.0.1: kuerzer)
	dc.l	bscript7
; Gegnerschuesse: je Form 4 Eintraege (Bild 0 rechts, Bild 0 links, Bild 1 rechts, Bild 1 links)
firegfx:
	dc.l	bobgfx+FIRE_0_D,bobgfx+FIRE_0_M,bobgfx+FIRE_0_D,bobgfx+FIRE_0_M
	dc.l	bobgfx+FIRE_1_D,bobgfx+FIRE_1_M,bobgfx+FIRE_1_D,bobgfx+FIRE_1_M
	dc.l	bobgfx+FIREB_L0_D,bobgfx+FIREB_L0_M,bobgfx+FIREB_R0_D,bobgfx+FIREB_R0_M
	dc.l	bobgfx+FIREB_L1_D,bobgfx+FIREB_L1_M,bobgfx+FIREB_R1_D,bobgfx+FIREB_R1_M
	dc.l	bobgfx+FIREC_L0_D,bobgfx+FIREC_L0_M,bobgfx+FIREC_R0_D,bobgfx+FIREC_R0_M
	dc.l	bobgfx+FIREC_L1_D,bobgfx+FIREC_L1_M,bobgfx+FIREC_R1_D,bobgfx+FIREC_R1_M
	dc.l	bobgfx+FIRED_0_D,bobgfx+FIRED_0_M,bobgfx+FIRED_0_D,bobgfx+FIRED_0_M
	dc.l	bobgfx+FIRED_1_D,bobgfx+FIRED_1_M,bobgfx+FIRED_1_D,bobgfx+FIRED_1_M
	dc.l	bobgfx+FIREE_0_D,bobgfx+FIREE_0_M,bobgfx+FIREE_0_D,bobgfx+FIREE_0_M
	dc.l	bobgfx+FIREE_1_D,bobgfx+FIREE_1_M,bobgfx+FIREE_1_D,bobgfx+FIREE_1_M
	; 0.101 soleil0815s Geschoss-Blaetter: 6 Plasma-Orb (Skorpion), 7 Rakete (Schmelzkoloss), 8 Rotorblatt (Robo-Aal)
	dc.l	bobgfx+FIREF_L0_D,bobgfx+FIREF_L0_M,bobgfx+FIREF_R0_D,bobgfx+FIREF_R0_M
	dc.l	bobgfx+FIREF_L1_D,bobgfx+FIREF_L1_M,bobgfx+FIREF_R1_D,bobgfx+FIREF_R1_M
	dc.l	bobgfx+FIREG_L0_D,bobgfx+FIREG_L0_M,bobgfx+FIREG_R0_D,bobgfx+FIREG_R0_M
	dc.l	bobgfx+FIREG_L1_D,bobgfx+FIREG_L1_M,bobgfx+FIREG_R1_D,bobgfx+FIREG_R1_M
	dc.l	bobgfx+FIREH_0_D,bobgfx+FIREH_0_M,bobgfx+FIREH_0_D,bobgfx+FIREH_0_M
	dc.l	bobgfx+FIREH_1_D,bobgfx+FIREH_1_M,bobgfx+FIREH_1_D,bobgfx+FIREH_1_M
sparkgfx:	dc.l	bobgfx+SPARK_0_D,bobgfx+SPARK_0_M,bobgfx+SPARK_1_D,bobgfx+SPARK_1_M,bobgfx+SPARK_2_D,bobgfx+SPARK_2_M
explgfx:
	dc.l	bobgfx+EXPL_0_D,bobgfx+EXPL_0_M,bobgfx+EXPL_1_D,bobgfx+EXPL_1_M
	dc.l	bobgfx+EXPL_2_D,bobgfx+EXPL_2_M,bobgfx+EXPL_3_D,bobgfx+EXPL_3_M
firefly:		; 0.115: Sky Raid (70 Langworte wie firegfx + sparkgfx): 1 Glutkugel, 4 Fleischkapsel, 5 Ring (eigene
			; Zeichnung), 6 Panzerkugel, 7 Bio-Rakete - Bilder im Levelpuffer; Funken = Einschlag-Blitze
	dc.l	bossbuf+SKLF0,bossbuf+SKLF0M,bossbuf+SKLF0,bossbuf+SKLF0M,bossbuf+SKLF1,bossbuf+SKLF1M,bossbuf+SKLF1,bossbuf+SKLF1M
	dc.l	bobgfx+FIREB_L0_D,bobgfx+FIREB_L0_M,bobgfx+FIREB_R0_D,bobgfx+FIREB_R0_M
	dc.l	bobgfx+FIREB_L1_D,bobgfx+FIREB_L1_M,bobgfx+FIREB_R1_D,bobgfx+FIREB_R1_M
	dc.l	bobgfx+FIREC_L0_D,bobgfx+FIREC_L0_M,bobgfx+FIREC_R0_D,bobgfx+FIREC_R0_M
	dc.l	bobgfx+FIREC_L1_D,bobgfx+FIREC_L1_M,bobgfx+FIREC_R1_D,bobgfx+FIREC_R1_M
	dc.l	bossbuf+SKLP0,bossbuf+SKLP0M,bossbuf+SKLP0,bossbuf+SKLP0M,bossbuf+SKLP1,bossbuf+SKLP1M,bossbuf+SKLP1,bossbuf+SKLP1M
	dc.l	bossbuf+SKLP0,bossbuf+SKLP0M,bossbuf+SKLP0,bossbuf+SKLP0M,bossbuf+SKLP1,bossbuf+SKLP1M,bossbuf+SKLP1,bossbuf+SKLP1M
	dc.l	bossbuf+SKLR0,bossbuf+SKLR0M,bossbuf+SKLR0,bossbuf+SKLR0M,bossbuf+SKLR1,bossbuf+SKLR1M,bossbuf+SKLR1,bossbuf+SKLR1M	; 0.128 Panzerkugel: soleil0815s Geschuetzkugel
	dc.l	bossbuf+SKLM0,bossbuf+SKLM0M,bossbuf+SKLM0,bossbuf+SKLM0M,bossbuf+SKLM1,bossbuf+SKLM1M,bossbuf+SKLM1,bossbuf+SKLM1M
	dc.l	bobgfx+FIREH_0_D,bobgfx+FIREH_0_M,bobgfx+FIREH_0_D,bobgfx+FIREH_0_M
	dc.l	bobgfx+FIREH_1_D,bobgfx+FIREH_1_M,bobgfx+FIREH_1_D,bobgfx+FIREH_1_M
	dc.l	bossbuf+SKI0,bossbuf+SKI0M,bossbuf+SKI1,bossbuf+SKI1M,bossbuf+SKI1,bossbuf+SKI1M
glyphs:	incbin	"build/glyphs.bin"

	section	worldbss,bss
enemhstd:	ds.l	112		; 0.114: Eintraege 32..143 von enemgfx (Standard)
firehstd:	ds.l	70		; 0.115: firegfx + sparkgfx (Standard)
turfire:	ds.w	1		; 0.122: Muendungsfeuer an der Luke des Leviathan
gnum:		ds.w	1
ghpmax:		ds.w	1
ovrt0:		ds.w	1		; 0.140: Schussart (0..7) mit eigener Grafik, -1 = keine
ovrt1:		ds.w	1
ovrbuf0:	ds.l	8		; je 4 x (Daten, Maske)
ovrbuf1:	ds.l	8
sstkt:		ds.w	1		; 0.140: Zeit bis zum grossen Schild-Angriff des Bosses
sstkk:		ds.w	1		; 0.140: welche Walze als naechste (0 springen, 1 rollen)		; 0.140: Anfangsenergie des Flug-Waechters (Lebensbalken)		; 0.115: wievielter Waechter im Abschnitt (Sky Raid: 1 = Bio-Kreuzer)
cellk:		ds.w	1		; 0.115: Zaehler fuer Aegis-Energiezellen
musreq:		ds.w	1		; 0.118: S gedrueckt (Musik an/aus)
skyfly:		ds.w	1		; 0.114: Sky Raid - eigene Gegnergrafik
msgs:	ds.b	MSGSSIZE		; 0.59: aus data/gfx.dat
nbobq:		ds.w	1
rq_n:		ds.w	1
rq_regs:	ds.l	3
nrests:		ds.w	2
LZMAX	equ	16
lzq_on:		ds.w	1		; 0.164u: Laserzaun-Wunsch (aus Bild B) - an, x, y, Zeilen, Schluessel, Bildzeiger
lzq_x:		ds.w	1
lzq_y:		ds.w	1
lzq_n:		ds.w	1
lzq_key:	ds.l	1
lzq_ptr:	ds.l	LZMAX
lzpend:		ds.w	1		; lz_stamp hat etwas zu tun
lzcost:		ds.l	1		; Blitter-Takte des Stempels in diesem Bild A
lzz_on:		ds.w	1		; Zone (fuer lz_hit): Wunsch des letzten Durchgangs
lzpiece:	ds.w	1		; Zaun-Stuecke werden gerade als BOBs eingereiht
lzz_x:		ds.w	1
lzz_y:		ds.w	1
lzz_n:		ds.w	1
lzs_ok:		ds.w	2		; je Puffer: gestempelt
lzs_x:		ds.w	2
lzs_y:		ds.w	2
lzs_n:		ds.w	2
lzs_rst:	ds.w	2
lzs_key:	ds.l	2
syncrst:	ds.w	1
		; zaehlt Neuaufbauten der Puffer (sync_area .reset)
nrestptr:	ds.l	1
restbase:	ds.l	1
saveend:	ds.l	1
frontbuf:	ds.l	1
backbuf:	ds.l	1
bufidx:		ds.w	1
bobq:		ds.b	MAXBOB*16
restlists:	ds.b	2*MAXBOB*12
enemies:	ds.b	NENEMY*ESIZE
picks:		ds.w	NPICK*4
expls:		ds.w	NEXPL*4
fires:		ds.w	NFIRE*5
score:		ds.l	1
lives:		ds.w	1
energy:		ds.w	1
invuln:		ds.w	1
gstate:		ds.w	1
gtimer:		ds.w	1
msgidx:		ds.w	1
msgtime:	ds.w	1
bobarea:	ds.w	1
bobbud:		ds.w	3		; 0.131: Budget, 3/4 (Effekte), 3/2 (Obergrenze) - nach einem verlorenen Bild 1 s knapper
bobskip:	ds.w	1
restcost:	ds.l	1		; 0.148: Wiederherstellen in Bild A (Worte x Zeilen)
bbcost:		ds.l	1		; 0.148: Boss-Kopie/Loeschen in Bild A (Takte)
perfmaxa:	ds.w	1
	ifd	PLOST
bbdone:	ds.w	1
	endif
dtcnt:		ds.w	1
msgback:	ds.w	1
deathmsg:	ds.w	1
deathx:		ds.w	1
deathy:		ds.w	1
huddirty:	ds.w	1
bardirty:	ds.w	1		; 0.148: nur Lebensbalken (Meldungsfeld) neu
scoredirty:	ds.w	1
crydirty:	ds.w	1		; 0.164n: nur die Kristall-Ziffern im HUD neu
endirty:	ds.w	1		; 0.164n: nur der Energiebalken
arcdirty:	ds.w	1		; 0.164n: nur das Kettenblitz-Feld
hazkill:	ds.w	1		; 0.164k: Gegner stirbt in einer Gefahr (Saeure, Lava, Strom) - keine Kapsel
nact:		ds.w	1
actlist:	ds.l	34
hbox:		ds.b	34*12		; 0.131: Trefferboxen (hb_build)
nhb:		ds.w	1
hbfr:		ds.w	1
HBN		equ	10		; 0.131: Baender je 32 Pixel (320 Pixel ab 32 ueber dem Bild)
HBL		equ	34		; Platz je Band (alle Boxen)
hbyb:		ds.w	1
hbcnt:		ds.b	HBN
hblist:		ds.b	HBN*HBL
	even
hbx0:		ds.w	HBN		; 0.164v: je Band kleinstes links / groesstes rechts der Trefferboxen
hbx1:		ds.w	HBN
hurtd:		ds.w	1		; 0.131
orefc:		ds.w	1
ore1up:		ds.w	1
hurtsoft:	ds.b	1
	even
slowcnt:	ds.l	1
camlock:	ds.w	1
nearcnt:	ds.w	1		; 0.98
nnear:		ds.w	1
nearptr:	ds.l	1
nearlist:	ds.l	NNEAR
bstate:		ds.w	1
bx:		ds.w	1
bvx:		ds.w	1
bhp:		ds.w	1
addsup:		ds.w	1		; 1.0: Helfer des Drehbuchs leben noch - Boss ohne Schaden
gurudone:	ds.w	1		; 0.135: Guru-Tafel des Endbosses schon gezeigt
bhpmax:		ds.w	1
barlast:	ds.w	1		; 0.141: zuletzt gezeigte Energie (bar_watch)
bwincap:	ds.w	1		; 0.106: Treffer je offenem Fenster
	ifd	WINLOG
wlopen:	ds.w	1
wlt:	ds.w	1
	endif
bwinhit:	ds.w	1
armph:		ds.w	1		; 0.106: Fangarm-Schlag laeuft (Bild 1..56)
btimer:		ds.w	1
qn:		ds.w	1		; 0.159: wievieltes Beben (Stelle in der Lueckenfolge)
qgap:		ds.w	1
bback:		ds.w	1		; 0.164x Skorpion: Rueckzug laeuft (bis der Kern aufgeht)
bbtx:		ds.w	1		; 0.164x: Ziel des Rueckzugs (bx)
bbside:		ds.w	1		; 0.164x: 0 = Boss rechts, 1 = Boss links
bslast:		ds.w	1
bspos:		ds.w	1		; 0.164x: Stelle im Drehbuch
bwaitamb:	ds.w	1		; 0.164x: Drehbuch wartet auf die Drohnen (Rest-Bilder)
bbusy:		ds.w	1		; 0.164x: ein Angriff laeuft (angesagt, Kern noch nicht offen) - Boss bewegt sich nicht
bflyt:		ds.w	1		; 0.164x Herz: Rundflug aus dem Drehbuch (Restschritte)
bdivex:		ds.w	1		; 0.164x Aal: Heldenmitte bei der Ansage des Abtauchens		; 0.164x: zuletzt ausgefuehrtes Drehbuch-Bild
bwalkt:		ds.w	1		; 0.164x Koloss: Laufzeit aus dem Drehbuch
bhopreq:	ds.w	1		; 0.164x: Sprung aus dem Drehbuch		; 0.159: Luecke des naechsten Bebens (Spalte 0-5)
qdustt:		ds.w	1		; 0.159: so viele Bilder rieselt es noch
qcol:		ds.w	1		; 0.159: Spalte des letzten Broesels
bmsghold:	ds.w	1		; 0.159: so viele Bilder steht die Ansage noch fest im Meldungsfeld
bflash:		ds.w	1
bopen:		ds.w	1
bentry:		ds.w	1
ambn:		ds.w	1
ambwarn:	ds.w	1		; 0.112: Hinterhalt-Ankuendigung laeuft (Weltbilder)
ambcy:		ds.w	1		; 0.112: Deckenunterkante der letzten Hinterhalt-Drohne (-1 keine)
debdn:		ds.b	1		; 0.112: Truemmer fallen nach unten
		even
zdark:		ds.w	1		; 0.99: in der dunklen Zone
jetlev:		ds.w	1
	ifd	TESTWALL
twc:		ds.w	1
	endif		; 0.100: aktueller Brenner haengt am Hebel
pwroff:		ds.w	1
balorig:	ds.l	3		; 0.98b: Hinterhalt laeuft
ambi:		ds.w	1
ambt:		ds.w	1
ambhx:		ds.w	1		; 0.98: Boss-Auftritt (Bilder ohne Angriff)
dimlvl:		ds.w	1
dimw:		ds.w	1
flashred:	ds.w	1
barmsg:		ds.w	1
rnd:		ds.w	1
boomstate:	ds.w	1
bombs:		ds.w	1
bombwave:	ds.w	1
bwarn:		ds.w	1		; 0.74: Countdown der Boss-Warnung
balarmt:	ds.w	1		; 0.96: Takt fuer den wiederkehrenden Alarm
bloot:		ds.w	1		; 0.97: Treffer bis zur naechsten Beute
bwhite:		ds.w	1
pullt:		ds.w	1		; 0.59: Traktorstrahl laeuft noch so viele Bilder
warns:		ds.w	3*NWARN
bphase2:	ds.w	1
bossdef:	ds.b	42
bossy0:		ds.w	1
rbarmt:		ds.w	1		; 0.132: Roboterarm - Bilder bis zum Ende des Schlags
rbax:		ds.w	1		; 0.132: Roboterarm links - x
rbbx:		ds.w	1		; 0.157: Roboterarm rechts - x
rbbake:		ds.w	1		; 0.164o: ruhende Arme, die boss_blit mit dem Koerper zeichnet (Bit 0 links, 1 rechts, 2 links zerstoert)
rbbaken:	ds.w	1
rbarmxy:	ds.l	4		; 0.164w: x, y der festen Arme je Eintrag in rbarml
rbarml:		ds.l	4		; 0.164o: je Puffer, wo die festen Arme zuletzt standen (0 = keiner)
rbnew:		ds.w	1
rbside:		ds.w	1		; 0.157: 1 = der rechte Arm schlaegt
ecnt:		ds.w	1
debkind:	ds.w	1		; 0.108: naechste Splitter: 0 Fels, 1 Metall (Byte debkind)
stattm:		ds.w	1		; 0.107: Bilanz-Tafel steht seit (Bilder)
statrel:	ds.w	1
scanact:	ds.l	1		; 0.107: Scannerdrohne, deren Strahl gerade leuchtet
scanfrm:	ds.w	1
ethm:		ds.w	1		; 0.106: Gegnerverhalten 0 Hoehle/Flug, 1 Giesserei, 2 Labor
arccool:	ds.w	1		; 0.89b Kettenblitz: Bilder bis wieder bereit
arclatch:	ds.w	1
arct:		ds.w	1		; Anzeigedauer
arcn:		ds.w	1
arcpos:		ds.w	2*NARC
wavemaxx:	ds.w	1		; 0.89b: x (Pixel), an dem zuletzt ein Schwarm kam
MAXBOMB	equ	9
MSG_SHLD	equ	93		; 0.140: "SHIELD!"
MSG_EXIT	equ	47		; 0.89b: "EXIT  >>>"			; 0.89b: Bomben sammeln bis 9 (Start 3)
bface:		ds.w	1		; 0.89: 0 = schaut nach links, 1 = nach rechts (Grafik gespiegelt)
bturn:		ds.w	1		; 0.89: <>0 dreht sich gerade (Grafik wird Stueck fuer Stueck gespiegelt)
bturnw:		ds.w	1		; 0.89: waehrend des Umdrehens weiss zeigen
btcool:		ds.w	1
btblk:		ds.w	1		; Spiegeln: Block 0..5 (Reihenfolge weiss, weiss-Maske, normal, ..., offen)
btline:		ds.w	1		; Spiegeln: naechste Zeile im Block
bmx:		ds.w	1		; 0.89: Maulposition x relativ zu bx (je nach Blickrichtung)
hvel:		ds.w	1		; 0.89: Laufgeschwindigkeit des Helden (Pixel je Bild * 16)
hprevx:		ds.l	1
bitrevt:		ds.b	256		; 0.89: Bit-Umkehr-Tabelle zum Spiegeln
BWARNT	equ	190			; 0.89: Dauer des Boss-Auftritts (Bilder)		; 0.89: Hoehe des Bosses (Fuesse auf Zeile 24)
crystot:	ds.w	1
rainy:		ds.w	1
muzzle:		ds.w	1
debris:		ds.b	10*NDEB
bobprio:	ds.w	1
bobpad:		ds.w	1		; 0.164u: 1 = Bild hat ein Leerwort rechts (bob_bytes) - auf Kachelkante weglassen
bsmod:		ds.w	1
bobpadn:	ds.w	1
bobsm:		ds.w	MAXBOB
armcnt:		ds.w	1		; 0.92: Zaehler fuer Panzerkaefer
bchn:		ds.w	1		; 0.91: Anzahl Bruchstuecke des Bosses
bchmir:		ds.w	1		; davon schon gespiegelt
bchtab:		ds.b	12*NBCH
bco:		ds.b	16*NBCH
	even
lv_cyc0:	ds.l	1
lv_zone:	ds.l	1
lv_fire:	ds.l	1
lv_event:	ds.l	1
evdone:		ds.b	64
evalarm:	ds.w	1
evalon:		ds.w	1
chasex:		ds.w	1
levtick:	ds.w	1		; 0.109: Bilder Rauch nach dem Umlegen eines Hebels
chaseev:	ds.l	1		; 0.109: evdone-Byte der laufenden Feuerwand
chaseend:	ds.w	1
chasey:		ds.w	1
guardp:		ds.l	1
wakeblk:	ds.w	1		; 0.164h
tailt:		ds.w	1
zonep:		ds.w	1
sndclink:	ds.w	1
flashcnt:	ds.w	1
overdrv:	ds.w	1
crystals:	ds.w	1
crysgot:	ds.w	1
lv_ncrys:	ds.w	1
; 0.59: Kartengroesse je Level (aus dem Levelkopf)
v_tw:		ds.w	1	; Breite in Kacheln
v_th:		ds.w	1	; Hoehe in Kacheln
v_lw:		ds.w	1	; Breite in Pixeln
v_lh:		ds.w	1	; Hoehe in Pixeln
v_lwm:		ds.w	1	; Breite - 320 (rechter Kamerarand)
v_lhm:		ds.w	1	; Hoehe - GH (unterer Kamerarand)
v_bgwt:		ds.w	1	; Hintergrund: Breite in Kacheln
v_bgw2:		ds.w	1	; ... in Bytes je Zeile
v_bght:		ds.w	1	; Hintergrund: Hoehe in Kacheln
v_ax:		ds.w	1	; Arena: Kamera-x (= Breite - 320)
v_ay:		ds.w	1	; Arena: Kamera-y
v_flyfree:	ds.w	1	; Fluglevel mit senkrechter Kamera
lv_cyc:		ds.l	1
tallydone:	ds.w	1
firetype:	ds.w	1
bombx:		ds.w	1
bomby:		ds.w	1
nsat:		ds.w	1
beamt:		ds.w	1
beamdir:	ds.w	1
beamx:		ds.w	1
beamx2:		ds.w	1
beamy:		ds.w	1
beamh:		ds.w	1
sndpick:	ds.w	1
sndvoice:	ds.w	1
voicebusy:	ds.w	1
satpos:		ds.w	2*MAXSAT
embers:		ds.w	2*NEMBER
armt:		ds.w	1
armcur:		ds.w	1
armi:		ds.w	1
armx:		ds.l	1
army:		ds.l	1
bbeamt:		ds.w	1
bbeamy:		ds.w	1
bbeamo:		ds.w	1		; 0.121: Strahlhoehe relativ zum Boss (Flug)
bbi:		ds.w	1
bbgfx:		ds.l	2
podx:		ds.w	1
pody:		ds.w	1
podside:	ds.w	1		; 0 vorn, 1 hinten
podlvl:		ds.w	1		; 0 kein Pod, 1 Schild+Rammen, 2 schiesst mit, 3 Doppelschuss
shieldt:	ds.w	1
aegist:		ds.w	1		; 0.164l: Aegis-Schutz laeuft (Bilder) - der Schild aus der Kapsel zaehlt nicht fuer den Laserzaun
capcnt:		ds.w	1
charge:		ds.w	1
pbs:		ds.w	1		; 0.127: Plasmakugel Groesse (0 = keine)
crtime:		ds.w	1		; 0.127: Kapseltraeger nach dem Neustart (Bilder bis dahin)
trkt:		ds.w	1		; 0.127: Engstelle - Brocken rieseln (Bilder)
escdown:	ds.w	1		; 0.127: ESC gedrueckt
esclast:	ds.w	1
barmask:	ds.b	16		; 0.164: Balkenmaske je Byte (MSG_W/8)
barpend:	ds.w	1		; 0.164: Balken geaendert, noch nicht gezeichnet
barcool:	ds.w	1
kolledge:	ds.w	1		; 0.164: Koloss - Held wartet oben auf den Simsen (Weltschritte)
quitreq:	ds.w	1		; 0.127: zurueck zum Titel
trkx:		ds.w	1
trky0:		ds.w	1
trky1:		ds.w	1
pbx:		ds.w	1
pby:		ds.w	1
pbn:		ds.w	1
pbboss:		ds.w	1
pbhit:		ds.l	PB_MAXH
d_turret:	ds.w	1
d_drone:	ds.w	1
level:		ds.w	1
lmode:		ds.w	1
lv_startx:	ds.w	1
lv_starty:	ds.w	1
lv_camy:	ds.w	1
lv_msg:		ds.w	1
lv_song:	ds.w	1
lv_boss:	ds.w	1
lv_noboss:	ds.w	1		; 0.102: Abschnitt A - Ausgang statt Boss
exitseq:	ds.w	1		; 0.103: Abgang in den Aufzug (1 hinlaufen, 2 drin)
exitt:		ds.w	1
exithide:	ds.w	1		; Held unsichtbar (im Aufzug)
liftx:		ds.w	1		; x des Aufzugs (deco.s)
lifty:		ds.w	1		; 0.127: y des Aufzugs (Tal: Ausgang mitten in der Karte)
rainx:		ds.w	1
lv_picktiles:	ds.b	6
lv_pal:		ds.l	1
palbuf:		ds.b	1024
; 0.86: Ladepuffer = zweiter Vordergrundpuffer pf1b. Geladen wird nur, wenn kein Spielbild steht
; (Levelwechsel, Titel, Vorspann) - spart 75 KB Chip-RAM.
loadbuf	equ	pf1b
	ifgt	LOADBUF-PF1SIZE
	fail	"Ladepuffer groesser als pf1b"
	endif
lvfh:		ds.l	1
lv_spawn:	ds.l	1
lv_pick:	ds.l	1
flysaved:	ds.w	1		; 0.129: Laufwaffe vor dem ersten Flug gemerkt (runwt/runwl)
runwt:		ds.w	1
runwl:		ds.w	1
talsaved:	ds.w	1		; 0.126: Ausruestung beim Absturz gesichert (talabil/talwt/talwl)
stchg:		ds.w	1		; 0.164s: Ladestation zeigt das Aufladen (Bilder)
tcrate:		ds.w	1		; 0.125 Tal 2: 1 = Waffenkiste zu, 2 = Hinweis gezeigt, 0 = offen / kein Tal
talabil:	ds.w	1		; 0.125: Ausruestung vor dem Absturz (kommt aus der Kiste zurueck)
talwt:		ds.w	1
talwl:		ds.w	1
maxen:		ds.w	1		; 0.125: Hoechstenergie (12, je Geheimraum +2)
by:		ds.w	1
bossgfx:	ds.l	1
bossdx:		ds.w	1
bossdy:		ds.w	1
bossww:		ds.w	1
bossh:		ds.w	1
bossdraw:	ds.w	1
bosslh:		ds.w	2		; 0.164o: je Puffer die zuletzt gezeichnete Hoehe
bossoh:		ds.w	1
zapt:		ds.w	1		; 0.114 Aal
lungeph:	ds.w	1
bjph:		ds.w	1		; 0.125 Bosssprung: 0 nein, 1 Ankuendigung, 2 hoch, 3 oben, 4 runter
bjt:		ds.w	1
bjoff:		ds.w	1
bjcool:		ds.w	1
bjclr:		ds.w	1
bcorner:	ds.w	1
lunget:		ds.w	1
diveph:		ds.w	1
divet:		ds.w	1
bhome:		ds.w	1
bhome2:		ds.w	1
aalrise:	ds.w	1
bhide:		ds.w	1
bforce:		ds.w	1
bossclr:	ds.w	1
	cnop	0,4
bosslast:	ds.l	8		; je Puffer: Pufferadresse, letztes Ziel; +16: Bild, +22: Verschiebung (0.140)
bw:		ds.w	1
bh:		ds.w	1
bomblatch:	ds.w	1

	section	worldchip,bss_c
	cnop	0,8
bobgfx:	ds.b	BOBSSIZE		; 0.59: wird beim Start aus data/gfx.dat gefuellt

	section	worldchipbss,bss_c
bossbuf:	ds.b	BOSSBUF
savebufs:	ds.b	2*SAVESIZE

