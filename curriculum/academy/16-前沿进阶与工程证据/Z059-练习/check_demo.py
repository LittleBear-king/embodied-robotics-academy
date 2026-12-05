from fractions import Fraction as F
from itertools import product,combinations
from pathlib import Path
import json,sys,hashlib
rows={'A':((-1,0,0),-1),'B':((0,-1,0),-1),'C':((1,1,0),1),
      'D':((0,0,-1),-1),'E':((0,0,1),0)}
paths={
 'reachable':(0,[(0,2),(0,4),(0,5)],3,['0','1','2','3'],None),
 'deadline':(0,[(0,2),(0,4),(0,5)],4,None,3),
 'bottleneck':(0,[(0,0),(0,4),(0,5)],3,None,3),
 'half':(0,[(F(1,2),F(1,2)),(0,3),(0,5)],F(5,2),['0','1/2','3/2','5/2'],None),
 'early_empty':(0,[(2,2),(0,4),(0,5)],3,None,1),
 'nonmax_witness':(0,[(0,2),(0,4),(0,5)],1,['0','0','0','1'],None),
}
choices=[(F(0),F(0)),(F(0),F(1)),(F(1,2),F(3,2)),(F(1),F(2)),(F(0),F(3))]
goals=[F(0),F(1,2),F(1),F(2),F(3),F(7,2)]
def ck(ok,key):
    if not ok: raise SystemExit('reject: '+key)
def is_witness(k,w):
    return len(w)==3 and all(sum(a*x for a,x in zip(rows[t][0],w))<=rows[t][1] for t in k)
def verify_cert(all_ids,c):
    ck(set(c)=={'ids','weights','left','right'} and all(t in all_ids for t in c['ids']),'certificate rows')
    lam=list(map(F,c['weights']))
    ck(len(lam)==len(c['ids']) and len(set(c['ids']))==len(lam) and all(w>=0 for w in lam),'weights')
    left=[sum(w*rows[t][0][j] for t,w in zip(c['ids'],lam)) for j in range(3)]
    rhs=sum(w*rows[t][1] for t,w in zip(c['ids'],lam))
    ck(left==c['left']==[0,0,0] and rhs==c['right'] and rhs<0,'cancellation')
def enumerate_history(start,bounds,goal):
    bag={(F(start),)}
    intervals=[[str(F(start)),str(F(start))]]
    empty=None
    for k,(l,h) in enumerate(bounds,1):
        # Keep every prefix, not just extremes; increments {0,1/2,1}.
        bag={pref+(pref[-1]+d,) for pref in bag for d in (F(0),F(1,2),F(1))
             if l<=pref[-1]+d<=h and (k<len(bounds) or pref[-1]+d==goal)}
        if not bag:
            empty=empty or k
            intervals.append(None)
        else:
            last=[p[-1] for p in bag]
            intervals.append([str(min(last)),str(max(last))])
    return intervals,bag,empty
def validate(o):
    ck(set(o)=={'schema','paths','subsets','cores','soft','grid'} and o['schema']=='Z059.paper.v1','schema')
    table=o['subsets']; keys=[''.join(s) for n in range(6) for s in combinations(rows,n)]
    ck(set(table)==set(keys),'all subsets')
    no=[]
    for key in keys:
        entry=table[key]
        ck(set(entry)=={'witness','certificate'},'subset fields')
        if entry['witness'] is None:
            verify_cert(key,entry['certificate'])
            no.append(key)
        else:
            ck(entry['certificate'] is None and is_witness(key,list(map(F,entry['witness']))),'witness '+key)
    small=[a for a in no if not any(set(b)<set(a) for b in no)]
    ck(set(small)==set(o['cores'])=={'ABC','DE'},'irreducible conflict groups')
    ck(set(o['paths'])==set(paths),'path cases')
    for k,(s,b,g,w,e) in paths.items():
        intervals,bag,empty=enumerate_history(s,b,g)
        ck(e==empty,k+' first empty')
        rec=o['paths'][k]
        ck(rec==dict(intervals=intervals,witness=w,first_empty=e),k+' summary')
        ck(not bag if w is None else tuple(map(F,w)) in bag,k+' witness path')
    ca=[0,0,0]
    codes=[]
    for start,bounds,g in product((F(0),F(1,2),F(1)),product(choices,repeat=3),goals):
        _,bag,e=enumerate_history(start,bounds,g)
        ca[0]+=1
        ca[1]+=bool(bag)
        ca[2]+=e or 0
        codes.append(e or 0)
    ck(ca+[hashlib.sha256(bytes(codes)).hexdigest()]==o['grid'] and ca[0]==2250,'grid')
    ck(o['soft']=={'sum':'1','sum_examples':[['1','0'],['0','1']],
       'max':'1/2','max_point':['1/2','1/2'],'original_feasible':False},'relaxation limit')
    for v in o['soft']['sum_examples']+[o['soft']['max_point']]:
        x,y=map(F,v)
        ck(x>=0 and y>=0 and x+y==1 and (1-x)+(1-y)==1,'hard budget and lower bound')
    print(f'OK: 32 exact linear subsets, 2 irreducible conflicts, 6 hand paths, {ca[0]} grid path checks')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: check_demo.py REPORT')
    validate(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
