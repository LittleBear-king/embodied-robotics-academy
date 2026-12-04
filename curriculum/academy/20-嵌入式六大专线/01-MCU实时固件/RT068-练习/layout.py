"""Fictitious memory images and canonical bytes, no actual process/ABI access."""
from itertools import product
from struct import pack,unpack
import sys

# Symbolic profiles: name -> size, offsets, byte order. These are teaching assumptions.
PROFILES={
    "A":(12,(0,4,8),"little"),
    "B":(12,(0,4,8),"big"),
    "C":(7,(0,1,5),"little"),
}
WIDTHS=(1,4,2)


def shape(values):
    if len(values)!=len(WIDTHS) or any(not 0<=x<1<<(8*w)
                                       for x,w in zip(values,WIDTHS)):
        raise ValueError("invalid mathematical record")


def wire(values):
    shape(values)
    out=[]
    for x,w in zip(values,WIDTHS):
        for shift in reversed(range(w)):
            out.append((x>>(8*shift))&255)
    return bytes(out)


def decode(raw):
    if len(raw)!=7:
        raise ValueError("size mismatch")
    return raw[0],int.from_bytes(raw[1:5],"big"),int.from_bytes(raw[5:7],"big")


def paper_memory(values,profile,padding):
    shape(values)
    size,offsets,endianness=PROFILES[profile]
    model=bytearray([padding]*size)
    for x,p,w in zip(values,offsets,WIDTHS):
        model[p:p+w]=x.to_bytes(w,endianness)
    return bytes(model)


def project(raw,profile):
    size,offsets,endianness=PROFILES[profile]
    if len(raw)!=size:
        raise ValueError("profile mismatch")
    return tuple(int.from_bytes(raw[i:i+w],endianness) for i,w in zip(offsets,WIDTHS))


def check(a,b):
    if a!=b:
        raise AssertionError((a,b))


def main():
    fixed=(0xa6,0x01020304,0x80f1)
    images={
        "A":"a6 11 11 11 04 03 02 01 f1 80 11 11",
        "B":"a6 11 11 11 01 02 03 04 80 f1 11 11",
        "C":"a6 04 03 02 01 f1 80",
    }
    check(wire(fixed),bytes.fromhex("a6 01 02 03 04 80 f1"))
    for k,v in images.items():
        check(paper_memory(fixed,k,17),bytes.fromhex(v))
    n=0
    axes=((0,1,166,255),(0,1,0x01020304,0x80000000,0xffffffff),
          (0,1,0x80f1,0xffff))
    for values,k,pad in product(product(*axes),PROFILES,(0,17,204)):
        image=paper_memory(values,k,pad)
        check(project(image,k),values)
        encoded=wire(project(image,k))
        check(encoded,pack(">BIH",*values))
        check(decode(encoded),unpack(">BIH",encoded))
        n+=1
    print(f"4 fixed anchors; {n} projection/byte checks")
    if "report" in sys.argv:
        for k,v in images.items():
            print(k,v)
        print("canonical",wire(fixed).hex(" "))
        print("A other padding",paper_memory(fixed,"A",204).hex(" "))


if __name__=="__main__":
    main()
