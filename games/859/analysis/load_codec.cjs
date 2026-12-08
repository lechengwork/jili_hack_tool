// Isolated original factory. Fail closed without current-browser guard/native evidence.
const fs=require('fs'),vm=require('vm'),crypto=require('crypto');
const pb=require('protobufjs/minimal');
const requirements=JSON.parse(fs.readFileSync(__dirname+'/codec_probe_requirements.json'));
for(const [file,key]of [['customProto.factory.js','factory_sha256'],['outer_constants.json','outer_constants_sha256']])if(crypto.createHash('sha256').update(fs.readFileSync(__dirname+'/'+file)).digest('hex')!==requirements[key])throw Error('Original codec artifact changed: '+file);
const evidencePath=process.env.JILI859_RUNTIME_EVIDENCE||(__dirname+'/codec_runtime_evidence.json');
if(!evidencePath)throw Error('859 native browser evidence required; codec is not capture-ready');
const evidence=JSON.parse(fs.readFileSync(evidencePath));
if(evidence.sha256!==requirements.sha256)throw Error('859 source evidence mismatch');
const guardValues=evidence.guard_values||{},nativeAliases=evidence.native_aliases||{};
const guards={};for(const key of requirements.guard_methods){if(typeof guardValues[key]!=='boolean')throw Error('Missing original guard: '+key);guards[key]=()=>guardValues[key];}
const natives={Array,Object,Number,String,Boolean,TypeError,isFinite,parseInt};
const aliases={};for(const [alias,key]of Object.entries(nativeAliases)){if(!(key in natives)||!/^[A-Za-z_$][A-Za-z0-9_$]*$/.test(alias))throw Error('Invalid native alias evidence');aliases[alias]=natives[key];}
// Normalize only standard utility helpers in this isolated codec harness. The
// wire encoder/decoder bodies and observed original guard values stay intact.
for(const [alias,key]of Object.entries(requirements.helper_contracts||{})){if(!(key in natives)||!/^[A-Za-z_$][A-Za-z0-9_$]*$/.test(alias))throw Error('Invalid helper contract');aliases[alias]=natives[key];}
const constants=JSON.parse(fs.readFileSync(__dirname+'/outer_constants.json'));
const context=vm.createContext({...constants,...aliases,M3H:guards,n5N:undefined});
const factory=vm.runInContext('('+fs.readFileSync(__dirname+'/customProto.factory.js','utf8')+')',context,{timeout:1000});
const mod={exports:{}};
// Invoke within the timed VM, not as an unbounded host callback.
Object.assign(context,{__factory:factory,__mod:mod,__require:name=>{if(name!=='protobufjs/minimal')throw Error('Unexpected module dependency');return pb;}});
vm.runInContext('__factory({},__require,__mod,{},{})',context,{timeout:1000});
if(!mod.exports.fg5jpProto)throw Error('Original fg5jpProto missing');
module.exports=mod.exports.fg5jpProto;
