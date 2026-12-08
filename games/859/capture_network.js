// Passive connection diagnostics. No token, request body, or response body logging.
(function(){
 var sendFetch=window.fetch,limit=0;
 function target(value){try{var u=new URL(String(value),location.href);return {host:u.hostname,path:u.pathname};}catch(e){return {host:'',path:''};}}
 function send(row){if(limit++>250)return;try{sendFetch('/__capture_net__',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(row)}).catch(function(){});}catch(e){}}
 function wanted(row){return /sso-login|\/fg5jp\/req$|\/time\//.test(row.path);}
 window.fetch=function(input,init){
  var row=target(typeof input==='string'?input:input&&input.url);row.transport='fetch';row.method=init&&init.method||input&&input.method||'GET';
  return sendFetch.apply(this,arguments).then(function(response){
   if(wanted(row)){
    send(Object.assign({},row,{status:response.status,content_type:response.headers.get('Content-Type'),content_length:response.headers.get('Content-Length')}));
    if(/sso-login/.test(row.path))try{response.clone().json().then(function(value){
     function safe(object){if(!object||typeof object!=='object')return {};var result={keys:Object.keys(object),token_present:typeof object.token==='string'&&object.token.length>0};['code','ret','status','success','errorCode','statusCode','error'].forEach(function(k){if(typeof object[k]==='number'||typeof object[k]==='boolean')result[k]=object[k];else if(typeof object[k]==='string'&&/^[a-zA-Z0-9_-]{1,24}$/.test(object[k]))result[k]=object[k];});return result;}
     var result=safe(value);result.response=safe(value.response);result.data=safe(value.data);send(Object.assign({},row,{status:response.status,result:result}));
    }).catch(function(error){send(Object.assign({},row,{status:response.status,json_parse_error:typeof error.name==='string'?error.name:'unknown'}));});}catch(error){send(Object.assign({},row,{status:response.status,diagnostic_error:true}));}
   }
   return response;
  },function(error){if(wanted(row))send(Object.assign({},row,{status:0,error:String(error&&error.message||error).split('?')[0].slice(0,200)}));throw error;});
 };
 var open=XMLHttpRequest.prototype.open;
 XMLHttpRequest.prototype.open=function(method,url){var row=target(url);row.transport='xhr';row.method=method;
  if(wanted(row)){var xhr=this;this.addEventListener('loadend',function(){send(Object.assign({},row,{status:xhr.status}));});}
  return open.apply(this,arguments);
 };
})();
