"""Synthetic wall ledger and independent first-event cohort; no real device access."""
from fractions import Fraction

LABELS=("run","restore","pause","unknown")
WALL=((0,8,"run"),(8,11,"restore"),(11,16,"run"),(16,20,"pause"),
      (20,27,"run"),(27,31,"unknown"),(31,38,"run"),(38,44,"restore"),
      (44,50,"run"),(50,52,"pause"),(52,60,"run"))
# (unique recovery episode, witnessed fault, attempts, independently witnessed restore)
FIX=(("one",8,(9,10),11),("two",38,(39,),44))
# Each row is a DIFFERENT classroom sample.
COHORT=((2,"event"),(3,"censor"),(4,"event"),(4,"censor"),(6,"censor"))

def ledger(limit, segments, incidents=()):
    if type(limit) is not int or limit<=0: raise ValueError("invalid window")
    counts=dict.fromkeys(LABELS,0)
    cursor=0
    segments=tuple(segments)
    for lo,hi,label in segments:
        if type(lo) is not int or type(hi) is not int or lo!=cursor or not lo<hi<=limit or label not in counts:
            raise ValueError("invalid partition")
        counts[label]+=hi-lo
        cursor=hi
    if cursor!=limit: raise ValueError("incomplete partition")
    expected={(a,b) for a,b,s in segments if s=="restore"}
    seen=set()
    episodes=set()
    attempts=0
    for key,start,stamps,end in incidents:
        if not key or key in episodes or (start,end) in seen or (start,end) not in expected:
            raise ValueError("invalid or duplicate restore")
        if not stamps or len(set(stamps))!=len(stamps) or any(type(x) is not int or not start<=x<end for x in stamps):
            raise ValueError("invalid attempt stamps")
        idx=segments.index((start,end,"restore"))
        if idx==0 or idx+1>=len(segments) or segments[idx-1][2]!="run" or segments[idx+1][2]!="run":
            raise ValueError("no witnessed run across restore")
        seen.add((start,end))
        episodes.add(key)
        attempts+=len(stamps)
    if seen!=expected: raise ValueError("restore episode lacks evidence")
    plan=limit-counts["pause"]
    run=counts["run"]; un=counts["unknown"]
    return counts,len(episodes),attempts,(Fraction(run,plan),Fraction(run+un,plan)) if plan else None

def check(rows):
    rows=tuple(rows)
    if not rows or any(type(t) is not int or t<1 or k not in ("event","censor") for t,k in rows):
        raise ValueError("invalid closed cohort")
    return rows

def km(rows):
    rows=check(rows)
    at_risk=len(rows)
    survive=Fraction(1)
    points=[]
    for time in sorted({t for t,k in rows}):
        dead=sum((t,k)==(time,"event") for t,k in rows)
        cut=sum((t,k)==(time,"censor") for t,k in rows)
        survive*=Fraction(at_risk-dead,at_risk)
        points.append((time,at_risk,dead,cut,survive))
        at_risk-=dead+cut
    return points

def landmark(rows, horizon):
    if type(horizon) is not int or horizon<0: raise ValueError("invalid horizon")
    rows=check(rows)
    yes=sum(t>horizon or (t==horizon and k=="censor") for t,k in rows)
    no=sum(t<=horizon and k=="event" for t,k in rows)
    return Fraction(yes,len(rows)),Fraction(len(rows)-no,len(rows))

if __name__=="__main__":
    print(ledger(60,WALL,FIX))
    print(km(COHORT))
    print(landmark(COHORT,4))
