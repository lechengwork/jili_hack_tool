"""Export signed application payloads only, after independent per-session key proof."""
import hashlib,json,os,sys,tempfile
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
sys.path.insert(0,str(ROOT/'routex'))
import decrypt_capture as dc,fg5
from math_adapter import wire_to_math,math_to_wire,request_to_math
from capture_codec import configure_codec
import protocol_adapter as wire

def publish(path,value):
 data=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()
 if path.exists():
  if path.read_bytes()!=data:raise FileExistsError('Existing generated replay source differs; preserved: '+str(path))
  return
 temporary=None
 try:
  with tempfile.NamedTemporaryFile(dir=path.parent,prefix='.'+path.name,delete=False) as f:
   temporary=Path(f.name);f.write(data);f.flush();os.fsync(f.fileno())
  os.link(temporary,path)
 finally:
  if temporary:temporary.unlink(missing_ok=True)

def build():
 rows=[];sessions=[];seen=set();proof=json.loads((HERE/'analysis/codec_schema_validation.json').read_text())
 summary=json.loads((HERE/'capture_validation_summary_20261204.json').read_text())
 entries={x['session']:x for x in summary['sessions']}
 for path in (HERE/'webcap').glob('*/validation.json'):
  report=json.loads(path.read_text())
  if report.get('provider_game_id')==644 and report.get('currency')=='THB' and not report.get('errors') and not report.get('conflicts') and report.get('successful_unique_rounds',0)>0:entries[report['session']]=report
 summary['sessions']=list(entries.values());summary['successful_unique_rounds']=sum(x['successful_unique_rounds']for x in entries.values())
 for entry in sorted(summary['sessions'],key=lambda r:r['session']):
  session=HERE/'webcap'/entry['session'];source=json.loads((session/'source.json').read_text())
  if source.get('actual_currency')!='THB' or source.get('provider_game_id')!=644:raise ValueError('Wrong signed source identity')
  if not json.loads((session/'run_receipt.json').read_text()).get('stopped_at'):raise ValueError('Capture must be closed')
  codec_proof=configure_codec(session)
  capture=(session/'exchanges.jsonl').read_bytes();records=[json.loads(line) for line in capture.splitlines(keepends=True) if line.endswith(b'\n') and line.strip()]
  pubs={fg5.parse_fields(bytes.fromhex(r['req_body_hex'])).get(4,b'') for r in records};pubs.discard(b'')
  if len(pubs)!=1:raise ValueError('Mixed or missing client public keys')
  private=dc.find_priv(dc.load_grv_outputs(session/'grv.jsonl'),next(iter(pubs)))
  if private is None:raise ValueError('Independent private-key proof failed')
  key=dc.shared_key(private)
  if (session/'key.json').exists() and bytes.fromhex(json.loads((session/'key.json').read_text())['key'])!=key:raise ValueError('Stored key disagrees with independent proof')
  launch=json.loads((session/'launch.local.json').read_text());secrets=[key,key.hex().encode(),private,private.hex().encode()]
  # Check transport authentication tokens without publishing their values.
  for record in records:
   auth=fg5.parse_fields(bytes.fromhex(record['req_body_hex'])).get(3,b'')
   if isinstance(auth,bytes) and len(auth)>=8:secrets.extend([auth,auth.hex().encode()])
  query=parse_qs(urlsplit(launch['game_url']).query)
  secrets.extend(v.encode() for k,values in query.items() if k.lower() in ('ssokey','token','sessionkey') for v in values if len(v)>=8)
  currency=None;count=0
  for rec in sorted(records,key=lambda r:r['seq']):
   decoded=dc.decrypt_response(bytes.fromhex(rec['resp_body_hex']),key)
   if decoded.get('_sig_ok') is not True:raise ValueError('Response signature invalid')
   action=fg5.parse_fields(bytes.fromhex(rec['req_body_hex'])).get(2,b'');raw=bytes(decoded['raw'])
   if decoded['type']==1 and decoded['ret']==0:
    core=fg5.parse_fields(raw).get(1,b'');currency=fg5.parse_fields(core).get(2,b'')
   row={'type':decoded['type'],'ret':decoded['ret'],'action_hex':action.hex(),'raw_hex':raw.hex()}
   if decoded['type']==0:
    if decoded['ret']!=0:continue
    if currency!=b'THB':raise ValueError('Signed THB initialization required')
    value=wire_to_math(raw);request=request_to_math(action)
    if math_to_wire(value)!=raw or wire.encode_message(request,'SpinRequest')!=action:raise ValueError('Complete request/application roundtrip failed')
    rid=value['roundIndexV2']
    if rid in seen:raise ValueError('Duplicate round ID')
    seen.add(rid);row['round_id']=rid;count+=1
   if any(secret in raw or secret in action for secret in secrets):raise ValueError('Credential bytes found in application snapshot')
   rows.append(row)
  if count!=entry['successful_unique_rounds']:raise ValueError('Session count differs from formal validation')
  sessions.append({'session':session.name,'capture_sha256':hashlib.sha256(capture).hexdigest(),'rounds':count,'all_signatures_valid':True,'independent_key_rederivation':True})
 math_ids={p.stem for p in (HERE/'math').glob('*.json') if p.stem.isdigit()}
 if seen!=math_ids or len(seen)!=summary['successful_unique_rounds']:raise ValueError('Published math and verified capture sets differ')
 report={'game_id':644,'currency':'THB','successful_rounds':len(seen),'responses':len(rows),'sessions':sessions,'full_request_application_roundtrip':True,'transport_credentials_exported':False,'browser_replay_validated':False}
 # Generated public snapshots may advance after the original session evidence is reverified.
 for name,value in [('replay_samples.json',rows),('replay_sources.json',report)]:
  target=HERE/name;temporary=target.with_suffix('.tmp');temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');temporary.replace(target)
 print(json.dumps(report))
if __name__=='__main__':build()
