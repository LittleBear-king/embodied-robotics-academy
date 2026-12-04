"""Map synthetic source operations to paths without running a DTS compiler."""
import json
from pathlib import Path
import re

NODE = re.compile(r'(?:/[a-z][a-z0-9-]*(?:@[0-9a-f]+)?)+')
LABEL = re.compile(r'[a-z_][a-z_0-9]*')


def load_recipe():
    data = json.loads(Path(__file__).with_name('recipe.json').read_text(encoding='utf-8'))
    return data['files'], data['entries']


def compose(files, entry):
    nodes = {'/': {'origin': None, 'props': {}, 'history': {}}}
    labels, include_trace = {}, []

    def valid_label(value):
        return isinstance(value, str) and LABEL.fullmatch(value)

    def expand(name, stack=()):
        if name in stack:
            raise ValueError('include cycle')
        if name not in files:
            raise ValueError('include not in classroom table')
        chain = (*stack, name)
        for index, item in enumerate(files[name], 1):
            at = (name, index, chain)
            action = item['op']
            if action == 'include':
                include_trace.append((at, item['file']))
                expand(item['file'], chain)
                continue
            if action not in ('declare', 'edit'):
                raise ValueError('unknown classroom operation')
            label = item['label']
            if not valid_label(label):
                raise ValueError('invalid classroom label')
            if action == 'declare':
                path = item['path']
                if label in labels:
                    raise ValueError('duplicate label')
                if (not isinstance(path, str) or not NODE.fullmatch(path) or path in nodes
                        or (path.rpartition('/')[0] or '/') not in nodes):
                    raise ValueError('invalid path, duplicate or missing parent')
                labels[label] = path
                nodes[path] = {'origin': at, 'props': {}, 'history': {}}
            else:
                if label not in labels:
                    raise ValueError('edit target not yet known')
                path = labels[label]

            row = nodes[path]
            for prop, value in item['props'].items():
                if isinstance(value, dict):
                    if value.keys() != {'ref'} or not valid_label(value['ref']):
                        raise ValueError('invalid classroom reference')
                elif not isinstance(value, str):
                    raise ValueError('unsupported classroom property')
                row['props'][prop] = value
                row['history'].setdefault(prop, []).append({'origin': at, 'value': value})

    expand(entry)
    links = {}
    for path, row in nodes.items():
        for prop, value in row['props'].items():
            if isinstance(value, dict):
                ref = value['ref']
                if ref not in labels:
                    raise ValueError('unresolved reference in final properties')
                links.setdefault(path, {})[prop] = labels[ref]

    return dict(nodes=nodes, labels=labels, links=links, include_trace=include_trace)


if __name__ == '__main__':
    files, entries = load_recipe()
    for entry in entries:
        print(entry, json.dumps(compose(files, entry), sort_keys=True))
