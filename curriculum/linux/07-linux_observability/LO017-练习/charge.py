"""Synthetic membership and charge records only; no system access."""
import json
from itertools import product
from sys import argv

GROUPS={"A","B"}

def replay(events):
    member={}
    live={}
    seen=set()
    rounds=[]
    tick=-1
    for t, action, who, obj, num in events:
        if type(t) is not int or t<=tick:
            raise ValueError("order")
        tick=t
        if action in ("join","move"):
            if ((action=="join")== (who in member) or obj not in GROUPS
                or type(num) is not int or num!=0 or not who):
                raise ValueError("membership shape")
            member[who]=obj
        elif action=="instantiate":
            if who not in member or not obj or obj in seen or type(num) is not int or num<1:
                raise ValueError("charge shape")
            seen.add(obj)
            live[obj]=(member[who],num)
        elif action=="release":
            if who!="paper-witness" or obj not in live or type(num) is not int or num!=0:
                raise ValueError("release witness")
            del live[obj]
        else:
            raise ValueError("action")
        leaves={g:sum(n for dst,n in live.values() if dst==g) for g in sorted(GROUPS)}
        rounds.append({"membership":dict(sorted(member.items())),"charges":leaves,
                       "root":sum(leaves.values())})
    return rounds

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    cards=[(1,"join","worker@1","A",0),(2,"instantiate","worker@1","old",8),
           (3,"move","worker@1","B",0),(4,"instantiate","worker@1","new",5),
           (5,"release","paper-witness","old",0)]
    series=replay(cards)
    manual=[("A",0,0,0),("A",8,0,8),("B",8,0,8),("B",8,5,13),("B",0,5,5)]
    need([(x["membership"]["worker@1"],x["charges"]["A"],x["charges"]["B"],x["root"])
          for x in series]==manual,"manual")
    cases=[[(1,"move","worker@2","B",0)], [(1,"join","worker@1","C",0)],
           [cards[1]], cards[:2]+[(3,"instantiate","worker@1","old",1)],
           cards[:1]+[(2,"instantiate","worker@1","bad",True)],
           cards[:3]+[(4,"release","worker@1","old",0)],
           cards[:1]+[(2,"join","worker@1","B",0)],
           cards[:2]+[(2,"move","worker@1","B",0)],
           cards+[(6,"release","paper-witness","old",0)],
           cards+[(6,"instantiate","worker@1","old",8)]]
    denied=0
    for c in cases:
        try:
            replay(c)
        except ValueError:
            denied+=1
    need(denied==len(cases),"negative")
    grid=0
    for a,b,flip,drop in product(range(1,7),range(1,7),range(2),range(2)):
        x,y=("B","A") if flip else ("A","B")
        rows=[(1,"join","s@1",x,0),(2,"instantiate","s@1","o",a),
              (3,"move","s@1",y,0),(4,"instantiate","s@1","n",b)]
        if drop:
            rows.append((5,"release","paper-witness","o",0))
        data=replay(rows)
        need(data[1]["charges"]==data[2]["charges"],"migration changes no charge")
        end=data[-1]
        need(end["charges"]=={x:0 if drop else a,y:b},"leaf oracle")
        need(end["root"]==(0 if drop else a)+b,"root oracle")
        grid+=1
    return {"series":series,"negative":denied,"grids":grid,"mode":"synthetic-only"}

if __name__ == "__main__":
    if argv[1:] != ["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
