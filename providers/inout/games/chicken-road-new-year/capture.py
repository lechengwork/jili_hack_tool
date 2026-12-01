#!/usr/bin/env python3
"""Explicit bounded capture for this selected official free demo; not called by replay."""
import sys,argparse,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from road_client import Demo,private
from live_export import export_session
CODE='chicken-road-new-year'
def capture(rounds,modes,steps):
 if not 1<=rounds<=10:raise ValueError('Explicit round limit 1..10')
 c=Demo(CODE)
 def call(body):
  x=c.request(body);r=export_session(c.session)
  if r['errors'] or r['conflicts']:raise ValueError('Export error/conflict: '+str(r))
  d=x['response'][0]
  if d.get('error'):raise ValueError('Refused action; do not retry uncertain operations')
  print(body['action'],r,flush=True);return d
 try:
  for i in range(rounds):
   d=call({'action':'bet','payload':{'betAmount':'0.120000000','currency':'USD','difficulty':modes[i%len(modes)]}})
   for line in range(steps):
    if d['isFinished']:break
    d=call({'action':'step','payload':{'lineNumber':line}})
   if not d['isFinished']:d=call({'action':'withdraw'})
   if not d['isFinished']:raise ValueError('Unfinished round')
   h=c.request({},event='gameService-get-my-bets-history');private(c.session/'history.private.json',json.dumps(h,ensure_ascii=False));print('HISTORY',export_session(c.session),flush=True)
 finally:c.close()
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rounds',type=int,required=True);p.add_argument('--modes',nargs='+',choices=['EASY','MEDIUM','HARD','DAREDEVIL'],default=['EASY']);p.add_argument('--max-steps',type=int,choices=[1,2,3],default=1);a=p.parse_args();capture(a.rounds,a.modes,a.max_steps)
