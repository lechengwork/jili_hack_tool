#!/usr/bin/env python3
"""Offline Limbo+ replay: local assets and captured math, no upstream requests."""
import argparse
import copy
import hashlib
import importlib.util
import json
import re
import threading
import time
import uuid
from decimal import Decimal
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl

ROOT = Path(__file__).resolve().parent
GAME = ROOT / 'games/ar1limboplus'
spec = importlib.util.spec_from_file_location('limbo_math', GAME / 'math_adapter.py')
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)
LOCAL_UA = 'PP-Local-Mock/1.0'


def prepare_page():
    """Sanitize the source frame once; never publish authenticated HTML."""
    source = GAME / 'sessions' / (GAME / 'sessions/latest.txt').read_text().strip() / 'game.html'
    text = source.read_text()
    match = re.search(r"gameConfig:\s*'([^']+)'", text)
    config = json.loads(match.group(1))
    original_mgckey = config['mgckey']
    config['mgckey'] = 'LOCALMOCK'
    config['sessionKeyV2'] = ['LOCALMOCK_CONTEXT']
    for key in ['mid', 'cid', 'epid']:
        config[key] = '0'
    for key in ['statisticsURL', 'HISTORY', 'replaySystemUrl', 'LOGOUT', 'RELOAD_BALANCE',
                'RELOAD_JACKPOT', 'SETTINGS', 'REGULATION']:
        if key in config:
            config[key] = ''
    text = text[:match.start(1)] + json.dumps(config, ensure_ascii=False, separators=(',', ':')) + text[match.end(1):]
    text = text.replace(original_mgckey, 'LOCALMOCK')
    # No residual credential material is allowed in the reusable page.
    if any(value in text for value in ['AUTHTOKEN@', '~SESSION@']):
        raise ValueError('Authenticated data remains in replay page')
    target = GAME / 'replay_data/game.html'
    target.parent.mkdir(exist_ok=True)
    target.write_text(text)
    return target


def rewrite(data, base, hosts, build=False):
    text = data.decode('utf-8')
    for host in hosts:
        text = text.replace('https://' + host, base + '/p/' + host)
        text = text.replace('http://' + host, base + '/p/' + host)
    if build:
        prefix = "win['_5'+'86']=eval(atob("
        if prefix not in text:
            raise ValueError('Unrecognized client binding reader')
        start = text.index(prefix)
        end = text.index(')),win[', start) + 2
        text = text[:start] + "win['_5'+'86']=" + json.dumps(LOCAL_UA) + text[end:]
        # Only the explicit local placeholder uses a synthetic, non-auth context.
        # Actual result payloads remain plain PP form data and use the adapter.
        text += '''\n;(function(){
          var C=window['_0x6a7365']; if(!C)throw new Error('Local scene context constructor missing');
          var original=C.prototype.decrypt;
          C.prototype.decrypt=function(value){
            if(value==='LOCALMOCK_CONTEXT')return Array.from(new TextEncoder().encode(JSON.stringify({
              serverHostname:'',serverSeconds:Math.floor(Date.now()/1000),userAgent:'PP-Local-Mock/1.0'
            })));
            return original.apply(this,arguments);
          };
          console.info('PP local scene context ready; no upstream credentials');
        })();'''
    return text.encode()


class Replay:
    def __init__(self, rounds=None, source='math', math_dir=None):
        self.source = source
        self.rounds = rounds
        self.math_dir = Path(math_dir) if math_dir else GAME / 'math'
        self.lock = threading.RLock()
        self.clients = {}
        self.init = json.loads((GAME / 'replay_data/init.json').read_text())
        self.manifest = json.loads((GAME / 'static/manifest.json').read_text())
        self.hosts = {urlsplit(u).hostname for u in self.manifest}
        self.hosts.add('zf758.prerelease-env.biz')
        self.page = GAME / 'replay_data/game.html'
        self.load_rounds()

    def load_rounds(self):
        paths = [self.math_dir / (rid + '.json') for rid in self.rounds] if self.rounds else sorted(self.math_dir.glob('*.json'))
        result = []
        for path in paths:
            template = json.loads((GAME / 'wire' / path.name).read_text())
            if self.source == 'math':
                doc = json.loads(path.read_text())
            else:
                req = {e['key']:e['value'] for e in template['request']['entries'] if e['key'] not in adapter.SECRET_FIELDS}
                doc = {'schema_version':1, 'round_id':path.stem, 'currency':'IDR', 'spinReq':req,
                       'data':{e['key']:e['value'] for e in template['response']['entries']}}
                if 'settlement_response' in template:
                    doc['settlement'] = {'spinReq':{e['key']:e['value'] for e in template['settlement_request']['entries'] if e['key'] not in adapter.SECRET_FIELDS},
                                         'data':{e['key']:e['value'] for e in template['settlement_response']['entries']}}
            adapter.from_math(doc, template)
            if doc['data'].get('na') == 'c' and 'settlement' not in doc:
                raise ValueError(f'Missing settlement for {doc["round_id"]}')
            result.append((doc, template))
        if not result:
            raise ValueError('No replay rounds')
        return result

    def new_client(self):
        balance = Decimal(str(self.init['data']['balance']))
        return {'balance':balance, 'opening':balance, 'cursor':{}, 'pending':None, 'played':0, 'seen':{}}

    @staticmethod
    def money(value):
        return Decimal(str(value))

    def transport(self, values, template, request, state):
        values = copy.deepcopy(values)
        for key in ['index', 'counter']:
            if key in values:
                values[key] = int(request[key]) + (1 if key == 'counter' else 0)
        if 'stime' in values:
            values['stime'] = int(time.time()*1000)
        for key in ['balance', 'balance_cash']:
            if key in values:
                values[key] = float(state['balance'])
        if 'balance_bonus' in values:
            values['balance_bonus'] = 0
        if 'ntp' in values:
            values['ntp'] = float(state['balance']-state['opening'])
        return adapter.encode_wire(values, template)

    def handle(self, request, client):
        with self.lock:
            state = self.clients.setdefault(client, self.new_client())
            if any(not request.get(k,'').isdigit() for k in ['index','counter']):
                raise ValueError('Invalid request sequencing')
            cache_key = tuple(sorted((k,v) for k,v in request.items() if k not in ('mgckey','repeat')))
            if cache_key in state['seen']:
                return state['seen'][cache_key]
            def completed(payload):
                state['seen'][cache_key] = payload
                return payload
            action = request.get('action')
            if request.get('symbol') != 'ar1limboplus':
                raise ValueError('Unsupported game')
            if action == 'doInit':
                self.clients[client] = state = self.new_client()
                return completed(self.transport(self.init['data'], self.init['template'], request, state))
            if action in ('doBet', 'doPlay'):
                if state['pending']:
                    raise ValueError('Collect the pending round first')
                pool = [(doc, template) for doc, template in self.load_rounds()
                        if all(str(doc['spinReq'].get(k)) == str(adapter.typed(k,request.get(k,''))) for k in ['action','c','l','inp'])]
                if not pool:
                    raise ValueError('No captured sample for this exact action/c/l/inp')
                signature = tuple(request.get(k) for k in ['action','c','l','inp'])
                cursor = state['cursor'].get(signature,0)
                doc, template = pool[cursor % len(pool)]
                bet = self.money(doc['spinReq']['c']) * self.money(doc['spinReq']['l'])
                if state['balance'] < bet:
                    raise ValueError('Insufficient local mock balance')
                state['balance'] -= bet
                win = self.money(doc['data']['tw'])
                if doc['data']['na'] == 'c':
                    state['pending'] = {'doc':copy.deepcopy(doc), 'template':template, 'win':win}
                else:
                    state['balance'] += win
                state['cursor'][signature] = cursor+1
                state['played'] += 1
                return completed(self.transport(doc['data'], template['response'], request, state))
            if action == 'doCollect':
                pending = state['pending']
                if not pending:
                    raise ValueError('No pending round')
                settlement = pending['doc']['settlement']
                state['balance'] += pending['win']
                response = self.transport(settlement['data'], pending['template']['settlement_response'], request, state)
                state['pending'] = None
                return completed(response)
            raise ValueError('Unsupported mock action')


def handler_for(replay):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_):
            pass

        def send(self,status,data,content_type,cookie=None):
            self.send_response(status)
            self.send_header('Content-Type',content_type)
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Security-Policy',"default-src 'self' data: blob:; connect-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; media-src 'self' blob: data:; frame-src 'none'; object-src 'none'")
            if cookie:
                self.send_header('Set-Cookie',f'PP_MOCK_SESSION={cookie}; HttpOnly; SameSite=Strict; Path=/')
            self.end_headers()
            try:self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError):pass

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get('Content-Length','0')))
            if urlsplit(self.path).path.endswith('/gameService'):
                cookies = SimpleCookie(self.headers.get('Cookie',''))
                client = cookies['PP_MOCK_SESSION'].value if 'PP_MOCK_SESSION' in cookies else uuid.uuid4().hex
                try:
                    request = dict(parse_qsl(body.decode()))
                    context = request.get('mgckey', '')
                    if re.fullmatch(r'LOCALMOCK_[a-f0-9]{32}', context):
                        client = context[10:]
                    result = replay.handle(request,client)
                    print(f'[local] {request.get("action")} index={request.get("index")} played={replay.clients[client]["played"]}',flush=True)
                    self.send(200,result,'text/plain; charset=utf-8',client)
                except (ValueError,KeyError,TypeError) as error:
                    self.send(400,json.dumps({'error':str(error)}).encode(),'application/json')
                return
            # Non-game peripheral requests are local no-op only.
            if self.path.startswith(('/gs2c/','/p/','/noop')):
                self.send(200,b'{}','application/json')
                return
            self.send(404,b'Not found','text/plain')

        def do_GET(self):
            base=f'http://127.0.0.1:{self.server.server_port}'
            if urlsplit(self.path).path in ('/','/game'):
                page=rewrite(replay.page.read_bytes(),base,replay.hosts)
                page=page.replace(b'"LOCALMOCK"',('"LOCALMOCK_'+uuid.uuid4().hex+'"').encode())
                banner=b'<div style="position:fixed;top:0;left:0;z-index:2147483647;background:#123a2c;color:#fff;font:12px sans-serif;padding:5px 10px;pointer-events:none">Limbo+ \xe6\x9c\xac\xe6\xa9\x9f\xe5\x9b\x9e\xe6\x94\xbe \xc2\xb7 \xe6\xa8\xa1\xe6\x93\xac\xe9\xa4\x98\xe9\xa1\x8d</div>'
                page=re.sub(rb'(<body\b[^>]*>)',lambda m:m.group(1)+banner,page,count=1)
                self.send(200,page,'text/html; charset=utf-8')
                return
            if self.path=='/status':
                self.send(200,json.dumps({'mode':'offline_replay','source':replay.source,'rounds':len(replay.load_rounds()),'upstream_requests':0}).encode(),'application/json')
                return
            if self.path.startswith('/p/'):
                host,_,path=self.path[3:].partition('/')
                url='https://'+host+'/'+path
                item=replay.manifest.get(url)
                if not item:
                    # Requests may omit a stable revision query (styles/fonts).
                    matches=[v for u,v in replay.manifest.items() if urlsplit(u).netloc==host and urlsplit(u).path==urlsplit('/'+path).path]
                    if len(matches)==1:item=matches[0]
                if item:
                    data=(GAME/'static/objects'/item['sha256']).read_bytes()
                    if hashlib.sha256(data).hexdigest()!=item['sha256']:
                        self.send(500,b'Asset hash mismatch','text/plain');return
                    content_type=item['content_type']
                    if any(v in content_type for v in ['javascript','json','text/css','html']):
                        try:data=rewrite(data,base,replay.hosts,build=urlsplit('/'+path).path.endswith('/build.js'))
                        except UnicodeDecodeError:pass
                    self.send(200,data,content_type);return
                if '/gameService' not in path and not '/common/' in path:
                    self.send(200,b'{}','application/json');return
            if self.path.startswith('/webc/'):
                self.send(200,b'','text/javascript');return
            self.send(404,b'Local asset not captured','text/plain')
    return Handler


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('code',nargs='?',default='ar1limboplus',choices=['ar1limboplus'])
    parser.add_argument('--source',choices=['math','wire'],default='math')
    parser.add_argument('--rounds',help='Comma-separated original round IDs')
    parser.add_argument('--math-dir',type=Path,help='Alternate editable math directory')
    parser.add_argument('--port',type=int,default=9094)
    parser.add_argument('--prepare',action='store_true',help='Sanitize the captured game page for offline use')
    args=parser.parse_args()
    if args.prepare:
        print(prepare_page());return
    replay=Replay(args.rounds.split(',') if args.rounds else None,args.source,args.math_dir)
    server=ThreadingHTTPServer(('127.0.0.1',args.port),handler_for(replay))
    print(f'Limbo+ OFFLINE {args.source} replay → http://127.0.0.1:{server.server_port}/game',flush=True)
    print('No upstream requests. Math reloaded before each local bet. Ctrl+C stops.',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()


if __name__=='__main__':main()
