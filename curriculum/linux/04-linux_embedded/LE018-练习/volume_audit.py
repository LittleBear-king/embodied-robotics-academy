"""Resolve fictional metadata within a fixed inventory, never access devices."""
import json
from pathlib import Path
import re

FIELDS = {'LABEL', 'UUID', 'PARTLABEL', 'PARTUUID'}
SCOPES = {'early', 'later', 'partial'}


def load_inventory():
    data = json.loads(Path(__file__).with_name('inventory.json').read_text(encoding='utf-8'))
    return data['volumes'], data['scenarios']


def resolve(volumes, selector, scope):
    if (not isinstance(selector, str)
            or not re.fullmatch(r'(?:LABEL|UUID|PARTLABEL|PARTUUID)=[A-Za-z0-9_-]+', selector)
            or scope not in SCOPES):
        raise ValueError('unsupported classroom selector or snapshot')
    key, value = selector.split('=', 1)
    visible, invisible, uncertain, seen = [], [], [], set()
    for volume in volumes:
        name, views = volume['id'], volume['visibility']
        if (not isinstance(name, str) or not name or name in seen
                or views.keys() != SCOPES or any(v is not None and type(v) is not bool for v in views.values())
                or any(not isinstance(volume[f], str) or not volume[f] for f in FIELDS)):
            raise ValueError('invalid classroom inventory row')
        seen.add(name)
        if volume[key] != value:
            continue
        state = views[scope]
        (visible if state is True else invisible if state is False else uncertain).append(name)

    if len(visible) >= 2:
        result = 'ambiguous'
    elif uncertain:
        result = 'unresolved'
    elif visible:
        result = 'unique-in-snapshot'
    else:
        result = 'not-found-in-snapshot'
    return dict(state=result, visible=tuple(sorted(visible)),
                invisible=tuple(sorted(invisible)), uncertain=tuple(sorted(uncertain)))


if __name__ == '__main__':
    volumes, scenarios = load_inventory()
    for name, case in scenarios.items():
        row = resolve(volumes, case['selector'], case['scope'])
        print(name, json.dumps(row, sort_keys=True))
