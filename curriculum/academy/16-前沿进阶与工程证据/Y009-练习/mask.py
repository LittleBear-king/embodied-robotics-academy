from collections import namedtuple
from fractions import Fraction
from itertools import product

Row=namedtuple("Row","exists scoped evidence visible value")
P=Row(False,False,"无",False,455)
E=Row(True,False,"无",False,639)
U=Row(True,True,"缺",False,None)
L=Row(True,True,"有",False,1)
W=Row(True,True,"有",True,0)
C=Row(True,True,"有",True,1)

def aggregate(rows):
    r=k=m=c=0
    for exists,scoped,evidence,visible,value in rows:
        if not exists or not scoped:
            continue
        r+=1
        if evidence!="有" or not visible:
            m+=1
            continue
        if value not in (0,1):
            raise ValueError("计分证据不符二元题设")
        k+=1
        c+=value
    return (r,k,m,c,Fraction(c,k) if k else None,
            (Fraction(c,r),Fraction(c+m,r)) if r else None)

def independent(rows):
    eligible=[i for i,x in enumerate(rows) if x.exists and x.scoped]
    witnesses={i:x.value for i,x in enumerate(rows) if i in eligible and x.visible and x.evidence=="有"}
    unknown=set(eligible)-set(witnesses)
    totals={sum(witnesses.values())+sum(bits) for bits in product((0,1),repeat=len(unknown))}
    n,s=len(eligible),len(witnesses)
    scores={Fraction(total,n) for total in totals} if n else set()
    return (n,s,len(unknown),sum(witnesses.values()),
            Fraction(sum(witnesses.values()),s) if s else None,
            (min(scores),max(scores)) if scores else None)

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    examples=(
      ((C,W,U,P,E),(3,2,1,1,Fraction(1,2),(Fraction(1,3),Fraction(2,3)))),
      ((L,C),(2,1,1,1,1,(Fraction(1,2),1))),
      ((U,L),(2,0,2,0,None,(0,1))),
      ((P,E),(0,0,0,0,None,None)),
      ((W,),(1,1,0,0,0,(0,0))),
      ((C,),(1,1,0,1,1,(1,1))),
      ((),(0,0,0,0,None,None)),
      ((C,P._replace(value=None),E._replace(value=-999)),(1,1,0,1,1,(1,1))),
    )
    for rows,want in examples:
        check(aggregate(rows)==independent(rows)==want,rows)
    count=0
    for rows in product((P,E,U,L,W,C),repeat=4):
        check(aggregate(rows)==independent(rows),rows)
        count+=1
    check(count==1296,count)
    print(f"8 手算锚点、{count} 组合：遮罩归约与未知完成世界独立一致。")
    print("课堂例：可计分 2/应评估 3，已见 1/2，完整比例 [1/3,2/3]；未读真实数据。")

if __name__ == "__main__":
    main()
