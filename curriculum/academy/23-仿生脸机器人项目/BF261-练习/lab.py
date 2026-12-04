"""BF261: fictional text turns and nod event receipts; does not read or play media."""
import argparse
import csv
from pathlib import Path

# Semi-open ticks; contract labels are independently stipulated, not inferred from people.
WINDOWS=(
 ('phrase_a',0,4,'protected','虚构说明：先把方格移到标线旁'),
 ('ack_a',4,6,'ack_window','作者标一处简短反馈空档'),
 ('phrase_b',6,10,'protected','虚构说明：下一格留给蓝色标记'),
 ('ack_b',10,12,'ack_window','作者标第二处简短反馈空档'),
 ('reply',12,15,'own_turn','虚构回应：收到两项安排'),
)
# Planned start and recorded active interval; same two planned starts in every primary comparison.
RUNS={
 'listening':((4,4,5),(10,10,11)),
 'random_phase_baseline':((2,2,3),(8,8,9)),
 'end_boundary':((6,6,7),(12,12,13)),
 'spills':((5,5,7),(11,11,13)),
 'lagged_receipt':((4,6,7),(10,12,13)),
 'missing_receipt':((4,4,5),(10,None,None)),
}


def run():
    events,summaries=[],[]
    windows=[(k,a,b) for k,a,b,kind,_ in WINDOWS if kind=='ack_window']
    for name,plan in RUNS.items():
        covered=set(); counts={'inside':0,'outside':0,'unknown':0}
        for j,(wanted,start,end) in enumerate(plan):
            planned=next((k for k,a,b in windows if a<=wanted<b),'')
            actual=''
            if start is None or end is None or end<=start:
                verdict='unknown'
            else:
                actual=next((k for k,a,b in windows if a<=start and end<=b),'')
                verdict='inside' if actual else 'outside'
            if actual: covered.add(actual)
            counts[verdict]+=1
            events.append((name,j,wanted,start,end,planned,actual,verdict))
        summaries.append((name,len(plan),counts['inside'],counts['outside'],counts['unknown'],
                          len(covered),len(windows)-len(covered),
                          'timing_match' if len(covered)==len(windows) and counts['inside']==len(plan) else 'hold'))
    if [s[2:] for s in summaries]!=[(2,0,0,2,0,'timing_match'),
                                   (0,2,0,0,2,'hold'),(0,2,0,0,2,'hold'),
                                   (0,2,0,0,2,'hold'),(0,2,0,0,2,'hold'),
                                   (1,0,1,1,1,'hold')]:
        raise RuntimeError('timing evidence changed')
    return {
      'dialogue.csv':('stage,start,end,rule,script_note',WINDOWS),
      'events.csv':('case,event,planned_start,observed_start,observed_end,planned_window,observed_window,timing_status',events),
      'summary.csv':('case,events,inside,outside,unknown,covered_windows,uncovered_windows,status',summaries),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    out=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for name,(header,rows) in out.items():
            with (a.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(header.split(','));w.writerows(rows)
    print('BF261: one fictional dialogue, 6 two-event drafts; only listening matches timing')
