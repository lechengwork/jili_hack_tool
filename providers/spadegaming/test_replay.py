"""Behavioral offline checks for all paired S-LK03 captures and edited cascades/free spins."""
import asyncio,copy,hashlib,json,secrets,tempfile,unittest
from decimal import Decimal
from pathlib import Path
from aiohttp import web,ClientSession
import replay,sg_codec as codec
G=replay.GAME;adapter=replay.adapter
class Tests(unittest.TestCase):
 def test_all_pairs_lossless_and_crypto(self):
  checked=0;key=secrets.token_bytes(16);iv=secrets.token_bytes(16)
  for p in (G/'math').glob('*.json'):
   if p.name=='schema.json':continue
   d=json.loads(p.read_text());w=json.loads((G/'wire'/p.name).read_text());pair=adapter.math_round_to_wire(d,w)
   self.assertEqual(pair,(w['request_plain'],w['response_plain']))
   self.assertEqual(adapter.round_to_math(*pair,d['currency'],d['capture_session']),d)
   for clear in pair:self.assertEqual(codec.decrypt(codec.encrypt(clear,key,iv),key,iv),clear)
   checked+=1
  self.assertEqual(checked,31)
 def test_cycles_buy_feature_wallet_currency_and_retries(self):
  for currency in ('PTS','THB'):
   for source in ('math','wire'):
    engine=replay.Engine(currency,source=source);state=engine.state();expected=Decimal('10000')
    # Separate each original input signature into its native replay pool.
    for n in range(2):
     for d,w in engine.load():
      req=copy.deepcopy(d['spinReq']);req['serialNo']=f'{n}-{d["round_id"]}';pool=[x for x,y in engine.load() if x['command']==d['command'] and replay.signature(x['spinReq'])==replay.signature(req)]
      k=json.dumps([d['command'],replay.signature(req)],sort_keys=True);selected=pool[state['cursor'].get(k,0)%len(pool)]
      expected-=Decimal(str(req['tb']));expected+=adapter.payout(selected)
      answer=engine.handle(d['command'],req,state);self.assertEqual(Decimal(str(answer['blc'])),expected)
      played=state['played'];self.assertEqual(engine.handle(d['command'],req,state),answer);self.assertEqual(state['played'],played)
      self.assertEqual(selected['currency'],currency)
    self.assertEqual(state['played'],2*len(engine.load()))
    bad=copy.deepcopy(engine.load()[0][0]['spinReq']);bad['serialNo']='bad';bad['tb']=123456
    with self.assertRaises(ValueError):engine.handle(604,bad,state)
 def test_hot_reload_modified_cascade_and_free_payout(self):
  rid='14175690650';original=json.loads((G/'math'/f'{rid}.json').read_text())
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/f'{rid}.json';p.write_text(json.dumps(original));engine=replay.Engine('PTS',[rid],td);state=engine.state();req=copy.deepcopy(original['spinReq']);req['serialNo']='one'
   self.assertEqual(engine.handle(604,req,state)['tw'],96)
   edit=copy.deepcopy(original);edit['data']['tw']=192
   for step in edit['data']['lnw']:
    step['tw']*=2
    for win in step['sbw']:win['wn']*=2
   p.write_text(json.dumps(edit));req['serialNo']='two';self.assertEqual(engine.handle(604,req,state)['tw'],192);self.assertEqual(state['balance'],Decimal('10128'))
   bad=copy.deepcopy(edit);bad['spinReq']['tb']=9
   with self.assertRaises(ValueError):adapter.math_round_to_wire(bad,json.loads((G/'wire'/f'{rid}.json').read_text()))
   bad=copy.deepcopy(edit);bad['data']['syb']=[0]
   with self.assertRaises(ValueError):adapter.math_round_to_wire(bad,json.loads((G/'wire'/f'{rid}.json').read_text()))
  d=json.loads((G/'math/14175692202.json').read_text());self.assertEqual(adapter.payout(d),Decimal('118.2'))
  d['data']['srs'][0]['tw']+=1;self.assertEqual(adapter.payout(d),Decimal('119.2'))
 def test_existing_math_is_not_overwritten(self):
  import import_capture
  # Public pair fixtures reconstruct an offline HAR with fresh LOCALMOCK-only transport keys.
  key=secrets.token_bytes(16);iv=secrets.token_bytes(16);doc=json.loads((G/'math/14175690650.json').read_text());wire=json.loads((G/'wire/14175690650.json').read_text())
  rows=[{'type':'send','data':'99999'},{'type':'receive','data':'99999.'+key.hex()+'|'+iv.hex()+'|1'},{'type':'receive','data':codec.encrypt(codec.pack(1,{'acct':{'currency':'PTS'}}),key,iv)},{'type':'send','data':codec.encrypt(wire['request_plain'],key,iv)},{'type':'receive','data':codec.encrypt(wire['response_plain'],key,iv)}]
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);har=root/doc['capture_session'];har.write_text(json.dumps({'log':{'entries':[{'_webSocketMessages':rows}]}}));out=root/'out'
   report=import_capture.import_har(har,out);self.assertEqual(len(report['round_ids']),1)
   p=out/'math/14175690650.json';edit=json.loads(p.read_text());edit['data']['tw']=192;p.write_text(json.dumps(edit));before=p.read_bytes()
   report=import_capture.import_har(har,out);self.assertEqual(report['conflicts'],['14175690650']);self.assertEqual(p.read_bytes(),before)
 def test_loopback_encrypted_client_and_static(self):
  async def run():
   server=replay.Server(0,'PTS',['14175690650']);app=replay.create_app(server);runner=web.AppRunner(app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();server.port=site._server.sockets[0].getsockname()[1];base=server.origin()
   try:
    async with ClientSession() as client:
     async with client.get(base+'/launch?language=zh_CN') as r:self.assertEqual(r.status,200);self.assertIn('本機樣本回放',(await r.read()).decode())
     async with client.ws_connect(base+'/socket.io') as ws:
      await ws.send_str('99999');raw=await ws.receive_str();key,iv,_=raw.split('.',1)[1].split('|');key=bytes.fromhex(key);iv=bytes.fromhex(iv)
      for cmd,req in [(1,{'gameCode':'S-LK03','serialNo':'login'}),(600,{'gc':'S-LK03','serialNo':'start'}),(604,dict(json.loads((G/'math/14175690650.json').read_text())['spinReq'],serialNo='spin'))]:
       await ws.send_str(codec.encrypt(codec.pack(cmd,req),key,iv));other,answer=codec.split(codec.decrypt(await ws.receive_str(),key,iv));self.assertEqual(other,cmd);self.assertEqual(answer['code'],0);self.assertEqual(answer['serialNo'],req['serialNo'])
      self.assertEqual(answer['tw'],96);self.assertEqual(answer['blc'],10016)
     # Verify archived required files through the actual served path. Dynamic origin rewrites are tested separately.
     dependency=json.loads((G/'analysis/asset_dependency_validation.json').read_text());http_count=0
     for path in dependency['required']:
      target=G/'static'/path
      if not target.is_file():continue
      async with client.get(base+'/'+path) as r:
       raw=await r.read();self.assertEqual(r.status,200,path);self.assertTrue(raw,path);self.assertTrue(r.headers.get('Content-Type'))
       if target.suffix not in ('.js','.json','.css','.jsp','.html'):self.assertEqual(raw,target.read_bytes(),path)
       http_count+=1
     manifest=json.loads((G/'analysis/static_manifest.json').read_text())
     for path,entry in manifest.items():self.assertEqual(hashlib.sha256((G/'static'/path).read_bytes()).hexdigest(),entry['sha256'],path)
     print('Required static HTTP checks:',http_count,flush=True)
   finally:await runner.cleanup()
  asyncio.run(run())
if __name__=='__main__':unittest.main(verbosity=2)
