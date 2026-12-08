"""Fetch exact versioned Cocos import containers; never infer native extensions.

Single worker, 300-second process-group deadline, 512MiB group RSS ceiling.
Every publication is atomic and preserves existing bytes. No browser or VPN use.
"""
import argparse, hashlib, json, os, signal, struct, subprocess, sys, tempfile, time
from datetime import datetime
from pathlib import Path
import urllib.parse, urllib.request
import requests
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/'routex'))
from texture_variants import expand_uuid
ROOT=HERE/'static'
REPORT=HERE/'import_repairs.json'
LOG=HERE/'import_repairs.log'
RUN=HERE/'import_repair_run.json'
NATIVE=False
ORIGIN='https://uat-wbgame.jlfafafa3.com/'

def now():return datetime.now().astimezone().isoformat()
def save(path,value):
    tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');tmp.replace(path)
def import_plans():
    rows=json.loads((HERE/'asset_validation_initial.json').read_text())['declarations'];result={}
    for row in rows:
        if row['kind']=='native' or row['status']!='missing':continue
        config=json.loads((ROOT/row['config']).read_text());uid=row.get('uuid') or row.get('pack');version=row.get('version')
        if not uid or not version:continue
        canonical=[expand_uuid(value) for value in config['uuids']]
        index=canonical.index(expand_uuid(uid)) if expand_uuid(uid) in canonical else None
        extensions=[ext for ext,ids in config.get('extensionMap',{}).items() if index is not None and (index in ids or str(index) in ids)]
        ext=extensions[0] if len(extensions)==1 else '.json' if not extensions else None
        if ext not in ('.json','.cconb'):continue
        original_extension=ext;rewrite=None
        if ext=='.cconb':
            engine=ROOT/'fg5jp/cocos-js/_virtual_cc-CHL0DISL.js'
            code=engine.read_text()
            if 't.replace(".cconb",".bin")' not in code:raise ValueError('Original CCON downloader rewrite unresolved')
            rewrite={'engine':engine.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(engine.read_bytes()).hexdigest(),'operation':'original Cocos downloader prefers .cconb -> .bin, then .cconb fallback'}
            ext='.bin'
        prefix=row.get('expected_prefix') or (Path(row['bundle'])/config.get('importBase','import')/uid[:2]/(uid+'.'+version)).as_posix()
        target=prefix+ext
        if (ROOT/target).resolve().is_relative_to(ROOT.resolve()) is False:raise ValueError('escaped root')
        result[target]={'target':target,'config':row['config'],'uuid':uid,'version':version,'extension':ext,'original_extension':original_extension,'downloader_rewrite_evidence':rewrite,'method':'original config UUID/revision, extensionMap/default JSON and source-proven Cocos download path'}
    return list(result.values())
def native_plans():
    from repair_asset_gaps import native_metadata
    result={}
    for file in ROOT.glob('**/config.*.json'):
        config=json.loads(file.read_text());metadata=native_metadata(file.parent,config,ROOT)
        versions=config.get('versions',{}).get('native',[])
        for index,version in zip(versions[::2],versions[1::2]):
            uid=expand_uuid(config['uuids'][int(index)])
            prefix=file.parent/config.get('nativeBase','native')/uid[:2]/(uid+'.'+version)
            for record in metadata.get(uid,[]):
                name=record.get('native_name');suffix=(name if name.startswith('.') else '/'+name) if name else record['extension']
                target=str(prefix.relative_to(ROOT))+suffix
                if not (ROOT/target).resolve().is_relative_to(ROOT.resolve()):raise ValueError('escaped native root')
                result[target]={'target':target,'config':file.relative_to(ROOT).as_posix(),'uuid':uid,'version':version,'extension':Path(target).suffix,'method':'exact original UUID/revision and native filename or image format metadata',**record}
    return sorted(result.values(),key=lambda row:(row['version']!='9926e',row['target']))
plans=import_plans
def worker(owner):
    # Independent hard stop remains armed even if the supervising terminal dies.
    signal.alarm(295);deadline=time.time()+290
    old=json.loads(REPORT.read_text()) if REPORT.exists() else {}
    network=requests.Session();network.headers['User-Agent']='Mozilla/5.0'
    current_plans=plans();targets={r['target'] for r in current_plans}
    outcomes={r['target']:r for r in old.get('outcomes',[]) if r['target'] in targets}
    report={'task':'859 exact original '+('native' if NATIVE else 'import')+' restoration','started_at':now(),'pid':os.getpid(),'pgid':os.getpgid(0),'timeout_seconds':300,'concurrency':1,'memory_limit_bytes':512*1024**2,'outcomes':[],'complete_asset_audit':False}
    try:
        for plan in current_plans:
            if time.time()>=deadline or os.getppid()!=owner:break
            path=ROOT/plan['target'];data=None;temporary=None;row=dict(plan)
            if path.exists():
                digest=hashlib.sha256(path.read_bytes()).hexdigest()
                previous=outcomes.get(plan['target'],{})
                if previous.get('sha256')==digest and previous.get('status')=='restored':continue
                if previous.get('status')=='restored' and previous.get('sha256')!=digest:
                    row.update(status='existing_conflict',sha256=digest,expected_sha256=previous['sha256'],error='previously verified original changed; existing bytes preserved')
                    outcomes[plan['target']]=row;continue
                row.update(status='existing_preserved',sha256=digest);outcomes[plan['target']]=row;continue
            try:
                url=ORIGIN+urllib.parse.quote(plan['target'],safe='/')
                with network.get(url,timeout=(5,12),allow_redirects=False,stream=True) as response:
                    if response.status_code!=200 or response.url!=url:raise ValueError('status or exact URL mismatch: '+str(response.status_code))
                    chunks=[];length=0
                    for chunk in response.iter_content(64*1024):
                        length+=len(chunk)
                        if length>32*1024**2:raise ValueError('oversized original')
                        chunks.append(chunk)
                    data=b''.join(chunks)
                if not data or len(data)>32*1024**2:raise ValueError('empty or oversized original')
                image=plan['extension'] in ('.png','.jpg','.jpeg','.webp','.astc')
                if not image and not hashlib.md5(data).hexdigest().startswith(plan['version']):raise ValueError('original revision digest mismatch')
                if plan['extension']=='.json':json.loads(data)
                elif plan['extension']=='.cconb' or plan.get('original_extension')=='.cconb':
                    from ccon_metadata import decode as decode_ccon
                    decode_ccon(data)
                path.parent.mkdir(parents=True,exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=path.parent,prefix='.asset-'+str(os.getpid())+'-',suffix=plan['extension'],delete=False) as f:
                    temporary=Path(f.name);f.write(data);f.flush();os.fsync(f.fileno())
                if NATIVE:
                    from asset_audit import validate_content
                    verified=validate_content(temporary)
                    if verified.get('dimensions') and plan.get('width') and verified['dimensions']!=[plan['width'],plan['height']]:raise ValueError('metadata dimensions mismatch')
                os.link(temporary,path)
                row.update(status='restored',original_url=url,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),binary_metadata_parsed=plan['extension']=='.json')
            except (OSError,ValueError,requests.RequestException) as error:row.update(status='unresolved',error=str(error))
            finally:
                if temporary:temporary.unlink(missing_ok=True)
            outcomes[plan['target']]=row
            report.update(outcomes=list(outcomes.values()),updated_at=now());save(REPORT,report)
    finally:
        network.close()
        report.update(outcomes=list(outcomes.values()),finished_at=now(),planned_targets=len(targets),pending_targets=len(targets-set(outcomes)),all_targets_attempted=targets.issubset(outcomes));save(REPORT,report)
    print(json.dumps({'restored':sum(r['status']=='restored' for r in outcomes.values()),'unresolved':sum(r['status']=='unresolved' for r in outcomes.values()),'planned':len(plans())}),flush=True)

def supervise():
    archive=HERE/'asset_runs';archive.mkdir(exist_ok=True)
    def archived_name(record):return ('native' if NATIVE else 'import')+'-'+''.join(c for c in record['started_at'] if c.isdigit())+'-'+str(record['pid'])+'.json'
    if RUN.exists():
        previous=json.loads(RUN.read_text());name=archived_name(previous)
        if not (archive/name).exists():save(archive/name,previous)
    start=time.time();receipt={'task':'859 '+('native' if NATIVE else 'import')+' restoration','started_at':now(),'cwd':str(HERE),'timeout_seconds':300,'memory_limit_bytes':512*1024**2,'concurrency':1,'log':str(LOG)}
    def usage():return subprocess.check_output(['/bin/ps','-axo','pgid=,rss=,stat='],text=True)
    receipt['resources_before']={'vm_stat':subprocess.check_output(['/usr/bin/vm_stat'],text=True),'swap':subprocess.check_output(['/usr/sbin/sysctl','vm.swapusage'],text=True)}
    with LOG.open('a') as log:
        child=subprocess.Popen([sys.executable,'-B',str(Path(__file__).resolve()),'--worker',str(os.getpid())]+(['--native'] if NATIVE else []),cwd=HERE,stdout=log,stderr=log,start_new_session=True)
        receipt.update(pid=child.pid,pgid=child.pid);save(RUN,receipt)
        archived=archive/archived_name(receipt);save(archived,receipt)
        try:
            while child.poll() is None:
                rss=sum(int(parts[1])*1024 for line in usage().splitlines() if len(parts:=line.split())==3 and int(parts[0])==child.pid and 'Z' not in parts[2])
                receipt['peak_resident_bytes']=max(receipt.get('peak_resident_bytes',0),rss)
                if time.time()-start>=300 or rss>512*1024**2:raise RuntimeError('time or memory bound reached')
                time.sleep(.5)
        finally:
            if child.poll() is None:
                os.killpg(child.pid,signal.SIGTERM)
                try:child.wait(timeout=3)
                except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=3)
            receipt.update(stopped_at=now(),exit_code=child.returncode,remaining_process_group=any(len(parts:=line.split())==3 and int(parts[0])==child.pid and 'Z' not in parts[2] for line in usage().splitlines()))
            receipt['removed_owned_temporary_files']=[]
            if not receipt['remaining_process_group']:
                for path in ROOT.glob('**/.asset-'+str(child.pid)+'-*'):
                    if path.is_file() and not path.is_symlink():
                        path.unlink();receipt['removed_owned_temporary_files'].append(path.relative_to(ROOT).as_posix())
            receipt['resources_after']={'vm_stat':subprocess.check_output(['/usr/bin/vm_stat'],text=True),'swap':subprocess.check_output(['/usr/sbin/sysctl','vm.swapusage'],text=True)}
            save(RUN,receipt)
            save(archived,receipt)
    print(json.dumps({k:v for k,v in receipt.items() if not k.startswith('resources_')}))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--worker',type=int);parser.add_argument('--fetch',action='store_true');parser.add_argument('--native',action='store_true');args=parser.parse_args()
    if args.native:
        NATIVE=True;plans=native_plans;REPORT=HERE/'native_repairs.json';LOG=HERE/'native_repairs.log';RUN=HERE/'native_repair_run.json'
    if args.worker:worker(args.worker)
    elif args.fetch:supervise()
    else:print(json.dumps({'planned':len(plans()),'network_requested':False}))
