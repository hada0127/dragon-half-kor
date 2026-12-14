; MPR6=$7C, BIOS arguments F8/F9=character, FA/FB=destination, FF=size.
; Glyphs are preloaded into unused Super CD banks $7A-$7F.
render:
 lda $f9
 cmp #$f0
 bcc original
 cmp #$f6
 bcs original
 phx
 phy
 tma #$20
 pha
 lda $f8
 pha
 lda $f9
 pha
 lda $fc
 pha
 lda $fd
 pha
 lda $f9
 sec
 sbc #$f0
 lsr a
 clc
 adc #$7a
 ldx $ff
 beq bank
 clc
 adc #3
bank:
 sta $fd
 lda $f9
 and #1
 ror a
 lda $f8
 and #$7f
 bcc low
 ora #$80
low:
 stz $fc
 asl a
 rol $fc
 asl a
 rol $fc
 asl a
 rol $fc
 asl a
 rol $fc
 asl a
 rol $fc
 sta $f8
 lda $fc
 ora #$a0
 sta $f9
 lda $fd
 tam #$20
 ldy #31
copy:
 lda ($f8),y
 sta ($fa),y
 dey
 bpl copy
 pla
 sta $fd
 pla
 sta $fc
 pla
 sta $f9
 pla
 sta $f8
 pla
 tam #$20
 ply
 plx
 cla
 rts
original:
 jmp $e060
