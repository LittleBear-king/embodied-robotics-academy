"""Synthetic charting example only; no process acceptance or device actions."""
from collections import Counter
from fractions import Fraction as F
from itertools import chain

A2,D3,D4=F(".729"),F(0),F("2.282")  # rounded teaching factors, n=4 only
OFFSETS=tuple(map(F,("-.3","-.1",".1",".3")))


def rows(centers):
    return tuple(tuple(F(c)+q for q in OFFSETS) for c in centers)


BASE=rows(("-.1",".1","-.1",".1","-.1",".1","-.1",".1"))
WATCH=rows((0,0,0,0,".7",".7",".7",".7"))


def summarize(group):
    if len(group)!=4:
        raise ValueError("the rounded factors apply only to groups of four")
    return sum(group,F(0))/4,max(group)-min(group)


def limits(base):
    summaries=tuple(map(summarize,base))
    if not summaries:
        raise ValueError("independent baseline missing")
    x=sum(x for x,_ in summaries)/len(summaries)
    r=sum(y for _,y in summaries)/len(summaries)
    if r<=0:
        raise ValueError("degenerate baseline for this teaching chart")
    return (x-A2*r,x,x+A2*r),(D3*r,r,D4*r)


def mix(data):
    early,late=data[:4],data[4:]
    return tuple(g for a,b in zip(early,late)
                 for g in (a[:2]+b[2:], b[:2]+a[2:]))


def inspect(groups, bands):
    (xl,_,xh),(rl,_,rh)=bands
    for i,g in enumerate(groups,1):
        x,r=summarize(g)
        yield i,x,r,x<xl or x>xh,r<rl or r>rh


def verify():
    b=limits(BASE)
    assert b==((F("-.4374"),F(0),F(".4374")),(F(0),F(".6"),F("1.3692")))
    reordered=mix(WATCH)
    assert Counter(chain.from_iterable(reordered)) == Counter(chain.from_iterable(WATCH))
    chronological=tuple(inspect(WATCH,b))
    mixed=tuple(inspect(reordered,b))
    assert [k for k,_,_,xa,ra in chronological if xa]==[5,6,7,8]
    assert not any(ra for _,_,_,xa,ra in chronological)
    assert not any(xa or ra for _,_,_,xa,ra in mixed)
    assert all(x==F(".35") for _,x,_,_,_ in mixed)
    assert [r for _,_,r,_,_ in mixed] == [F("1.3"),F(".5")]*4
    touch=tuple(inspect((tuple(x+F(".4374") for x in OFFSETS),),b))[0]
    assert not touch[3] and not touch[4]  # strict outside rule
    assert all(x>F(".4374") for _,x,_,xa,_ in chronological if xa)
    for delta, raw_alarm, mixed_alarm in (
        (".4374",False,False),(".4375",True,False),
        (".7692",True,False),(".7693",True,True)):
        d=rows((0,0,0,0,delta,delta,delta,delta))
        assert any(xa or ra for _,_,_,xa,ra in inspect(d,b)) == raw_alarm
        assert any(xa or ra for _,_,_,xa,ra in inspect(mix(d),b)) == mixed_alarm
    for invalid in ((), (OFFSETS[:3],), ((F(0),)*4,)):
        try:
            limits(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid baseline not rejected")
    return b,chronological,mixed


if __name__=="__main__":
    b,chronological,mixed=verify()
    print("PASS: hand limits, sample preservation, isolated shift and edge semantics")
    print("fixed x limits",tuple(float(f) for f in b[0]),
          "fixed R limits",tuple(float(f) for f in b[1]))
    for name,data in (("time batches",chronological),("mixed time halves",mixed)):
        print(name)
        for k,x,r,xs,rs in data:
            print(k,float(x),float(r),"x alarm" if xs else "-","range alarm" if rs else "-")
    print("TEACHING ONLY: no severity, capability, or product disposition.")
