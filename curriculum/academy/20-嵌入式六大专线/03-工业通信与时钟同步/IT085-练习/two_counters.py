from itertools import product

GEN=7
WINDOW=(3,9)


def evaluate(i, emitted, rows, monitor, journal, cut=9):
    found={side for side,e,k,t in rows
           if (e,k)==(GEN,i) and side in ("mirror","sequencer")
           and WINDOW[0]<=t<=min(WINDOW[1],cut)}
    if emitted is None:
        return "UNPROVEN_ATTEMPT"
    if emitted is False:
        return "CONFLICT" if found else "NOT_EMITTED"
    if "mirror" in found:
        if "sequencer" in found:
            return "BOTH"
        return "JOURNAL_GAP" if journal and cut>=WINDOW[1] else "UNPROVEN"
    if not monitor or cut<WINDOW[1]:
        return "UNPROVEN"
    return "CONFLICT" if "sequencer" in found else "WINDOW_PATH_GAP"


def main():
    i=4
    def r(s="mirror",e=7,k=4,t=6):
        return s,e,k,t
    def q(rows=(),emitted=True,m=True,j=True,cut=9):
        return evaluate(i,emitted,rows,m,j,cut)
    cases=[
        (q([r(),r("sequencer")]),"BOTH"),
        (q([r(),r(),r("sequencer")]),"BOTH"),
        (q([r()]),"JOURNAL_GAP"),
        (q([r()],j=False),"UNPROVEN"),
        (q([r()],cut=8),"UNPROVEN"),
        (q(),"WINDOW_PATH_GAP"),
        (q(m=False),"UNPROVEN"),
        (q(cut=8),"UNPROVEN"),
        (q([r("sequencer")]),"CONFLICT"),
        (q([r("sequencer")],m=False),"UNPROVEN"),
        (q([r(t=3)]),"JOURNAL_GAP"),
        (q([r(t=9)]),"JOURNAL_GAP"),
        (q([r(t=2)]),"WINDOW_PATH_GAP"),
        (q([r(t=10)],cut=11),"WINDOW_PATH_GAP"),
        (q([r(e=6),r("sequencer",e=6)]),"WINDOW_PATH_GAP"),
        (q([r(k=3)]),"WINDOW_PATH_GAP"),
        (q(emitted=False),"NOT_EMITTED"),
        (q([r()],emitted=False),"CONFLICT"),
        (q([r()],emitted=None),"UNPROVEN_ATTEMPT"),
        (q([r(),r("sequencer")],m=False,j=False),"BOTH"),
    ]
    for j,(got,want) in enumerate(cases,1):
        if got!=want:
            raise AssertionError((j,got,want))

    grid=0
    for mt,jt,cut,mc,jc,issued in product(range(2,11),range(2,11),range(2,12),
                                          (False,True),(False,True),(None,False,True)):
        allowed=set(range(3,10)) & set(range(cut+1))
        b,s=mt in allowed,jt in allowed
        complete=cut>=9
        table={(True,True):"BOTH",
               (True,False):"JOURNAL_GAP" if jc and complete else "UNPROVEN",
               (False,True):"CONFLICT" if mc and complete else "UNPROVEN",
               (False,False):"WINDOW_PATH_GAP" if mc and complete else "UNPROVEN"}
        want=("UNPROVEN_ATTEMPT" if issued is None else
              ("CONFLICT" if b or s else "NOT_EMITTED") if not issued else table[b,s])
        got=q([r(t=mt),r("sequencer",t=jt)],issued,mc,jc,cut)
        if got!=want:
            raise AssertionError((mt,jt,cut,mc,jc,issued,got,want))
        grid+=1

    pair_counts=[]
    for mset,sset in [({1,2,3,4,5},{1,2,4,5}),
                      ({1,2,4,5},{1,2,4,5})]:
        rows=[r("mirror",k=k) for k in mset]+[r("sequencer",k=k) for k in sset]
        labels={k:evaluate(k,True,rows,True,True) for k in range(1,6)}
        pair_counts.append((len(mset),len(sset),labels[3]))
    if pair_counts!=[(5,4,"JOURNAL_GAP"),(4,4,"WINDOW_PATH_GAP")]:
        raise AssertionError(pair_counts)

    print("SYNTHETIC ONLY: two evidence counts; no devices, clocks, traffic or frames")
    print(f"PASS: {len(cases)} fixed cases; {grid} independent ledger contrasts")
    print("Same sequencer count=4: mirror=5 JOURNAL_GAP / mirror=4 WINDOW_PATH_GAP")


if __name__=="__main__":
    main()
