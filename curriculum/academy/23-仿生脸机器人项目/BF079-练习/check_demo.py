"""Hand-computed independent traces and gates, no generator import."""
from pathlib import Path
import json,sys
MODES=('table','linear','temporal')
EX={
'hold-A':[(0,0,0,(0,0,0)),(2,0,3,(2,2,3)),(-2,2,0,(-2,0,0)),(0,-2,-1,(0,-2,-1))],
'hold-B':[(1,0,1,(1,1,1)),(-1,1,0,(-1,0,0)),(2,-1,3,(2,1,3)),
          (None,2,None,(None,None,None)),(-2,None,-2,(-2,None,None))]}
BUDGETS={'tight':([8,12,1],([],['deadline'],['deadline','memory']),'table'),
         'compact':([10,8,1],(['memory'],[],['deadline','memory']),'linear'),
         'relaxed':([13,24,0],(['quality'],['quality'],[]),'temporal'),
         'too_fast':([5,24,0],(['deadline','quality'],['deadline','quality'],['deadline']),None)}
def req(ok,why):
    if not ok:raise SystemExit(why)
def main():
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    d=json.loads(p.read_text())
    req((d['lesson'],d['synthetic'],d['hardware_measured'],d['time_endpoint'],d['opportunities'],
         d['warm_fixed_overhead'],d['burst_extra'])==( 'BF079',True,False,'paper_ingress_to_result',9,2,4),'meta')
    req(d['holdout'].keys()==EX.keys() and d['budgets'].keys()==BUDGETS.keys(),'coverage')
    for k,rows in EX.items():
        req(d['holdout'][k]==[dict(slot=j,current=x,previous=p,target=y,prediction=dict(zip(MODES,v)),
                                   common=y is not None and None not in v)
                              for j,(x,p,y,v) in enumerate(rows)],k)
    for k,vals in zip(MODES,[(5,0,7,2,4,8,12,'6/7',8),(2,1,5,4,6,10,8,'4/7',7),(8,1,15,7,9,13,24,'0',7)]):
        a,b,c,calc,w,burst,peak,m,own=vals
        req(d['score'][k]==dict(artifact=dict(persistent=a,state=b,scratch=c,compute_ticks=calc),
                                warm=w,burst=burst,peak_memory=peak,mae=m,paired=7,own_scored=own),k)
    for k,(limits,fail,winner) in BUDGETS.items():
        req(d['budgets'][k]==dict(limits=limits,fail=dict(zip(MODES,fail)),chosen=winner),k)
    print('BF079: 3 models, 7 common rows, 4 deployment budgets verified')
if __name__=='__main__':main()
