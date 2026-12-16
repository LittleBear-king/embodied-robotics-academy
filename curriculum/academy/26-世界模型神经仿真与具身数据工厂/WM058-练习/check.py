from itertools import combinations, product

NODES=tuple('abcdefgh')
ANCHOR=(('a','b'),('c','d'),('e','f'))
SUSPECT=(('b','c'),('d','e'))
LABELS=dict(zip(NODES,(1,1,0,0,1,0,1,0)))

def components(nodes,edges):
    adjacent={v:set() for v in nodes}
    for a,b in edges:
        adjacent[a].add(b)
        adjacent[b].add(a)
    todo=set(nodes)
    result=[]
    while todo:
        start=min(todo)
        stack=[start]
        group={start}
        while stack:
            for w in adjacent[stack.pop()]-group:
                group.add(w)
                stack.append(w)
        todo-=group
        result.append(tuple(sorted(group)))
    return tuple(result)

def graph_closure(nodes,edges):
    yes={(v,v) for v in nodes}
    for a,b in edges:
        yes.update(((a,b),(b,a)))
    for k in nodes:
        for a in nodes:
            for b in nodes:
                if (a,k) in yes and (k,b) in yes:
                    yes.add((a,b))
    return {tuple(v for v in nodes if (u,v) in yes) for u in nodes}

def subsets_by_groups(groups,labels,n,p):
    result=set()
    for use in product((0,1),repeat=len(groups)):
        picked=tuple(sorted(v for g,t in zip(groups,use) if t for v in g))
        if len(picked)==n and sum(labels[v] for v in picked)==p:
            result.add(picked)
    return result

def subsets_by_edges(nodes, edges,labels,n,p):
    return {c for c in combinations(nodes,n) if sum(labels[v] for v in c)==p
            and all((a in c)==(b in c) for a,b in edges)}

def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)

a=components(NODES,ANCHOR)
b=components(NODES,ANCHOR+SUSPECT)
need(set(a)==graph_closure(NODES,ANCHOR),'anchor graph')
need(set(b)==graph_closure(NODES,ANCHOR+SUSPECT),'strict graph')
need(tuple(map(len,a))==(2,2,2,1,1) and tuple(map(len,b))==(6,1,1),'merge drift')
sol=subsets_by_groups(a,LABELS,4,2)
need(sol==subsets_by_edges(NODES,ANCHOR,LABELS,4,2)=={tuple('abcd'),tuple('efgh')},'exact stratification')
need(not subsets_by_groups(b,LABELS,4,2) and
     not subsets_by_edges(NODES,ANCHOR+SUSPECT,LABELS,4,2),'infeasible joint constraints')
row_choice=tuple('aceh')
need(len(row_choice)==4 and sum(LABELS[i] for i in row_choice)==2
     and row_choice not in sol,'row stratification leaks originals')
need(any((x in sol0)!=(y in sol0) for x,y in SUSPECT for sol0 in sol),
     'unresolved suspicion remains reportable')
nodes=NODES[:4]
edges=tuple(combinations(nodes,2))
verified=0
for keep in product((0,1),repeat=len(edges)):
    graph=tuple(e for e,k in zip(edges,keep) if k)
    pieces=components(nodes,graph)
    need(set(pieces)==graph_closure(nodes,graph),'exhaustive components')
    for y in product((0,1),repeat=4):
        labels=dict(zip(nodes,y))
        for n in range(5):
            for p in range(n+1):
                need(subsets_by_groups(pieces,labels,n,p)
                     ==subsets_by_edges(nodes,graph,labels,n,p),'exhaustive grouped splits')
                verified+=1
print('anchor / conservative sizes:',list(map(len,a)),list(map(len,b)))
print('exact feasible test sides:',sorted(''.join(g) for g in sol))
print('four-node graphs / split cases:',2**len(edges),verified)
for bridge, expected in ((SUSPECT[:1],sol),(SUSPECT[1:],set())):
    edges=ANCHOR+bridge
    got=subsets_by_groups(components(NODES,edges),LABELS,4,2)
    need(got==subsets_by_edges(NODES,edges,LABELS,4,2)==expected,'single-edge sensitivity')
def groups_on_side(side):
    return sum(set(g)<=set(side) for g in a)
need({side for side in sol if groups_on_side(side)>=3}=={tuple('efgh')},
     'paper balance cannot replace source balance')
print('source blocks on valid sides:', [( ''.join(side),groups_on_side(side)) for side in sorted(sol)])
