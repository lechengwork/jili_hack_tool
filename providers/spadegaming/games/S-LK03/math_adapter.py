"""S-LK03 numeric gameplay JSON <-> lossless sanitized application plaintext."""
import copy,json,math,sys
import jsonschema
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from lossless_json import loads,rewrite
ROOT=Path(__file__).resolve().parent
SCHEMA=jsonschema.Draft7Validator(json.loads((ROOT/'math/schema.json').read_text()))

def parse(plain):
 command,body=plain.split('.',1);return int(command),loads(body)
def round_to_math(request_plain,response_plain,currency,capture_session):
 command,request=parse(request_plain);other,result=parse(response_plain)
 if command not in (604,606) or command!=other or result.get('code')!=0:raise ValueError('Not a successful observed gameplay pair')
 if request.get('serialNo')!=result.get('serialNo'):raise ValueError('Unpaired serialNo')
 return {'schema_version':1,'provider':'SpadeGaming','game_code':'S-LK03','round_id':str(result['tnum']),'round_id_source':'server tnum of paired gameplay response','capture_session':capture_session,'currency':currency,'command':command,'complete':True,'spinReq':request,'data':result}
def validate_tree(value,path='data'):
 if isinstance(value,dict):
  for k,v in value.items():
   if k in ('syb','rs') and not path.endswith(('lps[]','lpm[]')) and (not isinstance(v,list) or len(v)!=48 or any(isinstance(x,bool) or not isinstance(x,int) or x<0 for x in v)):raise ValueError('Observed grid must retain 48 integer slots: '+path+'.'+k)
   if k in ('tw','wn','etw','ssb') and (isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0):raise ValueError('Invalid money: '+path+'.'+k)
   validate_tree(v,path+'.'+k)
 elif isinstance(value,list):
  for v in value:validate_tree(v,path+'[]')
 elif isinstance(value,float) and not math.isfinite(value):raise ValueError('Nonfinite numeric field')
def math_round_to_wire(doc,wire):
 command,req=parse(wire['request_plain']);other,original=parse(wire['response_plain'])
 if doc.get('schema_version')!=1 or doc.get('provider')!='SpadeGaming' or doc.get('game_code')!='S-LK03':raise ValueError('Wrong game/schema')
 if not doc.get('complete') or doc.get('command')!=command or command!=other:raise ValueError('Wrong command/completion')
 if doc.get('round_id')!=str(original['tnum']) or doc.get('currency')!=wire['currency']:raise ValueError('Round/currency changed')
 if doc['spinReq']!=req:raise ValueError('Captured request is immutable')
 if doc['data'].get('tnum')!=original['tnum'] or doc['data'].get('serialNo')!=original['serialNo'] or doc['data'].get('code')!=0:raise ValueError('Response identity/status changed')
 try:SCHEMA.validate(doc)
 except jsonschema.ValidationError as e:raise ValueError('Math shape/type invalid: '+e.message) from e
 validate_tree(doc['data'])
 request_raw=wire['request_plain'].split('.',1)[1];response_raw=wire['response_plain'].split('.',1)[1]
 return str(command)+'.'+rewrite(request_raw,doc['spinReq']),str(command)+'.'+rewrite(response_raw,doc['data'])
def payout(doc):
 # Captured BUY_FEATURE packages all free spins in srs. Cascade lnw totals are already included.
 from decimal import Decimal
 d=doc['data'];return Decimal(str(d['tw']))+sum((Decimal(str(x['tw'])) for x in d.get('srs',[])),Decimal(0))
