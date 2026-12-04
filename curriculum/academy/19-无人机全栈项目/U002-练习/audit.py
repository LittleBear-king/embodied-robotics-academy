"""Indoor synthetic greenhouse records only. Run with Python >=3.8."""
from collections import Counter
from math import isfinite
import json

LAYERS = ("lower", "middle", "upper")
SLOTS = (0, 1, 2)
def audit(rows):
    by_key = {}
    for layer, slot, temp, reference, state in rows:
        if layer not in LAYERS or type(slot) is not int or slot not in SLOTS:
            raise ValueError("unexpected key")
        k = layer, slot
        if k in by_key:
            raise ValueError("duplicate key: %s/%s" % k)
        by_key[k] = (temp, reference, state)
    result = {}
    reasons = Counter()
    for layer in LAYERS:
        observed = paired = within = ready = joint = 0
        for slot in SLOTS:
            k = layer, slot
            if k not in by_key:
                reasons["missing_record"] += 1
                continue
            temp, reference, state = by_key[k]
            if state not in ("ready","settling","unknown"):
                raise ValueError("bad state")
            ok = all(type(x) in (float,int) and isfinite(x) for x in (temp, reference))
            observed += 1
            paired += ok
            good = ok and abs(temp - reference) <= 0.5
            within += good
            ready += state == "ready"
            joint += good and state == "ready"
            if not ok: reasons["missing_pair"] += 1
            elif not good: reasons["out_of_band"] += 1
            if state != "ready": reasons[state] += 1
        result[layer] = dict(planned=len(SLOTS),observed=observed,paired=paired,
                             within=within,ready=ready,joint=joint)
    return {"layers":result, "reasons":dict(reasons),
            "pass":all(v["joint"] >= 2 for v in result.values())}

def fixture():
    return [("lower",0,20.,20.5,"ready"),("lower",1,20.1,20.,"ready"),
            ("lower",2,22.,20.,"ready"),("middle",0,21.,21.,"ready"),
            ("middle",1,21.,None,"ready"),("middle",2,21.5,21.,"settling"),
            ("upper",0,23.,23.,"unknown"),("upper",2,23.,23.,"ready")]

if __name__ == "__main__":
    print(json.dumps(audit(fixture()),ensure_ascii=False,indent=2))
