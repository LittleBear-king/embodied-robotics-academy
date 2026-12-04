"""BF259: symbolic presentations, blank questionnaires and fictional validator probes."""
import argparse
import csv
from itertools import permutations
from pathlib import Path

VERSIONS={'short':(0,1,3,1,0),'hold':(0,1,3,3,0),'flat':(0,0,0,0,0)}
QUESTIONS={
 'fit':('在题给的定格任务中，这一轮是否在标记窗维持峰值轮廓？',
        ('fits','does_not_fit','uncertain')),
 'natural':('只看这条符号变化的起落衔接，若按印象判断，它自然吗？',
            ('natural','not_natural','uncertain')),
 'recognize':('不看定格场景说明时，能否辨认标记曾抬起而后返回？',
              ('recognized','not_recognized','uncertain')),
}
# This fixed check list is not human responses; all codes are written by the author.
PROBES={
 'split_constructs':('fits','not_natural','recognized'),
 'unsure_retained':('uncertain','natural','uncertain'),
 'missing_not_unsure':('fits','','recognized'),
 'wrong_axis_value':('recognized','natural','recognized'),
 'invalid_person_claim':('fits','happy_person','recognized'),
 'all_unsure':('uncertain','uncertain','uncertain'),
}


def check(axis,value):
 if not value:return 'unanswered'
 if value not in QUESTIONS[axis][1]:return 'invalid_choice'
 return 'explicit_uncertainty' if value=='uncertain' else 'synthetic_choice'


def run():
    key,order,display,blank,probes,counts=[],[],[],[],[],[]
    for block, names in enumerate(permutations(VERSIONS),1):
        for slot,name in enumerate(names,1):
            token=f'Q{block:02d}{slot}'
            key.append((token,name)); order.append((block,slot,token))
            display.extend((token,t,d) for t,d in enumerate(VERSIONS[name]))
            # Recognition always occurs before revealing the context card.
            blank.extend((token,seq,axis,'hidden' if axis!='fit' else 'revealed','', 'not_collected')
                         for seq,axis in enumerate(('recognize','natural','fit'),1))
    for case, values in PROBES.items():
        states=[check(axis,value) for axis,value in zip(QUESTIONS,values)]
        probes.extend((case,axis,value,state) for axis,value,state in zip(QUESTIONS,values,states))
        counts.append((case, *(states.count(s) for s in ('synthetic_choice','explicit_uncertainty','unanswered','invalid_choice'))))
    if [r[1:] for r in counts]!=[(3,0,0,0),(1,2,0,0),(2,0,1,0),(2,0,0,1),(2,0,0,1),(0,3,0,0)]:
        raise RuntimeError('validator contrast changed')
    if len(blank)!=54 or any(row[4] for row in blank):
        raise RuntimeError('questionnaire must remain empty')
    return {
       'questions.csv':('axis,prompt,choices',[(k,q,';'.join(v)) for k,(q,v) in QUESTIONS.items()]),
       'context.csv':('axis,scene,protected_ticks,meaning',
                      [('fit','fictional_still_frame','2;3','两格均维持峰值三级，非人物感受')]),
       'order.csv':('block,slot,token',order),
       'display.csv':('token,tick,symbolic_height',display),
       'key.csv':('token,version',key),
       'blank-review.csv':('token,sequence,axis,context,answer,status',blank),
       'synthetic-validator.csv':('fictional_probe,axis,assigned_code,status',probes),
       'validator-summary.csv':('fictional_probe,valid_categorical,explicit_uncertain,unanswered,invalid',counts),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    out=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for name,(header,rows) in out.items():
            with (a.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(header.split(','));w.writerows(rows)
    print('BF259: 3 question axes; 18 anonymous slots; 54 blank responses; no ratings')
