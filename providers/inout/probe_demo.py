#!/usr/bin/env python3
"""Create a fresh official free-demo session and read initialization; no play commands."""
import json,subprocess,time,hashlib
from pathlib import Path
from datetime import datetime
from urllib.parse import urlsplit,parse_qs,urlencode
import websocket
ROOT=Path(__file__).resolve().parent/'games/megablock'
LAUNCH='https://api.inout.games/api/launch?gameMode=megablock&operatorId=ee2013ed-e1f0-4d6e-97d2-f36619e2eb52&currency=USD&lang=en'
def private(p,b):
    p.write_bytes(b if isinstance(b,bytes) else b.encode());p.chmod(0o600)
def probe():
    session=ROOT/'sessions'/datetime.now().astimezone().strftime('%Y%m%dT%H%M%S%z');session.mkdir(parents=True,mode=0o700)
    p=subprocess.run(['curl','-fsSL','--max-time','40',LAUNCH,'-o',str(session/'launch.html'),'-w','%{url_effective}'],capture_output=True,check=True)
    final=p.stdout.decode();private(session/'launch_url.private',final)
    q={k:v[0] for k,v in parse_qs(urlsplit(final).query).items()}
    assert q['gameMode']=='megablock' and q['currency']=='USD'
    body={'operator':q['operatorId'],'auth_token':q['authToken'],'currency':q['currency'],'game_mode':q['gameMode']}
    raw=subprocess.check_output(['curl','-fsSL','--max-time','40','https://api.inout.games/api/auth','-H','Content-Type: application/json','--data-binary','@-'],input=json.dumps(body).encode())
    private(session/'auth_response.private.json',raw);d=json.loads(raw)
    assert d.get('success') is True and isinstance(d.get('result'),str),'Demo auth failed'
    token=d['result'];query=urlencode(dict(gameMode='megablock',operatorId=q['operatorId'],Authorization=token,EIO=4,transport='websocket'))
    ws=websocket.create_connection('wss://game-api-v2.inout.games/io/?'+query,origin='https://megablock.inout.games',timeout=15)
    seq=0;events=[]
    def record(direction,frame):
        nonlocal seq
        seq+=1
        with (session/'exchanges.private.jsonl').open('a') as f:f.write(json.dumps({'seq':seq,'time_ns':time.time_ns(),'direction':direction,'text':frame})+'\n')
        (session/'exchanges.private.jsonl').chmod(0o600)
    def send(frame):record('send',frame);ws.send(frame)
    try:
        deadline=time.monotonic()+15;connected=False;pending={}
        while time.monotonic()<deadline:
            frame=ws.recv();record('recv',frame)
            if frame.startswith('0'):send('40'+json.dumps({'token':token}))
            elif frame=='2':send('3')
            elif frame.startswith('40') and not connected:
                connected=True
                for i,action in enumerate(['get-game-config','get-rates'],1):
                    send('42'+str(i)+json.dumps(['gameService',{'action':action}],separators=(',',':')));pending[str(i)]=action
            elif frame.startswith('42'):
                start=frame.index('[');event=json.loads(frame[start:]);events.append(event)
            elif frame.startswith('43'):
                start=frame.index('[');key=frame[2:start];events.append(['ack',pending.get(key,key),json.loads(frame[start:])]);pending.pop(key,None)
                if not pending:break
        private(session/'initialization.private.json',json.dumps(events,ensure_ascii=False,indent=2))
        (ROOT/'sessions/latest.txt').write_text(session.name)
        report={'game_mode':'megablock','currency':'USD','source':'official free Demo button','launch_host':urlsplit(final).hostname,'auth_success':True,'socket_connected':connected,'observed_events':[e[0] for e in events],'game_results':0,'note':'Initialization only; no play, step or payout sent.'}
        (ROOT/'initialization_validation.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report));print('session',session.name)
    finally:ws.close()
if __name__=='__main__':probe()
