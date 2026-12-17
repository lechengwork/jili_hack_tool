"""Pinned original AEON transport: change only two obfuscated public-key arrays."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
SOURCE_SHA='a37c84be893732e865f0c891f4f17aa8192bf8ff679a932b395b0d7c77771a06'
PLANS=[('ed25519_pub',80542,436977538115750105,'81c785c85653e6a1e92c9359646e23f662f5615975ae7faa6a5721358018ff8c'),('x25519_pub',80637,-7969987528446339833,'26aa760e99da9a40f3ab907f0d7b07e17b36e6a199e8400abde61af01a08da17')]
def patch(data):
 if len(data)!=92562 or hashlib.sha256(data).hexdigest()!=SOURCE_SHA:raise ValueError('Unverified 644 transport WASM')
 keys=json.loads((ROOT/'routex/mockkeys.json').read_text());out=bytearray(data);rows=[]
 for name,offset,seed,expected in PLANS:
  state=seed&((1<<64)-1);mask=[]
  for _ in range(32):
   state^=(state<<13)&((1<<64)-1);state^=state>>7;state^=(state<<17)&((1<<64)-1);mask.append((state>>32)&255)
  original=data[offset:offset+32]
  if bytes(v^m for v,m in zip(original,mask)).hex()!=expected or data.count(original)!=1:raise ValueError('Public key source proof mismatch')
  target=bytes.fromhex(keys[name]);replacement=bytes(v^m for v,m in zip(target,mask));out[offset:offset+32]=replacement
  rows.append({'role':name,'file_offset':offset,'seed':str(seed),'original_public_key':expected,'local_mock_public_key':target.hex(),'original_encoded':original.hex(),'replacement_encoded':replacement.hex()})
 changes=[i for i,(a,b)in enumerate(zip(data,out))if a!=b]
 if not all(any(offset<=i<offset+32 for _,offset,_,_ in PLANS)for i in changes):raise ValueError('Code modified outside public keys')
 return bytes(out),{'source_sha256':SOURCE_SHA,'output_sha256':hashlib.sha256(out).hexdigest(),'bytes':len(data),'changed_bytes':len(changes),'only_two_public_key_arrays_changed':True,'signature_verification_preserved':True,'decoder':'original WAT xorshift64 shifts13/7/17 high32 low8','keys':rows}
