"""Exclude known live credentials from publishable files; never print values."""
import hashlib,json,subprocess,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'routex'));import decrypt_capture as dc,fg5

def run():
 secrets=set();private_paths=[];session_count=0
 for gid,date in [('588','20261203'),('859','20261204'),('644','20261204')]:
  here=ROOT/'games'/gid;summary=json.loads((here/('capture_validation_summary_'+date+'.json')).read_text())
  for entry in summary['sessions']:
   session=here/'webcap'/entry['session'];session_count+=1
   records=[json.loads(line) for line in (session/'exchanges.jsonl').read_text().splitlines() if line.strip()]
   pubs={fg5.parse_fields(bytes.fromhex(r['req_body_hex'])).get(4,b'') for r in records};pubs.discard(b'')
   if len(pubs)!=1:raise ValueError('Ambiguous client identity')
   private=dc.find_priv(dc.load_grv_outputs(session/'grv.jsonl'),next(iter(pubs)))
   key=bytes.fromhex(json.loads((session/'key.json').read_text())['key'])
   if private is None or dc.shared_key(private)!=key:raise ValueError('Independent key validation failed')
   secrets.update([private,key])
   for row in records:
    token=fg5.parse_fields(bytes.fromhex(row['req_body_hex'])).get(3,b'')
    if isinstance(token,bytes) and len(token)>=8:secrets.add(token)
   launch=json.loads((session/'launch.local.json').read_text())
   for k,values in parse_qs(urlsplit(launch['game_url']).query).items():
    if k.lower() in ('ssokey','token','sessionkey'):
     secrets.update(v.encode() for v in values if len(v)>=8)
   private_paths.extend([session/'launch.local.json',session/'key.json',session/'grv.jsonl',session/'exchanges.jsonl'])
  private_paths.extend(here.glob('*.local.json'))
 secrets={s for value in secrets for s in [value,value.hex().encode()] if len(s)>=8}
 names=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','--','games/588','games/859','games/644','routex','replay_588.py','replay_859.py','replay_644.py','jili_login.py','webcapture.sh','account_registry.json'],cwd=ROOT).decode().splitlines()
 checked=0;matches=[]
 for name in names:
  path=ROOT/name
  if not path.is_file() or path.is_symlink():continue
  data=path.read_bytes();checked+=1
  if any(secret in data for secret in secrets):matches.append(name)
 ignored=all(subprocess.run(['git','check-ignore','-q',str(p.relative_to(ROOT))],cwd=ROOT).returncode==0 for p in private_paths)
 report={'scope':'git-visible files in three new games, routex and changed entrypoints; not a claim to discover arbitrary unknown credentials','sessions_independently_rederived':session_count,'files_scanned':checked,'credential_byte_patterns':len(secrets),'includes':'live X25519 private scalar, shared key, actual request auth token, SSO key; raw and hexadecimal bytes','matching_files':matches,'private_sessions_and_configs_git_ignored':ignored,'values_logged':False,'passed':not matches and ignored}
 for gid in ['588','859','644']:(ROOT/'games'/gid/'analysis/credential_exclusion_validation.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report));return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(run())
