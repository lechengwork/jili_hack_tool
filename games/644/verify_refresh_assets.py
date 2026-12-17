"""Metadata inventory and every mirrored byte through the actual 644 replay handler."""
import hashlib,http.client,json,mimetypes,os,socket,subprocess,sys,time,urllib.parse,urllib.request
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent;STATIC=Path(os.environ.get('REPLAY_STATIC_ROOT',str(HERE/'static'))).resolve(); EVIDENCE=HERE/'analysis/shared-assets-20261217';SOURCES=HERE/'analysis/replay-refresh-21c8e'
sys.path.insert(0,str(ROOT/'routex'));from asset_audit import audit
import sdk_compat_current

def sha(data):return hashlib.sha256(data).hexdigest()
def run():
 sources={r['path']:r['sha256'] for r in json.loads((SOURCES/'public_sources.json').read_text())['files']}
 texture_proof=json.loads((HERE/'texture_validation.json').read_text())
 for row in texture_proof.get('assets',[]):
  if row.get('sha256'):sources[row['path']]=row['sha256']
 files=sorted(p for p in STATIC.rglob('*') if p.is_file());untracked=[]
 for path in files:
  relative=path.relative_to(STATIC).as_posix()
  if relative not in sources:untracked.append(relative)
  elif sha(path.read_bytes())!=sources[relative]:raise ValueError('Original asset source hash mismatch: '+relative)
 with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
 base='http://127.0.0.1:'+str(port);runtime=HERE/'replay/asset-audit-runtime';runtime.mkdir(parents=True,exist_ok=True)
 log=(runtime/'server.log').open('w');proc=subprocess.Popen([sys.executable,'-B','-u',str(HERE/'replay_server.py')],env=dict(os.environ,REPLAY_PORT=str(port),REPLAY_SOURCE='wire',REPLAY_RUNTIME_DIR=str(runtime)),stdout=log,stderr=log)
 connection=None
 try:
  for _ in range(100):
   if proc.poll() is not None:raise RuntimeError('Actual replay handler failed to start')
   try:
    with urllib.request.urlopen(base+'/__replay_status',timeout=.5) as response:json.load(response)
    break
   except OSError:time.sleep(.1)
  else:raise RuntimeError('Replay startup timeout')
  report=audit(STATIC,True,base_url=base)
  (EVIDENCE/'asset_validation_base.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
  ccon=json.loads((EVIDENCE/'binary_metadata.json').read_text());parsed={r['path']:r['sha256'] for r in ccon['files']}
  resolved=[];remaining=[]
  for item in report['uncovered']:
   path=item.get('path');resolved_now=path in parsed and item.get('reason') in ('binary import metadata not decoded','binary import pack not decoded') and sha((STATIC/path).read_bytes())==parsed[path]
   (resolved if resolved_now else remaining).append(item)
  report['uncovered']=remaining;report['resolved_binary_metadata']={'report':'binary_metadata.json','verified_containers':len(parsed),'resolved_audit_items':len(resolved),'unresolved':ccon['unresolved']}
  sdk_files,sdk_report=sdk_compat_current.prepare(STATIC)
  prefix=(sdk_compat_current.helper(port)+(HERE/'replay_transport.js').read_text()+'\n'+(HERE/'replay_wasm.js').read_text()+'\n;\n').encode()
  connection=http.client.HTTPConnection('127.0.0.1',port,timeout=10);checks=[];errors=[]
  for path in files:
   relative=path.relative_to(STATIC).as_posix();expected=path.read_bytes();transformed='polyfills.bundle' in relative and path.suffix=='.js'
   if relative in sdk_files:expected=sdk_files[relative]
   if transformed:expected=prefix+expected
   try:
    connection.request('GET','/'+urllib.parse.quote(relative,safe='/'));response=connection.getresponse();actual=response.read();mime=response.getheader('Content-Type','').split(';')[0]
    wanted=mimetypes.guess_type(relative)[0] or 'application/octet-stream'
    good_mime=mime in ('application/javascript','text/javascript') if relative.endswith('.js') else mime==wanted
    if response.status!=200 or not good_mime or actual!=expected:raise ValueError('status, MIME or full bytes mismatch')
    checks.append({'path':relative,'bytes':len(actual),'sha256':sha(actual),'mime':mime,'offline_transport_prefix':transformed})
   except Exception as error:errors.append({'path':relative,'error':str(error)})
  connection.request('GET','/gme/assets/game/native/00/intentional-missing-resource.webp');response=connection.getresponse();response.read();strict_404=response.status==404
  if not strict_404:errors.append({'path':'intentional missing resource','error':'missing asset was not 404'})
  connection.request('GET','/intentional-missing-resource.wasm');response=connection.getresponse();response.read()
  if response.status!=404:errors.append({'path':'intentional missing wasm','error':'unrecognized wasm was replaced by crypto'})
  texture=subprocess.run([sys.executable,'-B',str(ROOT/'routex/texture_variants.py'),str(STATIC),'--report',str(EVIDENCE/'texture_validation_http.json'),'--base-url',base],capture_output=True,text=True,timeout=120)
  textures=json.loads((EVIDENCE/'texture_validation_http.json').read_text())
  report['all_mirrored_files_http']={'origin':base,'handler':'games/644/replay_server.py:Handler','checked':len(checks),'expected':len(files),'errors':errors,'untracked_local_files':untracked,'strict_missing_asset_404':strict_404,'files':checks}
  report['texture_validation']={'report':'texture_validation.json','exit_code':texture.returncode,'required':textures['required_webp'],'valid':textures['valid_webp'],'http_verified':textures['http_verified'],'unavailable_import_packs':textures['unavailable_import_packs'],'binary_import_packs':textures['binary_import_packs'],'http_concurrency':6,'metadata_png_fallbacks':len(textures.get('non_webp_fallbacks',[])),'metadata_png_fallbacks_http_verified':textures.get('non_webp_fallbacks_http_verified',0)}
  report['known_manifest_and_mirror_checks_passed']=report['inventory_no_known_missing_or_invalid'] and not remaining and not errors and not untracked and textures['passed'] and not textures['unavailable_import_packs'] and not textures['binary_import_packs']
  from check_image_variants import inventory
  variants=inventory(STATIC);report['declared_image_variants']=variants
  report['all_declared_image_formats_present']=not variants['conditional_missing']
  report['complete_acceptance_passed']=False
  report['acceptance_remaining']=['Review all computed/dynamic bundle paths against the current entry','Browser continuous spin, delayed/random resources and captured special performances','Wallet/balance SDK semantics','Windows actual device verification']
  (EVIDENCE/'asset_validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
  print(json.dumps({'known_manifest_and_mirror_checks_passed':report['known_manifest_and_mirror_checks_passed'],'counts':report['counts'],'uncovered':len(remaining),'resolved_CCON':len(resolved),'all_files_http':len(checks),'http_errors':len(errors),'webp_valid':textures['valid_webp'],'webp_required':textures['required_webp'],'untracked':untracked,'conditional_image_format_gaps':len(variants['conditional_missing'])},ensure_ascii=False),flush=True)
  if not report['known_manifest_and_mirror_checks_passed'] or variants['conditional_missing']:raise SystemExit(1)
 finally:
  if connection:connection.close()
  if proc.poll() is None:proc.terminate()
  try:proc.wait(timeout=5)
  except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=3)
  log.close()
if __name__=='__main__':run()
