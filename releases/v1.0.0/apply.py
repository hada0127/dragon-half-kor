"""Apply a verified Dragon Half Korean patch to an owned Japanese BIN or CHD."""
import argparse,hashlib,json,shutil,subprocess,tempfile
from pathlib import Path

def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()

def apply(original,outdir,patch_dir):
 manifest=json.loads((patch_dir/'manifest.json').read_text())
 for name in [manifest['patch']['file'],manifest['output']['bin'],manifest['output']['cue']]:
  if Path(name).name!=name:raise ValueError('invalid manifest filename')
 if not shutil.which('xdelta3'):raise SystemExit('xdelta3 is required (macOS: brew install xdelta)')
 outdir.mkdir(parents=True,exist_ok=True)
 output=outdir/manifest['output']['bin'];cue=outdir/manifest['output']['cue'];patch=patch_dir/manifest['patch']['file']
 if output.exists() or cue.exists():raise FileExistsError('output BIN/CUE already exists')
 if digest(patch)!=manifest['patch']['sha256']:raise ValueError('patch checksum mismatch')
 with tempfile.TemporaryDirectory(prefix='dragon-half-source-',dir=outdir) as temp:
  source=original
  if original.suffix.lower()=='.chd':
   if not shutil.which('chdman'):raise SystemExit('chdman is required for CHD input (macOS: brew install rom-tools)')
   source=Path(temp)/'source.bin'
   subprocess.run(['chdman','extractcd','-i',str(original),'-o',str(Path(temp)/'source.cue'),'-ob',str(source)],check=True)
  if digest(source)!=manifest['source']['bin_sha256']:raise ValueError('unsupported Japanese original BIN; see manifest.json')
  subprocess.run(['xdelta3','-d','-s',str(source),str(patch),str(output)],check=True)
  if digest(output)!=manifest['output']['sha256']:raise ValueError('output checksum mismatch')
  shutil.copyfile(patch_dir/manifest['output']['cue'],cue)
 print('PASS: patch applied and output SHA-256 verified')
 print(cue)
 return output,cue

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('original',type=Path);p.add_argument('outdir',type=Path)
 p.add_argument('--patch-dir',type=Path,default=Path(__file__).resolve().parent)
 a=p.parse_args();apply(a.original.resolve(),a.outdir.resolve(),a.patch_dir.resolve())
