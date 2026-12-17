"""644 local-only encrypted replay using its own full application payloads.

Wallet/balance metadata keeps captured bytes. No amount normalization is inferred.
"""
import copy,hashlib,json,os,socket,sys,threading,time
from pathlib import Path
from urllib.parse import urlsplit
from http.server import ThreadingHTTPServer
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
PORT=int(os.environ.get('REPLAY_PORT','8645'));SOURCE=os.environ.get('REPLAY_SOURCE','math')
STATIC=Path(os.environ.get('REPLAY_STATIC_ROOT',str(HERE/'static'))).resolve()
from replay_frontend import profile
FRONTEND=profile(STATIC)
RUNTIME=Path(os.environ.get('REPLAY_RUNTIME_DIR',str(HERE/'replay/runtime'))).resolve();RUNTIME.mkdir(parents=True,exist_ok=True)
os.environ.update(STATIC=str(STATIC),HOST='127.0.0.1',PORT=str(PORT),TLS='0',GAME_PATH='/gme/',CAPTURE='0',LIVE_DECODE='0',INJECT_BUNDLE='1',ASSET_FALLBACK='0',REPLAY=str(RUNTIME/'unused.jsonl'),RESPONSES=str(RUNTIME/'unused-responses.jsonl'),INIT_SEQ=str(RUNTIME/'unused-init.jsonl'),REPLAY_SPINS='',REPLAY_ROUNDS='',REPLAY_LOG='0',VERBOSE='0',HS_DELAY='0',SSO_DELAY='0',SHARED_HEX_PATH=str(RUNTIME/'mock_shared.hex'))
sys.path.insert(0,str(ROOT/'routex'));import server,fg5
from replay_pool import ReplayPool
import sdk_compat_current
SDK_FILES,SDK_REPORT=sdk_compat_current.prepare(STATIC)
(HERE/'sdk_validation.json').write_text(json.dumps(SDK_REPORT,indent=2)+'\n')
import protocol_adapter as wire
ROWS=json.loads((HERE/'replay_samples.json').read_text());POOL=ReplayPool(ROWS,SOURCE,os.environ.get('MATH_DIR'),os.environ.get('SELECT_ROUNDS',''))
server.SAMPLES={}
for row in ROWS:server.SAMPLES.setdefault(row['type'],bytes.fromhex(row['raw_hex']))
server.SHARED_ROOT=server.STATIC_ROOT;server.origin_fetch_and_cache=lambda path:None
server.WASM_SHIM=sdk_compat_current.helper(PORT)+(HERE/'replay_transport.js').read_text()+'\n'+(HERE/'replay_wasm.js').read_text()
server.SSO_JSON=copy.deepcopy(server.SSO_JSON);server.SSO_JSON.update(token='0'*40,country='Thailand',subDivision='',homeUrl='',clientApiParam={})
server.SSO_JSON['profile'].update(id='644',aid=644,siteId=0,account='local-replay-644',nickname='Replay644',newNickname='Replay644',coin=0,meta={'agentAccount':'local-replay-only'},platform='web',liveId='',liveSourceUrls={})
STATE={'game_id':644,'currency':'THB','source':SOURCE,'network':'local-only; upstream fallback disabled','wallet_model':'captured application bytes; balance polling semantics not normalized','spins':0,'unsupported':0,'missing':[],'errors':[],'transport_diagnostics':[],'recent_spins':[],'browser_validated':False,'frontend':FRONTEND}
clients={};lock=threading.Lock()

def monotonic_round(raw,last):
 records=list(wire.records(raw));ids=[v for n,w,v,encoded in records if n==20 and w==0]
 if len(ids)!=1:raise ValueError('644 round field missing or repeated')
 original=ids[0];rid=original
 if rid<=last:rid=(last//1000+1)*1000+644
 if rid%1000!=644:raise ValueError('644 round identity suffix mismatch')
 if rid==original:return raw,rid
 encoded=fg5.field_varint(20,rid)
 return b''.join(encoded if n==20 else part for n,w,v,part in records),rid

def pick(req):
 typ,action=req['seq'],req['action']
 with lock:
  client=clients.setdefault(bytes(req['client_pub']),{'indices':{},'last_round':0})
  if typ==0:
   try:
    pools=POOL.pools();key=action.hex();pool=pools.get(key)
    if not pool:STATE['unsupported']+=1;return typ,b'',400,'uncaptured-request'
    index=client['indices'].get(key,0);rid,raw=pool[index%len(pool)]
    raw,served=monotonic_round(raw,client['last_round']);client['indices'][key]=index+1;client['last_round']=served
    STATE['spins']+=1;STATE['recent_spins']=(STATE['recent_spins']+[{'source_round':rid,'served_round':str(served)}])[-20:]
    return typ,raw,0,'644-captured-application'
   except Exception as error:
    STATE['errors'].append(str(error));return typ,b'',400,'invalid-math-or-input'
  matches=[r for r in ROWS if r['type']==typ and r['action_hex']==action.hex()]
  if not matches:matches=[r for r in ROWS if r['type']==typ]
  if not matches:STATE['unsupported']+=1;return typ,b'',400,'unsupported-type'
  row=matches[-1];return typ,bytes.fromhex(row['raw_hex']),row['ret'],'captured-type'
server.pick_response=pick

class Handler(server.Handler):
 def setup(self):
  super().setup();self.connection.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
 def _send(self,code,body=b'',ctype='application/octet-stream',extra=None):
  path=urlsplit(self.path).path
  if code==404 and path not in STATE['missing']:STATE['missing'].append(path)
  if (ctype.startswith('text/') or 'javascript' in ctype or 'json' in ctype) and 'charset=' not in ctype:ctype+='; charset=utf-8'
  if 'text/html' in ctype:
   extra={**(extra or {}),'Content-Security-Policy':"default-src 'self' data: blob:; script-src 'self' 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval' blob:; style-src 'self' 'unsafe-inline'; connect-src 'self' ws://127.0.0.1:*; frame-src 'self'; worker-src 'self' blob:; img-src 'self' data: blob:; media-src 'self' data: blob:; font-src 'self' data:"}
  try:return super()._send(code,body,ctype,extra)
  except (BrokenPipeError,ConnectionResetError):return
 def do_GET(self):
  path=urlsplit(self.path).path
  if path.endswith('.wasm') and server.resolve_static(path) is None:return self._send(404,b'missing original wasm','text/plain')
  if path.lstrip('/') in SDK_FILES:return self._send(200,SDK_FILES[path.lstrip('/')],'application/javascript')
  if path=='/__replay_status':return self._send(200,json.dumps({**STATE,'rounds':len(POOL.rows),'request_pools':len({r['action_hex']for r in POOL.rows})}).encode(),'application/json')
  if path=='/':return self._send(302,b'','text/plain',{'Location':'/gme/'})
  if path=='/time/1/current':return self._send(200,json.dumps({'time':int(time.time()*1000),'timestamp':int(time.time()*1000)}).encode(),'application/json')
  return super().do_GET()
 def do_POST(self):
  path=urlsplit(self.path).path
  if path=='/__replay_crypto.wasm':
   from crypto_compat import patch
   try:
    data,proof=patch(self._read_body());(RUNTIME/'crypto_validation.json').write_text(json.dumps(proof,indent=2)+'\n');STATE['crypto']=proof;return self._send(200,data,'application/wasm')
   except ValueError as error:
    STATE['errors'].append(str(error));return self._send(400,b'unverified original transport','text/plain')
  if path=='/webservice/event/jscrambler':
   data=self._read_body();(RUNTIME/'sdk_diagnostic.jsonl').open('ab').write(data+b'\n');return self._send(200,b'{}','application/json')
  if path=='/__replay_diagnostic':
   data=json.loads(self._read_body())
   bucket='transport_diagnostics' if data.get('kind') in ('fetch','xhr') else 'errors'
   STATE[bucket]=(STATE[bucket]+[{k:data[k] for k in ('kind','value') if k in data}])[-200:]
   return self._send(200,b'{}','application/json')
  if path.endswith(('/req','/sso-login.api','/sso-login')) or path=='/__err__':return super().do_POST()
  if path.startswith(('/eventservice/','/tournamentservice/','/vipservice/','/favoriteservice/','/rankingservice/','/subagentservice/','/promotionservice/','/smartnotice/')):
   self._read_body();return self._send(200,b'','application/x-protobuf')
  self._read_body();return self._send(404,b'unsupported local endpoint','text/plain')

if __name__=='__main__':
 ThreadingHTTPServer.daemon_threads=True;ThreadingHTTPServer.request_queue_size=128
 print('644 local replay http://127.0.0.1:%d; source=%s; no upstream'%(PORT,SOURCE),flush=True)
 ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()
