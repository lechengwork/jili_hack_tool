const fs=require('fs'),crypto=require('crypto');
const pb=require('protobufjs');
const original=require('./load_codec.cjs');
const schema=JSON.parse(fs.readFileSync(__dirname+'/../protocol_schema.json','utf8'));
const root=pb.loadSync(__dirname+'/../fullhouse9_588.proto');let cases=0;
function value(name,explicitZero=false){const obj={};for(const f of schema[name]){
 let v;if(schema[f.type])v=value(f.type,explicitZero);else if(f.type==='bool')v=!explicitZero;else if(f.type==='double')v=explicitZero?0:12.375;else v=explicitZero?0:f.type==='int32'?-1:4294967295;
 obj[f.name]=f.repeated?[v,v]:v;
 }return obj;}
for(const name of Object.keys(schema))for(const sample of [{},value(name),value(name,true)]){
 const type=root.lookupType('fullhouse9_588.'+name),a=Buffer.from(original[name].encode(original[name].fromObject(sample)).finish()),b=Buffer.from(type.encode(type.fromObject(sample)).finish());
 if(!a.equals(b))throw Error('Original/schema encode mismatch '+name);
 const backOriginal=Buffer.from(original[name].encode(original[name].decode(b)).finish());
 const backSchema=Buffer.from(type.encode(type.decode(a)).finish());
 if(!a.equals(backOriginal)||!a.equals(backSchema))throw Error('Schema roundtrip mismatch '+name);cases++;
}
const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const report={provider_game_id:588,ok:true,source:'THB JILI fullhouse9/assets/game/index.074e9.js',carrier_sha256:sha(__dirname+'/../capture_static_thb/fullhouse9/assets/game/index.074e9.js'),factory_sha256:sha(__dirname+'/customProto.factory.js'),schema_sha256:sha(__dirname+'/../protocol_schema.json'),messages:Object.keys(schema).length,synthetic_codec_cases:cases,real_payloads_verified:0,scope:'original codec versus independently loaded protobuf schema; not live SPIN, envelope, signature, math or replay validation'};
fs.writeFileSync(__dirname+'/codec_schema_validation.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
