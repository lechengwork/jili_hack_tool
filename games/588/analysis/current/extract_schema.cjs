// Static inspection only: native codec execution and real-payload validation remain required.
const fs=require('fs'),acorn=require('../../../../node_modules/acorn');
const source=fs.readFileSync(__dirname+'/customProto.factory.js','utf8'),ast=acorn.parse('('+source+')',{ecmaVersion:'latest'}),outer=JSON.parse(fs.readFileSync(__dirname+'/outer_constants.json'));
function walk(n,fn,parents=[]){if(!n||typeof n!=='object')return;fn(n,parents);for(const v of Object.values(n)){if(Array.isArray(v))v.forEach(x=>walk(x,fn,[...parents,n]));else if(v&&typeof v==='object')walk(v,fn,[...parents,n]);}}
const literal=(n,vars)=>n?.type==='Literal'?n.value:n?.type==='Identifier'?vars[n.name]:undefined;
const prop=(n,vars)=>n?.type==='MemberExpression'?(n.computed?literal(n.property,vars):n.property.name):undefined;
function scopeConstants(scope){const values={},conflicts=new Set();function visit(n){if(!n||typeof n!=='object')return;if(n!==scope&&['FunctionExpression','FunctionDeclaration','ArrowFunctionExpression'].includes(n.type))return;if(n.type==='AssignmentExpression'&&n.left.type==='Identifier'&&n.right.type==='Literal'){const k=n.left.name,v=n.right.value;if(k in values&&values[k]!==v)conflicts.add(k);else values[k]=v;}for(const v of Object.values(n)){if(Array.isArray(v))v.forEach(visit);else if(v&&typeof v==='object')visit(v);}}visit(scope);for(const k of conflicts)delete values[k];return values;}
let messages={},unresolved=[];
walk(ast,(node,parents)=>{
 if(node.type!=='AssignmentExpression'||node.right.type!=='FunctionExpression'||prop(node.left,outer)!=='decode')return;
 const fn=node.right,vars={...outer};for(const scope of [...parents.filter(p=>['FunctionExpression','FunctionDeclaration'].includes(p.type)),fn])Object.assign(vars,scopeConstants(scope));
 const assignment=[...parents].reverse().find(p=>p.type==='AssignmentExpression'&&p.right.type==='CallExpression'&&p.right.callee.type==='FunctionExpression');
 const name=prop(assignment?.left,vars);if(!name){unresolved.push({reason:'message owner unresolved',offset:node.start});return;}
 let sw;walk(fn,n=>{if(n.type==='SwitchStatement')sw=n;});if(!sw){unresolved.push({message:name,reason:'decode switch missing'});return;}
 const fields=[];
 for(const cs of sw.cases){if(!cs.test)continue;let field,type,nested,repeated=false;
  walk(cs,n=>{
   if(n.type==='AssignmentExpression'&&n.left.type==='MemberExpression'&&n.left.object.type==='Identifier')field??=prop(n.left,vars);
   if(n.type==='CallExpression'){
    const p=prop(n.callee,vars);
    if(p==='push'){repeated=true;field??=prop(n.callee.object,vars);}
    if(['int32','uint32','sint32','int64','uint64','sint64','fixed32','sfixed32','fixed64','sfixed64','float','double','bool','string','bytes'].includes(p))type=p;
    if(p==='decode')nested=prop(n.callee.object,vars);
   }
  });
  const number=literal(cs.test,vars);type=nested||type;
  if(!field||!type||!Number.isInteger(number)){unresolved.push({message:name,number,field,type,reason:'field unresolved'});continue;}
  fields.push({number,name:field,type,repeated});
 }
 if(messages[name])throw Error('duplicate message name');messages[name]=fields;
});
const report={game_id:588,source_sha256:'c0040918095b1f1268185980026d824073064131c4930113239831d46063e2e7',source:'original customProto factory; source-bound runtime string substitutions and outer constants',messages,unresolved,vendor_code_executed:false,native_codec_fixture_validated:false,real_payload_validated:false};
fs.writeFileSync(__dirname+'/protocol_schema_candidate.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify({messages:Object.keys(messages),fields:Object.values(messages).reduce((n,f)=>n+f.length,0),unresolved}));
