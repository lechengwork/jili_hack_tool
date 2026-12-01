#!/usr/bin/env python3
"""SPRIBE Mines loopback HTTP/WS capture. No automatic bets/openCell/cashout."""
import asyncio,base64,hashlib,json,time,re,argparse
from pathlib import Path
from datetime import datetime
from urllib.parse import quote
from urllib.parse import urlsplit,parse_qs
from aiohttp import web,ClientSession,WSMsgType
import sfs_codec as codec
ROOT=Path(__file__).resolve().parent;GAME=ROOT/'games/mines'
async def new_session(config_path):
 cfg=json.loads(Path(config_path).read_text())['login'];body=dict(cfg['body']);body['game_id']='118022005'
 async with ClientSession() as client:
  async with client.post(cfg['url'],headers=cfg['headers'],json=body) as response:
   response.raise_for_status();login=await response.json()
  value=login
  for key in cfg.get('token_path','data.game_url').split('.'):value=value.get(key) if isinstance(value,dict) else None
  if not isinstance(value,str) or not value.startswith('https://'):raise ValueError('No fresh game URL')
  query=parse_qs(urlsplit(value).query)
  if query.get('game')!=['mines'] or not urlsplit(value).path.endswith('/mines'):raise ValueError('Mines identity mismatch')
  session=GAME/'sessions'/datetime.now().astimezone().strftime('%Y%m%dT%H%M%S%z');session.mkdir(parents=True,mode=0o700)
  game_url='https://turbo.staging.spribe.dev/mines?'+urlsplit(value).query
  async with client.get(value) as response:response.raise_for_status();launch=await response.read()
  async with client.get(game_url) as response:response.raise_for_status();game=await response.read()
  async with client.get('https://app-config.spribe.dev/turbo/'+quote(query['operator'][0],safe='')) as response:response.raise_for_status();appconfig=await response.read()
  for name,data in [('login_response.json',json.dumps(login).encode()),('launch_url.txt',value.encode()),('launch.html',launch),('game_url.txt',game_url.encode()),('game.html',game),('app_config.json',appconfig)]:
   path=session/name;path.write_bytes(data);path.chmod(0o600)
  (GAME/'sessions/latest.txt').write_text(session.name)
 return session

class Capture:
 def __init__(self,port):
  self.port=port;self.session=GAME/'sessions'/(GAME/'sessions/latest.txt').read_text().strip()
  self.query=urlsplit((self.session/'game_url.txt').read_text()).query
  self.conf=json.loads((self.session/'app_config.json').read_text());self.remote=self.conf['games']['mines']
  self.front='turbo.staging.spribe.dev';self.hosts={self.front,'app-config.spribe.dev','static.spribegaming.com','fonts.gstatic.com','fonts.googleapis.com'}
  self.static=GAME/'static';(self.static/'objects').mkdir(parents=True,exist_ok=True)
  self.manifest=json.loads((self.static/'manifest.json').read_text()) if (self.static/'manifest.json').exists() else {}
  self.seq=0;self.frames=0
  f=self.session/'ws_frames.jsonl'
  if f.exists():self.seq=max(json.loads(line)['seq'] for line in f.read_text().splitlines());self.frames=self.seq
 def rewrite(self,b):
  t=b.decode()
  if 'static tryLoadBundle' in t:
   start=t.index('static tryLoadBundle');end=t.index('static delay',start)
   t=t[:start]+t[start:end].replace('catch(St){return!1}',"catch(St){console.error('ASSET_LOAD_FAILURE',String(St));fetch('/_diag',{method:'POST',body:JSON.stringify({error:String(St)})}).catch(()=>{});return!1}")+t[end:]
  for host in self.hosts:t=t.replace('https://'+host,f'http://127.0.0.1:{self.port}/up/'+host)
  return t.encode()
 def status(self):
  return {'platform_id':'118022005','code':'mines','phase':'capturing','session':self.session.name,'frames':self.frames,'assets':len(self.manifest)}
 def record(self,direction,data,connection):
  self.seq+=1;self.frames+=1
  row={'seq':self.seq,'time_ns':time.time_ns(),'connection':connection,'direction':direction,'opcode':'binary','wire_b64':base64.b64encode(data).decode()}
  try:
   node,template=codec.decode_frame(data)
   if codec.encode_frame(node,template)!=data:raise ValueError('Full frame round-trip failed')
   row.update(typed=node,decoded=codec.plain(node),roundtrip=True)
   d=row['decoded'];cmd=d.get('p',{}).get('c','')
   
   if d.get('a')!=29:print('[WS]',direction,'controller',d.get('c'),'action',d.get('a'),'command',cmd,'bytes',len(data),flush=True)
  except Exception as e:row['decode_error']=str(e);print('[WS decode error]',str(e),len(data),flush=True)
  p=self.session/'ws_frames.jsonl'
  with p.open('a') as out:out.write(json.dumps(row,ensure_ascii=False)+'\n')
  p.chmod(0o600)
  if row.get('decoded',{}).get('c')==1:
   try:
    from export_math import export_session
    report=export_session(self.session)
    if report['errors']:print('[math] validation errors retained in report',flush=True)
   except Exception as error:
    with (self.session/'math_errors.jsonl').open('a') as out:out.write(json.dumps({'seq':self.seq,'error':str(error)})+'\n')
    print('[math-error]',type(error).__name__,flush=True)
 async def websocket(self,request):
  local=web.WebSocketResponse();await local.prepare(request);connection=str(time.time_ns())
  url=f'wss://{self.remote["host"]}:{self.remote["port"]}/BlueBox/websocket'
  async with ClientSession() as client:
   async with client.ws_connect(url,origin='https://'+self.front,heartbeat=20) as remote:
    async def pump(source,destination,direction):
     async for msg in source:
      if msg.type==WSMsgType.BINARY:self.record(direction,msg.data,connection);await destination.send_bytes(msg.data)
      elif msg.type==WSMsgType.TEXT:raise ValueError('Unexpected WS text frame')
      elif msg.type in (WSMsgType.CLOSE,WSMsgType.CLOSED,WSMsgType.ERROR):break
    tasks=[asyncio.create_task(pump(local,remote,'send')),asyncio.create_task(pump(remote,local,'recv'))]
    done,pending=await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
    for task in pending:task.cancel()
    for task in done:
     if task.exception():print(type(task.exception()).__name__,flush=True)
  return local
 async def handle(self,request):
  if request.path=='/_diag':
   raw=await request.read()
   with (self.session/'browser_errors.jsonl').open('ab') as out:out.write(raw+b'\n')
   return web.json_response({})
  if request.path=='/status':return web.json_response(self.status())
  if request.path in ('/','/launch'):raise web.HTTPFound('/mines?'+self.query)
  if request.path=='/BlueBox/websocket':return await self.websocket(request)
  if request.path.startswith('/up/'):
   host,_,path=request.path[4:].partition('/')
   if host not in self.hosts:return web.Response(status=403)
   url='https://'+host+'/'+path+('?' + request.query_string if request.query_string else '')
  else:url='https://'+self.front+str(request.rel_url)
  if urlsplit(url).hostname=='app-config.spribe.dev':
   conf=json.loads(json.dumps(self.conf));conf['games']['mines'].update(host='127.0.0.1',port=self.port,useSSL=False)
   return web.Response(body=self.rewrite(json.dumps(conf).encode()),content_type='application/json')
  async with ClientSession() as client:
   async with client.request(request.method,url,data=await request.read(),headers={'User-Agent':'Mozilla/5.0','Referer':'https://'+self.front+'/'}) as response:
    b=await response.read();ct=response.headers.get('Content-Type','application/octet-stream')
    # Only the public path/revision is a static store key; auth query stays private.
    parsed=urlsplit(url)
    if response.status==200 and (re.search(r'\.(?:js|css|json|png|svg|webp|jpg|mp3|ogg|woff2?|ttf)$',parsed.path) or '/assets/' in parsed.path):
     digest=hashlib.sha256(b).hexdigest();(self.static/'objects'/digest).write_bytes(b)
     self.manifest[url]={'sha256':digest,'size':len(b),'content_type':ct}
     (self.static/'manifest.json').write_text(json.dumps(self.manifest,indent=2))
    if response.status==200 and any(v in ct for v in ['javascript','json','html','text/css']):
     try:b=self.rewrite(b)
     except UnicodeDecodeError:pass
    if response.status>=400:print('[HTTP]',response.status,parsed.path,flush=True)
    return web.Response(body=b,status=response.status,headers={'Content-Type':ct,'Cache-Control':'no-store','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'self' blob: data:; connect-src 'self' ws://127.0.0.1:*; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; font-src 'self' data:; img-src 'self' data: blob:; media-src 'self' data: blob:; worker-src 'self' blob:; object-src 'none'"})
def main():
 p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=9096);p.add_argument('--resume',action='store_true');p.add_argument('--config',default='/Users/dyson/Downloads/jili_hack_tool/games/200/capture_config.local.json');args=p.parse_args()
 if not args.resume:asyncio.run(new_session(args.config))
 capture=Capture(args.port)
 app=web.Application();app.router.add_route('*','/{tail:.*}',capture.handle)
 print(f'SPRIBE Mines capture: http://127.0.0.1:{args.port}/launch',flush=True)
 web.run_app(app,host='127.0.0.1',port=args.port,access_log=None)
if __name__=='__main__':main()
