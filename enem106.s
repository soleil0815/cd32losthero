; 0.106 (soleil0815: "die Gegner sind nur umgemalt - denk an das komplette Paket"): eigenes Verhalten der Gegner in
; Giesserei (ethm 1) und Labor (ethm 2). Zustand in E_GROUP (im Lauflevel sonst unbenutzt), Zeit in E_TIMER,
; Abklingzeit bzw. Sprunggeschwindigkeit in E_VY. Jede Attacke hat ein eigenes Warnbild und einen eigenen Klang.
;   Kriecher  Giesserei = Schlackekriecher: glueht auf (0,6 s) -> spuckt Glutklumpen im Bogen
;             Labor     = Tankmutant: duckt sich knurrend (0,5 s) -> springt den Helden an
;   Waechter  Giesserei = Hammerwaechter: schiesst nicht; nah dran holt er aus (0,6 s) -> Bodenschlag, Funkenwelle
;             Labor     = Laborwaechter: hebt den Arm mit der Pistole (0,5 s) -> ein gezielter Schuss
;   Drohne    Giesserei = Funkendrohne: schwebt ueber dem Helden, Brenner zischt (0,6 s) -> Funkenregen nach unten
;             Labor     = Scannerdrohne: gleitet ruhig, roter Scanstrahl zum Boden; erfasst sie den Helden, piept
;                         sie und haelt an - 0,5 s spaeter schlaegt an dieser Stelle ein Blitz ein

TH_GLOW		equ	15		; Warnzeiten (Weltlogik 25 Hz)
TH_CROUCH	equ	12
TH_RAISE	equ	15
TH_AIM		equ	12
MB_ATK		equ	30		; 0.139: Angriff der Zwischenbosse 7-x (Bilder) - alle 6 Bilder ein Schuss
TH_HISS		equ	15
TH_LOCK		equ	12

; a2 = Gegner, d0 = x (Pixel). Rueckgabe d2: 0 = normal weiterlaufen, 1 = Bewegung erledigt
thm_enemy:
	movem.l	d0-d1/d3-d7/a0-a1,-(sp)
	move.l	hx,d4			; d4/d5 = Heldenmitte
	asr.l	#4,d4
	add.w	#22,d4
	move.l	hy,d5
	asr.l	#4,d5
	add.w	#24,d5
	move.w	d0,d6			; d6 = Gegnermitte x
	add.w	#16,d6
	tst.w	E_VY(a2)		; Abklingzeit (nur im Zustand 0 und nicht beim Sprung)
	ble.s	.c0
	tst.w	E_GROUP(a2)
	bne.s	.c0
	subq.w	#1,E_VY(a2)
.c0:	move.w	E_TYPE(a2),d1
	cmp.w	#3,d1
	beq	th_drone
	cmp.w	#2,d1
	beq	th_troop
	; ---------------- Kriecher ----------------
	move.w	E_GROUP(a2),d1
	bne.s	.cst
	tst.w	E_VY(a2)
	bgt	th_norm
	bsr	th_near			; nah genug, gleiche Hoehe, im Bild?
	bne	th_norm
	bsr	th_face
	move.w	#1,E_GROUP(a2)
	bsr	cr_spit			; 0.151: kleiner Steinwaechter 7-1 spuckt wie der Schlackekriecher
	bne.s	.lab
	move.w	#TH_GLOW,E_TIMER(a2)
	bra	th_stop
.lab:	move.w	#TH_CROUCH,E_TIMER(a2)
	move.w	#1,sndgrowl
	bra	th_stop
.cst:	cmp.w	#1,d1
	bne.s	.c2
	subq.w	#1,E_TIMER(a2)
	bgt	th_stop
	bsr	cr_spit
	bne.s	.leap
	; Schlackekriecher spuckt: Bogen auf die Stelle des Helden (24 Bilder Flugzeit)
	move.w	d4,d2
	sub.w	d6,d2
	ext.l	d2
	divs.w	#6,d2
	cmp.w	#16,d2
	ble.s	.s1
	moveq	#16,d2
.s1:	cmp.w	#-16,d2
	bge.s	.s2
	moveq	#-16,d2
.s2:	move.w	d6,d0
	subq.w	#8,d0
	move.w	E_Y(a2),d1
	addq.w	#2,d1
	moveq	#-12,d3
	move.w	#13,firetype		; Glut (5) mit Schwerkraft (+8)
	bsr	spawn_fire
	move.w	#1,sndspit
	move.w	#2,E_GROUP(a2)
	move.w	#10,E_TIMER(a2)
	bra	th_stop
.leap:	move.w	d4,d2			; Tankmutant springt: 14 Bilder in der Luft
	sub.w	d6,d2
	asl.w	#2,d2
	ext.l	d2
	divs.w	#14,d2
	cmp.w	#34,d2
	ble.s	.l1
	moveq	#34,d2
.l1:	cmp.w	#-34,d2
	bge.s	.l2
	moveq	#-34,d2
.l2:	move.w	d2,E_VX(a2)
	bne.s	.l3
	moveq	#1,d2
	move.w	d2,E_VX(a2)
.l3:	move.w	#-7,E_VY(a2)
	move.w	#2,E_GROUP(a2)
	move.w	#1,sndraise
	bra	th_stop
.c2:	cmp.w	#2,d1
	bne.s	.c3
	bsr	cr_spit
	bne	th_leap
	subq.w	#1,E_TIMER(a2)		; Schlackekriecher: kurz nachspucken
	bgt	th_stop
	bra	th_rec
.c3:	subq.w	#1,E_TIMER(a2)		; Zustand 3: Landung abfedern
	bgt	th_stop
th_rec:	clr.w	E_GROUP(a2)
	move.w	#60,E_VY(a2)
	moveq	#3,d2			; wieder Schritt (Raserei schneller)
	tst.w	E_ARMOR(a2)
	bpl.s	.r1
	moveq	#6,d2
.r1:	tst.w	E_VX(a2)
	bpl.s	.r2
	neg.w	d2
.r2:	move.w	d2,E_VX(a2)
	bra	th_stop

; Tankmutant in der Luft
th_leap:
	move.w	E_X(a2),d2
	add.w	E_VX(a2),d2
	move.w	d2,d0
	asr.w	#2,d0
	add.w	#16,d0
	tst.w	E_VX(a2)
	bmi.s	.wl
	add.w	#12,d0
	bra.s	.wc
.wl:	sub.w	#12,d0
.wc:	move.w	E_Y(a2),d1
	add.w	#12,d1
	movem.l	d0/d2,-(sp)
	bsr	solid
	bne.s	.wst
	move.l	(sp),d0			; 0.164o (soleil0815, Foto 3-2: "Mobs, die in der Wand haengen"): auch oben und unten am
	move.w	E_Y(a2),d1		; Koerper pruefen (vorher nur die Mitte - am Mauersims sprang der Krabbler hinein)
	addq.w	#3,d1
	bsr	solid
	bne.s	.wst
	move.l	(sp),d0
	move.w	E_Y(a2),d1
	add.w	#21,d1
	bsr	solid
	bne.s	.wst
	move.l	(sp),d0
	bsr	stamp_col		; 0.164o: auch der Springer bleibt vor einem Stampfer
.wst:	movem.l	(sp)+,d0/d2
	bne.s	.wall
	move.w	d2,E_X(a2)
	bra.s	.vy
.wall:	move.w	E_VX(a2),d2		; Wand: Richtung merken, nicht weiter
	asr.w	#4,d2
	bne.s	.w1
	moveq	#1,d2
	tst.w	E_VX(a2)
	bpl.s	.w1
	moveq	#-1,d2
.w1:	move.w	d2,E_VX(a2)
.vy:	move.w	E_VY(a2),d2
	add.w	d2,E_Y(a2)
	cmp.w	#8,d2
	bge.s	.v1
	addq.w	#1,E_VY(a2)
.v1:	tst.w	d2
	bmi.s	.up
	move.w	E_X(a2),d0		; faellt: Boden unter den Fuessen?
	asr.w	#2,d0
	add.w	#16,d0
	move.w	E_Y(a2),d1
	add.w	#24,d1
	bsr	solid
	beq.s	.air
	move.w	E_Y(a2),d1		; auf die Kachel setzen
	add.w	#24,d1
	and.w	#$fff0,d1
	sub.w	#24,d1
	move.w	d1,E_Y(a2)
	clr.w	E_VY(a2)
	move.w	#3,E_GROUP(a2)
	move.w	#12,E_TIMER(a2)
	move.w	#2,shake
	bra	th_stop
.up:	move.w	E_X(a2),d0		; Decke?
	asr.w	#2,d0
	add.w	#16,d0
	move.w	E_Y(a2),d1
	addq.w	#2,d1
	bsr	solid
	beq.s	.air
	clr.w	E_VY(a2)
.air:	move.w	E_Y(a2),d1		; aus der Welt gefallen
	cmp.w	v_lh,d1
	blt	th_stop
	clr.w	E_ALIVE(a2)
	clr.w	nearcnt
	bra	th_stop

; ---------------- Waechter ----------------
th_troop:
	move.w	E_GROUP(a2),d1
	bne.s	.st
	tst.w	E_VY(a2)
	bgt	th_norm
	move.w	d4,d2			; waagerechter Abstand
	sub.w	d6,d2
	bpl.s	.a
	neg.w	d2
.a:	move.w	d5,d3			; senkrecht (Mitte Waechter = E_Y+16)
	sub.w	E_Y(a2),d3
	sub.w	#16,d3
	bpl.s	.b
	neg.w	d3
.b:	cmp.w	#36,d3
	bgt	th_norm
	cmp.w	#1,ethm
	bne.s	.lab
	cmp.w	#46,d2			; Hammer: erst ganz nah
	bgt	th_norm
	bsr	th_face
	move.w	#1,E_GROUP(a2)
	move.w	#TH_RAISE,E_TIMER(a2)
	move.w	#1,sndraise
	bra	th_stop
.lab:	cmp.w	#150,d2
	bgt	th_norm
	bsr	th_onscr
	bne	th_norm
	bsr	th_face
	move.w	#1,E_GROUP(a2)
	move.w	#TH_AIM,E_TIMER(a2)
	bra	th_stop
.st:	cmp.w	#2,d1			; 0.139: Zwischenboss 7-x feuert waehrend des ganzen Angriffs (mb_fire)
	bne.s	.st1
	cmp.l	guardp,a2
	bne.s	.st1
	cmp.w	#10,level
	blt.s	.st1
	bsr	mb_fire
.st1:	subq.w	#1,E_TIMER(a2)
	bgt	th_stop
	cmp.w	#1,d1
	bne	.end
	move.w	#2,E_GROUP(a2)
	cmp.l	guardp,a2		; 0.139: Zwischenboss 7-x - Salve statt eines Schusses
	bne.s	.st2
	cmp.w	#10,level
	blt.s	.st2
	move.w	#MB_ATK,E_TIMER(a2)
	bra	th_stop
.st2:	cmp.w	#1,ethm
	bne.s	.fire
	; Hammer schlaegt auf: Wumms, Bildwackeln, Funkenwelle am Boden in Blickrichtung
	move.w	#12,E_TIMER(a2)
	move.w	#1,sndslam
	move.w	#5,shake
	move.w	E_X(a2),d0
	asr.w	#2,d0
	moveq	#-12,d2
	tst.w	E_VX(a2)
	bmi.s	.h1
	add.w	#24,d0
	moveq	#12,d2
	bra.s	.h2
.h1:	subq.w	#8,d0
.h2:	move.w	E_Y(a2),d1
	add.w	#20,d1
	moveq	#0,d3
	movem.l	d0-d2,-(sp)
	move.w	#5,firetype
	bsr	spawn_fire
	movem.l	(sp)+,d0-d2
	addq.w	#4,d0
	bsr	spawn_spark
	move.w	d4,d2			; direkt unter dem Hammer: Treffer
	sub.w	d6,d2
	bpl.s	.h3
	neg.w	d2
.h3:	cmp.w	#40,d2
	bgt	th_stop
	moveq	#4,d0
	bsr	hurt
	bra	th_stop
.fire:	move.w	#7,E_TIMER(a2)		; Laborwaechter: ein gezielter Schuss aus der Pistole
	move.w	E_X(a2),d0
	asr.w	#2,d0
	subq.w	#6,d0
	tst.w	E_VX(a2)
	bmi.s	.f1
	add.w	#40,d0
.f1:	move.w	E_Y(a2),d1
	add.w	#10,d1
	move.w	#1,firetype
	bsr	aim_from
	bra	th_stop
.end:	clr.w	E_GROUP(a2)
	move.w	#40,E_VY(a2)
	cmp.w	#2,ethm
	bne	th_stop
	move.w	#50,E_VY(a2)
	bra	th_stop

; ---------------- Drohnen ----------------
th_drone:
	tst.b	E_ALIVE(a2)		; 0.149: 7-2 Fledermaus - kein Scanner: schwebt ueber dem Helden und stoesst
	bne.s	.bat			; herab wie die Funkendrohne der Giesserei
	cmp.w	#1,ethm
	bne	th_scan
.bat:
	; Funkendrohne: haelt sich ueber dem Kopf des Helden (Zustand 0), sonst steht sie
	tst.w	E_GROUP(a2)
	bne	.att
	move.w	d4,d2
	sub.w	d6,d2
	cmp.w	#200,d2			; erst in der Naehe hinter dem Helden her (sonst kaemen alle auf einmal)
	bgt	.wob
	cmp.w	#-200,d2
	blt	.wob
	moveq	#2,d3
	cmp.w	#3,d2
	bgt.s	.mv
	moveq	#-2,d3
	cmp.w	#-3,d2
	blt.s	.mv
	moveq	#0,d3
.mv:	tst.w	d3
	beq.s	.hy
	move.w	d3,E_VX(a2)
	move.w	d6,d0
	add.w	d3,d0
	add.w	d3,d0
	add.w	d3,d0
	add.w	d3,d0
	add.w	d3,d0
	add.w	d3,d0
	add.w	d3,d0
	move.w	E_Y(a2),d1
	add.w	#12,d1
	movem.l	d0/d3,-(sp)
	bsr	solid
	bne.s	.mvs
	move.l	(sp),d0			; 0.164 (soleil0815: "die Fledermaeuse haengen teilweise in den Waenden"): auch oben
	move.w	E_Y(a2),d1		; und unten am Koerper pruefen (vorher nur die Mitte - Simse liessen sie hinein)
	addq.w	#3,d1
	bsr	solid
	bne.s	.mvs
	move.l	(sp),d0
	move.w	E_Y(a2),d1
	add.w	#21,d1
	bsr	solid
.mvs:	movem.l	(sp)+,d0/d3
	bne.s	.hy
	asl.w	#2,d3
	add.w	d3,E_X(a2)
.hy:	move.w	d5,d2			; Zielhoehe: Unterkante 18 Pixel ueber dem Kopf
	sub.w	#24+18+24,d2
	bsr	th_hover
	; Angriff, wenn ueber dem Helden und abgeklungen
	tst.w	E_VY(a2)
	bgt	.wob
	move.w	d4,d2
	sub.w	d6,d2
	bpl.s	.a1
	neg.w	d2
.a1:	cmp.w	#18,d2
	bgt	.wob
	move.w	d5,d2
	sub.w	E_Y(a2),d2
	ble	.wob
	cmp.w	#130,d2
	bgt	.wob
	move.w	#1,E_GROUP(a2)
	move.w	#TH_HISS,E_TIMER(a2)
	move.w	#1,sndhiss
	bra	.wob
.att:	subq.w	#1,E_TIMER(a2)
	cmp.w	#1,E_GROUP(a2)
	bne.s	.spr
	tst.w	E_TIMER(a2)
	bgt	.wob
	move.w	#2,E_GROUP(a2)
	move.w	#18,E_TIMER(a2)
	bra	.wob
.spr:	move.w	E_TIMER(a2),d2		; Funken spruehen, alle 3 Bilder einer
	ble.s	.sp9
	ext.l	d2
	divu.w	#3,d2
	swap	d2
	tst.w	d2
	bne.s	.wob
	move.w	rnd,d2
	mulu.w	#25173,d2
	add.w	#13849,d2
	move.w	d2,rnd
	lsr.w	#8,d2
	and.w	#7,d2
	subq.w	#3,d2
	move.w	d6,d0
	subq.w	#8,d0
	move.w	E_Y(a2),d1
	add.w	#14,d1
	moveq	#6,d3
	move.w	#13,firetype
	bsr	spawn_fire
	bra.s	.wob
.sp9:	clr.w	E_GROUP(a2)
	move.w	#50,E_VY(a2)
.wob:	move.w	E_ANIM(a2),d2		; leichtes Schweben (nicht beim Spruehen)
	tst.w	E_GROUP(a2)
	beq.s	.w0
	moveq	#0,d2
	bra.s	.w1
.w0:	lsr.w	#1,d2
	and.w	#31,d2
	lea	sintab,a0
	move.b	(a0,d2.w),d2
	ext.w	d2
	asr.w	#2,d2
.w1:	add.w	E_BASEY(a2),d2
	move.w	d2,E_Y(a2)
	bra	th_stop

; Scannerdrohne (0.107, soleil0815: "wackelt, der Strahl geht nie aus, ohne Schaden kommt man nicht durch"):
; Takt: 3 s Strahl an (gleitet ruhig auf den Helden zu) -> hat er dich: Piepen, sie haelt an, 0,5 s spaeter Blitz ->
; danach 3 s ganz aus (dann kommt man sicher vorbei). Nur EIN Strahl gleichzeitig im ganzen Bild (scanact).
; Der Strahl selbst macht keinen Schaden, nur der Blitz. Hoehe bleibt fest (kein Auf und Ab).
SCANON		equ	75
SCANOFF		equ	75
th_scan:
	move.w	E_BASEY(a2),E_Y(a2)
	cmp.w	#8,E_GROUP(a2)		; 0.125: Uebungsdrohne (3-1, hinter der Scanner-Tafel): erwischt sie einen, gibt es
	bne.s	.np			; nur Alarm - E_ARMOR-Grundwert -600 statt -200
	clr.w	E_GROUP(a2)
	move.w	#-600,E_ARMOR(a2)
	move.w	#-1,E_VX(a2)
.np:	move.w	E_GROUP(a2),d1
	cmp.w	#3,d1
	beq	.off
	tst.w	d1
	bne	.lk
	bsr	th_claim		; Zustand 0: Strahl nur fuer den Besitzer
	beq.s	.own
	move.w	#3,E_GROUP(a2)
	move.w	#10,E_VY(a2)
	bra	th_stop
.own:	tst.w	E_VY(a2)		; Strahlzeit vorbei -> aus
	bgt.s	.sc
	bra	.toff
.sc:	tst.w	E_ARMOR(a2)		; 0.125 (soleil0815: "die Drohnen stehen an der Wand - sie muessen sich bewegen, damit
	bne.s	.pt			; im Strahl Luecken entstehen"): sie patrouilliert gleichmaessig hin und her,
	move.w	#-200,E_ARMOR(a2)	; 48 Pixel um ihren Platz (E_ARMOR = Versatz - 200, bleibt negativ = kein Panzer)
	move.w	#-1,E_VX(a2)
.pt:	move.w	frame,d0		; ein halbes Pixel je Bild - man kann den Takt lesen und durch die Luecke
	btst	#0,d0
	bne.s	.hz
	move.w	E_VX(a2),d3
	move.w	E_ARMOR(a2),d0
	add.w	d3,d0
	cmp.w	#-400,d0		; Uebungsdrohne: Grundwert -600
	bgt.s	.pb
	add.w	#400,d0
.pb:	cmp.w	#-200-48,d0
	blt.s	.rev
	cmp.w	#-200+48,d0
	bgt.s	.rev
	move.w	d6,d0			; Wand vor ihr? -> umkehren
	tst.w	d3			; 0.164r (soleil0815, 3-2: "die Drohnen sind teilweise unsichtbar"): an der
	bmi.s	.m1			; Vorderkante nicht nur in der Mitte pruefen (Simse liessen sie halb in den Fels,
	add.w	#17,d0			; wurde dort nicht gezeichnet), dazu oben und unten am Koerper wie bei der Fledermaus
	bra.s	.m2
.m1:	sub.w	#17,d0
.m2:	movem.l	d0/d3,-(sp)
	move.w	E_Y(a2),d1
	addq.w	#3,d1
	bsr	solid
	bne.s	.ms
	move.l	(sp),d0
	move.w	E_Y(a2),d1
	add.w	#12,d1
	bsr	solid
	bne.s	.ms
	move.l	(sp),d0
	move.w	E_Y(a2),d1
	add.w	#21,d1
	bsr	solid
.ms:	movem.l	(sp)+,d0/d3
	bne.s	.rev
	add.w	d3,E_ARMOR(a2)
	asl.w	#2,d3
	add.w	d3,E_X(a2)
	bra.s	.hz
.rev:	neg.w	E_VX(a2)
.hz:	bsr	th_beam
	tst.w	ball			; 0.125: der Scanner sieht nur Grosses - die Kugel rollt unbemerkt durch
	bne	th_stop
	bsr	herobox			; Held im Strahl?
	move.w	E_X(a2),d0
	asr.w	#2,d0
	add.w	#13,d0
	move.w	d0,d2
	addq.w	#6,d2
	move.w	E_Y(a2),d1
	add.w	#22,d1
	move.w	E_TIMER(a2),d3		; (E_TIMER = Strahlende)
	bsr	overlap
	beq	th_stop
	move.w	#1,E_GROUP(a2)
	move.w	#TH_LOCK,E_ANIM(a2)	; (Zeit im Anim-Zaehler rueckwaerts - E_TIMER haelt das Strahlende)
	bra	th_stop
.lk:	bsr	th_claim
	subq.w	#2,E_ANIM(a2)		; laeuft +1 je Bild mit: netto -1
	cmp.w	#1,E_GROUP(a2)
	bne.s	.bo
	tst.w	E_ANIM(a2)
	bgt	th_stop
	move.w	#2,E_GROUP(a2)		; Einschlag
	move.w	#8,E_ANIM(a2)
	move.w	#1,sndarc
	move.w	#2,flashcnt
.bo:	cmp.w	#5,E_ANIM(a2)		; die ersten 4 Bilder des Blitzes treffen
	blt.s	.b9
	bsr	herobox
	move.w	E_X(a2),d0
	asr.w	#2,d0
	add.w	#8,d0
	move.w	d0,d2
	add.w	#16,d2
	move.w	E_Y(a2),d1
	add.w	#20,d1
	move.w	E_TIMER(a2),d3
	bsr	overlap
	beq.s	.b9
	cmp.w	#-400,E_ARMOR(a2)	; 0.125: Uebungsdrohne - kein Schaden, nur Alarm
	bgt.s	.bh
	move.w	#2,sndalarm
	bra.s	.b9
.bh:	moveq	#3,d0
	bsr	hurt
.b9:	tst.w	E_ANIM(a2)
	bgt	th_stop
.toff:	move.w	#3,E_GROUP(a2)		; Strahl aus
	move.w	#SCANOFF,E_VY(a2)
	cmp.l	scanact,a2
	bne	th_stop
	clr.l	scanact
	bra	th_stop
.off:	cmp.l	scanact,a2
	bne.s	.o1
	clr.l	scanact
.o1:	subq.w	#1,E_VY(a2)
	bgt	th_stop
	bsr	th_claim		; Pause vorbei - an, wenn kein anderer Strahl leuchtet
	bne.s	.o2
	clr.w	E_GROUP(a2)
	move.w	#SCANON,E_VY(a2)
	clr.w	E_TIMER(a2)
	bra	th_stop
.o2:	move.w	#8,E_VY(a2)
	bra	th_stop

; darf diese Drohne den Strahl haben? -> Z gesetzt (und sie haelt ihn)
th_claim:
	move.l	scanact,d2
	beq.s	.take
	cmp.l	a2,d2
	beq.s	.own
	move.l	d2,a0
	tst.w	E_ALIVE(a0)
	beq.s	.take
	move.w	frame,d2		; Besitzer laenger nicht bewegt (ausserhalb) -> frei
	sub.w	scanfrm,d2
	cmp.w	#12,d2
	bgt.s	.take
	moveq	#1,d2
	rts
.take:	move.l	a2,scanact
.own:	move.w	frame,scanfrm
	moveq	#0,d2
	rts

; Strahlende (Boden unter der Drohne) nach E_TIMER, alle 4 Bilder neu
th_beam:
	move.w	frame,d2
	and.w	#3,d2
	beq.s	.go
	tst.w	E_TIMER(a2)
	bne.s	.x
.go:	move.w	E_X(a2),d0
	asr.w	#2,d0
	add.w	#16,d0
	move.w	E_Y(a2),d1
	add.w	#24,d1
	moveq	#9,d3
	cmp.w	#10,level		; 0.133 (soleil0815: "bei einer Scandrohne reicht der Strahl nie bis zum Boden"): in den
	blt.s	.l			; hohen Hallen von 7-1/7-2 sucht der Strahl bis zu 30 Kacheln tief nach dem Boden
	moveq	#29,d3
.l:	movem.l	d0/d3,-(sp)
	bsr	solid
	movem.l	(sp)+,d0/d3
	bne.s	.f
	add.w	#16,d1
	dbf	d3,.l
.f:	and.w	#$fff0,d1
	move.w	d1,E_TIMER(a2)
.x:	rts

; Schwebehoehe E_BASEY einen Pixel auf d2 zu, wenn dort Luft ist
th_hover:
	move.w	E_BASEY(a2),d3
	cmp.w	d2,d3
	beq.s	.x
	blt.s	.dn
	moveq	#-1,d2
	bra.s	.d
.dn:	moveq	#1,d2
.d:	move.w	d3,d1
	add.w	d2,d1
	tst.w	d2
	bmi.s	.u
	add.w	#26,d1
	bra.s	.c
.u:	subq.w	#2,d1
.c:	movem.l	d1-d2,-(sp)		; 0.164: links, Mitte und rechts pruefen (vorher nur die Mitte - mit einem Fluegel
	move.w	E_X(a2),d0		; in der Decke oder einem Sims)
	asr.w	#2,d0
	add.w	#16,d0
	bsr	solid
	bne.s	.cx
	move.l	(sp),d1
	move.w	E_X(a2),d0
	asr.w	#2,d0
	addq.w	#4,d0
	bsr	solid
	bne.s	.cx
	move.l	(sp),d1
	move.w	E_X(a2),d0
	asr.w	#2,d0
	add.w	#28,d0
	bsr	solid
.cx:	movem.l	(sp)+,d1-d2
	bne.s	.x
	add.w	d2,E_BASEY(a2)
.x:	rts

; Gegner blickt zum Helden (E_VX behaelt den Betrag)
th_face:
	move.w	E_VX(a2),d2
	bpl.s	.p
	neg.w	d2
.p:	bne.s	.q
	moveq	#3,d2
.q:	cmp.w	d6,d4
	bge.s	.r
	neg.w	d2
.r:	move.w	d2,E_VX(a2)
	rts

; Kriecher: Held nah (Giesserei 130, Labor 120 Pixel), gleiche Hoehe, Gegner im Bild -> Z gesetzt
th_near:
	move.w	d4,d2
	sub.w	d6,d2
	bpl.s	.a
	neg.w	d2
.a:	move.w	#130,d3
	cmp.w	#1,ethm
	beq.s	.b
	moveq	#120,d3
.b:	cmp.w	d3,d2
	bgt.s	.no
	move.w	d5,d2
	sub.w	E_Y(a2),d2
	sub.w	#12,d2
	bpl.s	.c
	neg.w	d2
.c:	cmp.w	#40,d2
	bgt.s	.no
	bra.s	th_onscr
.no:	moveq	#1,d2
	rts
; Gegner sichtbar? -> Z gesetzt
th_onscr:
	move.w	d6,d2
	sub.w	camx,d2
	bmi.s	.no
	cmp.w	#320,d2
	bgt.s	.no
	move.w	E_Y(a2),d2
	sub.w	camy,d2
	bmi.s	.no
	cmp.w	#GH-16,d2
	bgt.s	.no
	moveq	#0,d2
	rts
.no:	moveq	#1,d2
	rts

th_norm:
	movem.l	(sp)+,d0-d1/d3-d7/a0-a1
	moveq	#0,d2
	rts
; 0.151 (soleil0815: "zwei Springer braucht man nicht - lass die kleinen Steinwaechter schiessen"): Z = 1, wenn der
; Kriecher spuckt statt springt - in der Giesserei alle, in 7-1 der kleine Steinwaechter (der Krabbler springt weiter)
cr_spit:
	cmp.w	#1,ethm
	beq.s	.x
	cmp.w	#10,level
	bne.s	.x
	tst.b	E_ALIVE(a2)
	bne.s	.x
	cmp.w	d0,d0
.x:	rts

th_stop:
	movem.l	(sp)+,d0-d1/d3-d7/a0-a1
	moveq	#1,d2
	rts

;-----------------------------------------------------------------------------
; Zeichnen der Kriecher, Waechter, Drohnen (alle Themen), dazu Panzer, Raserei und Effekte. a2 = Gegner.
thm_draw:
	move.w	E_TYPE(a2),d4
	tst.w	ethm
	beq	.std
	cmp.w	#3,d4
	beq	.std
	cmp.w	#2,d4
	beq	.tr
	; Kriecher (5 Bilder je Richtung)
	move.w	E_ANIM(a2),d1
	lsr.w	#2,d1
	and.w	#3,d1
	move.w	E_GROUP(a2),d2
	beq.s	.c9
	moveq	#4,d1
	cmp.w	#1,d2
	bne.s	.c1
	bsr	cr_spit			; Schlackekriecher / kleiner Steinwaechter: Aufgluehen flackert
	bne.s	.c9
	btst	#1,E_TIMER+1(a2)
	beq.s	.c9
	moveq	#0,d1
	bra.s	.c9
.c1:	moveq	#2,d1			; Sprung / Spucken
	cmp.w	#3,d2
	bne.s	.c9
	moveq	#4,d1			; Landung: geduckt
.c9:	tst.w	E_VX(a2)
	bmi.s	.cl
	addq.w	#5,d1
.cl:	mulu.w	#RB_ECRAWL_STEP,d1
	lea	musbufB+RB_OFS+RB_ECRAWL,a0
	tst.b	E_ALIVE(a2)		; 0.149: 7-1 Krabbler (zweiter Kriecher im Waechter-Platz)
	beq.s	.cl2
	lea	musbufB+RB_OFS+RB_EALT,a0
.cl2:	add.l	d1,a0
	lea	RB_ECRAWL_MOFS(a0),a1
	moveq	#RB_ECRAWL_WW,d2
	moveq	#RB_ECRAWL_H,d3
	move.w	E_X(a2),d0
	asr.w	#2,d0
	move.w	E_Y(a2),d1
	bsr	.put
	bra	.ovl
.tr:	cmp.l	guardp,a2		; 0.139: Zwischenboss in 7-1 (Kuehlwaechter) / 7-2 (Kernwaechter) - eigene Bilder
	bne.s	.tr0
	cmp.w	#10,level
	bge	mb_draw
.tr0:	cmp.w	#10,level		; 0.149: 7-1 grosser Steinwaechter - symmetrisch, 4 Gleitbilder, 4 Auge, 5 Feuer
	bne.s	.tsn			; (Feuer nach rechts = Bild 6, gespiegelt)
	move.w	E_ANIM(a2),d1
	lsr.w	#2,d1
	and.w	#3,d1
	move.w	E_GROUP(a2),d2
	beq	.tl
	moveq	#3,d1
	add.w	d2,d1
	cmp.w	#5,d1
	bne	.tl
	tst.w	E_VX(a2)
	bmi	.tl
	moveq	#6,d1
	bra	.tl
.tsn:	move.w	E_ANIM(a2),d1		; Waechter (6 Bilder je Richtung, 48 x 36)
	lsr.w	#2,d1
	and.w	#3,d1
	move.w	E_GROUP(a2),d2
	bne.s	.t8
	cmp.w	#2,ethm			; 0.125 Laufroboter (soleil0815: "steht stocksteif"): Bild nach Standort - alle 5 Pixel
	bne.s	.t9			; ein Laufbild (6 je Richtung), kein Rutschen; steht er, bleibt der Schritt stehen
	move.w	E_X(a2),d2		; (0.107 sprang er bei jedem stehenden Bild auf das Standbild - daher das Zucken)
	asr.w	#2,d2
	tst.w	E_VX(a2)		; nach links gespiegelt: Weg rueckwaerts zaehlen, sonst liefe er im Krebsgang
	bpl.s	.t6
	neg.w	d2
.t6:	ext.l	d2
	divs.w	#5,d2
	ext.l	d2
	divs.w	#6,d2
	swap	d2
	tst.w	d2
	bpl.s	.t7
	addq.w	#6,d2
.t7:	move.w	d2,d1
	bra.s	.t9
.t8:	cmp.w	#2,ethm			; 0.125: der Laufroboter zielt mit dem Arm vorn - er bleibt im Schritt stehen
	beq.s	.t9g
	moveq	#3,d1
	add.w	d2,d1			; 1 -> 4 (Ausholen / Arm hoch), 2 -> 5 (Schlag / Schuss)
	bra.s	.t9
.t9g:	moveq	#0,d1
.t9:	tst.w	E_VX(a2)
	bmi.s	.tl
	addq.w	#6,d1
.tl:	mulu.w	#RB_ETROOP_STEP,d1
	lea	musbufB+RB_OFS+RB_ETROOP,a0
	add.l	d1,a0
	lea	RB_ETROOP_MOFS(a0),a1
	moveq	#RB_ETROOP_WW,d2
	moveq	#RB_ETROOP_H,d3
	move.w	E_X(a2),d0
	asr.w	#2,d0
	subq.w	#8,d0
	move.w	E_Y(a2),d1
	subq.w	#4,d1
	bsr	.put
	rts
.std:	cmp.w	#3,d4			; 0.149: 7-2 Fledermaus (zweiter Flieger im Waechter-Platz)
	bne.s	.std0
	tst.b	E_ALIVE(a2)
	beq.s	.std0
	move.w	E_ANIM(a2),d1
	lsr.w	#2,d1
	and.w	#3,d1
	mulu.w	#RB_EDRONE_STEP,d1
	lea	musbufB+RB_OFS+RB_EALT,a0
	add.l	d1,a0
	lea	RB_EDRONE_MOFS(a0),a1
	moveq	#RB_EDRONE_WW,d2
	moveq	#RB_EDRONE_H,d3
	move.w	E_X(a2),d0
	asr.w	#2,d0
	move.w	E_Y(a2),d1
	bra	.put
.std0:	move.w	E_ANIM(a2),d1		; wie bisher (Hoehle; Drohnen ueberall)
	lsr.w	#2,d1
	and.w	#3,d1
	cmp.w	#2,ethm			; 0.107: Scannerdrohne ohne Kippbilder (soleil0815: "wackelt links und rechts")
	bne.s	.sd0
	cmp.w	#3,d4
	bne.s	.sd0
	moveq	#0,d1
.sd0:
	move.w	d4,d0
	subq.w	#1,d0
	lsl.w	#3,d0
	tst.w	E_VX(a2)
	bmi.s	.sl
	addq.w	#4,d0
.sl:	add.w	d1,d0
	lsl.w	#3,d0
	lea	enemgfx,a0
	move.l	4(a0,d0.w),a1
	move.l	(a0,d0.w),a0
	bsr	esize
	moveq	#3,d2
	move.w	d5,d3
	move.w	E_X(a2),d0
	asr.w	#2,d0
	move.w	E_Y(a2),d1
	bsr	.put
	cmp.w	#3,E_TYPE(a2)
	bne.s	.ovl
	tst.w	ethm
	bne	th_fx
	rts
	; Panzer (heil / gesprungen) vorn, Raserei: rote Risse flackern
.ovl:	cmp.w	#1,E_TYPE(a2)
	bne.s	.x
	move.w	E_ARMOR(a2),d4
	beq.s	.x
	bmi.s	.rage
	tst.w	bobskip
	bne.s	.x
	moveq	#0,d1			; Bild: 0 heil, 1 gesprungen (die zweite Haelfte)
	cmp.w	#ARMHP/2,d4
	bgt.s	.a0
	moveq	#16,d1
.a0:	move.w	E_X(a2),d0
	asr.w	#2,d0
	tst.w	E_VX(a2)
	bmi.s	.a1
	add.w	#17,d0
	bra.s	.a3
.a1:	subq.w	#1,d0
.a3:	lea	bobgfx+ARMR_0_D,a0
	lea	bobgfx+ARMR_0_M,a1
	tst.w	d1
	beq.s	.a2
	lea	bobgfx+ARMR_1_D,a0
	lea	bobgfx+ARMR_1_M,a1
.a2:	move.w	E_Y(a2),d1
	addq.w	#6,d1
	moveq	#ARMR_WW,d2
	moveq	#ARMR_H,d3
	bra.s	.put
.rage:	tst.w	bobskip			; 0.107: Raserei immer sichtbar (vorher nur jedes zweite Bild)
	bne.s	.x
	lea	bobgfx+RAGE_0_D,a0
	lea	bobgfx+RAGE_0_M,a1
	moveq	#RAGE_WW,d2
	moveq	#RAGE_H,d3
	move.w	E_X(a2),d0
	asr.w	#2,d0
	move.w	E_Y(a2),d1
.put:	movem.l	d4-d7/a2-a3,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d4-d7/a2-a3
.x:	rts

; Effekte der Drohnen: Brenner (Giesserei), Scanstrahl und Blitz (Labor)
th_fx:
	tst.w	bobskip
	bne	.x
	tst.b	E_ALIVE(a2)		; 0.149: Fledermaus ohne Brenner/Scanstrahl
	bne	.x
	cmp.w	#1,ethm
	bne.s	.scan
	tst.w	E_GROUP(a2)		; Funkendrohne: Brenner zuendet / spruehen - Funken an der Duese
	beq	.x
	move.w	E_ANIM(a2),d2
	and.w	#3,d2
	lsl.w	#3,d2
	lea	embtab,a0
	move.l	4(a0,d2.w),a1
	move.l	(a0,d2.w),a0
	move.w	E_X(a2),d0
	asr.w	#2,d0
	addq.w	#8,d0
	move.w	E_Y(a2),d1
	add.w	#18,d1
	moveq	#EMBER_WW,d2
	moveq	#EMBER_H,d3
	bra	.put
.scan:	cmp.w	#3,E_GROUP(a2)		; aus: kein Strahl
	beq	.x
	move.w	E_X(a2),d6		; d6 = x des Strahls (16 breit), d5 = y, d4 = Ende
	asr.w	#2,d6
	addq.w	#8,d6
	move.w	E_Y(a2),d5
	add.w	#22,d5
	move.w	E_TIMER(a2),d4
	sub.w	#16,d4
	move.w	E_GROUP(a2),d7
	cmp.w	#1,d7
	bne.s	.s0
	btst	#1,E_ANIM+1(a2)		; erfasst: Strahl blinkt, Zielring am Boden
	bne.s	.s0
	bra.s	.ring
.s0:	movem.l	d0-d3,-(sp)		; 0.164o (soleil0815: "Volllast - nichts darf ruckeln"): Strahlstuecke ueber leerer
	move.w	d6,d0			; Luft wie die Luftsaeulen ohne Sichern zeichnen (sieht gleich aus; mit Rand fuer
	subq.w	#4,d0			; das Zucken des Blitzes)
	move.w	d5,d1
	move.w	d4,d3
	sub.w	d5,d3
	add.w	#SCAN_H+16,d3
	moveq	#SCAN_WW+1,d2
	bsr	airprep
	move.w	d5,d1			; 0.164u: alle Strahlstuecke auf einmal pruefen (airmask) statt je Stueck
	move.w	d4,d2
	sub.w	d5,d2
	bmi.s	.am0
	asr.w	#4,d2
	addq.w	#1,d2
	moveq	#SCAN_H,d3
	bsr	airmask
	bra.s	.am1
.am0:	clr.l	airfm
	clr.l	airsm
.am1:	movem.l	(sp)+,d0-d3
	moveq	#0,d3			; Phase fuer den gestrichelten Strahl
	btst	#1,frame+1
	beq.s	.l
	moveq	#16,d3
.l:	cmp.w	d4,d5
	bgt.s	.ring
.full:	move.w	d6,d0			; 0.107: durchgehender Strahl (kein Flimmern)
	cmp.w	#2,d7			; Blitz: zuckt seitlich
	bne.s	.nz
	move.w	d5,d1
	lsr.w	#3,d1
	add.w	frame,d1
	and.w	#3,d1
	subq.w	#2,d1
	add.w	d1,d1
	add.w	d1,d0
.nz:	move.w	d5,d1
	lea	bobgfx+SCAN_0_D,a0
	lea	bobgfx+SCAN_0_M,a1
	moveq	#SCAN_WW,d2
	movem.l	d3,-(sp)
	moveq	#SCAN_H,d3
	lsr.w	airsm+2			; 0.164u: halb (ueber einem frueheren BOB) - Datenzeiger ungerade
	bcc.s	.sf1
	addq.l	#1,a0
.sf1:	lsr.w	airfm+2			; schnell - Maskenzeiger ungerade
	bcc.s	.sfn
	addq.l	#1,a1			; Merker: schneller Weg in bob_draw_n
.sfn:	bsr	.put
	movem.l	(sp)+,d3
.skp:	eor.w	#16,d3
	add.w	#16,d5
	bra.s	.l
.ring:	cmp.w	#2,d7
	beq.s	.hit
	tst.w	d7
	beq.s	.x
	move.w	d6,d0
	move.w	d4,d1
	addq.w	#4,d1
	btst	#0,frame+1		; Zielpunkt: knisternde Kugel am Boden
	beq.s	.r0
	lea	bobgfx+ZAPG_0_D,a0
	lea	bobgfx+ZAPG_0_M,a1
	bra.s	.r1
.r0:	lea	bobgfx+ZAPG_1_D,a0
	lea	bobgfx+ZAPG_1_M,a1
.r1:	moveq	#ZAPG_WW,d2
	moveq	#ZAPG_H,d3
	bra	.put
.hit:	move.w	d6,d0			; Einschlag am Boden
	subq.w	#8,d0
	move.w	d4,d1
	lea	bobgfx+ZAPH_1_D,a0
	lea	bobgfx+ZAPH_1_M,a1
	moveq	#ZAPH_WW,d2
	moveq	#ZAPH_H,d3
.put:	movem.l	d4-d7/a2-a3,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d4-d7/a2-a3
.x:	rts

;-----------------------------------------------------------------------------
; 0.139 (soleil0815: "keine Zwischenbosse, in dem Level ist nichts los"): Zwischenbosse der letzten Abschnitte aus seinen
; Blaettern (mb139.py), Bilder im Deko-Bereich von musbufA. Zustand wie beim Laborwaechter (E_GROUP 0 laufen,
; 1 zielen, 2 schiessen).
;   7-1 Kuehlwaechter 48 x 48: Laufbild nach Standort (alle 6 Pixel), Zielen, Spruehen (80 breit, Kegel vorn)
;   7-2 Kernwaechter 48 x 40: schwebt (Duesen flackern, wippt), klappt beim Zielen auf, Kern offen beim Schuss
mb_draw:
	move.w	E_X(a2),d0
	asr.w	#2,d0
	subq.w	#8,d0
	cmp.w	#10,level
	bne	.sn
	move.w	E_GROUP(a2),d2
	beq.s	.wwk
	cmp.w	#2,d2
	beq.s	.wsp
	moveq	#4,d1			; zielen
	bra.s	.wb
.wwk:	move.w	E_X(a2),d1		; laufen: Bild nach Standort (kein Rutschen)
	asr.w	#2,d1
	ext.l	d1
	divs.w	#6,d1			; 0.141 (soleil0815: "der humpelt"): Gemini-Blatt hat Schritt, Mitte, Durchschwung,
	ext.l	d1			; Schritt - als Kreis 0-1-2-3 sprang er vom Schritt in den Schritt. Jetzt hin und
	divs.w	#6,d1			; zurueck: 0 1 2 3 2 1 - gleichmaessiger Gang
	swap	d1
	tst.w	d1
	bpl.s	.wwp
	addq.w	#6,d1
.wwp:	move.b	.wwt(pc,d1.w),d1
	ext.w	d1
	bra.s	.wb
.wwt:	dc.b	0,1,2,3,2,1
.wb:	tst.w	E_VX(a2)
	bpl.s	.wb1
	addq.w	#5,d1
.wb1:	mulu.w	#MB_WB_STEP,d1
	lea	musbufA+MB_WB,a0
	add.l	d1,a0
	lea	MB_WB_MOFS(a0),a1
	moveq	#MB_WB_WW,d2
	moveq	#MB_WB_H,d3
	move.w	E_Y(a2),d1
	sub.w	#16,d1
	bra.s	.put
.wsp:	lea	musbufA+MB_WS,a0	; spruehen: Kegel vorn (links gespiegelt: 32 Pixel weiter links)
	tst.w	E_VX(a2)
	bpl.s	.ws1
	lea	MB_WS_STEP(a0),a0
	sub.w	#32,d0
.ws1:	lea	MB_WS_MOFS(a0),a1
	moveq	#MB_WS_WW,d2
	moveq	#MB_WS_H,d3
	move.w	E_Y(a2),d1
	sub.w	#16,d1
	bra.s	.put
.sn:	move.w	E_GROUP(a2),d2
	beq.s	.shv
	moveq	#3,d1			; 1 klappt auf, 2 Kern offen
	cmp.w	#2,d2
	bne.s	.sn1
	moveq	#4,d1
.sn1:	tst.w	E_VX(a2)
	bpl.s	.sb
	addq.w	#2,d1			; links: 5 / 6
	bra.s	.sb
.shv:	move.w	frame,d1		; schweben: Duesen flackern
	lsr.w	#2,d1
	and.w	#3,d1
	cmp.w	#3,d1
	bne.s	.sb
	moveq	#1,d1
.sb:	mulu.w	#MB_SN_STEP,d1
	lea	musbufA+MB_SN,a0
	add.l	d1,a0
	lea	MB_SN_MOFS(a0),a1
	moveq	#MB_SN_WW,d2
	moveq	#MB_SN_H,d3
	move.w	frame,d1		; wippt 2 Pixel
	lsr.w	#4,d1
	and.w	#1,d1
	add.w	d1,d1
	add.w	E_Y(a2),d1
	sub.w	#14,d1
.put:	movem.l	d4-d7/a2-a3,-(sp)
	bsr	bob_add
	movem.l	(sp)+,d4-d7/a2-a3
	rts

; 0.139: Salve der Zwischenbosse (a2 = Waechter, E_TIMER zaehlt MB_ATK..1): alle 6 Bilder ein Schuss.
;   7-1 Kuehlwaechter: Spruehstoss - Kuehlmittel waagerecht in Blickrichtung, leicht gestreut
;   7-2 Kernwaechter: gezielte Plasmakugeln aus dem offenen Kern
mb_fire:
	movem.l	d0-d4,-(sp)
	move.w	E_TIMER(a2),d0
	ext.l	d0
	moveq	#6,d1
	cmp.w	#10,level
	beq.s	.dv
	moveq	#14,d1			; 0.140 Kernwaechter: langsamer, mit Luecken zum Durchrollen
.dv:	divu.w	d1,d0
	swap	d0
	tst.w	d0
	bne.s	.x
	move.w	E_X(a2),d0
	asr.w	#2,d0
	move.w	E_Y(a2),d1
	cmp.w	#10,level
	bne.s	.sn
	add.w	#6,d1			; Duese in Hueft-/Brusthoehe
	moveq	#-11,d2
	tst.w	E_VX(a2)
	bmi.s	.l
	add.w	#36,d0
	moveq	#11,d2
	bra.s	.r
.l:	subq.w	#4,d0
.r:	move.w	rnd,d3			; Streuung -3..+3 (1/4 Pixel je Bild)
	and.w	#7,d3
	subq.w	#3,d3
	move.w	#1,firetype
	bsr	spawn_fire
	bra.s	.x
.sn:	add.w	#8,d0			; 0.140 (soleil0815: "Angriffe, unter denen man durchrollen muss"): Kernwaechter
	move.l	hy,d1			; schiesst waagerecht in Brusthoehe des Helden - stehend trifft es, die Kugel
	asr.l	#4,d1			; (16 Pixel Trefferhoehe) rollt darunter durch
	tst.w	onground
	beq.s	.sa
	move.w	d1,mbshy
.sa:	move.w	mbshy,d1
	add.w	#12,d1
	moveq	#-5,d2			; langsam (soleil0815: "etwas langsamer"), Schwer etwas schneller
	sub.w	diff,d2
	move.l	hx,d3
	asr.l	#4,d3
	add.w	#22,d3
	cmp.w	d0,d3
	blt.s	.sl
	neg.w	d2
.sl:	moveq	#0,d3
	move.w	#6,firetype
	bsr	spawn_fire
.x:	movem.l	(sp)+,d0-d4
	rts
mbshy:	dc.w	0
