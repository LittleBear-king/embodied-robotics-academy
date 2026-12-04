import json
from pathlib import Path


def candidate_names(name, suffixes, ndots):
    if name.endswith("."):
        return [name]
    raw=name+"."
    expanded=[name+"."+s.rstrip(".")+"." for s in suffixes]
    ordered=([raw]+expanded if name.count(".")>=ndots else expanded+[raw])
    return list(dict.fromkeys(ordered))


def check(snapshot, request):
    scope, rev, word, qtype=request
    configs=[row[2:] for row in snapshot["config"] if row[:2]==[scope,rev]]
    result={"end":None,"trace":[]}
    if len(configs)!=1:
        result["end"]="config-conflict" if configs else "config-unknown"
        return result
    suffixes,ndots,target=configs[0]
    edges=[row[3] for row in snapshot["path"] if row[:3]==[scope,rev,target]]
    if len(edges)!=1 or edges[0]!="available":
        result["end"]="path-conflict" if len(edges)>1 else (
            "path-blocked" if edges==["blocked"] else "path-unknown")
        return result
    last="no-answer"
    for name in candidate_names(word,suffixes,ndots):
        observations=[row[5] for row in snapshot["answers"]
                      if row[:5]==[scope,rev,target,name,qtype]]
        last=("ambiguous" if len(observations)>1 else
              observations[0] if observations else "missing-record")
        result["trace"].append([name,last])
        if last not in ("nxdomain","nodata"):
            break
    result["end"]=last
    return result


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


def examples():
    raw=load()
    for f in raw["cases"]:
        s={k:[x[:] for x in v] for k,v in raw["base"].items()}
        for k,edits in f.get("edit",{}).items():
            for row,col,value in edits:
                s[k][row][col]=value
        for k,new in f.get("add",{}).items():
            s[k].extend(new)
        yield f,s


if __name__=="__main__":
    for f,s in examples():
        print(f["name"],json.dumps(check(s,f["query"])))
