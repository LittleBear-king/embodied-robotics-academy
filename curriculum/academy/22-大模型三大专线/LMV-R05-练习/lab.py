from collections import Counter

ALPHABET=frozenset("O0I1")
TRUTH={"a":"O","b":"0","c":"I","d":"1","e":"O","f":"I"}

def report(records):
    seen=set()
    out=Counter()
    for slot, state, seq in records:
        if slot not in TRUTH or slot in seen:
            raise ValueError("slot")
        seen.add(slot)
        if state=="abstain" and not seq:
            out["abstain"]+=1
            continue
        candidates=set(seq)
        if state!="guess" or not candidates or len(candidates)!=len(seq) or not candidates<=ALPHABET:
            raise ValueError("candidate")
        out["guessed"]+=1
        out["load"]+=len(candidates)
        if TRUTH[slot] in candidates:
            out["covered"]+=1
        if len(candidates)==1:
            out["single"]+=1
            out["single_right"]+=TRUTH[slot] in candidates
    out["missing"]=len(TRUTH)-len(seen)
    return tuple(out[k] for k in ("guessed","covered","load","single","single_right","abstain","missing"))

samples=[
  ([("a","guess","O0"),("b","guess","O"),("c","guess","I"),("d","abstain",""),("f","guess","I1")],
   (4,3,6,2,1,1,1)),
  ([(slot,"guess","O0I1") for slot in TRUTH],(6,6,24,0,0,0,0)),
  ([(slot,"guess",v) for slot,v in TRUTH.items()],(6,6,6,6,6,0,0)),
  ([(slot,"abstain","") for slot in TRUTH],(0,0,0,0,0,6,0)),
  ([],(0,0,0,0,0,0,6))]
for rows, expected in samples:
    result=report(rows)
    if result!=expected:
        raise AssertionError((result,expected))
    print(*result)
for rows in [[("a","guess","OO")],[("a","guess","X")],[("a","guess","")],
             [("a","abstain","O")],[("z","guess","I")],[("a","abstain",""),("a","guess","O")]]:
    try:
        report(rows)
    except ValueError:
        print("rejected")
    else:
        raise AssertionError("invalid input accepted")
