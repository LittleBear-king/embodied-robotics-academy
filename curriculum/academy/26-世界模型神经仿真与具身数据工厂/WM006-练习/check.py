"""Synthetic notebook snapshots. Ranges are half-open."""
from itertools import groupby, product

def validate(low, high, records):
    if type(low) is not int or type(high) is not int or not low <= high:
        raise ValueError("bad manifest")
    for slot, value in records:
        if type(slot) is not int or not low <= slot < high:
            raise ValueError("out of manifest")
        if type(value) not in (int, type(None)):
            raise ValueError("unsupported paper mark")

def runs(values):
    return tuple((seq[0], seq[-1]+1)
                 for _, group in groupby(enumerate(values), lambda t:t[1]-t[0])
                 if (seq := [v for _,v in group]))

def row_status(values):
    if len(values) > 1:
        return "duplicate" if all(v == values[0] for v in values) else "conflict"
    return "unknown" if values[0] is None else "known"

def bitmap(low, high, records):
    validate(low,high,records)
    buckets=[[] for _ in range(high-low)]
    for slot,value in records:
        buckets[slot-low].append(value)
    gaps=runs(i+low for i,b in enumerate(buckets) if not b)
    statuses=tuple((i+low,row_status(b)) for i,b in enumerate(buckets) if b)
    return gaps,statuses

def interval(low, high, records):
    validate(low,high,records)
    grouped=groupby(sorted(records,key=lambda pair:pair[0]),lambda pair:pair[0])
    cursor=low
    gaps=[]
    statuses=[]
    for slot,group in grouped:
        if cursor < slot:
            gaps.append((cursor,slot))
        first,*rest=[v for _,v in group]
        count=len(rest)+1
        if count == 1:
            status="known" if first is not None else "unknown"
        else:
            status="conflict" if len(set([first,*rest]))>1 else "duplicate"
        statuses.append((slot,status))
        cursor=slot+1
    if cursor < high:
        gaps.append((cursor,high))
    return tuple(gaps),tuple(statuses)

def require(condition):
    if not condition:
        raise ValueError("paper evidence mismatch")

def main():
    menus=((),(0,),(None,),(1,1),(None,0),(0,1))
    count=0
    for n in range(6):
        for options in product(menus,repeat=n):
            rows=[(i,v) for i,values in enumerate(options,-3) for v in values]
            expected=bitmap(-3,-3+n,rows)
            require(expected==interval(-3,-3+n,list(reversed(rows))))
            g,s=expected
            require(sum(b-a for a,b in g)+len(s)==n)
            count+=1
    fixture=[(4,None),(5,0),(5,0),(7,2),(7,None)]
    require(interval(2,9,fixture)==(((2,4),(6,7),(8,9)),((4,"unknown"),(5,"duplicate"),(7,"conflict"))))
    require(interval(2,2,[])==((),()))
    for low,high,rows in ((2,1,[]),(0,2,[(2,0)]),(0,2,[(True,1)]),(0,2,[(1,"?")])):
        for f in (interval,bitmap):
            try:
                f(low,high,rows)
            except ValueError:
                continue
            raise ValueError("invalid fixture accepted")
    print("finite independent audit pairs", count)
    print("prefix, internal and tail; unknown, duplicate and conflict:", interval(2,9,fixture))
    print("empty manifest and four validation negatives passed")

if __name__=="__main__":
    main()
