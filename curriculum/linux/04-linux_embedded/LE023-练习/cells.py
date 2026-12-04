"""Decode fixed synthetic reg cells in their immediate parent address spaces."""
import json
from pathlib import Path
import re

PATH = re.compile(r'(?:/[a-z][a-z0-9-]*(?:@[0-9a-f]+)?)+')
HEX = re.compile(r'(?:[0-9a-f]{2})+')


def load_map():
    return json.loads(Path(__file__).with_name('cell_map.json').read_text(encoding='utf-8'))


def words(data):
    return tuple(int.from_bytes(data[i:i + 4], 'big') for i in range(0, len(data), 4))


def combine(cells):
    result = 0
    for value in cells:
        result = (result << 32) | value
    return result


def decode(data):
    rows = {}
    for node in data['nodes']:
        path = node['path']
        if not isinstance(path, str) or not PATH.fullmatch(path) or path in rows:
            raise ValueError('invalid or duplicate classroom path')
        parent = path.rpartition('/')[0] or '/'
        if parent not in data['buses']:
            raise ValueError('direct parent has no classroom cell grammar')
        bus = data['buses'][parent]
        a, s = bus['address_cells'], bus['size_cells']
        if type(a) is not int or type(s) is not int or a not in (1, 2) or s not in (0, 1, 2):
            raise ValueError('unsupported cell counts')

        text = node['reg_hex']
        if not isinstance(text, str) or not HEX.fullmatch(text):
            raise ValueError('expected nonempty, unseparated byte pairs')
        raw = bytes.fromhex(text)
        if len(raw) % 4:
            raise ValueError('partial cell')
        cells = words(raw)
        stride = a + s
        if len(cells) % stride:
            raise ValueError('partial group')
        ceiling = 1 << (32 * a)
        window = bus.get('window')
        if window is not None:
            lo, hi = window
            if type(lo) is not int or type(hi) is not int or not 0 <= lo < hi <= ceiling:
                raise ValueError('invalid classroom window')
        entries = []
        for offset in range(0, len(cells), stride):
            group = cells[offset:offset + stride]
            start = combine(group[:a])
            length = combine(group[a:]) if s else None
            if length is not None and length > ceiling - start:
                raise ValueError('outside encoded width')
            end = None if length is None else start + length
            if window is not None and (not lo <= start < hi or end is not None and end > hi):
                raise ValueError('outside classroom window')
            entries.append((start, length, end))
        rows[path] = dict(parent=parent, widths=(a, s), entries=tuple(entries))
    return rows


if __name__ == '__main__':
    for path, row in decode(load_map()).items():
        print(path, 'parent', row['parent'], 'cells', row['widths'])
        for start, length, end in row['entries']:
            print(f'  start={start:#x}',
                  'size-absent' if length is None else f'bytes={length} end-exclusive={end:#x}')
