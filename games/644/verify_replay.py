"""Real local HTTP crypto, complete captured requests, two cycles and isolated math edits."""
import copy,hashlib,json,os,shutil,socket,struct,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import x25519,ed25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
sys.path.insert(0,str(ROOT/'routex'));import fg5
from math_adapter import math_to_wire
import protocol_adapter as protocol
ROWS=json.loads((HERE/'replay_samples.json').read_text());keys=json.loads((ROOT/'routex/mockkeys.json').read_text())
signer=ed25519.Ed25519PublicKey.from_public_bytes(bytes.fromhex(keys['ed25519_pub']));server_pub=x25519.X25519PublicKey.from_public_bytes(bytes.fromhex(keys['x25519_pub']))
def stripped(raw):return b''.join(part for n,w,v,part in protocol.records(raw) if n!=20)
def round_id(raw):return next(v for n,w,v,part in protocol.records(raw) if n==20)
class Client:
 def __init__(self,base):
  private=x25519.X25519PrivateKey.generate();self.pub=private.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw);self.shared=private.exchange(server_pub);self.base=base
 def request(self,typ,action=b''):
  body=fg5.field_varint(1,typ)+fg5.field_bytes(2,action)+fg5.field_bytes(3,bytes(20))+fg5.field_bytes(4,self.pub)
  request=urllib.request.Request(self.base+'/gme/req',data=body,headers={'Content-Type':'application/x-protobuf'})
  with urllib.request.urlopen(request,timeout=10) as response:encrypted=response.read()
  signer.verify(encrypted[:64],encrypted[64:]);envelope=fg5.parse_fields(AESGCM(self.shared).decrypt(encrypted[64:76],encrypted[76:],b''))
  assert envelope.get(3,0)==typ
  return envelope.get(7,0),envelope.get(5,b'')
def run(source):
 (HERE/'replay').mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='jili644-replay-') as directory:
  temporary=Path(directory);math=temporary/'math';shutil.copytree(HERE/'math',math)
  with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
  base='http://127.0.0.1:'+str(port);log=(HERE/'replay'/('verify-'+source+'.log')).open('w')
  env=dict(os.environ,REPLAY_PORT=str(port),REPLAY_SOURCE=source,MATH_DIR=str(math),REPLAY_RUNTIME_DIR=str(temporary/'runtime'))
  proc=subprocess.Popen([sys.executable,'-B','-u',str(HERE/'replay_server.py')],env=env,stdout=log,stderr=log)
  try:
   for _ in range(100):
    if proc.poll() is not None:raise RuntimeError('Replay startup failed: '+source)
    try:
     with urllib.request.urlopen(base+'/__replay_status',timeout=.5) as response:json.load(response)
     break
    except OSError:time.sleep(.1)
   else:raise RuntimeError('Replay startup timeout')
   with urllib.request.urlopen(urllib.request.Request(base+'/sso-login.api',data=b'{}')) as response:
    sso=json.load(response);assert sso['token']=='0'*40 and sso['profile']['account']=='local-replay-644'
   from crypto_compat import patch
   original=(HERE/'analysis/replay-refresh-21c8e/transport-original.wasm').read_bytes()
   with urllib.request.urlopen(urllib.request.Request(base+'/__replay_crypto.wasm',data=original))as response:assert response.read()==patch(original)[0]
   client=Client(base);inits={r['action_hex']:r for r in ROWS if r['type']==1}
   for action,init in inits.items():assert client.request(1,bytes.fromhex(action))==(init['ret'],bytes.fromhex(init['raw_hex']))
   latest=[r for r in ROWS if r['type']==1][-1];assert client.request(1,b'\x0a\x00')==(latest['ret'],bytes.fromhex(latest['raw_hex']))
   groups={}
   for row in sorted([r for r in ROWS if r['type']==0 and r['ret']==0],key=lambda r:int(r['round_id'])):
    raw=bytes.fromhex(row['raw_hex']) if source=='wire' else math_to_wire(json.loads((math/(row['round_id']+'.json')).read_text()))
    groups.setdefault(row['action_hex'],[]).append((row['round_id'],raw))
   count=0;last=0
   for action,pool in groups.items():
    for _ in range(2):
     for rid,expected in pool:
      ret,actual=client.request(0,bytes.fromhex(action));assert ret==0
      current=round_id(actual);assert current>last and current%1000==644;last=current
      assert stripped(actual)==stripped(expected),'Payload changed beyond known round identity';count+=1
    isolated=Client(base);assert isolated.request(0,bytes.fromhex(action))==(0,pool[0][1]),'Client pool state leaked'
   assert client.request(0,fg5.enc_tag(1,1)+struct.pack('<d',99999.))==(400,b'')
   assert client.request(999)==(400,b'')
   hot_reload=False;invalid_math=False
   if source=='math':
    action,pool=next(iter(groups.items()));rid=pool[0][0];path=math/(rid+'.json');value=json.loads(path.read_text());original=copy.deepcopy(value)
    cell=value['data']['RoundQueue'][0]['PlateSymbol'][0]['Column'];cell[0]=cell[0]+1
    path.write_text(json.dumps(value));ret,actual=Client(base).request(0,bytes.fromhex(action));assert ret==0 and stripped(actual)==stripped(math_to_wire(value));hot_reload=True
    cell[0]='invalid-int32';path.write_text(json.dumps(value));assert Client(base).request(0,bytes.fromhex(action))==(400,b'');invalid_math=True
    path.write_text(json.dumps(original))
   report={'game_id':644,'source':source,'captured_rounds':sum(r['type']==0 and r['ret']==0 for r in ROWS),'exact_request_pools':len(groups),'encrypted_spin_responses':count,'two_cycles_each_pool':True,'original_payload_preserved_except_monotonic_round':True,'ed25519_and_aesgcm_verified':True,'client_isolation':True,'uncaptured_request_and_type_rejected':True,'synthetic_sso':True,'isolated_math_symbol_hot_reload':hot_reload,'invalid_math_rejected':invalid_math,'math_edit_scope':'temporary copy only; original working math untouched','wallet_balance_semantics_verified':False,'browser_visual_validation':False,'frontend_main':'21c8e'}
   (HERE/('replay_validation_'+source+'.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
  finally:
   if proc.poll() is None:proc.terminate()
   try:proc.wait(timeout=5)
   except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=3)
   log.close()
if __name__=='__main__':
 for source in ['wire','math']:run(source)
