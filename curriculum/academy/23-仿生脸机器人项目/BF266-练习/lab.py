"""BF266: symbolic visual breathing cue, not gas flow, audio, or device control."""
import argparse
import csv
from pathlib import Path

LIP=(2,1,0,0,1,2,1)
CLOSED={2,3}  # independent authorial closure annotation
# requested tick, inclusive deadline, software closure flags
CASES={
 'no_conflict':(1,4,{2,3}),
 'defer':(2,4,{2,3}),
 'expire':(2,3,{2,3}),
 'lost_closure_flag':(2,4,{3}),
 'unqualified':(None,4,{2,3}),
}


def run():
    requests,frames,summary=[],[],[]
    for name,(start,last,flags) in CASES.items():
        requests.append((name,start,last,'symbolic_pulse',start is not None))
        pending=False; transfers=[]
        for t,mouth in enumerate(LIP):
            if t==start:pending=True
            due=pending and t>last
            active=False
            if due:
                pending=False
                state='expired'
            elif pending and t in flags:
                state='yield_closure'
            elif pending:
                active=True
                pending=False
                state='breath_cue'
                transfers.append(t)
            else:
                state='unqualified' if start is None else 'idle'
            naive=(1 if t==start else 0)
            frames.append((name,t,mouth,t in flags,t in CLOSED,state,int(active),mouth+int(active),mouth+naive))
        subset=[r for r in frames if r[0]==name and r[4]]
        formal=sum(r[7]>0 for r in subset)
        naive=sum(r[8]>0 for r in subset)
        blocked=sum(r[0]==name and r[5]=='yield_closure' for r in frames)
        expired=sum(r[0]==name and r[5]=='expired' for r in frames)
        summary.append((name,*([transfers[0]] if transfers else [None]),blocked,expired,formal,naive,
                        'closure_violation' if formal else 'unqualified_request' if start is None
                        else 'expired_cue' if expired else 'closure_check_pass'))
    if [r[1:] for r in summary]!=[(1,0,0,0,0,'closure_check_pass'),
                                  (4,2,0,0,1,'closure_check_pass'),
                                  (None,2,1,0,1,'expired_cue'),
                                  (2,0,0,1,1,'closure_violation'),
                                  (None,0,0,0,0,'unqualified_request')]:
        raise RuntimeError('fixture evidence changed')
    return {
       'requests.csv':('case,requested_tick,deadline,cue,qualified',requests),
       'frames.csv':('case,tick,lip_reference,closure_flag,required_closed,decision,cue_emitted,visible_gap,naive_gap',frames),
       'summary.csv':('case,cue_tick,yield_ticks,expiration,closure_failures,naive_closure_failures,result',summary),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    out=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for name,(header,rows) in out.items():
            with (a.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(header.split(','));w.writerows(rows)
    print('BF266: 5 fictional cue cases; deferred, expired, lost closure, or unqualified')
