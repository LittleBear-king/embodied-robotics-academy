"""Reconstruct a fictional precedence model without evaluating values."""
import json
from pathlib import Path
import re

KEY = re.compile(r'[a-z_][a-z_0-9]*')


def load_cases():
    return json.loads(Path(__file__).with_name('cases.json').read_text(encoding='utf-8'))


def parse(body):
    if not isinstance(body, str) or any(c in body for c in ('\r', '\0')):
        raise ValueError('unsupported classroom text')
    result = {}
    for line in body.split('\n'):
        if not line:
            continue
        name, sep, value = line.partition('=')
        if not sep or not KEY.fullmatch(name) or name in result:
            raise ValueError('invalid or duplicate key')
        result[name] = value
    return result


def assess(case):
    snapshot = case['snapshot']
    if snapshot['run'] != case['run']:
        raise ValueError('snapshot belongs to another run')
    observed = parse(snapshot['body'])
    defaults = parse(case['default'])
    mode = case['saved']['state']
    if mode == 'unknown':
        return dict(projected=None, history={}, observed=observed,
                    differences=('projection unavailable',), warnings=('saved state unknown',))
    if mode not in ('accepted', 'rejected'):
        raise ValueError('no classroom rule for saved state')

    projected, history, warnings = {}, {}, []

    def assign(source, values):
        for name, value in values.items():
            projected[name] = (source, value)
            history.setdefault(name, []).append((source, value))

    assign('default', defaults)
    if mode == 'accepted':
        assign('saved', parse(case['saved']['body']))
    else:
        warnings.append('saved record rejected by fixture policy')

    try:
        changes = parse(case['session']['body'])
        delete = case['session']['delete']
        if (not isinstance(delete, list)
                or any(not isinstance(k, str) or not KEY.fullmatch(k) for k in delete)
                or len(delete) != len(set(delete)) or set(delete) & changes.keys()):
            raise ValueError('invalid or conflicting deletion')
    except ValueError:
        warnings.append('session import rejected')
    else:
        assign('session', changes)
        for name in delete:
            projected.pop(name, None)
            history.setdefault(name, []).append(('session-delete', None))

    values = {k: value for k, (_, value) in projected.items()}
    differences = tuple(k for k in sorted(values.keys() | observed.keys())
                        if values.get(k) != observed.get(k))
    return dict(projected=projected, history=history, observed=observed,
                differences=differences, warnings=tuple(warnings))


if __name__ == '__main__':
    for name, case in load_cases().items():
        print(name)
        print(json.dumps(assess(case), ensure_ascii=True, sort_keys=True))
