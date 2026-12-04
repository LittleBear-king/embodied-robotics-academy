from itertools import product

KEY = ("paper-exhibit", 8, "review-A")
OLD = ("paper-exhibit", 7, "review-A")
ROLES = {"exchange": "transport", "freshness": "producer", "adoption": "consumer",
         "effect": "observer", "recovery": "reviewer"}
LIMIT = 12


def audit(rows, cut):
    evidence = {}
    for item, role in ROLES.items():
        vals = {v for key, label, source, stamp, visible, v in rows
                if (key,label,source)==(KEY,item,role) and
                0<=stamp<=visible<=min(cut,LIMIT)}
        evidence[item] = ("UNKNOWN" if not vals else "CONFLICT" if len(vals)>1 else
                          "SUPPORTED" if vals=={True} else "CONTRADICTED")
    needed = ("exchange", "freshness", "adoption", "effect", "recovery")
    grades = {evidence[k] for k in needed}
    packet = ("CONTRADICTED" if "CONTRADICTED" in grades else
              "REVIEW_CONFLICT" if "CONFLICT" in grades else
              "EVIDENCE_COMPLETE_FOR_TOY_CONTRACT" if grades=={"SUPPORTED"} else
              "UNPROVEN")
    return evidence, packet, "NO_REAL_WORLD_SAFETY_CLAIM"


def main():
    def r(item, value=True, key=KEY, source=None, stamp=7, visible=8):
        return key,item,ROLES[item] if source is None else source,stamp,visible,value
    base=[r(k) for k in ROLES]
    def replace(k,new):
        return [row for row in base if row[1]!=k]+[new]

    fixed=[
        (base,12,"EVIDENCE_COMPLETE_FOR_TOY_CONTRACT"),
        (base+base,12,"EVIDENCE_COMPLETE_FOR_TOY_CONTRACT"),
        (base[::-1],12,"EVIDENCE_COMPLETE_FOR_TOY_CONTRACT"),
        ([base[0]],12,"UNPROVEN"),
        (base[:3],12,"UNPROVEN"),
        (base[:-1],12,"UNPROVEN"),
        (replace("effect",r("effect",source="transport")),12,"UNPROVEN"),
        (replace("freshness",r("freshness",key=OLD)),12,"UNPROVEN"),
        (replace("effect",r("effect",stamp=12,visible=12)),12,"EVIDENCE_COMPLETE_FOR_TOY_CONTRACT"),
        (replace("effect",r("effect",stamp=12,visible=13)),13,"UNPROVEN"),
        (replace("effect",r("effect",stamp=9,visible=8)),12,"UNPROVEN"),
        (replace("effect",r("effect",stamp=10,visible=11)),10,"UNPROVEN"),
        (replace("exchange",r("exchange",False)),12,"CONTRADICTED"),
        (replace("freshness",r("freshness",False)),12,"CONTRADICTED"),
        (replace("effect",r("effect",False)),12,"CONTRADICTED"),
        (base+[r("adoption",False)],12,"REVIEW_CONFLICT"),
        (base+[r("adoption",False,key=OLD)],12,"EVIDENCE_COMPLETE_FOR_TOY_CONTRACT"),
        (base+[r("effect",False,stamp=13,visible=13)],13,"EVIDENCE_COMPLETE_FOR_TOY_CONTRACT"),
        (base+[r("effect",False),r("adoption",False)],12,"REVIEW_CONFLICT"),
        ([r("effect",False),r("recovery"),r("recovery",False)],12,"CONTRADICTED"),
    ]
    for i,(rows,cut,want) in enumerate(fixed,1):
        cols,got,physical=audit(rows,cut)
        if got!=want or physical!="NO_REAL_WORLD_SAFETY_CLAIM" or len(cols)!=5:
            raise AssertionError((i,cols,got,want,physical))
    domain={():("UNKNOWN",{False,True}), (True,):("SUPPORTED",{True}),
            (False,):("CONTRADICTED",{False}), (True,False):("CONFLICT",{False,True})}
    grid=0
    for choice in product(domain,repeat=5):
        combinations=list(zip(ROLES,choice))
        rows=[r(item,val) for item,values in combinations for val in values]
        cols,got,physical=audit(rows,12)
        desired={item:domain[v][0] for item,v in combinations}
        envelope={all(x) for x in product(*(domain[v][1] for v in choice))}
        want=("EVIDENCE_COMPLETE_FOR_TOY_CONTRACT" if envelope=={True} else
              "CONTRADICTED" if envelope=={False} else
              "REVIEW_CONFLICT" if any(len(v)==2 for v in choice) else "UNPROVEN")
        if (cols,got,physical)!=(desired,want,"NO_REAL_WORLD_SAFETY_CLAIM"):
            raise AssertionError((choice,cols,got,want))
        grid+=1
    print("SYNTHETIC ONLY: claims about paper evidence, not a safety function")
    print(f"PASS: {len(fixed)} fixed cases; {grid} independent evidence combinations")
    print("NO_REAL_WORLD_SAFETY_CLAIM")


if __name__=="__main__":
    main()
