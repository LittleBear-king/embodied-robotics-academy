import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent


def load():
    return json.loads((BASE/'cases.json').read_text(encoding='utf-8'))


def fixture(description):
    shape, machine, kind = description.split('/')
    fmt = {'32le':(1,1), '64le':(2,1), '64be':(2,2)}[shape]
    order = 'little' if fmt[1] == 1 else 'big'
    return (b'\x7fELF' + bytes((*fmt, 1)) + bytes(9) +
            int(kind).to_bytes(2, order) + int(machine).to_bytes(2, order))


def header(data):
    if len(data) < 20 or data[:4] != b'\x7fELF':
        raise ValueError('unreadable-header-prefix')
    width = {1:32, 2:64}.get(data[4])
    order = {1:'little', 2:'big'}.get(data[5])
    if not width or not order:
        raise ValueError('unsupported-identification')
    return [width, order, int.from_bytes(data[18:20], order),
            int.from_bytes(data[16:18], order)]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def receipt(doc, data):
    return {'identity': doc['identity'][:], 'compiler': doc['compiler'][:],
            'target': doc['target'][:], 'prefix_sha256': sha(data)}


def audit(doc, reference, data):
    for name in ('identity', 'compiler', 'target'):
        if reference[name] != doc[name]:
            return name+'-mismatch'
    if reference['prefix_sha256'] != sha(data):
        return 'digest-mismatch'
    try:
        seen = header(data)
    except ValueError as error:
        return str(error)
    for index, name in enumerate(('class','endian','machine','type')):
        if seen[index] != doc['target'][index]:
            return name+'-mismatch'
    return 'ok'


if __name__ == '__main__':
    doc = load()
    for name, (description, expected) in doc['cases'].items():
        data = fixture(description)
        result = audit(doc, receipt(doc, data), data)
        print(name, header(data), result, sha(data))
        if result != expected:
            raise SystemExit(1)
