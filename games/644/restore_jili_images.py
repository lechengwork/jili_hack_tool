"""Restore exact UUID/revision PNGs after current ImageAsset metadata proof."""
import hashlib,json,os,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent.parent;S=H/'static';sys.path.insert(0,str(R/'routex'))
from texture_variants import expand_uuid,image_records
from ccon_metadata import decode_pack
from asset_audit import validate_content
from repair_shared_assets import save,sha

def run():
 folder='astarte-aeon/3.8/web-mobile/assets/jiliMain';config_path=folder+'/config.734f9.json';cfg=json.loads((S/config_path).read_text());meta={};versions=dict(zip(cfg['versions']['import'][::2],cfg['versions']['import'][1::2]))
 for pack,ids in cfg['packs'].items():
  ver=versions[cfg['uuids'].index(pack)];prefix=S/folder/'import'/pack[:2]/(pack+'.'+ver);paths=list(prefix.parent.glob(prefix.name+'.*'))
  if len(paths)!=1:raise ValueError('Ambiguous current metadata')
  p=paths[0];data=p.read_bytes()
  if data[:4]==b'BINP':docs=[r['document']for r in decode_pack(data)['members']]
  else:
   doc=json.loads(data);docs=doc['data']if isinstance(doc,dict)else doc[5]
  if len(docs)!=len(ids):raise ValueError('Current metadata pack member mismatch')
  for idx,doc in zip(ids,docs):meta[expand_uuid(cfg['uuids'][idx])]=(doc,str(p.relative_to(S)))
 report=json.loads((H/'asset_repairs.json').read_text());rows=[];source=json.loads((R/'games/664/asset_repairs.json').read_text())
 for original in source['outcomes']:
  if original.get('uuid')not in ['0e1c86d7-5712-4391-aa5e-4188ae81d7aa','5257c2d5-f43a-4640-9738-e8137c1cf399']:continue
  if original.get('status')!='restored':continue
  uid=original['uuid'];version=original['version'];index=next(i for i,v in enumerate(cfg['uuids'])if expand_uuid(v)==uid);native=dict(zip(cfg['versions']['native'][::2],cfg['versions']['native'][1::2]));assert native[index]==version
  doc,metadata=meta[uid];images=list(image_records(doc));assert images and all(str(i['fmt'])=='0'for i in images)
  relative=original['target'];assert relative==folder+'/native/'+uid[:2]+'/'+uid+'.'+version+'.png'
  data=(R/'games/664/static'/relative).read_bytes();assert sha(data)==original['sha256'];validate_content(R/'games/664/static'/relative)
  target=S/relative
  if target.exists():assert target.read_bytes()==data;continue
  target.parent.mkdir(parents=True,exist_ok=True)
  with tempfile.NamedTemporaryFile(dir=target.parent,delete=False)as out:out.write(data);tmp=Path(out.name)
  try:os.link(tmp,target)
  finally:tmp.unlink(missing_ok=True)
  rows.append({'target':relative,'status':'restored','original_url':original['original_url'],'sha256':sha(data),'bytes':len(data),'source_cache':'games/664/static/'+relative,'config':config_path,'config_sha256':sha((S/config_path).read_bytes()),'metadata_evidence':{'metadata':metadata,'uuid':uid,'version':version,'images':images,'original_engine_format':'.png for index0'}})
 report['outcomes'].extend(rows);save(H/'asset_repairs.json',report)
 ledger_path=H/'analysis/replay-refresh-21c8e/public_sources.json';ledger=json.loads(ledger_path.read_text());ledger['files'].extend({'path':x['target'],'sha256':x['sha256'],'bytes':x['bytes'],'original_url':x['original_url'],'source':'same UUID/revision original PNG with independently decoded current ImageAsset metadata'}for x in rows);save(ledger_path,ledger);print('Restored PNGs:',len(rows))
if __name__=='__main__':run()
