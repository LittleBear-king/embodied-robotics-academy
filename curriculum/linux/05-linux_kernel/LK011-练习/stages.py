from copy import deepcopy
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
PLAN = (('firmware-seen','firmware'), ('selected','manager'), ('loaded','manager'),
        ('transfer','manager'), ('loader-entry','loader'))


def load():
    return json.loads((BASE/'trace.json').read_text(encoding='utf-8'))


def fixture(doc,name):
    delta = doc['cases'][name]
    rows = [[doc['key'][:], *row] for row in deepcopy(doc['base'])]
    for row in rows[:]:
        if row[-1] == delta.get('drop'):
            rows.remove(row)
        if row[-1] == delta.get('foreign'):
            row[0][3] = 'round-2'
        if row[-1] == delta.get('fail'):
            row[-2] = 'failed'
            if delta.get('drop_later'):
                rows = [r for r in rows if r[1] <= row[1]]
        if row[-1] == delta.get('move'):
            row[1] = delta['position']
        if row[-1] == delta.get('producer'):
            row[3] = delta['as']
        if row[-1] == delta.get('duplicate'):
            copy = deepcopy(row)
            copy[-1] += '-copy'
            rows.append(copy)
    return rows


def audit(key, rows):
    accepted, excluded = [], []
    for owner, tick, stage, producer, value, location in rows:
        if owner != key or (stage,producer) not in PLAN:
            excluded.append(location)
        else:
            accepted.append((tick,stage,value,location))
    last = -1
    prefix = []
    for stage, _ in PLAN:
        hits = [r for r in accepted if r[1] == stage]
        if not hits:
            return ['missing:'+stage,prefix,excluded]
        if len(hits) != 1:
            return ['ambiguous:'+stage,prefix,excluded]
        seq, _, value, location = hits[0]
        if seq <= last:
            return ['sequence-conflict:'+stage,prefix,excluded]
        if value != 'seen':
            return ['reported-'+value+':'+stage,prefix,excluded]
        last = seq
        prefix.append(location)
    return ['paper-loader-entry-confirmed-only',prefix,excluded]


if __name__ == '__main__':
    d=load()
    for name in d['cases']:
        print(name,json.dumps(audit(d['key'],fixture(d,name))))
