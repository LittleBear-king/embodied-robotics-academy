"""Offline synthetic ABI audit; does not construct binary messages or call interfaces."""
import json
from pathlib import Path

FIELDS=("result","amount","unit","effect")


def word(x):
    return type(x) is str and bool(x)


def nondup(x):
    return type(x) is list and all(word(y) for y in x) and len(x)==len(set(x))


def reference(request,allow_new):
    if type(request) is not list or len(request)!=2 or request[0] not in ("普通","延时") or type(request[1]) is not int:
        raise ValueError("paper request")
    kind,amount=request
    if kind=="延时" and not allow_new:
        return ("unsupported",None,"格","未置")
    if not 0<=amount<=24:
        return ("invalid",None,"格","未置")
    return ("accepted",((amount+3)//4)*4,"格","预约" if kind=="普通" else "预约延时")


def projection(response,optional):
    if response is None:
        return None
    if type(response) is not dict or not set(FIELDS)<=response.keys():
        return False
    if set(response)-set(FIELDS)-set(optional):
        return False
    result,amount,unit,effect=(response[f] for f in FIELDS)
    if (not word(result) or (amount is not None and type(amount) is not int)
            or not word(unit) or not word(effect)):
        return False
    return result,amount,unit,effect


def match(expect,seen,optional):
    p=projection(seen,optional)
    if p is None:
        return "unproved"
    if p is False:
        return "shape"
    if p!=expect:
        return "drift"
    return "match"


def verify(environment,scope,old_build,new_build,requests,old_contract,new_contract,baseline,candidate):
    if (type(environment) is not list or len(environment)!=3 or not all(word(x) for x in environment)
            or not nondup(scope) or not scope or not word(old_build) or not word(new_build)
            or old_build==new_build):
        raise ValueError("paper plan")
    for c in (old_contract,new_contract):
        if (not nondup(c["ids"]) or not c["ids"] or not nondup(c["optional"])
                or any(k not in requests for k in c["ids"])):
            raise ValueError("consumer contract")
    if set(old_contract["ids"])&set(new_contract["ids"]):
        raise ValueError("overlapping stated roles")
    for label,card,build in (("baseline",baseline,old_build),("candidate",candidate,new_build)):
        if card["environment"]!=environment or card["build"]!=build:
            return label+"-identity",None
        if not nondup(card["scope"]) or set(card["scope"])!=set(scope):
            return label+"-scope",None
        if card["complete"] is not True:
            return label+"-coverage",None
        if set(card["replies"])-set(requests):
            return label+"-undeclared",None
    ledger={}
    for client,contract in (("old",old_contract),("new",new_contract)):
        for server,card in (("old",baseline),("new",candidate)):
            ledger[client+"->"+server]=[[i,match(reference(requests[i],server=="new"),
                                                  card["replies"].get(i),contract["optional"])]
                                          for i in contract["ids"]]
    if any(s!="match" for _,s in ledger["old->old"]):
        return "baseline-unproved",ledger
    if any(s in ("shape","drift") for _,s in ledger["old->new"]):
        return "old-view-drift",ledger
    if any(s=="unproved" for _,s in ledger["old->new"]):
        return "old-view-unproved",ledger
    return "old-view-preserved",ledger


def main():
    data=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(verify(**data),ensure_ascii=False))


if __name__=="__main__":
    main()
