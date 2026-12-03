"""Offline SDK source/guard checks. Does not execute protected SDK bodies."""
import json
from pathlib import Path
import subprocess
import tempfile
from sdk_compat import HERE, PLANS, adapt, helper, prepare

output, report = prepare()
rows = []
for relative, data in output.items():
    original = (HERE / 'static' / relative).read_bytes()
    try:
        adapt(relative, original + b' ')
    except ValueError:
        pass
    else:
        raise AssertionError('Unknown source was accepted')
    rows.append({'original': original.decode(), 'patched': data.decode()})

test = r'''
const vm=require('node:vm'),assert=require('node:assert/strict'),fs=require('node:fs');
const fixture=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
function context(host,path,port,protocol='http:') {
 const c=vm.createContext({URL,location:{hostname:host,pathname:path,port,protocol,origin:protocol+'//'+host+':'+port,href:protocol+'//'+host+':'+port+path}});
 vm.runInContext(`var window=globalThis;function HTMLScriptElement(){};Object.defineProperty(HTMLScriptElement.prototype,'src',{configurable:true,get:function(){return this._src},set:function(v){this._src=v}});function XMLHttpRequest(){};XMLHttpRequest.prototype.open=function(){};var nativeDate=Date,nativeToString=Function.prototype.toString;`,c);
 vm.runInContext(fixture.helper,c,{timeout:1000});return c;
}
for(const [h,p,port,proto,allowed] of [
 ['127.0.0.1','/rc2/','8574','http:',true],['localhost','/rc2/','8574','http:',true],
 ['uat-wbgame.jlfafafa3.com','/rc2/','8574','http:',true],
 ['example.com','/rc2/','8574','http:',false],['127.0.0.1','/fg5/','8574','http:',false],
 ['127.0.0.1','/rc2/','8575','http:',false],['127.0.0.1','/rc2/','8574','https:',false]]) {
 const c=context(h,p,port,proto);assert.equal(c._h,allowed);
 assert(vm.runInContext('nativeDate===Date&&nativeToString===Function.prototype.toString',c));
}
const c=context('127.0.0.1','/rc2/','8574');
for(const row of fixture.rows) {
 c.reader=()=>row.patched;
 assert.equal(vm.runInContext('_j(reader,null)',c),row.original);
 new vm.Script(row.patched); // syntax only, never runs destructive original code
}
console.log(JSON.stringify({scope_cases:7,source_restorations:fixture.rows.length,syntax_checks:fixture.rows.length,global_Date_and_toString_unchanged:true}));
'''
with tempfile.TemporaryDirectory(prefix='573-sdk-') as temp:
    directory = Path(temp)
    script, fixture = directory / 'check.cjs', directory / 'fixture.json'
    script.write_text(test)
    fixture.write_text(json.dumps({'helper': helper(8574), 'rows': rows}))
    done = subprocess.run(['node', '--max-old-space-size=192', str(script), str(fixture)],
                          capture_output=True, text=True, timeout=30, check=True)
    report['checks'] = json.loads(done.stdout)
report['unknown_sources_rejected'] = len(rows)
report['protected_bodies_executed'] = False
target = HERE / 'sdk_validation.json'
if target.exists():
    previous = json.loads(target.read_text())
    if previous.get('version') == report['version'] and previous.get('files') == report['files']:
        # Retain separately collected acceptance only for the exact same build.
        report = {**previous, **report}
target.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report['checks']))
