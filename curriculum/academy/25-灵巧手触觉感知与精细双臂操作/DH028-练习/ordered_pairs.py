"""Fictional ordered paper rows; no acquisition, devices or I/O."""
from itertools import combinations, product
import json
import numpy as np

def optimum(x,y,tol):
    dp=[[0]*(len(y)+1) for _ in range(len(x)+1)]
    for i,a in enumerate(x,1):
        for j,b in enumerate(y,1):
            dp[i][j]=max(dp[i-1][j],dp[i][j-1],
                         dp[i-1][j-1]+1 if abs(a-b)<=tol else 0)
    return dp[-1][-1]

def alternate(x,y,tol):
    xy=np.abs(np.asarray(x)[:,None]-np.asarray(y)[None,:])<=tol
    for size in range(min(len(x),len(y)),0,-1):
        found=[]
        for a,b in product(combinations(range(len(x)),size),
                           combinations(range(len(y)),size)):
            if xy[a,b].all(): found.append(tuple(zip(a,b)))
        if found: return size,found
    return 0,[()]

def check(ok,msg):
    if not ok: raise RuntimeError(msg)

def main():
    n=0
    for a,b,t in product(combinations(range(6),3),combinations(range(6),3),range(3)):
        n+=1
        check(optimum(a,b,t)==alternate(a,b,t)[0],'cardinality')
    check(optimum((2,4),(0,3),2)==2,'nearest-first counterexample')
    check(alternate((1,),(0,2),1)==(1,[((0,0),),((0,1),)]),'tie' )
    check(alternate((1,3),(0,2,4),1)[0]==2,'skip permitted')
    check(alternate((1,),(3,),1)==(0,[()]),'failure')
    check(alternate((1,),(3,),2)==(1,[((0,0),)]),'threshold equality')
    check(optimum((7,9),(5,8),2)==2,'common translation')
    print(json.dumps({'profiles':n,'controls':6},sort_keys=True))

if __name__=='__main__': main()
