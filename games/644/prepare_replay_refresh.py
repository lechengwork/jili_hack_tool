"""Prepare pinned 21c8e public resources without changing the archived replay."""
import hashlib,json,posixpath,re,shutil,sys,time,urllib.parse
from pathlib import Path
import requests
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
sys.path.insert(0,str(ROOT/'routex'))
from texture_variants import expand_uuid,image_records
from ccon_metadata import decode,decode_pack
from asset_audit import validate_content,random_extensions
from repair_asset_gaps import literal_native_names,IMAGE_EXTENSIONS
STAGE=HERE/'static';EVIDENCE=HERE/'analysis/replay-refresh-21c8e';ORIGIN='https://uat-wbgame.jlfafafa3.com/'
SOURCE=HERE/'webcap/20261214-105605-f8cacd12'

def sha(b):return hashlib.sha256(b).hexdigest()
def run():
 EVIDENCE.mkdir(parents=True,exist_ok=True);STAGE.mkdir(parents=True,exist_ok=True)
 proof=json.loads((SOURCE/'frontend_refresh.json').read_text());assert proof['main_version']=='21c8e'
 evidence={};journal=EVIDENCE/'asset_sources.jsonl'
 if journal.exists():
  for line in journal.read_text().splitlines():
   r=json.loads(line);evidence[r['path']]=r
 recorded=dict(proof['files'])
 for line in(SOURCE/'asset_sources.jsonl').read_text().splitlines():
  r=json.loads(line);recorded[r['path']]=r
 for relative,record in recorded.items():
  source=SOURCE/'static'/relative
  if not source.is_file():continue
  data=source.read_bytes()
  if sha(data)!=record['sha256']:raise ValueError('Captured public source changed: '+relative)
  target=STAGE/relative;target.parent.mkdir(parents=True,exist_ok=True)
  if target.exists()and target.read_bytes()!=data:raise ValueError('Staging conflict '+relative)
  if not target.exists():target.write_bytes(data)
  evidence[relative]={'path':relative,'sha256':sha(data),'bytes':len(data),'source':'closed verified 21c8e capture','original_url':ORIGIN+relative}
 network=requests.Session();failures=[]
 def fetch(relative,optional=False):
  relative=posixpath.normpath(relative)
  if relative.startswith(('../','/'))or'?'in relative:raise ValueError('Invalid public resource path')
  p=STAGE/relative
  if p.exists():return p.read_bytes()
  url=ORIGIN+urllib.parse.quote(relative,safe='/')
  try:
   r=network.get(url,timeout=(5,12),allow_redirects=False)
   if r.status_code!=200:
    if optional and r.status_code==404:return None
    raise ValueError('HTTP '+str(r.status_code))
   data=r.content
   if not data or len(data)>32*1024**2 or data.lstrip().lower().startswith(b'<!doctype html')and not relative.endswith('.html'):raise ValueError('Invalid asset content')
   if p.suffix=='.json':json.loads(data)
   p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
   row={'path':relative,'sha256':sha(data),'bytes':len(data),'original_url':url};evidence[relative]=row
   with journal.open('a')as out:out.write(json.dumps(row)+'\n')
   return data
  except Exception as e:
   failures.append({'path':relative,'error':str(e)});return None
 try:
  # The captured mutable version manifests pin all common bundle revisions.
  bundles={}
  settings=json.loads(next((STAGE/'gme/src').glob('settings.*.json')).read_text())
  for name,version in settings['assets']['bundleVers'].items():bundles['gme/assets/'+name]=version
  for manifest in STAGE.rglob('versions.json'):
   for name,version in json.loads(manifest.read_text()).items():
    if name=='bundle.js':fetch((manifest.parent.parent/'src/chunks'/('bundle.'+version+'.js')).relative_to(STAGE).as_posix());continue
    bundles[(manifest.parent/name).relative_to(STAGE).as_posix()]=version
  for folder,version in bundles.items():
   fetch(folder+'/config.'+version+'.json');fetch(folder+'/index.'+version+'.js')
  # Exact split-engine imports referenced by downloaded engine modules.
  scanned=set()
  for _ in range(6):
   files=[p for p in(STAGE/'gme/cocos-js').rglob('*.js')if p not in scanned]
   if not files:break
   for p in files:
    scanned.add(p)
    for relative in re.findall(r'''["'](\.?\.?/[A-Za-z0-9_./-]+\.(?:js|wasm))["']''',p.read_text()):fetch(posixpath.join(p.parent.relative_to(STAGE).as_posix(),relative))
  for config_path in sorted(STAGE.rglob('config*.json')):
   config=json.loads(config_path.read_text())
   if 'uuids'not in config:continue
   folder=config_path.parent.relative_to(STAGE).as_posix();uuids=config['uuids'];imports=dict(zip(config['versions'].get('import',[])[::2],config['versions'].get('import',[])[1::2]));packed=set()
   for pack,ids in config.get('packs',{}).items():
    packed.update(ids);i=uuids.index(pack)if pack in uuids else None;version=imports.get(i)
    prefix=folder+'/'+config.get('importBase','import')+'/'+pack[:2]+'/'+pack+('.'+version if version else'')
    if not any((STAGE/(prefix+ext)).exists()for ext in ['.json','.bin','.cconb']):
     binary=bool(ids and ids[0]in config.get('extensionMap',{}).get('.cconb',[]));fetch(prefix+('.bin'if binary else'.json'))
   for i,version in imports.items():
    if i in packed or uuids[i]in config.get('packs',{}):continue
    uid=expand_uuid(uuids[i]);prefix=folder+'/'+config.get('importBase','import')+'/'+uid[:2]+'/'+uid+'.'+version
    if any((STAGE/(prefix+ext)).exists()for ext in ['.json','.bin','.cconb']):continue
    extensions=[ext for ext,ids in config.get('extensionMap',{}).items()if i in ids];ext=extensions[0]if len(extensions)==1 else'.json'
    fetch(prefix+('.bin'if ext=='.cconb'else ext))
   print('metadata',folder,flush=True)
  native_unresolved=[];binary_proof=[];extensions,extension_evidence=random_extensions(STAGE)
  for config_path in sorted(STAGE.rglob('config*.json')):
   config=json.loads(config_path.read_text())
   if 'uuids'not in config:continue
   folder=config_path.parent;uuids=config['uuids'];imports=dict(zip(config['versions'].get('import',[])[::2],config['versions'].get('import',[])[1::2]));metadata={}
   def documents(path):
    data=path.read_bytes()
    if path.suffix=='.json':return [json.loads(data)]
    if data[:4]==b'CCON':
     result=decode(data);binary_proof.append({'path':path.relative_to(STAGE).as_posix(),'sha256':sha(data),'container':'CCON','version':result['version']});return [result['document']]
    if data[:4]==b'BINP':
     result=decode_pack(data);binary_proof.append({'path':path.relative_to(STAGE).as_posix(),'sha256':sha(data),'container':'BINP','version':result['version']});return [x['document']for x in result['members']]
    raise ValueError('Unsupported original binary import: '+str(path))
   packed=set()
   for pack,ids in config.get('packs',{}).items():
    packed.update(ids);i=uuids.index(pack)if pack in uuids else None;version=imports.get(i);prefix=pack+('.'+version if version else'.');paths=[p for p in(folder/'import'/pack[:2]).glob(prefix+'*')if p.is_file()]
    if len(paths)!=1:continue
    try:
     docs=documents(paths[0]);doc=docs[0]
     if paths[0].suffix=='.json':docs=doc.get('data')if isinstance(doc,dict)else doc[5]
     if len(docs)!=len(ids):raise ValueError('Pack member count mismatch')
     for idx,document in zip(ids,docs):metadata[expand_uuid(uuids[idx])]=(document,paths[0])
    except Exception as e:native_unresolved.append({'path':str(paths[0].relative_to(STAGE)),'reason':str(e)})
   for idx,version in imports.items():
    if idx in packed or uuids[idx]in config.get('packs',{}):continue
    uid=expand_uuid(uuids[idx]);paths=list((folder/'import'/uid[:2]).glob(uid+'.'+version+'.*'))
    if len(paths)==1:
     try:metadata[uid]=(documents(paths[0])[0],paths[0])
     except Exception as e:native_unresolved.append({'path':str(paths[0].relative_to(STAGE)),'reason':str(e)})
   for idx,version in zip(config['versions'].get('native',[])[::2],config['versions'].get('native',[])[1::2]):
    uid=expand_uuid(uuids[idx]);prefix=folder/'native'/uid[:2]/(uid+'.'+version);existing=list(prefix.parent.glob(prefix.name+'.*'))+list(prefix.glob('*'));options=set();meta=metadata.get(uid)
    if meta:
     document,meta_path=meta
     for name in literal_native_names(document):options.add(name)
     for image in image_records(document):
      for fmt in str(image['fmt']).split('_'):
       f=fmt.split('@')[0]
       if f.isdigit()and int(f)<len(IMAGE_EXTENSIONS):options.add(IMAGE_EXTENSIONS[int(f)])
    info=config.get('paths',{}).get(str(idx),[])
    if not options and info and len(extensions.get(info[0],[]))==1:options.update(extensions[info[0]])
    if not options:
     if not existing:native_unresolved.append({'config':str(config_path.relative_to(STAGE)),'uuid':uid,'version':version,'reason':'original native extension unresolved'})
     continue
    for ext in options:
     target=prefix.parent/(prefix.name+ext)if ext.startswith('.')else prefix/ext
     data=fetch(target.relative_to(STAGE).as_posix())
     if data is not None:
      try:validate_content(target,version)
      except Exception as e:native_unresolved.append({'path':str(target.relative_to(STAGE)),'reason':str(e)})
   print('native',folder.relative_to(STAGE),flush=True)
  (EVIDENCE/'binary_metadata.json').write_text(json.dumps({'files':binary_proof,'unresolved':native_unresolved},indent=2)+'\n')
  # Save a complete non-secret source ledger before the next inventory pass.
  (EVIDENCE/'public_sources.json').write_text(json.dumps({'main_version':'21c8e','files':list(evidence.values()),'failures':failures},indent=2)+'\n')
  print(json.dumps({'stage':str(STAGE),'files':len(evidence),'failures':failures[:20],'failure_count':len(failures)}),flush=True)
 finally:network.close()
if __name__=='__main__':run()
