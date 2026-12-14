;=============================================================================
; THE LOST HERO - Prototyp 0.1  (Amiga 1200 / AGA, 68020, nur Chip-RAM)
;
; Dual Playfield: PF1 = Vordergrund (4 Planes, Farben 1-15)
;                 PF2 = Hintergrund (4 Planes, Farben 17-31), halbe Scrollgeschw.
; Copper: Himmel-Verlauf ueber COLOR00 (24 Bit), HUD oben mit 8 Planes
; Held: 3 attached Sprite-Paare (48 x 48, 15 Farben), Schuesse: Sprite 6
; Steuerung: Joystick Port 2 (Feuer, 2. Knopf), CD32-Pad (Rot = Feuer,
;            Blau = Springen), Hoch = Springen. Linke Maustaste 2 s halten = Ende.
;=============================================================================

	include	"build/consts.i"

; 0.164 (soleil0815: "Wir machen das Spiel fuers CD32 exklusiv. Und fuer Amiga 1200 und setzt halt CD-ROM voraus"):
; es gibt nur noch die CD-Fassung - Musik von der CD (CD32 oder A1200 mit CD-Laufwerk), ohne CD nur Effekte und
; Hintergrundgeraeusche. Die gespielte Musik (trk.s, Songdateien) ist entfernt.
	ifnd	CD32
CD32	equ	1
	endif

CUSTOM	equ	$dff000
DMACONR	equ	$002
VPOSR	equ	$004
JOY1DAT	equ	$00c
POTINP	equ	$016
INTENAR	equ	$01c
POTGO	equ	$034
COP1LC	equ	$080
COPJMP1	equ	$088
DMACON	equ	$096
INTENA	equ	$09a
INTREQ	equ	$09c
INTREQR	equ	$01e		; 0.144: aus music.s hierher (gesampelte Musik ist raus)
BPLCON3	equ	$106
COLOR00	equ	$180
DBGSTOP	macro			; Testfassung: bei Stufe DBGSTOP anhalten, Bildschirm einfarbig
	ifd	DBGST
	ifeq	DBGST-\1
	lea	CUSTOM,a6
	move.w	#$7fff,INTENA(a6)
	move.w	#$7fff,DMACON(a6)
	move.w	#$0200,$100(a6)
	move.w	#$0000,$106(a6)
.dbs\@:	move.w	#$0f0,COLOR00(a6)
	bra.s	.dbs\@
	endc
	endc
	endm
CIAAPRA	equ	$bfe001

; Spielphysik (Fixpunkt: 1 Pixel = 16)
ACC	equ	3
FRIC	equ	4
MAXV	equ	38
GRAV	equ	4
JUMPV	equ	-92
JUMPV2	equ	-80
JUMPV3	equ	-100		; 0.93: Supersprung (zweiter Sprung mit Kapsel)
CUTV	equ	-28
CUTW	equ	JUMPV+6*GRAV	; 0.135: nur in den ersten 6 Bildern des Sprungs kuerzt Loslassen ihn
MAXFALL	equ	96
FEET	equ	47		; Fusszeile im Sprite
HB_L	equ	14		; Trefferbox links/rechts (Sprite-Pixel)
HB_R	equ	29
MUZZLE_Y equ	21
SHIELD_TIME equ	500			; Bilder (10 Sekunden)
CHARGE_MIN equ	45			; so viele Bilder Feuer halten, dann ist der Strahl geladen
CHARGE_MAX equ	60
	ifnd	NBUL
NBUL	equ	40
	endif
BNCMAX	equ	12		; 0.164: Abprall-Kugeln zugleich (Leistung)
NBULDRAW	equ	28		; 0.102: hoechstens so viele Geschosse je Bild sichtbar (Sprite-Puffer)
YB2		equ	(GH/4+1)*4	; zweiter Eimer
	ifnd	FIRE3
FIRE3	equ	4
	endif
BULSPD	equ	7
FLYBULMAX	equ	22		; 0.132: Schuesse zugleich im Flug
SPRX0	equ	$81		; Sprite-HSTART fuer Bildschirm-x 0
SPRY0	equ	$2c+GAMEY0	; Sprite-VSTART fuer Spiel-y 0 (seit 0.63: Spiel oben, HUD unten)

	section	code,code
	; 0.160: die grossen Chip-Bloecke (Klaenge/Sprache/Held, Copper/HUD) als Hunk 1 und 2 anlegen. LoadSeg legt die
	; Hunks der Reihe nach in den ersten passenden freien Block - grosse zuerst, dann passen die kleinen noch in die
	; Luecken (CD32: der Speicher des Startbilds wird in Stuecken frei, sonst reichte der Chip-RAM nicht).
	section	chipbss,bss_c
	section	chipdata,data_c
	section	code,code

start:
	move.l	4.w,a6
	move.l	sp,initsp		; 0.140: fuer QUIT im Titelmenue (zurueck auf die Startebene)
	cmp.l	#$4c485354,d7		; 0.109: vom Starter (launch.s) geladen - der kuemmert sich um die Workbench
	bne.s	.nls
	tst.l	d2			; 0.140: vom Starter aus der Workbench gestartet?
	sne	wbstart
	bra.s	.cli
.nls:
	sub.l	a1,a1
	jsr	-294(a6)		; FindTask(0)
	move.l	d0,a4
	tst.l	172(a4)			; pr_CLI: von der Workbench gestartet?
	bne.s	.cli
	lea	92(a4),a0
	jsr	-384(a6)		; WaitPort
	lea	92(a4),a0
	jsr	-372(a6)		; GetMsg
	move.l	d0,wbmsg
	st	wbstart
.cli:	lea	dosname(pc),a1
	moveq	#36,d0
	jsr	-552(a6)		; OpenLibrary dos (V36 fuer PROGDIR:)
	move.l	d0,dosbase
	beq	nodos
	bsr	boot_kind		; 0.140: Bootdiskette ohne Workbench? (QUIT zeigt dann einen Hinweis)
	lea	gfxname(pc),a1
	moveq	#0,d0
	jsr	-552(a6)		; OpenLibrary
	move.l	d0,gfxbase
	beq	nogfx
	move.l	d0,a6
	move.l	34(a6),oldview
	move.l	38(a6),oldcop
	sub.l	a1,a1
	jsr	-222(a6)		; LoadView(NULL)
	jsr	-270(a6)		; WaitTOF
	jsr	-270(a6)
	bsr	fc_init			; 0.119: Zusatzspeicher (Fast-RAM) als Dateivorrat, wenn vorhanden
	bsr	hs_load			; 0.164: Bestenliste von der Festplatte / CD32-Speicher (Betriebssystem laeuft hier noch)
	ifd	CD32
	bsr	cd_open			; 0.160: Musik von der CD (Inhaltsverzeichnis lesen)
	endif
	move.l	4.w,a6
	jsr	-132(a6)		; Forbid

	ifd	DBGEXC			; Testfassung: Absturz-Faenger - zeigt Vektor und PC als Graustufen-Balken
	move.l	4.w,a6
	lea	dbg_vbr,a5
	jsr	-30(a6)			; Supervisor
	move.l	d0,a0
	lea	dbg_tab,a1
	moveq	#2,d1
.dv:	move.l	(a1)+,(a0,d1.w*4)
	addq.w	#1,d1
	cmp.w	#12,d1
	blt.s	.dv
	move.l	4.w,a6
	sub.l	a1,a1
	jsr	-294(a6)		; FindTask(0)
	move.l	d0,a0
	move.l	#dbgtrap,50(a0)		; tc_TrapCode
	endif
	lea	CUSTOM,a6
	move.w	INTENAR(a6),oldintena
	move.w	DMACONR(a6),olddma
	move.w	#$7fff,INTENA(a6)
	move.w	#$7fff,INTREQ(a6)
	bsr	waitvbl
	move.w	#$7fff,DMACON(a6)
	move.w	#$0020,$1dc(a6)		; 1.0 (Reddit: "Kamera wackelt beim Laufen" - NTSC-Geraet/Emulator mit 60 Hz):
					; BEAMCON0 = PAL. Das Spiel ist fuer 50 Hz und 256 Zeilen gebaut - auch ein
					; NTSC-CD32/-A1200 zeigt es so in PAL (Bildschirm muss 50 Hz koennen)

	bsr	mus_init
	ifd	PERF
	move.b	#$ff,$bfd400		; CIA-B Timer A frei laufend
	move.b	#$ff,$bfd500
	move.b	#$11,$bfde00
	endif
	bsr	init_buffers
	lea	fn_gfx(pc),a0		; 0.59: Gegner-, Helden- und Meldungsgrafik gepackt von Diskette/Festplatte
	lea	gfxparts(pc),a3
	lea	scrcop,a1		; solange schwarzer Bildschirm
	bsr	file_read
	lea	sfxblk,a0		; 0.101: Klaenge aus Differenzen zurueckrechnen
	move.l	#SFXSIZE-1,d1
	moveq	#0,d0
.sfd:	add.b	(a0),d0
	move.b	d0,(a0)+
	subq.l	#1,d1
	bpl.s	.sfd
	lea	CUSTOM,a6
	ifd	NOMUSIC
	move.w	#1,musoff
	endif
	ifd	CD32			; 0.160: Paula spielt keine Musik - die kommt von der CD (Effekte + Geraeusche)
	tst.w	cdok			; (ohne CD-Laufwerk: Paula-Musik wie bisher)
	beq.s	.nocd
	move.w	#1,musoff
.nocd:
	endif
	move.w	#1,diff
	ifd	TDIFF			; 0.131 Leistungsprobe: Schwierigkeit vorgeben
	move.w	#TDIFF,diff
	endif
	ifd	CUTTEST			; 0.127 Testfassung: Zwischensequenz CUTTEST sofort zeigen
	move.w	#CUTTEST,d0
	bsr	run_cutscene
	endif
	ifd	OUTROTEST		; 0.85: Testfassung - sofort Outro und Abspann
	bsr	run_outro
	endif
	ifd	DEMOFRONT		; 0.120 Test: Testspieler, aber mit Vorspann/Titel wie die echte Fassung
	bsr	front_end
	endif
	ifnd	DEMO
	ifnd	NOFRONT			; Testfassungen ohne Intro-Bilder auf der Diskette
	bsr	front_end		; Vorspann, Titel, Menue (Schwierigkeit)
	endif
	bsr	set_conts		; 0.130: Continues je Schwierigkeit
	endif
	bsr	new_game
	ifd	STARTLEVEL
	move.w	#STARTLEVEL,level
	else
	clr.w	level
	endif
	DBGSTOP	10
	bsr	load_level
	DBGSTOP	6
	bsr	init_game
	DBGSTOP	7
	ifd	TESTEXIT		; 0.140 Testfassung: Abschnitt sofort geschafft (Uebergang/Diskettenwechsel pruefen)
	move.w	#1,gstate
	clr.w	gtimer
	move.w	#1,exitseq
	clr.w	exitt
	endif
	ifd	PICKTEST		; 0.123 Testfassung: alle Extras nebeneinander vor dem Helden
	move.l	hx,d0
	lsr.l	#8,d0
	addq.w	#2,d0
	move.l	hy,d1
	lsr.l	#8,d1
	subq.w	#1,d1
	moveq	#1,d2
.ptl:	bsr	spawn_pick
	addq.w	#1,d0
	addq.w	#1,d2
	cmp.w	#14,d2
	blt.s	.ptl
	endif

	move.l	#copper,COP1LC(a6)
	move.l	#copper,curcop		; 0.160: aktive Copperliste (CD32: cd_poll zeigt sie dem System)
	move.w	d0,COPJMP1(a6)
	move.w	#$ff00,POTGO(a6)
	move.w	#$83e0,DMACON(a6)	; DMAEN BPL COP BLT SPR (Audio startet je Kanal)

	ifd	WSUM			; 0.131 Messung: Weltlogik in 5 Teilen, Mittel je Durchlauf (Summe in psum)
WB	macro
	bsr	rdtimer
	move.w	d1,pt0
	endm
WE	macro
	bsr	rdtimer
	move.w	pt0,d0
	sub.w	d1,d0
	bpl.s	*+6
	add.w	#TIMEWRAP,d0
	ext.l	d0
	add.l	d0,psum+\1*4
	endm
	else
	ifd	PROF4
WB	macro
	bsr	rdtimer
	move.w	d1,pt0
	endm
WE	macro
	bsr	rdtimer
	move.w	pt0,d0
	sub.w	d1,d0
	bpl.s	*+6
	add.w	#TIMEWRAP,d0
	cmp.w	profmx+\1*2,d0
	bls.s	.we\@
	move.w	d0,profmx+\1*2
.we\@:
	endm
	else
WB	macro
	endm
WE	macro
	endm
	endif
	endif
	ifd	PROF4
QB	macro
	endm
QE	macro
	endm
	else
	ifd	PROF3
QB	macro
	bsr	rdtimer
	move.w	d1,pt0
	endm
QE	macro
	bsr	rdtimer
	move.w	pt0,d0
	sub.w	d1,d0
	bpl.s	*+6
	add.w	#TIMEWRAP,d0
	cmp.w	profmx+\1*2,d0
	bls.s	.qe\@
	move.w	d0,profmx+\1*2
.qe\@:
	endm
	else
QB	macro
	endm
QE	macro
	endm
	endif
	endif
	ifd	PROF2
	ifnd	PROF3
	ifd	WSUM			; 0.164t: Weltteile allein messen
PB	macro
	endm
PE	macro
	endm
	else
PB	macro
	bsr	rdtimer
	move.w	d1,pt0
	endm
PE	macro
	bsr	rdtimer
	move.w	pt0,d0
	sub.w	d1,d0
	bpl.s	*+6
	add.w	#TIMEWRAP,d0
	ifd	PSUM			; 0.131: Mittel statt Hoechstwert (Summe; Anzeige teilt durch die Bildzahl)
	ext.l	d0
	add.l	d0,psum+\1*4
	else
	cmp.w	profmx+\1*2,d0
	bls.s	.pe\@
	move.w	d0,profmx+\1*2
.pe\@:
	endif
	endm
	endif
	else
PB	macro
	endm
PE	macro
	endm
	endif
	else
PB	macro
	endm
PE	macro
	endm
	endif
mainloop:
	ifd	PLOAD			; 0.131 Leistungsprobe: Auslastung = Zeilen von Bildbeginn bis Ende der Arbeit
	bsr	rdtimer
	move.w	ldt0,d0
	sub.w	d1,d0
	bpl.s	.ld1
	add.w	#TIMEWRAP,d0
.ld1:	cmp.w	ldmax,d0
	bls.s	.ld2
	move.w	d0,ldmax
.ld2:	ext.l	d0
	add.l	d0,ldsum
	endif
	bsr	waitvbl
	ifd	PLOAD
	bsr	rdtimer
	move.w	d1,ldt0
	endif
	moveq	#0,d0			; 0.131 (soleil0815: "Flackern als Notbremse", wie die Klassiker): ging ein Bild verloren
	move.b	$bfe801,d0		; (CIA-Bildzaehler mehr als 1 weiter), zeichnet der Blitter eine Sekunde lang weniger -
	move.w	d0,d1			; zuerst weichen Funken und Splitter, dann flimmert Ueberzaehliges abwechselnd
	sub.w	ovltod,d0
	move.w	d1,ovltod
	and.w	#255,d0
	cmp.w	#2,d0
	blo.s	.nov
	move.w	#50,ovlt
.nov:	move.w	#BOBBUDGET,d0
	tst.w	ovlt
	beq.s	.ob
	subq.w	#1,ovlt
	move.w	#BOBBUDLO,d0
.ob:	lea	bobbud,a0
	move.w	d0,(a0)+
	move.w	d0,d1
	lsr.w	#2,d1
	sub.w	d1,d0
	move.w	d0,(a0)+		; 3/4
	add.w	d1,d0
	lsr.w	#1,d1
	add.w	d1,d0
	add.w	d1,d0
	move.w	d0,(a0)			; 3/2
	bsr	fade_vbl		; 0.87: Einblenden nach dem Levelstart (zuerst: Farben schnell schreiben)
	bsr	flash_vbl		; Paletten-Blitz nur hier, im Austastbereich
	bsr	xray_vbl		; 0.97: Roentgenbild-Farben ebenso
	bsr	dim_vbl			; 0.98: Abdunkeln vor dem Boss
	bsr	zone_vbl		; Farbzonen, ebenfalls nur im Austastbereich
	ifd	RESERVE			; 0.131 Reserveprobe: RESERVE Rasterzeilen je Bild absichtlich verschwenden - bleibt
	move.l	VPOSR(a6),d0		; das Spiel trotzdem ohne verlorene Bilder, hat es mindestens so viel Luft
	lsr.l	#8,d0
	and.w	#$1ff,d0
	move.w	d0,d2
	add.w	#RESERVE,d2
	cmp.w	#312,d2
	blt.s	.rs1
	sub.w	#312,d2
.rs0:	move.l	VPOSR(a6),d0		; ueber das Bildende: erst den Umlauf abwarten
	lsr.l	#8,d0
	and.w	#$1ff,d0
	cmp.w	#100,d0
	bgt.s	.rs0
.rs1:	move.l	VPOSR(a6),d0
	lsr.l	#8,d0
	and.w	#$1ff,d0
	cmp.w	d2,d0
	blt.s	.rs1
	endif
	ifd	PERF
	bsr	rdtimer			; mehr als 1 Bild seit dem letzten Durchlauf?
	move.w	lasttod,d0
	move.w	d1,lasttod
	sub.w	d1,d0
	bpl.s	.pw
	add.w	#TIMEWRAP,d0
.pw:	cmp.w	#470,d0			; mehr als 1,5 Bilder (Zeilen)
	bcs.s	.pfast
	addq.l	#1,slowcnt
	ifd	PLOST			; 0.148 Messung: welche Bildhaelfte lief ueber, und wurde dabei der Boss kopiert?
	tst.w	phase
	bne.s	.plb
	addq.w	#1,plosta
	tst.w	bbdone
	beq.s	.pfast
	addq.w	#1,plostbb
	bra.s	.pfast
.plb:	addq.w	#1,plostb
	endif
.pfast:	addq.w	#1,perfn
	ifd	PLWIN			; 0.164 Testfassung: kuerzeres Messfenster (Bilder)
	cmp.w	#PLWIN,perfn
	else
	cmp.w	#500,perfn		; alle 10 s: verlorene Bilder der letzten 500 anzeigen
	endif
	blt.s	.pshow
	clr.w	perfn
	move.l	slowcnt,d0		; Anzeige: SSSAAAA = verlorene Bilder, groesste BOB-Flaeche
	mulu.l	#10000,d0
	moveq	#0,d1
	move.w	perfmaxa,d1
	ifd	MUSCHK			; statt BOB-Flaeche: Musikschritte in diesem Fenster (500 Durchlaeufe)
	move.w	mustk,d1
	clr.w	mustk
	endif
	ifd	PLOAD			; statt BOB-Flaeche: hoechste Auslastung (AA) und Mittel (MM) in % eines Bildes
	move.w	ldmax,d1
	mulu.w	#100,d1
	divu.w	#313,d1
	cmp.w	#99,d1
	bls.s	.lp1
	moveq	#99,d1
.lp1:	and.l	#$ffff,d1
	mulu.w	#100,d1
	move.l	ldsum,d2
	ifd	PLWIN
	divu.w	#PLWIN,d2
	else
	divu.w	#500,d2
	endif
	mulu.w	#100,d2
	divu.w	#313,d2
	and.l	#$ffff,d2
	add.l	d2,d1
	clr.w	ldmax
	clr.l	ldsum
	endif
	add.l	d1,d0
	move.l	d0,score
	clr.w	perfmaxa
	clr.l	slowcnt
	ifd	PROF2			; Anzeige: Punkte = A B W 0 (Bild A, Bild B, Welt in % eines Bildes),
	ifd	PSUM
	lea	psum,a1
	lea	profmx,a0
	moveq	#4,d2
.ps:	move.l	(a1),d0
	clr.l	(a1)+
	ifd	PLWIN
	divu.w	#PLWIN,d0
	else
	divu.w	#500,d0			; Mittel je Durchlauf (500 Durchlaeufe je Fenster)
	endif
	move.w	d0,(a0)+
	dbf	d2,.ps
	endif
	lea	profmx,a0		; Kristalle = Held/Schuesse/Kamera in %
	moveq	#4,d2
.pf:	moveq	#0,d0
	move.w	(a0),d0
	mulu.w	#100,d0
	divu.w	#313,d0
	cmp.w	#99,d0
	bls.s	.pf1
	moveq	#99,d0
.pf1:	move.w	d0,(a0)+
	dbf	d2,.pf
	lea	profmx,a0
	moveq	#0,d0
	move.w	(a0),d0		; 0.98: 6 Stellen - AA BB WW
	mulu.l	#10000,d0
	moveq	#0,d1
	move.w	2(a0),d1
	mulu.w	#100,d1
	add.l	d1,d0
	move.w	4(a0),d1
	add.l	d1,d0
	ifd	PROFL			; Testfassung: Leben = Bild A, Kristalle = Bild B (in %), Punkte bleiben
	move.w	PLA(a0),lives
	move.w	PLB(a0),crystals
	endif
	ifd	PROF4			; Punkte: s0 s1 s2 s3/10, Kristalle: s4
	move.w	6(a0),d1
	divu.w	#10,d1
	and.l	#$ffff,d1
	sub.l	d1,d0			; (letzte Stelle ersetzen)
	divu.l	#10,d0
	mulu.l	#10,d0
	add.l	d1,d0
	move.w	8(a0),crystals
	else
	ifd	PSPLIT
	move.w	6(a0),d1		; Kristalle: Held*1000? nein - Held in den Kristallen, Schuesse in den Leben
	move.w	d1,crystals
	move.w	8(a0),lives
	else
	move.w	6(a0),crystals
	endif
	endif
	move.l	d0,score
	clr.l	(a0)+
	clr.l	(a0)+
	clr.w	(a0)
	move.w	#1,huddirty
	endif
	ifd	PLOST			; Anzeige: Punkte AAABBB = verlorene Bilder nach Bild A / B, Kristalle = davon mit Boss-Kopie
	moveq	#0,d0
	move.w	plosta,d0
	mulu.w	#1000,d0
	add.w	plostb,d0
	move.l	d0,score
	move.w	plostbb,crystals
	clr.w	plosta
	clr.w	plostb
	clr.w	plostbb
	move.w	#1,huddirty
	endif
	move.w	#1,scoredirty
.pshow:
	endif
	eor.w	#1,phase
	bne.s	.frameb
	; ---- Bild A: Puffer tauschen, alte BOBs weg, Kacheln, erste Haelfte der BOBs ----
	PB
	bsr	swap_buffers
	bsr	update_display
	bsr	bob_render_a
	PE	0
	bsr	sound_tick
	ifd	PSPLIT
	PB
	bsr	read_input
	bsr	update_hero
	bsr	tal_tick
	PE	3
	PB
	bsr	update_bullets
	PE	4
	bsr	update_camera
	else
	PB
	bsr	read_input
	bsr	update_hero
	bsr	tal_tick		; 0.126: Raetsel im Tal
	bsr	update_bullets
	bsr	update_camera
	PE	3
	endif
	PB
	move.w	#1,bobskip		; erster Logikschritt schon hier (der Blitter arbeitet nebenher);
	bsr	update_world		; seine BOBs wuerden ohnehin verworfen, also gar nicht erst einreihen
	clr.w	bobskip
	PE	2
	bsr	hud_update
	bra	.tail
	; ---- Bild B: restliche BOBs, dann der zweite Schritt Weltlogik (baut die BOB-Liste) ----
.frameb:
	PB
	bsr	update_display
	bsr	bob_render_b
	PE	1
	bsr	sound_tick
	ifd	PSPLIT			; 0.131 Messung: Held (3) und Schuesse (4) getrennt
	PB
	bsr	read_input
	bsr	update_hero
	bsr	tal_tick
	PE	3
	PB
	bsr	update_bullets
	PE	4
	bsr	update_camera
	else
	PB
	bsr	read_input
	bsr	update_hero
	bsr	tal_tick		; 0.126: Raetsel im Tal
	bsr	update_bullets
	bsr	update_camera
	PE	3
	endif
	PB
	bsr	update_world
	PE	2
	ifd	PSPLIT
	bsr	hud_update
	else
	PB
	bsr	hud_update
	PE	4
	endif
.tail:
	ifd	FCTEST			; 0.119 Test: nach 30 s den Abschnitt neu laden (Zusatzspeicher-Vorrat pruefen)
	addq.w	#1,fctcnt
	cmp.w	#1500,fctcnt
	bne.s	.nfct
	bsr	load_level
	bsr	init_game_keep
.nfct:
	endif
	ifd	TDMG			; 0.131 Test: nach 3 s ein Treffer (Schaden 2) - Punkte = Energie danach, Kristalle = Schonzeit
	addq.w	#1,tdmgc
	cmp.w	#150,tdmgc
	bne.s	.ntd
	moveq	#2,d0
	bsr	hurt
	moveq	#0,d0
	move.w	energy,d0
	move.l	d0,score
	move.w	invuln,crystals
	move.w	#1,scoredirty
	move.w	#1,huddirty
.ntd:
	endif
	ifd	DBGFR
	move.l	dbgfr,score
	move.w	#1,scoredirty
	endif
	ifd	TESTEXIT2		; 0.164 Testfassung: nach 10 s Ausgang erreicht (Musikuebergang pruefen)
	addq.w	#1,tx2cnt
	cmp.w	#500,tx2cnt
	bne.s	.ntx2
	move.w	#1,gstate
	clr.w	gtimer
	move.w	#1,exitseq
	clr.w	exitt
	ifd	CD32
	bsr	cd_fadeout
	endif
.ntx2:
	endif
	bsr	map_tick		; 0.98: Hinweispfeil (0.125: Karte entfernt)
	ifd	CD32
	bsr	cd_poll			; 0.160: CD-Musik (Spurwechsel, Stueckende, an/aus)
	endif
	bsr	pause_check		; 0.98: Pause
	bsr	esc_check		; 0.127: ESC - zurueck zum Titel?
	bsr	panel_check		; 0.96: Erklaer-Tafel
	btst	#6,CIAAPRA		; linke Maustaste 2 s halten = Ende
	bne.s	.noquit
	addq.w	#1,quitcnt
	cmp.w	#100,quitcnt
	blt	mainloop
	bra.s	quit
.noquit:
	clr.w	quitcnt
	bra	mainloop
quit:
	bsr	musirq_off		; 0.144

	; ---- System wiederherstellen ----
	move.w	#$7fff,DMACON(a6)
	move.l	oldcop,COP1LC(a6)
	move.w	d0,COPJMP1(a6)
	moveq	#0,d0			; 1.0: BEAMCON0 wie vom System (NTSC-Rechner zurueck auf 60 Hz)
	move.l	gfxbase,a0
	btst	#2,207(a0)		; gb_DisplayFlags: PAL?
	beq.s	.ntq
	moveq	#$20,d0
.ntq:	move.w	d0,$1dc(a6)
	move.w	olddma,d0
	or.w	#$8000,d0
	move.w	d0,DMACON(a6)
	move.w	oldintena,d0
	or.w	#$c000,d0
	move.w	d0,INTENA(a6)
	move.l	gfxbase,a6
	move.l	oldview,a1
	jsr	-222(a6)		; LoadView
	jsr	-270(a6)
	jsr	-270(a6)
	move.l	4.w,a6
	jsr	-138(a6)		; Permit
	ifd	CD32
	bsr	cd_close
	endif
	move.l	fcpool,d0		; 0.119: Dateivorrat zurueckgeben
	beq.s	.nfc
	move.l	d0,a1
	move.l	fcsize,d0
	jsr	-210(a6)		; FreeMem
.nfc:	move.l	gfxbase,a1
	jsr	-414(a6)		; CloseLibrary
nogfx:
	move.l	4.w,a6
	move.l	dosbase,a1
	jsr	-414(a6)
nodos:
	move.l	4.w,a6
	move.l	wbmsg,d0
	beq.s	.nwb
	jsr	-132(a6)		; Forbid (bleibt bis zum Programmende)
	move.l	d0,a1
	jsr	-378(a6)		; ReplyMsg
.nwb:	moveq	#0,d0
	rts

;-----------------------------------------------------------------------------
; Leveldatei lesen: a0 = Dateiname. Schaltet dafuer kurz das Betriebssystem ein
; (Laufwerk, Festplatte, WHDLoad-faehig ueber die DOS-Schnittstelle).
level_read:
	move.l	a0,-(sp)
	bsr	mus_quiet		; 0.94: der Musikpuffer A bekommt die Deko des Levels
	; ---- Ladebildschirm (0.84): "LEVEL n" + Name, blendet ein und nach dem Laden wieder aus ----
	moveq	#0,d0
	bsr	ld_fade			; erst schwarz
	move.w	level,d0
	cmp.w	#NLEVELS-1,d0		; 0.102: 8 Abschnitte (1-1 ... 5)
	bls.s	.lv
	moveq	#NLEVELS-1,d0
.lv:	addq.w	#6,d0			; 0.102: Texte 0-5 (LOADING, INSERT DISK 1-5 - 0.131: Diskette 5), dann je Abschnitt
	move.w	d0,ldbase
	bsr	set_loadmsg
	lea	loadcop+LC_SPR,a1
	move.l	#nullspr,d1
	moveq	#7,d0
.sp:	swap	d1
	move.w	d1,2(a1)
	swap	d1
	move.w	d1,6(a1)
	addq.l	#8,a1
	dbf	d0,.sp
	lea	CUSTOM,a6
	bsr	waitvbl
	move.l	#loadcop,COP1LC(a6)
	move.l	#loadcop,curcop		; 0.160: aktive Copperliste (CD32: cd_poll zeigt sie dem System)
	move.w	d0,COPJMP1(a6)
	move.w	#$8380,DMACON(a6)	; Copper und Bitplanes an (load_level hatte das Bild abgeschaltet)
	moveq	#1,d7			; 0.84: einblenden (ca. 0,6 s)
.fi:	bsr	waitvbl
	bsr	waitvbl
	move.w	d7,d0
	bsr	ld_fade
	addq.w	#1,d7
	cmp.w	#16,d7
	ble.s	.fi
	ifd	LOADTEST
	move.w	#150,d7
.lt:	bsr	waitvbl
	dbf	d7,.lt
	endif
	move.l	(sp)+,a0
	DBGSTOP	11
	lea	.parts(pc),a3
	lea	loadcop,a1
	bsr	file_read
	DBGSTOP	12
	lea	tiletab,a0		; 0.118: Kacheladressen umrechnen - oberes Byte = Bereich (0 fgtiles, 1 musbufA, 2 bossbuf)
	move.w	#1023,d7
.tt:	move.l	(a0),d0
	move.l	d0,d1
	rol.l	#8,d1
	and.w	#3,d1
	and.l	#$00ffffff,d0
	lsl.w	#2,d1
	add.l	.tbase(pc,d1.w),d0
	move.l	d0,(a0)+
	dbf	d7,.tt
	bra.s	.tdone
.tbase:	dc.l	fgtiles,musbufA,bossbuf,fgtiles
.tdone:
	lea	CUSTOM,a6		; 0.84: kurz stehen lassen, dann ausblenden
	moveq	#40,d7
.hold:	bsr	waitvbl
	dbf	d7,.hold
	moveq	#15,d7
.fo:	bsr	waitvbl
	bsr	waitvbl
	move.w	d7,d0
	bsr	ld_fade
	subq.w	#1,d7
	bpl.s	.fo
	rts
.parts:	dc.l	fgmap_orig,fgflags,fgtiles,bgmap,bgtiles,copper,palbuf,bossbuf,bsndbuf,atmobuf
	dc.l	musbufA			; 0.94: Stimmungs-Deko + Gefahr-/Kapsel-Stueck (Lauf-Level)
	dc.l	musbufB+RB_OFS		; 0.103: Sperren-Grafik (Lauf-Level; Flug-Level: leer)
	dc.l	colbank,tiletab		; 0.118: Kachelbanken (Bank je Spalte, Adressen je Bank)
	dc.l	0

; Datei mit gepackten Segmenten lesen: a0 = Name, a3 = Liste der Ziele (0 = Ende).
; Betriebssystem ist dabei kurz an; der Bildschirm zeigt solange die aktive Copperliste.
; a1 = Copperliste, die das Betriebssystem solange zeigen soll (LOFlist und copinit -
; ohne aktive View nimmt es copinit)
file_read:
	ifd	DBGFR			; Testfassung (0.164): wann wurde zuletzt geladen? Punkte = Bild*100 + Anzahl
	move.l	d0,-(sp)
	moveq	#0,d0
	move.w	frame,d0
	mulu.l	#100,d0
	add.w	dbgfrn,d0
	move.l	d0,dbgfr
	addq.w	#1,dbgfrn
	move.l	(sp)+,d0
	endif
	move.l	gfxbase,a4
	move.l	50(a4),oldlof
	move.l	a1,50(a4)
	move.l	a1,38(a4)
	movem.l	a0/a3,-(sp)
	bsr	os_on
	tst.w	bgmusic			; Musik soll weiterlaufen: per Bildwechsel-Interrupt weiterspielen
	beq.s	.nim
	moveq	#5,d0			; INTB_VERTB
	lea	musint,a1
	move.l	4.w,a6
	jsr	-168(a6)		; AddIntServer
.nim:	move.l	4.w,a6			; keine System-Requester ("Bitte Disk einlegen" erschiene unsichtbar)
	sub.l	a1,a1
	jsr	-294(a6)		; FindTask(0)
	move.l	d0,a0
	move.l	184(a0),oldwinptr	; pr_WindowPtr
	move.l	#-1,184(a0)
	bsr	hs_write_os		; 0.164: Bestenliste speichern, solange das System ohnehin an ist (nur beim Titelbild)
	movem.l	(sp)+,a2-a3
	tst.l	memsrc			; 0.91: Datei liegt schon im Speicher (Vorspann-Bilder vorab geladen)
	bne	.part
	bsr	fc_find			; 0.119: schon einmal geladen und im Zusatzspeicher? -> kein Laufwerk
	tst.l	d0
	beq.s	.nfh
	move.l	d0,memsrc
	move.w	#1,fcuse
	bra	.part
.nfh:
	ifd	CD32
	bsr	cd_halt			; 0.160: Laufwerk liest - die CD-Musik haelt an (cd_poll startet sie danach)
	endif
	move.l	a2,d1			; zuerst: PROGDIR:data.. (Festplatte oder die eingelegte Diskette)
	bsr	.try
	bne.s	.ok
	bsr	altname			; dann die Diskette mit Namen: LostHero: (data/) bzw. LostHero2: (data2/)
.wait:	move.l	#altbuf,d1
	bsr	.try
	bne.s	.ok
	moveq	#"0",d0			; 0.140 (Mac-App: "INSERT DISK 5" ging nicht weiter): dann jedes Laufwerk
.dfl:	move.b	d0,dfbuf+2		; DF0: bis DF3: direkt - findet die Diskette auch, wenn der Name nicht
	move.l	d0,-(sp)		; aufgeloest wird
	move.l	#dfbuf,d1
	bsr	.try
	move.l	(sp)+,d0
	tst.l	lvfh
	bne.s	.ok
	addq.b	#1,d0
	cmp.b	#"3",d0
	bls.s	.dfl
	move.w	altdisk,d0		; nicht da: "INSERT DISK n" anzeigen und warten
	cmp.w	ldmsg,d0
	beq.s	.shown
	movem.l	a2-a3,-(sp)
	bsr	set_loadmsg
	move.l	gfxbase,a0
	move.l	#loadcop,50(a0)
	move.l	#loadcop,38(a0)
	movem.l	(sp)+,a2-a3
.shown:	move.l	dosbase,a6
	moveq	#50,d1
	jsr	-198(a6)		; Delay 1 s
	bra.s	.wait
.try:	move.l	dosbase,a6
	move.l	#1005,d2		; MODE_OLDFILE
	jsr	-30(a6)			; Open
	move.l	d0,lvfh
	rts
.ok:	bsr	fc_store		; 0.119: ganze Datei in den Zusatzspeicher (wenn vorhanden und Platz)
	move.w	ldbase,d0		; Disk war gefragt: wieder "LEVEL n" zeigen
	cmp.w	ldmsg,d0
	beq.s	.part
	movem.l	a2-a3,-(sp)
	bsr	set_loadmsg
	movem.l	(sp)+,a2-a3
.part:	tst.w	rawload			; 0.91: ganze Datei gepackt in den Vorrat (a3 -> Vorratsbereiche)
	bne	.raw0
	move.l	(a3)+,d0		; Ziel
	beq	.done
	move.l	d0,-(sp)
	move.l	#lvhdr,d2		; Kopf: entpackte Laenge, gepackte Laenge
	moveq	#8,d3
	bsr.s	.read
	move.l	#loadbuf,d2
	move.l	lvhdr+4,d3
	bsr.s	.read
	move.l	(sp)+,a1
	lea	loadbuf,a0
	move.l	lvhdr,d0
	cmp.l	lvhdr+4,d0		; gleich lang gespeichert = ungepackt (Musik laesst sich nicht packen)
	bne.s	.lz
	tst.l	d0			; 0.98: leerer Teil (Fluglevel ohne Deko) - vorher lief die Schleife bis
	beq	.part			; 4 GB und zerschrieb den Speicher: Absturz beim Laden von Sky Raid
.raw:	move.b	(a0)+,(a1)+
	subq.l	#1,d0
	bne.s	.raw
	bra	.part
.lz:	move.l	a3,-(sp)
	bsr	lz_unpack
	move.l	(sp)+,a3
	bra	.part
.done:	tst.l	memsrc
	bne.s	.dmem
	move.l	dosbase,a6
	move.l	lvfh,d1
	jsr	-36(a6)			; Close
	tst.w	rawload			; Vorrat: das Laufwerk laeuft gleich weiter
	bne.s	.dmem
	moveq	#100,d1			; Laufwerk auslaufen lassen (Motor aus)
	jsr	-198(a6)
.dmem:
	tst.w	fcuse			; 0.119: aus dem Zusatzspeicher gelesen -> Zeiger wieder frei
	beq.s	.nfu
	clr.w	fcuse
	clr.l	memsrc
.nfu:	tst.w	bgmusic
	beq.s	.nim2
	moveq	#5,d0
	lea	musint,a1
	move.l	4.w,a6
	jsr	-174(a6)		; RemIntServer
.nim2:	move.l	4.w,a6
	sub.l	a1,a1
	jsr	-294(a6)		; FindTask(0): Requester wieder wie vorher
	move.l	d0,a0
	move.l	oldwinptr,184(a0)
	move.l	gfxbase,a0
	move.l	oldlof,50(a0)
	move.l	oldcop,38(a0)
	bra	os_off
.read:	tst.l	memsrc			; aus dem Speicher: d3 Bytes nach d2 kopieren
	bne.s	.rmem
	move.l	lvfh,d1
	move.l	dosbase,a6
	jmp	-42(a6)			; Read
.rmem:	move.l	memsrc,a0
	move.l	d2,a1
	move.l	d3,d0
	beq.s	.rm2
.rm1:	move.b	(a0)+,(a1)+
	subq.l	#1,d0
	bne.s	.rm1
.rm2:	move.l	a0,memsrc
	move.l	d3,d0
	rts
; Vorrat: Groesse ueber Seek bestimmen, Platz in einem der beiden Bereiche suchen, ganz einlesen
; a3 -> 4 Langworte: frei1, Ende1, frei2, Ende2. Ergebnis: rawptr, rawlen (0 = passte nicht)
.raw0:	clr.l	rawlen
	move.l	dosbase,a6
	move.l	lvfh,d1
	moveq	#0,d2
	moveq	#1,d3			; OFFSET_END
	jsr	-66(a6)			; Seek
	move.l	lvfh,d1
	moveq	#0,d2
	moveq	#-1,d3			; OFFSET_BEGINNING: liefert die alte Position = Dateilaenge
	jsr	-66(a6)
	tst.l	d0
	ble	.done
	move.l	d0,d3
	move.l	(a3),d2			; Bereich 1
	move.l	d2,d1
	add.l	d3,d1
	cmp.l	4(a3),d1
	bls.s	.rw1
	move.l	8(a3),d2		; Bereich 2
	move.l	d2,d1
	add.l	d3,d1
	cmp.l	12(a3),d1
	bhi.s	.rw3
	addq.l	#1,d1
	and.w	#$fffe,d1
	move.l	d1,8(a3)
	bra.s	.rw2
.rw3:	move.l	16(a3),d2		; 0.157: Bereich 3 (Abspann: Rest von pf1b hinter den Outtake-Bildern)
	move.l	d2,d1
	add.l	d3,d1
	cmp.l	20(a3),d1
	bhi	.done
	addq.l	#1,d1
	and.w	#$fffe,d1
	move.l	d1,16(a3)
	bra.s	.rw2
.rw1:	addq.l	#1,d1
	and.w	#$fffe,d1
	move.l	d1,(a3)
.rw2:	move.l	d2,rawptr
	move.l	d3,-(sp)
	bsr	.read
	move.l	(sp)+,d3
	cmp.l	d3,d0
	bne	.done
	move.l	d3,rawlen
	bra	.done

; ---- 0.119: Zusatzspeicher als Dateivorrat ----
; Hat der Amiga Fast-RAM (Turbokarte, Speichererweiterung), wird ein Teil davon reserviert. Jede Datei,
; die einmal von Festplatte oder Diskette geladen wurde, bleibt dort liegen: ein zweites Laden (nach
; Game Over, Weiter, Musik wieder an, Zwischensequenzen) kommt ohne Laufwerk aus. Ohne Fast-RAM
; (Standard-A1200) bleibt alles wie bisher - der Chip-Speicher wird nie angefasst.
FCMAX	equ	48			; Eintraege: Adresse, Laenge, Name (32 Bytes)
FCENT	equ	40
fc_init:
	move.l	4.w,a6
	move.l	#$20004,d1		; MEMF_FAST|MEMF_LARGEST
	jsr	-216(a6)		; AvailMem
	sub.l	#$80000,d0		; 512 KB fuer das System lassen
	cmp.l	#$100000,d0		; unter 1 MB: lohnt nicht
	blt.s	.no
	cmp.l	#$800000,d0		; mehr als 8 MB braucht das Spiel nie
	bls.s	.sz
	move.l	#$800000,d0
.sz:	move.l	d0,fcsize
	moveq	#4,d1			; MEMF_FAST
	jsr	-198(a6)		; AllocMem
	move.l	d0,fcpool
	beq.s	.no
	move.l	d0,fcfree
	add.l	fcsize,d0
	move.l	d0,fcend
.no:	rts
; a2 = Dateiname -> d0 = Daten im Vorrat oder 0 (a2/a3 bleiben)
fc_find:
	moveq	#0,d0
	tst.l	fcpool
	beq.s	.x
	tst.w	rawload
	bne.s	.x
	movem.l	d1-d2/a0-a1,-(sp)
	lea	fctab,a0
	move.w	fccnt,d2
	bra.s	.nx
.lp:	lea	8(a0),a1
	move.l	a2,-(sp)
.cmp:	move.b	(a1)+,d1
	cmp.b	(a2)+,d1
	bne.s	.ne
	tst.b	d1
	bne.s	.cmp
	move.l	(sp)+,a2
	move.l	(a0),d0			; gefunden
	bra.s	.dn
.ne:	move.l	(sp)+,a2
	lea	FCENT(a0),a0
.nx:	dbf	d2,.lp
.dn:	movem.l	(sp)+,d1-d2/a0-a1
.x:	rts
; Datei lvfh ist offen (a2 = Name): ganz in den Vorrat lesen, schliessen, memsrc darauf setzen.
; Passt sie nicht oder geht etwas schief, steht die Datei wieder am Anfang und es wird normal gelesen.
fc_store:
	tst.l	fcpool
	beq	.x
	tst.w	rawload
	bne	.x
	cmp.w	#FCMAX,fccnt
	bge	.x
	movem.l	d0-d4/a0-a2/a6,-(sp)
	move.l	a2,a0			; Name muss in 31 Zeichen passen
	moveq	#31,d1
.nl:	tst.b	(a0)+
	beq.s	.nok
	dbf	d1,.nl
	bra	.r
.nok:	move.l	dosbase,a6
	move.l	lvfh,d1
	moveq	#0,d2
	moveq	#1,d3			; OFFSET_END
	jsr	-66(a6)			; Seek
	move.l	lvfh,d1
	moveq	#0,d2
	moveq	#-1,d3			; OFFSET_BEGINNING: liefert die Dateilaenge
	jsr	-66(a6)
	move.l	d0,d4
	ble	.r
	move.l	fcfree,d2
	move.l	d2,d1
	add.l	d4,d1
	cmp.l	fcend,d1
	bhi	.r
	move.l	lvfh,d1
	move.l	d4,d3
	jsr	-42(a6)			; Read
	cmp.l	d4,d0
	beq.s	.got
	move.l	lvfh,d1			; Lesefehler: zurueck an den Anfang, normal weiter
	moveq	#0,d2
	moveq	#-1,d3
	jsr	-66(a6)
	bra.s	.r
.got:	lea	fctab,a0
	move.w	fccnt,d0
	mulu	#FCENT,d0
	add.l	d0,a0
	move.l	fcfree,(a0)+
	move.l	d4,(a0)+
	move.l	a2,a1
.cp:	move.b	(a1)+,(a0)+
	bne.s	.cp
	addq.w	#1,fccnt
	move.l	fcfree,memsrc
	move.w	#1,fcuse
	addq.l	#3,d4
	and.w	#$fffc,d4
	add.l	d4,fcfree
	move.l	lvfh,d1
	jsr	-36(a6)			; Close - ab jetzt liest file_read aus dem Speicher
.r:	movem.l	(sp)+,d0-d4/a0-a2/a6
.x:	rts

; Ersatzname: "PROGDIR:data/x" -> "LostHero:data/x", "PROGDIR:data2/x" -> "LostHero2:data2/x"
; a2 = Name. Setzt altbuf und altdisk (1 oder 2).
altname:
	move.l	a3,-(sp)
	bsr.s	.do
	move.l	(sp)+,a3
	rts
.do:	move.l	a2,a0
.c:	move.b	(a0)+,d0		; hinter den Doppelpunkt
	beq.s	.x
	cmp.b	#":",d0
	bne.s	.c
	move.w	#1,altdisk		; 0.102: "dataN/" -> Diskette N ("LostHeroN:"), N = 2..9 - waechst mit den Leveln
	lea	altbuf,a1
	lea	.v1(pc),a3
.cp0:	move.b	(a3)+,(a1)+
	bne.s	.cp0
	subq.l	#1,a1			; hinter "LostHero"
	moveq	#0,d0
	move.b	4(a0),d0
	cmp.b	#"2",d0
	blo.s	.one
	cmp.b	#"9",d0
	bhi.s	.one
	move.b	d0,(a1)+
	sub.w	#"0",d0
	move.w	d0,altdisk
.one:	move.b	#":",(a1)+
	lea	dfbuf+4,a3		; 0.140: dieselbe Datei als "DFn:dataN/x"
.cp2:	move.b	(a0),(a3)+
	move.b	(a0)+,(a1)+
	bne.s	.cp2
.x:	rts
.v1:	dc.b	"LostHero",0
	even

;-----------------------------------------------------------------------------
; 0.63: Text des Ladebildschirms waehlen: d0 = 0 "LOADING NEXT STAGE", 1..3 "INSERT DISK n"
set_loadmsg:
	move.w	d0,ldmsg
	movem.l	d1-d4/a1-a3,-(sp)	; 0.158: Texte liegen gepackt vor (ldtxt: Versatz-Tabelle + LZSS) -> ldtbuf
	lea	ldtxt,a0
	lsl.w	#2,d0
	move.l	(a0,d0.w),d0
	add.l	d0,a0
	lea	ldtbuf,a1
	move.l	#LDH*44,d0
	bsr	lz_unpack
	movem.l	(sp)+,d1-d4/a1-a3
	move.l	#ldtbuf,d0
	lea	loadcop+LC_HUDPT,a0
	swap	d0
	move.w	d0,2(a0)
	swap	d0
	move.w	d0,6(a0)
	move.l	d0,a0			; 0.157 (soleil0815: "Rand und Schatten wie HELFI.SPACE PRESENTS"): Rand berechnen
	bsr.s	ld_ring
	move.l	#ldring,d0
	lea	loadcop+LC_OUTPT,a0
	swap	d0
	move.w	d0,2(a0)
	swap	d0
	move.w	d0,6(a0)
	rts

; 0.157: Rand der Ladeschrift: Text (a0, LDH Zeilen x 44 Bytes) um 1 Pixel in alle Richtungen verbreitert -> ldring
; (zweite Bitebene; Text = Farbe 227 mit Verlauf, nur Rand = 226 dunkelbraun wie beim Vorspann)
ld_ring:
	movem.l	d0-d7/a0-a2,-(sp)
	lea	ldring,a1
	moveq	#31,d3
	move.w	#LDH-1,d7
.hy:	moveq	#0,d5			; Langwort links davor
	moveq	#10,d6
.hx:	move.l	(a0)+,d0
	move.l	d0,d1
	lsr.l	#1,d1
	or.l	d0,d1
	move.l	d0,d2
	add.l	d2,d2
	or.l	d2,d1
	move.l	d5,d2
	lsl.l	d3,d2
	or.l	d2,d1
	tst.w	d6
	beq.s	.hn
	move.l	(a0),d2
	lsr.l	d3,d2
	or.l	d2,d1
.hn:	move.l	d1,(a1)+
	move.l	d0,d5
	dbf	d6,.hx
	dbf	d7,.hy
	lea	ldring,a1		; senkrecht: Zeile darueber und darunter dazu
	lea	ldprev,a2
	moveq	#10,d6
.cz:	clr.l	(a2)+
	dbf	d6,.cz
	move.w	#LDH-1,d7
.vy:	lea	ldprev,a2
	moveq	#10,d6
.vx:	move.l	(a1),d0
	move.l	(a2),d1
	or.l	d0,d1
	tst.w	d7
	beq.s	.vn
	or.l	44(a1),d1
.vn:	move.l	d1,(a1)+
	move.l	d0,(a2)+
	dbf	d6,.vx
	dbf	d7,.vy
	movem.l	(sp)+,d0-d7/a0-a2
	rts

; 0.84: Helligkeit d0 = 0..16 des Ladetexts (Copper-Farbverlauf aus ldfade.bin)
ld_fade:
	movem.l	d0-d1/a0-a1,-(sp)
	mulu.w	#LDH*8,d0		; 0.157: je Zeile Verlauf hi/lo und Rand hi/lo
	lea	ldfade,a0
	add.l	d0,a0
	lea	loadcop+LC_GRAD,a1
	moveq	#LDH-1,d1
.l:	move.w	(a0),14(a1)		; Verlauf hi: Farbe 225 und 227
	move.w	(a0)+,18(a1)
	move.w	(a0),30(a1)		; Verlauf lo
	move.w	(a0)+,34(a1)
	move.w	(a0)+,22(a1)		; Rand hi/lo: Farbe 226
	move.w	(a0)+,38(a1)
	add.w	#44,a1
	dbf	d1,.l
	movem.l	(sp)+,d0-d1/a0-a1
	rts

gfxparts:	dc.l	bobgfx,msgs,herogfx,sfxblk	; 0.101: Klaenge in Stuecken (Ladepuffer)
	ifgt	SFXNCH-1
	dc.l	sfxblk+SFXCH
	endif
	ifgt	SFXNCH-2
	dc.l	sfxblk+2*SFXCH
	endif
	ifgt	SFXNCH-3
	dc.l	sfxblk+3*SFXCH
	endif
	dc.l	0
fn_gfx:		dc.b	"PROGDIR:data/gfx.dat",0
	even

; 0.92: Datei aus dem Speicher entpacken (Vorspann-Vorrat), ganz ohne Betriebssystem: a0 = Daten wie in der
; Datei (je Teil: entpackte Laenge, gepackte Laenge, Daten), a3 = Zielliste (0 = Ende). Waehrenddessen spielt
; ein eigener Bildwechsel-Interrupt die Musik weiter (vorher: OS an/aus -> Bildumschaltung, kleiner Haken).
mem_load:
	movem.l	d0-d7/a0-a6,-(sp)
	move.l	a0,a4
	tst.w	musirq			; 0.144: laeuft der Musik-Interrupt schon, bleibt er einfach an
	bne.s	.p
	bsr	vbl_on
.p:	move.l	(a3)+,d0
	beq.s	.d
	move.l	d0,a1
	move.l	(a4)+,d0		; entpackte Laenge
	move.l	(a4)+,d1		; gepackte Laenge
	move.l	a4,a0
	add.l	d1,a4
	cmp.l	d1,d0
	bne.s	.lz
.r:	move.b	(a0)+,(a1)+
	subq.l	#1,d0
	bne.s	.r
	bra.s	.p
.lz:	movem.l	a3-a4,-(sp)
	bsr	lz_unpack
	movem.l	(sp)+,a3-a4
	bra.s	.p
.d:	tst.w	musirq
	bne.s	.d1
	bsr	vbl_off
	moveq	#0,d0			; 0.157 (soleil0815: "Musik stolpert beim Humpel-Outtake"): der Interrupt hat die Schritte
	move.b	$bfe801,d0		; waehrend des Entpackens schon gespielt - die Hauptschleife knuepft an die CIA-Uhr
	move.w	d0,mustod		; neu an, statt sie nachzuholen (wie musirq_off)
	clr.w	muszero
.d1:	movem.l	(sp)+,d0-d7/a0-a6
	rts
vbl_on:
	movem.l	d0-d1/a0-a1/a5-a6,-(sp)
	move.l	4.w,a6			; Vektorbasis holen (movec geht nur im Supervisor-Modus)
	moveq	#0,d0
	btst	#0,297(a6)		; AttnFlags: ab 68010 gibt es VBR
	beq.s	.v0
	lea	.gv(pc),a5
	jsr	-30(a6)			; Supervisor
.v0:	move.l	d0,a0
	move.l	a0,vblbase
	move.l	$6c(a0),vblold
	lea	vbl_irq(pc),a1
	move.l	a1,$6c(a0)
	lea	CUSTOM,a6
	move.w	#$0020,INTREQ(a6)
	move.w	#$0020,INTREQ(a6)
	move.w	#$c020,INTENA(a6)	; nur Bildwechsel
	movem.l	(sp)+,d0-d1/a0-a1/a5-a6
	rts
.gv:	movec	vbr,d0
	rte
vbl_off:
	move.l	a0,-(sp)
	lea	CUSTOM,a6
	move.w	#$4020,INTENA(a6)
	move.w	#$0020,INTREQ(a6)
	move.l	vblbase,a0
	move.l	vblold,$6c(a0)
	move.l	(sp)+,a0
	rts
vbl_irq:
	movem.l	d0-d7/a0-a6,-(sp)
	lea	CUSTOM,a6
	move.w	INTREQR(a6),d0
	btst	#5,d0
	beq.s	.n
	move.w	#$0020,INTREQ(a6)
	move.w	#$0020,INTREQ(a6)
	ifd	PERF			; 0.148: Messuhr zaehlt die Bilder hier (der Interrupt loescht das VERTB-Bit)
	addq.w	#1,vcnt
	endif
	bsr	mus_tick
.n:	movem.l	(sp)+,d0-d7/a0-a6
	rte
vblbase:	dc.l	0
vblold:		dc.l	0

; LZSS entpacken: a0 = Quelle, a1 = Ziel, d0.l = entpackte Laenge (Format siehe lzss.py)
lz_unpack:
	move.l	a1,a2
	add.l	d0,a2
.ctl:	cmp.l	a2,a1
	bhs.s	.x
	move.b	(a0)+,d1
	moveq	#7,d2
.bit:	cmp.l	a2,a1
	bhs.s	.x
	add.b	d1,d1
	bcc.s	.ref
	move.b	(a0)+,(a1)+
	dbf	d2,.bit
	bra.s	.ctl
.ref:	moveq	#0,d3
	move.b	(a0)+,d3
	move.w	d3,d4
	lsr.w	#4,d4			; Laenge - 3
	and.w	#15,d3
	lsl.w	#8,d3
	move.b	(a0)+,d3		; Abstand - 1
	addq.w	#1,d3
	move.l	a1,a3
	sub.w	d3,a3
	addq.w	#2,d4
.cp:	move.b	(a3)+,(a1)+
	dbf	d4,.cp
	dbf	d2,.bit
	bra.s	.ctl
.x:	rts

; Betriebssystem kurz wieder an (zum Laden) / wieder uebernehmen
; Interrupt-Server: spielt die Musik weiter, solange das Betriebssystem laedt
musint_code:
	movem.l	d2-d7/a2-a4,-(sp)
	lea	CUSTOM,a6
	bsr	mus_tick
	movem.l	(sp)+,d2-d7/a2-a4
	lea	CUSTOM,a0
	moveq	#0,d0
	rts

os_on:
	bsr	musirq_off		; 0.144: Betriebssystem bekommt seinen Interrupt zurueck (beim Laden spielt musint_code)
	lea	CUSTOM,a6
	bsr	waitblit
	tst.w	bgmusic			; Tonkanaele weiterlaufen lassen?
	beq.s	.alloff
	move.w	#$7ff0,DMACON(a6)
	bra.s	.dm
.alloff:	move.w	#$7fff,DMACON(a6)
.dm:
	move.w	olddma,d0
	or.w	#$8380,d0		; Bitplanes und Copper an: Ladebildschirm bleibt sichtbar
	move.w	d0,DMACON(a6)
	move.w	#$7fff,INTREQ(a6)
	move.w	oldintena,d0
	or.w	#$c000,d0
	move.w	d0,INTENA(a6)
	move.l	4.w,a6
	jmp	-138(a6)		; Permit
os_off:
	move.l	4.w,a6
	jsr	-132(a6)		; Forbid
	lea	CUSTOM,a6
	move.w	#$7fff,INTENA(a6)
	move.w	#$7fff,INTREQ(a6)
	bsr	waitvbl
	tst.w	oskeepdma		; 0.164i: CD-Aufruf mitten im Spiel - Bild, Sprites und Copper bleiben an
	bne.s	.dm
	tst.w	bgmusic			; Musik: Tonkanaele nicht abschalten
	beq.s	.alloff
	move.w	#$7ff0,DMACON(a6)
	bra.s	.dm
.alloff:	move.w	#$7fff,DMACON(a6)
.dm:	move.w	#$8240,DMACON(a6)	; DMAEN + Blitter
	ifd	PERF
	move.b	#$ff,$bfd400
	move.b	#$ff,$bfd500
	move.b	#$11,$bfde00
	endif
	bra	musirq_on		; 0.144: Musik wieder ueber den Bildwechsel-Interrupt

; 0.144: Musik ueber den eigenen Bildwechsel-Interrupt an/aus (nur bei abgeschaltetem Betriebssystem)
musirq_on:
	tst.w	musirq
	bne.s	.x
	bsr	vbl_on
	move.w	#1,musirq
.x:	rts
musirq_off:
	tst.w	musirq
	beq.s	.x
	clr.w	musirq
	bsr	vbl_off
	move.l	d0,-(sp)
	moveq	#0,d0			; Hauptschleife knuepft an die CIA-Uhr an (kein Nachholen alter Schritte)
	move.b	$bfe801,d0
	move.w	d0,mustod
	move.l	(sp)+,d0
.x:	rts

;-----------------------------------------------------------------------------
	ifd	PERF
; 0.65: Zeit in Rasterzeilen: eigener Bildzaehler ueber das VERTB-Bit (Interrupts sind aus, das Bit bleibt
; stehen, bis wir es loeschen) plus Zeile aus VPOSR - der CIA-Zeitgeber war unzuverlaessig.
; Rueckgabe d1.w = -(Bild mod 64 * 313 + Zeile), wie bisher abwaerts; Differenzen < 0 um TIMEWRAP korrigieren.
TIMEWRAP equ	64*313
rdtimer:
	movem.l	d0/d2,-(sp)
	tst.w	musirq			; 0.148: laeuft der Bildwechsel-Interrupt, zaehlt er die Bilder (vbl_irq)
	beq.s	.nirq
.ri:	move.w	vcnt,d1
	move.l	VPOSR(a6),d0
	lsr.l	#8,d0
	and.w	#$1ff,d0
	cmp.w	#4,d0			; Bildanfang: Interrupt noch nicht bedient? warten
	bhs.s	.ri2
	move.w	INTREQR(a6),d2
	btst	#5,d2
	bne.s	.ri
.ri2:	cmp.w	vcnt,d1			; dazwischen umgesprungen? nochmal
	bne.s	.ri
	bra.s	.c
.nirq:	bsr.s	.vb			; erst neues Bild seit dem letzten Aufruf zaehlen ...
	move.l	VPOSR(a6),d0		; ... dann die Zeile lesen
	lsr.l	#8,d0
	and.w	#$1ff,d0
	cmp.w	#4,d0			; gerade erst umgesprungen? Bit nochmal pruefen
	bhs.s	.c0
	bsr.s	.vb
.c0:	move.w	vcnt,d1
.c:
	and.w	#63,d1			; 64 Bilder: Differenzen bleiben im Wortbereich (< 32768)
	mulu.w	#313,d1
	add.w	d0,d1
	neg.w	d1
	movem.l	(sp)+,d0/d2
	rts
.vb:	move.w	INTREQR(a6),d2
	btst	#5,d2
	beq.s	.v0
	move.w	#$0020,INTREQ(a6)
	addq.w	#1,vcnt
.v0:	rts
vcnt:	dc.w	0
	ifd	PLOST
plosta:	dc.w	0
plostb:	dc.w	0
plostbb:	dc.w	0
	endif
	endif
;-----------------------------------------------------------------------------
waitvbl:				; warte auf Rasterzeile 300
	addq.w	#1,vbtot		; 0.129: Bilder seit dem Start (Titel eingeschlossen) - Zufall fuer die Runen
.w1:	move.l	VPOSR(a6),d0
	and.l	#$1ff00,d0
	cmp.l	#300<<8,d0
	beq.s	.w1
.w2:	move.l	VPOSR(a6),d0
	and.l	#$1ff00,d0
	cmp.l	#300<<8,d0
	bne.s	.w2
	rts

;-----------------------------------------------------------------------------
; AGA-Palette: 256 Farben aus pal.bin (je hi, lo)
load_palette:
	move.l	lv_pal,a0
	moveq	#0,d7			; Bank 0..7
.bank:	move.w	d7,d0
	ror.w	#3,d0			; Bank -> Bits 13-15
	or.w	#$1020,d0		; PF2OF = 16, Rand schwarz
	move.l	a0,a1
	move.w	d0,BPLCON3(a6)
	lea	COLOR00(a6),a2
	moveq	#31,d6
.hi:	move.w	(a1),(a2)+
	addq.l	#4,a1
	dbf	d6,.hi
	or.w	#$0200,d0		; LOCT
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

;-----------------------------------------------------------------------------
; feste Zeiger: HUD-Bitplanes, leere Sprites
patch_static:
	lea	copper+COP_HUDPT,a0
	move.l	#hudgfx,d0
	moveq	#7,d7
.h:	swap	d0
	move.w	d0,2(a0)
	swap	d0
	move.w	d0,6(a0)
	add.l	#RBH,d0
	addq.l	#8,a0
	dbf	d7,.h
	lea	copper+COP_SPR+5*8,a0	; Sprites 5-7: leer
	move.l	#nullspr,d0
	moveq	#2,d7
.ns:	swap	d0
	move.w	d0,2(a0)
	swap	d0
	move.w	d0,6(a0)
	addq.l	#8,a0
	dbf	d7,.ns
	lea	copper+COP_MOD1,a0
	move.w	#MOD1,2(a0)
	move.w	#MOD2,6(a0)
	rts

;-----------------------------------------------------------------------------
init_game:
init_game_keep:
	bsr	init_world
	clr.w	bombwave
	ifd	BOSSTEST
	moveq	#0,d0
	move.w	v_ax,d0
	sub.w	#60,d0
	lsl.l	#4,d0
	move.l	d0,hx
	move.l	#((22*16-FEET-8)<<4),hy
	else
	moveq	#0,d0
	move.w	lv_startx,d0
	lsl.l	#4,d0
	move.l	d0,hx
	moveq	#0,d0
	move.w	lv_starty,d0
	lsl.l	#4,d0
	move.l	d0,hy
	ifd	WARPX			; Testfassung: Held an anderer Stelle absetzen
	move.l	#(WARPX<<4),hx
	move.l	#(WARPY<<4),hy
	endif
	endif
	tst.w	lmode
	beq.s	.nfl
	move.w	#26,heroframe
	clr.w	camx
	move.w	lv_camy,camy
	ifd	BOSSTEST
	move.w	v_ax,camx
	sub.w	#260,camx
	moveq	#0,d0
	move.w	v_ax,d0
	sub.w	#200,d0
	lsl.l	#4,d0
	move.l	d0,hx
	move.w	v_ay,camy
	moveq	#0,d0
	move.w	v_ay,d0
	add.w	#90,d0
	lsl.l	#4,d0
	move.l	d0,hy
	endif
.nfl:
	clr.w	vx
	clr.w	vy
	clr.w	facing
	clr.w	onground
	clr.w	animframe
	clr.w	animacc
	clr.w	cooldown
	clr.w	jumplatch
	move.l	hx,safex
	move.l	hy,safey
	lea	bullets,a0
	move.w	#NBUL*8/2-1,d0
.c:	clr.w	(a0)+
	dbf	d0,.c
	lea	bulsim,a0		; 0.128
	moveq	#NBUL-1,d0
.c2:	clr.b	(a0)+
	dbf	d0,.c2
	clr.w	sndstate
	clr.w	frame
	ifd	TSEQF
	move.w	#1,tseqon		; Durchspiel-Test: Eingabefolge erst im Level
	endif
	move.l	#bulbuf1,bulshown
	bsr	update_camera
	rts

;-----------------------------------------------------------------------------
; Eingabe -> inp: Bit0 links, Bit1 rechts, Bit2 hoch, Bit3 runter,
;                 Bit4 Feuer, Bit5 Springen (2. Knopf / CD32 Blau)
read_input:
	btst	#3,$bfed01		; Tastatur: Zeichen angekommen?
	beq.s	.nokey
	move.b	$bfec01,d0
	bset	#6,$bfee01		; Quittung
	not.b	d0
	ror.b	#1,d0
	move.w	d0,-(sp)
	bsr	wait2lines
	bsr	wait2lines
	move.w	(sp)+,d0
	bclr	#6,$bfee01
	ifd	TESTSEQ			; 0.164i (soleil0815: "CD32-Titel - Joystick/Tastatur fuer Faehigkeiten raus"): Bombe, Pod,
					; Kettenblitz, Dash, Haken, Schutz nur am Pad - die Tasten bleiben nur in Testfassungen
					; (Return startet dort die Eingabefolge)
	cmp.b	#$40,d0			; Leertaste gedrueckt / losgelassen: Superwaffe
	bne.s	.nsp
	move.w	#1,spacedown
.nsp:	cmp.b	#$c0,d0
	bne.s	.nsp2
	clr.w	spacedown
.nsp2:	cmp.b	#$64,d0			; linke Alt-Taste = 2. Knopf (im Flug: Pod nach vorn/hinten)
	bne.s	.na1
	move.w	#1,podkey
.na1:	cmp.b	#$e4,d0
	bne.s	.na2
	clr.w	podkey
.na2:	lea	.arck(pc),a1		; 0.89b/0.91: Kettenblitz - beide Umschalttasten, Return, X (CD32-Pad: gruen, L, R)
.na2l:	move.b	(a1)+,d2
	beq.s	.na4
	cmp.b	d2,d0
	bne.s	.na3
	move.w	#1,arckey
	bra.s	.na4
.na3:	bset	#7,d2
	cmp.b	d2,d0
	bne.s	.na2l
	clr.w	arckey
	bra.s	.na4
.arck:	dc.b	$60,$61,$44,$32,0
	even
	endif
.na4:	cmp.b	#$21,d0			; 0.118: S = Musik an/aus (Fluglevel)
	bne.s	.nms
	move.w	#1,musreq
.nms:
.na7:					; 0.95: keine Musik-Taste mehr (Lauf-Level ohne Musik)
	cmp.b	#$19,d0			; 0.98: P = Pause
	bne.s	.np1
	move.w	#1,pausedown
.np1:	cmp.b	#$99,d0
	bne.s	.np2
	clr.w	pausedown
.np2:	cmp.b	#$45,d0			; 0.127: ESC = Spiel anhalten, "zurueck zum Titel?"
	bne.s	.ne1
	move.w	#1,escdown
.ne1:	cmp.b	#$c5,d0
	bne.s	.ne2
	clr.w	escdown
.ne2:
.nokey:
	moveq	#0,d1
	move.w	JOY1DAT(a6),d0
	btst	#1,d0
	beq.s	.nr
	bset	#1,d1
.nr:	btst	#9,d0
	beq.s	.nl
	bset	#0,d1
.nl:	move.w	d0,d2
	lsr.w	#1,d2
	eor.w	d0,d2
	btst	#8,d2
	beq.s	.nu
	bset	#2,d1
.nu:	btst	#0,d2
	beq.s	.nd
	bset	#3,d1
.nd:	btst	#7,CIAAPRA
	bne.s	.nf
	bset	#4,d1
.nf:	btst	#14-8,POTINP(a6)	; 2. Feuerknopf (Pin 9)
	bne.s	.nb
	bset	#5,d1
.nb:
	; ---- CD32-Pad auslesen (9 Takte) ----
	movem.l	d1,-(sp)
	lea	CIAAPRA,a1
	bset	#7,$200(a1)		; Pin 6 als Ausgang (Takt)
	bclr	#7,(a1)
	move.w	#$6f00,POTGO(a6)	; Pin 5 low = Schiebemodus
	moveq	#0,d0
	moveq	#8,d3
.bit:	tst.b	(a1)
	tst.b	(a1)
	tst.b	(a1)
	tst.b	(a1)
	tst.b	(a1)
	tst.b	(a1)
	tst.b	(a1)
	tst.b	(a1)
	move.w	POTINP(a6),d2
	bset	#7,(a1)
	bclr	#7,(a1)
	add.w	d0,d0
	btst	#14,d2
	bne.s	.z
	addq.w	#1,d0
.z:	dbf	d3,.bit
	bclr	#7,$200(a1)
	move.w	#$ff00,POTGO(a6)
	movem.l	(sp)+,d1
	ifd	DBGPAD			; Testfassung (0.157): rohe Pad-Bits sichtbar machen
	move.w	d0,padraw
	endif
	; d0: Bit8 Blau, 7 Rot, 6 Gelb, 5 Gruen, 4 R, 3 L, 2 Play, 1-0 Kennung
	clr.w	padplay
	move.w	d0,d2			; 0.157 (soleil0815: Dauerfeuer in FS-UAE): nur ein echtes CD32-Pad zaehlt -
	and.w	#3,d2			; Kennung: 8. Takt high, 9. Takt low (hier invertiert = %01). Ein Joystick
	cmp.w	#1,d2			; liefert %00, ein verrutschtes Muster etwas anderes - dann gelten die
	beq.s	.pk1			; Pad-Bits nicht (vorher galt alles ausser $1ff als Pad)
	clr.w	padok			; 0.163 (soleil0815: "Dauerfeuer in FS-UAE, laesst sich nicht abschalten"): erst wenn
	bra	.nopad			; die Kennung zweimal hintereinander stimmt, gelten die Knoepfe des Pads
.pk1:	cmp.w	#2,padok
	bhs.s	.pk2
	addq.w	#1,padok
	cmp.w	#2,padok
	blo	.nopad
.pk2:
	move.w	#1,padseen		; 0.97: CD32-Pad erkannt
	btst	#2,d0			; Play = Pause
	beq.s	.npl
	move.w	#1,padplay
.npl:
	btst	#8,d0			; 0.97 (soleil0815): Blau (Xbox B) = Schutz; Springen mit hoch. Im Flug weiter 2. Knopf (Pod)
	beq.s	.nblue
	tst.w	lmode
	bne.s	.bl5
	bset	#10,d1
	bra.s	.nblue
.bl5:	bset	#5,d1
.nblue:	tst.w	lmode			; zu Fuss: Pin 9 des Pads ist Blau - kein Springen daraus
	bne.s	.nblu2
	btst	#8,d0
	beq.s	.nblu2
	bclr	#5,d1
.nblu2:	btst	#7,d0
	beq.s	.nred
	bset	#4,d1
.nred:	btst	#6,d0			; Gelb = Bombe
	beq.s	.ngrn
	bset	#6,d1
.ngrn:	btst	#5,d0			; Gruen = Kettenblitz (0.93: Schultertasten jetzt Dash und Haken)
	beq.s	.ngr2
	bset	#7,d1
.ngr2:	btst	#4,d0			; R = Dash
	beq.s	.ngr3
	bset	#8,d1
.ngr3:	btst	#3,d0			; L = Greifhaken
	beq.s	.nopad
	bset	#9,d1
.nopad:
	ifd	TESTSEQ			; Testfassungen: Tasten fuer Kettenblitz, Bombe, 2. Knopf
	tst.w	arckey
	beq.s	.nak
	bset	#7,d1
.nak:	tst.w	spacedown
	beq.s	.nspc
	bset	#6,d1
.nspc:	tst.w	podkey
	beq.s	.npk
	bset	#5,d1
.npk:
	endif
	tst.w	lmode			; 0.115: im Flug ist der 2. Knopf der Superstrahl (keine Bombe)
	bne.s	.nbmb
	move.w	d1,d0			; runter + 2. Knopf = Bombe
	and.w	#%101000,d0
	cmp.w	#%101000,d0
	bne.s	.nbmb
	bclr	#5,d1
	bset	#6,d1
.nbmb:
	ifd	DEMO
	ifd	FLYBT			; 0.114 Test: Flug-Boss von links, feuern, auf und ab
	tst.w	lmode
	beq.s	.nfb
	moveq	#1,d1
	move.w	frame,d2
	btst	#3,d2			; Feuer tippen (Dauerfeuer laedt sonst nur den Strahl)
	bne.s	.fbf
	moveq	#16+1,d1
.fbf:	and.w	#127,d2
	cmp.w	#64,d2
	blt.s	.fbu
	bset	#3,d1
	bra	.dt2b
.fbu:	bset	#2,d1
	bra	.dt2b
.nfb:
	endif
	ifnd	BOSSTEST
	tst.w	lmode
	beq.s	.brun
	moveq	#16,d1			; Flug-Testlauf: feuern, auf und ab
	ifd	TESTBEAM		; 0.115 Test: alle 512 Bilder B (Superstrahl), alle 1024 X (Pod wechselt)
	move.w	frame,d2
	and.w	#511,d2
	cmp.w	#8,d2
	bhi.s	.tb0
	bset	#5,d1
.tb0:	move.w	frame,d2
	and.w	#1023,d2
	cmp.w	#300,d2
	bne.s	.tb1
	bset	#7,d1
.tb1:
	endif
	move.w	frame,d2
	and.w	#255,d2
	cmp.w	#70,d2
	blt.s	.bu
	cmp.w	#128,d2
	blt	.dt2b
	cmp.w	#198,d2
	bge	.dt2b
	bset	#3,d1
	bra	.dt2b
.bu:	bset	#2,d1
	bra	.dt2b
.brun:	move.l	hx,d2			; Testlauf: nach rechts, feuern, regelmaessig springen
	asr.l	#4,d2
	cmp.w	botx,d2
	bne.s	.bmv
	addq.w	#1,botstuck
	cmp.w	#70,botstuck
	blt.s	.bk
	move.w	#50,botrev		; haengt: kurz umdrehen
	clr.w	botstuck
	bra.s	.bk
.bmv:	move.w	d2,botx
	clr.w	botstuck
.bk:	moveq	#2+16,d1
	tst.w	botrev
	beq.s	.bj
	subq.w	#1,botrev
	moveq	#1+16,d1
.bj:	move.w	frame,d2
	and.w	#127,d2			; 0.89b: Testlauf loest ab und zu den Kettenblitz aus
	ifd	TESTARC
	and.w	#15,d2
	endif
	cmp.w	#100&127,d2
	ifd	TESTARC
	cmp.w	#4,d2
	endif
	bne.s	.bj2
	bset	#7,d1
.bj2:
	ifd	TESTMV			; 0.93: Testlauf drueckt Dash, Haken und Schutz
	move.w	frame,d2
	and.w	#63,d2
	cmp.w	#10,d2
	bne.s	.tm1
	bset	#8,d1
.tm1:	move.w	frame,d2
	and.w	#127,d2
	cmp.w	#40,d2
	bne.s	.tm2
	bset	#9,d1
.tm2:	move.w	frame,d2
	and.w	#255,d2
	cmp.w	#100,d2
	bne.s	.tm3
	bset	#10,d1
.tm3:
	endif
	ifd	TESTBALL		; 0.93: zweimal kurz runter, dann rollen
	move.w	frame,d2
	and.w	#255,d2
	cmp.w	#20,d2
	beq.s	.tb1
	cmp.w	#26,d2
	bne.s	.tb2
.tb1:	bset	#3,d1
.tb2:	cmp.w	#200,d2
	bne.s	.tb3
	bset	#2,d1
.tb3:	and.w	#~$20,d1
	endif
	move.w	frame,d2
	and.w	#63,d2
	cmp.w	#22,d2
	bge	.dt2b
	bset	#5,d1
	bra	.dt2b
	endif
	ifd	BOSSTEST
	lea	bosstab,a0
	else
	lea	demotab,a0
	endif
	move.w	frame,d2
.dt:	cmp.w	(a0),d2
	blt.s	.dt2
	addq.l	#4,a0
	tst.w	(a0)
	bpl.s	.dt
	clr.w	frame			; Schleife
	move.l	-4(a0),d1
	bra.s	.dt2b
.dt2:	move.w	2(a0),d1
.dt2b:
	endif
	ifd	TESTSEQ			; 0.93: feste Eingabefolge (Tabelle: Bild, Bits) - Faehigkeiten pruefen
	ifd	TSEQF
	tst.w	tseqon
	beq	.tsq3
	cmp.w	#2,tseqon		; scharf: der Ablauf startet mit dem Kettenblitz (Return), damit die Fotos passen
	beq.s	.tsq4
	btst	#7,d1
	beq	.tsq3
	move.w	#2,tseqon
	clr.w	tseqf
.tsq4:	addq.w	#1,tseqf
	lea	testseq(pc),a0
	move.w	tseqf,d2
	else
	lea	testseq(pc),a0
	move.w	frame,d2
	endif
	moveq	#0,d1
.tsq:	cmp.w	(a0),d2
	blt.s	.tsq2
	move.w	2(a0),d1
	addq.l	#4,a0
	tst.w	(a0)
	bpl.s	.tsq
.tsq2:
.tsq3:
	endif
	tst.w	pausedown		; 0.98: Pause (Bit 12) - P oder Play kurz
	beq.s	.pk0
	bset	#12,d1
.pk0:	tst.w	padplay			; Play = Pause (0.125: die Karte gibt es nicht mehr)
	beq.s	.pk3
	bset	#12,d1
.pk3:
	ifd	NOFIRE			; Testfassung: nie schiessen (Helfer im Bosskampf beobachten)
	bclr	#4,d1
	endif
	move.w	d1,rawinp
	ifd	DBGPAD			; Punktestand = rohe Pad-Bits*1000 + Eingabe (Bits 0-9)
	moveq	#0,d2
	move.w	padraw,d2
	mulu.w	#1000,d2
	moveq	#0,d0
	move.w	d1,d0
	and.w	#$3ff,d0
	add.l	d0,d2
	move.l	d2,score
	move.w	#1,scoredirty
	endif
	tst.w	gstate
	beq.s	.inok
	moveq	#0,d1
.inok:	tst.w	exitseq			; 0.103: Abgang in den Aufzug - der Held geht von selbst
	beq.s	.ino2
	moveq	#2,d1			; rechts
	cmp.w	#1,exitseq
	beq.s	.ino2
	moveq	#0,d1
.ino2:	tst.w	looktm			; 0.128: Kamera zeigt, was sich geoeffnet hat - der Held wartet
	beq.s	.ino3
	moveq	#0,d1
.ino3:	move.w	d1,inp
	rts

	ifd	TESTSEQ
	ifd	TSEQF			; 0.138: Durchspiel-Test - Eingabefolge aus tseq.i (Bild, Bits)
testseq: include "tseq.i"
	endif
	ifd	TESTHOOK		; Haken: werfen, einziehen, nach rechts schwingen, abspringen, Doppelsprung
testseq: dc.w	0,0, 60,$200, 62,0, 140,$20, 170,0, $7fff,0
	endif
	ifd	TESTSJ			; Supersprung: springen, am Scheitel nochmal
testseq: dc.w	0,0, 60,$20, 82,0, 84,$20, 110,0, $7fff,0
	endif
	ifd	TESTDASHL		; 0.101: nach links in die Membran dashen (Durchbruch)
testseq: dc.w	0,0, 30,$01, 50,$101, 54,$01, 90,0, $7fff,0
	endif
	ifd	TESTARC2		; 0.101: in den Hinterhalt laufen, dann Kettenblitz (Leistungsprobe)
testseq: dc.w	0,0, 900,$02, 960,0, 1000,$80, 1004,0, 1060,$80, 1064,0, 1120,$80, 1124,0, 1180,$80, 1184,0, 1240,$80, 1244,0, 1300,$80, 1304,0, $7fff,0
	endif
	ifd	TESTSHR			; 0.101: nach rechts schiessen (Geheimwand)
testseq: dc.w	0,0, 40,$12, 46,$02, 54,$12, 60,$02, 68,$12, 74,$02, 82,$12, 88,$02, 96,$12, 102,$02, 110,$12, 116,$02, 124,$12, 130,$02, 138,$12, 144,$02, 152,$12, 158,$02, 166,$12, 172,$02, 180,$12, 186,$02, 194,$12, 200,$02, $7fff,0
	endif
	ifd	TESTSHL			; 0.100: nach links schiessen (Geheimwand: Risse, Broeckeln, nach 4 Treffern offen)
testseq: dc.w	0,0, 40,$11, 46,$01, 54,$11, 60,$01, 68,$11, 74,$01, 82,$11, 88,$01, 96,$11, 102,$01, 110,$11, 116,$01, 124,$11, 130,$01, 138,$11, 144,$01, 152,$11, 158,$01, 166,$11, 172,$01, 180,$11, 186,$01, 194,$11, 200,$01, $7fff,0
	endif
	ifd	TESTRUN			; 0.95: nur nach rechts laufen und schiessen (Kettenblitz darf NICHT ausloesen)
testseq: dc.w	0,0, 40,$12, $7fff,0
	endif
	ifd	TESTDASH		; 0.96: nach rechts laufen, Dash in die Membran
testseq: dc.w	0,0, 30,$02, 60,$102, 64,$02, 120,$102, 124,$02, 200,0, $7fff,0
	endif
	ifd	TESTFLY			; 0.98: Fluglevel-Boss - auf und ab, laden und loslassen
testseq:
	dc.w	0,20,30,4,36,16,66,0,72,24,102,8,108,16,138,0
	dc.w	144,20,174,4,180,16,210,0,216,24,246,8,252,16,282,0
	dc.w	288,20,318,4,324,16,354,0,360,24,390,8,396,16,426,0
	dc.w	432,20,462,4,468,16,498,0,504,24,534,8,540,16,570,0
	dc.w	576,20,606,4,612,16,642,0,648,24,678,8,684,16,714,0
	dc.w	720,20,750,4,756,16,786,0,792,24,822,8,828,16,858,0
	dc.w	864,20,894,4,900,16,930,0,936,24,966,8,972,16,1002,0
	dc.w	1008,20,1038,4,1044,16,1074,0,1080,24,1110,8,1116,16,1146,0
	dc.w	1152,20,1182,4,1188,16,1218,0,1224,24,1254,8,1260,16,1290,0
	dc.w	1296,20,1326,4,1332,16,1362,0,1368,24,1398,8,1404,16,1434,0
	dc.w	1440,20,1470,4,1476,16,1506,0,1512,24,1542,8,1548,16,1578,0
	dc.w	1584,20,1614,4,1620,16,1650,0,1656,24,1686,8,1692,16,1722,0
	dc.w	1728,20,1758,4,1764,16,1794,0,1800,24,1830,8,1836,16,1866,0
	dc.w	1872,20,1902,4,1908,16,1938,0,1944,24,1974,8,1980,16,2010,0
	dc.w	2016,20,2046,4,2052,16,2082,0,2088,24,2118,8,2124,16,2154,0
	dc.w	2160,20,2190,4,2196,16,2226,0,2232,24,2262,8,2268,16,2298,0
	dc.w	2304,20,2334,4,2340,16,2370,0,2376,24,2406,8,2412,16,2442,0
	dc.w	2448,20,2478,4,2484,16,2514,0,2520,24,2550,8,2556,16,2586,0
	dc.w	2592,20,2622,4,2628,16,2658,0,2664,24,2694,8,2700,16,2730,0
	dc.w	2736,20,2766,4,2772,16,2802,0,2808,24,2838,8,2844,16,2874,0
	dc.w	2880,20,2910,4,2916,16,2946,0,2952,24,2982,8,2988,16,3018,0
	dc.w	3024,20,3054,4,3060,16,3090,0,3096,24,3126,8,3132,16,3162,0
	dc.w	3168,20,3198,4,3204,16,3234,0,3240,24,3270,8,3276,16,3306,0
	dc.w	3312,20,3342,4,3348,16,3378,0,3384,24,3414,8,3420,16,3450,0
	dc.w	3456,20,3486,4,3492,16,3522,0,3528,24,3558,8,3564,16,3594,0
	dc.w	3600,20,3630,4,3636,16,3666,0,3672,24,3702,8,3708,16,3738,0
	dc.w	3744,20,3774,4,3780,16,3810,0,3816,24,3846,8,3852,16,3882,0
	dc.w	3888,20,3918,4,3924,16,3954,0,3960,24,3990,8,3996,16,4026,0
	dc.w	4032,20,4062,4,4068,16,4098,0,4104,24,4134,8,4140,16,4170,0
	dc.w	4176,20,4206,4,4212,16,4242,0,4248,24,4278,8,4284,16,4314,0
	dc.w	4320,20,4350,4,4356,16,4386,0,4392,24,4422,8,4428,16,4458,0
	dc.w	4464,20,4494,4,4500,16,4530,0,4536,24,4566,8,4572,16,4602,0
	dc.w	4608,20,4638,4,4644,16,4674,0,4680,24,4710,8,4716,16,4746,0
	dc.w	4752,20,4782,4,4788,16,4818,0,4824,24,4854,8,4860,16,4890,0
	dc.w	4896,20,4926,4,4932,16,4962,0,4968,24,4998,8,5004,16,5034,0
	dc.w	5040,20,5070,4,5076,16,5106,0,5112,24,5142,8,5148,16,5178,0
	dc.w	5184,20,5214,4,5220,16,5250,0,5256,24,5286,8,5292,16,5322,0
	dc.w	5328,20,5358,4,5364,16,5394,0,5400,24,5430,8,5436,16,5466,0
	dc.w	5472,20,5502,4,5508,16,5538,0,5544,24,5574,8,5580,16,5610,0
	dc.w	5616,20,5646,4,5652,16,5682,0,5688,24,5718,8,5724,16,5754,0
	dc.w	5760,20,5790,4,5796,16,5826,0,5832,24,5862,8,5868,16,5898,0
	dc.w	5904,20,5934,4,5940,16,5970,0,5976,24,6006,8,6012,16,6042,0
	dc.w	32767,0
	endif
	ifd	TESTTEAR		; 0.98: stehen, dann ein Stueck laufen und in die Membran dashen
testseq: dc.w	0,0, 500,$02, 520,$102, 524,$02, 560,0, $7fff,0
	endif
	ifd	TESTROLL		; 0.96: zweimal runter, nach rechts durch den Tunnel rollen
testseq: dc.w	0,0, 40,8, 43,0, 46,8, 49,0, 60,2, 400,0, $7fff,0
	endif
	ifd	TESTWALK		; 0.99: nach rechts laufen (Karte, Labortuer)
testseq: dc.w	0,0, 600,$12, $7fff,0	; 0.100: erst nach 12 s los (Leistungsfenster ohne Ladebild)
	endif
	ifd	TESTFIRE		; 0.106: stehen und nach rechts feuern (Panzer, Raserei)
testseq: dc.w	0,0, 60,$10, $7fff,0
	endif
	ifd	TESTCAB			; 0.112: stehen, Stromkasten zerschiessen, dann ins Becken laufen (Belohnung)
testseq: dc.w	0,0, 300,$10, 306,0, 316,$10, 322,0, 332,$10, 338,0, 348,$10, 354,0, 364,$10, 370,0, 380,$10, 386,0, 500,$02, 600,0, $7fff,0
	endif
	ifd	TESTBSQ			; 0.129: nach rechts laufen und schiessen, Bomben zuenden (Gegner-Reste pruefen)
testseq: dc.w	0,$00, 40,$02, 48,$12, 56,$02, 64,$12, 72,$02, 80,$12, 88,$02, 96,$12, 104,$02, 112,$12, 120,$02, 128,$12, 136,$02, 144,$12, 152,$02, 160,$12, 168,$02, 176,$12, 184,$02, 192,$12, 200,$42, 208,$12, 216,$02, 224,$12, 232,$02, 240,$12, 248,$02, 256,$12, 264,$02, 272,$12, 280,$02, 288,$12, 296,$02, 304,$12, 312,$02, 320,$12, 328,$02, 336,$12, 344,$02, 352,$12, 360,$02, 368,$12, 376,$02, 384,$12, 392,$02, 400,$52, 408,$02, 416,$12, 424,$02, 432,$12, 440,$02, 448,$12, 456,$02, 464,$12, 472,$02, 480,$12, 488,$02, 496,$12, 504,$02, 512,$12, 520,$02, 528,$12, 536,$02, 544,$12, 552,$02, 560,$12, 568,$02, 576,$12, 584,$02, 592,$12, 600,$02, 608,$12, 616,$02, 624,$12, 632,$02, 640,$12, 648,$02, 656,$12, 664,$02, 672,$12, 680,$02, 688,$12, 696,$02, 704,$12, 712,$02, 720,$12, 728,$02, 736,$12, 744,$02, 752,$12, 760,$02, 768,$12, 776,$02, 784,$12, 792,$02, 800,$52, 808,$02, 816,$12, 824,$02, 832,$12, 840,$02, 848,$12, 856,$02, 864,$12, 872,$02, 880,$12, 888,$02, 896,$12, 904,$02, 912,$12, 920,$02, 928,$12, 936,$02, 944,$12, 952,$02, 960,$12, 968,$02, 976,$12, 984,$02, 992,$12, 1000,$01, 1008,$11, 1016,$01, 1024,$11, 1032,$01, 1040,$11, 1048,$01, 1056,$11, 1064,$01, 1072,$11, 1080,$01, 1088,$11, 1096,$01, 1104,$12, 1112,$02, 1120,$12, 1128,$02, 1136,$12, 1144,$02, 1152,$12, 1160,$02, 1168,$12, 1176,$02, 1184,$12, 1192,$02, 1200,$12, 1208,$02, 1216,$12, 1224,$02, 1232,$12, 1240,$02, 1248,$12, 1256,$02, 1264,$12, 1272,$02, 1280,$12, 1288,$02, 1296,$12, 1304,$42, 1312,$12, 1320,$02, 1328,$12, 1336,$02, 1344,$12, 1352,$02, 1360,$12, 1368,$02, 1376,$12, 1384,$02, 1392,$12, 1400,$02, 1408,$12, 1416,$02, 1424,$12, 1432,$02, 1440,$12, 1448,$02, 1456,$12, 1464,$02, 1472,$12, 1480,$02, 1488,$12, 1496,$02, 1504,$12, 1512,$02, 1520,$12, 1528,$02, 1536,$12, 1544,$02, 1552,$12, 1560,$02, 1568,$12, 1576,$02, 1584,$12, 1592,$02, $7fff,0
	endif
	ifd	TESTIDLE		; 0.94: stehen bleiben (Deko pruefen)
testseq: dc.w	0,0, $7fff,0
	endif
	ifd	TESTBALL2		; Kugel: zweimal runter, nach links in den Tunnel rollen
testseq: dc.w	0,0, 60,8, 63,0, 66,8, 69,0, 80,1, 300,4, 304,0, $7fff,0
	endif
	endif
;-----------------------------------------------------------------------------
; (Kollision: siehe tilemap.s - solid, landable, tileflags)

; Fuss pruefen: d0 = x, d1 = Fusszeile -> Z=0 wenn Landung
footcheck:
	bsr	landable
	beq.s	.no
	btst	#0,d3			; fester Boden
	bne.s	.yes
	move.l	hy,d2			; Einweg: nur von oben
	asr.l	#4,d2
	add.w	#FEET,d2
	move.w	d1,d3
	and.w	#$fff0,d3
	cmp.w	d3,d2
	bgt.s	.no
.yes:	moveq	#1,d2
	rts
.no:	moveq	#0,d2
	rts

;-----------------------------------------------------------------------------
update_hero:
	tst.w	lmode
	bne	fly_hero
	move.w	inp,d7
	bsr	mv_pre			; 0.93: Faehigkeiten (Dash, Greifhaken: Bewegung dort schon erledigt -> d0 != 0)
	tst.w	d0
	bne	.alive
	and.w	mvmask,d7		; in der Kugel: nicht springen, nicht ducken
	; ---- Ducken: am Boden + runter, ohne Sprung ----
	clr.w	ducking
	tst.w	onground
	beq.s	.nduck
	btst	#3,d7
	beq.s	.nduck
	move.w	d7,d0
	and.w	#%100100,d0
	bne.s	.nduck
	move.w	#1,ducking
	btst	#0,d7			; Drehen in der Hocke erlaubt
	beq.s	.dk1
	move.w	#1,facing
.dk1:	btst	#1,d7
	beq.s	.dk2
	clr.w	facing
.dk2:	and.w	#$fffc,d7		; nicht laufen
.nduck:
	; ---- horizontal ----
	move.w	vx,d0
	btst	#0,d7
	beq.s	.noL
	sub.w	#ACC,d0
	cmp.w	#-MAXV,d0
	bge.s	.l1
	move.w	#-MAXV,d0
.l1:	move.w	#1,facing
	bra.s	.hdone
.noL:	btst	#1,d7
	beq.s	.noR
	add.w	#ACC,d0
	cmp.w	#MAXV,d0
	ble.s	.r1
	move.w	#MAXV,d0
.r1:	clr.w	facing
	bra.s	.hdone
.noR:	tst.w	d0			; Reibung
	beq.s	.hdone
	bmi.s	.fneg
	sub.w	#FRIC,d0
	bpl.s	.hdone
	moveq	#0,d0
	bra.s	.hdone
.fneg:	add.w	#FRIC,d0
	bmi.s	.hdone
	moveq	#0,d0
.hdone:	move.w	d0,vx
	beq	.hmoved
	move.l	hx,d4
	ext.l	d0
	add.l	d0,d4			; neues x
	move.l	d4,d5
	asr.l	#4,d5			; Pixel
	tst.w	vx
	bmi.s	.left
	add.w	#HB_R,d5
	bra.s	.chk
.left:	add.w	#HB_L,d5
.chk:	move.l	hy,d6
	asr.l	#4,d6
	add.w	#FEET-2,d6
	move.w	d5,d0
	move.w	d6,d1
	bsr	solid
	bne.s	.block
	move.w	d5,d0
	move.w	d6,d1
	sub.w	#13,d1
	bsr	solid
	bne.s	.block
	move.w	d5,d0
	move.w	d6,d1
	sub.w	#26,d1
	bsr	solid
	bne.s	.block
	tst.w	ball			; 0.93: die Kugel ist nur 30 Pixel hoch
	bne.s	.lowb
	move.w	d5,d0
	move.w	d6,d1
	sub.w	#38,d1
	bsr	solid
	bne.s	.block
.lowb:	tst.w	camlock
	beq.s	.nolock
	move.l	d4,d0
	asr.l	#4,d0
	sub.w	v_ax,d0
	cmp.w	#-10,d0
	blt.s	.block
.nolock:
	move.l	d4,hx
	bra.s	.hmoved
.block:	clr.w	vx
.hmoved:
	; ---- Springen ----
	move.w	d7,d0
	and.w	#%100100,d0		; hoch oder Sprungknopf
	beq.s	.nojump
	tst.w	jumplatch
	bne.s	.jdone
	move.w	#1,jumplatch
	tst.w	onground
	beq.s	.air
	move.w	#JUMPV,vy
	move.w	#1,sndjump
	clr.w	onground
	bra.s	.jdone
.air:	tst.w	updr			; 0.151 (soleil0815: "ich kann nicht aus dem Luftstrahl springen"): im Aufwind ein
	beq.s	.air2			; voller Absprung wie vom Boden - danach ist der Doppelsprung wieder frei
	move.w	#JUMPV,vy
	move.w	#1,sndjump
	move.w	#1,dbljump
	bra.s	.jdone
.air2:	tst.w	dbljump			; Doppelsprung in der Luft
	beq.s	.jdone
	clr.w	dbljump
	move.w	#1,sndjump
	move.w	#JUMPV2,vy
	btst	#0,abil+1		; 0.93: Supersprung-Kapsel: zweiter Sprung hoeher
	beq.s	.jdone
	move.w	#JUMPV3,vy
	bra.s	.jdone
.nojump:
	clr.w	jumplatch
	tst.w	updr			; 0.131: im Aufwind kein "kurzer Sprung" (er bremste den Auftrieb)
	bne.s	.jdone
	cmp.w	#CUTW,vy		; kurzer Sprung nur bei ganz frueh losgelassen (Antippen) - 0.135 (soleil0815: "der
	bge.s	.jdone			; Doppelsprung mit dem Digitalpad"): wer zum Doppelsprung kurz loslaesst, behaelt
	move.w	#CUTV,vy		; die volle Hoehe des ersten Sprungs
.jdone:
	; ---- vertikal ----
	move.w	vy,d0
	add.w	#GRAV,d0
	cmp.w	#MAXFALL,d0
	ble.s	.v1
	move.w	#MAXFALL,d0
.v1:	move.w	d0,vy
	move.l	hy,d4
	ext.l	d0
	add.l	d0,d4
	move.l	d4,d6
	asr.l	#4,d6			; neue Oberkante (Pixel)
	tst.w	vy
	bmi.s	.up
	; fallen: Fuesse pruefen
	move.w	d6,d1
	add.w	#FEET,d1
	move.l	hx,d5
	asr.l	#4,d5
	move.w	d5,d0
	add.w	#HB_L+2,d0
	bsr	footcheck
	bne.s	.land
	move.w	d5,d0
	add.w	#HB_R-2,d0
	bsr	footcheck
	bne.s	.land
	clr.w	onground
	move.l	d4,hy
	bra.s	.vdone
.land:	and.w	#$fff0,d1		; auf Kacheloberkante setzen
	sub.w	#FEET,d1
	ext.l	d1
	asl.l	#4,d1
	move.l	d1,hy
	cmp.w	#30,vy			; hoerbar landen (nur nach einem echten Fall)
	blt.s	.soft
	move.w	#2,sndjump
.soft:	clr.w	vy
	move.w	#1,onground
	move.w	#1,dbljump
	move.l	hx,safex		; sicherer Punkt
	move.l	hy,safey
	bra.s	.vdone
.up:	move.w	d6,d1			; Kopf: links und rechts pruefen
	addq.w	#6,d1
	move.l	hx,d5
	asr.l	#4,d5
	move.w	d5,d0
	add.w	#HB_L+1,d0
	bsr	solid
	bne.s	.bonk
	move.w	d6,d1
	addq.w	#6,d1
	move.w	d5,d0
	add.w	#HB_R-1,d0
	bsr	solid
	beq.s	.upok
.bonk:	clr.w	vy
	bra.s	.vdone
.upok:	move.l	d4,hy
.vdone:
	; ---- in Grube gefallen? ----
	move.l	hy,d0
	asr.l	#4,d0
	sub.w	v_lh,d0
	cmp.w	#8,d0
	blt.s	.alive
	move.w	#90,invuln
	subq.w	#4,energy
	move.w	#1,huddirty
	tst.w	energy
	bgt.s	.pitok
	movem.l	d7,-(sp)
	bsr	lose_life
	movem.l	(sp)+,d7
	bra.s	.alive
.pitok:	move.l	safex,hx
	move.l	safey,hy
	clr.w	vy
	clr.w	vx
.alive:
	; ---- Animation ----
	tst.w	onground
	bne.s	.ground
	moveq	#10,d0			; Sprungbild
	bra.s	.setf
.ground:
	moveq	#12,d0			; Hocke
	tst.w	ducking
	bne.s	.setf
	move.w	vx,d1
	bpl.s	.ab
	neg.w	d1
.ab:	cmp.w	#6,d1
	bgt.s	.run
	moveq	#11,d0			; Stehen
	tst.w	aimt			; 0.134 (soleil0815: "im Stehen schiesst er aus der Huefte"): beim Schiessen
	beq.s	.setf			; legt er das Gewehr an (Bild 8) und haelt es noch einen Moment oben
	moveq	#8,d0
	bra.s	.setf
.run:	add.w	animacc,d1
.st:	cmp.w	#75,d1			; 0.77: 8 Bilder je Doppelschritt (soleil0815s Lauf-Blatt), gleiches Tempo
	blt.s	.st2
	sub.w	#75,d1
	move.w	animframe,d0
	addq.w	#1,d0
	cmp.w	#8,d0			; 0.77: Lauf mit 8 Bildern (Bilder 0-7, 8/9 frei)
	blt.s	.st1
	moveq	#0,d0
.st1:	move.w	d0,animframe
	bra.s	.st
.st2:	move.w	d1,animacc
	move.w	animframe,d0
.setf:	tst.w	facing
	beq.s	.fr
	add.w	#13,d0
.fr:	move.w	d0,heroframe
	bsr	mv_anim			; 0.93: Bilder fuer Salto, Dash, Kugel, Haken
	tst.w	ball			; in der Kugel wird nicht geschossen
	bne	.noshot
	; ---- Schiessen ----
	tst.w	aimt
	beq.s	.am0
	subq.w	#1,aimt
.am0:	bsr	tal_wantuse		; 0.141: Feuer am Schalter benutzt nur (auch ohne Zielen)
	bne	.noshot
	btst	#4,d7
	beq.s	.am1
	bsr	tal_noweap
	bne.s	.am1
	move.w	#20,aimt
.am1:	tst.w	cooldown
	beq.s	.cd0
	subq.w	#1,cooldown
	rts
.cd0:	btst	#4,d7
	beq.s	.noshot
	bsr	tal_noweap		; 0.125: im Tal keine Waffe (bis die Kiste offen ist)
	bne.s	.noshot
	moveq	#7,d0
	cmp.w	#3,weaplvl
	blt.s	.cdn
	moveq	#FIRE3,d0
.cdn:	move.w	d0,cooldown
	bsr	fire_weapon
.noshot:
	rts

;-----------------------------------------------------------------------------
; Fluglevel: Gleiter frei in 8 Richtungen, der Bildausschnitt nimmt ihn mit
fly_hero:
	move.w	inp,d7
	clr.w	ducking
	clr.w	facing
	clr.w	onground
	clr.w	vx
	clr.w	vy
	moveq	#0,d0
	btst	#0,d7
	beq.s	.nl
	moveq	#-40,d0
.nl:	btst	#1,d7
	beq.s	.nr
	moveq	#40,d0
.nr:	moveq	#0,d1
	btst	#2,d7
	beq.s	.nu
	moveq	#-40,d1
.nu:	btst	#3,d7
	beq.s	.nd
	moveq	#40,d1
.nd:	move.l	d1,-(sp)
	move.l	d0,-(sp)
	bsr	fly_solid		; steckt er schon im Fels (vom Bildrand hineingeschoben)? dann frei bewegen
	sne	d4
	move.l	(sp),d0
	add.l	d0,hx
	tst.b	d4
	bne.s	.xok
	bsr	fly_solid
	beq.s	.xok
	tst.w	invuln			; Wand beruehrt: Absturz - nur waehrend der Schonzeit wird gebremst
	beq	.hitx
	move.l	(sp),d0
	sub.l	d0,hx
.xok:	addq.l	#4,sp
	move.l	(sp),d1
	add.l	d1,hy
	tst.b	d4
	bne.s	.yok
	bsr	fly_solid
	beq.s	.yok
	tst.w	invuln
	beq	.hity
	move.l	(sp),d1
	sub.l	d1,hy
.yok:	addq.l	#4,sp
	move.w	camx,d2			; im Bild halten
	subq.w	#8,d2
	ext.l	d2
	asl.l	#4,d2
	cmp.l	hx,d2
	ble.s	.c1
	move.l	d2,hx
.c1:	add.l	#(280<<4),d2
	cmp.l	hx,d2
	bge.s	.c2
	move.l	d2,hx
.c2:	move.w	camy,d2
	subq.w	#6,d2
	ext.l	d2
	asl.l	#4,d2
	cmp.l	hy,d2
	ble.s	.c3
	move.l	d2,hy
.c3:	add.l	#((GH-36)<<4),d2
	cmp.l	hy,d2
	bge.s	.c4
	move.l	d2,hy
.c4:	bsr	fly_solid		; vom Bildrand in den Fels gedrueckt?
	beq.s	.ok
	tst.w	invuln
	bne.s	.ok
.crash:	tst.w	gstate			; Gleiter zerschellt an der Wand
	bne.s	.ok
	bsr	lose_life
	bra.s	.ok
.hitx:	addq.l	#8,sp
	bra.s	.crash
.hity:	addq.l	#4,sp
	bra.s	.crash
.ok:	move.w	camx,d0			; Wiedereinstieg nach Treffer
	add.w	#40,d0
	ext.l	d0
	asl.l	#4,d0
	move.l	d0,safex
	move.w	camy,d0
	add.w	#90,d0
	ext.l	d0
	asl.l	#4,d0
	move.l	d0,safey
	moveq	#26,d0			; Bild: Flamme flackert, Neigung
	move.w	frame,d1
	btst	#2,d1
	beq.s	.f1
	moveq	#27,d0
.f1:	btst	#2,d7
	beq.s	.f2
	moveq	#28,d0
.f2:	btst	#3,d7
	beq.s	.f3
	moveq	#29,d0
.f3:	move.w	d0,heroframe
	ifd	CHGTEST			; Testlauf: B halten (laden), alle 128 Bilder kurz loslassen (Strahl)
	bset	#5,d7
	move.w	frame,d0
	and.w	#127,d0
	bne.s	.ct1
	bclr	#5,d7
.ct1:
	endif
	btst	#7,d7			; 0.115: Pod nach vorn/hinten jetzt auf X (Pad gruen) bzw. Umschalt/Return/X -
	beq.s	.pk0			; B (2. Knopf, linke Alt-Taste) ist der Superstrahl
	tst.w	podlvl
	beq.s	.pk1
	tst.w	podlatch
	bne.s	.pk1
	move.w	#1,podlatch
	eor.w	#1,podside
	move.w	#1,sndpod
	bra.s	.pk1
.pk0:	clr.w	podlatch
.pk1:	; 0.122 Ladeschuss wie R-Type; 0.123 (soleil0815: "die normale Schusstaste war immer A - was soll das"):
	; A (Feuer) halten = Dauerfeuer wie in allen Abschnitten, B halten = laden (Kugel an der Nase waechst),
	; B loslassen bei voller Ladung = Superstrahl
	tst.w	cooldown
	beq.s	.cz
	subq.w	#1,cooldown
.cz:	btst	#5,d7
	beq.s	.rel
	move.w	#1,firelatch
	cmp.w	#CHARGE_MAX,charge
	bge.s	.bb
	addq.w	#1,charge
	move.w	charge,d0
	ext.l	d0
	divu.w	#CHARGE_MIN/3,d0
	swap	d0
	tst.w	d0			; Blitzfeld im HUD in drei Stufen
	bne.s	.h1
	move.w	#1,huddirty
.h1:	cmp.w	#CHARGE_MIN,charge
	bne.s	.bb
	move.w	#2,sndpick		; Signal: voll geladen
	bra.s	.bb
.rel:	tst.w	firelatch
	beq.s	.bb
	clr.w	firelatch
	move.w	charge,d0
	clr.w	charge
	move.w	#1,huddirty
	cmp.w	#PB_MIN,d0		; 0.127: Plasmakugel schon ab einem Drittel Ladung (kleiner)
	blt.s	.bb
	bsr	fire_charge		; Loslassen: Plasmakugel (je laenger geladen, desto groesser)
	move.w	#18,cooldown
	rts
.bb:	btst	#4,d7			; A halten: Dauerfeuer
	beq.s	.ns
	tst.w	cooldown
	bne.s	.ns
	moveq	#7,d0
	cmp.w	#3,weaplvl
	blt.s	.cdn
	moveq	#FIRE3,d0
.cdn:	cmp.w	#FLYBULMAX,bulact	; 0.132 (soleil0815: "Leistung im Flug unterirdisch"): im Flug hoechstens FLYBULMAX
	blo.s	.cdf			; Schuesse zugleich - sie fliegen anderthalbmal so schnell, das Bild ist genauso voll,
	clr.w	cooldown		; aber jeder Schuss kostet Rechenzeit (Treffer, Wand, Bild); sobald einer frei ist,
	rts				; geht der naechste los
.cdf:	move.w	d0,cooldown
	bsr	fire_weapon
	tst.w	charge			; 0.128 (soleil0815): waehrend des Ladens schweigt der Pod
	bne.s	.ns
	bsr	pod_fire
.ns:	rts

; Der Pod schiesst mit: vorn nach rechts, hinten nach links (Rueckendeckung)
pod_fire:
	cmp.w	#2,podlvl		; erst ab Ausbaustufe 2 schiesst der Pod mit
	blt.s	.no
	cmp.w	#3,podlvl
	beq.s	.two
	moveq	#0,d3
	bra.s	.one
.two:	moveq	#-6,d3			; Stufe 3: zwei Schuesse leicht gespreizt
	bsr.s	.one
	moveq	#6,d3
.one:	lea	bullets,a0
	moveq	#NBUL-1,d1
.f:	tst.w	(a0)
	beq.s	.ok
	addq.l	#8,a0
	dbf	d1,.f
.no:	rts
.ok:	lea	bulsim,a1		; 0.128 (soleil0815): Pod schiesst nur einfache Schuesse
	st	(a1,d1.w)
	move.w	podx,d0
	moveq	#BULSPD,d2
	tst.w	podside
	beq.s	.fr
	neg.w	d2
	subq.w	#6,d0
	bra.s	.go
.fr:	add.w	#30,d0
.go:	move.w	d0,(a0)
	move.w	pody,d0
	add.w	#11,d0
	asl.w	#4,d0
	move.w	d0,2(a0)
	move.w	d2,4(a0)
	move.w	d3,6(a0)
	rts

;-----------------------------------------------------------------------------
; Gleiter nach Absturz: freien Platz im linken Bilddrittel suchen (auch 32 Pixel davor frei)
fly_spawn:
	movem.l	d4-d5,-(sp)
	move.w	camx,d0
	add.w	#40,d0
	ext.l	d0
	asl.l	#4,d0
	move.l	d0,hx
	moveq	#0,d5
.l:	move.w	.ys(pc,d5.w),d0
	add.w	camy,d0
	ext.l	d0
	asl.l	#4,d0
	move.l	d0,hy
	bsr	fly_solid
	bne.s	.n
	add.l	#32<<4,hx
	bsr	fly_solid
	sne	d4
	sub.l	#32<<4,hx
	tst.b	d4
	beq.s	.ok
.n:	addq.w	#2,d5
	cmp.w	#.ye-.ys,d5
	blt.s	.l
.ok:	movem.l	(sp)+,d4-d5
	rts
.ys:	dc.w	90,74,106,58,122,42,138,30,150,20,160
.ye:

;-----------------------------------------------------------------------------
; Gleiter: beruehrt einer der Pruefpunkte (Bug, Ruecken, Bauch, Heck) festen Fels? -> Z geloescht
fly_solid:
	movem.l	d4-d7,-(sp)
	move.l	hx,d5
	asr.l	#4,d5
	move.l	hy,d6
	asr.l	#4,d6
	lea	.pts(pc),a4
	moveq	#5,d7
.l:	move.w	d5,d0
	add.w	(a4)+,d0
	move.w	d6,d1
	add.w	(a4)+,d1
	move.l	a4,-(sp)
	bsr	solid
	move.l	(sp)+,a4
	bne.s	.hit
	dbf	d7,.l
	moveq	#0,d0
	bra.s	.fo
.hit:	moveq	#1,d0
.fo:	movem.l	(sp)+,d4-d7
	tst.w	d0
	rts
.pts:	dc.w	42,21,31,16,31,26,17,17,17,25,12,21

;-----------------------------------------------------------------------------
; feuern mit der aktuellen Waffe
fire_weapon:
	bsr	muzzle_tile		; Kiste/Wand direkt vor der Muendung? Dann trifft der Schuss sofort
	beq.s	.free
	move.w	#1,sndstate
	move.w	#8,cooldown
	rts
.free:	move.w	#2,muzzle		; Muendungsfeuer fuer 2 Bilder
	bsr.s	.wpn
	movem.l	d0-d7/a0-a2,-(sp)
	bsr	sat_fire		; 0.125: Satelliten schiessen bei jeder Waffe mit
	movem.l	(sp)+,d0-d7/a0-a2
	rts
.wpn:	tst.w	wtype
	bne.s	.nfan
	bra	fire_spread
.nfan:	move.w	wtype,d0		; 0.125: Abklingzeit je Waffe, auf Stufe 3 kuerzer (der Plasma-Faecher feuert
	add.w	d0,d0			; dort alle 4 Bilder - ein Extra darf nie schwaecher sein als die Grundwaffe)
	cmp.w	#3,weaplvl
	blt.s	.cd1
	addq.w	#8,d0
.cd1:	move.w	.cdt-2(pc,d0.w),cooldown
	cmp.w	#3,wtype
	bne.s	.nbnc
	bra	fire_bounce
.nbnc:	cmp.w	#2,wtype
	bne.s	.nwv
	bra	fire_wave
.nwv:	cmp.w	#4,wtype
	bne.s	.laser
	bra	fire_missile
.laser:	move.w	#1,sndlas
	bra	fire_laser
.cdt:	dc.w	13,9,8,11		; Stufe 1-2: Laser, Welle, Abprall, Raketen
	dc.w	10,6,6,9		; Stufe 3

; Muendung pruefen (vor dem Helden, Schusshoehe und knapp darunter): Z = frei
muzzle_tile:
	move.l	hx,d0
	asr.l	#4,d0
	move.l	hy,d1
	asr.l	#4,d1
	add.w	#MUZZLE_Y,d1
	tst.w	ducking
	beq.s	.nd
	addq.w	#DUCK_DY,d1
.nd:	tst.w	lmode			; im Fluglevel nicht noetig
	bne.s	.free
	tst.w	facing
	beq.s	.r
	movem.w	d0-d1,-(sp)
	add.w	#HB_L-2,d0
	bsr	bullet_tile2
	movem.w	(sp)+,d0-d1		; movem laesst die Flags stehen
	bne.s	.hit
	add.w	#HB_L-12,d0		; 0.101: auch dort, wo der Schuss entsteht - sonst flog er bei knappem
	bra	bullet_tile2		; Abstand durch eine Wand hindurch (Geheimwand liess sich nicht treffen)
.r:	movem.w	d0-d1,-(sp)
	add.w	#HB_R+2,d0
	bsr	bullet_tile2
	movem.w	(sp)+,d0-d1
	bne.s	.hit
	add.w	#HB_R+12,d0
	bra	bullet_tile2
.hit:	rts
.free:	moveq	#0,d0
	rts

;-----------------------------------------------------------------------------
; Wellenwerfer: 3, 5 oder 7 Bolzen starten gemeinsam an der Muendung und pendeln im
; Zickzack umeinander (update_bullets kehrt alle 8 Bilder die Hoehenrichtung um) - ein breites Geflecht
fire_wave:
	move.l	hx,d4
	asr.l	#4,d4
	move.l	hy,d5
	asr.l	#4,d5
	add.w	#MUZZLE_Y,d5
	tst.w	ducking
	beq.s	.nd
	addq.w	#DUCK_DY,d5
.nd:	moveq	#BULSPD,d3
	tst.w	facing
	beq.s	.r
	neg.w	d3
	subq.w	#6,d4
	bra.s	.go
.r:	add.w	#42,d4
.go:	asl.w	#4,d5
	move.w	weaplvl,d7
	move.w	d7,d6
	mulu.w	#20,d6
	neg.w	d6			; dy von -20*Stufe bis +20*Stufe
	add.w	d7,d7			; 2*Stufe+1 Bolzen
.each:	lea	bullets,a0
	moveq	#NBUL-1,d1
.find:	tst.w	(a0)
	beq.s	.free
	addq.l	#8,a0
	dbf	d1,.find
	rts
.free:	move.w	#1,sndstate		; 0.130 (soleil0815: "der Ton ist schneller als der Schuss"): Ton nur, wenn ein Schuss entsteht
	move.w	d4,(a0)
	addq.w	#1,(a0)
	move.w	d5,2(a0)
	move.w	d3,4(a0)
	move.w	d6,6(a0)
	add.w	#20,d6
	dbf	d7,.each
	rts

; Lenkraketen (0.62): 2, 3 oder 4 Raketen starten gefaechert und suchen sich selbst ein Ziel
; (update_bullets lenkt sie jedes zweite Bild auf den naechsten Gegner vor ihnen, sonst auf den Boss)
fire_missile:
	move.l	hx,d4
	asr.l	#4,d4
	move.l	hy,d5
	asr.l	#4,d5
	add.w	#MUZZLE_Y,d5
	tst.w	ducking
	beq.s	.nd
	addq.w	#DUCK_DY,d5
.nd:	moveq	#BULSPD-2,d3
	tst.w	facing
	beq.s	.r
	neg.w	d3
	subq.w	#6,d4
	bra.s	.go
.r:	add.w	#36,d4
.go:	asl.w	#4,d5
	lea	.dys(pc),a2
	move.w	weaplvl,d7		; Stufe 1..3 -> 2..4 Raketen
	tst.w	lmode			; 0.129 (soleil0815: "da bist du ja voellig imbar - die gehen in alle Richtungen"):
	beq.s	.each			; im Flug wie bei R-Type nur eine Beigabe - eine Rakete, auf Stufe 3 zwei, eng
	lea	.dyf(pc),a2		; nach vorn
	moveq	#0,d7
	cmp.w	#3,weaplvl
	blt.s	.each
	moveq	#1,d7
.each:	lea	bullets,a0
	moveq	#NBUL-1,d1
.find:	tst.w	(a0)
	beq.s	.free
	addq.l	#8,a0
	dbf	d1,.find
	rts
.free:	move.w	#1,sndstate		; 0.130 (soleil0815: "der Ton ist schneller als der Schuss"): Ton nur, wenn ein Schuss entsteht
	move.w	d4,(a0)
	addq.w	#1,(a0)
	move.w	d5,2(a0)
	move.w	d3,4(a0)
	move.w	(a2)+,6(a0)
	dbf	d7,.each
	rts
.dys:	dc.w	-24,24,-48,48
.dyf:	dc.w	-6,6

; Abprall-Schuss: gerade, schraeg nach unten, ab Stufe 2 schraeg nach oben, ab Stufe 3 flache Schraegen;
; jede Kugel prallt dreimal von Waenden ab
fire_bounce:
	cmp.w	#BNCMAX,bulact		; 0.164 (soleil0815: "beim Rebound-Schuss, wenn viel los ist, ruckelt es"): hoechstens
	bhs.s	.full			; BNCMAX Kugeln zugleich unterwegs - springen genug herum, kommt erst wieder eine neue
	move.l	hx,d4
	asr.l	#4,d4
	move.l	hy,d5
	asr.l	#4,d5
	add.w	#MUZZLE_Y,d5
	tst.w	ducking
	beq.s	.nd
	addq.w	#DUCK_DY,d5
.nd:	moveq	#BULSPD,d3
	tst.w	facing
	beq.s	.r
	neg.w	d3
	subq.w	#6,d4
	bra.s	.go
.r:	add.w	#42,d4
.go:	asl.w	#4,d5
	lea	.dys(pc),a2
	move.w	weaplvl,d7
	add.w	d7,d7
	move.w	.cnt-2(pc,d7.w),d7
.each:	lea	bullets,a0
	moveq	#NBUL-1,d1
.find:	tst.w	(a0)
	beq.s	.free
	addq.l	#8,a0
	dbf	d1,.find
	rts
.free:	move.w	#1,sndstate		; 0.130 (soleil0815: "der Ton ist schneller als der Schuss"): Ton nur, wenn ein Schuss entsteht
	move.w	d4,(a0)
	addq.w	#1,(a0)
	move.w	d5,2(a0)
	move.w	d3,4(a0)
	move.w	(a2)+,6(a0)
	lea	bulbnc,a1		; 0.130 (soleil0815: "mit dem Rebound kannst du alles wegledern"): Abpraller je
	move.w	d0,-(sp)		; Schwierigkeit - Normal 2, Schwer 1 (das Geplauze bleibt)
	moveq	#3,d0
	sub.w	diff,d0
	move.b	d0,(a1,d1.w)
	move.w	(sp)+,d0
	dbf	d7,.each
	rts
.full:	rts
.cnt:	dc.w	1,2,3			; 0.130: Stufe 3 vier Kugeln (vorher fuenf)
.dys:	dc.w	0,12,-12,40,-40		; 0.125: die ersten drei flach - sie treffen auch ein Ziel geradeaus

;-----------------------------------------------------------------------------
; Plasma-Faecher (3 oder 5 Schuesse)
fire_spread:
	move.l	hx,d4
	asr.l	#4,d4
	move.l	hy,d5
	asr.l	#4,d5
	add.w	#MUZZLE_Y,d5
	tst.w	ducking
	beq.s	.nd
	addq.w	#DUCK_DY,d5
.nd:	moveq	#BULSPD,d3
	tst.w	facing
	beq.s	.r
	neg.w	d3
	subq.w	#6,d4
	bra.s	.go
.r:	add.w	#42,d4
.go:	moveq	#0,d6			; 0.109 (soleil0815: "ohne Upgrade nur ein Schuss"): Stufe 1 = ein Bolzen,
	moveq	#0,d7			; Stufe 2 = Dreifach-, Stufe 3 = Fuenffach-Streuung (dy *16)
	cmp.w	#2,weaplvl
	blt.s	.each
	moveq	#-14,d6
	moveq	#2,d7
	cmp.w	#3,weaplvl
	blt.s	.each
	moveq	#-28,d6
	moveq	#4,d7
.each:	lea	bullets,a0
	moveq	#NBUL-1,d1
.find:	tst.w	(a0)
	beq.s	.free
	addq.l	#8,a0
	dbf	d1,.find
	rts
.free:	move.w	#1,sndstate		; 0.130 (soleil0815: "der Ton ist schneller als der Schuss"): Ton nur, wenn ein Schuss entsteht
	move.w	d4,(a0)			; x (Pixel, 0 = frei -> +1 Versatz)
	addq.w	#1,(a0)
	move.w	d5,d0
	asl.w	#4,d0
	move.w	d6,d1			; Faecher gleich aufgefaechert starten
	asl.w	#3,d1
	add.w	d1,d0
	move.w	d0,2(a0)		; y *16
	move.w	d3,4(a0)		; dx
	move.w	d6,6(a0)		; dy *16
	add.w	#14,d6
	dbf	d7,.each
	rts

; 0.125 (soleil0815: "die Satelliten muessen immer schiessen" - bisher nur mit der Grundwaffe): jeder Satellit
; schiesst geradeaus mit, egal welche Waffe der Held traegt
sat_fire:
	tst.w	charge			; 0.128 (soleil0815): waehrend des Ladens schweigen die Satelliten
	bne.s	.nsb
	move.w	nsat,d7
	beq.s	.nsb
	tst.w	lmode			; 0.132 (soleil0815: "Satelliten mehr als Schild, wenig Schuesse - wie R-Type"): im Flug
	beq.s	.fa			; feuert nur bei jedem dritten Schuss ein einziger Satellit, reihum
	addq.w	#1,satfc
	move.w	satfc,d0
	cmp.w	#3,d0
	blo.s	.nsb
	clr.w	satfc
	addq.w	#1,satrr
	move.w	satrr,d0
	cmp.w	d7,d0
	blo.s	.rr
	moveq	#0,d0
	move.w	d0,satrr
.rr:	lea	satpos,a1
	lsl.w	#2,d0
	add.w	d0,a1
	moveq	#BULSPD,d3
	moveq	#0,d7
	bra.s	.sb
.fa:	moveq	#BULSPD,d3
	tst.w	facing
	beq.s	.r
	neg.w	d3
.r:	subq.w	#1,d7
	lea	satpos,a1
.sb:	lea	bullets,a0
	moveq	#NBUL-1,d1
.sf:	tst.w	(a0)
	beq.s	.sok
	addq.l	#8,a0
	dbf	d1,.sf
	rts
.sok:	move.l	a1,-(sp)		; 0.128 (soleil0815): Satelliten schiessen nur einfache Schuesse
	lea	bulsim,a1
	st	(a1,d1.w)
	move.l	(sp)+,a1
	move.w	(a1)+,d0
	add.w	#9,d0
	move.w	d0,(a0)
	move.w	(a1)+,d0
	addq.w	#8,d0
	asl.w	#4,d0
	move.w	d0,2(a0)
	move.w	d3,4(a0)
	clr.w	6(a0)
	dbf	d7,.sb
.nsb:	rts

;-----------------------------------------------------------------------------
; Schuesse bewegen und Sprite-6-Puffer bauen (Multiplexing nach y)
update_bullets:
	clr.w	bulbobn			; 0.132: Gleiterschuesse als Bob in diesem Bild
	bsr	cab_vis			; 0.164v: Stromkasten im Bild? (einmal statt je Schuss)
	bsr	pball_tick		; 0.127: Plasmakugel (Flug)
	clr.w	wavflip
	cmp.w	#2,wtype
	bne.s	.nwf
	move.w	frame,d0
	and.w	#7,d0
	bne.s	.nwf
	move.w	#1,wavflip
.nwf:	tst.w	lmode			; 0.164o: zu Fuss (ohne Lenkraketen) der schnelle Weg - siehe .fast
	bne.s	.slow
	cmp.w	#4,wtype
	bne	.fast
.slow:	lea	bullets,a0
	moveq	#NBUL-1,d7
	move.w	camx,d5			; 0.164o: Kamera einmal in Register (die Unterprogramme sichern d5/d6 mit)
	move.w	camy,d6
.mv:	move.w	(a0),d0
	beq.s	.next
	lea	bulsim,a1		; 0.128: einfacher Schuss (Pod, Satellit) - nicht wellen, nicht lenken
	tst.b	(a1,d7.w)
	bne.s	.nhm
	tst.w	wavflip
	beq.s	.nfl
	neg.w	6(a0)
.nfl:	cmp.w	#4,wtype		; Lenkrakete: Kurs nachfuehren
	bne.s	.nhm
	move.w	d7,d1
	add.w	frame,d1
	btst	#0,d1
	bne.s	.nhm
	bsr	home_bullet
	move.w	(a0),d0
.nhm:
	add.w	4(a0),d0
	tst.w	lmode			; 0.132 (soleil0815: "Leistung im Flug unterirdisch"): im Flug fliegen die Schuesse
	beq.s	.nsp			; anderthalbmal so schnell (R-Type) - nur zwei Drittel so viele zugleich im Bild
	move.w	4(a0),d1
	asr.w	#1,d1
	add.w	d1,d0
.nsp:	move.w	d0,(a0)
	move.w	6(a0),d1
	add.w	d1,2(a0)
	; Bildschirmgrenzen
	move.w	d0,d2
	sub.w	d5,d2
	cmp.w	#-8,d2
	blt.s	.kill
	cmp.w	#330,d2
	bgt.s	.kill
	move.w	2(a0),d1
	asr.w	#4,d1
	move.w	d1,d2
	sub.w	d6,d2
	cmp.w	#2,d2
	blt.s	.kill
	cmp.w	#GH-4,d2
	bgt.s	.kill
	bsr	bul_body
	bra.s	.next
.kill:	clr.w	(a0)
	lea	bulsim,a1
	sf	(a1,d7.w)
.next:	addq.l	#8,a0
	dbf	d7,.mv
	bra	.emit0
; 0.164o (soleil0815: "Schild + Welle/Rebound voll + Hinterhalt ruckelt"): schneller Weg zu Fuss. Die Schleife ist so
; kurz, dass sie im Befehls-Cache des 68020 bleibt (das CD32 hat nur Chip-RAM - jeder Befehl aus dem Speicher kostet
; viel, wenn der Blitter nebenher arbeitet). Nur der haeufige Fall (freie Kachel, kein Gegner im Band) bleibt hier;
; alles andere (Wand, Kiste, Stampfer, moeglicher Treffer) rechnet bul_body genau wie bisher.
.fast:	lea	bullets,a0
	moveq	#NBUL-1,d7
	move.w	camx,d5
	move.w	camy,d6
	tst.w	wavflip
	beq.s	.fwf
	lea	bulsim,a1
.fw:	tst.w	(a0)
	beq.s	.fw1
	tst.b	(a1,d7.w)
	bne.s	.fw1
	neg.w	6(a0)
.fw1:	addq.l	#8,a0
	dbf	d7,.fw
	lea	bullets,a0
	moveq	#NBUL-1,d7
.fwf:	move.l	a5,-(sp)
	lea	colbank,a1
	lea	fgflags,a2
	lea	fgmap,a4
	lea	hbcnt,a5
.f:	move.w	(a0),d0
	beq.s	.fn
	add.w	4(a0),d0
	move.w	d0,(a0)
	move.w	6(a0),d1
	add.w	d1,2(a0)
	move.w	d0,d2
	sub.w	d5,d2
	cmp.w	#-8,d2
	blt	.fk
	cmp.w	#330,d2
	bgt	.fk
	move.w	2(a0),d1
	asr.w	#4,d1
	move.w	d1,d2
	sub.w	d6,d2
	cmp.w	#2,d2
	blt	.fk
	cmp.w	#GH-4,d2
	bgt	.fk
	addq.w	#3,d0
	tst.w	nsolid
	bne	.fsb
.fs0:	move.w	d0,d3
	bmi	.fs
	cmp.w	v_lw,d3
	bge	.fs
	move.w	d1,d2
	add.w	#12,d2
	cmp.w	v_lh,d2
	bge	.fs
	lsr.w	#4,d3
	move.w	d1,d2
	lsr.w	#4,d2
	mulu.w	v_tw,d2
	add.w	d3,d2
	moveq	#0,d4
	move.b	(a1,d3.w),d4
	lsl.w	#8,d4
	move.b	(a4,d2.w),d4
	move.b	(a2,d4.w),d3
	and.b	#F_SOLID|F_BREAK,d3
	bne.s	.fs
	move.w	d1,d3
	and.w	#15,d3
	cmp.w	#4,d3
	blt.s	.fh
	add.w	v_tw,d2
	move.b	(a4,d2.w),d4
	move.b	(a2,d4.w),d3
	btst	#2,d3
	bne.s	.fs
.fh:	move.w	d7,d2
	add.w	frame,d2
	btst	#0,d2
	bne.s	.fn
	tst.w	hbfr
	bmi.s	.fs
	cmp.w	#1,bstate
	beq.s	.fbs
.fb0:	move.w	d1,d2
	sub.w	hbyb,d2
	bmi.s	.fcab
	lsr.w	#5,d2
	cmp.w	#HBN,d2
	bhs.s	.fcab
	tst.b	(a5,d2.w)
	beq.s	.fcab
	add.w	d2,d2			; 0.164v: ein Gegner im Band - aber auch waagerecht in Reichweite? (sonst trifft
	lea	hbx0,a3			; bullet_hit sicher nichts; vorher ging jeder Schuss im Band den langen Weg)
	cmp.w	(a3,d2.w),d0
	blt.s	.fcab
	lea	hbx1,a3
	cmp.w	(a3,d2.w),d0
	ble	.fs
.fcab:	tst.w	cabvis			; kein Gegner im Band: nur noch Stromkaesten im Bild (0.164v: cabvis statt cabn)
	bne.s	.fcb
.fn:	addq.l	#8,a0
	dbf	d7,.f
	move.l	(sp)+,a5
	bra.s	.emit0
.fbs:	tst.w	bentry			; Boss da: nur wenn der Schuss in seinem Kasten steckt, der lange Weg
	bne.s	.fb0			; (gleiche Grenzen wie bullet_hit)
	tst.w	bhide
	bne.s	.fb0
	move.w	bx,d2
	addq.w	#8,d2
	cmp.w	d2,d0
	blt.s	.fb0
	add.w	bw,d2
	cmp.w	d2,d0
	bgt.s	.fb0
	move.w	by,d2
	addq.w	#8,d2
	cmp.w	d2,d1
	blt.s	.fb0
	add.w	bh,d2
	sub.w	#10,d2
	cmp.w	d2,d1
	bgt.s	.fb0
.fs:	subq.w	#3,d0			; bul_body rechnet wie bisher (es addiert die 3 selbst)
	movem.l	a1-a2/a4-a5,-(sp)
	bsr	bul_body
	movem.l	(sp)+,a1-a2/a4-a5
	bra.s	.fn
.fk:	clr.w	(a0)
	lea	bulsim,a3
	sf	(a3,d7.w)
	bra.s	.fn
.fcb:	bsr	cab_hit			; Stromkasten (sichert alle Register) - Treffer: Schuss weg wie bisher
	beq.s	.fn
	bra.s	.fk
.fsb:	cmp.w	sbxmin,d0		; 0.164v: waagerecht ausserhalb aller Stampfer - gar nicht erst pruefen
	blt	.fs0
	cmp.w	sbxmax,d0
	bgt	.fs0
	bsr	solidbox_hit		; Stampfer im Bild: nur, wenn der Schuss in einem steckt, der lange Weg
	bne	.fs			; (solidbox_hit erhaelt alle Register ausser d3)
	bra	.fs0
.emit0:
	; aktive Schuesse nach Bildzeile in Eimer (je 4 Zeilen einer) - ersetzt das Sortieren
	; 0.130 (soleil0815: "der Ton ist schneller als der Schuss"): vorher passte je Zeile nur EIN Schuss in Sprite 4 - im
	; Flug (alle Schuesse auf einer Hoehe) sah man nur einen von zwei bis drei Schuessen, der Ton kam aber fuer jeden.
	; Jetzt zwei Eimer je Zeile; was nicht ins Sprite passt, zeichnet im Flug der Blitter (FLYB, gleiche Form)
	lea	ybuck,a1
	move.w	#GH/2+1,d0
.cl:	clr.l	(a1)+
	dbf	d0,.cl
	lea	ybuck,a1
	lea	bullets,a0
	moveq	#NBUL-1,d7
	clr.w	bulact
.col:	tst.w	(a0)
	beq.s	.cn
	addq.w	#1,bulact
	move.w	2(a0),d0
	asr.w	#4,d0
	sub.w	camy,d0
	bmi.s	.cn
	cmp.w	#GH,d0
	bge.s	.cn
	and.w	#$fffc,d0
	tst.l	(a1,d0.w)
	beq.s	.c1
	tst.l	YB2(a1,d0.w)
	beq.s	.c2
	move.l	a0,a2			; dritter und weiterer Schuss in diesem Eimer: im Flug als Bob
	bsr	bul_bob
	bra.s	.cn
.c2:	move.l	a0,YB2(a1,d0.w)		; zweiter Schuss in diesem Eimer
	bra.s	.cn
.c1:	move.l	a0,(a1,d0.w)
.cn:	addq.l	#8,a0
	dbf	d7,.col
	; Puffer waehlen (Doppelpuffer)
	move.l	bulbufs,a4
	move.l	bulbufs+4,bulbufs
	move.l	a4,bulbufs+4
	move.l	a4,a3			; a3 = Schreibzeiger
	lea	ybuck,a1
	moveq	#-10,d5			; letzte belegte Zeile
	moveq	#GH/4,d6
	move.w	#NBULDRAW,bulleft	; 0.102: Puffer reicht fuer NBULDRAW Rebound-Kugeln (8 Zeilen)
.emit:	move.l	(a1),d0
	beq.s	.e2
	bsr.s	bul_emit
.e2:	move.l	YB2(a1),d0
	beq.s	.skip
	bsr.s	bul_emit
.skip:	addq.l	#4,a1
	dbf	d6,.emit
	clr.l	(a3)+
	clr.l	(a3)+
	move.l	a4,bulshown
	rts

; 0.164o: ein Schuss nach dem Bewegen (d0 = x, d1 = y in Pixeln, d5/d6 Kamera, d7 Nummer, a0 Eintrag): Wand,
; Kisten, Treffer, Abprall - wie bisher in der Schleife. Erhaelt d5-d7/a0.
bul_body:
	movem.l	d5-d7/a0,-(sp)
	addq.w	#3,d0
	; 0.164 (soleil0815: "in der Giesserei konnte man einen Gegner durch die Wand abschiessen"): ZUERST die Wand -
	; steckt der Schuss in einer Wand, trifft er dahinter niemanden mehr (vorher wurden die Gegner zuerst geprueft:
	; eine Trefferbox hinter einer duennen Wand reichte bis in die Wand hinein)
	; 0.164o (soleil0815: "Schild + Rebound/Welle voll + Hinterhalt ruckelt"): schneller Weg fuer den haeufigsten Fall -
	; mitten im Level, kein Stampfer, keine Kiste/Geheimwand. Gleiches Ergebnis wie bullet_tile2 (dorthin, sobald
	; etwas Besonderes im Spiel ist), nur ohne Unterprogramme, Stapel und doppelte Kartenrechnung.
	tst.w	nsolid		; 0.164v (7-2: Stampfer im Bild + Welle): nur Schuesse, die in einem Stampfer stecken,
	beq.s	.tns			; rechnen den langen Weg - vorher jeder Schuss, solange ein Stampfer zu sehen war
	cmp.w	sbxmin,d0
	blt.s	.tns
	cmp.w	sbxmax,d0
	bgt.s	.tns
	bsr	solidbox_hit		; (erhaelt alle Register ausser d3)
	bne.s	.tslow
.tns:	move.w	d0,d3
	bmi.s	.tslow
	cmp.w	v_lw,d3
	bge.s	.tslow
	move.w	d1,d2
	add.w	#12,d2
	cmp.w	v_lh,d2
	bge.s	.tslow
	lsr.w	#4,d3			; Spalte
	move.w	d1,d2
	lsr.w	#4,d2
	mulu.w	v_tw,d2
	add.w	d3,d2			; Kartenindex
	lea	colbank,a1
	moveq	#0,d4
	move.b	(a1,d3.w),d4
	lsl.w	#8,d4			; Bank * 256
	lea	fgmap,a1
	lea	fgflags,a2
	move.b	(a1,d2.w),d4
	move.b	(a2,d4.w),d3
	btst	#2,d3			; F_BREAK: langer Weg
	bne.s	.tslow
	and.b	#F_SOLID,d3
	bne	.wl
	move.w	d1,d3			; 12 Pixel tiefer (Kisten am Boden): andere Kachelzeile?
	and.w	#15,d3
	cmp.w	#4,d3
	blt.s	.tfree			; gleiche Kachel - schon geprueft
	add.w	v_tw,d2
	move.b	(a1,d2.w),d4
	move.b	(a2,d4.w),d3
	btst	#2,d3
	beq.s	.tfree
.tslow:	movem.w	d0-d1,-(sp)
	bsr	bullet_tile2
	movem.w	(sp)+,d0-d1		; movem laesst die Flags stehen
	bne.s	.wl
.tfree:	move.w	d7,d2			; Gegner nur jedes zweite Bild pruefen (spart Rechenzeit), Waende jedes Bild
	add.w	frame,d2
	btst	#0,d2
	bne.s	.notg
	tst.w	hbfr			; 0.164o: schneller Vorab-Test - kein Gegner im Band, kein Boss, kein Stromkasten:
	bmi.s	.hslow			; dann trifft bullet_hit/cab_hit sicher nichts (gleiches Ergebnis, viel weniger Arbeit)
	tst.w	cabvis			; 0.164v: nur ein Kasten im Bild (vorher: irgendeiner im Level)
	bne.s	.hslow
	cmp.w	#1,bstate
	beq.s	.hslow
	move.w	d1,d2
	sub.w	hbyb,d2
	bmi.s	.notg
	lsr.w	#5,d2
	cmp.w	#HBN,d2
	bhs.s	.notg
	lea	hbcnt,a1
	tst.b	(a1,d2.w)
	beq.s	.notg
	add.w	d2,d2			; 0.164v: waagerecht in Reichweite eines Gegners im Band?
	lea	hbx0,a1
	cmp.w	(a1,d2.w),d0
	blt.s	.notg
	lea	hbx1,a1
	cmp.w	(a1,d2.w),d0
	bgt.s	.notg
.hslow:	movem.w	d0-d1,-(sp)
	bsr	bullet_hit
	movem.w	(sp)+,d0-d1
	bne.s	.hitk
	bsr	cab_hit			; 0.112: Stromkasten am Becken
	bne.s	.hitk
.notg:	movem.l	(sp)+,d5-d7/a0
	bra	.next
.wl:	move.w	4(a0),d2		; 0.164f (soleil0815: "Waende zerschiessen - ich muss direkt davorstehen"): seit dem
	and.w	#$fff0,d0		; Wand-zuerst (0.164) traf ein Schuss nichts mehr, das AN der Wand sitzt (Trefferbox
	tst.w	d2			; reicht in die Wand). Jetzt: an der Vorderkante der Wand (2 Pixel hinein) doch noch
	bmi.s	.wl1			; Gegner pruefen - was an der Wand sitzt, wird getroffen, was HINTER der Wand steht,
	addq.w	#2,d0			; reicht nicht bis zur Vorderkante und bleibt sicher
	bra.s	.wl2
.wl1:	add.w	#13,d0
.wl2:	movem.w	d0-d1,-(sp)
	bsr	bullet_hit
	movem.w	(sp)+,d0-d1
	bne	.hitk
	bsr	cab_hit			; Stromkasten am Becken (sitzt an der Wand)
	bne	.hitk
	movem.l	(sp)+,d5-d7/a0
	cmp.w	#3,wtype		; Abprall-Schuss: von der Wand zurueckspringen
	bne.s	.wall
	lea	bulsim,a1
	tst.b	(a1,d7.w)
	bne.s	.wall
	lea	bulbnc,a1
	tst.b	(a1,d7.w)
	beq.s	.wall
	subq.b	#1,(a1,d7.w)
	move.w	#1,sndbnc		; 0.103: hoerbares "Klonk"
	move.w	(a0),d0
	sub.w	4(a0),d0
	move.w	d0,(a0)
	move.w	2(a0),d1
	sub.w	6(a0),d1
	move.w	d1,2(a0)
	add.w	4(a0),d0		; nur waagerecht weiter: Wand? dann seitlich abprallen
	addq.w	#3,d0
	asr.w	#4,d1
	movem.l	d5-d7/a0,-(sp)
	bsr	solid
	movem.l	(sp)+,d5-d7/a0
	beq.s	.vert
	neg.w	4(a0)
	bra.s	.next
.vert:	neg.w	6(a0)
	bra.s	.next
.hitk:	movem.l	(sp)+,d5-d7/a0
	bsr.s	.mimp
	bra.s	.kill
.mimp:	cmp.w	#4,wtype		; 0.108 (soleil0815: "Einschlaege der Raketen hoeren"): Rakete schlaegt ein -
	bne.s	.mi0
	lea	bulsim,a1
	tst.b	(a1,d7.w)
	bne.s	.mi0			; kurzer Knall (eine Explosion zur Zeit, laufende wird nicht abgeschnitten)
	tst.w	boomstate
	bne.s	.mi0
	move.w	#2,boomstate
.mi0:	rts
.wall:	bsr.s	.mimp
	movem.l	d5-d7/a0,-(sp)		; Funken an der Einschlagstelle
	move.w	(a0),d0
	asr.w	#4,d0
	subq.w	#8,d0
	move.w	2(a0),d1
	asr.w	#4,d1
	subq.w	#6,d1
	bsr	spawn_spark
	movem.l	(sp)+,d5-d7/a0
.kill:	clr.w	(a0)
	lea	bulsim,a1
	sf	(a1,d7.w)
.next:	rts

; 0.130: einen Schuss (d0 = Zeiger) ins Sprite setzen - ueberlappt er die Zeile davor (oder ist der Puffer voll),
; zeichnet ihn im Flug der Blitter (Gleiterschuss als Bob FLYB); zu Fuss faellt er in diesem Bild weg wie bisher
bul_emit:
	move.l	d0,a2
	sub.l	#bullets,d0		; 0.128: einfacher Schuss? -> d7
	lsr.w	#3,d0
	neg.w	d0
	add.w	#NBUL-1,d0
	lea	bulsim,a0
	move.b	(a0,d0.w),d7
	moveq	#5,d4			; 0.101: Hoehe der Geschossform - Rebound-Kugel (soleil0815s Grafik) 8 Zeilen (0.103)
	tst.b	d7
	bne.s	.h5
	cmp.w	#3,wtype
	bne.s	.h5
	moveq	#8,d4
.h5:	move.w	2(a2),d1
	asr.w	#4,d1
	move.w	d4,d0
	lsr.w	#1,d0
	sub.w	d0,d1			; Oberkante (mittig)
	move.w	d1,d0
	sub.w	d5,d0
	cmp.w	#1,d0
	blt.s	.tb
	tst.w	bulleft
	ble.s	.tb
	subq.w	#1,bulleft
	move.w	d1,d5
	add.w	d4,d5
	bra.s	.put
.tb:	bra	bul_bob
.x:	rts
.put:	move.w	(a2),d0
	subq.w	#1,d0
	sub.w	camx,d0
	subq.w	#4,d0
	add.w	#SPRX0,d0
	sub.w	camy,d1
	add.w	#SPRY0,d1
	move.w	d1,d2
	add.w	d4,d2
	move.w	d4,-(sp)
	bsr	mkctl
	move.w	(sp)+,d4
	swap	d3
	move.w	d3,(a3)+		; POS
	clr.w	(a3)+
	swap	d3
	move.w	d3,(a3)+		; CTL
	clr.w	(a3)+
	moveq	#0,d0		; 0.62: Geschossform je Waffe
	tst.b	d7
	bne.s	.bsm
	move.w	wtype,d0
.bsm:
	lsl.w	#3,d0
	tst.w	4(a2)
	bpl.s	.bgr
	addq.w	#4,d0
.bgr:	lea	bultab,a2
	tst.w	lmode			; 0.115: im Flug Glutkugeln aus soleil0815s Blatt statt Bolzen (Grundwaffe)
	beq.s	.bgw
	cmp.w	#8,d0
	bge.s	.bgw
	lea	bulflyt,a2
.bgw:	move.l	(a2,d0.w),a2
	move.w	d4,d0
	add.w	d0,d0
	subq.w	#1,d0
.cp:	move.l	(a2)+,(a3)+		; je Zeile A,B als 32 Bit
	dbf	d0,.cp
	rts

; 0.130: Schuss a2 im Flug als Bob zeichnen (Gleiterschuss nach rechts: Grundwaffe, Pod, Satellit); alle Register bleiben
bul_bob:
	tst.w	lmode
	beq.s	.x
	movem.l	d0-d7/a0-a4,-(sp)
	move.l	a2,d0
	sub.l	#bullets,d0
	lsr.w	#3,d0
	neg.w	d0
	add.w	#NBUL-1,d0
	lea	bulsim,a0
	tst.b	(a0,d0.w)		; Pod-/Satellitenschuss: immer die Gleiterform
	bne.s	.tbf
	tst.w	wtype			; nur die Grundwaffe (die anderen Formen liegen auf eigenen Hoehen)
	bne.s	.n
.tbf:	tst.w	4(a2)			; nach links (Pod hinten): nicht als Bob
	bmi.s	.n
	addq.w	#1,bulbobn		; 0.132: mehr als 3 Schuss-Bobs: die weiteren abwechselnd jedes zweite Bild
	cmp.w	#3,bulbobn		; (flimmern statt Bilder zu verlieren - sie treffen trotzdem)
	ble.s	.bo
	move.w	frame,d1
	add.w	bulbobn,d1
	btst	#0,d1
	bne.s	.n
.bo:
	move.w	(a2),d0
	subq.w	#5,d0
	move.w	2(a2),d1
	asr.w	#4,d1
	sub.w	#FLYB_H/2,d1
	lea	bobgfx+FLYB_0_D,a0
	lea	bobgfx+FLYB_0_M,a1
	moveq	#FLYB_WW,d2
	moveq	#FLYB_H,d3
	bsr	bob_add
.n:	movem.l	(sp)+,d0-d7/a0-a4
.x:	rts

;-----------------------------------------------------------------------------
; Lenkrakete a0 nachfuehren: Ziel = Gegner vor der Rakete mit dem kleinsten Hoehenabstand (bis 220 Pixel voraus),
; sonst der Boss. Hoehengeschwindigkeit in Schritten von 6/16 Pixel, hoechstens 3 Pixel je Bild.
home_bullet:
	movem.l	d0-d7/a1-a2,-(sp)
	move.w	#220,homerng		; 0.129: im Flug sucht die Rakete nur kurz voraus und lenkt sanft (nur nach vorn)
	tst.w	lmode
	beq.s	.hr
	move.w	#120,homerng
.hr:
	move.w	(a0),d4			; x
	move.w	2(a0),d5
	asr.w	#4,d5			; y
	move.w	#9999,d6		; bester Abstand
	moveq	#0,d7			; Ziel-y (0 = keins)
	lea	actlist,a1
	move.w	nact,d3
	beq.s	.boss
	subq.w	#1,d3
.e:	move.l	(a1)+,a2
	tst.w	E_ALIVE(a2)
	beq.s	.n
	move.w	E_X(a2),d0
	asr.w	#2,d0
	add.w	#16,d0
	sub.w	d4,d0			; dx (in Flugrichtung positiv?)
	tst.w	4(a0)
	bpl.s	.r
	neg.w	d0
.r:	tst.w	d0
	bmi.s	.n
	cmp.w	homerng,d0
	bgt.s	.n
	move.w	E_Y(a2),d1
	add.w	#12,d1
	move.w	d1,d2
	sub.w	d5,d2
	bpl.s	.a
	neg.w	d2
.a:	cmp.w	d6,d2
	bge.s	.n
	move.w	d2,d6
	move.w	d1,d7
.n:	dbf	d3,.e
.boss:	tst.w	d7
	bne.s	.steer
	cmp.w	#1,bstate
	bne.s	.x
	move.w	by,d7
	add.w	#48,d7
.steer:	move.w	6(a0),d1
	moveq	#6,d2			; Lenkschritt / hoechste Hoehengeschwindigkeit
	moveq	#48,d3
	tst.w	lmode
	beq.s	.sl
	moveq	#2,d2
	moveq	#16,d3
.sl:	cmp.w	d5,d7
	beq.s	.st
	bgt.s	.dn
	sub.w	d2,d1
	neg.w	d3
	cmp.w	d3,d1
	bge.s	.st
	move.w	d3,d1
	bra.s	.st
.dn:	add.w	d2,d1
	cmp.w	d3,d1
	ble.s	.st
	move.w	d3,d1
.st:	move.w	d1,6(a0)
.x:	movem.l	(sp)+,d0-d7/a1-a2
	rts

;-----------------------------------------------------------------------------
; Sprite-Steuerworte: d0 = HSTART, d1 = VSTART, d2 = VSTOP -> d3 = ctl0:ctl1
mkctl:
	move.w	d1,d3
	lsl.w	#8,d3
	move.w	d0,d4
	lsr.w	#1,d4
	move.b	d4,d3			; ctl0
	swap	d3
	move.w	d2,d3
	lsl.w	#8,d3			; VSTOP low
	btst	#8,d1
	beq.s	.a
	bset	#2,d3
.a:	btst	#8,d2
	beq.s	.b
	bset	#1,d3
.b:	btst	#0,d0
	beq.s	.c
	bset	#0,d3
.c:	rts

;-----------------------------------------------------------------------------
	ifd	TOURLOAD
TSPD	equ	2			; Lasttest: so schnell, wie der Held laeuft
	else
TSPD	equ	4
	endif
update_camera:
	ifd	TOUR2			; 0.144 Testfassung: Kamera faehrt jeden Abschnitt zeilenweise ab (Grafikpruefung)
	ifd	TOURLOAD		; 0.164o Lasttest: der Held fliegt in der Bildmitte mit (Schild, Waffe, Dauerfeuer)
	move.w	camx,d0
	add.w	#144,d0
	ext.l	d0
	asl.l	#4,d0
	move.l	d0,hx
	move.w	camy,d0
	add.w	#64,d0
	ext.l	d0
	asl.l	#4,d0
	move.l	d0,hy
	clr.w	vy
	else
	move.w	#6,invuln
	endif
	move.w	touridx,d0
	move.w	d0,d2
	lsr.w	#1,d2			; Zeile
	mulu.w	#GH-48,d2
	move.w	v_lh,d4
	sub.w	#GH,d4			; unterste Kameraposition
	move.w	d4,d5
	add.w	#GH-48,d5
	cmp.w	d5,d2
	ble.s	.u0
	rts				; fertig: stehen bleiben
.u0:	cmp.w	d4,d2
	ble.s	.u1
	move.w	d4,d2
.u1:	move.w	v_lw,d1
	sub.w	#320,d1			; rechter Rand
	move.w	d0,d4
	lsr.w	#1,d4
	eor.w	d4,d0
	btst	#0,d0			; gerade Zeile: erst links, dann rechts - ungerade umgekehrt
	bne.s	.u2
	moveq	#0,d1
.u2:	moveq	#0,d3
	bra.s	.tgo
	endif
	ifd	TOUR
	ifnd	TOUR2
	move.w	#6,invuln		; Held ausblenden, unverwundbar
	lea	tourtab,a0
	move.w	touridx,d0
	lsl.w	#2,d0
	move.w	(a0,d0.w),d1		; Ziel x
	bpl.s	.t0
	clr.w	touridx
	moveq	#0,d0
	move.w	(a0),d1
.t0:	move.w	2(a0,d0.w),d2		; Ziel y
	endif
	moveq	#0,d3			; erreicht?
.tgo:	move.w	camx,d4
	sub.w	d1,d4
	beq.s	.tx
	bset	#0,d3
	tst.w	d4
	bmi.s	.txr
	subq.w	#TSPD,camx
	cmp.w	#TSPD,d4
	bge.s	.tx
	move.w	d1,camx
	bra.s	.tx
.txr:	addq.w	#TSPD,camx
	cmp.w	#-TSPD,d4
	ble.s	.tx
	move.w	d1,camx
.tx:	move.w	camy,d4
	sub.w	d2,d4
	beq.s	.ty
	bset	#0,d3
	tst.w	d4
	bmi.s	.tyr
	subq.w	#3,camy
	cmp.w	#3,d4
	bge.s	.ty
	move.w	d2,camy
	bra.s	.ty
.tyr:	addq.w	#3,camy
	cmp.w	#-3,d4
	ble.s	.ty
	move.w	d2,camy
.ty:	tst.w	d3
	bne.s	.tr
	addq.w	#1,touridx
.tr:	rts
	endif
	tst.w	camlock
	beq.s	.nlk
	move.w	v_ax,camx
	tst.w	lmode
	beq.s	.lkr
	move.w	camy,d0			; Flug: Kamera gleitet auf die Hoehe der Boss-Arena
	sub.w	v_ay,d0
	beq.s	.lkx
	bpl.s	.lku
	addq.w	#2,camy
	cmp.w	#-2,d0
	blt.s	.lkx
.lkr:	move.w	v_ay,camy
.lkx:	rts
.lku:	subq.w	#2,camy
	cmp.w	#2,d0
	bgt.s	.lkx
	move.w	v_ay,camy
	rts
.nlk:	tst.w	lmode
	beq.s	.free
	tst.w	v_flyfree		; 0.59: hohe Fluglevel - Kamera folgt dem Gleiter auch senkrecht
	bne.s	.ffree
	move.w	lv_camy,camy		; Fluglevel: gleichmaessig nach rechts
.fx:	move.w	camx,d0
	cmp.w	v_lwm,d0
	bge.s	.fend
	addq.w	#1,camx
	add.l	#16,hx
	rts
.fend:	move.w	#1,camlock
	rts
.ffree:	move.l	hy,d0			; Totzone: Gleiter zwischen Bildzeile 64 und 132
	asr.l	#4,d0
	move.w	d0,d1
	sub.w	camy,d1
	cmp.w	#64,d1
	bge.s	.ff1
	sub.w	#64,d0
	bra.s	.ff2
.ff1:	cmp.w	#132,d1
	ble.s	.fx
	sub.w	#132,d0
.ff2:	tst.w	d0
	bpl.s	.ff3
	moveq	#0,d0
.ff3:	cmp.w	v_lhm,d0
	ble.s	.ff4
	move.w	v_lhm,d0
.ff4:	move.w	d0,camy
	bra.s	.fx
.free:	tst.w	looktm			; 0.128 (soleil0815: "der Hebel - was macht der?"): oeffnet sich etwas ausserhalb des
	beq.s	.nlook			; Bildes, faehrt die Kamera hin, wartet und kommt zurueck
	bsr	cam_look
	rts
.nlook:	move.l	hx,d0
	asr.l	#4,d0
	add.w	#24-140,d0
	bpl.s	.c1
	moveq	#0,d0
.c1:	cmp.w	v_lwm,d0
	ble.s	.c2
	move.w	v_lwm,d0
.c2:	move.w	d0,camx
	; vertikal mit Totzone
	move.l	hy,d0
	asr.l	#4,d0
	move.w	d0,d1
	sub.w	camy,d1			; Bildschirm-y des Helden
	cmp.w	#56,d1
	bge.s	.v1
	sub.w	#56,d0
	move.w	d0,camy
	bra.s	.vc
.v1:	cmp.w	#120,d1
	ble.s	.vc
	sub.w	#120,d0
	move.w	d0,camy
.vc:	move.w	camy,d0
	bpl.s	.v2
	moveq	#0,d0
.v2:	cmp.w	v_lhm,d0
	ble.s	.v3
	move.w	v_lhm,d0
.v3:	move.w	d0,camy
	rts

;-----------------------------------------------------------------------------
; 0.128 Kamerafahrt: looktm > LOOKBACK -> zum Ziel (lookx/looky = Bildmitte), sonst zurueck zum Helden.
; 0.140 (soleil0815: "beim Hebel springt das Bild schnell, Grafikfehler, der Held steckt in einer Wand"): die Fahrt
; ist weich (hoechstens 6 Pixel je Bild, kurz vor dem Ziel langsamer) und der Rueckweg endet erst, wenn die
; Kamera wieder genau dort steht, wo sie ohne Fahrt stuende - kein Sprung am Ende (der Sprung liess beide Puffer
; neu aufbauen, verwarf die Sicherungen der Bobs und versetzte den Helden gegen die Wand).
LOOKBACK equ	45
; 0.141 (soleil0815: "der schwenkt durch den ganzen Bildschirm, so schnell, dass man nicht sieht, was aufging"): hoechstens
; 4 Pixel je Schritt, und die Haltezeit (looktm bis LOOKBACK) laeuft erst, wenn die Kamera am Ziel angekommen ist.
cam_look:
	cmp.w	#LOOKBACK,looktm
	ble.s	.back
	tst.w	lookarr			; erst am Ziel zaehlt die Haltezeit
	beq.s	.tg
	subq.w	#1,looktm
.tg:	move.w	lookx,d0
	sub.w	#160,d0
	move.w	looky,d1
	sub.w	#100,d1
	bra.s	.go
.back:	move.l	hx,d0			; Ziel wie die normale Kamera (waagerecht fest, senkrecht in der Totzone)
	asr.l	#4,d0
	add.w	#24-140,d0
	move.l	hy,d1
	asr.l	#4,d1
	move.w	d1,d2
	sub.w	camy,d2
	cmp.w	#56,d2
	bge.s	.b1
	sub.w	#56,d1
	bra.s	.go
.b1:	cmp.w	#120,d2
	ble.s	.b2
	sub.w	#120,d1
	bra.s	.go
.b2:	move.w	camy,d1			; schon in der Totzone: Hoehe bleibt
.go:	tst.w	d0
	bpl.s	.g1
	moveq	#0,d0
.g1:	cmp.w	v_lwm,d0
	ble.s	.g2
	move.w	v_lwm,d0
.g2:	tst.w	d1
	bpl.s	.g3
	moveq	#0,d1
.g3:	cmp.w	v_lhm,d1
	ble.s	.g4
	move.w	v_lhm,d1
.g4:	moveq	#0,d3			; d3 = noch unterwegs
	lea	camx,a0
	bsr.s	.step
	move.w	d1,d0
	lea	camy,a0
	bsr.s	.step
	cmp.w	#LOOKBACK,looktm
	bgt.s	.hin
	clr.w	lookarr
	tst.w	d3			; zurueck und angekommen: Fahrt beendet
	bne.s	.x
	clr.w	looktm
.x:	rts
.hin:	tst.w	d3			; hin: angekommen?
	bne.s	.x
	move.w	#1,lookarr
	rts
.step:	move.w	(a0),d2			; (a0) -> d0, weich: Abstand/6, mindestens 1, hoechstens 6 Pixel je Bild
	sub.w	d0,d2
	beq.s	.s9
	moveq	#1,d3
	move.w	d2,d4
	bpl.s	.s0
	neg.w	d4
.s0:	ext.l	d4
	divu.w	#8,d4
	tst.w	d4
	bne.s	.s2
	moveq	#1,d4
.s2:	cmp.w	#4,d4
	ble.s	.s3
	moveq	#4,d4
.s3:	tst.w	d2
	bmi.s	.s4
	sub.w	d4,(a0)
	rts
.s4:	add.w	d4,(a0)
.s9:	rts

;-----------------------------------------------------------------------------
; Copper-Zeiger: Scroll, Bitplanes, Sprites
update_display:
	addq.w	#1,frame
	move.w	camy,d0
	tst.w	shake
	beq.s	.ns
	subq.w	#1,shake
	move.w	shake,d1		; 0.89: Ausschlag nach Staerke - leichtes Beben 1 Pixel, nur grosse Treffer 3
	moveq	#1,d2
	cmp.w	#6,d1
	ble.s	.sha
	moveq	#2,d2
	cmp.w	#12,d1
	ble.s	.sha
	moveq	#3,d2
.sha:	btst	#1,d1
	beq.s	.sh1
	add.w	d2,d0
	bra.s	.sh2
.sh1:	sub.w	d2,d0
.sh2:	bpl.s	.sh3
	moveq	#0,d0
.sh3:	cmp.w	v_lhm,d0
	ble.s	.ns
	move.w	v_lhm,d0
.ns:	move.w	d0,dispy
	moveq	#0,d6			; BPLCON1
	; PF1 (Planes 1,3,5,7): Vordergrund
	; FMODE 5: Zeiger in 32-Pixel-Schritten (4 Byte, ausgerichtet), Feinscrollen 0..31 ueber BPLCON1
	move.w	camx,d0
	move.w	d0,d1
	add.w	#31,d1
	lsr.w	#5,d1
	lsl.w	#2,d1
	subq.w	#4,d1			; Byte-Versatz
	moveq	#32,d2
	move.w	d0,d3
	and.w	#31,d3
	sub.w	d3,d2
	and.w	#31,d2
	move.w	d2,d3
	and.w	#15,d3
	or.w	d3,d6			; PF1H2-5
	lsr.w	#4,d2
	moveq	#10,d3
	lsl.w	d3,d2
	or.w	d2,d6			; PF1H6-7
	move.w	dispy,d0
	mulu.w	#STRIDE,d0
	ext.l	d1
	add.l	d1,d0
	add.l	frontbuf,d0
	lea	copper+COP_GAMEPT,a0
	moveq	#3,d7
.p1:	swap	d0
	move.w	d0,2(a0)
	swap	d0
	move.w	d0,6(a0)
	add.l	#RBW,d0
	lea	16(a0),a0
	dbf	d7,.p1
	; PF2 (Planes 2,4,6,8): Hintergrund, halbe Geschwindigkeit
	move.w	camx,d0
	lsr.w	#1,d0
	move.w	d0,d1
	add.w	#31,d1
	lsr.w	#5,d1
	lsl.w	#2,d1
	subq.w	#4,d1
	moveq	#32,d2
	move.w	d0,d3
	and.w	#31,d3
	sub.w	d3,d2
	and.w	#31,d2
	move.w	d2,d3
	and.w	#15,d3
	lsl.w	#4,d3
	or.w	d3,d6			; PF2H2-5
	lsr.w	#4,d2
	moveq	#14,d3
	lsl.w	d3,d2
	or.w	d2,d6			; PF2H6-7
	move.w	dispy,d0
	lsr.w	#1,d0
	mulu.w	#STRIDE,d0
	ext.l	d1
	add.l	d1,d0
	add.l	#pf2buf+512,d0
	lea	copper+COP_GAMEPT+8,a0
	moveq	#3,d7
.p2:	swap	d0
	move.w	d0,2(a0)
	swap	d0
	move.w	d0,6(a0)
	add.l	#RBW,d0
	lea	16(a0),a0
	dbf	d7,.p2
	move.w	d6,copper+COP_BPLCON1+2

	tst.w	statshow		; 0.106: Bilanz-Tafel belegt die Sprites 0-4
	beq.s	.nstat
	rts
.nstat:
	; ---- Held: 2 attached Paare 32 Pixel breit (Sprites 0-3) ----
	move.w	heroframe,d0
	mulu.w	#FRAMEBYTES,d0
	lea	herogfx,a1
	add.l	d0,a1
	move.l	hx,d0
	asr.l	#4,d0
	sub.w	camx,d0
	add.w	#SPRX0,d0
	move.l	hy,d1
	asr.l	#4,d1
	sub.w	camy,d1
	add.w	#SPRY0,d1
	move.w	d1,d2
	add.w	#SPR_H,d2
	lea	copper+COP_SPR,a0
	moveq	#1,d7
.spr:	bsr	mkctl
	move.w	d3,4(a1)		; gerades Sprite: CTL (32-Bit-Format: POS,0,CTL,0)
	bset	#7,d3			; attached
	move.w	d3,SPRBYTES+4(a1)	; ungerades Sprite
	swap	d3
	move.w	d3,(a1)
	move.w	d3,SPRBYTES(a1)
	move.l	a1,d4
	swap	d4
	move.w	d4,2(a0)
	swap	d4
	move.w	d4,6(a0)
	add.l	#SPRBYTES,d4
	swap	d4
	move.w	d4,10(a0)
	swap	d4
	move.w	d4,14(a0)
	lea	2*SPRBYTES(a1),a1
	lea	16(a0),a0
	add.w	#32,d0
	dbf	d7,.spr
	; Blinken: Held ausblenden
	cmp.w	#4,gstate		; Sterbe-Sequenz / Game Over: Held unsichtbar
	bne.s	.ng4
	tst.w	lmode			; 0.109: zu Fuss sieht man ihn erst flackernd zusammensacken (death_seq),
	bne.s	.hidall			; ab Bild 24 ist die Ruestung zerplatzt
	cmp.w	#24,gtimer
	bge.s	.hidall
	btst	#1,gtimer+1
	bne.s	.hidall
	bra.s	.vis
.ng4:	cmp.w	#2,gstate
	beq.s	.hidall
	move.l	hx,d0			; 0.141 (soleil0815: "bei der Kamerafahrt steht der Held zweimal da / in der Wand"):
	asr.l	#4,d0			; liegt der Held ausserhalb des Bildes (Kamera schaut woanders hin), Sprites aus -
	sub.w	camx,d0			; sonst laufen die Sprite-Koordinaten ueber und er erscheint an falscher Stelle
	cmp.w	#-56,d0
	blt.s	.hidall
	cmp.w	#318,d0
	bgt.s	.hidall
	move.l	hy,d1
	asr.l	#4,d1
	sub.w	camy,d1
	cmp.w	#-SPR_H+4,d1
	blt.s	.hidall
	cmp.w	#GH-4,d1
	bgt.s	.hidall
	tst.w	exithide		; 0.103: im Aufzug
	bne.s	.hidall
	move.w	invuln,d0
	btst	#2,d0
	beq.s	.vis
.hidall:
	lea	copper+COP_SPR,a1
	move.l	#nullspr,d4
	moveq	#3,d7
.hid:	swap	d4
	move.w	d4,2(a1)
	swap	d4
	move.w	d4,6(a1)
	addq.l	#8,a1
	dbf	d7,.hid
.vis:
	; Sprite 4: Schuesse
	move.l	bulshown,d4
	swap	d4
	move.w	d4,2(a0)
	swap	d4
	move.w	d4,6(a0)
	rts

;-----------------------------------------------------------------------------
; Schuss-Sound auf Kanal 0
sound_tick:
	; 0.89 (soleil0815: "zu ueberladen" - Turrican hat genau das richtige Mass): mit Musik nur das Wesentliche
	; (Schuss, Explosion, Treffer, Extras, Warnungen); Kleinkram wie Schritt, Sprung/Landung, Kisten-Pling und
	; Treffer-Ticken nur bei Musik aus - dann ist es die volle Kulisse.
	tst.w	musq			; 0.94: auch in den Lauf-Leveln ohne Musik volle Kulisse
	bne.s	.full
	clr.w	sndjump
	clr.w	sndping
	clr.w	sndhit
.full:
	; ---- zweite Effektstimme (Kanal 1, rechts): Explosionen, Gegnerschuesse, Treffer ----
	tst.w	sfxbusy2
	beq.s	.v2a
	subq.w	#1,sfxbusy2
.v2a:	tst.w	sndstone		; 0.123: rissige Felswand - Steinschlag je Treffer, beim Bruch prasselnde Brocken
	beq.s	.v2st
	move.w	sndstone,d0
	clr.w	sndstone
	subq.w	#2,d0
	bne.s	.v2s1
	lea	stonebsnd,a0		; Bruch geht allem auf Kanal 1 vor
	move.w	#STONEBLEN/2,d1
	move.w	#322,d2
	moveq	#60,d3
	move.w	#26,sfxbusy2
	bsr	.play2
	bra	.v2x
.v2s1:	cmp.w	#6,sfxbusy2		; Treffer nur, wenn nichts Wichtigeres klingt
	bgt.s	.v2st
	lea	stonehsnd,a0
	move.w	#STONEHLEN/2,d1
	move.w	#322,d2
	moveq	#44,d3
	bsr	.soft
	move.w	#4,sfxbusy2
	bsr	.play2
	bra	.v2x
.v2st:	tst.w	snddoom			; 0.89: der Boss naht - tiefes Grollen aus der Erde
	beq.s	.v2o
	clr.w	snddoom
	clr.w	sndefire
	clr.w	sndhit
	lea	doomsnd,a0
	move.w	#DOOMLEN/2,d1
	move.w	#600,d2
	moveq	#38,d3			; 0.110 Lautheit (soleil0815: "alles normalisieren")
	move.w	#76,sfxbusy2
	bsr	.play2
	bra	.v2x
.v2o:	tst.w	sndroar			; Rang 0: Boss-Gebruell (Auftritt, Phasenwechsel)
	beq.s	.v2r
	clr.w	sndroar
	clr.w	sndwarn
	clr.w	sndefire
	clr.w	sndhit
	lea	bsndbuf+8,a0		; 0.86: Stimme des Bosses dieses Levels (soleil0815s Gemini-Klaenge)
	move.w	bsndbuf,d1
	move.w	#322,d2
	moveq	#64,d3
	move.w	#44,sfxbusy2
	bsr	.play2
	bra	.v2x
.v2r:	tst.w	sndbdie			; 0.86: Boss stirbt - sein Todesschrei
	beq.s	.v2d
	clr.w	sndbdie
	clr.w	sndwarn
	clr.w	sndefire
	clr.w	sndhit
	clr.w	boomstate
	lea	bsndbuf+8,a0
	moveq	#0,d0
	move.w	bsndbuf,d0
	add.w	bsndbuf+2,d0
	add.l	d0,d0
	add.l	d0,a0
	move.w	bsndbuf+4,d1
	move.w	#322,d2
	moveq	#64,d3
	move.w	#50,sfxbusy2
	bsr	.play2
	bra	.v2x
.v2d:	tst.w	sndwarn			; Rang 1: Warnton vor einem Boss-Angriff - geht nie verloren
	beq.s	.v2k
	clr.w	sndwarn
	tst.w	lmode			; 0.96 (soleil0815): zu Fuss kein alter Warnton mehr - 0.97: dafuer zwei weiche
	bne.s	.v2t			; Glocken, damit man jeden Angriff kommen hoert (Bosse lesbar)
	clr.w	sndefire
	clr.w	sndhit
	lea	musbufA+DC_TELL,a0
	move.w	#DC_TELLLEN,d1
	move.w	#428,d2
	moveq	#40,d3
	move.w	#10,sfxbusy2
	bsr	.play2
	bra	.v2x
.v2t:
	clr.w	sndefire
	clr.w	sndhit
	lea	warnsnd,a0
	move.w	#WARNLEN/2,d1
	move.w	#214,d2
	moveq	#50,d3			; 0.110 Lautheit (soleil0815: "alles normalisieren")
	move.w	#11,sfxbusy2
	bsr	.play2
	bra	.v2x
.v2k:	tst.w	boomstate		; Rang 2: Explosion (aber nicht ueber einen laufenden Warnton)
	beq.s	.v2b
	cmp.w	#2,boomstate		; 0.87: kleine Explosion - eigener kurzer Klang, etwas leiser
	bne.s	.bbig
	clr.w	boomstate
	clr.w	sndhit
	cmp.w	#6,sfxbusy2
	bgt	.v2x
	lea	sboomsnd,a0
	move.w	#SBOOMLEN/2,d1
	move.w	#214,d2
	moveq	#54,d3			; 0.88: soleil0815s Explosion, leichter (weniger Bass, kuerzer)
	move.w	#10,sfxbusy2
	bsr	.play2
	bra	.v2x
.bbig:	clr.w	boomstate
	clr.w	sndefire
	clr.w	sndhit
	lea	boomsnd,a0
	move.w	#BOOMLEN/2,d1
	move.w	boomper,d2		; Tonhoehe wechselt (Kettenexplosionen klingen nicht alle gleich)
	bne.s	.bp
	move.w	#214,d2
	cmp.w	#2,bstate		; Boss zerfaellt: jede Explosion der Kette in anderer Tonhoehe
	bne.s	.bp
	move.w	frame,d2
	lsr.w	#2,d2
	and.w	#3,d2
	lsl.w	#5,d2
	add.w	#170,d2
.bp:	clr.w	boomper
	moveq	#48,d3			; 0.110 Lautheit (soleil0815: "alles normalisieren")
	move.w	#20,sfxbusy2
	bsr	.play2
	bra.s	.v2x
.v2b:	tst.w	sndflame		; 0.81: Feuerduese faucht (eigener Klang, nicht der Gegnerschuss)
	beq.s	.v2f
	clr.w	sndflame
	cmp.w	#10,sfxbusy2
	bgt	.v2x
	lea	flamesnd,a0
	move.w	#FLAMELEN/2,d1
	move.w	#214,d2
	moveq	#32,d3			; 0.110 Lautheit (soleil0815: "alles normalisieren")
	bsr	.soft
	move.w	#18,sfxbusy2
	bsr	.play2
	bra	.v2x
.v2f:	tst.w	sndefire		; Rang 3: Gegnerschuss, im Bosskampf der schwere
	beq.s	.v2c
	clr.w	sndefire
	cmp.w	#10,sfxbusy2
	bgt.s	.v2x
	lea	efiresnd,a0
	move.w	#EFIRELEN/2,d1
	moveq	#52,d3
	bsr	.soft
	move.w	#7,sfxbusy2
	move.w	#214,d2
	cmp.w	#1,bstate
	bne.s	.v2e
	lea	bsndbuf+8,a0		; 0.86: Angriffsklang des Bosses dieses Levels
	moveq	#0,d0
	move.w	bsndbuf,d0
	add.l	d0,d0
	add.l	d0,a0
	move.w	bsndbuf+2,d1
	move.w	#322,d2
	moveq	#62,d3
	move.w	#12,sfxbusy2
.v2e:	bsr	.play2
	bra	.v2x
.v2c:	tst.w	sndping			; 0.87: Schuss auf Kiste - leises Pling (nur wenn der Kanal frei ist)
	beq.s	.v2p
	clr.w	sndping
	tst.w	sfxbusy2
	bne.s	.v2p
	lea	pingsnd,a0
	move.w	#PINGLEN/2,d1
	move.w	#214,d2
	moveq	#30,d3
	move.w	#3,sfxbusy2
	bsr	.play2
	bra	.v2x
.v2p:	tst.w	sndhit
	beq.s	.v2x
	clr.w	sndhit
	tst.w	sfxbusy2
	bne.s	.v2x
	lea	hitsnd,a0
	move.w	#HITLEN/2,d1
	move.w	#322,d2
	moveq	#46,d3
	move.w	#3,sfxbusy2
	bsr	.play2
.v2x:
	; ---- erste Effektstimme (Kanal 0, links): Held, Waffen, Extras, Sprache ----
	tst.w	pickecho
	beq.s	.s9
	subq.w	#1,pickecho
.s9:	tst.w	sfxbusy
	beq.s	.s0
	subq.w	#1,sfxbusy
.s0:	tst.w	voicebusy
	beq.s	.s1
	subq.w	#1,voicebusy
.s1:	tst.w	sndscream		; 0.109: Sterbeschrei (soleil0815s Aufnahme) geht allem vor
	beq.s	.nscr
	clr.w	sndscream
	clr.w	sndvoice
	clr.w	sndpick
	clr.w	boomstate
	clr.w	sndstate
	clr.w	sndlas
	lea	screamsnd,a0
	move.w	#SCREAMLEN/2,d1
	move.w	#428,d2
	moveq	#64,d3
	move.w	#40,sfxbusy
	move.w	#40,voicebusy
	bsr	.play
	bra	.mus
.nscr:	move.w	sndvoice,d0		; Sprachausgabe hat Vorrang vor allem anderen
	beq.s	.nv
	clr.w	sndvoice
	clr.w	sndpick
	clr.w	boomstate
	clr.w	sndstate
	clr.w	sndlas
	cmp.w	#NSPEECH,d0
	bhi.s	.nv
	subq.w	#1,d0
	lsl.w	#3,d0
	lea	speechtab,a1
	add.w	d0,a1
	lea	speechsnd,a0
	add.l	(a1)+,a0
	move.w	(a1)+,d1
	beq.s	.nv
	move.w	(a1),voicebusy
	move.w	(a1),sfxbusy
	move.w	#SPEECH_PER,d2
	moveq	#64,d3
	bsr	.play
	bra	.mus
.nv:	tst.w	voicebusy		; waehrend der Ansage keine anderen Effekte
	beq.s	.nvb
	clr.w	boomstate
	clr.w	sndpick
	clr.w	sndlas
	clr.w	sndstate
	bra	.mus
.nvb:
	tst.w	sndfund			; 0.95: soleil0815s Fundklang (Faehigkeits-Kapsel)
	beq.s	.nfu
	clr.w	sndfund
	clr.w	sndpick
	clr.w	sndstate
	lea	musbufA+DC_FUND,a0
	move.w	#DC_FUNDLEN,d1
	move.w	#428,d2
	moveq	#64,d3
	move.w	#16,sfxbusy
	bsr	.play
	bra	.mus
.nfu:	lea	.mvs(pc),a1		; 0.96: soleil0815s Klaenge fuer Dash und Haken (leise, im Musikpuffer A)
.mv0:	move.l	(a1)+,d0
	beq.s	.mvx
	move.l	d0,a2
	tst.w	(a2)
	bne.s	.mv1
	lea	12(a1),a1
	bra.s	.mv0
.mv1:	clr.w	(a2)
	clr.w	sndstate
	move.l	(a1)+,a0
	move.w	(a1)+,d1
	move.w	#428,d2
	move.w	(a1)+,d3
	move.w	(a1)+,sfxbusy
	addq.l	#2,a1
	bsr	.play
	bra	.mus
.mvs:	dc.l	snddash,musbufA+DC_DASH
	dc.w	DC_DASHLEN,30,14,0
	dc.l	sndhook,musbufA+DC_HOOK
	dc.w	DC_HOOKLEN,30,10,0
	dc.l	sndclaw,musbufA+DC_CLAW
	dc.w	DC_CLAWLEN,34,6,0
	dc.l	sndrip,musbufA+DC_RIP
	dc.w	DC_RIPLEN,52,14,0
	dc.l	sndball,musbufA+DC_BALL		; 0.106: eigene Klaenge - Kugel, Schutzschild, Gegner
	dc.w	DC_BALLLEN,34,10,0
	dc.l	sndaegis,musbufA+DC_AEGIS
	dc.w	DC_AEGISLEN,40,14,0
	dc.l	sndslam,musbufA+DC_SLAM
	dc.w	DC_SLAMLEN,56,14,0
	dc.l	sndhiss,musbufA+DC_HISS
	dc.w	DC_HISSLEN,36,12,0
	dc.l	sndgrowl,musbufA+DC_GROWL
	dc.w	DC_GROWLLEN,44,10,0
	dc.l	sndraise,musbufA+DC_RAISE
	dc.w	DC_RAISELEN,34,8,0
	dc.l	sndspit,musbufA+DC_SPIT
	dc.w	DC_SPITLEN,38,6,0
	dc.l	0
.mvx:	tst.w	sndsecret		; 0.86: geheimer Raum - Fanfare hat Vorrang
	beq.s	.nsc
	clr.w	sndsecret
	clr.w	sndpick
	clr.w	sndstate
	lea	secretsnd,a0
	move.w	#SECRETLEN/2,d1
	move.w	#322,d2
	moveq	#40,d3			; 0.110 Lautheit (soleil0815: "alles normalisieren")
	move.w	#40,sfxbusy
	bsr	.play
	bra	.mus
.nsc:	tst.w	sndhurt			; Held getroffen
	beq.s	.pk
	clr.w	sndhurt
	clr.w	sndstate
	lea	hurtsnd,a0
	move.w	#HURTLEN/2,d1
	move.w	#322,d2
	moveq	#64,d3
	move.w	#14,sfxbusy
	bsr	.play
	bra	.mus
.pk:	move.w	sndpick,d0		; Extras: 1 = Kristall, 2 = Waffe/Satellit/Leben/Energie, 3 = Datentafel
	beq.s	.las
	clr.w	sndpick
	clr.w	sndstate

	cmp.w	#18,sfxbusy
	bgt	.mus
	cmp.w	#3,d0			; 0.149 (soleil0815: "Tafel klingt wie ein Kristall"): eigener Ton
	bne.s	.pk0
	lea	tabsnd,a0
	move.w	#TABLEN/2,d1
	move.w	#644,d2			; 5,5 kHz
	moveq	#38,d3			; 0.150: ruhiger, tiefer Bildschirm-Ton statt Pling
	move.w	#20,sfxbusy
	bsr	.play
	bra	.mus
.pk0:	cmp.w	#2,d0
	blt.s	.pk1
	lea	powsnd,a0
	move.w	#POWLEN/2,d1
	move.w	#322,d2
	moveq	#60,d3
	move.w	#17,sfxbusy
	bsr.s	.play
	bra.s	.mus
.pk1:	cmp.w	#10,sfxbusy
	bgt.s	.mus
	lea	picksnd,a0
	move.w	#PICKLEN/2,d1
	move.w	#322,d2
	moveq	#34,d3			; 0.95: soleil0815s Kristall mit Echo, dezent
	bsr	.soft
	move.w	#5,sfxbusy
	move.w	#PICKLEN*50/11000,pickecho	; 0.99 (soleil0815: Landung verschluckt das Echo): so lange kein Schritt
	bsr.s	.play
	bra.s	.mus
.las:	tst.w	sndchg			; aufgeladener Doppelstrahl
	beq.s	.las1
	move.w	sndchg,d0		; 0.127: im Flug = Groesse der Plasmakugel
	clr.w	sndchg
	clr.w	sndstate
	clr.w	sndlas
	lea	chargesnd,a0
	move.w	#CHARGELEN/2,d1
	move.w	#214,d2
	moveq	#50,d3			; 0.110 Lautheit (soleil0815: "alles normalisieren")
	cmp.w	#2,d0			; 0.127: Plasmakugel (2..4 = Groesse 1..3) - je groesser, desto tiefer und schwerer
	blt.s	.lcp
	mulu.w	#40,d0
	move.w	#160,d2
	add.w	d0,d2
	moveq	#64,d3
.lcp:
	move.w	#18,sfxbusy
	bsr	.play
	bra	.mus
.las1:	tst.w	sndpod			; Pod wechselt die Seite
	beq.s	.las2
	clr.w	sndpod
	cmp.w	#12,sfxbusy
	bgt	.mus
	lea	podsnd,a0
	move.w	#PODLEN/2,d1
	move.w	#214,d2
	moveq	#56,d3
	move.w	#7,sfxbusy
	bsr	.play
	bra	.mus
.las2:	tst.w	sndarc			; 0.92: Kettenblitz - soleil0815s Knistern
	beq.s	.las3
	clr.w	sndarc
	clr.w	sndlas
	clr.w	sndstate
	lea	arcsnd,a0
	move.w	#ARCLEN/2,d1
	move.w	#322,d2			; 0.104: neuer Klang, 11 kHz
	moveq	#31,d3			; 0.110 Lautheit (soleil0815: "alles normalisieren")
	move.w	#26,sfxbusy
	bsr	.play
	bra	.mus
.las3:	tst.w	sndlas
	beq.s	.shot
	clr.w	sndlas
	clr.w	sndstate
	cmp.w	#14,sfxbusy
	bgt	.mus
	lea	lassnd,a0
	move.w	#LASLEN/2,d1
	move.w	#322,d2			; 0.104: neuer Klang, 11 kHz
	moveq	#17,d3			; 0.110 (soleil0815: "Laser viel, viel zu laut"): Lautheit wie die anderen Waffen
	move.w	#6,sfxbusy
	bsr	.play
	bra	.mus
.shot:
.sj:	move.w	sndjump,d0		; 1 = Sprung, 2 = Landung
	beq.s	.sc
	clr.w	sndjump
	cmp.w	#1,d0			; 0.89b (soleil0815): beim Springen nur das Aufkommen, kein Absprung-Ton
	beq	.mus
	cmp.w	#12,sfxbusy
	bgt	.mus
	tst.w	pickecho		; 0.99: Landung auf einem Kristall verschluckt nicht mehr dessen Echo
	bne	.mus
	lea	jumpsnd,a0
	move.w	#JUMPLEN/2,d1
	moveq	#54,d3
	cmp.w	#2,d0
	bne.s	.sj1
	lea	landsnd,a0
	move.w	#LANDLEN/2,d1
	moveq	#22,d3			; 0.108: soleil0815s Aufnahme (normalisiert) - leise, aber hoerbar
.sj1:	move.w	#214,d2
	move.w	#7,sfxbusy
	bsr	.play
	bra	.mus
.sc:	tst.w	sndcore			; Schwachstelle getroffen: tiefer Schlag
	beq.s	.sc1
	clr.w	sndcore
	clr.w	sndstate
	cmp.w	#6,sfxbusy
	bgt	.mus
	lea	coresnd,a0
	move.w	#CORELEN/2,d1
	move.w	#214,d2
	moveq	#64,d3
	move.w	#5,sfxbusy
	bsr	.play
	bra	.mus
.sc1:	tst.w	sndbnc			; 0.103: Rebound-Kugel prallt ab - "Klonk"
	beq.s	.sc2
	clr.w	sndbnc
	cmp.w	#4,sfxbusy
	bgt.s	.sc2
	clr.w	sndstate
	lea	bouncesnd,a0
	move.w	#BOUNCELEN/2,d1
	move.w	#322,d2
	moveq	#30,d3			; 0.110 Lautheit (soleil0815: "alles normalisieren")
	bsr	.soft
	move.w	#7,sfxbusy
	bsr	.play
	bra	.mus
.sc2:	tst.w	sndclink		; Panzerung getroffen: "Klonk" (vor dem Schuss)
	beq.s	.sh2
	move.w	sndclink,d0
	clr.w	sndclink
	clr.w	sndstate
	cmp.w	#6,sfxbusy
	bgt.s	.mus
	lea	clinksnd,a0
	move.w	#CLINKLEN/2,d1
	move.w	#322,d2
	moveq	#56,d3
	cmp.w	#4,d0			; 0.159: Ansage-Toene der Bosse - 4 JUMP! (hoeher), 5 FIND GAP! (tiefer), 6 AMBUSH! (hell)
	blt.s	.sc5
	move.w	.sctn-8(pc,d0.w*2),d2
	moveq	#50,d3
	bra.s	.sc3
.sctn:	dc.w	520,940,400
.sc5:	subq.w	#2,d0			; 0.108 (soleil0815: "Geplingel beim Boss"): Bosspanzer = tiefer, dumpfer Schlag
	bne.s	.sc4			; (eine Oktave und mehr tiefer statt hellem Klonk)
	move.w	#700,d2
	moveq	#50,d3
	bra.s	.sc3
.sc4:	subq.w	#1,d0			; 0.127: 3 = trockenes Klicken (Gewehr ohne Energie im Tal): kurz, hoch, leise
	bne.s	.sc3
	move.w	#CLINKLEN/8,d1
	move.w	#190,d2
	moveq	#28,d3
.sc3:
	bsr	.soft
	move.w	#10,sfxbusy		; 0.89: Panzerungs-Klonk hoechstens 5x je Sekunde
	bsr.s	.play
	bra.s	.mus
.sh2:	tst.w	sndstate
	beq.s	.mus
	clr.w	sndstate
	tst.w	sfxbusy			; der Dauerfeuer-Ton unterbricht nie einen anderen Effekt
	bne.s	.mus
	tst.w	lmode			; 0.127 (soleil0815, Sky Raid: "der Ton passt nicht zu den Schuessen"): im Flug
	bne.s	.sh3			; jeder sichtbare Schuss sein Ton
	tst.w	musq			; 0.89: mit Musik nur jeder zweite Schuss hoerbar und leiser - das Dauerfeuer
	bne.s	.sh3			; rattert sonst ununterbrochen ueber alles (Vergleich mit Turrican 3)
	eor.w	#1,shotalt
	bne.s	.mus
.sh3:	move.w	wtype,d2		; 0.103: jede Waffe ihr eigener Klang (Streuschuss, Laser, Welle, Rebound, Rakete)
	lsl.w	#3,d2
	lea	.shtab(pc),a0
	add.w	d2,a0
	move.w	4(a0),d1
	move.w	6(a0),d2
	move.l	(a0),a0
	move.w	wtype,d0		; 0.110 (soleil0815: "Grundwaffe auch ganz schoen laut"): je Waffe eigene Lautstaerke,
	moveq	#0,d3			; gemessen auf gleiche Lautheit (Grundwaffe 32, Welle 28, Rebound 17, Rakete 20)
	move.b	.shvol(pc,d0.w),d3
	cmp.w	#2,wtype		; 0.109: Welle - jeder Schuss schwingt etwas anders (Tonhoehe +-)
	bne.s	.sh5
	move.w	rnd,d0
	and.w	#15,d0
	subq.w	#8,d0
	add.w	d0,d2
	bra.s	.sh5
.shvol:	dc.b	32,17,28,17,20,0
.sh5:	tst.w	wtype			; 0.108 (soleil0815: "man soll hoeren, dass die Waffe staerker ist"): Grundwaffe je
	bne.s	.sh4			; Ausbaustufe tiefer und lauter (Stufe 1: 11 kHz, 2: 9,8 kHz, 3: 8,8 kHz)
	tst.w	lmode			; 0.127 (soleil0815: "Einzelschuss zu wuchtig"): im Flug leicht und kurz, mit jeder
	beq.s	.sh6			; Stufe voller (laenger, tiefer, lauter)
	move.w	weaplvl,d0
	subq.w	#1,d0
	bpl.s	.sf0
	moveq	#0,d0
.sf0:	cmp.w	#2,d0
	ble.s	.sf1
	moveq	#2,d0
.sf1:	add.w	d0,d0
	move.w	.flen(pc,d0.w),d1
	move.w	.fper(pc,d0.w),d2
	lsr.w	#1,d0
	move.b	.fvol(pc,d0.w),d3
	bsr	.soft
	move.w	#3,sfxbusy		; Dauerfeuer alle 4 Bilder: jeder Schuss klingt
	bsr	.play
	bra	.mus
.flen:	dc.w	SHOTLEN/2,SHOTLEN/2,SHOTLEN/2		; 0.128 (soleil0815: "klingt nur noch wie ein Knacken"): wieder
.fper:	dc.w	322,340,358				; der ganze Schuss wie zu Fuss (11 kHz) - je Stufe tiefer
.fvol:	dc.b	34,38,42,0				; und etwas lauter
.sh6:	move.w	weaplvl,d0
	subq.w	#1,d0
	ble.s	.sh4
	mulu.w	#39,d0
	add.w	d0,d2
	moveq	#36,d3
	cmp.w	#3,weaplvl
	blt.s	.sh4
	moveq	#40,d3
.sh4:	bsr	.soft
	move.w	#6,sfxbusy
	bsr.s	.play
	bra.s	.mus
	cnop	0,2
.shtab:	dc.l	shotsnd			; 0.104: alle Waffen 11 kHz (wsfx.py); Laser hat seinen eigenen Weg (lassnd)
	dc.w	SHOTLEN/2,322
	dc.l	lassnd
	dc.w	LASLEN/2,322
	dc.l	wshotsnd
	dc.w	WSHOTLEN/2,322
	dc.l	rshotsnd
	dc.w	RSHOTLEN/2,322
	dc.l	mshotsnd
	dc.w	MSHOTLEN/2,322
.mus:
	tst.w	musirq			; 0.144: im Spiel spielt der Bildwechsel-Interrupt die Musik (gleichmaessig)
	bne	.mx
	moveq	#0,d0			; 0.131 (soleil0815: "die Musik wurde langsamer"): die Musik laeuft nach dem Bildtakt
	move.b	$bfe801,d0		; der Hardware (die CIA-A-Uhr zaehlt die Bildwechsel), nicht nach den Durchlaeufen
	move.w	d0,d1			; der Spielschleife - faellt ein Bild aus, holt sie den Schritt nach
	sub.w	mustod,d0
	and.w	#255,d0
	beq.s	.mz
	clr.w	muszero
	cmp.w	#3,d0			; mehr als 3 Bilder (Laden, Pausenbild): nicht nachholen, neu anknuepfen
	bls.s	.ma
	move.w	d1,mustod
	moveq	#1,d0
	bra.s	.m2
.ma:	add.w	d0,mustod		; genau so viele Schritte wie Bildwechsel
	and.w	#255,mustod
	bra.s	.m2
.mz:	addq.w	#1,muszero		; Uhr steht (zweimal kein Bildwechsel): wie bisher ein Schritt je Durchlauf
	cmp.w	#2,muszero
	blt.s	.mx
	move.w	#2,muszero
	moveq	#1,d0
.m2:
	ifd	MUSCHK
	addq.w	#1,mustk
	endif
	subq.w	#1,d0
	beq	mus_tick
	move.w	d0,-(sp)
	bsr	mus_tick
	move.w	(sp)+,d0
	bra.s	.m2
.mx:	rts
; 0.89: mit laufender Musik etwas leiser (3/4), damit Musik und Effekte zusammen klingen
.soft:	tst.w	musq
	bne.s	.sf
	move.w	d3,d0
	lsr.w	#2,d0
	sub.w	d0,d3
.sf:	rts
; Effekt auf Kanal 0 starten: a0 Sample, d1 Laenge (Woerter), d2 Periode, d3 Lautstaerke
.play:	move.l	d0,-(sp)		; 0.89b: so lange gehoert Kanal 0 dem Effekt (Musik wartet, schneidet nicht ab)
	move.w	d1,d0
	mulu.w	d2,d0
	divu.w	#35469,d0
	addq.w	#2,d0
	cmp.w	musblk0,d0
	bls.s	.pb0
	move.w	d0,musblk0
.pb0:	move.l	(sp)+,d0
	move.w	#$0001,DMACON(a6)
	move.l	a0,$a0(a6)
	move.w	d1,$a4(a6)
	move.w	d2,$a6(a6)
	move.w	d3,$a8(a6)
	bsr	wait2lines
	move.w	#$8001,DMACON(a6)
	bsr	wait2lines
	move.l	#silence,$a0(a6)	; danach Stille wiederholen
	move.w	#1,$a4(a6)
	rts

; Effekt auf Kanal 1 starten (wie .play)
.play2:	move.l	d0,-(sp)		; 0.89b: Kanal 1 gehoert dem Effekt, bis er ausgeklungen ist
	move.w	d1,d0
	mulu.w	d2,d0
	divu.w	#35469,d0
	addq.w	#2,d0
	cmp.w	musblk1,d0
	bls.s	.pb1
	move.w	d0,musblk1
.pb1:	move.l	(sp)+,d0
	move.w	#$0002,DMACON(a6)
	move.l	a0,$b0(a6)
	move.w	d1,$b4(a6)
	move.w	d2,$b6(a6)
	move.w	d3,$b8(a6)
	bsr	wait2lines
	move.w	#$8002,DMACON(a6)
	bsr	wait2lines
	move.l	#silence,$b0(a6)
	move.w	#1,$b4(a6)
	rts

memsrc:		dc.l	0		; 0.91: <>0 = file_read liest aus dem Speicher
fcpool:		dc.l	0		; 0.119: Dateivorrat im Zusatzspeicher (0 = keiner)
fcsize:		dc.l	0
fcfree:		dc.l	0
fcend:		dc.l	0
fccnt:		dc.w	0
fcuse:		dc.w	0
	ifd	FCTEST
fctcnt:		dc.w	0
	endif
fctab:		ds.b	FCMAX*FCENT
rawptr:		dc.l	0
rawlen:		dc.l	0
rawload:	dc.w	0
musint:	dc.l	0,0
	dc.b	2,0			; NT_INTERRUPT, Prioritaet 0
	dc.l	musintname,0,musint_code
musintname:	dc.b	"LostHero music",0
	even
; 0.140 (soleil0815: "Spiel verlassen"): lief beim Start keine Workbench (Bootdiskette, Festplatten-Start, Mac-App),
; gibt es nichts, wohin das Spiel zurueckkehren koennte - QUIT zeigt dann den Hinweis auf einen Neustart.
boot_kind:
	tst.b	wbstart
	seq	floppyboot+1
	and.w	#1,floppyboot
	ifd	TQUIT			; Testfassung: so tun, als liefe die Workbench (QUIT beendet wirklich)
	clr.w	floppyboot
	endif
	rts

; 0.140: QUIT im Titelmenue - Bild ist schon ausgeblendet; zurueck auf die Startebene und das System wiederherstellen
quit_title:
	move.l	initsp,sp
	bra	quit

dosname:	dc.b	"dos.library",0
	even
gfxname:	dc.b	"graphics.library",0
	even

	include	"game.s"
	section	code,code
	include	"tilemap.s"
	include	"music.s"
	include	"atmo.s"		; 0.87: Hintergrundgeraeusche bei Musik aus
	include	"fade.s"		; 0.87: weiche Levelblenden
	include	"screens.s"
	include	"mv.s"			; 0.93: Metroidvania-Faehigkeiten, Kapseln, Sperren (Variablen im BSS)
	include	"map.s"		; 0.98: Hinweispfeil, Pause, Pausenfeld-Hilfen (0.125: Karte entfernt)
	ifd	CD32
	include	"cd32.s"		; 0.160: Musik von der CD
	endif
	ifd	DBGEXC
dbg_vbr:	movec	vbr,d0
	rte
dbg_tab:	dc.l	dbg2,dbg3,dbg4,dbg5,dbg6,dbg7,dbg8,dbg9,dbg10,dbg11
dbg2:	moveq	#2,d7
	bra.s	dbgc
dbg3:	moveq	#3,d7
	bra.s	dbgc
dbg4:	moveq	#4,d7
	bra.s	dbgc
dbg5:	moveq	#5,d7
	bra.s	dbgc
dbg6:	moveq	#6,d7
	bra.s	dbgc
dbg7:	moveq	#7,d7
	bra.s	dbgc
dbg8:	moveq	#8,d7
	bra.s	dbgc
dbg9:	moveq	#9,d7
	bra.s	dbgc
dbg10:	moveq	#10,d7
	bra.s	dbgc
dbg11:	moveq	#11,d7
dbgtrap:	move.l	(sp)+,d7
dbgc:	move.l	2(sp),d6
	lea	CUSTOM,a6
	move.w	#$7fff,INTENA(a6)
	move.w	#$7fff,DMACON(a6)
	move.w	#$0200,$100(a6)
	sub.l	#dbg_tab,d6
.lp:	move.l	VPOSR(a6),d0
	lsr.l	#8,d0
	and.w	#$1ff,d0
	sub.w	#44,d0
	bmi.s	.r
	ext.l	d0
	divu.w	#24,d0
	cmp.w	#9,d0
	bhs.s	.r
	move.w	d7,d1
	tst.w	d0
	beq.s	.c
	move.w	d0,d2
	lsl.w	#2,d2
	moveq	#32,d3
	sub.w	d2,d3
	move.l	d6,d1
	lsr.l	d3,d1
.c:	and.w	#15,d1
	mulu.w	#$111,d1
	move.w	d1,COLOR00(a6)
	bra.s	.lp
.r:	move.w	#$f00,COLOR00(a6)
	bra.s	.lp
	endif
	include	"panel.s"		; 0.96: Erklaer-Tafel
	include	"hiscore.s"		; 0.164: Bestenliste (statt der Erfolge)
	include	"tal.s"			; 0.126: Raetsel im Tal, Held ohne Waffe
	include	"deco.s"		; 0.94: Stimmungs-Deko (Dampf, Funken, Glut, Tropfen, Sporen, Fledermaus)

;=============================================================================
	section	vars,bss
gfxbase:	ds.l	1
oldview:	ds.l	1
oldcop:		ds.l	1
dosbase:	ds.l	1
	ifd	TESTSEQ
spacedown:	ds.w	1
	endif
vbtot:		ds.w	1
mustod:		ds.w	1		; 0.131: letzter Stand der CIA-A-Uhr (Musiktakt)
muszero:	ds.w	1
	ifd	TDMG
tdmgc:		ds.w	1
	endif
	ifd	MUSCHK
mustk:		ds.w	1
	endif
	ifd	TESTSEQ
podkey:		ds.w	1
arckey:		ds.w	1		; 0.89b: Taste fuer den Kettenblitz
	endif
podlatch:	ds.w	1
firelatch:	ds.w	1		; 0.123: B im Flug gehalten (Ladeschuss wie R-Type)
lvhdr:		ds.l	2
oldlof:		ds.l	1
curcop:		ds.l	1		; 0.160: aktive Copperliste (gesetzt, wo COP1LC geschrieben wird)
bgmusic:	ds.w	1
pickecho:	ds.w	1
oldwinptr:	ds.l	1
altdisk:	ds.w	1
snddoom:	ds.w	1		; 0.89: Boss naht (Grollen)
musblk0:	ds.w	1		; 0.89b: Bilder, bis der Effekt auf Kanal 0 ausgeklungen ist
musblk1:	ds.w	1		; 0.89b: dasselbe fuer Kanal 1
shotalt:	ds.w	1		; 0.89: mit Musik nur jeder zweite Schuss hoerbar
ldmsg:		ds.w	1		; 0.63: angezeigter Ladetext
altbuf:		ds.b	64
wbmsg:		ds.l	1
initsp:		ds.l	1		; 0.140: Stapel beim Start (QUIT im Titel)
wbstart:	ds.b	1		; 0.140: aus der Workbench gestartet ($ff)
		ds.b	1
floppyboot:	ds.w	1		; 0.140: von Diskette gebootet (kein Zurueck - QUIT zeigt Neustart-Hinweis)
oldintena:	ds.w	1
olddma:		ds.w	1
hx:		ds.l	1
hy:		ds.l	1
safex:		ds.l	1
safey:		ds.l	1
camy:		ds.w	1
vx:		ds.w	1
vy:		ds.w	1
facing:		ds.w	1
onground:	ds.w	1
animframe:	ds.w	1
animacc:	ds.w	1
heroframe:	ds.w	1
tseqon:		ds.w	1		; 0.138: Durchspiel-Test aktiv
tseqf:		ds.w	1
aimt:		ds.w	1		; 0.134: Bilder mit angelegtem Gewehr im Stehen
cooldown:	ds.w	1
wavflip:	ds.w	1
jumplatch:	ds.w	1
dbljump:	ds.w	1
inp:		ds.w	1
rawinp:		ds.w	1
diff:		ds.w	1
lasttod:	ds.w	1
	ifd	PROF2
pt0:		ds.w	1
profmx:		ds.w	6
psum:		ds.l	5
	endif
ovltod:		ds.w	1		; 0.131: CIA-Bildzaehler beim letzten Durchlauf
ovlt:		ds.w	1
bulbobn:	ds.w	1		; 0.132
bulact:		ds.w	1		; 0.132: Schuesse unterwegs (letztes Bild)
satfc:		ds.w	1		; 0.132: Schusszaehler der Satelliten (Flug)
satrr:		ds.w	1		; 0.132: welcher Satellit ist dran		; 0.131: Bilder mit knappem Blitter-Budget
	ifd	PLOAD
ldt0:		ds.w	1
ldmax:		ds.w	1
ldsum:		ds.l	1
	endif
perfn:		ds.w	1
phase:		ds.w	1
botx:		ds.w	1
botstuck:	ds.w	1
botrev:		ds.w	1
camx:		ds.w	1
frame:		ds.w	1
sndstate:	ds.w	1
sndlas:		ds.w	1
sndarc:		ds.w	1		; 0.92: Kettenblitz
sndchg:		ds.w	1
sndpod:		ds.w	1
sndwarn:	ds.w	1
sndroar:	ds.w	1
sndbdie:	ds.w	1		; 0.86: Todesschrei des Bosses
sndping:	ds.w	1
sndstone:	ds.w	1		; 0.123: 1 = Stein getroffen, 2 = Felswand bricht
sndscream:	ds.w	1		; 0.109: Sterbeschrei
sndsecret:	ds.w	1		; 0.86: Fanfare geheimer Raum
sndalarm:	ds.w	1		; 0.95: Alarm vor dem Boss (Sample im Musikpuffer A)
sndfund:	ds.w	1		; 0.95: Fundklang Kapsel
snddash:	ds.w	1		; 0.96: Dash, Haken-Abschuss, Haken greift
sndhook:	ds.w	1
sndclaw:	ds.w	1
sndball:	ds.w	1		; 0.106
sndaegis:	ds.w	1
sndslam:	ds.w	1
sndhiss:	ds.w	1
sndgrowl:	ds.w	1
sndraise:	ds.w	1
sndspit:	ds.w	1
sndbnc:		ds.w	1		; 0.103: Rebound prallt ab
sndrip:		ds.w	1		; 0.97: Membran reisst
sndcore:	ds.w	1
boomper:	ds.w	1
sndefire:	ds.w	1
sndflame:	ds.w	1
sndhurt:	ds.w	1
sndhit:		ds.w	1
sndjump:	ds.w	1
wtype:		ds.w	1
homerng:	ds.w	1		; 0.129: Suchweite der Lenkrakete
quitcnt:	ds.w	1
touridx:	ds.w	1
ducking:	ds.w	1
dispy:		ds.w	1
shake:		ds.w	1
weaplvl:	ds.w	1
killcnt:	ds.w	1
formcnt:	ds.w	1
bulbnc:		ds.b	NBUL
	even
wavet:		ds.w	1
bulshown:	ds.l	1
bulleft:	ds.w	1
bullets:	ds.b	NBUL*8
bulsim:		ds.b	NBUL		; 0.128: einfacher Schuss (Pod, Satellit)
	even
ybuck:		ds.l	GH/2+2		; 0.130: zwei Eimer je 4 Zeilen (zweiter ab YB2)

	section	data,data
dfbuf:		dc.b	"DF0:"			; 0.140: Ersatzname je Laufwerk (file_read)
		ds.b	60
		even
bulbufs:	dc.l	bulbuf1,bulbuf2
	ifd	TOUR
tourtab:	dc.w	0,190, 400,190, 420,330, 900,330, 900,780, 100,780, 1400,780, 1440,430
	dc.w	1900,400, 1900,0, 2700,20, 2700,780, 3900,780, 4200,500, 4200,100, 4700,100
	dc.w	4700,780, 5600,560, 6000,400, 6400,250, 6800,250, 6800,780, 7040,190, 7040,190, -1,0
	endif
	ifd	DEMO
; Demo-Eingaben: (bis Frame, Bits)  1=L 2=R 4=Hoch 16=Feuer 32=Sprung
demotab:	dc.w	60,0, 150,2, 230,2+16, 246,2+32+16, 300,2+16, 318,2+32, 400,2
	dc.w	418,2+32, 470,2+16, 490,2+32+16, 560,2, 580,2+32, 640,2+16, 660,2+32
	dc.w	720,2, 740,2+32, 800,2+16, 820,2+32, 880,2, 900,2+32, 960,2+16
	dc.w	980,2+32, 1040,2, 1060,2+32, 1120,2+16, 1140,2+32, 1200,2, 1220,2+32
	dc.w	1280,2+16, 1300,2+32, 1400,2, 1440,1+16, 1500,0, -1,0
bosstab:	dc.w	40,0, 120,2+16, 150,16, 170,16+32, 230,16, 250,16+32, 300,1+16, 330,16+32
	dc.w	400,2+16, 420,16+32, 480,8+16, 500,16+32, 560,1+16, 580,16+32, 650,2+16
	dc.w	670,16+32, 740,16, 760,16+32, 820,1+16, 840,16+32, 900,2+16, 920,16+32
	dc.w	1000,8+16, 1020,16+32, 1100,8+16, 1120,16+32, 1200,16, 1220,16+32, 1300,16, -1,0
	endif

bulflyt:	dc.l	bul_fly,bul_flyl
bultab:	dc.l	bulgfx,bulgfxl,bulgfx,bulgfxl,bul_ring,bul_ringl,bul_ball,bul_balll,bul_rock,bul_rockl
; 0.62: eigene Geschossformen je Waffe (rechts, links) - Farben teilt sich Sprite 6 mit dem Helden
bul_ring:				; 0.65 Welle: gefuellte Energiesichel mit hellem Kern (vorher hohler Ring, wirkte verloren)
	dc.l	$00000000,$0f800000
	dc.l	$01c00000,$1fe00000
	dc.l	$03e00000,$3ff00000
	dc.l	$01c00000,$1fe00000
	dc.l	$00000000,$0f800000
bul_ringl:
	dc.l	$00000000,$01f00000
	dc.l	$03800000,$07f80000
	dc.l	$07c00000,$0ffc0000
	dc.l	$03800000,$07f80000
	dc.l	$00000000,$01f00000
	include	"build/bul.i"		; 0.69: Bolzen, Kugel und Rakete aus soleil0815s Schuss-Blatt
; Schussgrafik (bulgfx/bulgfxl) steht seit 0.69 in build/bul.i

;=============================================================================
ldtxt:		incbin	"build/ldtxt.bin"	; 0.63: Ladebildschirm-Texte (1 Plane); 0.158: gepackt, kein Chip-RAM noetig
	even
	section	chipdata,data_c
copper:		incbin	"build/cop.bin"
	cnop	0,8
loadcop:	incbin	"build/loadcop.bin"
	cnop	0,8			; Bitplanes und Sprites auf 64-Bit-Grenze
hudgfx:		incbin	"build/hud.bin"
	cnop	0,8
ldfade:		incbin	"build/ldfade.bin"	; 0.84: Farbverlauf in 17 Helligkeitsstufen
ldbase:		dc.w	0
	cnop	0,8
	; 0.101: Klaenge und Sprache stehen gepackt in data/gfx.dat (sfxblk, Adressen in consts.i)
	include	"build/laser.i"
	include	"build/speech.i"
silence:	dc.w	0,0
	cnop	0,8
nullspr:	dc.l	0,0,0,0

	section	chipbss,bss_c
sfxblk:		ds.b	SFXSIZE		; 0.101: Klaenge + Sprache (aus data/gfx.dat, Delta zurueckgerechnet)
	cnop	0,8
bsndbuf:	ds.b	BSNDBUF		; 0.86: Boss-Klaenge je Level (Auftritt, Angriff, Tod), mit dem Level geladen
	cnop	0,8
herogfx:	ds.b	HEROSIZE		; 0.59: aus data/gfx.dat (Sprites: 64-Bit-Grenze)
	cnop	0,8
bulbuf1:	ds.b	8+NBULDRAW*72+16		; 0.103: bis 8 Zeilen je Geschoss (und eine Luecke)
bulbuf2:	ds.b	8+NBULDRAW*72+16
	cnop	0,8
ldring:		ds.b	LDH*44		; 0.157: Rand der Ladeschrift (zweite Bitebene, aus dem Text berechnet)
	cnop	0,8
ldtbuf:		ds.b	LDH*44		; 0.158: der gerade gezeigte Ladetext (entpackt)
	section	ldvars,bss
ldprev:		ds.l	11

	ifd	PADCHIP			; Speichertest: so viel Chip-RAM zusaetzlich belegen
	section	padchip,bss_c
	ds.b	PADCHIP
	endif

	section	padbss,bss
dbgfr:		ds.l	1
dbgfrn:		ds.w	1
tx2cnt:		ds.w	1
oskeepdma:	ds.w	1		; 0.164i: CD-Aufruf im Spiel - os_off laesst die DMA an
padok:		ds.w	1		; 0.163: Pad-Kennung so oft hintereinander gesehen (2 = gilt)
