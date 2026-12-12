;=============================================================================
; THE LOST HERO - 0.160 CD32-Fassung: Musik von der CD (soleil0815: "dann haben wir wirklich das komplette
; Amiga-Feeling mit der Musik")
;
; Spur 1 = Daten, ab Spur 2 soleil0815s Gemini-Stuecke (Reihenfolge in tools/cd32/mkcd.sh). Die Musik spielt das
; Laufwerk selbst (Analogton am Akiko vorbei) - Paula bleibt fuer Effekte und Hintergrundgeraeusche (musoff).
;
; cd.device braucht das Betriebssystem, das Spiel laeuft aber ohne. Darum:
;   cd_set   d0 = gewuenschte Spur (0 = Stille) - nur merken, geht immer
;   cd_poll  jedes Bild (Spiel, Titel, Pause): nur wenn sich etwas aendern muss (andere Spur, Stueck zu Ende ->
;            von vorn, Musik an/aus), kurz das Betriebssystem an, Befehl schicken, wieder aus
;   cd_halt  vor dem Lesen von Daten (das Laufwerk kann nicht gleichzeitig Musik spielen und lesen)
; Wann ein Stueck endet, steht im Inhaltsverzeichnis der CD (beim Start gelesen); gezaehlt wird mit der
; Bildwechsel-Uhr der CIA (laeuft auch ohne Betriebssystem).
; A1200 mit CD-Laufwerk: cd_scan (SCSI). Ohne Laufwerk mit Musik-CD: cdok = 0, Paula-Musik wie bisher.
;=============================================================================
CD_TOCLSN	equ	35
CD_PLAYTRACK	equ	37
CD_QCODELSN	equ	43
CD_ATTENUATE	equ	44
CDT_TITLE	equ	2		; Vorspann + Titel (0.160b: Ein ferner Lichtblick)
; 0.161: Spuren 3-25 und 27 = Abschnitte (cdltab), 26 Abspann. Keine eigene Bossmusik mehr (soleil0815: "die Musik gilt fuer
; den ganzen Level") - Steel Colossus und Stahl gegen Maschine gehoeren jetzt zu 2-1 und 2-2.
CDT_OUTRO	equ	26		; Abspann (0.160b: Against The Burning Horizon)
	ifnd	CDWAIT
CDWAIT	equ	2		; Bilder, die cd.device bekommt, um den Befehl abzuschicken (1 reicht im Emulator, 0 nicht)
	endif
CDMARGIN	equ	75		; 1,5 s Luft: Suchzeit des Laufwerks, das Stueckende wird nie abgeschnitten

	section	code,code
; Beim Start, Betriebssystem an: Laufwerk suchen, Inhaltsverzeichnis lesen. Aendert keine Register.
; 1. cd.device (CD32)  2. A1200 mit CD-Laufwerk (0.160, soleil0815: "wenn ein Amiga ein CD-Laufwerk hat mit einem
; Audioausgang, dann muesste das ja gehen"): SCSI-/ATAPI-Treiber nach einem CD-Laufwerk mit Musik-CD absuchen,
; die Musik spielt das Laufwerk ueber seinen eigenen Audioausgang (SCSI-Befehle PLAY AUDIO / PAUSE).
cd_open:
	movem.l	d0-d7/a0-a6,-(sp)
	move.l	4.w,a6
	moveq	#-1,d0
	jsr	-330(a6)		; AllocSignal
	tst.b	d0
	bmi	.x
	lea	cdport,a2
	move.b	d0,15(a2)		; mp_SigBit
	move.b	#4,8(a2)		; NT_MSGPORT
	clr.b	14(a2)			; PA_SIGNAL
	sub.l	a1,a1
	jsr	-294(a6)		; FindTask(0)
	move.l	d0,16(a2)		; mp_SigTask
	move.l	d0,a3
	lea	20(a2),a0		; mp_MsgList leer
	lea	4(a0),a1
	move.l	a1,(a0)
	clr.l	4(a0)
	move.l	a0,8(a0)
	lea	cdreq,a1
	bsr	.req
	lea	cdreq2,a1
	bsr	.req
	moveq	#0,d5			; Fenster fuer Systemmeldungen: keine ("bitte DEVS: einlegen" usw.)
	cmp.b	#13,8(a3)		; NT_PROCESS
	bne.s	.np
	move.l	184(a3),d5		; pr_WindowPtr
	move.l	#-1,184(a3)
.np:	lea	.name(pc),a0
	lea	cdreq,a1
	moveq	#0,d0
	moveq	#0,d1
	jsr	-444(a6)		; OpenDevice cd.device
	tst.l	d0
	bne.s	.scsi
	bsr	.cpdev
	move.w	#CD_TOCLSN,28(a1)
	clr.b	30(a1)
	move.l	#cdtoc,40(a1)		; io_Data
	move.l	#CDNTRK,36(a1)		; io_Length = Eintraege
	clr.l	44(a1)			; io_Offset = ab Eintrag 0 (Zusammenfassung)
	jsr	-456(a6)		; DoIO
	tst.l	d0
	bne.s	.c1
	lea	cdtoc,a0		; -> cdlba: Anfang je Spur, hinter der letzten der Auslauf
	moveq	#0,d7
	move.b	1(a0),d7		; letzte Spur
	cmp.w	#CDNTRK-2,d7
	bls.s	.l1
	moveq	#CDNTRK-2,d7
.l1:	move.w	d7,cdlast
	lea	cdlba,a1
	moveq	#1,d6
.t1:	move.w	d6,d0
	mulu.w	#6,d0
	move.l	2(a0,d0.w),(a1,d6.w*4)
	addq.w	#1,d6
	cmp.w	d7,d6
	bls.s	.t1
	move.l	2(a0),(a1,d6.w*4)	; Auslauf
	move.w	#1,cdmode
	bra.s	.len
.c1:	lea	cdreq,a1		; CD32-Laufwerk ohne Musik-CD
	jsr	-450(a6)
	bra	.done
.scsi:	bsr	cd_scan
	tst.w	cdmode
	beq	.done
	; Laenge je Spur in Bildern (50/s): (Anfang der naechsten - 2 s Pause - Anfang) * 2/3, + Luft
.len:	lea	cdlba,a0
	lea	cdlen,a3
	move.w	cdlast,d7
	moveq	#2,d6			; Spur 1 sind Daten
.tl:	cmp.w	d7,d6
	bhi.s	.td
	move.l	4(a0,d6.w*4),d2		; naechste Spur bzw. Auslauf
	cmp.w	d7,d6
	beq.s	.ln
	sub.l	#150,d2			; 2 s Vorlauf der naechsten gehoeren nicht zum Stueck
.ln:	sub.l	(a0,d6.w*4),d2
	ble.s	.nl
	cmp.l	#$7fff*3/2,d2
	bls.s	.lok
	move.l	#$7fff*3/2,d2
.lok:	add.l	d2,d2
	divu.w	#3,d2
	add.w	#CDMARGIN,d2
	bcc.s	.lst
	move.w	#$ffff,d2
.lst:	move.w	d2,(a3,d6.w*2)
.nl:	addq.w	#1,d6
	bra.s	.tl
.td:	move.w	#1,cdok
.done:	cmp.b	#13,8(a3)
	bne.s	.x
	move.l	d5,184(a3)
.x:	movem.l	(sp)+,d0-d7/a0-a6
	rts
.req:	move.b	#7,8(a1)		; NT_REPLYMSG (frei)
	move.l	#cdport,14(a1)		; mn_ReplyPort
	move.w	#48,18(a1)		; mn_Length
	rts
.cpdev:	lea	cdreq,a0		; Geraet/Einheit nach cdreq2 (fuer Befehle) -> a1 = cdreq2
	lea	cdreq2,a1
	move.l	20(a0),20(a1)
	move.l	24(a0),24(a1)
	rts
.name:	dc.b	"cd.device",0
	even

; A1200: Treiber und Einheiten nach einem CD-Laufwerk mit Musik-CD absuchen -> cdmode 2, cdlba, cdlast.
; Betriebssystem an, a6 = ExecBase. Zerstoert d0-d4/d6-d7/a0-a2.
cd_scan:
	lea	.devs(pc),a2
.dv:	tst.b	(a2)
	beq	.no
	moveq	#0,d4			; Einheit 0..6
.un:	move.l	a2,a0
	lea	cdreq,a1
	move.l	d4,d0
	moveq	#0,d1
	jsr	-444(a6)		; OpenDevice
	tst.l	d0
	bne.s	.nu
	lea	cdreq,a0
	lea	cdreq2,a1
	move.l	20(a0),20(a1)
	move.l	24(a0),24(a1)
	lea	.inq(pc),a0		; INQUIRY: Geraetetyp 5 = CD-ROM
	moveq	#6,d0
	lea	cdbuf,a1
	moveq	#36,d1
	bsr	cd_scmd
	tst.l	d0
	bne.s	.cl
	moveq	#$1f,d0
	and.b	cdbuf,d0
	cmp.b	#5,d0
	bne.s	.cl
	lea	.toc(pc),a0		; READ TOC (LBA)
	moveq	#10,d0
	lea	cdbuf,a1
	move.l	#804,d1
	bsr	cd_scmd
	tst.l	d0
	bne.s	.cl
	lea	cdbuf,a0
	moveq	#0,d7
	move.b	3(a0),d7		; letzte Spur
	cmp.w	#2,d7
	blo.s	.cl			; keine Musikspuren
	cmp.w	#CDNTRK-2,d7
	bls.s	.l2
	moveq	#CDNTRK-2,d7
.l2:	move.w	d7,cdlast
	lea	4(a0),a0
	lea	cdlba,a1
	moveq	#100,d6			; hoechstens 100 Eintraege
.te:	moveq	#0,d0
	move.b	2(a0),d0		; Spur
	cmp.b	#$aa,d0			; Auslauf
	bne.s	.tn
	move.w	d7,d0
	addq.w	#1,d0
	move.l	4(a0),(a1,d0.w*4)
	lea	.ply(pc),a0		; kann der Treiber Musik spielen? (PLAY AUDIO ohne Laenge - spielt nichts)
	moveq	#10,d0
	sub.l	a1,a1
	moveq	#0,d1
	bsr	cd_scmd
	tst.l	d0
	bne.s	.cl			; nein (z. B. eingehaengtes Abbild ohne Musik) -> Paula-Musik
	move.w	#2,cdmode
	rts
.tn:	cmp.w	d7,d0
	bhi.s	.ts
	move.l	4(a0),(a1,d0.w*4)
.ts:	addq.l	#8,a0
	dbf	d6,.te
.cl:	lea	cdreq,a1
	jsr	-450(a6)		; CloseDevice
.nu:	addq.w	#1,d4
	cmp.w	#7,d4
	blo.s	.un
.sk:	tst.b	(a2)+			; naechster Treibername
	bne.s	.sk
	bra	.dv
.no:	rts
.inq:	dc.b	$12,0,0,0,36,0
.toc:	dc.b	$43,0,0,0,0,0,1,$03,$24,0
.ply:	dc.b	$45,0,0,0,0,0,0,0,0,0
; uaescsi: Emulator (FS-UAE/WinUAE/Amiberry), scsi.device: interner IDE-Anschluss (mit ATAPI-Treiber) und
; viele Steckkarten, squirrelscsi: Squirrel (PCMCIA), atapi.device: IDEfix u. a.
; Findet sich kein Laufwerk mit Musik-CD, spielt das Spiel die Paula-Musik wie die Festplattenfassung (cdok = 0).
.devs:	dc.b	"uaescsi.device",0,"scsi.device",0,"squirrelscsi.device",0,"atapi.device",0
	dc.b	"2nd.scsi.device",0
	dc.b	"diskimage.device",0,0	; eingehaengtes CD-Abbild (Aminet) - Musik nur, wenn es PLAY AUDIO kann
	even

; SCSI-Befehl an cdreq2: a0 = Befehl, d0 = Laenge, a1 = Daten, d1 = Datenlaenge -> d0 = 0: in Ordnung.
; Betriebssystem an. Zerstoert d0-d1/a0-a1.
cd_scmd:
	movem.l	a2/a6,-(sp)
	lea	cdscsi,a2
	move.l	a1,(a2)			; scsi_Data
	move.l	d1,4(a2)		; scsi_Length
	clr.l	8(a2)
	move.l	a0,12(a2)		; scsi_Command
	move.w	d0,16(a2)		; scsi_CmdLength
	clr.w	18(a2)
	move.b	#1,20(a2)		; SCSIF_READ
	clr.b	21(a2)
	clr.l	22(a2)			; ohne Sense-Daten
	clr.l	26(a2)
	lea	cdreq2,a1
	move.w	#28,28(a1)		; HD_SCSICMD
	clr.b	30(a1)
	move.l	a2,40(a1)
	moveq	#30,d0
	move.l	d0,36(a1)
	clr.l	44(a1)
	move.l	4.w,a6
	jsr	-456(a6)		; DoIO
	tst.l	d0
	bne.s	.x
	moveq	#0,d0
	move.b	21(a2),d0		; scsi_Status
.x:	movem.l	(sp)+,a2/a6
	rts

; Beim Beenden (Betriebssystem an). Aendert keine Register.
cd_close:
	tst.w	cdok
	beq.s	.x
	movem.l	d0-d1/a0-a1/a6,-(sp)
	bsr	cd_halt
	clr.w	cdok
	move.l	4.w,a6
	lea	cdreq,a1
	jsr	-450(a6)		; CloseDevice
	moveq	#0,d0
	move.b	cdport+15,d0
	jsr	-336(a6)		; FreeSignal
	movem.l	(sp)+,d0-d1/a0-a1/a6
.x:	rts

; Wunschspur setzen (d0.w, 0 = Stille). Aendert keine Register.
cd_set:
	move.w	d0,cdwant
	clr.l	cdplst			; 0.161: Abschnittsliste aus
cd_fstop:				; 0.163: neues Stueck gewuenscht - ein laufendes Ausblenden endet (Lautstaerke
	cmp.w	#1,cdfst		; kommt mit dem naechsten Stueck zurueck)
	blo.s	.x
	cmp.w	#2,cdfst
	bhi.s	.x
	tst.w	cdwant
	beq.s	.x
	move.w	#3,cdfst
.x:	rts

; 0.163 (soleil0815: "am Levelende die Musik ausblenden"): weich ausblenden (CD32: cd.device CD_ATTENUATE, 1 s),
; danach Stille. A1200-Laufwerke koennen das nicht einheitlich - dort einfach aus. Aendert keine Register.
cd_fadeout:
	tst.w	cdok
	beq.s	.off
	cmp.w	#1,cdmode
	bne.s	.off
	tst.w	cdcur
	beq.s	.off
	cmp.w	#3,cdfst		; 0.164e: 3 (Blende abgebrochen, Stueck laeuft weiter) darf neu ausblenden - sonst blieb
	beq.s	.go			; die Titelmusik beim Spielstart stehen und das Laden schnitt sie hart ab
	tst.w	cdfst
	bne.s	.x
.go:	clr.l	cdplst
	move.w	#1,cdfst		; cd_poll: Ausblenden beim Laufwerk bestellen
.x:	rts
.off:	move.l	d0,-(sp)
	moveq	#0,d0
	bsr	cd_set
	move.l	(sp)+,d0
	rts

; Stuecke des Abschnitts level (Levelstart, Neustart nach Verlust eines Lebens) -> cdwant. Aendert keine Register.
; 0.161 (soleil0815: "mehr Tracks pro Abschnitt", "thematisch passend"): je Abschnitt eine Liste (cdltab); ist ein
; Stueck zu Ende, kommt das naechste der Liste (cd_due), nach dem letzten wieder das erste. Laeuft die Liste dieses
; Abschnitts schon (Neustart nach einem Leben), spielt die Musik einfach weiter - wie vorher mit einem Stueck.
cd_level:
	movem.l	d0/a0,-(sp)
	move.w	level,d0
	cmp.w	#NLEVELS,d0
	bhs.s	.x
	tst.l	cdplst
	beq.s	.new
	cmp.w	cdplvl,d0
	beq.s	.x
.new:	move.w	d0,cdplvl
	lea	cdltab,a0
	move.l	(a0,d0.w*4),a0
	move.l	a0,cdplst
	move.l	a0,cdppos
	moveq	#0,d0
	move.b	(a0),d0
	move.w	d0,cdwant
	bsr	cd_fstop
.x:	movem.l	(sp)+,d0/a0
	rts

; 0.164t (soleil0815: "im Abspann laeuft mein Titel, der Abspann ist aber laenger - danach soll nicht dasselbe nochmal
; kommen, sondern etwas Ruhigeres, Getrageneres"): Abspann-Liste - erst Against The Burning Horizon, dann Ein ferner
; Lichtblick (das ruhigste Stueck, im Spiel selbst nirgends zu hoeren, nur im Titel), das bleibt dann. a0 -> Liste.
cd_list:
	move.l	a0,cdplst
	move.l	a0,cdppos
	move.l	d0,-(sp)
	moveq	#0,d0
	move.b	(a0),d0
	move.w	d0,cdwant
	bsr	cd_fstop
	move.l	(sp)+,d0
	rts
cdoutro:	dc.b	CDT_OUTRO,CDT_TITLE,$ff,0
	even

; 0.161: Stuecke je Abschnitt (Spurnummern auf der CD, Reihenfolge in tools/cd32/mkcd.sh), 0 = Ende der Liste
cdltab:	dc.l	.l11,.l12,.l21,.l22,.l31,.l32,.l4,.l5,.l61,.l62,.l71,.l72
.l11:	dc.b	3,16,0			; 1-1 Biowork Caverns: Beneath the Iron Shell, Orbiting Colony Prime (0.161: aus Ore Belt)
.l12:	dc.b	4,5,0			; 1-2 The Depths: Descending the Iron Halls, Descent into the Moonbase
.l21:	dc.b	6,24,0			; 2-1 The Foundry: Hydraulic Overload, Steel Colossus
.l22:	dc.b	7,25,0			; 2-2 Smelter Core: Titanium Piston, Stahl gegen Maschine
.l31:	dc.b	8,9,0			; 3-1 Deep Lab: Locked Inside Sector Nine, Beyond The Iron Vault
.l32:	dc.b	10,11,0			; 3-2 Flooded Vault: The Sunken Hull, Below the Pressure Hull
.l4:	dc.b	12,13,0			; 4 Sky Raid: Beyond the Known Sector, High Gravity Run
.l5:	dc.b	14,15,0			; 5 Ore Belt: Crossing the Belt, Gravity Well Breach
.l61:	dc.b	17,18,0			; 6-1 The Valley: Morning Light on Ruined Steel, Crown of Morning Stars
.l62:	dc.b	19,27,0			; 6-2 Valley Gate: Sunrise Over Sector Seven, Beneath The Midnight Water (Wasserbecken)
.l71:	dc.b	20,21,0			; 7-1 Reactor: March on the Iron Bastion, Titan's Wake
.l72:	dc.b	22,23,0			; 7-2 Nexus Core: Approaching the Last Gate, Orion's Final Approach
	even

; S / Menue: Musik an/aus. Aendert keine Register.
; 0.161 (soleil0815: "Musik an = Musik + Effekte, Musik aus = Hintergrundgeraeusche + Effekte - nie alles zusammen";
; "die Atmo ist weg, wenn die Musik aus ist"): mit CD-Musik keine Geraeusche, ohne sie die Geraeusche des Levels.
cd_toggle:
	eor.w	#1,cdmute
	tst.w	cdok
	beq.s	.x
	movem.l	d0-d1/a0-a1/a6,-(sp)
	addq.w	#1,muslock
	tst.w	cdmute
	beq.s	.on
	bsr	atmo_start
	bra.s	.u
.on:	bsr	atmo_stop_i
.u:	bsr	mus_unlock
	movem.l	(sp)+,d0-d1/a0-a1/a6
.x:	rts

; Bildwechsel-Uhr (CIA-A TOD, 24 Bit) -> d0. Zerstoert d0-d1.
cd_now:
	moveq	#0,d0
	move.b	$bfea01,d0		; hoch (haelt die Uhr fest)
	swap	d0
	move.b	$bfe901,d1
	lsl.w	#8,d1
	move.b	$bfe801,d1		; tief (gibt sie wieder frei)
	move.w	d1,d0
	rts

; Muss etwas geschehen? -> d0 = Spur, die laufen soll; Z-Flag geloescht = ja. Zerstoert d0-d1.
cd_due:
	clr.w	cdchk
	cmp.w	#1,cdfst		; 0.163: Ausblenden bestellt - das Betriebssystem wird gebraucht
	beq.s	.fq
	cmp.w	#2,cdfst		; blendet aus: nach 1,6 s anhalten
	bne.s	.nf
	move.w	d0,-(sp)
	bsr	cd_now
	sub.l	cdfend,d0
	lsl.l	#8,d0
	smi	d1
	move.w	(sp)+,d0
	tst.b	d1
	bne.s	.nf			; blendet noch aus (das Laufwerk selbst - kein Systemaufruf dazwischen)
	clr.w	cdwant			; Ende des Ausblendens: Stille (Lautstaerke kommt beim naechsten Stueck zurueck)
	move.w	#3,cdfst
	bra.s	.nf
.fq:	moveq	#1,d1			; Z geloescht
	rts
.nf:	move.w	cdwant,d0
	tst.w	cdmute
	beq.s	.m
	moveq	#0,d0
.m:	cmp.w	cdcur,d0
	bne.s	.y
	tst.w	d0
	beq.s	.n
	move.w	d0,-(sp)
	bsr.s	cd_now
	sub.l	cdend,d0		; Stueck zu Ende? (24-Bit-Uhr: Vorzeichen nach dem Schieben)
	lsl.l	#8,d0
	smi	d1			; noch nicht
	move.w	(sp)+,d0
	tst.b	d1
	beq.s	.y2
.n:	moveq	#0,d1			; Z gesetzt
	rts
.y2:	move.w	#1,cdchk		; 0.161: laut Uhr zu Ende - das Laufwerk fragen (cd_sync, cd_still)
.y:	moveq	#1,d1			; Z geloescht
	rts

; 0.161: Stueck zu Ende -> von vorn bzw. (Abschnittsliste) das naechste, nach dem letzten wieder das erste.
; Aendert keine Register.
cd_next:
	clr.w	cdcur
	tst.l	cdplst
	beq.s	.x
	movem.l	d0/a0,-(sp)
	move.l	cdppos,a0
	addq.l	#1,a0
	cmp.b	#$ff,(a0)		; 0.164t: $ff = beim vorigen Stueck bleiben (Abspann: das ruhige Stueck wiederholt sich)
	bne.s	.nr
	subq.l	#1,a0
.nr:	tst.b	(a0)
	bne.s	.nx
	move.l	cdplst,a0
.nx:	move.l	a0,cdppos
	moveq	#0,d0
	move.b	(a0),d0
	move.w	d0,cdwant
	movem.l	(sp)+,d0/a0
.x:	rts

; 0.161 (soleil0815: "die Musik hoert abrupt auf und faengt von vorne an, obwohl der Track noch nicht zu Ende ist"):
; die Uhr sagt nur, WANN gefragt wird - ob das Stueck wirklich zu Ende ist, sagt das Laufwerk. Laeuft die
; Emulator-Uhr schneller als die CD (Amiberry), spielt das Stueck sonst nicht aus. Laeuft es noch: aus der
; Abspielstelle die Restzeit -> cdend (dann wird wieder gefragt). Betriebssystem an.
; -> d0 = 1 (Z geloescht): spielt noch, d0 = 0 (Z gesetzt): zu Ende. Aendert sonst keine Register.
cd_still:
	movem.l	d1-d7/a0-a2/a6,-(sp)
	move.w	cdcur,d7
	cmp.w	cdlast,d7
	bhi	.end
	move.l	(cdlba,d7.w*4),d5	; Anfang
	move.l	(cdlba+4,d7.w*4),d6	; Ende: Anfang der naechsten ohne ihre 2 s Pause bzw. der Auslauf
	cmp.w	cdlast,d7
	beq.s	.e1
	sub.l	#150,d6
.e1:	cmp.w	#2,cdmode
	beq.s	.scsi
	move.l	4.w,a6			; CD32: die Abspielanfrage meldet sich, wenn das Stueck zu Ende ist
	lea	cdreq,a1
	jsr	-468(a6)		; CheckIO
	tst.l	d0
	bne.s	.end
	lea	cdreq2,a1		; Abspielstelle (Q-Kanal, Sektor ab Scheibenanfang)
	move.w	#CD_QCODELSN,28(a1)
	clr.b	30(a1)
	move.l	#cdbuf,40(a1)
	clr.l	36(a1)
	clr.l	44(a1)
	jsr	-456(a6)		; DoIO
	tst.b	d0
	bne.s	.end			; keine Auskunft: wie bisher nach der Uhr
	move.l	cdbuf+8,d0		; DiskPosition
	bra.s	.pos
.scsi:	lea	.sub(pc),a0		; A1200: READ SUB-CHANNEL (Zustand + Abspielstelle)
	moveq	#10,d0
	lea	cdbuf,a1
	moveq	#16,d1
	bsr	cd_scmd
	tst.l	d0
	bne.s	.end
	cmp.b	#$11,cdbuf+1		; spielt
	bne.s	.end
	move.l	cdbuf+8,d0		; absolute Adresse (LBA)
.pos:	cmp.l	cdlpos,d0		; 0.164l (soleil0815: "nach den zwei Stuecken des Abschnitts blieb es still" - WinUAE):
	beq.s	.end			; steht die Abspielstelle seit der letzten Frage still, ist das Stueck zu Ende
	move.l	d0,cdlpos		; (das Laufwerk meldete das Ende nie - es wurde immer wieder gefragt)
	cmp.l	d5,d0
	blt.s	.end			; schon in einem anderen Stueck
	sub.l	d0,d6			; Rest in Sektoren (75/s)
	ble.s	.end
	cmp.l	#$7fff,d6
	bls.s	.r1
	move.l	#$7fff,d6
.r1:	add.l	d6,d6			; -> Bilder (50/s)
	divu.w	#3,d6
	and.l	#$ffff,d6
	add.l	#25,d6			; halbe Sekunde Luft
	bsr	cd_now
	add.l	d6,d0
	and.l	#$ffffff,d0
	move.l	d0,cdend
	moveq	#1,d0
	bra.s	.x
.end:	moveq	#0,d0
.x:	movem.l	(sp)+,d1-d7/a0-a2/a6
	tst.w	d0
	rts
.sub:	dc.b	$42,0,$40,1,0,0,0,0,16,0
	even

; jedes Bild, Betriebssystem aus. Aendert keine Register.
cd_poll:
	tst.w	cdok
	beq.s	.x
	tst.l	curcop			; noch kein Bild des Spiels
	beq.s	.x
	movem.l	d0-d1,-(sp)
	bsr.s	cd_due
	movem.l	(sp)+,d0-d1
	beq.s	.x
	movem.l	d0-d7/a0-a6,-(sp)
	ifd	DBGCD			; Testfassung: Dauer des Systemaufrufs in Bildern -> Punkte (Dauer*100 + Anzahl)
	bsr	cd_now
	move.l	d0,cddbg
	endif
	move.l	gfxbase,a4		; das System zeigt solange die aktive Copperliste des Spiels (wie file_read)
	move.l	50(a4),-(sp)
	move.l	curcop,50(a4)		; LOFlist
	move.l	curcop,38(a4)		; copinit
	lea	CUSTOM,a6
	move.w	DMACONR(a6),-(sp)	; os_off schaltet Bild und Copper ab (die Ladefunktionen schalten sie selbst an)
	move.w	bgmusic,-(sp)
	move.w	#1,bgmusic		; Paula-Kanaele (Effekte, Geraeusche) laufen durch
	bsr	os_on
	move.w	2(sp),d0		; 0.164i (soleil0815: "am Levelende und nach dem Boss flackert es"): os_on liess nur
	or.w	#$8000,d0		; Bild und Copper an - Sprites (Held, Schuesse, HUD-Teile) waren fuer die Dauer des
	move.w	d0,$dff096		; Systemaufrufs weg. Jetzt bleibt die ganze DMA des Spiels an.
	bsr	cd_sync
	move.w	#1,oskeepdma
	bsr	os_off
	clr.w	oskeepdma
	move.w	(sp)+,bgmusic
	move.w	(sp)+,d0
	or.w	#$8000,d0
	move.w	d0,DMACON(a6)
	move.l	gfxbase,a4
	move.l	(sp)+,50(a4)
	move.l	oldcop,38(a4)
	lea	CUSTOM,a6
	move.l	curcop,COP1LC(a6)
	ifd	DBGCD
	bsr	cd_now
	sub.l	cddbg,d0
	mulu.w	#100,d0
	addq.w	#1,cddbgn
	add.w	cddbgn,d0
	ext.l	d0
	move.l	d0,score
	move.w	#1,scoredirty
	endif
	movem.l	(sp)+,d0-d7/a0-a6
.x:	rts

; Betriebssystem an: gewuenschte Spur starten (bzw. anhalten). Aendert keine Register.
cd_sync:
	tst.w	cdok
	beq.s	.x
	movem.l	d0-d7/a0-a6,-(sp)
	cmp.w	#1,cdfst		; 0.163: Ausblenden (1 s) beim Laufwerk bestellen
	bne.s	.nfa
	move.l	#112,d0			; 0.164g: wieder ein einziger Befehl - das Laufwerk blendet 1,5 s selbst aus
	moveq	#0,d1			; (0.164e schickte alle 6 Bilder einen Schritt - jeder schaltete das System an,
	bsr	cd_atten		; das Bild flackerte am Fahrstuhl)
	move.w	#2,cdfst
	bsr	cd_now
	move.l	d0,d1
	add.l	#80,d0
	and.l	#$ffffff,d0
	move.l	d0,cdfend
	bra	.r
.nfa:	bsr	cd_due
	beq	.r
	tst.w	cdchk			; 0.161: laut Uhr zu Ende - wirklich?
	beq.s	.go
	clr.w	cdchk
	bsr	cd_still
	bne	.r			; spielt noch (neue Endzeit)
	bsr	cd_next
	bsr	cd_due
	beq	.r
.go:	move.w	d0,d7
	bsr	cd_halt
	tst.w	d7			; 0.163: neues Stueck nach dem Ausblenden - wieder volle Lautstaerke
	beq.s	.nvr
	tst.w	cdfst
	beq.s	.nvr
	clr.w	cdfst
	cmp.w	#1,cdmode
	bne.s	.nvr
	moveq	#0,d0
	move.l	#$7fff,d1
	bsr	cd_atten
.nvr:
	move.w	d7,cdcur
	beq.s	.r
	cmp.w	#2,cdmode		; A1200: SCSI PLAY AUDIO (kehrt sofort zurueck, das Laufwerk spielt allein)
	bne.s	.c32
	cmp.w	cdlast,d7
	bhi	.r
	lea	cdcmd,a0
	move.l	#$45000000,(a0)
	move.l	(cdlba,d7.w*4),d0
	move.l	(cdlba+4,d7.w*4),d1	; bis zur naechsten Spur bzw. zum Auslauf
	sub.l	d0,d1
	move.w	d0,4(a0)		; LBA (Bytes 2..5)
	swap	d0
	move.w	d0,2(a0)
	clr.b	6(a0)
	move.b	d1,8(a0)		; Laenge (Bytes 7..8)
	lsr.w	#8,d1
	move.b	d1,7(a0)
	clr.b	9(a0)
	moveq	#10,d0
	sub.l	a1,a1
	moveq	#0,d1
	bsr	cd_scmd
	tst.l	d0
	bne	.r
	bra.s	.st
.c32:	move.l	4.w,a6
	lea	cdreq,a1
	move.w	#CD_PLAYTRACK,28(a1)
	clr.b	30(a1)
	moveq	#0,d0
	move.w	d7,d0
	move.l	d0,44(a1)		; io_Offset = Spur
	moveq	#1,d0
	move.l	d0,36(a1)		; io_Length = eine Spur
	clr.l	40(a1)
	jsr	-462(a6)		; SendIO (meldet sich erst, wenn das Stueck zu Ende ist)
.st:	move.w	#1,cdbusy
	bsr	cd_now
	moveq	#0,d1
	cmp.w	cdlast,d7
	bhi.s	.nl
	move.w	(cdlen,d7.w*2),d1
.nl:	tst.w	d1
	bne.s	.l
	move.w	#$7fff,d1		; Laenge unbekannt: nicht neu starten
.l:	add.l	d1,d0
	and.l	#$ffffff,d0
	move.l	d0,cdend
	ifne	CDWAIT
	cmp.w	#2,cdmode		; SCSI: der Befehl ist schon beim Laufwerk
	beq.s	.r
	move.l	gfxbase,a6		; cd.device Zeit lassen, den Befehl ans Laufwerk zu geben
	moveq	#CDWAIT-1,d7
.w:	jsr	-270(a6)		; WaitTOF
	dbf	d7,.w
	endif
.r:	movem.l	(sp)+,d0-d7/a0-a6
.x:	rts

; 0.163: CD-Lautstaerke (nur cd.device): d0 = Dauer in 1/75 s, d1 = Ziel (0..$7fff). Betriebssystem an.
; Aendert keine Register.
cd_atten:
	movem.l	d0-d1/a0-a1/a6,-(sp)
	lea	cdreq2,a1
	move.w	#CD_ATTENUATE,28(a1)
	clr.b	30(a1)
	move.l	d0,36(a1)		; io_Length = Dauer
	move.l	d1,44(a1)		; io_Offset = Ziel
	clr.l	40(a1)
	move.l	4.w,a6
	jsr	-456(a6)		; DoIO (kehrt sofort zurueck, das Laufwerk blendet selbst)
	movem.l	(sp)+,d0-d1/a0-a1/a6
	rts

; 0.164e (soleil0815: "da blendet nichts aus"): das Bild war nach 0,6 s schwarz, dann kam das Laden und hielt die CD
; mitten im Ausblenden an - zu hoeren war fast nur ein harter Schnitt. Jetzt wartet der Wechsel, bis die Musik
; ausgeblendet ist (hoechstens 2 s). Betriebssystem aus. Aendert keine Register.
cd_fadewait:
	movem.l	d0-d1,-(sp)
	move.w	#100,d1
.l:	cmp.w	#1,cdfst
	blo.s	.x
	cmp.w	#2,cdfst
	bhi.s	.x
	bsr	waitvbl
	bsr	cd_poll
	dbf	d1,.l
.x:
	movem.l	(sp)+,d0-d1
	rts

; Betriebssystem an: laufendes Stueck anhalten (vor dem Lesen, vor neuer Spur). Aendert keine Register.
cd_halt:
	tst.w	cdbusy
	beq.s	.x
	movem.l	d0-d1/a0-a1/a6,-(sp)
	cmp.w	#2,cdmode		; A1200: PAUSE (SCSI)
	bne.s	.c32
	lea	.pau(pc),a0
	moveq	#10,d0
	sub.l	a1,a1
	moveq	#0,d1
	bsr	cd_scmd
	bra.s	.hx
.c32:	move.l	4.w,a6
	lea	cdreq,a1
	jsr	-480(a6)		; AbortIO
	lea	cdreq,a1
	jsr	-474(a6)		; WaitIO
.hx:	clr.w	cdbusy
	movem.l	(sp)+,d0-d1/a0-a1/a6
.x:	clr.w	cdcur
	rts
.pau:	dc.b	$4b,0,0,0,0,0,0,0,0,0

CDNTRK	equ	32		; 0.161: 25 Musikstuecke (Platz bis 30)

	section	cdbss,bss
cdport:		ds.b	34
		ds.w	1
cdreq:		ds.b	48
cdreq2:		ds.b	48
cdtoc:		ds.b	6*CDNTRK
cdlen:		ds.w	CDNTRK
cdlba:		ds.l	CDNTRK+1
cdbuf:		ds.b	804
cdscsi:		ds.b	30
cdcmd:		ds.b	10
cdmode:		ds.w	1		; 1 = CD32 (cd.device), 2 = A1200 mit CD-Laufwerk (SCSI/ATAPI)
cdend:		ds.l	1
cdlast:		ds.w	1
cdlpos:		ds.l	1		; 0.164l: Abspielstelle bei der letzten Frage (cd_still)
cdplst:		ds.l	1		; 0.161: Liste des Abschnitts (0 = keine)
cdppos:		ds.l	1
cdplvl:		ds.w	1
cdok:		ds.w	1
cdbusy:		ds.w	1
cdchk:		ds.w	1
cdfst:		ds.w	1		; 0.163: Ausblenden 0 nein, 1 bestellt, 2 laeuft, 3 still (Lautstaerke zurueck)
cdfend:		ds.l	1		; 0.161: Stueckende beim Laufwerk nachfragen
cdcur:		ds.w	1
cdwant:		ds.w	1
cdmute:		ds.w	1
tesclast:	ds.w	1		; 0.160d: Esc im Titel (Flanke)
cddbg:		ds.l	1
cddbgn:		ds.w	1
