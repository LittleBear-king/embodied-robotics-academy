import hashlib
import json
from pathlib import Path
import re

BASE = Path(__file__).resolve().parent
FILES = ('Kconfig.paper.txt', 'kbuild.paper.txt', 'request.txt',
         'resolved.txt', 'artifact.txt')
ORDER = 'nmy'
INVENTORY = {'module': 'module paper_meter.ko', 'builtin': 'builtin paper_meter.o',
             'omitted': 'omitted paper_meter'}


def load():
    return {name: (BASE / name).read_bytes() for name in (*FILES, 'manifest.json')}


def values(data):
    result = {}
    for line in data.decode('ascii').splitlines():
        item = re.fullmatch(r'CONFIG_(PAPER_BUS|PAPER_METER)=([nmy])', line)
        if not item:
            raise ValueError('unsupported-config-line')
        name, value = item.groups()
        if name in result:
            raise ValueError('duplicate-config-symbol')
        result[name] = value
    return result


def evaluate(config):
    ceiling = config.get('PAPER_BUS', 'n')
    request = config.get('PAPER_METER')
    proposed = request if request is not None else ('m' if ceiling != 'n' else 'n')
    effective = ORDER[min(ORDER.index(ceiling), ORDER.index(proposed))]
    expected = {'n': 'omitted', 'm': 'module', 'y': 'builtin'}[effective]
    return dict(ceiling=ceiling, request=request, effective=effective, expected=expected)


def audit(doc):
    manifest = json.loads(doc['manifest.json'])
    if not manifest.get('release') or not manifest.get('source'):
        return 'missing-identity'
    for name in FILES:
        if hashlib.sha256(doc[name]).hexdigest() != manifest['sha256'].get(name):
            return 'fingerprint-mismatch:' + name
    request = values(doc['request.txt'])
    result = evaluate(request)
    final = values(doc['resolved.txt'])
    if final != {'PAPER_BUS': result['ceiling'], 'PAPER_METER': result['effective']}:
        return 'resolved-mismatch'
    expected = 'SYNTHETIC INVENTORY ONLY\n' + INVENTORY[result['expected']] + '\n'
    if doc['artifact.txt'] != expected.encode('ascii'):
        return 'inventory-mismatch'
    return 'manifest-consistent:' + result['expected'] + '-inventory-only'


if __name__ == '__main__':
    docs = load()
    print(json.dumps(evaluate(values(docs['request.txt'])), sort_keys=True))
    print(audit(docs))
