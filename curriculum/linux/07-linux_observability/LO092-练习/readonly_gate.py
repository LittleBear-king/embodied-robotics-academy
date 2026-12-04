import argparse
from collections import Counter
from itertools import product

GATES = ("catalog","permission","action","semantics","version","budget")
CATALOG = {"a":(True,True,1),"b":(True,True,1),"closed":(False,True,1),
           "rotating":(True,False,1),"pending":(None,True,1)}
VIEWS = {"a":(21,22,23),"b":(31,32)}
REQUESTS = [("a","view",1,1),("b","view",1,2),("closed","view",1,1),
            ("unknown","view",1,1),("rotating","view",1,1),("a","view",0,1),
            ("b","view",1,3),("a","clear",1,1),("pending","view",1,1)]

def check(ok, why):
    if not ok:
        raise RuntimeError(why)

def reason(flags):
    for name, ok in zip(GATES, flags):
        if not ok:
            return name
    return "allow"

def run(catalog):
    calls, results, amounts = [], [], []
    for key, action, version, count in REQUESTS:
        meta = catalog.get(key)
        status = reason((meta is not None, bool(meta and meta[0] is True),
                         action=="view", bool(meta and meta[1]),
                         bool(meta and meta[2]==version), 1<=count<=2))
        results.append(status)
        if status=="allow":
            calls.append(key)
            amounts.append(len(VIEWS[key][:count]))
    return calls, results, amounts

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    before = VIEWS.copy()
    calls, labels, sizes = run(CATALOG)
    check((calls,sizes)==(["a","b"],[1,2]), "source touch mismatch")
    check(labels==["allow","allow","permission","catalog","semantics","version",
                   "budget","action","permission"],"fixture classification")
    check(run(CATALOG)==(calls,labels,sizes) and VIEWS==before,"frozen source changed")
    mutation = {**CATALOG,"a":(True,True,2)}
    check(run(mutation)[0]==["b"] and run(mutation)[1][0]=="version", "mutation failed")
    erroneous = sum(key in CATALOG for key, *_ in REQUESTS)-len(calls)
    check(erroneous==6,"counterfactual count mismatch")
    coverage = 0
    for flags in product((False,True),repeat=len(GATES)):
        missing = set(GATES)-{key for key,flag in zip(GATES,flags) if flag}
        ref = next((g for g in GATES if g in missing),"allow")
        check(reason(flags)==ref,"gate grid discrepancy")
        coverage += 1
    check(coverage==64,"wrong grid cardinality")
    counts = Counter(labels)
    totals = "/".join(str(counts[g]) for g in GATES)
    print(f"contract=LO092-rebuilt-v2 requests=9 allowed=2 denied=7 touches=2 returned=3 "
          f"denied_touches=0 reasons={totals} unsafe_pretouch={erroneous} gates={coverage}")

if __name__=="__main__":
    main()

