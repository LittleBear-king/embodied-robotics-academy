from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys

methods=('plain','conditional','back')
cards={
 'main':(0,-2,2,[2,2,2,-1,-1,0,0],[0]*7,3,1),
 'mirror':(0,-2,2,[-2,-2,-2,1,1,0,0],[0]*7,3,-1),
 'cross':(1,-2,2,[3,0,0],[0]*3,1,1),
 'offset':(1,-2,2,[0,0],[3,0],0,1),
}
cols=['k','B','I','v','q','u','gap','cut','touch','freeze','take','recalc','I_next']
def one(I,B,v,lo,hi,gamma,method):
    q=B+I
    u=max(lo,min(hi,q))
    gap=u-q
    freeze=method=='conditional' and ((q>=hi and v>0) or (q<=lo and v<0))
    take=0 if freeze else v
    recalc=gamma*gap if method=='back' else 0
    return [B,I,v,q,u,gap,u!=q,u in (lo,hi),freeze,take,recalc,I+take+recalc]
def fmt(x):
    return x if isinstance(x,bool) else str(x)
def card(C,method):
    I,lo,hi,vs,bs,rev,side=C
    rows=[]
    for k,(v,B) in enumerate(zip(vs,bs)):
        row=one(I,B,v,lo,hi,1,method)
        I=row[-1]
        rows.append([k]+row)
    cut=sum(row[7] for row in rows)
    freeze=sum(row[9] for row in rows)
    edge=hi if side==1 else lo
    rel=next((row[0] for row in rows[rev:] if side*(row[5]-edge)<0),None)
    return {'rows':[[r[0]]+list(map(fmt,r[1:])) for r in rows],
            'cuts':cut,'freezes':freeze,'release':rel,'end':str(I)}
def grid():
    count=0
    for I,B,v,limits,g,method in product((-3,-1,F(1,2),0,2,4),(-2,0,1),(-2,0,F(1,2),2),
                                        ((-2,2),(-1,2),(0,0)),(0,F(1,2),1,2),methods):
        lo,hi=limits
        r=one(I,B,v,lo,hi,g,method)
        m=one(-I,-B,-v,-hi,-lo,g,method)
        if not (lo<=r[4]<=hi and r[5]==r[4]-r[3] and r[-1]-I==r[-2]+r[-3]):
            raise SystemExit('balance')
        for j in (0,1,2,3,4,5,9,10,11):
            if m[j]!=-r[j]: raise SystemExit('mirror')
        if m[6:9]!=r[6:9]: raise SystemExit('mirror flags')
        count+=1
    return count
def main():
    if len(sys.argv)!=2: raise SystemExit('usage: lab.py NEW_DIR')
    dst=Path(sys.argv[1])
    report={'schema':'Z054.paper.v1','columns':cols,'grid':grid(),
            'cases':{key:{m:card(c,m) for m in methods} for key,c in cards.items()}}
    dst.mkdir()
    (dst/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
