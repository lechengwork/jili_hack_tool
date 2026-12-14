// Isolated original 21c8e protobuf factory, using source-bound native evidence.
const fs=require('fs'),vm=require('vm'),crypto=require('crypto');
const pb=require('protobufjs/minimal');
const requirements=JSON.parse(fs.readFileSync(__dirname+'/codec_probe_requirements.json'));
for(const [file,key]of [['customProto.factory.js','factory_sha256'],['outer_constants.json','outer_constants_sha256']])if(crypto.createHash('sha256').update(fs.readFileSync(__dirname+'/'+file)).digest('hex')!==requirements[key])throw Error('Original codec artifact changed: '+file);
const evidence=JSON.parse(fs.readFileSync(__dirname+'/codec_runtime_evidence.json'));
if(evidence.sha256!==requirements.sha256)throw Error('Current source evidence mismatch');
const guards={};for(const key of requirements.guard_methods){if(typeof evidence.guard_values[key]!=='boolean')throw Error('Missing original guard: '+key);guards[key]=()=>evidence.guard_values[key];}
const natives={Array,Object,Number,String,Boolean,TypeError,isFinite,parseInt},aliases={};
for(const [alias,key]of Object.entries(requirements.helper_contracts)){if(!(key in natives))throw Error('Unknown helper');aliases[alias]=natives[key];}
const constants=JSON.parse(fs.readFileSync(__dirname+'/outer_constants.json'));
const context=vm.createContext({...constants,...requirements.outer_guard_constants,...aliases,l5l:guards,W3i:undefined});
const mod={exports:{}};
Object.assign(context,{__mod:mod,__require:name=>{if(name!=='protobufjs/minimal')throw Error('Unexpected dependency');return Object.assign({},pb,{roots:{}});}});
vm.runInContext('__factory=('+fs.readFileSync(__dirname+'/customProto.factory.js','utf8')+');__factory({},__require,__mod,{},{})',context,{timeout:1000});
if(!mod.exports.gmeProto)throw Error('Current original gmeProto missing');
module.exports=mod.exports.gmeProto;
