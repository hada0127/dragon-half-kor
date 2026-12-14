"""Micro Cabin resource LZ: MSB-first flags, 12-bit backward distances."""
def unpack(src,at=0):
 size=int.from_bytes(src[at:at+2],'little')
 n=int.from_bytes(src[at+2:at+4],'little')
 if not src[at+4]:return bytes(src[at+5:at+5+n])
 out=bytearray();p=at+5
 while len(out)<n:
  flags=src[p];p+=1
  for bit in range(7,-1,-1):
   if len(out)>=n:break
   if flags>>bit&1:out.append(src[p]);p+=1;continue
   v=int.from_bytes(src[p:p+2],'little');p+=2
   dist=v>>4;length=v&15
   if dist:
    if length==15:length=src[p]+18;p+=1
    else:length+=3
    for _ in range(length):out.append(out[-dist])
   else:
    if length==15:length=src[p]+31;p+=1
    else:length+=16
    out.extend(src[p:p+length]);p+=length
 if len(out)!=n or p>at+size:raise ValueError((hex(at),size,n,p-at,len(out)))
 return bytes(out)

def entries(src):
 count=int.from_bytes(src[:4],'little')//4
 ptrs=[int.from_bytes(src[i*4:i*4+4],'little') for i in range(count)]
 return [(p,unpack(src,p)) for p in ptrs]

def pack(data):
 data=bytes(data)
 from collections import defaultdict,deque
 matches=defaultdict(deque)
 tokens=[];i=0
 def add(p):
  if p+3<=len(data):
   q=matches[data[p:p+3]];q.append(p)
   while q and p-q[0]>4095:q.popleft()
 while i<len(data):
  best=0;dist=0
  if i+3<=len(data):
   q=matches[data[i:i+3]]
   for p in reversed(q):
    if i-p>4095:break
    n=3;lim=min(273,len(data)-i)
    while n<lim and data[p+n]==data[i+n]:n+=1
    if n>best:best=n;dist=i-p
    if best==lim:break
  if best>=3:
   v=(dist<<4)|min(15,best-3)
   token=v.to_bytes(2,'little')+(bytes([best-18]) if best>=18 else b'')
   tokens.append((False,token));n=best
  else:tokens.append((True,data[i:i+1]));n=1
  for p in range(i,i+n):add(p)
  i+=n
 out=bytearray()
 for i in range(0,len(tokens),8):
  ts=tokens[i:i+8];out.append(sum(int(lit)<<(7-j) for j,(lit,_) in enumerate(ts)))
  for _,raw in ts:out.extend(raw)
 result=(len(out)+5).to_bytes(2,'little')+len(data).to_bytes(2,'little')+b'\x03'+out
 assert unpack(result)==data
 return result

def repack(payloads):
 parts=[pack(p) for p in payloads];offset=len(parts)*4
 table=bytearray()
 for p in parts:table.extend(offset.to_bytes(4,'little'));offset+=len(p)
 return bytes(table)+b''.join(parts)
