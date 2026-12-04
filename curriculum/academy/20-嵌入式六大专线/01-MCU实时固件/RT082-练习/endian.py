from itertools import product
from struct import pack, unpack

def canonical(u,s):
    n=s&65535
    return bytes((u>>8,u&255,n>>8,n&255))

def host_collect(raw,order):
    u=int.from_bytes(raw[:2],order)
    s=int.from_bytes(raw[2:],order,signed=True)
    return canonical(u,s)

def receive(raw,order):
    a,b,c,d=raw
    u=(a<<8)|b
    unsigned=(c<<8)|d
    s=unsigned-(65536 if c&128 else 0)
    return u.to_bytes(2,order)+s.to_bytes(2,order,signed=True)

def check(u,s,want=None):
    fixed=pack('>Hh',u,s)
    for p,q in product(('<','>'),repeat=2):
        src='little' if p=='<' else 'big'
        dst='little' if q=='<' else 'big'
        raw=pack(p+'Hh',u,s)
        got=host_collect(raw,src)
        copied=receive(got,dst)
        result=unpack(q+'Hh',copied)
        if got!=fixed or result!=(u,s) or (want is not None and got.hex()!=want):
            raise RuntimeError((u,s,p,q,got,copied,result,want))
    return fixed.hex()

def main():
    for u,s,want in (
        (0,0,'00000000'),(258,-2,'0102fffe'),(4660,-32768,'12348000'),
        (43981,32767,'abcd7fff'),(65535,-1,'ffffffff'),
        (1,256,'00010100'),(256,1,'01000001'),
    ):
        print(u,s,check(u,s,want))
    vectors=((0,0),(258,-2),(65535,-1),(4660,-32768))
    for u,s in vectors:
        raw=pack('<Hh',u,s)
        print('native-copy',u,s,raw.hex(),raw.hex()==check(u,s))
    count=0
    for u,s in product(range(0,65536,257),range(-32768,32768,251)):
        check(u,s)
        count+=1
    for a,b in product((0,1,128,255),repeat=2):
        for s in (-32768,-256,-2,0,1,256,32767):
            check((a<<8)|b,s)
            count+=1
    print('grid',count,'for each of four virtual host pairs')
if __name__=='__main__':
    main()
