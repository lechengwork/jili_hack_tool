"""CCON1 JSON and CCON2 MessagePack documents with complete chunk bounds.

CCON framing follows the captured Cocos engine decoder. MessagePack extension
values retain the engine's [type, binary] representation; bytes are never guessed.
"""
import base64,hashlib,json,struct
class MessagePack:
 def __init__(self,data):self.data=data;self.pos=0
 def take(self,size):
  if size<0 or self.pos+size>len(self.data):raise ValueError('Truncated MessagePack value')
  value=self.data[self.pos:self.pos+size];self.pos+=size;return value
 def number(self,fmt):return struct.unpack('>'+fmt,self.take(struct.calcsize('>'+fmt)))[0]
 def parse(self,depth=0):
  if depth>256:raise ValueError('MessagePack nesting limit')
  tag=self.number('B')
  if tag<0x80:return tag
  if tag>=0xe0:return tag-256
  if 0x80<=tag<0x90:return self.mapping(tag&15,depth)
  if 0x90<=tag<0xa0:return self.array(tag&15,depth)
  if 0xa0<=tag<0xc0:return self.take(tag&31).decode('utf-8')
  if tag==0xc0:return None
  if tag in (0xc2,0xc3):return tag==0xc3
  if tag in (0xc4,0xc5,0xc6):return self.take(self.number({0xc4:'B',0xc5:'H',0xc6:'I'}[tag]))
  if tag in (0xc7,0xc8,0xc9):
   size=self.number({0xc7:'B',0xc8:'H',0xc9:'I'}[tag]);kind=self.number('b');return [kind,self.take(size)]
  if tag in (0xca,0xcb):return self.number({0xca:'f',0xcb:'d'}[tag])
  if 0xcc<=tag<=0xd3:return self.number({0xcc:'B',0xcd:'H',0xce:'I',0xcf:'Q',0xd0:'b',0xd1:'h',0xd2:'i',0xd3:'q'}[tag])
  if 0xd4<=tag<=0xd8:
   kind=self.number('b');return [kind,self.take(1<<(tag-0xd4))]
  if tag in (0xd9,0xda,0xdb):return self.take(self.number({0xd9:'B',0xda:'H',0xdb:'I'}[tag])).decode('utf-8')
  if tag in (0xdc,0xdd):return self.array(self.number({0xdc:'H',0xdd:'I'}[tag]),depth)
  if tag in (0xde,0xdf):return self.mapping(self.number({0xde:'H',0xdf:'I'}[tag]),depth)
  raise ValueError('Unsupported MessagePack tag '+hex(tag))
 def array(self,count,depth):
  if count>len(self.data)-self.pos:raise ValueError('Impossible MessagePack array length')
  return [self.parse(depth+1) for _ in range(count)]
 def mapping(self,count,depth):
  if 2*count>len(self.data)-self.pos:raise ValueError('Impossible MessagePack map length')
  result={}
  for _ in range(count):
   key=self.parse(depth+1)
   if not isinstance(key,str) or key in result:raise ValueError('Non-string or duplicate metadata map key')
   result[key]=self.parse(depth+1)
  return result

def normalize(value):
 if isinstance(value,bytes):return {'__binary_base64__':base64.b64encode(value).decode()}
 if isinstance(value,list):return [normalize(v) for v in value]
 if isinstance(value,dict):return {k:normalize(v) for k,v in value.items()}
 return value

def decode(data):
 if len(data)<16:raise ValueError('Truncated CCON header')
 magic,version,total,size=struct.unpack_from('<IIII',data)
 if magic!=1313817411 or version not in (1,2) or total!=len(data) or 16+size>total:raise ValueError('Inconsistent CCON framing/version')
 body=data[16:16+size]
 if version==1:document=json.loads(body)
 else:
  reader=MessagePack(body);document=reader.parse()
  if reader.pos!=len(body):raise ValueError('Trailing MessagePack bytes')
 cursor=16+size;chunks=[]
 while cursor<total:
  cursor+=(8-cursor%8)%8
  if cursor+4>total:raise ValueError('Truncated CCON chunk length')
  length=struct.unpack_from('<I',data,cursor)[0];cursor+=4
  if cursor+length>total:raise ValueError('Truncated CCON chunk')
  chunks.append({'bytes':length,'sha256':hashlib.sha256(memoryview(data)[cursor:cursor+length]).hexdigest()});cursor+=length
 if cursor!=total:raise ValueError('CCON final boundary mismatch')
 return {'version':version,'document':document,'chunks':chunks}

def decode_pack(data):
 """Decode original BINP1/2 framing and every contained CCON document."""
 if len(data)<12 or data[:4]!=b'BINP':raise ValueError('Invalid BINP header')
 version,count=struct.unpack_from('<II',data,4)
 if version not in (1,2):raise ValueError('Unsupported BINP version')
 header=12+count*(8 if version==2 else 4)
 if header>len(data):raise ValueError('Truncated BINP index')
 cursor=header;members=[]
 for index in range(count):
  if version==2:
   offset,size=struct.unpack_from('<II',data,12+index*8);start=header+offset
  else:
   size=struct.unpack_from('<I',data,12+index*4)[0];start=cursor;cursor+=size
  if start<header or start+size>len(data):raise ValueError('BINP member outside container')
  member=data[start:start+size]
  members.append({'offset':start,'bytes':size,'sha256':hashlib.sha256(member).hexdigest(),**decode(member)})
 return {'version':version,'members':members}
