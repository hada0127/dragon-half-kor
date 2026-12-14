"""Timed Korean captions, independent of the fixed-width game dialogue font."""
from pathlib import Path
import struct
import numpy as np
import bdf
from hasm import asm
ROOT=Path(__file__).resolve().parents[1]
SECTOR=5258

def layout(text,glyphs):
 # Compose before slicing so a syllable can cross sprite boundaries.
 cells=[]
 for c in text:
  width=4 if c in ' ,.!' else 8 if c.isascii() else 12
  glyph=bdf.cell(glyphs[ord(c)])
  assert not glyph[:,width:].any(),c
  cells.append(glyph[:,:width])
 line=np.hstack(cells)
 spare=224-line.shape[1]
 assert spare>=0,text
 # Keep one transparent pixel on either side for the outline. All lines
 # start at the same bit phase to share strips within the 8KB bank.
 assert not line[:,222:].any(),text
 return np.pad(line,((0,0),(1,224)))[:,:224]

def compile_captions(path):
 rows=[]
 for line in path.read_text().splitlines():
  if not line or line.startswith('#'):continue
  start,end,window,text=line.split('\t');start=float(start);end=float(end);window=int(window,16)
  assert 0<start<end<450
  rows.append((start,end,window,text))
 assert all(a[1]<=b[0] for a,b in zip(rows,rows[1:]))
 glyphs=bdf.load(ROOT/'font/Galmuri11.bdf')
 font=bytearray();pointers={}
 table=bytearray(b'\xff'*8192)
 for i,(start,end,window,text) in enumerate(rows):
  # 80 emulated frames elapse between RUN and completion of the two preloads.
  image=layout(text,glyphs)
  ink=np.flatnonzero(image.any(axis=0))
  cells=(int(ink[-1])+33)//32
  # The volcano scene fills the entire lower edge with moving actors.
  if 51<=start<65:cells|=128
  if (int(ink[-1])+1)%32<16:cells|=64
  x=160-(int(ink[0]+ink[-1])+1)//2
  record=struct.pack('<HHHBB',round(start*59.82)-80,round(end*59.82)-80,window,cells,x)
  for strip in np.packbits(image,axis=1).T:
   key=strip.tobytes()
   if key not in pointers:
    # Shared suffix/prefix rows need only one copy in the strip bank.
    overlap=next(n for n in range(11,-1,-1) if font.endswith(key[:n]))
    at=len(font)-overlap
    assert at+12<=8192,'caption strip bank full'
    font.extend(key[overlap:])
    pointers[key]=0xa000+at
   record+=struct.pack('<H',pointers[key])
  assert len(record)==64
  table[i*64:(i+1)*64]=record
 assert len(rows)<128
 print('caption strips',len(pointers),'bytes',len(font))
 return bytes(font.ljust(8192,b"\0")+table)

def outline_code():
 # Unroll the 28 interleaved sprite bytes. X is twice the output row.
 # The vertical union fits in the spare 256 bytes after the sprite buffer.
 cols=[0x8400+(i//2)*128+1-i%2 for i in range(28)]
 code=['stz $8b00','stz $8b1d','ldx #2','outline_row:']
 for i,addr in enumerate(cols,0x8b01):
  code.extend([f'lda {addr+30},x',f'ora {addr+32},x',f'ora {addr+34},x',f'sta {i}'])
 for i,addr in enumerate(cols,0x8b01):
  # Carry the adjacent bits across tile and sprite boundaries.
  code.extend([f'lda {i+1}','asl a',f'lda {i}','rol a',f'ora {i}','sta $0e',
               f'lda {i-1}','lsr a',f'lda {i}','ror a','ora $0e',f'sta {addr},x'])
 code.extend(['inx','inx','cpx #30','beq outline_done','jmp outline_row','outline_done:','rts'])
 return '\n'.join(code)

def patch(d,font_at):
 data=compile_captions(ROOT/'text/intro.tsv')
 at=SECTOR*2048
 assert not any(d[at:at+len(data)])
 d[at:at+len(data)]=data
 code,labels=asm((ROOT/'tools/subtitles.asm').read_text()+'\n'+outline_code(),0xcc00)
 assert len(code)<=0xa00
 d[font_at+0x4c00:font_at+0x4c00+len(code)]=code
 thunk,_=asm('''php
 pha
 tma #$40
 pha
 lda #$7c
 tam #$40
 jsr $cc00
 pla
 tam #$40
 pla
 plp
 rts''',0x4f80)
 assert len(thunk)<=20
 d[0x11f80:0x11f80+len(thunk)]=thunk
 sprite_thunk=bytes.fromhex("20 80 4f ea ea ea ea")
 assert d[0x11c37:0x11c3e]==bytes.fromhex("e3 00 3e 02 00 00 02")
 d[0x11c37:0x11c3e]=sprite_thunk
 return SECTOR
