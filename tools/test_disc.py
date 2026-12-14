"""Verify both data tracks, sector integrity, and byte-identical CD audio."""
import argparse,hashlib
from pathlib import Path
from cdimg import make_sector,header_lba
from script import START,SECTORS
ORIGINAL_SHA256='a3936911bc4867a1ad545085837696f0b5a3df4eef82c14da2b82281d9a8e459'
MIRROR=165345

def run(original,patched):
 base=original.read_bytes();ko=patched.read_bytes()
 assert hashlib.sha256(base).hexdigest()==ORIGINAL_SHA256,'unsupported original'
 assert len(ko)==(MIRROR+SECTORS)*2352,'unexpected output size'
 assert ko[:START*2352]==base[:START*2352],'opening audio changed'
 end=(START+SECTORS)*2352
 assert ko[end:MIRROR*2352]==base[end:MIRROR*2352],'audio or pregaps changed'
 changed=0
 for i in range(SECTORS):
  a=ko[(START+i)*2352:(START+i+1)*2352]
  b=ko[(MIRROR+i)*2352:(MIRROR+i+1)*2352]
  # The original has 46 different, unused tail sectors in its second copy.
  # Preserve them byte-for-byte; changed or appended sectors must agree.
  if 5142<=i<5188:
   off=(MIRROR+i)*2352
   assert b==base[off:off+2352],f'original tail changed at {i}'
  else:
   assert a[16:2064]==b[16:2064],f'mirror mismatch at sector {i}'
  for start,s in [(START,a),(MIRROR,b)]:
   off=(start+i)*2352
   if s!=base[off:off+2352]:
    assert s==make_sector(header_lba(s),s[16:2064]),f'EDC/ECC at {start+i}'
    changed+=1
 print(f'PASS: {SECTORS-46} matching mirror sectors; 46 original tail differences preserved; {changed} changed/extended sectors with valid EDC/ECC; all audio unchanged')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('original',type=Path);p.add_argument('patched',type=Path)
 a=p.parse_args();run(a.original,a.patched)
