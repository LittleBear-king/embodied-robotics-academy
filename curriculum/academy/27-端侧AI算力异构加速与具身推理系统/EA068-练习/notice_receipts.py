from itertools import product

TARGET=("II","notice","east")
EVENTS=("posted","picked","readback","memo")
CASES={
    "only_posted":("posted",),
    "picked_not_read":("posted","picked"),
    "complete":("posted","picked","readback"),
    "early_read":("readback","posted","picked"),
    "early_pick":("picked","posted","readback"),
    "repeat":("posted","posted","picked","picked","readback","readback"),
}


def need(test,label):
    if not test:
        raise ValueError(label)


def audit(rows):
    phase=0
    mark=[]
    extras=[]
    for i,(key,event) in enumerate(rows):
        need(event in EVENTS,"unknown witness kind")
        if key!=TARGET or event=="memo":
            continue
        rung=EVENTS.index(event)
        if rung==phase:
            mark.append(i)
            phase+=1
        elif rung>phase:
            extras.append(i)
    return tuple(mark),tuple(extras)


def independent(trace):
    end=-1
    marks=[]
    for kind in EVENTS[:3]:
        i=next((i for i,e in enumerate(trace) if i>end and e==kind),None)
        if i is None:
            break
        marks.append(i)
        end=i
    bulk=tuple(i for i,e in enumerate(trace) if e!="memo" and
               sum(p<i for p in marks)<EVENTS.index(e))
    return tuple(marks),bulk


def tagged(trace):
    return [(TARGET,x) for x in trace]


def main():
    expected=((0,), (0,1), (0,1,2), (1,2), (1,), (0,2,4))
    for (name,trace), marks in zip(CASES.items(),expected):
        out=audit(tagged(trace))
        need(out[0]==marks and out==independent(trace),"hand row")
        print(name,*out)
    for trace in product(EVENTS,repeat=5):
        need(audit(tagged(trace))==independent(trace),"chronology")
    need(audit(tagged(("posted","picked"))+[(("II","notice","west"),"readback")])[0]==(0,1),"separate reader")
    need(audit(tagged(("posted","picked"))+[(("I","notice","east"),"readback")])[0]==(0,1),"separate issue")
    try:
        audit(tagged(("invented",)))
    except ValueError as exc:
        need(str(exc)=="unknown witness kind","wrong reason")
    else:
        raise ValueError("bad kind accepted")
    print("1024 traces; 6 hand rows; 3 controls")


if __name__=="__main__":
    main()
