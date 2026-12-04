import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROLES = ('source','config','output')
REQUIRED = {'identity': ('release','source','target','batch'), 'inputs': ('compiler','recipe')}


def load():
    return (json.loads((BASE/'metadata.json').read_text(encoding='utf-8')),
            {r:(BASE/(r+'.paper')).read_bytes() for r in ROLES})


def measure(blob):
    return {'bytes':len(blob), 'sha256':hashlib.sha256(blob).hexdigest()}


def missing(m):
    return [f'{group}.{key}' for group, keys in REQUIRED.items()
            for key in keys if not m.get(group,{}).get(key)]


def audit(m, blobs):
    if m.get('schema') != 'paper-build/1':
        return ['unsupported-schema']
    gaps = ['missing-field:'+key for key in missing(m)]
    for role in ROLES:
        fact = m.get('files',{}).get(role)
        if fact is None:
            gaps.append('missing-reference:'+role)
        elif role not in blobs:
            gaps.append('missing-file:'+role)
        else:
            actual = measure(blobs[role])
            if fact['bytes'] != actual['bytes']:
                gaps.append('size-mismatch:'+role)
            elif fact['sha256'] != actual['sha256']:
                gaps.append('digest-mismatch:'+role)
    return gaps


def comparison(a,b):
    if (any(missing(m) or m.get('schema') != 'paper-build/1'
            or not all(role in m.get('files',{}) for role in ROLES) for m in (a,b))):
        raise ValueError('incomplete-comparison-input')
    def basis(m):
        return ([m['identity'][k] for k in ('release','source','target')],
                m['inputs'], [m['files'][r] for r in ('source','config')])
    return ['same-declared-inputs' if basis(a)==basis(b) else 'different-declared-inputs',
            'same-output' if a['files']['output']==b['files']['output'] else 'different-output',
            'same-run' if a['identity']==b['identity'] else 'different-run']


if __name__ == '__main__':
    m, blobs = load()
    print('baseline',audit(m,blobs))
    copy, _ = load()
    copy['identity']['batch'] = 'run-2'
    copy['provenance']['recorded_utc'] = '2031-01-02T03:04:05Z'
    print('other-run',comparison(m,copy))
    blobs['config'] = blobs['config'].replace(b'=n',b'=y')
    print('config-transplant',audit(m,blobs))
