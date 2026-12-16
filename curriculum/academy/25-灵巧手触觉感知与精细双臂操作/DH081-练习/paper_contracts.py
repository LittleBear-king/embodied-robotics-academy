"""DH081: finite fictional paper-skill contracts, offline only."""
from itertools import product


X = frozenset(range(4))
LEGAL0 = frozenset({0})
TARGET3 = frozenset({3})


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def contract(*rows):
    require(len(rows) == len(X), "table width")
    return tuple(None if row is None else frozenset(row) for row in rows)


def valid(plan, initial, goal):
    require(bool(initial) and initial <= X, "initial set")
    require(goal <= X, "goal set")
    for step in plan:
        require(len(step) == len(X), "table width")
        for out in step:
            require(out is None or (bool(out) and out <= X), "success relation")


def backwards(plan, initial, goal):
    may = goal
    must = goal
    for step in reversed(plan):
        earlier_may = frozenset(x for x in X if step[x] is not None and step[x] & may)
        earlier_must = frozenset(x for x in X if step[x] is not None and step[x] <= must)
        require(earlier_must <= earlier_may, "inclusion invariant")
        may, must = earlier_may, earlier_must
    return bool(initial & may), initial <= must, initial <= may


def enumerate_paths(plan, initial, goal):
    """Path enumeration, no predecessor sets or prefix compression."""
    work = [(x,) for x in sorted(initial)]
    leaves = []
    while work:
        path = work.pop(0)
        j = len(path)-1
        current = path[-1]
        if j == len(plan):
            leaves.append((path,"ok" if current in goal else "terminal"))
        else:
            choices = plan[j][current]
            if choices is None:
                leaves.append((path,"precondition"))
            else:
                work.extend(path+(y,) for y in sorted(choices))
    wins = {path[0] for path,status in leaves if status == "ok"}
    return (bool(wins), all(s == "ok" for _,s in leaves), wins == initial), leaves


def recheck(plan, initial, goal, path, status):
    require(path[0] in initial, "witness start")
    for i,(a,b) in enumerate(zip(path,path[1:])):
        require(i < len(plan) and plan[i][a] is not None and b in plan[i][a], "witness edge")
    j = len(path)-1
    if status == "precondition":
        require(j < len(plan) and plan[j][path[-1]] is None, "precondition witness")
    else:
        expected = "ok" if path[-1] in goal else "terminal"
        require(j == len(plan) and expected == status, "end witness")


def compare(plan, initial, goal):
    valid(plan,initial,goal)
    result = backwards(plan, initial,goal)
    independent, witnesses = enumerate_paths(plan,initial,goal)
    require(result == independent, "two algorithms disagree")
    for path,status in witnesses:
        recheck(plan,initial,goal,path,status)
    return result, witnesses


def reject(plan, initial, goal, why):
    try:
        compare(plan,initial,goal)
    except ValueError as e:
        require(str(e) == why, ("unexpected rejection",e))
    else:
        raise ValueError("invalid paper contract")


def main():
    catalog = contract((1,2),None,None,None)
    blue = contract(None,(3,),None,None)
    generic = contract(None,(3,),(3,),None)
    orange_only = contract((2,),None,None,None)
    stay = contract((0,),(1,),(2,),(3,))
    merge = contract((2,),(2,),(2,),(2,3))
    terminal = contract(None,None,None,(0,1))
    scatter = contract((0,1,2,3),(0,2),(3,),None)

    a, witnesses = compare((catalog,blue),LEGAL0,TARGET3)
    require(a == (True,False,True) and ((0,1,3),"ok") in witnesses and
            ((0,2),"precondition") in witnesses, "named branches")
    require(compare((catalog,generic),LEGAL0,TARGET3)[0] == (True,True,True), "all choices")
    require(compare((catalog,),LEGAL0,TARGET3)[0] == (False,False,False), "target failure")
    require(compare((orange_only,blue),LEGAL0,TARGET3)[0] == (False,False,False), "lost possibility")
    require(compare((orange_only,generic),LEGAL0,TARGET3)[0] == (True,True,True), "refined guarantee")
    require(compare((catalog,generic),frozenset({0,2}),TARGET3)[0] ==
            (True,False,False), "multiple initial states")
    require(compare((),TARGET3,TARGET3)[0] == (True,True,True), "good empty plan")
    require(compare((),LEGAL0,TARGET3)[0] == (False,False,False), "bad empty plan")
    reject((),frozenset(),TARGET3,"initial set")
    reject((contract((),None,None,None),),LEGAL0,TARGET3,"success relation")
    reject((contract((4,),None,None,None),),LEGAL0,TARGET3,"success relation")

    skills = (catalog,blue,generic,orange_only,stay,merge,terminal,scatter)
    masks = tuple(frozenset(x for x in X if mask & (1 << x)) for mask in range(16))
    plans = cases = leaves = 0
    for size in range(4):
        for plan in product(skills, repeat=size):
            plans += 1
            for initial in masks[1:]:
                for goal in masks:
                    _, proofs = compare(plan,initial,goal)
                    cases += 1
                    leaves += len(proofs)
    print(f"paper-only plans={plans} comparisons={cases} provenance_leaves={leaves} named=11")


if __name__ == "__main__":
    main()
