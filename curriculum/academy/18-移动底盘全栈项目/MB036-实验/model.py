from fractions import Fraction as F
from pathlib import Path
import json

def design(card):
    rows=[]
    for left, right, s, yaw in card:
        l,r=map(F,(left,right))
        p,q=(l+r)/2,(r-l)/2
        if s is not None: rows.append([p,q,F(0),F(s)])
        if yaw is not None: rows.append([2*q,2*p,-F(yaw),F(0)])
    return rows

def reduce(rows):
    a=[list(map(F,row)) for row in rows]
    if any(len(r)!=4 for r in a): raise ValueError('width')
    count=0
    for c in range(3):
        k=next((k for k in range(count,len(a)) if a[k][c]),None)
        if k is None: continue
        a[count],a[k]=a[k],a[count]
        v=a[count][c]
        a[count]=[x/v for x in a[count]]
        for j in range(len(a)):
            if j==count: continue
            v=a[j][c]
            a[j]=[x-v*y for x,y in zip(a[j],a[count])]
        count+=1
    if any(row[:3]==[0,0,0] and row[3] for row in a): return count,'contradiction',None
    if count<3: return count,'family',None
    m,d,b=(row[3] for row in a[:3])
    return count,('unique' if b>0 and m>abs(d) else 'inadmissible'),(m,d,b)

if __name__=='__main__':
    cards=json.loads(Path(__file__).with_name('cases.json').read_text())
    for k,card in cards.items():
        rank,status,value=reduce(design(card))
        print(k,rank,status,','.join(map(str,value)) if value else '-')
