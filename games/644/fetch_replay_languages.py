import requests,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;E=H/'analysis/replay-refresh-21c8e';R=H/'static'
x=json.loads((E/'public_sources.json').read_text()); existing={r['path']:r for r in x['files']}
for lang in ['zh-cn','en-us']:
 name='lang/annin/'+lang+'.json';url='https://uat-wbgame.jlfafafa3.com/'+name
 r=requests.get(url,timeout=(5,12),allow_redirects=False);r.raise_for_status();r.json();p=R/name;p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists()and p.read_bytes()!=r.content:raise ValueError('language conflict')
 p.write_bytes(r.content);existing[name]={'path':name,'original_url':url,'sha256':hashlib.sha256(r.content).hexdigest(),'bytes':len(r.content)};print(name,len(r.content),flush=True)
x['files']=list(existing.values());(E/'public_sources.json').write_text(json.dumps(x,indent=2)+'\n')
