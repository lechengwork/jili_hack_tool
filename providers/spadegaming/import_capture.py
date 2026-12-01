#!/usr/bin/env python3
"""Offline import of an explicitly supplied S-LK03 HAR. Never logs in or starts spins."""
import argparse,base64,copy,hashlib,importlib.util,json,os,sys
from pathlib import Path
import sg_codec as codec
ROOT=Path(__file__).resolve().parent;GAME=ROOT/'games/S-LK03'
spec=importlib.util.spec_from_file_location('sg_import_adapter',GAME/'math_adapter.py');adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
def atomic(path,value):
 path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_name(path.name+'.tmp');tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');os.replace(tmp,path)
def sanitize(plain):
 command,body=adapter.parse(plain)
 for key in ('sessionId','token'):
  if key in body:plain=plain.replace(json.dumps(body[key]),json.dumps('LOCALMOCK'))
 return plain
def import_har(path,out=GAME):
 raw=Path(path).read_bytes();source_hash=hashlib.sha256(raw).hexdigest();har=json.loads(raw);frames=[f for e in har['log']['entries'] for f in e.get('_webSocketMessages',[])];key=iv=None;currency=None;pending={};rows=[];conflicts=[];decoded=0
 for i,frame in enumerate(frames):
  data=frame['data'].strip()
  if data=='99999':continue
  if data.startswith('99999.'):
   pieces=data.split('.',1)[1].split('|');key=bytes.fromhex(pieces[0]);iv=bytes.fromhex(pieces[1]);continue
  if data=='0.h':continue
  if not key:raise ValueError('No per-session key before encrypted payload')
  plain=codec.decrypt(data,key,iv)
  assert base64.b64decode(codec.encrypt(plain,key,iv))==base64.b64decode(data+'='*((-len(data))%4));decoded+=1
  command,body=adapter.parse(plain)
  if command==1 and frame['type']=='receive':currency=body['acct']['currency']
  if command==600 and frame['type']=='receive' and body['gc']!='S-LK03':raise ValueError('Wrong game capture')
  if command not in (604,606):continue
  correlation=(command,body.get('serialNo'))
  if frame['type']=='send':
   if correlation in pending:raise ValueError('Ambiguous duplicate pending request')
   pending[correlation]=plain;continue
  if correlation not in pending:raise ValueError('Orphan gameplay response')
  request=pending.pop(correlation)
  if body.get('code')!=0:continue
  if currency not in ('PTS','THB'):raise ValueError('Unverified currency; capture schema needs review')
  req,res=sanitize(request),sanitize(plain);doc=adapter.round_to_math(req,res,currency,Path(path).name)
  if command==606 and (not body.get('srs') or body['srs'][-1].get('fg',{}).get('spi')!=0):raise ValueError('Incomplete feature package')
  wire={'round_id':doc['round_id'],'currency':currency,'command':command,'request_plain':req,'response_plain':res}
  assert adapter.math_round_to_wire(doc,wire)==(req,res)
  target=Path(out)/'math'/(doc['round_id']+'.json');wirepath=Path(out)/'wire'/target.name
  # Existing source/wire is immutable; team-modified math must survive a re-import.
  if target.exists() and json.loads(target.read_text())!=doc:conflicts.append(doc['round_id']);continue
  if wirepath.exists() and json.loads(wirepath.read_text())!=wire:raise ValueError('Wire identity conflict')
  atomic(wirepath,wire);atomic(target,doc);rows.append(doc['round_id'])
 if pending:raise ValueError('Unanswered gameplay requests')
 report={'source_name':Path(path).name,'source_sha256':source_hash,'verified_cipher_frames':decoded,'round_ids':rows,'conflicts':conflicts,'new_online_rounds':0}
 atomic(Path(out)/'analysis'/('import_'+source_hash[:12]+'.json'),report);return report
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('har',type=Path);p.add_argument('--out',type=Path,default=GAME);a=p.parse_args();print(json.dumps(import_har(a.har,a.out)))
