"""Timed Korean captions, independent of the fixed-width game dialogue font."""
from pathlib import Path
import struct
import bdf
from hasm import asm
ROOT=Path(__file__).resolve().parents[1]
SECTOR=5258

def compile_captions(path):
 rows=[]
 for line in path.read_text().splitlines():
  if not line or line.startswith('#'):continue
  start,end,window,text=line.split('\t');start=float(start);end=float(end);window=int(window,16)
  assert 0<start<end<450
  assert len(text)<=28,(len(text),text)
  rows.append((start,end,window,text))
 assert all(a[1]<=b[0] for a,b in zip(rows,rows[1:]))
 chars=sorted(set(' '+''.join(r[3] for r in rows)))
 assert len(chars)<=1024
 glyphs=bdf.load(ROOT/'font/Galmuri7.bdf');font=bytearray(8192)
 for i,c in enumerate(chars):
  a=bdf.cell(glyphs[ord(c)],w=8,h=8,baseline=7)
  font[i*8:i*8+8]=bytes(sum(int(a[y,x])<<(7-x) for x in range(8)) for y in range(8))
 pointers={c:0xa000+i*8 for i,c in enumerate(chars)}
 table=bytearray(b'\xff'*8192)
 for i,(start,end,window,text) in enumerate(rows):
  # 80 emulated frames elapse between RUN and completion of the two preloads.
  record=struct.pack('<HHHBB',round(start*59.82)-80,round(end*59.82)-80,window,len(text),0)
  record+=b''.join(struct.pack('<H',pointers[c]) for c in text.center(28))
  assert len(record)==64
  table[i*64:(i+1)*64]=record
 assert len(rows)<128
 return bytes(font+table)

def patch(d,font_at):
 data=compile_captions(ROOT/'text/intro.tsv')
 at=SECTOR*2048
 assert not any(d[at:at+len(data)])
 d[at:at+len(data)]=data
 code,labels=asm((ROOT/'tools/subtitles.asm').read_text(),0xcc00)
 assert len(code)<=0xc00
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
