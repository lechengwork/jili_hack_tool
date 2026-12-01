"""SPRIBE Mines numeric JSON <-> exact typed SFS extension frames."""
import copy,math
import sfs_codec as codec

def params(node):return node['value']['p']['value']['p']
def plain_params(node):return codec.plain(params(node))
def apply(node,value):
 n=copy.deepcopy(node);t=n['type']
 if t==18:
  if not isinstance(value,dict) or set(value)!=set(n['value']):raise ValueError('SFS object keys changed; unknown fields must be retained')
  n['value']={k:apply(v,value[k]) for k,v in n['value'].items()}
 elif t==17:
  if not isinstance(value,list) or len(value)!=len(n['value']):raise ValueError('SFS array shape changed')
  n['value']=[apply(v,x) for v,x in zip(n['value'],value)]
 else:
  if t in (2,3,4,5,6,7):
   if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):raise ValueError('Invalid numeric field')
   if t in (2,3,4,5) and int(value)!=value:raise ValueError('Integer field must remain integer')
  elif t==1 and not isinstance(value,bool):raise ValueError('Boolean field changed type')
  elif t in (8,20) and not isinstance(value,str):raise ValueError('String field changed type')
  elif t==0 and value is not None:raise ValueError('Null field changed type')
  elif t in range(9,17):
   if not isinstance(value,list):raise ValueError('Typed array changed type')
  n['value']=value
 return n

def encode_pair(pair,request,response):
 result=[]
 for side,value in [('send',request),('recv',response)]:
  frame=copy.deepcopy(pair[side]['typed']);frame['value']['p']['value']['p']=apply(params(frame),value)
  result.append(codec.encode_frame(frame,pair[side]['template']))
 return tuple(result)

def encode_round(doc,wire):
 if doc['schema_version']!=1 or doc['capture_round_id']!=wire['capture_round_id']:raise ValueError('Round identity mismatch')
 if doc['spinReq']['bet']<=0 or doc['spinReq']['minesAmount'] not in range(1,25):raise ValueError('Invalid bet/mines amount')
 if len(doc['steps'])!=len(wire['steps']):raise ValueError('Step count changed')
 out=[encode_pair(wire['bet'],doc['spinReq'],doc['data'])]
 for step,template in zip(doc['steps'],wire['steps']):
  if step['command']!=template['command']:raise ValueError('Command sequence changed')
  out.append(encode_pair(template,step['spinReq'],step['data']))
 return out
