import json
from pathlib import Path

BASE = Path(__file__).resolve().parent


def load():
    return json.loads((BASE/'replay.json').read_text(encoding='utf-8'))


def audit(identity, row):
    if row['identity'] != identity:
        return {'status':'identity-mismatch','edges':[],'endpoint':None}
    mode = row['start']
    if mode not in ('user','kernel'):
        return {'status':'unknown-start','edges':[],'endpoint':None}
    stack, edges = [], []
    for event, key in row['events']:
        previous = mode
        if event == 'wrapper' and mode == 'user':
            pass
        elif event == 'enter-call' and mode == 'user':
            stack.append(('call',key,mode))
            mode = 'kernel'
        elif event == 'enter-irq':
            stack.append(('irq',key,mode))
            mode = 'kernel'
        elif (event in ('exit-call','exit-irq') and stack
              and stack[-1][:2] == (event[5:],key)):
            mode = stack.pop()[2]
        else:
            return {'status':'event-conflict','edges':edges,'endpoint':None}
        edges.append([event,key,previous,mode])
    return {'status':'open-boundary' if stack else 'closed-window',
            'edges':edges,'endpoint':None if stack else mode}


if __name__ == '__main__':
    d = load()
    for name, (start, events) in d['cases'].items():
        row = dict(identity=d['identity'],start=start,events=events)
        print(name, json.dumps(audit(d['identity'],row)))
