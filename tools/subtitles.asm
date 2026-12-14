; Opening captions. Executed in $7C:$CC00; all scratch ZP is IRQ-saved.
; $C400-CBFF saves the temporarily occupied 2KB of VRAM.
; $7F:$C400-CBFF is a caption sprite buffer (outside the 542 small glyphs).
frame_or_restore:
 phx
 phy
 tsx
 lda $2109,x
 cmp #$40
 beq frame
 cmp #$4c
 beq sprite_upload
 jsr restore
 tsx
 lda $2106,x
 ldy $2102,x
 sxy
 jsr $e0ae
 jmp exit
sprite_upload:
 lda $df10
 bne caption_upload
 jsr actors
 jmp exit
caption_upload:
 lda $08
 pha
 lda $09
 pha
 lda $0a
 pha
 lda $0b
 pha
 lda $0e
 pha
 lda $0f
 pha
 tma #$20
 pha
 lda #$79
 tam #$20
 lda $df13
 sta $0a
 lda $df14
 ora #$a0
 sta $0b
 jsr choose_window
 bcc upload_conflict
 cmp $df16
 bne upload_conflict
 jsr sat
 bra upload_done
upload_conflict:
 ; The IRQ will choose a new window after the actor callback. The previous
 ; SATB is still being displayed, so keep its pattern data alive.
 lda $97
 beq immediate
 jsr actors
 bra upload_done
immediate:
 jsr restore
upload_done:
 lda $f7
 sta !$0000
 pla
 tam #$20
 pla
 sta $0f
 pla
 sta $0e
 pla
 sta $0b
 pla
 sta $0a
 pla
 sta $09
 pla
 sta $08
 jmp exit
frame:
 jsr $4cfe
 lda $df18
 beq enabled
 jmp exit
enabled:
 inc $df11
 bne ticked
 inc $df12
ticked:
 lda $98
 beq frame_active
 jmp exit
frame_active:
 tma #$20
 pha
 tma #$10
 pha
 lda $f7
 pha
 lda #$79
 tam #$20
 lda #$7f
 tam #$10
 lda #$81
 tam #$20
 lda $a000
 cmp #$44
 bne disable
 lda $a001
 cmp #$53
 bne disable
 lda #$79
 tam #$20
 jsr flush_pending
 jsr upload
 jsr viewport
 lda $df10
 beq no_ink
 jsr palette
no_ink:
 jsr update
 jsr height
 bra unmap
disable:
 stz $df20
 jsr restore
 inc $df18
unmap:
 pla
 sta $f7
 sta !$0000
 pla
 tam #$10
 pla
 tam #$20
exit:
 ply
 plx
 rts
update:
 ; The $FFFF timestamp is the end marker. Index advances monotonically.
 lda $df13
 sta $0a
 lda $df14
 ora #$a0
 sta $0b
 ldy #1
 lda ($0a),y
 cmp $df12
 bcc started
 bne absent
 dey
 lda ($0a),y
 cmp $df11
 bcc started
 beq started
 bra absent
started:
 ldy #3
 lda ($0a),y
 cmp $df12
 bcc advance
 bne present
 dey
 lda ($0a),y
 cmp $df11
 bcc advance
 beq advance
present:
 jsr choose_window
 bcs window_available
 jsr retire
 rts
window_available:
 sta $df1b
 cmp $df16
 beq same_window
 jsr retire
same_window:
 lda $df10
 bne draw_sat
 jsr install
 bra draw_sat
advance:
 jsr retire
 clc
 lda $df13
 adc #64
 sta $df13
 lda $df14
 adc #0
 sta $df14
 cmp #$20
 bcc update
absent:
 jsr retire
 rts
draw_sat:
 jsr sat
 rts
install:
 ; Transparent background. Plane 1 is ink, plane 0 is ink plus outline.
 ldx #0
clear:
 stz $8400,x
 stz $8480,x
 stz $8500,x
 stz $8580,x
 stz $8600,x
 stz $8680,x
 stz $8700,x
 stz $8780,x
 stz $8800,x
 stz $8880,x
 stz $8900,x
 stz $8980,x
 stz $8a00,x
 stz $8a80,x
 inx
 cpx #128
 bne clear
 ldy #6
 lda ($0a),y
 sta $df26
 jsr viewport
 lda $df26
 and #7
 sta $df1e
 iny
 lda ($0a),y
 sta $df1f
 stz $df17
char_loop:
 lda #$79
 tam #$20
 lda $df17
 asl a
 clc
 adc #8
 tay
 lda ($0a),y
 sta $08
 iny
 lda ($0a),y
 sta $09
 lda #$78
 tam #$20
 ; A pair of 8x12 strips occupies the high/low byte of a 16px sprite row.
 lda $df17
 and #1
 eor #1
 clc
 adc #36
 sta $0c
 lda $df17
 lsr a
 lsr a
 clc
 adc #$84
 sta $0d
 lda $df17
 and #2
 beq left_cell
 lda $0c
 ora #$80
 sta $0c
left_cell:
 ldy #0
 ldx #12
rows:
 lda ($08),y
 sta ($0c),y
 inc $0c
 iny
 dex
 bne rows
 inc $df17
 lda $df17
 cmp #28
 bne char_loop
 jsr outline
 ; Schedule the upload after SATB DMA, before the lower rows are drawn.
 lda $df1b
 sta $df16
 inc $df10
 inc $df25
 rts
upload:
 lda $df25
 beq no_upload
 stz $df25
 ; Save every pattern word before borrowing the profiled empty window.
 stz $df15
 st0 #1
 lda $df15
 sta !$0002
 lda $df16
 sta !$0003
 st0 #2
 tai $0002,$c400,$0800
 lda #$79
 tam #$20
 lda $df15
 ldx $df16
 jsr $e0ae
 tia $8400,$0002,$0700
 lda $2246
 cmp #17
 bne no_upload
 ; A 32x16 black mask in the spare 256 bytes clips the last half tile.
 ldx #2
mask_half:
 ldy #16
mask_row:
 st1 #255
 st2 #255
 dey
 bne mask_row
 ldy #48
mask_plane:
 st1 #0
 st2 #0
 dey
 bne mask_plane
 dex
 bne mask_half
 ; The 136-line interview uses only the first 17 BAT rows.
 lda #$40
 ldx #4
 jsr $e0ae
 ldx #192
blank_bg:
 st1 #0
 st2 #1
 st1 #0
 st2 #1
 dex
 bne blank_bg
no_upload:
 rts
; VBlank latches the previous SATB. Retire its entries now, restore VRAM
; after drawing the next line or at the next blank if there is a gap.
retire:
 lda $df10
 beq restored
 stz $df10
 lda $df16
 sta $df22
 bra original_sat
restore:
 jsr flush_pending
 lda $df10
 beq restored
 stz $df10
 lda $df25
 beq release_now
 stz $df25
 bra original_sat
release_now:
 ldx $df16
 jsr release_window
original_sat:
 lda #0
 ldx #$7f
 jsr $e0ae
 jsr actors
restored:
 rts
flush_pending:
 lda $df22
 beq restored
 tax
 stz $df22
release_window:
 lda $df15
 jsr $e0ae
 tia $c400,$0002,$0800
 rts
palette:
 ; Palette 15 is unused throughout the original opening.
 lda #$f1
 sta $0402
 lda #1
 sta $0403
 stz $0404
 stz $0405
 lda #$f3
 sta $0402
 lda #1
 sta $0403
 lda #$ff
 sta $0404
 lda #1
 sta $0405
 rts
sat:
 jsr palette
 lda #0
 ldx #$7f
 jsr $e0ae
 ; Physical SATB begins with captions; original actors move down seven entries.
 lda $df15
 sta $0e
 lda $df16
 sta $0f
 ; Pattern number = VRAM word address / 32.
 ldx #5
pattern_shift:
 lsr $0f
 ror $0e
 dex
 bne pattern_shift
 ldx #0
sat_loop:
 cpx $df1e
 bcs blank
 lda $df21
 sta !$0002
 lda $df24
 sta !$0003
 bra put_x
blank:
 st1 #0
 st2 #0
put_x:
 txa
 asl a
 asl a
 asl a
 asl a
 asl a
 clc
 adc $df1f
 sta !$0002
 stz !$0003
 lda $0e
 sta !$0002
 lda $0f
 sta !$0003
 lda #$8f
 sta !$0002
 ; A half-empty last cell costs just one 16px sprite unit.
 txa
 inc a
 cmp $df1e
 bne wide
 lda $df26
 and #64
 bne thin
wide:
 lda #1
 bra width
thin:
 cla
width:
 sta !$0003
 clc
 lda $0e
 adc #4
 sta $0e
 bcc no_carry
 inc $0f
no_carry:
 inx
 cpx #7
 bne sat_loop
 ; Preserve the bottom crop of the 136-line interview.
 lda $df20
 cmp #17
 bne check_border
 ldx #64
mask_sat:
 st1 #200
 st2 #0
 stx !$0002
 st2 #0
 lda $0e
 sta !$0002
 lda $0f
 sta !$0003
 st1 #$8f
 st2 #1
 txa
 clc
 adc #32
 tax
 cpx #0
 bne mask_sat
 tii $3e00,$d600,$0198
 ldx #$f7
 lda $d600,x
 and #$cf
 sta $d600,x
 ldx #7
trim:
 lda $d700,x
 and #$cf
 sta $d700,x
 txa
 clc
 adc #16
 tax
 cpx #87
 bne trim
 tia $d600,$0002,$0198
 bra commit_sat
check_border:
 ; The reporter scene draws an opaque 64-line matte with eight sprites.
 ; Its bottom 32 lines already have a black background.
 lda $3e00
 cmp #240
 bne ordinary
 lda $3e05
 cmp #3
 bne ordinary
 lda $3e04
 cmp #$e0
 bne ordinary
 tii $3e00,$d600,$0040
 ldx #7
shorten:
 lda #$11
 sta $d600,x
 txa
 clc
 adc #8
 tax
 cpx #71
 bne shorten
 tia $d600,$0002,$0040
 tia $3e40,$0002,$0188
 bra commit_sat
ordinary:
 tia $3e00,$0002,$01c8
commit_sat:
 st0 #19
 st1 #0
 st2 #$7f
 rts

viewport:
 lda $2246
 sta $df20
 stz $df24
 cmp #17
 beq narrow
 cmp #20
 beq medium
 lda #16
 inc $df24
 bra set_y
narrow:
 lda #228
 bra set_y
medium:
 lda #240
set_y:
 sta $df21
 lda $df26
 bpl normal
 lda #200
 sta $df21
 stz $df24
 rts
height:
 lda $df20
 cmp #17
 beq small_height
 cmp #20
 bne normal
 lda #159
 ldx $df10
 beq set_height
 lda #191
 bra set_height
small_height:
 lda #135
 ldx $df10
 beq set_height
 lda #179
set_height:
 st0 #13
 sta !$0002
 st2 #0
normal:
 rts
actors:
 tia $3e00,$0002,$0200
 rts

choose_window:
 stz $df1c
 ldy #5
 lda ($0a),y
 lsr a
 lsr a
 sta $df1d
 stz $df1a
 stz $08
 lda #$3e
 sta $09
scan_actor:
 ldy #0
 lda ($08),y
 iny
 ora ($08),y
 beq next_actor
 ldy #5
 lda ($08),y
 and #3
 asl a
 asl a
 asl a
 sta $df19
 dey
 lda ($08),y
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 ora $df19
 cmp $df1d
 bne other_chunk
 inc $df1c
other_chunk:
 sec
 sbc #23
 bcc next_actor
 cmp #8
 bcs next_actor
 tax
 lda bits,x
 ora $df1a
 sta $df1a
next_actor:
 clc
 lda $08
 adc #8
 sta $08
 bcc actor_ptr
 inc $09
actor_ptr:
 lda $09
 cmp #$40
 bne scan_actor
 ; Prefer the pre-profiled window if it is in the BG-free range.
 ; An animation alternating two sprite pages must not force SATB churn.
 lda $df1c
 bne search
 lda $df1d
 cmp #23
 bcs profiled
search:
 ; Fight cloud switches from the lower to the upper set of patterns.
 lda $df1d
 cmp #28
 bne highest
 lda $df1a
 and #4
 bne highest
 ldx #2
 bra available
highest:
 ldx #7
find_window:
 lda bits,x
 and $df1a
 beq available
 dex
 bpl find_window
 lda $df1c
 bne occupied
profiled:
 lda $df1d
 asl a
 asl a
 sec
 rts
occupied:
 clc
 rts
available:
 txa
 asl a
 asl a
 clc
 adc #$5c
 sec
 rts
bits:
 .db 1,2,4,8,16,32,64,128

outline:
 ; Unrolled code appended by subtitles.py.
