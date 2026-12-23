#!/usr/bin/env python3
"""Bounded one-click entry for the 2026-12-03 THB batch.

588 supports verified immediate math and its first-packet diagnostic. Games whose
adapters are not ready fail before any VPN/login mutation.
"""
import argparse, hashlib, json, os, re, shutil, signal, subprocess, sys, time, unicodedata
from datetime import datetime
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
PY=ROOT/'.venv/bin/python'
VPN=os.environ.get('VPN_UUID','E2416E2B-51EA-4569-B4D9-49A7665E5BC2')

def now():return datetime.now().astimezone().isoformat()
def write(path,value):
    temporary=path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');temporary.replace(path)
def command(args,timeout=10):
    return subprocess.run(args,cwd=ROOT,capture_output=True,text=True,timeout=timeout,check=True).stdout

def identity(pid):
    try:return command(['/bin/ps','-p',str(pid),'-o','lstart=,pgid=,command=']).strip()
    except (subprocess.SubprocessError,OSError):return None

def resources():
    text=command(['/usr/bin/vm_stat']);size=int(re.search(r'page size of (\d+) bytes',text)[1]);pages={k:int(v) for k,v in re.findall(r'^([^:]+):\s+(\d+)\.',text,re.M)}
    available=sum(pages.get(k,0) for k in ['Pages free','Pages inactive','Pages speculative'])*size
    return {'estimated_available_bytes':available,'available_formula':'free+inactive+speculative pages','swap':command(['/usr/sbin/sysctl','vm.swapusage']).strip()}

def active_captures():
    lines=command(['/bin/ps','-axo','pid=,command=']).splitlines()
    markers=['/capture_server.py','/capture_probe_server.py','/run_capture_server.py','/run_capture_probe.py']
    return [line for line in lines if '/jili_hack_tool/' in line and any(marker in line for marker in markers)]

def restore_vpn_if_idle(record):
    if record.get('vpn_initial_state')!='Disconnected':return 'initial connection preserved'
    try:
        if active_captures():return 'left untouched: another capture is active'
        command(['/usr/sbin/scutil','--nc','stop',VPN])
        return 'disconnected after owned capture cleanup'
    except Exception as error:
        return 'left untouched: idle state could not be verified ('+type(error).__name__+')'

def cleanup_owned(session,record):
    here=session.parent.parent
    if here.parent!=ROOT/'games' or here.name not in ('588','859','644') or session.parent!=here/'webcap':raise ValueError('Unexpected cleanup session')
    (session/'stop').touch()
    actions=[];trusted=set(record.get('_trusted_groups',[]))
    expected={
      'server_launcher':str(here/'run_capture_probe.py'),
      'verified_server_launcher':str(here/'run_capture_server.py'),
      'browser_launcher':str(here/'open_capture.py'),
    }
    candidates=[]
    for key,fragment in expected.items():
        if record.get(key+'_pid'):candidates.append((record[key+'_pid'],fragment,str(session)))
    receipt=session/'run_receipt.json'
    if receipt.exists():
        try:candidates.append((json.loads(receipt.read_text())['pid'],str(here/('capture_probe_server.py' if record.get('mode','').startswith('raw') else 'capture_server.py')),str(session)))
        except (OSError,ValueError,KeyError):pass
    chrome=session/'chrome.pid'
    if chrome.exists():
        try:candidates.append((int(chrome.read_text()),'Google Chrome','--user-data-dir='+str(session/'chrome-profile')))
        except (OSError,ValueError):pass
    def discover():
        # Recover the small spawn/receipt race using this session's exact marker.
        for line in command(['/bin/ps','-axo','pid=,pgid=,command=']).splitlines():
            parts=line.strip().split(None,2)
            if len(parts)!=3 or parts[0]!=parts[1]:continue
            pid=int(parts[0]);cmd=parts[2]
            for fragment in [*expected.values(),str(here/'capture_probe_server.py'),str(here/'capture_server.py')]:
                if fragment in cmd and str(session) in cmd:candidates.append((pid,fragment,str(session)))
            marker='--user-data-dir='+str(session/'chrome-profile')
            if 'Google Chrome' in cmd and marker in cmd:candidates.append((pid,'Google Chrome',marker))
        return list(dict.fromkeys(candidates))
    for sig in [signal.SIGTERM,signal.SIGKILL]:
        candidates=discover()
        live_groups=set()
        for row in command(['/bin/ps','-axo','pgid=,stat=']).splitlines():
            parts=row.split()
            if len(parts)==2 and 'Z' not in parts[1]:live_groups.add(int(parts[0]))
        for pid,fragment,marker in candidates:
            if pid not in live_groups:continue
            line=identity(pid)
            if not line and pid not in trusted:continue
            if pid not in trusted and (fragment not in line or marker not in line):
                actions.append({'pid':pid,'status':'identity mismatch; untouched'});continue
            try:
                if pid not in trusted and os.getpgid(pid)!=pid:
                    actions.append({'pid':pid,'status':'unexpected process group; untouched'});continue
                trusted.add(pid)
                os.killpg(pid,sig);actions.append({'pid':pid,'signal':sig.name})
            except ProcessLookupError:pass
            except PermissionError:actions.append({'pid':pid,'status':'group signal denied; verify remaining processes'})
        if sig==signal.SIGTERM:time.sleep(2)
    group_ids={pid for pid,_,_ in candidates};groups=[]
    for line in command(['/bin/ps','-axo','pgid=,stat=']).splitlines():
        parts=line.split()
        if len(parts)==2 and int(parts[0]) in group_ids and 'Z' not in parts[1]:groups.append(int(parts[0]))
    groups=sorted(set(groups))
    removed=[]
    for relative in ['Default/Cache','Default/Code Cache','Default/GPUCache','GPUCache','GraphiteDawnCache','ShaderCache','GrShaderCache']:
        cache=session/'chrome-profile'/relative
        if cache.is_dir() and not cache.is_symlink() and (session/'chrome-profile').resolve() in cache.resolve().parents:
            try:shutil.rmtree(cache);removed.append(relative)
            except OSError:actions.append({'cache':relative,'status':'cleanup failed; preserved'})
    return {'stopped_at':now(),'actions':actions,'remaining_process_groups':groups,'removed_rebuildable_caches':removed}

def guardian(session,owner):
    # An independent process survives a terminal or orchestrator disconnect.
    here=session.parent.parent
    if here.parent!=ROOT/'games' or here.name not in ('588','859','644'):raise ValueError('Unexpected guardian session')
    path=session/'oneclick_run.json'
    fallback_deadline=time.time()+900;record={};trusted=set()
    while True:
        try:
            record=json.loads(path.read_text())
            probes=[]
            for key,fragment in [('server_launcher',str(here/'run_capture_probe.py')),('browser_launcher',str(here/'open_capture.py')),('verified_server_launcher',str(here/'run_capture_server.py'))]:
                if record.get(key+'_pid'):probes.append((record[key+'_pid'],fragment,str(session)))
            if (session/'chrome.pid').exists():
                probes.append((int((session/'chrome.pid').read_text()),'Google Chrome','--user-data-dir='+str(session/'chrome-profile')))
            if (session/'run_receipt.json').exists():
                probes.append((json.loads((session/'run_receipt.json').read_text())['pid'],str(here/('capture_probe_server.py' if record.get('mode','').startswith('raw') else 'capture_server.py')),str(session)))
            for pid,fragment,marker in probes:
                line=identity(pid)
                if line and fragment in line and marker in line and os.getpgid(pid)==pid:trusted.add(pid)
            expired=time.time()>=record.get('hard_deadline_epoch',datetime.fromisoformat(record['started_at']).timestamp()+record.get('hard_timeout_seconds',900))
            if expired or record.get('owner_finished') or identity(owner)!=record['owner_identity'] or (session/'stop').exists():break
        except (OSError,ValueError,KeyError):
            if time.time()>=fallback_deadline or identity(owner) is None:break
            time.sleep(.25);continue
        time.sleep(.5)
    record['_trusted_groups']=list(trusted)
    result=cleanup_owned(session,record)
    try:result['resources_after']=resources()
    except Exception as e:result['resources_after_error']=type(e).__name__
    result['vpn_cleanup']=restore_vpn_if_idle(record)
    write(session/'guardian_cleanup.json',result)
    print(here.name+' independent guardian cleanup complete',flush=True)

def country(expected,deadline):
    import requests
    last={}
    while time.monotonic()<deadline:
        try:
            r=requests.get('https://ipinfo.io/json',timeout=5);r.raise_for_status();data=r.json();last={k:data.get(k) for k in ('country','city','region')}
            city=unicodedata.normalize('NFKD',str(last.get('city',''))).encode('ascii','ignore').decode().lower()
            if last.get('country')==expected and (expected!='BR' or 'sao paulo' in city):return last
        except requests.RequestException:pass
        time.sleep(2)
    raise RuntimeError('VPN exit verification failed: '+json.dumps(last,ensure_ascii=False))

def connect_brazil(deadline,progress):
    # The first tunnel start after a Surfshark update can stay down; the exit
    # is still verified as Sao Paulo before any browser opens.
    for attempt in (1,2):
        command(['/usr/sbin/scutil','--nc','start',VPN])
        try:return country('BR',min(deadline,time.monotonic()+(40 if attempt==1 else 75)))
        except RuntimeError:
            if attempt==2:raise
            progress('[3] Brazil exit not reached; restarting the VPN once')
            command(['/usr/sbin/scutil','--nc','stop',VPN]);time.sleep(4)

def launch(gid,probe):
    if gid not in (588,859,644) and not probe:
        raise RuntimeError(str(gid)+' full capture is not ready: game-specific full-payload schema/adapter required.')
    if not probe and not (ROOT/'games'/str(gid)/'analysis/first_spin_validation.json').exists():
        raise RuntimeError(str(gid)+' full-payload verification required before capture')
    os.umask(0o077)
    here=ROOT/'games'/str(gid);before=resources()
    if before['estimated_available_bytes']<4*1024**3:raise RuntimeError('Need 4 GiB available before starting server and Chrome')
    if active_captures():raise RuntimeError('Another capture is active; leave it untouched and coordinate first')
    state=command(['/usr/sbin/scutil','--nc','status',VPN]).splitlines()[0]
    session=None;record=None;guard=None;logs=[];workers=[]
    (here/'webcap').mkdir(parents=True,exist_ok=True)
    run_name='oneclick-'+str(os.getpid())+'-'+str(time.time_ns())
    phase_path=here/'webcap'/(run_name+'.json');log_path=here/'webcap'/(run_name+'.log')
    phase_log=open(log_path,'w')
    phase_record={'task':str(gid)+' THB one-click preparation/capture','started_at':now(),'pid':os.getpid(),'pgid':os.getpgid(os.getpid()),'cwd':str(ROOT),'timeout_seconds':900,'concurrency':1,'server_memory_limit_bytes':512*1024**2,'chrome_memory_limit_bytes':3*1024**3,'resources_before':before,'log':str(log_path),'status':'running'}
    write(phase_path,phase_record)
    def progress(message):
        print(message,flush=True);phase_log.write(now()+' '+message+'\n');phase_log.flush()
    def interrupted(signum,frame):raise KeyboardInterrupt
    for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGALRM]:signal.signal(sig,interrupted)
    signal.alarm(900)
    deadline=time.monotonic()+900
    try:
        progress('[1] VPN off; verifying TW exit')
        if active_captures():raise RuntimeError('Another capture appeared; VPN left untouched')
        command(['/usr/sbin/scutil','--nc','stop',VPN]);tw=country('TW',time.monotonic()+75)
        progress('[2] New '+str(gid)+' THB URL + isolated source verification')
        env={**os.environ,'LOGIN_RETRIES':'1'}
        result=subprocess.run([str(PY),'-B',str(here/('login_capture_probe.py' if probe else 'login_capture.py'))],cwd=ROOT,env=env,capture_output=True,text=True,timeout=150)
        if result.returncode:raise RuntimeError(str(gid)+' preparation failed; no old URL reused: '+result.stderr[-600:].split('?')[0])
        launch_data=json.loads((here/'login_session.local.json').read_text());session=Path(launch_data['capture_session']).resolve()
        if session.parent!=here/'webcap':raise ValueError('Unexpected session path')
        record={'task':str(gid)+' THB one-click diagnostic' if probe else str(gid)+' THB one-click capture','started_at':now(),'owner_pid':os.getpid(),'owner_identity':identity(os.getpid()),'cwd':str(ROOT),'session':str(session),'hard_timeout_seconds':900,'hard_deadline_monotonic':deadline,'hard_deadline_epoch':time.time()+max(0,deadline-time.monotonic()),'concurrency':1,'server_memory_limit_bytes':512*1024**2,'chrome_memory_limit_bytes':3*1024**3,'resources_before':before,'vpn_initial_state':state,'tw_exit':tw,'mode':'raw first-packet diagnostic; math not published' if probe else 'immediate verified math','owner_finished':False}
        write(session/'oneclick_run.json',record)
        g= open(session/'guardian.log','a');logs.append(g)
        guard=subprocess.Popen([str(PY),'-B',str(Path(__file__).resolve()),'--guard',str(session),str(os.getpid())],cwd=ROOT,stdout=g,stderr=g,start_new_session=True)
        record['guardian_pid']=guard.pid
        f=open(session/'server_manager.log','a');logs.append(f)
        server=subprocess.Popen([str(PY),'-B','-u',str(here/('run_capture_probe.py' if probe else 'run_capture_server.py')),'--session',str(session)],cwd=ROOT,stdout=f,stderr=f,start_new_session=True)
        workers.append(server)
        record['server_launcher_pid' if probe else 'verified_server_launcher_pid']=server.pid;write(session/'oneclick_run.json',record)
        started=time.monotonic()
        while time.monotonic()-started<20:
            if server.poll() is not None:raise RuntimeError('Capture server exited; see '+str(session/'server.log'))
            if (here/'current_session.txt').exists() and (here/'current_session.txt').read_text().strip()==str(session):break
            time.sleep(.25)
        else:raise RuntimeError('Capture server readiness timeout')
        progress('[3] VPN on; verifying Brazil / Sao Paulo')
        record['br_exit']=connect_brazil(deadline,progress);write(session/'oneclick_run.json',record)
        (session/'vpn_ready').touch()
        f=open(session/'browser_manager.log','a');logs.append(f)
        browser=subprocess.Popen([str(PY),'-B','-u',str(here/'open_capture.py'),'--session',str(session)],cwd=ROOT,stdout=f,stderr=f,start_new_session=True)
        workers.append(browser)
        record['browser_launcher_pid']=browser.pid;write(session/'oneclick_run.json',record)
        progress('[4] Dedicated '+str(gid)+' Chrome launching; mode='+('diagnostic' if probe else 'immediate math')+'; session='+str(session))
        while time.monotonic()<deadline and server.poll() is None and browser.poll() is None and not (session/'stop').exists():time.sleep(.5)
    finally:
        if session and record:
            record.update(owner_finished=True,finished_at=now());write(session/'oneclick_run.json',record)
            (session/'stop').touch()
            if guard:
                try:guard.wait(timeout=15)
                except subprocess.TimeoutExpired:write(session/'owner_cleanup.json',cleanup_owned(session,record))
        for worker in workers:
            try:worker.wait(timeout=3)
            except subprocess.TimeoutExpired:pass
        if session and record:
            verification=cleanup_owned(session,record)
            verification['resources_after']=resources()
            write(session/'owner_cleanup.json',verification)
        for f in logs:f.close()
        phase_record['vpn_cleanup']=restore_vpn_if_idle({'vpn_initial_state':state})
        signal.alarm(0)
        phase_record.update(status='stopped',finished_at=now(),session=str(session) if session else None)
        try:phase_record['resources_after']=resources()
        except Exception:pass
        write(phase_path,phase_record)
        progress(str(gid)+' one-click run stopped; owned resources cleaned up')
        phase_log.close()

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--guard':guardian(Path(sys.argv[2]),int(sys.argv[3]))
    else:
        ap=argparse.ArgumentParser();ap.add_argument('game_id',type=int,choices=[859,644,588]);ap.add_argument('--probe',action='store_true');args=ap.parse_args()
        try:launch(args.game_id,args.probe)
        except KeyboardInterrupt:pass
        except Exception as e:print(type(e).__name__+': '+str(e),file=sys.stderr);sys.exit(1)
