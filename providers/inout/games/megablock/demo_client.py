"""MegaBlock official free demo only. This module never starts a round by itself."""
import json,subprocess,time,threading,queue
from pathlib import Path
from datetime import datetime
from urllib.parse import urlsplit,parse_qs,urlencode
import websocket
ROOT=Path(__file__).resolve().parent
LAUNCH='https://api.inout.games/api/launch?gameMode=megablock&operatorId=ee2013ed-e1f0-4d6e-97d2-f36619e2eb52&currency=USD&lang=en'
def private(p,b):
    p.write_bytes(b if isinstance(b,bytes) else b.encode());p.chmod(0o600)
class Demo:
    def __init__(self):
        self.session=ROOT/'sessions'/datetime.now().astimezone().strftime('%Y%m%dT%H%M%S%f%z');self.session.mkdir(parents=True,mode=0o700)
        self.seq=0;self.ack=0;self.events=[];self.frames=queue.Queue();self.lock=threading.Lock();self.closed=False;self.plays=0
        p=subprocess.run(['curl','-fsSL','--max-time','40',LAUNCH,'-o',str(self.session/'launch.html'),'-w','%{url_effective}'],capture_output=True,check=True)
        final=p.stdout.decode();private(self.session/'launch_url.private',final)
        q={k:v[0] for k,v in parse_qs(urlsplit(final).query).items()}
        assert urlsplit(final).hostname=='megablock.inout.games' and q['gameMode']=='megablock' and q['currency']=='USD'
        body={'operator':q['operatorId'],'auth_token':q['authToken'],'currency':q['currency'],'game_mode':q['gameMode']}
        private(self.session/'auth_request.private.json',json.dumps(body))
        manifest=json.loads((ROOT/'static/manifest.json').read_text());api=manifest['endpoints']['api'].rstrip('/')
        assert api=='https://api.inout.games'
        raw=subprocess.check_output(['curl','-fsSL','--max-time','40',api+'/api/auth','-H','Content-Type: application/json','--data-binary','@-'],input=json.dumps(body).encode())
        private(self.session/'auth_response.private.json',raw);d=json.loads(raw)
        assert d.get('success') is True and isinstance(d.get('result'),str),'Demo auth failed'
        token=d['result'];query=urlencode(dict(gameMode='megablock',operatorId=q['operatorId'],Authorization=token,EIO=4,transport='websocket'))
        host=manifest['endpoints']['ws'];assert host=='wss://game-api-v2.inout.games'
        self.ws=websocket.create_connection(host+'/io/?'+query,origin='https://megablock.inout.games',timeout=35)
        frame=self.ws.recv();self.record('recv',frame);assert frame.startswith('0')
        self.send('40'+json.dumps({'token':token}))
        while True:
            frame=self.ws.recv();self.record('recv',frame)
            if frame.startswith('40'):break
        threading.Thread(target=self.reader,daemon=True).start()
        (ROOT/'sessions/latest.txt').write_text(self.session.name)
        self.config=self.request({'action':'get-game-config'})
        self.rates=self.request({'action':'get-rates'})
        private(self.session/'configuration.private.json',json.dumps({'config':self.config,'rates':self.rates}))
    def record(self,direction,frame):
        with self.lock:
            self.seq+=1;p=self.session/'exchanges.private.jsonl'
            with p.open('a') as f:f.write(json.dumps({'seq':self.seq,'time_ns':time.time_ns(),'direction':direction,'text':frame})+'\n')
            p.chmod(0o600);return self.seq
    def send(self,frame):
        seq=self.record('send',frame);self.ws.send(frame);return seq
    def reader(self):
        try:
            while not self.closed:
                frame=self.ws.recv()
                if not frame:raise EOFError('socket closed')
                seq=self.record('recv',frame)
                if frame=='2':self.send('3');continue
                if frame.startswith('42'):
                    start=frame.index('[');self.events.append({'seq':seq,'event':json.loads(frame[start:])})
                self.frames.put((seq,frame))
        except Exception as e:
            if not self.closed:self.frames.put(e)
    def request(self,body,event='gameService'):
        if body.get('action')=='play':
            if self.plays>=10:raise ValueError('Authorized limit: 10 play attempts')
            self.plays+=1
            if body.get('payload',{}).get('currency')!='USD':raise ValueError('Demo currency mismatch')
        self.ack+=1;key=str(self.ack)
        req=json.dumps([event,body],ensure_ascii=False,separators=(',',':'))
        send_seq=self.send('42'+key+req)
        deadline=time.monotonic()+30
        while time.monotonic()<deadline:
            item=self.frames.get(timeout=max(.1,deadline-time.monotonic()))
            if isinstance(item,Exception):raise item
            seq,frame=item
            if frame.startswith('43'+key+'['):
                raw=frame[2+len(key):];data=json.loads(raw)
                exchange={'request_json':req,'response_json':raw,'response':data,'request_sequence':send_seq,'sequence':seq,'session':self.session.name}
                with (self.session/'application.private.jsonl').open('a') as f:f.write(json.dumps(exchange,ensure_ascii=False)+'\n')
                (self.session/'application.private.jsonl').chmod(0o600)
                return exchange
        raise TimeoutError('ACK not received; do not retry an uncertain game operation')
    def close(self):
        self.closed=True
        private(self.session/'events.private.json',json.dumps(self.events,ensure_ascii=False,indent=2))
        self.ws.close()
