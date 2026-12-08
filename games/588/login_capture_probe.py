"""Prepare a fresh THB first-packet diagnostic; no browser or wager is started."""
import hashlib,json,os,sys,uuid,shutil,signal,ctypes,threading,time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
import requests
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
sys.path.insert(0,str(ROOT))
import jili_login
from capture_profile import launch_profile

def private_json(path,value):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:json.dump(value,f,ensure_ascii=False)

def prepare():
    jili_login.CONFIG_PATH=HERE/'capture_config.thb.local.json'
    launch=jili_login.login('588',verbose=False);launch['capture_currency']='THB'
    pending=HERE/'pending_launch.local.json'
    if pending.exists():pending.unlink()
    private_json(pending,launch)
    profile=launch_profile(launch)
    session=HERE/'webcap'/(datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]);session.mkdir(parents=True,mode=0o700)
    launch['capture_session']=str(session);private_json(session/'launch.local.json',launch);private_json(session/'source.json',profile)
    bootstrap=json.loads((HERE/'analysis/bootstrap_thb_validation.json').read_text());sdk=json.loads((HERE/'analysis/sdk_sources.json').read_text());proof=json.loads((HERE/'analysis/codec_schema_validation.json').read_text())
    if not proof.get('ok') or bootstrap['origin']!=profile['origin']:raise ValueError('Unverified source cache')
    manifest={**bootstrap['files'],**sdk['files']}
    # Revalidate current entry and game carrier; a different version fails closed.
    for relative in ['fullhouse9/index.html','fullhouse9/assets/game/index.074e9.js']:
        r=requests.get(profile['origin']+'/'+relative,timeout=25);r.raise_for_status()
        if urlsplit(r.url).hostname!=profile['document_host'] or hashlib.sha256(r.content).hexdigest()!=manifest[relative]['sha256']:
            raise ValueError('Current frontend changed; refresh sources before capture')
    for relative,item in manifest.items():
        source=(HERE/'capture_static_thb' if (HERE/'capture_static_thb').is_dir() else HERE/'static')/relative
        if hashlib.sha256(source.read_bytes()).hexdigest()!=item['sha256']:raise ValueError('Source cache hash mismatch')
        target=session/'static'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    # Honor this fresh launch's actual remoteVersion instead of assuming the default.
    base=profile['sdk_base_path']
    def fetch(relative):
        r=requests.get(profile['origin']+'/'+relative,timeout=25)
        r.raise_for_status()
        if urlsplit(r.url).hostname!=profile['document_host'] or len(r.content)>32*1024**2:
            raise ValueError('Unexpected SDK source response')
        target=session/'static'/relative;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(r.content)
        manifest[relative]={'url':profile['origin']+'/'+relative,'bytes':len(r.content),'sha256':hashlib.sha256(r.content).hexdigest(),'mime':r.headers.get('Content-Type')}
        return r.content
    versions=json.loads(fetch(base+'/assets/versions.json'))
    version=versions.get('bundle.js','')
    import re
    if not re.fullmatch(r'[A-Za-z0-9_-]+',version):raise ValueError('Invalid SDK bundle version')
    fetch(base+'/src/chunks/bundle.'+version+'.js')
    reused=[]
    previous_file=HERE/'login_session.local.json'
    if previous_file.exists():
        previous=Path(json.loads(previous_file.read_text())['capture_session']).resolve()
        if previous.parent==HERE/'webcap' and previous!=session and (previous/'frontend_refresh.json').exists():
            old=json.loads((previous/'frontend_refresh.json').read_text())
            guards=['fullhouse9/index.html','fullhouse9/assets/game/index.074e9.js',base+'/assets/versions.json']
            same_build=old.get('origin')==profile['origin'] and all(old.get('files',{}).get(path,{}).get('sha256')==manifest[path]['sha256'] for path in guards)
            journal=previous/'asset_sources.jsonl'
            if same_build and journal.exists():
                unique={}
                for line in journal.read_text().splitlines():
                    item=json.loads(line)
                    if item.get('origin')==profile['origin']:unique[item['path']]=item
                for relative,item in unique.items():
                    if '..' in Path(relative).parts or not re.search(r'\.[0-9a-f]{5,}(?:[./]|$)',relative):continue
                    if not relative.startswith(('fullhouse9/',base+'/')):continue
                    source=(previous/'static'/relative).resolve();target=(session/'static'/relative).resolve()
                    if previous/'static' not in source.parents or session/'static' not in target.parents or target.exists():continue
                    if hashlib.sha256(source.read_bytes()).hexdigest()!=item['sha256']:raise ValueError('Verified source cache hash mismatch')
                    target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
                    reused.append({**item,'cache_source_session':previous.name})
                if reused:
                    with (session/'asset_sources.jsonl').open('a') as f:
                        for item in reused:f.write(json.dumps(item)+'\n')
    private_json(session/'frontend_refresh.json',{'origin':profile['origin'],'files':manifest,'verified_cached_asset_count':len(reused),'mode':'diagnostic-first-packet','full_application_schema_verified':False,'complete_asset_audit':False})
    pending=HERE/('login_session.'+uuid.uuid4().hex+'.local.json');private_json(pending,launch);pending.replace(HERE/'login_session.local.json')
    (HERE/'pending_launch.local.json').unlink(missing_ok=True)
    print('588 THB diagnostic prepared; fresh independent session='+str(session),flush=True)
if __name__=='__main__':
    signal.alarm(150)
    libproc=ctypes.CDLL('/usr/lib/libproc.dylib',use_errno=True)
    def monitor():
        while True:
            buf=ctypes.create_string_buffer(256)
            n=libproc.proc_pidinfo(os.getpid(),4,0,buf,len(buf))
            if n<16 or ctypes.c_uint64.from_buffer(buf,8).value>512*1024**2:os._exit(137)
            time.sleep(.25)
    threading.Thread(target=monitor,daemon=True).start()
    prepare()
