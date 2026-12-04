from fractions import Fraction as F
from itertools import product


def run(targets,caps,policy):
    if len(targets)!=len(caps) or min(caps,default=0)<0 or policy not in ('plain','guard','back'):
        raise ValueError('invalid replay')
    x=z=F(0)
    rows=[]
    for r,c in zip(targets,caps):
        e=r-x
        p=e+z
        u=max(-c,min(c,p))
        if policy=='plain':
            dz=e/2
        elif policy=='guard':
            dz=F(0) if (p-u)*e>0 else e/2
        else:
            dz=(e+u-p)/2
        y=(x+u)/2
        rows.append((e,p,u,z+dz,y))
        x,z=y,z+dz
    return rows


def oracle(targets,caps,policy):
    # Eliminate the stored integral; recover it only for the output ledger.
    x=F(0)
    p=F(targets[0]) if targets else F(0)
    out=[]
    for i,(r,c) in enumerate(zip(targets,caps)):
        e=r-x
        allowed=abs(p)<=c
        u=p if allowed else c*(1 if p>0 else -1)
        d=e if policy=='plain' else (
            e if allowed or e*u<0 or c==0 and e*p<=0 else 0
        ) if policy=='guard' else e+u-p
        new_integral=p-e+F(d,2)
        xnew=F(x+u,2)
        out.append((e,p,u,new_integral,xnew))
        if i+1<len(targets):
            p=F(targets[i+1])-xnew+new_integral
        x=xnew
    return out


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


if __name__=='__main__':
    table={
        'plain': ((F(271,32),F(31,32)),(F(15,2),1,F(63,64))),
        'guard': ((F(0),F(31,32)),(F(-31,32),F(-31,32),0)),
        'back':  ((F(31,32),F(31,32)),(0,0,F(31,64))),
    }
    r=[4]*5+[0]*5
    for policy,(pre,post) in table.items():
        rows=run(r,[1]*len(r),policy)
        check(rows[4][3:],pre)
        check((rows[5][1],rows[5][2],rows[5][4]),post)
        print(policy,'before=',rows[4][3:],'first after=',post,
              'after speeds=',[str(row[4]) for row in rows[5:]])
    wanted={
        'plain':[F(63,64),F(127,128),F(255,256),F(511,512),F(1023,1024)],
        'guard':[0,F(-31,128),F(-31,128),F(-93,512),F(-31,256)],
        'back':[F(31,64),F(31,128),F(31,256),F(31,512),F(31,1024)],
    }
    for policy,speeds in wanted.items():
        rows=run(r,[1]*len(r),policy)
        check([row[-1] for row in rows[5:]],speeds)
        check(run([-x for x in r],[1]*len(r),policy),
              [tuple(-v for v in row) for row in rows])
    for r,c,p in (([1],[], 'plain'),([1],[-1],'back'),([1],[1],'bad')):
        try:
            run(r,c,p)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid fixture accepted')
    n=0
    for r,c,p in product(product((-3,0,3),repeat=4),
                         product((0,1,4),repeat=4),('plain','guard','back')):
        check(run(r,c,p),oracle(r,c,p))
        n+=1
    print('independent ledgers:',n)
