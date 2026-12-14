"""Dragon Half track 2: text candidates. Addresses exclude raw sector headers."""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]
START=3590
SECTORS=5384
RANGES=[(0x128e3,0x12dc8),(0x6eb54,0x6ec80),(0x77316,0x77800),(0x96800,0x98800),(0x9b000,0xa4600),(0x72f000,0x743000),(0x9da800,0x9dd400),(0xa09000,0xa0b000)]
PAT=re.compile(rb'(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])+')
def read_track(path):
 with Path(path).open('rb') as f:
  f.seek(START*2352)
  return b''.join(f.read(2352)[16:2064] for _ in range(SECTORS))
def scan(data):
 for lo,hi in RANGES:
  for m in PAT.finditer(data,lo,hi):
   try:s=m.group().decode('shift_jis')
   except UnicodeError:continue
   yield m.start(),m.end(),s
if __name__=='__main__':
 import sys,json
 data=read_track(sys.argv[1])
 rows=[dict(offset=f'{a:06x}',jp=s,ko='') for a,_,s in scan(data)]
 print(json.dumps(rows,ensure_ascii=False,indent=2))
