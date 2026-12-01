"""Export every confirmed game ACK immediately; finish only revalidates."""
import json,hashlib,os,tempfile
from decimal import Decimal
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from math_adapter import loads,validate_reply,round_to_math
ROOT=Path(__file__).resolve().parent

def atomic(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix='.'+path.name+'.',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)
def dump(d):return (json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def export_session(session):
    session=Path(session);groups=[];current=None;rejected=[];errors=[]
    for line in (session/'application.private.jsonl').read_text().splitlines():
        x=loads(line);req=loads(x['request_json']);action=req[1].get('action')
        if action not in ['bet','step','withdraw']:continue
        try:
            if not validate_reply(x):rejected.append(x['sequence']);continue
            if action=='bet':
                if current and not loads(current[-1]['response_json'])[0]['isFinished']:raise ValueError('New play while previous round incomplete')
                current=[];groups.append(current)
            if current is None:raise ValueError('Substep without play')
            current.append(x)
        except Exception as e:errors.append({'sequence':x['sequence'],'error':str(e)})
    history=[]
    hp=session/'history.private.json'
    if hp.exists():
        h=loads(hp.read_text())['response']
        history=sorted(h[0],key=lambda x:x['createdAt'])
        frames=[loads(x) for x in (session/'exchanges.private.jsonl').read_text().splitlines()]
        times={x['seq']:x['time_ns']/1e9 for x in frames}
        from datetime import datetime
        matched=[]
        for group in groups:
            first=group[0];last=loads(group[-1]['response_json'])[0]
            candidates=[h for h in history if times[first['request_sequence']] <= datetime.fromisoformat(h['createdAt'].replace('Z','+00:00')).timestamp() <= times[first['sequence']] and h['currency']=='USD' and Decimal(str(h['win']))==Decimal(last['winAmount'])]
            if len(candidates)>1:raise ValueError('History mapping is ambiguous')
            matched.append(candidates[0] if candidates else None)
        history=matched
    counts={'rounds':0,'complete':0,'conflicts':[],'rejected_sequences':rejected,'errors':errors,'roundtrip_exchanges':0}
    for i,g in enumerate(groups,1):
        local_id=session.name+'-'+str(i).zfill(4)
        known=history[i-1] if history else None
        rid=known['id'] if known else local_id
        try:
            math,wire=round_to_math(g,rid)
            if known:
                h=known;last=math['data'];first=math['spinReq']['payload']
                if Decimal(str(h['betAmount']))!=Decimal(str(first['betAmount'])) or Decimal(str(h['win']))!=Decimal(last['winAmount']) or h['currency']!=math['currency']:raise ValueError('History/round amount or currency mismatch')
                # Acknowledgements are serial; history must be complete and chronological.
                frames=[loads(x) for x in (session/'exchanges.private.jsonl').read_text().splitlines()]
                times={x['seq']:x['time_ns']/1e9 for x in frames}
                from datetime import datetime
                created=datetime.fromisoformat(h['createdAt'].replace('Z','+00:00')).timestamp()
                if not times[g[0]['request_sequence']] <= created <= times[g[0]['sequence']]:raise ValueError('History timestamp outside captured round')
                fairness=h.get('fairness',{})
                if hashlib.sha512(fairness['serverSeed'].encode()).hexdigest()!=fairness['hashedServerSeed']:raise ValueError('Server seed hash mismatch')
                math.update(server_round_id=rid,round_id_source='Official get-my-bets-history id; chronological, timestamp, bet, currency and win matched',capture_round_id=local_id,fairness=fairness,history={'createdAt':h['createdAt'],'betAmount':h['betAmount'],'win':h['win'],'withdrawCoeff':h['withdrawCoeff'],'gameMeta':h.get('gameMeta',{})})
            raw=dump(math);old=session/'math_original'/f'{rid}.json';target=ROOT/'math'/f'{rid}.json'
            original=old.read_bytes() if old.exists() else None
            conflict=target.exists() and target.read_bytes() not in (original,raw)
            # Original always lives in this private session; never overwrite edited math.
            atomic(old,raw);atomic(session/'wire_original'/f'{rid}.json',dump(wire))
            if conflict:counts['conflicts'].append(rid)
            else:
                atomic(ROOT/'wire'/f'{rid}.json',dump(wire));atomic(target,raw)
                if known:
                    local=ROOT/'math'/f'{local_id}.json';baseline=session/'math_original'/f'{local_id}.json'
                    if local.exists():
                        if baseline.exists() and local.read_bytes()==baseline.read_bytes():
                            local.unlink();wt=ROOT/'wire'/f'{local_id}.json'
                            if wt.exists():wt.unlink()
                        else:counts['conflicts'].append(local_id)
            counts['rounds']+=1;counts['complete']+=int(math['complete']);counts['roundtrip_exchanges']+=len(g)
        except Exception as e:counts['errors'].append({'round_id':rid,'error':str(e)})
    atomic(session/'export_validation.json',dump(counts))
    return counts
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('session',type=Path);a=p.parse_args();print(export_session(a.session))
