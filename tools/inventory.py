"""Find sector-aligned resource packages; preserve addresses for graphic QA."""
import json
from pathlib import Path
from pack import unpack
from script import read_track

def packages(data):
 for at in range(0,len(data)-8,2048):
  table=int.from_bytes(data[at:at+4],'little')
  if not 4<=table<=1024 or table%4:continue
  count=table//4
  ptrs=[int.from_bytes(data[at+i*4:at+i*4+4],'little') for i in range(count)]
  if ptrs[0]!=table or ptrs!=sorted(set(ptrs)):continue
  if ptrs[-1]>len(data)-at-5:continue
  rows=[]
  try:
   for i,p in enumerate(ptrs):
    size=int.from_bytes(data[at+p:at+p+2],'little')
    n=int.from_bytes(data[at+p+2:at+p+4],'little')
    if size<5 or not n or data[at+p+4] not in (0,3):raise ValueError()
    if i+1<count and p+size!=ptrs[i+1]:raise ValueError()
    payload=unpack(data,at+p)
    if len(payload)!=n:raise ValueError()
    rows.append((p,size,payload))
  except (ValueError,IndexError,OverflowError):continue
  yield at,rows
if __name__=='__main__':
 import sys
 data=read_track(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
 manifest=[]
 for at,rows in packages(data):
  manifest.append(dict(offset=f'{at:06x}',resources=[dict(index=i,offset=f'{p:06x}',packed=n,decoded=len(d)) for i,(p,n,d) in enumerate(rows)]))
  for i,(p,n,d) in enumerate(rows):(out/f'{at:06x}-{i:03}.bin').write_bytes(d)
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
 print('packages',len(manifest),'resources',sum(len(p['resources']) for p in manifest))
 print([(p['offset'],len(p['resources'])) for p in manifest])
