import json
from pathlib import Path

LIMIT=64
PAGE=4


def inspect(regions, query):
    begin,size=query
    if (type(begin) is not int or type(size) is not int or begin<0 or size<1
            or begin>=LIMIT or size>LIMIT-begin):
        return ["invalid-query",None]
    last=0
    names=set()
    ordered=sorted(regions,key=lambda x:x[1])
    for name,start,length,kind,capacity in ordered:
        if (name in names or start<last or start%PAGE or length<1 or length%PAGE
                or start+length>LIMIT or kind not in ("ram","device","reserved")
                or (kind=="ram" and (type(capacity) is not int or capacity<length))
                or (kind!="ram" and capacity is not None)):
            return ["invalid-layout",None]
        last=start+length
        names.add(name)
    for name,start,length,kind,_ in ordered:
        if start<=begin<start+length:
            return [kind,name] if begin+size<=start+length else ["cross-edge",name]
        if begin<start<begin+size:
            return ["cross-edge",None]
    return ["unlisted",None]


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


def examples():
    raw=load()
    for c in raw["cases"]:
        rows=[row[:] for row in raw["regions"]]
        for row,col,value in c.get("edit",[]):
            rows[row][col]=value
        yield c,rows


if __name__=="__main__":
    for c,rows in examples():
        print(c["name"],json.dumps(inspect(rows,c["query"])))
