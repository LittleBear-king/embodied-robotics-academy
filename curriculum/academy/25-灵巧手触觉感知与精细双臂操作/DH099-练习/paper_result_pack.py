"""DH099: exact reproducibility for virtual, fictional paper-puzzle bundles."""
import hashlib
from itertools import product
import json
import re
import unicodedata as ud


MEMBERS=("origin.json","result.json")
BOOK="PZ-01"
FIXTURE="paper-fixture-1"
CHECKER="paper-checker-1"
Q=chr(34)
B=chr(92)


def need(ok, why):
    if not ok:
        raise ValueError(why)


def object_pairs(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,"duplicate object key")
        out[k]=v
    return out


def parse(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=object_pairs)


def fields(x, keys):
    need(type(x) is dict and x.keys()==set(keys),"unexpected schema keys")


def text(x):
    need(type(x) is str and len(x)<=80,"bad note")
    need(all(ud.category(c) not in ("Cc","Cs") for c in x),"nontext character")
    return ud.normalize("NFC",x)


def normalized(name,data):
    x=parse(data)
    if name=="origin.json":
        fields(x,("book","checker","fixture","kind"))
        need(x["book"]==BOOK and x["checker"]==CHECKER and x["fixture"]==FIXTURE
             and x["kind"]=="synthetic","unsupported provenance")
        return x
    need(name=="result.json","unknown member")
    fields(x,("book","records"))
    need(x["book"]==BOOK and type(x["records"]) is list,"wrong result scope")
    rows={}
    for rec in x["records"]:
        fields(rec,("card","notes","points","status"))
        k=rec["card"]
        need(type(k) is str and re.fullmatch("[A-Z][0-9]",k) is not None,"bad card")
        need(k not in rows,"duplicate card")
        need(type(rec["points"]) is int and 0<=rec["points"]<=20,"not an integer score")
        need(rec["status"] in ("pass","fail","pending"),"unknown mark")
        need(type(rec["notes"]) is list,"notes not ordered array")
        rows[k]={**rec,"notes":[text(note) for note in rec["notes"]]}
    return {"book":BOOK,"records":[rows[k] for k in sorted(rows)]}


def library(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def write(x):
    if type(x) is str:
        return Q+x.replace(B,B+B).replace(Q,B+Q)+Q
    if type(x) is int:
        return str(x)
    if type(x) is list:
        return "["+",".join(write(v) for v in x)+"]"
    if type(x) is dict:
        return "{"+",".join(write(k)+":"+write(x[k]) for k in sorted(x))+"}"
    raise ValueError("outside paper grammar")


def canonical(name,data, encoder=library):
    return encoder(normalized(name,data))


def both(name,data):
    a=canonical(name,data)
    b=canonical(name,data, lambda x: write(x).encode("utf-8"))
    need(a==b,"independent serializers disagree")
    need(canonical(name,a)==a,"not an idempotent normal form")
    return a


def manifest(package):
    need(set(package)==set(MEMBERS),"member set mismatch")
    return tuple((name,len(package[name]),hashlib.sha256(package[name]).hexdigest())
                 for name in MEMBERS)


def verify(package, reference):
    need(manifest(package)==reference,"mismatched manifest")
    for name,content in package.items():
        need(both(name,content)==content,"noncanonical member")


def score_examples(cards, package):
    data=normalized("result.json",package["result.json"])
    result={r["card"]:r["points"] for r in data["records"]}
    expected={}
    for k,(correct,submitted) in cards.items():
        need(len(correct)==len(submitted),"unmatchable fixture")
        x=sum(a==b for a,b in zip(correct,submitted))
        y=len({i for i in range(len(correct)) if correct[i]==submitted[i]})
        need(x==y,"independent scoring disagreement")
        expected[k]=x
    need(result==expected,"scores differ from known synthetic fixture")


def reject(fn,msg):
    try:
        fn()
    except ValueError as e:
        need(str(e)==msg,("other diagnostic",str(e)))
    else:
        raise ValueError("invalid package passed")


def result(a,b,note,reverse=False,flip=False):
    notes=[note,'quoted '+Q+' and '+B]
    if flip:
        notes.reverse()
    rows=[{"card":"A1","notes":notes,"points":a,"status":"pass"},
          {"card":"B2","notes":["确认"],"points":b,"status":"pass"}]
    if reverse:
        rows.reverse()
    return {"book":BOOK,"records":rows}


def reorder(x):
    if type(x) is dict:
        return {k:reorder(x[k]) for k in reversed(tuple(x))}
    if type(x) is list:
        return [reorder(y) for y in x]
    return x


def main():
    records=result(2,3,"café")
    source={"book":BOOK,"checker":CHECKER,"fixture":FIXTURE,"kind":"synthetic"}
    standard={name:both(name,library(x)) for name,x in zip(MEMBERS,(source,records))}
    checksum=manifest(standard)
    verify(standard,checksum)
    fixture={"A1":((1,2,3,4),(1,4,3,2)),"B2":((1,2,3,4),(1,2,3,3))}
    score_examples(fixture,standard)
    other={**standard,"result.json":both("result.json",library(result(3,3,"café")))}
    reject(lambda: verify(other,checksum),"mismatched manifest")
    verify(other,manifest(other))
    reject(lambda: score_examples(fixture,other),"scores differ from known synthetic fixture")
    reject(lambda: manifest({"origin.json":standard["origin.json"]}),"member set mismatch")
    reject(lambda: manifest({**standard,"bonus.json":b"{}"}),"member set mismatch")
    a=both("result.json",library(result(2,3,"cafe"+chr(0x301),True)))
    c=both("result.json",library(result(2,3,"café",flip=True)))
    need(a==standard["result.json"] and c!=a,"unordered cards, ordered notes")
    badd=dict(records)
    badd["records"]=records["records"]+[records["records"][0]]
    reject(lambda: both("result.json",library(badd)),"duplicate card")
    reject(lambda: both("result.json",b'{"book":"PZ-01","book":"PZ-01","records":[]}'),
           "duplicate object key")
    reject(lambda: both("result.json",library(result(True,3,"café"))),"not an integer score")
    reject(lambda: both("origin.json",library({**source,"book":"FAKE"})), "unsupported provenance")
    reject(lambda: both("result.json",library(result(2,3,chr(0)))),"nontext character")

    comparisons=0
    for a,b in product(range(4),repeat=2):
        expected=both("result.json",library(result(a,b,"café")))
        for reverse, keys, indent, esc, u in product(
            (False,True),(False,True),(None,1,2),(False,True),("café","cafe"+chr(0x301))
        ):
            x=result(a,b,u,reverse)
            raw=json.dumps(reorder(x) if keys else x,indent=indent,ensure_ascii=esc).encode("utf-8")
            need(both("result.json",raw)==expected,"author-equivalent format variants")
            comparisons+=1
    print(f"paper-only formatting_variants={comparisons} named=12")
    print("known_fixture_can_rebuild=True self_manifest_does_not_establish_truth=True")


if __name__=="__main__":
    main()
