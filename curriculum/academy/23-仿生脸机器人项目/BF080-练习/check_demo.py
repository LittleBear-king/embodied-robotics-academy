"""Independent fixed audit of the paper experiment. No import of generator."""
from hashlib import sha256
import json,sys
from pathlib import Path

def need(ok,why):
    if not ok: raise SystemExit(why)
def main():
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    d=json.loads(p.read_text())
    need((d['lesson'],d['synthetic'],d['human_test'],d['hardware_run'],d['receipt'],d['train_groups'])==
           ('BF080',True,False,False,'offline_candidate_only',['paper-train']),'scope')
    base=[0,1,1,0,0];better=[0,1,2,1,0];worse=[0,0,1,0,0]
    codes={k:{'paper-B':v,'paper-C':[-x for x in v]} for k,v in
           [('K3',base),('P8',better),('N5',worse),('R4',better)]}
    codes['R4']['paper-C'][2]=None
    need(d['blind_packet']==dict(codes=codes,target=codes['P8']),'scores input')
    full=list(range(5)); partial=[0,1,3,4]
    ex={'K3':(2,1,5),'P8':(0,0,5),'N5':(3,2,5),'R4':(0,0,4)}
    s=dict(common={'paper-B':full,'paper-C':partial},
           scores={k:{'paper-B':dict(planned=5,scored=5,own=5,sum_abs=b),
                      'paper-C':dict(planned=5,scored=4,own=n,sum_abs=c)} for k,(b,c,n) in ex.items()})
    need(d['stage1']==s and d['stage1_sha256']==sha256(json.dumps(s,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'frozen blind scores')
    need(d['reveal']=={'K3':'baseline','P8':'improves','N5':'regresses','R4':'missing'},'reveal')
    def row(ids,b,c):return dict(valid=ids,planned=5,baseline_abs=b,candidate_abs=c)
    need(d['pair_audit']=={
           'improves':{'paper-B':row(full,2,0),'paper-C':row(full,2,0)},
           'regresses':{'paper-B':row(full,2,3),'paper-C':row(full,2,3)},
           'missing':{'paper-B':row(full,2,0),'paper-C':row(partial,1,0)}},'matched pairs')
    need(d['decisions']=={'improves':'candidate_paper_only','missing':'keep_baseline_missing',
                          'regresses':'keep_baseline_no_gain'},'decision')
    ev=[[1,0,1,1,0],[1,1,2,3,1],[1,0,2,0,0],[1,2,2,0,1],[2,0,2,0,1],
        [2,1,4,0,1],[2,2,None,0,None],[1,3,1,0,0],[3,0,1,0,0]]
    need(d['fallback_events']==ev,'event identity')
    rr=[('candidate',1,False),('baseline',1,True),('reject_old',None,True),('baseline',1,True),
        ('candidate',2,False),('baseline',1,True),('no_output',None,True),('reject_old',None,True),('candidate',1,False)]
    need(d['fallback']==[dict(epoch=e,slot=i,value=v,route=k,latched=b) for (e,i,*_), (k,v,b) in zip(ev,rr)],'fallback')
    print('BF080: 2 holdout groups, 4 blind codes, 3 decisions and 9 fallback events verified')
if __name__=='__main__':main()
