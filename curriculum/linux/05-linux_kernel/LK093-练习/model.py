"""Synthetic boot matrix audit. No system, device, or boot activity."""
import json
from pathlib import Path

STAGES=("loader","kernel","root","service")


def word(x):
    return type(x) is str and bool(x)


def nat(x):
    return type(x) is int and x>=0


def read(card,lane,build):
    fields=("board","scene","clock","window")
    if card["build"]!=build:
        return "identity",None
    if type(card["window"]) is not int or any(card[k]!=lane[k] for k in fields):
        return "contract",None
    if card["coverage"] is not True:
        return "coverage",None
    stop=STAGES.index(lane["stop"])
    last=0
    verdict=None
    for pos,row in enumerate(card["events"]):
        if type(row) is not list or len(row)!=4:
            raise ValueError("paper event shape")
        stage,result,lo,hi=row
        if stage not in STAGES or result not in ("yes","reject") or not nat(lo) or not nat(hi) or not lo<=hi<=lane["window"]:
            raise ValueError("paper event fields")
        if pos>stop or verdict is not None or stage!=STAGES[pos] or lo<last:
            return "order",None
        last=hi
        required="reject" if stop<3 and pos==stop else "yes"
        if required!=result:
            verdict=("wrong-end",(lo,hi))
        elif pos==stop:
            tag="late" if lo>lane["limit"] else "on-time" if hi<=lane["limit"] else "deadline-unknown"
            verdict=(tag,(lo,hi))
    return verdict if verdict is not None else ("missing",None)


def matrix(builds,lanes,baseline,candidate):
    if (type(builds) is not list or len(builds)!=2 or not all(word(b) for b in builds)
            or len(set(builds))!=2 or type(lanes) is not list or not lanes):
        raise ValueError("matrix plan shape")
    names=[]
    for lane in lanes:
        if (not all(word(lane[f]) for f in ("name","board","scene","clock"))
                or not nat(lane["window"]) or not nat(lane["limit"])
                or not 0<lane["limit"]<=lane["window"] or lane["stop"] not in ("root","service")):
            raise ValueError("paper lane shape")
        names.append(lane["name"])
    if len(set(names))!=len(names):
        raise ValueError("duplicate lane")
    pairs=[]
    for role,cards in (("baseline",baseline),("candidate",candidate)):
        labels=[c["lane"] for c in cards]
        if len(set(labels))!=len(labels) or set(labels)-set(names):
            return role+"-scope",None
        pairs.append(dict(zip(labels,cards,strict=True)))
    result={}
    for lane in lanes:
        n=lane["name"]
        a,b=(read(rows[n],lane,build) if n in rows else ("no-run",None)
             for rows,build in zip(pairs,builds,strict=True))
        if a[0]!="on-time":
            outcome="baseline-unproved"
        elif b[0] in ("late","wrong-end"):
            outcome="regression"
        elif b[0]!="on-time":
            outcome="candidate-unproved"
        else:
            outcome="preserved"
        result[n]=(a,b,outcome)
    states={v[2] for v in result.values()}
    return ("blocked" if "regression" in states else
            "incomplete" if states-{"preserved"} else "paper-matrix-passed"),result


def main():
    print(json.dumps(matrix(**json.loads(Path(__file__).with_name("cases.json").read_text())),
                     ensure_ascii=False))


if __name__=="__main__":
    main()
