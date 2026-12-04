"""Apply deliberately small synthetic package and header selection rules."""
import re
from pathlib import Path

LAB = Path(__file__).parent
DATABASES = {'target', 'build'}


def selected(order, expected_role, expected_width):
    for role in order:
        if role not in DATABASES:
            raise ValueError('unknown classroom database')
    for role in order:
        package = LAB / 'fixtures' / role / 'joints.pc'
        if not package.is_file():
            continue
        entries = dict(line.split(': ', 1) for line in package.read_text().splitlines())
        # The output is a local fixture ID, never a shell argument or path.
        if entries['Cflags'] not in ('-I/lab/target/include', '-I/lab/build/include'):
            raise ValueError('unexpected classroom include record')
        resolved = {'-I/lab/target/include': 'target', '-I/lab/build/include': 'build'}[entries['Cflags']]
        header = LAB / 'fixtures' / resolved / 'joint.h'
        match = re.fullmatch(r'#define JOINT_CONFIG_WIDTH ([0-9]+)\n', header.read_text())
        if not match:
            raise ValueError('unexpected classroom header')
        width = int(match[1])
        issues = tuple(issue for mismatch, issue in [
            (entries['X-Lab-Role'] != expected_role, 'package role mismatch'),
            (width != expected_width, 'header width mismatch')] if mismatch)
        return dict(chosen=role, width=width, issues=issues)
    return dict(chosen=None, width=None, issues=('package not found',))


def evaluate(target_order=('target',)):
    return selected(target_order, 'target', 4), selected(('build',), 'build', 8)
