import json
from pathlib import Path

STEPS = (
    ('device', 'present', {'absent': 'device-absent'}),
    ('driver', 'registered', {'absent': 'driver-unavailable'}),
    ('match', 'accepted', {'rejected': 'match-rejected'}),
    ('dependency', 'ready', {'not-ready': 'dependency-waiting'}),
    ('init', 'success', {'error': 'init-failed'}),
    ('binding', 'attached', {'detached': 'binding-not-confirmed'}),
)


def load():
    return json.loads(Path(__file__).with_name('cases.json').read_text(encoding='utf-8'))


def case_key(doc, name):
    return [doc['revision'], doc['round'], doc['bus'], name, doc['driver'], 'trial-0']


def observations(doc):
    return [case_key(doc, name) + event for name, events in doc['cases'].items()
            for event in events] + doc['distractors']


def diagnose(rows, key):
    matched = [row[-2:] for row in rows if row[:-2] == key]
    confirmed = []
    for stage, expected, negative in STEPS:
        values = [value for kind, value in matched if kind == stage]
        if not values:
            return ['missing:' + stage, confirmed]
        if len(values) != 1:
            return ['ambiguous:' + stage, confirmed]
        value = values[0]
        if value != expected:
            return [negative.get(value, 'unknown:' + stage), confirmed]
        confirmed.append(stage)
    return ['binding-confirmed', confirmed]


if __name__ == '__main__':
    doc = load()
    for name in doc['cases']:
        print(name, json.dumps(diagnose(observations(doc), case_key(doc, name))))
