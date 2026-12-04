"""BF258: invented review cards and symbolic output receipts, not human research."""
import argparse
import csv
from collections import Counter
from pathlib import Path

# Receipt contains intended bundle and a complete short observed output signature.
X=('F1','0/1/2/1/0')
Y=('F1','0/2/2/1/0')
Z=('F2','0/1/2/1/0')
# card ID, invented collection bucket (not a demographic), repeat, receipt, assigned choice
CASES={
 'same_output_disagreement':(
   ('A','S',0,X,'short'),('A','S',1,X,'short'),
   ('B','S',0,X,'hold'),('B','S',1,X,'hold'),
   ('C','T',0,X,'short'),('D','T',0,X,'hold')),
 'unstable_output':(
   ('A','S',0,X,'short'),('A','S',1,Y,'hold'),
   ('B','S',0,X,'short'),('B','S',1,X,'short')),
 'stable_output_flip':(
   ('A','S',0,X,'short'),('A','S',1,X,'hold'),
   ('B','T',0,X,'hold'),('B','T',1,X,'hold')),
 'missing_receipt':(
   ('A','S',0,X,'short'),('A','S',1,None,'hold'),
   ('B','T',0,X,None)),
 'different_bundle':(
   ('A','S',0,X,'short'),('A','S',1,Z,'hold'),
   ('B','T',0,X,'short'),('B','T',1,X,'short')),
}


def run():
    raw,repeat,report,buckets=[],[],[],[]
    for case, rows in CASES.items():
        cards={}; usable=[]
        for card,bucket,rep,receipt,choice in rows:
            raw.append((case,card,bucket,rep,*(receipt or ('','')),choice))
            cards.setdefault(card,[]).append((rep,receipt,choice,bucket))
            if receipt is not None and receipt[0]=='F1' and choice:
                usable.append((card,bucket,receipt[1],choice))
        reasons=Counter()
        for card,records in cards.items():
            records.sort()
            if len(records)<2: continue
            (_,a,u,_),(_,b,v,_)=records
            status=('missing_receipt' if a is None or b is None else
                    'different_bundle' if a[0]!=b[0] else
                    'unstable_output' if a[1]!=b[1] else
                    'choice_unknown' if u is None or v is None else
                    'choice_flip_same_output' if u!=v else 'consistent_pair')
            repeat.append((case,card,status))
            reasons[status]+=1
        baseline={}
        for card,bucket,sig,choice in usable:
            if sig=='0/1/2/1/0':baseline.setdefault(card,(bucket,choice))
        count=Counter(c for _,c in baseline.values())
        report.append((case,len(rows),len(cards),len(baseline),count['short'],count['hold'],
                       *(reasons[k] for k in ('unstable_output','choice_flip_same_output',
                         'missing_receipt','different_bundle')),'no_population_claim'))
        for b in ('S','T'):
            k=sum(q==b for q,_ in baseline.values())
            buckets.append((case,b,k,'no_population_claim'))
    if report[0][3:6]!=(4,2,2) or [r[6:10] for r in report]!=[
        (0,0,0,0),(1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,0,1)]:
        raise RuntimeError('diagnostic contrast regressed')
    return {
       'cards.csv':('case,card,bucket,repeat,bundle,output_signature,assigned_choice',raw),
       'repeat-audit.csv':('case,card,diagnostic',repeat),
       'summary.csv':('case,events,unique_cards,first_baseline_cards,short,hold,output_changed,choice_flipped,missing_receipt,different_bundle,conclusion',report),
       'buckets.csv':('case,bucket,independent_baseline_cards,interpretation',buckets),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    result=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for name,(header,rows) in result.items():
            with (a.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(header.split(','));w.writerows(rows)
    print('BF258: 5 synthetic cases; variance sources separated; no population claims')
