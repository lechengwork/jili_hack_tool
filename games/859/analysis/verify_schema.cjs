const fs=require('fs'),crypto=require('crypto');
const pb=require('protobufjs'),original=require('./load_codec.cjs');
const schema=JSON.parse(fs.readFileSync(__dirname+'/../protocol_schema.json'));
const root=new pb.Root().loadSync(__dirname+'/../fg5jp_859.proto',{keepCase:true});let cases=0;
function value(name,zero=false){const obj={};for(const field of schema[name]){let v;if(schema[field.type])v=value(field.type,zero);else if(field.type==='string')v=zero?'':'sample';else if(field.type==='bool')v=!zero;else if(field.type==='double')v=zero?0:12.375;else if(field.type.endsWith('64'))v=zero?'0':'4294967297';else v=zero?0:-1;obj[field.name]=field.repeated?[v,v]:v;}return obj;}
for(const name of Object.keys(schema))for(const sample of [{},value(name),value(name,true)]){
 const type=root.lookupType('fg5jp_859.'+name),a=Buffer.from(original[name].encode(original[name].fromObject(sample)).finish()),b=Buffer.from(type.encode(type.fromObject(sample)).finish());
 if(!a.equals(b))throw Error('Original/schema encode mismatch: '+name);
 if(!Buffer.from(original[name].encode(original[name].decode(b)).finish()).equals(a)||!Buffer.from(type.encode(type.decode(a)).finish()).equals(a))throw Error('Roundtrip mismatch: '+name);cases++;
}
const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const report={provider_game_id:859,ok:true,carrier_sha256:sha(__dirname+'/../capture_static_thb/fg5jp/assets/main/index.60c60.js'),factory_sha256:sha(__dirname+'/customProto.factory.js'),schema_sha256:sha(__dirname+'/../protocol_schema.json'),messages:Object.keys(schema).length,synthetic_codec_cases:cases,observed_original_guard_values:true,standard_helper_contracts_normalized_in_harness:true,browser_helper_alias_identities_measured:false,source_wire_encoder_decoder_bodies_changed:false,scope:'original isolated codec versus independent protobuf schema; outer application and real signatures validated separately'};
fs.writeFileSync(__dirname+'/codec_schema_validation.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
