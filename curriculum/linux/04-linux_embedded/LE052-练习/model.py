"""Pure synthetic destination audit; no real tree or artifact inspection."""
import json
from pathlib import Path
FIXTURE=Path(__file__).with_name("cases.json")
MAP={"host":"host","staging":"dev","sysroot":"dev","target":"target","images":"images"}
EXPECTED={("host","generator"):("host","g2"),("dev","header"):("dev","h2"),
          ("target","lib"):("run","lib2"),("images","lib"):("run","lib2")}

def assess(card):
    observations={}
    issues=set()
    for area,name,role,identity,run,image in card["rows"]:
        if area not in MAP or run!=card["run"] or (area=="images" and image!=card["image"]):
            issues.add("identity")
            continue
        key=(MAP[area],name)
        pair=(role,identity)
        if key in observations and observations[key]!=pair:
            issues.add("alias_conflict")
        observations[key]=pair
    gaps=[]
    for key,expected in EXPECTED.items():
        if key in observations:
            if observations[key]!=expected:
                issues.add("wrong:"+"/".join(key))
        elif card["complete"].get(key[0]):
            issues.add("missing:"+"/".join(key))
        else:
            gaps.append("/".join(key))
    if ("images","header") in observations:
        issues.add("forbidden:images/header")
    elif not card["complete"].get("images"):
        gaps.append("absence:images/header")
    return {"status":"reject" if issues else "unknown" if gaps else "pass",
            "count":len(observations),"issues":sorted(issues),"gaps":sorted(gaps),"boot":"not_tested"}

def cards():
    base=json.loads(FIXTURE.read_text())
    rows=base["rows"]
    no_image=base | {"rows":rows[:-1]}
    partial=base["complete"]|{"images":False}
    return {"base":base,"alias_conflict":base|{"rows":rows[:2]+[rows[2][:3]+["wrong"]+rows[2][4:]]+rows[3:]},
            "wrong_image":base|{"rows":rows[:-1]+[rows[-1][:-1]+["old"]]},
            "missing_image":no_image, "no_readback":no_image|{"complete":partial},
            "empty_dev":base|{"rows":rows[:1]+rows[3:]},
            "extra_header":base|{"complete":partial,"rows":rows+[["images","header","dev","h2","run-2","image-2"]]}}

if __name__=="__main__":
    print(json.dumps({k:assess(v) for k,v in cards().items()},sort_keys=True))
