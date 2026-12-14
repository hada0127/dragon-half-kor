; Runs in $7C:$DD00 before the glyph cache. Keeps batchim state across spaces.
preprocess:
 phx
 phy
 lda $f9
 cmp #$f6
 bne ordinary
 lda $f8
 dec a
 asl a
 asl a
 sta $df01
 lda $df00
 asl a
 clc
 adc $df01
 tax
 lda $db00,x
 sta $f9
 lda $db01,x
 sta $f8
ordinary:
 lda $f9
 cmp #$f0
 bcc bios_char
 cmp #$f6
 bcs done
 sec
 sbc #$f0
 lsr a
 tax
 lda $f9
 and #1
 ror a
 lda $f8
 and #$7f
 bcc flag_index
 ora #$80
flag_index:
 tay
 txa
 clc
 adc #$d8
 sta fetch_flag+2
fetch_flag:
 lda $d800,y
 sta $df00
 bra done
bios_char:
 lda $f9
 cmp #$82
 bne done
 lda $f8
 cmp #$4f
 bcc done
 cmp #$59
 bcs letter
 sec
 sbc #$4f
 tax
 lda digit_flags,x
 sta $df00
 bra done
letter:
 cmp #$60
 bcc done
 cmp #$9b
 bcs done
 stz $df00
done:
 ply
 plx
 rts
digit_flags:
 .db 1,1,0,1,0,0,1,1,1,0
