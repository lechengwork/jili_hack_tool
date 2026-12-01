"""Observed S-LK03 AES-128-CBC/PKCS7 command envelope. No upstream client."""
import base64,json
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes

def encrypt(plain,key,iv):
 if len(key)!=16 or len(iv)!=16:raise ValueError('Expected observed AES-128 key and IV')
 raw=plain.encode();n=16-len(raw)%16;cipher=Cipher(algorithms.AES(key),modes.CBC(iv)).encryptor()
 return base64.b64encode(cipher.update(raw+bytes([n])*n)+cipher.finalize()).decode()
def decrypt(wire,key,iv):
 raw=base64.b64decode(wire+'='*((-len(wire))%4),validate=True)
 if not raw or len(raw)%16:raise ValueError('Invalid CBC length')
 cipher=Cipher(algorithms.AES(key),modes.CBC(iv)).decryptor();data=cipher.update(raw)+cipher.finalize();n=data[-1]
 if not 1<=n<=16 or data[-n:]!=bytes([n])*n:raise ValueError('Invalid PKCS7 padding')
 return data[:-n].decode()
def split(plain):
 command,body=plain.split('.',1);return int(command),json.loads(body)
def pack(command,body):return str(command)+'.'+json.dumps(body,ensure_ascii=False,separators=(',',':'),allow_nan=False)
