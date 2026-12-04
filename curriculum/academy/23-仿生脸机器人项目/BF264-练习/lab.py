"""BF264: fictional receipts on a common tick, no audio or hardware."""
import argparse
import csv
from pathlib import Path

# Receipt tick is the first inactive tick after the stated activity, not an enqueue ack.
# case: request, audio stop receipt, lip release receipt, verified common clock/current scope
CASES={
 'matched':(4,6,8,True,True),
 'reverse_order':(4,8,6,True,True),
 'audio_overrun':(4,9,7,True,True),
 'lip_overrun':(4,5,10,True,True),
 'missing_lip':(4,6,None,True,True),
 'missing_audio':(4,None,6,True,True),
 'different_clock':(4,6,8,False,True),
 'stale_scope':(4,6,8,True,False),
 'before_request':(4,3,8,True,True),
}
AUDIO_LIMIT=4
LIP_LIMIT=5


def check(request,audio,lip,clock,scope):
    if not clock or not scope:
        return None,None,None,None,'unqualified'
    da=None if audio is None or audio<request else audio-request
    dl=None if lip is None or lip<request else lip-request
    if (audio is not None and audio<request) or (lip is not None and lip<request):
        return da,dl,None,None,'invalid_order'
    if da is None or dl is None:
        return da,dl,None,None,'incomplete_receipts'
    when=max(audio,lip)
    return da,dl,when,lip-audio,('overrun' if da>AUDIO_LIMIT or dl>LIP_LIMIT else 'within_budget')


def run():
    receipts,report=[],[]
    for name,(r,a,l,clock,scope) in CASES.items():
        receipts.append((name,r,a,l,clock,scope,r))
        da,dl,when,skew,status=check(r,a,l,clock,scope)
        report.append((name,da,dl,when,skew,status,r,when is None or r<when))
    if [x[1:6] for x in report]!=[
      (2,4,8,2,'within_budget'),(4,2,8,-2,'within_budget'),
      (5,3,9,-2,'overrun'),(1,6,10,5,'overrun'),
      (2,None,None,None,'incomplete_receipts'),(None,2,None,None,'incomplete_receipts'),
      (None,None,None,None,'unqualified'),(None,None,None,None,'unqualified'),
      (None,4,None,None,'invalid_order')]:
        raise RuntimeError('independent drain points changed')
    return {
     'receipts.csv':('case,interrupt_tick,audio_stop,lip_release,clock_qualified,current_scope,queue_ack',receipts),
     'report.csv':('case,audio_delay,lip_delay,qualified_listen_tick,lip_minus_audio,result,queue_ack_baseline_tick,baseline_unverified_or_early',report),
     'contract.csv':('audio_limit,lip_limit,time_unit',[(AUDIO_LIMIT,LIP_LIMIT,'synthetic_tick')]),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    out=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for name,(h,rows) in out.items():
            with (a.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n'); w.writerow(h.split(',')); w.writerows(rows)
    print('BF264: 9 simulated interruptions; queue ack is not a listening transition')
