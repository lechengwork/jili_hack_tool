#!/usr/bin/env python3
"""Local-only S-LK03 original-client replay. No random results or upstream transport."""
import argparse,asyncio,copy,hashlib,importlib.util,json,mimetypes,re,secrets,time
from decimal import Decimal
from pathlib import Path
from aiohttp import web,WSMsgType
import sg_codec as codec
ROOT=Path(__file__).resolve().parent;GAME=ROOT/'games/S-LK03';STATIC=GAME/'static'
spec=importlib.util.spec_from_file_location('sg_lk03_adapter',GAME/'math_adapter.py');adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
PREFIX='/touch/sgnew/20210915P/games/legacyofkong/'
TRANSPORT={'serialNo','sessionId','token'}
def signature(request):return {k:v for k,v in request.items() if k not in TRANSPORT}

class Engine:
 def __init__(self,currency='PTS',rounds=None,math_dir=None,source='math'):
  self.currency=currency;self.rounds=set(rounds or []);self.math_dir=Path(math_dir) if math_dir else GAME/'math';self.source=source
  self.initial=json.loads((GAME/'replay_data/init.json').read_text())[currency]
  if self.rounds:
   chosen=self.load()[0][0]['spinReq'];start=self.initial['game_start']
   start.update(rsl=chosen['line'],rsd=chosen['dmn'],rsc=chosen['crd'],rsb=chosen['lba'])
 def load(self):
  result=[]
  for p in sorted(self.math_dir.glob('*.json')):
   if p.name=='schema.json' or self.rounds and p.stem not in self.rounds:continue
   doc=json.loads(p.read_text())
   if doc['currency']!=self.currency:continue
   wire=json.loads((GAME/'wire'/p.name).read_text());adapter.math_round_to_wire(doc,wire)
   if self.source=='wire':doc=adapter.round_to_math(wire['request_plain'],wire['response_plain'],wire['currency'],doc['capture_session'])
   result.append((doc,wire))
  if not result:raise ValueError('No captured rounds for selected currency/IDs')
  return result
 def state(self):return {'balance':Decimal('10000'),'cursor':{},'responses':{},'played':0,'last':None}
 def handle(self,command,request,state):
  serial=request.get('serialNo');cache=(command,serial)
  if serial and cache in state['responses']:return copy.deepcopy(state['responses'][cache])
  if command==1:
   if request.get('gameCode')!='S-LK03':raise ValueError('Wrong game')
   answer=copy.deepcopy(self.initial['login']);answer['acct']['balance']=float(state['balance']);answer.update(sessionId='LOCALMOCK',token='LOCALMOCK')
  elif command==600:
   if request.get('gc')!='S-LK03':raise ValueError('Wrong game')
   answer=copy.deepcopy(self.initial['game_start'])
  elif command==6:answer={'code':0,'tm':int(time.time()*1000),'time':time.strftime('%Y-%m-%d %H:%M:%S')}
  elif command in (604,606):
   pool=[(d,w) for d,w in self.load() if d['command']==command and signature(d['spinReq'])==signature(request)]
   if not pool:raise ValueError('No captured input; use the selected currency and original stake/feature level')
   key=json.dumps([command,signature(request)],sort_keys=True);cursor=state['cursor'].get(key,0);doc,wire=pool[cursor%len(pool)]
   debit=Decimal(str(doc['spinReq']['tb']));credit=adapter.payout(doc)
   if state['balance']<debit:raise ValueError('Insufficient simulated balance')
   state['balance']=state['balance']-debit+credit;state['cursor'][key]=cursor+1;state['played']+=1;state['last']=doc['round_id']
   answer=copy.deepcopy(doc['data']);answer['blc']=float(state['balance'])
  else:raise ValueError('Command not captured for this local replay')
  if serial is not None:answer['serialNo']=serial
  if serial:state['responses'][cache]=copy.deepcopy(answer)
  return answer

class Server:
 def __init__(self,port=9098,currency='PTS',rounds=None,math_dir=None,source='math'):
  self.port=port;self.engine=Engine(currency,rounds,math_dir,source);self.engine.load();self.states=[];self.missing=[]
 def origin(self):return f'http://127.0.0.1:{self.port}'
 def rewrite(self,raw):
  text=raw.decode()
  # Original path layout retained; both archived asset hosts resolve to this loopback origin.
  text=re.sub(r'https?://(?:lobby0\.(?:sfunfair\.net|sgplayfun\.com)|lobbyeur\.sgplayfun\.com|loader-egame-staging\.imspade\.net)',self.origin(),text)
  text=text.replace('ws://ws-egame-ss.sgplay.biz/socket.io',f'ws://127.0.0.1:{self.port}/socket.io').replace('wss://sgpff.networklayer.biz/socket.io',f'ws://127.0.0.1:{self.port}/socket.io')
  if '<base ' in text:text=re.sub(r'bi="[^"]*"','bi=""',text)
  return text.encode()
 async def ws(self,request):
  ws=web.WebSocketResponse();await ws.prepare(request);key=secrets.token_bytes(16);iv=secrets.token_bytes(16);state=self.engine.state();self.states.append(state)
  async for msg in ws:
   if msg.type!=WSMsgType.TEXT:continue
   raw=msg.data
   if raw=='99999':await ws.send_str('99999.'+key.hex()+'|'+iv.hex()+'|1');continue
   if raw=='0.h':await ws.send_str('0.h');continue
   try:
    command,body=codec.split(codec.decrypt(raw,key,iv));answer=self.engine.handle(command,body,state)
   except (ValueError,KeyError,TypeError) as e:
    command=locals().get('command',0);body=locals().get('body',{});answer={'code':400,'serialNo':body.get('serialNo'),'message':str(e)}
   await ws.send_str(codec.encrypt(codec.pack(command,answer),key,iv))
  return ws
 async def handle(self,request):
  if request.path=='/socket.io':return await self.ws(request)
  if request.path in ('/','/launch'):
   raise web.HTTPFound(PREFIX+'index.jsp?game=S-LK03&language='+request.query.get('language','zh_CN')+'&menumode=off&type=web')
  if request.path=='/status':
   return web.json_response({'mode':'offline','currency':self.engine.currency,'rounds':len(self.engine.load()),'upstream_requests':0,'missing_assets':self.missing,'clients':[{'balance':str(s['balance']),'played':s['played'],'last_round':s['last']} for s in self.states]})
  target=(STATIC/request.path.lstrip('/')).resolve()
  if not target.is_relative_to(STATIC.resolve()) or not target.is_file():
   if request.path not in self.missing:self.missing.append(request.path)
   raise web.HTTPNotFound(text='Original asset not archived')
  raw=target.read_bytes();mime=mimetypes.guess_type(str(target))[0] or 'application/octet-stream'
  if target.suffix in ('.jsp','.html','.js','.json','.css'):
   raw=self.rewrite(raw)
   if target.suffix=='.jsp':
    mime='text/html';banner='<div style="position:fixed;top:0;left:0;z-index:2147483647;background:#17313b;color:white;font:12px sans-serif;padding:4px">本機樣本回放・模擬餘額・'+self.engine.currency+'</div>'
    raw=raw.replace(b'<body>',b'<body>'+banner.encode())
  return web.Response(body=raw,content_type=mime,headers={'Cache-Control':'no-store','Content-Security-Policy':"default-src 'self' data: blob:; connect-src 'self' ws://127.0.0.1:*; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' data: blob:; font-src 'self' data:; worker-src 'self' blob:; frame-src 'self'"})
def create_app(server):
 app=web.Application();app.router.add_route('*','/{tail:.*}',server.handle);return app
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,default=9098);p.add_argument('--currency',choices=['PTS','THB'],default='PTS');p.add_argument('--rounds',nargs='*');p.add_argument('--math-dir');p.add_argument('--source',choices=['math','wire'],default='math');a=p.parse_args();s=Server(a.port,a.currency,a.rounds,a.math_dir,a.source)
 print(f'OFFLINE S-LK03: http://127.0.0.1:{a.port}/launch',flush=True);web.run_app(create_app(s),host='127.0.0.1',port=a.port,access_log=None)
