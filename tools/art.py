"""Redraw the setup menu's 16px font and BAT maps inside its LZ package."""
import numpy as np
from pathlib import Path
from pack import entries,repack
import bdf
ROOT=Path(__file__).resolve().parents[1]
UI_PACK=0x9e1000
UI_SIZE=0x3e95
# Resource, tile row, starting tile column, available fullwidth cells, Korean.
LABELS=[
 (4,12,4,11,'몇 명이서 할까요？'),
 (5,20,2,13,'파티를 골라 주세요！'),(5,24,10,6,'플레이어１'),
 (6,8,2,3,'모드'),(6,8,16,4,'쉬움'),
 (6,10,2,4,'속도'),(6,10,16,3,'빠름'),
 (6,12,2,4,'음악'),(6,12,16,2,'켜기'),
 (6,14,2,4,'효과음'),(6,14,16,5,'켜기'),
 (6,16,2,6,'전투 애니'),(6,16,16,7,'플레이어만'),
 (6,20,10,8,'게임 시작하기'),
 (7,4,4,6,'플레이어１'),(7,4,22,3,'밍크'),
 (7,8,4,6,'플레이어２'),(7,8,22,3,'비나'),
 (7,12,4,6,'플레이어３'),(7,12,22,3,'마나'),
 (7,16,4,6,'플레이어４'),(7,16,22,3,'메라미'),
 (7,22,2,9,'이대로 할까요？'),(7,22,24,3,'예'),
]
def decode(raw):
 a=np.zeros((8,8),np.uint8)
 for p in range(4):
  for y in range(8):
   for x in range(8):a[y,x]|=((raw[p//2*16+y*2+p%2]>>(7-x))&1)<<p
 return a

def encode(a):
 raw=bytearray(32)
 for p in range(4):
  for y in range(8):raw[p//2*16+y*2+p%2]=sum(((int(a[y,x])>>p)&1)<<(7-x) for x in range(8))
 return bytes(raw)

def tile_for(slot):return 0x200+slot//8*32+slot%8*2

def patch(data):
 src=data[UI_PACK:UI_PACK+UI_SIZE]
 payloads=[bytearray(p) for _,p in entries(src)]
 font=payloads[1]
 def read(t):return decode(font[t*32:t*32+32])
 bg=np.block([[read(0x20),read(0x21)],[read(0x30),read(0x31)]])
 extra=['인']+sorted(set(''.join(s for *_,s in LABELS))|set('보통어려움느림끄기모두컴퓨터수동아니요안보기！'))
 extra=[c for c in extra if c not in ' １２３４？']
 extra=list(dict.fromkeys(extra))
 slots=[i for i in range(128) if i not in (13,18,56,57,58,59,60)]
 chars={c:slots[i] for i,c in enumerate(extra)}
 assert max(chars.values())<128
 chars.update({'１':56,'２':57,'３':58,'４':59,'？':18,'인':60})
 for slot in range(128):
  if slot in (18,56,57,58,59):continue
  t=tile_for(slot)-0x100
  for dx,dy,j in [(0,0,t),(8,0,t+1),(0,8,t+16),(8,8,t+17)]:font[j*32:j*32+32]=encode(bg[dy:dy+8,dx:dx+8])
 glyphs=bdf.load(ROOT/'font/Galmuri14.bdf')
 for c,slot in chars.items():
  if c in '１２３４？':continue
  image=bg.copy();bm=bdf.cell(glyphs[ord(c)],w=16,h=16,baseline=14)
  outline=np.zeros((16,16),bool)
  for y,x in np.argwhere(bm):
   outline[max(0,y-1):min(16,y+2),max(0,x-1):min(16,x+2)]=True
  image[outline]=14;image[bm]=15
  t=tile_for(slot)-0x100
  for dx,dy,j in [(0,0,t),(8,0,t+1),(0,8,t+16),(8,8,t+17)]:font[j*32:j*32+32]=encode(image[dy:dy+8,dx:dx+8])
 for n,y,x,width,text in LABELS:
  assert len(text)<=width,(text,width)
  bat=np.frombuffer(payloads[n],dtype='<u2').reshape(28,32)
  palette=int(bat[y,x]&0xf000)
  for i,c in enumerate(text.ljust(width)):
   t=0x120 if c==' ' else tile_for(chars[c])
   bat[y,x+i*2]=palette|t;bat[y,x+i*2+1]=palette|(t+1)
   bat[y+1,x+i*2]=palette|(t+16);bat[y+1,x+i*2+1]=palette|(t+17)
 result=repack(payloads)
 print('setup graphics:',len(src),'->',len(result),'bytes;',len(extra),'Korean glyphs')
 return result,chars

DYNAMIC={
 0x6325:('컴퓨터',9),0x63e9:('예',3),0x6423:('아니요',3),
 0x6649:('보통',5),0x66b1:('어려움',5),0x6719:('빠름',3),
 0x6753:('켜기',4),0x67a4:('끄기',4),0x67f5:('켜기',5),
 0x685d:('끄기',5),0x68c5:('플레이어만',7),0x695b:('모두',7),
 0x69f1:('안 보기',7),
}
def patch_dynamic(data,chars):
 import re
 from hudis import dis1
 base=0x6d800
 pattern=re.compile(rb'\xa9(.)\x85\x0c\xa9(.)\x85\x0d',re.S)
 for pc,(ko,n) in DYNAMIC.items():
  at=base+pc-0x6000;end=at
  while True:
   size,ins=dis1(data,end,0x6000+end-base)
   end+=size
   if ins=='rts':break
  matches=list(pattern.finditer(data,at,end))
  assert len(matches)==n,(hex(pc),len(matches),n)
  for m,c in zip(matches,ko.ljust(n)):
   t=0x120 if c==' ' else tile_for(chars[c])
   data[m.start()+1]=t&255;data[m.start()+5]=t>>8
