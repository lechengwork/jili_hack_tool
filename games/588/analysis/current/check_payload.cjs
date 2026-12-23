// Verify this game's complete custom data with its original current codec.
const fs=require('fs'),codec=require('./load_codec.cjs');
const schema=JSON.parse(fs.readFileSync(__dirname+'/../../protocol_schema.json','utf8'));
function normalize(message,name){const out={};for(const f of schema[name]){
 let v=message[f.name];
 if(f.repeated)out[f.name]=(v||[]).map(x=>schema[f.type]?normalize(x,f.type):x);
 else if(schema[f.type])out[f.name]=v?normalize(v,f.type):{};
 else out[f.name]=v===undefined?(f.type==='bool'?false:0):v;
 }return out;}
try{
 const input=JSON.parse(fs.readFileSync(0,'utf8'));const bytes=Buffer.from(input.payload_hex,'hex');
 const decoded=codec.AllPlate.decode(bytes),encoded=Buffer.from(codec.AllPlate.encode(decoded).finish());
 if(!bytes.equals(encoded))throw Error('Original AllPlate codec does not roundtrip every byte');
 process.stdout.write(JSON.stringify({ok:true,data:normalize(decoded,'AllPlate')}));
}catch(e){process.stderr.write(e.name+': '+e.message+'\n');process.exitCode=1;}
