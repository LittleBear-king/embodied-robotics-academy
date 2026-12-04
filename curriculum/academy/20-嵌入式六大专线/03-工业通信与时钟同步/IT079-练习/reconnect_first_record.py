from itertools import product

KEY=("paper-card",8,3,"revision-B")
OPEN=22
AGE=4
EXPECTED_PROOFS={"identity","active_setup","reference","owner"}


def assess(rows, ready, cut, expected=KEY):
    valid={item for key,item,t,role in ready
           if (key,role)==(expected,"review") and OPEN<=t<=cut
           and item in EXPECTED_PROOFS}
    all_ready=valid==EXPECTED_PROOFS
    output=[]
    commits=set()
    for key,kind,authored,seen,sequence,value in rows:
        if not authored<=seen<=cut:
            status="NOT_VISIBLE_OR_ORDER"
        elif key!=expected:
            status="WRONG_CONTEXT"
        elif kind!="fresh_intent" or authored<OPEN:
            status="HISTORY_ONLY"
        elif cut-authored>AGE:
            status="STALE_AT_DECISION"
        elif not all_ready:
            status="HOLD"
        elif sequence in commits:
            status="DUPLICATE_OR_CONFLICT"
        else:
            commits.add(sequence)
            status="ELIGIBLE_EVIDENCE"
        output.append(status)
    return tuple(output)


def main():
    old=(KEY[0],7,*KEY[2:])
    wrong_owner=(*KEY[:2],2,KEY[3])
    wrong_version=(*KEY[:3],"revision-A")
    proof=[(KEY,p,23,"review") for p in sorted(EXPECTED_PROOFS)]
    def r(k=KEY,kind="fresh_intent",t=23,s=24,seq=0,v=18):
        return k,kind,t,s,seq,v
    def q(rows,ready=proof,cut=26):
        return assess(rows,ready,cut)

    fixed=[
        (q([r()]),("ELIGIBLE_EVIDENCE",)),
        (q([r(old),r()]),("WRONG_CONTEXT","ELIGIBLE_EVIDENCE")),
        (q([r(kind="history"),r()]),("HISTORY_ONLY","ELIGIBLE_EVIDENCE")),
        (q([r(t=21)]),("HISTORY_ONLY",)),
        (q([r(wrong_owner)]),("WRONG_CONTEXT",)),
        (q([r(wrong_version)]),("WRONG_CONTEXT",)),
        (q([r(t=22,s=22)]),("ELIGIBLE_EVIDENCE",)),
        (q([r(t=22,s=22)],cut=27),("STALE_AT_DECISION",)),
        (q([r(t=26,s=26)]),("ELIGIBLE_EVIDENCE",)),
        (q([r(t=25,s=24)]),("NOT_VISIBLE_OR_ORDER",)),
        (q([r(s=27)]),("NOT_VISIBLE_OR_ORDER",)),
        (q([r()],ready=[]),("HOLD",)),
        (q([r()],ready=proof[:-1]),("HOLD",)),
        (q([r()],ready=proof[:-1]+[(old,proof[-1][1],23,"review")]),("HOLD",)),
        (q([r()],ready=proof[:-1]+[(KEY,proof[-1][1],23,"display")]),("HOLD",)),
        (q([r()],ready=proof[:-1]+[(KEY,proof[-1][1],27,"review")]),("HOLD",)),
        (q([r(),r()]),("ELIGIBLE_EVIDENCE","DUPLICATE_OR_CONFLICT")),
        (q([r(),r(v=19)]),("ELIGIBLE_EVIDENCE","DUPLICATE_OR_CONFLICT")),
        (q([r(),r(seq=1)]),("ELIGIBLE_EVIDENCE","ELIGIBLE_EVIDENCE")),
        (q([r(old),r()],ready=[]),("WRONG_CONTEXT","HOLD")),
        (q([r(t=22,s=26)],cut=27),("STALE_AT_DECISION",)),
    ]
    for i,(got,want) in enumerate(fixed,1):
        if got!=want:
            raise AssertionError((i,got,want))
    grid=0
    for key,kind,t,s,cut,ready in product((KEY,old,wrong_owner,wrong_version),
                                       ("history","fresh_intent"),range(20,29),
                                       range(20,29),range(22,30),(False,True)):
        visible_pairs={(x,y) for y in range(20,cut+1) for x in range(20,y+1)}
        eligible_times=set(range(22,cut+1)) & {cut-d for d in range(5)}
        status=("NOT_VISIBLE_OR_ORDER" if (t,s) not in visible_pairs else
                "WRONG_CONTEXT" if key!=KEY else "HISTORY_ONLY" if kind=="history" or t<22 else
                "STALE_AT_DECISION" if t not in eligible_times else
                "ELIGIBLE_EVIDENCE" if ready and cut>=23 else "HOLD")
        got=q([r(key,kind,t,s)],ready=proof if ready else [],cut=cut)
        if got!=(status,):
            raise AssertionError((key,kind,t,s,cut,ready,got,status))
        grid+=1
    print("SYNTHETIC ONLY: first-record audit; no devices, network, clocks, or frames")
    print(f"PASS: {len(fixed)} fixed cases; {grid} independent recovery contrasts")


if __name__=="__main__":
    main()
