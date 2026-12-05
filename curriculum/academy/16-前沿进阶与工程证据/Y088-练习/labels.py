"""Artificial paper receipt, target and witness intervals only."""
from itertools import product

def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def pair(event,exposure):
    a,b=event
    c,d=exposure
    if d<a:
        return "old"
    if c>=b:
        return "new"
    return "ambiguous"

def oracle(event,exposure):
    worlds={t>=e for t,e in product(range(exposure[0],exposure[1]+1),range(event[0],event[1]+1))}
    return {frozenset((True,)):"new",frozenset((False,)):"old",frozenset((True,False)):"ambiguous"}[frozenset(worlds)]

def state(value,source,clock,era):
    if (source,clock,era)==("witness","paper","A"):
        return value
    return None

def main():
    event=(6,8)
    out=tuple(pair(event,z) for z in ((3,5),(5,7),(8,9)))
    must(out==("old","ambiguous","new"),out)
    must(pair((6,6),(6,6))=="new","tie convention")
    n=0
    spans=tuple((a,b) for a,b in product(range(9),repeat=2) if a<=b)
    for event,x in product(spans,repeat=2):
        must(pair(event,x)==oracle(event,x),(event,x))
        n+=1
    m=0
    for src,clk,era,v in product(("request","accepted","echo","estimate","witness"),("paper","other"),("A","B"),(0,4,9)):
        val=state(v,src,clk,era)
        eligible={src=="witness",clk=="paper",era=="A"}=={True}
        must((val==v if eligible else val is None),(src,clk,era,v))
        m+=1
    must(state(9,"echo","paper","A") is None and state(0,"witness","paper","A")==0,"zero")
    print("paper_capture=old,ambiguous,new tie=new")
    print("target_9_echo_9_is_not_measurement witness_zero_valid=yes")
    print(f"independent_interval_cases={n} provenance_cases={m}")

if __name__=="__main__":
    main()
