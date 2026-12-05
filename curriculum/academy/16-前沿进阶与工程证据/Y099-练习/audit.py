"""Fictitious paper scope only. No authority, resource reads or side effect."""
from itertools import product

def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def review(required,present,marks):
    deny={k for k,v in marks.items() if v=="no"}
    unknown={k for k,v in marks.items() if v=="?"}
    return (required-present,present-required,present&deny,present&unknown,
            required&deny,required&unknown)

def oracle(universe,required,present,marks):
    bins=[set() for _ in range(6)]
    for k in universe:
        bits=(k in required,k in present)
        if bits==(True,False):
            bins[0].add(k)
        if bits==(False,True):
            bins[1].add(k)
        if marks[k]=="no":
            if bits[1]:
                bins[2].add(k)
            if bits[0]:
                bins[4].add(k)
        if marks[k]=="?":
            if bits[1]:
                bins[3].add(k)
            if bits[0]:
                bins[5].add(k)
    return tuple(bins)

def main():
    keys=("a","b","c","d","e")
    required={"a","b","c"}; present={"a","d","e"}
    marks=dict(zip(keys,("yes","no","?","no","?")))
    report=review(required,present,marks)
    must(report==({"b","c"},{"d","e"},{"d"},{"e"},{"b"},{"c"}),report)
    must(report==oracle(keys,required,present,marks),"paper oracle")
    n=0
    domain=("x","y","z")
    choices=tuple({k for k,v in zip(domain,mask) if v} for mask in product((0,1),repeat=3))
    for r,p,l in product(choices,choices,product(("yes","no","?"),repeat=3)):
        m=dict(zip(domain,l))
        out=review(r,p,m)
        must(out==oracle(domain,r,p,m),(r,p,m,out))
        # Presence cannot resolve independent documentary marks.
        must(out[4:]==review(r,set(),m)[4:],"scope independent")
        n+=1
    print("missing=b,c surplus=d,e shown_denied=d shown_unknown=e required_denied=b required_unknown=c")
    print(f"independent_audit_tables={n}")

if __name__=="__main__":
    main()
