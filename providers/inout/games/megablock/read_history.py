#!/usr/bin/env python3
"""Resume the same demo login only to read its history; never sends play/step/payout."""
import json,threading,queue
from pathlib import Path
from urllib.parse import urlsplit,parse_qs,urlencode
import websocket
from demo_client import Demo,ROOT,private

def read(session):
    c=Demo.__new__(Demo);c.session=Path(session);c.seq=max(json.loads(l)['seq'] for l in (c.session/'exchanges.private.jsonl').read_text().splitlines());c.ack=0;c.events=[];c.frames=queue.Queue();c.lock=threading.Lock();c.closed=False;c.plays=10
    q={k:v[0] for k,v in parse_qs(urlsplit((c.session/'launch_url.private').read_text()).query).items()}
    token=json.loads((c.session/'auth_response.private.json').read_text())['result']
    query=urlencode(dict(gameMode='megablock',operatorId=q['operatorId'],Authorization=token,EIO=4,transport='websocket'))
    c.ws=websocket.create_connection('wss://game-api-v2.inout.games/io/?'+query,origin='https://megablock.inout.games',timeout=30)
    try:
        frame=c.ws.recv();c.record('recv',frame);assert frame.startswith('0');c.send('40'+json.dumps({'token':token}))
        while True:
            frame=c.ws.recv();c.record('recv',frame)
            if frame.startswith('40'):break
        threading.Thread(target=c.reader,daemon=True).start()
        state=c.request({'action':'get-game-state'})
        private(c.session/'game_state.private.json',json.dumps(state,ensure_ascii=False,indent=2))
        print('Game state',json.dumps(state['response'],ensure_ascii=False))
        history=c.request({},event='gameService-get-my-bets-history')
        private(c.session/'history.private.json',json.dumps(history,ensure_ascii=False,indent=2))
        print('History rows',len(history['response'][0]))
    finally:c.close()
if __name__=='__main__':
    import sys;read(sys.argv[1])
