import argparse
import hashlib
import json
from pathlib import Path

POINTS = ((0,0),(1,0),(0,1),(1,1))
EXPECTED = {"W":"[3,5]","B":"2"}
RELEASE = "paper-release-01"

def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def inspect(files, release):
    source = "unknown" if release is None else ("matched" if release == RELEASE else "mismatch")
    status={k:("missing" if k not in files else
               ("matched" if sha(files[k]) == sha(expected) else "mismatch"))
            for k,expected in EXPECTED.items()}
    samples=None
    if set(files) != set(EXPECTED):
        shape="missing_roles"
    else:
        w,b = json.loads(files["W"]),json.loads(files["B"])
        if not (isinstance(w,list) and len(w)==2 and all(type(v) is int for v in w) and type(b) is int):
            shape="invalid"
        else:
            shape="matched"
            samples=[sum(q*v for q,v in zip(w,x))+b for x in POINTS]
    eligible=(source == shape == "matched" and all(s=="matched" for s in status.values()))
    return {"source":source,"content":status,"shape":shape,"paper_outputs":samples,"eligible":eligible}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    cases={
        "base":inspect(EXPECTED,RELEASE),
        "member_order":inspect(dict(reversed(list(EXPECTED.items()))),RELEASE),
        "unknown_source":inspect(EXPECTED,None),
        "wrong_source":inspect(EXPECTED,"paper-release-00"),
        "swapped_coefficients":inspect(EXPECTED | {"W":"[5,3]"},RELEASE),
        "missing_bias":inspect({"W":EXPECTED["W"]},RELEASE),
        "short_weight":inspect(EXPECTED | {"W":"[3]"},RELEASE),
        "different_bias":inspect(EXPECTED | {"B":"3"},RELEASE),
    }
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(cases,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
