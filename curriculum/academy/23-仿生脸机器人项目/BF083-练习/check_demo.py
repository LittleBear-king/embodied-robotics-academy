"""Fixed independent spot checks over exact synthetic ledger."""
from pathlib import Path
import json,sys
T=[0,4,8,12,16,20]
EX={
'steady':(T,None,[0]*6,[4]*5,'1/4',['on_time']*6,([4]*5,'4',4),([4,4,4],'4',4)),
'catchup':([0,16,17,18,19,20],None,[0,12,9,6,3,0],[16,1,1,1,1],'1/4',
           ['on_time','late','late','late','on_time','on_time'],([16,1,1,1,1],'4',16),([1,1,1],'1',1)),
'missing':([0,4,None,12,16,20],None,[0,0,None,0,0,0],[4,None,None,4,4],None,
           ['on_time','on_time','unknown','on_time','on_time','on_time'],([4,4,4],'4',4),([4],'4',4)),
'slow_finish':(T,None,[0]*6,[4]*5,'1/4',['on_time']*2+['late']+['on_time']*3,([4]*5,'4',4),([4,4,4],'4',4)),
'wrong_clock':(T,2,[0,0,None,0,0,0],[4,None,None,4,4],None,
           ['on_time','on_time','unknown','on_time','on_time','on_time'],([4,4,4],'4',4),([4],'4',4))}
def req(ok,why):
    if not ok:raise SystemExit(why)
def main():
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json'
    d=json.loads(p.read_text())
    req((d['lesson'],d['synthetic'],d['runtime_measured'],d['unit'],d['event'],d['deadline_from_release'],
        d['p90_rule'],d['window_policy'],d['windows'])==
        ('BF083',True,False,'paper_tick','start',4,'nearest_rank','both_starts_half_open',
         {'whole':[0,21],'inner':[4,20]}),'contract')
    req(d['cards'].keys()==EX.keys(),'coverage')
    for k,(st,bad,p,g,r,v,whole,inner) in EX.items():
        def met(row):
            x,m,q=row
            return dict(intervals=x,n=len(x),mean=m,p50=1 if k=='catchup' else 4,p90=q,max=q)
        req(d['cards'][k]==dict(rows=[dict(slot=i,planned=t,start=x,finish=x+(7 if k=="slow_finish" and i==2 else 1) if x is not None else None,
                                           clock='other' if i==bad else 'paper') for i,(t,x) in enumerate(zip(T,st))],
             phase=p,gaps=g,span_rate=r,deadline_outcomes=v,metrics={'whole':met(whole),'inner':met(inner)}),k)
    print('BF083: same span rate, 4 vs 16 maximum, and windows/deadlines verified')
if __name__=='__main__':main()
