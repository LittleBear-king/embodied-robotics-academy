from fractions import Fraction
from itertools import product
import json

def rubric(a, b):
    def index(rows):
        table = {}
        for key, value in rows:
            if not isinstance(key, str) or not key or key in table:
                raise ValueError("identity")
            if type(value) is not int or not 0 <= value <= 2:
                raise ValueError("ordinal")
            table[key] = value
        return table
    left, right = index(a), index(b)
    if not left or left.keys() != right.keys():
        raise ValueError("pair")
    table = [[0] * 3 for _ in range(3)]
    for k, x in left.items():
        table[x][right[k]] += 1
    n = len(left)
    r = [sum(row) for row in table]
    c = [sum(row[i] for row in table) for i in range(3)]
    d = sum(abs(i-j)*table[i][j] for i,j in product(range(3),repeat=2))
    e = sum(abs(i-j)*r[i]*c[j] for i,j in product(range(3),repeat=2))
    return {
        "agreement": str(Fraction(sum(table[i][i] for i in range(3)),n)),
        "kappa": str(Fraction(e-n*d,e)) if e else None,
        "table": table,
    }

def main():
    def rows(seq):
        return [(str(i),v) for i,v in enumerate(seq)]
    cases = {
        "mixed": ((0,0,1,1,2,2),(0,1,1,2,2,2)),
        "prevalent": ((2,2,2,2,2,2),(0,2,2,2,2,0)),
        "constant": ((2,2,2),(2,2,2)),
        "reversed": ((0,0,2,2),(2,2,0,0)),
    }
    reports = {name:rubric(rows(a),rows(b)[::-1]) for name,(a,b) in cases.items()}
    expect = {"mixed":("2/3","5/8"),"prevalent":("2/3","0"),"constant":("1",None),"reversed":("0","-1")}
    for name, t in expect.items():
        if (reports[name]["agreement"],reports[name]["kappa"]) != t:
            raise RuntimeError("known result")
    invalid = [(rows((0,)),rows((True,))),([],[]),
               ([("0",0),("0",1)],rows((0,1))),([("z",1)],rows((1,)))]
    for a,b in invalid:
        try:
            rubric(a,b)
        except ValueError:
            continue
        raise RuntimeError("invalid accepted")
    triples = list(product(range(3),repeat=3))
    for a,b in product(triples,repeat=2):
        left,right = rubric(rows(a),rows(b)), rubric(rows(b),rows(a))
        if left["kappa"] != right["kappa"] or left["agreement"] != right["agreement"]:
            raise RuntimeError("agreement must be symmetric")
    print(json.dumps({"cases":reports,"invalid":len(invalid),"pairs":len(triples)**2},sort_keys=True))

if __name__ == "__main__":
    main()
