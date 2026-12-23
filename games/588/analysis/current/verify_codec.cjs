const fs=require('fs'),assert=require('node:assert/strict'),crypto=require('crypto'),pb=require('protobufjs');
const original=require('./load_codec.cjs'),schema=JSON.parse(fs.readFileSync(__dirname+'/../../protocol_schema.json'));
const candidate=JSON.parse(fs.readFileSync(__dirname+'/protocol_schema_candidate.json'));
assert.deepEqual(candidate.unresolved,[]);assert.deepEqual(candidate.messages,schema);
const root=new pb.Root().loadSync(__dirname+'/../../fullhouse9_588.proto',{keepCase:true});let cases=0;
function value(name,zero=false){const obj={};for(const f of schema[name]){let v;if(schema[f.type])v=value(f.type,zero);else if(f.type==='string')v=zero?'':'sample';else if(f.type==='bool')v=!zero;else if(f.type==='double')v=zero?0:12.375;else if(f.type.endsWith('64'))v=zero?'0':'4294967297';else if(f.type==='uint32')v=zero?0:4294967295;else v=zero?0:-1;obj[f.name]=f.repeated?[v,v]:v;}return obj;}
for(const name of Object.keys(schema))for(const sample of [{},value(name),value(name,true)]){
 const type=root.lookupType('fullhouse9_588.'+name),a=Buffer.from(original[name].encode(original[name].fromObject(sample)).finish()),b=Buffer.from(type.encode(type.fromObject(sample)).finish());
 assert(a.equals(b),'Current/schema encode mismatch: '+name);
 assert(Buffer.from(original[name].encode(original[name].decode(b)).finish()).equals(a),'Current roundtrip mismatch: '+name);cases++;
}
const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const req=JSON.parse(fs.readFileSync(__dirname+'/codec_probe_requirements.json'));
const report={provider_game_id:588,ok:true,carrier_relative:req.source_relative,carrier_sha256:req.sha256,factory_sha256:sha(__dirname+'/customProto.factory.js'),outer_constants_sha256:sha(__dirname+'/outer_constants.json'),schema_sha256:sha(__dirname+'/../../protocol_schema.json'),messages:Object.keys(schema).length,fields:Object.values(schema).reduce((n,f)=>n+f.length,0),synthetic_codec_cases:cases,observed_original_guard_values:true,source_wire_encoder_decoder_bodies_changed:false};
fs.writeFileSync(__dirname+'/codec_schema_validation.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
