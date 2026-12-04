"""A deliberately small synthetic proc-stat parser and identity evidence exercise."""
import itertools
import json
import sys
from dataclasses import dataclass, replace

VIEW=("toy-host","boot-9","observer-view-5","thread-group-leader","paper-clock")
PID=42
ALLOWED_STATES=frozenset("RSDZTtXxKWPI")

class Reject(ValueError):
    pass

@dataclass(frozen=True)
class Sample:
    scope:tuple
    begin:int
    end:int
    named_pid:int
    before:str|None
    after:str|None
    witness_left:str|None
    witness_body:str|None
    witness_right:str|None
    value:int|None

def need(ok,why):
    if not ok:
        raise Reject(why)

def uint(x):
    return bool(x) and x.isascii() and x.isdecimal()

def parse(raw):
    h,sep,t=raw.partition(" (")
    need(sep==" (" and uint(h) and int(h)>0,"stat-head")
    comm,close,tail=t.rpartition(") ")
    need(close==") ","stat-delimiter")
    cols=tail.split()
    need(len(cols)>=20,"stat-fields")
    need(len(cols[0])==1 and cols[0] in ALLOWED_STATES,"stat-state")
    need(uint(cols[11]) and uint(cols[12]) and uint(cols[19]),"stat-numeric-fields")
    return {"pid":int(h),"comm":comm,"state":cols[0],
            "utime":int(cols[11]),"stime":int(cols[12]),"starttime":int(cols[19])}

def stat(pid,start,u,s,comm="decode worker ) pool",phase="S"):
    rest=["0"]*20
    rest[0],rest[11],rest[12],rest[19]=phase,str(u),str(s),str(start)
    return f"{pid} ({comm}) "+" ".join(rest)+"\n"

A=Sample(VIEW,2,5,PID,stat(PID,100,10,4),stat(PID,100,16,5),
         "ref-alpha","ref-alpha","ref-alpha",20)
B=Sample(VIEW,7,10,PID,stat(PID,100,20,6),stat(PID,100,25,8,"decoder beta"),
         "ref-alpha","ref-alpha","ref-alpha",31)

def admit(q):
    need(type(q.scope) is tuple and len(q.scope)==5 and all(type(x) is str and x for x in q.scope),
         "scope-format")
    need(type(q.begin) is int and type(q.end) is int and 0<=q.begin<=q.end,"read-window")
    need(type(q.named_pid) is int and q.named_pid>0,"pid-target")
    refs=(q.witness_left,q.witness_body,q.witness_right)
    need(all(x is None or (type(x) is str and x) for x in refs),"witness-format")
    need(q.value is None or (type(q.value) is int and q.value>=0),"body-format")
    if q.before is None or q.after is None or q.value is None:
        return {"state":"missing-read","start":None}
    a,b=map(parse,(q.before,q.after))
    need(a["pid"]==b["pid"]==q.named_pid,"named-path-pid")
    if a["starttime"]!=b["starttime"]:
        return {"state":"numeric-pid-replaced-during-read","start":None}
    if None in refs:
        return {"state":"identity-witness-unproved","start":a["starttime"]}
    if len(set(refs))!=1:
        return {"state":"witness-mismatch-during-read","start":a["starttime"]}
    lo,hi=(p["utime"]+p["stime"] for p in (a,b))
    need(lo<=q.value<=hi and b["utime"]>=a["utime"] and b["stime"]>=a["stime"],
         "body-counter-contradiction")
    return {"state":"admitted","start":a["starttime"],"ref":refs[0],"value":q.value,
            "names":[a["comm"],b["comm"]],"guards_total":[lo,hi]}

def difference(a,b):
    x,y=admit(a),admit(b)
    why=None
    if (a.scope,a.named_pid)!=(b.scope,b.named_pid):
        why="view-or-pid-mismatch"
    elif a.end>=b.begin:
        why="read-order-unproved"
    elif x["state"]!="admitted" or y["state"]!="admitted":
        why="sample-unproved"
    elif (x["start"],x["ref"])!=(y["start"],y["ref"]):
        why="different-task-evidence"
    elif y["value"]<x["value"]:
        why="counter-regressed"
    return {"left":x,"right":y,"reason":why,
            "delta":None if why else y["value"]-x["value"]}

def capture(**kw):
    return replace(B,**kw)

def scenarios():
    r="ref-fresh"
    return {
        "same_task_renamed":difference(A,B),
        "reused_numeric_pid":difference(A,capture(before=stat(PID,101,2,0),
            after=stat(PID,101,4,2),value=4,witness_left=r,witness_body=r,witness_right=r)),
        "same_start_tick_collides":difference(A,capture(witness_left=r,witness_body=r,witness_right=r)),
        "different_ns_view":difference(A,capture(scope=VIEW[:2]+("observer-view-6",)+VIEW[3:])),
        "different_boot":difference(A,capture(scope=VIEW[:1]+("boot-10",)+VIEW[2:])),
        "replacement_during_read":difference(A,capture(after=stat(PID,101,25,8))),
        "midpoint_wrong_object":difference(A,capture(witness_body=r)),
        "missing_after":difference(A,capture(after=None)),
        "only_textual_identity":difference(A,capture(witness_body=None)),
        "overlapping_read_brackets":difference(A,capture(begin=4)),
        "counter_regression_same_identity":difference(A,capture(before=stat(PID,100,5,2),
            after=stat(PID,100,8,4),value=9)),
    }

def grids():
    names=("a","left ( right","two ) parts","line\nnew","tabs\t) )",
           "复用 ) 测试",")",") R 0 )\n", " leading", "ending ")
    n=0
    for c,a,u,s,phase in itertools.product(names,range(4),range(4),range(3),("R","S","Z")):
        p=parse(stat(PID,a,u,s,c,phase))
        need((p["comm"],p["starttime"],p["utime"],p["stime"],p["state"])==(c,a,u,s,phase),
             "fixture-roundtrip")
        n+=1
    return n

def report():
    out=scenarios()
    need(out["same_task_renamed"]["delta"]==11,"matched")
    need(all(x["delta"] is None for k,x in out.items() if k!="same_task_renamed"),"incorrect-merge")
    need(out["same_start_tick_collides"]["reason"]=="different-task-evidence","pid-collision")
    tests=(
        ("stat-head",lambda:parse("x (task) S 0")),
        ("stat-delimiter",lambda:parse("42 (task S 0")),
        ("stat-fields",lambda:parse("42 (task) S 0")),
        ("stat-state",lambda:parse(stat(PID,100,10,4,phase="0"))),
        ("stat-numeric-fields",lambda:parse(stat(PID,-3,10,4))),
        ("stat-numeric-fields",lambda:parse(stat(PID,100,10,"?"))),
        ("scope-format",lambda:admit(capture(scope=()))),
        ("read-window",lambda:admit(capture(begin=20))),
        ("pid-target",lambda:admit(capture(named_pid=True))),
        ("witness-format",lambda:admit(capture(witness_body=1))),
        ("body-format",lambda:admit(capture(value=True))),
        ("named-path-pid",lambda:admit(capture(after=stat(43,100,25,8)))),
        ("body-counter-contradiction",lambda:admit(capture(value=99))),
        ("body-counter-contradiction",lambda:admit(capture(before=stat(PID,100,26,0)))),
    )
    failures=[]
    for name,f in tests:
        try:
            f()
        except Reject as err:
            need(str(err)==name,"wrong-rejection")
            failures.append(name)
        else:
            raise Reject("negative-accepted")
    return {"schema":"lo011.process-identity.v1","scenarios":out,
            "parser_roundtrips":grids(),"negative_cases":failures}

if __name__=="__main__":
    if sys.argv[1:]!=["--report"]:
        raise SystemExit("usage: process_identity.py --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
