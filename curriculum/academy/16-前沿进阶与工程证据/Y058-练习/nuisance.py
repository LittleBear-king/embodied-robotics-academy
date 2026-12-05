from fractions import Fraction as F
from itertools import product

def decision(qualified,task,cue):
    if not qualified:return "unresolved"
    return {None:"no-goal","A":"goal-A","B":"goal-B"}[task]

def table_witness(qualified,task,cue):
    approved={(True,"A"):"goal-A",(True,"B"):"goal-B",(True,None):"no-goal"}
    return approved.get((qualified,task),"unresolved")

def flip_count(pairs):
    return sum(a!=b for a,b in pairs)

def factorial(values):
    return (values["A",1]-values["A",0],
            values["B",1]-values["B",0],
            values["B",0]-values["A",0],
            values["B",1]-values["A",1])

def matrix_witness(values):
    coefs=((-1,1,0,0),(0,0,-1,1),(-1,0,1,0),(0,-1,0,1))
    return tuple(sum(a*values[key] for a,key in zip(c,product("AB",(0,1)))) for c in coefs)

def require(ok,why):
    if not ok: raise SystemExit(why)

def main():
    n=0
    cues=("neutral","style-a","style-b")
    for q,t,u,v in product((0,1),(None,"A","B"),cues,cues):
        require(decision(q,t,u)==decision(q,t,v)==table_witness(q,t,u),"semantic projection")
        n+=1
    invariant={(s,i):int(s=="B") for s,i in product("AB",(0,1))}
    shortcut={(s,i):i for s,i in product("AB",(0,1))}
    constant={(s,i):0 for s,i in product("AB",(0,1))}
    base=(("A",0),("B",1))
    crossed=(("A",1),("B",0))
    def acc(v,items):
        return F(sum(v[s,i]==int(s=="B") for s,i in items),len(items))
    check=tuple((acc(v,base),acc(v,crossed),factorial(v)) for v in (invariant,shortcut,constant))
    require(check==((1,1,(0,0,1,1)),(1,0,(1,1,0,0)),
                    (F(1,2),F(1,2),(0,0,0,0))),"paper contrast anchors")
    m=0
    for numbers in product(range(-3,4),repeat=4):
        table=dict(zip(product("AB",(0,1)),numbers))
        require(factorial(table)==matrix_witness(table),"four-cell witness")
        m+=1
    require(flip_count(((1,1),(0,1)))==1,"paired label")
    print("matched, crossed, style at A/B, task at style 0/1:",check)
    print("direct invariance triplets",n,"independent four-cell tables",m)
    print("no-goal and unresolved remain separate; proposals are paper only")
if __name__=="__main__":
    main()
