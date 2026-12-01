"""Lossless JSON lexical codec shared by selected INOUT games; no game schema."""
import copy,json,re
D=json.JSONDecoder()
def loads(raw):
    def obj(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('Duplicate JSON key cannot be represented losslessly')
            d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=obj)
def same(a,b):
    if type(a) is not type(b):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b
def rewrite(raw,value):
    """Preserve every unchanged lexical token, separator, number and unknown field."""
    loads(raw)
    def ws(i):
        while i<len(raw) and raw[i].isspace():i+=1
        return i
    def scan(i,v):
        start=i;i=ws(i);original,end=D.raw_decode(raw,i)
        if same(original,v):return raw[start:end],end
        if isinstance(original,dict) and isinstance(v,dict):
            if original.keys()!=v.keys():raise ValueError('Do not add or remove game payload keys')
            pos=i+1;parts=[raw[start:pos]]
            while True:
                keypos=ws(pos)
                if raw[keypos]=='}':parts.append(raw[pos:keypos+1]);return ''.join(parts),keypos+1
                key,keyend=D.raw_decode(raw,keypos);colon=ws(keyend)
                assert raw[colon]==':'
                valstart=colon+1;parts.append(raw[pos:valstart]);changed,valend=scan(valstart,v[key]);parts.append(changed)
                pos=valend;sep=ws(pos)
                if raw[sep]==',':parts.append(raw[pos:sep+1]);pos=sep+1
                else:parts.append(raw[pos:sep+1]);return ''.join(parts),sep+1
        if isinstance(original,list) and isinstance(v,list) and len(original)==len(v):
            pos=i+1;parts=[raw[start:pos]]
            for n,item in enumerate(v):
                changed,valend=scan(pos,item);parts.append(changed);sep=ws(valend)
                parts.append(raw[valend:sep+1]);pos=sep+1
            if not v:
                sep=ws(pos);parts.append(raw[pos:sep+1]);pos=sep+1
            return ''.join(parts),pos
        return raw[start:i]+json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False),end
    out,end=scan(0,value);out+=raw[end:]
    if not same(loads(out),value):raise ValueError('Lossless encoder semantic mismatch')
    return out

