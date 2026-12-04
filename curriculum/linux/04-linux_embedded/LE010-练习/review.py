"""Verify a fixed synthetic handoff; no deployment or executable loading."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent / 'fixtures'
FILES = {
    'source': 'source-record.txt',
    'toolchain': 'toolchain-record.txt',
    'config': 'board-config.txt',
    'artifact': 'artifact-sample.txt',
}


def load_json(text):
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('duplicate JSON field')
            result[key] = value
        return result

    return json.loads(text, object_pairs_hook=unique_pairs)


def load_bundle():
    expected, manifest = (
        load_json((ROOT / f).read_text(encoding='utf-8'))
        for f in ('reference.json', 'manifest.json')
    )
    files = {role: (ROOT / name).read_bytes() for role, name in FILES.items()}
    return expected, manifest, files


def audit(expected, manifest, files):
    if (not isinstance(manifest, dict) or manifest.keys() != expected.keys()
            or type(manifest['schema']) is not int or manifest['schema'] != 1):
        return ('manifest schema mismatch',)
    errors = []
    for key in ('baseline', 'board', 'scope', 'handoff'):
        if manifest[key] != expected[key]:
            errors.append(f'{key} mismatch')
    digests = manifest['sha256']
    if not isinstance(digests, dict) or digests.keys() != FILES.keys() or files.keys() != FILES.keys():
        return (*errors, 'digest roles mismatch')
    for role in FILES:
        stated = digests[role]
        if not isinstance(stated, str) or not re.fullmatch(r'[0-9a-f]{64}', stated):
            errors.append(f'{role}: invalid digest')
            continue
        if stated != expected['sha256'][role]:
            errors.append(f'{role}: reference mismatch')
        if hashlib.sha256(files[role]).hexdigest() != stated:
            errors.append(f'{role}: bytes mismatch')
    return tuple(errors)


if __name__ == '__main__':
    failures = audit(*load_bundle())
    if failures:
        print(*failures, sep='\n')
        raise SystemExit(1)
    print('PASS: classroom baseline handoff only; deployment not evaluated')
