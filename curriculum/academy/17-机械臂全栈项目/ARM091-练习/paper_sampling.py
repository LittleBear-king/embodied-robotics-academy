from dataclasses import dataclass
from itertools import combinations, product

FULL=frozenset(product(range(3),repeat=4))
OA=frozenset((p,o,(p+o)%3,(p+2*o)%3) for p,o in product(range(3),repeat=2))
TARGET=(2,2,0,2)
RESTRICTED=frozenset(c for c in FULL if (c[0],c[2],c[3])!=(2,2,2))

@dataclass(frozen=True)
class Attempt:
    name: str
    cell: tuple[int,int,int,int]
    outcome: str

@dataclass(frozen=True)
class Coverage:
    goal: tuple[int,...]
    planned: tuple[int,...]
    attempted: tuple[int,...]
    judged: tuple[int,...]
    runs: int
    unknown_runs: int
    target_state: str

def projections(cells,k):
    return {(axes,tuple(c[i] for i in axes))
            for axes in combinations(range(4),k) for c in cells}

def valid(c):
    return isinstance(c,tuple) and len(c)==4 and all(type(i) is int and 0<=i<3 for i in c)

def audit(universe,plan,attempts,challenge=TARGET):
    universe,plan=tuple(universe),tuple(plan)
    if not valid(challenge) or not all(valid(c) for c in universe+plan):
        raise ValueError('invalid classroom cells')
    u,p=set(universe),set(plan)
    if p-u:
        raise ValueError('infeasible plan entries')
    touched,judged,seen=set(),set(),set()
    unknown=0
    for row in attempts:
        if (not isinstance(row.name,str) or not row.name.strip() or row.name in seen
                or not valid(row.cell) or row.cell not in p
                or row.outcome not in ('pass','fail','unknown')):
            raise ValueError('invalid or unplanned paper record')
        seen.add(row.name)
        touched.add(row.cell)
        if row.outcome=='unknown':
            unknown+=1
        else:
            judged.add(row.cell)
    def counts(cells):
        return tuple(len(projections(cells,i)) for i in (1,2,3,4))
    target=next(name for condition,name in ((challenge not in u,'infeasible'),
                    (challenge in judged,'judged'),(challenge in touched,'attempted_unproved'),
                    (challenge in p,'planned_only'),(True,'not_planned')) if condition)
    return Coverage(counts(u),counts(p),counts(touched),counts(judged),len(seen),unknown,target)
