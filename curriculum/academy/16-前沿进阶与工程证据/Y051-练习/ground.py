from itertools import product

def refer(matrix, complete):
    if not complete:
        return "incomplete-scene", None
    defn = tuple(i for i,row in enumerate(matrix) if all(x=="T" for x in row))
    poss = tuple(i for i,row in enumerate(matrix) if not any(x=="F" for x in row))
    if not poss:
        return "no-match", None
    if len(poss)==len(defn)==1:
        return "unique", defn[0]
    if len(defn)>=2:
        return "multiple-confirmed", None
    return "unresolved", None

def world_witness(matrix, complete):
    if not complete:
        return "incomplete-scene", None
    lists=tuple(tuple(product(*((True,False) if c=="?" else (c=="T",) for c in row)))
                for row in matrix)
    worlds=[set(i for i,row in enumerate(done) if all(row)) for done in product(*lists)]
    seen=set.union(set(),*worlds)
    always=set.intersection(set(range(len(matrix))),*worlds)
    if not seen:
        return "no-match",None
    if seen==always and len(seen)==1:
        return "unique",next(iter(seen))
    if len(always)>=2:
        return "multiple-confirmed",None
    return "unresolved",None

def outcome(matrix, complete, caps):
    tag,index=refer(matrix,complete)
    if index is None:
        return tag,None
    return {"T":"goal-proposal","F":"referent-known-unavailable","?":"referent-known-capability-unresolved"}[caps[index]],index

def require(ok,why):
    if not ok: raise SystemExit(why)

def main():
    anchors=(
        (("TT","FT","TF"),True,"TFT",("goal-proposal",0)),
        (("TT","?T","TF"),True,"TFT",("unresolved",None)),
        (("TT","TT","TF"),True,"TFT",("multiple-confirmed",None)),
        (("TT","FF","TF"),True,"FFT",("referent-known-unavailable",0)),
        (("TT","FF","TF"),True,"?FT",("referent-known-capability-unresolved",0)),
        (("TT","FF","TF"),False,"TFT",("incomplete-scene",None)),
        (("FT","FF","TF"),True,"TFT",("no-match",None)),
    )
    for matrix,c,caps,x in anchors:
        require(outcome(matrix,c,caps)==x,"manual goal anchor")
    n=0
    for length in range(5):
        for flat in product("TF?",repeat=2*length):
            matrix=tuple(zip(flat[::2],flat[1::2]))
            for complete in (False,True):
                require(refer(matrix,complete)==world_witness(matrix,complete),"world witness")
                n+=1
    print("anchor classes",*(x[0] for _,_,_,x in anchors))
    print("independent scene cases",n)
    print("capability cannot disambiguate a definite reference; proposals are not actions")
if __name__=="__main__":
    main()
