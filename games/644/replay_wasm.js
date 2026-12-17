// Only the source-pinned original transport receives local mock public keys.
(function(){
 var original=WebAssembly.compile;
 WebAssembly.compile=new Proxy(original,{apply:function(target,self,args){
  var src=args[0],bytes=src instanceof ArrayBuffer?new Uint8Array(src):ArrayBuffer.isView(src)?new Uint8Array(src.buffer,src.byteOffset,src.byteLength):null;
  if(!bytes||bytes.length!==92562)return Reflect.apply(target,self,args);
  return fetch('/__replay_crypto.wasm',{method:'POST',body:bytes}).then(function(response){if(!response.ok)throw new Error('644 local crypto source verification failed');return response.arrayBuffer();}).then(function(patched){return Reflect.apply(target,self,[patched]);});
 }});
})();
