import unittest,json,base64,copy,tempfile,hashlib
from pathlib import Path
from decimal import Decimal
import sfs_codec as codec
import math_adapter as adapter
from replay import Engine,GAME
class Tests(unittest.TestCase):
 def test_all_frames_and_all_round_pairs(self):
  s=GAME/'sessions'/(GAME/'sessions/latest.txt').read_text().strip();count=0
  for line in (s/'ws_frames.jsonl').read_text().splitlines():
   row=json.loads(line);raw=base64.b64decode(row['wire_b64']);node,t=codec.decode_frame(raw)
   self.assertEqual(codec.encode(node),base64.b64decode(t['payload_b64']))
   self.assertEqual(codec.encode_frame(node,t),raw);count+=1
  self.assertGreater(count,100)
  for p in (GAME/'math').glob('*.json'):
   doc=json.loads(p.read_text());wire=json.loads((GAME/'wire'/p.name).read_text())
   for pair,out in zip([wire['bet']]+wire['steps'],adapter.encode_round(doc,wire)):
    for side,b in zip(['send','recv'],out):self.assertEqual(b,base64.b64decode(pair[side]['template']['wire_b64']))
 def test_full_round_cycles_balance_and_exact_path(self):
  for source in ('math','wire'):
   allrounds=Engine(source=source).load()
   for mode in ['bet','autoPlay']:
    ids=[d['capture_round_id'] for d,w in allrounds if w['bet']['command']==mode]
    engine=Engine(ids,source=source);state=engine.state();expected=Decimal(str(state['balance']));rounds=engine.load()
    for _ in range(2):
     for doc,wire in rounds:
      request=base64.b64decode(wire['bet']['send']['template']['wire_b64'])
      out=engine.handle(request,state);self.assertEqual(len(out),1)
      data=codec.plain(codec.decode_frame(out[0])[0])['p']['p'];self.assertEqual(data['code'],200)
      expected-=Decimal(str(doc['spinReq']['bet']))
      if mode=='autoPlay':expected+=Decimal(str(doc['data'].get('endGame',doc['data']).get('winAmount',0)))
      self.assertEqual(Decimal(str(state['balance'])),expected)
      for step,pair in zip(doc['steps'],wire['steps']):
       raw=base64.b64decode(pair['send']['template']['wire_b64']);out=engine.handle(raw,state)
       value=codec.plain(codec.decode_frame(out[0])[0])['p']['p'];self.assertEqual(value['code'],200)
       terminal=step['data'].get('endGame') or (step['data'] if step['command']=='cashOut' else None)
       if terminal:expected+=Decimal(str(terminal.get('winAmount',0)))
      self.assertIsNone(state['active']);self.assertEqual(Decimal(str(state['balance'])),expected)
    self.assertEqual(state['played'],2*len(rounds))
 def test_hot_reload_unknown_fields_and_input_rejection(self):
  rid='20261116T102254+0800-0028';original=json.loads((GAME/'math'/(rid+'.json')).read_text());wire=json.loads((GAME/'wire'/(rid+'.json')).read_text())
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/(rid+'.json');p.write_text(json.dumps(original));engine=Engine([rid],tmp);state=engine.state()
   engine.handle(base64.b64decode(wire['bet']['send']['template']['wire_b64']),state)
   edit=copy.deepcopy(original);edit['steps'][0]['data']['cashout']=5000.0;p.write_text(json.dumps(edit))
   out=engine.handle(base64.b64decode(wire['steps'][0]['send']['template']['wire_b64']),state)
   data=codec.plain(codec.decode_frame(out[0])[0])['p']['p'];self.assertEqual(data['cashout'],5000.0)
   invalid=copy.deepcopy(original);invalid['spinReq']['bet']=-1
   with self.assertRaises(ValueError):adapter.encode_round(invalid,wire)
  node={'type':18,'value':{'unknown':{'type':7,'value':3.25},'data':{'type':10,'value':[0,128,255]}}}
  self.assertEqual(codec.decode_frame(codec.encode_frame(node))[0],node)
  engine=Engine([rid]);state=engine.state();engine.handle(base64.b64decode(wire['bet']['send']['template']['wire_b64']),state)
  wrong=copy.deepcopy(wire['steps'][0]['send']['typed']);value=adapter.plain_params(wrong);value['row']=1.0;wrong['value']['p']['value']['p']=adapter.apply(adapter.params(wrong),value)
  result=engine.handle(codec.encode_frame(wrong),state)
  self.assertEqual(codec.plain(codec.decode_frame(result[0])[0])['p']['p']['code'],400);self.assertEqual(state['step'],0)
 def test_live_export_and_edited_file_protection(self):
  import export_math
  source=GAME/'sessions'/(GAME/'sessions/latest.txt').read_text().strip()
  lines=(source/'ws_frames.jsonl').read_text().splitlines()
  first_send=next(i for i,l in enumerate(lines) if json.loads(l).get('decoded',{}).get('p',{}).get('c')=='betHandler')
  first_response=first_send+1
  finish=next(i for i,l in enumerate(lines[first_response:],first_response) if json.loads(l).get('decoded',{}).get('p',{}).get('p',{}).get('endGame'))
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);session=root/'sessions/probe';session.mkdir(parents=True);log=session/'ws_frames.jsonl';old=export_math.GAME;export_math.GAME=root
   try:
    log.write_text('\n'.join(lines[:first_response+1])+'\n')
    report=export_math.export_session(session);self.assertEqual(report['rounds'],1);self.assertEqual(report['complete_rounds'],0)
    log.write_text('\n'.join(lines[:finish+1])+'\n')
    report=export_math.export_session(session);self.assertEqual(report['complete_rounds'],1)
    path=root/'math'/(report['round_ids'][0]+'.json');doc=json.loads(path.read_text());doc['steps'][0]['data']['cashout']=5000.0;path.write_text(json.dumps(doc))
    report=export_math.export_session(session);self.assertEqual(report['edited_math_conflicts'],[path.stem]);self.assertEqual(json.loads(path.read_text()),doc)
   finally:export_math.GAME=old
 def test_assets_and_sanitized_fixture(self):
  m=json.loads((GAME/'static/manifest.json').read_text())
  for _,item in m.items():self.assertEqual(hashlib.sha256((GAME/'static/objects'/item['sha256']).read_bytes()).hexdigest(),item['sha256'])
  fixture=(GAME/'replay_data/init.json').read_text();source=GAME/'sessions'/(GAME/'sessions/latest.txt').read_text().strip();launch=(source/'launch_url.txt').read_text()
  from urllib.parse import parse_qs,urlsplit
  for key in ['token','user']:
   self.assertNotIn(parse_qs(urlsplit(launch).query)[key][0],fixture)
if __name__=='__main__':unittest.main(verbosity=2)
