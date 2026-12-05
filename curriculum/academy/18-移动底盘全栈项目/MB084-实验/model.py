from pathlib import Path
import json


def merge(ranges):
    out=[]
    for a,b in sorted(ranges):
        if out and a<=out[-1][1]:
            out[-1]=(out[-1][0],max(out[-1][1],b))
        else:
            out.append((a,b))
    return out


def evaluate(case):
    rows=case["rows"]
    if len(rows)<2:
        raise ValueError("expected classroom endpoints")
    first,last=rows[0][-1],rows[-1][-1]
    epoch=rows[0][-2]
    a=[]
    for k,l,r in case["manual"]:
        if type(l) is not int or type(r) is not int or k!=epoch or not first<=l<r<=last:
            raise ValueError("invalid classroom manual interval")
        a.append((l,r))
    a=merge(a)
    table={key:{"manual":0,"unmarked":0} for key in ("pause","net advance","unknown")}
    segments=[]
    used=set()
    eras={"source":set(),"simulation":set()}
    prev=None
    for row in rows:
        identity,re,r,se,s,we,w=row
        if identity in used or we!=epoch or any(type(i) is not int for i in (r,s,w)):
            raise ValueError("invalid classroom observation")
        used.add(identity)
        if prev is None:
            eras["source"].add(re)
            eras["simulation"].add(se)
        if prev is not None:
            old,ore,orr,ose,oss,_,ow=prev
            if w<ow:
                raise ValueError("nonmonotone classroom observation")
            diffs=[]
            for domain,new_e,old_e,new_t,old_t in (
                ("source",re,ore,r,orr),("simulation",se,ose,s,oss)
            ):
                if new_e!=old_e:
                    if new_e in eras[domain]:
                        raise ValueError("reopened classroom epoch")
                    eras[domain].add(new_e)
                    diffs.append(None)
                elif new_t<old_t:
                    raise ValueError("nonmonotone classroom domain")
                else:
                    diffs.append(new_t-old_t)
            dr,ds=diffs
            mode="unknown" if ds is None else "pause" if ds==0 else "net advance"
            marked=sum(max(0,min(w,r)-max(ow,l)) for l,r in a)
            table[mode]["manual"]+=marked
            table[mode]["unmarked"]+=w-ow-marked
            segments.append(dict(left=old,right=identity,source_delta=dr,sim_delta=ds,
                                 observe_delta=w-ow,category=mode))
        prev=row
    return dict(buckets=table,observe_span=last-first,manual_total=sum(r-l for l,r in a),
                segments=segments)


if __name__=="__main__":
    cases=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps({c["id"]:evaluate(c) for c in cases},sort_keys=True))
