// Static substitutions using a source-hash-bound browser dump. Never execute it.
const fs=require('fs'),crypto=require('crypto'),acorn=require('../node_modules/acorn');
const [sourcePath,dumpPath,output]=process.argv.slice(2);
const source=fs.readFileSync(sourcePath,'utf8'),dump=JSON.parse(fs.readFileSync(dumpPath,'utf8'));
if(crypto.createHash('sha256').update(source).digest('hex')!==dump.sha256)throw Error('source mismatch');
const ast=acorn.parse(source,{ecmaVersion:'latest'}),edits=[];
function walk(n){if(!n||typeof n!=='object')return;
 if(n.type==='CallExpression'&&n.callee.type==='MemberExpression'&&n.arguments.length===1&&n.arguments[0].type==='Literal'){
 const method=n.callee.computed?n.callee.property.value:n.callee.property.name;
 const value=dump.values[method]?.[n.arguments[0].value];
 if(typeof value==='string')edits.push([n.start,n.end,JSON.stringify(value)]);
 }
 for(const value of Object.values(n)){if(Array.isArray(value))value.forEach(walk);else if(value&&typeof value==='object')walk(value);}
}walk(ast);
let result=source;for(const [a,b,v]of edits.sort((x,y)=>y[0]-x[0]))result=result.slice(0,a)+v+result.slice(b);
acorn.parse(result,{ecmaVersion:'latest'});fs.writeFileSync(output,result);
console.log(JSON.stringify({source_sha256:dump.sha256,substitutions:edits.length,output,executed_vendor_code:false}));
