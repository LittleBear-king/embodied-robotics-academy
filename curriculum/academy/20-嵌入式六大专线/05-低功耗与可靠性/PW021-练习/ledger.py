"""Synthetic per-domain inventory; an upstream boundary is not a consumer."""
from csv import DictReader
from pathlib import Path
def classify(rows,approved):
    domains={}
    boundary={}
    seen=set()
    for row in rows:
        uid,domain,role,kind,amount = row
        if not uid or not role or uid in seen or type(amount) is not int or amount<0:
            raise ValueError("invalid or duplicate owner")
        seen.add(uid)
        if kind=="boundary":
            if domain not in approved: raise ValueError("unknown boundary")
            boundary[uid]=amount
        elif kind=="consumer":
            if domain not in approved: raise ValueError("unassigned consumer")
            domains[domain]=domains.get(domain,0)+amount
        else: raise ValueError("unknown role kind")
    return domains,boundary,sum(domains.values())
if __name__=="__main__":
    with Path(__file__).with_name("domains.tsv").open() as f:
        rows=[(x["component"],x["domain"],x["role"],x["kind"],int(x["stable_uj"]))
              for x in DictReader(f,delimiter="\t")]
    approved={"logic","sense","link","aux"}
    want=({"logic":220,"sense":130,"link":92},{"supply_stage":500},442)
    assert classify(rows,approved)==want
    assert classify(rows[::-1],approved)==want
    for v in (rows+[rows[0]],rows+[("unknown","?","x","consumer",0)],
              rows+[("new","logic","x","consumer",-1)],
              rows+[("new","logic","x","unknown",1)]):
        try: classify(v,approved)
        except ValueError: pass
        else: raise AssertionError("bad inventory accepted")
    print(want)
