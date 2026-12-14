"""Use a CPU/RAM QA cheat to play all four ending branches, then the credits.

The input state must be a field state made by test_gameplay.py on this build.
Cheats are applied to emulator RAM only, never to the release disc.
"""
import argparse,struct
from pathlib import Path
from retro import Emu
from script import read_track
from hasm import asm
from test_render import cpu_field
from test_gameplay import check_fonts

def run(core,disc,system,patched,field_state,shots=None):
 data=read_track(patched);e=Emu(core,disc,system);seen=set()
 if shots:shots.mkdir(parents=True,exist_ok=True)
 try:
  e.load_state(field_state);check_fonts(e,data);r=e.ram();r[0x80e]=0x14
  code,_=asm('''cli
 stz $4094
 stz $40cc
 lda #$84
 tam #$40
 jsr $c16d
 jmp $6000''',0x2c00)
  r[0xc00:0xc00+len(code)]=code;state=bytearray(e.save_state());cpu_field(state,'PC',struct.pack('<H',0x2c00));e.load_state(state)
  for i in range(300):
   e.run(120);seen.add(r[0x80e]);check_fonts(e,data)
   if shots and (i<70 or i in [90,140,200,299]):e.shot(shots/f'ending-{i:03}.png',2)
  assert {0x10,0x11,0x12,0x13}<=seen,seen
  print('PASS: ending stages 10/11/12/13, credits and final scene; resident Korean fonts preserved for 600 seconds')
 finally:e.close()

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['core','disc','system','patched','field_state']:p.add_argument(key,type=lambda x:Path(x).resolve())
 p.add_argument('--shots',type=Path);a=p.parse_args();run(a.core,a.disc,a.system,a.patched,a.field_state,a.shots)
