import argparse
from fractions import Fraction as F
import json
from pathlib import Path

CARDS={"A":(2,3,1),"B":(3,6,0),"C":(4,7,1),"D":(5,5,1),
       "E":(6,6,0),"F":(None,4,1),"G":(1,2,0),"H":(4,None,None)}
PLAN={"A","B","C","D","H"}

def summary(usable):
    count=len(usable)
    yes=sum(usable.values())
    return dict(ids=sorted(usable),passed=yes,
                conditional=str(F(yes,count)) if count else None,
                plan_band=[str(F(yes,len(PLAN))),str(F(yes+len(PLAN)-count,len(PLAN)))])

def examine(cards,lag,stop):
    rows={}
    usable={}
    for key,(e,r,v) in cards.items():
        r=None if r is None else r+lag
        if e is None:
            state="unknown_event"
        elif not 2<=e<=5:
            state="outside_event_window"
        elif r is None:
            state="unknown_availability"
        elif stop is not None and r>stop:
            state="late"
        else:
            state="usable"
            usable[key]=v
        rows[key]=dict(event=e,available=r,state=state,scored=v if state=="usable" else None)
    return dict(rows=rows,**summary(usable))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    bad={k:v for k,(_,r,v) in CARDS.items() if r is not None and 2<=r<=5}
    report=dict(reference=examine(CARDS,0,6),
                delayed=examine(CARDS,1,6),
                reordered=examine(dict(reversed(list(CARDS.items()))),0,6),
                retrospective=examine(CARDS,0,None),
                bad_proxy=dict(ids=sorted(bad),conditional=str(F(sum(bad.values()),len(bad)))))
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
