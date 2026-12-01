"""Lossless MegaBlock Socket.IO application JSON <-> clean per-round math.

Engineering templates contain no login frames. All unknown game fields remain visible.
"""
import copy,json,re
D=json.JSONDecoder()
def loads(raw):
    def obj(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('Duplicate JSON key cannot be represented losslessly')
            d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=obj)
def same(a,b):
    if type(a) is not type(b):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b
def rewrite(raw,value):
    """Preserve every unchanged lexical token, separator, number and unknown field."""
    loads(raw)
    def ws(i):
        while i<len(raw) and raw[i].isspace():i+=1
        return i
    def scan(i,v):
        start=i;i=ws(i);original,end=D.raw_decode(raw,i)
        if same(original,v):return raw[start:end],end
        if isinstance(original,dict) and isinstance(v,dict):
            if original.keys()!=v.keys():raise ValueError('Do not add or remove game payload keys')
            pos=i+1;parts=[raw[start:pos]]
            while True:
                keypos=ws(pos)
                if raw[keypos]=='}':parts.append(raw[pos:keypos+1]);return ''.join(parts),keypos+1
                key,keyend=D.raw_decode(raw,keypos);colon=ws(keyend)
                assert raw[colon]==':'
                valstart=colon+1;parts.append(raw[pos:valstart]);changed,valend=scan(valstart,v[key]);parts.append(changed)
                pos=valend;sep=ws(pos)
                if raw[sep]==',':parts.append(raw[pos:sep+1]);pos=sep+1
                else:parts.append(raw[pos:sep+1]);return ''.join(parts),sep+1
        if isinstance(original,list) and isinstance(v,list) and len(original)==len(v):
            pos=i+1;parts=[raw[start:pos]]
            for n,item in enumerate(v):
                changed,valend=scan(pos,item);parts.append(changed);sep=ws(valend)
                parts.append(raw[valend:sep+1]);pos=sep+1
            if not v:
                sep=ws(pos);parts.append(raw[pos:sep+1]);pos=sep+1
            return ''.join(parts),pos
        return raw[start:i]+json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False),end
    out,end=scan(0,value);out+=raw[end:]
    if not same(loads(out),value):raise ValueError('Lossless encoder semantic mismatch')
    return out

def validate_reply(exchange):
    req=loads(exchange['request_json']);ack=loads(exchange['response_json'])
    if not isinstance(req,list) or len(req)!=2 or req[0]!='gameService':raise ValueError('Not a gameService request')
    action=req[1].get('action')
    if action not in ('play','step','payout'):return False
    if not isinstance(ack,list) or len(ack)!=1 or not isinstance(ack[0],dict):raise ValueError('Unexpected game ACK shape')
    data=ack[0]
    if data.get('error') is not None:return False
    if data.get('status') not in ('in-game','win','lose'):raise ValueError('Unknown result status; retain raw and extend schema')
    for field in ['bet','isFinished','coeff','winAmount','difficulty']:
        if field not in data:raise ValueError('Missing '+field)
    if data['bet'].get('currency')!='USD':raise ValueError('Currency mismatch')
    if not isinstance(data['winAmount'],str):raise ValueError('Unexpected winAmount representation')
    # This observed protocol is JSON over TLS; no application signature/encryption field.
    for k in data:
        if re.search('signature|hmac|encrypted',k,re.I):raise ValueError('New signing field requires verification')
    return True

def round_to_math(exchanges,round_id):
    if not exchanges:raise ValueError('Empty round')
    decoded=[]
    for x in exchanges:
        if not validate_reply(x):raise ValueError('Non-success cannot enter math')
        req=loads(x['request_json']);ack=loads(x['response_json'])
        decoded.append({'spinReq':req[1],'data':ack[0]})
    if decoded[0]['spinReq']['action']!='play':raise ValueError('Round must begin with play')
    last=decoded[-1]
    result={'schema_version':1,'provider':'INOUT','game_code':'megablock','round_id':str(round_id),'round_id_source':'local capture session and successful play ordinal; server does not return id in game ACK','server_round_id':None,'currency':'USD','complete':last['data']['isFinished'],'spinReq':copy.deepcopy(decoded[0]['spinReq']),'data':copy.deepcopy(last['data']),'finishReq':copy.deepcopy(last['spinReq']),'substeps':copy.deepcopy(decoded[:-1])}
    wire={'schema_version':1,'round_id':str(round_id),'exchanges':[{'request_json':x['request_json'],'response_json':x['response_json'],'request_sequence':x['request_sequence'],'sequence':x['sequence']} for x in exchanges]}
    encoded=math_round_to_wire(result,wire)
    for x,y in zip(wire['exchanges'],encoded):
        if x['request_json']!=y['request_json'] or x['response_json']!=y['response_json']:raise ValueError('Byte round-trip failed')
    return result,wire

def math_round_to_wire(math,wire):
    if math['round_id']!=wire['round_id'] or math['currency']!='USD' or math['game_code']!='megablock':raise ValueError('Frozen identity/currency changed')
    steps=copy.deepcopy(math['substeps'])+[{'spinReq':math['finishReq'],'data':math['data']}]
    if len(steps)!=len(wire['exchanges']):raise ValueError('Step order/length changed')
    if steps[0]['spinReq']!=math['spinReq']:raise ValueError('Opening request differs from spinReq')
    if bool(math['data']['isFinished'])!=math['complete']:raise ValueError('Terminal status mismatch')
    out=[]
    for s,t in zip(steps,wire['exchanges']):
        req=loads(t['request_json']);ack=loads(t['response_json'])
        req[1]=s['spinReq'];ack[0]=s['data']
        out.append({'request_json':rewrite(t['request_json'],req),'response_json':rewrite(t['response_json'],ack)})
    return out
