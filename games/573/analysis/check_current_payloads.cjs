// Independent current TADA rcProto2 encode/decode against newly captured math.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict'),crypto=require('crypto');
const acorn=require('../../../node_modules/acorn'),pb=require('../../545/runtime/node_modules/protobufjs/minimal');
const factorySource=fs.readFileSync(process.argv[2],'utf8'),context={};
function walk(n){if(!n||typeof n!=='object')return;if(n.type==='Identifier'&&/^_0x[0-9a-f]+$/.test(n.name))context[n.name]=function(){};for(const v of Object.values(n)){if(Array.isArray(v))v.forEach(walk);else if(v&&typeof v==='object')walk(v);}}
walk(acorn.parse('('+factorySource+')',{ecmaVersion:'latest'}));
const factory=vm.runInNewContext('('+factorySource+')',context,{timeout:1000}),mod={exports:{}};
factory({},name=>{assert.equal(name,'protobufjs/minimal');return Object.assign({},pb,{roots:{}});},mod,{},{});
const codec=mod.exports.rcProto2;
const clean=v=>Array.isArray(v)?v.map(clean):v&&typeof v==='object'?Object.fromEntries(Object.entries(v).filter(([k])=>k!=='_wire').map(([k,v])=>[k,clean(v)])):v;
const report={ok:true,method:'current original rcProto2 decode/encode and named field comparison',factory_sha256:crypto.createHash('sha256').update(factorySource).digest('hex'),rounds:[]};
for(const file of fs.readdirSync(process.argv[3]).filter(x=>/^\d+\.json$/.test(x)).sort()){
 const obj=JSON.parse(fs.readFileSync(path.join(process.argv[3],file),'utf8'));
 const reader=pb.Reader.create(Buffer.from(obj._wire));let payload;
 while(reader.pos<reader.len){const tag=reader.uint32();if(tag>>>3===1)payload=reader.bytes();else reader.skipType(tag&7);}
 assert(payload,'Missing game payload');
 const decoded=codec.SpinAck.decode(payload);
 assert.deepEqual(JSON.parse(JSON.stringify(codec.SpinAck.toObject(decoded,{defaults:true,arrays:true}))),clean(obj.data));
 assert(Buffer.from(codec.SpinAck.encode(decoded).finish()).equals(payload),'Current original codec byte mismatch');
 report.rounds.push(obj.roundIndexV2);
}
report.verified_rounds=report.rounds.length;assert(report.verified_rounds>0,'No new rounds captured');
fs.writeFileSync(process.argv[4],JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
