"""chicken-road-new-year-specific observed legacy gameService JSON adapter."""
import copy,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from lossless_json import loads,rewrite
CODE='chicken-road-new-year'
def validate_reply(x):
 req=loads(x['request_json']);ack=loads(x['response_json'])
 if req[0]!='gameService' or req[1].get('action') not in ('bet','step','withdraw'):return False
 if not isinstance(ack,list) or len(ack)!=1 or not isinstance(ack[0],dict):raise ValueError('Unexpected result ACK')
 d=ack[0]
 if 'error' in d:return False
 for key in ['isFinished','coeff','winAmount','difficulty','betAmount','currency']:
  if key not in d:raise ValueError('Missing '+key)
 if type(d['isFinished']) is not bool or d['currency']!='USD':raise ValueError('State/currency mismatch')
 for key in ['coeff','winAmount','betAmount']:
  if not isinstance(d[key],str) or not re.fullmatch(r'-?\d+(?:\.\d+)?',d[key]):raise ValueError('Unexpected decimal string '+key)
 if d['isFinished'] and type(d.get('isWin')) is not bool:raise ValueError('Unknown terminal outcome')
 def check(v):
  if isinstance(v,dict):
   for k,z in v.items():
    if re.search('signature|hmac|encrypted',k,re.I):raise ValueError('New signing field requires verification')
    check(z)
  elif isinstance(v,list):
   for z in v:check(z)
 check(d);return True

def round_to_math(exchanges,rid):
 decoded=[]
 for x in exchanges:
  if not validate_reply(x):raise ValueError('Non-success cannot enter math')
  decoded.append({'spinReq':loads(x['request_json'])[1],'data':loads(x['response_json'])[0]})
 if not decoded or decoded[0]['spinReq']['action']!='bet':raise ValueError('No opening bet')
 last=decoded[-1]
 m={'schema_version':1,'provider':'INOUT','game_code':CODE,'round_id':str(rid),'server_round_id':None,'round_id_source':'local capture identifier until official history is matched','currency':'USD','complete':last['data']['isFinished'],'spinReq':copy.deepcopy(decoded[0]['spinReq']),'data':copy.deepcopy(last['data']),'finishReq':copy.deepcopy(last['spinReq']),'substeps':copy.deepcopy(decoded[:-1])}
 w={'schema_version':1,'game_code':CODE,'round_id':str(rid),'exchanges':[{k:x[k] for k in ['request_json','response_json','request_sequence','sequence']} for x in exchanges]}
 out=math_round_to_wire(m,w)
 for a,b in zip(out,w['exchanges']):
  if a['request_json']!=b['request_json'] or a['response_json']!=b['response_json']:raise ValueError('Byte roundtrip failed')
 return m,w

def math_round_to_wire(m,w):
 if m['game_code']!=CODE or w['game_code']!=CODE or m['round_id']!=w['round_id'] or m['currency']!='USD':raise ValueError('Frozen identity changed')
 steps=copy.deepcopy(m['substeps'])+[{'spinReq':m['finishReq'],'data':m['data']}]
 if len(steps)!=len(w['exchanges']) or steps[0]['spinReq']!=m['spinReq']:raise ValueError('Step order/request changed')
 if m['complete']!=m['data']['isFinished']:raise ValueError('Terminal mismatch')
 out=[]
 for s,t in zip(steps,w['exchanges']):
  req=loads(t['request_json']);ack=loads(t['response_json'])
  if req[1]!=s['spinReq']:raise ValueError('Captured request fields are frozen')
  for key in ['betAmount','currency','difficulty']:
   if ack[0][key]!=s['data'][key]:raise ValueError('Captured result identity/bet changed: '+key)
  req[1]=s['spinReq'];ack[0]=s['data']
  encoded={'request_json':rewrite(t['request_json'],req),'response_json':rewrite(t['response_json'],ack)}
  if not validate_reply(encoded):raise ValueError('Edited payload is not a valid successful result')
  out.append(encoded)
 return out
