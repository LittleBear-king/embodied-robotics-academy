"""Independent hand receipts and reachability; does not import lab.py."""
from pathlib import Path
import json,sys
ED=[['proposal','intent','trajectory'],['reference','trajectory','execution'],
    ['reference','trajectory','diagnostic'],['receipt','execution','diagnostic'],
    ['sample','probe','observation'],['observed','observation','diagnostic']]
def req(ok,why):
    if not ok:raise SystemExit(why)
def main():
    path=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    d=json.loads(path.read_text())
    req((d['lesson'],d['synthetic'],d['ros_executed'])==('BF081',True,False),'scope')
    req(d['ranks']=={'intent':0,'trajectory':1,'execution':2,'probe':2,'observation':3,'diagnostic':4},'ranks')
    req(d['owners']==[row[:2] for row in ED if row[-1]!='diagnostic' or row[0]!='reference']+
        [['status','diagnostic']],'owners')
    req(d['edges']==ED,'edges')
    reach={(x,y) for _,x,y in ED}
    for _ in d['ranks']:
        reach|={(a,dst) for a,b in reach for c,dst in reach if b==c}
    req(all(a!=b for a,b in reach) and ('intent','execution') in reach
        and ('diagnostic','execution') not in reach and ('execution','observation') not in reach,'reachability')
    req(d['checks']=={'clean':[],'second_owner':['writer_count','writer_identity'],
       'intent_shortcut':['unexpected_edge'],'rewired_receipt':['unexpected_edge'],
       'diagnostic_loop':['non_forward','unexpected_edge'],'missing_sample_edge':['missing_edge'],
       'spoofed_observed':['unexpected_edge','missing_edge'],'duplicated_edge':['duplicate_edge']},'negative graphs')
    req(d['events']==[['reference','trajectory',4,0,2],['receipt','execution',4,0,2],['observed','observation',4,0,1],
       ['reference','trajectory',4,1,3],['receipt','execution',4,1,3],['observed','execution',4,1,3],
       ['observed','observation',3,1,3],['reference','trajectory',4,2,4],['observed','observation',4,2,4],
       ['observed','observation',4,0,9]],'events')
    req(d['replay']==dict(event_verdicts=['saved']*5+['wrong_producer','wrong_generation','saved','saved','duplicate'],
             diagnosis=[dict(slot=i,reference=r,receipt=a,observed=o,residual=e) for i,r,a,o,e in (
                         (0,2,2,1,-1),(1,3,3,None,None),(2,4,None,4,0))]),'state evidence')
    print('BF081: six owners/six edges, eight graph cards and ten events verified')
if __name__=='__main__':main()
