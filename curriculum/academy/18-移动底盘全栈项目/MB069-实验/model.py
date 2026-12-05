import json
from pathlib import Path

TERMINAL={'cancelled','deadline','budget','eligible_original','eligible_alternative'}
QUALIFIED={'failed','eligible_original','eligible_alternative'}


def run(deadline,budget,events):
    if deadline<1 or budget<1:
        raise ValueError('positive synthetic limits')
    state='waiting'
    seen=0
    used=0
    history=[]
    for tick,event in enumerate(events,1):
        if state in TERMINAL:
            history.append((state,seen,used))
            continue
        ver,word,fresh,cancel=event if event is not None else (0,'unknown',False,False)
        if cancel:
            state='cancelled'
        elif tick>=deadline:
            state='deadline'
        elif fresh and ver>seen and word in QUALIFIED:
            seen=ver
            if word=='failed':
                used+=1
                state='budget' if used>=budget else 'waiting'
            else:
                state=word
        else:
            state='waiting'
        history.append((state,seen,used))
    return history


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text())


if __name__=='__main__':
    c=load()
    print(json.dumps({k:run(c['deadline'],c['budget'],v) for k,v in c['scenes'].items()},sort_keys=True))
