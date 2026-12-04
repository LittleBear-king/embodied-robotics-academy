import json
from pathlib import Path


def inspect(snapshot, source):
    nodes={}
    for key, domain, name, peer, run, admin in snapshot:
        if key in nodes:
            return ("reject-duplicate",None,None)
        if type(run) is not int or run<1 or admin not in ("up","down","unknown"):
            raise ValueError("fixture")
        nodes[key]=(domain,name,peer,run,admin)
    if source not in nodes:
        return ("unknown-source",None,None)
    a=nodes[source]
    peer=a[2]
    if peer is None or peer not in nodes:
        return ("unknown-peer",None,None)
    b=nodes[peer]
    if source==peer or b[2]!=source or a[3]!=b[3]:
        return ("reject-pair",None,None)
    placement="inside" if a[0]==b[0] else "cross"
    result=("blocked" if "down" in (a[4],b[4]) else
            "eligible" if a[4]==b[4]=="up" else "unknown-link")
    return (result,peer,placement)


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


def examples():
    data=load()
    for f in data["cases"]:
        rows={row[0]:row[:] for row in data["base"]}
        for key,edits in f.get("change",{}).items():
            for col,value in edits:
                rows[key][col]=value
        for key in f.get("omit",[]):
            del rows[key]
        yield f, list(rows.values())+f.get("extra",[])


if __name__=="__main__":
    for f,rows in examples():
        print(f["name"],json.dumps(inspect(rows,f.get("source","A"))))
