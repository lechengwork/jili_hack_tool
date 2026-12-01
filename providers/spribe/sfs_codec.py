"""SFS2X typed codec based on captured original JS serializer; unknown types fail closed."""
import struct,zlib,base64

class Reader:
 def __init__(self,b):self.b=b;self.i=0
 def take(self,n):
  if n<0 or self.i+n>len(self.b):raise ValueError('Truncated SFS data')
  x=self.b[self.i:self.i+n];self.i+=n;return x
 def num(self,fmt):return struct.unpack('>'+fmt,self.take(struct.calcsize('>'+fmt)))[0]
 def text(self,big=False):return self.take(self.num('i' if big else 'H')).decode('utf-8')
 def node(self):
  t=self.num('B')
  if t==0:v=None
  elif t in (1,2,3,4,5,6,7):
   v=self.num({1:'B',2:'B',3:'h',4:'i',5:'q',6:'f',7:'d'}[t]);v=bool(v) if t==1 else v
  elif t in (8,20):v=self.text(t==20)
  elif t==18:
   v={}
   for _ in range(self.num('H')):
    k=self.text()
    if k in v:raise ValueError('Duplicate SFS key')
    v[k]=self.node()
  elif t==17:v=[self.node() for _ in range(self.num('H'))]
  elif t in range(9,17):
   count=self.num('i' if t==10 else 'H');fmt={9:'B',10:'B',11:'h',12:'i',13:'q',14:'f',15:'d'}
   v=[self.text() if t==16 else self.num(fmt[t]) for _ in range(count)]
   if t==9:v=[bool(x) for x in v]
  else:raise ValueError('Unsupported SFS type '+str(t))
  return {'type':t,'value':v}

def text(s,big=False):
 b=s.encode();return struct.pack('>i' if big else '>H',len(b))+b

def encode(n):
 t,v=n['type'],n['value'];out=bytes([t])
 if t==0:return out
 if t in (1,2,3,4,5,6,7):return out+struct.pack('>'+{1:'B',2:'B',3:'h',4:'i',5:'q',6:'f',7:'d'}[t],v)
 if t in (8,20):return out+text(v,t==20)
 if t==18:return out+struct.pack('>H',len(v))+b''.join(text(k)+encode(x) for k,x in v.items())
 if t==17:return out+struct.pack('>H',len(v))+b''.join(encode(x) for x in v)
 if t in range(9,17):
  size=struct.pack('>i' if t==10 else '>H',len(v));fmt={9:'B',10:'B',11:'h',12:'i',13:'q',14:'f',15:'d'}
  return out+size+b''.join(text(x) if t==16 else struct.pack('>'+fmt[t],x) for x in v)
 raise ValueError('Unsupported type')

def plain(n):
 if n['type']==18:return {k:plain(v) for k,v in n['value'].items()}
 if n['type']==17:return [plain(v) for v in n['value']]
 return n['value']

def decode_frame(b):
 r=Reader(b);flag=r.num('B')
 if not flag&128 or flag&64:raise ValueError('Unexpected/nonbinary/encrypted frame')
 size=r.num('I' if flag&8 else 'H');body=r.take(size)
 if r.i!=len(b):raise ValueError('Multiple/trailing frame bytes')
 payload=zlib.decompress(body) if flag&32 else body
 p=Reader(payload);node=p.node()
 if p.i!=len(payload) or encode(node)!=payload:raise ValueError('Full SFS payload round-trip failed')
 return node,{'flag':flag,'wire_b64':base64.b64encode(b).decode(),'payload_b64':base64.b64encode(payload).decode()}

def encode_frame(node,template=None):
 payload=encode(node)
 if template and payload==base64.b64decode(template['payload_b64']):return base64.b64decode(template['wire_b64'])
 flag=128
 if template and template['flag']&32:payload=zlib.compress(payload);flag|=32
 if len(payload)>65335:flag|=8
 return bytes([flag])+struct.pack('>I' if flag&8 else '>H',len(payload))+payload
