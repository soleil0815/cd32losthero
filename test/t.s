        section code,code
start:  move.l  4.w,a6
        jsr     -132(a6)        ; Forbid
        lea     $dff000,a5
        move.w  #$7fff,$9a(a5)
        move.w  #$7fff,$96(a5)
loop:   move.w  #$0f00,$180(a5)
        bra.s   loop
