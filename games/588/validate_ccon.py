"""Compare complete CCON container parsing with the isolated original engine decoder."""
import hashlib,json,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;STATIC=HERE/'static'
def sha(data):return hashlib.sha256(data).hexdigest()
def decode(data):
 if len(data)<16:raise ValueError('truncated CCON')
 magic,version,total,length=struct.unpack_from('<IIII',data)
 if magic!=1313817411 or version!=1 or total!=len(data) or 16+length>total:raise ValueError('invalid CCON header')
 document=json.loads(data[16:16+length]);cursor=16+length;chunks=[]
 while cursor<total:
  cursor+=(8-cursor%8)%8
  if cursor+4>total:raise ValueError('truncated CCON chunk length')
  size=struct.unpack_from('<I',data,cursor)[0];cursor+=4
  if cursor+size>total:raise ValueError('truncated CCON chunk')
  chunks.append({'bytes':size,'sha256':sha(data[cursor:cursor+size])});cursor+=size
 if cursor!=total:raise ValueError('CCON boundary mismatch')
 return document,chunks

def run():
 original={r['path']:r['sha256'] for r in json.loads((HERE/'asset_snapshot.json').read_text())['files']}
 original.update({r['target']:r['sha256'] for r in json.loads((HERE/'import_repairs.json').read_text())['outcomes'] if r['status']=='restored'})
 engine='fullhouse9/cocos-js/cc.3834a.js';files=sorted(STATIC.rglob('*.cconb'))
 if sha((STATIC/engine).read_bytes())!=original[engine]:raise ValueError('original engine integrity failure')
 for file in files:
  if sha(file.read_bytes())!=original[file.relative_to(STATIC).as_posix()]:raise ValueError('unverified CCON source')
 request={'engine':str(STATIC/engine),'engine_sha256':original[engine],'files':[str(f) for f in files]}
 proc=subprocess.Popen(['node','--max-old-space-size=128',str(HERE/'analysis/check_ccon.cjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 try:
  stdout,stderr=proc.communicate(json.dumps(request),timeout=45)
  if proc.returncode:raise ValueError('Original CCON decoder failed: '+stderr[:500])
  native=json.loads(stdout)
 finally:
  if proc.poll() is None:proc.kill();proc.wait(timeout=3)
 rows=[]
 for file,result in zip(files,native['rows']):
  if result['path']!=str(file):raise ValueError('native result order mismatch')
  data=file.read_bytes();document,chunks=decode(data)
  if document!=result['document'] or chunks!=result['chunks']:raise ValueError('original/Python CCON decode mismatch')
  rows.append({'path':file.relative_to(STATIC).as_posix(),'sha256':sha(data),'bytes':len(data),'document_root':type(document).__name__,'binary_chunks':chunks,'original_decoder_match':True})
 if len(rows)!=len(files) or len(rows)!=len(native['rows']):raise ValueError('CCON result count mismatch')
 report={'game_id':588,'scope':'CCON version1 document and every binary chunk boundary/bytes; not AnimationClip rendering','engine':engine,'engine_sha256':original[engine],'isolated_original_decoder_sha256':native['decoder_sha256'],'verified_containers':len(rows),'invalid_headers_rejected':native['invalid_headers_rejected'],'no_full_engine_or_game_execution':True,'files':rows}
 (HERE/'ccon_metadata_validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='files'}))
if __name__=='__main__':run()
