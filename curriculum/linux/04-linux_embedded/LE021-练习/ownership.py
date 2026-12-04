"""Inspect one declarative teaching tree and separate fictional evidence files."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).with_name('fixtures')
NAME = re.compile(r'[a-z][a-z0-9-]*(?:@[0-9a-f]+)?')
OWNER_SOURCE = {'chip-note': 'chip', 'board-note': 'board'}


def load_bundle():
    return tuple(json.loads((ROOT / name).read_text(encoding='utf-8'))
                 for name in ('tree.json', 'placement.json', 'binding.json'))


def inspect(tree, placement, binding):
    if tree['tree'] != placement['tree'] or tree['tree'] != binding['tree']:
        raise ValueError('belongs to another tree snapshot')
    rows = {}

    def walk(node, parent, parent_kind):
        name = node['name']
        if parent is None:
            if name != '/':
                raise ValueError('missing root node')
            path = '/'
        else:
            if not isinstance(name, str) or not NAME.fullmatch(name):
                raise ValueError('unsupported teaching node name')
            path = parent.rstrip('/') + '/' + name
        values = node['compatible']
        if (path in rows or not isinstance(values, list)
                or any(not isinstance(v, str) or not v for v in values)):
            raise ValueError('duplicate path or invalid compatibility list')
        rows[path] = dict(parent=parent, parent_kind=parent_kind, kind=node['kind'],
                          compatible=tuple(values), status=node['status'],
                          ownership='unknown', ownership_source=None, binding=None,
                          binding_source=None)
        for child in node['children']:
            walk(child, path, node['kind'])

    walk(tree['root'], None, None)
    for path, source in placement['nodes'].items():
        if path not in rows or source not in OWNER_SOURCE:
            raise ValueError('unmatched placement evidence')
        rows[path].update(ownership=OWNER_SOURCE[source], ownership_source=source)
    for note in binding['observations']:
        path, driver = note['path'], note['driver']
        if (path not in rows or rows[path]['binding'] is not None
                or note['source'] != 'binding-note'
                or not isinstance(driver, str) or not driver):
            raise ValueError('invalid binding evidence')
        rows[path].update(binding=driver, binding_source=note['source'])
    return rows


if __name__ == '__main__':
    for path, row in inspect(*load_bundle()).items():
        print(path, json.dumps(row, sort_keys=True))
