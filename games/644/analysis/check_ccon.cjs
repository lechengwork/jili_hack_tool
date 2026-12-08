// Execute only the original Cocos CCON container decoder, never the engine/game.
const fs=require('fs'),vm=require('vm'),crypto=require('crypto'),acorn=require('../../../node_modules/acorn');
const request=JSON.parse(fs.readFileSync(0,'utf8')),source=fs.readFileSync(request.engine,'utf8');
if(crypto.createHash('sha256').update(source).digest('hex')!==request.engine_sha256)throw Error('engine source changed');
if(!source.includes('C.internal.decodeCCONBinary=Uc'))throw Error('original decoder binding changed');
const start=source.indexOf('function Uc(t){'),end=source.indexOf('var Gc=',start);
if(start<0||end<0)throw Error('original decoder boundaries unresolved');
const factory=source.slice(start,end);const ast=acorn.parse(factory,{ecmaVersion:'latest'});
if(ast.body.length!==1||ast.body[0].type!=='FunctionDeclaration')throw Error('not an isolated decoder');
const context=vm.createContext({TextDecoder,DataView,Uint8Array,Gc:Error,tt:()=> 'invalid CCON',Lc:function(document,chunks){this.document=document;this.chunks=chunks;}});
vm.runInContext(factory,context,{timeout:1000});const rows=[];
for(const path of request.files){
 const bytes=fs.readFileSync(path);context.__bytes=bytes;
 vm.runInContext('__decoded=Uc(__bytes)',context,{timeout:1000});
 const value=context.__decoded;
 rows.push({path,document:value.document,chunks:value.chunks.map(v=>({bytes:v.byteLength,sha256:crypto.createHash('sha256').update(v).digest('hex')}))});
}
const sample=fs.readFileSync(request.files[0]);let rejected=0;
for(const kind of ['magic','version','total','json_length']){
 const bytes=Buffer.from(sample);bytes.writeUInt32LE(kind==='magic'?0:kind==='version'?99:0xffffffff,{magic:0,version:4,total:8,json_length:12}[kind]);context.__bytes=bytes;
 try{vm.runInContext('Uc(__bytes)',context,{timeout:1000});throw Error('invalid CCON accepted')}catch(e){if(e.message==='invalid CCON accepted')throw e;rejected++;}
}
process.stdout.write(JSON.stringify({decoder_sha256:crypto.createHash('sha256').update(factory).digest('hex'),invalid_headers_rejected:rejected,rows}));
