"""Full boot and opening: caption pixels, VRAM collisions, resident fonts and title prompt.

No save state or CPU cheat is used. Takes roughly 500 emulated seconds.
"""
import argparse,ctypes as C,struct
from pathlib import Path
import numpy as np
from retro import Emu
from script import read_track,ROOT
from field_art import sprite_encode
from pack import entries
from hasm import asm

class VDC(C.Structure):
 _fields_=[('display_counter',C.c_uint32),('sat_dma',C.c_int32),('select',C.c_uint8)]+[(n,C.c_uint16) for n in 'MAWR MARR CR RCR BXR BYR MWR HSR HDR VSR VDR VCR DCR SOUR DESR LENR SATB'.split()]

def caption_pixels(text,glyphs):
 from subtitles import layout
 from title import dilate
 ink=np.pad(layout(text,glyphs),((2,2),(0,0)))
 assert not ink[:,[0,-1]].any()
 image=dilate(ink).astype(np.uint8)
 image[ink]=3
 return b''.join(sprite_encode(image[:,i*16:i*16+16]) for i in range(14))

def run(core,disc,system,patched,shots=None):
 data=read_track(patched);font=data[5234*2048:5258*2048]
 import bdf
 glyphs=bdf.load(ROOT/'font/Galmuri11.bdf')
 captions=[l.split('\t')[-1] for l in (ROOT/'text/intro.tsv').read_text().splitlines() if l and not l.startswith('#')]
 count=len(captions)
 _,labels=asm((ROOT/'tools/particles.asm').read_text(),0xdd00);flag=labels['fetch_flag']+2-0xc000+0x4000
 e=Emu(core,disc,system,{'pce_fast_nospritelimit':'disabled'});v=VDC.from_address(C.c_void_p.in_dll(e.core,'vdc').value)
 if shots:shots.mkdir(parents=True,exist_ok=True)
 seen=set();positioned=set();heights=set();prompt=False
 from subtitles import layout
 from title import dilate
 expected_pixels=[]
 for ix,text in enumerate(captions):
  ink=np.pad(layout(text,glyphs),((2,2),(0,0)))
  y,x=np.where(dilate(ink))
  expected_pixels.append((y+(147 if 7<=ix<=10 else 219),x+128-(int(x.min()+x.max())+1)//2,ink[y,x]))
 previous=None
 displayed=set()
 checked=0
 peak=0
 try:
  e.run(180);e.press('start')
  for frame in range(500*60):
   e.run(1)
   f=e.mem(0xd0000);vr=bytes(e.ram(3));r=e.ram()
   active=None
   if f[0x29f10]:
    assert vr[0xfe06]==0x8f,('caption SATB missing',frame)
    offset=f[0x29f13]+f[0x29f14]*256
    active=offset//64
    sat=np.frombuffer(vr[0xfe00:],'<u2').reshape(64,4)
    ys=(sat[:,0].astype(int)&1023)-64
    h=np.array([16,32,64,64])[sat[:,3]>>12&3]
    widths=1+(sat[:,3]>>8&1)
    starts=np.clip(ys-ys[0],0,16)
    ends=np.clip(ys+h-ys[0],0,16)
    units=(np.bincount(starts,widths,17)-np.bincount(ends,widths,17)).cumsum()
    peak=max(peak,int(units.max()))
    assert peak<=16,('sprite overflow',frame,active,units)
    assert not any(r[0x1f98 if r[0x246]==17 else 0x1fc8:0x2000]),('actor tail',frame)
   # The VDC displays the previous SATB until the next vertical blank.
   if previous is not None:
    buf,width,height,pitch=e.frame
    assert width==256 and e.fmt==2
    pixels=np.frombuffer(buf,'<u2').reshape(height,pitch//2)
    yy,xx,white=expected_pixels[previous]
    colors=pixels[yy,xx]
    assert np.array_equal(colors,white.astype(np.uint16)*65535),('caption output',frame,previous)
    displayed.add(previous)
    checked+=1
   assert active==previous or active not in displayed,('caption interrupted',frame,active)
   previous=active
   if frame%6:continue
   if f[0x29f10]:
    offset=f[0x29f13]+f[0x29f14]*256;window=(f[0x29f15]+f[0x29f16]*256)*2
    assert offset//64<count
    ys={struct.unpack_from('<H',vr,0xfe00+i*8)[0] for i in range(7)}
    ys.discard(0)
    assert len(ys)==1
    ys=ys.pop()
    positioned.add(offset)
    heights.add(r[0x246]*8)
    assert ys-64+(v.VSR>>8)-12==(147 if 7<=offset//64<=10 else 219),('caption height',frame,ys,v.VSR)
    if offset not in seen and not f[0x29f25]:
     assert vr[window:window+1792]==caption_pixels(captions[offset//64],glyphs),('caption pixels',offset//64)
     seen.add(offset)
    mw=[32,64,128,128][v.MWR>>4&3];mh=64 if v.MWR&64 else 32
    for off in range(0,mw*mh*2,2):
     tile=int.from_bytes(vr[off:off+2],'little')&0x7ff
     assert not window<=tile*32<window+2048,('caption overwrote BG',frame,hex(window),hex(tile))
    for i in range(64):
     sy,sx,t,flags=struct.unpack('<4H',bytes(r[0x1e00+i*8:0x1e08+i*8]))
     if sy==0 or sx==0:continue
     sx&=1023;sy&=1023
     sw=32 if flags&0x100 else 16;sh=[16,32,64,64][flags>>12&3]
     if sx-32>=((v.HDR&127)+1)*8 or sx-32+sw<=0 or sy-64>=(v.VDR&511)+1 or sy-64+sh<=0:continue
     assert flags&15!=15,('caption palette conflict',frame,i)
     w=2 if flags&0x100 else 1;h=[1,2,4,4][flags>>12&3];base=(t>>1)&1023
     base &= ~((1 if w==2 else 0)|(2 if h>=2 else 0)|(4 if h==4 else 0))
     for yy in range(h):
      for xx in range(w):assert not window<=(base+yy*2+xx)*128<window+2048,('caption overwrote sprite',frame,i)
   if frame>120 and frame%60==0:
    actual=bytearray(f[0x24000:]);actual[flag]=font[flag]
    for lo,hi in [(0,0x4400),(0x4c00,0x5600),(0x5800,0x5f00),(0x6000,0xa3c0)]:assert actual[lo:hi]==font[lo:hi],('resident font changed',frame,hex(lo))
   if frame>460*60 and not prompt and r[0x1e04]==0x80 and r[0x1e05]==3:
    expected=entries(data[0x4d800:0x6a000])[18][1]
    assert vr[0xe000:0xe400]==expected,'title prompt differs'
    # Foreground 13 must differ from transparent 0 in the blinking sprite palette.
    assert bytes(r[0x1dfa:0x1dfc])!=bytes(r[0x1de0:0x1de2]),'invisible title prompt'
    from field_art import sprite_decode
    pixels=np.hstack([sprite_decode(expected[i:i+128]) for i in range(0,1024,128)])
    assert set(np.unique(pixels))=={0,13} and (pixels[5:13,49:52]==13).all(), 'RUN ink or N stem'
    prompt=True
   if shots and frame%60==0 and frame//60 in [22,34,55,67,70,74,138,144,154,160,182,195,201,210,214,230,270,278,298,310,329,334,345,350,390,408,442,452,480]:e.shot(shots/f'intro-{frame//60:03}.png',2)
  assert len(seen)==count,(len(seen),count)
  assert positioned==seen and heights=={136,160,224},(len(positioned),heights)
  print(f'PASS: {count} outlined captions at fixed Y=219 (volcano Y=147) across 136/160/224-line modes')
  assert len(displayed)==count
  print(f'PASS: {checked} output frames matched ink and outline; peak {peak}/16 sprite units')
  assert prompt,'Korean title start prompt not reached'
  print(f'PASS: full boot; {count} captions matched pixels; zero VRAM/palette collisions; resident fonts preserved; Korean title prompt loaded')
 finally:e.close()

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['core','disc','system','patched']:p.add_argument(key,type=lambda x:Path(x).resolve())
 p.add_argument('--shots',type=Path);a=p.parse_args();run(a.core,a.disc,a.system,a.patched,a.shots)
