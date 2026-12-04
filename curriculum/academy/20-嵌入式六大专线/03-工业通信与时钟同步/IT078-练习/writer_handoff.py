from itertools import product

PANEL, GATE, AUDIT = "panel", "commit_evidence", "handoff_evidence"


def review(rows):
    owner, epoch = "A", 7
    readonly, accounted = False, False
    result = []
    for kind, source, who, gen in rows:
        if kind == "request_ro" and source == PANEL:
            status = "REQUEST_ONLY"
        elif kind == "fence" and (source, who, gen) == (GATE, "A", 7) and owner == "A":
            owner, readonly = None, True
            status = "RO_EVIDENCE"
        elif kind == "drain" and (source, who, gen) == (AUDIT, "A", 7) and readonly:
            accounted = True
            status = "OLD_OUTCOMES_ACCOUNTED"
        elif kind == "grant" and (source, who, gen) == (GATE, "B", 8) and readonly and accounted:
            owner, epoch, readonly = "B", 8, False
            status = "NEW_OWNER_EVIDENCE"
        elif kind == "write" and source == GATE:
            status = "ELIGIBLE_RECORD" if (who, gen) == (owner,epoch) else "REJECT_RECORD"
        elif kind == "read" and source == AUDIT:
            status = "READ_OBSERVATION_ONLY"
        else:
            status = "NO_HANDOFF_PROOF"
        result.append((status, owner, epoch))
    return result


def main():
    f=("fence",GATE,"A",7)
    d=("drain",AUDIT,"A",7)
    g=("grant",GATE,"B",8)
    oa=("write",GATE,"A",7)
    nb=("write",GATE,"B",8)
    rr=("read",AUDIT,"viewer",7)
    rq=("request_ro",PANEL,"A",7)
    fake=("fence",PANEL,"A",7)
    cases = [
        ([oa],["ELIGIBLE_RECORD"]),
        ([rq,oa],["REQUEST_ONLY","ELIGIBLE_RECORD"]),
        ([fake,oa],["NO_HANDOFF_PROOF","ELIGIBLE_RECORD"]),
        ([f,oa,nb],["RO_EVIDENCE","REJECT_RECORD","REJECT_RECORD"]),
        ([f,rr],["RO_EVIDENCE","READ_OBSERVATION_ONLY"]),
        ([g,oa],["NO_HANDOFF_PROOF","ELIGIBLE_RECORD"]),
        ([f,g,nb],["RO_EVIDENCE","NO_HANDOFF_PROOF","REJECT_RECORD"]),
        ([d,f,g],["NO_HANDOFF_PROOF","RO_EVIDENCE","NO_HANDOFF_PROOF"]),
        ([f,d,g,oa,nb],["RO_EVIDENCE","OLD_OUTCOMES_ACCOUNTED","NEW_OWNER_EVIDENCE","REJECT_RECORD","ELIGIBLE_RECORD"]),
        ([f,d,g,("write",GATE,"B",7)],["RO_EVIDENCE","OLD_OUTCOMES_ACCOUNTED","NEW_OWNER_EVIDENCE","REJECT_RECORD"]),
        ([f,d,g,("write",GATE,"A",8)],["RO_EVIDENCE","OLD_OUTCOMES_ACCOUNTED","NEW_OWNER_EVIDENCE","REJECT_RECORD"]),
        ([f,("drain",AUDIT,"A",6),g],["RO_EVIDENCE","NO_HANDOFF_PROOF","NO_HANDOFF_PROOF"]),
        ([f,d,("grant",GATE,"B",7)],["RO_EVIDENCE","OLD_OUTCOMES_ACCOUNTED","NO_HANDOFF_PROOF"]),
        ([f,d,g,f,nb],["RO_EVIDENCE","OLD_OUTCOMES_ACCOUNTED","NEW_OWNER_EVIDENCE","NO_HANDOFF_PROOF","ELIGIBLE_RECORD"]),
        ([f,g,d,g,nb],["RO_EVIDENCE","NO_HANDOFF_PROOF","OLD_OUTCOMES_ACCOUNTED","NEW_OWNER_EVIDENCE","ELIGIBLE_RECORD"]),
    ]
    for i,(rows,want) in enumerate(cases,1):
        got=[line[0] for line in review(rows)]
        if got!=want:
            raise AssertionError((i,got,want))
    grid=0
    for n in range(7):
        for seq in product((f,d,g,oa,nb,rq,rr),repeat=n):
            got=review(seq)
            for end,(tag,owner,epoch) in enumerate(got,1):
                prefix=seq[:end]
                fence_at=next((i for i,r in enumerate(prefix) if r==f),None)
                granted=any(x==f and y==d and z==g
                            for i,x in enumerate(prefix)
                            for j,y in enumerate(prefix[i+1:],i+1)
                            for z in prefix[j+1:])
                mask=("B",8) if granted else (None,7) if fence_at is not None else ("A",7)
                if (owner,epoch)!=mask:
                    raise AssertionError((prefix,mask,owner,epoch))
                if prefix[-1] in (oa,nb):
                    who,gen=prefix[-1][2:]
                    if (tag=="ELIGIBLE_RECORD")!=((who,gen)==mask):
                        raise AssertionError((prefix,tag,mask))
            grid+=1
    print("SYNTHETIC ONLY: fictional writer evidence; no network, devices or clocks")
    print(f"PASS: {len(cases)} fixed cases; {grid} independent prefix histories")


if __name__ == "__main__":
    main()
