"""BF269: synthetic shared-time markers with independent evidence axes."""
import argparse
import csv
from pathlib import Path

# Reference onset, forecast available, draft visual onset, source, shared clock verified.
CASES={
 'predict_and_sync':(28,20,28,'forecast',True),
 'predict_but_late':(28,20,34,'forecast',True),
 'reactive_copy':(28,None,33,'reactive_copy',True),
 'coincident_script':(28,None,28,'fixed_script',True),
 'lead_output':(28,20,24,'forecast',True),
 'forecast_at_target':(28,28,30,'forecast',True),
 'missing_output':(28,20,None,'forecast',True),
 'false_alarm':(None,20,28,'forecast',True),
 'bad_clock':(28,20,28,'forecast',False),
}
TOLERANCE=1


def analyze(target,pred,out,source,clock):
    if not clock:
        return None,None,'unknown_clock','unknown_clock','not_collected'
    lead=target-pred if target is not None and pred is not None and source=='forecast' else None
    delta=out-target if target is not None and out is not None else None
    evidence=('no_reference' if target is None else 'not_forecast' if source!='forecast'
              else 'missing_forecast' if pred is None else 'anticipatory' if lead>0 else 'not_anticipatory')
    phase=('not_pairable' if delta is None else 'near_sync' if abs(delta)<=TOLERANCE
           else 'output_early' if delta<0 else 'output_late')
    return lead,delta,evidence,phase,'not_collected'


def run():
    raw=[];report=[]
    for k,record in CASES.items():
        raw.append((k,*record))
        report.append((k,*analyze(*record)))
    expected=[
        (8,0,'anticipatory','near_sync'),(8,6,'anticipatory','output_late'),
        (None,5,'not_forecast','output_late'),(None,0,'not_forecast','near_sync'),
        (8,-4,'anticipatory','output_early'),(0,2,'not_anticipatory','output_late'),
        (8,None,'anticipatory','not_pairable'),(None,None,'no_reference','not_pairable'),
        (None,None,'unknown_clock','unknown_clock')]
    if [r[1:5] for r in report]!=expected or any(r[5]!='not_collected' for r in report):
        raise RuntimeError('evidence axes regressed')
    return {
      'events.csv':('case,reference_onset,forecast_available,visual_onset,source,clock_verified',raw),
      'report.csv':('case,prediction_lead,output_minus_reference,prediction,timing,experience',report),
      'contract.csv':('unit,sync_abs_tolerance,meaning',[('synthetic_tick',TOLERANCE,'first onset only, not shape or UX')]),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    result=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for name,(header,rows) in result.items():
            with (a.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(header.split(','));w.writerows(rows)
    print('BF269: 9 synthetic cases; prediction, onset alignment, and experience are separate')
