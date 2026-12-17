"""Inventory every original ImageAsset format, including conditional non-WebP variants."""
import json,sys,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;S=H/'static';sys.path.insert(0,str(H.parent.parent/'routex'))
from texture_variants import expand_uuid,image_records
from ccon_metadata import decode,decode_pack
EXT=['.png','.jpg','.jpeg','.bmp','.webp','.pvr','.pkm','.astc']
def documents(path):
 b=path.read_bytes()
 if b[:4]==b'BINP':return [r['document']for r in decode_pack(b)['members']]
 if b[:4]==b'CCON':return [decode(b)['document']]
 x=json.loads(b);return x['data']if isinstance(x,dict)and'type'in x else x[5]
def inventory(root=S):
 S=Path(root).resolve();targets={}
 for cp in S.rglob('config.*.json'):
  c=json.loads(cp.read_text())
  if'uuids'not in c:continue
  uuids=c['uuids'];imports=dict(zip(c['versions'].get('import',[])[::2],c['versions'].get('import',[])[1::2]));native=dict(zip(c['versions'].get('native',[])[::2],c['versions'].get('native',[])[1::2]));members=set();meta={}
  for pack,ids in c.get('packs',{}).items():
   members.update(ids);version=imports.get(uuids.index(pack))if pack in uuids else None;prefix=pack+('.'+version if version else'.');paths=list((cp.parent/'import'/pack[:2]).glob(prefix+'*'))
   if len(paths)!=1:raise ValueError('Import pack unresolved: '+pack)
   docs=documents(paths[0]);assert len(docs)==len(ids)
   for i,d in zip(ids,docs):meta[i]=(d,paths[0])
  for i,v in imports.items():
   if i in members or uuids[i]in c.get('packs',{}):continue
   uid=expand_uuid(uuids[i]);paths=list((cp.parent/'import'/uid[:2]).glob(uid+'.'+v+'.*'))
   if len(paths)==1:
    b=paths[0].read_bytes();doc=decode(b)['document']if b[:4]==b'CCON'else json.loads(b);meta[i]=(doc,paths[0])
  for i,(doc,mp)in meta.items():
   if i not in native:continue
   uid=expand_uuid(uuids[i])
   for image in image_records(doc):
    formats=str(image['fmt']).split('_')
    for fmt in formats:
     n=fmt.split('@')[0]
     if not n.isdigit()or int(n)>=len(EXT):raise ValueError('Unrecognized original image format')
     ext=EXT[int(n)];p=cp.parent/c.get('nativeBase','native')/uid[:2]/(uid+'.'+native[i]+ext);relative=p.relative_to(S).as_posix();targets[relative]={'path':relative,'config':str(cp.relative_to(S)),'metadata':str(mp.relative_to(S)),'format_evidence':image,'exists':p.is_file()}
 missing=[r for r in targets.values()if not r['exists']];report={'game_id':644,'declared_image_variants':len(targets),'present':len(targets)-len(missing),'conditional_missing':missing,'scope':'Every decoded current ImageAsset format including optional GPU/PNG fallbacks; not a device acceptance'}
 return report
def run():
 report=inventory();(H/'analysis/shared-assets-20261217/image_variant_inventory.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));return 1 if report['conditional_missing']else 0
if __name__=='__main__':raise SystemExit(run())
