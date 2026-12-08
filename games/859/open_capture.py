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
    ap.add_argument('--session',type=Path,help='Require this exact isolated session')
    args=ap.parse_args()
    if args.wait_for_new_login:
        old_launch=HERE/'login_session.local.json'
        previous=json.loads(old_launch.read_text())['capture_session'] if old_launch.exists() else None
        ready=HERE/'capture_browser_ready.local.json'
        ready.touch(mode=0o600,exist_ok=True);ready.chmod(0o600)
        ready.write_text(json.dumps({'pid':os.getpid(),'previous_session':previous,'started_at':datetime.now().astimezone().isoformat()})+'\n')
        print('859 browser ready; waiting for a NEW login and confirmed VPN (max 900s)',flush=True)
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
    if args.session and args.session.resolve()!=Path(result['capture_session']).resolve():
        raise ValueError('Explicit capture session mismatch')
    session=Path((HERE/'current_session.txt').read_text().strip())
    if session.resolve()!=Path(result['capture_session']).resolve():
        raise ValueError('Capture server/login session mismatch')
    profile=Path(args.profile).resolve() if args.profile else session/'chrome-profile'
    (session/'chrome_profile.txt').write_text(str(profile)+'\n')
    chrome_log=(session/'chrome_stderr.log').open('ab')
    process=subprocess.Popen([
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        '--user-data-dir='+str(profile),
        '--host-resolver-rules=MAP '+validated['document_host']+' 127.0.0.1:8859',
        '--new-window','--disable-quic','--no-first-run','--no-default-browser-check',
        '--disable-background-networking','--js-flags=--max-old-space-size=512',
        '--disable-features=ChromeWhatsNewUI',result['game_url'],
    ],stdout=subprocess.DEVNULL,stderr=chrome_log,start_new_session=True)
    (session/'chrome.pid').write_text(str(process.pid)+'\n')
    receipt={'task':'859 live UAT capture browser','started_at':datetime.now().astimezone().isoformat(),
             'pid':process.pid,'pgid':process.pid,'profile':str(profile),'timeout_seconds':900,
             'memory_limit_bytes':3*1024**3,'cwd':str(HERE.parent.parent),'peak_resident_bytes':0}
    (session/'browser_run.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print('Fortune Garuda 500 JACKPOT capture Chrome pid=%s player=%s; certificate validation enabled' % (process.pid,result['player_id']),flush=True)
    def stop(signum,frame):raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)
    close_reason='browser-exited-or-capture-manager-stopped'
    last_receipt=0
    try:
        deadline=time.monotonic()+900
        while process.poll() is None:
            if time.monotonic()>deadline:raise subprocess.TimeoutExpired('859 capture Chrome',900)
            usage=subprocess.check_output(['/bin/ps','-axo','pgid=,rss='],text=True)
            total=sum(int(row.split()[1])*1024 for row in usage.splitlines() if len(row.split())==2 and int(row.split()[0])==process.pid)
            receipt['peak_resident_bytes']=max(total,receipt['peak_resident_bytes'])
            if time.monotonic()-last_receipt>=5:
                (session/'browser_run.json').write_text(json.dumps(receipt,indent=2)+'\n');last_receipt=time.monotonic()
            if total>receipt['memory_limit_bytes']:
                close_reason='browser-process-group-memory-limit'
                raise RuntimeError('Capture browser memory limit exceeded')
            try:process.wait(timeout=1)
            except subprocess.TimeoutExpired:pass
    except KeyboardInterrupt:close_reason='capture-stop-signal'
    except subprocess.TimeoutExpired:close_reason='900-second-browser-timeout'
    finally:
        def live_members():
            usage=subprocess.check_output(['/bin/ps','-axo','pgid=,stat='],text=True)
            return any(len(parts:=row.split())==2 and int(parts[0])==process.pid and 'Z' not in parts[1] for row in usage.splitlines())
        if live_members():
            try:os.killpg(process.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            except PermissionError:
                if live_members():raise
        try:process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=5)
        chrome_log.close()
        receipt['close_reason']=close_reason
        receipt['no_live_group_members']=not live_members()
        (session/'browser_closed.json').write_text(json.dumps({'pid':process.pid,'exit_code':process.returncode})+'\n')
        receipt.update(stopped_at=datetime.now().astimezone().isoformat(),exit_code=process.returncode)
        (session/'browser_run.json').write_text(json.dumps(receipt,indent=2)+'\n')
