"""Synthetic snapshots only: arrival cut, event-time deadline, ranking."""
import argparse
import csv
from pathlib import Path
from typing import NamedTuple, Optional

class Candidate(NamedTuple):
    key: str
    rank: int
    arrival: int
    start: Optional[int]
    end: Optional[int]
    epoch: int = 2

CASES = (
 ("late_high",10,20,[Candidate("low",2,19,8,13),Candidate("high",99,20,4,10)],"low"),
 ("high_current",10,20,[Candidate("low",2,19,8,13),Candidate("high",99,20,4,11)],"high"),
 ("not_seen",10,20,[Candidate("low",2,19,8,13),Candidate("high",99,21,4,11)],"low"),
 ("at_start",10,20,[Candidate("low",2,19,8,13),Candidate("high",99,20,10,12)],"high"),
 ("future",10,20,[Candidate("low",2,19,8,13),Candidate("high",99,18,11,13)],"low"),
 ("old_epoch",10,20,[Candidate("low",2,19,8,13),Candidate("high",99,20,4,11,1)],"low"),
 ("unknown_validity",10,20,[Candidate("low",2,19,8,13),Candidate("high",99,20,None,11)],"low"),
 ("unknown_only",10,20,[Candidate("high",99,20,4,None)],""),
 ("inverted",10,20,[Candidate("high",99,20,12,9)],""),
 ("empty_interval",10,20,[Candidate("high",99,20,10,10)],""),
 ("tie",10,20,[Candidate("a",5,18,9,11),Candidate("b",5,20,9,11)],"a"),
 ("no_candidates",10,20,[],""),
 ("paired_earlier",9,20,[Candidate("low",2,19,8,13),Candidate("high",99,20,4,10)],"high"),
 ("same_arrival",10,20,[Candidate("low",2,20,9,11),Candidate("high",99,20,1,9)],"low"),
)

def evaluate(target, cut, candidates):
    eligible = []
    audit = []
    for c in candidates:
        if c.arrival > cut:
            why = "not_visible"
        elif c.epoch != 2:
            why = "wrong_epoch"
        elif c.start is None or c.end is None:
            why = "unknown_validity"
        elif c.start >= c.end:
            why = "invalid_interval"
        elif target < c.start:
            why = "not_started"
        elif target >= c.end:
            why = "expired"
        else:
            why = "eligible"
            eligible.append(c)
        audit.append((*c, why))
    ordered = sorted(eligible,key=lambda c:(-c.rank,c.key))
    winner = ordered[0].key if ordered else ""
    seen = sorted((c for c in candidates if c.arrival <= cut),key=lambda c:(-c.rank,c.key))
    blind = seen[0].key if seen else ""
    return winner,blind,sorted(audit)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new-dir",type=Path)
    out=parser.parse_args().new_dir
    decisions, audits=[],[]
    for name,t,cut,candidates,expected in CASES:
        winner,blind,trace=evaluate(t,cut,candidates)
        if winner != expected or evaluate(t,cut,list(reversed(candidates))) != (winner,blind,trace):
            raise RuntimeError(name)
        decisions.append((name,t,cut,winner,blind))
        audits.extend((name,*r) for r in trace)
    if out:
        out.mkdir()
        for basename,header,rows in (
          ("decisions.csv","case,target,arrival_cut,winner,blind",decisions),
          ("audit.csv","case,key,rank,arrival,start,end,epoch,reason",audits)):
            with (out/basename).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n")
                w.writerow(header.split(","))
                w.writerows(rows)
    print(f"{len(decisions)} cases; {len(audits)} candidates; "
          f"{sum(r[-2]!=r[-1] for r in decisions)} blind-ranking differences")
if __name__=="__main__":
    main()
