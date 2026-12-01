"""Download public assets referenced by each selected game's own frontend; no gameplay."""
import re,json,subprocess,concurrent.futures,hashlib
from pathlib import Path
from urllib.parse import urlsplit,urljoin,unquote
ROOT=Path(__file__).resolve().parent
REF=re.compile(r'''["']([^"'<>\s{}\\]+?\.(?:js|css|json|atlas|png|webp|svg|jpg|jpeg|ico|mp3|m4a|webm|ogg|wav|woff2?|ttf|fnt|ktx2)(?:\?[^"'<>\s{}\\]*)?)["']''')
def download(code):
 root=ROOT/'games'/code/'static';base='https://'+code+'.inout.games/';done=set();errors={};manifest={};todo=set()
 def resolve(ref,parent):
  if ref.startswith(('data:','blob:','http')):return None
  if ref.startswith('static/'):ref='/'+ref
  u=urljoin(parent,ref);p=urlsplit(u)
  if p.hostname!=code+'.inout.games' or p.query:return None
  name=unquote(p.path).lstrip('/')
  if not name or '..' in Path(name).parts:return None
  return u,name
 def scan(p,u):
  text=p.read_text(errors='replace')
  for ref in REF.findall(text):
   hit=resolve(ref,u)
   if hit and hit[0] not in done:todo.add(hit[0])
  for chunk in re.findall(r'return"static/js/async/"\+\w\+"\."\+\(\{([^}]+)',text):
   for key,value in re.findall(r'(\d+):"([a-f0-9]+)"',chunk):todo.add(base+'static/js/async/'+key+'.'+value+'.js')
 for p in root.rglob('*'):
  if p.is_file() and p.suffix in ['.js','.css','.json','.html']:scan(p,urljoin(base,p.relative_to(root).as_posix()))
 def one(u):
  hit=resolve(u.replace(base,''),base)
  if not hit:return u,None
  u,name=hit;p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
  if not p.exists():
   temp=p.with_name(p.name+'.download');r=subprocess.run(['curl','-fsSL','--max-time','35',u,'-o',str(temp)],capture_output=True)
   if r.returncode:errors[u]='HTTP fetch failed';return u,None
   temp.replace(p)
  return u,p
 while todo:
  batch=sorted(todo-done);todo=set()
  if not batch:break
  if len(done)+len(batch)>1800:raise ValueError('Reference limit')
  for u,p in concurrent.futures.ThreadPoolExecutor(max_workers=8).map(one,batch):
   done.add(u)
   if p:
    b=p.read_bytes();manifest[p.relative_to(root).as_posix()]={'url':u,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
    if p.suffix in ['.js','.css','.json','.html']:scan(p,u)
  print(code,'assets',len(manifest),'failed_reference_probes',len(errors),flush=True)
 (root.parent/'asset_validation.json').write_text(json.dumps({'files':manifest,'errors':errors,'browser_verified':False,'offline_complete':False,'note':'Literal references only. Dynamic frontend/S3/font/translation requests and actual rendering remain to be verified; failures are retained.'},indent=2)+'\n')
if __name__=='__main__':
 import sys
 for code in sys.argv[1:]:download(code)
