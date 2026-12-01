#!/usr/bin/env python3
"""Completely offline chicken-road-new-year sample replay, restricted to loopback."""
import argparse,asyncio,copy,json,mimetypes,re,time
from decimal import Decimal,ROUND_DOWN
from pathlib import Path
from aiohttp import web,WSMsgType
from math_adapter import math_round_to_wire,loads
ROOT=Path(__file__).resolve().parent
CODE='chicken-road-new-year'
STATIC=ROOT/'static'

def money(v):return str(Decimal(str(v)).quantize(Decimal('.01'),rounding=ROUND_DOWN))
def normalize(v):
    if isinstance(v,dict):return {k:normalize(x) for k,x in v.items()}
    if isinstance(v,list):return [normalize(x) for x in v]
    if isinstance(v,(int,float)) and not isinstance(v,bool):return Decimal(str(v))
    return v
def canonical_request(body):
    body=copy.deepcopy(body)
    if body.get('action')=='bet' and body.get('payload',{}).get('countryCode','ABSENT') is None:
        body['payload'].pop('countryCode',None)
    return normalize(body)

class Playback:
    def __init__(self,app):
        self.app=app;self.balance=Decimal('1000');self.active=None;self.index=0;self.cursor={};self.round_id=None;self.history=[]
    def begin(self,body):
        if self.active:raise ValueError('Current captured round is not complete')
        candidates=[]
        for p in self.app['math_dir'].glob('*.json'):
            if self.app['rounds'] and p.stem not in self.app['rounds']:continue
            if p.name=='schema.json':continue
            m=loads(p.read_text())
            if m.get('complete') and canonical_request(m['spinReq'])==canonical_request(body):candidates.append((p,m))
        candidates.sort(key=lambda x:(x[1].get('history',{}).get('createdAt',''),x[0].stem))
        if not candidates:raise ValueError('No captured sample matches input '+json.dumps(body,ensure_ascii=False))
        key=json.dumps(body,sort_keys=True);n=self.cursor.get(key,0);p,m=candidates[n%len(candidates)];self.cursor[key]=n+1
        wire=loads((ROOT/'wire'/p.name).read_text())
        exchanges=wire['exchanges'] if self.app['source']=='wire' else math_round_to_wire(m,wire)
        self.active=copy.deepcopy(exchanges);self.index=0;self.round_id=p.stem;self.current_math=m
    def action(self,body):
        if body['action']=='bet':self.begin(body)
        if not self.active:raise ValueError('No active local round')
        x=self.active[self.index];expected=loads(x['request_json'])[1]
        if canonical_request(expected)!=canonical_request(body):raise ValueError('Captured next request is '+json.dumps(expected,ensure_ascii=False))
        answer=loads(x['response_json']);data=answer[0]
        if body['action']=='bet':self.balance-=Decimal(str(body['payload']['betAmount']))
        if data['isFinished']:
            self.balance+=Decimal(data['winAmount'])
            self.history.insert(0,{'id':self.round_id,'createdAt':self.current_math.get('history',{}).get('createdAt'),'betAmount':float(Decimal(data['betAmount'])),'win':float(Decimal(data['winAmount'])),'withdrawCoeff':data['coeff'],'fairness':self.current_math.get('fairness',{}),'currency':'USD','gameMeta':{'coeff':str(data['coeff'])}})
        self.app['status'].pop('last_error',None)
        self.index+=1;done=self.index==len(self.active)
        self.app['status'].update(round_id=self.round_id,source=self.app['source'],last_action=body['action'],last_result=data,balance=money(self.balance),next_request=None if done else loads(self.active[self.index]['request_json'])[1])
        self.app['status']['actions']+=1
        record={'time_ns':time.time_ns(),'round_id':self.round_id,'source':self.app['source'],'spinReq':body,'data':data,'balance':money(self.balance)}
        with (ROOT/'mock_runtime.jsonl').open('a') as f:f.write(json.dumps(record,ensure_ascii=False)+'\n')
        if done:self.active=None;self.index=0
        return answer
async def websocket_handler(request):
    ws=web.WebSocketResponse();await ws.prepare(request);state=Playback(request.app)
    await ws.send_str('0'+json.dumps({'sid':'LOCALMOCK_'+str(time.time_ns()),'upgrades':[],'pingInterval':20000,'pingTimeout':20000,'maxPayload':1000000}))
    async def heartbeat():
        while not ws.closed:
            await asyncio.sleep(20)
            if not ws.closed:await ws.send_str('2')
    task=asyncio.create_task(heartbeat())
    async def push(name,data):await ws.send_str('42'+json.dumps([name,data],ensure_ascii=False,separators=(',',':')))
    try:
        async for msg in ws:
            if msg.type!=WSMsgType.TEXT:continue
            frame=msg.data
            if frame=='3':continue
            if frame.startswith('40'):
                await ws.send_str('40'+json.dumps({'sid':'LOCALMOCK'}))
                await push('myData',request.app['init']['myData']);await push('onBalanceChange',{'currency':'USD','balance':money(state.balance)})
                for name in ['currencies','betsConfig','betsRanges']:await push(name,request.app['init'][name])
                continue
            if not frame.startswith('42'):continue
            start=frame.index('[');ackid=frame[2:start];event,body=loads(frame[start:])
            request.app['status']['last_request']={'event':event,'body':body}
            try:
                if event=='gameService':
                    action=body.get('action')
                    if action=='get-game-config':answer=[request.app['init']['config']]
                    elif action=='get-rates':answer=[request.app['init']['rates']]
                    elif action=='get-game-state':answer=[request.app['status'].get('last_result') if state.active else 'null']
                    elif action=='get-game-seeds':answer=request.app['init'].get('seeds',[{}])
                    elif action in ('bet','step','withdraw'):
                        answer=state.action(body)
                        if action=='bet' or answer[0].get('isFinished'):await push('onBalanceChange',{'currency':'USD','balance':money(state.balance)})
                    else:answer=[{'error':'Unsupported local action: '+str(action)}]
                elif event=='gameService-get-my-bets-history':answer=[state.history]
                elif event=='gameService-latencyTest':answer=[{'date':body.get('date')}]
                else:answer=[{'error':'Unsupported local event: '+event}]
            except (ValueError,KeyError,IndexError) as e:
                request.app['status']['last_error']=str(e);answer=[{'error':str(e)}]
            if ackid:await ws.send_str('43'+ackid+json.dumps(answer,ensure_ascii=False,separators=(',',':')))
    finally:task.cancel()
    return ws

BANNER='''<div id="localmock-banner" style="position:fixed;z-index:2147483647;top:0;left:0;background:#143728;color:#e5fff1;font:12px system-ui;padding:5px 10px;pointer-events:none">本機離線回放・模擬餘額・USD 0.12<br><span id="localmock-status"></span></div><script>setInterval(()=>fetch('/mock/status').then(r=>r.json()).then(s=>{document.querySelector('#localmock-status').textContent=(s.source||'math')+' '+(s.round_id||'')+' '+(s.next_request?'下一步 '+JSON.stringify(s.next_request):'可開新局')+(s.last_error?' | '+s.last_error:'')}),750);</script>'''
async def http_handler(request):
    app=request.app;path=request.path
    if path in ('/api/auth','/auth'):
        return web.json_response({'data':'LOCALMOCK_ONLY','bonuses':[],'isLobbyEnabled':False,'isPromoEnabled':False,'isMusicEnabled':False,'isSoundEnabled':False})
    if path=='/api/online-counter/v1/data':return web.json_response({'result':0})
    if path=='/mock/status':return web.json_response(app['status'])
    if path in ('/','/game','/index.html'):
        html=(STATIC/'index.html').read_text()
        html=re.sub(r'<link[^>]+(?:fonts\.googleapis\.com|fonts\.gstatic\.com)[^>]*>','',html)
        origin=f'http://127.0.0.1:{app["port"]}'
        env="<script>Object.assign(window.env,{VITE_API_ENDPOINT:"+json.dumps(origin)+",VITE_WS_ENDPOINT:"+json.dumps(origin)+",VITE_ASSETS_ENDPOINT:"+json.dumps(origin+"/remote-assets")+",VITE_TOLGEE_CDN:"+json.dumps(origin+"/i18n")+",LAUNCHDARKLY_KEY:'',VITE_SENTRY_DSN:'',VITE_SENTRY_URL:'',VITE_HJID:'0'});</script>"
        return web.Response(text=html.replace('</body>',env+BANNER+'</body>'),content_type='text/html')
    target=(STATIC/path.lstrip('/')).resolve()
    if not target.is_relative_to(STATIC.resolve()) or not target.is_file():
        app['status'].setdefault('missing_assets',[])
        if path not in app['status']['missing_assets']:app['status']['missing_assets'].append(path)
        raise web.HTTPNotFound()
    if target.suffix=='.js' and target.name.startswith('index.'):
        text=target.read_text().replace('P(u,c,p),I.hotjar.initialize({id:Number(r),sv:6}),I.hotjar.event("start_hotjar");','')
        return web.Response(text=text,content_type='application/javascript')
    if target.suffix=='.css':
        text=target.read_text()
        text=re.sub(r'@import\s*(?:url\([^;]+\)|[\"\'][^\"\']+[\"\'])\s*;', '', text)
        return web.Response(text=text,content_type='text/css')
    headers={}
    if target.name.endswith('.br'):
        mime=mimetypes.guess_type(str(target)[:-3])[0] or 'application/octet-stream'
        raw=target.read_bytes()
        decoded=raw.startswith((b'\x00asm',b'UnityWebData1.0',b'var unityFramework',b'function'))
        if not decoded:headers['Content-Encoding']='br'
        headers['Content-Type']=mime
        return web.Response(body=raw,headers=headers)
    else:mime=mimetypes.guess_type(str(target))[0] or 'application/octet-stream'
    headers['Content-Type']=mime
    return web.FileResponse(target,headers=headers)
@web.middleware
async def offline_headers(request,handler):
    response=await handler(request)
    if not isinstance(response,web.WebSocketResponse):
        response.headers.update({'Cache-Control':'no-store','Content-Security-Policy':"default-src 'self' data: blob:; connect-src 'self' data: blob: ws://127.0.0.1:*; script-src 'self' 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; media-src 'self' data: blob:; worker-src 'self' blob:; frame-src 'none'",'Cross-Origin-Opener-Policy':'same-origin','Cross-Origin-Embedder-Policy':'require-corp'})
    return response

def create_app(port=9121,source='math',math_dir=None,rounds=None):
    app=web.Application(middlewares=[offline_headers]);app['port']=port;app['source']=source;app['math_dir']=Path(math_dir) if math_dir else ROOT/'math';app['rounds']=set(rounds or [])
    app['init']=loads((ROOT/'replay_data/init.json').read_text());config=app['init']['config'];config['betConfig'].update(minBetAmount='0.12',maxBetAmount='0.12',defaultBetAmount='0.12',betPresets=['0.12'])
    app['init']['betsConfig']['USD'].update(config['betConfig'])
    app['init']['betsRanges']['USD']=['0.12','0.12']
    app['status']={'source':source,'actions':0,'round_id':None,'next_request':None,'note':'OFFLINE sample replay; no upstream HTTP/WebSocket client exists in this server.'}
    app.router.add_get('/io/',websocket_handler);app.router.add_route('*','/{path:.*}',http_handler)
    return app
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,default=9121);p.add_argument('--source',choices=['math','wire'],default='math');p.add_argument('--math-dir',type=Path);p.add_argument('--rounds',nargs='*');a=p.parse_args()
    print(f'Offline chicken-road-new-year: http://127.0.0.1:{a.port}/game?gameMode=chicken-road-new-year&operatorId=LOCALMOCK&authToken=LOCALMOCK&currency=USD&lang=en',flush=True)
    web.run_app(create_app(a.port,a.source,a.math_dir,a.rounds),host='127.0.0.1',port=a.port,access_log=None)
