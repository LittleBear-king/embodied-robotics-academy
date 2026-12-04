"""Fictional records only. python3 bind.py --test or python3 bind.py CASE"""
import argparse, hashlib, json, unittest
from copy import deepcopy

# Keys are assembly revisions, not board artwork revisions.
CAT = {
    "A": dict(pcb="P2", chip="Q32-H", package="T48", bom="M4",
              schematic="D7", overlay="N0", net="EXT"),
    "B": dict(pcb="P2", chip="Q32-H", package="T48", bom="M5",
              schematic="D7", overlay="N1", net="INT"),
    "C": dict(pcb="P3", chip="Q32-L", package="T32", bom="M6",
              schematic="D8", overlay="N0", net="INT"),
}
# Strings represent synthetic contents, not bytes of an actual manufacturer PDF.
DOC = {"D7": "synthetic drawing D7; P2; stuffing options M4,M5",
       "D8": "synthetic drawing D8; P3; stuffing option M6"}
def digest(s):
    return hashlib.sha256(s.encode("utf8")).hexdigest()

def sample():
    obs = [("pcb","P2","inspection"), ("chip","Q32-H","marking"),
           ("package","T48","inspection"), ("bom","M5","traveler"),
           ("overlay","N1","rework")]
    return dict(unit="DUCK-17", observations=[
        dict(field=f, value=v, source=s, unit="DUCK-17", evidence=s+str(i))
        for i,(f,v,s) in enumerate(obs)], doc_id="D7", doc_bytes=DOC["D7"])

def bind(r):
    allowed = {"pcb":{"inspection"}, "chip":{"marking"},
               "package":{"inspection"}, "bom":{"traveler"}, "overlay":{"rework"}}
    possible = set(CAT); seen=set(); why=[]
    for e in r["observations"]:
        f = e["field"]
        if e.get("unit")!=r["unit"] or e.get("source") not in allowed.get(f,()) or not e.get("evidence"):
            why.append("excluded:"+f); continue
        if e.get("value") is None:
            why.append("unknown:"+f); continue
        seen.add(f)
        possible &= {k for k,c in CAT.items() if c[f]==e["value"]}
    names = sorted(possible)
    def result(state,reason):
        return dict(state=state, candidates=names, reason=why+[reason])
    if not names: return result("CONFLICT","observations disagree with catalog")
    if len(names)>1: return result("HOLD","not uniquely identified")
    cfg=CAT[names[0]]
    if r["doc_id"]!=cfg["schematic"] or digest(r["doc_bytes"]) != digest(DOC[cfg["schematic"]]):
        return result("CONFLICT","drawing identity or contents mismatch")
    if seen != set(allowed): return result("HOLD","required evidence missing:"+",".join(sorted(set(allowed)-seen)))
    return result("BOUND","matched in synthetic catalog; operating behavior not tested")

def case(n):
    r=deepcopy(sample())
    if n=="shared": r["observations"]=r["observations"][:3]
    if n=="mixed": r["observations"][0]["value"]="P3"
    if n=="wrong_unit": r["observations"][-1]["unit"]="DUCK-18"
    if n=="renamed": r["doc_bytes"]=DOC["D8"]
    if n=="anecdote": r["observations"][-1]["source"]="chat"
    if n=="unknown": r["observations"][-1]["value"]=None
    if n=="bad_label": r["doc_id"]="D8"
    return r
CASES={"good":"BOUND","shared":"HOLD","mixed":"CONFLICT","wrong_unit":"HOLD",
       "renamed":"CONFLICT","anecdote":"HOLD","unknown":"HOLD","bad_label":"CONFLICT"}
class Checks(unittest.TestCase):
    def test_matrix(self):
        for k,v in CASES.items():
            with self.subTest(k=k): self.assertEqual(bind(case(k))["state"],v)
    def test_order(self):
        r=sample(); r["observations"].reverse()
        self.assertEqual(bind(r),bind(sample()))
    def test_candidates(self):
        self.assertEqual(bind(case("shared"))["candidates"],["A","B"])
    def test_repeating_observation_is_not_new_evidence(self):
        r=case("shared"); r["observations"]*=3
        self.assertEqual(bind(r)["state"],"HOLD")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("case",choices=list(CASES),default="good",nargs="?")
    p.add_argument("--test",action="store_true");a=p.parse_args()
    if a.test: unittest.main(argv=["bind.py"])
    else: print(json.dumps(bind(case(a.case)),indent=2))
