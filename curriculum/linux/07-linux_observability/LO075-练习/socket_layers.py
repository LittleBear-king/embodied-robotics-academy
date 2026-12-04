"""Pure fictional evidence ledger. Does not use sockets or real frames."""
import argparse
from itertools import product

# Evidence identity, source class, business identity and episode.
ROWS=(("e1","local","A","new"),("e2","rx","B","new"),
      ("e3","rx","C","new"),("e4","rx","D","old"),
      ("e2","rx","B","new"),("e5","diagnostic",None,"new"))
NAMES=frozenset("ABCDEF")
ACKS=(("B","new"),("D","old"))


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def classify(rows):
    seen={}
    counts={c:0 for c in ("local","rx","wrong","diagnostic","replica")}
    covers=set()
    for rid, source, item, epoch in rows:
        original=(source,item,epoch)
        if rid in seen:
            require(seen[rid]==original)
            counts["replica"]+=1
            continue
        seen[rid]=original
        if source=="diagnostic":
            counts["diagnostic"]+=1
        elif epoch!="new" or item not in NAMES:
            counts["wrong"]+=1
        else:
            counts[source]+=1
            if source=="rx":
                covers.add(item)
    return counts,covers


def run():
    counts,covers=classify(ROWS)
    require(counts=={"local":1,"rx":2,"wrong":1,"diagnostic":1,"replica":1})
    require(covers=={"B","C"})
    proof={who for who,epoch in ACKS if epoch=="new" and who in NAMES}
    require(proof=={"B"})
    require(NAMES-proof==set("ACDEF"))
    cases=(
       ("local","A","new","local"),("rx","B","new","rx"),
       ("rx","D","old","wrong"),("diagnostic",None,"new","diagnostic"),
    )
    checked=0
    for items in product(cases,repeat=5):
        rr=tuple((i,source,who,epoch) for i,(source,who,epoch,_) in enumerate(items))
        got, covered=classify(rr)
        independent={c:len({i for i,v in enumerate(items) if v[-1]==c})
                     for c in ("local","rx","wrong","diagnostic")}
        require({k:v for k,v in got.items() if k!="replica"}==independent)
        require(len(covered)==(1 if independent["rx"] else 0))
        require(sum(got.values())==5)
        checked+=1
    require(checked==1024)
    return "LO075 offline: six rows local=1 matching-rx=2 wrong=1 diagnostic=1 replica=1; six expected receive-evidence=2 peer-proof=1 unknown-peer=5; grid=1024"


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(run())
