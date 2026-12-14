"""Replace PRESENTS under the original Micro Cabin company logo."""
from pathlib import Path
import numpy as np
import bdf
from pack import entries,repack
from art import encode
from title import text_mask
ROOT=Path(__file__).resolve().parents[1]
PACKAGE=0x1d000
NEXT=0x2e000

def patch(data):
 payloads=[p for _,p in entries(data[PACKAGE:NEXT])]
 d=bytearray(payloads[1]);bat=np.frombuffer(d[:8192],dtype='<u2').copy().reshape(64,64)
 mask=np.zeros((64,64),bool);mask[20:22,6:26]=True
 pool=sorted(set(map(int,(bat&4095)[mask]))-set(map(int,(bat&4095)[~mask])))
 image=np.full((16,160),8,np.uint8);image[1,:]=15
 font=bdf.load(ROOT/'font/Galmuri7.bdf');m=text_mask('제공',font,8,8,7)
 image[5:13,72:88][m]=15
 patterns={};used=0
 for y in range(2):
  for x in range(20):
   tile=encode(image[y*8:y*8+8,x*8:x*8+8])
   if tile not in patterns:
    assert used<len(pool)
    t=pool[used];used+=1;patterns[tile]=t;off=8192+(t-256)*32;d[off:off+32]=tile
   bat[20+y,6+x]=0x2000|patterns[tile]
 d[:8192]=bat.tobytes();payloads[1]=bytes(d)
 result=repack(payloads);assert len(result)<=NEXT-PACKAGE,(len(result),NEXT-PACKAGE)
 print('company presentation label',used,'tiles;',len(result),'bytes')
 return result
