"""Reverify a frozen/current 644 session; live math is produced before this step."""
import argparse,hashlib,json,sys
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
sys.path.insert(0,str(ROOT/'routex'))
import decrypt_capture as dc,fg5
from math_adapter import wire_to_math,math_to_wire,request_to_math
from live_math_644 import export_spin

def scan(session):
    session=session.resolve()
    if session.parent!=HERE/'webcap':raise ValueError('Unexpected session directory')
    source=json.loads((session/'source.json').read_text())
    from capture_codec import configure_codec
    proof=configure_codec(session)
    lines=(session/'exchanges.jsonl').read_bytes().splitlines(keepends=True)
    complete=[json.loads(line) for line in lines if line.endswith(b'\n')]
    pubs={fg5.parse_fields(bytes.fromhex(r['req_body_hex'])).get(4,b'') for r in complete}
    pubs.discard(b'')
    if len(pubs)!=1:raise ValueError('Mixed/missing client key identities; separate sessions required')
    private=dc.find_priv(dc.load_grv_outputs(session/'grv.jsonl'),next(iter(pubs)))
    if private is None:raise ValueError('Independent session key rederivation failed')
    key=dc.shared_key(private)
    # Historical game-specific collectors kept the key only in memory. A
    # missing sidecar is recoverable from this session's own captured GRV.
    if (session/'key.json').exists() and bytes.fromhex(json.loads((session/'key.json').read_text())['key'])!=key:
        raise ValueError('Saved session key differs from independent rederivation')
    currency=None;types=Counter();rounds={};errors=[];published=set();conflicts=[]
    for rec in complete:
      try:
        decoded=dc.decrypt_response(bytes.fromhex(rec['resp_body_hex']),key)
        if decoded['_sig_ok'] is not True:raise ValueError('Signature invalid')
        types[decoded['type']]+=1
        if decoded['type']==1 and decoded['ret']==0:
            core=fg5.parse_fields(bytes(decoded['raw'])).get(1,b'')
            current=fg5.parse_fields(core).get(2,b'') if isinstance(core,bytes) else b''
            if current==b'THB':currency='THB'
        if decoded['type']!=0 or decoded['ret']!=0:continue
        if currency!='THB':raise ValueError('Signed THB init required')
        payload=bytes(decoded['raw']);value=wire_to_math(payload)
        if math_to_wire(value)!=payload:raise ValueError('Full application byte roundtrip failed')
        request=fg5.parse_fields(bytes.fromhex(rec['req_body_hex'])).get(2,b'');input_math=request_to_math(request)
        rid=value['roundIndexV2'];decoded['idx']=rec.get('seq')
        result=export_spin(decoded,HERE,session,wire_to_math,math_to_wire,provenance={'currency':'THB','brand':'jili','session':session.name,'codec_carrier_sha256':proof['carrier_sha256']},input_math=input_math)
        if result and result.get('ok'):published.add(rid)
        else:conflicts.append({'round_id':rid,'error':result.get('error') if result else 'no export'})
        bonus={}
        rounds[rid]={'round_id':rid,'request_sha256':hashlib.sha256(request).hexdigest(),'response_payload_sha256':hashlib.sha256(payload).hexdigest(),'response_payload_bytes':len(payload),'native_RoundQueue_count':len(value['data'].get('RoundQueue',[])),'native_AwardTypeFlag_values':sorted({x.get('AwardTypeFlag',0) for x in value['data'].get('RoundQueue',[])}),'request_unknown_field_numbers':[x['field'] for x in input_math.get('_unknown_fields',[])],'response_unknown_field_numbers':[x['field'] for x in value.get('_unknown_fields',[])]}
      except Exception as e:errors.append({'seq':rec.get('seq'),'error':type(e).__name__+': '+str(e)})
    report={'provider_game_id':644,'currency':currency,'session':session.name,'responses_reverified':sum(types.values()),'response_types':dict(types),'independent_key_rederivation':True,'successful_unique_rounds':len(rounds),'published_unique_rounds':len(published),'errors':errors,'conflicts':conflicts,'rounds':list(rounds.values()),'incomplete_final_line':bool(lines and not lines[-1].endswith(b'\n')),'original_SpinAck_codec_verified':True,'full_request_and_application_roundtrip':not errors,'sdk_metadata_semantics':'neutral; unknown field wire representations retained read-only','complete_asset_audit':False,'replay_browser_validation':False,'windows_validation':False}
    (session/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
    (HERE/('capture_validation_'+session.name+'.json')).write_text(json.dumps(report,indent=2)+'\n')
    (HERE/('capture_validation_'+session.name[:8]+'.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='rounds'},ensure_ascii=False))
    if errors or conflicts:return 1
    return 0
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--session',type=Path);args=ap.parse_args();session=args.session or Path((HERE/'current_session.txt').read_text().strip());sys.exit(scan(session))
