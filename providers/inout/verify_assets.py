#!/usr/bin/env python3
"""Check official configuration references and build files; no browser or gameplay."""
import hashlib,json
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parent/'games/megablock'
STATIC=ROOT/'static'
def main():
    config=json.loads((STATIC/'configuration.json').read_text());required=set()
    def walk(v):
        if isinstance(v,dict):
            for x in v.values():walk(x)
        elif isinstance(v,list):
            for x in v:walk(x)
        elif isinstance(v,str) and v.startswith(('./content/','/content/')):required.add(v.removeprefix('./').lstrip('/'))
    for key in ['overlayAssets','soundAssets','fontAssets']:walk(config.get(key,{}))
    b=config['build'];prefix=b['baseUrl'].removeprefix('./').rstrip('/')+'/Build/'+b['buildId']
    required.update(prefix+'.'+suffix for suffix in ['loader.js','data.br','framework.js.br','wasm.br'])
    files={};missing=[];invalid=[]
    for name in sorted(required):
        p=STATIC/name
        if not p.exists() or not p.stat().st_size:missing.append(name);continue
        raw=p.read_bytes();ext=p.suffix
        valid=True
        if ext=='.png':valid=raw.startswith(b'\x89PNG\r\n\x1a\n')
        elif ext=='.webp':valid=raw[:4]==b'RIFF' and raw[8:12]==b'WEBP'
        elif ext=='.ktx2':valid=raw.startswith(b'\xabKTX 20\xbb\r\n\x1a\n')
        elif ext=='.json':
            try:json.loads(raw)
            except Exception:valid=False
        if not valid:invalid.append(name)
        files[name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
    report={'required_configuration_files':len(required),'available':len(files),'missing':missing,'invalid':invalid,'files':files,'validation_type':'static configuration references','browser_validation_report':'browser_validation.json','windows_verified':False,'notes':['Configuration assets and Unity build checked; runtime/browser evidence and remaining limits are recorded separately in browser_validation.json.','asset_validation.json also lists failed conservative literal-reference probes; these are not all runtime-required assets.']}
    (ROOT/'configuration_asset_validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='files'},ensure_ascii=False))
    return bool(missing or invalid)
if __name__=='__main__':raise SystemExit(main())
