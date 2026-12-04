"""Toy viseme dictionary and visible-evidence checks; no audio or images."""
from pathlib import Path
import itertools,json,sys

TABLE={"C1":"seal","C2":"seal","C3":"seal",
       "W1":"spread","W2":"spread","A1":"open","A2":"open",
       "R1":"round","R2":"round","T1":"lip-edge","T2":"lip-edge"}
# Vector: opening, width, circularity grade, independent lower-lip/contact-edge mark.
CARDS={
    "seal":((0,0),(4,6),(0,1),0),
    "spread":((1,2),(7,9),(0,1),0),
    "open":((4,6),(4,6),(0,1),0),
    "round":((1,3),(2,4),(2,3),0),
    "lip-edge":((1,3),(4,6),(0,1),1),
}
PROTOCOL="toy-symbols/v1"

def cases():
    def z(t,v,**misc): return dict(symbol=t,protocol=PROTOCOL,geometry=v,**misc)
    return {
     "close_a":z("C1",[0,5,0,0]),"close_b":z("C2",[0,5,0,0]),
     "close_c":z("C3",[0,5,0,0]),"spread":z("W1",[2,8,0,0]),
     "open":z("A1",[5,5,0,0]),"rounded":z("R1",[2,3,2,0]),
     "contact":z("T1",[2,5,0,1]),"edge_missing":z("T1",[2,5,0,None]),
     "edge_false":z("T1",[2,5,0,0]),"rounded_without_roundness":z("R1",[2,3,0,0]),
     "occluded_gap":z("C1",[None,5,0,0]),
     "stale_protocol":{**z("C1",[0,5,0,0]),"protocol":"other/v1"},
     "unknown_symbol":z("U9",[0,5,0,0]),"pause":z("PAUSE",[0,5,0,0]),
     "not_front":z("A1",[5,5,0,0],scope="side"),
     "boundary":z("W2",[1,9,1,0]),
    }

def evaluate(r):
    label=TABLE.get(r["symbol"]) if r["protocol"]==PROTOCOL else None
    if label is None:
        return dict(target=None,status="unknown",candidates=None,
                    reason="protocol" if r["protocol"]!=PROTOCOL else "unmapped")
    vals=r["geometry"]
    if r.get("scope","front")!="front" or any(x is None for x in vals):
        return dict(target=label,status="unknown",candidates=None,reason="evidence")
    m=[k for k,(a,b,c,d) in CARDS.items()
       if a[0]<=vals[0]<=a[1] and b[0]<=vals[1]<=b[1] and c[0]<=vals[2]<=c[1] and vals[3]==d]
    cand=sorted(s for s,k in TABLE.items() if k in m)
    return dict(target=label,status="pass" if label in m else "fail",candidates=cand,
                reason=None if label in m else "geometry")

def main():
    r=cases()
    o=dict(protocol=PROTOCOL,cards=CARDS,dictionary=TABLE,raw=r,
           results={k:evaluate(v) for k,v in r.items()})
    payload=json.dumps(o,sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1: print(payload,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]);p.mkdir();(p/"report.json").write_text(payload,encoding="utf8")
    else: raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__": main()
