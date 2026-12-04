"""Four synthetic evidence layers; exact causal IDs, not temporal proximity."""
import argparse
import csv
from pathlib import Path
from typing import NamedTuple

class Row(NamedTuple):
    layer: str
    record: str
    case_key: str
    epoch: int
    parent: str
    tick: int
    claim: str

def event(layer, record, parent, tick, claim, key="C", epoch=2):
    return Row(layer,record,key,epoch,parent,tick,claim)

S=event("speech","s","",1,"requests_close")
A=event("arb","a","s",2,"close_selected")
D=event("driver","d","a",3,"accepted")
def o(kind="open_observed",tick=7,parent="d",key="C",epoch=2):
    return event("obs","o",parent,tick,kind,key,epoch)
CASES=(
 ("closed", (S,A,D,o("closed_observed")), "closed_observed"),
 ("miss", (S,A,D,o()), "observed_open_after_accept"),
 ("arb_reject", (S,A._replace(claim="close_not_selected")), "not_selected"),
 ("driver_reject", (S,A,D._replace(claim="rejected")), "driver_rejected"),
 ("missing_speech", (A,D,o()), "speech_missing"),
 ("missing_arb", (S,D,o()), "arb_missing"),
 ("missing_driver", (S,A,o()), "driver_missing"),
 ("missing_obs", (S,A,D), "obs_missing"),
 ("wrong_link", (S,A,D,o(parent="d-other")), "obs_link_mismatch"),
 ("other_key", (S,A,D,o(key="K")), "obs_scope_mismatch"),
 ("other_epoch", (S,A,D,o(epoch=1)), "obs_scope_mismatch"),
 ("early_obs", (S,A,D,o(tick=5)), "obs_outside_window"),
 ("end_excluded", (S,A,D,o(tick=9)), "obs_outside_window"),
 ("occluded", (S,A,D,o("occluded")), "obs_unreadable"),
 ("duplicate_obs", (S,A,D,o(),o("closed_observed")._replace(record="o2")), "obs_ambiguous"),
 ("decoy_then_match", (S,A,D,o(tick=6,key="K")._replace(record="decoy"),o("closed_observed",tick=8)), "closed_observed"),
)
def correlate(rows):
    parent=""
    path=[]
    for layer in ("speech","arb","driver","obs"):
        same_layer=[r for r in rows if r.layer==layer]
        scoped=[r for r in same_layer if (r.case_key,r.epoch)==("C",2)]
        linked=[r for r in scoped if r.parent==parent]
        if not same_layer:
            return layer+"_missing",path
        if not scoped:
            return layer+"_scope_mismatch",path
        if not linked:
            return layer+"_link_mismatch",path
        if len(linked)>1:
            return layer+"_ambiguous",path
        row=linked[0]
        path.append(row.record)
        parent=row.record
        if layer=="arb" and row.claim=="close_not_selected":
            return "not_selected",path
        if layer=="driver" and row.claim=="rejected":
            return "driver_rejected",path
        if layer=="obs":
            if not 6<=row.tick<9:
                return "obs_outside_window",path
            if row.claim=="occluded":
                return "obs_unreadable",path
            return ("closed_observed" if row.claim=="closed_observed" else
                    "observed_open_after_accept"),path
    raise RuntimeError("unreachable")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    out=p.parse_args().new_dir
    records,decisions=[],[]
    for case,rows,exp in CASES:
        result,path=correlate(rows)
        if result!=exp or correlate(tuple(reversed(rows)))!=(result,path):
            raise RuntimeError(case)
        seen=[r for r in rows if r.layer=="obs"]
        nearest=min(seen,key=lambda r:(abs(r.tick-6),r.record)).claim if seen else ""
        records.extend((case,*r) for r in rows)
        decisions.append((case,result,";".join(path),nearest))
    if out:
        out.mkdir()
        for name,header,data in (
            ("records.csv","case,layer,record,case_key,epoch,parent,tick,claim",records),
            ("decisions.csv","case,diagnosis,linked_path,blind_nearest_observation",decisions),
        ):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n")
                w.writerow(header.split(","))
                w.writerows(data)
    print(f"{len(CASES)} cases; {len(records)} evidence rows; reverse order verified")
if __name__=="__main__":
    main()
