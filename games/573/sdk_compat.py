"""573 offline SDK compatibility: hash-pinned, reversible, game-scoped copies."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLANS = json.loads((HERE / 'sdk_sources.json').read_text())
VERSION = '20261203-datefix1'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def adapt(relative, data):
    plan = PLANS[relative]
    if sha(data) != plan['sha256']:
        raise ValueError('Unsupported 573 SDK source: ' + relative)
    source = data.decode('utf-8')
    end = plan['root_end']
    if source[:end].count('globalThis') != 2:
        raise ValueError('SDK root marker mismatch')
    pairs = [(plan['reader'], plan['replacement']),
             (plan['date_lock']['reader'], plan['date_lock']['replacement'])]
    out = source[:end].replace('globalThis', '__rc2RootX') + source[end:]
    for before, after in pairs:
        if out.count(before) != 1 or len(after) > len(before):
            raise ValueError('SDK marker mismatch: ' + relative)
        out = out.replace(before, after.ljust(len(before)))
    if len(out.encode('utf-16-le')) != len(source.encode('utf-16-le')):
        raise ValueError('Protected source length changed')
    restored = out
    for before, after in reversed(pairs):
        restored = restored.replace(after.ljust(len(before)), before)
    restored = restored.replace('__rc2RootX', 'globalThis')
    if restored != source:
        raise ValueError('SDK source restoration failed')
    return out.encode('utf-8')


def prepare():
    """Validate all inputs before writing only reproducible private copies."""
    output = {rel: adapt(rel, (HERE / 'static' / rel).read_bytes()) for rel in PLANS}
    report = {'version': VERSION, 'scope': '573 localhost replay only', 'files': {}}
    for relative, data in output.items():
        target = HERE / 'replay/sdk_compat' / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        report['files'][relative] = {'source_sha256': PLANS[relative]['sha256'],
                                     'output_sha256': sha(data), 'bytes': len(data)}
    return output, report


def helper(port):
    # UAT-named documents work only when served by this explicit local port.
    # No prototype-wide Function.toString or Date replacement.
    gate = ("location.protocol==='http:'&&location.port===" + json.dumps(str(port)) +
            "&&['127.0.0.1','localhost','uat-wbgame.jlfafafa3.com'].indexOf(location.hostname)!==-1" +
            "&&/^\\/rc2(?:\\/|$)/.test(location.pathname)")
    pairs = [('__rc2RootX', 'globalThis')]
    for plan in PLANS.values():
        for before, after in [(plan['reader'], plan['replacement']),
                              (plan['date_lock']['reader'], plan['date_lock']['replacement'])]:
            pairs.append((after.ljust(len(before)), before))
    code = 'var _h=' + gate + ';\n'
    code += "var __rc2RootX=(function(){var real=globalThis;if(!_h||location.hostname==='uat-wbgame.jlfafafa3.com')return real;var get=Reflect.get,set=Reflect.set;"
    code += "var loc=new Proxy(real.location,{get:function(t,k){if(k==='hostname')return 'uat-wbgame.jlfafafa3.com';var v=get(t,k,t);return typeof v==='function'?v.bind(t):v;}});var bound=new Map(),keys=new Set(['addEventListener','removeEventListener','dispatchEvent','fetch','btoa','atob','getComputedStyle','matchMedia','postMessage','setTimeout','setInterval','clearTimeout','clearInterval','requestAnimationFrame','cancelAnimationFrame','queueMicrotask']);"
    code += "return new Proxy(real,{get:function(t,k){var v=get(t,k,t);if(v===real.location)return loc;if(typeof v==='function'&&(keys.has(k)||(!Object.prototype.hasOwnProperty.call(v,'prototype')&&Function.prototype.toString.call(v).indexOf('[native code]')!==-1))){if(!bound.has(v))bound.set(v,v.bind(t));return bound.get(v);}return v;},set:function(t,k,v){return set(t,k,v,t);}});})();\n"
    code += 'var _j=function(f,o){var s=f.call(o);'
    for after, before in pairs:
        code += 's=s.split(' + json.dumps(after) + ').join(' + json.dumps(before) + ');'
    code += 'return s;};\n'
    # Query version also invalidates immutable cached originals.
    code += '(function(){if(!_h)return;var paths=' + json.dumps(['/' + x for x in PLANS]) + ';'
    code += "function fix(v){try{var u=new URL(v,location.href);if(u.origin===location.origin&&paths.indexOf(u.pathname)!==-1){u.searchParams.set('rc2_sdk'," + json.dumps(VERSION) + ");return u.href;}}catch(e){}return v;}"
    code += "var p=HTMLScriptElement.prototype,d=Object.getOwnPropertyDescriptor(p,'src');if(d&&d.set&&d.configurable)Object.defineProperty(p,'src',Object.assign({},d,{set:function(v){d.set.call(this,fix(v));}}));"
    code += "var o=XMLHttpRequest.prototype.open;XMLHttpRequest.prototype.open=function(m,u){arguments[1]=fix(u);return o.apply(this,arguments)};"
    code += "var f=window.fetch;if(f)window.fetch=function(i,n){if(typeof i==='string')i=fix(i);else if(i&&i.url){var u=fix(i.url);if(u!==i.url)i=new Request(u,i);}return f.call(this,i,n);};})();\n"
    return code


if __name__ == '__main__':
    _, report = prepare()
    print(json.dumps(report, indent=2))
