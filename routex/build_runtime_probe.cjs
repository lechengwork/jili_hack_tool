// Static metadata only. Never executes the vendor program.
const fs=require('fs'),crypto=require('crypto'),acorn=require('../node_modules/acorn');
function build(source,relative){
 const ast=acorn.parse(source,{ecmaVersion:'latest'}),first=ast.body.find(n=>n.type==='ExpressionStatement'&&n.expression.type==='AssignmentExpression'&&n.expression.left.type==='MemberExpression'&&n.expression.left.object.type==='Identifier');
 if(!first)return null;
 const left=first.expression.left,root=left.object.name,globalSlot=left.property.value;
 if(typeof globalSlot!=='number'&&left.property.type!=='Identifier')return null;
 const counts=new Map(),aliases=new Set([root]),getters=new Set(),guards=new Set();
 function walk(n,fn,parent=null){if(!n||typeof n!=='object')return;fn(n,parent);for(const v of Object.values(n)){if(Array.isArray(v))v.forEach(x=>walk(x,fn,n));else if(v&&typeof v==='object')walk(v,fn,n);}}
 walk(ast,n=>{
  if(n.type==='AssignmentExpression'&&n.left.type==='Identifier'&&n.right.type==='Identifier'&&n.right.name===root)aliases.add(n.left.name);
  if(n.type==='VariableDeclarator'&&n.id.type==='Identifier'&&n.init?.type==='Identifier'&&n.init.name===root)aliases.add(n.id.name);
  if(n.type==='AssignmentExpression'&&n.right.type==='Identifier'&&n.right.name===root&&n.left.type==='MemberExpression'&&n.left.object.type==='MemberExpression'&&n.left.object.object.name===root){
   const slot=n.left.object.property;const same=left.computed?slot.value===globalSlot:slot.name===left.property.name;
   if(same){const key=n.left.computed?n.left.property.value:n.left.property.name;if(typeof key==='string')aliases.add(key);}
  }
  if(n.type==='AssignmentExpression'&&n.left.type==='MemberExpression'&&n.left.object.name===root&&n.right.type==='FunctionExpression'&&n.right.body.end-n.right.body.start<400){
   const key=n.left.computed?n.left.property.value:n.left.property.name;if(typeof key==='string'){getters.add(key);if(n.right.params.length===0)guards.add(key);}
  }
  if(n.type==='CallExpression'&&n.callee.type==='MemberExpression'&&n.callee.object.name===root&&n.arguments.length===1){
   const key=n.callee.computed?n.callee.property.value:n.callee.property.name;
   if(typeof key==='string')counts.set(key,(counts.get(key)||0)+1);
  }
 });
 counts.clear();
 walk(ast,n=>{if(n.type==='CallExpression'&&n.callee.type==='MemberExpression'&&n.arguments.length===1){
  const key=n.callee.computed?n.callee.property.value:n.callee.property.name;
  if(getters.has(key))counts.set(key,(counts.get(key)||0)+1);
 }});
 const methods=[...counts].filter(([k,count])=>getters.has(k)&&count>=20).sort((a,b)=>b[1]-a[1]).slice(0,2).map(([k])=>k);
 if(!methods.length)return null;
 const indices=new Set();
 const usedGuards=new Set();
 const guardLookups=new Map();
 walk(ast,(n,parent)=>{if(n.type==='CallExpression'&&n.callee.type==='MemberExpression'&&n.arguments.length===1&&n.arguments[0].type==='Literal'&&Number.isInteger(n.arguments[0].value)){
  const key=n.callee.computed?n.callee.property.value:n.callee.property.name;const value=n.arguments[0].value;
  if(methods.includes(key)&&value>=0&&value<20000)indices.add(value);
 }
 if(n.type==='CallExpression'&&n.callee.type==='MemberExpression'&&n.arguments.length===0&&n.callee.object.type==='Identifier'&&n.callee.object.name!==root&&aliases.has(n.callee.object.name)){
  const key=n.callee.computed?n.callee.property.value:n.callee.property.name;if(guards.has(key))usedGuards.add(key);
  const lookup=n.callee.property;
  const predicate=(parent?.type==='UnaryExpression'&&parent.operator==='!')||((parent?.type==='IfStatement'||parent?.type==='ConditionalExpression')&&parent.test===n);
  if(predicate&&n.callee.computed&&lookup.type==='CallExpression'&&lookup.callee.type==='MemberExpression'&&lookup.arguments.length===1&&lookup.arguments[0].type==='Literal'&&Number.isInteger(lookup.arguments[0].value)){
   const method=lookup.callee.computed?lookup.callee.property.value:lookup.callee.property.name,index=lookup.arguments[0].value;
   if(methods.includes(method)&&indices.has(index))guardLookups.set(method+':'+index,{method,index});
  }
 }});
 const sha=crypto.createHash('sha256').update(source).digest('hex');
 return {id:sha.slice(0,16),source_relative:relative,sha256:sha,root_name:root,global_names:[...aliases],methods,guard_methods:[...usedGuards].filter(k=>!methods.includes(k)),guard_lookups:[...guardLookups.values()],candidate_guard_methods:[...guards].filter(k=>!methods.includes(k)),indices:[...indices].sort((a,b)=>a-b),source:'static getter-call inventory; values require current native browser runtime'};
}
module.exports={build};
if(require.main===module){try{const source=fs.readFileSync(process.argv[2],'utf8'),out=build(source,process.argv[3]);process.stdout.write(JSON.stringify(out));}catch(e){process.stderr.write(e.name+': '+e.message+'\n');process.exitCode=1;}}
