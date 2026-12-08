// Current THB / 588 factory only. Unresolved mapper calls fail closed.
const fs=require('fs'),vm=require('vm');
const pb=require('protobufjs/minimal');
const unresolved=()=>{throw Error('Unresolved original string mapper');};
const context=vm.createContext({_0x14e32b:unresolved,_0x3a4c60:unresolved,_0x46b1:unresolved,_0x35d5:unresolved});
const source=fs.readFileSync(__dirname+'/customProto.factory.js','utf8');
const factory=vm.runInContext('('+source+')',context,{timeout:1000});
const mod={exports:{}};
factory({},name=>{if(name!=='protobufjs/minimal')throw Error('Unexpected module: '+name);return pb;},mod,{},{});
module.exports=mod.exports.customProto;
if(require.main===module)for(const [name,c]of Object.entries(module.exports))console.log(name,typeof c==='function'?Object.keys(c.prototype):'enum');
