"""Construct and compare five self-built artifacts with explicit synthetic times."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

SOURCE = Path(__file__).resolve().with_name('receipt.c')
A = 1700000000
B = 1700086400


def stamp_header(epoch, embed):
    # Fixture range, not a general Unix timestamp validation rule.
    if type(epoch) is not int or not 0 <= epoch < 2 ** 31:
        raise ValueError('expected a classroom epoch in [0, 2147483647]')
    suffix = f' epoch={epoch}' if embed else ''
    return f'#define STAMP_SUFFIX "{suffix}"\n'


def build_matrix():
    compiler = shutil.which('cc')
    if not compiler:
        raise RuntimeError('an existing native C11 compiler (cc) is required')
    with tempfile.TemporaryDirectory(prefix='le009-') as d:
        work = Path(d)
        (work / 'receipt.c').write_bytes(SOURCE.read_bytes())
        app = work / 'receipt'
        command = [compiler, '-std=c11', '-Wall', '-Wextra', '-Werror', '-pedantic',
                   'receipt.c', '-o', 'receipt']
        env = {'PATH': os.defpath, 'LC_ALL': 'C', 'TMPDIR': d}
        rows = []
        for label, epoch, embed in [('embed-A', A, True), ('embed-B', B, True),
                                    ('embed-A-again', A, True), ('omit-A', A, False),
                                    ('omit-B', B, False)]:
            (work / 'stamp.h').write_text(stamp_header(epoch, embed), encoding='ascii')
            subprocess.run(command, cwd=d, env=env, check=True, timeout=30)
            data = app.read_bytes()
            receipt = subprocess.run([str(app)], cwd=d, env={'LC_ALL': 'C'},
                                     stdin=subprocess.DEVNULL, capture_output=True,
                                     check=True, timeout=5)
            if receipt.stderr:
                raise RuntimeError('unexpected diagnostic from classroom program')
            rows.append(dict(label=label, epoch=epoch, bytes=data,
                             digest=hashlib.sha256(data).hexdigest(), receipt=receipt.stdout))
            app.unlink()  # Never allow a prior output to answer the next point.
        return rows


if __name__ == '__main__':
    for row in build_matrix():
        print(row['label'], row['epoch'], row['digest'], repr(row['receipt']))
