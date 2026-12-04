"""LV093 toy evidence ledger. It does not call a filesystem or a storage API."""
import hashlib
import itertools
import json
import sys

RECORDS = (b"F0:AB\n",b"G1:--\n",b"F2:QR\n",b"E3:OK\n")
DATA = b"".join(RECORDS)
SCOPE, GEN, OLD = "streamforge-store",5,4
ATTEMPT, ASSET, PARENT = "w-5-a","candidate-5","parent-lab"
VISIBLE = "published-slot"
TARGET = {"accept":"input-plan","write":ASSET,"verify":ASSET,
          "file_sync":ASSET,"publish":VISIBLE,"dir_sync":PARENT}
ERRORS = {"write":{"ENOSPC","EIO"},"file_sync":{"EIO","ENOSPC"},
          "publish":{"EACCES","EIO"},"dir_sync":{"EIO","ENOSPC"}}
NEGATIVES = """bad_sequence wrong_scope wrong_generation wrong_attempt wrong_artifact
wrong_parent wrong_role wrong_stage duplicate_stage invalid_return malformed_error
zero_request byte_overflow wrong_offset range_overflow fake_full early_sync early_publish
early_dirsync extra_after_failure duplicate_publish wrong_verify_shape wrong_sync_target
wrong_publish_edge wrong_seal""".split()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def event(kind, **fields):
    return {"seq":None,"scope":SCOPE,"gen":GEN,"attempt":ATTEMPT,"asset":ASSET,
            "parent":PARENT,"kind":kind,"role":"writer","target":TARGET[kind],"status":"ok",
            "error":None,"count":None,"req":None,"offset":None,"digest":None,"edge":None}|fields


def number(rows):
    return [r|{"seq":i} for i,r in enumerate(rows)]


def prepare(lengths=(24,)):
    rows=[event("accept",digest=sha(DATA))]
    pos=0
    for n in lengths:
        rows.append(event("write",offset=pos,req=len(DATA)-pos,count=n))
        pos+=n
    return rows


def verified_prefix(lengths=(24,)):
    return prepare(lengths)+[event("verify",digest=sha(DATA))]


def steps(lengths=(24,)):
    return verified_prefix(lengths)+[event("file_sync"),event("publish",edge=(OLD,GEN)),event("dir_sync")]


def require_digest(d):
    need(type(d) is str and len(d)==64 and all(c in "0123456789abcdef" for c in d),"wrong_verify_shape")


def check_header(r, seq):
    need(type(r["seq"]) is int and r["seq"]==seq,"bad_sequence")
    need(r["scope"]==SCOPE,"wrong_scope")
    need(type(r["gen"]) is int and r["gen"]==GEN,"wrong_generation")
    need(r["attempt"]==ATTEMPT,"wrong_attempt")
    need(r["asset"]==ASSET,"wrong_artifact")
    need(r["parent"]==PARENT,"wrong_parent")
    need(r["role"]=="writer","wrong_role")
    kind=r["kind"]
    need(kind in TARGET,"wrong_stage")
    need(r["target"]==TARGET[kind],"wrong_sync_target")
    need(r["status"] in ("ok","error"),"invalid_return")
    if r["status"]=="error":
        need(r["error"] in ERRORS.get(kind,()) and r["count"] is None,"malformed_error")
    else:
        need(r["error"] is None,"malformed_error")
    if kind!="write":
        need(all(r[k] is None for k in ("req","offset","count")),"invalid_return")
    if kind!="publish":
        need(r["edge"] is None,"wrong_publish_edge")
    if kind not in ("verify","accept"):
        need(r["digest"] is None,"wrong_verify_shape")
    return kind


def lines_in_prefix(data):
    n,pos=0,0
    for line in RECORDS:
        if len(data)-pos < len(line):
            break
        need(data[pos:pos+len(line)]==line,"internal data")
        n+=1
        pos+=len(line)
    return n,len(data)-pos


def evaluate(rows):
    payload=bytearray()
    seen=set()
    writes=[]
    failure=None
    verified=False
    sync=False
    visible=OLD
    durable=False
    verify_digest=None
    for seq,r in enumerate(rows):
        k=check_header(r,seq)
        need(failure is None,"extra_after_failure")
        need("accept" in seen or k=="accept","wrong_stage")
        if k=="publish":
            need(k not in seen,"duplicate_publish")
        elif k!="write":
            need(k not in seen,"duplicate_stage")
        seen.add(k)
        if k=="accept":
            need(r["digest"]==sha(DATA),"wrong_seal")
        elif k=="write":
            need("verify" not in seen,"wrong_stage")
            need(type(r["offset"]) is int and r["offset"]==len(payload),"wrong_offset")
            need(type(r["req"]) is int and r["req"]>0,"zero_request")
            need(r["req"]<=len(DATA)-len(payload),"range_overflow")
            count=r["count"]
            if r["status"]=="ok":
                need(type(count) is int and count>=0,"invalid_return")
                need(count<=r["req"],"byte_overflow")
                if count:
                    payload.extend(DATA[len(payload):len(payload)+count])
                else:
                    failure=[k,"NO_PROGRESS"]
            else:
                failure=[k,r["error"]]
            writes.append([r["offset"],r["req"],count])
        elif k=="verify":
            need(len(payload)==len(DATA),"fake_full")
            require_digest(r["digest"])
            verify_digest=r["digest"]
            if verify_digest!=sha(DATA):
                failure=[k,"CONTENT_MISMATCH"]
            else:
                verified=True
        else:
            if k=="file_sync":
                need(verified,"early_sync")
            elif k=="publish":
                need(sync,"early_publish")
                need(r["edge"]==(OLD,GEN),"wrong_publish_edge")
            else:
                need(visible==GEN,"early_dirsync")
            if r["status"]=="error":
                failure=[k,r["error"]]
            elif k=="file_sync":
                sync=True
            elif k=="publish":
                visible=GEN
            else:
                durable=True
    need("accept" in seen,"wrong_stage")
    count,tail=lines_in_prefix(payload)
    return {"byte_frontier":len(payload),"complete_lines":count,"tail_bytes":tail,"verified":verified,
            "file_sync":sync,"visible":visible,"durability_proved":durable,
            "decision":"PASS" if durable else "FAIL" if failure else "UNKNOWN","failure":failure,
            "writes":writes,"observed_prefix_sha256":sha(payload),"verify_sha256":verify_digest}


def scenarios():
    full=steps()
    write8=prepare((8,))
    file=verified_prefix()+[event("file_sync")]
    pub=file+[event("publish",edge=(OLD,GEN))]
    cases={
        "full":(full,False),
        "short_retry":(steps((7,5,12)),False),
        "space_after_prefix":(write8+[event("write",offset=8,req=16,status="error",error="ENOSPC")],False),
        "zero_result":(write8+[event("write",offset=8,req=16,count=0)],False),
        "content_mismatch":(prepare()+[event("verify",digest=sha(b"F0:AX\n"+DATA[6:]))],False),
        "file_sync_error":(verified_prefix()+[event("file_sync",status="error",error="EIO")],False),
        "publish_error":(file+[event("publish",edge=(OLD,GEN),status="error",error="EACCES")],False),
        "dir_sync_error":(pub+[event("dir_sync",status="error",error="EIO")],False),
        "missing_dir_receipt":(full,True),
        "analysis_only":(prepare(()),False),
    }
    returns={}
    analysis=[int(row[1:2].decode()) for row in RECORDS]
    for name,(truth,omit) in cases.items():
        proof=number(truth[:-1] if omit else truth)
        returns[name]=evaluate(proof)|{"analysis":analysis,
                                      "fixture_sync_happened":any(r["kind"]=="dir_sync" and r["status"]=="ok" for r in truth)}
    return returns


def grids():
    na,nb,nc=0,0,0
    for j,k in itertools.combinations(range(1,len(DATA)),2):
        three=(j,k-j,len(DATA)-k)
        note=evaluate(number(steps(three)))
        need(note["durability_proved"] and note["observed_prefix_sha256"]==sha(DATA),"partition")
        na+=1
    for n in range(len(DATA)+1):
        note=evaluate(number(prepare((n,) if n else ())))
        # Split only the prefix actually available; linefeed terminates each fixture record.
        cut=DATA[:n].rfind(b"\n")+1
        know=(DATA[:n].count(b"\n"),n-cut)
        need((note["complete_lines"],note["tail_bytes"])==know,"frontier")
        nb+=1
    success=steps()
    expected={"accept":(0,False,False,4,False),"write":(24,False,False,4,False),
              "verify":(24,True,False,4,False),"file_sync":(24,True,True,4,False),
              "publish":(24,True,True,5,False),"dir_sync":(24,True,True,5,True)}
    for i in range(1,len(success)+1):
        note=evaluate(number(success[:i]))
        fields=("byte_frontier","verified","file_sync","visible","durability_proved")
        need(tuple(note[x] for x in fields)==expected[success[i-1]["kind"]],"stage prefix")
        nc+=1
    return {"write_partitions":na,"frontiers":nb,"stage_prefixes":nc}


def evidence():
    return {"schema":"lv093.storage.v1","scope":[SCOPE,GEN,ATTEMPT,ASSET,PARENT],
            "expected_sha256":sha(DATA),"cases":scenarios(),"grids":grids()}


def reject(name):
    full=steps()
    edits={"wrong_scope":(0,"scope","alien"),"wrong_generation":(0,"gen",4),
           "wrong_attempt":(0,"attempt","other"),"wrong_artifact":(0,"asset","different"),
           "wrong_parent":(0,"parent","unbound"),"wrong_role":(0,"role","analysis"),
           "wrong_stage":(0,"kind","append-guessed"),"invalid_return":(1,"status","done"),
           "zero_request":(1,"req",0),"byte_overflow":(1,"count",25),"wrong_offset":(1,"offset",1),
           "range_overflow":(1,"req",25),"wrong_verify_shape":(2,"digest","not-hex"),
           "wrong_sync_target":(5,"target",ASSET),"wrong_publish_edge":(4,"edge",(3,5)),
           "wrong_seal":(0,"digest","0"*64)}
    if name in edits:
        i,k,value=edits[name]
        full[i][k]=value
    elif name=="duplicate_stage":
        full.insert(3,full[2].copy())
    elif name=="malformed_error":
        full[1].update(status="error",error="ENOSPC",count=4)
    elif name=="fake_full":
        full[1]["count"]=8
    elif name=="early_sync":
        full.pop(2)
    elif name=="early_publish":
        full.pop(3)
    elif name=="early_dirsync":
        full.pop(4)
    elif name=="extra_after_failure":
        full[1]["count"]=0
    elif name=="duplicate_publish":
        full.insert(5,full[4].copy())
    rows=number(full)
    if name=="bad_sequence":
        rows[1]["seq"]=0
    try:
        evaluate(rows)
    except ValueError as exc:
        if str(exc)==name:
            print("REJECT "+name)
            return 231+NEGATIVES.index(name)
        raise
    raise RuntimeError("negative accepted "+name)


if __name__=="__main__":
    args=sys.argv[1:]
    if args==["--evidence"]:
        print(json.dumps(evidence(),sort_keys=True,separators=(",",":")))
    elif len(args)==2 and args[0]=="--reject" and args[1] in NEGATIVES:
        raise SystemExit(reject(args[1]))
    else:
        raise SystemExit("usage: --evidence | --reject NAME")
