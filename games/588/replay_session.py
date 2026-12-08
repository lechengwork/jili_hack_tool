"""One replay browser plus server; children inherit the independent guardian group."""
import argparse,json,os,signal,socket,subprocess,sys,time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode
import urllib.request
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent

def run(args):
 runtime=args.run_dir.resolve()
 if runtime.parent!=HERE/'replay/runs' or not (runtime/'receipt.json').is_file():raise ValueError('Independent bounded guardian required')
 server_log=(runtime/'server.log').open('ab');browser_log=(runtime/'chrome_stderr.log').open('ab')
 with socket.socket() as sock:
  if sock.connect_ex(('127.0.0.1',args.port))==0:raise RuntimeError('Replay port occupied; existing work preserved')
 env=dict(os.environ,REPLAY_PORT=str(args.port),REPLAY_SOURCE=args.source,REPLAY_RUNTIME_DIR=str(runtime),SELECT_ROUNDS=args.rounds)
 if args.math_dir:env['MATH_DIR']=str(Path(args.math_dir).resolve())
 server=subprocess.Popen([sys.executable,'-B','-u',str(HERE/'replay_server.py')],env=env,stdout=server_log,stderr=server_log)
 browser=None
 record={'game_id':588,'started_at':datetime.now().astimezone().isoformat(),'network':'local only; no credentials or upstream','source':args.source,'server_pid':server.pid,'pgid':os.getpgid(0),'profile':str(runtime/'chrome-profile'),'browser_memory_limit_bytes':3*1024**3,'server_memory_limit_bytes':512*1024**2}
 try:
  base='http://127.0.0.1:'+str(args.port)
  for _ in range(100):
   if server.poll() is not None:raise RuntimeError('Replay server failed; see '+str(runtime/'server.log'))
   try:
    with urllib.request.urlopen(base+'/__replay_status',timeout=.5) as response:json.load(response)
    break
   except OSError:time.sleep(.1)
  else:raise RuntimeError('Replay server startup timeout')
  query={'ssoKey':'local-replay-588','lang':'zh-CN','apiId':'1778','be':'uat-wbwebapi.jlfafafa2.com'[::-1],'domain_gs':'jlfafafa1'[::-1],'domain_platform':'uat-wbslot-platform.jlfafafa3.com'[::-1],'gameID':'588','gs':'uat-wbslot-fd.jlfafafa1.com'[::-1],'legalLang':'true','skin':'0'}
  browser_base='http://'+args.hostname+':'+str(args.port)
  url=browser_base+'/fullhouse9/?'+urlencode(query);record['url']=url
  if not args.no_browser:
   browser=subprocess.Popen(['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','--user-data-dir='+str(runtime/'chrome-profile'),'--new-window','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-breakpad','--disable-crash-reporter','--no-proxy-server','--host-resolver-rules=MAP uat-wbgame.jlfafafa3.com 127.0.0.1, MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost','--disable-quic','--js-flags=--max-old-space-size=512',url],stdout=subprocess.DEVNULL,stderr=browser_log)
   record['browser_pid']=browser.pid
  (runtime/'replay_session.json').write_text(json.dumps(record,indent=2)+'\n');print('588 local replay ready: '+url,flush=True)
  while server.poll() is None and (browser is None or browser.poll() is None):
   rows={}
   for line in subprocess.check_output(['/bin/ps','-axo','pid=,ppid=,rss='],text=True).splitlines():
    parts=line.split()
    if len(parts)==3:rows[int(parts[0])]=(int(parts[1]),int(parts[2])*1024)
   family={browser.pid} if browser else set()
   while True:
    children={pid for pid,(parent,rss) in rows.items() if parent in family}
    if children.issubset(family):break
    family.update(children)
   chrome_rss=sum(rows.get(pid,(0,0))[1] for pid in family);server_rss=rows.get(server.pid,(0,0))[1]
   record['peak_browser_resident_bytes']=max(record.get('peak_browser_resident_bytes',0),chrome_rss)
   record['peak_server_resident_bytes']=max(record.get('peak_server_resident_bytes',0),server_rss)
   if chrome_rss>3*1024**3 or server_rss>512*1024**2:raise RuntimeError('Replay component memory bound reached')
   time.sleep(.5)
 finally:
  for proc in [browser,server]:
   if proc and proc.poll() is None:
    proc.terminate()
    try:proc.wait(timeout=3)
    except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=3)
  record['stopped_at']=datetime.now().astimezone().isoformat();(runtime/'replay_session.json').write_text(json.dumps(record,indent=2)+'\n')
  server_log.close();browser_log.close()
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--run-dir',required=True,type=Path);parser.add_argument('--source',choices=['math','wire'],default='math');parser.add_argument('--port',type=int,default=8589);parser.add_argument('--rounds',default='');parser.add_argument('--math-dir');parser.add_argument('--no-browser',action='store_true');parser.add_argument('--hostname',choices=['127.0.0.1','uat-wbgame.jlfafafa3.com'],default='127.0.0.1');run(parser.parse_args())
