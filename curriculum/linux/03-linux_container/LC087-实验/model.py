"""Fictional structured-event projection; no logs, network or environment access."""
import json
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def project(p, row):
    fields = {"schema","event","result","bucket"}
    if type(row) is not dict:
        return "deny:shape",None
    if not fields <= row.keys():
        return "deny:missing",None
    if row["schema"] != p["schema"]:
        return "deny:schema",None
    if row.keys() - fields - set(p["private_fields"]):
        return "deny:unknown_field",None
    if row["event"] not in p["events"] or row["result"] not in p["results"]:
        return "deny:enum",None
    if type(row["bucket"]) is not int or not 0 <= row["bucket"] <= 3:
        return "deny:bucket",None
    return "projected", {k:row[k] for k in ("event","result","bucket")}

def recovery(p, bad, revised):
    before = project(p,bad)
    if before[0] == "projected":
        return before,"not_needed"
    after = project(p,revised)
    return before, "paper_recovery" if after[0]=="projected" else "unproven"

if __name__=="__main__":
    d=load()
    p,r=d["policy"],d["records"]
    for name,row in r.items():
        result, status = recovery(p,row,r["ordinary"])
        print(name,result,status)
    print("real_logs_and_export=NOT_RUN")
