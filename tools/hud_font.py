"""The separate single-byte 8px HUD alphabet and its fixed-size string tables."""
from pathlib import Path
import numpy as np
import bdf
from art import decode,encode
ROOT=Path(__file__).resolve().parents[1]
PAIRS=dict(line.split('\t') for line in (ROOT/'text/hud.tsv').read_text().splitlines())
CHARS=sorted(set(''.join(PAIRS.values())))
assert len(CHARS)<=32
CODES={c:0x60+i for i,c in enumerate(CHARS)}

def patch_font(raw):
 d=bytearray(raw);font=bdf.load(ROOT/'font/Galmuri7.bdf')
 tiles={**{t:'' for t in range(0x60,0x80)},**{CODES[c]:c for c in CHARS},0x80:'렙',0x81:'',0x82:'경',0x83:'',0x84:'힘',0x85:'',0x86:'방',0x87:'',0x88:'가',0x89:'멜',0x8a:'',0x8b:'사',0x8c:'용',0x8d:'',0x8e:'버',0x8f:'리',0x90:'기',0x91:'체',0x92:'력'}
 for tile,c in tiles.items():
  old=decode(d[tile*32:(tile+1)*32]);bg=int(np.bincount(old.ravel()).argmax())
  image=np.full((8,8),bg,np.uint8)
  if c:image[bdf.cell(font[ord(c)],w=8,h=8,baseline=7)]=15
  d[tile*32:(tile+1)*32]=encode(image)
 return bytes(d)

def patch_strings(d,original):
 # Match complete NUL-terminated strings only in executable modules, never compressed art.
 hits=[]
 names=['ﾐﾝｸ','ﾋﾞｰﾅ','ﾏﾅ','ﾒﾗﾐ'];group=b''.join(n.encode('shift_jis')+b'\0' for n in names)
 allowed=set();pos=0;groups=0
 while (pos:=original.find(group,pos))>=0:
  at=pos
  for n in names:allowed.add(at);at+=len(n.encode('shift_jis'))+1
  groups+=1;pos+=len(group)
 assert groups==3
 for jp,ko in PAIRS.items():
  raw=jp.encode('shift_jis')+b'\0';new=bytes(CODES[c] for c in ko)+b' '*(len(raw)-1-len(ko))+b'\0'
  assert len(new)==len(raw)
  for lo,hi in [(0x9b000,0xa4600),(0x72f000,0x735000)]:
   at=lo
   while (at:=original.find(raw,at,hi))>=0:
    if jp in names and at not in allowed:at+=len(raw);continue
    d[at:at+len(raw)]=new;hits.append((hex(at),jp,ko));at+=len(raw)
 assert len(hits)==16,(len(hits),hits)
 print('8px HUD:',len(hits),'strings;',len(CHARS),'Korean glyphs')
 return hits
