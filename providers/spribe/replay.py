#!/usr/bin/env python3
"""Offline SPRIBE Mines sample replay. No upstream HTTP or WS client exists."""
import argparse,base64,copy,json,re,time,uuid
from pathlib import Path
from aiohttp import web,WSMsgType
import sfs_codec as codec
import math_adapter as adapter
ROOT=Path(__file__).resolve().parent;GAME=ROOT/'games/mines'
def scrub(node):
 n=copy.deepcopy(node)
 def walk(x):
  if x['type']==18:
   for k,v in x['value'].items():
    if k.lower() in ('tk','token','sessiontoken','password','pw','username','un','userid'):
     if v['type'] in (8,20):v['value']='LOCALMOCK'
     elif v['type'] in (2,3,4,5,6,7):v['value']=1
    else:walk(v)
  elif x['type']==17:
   for v in x['value']:walk(v)
 walk(n);return n

def prepare():
 s=GAME/'sessions'/(GAME/'sessions/latest.txt').read_text().strip()
 rows=json.loads((s/'init_frames.private.json').read_text())
 out=[{'typed':scrub(r['typed'])} for r in rows]
 d=GAME/'replay_data';d.mkdir(exist_ok=True)
 (d/'init.json').write_text(json.dumps(out,indent=2))
 (d/'game.html').write_bytes((s/'game.html').read_bytes())
 (d/'app_config.json').write_bytes((s/'app_config.json').read_bytes())
 print('Prepared sanitized offline fixtures')

def error_frame(command,message):
 n=lambda t,v:{'type':t,'value':v}
 obj=n(18,{'c':n(2,1),'a':n(3,13),'p':n(18,{'c':n(8,command),'p':n(18,{'code':n(4,400),'errorMessage':n(8,message)})})})
 return codec.encode_frame(obj)

class Engine:
 def __init__(self,rounds=None,math_dir=None,source='math'):
  self.rounds=rounds;self.source=source;self.math_dir=Path(math_dir) if math_dir else GAME/'math'
  self.initial=json.loads((GAME/'replay_data/init.json').read_text())
  self.init=next(x['typed'] for x in self.initial if codec.plain(x['typed']).get('p',{}).get('c')=='init')
  self.balance=adapter.plain_params(self.init)['user']['balance']
 def load(self):
  files=[self.math_dir/(r+'.json') for r in self.rounds] if self.rounds else sorted(self.math_dir.glob('*.json'))
  result=[]
  for p in files:
   d=json.loads(p.read_text())
   if not d['complete']:continue
   wire=json.loads((GAME/'wire'/p.name).read_text())
   if self.source=='wire':
    d={'schema_version':1,'capture_round_id':p.stem,'currency':'IDR','complete':True,'mode':wire['bet']['command'],'spinReq':adapter.plain_params(wire['bet']['send']['typed']),'data':adapter.plain_params(wire['bet']['recv']['typed']),'steps':[{'command':s['command'],'spinReq':adapter.plain_params(s['send']['typed']),'data':adapter.plain_params(s['recv']['typed'])} for s in wire['steps']]}
   adapter.encode_round(d,wire);result.append((d,wire))
  if not result:raise ValueError('No complete captured rounds')
  return result
 def state(self):return {'balance':self.balance,'cursor':0,'active':None,'step':0,'played':0}
 def guide(self,state):
  if state['active']:
   d=state['active'][0]
   if state['step']<len(d['steps']):
    step=d['steps'][state['step']]
    return {'round':d['capture_round_id'],'next':step['command'],'request':step['spinReq']}
  d,_=self.load()[state['cursor']%len(self.load())]
  return {'round':d['capture_round_id'],'next':d.get('mode','bet'),'request':{k:v for k,v in d['spinReq'].items() if k!='clientSeed'}}
 def handle(self,raw,state):
  node,_=codec.decode_frame(raw);o=codec.plain(node);p=o['p']
  if o['c']==0 and o['a']==0:
   return [codec.encode_frame(self.initial[0]['typed'])]
  if o['c']==0 and o['a']==1:
   return [codec.encode_frame(x['typed']) for x in self.initial[1:]]
  if o['c']==0 and o['a']==29:return [codec.encode_frame(node)]
  if o['c']!=1 or o['a']!=13:return []
  cmd=p['c'];request=p.get('p');response_cmd=cmd.removesuffix('Handler')+'Response'
  try:
   if cmd in ('betHandler','autoPlayHandler'):
    if state['active']:raise ValueError('A captured round is still active')
    pool=[(d,w) for d,w in self.load() if w['bet']['command']+'Handler'==cmd and all(d['spinReq'].get(k)==request.get(k) for k in (['bet','minesAmount','selectedCells'] if cmd=='autoPlayHandler' else ['bet','minesAmount']))]
    if not pool:raise ValueError('No captured bet/minesAmount combination')
    d,w=pool[state['cursor']%len(pool)]
    if state['balance']<request['bet']:raise ValueError('Insufficient local balance')
    state['balance']=round(state['balance']-request['bet'],2);state['active']=(d,w);state['step']=0
    frame=copy.deepcopy(w['bet']['recv']['typed']);value=copy.deepcopy(d['data'])
    if cmd=='autoPlayHandler':
     terminal=value.get('endGame',value);state['balance']=round(state['balance']+terminal.get('winAmount',0),2);state['active']=None;state['cursor']+=1;state['played']+=1
   elif cmd in ('openCellHandler','cashOutHandler'):
    if not state['active']:raise ValueError('No active captured round')
    d,w=state['active'];index=state['step']
    if index>=len(d['steps']):raise ValueError('No captured next step')
    step=d['steps'][index]
    if cmd!=step['command']+'Handler' or request!=step['spinReq']:raise ValueError('Follow captured next action shown in the replay guide')
    # Re-read edited math before every response, retaining the active identity.
    fresh=json.loads((self.math_dir/(d['capture_round_id']+'.json')).read_text()) if self.source=='math' else d;adapter.encode_round(fresh,w)
    step=fresh['steps'][index];frame=copy.deepcopy(w['steps'][index]['recv']['typed']);value=copy.deepcopy(step['data']);state['step']+=1
    if cmd=='cashOutHandler' or value.get('endGame'):
     terminal=value['endGame'] if isinstance(value.get('endGame'),dict) else value
     state['balance']=round(state['balance']+terminal.get('winAmount',0),2)
     state['active']=None;state['cursor']+=1;state['played']+=1
   else:raise ValueError('Peripheral command is not captured')
   def balances(x):
    if isinstance(x,dict):
     for k,v in x.items():
      if k=='balance':x[k]=state['balance']
      else:balances(v)
    elif isinstance(x,list):
     for v in x:balances(v)
   balances(value);frame['value']['p']['value']['p']=adapter.apply(adapter.params(frame),value)
   return [codec.encode_frame(frame)]
  except (ValueError,KeyError,TypeError) as e:return [error_frame(response_cmd,str(e))]

class Server:
 def __init__(self,port,rounds=None,math_dir=None,source='math'):
  self.port=port;self.engine=Engine(rounds,math_dir,source);self.manifest=json.loads((GAME/'static/manifest.json').read_text());self.hosts={'turbo.staging.spribe.dev','app-config.spribe.dev','static.spribegaming.com','fonts.gstatic.com','fonts.googleapis.com'};self.last=self.engine.state()
 def rewrite(self,b):
  t=b.decode()
  for h in self.hosts:t=t.replace('https://'+h,f'http://127.0.0.1:{self.port}/up/'+h)
  return t.encode()
 async def ws(self,request):
  ws=web.WebSocketResponse();await ws.prepare(request);state=self.engine.state();self.last=state
  async for msg in ws:
   if msg.type==WSMsgType.BINARY:
    for result in self.engine.handle(msg.data,state):await ws.send_bytes(result)
  return ws
 async def handle(self,request):
  if request.path=='/BlueBox/websocket':return await self.ws(request)
  if request.path=='/status':return web.json_response({'mode':'offline','rounds':len(self.engine.load()),'upstream_requests':0,'guide':self.engine.guide(self.last),'balance':self.last['balance']})
  if request.path in ('/','/launch'):raise web.HTTPFound('/mines?game=mines&user=LOCALMOCK&token=LOCALMOCK&currency=IDR&operator=localmock&lang=zh')
  if request.path.startswith('/up/app-config.spribe.dev/'):
   c=json.loads((GAME/'replay_data/app_config.json').read_text());c['games']['mines'].update(host='127.0.0.1',port=self.port,useSSL=False)
   return web.Response(body=self.rewrite(json.dumps(c).encode()),content_type='application/json')
  if request.path=='/mines':
   data=self.rewrite((GAME/'replay_data/game.html').read_bytes())
   guide='''<div id="mock-guide" style="position:fixed;top:0;left:0;z-index:99999;background:#162c35;color:white;padding:5px;font:12px sans-serif">本機樣本回放</div><script>setInterval(async()=>{let s=await(await fetch('/status')).json();let g=s.guide;document.getElementById('mock-guide').textContent='本機回放・模擬餘額｜'+g.round+'｜下一步：'+g.next+' '+JSON.stringify(g.request)},800)</script>'''
   data=data.replace(b'<body>',b'<body>'+guide.encode());ct='text/html'
  else:
   if request.path.startswith('/up/'):host,_,path=request.path[4:].partition('/');url='https://'+host+'/'+path+('?' + request.query_string if request.query_string else '')
   else:url='https://turbo.staging.spribe.dev'+str(request.rel_url)
   item=self.manifest.get(url)
   if not item:
    matches=[v for u,v in self.manifest.items() if u.split('?')[0]==url.split('?')[0]]
    if len(matches)==1:item=matches[0]
   if not item:return web.Response(status=404,text='Local asset not captured')
   data=(GAME/'static/objects'/item['sha256']).read_bytes();ct=item['content_type']
   if any(x in ct for x in ['javascript','json','text/css']):
    try:data=self.rewrite(data)
    except UnicodeDecodeError:pass
  return web.Response(body=data,headers={'Content-Type':ct,'Cache-Control':'no-store','Content-Security-Policy':"default-src 'self' data: blob:; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; connect-src 'self' ws://127.0.0.1:*; worker-src 'self' blob:; object-src 'none'"})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--prepare',action='store_true');p.add_argument('--port',type=int,default=9097);p.add_argument('--rounds');p.add_argument('--math-dir');p.add_argument('--source',choices=['math','wire'],default='math');a=p.parse_args()
 if a.prepare:prepare()
 else:
  server=Server(a.port,a.rounds.split(',') if a.rounds else None,a.math_dir,a.source);app=web.Application();app.router.add_route('*','/{tail:.*}',server.handle)
  print(f'OFFLINE Mines replay: http://127.0.0.1:{a.port}/launch',flush=True);web.run_app(app,host='127.0.0.1',port=a.port,access_log=None)
