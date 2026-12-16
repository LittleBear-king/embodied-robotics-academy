"""DH096: group isolation and train-only arithmetic on fictitious catalogue cards."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import combinations, product


ROLES=("train","validation","holdout","unused")


@dataclass(frozen=True)
class Card:
    key: str
    role: str
    value: int


def check(ok, why):
    if not ok:
        raise ValueError(why)


def indexing(cards, links):
    table={}
    for c in cards:
        check(c.key not in table,"duplicate row id")
        check(c.role in ROLES and type(c.value) is int,"invalid row")
        table[c.key]=c
    for a,b in links:
        check(a in table and b in table and a!=b,"invalid provenance edge")
    return table


def dsu(keys, links):
    parent={k:k for k in keys}
    def root(k):
        while parent[k]!=k:
            parent[k]=parent[parent[k]]
            k=parent[k]
        return k
    for a,b in links:
        u,v=root(a),root(b)
        parent[v]=u
    return frozenset(frozenset(k for k in parent if root(k)==r)
                     for r in set(map(root,parent)))


def components(keys,links):
    edges={k:set() for k in keys}
    for a,b in links:
        edges[a].add(b)
        edges[b].add(a)
    unexplored=set(keys)
    out=set()
    while unexplored:
        todo=[unexplored.pop()]
        group=set()
        while todo:
            k=todo.pop()
            group.add(k)
            unseen=edges[k]&unexplored
            todo.extend(unseen)
            unexplored.difference_update(unseen)
        out.add(frozenset(group))
    return frozenset(out)


def role_conflicts(table,groups):
    return frozenset(group for group in groups
                     if len({table[k].role for k in group}-{"unused"})>1)


def check_groups(cards,links):
    table=indexing(cards,links)
    lhs,rhs=dsu(table,links),components(table,links)
    check(lhs==rhs,"independent connectivity disagrees")
    return role_conflicts(table,lhs)


def moment(values):
    need_len=len(values)
    check(need_len>0,"empty train")
    mean=F(sum(values),need_len)
    return mean,sum((F(x)-mean)**2 for x in values)/need_len


def reference(values):
    n=len(values)
    m=F(sum(values),n)
    return m,F(sum(x*x for x in values),n)-m*m


def fit(cards, ids):
    table=indexing(cards,())
    required={k for k,r in table.items() if r.role=="train"}
    check(set(ids)==required and len(ids)==len(required),"fit ids differ from frozen train")
    train=tuple(table[k].value for k in ids)
    one=moment(train)
    check(one==reference(train),"independent training moments disagree")
    check(one[1]>0,"zero variance")
    return one,tuple(sorted(ids))


def predict(x, params):
    mu,v=params
    d=x-mu
    return int(d>=0 and d*d>=v)


def rejects(fn,want):
    try:
        fn()
    except ValueError as e:
        check(str(e)==want,("wrong reason",str(e)))
    else:
        raise ValueError("incorrect acceptance")


def main():
    bridge=(Card("A","train",0),Card("B","unused",0),Card("C","holdout",0))
    edges=(("A","B"),("B","C"))
    check_groups(bridge,edges)
    check(check_groups(bridge,edges)==frozenset({frozenset("ABC")}),
          "unused bridge still binds identity")
    check(not check_groups((Card("A","train",0),Card("D","holdout",0)),()),
          "same number is not evidence of same family")
    check(bool(check_groups((Card("A","train",0),Card("B","validation",1)), (("A","B"),))),
          "validation is a distinct role")
    rejects(lambda: check_groups((bridge[0],bridge[0]),()),"duplicate row id")
    rejects(lambda: check_groups(bridge,(("A","D"),)),"invalid provenance edge")
    learn=tuple(Card(str(i),"train",2*i) for i in range(4))
    unseen=(Card("J","holdout",6),Card("K","holdout",20))
    ids=tuple(c.key for c in learn)
    p, support=fit(learn+unseen,ids)
    check(p==(3,5) and support==ids and predict(6,p)==1,"train-only fit")
    q=moment(tuple(c.value for c in learn+unseen))
    check(q==(F(19,3),F(377,9)) and predict(6,q)==0,"pooled feature leakage changes threshold")
    rejects(lambda: fit(learn+unseen,ids+("K",)),"fit ids differ from frozen train")
    perturbed=learn+(unseen[0],Card("K","holdout",40))
    check(fit(perturbed,ids)==fit(learn+unseen,ids),"holdout perturbation invariance")
    same=learn+tuple(Card(f"clone-number{i}","holdout",2*i) for i in range(4))
    check(moment(tuple(c.value for c in same))==p,"same moments do not enforce scope")
    rejects(lambda: fit(same,tuple(c.key for c in same)),"fit ids differ from frozen train")
    rejects(lambda: fit((Card("0","train",0),Card("1","train",0)),("0","1")),"zero variance")
    check(not predict(-6,p),"left tail cannot pass positive threshold")
    graph_cases=0
    ids5=tuple("ABCDE")
    pairs=tuple(combinations(ids5,2))
    for mask in range(1<<len(pairs)):
        links=tuple(e for i,e in enumerate(pairs) if mask&(1<<i))
        for placement in product(("train","holdout"),repeat=5):
            data=tuple(Card(key,r,0) for key,r in zip(ids5,placement))
            check_groups(data,links)
            graph_cases+=1
    moment_cases=0
    for values in product(range(-2,3),repeat=4):
        check(moment(values)==reference(values),"exact moment disagreement")
        moment_cases+=1
    print(f"paper-only splits={graph_cases} train_moments={moment_cases} named=13")
    print("training_mu=3 var=5 pooled_mu=19/3 var=377/9 probe_train=1 probe_pooled=0")


if __name__=="__main__":
    main()
