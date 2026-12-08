"""Passive live exporter for this exact session; no login, browser or upstream calls."""
import argparse,hashlib,json,os,signal,sys,time
from datetime import datetime
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
sys.path.insert(0,str(ROOT/'routex'))
import decrypt_capture as dc,fg5
from math_adapter import wire_to_math,math_to_wire,request_to_math
from live_math_859 import export_spin

def run(session,manager):
    session=session.resolve()
    if session.parent!=HERE/'webcap':raise ValueError('Unexpected session directory')
    run=json.loads((session/'oneclick_run.json').read_text());deadline=run.get('hard_deadline_epoch',datetime.fromisoformat(run['started_at']).timestamp()+run['hard_timeout_seconds'])
    key=bytes.fromhex(json.loads((session/'key.json').read_text())['key'])
    initial=[json.loads(line) for line in (session/'exchanges.jsonl').read_bytes().splitlines(keepends=True) if line.endswith(b'\n')]
    pubs={fg5.parse_fields(bytes.fromhex(rec['req_body_hex'])).get(4,b'') for rec in initial};pubs.discard(b'')
    if len(pubs)!=1:raise ValueError('Mixed/missing client key identities')
    private=dc.find_priv(dc.load_grv_outputs(session/'grv.jsonl'),next(iter(pubs)))
    if private is None or dc.shared_key(private)!=key:raise ValueError('Independent session key proof failed')
    proof=json.loads((HERE/'analysis/codec_schema_validation.json').read_text())
    carrier=session/'static/fg5jp/assets/main/index.60c60.js'
    if hashlib.sha256(carrier.read_bytes()).hexdigest()!=proof['carrier_sha256']:raise ValueError('Current codec carrier mismatch')
    currency=None;rids=set();errors=0;verified=0;responses=0
    status={'provider_game_id':859,'session':session.name,'currency':None,'published_unique_rounds':0,'errors':0,'mode':'passive verified live math'}
    def save():
        status.update(published_unique_rounds=len(rids),errors=errors,verified_responses=responses,verified_success_responses=verified,round_ids=sorted(rids))
        temp=session/'live_math_status.json.tmp';temp.write_text(json.dumps(status,indent=2)+'\n');temp.replace(session/'live_math_status.json')
    def stop(signum,frame):raise KeyboardInterrupt
    for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGALRM]:signal.signal(sig,stop)
    signal.alarm(max(1,int(deadline-time.time())))
    try:
      with (session/'exchanges.jsonl').open() as stream:
       while time.time()<deadline and not (session/'stop').exists() and os.getppid()==manager:
        position=stream.tell();line=stream.readline()
        if not line or not line.endswith('\n'):
            stream.seek(position);time.sleep(.25);continue
        rec=json.loads(line)
        try:
            decoded=dc.decrypt_response(bytes.fromhex(rec['resp_body_hex']),key)
            if decoded['_sig_ok'] is not True:raise ValueError('Response signature invalid')
            responses+=1
            if decoded['type']==1 and decoded['ret']==0:
                core=fg5.parse_fields(bytes(decoded['raw'])).get(1,b'')
                current=fg5.parse_fields(core).get(2,b'') if isinstance(core,bytes) else b''
                if current==b'THB':currency='THB';status['currency']='THB'
                elif isinstance(current,bytes) and len(current)==3:raise ValueError('Signed init currency differs from THB')
            if decoded['type']!=0 or decoded['ret']!=0:save();continue
            verified+=1
            if currency!='THB':raise ValueError('Signed THB init required before math')
            req=fg5.parse_fields(bytes.fromhex(rec['req_body_hex'])).get(2,b'')
            decoded['idx']=rec['seq']
            result=export_spin(decoded,HERE,session,wire_to_math,math_to_wire,provenance={'currency':'THB','brand':'jili','session':session.name,'codec_carrier_sha256':proof['carrier_sha256']},input_math=request_to_math(req))
            if not result or not result.get('ok'):errors+=1
            else:rids.add(result['round_id']);print('859 math OK round='+result['round_id'],flush=True)
        except Exception as error:
            errors+=1
            with (session/'live_math_errors.jsonl').open('a') as f:f.write(json.dumps({'seq':rec.get('seq'),'error':type(error).__name__+': '+str(error)})+'\n')
        save()
    except KeyboardInterrupt:pass
    finally:
        status['stopped_at']=datetime.now().astimezone().isoformat();save();signal.alarm(0)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--session',required=True,type=Path);ap.add_argument('--manager-pid',required=True,type=int);args=ap.parse_args();run(args.session,args.manager_pid)
