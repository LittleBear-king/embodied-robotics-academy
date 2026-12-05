"""Exact classroom timestamps. No clock queries, network, or input files."""
import argparse
import json
from fractions import Fraction as Q
from itertools import product
from pathlib import Path

def ts(x):
    return [str(v) for v in x] if x is not None else None

def hull(values):
    t=tuple(values)
    return min(t),max(t)

def subtract(a,b):
    return a[0]-b[1],a[1]-b[0]

def arrival(c):
    name,receipt,delay,identity=c
    ok=identity and delay is not None
    return dict(id=name,state="bounded" if ok else "identity_unverified" if not identity else "delay_unverified",
         arrival=ts(receipt),delay=ts(delay),event=ts(subtract(receipt,delay) if ok else None))

A=(Q(99,100),Q(101,100))
H=(Q(500),Q(502))

def map_card(name,source,epoch,expected=True):
    if epoch!="boot-alpha":
        state="epoch_mismatch"
        bound=None
    elif not expected:
        state="mapping_identity_unverified"
        bound=None
    elif source<890 or source>1110:
        state="outside_mapping_validity"
        bound=None
    else:
        k=source-1000
        p=hull(k*a for a in A)
        bound=H[0]+p[0],H[1]+p[1]
        state="bounded"
    return dict(id=name,source=str(source),epoch=epoch,state=state,reference=ts(bound))

def order(name,a,b):
    d=subtract(b,a)
    return dict(id=name,delta=ts(d),state="before" if d[0]>0 else "after" if d[1]<0 else "order_unresolved")

def four():
    t1,t2,t3,t4=map(Q,(100,117,121,129))
    x=t2-t1
    y=t3-t4
    return dict(stamps=ts((t1,t2,t3,t4)),rtt=str(x-y),offset_bound=ts((y,x)),
                symmetry_point=str((x+y)/2),
                witnesses=[dict(offset=str(o),forward=str(x-o),reverse=str(o-y)) for o in (6,0)])

def build():
    return dict(schema="Z013-paper-timestamp-v1",unit="synthetic_ms",
      arrivals=[arrival(c) for c in (
          ("bounded_event",(111,113),(4,9),True),
          ("receipt_only",(111,113),None,True),
          ("identity_missing",(111,113),(4,9),False))],
      mappings=[map_card(*c) for c in (
          ("at_anchor",1000,"boot-alpha"),("earlier_tick",900,"boot-alpha"),
          ("later_tick",1100,"boot-alpha"),("same_number_new_epoch",1100,"boot-beta"),
          ("unverified_identity",1100,"boot-alpha",False),("out_of_validity",1300,"boot-alpha"))],
      delta=dict(same_mapping_shared_offset=ts(hull(100*a for a in A)),
                 marginal_only=ts(subtract((599,603),(500,502)))),
      orders=[order("definite",(102,109),(110,114)),
              order("overlap",(102,109),(107,112)),
              order("touch",(102,109),(109,110)),
              order("reverse",(110,114),(102,109))],
      four_stamp=four())

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    d=p.parse_args().new_dir; d.mkdir()
    (d/"report.json").write_text(json.dumps(build(),indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()

