"""Translate BATTLE STAGE, VS and HP in the battle frame patterns."""
from pathlib import Path
import numpy as np
import bdf
from art import decode,encode
from pack import entries,repack
from title import text_mask,dilate
ROOT=Path(__file__).resolve().parents[1]
PACKAGE=0x735000
NEXT=0x73d000

def patch(data):
 payloads=[bytearray(p) for _,p in entries(data[PACKAGE:NEXT])]
 d=payloads[0]
 top=np.tile(decode(d[0x23*32:0x24*32]),(1,18))
 bottom=np.tile(decode(d[0x33*32:0x34*32]),(1,18))
 image=np.concatenate([top,bottom])
 f=bdf.load(ROOT/'font/Galmuri14.bdf');m=text_mask('전투 무대',f,14,16,14)
 mask=np.zeros_like(image,bool);left=(144-m.shape[1])//2;mask[:,left:left+m.shape[1]]=m
 image[dilate(mask,1)]=5;image[mask]=8
 upper=list(range(0x04,0x0e))+list(range(0x24,0x2c))
 lower=list(range(0x14,0x1e))+list(range(0x34,0x3c))
 for y,indices in [(0,upper),(8,lower)]:
  for x,t in enumerate(indices):d[t*32:(t+1)*32]=encode(image[y:y+8,x*8:x*8+8])
 f=bdf.load(ROOT/'font/Galmuri7.bdf')
 for indices,text in [([0x2c,0x2d,0x3c,0x3d],'대결'),([0x0e,0x0f,0x1e,0x1f],'체력')]:
  image=np.full((16,16),1,np.uint8);m=text_mask(text,f,8,8,7);image[4:12,:][m]=15
  for j,t in enumerate(indices):d[t*32:(t+1)*32]=encode(image[j//2*8:j//2*8+8,j%2*8:j%2*8+8])
 import hud_font
 payloads[6]=bytearray(hud_font.patch_font(payloads[6]))
 result=repack(payloads);assert len(result)<=NEXT-PACKAGE
 print('battle frame',len(result),'bytes')
 return result
