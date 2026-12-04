"""A synthetic episode-local alignment task. Inputs are synthetic only.
All times integer milliseconds. State facts are supplied, not inferred from telemetry.
"""
import collections
import hashlib
import json
from pathlib import Path

def sha(data):
    return hashlib.sha256(data).hexdigest()

def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()

def grouped_split(episodes):
    assigned = {}
    for e in episodes:
        if e['purpose'] != 'lesson':
            continue
        old = assigned.setdefault(e['origin'], e['split'])
        if old != e['split'] or old not in {'train','test'}:
            raise ValueError('split conflict or missing split: '+e['origin'])
    return assigned

def build(source):
    doc = json.loads(source)
    if doc['schema'] != 1: raise ValueError('schema')
    groups = grouped_split(doc['episodes'])
    eps = {e['id']:e for e in doc['episodes']}
    if len(eps) != len(doc['episodes']): raise ValueError('duplicate episode')
    for key in ['frames','states','actions']:
        ids = [(r[0],r[1]) for r in doc[key]]
        if len(set(ids)) != len(ids) or any(ep not in eps for ep,_ in ids):
            raise ValueError('duplicate id or unknown episode')
    by_state = collections.defaultdict(list)
    by_action = collections.defaultdict(list)
    for ep,k,lo,hi,available,pose in doc['states']:
        if not 0 <= lo <= hi <= available: raise ValueError('state evidence cannot arrive before its interval ends')
        by_state[ep].append((k,lo,hi,available,pose))
    for ep,k,t,a in doc['actions']:
        if t < 0: raise ValueError('action time')
        by_action[ep].append((k,t,a))
    rows = []
    excluded = 0
    for ep,f,clk,lo,hi,receipt in doc['frames']:
        e = eps[ep]
        if e['purpose'] != 'lesson':
            excluded += 1; continue
        if not 0 <= lo <= hi: raise ValueError('exposure interval')
        row = dict(episode=ep, frame=f, origin=e['origin'], split=groups[e['origin']],
                   status='unknown', reason=None, state_id=None, pose=None, action_id=None, action=None)
        if clk != e['clock']:
            row['reason'] = 'incomparable_clock'
        elif hi > receipt:
            raise ValueError('receipt before exposure end on same clock')
        else:
            # Only evidence already available by receipt can act as an online feature.
            overlaps = [s for s in by_state[ep] if s[3] <= receipt and s[1] <= hi and lo <= s[2]]
            cover = [s for s in overlaps if s[1] <= lo and hi <= s[2]]
            candidates = [a for a in by_action[ep] if receipt <= a[1] <= receipt+4]
            if not overlaps: row['reason'] = 'no_available_state'
            elif len(cover) != 1 or any(s[4] != cover[0][4] for s in overlaps):
                row['reason'] = 'unresolved_state'
            elif len(candidates) != 1: row['reason'] = 'no_unique_target'
            else:
                s, a = cover[0], candidates[0]
                row.update(status='valid',reason='matched',state_id=s[0],pose=s[4],action_id=a[0],action=a[2])
        rows.append(row)
    rows.sort(key=lambda r:(r['episode'],r['frame']))
    return dict(schema=1, source_sha256=sha(source), rows_sha256=sha(canonical(rows)),
                input_count=len(doc['frames']), excluded_count=excluded,
                counts=dict(sorted(collections.Counter(r['reason'] for r in rows).items())),rows=rows)

def main():
    d=Path(__file__).parent
    print(json.dumps(build((d/'fixture.json').read_bytes()),ensure_ascii=False,sort_keys=True,indent=2))
if __name__=='__main__': main()
