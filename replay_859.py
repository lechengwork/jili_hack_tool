#!/usr/bin/env python3
"""Bounded offline Fortune Garuda 500 JACKPOT replay; no VPN, real account, hosts or TLS changes."""
import argparse,subprocess,sys,uuid
from datetime import datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parent
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--source',choices=['math','wire'],default='math');parser.add_argument('--port',type=int,default=8860);parser.add_argument('--rounds',default='');parser.add_argument('--math-dir');parser.add_argument('--no-browser',action='store_true');parser.add_argument('--timeout',type=int,default=900);args=parser.parse_args()
 run=ROOT/'games/859/replay/runs'/('view-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]);run.parent.mkdir(parents=True,exist_ok=True)
 command=[sys.executable,'-B',str(ROOT/'games/859/replay_session.py'),'--run-dir',str(run),'--source',args.source,'--port',str(args.port),'--rounds',args.rounds]
 if args.math_dir:command+=['--math-dir',str(Path(args.math_dir).resolve())]
 if args.no_browser:command+=['--no-browser']
 else:command+=['--hostname','uat-wbgame.jlfafafa3.com']
 print('859 offline replay evidence: '+str(run),flush=True)
 raise SystemExit(subprocess.call([sys.executable,'-B',str(ROOT/'routex/bounded_local.py'),'--task','859 local replay '+args.source,'--run-dir',str(run),'--timeout',str(args.timeout),'--memory-mib','512' if args.no_browser else '3584','--']+command))
