"""Offline blind review of static synthetic greenhouse heights."""
import csv
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def expected(row):
    if row["origin"]!="room": return ("no_frame",None)
    scale={"mm":1,"cm":10}.get(row["unit"])
    if scale is None: return ("bad_unit",None)
    if row["reading"]=="" or row["floor"]=="": return ("missing_endpoint",None)
    h=(int(row["reading"])-int(row["floor"]))*scale
    return ("in_band" if 500<=h<700 else "out_band",h)
def grades(cases, answers):
    cases=list(cases)
    truth={r["id"]:expected(r) for r in cases}
    if len(truth)!=len(cases): raise ValueError("duplicated case")
    if type(answers) is not dict or set(answers)!=set(truth): raise ValueError("missing or extra case")
    flags={}
    for k,expected_pair in truth.items():
        x=answers[k]
        if type(x) is not list or len(x)!=2 or type(x[0]) is not str or (x[1] is not None and type(x[1]) is not int):
            raise ValueError("expected status and integer/null for "+k)
        flags[k]={
            "status_correct":x[0]==expected_pair[0],
            "height_correct":x[1]==expected_pair[1],
        }
    return {"cases":len(truth),"fully_correct":sum(all(v.values()) for v in flags.values()),
            "details":flags}
def load():
    with (HERE/"case.csv").open(newline="",encoding="utf-8") as f: return list(csv.DictReader(f))
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("response",type=Path)
    args=p.parse_args()
    print(json.dumps(grades(load(),json.loads(args.response.read_text(encoding="utf-8"))),indent=2))
