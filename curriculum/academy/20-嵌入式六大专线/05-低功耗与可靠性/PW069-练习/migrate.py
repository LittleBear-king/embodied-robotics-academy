"""Paper annotation translation. No firmware, file I/O, or deployment."""
from fractions import Fraction as Q
from itertools import product

PALETTES=("wash","ink")
MODES=("plain","halo")

def literal(value, maximum):
    return type(value) is int and 0<=value<=maximum

def translate(source):
    edition,scale,palette=source
    if edition!="one" or not literal(scale,3) or palette not in PALETTES:
        return None
    return ("two", 2*scale, palette, "plain")

def old_equivalent(candidate):
    edition,scale,palette,mode=candidate
    if (edition!="two" or not literal(scale,6) or scale%2
        or palette not in PALETTES or mode!="plain"):
        return None
    return ("one",scale//2,palette)

def review(source,candidate,label):
    expected=translate(source)
    if expected is None:
        return ("invalid-source",None)
    if label!="bound":
        return ("not-reviewed",source)
    if expected!=candidate or any(type(x)!=type(y) for x,y in zip(expected,candidate)):
        return ("changed-meaning",source)
    return ("equivalent",candidate)

OLD={("one",i,p):(Q(i,3),p,"plain") for i,p in product(range(4),PALETTES)}
NEW={("two",i,p,m):(Q(i,6),p,m) for i,p,m in product(range(7),PALETTES,MODES)}

def meaning(table, value):
    fits=[m for k,m in table.items() if all(
        a==b and type(a)==type(b) for a,b in zip(k,value))]
    return next(iter(fits),None)

def reference(source,candidate,label):
    old=meaning(OLD,source)
    new=meaning(NEW,candidate)
    if old is None:
        return ("invalid-source",None)
    if label!="bound":
        return ("not-reviewed",source)
    return ("equivalent",candidate) if old==new else ("changed-meaning",source)

def need(flag,evidence):
    if not flag:
        raise RuntimeError(evidence)

def main():
    src=("one",2,"ink")
    ok=("two",4,"ink","plain")
    anchors=(
        (src,ok,"bound",("equivalent",ok)),
        (src,ok,None,("not-reviewed",src)),
        (src,ok,"other",("not-reviewed",src)),
        (src,("two",5,"ink","plain"),"bound",("changed-meaning",src)),
        (src,("two",4,"ink","halo"),"bound",("changed-meaning",src)),
        (src,("two",4.0,"ink","plain"),"bound",("changed-meaning",src)),
        (("one",True,"ink"),ok,"bound",("invalid-source",None)),
        (("two",2,"ink"),ok,"bound",("invalid-source",None)),
    )
    for old,new,tag,wanted in anchors:
        need(review(old,new,tag)==reference(old,new,tag)==wanted,("anchor",old,new,tag))
    old_pool=tuple(product(("one","two"),(-1,0,1,2,3,4,True),(*PALETTES,"grey")))
    new_pool=tuple(product(("two","three"),(*range(-1,8),3.0,False),
                           (*PALETTES,"grey"),(*MODES,None)))
    n=0
    for old,new,tag in product(old_pool,new_pool,("bound","other",None)):
        got=review(old,new,tag)
        need(got==reference(old,new,tag),("comparison",old,new,tag))
        if got[0]=="equivalent":
            need(old_equivalent(new)==old,("roundtrip",old,new))
        if got[0] in ("not-reviewed","changed-meaning"):
            need(got[1] is old,("source altered",old,new))
        n+=1
    inverse=0
    for new in new_pool:
        common=meaning(NEW,new)
        wanted=next((k for k,value in OLD.items() if value==common),None)
        need(old_equivalent(new)==wanted,("inverse",new))
        inverse+=1
    print(f"anchors={len(anchors)} reviews={n} inverse={inverse} device=not-run")
    print("same",review(src,ok,"bound"),"odd-inverse",old_equivalent(("two",5,"ink","plain")))
if __name__=="__main__":
    main()
