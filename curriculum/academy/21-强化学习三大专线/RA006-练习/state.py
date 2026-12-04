"""State aliasing witness; matched-action comparison in a synthetic toy task."""
from dataclasses import dataclass,replace
from collections import defaultdict

@dataclass(frozen=True)
class Row:
    run:str; session:str; split:str
    pose:int; history:int; action:int; next_pose:int

def witness(rows,with_history):
    sessions,runs={},set()
    by=defaultdict(set)
    for r in rows:
        if r.run in runs: raise ValueError('duplicate')
        runs.add(r.run)
        if sessions.setdefault(r.session,r.split)!=r.split: raise ValueError('leak')
        if r.history not in (-1,1) or r.action not in (-1,1): raise ValueError('domain')
        k=(r.split,r.pose,r.action,r.history) if with_history else (r.split,r.pose,r.action)
        by[k].add(r.next_pose)
    if not by: raise ValueError('empty')
    return sum(len(ys)>1 for ys in by.values())

def accuracy(rows,action_from_history):
    test=[x for x in rows if x.split=='test']
    pairs=defaultdict(dict)
    for r in test: pairs[r.history][r.action]=r.next_pose
    if not pairs or any(set(p)!=set((-1,1)) for p in pairs.values()):
        raise ValueError('unmatched')
    return sum(p[h if action_from_history else 1]==2 for h,p in pairs.items()),len(pairs)
def main():
    rows=[Row(f'{split}{h}{a}',split,split,1,h,a,2 if a==h else 0)
          for split in ('train','test') for h in (-1,1) for a in (-1,1)]
    assert witness(rows,False)==4 and witness(rows,True)==0
    assert witness(rows[::-1],True)==0
    assert accuracy(rows,False)==(1,2) and accuracy(rows,True)==(2,2)
    for f,why in [(lambda:witness(rows+rows[:1],True),'duplicate'),
                  (lambda:witness(rows+[replace(rows[0],run='bad',split='test')],True),'leak'),
                  (lambda:accuracy(rows[:-1],True),'unmatched')]:
        try: f()
        except ValueError as e: assert str(e)==why
        else: raise AssertionError(why)
    print('ambiguous groups pose/action=4, plus history=0; holdout no-history=1/2, history=2/2; 3 rejects passed')
if __name__=='__main__': main()
