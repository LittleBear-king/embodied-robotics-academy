import json
from pathlib import Path


def normalize(version, rows):
    out={}
    for row in rows:
        if version=="old":
            key,gen,verdict=row
            verdict={"gone":"released","skip":"retained"}.get(verdict,"invalid")
        elif version=="new":
            key,gen,verdict=row["key"],row["gen"],row["verdict"]
        else:
            raise ValueError("format")
        token=(key,gen)
        if token in out or verdict not in ("released","retained"):
            raise ValueError("receipt")
        out[token]=verdict
    return out


def index(rows):
    out={}
    for scope,key,gen,kind,digest in rows:
        ident=(scope,key,gen)
        if ident in out:
            raise ValueError("snapshot identity")
        out[ident]=(kind,digest)
    return out


def verify(f):
    before,after=index(f["before"]),index(f["after"])
    if len({(key,gen) for _,key,gen in before})!=len(before):
        return "ambiguous-receipt-key"
    try:
        old=normalize("old",f["old"])
        new=normalize("new",f["new"])
    except ValueError:
        return "bad-receipt"
    if old!=new:
        return "incompatible"
    expected={}
    for (scope,key,gen),(kind,digest) in before.items():
        allowed=scope=="local" and gen==f["generation"] and kind=="scratch"
        expected[(key,gen)]=("released" if allowed else "retained")
        if allowed and (scope,key,gen) in after:
            return "unreleased"
        if not allowed and after.get((scope,key,gen))!=(kind,digest):
            return "retention-failed"
    if not set(after)<=set(before):
        return "unexpected-object"
    return "verified" if expected==new else "receipt-disagrees"


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


def examples():
    raw=load()
    for f in raw["cases"]:
        case={k:f.get(k,v) for k,v in raw["base"].items()}
        yield f,case


if __name__=="__main__":
    for f,c in examples():
        print(f["name"],verify(c))
