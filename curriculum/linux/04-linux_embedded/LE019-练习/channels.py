"""Assign only synthetic, explicitly sourced records to observation rows."""
import json
from pathlib import Path

ORIGIN = {
    'loader-transcript': 'loader',
    'early-driver-note': 'early-kernel',
    'regular-console-note': 'kernel-console',
    'login-service-note': 'login-service',
    'unattributed': None,
}


def load_cases():
    return json.loads(Path(__file__).with_name('cases.json').read_text(encoding='utf-8'))


def classify(case):
    observed = {kind: [] for kind in ORIGIN.values() if kind is not None}
    endpoints, unassigned = {}, []
    last = 0
    for event in case['records']:
        seq, source, endpoint = event['seq'], event['source'], event['endpoint']
        if (event['run'] != case['run'] or type(seq) is not int or seq <= last
                or source not in ORIGIN or not isinstance(endpoint, str) or not endpoint
                or not isinstance(event['text'], str)):
            raise ValueError('invalid synthetic source, record or run sequence')
        last = seq
        kind = ORIGIN[source]
        if kind is None:
            unassigned.append(seq)
            continue
        observed[kind].append(seq)
        entries = endpoints.setdefault(endpoint, [])
        if kind not in entries:
            entries.append(kind)
    return dict(observed={k: tuple(v) for k, v in observed.items()},
                not_observed=tuple(k for k, v in observed.items() if not v),
                endpoints={k: tuple(v) for k, v in endpoints.items()},
                unassigned=tuple(unassigned))


if __name__ == '__main__':
    for name, sample in load_cases().items():
        print(name, json.dumps(classify(sample), sort_keys=True))
