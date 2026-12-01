#!/usr/bin/env python3
"""Fetch publicly referenced MegaBlock assets; never starts a round."""
import concurrent.futures,hashlib,json,re,subprocess
from pathlib import Path
from urllib.parse import urljoin,urlsplit,unquote
ROOT=Path(__file__).resolve().parent/'games/megablock/static'
BASE='https://megablock.inout.games/'
REF=re.compile(r'''["'`](\.?\.?/?[^"'`<>\s{}]+?\.(?:js|css|json|png|webp|svg|jpg|jpeg|ico|mp3|m4a|webm|ogg|wav|woff2?|ttf|skel|atlas|ktx2|wasm|data|unityweb|br|gz)(?:\?[^"'`<>\s{}]*)?)["'`]''')
def resolve(ref,parent):
    if ref.startswith(('data:','blob:')):return None
    u=urljoin(parent,ref);p=urlsplit(u)
    if p.hostname!='megablock.inout.games' or p.query or p.fragment:return None
    name=unquote(p.path).lstrip('/')
    if not name or '..' in Path(name).parts:return None
    return u,name
def run():
    ROOT.mkdir(parents=True,exist_ok=True)
    queue={BASE+'manifest.json',BASE+'favicon.ico'}
    config=ROOT/'configuration.json'
    if config.exists():
        build=json.loads(config.read_text()).get('build') or {}
        if build.get('engine')=='unity':
            for suffix in ['loader.js','data.br','framework.js.br','wasm.br']:
                queue.add(urljoin(BASE,build['baseUrl'].rstrip('/')+'/Build/'+build['buildId']+'.'+suffix))
    done=set();manifest={};errors={}
    for p in ROOT.rglob('*'):
        if p.is_file() and p.suffix in ('.js','.css','.html','.json'):
            parent=urljoin(BASE,p.relative_to(ROOT).as_posix())
            for ref in REF.findall(p.read_text(errors='replace')):
                hit=resolve(ref,parent)
                if hit:queue.add(hit[0])
    def one(u):
        hit=resolve(u,BASE)
        if not hit:return u,None,'invalid URL'
        _,name=hit;p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True)
        if not p.exists():
            temp=p.with_name(p.name+'.download')
            r=subprocess.run(['curl','-fsSL','--max-time','50',u,'-o',str(temp)],capture_output=True)
            if r.returncode:return u,None,'HTTP fetch failed'
            temp.replace(p)
        return u,p,None
    while queue:
        batch=sorted(queue-done);queue=set()
        if not batch:break
        if len(done)+len(batch)>1800:raise ValueError('Asset reference limit exceeded')
        for u,p,error in concurrent.futures.ThreadPoolExecutor(max_workers=8).map(one,batch):
            done.add(u)
            if error:errors[u]=error;continue
            b=p.read_bytes();manifest[p.relative_to(ROOT).as_posix()]={'url':u,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
            if p.suffix in ('.js','.css','.html','.json'):
                for ref in REF.findall(b.decode(errors='replace')):
                    hit=resolve(ref,u)
                    if hit and hit[0] not in done:queue.add(hit[0])
        print('assets',len(manifest),'errors',len(errors),flush=True)
    (ROOT.parent/'asset_validation.json').write_text(json.dumps({'files':manifest,'errors':errors,'note':'Literal references only; runtime requests and cross-platform completeness not yet verified.'},indent=2)+'\n')
if __name__=='__main__':run()
