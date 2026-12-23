"""Route validation and fresh source-only preparation for the requested THB batch."""
import hashlib,json,os,sys,uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import requests
ROOT=Path(__file__).resolve().parent.parent
GAMES={859:('fg5jp',8859),644:('gme',8644)}

def launch_profile(launch,gid):
    entry,port=GAMES[gid]
    if launch.get('game_id')!='111'+str(gid).zfill(6) or launch.get('player_id')!='player001' or launch.get('capture_currency')!='THB':raise ValueError('Unexpected requested THB account/game')
    u=urlsplit(launch['game_url']);q=parse_qs(u.query)
    if u.scheme!='https' or u.hostname!='uat-wbgame.jlfafafa3.com' or u.port not in (None,443) or u.username or u.password or u.path!='/'+entry+'/' or q.get('gameID')!=[str(gid)]:raise ValueError('Unexpected requested game document route')
    expected={'be':('uat-wbwebapi.jlfafafa2.com',),'gs':('uat-wbslot-fd.jlfafafa1.com',),'domain_platform':('uat-wbslot-platform.jlfafafa3.com','uat-platform.jlfafafa3.com')};hosts={}
    for key,allowed in expected.items():
        values=q.get(key,[])
        if len(values)!=1 or values[0][::-1] not in allowed:raise ValueError('Unexpected routing field: '+key)
        hosts[key]=values[0][::-1]
    return {'provider_game_id':gid,'aggregate_game_id':launch['game_id'],'player_id':'player001','expected_currency':'THB','actual_currency':None,'brand':'jili','document_host':u.hostname,'backend_host':hosts['be'],'game_host':hosts['gs'],'platform_host':hosts['domain_platform'],'origin':'https://'+u.hostname,'entry_path':u.path,'capture_port':port,'mode':'original source/runtime codec preparation; no math schema assumed'}

def private_json(path,value):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:json.dump(value,f,ensure_ascii=False)

def prepare(gid,require_codec=False):
    sys.path.insert(0,str(ROOT));import jili_login
    here=ROOT/'games'/str(gid);jili_login.CONFIG_PATH=here/'capture_config.thb.local.json'
    launch=jili_login.login(str(gid),verbose=False);launch['capture_currency']='THB'
    pending=here/('pending_launch.'+uuid.uuid4().hex+'.local.json');private_json(pending,launch)
    profile=launch_profile(launch,gid)
    if gid in (644,859):
        # Both moved to new Cocos/SDK builds. Resolve each fresh entry rather
        # than copying the archived December 3 bootstrap into a new login.
        session=here/'webcap'/(datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]);session.mkdir(parents=True,mode=0o700)
        launch['capture_session']=str(session)
        private_json(session/'launch.local.json',launch);private_json(session/'source.json',profile)
        sys.path.insert(0,str(here))
        from refresh_capture_assets import refresh
        report=refresh(launch)
        if require_codec:
            # Stop here, before VPN and Chrome, when upstream has changed again.
            from capture_codec import configure_codec
            configure_codec(session)
        target=here/('login_session.'+uuid.uuid4().hex+'.local.json');private_json(target,launch);target.replace(here/'login_session.local.json');pending.unlink()
        print(str(gid)+' fresh THB source prepared; main='+report['main_version']+'; '+str(session),flush=True)
        return
    cache=json.loads((here/'analysis/bootstrap_thb_validation.json').read_text());static=here/'capture_static_thb'
    if not static.is_dir():static=here/'static'
    if cache.get('origin')!=profile['origin'] or cache.get('entry_path')!=profile['entry_path']:raise ValueError('Prepared sources differ from fresh launch')
    carriers=[p for p in cache['files'] if '/assets/main/index.' in p and p.endswith('.js')]
    if len(carriers)!=1:raise ValueError('Main source carrier unresolved')
    entry=profile['entry_path'].lstrip('/')+'index.html'
    for relative in [entry,carriers[0]]:
        url=profile['origin']+profile['entry_path'] if relative==entry else profile['origin']+'/'+relative
        r=requests.get(url,timeout=25);r.raise_for_status()
        if urlsplit(r.url).hostname!=profile['document_host'] or hashlib.sha256(r.content).hexdigest()!=cache['files'][relative]['sha256']:raise ValueError('Current source build changed; refresh before capture')
    session=here/'webcap'/(datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]);session.mkdir(parents=True,mode=0o700);launch['capture_session']=str(session)
    private_json(session/'launch.local.json',launch);private_json(session/'source.json',profile)
    import shutil
    for relative,item in cache['files'].items():
        source=(static/relative).resolve();target=(session/'static'/relative).resolve()
        if static.resolve() not in source.parents or (session/'static').resolve() not in target.parents:raise ValueError('Invalid cache path')
        if hashlib.sha256(source.read_bytes()).hexdigest()!=item['sha256']:raise ValueError('Original source cache hash mismatch')
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    # Reuse only public same-build bytes, after refreshing independent SDK version
    # manifests. This reduces loading time without reusing a URL, key or profile.
    reused={}
    for previous in sorted((here/'webcap').iterdir(),reverse=True):
        if previous==session or not (previous/'asset_sources.jsonl').is_file():continue
        oldroot=previous/'static';oldmain=oldroot/carriers[0]
        if not oldmain.is_file() or hashlib.sha256(oldmain.read_bytes()).hexdigest()!=cache['files'][carriers[0]]['sha256']:continue
        oldsource=previous/'source.json'
        if not oldsource.is_file() or json.loads(oldsource.read_text()).get('origin')!=profile['origin']:continue
        manifests=list(oldroot.glob('**/versions.json'))
        if not manifests:continue
        same=True
        for file in manifests:
            relative=file.relative_to(oldroot).as_posix();r=requests.get(profile['origin']+'/'+relative,timeout=15);r.raise_for_status()
            if urlsplit(r.url).hostname!=profile['document_host'] or r.content!=file.read_bytes():same=False;break
        if not same:continue
        for line in (previous/'asset_sources.jsonl').read_text().splitlines():
            item=json.loads(line);relative=item['path']
            if item.get('origin')!=profile['origin'] or relative.startswith('/') or '..' in Path(relative).parts or '?' in relative:continue
            source=(oldroot/relative).resolve();target=(session/'static'/relative).resolve()
            if oldroot.resolve() not in source.parents or (session/'static').resolve() not in target.parents:raise ValueError('Invalid public cache path')
            if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest()!=item['sha256']:continue
            if target.exists():continue
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
            reused[relative]={**item,'cache_source_session':previous.name}
        break
    files={**cache['files'],**reused}
    private_json(session/'frontend_refresh.json',{'origin':profile['origin'],'files':files,'reused_public_files':len(reused),'mode':'source/runtime codec preparation','full_application_schema_verified':False,'complete_asset_audit':False})
    target=here/('login_session.'+uuid.uuid4().hex+'.local.json');private_json(target,launch);target.replace(here/'login_session.local.json');pending.unlink()
    print(str(gid)+' fresh THB source probe prepared; '+str(session),flush=True)
