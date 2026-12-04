"""Fictional references and measurement states, not a loader or collector."""
from itertools import product
import json
from sys import argv

def evaluate(rows):
    refs=set()
    stage=[]
    happened=False
    admitted=lost=saved=unknown=unobserved=incompatible=0
    for act,arg in rows:
        if act=="make":
            if happened or arg!="stable-v2":
                raise ValueError("creation")
            happened=True
            refs.add("owner")
        elif act=="retain":
            if not refs or arg not in ("pin","attach","reader") or arg in refs:
                raise ValueError("retain")
            refs.add(arg)
        elif act=="remove":
            if arg not in refs:
                raise ValueError("remove")
            refs.remove(arg)
        elif act=="offer":
            if "attach" not in refs or "reader" not in refs:
                unobserved+=1
            elif arg=="schema-mismatch":
                incompatible+=1
            else:
                admitted+=1
                if arg=="saved":
                    saved+=1
                elif arg=="known-drop":
                    lost+=1
                elif arg=="unknown":
                    unknown+=1
                else:
                    raise ValueError("verdict")
        else:
            raise ValueError("event")
        stage.append([bool(refs),"attach" in refs,"reader" in refs])
    return {"stages":stage,"last_refs":sorted(refs),"admitted":admitted,"saved":saved,
            "known_drop":lost,"unresolved":unknown,"unobserved":unobserved,
            "incompatible":incompatible}

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    rows=[("make","stable-v2"),("retain","pin"),("offer","saved"),("retain","attach"),
          ("offer","saved"),("retain","reader"),("offer","saved"),("offer","known-drop"),
          ("offer","unknown"),("offer","schema-mismatch"),("remove","owner"),("remove","attach"),
          ("offer","saved"),("remove","reader"),("remove","pin")]
    main=evaluate(rows)
    need([main[k] for k in ("admitted","saved","known_drop","unresolved","unobserved","incompatible")]
         ==[3,1,1,1,3,1],"balance")
    need(main["stages"][11]==[True,False,True] and main["stages"][-1]==[False,False,False],"retention")
    negative=[
        [("make","newer")],[("retain","attach")],[("remove","owner")],
        [("make","stable-v2"),("make","stable-v2")],
        [("make","stable-v2"),("retain","pin"),("retain","pin")],
        [("make","stable-v2"),("remove","owner"),("retain","reader")],
    ]
    count=0
    for seq in negative:
        try:
            evaluate(seq)
        except ValueError:
            count+=1
    need(count==len(negative),"negative")
    grids=0
    for pin,attach,reader,outcome in product((False,True),(False,True),(False,True),
                                             ("saved","known-drop","unknown","schema-mismatch")):
        seq=[("make","stable-v2")]
        seq += [("retain",k) for k,b in zip(("pin","attach","reader"),(pin,attach,reader)) if b]
        seq += [("remove","owner"),("offer",outcome)]
        d=evaluate(seq)
        need(d["stages"][-1]==[pin or attach or reader,attach,reader],"refs")
        known=attach and reader and outcome!="schema-mismatch"
        need(d["admitted"]==int(known) and d["unobserved"]==int(not (attach and reader)),"gating")
        need(d["saved"]+d["known_drop"]+d["unresolved"]==d["admitted"],"partition")
        grids+=1
    return {"main":main,"negative":count,"grids":grids,"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
