"""Opening portrait nameplate and the in-universe broadcast apology card."""
from pathlib import Path
import numpy as np
import bdf
from pack import entries,repack
from art import encode,decode
from field_art import sprite_decode,sprite_encode
from title import text_mask,dilate
ROOT=Path(__file__).resolve().parents[1]
PACKAGE=0x2e800
NEXT=0x4d000

def patch(data):
 payloads=[p for _,p in entries(data[PACKAGE:NEXT])]
 # Six sprite blocks, five 32x32 and a final 16x32, scroll together.
 # Text only on a transparent background, in the original's ink 6 with a 1px outline of 4.
 d=bytearray(payloads[3]);image=np.zeros((32,176),np.uint8)
 font=bdf.load(ROOT/'font/Galmuri14.bdf');m=text_mask('비나 공주',font,16,16,14)
 mask=np.zeros(image.shape,bool);mask[8:24,(176-m.shape[1])//2:(176+m.shape[1])//2]=m
 image[dilate(mask)]=4;image[mask]=6
 for block in range(6):
  w=32 if block<5 else 16
  for row in range(2):
   for col in range(w//16):
    off=0xf200+block*512+row*256+col*128
    d[off:off+128]=sprite_encode(image[row*16:row*16+16,block*32+col*16:block*32+col*16+16])
 # The four preceding blocks scroll past independently of the nameplate.
 m=text_mask('완벽한 공주!',font,16,16,14,8)
 image=np.zeros((32,128),np.uint8)
 left=(128-m.shape[1])//2
 image[:,left:left+m.shape[1]][np.repeat(m,2,0)]=15
 for block in range(4):
  for row in range(2):
   for col in range(2):
    x=block*32+col*16
    off=0xea00+block*512+row*256+col*128
    d[off:off+128]=sprite_encode(image[row*16:row*16+16,x:x+16])
 payloads[3]=bytes(d)
 # The pursuing fans' captions are embedded among character sprite mosaics.
 font=bdf.load(ROOT/'font/Galmuri11.bdf');source=payloads[23];d=bytearray(source);copies={}
 for bases,text,left in [([0xe00,0x1400,0x1a00,0x2000],'기다려요, 랄프',16),([0x2600,0x2c00,0x3200],'님~♥',0)]:
  width=len(bases)*32;image=np.zeros((32,width),np.uint8)
  for col,base in enumerate(bases):
   for row in range(2):
    for dx in range(2):
     off=base+row*256+dx*128
     image[row*16:row*16+16,col*32+dx*16:col*32+dx*16+16]=sprite_decode(source[off:off+128])
  image[:,left:]=0
  m=text_mask(text,font,12,12,11);m=np.repeat(m,2,0)
  mask=np.zeros_like(image,bool);mask[4:28,left:left+m.shape[1]]=m
  image[dilate(mask,1)]=15;image[mask]=3
  for col,base in enumerate(bases):
   for row in range(2):
    for dx in range(2):
     off=base+row*256+dx*128;old=source[off:off+128]
     tile=sprite_encode(image[row*16:row*16+16,col*32+dx*16:col*32+dx*16+16]);d[off:off+128]=tile
     if old!=tile and len(set(old))>2:copies[old]=tile
 payloads[23]=bytes(d)
 alternate=bytearray(payloads[24]);old_alternate=payloads[24]
 for off in range(0,len(alternate),128):
  tile=old_alternate[off:off+128]
  if tile in copies:alternate[off:off+128]=copies[tile]
 payloads[24]=bytes(alternate)
 # Patterns precede a separate 64x64 BAT for this card.
 raw=bytearray(payloads[29]);bat=np.frombuffer(payloads[30],dtype='<u2').copy().reshape(64,64)
 allowed=np.zeros((64,64),bool)
 for y in [2,8,14,20]:allowed[y:y+4,5:28]=True
 # Keep the mascot at x=184..231, y=112..143.
 allowed[14:18,23:29]=False
 pool=sorted(set(map(int,(bat&4095)[allowed]))-set(map(int,(bat&4095)[~allowed])))
 patterns={};font=bdf.load(ROOT/'font/Galmuri11.bdf')
 for y,text in zip([2,8,14,20],['방송 중 보기 불편한','장면이 나온 점을','사과드립니다.','잠시만 기다려 주세요.']):
  m=text_mask(text,font,12,12,11);m=np.repeat(m,2,0)
  img=np.full((32,184),10,np.uint8)
  # Original palette 0 has a blue background at index 0 and white at 15.
  img[4:28,:m.shape[1]][m]=15
  for dy in range(4):
   for x in range(23):
    if not allowed[y+dy,5+x]:continue
    tile=encode(img[dy*8:dy*8+8,x*8:x*8+8])
    if tile not in patterns:
     assert len(patterns)<len(pool),(len(patterns),len(pool))
     t=pool[len(patterns)];patterns[tile]=t;off=(t-256)*32;raw[off:off+32]=tile
    bat[y+dy,5+x]=patterns[tile]
 payloads[29]=bytes(raw);payloads[30]=bat.tobytes()
 result=repack(payloads);assert len(result)<=NEXT-PACKAGE,(len(result),NEXT-PACKAGE)
 print('opening nameplate and apology card',len(result),'bytes')
 return result
