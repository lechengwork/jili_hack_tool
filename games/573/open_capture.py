#!/usr/bin/env python3
"""Open a dedicated capture profile. Browser certificate checks remain enabled."""
import json
import argparse
from pathlib import Path
import subprocess
import os
import signal
import time
from datetime import datetime
from capture_profile import launch_profile
from urllib.parse import urlsplit,parse_qs

HERE=Path(__file__).resolve().parent
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--profile',help='Reuse an existing capture profile after its Chrome exits')
    ap.add_argument('--wait-for-new-login',action='store_true',help='Signal ready and wait for a fresh login/server/VPN readiness marker')
    ap.add_argument('--memory-limit-mib',type=int,default=2560,help='Aggregate Chrome process-group RSS limit, 512..4096 MiB (default 2560)')
    ap.add_argument('--timeout-seconds',type=int,default=900,help='Browser hard timeout, 60..3600 seconds')
    args=ap.parse_args()
    if not 512 <= args.memory_limit_mib <= 4096:
        ap.error('--memory-limit-mib must be between 512 and 4096')
    if not 60 <= args.timeout_seconds <= 3600:
        ap.error('--timeout-seconds must be between 60 and 3600')
    if args.wait_for_new_login:
        old_launch=HERE/'login_session.local.json'
        previous=json.loads(old_launch.read_text())['capture_session'] if old_launch.exists() else None
        ready=HERE/'capture_browser_ready.local.json'
        ready.touch(mode=0o600,exist_ok=True);ready.chmod(0o600)
        ready.write_text(json.dumps({'pid':os.getpid(),'previous_session':previous,'started_at':datetime.now().astimezone().isoformat()})+'\n')
        print('573 browser ready; waiting for a NEW login and confirmed VPN (max 900s)',flush=True)
        deadline=time.monotonic()+900
        while time.monotonic()<deadline:
            try:
                candidate=json.loads((HERE/'login_session.local.json').read_text())
                current=Path(candidate['capture_session'])
                if str(current)!=previous and (current/'vpn_ready').exists() and (HERE/'current_session.txt').read_text().strip()==str(current):break
            except (OSError,ValueError,KeyError):pass
            time.sleep(.5)
        else:raise RuntimeError('Fresh login readiness timed out; no browser launched')
        ready.unlink(missing_ok=True)
    result=json.loads((HERE/'login_session.local.json').read_text())
    validated=launch_profile(result)
    session=Path((HERE/'current_session.txt').read_text().strip())
    if session.resolve()!=Path(result['capture_session']).resolve():
        raise ValueError('Capture server/login session mismatch')
    profile=Path(args.profile).resolve() if args.profile else session/'chrome-profile'
    (session/'chrome_profile.txt').write_text(str(profile)+'\n')
    process=subprocess.Popen([
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        '--user-data-dir='+str(profile),
        '--host-resolver-rules=MAP '+validated['document_host']+' 127.0.0.1:8573',
        '--disable-quic','--no-first-run','--no-default-browser-check',
        '--disable-background-networking','--js-flags=--max-old-space-size=512',
        '--disable-features=ChromeWhatsNewUI',result['game_url'],
    ],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    (session/'chrome.pid').write_text(str(process.pid)+'\n')
    receipt={'task':'573 live UAT capture browser','started_at':datetime.now().astimezone().isoformat(),
             'pid':process.pid,'pgid':process.pid,'profile':str(profile),'timeout_seconds':args.timeout_seconds,
             'memory_limit_bytes':args.memory_limit_mib*1024**2,'cwd':str(HERE.parent.parent),'peak_resident_bytes':0}
    (session/'browser_run.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print('Lucky Coin 2 capture Chrome pid=%s player=%s; certificate validation enabled' % (process.pid,result['player_id']),flush=True)
    def stop(signum,frame):raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)
    try:
        deadline=time.monotonic()+args.timeout_seconds
        while process.poll() is None:
            if time.monotonic()>deadline:
                receipt['stop_reason']='hard_timeout'
                raise subprocess.TimeoutExpired('573 capture Chrome',args.timeout_seconds)
            usage=subprocess.check_output(['/bin/ps','-axo','pgid=,rss='],text=True)
            total=sum(int(row.split()[1])*1024 for row in usage.splitlines() if len(row.split())==2 and int(row.split()[0])==process.pid)
            receipt['peak_resident_bytes']=max(total,receipt['peak_resident_bytes'])
            if total>receipt['memory_limit_bytes']:
                receipt['stop_reason']='memory_limit_exceeded'
                raise RuntimeError('Capture browser memory limit exceeded')
            try:process.wait(timeout=1)
            except subprocess.TimeoutExpired:pass
    except (KeyboardInterrupt,subprocess.TimeoutExpired):pass
    finally:
        receipt.setdefault('stop_reason','browser_exited' if process.poll() is not None else 'launcher_interrupted_or_failed')
        try:os.killpg(process.pid,signal.SIGTERM)
        except ProcessLookupError:pass
        try:process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=5)
        (session/'browser_closed.json').write_text(json.dumps({'pid':process.pid,'exit_code':process.returncode})+'\n')
        receipt.update(stopped_at=datetime.now().astimezone().isoformat(),exit_code=process.returncode)
        (session/'browser_run.json').write_text(json.dumps(receipt,indent=2)+'\n')
