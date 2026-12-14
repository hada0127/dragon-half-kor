"""Boot normally; exercise Korean menus, SRAM save/load and a field encounter.

Inputs are accelerated. The only RAM cheat changes money to verify loading.
"""
import argparse
from pathlib import Path
from retro import Emu
from script import read_track,ROOT
from hasm import asm
from pack import entries
from hud_font import CODES

def check_fonts(e,data):
 expected=data[5234*2048:5258*2048];actual=bytearray(e.mem(0xd0000)[0x24000:])
 _,labels=asm((ROOT/'tools/particles.asm').read_text(),0xdd00)
 at=labels['fetch_flag']+2-0xc000+0x4000;actual[at]=expected[at]
 for lo,hi in [(0,0x4400),(0x4c00,0x5600),(0x5800,0x5f00),(0x6000,0xa3c0)]:assert actual[lo:hi]==expected[lo:hi],('resident font changed',hex(lo))

def run(core,disc,system,patched,field_state=None,shots=None):
 data=read_track(patched);e=Emu(core,disc,system)
 if shots:shots.mkdir(parents=True,exist_ok=True)
 def shot(name):
  if shots:e.shot(shots/(name+'.png'),2)
 try:
  e.run(180);e.press('start');e.run(28000)
  for _ in range(3):e.press('start',4,300)
  before_card=None
  for i in range(22):
   e.press('i',4,100)
   if i==1:shot('party-confirmation')
   if i==2:shot('options')
   if i==16:before_card=e.save_state()
  field=e.save_state()
  if field_state:e.save_state(field_state)
  assert e.mem(0xd0000)[0x29f18]==1,'opening caption hook still active in field'
  check_fonts(e,data);shot('field')
  e.load_state(before_card);e.press('i',4,100);e.press('ii',4,100)
  font=entries(data[0x7a800:0x90800])[43][1]
  shot('field-menu')
  assert bytes(e.ram(3)[0xe000:0xe000+len(font)])==font,'8px Korean HUD font not loaded'
  menu=bytes(e.mem(0x100000)[0x2000:0x8000])
  for text in ['퀘스트','시스템']:
   assert bytes(CODES[c] for c in text)+b' \0' in menu,('8px menu',text)
  shot('field-menu');menu_state=e.save_state()
  e.press('i',4,100);shot('quest-list');e.press('ii',4,100)
  e.load_state(menu_state);e.press('right');e.press('i',4,100);shot('use-item');e.press('ii',4,100)
  e.load_state(menu_state);e.press('right');e.press('down');e.press('i',4,100);shot('discard-item');e.press('ii',4,100)
  e.load_state(menu_state);sram=bytes(e.ram(0))
  for key in ['down','i','right','i','i']:e.press(key,4,100)
  assert bytes(e.ram(0))!=sram,'save did not change SRAM'
  r=e.ram();assert r[0x6d2]+r[0x6d7]*256==300
  r[0x6d2]=0xe7;r[0x6d7]=3
  for key in ['down','i','i','i']:e.press(key,4,150)
  assert r[0x6d2]+r[0x6d7]*256==300,'load did not restore money'
  check_fonts(e,data);shot('load-restored')
  print('PASS: normal boot -> field; 8px Korean menus; quest/use/discard; SRAM save/load restored 999 -> 300',flush=True)
  e.load_state(field)
  keys=['i','up','i','right','i','down','i','left','ii','i'];found=False
  for i in range(400):
   e.press(keys[i%len(keys)],4,60)
   if bytes(e.mem(0x100000)[0x2000:0x2006])==bytes.fromhex('20 3f 6d 20 4f 9c'):
    found=True;e.run(180);break
  assert found,'field encounter not reached'
  check_fonts(e,data);shot('battle')
  for _ in range(20):e.press('i',4,90)
  check_fonts(e,data);shot('battle-result')
  print('PASS: field encounter, battle inputs and messages; resident Korean fonts preserved',flush=True)
 finally:e.close()

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['core','disc','system','patched']:p.add_argument(key,type=lambda x:Path(x).resolve())
 p.add_argument('--field-state',type=Path);p.add_argument('--shots',type=Path)
 a=p.parse_args();run(a.core,a.disc,a.system,a.patched,a.field_state,a.shots)
