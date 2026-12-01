#!/usr/bin/env python3
"""Passive live Mines exporter, complete request/response SFS verification first."""
import json,base64,argparse,time,copy
from pathlib import Path
import sfs_codec as codec
import math_adapter as adapter
ROOT=Path(__file__).resolve().parent;GAME=ROOT/'games/mines'
ACTIONS={'betHandler':'betResponse','openCellHandler':'openCellResponse','cashOutHandler':'cashOutResponse','autoPlayHandler':'autoPlayResponse'}
def atomic(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);text=json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
 if path.exists() and path.read_text()==text:return
 tmp=path.with_suffix('.tmp');tmp.write_text(text);tmp.replace(path)
def export_session(session):
 f=session/'ws_frames.jsonl'
 if not f.exists():return {'rounds':0,'complete_rounds':0,'errors':[]}
 pending={};active={};rounds=[];errors=[];verified=0;initial=[]
 for line in f.read_text().splitlines():
  try:r=json.loads(line)
  except json.JSONDecodeError:continue
  try:
   raw=base64.b64decode(r['wire_b64']);node,template=codec.decode_frame(raw)
   if codec.encode_frame(node,template)!=raw:raise ValueError('Frame round-trip failed')
   verified+=1;plain=codec.plain(node);p=plain.get('p',{});cmd=p.get('c');conn=r['connection']
   item={'typed':node,'template':template}
   if r['direction']=='recv' and ((plain.get('c')==0 and plain.get('a') in (0,1)) or cmd=='init'):
    initial.append(item)
   if r['direction']=='send' and cmd in ACTIONS:
    pending[(conn,ACTIONS[cmd])]={'send':item,'command':cmd.removesuffix('Handler'),'seq':r['seq']}
   elif r['direction']=='recv' and (conn,cmd) in pending:
    pair=pending.pop((conn,cmd));pair['recv']=item
    data=p['p'];request=codec.plain(adapter.params(pair['send']['typed']))
    if data.get('code')!=200:
     errors.append({'seq':r['seq'],'command':cmd,'error':'Non-success response retained in private raw'});continue
    if cmd in ('betResponse','autoPlayResponse'):
     rid=session.name+'-'+str(len(rounds)+1).zfill(4)
     doc={'schema_version':1,'capture_round_id':rid,'currency':data.get('currency','IDR'),'complete':False,'mode':pair['command'],'spinReq':request,'data':data,'steps':[]}
     wire={'capture_round_id':rid,'bet':pair,'steps':[]};current={'doc':doc,'wire':wire};rounds.append(current);active[conn]=current
     if cmd=='autoPlayResponse':doc['complete']=True
    else:
     if conn not in active:raise ValueError('Unpaired gameplay response')
     current=active[conn];current['doc']['steps'].append({'command':pair['command'],'spinReq':request,'data':data});current['wire']['steps'].append(pair)
     if cmd=='cashOutResponse' or data.get('endGame'):
      current['doc']['complete']=True;active.pop(conn,None)
  except Exception as e:errors.append({'seq':r.get('seq'),'error':str(e)})
 conflicts=[]
 for entry in rounds:
  doc,wire=entry['doc'],entry['wire'];rid=doc['capture_round_id']
  back=adapter.encode_round(doc,wire)
  for pair,encoded in zip([wire['bet']]+wire['steps'],back):
   for side,b in zip(['send','recv'],encoded):
    if b!=base64.b64decode(pair[side]['template']['wire_b64']):raise ValueError('Round reconstruction differs')
  dest=GAME/'math'/(rid+'.json');original=session/'math_original'/(rid+'.json')
  previous=json.loads(original.read_text()) if original.exists() else None
  if dest.exists() and json.loads(dest.read_text()) not in [previous,doc]:conflicts.append(rid)
  else:atomic(dest,doc)
  atomic(original,doc);atomic(GAME/'wire'/(rid+'.json'),wire)
 if initial:atomic(session/'init_frames.private.json',initial[:3])
 report={'session':session.name,'rounds':len(rounds),'complete_rounds':sum(r['doc']['complete'] for r in rounds),'verified_frames':verified,'errors':errors,'edited_math_conflicts':conflicts,'round_ids':[r['doc']['capture_round_id'] for r in rounds]}
 atomic(GAME/'capture_validation.json',report)
 return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--watch',action='store_true');a=p.parse_args();session=GAME/'sessions'/(GAME/'sessions/latest.txt').read_text().strip();last=None
 while True:
  report=export_session(session)
  if report!=last:print(json.dumps({k:v for k,v in report.items() if k!='round_ids'},ensure_ascii=False),flush=True);last=report
  if not a.watch:break
  time.sleep(1)
