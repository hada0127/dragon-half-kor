"""Package an xdelta-only release and verify decoding against the tested BIN."""
import argparse,json,re,shutil,subprocess,tempfile
from pathlib import Path
from apply import digest
from test_disc import run as verify_disc,ORIGINAL_SHA256
ROOT=Path(__file__).resolve().parents[1]
VERSION='1.4.0'

def run(original,patched,original_cue,outdir):
 if outdir.exists():raise FileExistsError(outdir)
 verify_disc(original,patched)
 outdir.mkdir(parents=True)
 stem=f'Dragon Half (Korean v{VERSION})';patch=outdir/f'dragon-half-ko-v{VERSION}.xdelta'
 cue=outdir/(stem+'.cue');output_name=stem+'.bin'
 text=original_cue.read_text();assert len(re.findall(r'^FILE ',text,re.M))==1
 text=re.sub(r'^FILE .*$',f'FILE "{output_name}" BINARY',text,count=1,flags=re.M);cue.write_text(text)
 subprocess.run(['xdelta3','-A','-e','-s',str(original),str(patched),str(patch)],check=True)
 with tempfile.TemporaryDirectory(prefix='dragon-half-verify-',dir=patched.parent) as temp:
  decoded=Path(temp)/'decoded.bin'
  subprocess.run(['xdelta3','-d','-s',str(original),str(patch),str(decoded)],check=True)
  assert digest(decoded)==digest(patched),'xdelta decode differs from tested disc'
 manifest={'version':VERSION,'source':{'bin_sha256':ORIGINAL_SHA256,'tested_chd_sha256':'987f31f9f57bde9954a8b59acf51f75541c8f2496ae6d19e0be6620e63c2a353'},'patch':{'file':patch.name,'sha256':digest(patch)},'output':{'bin':output_name,'cue':cue.name,'sha256':digest(patched),'bytes':patched.stat().st_size}}
 (outdir/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 shutil.copyfile(ROOT/'tools/apply.py',outdir/'apply.py')
 shutil.copyfile(ROOT/'font/Galmuri-LICENSE.txt',outdir/'Galmuri-LICENSE.txt')
 (outdir/'README.txt').write_text(f'''드래곤하프 한글 패치 v{VERSION}

본인 소유 일본판 원본 BIN 또는 CHD에 적용해 주세요. 게임 이미지와 BIOS는 포함하지 않습니다.
필수: Python 3, xdelta3. CHD 입력에는 chdman도 필요합니다.
macOS: brew install xdelta rom-tools

python3 apply.py "Dragon Half (Japan).chd" ./korean
또는
python3 apply.py original.bin ./korean

출력 CUE를 PC엔진 Super CD-ROM² 에뮬레이터에서 실행하세요. 일본 System Card 3.0 BIOS는 별도 준비하세요.
검증된 원본과 출력 SHA-256은 manifest.json에 있습니다. 기존 출력 파일은 덮어쓰지 않습니다.
이전 패치에 덧씌우지 말고 원본에 적용하세요. 이전 에뮬레이터 저장 상태는 글꼴 로드를 건너뛰므로 사용하지 마세요. 새로 부팅한 뒤 게임 내 저장을 불러오세요.

대사, 아이템/퀘스트/메뉴, 8px HUD, 설정/타이틀/필드/전투/엔딩 그림 글자,
크레딧과 음성 인트로 자막을 한국어로 바꿉니다. 원래 음성과 음악, 브랜드/저작권 표기는 유지합니다.
글꼴: 갈무리 (SIL OFL 1.1, 동봉 라이선스 참고).
대상 저장소: https://github.com/hada0127/dragon-half-kor
소스와 검증 방법은 저장소의 README.md를 참고하세요.
기존 작업 참고: hada0127/seiya-monogatari-kor, hada0127/gs-mikami-kor.

검증: Beetle PCE Fast의 전체 부팅/인트로 자막, 메뉴/저장·로드/전투 및 네 엔딩.
실제 PC엔진 하드웨어에서는 검증하지 않았습니다.
''')
 archive=outdir.parent/f'dragon-half-ko-v{VERSION}.zip'
 if archive.exists():raise FileExistsError(archive)
 shutil.make_archive(str(archive.with_suffix('')),'zip',outdir.parent,outdir.name)
 print('PASS: xdelta round trip matched tested disc')
 print(json.dumps(manifest,ensure_ascii=False))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['original','patched','original_cue','outdir']:p.add_argument(key,type=lambda x:Path(x).resolve())
 a=p.parse_args();run(a.original,a.patched,a.original_cue,a.outdir)
