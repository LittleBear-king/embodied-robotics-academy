import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

DRAWINGS=("D1","D2","D3")
SEAL={"D1":"paper-one","D2":"paper-two","D3":"paper-three"}

def decide(target,source,purpose,bridge,seal,specimen,state,era,method):
    if seal!=SEAL[source]:
        return "wrong_seal"
    if specimen!="S-1":
        return "wrong_instance"
    if state!="Q-1":
        return "wrong_state"
    if era!="E-1":
        return "wrong_epoch"
    if method!="M-1":
        return "wrong_method"
    if target==source:
        return "direct"
    if source=="D1" and target=="D2" and purpose=="region" and bridge:
        return "bridge"
    return "no_bridge"

def report():
    rows=[]
    for target,source,purpose,bridge,seal_ok,inst_ok,state_ok,era_ok,method_ok in product(
        DRAWINGS,DRAWINGS,("region","annotation"),*( [(False,True)]*6 )):
        seal=SEAL[source] if seal_ok else "other-paper"
        inst="S-1" if inst_ok else "T-1"
        state="Q-1" if state_ok else "Q-2"
        era="E-1" if era_ok else "E-2"
        method="M-1" if method_ok else "M-2"
        result=decide(target,source,purpose,bridge,seal,inst,state,era,method)
        rows.append(dict(target=target,source=source,purpose=purpose,authorized=bridge,
                         seal=seal,instance=inst,state=state,epoch=era,method=method,
                         result=result,
                         cite_source=source if result in {"direct","bridge"} else None))
    return dict(version="Z092.paper.1",rows=rows,
                counts=dict(Counter(r["result"] for r in rows)))

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: lab.py NEW_DIRECTORY")
    p=Path(sys.argv[1]); p.mkdir()
    (p/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
