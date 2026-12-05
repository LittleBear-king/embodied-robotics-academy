from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib,json,sys
rows={'hard_budget':((1,1),3),'hard_nonnegative_y':((0,-1),0),
      'request_x':((-1,0),-3),'request_y':((0,-1),-2),
      'extra_hard_x':((-1,0),-4)}
scope={'kind':'synthetic-paper-only','physical':'not-run-out-of-scope','budget_class':'hard',
       'relaxable':['request_x','request_y'],'configuration':'Z060-paper-v1'}
policies={
 'sum':(1,2),'weight_x':(3,0),'weight_y':(1,2),
 'worst':(2,1),'square':(2,1),'count':(3,0),
 'normalized':(F(5,3),F(4,3)),'lex':(1,2),
 'scalar_x':(0,2)}
def certificate(ids):
    left=[sum(rows[i][0][j] for i in ids) for j in range(2)]
    right=sum(rows[i][1] for i in ids)
    if left!=[0,0] or right>=0: raise ValueError('certificate')
    return {'ids':ids,'multipliers':['1']*len(ids),'left':left,'right':right}
def result(p):
    x,y=map(F,p)
    if x<0 or y<0 or x+y>3: raise ValueError('hard budget')
    a,b=max(0,3-x),max(0,2-y)
    return dict(point=list(map(str,(x,y))),slack=list(map(str,(a,b))),
                hard=True, original=(a==b==0),
                scores=list(map(str,(a+b,2*a+b,a+2*b,max(a,b),a*a+b*b,int(a>0)+int(b>0),
                                     max(F(a,2),b),x,a+b+3*x))))
def caps(A,B,C,a,b):
    x,y=max(0,A-a),max(0,B-b)
    return [x,y] if x+y<=C else None
def minimum(A,B,C):
    D=max(0,A+B-C)
    l,r=max(0,D-B),min(A,D)
    s=max(l,min(r,F(D,2)))
    return D,max(s,D-s)
def grid():
    n=good=0
    code=hashlib.sha256()
    for A,B,C,a,b in product(range(5),range(5),range(9),range(5),range(5)):
        ans=caps(A,B,C,a,b)
        code.update(bytes([ans is not None]))
        n+=1
        good+=ans is not None
    p=hashlib.sha256()
    for A,B,C in product(range(5),range(5),range(9)):
        D,M=minimum(A,B,C)
        p.update(bytes([D,int(2*M)]))
    return [n,good,code.hexdigest(),p.hexdigest()]
def main():
    if len(sys.argv)!=2: raise SystemExit('usage: lab.py NEW_DIR')
    dst=Path(sys.argv[1]); dst.mkdir()
    out={'schema':'Z060.paper.v1','scope':scope,'demands':['3','2'],'budget':'3',
         'certificates':{
            'original':certificate(['hard_budget','request_x','request_y']),
            'hard_conflict':certificate(['hard_budget','extra_hard_x','hard_nonnegative_y'])},
         'hard_conflict_point':None,
         'score_columns':'sum weight_x weight_y worst square count normalized x scalar_x'.split(),
         'policies':{k:result(p) for k,p in policies.items()},
         'policy_choices':{'sum_x_interval':['1','3'],'count_unique':False,
                           'scalar_x_y_interval':['2','3'],'lex_primary':'2'},
         'caps':{'half_one':None if caps(3,2,3,F(1,2),1) is None else 'unexpected',
                 'one_one':list(map(str,caps(3,2,3,1,1))),
                 'asymmetric_excess':caps(1,4,3,5,0)},
         'general_example':['0','1','5','4'], 'grid':grid()}
    (dst/'report.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
