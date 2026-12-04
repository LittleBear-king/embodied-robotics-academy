"""In-memory educational witness for holdout roles, no external service access."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations,product
import json


def snapshot(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":"),
                             allow_nan=False).encode("utf-8")).hexdigest()


def lineage(graph,ids):
    """Graph edges represent protected parent/dependence relations, not public factors."""
    paths=set()
    def visit(name,ancestors):
        if name not in graph or graph[name] is None or name in ancestors:
            raise ValueError("unresolved lineage")
        if name in paths:
            return
        for parent in graph[name]:
            visit(parent,ancestors|{name})
        paths.add(name)
    for name in ids:
        visit(name,set())
    return paths


def separation(graph,dev,outer):
    if not dev or not outer:
        return "unknown-empty",()
    try:
        left,right=lineage(graph,dev),lineage(graph,outer)
    except ValueError:
        return "unknown-lineage",()
    aliases=tuple(sorted(left&right))
    return ("overlap",aliases) if aliases else ("declared-disjoint",())


def use_events(events):
    """Each holdout may issue one result for one already frozen, named snapshot."""
    frozen={}
    exposed=set()
    logged=[]
    last=-1
    for time,kind,pool,digest in events:
        if type(time) is not int or time<=last:
            return "invalid-order",tuple(logged)
        last=time
        if not isinstance(digest,str) or len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):
            return "invalid-snapshot",tuple(logged)
        if kind=="freeze":
            if pool in exposed:
                return "already-exposed",tuple(logged)
            if pool in frozen:
                return "prior-final-freeze",tuple(logged)
            frozen[pool]=digest
        elif kind=="evaluate":
            if pool not in frozen or frozen[pool]!=digest or pool in exposed:
                return "unbound-or-repeat",tuple(logged)
            exposed.add(pool)
            logged.append(pool)
        elif kind=="diagnose":
            if pool not in exposed:
                return "premature-diagnostic",tuple(logged)
            if frozen[pool]!=digest:
                return "diagnostic-snapshot-mismatch",tuple(logged)
        else:
            return "unknown-event",tuple(logged)
    return "recorded",tuple(logged)


def score(labels,known_ids,check_ids):
    if not check_ids:
        raise ValueError("a nonempty outer set is required")
    lookup={i//2:labels[i//2] for i in known_ids}
    return F(sum(lookup.get(i//2,0)==labels[i//2] for i in check_ids),len(check_ids))


def row_and_group(n=4):
    if n!=4:
        raise ValueError("fixed 8-row demonstration")
    ids=set(range(8))
    row=list(combinations(range(8),4))
    grouped=[tuple(i for g in pair for i in (2*g,2*g+1))
             for pair in combinations(range(4),2)]
    actual=[]
    for splits in (row,grouped):
        probes=[score(y,a,ids-set(a)) for a in splits for y in product((0,1),repeat=4)]
        actual.append((sum(probes)/len(probes),len(probes)))
    return actual


def one_bit(k):
    if not 1<=k<=12:
        raise ValueError("bounded synthetic query count")
    n=z=w=0
    for decisions in product((0,1),repeat=k):
        for independent in (0,1):
            # Select first passing candidate, or the last queried one if all failed.
            pick=next((i for i,v in enumerate(decisions) if v),k-1)
            n+=1
            z+=decisions[pick]
            w+=independent
    return F(z,n),F(w,n),n


def report():
    graph={"batch":(),"a":("batch",),"b":("batch",),"c":(),"d":("c",),"clean":()}
    old,new=(snapshot({"metric":i,"config":"A"}) for i in ("fixed","revised"))
    good=[(1,"freeze","H1",old),(2,"evaluate","H1",old)]
    row,group=row_and_group()
    bit=one_bit(4)
    return {
        "split_row_vs_parent": [[str(row[0]),row[1]],[str(group[0]),group[1]]],
        "one_bit_four_queries_published_fresh_cases":[str(x) for x in bit],
        "disjoint_row_ids_shared_parent":separation(graph,["a"],["b"]),
        "missing_source_is_unknown":separation(graph,["a"],["missing"]),
        "different_parent_declaration":separation(graph,["a"],["d"]),
        "record_valid":use_events(good),
        "changed_snapshot_rejected":use_events([good[0],(2,"evaluate","H1",new)]),
        "spent_pool_after_diagnostic":use_events(good+[(3,"diagnose","H1",old),(4,"freeze","H1",new)]),
        "new_pool_after_diagnostic":use_events(good+[(3,"diagnose","H1",old),(4,"freeze","H2",new),(5,"evaluate","H2",new)]),
        "scope":"synthetic in-memory lineage and protocol witness; no real controls or services",
    }


if __name__=="__main__":
    print(json.dumps(report(),ensure_ascii=False,sort_keys=True))
