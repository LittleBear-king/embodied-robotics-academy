import json
from fractions import Fraction as F
from pathlib import Path

def features(card):
    track=F(card['track'])
    if track<=0: raise ValueError('positive track')
    rows=[]
    for mode, left, right, response in card['samples']:
        l,r,y=map(F,(left,right,response))
        if mode=='arc': rows.append([l/2,r/2,y])
        elif mode=='yaw': rows.append([-l/track,r/track,y])
        else: raise ValueError('unknown observation')
    return rows

def solve(rows):
    a=[list(map(F,row)) for row in rows]
    if any(len(row)!=3 for row in a): raise ValueError('width')
    pivots=[]
    for col in (0,1):
        i=len(pivots)
        k=next((k for k in range(i,len(a)) if a[k][col]),None)
        if k is None: continue
        a[i],a[k]=a[k],a[i]
        p=a[i][col]
        a[i]=[x/p for x in a[i]]
        for j in range(len(a)):
            if i==j: continue
            p=a[j][col]
            a[j]=[x-p*y for x,y in zip(a[j],a[i])]
        pivots.append(col)
    rank=len(pivots)
    if any(not x and not y and z for x,y,z in a):
        return rank,'inconsistent',None
    if rank==2:
        return rank,'unique',tuple(a[i][2] for i in (0,1))
    return rank,'family',None

if __name__=='__main__':
    cases=json.loads(Path(__file__).with_name('cases.json').read_text())
    for name,card in cases.items():
        n,m,r=solve(features(card))
        print(name,n,m,','.join(map(str,r)) if r else '-')
