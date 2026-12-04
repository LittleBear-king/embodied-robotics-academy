"""Compare an inert classroom manifest, scoped reference and target claims."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent / 'fixtures'
FILES = {'kernel': 'kernel-note.txt', 'tree': 'tree-note.txt', 'ramdisk': 'ramdisk-note.txt'}
TARGET_FIELDS = {'family', 'revision', 'profile'}


def load_bundle():
    meta = [(ROOT / name).read_text(encoding='utf-8')
            for name in ('candidate.json', 'reference.json', 'target.json')]
    payloads = {role: (ROOT / name).read_bytes() for role, name in FILES.items()}
    return (*map(json.loads, meta), payloads)


def target_fields(item):
    if (not isinstance(item, dict) or item.keys() != TARGET_FIELDS
            or any(not isinstance(v, str) or not v for v in item.values())):
        raise ValueError('invalid classroom target fields')


def claims(item):
    if (not isinstance(item, dict)
            or item.keys() != {'configuration', 'target', 'digests'}
            or not isinstance(item['configuration'], str) or not item['configuration']):
        raise ValueError('invalid classroom manifest')
    target_fields(item['target'])
    digests = item['digests']
    if (not isinstance(digests, dict) or digests.keys() != FILES.keys()
            or any(not isinstance(v, str) or not re.fullmatch(r'[0-9a-f]{64}', v)
                   for v in digests.values())):
        raise ValueError('invalid role or digest encoding')


def assess(candidate, reference, target, payloads):
    claims(candidate)
    if payloads.keys() != FILES.keys() or any(type(p) is not bytes for p in payloads.values()):
        raise ValueError('invalid classroom payload set')
    actual = {role: hashlib.sha256(payloads[role]).hexdigest() for role in FILES}
    changed = [role for role in FILES if actual[role] != candidate['digests'][role]]
    compared = 'unverified'
    if reference is not None:
        # Reference eligibility is supplied by the lab, not established here.
        claims(reference)
        compared = 'match' if candidate == reference and actual == reference['digests'] else 'mismatch'
    applicable = 'unverified'
    if target is not None:
        target_fields(target)
        applicable = 'match' if candidate['target'] == target else 'mismatch'
    return {'self': 'mismatch' if changed else 'match', 'reference': compared,
            'target': applicable, 'changed_roles': changed}


if __name__ == '__main__':
    print(json.dumps(assess(*load_bundle()), sort_keys=True))
