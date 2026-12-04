import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

BASE = Path(__file__).resolve().parent


def load():
    return json.loads((BASE / 'model.json').read_text(encoding='utf-8'))


def apply(tree, patch):
    target = patch['target']
    if target not in tree:
        raise ValueError('missing-target')
    children = {target.rstrip('/') + '/' + k: v for k, v in patch['children'].items()}
    if children.keys() & tree.keys():
        raise ValueError('child-already-present')
    candidate = deepcopy(tree)
    candidate[target].update(deepcopy(patch['set']))
    candidate.update(deepcopy(children))
    return candidate


def diff(before, after):
    report = []
    for path in sorted(before.keys() | after.keys()):
        if path not in before:
            report.append(['added-node', path, after[path]])
        elif path not in after:
            report.append(['removed-node', path, before[path]])
        else:
            left, right = before[path], after[path]
            for key in sorted(left.keys() | right.keys()):
                if key not in left:
                    report.append(['added-property', path, key, right[key]])
                elif key not in right:
                    report.append(['removed-property', path, key, left[key]])
                elif left[key] != right[key]:
                    report.append(['changed', path, key, left[key], right[key]])
    return report


def run(*args, check=True):
    return subprocess.run(args, check=check, capture_output=True, text=True, timeout=15)


def project(source):
    # Parse only the fixture projection: node lines and string properties.
    nodes, stack = {}, []
    for line in source.splitlines():
        match = re.fullmatch(r'\s*([\w/-]+)\s*\{\s*', line)
        if match:
            name = match[1]
            stack.append(name if name == '/' else stack[-1].rstrip('/') + '/' + name)
            nodes[stack[-1]] = {}
            continue
        if line.strip() == '};':
            stack.pop()
            continue
        match = re.fullmatch(r'\s*([\w,-]+)\s*=\s*"([^"]*)";\s*', line)
        if match and stack:
            nodes[stack[-1]][match[1]] = match[2]
    return nodes


def native(doc):
    dtc, fdtoverlay = shutil.which('dtc'), shutil.which('fdtoverlay')
    if not (dtc and fdtoverlay):
        print('binary: SKIPPED', 'dtc=' + str(bool(dtc)), 'fdtoverlay=' + str(bool(fdtoverlay)))
        return
    print('binary tools:', run(dtc, '--version').stdout.strip(),
          run(fdtoverlay, '--version').stdout.strip())
    with tempfile.TemporaryDirectory(prefix='le028-') as tmp:
        work = Path(tmp)
        for src, name in [('base.dts', 'base.dtb'), ('patch.dtso', 'first.dtbo'),
                          ('missing.dtso', 'bad.dtbo')]:
            run(dtc, '-I', 'dts', '-O', 'dtb', '-o', str(work / name), str(BASE / src))
        base, first, bad, merged, rejected = (str(work / name) for name in
            ('base.dtb', 'first.dtbo', 'bad.dtbo', 'merged.dtb', 'rejected.dtb'))
        original = Path(base).read_bytes()
        run(fdtoverlay, '-i', base, '-o', merged, first)
        failure = run(fdtoverlay, '-i', base, '-o', rejected, bad, check=False)
        if failure.returncode == 0 or Path(rejected).exists() or original != Path(base).read_bytes():
            raise RuntimeError('unexpected result for failed merge or changed baseline')
        before, after = [project(run(dtc, '-I', 'dtb', '-O', 'dts', name).stdout)
                         for name in (base, merged)]
        if before != doc['baseline'] or after != apply(doc['baseline'], doc['first']):
            raise RuntimeError('fixture projection disagrees with the model')
        print('binary diff:', json.dumps(diff(before, after)))
        print('binary rollback diff:', json.dumps(diff(after, before)))
        print('binary negative:', failure.returncode, failure.stderr.strip(),
              'no-output; base-bytes-unchanged')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model-only', action='store_true')
    args = parser.parse_args()
    doc = load()
    base = doc['baseline']
    after = apply(base, doc['first'])
    print('model diff:', json.dumps(diff(base, after)))
    print('model rollback view:', json.dumps(diff(after, base)))
    print('model baseline check:', json.dumps(diff(base, load()['baseline'])))
    print('model ordered diff:', json.dumps(diff(after, apply(after, doc['second']))))
    try:
        apply(base, doc['bad'])
    except ValueError as error:
        print('model negative:', error)
    if args.model_only:
        print('binary: SKIPPED (--model-only)')
    else:
        native(doc)


if __name__ == '__main__':
    main()
