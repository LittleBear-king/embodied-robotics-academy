"""Fictional layer records only; no I/O except console report."""
import argparse
from itertools import product

PAYLOAD="ABCDEFG"
APP=("ABCD","EFG")
HOST=("AB","CDE","FG")
RX=("A","BCDEF","G")
PEERS=(("full",7),("prefix",5),("none",None),("stale",7))


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def classify(card):
    state, length=card
    if state=="stale":
        return "wrong-episode",None
    if state=="none":
        return "unknown",None
    require(length is not None and 0<=length<=len(PAYLOAD))
    return ("full" if length==len(PAYLOAD) else "prefix"),length


def segments(flags):
    starts=[0]+[i for i,c in enumerate(flags,1) if c]+[len(PAYLOAD)]
    return tuple(PAYLOAD[a:b] for a,b in zip(starts,starts[1:]))


def run():
    require("".join(APP)=="".join(HOST)=="".join(RX)==PAYLOAD)
    require((len(APP),len(HOST),len(RX))==(2,3,3))
    require(tuple(map(classify,PEERS))==(("full",7),("prefix",5),("unknown",None),("wrong-episode",None)))
    def positions(chunks):
        at=0
        out=[]
        for s in chunks:
            out.extend(zip(range(at,at+len(s)),s))
            at+=len(s)
        return out
    all_parts=[segments(bits) for bits in product((0,1),repeat=6)]
    count=0
    for a,h in product(all_parts,repeat=2):
        require("".join(a)=="".join(h))
        require(positions(a)==positions(h)==list(enumerate(PAYLOAD)))
        count+=1
    require(count==4096)
    return "LO071 offline: app=2 calls/7 units host=3 envelopes/7 units RX=3 calls/7 units peer full=7 prefix=5 unknown=1 stale=1; segmentation=4096"


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(run())
