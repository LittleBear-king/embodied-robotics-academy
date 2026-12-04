import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

BASE = Path(__file__).resolve().parent
ORIGINALS = ('core.c', 'extra.c', 'config.json')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def expected(config):
    extra = json.loads(config)['extra']
    if type(extra) is not bool:
        raise ValueError('invalid-extra')
    return b'PAPR' + (b'NOTE' if extra else b'')


def elf_kind(data):
    if len(data) < 18 or data[:4] != b'\x7fELF':
        return 'not-elf'
    order = {1: 'little', 2: 'big'}.get(data[5])
    if not order:
        return 'unrecognized-data'
    return 'relocatable-header' if int.from_bytes(data[16:18], order) == 1 else 'other-elf-header'


def make_record(config, parent, payload):
    return dict(identity=json.loads(config)['identity'],
                sha256={n: sha(d) for n, d in zip(('config', 'parent', 'payload'),
                                                (config, parent, payload))})


def audit(record, config, parent, payload):
    reference = make_record(config, parent, payload)
    if record['identity'] != reference['identity']:
        return 'identity-mismatch'
    for name, digest in reference['sha256'].items():
        if digest != record['sha256'].get(name):
            return 'digest-mismatch:' + name
    return ('derived-payload-consistent-only' if payload == expected(config)
            else 'payload-model-mismatch')


def run(*argv, good=True):
    return subprocess.run(argv, capture_output=True, text=True, timeout=20,
                          check=good, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C'})


def native(config):
    names = ('cc', 'ld', 'readelf', 'objcopy')
    tools = {n: shutil.which(n, path='/usr/bin:/bin') for n in names}
    if not all(tools.values()):
        print('native SKIPPED', json.dumps({n: bool(p) for n,p in tools.items()}))
        return
    c, ld, re, oc = (tools[n] for n in names)
    print('tools', json.dumps({n: run(tools[n], '--version').stdout.splitlines()[0]
                              for n in names}))
    with tempfile.TemporaryDirectory(prefix='lk004-') as tmp:
        w = Path(tmp)
        core, extra, parent, raw, bad, plain, plain_raw = (str(w/n) for n in
            ('core.o', 'extra.o', 'joined.o', 'paper.bin', 'duplicate.o',
             'plain.o', 'plain.bin'))
        for source, obj in [('core.c', core), ('extra.c', extra)]:
            run(c, '-c', '-o', obj, str(BASE/source))
        selected = [core] + ([extra] if json.loads(config)['extra'] else [])
        run(ld, '-r', '-o', parent, *selected)
        run(oc, '-O', 'binary', '-j', '.paper', parent, raw)
        run(ld, '-r', '-o', plain, core)
        run(oc, '-O', 'binary', '-j', '.paper', plain, plain_raw)
        report = run(re, '-h', parent).stdout
        failure = run(ld, '-r', '-o', bad, core, core, good=False)
        blob, payload = Path(parent).read_bytes(), Path(raw).read_bytes()
        record = make_record(config, blob, payload)
        record['inputs'] = {n: sha((BASE/n).read_bytes()) for n in ORIGINALS[:2]}
        record['selected_objects'] = {Path(n).name: sha(Path(n).read_bytes()) for n in selected}
        result = audit(record, config, blob, payload)
        if (result != 'derived-payload-consistent-only' or Path(plain_raw).read_bytes() != b'PAPR'
                or elf_kind(blob) != 'relocatable-header' or elf_kind(payload) != 'not-elf'
                or failure.returncode == 0 or Path(bad).exists()):
            raise RuntimeError('unexpected-native-result')
        print('linked', next(line.strip() for line in report.splitlines() if 'Type:' in line))
        print('raw', payload.hex(), elf_kind(payload), 'plain-control', Path(plain_raw).read_bytes().hex())
        print('negative', failure.returncode, 'duplicate-definition-no-output')
        print('receipt', result, json.dumps(record, sort_keys=True))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--model-only', action='store_true')
    config = (BASE/'config.json').read_bytes()
    print('model-only-prediction', expected(config).hex())
    if p.parse_args().model_only:
        print('native SKIPPED (--model-only)')
    else:
        native(config)


if __name__ == '__main__':
    main()
