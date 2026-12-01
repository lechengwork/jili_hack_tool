#!/usr/bin/env python3
"""Explicitly start a bounded MegaBlock official free-demo capture."""
import argparse,json
from demo_client import Demo,private
from live_export import export_session

def capture(rounds,modes,max_steps):
    if not 1<=rounds<=10:raise ValueError('Limit 1..10 rounds per explicitly invoked capture')
    c=Demo()
    def call(body):
        out=c.request(body);r=export_session(c.session)
        if r['errors'] or r['conflicts']:raise ValueError('Export error/conflict: '+str(r))
        d=out['response'][0]
        if d.get('error'):raise ValueError('Game refused; do not silently retry: '+str(d))
        print(json.dumps({'action':body['action'],'status':d['status'],'math_rounds':r['rounds'],'complete':r['complete']}),flush=True)
        return d
    try:
        for i in range(rounds):
            d=call({'action':'play','payload':{'amount':0.12,'currency':'USD','value':{'difficulty':modes[i%len(modes)]}}})
            for line in range(max_steps):
                if d['isFinished']:break
                d=call({'action':'step','payload':{'lineNumber':line}})
            if not d['isFinished']:d=call({'action':'payout'})
            if not d['isFinished']:raise ValueError('Round not complete')
            h=c.request({},event='gameService-get-my-bets-history');private(c.session/'history.private.json',json.dumps(h,ensure_ascii=False,indent=2))
            print('HISTORY',export_session(c.session),flush=True)
    finally:c.close()
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rounds',type=int,required=True);p.add_argument('--modes',nargs='+',choices=['EASY','MEDIUM','HARD','DAREDEVIL'],default=['EASY']);p.add_argument('--max-steps',type=int,choices=[1,2,3],default=1);a=p.parse_args();capture(a.rounds,a.modes,a.max_steps)
