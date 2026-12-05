"""Hand table plus witness construction independent of the production mapping."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

def need(cond,label):
    if not cond: raise ValueError(label)

def sl(s): return None if s is None else s.split()

def mapping(ident,s,epoch,state,grid):
    return dict(id=ident,source=s,epoch=epoch,state=state,reference=sl(grid))

def ordering(ident,d,state):
    return dict(id=ident,delta=sl(d),state=state)

def build():
    # Alternative derivation: enumerate reference timeline witnesses
    # from two slopes and two anchor histories, then read those histories at tick x.
    worlds=[(m,z) for m in (Q(99,100),Q(101,100)) for z in (500,502)]
    for x,want in [(900,(399,403)),(1000,(500,502)),(1100,(599,603))]:
        ys=[m*x+(z-1000*m) for m,z in worlds]
        need((min(ys),max(ys))==want,str(x))
    for b,f,g in [(6,11,14),(0,17,8)]:
        # A sends at real 100; B waits four physical units; then A receives.
        received=100+f
        need(received+b==117 and received+4+b==121 and received+4+g==129,"clock witness")
    return dict(schema="Z013-paper-timestamp-v1",unit="synthetic_ms",
      arrivals=[
       dict(id="bounded_event",state="bounded",arrival=["111","113"],delay=["4","9"],event=["102","109"]),
       dict(id="receipt_only",state="delay_unverified",arrival=["111","113"],delay=None,event=None),
       dict(id="identity_missing",state="identity_unverified",arrival=["111","113"],delay=["4","9"],event=None)],
      mappings=[
       mapping("at_anchor","1000","boot-alpha","bounded","500 502"),
       mapping("earlier_tick","900","boot-alpha","bounded","399 403"),
       mapping("later_tick","1100","boot-alpha","bounded","599 603"),
       mapping("same_number_new_epoch","1100","boot-beta","epoch_mismatch",None),
       mapping("unverified_identity","1100","boot-alpha","mapping_identity_unverified",None),
       mapping("out_of_validity","1300","boot-alpha","outside_mapping_validity",None)],
      delta=dict(same_mapping_shared_offset=["99","101"],marginal_only=["97","103"]),
      orders=[
       ordering("definite","1 12","before"),ordering("overlap","-2 10","order_unresolved"),
       ordering("touch","0 8","order_unresolved"),ordering("reverse","-12 -1","after")],
      four_stamp=dict(stamps=["100","117","121","129"],rtt="25",offset_bound=["-8","17"],
         symmetry_point="9/2",witnesses=[dict(offset="6",forward="11",reverse="14"),
                                       dict(offset="0",forward="17",reverse="8")]))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("report",type=Path)
    wanted=(json.dumps(build(),indent=2,sort_keys=True)+"\n").encode("utf-8")
    need(ap.parse_args().report.read_bytes()==wanted,"independent timeline oracle mismatch")
    print("Z013: event and mapping cards match independent timeline witnesses")

if __name__=="__main__":
    main()

