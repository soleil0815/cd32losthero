; The Lost Hero - Starter (0.109)
; soleil0815: "Start aus der Workbench ohne Zusatz-RAM". Das Spiel braucht fast den ganzen Chip-RAM eines A1200.
; Der Starter ist klein: er schliesst die Workbench (gibt deren Bildschirm frei), laesst das System unbenutzte
; Bibliotheken und Schriften auswerfen und laedt erst dann das eigentliche Spiel (LostHero.bin). Reicht der
; Speicher trotzdem nicht, kommt die Workbench zurueck und ein Fenster sagt in einem Satz, was zu tun ist -
; statt eines Absturzes. Nach dem Spiel kommt die Workbench wieder.

LHMAGIC	equ	$4c485354		; "LHST": das Spiel wartet dann nicht selbst auf die Workbench-Nachricht

	section	code,code
start:
	move.l	4.w,a6
	sub.l	a1,a1
	jsr	-294(a6)		; FindTask(0)
	move.l	d0,a4
	moveq	#0,d7			; d7 = Workbench-Nachricht
	tst.l	172(a4)			; pr_CLI
	bne.s	.cli
	lea	92(a4),a0
	jsr	-384(a6)		; WaitPort
	lea	92(a4),a0
	jsr	-372(a6)		; GetMsg
	move.l	d0,d7
.cli:	lea	dosname(pc),a1
	moveq	#36,d0
	jsr	-552(a6)		; OpenLibrary dos V36
	move.l	d0,d6
	beq	.nodos
	lea	intname(pc),a1
	moveq	#36,d0
	jsr	-552(a6)		; OpenLibrary intuition V36
	move.l	d0,d5
	beq	.noint
	move.l	d5,a6
	moveq	#0,d3			; 0.140: lief die Workbench? (QUIT im Titel kehrt nur dann zu ihr zurueck)
	tst.l	60(a6)			; 0.164o: ib_FirstScreen - ist ueberhaupt ein Bildschirm offen? (LockPubScreen
	beq.s	.nwb			; "Workbench" OEFFNETE sie auf dem CD32 erst - das graue Bild beim Start)
	moveq	#1,d3
.nwb:	move.l	d3,-(sp)
	move.l	a6,-(sp)		; 0.160 CD32: das Startbild (drehende CD) belegt Chip-RAM, bis ein Programm
	move.l	4.w,a6			; freeanim.library oeffnet - oeffnen und gleich schliessen gibt ihn frei
	lea	faname(pc),a1		; (A1200: gibt es nicht, nichts passiert)
	moveq	#0,d0
	jsr	-552(a6)		; OpenLibrary
	tst.l	d0
	beq.s	.nfa
	move.l	d0,a1
	jsr	-414(a6)		; CloseLibrary
.nfa:	move.l	(sp)+,a6
	move.l	a6,-(sp)		; 0.164o (soleil0815: "nie auf das graue Bild umschalten"): solange LostHero.bin von der
	move.l	4.w,a6			; CD laedt, bleibt der Bildschirm schwarz (keine Ansicht, Hintergrundfarbe schwarz)
	lea	gfxname(pc),a1
	moveq	#0,d0
	jsr	-552(a6)		; OpenLibrary graphics
	tst.l	d0
	beq.s	.ngx
	move.l	d0,a6
	sub.l	a1,a1
	jsr	-222(a6)		; LoadView(NULL)
	jsr	-270(a6)		; WaitTOF
	jsr	-270(a6)
	move.w	#0,$dff180		; COLOR00 schwarz
	move.l	a6,a1
	move.l	4.w,a6
	jsr	-414(a6)		; CloseLibrary
.ngx:	move.l	(sp)+,a6
	jsr	-78(a6)			; CloseWorkBench -> d0 = TRUE, wenn sie zu war bzw. geschlossen wurde
	move.l	d0,d4
	move.l	(sp)+,d2		; 0.140: Workbench lief (1/0) - d2 bleibt bei Bibliotheksaufrufen erhalten
	move.l	4.w,a6			; Speicher aufraeumen: eine unerfuellbare Anforderung wirft unbenutzte
	move.l	#$7ffffff0,d0		; Bibliotheken, Geraete und Schriften aus dem Speicher
	moveq	#1,d1
	jsr	-198(a6)		; AllocMem (schlaegt fehl - gewollt)
	tst.l	d0
	beq.s	.fl
	move.l	d0,a1
	move.l	#$7ffffff0,d0
	jsr	-210(a6)		; FreeMem (falls doch)
.fl:	move.l	d6,a6
	lea	game(pc),a0
	move.l	a0,d1
	jsr	-150(a6)		; LoadSeg("PROGDIR:LostHero.bin")
	move.l	d0,d3
	beq.s	.fail
	lsl.l	#2,d0
	move.l	d0,a0
	addq.l	#4,a0
	movem.l	d3-d7/a4,-(sp)
	or.l	d7,d2			; 0.140: d2 = Workbench lief oder Start aus der Workbench (sonst QUIT zeigt RESET)
	move.l	#LHMAGIC,d7
	jsr	(a0)			; das Spiel
	movem.l	(sp)+,d3-d7/a4
	move.l	d6,a6
	move.l	d3,d1
	jsr	-156(a6)		; UnLoadSeg
	bra.s	.back
.fail:	move.l	d5,a6			; zu wenig Speicher (oder Datei fehlt): Workbench zurueck, dann ein Satz
	tst.l	d4
	beq.s	.f1
	jsr	-210(a6)		; OpenWorkBench
	moveq	#0,d4
.f1:	sub.l	a0,a0
	lea	easy(pc),a1
	sub.l	a2,a2
	sub.l	a3,a3
	jsr	-588(a6)		; EasyRequestArgs
.back:	move.l	d5,a6
	tst.l	d4
	beq.s	.cl
	jsr	-210(a6)		; OpenWorkBench
.cl:	move.l	4.w,a6
	move.l	d5,a1
	jsr	-414(a6)		; CloseLibrary intuition
.noint:	move.l	4.w,a6
	move.l	d6,a1
	jsr	-414(a6)		; CloseLibrary dos
.nodos:	move.l	4.w,a6
	tst.l	d7
	beq.s	.x
	jsr	-132(a6)		; Forbid
	move.l	d7,a1
	jsr	-378(a6)		; ReplyMsg
.x:	moveq	#0,d0
	rts

easy:	dc.l	20,0			; struct EasyStruct: Groesse, Flags
	dc.l	etitle,etext,egad
dosname:	dc.b	"dos.library",0
intname:	dc.b	"intuition.library",0
game:	dc.b	"PROGDIR:LostHero.bin",0
faname:	dc.b	"freeanim.library",0
gfxname:	dc.b	"graphics.library",0
etitle:	dc.b	"The Lost Hero",0
etext:	dc.b	"Not enough Chip RAM to start the game.",10
	dc.b	"It needs about 1.9 MB. Please boot from",10
	dc.b	"disk 1 or without Workbench (early boot",10
	dc.b	"menu: both mouse buttons at power-on),",10
	dc.b	"or add Fast RAM.",0
egad:	dc.b	"OK",0
	even
