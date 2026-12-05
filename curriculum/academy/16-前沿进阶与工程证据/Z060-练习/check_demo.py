from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,hashlib,sys
def ck(ok,key):
    if not ok: raise SystemExit('reject: '+key)
scope={'kind':'synthetic-paper-only','physical':'not-run-out-of-scope','budget_class':'hard',
       'relaxable':['request_x','request_y'],'configuration':'Z060-paper-v1'}
pol={
 'sum':('1','2','2'),'weight_x':('3','0','2'),'weight_y':('1','2','2'),
 'worst':('2','1','1'),'square':('2','1','2'),'count':('3','0','1'),
 'normalized':('5/3','4/3','2/3'),'lex':('1','2','2'),'scalar_x':('0','2','3')}
rows={'hard_budget':(1,1,3),'hard_nonnegative_y':(0,-1,0),
      'request_x':(-1,0,-3),'request_y':(0,-1,-2),'extra_hard_x':(-1,0,-4)}
def check_proof(proof,allowed):
    ck(set(proof)=={'ids','multipliers','left','right'},'certificate fields')
    ids=proof['ids']
    ck(len(ids)==len(set(ids)) and set(ids)<=set(allowed),'certificate identity')
    w=list(map(F,proof['multipliers']))
    ck(len(w)==len(ids) and all(i>=0 for i in w),'certificate nonnegativity')
    x,y,b=[sum(rows[k][j]*v for k,v in zip(ids,w)) for j in range(3)]
    ck([x,y]==proof['left']==[0,0] and b==proof['right'] and b<0,'strict contradiction')
def valid_o(o):
    ck(set(o)=={'schema','scope','demands','budget','certificates','hard_conflict_point',
                'score_columns','policies','policy_choices','caps','general_example','grid'},'schema fields')
    ck(o['schema']=='Z060.paper.v1' and o['scope']==scope and o['budget']=='3' and o['demands']==['3','2'],'scope and task')
    ck(set(o['certificates'])=={'original','hard_conflict'} and o['hard_conflict_point'] is None,'conflict states')
    check_proof(o['certificates']['original'],('hard_budget','request_x','request_y'))
    check_proof(o['certificates']['hard_conflict'],('hard_budget','extra_hard_x','hard_nonnegative_y'))
    ck(o['score_columns']=='sum weight_x weight_y worst square count normalized x scalar_x'.split(),'score columns')
    ck(set(o['policies'])==set(pol),'policy set')
    for k,(x0,y0,lower_bound) in pol.items():
        x,y=map(F,o['policies'][k]['point'])
        ck(x>=0 and y>=0 and x+y<=3,k+' hard budget')
        u=3-x if x<3 else F(0)
        v=2-y if y<2 else F(0)
        total=u+v
        ck(total>=2 and (x,y)==(F(x0),F(y0)),k+' allocation / deficit lower bound')
        score=(total,total+u,total+v,(total+abs(u-v))/2,u*u+v*v,int(bool(u))+int(bool(v)),max(u/2,v),x,total+3*x)
        index={'sum':0,'weight_x':1,'weight_y':2,'worst':3,'square':4,'count':5,
               'normalized':6,'lex':0,'scalar_x':8}[k]
        ck(score[index]==F(lower_bound),k+' attainment')
        ck(o['policies'][k]==dict(point=[x0,y0],slack=list(map(str,(u,v))),hard=True,original=False,
                                  scores=list(map(str,score))),k+' policy fields')
    ck(o['policy_choices']=={'sum_x_interval':['1','3'],'count_unique':False,
                              'scalar_x_y_interval':['2','3'],'lex_primary':'2'},'tie / lex evidence')
    ck(o['caps']=={'half_one':None,'one_one':['2','1'],'asymmetric_excess':None},'cap cards')
    ck(o['general_example']==['0','1','5','4'],'uneven minimax card')
    codes=[]
    for A,B,C,a,b in product(range(5),range(5),range(9),range(5),range(5)):
        # Integer interval endpoints for this finite comparison; no real-grid generalization.
        feas=any(x+y<=C and x+a>=A and y+b>=B for x in range(C+1) for y in range(C+1))
        codes.append(int(feas))
    scores=[]
    for A,B,C in product(range(5),range(5),range(9)):
        deficits=[(max(0,2*A-x),max(0,2*B-y))
                  for x in range(2*C+1) for y in range(2*C+1-x)]
        # Total and max in half-grid units.
        scores.extend((min(x+y for x,y in deficits)//2,min(max(x,y) for x,y in deficits)))
    ck(o['grid']==[len(codes),sum(codes),hashlib.sha256(bytes(codes)).hexdigest(),
                   hashlib.sha256(bytes(scores)).hexdigest()] and len(codes)==5625,'independent grids')
    print('OK: 2 certificates, 9 policies, 3 cap cards, 5625 feasibility and 225 optimum grid checks')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: check_demo.py REPORT')
    valid_o(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
