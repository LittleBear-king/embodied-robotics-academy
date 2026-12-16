from collections import Counter
from fractions import Fraction as Q
from itertools import product

SOURCE = (('smooth',0),('smooth',0),('smooth',1),('smooth',0),
          ('speckled',1),('speckled',0))
TARGET = {'smooth':Q(1,4),'speckled':Q(3,4)}
GAP = {'smooth':Q(3,16),'speckled':Q(9,16),'blank':Q(1,4)}

def group(rows,target):
    n=Counter(k for k,_ in rows)
    losses=Counter()
    for k,l in rows:
        losses[k]+=l
    known=sum((q*Q(losses[k],n[k]) for k,q in target.items() if n[k]),Q(0))
    missing=sum((q for k,q in target.items() if not n[k]),Q(0))
    return known,known+missing

def records(rows,target):
    f=[Q(sum(1 for key,_ in rows if key==k),len(rows)) for k,_ in rows]
    weights=[target.get(k,0)/freq for (k,_),freq in zip(rows,f)]
    known=sum((w*l for w,(_,l) in zip(weights,rows)),Q(0))/len(rows)
    covered=sum(weights,Q(0))/len(rows)
    return (known,known+1-covered),weights

def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)

main,weights=records(SOURCE,TARGET)
need(main==group(SOURCE,TARGET)==(Q(7,16),Q(7,16)),'main')
need(sum(weights)**2/sum(w*w for w in weights)==Q(64,19),'weight concentration')
need(group(SOURCE,GAP)==records(SOURCE,GAP)[0]==(Q(21,64),Q(37,64)),'unsupported')
# Same target features, different losses under the target mechanism.
twin0=Q(1,4)*Q(1,4)+Q(3,4)*0
twin1=Q(1,4)*Q(1,4)+Q(3,4)*1
need(twin0==Q(1,16) and twin1==Q(13,16) and twin0<main[0]<twin1,'concept drift')
# A coarsened group passes its overlap test but hides a missing subtype.
coarse=(('smooth',0),('smooth',1))
need(group(coarse,{'smooth':Q(1)})==(Q(1,2),Q(1,2)),'coarse')
fine=(('fine-a',0),('fine-a',1))
need(group(fine,{'fine-a':Q(1,2),'fine-b':Q(1,2)})==(Q(1,4),Q(3,4)),'fine')
n=0
for labels in product((0,1),repeat=6):
    rows=tuple((k,v) for (k,_),v in zip(SOURCE,labels))
    for a,b in product(range(5),repeat=2):
        if a+b>4:
            continue
        q={'smooth':Q(a,4),'speckled':Q(b,4),'blank':Q(4-a-b,4)}
        need(group(rows,q)==records(rows,q)[0],'exact two-path grid')
        n+=1
print('source / transported / ESS:',Q(sum(l for _,l in SOURCE),len(SOURCE)),
      main[0],Q(64,19))
print('unsupported bounds / observational twins:',group(SOURCE,GAP),(twin0,twin1))
print('two-route exact finite cases:',n)
capped=tuple(min(w,1) for w in weights)
need(Q(sum(w for (k,_),w in zip(SOURCE,capped) if k=='speckled'),sum(capped))==Q(4,7),
     'clipping changes target mass')
need(Q(sum(w*v for (_,v),w in zip(SOURCE,capped)),sum(capped))==Q(11,28),
     'clipped estimand')
print('clipped target speckled mass / loss:',Q(4,7),Q(11,28))
