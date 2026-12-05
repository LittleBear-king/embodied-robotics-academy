from collections import deque
import hashlib
import json
from pathlib import Path


def reveal(contract,name,raw):
    if hashlib.sha256(raw).hexdigest()!=contract[name]:
        raise ValueError('seal mismatch')
    return json.loads(raw)


def known(c,p):
    x,y=p
    return 0<=y<len(c['rows']) and 0<=x<len(c['rows'][y]) and c['rows'][y][x]=='.'


def distance(c):
    a,b=tuple(c['start']),tuple(c['goal'])
    if not known(c,a) or not known(c,b):
        return None
    queue=deque([(a,0)])
    used={a}
    while queue:
        (x,y),cost=queue.popleft()
        if (x,y)==b:
            return cost
        for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if p not in used and known(c,p):
                used.add(p)
                queue.append((p,cost+1))
    return None


def grade(c,answer):
    if c['version']!=answer.get('version') or c['frame']!=answer.get('frame'):
        return 'incomparable_metadata'
    p=answer.get('path')
    best=distance(c)
    if p is None:
        return 'correct_no_path' if best is None else 'missed_existing_path'
    if not p or p[0]!=c['start'] or p[-1]!=c['goal']:
        return 'invalid_endpoints'
    if any(not known(c,q) for q in p):
        return 'unqualified_cell'
    if any(sum(abs(x-y) for x,y in zip(a,b))!=1 for a,b in zip(p,p[1:])):
        return 'nonadjacent_step'
    return 'qualified_optimal' if len(p)-1==best else 'qualified_nonoptimal'


def load():
    root=Path(__file__).parent
    seal=json.loads((root/'contract.json').read_text())
    return seal,*[reveal(seal,n,(root/n).read_bytes()) for n in ('truth.json','proposals.json')]


if __name__=='__main__':
    seal,cases,answers=load()
    print(json.dumps({'seal':seal,'reports':{k:grade(cases[p['case']],p) for k,p in answers.items()}},sort_keys=True))
