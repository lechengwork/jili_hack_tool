const fs=require('fs'),acorn=require('../../../node_modules/acorn'),codec=require('./load_codec.cjs');
function walk(n,fn){if(!n||typeof n!=='object')return;fn(n);for(const v of Object.values(n)){if(Array.isArray(v))v.forEach(x=>walk(x,fn));else if(v&&typeof v==='object')walk(v,fn);}}
const prop=n=>n?.type==='MemberExpression'?(n.computed?n.property.value:n.property.name):undefined;
const schema={};
for(const [name,c] of Object.entries(codec)){
 if(typeof c!=="function")continue;
 const ast=acorn.parse('('+c.decode.toString()+')',{ecmaVersion:'latest'});let sw;walk(ast,n=>{if(n.type==='SwitchStatement')sw=n;});
 schema[name]=[];
 for(const cs of sw.cases){if(!cs.test)continue;
  let field,type,nestedType;let repeated=false;
  walk(cs,n=>{
   if(n.type==='MemberExpression'&&Object.hasOwn(c.prototype,prop(n))&&prop(n)!=='toJSON')field??=prop(n);
   if(n.type==='CallExpression'){
    const p=prop(n.callee);
    if(p==='push')repeated=true;
    if(['int32','uint32','sint32','int64','uint64','sint64','fixed32','sfixed32','fixed64','sfixed64','float','double','bool','string','bytes'].includes(p))type=p;
    if(p==='decode')nestedType=prop(n.callee.object);
   }
  });
  type=nestedType||type;
  if(!field||!type)throw Error('Unresolved '+name+'.'+cs.test.value);
  schema[name].push({number:cs.test.value,name:field,type,repeated});
 }
}
fs.writeFileSync(__dirname+'/../protocol_schema.json',JSON.stringify(schema,null,2)+'\n');
let proto='syntax = "proto3";\npackage fullhouse9_588;\n// Extracted from the original frontend codec. No enum meanings inferred.\n';
for(const [name,fields]of Object.entries(schema)){proto+='\nmessage '+name+' {\n';for(const f of fields)proto+='  '+(f.repeated?'repeated ':'')+f.type+' '+f.name+' = '+f.number+';\n';proto+='}\n';}
fs.writeFileSync(__dirname+'/../fullhouse9_588.proto',proto);console.log('588 original codec schema:',Object.keys(schema).length,'messages');
