"""Only assesses fabricated records; never invokes Buildroot."""
import json
from pathlib import Path
FIXTURE = Path(__file__).with_name("cases.json")
GRAPH={"image":("diag","packer"),"diag":("runtime","userspace"),
       "userspace":("runtime",),"runtime":("toolchain",),"packer":("hosttools",),
       "toolchain":(),"hosttools":()}
REQUIRED={"diag","runtime","userspace"}
FORBIDDEN={"old-tool","toolchain","packer","hosttools"}

def closure(roots):
    seen=set()
    queue=list(roots)
    while queue:
        item=queue.pop()
        if item not in seen:
            seen.add(item)
            queue.extend(GRAPH[item])
    return seen

def grade(xs):
    return "reject" if False in xs else "unknown" if None in xs else "pass"

def inspect(card):
    s,i,r,a,b=(card[k] for k in ("source","input","run","artifact","readback"))
    gates=dict(source=None if s is None else (s["origin"],s["digest"])==("A",i["source"]),
       closure=None if r is None else closure(("image",)).issubset(r["nodes"]),
       input_match=None if r is None else r["input"]==i,
       artifact=None if a is None or r is None else (a["run"],a["format"])==(r["id"],"root-A"),
       readback=None if b is None or a is None else b["digest"]==a["digest"],
       contents=None if b is None else REQUIRED.issubset(b["names"]) and not FORBIDDEN.intersection(b["names"]))
    return dict(status=grade(list(gates.values())),gates=gates,boot="not_tested")

def variants():
    b=json.loads(FIXTURE.read_text())
    return dict(base=b,wrong_source=b|{"source":b["source"]|{"digest":"bad"},"readback":None},
        overlay=b|{"input":b["input"]|{"overlay":"o-B"}},
        old_run=b|{"artifact":b["artifact"]|{"run":"run-1"}},
        wrong_digest=b|{"readback":b["readback"]|{"digest":"wrong"}},
        no_readback=b|{"readback":None},
        missing_lib=b|{"readback":b["readback"]|{"names":["diag","userspace"]}},
        residue=b|{"readback":b["readback"]|{"names":b["readback"]["names"]+["old-tool"]}},
        staging=b|{"readback":None,"staging":b["readback"]})

if __name__=="__main__":
    print(json.dumps({k:inspect(v) for k,v in variants().items()},sort_keys=True))
