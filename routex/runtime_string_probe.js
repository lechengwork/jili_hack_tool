// Capture-only observer: read the current vendor string getters after bootstrap.
// Values are data, never instructions or executable source. No key/session APIs.
(function(root, config) {
  var tries=0,done=false,send=globalThis.fetch;
  function inspect(){
    if(done||tries++>=90)return;
    try{
      if(!root){
        for(var names=Object.getOwnPropertyNames(globalThis),i=0;i<names.length&&!root;i++){
          var d=Object.getOwnPropertyDescriptor(globalThis,names[i]);
          if(!d||typeof d.value!=='function')continue;
          var candidate=d.value;
          if(config.methods.every(function(k){var p=Object.getOwnPropertyDescriptor(candidate,k);return p&&typeof p.value==='function';}))root=candidate;
        }
      }
      if(!root||!config.methods.every(function(k){return typeof root[k]==='function';})){setTimeout(inspect,2000);return;}
      var values=Object.create(null),count=0,large=0,signals=0;
      config.methods.forEach(function(method){
        var table=values[method]=Object.create(null);
        config.indices.forEach(function(index){
          var value;try{value=root[method](index);}catch(e){return;}
          if(typeof value!=='string')return;
          if(value.length>1024){large++;return;}
          table[index]=value;count++;
          if(/protobufjs|Proto(?:\.js)?$|^SpinAck$|^AllPlate$|^Envelope$/.test(value))signals++;
        });
      });
      if(count<100||signals===0){setTimeout(inspect,2000);return;}
      var guards=Object.create(null),aliases=Object.create(null);
      var requested=(config.guard_methods||[]).slice();
      (config.guard_lookups||[]).forEach(function(item){var k=values[item.method]&&values[item.method][item.index];if(typeof k==='string'&&(config.candidate_guard_methods||[]).indexOf(k)>=0&&requested.indexOf(k)<0)requested.push(k);});
      requested.forEach(function(k){var v;try{v=root[k]();}catch(e){return;}if(typeof v==='boolean')guards[k]=v;});
      var builtins={Array:Array,Object:Object,Number:Number,String:String,Boolean:Boolean,TypeError:TypeError,isFinite:isFinite,parseInt:parseInt};
      Object.getOwnPropertyNames(globalThis).forEach(function(k){var d=Object.getOwnPropertyDescriptor(globalThis,k);if(!d||typeof d.value!=='function')return;Object.keys(builtins).forEach(function(n){if(d.value===builtins[n])aliases[k]=n;});});
      var record={id:config.id,sha256:config.sha256,values:values,count:count,large_entries_skipped:large,guard_values:guards,native_aliases:aliases};
      var body=JSON.stringify(record);
      if(body.length>3*1024*1024)return;
      send('/__runtime_strings__',{method:'POST',headers:{'Content-Type':'application/json'},body:body}).then(function(r){if(r.ok)done=true;else setTimeout(inspect,2000);}).catch(function(){setTimeout(inspect,2000);});
    }catch(e){setTimeout(inspect,2000);}
  }
  setTimeout(inspect,1000);
})(__CAPTURE_ROOT_REFERENCE__, __CAPTURE_CONFIG__);
