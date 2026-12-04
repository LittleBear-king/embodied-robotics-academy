"""Audit fixed fictional boot-layout metadata, without loading any data."""
from itertools import combinations
import json
from pathlib import Path
import re


def load_layout():
    return json.loads(Path(__file__).with_name('layout.json').read_text(encoding='utf-8'))


def hex_address(value):
    if not isinstance(value, str) or not re.fullmatch(r'0x[0-9a-f]+', value):
        raise ValueError('expected a lower-case hexadecimal address')
    return int(value, 16)


def positive_int(value):
    if type(value) is not int or value <= 0:
        raise ValueError('expected a positive integer')
    return value


def touches_bytes(a, b):
    return max(a[0], b[0]) < min(a[1], b[1])


def audit(data):
    bits = positive_int(data['bits'])
    if bits > 64:
        raise ValueError('unsupported address width')
    ceiling = 1 << bits

    def interval(start, end):
        a, b = hex_address(start), hex_address(end)
        if not 0 <= a < b <= ceiling:
            raise ValueError('interval outside address width or empty')
        return a, b

    def from_size(row, key='bytes'):
        a = hex_address(row['start'])
        length = positive_int(row[key])
        if a >= ceiling or length > ceiling - a:
            raise ValueError('interval outside address width')
        return a, a + length

    usable = interval(**data['usable'])
    inside = lambda span: usable[0] <= span[0] < span[1] <= usable[1]
    reserved = {}
    for row in data['reservations']:
        item = from_size(row)
        name = row['name']
        if name in reserved or not inside(item):
            raise ValueError('duplicate or out-of-window reservation')
        reserved[name] = item

    dtb, initrd = data['dtb'], data['initrd']
    rows = {
        'kernel-input': from_size(data['kernel']['input']),
        'kernel-output': from_size(data['kernel']['output']),
        'dtb': from_size(dtb, 'buffer_bytes'),
        'initrd': interval(initrd['start'], initrd['end']),
        'scratch': from_size(data['scratch']),
    }
    issues = []
    if positive_int(dtb['total_bytes']) > positive_int(dtb['buffer_bytes']):
        issues.append('dtb declared size exceeds buffer')
    a, b = rows['initrd']
    if b - a != positive_int(initrd['bytes']):
        issues.append('initrd endpoints disagree with length')
    for name, item in rows.items():
        if not inside(item):
            issues.append(f'{name} outside usable window')
        for reservation, protected in reserved.items():
            if touches_bytes(item, protected):
                issues.append(f'{name} intersects reservation {reservation}')
    for (first, a), (second, b) in combinations(rows.items(), 2):
        if touches_bytes(a, b):
            issues.append(f'{first} intersects {second}')
    return rows, tuple(issues)


if __name__ == '__main__':
    rows, issues = audit(load_layout())
    for name, (start, stop) in rows.items():
        print(f'{name}: [{start:#x}, {stop:#x}) {stop - start} B')
    print('\n'.join(issues) or 'PASS: synthetic interval check only')
    raise SystemExit(bool(issues))
