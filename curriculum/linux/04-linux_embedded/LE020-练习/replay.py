"""Replay a ledger of fixed synthetic evidence; never boot or update."""
import json
from pathlib import Path

HERE = Path(__file__).with_name('fixtures')
STAGES = {
    'selection': ('selection-note', {'slot'}),
    'handoff': ('receiver-note', {'slot', 'image'}),
    'root': ('root-observer', {'root'}),
    'service': ('receipt-observer', {'name', 'version', 'status'}),
}


def load_bundle():
    return tuple(json.loads((HERE / name).read_text(encoding='utf-8'))
                 for name in ('plan.json', 'traces.json'))


def replay(plan, trace):
    if plan.keys() != {'alpha', 'beta'} or trace['intended_slot'] not in plan:
        raise ValueError('unsupported classroom slot declaration')
    evidence, last_seq, last_stage = {}, 0, -1
    for event in trace['events']:
        step, seq = event['step'], event['seq']
        if step not in STAGES or event['run'] != trace['run']:
            raise ValueError('unknown stage or mismatched run')
        source, fields = STAGES[step]
        order = list(STAGES).index(step)
        if (type(seq) is not int or seq <= last_seq or order <= last_stage
                or event['source'] != source or event['value'].keys() != fields
                or any(not isinstance(v, str) or not v for v in event['value'].values())):
            raise ValueError('invalid evidence source, fields or ordering')
        last_seq, last_stage = seq, order
        evidence[step] = dict(seq=seq, source=source, value=dict(event['value']))

    intended = trace['intended_slot']
    picked = evidence.get('selection', {}).get('value', {}).get('slot')
    expected = {'selection': {'slot': intended}}
    if picked in plan:
        role = plan[picked]
        expected.update(handoff={'slot': picked, 'image': role['image']},
                        root={'root': role['root']}, service=role['service'])

    rows = {}
    for step in STAGES:
        if step not in evidence:
            rows[step] = 'not-observed'
        elif step not in expected:
            rows[step] = 'unresolved'
        elif evidence[step]['value'] != expected[step]:
            rows[step] = 'mismatch'
        else:
            rows[step] = 'match'
    first = next((s for s, status in rows.items() if status != 'match'), None)
    return dict(slot=picked, run=trace['run'], rows=rows, expected=expected, evidence=evidence,
                first_gap=first, result='hold' if first else 'complete-in-fixture')


if __name__ == '__main__':
    plan, traces = load_bundle()
    for name, trace in traces.items():
        result = replay(plan, trace)
        print(name, json.dumps(result, sort_keys=True))
