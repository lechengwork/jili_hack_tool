"""Source-pinned local SDK inspection of the original WebSocket descriptor."""
import hashlib,json
PATH='aeon/3.8/web-mobile/assets/aeon-script/index.13bc5.js'
SHA='358649bd238f7a870b1daaaca84e78b7735b39210315d0fc08fb4a42f23fe16b'
PAIRS=[('s_X.call(c2b)','_j(s_X,c2b)'),('function o3L(m9M,L8h){if(k_2a[k_2a.R6DX(15618)]()){return d67[Z3uM](m9M,L8h);}}','function o3L(m9M,L8h){return _j.n(d67[Z3uM],m9M,L8h);}')]
def prepare(root):
 data=(root/PATH).read_bytes()
 if hashlib.sha256(data).hexdigest()!=SHA:raise ValueError('Unverified 644 SDK source')
 source=data.decode();out=source
 for before,after in PAIRS:
  if out.count(before)!=1 or len(after)>len(before):raise ValueError('644 SDK reader marker mismatch')
  out=out.replace(before,after.ljust(len(before)))
 restored=out
 for before,after in reversed(PAIRS):restored=restored.replace(after.ljust(len(before)),before)
 if restored!=source or len(out.encode('utf-16-le'))!=len(source.encode('utf-16-le')):raise ValueError('644 SDK source restoration mismatch')
 return {PATH:out.encode()},{'scope':'644 21c8e local HTTP replay only','files':{PATH:{'source_sha256':SHA,'output_sha256':hashlib.sha256(out.encode()).hexdigest()}},'reversible':True,'original_static_unchanged':True,'global_prototype_toString_modified':False}
def helper(port):
 pairs=[(after.ljust(len(before)),before)for before,after in PAIRS]
 return """var __644ws=WebSocket;var __644wasm={instantiate:WebAssembly.instantiate,compile:WebAssembly.compile};var __644gate=location.protocol==='http:'&&location.hostname==='uat-wbgame.jlfafafa3.com'&&location.port===PORT&&/^\\/gme(?:\\/|$)/.test(location.pathname);var _j=function(f,o){var s=f.call(o);if(__644gate)PAIRS.forEach(function(p){s=s.split(p[0]).join(p[1]);});return s;};_j.n=function(f,o,k){if(__644gate&&((o===window&&k==='WebSocket')||(o===WebAssembly&&Object.prototype.hasOwnProperty.call(__644wasm,k)))){var standin={};Object.defineProperty(standin,k,{value:k==='WebSocket'?__644ws:__644wasm[k],configurable:true,writable:true});var result=f(standin,k);return result;}return f(o,k);};\n""".replace('PORT',json.dumps(str(port))).replace('PAIRS',json.dumps(pairs))
