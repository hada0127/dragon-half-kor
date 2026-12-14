"""Execute every Korean glyph in both BIOS font sizes on the emulated CPU.

The PC and RAM edits below are QA cheats, never written into a release disc.
"""
import argparse,hashlib,struct,tempfile
from pathlib import Path
from retro import Emu
from script import read_track
from build import FONT_SECTOR,translations,glyph_chars
from hasm import asm

def cpu_field(state,name,value):
 marker=bytes([len(name)])+name.encode()+len(value).to_bytes(4,'little')
 pos=state.find(marker,state.index(b'CPU\0'))
 if pos<0 or state.find(marker,pos+1)>=0:raise ValueError(name)
 pos+=len(marker)
 state[pos:pos+len(value)]=value

def run(core,disc,bios,original,patched):
 original_data=read_track(original);data=read_track(patched)
 chars=glyph_chars(translations(original_data))
 expected=data[FONT_SECTOR*2048:FONT_SECTOR*2048+0xc000]
 with tempfile.TemporaryDirectory(dir=disc.parent) as temp:
  system=Path(temp);raw=bios.read_bytes()
  if len(raw)==262656:raw=raw[512:]
  if hashlib.md5(raw).hexdigest()!='38179df8f4ac870017db21ebcbf53114':raise ValueError('Japanese System Card 3.0 required')
  (system/'syscard3.pce').write_bytes(raw)
  e=Emu(core,disc,system)
  try:
   e.run(180);e.press('start');e.run(800)
   actual=bytearray(e.mem(0xd0000)[0x24000:])
   clean=bytearray(expected)
   # Caption VRAM backup, particle/timer state, and caption sprite buffer are mutable.
   for lo,hi in [(0x4400,0x4c00),(0x5600,0x5800),(0x5f00,0x6000),(0xa400,0xac00)]:
    actual[lo:hi]=clean[lo:hi]
   assert actual==clean,'font preload differs'
   print('full boot: six font banks loaded from CD',flush=True)
   initial=e.save_state()
   for size in [0,1]:
    e.load_state(initial)
    for i,c in enumerate(chars):
     code,_=asm(f'''sei
 lda #$7c
 tam #$40
 lda #${0xf0+i//128:02x}
 sta $f9
 lda #${0x80+i%128:02x}
 sta $f8
 lda #$00
 sta $fa
 lda #$38
 sta $fb
 lda #{size}
 sta $ff
 jsr $dc00
 lda #$a5
 sta $37ff
stop:
 bra stop''',0x2c00)
     r=e.ram();r[0xc00:0xc00+len(code)]=code;r[0x17ff]=0
     state=bytearray(e.save_state());cpu_field(state,'PC',struct.pack('<H',0x2c00));e.load_state(state)
     e.run(1)
     assert r[0x17ff]==0xa5,(size,c,'did not return')
     want=expected[size*0x6000+i*32:size*0x6000+i*32+32]
     assert bytes(r[0x1800:0x1820])==want,(size,c,'bitmap mismatch')
    print(('16x16' if size==0 else '12x12'),len(chars),'glyphs executed and matched',flush=True)
   # Execute the particle preprocessor with both batchim values, including cache hits.
   from build import PARTICLE_PAIRS
   tests=[]
   for i,c in enumerate(chars):
    tests.append((0xf0+i//128,0x80+i%128,0,None,int((ord(c)-0xac00)%28!=0)))
   for pair_id,pair in enumerate(PARTICLE_PAIRS,1):
    for batchim,c in enumerate(pair):
     i=chars.index(c)
     tests.append((0xf6,pair_id,batchim,(0xf0+i//128,0x80+i%128),int((ord(c)-0xac00)%28!=0)))
   for batchim in [0,1]:
    tests.append((0x81,0x40,batchim,(0x81,0x40),batchim))
   for digit,flag in enumerate([1,1,0,1,0,0,1,1,1,0]):
    tests.append((0x82,0x4f+digit,0,None,flag))
   e.load_state(initial)
   for high,low,batchim,want,flag in tests:
    code,_=asm(f'''sei
 lda #$7c
 tam #$40
 lda #{batchim}
 sta $df00
 lda #{high}
 sta $f9
 lda #{low}
 sta $f8
 jsr $dd00
 lda $f9
 sta $3800
 lda $f8
 sta $3801
 lda $df00
 sta $3802
 lda #$a5
 sta $37ff
stop:
 bra stop''',0x2c00)
    r=e.ram();r[0xc00:0xc00+len(code)]=code;r[0x17ff]=0
    state=bytearray(e.save_state());cpu_field(state,'PC',struct.pack('<H',0x2c00));e.load_state(state);e.run(1)
    assert r[0x17ff]==0xa5
    assert tuple(r[0x1800:0x1802])==(want or (high,low))
    assert r[0x1802]==flag,(high,low,batchim,flag,r[0x1802])
   print('particles:',len(tests),'CPU cases matched (all syllables, both suffix forms, spaces, digits)',flush=True)
  finally:e.close()
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['core','disc','bios','original','patched']:p.add_argument(key,type=lambda s:Path(s).resolve())
 a=p.parse_args();run(a.core,a.disc,a.bios,a.original,a.patched)
