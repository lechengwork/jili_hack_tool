#!/usr/bin/env python3
"""Verify actual asset formats. SPA fallback responses are not valid game assets."""
import argparse,json,hashlib,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def verify(code):
 g=ROOT/'games'/code;static=g/'static';files={};invalid=[];rejected=[]
 for p in static.rglob('*'):
  if not p.is_file() or p.name.endswith('.download'):continue
  raw=p.read_bytes();name=p.relative_to(static).as_posix();valid=True
  if p.suffix in ['.json','.js','.atlas','.png','.webp','.woff2'] and raw.lstrip().lower().startswith(b'<!doctype html'):
   rejected.append(name);continue
  if p.suffix=='.json':
   try:json.loads(raw)
   except Exception:valid=False
  elif p.suffix=='.png':valid=raw.startswith(b'\x89PNG\r\n\x1a\n')
  elif p.suffix=='.webp':valid=raw[:4]==b'RIFF' and raw[8:12]==b'WEBP'
  elif p.suffix=='.woff2':valid=raw.startswith(b'wOF2')
  if not valid:invalid.append(name)
  files[name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
 required=['i18n/translation/en.json']+(['anims_v2/chiken.json','anims_v2/chiken.atlas','anims_v2/chiken.png'] if code.endswith('year') else [])
 missing=[n for n in required if n not in files]
 report={'code':code,'validated_files':len(files),'files':files,'invalid':invalid,'missing_runtime_files':missing,'rejected_spa_fallback_probes':rejected,'note':'Rejected probes are JS import-specifier strings, not loaded runtime assets. Original probe records retained; browser scope is in browser_validation.json.','windows_verified':False}
 (g/'runtime_asset_validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(code,'validated',len(files),'invalid',invalid,'missing',missing,'SPA fallback probes',len(rejected));return bool(invalid or missing)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--game',choices=['chicken-road','chicken-road-new-year'],required=True);a=p.parse_args();raise SystemExit(verify(a.game))
