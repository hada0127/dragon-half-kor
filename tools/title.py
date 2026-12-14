"""Translate the title artwork while retaining the original palette and copyright."""
from pathlib import Path
import numpy as np
import bdf
from art import encode
from PIL import Image
from pack import entries,repack
ROOT=Path(__file__).resolve().parents[1]
PACKAGE=0x4d800
NEXT=0x6a000

def text_mask(text,font,w,h,baseline,ascii_width=None):
 parts=[]
 for c in text:
  width=ascii_width if ascii_width and ord(c)<128 else w
  if c==' ':a=np.zeros((h,width),bool)
  else:a=bdf.cell(font[ord(c)],w=w,h=h,baseline=baseline)[:,:width]
  parts.append(a)
 return np.concatenate(parts,axis=1)

def dilate(mask,n=1):
 out=np.zeros_like(mask)
 for dy in range(-n,n+1):
  for dx in range(-n,n+1):
   ys=slice(max(0,dy),min(mask.shape[0],mask.shape[0]+dy))
   xs=slice(max(0,dx),min(mask.shape[1],mask.shape[1]+dx))
   out[ys,xs]|=mask[max(0,-dy):min(mask.shape[0],mask.shape[0]-dy),max(0,-dx):min(mask.shape[1],mask.shape[1]-dx)]
 return out

def redraw_resource(raw):
 d=bytearray(raw);bat=np.frombuffer(d[:8192],dtype='<u2').copy().reshape(64,64)
 regions=[(0,7,32,10),(32,7,32,10),(32,35,32,10),(0,24,32,2),(32,24,32,2)]
 allowed=np.zeros((64,64),bool)
 for x,y,w,h in regions:allowed[y:y+h,x:x+w]=True
 used=set(map(int,(bat&0xfff)[allowed]));outside=set(map(int,(bat&0xfff)[~allowed]))
 pool=sorted(used-outside)
 # Quantize the Korean wordmark to the original title palette.
 rgb=np.asarray(Image.open(ROOT/'art/title.png').convert('RGB'))
 assert rgb.shape==(80,256,3)
 canvas=np.full((80,256),8,np.uint8)
 red=(rgb[:,:,0]>=120)&(rgb[:,:,1]<112)
 # Keep the white keyline continuous when a hairline falls between pixels.
 canvas[dilate(red)|(rgb[:,:,1]>=112)]=15
 canvas[red]=12
 # The original legal line contains both Studio Hard and the author's/publisher's names.
 legal=np.full((16,256),8,np.uint8)
 font7=bdf.load(ROOT/'font/Galmuri7.bdf')
 for row,text in [(0,'(C) STUDIO HARD (C)1994'),(8,'미타 류스케／카도카와쇼텐')]:
  m=text_mask(text,font7,8,8,7,4);left=(256-m.shape[1])//2
  legal[row:row+8,left:left+m.shape[1]][m]=15
 patterns={};next_slot=0
 for j,(tx,ty,w,h) in enumerate(regions):
  image=legal if j>=3 else canvas
  for y in range(h):
   for x in range(w):
    raw_tile=encode(image[y*8:y*8+8,x*8:x*8+8])
    if raw_tile not in patterns:
     if next_slot>=len(pool):raise ValueError(f'title artwork needs >{len(pool)} tiles')
     tile=pool[next_slot];next_slot+=1;patterns[raw_tile]=tile
     pos=8192+(tile-0x100)*32;d[pos:pos+32]=raw_tile
    bat[ty+y,tx+x]=0x2000|patterns[raw_tile]
 d[:8192]=bat.tobytes()
 print('title artwork',len(patterns),'of',len(pool),'exclusive tiles used')
 return bytes(d)

def patch(data):
 src=data[PACKAGE:NEXT]
 items=entries(src);payloads=[p for _,p in items]
 payloads[16]=redraw_resource(payloads[16])
 from field_art import sprite_decode,sprite_encode
 # Keep the original PUSH RUN sprite's RUN, including its full N and blinking ink.
 prompt=payloads[18]
 assert len(prompt)==1024
 original=np.hstack([sprite_decode(prompt[i:i+128]) for i in range(0,1024,128)])
 image=np.zeros_like(original)
 image[:,7:52]=original[:,74:119]
 # 8-row lettering with broad stems and single-row crossbars, matching RUN.
 for x,rows in [
  (54,[0x0ff0,0x1c38,0x381c,0x381c,0x1c38,0x0ff0,0,0x7ffe]), # 으
  (70,[0x3ffc,0x001c,0x3ffc,0x3800,0x3ffc,0x0380,0x0380,0x7ffe]), # 로
  (91,[0x0e0e,0x0e0e,0x0e0e,0x1f0e,0x1b0e,0x318e,0x60ce,0x000e]), # 시
  (107,[0x7fce,0x0e0e,0x1b0f,0x318e,0x60ce,0,0x3ffe,0x000e])]: # 작
  image[5:13,x:x+16][np.unpackbits(np.array(rows,'>u2').view('u1')).reshape(8,16).astype(bool)]=13
 payloads[18]=b''.join(sprite_encode(image[:,i*16:i*16+16]) for i in range(8))
 # The two heartbeat frames consist only of transparent pixels and color 8.
 fx=np.zeros((128,64),np.uint8);font=bdf.load(ROOT/'font/Galmuri14.bdf')
 for top in [0,64]:
  for col,c in enumerate('두근'):
   m=text_mask(c,font,14,16,14);m=np.repeat(np.repeat(m,2,0),2,1)
   fx[top+16:top+48,col*32+2:col*32+30][m]=8
 effect=bytearray(payloads[8])
 for col in range(2):
  for row in range(8):
   for dx in range(2):
    off=col*2048+row*256+dx*128
    effect[off:off+128]=sprite_encode(fx[row*16:row*16+16,col*32+dx*16:col*32+dx*16+16])
 payloads[8]=bytes(effect)
 result=repack(payloads)
 print("title package",len(result),"/",NEXT-PACKAGE)
 assert len(result)<=NEXT-PACKAGE,(len(result),NEXT-PACKAGE)
 return result
