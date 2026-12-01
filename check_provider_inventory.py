#!/usr/bin/env python3
"""Check archived provider deliveries using local data and loopback replay only."""
import argparse,asyncio,base64,copy,hashlib,json,subprocess,sys,tempfile,unittest
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def worker(brand,code):
 provider=ROOT/'providers'/brand;game=provider/'games'/code
 sys.path.insert(0,str(provider));sys.path.insert(0,str(game))
 paths=sorted(p for p in (game/'math').glob('*.json') if p.name!='schema.json')
 docs=[json.loads(p.read_text()) for p in paths]
 entry=next(g for g in json.loads((ROOT/'provider_inventory.json').read_text())['games'] if g['provider']==brand and g['game_code']==code)
 assert len(docs)==entry['rounds'] and all(d.get('complete',brand=='pp') for d in docs)
 for p in paths:assert (game/'wire'/p.name).is_file()
 for name in ('INTERFACE.md','FIELD_GUIDE.md'):assert (game/'math'/name).stat().st_size
 assert (game/'analysis/field_audit.json').is_file()
 assert not any(p.name=='sessions' for p in provider.rglob('*'))
 result={'provider':brand,'game_code':code,'complete_rounds':len(paths),'wire_rounds':len(paths)}
 if brand=='pp':
  import replay,test_replay
  suite=unittest.TestSuite(test_replay.ReplayTests(n) for n in ('test_20_round_cycle_balance_collect_and_client_isolation','test_hot_reload_mutation_unknown_fields_and_rejection','test_http_cookie_transport_and_no_upstream'))
  checked=unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(suite);assert checked.wasSuccessful()
  count=0
  for p,d in zip(paths,docs):
   template=json.loads((game/'wire'/p.name).read_text());payloads=list(replay.adapter.from_math(d,template))
   if 'settlement' in d:payloads.extend(replay.adapter.settlement_from_math(d,template))
   for raw in payloads:
    value,wire=replay.adapter.parse_wire(raw);assert replay.adapter.encode_wire(value,wire)==raw;count+=1
  manifest=json.loads((game/'static/manifest.json').read_text())
  for value in manifest.values():
   candidates=list((game/'static/objects').glob(value['sha256']+'*'));assert len(candidates)==1
   assert hashlib.sha256(candidates[0].read_bytes()).hexdigest()==value['sha256']
  result.update(byte_roundtrip_payloads=count,modified_math_hot_reload=True,math_and_wire_two_cycles=True,archived_static_hashes=len(manifest),loopback_http=True,passed=True)
  print(json.dumps(result));return
 if brand=='spadegaming':
  import test_replay
  suite=unittest.defaultTestLoader.loadTestsFromTestCase(test_replay.Tests);checked=unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(suite);assert checked.wasSuccessful()
  assets=json.loads((game/'analysis/asset_dependency_validation.json').read_text());assert not assets['missing']
  result.update(byte_roundtrip_pairs=len(paths),modified_math_hot_reload=True,math_and_wire_each_currency_two_cycles=True,archived_static_http_files=assets['required_files'],loopback_encrypted_websocket=True,edited_math_overwrite_prevented=True,passed=True)
  print(json.dumps(result));return
 if brand=='inout':
  import verify_replay as v,jsonschema
  for d in docs:jsonschema.validate(d,json.loads((game/'math/schema.json').read_text()))
  result['byte_roundtrip_exchanges'],result['native_json_payloads']=v.test_adapter(paths)
  async def run():
   result['math_loopback_actions']=await v.network_test('math',paths)
   result['wire_loopback_actions']=await v.network_test('wire',paths)
   win=next(p for p in paths if json.loads(p.read_text())['data'].get('isWin') is True and len(json.loads(p.read_text())['substeps'])==2)
   result['modified_math_hot_reload']=await v.hot_reload_test(win)
   # Check archived static bytes through the relocated original HTTP handler.
   from aiohttp import web,ClientSession
   app=v.create_app(0);runner=web.AppRunner(app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();port=site._server.sockets[0].getsockname()[1];count=0
   try:
    async with ClientSession() as client:
     for p in (game/'static').rglob('*'):
      if not p.is_file() or p.name.endswith('.download'):continue
      from urllib.parse import quote
      async with client.get(f'http://127.0.0.1:{port}/'+quote(p.relative_to(game/'static').as_posix())) as r:
       body=await r.read();assert r.status==200 and body
       assert r.headers.get('Content-Type')
       transformed=p.suffix=='.css' or p.name in ('index.html','manifest.json') or (p.suffix=='.js' and p.name.startswith('index.') and code!='megablock')
       if not transformed:assert body==p.read_bytes(),str(p)
       count+=1
   finally:await runner.cleanup()
   result['archived_static_http_files']=count
  asyncio.run(run())
 elif brand=='spribe':
  import sfs_codec as codec,math_adapter as adapter
  from replay import Engine,Server
  import test_replay
  suite=unittest.TestSuite(test_replay.Tests(n) for n in ('test_full_round_cycles_balance_and_exact_path','test_hot_reload_unknown_fields_and_input_rejection'))
  checked=unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(suite);assert checked.wasSuccessful()
  frames=0
  for p,d in zip(paths,docs):
   wire=json.loads((game/'wire'/p.name).read_text());out=adapter.encode_round(d,wire)
   for pair,encoded in zip([wire['bet']]+wire['steps'],out):
    for side,raw in zip(('send','recv'),encoded):
     assert raw==base64.b64decode(pair[side]['template']['wire_b64']);frames+=1
  result.update(byte_roundtrip_frames=frames,modified_math_hot_reload=True,math_and_wire_each_mode_two_cycles=True)
  manifest=json.loads((game/'static/manifest.json').read_text())
  for value in manifest.values():assert hashlib.sha256((game/'static/objects'/value['sha256']).read_bytes()).hexdigest()==value['sha256']
  async def run():
   from aiohttp import web,ClientSession,WSMsgType
   server=Server(0);app=web.Application();app.router.add_route('*','/{tail:.*}',server.handle);runner=web.AppRunner(app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();port=site._server.sockets[0].getsockname()[1];server.port=port;base=f'http://127.0.0.1:{port}'
   try:
    async with ClientSession() as client:
     for path in ('/launch','/status','/up/app-config.spribe.dev/config.json'):
      async with client.get(base+path) as r:assert r.status==200 and await r.read()
     for url,value in manifest.items():
      from urllib.parse import urlsplit
      u=urlsplit(url)
      async with client.get(base+'/up/'+u.netloc+u.path+('?' +u.query if u.query else '')) as r:
       body=await r.read();assert r.status==200 and body and r.headers.get('Content-Type')
       if not any(x in value['content_type'] for x in ('javascript','json','text/css')):assert hashlib.sha256(body).hexdigest()==value['sha256']
     # Original SFS frames through the relocated HTTP/WebSocket server.
     wire=json.loads((game/'wire'/paths[0].name).read_text())
     async with client.ws_connect(base+'/BlueBox/websocket') as ws:
      for pair in [wire['bet']]+wire['steps']:
       await ws.send_bytes(base64.b64decode(pair['send']['template']['wire_b64']));msg=await ws.receive(timeout=5);assert msg.type==WSMsgType.BINARY
       assert codec.plain(codec.decode_frame(msg.data)[0])['p']['p']['code']==200
   finally:await runner.cleanup()
  asyncio.run(run());result['archived_static_http_files']=len(manifest);result['loopback_websocket']=True
 else:raise ValueError('Unknown provider: '+brand)
 result['passed']=True
 print(json.dumps(result))

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--worker',nargs=2,metavar=('PROVIDER','GAME'));p.add_argument('--write-report',action='store_true');a=p.parse_args()
 if a.worker:worker(*a.worker);return
 catalog=json.loads((ROOT/'provider_inventory.json').read_text());results=[]
 for g in catalog['games']:
  proc=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--worker',g['provider'],g['game_code']],capture_output=True,text=True)
  if proc.returncode:
   print(g['provider']+'/'+g['game_code']+' FAILED',file=sys.stderr);print(proc.stderr[-4000:],file=sys.stderr);raise SystemExit(1)
  r=json.loads(proc.stdout.strip().splitlines()[-1]);results.append(r);print(f"{g['provider']}/{g['game_code']}: {r['complete_rounds']} rounds, adapter/math/wire/modified replay PASS")
 report={'checked_at':datetime.now(timezone.utc).isoformat(),'scope':'Relocated files, schemas, original byte roundtrip, loopback protocol replay, modified-math replay, archived static HTTP. No upstream capture or new browser/Windows/all-locale validation.','games':results,'passed':all(x['passed'] for x in results)}
 if a.write_report:(ROOT/'provider_inventory_validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print('TOTAL',sum(r['complete_rounds'] for r in results),'complete rounds; all selected games passed')
if __name__=='__main__':main()
