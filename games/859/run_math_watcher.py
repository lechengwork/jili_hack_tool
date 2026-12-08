"""Bounded single-worker exporter; stops with capture, manager loss or hard deadline."""
import argparse,json,os,signal,subprocess,sys,time
from datetime import datetime
from pathlib import Path
HERE=Path(__file__).resolve().parent

def run(session):
    session=session.resolve()
    if session.parent!=HERE/'webcap':raise ValueError('Unexpected session')
    source=json.loads((session/'oneclick_run.json').read_text());deadline=source.get('hard_deadline_epoch',datetime.fromisoformat(source['started_at']).timestamp()+source['hard_timeout_seconds'])
    remaining=max(0,int(deadline-time.time()))
    if remaining<1:raise ValueError('Capture deadline already expired')
    def interrupted(signum,frame):raise KeyboardInterrupt
    for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGALRM]:signal.signal(sig,interrupted)
    signal.alarm(remaining)
    record={'task':'859 passive immediate math','started_at':datetime.now().astimezone().isoformat(),'cwd':str(HERE.parent.parent),'log':str(session/'live_math.log'),'timeout_seconds':remaining,'memory_limit_bytes':512*1024**2,'concurrency':1,'upstream':False,'manager_pid':os.getpid(),'hard_deadline_epoch':deadline}
    with (session/'live_math.log').open('a') as log:
      proc=subprocess.Popen([sys.executable,'-B','-u',str(HERE/'watch_live_math.py'),'--session',str(session),'--manager-pid',str(os.getpid())],cwd=HERE.parent.parent,stdout=log,stderr=log,start_new_session=True)
      record.update(pid=proc.pid,pgid=proc.pid)
      receipt=session/'math_watcher_run.json';receipt.write_text(json.dumps(record,indent=2)+'\n')
      print('859 math watcher started pid='+str(proc.pid)+'; remaining='+str(remaining)+'s',flush=True)
      try:
       while proc.poll() is None and time.time()<deadline and not (session/'stop').exists():
        rows=subprocess.check_output(['/bin/ps','-axo','pgid=,rss='],text=True)
        rss=sum(int(p[1])*1024 for row in rows.splitlines() if len(p:=row.split())==2 and int(p[0])==proc.pid)
        record['peak_resident_bytes']=max(rss,record.get('peak_resident_bytes',0))
        if rss>record['memory_limit_bytes']:raise RuntimeError('Math watcher process group exceeded 512MiB')
        time.sleep(.5)
      except KeyboardInterrupt:pass
      finally:
        if proc.poll() is None:
            try:os.killpg(proc.pid,signal.SIGTERM)
            except ProcessLookupError:pass
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=3)
        record.update(stopped_at=datetime.now().astimezone().isoformat(),exit_code=proc.returncode)
        rows=subprocess.check_output(['/bin/ps','-axo','pgid=,stat='],text=True)
        record['no_live_group_members']=not any(len(p:=row.split())==2 and int(p[0])==proc.pid and 'Z' not in p[1] for row in rows.splitlines())
        receipt.write_text(json.dumps(record,indent=2)+'\n');signal.alarm(0)
        print('859 math watcher stopped; no live children='+str(record['no_live_group_members']),flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--session',required=True,type=Path);args=ap.parse_args();run(args.session)
