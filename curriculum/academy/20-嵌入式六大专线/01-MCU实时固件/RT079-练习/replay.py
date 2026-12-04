from itertools import product

def replay(snapshot, target, rows):
    g,i,word,valid = snapshot
    if g != 4 or not valid or target < i:
        return 'invalid-checkpoint', None, None
    seen={}
    for era,n,op,x in rows:
        if era!=g or n<=snapshot[1] or n>target:
            continue
        if n in seen:
            if (op,x)!=seen[n]:
                return 'conflict', i, word
            continue
        if n != i+1:
            return 'gap-or-order', i, word
        seen[n]=(op,x)
        i=n
        word = x if op=='set' else word+x
    return ('covered' if i==target else 'incomplete'),i,word

def oracle(snapshot,target,rows):
    epoch,start,word,valid=snapshot
    if (epoch,valid)!=(4,True) or start>target:
        return 'invalid-checkpoint',None,None
    valid_range=set(range(start+1,target+1))
    candidates=[(n,o,x) for g,n,o,x in rows if g==4 and n in valid_range]
    firsts, reasons={},[]
    previous=start
    for j,(n,o,x) in enumerate(candidates):
        if n in firsts:
            if firsts[n][1:]!=(o,x):
                reasons.append((j,'conflict'))
        else:
            if n-previous!=1:
                reasons.append((j,'gap-or-order'))
            previous=n
            firsts[n]=(j,o,x)
    fail, why=min(reasons) if reasons else (len(candidates),None)
    accepted=[(n,o,x) for n,(j,o,x) in firsts.items() if j<fail]
    set_at=max((i for i,(_,o,_) in enumerate(accepted) if o=='set'),default=-1)
    result=(word if set_at==-1 else accepted[set_at][2])+sum(
        x for _,o,x in accepted[set_at+1:] if o=='add')
    frontier=accepted[-1][0] if accepted else start
    return why or ('covered' if frontier==target else 'incomplete'),frontier,result

def check(s,t,rows,want=None):
    a,b=replay(s,t,rows),oracle(s,t,rows)
    if a!=b or (want is not None and a!=want):
        raise RuntimeError((s,t,rows,a,b,want))
    return a

def main():
    S=(4,2,10,True)
    a=(4,3,'add',2)
    b=(4,4,'set',7)
    c=(4,5,'add',-1)
    alt=(4,3,'set',2)
    old=(3,3,'add',90)
    covered=(4,2,'set',12)
    test=[
        (S,2,(),('covered',2,10)),
        (S,5,(a,b,c),('covered',5,6)),
        (S,5,(a,a,b,a,c),('covered',5,6)),
        (S,5,(b,a,c),('gap-or-order',2,10)),
        (S,5,(a,b,alt,c),('conflict',4,7)),
        (S,5,(old,covered,a,b),('incomplete',4,7)),
        (S,4,(a,b,c),('covered',4,7)),
        ((4,2,10,False),5,(a,b,c),('invalid-checkpoint',None,None)),
        ((3,2,10,True),5,(a,b,c),('invalid-checkpoint',None,None)),
        (S,1,(),('invalid-checkpoint',None,None)),
    ]
    for i,(s,t,rows,want) in enumerate(test,1):
        print(i,*check(s,t,rows,want))
    count=0
    for n in range(6):
        for rows in product((a,b,c,alt,old,covered),repeat=n):
            for t in range(2,6):
                got=check(S,t,rows)
                check(S,t,rows+((7,3,'add',98),),got)
                count+=1
    print('exhaustive',count,'with unrelated epoch append; no I/O path')
if __name__=='__main__':
    main()
