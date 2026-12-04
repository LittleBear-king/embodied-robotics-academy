"""Bounded paper registry, not a real map, probe or input loader."""
import json
from itertools import product
from sys import argv

def simulate(rows, cap=2, lifetime=4):
    occupied={}
    generations={}
    last=-1
    output=[]
    for t,action,key,g in rows:
        if type(t) is not int or t<last or type(g) is not int or g<1 or not key:
            raise ValueError("malformed paper step")
        last=t
        item=occupied.get(key)
        if action=="put":
            if item is not None:
                verdict="already_resident"
            elif len(occupied)>=cap:
                verdict="capacity_denied"
            elif g!=generations.get(key,0)+1:
                verdict="wrong_generation"
            else:
                occupied[key]=(g,t+lifetime)
                generations[key]=g
                verdict="stored"
        elif action in ("see","collect","withdraw"):
            if item is None:
                verdict="unknown_key"
            elif item[0]!=g:
                verdict="wrong_generation"
            elif action=="see":
                verdict="expired" if t>=item[1] else "valid"
            elif action=="collect":
                if t<item[1]:
                    verdict="still_valid"
                else:
                    del occupied[key]
                    verdict="reclaimed"
            else:
                del occupied[key]
                verdict="withdrawn"
        else:
            raise ValueError("action")
        output.append([t,verdict,len(occupied),sum(t<expiry for _,expiry in occupied.values())])
    return output

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    rows=[(0,"put","A",1),(1,"put","B",1),(2,"put","C",1),
          (3,"see","A",1),(4,"see","A",1),(4,"put","C",1),(4,"collect","A",1),
          (4,"put","C",1),(4,"withdraw","B",1),(5,"put","A",2),
          (5,"see","A",1),(8,"see","C",1),(8,"collect","C",1)]
    main=simulate(rows)
    need([r[1] for r in main]==["stored","stored","capacity_denied","valid","expired",
            "capacity_denied","reclaimed","stored","withdrawn","stored","wrong_generation",
            "expired","reclaimed"],"manual")
    need(main[4][2:]==[2,1] and main[6][2:]==[1,1] and main[-1][2:]==[1,1],"occupancy")
    grids=0
    for first,ask,reclaim in product(range(3),range(5),(False,True)):
        t=first+ask
        rs=[(first,"put","X",1),(t,"see","X",1)]
        if reclaim:
            rs.append((t,"collect","X",1))
        rs.append((t,"put","Y",1))
        got=simulate(rs,cap=1,lifetime=3)
        expired=ask>=3
        need(got[1][1]==("expired" if expired else "valid"),"time")
        need(got[-1][1]==("stored" if expired and reclaim else "capacity_denied"),"requires reclaim")
        grids+=1
    return {"timeline":main,"grids":grids,"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
