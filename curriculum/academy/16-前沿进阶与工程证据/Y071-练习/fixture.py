"""Synthetic fixed fixture. Standard library, no actual model or files."""
import hashlib
import json
import struct
from itertools import permutations

VALUES=(1,-2,256,-257,32767,-32768)
SCHEMA={'axes':['slot','feature'],'dtype':'i16le','name':'paper',
        'shape':[2,3],'unit':'paper_tick','version':1}
CANON=(b'{"axes":["slot","feature"],"dtype":"i16le","name":"paper",'
       b'"shape":[2,3],"unit":"paper_tick","version":1}')

def must(ok, info):
    if not ok:
        raise RuntimeError(info)

def spec(obj):
    return json.dumps(obj,ensure_ascii=True,sort_keys=True,
                      separators=(',',':')).encode('ascii')

def digest(header,payload):
    return hashlib.sha256(header+b'\n'+payload).hexdigest()

def pairs(items):
    out={}
    for k,v in items:
        if k in out:
            raise ValueError('duplicate')
        out[k]=v
    return out

def validate(header,payload,approved):
    try:
        decoded=json.loads(header.decode('ascii'),object_pairs_hook=pairs)
        if decoded!=SCHEMA:
            return 'SCHEMA'
        if spec(decoded)!=header or header!=CANON:
            return 'CANON'
        if len(payload)!=12:
            return 'SIZE'
        if digest(header,payload)!=approved:
            return 'CHANGED'
        return 'FIXED'
    except (ValueError,UnicodeError):
        return 'FORMAT'

def manual(raw):
    return tuple((u if u<32768 else u-65536)
                 for lo,hi in zip(raw[::2],raw[1::2])
                 for u in (lo+256*hi,))

def main():
    header=spec(SCHEMA); raw=struct.pack('<6h',*VALUES); tag=digest(header,raw)
    must(header==CANON and raw.hex()=='0100feff0001fffeff7f0080','anchor')
    must(struct.unpack('<6h',raw)==manual(raw)==VALUES,'independent list')
    must(tag==digest(CANON,bytes.fromhex('0100feff0001fffeff7f0080')),'anchor hash')
    changes=(
        (header,raw,'FIXED'),
        (header+b' ',raw,'CANON'),
        (header,raw[:-1],'SIZE'),
        (header,struct.pack('>6h',*VALUES),'CHANGED'),
        (spec(dict(SCHEMA,axes=['feature','slot'])),raw,'SCHEMA'),
        (header[:-1]+b',"version":1}',raw,'FORMAT'),
        (header,struct.pack('<6h',*reversed(VALUES)),'CHANGED'),
        (spec(dict(SCHEMA,version=True)),raw,'CANON'),
    )
    for h,r,wanted in changes:
        must(validate(h,r,tag)==wanted,wanted)
    for u in range(65536):
        b=bytes((u%256,u//256))
        must(struct.unpack('<h',b)==manual(b),u)
    count=0
    for v in permutations(VALUES):
        result=validate(header,struct.pack('<6h',*v),tag)
        must((result=='FIXED')==(v==VALUES),v)
        count+=1
    must(count==720,count)
    print('payload='+raw.hex())
    print('fixture digest='+tag)
    print('signed decoding checks=65536; layout orders=720; negatives=7')

if __name__=='__main__':
    main()
