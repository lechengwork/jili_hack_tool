// String-table inspection only; System.register declarations are not executed.
const fs=require('fs'),vm=require('vm'),acorn=require('../../../node_modules/acorn');
const path=require('path');
const file=process.argv[2];
if(!file)throw Error('Provide a local bundle path');
const source=fs.readFileSync(file,'utf8');
const ast=acorn.parse(source,{ecmaVersion:'latest'});
const ctx=vm.createContext({System:{register(){}}});
vm.runInContext(source,ctx,{timeout:3000});
const aliases=new Map();
for(const match of source.matchAll(/(_0x[\da-f]+)\s*=\s*(_0x[\da-f]+)\s*[,;]/g)) {
 if(!aliases.has(match[1]))aliases.set(match[1],new Set());aliases.get(match[1]).add(match[2]);
}
function mapper(name,seen=new Set()){
 if(seen.has(name))return null;seen.add(name);
 const choices=aliases.get(name);
 if(choices){if(choices.size!==1)return null;return mapper([...choices][0],seen);}
 try {return vm.runInContext('typeof '+name,ctx)==='function'?name:null;}catch{return null;}
}
const replacements=[];
function visit(n){
 if(!n||typeof n!=='object')return;
 if(n.type==='CallExpression'&&n.callee.type==='Identifier'&&n.arguments.length===1&&n.arguments[0].type==='Literal'&&typeof n.arguments[0].value==='number'){
  // Multiple independent tables now coexist. Guessing the first mapper that
  // returns a string silently corrupts field names; follow unique aliases only.
  const candidate=mapper(n.callee.name);
  if(candidate)try{
   const value=vm.runInContext(candidate+'('+n.arguments[0].value+')',ctx,{timeout:30});
   if(typeof value==='string')replacements.push([n.start,n.end,JSON.stringify(value)]);
  }catch{}
 }
 for(const value of Object.values(n)){if(Array.isArray(value))value.forEach(visit);else if(value&&typeof value==='object')visit(value);}
}
visit(ast);
let result=source;
for(const [start,end,value] of replacements.sort((a,b)=>b[0]-a[0]))result=result.slice(0,start)+value+result.slice(end);
const out=process.argv[3]||path.join(__dirname,path.basename(file)+'.decoded.js');fs.writeFileSync(out,result);
console.log(JSON.stringify({file,out,replacements:replacements.length}));
