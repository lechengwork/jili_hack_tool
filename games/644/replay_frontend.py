"""Fail-closed identity for the pinned 21c8e replay frontend and original codec."""
import hashlib,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent

def profile(root):
 root=Path(root).resolve();html=(root/'gme/index.html').read_text()
 index=re.search(r"System.import\(['\"]\./([^'\"]+\.js)['\"]\)",html)
 if not index:raise ValueError('Replay entry index unresolved')
 source=(root/'gme'/index[1]).read_text();app=re.findall(r"['\"]\./(application\.[\w-]+\.js)['\"]",source)
 if len(set(app))!=1:raise ValueError('Replay application unresolved')
 app_source=(root/'gme'/app[0]).read_text();settings=re.findall(r'src/settings\.[\w-]+\.json',app_source)
 if len(set(settings))!=1:raise ValueError('Replay settings unresolved')
 settings=json.loads((root/'gme'/settings[0]).read_text());version=settings['assets']['bundleVers']['main']
 if version!='21c8e'or settings.get('CocosEngine')!='3.8.8':raise ValueError('Expected 21c8e / Cocos 3.8.8 replay; refresh public resources first')
 carrier=root/('gme/assets/main/index.'+version+'.js');proof=json.loads((HERE/'analysis/current/codec_schema_validation.json').read_text());requirements=json.loads((HERE/'analysis/current/codec_probe_requirements.json').read_text())
 digest=hashlib.sha256(carrier.read_bytes()).hexdigest()
 if not proof.get('ok')or digest!=proof['carrier_sha256']or digest!=requirements['sha256']:raise ValueError('Unverified replay frontend/codec source')
 for filename,key in [('customProto.factory.js','factory_sha256'),('outer_constants.json','outer_constants_sha256')]:
  if hashlib.sha256((HERE/'analysis/current'/filename).read_bytes()).hexdigest()!=requirements[key]:raise ValueError('Current codec evidence changed')
 if hashlib.sha256((HERE/'protocol_schema.json').read_bytes()).hexdigest()!=proof['schema_sha256']:raise ValueError('Current schema evidence changed')
 import math_adapter
 math_adapter.ORIGINAL_CODEC_CHECK=HERE/'analysis/current/check_payload.cjs'
 return {'main_version':version,'engine_version':settings['CocosEngine'],'carrier_sha256':digest,'entry':'/gme/','original_frontend_bytes':True,'codec':'analysis/current','static_root':str(root)}
