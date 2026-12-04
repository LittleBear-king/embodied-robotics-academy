"""Offline document+validator for a directional synthetic topology only."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import json
import sys
import unittest


def pairs(rows, description):
    out={}
    for key,*items in rows:
        if type(key) is not str or not key or key in out:
            raise ValueError(description)
        out[key]=tuple(items)
    return out


def one(rows, description):
    return {k:v[0] for k,v in pairs(rows,description).items()}


def demand(plan, name):
    if plan["scope"]!="SYNTHETIC-NO-ENDPOINTS":
        raise ValueError("not an offline synthetic ledger")
    w=plan["window"]
    if not w["id"] or type(w["ticks"]) is not int or w["ticks"]<1 or w["unit"]!="work_per_window":
        raise ValueError("invalid horizon or unit")
    nodes=pairs([[n] for n in plan["nodes"]],"duplicate node")
    ports=pairs(plan["ports"],"duplicate port")
    if any(node not in nodes or kind not in ("tx","rx") for node,kind in ports.values()):
        raise ValueError("bad port")
    transits={tuple(x) for x in plan["transits"]}
    if len(transits)!=len(plan["transits"]):
        raise ValueError("duplicate transit")
    for inp,out in transits:
        if (inp not in ports or out not in ports or ports[inp][0]!=ports[out][0] or
            ports[inp][1]!="rx" or ports[out][1]!="tx"):
            raise ValueError("bad transit")
    cap=one(plan["topologies"][name],"duplicate resource")
    if any(c is not None and (type(c) is not int or c<0) for c in cap.values()):
        raise ValueError("invalid capacity")
    loads={key:0 for key in cap}
    attribution={key:{} for key in cap}
    edges=pairs(plan["edges"],"duplicate edge")
    resolved={}
    mapped=plan["backing"][name]
    if set(mapped)-{label for _,_,label,_ in edges.values()}:
        raise ValueError("unused alias definition")
    for key,(src,dst,label,cost) in edges.items():
        res=mapped.get(label,label)
        if (src not in ports or dst not in ports or ports[src][1]!="tx" or ports[dst][1]!="rx"
            or ports[src][0]==ports[dst][0] or res not in cap or type(cost) is not int or cost<1):
            raise ValueError("bad edge or backing")
        resolved[key]=(src,dst,res,cost)
    for f,(origin,target,chain,n) in pairs(plan["routes"],"duplicate route").items():
        if type(n) is not int or n<0 or not chain or any(k not in resolved for k in chain):
            raise ValueError("invalid demand")
        if resolved[chain[0]][0]!=origin or resolved[chain[-1]][1]!=target:
            raise ValueError("route endpoint mismatch")
        prior=None
        visited={ports[origin][0]}
        for edge in chain:
            src,dst,res,cost=resolved[edge]
            if (prior is not None and (prior,src) not in transits) or ports[dst][0] in visited:
                raise ValueError("undeclared traversal or cycle")
            prior=dst
            visited.add(ports[dst][0])
            loads[res]+=n*cost
            attribution[res][f]=attribution[res].get(f,0)+n*cost
    statuses={key:("UNUSED" if loads[key]==0 else "UNKNOWN" if cap[key] is None else
                 "OVER" if loads[key]>cap[key] else "WITHIN") for key in cap}
    overall=("OVER" if "OVER" in statuses.values() else
             "UNKNOWN" if "UNKNOWN" in statuses.values() else
             "CAPACITY_SCREEN_ONLY")
    return {"cap":cap,"load":loads,"state":statuses,"by_route":attribution,"overall":overall}


def fixture():
    return json.loads(Path(__file__).with_name("topology_cases.json").read_text())


def report():
    p=fixture()
    result={name:demand(p,name) for name in ("shared","split","unknown")}
    q=deepcopy(p)
    q["edges"][0][3]="branchA"
    result["repeated_resource"]=demand(q,"shared")
    return result


class Tests(unittest.TestCase):
    def test_cases(self):
        r=report()
        self.assertEqual(r["shared"]["load"]["shared"],6)
        self.assertEqual(r["shared"]["by_route"]["shared"],{"A":3,"B":3})
        self.assertEqual(r["shared"]["overall"],"OVER")
        self.assertEqual([r["split"]["load"][x] for x in ("left","right")],[3,3])
        self.assertEqual(r["split"]["overall"],"CAPACITY_SCREEN_ONLY")
        self.assertEqual(r["unknown"]["overall"],"UNKNOWN")
        self.assertEqual(r["repeated_resource"]["load"]["shared"],9)
        self.assertEqual(r["repeated_resource"]["by_route"]["shared"],{"A":6,"B":3})

    def test_expanded_work_oracle(self):
        for a,b,c,d,k in product(range(4),range(4),range(1,4),range(1,4),range(6)):
            p=fixture()
            p["routes"][0][-1]=a
            p["routes"][1][-1]=b
            p["edges"][2][-1]=c
            p["edges"][3][-1]=d
            p["topologies"]["shared"][-1][1]=k
            ref=[]
            for name, n, cost in (("A",a,c),("B",b,d)):
                for idx in range(n):
                    ref.extend((name,idx,j) for j in range(cost))
            r=demand(p,"shared")
            self.assertEqual(r["load"]["shared"],len(ref))
            self.assertEqual(r["state"]["shared"],"UNUSED" if not ref else "OVER" if len(ref[k:]) else "WITHIN")

    def test_negative_mutations(self):
        def invalid(path,value):
            p=fixture()
            y=p
            for key in path[:-1]:
                y=y[key]
            y[path[-1]]=value
            with self.assertRaises(ValueError):
                demand(p,"shared")
        for path,value in (
            (["scope"],"OTHER"),(["window","unit"],"items"),
            (["ports",0,2],"rx"),(["ports",1,0],"sa"),
            (["transits",0],["ria","rob"]),(["edges",2,3],"not_mapped"),
            (["routes",0,2],"ria"),(["routes",0,4],True),
            (["routes",0,3],["A1","A0"]),(["topologies","shared",2,1],-1),
        ):
            invalid(path,value)

    def test_order_and_empty_scope(self):
        p=fixture()
        r=demand(p,"shared")
        for key in ("nodes","ports","edges","transits","routes"):
            p[key].reverse()
        self.assertEqual(demand(p,"shared"),r)
        q=fixture()
        for route in q["routes"]:
            route[-1]=0
        self.assertEqual(demand(q,"unknown")["state"]["shared"],"UNUSED")


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
