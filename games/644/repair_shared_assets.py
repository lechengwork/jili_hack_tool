"""Restore exact frozen common-bundle sources; never copy game-specific data or replace files."""
import hashlib,json,os,sys,tempfile
from pathlib import Path
from urllib.parse import urlsplit,unquote
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent;STATIC=HERE/'static'
SOURCE=ROOT/'games/686/packages/20261214-new';EVIDENCE=HERE/'analysis/shared-assets-20261217'
sys.path.insert(0,str(ROOT/'routex'));from asset_audit import validate_content

def sha(data):return hashlib.sha256(data).hexdigest()
def save(path,value):
 path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');tmp.replace(path)
def run():
 EVIDENCE.mkdir(parents=True,exist_ok=True)
 sources=json.loads((SOURCE/'original_sources.json').read_text());base='aeon/3.8/web-mobile/assets/'
 versions=json.loads((STATIC/base/'versions.json').read_text());bundles={};plan=[];conflicts=[]
 for name,revision in versions.items():
  if name=='bundle.js':continue
  config=base+name+'/config.'+revision+'.json';p=SOURCE/'static'/config;record=sources.get(config)
  if not record or not p.is_file()or sha(p.read_bytes())!=record['sha256']:raise ValueError('Missing verified common config: '+config)
  destination=STATIC/config
  if destination.exists()and destination.read_bytes()!=p.read_bytes():raise ValueError('Common config conflict: '+config)
  bundles[base+name+'/']={'config':config,'sha256':record['sha256'],'version':revision}
 for relative,record in sources.items():
  prefix=next((key for key in bundles if relative.startswith(key)),None)
  if prefix is None:continue
  bundle=bundles[prefix];proof=record.get('evidence');u=urlsplit(record['url'])
  if u.scheme!='https'or u.hostname!='uat-wbgame.jlfafafa3.com'or u.query or unquote(u.path).lstrip('/')!=relative:raise ValueError('Unconfirmed original path: '+relative)
  if '/config.'in relative and relative!=bundle['config']:continue
  if '/index.'in relative and relative!=prefix+'index.'+bundle['version']+'.js':continue
  if '/native/'in relative or '/import/'in relative:
   if not isinstance(proof,dict):raise ValueError('Missing original metadata proof: '+relative)
   references=[str(v)for v in [proof.get('config'),proof.get('metadata'),*proof.get('references',[])]if v]
   if not any(v.split('#')[0]==bundle['config']for v in references):raise ValueError('Metadata belongs to another config: '+relative)
  source=SOURCE/'static'/relative;data=source.read_bytes()
  if sha(data)!=record['sha256']or len(data)!=record['bytes']:raise ValueError('Original source hash mismatch: '+relative)
  validate_content(source)
  target=STATIC/relative
  if target.exists():
   if sha(target.read_bytes())!=record['sha256']:conflicts.append(relative)
   continue
  plan.append((relative,record,bundle))
 save(EVIDENCE/'repair_plan.json',{'source_ledger':'games/686/packages/20261214-new/original_sources.json','verified_bundle_configs':list(bundles.values()),'planned_files':len(plan),'conflicts':conflicts})
 if conflicts:raise ValueError('Existing content conflicts; no writes performed')
 outcomes=[]
 for relative,record,bundle in plan:
  target=STATIC/relative;target.parent.mkdir(parents=True,exist_ok=True);data=(SOURCE/'static'/relative).read_bytes();assert sha(data)==record['sha256']
  with tempfile.NamedTemporaryFile(dir=target.parent,prefix='.restore-',delete=False)as out:out.write(data);temp=Path(out.name)
  try:
   try:os.link(temp,target)
   except FileExistsError:
    if sha(target.read_bytes())!=record['sha256']:raise ValueError('Concurrent destination conflict: '+relative)
  finally:temp.unlink(missing_ok=True)
  outcomes.append({'target':relative,'status':'restored','original_url':record['url'],'sha256':record['sha256'],'bytes':len(data),'source_cache':str((SOURCE/'static'/relative).relative_to(ROOT)),'config':bundle['config'],'config_sha256':bundle['sha256'],'metadata_evidence':record['evidence']})
 # Proven public source rows remain available to the existing real HTTP verifier.
 ledger_path=HERE/'analysis/replay-refresh-21c8e/public_sources.json';ledger=json.loads(ledger_path.read_text());rows={x['path']:x for x in ledger['files']}
 for row in outcomes:rows[row['target']]={'path':row['target'],'sha256':row['sha256'],'bytes':row['bytes'],'original_url':row['original_url'],'source':'verified identical frozen common-bundle cache','repair_report':'asset_repairs.json'}
 ledger['files']=list(rows.values());save(ledger_path,ledger)
 previous=json.loads((HERE/'asset_repairs.json').read_text()).get('outcomes',[])if(HERE/'asset_repairs.json').exists()else[]
 merged={r['target']:r for r in previous}
 for row in outcomes:merged[row['target']]=row
 save(HERE/'asset_repairs.json',{'game_id':644,'scope':'only frozen common bundles selected by 644 original versions.json; no other game protocol, math or keys copied','outcomes':list(merged.values()),'conflicts':[]})
 print(json.dumps({'verified_common_bundles':len(bundles),'restored_files':len(outcomes),'conflicts':0}),flush=True)
if __name__=='__main__':run()
