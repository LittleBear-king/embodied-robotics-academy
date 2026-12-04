from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import permutations, product

Key = tuple[int,int]


@dataclass(frozen=True)
class Object:
    bits: int
    signed: bool
    scale: F
    unit: str
    direction: str


@dataclass(frozen=True)
class Entry:
    key: Key | None
    bits: int


@dataclass(frozen=True)
class Group:
    device: str
    version: str
    direction: str
    entries: tuple[Entry,...]


OD = {(101,1):Object(12,True,F(1,4),"mm","Tx"),
      (101,2):Object(1,False,F(1),"flag","Tx"),
      (102,1):Object(16,False,F(1),"count","Tx"),
      (201,1):Object(10,False,F(1),"label","Rx")}
TX = Group("paper-node","v1","Tx",
           (Entry((101,1),12),Entry((101,2),1),Entry(None,3),Entry((102,1),16)))
RX = Group("paper-node","v1","Rx",(Entry((201,1),10),Entry(None,6)))


def layout(group,od):
    if not group.entries or group.direction not in ("Tx","Rx"):
        raise ValueError("invalid group")
    out,used,cursor = [],set(),0
    for entry in group.entries:
        if type(entry.bits) is not int or entry.bits <= 0:
            raise ValueError("invalid bit width")
        descriptor = None
        if entry.key is not None:
            if entry.key in used:
                raise ValueError("duplicate object")
            used.add(entry.key)
            if entry.key not in od:
                raise ValueError("unknown object or subindex")
            descriptor = od[entry.key]
            if group.direction != descriptor.direction:
                raise ValueError("wrong direction")
            if entry.bits != descriptor.bits:
                raise ValueError("dictionary width mismatch")
            if descriptor.scale <= 0 or not descriptor.unit:
                raise ValueError("invalid semantic descriptor")
        out.append((entry.key,cursor,cursor+entry.bits,descriptor))
        cursor += entry.bits
    return cursor,tuple(out)


def compatible(expected,expected_od,replayed,replayed_od):
    a = layout(expected,expected_od)
    b = layout(replayed,replayed_od)
    if (expected.device,expected.version,expected.direction) != (
            replayed.device,replayed.version,replayed.direction):
        return "WRONG_SCOPE"
    if tuple(v[:3] for v in a[1]) != tuple(v[:3] for v in b[1]):
        return "LAYOUT_MISMATCH"
    if a != b:
        return "SEMANTIC_MISMATCH"
    return "SAME_CONTRACT"


def paper_values(group,od,raw):
    # raw is a dictionary of already named teaching integers, not frame bytes.
    rows = layout(group,od)[1]
    expected = {key for key,_,_,_ in rows if key is not None}
    if set(raw) != expected:
        raise ValueError("incomplete or foreign values")
    out = {}
    for key,lo,hi,d in rows:
        if key is None:
            continue
        bits = hi-lo
        low = -(2**(bits-1)) if d.signed else 0
        high = (2**(bits-1) if d.signed else 2**bits)-1
        if type(raw[key]) is not int or not low <= raw[key] <= high:
            raise ValueError("outside teaching representation")
        out[key] = raw[key]*d.scale,d.unit
    return out


def main():
    fixed = 0
    def eq(got,want):
        nonlocal fixed
        assert got == want,(got,want)
        fixed += 1

    def invalid(fn,message):
        nonlocal fixed
        try:
            fn()
        except ValueError as err:
            assert str(err) == message,str(err)
            fixed += 1
        else:
            raise AssertionError("expected invalid contract")

    width,tx = layout(TX,OD)
    eq(width,32)
    eq(tuple(row[:3] for row in tx),(((101,1),0,12),((101,2),12,13),
                                     (None,13,16),((102,1),16,32)))
    eq(layout(RX,OD)[0],16)
    eq(layout(RX,OD)[1][0][:3],((201,1),0,10))
    swapped = replace(TX,entries=(TX.entries[1],TX.entries[0],*TX.entries[2:]))
    eq(layout(swapped,OD)[0],32)
    eq(tuple(row[:3] for row in layout(swapped,OD)[1])[:2],
       (((101,2),0,1),((101,1),1,13)))
    eq(compatible(TX,OD,swapped,OD),"LAYOUT_MISMATCH")
    eq(compatible(TX,OD,replace(swapped,version="v2"),OD),"WRONG_SCOPE")
    eq(compatible(TX,OD,replace(TX,device="another"),OD),"WRONG_SCOPE")
    eq(compatible(TX,OD,TX,dict(OD)),"SAME_CONTRACT")
    eq(compatible(TX,OD,TX,{**OD,(101,1):replace(OD[(101,1)],scale=F(1))}),
       "SEMANTIC_MISMATCH")
    eq(compatible(TX,OD,TX,{**OD,(101,1):replace(OD[(101,1)],signed=False)}),
       "SEMANTIC_MISMATCH")
    no_pad = replace(TX,entries=TX.entries[:2]+TX.entries[3:])
    eq((layout(no_pad,OD)[0],layout(no_pad,OD)[1][-1][1]),(29,13))
    misplaced = replace(TX,entries=TX.entries[:2]+(TX.entries[3],TX.entries[2]))
    eq(layout(misplaced,OD)[0],32)
    eq(compatible(TX,OD,misplaced,OD),"LAYOUT_MISMATCH")
    raw = {(101,1):-8,(101,2):0,(102,1):65535}
    eq(paper_values(TX,OD,raw),{(101,1):(F(-2),"mm"),(101,2):(F(0),"flag"),
                                (102,1):(F(65535),"count")})
    eq(paper_values(TX,OD,{**raw,(101,1):-2048})[(101,1)],(F(-512),"mm"))
    eq(paper_values(TX,OD,{**raw,(101,1):2047})[(101,1)],(F(2047,4),"mm"))
    invalid(lambda: paper_values(TX,OD,{**raw,(101,1):2048}),"outside teaching representation")
    invalid(lambda: paper_values(TX,OD,{**raw,(101,2):2}),"outside teaching representation")
    invalid(lambda: paper_values(TX,OD,{**raw,(101,2):True}),"outside teaching representation")
    invalid(lambda: paper_values(TX,OD,{(101,1):-8,(102,1):0}),"incomplete or foreign values")
    invalid(lambda: layout(replace(TX,entries=(Entry((101,3),12),)),OD),"unknown object or subindex")
    invalid(lambda: layout(replace(TX,entries=(Entry((101,1),16),)),OD),"dictionary width mismatch")
    invalid(lambda: layout(replace(TX,direction="Rx"),OD),"wrong direction")
    invalid(lambda: layout(replace(TX,entries=TX.entries+(TX.entries[0],)),OD),"duplicate object")
    invalid(lambda: layout(replace(TX,entries=(Entry(None,0),)),OD),"invalid bit width")

    contrasts = 0
    for pad,arrangement in product(range(1,8),permutations(TX.entries)):
        entries = tuple(Entry(None,pad) if e.key is None else e for e in arrangement)
        group = replace(TX,entries=entries)
        total,table = layout(group,OD)
        reference = [e.key for e in entries for _ in range(e.bits)]
        assert total == len(reference)
        assert [key for key,start,end,_ in table for _ in range(start,end)] == reference
        assert all(x[2] == y[1] for x,y in zip(table,table[1:]))
        assert (compatible(TX,OD,group,OD) == "SAME_CONTRACT") == (entries == TX.entries)
        contrasts += 1
    print("SYNTHETIC ONLY; no network, devices, clocks, or frame encoding")
    print("Tx teaching offsets:",[row[:3] for row in tx])
    print(f"PASS: {fixed} fixed checks and {contrasts} ordered-layout contrasts")


if __name__ == "__main__":
    main()
