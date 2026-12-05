from fractions import Fraction as Q
from itertools import product

def normalize(schema,raw):
    if schema=="U16-mm":
        if type(raw) is not int or not 0<=raw<=65535:
            return "encoding",None
        return ("invalid",None) if raw==0 else ("measured",Q(raw,1000))
    if schema=="F32-m":
        nonfinite={"nan":"invalid","-inf":"too-near","+inf":"too-far"}
        if isinstance(raw,str):
            return nonfinite.get(raw,"encoding"),None
        if type(raw) not in (int,Q):
            return "encoding",None
        return ("measured",Q(raw)) if raw>0 else ("domain",None)
    return "encoding",None

def combine(samples,weights):
    coverage=sum(w for (s,_),w in zip(samples,weights) if s=="measured")
    if coverage==0:
        return None,Q(0)
    return sum(w*z for (s,z),w in zip(samples,weights) if s=="measured")/coverage,coverage

def expanded(samples,counts):
    expanded=tuple(z for (s,z),count in zip(samples,counts)
                   if s=="measured" for _ in range(count))
    return (Q(sum(expanded),len(expanded)) if expanded else None,
            Q(len(expanded),sum(counts)))

def need(a,b):
    if a!=b:
        raise SystemExit(f"{a!r} != {b!r}")

def main():
    need(normalize("U16-mm",0),("invalid",None))
    need(normalize("U16-mm",1500),("measured",Q(3,2)))
    need(normalize("F32-m",Q(3,2)),("measured",Q(3,2)))
    need(tuple(normalize("F32-m",z)[0] for z in ("nan","-inf","+inf")),
         ("invalid","too-near","too-far"))
    need(normalize("F32-m",0),("domain",None))
    need(normalize("U16-mm",-1),("encoding",None))
    good,empty=("measured",Q(2)),("invalid",None)
    need(combine((good,empty,empty,good),(Q(1,4),)*4),(Q(2),Q(1,2)))
    need(combine((empty,)*4,(Q(1,4),)*4),(None,Q(0)))
    need(combine((good,("measured",Q(6)),empty,empty),(Q(1,4),)*4),(Q(4),Q(1,2)))
    states=(good,("measured",Q(6)),empty,("too-near",None),("too-far",None),
            ("outside",None),("estimated",Q(4)))
    n=0
    for samples in product(states,repeat=4):
        for ticks in product((1,3),repeat=4):
            weights=tuple(Q(k,sum(ticks)) for k in ticks)
            need(combine(samples,weights),expanded(samples,ticks))
            n+=1
    need(n,38416)
    print("9 anchors; 38416 masks/weights: conditional arithmetic equals unit expansion")
    print("2,invalid,invalid,2 -> proxy 2/support 1/2; 2,6 across edge -> proxy 4, not observed")

if __name__=="__main__":
    main()
