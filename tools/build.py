"""Build the supported Japanese Dragon Half disc with Korean text and artwork."""
from pathlib import Path
import sys,shutil,json,hashlib
from hasm import asm
import bdf
from script import ROOT,START,SECTORS,read_track
from cdimg import make_sector,header_lba
FONT_SECTOR=5234
PARTICLE_PAIRS=[("는","은"),("가","이"),("를","을"),("와","과"),("야","아")]

def glyph_chars(tr):
 return sorted({c for text in tr.values() for c in text if "\uac00"<=c<="\ud7a3"}|set("은는이가을를과와아야"))

def translations(data):
 out={}
 for line in (ROOT/'text/ko.tsv').read_text().splitlines():
  if not line or line.startswith('#'):continue
  jp,ko=line.split('\t')
  if jp in out and out[jp]!=ko:raise ValueError(jp)
  out[jp]=ko
 from script import scan
 rows={a:s for a,_,s in scan(data)}
 for line in (ROOT/"text/dialogue.tsv").read_text().splitlines():
  addr,ko=line.split("\t")
  out[rows[int(addr,16)]]=ko
 credits=dict(l.split('\t') for l in (ROOT/'text/credits.tsv').read_text().splitlines())
 for a,_,jp in scan(data):
  if 0x9dc4a4<=a<0x9dcaf0 or 0x9dcca4<=a<0x9dd2f0:
   key=jp.strip()
   if key in credits:
    ko=credits[key]
    lead=len(jp)-len(jp.lstrip())
    out[jp]='　'*min(lead,max(0,len(jp)-len(ko)))+ko
 # The arcade lists have space-padded duplicates.
 for a,_,jp in scan(data):
  if 0xa0932e<=a<0xa0964e or 0xa09f90<=a<0xa0a180:
   if jp.strip() in out:out[jp]=out[jp.strip()]
 return out

def patch(data):
 d=bytearray(data)
 tr=translations(data)
 chars=glyph_chars(tr)
 if len(chars)>544:raise ValueError(f'font overflow {len(chars)}')
 codes={c:bytes([0xf0+i//128,0x80+i%128]) for i,c in enumerate(chars)}
 def encode(s):
  def unit(c):
   if c in codes:return codes[c]
   if c==' ':c='　'
   elif c=='·':c='・'
   elif 33<=ord(c)<=126:c=chr(ord(c)+0xfee0)
   return c.encode('shift_jis')
  import re
  pair_ids={'은':1,'이':2,'을':3,'과':4,'아':5}
  return b''.join(bytes([0xf6,pair_ids[token[1]]]) if token.startswith('{') else unit(token) for token in re.findall(r'\{[은이을과아]\}|.',s))
 # Only exact complete runs, never arbitrary byte sequences inside code/art.
 import re
 from script import PAT,RANGES
 hits=[]
 for lo,hi in RANGES:
  for m in PAT.finditer(data,lo,hi):
   try:jp=m.group().decode('shift_jis')
   except UnicodeError:continue
   if jp not in tr:continue
   ko=encode(tr[jp]);size=m.end()-m.start()
   if len(ko)>size:raise ValueError(f'{m.start():x}: {jp} -> {tr[jp]} ({len(ko)//2}>{size//2})')
   d[m.start():m.end()]=ko+b'\x81\x40'*((size-len(ko))//2)
   hits.append((f'{m.start():06x}',jp,tr[jp]))
 # Preload six banks, preserving all original data/audio track positions.
 font=bytearray(0xc000)
 for kind,(fn,w,h,baseline) in enumerate([('Galmuri14.bdf',16,16,14),('Galmuri11.bdf',12,12,11)]):
  glyphs=bdf.load(ROOT/'font'/fn)
  for i,c in enumerate(chars):
   a=bdf.cell(glyphs[ord(c)],w=w,h=h,baseline=baseline)
   raw=b''.join(sum(int(a[y,x])<<(15-x) for x in range(w)).to_bytes(2,'big') for y in range(h))
   font[kind*0x6000+i*32:kind*0x6000+i*32+len(raw)]=raw
 at=FONT_SECTOR*2048
 assert not any(d[at:at+len(font)])
 d[at:at+len(font)]=font
 src=(ROOT/'tools/hangul.asm').read_text()
 code,labels=asm(src,0xdc00)
 assert len(code)<0x400
 d[at+0x5c00:at+0x5c00+len(code)]=code
 # Batchim lookup and resolved particle codes live outside the glyph data.
 d[at+0x5800:at+0x5800+len(chars)]=bytes(int((ord(c)-0xac00)%28!=0) for c in chars)
 particle_codes=b''.join(codes[c] for pair in PARTICLE_PAIRS for c in pair)
 d[at+0x5b00:at+0x5b00+len(particle_codes)]=particle_codes
 preprocess,_=asm((ROOT/'tools/particles.asm').read_text(),0xdd00)
 assert len(preprocess)<=0x100
 d[at+0x5d00:at+0x5d00+len(preprocess)]=preprocess
 import subtitles
 subtitle_sector=subtitles.SECTOR
 # font-load wrapper in bootstrap bank $84; c0e9 restores every MPR.
 load,lab=asm(f'''
 lda #lo(desc)
 sta $08
 lda #hi(desc)
 sta $09
 jsr $c0e9
 lda #lo(sub_desc)
 sta $08
 lda #hi(sub_desc)
 sta $09
 jsr $c0e9
 php
 sei
 lda #$80
 sta $40ce
 sta $43cc
 lda #$4f
 sta $40cf
 sta $43cd
 plp
 jmp $6000
sub_desc:
 .db 0, {subtitle_sector&255}, {subtitle_sector>>8}, 8, $78
desc:
 .db 0, {FONT_SECTOR&255}, {FONT_SECTOR>>8}, 24, $7a
 ''',0xc600)
 d[0x1600:0x1600+len(load)]=load
 assert d[0x1019:0x101c]==bytes.fromhex('4c 00 60')
 d[0x1019:0x101c]=bytes.fromhex('4c 00 c6')
 # Set up font arguments and map bootstrap in resident code. Shifting the
 # 12px glyph by one bit preserves the original printer's alignment.
 wrapper='''
 jsr $dd00
 lda $93
 sta $ff
 stz $2fdc
 stz $2fdd
 stz $2fde
 stz $2fdf
 asl a
 asl a
 clc
 adc #$dc
 sta $fa
 lda #$2f
 sta $fb
 tma #$40
 pha
 lda #$7c
 tam #$40
 jsr $dc00
 pla
 tam #$40
 lda $93
 beq done
 ldx #$16
shift:
 lsr $2fe0,x
 ror $2fe1,x
 dex
 dex
 bpl shift
done:
 '''
 # Keep wrapper in the bootstrap bank too; the resident thunk just maps it.
 wrap,wl=asm(wrapper.replace(' tma #$40\n pha\n lda #$7c\n tam #$40\n','').replace(' pla\n tam #$40\n','')+' rts',0xde00)
 d[at+0x5e00:at+0x5e00+len(wrap)]=wrap
 for off,n,dest in [(0x11f5b,0x39,0x4f94),(0x125c1,0x2f,0x55f0)]:
  # 4f94 is the single-byte path; the fullwidth path must skip it to 4fbe.
  if off==0x11f5b:dest=0x4fbe
  thunk,_=asm(f'''tma #$40
 pha
 lda #$7c
 tam #$40
 jsr $de00
 pla
 tam #$40
 jmp ${dest:04x}''',0x4000+off-0x11000)
  d[off:off+n]=thunk+bytes([0xea])*(n-len(thunk))
 # Resolve a particle before the font cache chooses its tile, on hits as well as misses.
 cache_thunk,_=asm("""tma #$40
 pha
 lda #$7c
 tam #$40
 jsr $dd00
 pla
 tam #$40
 jmp $4dbf""",0x4f70)
 assert len(cache_thunk)<=0x24
 d[0x11f70:0x11f70+len(cache_thunk)]=cache_thunk
 assert d[0x11f4f:0x11f52]==bytes.fromhex('20 bf 4d')
 d[0x11f4f:0x11f52]=bytes.fromhex('20 70 4f')
 subtitles.patch(d,at)
 import hud_font
 hud_font.patch_strings(d,data)
 import art
 graphics,gui_chars=art.patch(data)
 art.patch_dynamic(d,gui_chars)
 assert len(graphics)<=art.UI_SIZE
 d[art.UI_PACK:art.UI_PACK+art.UI_SIZE]=graphics+bytes(art.UI_SIZE-len(graphics))
 import title
 title_graphics=title.patch(data)
 d[title.PACKAGE:title.NEXT]=title_graphics+bytes(title.NEXT-title.PACKAGE-len(title_graphics))
 import field_art
 field_graphics=field_art.patch(data)
 d[field_art.PACKAGE:field_art.NEXT]=field_graphics+bytes(field_art.NEXT-field_art.PACKAGE-len(field_graphics))
 for name in ['intro_art','intro_panels','battle_art','ending_art']:
  module=__import__(name)
  graphics=module.patch(data)
  d[module.PACKAGE:module.NEXT]=graphics+bytes(module.NEXT-module.PACKAGE-len(graphics))
 return bytes(d),hits,chars

def build(src,dst):
 data=read_track(src)
 if hashlib.sha256(data).hexdigest()!='774037ac29b20de04192084197db8e1bc40212b9c5dc6e55c22a57bcb23b038c':raise ValueError('unsupported Japanese track 2 payload')
 out,hits,chars=patch(data)
 if dst.exists():raise FileExistsError(dst)
 shutil.copyfile(src,dst)
 changed=0
 with dst.open('r+b') as f:
  # Track 22 is a shortened mirror; all changed sectors must fit both.
  for start,count in [(START,SECTORS),(165345,SECTORS)]:
   for i in range(min(count,SECTORS)):
    a=i*2048;payload=out[a:a+2048]
    if payload==data[a:a+2048] and not (start==165345 and i>=5235):continue
    f.seek((start+i)*2352);old=f.read(2352)
    if len(old)==2352:
     if old[16:2064]!=data[a:a+2048]:raise ValueError(f'mirror mismatch {start} sector {i}')
     lba=header_lba(old)
    else:
     f.seek((start+5234)*2352);lba=header_lba(f.read(2352))+i-5234
    f.seek((start+i)*2352);f.write(make_sector(lba,payload));changed+=1
 print(json.dumps(dict(translated=len(hits),syllables=len(chars),changed_sectors=changed),ensure_ascii=False))
 (ROOT/'.work/translation-hits.json').write_text(json.dumps(hits,ensure_ascii=False,indent=2))
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]))
