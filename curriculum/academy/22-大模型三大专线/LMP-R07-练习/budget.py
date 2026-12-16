from fractions import Fraction

UNITS = {"tick": 1, "pack": 4}
def budget(groups, limit):
    if type(limit) is not int or limit < 0:
        raise ValueError("limit")
    ids = set()
    cost = baseline = 0
    for key, qty, unit, opportunities in groups:
        if not key or key in ids or unit not in UNITS or type(qty) is not int or qty < 0 or type(opportunities) is not int or opportunities <= 0:
            raise ValueError("group")
        ids.add(key)
        cost += qty * UNITS[unit]
        baseline += opportunities
    if not baseline:
        raise ValueError("empty")
    return cost, baseline, Fraction(cost,baseline), cost <= limit * baseline

def main():
    a, b = ("A",3,"pack",8), ("B",2,"tick",2)
    if budget([a,b],1) != (14,10,Fraction(7,5),False):
        raise RuntimeError("weighted exact")
    if budget([a,b],2)[3] is not True or budget([("A",1,"pack",4)],1)[3] is not True:
        raise RuntimeError("limit or equality")
    if budget([b,("Ax",1,"pack",3),("Ay",2,"pack",5)],1) != budget([a,b],1):
        raise RuntimeError("refine")
    seeds = [([],1), ([a,a],1), ([("A",3,"box",8)],1), ([("A",3,"pack",0)],1), ([("A",-1,"pack",8)],1), ([a],-1)]
    for rows, lim in seeds:
        try:
            budget(rows,lim)
        except ValueError:
            continue
        raise RuntimeError("invalid accepted")
    print("cost=14 slots=10 ratio=7/5 limit1=fail limit2=pass equality=pass refinement=pass rejected=6")
if __name__ == "__main__":
    main()
