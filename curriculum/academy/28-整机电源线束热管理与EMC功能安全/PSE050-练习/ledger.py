"""Compare entirely fictional classroom catalogue revisions."""
from itertools import product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(rows):
    require(all(k in {"a","b","c"} and x in {0,1} for k,x in rows), "label")
    require(len({k for k,_ in rows}) == len(rows), "double-key")


def keys_view(before, after):
    validate(before)
    validate(after)
    a, b = dict(before), dict(after)
    return tuple((k,a.get(k),b.get(k)) for k in sorted(a.keys() | b.keys()) if a.get(k) != b.get(k))


def merge_view(before, after):
    validate(before)
    validate(after)
    a,b = sorted(before),sorted(after)
    i=j=0
    edits=[]
    while i<len(a) or j<len(b):
        if j == len(b) or (i<len(a) and a[i][0]<b[j][0]):
            k,x=a[i]
            edits.append((k,x,None))
            i+=1
        elif i == len(a) or b[j][0]<a[i][0]:
            k,y=b[j]
            edits.append((k,None,y))
            j+=1
        else:
            k,x=a[i]
            y=b[j][1]
            if x!=y:
                edits.append((k,x,y))
            i+=1
            j+=1
    return tuple(edits)


def replay(before, edits):
    validate(before)
    a=dict(before)
    for k,x,y in edits:
        require(a.get(k)==x, "stale-diff")
        if y is None:
            del a[k]
        else:
            a[k]=y
    return sorted(a.items())


def test():
    rows=[[(k,v) for k,v in zip("abc", vals) if v is not None]
          for vals in product((None,0,1),repeat=3)]
    count=0
    for a,b in product(rows,repeat=2):
        p,q=keys_view(a,b),merge_view(a,b)
        require(p==q and replay(a,p)==sorted(b), "compare")
        require(replay(b, ((k,y,x) for k,x,y in p))==sorted(a), "reverse")
        count+=1
    require(keys_view([("a",0),("b",1)],[("a",1),("b",0)]) ==
            (("a",0,1),("b",1,0)), "same-total")
    for bad, why in [([("a",0),("a",1)], "double-key"), ([("d",0)], "label")]:
        try:
            keys_view(bad,[])
        except ValueError as exc:
            require(str(exc)==why,"wrong-error")
        else:
            raise RuntimeError("invalid school record")
    try:
        replay([("a",0)], (("a",1,0),))
    except ValueError as exc:
        require(str(exc)=="stale-diff","stale")
    else:
        raise RuntimeError("wrong baseline")
    print(f"fictional catalogue pairs: {count}; same-total contrast: 1; negative cases: 3")


if __name__ == "__main__":
    test()
