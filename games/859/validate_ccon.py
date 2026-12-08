"""CCON1/2 metadata documents and chunks versus this game's original engine."""
import collections,hashlib,json,subprocess,sys,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent;STATIC=HERE/'static'
sys.path.insert(0,str(HERE.parent.parent/'routex'));from ccon_metadata import decode,normalize,decode_pack
sha=lambda data:hashlib.sha256(data).hexdigest()
def run():
 evidence={r['path']:r['sha256'] for r in json.loads((HERE/'asset_snapshot.json').read_text())['files']}
 evidence.update({r['target']:r['sha256'] for r in json.loads((HERE/'import_repairs.json').read_text())['outcomes'] if r['status']=='restored'})
 engine='fg5jp/cocos-js/_virtual_cc-CHL0DISL.js';files=sorted(p for p in STATIC.rglob('*') if p.is_file() and 'import' in p.parts and p.suffix in ('.bin','.cconb') and p.read_bytes()[:4] in (b'CCON',b'BINP'))
 if not files:raise ValueError('No CCON metadata found')
 if sha((STATIC/engine).read_bytes())!=evidence[engine]:raise ValueError('Original engine hash mismatch')
 for path in files:
  if sha(path.read_bytes())!=evidence[path.relative_to(STATIC).as_posix()]:raise ValueError('Unverified CCON source')
 request={'engine':str(STATIC/engine),'engine_sha256':evidence[engine],'files':[str(path) for path in files]}
 proc=subprocess.Popen(['node','--max-old-space-size=128',str(HERE/'analysis/check_ccon.cjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 try:
  stdout,stderr=proc.communicate(json.dumps(request),timeout=45)
  if proc.returncode:raise ValueError('Original decoder failure: '+stderr[:500])
  native=json.loads(stdout)
 finally:
  if proc.poll() is None:proc.kill();proc.wait(timeout=3)
 rows=[];versions=collections.Counter()
 for path,expected in zip(files,native['rows']):
  if expected['path']!=str(path):raise ValueError('Native output order mismatch')
  data=path.read_bytes()
  if data[:4]==b'BINP':
   container=decode_pack(data);version=container['version'];count=len(container['members'])
   members=[{'bytes':m['bytes'],'sha256':m['sha256'],'document':normalize(m['document']),'chunks':m['chunks']} for m in container['members']]
   if members!=expected['binp_members']:raise ValueError('Original/Python BINP member mismatch')
   configs=[json.loads(p.read_text()) for p in STATIC.rglob('config.*.json') if path.parent.parent.parent==p.parent]
   key=path.name.split('.')[0];pack_counts=[len(c['packs'][key]) for c in configs if key in c.get('packs',{})]
   if pack_counts!=[count]:raise ValueError('Original config pack count mismatch')
   rows.append({'path':path.relative_to(STATIC).as_posix(),'version':version,'container':'BINP','members':count,'sha256':sha(data),'bytes':len(data),'member_hashes':[m['sha256'] for m in members],'original_decoder_match':True})
   continue
  parsed=decode(data)
  if normalize(parsed['document'])!=expected['document'] or parsed['chunks']!=expected['chunks']:raise ValueError('Native/Python CCON mismatch: '+str(path))
  versions[parsed['version']]+=1;rows.append({'path':path.relative_to(STATIC).as_posix(),'version':parsed['version'],'sha256':sha(data),'bytes':len(data),'binary_chunks':parsed['chunks'],'original_decoder_match':True})
 if len(rows)!=len(files) or len(rows)!=len(native['rows']):raise ValueError('Decoder output count mismatch')
 sample=bytearray(next(p for p in files if p.read_bytes()[:4]==b'CCON').read_bytes());sample[4:8]=(99).to_bytes(4,'little')
 try:decode(sample)
 except ValueError:strict_unknown=True
 else:raise ValueError('Python accepted unsupported version')
 report={'game_id':859,'scope':'CCON1/2 documents/chunks plus BINP2 all members and original config pack count; not animation rendering','engine':engine,'engine_sha256':evidence[engine],'isolated_original_decoder_sha256':native['decoder_sha256'],'verified_containers':len(rows),'container_versions':dict(versions),'invalid_framing_rejected':native['invalid_framing_rejected'],'native_unknown_version_document_is_undefined':native['native_unknown_version_document_is_undefined'],'python_rejects_unsupported_versions':strict_unknown,'no_full_engine_or_game_execution':True,'files':rows}
 (HERE/'ccon_metadata_validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='files'}))
if __name__=='__main__':run()
