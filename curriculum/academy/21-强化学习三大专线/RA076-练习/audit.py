"""Exact integration of synthetic training-score traces, no I/O beyond report."""
from fractions import Fraction as F
from itertools import combinations
import json


def curve(nodes):
    a=tuple((F(x),F(y)) for x,y in nodes)
    if len(a)<2 or any(x1<=x0 for (x0,_),(x1,_) in zip(a,a[1:])):
        raise ValueError("a curve needs strictly increasing observed costs")
    return a


def linear(x,u,y,v,t):
    return u+(v-u)*(t-x)/(y-x)


def integrate(nodes,a,b,mode="linear"):
    nodes=curve(nodes)
    a,b=F(a),F(b)
    if not nodes[0][0]<=a<b<=nodes[-1][0] or mode not in ("linear","left"):
        raise ValueError("need an observed bracket and explicit interpolation rule")
    total=F(0)
    for (x,u),(y,v) in zip(nodes,nodes[1:]):
        l,r=max(a,x),min(b,y)
        if l<r:
            total+=(r-l)*(u if mode=="left" else
                           (linear(x,u,y,v,l)+linear(x,u,y,v,r))/2)
    return total


def value(nodes,t):
    for (x,u),(y,v) in zip(nodes,nodes[1:]):
        if x<=t<=y:
            return linear(x,u,y,v,t)
    raise ValueError("outside observed support")


def identified_bounds(parts,a,b,lo,hi):
    a,b,lo,hi=map(F,(a,b,lo,hi))
    if not a<b or lo>hi:
        raise ValueError("invalid window or score bounds")
    c=tuple(sorted((curve(s) for s in parts),key=lambda z:z[0][0]))
    if any(p[-1][0] > q[0][0] for p,q in zip(c,c[1:])):
        raise ValueError("overlapping ownership of a budget segment")
    total=covered=F(0)
    for part in c:
        left,right=max(a,part[0][0]),min(b,part[-1][0])
        if left<right:
            if any(not lo<=value(part,x)<=hi
                   for x in [left,right]+[x for x,_ in part if left<x<right]):
                raise ValueError("observed segment contradicts score support")
            total+=integrate(part,left,right)
            covered+=right-left
    gap=b-a-covered
    return (total+gap*lo)/(b-a),(total+gap*hi)/(b-a),gap


def middle_four(values):
    if len(values)!=4:
        raise ValueError("this exercise works with four equal curves")
    x=sorted(values)
    return (x[1]+x[2])/2


def integrate_pointwise_iqm(curves,a,b):
    a,b=F(a),F(b)
    cs=[curve(c) for c in curves]
    if len(cs)!=4 or not a<b or any(not c[0][0]<=a<b<=c[-1][0] for c in cs):
        raise ValueError("four complete curves must cover a common window")
    grid=sorted({a,b}|{x for c in cs for x,_ in c if a<x<b})
    total=F(0)
    for l,r in zip(grid,grid[1:]):
        lhs,rhs=[value(c,l) for c in cs],[value(c,r) for c in cs]
        cuts={l,r}
        for i,j in combinations(range(4),2):
            d,e=lhs[i]-lhs[j],rhs[i]-rhs[j]
            if d*e<0:
                cuts.add(l+(r-l)*d/(d-e))
        points=sorted(cuts)
        q=lambda t:middle_four([value(c,t) for c in cs])
        for x,y in zip(points,points[1:]):
            total+=(y-x)*(q(x)+q(y))/2
    return total


def report():
    a,b=[(0,0),(2,8),(8,8),(10,4)],[(0,0),(2,2),(6,4),(10,9)]
    triangle=[(0,0),(4,8),(10,0)]
    redundant=[(0,0),(4,8),(6,F(16,3)),(9,F(4,3)),(10,0)]
    up=[(0,0),(1,10)]
    low=[(0,4),(1,4)]
    cs=[[(0,0),(1,0)],up,[(0,10),(1,0)],[(0,0),(1,0)]]
    out={"early_late_area":(integrate(a,0,10),integrate(b,0,10)),
         "early_late_final":(a[-1][1],b[-1][1]),
         "triangle_same_area":(integrate(triangle,0,10),integrate(redundant,0,10)),
         "triangle_node_means":tuple(sum(y for _,y in t)/F(len(t)) for t in (triangle,redundant)),
         "rule_reverses":(integrate(up,0,1),integrate(low,0,1),integrate(up,0,1,"left")),
         "gap_average_bounds_width":identified_bounds([[(0,4),(4,4)],[(8,4),(10,4)]],0,10,0,10),
         "iqm_of_areas_vs_area_of_iqm":(middle_four([integrate(c,0,1) for c in cs]),
                                      integrate_pointwise_iqm(cs,0,1))}
    return {k:[str(x) for x in v] for k,v in out.items()}


if __name__=="__main__":
    print(json.dumps(report(),ensure_ascii=False,sort_keys=True))
