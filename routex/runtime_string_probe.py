"""Capture-only passive string-getter observer, tied to exact source SHA256."""
import hashlib,json,re,subprocess,sys,threading
from pathlib import Path
from urllib.parse import urlsplit,unquote
ROOT=Path(__file__).resolve().parent.parent
TARGET=re.compile(r'^(?:[A-Za-z0-9_-]+/assets/(?:main|game)/index\.[0-9a-f]+\.js|(?:astarte[0-9]*|astarte-aeon|aeon|annin)/[A-Za-z0-9_./-]+/src/chunks/bundle\.[0-9a-f]+\.js)$')

def wrap(base,session,static,requirements_path=None):
    session=Path(session).resolve();static=Path(static).resolve();cache={};configs={};lock=threading.Lock()
    template=(ROOT/'routex/runtime_string_probe.js').read_text()
    def config_for(relative):
        path=(static/relative).resolve()
        if static not in path.parents or not path.is_file():return None
        with lock:
            if relative in cache:return cache[relative]
            result=subprocess.run(['node','--max-old-space-size=128',str(ROOT/'routex/build_runtime_probe.cjs'),str(path),relative],capture_output=True,text=True,timeout=10,cwd=ROOT)
            if result.returncode:
                with (session/'runtime_probe_errors.jsonl').open('a') as log:log.write(json.dumps({'path':relative,'error':result.stderr[:200]})+'\n')
                cache[relative]=None;return None
            config=json.loads(result.stdout)
            requirements=Path(requirements_path) if requirements_path else session.parent.parent/'analysis/codec_probe_requirements.json'
            if config and requirements.is_file():
                required=json.loads(requirements.read_text())
                if required.get('sha256')==config['sha256'] and required.get('source_relative')==relative:
                    names=required.get('guard_methods',[])
                    if set(names)-set(config.get('candidate_guard_methods',[])):raise ValueError('Unproven guard method')
                    config['guard_methods']=names
            cache[relative]=config
            if config:
                configs[config['id']]=config
                (session/('runtime_config_'+config['id']+'.json')).write_text(json.dumps(config,indent=2)+'\n')
            return config
    class Handler(base):
        def _send(self,code,body=b'',ctype='application/octet-stream',extra=None):
            relative=unquote(urlsplit(self.path).path).lstrip('/')
            if code==200 and ('javascript' in ctype or relative.endswith('.js')) and TARGET.fullmatch(relative):
                try:
                    config=config_for(relative)
                    if config and hashlib.sha256(body).hexdigest()==config['sha256']:
                        name=config['root_name']
                        if not re.fullmatch(r'[A-Za-z_$][A-Za-z0-9_$]*',name):raise ValueError('Unexpected source root identifier')
                        reference="(typeof "+name+"==='function'?"+name+":null)"
                        observer=template.replace('__CAPTURE_ROOT_REFERENCE__',reference).replace('__CAPTURE_CONFIG__',json.dumps(config,separators=(',',':')))
                        body+=b'\n;\n'+observer.encode('utf-8')
                        extra={**(extra or {}),'Cache-Control':'no-store','X-Capture-String-Probe':config['id']}
                except Exception as e:
                    with (session/'runtime_probe_errors.jsonl').open('a') as log:log.write(json.dumps({'path':relative,'error':type(e).__name__+': '+str(e)[:200]})+'\n')
            return super()._send(code,body,ctype,extra)
        def do_POST(self):
            if urlsplit(self.path).path!='/__runtime_strings__':return super().do_POST()
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=4*1024**2:return self._send(413,b'{}','application/json')
            try:
                record=json.loads(self._read_body());config=configs.get(record.get('id'))
                if not config or record.get('sha256')!=config['sha256']:raise ValueError('Unrecognized current source')
                allowed={str(x) for x in config['indices']};values=record['values'];count=0
                if set(values)-set(config['methods']):raise ValueError('Unrecognized getter')
                for method,table in values.items():
                    if not isinstance(table,dict) or set(table)-allowed:raise ValueError('Unrecognized getter index')
                    for value in table.values():
                        if not isinstance(value,str) or len(value)>1024:raise ValueError('Invalid string record')
                        count+=1
                guards=record.get('guard_values',{});aliases=record.get('native_aliases',{})
                if set(guards)-set(config.get('candidate_guard_methods',config.get('guard_methods',[]))) or any(type(v) is not bool for v in guards.values()):raise ValueError('Invalid guard evidence')
                if any(not re.fullmatch(r'[A-Za-z_$][A-Za-z0-9_$]*',k) or v not in ('Array','Object','Number','String','Boolean','TypeError','isFinite','parseInt') for k,v in aliases.items()):raise ValueError('Invalid native alias evidence')
                report={'source_relative':config['source_relative'],'sha256':config['sha256'],'root_name':config['root_name'],'methods':config['methods'],'values':values,'entries':count,'large_entries_skipped':record.get('large_entries_skipped',0),'guard_values':guards,'native_aliases':aliases,'source':'current native browser string getters; static data only','complete_source_decode':False}
                path=session/('runtime_strings_'+config['id']+'.json');temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');temporary.replace(path)
                print('[runtime strings] source='+config['source_relative']+' entries='+str(count),flush=True)
                return self._send(200,b'{}','application/json')
            except Exception as e:
                with (session/'runtime_probe_errors.jsonl').open('a') as log:log.write(json.dumps({'error':type(e).__name__+': '+str(e)[:200]})+'\n')
                return self._send(400,b'{}','application/json')
    return Handler
