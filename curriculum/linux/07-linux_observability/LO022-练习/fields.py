"""Offline schema contracts for invented fields, not a parser of kernel records."""
import json
from itertools import product
from sys import argv

SCHEMA={
  "paper-A":("alpha-clock","us","edge_one",1,65535,1000),
  "paper-B":("beta-clock","ns","edge_two",2,16777215,1),
}

def decode(card):
    if card is None:
        return ["unknown","missing_card"]
    version,clock,unit,kind,tick=card
    if version not in SCHEMA:
        return ["unknown","version"]
    expected,expected_unit,category,bits,limit,scale=SCHEMA[version]
    if (clock,unit)!=(expected,expected_unit):
        return ["unknown","origin_or_unit"]
    if type(kind) is not int or kind!=bits:
        return ["unknown","enumeration"]
    if tick is None:
        return ["unknown","missing_value"]
    if type(tick) is not int or not 0<=tick<=limit:
        return ["unknown","range"]
    if tick==limit:
        return ["unknown","reserved"]
    return ["known",category,tick*scale,clock]

def elapsed(first,last):
    a,b=decode(first),decode(last)
    if a[0]!="known" or b[0]!="known":
        return ["unknown","endpoints"]
    if a[3]!=b[3]:
        return ["unknown","clock_domain"]
    if a[1]!=b[1] or b[2]<a[2]:
        return ["unknown","ordering_or_category"]
    return ["known",b[2]-a[2]]

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    a=("paper-A","alpha-clock","us",1,5)
    b=("paper-B","beta-clock","ns",2,5)
    cards={
      "old":decode(a),"new":decode(b),
      "new_wrong_enum":decode((*b[:3],1,5)),
      "old_reserved":decode((*a[:4],65535)),
      "new_same_number":decode((*b[:4],65535)),
      "bool":decode((*a[:4],True)),
      "missing":decode((*a[:4],None)),
      "zero":decode((*a[:4],0)),
      "unknown_version":decode(("paper-C",*a[1:])),
      "wrong_label":decode((a[0],a[1],"ns",*a[3:])),
      "same_clock_delta":elapsed(a,(*a[:4],9)),
      "different_clock":elapsed(a,b),
    }
    need(cards=={
      "old":["known","edge_one",5000,"alpha-clock"],
      "new":["known","edge_two",5,"beta-clock"],
      "new_wrong_enum":["unknown","enumeration"],
      "old_reserved":["unknown","reserved"],
      "new_same_number":["known","edge_two",65535,"beta-clock"],
      "bool":["unknown","range"],
      "missing":["unknown","missing_value"],
      "zero":["known","edge_one",0,"alpha-clock"],
      "unknown_version":["unknown","version"],
      "wrong_label":["unknown","origin_or_unit"],
      "same_clock_delta":["known",4000],
      "different_clock":["unknown","clock_domain"]},"manual")
    nums=(-1,0,5,65534,65535,65536,16777214,16777215,16777216,None,True)
    grid=0
    for ver,clock,unit,kind,tick in product(("paper-A","paper-B","paper-C"),
            ("alpha-clock","beta-clock"),("us","ns"),(1,2,3),nums):
        r=decode((ver,clock,unit,kind,tick))
        if ver=="paper-A" and clock=="alpha-clock" and unit=="us" and kind==1 and type(tick) is int and 0<=tick<65535:
            expect=["known","edge_one",tick*1000,clock]
        elif ver=="paper-B" and clock=="beta-clock" and unit=="ns" and kind==2 and type(tick) is int and 0<=tick<16777215:
            expect=["known","edge_two",tick,clock]
        else:
            expect=None
        need(r==expect if expect else r[0]=="unknown","grid")
        grid+=1
    return {"cards":cards,"grids":grid,"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
