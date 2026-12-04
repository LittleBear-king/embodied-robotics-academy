"""Synthetic finite tickets only; no BPF, system or network interfaces."""
from itertools import product
from sys import argv
import json

def simulate(steps,capacity=3):
    queue=[]
    used=0
    rows=[]
    attempts=denied=saved=skips=incompatible=0
    accepted=set()
    for action,key,weight,version in steps:
        if action=="offer":
            attempts+=1
            if type(weight) is not int or weight<1 or key in accepted:
                raise ValueError("paper key or size")
            if used+weight>capacity:
                denied+=1
                code="not_reserved"
            else:
                queue.append([key,weight,version,"pending"])
                accepted.add(key)
                used+=weight
                code="reserved"
        elif action in ("commit","discard"):
            found=[q for q in queue if q[0]==key and q[3]=="pending"]
            if len(found)!=1:
                raise ValueError("paper terminal")
            found[0][3]=action
            code=action
        elif action=="read":
            if not queue:
                code="empty"
            elif queue[0][3]=="pending":
                code="waiting_head"
            else:
                _,size,fmt,state=queue.pop(0)
                used-=size
                if state=="discard":
                    skips+=1
                    code="skipped_discard"
                elif fmt!="paper-v2":
                    incompatible+=1
                    code="incompatible"
                else:
                    saved+=1
                    code="readable"
        else:
            raise ValueError("paper action")
        rows.append([code,used])
    return {"timeline":rows,"attempts":attempts,"not_reserved":denied,"readable":saved,
            "skipped_discard":skips,"incompatible":incompatible,
            "remaining":[[q[0],q[3]] for q in queue]}

def report():
    def need(check,label):
        if not check:
            raise ValueError(label)
    def offer(name,size,fmt="paper-v2"):
        return "offer",name,size,fmt
    def action(name,key=""):
        return name,key,0,""
    main=simulate([offer("A",2),offer("B",1),action("commit","B"),action("read"),
                   offer("C",2),action("discard","A"),action("read"),action("read"),
                   offer("C",2,"paper-v1"),action("commit","C"),action("read"),
                   offer("D",1)])
    need([x[0] for x in main["timeline"]]==["reserved","reserved","commit","waiting_head",
          "not_reserved","discard","skipped_discard","readable","reserved","commit","incompatible","reserved"],"example")
    need([main[k] for k in ("attempts","not_reserved","readable","skipped_discard","incompatible")]
         ==[5,1,1,1,1] and main["remaining"]==[["D","pending"]],"balance")
    n=0
    for cap,size,decision in product(range(1,5),range(1,5),("commit","discard",None)):
        steps=[offer("X",size)]
        if decision and size<=cap:
            steps.append(action(decision,"X"))
        steps.append(action("read"))
        got=simulate(steps,capacity=cap)
        expect=("empty" if size>cap else "waiting_head" if not decision else
                "readable" if decision=="commit" else "skipped_discard")
        need(got["timeline"][-1][0]==expect,"capacity vs state")
        n+=1
    return {"main":main,"grids":n,"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
