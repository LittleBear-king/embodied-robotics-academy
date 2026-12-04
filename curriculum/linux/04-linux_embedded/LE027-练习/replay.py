import re
import shutil
import subprocess
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
CASES = ('good', 'broken', 'wrong-contract')
SHAPE = re.compile(
    r'/dts-v1/;\s*/\s*\{\s*meter\s*\{\s*'
    r'compatible\s*=\s*"([^"\n]+)";\s*'
    r'fiction,samples\s*=\s*<([0-9]{1,10})>;\s*\};\s*\};\s*')


def concept(text):
    found = SHAPE.fullmatch(text.strip())
    if not found:
        return ('shape-rejected', 'not-reached')
    compatible, samples = found.groups()
    if compatible != 'fiction,paper-meter':
        return ('shape-accepted', 'not-selected')
    return ('shape-accepted', 'rule-accepted' if int(samples) in (2, 4)
            else 'rule-rejected')


def compile_case(dtc, name, directory):
    dest = directory / (name + '.dtb')
    result = subprocess.run(
        [dtc, '-I', 'dts', '-O', 'dtb', '-o', str(dest),
         str(BASE / (name + '.dts'))],
        capture_output=True, text=True, timeout=15, check=False)
    made = dest.is_file()
    header = False
    if made:
        with dest.open('rb') as handle:
            header = handle.read(4) == bytes.fromhex('d00dfeed')
    print(name, 'compiler-exit', result.returncode, 'artifact', made, 'magic', header)
    if result.stderr.strip():
        print('diagnostic:', result.stderr.rstrip())
    expected = (result.returncode != 0 and not made) if name == 'broken' else (
        result.returncode == 0 and made and header)
    return expected


def main():
    for name in CASES:
        print(name, *concept((BASE / (name + '.dts')).read_text(encoding='utf-8')))
    print('real-dt-schema: NOT-RUN (concept is not dt-schema)')
    dtc = shutil.which('dtc')
    if not dtc:
        print('real-dtc: SKIPPED (not found on PATH)')
        return 0
    version = subprocess.run([dtc, '--version'], capture_output=True, text=True,
                             timeout=15, check=False)
    print('real-dtc:', (version.stdout or version.stderr).strip())
    with tempfile.TemporaryDirectory(prefix='le027-') as tmp:
        outcomes = [compile_case(dtc, name, Path(tmp)) for name in CASES]
    return 0 if all(outcomes) else 1


if __name__ == '__main__':
    raise SystemExit(main())
