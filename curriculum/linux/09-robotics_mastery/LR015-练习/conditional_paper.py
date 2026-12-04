import argparse
import itertools
import json
from fractions import Fraction as F


def require(ok,label):
    if not ok:
        raise ValueError(label)


def conditional(a,b):
    i=sum(x and y for x,y in zip(a,b))
    n=sum(b)
    return F(i,n) if n else None


def population(tp,fn,fp,tn):
    truth=[True]*(tp+fn)+[False]*(fp+tn)
    alarms=[True]*tp+[False]*fn+[True]*fp+[False]*tn
    require(len(truth)==len(alarms),"population mismatch")
    return truth,alarms


def checked(table):
    tp,fn,fp,tn=table
    truth,alarm=population(*table)
    frequency=conditional(truth,alarm)
    require(frequency==(F(tp,tp+fp) if tp+fp else None),"counts")
    size=sum(table)
    if tp+fn and fp+tn and tp+fp:
        prior=F(tp+fn,size)
        hit=F(tp,tp+fn)
        false_alarm=F(fp,fp+tn)
        require(hit*prior/(hit*prior+false_alarm*(1-prior))==frequency,"Bayes")
    return frequency


def encode(x):
    return None if x is None else str(x)


def run():
    low=(9,1,99,891); high=(90,10,90,810)
    low_p=checked(low); high_p=checked(high)
    require((low_p,high_p)==(F(1,12),F(1,2)),"base rates")
    tl,al=population(*low); th,ah=population(*high)
    reverse=conditional(al,tl)
    require(reverse==conditional(ah,th)==F(9,10),"same sensitivity")
    require(conditional(al,[not x for x in tl])==conditional(ah,[not x for x in th])==F(1,10),
            "same false positive rate")
    merged=conditional(tl+th,al+ah)
    require(merged==F(99,288)==F(11,32),"weighted mixture")
    require(merged!=F(low_p+high_p,2),"not simple average")
    unknown_range=(F(9,120),F(21,120))
    possible={F(9+j,120) for j in range(13)}
    require((min(possible),max(possible))==unknown_range,"missing reference")
    require(conditional(tl,[x and x for x in al])==low_p,"same alarm repeated")
    hypothetical_iid=F(1,100)*F(9,10)**2/(F(1,100)*F(9,10)**2+F(99,100)*F(1,10)**2)
    require(hypothetical_iid==F(9,20),"independent hypothetical")
    grid=0; undefined=0
    for row in itertools.product(range(5),repeat=4):
        p=checked(row)
        grid+=1
        undefined+=p is None
    require(grid==625 and undefined==25,"domain grid")
    return {"low":encode(low_p),"high":encode(high_p),"reverse":encode(reverse),
            "pooled":encode(merged),"unknown_alarm_bounds":[encode(x) for x in unknown_range],
            "same_repeated":encode(low_p),"hypothetical_independent_repeat":encode(hypothetical_iid),
            "grid":grid,"undefined":undefined,"real_data":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
