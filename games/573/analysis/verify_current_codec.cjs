// Inspect only the extracted protobuf factory, never System.register gameplay.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict'),crypto=require('crypto');
const acorn=require('../../../node_modules/acorn'),pb=require('../../545/runtime/node_modules/protobufjs/minimal');
const source=fs.readFileSync(process.argv[2],'utf8');
function walk(n,fn){if(!n||typeof n!=='object')return;fn(n);for(const v of Object.values(n)){if(Array.isArray(v))v.forEach(x=>walk(x,fn));else if(v&&typeof v==='object')walk(v,fn);}}
const ctx={};walk(acorn.parse('('+source+')',{ecmaVersion:'latest'}),n=>{if(n.type==='Identifier'&&/^_0x[0-9a-f]+$/.test(n.name))ctx[n.name]=function(){};});
const factory=vm.runInNewContext('('+source+')',ctx,{timeout:1000});
const mod={exports:{}},localpb=Object.assign({},pb,{roots:{}});
factory({},name=>{assert.equal(name,'protobufjs/minimal');return localpb;},mod,{},{});
const prop=n=>n?.type==='MemberExpression'?(n.computed?n.property.value:n.property.name):undefined;
const schema={};
for(const [name,codec] of Object.entries(mod.exports.rcProto2)){
 const ast=acorn.parse('('+codec.decode.toString()+')',{ecmaVersion:'latest'});let sw;
 walk(ast,n=>{if(n.type==='SwitchStatement')sw=n;});assert(sw,name);
 schema[name]=[];
 for(const cs of sw.cases){if(!cs.test)continue;let field,type,repeated=false;
  walk(cs,n=>{
   if(n.type==='MemberExpression'&&Object.hasOwn(codec.prototype,prop(n))&&prop(n)!=='toJSON')field??=prop(n);
   if(n.type==='CallExpression'){
    const p=prop(n.callee);if(p==='push')repeated=true;
    if(['int32','double','bool','string'].includes(p))type=p;
    if(p==='decode')type=prop(n.callee.object);
   }
  });assert(field&&type,'Unresolved '+name+'.'+cs.test.value);
  schema[name].push({number:cs.test.value,name:field,type,repeated});
 }
}
const expected=JSON.parse(fs.readFileSync(__dirname+'/../math_schema.json','utf8'));
assert.deepEqual(schema,expected,'Current original rcProto2 differs from the math schema');
const report={ok:true,method:'field-by-field original protobuf decoder AST comparison',messages:Object.keys(schema).length,
 fields:Object.values(schema).reduce((sum,fields)=>sum+fields.length,0),factory_sha256:crypto.createHash('sha256').update(source).digest('hex'),
 schema_sha256:crypto.createHash('sha256').update(fs.readFileSync(__dirname+'/../math_schema.json')).digest('hex')};
if(process.argv[4])report.carrier_sha256=crypto.createHash('sha256').update(fs.readFileSync(process.argv[4])).digest('hex');
fs.writeFileSync(process.argv[3],JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
