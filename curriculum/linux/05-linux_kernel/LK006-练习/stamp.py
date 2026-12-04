import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
NAMES = ('matching', 'stamp-mismatch', 'symbol-mismatch', 'missing-symbol', 'unstamped')


def load():
    packet = json.loads((BASE/'packet.json').read_text(encoding='utf-8'))
    return packet, {name:(BASE/(name+'.paper')).read_bytes() for name in NAMES}


def stamp_for(release, profile):
    return '|'.join([release] + [k for k in ('threads','versions') if profile[k]])


def audit(packet, name, data):
    reference, case, item = (packet['reference'], packet['case'], packet['inventory'][name])
    if reference['identity'] != case['identity'] or item['identity'] != case['identity']:
        return 'identity-mismatch'
    if hashlib.sha256(data).hexdigest() != item['sha256']:
        return 'artifact-digest-mismatch'
    row = json.loads(data)
    if row['name'] != case['expected_name']:
        return 'module-name-mismatch'
    if 'stamp' not in row:
        return 'missing-stamp'
    if row['stamp'] != stamp_for(reference['identity'][0], reference['profile']):
        return 'stamp-mismatch'
    if not reference['profile']['versions']:
        return 'stamp-only:versions-out-of-scope'
    for symbol in case['expected_imports']:
        if symbol not in row['imports']:
            return 'missing-import:'+symbol
        if symbol not in reference['exports']:
            return 'missing-reference:'+symbol
        if row['imports'][symbol] != reference['exports'][symbol]:
            return 'symbol-version-mismatch:'+symbol
    if set(row['imports']) != set(case['expected_imports']):
        return 'unexpected-import-reference'
    return 'paper-metadata-consistent-only'


if __name__ == '__main__':
    packet, docs = load()
    for name in NAMES:
        print(name, audit(packet, name, docs[name]))
