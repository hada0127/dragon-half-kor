"""Translate the title artwork while retaining the original palette and copyright."""
from pathlib import Path
import numpy as np
import bdf
from art import decode,encode
from pack import entries,repack
ROOT=Path(__file__).resolve().parents[1]
PACKAGE=0x4d800
NEXT=0x6d800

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
 regions=[(0,7,32,10),(32,7,32,10),(32,35,32,10),(0,24,32,2)]
 allowed=np.zeros((64,64),bool)
 for x,y,w,h in regions:allowed[y:y+h,x:x+w]=True
 used=set(map(int,(bat&0xfff)[allowed]));outside=set(map(int,(bat&0xfff)[~allowed]))
 pool=sorted(used-outside)
 font=bdf.load(ROOT/'font/Galmuri14.bdf')
 bm=text_mask('드래곤하프',font,14,16,14)
 bm=np.repeat(np.repeat(bm,3,0),3,1)
 canvas=np.full((80,256),8,np.uint8);mask=np.zeros_like(canvas,bool)
 x=(256-bm.shape[1])//2;y=(80-bm.shape[0])//2
 mask[y:y+bm.shape[0],x:x+bm.shape[1]]=bm
 canvas[dilate(mask,2)]=15;canvas[dilate(mask,1)]=10;canvas[mask]=12
 # The original legal line contains both Studio Hard and the author's/publisher's names.
 legal=np.full((16,256),8,np.uint8)
 font7=bdf.load(ROOT/'font/Galmuri7.bdf')
 for row,text in [(0,'(C) STUDIO HARD (C)1994'),(8,'미타 류스케／카도카와쇼텐')]:
  m=text_mask(text,font7,8,8,7,4);left=(256-m.shape[1])//2
  legal[row:row+8,left:left+m.shape[1]][m]=15
 patterns={};next_slot=0
 for j,(tx,ty,w,h) in enumerate(regions):
  image=legal if j==3 else canvas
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
 result=repack(payloads)
 assert len(result)<=NEXT-PACKAGE,(len(result),NEXT-PACKAGE)
 return result
