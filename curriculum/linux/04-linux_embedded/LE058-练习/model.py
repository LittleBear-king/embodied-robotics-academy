"""Educational synthetic SDK/rootfs cross-check. Does not query devices."""
import json
from pathlib import Path
FIXTURE=Path(__file__).with_name("cases.json")

def coverage(need,known,full):
    return True if set(need)<=set(known) else False if full else None

def merge(g):
    return "reject" if False in g else "unknown" if None in g else "pass"

def inspect(c):
    p,s,b,r,d=(c[k] for k in ("plan","sdk","build","root","deployment"))
    identity=lambda item:tuple(item[k] for k in ("machine","abi","baseline"))
    facts=[]
    if s is not None:
        facts.append(s["id"]==p["sdk"] and identity(s)==identity(p))
    if r is not None:
        facts.append(r["id"]==p["root"] and identity(r)==identity(p))
    pair=False if False in facts else True if len(facts)==2 else None
    if b is None or r is None:
        runtime=None
    else:
        runtime=False if b["loader"]!=r["loader"] else coverage(b["needs"],r["features"],r["full"])
    gates=dict(host=None if s is None else s["host"]==p["host"],
               dev=None if s is None else coverage(("header","link"),s["dev"],s["full"]),
               pair=pair,
               build=None if b is None else (b["sdk"],b["machine"],b["abi"])==
                                           (p["sdk"],p["machine"],p["abi"]),
               runtime=runtime,
               deployment=None if d is None else (d["machine"],d["root"])==(p["machine"],p["root"]))
    return dict(gates=gates,status=merge(list(gates.values())),real_build="not_tested",real_board="not_tested")

def cases():
    b=json.loads(FIXTURE.read_text())
    return dict(base=b,wrong_host=b|{"sdk":b["sdk"]|{"host":"other"}},
        wrong_abi=b|{"sdk":b["sdk"]|{"abi":"other"}},old_sdk=b|{"sdk":b["sdk"]|{"baseline":"r1"}},
        wrong_board=b|{"deployment":b["deployment"]|{"root":"root-1"}},
        missing_runtime=b|{"root":b["root"]|{"features":["c1"]}},
        partial_runtime=b|{"root":b["root"]|{"features":["c1"],"full":False}},
        no_build=b|{"build":None},wrong_build=b|{"build":b["build"]|{"sdk":"old"}},
        wrong_loader=b|{"root":b["root"]|{"loader":"old"}},no_deployment=b|{"deployment":None})

if __name__=="__main__":
    print(json.dumps({k:inspect(v) for k,v in cases().items()},sort_keys=True))
