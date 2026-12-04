"""Synthetic acceptance report using only prepared cards, no system operations."""
import json
from pathlib import Path


def word(x):
    return type(x) is str and bool(x)


def nat(x):
    return type(x) is int and x>=0


def valid_scope(x):
    return type(x) is list and bool(x) and all(word(v) for v in x) and len(set(x))==len(x)


def interval(x):
    return type(x) is list and len(x)==2 and all(nat(t) for t in x) and x[0]<=x[1]


def report(environment,window,scope,limit,baseline,candidate):
    if (type(environment) is not list or len(environment)!=3 or not all(word(x) for x in environment)
            or type(window) is not list or len(window)!=3 or not word(window[0])
            or not nat(window[1]) or window[1]==0 or not word(window[2])
            or not valid_scope(scope) or not nat(limit)):
        raise ValueError("paper plan")
    for role,c,build in (("baseline",baseline,"旧纸"),("candidate",candidate,"新纸")):
        if c["environment"]!=environment or c["build"]!=build or c["window"]!=window:
            return role+"-identity",None,None
        if not valid_scope(c["scope"]) or set(c["scope"])!=set(scope):
            return role+"-scope",None,None
        if c["coverage"] is not True:
            return role+"-coverage",None,None
        if c["elapsed"] is not None and not interval(c["elapsed"]):
            raise ValueError("paper interval")

    def data(k):
        d=candidate.get(k)
        if d is None or (d["environment"],d["build"],d["window"])!=(environment,"新纸",window):
            return None
        return d["value"]

    applied=data("actual_scope")
    if applied is None:
        bounds_state="unproved"
    elif not valid_scope(applied) or set(applied)!=set(scope):
        bounds_state="fail"
    else:
        bounds_state="pass"
    lohi=None
    a,b=baseline["elapsed"],candidate["elapsed"]
    if bounds_state!="pass" or a is None or b is None:
        timing="unproved"
    else:
        lohi=(b[0]-a[1],b[1]-a[0])
        timing="fail" if lohi[0]>limit else "pass" if lohi[1]<=limit else "unproved"

    def boolean(k):
        v=data(k)
        if v is None:
            return "unproved"
        if type(v) is not bool:
            raise ValueError("paper evidence")
        return "pass" if v else "fail"

    abi=boolean("abi")
    both={boolean("service"),boolean("deny_effect")}
    defense="fail" if "fail" in both else "unproved" if "unproved" in both else "pass"
    rows={"scope":bounds_state,"timing":timing,"abi":abi,"defense":defense}
    verdict="blocked" if "fail" in rows.values() else "unproved" if "unproved" in rows.values() else "paper-range-passed"
    return verdict,rows,lohi


def main():
    data=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(report(**data),ensure_ascii=False))


if __name__=="__main__":
    main()
