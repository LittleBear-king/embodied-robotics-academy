import re
from pathlib import Path

PAGE=4096
LINE=re.compile(r"([0-9a-f]+)-([0-9a-f]+) ([r-][w-][x-][ps]) ([0-9a-f]+) ([0-9a-f]+:[0-9a-f]+) ([0-9]+)(?: (.+))?")

def parse(lines):
    regions=[]
    limit=0
    for line in lines:
        m=LINE.fullmatch(line)
        if not m:
            raise ValueError("shape")
        a,b,access,offset,dev,inode,tag=m.groups()
        a,b,offset=(int(x,16) for x in (a,b,offset))
        inode=int(inode)
        if not limit<=a<b<=2**32 or a%PAGE or b%PAGE or offset%PAGE:
            raise ValueError("range")
        if not inode and (dev!="00:00" or offset):
            raise ValueError("synthetic non-file contract")
        regions.append((a,b,access,offset,inode,tag))
        limit=b
    return regions

def locate(regions,a,size):
    if type(a) is not int or type(size) is not int or not 0<=a<2**32 or not 0<size<=2**32-a:
        raise ValueError("span")
    for lo,hi,access,offset,inode,tag in regions:
        if lo<=a<hi:
            if a+size>hi:
                return ("crosses",None)
            if access[0]!="-":
                return ("file",offset+a-lo) if inode else (tag or "anonymous",None)
            return ("mapped-no-read",None)
    return ("gap",None)

def fixture():
    return parse(Path(__file__).with_name("map.txt").read_text(encoding="utf-8").splitlines())

if __name__=="__main__":
    r=fixture()
    print("mapped-bytes",sum(b-a for a,b,*_ in r))
    for a,n in ((0x1fff,1),(0x1fff,2),(0x2000,1),(0x3000,1),
                (0x4000,4),(0x7000,4),(0xa000,1),(0xb000,4),(0xd000,1)):
        print(f"{a:x}",n,*locate(r,a,n))
