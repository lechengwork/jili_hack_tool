"""Compare all captured UUIDs against the original Cocos3.8 hm function."""
import hashlib,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1];ROOT=HERE.parent.parent
sys.path.insert(0,str(ROOT/'routex'));from texture_variants import expand_uuid
engine=HERE/'static/fg5jp/cocos-js/_virtual_cc-CHL0DISL.js';source=engine.read_text();start=source.index('function hm(');end=source.index('var lm=',start);function=source[start:end]
values=set()
for config in (HERE/'static').glob('**/config.*.json'):values.update(json.loads(config.read_text()).get('uuids',[]))
values.update(['08d1f9872','6fAc9/gb9Kfr1dCvwZaWSA','6fAc9/gb9Kfr1dCvwZaWSA@b47c0@40c10','6f01cf7f-81bf-4a7e-bd5d-c0afc1969648@b47c0'])
values=sorted(values)
script="""const fs=require('fs'),vm=require('vm');const request=JSON.parse(fs.readFileSync(0,'utf8'));const alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';const Xe=[];[...alphabet].forEach((c,i)=>Xe[c.charCodeAt(0)]=i);const am=['','','',''],om=am.concat(am,'-',am,'-',am,'-',am,'-',am,am,am),um=om.map((v,i)=>v==='-'?NaN:i).filter(Number.isFinite);const context=vm.createContext({Xe,om,um,sm:'0123456789abcdef'.split('')});vm.runInContext(request.function,context,{timeout:1000});context.values=request.values;process.stdout.write(vm.runInContext('JSON.stringify(values.map(hm))',context,{timeout:2000}));"""
proc=subprocess.run(['node','--max-old-space-size=128','-e',script],input=json.dumps({'function':function,'values':values}),capture_output=True,text=True,timeout=10)
if proc.returncode:raise ValueError(proc.stderr[:500])
expected=json.loads(proc.stdout);actual=[expand_uuid(value) for value in values]
assert actual==expected
report={'engine':str(engine.relative_to(ROOT)),'engine_sha256':hashlib.sha256(engine.read_bytes()).hexdigest(),'isolated_original_decoder_sha256':hashlib.sha256(function.encode()).hexdigest(),'uuid_cases':len(values),'compound_subasset_uuid_cases':sum('@' in value for value in values),'matches_original_engine':True,'vendor_game_not_executed':True}
(HERE/'analysis/uuid_decoder_validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
