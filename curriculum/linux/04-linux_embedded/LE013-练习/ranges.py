"""Arithmetic on an inert teaching map, never memory access."""
from itertools import combinations
import json
from pathlib import Path
import re


def load_map():
    return json.loads(Path(__file__).with_name('map.json').read_text(encoding='utf-8'))


def quantity(item):
    count, unit = item['count'], item['unit']
    scale = {'B': 1, 'KiB': 1024}
    if type(count) is not int or count < 0 or unit not in scale:
        raise ValueError('expected a nonnegative integer B or KiB quantity')
    return count * scale[unit]


def span(start, length, bits):
    if type(bits) is not int or not 1 <= bits <= 64:
        raise ValueError('unsupported address width')
    if not isinstance(start, str) or not re.fullmatch(r'0x[0-9a-f]+', start):
        raise ValueError('expected lowercase hexadecimal address')
    base, ceiling = int(start, 16), 1 << bits
    size = quantity(length)
    if base >= ceiling or size > ceiling - base:
        raise ValueError('span exceeds address width')
    return base, base + size


def overlaps(a, b):
    return max(a[0], b[0]) < min(a[1], b[1])


def contains(region, item):
    lo, hi = region
    start, stop = item
    return lo <= start < hi and start <= stop <= hi


def audit(data):
    bits = data['address_bits']
    regions = {k: (span(v['start'], v['size'], bits), v['phases'])
               for k, v in data['regions'].items()}
    if any(lo == hi for (lo, hi), _ in regions.values()) or any(
            overlaps(a[0], b[0]) for a, b in combinations(regions.values(), 2)):
        raise ValueError('empty or overlapping parent regions')
    protected = []
    for row in data['reserved']:
        item = span(row['start'], row['size'], bits)
        if item[0] == item[1] or not contains(regions[row['region']][0], item):
            raise ValueError('invalid reservation')
        protected.append(item)
    issues, result = [], {}
    for row in data['loads']:
        name = row['name']
        if name in result:
            raise ValueError('duplicate load name')
        item = span(row['start'], row['memory'], bits)
        result[name] = item
        if quantity(row['file']) > item[1] - item[0]:
            issues.append(f'{name}: file exceeds occupancy')
        alignment = quantity(row['align'])
        if not alignment or alignment & (alignment - 1):
            raise ValueError('alignment must be a positive power of two')
        if item[0] % alignment:
            issues.append(f'{name}: misaligned start')
        region, phases = regions[row['region']]
        if not contains(region, item):
            issues.append(f'{name}: outside region')
        if row['phase'] not in phases:
            issues.append(f'{name}: region unavailable in phase')
        if any(overlaps(item, reserved) for reserved in protected):
            issues.append(f'{name}: reserved overlap')
    for (a, one), (b, two) in combinations(result.items(), 2):
        if overlaps(one, two):
            issues.append(f'{a} and {b} overlap')
    return result, tuple(issues)


if __name__ == '__main__':
    rows, problems = audit(load_map())
    for name, (lo, hi) in rows.items():
        print(f'{name}: [{lo:#x}, {hi:#x}) {hi-lo} B')
    print('\n'.join(problems) or 'PASS: synthetic map only')
    raise SystemExit(bool(problems))
