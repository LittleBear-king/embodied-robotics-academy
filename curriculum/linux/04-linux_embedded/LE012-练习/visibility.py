"""Interpret fixed LE012 fictional labels; never access modeled memory."""
import json
from pathlib import Path

RULES = {
    'rom': ('stage-recorder', {'rom-exec': 'rom-observer'}),
    'first': ('stage-recorder', {'sram-read-ok': 'memory-observer'}),
    'training': ('stage-recorder', {'ddr-read-ok': 'memory-observer'}),
    'ready': ('memory-controller-note', {}),
    'later': ('stage-recorder', {'ddr-read-ok': 'memory-observer'}),
}
PRE_READY = ('rom', 'first', 'training')


def load_cases():
    return json.loads(Path(__file__).with_name('cases.json').read_text(encoding='utf-8'))


def summarize(case):
    rows = {point: dict(marker='not-observed', observed=[], verdict='no-ddr-result')
            for point in RULES}
    last_seq, last_point = 0, -1
    for event in case['events']:
        point, tag = event['point'], event['tag']
        if point not in RULES or event['run'] != case['run']:
            raise ValueError('unrecognized point or mismatched run')
        rank = list(RULES).index(point)
        seq = event['seq']
        if type(seq) is not int or seq <= last_seq or rank < last_point:
            raise ValueError('non-increasing sequence or reversed checkpoint')
        last_seq, last_point = seq, rank
        marker_source, result_sources = RULES[point]
        row = rows[point]
        if tag == 'checkpoint':
            if event['source'] != marker_source or row['marker'] == 'observed':
                raise ValueError('invalid marker source or duplicate marker')
            row['marker'] = 'observed'
            continue
        if (tag not in result_sources or event['source'] != result_sources[tag]
                or row['marker'] != 'observed' or tag in row['observed']):
            raise ValueError('invalid observation or missing local checkpoint')
        row['observed'].append(tag)
        if tag == 'ddr-read-ok':
            if point in PRE_READY:
                row['verdict'] = 'not-qualified-before-init'
            elif rows['ready']['marker'] == 'observed':
                row['verdict'] = 'ddr-result-after-ready'
            else:
                row['verdict'] = 'readiness-unconfirmed'
    for row in rows.values():
        row['observed'] = tuple(row['observed'])
    return rows


if __name__ == '__main__':
    for name, case in load_cases().items():
        for point, row in summarize(case).items():
            print(name, point, row['marker'], ','.join(row['observed']) or '-', row['verdict'])
