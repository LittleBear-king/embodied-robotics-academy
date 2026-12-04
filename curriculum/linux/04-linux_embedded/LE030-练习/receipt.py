import json
from pathlib import Path

BASE = Path(__file__).resolve().parent


def load():
    return {name: json.loads((BASE / (name + '.json')).read_text(encoding='utf-8'))
            for name in ('declaration', 'schematic', 'log', 'handoff')}


def same(row, manifest, *fields):
    return all(row[field] == manifest[field] for field in fields)


def audit(data):
    m, decl, sch = (data[name] for name in ('handoff', 'declaration', 'schematic'))
    if not (same(decl, m, 'board', 'revision', 'tree', 'path') and
            same(sch, m, 'board', 'revision', 'sheet', 'part')):
        return {'decision': 'identity-mismatch'}
    static = []
    for topic in m['static-subjects']:
        d, s = decl['notes'].get(topic), sch['notes'].get(topic)
        state = ('missing-reference' if d is None or s is None else
                 'aligned' if d[1] == s[1] else 'conflict')
        static.append([topic, state, d, s])

    key = [m[k] for k in ('board', 'revision', 'tree', 'round', 'path')]
    valid, excluded = [], []
    for row in data['log']['rows']:
        if row[:5] == key:
            valid.append(row)
        else:
            excluded.append(row[-2])
    observed = []
    for event, expected in m['observations'].items():
        hits = [row[-2:] for row in valid if row[5] == event]
        state = ('missing' if not hits else 'ambiguous' if len(hits) > 1 else
                 'observed' if hits[0][1] == expected else 'different-outcome')
        observed.append([event, state, hits])

    complete = all(r[1] == 'aligned' for r in static) and all(
        r[1] == 'observed' for r in observed)
    return dict(static=static, observed=observed, excluded=excluded,
                decision='document-receipt-only' if complete else 'hold')


if __name__ == '__main__':
    print(json.dumps(audit(load()), indent=2))
