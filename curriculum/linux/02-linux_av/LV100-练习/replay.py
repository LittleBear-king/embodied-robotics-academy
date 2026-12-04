"""LV100 offline-only educational replay of adjacent frozen synthetic JSON."""
import hashlib
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

NAMES=("plan.json","observations.json","expected.json")
BOOK={'plan.json': (570, '79c57be0c3773966c5ae4384b7f6931b060783efc0698dcd2a84398ae463e735'), 'observations.json': (3533, '5730a92bd3309148810a7ea02da6f0d948e714fbe57ca36653299f24db6f24ed'), 'expected.json': (423, '03b0878c077c8cecb8c4f9510d630db3f8dc62d91f9649cb9dbff53864c8a309')}
KEYS=("timely","late","discarded","missing","ambiguous")
ATTEMPTS=("historical","recovered")
FIELDS={"attempt","bundle","epoch","slot","fixture","clock","endpoint","source","event","lo","hi","token"}

class Reject(ValueError):
    pass

def check(c,why):
    if not c:
        raise Reject(why)

def no_duplicate(pairs):
    d={}
    for k,v in pairs:
        check(k not in d,"duplicate-json-key")
        d[k]=v
    return d

def decode(data):
    return json.loads(data,object_pairs_hook=no_duplicate)

def read_lock(contents):
    check(set(contents)==set(NAMES),"file-set")
    out={}
    for n in NAMES:
        b=contents[n]
        check((len(b),hashlib.sha256(b).hexdigest())==BOOK[n],"locked-byte:"+n)
        out[n]=decode(b)
    return tuple(out[n] for n in NAMES)

def interval_label(lo,hi,deadline):
    return "timely" if hi<=deadline else "late" if lo>deadline else "ambiguous"

def review(plan,rows):
    check(plan["schema"]=="lv100.bundle.v1","schema")
    check(type(plan["deadline"]) is int and plan["deadline"]==14,"deadline")
    check(plan["comparison"]=="same-fixture-new-attempt","comparison")
    check(type(plan["expected"]) is int and plan["expected"]==6,"denominator")
    check(plan["source"]==[0,1,2,30,31,32],"opportunities")
    check(plan["scope"]=={"logic":"required","panel":"not-run","audio":"no-evidence",
                          "physical_sync":"not-run"},"scope")
    check(plan["endpoint"]=="receiver-adopted" and plan["clock"]=="virtual-q" and
          plan["media"]=="toy-burst-detail","measurand")
    check(plan["attempts"]=={"historical":{"bundle":"toy-old-failed","epoch":7},
                             "recovered":{"bundle":"toy-restore-locked","epoch":8}},"attempt-contract")
    grouped={a:dict.fromkeys(KEYS,0) for a in ATTEMPTS}
    seen,tokens,details=set(),set(),{}
    for row in rows:
        check(set(row)==FIELDS,"row-fields")
        a,i=row["attempt"],row["slot"]
        check(a in ATTEMPTS,"attempt")
        check(type(i) is int and 0<=i<plan["expected"],"slot")
        check((a,i) not in seen,"duplicate-slot")
        seen.add((a,i))
        check(row["bundle"]==plan["attempts"][a]["bundle"] and
              type(row["epoch"]) is int and row["epoch"]==plan["attempts"][a]["epoch"],
              "attempt-binding")
        check((row["fixture"],row["clock"],row["endpoint"])==
              (plan["media"],plan["clock"],plan["endpoint"]),"measurement-binding")
        s,l,h=row["source"],row["lo"],row["hi"]
        check(type(s) is int and s==plan["source"][i],"source")
        k,t=row["event"],row["token"]
        check(k in ("adopt","discard","missing"),"event")
        if k=="missing":
            check((t,l,h)==(None,None,None),"missing-payload")
            label,age="missing",None
        else:
            check(type(t) is str and t and t not in tokens,"token")
            tokens.add(t)
            check(type(l) is int and type(h) is int and s<=l<=h,"bounds")
            if k=="discard":
                label,age="discarded",None
            else:
                age=[l-s,h-s]
                label=interval_label(*age,plan["deadline"])
        grouped[a][label]+=1
        details[f"{a}:{i}"]={"label":label,"age":age,"source":s,"token":t}
    check(seen==set(itertools.product(ATTEMPTS,range(plan["expected"]))),"coverage")
    h=grouped["historical"]
    r=grouped["recovered"]
    decision="OFFLINE-LOGIC-ONLY" if h["late"]+h["discarded"]>0 and r["timely"]==6 else "HOLD"
    return {"claims":{"classifications":grouped,"decision":decision,
                       "allowed":["offline-logic"] if decision=="OFFLINE-LOGIC-ONLY" else [],
                       "unknown":sorted(k for k,v in plan["scope"].items() if v in ("not-run","no-evidence"))},
            "details":details,"static_scope":plan["scope"]}

def checked_report(plan,rows,expected):
    v=review(plan,rows)
    check(v["claims"]==expected,"expected-claims-mismatch")
    return v

def read_bytes():
    return {n:(Path(__file__).resolve().parent/n).read_bytes() for n in NAMES}

def self_check(contents,plan,rows,expect):
    mutations=[]
    def edit_pair(source,index,k,v):
        return source[:index]+[source[index]|{k:v}]+source[index+1:]
    mutations += [("file-set",lambda:read_lock({k:v for k,v in contents.items() if k!="plan.json"})),
                  ("duplicate-json-key",lambda:decode(b'{"a":1,"a":2}'))]
    for n in NAMES:
        mutations.append(("locked-byte:"+n,lambda n=n:read_lock(contents|{n:contents[n]+b" "})))
    for k,v,e in (("schema","v2","schema"),("deadline",15,"deadline"),("comparison","loose","comparison"),
                  ("expected",7,"denominator"),("scope",{"logic":"required"},"scope"),
                  ("source",[0,1,2,3,4,5],"opportunities"),("endpoint","decoded","measurand"),
                  ("attempts",{},"attempt-contract")):
        mutations.append((e,lambda k=k,v=v:review(plan|{k:v},rows)))
    for index,k,v,e in ((0,"extra",1,"row-fields"),(0,"attempt","other","attempt"),(0,"slot",True,"slot"),
                       (0,"bundle","pretend","attempt-binding"),(6,"epoch",7,"attempt-binding"),
                       (0,"clock","wall","measurement-binding"),(1,"fixture","other","measurement-binding"),
                       (0,"source",1,"source"),(0,"event","timeout","event"),(3,"lo",0,"missing-payload"),
                       (1,"token","historical:0","token"),(0,"hi",11,"bounds")):
        mutations.append((e,lambda index=index,k=k,v=v:review(plan,edit_pair(rows,index,k,v))))
    mutations += [("duplicate-slot",lambda:review(plan,rows+[rows[0]])),
                  ("coverage",lambda:review(plan,rows[:-1])),
                  ("expected-claims-mismatch",lambda:checked_report(plan,rows,expect|{"decision":"HARDWARE"}))]
    codes=[]
    for expect_reason,action in mutations:
        try:
            action()
        except Reject as exc:
            check(str(exc)==expect_reason,"unexpected-negative")
            codes.append(expect_reason)
        else:
            raise Reject("negative-passed")
    check(review(plan,list(reversed(rows)))==review(plan,rows),"row-order")
    changed=rows[:9]+[rows[9]|{"event":"missing","token":None,"lo":None,"hi":None}]+rows[10:]
    check(review(plan,changed)["claims"]["decision"]=="HOLD","missing-recovery-incorrectly-pass")
    clean_historical=[r|{"event":"adopt","lo":r["source"]+10,"hi":r["source"]+10,
                          "token":f'historic-clean-{r["slot"]}'} if r["attempt"]=="historical" else r for r in rows]
    check(review(plan,clean_historical)["claims"]["decision"]=="HOLD","missing-negative-control")
    interval_checks=0
    for lo,hi,threshold in itertools.product(range(21),range(21),range(12,16)):
        if lo>hi:
            continue
        k=Counter(x<=threshold for x in range(lo,hi+1))
        independent="ambiguous" if len(k)==2 else "timely" if True in k else "late"
        check(independent==interval_label(lo,hi,threshold),"interval-grid")
        interval_checks+=1
    return {"mutations":codes,"interval_comparisons":interval_checks,"row_order_stable":True,
            "missing_recovery_holds":True,"missing_negative_control_holds":True}

def main():
    b=read_bytes()
    p,r,e=read_lock(b)
    out=checked_report(p,r,e)
    return {"schema":"lv100.clean-room.v1","frozen":BOOK,"replay":out,"checks":self_check(b,p,r,e)}

if __name__=="__main__":
    if sys.argv[1:]!=["--report"]:
        raise SystemExit("usage: replay.py --report")
    print(json.dumps(main(),sort_keys=True,separators=(",",":")))
