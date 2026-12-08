// Resolve aliases by lexical function scope. Never choose among ambiguous tables.
const fs=require('fs'),vm=require('vm'),acorn=require('../../../node_modules/acorn');
const source=fs.readFileSync(process.argv[2],'utf8'),ast=acorn.parse(source,{ecmaVersion:'latest'});
const ctx=vm.createContext({window:{},location:{href:'https://uat-wbgame.jlfafafa3.com/fullhouse9/?gameID=588'},URL,System:{register(){}}});
try{vm.runInContext(source,ctx,{timeout:3000});}catch(e){console.log('Bootstrap observation:',e.name,e.message);}
let rotated=0;
function rotate(n){if(!n||typeof n!=="object")return;
 if(n.type==="CallExpression"&&n.callee.type==="FunctionExpression"&&n.arguments.length===2&&n.arguments[0].type==="Identifier"&&n.arguments[1].type==="Literal"&&typeof n.arguments[1].value==="number"&&source.slice(n.callee.start,n.callee.end).includes("parseInt")){
  try{vm.runInContext("("+source.slice(n.start,n.end)+")",ctx,{timeout:500});rotated++;}catch(e){throw Error("String table rotation unresolved: "+e.message);}
 }
 for(const v of Object.values(n)){if(Array.isArray(v))v.forEach(rotate);else if(v&&typeof v==="object")rotate(v);}
}
rotate(ast);console.log("Verified original string-table rotations",rotated);
const root={parent:null,bindings:new Map()},scopes=new WeakMap();
function binding(scope,name){while(scope){if(scope.bindings.has(name))return scope.bindings.get(name);scope=scope.parent;}return null;}
function add(scope,name){if(!scope.bindings.has(name))scope.bindings.set(name,{name,scope,values:[],direct:false});return scope.bindings.get(name);}
function visit(n,scope){if(!n||typeof n!=='object')return;
 if(n.type==='FunctionDeclaration'){add(scope,n.id.name).direct=scope===root;}
 if(['FunctionDeclaration','FunctionExpression','ArrowFunctionExpression'].includes(n.type)){
  const child={parent:scope,bindings:new Map()};for(const p of n.params)if(p.type==='Identifier')add(child,p.name);
  if(n.type==='FunctionExpression'&&n.id)add(child,n.id.name);
  scopes.set(n,scope);visit(n.body,child);return;
 }
 scopes.set(n,scope);
 if(n.type==='VariableDeclarator'&&n.id.type==='Identifier'){const b=add(scope,n.id.name);if(n.init)b.values.push({expr:n.init,scope});}
 for(const v of Object.values(n)){if(Array.isArray(v))v.forEach(x=>visit(x,scope));else if(v&&typeof v==='object')visit(v,scope);}
}
visit(ast,root);
function assignments(n){if(!n||typeof n!=='object')return;if(n.type==='AssignmentExpression'&&n.left.type==='Identifier'){const b=binding(scopes.get(n),n.left.name);if(b)b.values.push({expr:n.right,scope:scopes.get(n)});}
 for(const v of Object.values(n)){if(Array.isArray(v))v.forEach(assignments);else if(v&&typeof v==='object')assignments(v);}}
assignments(ast);
function resolve(b,seen=new Set()){
 if(!b||seen.has(b))return null;seen.add(b);
 if(b.direct)return b.name;
 if(!b.values.length)return null;
 const targets=b.values.map(({expr,scope})=>expr.type==='Identifier'?resolve(binding(scope,expr.name),new Set(seen)):null);
 return targets.every(x=>x&&x===targets[0])?targets[0]:null;
}
const edits=[];
function decode(n){if(!n||typeof n!=='object')return;
 if(n.type==='CallExpression'&&n.callee.type==='Identifier'&&n.arguments.length===1&&n.arguments[0].type==='Literal'&&typeof n.arguments[0].value==='number'){
  const name=resolve(binding(scopes.get(n),n.callee.name));
  if(name)try{const v=vm.runInContext(name+'('+n.arguments[0].value+')',ctx,{timeout:30});if(typeof v==='string')edits.push([n.start,n.end,JSON.stringify(v)]);}catch{}
 }
 for(const v of Object.values(n)){if(Array.isArray(v))v.forEach(decode);else if(v&&typeof v==='object')decode(v);}
}
decode(ast);let out=source;for(const [a,b,v]of edits.sort((a,b)=>b[0]-a[0]))out=out.slice(0,a)+v+out.slice(b);
fs.writeFileSync(process.argv[3],out);console.log(JSON.stringify({source:process.argv[2],replacements:edits.length}));
