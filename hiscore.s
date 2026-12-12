;=============================================================================
; 0.164 Bestenliste (soleil0815: "Achievements kommen aus dem Code und Spiel raus. Highscores dafuer rein, die
; gespeichert werden"). Zehn Plaetze: Name (3 Zeichen), Schwierigkeit, erreichter Abschnitt, Punkte.
; Gespeichert in PROGDIR:hiscore.dat (Festplatte; auf einer schreibgeschuetzten Diskette bleibt es still beim
; Alten), beim CD32 im eingebauten Speicher (nonvolatile.library). Geschrieben wird wie frueher bei den Erfolgen
; NUR aus file_read heraus, waehrend das Titelbild laedt (Betriebssystem an, keine System-Requester) - nie beim
; Levelwechsel. Die alten Erfolge (achieve.dat bzw. NV-Eintrag "Achievements") werden dabei einmal geloescht.
; Datei: "LHS1" + 10 Eintraege zu 10 Bytes: Name 3, Schwierigkeit 1 (1/2), Abschnitt 1 (0-11, 12 = geschafft),
; frei 1, Punkte 4.
;=============================================================================
	section	code,code
HS_N		equ	10
HS_ESZ		equ	10
HS_LEN		equ	4+HS_N*HS_ESZ	; 104 Bytes
HS_NVU		equ	11		; NV-Laenge in Zehn-Byte-Einheiten (Puffer 110 Bytes)
HS_CLEAR	equ	12		; Abschnitt "geschafft"

; Standardliste (auch wenn die Datei fehlt oder nicht stimmt)
hs_default:
	movem.l	d0/a0-a1,-(sp)
	lea	hsdef(pc),a0
	lea	hstab,a1
	moveq	#HS_N*HS_ESZ/2-1,d0
.c:	move.w	(a0)+,(a1)+
	dbf	d0,.c
	movem.l	(sp)+,d0/a0-a1
	rts

; Liste ab a0 pruefen und uebernehmen (Name druckbar, Schwierigkeit 1/2, Abschnitt 0-12, absteigend sortiert).
; -> Z-Flag geloescht = uebernommen. Zerstoert d0-d3/a0-a1.
hs_take:
	move.l	a0,a1
	moveq	#HS_N-1,d1
	moveq	#-1,d3			; vorige Punkte (unsigned: alles <= $ffffffff)
.ck:	moveq	#2,d2
.nm:	move.b	(a1)+,d0
	cmp.b	#32,d0
	blo.s	.bad
	cmp.b	#95,d0
	bhi.s	.bad
	dbf	d2,.nm
	move.b	(a1)+,d0		; Schwierigkeit
	beq.s	.bad
	cmp.b	#2,d0
	bhi.s	.bad
	cmp.b	#HS_CLEAR,(a1)+		; Abschnitt
	bhi.s	.bad
	addq.l	#1,a1
	move.l	(a1)+,d0
	cmp.l	d3,d0
	bhi.s	.bad
	move.l	d0,d3
	dbf	d1,.ck
	lea	hstab,a1
	moveq	#HS_N*HS_ESZ/2-1,d0
.cp:	move.w	(a0)+,(a1)+
	dbf	d0,.cp
	moveq	#1,d0
	rts
.bad:	moveq	#0,d0
	rts

; einmal beim Start (Betriebssystem noch an)
hs_load:
	movem.l	d0-d7/a0-a6,-(sp)
	bsr	hs_default
	ifd	CD32
	bsr	hs_nvload		; zuerst der eingebaute Speicher des CD32
	bne.s	.x
	endif
	move.l	dosbase,a6
	move.l	#hsname,d1
	move.l	#1005,d2		; MODE_OLDFILE
	jsr	-30(a6)			; Open
	move.l	d0,d7
	beq.s	.x
	move.l	d7,d1
	move.l	#hsbuf,d2
	moveq	#HS_LEN,d3
	jsr	-42(a6)			; Read
	move.l	d0,d6
	move.l	d7,d1
	jsr	-36(a6)			; Close
	cmp.l	#HS_LEN,d6
	bne.s	.x
	cmp.l	#"LHS1",hsbuf
	bne.s	.x
	lea	hsbuf+4,a0
	bsr	hs_take
.x:	movem.l	(sp)+,d0-d7/a0-a6
	rts

; aus file_read: speichern, wenn sich etwas geaendert hat (nur waehrend das Titelbild laedt). Erhaelt alle Register.
hs_write_os:
	tst.w	hssaveok
	beq.s	.r
	movem.l	d0-d7/a0-a6,-(sp)
	tst.w	hsclean			; einmal: die alten Erfolge loeschen
	bne.s	.cd
	move.w	#1,hsclean
	ifd	CD32
	bsr	hs_nvkill
	endif
	move.l	dosbase,a6
	move.l	#achname,d1
	jsr	-72(a6)			; DeleteFile (fehlt sie oder ist die Diskette geschuetzt: egal)
.cd:	tst.w	hsdirty
	beq.s	.nf
	clr.w	hsdirty
	move.l	#"LHS1",hsbuf
	lea	hstab,a0
	lea	hsbuf+4,a1
	moveq	#HS_N*HS_ESZ/2-1,d0
.cp:	move.w	(a0)+,(a1)+
	dbf	d0,.cp
	ifd	CD32
	bsr	hs_nvstore		; CD32: im eingebauten Speicher - geklappt, dann keine Datei
	bne.s	.nf
	endif
	move.l	dosbase,a6
	move.l	#hsname,d1
	move.l	#1006,d2		; MODE_NEWFILE
	jsr	-30(a6)			; Open
	move.l	d0,d7
	beq.s	.nf
	move.l	d7,d1
	move.l	#hsbuf,d2
	moveq	#HS_LEN,d3
	jsr	-48(a6)			; Write
	move.l	d7,d1
	jsr	-36(a6)			; Close
.nf:	movem.l	(sp)+,d0-d7/a0-a6
.r:	rts

	ifd	CD32
; CD32: Bestenliste im eingebauten Speicher (1 KB, nonvolatile.library im ROM). Am A1200 legt die Bibliothek
; (falls vorhanden) die Daten auf der Festplatte ab; fehlt sie, bleibt es bei PROGDIR:hiscore.dat.
; Betriebssystem an. -> Z-Flag geloescht = gelesen. Zerstoert d0-d3/d5/a0-a1/a6.
hs_nvload:
	bsr	hs_nvopen
	beq.s	.no
	move.l	d5,a6
	lea	nvapp(pc),a0
	lea	nvitem(pc),a1
	moveq	#1,d1			; keine Requester
	jsr	-30(a6)			; GetCopyNV
	tst.l	d0
	beq.s	.cl
	move.l	d0,-(sp)
	move.l	d0,a0
	moveq	#0,d0
	cmp.l	#"LHS1",(a0)+
	bne.s	.fr
	bsr	hs_take
.fr:	move.l	(sp)+,a0
	move.w	d0,-(sp)
	move.l	d5,a6
	jsr	-36(a6)			; FreeNV
	bsr.s	hs_nvclose
	tst.w	(sp)+
	rts
.cl:	bsr.s	hs_nvclose
.no:	moveq	#0,d0
	rts
; hsbuf speichern -> Z-Flag geloescht = gespeichert. Zerstoert d0-d1/d5/a0-a2/a6.
hs_nvstore:
	bsr.s	hs_nvopen
	beq.s	.no
	move.l	d5,a6
	lea	nvapp(pc),a0
	lea	nvitem(pc),a1
	lea	hsbuf,a2
	moveq	#HS_NVU,d0		; Laenge in Zehn-Byte-Einheiten
	moveq	#1,d1			; keine Requester
	jsr	-42(a6)			; StoreNV -> 0 = in Ordnung
	move.w	d0,-(sp)
	bsr.s	hs_nvclose
	tst.w	(sp)+
	bne.s	.no
	moveq	#1,d0
	rts
.no:	moveq	#0,d0
	rts
; alten Eintrag "Achievements" freigeben (Platz im eingebauten Speicher)
hs_nvkill:
	bsr.s	hs_nvopen
	beq.s	.no
	move.l	d5,a6
	lea	nvapp(pc),a0
	lea	nvold(pc),a1
	moveq	#1,d1
	jsr	-48(a6)			; DeleteNV
	bsr.s	hs_nvclose
.no:	rts
hs_nvopen:				; -> d5 = Basis (Z gesetzt: fehlt)
	move.l	4.w,a6
	lea	nvname(pc),a1
	moveq	#40,d0
	jsr	-552(a6)		; OpenLibrary
	move.l	d0,d5
	rts
hs_nvclose:
	move.l	4.w,a6
	move.l	d5,a1
	jmp	-414(a6)		; CloseLibrary
nvname:	dc.b	"nonvolatile.library",0
nvapp:	dc.b	"TheLostHero",0
nvitem:	dc.b	"HighScores",0
nvold:	dc.b	"Achievements",0
	even
	endif

;-----------------------------------------------------------------------------
; Spielende (Game Over ohne Weiter, Outro geschafft, Esc -> YES): d1 = erreichter Abschnitt (HS_CLEAR = geschafft).
; Reicht es fuer die Liste: Name eingeben, dann die Liste mit dem neuen Platz. Erhaelt alle Register.
hs_enter:
	movem.l	d0-d7/a0-a6,-(sp)
	ifd	HSFAKE			; Testfassung: Punkte vorgeben
	move.l	#HSFAKE,score
	endif
	move.l	score,d0
	beq	.x
	lea	hstab,a0
	moveq	#0,d2
.f:	cmp.l	6(a0),d0
	bhi.s	.ins
	lea	HS_ESZ(a0),a0
	addq.w	#1,d2
	cmp.w	#HS_N,d2
	blt.s	.f
	bra	.x			; reicht nicht
.ins:	move.w	d2,hsrank
	lea	hstab+(HS_N-1)*HS_ESZ,a1	; die folgenden Plaetze ruecken nach unten
	moveq	#HS_N-1,d3
	sub.w	d2,d3
	bra.s	.sd
.sl:	lea	-HS_ESZ(a1),a2
	move.l	(a2),(a1)
	move.l	4(a2),4(a1)
	move.w	8(a2),8(a1)
	move.l	a2,a1
.sd:	dbf	d3,.sl
	move.l	a0,a5			; a5 = neuer Platz
	tst.b	hslast			; Name vom letzten Mal (sonst AAA)
	bne.s	.ln
	move.b	#"A",hslast
	move.b	#"A",hslast+1
	move.b	#"A",hslast+2
.ln:	move.b	hslast,(a5)
	move.b	hslast+1,1(a5)
	move.b	hslast+2,2(a5)
	move.b	diff+1,3(a5)
	move.b	d1,4(a5)
	clr.b	5(a5)
	move.l	d0,6(a5)
	move.w	#1,hsdirty
	; ---- Name eingeben ----
	bsr	scr_init
	moveq	#0,d0
	bsr	scr_fade
	bsr	scr_on
	bsr	scr_cls
	bsr	hs_pal
	move.w	#2,sndpick		; kurzer heller Ton
	lea	.hd(pc),a0
	moveq	#30,d1
	moveq	#30,d2
	bsr	scr_big
	lea	hsline,a0		; "RANK 3   SCORE 0012345"
	move.l	a0,a1
	lea	.rk(pc),a2
.r1:	move.b	(a2)+,(a1)+
	bne.s	.r1
	subq.l	#1,a1
	move.w	hsrank,d0
	addq.w	#1,d0
	moveq	#2,d1
	bsr	hs_num
	lea	.sc(pc),a2
.r2:	move.b	(a2)+,(a1)+
	bne.s	.r2
	subq.l	#1,a1
	move.l	6(a5),d0
	moveq	#7,d1
	bsr	hs_num
	clr.b	(a1)
	moveq	#72,d1
	moveq	#4,d2
	bsr	scr_center
	lea	.en(pc),a0
	moveq	#108,d1
	moveq	#31,d2
	bsr	scr_center
	lea	.h1(pc),a0
	move.w	#196,d1
	moveq	#5,d2
	bsr	scr_center
	lea	.h2(pc),a0
	move.w	#208,d1
	moveq	#5,d2
	bsr	scr_center
	moveq	#0,d4			; Position 0-2
	moveq	#0,d6			; Halten (Wiederholung hoch/runter)
	moveq	#0,d7			; ohne Eingabe (30 s: fertig)
	bsr	.draw
	bsr	scr_fadein
.lp:	bsr	scr_frame
	addq.w	#1,d7
	cmp.w	#1500,d7
	bhs	.done
	move.w	rawinp,d3		; hoch/runter gehalten: nach 0,4 s alle 4 Bilder weiter
	and.w	#$000c,d3
	beq.s	.nh
	addq.w	#1,d6
	cmp.w	#20,d6
	blo.s	.ed
	move.w	d6,d5
	and.w	#3,d5
	bne.s	.ed
	or.w	d3,d0			; als neuer Druck werten
	bra.s	.ed
.nh:	moveq	#0,d6
.ed:	tst.w	d0
	beq.s	.lp
	moveq	#0,d7
	btst	#2,d0			; hoch: naechster Buchstabe
	beq.s	.e1
	moveq	#1,d5
	bsr	.step
.e1:	btst	#3,d0			; runter: voriger Buchstabe
	beq.s	.e2
	moveq	#-1,d5
	bsr	.step
.e2:	btst	#0,d0			; links: zurueck
	beq.s	.e3
	tst.w	d4
	beq.s	.e3
	subq.w	#1,d4
	move.w	#3,sndclink
.e3:	btst	#1,d0			; rechts: weiter
	beq.s	.e4
	cmp.w	#2,d4
	bhs.s	.e4
	addq.w	#1,d4
	move.w	#3,sndclink
.e4:	btst	#4,d0			; Feuer: Buchstabe fertig, nach dem dritten fertig
	beq.s	.e5
	move.w	#2,sndpick
	addq.w	#1,d4
	cmp.w	#3,d4
	bhs.s	.done
.e5:	bsr	.draw
	bra	.lp
.done:	move.b	(a5),hslast
	move.b	1(a5),hslast+1
	move.b	2(a5),hslast+2
	moveq	#4,d4			; ohne Cursor zeigen
	bsr	.draw
	moveq	#25,d0
	bsr	scr_wait
	move.w	hsrank,d0
	bsr	hs_table
.x:	movem.l	(sp)+,d0-d7/a0-a6
	rts
; Buchstabe an Position d4 um d5 (+1/-1) weiter
.step:	lea	hschars(pc),a0
	move.b	(a5,d4.w),d1
	moveq	#0,d2
.s1:	cmp.b	(a0,d2.w),d1
	beq.s	.s2
	addq.w	#1,d2
	cmp.w	#HSNCH,d2
	blo.s	.s1
	moveq	#0,d2
.s2:	add.w	d5,d2
	bpl.s	.s3
	moveq	#HSNCH-1,d2
.s3:	cmp.w	#HSNCH,d2
	blo.s	.s4
	moveq	#0,d2
.s4:	move.b	(a0,d2.w),(a5,d4.w)
	move.w	#3,sndclink
	rts
; Name gross, Strich unter der Position d4
.draw:	movem.l	d0-d7/a0,-(sp)
	lea	hsline,a0
	move.b	(a5),(a0)
	move.b	1(a5),1(a0)
	move.b	2(a5),2(a0)
	clr.b	3(a0)
	move.w	#134,d1
	moveq	#30,d2
	bsr	scr_big
	lea	.blank(pc),a0		; Striche: Spalten 17, 19, 21 (je 2 breit)
	moveq	#17,d0
	move.w	#154,d1
	moveq	#31,d2
	bsr	scr_print
	cmp.w	#3,d4
	bhs.s	.dx
	lea	.bar(pc),a0
	move.w	d4,d0
	add.w	d0,d0
	add.w	#17,d0
	bsr	scr_print
.dx:	movem.l	(sp)+,d0-d7/a0
	rts
.hd:	dc.b	"NEW HIGH SCORE",0
.rk:	dc.b	"RANK ",0
.sc:	dc.b	"   SCORE ",0
.en:	dc.b	"ENTER YOUR NAME",0
.h1:	dc.b	"UP/DOWN: LETTER   LEFT/RIGHT: MOVE",0
	ifd	CD32
.h2:	dc.b	"RED: NEXT LETTER",0
	else
.h2:	dc.b	"FIRE: NEXT LETTER",0
	endif
.blank:	dc.b	"      ",0
.bar:	dc.b	"==",0
	even

; d0 (Langwort) mit d1 Stellen (fuehrende Nullen) nach a1 schreiben, a1 dahinter. Zerstoert d0-d2.
hs_num:
	lea	(a1,d1.w),a1
	move.l	a1,-(sp)
	subq.w	#1,d1
.d:	divul.l	#10,d2:d0
	add.b	#"0",d2
	move.b	d2,-(a1)
	dbf	d1,.d
	move.l	(sp)+,a1
	rts

; Textfarben: wie scr_textpal, dazu 4 = hellgrau, 5 = dunkelgrau
hs_pal:
	bsr	scr_textpal
	lea	scrpal+4*3,a0
	move.b	#215,(a0)+
	move.b	#205,(a0)+
	move.b	#190,(a0)+
	move.b	#120,(a0)+
	move.b	#112,(a0)+
	move.b	#104,(a0)+
	rts

; Titelmenue: Bestenliste zeigen
show_hs:
	moveq	#-1,d0
; Liste zeigen, Platz d0 hervorgehoben (-1: keiner). Feuer oder 20 s: zurueck.
hs_table:
	movem.l	d0-d7/a0-a6,-(sp)
	move.w	d0,d5
	bsr	scr_fadeout
	bsr	scr_cls
	bsr	hs_pal
	lea	.hd(pc),a0
	moveq	#20,d1
	moveq	#30,d2
	bsr	scr_big
	lea	.cap(pc),a0
	moveq	#3,d0
	moveq	#50,d1
	moveq	#5,d2
	bsr	scr_print
	lea	hstab,a5
	moveq	#0,d4			; Platz
	moveq	#66,d6			; Zeile
.ln:	lea	hsline,a1
	move.w	d4,d0
	addq.w	#1,d0
	moveq	#2,d1
	bsr	hs_num
	cmp.b	#"0",hsline		; " 1" statt "01"
	bne.s	.n0
	move.b	#" ",hsline
.n0:	move.b	#".",(a1)+
	move.b	#" ",(a1)+
	move.b	#" ",(a1)+
	move.b	(a5),(a1)+
	move.b	1(a5),(a1)+
	move.b	2(a5),(a1)+
	move.b	#" ",(a1)+
	move.b	#" ",(a1)+
	move.b	#" ",(a1)+
	move.l	6(a5),d0
	moveq	#7,d1
	bsr	hs_num
	move.b	#" ",(a1)+
	move.b	#" ",(a1)+
	move.b	#" ",(a1)+
	lea	.dt(pc),a0		; NORMAL / HARD
	cmp.b	#2,3(a5)
	bne.s	.dn
	addq.l	#7,a0
.dn:	move.b	(a0)+,(a1)+
	bne.s	.dn
	move.b	#" ",-1(a1)
	move.b	#" ",(a1)+
	moveq	#0,d0			; erreichter Abschnitt
	move.b	4(a5),d0
	cmp.w	#HS_CLEAR,d0
	bls.s	.sv
	moveq	#0,d0
.sv:	mulu.w	#9,d0
	lea	.st(pc),a0
	add.w	d0,a0
.sn:	move.b	(a0)+,(a1)+
	bne.s	.sn
	lea	hsline,a0
	moveq	#3,d0
	move.w	d6,d1
	moveq	#4,d2			; hellgrau, der neue Platz im Metallverlauf
	cmp.w	d4,d5
	bne.s	.pr
	moveq	#31,d2
.pr:	bsr	scr_print
	lea	HS_ESZ(a5),a5
	add.w	#14,d6
	addq.w	#1,d4
	cmp.w	#HS_N,d4
	blt	.ln
	bsr	scr_fadein
	move.w	#999,d7			; 20 s
.wt:	bsr	scr_frame
	btst	#4,d0
	bne.s	.out
	dbf	d7,.wt
.out:	bsr	scr_fadeout
	movem.l	(sp)+,d0-d7/a0-a6
	rts
.hd:	dc.b	"HIGH SCORES",0
.cap:	dc.b	"     NAME    SCORE   MODE    REACHED",0
.dt:	dc.b	"NORMAL",0,"HARD  ",0
.st:	dc.b	"1-1     ",0,"1-2     ",0,"2-1     ",0,"2-2     ",0,"3-1     ",0,"3-2     ",0
	dc.b	"SKY RAID",0,"ORE BELT",0,"VALLEY 1",0,"VALLEY 2",0,"REACTOR ",0,"CORE    ",0
	dc.b	"THE END ",0
	even

hschars:	dc.b	"ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-! "
HSNCH		equ	*-hschars
	even
; Standardliste: 10 Plaetze (Name, Schwierigkeit, Abschnitt, frei, Punkte)
hsdef:	dc.b	"SOL",2,HS_CLEAR,0
	dc.l	250000
	dc.b	"HRO",1,HS_CLEAR,0
	dc.l	200000
	dc.b	"NEX",1,11,0
	dc.l	150000
	dc.b	"ORE",1,10,0
	dc.l	120000
	dc.b	"SKY",1,8,0
	dc.l	90000
	dc.b	"LAB",1,6,0
	dc.l	70000
	dc.b	"FIR",1,4,0
	dc.l	50000
	dc.b	"CAV",1,2,0
	dc.l	30000
	dc.b	"AMI",1,1,0
	dc.l	20000
	dc.b	"TLH",1,0,0
	dc.l	10000
hsname:		dc.b	"PROGDIR:hiscore.dat",0
achname:	dc.b	"PROGDIR:achieve.dat",0	; alte Erfolge (wird einmal geloescht)
	even

	section	hsbss,bss
hstab:		ds.b	HS_N*HS_ESZ
hsbuf:		ds.b	HS_NVU*10	; Datei / NV-Puffer (mind. HS_LEN)
hsline:		ds.b	48
hslast:		ds.b	4		; zuletzt eingegebener Name
hsrank:		ds.w	1
hsdirty:	ds.w	1
hssaveok:	ds.w	1		; 1 = gerade wird das Titelbild geladen (Speichern erlaubt)
hsclean:	ds.w	1		; alte Erfolge schon geloescht
	even
