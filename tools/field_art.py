"""Translate the field HUD labels and the flytrap warning sign."""
from pathlib import Path
import numpy as np
import bdf
from art import decode,encode
from pack import entries,repack
from title import text_mask
ROOT=Path(__file__).resolve().parents[1]
PACKAGE=0x7a800
NEXT=0x90800

def sprite_decode(raw):
 a=np.zeros((16,16),np.uint8)
 for p in range(4):
  for y in range(16):
   v=int.from_bytes(raw[p*32+y*2:p*32+y*2+2],'little')
   for x in range(16):a[y,x]|=((v>>(15-x))&1)<<p
 return a

def sprite_encode(a):
 raw=bytearray(128)
 for p in range(4):
  for y in range(16):raw[p*32+y*2:p*32+y*2+2]=sum(((int(a[y,x])>>p)&1)<<(15-x) for x in range(16)).to_bytes(2,'little')
 return bytes(raw)

def patch(data):
 src=data[PACKAGE:NEXT];payloads=[bytearray(p) for _,p in entries(src)]
 font=bdf.load(ROOT/'font/Galmuri7.bdf')
 # The two 16px sprite cells containing the English Point caption.
 d=payloads[39]
 a=np.concatenate([sprite_decode(d[12*128:13*128]),sprite_decode(d[13*128:14*128])],axis=1)
 inner=a[4:12,:28];bg=int(np.bincount(inner.reshape(-1)).argmax())
 fg=int(a[6,8])
 # White is the highest sprite palette entry in this HUD.
 a[4:12,:28]=bg
 m=text_mask('이동',font,8,8,7);a[4:12,6:22][m]=15
 for j in range(2):d[(12+j)*128:(13+j)*128]=sprite_encode(a[:,j*16:j*16+16])
 # ITEM icon: preserve its circular frame and replace just the caption.
 d=payloads[45];a=sprite_decode(d[2*128:3*128]);bg=int(np.bincount(a[4:12,2:14].reshape(-1)).argmax())
 a[4:12,1:15]=bg;m=text_mask('도구',font,8,8,7);a[4:12,:][m]=15
 d[2*128:3*128]=sprite_encode(a)
 import hud_font
 payloads[43]=bytearray(hud_font.patch_font(payloads[43]))
 # The red キケン！ sign occupies a 32x32 sprite, four 16x16 cells.
 d=payloads[99];a=np.block([[sprite_decode(d[:128]),sprite_decode(d[128:256])],[sprite_decode(d[256:384]),sprite_decode(d[384:512])]])
 pal=np.frombuffer(payloads[98],dtype='<u2');rgb=np.stack([(pal>>3&7),(pal>>6&7),(pal&7)],axis=1).astype(np.int16)
 red=np.array([r>g*2 and r>0 for r,g,b in rgb])
 board=int(np.bincount(a[8:20,4:28].reshape(-1)).argmax())
 a[red[a]]=board
 m=text_mask('위험！',font,8,8,7);a[10:18,4:28][m]=int(np.argmax(rgb[:,0]-rgb[:,1]*2))
 for j in range(4):d[j*128:(j+1)*128]=sprite_encode(a[j//2*16:j//2*16+16,j%2*16:j%2*16+16])
 result=repack(payloads)
 assert len(result)<=NEXT-PACKAGE,(len(result),NEXT-PACKAGE)
 print('field graphics:',len(result),'bytes')
 return result
