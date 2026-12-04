"""Offline comparison of artificial schedules, no scheduler or system operations."""
import json
from pathlib import Path


def nat(x):
    return type(x) is int and x>=0


def word(x):
    return type(x) is str and bool(x)


def replay(jobs,ticks,horizon):
    if type(ticks) is not list or len(ticks)!=horizon:
        return "coverage",None
    if not jobs:
        raise ValueError("no paper jobs")
    for name,job in jobs.items():
        if (not word(name) or type(job) is not list or len(job)!=4 or not all(nat(n) for n in job)
                or not job[0]<=job[1]<=horizon or job[2]==0 or job[3]<job[0]):
            raise ValueError("paper job shape")
    remain={k:j[2] for k,j in jobs.items()}
    waits=dict.fromkeys(jobs,0)
    done={}
    for t,owner in enumerate(ticks):
        if owner is not None and (not word(owner) or owner not in jobs):
            raise ValueError("unknown owner")
        ready={k for k,j in jobs.items() if j[1]<=t and remain[k]>0}
        if (owner is None and ready) or (owner is not None and owner not in ready):
            return "illegal",None
        for waiting in ready-{owner}:
            waits[waiting]+=1
        if owner is not None:
            remain[owner]-=1
            if remain[owner]==0:
                done[owner]=t+1
    rows={k:(j[1]-j[0],waits[k],j[2]-remain[k],done.get(k),
             ("unfinished" if k not in done else "on-time" if done[k]<=j[3] else "late"))
          for k,j in jobs.items()}
    aggregate=(len(done),sum(j[2]-remain[k] for k,j in jobs.items()),sum(waits.values()),
               sum(t<=jobs[k][3] for k,t in done.items()))
    return "complete",(rows,aggregate)


def compare(environment,contract,policies,jobs,baseline,candidate):
    if (type(environment) is not list or len(environment)!=3 or not all(word(x) for x in environment)
            or type(contract) is not list or len(contract)!=3 or not word(contract[0]) or not word(contract[2])
            or not nat(contract[1]) or contract[1]==0 or type(policies) is not list or len(policies)!=2
            or not all(word(x) for x in policies) or len(set(policies))!=2):
        raise ValueError("frozen paper plan")
    results=[]
    for role,card,policy in (("baseline",baseline,policies[0]),("candidate",candidate,policies[1])):
        if card["environment"]!=environment or card["contract"]!=contract or card["policy"]!=policy:
            return role+"-contract",None,None
        if card["coverage"] is not True:
            return role+"-coverage",None,None
        results.append(replay(jobs,card["ticks"],contract[1]))
    a,b=results
    return ("paired" if a[1] is not None and b[1] is not None else "unproved",a,b)


def main():
    print(json.dumps(compare(**json.loads(Path(__file__).with_name("cases.json").read_text())),
                     ensure_ascii=False))


if __name__=="__main__":
    main()
