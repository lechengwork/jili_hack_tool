"""Promote only SHA-verified public assets from closed 588 THB sessions."""
import hashlib,json,os,signal,tempfile,time
from datetime import datetime
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while block:=f.read(1024**2):h.update(block)
    return h.hexdigest()

def run():
    signal.alarm(180);started=datetime.now().astimezone().isoformat();root=(HERE/'static').resolve();root.mkdir(exist_ok=True)
    expected=json.loads((HERE/'analysis/codec_schema_validation.json').read_text())['carrier_sha256']
    manifest={};conflicts=[];copied=0;sessions=[]
    for session in sorted((HERE/'webcap').iterdir()):
        source=session/'source.json';frontend=session/'frontend_refresh.json';receipt=session/'run_receipt.json'
        if not session.is_dir() or not source.exists() or not frontend.exists() or not receipt.exists():continue
        origin=json.loads(source.read_text());run=json.loads(receipt.read_text())
        if origin.get('provider_game_id')!=588 or origin.get('actual_currency')!='THB' or not run.get('stopped_at'):continue
        static=(session/'static').resolve();carrier=static/'fullhouse9/assets/game/index.074e9.js'
        if not carrier.exists() or sha(carrier)!=expected:continue
        metadata=json.loads(frontend.read_text());items={}
        for relative,item in metadata['files'].items():items[relative]={**item,'origin':origin['origin'],'path':relative}
        journal=session/'asset_sources.jsonl'
        if journal.exists():
            for line in journal.read_text().splitlines():
                item=json.loads(line)
                if item.get('origin')==origin['origin']:items[item['path']]=item
        sessions.append(session.name)
        for relative,item in items.items():
            if relative.startswith('/') or '..' in Path(relative).parts or '?' in relative:raise ValueError('Unexpected static path')
            path=(static/relative).resolve();target=(root/relative).resolve()
            if static not in path.parents or root not in target.parents:raise ValueError('Static path escaped its root')
            if not path.is_file():conflicts.append({'path':relative,'session':session.name,'reason':'recorded source missing'});continue
            actual=sha(path)
            if actual!=item['sha256']:raise ValueError('Captured source SHA mismatch: '+relative)
            if target.exists() and sha(target)!=actual:
                conflicts.append({'path':relative,'session':session.name,'reason':'existing different bytes preserved','existing_sha256':sha(target),'source_sha256':actual});continue
            if not target.exists():
                target.parent.mkdir(parents=True,exist_ok=True);temporary=None
                try:
                    with tempfile.NamedTemporaryFile(dir=target.parent,prefix='.asset-copy-',delete=False) as f:
                        temporary=Path(f.name)
                        with path.open('rb') as src:shutil.copyfileobj(src,f,1024**2)
                        f.flush();os.fsync(f.fileno())
                    if sha(temporary)!=actual:raise ValueError('Asset copy SHA mismatch')
                    os.link(temporary,target);copied+=1
                finally:
                    if temporary:temporary.unlink(missing_ok=True)
            row=manifest.setdefault(relative,{'path':relative,'sha256':actual,'bytes':path.stat().st_size,'original_url':origin['origin']+'/'+relative,'sources':[]})
            row['sources'].append({'session':session.name,'cached_from':item.get('cache_source_session')})
    report={'task':'588 closed-session public asset snapshot','started_at':started,'finished_at':datetime.now().astimezone().isoformat(),'pid':os.getpid(),'pgid':os.getpgid(os.getpid()),'timeout_seconds':180,'concurrency':1,'memory_policy':'streaming 1MiB copy/hash buffers; each capture response was capped at32MiB','origin':'https://uat-wbgame.jlfafafa3.com','sessions':sessions,'copied':copied,'verified_files':len(manifest),'conflicts':conflicts,'files':list(manifest.values()),'complete_asset_audit':False,'note':'Only public static assets copied; no keys, cookies, SSO URLs, raw packets or credentials.'}
    (HERE/'asset_snapshot.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');signal.alarm(0)
    print(json.dumps({k:v for k,v in report.items() if k!='files'},ensure_ascii=False))
    if conflicts:raise SystemExit(1)
if __name__=='__main__':run()
