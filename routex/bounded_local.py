"""Run a local repository worker under an independent process-group guardian.

Child processes must inherit the worker group. Browser launchers with independent
sessions need their own registered lifecycle and are outside this CLI's scope.
"""
import argparse,json,os,re,shutil,signal,subprocess,sys,time,uuid
from datetime import datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent

def now():return datetime.now().astimezone().isoformat()
def save(path,value):
 tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(value,indent=2)+'\n');tmp.replace(path)
def command(args):return subprocess.check_output(args,text=True,timeout=5)
def identity(pid):
 try:return command(['/bin/ps','-p',str(pid),'-o','lstart=,command=']).strip()
 except (OSError,subprocess.SubprocessError):return None
def group_rows(pgid):
 return [p for line in command(['/bin/ps','-axo','pgid=,rss=,stat=']).splitlines() if len(p:=line.split())==3 and int(p[0])==pgid and 'Z' not in p[2]]
def resources():
 text=command(['/usr/bin/vm_stat']);size=int(re.search(r'page size of (\d+) bytes',text)[1]);pages={k:int(v) for k,v in re.findall(r'^([^:]+):\s+(\d+)\.',text,re.M)}
 return {'vm_stat':text,'swap':command(['/usr/sbin/sysctl','vm.swapusage']),'estimated_available_bytes':sum(pages.get(k,0) for k in ['Pages free','Pages inactive','Pages speculative'])*size}
def guard(run):
 path=run/'receipt.json';record=json.loads(path.read_text());deadline=record['deadline_epoch'];reason='worker exited';proc=None
 try:
  with (run/'worker.log').open('ab') as log:
   proc=subprocess.Popen(record['argv'],cwd=record['cwd'],stdout=log,stderr=log,start_new_session=True)
   record.update(worker_pid=proc.pid,worker_pgid=proc.pid,guardian_pid=os.getpid());save(path,record)
   while proc.poll() is None:
    if time.time()>=deadline:reason='hard timeout';break
    if (run/'stop').exists() or identity(record['owner_pid'])!=record['owner_identity']:reason='owner stopped or lost';break
    rss=sum(int(p[1])*1024 for p in group_rows(proc.pid));record['peak_resident_bytes']=max(record.get('peak_resident_bytes',0),rss)
    if rss>record['memory_limit_bytes']:reason='process-group memory limit';break
    time.sleep(.25)
 except BaseException as error:
  reason=type(error).__name__+': '+str(error)
 finally:
  if proc:
   for sig in [signal.SIGTERM,signal.SIGKILL]:
    try:
     if not group_rows(proc.pid):break
    except Exception:record['group_inspection_failed']=True
    try:os.killpg(proc.pid,sig)
    except ProcessLookupError:pass
    except PermissionError:
     record['group_signal_denied']=True
    if sig==signal.SIGTERM:time.sleep(1)
   try:proc.wait(timeout=3)
   except subprocess.TimeoutExpired:record['wait_timeout']=True
   try:remaining=bool(group_rows(proc.pid))
   except Exception:remaining=True;record['group_inspection_failed']=True
   record.update(exit_code=proc.returncode,remaining_process_group=remaining)
  record.update(stopped_at=now(),close_reason=reason)
  record['removed_rebuildable_caches']=[]
  if not record.get('remaining_process_group',True):
   for relative in ['Default/Cache','Default/Code Cache','Default/GPUCache','GPUCache','GraphiteDawnCache','ShaderCache','GrShaderCache']:
    cache=run/'chrome-profile'/relative
    if cache.is_dir() and not cache.is_symlink() and (run/'chrome-profile').resolve() in cache.resolve().parents:
     shutil.rmtree(cache);record['removed_rebuildable_caches'].append(relative)
  try:record['resources_after']=resources()
  except Exception as error:record['resources_after_error']=type(error).__name__
  save(path,record)
 return 0 if record.get('exit_code')==0 and not record.get('remaining_process_group') else 1

def launch(args):
 run=args.run_dir.resolve()
 if ROOT not in run.parents:raise ValueError('Run evidence must remain inside this repository')
 run.mkdir(parents=True,exist_ok=False)
 argv=args.command[1:] if args.command[:1]==['--'] else args.command
 if not argv:raise ValueError('Worker command missing')
 before=resources()
 if before['estimated_available_bytes']<(args.memory_mib+512)*1024**2:raise RuntimeError('Insufficient available memory for worker plus 512MiB reserve')
 record={'task':args.task,'started_at':now(),'owner_pid':os.getpid(),'owner_identity':identity(os.getpid()),'cwd':str(ROOT),'argv':argv,'timeout_seconds':args.timeout,'deadline_epoch':time.time()+args.timeout,'memory_limit_bytes':args.memory_mib*1024**2,'concurrency':1,'resources_before':before,'log':str(run/'worker.log')}
 save(run/'receipt.json',record)
 with (run/'guardian.log').open('ab') as log:
  guardian=subprocess.Popen([sys.executable,'-B',str(Path(__file__).resolve()),'--guard',str(run)],cwd=ROOT,stdout=log,stderr=log,start_new_session=True)
 try:return guardian.wait()
 finally:
  if guardian.poll() is None:
   (run/'stop').touch()
   try:guardian.wait(timeout=10)
   except subprocess.TimeoutExpired:print('Guardian cleanup still pending: '+str(run),file=sys.stderr)
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='--guard':raise SystemExit(guard(Path(sys.argv[2]).resolve()))
 ap=argparse.ArgumentParser();ap.add_argument('--task',required=True);ap.add_argument('--run-dir',required=True,type=Path);ap.add_argument('--timeout',type=int,default=180);ap.add_argument('--memory-mib',type=int,default=512);ap.add_argument('command',nargs=argparse.REMAINDER);args=ap.parse_args()
 if not 1<=args.timeout<=900 or not 16<=args.memory_mib<=3584:ap.error('timeout 1..900s and memory 16..3584MiB required (default512; browser group may need3584)')
 raise SystemExit(launch(args))
