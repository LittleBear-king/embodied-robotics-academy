from itertools import product

def machine(rows):
    state='awaiting'
    for g,token in rows:
        if g!=4:
            continue
        if state=='awaiting' and token=='late':
            state='timed-out'
        elif state=='timed-out' and token=='sealed':
            state='evidence-held'
        elif state=='evidence-held' and token=='valid-replay':
            state='under-review'
        elif state=='under-review' and token=='first':
            state='partially-attested'
        elif state=='partially-attested' and token=='second':
            state='ready-for-confirmation'
        elif state=='ready-for-confirmation' and token=='signed':
            state='exercise-confirmed'
        elif state in ('under-review','partially-attested','ready-for-confirmation') and token=='break':
            state='evidence-held'
    return state

def witness(rows):
    names=('awaiting','timed-out','evidence-held','under-review',
           'partially-attested','ready-for-confirmation','exercise-confirmed')
    values=[t for g,t in rows if g==4]
    def after(t,n):
        return next((i for i in range(n+1,len(values)) if values[i]==t),len(values))
    n=-1
    for j,t in enumerate(('late','sealed')):
        n=after(t,n)
        if n==len(values):
            return names[j]
    for k in range(n+1,len(values)+1):
        if k==len(values) or values[k]=='break':
            seen=''.join({'valid-replay':'A','first':'B','second':'C','signed':'D'}.get(t,'')
                         for t in values[n+1:k])
            m=0
            for x in seen:
                if m<4 and x=='ABCD'[m]:
                    m+=1
            if m==4 or k==len(values):
                return names[2+m]
            n=k
    raise RuntimeError('unreachable')

def check(rows,want=None):
    a,b=machine(rows),witness(rows)
    if a!=b or (want is not None and a!=want):
        raise RuntimeError((rows,a,b,want))
    return a

def main():
    full=('late','sealed','valid-replay','first','second','signed')
    cases=[
        ((), 'awaiting'),
        (('late','heartbeat'), 'timed-out'),
        (('late','sealed','heartbeat','signed'), 'evidence-held'),
        (full[:-2], 'partially-attested'),
        (full[:-1], 'ready-for-confirmation'),
        (full,'exercise-confirmed'),
        (('signed',)+full[:-1],'ready-for-confirmation'),
        (full[:-1]+('break','signed'),'evidence-held'),
        (full[:-1]+('break',)+full[2:],'exercise-confirmed'),
        (full+('break',),'exercise-confirmed'),
    ]
    for i,(tokens,want) in enumerate(cases,1):
        print(i,check(tuple((4,t) for t in tokens),want))
    count=0
    pool=tuple((4,t) for t in full+('break','heartbeat')) + ((3,'signed'),)
    for n in range(7):
        for rows in product(pool,repeat=n):
            a=check(rows)
            check(rows+((3,'signed'),),a)
            count+=1
    print('exhaustive',count,'none actuated')
if __name__=='__main__':
    main()
