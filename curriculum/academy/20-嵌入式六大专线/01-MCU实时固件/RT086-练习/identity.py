from hashlib import sha256
from itertools import product
from struct import pack

def canonical(source,target,tool,flags):
    def frame(t):
        b=t.encode('ascii')
        return len(b).to_bytes(2,'big')+b
    return b'ED1'+b''.join(map(frame,(source,target,tool)))+len(flags).to_bytes(2,'big')+b''.join(map(frame,flags))

def independent(source,target,tool,flags):
    args=[s.encode('ascii') for s in (source,target,tool,*flags)]
    sizes=[n for s in args[:3] for n in (len(s),s)]
    rest=[n for s in args[3:] for n in (len(s),s)]
    fmt='>' + ''.join('H'+str(len(s))+'s' for s in args[:3]) + 'H' + ''.join('H'+str(len(s))+'s' for s in args[3:])
    return b'ED1'+pack(fmt,*sizes,len(flags),*rest)

def decode(blob):
    pos=3
    if blob[:3]!=b'ED1':
        raise RuntimeError('prefix')
    def read_int():
        nonlocal pos
        n=int.from_bytes(blob[pos:pos+2],'big')
        pos+=2
        return n
    def frame():
        nonlocal pos
        n=read_int()
        out=blob[pos:pos+n].decode('ascii')
        pos+=n
        return out
    s,t,c=frame(),frame(),frame()
    flags=tuple(frame() for _ in range(read_int()))
    if pos!=len(blob):
        raise RuntimeError('tail')
    return s,t,c,flags

def check(args):
    a,b=canonical(*args),independent(*args)
    if a!=b or decode(a)!=args:
        raise RuntimeError((args,a,b))
    return a,sha256(a).hexdigest()

def main():
    src=('a','b','c')
    cases=[((), '4544310001610001620001630000'),
           (('a','bc'), '454431000161000162000163000200016100026263'),
           (('ab','c'), '454431000161000162000163000200026162000163'),
           (('A','B'),'4544310001610001620001630002000141000142'),
           (('B','A'),'4544310001610001620001630002000142000141'),
           (('',),'45443100016100016200016300010000')]
    for flags,want in cases:
        raw,digest=check((*src,flags))
        if raw.hex()!=want:
            raise RuntimeError((flags,raw.hex(),want))
        print(flags,raw.hex(),digest)
    seen=set()
    count=0
    for n in range(6):
        for f in product(('','x','y','xy','yx','-O0','-O2'),repeat=n):
            for v,t,c in product(('a','aa'),('b','bb'),('c','cc')):
                blob,_=check((v,t,c,f))
                if blob in seen:
                    raise RuntimeError(('encoding alias',v,t,c,f))
                seen.add(blob)
                count+=1
    print('grid',count,'distinct canonical payloads (not a hash uniqueness proof)')
if __name__=='__main__':
    main()
