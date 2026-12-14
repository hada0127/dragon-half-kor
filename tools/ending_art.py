"""Korean victory artwork for each of the four parties."""
from pathlib import Path
import numpy as np
import bdf
from art import encode
from pack import entries,repack
from title import text_mask,dilate
ROOT=Path(__file__).resolve().parents[1]
PACKAGE=0x9e9000
NEXT=0x9ff000

def banner(name,palette_bg=8):
 font=bdf.load(ROOT/'font/Galmuri14.bdf')
 text=name+(' ' if len(name)<3 else '')+'승리！'
 m=text_mask(text,font,14,16,14)
 m=np.repeat(np.repeat(m,2,0),2,1)
 a=np.full((48,192),palette_bg,np.uint8);mask=np.zeros_like(a,bool)
 x=(192-m.shape[1])//2;y=8
 mask[y:y+m.shape[0],x:x+m.shape[1]]=m
 a[dilate(mask,1)]=8 if palette_bg==15 else 15;a[mask]=11;a[-1,:]=11
 return a

def replace_banner(raw,name,rects):
 d=bytearray(raw);bat=np.frombuffer(d[:8192],dtype='<u2').copy().reshape(64,64)
 allowed=np.zeros((64,64),bool)
 for x,y,w,h in rects:allowed[y:y+h,x:x+w]=True
 pool=sorted(set(map(int,(bat&0xfff)[allowed]))-set(map(int,(bat&0xfff)[~allowed])))
 image=banner(name);patterns={};used=0
 for tx,ty,w,h in rects:
  for y in range(h):
   for x in range(w):
    raw_tile=encode(image[y*8:y*8+8,x*8:x*8+8])
    if raw_tile not in patterns:
     if used>=len(pool):raise ValueError((name,'tile overflow',used,len(pool)))
     t=pool[used];used+=1;patterns[raw_tile]=t
     off=8192+(t-0x100)*32;d[off:off+32]=raw_tile
    bat[ty+y,tx+x]=patterns[raw_tile]
 d[:8192]=bat.tobytes()
 print(name,'victory',used,'/',len(pool),'tiles')
 return bytes(d)

def patch(data):
 payloads=[p for _,p in entries(data[PACKAGE:NEXT])]
 # The first Mink victory view is a sprite mosaic embedded after the BG data.
 from field_art import sprite_decode,sprite_encode
 photo=np.zeros((128,192),np.uint8);original=payloads[1];photo_data=bytearray(original)
 for col in range(6):
  for row in range(8):
   for dx in range(2):
    off=0x5800+col*2048+(row*2+dx)*128
    photo[row*16:row*16+16,col*32+dx*16:col*32+dx*16+16]=sprite_decode(original[off:off+128])
 photo[:56]=8;photo[8:56]=banner('밍크')
 duplicates={}
 for col in range(6):
  for row in range(4):
   for dx in range(2):
    off=0x5800+col*2048+(row*2+dx)*128
    tile=sprite_encode(photo[row*16:row*16+16,col*32+dx*16:col*32+dx*16+16])
    old=original[off:off+128];photo_data[off:off+128]=tile
    if len(set(old))>4:duplicates[old]=tile
 for off in range(0x5800,len(original)-127,128):
  old=original[off:off+128]
  if old in duplicates:photo_data[off:off+128]=duplicates[old]
 payloads[1]=bytes(photo_data)
 # The later Mink message has its own 24x17 BAT and separate pattern resource.
 a=np.full((136,192),15,np.uint8);a[:48]=banner('밍크',15)
 table=np.zeros((17,24),'<u2');tiles={};raw=bytearray(len(payloads[3]))
 for y in range(17):
  for x in range(24):
   tile=encode(a[y*8:y*8+8,x*8:x*8+8])
   if tile not in tiles:
    i=len(tiles);assert (i+1)*32<=len(raw);tiles[tile]=i;raw[i*32:(i+1)*32]=tile
   table[y,x]=0x1100+tiles[tile]
 payloads[2]=table.tobytes();payloads[3]=bytes(raw)
 payloads[5]=replace_banner(payloads[5],'비나',[(0,0,24,6),(32,0,24,6),(0,18,24,6),(32,18,24,6)])
 # Mana's last comic frame has a small "くらっ" effect above the hat.
 effect=bytearray(payloads[7]);image=np.zeros((64,64),np.uint8)
 for col in range(2):
  for row in range(4):
   for dx in range(2):
    off=0xd800+col*1024+row*256+dx*128
    image[row*16:row*16+16,col*32+dx*16:col*32+dx*16+16]=sprite_decode(effect[off:off+128])
 image[:35]=0
 for row,c in enumerate('휘청'):
  m=text_mask(c,bdf.load(ROOT/'font/Galmuri14.bdf'),14,16,14)
  image[row*16:(row+1)*16,1:15][m]=8
 for col in range(2):
  for row in range(4):
   for dx in range(2):
    off=0xd800+col*1024+row*256+dx*128
    effect[off:off+128]=sprite_encode(image[row*16:row*16+16,col*32+dx*16:col*32+dx*16+16])
 payloads[7]=bytes(effect)
 payloads[7]=replace_banner(payloads[7],'마나',[(4,0,24,6),(36,0,24,6),(4,18,24,6),(36,18,24,6)])
 payloads[9]=replace_banner(payloads[9],'메라미',[(0,0,24,6),(42,0,14,6),(10,18,24,6)])
 result=repack(payloads)
 assert len(result)<=NEXT-PACKAGE,(len(result),NEXT-PACKAGE)
 print('ending graphics',len(result),'bytes')
 return result
