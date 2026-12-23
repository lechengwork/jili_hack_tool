"""Prepare a fresh THB capture; no browser or wager is started.

Every login resolves the current upstream entry itself. A new upstream build is
fetched, never replaced by an archived one; math needs a codec verified for it.
"""
import json,os,sys,uuid,signal,ctypes,threading,time
from datetime import datetime
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
import jili_login
from capture_profile import launch_profile
from refresh_capture_assets import refresh

def private_json(path,value):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:json.dump(value,f,ensure_ascii=False)

def prepare(require_codec=True):
    jili_login.CONFIG_PATH=HERE/'capture_config.thb.local.json'
    launch=jili_login.login('588',verbose=False);launch['capture_currency']='THB'
    pending=HERE/('pending_launch.'+uuid.uuid4().hex+'.local.json');private_json(pending,launch)
    profile=launch_profile(launch)
    session=HERE/'webcap'/(datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]);session.mkdir(parents=True,mode=0o700)
    launch['capture_session']=str(session)
    private_json(session/'launch.local.json',launch);private_json(session/'source.json',profile)
    report=refresh(launch)
    if require_codec:
        # Stop here, before VPN and Chrome, when upstream has changed again.
        from capture_codec import configure_codec
        configure_codec(session)
    target=HERE/('login_session.'+uuid.uuid4().hex+'.local.json');private_json(target,launch);target.replace(HERE/'login_session.local.json');pending.unlink()
    print('588 THB '+('capture' if require_codec else 'source probe')+' prepared; main='+report['main_version']+' game='+report['game_version']+'; session='+str(session),flush=True)

def main(require_codec=True):
    signal.alarm(150)
    libproc=ctypes.CDLL('/usr/lib/libproc.dylib',use_errno=True)
    def monitor():
        while True:
            buf=ctypes.create_string_buffer(256)
            n=libproc.proc_pidinfo(os.getpid(),4,0,buf,len(buf))
            if n<16 or ctypes.c_uint64.from_buffer(buf,8).value>512*1024**2:os._exit(137)
            time.sleep(.25)
    threading.Thread(target=monitor,daemon=True).start()
    prepare(require_codec)

if __name__=='__main__':main()
