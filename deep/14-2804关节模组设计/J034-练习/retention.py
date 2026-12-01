"""Synthetic signed axial retention network; no fastener or part specifications."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q


@dataclass(frozen=True)
class Edge:
    tag: str
    upstream: str
    downstream: str
    gap_um: Q
    compliance_um_per_n: Q
    engaged_evidence: bool = True


def edge(tag,a,b,g,c):
    return Edge(tag,a,b,Q(g),Q(c))


FWD = (
    edge("shaft-shoulder","shaft","inner",1,".002"),
    edge("forward-bearing","inner","outer",2,".006"),
    edge("housing-shoulder","outer","housing",1,".003"),
    edge("housing-base","housing","base",0,".001"),
)
REV = (
    edge("shaft-groove-seat","shaft","retainer",4,".004"),
    edge("retainer-to-inner","retainer","inner",3,".004"),
    edge("reverse-bearing","inner","outer",3,".006"),
    edge("cap-seat","outer","endcap",6,".003"),
    edge("verified-lock-interface","endcap","housing",1,".005"),
    edge("housing-base","housing","base",0,".001"),
)
FIXTURE={1:FWD,-1:REV}


def paths(edges,node="shaft",visited=frozenset()):
    if node == "base":
        return ((),)
    rows=[]
    for e in edges:
        if not e.engaged_evidence or e.upstream!=node:
            continue
        if e.downstream in visited | {node}:
            raise ValueError("circular route not supported by this teaching model")
        rows.extend((e,)+rest for rest in paths(edges,e.downstream,visited|{node}))
    return tuple(rows)


def audit(force, fixture=FIXTURE, travel_um=Q(20)):
    force,travel_um=Q(force),Q(travel_um)
    if travel_um<0:
        raise ValueError("invalid teaching stroke")
    if not force:
        return {"status":"zero_load_path_undetermined"}
    sign=1 if force>0 else -1
    edge_set=fixture[sign]
    if any(e.gap_um<0 or e.compliance_um_per_n<0 for e in edge_set):
        raise ValueError("negative gap/compliance outside toy series model")
    if len({e.tag for e in edge_set})!=len(edge_set):
        raise ValueError("duplicate edge tag")
    routes=paths(edge_set)
    if not routes:
        return {"status":"no_evidenced_route","source_n":force}
    if len(routes)>1:
        return {"status":"needs_branch_compatibility","source_n":force}
    route=routes[0]
    gap=sum(e.gap_um for e in route)
    stretch=abs(force)*sum(e.compliance_um_per_n for e in route)
    displacement=gap+stretch
    return {"status":"within_toy_stroke" if displacement<=travel_um else "beyond_toy_stroke",
            "source_n":force,"support_n":-force,"gap_um":gap,"elastic_um":stretch,
            "signed_travel_um":sign*displacement,"edge_forces":tuple((e,force) for e in route)}


def independently_balance(source,support,edge_forces):
    residual={"shaft":Q(source),"base":Q(support)}
    for e,f in edge_forces:
        # On the upstream body this interface opposes through-flow.
        residual[e.upstream]=residual.get(e.upstream,Q(0))-f
        residual[e.downstream]=residual.get(e.downstream,Q(0))+f
    return residual


if __name__ == "__main__":
    for f in (200,-200):
        r=audit(f)
        print(f,"N",r["status"],"gap",float(r["gap_um"]),
              "elastic",float(r["elastic_um"]),"signed total",float(r["signed_travel_um"]),"um")
        print("path",[e.tag for e,_ in r["edge_forces"]])
        print("balance",independently_balance(r["source_n"],r["support_n"],r["edge_forces"]))
    missing=dict(FIXTURE)
    missing[-1]=tuple(replace(e,engaged_evidence=False) if e.tag=="verified-lock-interface" else e for e in REV)
    print("missing lock",audit(-200,missing))
