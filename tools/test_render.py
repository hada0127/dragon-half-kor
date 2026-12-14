"""Execute every Korean glyph in both BIOS font sizes on the emulated CPU.

The PC and RAM edits below are QA cheats, never written into a release disc.
"""
import argparse,hashlib,struct,tempfile
from pathlib import Path
from retro import Emu
from script import read_track
from build import FONT_SECTOR,translations
from hasm import asm

def cpu_field(state,name,value):
 marker=bytes([len(name)])+name.encode()+len(value).to_bytes(4,'little')
 pos=state.find(marker,state.index(b'CPU\0'))
 if pos<0 or state.find(marker,pos+1)>=0:raise ValueError(name)
 pos+=len(marker)
 state[pos:pos+len(value)]=value

def run(core,disc,bios,original,patched):
 original_data=read_track(original);data=read_track(patched)
 chars=sorted({c for s in translations(original_data).values() for c in s if '\uac00'<=c<='\ud7a3'})
 expected=data[FONT_SECTOR*2048:FONT_SECTOR*2048+0xc000]
 with tempfile.TemporaryDirectory(dir=disc.parent) as temp:
  system=Path(temp);raw=bios.read_bytes()
  if len(raw)==262656:raw=raw[512:]
  if hashlib.md5(raw).hexdigest()!='38179df8f4ac870017db21ebcbf53114':raise ValueError('Japanese System Card 3.0 required')
  (system/'syscard3.pce').write_bytes(raw)
  e=Emu(core,disc,system)
  try:
   e.run(180);e.press('start');e.run(800)
   actual=bytes(e.mem(0xd0000)[0x24000:])
   assert actual==expected,'font preload differs'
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
  finally:e.close()
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['core','disc','bios','original','patched']:p.add_argument(key,type=lambda s:Path(s).resolve())
 a=p.parse_args();run(a.core,a.disc,a.bios,a.original,a.patched)
