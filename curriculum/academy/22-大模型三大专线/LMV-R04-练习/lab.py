from itertools import permutations

def solve(ids, edges):
    pending=dict.fromkeys(ids,0)
    if len(pending)!=len(ids) or len(set(edges))!=len(edges):
        raise ValueError("duplicate")
    links={k:[] for k in ids}
    for a,b in edges:
        if a not in links or b not in links:
            raise ValueError("endpoint")
        pending[b]+=1
        links[a].append(b)
    order=[]
    ambiguous=False
    while pending:
        ready=sorted(k for k in pending if pending[k]==0)
        if not ready:
            return "cycle", ()
        ambiguous |= len(ready)>1
        chosen=ready[0]
        order.append(chosen)
        del pending[chosen]
        for nxt in links[chosen]:
            pending[nxt]-=1
    return "multiple" if ambiguous else "unique", tuple(order)

for ids, edges, expected in [
    ("ABCD",[("A","B"),("B","C"),("C","D")],("unique",tuple("ABCD"))),
    ("CBDA",[("A","B"),("A","C"),("B","D"),("C","D")],("multiple",tuple("ABCD"))),
    ("ABCD",[("A","B"),("C","D"),("D","C")],("cycle",())),
    ("A",[("A","A")],("cycle",())),
    ("",[],("unique",())),
    ("FECBDA",[("A","B"),("B","D"),("A","C"),("C","E"),("D","F"),("E","F")],("multiple",tuple("ABCDEF"))),
    ("CABD",[("D","A"),("A","C"),("C","B"),("D","B")],("unique",tuple("DACB"))),
    ("ABC",[],("multiple",tuple("ABC"))),
]:
    observed=solve(ids,edges)
    possible=[p for p in permutations(sorted(ids)) if all(p.index(a)<p.index(b) for a,b in edges)]
    oracle=("cycle",()) if not possible else (("multiple" if len(possible)>1 else "unique"),possible[0])
    if observed!=expected or observed!=oracle:
        raise ArithmeticError((observed,expected,oracle))
    print(observed[0], "".join(observed[1]) or "-")
for ids,edges in [("AB",[("A","C")]),("AA",[]),("AB",[("A","B"),("A","B")])]:
    try:
        solve(ids,edges)
    except ValueError:
        print("rejected")
    else:
        raise ArithmeticError("invalid input accepted")
